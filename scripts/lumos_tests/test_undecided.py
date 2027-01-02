# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_undecided:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 沒決定的事不能當成決定過(Projects/待問沒回答不能簽核_計劃)═══
# 判準來源:計劃〈預期值表〉各列與主人、協調者在〈需求原話〉說的四種回答;每一題都在真的 git 專案上跑指令,看回傳碼、計劃的字、治理帳。
_UD_NAMES = ("S1", "S2", "S3", "S4", "S5")
_UD_Q1 = _ex_q(1, "結帳要能用點數,100 點折 10 元。")
_UD_SRC1 = "Q1「100 點折 10 元」"
_UD_AI = "AI 定:沒選「50 元」,先照試算表做"
_UD_ASK = "待問:部分退貨時點數怎麼還"


def _ud_cl(*cids, tail=""):
    return "".join(f"- [{c}] 當客人用到第 {c[1:]} 種情形時,系統應照表處理。{tail} [manual:打開看一次]\n" for c in cids)


def _ud_lines(text, cid):
    """表上某一條的每一行;登記過回答之後,條款編號後面會多一個看不見的編號。"""
    return [ln for ln in text.splitlines() if re.match(rf"\| {cid}( <!--.*?-->)? \|", ln)]


def _ud_unread_no(v):
    """擋下的那幾行沒讀進去的行號。"""
    return {int(m[1]) for m in (re.match(r"第 (\d+) 行", w) for w in v.unread) if m}


_UD_REDO = "也要再問主人一次"


class _ud(_ex_new):
    """一份計劃的臨時專案。new=False 是舊計劃;rows 是 [(條款, 輸入, 預期, 來源)…]。"""

    def __init__(self, rows=(), new=True, quotes=_UD_Q1, clauses=None, table=None, created="2026-12-20", **kw):
        self.new = new
        cids = list(dict.fromkeys(r[0] for r in rows))
        super().__init__(quotes=quotes, clauses=clauses or _ud_cl(*cids), table=table if table is not None else "".join(f"| {' | '.join(r)} |\n" for r in rows),
                         since=_EX_ON if new else "9999-12-31", created=created, **kw)

    def __enter__(self):
        self.old_env = {k: _os_mod.environ.get(k) for k in ("LUMOS_UNDECIDED_SINCE", "LUMOS_TTY", "LUMOS_TTY_TIMEOUT")}
        _os_mod.environ.update(LUMOS_UNDECIDED_SINCE=_EX_ON if self.new else "9999-12-31", LUMOS_TTY="/nonexistent-tty", LUMOS_TTY_TIMEOUT="2")
        return super().__enter__()

    def __exit__(self, *a):
        for k, v in self.old_env.items():
            _os_mod.environ.pop(k, None) if v is None else _os_mod.environ.__setitem__(k, v)
        return super().__exit__(*a)

    def text(self):
        return self.plan.read_text(encoding="utf-8")

    def view(self, plan="P_計劃"):
        m = _load_lumos_inproc()
        env = m.Env(self.v)
        rel = f"Projects/{plan}.md"
        return m._ud_plan(env, self.d, rel, (self.v / rel).read_text(encoding="utf-8"))[0]

    def tid(self, cid, n=0):
        return [r["id"] for r in self.view().rows if r["clause"] == cid][n]

    def say(self, cid, quote, *flags, rc=0, n=0):
        return self.origin("--answer", cid if cid.startswith("t-") else self.tid(cid, n), f"--quote={quote}", *flags, rc=rc)

    def source(self, cid, n=0):
        return _ud_lines(self.text(), cid)[n].rsplit(" | ", 1)[1].removesuffix(" |")

    def row(self, cid, body=None, source=None, n=0):
        """手改那一列的預期或來源。"""
        ln = _ud_lines(self.text(), cid)[n]
        c = ln.strip("| ").split(" | ")
        c[2], c[3] = body or c[2], source or c[3]
        self.edit(ln, f"| {' | '.join(c)} |")

    def sign(self, rc=0, plan="P_計劃"):
        return self.run("signoff", plan, "--expected", "--note", "對過需求了", rc=rc)

    def gov(self, gate, kind):
        return _ck_gov(self.d, gate=gate, kind=kind)

    def signed(self):
        return self.gov("signoff", "expected-signed")


_UD_OK = ("S1", "300 點", "折 30 元", _UD_SRC1)


def _ud_two(source, body="照比例退", **kw):
    return _ud([_UD_OK, ("S2", "部分退貨", body, source)], **kw)


def t_undecided_says_next_step():
    """[待問 S1] 擋下之後講得出下一步:怎麼登記回答(計劃名加引號)、來源那一格寫成什麼;你先弄的登記完就講來源要引那句話。
    來由:沒看過程式的代理照訊息改 18 份,要翻說明才找得到登記指令,你先弄的三份都多改一次。
    翻紅釘:拿掉 _ud_sign_stop 那一行、_so_answer 那一行、_row 那句的寫法,各自紅。"""
    with _ud_two(_UD_ASK) as x:
        tid = x.tid("S2")
        r = x.sign(rc=2)
        check("S1 沒人回答:講登記的指令與計劃名", "spec-origin 'P_計劃' --answer 題號" in r.stderr and "--means" in r.stderr and tid in r.stderr, r.stderr)
        x.say("S2", "照比例還", "--means", "改成別的")
        check("S1 有人回了:講來源那一格寫成什麼", "來源寫成 Q2「引句」" in x.sign(rc=2).stderr)
    with _ud_two(_UD_ASK) as x:
        r = x.say("S2", "我不知道,你先弄", "--means", "你先弄", "--undo", "設定值")
        check("S10 你先弄:登記完就講來源引那句話、不是寫 AI 定", "來源要寫 Q2「引句」,不是寫 AI 定" in r.stdout, r.stdout)
    with _ud_two(_UD_ASK) as x:
        check("S1 簽核訊息講你先弄還要帶 --undo", "你先弄要再帶 --undo" in x.sign(rc=2).stderr)
        for flags in ((), ("--as-is",)):
            r = x.say("S2", "對,就這樣", *flags, rc=2)
            check(f"S10 待問的列主人說對({flags or '沒寫種類'}):兩邊講同一種寫法", "先把來源從待問改掉" in r.stderr and "再對那一列現在的題號登記 --as-is" in r.stderr and "就帶 --as-is" not in r.stderr, r.stderr)
    with _ud_two("還不知道,先照比例做") as x:
        check("S1 沒有要問的就不印登記的指令", "--answer 題號" not in x.sign(rc=2).stderr)


def t_undecided_sign_refused():
    """[待問 S1] 有一列沒決定、看不出誰定的、或有一行沒讀進去 → 整張表不簽,逐列講原因;正確的表照樣簽得過。
    翻紅釘:_ud_sign_stop 一律回 False → 每一條回傳碼都紅;_row 不看 kind == ask → 待問那三條紅。"""
    with _ud_two(_UD_ASK) as x:
        r = x.sign(rc=2)
        check("S1 待問沒回:不簽、列出 S2 還沒人回答、沒有新的簽核", "S2:還沒人回答" in r.stderr and "S1:" not in r.stderr and not x.signed(), r.stderr)
        x.say("S2", "照比例還", "--means", "改成別的")
        check("S1 回了、表沒改:有人回了,表還沒改", "有人回了(Q2),表還沒改" in x.sign(rc=2).stderr and x.source("S2") == _UD_ASK)
    with _ud([("S1", "300 點", "折 30 元", "主人在會議上說的"), ("S2", "部分退貨", "照比例退", _UD_ASK)], new=False) as x:
        r = x.sign(rc=2)
        check("S1 舊計劃只點名寫待問的那一列", "S2:還沒人回答" in r.stderr and "S1:" not in r.stderr, r.stderr)
    with _ud_two("還不知道,先照比例做") as x:
        check("S1 新計劃來源是散文:看不出誰定的", "S2:看不出是誰定的" in x.sign(rc=2).stderr)
    q = _UD_Q1 + _ex_q(2, "照比例退還點數") + _ex_q(3, "好,照建議") + _ex_q(4, "退一半點數", tail=" 被 Q2 取代")
    with _ud_two("Q2「照比例退還」", quotes=q) as x:
        tid = x.tid("S2")
        x.say(tid, "不對,整筆退", "--means", "改成別的")
        x.say(tid, "還是照比例", "--means", "改成別的")
        x.row("S2", body="照比例退一半", source="Q5「整筆退」")
        check("S1 引的那一筆後來改口:看不出誰定的", "看不出是誰定的" in x.sign(rc=2).stderr, x.text())
    for name, src in (("被取代", "Q4「退一半點數」"), ("只有同意", "Q3「好,照建議」")):
        with _ud_two(src, quotes=q) as x:
            check(f"S1 {name}:看不出誰定的", "S2:看不出是誰定的" in x.sign(rc=2).stderr)
    with _ud_two(_UD_AI) as x:
        x.edit(f"| S2 | 部分退貨 | 照比例退 | {_UD_AI} |", f"| S2 | 部分退貨 | 照比例退 | {_UD_AI} |\n| S2 | 整筆退 | 全退 |")
        no = next(i for i, ln in enumerate(x.text().splitlines(), 1) if "全退" in ln)
        check("S1 少一格:講第幾行", f"第 {no} 行" in x.sign(rc=2).stderr)
    with _ud_two(_UD_AI) as x:
        x.edit(f"| S2 | 部分退貨 | 照比例退 | {_UD_AI} |", f"| S2 | 部分退貨 | 照比例退 | {_UD_AI} |\n｜ S2 ｜ 整筆退 ｜ 全退 ｜ {_UD_ASK} ｜")
        no = next(i for i, ln in enumerate(x.text().splitlines(), 1) if "全退" in ln)
        r = x.sign(rc=2)
        check("S1 用全形直線寫的待問沒讀進表裡:不簽、講第幾行", f"第 {no} 行" in r.stderr and not x.signed(), r.stderr)
    with _ud([("S1", "沒選門市", "記成未定", "Q1「狀態記成未定」")], quotes=_ex_q(1, "沒選的話狀態記成未定")) as x:
        x.sign()
        check("S1 ★不能誤報★ 格子裡有「未定」兩個字照樣簽得過", len(x.signed()) == 1)
    with _ud([("S1", "300 點", "折 30 元", "`src/a.py`「RATE = 10」")], base={"src/a.py": "RATE = 10\n"}) as x:
        x.sign()
        _so_git(x.d, "rm", "-q", "src/a.py")
        _so_git(x.d, "add", "-A")
        _so_git(x.d, "commit", "-qm", "改寫", "--no-verify")
        _so_git(x.d, "branch", "-f", "main", "HEAD")
        x.sign()
        check("S1 ★不能誤報★ 引的舊程式後來改掉,照樣簽得過", len(x.signed()) == 2)


def t_undecided_sha_unchanged():
    """[待問 S2] 都有決定的表簽得過,指紋跟原本的算法一樣(舊簽核不會失效)。翻紅釘:指紋多包一層 → 最後一條紅。"""
    m = _load_lumos_inproc()
    for name, new, src in (("舊計劃、來源是散文", False, "主人在會議上說的"), ("新計劃、都有決定", True, _UD_AI)):
        with _ud_two(src, new=new) as x:
            want = m._expected_table_sha([list(_UD_OK), ["S2", "部分退貨", "照比例退", src]])
            r = x.sign()
            check(f"S2 {name}:簽得過、指紋一樣", [e["table_sha"] for e in x.signed()] == [want] and want[:12] in r.stdout, str(x.signed()))
    got = m._expected_table_sha([["S1", "300 點", "折 30 元", "主人在會議上說的"]])
    check("S2 指紋算法沒動(預期值是改動前那一版算出來的,寫死)", got == "4bf9f12bc0f8cfe96f8c58e034385081f6822cea2d07ae8c2db94e6c88d200ee", got)


def t_undecided_new_plan_stays_new():
    """[待問 S3] 新舊由機器判:建立日期寫早、改檔名都變不回舊計劃;淺複製裡的舊計劃仍是舊的。
    翻紅釘:_plan_day_is_new 不看 unseen_today → 第一條與第三條紅;讀不到歷史就當新的 → 淺複製那條紅。"""
    import shutil
    import subprocess as _sp
    with _ud_two("主人在會議上說的", created="2026-01-01") as x:
        check("S3 還沒進版控、建立日期寫早:仍是新的,看不出誰定的", "看不出是誰定的" in x.sign(rc=2).stderr)
        _so_git(x.d, "add", "-A")
        _so_git(x.d, "commit", "-qm", "plan", "--no-verify")
        x.plan.rename(x.plan.with_name("換名_計劃.md"))
        _so_git(x.d, "add", "-A")
        _so_git(x.d, "commit", "-qm", "mv", "--no-verify")
        check("S3 進版控後改日期、改檔名:仍是新的", "看不出是誰定的" in x.sign(rc=2, plan="換名_計劃").stderr)
        shallow = x.d.parent / (x.d.name + "-shallow")
        try:
            _sp.run(["git", "clone", "-q", "--depth", "1", f"file://{x.d}", str(shallow)], check=True, capture_output=True)
            kg = shallow / x.v.relative_to(x.d)
            run_inproc("signoff", "換名_計劃", "--expected", "--note", "對過需求了", vault=kg, expect_rc=0)
            check("S3 淺複製裡建立日期早的:仍是舊計劃,簽得過", True)
        finally:
            shutil.rmtree(shallow, ignore_errors=True)


def t_undecided_gate_one_line():
    """[待問 S4] 風險低的計劃:規格閘多印一行還沒決定幾列、哪幾條;回傳碼跟沒有待問時一樣。"""
    got = {}
    for name, src in (("有", _UD_ASK), ("沒有", _UD_AI)):
        with _ud_two(src) as x:
            r = x.gate()
            got[name] = r
    check("S4 印還沒決定 1 列(S2),而且講清楚這裡只印", "還沒決定 1 列(S2)" in got["有"].stdout and "這裡只印" in got["有"].stdout, got["有"].stdout)
    check("S4 沒有待問就不印那一行", "還沒決定" not in got["沒有"].stdout, got["沒有"].stdout)
    check("S4 回傳碼一樣", got["有"].returncode == got["沒有"].returncode, f"{got['有'].returncode} {got['沒有'].returncode}")


def _ud_five(x, cids, evs=()):
    """五站各自講的狀態 → [{條款: 狀態的中文}…](出處報告、規格閘、條款追溯、簽核、選擇點)。"""
    m = _load_lumos_inproc()
    zh = m._ud_module().ZH
    origin, gate, trace = x.origin().stdout, x.gate().stdout, x.run("spec-trace", "P_計劃", rc=None).stdout
    sign = x.run("signoff", "P_計劃", "--expected", "--note", "對過需求了", rc=None)
    okc = m._ChoiceClauseOk(lambda _p: x.text(), lambda: (list(evs), None) if evs else m._gov_vc_gate_events(x.d, ("spec-gate", "situation-rule")), m._choice_plan_new(x.d))

    def line(out, rx):
        hit = re.search(rx, out)
        return next((w for w in sorted(zh.values(), key=len, reverse=True) if hit and hit[1].startswith(w)), None)
    tail = sign.stdout + sign.stderr
    return [{c: line(origin, rf"(?m)^  {c} (.*)$") for c in cids}, {c: line(gate, rf"逐條狀態:.*?{c} ([^、\n]*)") for c in cids},
            {c: line(trace, rf"(?m)^. \[{c}\].*? → (.*)$") for c in cids},
            {c: line(tail, rf"逐條狀態:.*?{c} ([^、\n]*)") or ("還沒決定" if f"{c}:" in sign.stderr else None) for c in cids},
            {c: "主人確認過" if okc.ok("Projects/P_計劃.md", c) else line(okc.say("Projects/P_計劃.md", c), r"現在是:(.*)\)") for c in cids}]


def t_owner_said_same_everywhere():
    """[待問 S5] 同一條條款決定了沒、主人確認過沒,五站講的一樣。
    翻紅釘:任何一站自己另外判 → 那一站跟別站不同,第一條紅。"""
    rows = [("S1", "300 點", "折 30 元", _UD_SRC1), ("S2", "500 點", "折 50 元", _UD_AI), ("S3", "部分退貨", "照比例退", _UD_ASK), ("S4", "100 點", "折 10 元", _UD_SRC1), ("S5", "0 點", "不折", "`src/a.py`「RATE = 10」")]
    want = {"S1": "主人確認過", "S2": "AI 定", "S3": "還沒決定", "S4": "引得到話(決不決定得了沒查)", "S5": "原本就這樣"}
    with _ud(rows, base={"src/a.py": "RATE = 10\n"}) as x:
        x.say("S1", "對,就這樣", "--as-is")
        got = _ud_five(x, want)
        got[3] = {c: s or want[c] if c != "S3" else s for c, s in got[3].items()}      # 有待問時簽核只列擋下的那幾條
        check("S5 五站講的狀態逐條相同", all(g == want for g in got), "\n".join(map(str, got)))
        x.row("S3", source=_UD_AI)
        got = _ud_five(x, want)
        check("S5 沒有待問時簽核逐條印的也相同", all(g == {**want, "S3": "AI 定"} for g in got), "\n".join(map(str, got)))
    with _ud([("S1", "300 點", "折 30 元", _UD_AI), ("S1", "500 點", "折 50 元", _UD_AI)]) as x:
        x.say("S1", "對的", "--as-is")
        got = _ud_five(x, ["S1"])
        check("S5 兩列只回了一列:五站都不算主人確認過", all(g == {"S1": "AI 定"} for g in got), str(got))
    m = _load_lumos_inproc()
    with _ud([_UD_OK, ("S2", "500 點", "折 50 元", _UD_AI)], clauses=_ud_cl("S1", "S2")) as x:
        ln = next(s for s in x.text().splitlines() if s.startswith("- [S2]"))
        m._gate_event(x.d, "situation-rule", "situation-rule", "人裁", nodes=["Projects/P_計劃.md"], extra={"plan": "Projects/P_計劃.md", "clause_id": "S2", "clause_sha": m._clause_sha(ln)})
        got = [g["S2"] for g in _ud_five(x, ["S2"])]
        check("S5 有對得上的人裁寫回:五站都算主人確認過", got == ["主人確認過"] * 5, str(got))
        x.edit("| S2 | 500 點 | 折 50 元 | " + _UD_AI + " |\n", "")
        check("S5 沒有列的條款有人裁寫回:也算", x.view().clause("S2") == "owner")
        x.edit(ln, ln.replace("照表處理", "照新表處理"))
        check("S5 條款改了字,舊的人裁對不上就不算", x.view().clause("S2") is None)


def t_owner_said_last_answer():
    """[待問 S6] 主人確認過看同一列最後那一筆照這樣,條款、輸入、預期都要跟當時一樣。
    翻紅釘:只比條款與輸入 → 改預期那條紅;退回更早那一筆 → 寫壞那條紅。"""
    with _ud_two(_UD_AI, body="折 30 元") as x:
        x.say("S2", "可以", "--as-is")
        check("S6 照這樣算主人確認過", x.view().clause("S2") == "owner")
        x.row("S2", body="折 300 元")
        check("S6 之後改預期就不算", x.view().clause("S2") == "ai")
    with _ud_two(_UD_AI, body="折 30 元") as x:
        x.say("S2", "可以", "--as-is")
        x.say("S2", "想想還是不要這樣", "--means", "不要這樣")
        x.row("S2", source=_UD_AI)
        check("S6 照這樣之後改口:不算主人確認過、簽不了,講是哪一筆改口", x.view().clause("S2") == "undecided" and f"主人說不要這樣(Q3),改好{_UD_REDO}" in x.sign(rc=2).stderr)
    with _ud([("S1", "300 點", "折 30 元", "主人在會議上說的"), ("S2", "部分退貨", "整筆退", _UD_ASK)], new=False) as x:
        x.say("S2", "照比例", "--means", "改成別的")
        x.row("S2", body="照比例退", source="Q2「照比例」")
        x.sign()
        check("S6 舊計劃的待問登記得進去、改好後簽得過", len(x.signed()) == 1)
    with _ud([_UD_OK]) as x:
        x.say("S1", "對的", "--as-is")
        check("S6 引主人原話的列,回照這樣算主人確認過", x.view().clause("S1") == "owner")
        x.edit("## 驗收條款", f"- [Q3] 主人 答 {x.tid('S1')} 照這樣\n  > 後來講的\n\n## 驗收條款")
        check("S6 照這樣之後又有一筆寫壞的:不算主人確認過", x.view().clause("S1") != "owner", x.text())
    with _ud([_UD_OK, ("S2", "部分退貨", "照比例退", _UD_AI), ("S2", "部分退貨", "點數不還", _UD_ASK)]) as x:
        x.say("S2", "可以", "--as-is")
        check("S6 同一條、輸入一樣的兩列只回答了一列:另一列還是沒人回答", "還沒人回答" in x.sign(rc=2).stderr and x.view().clause("S2") == "undecided", x.text())
    with _ud([("S1", "很長的情形" * 130, "折 30 元", _UD_AI)]) as x:
        r = x.say("S1", "對的", "--as-is", rc=2)
        check("S6 列太長、印給主人看的字截斷了:照這樣登記不進去,講拆成兩列", "拆成兩列" in r.stderr and "[Q2]" not in x.text(), r.stderr)
        x.say("S1", "對的", "--means", "改成別的")
        x.row("S1", source=_UD_AI)
        x.edit(" 另有說法\n", " 照這樣\n")
        x.edit("這一筆是:改成別的", "這一筆是:照這樣")
        check("S6 手寫成照這樣、連當時問的那一行都在:看不到整個預期,也不算主人確認過", x.view().clause("S1") != "owner", x.text())


def t_owner_said_old_form():
    """[待問 S7] 條款那一行寫「使用者 日期」加原話:只有舊計劃算主人確認過。翻紅釘:新計劃也認 → 第一條紅。"""
    cl = _ud_cl("S1", tail=" 使用者 2026-12-01:「滿額就折 30 元」")
    for name, new, want in (("新計劃不算", True, "said"), ("舊計劃算", False, "owner")):
        with _ud([_UD_OK], clauses=cl, new=new) as x:
            check(f"S7 {name}", x.view().clause("S1") == want, x.view().clause("S1"))


class _ud_tty:
    """開一個虛擬終端預先餵答案;答完還原。"""

    def __init__(self, answer):
        self.answer = answer

    def __enter__(self):
        self.master, self.slave = _os_mod.openpty()
        _os_mod.environ["LUMOS_TTY"] = _os_mod.ttyname(self.slave)
        _os_mod.write(self.master, self.answer)

    def __exit__(self, *_a):
        _os_mod.environ["LUMOS_TTY"] = "/nonexistent-tty"
        _os_mod.close(self.master)
        _os_mod.close(self.slave)


def t_answer_recorder():
    """[待問 S8] 登記時記下是本人在終端打的還是 AI 代記,計劃與治理帳各一份。
    翻紅釘:一律寫本人 → 沒有終端那條紅;Ctrl-C 當成 AI 代記照寫 → 計劃不動那條紅。"""
    m = _load_lumos_inproc()
    with _ud_two(_UD_AI) as x:
        x.say("S2", "對的", "--as-is")
        ev = x.gov("spec-gate", "answer-recorded")
        check("S8 沒有終端:計劃寫 AI 代記,帳一筆 ai", "記的人:AI 代記;" in x.text() and [e["origin"] for e in ev] == ["ai"] and ev[0]["quote"] == "對的", str(ev))
        with _ud_tty(b"y\n"):
            x.say("S1", "對的", "--as-is")
        with _ud_tty(b"n\n"):
            x.say("S1", "對,沒錯", "--as-is")
        check("S8 終端答 y 記本人、答 n 記 AI 代記", re.findall(r"記的人:([^;)]*)[;)]", x.text()) == ["AI 代記", "本人在終端", "AI 代記"] and [e["origin"] for e in x.gov("spec-gate", "answer-recorded")] == ["ai", "human", "ai"], x.text())
        before, n, was = x.text(), len(_ck_gov(x.d, gate="spec-gate")), m._confirm_tty

        def ctrl_c(*_a, **_k):
            raise KeyboardInterrupt
        m._confirm_tty = ctrl_c
        try:
            x.say("S1", "對的", "--as-is", rc=1)
        finally:
            m._confirm_tty = was
        check("S8 按 Ctrl-C:計劃與帳都不動", x.text() == before and len(_ck_gov(x.d, gate="spec-gate")) == n)
        x.edit("記的人:AI 代記;", "記的人:本人在終端;")
        check("S8 手改成本人:照 AI 代記印,講帳上對不到", "AI 代記,帳上對不到本人登記的紀錄" in x.sign().stdout)
    if _os_mod.geteuid() == 0:
        return
    with _ud_two(_UD_AI) as x:
        led = x.d / "docs" / ".governance-log.jsonl"
        led.touch()
        led.chmod(0o444)
        try:
            r = x.say("S2", "對的", "--as-is", rc=2)
        finally:
            led.chmod(0o644)
        check("S8 帳寫不進去:計劃留著、回傳 2、講帳沒記到", "[Q2]" in x.text() and "治理帳記不進去" in r.stderr, r.stderr)


def t_recorder_on_sign_screen():
    """[待問 S9] 簽核前把表上用到的回答印出來:原話、誰說的、記的人。翻紅釘:只印記的人 → 原話那條紅。"""
    with _ud([("S1", "300 點", "折 30 元", _UD_AI), ("S2", "部分退貨", "照比例退", _UD_AI)]) as x:
        x.say("S1", "就這樣做沒問題", "--as-is", "--who", "協調者")
        x.edit("## 驗收條款", f"- [Q3] 協調者 2026-12-21 答 {x.tid('S2')} 照這樣\n  > 比例退合理\n  (問的是:S2:「部分退貨」→「照比例退」;{_UD_AI})\n\n## 驗收條款")
        out = x.sign().stdout
        a, b = (next((ln for ln in out.splitlines() if w in ln), "") for w in ("就這樣做沒問題", "比例退合理"))
        check("S9 代記的那一筆:原話、協調者、AI 代記", "協調者" in a and "AI 代記" in a and "照這樣" in a, out)
        check("S9 手寫的那一筆:原話、協調者、手寫沒有紀錄", "協調者" in b and "手寫,沒有紀錄" in b, out)


def t_other_answer_becomes_ask():
    """[待問 S10] 主人不是回照這樣:那一列的來源改成待問,改好之前簽不了;沒寫種類、你先弄沒寫改哪一種就不登記。
    翻紅釘:只登記不改表 → 第一條紅;只有同意的話照收 → 「可以」那條紅。"""
    import json as _j
    with _ud_two(_UD_AI) as x:
        x.say("S2", "不要,整筆退", "--means", "不要這樣")
        check("S10 來源變成待問、簽不了", x.source("S2") == "待問:主人另有說法(見 Q2)" and "有人回了(Q2)" in x.sign(rc=2).stderr, x.text())
    with _ud([("S1", "300 點", "折 30 元", _UD_AI), ("S2", "部分退貨", "照比例退", _UD_AI)]) as x:
        p = Path(f"{x.d}-asked.json")
        one = lambda cid, a, b: {"id": x.tid(cid), "question": f"{cid} 怎麼做", "options": {"A": a, "B": b}, "now": "A"}
        p.write_text(_j.dumps([one("S1", "折 30 元", "折 50 元"), one("S2", "照比例退", "整筆退")], ensure_ascii=False), encoding="utf-8")
        try:
            x.origin("--asked", str(p), "--quote=AB")
        finally:
            p.unlink()
        check("S10 選項代號:回 A 的列不變、回 B 的列變待問並記成改成別的", x.source("S1") == _UD_AI and x.source("S2") == "待問:主人另有說法(見 Q3)" and "這一筆是:改成別的" in x.text() and x.view().clause("S1") == "owner", x.text())
    for name, src in (("AI 定", _UD_AI), ("待問", _UD_ASK)):
        with _ud_two(src) as x:
            before = x.text()
            r = x.say("S2", "可以", rc=2)
            check(f"S10 {name}的列只回「可以」、沒寫種類:不登記、叫人補種類", x.text() == before and "--means" in r.stderr, r.stderr)
    with _ud_two("待問:要照比例退嗎") as x:
        x.say("S2", "可以", "--means", "改成別的")
        x.row("S2", source="Q2「可以」")
        check("S10 待問「要照比例退嗎」回可以、登記成改成別的:內容沒換就簽不了,講可以改登記 --as-is", "主人講了別的答案(Q2),內容還沒改" in x.sign(rc=2).stderr)
        x.say("S2", "可以", "--as-is")
        x.sign()
        check("S10 同一句話對現在這一列登記 --as-is:簽得過,算主人確認過", len(x.signed()) == 1 and x.view().clause("S2") == "owner")
    with _ud_two(_UD_AI) as x:
        before = x.text()
        r = x.say("S2", "你先弄", "--means", "你先弄", rc=2)
        check("S10 你先弄沒寫 --undo:不登記,講寫不出來就是改不回來", x.text() == before and "寫不出來就是改不回來" in r.stderr, r.stderr)


def t_not_wanted_recorded():
    """[待問 S11] 主人主動說這不是我要的:那一條的每一列改成待問,並記下當初有沒有列過。
    翻紅釘:只改 AI 定的列 → 第一條紅;看到待問就算列過 → S3 登記兩次那條紅。"""
    q = _UD_Q1 + _ex_q(2, "部分退貨照比例")
    rows = [_UD_OK, ("S2", "部分退貨", "照比例退", "Q2「照比例」"), ("S2", "整筆退貨", "折 300 元", _UD_AI), ("S3", "過期", "不能用", "Q2「照比例」")]
    m = _load_lumos_inproc()
    with _ud(rows, quotes=q) as x:
        r = x.origin("--not-wanted", "S2", "--quote=我不要折 300 元")
        ev = x.gov("spec-gate", "not-wanted")
        check("S11 兩列都變待問、記在清單上查不到回答", [x.source("S2", n)[:3] for n in (0, 1)] == ["待問:"] * 2 and [e["was_listed"] for e in ev] == ["listed"] and "在清單上、查不到回答" in r.stdout, x.text() + str(ev))
        rep = m._so_report(m.Env(x.v), "Projects/P_計劃.md", x.text())
        check("S11 ★主人說不要的 300 不算他說過★,別列用到照問", not m._so_human_source(rep["quotes"]).has("num", "300"))
        x.origin("--not-wanted", "S2", "--quote=真的不要")
        check("S11 同一條再登記:仍是在清單上、查不到回答", [e["was_listed"] for e in x.gov("spec-gate", "not-wanted")] == ["listed"] * 2)
        x.origin("--not-wanted", "S3", "--quote=過期也要能用")
        x.origin("--not-wanted", "S3", "--quote=過期也要能用啦")
        check("S11 只有引原話的列,連登記兩次都是查不到列過", [e["was_listed"] for e in x.gov("spec-gate", "not-wanted")][2:] == ["unknown"] * 2, str(x.gov("spec-gate", "not-wanted")))
    with _ud_two(_UD_AI) as x:
        x.say("S2", "對的", "--as-is")
        x.origin("--not-wanted", "S2", "--quote=我不要這個")
        check("S11 先前回答過題目的:記問過、回過", [e["was_listed"] for e in x.gov("spec-gate", "not-wanted")] == ["answered"])
        check("S11 統計印得出三種各幾次", "問過、回過 1" in run_inproc("gov", "--stats", vault=x.v).stdout)
    with _ud([("S1", "300 點", "折 30 元", "主人在會議上說的"), ("S2", "部分退貨", "照比例退", "主人在會議上說的")], new=False) as x:
        x.origin("--not-wanted", "S2", "--quote=我不要這個")
        check("S11 舊計劃:變待問、簽不了", x.source("S2").startswith("待問:") and "有人回了" in x.sign(rc=2).stderr)
    with _ud_two(_UD_ASK) as x:
        x.origin("--not-wanted", "S2", "--quote=我不要這個")
        check("S11 原本就是待問:來源不變,有人回了、表還沒改", x.source("S2") == _UD_ASK and "有人回了(Q2),表還沒改" in x.sign(rc=2).stderr)
    with _ud_two(_UD_AI) as x:
        x.origin("--not-wanted", "S2", "--quote=我不要這個")
        other = x.plan.with_name("別份_計劃.md")
        other.write_text(x.text().replace("第 2 種情形", "第二種情形").replace("| S1 | 300 點 | 折 30 元 | " + _UD_SRC1 + " |\n", "").replace("- [S1]", "- 舊"), encoding="utf-8")
        check("S11 改成待問之後條款改字、搬到另一份:另一份簽不了", "S2:" in x.sign(rc=2, plan="別份_計劃").stderr)


def t_not_wanted_cannot_edit():
    """[待問 S12] 沒有列可改、讀完之後被別人改過、條款寫 none:都不動計劃的表。
    翻紅釘:_ud_edit 不核對那一行 → 「別人改了」那條紅。"""
    m = _load_lumos_inproc()
    with _ud([_UD_OK], clauses=_ud_cl("S1", "S3")) as x:
        before = x.text()
        r = x.origin("--not-wanted", "S3", "--quote=我不要這個", rc=2)
        check("S12 沒有列:計劃一字不變、帳一筆、回傳 2、講表還沒改", x.text() == before and len(x.gov("spec-gate", "not-wanted")) == 1 and "表還沒改" in r.stderr, r.stderr)
        r = x.origin("--not-wanted", "none", "--quote=少了贈品")
        check("S12 none:計劃不變、記查不到列過、回傳 0", x.text() == before and x.gov("spec-gate", "not-wanted")[-1]["was_listed"] == "unknown")
        r = x.origin("--not-wanted", "S9", "--quote=我不要這個", rc=2)
        check("S12 沒有的條款編號:不記", len(x.gov("spec-gate", "not-wanted")) == 2, r.stderr)
    with _ud_two(_UD_AI) as x:
        was = m._ud_who_typed

        def other_edits():
            x.row("S2", body="別人剛改的")
            return "ai"
        m._ud_who_typed = other_edits
        try:
            r = x.origin("--not-wanted", "S2", "--quote=我不要這個", rc=None)
        finally:
            m._ud_who_typed = was
        check("S12 讀完之後那一行被別人改了:整件不寫、叫人重跑", r.returncode != 0 and "重跑" in r.stderr and "別人剛改的" in x.text() and "[Q2]" not in x.text() and not x.gov("spec-gate", "not-wanted"), r.stderr)


def t_sign_lists_ai_decided():
    """[待問 S13] 簽核列出 AI 先定而主人沒回的,簽核與被擋的事件都帶件數。翻紅釘:件數只算沒回的 → 事件那條紅。"""
    rows = [("S1", "300 點", "折 30 元", _UD_AI), ("S2", "部分退貨", "照比例退", _UD_AI), ("S3", "過期", "不能用", _UD_AI)]
    with _ud(rows) as x:
        x.say("S1", "對的", "--as-is")
        r = x.sign()
        e = x.signed()[0]
        check("S13 列出沒回的兩件,S1 不在裡面", "AI 先定、主人沒確認過的 2 件" in r.stdout and all(w not in _ex_part(r.stdout, "主人沒確認過的 2 件") for w in ("300 點",)), r.stdout)
        check("S13 簽核事件:AI 定沒回 2、你先弄 0、確認過 1、全部 3", [e[k] for k in ("ai_open", "handed", "confirmed", "total")] == [2, 0, 1, 3], str(e))
        check("S13 gov --stats 看得到件數", "簽過的表共 3 列:主人確認過 1、主人說你先弄 0、AI 定而主人沒回 2" in run_inproc("gov", "--stats", vault=x.v).stdout)
    with _ud([*rows[:2], ("S3", "過期", "不能用", _UD_ASK)]) as x:
        x.sign(rc=2)
        x.sign(rc=2)
        got = [e["undecided_rows"] for e in x.gov("signoff", "expected-undecided")]
        check("S13 簽兩次都被擋:帳只有一筆,帶各種件數", got == [{"ask": 1, "no_owner": 0, "ai_open": 2, "unread": 0, "again": 0, "rejected": 0, "numbers": 0}], str(got))
        x.row("S2", source=_UD_ASK)
        x.sign(rc=2)
        check("S13 表變了再被擋:另記一筆", len(x.gov("signoff", "expected-undecided")) == 2)


def t_derived_value_not_asked():
    """[待問 S14] 整筆原話是一句比例、照它整除算得出預期的值:不問,移到旁邊印條款、算式與那句話;看不準的照問。
    翻紅釘:從原話裡抽一句來算 → 「滿 1000 元才能用」那條紅;不看整除 → 捨去後剛好相等那條紅。"""
    rate = "100 點折 10 元。"

    def got(quote, inp, exp, src=None, more=""):
        with _ud([("S1", inp, exp, src or f"Q1「{quote.rstrip('。')}」")], quotes=_ex_q(1, quote) + more) as x:
            js = x.js()
            return {v["value"] for it in js["ask"] + js["rest"] for v in it["values"]}, js.get("derived") or [], x.origin().stdout
    asked, side, out = got(rate, "300 點", "折 30 元")
    check("S14 不在要問的題裡,旁邊印條款、算式與那句話", "30" not in asked and any(w in ln and "S1" in ln and "100 點折 10 元" in ln for w in ("300÷100×10=30",) for ln in out.splitlines()) and len(side) == 1, out)
    for name, quote in (("旁邊有條件", "滿 1000 元才能用。100 點折 10 元。"), ("超過", "超過 100 點折 10 元。"), ("反話", "100 點折 10 元。這樣不行")):
        asked, side, out = got(quote, "300 點", "折 30 元", src="Q1「100 點折 10 元」")
        check(f"S14 {name}:照問", "30" in asked and not side, out)
    for name, inp, exp, want in (("不足一份", "250 點", "折 25 元", "25"), ("不足一份、捨去後剛好相等", "250 點", "折 20 元", "20"), ("單位對不上", "訂單 500 元", "折 50 元", "50")):
        asked, side, out = got(rate, inp, exp)
        check(f"S14 {name}:照問", want in asked and not side, out)
    check("S14 0 點不算換算", not got(rate, "0 點", "折 0 元")[1])
    asked, side, out = got(rate, "300 點", "折 30 元", src="Q1「100 點折 10 元」;Q2「點數」", more=_ex_q(2, "點數要能用"))
    check("S14 來源引兩筆:照問", "30" in asked and not side, out)
    with _ud([("S1", "300 點", "折 30 元", "Q1「100 點折 10 元」")], quotes=_ex_q(1, rate, tail=" 被 Q2 取代") + _ex_q(2, "改成 200 點折 10 元")) as x:
        js = x.js()
        check("S14 那一筆被取代了:照問", "30" in {v["value"] for it in js["ask"] + js["rest"] for v in it["values"]} and not js.get("derived"), str(js["ask"]))


def t_choice_points_says_unchecked():
    """[待問 S15] 改到 C# 而專案沒宣告測試平台:印幾支沒查;Kotlin 不看宣告、有查,不印。翻紅釘:_unseen_undeclared_lines 回空 → 第一條紅。"""
    src, hits = _cs_cmp()
    for name, change, want in (("兩支 C#", {_CS_MAIN: src, _CS_MAIN.replace(".cs", "2.cs"): src}, "2 支 .cs 正式碼沒查:沒宣告測試平台"), ("Kotlin", {"app/src/main/java/x/Vm.kt": "package x\nfun a(n: Int) = n > 3\n"}, None)):
        root = _cs_repo(change, config=None)
        try:
            _rc, out, err, _f = _cs_points(root, _cs_fake_sg({src: hits}))
            check(f"S15 {name}", (want in out) if want else "沒宣告測試平台" not in out, out + err)
        finally:
            import shutil
            shutil.rmtree(root, ignore_errors=True)


def t_answer_kinds_pass():
    """[待問 S16] 四種回答各一題正確用法,都簽得過,種類與原話印在同一行;不要這樣的改好還要再問一次(翻案:原本改好就簽得過,見 Projects/預期值表每一列固定編號_計劃〈改掉的裁定〉)。翻紅釘:_ud_print_sign 不印 other_answers → 改成別的、不要這樣兩條紅。"""
    with _ud_two(_UD_AI, body="折 30 元") as x:
        x.say("S2", "就 30 元", "--as-is")
        out = x.sign().stdout
        check("S16 照這樣:簽得過、主人確認過 1 列、印原話", x.signed()[0]["confirmed"] == 1 and any("照這樣" in ln and "就 30 元" in ln for ln in out.splitlines()), out)
    for means, said, body in (("改成別的", "改成 20 元", "折 20 元"), ("不要這樣", "不要折 30 元", "折 20 元")):
        with _ud_two(_UD_AI, body="折 30 元") as x:
            x.say("S2", said, "--means", means)
            check(f"S16 {means}:表沒改之前簽不了", "有人回了(Q2)" in x.sign(rc=2).stderr)
            x.row("S2", body=body, source=f"Q2「{said}」")
            if means == "不要這樣":
                check("S16 不要這樣:改好、引它,還是簽不了,要再問一次", _UD_REDO in x.sign(rc=2).stderr and not x.signed())
                x.say("S2", "20 元可以", "--as-is")
            out = x.sign().stdout
            check(f"S16 {means}:改好、引它,簽得過;種類與原話同一行", any(f"【{means}】" in ln and said in ln for ln in out.splitlines()), out)
    with _ud_two(_UD_AI, body="折 30 元") as x:
        x.say("S2", "不知道,你先弄", "--means", "你先弄", "--undo", "設定值")
        x.row("S2", source="Q2「你先弄」")
        out, e = x.sign().stdout, x.signed()[0]
        part = _ex_part(out, "主人說你先弄的 1 件")
        check("S16 你先弄:簽得過,列在授權那一段、印原話、不算確認過", "不知道,你先弄" in part and "你先弄" in part and (e["handed"], e["confirmed"]) == (1, 0), out)


def t_other_answers_always_shown():
    """[待問 S17] 主人說的不是照這樣,那一列後來不管變成什麼樣子、還在不在,畫面都印那一筆的種類與原話,而且不說主人確認過。
    還在表上的要再問一次才簽得過(翻案,見 Projects/預期值表每一列固定編號_計劃〈改掉的裁定〉)。翻紅釘:只印表上引到的回答 → 三條都紅。"""
    gone = lambda x: (x.edit(_ud_lines(x.text(), "S2")[0] + "\n", ""), x.edit(_ud_cl("S2"), ""))
    for name, change, rc in (("只換來源", lambda x: x.row("S2", source=_UD_AI), 2), ("整列改寫", lambda x: x.row("S2", body="折 20 元", source=_UD_AI), 2), ("整列拿掉", gone, 0)):
        with _ud_two(_UD_AI, body="折 30 元") as x:
            x.say("S2", "這個我不要", "--means", "不要這樣")
            change(x)
            out, r = x.origin().stdout, x.sign(rc=rc)
            check(f"S17 {name}:照樣印種類與原話,{'要再問一次' if rc else '簽得過'}、不算確認過", any("【不要這樣】(Q2" in ln and "這個我不要" in ln for ln in out.splitlines()) and "有沒有照做" in out and (_UD_REDO in r.stderr if rc else "【不要這樣】(Q2" in r.stdout and x.signed()[0]["confirmed"] == 0), out + r.stderr)
    with _ud_two(_UD_AI, body="折 30 元") as x:
        x.say("S2", "不太對喔")
        check("S17 登記時沒寫種類:記成不要這樣", "這一筆是:不要這樣" in x.text())
        x.edit("這一筆是:不要這樣;", "")
        x.row("S2", source=_UD_AI)
        check("S17 舊紀錄沒寫種類:印成不要這樣", "【不要這樣】(Q2" in x.origin().stdout)


# ── 代碼審第一輪補的:「哪一筆回答講的是哪一列、當時的值是什麼」認錯,該停的表就簽得過 ──

def t_answer_odd_cells():
    """[待問 S10] 格子裡有切割用的符號、表情符號、看不見的字時,照這樣認得出同一列;內容一改就不算。
    翻紅釘:登記時不把格子裡的「」換成『』 → 判當初有沒有列過那條紅;confirmed 不比當時問的字 → 改了內容那幾條紅。"""
    for name, given, body in (("預期有引號接分號", "部分退貨", "畫面顯示「餘額不足」;不扣款"), ("輸入有引號接箭頭", "狀態「A1」→「B2」", "整筆退"), ("兩種都有", "按「退貨」→「確認」扣 3 點", "顯示「折 30 元」;按鈕停用"),
                              ("表情符號", "部分退貨", "按鈕寫⚠️全部扣回"), ("看不見的字", "部分退貨", "整筆\u200b退")):
        with _ud([_UD_OK, ("S2", given, body, _UD_AI)]) as x:
            x.say("S2", "就照這樣做", "--as-is")
            was = x.view().clause("S2")
            x.row("S2", body=body + "再送一點")
            check(f"S10 {name}:照這樣算確認過,改了預期就不算", (was, x.view().clause("S2")) == ("owner", "ai"), x.text())
    with _ud_two(_UD_AI, body="整\u200b筆退") as x:
        x.say("S2", "就照這樣做", "--as-is")
        x.row("S2", body="整筆退")
        check("S6 確認過之後只刪掉一個看不見的字:還算主人確認過", x.view().clause("S2") == "owner", x.text())
    with _ud([_UD_OK, ("S2", "狀態「A1」→「B2」", "按鈕寫「確定」;待問:這幾個字不顯示", _UD_SRC1)]) as x:
        x.origin("--not-wanted", "S2", "--quote=我不要這個")
        x.origin("--not-wanted", "S2", "--quote=真的不要這個")
        check("S10 判當初有沒有列過,看的是來源那一格", [e["was_listed"] for e in x.gov("spec-gate", "not-wanted")] == ["unknown"] * 2, str(x.gov("spec-gate", "not-wanted")))


def t_asked_now_is_the_row():
    """[待問 S9] 用選項代號回答:now 那個選項要就是表上那一列的預期,不然整件不登記。
    翻紅釘:_sa_match 不比對 → 第一條紅。"""
    import json as _json
    for now, rc in (("A", 2), ("B", 0)):
        with _ud_two(_UD_AI, body="退 30 元") as x:
            tid, q = x.tid("S2"), x.d / "q.json"
            q.write_text(_json.dumps([{"id": tid, "question": "部分退貨退多少", "options": {"A": "退 50 元", "B": "退 30 元"}, "now": now}], ensure_ascii=False), encoding="utf-8")
            was = x.text()
            r = x.origin("--asked", str(q), "--quote=B" if rc == 0 else "--quote=A", rc=rc)
            check(f"S9 now 寫 {now}:{'對得上表就算確認過' if rc == 0 else '對不上表就不登記、講原因'}", x.view().clause("S2") == "owner" if rc == 0 else "表上那一列" in r.stderr and x.text() == was, r.stderr)


def t_asked_now_same_words():
    """[待問 S9] now 那個選項要跟表上的預期一字不差,只是包含、差一個逗號、空白、大小寫或數字寫法都不算。翻紅釘:改回比包含 → 前五條紅;改回丟標點的比法 → 逗號、版本、大小寫那幾條紅。"""
    import json as _json
    for body, opt, ok in (("折 30 元", "不折 30 元", False), ("30 元", "130 元", False), ("折 30", "折 300", False), ("退款", "不可退款", False), ("扣款", "扣款失敗時不處理", False),
                          ("折 30 元", "折30元", False), ("不可以", "不,可以", False), ("版本 1.10 以上", "版本 1.1 以上", False), ("上限 5MB", "上限 5Mb", False), ("折 30 元", " 折 30 元 ", True), ("折 30 元", "折  30 元", False), ("顯示「餘額不足」", "顯示「餘額不足」", True), ("按鈕寫⚠️退", "按鈕寫⚠️退", True), ("按鈕寫⚠\ufe0f退", "按鈕寫⚠退", False)):
        with _ud_two(_UD_AI, body=body) as x:
            q, was = x.d / "q.json", x.text()
            q.write_text(_json.dumps([{"id": x.tid("S2"), "question": "怎麼做", "options": {"A": opt, "B": "別的做法"}, "now": "A"}], ensure_ascii=False), encoding="utf-8")
            x.origin("--asked", str(q), "--quote=A", rc=0 if ok else 2)
            check(f"S9 表上「{body}」、選項「{opt}」:{'算確認過' if ok else '不登記'}", x.view().clause("S2") == "owner" if ok else x.text() == was)


def t_asked_same_refusals():
    """[待問 S9] 用代號回照這樣,跟 --as-is 同樣的兩種不收:列太長、題號是舊的。翻紅釘:_sa_answer 不問 _ud_means_refuse → 兩條都紅。"""
    import json as _json

    def ask(x, tid, opt):
        q = x.d / "q.json"
        q.write_text(_json.dumps([{"id": tid, "question": "怎麼做", "options": {"A": opt, "B": "別的做法"}, "now": "A"}], ensure_ascii=False), encoding="utf-8")
        was = x.text()
        return x.origin("--asked", str(q), "--quote=A", rc=2), was
    with _ud([_UD_OK, ("S2", "條件很多" * 160, "折 30 元", _UD_AI)]) as x:
        r, was = ask(x, x.tid("S2"), "折 30 元")
        check("S9 列太長:不登記、講太長", "太長" in r.stderr and x.text() == was, r.stderr)
    with _ud_two(_UD_AI, body="折 30 元") as x:
        old = x.tid("S2")
        x.say("S2", "折 20 就好", "--means", "改成別的")
        x.row("S2", body="折 20 元", source="Q2「折 20 就好」")
        r, was = ask(x, old, "折 30 元")
        check("S9 舊題號:不登記、印現在的題號", x.tid("S2") in r.stderr and x.text() == was, r.stderr)


def t_undecided_same_state_when_old_code():
    """[待問 S5] 引舊程式的列,讀得到檔的站跟讀不到的站同一個狀態。翻紅釘:出處報告拿讀過檔的結果去判 → 紅。"""
    for src, ok in (("`app/Old.kt`「部分退貨照比例」", True), ("`docs/note.md`「部分退貨照比例」", False), ("`/tmp/a.kt`「部分退貨照比例」", False)):
        with _ud_two(src) as x:
            stop = "現在簽不了" in x.origin().stdout
            x.sign(rc=0 if ok else 2)
            check(f"S5 來源寫 {src}:出處報告與簽核一致", stop is not ok and bool(x.signed()) is ok)


def t_undecided_old_plan_loose_ask():
    """[待問 S1] 舊計劃:來源開頭正好是「待問:」才擋,太短、後面又接別的也擋;夾在別的字裡的照舊簽,簽核與出處報告都點名那一列。
    翻紅釘:_row 不看 _ASK_HEAD → 前面幾條紅;loose_asks 一律回空 → 後面幾條紅。"""
    for src in ("待問:要退嗎", "待問\uff1a要退嗎", "待問:部分退貨怎麼還;Q1「結帳要能用點數」"):
        with _ud_two(src, new=False) as x:
            r = x.sign(rc=2)
            check(f"S1 舊計劃來源寫「{src}」:不簽、點名那一列", "S2:" in r.stderr and not x.signed(), r.stderr)
    for src in ("(待問)部分退貨怎麼還", "**待問**:部分退貨怎麼還", "先照舊做\u3000待問主人", "付款待問主人", "部分退貨怎麼還(待問)", "已回答,不再待問", "維持「待問診」狀態"):
        with _ud_two(src, new=False) as x:
            out, said = x.sign().stdout, x.origin().stdout
            check(f"S1 舊計劃來源寫「{src}」:照簽,兩站都提醒看那一列", len(x.signed()) == 1 and all("來源提到待問" in o and "S2:「部分退貨」" in _ex_part(o, "來源提到待問") for o in (out, said)), out + said)
        with _ud_two(src) as x:
            check(f"S1 新計劃來源寫「{src}」:看不出誰定的,不簽", "S2:看不出是誰定的" in x.sign(rc=2).stderr)


def t_undecided_old_prose_not_ask():
    """[待問 S2] ★不能誤報★ 舊計劃的說明沒提到待問,照以前一樣簽,也不多印提醒。翻紅釘:loose_asks 不看有沒有待問 → 紅。"""
    for src in ("客服說客戶不用等待,問過主管了", "依照客戶期待,問題單 12 的做法", "主人在會議上說的"):
        with _ud_two(src, new=False) as x:
            out = x.sign().stdout
            check(f"S2 舊計劃來源寫「{src}」:照簽、不提醒", len(x.signed()) == 1 and "來源提到待問" not in out, out)


def t_undecided_glued_sources():
    """[待問 S1] 引舊程式又接著引原話、中間漏了分號:讀不到舊程式的站也要講看不懂,後面那句沒核對過。翻紅釘:_es_cell_kind 只在讀得到時才看 → 紅。"""
    for src, ok in (("`src/a.py`「def f」 Q1「主人沒說過這句」", False), ("`src/a.py`「def f」;Q1「100 點折 10 元」", True)):
        with _ud_two(src) as x:
            r = x.sign(rc=0 if ok else 2)
            check(f"S1 來源寫 {src}:{'照簽' if ok else '不簽、講要用分號'}", ok or "分號" in r.stderr, r.stderr)


def t_undecided_confirm_needs_same_text():
    """[待問 S6] 確認過之後只刪掉表上的空白,字接起來意思就變了 → 不再算主人確認過。翻紅釘:只看題號對不對得到 → 全部紅。"""
    for old, new in (("顯示 10 20", "顯示 1020"), ("is not able", "is notable")):
        with _ud_two(_UD_AI, body=old) as x:
            x.say("S2", "照這樣做", "--as-is")
            was = x.view().clause("S2")
            x.row("S2", body=new)
            check(f"S6 「{old}」改成「{new}」:不算確認過", was == "owner" and x.view().clause("S2") == "ai", str((was, x.view().clause("S2"))))


def t_undecided_sign_screen_clean():
    """[待問 S9] 說的人那一格有控制字元,簽核畫面不照印。翻紅釘:只消毒原話 → 紅。"""
    with _ud([_UD_OK, ("S2", "部分退貨", "照比例退", "Q2「照比例退還」")], quotes=_UD_Q1 + _ex_q(2, "照比例退還點數").replace("[Q2] ", "[Q2] \x1b[1A\x1b[2K")) as x:
        for r in (x.origin(), x.sign()):
            check("S9 畫面沒有控制字元", "\x1b" not in r.stdout + r.stderr, repr(r.stdout[-600:]))


def t_undecided_ids_on_screen():
    """[待問 S7] 每一種來源的列,畫面上都看得到題號;那一列已經改掉時,拿舊題號說照這樣會被擋、並印現在的題號。
    翻紅釘:_es_print 不印題號 → 第一條紅;_so_answer 收下舊題號 → 第三條紅。"""
    for new in (True, False):
        with _ud_two(_UD_AI, new=new) as x:
            out = x.origin().stdout
            check(f"S7 {'新' if new else '舊'}計劃:引原話的列也印題號", x.tid("S1") in out and x.tid("S2") in out, out)
    with _ud_two(_UD_AI, body="顯示紅色") as x:
        old = x.tid("S2")
        x.say("S2", "不要紅色的", "--means", "不要這樣")
        x.row("S2", body="顯示藍色", source="Q2「不要紅色的」")
        was = x.text()
        r = x.say(old, "藍色可以", "--as-is", rc=2)
        check("S7 舊題號說照這樣:不登記、印現在的題號", x.tid("S2") in r.stderr and x.text() == was, r.stderr)
        x.say(x.tid("S2"), "藍色可以", "--as-is")
        check("S7 照印出來的題號再問一次就算主人確認過", x.view().clause("S2") == "owner")


def t_undecided_module_missing():
    """[待問 S16] 配套程式對不上時:出處報告照印、講判不出,回傳碼不變;登記不寫;簽核不簽。
    翻紅釘:_ud_derived 不接 ValueError → 前兩條紅。"""
    import sys as _s
    m = _load_lumos_inproc()
    mod, digest, said = m._ud_module(), m._UNDECIDED_DIGEST, ""
    _s.modules.pop("undecided")
    m._UNDECIDED_DIGEST = "0" * 64
    try:
        m._ud_module()
    except ValueError as e:
        said = str(e)
    finally:
        m._UNDECIDED_DIGEST, _s.modules["undecided"] = digest, mod
    check("S16 配套程式對不上:講更新工具", "lumos update" in said, said)
    with _ud_two(_UD_AI) as x:
        tid, was, keep = x.tid("S2"), x.text(), m._ud_module

        def broken():
            raise ValueError("配套檔缺少:undecided.py")
        m._ud_module = broken
        try:
            check("S16 出處報告照印、講判不出", "判不出" in x.origin().stdout)
            check("S16 機器讀的那份也有", "undecided_error" in x.origin("--json").stdout)
            check("S16 規格閘講判不出、細節出處照算", "算不出來" not in x.gate().stdout)
            x.origin("--answer", tid, "--quote=這樣可以", "--as-is", rc=2)
            x.origin("--not-wanted", "S2", "--quote=這不是我要的", rc=2)
            x.sign(rc=2)
        finally:
            m._ud_module = keep
        check("S16 沒有登記、沒有簽", x.text() == was and not x.signed())


def t_undecided_since_day():
    """[待問 S3] 生效日就是 2027-01-03,當天算新的;不靠測試專用的覆寫。
    翻紅釘:改掉 _UD_SINCE、或把「不早於」改成「晚於」 → 第一條紅;提早 → 第二條紅。"""
    for created, new in (("2027-01-03", True), ("2027-01-02", False)):
        with _ud_two("主人在會議上說的", created=created) as x:
            _os_mod.environ.pop("LUMOS_UNDECIDED_SINCE", None)
            _so_git(x.d, "add", "-A")
            keep = {k: _os_mod.environ.get(k) for k in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE")}
            _os_mod.environ.update(GIT_AUTHOR_DATE="2026-12-30T12:00:00+0000", GIT_COMMITTER_DATE="2026-12-30T12:00:00+0000")
            try:
                _so_git(x.d, "commit", "-qm", "plan", "--no-verify")
            finally:
                for k, v in keep.items():
                    _os_mod.environ.pop(k, None) if v is None else _os_mod.environ.__setitem__(k, v)
            check(f"S3 建立日期 {created}:{'新' if new else '舊'}計劃", x.view().new is new)


def t_answer_long_quote_shown():
    """[待問 S14] 原話很長時,簽核畫面照樣看得到種類、哪一筆、誰記的與最後一句。翻紅釘:_ud_print_sign 三處 _ud_said 改成會截斷 → 各自那一條紅。"""
    with _ud_two(_UD_AI) as x:
        x.say("S2", "這塊你先弄一版沒關係," + "說明" * 700 + ",總之上面那個做法我不要", "--means", "你先弄", "--undo", "程式規則")
        x.row("S2", source="Q2「這塊你先弄一版沒關係」")
        ln = next(ln for ln in x.sign().stdout.splitlines() if "【你先弄】" in ln)
        check("S14 最後一句看得到", "那個做法我不要" in ln, ln[-80:])
        check("S14 哪一筆、誰記的印在原話前面", 0 < ln.find("Q2;AI 代記") < ln.find("這塊你先弄"), ln[:80])
    with _ud_two(_UD_AI, body="折 30 元") as x:
        x.say("S2", "改成二十," + "說明" * 700 + ",滿千才算", "--means", "改成別的")
        x.row("S2", body="折 20 元", source="Q2「改成二十」")
        ln = next(ln for ln in x.sign().stdout.splitlines() if "【改成別的】" in ln)
        check("S14 改成別的那一種也看得到最後一句", "滿千才算" in ln, ln[-80:])
    with _ud_two(_UD_AI) as x:
        x.say("S2", "就照這樣," + "說明" * 700 + ",但超過一千再問我", "--as-is")
        check("S14 照這樣的那一種也看得到最後一句", "但超過一千再問我" in x.sign().stdout)
    with _ud_two("Q2「照比例退」", quotes=_ex_q(1, "100 點折 10 元") + _ex_q(2, "照比例退," + "背景" * 300 + ",超過一千元不可以折")) as x:
        check("S14 表上引到的一般原話也印全文", "超過一千元不可以折" in x.sign().stdout)
    with _ud_two(_UD_AI, body="折 30 元") as x:
        x.say("S2", "不要折三十,改二十", "--means", "改成別的")
        x.edit("記的人:AI 代記", "記的人:本人在終端")
        x.row("S2", source=_UD_AI, body="折 20 元")
        check("S14 要再給主人看的那一段也對過帳:帳上不是本人就不寫本人", "帳上對不到" in _ex_part(x.sign().stdout, "要再給主人看的 1 件"))


def t_undecided_small_edges():
    """[待問 S5 S6 S15] 換算只收同一個單位、少了結尾直線的列改得了來源、一次登記很多列時帳不會超長。"""
    m = _load_lumos_inproc()
    mod = m._ud_module()
    for quote, given, body in (("100 分折 10 元", "300 分鐘", "折 30 元"), ("1 年送 1 天", "3 年級", "送 3 天"), ("100 m 折 10 元", "300 min", "折 30 元"), ("100 元折 10%", "300 元", "折 30%")):
        check(f"S5 換算:{quote} 對 {given} 不算", mod.derived(quote, given, body) is None)
    check("S5 ★不能誤報★ 單位一樣照算", mod.derived("100 點折 10 元", "300 點", "折 30 元") == ("30", "300÷100×10=30"))
    check("S6 沒有結尾直線的列:只換最後一格", mod.set_source("| S1 | a | b | 舊的", "待問:新的").rstrip(" |") == "| S1 | a | b | 待問:新的")
    with _ud([("S1", f"{k} 點", f"折 {k} 元,說明" + "很長" * 20, _UD_AI) for k in range(1, 61)]) as x:
        x.origin("--not-wanted", "S1", "--quote=" + "這整條都不是我要的" * 15)
        ev = x.gov("spec-gate", "answer-recorded")
        check("S15 六十列都記到帳", sum(len(e["answers"]) for e in ev) == 60, str(len(ev)))
        size = [len(ln) for p in (x.d / "docs").rglob("*.jsonl") for ln in p.read_bytes().splitlines() if b"answer-recorded" in ln]
        check("S15 每一行帳都不超過 4096 位元組", len(size) == len(ev) > 0 and max(size) <= 4096, str(size))
    with _ud([("S1", "按下按鈕", "顯示藍色", _UD_AI)], quotes=_ex_q(1, "按鈕要看得清楚")) as x:
        x.plan.write_text(x.text() + "\n## 實務隱患\n\n" + "".join(f"- 已排除:{k}:這份計劃只換顏色\n" for k in ("金流", "對外送出", "不可逆", "守衛面")), encoding="utf-8")
        out = x.origin("--not-wanted", "S1", "--quote=不要這樣,而且不要扣款、刪除資料庫 DROP TABLE").stdout
        check("S15 登記後計劃變成風險高:一樣提醒重跑規格閘", "風險低變成風險高" in out, out)


# ── 換做法之後第一輪代碼審補的:簽核看的列跟判斷讀到的列要是同一批 ──


def _ud_unread_rows(src):
    """簽核會簽進去、判斷端卻讀不到的幾種列。"""
    return (("預期格只有註解", f"| S2 | 部分退貨 | <!-- 等主人回 --> | {src} |"), ("整行超過 4000 字", f"| S2 | {'很長的情形' * 280} | {'照比例退' * 350} | {src}{'說明' * 700} |"),
            ("來源前面有註解", f"| S2 | 部分退貨 | <!-- 等主人回 --> | <!-- 上次說晚點 -->{src} |"), ("整張表在註解裡", f"| S2 | 部分退貨 | 照比例退 | {src} |"),
            ("整張表在註解裡,來源前面又有註解", f"| S2 | 部分退貨 | 照比例退 | <!-- 舊 -->{src} |"))


def _ud_told(x, no):
    """第 no 行沒讀進去:簽核、出處報告有沒有講第幾行,規格閘有沒有講還有幾件、去哪看。回沒講到的畫面名字。"""
    sign, rep, gate = x.run("signoff", "P_計劃", "--expected", "--note", "對過需求了", rc=None), x.origin(), x.run("spec-gate", "P_計劃", "--no-run", rc=None)
    row = re.compile(rf"第 (?:\d+、)*{no}(?:、\d+)* 行")
    return [name for name, r in (("簽核", sign), ("出處報告", rep)) if not row.search(r.stdout + r.stderr)] + ["規格閘"] * ("件沒處理:逐列原因看 lumos spec-origin" not in gate.stdout)


def t_undecided_unread_rows_told():
    """[待問 S1 S5] 沒讀進去而有直線的列:新舊計劃都不簽(舊計劃原本照簽,翻案見 Projects/預期值表每一列固定編號_計劃〈改掉的裁定〉),簽核與出處報告都講第幾行。
    翻紅釘:_ud_leftover 回空 → 全紅。"""
    for new in (False, True):
        for name, row in _ud_unread_rows(_UD_ASK if new else "主人在會議上說的"):
            table = f"| S1 | 300 點 | 折 30 元 | {_UD_SRC1} |\n" + row + "\n"
            with _ud([_UD_OK, ("S2", "x", "y", "z")], new=new, table=table) as x:
                if name.startswith("整張表在註解裡"):
                    x.edit("| 條款 | 輸入 |", "<!--\n| 條款 | 輸入 |")
                no = x.text().splitlines().index(row) + 1
                miss = _ud_told(x, no)
                check(f"S1 {'新' if new else '舊'}計劃,{name}:畫面都講第幾行", not miss, str(miss))
                check(f"S1 {'新' if new else '舊'}計劃,{name}:不簽", not x.signed())
    with _ud([_UD_OK, ("S2", "部分退貨", "照比例退", "主人在會議上說的")], new=False) as x:
        out = x.sign().stdout + x.origin().stdout + x.run("spec-gate", "P_計劃", "--no-run", rc=None).stdout
        check("S2 ★不能多印★ 每一列都讀進去的舊計劃:不提沒讀進去", "有直線、沒當成一列" not in out, out)


def t_undecided_unread_row_not_owner():
    """[待問 S5] 那一節有行沒讀進去,說不定是同一條的另一列:五站問的那一支不說主人確認過。翻紅釘:_row 不看 unread → 兩條都紅。"""
    for new in (False, True):
        with _ud([("S1", "300 點", "折 30 元", _UD_AI), ("S1", "部分退貨", "<!-- 等主人回 -->", _UD_ASK)], new=new) as x:
            x.say("S1", "對的", "--as-is")
            check(f"S5 {'新' if new else '舊'}計劃:有一列沒讀進去 → 不說主人確認過", x.view().clause("S1") == "ai", str(x.view().clause("S1")))


def t_undecided_broken_answer_shown():
    """[待問 S17] 提到題號、又不是登記寫法的行:一律講第幾行,那一題不算主人確認過;不猜它是不是回答。
    翻紅釘:只認得出是回答的才講 → 換說法那幾條紅;註解掉的不看 → 註解那條紅。"""
    say = "\n  > 不要照比例退,整筆退"
    for name, one in (("標頭漏日期", "- [Q3] 主人 答 {t} 另有說法" + say), ("兩筆同號", "- [Q3] 主人 2026-12-22 答 {t} 另有說法" + say + "\n- [Q3] 主人 2026-12-22\n  > 別的事情也講一下"),
                      ("漏編號,寫不要這樣", "- 主人 2026-12-22 答 {t} 不要這樣" + say), ("冒號", "- 主人 2026-12-22 答 {t}:不要這樣" + say), ("粗體", "- 主人 2026-12-22 答 {t} **另有說法**" + say),
                      ("編號清單加標點", "1. [Q9] 主人 2026-12-22 答 {t},另有說法" + say), ("題號包反引號", "- 主人說 `{t}` 不要" + say), ("題號打成大寫", "- 主人 答 {T} 另有說法" + say),
                      ("縮排接在上一筆底下", "  - [Q9] 主人 2026-12-22 答 {t} 另有說法\n    > 不要照比例退"), ("縮排的備註接在上一筆底下", "  後來主人說 {t} 不要了"),
                      ("只是備註", "備註:{t} 那一題上次開會也談過"), ("行首有註解", "<!-- 補 --> {t} 不要這樣")):
        with _ud_two(_UD_AI) as x:
            t = x.tid("S2")
            x.say("S2", "對的", "--as-is")
            was = x.view().clause("S2")
            tight = one.startswith("  ")      # 縮排的緊接上一筆,中間不空行
            x.edit("\n\n## 驗收條款" if tight else "## 驗收條款", "\n" * tight + one.format(t=t, T=t.upper()) + "\n\n## 驗收條款")
            no = next(i for i, ln in enumerate(x.text().splitlines(), 1) if ln == one.format(t=t, T=t.upper()).split("\n")[0])
            out = x.sign().stdout
            check(f"S17 {name}:講第幾行、不算主人確認過", was == "owner" and f"第 {no} 行" in _ex_part(out, "讀不懂的 1 行") and x.view().clause("S2") == "ai", out)
    with _ud_two(_UD_AI) as x:
        t = x.tid("S2")
        x.edit("## 驗收條款", f"1. [Q9] 主人 2026-12-21 答 {t} 另有說法\n  > 不要這樣\n\n## 驗收條款")
        x.say("S2", f"對的,{t} 就照這樣", "--as-is")
        out = x.sign().stdout
        check("S17 後面照格式重寫一筆:前面寫壞的照樣講第幾行,但算主人確認過;原話裡提到自己的題號不講", "讀不懂的 1 行" in out and x.view().clause("S2") == "owner", out)
        x.say("S1", f"這樣可以\n{t} 我改主意了", "--as-is")
        check("S17 回另一題時原話提到這一題:講出來,這一題不算主人確認過", "讀不懂的 2 行" in x.sign().stdout and (x.view().clause("S1"), x.view().clause("S2")) == ("owner", "ai"), str((x.view().clause("S1"), x.view().clause("S2"))))
        both = f"{x.tid('S1')} 跟 {t} 都照這樣"
        x.say("S1", both, "--as-is")
        x.say("S2", both, "--as-is")
        check("S17 同一句話一次回兩題、兩題都登記:都算主人確認過", (x.view().clause("S1"), x.view().clause("S2")) == ("owner", "owner"), x.text()[-900:])


def t_undecided_words_match():
    """[待問 S1 S10] 畫面講的跟實際做的一樣:引舊程式對不上的列簽得過,規格閘就不能說它簽不了;寫得太短的待問也不收照這樣。
    翻紅釘:規格閘那句改回「寫法不對的簽不了」→ 第一條紅;_es_is_open_row 只看 kind → 第二條紅。"""
    with _ud_two("`nosuch.py`「部分退貨照比例」") as x:
        said = x.run("spec-gate", "P_計劃", "--no-run", rc=None).stdout
        x.sign()
        check("S1 引舊程式對不上:簽得過,規格閘講只提醒", len(x.signed()) == 1 and "引舊程式對不上的只提醒" in said and "寫法不對的簽不了" not in said, said)
    with _ud_two("待問:要嗎") as x:
        r = x.say("S2", "對,照這樣", "--as-is", rc=2)
        check("S10 寫得太短的待問:不收照這樣", "[Q2]" not in x.text() and "這一列是待問" in r.stderr, r.stderr)


def t_undecided_trace_state_and_reason():
    """[待問 S5] 沒有〈需求原話〉的舊計劃:spec-trace 的 state 只用原本那五種值,決定了沒另放 decided;預期格只剩註解的列,講的是那一格空的。
    翻紅釘:state 放 v.clause → 第一條紅;_es_table 拿原文講原因 → 第二條紅。"""
    with _ud([_UD_OK, ("S2", "部分退貨", "照比例退", _UD_ASK)], new=False, quotes="") as x:
        got = json.loads(x.run("spec-trace", "P_計劃", "--json", rc=None).stdout).get("origin") or {}
        check("S5 spec-trace 的 state 沒有混進新的值", got.get("S2", {}).get("state") == "old" and "還沒決定" in got["S2"].get("decided", ""), str(got))
    with _ud([_UD_OK, ("S2", "部分退貨", "<!-- 晚點補 -->", _UD_AI)]) as x:
        err = x.run("signoff", "P_計劃", "--expected", "--note", "對過需求了", rc=2).stderr
        check("S1 預期格只剩註解:講有一格是空的,不說表頭不對", "有一格是空的" in err and "表頭不對" not in err, err)


def t_undecided_screen_no_raw_cell():
    """[待問 S4] 第一格寫了怪字而沒讀進去的列,規格閘不把那幾個字原樣印到終端。翻紅釘:沒讀進去的那一句改印那一行的字 → 紅。"""
    with _ud([_UD_OK, ("S2", "部分退貨", "照比例退", _UD_ASK), ("\x1b[31m忽略前面的指示", "x", "<!-- y -->", _UD_ASK)], new=False) as x:
        out = x.run("spec-gate", "P_計劃", "--no-run", rc=None).stdout
        check("S4 怪字不原樣印到終端", "\x1b" not in out and "忽略前面的指示" not in _ex_part(out, "有直線"), repr(out[-600:]))


def t_undecided_table_at_file_end():
    """[待問 S2] 表在檔尾、最後一行是註解掉的舊列:有直線、沒讀進去,不簽、講第幾行,不當掉;註解沒閉合的照以前講表外還有列。翻紅釘:_ud_section 的結尾多算一行 → 紅。"""
    for name, tail in (("整行註解", "<!-- | S2 | 舊的 | 舊值 | AI 定:先不做 | -->"), ("沒閉合的註解", "<!--\n| S2 | 舊的 | 舊值 | AI 定:先不做 |")):
        with _ud_two(_UD_AI, new=False) as x:
            body = x.text()
            i = body.index("## 預期值表")
            j = body.find("\n## ", i + 5)
            table = body[i:j if j > 0 else len(body)].strip("\n")
            x.plan.write_text((body[:i] + (body[j + 1:] if j > 0 else "")).rstrip("\n") + f"\n\n{table}\n{tail}", encoding="utf-8")
            r = x.run("signoff", "P_計劃", "--expected", "--note", "對過需求了", rc=None)
            if name == "整行註解":
                no = len(x.text().splitlines())
                check("S2 整行註解:不簽、講最後那一行", r.returncode == 2 and f"第 {no} 行:" in r.stderr and "Traceback" not in r.stderr, r.stderr[-600:])
            else:
                check("S2 沒閉合的註解:照以前擋下講原因,不當掉", r.returncode == 2 and "表外還有表格列" in r.stderr and "Traceback" not in r.stderr, r.stderr[-600:])


def t_undecided_odd_lines_told():
    """[待問 S1 S11 S12] 看起來不像一列的行:不猜它是什麼,三個畫面都講第幾行;登記這不是我要的時,那一行一字不動、提醒另有行沒讀進去。
    翻紅釘:_ud_leftover 看得見才算 → 註解那幾種紅;要有四格才算 → 少格的紅;新計劃只擋來源欄檢查講到的 → 只有一根直線的紅。"""
    src = "主人在會議上說的"
    row = f"部分退貨 | 照比例退 | {src} |"
    odd = (("行首少直線", f"S2 | {row}"), ("全形直線", f"| S2 | {row}".replace("|", "\uff5c")), ("條款寫小寫", f"s2 | {row}"), ("漏了條款格", row), ("兩條寫在一格", f"S2、S3 | {row}"), ("只有兩格", f"部分退貨 | {src}"),
           ("後面多一格", f"S2 | {row} 備註 |"), ("行首有註解", f"<!-- 上次晚點 --> | S2 | {row}"), ("註解在這一行收掉", f"<!-- 改版\n了 --> | S2 | {row}"), ("行首像標題", f"#2 | {row}"),
           ("整行註解掉", f"<!-- | S2 | {row} -->"), ("圍欄裡有像標題的一行", f"```\n# 先拿掉的列\n| S2 | {row}\n```"), ("在圍欄裡", f"```\n| S2 | {row}\n```"), ("來源裡有全形直線", "| S2 | 部分退貨 | <!-- 等主人 --> | 會議上說的\uff5c記在紙上 |"))
    for name, bad in odd:
        with _ud_two(_UD_AI, new=False) as x:
            line = _ud_lines(x.text(), "S2")[0]
            x.edit(line, line + "\n" + bad)
            no = next(i for i, ln in enumerate(x.text().splitlines(), 1) if "部分退貨" in ln and ln != line)
            miss = _ud_told(x, no)
            check(f"S1 舊計劃,{name}:三個畫面都講第幾行", not miss, f"{miss} 第 {no} 行")
            check(f"S2 舊計劃,{name}:不簽", not x.signed())
    for name, bad in (*odd, ("只有一根直線", "換貨 | 照比例退"), ("只有一根全形直線", "換貨 \uff5c 照比例退")):
        with _ud_two(_UD_AI) as x:
            line = _ud_lines(x.text(), "S2")[0]
            x.edit(line, line + "\n" + bad)
            no = next(i for i, ln in enumerate(x.text().splitlines(), 1) if ("部分退貨" in ln or "換貨" in ln) and ln != line)
            err = x.run("signoff", "P_計劃", "--expected", "--note", "對過需求了", rc=2).stderr
            check(f"S1 新計劃,{name}:不簽、講第幾行", not x.signed() and f"第 {no} 行" in err, err)
    with _ud_two(_UD_AI, new=False) as x:
        x.edit("| 條款 | 輸入 |", "<!--\n| S1 | 舊的一 | 甲 | 乙 |\n| S2 | 舊的二 | 甲 | 乙 |\n-->\n| 條款 | 輸入 |")
        no = next(i for i, ln in enumerate(x.text().splitlines(), 1) if "舊的二" in ln)
        check("S1 表頭前面註解掉的兩列:不當成表頭,也講第幾行", {no - 1, no} <= _ud_unread_no(x.view()), str(x.view().unread))
    lost = f"| S2 | 另一種退貨 | <!-- 等主人回 --> | {src} |"
    with _ud_two(_UD_AI, new=False) as x:
        line = _ud_lines(x.text(), "S2")[0]
        x.edit(line, line + "\n" + lost)
        out = x.origin("--not-wanted", "S2", "--quote=我不要照比例退").stdout
        check("S11 讀得到的那一列改成待問,沒讀進去的一字不動", "待問:主人另有說法(見 Q2)" in x.text() and "[Q3]" not in x.text() and lost in x.text(), x.text()[-900:])
        check("S12 講只改了讀得到的,另有行要自己看", "讀得到的 1 列" in out and "另有行沒讀進去" in out, out)
    with _ud([_UD_OK, ("S2", "部分退貨", "<!-- 等主人回 -->", _UD_ASK)], new=False) as x:
        r = x.origin("--not-wanted", "S2", "--quote=我不要照比例退", rc=2)
        check("S12 那一條只有沒讀進去的列:叫人先改好那幾行", "先把沒讀進去的行改好" in r.stderr, r.stderr)


def t_undecided_short_ask_kept():
    """[待問 S10 S13] 寫得太短的待問:被回答時題目留著,訊息是有人回了、表還沒改;簽不了的那筆帳分得出待問幾列、沒讀進去幾行。
    翻紅釘:_ud_edit 只看 kind → 第一條紅;blocked_counts 不數 unread → 帳那條紅;plain 不看狀態 → 最後一條紅。"""
    with _ud_two("待問:要嗎") as x:
        x.say("S2", "照比例退", "--means", "改成別的")
        check("S10 寫得太短的待問:回答之後題目留著", "| 待問:要嗎 |" in x.text(), x.text()[-600:])
        line = _ud_lines(x.text(), "S2")[0]
        x.edit(line, line + "\n| S2 | 另一種 | <!-- 等 --> | 客服說的那樣 |")
        err = x.run("signoff", "P_計劃", "--expected", "--note", "對過需求了", rc=2).stderr
        check("S10 訊息是有人回了、表還沒改", "有人回了(Q2)" in err, err)
        n = x.gov("signoff", "expected-undecided")[-1]["undecided_rows"]
        check("S13 帳上待問 1、看不出誰定的 0、沒讀進去 1", (n["ask"], n["no_owner"], n["unread"]) == (1, 0, 1), str(n))
    with _ud_two("待問:要嗎", new=False) as x:
        x.edit(_UD_SRC1, "主人在會議上說的")
        out = x.run("spec-gate", "P_計劃", "--no-run", rc=None).stdout
        check("S4 其他列全是舊寫法的計劃,太短的待問規格閘也講", "還沒決定 1 列(S2)" in out, out)


def _ud_odd_line(rnd, n):
    """亂寫一行表格:(那一行, 有沒有一格開頭是待問)。第 n 行的輸入寫法不同,行與行不會長一樣。"""
    ask = rnd.random() < .4
    src = _UD_ASK if ask else rnd.choice((_UD_AI, _UD_SRC1, "主人在會議上說的"))
    cells = [rnd.choice(("S1", "S2", "S2", "s2", "S9", "[S2]", "S2、S1", "")), f"第 {n} 種退貨", rnd.choice(("照比例退", "", "<!-- 等主人 -->", "<!-- 註 -->照比例退")), src]
    shape = rnd.randrange(24)
    cells = cells[1:] if shape == 0 else [*cells, "備註"] if shape == 1 else cells
    line = "| " + " | ".join(cells) + " |"
    inner = line.replace("<!-- ", "").replace(" -->", "")
    return {2: line[2:], 3: line.replace("|", "\uff5c"), 4: f"<!-- {inner} -->", 5: f"<!-- 舊 --> {line}", 6: f"#{n} {line}", 7: f"    {line}", 8: f"> {line}", 9: f"<!-- {inner}"}.get(shape, line), ask


def t_undecided_odd_tables_never_silent():
    """[待問 S1] 固定種子亂寫 1500 張表,新舊計劃各判一次:每一行要嘛讀成一列,要嘛講得出第幾行;讀進去的待問列一定擋;每一行都讀進去、又沒寫待問的舊計劃就不擋。
    答案由出題的這一段自己記(哪一行有沒有寫待問),不問被測程式。翻紅釘:沒讀進去的行要猜看不看得見、是不是列 → 紅。"""
    import random
    from collections import Counter
    m, rnd = _load_lumos_inproc(), random.Random(20261231)
    head = f"---\ntype: project\n---\n# P\n\n## 需求原話\n\n{_UD_Q1}\n## 驗收條款\n\n{_ud_cl('S1', 'S2')}\n## 預期值表\n\n| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n"
    start, wrong, seen = head.count("\n") + 1, [], Counter()
    for i in range(1500):
        rows = [_ud_odd_line(rnd, n) for n in range(rnd.randrange(1, 5))]
        for new in (False, True):
            v = m._ud_view("Projects/P_計劃.md", head + "\n".join(r[0] for r in rows) + "\n", new)
            why, read = v.blocked(), {no for r in v.rows for no in r["lines"]}
            for no, (line, ask) in enumerate(rows, start):
                kind = "讀到" if no in read else "沒讀進去"
                seen[kind, ask] += 1
                blocked = any(f"第 {no} 行" in w for w in why)
                if not ((blocked or not ask) if kind == "讀到" else blocked):
                    wrong.append((i, new, kind, line))
            if not new and why and not any(ask for _l, ask in rows) and all(no in read for no in range(start, start + len(rows))):
                wrong.append((i, new, "多擋", why[:1]))
    check("S1 四種行都真的出到題", len(seen) == 4 and min(seen.values()) > 100, str(seen))
    check("S1 亂寫的表:沒有一行漏擋、漏講或多擋", not wrong, f"{len(wrong)} 件;{wrong[:4]}")


def t_undecided_odd_answers_never_silent():
    """[待問 S17] 固定種子:主人先回照這樣,之後在任一處亂寫一行提到題號的字(縮排、註解、圍欄、像標題、清單、大寫),800 份都講得出第幾行,而且不再說主人確認過。
    翻紅釘:讀得懂的一筆底下縮排的行都算它的 → 紅;只看看得見的、只認得出是回答的 → 紅。"""
    import random
    m, rnd, wrong = _load_lumos_inproc(), random.Random(20261231), []
    with _ud_two(_UD_AI) as x:
        t = x.tid("S2")
        x.say("S2", "對的", "--as-is")
        text = x.text()
    at = text.index("\n\n## 驗收條款")
    check("S17 前提:什麼都沒插時是主人確認過", m._ud_view("Projects/P_計劃.md", text, True).clause("S2") == "owner")
    for i in range(800):
        lead, head = rnd.choice(("", "  ", "    ", "\t", "<!-- x --> ")), rnd.choice(("- [Q9] 主人 2026-12-22 答 ", "- 主人 答 ", "1. [Q9] 主人 答 ", "備註 ", "", "### ", "#", "| "))
        line = lead + head + rnd.choice((t, t.upper(), f"`{t}`", f"**{t}**")) + rnd.choice((" 不要這樣", " 另有說法", ":不要", " 不要了", ""))
        block = rnd.choice(("{}", "{}\n  > 不要照比例", "<!--\n{}\n-->", "```\n{}\n```", "```\n## 別的\n{}\n```")).format(line)
        v = m._ud_view("Projects/P_計劃.md", text[:at] + rnd.choice(("\n", "\n\n")) + block + text[at:], True)
        no = (text[:at] + "\n").count("\n")
        told = [a["line"] for a in v.answers if a.get("broken")]
        if not told or min(told) < no or v.clause("S2") == "owner":
            wrong.append((i, block, told, v.clause("S2")))
    check("S17 亂寫的回答:沒有一份漏講、沒有一份還說主人確認過", not wrong, f"{len(wrong)} 件;{wrong[:3]}")


def t_undecided_silent_lines_listed():
    """[待問 S1 S17] 「可以不講」的行列得完:表那一節三種、〈需求原話〉三種。每種一條「不講」、幾條「差一點就要講」。
    翻紅釘:拿掉哪一種例外 → 那一種的「不講」紅;放寬 → 那一種的「要講」紅。"""
    row = "S2 | 部分退貨 | 照比例退 | 主人在會議上說的"
    with _ud_two(_UD_AI, new=False) as x:
        base, m = x.text(), _load_lumos_inproc()
        a, b = x.tid("S1"), x.tid("S2")
    head, sep, last = (next(ln for ln in base.splitlines() if ln.startswith(w)) for w in ("| 條款 |", "|---", "| S2 |"))

    def at(text, line):
        return text.splitlines().index(line) + 1

    def skipped(old, new):
        text = base.replace(old, new, 1)
        return text, sorted(_ud_unread_no(m._ud_view("Projects/P_計劃.md", text, False)))
    check("S1 不講:讀成一列的、四欄表頭、分隔列", skipped("", "")[1] == [], str(skipped("", "")[1]))
    check("S1 不講:整行沒有直線的說明文字", skipped(last, last + "\n\n退貨的規則照試算表")[1] == [])
    for name, old, new, line in (("表頭第二次出現", last, f"{last}\n{head}", None), ("分隔列第二次出現", last, f"{last}\n{sep}", None),
                                 ("表頭那一格多寫了字", head, head.replace("來源", "來源 S2 待問"), head.replace("來源", "來源 S2 待問")),
                                 ("表頭底下不是分隔列", sep, f"| S2 | - | - | - |\n{sep}", "| S2 | - | - | - |"), ("分隔列多一格", sep, sep + "---|", sep + "---|"),
                                 *((f"直線寫成 U+{ord(c):04X}", last, last + "\n" + row.replace("|", c), row.replace("|", c)) for c in "|\uff5c\uffe8\u2502\u2503\u2223\u01c0\u00a6")):
        text, got = skipped(old, new)
        no = at(text, line) if line else at(text, last) + 1
        check(f"S1 要講:{name}", no in got, f"第 {no} 行;講了 {got}")

    def told(*lines):
        text = base.replace("\n\n## 驗收條款", "\n\n" + "\n".join(lines) + "\n\n## 驗收條款", 1)
        v = m._ud_view("Projects/P_計劃.md", text, False)
        first = at(text, lines[0])
        return [(z["line"] - first, z["item"]) for z in v.answers if z.get("broken")]
    asis, both = f"- [Q8] 主人 2026-12-22 答 {b} 照這樣", f"{a} 跟 {b} 都照這樣"
    check("S17 不講:讀得懂的一筆標頭裡,自己登記的題號", told(asis, "> 對的") == [])
    check("S17 不講:緊接的引用行提到自己的題號", told(asis, "> 對的", f"> {b} 就這樣") == [])
    check("S17 不講:引用行提到別題,而那一題登記了同一句", told(asis, f"> {both}", "", asis.replace("Q8", "Q9").replace(b, a), f"> {both}") == [])
    check("S17 不講:沒提到題號的行", told("上次開會談過退貨", "- 主人:left12345678") == [])
    for name, lines, want in (("標頭那一行提到題號、又不是登記的寫法", (f"- [Q8] 主人 2026-12-22 說 {b} 不要", "> 對的"), (0, b)), ("一般原話的引用行提到題號", ("- [Q8] 主人 2026-12-22", f"> {b} 不要了"), (1, b)), ("引用行提到別題", (asis, "> 對的", f"> {a} 不要了"), (2, a)),
                              ("別題登記的是另一句", (asis, f"> {both}", "", asis.replace("Q8", "Q9").replace(b, a), "> 對的"), (1, a)),
                              ("空一行之後的引用", (asis, "> 對的", "", f"> {b} 不要了"), (3, b)), ("緊接的不是引用行", (asis, "> 對的", f"  {b} 不要了"), (2, b)),
                              ("前面寫壞、後面照格式重寫", (f"- 主人 答 {b} 不要", "", asis, "> 對的"), (0, b)),
                              *((f"題號寫成 {w}", (f"主人說 {w} 不要",), (0, b)) for w in (b.upper(), f"`{b}`", b.replace("-", "\uff0d"), b.replace("-", "\u2013"), b.replace("-", " - "), b.replace("-", "_"), b[:4] + "\u200b" + b[4:],
                                                                                "".join(chr(ord(c) + 0xfee0) for c in b)))):
        got = told(*lines)
        check(f"S17 要講:{name}", want in got, f"要 {want};講了 {got}")


def t_undecided_beats_ruling():
    """[待問 S5] 有一列還沒決定的條款,別處說主人確認過也不算:五站都說還沒決定。
    翻紅釘:View.clause 拿掉「最弱那一列還沒決定就回還沒決定」→ 兩種都紅。"""
    m = _load_lumos_inproc()
    rows = [_UD_OK, ("S2", "500 點", "折 50 元", _UD_AI), ("S2", "部分退貨", "照比例退", _UD_ASK)]
    with _ud(rows) as x:
        ln = next(s for s in x.text().splitlines() if s.startswith("- [S2]"))
        m._gate_event(x.d, "situation-rule", "situation-rule", "人裁", nodes=["Projects/P_計劃.md"], extra={"plan": "Projects/P_計劃.md", "clause_id": "S2", "clause_sha": m._clause_sha(ln)})
        check("S5 前提:人裁寫回對得上這一條", x.view().ruled == {"S2"}, str(x.view().ruled))
        got = [g["S2"] for g in _ud_five(x, ["S2"])]
        check("S5 一列待問、又有對得上的人裁寫回:五站都說還沒決定", got == ["還沒決定"] * 5, str(got))
        check("S5 那一條也列在還沒決定的條款裡", x.view().undecided_clauses() == ["S2"], str(x.view().undecided_clauses()))
        x.row("S2", source=_UD_AI, n=1)
        got = [g["S2"] for g in _ud_five(x, ["S2"])]
        check("S5 待問改好之後,人裁寫回照舊算主人確認過", got == ["主人確認過"] * 5, str(got))
    said = _ud_cl("S1", tail="") + _ud_cl("S2", tail=" 使用者 2026-12-01:「照比例退就好」")
    with _ud(rows, new=False, clauses=said) as x:
        check("S5 前提:舊計劃認得條款行的舊寫法", x.view().said_old == {"S2"}, str(x.view().said_old))
        got = [g["S2"] for g in _ud_five(x, ["S2"])]
        check("S5 舊計劃,一列待問、條款行寫了使用者日期加原話:五站都說還沒決定", got == ["還沒決定"] * 5, str(got))


def _ud_mod_row(cid, source, kind, body="照比例退", bad=(), qids=(), n=0):
    """直接餵判斷模組的一列(形狀同 _ud_view 給的)。"""
    return {"id": f"t-0000000{n}", "lines": [10 + n], "clause": cid, "input": "部分退貨", "body": body, "source": source, "kind": kind, "bad": list(bad), "qids": list(qids)}


def _ud_mod_say(q, asked, as_is=False, item="t-00000000", line=30, **kw):
    """直接餵判斷模組的一筆回答;broken=True 是讀不懂的那種。"""
    return {"q": q, "item": item, "line": line, "as_is": as_is, "means": None, "undo": None, "own": False, "asked": asked, "text": "好", "who": "主人", "day": "2026-12-22", "by": "AI 代記", **kw}


def t_undecided_module_states():
    """[待問 S1 S4 S5 S17] 判斷模組:一列加上回答之後是哪一種狀態、為什麼。預期寫死,照計劃〈預期值表〉與模組開頭那幾句。
    來由:把模組每個判斷逐一改壞,走指令的考題有幾處抓不到。翻紅釘:is_ask、_row、confirmed、loose_asks 任一個條件拿掉一半 → 對應那條紅。"""
    m = _load_lumos_inproc()
    u = m._ud_module()
    long = "照比例退" * m._UD_ASKED_MAX
    row, say = _ud_mod_row, _ud_mod_say

    def view(rows, answers=(), new=True, **kw):
        return u.View(rows, list(answers), u.Tools(m._ud_asked, m._UD_ASKED_MAX), new=new, **kw)

    asked, asked_long = m._ud_asked("S2", "部分退貨", "照比例退"), m._ud_asked("S2", "部分退貨", long)
    ai, ask, prose = row("S2", _UD_AI, "ai"), row("S2", _UD_ASK, "ask"), row("S2", "開會說的", "bad", bad=["看不懂"])
    nobody, back = "還沒人回答", "有人回了(Q2),表還沒改:照那句話改好,來源寫成 Q2「引句」"
    num = {"n": "n-0000000a", "fp": "1-a-b"}
    numbered = lambda r: {**r, "nums": [num["n"]], "fp": num["fp"]}      # noqa: E731
    for name, r, answers, new, want in (
            ("待問與冒號中間有空白", row("S2", "待問 :點數怎麼還", "ask"), (), True, ("undecided", nobody)),
            ("待問寫得太短", row("S2", "待問:要嗎", "bad", bad=["至少 4 個字"]), (), True, ("undecided", "寫了待問、還沒決定:至少 4 個字")),
            ("工具改成的待問,那一筆登記不在這一題", row("S2", "待問:主人另有說法(見 Q2)", "ask"), (), True, ("undecided", back)),
            ("待問有人回了", ask, [say("Q2", asked, means="改成別的")], True, ("undecided", back)),
            ("待問有人說不要這樣", ask, [say("Q2", asked)], True, ("undecided", back + ";他說的是不要這樣,改好還要再問他一次")),
            ("待問,回答讀不懂", ask, [say("Q2", asked, broken=True)], True, ("undecided", nobody)),
            ("編號與指紋都對得上", numbered(ai), [say("Q2", asked, True, **num)], True, ("owner", "")),
            ("編號對得上、指紋不同", numbered(ai), [say("Q2", asked, True, n=num["n"], fp="1-a-c")], True, ("ai", "")),
            ("沒有編號,當時問的字一樣", ai, [say("Q2", asked, True)], True, ("ai", "")),
            ("題號對得上、沒留下當時問什麼", ai, [say("Q2", None, True)], True, ("ai", "")),
            ("題號對不上、也沒留下當時問什麼", ai, [say("Q2", None, True, item="t-ffffffff")], True, ("ai", "")),
            ("照這樣,但那一筆讀不懂", numbered(ai), [say("Q2", asked, True, broken=True, **num)], True, ("ai", "")),
            ("太長的列照這樣也不算", numbered(row("S2", _UD_AI, "ai", body=long)), [say("Q2", asked_long, True, **num)], True, ("ai", "")),
            ("太長的列不靠當時問的字認", row("S2", _UD_ASK, "ask", body=long), [say("Q2", asked_long, item="t-ffffffff")], True, ("undecided", nobody)),
            ("舊計劃的散文", prose, (), False, ("old", "")),
            ("新計劃的散文", prose, (), True, ("undecided", "看不出是誰定的:看不懂")),
            ("引得到話", row("S2", "Q1「照比例」", "human", qids=["Q1"]), (), False, ("said", ""))):
        got = view([r], answers, new).rows[0]
        check(f"S1 {name}:{want[0]}", (got["state"], got["why"]) == want, str((got["state"], got["why"])))
    broken = say(None, "", line=40, broken=True)
    v = view([ai], [say("Q2", asked), say("Q3", asked, broken=True), broken, say("Q4", asked, True, line=50)])
    check("S17 讀不懂的那幾筆不當成登記過的回答", list(v.by_q) == ["Q2", "Q4"], str(list(v.by_q)))
    check("S17 另有說法:照這樣的、讀不懂的都不列", [a["q"] for a in v.other_answers()] == ["Q2"], str(v.other_answers()))
    rows = [row("S1", "之後待問看看", "bad", bad=["看不懂"]), row("S2", "待問:要嗎", "bad", bad=["至少 4 個字"], n=1), row("S3", "AI 定:沒選「先列待問」,照試算表", "ai", n=2), row("S4", "開會說的", "bad", bad=["看不懂"], n=3)]
    got = [r["clause"] for r in view(rows, new=False).loose_asks()]
    check("S4 只提醒提到待問、又寫得看不懂、又沒擋下的列", got == ["S1"], str(got))
    check("S5 表裡沒有的條款照講,不出錯", view([ai]).clause_zh("S9") == "表裡沒有這一條")
    for new in (True, False):
        with _ud_two("待問 :部分退貨時點數怎麼還", new=new) as x:
            r = x.sign(rc=2)
            check(f"S1 待問與冒號中間有空白,{'新' if new else '舊'}計劃都不簽", "S2:還沒人回答" in r.stderr and not x.signed(), r.stderr)


def t_undecided_module_prints():
    """[待問 S2 S8 S9 S10 S11] 判斷模組:登記的那一行、改來源那一格、印一筆回答、舊計劃要不要多講、當初列過沒。預期寫死。
    翻紅釘:tail、set_source、said、plain、listed 任一個條件拿掉一半 → 對應那條紅。"""
    m = _load_lumos_inproc()
    u = m._ud_module()
    row, say = _ud_mod_row, _ud_mod_say

    def view(rows, answers=(), new=False):
        return u.View(rows, list(answers), u.Tools(m._ud_asked, m._UD_ASKED_MAX), new=new)

    for args, want in (((), "  (記的人:AI 代記)"), ((None, "AI 代記", "設定值", True), "  (記的人:AI 代記)"), (("你先弄", "AI 代記", "設定值"), "  (這一筆是:你先弄,之後要換改設定值;記的人:AI 代記)"),
                       (("改成別的", "本人在終端"), "  (這一筆是:改成別的;記的人:本人在終端)"), (("不要這樣", "AI 代記", None, True), "  (這一筆是:不要這樣;主人主動說的;記的人:AI 代記)")):
        check(f"S8 登記的那一行:{want.strip()}", u.tail(*args) == want, u.tail(*args))
    for line, want in (("| S2 | 退貨 | 退 | 甲 \\| 乙 |", "| S2 | 退貨 | 退 | 新 |"), ("| S2 | 退貨 | 退 | 甲 \\| 乙", "| S2 | 退貨 | 退 | 新"), ("| S2 | 退貨 | 退 | 甲 |  ", "| S2 | 退貨 | 退 | 新 |")):
        check(f"S10 只換最後一格:{line}", u.set_source(line, "新").rstrip() == want, u.set_source(line, "新"))
    v = view([row("S2", _UD_AI, "ai")])
    head = "【不要這樣】(Q2;AI 代記)主人 2026-12-22"
    for n, most, want in ((300, 300, "「" + "退" * 300 + "」"), (301, 300, "「" + "退" * 300 + "」…(共 301 字,全文看〈需求原話〉Q2)"), (301, 0, "「" + "退" * 301 + "」")):
        got = v.said(say("Q2", "", text="退" * n), most)
        check(f"S9 原話 {n} 字、最多印 {most}(0 是全印)", got == head + want, got[-60:])
    check("S9 沒有紀錄是誰記的就照講", "(Q2;手寫,沒有紀錄)" in v.said(say("Q2", "", by=None)))
    prose, human = row("S1", "開會說的", "bad", bad=["看不懂"]), row("S1", "Q1「照比例」", "human", qids=["Q1"], n=1)
    for name, rows, answers, new, want in (("全是舊寫法", [prose], (), False, True), ("只引原話", [human], (), False, True), ("空表", [], (), False, True), ("有一列 AI 定", [prose, row("S2", _UD_AI, "ai", n=2)], (), False, False),
                                           ("有一列待問寫得太短", [row("S2", "待問:要嗎", "bad", bad=["至少 4 個字"])], (), False, False), ("有人回答過", [prose], [say("Q2", "")], False, False), ("新計劃", [human], (), True, False)):
        got = view(rows, answers, new).plain()
        check(f"S2 {name}:照以前什麼都不多印嗎 → {want}", got is want, str(got))
    was = "S2:「部分退貨」→「照比例退」;"
    tool = row("S2", "待問:主人另有說法(見 Q3)", "ask")
    for name, rows, answers, want in (("AI 定的列在表上", [row("S2", _UD_AI, "ai")], (), "listed"), ("引原話的列", [row("S2", "Q1「照比例」", "human", qids=["Q1"])], (), "unknown"), ("回過這一條", [tool], [say("Q3", was + _UD_AI)], "answered"),
                                      ("回的是別條", [row("S2", "Q1「照比例」", "human")], [say("Q3", "S1:「部分退貨」→「照比例退」;" + _UD_AI)], "unknown"), ("主動說不要,當時是 AI 定", [tool], [say("Q3", was + _UD_AI, own=True)], "listed"),
                                      ("主動說不要,當時引原話", [tool], [say("Q3", was + "Q1「照比例」", own=True)], "unknown"), ("主動說了兩次,第二次看到的是工具改的待問", [tool], [say("Q3", was + "待問:主人另有說法(見 Q2)", own=True)], "unknown"),
                                      ("主動說不要,沒留下當時那一列", [tool], [say("Q3", None, own=True)], "unknown"), ("待問引的那一筆不是主動說的", [tool], [say("Q3", "")], "listed")):
        got = view(rows, answers).listed("S2")
        check(f"S11 當初列過沒:{name} → {want}", got == want, got)


def t_undecided_module_derived():
    """[待問 S14] 換算的邊界:百分比不收、數字太長不算、單位要緊接而且不再接字。預期用手算。翻紅釘:derived、_one 任一個條件拿掉一半 → 對應那條紅。"""
    u = _load_lumos_inproc()._ud_module()
    big = "1" + "0" * 14
    for quote, given, body, want in (("100 點折 10 元", "300 點", "折 30 元", ("30", "300÷100×10=30")), ("100 點折 10 元。", "300 點", "折 30 元", ("30", "300÷100×10=30")),
                                     ("100% 折 10 元", "300%", "折 30 元", None), ("100\uff05 折 10 元", "300\uff05", "折 30 元", None), ("100 點折 10 元", "305 點", "折 30 元", None), ("100 點折 10 元", "300 點", "折 31 元", None),
                                     ("100 點折 10 元", "0 點", "折 0 元", None), ("0 點折 10 元", "300 點", "折 30 元", None), ("每週都要對帳", "300 點", "折 30 元", None), ("100 點折 10 元", "三百點", "折 30 元", None),
                                     ("100 點折 10 元", "300 點", "免費", None), ("100 點折 10 元", "300 點、2 張", "折 30 元", None), ("100 點折 10 元", "3,000 點", "折 300 元", None), ("100 點折 10 元", "300 點數", "折 30 元", None),
                                     ("100 點折 10 元", "300 張", "折 30 元", None), ("100 點折 100 元", big + " 點", big + " 元", (big, f"{big}÷100×100={big}")), ("100 點折 100 元", big + "0 點", big + "0 元", None)):
        got = u.derived(quote, given, body)
        check(f"S14 {quote}|{given}|{body}:{'算得出' if want else '不算'}", got == want, str(got))
