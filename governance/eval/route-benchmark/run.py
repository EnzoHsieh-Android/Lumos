#!/usr/bin/env python3
"""從零專案考題:同一個小型訂單專案,正確版與埋錯版各走一遍 lumos 路線,看哪一段抓到。

  python3.14 governance/eval/route-benchmark/run.py --lang csharp            跑公開題
  python3.14 governance/eval/route-benchmark/run.py --lang kotlin --prove     題目或參考版改過之後,逐題重新證明
規則、誰能看保留題、分數怎麼讀:見同資料夾的 README.md。
"""
import argparse
import collections
import datetime
import json
import os
import shutil
import signal
import sys
import tempfile
import time
from pathlib import Path

import casefile
import reviewer
import route
import score
import stacks
from scenario_probe import _git_env  # git 環境怎麼洗只留探針那一份

CLEAN = "正確版"
MODEL = "claude-sonnet-5-6"
PROOFS = casefile.HERE / "proofs"
HOLDOUT_INDEX = casefile.HERE / "holdout.json"  # 只有題數與指紋;題目在 repo 外
WAIT_LIMIT, POLL = 7200, 10  # 機器一直忙,最多等幾秒;每幾秒看一次
MACHINE_SLACK, REVIEW_SLACK = 1, 3  # 告警行號準,人話的行號會偏


def wait_for_quiet(limit):
    """建置前先等機器閒下來;量到的時間才有意義,也不跟別人搶。回傳等了幾秒。"""
    began, told = time.time(), False
    while os.getloadavg()[0] >= limit:
        if time.time() - began >= WAIT_LIMIT:
            raise stacks.StackError(f"機器負載 {os.getloadavg()[0]:.0f},等了 {WAIT_LIMIT} 秒還沒低於 {limit},晚點再跑")
        if not told:
            say(f"機器負載 {os.getloadavg()[0]:.0f},等它低於 {limit} 再開始")
            told = True
        time.sleep(POLL)
    return time.time() - began


def unlike(first, second):
    """同一份程式檢查兩次,哪幾段不一樣、差在哪;空的才算穩定。"""
    out = []
    for name, a in first.items():
        b = second[name]
        if a["state"] != b["state"]:
            out.append(f"{name}:一次{a['state']}、一次{b['state']}")
        elif a != b:
            one, two = (collections.Counter(f"{f['rule']}({f['file']}:{f['line']})" for f in x["findings"]) for x in (a, b))
            out.append(f"{name}:{len(a['findings'])} 條對 {len(b['findings'])} 條,差在 {sorted((one - two) + (two - one)) or '說明文字'}")
    return out


def say(message):
    print(time.strftime("%H:%M:%S"), message, flush=True)


def today():
    return datetime.datetime.now().astimezone().date().isoformat()


def tool_version(tool):
    r = stacks.finish(["git", "-C", str(tool), "log", "-1", "--format=%H"], env=_git_env())
    return r.stdout.strip() or "不明"


def grade_all(cases, clean, machine, opinions):
    """原始結果 → 每題每段的判定。只靠存下來的結果,隨時可以重算。"""
    rows = {}
    for batch in sorted({c.batch for c in cases}):
        group = [c for c in cases if c.batch == batch]
        _, where = casefile.locate(clean, group)
        for case in group:
            spot, row = where[case.id], {"機械": {}, "只問到": [], "沒問成": [], "審查席": {}}
            for name, (_, _, judged) in route.SEGMENTS.items():
                here, there = machine[batch][name], machine[CLEAN][name]
                if judged:
                    row["機械"][name] = here["state"] if here["state"] != route.RAN else score.grade(
                        case, spot, here["findings"], [there["findings"]], MACHINE_SLACK)
                elif route.BROKEN in (here["state"], there["state"]):
                    row["沒問成"].append(name)
                elif score.asked(case, spot, here["findings"], there["findings"]):
                    row["只問到"].append(name)
            for arm, by_version in opinions.items():
                row["審查席"][arm] = [score.grade(case, spot, said, by_version[CLEAN], REVIEW_SLACK, score.MAX_OPINIONS) for said in by_version[batch]]
            rows[case.id] = row
    return rows


def totals(cases, rows):
    """每段抓到幾題;審查席每輪分開報。題數一定一起寫。"""
    n = len(cases)
    out = {"題數": n, "機械": {}, "審查席": {}}
    for name, (_, _, judged) in route.SEGMENTS.items():
        if judged:
            got = collections.Counter(r["機械"][name] for r in rows.values())
            out["機械"][name] = {"抓到": got[score.CAUGHT], "沒接上": got[route.NOT_WIRED], "判不出": got[route.BROKEN] + got[score.UNKNOWN]}
    out["機械合計抓到"] = sum(score.CAUGHT in r["機械"].values() for r in rows.values())
    out["只問到"] = sum(bool(r["只問到"]) and score.CAUGHT not in r["機械"].values() for r in rows.values())
    out["沒問成"] = sum(bool(r["沒問成"]) for r in rows.values())
    for arm in next(iter(rows.values()))["審查席"]:
        runs = list(zip(*(r["審查席"][arm] for r in rows.values())))
        out["審查席"][arm] = {"每輪抓到": [run.count(score.CAUGHT) for run in runs], "每輪判不出": [run.count(score.UNKNOWN) for run in runs],
                             "每輪指到但沒講對": [run.count(score.WRONG_REASON) for run in runs]}
    return out


def verdict(bare, helped):
    """兩組三輪的中位數比;差 2 題以內不下結論,有題目沒審成就不比。"""
    if any(bare["每輪判不出"]) or any(helped["每輪判不出"]):
        return "判不出(有題目沒審成,兩組不能比)"
    a, b = sorted(bare["每輪抓到"]), sorted(helped["每輪抓到"])
    gap = b[len(b) // 2] - a[len(a) // 2]
    return "分不出(差 2 題以內)" if abs(gap) <= 2 else f"後者{'多' if gap > 0 else '少'} {abs(gap)} 題"


def gaps(cases, rows):
    """機械段沒抓到的題,只列類別:哪種後果、理論上該哪一段先攔。"""
    table = collections.Counter((c.harm, c.owner) for c in cases if score.CAUGHT not in rows[c.id]["機械"].values())
    return [{"產品後果": h, "理論上該攔的段": o, "題數": n} for (h, o), n in sorted(table.items())]


def sealed_file(folder, lang):
    return folder / f"{lang}.sealed"


def seal_holdout(folder, lang, draft, cases, mark):
    """證明過的保留題封存到 repo 外,repo 只記題數與指紋。"""
    sealed_file(folder, lang).write_bytes(casefile.seal(draft.read_bytes()))
    index = json.loads(HOLDOUT_INDEX.read_text()) if HOLDOUT_INDEX.exists() else {}
    index[lang] = {"題數": len(cases), "指紋": mark, "封存日期": today()}
    HOLDOUT_INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n")


def holdout_report(result):
    """保留題只給總分:不說哪一題、哪一類、哪一段。"""
    t, n = result["總分"], result["總分"]["題數"]
    lines = [f"保留題({result['語言']}){n} 題:機械檢查抓到 {t['機械合計抓到']}/{n}"]
    lines += [f"審查席({arm}){len(v['每輪抓到'])} 輪各抓到 {'、'.join(map(str, v['每輪抓到']))}/{n} 題;判不出 {v['每輪判不出']}" for arm, v in t["審查席"].items()]
    return "\n".join(lines)


def log_use(folder, a, version, text):
    """開跑前先留一筆,跑完或沒量成再留一筆;寫不進去就不跑、不給分數。"""
    row = {"時間": time.strftime("%Y-%m-%d %H:%M"), "誰": a.who, "為什麼": a.why, "語言": a.lang, "lumos 版本": version, "總分": text}
    with (folder / "使用紀錄.jsonl").open("a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def report(result):
    t, n, lines = result["總分"], result["總分"]["題數"], []
    lines.append(f"{result['語言']}:{n} 題,lumos {result['lumos 版本'][:9]},檢查{'已照手冊接好' if result['檢查接上'] else '只做預設安裝'}")
    lines.append(f"機械檢查合計抓到 {t['機械合計抓到']}/{n} 題(每段:" + "、".join(
        f"{k} {v['抓到']}" + (f"(沒接上 {v['沒接上']})" if v["沒接上"] else "") + (f"(判不出 {v['判不出']})" if v["判不出"] else "") for k, v in t["機械"].items()) + ")")
    lines.append(f"另有 {t['只問到']}/{n} 題只是被問到或被點到,不算抓到" + (f";{t['沒問成']} 題這一段沒跑成" if t["沒問成"] else ""))
    for arm, v in t["審查席"].items():
        lines.append(f"審查席({arm}){len(v['每輪抓到'])} 輪各抓到 {'、'.join(map(str, v['每輪抓到']))}/{n} 題" + (f";判不出 {v['每輪判不出']}" if any(v["每輪判不出"]) else "")
                     + f";另有 {'、'.join(map(str, v['每輪指到但沒講對']))} 題指到位置但沒認出講對")
    if t["審查席"]:
        lines.append("  lumos 材料有沒有幫助:" + verdict(*t["審查席"].values()) + "。這一段沒有多席、沒有工具、沒有辯方,不是完整代碼審")
    for name, p in result.get("推送", {}).items():
        lines.append(f"推送({name}):叫停 {'判不出' if p['stops'] is None else p['stops']} 筆,其中要人簽名的 {'判不出' if p['human'] is None else len(p['human'])} 筆")
    lines.append(f"花了 {result['分鐘']} 分鐘(另外等機器空下來 {result['等機器分鐘']} 分鐘;CPU {result['CPU 分鐘']} 分鐘,負載 {result['負載'][0]} 到 {result['負載'][1]}),模型費用約 {result['美元']} 美元")
    return "\n".join(lines)


def measure(a, stack, cases, sha, work):
    began, clean = time.time(), casefile.template(stack.lang, "base", "feature")
    batches = sorted({c.batch for c in cases})
    versions = {b: casefile.plant(clean, [c for c in cases if c.batch == b]) for b in batches} | {CLEAN: clean}
    say("鋪骨架")
    waited = wait_for_quiet(a.max_load)
    bones = route.skeleton(stack, work, a.tool, not a.bare)
    walks, machine, materials = [bones], {}, {}
    for v, files in versions.items():
        waited += wait_for_quiet(a.max_load)
        w = route.feature(bones, work, v if v == CLEAN else f"第 {v} 批", files)
        walks.append(w)
        machine[v] = route.segments(w)
        differ = unlike(machine[v], route.segments(w))
        if differ:
            raise stacks.StackError(f"{w.label} 的機械檢查跑兩次不一樣,分數不能用:" + ";".join(differ))
        if a.rounds:
            materials[v] = route.review_material(w, machine[v]["隱患提問"])
        say(f"{w.label} 走完")
    pushes = {}
    if not a.no_push:
        waited += wait_for_quiet(a.max_load)
        for w in walks[1:]:  # 每個版本都先推骨架,功能那一次才是跟同一條主線比
            first = route.push(w, "main")
            pushes.setdefault("骨架第一次推", first)
            pushes[f"{w.label}的功能"] = route.push(w, "feat/order")
        say("推送走完")
    opinions, usd, lost = reviewer.panel(stack, versions, materials, a.tool, a.model, a.rounds, work / "審查席") if a.rounds else ({}, 0, {})
    rows = grade_all(cases, clean, machine, opinions)
    steps = [s for w in walks for s in w.steps]
    return {
        "語言": stack.lang, "日期": today(), "lumos 版本": tool_version(a.tool), "題目指紋": stacks.fingerprint(stack.lang, sha),
        "檢查接上": not a.bare, "模型": a.model if a.rounds else None, "總分": totals(cases, rows), "推送": pushes, "沒抓到的類別": gaps(cases, rows),
        "分鐘": round((time.time() - began - waited) / 60, 1), "等機器分鐘": round(waited / 60, 1), "CPU 分鐘": round(sum(s["cpu"] for s in steps) / 60, 1),
        "負載": [min(s["load"] for s in steps), max(s["load"] for s in steps)], "美元": usd,
        "每題": rows, "原始": {"機械": machine, "審查席": opinions, "沒讀成的回覆": lost, "lumos 材料": materials}, "步驟": {w.label: w.steps for w in walks},
    }


def score_holdout(a, stack, work):
    """保留題那條路:先留紀錄;從讀題開始,出錯都只講一句固定的話,免得錯誤訊息帶出題號與位置。"""
    version = tool_version(a.tool)  # 先查好:審到一半停下來之後,不再開任何程序
    log_use(a.holdout, a, version, "開跑")
    broke = ""
    try:
        cases, sha = casefile.load(sealed_file(a.holdout, a.lang))
        if proved_mark(a) != stacks.fingerprint(a.lang, sha):
            raise casefile.CaseError("證明過期")
        text = holdout_report(measure(a, stack, cases, sha, work))
    except Exception as e:  # 任何一種錯的訊息都可能帶出題目
        broke = type(e).__name__
    if broke:  # 離開上面那段才記帳:在裡面再出錯,Python 會把原本的錯誤一起印出來
        log_use(a.holdout, a, version, f"沒量成({broke})")
        print("保留題沒量成。原因可能帶出題目,這裡不印;先用公開題確認這台機器跑得起來;題目或參考版改過就要先用 --seal 重封。", file=sys.stderr)
        return 2
    log_use(a.holdout, a, version, text)
    print(text)
    return 0


def prove_cases(a, stack, cases, mark, work):
    """逐題證明是真的錯;公開題記下指紋,保留題草稿封存。"""
    wait_for_quiet(a.max_load)
    try:
        bad = stacks.prove(stack, cases, work, True, say)
    finally:
        if stack.stop:
            stacks.finish(stack.stop, cwd=work, env=stacks.env(work))
    if bad:
        raise casefile.CaseError("這些題不能用:\n  " + "\n  ".join(bad))
    if a.seal:
        seal_holdout(a.holdout, a.lang, a.seal, cases, mark)
    else:
        (PROOFS / f"{a.lang}.json").write_text(json.dumps({"指紋": mark, "日期": today(), "題數": len(cases)}, ensure_ascii=False, indent=1) + "\n")
    say(f"{len(cases)} 題都證明是真的錯" + (",已封存" if a.seal else ""))
    return 0


def proved_mark(a):
    """上次證明時的指紋;沒證明過是 None。"""
    if a.holdout:
        return json.loads(HOLDOUT_INDEX.read_text()).get(a.lang, {}).get("指紋")
    proof = PROOFS / f"{a.lang}.json"
    return json.loads(proof.read_text())["指紋"] if proof.exists() else None


def act(a, work):
    """讀題、確認證明還算數,再照旗標證明或量分數。"""
    stack, proving = stacks.STACKS[a.lang], a.prove or a.seal
    lacking = stacks.missing_tools(stack, a.rounds and not proving)
    if lacking:
        raise stacks.StackError("這台機器沒有 " + "、".join(lacking))
    if a.holdout and not a.seal:
        return score_holdout(a, stack, work)
    cases, sha = casefile.load(a.seal or casefile.HERE / "cases" / f"{a.lang}.toml")
    mark = stacks.fingerprint(a.lang, sha)
    if proving:
        return prove_cases(a, stack, cases, mark, work)
    if proved_mark(a) != mark:
        raise casefile.CaseError("題目或參考版改過,還沒重新證明;" + f"先跑 --lang {a.lang} --prove")
    result = measure(a, stack, cases, sha, work)
    print(report(result))
    if a.out:
        a.out.write_text(json.dumps(result, ensure_ascii=False) + "\n")
    return 0


STOPS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


def stop_cleanly():
    """按停、被停掉或關終端時走到收尾(開出去的程序自成一組,收不到這些訊號)。

    第一次收到就忽略後面的,不然收到一半會被打斷:關 zsh 終端會連送兩次。要強停用 kill -9。
    """
    def stop(signum, _frame):
        for s in STOPS:
            signal.signal(s, signal.SIG_IGN)
        if signum == signal.SIGINT:  # 收完由 Python 以按停訊號結束自己,呼叫這支的 bash 腳本才不會接著跑下一場
            raise KeyboardInterrupt from None  # 不帶前一個錯誤:保留題的錯誤原文不能印出來
        sys.exit(128 + signum)
    for s in STOPS:
        if signal.getsignal(s) is not signal.SIG_IGN:  # nohup 開的照舊不理會關終端
            signal.signal(s, stop)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", choices=sorted(stacks.STACKS), required=True)
    ap.add_argument("--tool", type=Path, default=stacks.REPO, help="要量哪一份 lumos(預設就是這個 repo)")
    ap.add_argument("--prove", action="store_true", help="逐題重新證明是真的錯,只做這件事")
    ap.add_argument("--bare", action="store_true", help="只做預設安裝,不照手冊接檢查")
    ap.add_argument("--no-push", action="store_true", help="不跑推送那一段")
    ap.add_argument("--rounds", type=int, default=3, help="審查席跑幾輪;0 不跑")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--max-load", type=float, default=20)
    ap.add_argument("--out", type=Path, help="完整結果寫到哪(保留題不給)")
    ap.add_argument("--holdout", type=Path, help="改跑保留題;放題目的資料夾。只印總分,要一起給 --who 與 --why")
    ap.add_argument("--who", help="誰用保留題")
    ap.add_argument("--why", help="為什麼要用")
    ap.add_argument("--seal", type=Path, help="把這份保留題草稿逐題證明後封存到 --holdout")
    a = ap.parse_args()
    if a.holdout and not a.seal and (a.out or a.prove or not (a.who and a.why)):
        ap.error("跑保留題要給 --who 與 --why,而且不給 --out 與 --prove(只能看總分)")
    if a.seal and not a.holdout:
        ap.error("--seal 要一起給 --holdout")
    if a.out and not a.out.parent.is_dir():
        ap.error(f"結果寫不進去,沒有這個資料夾:{a.out.parent}")
    if a.seal and a.seal.suffix == ".sealed":
        ap.error("--seal 要給草稿,不是已經封好的檔")
    a.tool = a.tool.resolve()
    stop_cleanly()
    work = Path(tempfile.mkdtemp(prefix="shop-"))
    try:
        return act(a, work)
    except (casefile.CaseError, stacks.StackError) as e:
        print(f"量不出來:{e}", file=sys.stderr)
        return 2
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
