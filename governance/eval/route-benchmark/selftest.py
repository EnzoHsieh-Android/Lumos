#!/usr/bin/env python3
"""考題自己的測試:不建置、不叫模型,幾秒跑完。每支測一種會讓分數變假的情況。給名字就只跑那幾支。"""
import contextlib
import dataclasses
import io
import itertools
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import traceback
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import casefile
import reviewer
import route
import run
import score
import stacks

BAD = []


def check(name, ok, detail=""):
    print(("ok " if ok else "FAIL ") + name + ("" if ok else f":{detail}"))
    if not ok:
        BAD.append(name)


def public(lang):
    cases, _ = casefile.load(casefile.HERE / "cases" / f"{lang}.toml")
    return cases, casefile.template(lang, "base", "feature")


def each_batch(lang):
    cases, clean = public(lang)
    for b in sorted({c.batch for c in cases}):
        group = [c for c in cases if c.batch == b]
        full, where = casefile.locate(clean, group)
        yield group, clean, full, where


def every_line(files, message, rule="X"):
    return [{"file": n, "line": i, "rule": rule, "message": message} for n in files for i in range(1, files[n].count(b"\n") + 2)]


def t_cases_load_and_spread():
    for lang in stacks.STACKS:
        cases, _ = public(lang)
        sizes = [len(g) for g, *_ in each_batch(lang)]
        check(f"t_cases_load_and_spread {lang}", len(cases) == 24 and sizes == [8, 8, 8] and len({c.harm for c in cases}) >= 5, (len(cases), sizes))


def t_every_case_has_its_own_spot():
    for lang in stacks.STACKS:
        lost = [k for _, _, _, where in each_batch(lang) for k, (planted, _) in where.items() if not any(planted.values())]
        check(f"t_every_case_has_its_own_spot {lang}", not lost, lost)


def t_close_neighbours_do_not_claim_each_other():
    """同一批裡位置靠得太近的兩題,講別題的話不能算到自己頭上。"""
    for lang in stacks.STACKS:
        mixed = [(a.id, b.id) for group, _, _, where in each_batch(lang) for a in group for b in group if a is not b
                 and any(abs(x - y) <= run.REVIEW_SLACK for n, xs in where[a.id][0].items() for x in xs for y in where[b.id][0].get(n, ()))
                 and score._says(a, {"message": b.title})]
        check(f"t_close_neighbours {lang}", not mixed, mixed)


def t_shouting_tools_get_zero():
    """每行都報、每行把所有毛病唸一遍,都不能得分——不管算機械段還是審查席。"""
    for lang in stacks.STACKS:
        cases, _ = public(lang)
        chant = "、".join(c.title for c in cases)
        for label, text in (("每行都報", "這行可能有問題"), ("每行全唸", chant)):
            for rule in ("X", None):
                got = [c.id for group, clean, full, where in each_batch(lang) for c in group
                       if score.grade(c, where[c.id], every_line(full, text, rule), [every_line(clean, text, rule)], 1) == score.CAUGHT]
                check(f"t_shouting_tools_get_zero {lang} {label} {rule}", not got, got)


@contextlib.contextmanager
def patched(where, **new):
    """暫時換掉幾個名字,離開時一定還原。"""
    box = where if hasattr(where, "keys") else vars(where)
    old = {k: box[k] for k in new}
    box.update(new)
    try:
        yield
    finally:
        box.update(old)


def _case():
    return casefile.Case("x", "a", "少檢查上限", "賠錢或算錯錢", "選擇點", "上限|超過", "上限", (("a.cs", "old", "new"),), "")


SPOT = ({"a.cs": {10}}, {"a.cs": {8}})


def _said(line, message, rule=None, file="a.cs"):
    return {"file": file, "line": line, "message": message, **({"rule": rule} if rule else {})}


def t_grade_needs_place_reason_and_silence_on_clean():
    c, grade = _case(), score.grade
    table = [
        ("指對又講對", [_said(10, "沒有上限")], [[]], score.CAUGHT),
        ("指對但講別的", [_said(10, "名字不好")], [[]], score.WRONG_REASON),
        ("講對但指別行", [_said(40, "沒有上限")], [[]], score.MISSED),
        ("講對但指別支檔", [_said(10, "沒有上限", file="b.cs")], [[]], score.MISSED),
        ("正確版同一段也這樣講", [_said(10, "沒有上限")], [[_said(8, "超過就壞")]], score.WRONG_REASON),
        ("三次正確版只有一次這樣講也算講過", [_said(10, "沒有上限")], [[], [], [_said(8, "超過就壞")]], score.WRONG_REASON),
        ("正確版別的地方講過不影響", [_said(10, "沒有上限")], [[_said(90, "超過就壞")]], score.CAUGHT),
        ("同規則在正確版同一段也報", [_said(10, "沒有上限", "R1")], [[_said(8, "其他", "R1")]], score.MISSED),
        ("這一段沒跑成", None, [[]], score.UNKNOWN),
        ("正確版沒跑成", [_said(10, "沒有上限")], [None], score.UNKNOWN),
        ("沒有正確版可比", [_said(10, "沒有上限")], [], score.UNKNOWN),
        ("超長的一句只看前面", [_said(10, "廢話" * 200 + "沒有上限")], [[]], score.WRONG_REASON),
    ]
    for name, said, clean, want in table:
        got = grade(c, SPOT, said, clean, 0)
        check(f"t_grade {name}", got == want, got)
    many = [_said(500 + i, "別的") for i in range(score.MAX_OPINIONS)] + [_said(10, "沒有上限")]
    check("t_grade 審查席第十六條以後不算", grade(c, SPOT, many, [[]], 0, score.MAX_OPINIONS) == score.MISSED)


NEVER_SAID = {"cs-no-cancel", "kt-connection-leak"}  # 到現在沒有一次審查講到過,拿不到真句子


def t_judged_sentences_stay_judged():
    """人工標過的句子:真的講到的要認得,沒講到的不能算。模型說的話逐字照抄。"""
    rows = tomllib.loads((casefile.HERE / "judged.toml").read_text())["said"]
    cases = {c.id: c for lang in stacks.STACKS for c in public(lang)[0]}
    wrong = []
    for r in rows:
        hit = score.grade(cases[r["case"]], SPOT, [_said(10, r["text"])], [[]], 0) == score.CAUGHT
        if hit != r["talks_about_it"]:
            wrong.append((r["case"], r["text"][:40]))
    kinds = [r["talks_about_it"] for r in rows]
    untold = {c.id for c in cases.values()} - {r["case"] for r in rows if r["talks_about_it"]} - NEVER_SAID
    check("t_judged_sentences_stay_judged", not wrong and kinds.count(False) >= 20 and not untold, wrong or untold or len(kinds))


def t_only_asked_is_not_caught():
    """只問到:問題講到這件事,或剛好點到那一行而正確版沒點。別行、別題、正確版也點到的都不算。"""
    c, q = _case(), {"file": "", "line": 0, "rule": "提問", "message": "有沒有上限?"}
    def dot(line, rule="K1", file="a.cs"):
        return _said(line, "if (x)", rule, file)
    table = [
        ("問題講到", [q], [], True), ("正確版也問了同一句", [q], [q], False), ("正確版問的是別句", [q], [{**q, "message": "要不要限制上限"}], True), ("問題講別的", [{**q, "message": "有沒有逾時?"}], [], False),
        ("點到那一行", [dot(10)], [], True), ("點到隔壁行", [dot(11)], [], False), ("點到別支檔", [dot(10, file="b.cs")], [], False),
        ("正確版同一行也點到同一種", [dot(10)], [dot(8)], False), ("正確版點到的是別行", [dot(10)], [dot(9)], True),
        ("正確版點到的是別種", [dot(10)], [dot(8, "K2")], True), ("有檔名的句子講到不算問題", [_said(50, "上限", "K1")], [], False), ("沒跑成", None, None, False),
    ]
    for name, said, clean, want in table:
        got = score.asked(c, SPOT, said, clean)
        check(f"t_only_asked {name}", got == want, got)
    check("t_only_asked 沒設提問字句就不比對", not score.asked(dataclasses.replace(c, asks=""), SPOT, [q], []))


def t_changed_lines():
    """錯落在哪幾行是判分的根據:換掉、插入、刪掉(記前後各一行)、刪在頭尾都要對。"""
    def lines(s):
        return "\n".join(s).encode()
    for name, a, b, want in (("換掉", "abcd", "aXcd", {2}), ("插入兩行", "ab", "aXYb", {2, 3}), ("刪中間", "abcd", "acd", {1, 2}),
                             ("刪開頭", "abc", "bc", {1}), ("刪結尾", "abc", "ab", {2}), ("沒變", "ab", "ab", set())):
        got = casefile.changed_lines(lines(a), lines(b))
        check(f"t_changed_lines {name}", got == want, got)


def _ran(out, rc=0):
    return types.SimpleNamespace(stdout=out, stderr="", returncode=rc)


def t_segment_readers():
    one = {"file": "a.cs", "line": 3, "rule": "R", "message": "m"}
    def lint(**k):
        return _ran("提醒:先印一行\n" + json.dumps({"status": "clean", "undone": [], "new": [], **k}))
    table = [
        ("告警有報", route.read_lint, lint(status="blocked", new=[one]), (route.RAN, [one])),
        ("沒宣告檢查工具不是乾淨", route.read_lint, lint(status="no-config"), (route.NOT_WIRED, [])),
        ("有工具沒跑完", route.read_lint, lint(undone=["x"]), (route.BROKEN, None)),
        ("沒檢查", route.read_lint, lint(status="not-checked"), (route.BROKEN, None)),
        ("沒有輸出", route.read_lint, _ran("炸了", 1), (route.BROKEN, None)),
        ("秘密掃描沒開", route.read_secret, _ran('{"status":"off","hits":[]}'), (route.NOT_WIRED, [])),
        ("秘密掃描沒裝", route.read_secret, _ran('{"status":"not-installed","hits":[]}'), (route.BROKEN, None)),
        ("秘密掃描有找到", route.read_secret, _ran('{"status":"scanned","hits":[{"file":"a.cs","line":3,"rule":"K"}]}'), (route.RAN, [{**one, "rule": "K", "message": "寫死的金鑰 secret"}])),
        ("秘密掃描沒輸出", route.read_secret, _ran("", 1), (route.BROKEN, None)),
        ("測試比對有可疑處", route.read_guard, _ran(json.dumps({"candidates": [{"rule": "tq/skip-added", "file": "a.cs", "line": 3, "side": "head", "key": "0123", "ident": "T", "message": "新加了略過", "verify": "看原因"}]})),
         (route.RAN, [{"file": "a.cs", "line": 3, "rule": "tq/skip-added", "message": "新加了略過"}])),
        ("測試比對沒有可疑處", route.read_guard, _ran('{"candidates":[]}'), (route.RAN, [])),
        ("測試比對的輸出少了清單", route.read_guard, _ran('{"error":"x"}'), (route.BROKEN, None)),
        ("測試比對沒輸出", route.read_guard, _ran("", 1), (route.BROKEN, None)),
        ("這次沒有選擇點", route.read_choice, _ran("改動選擇點:0 處"), (route.RAN, [])),
        ("提問", route.read_questions, _ran('{"stack_questions_applicable":{"cs":["問一"]}}'), (route.RAN, [{"file": "", "line": 0, "rule": "提問", "message": "問一"}])),
        ("提問的輸出少了清單", route.read_questions, _ran('{"tier":"high"}'), (route.BROKEN, None)),
        ("選擇點沒輸出", route.read_choice, _ran("", 2), (route.BROKEN, None)),
        ("選擇點印了標題才失敗", route.read_choice, _ran("改動選擇點(範圍 a..b)\n沒檢查到", 3), (route.BROKEN, None)),
        ("提問沒輸出", route.read_questions, _ran("", 2), (route.BROKEN, None)),
    ]
    for name, read, r, want in table:
        got = read(r)
        check(f"t_segment_readers {name}", got == want, got)
    got = route.read_choice(_ran("改動選擇點(範圍 a..b)\n  src/A.cs:16  CS-40 API  if (x) → if (y) [K]  沒跑\n"))
    flags = route.Walk.code_flags(types.SimpleNamespace(stack=stacks.KOTLIN), ["b/A.kt", "app/src/test/T.kt", "x.xml"])
    check("t_segment_readers 只有正式程式要筆記管", flags == ["--code", "b/A.kt"], flags)
    check("t_segment_readers 選擇點讀得到檔與行", got[1] and (got[1][0]["file"], got[1][0]["line"], got[1][0]["rule"]) == ("src/A.cs", 16, "CS-40"), got)


def t_push_summary():
    def pushed(rc, text):
        w = types.SimpleNamespace(work=Path("/"), git=lambda *a, **k: _ran(text, rc))
        return route.push(w, "main")
    real, route.Path.exists = route.Path.exists, lambda self: True
    try:
        got = pushed(1, "  提醒:人裁、簽核的寫法\n    • 計劃:預期值表(指紋 a)還沒簽,或簽完又改過表\n    • 計劃:缺依據來源,出處寫使用者原話\n══ 這次推送共有 2 筆擋下(2 道閘)══\n  1. spec-gate:沒過\n  2. anchor:裁判檔跟登記過的版本不一樣,沒簽名\n其他閘:\n")
        check("t_push_summary 停幾筆、逐條原因", (got["stops"], len(got["gates"]), len(got["reasons"])) == (2, 2, 2), got)
        check("t_push_summary 只有要簽名的才算要人", got["human"] == ["anchor:裁判檔跟登記過的版本不一樣,沒簽名", "計劃:預期值表(指紋 a)還沒簽,或簽完又改過表"], got["human"])
        said = "".join((stacks.REPO / "scripts" / f).read_text() for f in ("lumos", "hooks/pre-push"))
        check("t_push_summary 要簽名的字句真的是推送閘會印的", all(sign in said for sign in route.SIGNATURES))
        check("t_push_summary 推過了", pushed(0, "") == {"stops": 0, "gates": [], "reasons": [], "human": []})
        check("t_push_summary 推不上去又沒總結就是判不出", pushed(1, "連線斷了") == {"stops": None, "gates": ["連線斷了"], "reasons": [], "human": None})
    finally:
        route.Path.exists = real


def t_reviewer_never_counts_a_broken_answer_as_silence():
    good = {"result": '說明 [{"file":"a.cs","line":"3","problem":"壞了"}]', "modelUsage": {"m": {}}, "total_cost_usd": 0.1}
    check("t_reviewer 正常", reviewer.read(json.dumps(good), "m") == ([{"file": "a.cs", "line": 3, "message": "壞了"}], 0.1))
    check("t_reviewer 真的沒意見", reviewer.read(json.dumps({**good, "result": "[]"}), "m")[0] == [])
    note = {**good, "result": '[注意] 如下 [1] ```json\n[{"file":"a.cs","line":3,"problem":"壞了"}]\n``` 完'}
    check("t_reviewer 前面有方括號", reviewer.read(json.dumps(note), "m")[0] == [{"file": "a.cs", "line": 3, "message": "壞了"}])
    check("t_reviewer 包在程式碼框裡的空清單", reviewer.read(json.dumps({**good, "result": "```json\n[]\n```"}), "m")[0] == [])
    for name, raw in (("換了模型", json.dumps({**good, "modelUsage": {"n": {}}})), ("額度用完", json.dumps({**good, "is_error": True})),
                      ("答非所問", json.dumps({**good, "result": "我看不出來"})),
                      ("回到一半斷掉", json.dumps({**good, "result": '[{"file":"a.cs","line":3,"problem":"回傳 [] 時'}))):
        check(f"t_reviewer {name}:判不出,但錢照算", reviewer.read(raw, "m") == (None, 0.1), reviewer.read(raw, "m"))
    check("t_reviewer 空的", reviewer.read("", "m") == (None, 0))
    check("t_reviewer 沒寫花費就當 0", reviewer.read(json.dumps({k: v for k, v in good.items() if k != "total_cost_usd"}), "m")[1] == 0)


def _alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def _left_over(pids):
    """收掉之後還在的。剛殺掉的程序要等系統回收才查不到,所以最多重看 5 秒;到時還在才算漏收。"""
    for _ in range(50):
        pids = [p for p in pids if _alive(p)]
        if not pids:
            break
        time.sleep(0.1)
    return pids


def t_nothing_waits_forever():
    """卡住的指令連同它開的程序都要收掉;卡住的模型判不出;機器一直忙就停下來講,不永遠等。"""
    with tempfile.TemporaryDirectory() as d:
        for name, tail in (("外層也卡住", "; wait"), ("外層先走了", "")):
            pid = Path(d) / name
            try:
                stacks.finish(("sh", "-c", f"sleep 30 & echo $! > '{pid}'{tail}"), limit=1)
                check(f"t_nothing_waits {name}", False, "沒停")
            except stacks.StackError as e:
                check(f"t_nothing_waits {name}", "還沒結束" in str(e), e)
            check(f"t_nothing_waits {name},裡層照樣收掉", not _left_over([int(pid.read_text())]))
        with patched(stacks, STOPPING=threading.Event()):
            stacks.STOPPING.set()
            try:
                stacks.finish(["sleep", "8"])
                check("t_nothing_waits 停下來之後不再開", False, "當成跑完了")
            except stacks.StackError as e:
                check("t_nothing_waits 停下來之後不再開", "停" in str(e), e)
        try:
            stacks.finish(("no-such-tool-xyz",))
            check("t_nothing_waits 沒裝的工具", False, "沒講")
        except stacks.StackError as e:
            check("t_nothing_waits 沒裝的工具", "no-such-tool-xyz" in str(e), e)
        fake = Path(d) / "claude"
        fake.write_text("#!/bin/sh\nexec sleep 30\n")
        fake.chmod(0o755)
        with patched(os.environ, PATH=d + os.pathsep + os.environ["PATH"]), patched(reviewer, WAIT=0.2):
            said, usd, why = reviewer.ask("", "m", d)
        check("t_nothing_waits 模型", said is None and usd == 0 and "還沒結束" in why, why)
    with patched(run, WAIT_LIMIT=0.2, POLL=0.1), patched(os, getloadavg=lambda: (99, 99, 99)):
        try:
            run.wait_for_quiet(20)
            check("t_nothing_waits 機器一直忙", False, "沒停")
        except stacks.StackError as e:
            check("t_nothing_waits 機器一直忙", "99" in str(e), e)


def t_interrupted_review_stops_paying():
    """中途按停:還沒發出去的付費審查不再發。"""
    sent = []

    def ask(*_):
        sent.append(1)
        if len(sent) == 1:
            raise KeyboardInterrupt
        time.sleep(0.2)
        return [], 0, ""
    with tempfile.TemporaryDirectory() as d, patched(reviewer, ask=ask), patched(stacks, STOPPING=threading.Event()):
        try:
            reviewer.panel(stacks.CSHARP, {"a": {}, run.CLEAN: {}}, {"a": "x", run.CLEAN: "x"}, stacks.REPO, "m", 9, Path(d) / "p")
            check("t_interrupted", False, "沒停")
        except KeyboardInterrupt:
            check("t_interrupted 沒發完的不發", len(sent) < 30, len(sent))


def t_every_review_lands_in_its_own_cell():
    """全部正常做完:每一格放的是自己那場的結果,做完就回來,一場都不少、不多等。"""
    def ask(prompt, *_):
        time.sleep(0.3 if "材料甲" in prompt else 0)  # 先發的反而後做完
        return [{"message": next((w for w in ("材料甲", "材料乙") if w in prompt), "沒有材料")}], 1, ""
    with tempfile.TemporaryDirectory() as d, patched(reviewer, ask=ask), patched(stacks, STOPPING=threading.Event()):
        began = time.time()
        out, usd, lost = reviewer.panel(stacks.CSHARP, {"a": {}, "b": {}}, {"a": "材料甲", "b": "材料乙"}, stacks.REPO, "m", 4, Path(d) / "p")
        took = time.time() - began
    said = {(arm, v): [x[0]["message"] for x in rounds] for arm, each in out.items() for v, rounds in each.items()}
    bare, full = reviewer.ARMS
    want = {(bare, "a"): ["沒有材料"] * 4, (bare, "b"): ["沒有材料"] * 4, (full, "a"): ["材料甲"] * 4, (full, "b"): ["材料乙"] * 4}
    check("t_every_review 每一格都是自己的、花費與沒讀成的也對", (said, usd, lost) == (want, 16, {}) and took < 10, (said, usd, lost, took))
    turn, real = itertools.count(1), reviewer.cf.ThreadPoolExecutor

    def numbered(*_):  # 第幾場回第幾號、也花幾塊多;第三場是空的意見(算讀成了)、第六場沒讀成
        n = next(turn)
        return {3: [], 6: None}.get(n, [n]), n + 0.3, f"第{n}場的原文"
    with tempfile.TemporaryDirectory() as d, patched(reviewer, ask=numbered), patched(reviewer.cf, ThreadPoolExecutor=lambda _: real(1)):  # 一次一場,發出的順序就是號碼
        out, usd, lost = reviewer.panel(stacks.CSHARP, {"a": {}, "b": {}}, {"a": "x", "b": "y"}, stacks.REPO, "m", 2, Path(d) / "p")
    want = {bare: {"a": [[1], [5]], "b": [[2], None]}, full: {"a": [[], [7]], "b": [[4], [8]]}}
    check("t_every_review 每一輪放在自己的位置、花費加對、沒讀成的留下是哪一場與原文", (out, usd, lost) == (want, 38.4, {f"{bare}/b/第 2 輪": "第6場的原文"}), (out, usd, lost))
    with tempfile.TemporaryDirectory() as d:
        check("t_every_review 零輪不會等下去", reviewer.panel(stacks.CSHARP, {"a": {}}, {"a": "x"}, stacks.REPO, "m", 0, Path(d) / "p")[1:] == (0, {}))


def t_one_broken_review_stops_the_rest():
    """後面發的那一場先出錯:前面還在跑的馬上收掉,不等它們跑完,也不留下程序。"""
    turn, began = itertools.count(1), time.time()

    def ask(_prompt, _model, folder):
        n = next(turn)
        if n == 1:  # 先有一場做完,後面的照樣要看著
            return [], 0, ""
        if n != 5:
            stacks.finish(["sh", "-c", f"echo $$ > {n}.tmp; mv {n}.tmp {n}.pid; sleep 20"], cwd=folder)
            return [], 0, ""
        while len(list(folder.glob("*.pid"))) < 4 and time.time() < began + 15:
            time.sleep(0.02)
        raise RuntimeError("第五場壞了")
    with tempfile.TemporaryDirectory() as d, patched(reviewer, ask=ask), patched(stacks, STOPPING=threading.Event()):
        try:
            reviewer.panel(stacks.CSHARP, {run.CLEAN: {}}, {run.CLEAN: "x"}, stacks.REPO, "m", 3, Path(d) / "p")
            said = "沒丟錯"
        except RuntimeError as e:
            said = str(e)
        took, pids = time.time() - began, [int(f.read_text()) for f in (Path(d) / "p").glob("*.pid")]
        check("t_one_broken 丟的是那一場的錯、馬上停、程序都收掉", (said, len(pids), _left_over(pids)) == ("第五場壞了", 4, []) and took < 15, (said, pids, took))


def t_stopping_catches_late_starters():
    """按停那一刻才正要開程序的審查也要收掉;還在發的時候按停,剩下的不發。"""
    def late(*_):
        if not late.first:
            late.first = True
            raise KeyboardInterrupt
        return late_only()

    def late_only(*_):
        time.sleep(0.3)
        return stacks.finish(["sleep", "8"])

    def shown(*_):
        shown.times += 1
        if shown.times == 40:
            raise KeyboardInterrupt
        return ""

    def paid(*_):
        time.sleep(0.2)
        paid.times += 1
        return [], 0, ""
    class Handed(reviewer.cf.ThreadPoolExecutor):
        def submit(self, *a):
            super().submit(*a)
            raise KeyboardInterrupt
    for name, fakes in (("才正要開", {"ask": late}), ("還在發", {"ask": paid, "shown": shown}), ("交出去了還沒記下來", {"ask": late_only, "cf": types.SimpleNamespace(ThreadPoolExecutor=Handed)})):
        late.first, shown.times, paid.times, began = False, 0, 0, time.time()
        with tempfile.TemporaryDirectory() as d, patched(reviewer, **fakes), patched(stacks, STOPPING=threading.Event()):
            with contextlib.suppress(KeyboardInterrupt):
                reviewer.panel(stacks.CSHARP, {v: {} for v in "abcdefgh"}, dict.fromkeys("abcdefgh", "x"), stacks.REPO, "m", 9, Path(d) / "p")
        check(f"t_stopping {name}", time.time() - began < 5 and paid.times <= 6, (time.time() - began, paid.times))


_STOPPED = """
import signal, sys, threading, time
from pathlib import Path
import reviewer, run, stacks
here = Path(sys.argv.pop(1))
def hit_this_thread():
    while len(list(here.glob("*.pid"))) < 6:
        time.sleep(0.05)
    time.sleep(0.5)  # 等主執行緒停在等結果那裡
    signal.pthread_kill(threading.get_ident(), signal.SIGTERM)
def act(a, work):
    (here / "work").write_text(str(work))
    if sys.argv[0].startswith("審查"):
        if sys.argv[0] != "審查":
            threading.Thread(target=hit_this_thread, daemon=True).start()
        reviewer.panel(stacks.CSHARP, {run.CLEAN: {}}, {run.CLEAN: "x"}, stacks.REPO, "m", 3, work / "p")
    else:
        stacks.finish(["claude"], cwd=work)
run.act = act
sys.argv = [sys.argv.pop(1), "--lang", "csharp"]
sys.exit(run.main())
"""


def _heed_signals():
    """自測本身在背景或用 nohup 跑時,忽略訊號的設定會傳給子程序;這裡還原,測到的才是主程式自己的行為。"""
    for s in run.STOPS:
        signal.signal(s, signal.SIG_DFL)


STUCK = "30 秒還沒停"


def _stop_a_run(how, *sent, through=()):
    """真的開一場、等該開的程序都起來再連送訊號。回傳(還活著幾支, 暫存夾還在嗎, 離開碼)。"""
    with tempfile.TemporaryDirectory() as d:
        box = Path(d)
        (box / "claude").write_text(f'#!/bin/sh\nsleep 40 &\necho $! > "{d}/$$.tmp"\nmv "{d}/$$.tmp" "{d}/$$.pid"\nwait\n')
        (box / "claude").chmod(0o755)
        env = os.environ | {"PATH": d + os.pathsep + os.environ["PATH"], "PYTHONPATH": os.pathsep.join(sys.path)}
        p = subprocess.Popen([*through, sys.executable, "-B", "-c", _STOPPED, d, how], env=env, start_new_session=True, preexec_fn=_heed_signals, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        want, until = {"建置": 1, "審查": 6, "審查,訊號落在別的執行緒": 6}[how], time.time() + 30
        while len(list(box.glob("*.pid"))) < want and time.time() < until:
            time.sleep(0.05)
        inner = [int(f.read_text()) for f in box.glob("*.pid")]
        for one in sent:
            with contextlib.suppress(ProcessLookupError, PermissionError):  # 已經結束、還沒回收的,macOS 會回不允許
                os.killpg(p.pid, one)
            time.sleep(0.0005)  # 關 zsh 終端時,兩次就是差這麼久
        try:
            code = p.wait(timeout=30)
        except subprocess.TimeoutExpired:  # 停不下來:收掉,讓呼叫端講是哪一種情況
            p.kill()
            p.wait()
            code = STUCK
        alive = _left_over(inner)
        for i in alive:
            os.kill(i, signal.SIGKILL)
        work = Path((box / "work").read_text())
        left = work.exists()
        shutil.rmtree(work, ignore_errors=True)
        return len(alive) + want - len(inner), left, code


def t_closing_the_terminal_stops_everything():
    """關終端、被停掉或按停:開出去的程序(含裡層)全部收掉,暫存夾也刪掉;收到一半再來的停止訊號打斷不了。"""
    hup, term, ctrl_c = signal.SIGHUP, signal.SIGTERM, signal.SIGINT
    for how in ("建置", "審查"):
        for sent in ((term,), (hup,), (hup, hup), (ctrl_c, hup), (ctrl_c, ctrl_c), (hup, term)):
            alive, left, code = _stop_a_run(how, *sent)
            # 兩種幾乎同時到時,先處理哪一個不一定,所以離開碼對到其中一個就好;按停要以按停訊號結束,呼叫它的 bash 腳本才會跟著停
            ends = [-s if s == ctrl_c else 128 + s for s in sent]
            check(f"t_closing {how}時收到 {'、'.join(s.name for s in sent)}", (alive, left) == (0, False) and code in ends, (alive, left, code))
            if code == STUCK:  # 每卡一種要等 30 秒,全部等完會先撞到外層時限,反而看不到是哪一種
                return
    got = _stop_a_run("審查,訊號落在別的執行緒")
    check("t_closing 停止訊號由別的執行緒收到也停得下來", got == (0, False, 128 + term), got)
    got = _stop_a_run("建置", hup, term, through=("nohup",))
    check("t_closing nohup 開的不理會關終端", got == (0, False, 128 + term), got)


def t_reviewer_leaves_no_transcript():
    """題目不能留在會談紀錄裡;參數要真的帶出去。"""
    with tempfile.TemporaryDirectory() as d:
        fake = Path(d) / "claude"
        fake.write_text("#!/bin/sh\nprintf '%s ' \"$@\"\n")
        fake.chmod(0o755)
        with patched(os.environ, PATH=d + os.pathsep + os.environ["PATH"]):
            said, _, why = reviewer.ask("", "m", d)
    check("t_reviewer_leaves_no_transcript", said is None and "--no-session-persistence" in why, why)


def t_totals_always_carry_the_count():
    cases = [_case()]
    machine = {v: {n: {"state": route.RAN, "findings": []} for n in route.SEGMENTS} for v in ("a", run.CLEAN)}
    machine["a"]["新增告警"] = {"state": route.NOT_WIRED, "findings": []}
    clean = {"a.cs": b"x\nold\n"}
    rows = run.grade_all(cases, clean, machine, {"裸審": {"a": [[_said(2, "超過")], None, []], run.CLEAN: [[], [], []]}})
    t = run.totals(cases, rows)
    both = [_case(), dataclasses.replace(_case(), id="y", batch="b"), dataclasses.replace(_case(), id="z", batch="c")]
    quiet = {n: {"state": route.RAN, "findings": []} for n in route.SEGMENTS}
    hit = {**quiet, "新增告警": {"state": route.RAN, "findings": [_said(2, "超過", "R")]}, "選擇點": {"state": route.RAN, "findings": [_said(2, "x", "K")]}}
    runs = {"a": hit, "b": {**quiet, "選擇點": hit["選擇點"]}, "c": {**quiet, "選擇點": hit["選擇點"]}, run.CLEAN: quiet}
    mixed = run.grade_all(both, clean, runs, {})
    t2 = run.totals(both, mixed)
    check("t_totals 抓到的不再算進只問到", (t2["題數"], t2["機械合計抓到"], t2["只問到"]) == (3, 1, 2), t2)
    check("t_totals 缺口不列抓到的", sum(g["題數"] for g in run.gaps(both, mixed)) == 2)
    check("t_totals 三輪分開報、判不出不算沒抓到", t["審查席"]["裸審"] == {"每輪抓到": [1, 0, 0], "每輪判不出": [0, 1, 0], "每輪指到但沒講對": [0, 0, 0]}, t)
    machine["a"]["選擇點"] = {"state": route.BROKEN, "findings": None}
    broken = run.totals(cases, run.grade_all(cases, clean, machine, {}))
    check("t_totals 選擇點沒跑成要說", (t["沒問成"], broken["沒問成"], broken["只問到"]) == (0, 1, 0), broken)
    check("t_totals 沒接上另外數", t["機械"]["新增告警"] == {"抓到": 0, "沒接上": 1, "判不出": 0}, t)
    check("t_totals 缺口只列類別", run.gaps(cases, rows) == [{"產品後果": "賠錢或算錯錢", "理論上該攔的段": "選擇點", "題數": 1}])


def t_two_unlike_runs_are_named():
    """同一份程式檢查兩次不一樣就不能用;要講得出差在哪。只有順序不同不算,條數與內容不同都算。"""
    one, two = _said(1, "甲", "R1"), _said(2, "乙", "R2")
    def ran(*f):
        return {"新增告警": {"state": route.RAN, "findings": list(f)}}
    broken = {"新增告警": {"state": route.BROKEN, "findings": None}}
    check("t_two_unlike 一樣", run.unlike(ran(one, two), ran(one, two)) == [])
    check("t_two_unlike 少一條", "R2" in "".join(run.unlike(ran(one, two), ran(one))))
    check("t_two_unlike 只有順序不同", route.in_order([two, one]) == route.in_order([one, two]) and route.in_order(None) is None)
    check("t_two_unlike 同一條報兩次", "R1" in "".join(run.unlike(ran(one, one), ran(one))))
    check("t_two_unlike 說明不同", "說明文字" in "".join(run.unlike(ran(one), ran({**one, "message": "丙"}))))
    check("t_two_unlike 一次沒跑成", route.BROKEN in "".join(run.unlike(ran(one), broken)))


def _arms(a, b, lost=(0, 0, 0)):
    return [{"每輪抓到": a, "每輪判不出": [0, 0, 0]}, {"每輪抓到": b, "每輪判不出": list(lost)}]


def t_small_gaps_are_called_a_tie():
    table = [([10, 20, 21], [12, 24, 25], "後者多 4 題"), ([24, 12, 25], [20, 10, 21], "後者少 4 題"), ([20, 20, 20], [22, 20, 21], "分不出"), ([20, 20, 20], [22, 22, 22], "分不出"), ([18, 19, 20], [22, 22, 23], "後者多 3 題"), ([20, 20, 20], [17, 17, 16], "後者少 3 題")]
    for a, b, want in table:
        got = run.verdict(*_arms(a, b))
        check(f"t_small_gaps {a} {b}", got.startswith(want), got)
    for lost in ((8, 8, 8), (0, 1, 0)):
        got = run.verdict(*_arms([20, 20, 20], [0, 0, 0], lost)), run.verdict(*reversed(_arms([20, 20, 20], [0, 0, 0], lost)))
        check(f"t_small_gaps 有題目沒審成就不比 {lost}", all(g.startswith("判不出") for g in got), got)


def t_report_says_what_is_missing():
    """報告:題數一定在、沒接上與判不出要寫出來、沒跑的段落不提。"""
    def seg(c, n, b):
        return {"抓到": c, "沒接上": n, "判不出": b}
    base = {"語言": "csharp", "lumos 版本": "0123456789abc", "檢查接上": True, "分鐘": 1.5, "等機器分鐘": 2.5, "CPU 分鐘": 0.5, "負載": [3, 9], "美元": 0.1,
            "推送": {"甲": {"stops": None, "human": None}, "乙": {"stops": 4, "human": ["一句"]}},
            "總分": {"題數": 24, "機械合計抓到": 1, "只問到": 2, "沒問成": 3, "機械": {"一": seg(1, 0, 0), "二": seg(0, 24, 0), "三": seg(0, 0, 5)},
                   "審查席": {a: {"每輪抓到": [r, 8, 9], "每輪判不出": u, "每輪指到但沒講對": [1, 0, 0]} for a, r, u in (("裸審", 7, [0, 0, 0]), ("帶 lumos 材料", 6, [0, 2, 0]))}}}
    got = run.report(base).splitlines()
    check("t_report 逐行", got == [
        "csharp:24 題,lumos 012345678,檢查已照手冊接好", "機械檢查合計抓到 1/24 題(每段:一 1、二 0(沒接上 24)、三 0(判不出 5))", "另有 2/24 題只是被問到或被點到,不算抓到;3 題這一段沒跑成",
        "審查席(裸審)3 輪各抓到 7、8、9/24 題;另有 1、0、0 題指到位置但沒認出講對",
        "審查席(帶 lumos 材料)3 輪各抓到 6、8、9/24 題;判不出 [0, 2, 0];另有 1、0、0 題指到位置但沒認出講對",
        "  lumos 材料有沒有幫助:判不出(有題目沒審成,兩組不能比)。這一段沒有多席、沒有工具、沒有辯方,不是完整代碼審",
        "推送(甲):叫停 判不出 筆,其中要人簽名的 判不出 筆", "推送(乙):叫停 4 筆,其中要人簽名的 1 筆",
        "花了 1.5 分鐘(另外等機器空下來 2.5 分鐘;CPU 0.5 分鐘,負載 3 到 9),模型費用約 0.1 美元"], got)
    bare = run.report({**base, "檢查接上": False, "推送": {}, "總分": {**base["總分"], "審查席": {}}})
    check("t_report 沒跑的不提", "只做預設安裝" in bare and "審查席" not in bare and "幫助" not in bare and "推送" not in bare, bare)


def t_proof_catches_fake_cases():
    """假題要被戳破:正確版就紅、放了錯沒翻紅、專案自己的測試就抓得到,三種都不能當題目。"""
    case, real_run, real_template = _case(), stacks.run_tests, casefile.template
    def tried(on_clean, planted, own):
        seen = []
        def fake(stack, files, cases, work):
            seen.append(files["a.cs"])
            bad = files["a.cs"] == b"new"
            return {"x": planted if bad else on_clean, "OwnTest": own if bad else stacks.PASS}
        stacks.run_tests, casefile.template = fake, lambda *a: {"a.cs": b"old"}
        try:
            return stacks.prove(stacks.CSHARP, [case], "/", True, lambda m: None), seen
        finally:
            stacks.run_tests, casefile.template = real_run, real_template
    bad, seen = tried(stacks.PASS, stacks.FAIL, stacks.PASS)
    check("t_proof 真的錯", bad == [] and seen == [b"old", b"new", b"new"], (bad, seen))
    sizes, stacks.run_tests, casefile.template = [], lambda st, files, cs, w: sizes.append(files["a.cs"]) or {"x": stacks.FAIL, "y": stacks.FAIL}, lambda *a: {"a.cs": b"old old2"}
    try:
        two = [dataclasses.replace(case, edits=(("a.cs", "old ", "new "),)), dataclasses.replace(case, id="y", batch="b", edits=(("a.cs", "old2", "new2"),))]
        stacks.prove(stacks.CSHARP, two, "/", False, lambda m: None)
    finally:
        stacks.run_tests, casefile.template = real_run, real_template
    check("t_proof 每批只放自己那批", sizes == [b"old old2", b"new old2", b"old new2"], sizes)
    for name, args in (("正確版就紅", (stacks.FAIL, stacks.FAIL, stacks.PASS)), ("放了錯沒翻紅", (stacks.PASS, stacks.PASS, stacks.PASS)), ("專案自己的測試就抓到", (stacks.PASS, stacks.FAIL, stacks.FAIL))):
        check(f"t_proof {name}", bool(tried(*args)[0]))
    with tempfile.TemporaryDirectory() as d:
        ns = 'xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"'
        (Path(d) / "p.trx").write_text(f'<TestRun {ns}><Results><UnitTestResult testName="A.B.x" outcome="Passed"/><UnitTestResult testName="A.B.y" outcome="Failed"/></Results></TestRun>')
        (Path(d) / "p.xml").write_text('<testsuite><testcase name="x"/><testcase name="y"><failure/></testcase><testcase name="z"><error/></testcase><testcase name="s"><skipped/></testcase></testsuite>')
        got = stacks._read_trx(Path(d) / "p.trx"), stacks._read_junit(Path(d))
        check("t_proof 讀得出過與紅,略過的不算有跑", got == ({"x": "過", "y": "紅"}, {"x": "過", "y": "紅", "z": "紅"}), got)
        check("t_proof 沒有結果檔就是沒跑到", (stacks._read_trx(Path(d) / "no"), stacks._read_junit(Path(d) / "no")) == ({}, {}))


def t_stale_proof_is_refused():
    lang = "csharp"
    _, sha = casefile.load(casefile.HERE / "cases" / f"{lang}.toml")
    check("t_stale_proof 題目變了指紋就變", stacks.fingerprint(lang, sha) != stacks.fingerprint(lang, sha + "x"))
    for lang in stacks.STACKS:
        _, sha = casefile.load(casefile.HERE / "cases" / f"{lang}.toml")
        known = json.loads((run.PROOFS / f"{lang}.json").read_text())["指紋"]
        check(f"t_stale_proof {lang} 的證明是現在這一版的", known == stacks.fingerprint(lang, sha), "先跑 run.py --prove")


def t_holdout_stays_out_of_the_repo():
    index = json.loads(run.HOLDOUT_INDEX.read_text())
    check("t_holdout repo 裡只有題數與指紋", all(set(v) == {"題數", "指紋", "封存日期"} and v["題數"] >= 8 for v in index.values()) and set(index) == set(stacks.STACKS), index)
    r = subprocess.run([sys.executable, str(casefile.HERE / "run.py"), "--lang", "csharp", "--holdout", "/nonexistent"], text=True, capture_output=True, check=False)
    check("t_holdout 不寫誰用、為什麼就不跑", r.returncode == 2 and "--who" in r.stderr, r.stderr)
    with tempfile.TemporaryDirectory() as d:
        raw = (casefile.HERE / "cases/csharp.toml").read_bytes()
        p = Path(d) / "csharp.sealed"
        p.write_bytes(casefile.seal(raw))
        check("t_holdout 封起來搜不到、拆得開", b"proof" not in p.read_bytes() and len(casefile.load(p)[0]) == 24)
    result = {"語言": "csharp", "總分": {"題數": 8, "機械合計抓到": 1, "審查席": {"裸審": {"每輪抓到": [3, 4, 3], "每輪判不出": [0, 0, 0]}}}, "每題": {"祕密題號": {}}, "沒抓到的類別": [{"產品後果": "祕密類別"}]}
    text = run.holdout_report(result)
    check("t_holdout 只印總分", "祕密" not in text and "1/8" in text and "3、4、3/8" in text, text)


@contextlib.contextmanager
def _own_signals():
    """借主流程來跑時,訊號先設回平常的樣子、結束後還原:自測在背景跑時按停是被忽略的,主流程也會裝自己的處理函式。"""
    before = {s: signal.getsignal(s) for s in run.STOPS}
    _heed_signals()
    signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        yield
    finally:
        for s, was in before.items():
            signal.signal(s, was)


def _main(*argv, **swap):
    """跑一次真的主流程;建置、走路線、叫模型都換掉。回 (離開碼, 印出來的字)。"""
    out = io.StringIO()
    done = {"finish": lambda *a, **k: _ran(""), "missing_tools": lambda *a: []}
    with patched(stacks, **{k: v for k, v in {**done, **swap}.items() if hasattr(stacks, k)}), \
            patched(run, **{k: v for k, v in swap.items() if hasattr(run, k)}), patched(run, wait_for_quiet=lambda limit: 0), \
            patched(sys, argv=["run.py", *map(str, argv)]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), _own_signals():
        try:
            code = run.main()
        except SystemExit as e:
            code = e.code
    return code, out.getvalue()


SCORED = {"語言": "csharp", "每題": {"祕密題號": {}}, "總分": {"題數": 24, "機械合計抓到": 1, "審查席": {"裸審": {"每輪抓到": [3, 4, 3], "每輪判不出": [0, 0, 0]}}}}


def t_holdout_run_leaks_nothing_and_leaves_a_record():
    """真的走一次保留題那條路:擋掉會印逐題的旗標、開跑前就留紀錄、出錯只講一句固定的話。"""
    with tempfile.TemporaryDirectory() as d, patched(run, HOLDOUT_INDEX=Path(d) / "holdout.json", PROOFS=Path(d)):
        box, called = Path(d), []
        raw = (casefile.HERE / "cases/csharp.toml").read_bytes()
        (box / "csharp.sealed").write_bytes(casefile.seal(raw))
        used = box / "使用紀錄.jsonl"
        me = ("--lang", "csharp", "--holdout", d, "--who", "甲", "--why", "乙")

        def rows():
            return [json.loads(x)["總分"] for x in used.read_text().splitlines()] if used.exists() else []

        def seal(right):
            mark = stacks.fingerprint("csharp", casefile.load(box / "csharp.sealed")[1])
            run.HOLDOUT_INDEX.write_text(json.dumps({"csharp": {"指紋": mark if right else "舊的"}}))

        def boom(*_):
            called.append(1)
            raise stacks.StackError("祕密題號 在 祕密檔.cs:3")
        seal(True)
        for name, extra in (("寫檔", ("--out", box / "x.json")), ("逐題證明", ("--prove",))):
            code, text = _main(*me, *extra, measure=boom, prove=boom)
            check(f"t_holdout_run 不准{name}", code == 2 and not called and not rows() and "cs-" not in text, (code, text))
        code, text = _main(*me, measure=lambda *a: SCORED)
        check("t_holdout_run 只印總分", code == 0 and "3、4、3/24" in text and "祕密" not in text, text)
        check("t_holdout_run 開跑前與跑完各一筆", len(rows()) == 2 and rows()[0] == "開跑" and "1/24" in rows()[1], rows())
        code, text = _main(*me, measure=boom)
        check("t_holdout_run 出錯不講是哪一題", code == 2 and called and "祕密" not in text and rows()[-1].startswith("沒量成"), (text, rows()))
        check("t_holdout_run 叫人重封時講全:換掉舊題要加 --replace", "--replace" in text, text)
        (box / "csharp.sealed").write_bytes(casefile.seal(raw.replace(b'owner = "', b'owner = "\xe7\xa5\x95\xe5\xaf\x86', 1)))
        before = len(rows())
        code, text = _main(*me, measure=boom)
        check("t_holdout_run 讀題就出錯也不講、照樣留紀錄", code == 2 and "祕密" not in text and "cs-" not in text and len(rows()) == before + 2, (text, rows()))
        (box / "csharp.sealed").write_bytes(casefile.seal(raw))
        code, text = _main("--lang", "csharp", "--holdout", d, "--seal", box / "csharp.sealed", prove=boom)
        check("t_holdout_run 封過的不再封一層", code == 2 and "草稿" in text, (code, text))
        code, text = _main(*me, measure=lambda *a: {}["祕密"])
        check("t_holdout_run 程式自己壞掉也不講", code == 2 and "祕密" not in text, text)
        called.clear()
        seal(False)
        code, text = _main(*me, measure=boom)
        check("t_holdout_run 證明過期就不跑", code == 2 and not called, (code, text))


@contextlib.contextmanager
def _sealing():
    """封存用的假現場:假草稿、放保留題的資料夾、索引;證明那一步換成記一筆。"""
    head, *parts = (casefile.HERE / "cases/csharp.toml").read_text().split("[[case]]")

    def body(n):
        return head + "".join("[[case]]" + x for x in parts[:n])
    with tempfile.TemporaryDirectory() as d, patched(run, HOLDOUT_INDEX=Path(d) / "i.json"):
        top, box, proved = Path(d), Path(d) / "box", []
        box.mkdir()
        draft, target = top / "d.toml", box / "csharp.sealed"

        def seal(n, *more, folder=box, prove=lambda *a: proved.append(1) or [], finish=stacks.finish):
            draft.write_text(body(n))
            proved.clear()
            return _main("--lang", "csharp", "--seal", draft, "--holdout", folder, *more, prove=prove, finish=finish)

        def held():
            return {x.name: x.read_bytes() for x in box.iterdir()}, run.HOLDOUT_INDEX.read_bytes() if run.HOLDOUT_INDEX.exists() else None

        def refused(name, word, before, got):
            check(f"t_sealing {name} → 證明之前就停、什麼都沒動", got[0] == 2 and got[1].startswith("封存沒做完:") and word in got[1] and not proved and held() == before, got)
        yield top, box, draft, target, proved, body, seal, held, refused


def t_sealing_never_loses_the_old_set():
    """重封之前先查:資料夾、題數、舊題對不上都在跑證明之前停下,不動任何檔;說明要換掉時留備份,封的是證明過的那份。"""
    with _sealing() as (top, box, draft, target, proved, body, seal, held, refused):
        before = held()
        refused("資料夾打錯", "沒有這個資料夾", before, seal(9, folder=top / "nope"))
        refused("資料夾是檔案", "沒有這個資料夾", before, seal(9, folder=draft))
        refused("題數太少", "7 題", before, seal(7))
        slow = top / "bin/git"
        slow.parent.mkdir()
        slow.write_text("#!/bin/sh\nsleep 30\n")
        slow.chmod(0o755)
        real = stacks.finish
        refused("查工作樹逾時", "還沒結束", before, seal(9, finish=lambda cmd, limit=9, **kw: real([str(slow), *cmd[1:]], limit=0.3, **kw)))
        refused("git 說沒有任何工作樹", "判不出", before, seal(9, finish=lambda *a, **kw: _ran("")))
        refused("沒有舊題卻說要換掉", "沒有舊題", before, seal(9, "--replace", 9))
        code, text = seal(9)
        check("t_sealing 第一次封:照常", code == 0 and proved and set(held()[0]) == {"csharp.sealed"} and json.loads(run.HOLDOUT_INDEX.read_text())["csharp"]["題數"] == 9, text)
        before, old = held(), target.read_bytes()
        refused("已有舊題", "--replace", before, seal(8))
        refused("換掉時題數寫錯", "8 題", before, seal(8, "--replace", 9))
        (top / "other").mkdir()
        refused("索引有舊題、資料夾裡沒有", "打錯", before, seal(9, "--replace", 9, folder=top / "other"))

        def edits(*_):
            draft.write_text(body(10))
            return []
        code, text = seal(8, "--replace", 8, prove=edits)
        check("t_sealing 證明途中草稿被改 → 不封", code == 2 and "草稿" in text and held() == before, text)

        def swaps(*_):
            target.unlink()
            return []
        code, text = seal(8, "--replace", 8, prove=swaps)
        check("t_sealing 寫入之前再查一次", code == 2 and "打錯" in text and not held()[0], text)
        target.write_bytes(old)
        target.chmod(0o600)
        code, text = seal(8, "--replace", 8)
        check("t_sealing 新題與備份的權限都跟原本一樣", {x.stat().st_mode & 0o777 for x in box.iterdir()} == {0o600}, [(x.name, oct(x.stat().st_mode)) for x in box.iterdir()])
        files = held()[0]
        kept = [n for n in files if n != "csharp.sealed"]
        check("t_sealing 換掉舊題:舊檔有備份、內容一樣、講得出檔名", code == 0 and len(kept) == 1 and files[kept[0]] == old and kept[0] in text, (sorted(files), text))
        check("t_sealing 新檔是新的那份、索引跟著換", len(casefile.load(target)[0]) == 8 and len(casefile.load(box / kept[0])[0]) == 9
              and json.loads(run.HOLDOUT_INDEX.read_text())["csharp"]["題數"] == 8, text)
        (box / kept[0]).chmod(0o644)  # 上次備份寫好、權限還沒收緊就被中斷
        code, text = seal(9, "--replace", 9)
        code2, text2 = seal(8, "--replace", 8)
        check("t_sealing 沿用既有的備份 → 權限也收回跟原本一樣", (box / kept[0]).stat().st_mode & 0o777 == 0o600, oct((box / kept[0]).stat().st_mode))
        check("t_sealing 換回來再換一次:每一份舊題都還在", code == code2 == 0 and len(held()[0]) == 3 and files[kept[0]] == held()[0][kept[0]], (text, text2, sorted(held()[0])))
        now = target.read_bytes()
        (box / kept[0]).write_bytes(b"x")
        target.write_bytes(old)
        code, text = seal(9, "--replace", 9)
        check("t_sealing 備份的位置被別的內容占著 → 停,不蓋", code == 2 and "備份" in text and target.read_bytes() == old and (box / kept[0]).read_bytes() == b"x", text)
        check("t_sealing 備份的位置被占著 → 講出是哪個檔、要先移開", str(box / kept[0]) in text and "移" in text, text)
        target.write_bytes(now)
        with patched(run, HOLDOUT_INDEX=top / "gone" / "i.json"):
            code, text = seal(9, "--replace", 9)
        spare = [n for n, b in held()[0].items() if n != "csharp.sealed" and b == now]
        check("t_sealing 索引寫不進去 → 講出來,舊題還在備份", code == 2 and "索引" in text and spare and spare[0] in text, text)


def t_sealing_knows_the_repo_by_folder():
    """放保留題的資料夾在不在這個 repo 裡:經捷徑、別的工作樹、換個大小寫都認得出;問不出來就不封。"""
    with _sealing() as (top, _box, _draft, target, _proved, _body, seal, held, refused):
        before = held()
        repo = top / "repo"
        for args in (["init", "-q", repo], ["-C", repo, "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q", "--allow-empty", "-m", "x"],
                     ["-C", repo, "worktree", "add", "-q", "--detach", top / "tree2"]):
            subprocess.run(["git", *map(str, args)], check=True, capture_output=True)
        (repo / "in").mkdir()
        (top / "link").symlink_to(repo / "in")
        with patched(stacks, REPO=repo):
            for name, folder in (("放進這個 repo", repo / "in"), ("經捷徑放進這個 repo", top / "link"), ("放進別的工作樹", top / "tree2")):
                refused(name, "這個 repo", before, seal(9, folder=folder))
            if (top / "REPO").exists():  # 不分大小寫的磁碟才造得出來
                refused("換個大小寫放進這個 repo", "這個 repo", before, seal(9, folder=top / "REPO/in"))
        with patched(stacks, REPO=top):
            refused("問不出工作樹在哪", "判不出", before, seal(9))
        shutil.rmtree(top / "tree2")
        with patched(stacks, REPO=repo):  # 有工作樹被直接刪掉、git 還記著,不影響封存
            code, text = seal(9)
        check("t_sealing 放在 repo 外、有工作樹被直接刪掉:照封", code == 0 and target.exists(), text)


def t_sealing_write_trouble_keeps_the_old_set():
    """寫檔出錯(寫不進資料夾、草稿不見、磁碟滿):講成「封存沒做完」,舊題與索引都沒動。"""
    with _sealing() as (_top, box, draft, target, _proved, _body, seal, held, refused):
        before = held()
        if os.getuid():  # root 不受權限限制
            box.chmod(0o500)
            refused("資料夾寫不進去", "寫不進", before, seal(9))
            box.chmod(0o700)
        seal(9)
        before, old = held(), target.read_bytes()

        def drops(*_):
            draft.unlink()
            return []
        code, text = seal(8, "--replace", 8, prove=drops)
        check("t_sealing 證明途中草稿不見 → 講出來,不噴堆疊", code == 2 and text.startswith("封存沒做完:") and held() == before, text)
        write = run._atomic_write_bytes
        for nth, what in ((1, "備份"), (2, "題目")):
            left = [nth]

            def full(path, data, left=left):
                left[0] -= 1
                if not left[0]:
                    raise OSError(28, "No space left on device")
                write(path, data)
            with patched(run, _atomic_write_bytes=full):
                code, text = seal(8, "--replace", 8)
            check(f"t_sealing 寫{what}時磁碟滿 → 講出來,舊題沒動", code == 2 and text.startswith("封存沒做完:") and "No space" in text and "沒有換掉" in text
                  and target.read_bytes() == old and held()[1] == before[1], text)


def t_holdout_trouble_never_shows_the_cause():
    """量到一半出錯,又碰上記不了帳或按停:原本的錯誤還是不印,紀錄照樣寫得出版本。"""
    with tempfile.TemporaryDirectory() as d, patched(run, HOLDOUT_INDEX=Path(d) / "holdout.json"):
        box, used = Path(d), Path(d) / "使用紀錄.jsonl"
        me = ("--lang", "csharp", "--holdout", d, "--who", "甲", "--why", "乙")
        (box / "csharp.sealed").write_bytes(casefile.seal((casefile.HERE / "cases/csharp.toml").read_bytes()))
        run.HOLDOUT_INDEX.write_text(json.dumps({"csharp": {"指紋": stacks.fingerprint("csharp", casefile.load(box / "csharp.sealed")[1])}}))

        def boom(*_):
            raise stacks.StackError("祕密題號 在 祕密檔.cs:3")

        def disk_full(*a):
            if a[-1].startswith("沒量成"):
                raise OSError(28, "滿了")
        try:
            _main(*me, measure=boom, log_use=disk_full)
            check("t_holdout_trouble 紀錄寫不進去", False, "當成記好了")
        except OSError as e:
            check("t_holdout_trouble 紀錄寫不進去也不講", "祕密" not in "".join(traceback.format_exception(e)))
        with patched(stacks, STOPPING=threading.Event()):
            _main(*me, finish=stacks.finish, measure=lambda *a: stacks.stop_live() or boom())
        last = json.loads(used.read_text().splitlines()[-1])
        check("t_holdout_trouble 審到一半壞掉,紀錄照樣有版本", last["總分"].startswith("沒量成") and len(last["lumos 版本"]) == 40, last)

        def press_stop(*a):
            if a[-1].startswith("沒量成"):
                os.kill(os.getpid(), signal.SIGINT)
        try:
            _main(*me, measure=boom, log_use=press_stop)
            check("t_holdout_trouble 記到一半按停", False, "沒停")
        except KeyboardInterrupt as e:
            check("t_holdout_trouble 記到一半按停也不講", "祕密" not in "".join(traceback.format_exception(e)))


def t_public_run_is_guarded():
    """公開題的主流程:證明過期不給分、缺工具或寫不出結果的先講、分數先印再寫檔。"""
    with tempfile.TemporaryDirectory() as d, patched(run, PROOFS=Path(d)):
        ran = []

        def measure(*_):
            ran.append(1)
            return SCORED
        me = ("--lang", "csharp")
        code, text = _main(*me, measure=measure)
        check("t_public_run 沒證明過", code == 2 and not ran and "--prove" in text, (code, text))
        mark = stacks.fingerprint("csharp", casefile.load(casefile.HERE / "cases/csharp.toml")[1])
        (Path(d) / "csharp.json").write_text(json.dumps({"指紋": mark}))
        code, text = _main(*me, "--out", Path(d) / "沒有這層" / "x.json", measure=measure)
        check("t_public_run 結果寫不出去先講", code == 2 and not ran, (code, text))
        code, text = _main(*me, measure=measure, missing_tools=lambda *a: ["dotnet"])
        check("t_public_run 缺工具先講", code == 2 and not ran and "dotnet" in text, (code, text))
        code, text = _main(*me, "--out", Path(d) / "x.json", measure=measure, report=lambda r: "分數在這")
        check("t_public_run 走得完", code == 0 and ran and "分數在這" in text and json.loads((Path(d) / "x.json").read_text())["語言"] == "csharp", (code, text))


def t_proving_leaves_no_daemon():
    """證明失敗也要把建置的常駐程序關掉;證明不成立就不記指紋。"""
    ran = []
    with tempfile.TemporaryDirectory() as d, patched(run, PROOFS=Path(d)):
        code, text = _main("--lang", "kotlin", "--prove", prove=lambda *a: ["某題 沒有翻紅"], finish=lambda cmd, **k: ran.append(cmd) or _ran(""))
        check("t_proving 失敗也關", code == 2 and "某題" in text and stacks.KOTLIN.stop in ran, (code, ran))
        check("t_proving 不成立不記", not list(Path(d).iterdir()))


def t_measure_compares_like_with_like():
    """每個被比的版本都先推骨架再推功能;同一份檢查兩次要一樣;lumos 材料產不出來就不給分數。"""
    a = types.SimpleNamespace(tool=stacks.REPO, bare=False, rounds=1, no_push=False, max_load=20, model="m")
    cases, sha = casefile.load(casefile.HERE / "cases/csharp.toml")

    def go(checks=None, lens="鏡頭", asks=route.RAN):
        pushed, turn = [], []

        def found(w):
            turn.append(1)
            quiet = {n: {"state": route.RAN, "findings": []} for n in route.SEGMENTS}
            quiet["隱患提問"] = {"state": asks, "findings": []}
            return checks(quiet, len(turn)) if checks else quiet

        def walk(*_):
            w = types.SimpleNamespace(label=str(_[2]) if len(_) == 4 else "骨架", steps=[{"cpu": 1, "load": 1}])
            w.lumos = lambda *x, **k: _ran(lens)
            return w

        def said(_, versions, *_rest):
            return {arm: {v: [[]] for v in versions} for arm in reviewer.ARMS}, 0, {}
        with patched(route, skeleton=walk, feature=walk, segments=found, push=lambda w, b: pushed.append((w.label, b)) or {"stops": 0, "gates": [], "reasons": [], "human": []}), \
                patched(reviewer, panel=said), patched(run, wait_for_quiet=lambda limit: 0, say=lambda m: None):
            return run.measure(a, stacks.CSHARP, cases, sha, Path("/")), pushed
    result, pushed = go()
    want = [(f"{v}", b) for v in (*(f"第 {x} 批" for x in "abc"), run.CLEAN) for b in ("main", "feat/order")]
    check("t_measure 每個版本都先推骨架", sorted(pushed) == sorted(want) and all(pushed.index((v, "main")) < pushed.index((v, "feat/order")) for v, _ in want), pushed)
    check("t_measure 材料留在結果裡", "鏡頭" in json.dumps(result["原始"], ensure_ascii=False))
    one = {"state": route.RAN, "findings": [_said(1, "甲", "R1")]}
    for name, kw in (("兩次不一樣", {"checks": lambda q, n: {**q, "新增告警": one} if n == 2 else q}), ("派工鏡頭空的", {"lens": " \n"}), ("提問沒跑成", {"asks": route.BROKEN})):
        try:
            go(**kw)
            check(f"t_measure {name}", False, "照樣給分")
        except stacks.StackError:
            check(f"t_measure {name}", True)


def t_bad_case_files_are_refused():
    row = '[[case]]\nid="x"\nbatch="a"\ntitle="t"\nharm="賠錢或算錯錢"\nowner="測試"\nreview="r"\nasks=""\nedits=[{file="f",old="o",new="n"}]\nproof=""\n'
    with tempfile.TemporaryDirectory() as d:
        for name, text in (("欄位少了", row.replace('proof=""\n', "")), ("題號重複", row + row), ("該攔的段亂寫", row.replace("測試", "隨便")), ("後果亂寫", row.replace("賠錢或算錯錢", "隨便"))):
            p = Path(d) / "c.toml"
            p.write_text(text)
            try:
                casefile.load(p)
                check(f"t_bad_case_files {name}", False, "沒擋")
            except casefile.CaseError:
                check(f"t_bad_case_files {name}", True)
    for name, files in (("原文找不到", {"a.cs": b"zzz"}), ("原文出現兩次", {"a.cs": b"old old"})):
        try:
            casefile.plant(files, [_case()])
            check(f"t_bad_case_files {name}", False, "沒擋")
        except casefile.CaseError:
            check(f"t_bad_case_files {name}", True)


if __name__ == "__main__":
    tests = {name: fn for name, fn in globals().items() if name.startswith("t_") and callable(fn)}
    if sys.argv[1:] == ["--list"]:
        print("\n".join(tests))
        sys.exit(0)
    for name in sys.argv[1:] or list(tests):
        tests[name]()
    print(f"共 {len(BAD)} 個失敗" if BAD else "全部通過")
    sys.exit(bool(BAD))
