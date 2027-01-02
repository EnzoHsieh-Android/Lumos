# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""AI 想的換法的判定(Projects/選擇點加AI想的換法_計劃):核對答案、認出是不是同一個換法、判一次跑的結果、排先後、算數字。

這支不匯入主程式,也不碰 git、檔案、程序與印字;那些由主程式做好,用參數傳進來。"""
import hashlib
import itertools
import re
import unicodedata

VERSION = 1
CONTEXT = 2                  # 認位置用的前後行數
NEAR = 3                     # 換的位置離這次改到的行最多幾行
CODE_MAX = 60                # 換成的程式最多幾行
NEED_MIN = 4                 # 抄的需求少於幾個字當沒講
ASK_MAX = 2                  # 一個地方最多補問幾次
PART = 12                    # 一份材料幾個地方
CAP = 10                     # 一次最多提示幾個存活
WHOLE = "P0"                 # 「整段沒寫的規則」那一處
CAUGHT, TIMEOUT, COMPILE, SURVIVED, UNCLEAN, UNRUN = "caught", "timeout", "compile", "survived", "unclean", "unrun"
RESULTS = (CAUGHT, TIMEOUT, COMPILE, SURVIVED, UNCLEAN, UNRUN)
RESULT_ZH = {CAUGHT: "被抓到", TIMEOUT: "逾時", COMPILE: "編不過", SURVIVED: "存活", UNCLEAN: "沒跑乾淨", UNRUN: "沒跑到"}
SETTLED = (CAUGHT, SURVIVED)                      # 有結論
OPEN = (TIMEOUT, UNCLEAN, UNRUN)                  # 沒結論,下次一律重跑
DONE_AS = ("test", "code", "skip")
FIELDS = ("situation", "now", "alt", "need", "visible", "same_as", "file", "code")
WORDS = FIELDS[:6]                                # 說明的那幾格
# 連不到外部服務:連線被拒、選不到伺服器、找不到主機、Docker 沒開(xUnit、JUnit 失敗訊息裡的原文)
_OFFLINE = re.compile(r"connection refused|actively refused|ECONNREFUSED|ConnectException|server ?selection|no such host|name or service not known"
                      r"|nodename nor servname|UnknownHostException|cannot connect to the docker daemon|docker is either not running"
                      r"|could not find a valid docker environment|unable to connect to any of the specified"
                      r"|selecting a server using|error occurred while establishing a connection|not possible to connect to the redis server", re.IGNORECASE)


def squash(text):
    """去掉全部空白;比需求原句用。"""
    return "".join((text or "").split())


def need_said(need, quotes):
    """AI 抄的那句真的在某一段需求原話裡(只去空白比、不跨段)。太短的當沒講。"""
    n = squash(need)
    return len(n) >= NEED_MIN and any(n in squash(q) for q in quotes)


def norm_file(text):
    """比兩份檔是不是一樣用:丟掉行尾空白與空行。"""
    return "\n".join(ln.rstrip() for ln in text.splitlines() if ln.strip())


def anchor(lines, start, end):
    """第 start 到 end 行(1 起)的原文與前後各兩行。"""
    return {"before": lines[max(0, start - 1 - CONTEXT):start - 1], "old": lines[start - 1:end], "after": lines[end:end + CONTEXT]}


def locate(lines, anc):
    """原文加前後行在檔裡的位置 → [起始行號…]。靠檔頭檔尾、前後不滿兩行的,也要真的在檔頭檔尾才算。"""
    before, old, after = anc["before"], anc["old"], anc["after"]
    whole, out = [*before, *old, *after], []
    if not old:
        return out
    for i in range(len(lines) - len(whole) + 1):
        if lines[i:i + len(whole)] != whole or (len(before) < CONTEXT and i) or (len(after) < CONTEXT and i + len(whole) != len(lines)):
            continue
        out.append(i + len(before) + 1)
    return out


def digest(*parts):
    return hashlib.sha256("\0".join(parts).encode("utf-8", "surrogatepass")).hexdigest()


def variant_id(file, anc, code):
    """換法的固定編號:從內容算,不看第幾行、第幾次出材料。"""
    return "a-" + digest(file, *("\n".join(anc[k]) for k in ("before", "old", "after")), code)[:8]


def place_id(file, anc):
    return "s-" + digest(file, *("\n".join(anc[k]) for k in ("before", "old", "after")))[:8]


def parts(ids):
    """地方編號 → 一份一份;最後一份多一個 P0。一處都沒有也有一份。"""
    out = [list(ids[i:i + PART]) for i in range(0, len(ids), PART)] or [[]]
    out[-1].append(WHOLE)
    return out


def hidden(text):
    """不該有的看不見的字(換行與定位字元除外);落單的代用字元也算,它寫不進檔。"""
    return any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") and c not in "\n\t" for c in text)


def apply(lines, start, end, code):
    return [*lines[:start - 1], *code.split("\n"), *lines[end:]]


def check_variant(item, pid, files, near):
    """一筆換法 → (原因, None) 或 ("", {file, start, end, code, anchor, id, words})。words:說明的那幾格,頭尾空白去掉。
    files:材料裡的檔 {路徑: [行…]}(取 HEAD 那一版);near:{路徑: 這次改到的行號集合}(刪掉的算原本的位置)。"""
    if not isinstance(item, dict):
        return "要是物件", None
    lost = [k for k in FIELDS if not isinstance(item.get(k), str)]
    if lost:
        return f"缺欄位或不是文字:{'、'.join(lost)}", None
    item = {**item, **{k: item[k].replace("\r\n", "\n") for k in FIELDS}}
    blank = [k for k in ("situation", "now", "alt") if not item[k].strip()]
    if blank:
        return f"這幾格不能空:{'、'.join(blank)}", None
    file, start, end, code = item["file"], item.get("start"), item.get("end"), item["code"]
    if file not in files:
        return "檔不在這份材料裡", None
    lines = files[file]
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
        return f"行號要是 1 到 {len(lines)} 之間的整數,而且 start 不大於 end", None
    code = code.rstrip("\n")
    if len(code.split("\n")) > CODE_MAX:
        return f"換成的程式超過 {CODE_MAX} 行", None
    if any(hidden(item[k]) for k in FIELDS):
        return "有看不見的控制字元", None
    if norm_file("\n".join(apply(lines, start, end, code))) == norm_file("\n".join(lines)):
        return "換完跟原來一樣", None
    if pid != WHOLE and not any(start - NEAR <= n <= end + NEAR for n in near.get(file, ())):
        return f"換的位置不在這次改到的行與前後 {NEAR} 行之內", None
    anc = anchor(lines, start, end)
    if len(locate(lines, anc)) != 1:
        return "這幾行連前後兩行在檔裡不只一處,請換大一點的範圍", None
    return "", {"file": file, "start": start, "end": end, "code": code, "anchor": anc, "id": variant_id(file, anc, code), "words": {k: item[k].strip() for k in WORDS}}


def check_answer(data, want):
    """一份答案的外形 → (原因, None) 或 ("", {地方編號: {"decisions": […], "skip": 字} }, [不收的那幾筆的原因])。want:這一份的編號。"""
    if not isinstance(data, dict) or not isinstance(data.get("points"), list):
        return "要是一個物件,裡面有 points 清單", None, []
    out, bad = {}, []
    for i, p in enumerate(data["points"], 1):
        pid = p.get("id") if isinstance(p, dict) else None
        if pid not in want:
            bad.append(f"第 {i} 筆:編號不在這一份裡")
        elif pid in out:
            bad.append(f"第 {i} 筆:{pid} 出現兩次,只收第一次")
        elif not isinstance(p.get("decisions", []), list) or not isinstance(p.get("skip", ""), str):
            bad.append(f"第 {i} 筆:decisions 要是清單、skip 要是文字")
        elif hidden(p.get("skip", "").replace("\r\n", "\n")):
            bad.append(f"第 {i} 筆:{pid} 的 skip 有看不見的控制字元")
        else:
            out[pid] = {"decisions": p.get("decisions", []), "skip": p.get("skip", "").strip()}
    return "", out, bad


def place_gap(place, variants):
    """一個地方為什麼算沒查到;查過了回空字串。variants:屬於它的換法(重複不跑的,result 要換成跑過的那個的)。"""
    if any(v.get("result") != COMPILE for v in variants) or place.get("skip"):
        return ""
    if variants:
        return "換法全部編不過"
    return {"rejected": "換法全部被退", "blank": "沒給換法也沒寫理由", "answered": "給過的換法對不上現在的程式了"}.get(place.get("state"), "沒回答")


def offline(message):
    """失敗訊息是不是連不到外部服務。"""
    return _OFFLINE.search(message or "") is not None


def outcome(watch, got, *, timed_out=False, compile_error=False, odd=False):
    """跑一次的結果(〈跑〉的判定表,先中先算)。watch:要看的測試;got:{測試: (passed|failed|skipped, 訊息)},沒結果的不在裡面。
    odd:指令回報失敗,結果裡卻沒有任何失敗(多半是測試主機當掉)。不在 watch 裡的失敗不看,但有任何失敗就不是編不過。"""
    if any(got.get(t, ("",))[0] == "failed" and not offline(got[t][1]) for t in watch):
        return CAUGHT
    if timed_out:
        return TIMEOUT
    if compile_error and not any(s == "failed" for s, _m in got.values()):
        return COMPILE
    if not odd and watch and all(got.get(t, ("",))[0] == "passed" for t in watch):
        return SURVIVED
    return UNCLEAN


def combine(results):
    """好幾個平台組的結果合成一個:有一組抓到就是抓到,全部存活才是存活,不然取表上在前的。"""
    got = [r for r in results if r != SURVIVED] if results else [UNRUN]
    return min(got, key=RESULTS.index) if got else SURVIVED


def contained(names, green):
    """篩選條件是「名字包含」:綠的測試裡,名字包含在某支不要跑的測試名裡的(跑它會把那支帶進來)。"""
    out = [n for n in names if n not in green]
    return {g for g in green if any(g in n for n in out)}


def dedupe(variants, whole, mechanical):
    """→ ({編號: 跟它重複、會跑的那個的編號,或 "mechanical"} 重複不跑的, [要跑的])。whole:{編號: 換完的整支檔};mechanical:{(檔, 換完的檔)} 帳上已經有結論的機械換法。"""
    dup, run, seen = {}, [], {}
    mech = {(f, norm_file(t)) for f, t in mechanical}
    for v in variants:
        key = (v["file"], norm_file(whole[v["id"]]))
        if key in mech:
            dup[v["id"]] = "mechanical"
        elif key in seen:
            dup[v["id"]] = seen[key]
        else:
            seen[key] = v["id"]
            run.append(v)
    return dup, run


def _halves(stamp):
    """指紋 → (正式碼那段, 測試那段)。測試那段以問號開頭是「查不到測試在哪支檔」。"""
    code, _sep, tests = (stamp or "").partition(":")
    return code, tests


def _tests_changed(old, new):
    """兩個指紋的測試那段不一樣;有一邊查不到就不敢說變了。"""
    return old != new and not old.startswith("?") and not new.startswith("?")


def stale(v, stamp):
    """跑完之後正式碼或測試又改過、還沒重跑:這個結果不能拿來說守住了。沒有結論的本來就不算數,不歸這裡。
    重複不跑的看標記當時的正式碼(dup_code):改過之後跟誰重複要重算,跑過的那個也可能已經對不上了。"""
    (code, tests), (code_now, tests_now) = _halves(v.get("stamp")), _halves(stamp)
    if v.get("dup"):
        return v.get("dup_code") != code_now
    r = v.get("result")
    return r in (*SETTLED, COMPILE) and (code != code_now or (r != COMPILE and _tests_changed(tests, tests_now)))


def needs_run(v, stamp):
    """要不要(再)跑。stamp:那支正式碼、測試名單與測試檔現在的指紋。編不過的看正式碼有沒有變,不看測試。"""
    r = v.get("result")
    if r in SETTLED:
        return v.get("stamp") != stamp
    return r != COMPILE or _halves(v.get("stamp"))[0] != _halves(stamp)[0]


def run_order(variants, risky):
    """先後:沒跑過的 → 上次沒結論的 → 其他;同樣的裡面碰到風險字的先,再照檔與行。"""
    def rank(v):
        r = v.get("result")
        return (0 if r is None else 1 if r in OPEN else 2, not risky(v), v["file"], v["start"])
    return sorted(variants, key=rank)


def tip_order(variants, risky, by_file=lambda v: False):
    """存活、沒處置過的,照提示的先後:看得出差別而且需求有講 → 看得出差別 → 其他;同級風險字的先。
    by_file(v) 是真的那些只照檔與行;兩群都有就一個一個輪流,哪一群都不會把前十個占滿。"""
    live = [v for v in variants if v.get("result") == SURVIVED and not v.get("done")]
    ranked = sorted((v for v in live if not by_file(v)), key=lambda v: ((0 if v.get("said") else 1) if v.get("visible") else 2, not risky(v), v["file"], v["start"]))
    plain = sorted((v for v in live if by_file(v)), key=lambda v: (v["file"], v["start"]))
    return [v for pair in itertools.zip_longest(ranked, plain) for v in pair if v is not None]


def auto_done(v, now, stamp):
    """提示過、沒處置的,重跑翻成被抓到 → 為什麼:"test" 測試有變(記補了測試)、"code" 只有正式碼變、"flaky" 都沒變(測試不穩)、
    "unsure" 查不到測試在哪支檔,分不出來;"" 不關這件事。跟最後一次有結論的那次比,中間逾時過也算得出來。"""
    last = v.get("last") or v
    if not v.get("shown") or v.get("done") or last.get("result") != SURVIVED or now != CAUGHT:
        return ""
    (code, tests), (code_now, tests_now) = _halves(last.get("stamp")), _halves(stamp)
    if tests.startswith("?") or tests_now.startswith("?"):
        return "unsure"
    return "test" if tests != tests_now else "code" if code != code_now else "flaky"


def stats(docs):
    """{當時的提示上限: {shown, done, test, code, skip}};同一個換法只算一次(以先看到的那份計劃為準)。"""
    out, seen = {}, set()
    for doc in docs:
        for v in doc.get("variants") or []:
            if not v.get("shown") or v["id"] in seen:
                continue
            seen.add(v["id"])
            row = out.setdefault(v["shown"]["cap"], dict.fromkeys(("shown", "done", *DONE_AS), 0))
            row["shown"] += 1
            if v.get("done"):
                row["done"] += 1
                row[v["done"]["as"]] += 1
    return out


def unchecked(n):
    """這次等於沒查:沒收到答案、要跑的一個有結論的都沒有,或收到的答案裡沒有一個能用。n 同 summary。"""
    if not n["received"]:
        return True
    return not n["settled"] if n["variants"] else bool(n["lost"]) or not (n["skip"] or n["dup"])


def summary(n):
    """推送前那一行。n:unrun_why、received、variants、settled、survived、handled、compile、open(各種沒結論 {結果: 幾個})、dup、gap、skip、
    pending(沒收到幾份)、fresh(新改沒問幾處)、stale(跑完又改過、沒重跑)、lost(收下過、對不上現在的程式)、bad(幾支檔讀不了)。"""
    bad = f";{n['bad']} 支檔讀不了,沒查" if n["bad"] else ""
    tail = bad + "".join(text for k, text in (("pending", f";還有 {n['pending']} 份沒收到"), ("fresh", f";新改的 {n['fresh']} 處沒問")) if n[k])
    lost = f"{n['lost']} 個換法對不上現在的程式"
    if not n["received"]:
        return f"沒查成({n['unrun_why'] or '沒收到答案'}){bad}"
    if not n["variants"]:
        if unchecked(n):
            return f"沒查成({lost if n['lost'] else '答案裡沒有一個換法能用' if n['gap'] else '收下的換法都不在這次的範圍裡'})、沒查到 {n['gap']} 處{tail}"
        return f"{'只查了一部分' if n['gap'] else '查過'},沒有要另外跑的(不用換 {n['skip']} 處、重複 {n['dup']} 個)、沒查到 {n['gap']} 處{tail}"
    old, lost = f"改過之後沒重跑 {n['stale']} 個" if n["stale"] else "", f";{lost}" if n["lost"] else ""
    if unchecked(n):
        why = [n["unrun_why"], *(f"{k} 個{RESULT_ZH[r]}" for r, k in n["open"].items() if k), f"{n['compile']} 個編不過" if n["compile"] else "", old]
        return f"沒查成({'、'.join(x for x in why if x)})、沒查到 {n['gap']} 處{lost}{tail}"
    return (f"有結論 {n['settled']} 個、存活 {n['survived']} 個(處置過 {n['handled']} 個)、編不過 {n['compile']} 個、"
            f"沒結論 {sum(n['open'].values())} 個、重複 {n['dup']} 個、沒查到 {n['gap']} 處{';' + old if old else ''}{lost}{tail}")
