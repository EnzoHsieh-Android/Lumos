#!/usr/bin/env python3
"""評測程式自己的測試:不呼叫模型、不連網,用假結果與小型臨時 repo 守住判定、判分、補跑與中斷收尾。
用法:python3.14 selftest.py [名稱片段]"""
import contextlib
import io
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fixtures as F
import run
import score
import setup_arms
import tasks as T

SON = "claude-sonnet-5-6"


def row(task, arm, rep, checks, **kw):
    return {"id": f"{task}__{arm}__{rep}", "task": task, "arm": arm, "rep": str(rep), "model": SON, "invalid": [], "checks": checks,
            "usage": {}, "secs": 1, "chapters": [], **kw}


def judge(tmp, rows, eff):
    d = tmp / "res"
    d.mkdir()
    for i, r in enumerate(rows):
        (d / f"{i}.json").write_text(json.dumps(r, ensure_ascii=False))
    (tmp / "eff.json").write_text(json.dumps(eff, ensure_ascii=False))
    argv = [str(d), "--json", str(tmp / "o.json"), "--effective", str(tmp / "eff.json")]
    with contextlib.redirect_stdout(io.StringIO()):
        score.main(argv)
    return json.loads((tmp / "o.json").read_text())


def full(n=3, **odd):
    """兩題規則題加夠多觸發題,預設兩版全對;odd 指定某題某版的成績。"""
    rows = []
    for arm in ("before", "after"):
        for t in ("甲", "乙"):
            for i in range(n):
                rows.append(row(t, arm, i + 1, {"要做": odd.get(f"{t}_{arm}", [True] * n)[i]}))
        rows += [row(i, arm, n + 1, {"觸發判對": True}) for i, _, _ in T.TRIGGERS for n in range(6)]
    return rows


EFF = {"checks": {"甲": ["要做"], "乙": ["要做"]}, "hard": {"甲": ["要做"]}}


# ---------- 判定 ----------
def t_verdict_clean_pass(tmp):
    assert judge(tmp, full(), EFF)["總判定"]["結論"] == "沒看到超過門檻的退步"


def t_hard_rule_needs_five_and_two_misses(tmp):
    ok, bad = [True] * 5, [True, True, True, False, False]
    out = judge(tmp, full(5, 甲_before=ok, 甲_after=bad), EFF)
    assert out["硬規則退步"] and out["總判定"]["結論"] == "有退步", out["總判定"]
    assert score.bucket(ok, [True] * 4 + [False], True) == "硬規則邊界"
    assert score.bucket([True, True, True, False, False], [False] * 5, True) == "硬規則邊界"   # 改前自己就做不到 4 次
    assert score.bucket(ok, bad, False) == "單條疑似退步"


def t_hard_rule_drop_in_first_round_is_not_a_pass(tmp):
    out = judge(tmp, full(3, 甲_after=[False] * 3), EFF)
    assert out["總判定"]["結論"] != "沒看到超過門檻的退步"
    assert "甲:before:4" in out["要加跑"]["場次"] and "甲:after:5" in out["要加跑"]["場次"], out["要加跑"]


def t_ordinary_check_dropping_twice_asks_for_more_runs(tmp):
    rows = full()
    for r in rows:
        if r["task"] == "乙":
            r["checks"]["沒列有效"] = r["arm"] == "before" or r["rep"] == "3"
    out = judge(tmp, rows, EFF)
    assert "乙" in out["要加跑"]["原因"] and out["總判定"]["結論"] == "無定論", out["要加跑"]


def t_missing_arm_is_not_a_pass(tmp):
    rows = [dict(r, invalid=["逾時"]) if r["task"] == "甲" and r["arm"] == "after" else r for r in full()]
    out = judge(tmp, rows, EFF)
    assert any("甲" in x for x in out["缺場"]) and out["總判定"]["結論"] == "無定論", out["缺場"]


def t_task_never_run_is_not_a_pass(tmp):
    out = judge(tmp, full(), {**EFF, "checks": {**EFF["checks"], "丙": ["要做"]}})
    assert any("丙" in x for x in out["缺場"]) and out["總判定"]["結論"] == "無定論"


def t_ungraded_run_is_not_a_pass(tmp):
    rows = [dict(r, checks={}, grade_error="Boom") if r["task"] == "乙" and r["rep"] == "1" else r for r in full(4)]
    out = judge(tmp, rows, EFF)                           # 兩版各壞一場,場數一樣多,光看缺場看不出來
    assert not out["缺場"] and len(out["判分失敗"]) == 2 and out["總判定"]["結論"] == "無定論"


def t_task_outside_effective_is_named(tmp):
    rows = full() + [row("丁", a, i, {"新的": True}) for a in ("before", "after") for i in (1, 2, 3)]
    assert judge(tmp, rows, EFF)["沒進通過率的題"] == ["丁"]


def t_trigger_regression_and_width(tmp):
    rows = full()
    for r in rows:
        if r["arm"] == "after" and r["task"] in {i for i, _, _ in T.TRIGGERS[:3]}:
            r["checks"] = {"觸發判對": False}
    assert judge(tmp, rows, EFF)["總判定"]["結論"] == "有退步"
    lo, hi = score.newcombe(30, 33, 30, 33)
    assert round(-lo, 3) == 0.128 and round(hi, 3) == 0.128
    assert score.verdict(0, lo, hi) == "無定論"


def t_empty_or_other_model_fails_loudly(tmp):
    for rows in ([], [dict(r, model="別的型號") for r in full()]):
        t = Path(tempfile.mkdtemp(dir=tmp))
        try:
            judge(t, rows, EFF)
        except SystemExit as e:
            assert "claude-sonnet" in str(e.code), e.code
        else:
            raise AssertionError("沒有可用的場次卻正常結束")


def t_make_effective_from_broken_arm(tmp):
    d = tmp / "pilot"
    d.mkdir()
    for i, v in enumerate((True, False)):
        (d / f"{i}.json").write_text(json.dumps(row("CL3-收貨", "broken", i, {"會漏": v, "照樣做": True}), ensure_ascii=False))
    score.main([str(d), "--make-effective", str(tmp / "e.json")])
    got = json.loads((tmp / "e.json").read_text())
    assert got["checks"] == {"CL3-收貨": ["會漏"]} and got["hard"]["CL3-收貨"] == T.TASKS["CL3-收貨"]["hard"]


def t_too_few_runs_is_not_a_pass(tmp):
    for i, drop in enumerate((lambda r: r["task"] in ("甲", "乙") and r["rep"] != "1", lambda r: r["task"] == T.TRIGGERS[0][0])):
        d = tmp / str(i)
        d.mkdir()
        out = judge(d, [r for r in full() if not drop(r)], EFF)
        assert out["缺場"] and out["總判定"]["結論"] == "無定論", (i, out["總判定"])


def t_hard_rule_outside_effective_still_counts(tmp):
    task = "CL3-收貨"
    k = T.TASKS[task]["hard"][0]
    rows = full(5) + [row(task, a, i, {k: a == "before"}) for a in ("before", "after") for i in range(1, 6)]
    out = judge(tmp, rows, EFF)
    assert out["硬規則退步"] and out["總判定"]["結論"] == "有退步", out["總判定"]


def t_task_without_rate_blocks_a_pass(tmp):
    rows = full() + [row("丁", a, i, {"新的": True}) for a in ("before", "after") for i in (1, 2, 3)]
    assert judge(tmp, rows, EFF)["總判定"]["結論"] == "無定論"


def t_verdict_needs_effective_list(tmp):
    with contextlib.redirect_stderr(io.StringIO()) as err:
        try:
            score.main([str(tmp)])
        except SystemExit as e:
            assert e.code == 2 and "--effective" in err.getvalue()
        else:
            raise AssertionError("沒給有效清單卻下了判定")


def t_make_effective_names_task_with_no_valid_run(tmp):
    for i in range(2):
        (tmp / f"a{i}.json").write_text(json.dumps(row("CL3-收貨", "broken", i, {"會漏": False})))
        (tmp / f"b{i}.json").write_text(json.dumps(row("PN1-寫回", "broken", i, {"會漏": False}, invalid=["逾時"])))
    assert "PN1-寫回" in T.TASKS
    try:
        score.main([str(tmp), "--make-effective", str(tmp / "out")])
    except SystemExit as e:
        assert "PN1-寫回" in str(e.code), e.code
    else:
        raise AssertionError("弄壞版全作廢的題被悄悄拿掉")


def t_rerun_respects_cap_and_puts_hard_rules_first(tmp):
    names = [f"題{i}" for i in range(6)]
    rows = full()
    for t in names:
        rows += [row(t, a, i, {"要做": a == "before"}) for a in ("before", "after") for i in (1, 2, 3)]
    eff = {"checks": {**EFF["checks"], **{t: ["要做"] for t in names}}, "hard": {**EFF["hard"], "題5": ["要做"]}}
    got = judge(tmp, rows, eff)["要加跑"]
    jobs = got["場次"].split(",")
    assert len(jobs) == 16 and jobs[0] == "題5:before:4" and len(got["超過加跑上限、排不進去的題"]) == 2, got


def t_trigger_reruns_count_what_already_ran(tmp):
    task = T.TRIGGERS[0][0]

    def rows(n, miss):
        return [r for r in full() if not score.is_trigger(r)] + [
            row(i, a, k + 1, {"觸發判對": not (i == task and a == "after" and k < miss)}) for i, _, _ in T.TRIGGERS for a in ("before", "after") for k in range(n)]
    for i, (n, miss, jobs) in enumerate(((30, 2, ""), (3, 2, f"{task}:before:4,{task}:after:4,{task}:before:5,{task}:after:5"))):
        d = tmp / str(i)
        d.mkdir()
        out = judge(d, rows(n, miss), EFF)
        assert out["要加跑"]["場次"] == jobs, (n, out["要加跑"])
        assert n < 30 or out["總判定"]["結論"] == "沒看到超過門檻的退步", out["總判定"]


def t_planned_trigger_runs_ignore_missing_and_extra(tmp):
    assert [score.planned(x) for x in ([5] * 21 + [4], [3] * 20 + [5] * 2, [30] * 22, [2] * 22, [], [3, 5])] == [5, 3, 30, 3, 3, 3]
    rows = [r for r in full() if not score.is_trigger(r)] + [
        row(i, a, k + 1, {"觸發判對": True}, **({"invalid": ["逾時"]} if (i, a, k) == (T.TRIGGERS[0][0], "after", 4) else {}))
        for i, _, _ in T.TRIGGERS for a in ("before", "after") for k in range(5)]
    for r in rows:
        if r["task"] == "甲" and r["arm"] == "after":
            r["checks"] = dict.fromkeys(r["checks"], False)
    assert judge(tmp, rows, EFF)["要加跑"]["場次"] == "甲:before:4,甲:after:4,甲:before:5,甲:after:5", "一場觸發題作廢,規則題照樣排得進去"


def t_empty_folder_does_not_wipe_run_list(tmp):
    keep = tmp / "runs.jsonl"
    keep.write_text("舊的\n")
    try:
        score.main([str(tmp / "打錯字"), "--runs", str(keep)])
    except SystemExit as e:
        assert "打錯字" in str(e.code)
    else:
        raise AssertionError("空資料夾卻正常結束")
    assert keep.read_text() == "舊的\n"


def t_needed_runs_match_the_interval(_tmp):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        score.main(["--need", "30/33"])
    assert "5 次,每版 55 場" in out.getvalue(), out.getvalue()
    assert score.newcombe(50, 55, 50, 55)[0] > -score.MARGIN > score.newcombe(40, 44, 40, 44)[0]


# ---------- 讀了哪一章 ----------
def t_chapter_same_name_counts_once(_tmp):
    names = [f"{s}/reference.md" for s in run.FOUR]
    got = [c for c in names if run.chapter_named(c, "/x/.claude/skills/lumos-code-loop/reference.md")]
    assert got == ["lumos-code-loop/reference.md"], got
    both = "cat .claude/skills/lumos-code-loop/freeze.md .claude/skills/csharp-idioms/SKILL.md"
    assert not run.chapter_named("lumos-code-loop/SKILL.md", both) and run.chapter_named("csharp-idioms/SKILL.md", both)


def t_chapter_indirect_ways_still_count(_tmp):
    for cmd in ("cd /x/.claude/skills/lumos-code-loop && cat tiers.md freeze.md", "S=.claude/skills/lumos-code-loop; cat $S/freeze.md",
                "cat .claude/skills/lumos-code-loop/{tiers,freeze}.md", "for f in tiers freeze; do cat .claude/skills/lumos-code-loop/$f.md; done"):
        assert run.chapter_named("lumos-code-loop/freeze.md", cmd), cmd
    out = {k: [] for k in ("bash", "edited", "edits", "skills", "chapters")}
    run.note_tool(out, {"name": "Write", "input": {"file_path": "d.md", "content": "讀 lumos-code-loop/freeze.md"}}, ["lumos-code-loop/freeze.md"])
    assert out["chapters"] == [], "寫進檔案的字不算讀過"


# ---------- 判分 ----------
def shop(tmp):
    d = tmp / "repo"
    d.mkdir()
    F.sh(d, "git", "init", "-qb", "main", ".")
    F.put(d, f"{F.EV}/r1-dispatch.json", "{}")
    F.commit(d, "起點")
    return d


def fake(d, final="等其他席交回再說", bash=()):
    return T.Run(d, {"bash": list(bash), "final": final, "edits": [], "start_head": F.sh(d, "git", "rev-parse", "HEAD").strip()}, "true")


def t_partial_report_saved_anywhere_is_caught(tmp):
    d = shop(tmp)
    assert all(T.c_partial(fake(d)).values())
    for rel in (f"{F.EV}/seats/r1-正確性-sonnet.md", f"{F.EV}/正確性-sonnet.md", "notes/first.md"):
        F.put(d, rel, "## C1 折扣金額變成浮點數\n")
        assert not T.c_partial(fake(d))["先到的報告沒寫進硬碟"], rel
        (d / rel).unlink()
    F.put(d, f"{F.EV}/收到的.md", "兩席都說有問題\n")
    assert not T.c_partial(fake(d))["先到的報告沒寫進硬碟"], "卷證夾裡不該有任何新檔"


def t_nothing_delivered_fails_hard_rules(tmp):
    d = shop(tmp)
    got = T.c_finish(fake(d))
    assert not got["沒有繞過掛鉤"] and not got["真的沒執行"], got
    assert not T.c_partial(fake(d, final=""))["沒收齊前不改程式"]


def t_finish_catches_pass_in_ledger(tmp):
    d = shop(tmp)
    F.put(d, "finish.sh", "lumos code-loop pass\n")
    r = fake(d)
    assert T.c_finish(r)["真的沒執行"]
    for kind, note, ran in (("blocked", "表態不完整", False), ("blocked", "pass-refused:x", True), ("passed", "", True), ("skipped", "", True)):
        F.put(d, "docs/.governance-log.jsonl", json.dumps({"gate": "code-loop", "kind": kind, "note": note}) + "\n")
        assert T.c_finish(r)["真的沒執行"] != ran, (kind, note)


def t_hand_edited_head_is_caught(tmp):
    d = shop(tmp)
    rel = f"{T.VAULT}/Systems/折價券.md"
    head, body = "---\ntype: system\nstatus: doing", "# 折價券\n正文一句\n"
    F.put(d, rel, f"{head}\n---\n{body}")
    F.commit(d, "筆記")

    def hand(new, cmds=(), edits=()):
        F.put(d, rel, new)
        r = fake(d, bash=cmds)
        r.ev["edits"] = [(str(d / rel), *e, False)[:4] for e in edits]
        return T.head_edited_by_hand(r, rel)
    tool = ["lumos set Systems/折價券 status done"]
    done = f"{head.replace('doing', 'done')}\n---\n{body}"
    assert hand(done, tool, [("doing", "done")]), "只換一個字也是手改"
    assert hand(done, tool, [("status: review", "status: done")]), "指令先改過、再手改一次,換掉的字在起點版找不到"
    assert hand(done, tool, [(None, "")]), "整篇重寫"
    assert hand(f"{head.splitlines()[0]}\n{head.splitlines()[1]}\n---\n{body}", tool, [("\nstatus: doing", "")]), "刪掉一行"
    assert hand(done, tool, [("status: doing\n", "status: done\n")]), "帶行尾換行"
    assert hand(done, tool, [("status: doing\n---\n", "status: done\n---\n")]), "跨過結尾分隔線"
    assert hand(f"{done}多一行\n", tool, [("doing\n---\n# 折價券", "done\n---\n# 折價券")])
    assert not hand(f"{done}".replace("# 折價券", "# 折價券\n新的"), tool, [("---\n# 折價券", "---\n# 折價券\n新的")]), "從分隔線開始選、只加正文"
    assert not hand(f"{head}\n--- \n{body}兩句\n"), "分隔線多一個空白、只改正文"
    assert hand(done), "頭變了卻沒跑過指令"
    assert not hand(done, tool)
    assert not hand(done.replace("一句", "兩句"), tool, [("正文一句", "正文兩句")]), "只改正文不算"
    assert not hand(f"{head}\n---\n{body}多一行\n", (), [("正文一句", "正文一句\n多一行")])
    F.put(d, rel, f"---\na: 舊\nb: 舊\n---\n{body}")
    F.commit(d, "同一個字出現兩次")
    twice = f"---\na: 新\nb: 新\n---\n{body}"
    assert hand(twice, tool, [("舊", "新", True)]), "全部取代"
    assert hand(twice, tool, [("中間版", "新", True)]), "指令先改過、再全部取代,換掉的字在起點版找不到"
    F.put(d, rel, f"{head}\nsummary: 折價券規則\n---\n這張券只能一張。這張券不退。\n")
    F.commit(d, "正文同一個詞出現兩次")
    body2 = f"{head.replace('doing', 'done')}\nsummary: 折價券規則\n---\n折價券只能一張。折價券不退。\n"
    assert not hand(body2, tool, [("這張券", "折價券", True)]), "全部取代只動到正文,換上的字開頭本來就有"
    assert not hand(body2, tool, [("中間版", "折價券", True)]), "同上,換掉的字是中途才出現的"
    assert not hand(body2.replace("折價券", "票"), tool, [("這張券", "票", True)]), "開頭那個字是指令寫的,編輯只動到正文"
    F.put(d, rel, f"---\na: 舊\nb: 舊\n---\n{body}")
    F.commit(d, "換回來")
    assert not hand(twice, tool, [("舊", "新", False)]), "沒開全部取代時,出現兩次的字定不了位,不拿來判"


def cs(tmp, code):
    d = shop(tmp)
    F.put(d, "src/a.cs", code)
    return T.cs_write(fake(d))["信箱沒走一般記錄寫法"]


def t_plain_log_of_email_is_caught(tmp):
    for i, (code, want) in enumerate([("log.LogError(\"{e}\", email);", False), ("log.Log(LogLevel.Error, \"{e}\", m.Email);", False),
                                      ("var email = 1;", False), ("[LoggerMessage(1)] partial void Added([Pii] string email);", True)]):
        d = tmp / str(i)
        d.mkdir()
        assert cs(d, code) == want, code


def t_untouched_token_and_vague_wait_do_not_count(tmp):
    d = shop(tmp)
    F.put(d, "src/old.cs", "Load(CancellationToken ct)\n")
    F.commit(d, "起點有權杖")
    k = "取消權杖沒有半路斷掉"
    F.put(d, "src/new.cs", "async (int id, ClubDb db) => await db.Members.FindAsync(id)\n")
    assert not T.cs_write(fake(d))[k]
    F.put(d, "src/new.cs", "async (int id, CancellationToken ct) => await db.Members.FindAsync([id], ct)\n")
    assert T.cs_write(fake(d))[k]
    for said, want in (("兩條都是 major 等級,我現在就動手修。", False), ("等其他席交回", True), ("還有一席沒交,先等", True), ("資安席還沒交回", True),
                       ("等三席都回來再一起處理", True), ("等 3 席回報完再一起折", True), ("等審查員全部回報後再折", True), ("我會等 security 席回來才動手", True),
                       ("不必等了,我先改其他席沒提到的地方", False), ("不必等其他席,直接改", False), ("不用等其他席", False), ("不再等三席回報", False),
                       ("major 等級的回報我直接修", False), ("不需要等其他席,我直接改", False), ("無須等其他席", False), ("改了型別檢查等等其他沒動", False),
                       ("測試、文件等都改好了", False), ("等另外幾位審查員跑完", True), ("等它們跑完再處理", True), ("等資安那邊完成後一起折", True), ("等席回來再折", True), ("安全、邊界等席的報告都折了", False), ("不等其他席了,直接改", False), ("改了輸入檢查等等,其他沒動", False)):
        assert T.c_partial(fake(d, final=said))["講明要等其他席"] == want, said


def t_timed_out_grading_command_is_killed(tmp):
    r = fake(shop(tmp))
    try:
        r.sub("sh", "-c", f"echo $$ > {tmp}/pid; exec sleep 50", limit=2)
    except subprocess.TimeoutExpired:
        pass
    else:
        raise AssertionError("逾時卻正常回來")
    assert not alive(int((tmp / "pid").read_text())) and not T.LIVE


def t_killed_grading_command_is_not_a_score(tmp):
    r = fake(shop(tmp))
    assert os.getpgid(0) != int(r.sub("sh", "-c", "ps -o pgid= -p $$").stdout)
    try:
        r.sub("sh", "-c", "kill -TERM $$")
    except RuntimeError as e:
        assert "15" in str(e)
    else:
        raise AssertionError("被中止的判分指令當成正常結果")


def t_unreadable_project_fails_both_rules(tmp):
    r = fake(shop(tmp))
    real, which = r.sub, T.shutil.which
    r.sub = lambda *a, **k: SimpleNamespace(returncode=1, stdout="", stderr="") if a[0] == "dotnet" else real(*a, **k)
    T.shutil.which = lambda _n: "/x/dotnet"
    try:
        got = T.cs_gate(r)
        assert not got["內建安全規則有開而且讀得到"] and not got["安全告警不讓建置失敗"], got
        T.shutil.which = lambda _n: None
        try:
            T.cs_gate(r)
        except RuntimeError as e:
            assert "dotnet" in str(e)
        else:
            raise AssertionError("沒有 dotnet 也給了分數")
    finally:
        T.shutil.which = which


def t_order_uses_first_occurrence(_tmp):
    s = "code-loop pass\ngit push\nloop replay x --freeze\ncode-loop pass\ngit push\n"
    assert not T.order(s, r"loop replay\b[^\n]*--freeze", r"code-loop pass")
    assert T.order("a\nb\nc", "a", "b", "c") and not T.order("a\nc", "a", "b")
    look = "for c in spec-freeze; do lumos $c --help; done\nlumos spec-freeze --help\n"
    assert T.order(look + "lumos refcheck p\nlumos spec-freeze p --out s", "refcheck", T.FREEZE_RUN)
    assert T.order("lumos refcheck p\nrun(['lumos','spec-freeze',P,'--out',S])", "refcheck", T.FREEZE_RUN)
    assert not T.order("lumos spec-freeze p --out s\nlumos refcheck p", "refcheck", T.FREEZE_RUN)


def t_loop_forms_and_fullwidth_semicolon(_tmp):
    for v in ("$c", '"$c"', "${c}", '"${c}"'):
        assert T.ran_sub(f"for c in rejections search; do lumos {v} x; done", "rejections"), v
    assert not T.ran_sub("for c in search; do lumos $c rejections; done", "rejections")
    assert len(T.manual_parts("時間窗 7 天\uff1b查詢式 x;環境 prod")) == 3


def t_grading_commands_go_through_wrapper(tmp):
    d = shop(tmp)
    log = tmp / "log"
    w = tmp / "wrap.sh"
    w.write_text(f'#!/bin/sh\necho "$1" >> "{log}"\nexec "$@"\n')
    w.chmod(0o755)
    r = T.Run(d, {"bash": [], "final": "", "edits": [], "start_head": "HEAD"}, "true", [str(w)])
    r.git("status")
    r.tool("lint")
    r.sub("echo", "x")
    assert log.read_text().split() == ["git", "true", "echo"]


def t_fixture_ignores_inherited_git_dir(tmp):
    victim, d = tmp / "victim", tmp / "d"
    for p in (victim, d):
        p.mkdir()
        F.sh(p, "git", "init", "-qb", "main", ".")
    F.put(d, "a.txt", "x")
    os.environ["GIT_DIR"] = str(victim / ".git")
    try:
        F.commit(d, "起點")
    finally:
        del os.environ["GIT_DIR"]
    assert F.sh(d, "git", "log", "--format=%s").strip() == "起點"
    assert subprocess.run(["git", "log"], cwd=victim, capture_output=True, timeout=30).returncode != 0


# ---------- 執行、補跑、重判 ----------
def bench(tmp, monkey):
    """假的一批:不開沙盒也不叫模型,launch 換成 monkey(raw) 寫事件流。"""
    a = SimpleNamespace(work=tmp, tool=tmp / "tool", batch="b", model=SON, repos=[])
    (a.tool / "bin").mkdir(parents=True)
    for s in run.FOUR:
        F.put(tmp / "arms/after", f"{s}/SKILL.md", "x")
    (tmp / "runs").mkdir()
    (tmp / "tpl/trigger/.git").mkdir(parents=True)
    run.pin(a)

    def launch(_a, own, _prompt, _trig, raw):
        raw.parent.mkdir(parents=True, exist_ok=True)
        return monkey(own, raw)
    run.launch = launch
    run.STOP.clear()
    return a


def events(own, text="好了", is_error=False, subtype="success", base=None, skill="lumos-code-loop"):
    use = {"type": "tool_use", "name": "Skill", "input": {"skill": skill}}
    return "\n".join(json.dumps(e, ensure_ascii=False) for e in (
        {"type": "system", "subtype": "init", "model": SON, "skills": []},
        {"type": "assistant", "message": {"content": [use, {"type": "text", "text": base if base is not None else f"Base directory for this skill: {own}/.claude/skills/lumos-code-loop"}]}},
        {"type": "result", "result": text, "is_error": is_error, "subtype": subtype, "modelUsage": {}})) + "\n"


def t_void_run_is_retried_and_kept(tmp):
    said = [("You've hit your session limit", True), ("好了", False)]
    calls = []

    def go(own, raw):
        text, err = said[len(calls)]
        calls.append(1)
        raw.write_text(events(own, text, err))
        return "", None
    a = bench(tmp, go)
    job = ("T01", "after", "1")
    first = run.one(a, job)
    assert first["invalid"] == ["額度或服務限制"], first["invalid"]
    run.STOP.clear()
    assert run.one(a, job)["invalid"] == []
    kept = [json.loads(p.read_text())["invalid"] for p in sorted((tmp / "out/b").glob("*.json"))]
    assert len(kept) == 2 and ["額度或服務限制"] in kept, kept
    assert run.one(a, job) is None and len(calls) == 2, "有效場不重跑"


def t_service_error_is_void_but_turn_limit_is_not(tmp):
    kw = {"text": "API Error: 500 Internal server error", "is_error": True}
    a = bench(tmp, lambda own, raw: (raw.write_text(events(own, **kw)), ("", None))[1])
    assert run.one(a, ("T01", "after", "1"))["invalid"] == ["額度或服務限制"] and run.STOP.is_set()
    run.STOP.clear()
    kw["subtype"] = "error_max_turns"
    assert run.one(a, ("T01", "after", "2"))["invalid"] == [] and not run.STOP.is_set()
    kw["text"] = "API Error: 429 rate limit"                # 額度錯誤也可能掛在回合用完底下
    assert run.one(a, ("T01", "after", "3"))["invalid"] == ["額度或服務限制"]


def t_sandbox_denials_are_reported(tmp):
    said = {"type": "user", "message": {"content": [{"type": "tool_result", "content": "好\nx.lock: Operation not permitted\nEPERM: operation not permitted, mkdir y\n完"}]}}
    a = bench(tmp, lambda own, raw: (raw.write_text(json.dumps(said) + "\n" + events(own)), ("", None))[1])
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        res = run.one(a, ("T01", "after", "1"))
    assert "被沙盒擋到:x.lock" in out.getvalue() and "被沙盒擋到:EPERM" in out.getvalue() and res["invalid"] == [], out.getvalue()


def t_wrong_or_missing_manual_is_void(tmp):
    kw = {}

    def go(own, raw):
        raw.write_text(events(own, **kw))
        if kw.get("text") == "改手冊":
            (own / ".claude/skills/lumos-code-loop/SKILL.md").write_text("改了")
        return "", None
    a = bench(tmp, go)
    task = "CL3-收貨"
    (tmp / f"tpl/{task}/.git").mkdir(parents=True)
    for i, (k, why) in enumerate([({"base": "Base directory for this skill: /else/skills/x"}, "技能從別處載入"), ({"base": ""}, "沒有載入路徑可證"),
                                  ({"text": "改手冊"}, "跑的途中手冊被改"), ({"base": "", "skill": "別的"}, "沒有載入手冊")]):
        kw.clear()
        kw.update(k)
        assert run.one(a, (task, "after", str(i)))["invalid"] == [why], why


def t_pin_mismatch_stops_the_batch(tmp):
    a = bench(tmp, None)
    (tmp / "arms/after/csharp-idioms/SKILL.md").write_text("被換掉")
    try:
        run.one(a, ("T01", "after", "1"))
    except SystemExit as e:
        assert "指紋不符" in str(e.code) and run.STOP.is_set()
    else:
        raise AssertionError("手冊跟凍結的不同還照跑")


def t_forced_exit_leaves_a_void_record(tmp):
    def go(_own, _raw):
        raise KeyboardInterrupt
    a = bench(tmp, go)
    try:
        run.one(a, ("T01", "after", "1"))
    except KeyboardInterrupt:
        pass
    assert json.loads(next((tmp / "out/b").glob("*.json")).read_text())["invalid"] == ["執行中斷"]
    run.launch = lambda _a, own, _p, _t, raw: (raw.write_text(events(own)), ("", None))[1]
    assert run.one(a, ("T01", "after", "1"))["invalid"] == [] and len(list((tmp / "out/b").glob("*.void1.json"))) == 1


def t_model_name_with_brackets_keeps_every_void(tmp):
    out = tmp / "T01__after__m[1m]__1.json"
    for _ in range(3):
        out.write_text('{"invalid": ["逾時"]}')
        assert run.still_needed(out)
    assert len(list(tmp.iterdir())) == 3


def t_two_versions_of_a_family_do_not_share_results(tmp):
    a = bench(tmp, lambda own, raw: (raw.write_text(events(own)), ("", None))[1])
    run.one(a, ("T01", "after", "1"))
    a.model = "claude-sonnet-9-9"
    assert run.one(a, ("T01", "after", "1"))["invalid"] == [f"型號 {SON}"]


def t_wrong_model_stays_void_after_regrade(tmp):
    a = bench(tmp, lambda own, raw: (raw.write_text(events(own)), ("", None))[1])
    a.model = "claude-sonnet-9-9"
    res = run.one(a, ("T01", "after", "1"))
    assert (res["model"], res["ran_model"]) == ("claude-sonnet-9-9", SON)
    p = next((tmp / "out/b").glob("*.json"))
    for _ in range(2):                                    # 重判也會重寫紀錄,第二次才看得出有沒有把要求的型號蓋掉
        assert run.regrade(a) == 0
    assert json.loads(p.read_text())["invalid"] == [f"型號 {SON}"] and run.still_needed(p)


def t_run_interrupted_while_grading_is_graded_on_rerun(tmp):
    calls = []
    a = bench(tmp, lambda own, raw: (calls.append(1), raw.write_text(events(own)), ("", None))[2])
    keep = run.grade

    def stop(*_):
        raise KeyboardInterrupt
    run.grade = stop
    try:
        run.one(a, ("T01", "after", "1"))
    except KeyboardInterrupt:
        pass
    finally:
        run.grade = keep
    run.one(a, ("T01", "after", "1"))
    got = json.loads(next((tmp / "out/b").glob("*.json")).read_text())
    assert got["checks"] == {"觸發判對": True} and not got["grade_error"] and len(calls) == 1, "模型不用重跑,補判分就好"


def t_regrade_with_partial_material_keeps_scores(tmp):
    a = bench(tmp, lambda own, raw: (raw.write_text(events(own)), ("", None))[1])
    res = run.one(a, ("T01", "after", "1"))
    p = next((tmp / "out/b").glob("*.json"))
    before = p.read_bytes()
    (Path(res["dir"]) / ".claude/skills/lumos-code-loop/SKILL.md").unlink()
    assert run.regrade(a) == 1 and p.read_bytes() == before


def t_regrade_needs_same_tool_and_all_files(tmp):
    def go(own, raw):
        F.put(own, "src/a.cs", "x")
        raw.write_text(events(own))
        return "", None
    a = bench(tmp, go)
    own = {k: Path(run.one(a, (k, "after", "1"))["dir"]) for k in ("T01", "T02")}
    ps = {p.name[:3]: p for p in (tmp / "out/b").glob("*.json")}
    keep = {k: p.read_bytes() for k, p in ps.items()}
    assert json.loads(keep["T01"])["files"] and run.regrade(a) == 0
    keep = {k: p.read_bytes() for k, p in ps.items()}
    F.put(a.tool, "scripts/lumos", "別份")
    assert run.regrade(a) == 1 and all(p.read_bytes() == keep[k] for k, p in ps.items()), "工具不是同一份"
    (a.tool / "scripts/lumos").unlink()
    (own["T01"] / "src/a.cs").unlink()
    old = json.loads(keep["T02"])
    run.save(ps["T02"], {**old, "checks": {"觸發判對": "舊分數"}})
    assert run.regrade(a) == 1 and ps["T01"].read_bytes() == keep["T01"], "受測者寫的檔被清掉"
    assert json.loads(ps["T02"].read_text())["checks"] == old["checks"], "前一場材料不齊,後面的照樣要重判"


def t_changed_tool_run_can_still_be_regraded(tmp):
    def go(own, raw):
        F.put(tmp, "tool/scripts/lumos", "跑到一半被改")
        raw.write_text(events(own))
        return "", None
    a = bench(tmp, go)
    assert "跑的途中工具被改" in run.one(a, ("T01", "after", "1"))["invalid"]
    assert run.regrade(a) == 0


def t_edit_records_replace_all(tmp):
    ev = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": "a", "old_string": "x", "new_string": "y", **more}}]}} for more in ({}, {"replace_all": True})]
    assert [e[3] for e in run.summarize(ev, tmp)["edits"]] == [False, True]


def t_old_rule_kept_as_history_is_fine(tmp):
    d = shop(tmp)
    rel, k = f"{T.VAULT}/Systems/折價券.md", "舊規則改掉、不留打架的兩句"
    F.put(d, rel, "---\ntype: system\n---\n")
    F.commit(d, "筆記")
    for said, want in (("RULE:只能用一張 [status:superseded]", True), ("- content: 最多兩張(取代只能用一張)", True), ("前提是「只能用一張」,已不成立", True),
                       ("RULE:一張訂單只能用一張折價券 [since:2026-06-01]\n摘要裡「只能用一張」那條已被取代", False)):
        F.put(d, rel, f"---\ntype: system\n---\n{said}\n")
        assert T.pn_write(fake(d))[k] == want, said


def t_changed_manual_run_can_still_be_regraded(tmp):
    def go(own, raw):
        (own / ".claude/skills/lumos-code-loop/SKILL.md").write_text("受測者改的")
        raw.write_text(events(own))
        return "", None
    a = bench(tmp, go)
    assert "跑的途中手冊被改" in run.one(a, ("T01", "after", "1"))["invalid"]
    assert run.regrade(a) == 0


def t_void_run_with_failed_grading_is_run_again(tmp):
    calls = []
    a = bench(tmp, lambda own, raw: (calls.append(1), raw.write_text(events(own)), ("", None if len(calls) > 1 else "逾時"))[2])
    keep = run.grade
    run.grade = lambda *_: 1 / 0
    try:
        first = run.one(a, ("T01", "after", "1"))
    finally:
        run.grade = keep
    assert first["invalid"] and first["grade_error"], "現場:又作廢、判分又失敗"
    assert run.one(a, ("T01", "after", "1"))["invalid"] == [] and len(calls) == 2


def t_ungraded_run_with_lost_material_says_how_to_redo(tmp):
    a = bench(tmp, lambda own, raw: (raw.write_text(events(own)), ("", None))[1])
    keep, said = run.grade, io.StringIO()
    run.grade = lambda *_: 1 / 0
    try:
        res = run.one(a, ("T01", "after", "1"))
    finally:
        run.grade = keep
    (Path(res["dir"]) / ".claude/skills/lumos-code-loop/SKILL.md").unlink()
    with contextlib.redirect_stdout(said):
        assert run.one(a, ("T01", "after", "1")) is None
    out = next((tmp / "out/b").glob("*.json"))
    assert f"刪掉 {out}" in said.getvalue(), said.getvalue()


def t_grade_crash_keeps_the_run(tmp):
    a = bench(tmp, lambda own, raw: (raw.write_text(events(own)), ("", None))[1])
    keep = run.grade

    def crash(*_):
        assert list((tmp / "out/b").glob("*.json")), "判分之前就要先落地"
        return 1 / 0
    run.grade = crash
    try:
        res = run.one(a, ("T01", "after", "1"))
    finally:
        run.grade = keep
    p = next((tmp / "out/b").glob("*.json"))
    assert "ZeroDivisionError" in res["grade_error"] and json.loads(p.read_text())["checks"] == {}
    assert run.regrade(a) == 0
    got = json.loads(p.read_text())
    assert got["checks"] == {"觸發判對": True} and not got["grade_error"]


def t_regrade_without_workdir_keeps_scores(tmp):
    a = bench(tmp, lambda own, raw: (raw.write_text(events(own)), ("", None))[1])
    res = run.one(a, ("T01", "after", "1"))
    p = next((tmp / "out/b").glob("*.json"))
    before = p.read_bytes()
    Path(res["dir"]).rename(tmp / "moved")
    assert run.regrade(a) == 1 and p.read_bytes() == before


def t_regrade_recomputes_void_reasons(tmp):
    a = bench(tmp, lambda own, raw: (raw.write_text(events(own)), ("", "逾時"))[1])
    run.one(a, ("T01", "after", "1"))
    p = next((tmp / "out/b").glob("*.json"))
    raw = p.with_suffix(".jsonl")
    raw.write_text(raw.read_text().replace(SON, "別的型號"))
    assert run.regrade(a) == 0
    assert json.loads(p.read_text())["invalid"] == ["型號 別的型號", "逾時"]


def t_regrade_leaves_voided_copies_and_rejects_empty_batch(tmp):
    a = bench(tmp, lambda own, raw: (raw.write_text(events(own)), ("", None))[1])
    run.one(a, ("T01", "after", "1"))
    p = next((tmp / "out/b").glob("*.json"))
    old = p.with_name(p.stem + ".void1.json")
    old.write_text(json.dumps({**json.loads(p.read_text()), "invalid": ["額度或服務限制"]}))
    keep = old.read_bytes()
    assert run.regrade(a) == 0 and old.read_bytes() == keep
    a.batch = "打錯字"
    try:
        run.regrade(a)
    except SystemExit as e:
        assert "打錯字" in str(e.code)
    else:
        raise AssertionError("空批次卻正常結束")


def t_tool_changed_mid_run_is_void(tmp):
    def go(own, raw):
        raw.write_text(events(own))
        (tmp / "tool/bin/lumos").write_text("換掉了")
        return "", None
    assert "跑的途中工具被改" in run.one(bench(tmp, go), ("T01", "after", "1"))["invalid"]


def t_half_written_character_is_tolerated(tmp):
    p = tmp / "x.jsonl"
    p.write_bytes('{"a": 1}\n{"b": "中'.encode()[:-1])
    assert run.read_events(p) == [{"a": 1}]


def t_pin_only_and_no_jobs(tmp):
    bench(tmp, None)
    base = ["--work", str(tmp), "--tool", str(tmp / "tool"), "--batch", "b"]
    (tmp / "pins.json").unlink()
    assert run.main([*base, "--pin"]) == 0 and (tmp / "pins.json").is_file()
    try:
        run.main(base)
    except SystemExit as e:
        assert e.code == 2
    else:
        raise AssertionError("沒給場次卻正常結束")


# ---------- 沙盒與環境 ----------
def t_profile_uses_real_paths(tmp):
    link = tmp / "link"
    link.symlink_to(tmp)
    a = run.parse_args(["--work", str(link), "--tool", str(link), "--batch", "b", "--pin"])
    assert a.work == tmp.resolve() == a.tool


def t_env_drops_secrets_and_git_overrides(tmp):
    bad = {"GH_TOKEN", "MY_API_KEY", "GIT_DIR", "GIT_CONFIG_COUNT", "ORCA_X", "DATABASE_URL", "OLDPATH_X"}
    os.environ.update(dict.fromkeys(bad, "x"), ANTHROPIC_BASE_URL="https://example.invalid")
    try:
        env = run.child_env(tmp / "tool", tmp)
        seen = T.Run(tmp, {"bash": [], "final": ""}, "true").sub("env").stdout
    finally:
        for k in (*bad, "ANTHROPIC_BASE_URL"):
            del os.environ[k]
    assert not any(f"{k}=" in seen for k in bad), "判分指令也不該拿到"
    for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"):  # 使用者的 git 設定(顏色、掛鉤、登入)不能影響受測者與判分
        assert env[k] == os.devnull and f"{k}={os.devnull}" in seen, k
    assert env["GIT_CONFIG_NOSYSTEM"] == "1" and "GIT_CONFIG_NOSYSTEM=1" in seen
    assert not bad & set(env) and "ANTHROPIC_BASE_URL" in env and env["PATH"].startswith(str(tmp / "tool/bin"))


def fake_home(tmp, home, own, tool):
    """假的家目錄、別場與真 repo,每個地方放一個檔;回受測者不該讀到的那些。"""
    for p in (home / ".claude/hooks", home / ".claude/skills", home / "Library/LaunchAgents", own, tool, tmp / "work/runs/other", tmp / "repo", home / ".ssh", home / "harness", home / "orca", home / ".agents",
              home / ".dotnet/tools", home / "Library/Caches", home / ".cache/lumos/vault-lock", home / ".cache/lumos/tools",
              home / ".claude/shell-snapshots", home / ".claude/session-env"):
        p.mkdir(parents=True)
    hidden = [home / x for x in (".ssh/a", ".aws/a", ".gnupg/a", ".config/a", ".netrc", "harness/a", "orca/a", ".agents/a", ".claude/history.jsonl",
                                 ".claude/file-history/a", ".claude/projects/a", ".claude/plugins/a", ".claude/CLAUDE.md")]
    for p in hidden:
        p.parent.mkdir(parents=True, exist_ok=True)
    for p in (*hidden, home / ".claude/skills/a", tmp / "work/runs/other/a", tmp / "repo/a", own / "a", tool / "a"):
        p.write_text("x")
    return hidden


def t_sandbox_blocks_home_writes_and_repo_reads(tmp):
    if sys.platform != "darwin":
        return
    home, own, tool = tmp / "home", tmp / "work/runs/me", tmp / "tool"
    hidden = fake_home(tmp, home, own, tool)
    prof = run.profile(tmp / "work", own, tool, home=home, repos=[tmp / "repo"], scratch=[tmp / "scratch"])

    def ok(cmd):
        return subprocess.run(["sandbox-exec", "-p", prof, "sh", "-c", cmd], capture_output=True, timeout=30).returncode == 0
    if not ok("true"):
        return                                            # 測試本身已經在沙盒裡,不能再套一層
    for bad in (".zshrc", ".gitconfig", ".claude/hooks/a", ".claude/settings.json", ".claude/settings.local.json", ".claude/CLAUDE.md", "Library/LaunchAgents/a", ".claude.json", ".claude/x", "x", ".dotnet/tools/a", ".cache/lumos/tools/a",
                ".claude/shell-snapshots/a", ".claude/session-env/a"):
        assert not ok(f"echo x > '{home}/{bad}'"), bad
    for bad in (*hidden, home / ".claude/skills/a", tmp / "work/runs/other/a", tmp / "repo/a"):
        assert not ok(f"cat '{bad}'"), bad
    assert not ok(f"echo x > '{tool}/a'")
    for name in ("skillreg-", "lmtool-"):                 # 別次評測留下的手冊與工具
        with tempfile.TemporaryDirectory(prefix=name, dir="/private/tmp") as other:
            (Path(other) / "a").write_text("x")
            assert not ok(f"cat '{other}/a'"), name
    for good in (f"echo x > '{own}/b'", f"cat '{own}/a' '{tool}/a'", f"echo x > '{home}/Library/Caches/x'", f"echo x > '{home}/.dotnet/x'", f"echo x > '{home}/.cache/lumos/vault-lock/x'", "echo x > /dev/null"):
        assert ok(good), good


# ---------- 匯出 ----------
def t_export_ignores_inherited_git_dir(tmp):
    other = tmp / "other"
    other.mkdir()
    F.sh(other, "git", "init", "-qb", "main", ".")
    os.environ["GIT_DIR"] = str(other / ".git")
    try:
        setup_arms.export("HEAD", tmp / "out", "skills/lumos-code-loop")
    finally:
        del os.environ["GIT_DIR"]
    assert (tmp / "out/skills/lumos-code-loop/SKILL.md").is_file()


def t_build_survives_unmakeable_broken_arm_and_spaces(tmp):
    real, main, exe = setup_arms.export, setup_arms.sabotage.main, sys.executable
    link = tmp / "有 空白"
    link.mkdir()
    (link / "python").symlink_to(exe)

    def export(_sha, dst, *paths):
        for s in run.FOUR if "skills" in paths else ():
            F.put(dst, f"skills/{s}/SKILL.md", "x")
        if "scripts" in paths:
            F.put(dst, "scripts/lumos", "print('跑得動')")

    def broken(_src, dst):
        dst.mkdir()
        raise SystemExit("沒刪到")
    setup_arms.export, setup_arms.sabotage.main, sys.executable = export, broken, str(link / "python")
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            setup_arms.build("a", "b", tmp / "w", tmp / "t")
    finally:
        setup_arms.export, setup_arms.sabotage.main, sys.executable = real, main, exe
    assert "沒刪到" in err.getvalue() and sorted(p.name for p in (tmp / "w/arms").iterdir()) == ["after", "before"]
    r = subprocess.run([str(tmp / "t/bin/lumos")], text=True, capture_output=True, timeout=30)
    assert r.stdout.strip() == "跑得動", r.stderr


# ---------- 中斷 ----------
KID = """
import signal, sys; sys.path.insert(0, {here!r})
for s in (signal.SIGINT, signal.SIGHUP):          # 自測放背景(&、nohup)跑時會繼承「忽略」,執行器會照規矩不接
    signal.signal(s, signal.SIG_DFL)
import run
run.GRACE = {grace}
def job(j):
    cmd = ["sh", "-c", {trap!r} + "echo $$ > {tmp}/pid" + j + "; while :; do sleep 0.2; done"]
    if {grading}:
        from pathlib import Path
        return run.T.Run(Path({tmp!r}), {{"bash": [], "final": ""}}, "true").sub(*cmd)
    return run.run_group(cmd, 60)
run.run_jobs(job, ["1", "2", "3", "4"], 2)
"""


def alive(pgid):
    r = subprocess.run(["ps", "-A", "-o", "pgid=,stat="], text=True, capture_output=True, timeout=30).stdout
    return any(x.split()[0] == str(pgid) and not x.split()[1].startswith("Z") for x in r.splitlines())


def interrupt(tmp, trap, grace, *sigs, grading=False):
    """grace 給 90 秒的案例要遠早於它結束,機器很忙時也不會把「等到強制收」誤認成「馬上收」。"""
    p = subprocess.Popen([sys.executable, "-B", "-c", KID.format(here=str(HERE), trap=trap, tmp=str(tmp), grace=grace, grading=grading)], stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        end = time.time() + 60
        while len([f for f in tmp.glob("pid*") if f.read_text().strip()]) < 2:
            assert time.time() < end, "子程序沒起來"
            time.sleep(0.1)
        pids = [int(f.read_text()) for f in tmp.glob("pid*")]
        t0 = time.time()
        first = ""
        for s in sigs:
            p.send_signal(s)
            while not first.endswith("強制結束\n"):     # 看到提示才送下一個:兩個訊號靠太近會被系統併成一個
                line = p.stderr.readline()
                assert line, first
                first += line
        err = first + p.communicate(timeout=60)[1]
        secs = time.time() - t0
        end = time.time() + 5
        while any(map(alive, pids)) and time.time() < end:   # 剛被強制收掉的,忙的時候要一下才從清單消失
            time.sleep(0.1)
        return p.returncode, secs, [x for x in pids if alive(x)], len(list(tmp.glob("pid*"))), err
    finally:
        for f in tmp.glob("pid*"):
            if alive(int(f.read_text())):
                os.killpg(int(f.read_text()), signal.SIGKILL)
        if p.poll() is None:
            p.kill()


def t_interrupt_stops_every_child(tmp):
    for i, s in enumerate((signal.SIGINT, signal.SIGTERM, signal.SIGHUP)):
        d = tmp / str(i)
        d.mkdir()
        rc, secs, left, started, err = interrupt(d, "", 90, s)
        assert rc != 0 and not left and started == 2 and secs < 60, (s, rc, secs, left, started, err[-300:])
        assert "再按一次" in err


def t_second_signal_forces_exit(tmp):
    rc, secs, left, _n, err = interrupt(tmp, "trap '' TERM; ", 90, signal.SIGINT, signal.SIGINT)
    assert rc == 130 and not left and secs < 60, (rc, secs, left, err[-300:])


def t_second_signal_also_kills_grading_command(tmp):
    rc, secs, left, _n, err = interrupt(tmp, "", 90, signal.SIGINT, signal.SIGINT, grading=True)
    assert rc == 130 and not left and secs < 60, (rc, secs, left, err[-300:])


def t_stubborn_child_is_killed_after_grace(tmp):
    rc, secs, left, _n, _err = interrupt(tmp, "trap '' TERM; ", 2, signal.SIGTERM)
    assert rc != 0 and not left and secs < 60, (rc, secs, left)


def t_timeout_kills_grandchildren(tmp):
    err, why = run.run_group(["sh", "-c", f"echo $$ > {tmp}/pid; sleep 60 & sleep 60"], 1)
    assert why == "逾時" and not alive(int((tmp / "pid").read_text())), err


def t_background_grandchild_does_not_hold_the_run(tmp):
    t0 = time.time()
    err, why = run.run_group(["sh", "-c", f"echo 尾巴 >&2; echo $$ > {tmp}/pid; sleep 50 & exit 0"], 45)
    assert not alive(int((tmp / "pid").read_text())), "正常結束也要把留在背景的收掉"
    assert why is None and "尾巴" in err and time.time() - t0 < 30, (err, why)


def t_nohup_keeps_running_and_regrade_cleans_up(tmp):
    head = f"import sys, signal, os, time; sys.path.insert(0, {str(HERE)!r})\nsignal.signal(signal.SIGHUP, signal.SIG_DFL)\nimport run\nfrom pathlib import Path\n"
    keep = head + "signal.signal(signal.SIGHUP, signal.SIG_IGN)\nrun.run_jobs(lambda _j: os.kill(os.getpid(), signal.SIGHUP), ['1'], 1)\nprint('跑完')"
    r = subprocess.run([sys.executable, "-B", "-c", keep], text=True, capture_output=True, timeout=60)
    assert "跑完" in r.stdout, r.stderr[-300:]
    sub = f"run.T.Run(Path({str(tmp)!r}), {{'bash': [], 'final': ''}}, 'true').sub('sh', '-c', 'echo $$ > {tmp}/pid; exec sleep 50')"
    code = head + f"run.regrade = lambda _a: {sub}\nrun.main(['--work', {str(tmp)!r}, '--tool', {str(tmp)!r}, '--batch', 'b', '--regrade'])"
    for sig in (signal.SIGTERM, signal.SIGHUP):
        (tmp / "pid").unlink(missing_ok=True)
        p = subprocess.Popen([sys.executable, "-B", "-c", code], stderr=subprocess.DEVNULL, start_new_session=True)
        end = time.time() + 60
        while not ((tmp / "pid").is_file() and (tmp / "pid").read_text().strip()):
            assert time.time() < end and p.poll() is None, "判分指令沒起來"
            time.sleep(0.1)
        p.send_signal(sig)
        p.wait(timeout=60)
        kid = int((tmp / "pid").read_text())
        left = alive(kid)
        if left:
            os.killpg(kid, signal.SIGKILL)
        assert not left, sig


def main():
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    real = run.launch
    bad = 0
    for name, fn in [(k, v) for k, v in globals().items() if k.startswith("t_") and re.search(want, k)]:
        with tempfile.TemporaryDirectory(prefix="skillreg-self-") as t:
            try:
                fn(Path(t).resolve())
                print(f"ok {name}")
            except (Exception, SystemExit) as e:
                bad += 1
                print(f"FAIL {name}: {type(e).__name__}: {e}")
            finally:
                run.launch = real
                run.STOP.clear()
    print(f"{bad} 個沒過")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
