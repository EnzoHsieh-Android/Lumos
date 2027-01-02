# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_choice_ai:AI 想的換法(Projects/選擇點加AI想的換法_計劃;家 Systems/AI想的換法)。
# 測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行;改完要跑 lumos anchor approve。
# ruff: noqa: F821


def _cai():
    return _load_lumos_module()._choice_ai_module()


_CAI_SRC = ["class Fee {", "  int A(int t) {", "    if (t > 1000)", "      return 0;", "    return 80;", "  }", "  int B(int t) {", "    var x = t;", "    log(x);",
            "    log(t);", "    return true;", "    // end", "  }", "  int C(int t) {", "    log(x);", "    log(t);", "    return true;", "    // end", "  }", "}"]


def _cai_item(**kw):
    return {"situation": "剛好滿 1000 元", "now": "收運費", "alt": "免運", "need": "", "visible": "帳單金額", "same_as": "", "file": "Fee.cs", "start": 3, "end": 3,
            "code": "    if (t >= 1000)", **kw}


def t_choice_ai_need_quote():
    """[S3]:AI 抄的需求要真的在需求原話裡;對不上、太短都當沒講。"""
    m, q = _cai(), ["結帳滿 1000 免運", "其他照舊"]
    check("S3 只差空白 → 有講", m.need_said("滿1000免運", q), "")
    check("S3 意思一樣字不同 → 沒講", not m.need_said("滿一千元免運", q), "")
    check("S3 太短 → 沒講", not m.need_said("免運", q), "")
    check("S3 跨兩段拼起來 → 沒講", not m.need_said("免運其他照舊", q), "")
    check("S3 空的 → 沒講", not m.need_said("", q) and not m.need_said(None, q), "")


def t_choice_ai_variant_checks():
    """[S2]:一筆換法收不收、為什麼不收;每種不合各一個例子,對照的那一筆要收得下。"""
    m, files, near = _cai(), {"Fee.cs": _CAI_SRC}, {"Fee.cs": {3}}

    def why(pid="P1", **kw):
        return m.check_variant(_cai_item(**kw), pid, files, near)[0]
    ok, v = m.check_variant(_cai_item(), "P1", files, near)
    check("S2 ★對照★ 好的一筆 → 收,帶固定編號", ok == "" and re.fullmatch(r"a-[0-9a-f]{8}", v["id"]) and v["anchor"]["old"] == ["    if (t > 1000)"], (ok, v))
    for name, kw, word in (("檔不在材料裡", {"file": "X.cs"}, "檔不在"), ("行號超出", {"end": 99}, "行號"), ("行號是文字", {"start": "3"}, "行號"), ("行號是真假值", {"start": True}, "行號"),
                           ("start 大於 end", {"start": 4}, "行號"), ("只差行尾空白", {"code": "    if (t > 1000)   \n"}, "跟原來一樣"), ("太長", {"code": "\n".join(["x();"] * 61)}, "60 行"),
                           ("零寬字元", {"code": "    if (t >= 10\u200b00)"}, "看不見"), ("問法夾控制字元", {"now": "收\x1b[2J"}, "看不見"), ("離改動太遠", {"start": 8, "end": 8, "code": "    var x = 2;"}, "這次改到的行"),
                           ("問法空的", {"alt": " "}, "不能空"), ("少一格", {"visible": None}, "缺欄位")):
        check(f"S2 {name} → 退回並講原因", word in why(**kw), why(**kw))
    check("S2 60 行剛好 → 收", why(code="\n".join(["x();"] * 60)) == "", why(code="\n".join(["x();"] * 60)))
    check("S2 落單的代用字元 → 退回,不會到寫檔才炸", "看不見" in why(situation="\ud800 剛好"), why(situation="\ud800 剛好"))
    crlf = m.check_variant(_cai_item(code="    if (t >= 1000)\r\n    {\r\n", now="收\r\n運費"), "P1", files, near)
    check("S2 Windows 換行 → 照收、統一成一種換行", crlf[0] == "" and crlf[1]["code"] == "    if (t >= 1000)\n    {", crlf)
    check("S2 不是物件 → 退回", m.check_variant("x", "P1", files, near)[0] == "要是物件", "")
    twin = {"start": 11, "end": 11, "code": "    return false;"}
    check("S2 連前後兩行都一樣的有兩處 → 請換大一點的範圍", "不只一處" in m.check_variant(_cai_item(**twin), "P1", files, {"Fee.cs": {11}})[0], "")
    big = {"start": 8, "end": 11, "code": "    return false;"}
    check("S2 換大一點的範圍 → 收", m.check_variant(_cai_item(**big), "P1", files, {"Fee.cs": {11}})[0] == "", "")
    check("S2 剛好差 3 行 → 收;差 4 行 → 不收", why(start=6, end=6, code="  };") == "" and "這次改到的行" in why(start=7, end=7, code="  int B2(int t) {"), "")
    check("S2 P0 可以放在材料裡那幾支檔的任何一行", why(pid="P0", start=8, end=8, code="    var x = 2;") == "", "")


def t_choice_ai_stable_ids():
    """[S4]:編號從內容算——前面插行、重出材料都不變;內容變了才換。"""
    m = _cai()

    def vid(lines, start, code="    if (t >= 1000)"):
        return m.check_variant(_cai_item(start=start, end=start, code=code), "P1", {"Fee.cs": lines}, {"Fee.cs": {start}})[1]["id"]
    base = vid(_CAI_SRC, 3)
    moved = ["// a", "// b", *_CAI_SRC]
    check("S4 前面多兩行 → 編號不變", vid(moved, 5) == base, "")
    check("S4 換成別的 → 編號不同", vid(_CAI_SRC, 3, "    if (t > 999)") != base, "")
    anc = m.anchor(_CAI_SRC, 3, 3)
    check("S4 用原文找得回現在的位置", m.locate(moved, anc) == [5], m.locate(moved, anc))
    check("S4 那一行改了 → 找不到", m.locate([x.replace("1000", "500") for x in _CAI_SRC], anc) == [], "")
    first = m.anchor(_CAI_SRC, 1, 1)
    check("S4 檔頭那一行:只有真的在檔頭才算", m.locate(_CAI_SRC, first) == [1] and m.locate(["// a", *_CAI_SRC], first) == [], "")
    last = m.anchor(_CAI_SRC, 20, 20)
    check("S4 檔尾那一行同樣", m.locate(_CAI_SRC, last) == [20] and m.locate([*_CAI_SRC, "x"], last) == [], "")


def t_choice_ai_parts():
    """[S1]:一份 12 處,最後一份多一個 P0;0 處也有一份。"""
    m = _cai()
    ids = [f"P{i}" for i in range(1, 15)]
    check("S1 14 處 → 12、2 加 P0", m.parts(ids) == [ids[:12], [*ids[12:], "P0"]], m.parts(ids))
    check("S1 剛好 12 處 → 一份", m.parts(ids[:12]) == [[*ids[:12], "P0"]], "")
    check("S1 0 處 → 一份只有 P0", m.parts([]) == [["P0"]], "")


def t_choice_ai_answer_shape():
    """[S2]、[S5]:外形不對的整份不收;一筆一筆不合的只退那幾筆。沒查到的四種原因分得開。"""
    m = _cai()
    check("S2 不是物件、沒有 points → 整份不收", m.check_answer([], ["P1"])[0] and m.check_answer({"points": {}}, ["P1"])[0], "")
    why, got, bad = m.check_answer({"points": [{"id": "P1", "decisions": [1], "skip": ""}, {"id": "P9"}, "x", {"id": "P1", "skip": "再一次"}, {"id": "P2", "skip": " 換了看不出差別 "}, {"id": "P3", "decisions": "a"}]},
                                   ["P1", "P2", "P3"])
    check("S2 好的照收", why == "" and got == {"P1": {"decisions": [1], "skip": ""}, "P2": {"decisions": [], "skip": "換了看不出差別"}}, got)
    check("S2 退的四筆各講原因", len(bad) == 4 and "不在這一份" in bad[0] and "兩次" in bad[2] and "清單" in bad[3], bad)
    why, got, bad = m.check_answer({"points": [{"id": "P1", "skip": "看不出\x1b[2J"}, {"id": "P2", "skip": "\ud800"}]}, ["P1", "P2"])
    check("S2 不用換的理由夾控制字元、代用字元 → 退那一筆", got == {} and len(bad) == 2 and all("看不見" in x for x in bad), (got, bad))
    for name, place, vs, want in (("沒回答", {}, [], "沒回答"), ("答過、換法對不上了", {"state": "answered"}, [], "對不上"), ("兩格都空", {"state": "blank"}, [], "沒給換法"), ("全部被退", {"state": "rejected"}, [], "被退"), ("全部編不過", {}, [{"result": "compile"}] * 2, "編不過"),
                                  ("有一個還沒跑", {}, [{"result": "compile"}, {}], ""), ("存活", {}, [{"result": "survived"}], ""), ("說不用換", {"skip": "看不出"}, [], "")):
        gap = m.place_gap(place, vs)
        check(f"S5 {name} → {want or '查過了'}", (want in gap) if want else gap == "", gap)


def t_choice_ai_outcomes():
    """[S8]、[S9]:照順序判成六種之一;只看基準時是綠的;連不到服務的失敗不算抓到。"""
    m = _cai()
    ok, bad = ("passed", ""), ("failed", "Expected 0 but was 80")
    for name, watch, got, kw, want in (
            ("一支失敗", ["A", "B"], {"A": ok, "B": bad}, {}, "caught"), ("全過", ["A", "B"], {"A": ok, "B": ok}, {}, "survived"), ("逾時", ["A"], {}, {"timed_out": True}, "timeout"),
            ("逾時前已經有一支失敗", ["A", "B"], {"A": bad}, {"timed_out": True}, "caught"), ("編譯錯誤", ["A"], {}, {"compile_error": True}, "compile"),
            ("有編譯字樣但測試真的失敗", ["A"], {"A": bad}, {"compile_error": True}, "caught"), ("有編譯字樣、沒綁的那支失敗", ["A"], {"A": ok, "Z": bad}, {"compile_error": True}, "survived"),
            ("沒有結果檔", ["A"], {}, {}, "unclean"), ("5 支少 2 支", list("ABCDE"), dict.fromkeys("ABC", ok), {}, "unclean"), ("被跳過", ["A", "B"], {"A": ok, "B": ("skipped", "")}, {}, "unclean"),
            ("沒綁、原版就紅的 Refund_WhenClosed 失敗", ["Refund"], {"Refund": ok, "Refund_WhenClosed": bad}, {}, "survived"), ("名單是空的", [], {}, {}, "unclean"),
            ("測試主機當掉:結果都過、指令卻回報失敗", ["A"], {"A": ok}, {"odd": True}, "unclean"), ("指令回報失敗、但有測試失敗", ["A"], {"A": bad}, {"odd": True}, "caught"),
            ("換了之後連線被拒", ["A", "B"], {"A": ok, "B": ("failed", "Connection refused [::1]:27017")}, {}, "unclean")):
        r = m.outcome(watch, got, **kw)
        check(f"S8 {name} → {want}", r == want, r)
    for msg in ("A timeout occurred after 30000ms selecting a server using CompositeServerSelector (ServerSelectionTimeout)", "java.net.ConnectException: Connection refused", "No such host is known. (db:5432)",
                "Cannot connect to the Docker daemon at unix:///var/run/docker.sock", "Docker is either not running or misconfigured", "java.net.UnknownHostException: db"):
        check(f"S9 認得連不到服務:{msg[:30]}", m.offline(msg), msg)
    for msg in ("System.TimeoutException : A timeout occurred after 30000ms selecting a server using CompositeServerSelector{ Selectors = ReadPreferenceServerSelector",
                "Microsoft.Data.SqlClient.SqlException : A network-related or instance-specific error occurred while establishing a connection to SQL Server.",
                "StackExchange.Redis.RedisConnectionException : It was not possible to connect to the redis server(s)."):
        check(f"S9 認得資料庫驅動自己的說法:{msg[:45]}", m.offline(msg), msg)
    check("S9 ★對照★ 斷言裡只是提到選伺服器,不算連不到", not m.offline("Expected the picker to be selecting a region, but was idle"), "")
    for msg in ("Expected: 0 Actual: 80", "System.TimeoutException: The operation has timed out", "", None):
        check(f"S9 ★對照★ 不是連不到服務:{str(msg)[:30]}", not m.offline(msg), msg)
    for rs, want in ((["survived", "survived"], "survived"), (["survived", "caught"], "caught"), (["survived", "unclean", "timeout"], "timeout"), (["compile", "survived"], "compile"), ([], "unrun")):
        check(f"S8 好幾個平台組 {rs} → {want}", m.combine(rs) == want, m.combine(rs))
    check("S9 名字被包含在不跑的測試裡的綠測試也拿掉", m.contained(["Get", "GetAll_Db", "Pay"], {"Get", "Pay"}) == {"Get"}, m.contained(["Get", "GetAll_Db", "Pay"], {"Get", "Pay"}))


def t_choice_ai_dedup():
    """[S7]:換完的檔一樣只跑一個;跟有結論的機械換法一樣就不跑,機械那個沒有結論時照跑。"""
    m = _cai()
    vs = [{"id": i, "file": "Fee.cs"} for i in ("a-1", "a-2", "a-3")]
    whole = {"a-1": "x\ny\n", "a-2": "x  \n\ny\n", "a-3": "x\nz\n"}
    dup, run = m.dedupe(vs, whole, [("Fee.cs", "x\ny")])
    check("S7 機械那個有結論 → 只跑第 3 個、重複 2 個", [v["id"] for v in run] == ["a-3"] and dup == {"a-1": "mechanical", "a-2": "mechanical"}, (dup, run))
    dup, run = m.dedupe(vs, whole, [])
    check("S7 機械那個沒結論 → 第 1 個照跑、重複 1 個", [v["id"] for v in run] == ["a-1", "a-3"] and dup == {"a-2": "a-1"}, (dup, run))
    dup, run = m.dedupe(vs, whole, [("Other.cs", "x\ny")])
    check("S7 別支檔剛好一樣 → 不算重複", len(run) == 2, dup)


def t_choice_ai_order_cap():
    """[S12]、[S10]:提示的先後、處置過的不占名額;跑的先後是沒跑過的先、沒結論的其次。"""
    m = _cai()

    def v(i, **kw):
        return {"id": f"a-{i}", "file": "F.cs", "start": i, "result": "survived", **kw}
    vs = [*(v(i) for i in range(1, 8)), *(v(i, visible="金額") for i in range(8, 11)), v(11, visible="金額", said=True), v(12, visible="金額", said=True)]
    got = [x["start"] for x in m.tip_order(vs, lambda x: False)]
    check("S12 看得出而且需求有講 2 個 → 看得出 3 個 → 其他", got == [11, 12, 8, 9, 10, 1, 2, 3, 4, 5, 6, 7], got)
    got = [x["start"] for x in m.tip_order(vs, lambda x: x["start"] in (12, 5))]
    check("S12 同一級裡風險字的先,不跨級", got[:2] == [12, 11] and got[5] == 5, got)
    check("S12 處置過的、沒存活的不列", [x["start"] for x in m.tip_order([v(1, done={"as": "skip"}), v(2), v(3, result="caught")], lambda x: False)] == [2], "")
    runs = [v(1, result="survived"), v(2, result="timeout"), v(3, result=None), v(4, result="unrun"), v(5, result=None)]
    got = [x["start"] for x in m.run_order(runs, lambda x: x["start"] == 5)]
    check("S10 沒跑過的先(風險字在前)、再來沒結論的、最後其他", got == [5, 3, 2, 4, 1], got)


def t_choice_ai_new_test_reruns():
    """[S20]:正式碼、測試名單或測試檔變了就重跑;沒結論的一律重跑;提示過的翻成被抓到要分是補了測試還是測試不穩。"""
    m = _cai()
    for name, v, stamp, want in (("都沒變", {"result": "survived", "stamp": "c1:t1"}, "c1:t1", False), ("測試變了", {"result": "survived", "stamp": "c1:t1"}, "c1:t2", True), ("正式碼變了", {"result": "caught", "stamp": "c1:t1"}, "c2:t1", True),
                                 ("逾時", {"result": "timeout", "stamp": "c1:t1"}, "c1:t1", True), ("沒跑過", {}, "c1:t1", True), ("編不過、只有測試變", {"result": "compile", "stamp": "c1:t1"}, "c1:t2", False),
                                 ("編不過、正式碼變了", {"result": "compile", "stamp": "c1:t1"}, "c2:t1", True)):
        check(f"S20 {name} → {'重跑' if want else '不跑'}", m.needs_run(v, stamp) is want, "")
    def auto(now, stamp, was="c1:t1", **kw):
        return m.auto_done({"shown": {"cap": 10}, "result": "survived", "stamp": was, **kw}, now, stamp)
    for name, got, want in (("提示過、測試變了 → 記補了測試", auto("caught", "c1:t2"), "test"), ("測試與正式碼都變了 → 記補了測試", auto("caught", "c2:t2"), "test"),
                            ("只有正式碼變了 → 講正式碼改過,不說都沒變", auto("caught", "c2:t1"), "code"), ("什麼都沒變卻被抓到 → 講測試不穩、不記", auto("caught", "c1:t1"), "flaky"),
                            ("對不出測試在哪支檔 → 不猜是補了測試", auto("caught", "c1:?9", was="c1:?8"), "unsure"),
                            ("中間逾時過一次,看最後一次有結論的 → 記補了測試", auto("caught", "c1:t2", result="timeout", was="c1:t2", last={"result": "survived", "stamp": "c1:t1"}), "test"),
                            ("沒提示過", auto("caught", "c1:t2", shown=None), ""), ("處置過", auto("caught", "c1:t2", done={"as": "skip"}), ""), ("還是存活", auto("survived", "c1:t2"), ""),
                            ("原本就被抓到", auto("caught", "c1:t2", result="caught"), "")):
        check(f"S20 {name}", got == want, got)
    for name, v, stamp, want in (("都沒變", {"result": "caught", "stamp": "c1:t1"}, "c1:t1", False), ("測試變了", {"result": "caught", "stamp": "c1:t1"}, "c1:t2", True), ("正式碼變了", {"result": "survived", "stamp": "c1:t1"}, "c2:t1", True),
                                 ("編不過、只有測試變", {"result": "compile", "stamp": "c1:t1"}, "c1:t2", False), ("編不過、正式碼變了", {"result": "compile", "stamp": "c1:t1"}, "c2:t1", True),
                                 ("逾時本來就沒結論", {"result": "timeout", "stamp": "c1:t1"}, "c2:t2", False), ("測試對不出在哪支檔,正式碼沒變", {"result": "caught", "stamp": "c1:?8"}, "c1:?9", False)):
        check(f"S20 舊結果還算不算數:{name} → {'不算' if want else '照算'}", m.stale(v, stamp) is want, "")


def t_choice_ai_counts():
    """[S13]:提示、處置、補測試、改程式各幾個;照當時的上限分開;同一個換法只算一次;沒提示過的不算。"""
    m = _cai()

    def v(i, cap=10, done=None):
        return {"id": f"a-{i}", "shown": {"cap": cap}, **({"done": {"as": done}} if done else {})}
    got = m.stats([{"variants": [v(1, done="test"), v(2, done="code"), v(3, done="skip"), v(4), {"id": "a-9", "done": {"as": "test"}}]}, {"variants": [v(1), v(5, cap=5, done="test")]}, {}])
    check("S13 上限十個那一段", got[10] == {"shown": 4, "done": 3, "test": 1, "code": 1, "skip": 1}, got)
    check("S13 上限五個分開算", got[5] == {"shown": 1, "done": 1, "test": 1, "code": 0, "skip": 0}, got)


def t_choice_ai_summary_line():
    """[S15]:推送前那一行——沒查成、查過沒東西跑、只收到一部分、全部逾時都分得開,不會把沒查印成沒事。"""
    m = _cai()

    def line(**kw):
        return m.summary({"unrun_why": "", "received": 1, "variants": 0, "settled": 0, "survived": 0, "handled": 0, "compile": 0, "open": {}, "dup": 0, "gap": 0, "skip": 0, "pending": 0, "fresh": 0, "stale": 0, "lost": 0, "bad": 0, **kw})
    check("S15 沒收到答案 → 沒查成", line(received=0).startswith("沒查成(") and "沒收到答案" in line(received=0), line(received=0))
    s = line(skip=2)
    check("S15 兩處都說不用換 → 查過,沒有要另外跑的", "查過,沒有要另外跑的(不用換 2 處、重複 0 個)、沒查到 0 處" in s, s)
    s = line(variants=10, settled=5, survived=2, compile=4, open={"timeout": 1}, gap=1)
    check("S15 每個數字都印", s == "有結論 5 個、存活 2 個(處置過 0 個)、編不過 4 個、沒結論 1 個、重複 0 個、沒查到 1 處", s)
    s = line(variants=8, open={"timeout": 8})
    check("S15 全部逾時 → 沒查成,不印存活 0 個", s.startswith("沒查成(8 個逾時)") and "存活" not in s, s)
    s = line(variants=5, settled=5, survived=5, pending=1, fresh=2)
    check("S15 只收到一部分、新改的沒問 → 照印並講明", "存活 5 個" in s and s.endswith(";還有 1 份沒收到;新改的 2 處沒問"), s)
    for name, kw, word in (("答案全部被退", {"gap": 3}, "沒有一個換法能用"), ("收下的換法都對不上現在的程式", {"skip": 1, "lost": 2}, "對不上現在的程式"), ("結果都是改動前的", {"variants": 3, "stale": 3}, "改過之後沒重跑")):
        s = line(**kw)
        check(f"S15 {name} → 沒查成,不印查過", s.startswith("沒查成(") and word in s and "查過" not in s, s)
        check(f"S15 {name} → 判成沒查成", m.unchecked({"received": 1, "variants": 0, "settled": 0, "dup": 0, "skip": 0, "lost": 0, **kw}), kw)
    s = line(skip=1, gap=2)
    check("S15 有的不用換、有的沒查到 → 只查了一部分", s.startswith("只查了一部分") and "沒查到 2 處" in s, s)
    s = line(variants=5, settled=3, survived=1, stale=2, lost=1, bad=1)
    check("S15 有結論,另外講改過沒重跑、對不上、讀不了的", "有結論 3 個" in s and all(x in s for x in ("改過之後沒重跑 2 個", "1 個換法對不上現在的程式", "1 支檔讀不了")), s)


# ── 指令:出材料、收答案、開關 ──
_CAI_PLAN = "選擇_計劃"
_CAI_QUOTE = "\n## 需求原話\n\n- [Q1] 使用者 2026-12-01\n  > 滿 1000 免運,要跟加總寫在一起\n"
_CAI_STATE = f"governance/choice-ai/{_CAI_PLAN}.json"


def _cai_repo(n=2, change=None, base=None, config=None, hits=None, clauses=_CK_CLAUSES):
    """臨時專案:Vm.cs 有 n 行比較,計劃帶一段需求原話 → (root, 假工具資料夾)。"""
    src, hs = _cs_cmp(n)
    fake = _cs_fake_sg({src: hs, **(hits or {})})
    root = _cs_repo({_CS_MAIN: src, **(change or {})}, config=config or _CS_CFG, clauses=clauses + _CAI_QUOTE, base=base)
    for a in (("remote", "add", "origin", "/nonexistent"), ("update-ref", "refs/remotes/origin/main", "main")):      # 有遠端主線,預設範圍才跟真的一樣
        subprocess.run(["git", *a], cwd=root, capture_output=True, check=True)
    return root, fake


def _cai_cli(root, fake, *args, env=None, patch=None):
    """行程內跑 lumos choice-ai(C# 型錄與生效日用 _cs_run 那一套)→ 跟 subprocess.run 同形狀的結果。"""
    def fn(m):
        old, sys.argv = sys.argv, ["lumos", "--vault", str(Path(root) / _KSP_V), "choice-ai", *args]
        try:
            return m._cli()
        except SystemExit as e:
            return e.code
        finally:
            sys.argv = old
    rc, out, err, _f = _cs_run(root, fake, fn, env=env, patch=patch)
    return subprocess.CompletedProcess(args, rc or 0, out, err)


def _cai_state(root):
    import json as _j
    return _j.loads((Path(root) / _CAI_STATE).read_text(encoding="utf-8"))


def _cai_send(root, fake, points, lid=None, part=1, raw=None):
    """交一份答案(結果檔放專案外面)。points:{編號: [換法…] 或 不用換的理由}。"""
    import json as _j
    p = Path(tempfile.mkdtemp(prefix="gctl-cai-")) / "ans.json"
    body = {"points": [{"id": k, "decisions": v if isinstance(v, list) else [], "skip": v if isinstance(v, str) else ""} for k, v in points.items()]}
    p.write_text(_j.dumps(body, ensure_ascii=False) if raw is None else raw, encoding="utf-8")
    return _cai_cli(root, fake, _CAI_PLAN, str(p), "--list", lid or _cai_state(root)["asks"][-1]["list"], "--part", str(part))


def _cai_swap(i, op=">=", **kw):
    """把第 i 行比較(在檔裡第 6+i 行)換一種寫法。"""
    return _cai_item(file=_CS_MAIN, start=6 + i, end=6 + i, code=f"        var k{i} = a{i} {op} b{i};", **kw)


def _cai_commit(root, files, msg="more"):
    for rel, text in files.items():
        p = Path(root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True, check=True)
    subprocess.run(["git", "commit", "-qm", msg], cwd=root, capture_output=True, check=True)


def t_choice_ai_material():
    """[S1]:材料有需求原話、改到的程式與每個編號;14 處分兩份、最後一份有 P0;0 處也出 P0;沒改到的檔不在裡面;只刪行的檔也算。"""
    root, fake = _cai_repo(14, change={"src/App/Cut.cs": "class Cut\n{\n    int A;\n}\n"},
                           base={"src/App/Other.cs": "class Untouched { }\n", "src/App/Cut.cs": "class Cut\n{\n    int A;\n    int Gone;\n}\n"})
    r = _cai_cli(root, fake, _CAI_PLAN, "--template")
    check("S1 出得了材料,回 0", r.returncode == 0, r.stderr)
    ask = _cai_state(root)["asks"][0]
    check("S1 14 處 → 兩份,12 處、2 處加 P0", ask["parts"] == [[f"P{i}" for i in range(1, 13)], ["P13", "P14", "P0"]], ask["parts"])
    check("S1 第一份有需求原話、改到的行與編號", "滿 1000 免運" in r.stdout and "+    7| " in r.stdout and f"- P12 {_CS_MAIN}:18" in r.stdout and "- P0" not in r.stdout, r.stdout[-900:])
    two = _cai_cli(root, fake, _CAI_PLAN, "--part", "2", "--list", ask["list"])
    check("S1 第二份有 P0 與只刪了行的那支檔", two.returncode == 0 and "- P0 整份程式" in two.stdout and "### src/App/Cut.cs" in two.stdout, two.stdout[-900:] + two.stderr)
    check("S1 ★對照★ 沒改到的檔與測試檔不在材料裡", "Untouched" not in r.stdout + two.stdout and "VmTests" not in r.stdout + two.stdout, "")
    check("S1 提示原文跟計劃寫的一樣", _load_lumos_inproc()._CAI_ASK in r.stdout, "")
    root, fake = _cai_repo(0, change={_CS_MAIN: _cs_wrap("        Save(a);\n")}, hits={_cs_wrap("        Save(a);\n"): []})
    r = _cai_cli(root, fake, _CAI_PLAN, "--template")
    check("S1 標到 0 處 → 一份材料,只有 P0", r.returncode == 0 and _cai_state(root)["asks"][0]["parts"] == [["P0"]], r.stderr)
    (Path(root) / _CS_MAIN).write_text("x\n", encoding="utf-8")
    r = _cai_cli(root, fake, _CAI_PLAN, "--template")
    check("S1 有沒提交的改動 → 擋下、講先提交", r.returncode == 2 and "先提交" in r.stderr, r.stderr)


def t_choice_ai_record_checks():
    """[S2]:不合的那一筆退回並講原因,其他照收;別的地方收過的不動;整份讀不懂就不收。"""
    root, fake = _cai_repo(5, base={_CS_MAIN: _cs_wrap("")})      # 主線上已經有這支檔,這次只加了 5 行
    _cai_cli(root, fake, _CAI_PLAN, "--template")
    r = _cai_send(root, fake, {"P1": [_cai_swap(1), {**_cai_swap(1), "start": 1, "end": 1, "code": "namespace B;"}, _cai_swap(1, "<", need="滿1000免運")], "P2": [_cai_swap(2)], "P3": "看不出差別",
                               "P4": [_cai_swap(4)], "P5": [_cai_swap(5)], "P0": "沒有"})
    vs = _cai_state(root)["variants"]
    check("S2 退 1 筆、其他照收 → 回傳 1、講是哪一筆", r.returncode == 1 and "收下 7 筆,退回 1 筆" in r.stdout and "P1 的第 2 筆" in r.stdout, r.stdout + r.stderr)
    check("S3 只差空白的引句算需求有講,沒引的算沒講", [v["said"] for v in vs] == [False, True, False, False, False], [v["said"] for v in vs])
    r = _cai_send(root, fake, {"P3": [_cai_swap(3)]})
    after = _cai_state(root)
    check("S2 再交只有 P3 的答案 → 別處的換法都還在", {v["id"] for v in vs} < {v["id"] for v in after["variants"]} and len(after["variants"]) == 6, r.stdout + r.stderr)
    before = (Path(root) / _CAI_STATE).read_bytes()
    r = _cai_send(root, fake, {}, raw="{壞掉")
    check("S2 整份讀不懂 → 回 2、狀態檔一個字都沒動", r.returncode == 2 and (Path(root) / _CAI_STATE).read_bytes() == before, r.stderr)
    r = _cai_send(root, fake, {}, raw="[]")
    check("S2 外形不對 → 回 2、狀態檔沒動", r.returncode == 2 and (Path(root) / _CAI_STATE).read_bytes() == before, r.stderr)
    (Path(root) / _CAI_STATE).write_text("<<<<<<< HEAD\n", encoding="utf-8")
    r = _cai_cli(root, fake, _CAI_PLAN, "--template")
    check("S2 狀態檔有合併衝突 → 回 2、不覆蓋", r.returncode == 2 and "讀不懂" in r.stderr and (Path(root) / _CAI_STATE).read_text(encoding="utf-8") == "<<<<<<< HEAD\n", r.stderr)
    (Path(root) / _CAI_STATE).write_text('{"v": 1, "plan": "x"}', encoding="utf-8")      # 是 JSON、少了幾格
    r = _cai_cli(root, fake, _CAI_PLAN, "--template")
    check("S2 狀態檔是 JSON 但形狀不對 → 回 2、不覆蓋", r.returncode == 2 and "讀不懂" in r.stderr and (Path(root) / _CAI_STATE).read_text(encoding="utf-8") == '{"v": 1, "plan": "x"}', r.stderr)


def t_choice_ai_stale_answer():
    """[S2]、[S13]:出材料之後程式又改過的那一筆退回、別行照收;還沒提示過的換法不能處置。"""
    root, fake = _cai_repo(6)
    _cai_cli(root, fake, _CAI_PLAN, "--template")
    _cai_commit(root, {_CS_MAIN: _cs_cmp(6)[0].replace("a6 > b6", "a6 > c6")})
    r = _cai_send(root, fake, {"P1": [_cai_swap(1)], "P6": [_cai_swap(6)]})
    vs = _cai_state(root)["variants"]
    check("S2 改過的那一行 → 退回並講對不上;沒改的照收", r.returncode == 1 and "P6 的第 1 筆:出材料之後程式又改過" in r.stdout and [v["code"].split()[1] for v in vs] == ["k1"], r.stdout + r.stderr)
    r = _cai_cli(root, fake, _CAI_PLAN, "--done", vs[0]["id"], "--as", "skip", "--note", "先跳過")
    check("S13 沒提示過 → 擋下、講不用處置、不記", r.returncode == 2 and "還沒提示過" in r.stderr and _cai_state(root)["variants"][0]["done"] is None, r.stderr)


def t_choice_ai_reask():
    """[S4]:答過而且沒變的地方不再問;改了一行只問那一行,別的換法編號不變;都問過了就不出。"""
    src = _cs_cmp(12)[0]
    new = src.replace("a1 > b1", "a1 > c1")
    root, fake = _cai_repo(12, hits={new: [_choice_hit(new, "CS-1", f"a{i} > {'c' if i == 1 else 'b'}{i}", mv={"A": f"a{i}", "B": f"{'c' if i == 1 else 'b'}{i}"}) for i in range(1, 13)]})
    _cai_cli(root, fake, _CAI_PLAN, "--template")
    _cai_send(root, fake, {f"P{i}": [_cai_swap(i)] for i in range(1, 13)} | {"P0": "沒有"})
    ids = {v["id"] for v in _cai_state(root)["variants"]}
    r = _cai_cli(root, fake, _CAI_PLAN, "--template")
    check("S4 沒有新東西 → 印都問過了、不多記一筆", r.returncode == 0 and "都問過了" in r.stdout and len(_cai_state(root)["asks"]) == 1, r.stdout + r.stderr)
    _cai_commit(root, {_CS_MAIN: new})
    r = _cai_cli(root, fake, _CAI_PLAN, "--template")
    d = _cai_state(root)
    # 第 1 行改了,第 2、3 行的「前後兩行」也跟著變,所以這三處重問
    check("S4 改一行 → 只問前後兩行內有變的,其他的不問", len(d["asks"]) == 2 and [p["anchor"]["old"][0].strip()[:6] for p in d["asks"][1]["points"].values()] == ["var k1", "var k2", "var k3"], d["asks"][-1]["points"])
    kept = {v["id"] for v in d["variants"]}
    check("S4 沒變的那幾處,換法的編號不變", kept < ids and len(kept) == 9, (len(kept), len(ids)))


def t_choice_ai_missing_points():
    """[S5]:漏答、兩格都空、全部被退都算沒查到並點名;補問只含沒查到的、最多兩次;之後一直列著。"""
    root, fake = _cai_repo(5)
    _cai_cli(root, fake, _CAI_PLAN, "--template")
    r = _cai_send(root, fake, {"P1": [_cai_swap(1)], "P2": "", "P4": [_cai_swap(4, ">")], "P5": "看不出差別", "P0": "沒有"})
    check("S5 點名三處與各自的原因", "沒查到 3 處" in r.stdout and all(x in r.stdout for x in ("var k3 = a3 > b3;`:沒回答", "var k2 = a2 > b2;`:沒給換法也沒寫理由", "var k4 = a4 > b4;`:換法全部被退")), r.stdout)
    for k in (1, 2):
        r = _cai_cli(root, fake, _CAI_PLAN, "--template", "--redo")
        ask = _cai_state(root)["asks"][-1]
        check(f"S5 第 {k} 次補問只含沒查到的三處、沒有 P0", r.returncode == 0 and ask["parts"] == [["P1", "P2", "P3"]] and "- P0" not in r.stdout, ask["parts"])
        r = _cai_send(root, fake, {})
        check(f"S5 第 {k} 次補問還是沒有 → 照樣點名", "沒查到 3 處" in r.stdout, r.stdout)
    n = len(_cai_state(root)["asks"])
    r = _cai_cli(root, fake, _CAI_PLAN, "--template", "--redo")
    check("S5 補問兩次之後不再出材料,還是列著", "沒查到 3 處" in r.stdout and "補問兩次還是沒有" in r.stdout and len(_cai_state(root)["asks"]) == n, r.stdout)


def t_choice_ai_pending_parts():
    """[S5]:分好幾份時,只點名收到的那一份裡漏的,另外講哪幾份沒收到。"""
    root, fake = _cai_repo(14)
    _cai_cli(root, fake, _CAI_PLAN, "--template")
    r = _cai_send(root, fake, {f"P{i}": [_cai_swap(i)] for i in range(1, 12)})
    check("S5 只點名第 1 份裡漏的 P12,另講第 2 份沒收到", "沒查到 1 處" in r.stdout and "var k12" in r.stdout and "還沒收到的:第 2 份" in r.stdout, r.stdout)


def t_choice_ai_switch():
    """[S16]:關掉時不出、不收、不跑;寫錯照開並提醒。"""
    for gate, off in (("off", True), ("offf", False), ("on", False)):
        root, fake = _cai_repo(1, config={**_CS_CFG, "choice_ai": {"gate": gate}})
        r = _cai_cli(root, fake, _CAI_PLAN, "--template")
        made = (Path(root) / _CAI_STATE).exists()
        check(f"S16 寫 {gate} → {'關掉、不出材料' if off else '照出材料'}", r.returncode == 0 and made is not off and ("關掉了" in r.stdout) is off, r.stdout[:200] + r.stderr)
        check(f"S16 寫 {gate} 提醒寫錯={gate == 'offf'}", ("只認 on 或 off" in r.stderr) is (gate == "offf"), r.stderr)
        if off:
            for args in (("--run",), ("x.json", "--list", "a" * 12, "--part", "1")):
                r = _cai_cli(root, fake, _CAI_PLAN, *args)
                check(f"S16 關掉時 {args[0]} 也不做事", r.returncode == 0 and "關掉了" in r.stdout, r.stdout + r.stderr)


# ── 指令:換上去跑 ──
# 假的 dotnet:篩選是「名字包含」、用 | 接;照行為檔決定每支測試的結果,寫一份帶失敗訊息的結果檔,每叫一次記一行
_CAI_DOTNET = r"""#!@@PY@@
import html, json, os, signal, sys, time
beh = json.load(open(os.environ["CAI_BEH"], encoding="utf-8"))
args = sys.argv[1:]
terms = [t.split("~", 1)[1] for t in args[args.index("--filter") + 1].split("|")]
top = os.getcwd()
src = open(os.path.join(top, "src/App/Vm.cs"), encoding="utf-8").read()
rule = next((r for r in beh.get("rules", []) if r["when"] in src), {})
names = [n for n in beh["tests"] if any(t in n for t in terms)]
with open(os.environ["CAI_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"terms": terms, "ran": names, "when": rule.get("when", ""), "env": [os.environ.get(k) for k in ("RunAnalyzers", "DOTNET_TieredPGO", "UseSharedCompilation")]}, ensure_ascii=False) + "\n")
if rule.get("signal"):
    os.kill(int(os.environ["CAI_PID"]), signal.SIGTERM)
time.sleep(rule.get("sleep", 0))
if rule.get("compile"):
    print("src/App/Vm.cs(7,13): error CS1002: ; expected [src/App/App.csproj]")
    sys.exit(1)
fail = {**beh.get("fail", {}), **rule.get("fail", {})}
rows = [(n, "NotExecuted" if n in beh.get("skip", []) else "Failed" if n in fail else "Passed", fail.get(n, "")) for n in names if n not in rule.get("lost", [])]
if not rule.get("notrx"):
    res = "".join(f'<UnitTestResult testId="t{i}" outcome="{o}"><Output><ErrorInfo><Message>{html.escape(m)}</Message></ErrorInfo></Output></UnitTestResult>' for i, (n, o, m) in enumerate(rows))
    defs = "".join(f'<UnitTest id="t{i}"><TestMethod className="VmTests" name="{n}" /></UnitTest>' for i, (n, o, m) in enumerate(rows))
    with open(os.path.join(os.environ["VSTestResultsDirectory"], "r.trx"), "w", encoding="utf-8") as fh:
        fh.write(f'<TestRun><Results>{res}</Results><TestDefinitions>{defs}</TestDefinitions></TestRun>')
sys.exit(1 if any(o == "Failed" for _n, o, _m in rows) else rule.get("rc", beh.get("rc", 0)))
"""
_CAI_RUN_CFG = {"test_profile": "csharp-xunit", "test": {"run_cmd": "dotnet test --filter FullyQualifiedName~{method}"}}


class _CaiBox:
    """跑測試的現場:臨時專案、假 dotnet、行為檔與它的紀錄。"""

    def __init__(self, n=2, **kw):
        self.root, self.fake = _cai_repo(n, config=kw.pop("config", _CAI_RUN_CFG), **kw)
        (self.fake / "dotnet").write_text(_CAI_DOTNET.replace("@@PY@@", sys.executable), encoding="utf-8")
        (self.fake / "dotnet").chmod(0o755)
        self.tmp = Path(tempfile.mkdtemp(prefix="gctl-caibox-"))
        self.beh(tests=["alphaCase", "bravoCase"])

    def beh(self, **kw):
        import json as _j
        self.b = {**getattr(self, "b", {}), **kw}
        (self.tmp / "beh.json").write_text(_j.dumps(self.b, ensure_ascii=False), encoding="utf-8")

    def cli(self, *args, patch=None, **env):
        e = {"CAI_BEH": str(self.tmp / "beh.json"), "CAI_LOG": str(self.tmp / "log"), "CAI_PID": str(_os_mod.getpid()), "LUMOS_KILL_TIMEOUT_FLOOR": "3", **env}
        return _cai_cli(self.root, self.fake, _CAI_PLAN, *args, env=e, patch=patch)

    def ask(self, points):
        r = self.cli("--template")
        assert r.returncode == 0, r.stderr
        return _cai_send(self.root, self.fake, {**points, "P0": "沒有"})

    def calls(self):
        import json as _j
        p = self.tmp / "log"
        out = [_j.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines()] if p.is_file() else []
        p.unlink(missing_ok=True)
        return out

    def got(self):
        """{換成的程式裡的比較: 結果}。"""
        return {v["code"].split("= ", 1)[1].rstrip(";"): v["result"] for v in _cai_state(self.root)["variants"]}


def t_choice_ai_merged_call():
    """[S11]、[S7]、[S14] 的一半:一次指令跑全部綁的測試——試連線、基準、每個換法各一次;跑過而且沒變的不再跑;存活只提示、回 0。"""
    b = _CaiBox(2)
    b.beh(rules=[{"when": "a1 >= b1", "fail": {"alphaCase": "Expected 0 but was 80"}}])
    b.ask({"P1": [_cai_swap(1)], "P2": [_cai_swap(2, visible="帳單金額")]})
    r = b.cli("--run")
    calls = b.calls()
    check("S11 兩個換法、綁兩支測試 → 叫 dotnet 4 次", len(calls) == 4, calls)
    check("S11 每次換都一起跑兩支", [c["terms"] for c in calls[1:]] == [["alphaCase", "bravoCase"]] * 3, calls)
    row = _load_lumos_module()._cs_lang_row("csharp-xunit")["run_env"]
    check("S11 每次跑都不跑分析器、不做效能剖析,關常駐編譯照舊;選擇點共用的那一列沒被改到", all(c["env"] == ["false", "0", "false"] for c in calls) and not {"RunAnalyzers", "DOTNET_TieredPGO"} & set(row), (calls, row))
    check("S8 一個被抓到、一個存活;有存活也回 0", b.got() == {"a1 >= b1": "caught", "a2 >= b2": "survived"} and r.returncode == 0, (b.got(), r.stdout + r.stderr))
    check("S12 存活的印出位置、換成什麼、差別與怎麼處置", all(x in r.stdout for x in (f"{_CS_MAIN}:8", "var k2 = a2 >= b2;", "帳單金額", "計劃綁的測試沒有發現", "--done")) and "a1 >= b1" not in r.stdout, r.stdout)
    check("S12 需求沒講的標出來", "需求沒講" in r.stdout, r.stdout)
    r = b.cli("--run")
    check("S10 沒有變 → 不再跑、還是印存活", r.returncode == 0 and b.calls() == [] and "a2 >= b2" in r.stdout, r.stdout)
    wt = subprocess.run(["git", "worktree", "list"], cwd=b.root, capture_output=True, text=True).stdout
    check("S10 跑完沒有留下工作樹、工作目錄的程式沒被動到", len(wt.splitlines()) == 1 and "a1 > b1" in (Path(b.root) / _CS_MAIN).read_text(encoding="utf-8"), wt)


def t_choice_ai_run_outcomes():
    """[S8]:編不過、逾時、沒有結果檔、少一支結果、換了之後連線被拒,各自分開,沒有一個算抓到。"""
    b = _CaiBox(5)
    b.beh(rules=[{"when": "a1 >= b1", "compile": True}, {"when": "a2 >= b2", "sleep": 30}, {"when": "a3 >= b3", "notrx": True},
                 {"when": "a4 >= b4", "lost": ["bravoCase"]}, {"when": "a5 >= b5", "fail": {"alphaCase": "Connection refused [::1]:27017"}}])
    b.ask({f"P{i}": [_cai_swap(i)] for i in range(1, 6)})
    r = b.cli("--run")
    check("S8 五種各自分開", b.got() == {"a1 >= b1": "compile", "a2 >= b2": "timeout", "a3 >= b3": "unclean", "a4 >= b4": "unclean", "a5 >= b5": "unclean"}, (b.got(), r.stdout + r.stderr))
    check("S15 沒有一個有結論 → 回 1", r.returncode == 1, r.stdout)
    check("S5 唯一的換法編不過的那一處,跑完點名沒查到", "沒查到 1 處" in r.stdout and "換法全部編不過" in r.stdout, r.stdout)


def t_choice_ai_red_baseline():
    """[S9]:原版就紅的測試不看——不然每個換法都會被當成抓到;全部都紅就講沒查成、一個換法都不跑。"""
    b = _CaiBox(1)
    b.beh(fail={"bravoCase": "Expected 1 but was 2"})
    b.ask({"P1": [_cai_swap(1)]})
    r = b.cli("--run")
    calls = b.calls()
    check("S9 原版紅的那支不跑也不看,判成存活", b.got() == {"a1 >= b1": "survived"} and calls[-1]["terms"] == ["alphaCase"], (b.got(), calls))
    check("S9 講哪一支、為什麼不看", "1 支不看(原版就是紅的):bravoCase" in r.stdout, r.stdout)
    b = _CaiBox(1)
    b.beh(fail=dict.fromkeys(("alphaCase", "bravoCase"), "Expected 1 but was 2"))
    b.ask({"P1": [_cai_swap(1)]})
    r = b.cli("--run")
    check("S9 全部都紅 → 沒查成,換法一個都沒跑", r.returncode == 1 and "原版沒有一支測試是綠的" in r.stdout and b.got() == {"a1 >= b1": "unrun"} and len(b.calls()) == 2, (b.got(), r.stdout))


def t_choice_ai_unsure_restore():
    """[S8]:檔案的修改時間寫不準時,存活不算數;還原不了就整個停。"""
    import types
    L = _load_lumos_module()
    m, state = L._choice_ai_module(), {"w": 0, "r": 0, "unsure": set()}
    tree = types.SimpleNamespace(path=tempfile.mkdtemp(prefix="gctl-cai-"))
    trees = types.SimpleNamespace(live={"cs": (tree, state)})
    olds = {k: getattr(L, k) for k in ("_cai_swap_in", "_kill_revert")}
    try:
        def go(result, unsure, back="ok"):
            state["unsure"] = set(unsure)
            L._cai_swap_in, L._kill_revert = (lambda *_a: ("Vm.cs", "")), (lambda *_a: back)
            g = types.SimpleNamespace(gkey=("cs",), m=m, notes=[], swap=lambda _left: result)
            return L._cai_try({"file": "Vm.cs"}, "", [g], trees, lambda: 9.0)
        check("S8 時間準 → 存活照算", go(m.SURVIVED, ()) == [m.SURVIVED], "")
        check("S8 時間不準 → 存活改成沒跑乾淨,被抓到照算", (go(m.SURVIVED, ("Vm.cs",)), go(m.CAUGHT, ("Vm.cs",))) == ([m.UNCLEAN], [m.CAUGHT]), "")
        try:
            go(m.SURVIVED, (), back=None)
            stopped = False
        except OSError:
            stopped = True
        check("S8 還原不了 → 丟出來,後面不跑", stopped, "")
    finally:
        for k, v in olds.items():
            setattr(L, k, v)


def t_choice_ai_no_database():
    """[S9]:連不到資料庫的測試檔只試一支、講幾支沒試,之後的指令都不帶;名字被它們包含的綠測試也不帶;全部連不到就講沒查成。"""
    db = "using Xunit;\npublic class DbTests\n{\n" + "".join(f"    [Fact]\n    public void {n}() {{ }}\n" for n in ("dbOne", "dbTwo", "alphaCaseDb")) + "}\n"
    clauses = _CK_CLAUSES + "".join(f"- [S{i}] 當存檔時,系統 應 寫進資料庫 [test:{n}]\n" for i, n in ((3, "dbOne"), (4, "dbTwo"), (5, "alphaCaseDb")))
    b = _CaiBox(1, base={"src/App.Tests/DbTests.cs": db}, clauses=clauses)
    msg = "System.TimeoutException : A timeout occurred after 30000ms selecting a server using CompositeServerSelector"
    b.beh(tests=["alphaCase", "bravoCase", "dbOne", "dbTwo", "alphaCaseDb"], fail=dict.fromkeys(("dbOne", "dbTwo", "alphaCaseDb"), msg))
    b.ask({"P1": [_cai_swap(1)]})
    r = b.cli("--run")
    calls = b.calls()
    check("S9 每支測試檔只試一支", len(calls[0]["terms"]) == 2, calls)
    check("S9 講連不到、同檔幾支沒試", "連不到外部服務" in r.stdout and "其他 2 支沒試" in r.stdout, r.stdout)
    check("S9 換的時候只跑不連資料庫、名字也不會把它們帶進來的那一支", calls[-1]["terms"] == ["bravoCase"] and calls[-1]["ran"] == ["bravoCase"], calls)
    check("S9 判成存活、不是被抓到", b.got() == {"a1 >= b1": "survived"} and r.returncode == 0, (b.got(), r.stdout))
    b.beh(fail=dict.fromkeys(b.b["tests"], msg))
    _cai_commit(b.root, {"src/App.Tests/VmTests.cs": _CS_TEST_SRC + "// 動一下\n"})
    r = b.cli("--run")
    check("S9 全部連不到 → 講沒辦法查、不改原本的結果、一個換法都不跑", "全部連不到外部服務" in r.stdout and len(b.calls()) == 1 and b.got() == {"a1 >= b1": "survived"}, r.stdout)


def t_choice_ai_resume():
    """[S10]:時間到就停、講沒跑到幾個;再跑只跑沒結論的。沒跑過的先。"""
    b = _CaiBox(4)
    b.beh(rules=[{"when": "a3 >= b3", "sleep": 100}])      # 第 3 個一定跑到時間到為止,不看機器快慢
    b.ask({f"P{i}": [_cai_swap(i)] for i in range(1, 5)})
    r = b.cli("--run", "--max-seconds", "30", LUMOS_KILL_TIMEOUT_FLOOR="90")
    b.calls()
    check("S10 時間到 → 前兩個有結論、後兩個沒跑到,講幾個與為什麼", list(b.got().values()) == ["survived", "survived", "unrun", "unrun"] and "沒跑到 2 個" in r.stdout and "時間到了" in r.stdout,
          (b.got(), r.stdout))
    b.beh(rules=[])
    r = b.cli("--run")
    again = b.calls()
    check("S10 再跑一次只補沒結論的,全部有結論", len(again) == 4 and set(b.got().values()) == {"survived"}, (again, r.stdout))


def t_choice_ai_signal_cleanup():
    """[S10]:跑到一半收到終止訊號 → 前面的結果留著、程式還原、工作樹收掉。"""
    b = _CaiBox(3)
    b.beh(rules=[{"when": "a3 >= b3", "signal": True, "sleep": 50}])
    b.ask({f"P{i}": [_cai_swap(i)] for i in range(1, 4)})
    t0 = _time_slow.monotonic()
    r = b.cli("--run", LUMOS_KILL_TIMEOUT_FLOOR="90")
    # wall-ok 逾時 正常10 壞了60:第三個換法的測試睡 50 秒,沒被訊號停住就會等到它睡醒
    check("S10 收到訊號就停,不等測試跑完", _time_slow.monotonic() - t0 < 35 and "被中斷" in r.stdout, r.stdout + r.stderr)
    check("S10 前兩個的結果在檔裡、第三個記沒跑到", b.got() == {"a1 >= b1": "survived", "a2 >= b2": "survived", "a3 >= b3": "unrun"}, b.got())
    wt = subprocess.run(["git", "worktree", "list"], cwd=b.root, capture_output=True, text=True).stdout
    check("S10 沒有留下工作樹", len(wt.splitlines()) == 1, wt)


def t_choice_ai_rerun_done():
    """[S20]、[S13]:補一支測試、正式碼別處也改了,不重出材料直接跑 → 重跑、自動記補了測試;手動處置與統計。"""
    b = _CaiBox(8)
    b.ask({"P1": [_cai_swap(1)], "P2": [_cai_swap(2)], **{f"P{i}": "看不出差別" for i in range(3, 9)}})
    b.cli("--run")
    b.calls()
    ids = {v["code"].split("= ", 1)[1].rstrip(";"): v["id"] for v in _cai_state(b.root)["variants"]}
    r = b.cli("--done", ids["a2 >= b2"], "--as", "skip", "--note", "兩邊一樣")
    check("S13 處置記得下", r.returncode == 0, r.stderr)
    for args in (("--done", "a-00000000", "--as", "skip", "--note", "x"), ("--done", ids["a1 >= b1"], "--as", "skip"), ("--done", ids["a1 >= b1"], "--as", "nope", "--note", "x")):
        check(f"S13 編號不對、沒寫理由、種類不對都擋下 {args[1:]}", b.cli(*args).returncode == 2, args)
    src = _cs_cmp(8)[0].replace("a8 > b8", "a8 > c8")
    b.beh(rules=[{"when": "a1 >= b1", "fail": {"alphaCase": "Expected 0 but was 80"}}])
    _cai_commit(b.root, {_CS_MAIN: src, "src/App.Tests/VmTests.cs": _CS_TEST_SRC + "// 補了斷言\n"})
    r = b.cli("--run")
    d = {v["id"]: v for v in _cai_state(b.root)["variants"]}
    check("S20 測試檔變了 → 重跑、變成被抓到、自動記補了測試", d[ids["a1 >= b1"]]["result"] == "caught" and (d[ids["a1 >= b1"]]["done"] or {}).get("as") == "test", (d, r.stdout + r.stderr))
    r = b.cli("--stats")
    check("S13 用法:--stats 不用帶計劃,帶了也行", r.returncode == 0 and "提示 2 個、處置 2 個(補測試 1、改程式 0、不用管 1);真漏洞 1 個" in r.stdout, r.stdout + r.stderr)


def t_choice_ai_single_runner():
    """[S21]:已經有一個在跑 → 第二個不跑並講明;前一個被強制砍掉之後跑得起來。"""
    b = _CaiBox(1)
    b.ask({"P1": [_cai_swap(1)]})
    lock = Path(b.root) / ".lumos" / "note-audit" / "choice-ai" / "run.lock"
    p = subprocess.Popen([sys.executable, "-c", "import fcntl,sys,time\nf=open(sys.argv[1],'a')\nfcntl.flock(f,fcntl.LOCK_EX)\nprint('ok',flush=True)\ntime.sleep(120)", str(lock)],
                         stdout=subprocess.PIPE, text=True)
    try:
        p.stdout.readline()
        r = b.cli("--run")
        check("S21 有人在跑 → 回 2、講明、一次測試都沒叫", r.returncode == 2 and "已經有一個 choice-ai 在跑" in r.stderr and b.calls() == [], r.stderr)
    finally:
        p.kill()
        p.wait()
        p.stdout.close()
    r = b.cli("--run")
    check("S21 前一個被砍掉 → 跑得起來", r.returncode == 0 and b.got() == {"a1 >= b1": "survived"}, r.stdout + r.stderr)


# ── 推送前那一行 ──
def _cai_pushed(b, patch=None):
    """推送前那一道跑一次 → (擋下幾件, 全部輸出, AI 那幾行)。"""
    got, out, _err, _f = _cs_run(b.root, b.fake, lambda m: m._choice_push_round(Path(b.root), "main..HEAD"), patch=patch)
    return len(got), out, [ln for ln in out.splitlines() if "AI 想的換法" in ln]


def t_choice_ai_push_never_blocks():
    """[S14]、[S6]:有存活時只多一行,擋不擋跟沒有這份時一樣;AI 說不用換,機械那份的輸出一字不差。"""
    b = _CaiBox(4)
    none = _cai_pushed(b, patch={"_cai_push": lambda _run: None})
    b.beh(rules=[{"when": "a1 >= b1", "fail": {"alphaCase": "Expected 0 but was 80"}}])
    b.ask({**{f"P{i}": [_cai_swap(i)] for i in range(1, 4)}, "P4": "看不出差別"})
    b.cli("--run")
    n, out, mine = _cai_pushed(b)
    check("S14 只多一行、寫存活幾個", len(mine) == 1 and "有結論 3 個、存活 2 個(處置過 0 個)、編不過 0 個、沒結論 0 個、重複 0 個、沒查到 0 處" in mine[0], mine)
    check("S14、S6 擋不擋與機械那份的輸出一字不差", n == none[0] and [ln for ln in out.splitlines() if ln not in mine] == none[1].splitlines(), (n, none[0], out[-600:], none[1][-600:]))


def t_choice_ai_not_checked():
    """[S15]:沒出過、沒收到、讀不懂、全部逾時、配套檔缺了都印沒查成與原因;都說不用換算查過;新改的沒問要講。"""
    b = _CaiBox(2)

    def one(name, *want, no=None):      # 推送前那一道一次要好幾秒,一個檢查只跑一次
        got = (_cai_pushed(b)[2] or [""])[0]
        check(name, all(w in got for w in want) and (no is None or no not in got), got)
    one("S15 沒出過材料", "沒查成(沒出過材料)")
    b.cli("--template")
    one("S15 出了沒收到", "沒查成(材料出了,沒收到答案)")
    r = b.cli("--run")
    check("S15 沒收到就跑 → 回 1、講沒查成", r.returncode == 1 and "沒查成" in r.stdout, r.stdout)
    _cai_send(b.root, b.fake, {"P1": "看不出差別", "P2": "看不出差別", "P0": "沒有"})
    one("S15 都說不用換 → 查過,不是沒查成", "查過,沒有要另外跑的(不用換 3 處、重複 0 個)、沒查到 0 處")
    good = (Path(b.root) / _CAI_STATE).read_text(encoding="utf-8")
    (Path(b.root) / _CAI_STATE).write_text("{", encoding="utf-8")
    one("S15 狀態檔讀不懂", "沒查成(", "讀不懂")
    (Path(b.root) / _CAI_STATE).write_text(good, encoding="utf-8")

    def gone():
        raise ValueError("缺檔")
    n, _out, mine = _cai_pushed(b, patch={"_choice_ai_module": gone})
    check("S15 配套檔缺了 → 沒查成,推送照判", len(mine) == 1 and "沒查成(choice_ai.py 載入不了" in mine[0], mine)

    def boom(*_a):
        raise RuntimeError("壞了")
    n2, _out, mine = _cai_pushed(b, patch={"_cai_push_text": boom})
    check("S15 自己出錯 → 算不出來,不影響擋不擋", len(mine) == 1 and "算不出來" in mine[0] and n2 == n, mine)
    b = _CaiBox(2)
    b.beh(rules=[{"when": ">=", "sleep": 30}])
    b.ask({f"P{i}": [_cai_swap(i)] for i in (1, 2)})
    b.cli("--run")
    one("S15 全部逾時 → 沒查成,不印存活 0 個", "沒查成(2 個逾時)", no="存活")


def t_choice_ai_push_reuses_scan():
    """[S14]:推送前那一行沿用那一輪算過的改動清單,不再算一次(重算要叫約一百次 git);印的字跟自己重算時一字不差。"""
    b = _CaiBox(2, change={"src/App/Cut.cs": "class Cut\n{\n    int A;\n}\n"}, base={"src/App/Cut.cs": "class Cut\n{\n    int A;\n    int Gone;\n}\n"})
    b.ask({"P1": [_cai_swap(1)], "P2": "看不出差別"})
    b.cli("--run")
    seen, L = {"n": 0, "on": False}, _load_lumos_inproc()
    real = {k: getattr(L, k) for k in ("_cai_push", "_choice_changed", "_vendored_range_states", "_cai_code")}

    def push(run):
        seen["on"] = True
        try:
            return real["_cai_push"](run)
        finally:
            seen["on"] = False

    def counted(k):
        def f(*a, **kw):
            seen["n"] += seen["on"]
            return real[k](*a, **kw)
        return f
    watch = {"_cai_push": push, **{k: counted(k) for k in ("_choice_changed", "_vendored_range_states")}}
    fast = _cai_pushed(b, patch=watch)
    check("S14 那一行印得出來,而且沒有重算改動清單", len(fast[2]) == 1 and "有結論 1 個" in fast[2][0] and seen["n"] == 0, (seen["n"], fast[2]))
    slow = _cai_pushed(b, patch={**watch, "_cai_code": lambda rr, base, head, *_a: real["_cai_code"](rr, base, head)})
    check("S14 ★對照★ 不給快取就會重算,數得到", seen["n"] > 0, seen["n"])
    check("S14 沿用跟重算,全部輸出一字不差", fast[:2] == slow[:2], (fast[1][-600:], slow[1][-600:]))
    # 存的那份少了這次的語言:不能拿來用(那種語言的檔會整個不見);多了別的語言:濾出來用,不重算
    git = lambda *a: subprocess.run(["git", *a], cwd=b.root, capture_output=True, text=True, check=True).stdout.strip()      # noqa: E731
    base, head, rr = git("rev-parse", "main"), git("rev-parse", "HEAD"), Path(b.root)
    fresh, rng, cs = L._cai_code(rr, base, head), f"{base}..{head}", ("csharp",)
    one = {("changed", rng, head, ("kotlin",)): (({}, [], []), {})}
    check("S14 存的那份沒有這次的語言 → 重算,檔沒有不見", _CS_MAIN in fresh[0] and L._cai_code(rr, base, head, one, cs) == fresh, list(fresh[0]))
    other = {("changed", f"{head}..{head}", head, cs): (({}, [], []), {}), ("changed", rng, base, cs): (({}, [], []), {})}
    check("S14 存的是別段範圍或別的版本 → 重算", L._cai_code(rr, base, head, dict(other), cs) == fresh, list(other))
    more, both = dict(other), ("kotlin", "csharp")      # 前面擺著別段範圍的,也要找得到對的那一份
    L._choice_changed_cached(rr, rng, head, cache=more, langs=both, info={}, bad_names_ok=True)
    seen.update(n=0, on=True)
    L._choice_changed = counted("_choice_changed")
    try:
        check("S14 存的那份語言比較多 → 濾出來用,結果一樣、不重算", L._cai_code(rr, base, head, more, cs) == fresh and seen["n"] == 0, seen["n"])
    finally:
        L._choice_changed = real["_choice_changed"]


def t_choice_ai_push_langs():
    """[S14]:推送前沿用算過的改動清單時,只留這次要的語言;那份含有別種語言(Swift)的不拿來用,不然改副檔名又只動匯入的檔會不見。"""
    body = "import Foundation\n" + "".join(f"let a{i} = {i}\n" for i in range(30))
    cut, bad = {"src/App/Cut.cs": "class Cut\n{\n", "src/App/Cut.kt": "val a = 1\n"}, {"src/App/Bad.cs": b"// \xff\xfe\n"}      # 只刪了行的兩種語言各一支;編碼壞掉算讀不了的只有 C#,Kotlin 本來就照讀
    root = _cs_repo({"src/App/A.cs": "class A { int X; }\n", "src/App/K.kt": "val k = 1\n", "src/App/Ren.kt": body.replace("Foundation", "kotlin.math.abs"), **cut, **bad},
                    config=_CS_CFG, base={"src/App/Ren.swift": body, **{f: t + "// gone\n" for f, t in cut.items()}})
    git = lambda *a: subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=True).stdout.strip()      # noqa: E731
    git("rm", "-q", "src/App/Ren.swift")
    git("commit", "-q", "--amend", "--no-edit")
    L, rr, base, head, cs, kt = _load_lumos_inproc(), Path(root), git("rev-parse", "main"), git("rev-parse", "HEAD"), ("csharp",), ("kotlin",)
    rng = f"{base}..{head}"

    def warm(langs):
        cache = {}
        L._choice_changed_cached(rr, rng, head, cache=cache, langs=langs, info={}, bad_names_ok=True)
        return cache
    check("S14 前提:git 認得出這是改名", "Ren.swift" in git("diff", "-M", "--name-status", rng) and "R0" in git("diff", "-M", "--name-status", rng), git("diff", "-M", "--name-status", rng))
    only = {x: L._cai_code(rr, base, head, None, x) for x in (cs, kt)}
    check("S14 自己重算:兩種語言各只有自己的檔,只刪了行的在、讀不了的另外列", sorted(only[cs][0]) == ["src/App/A.cs", "src/App/Cut.cs"] and sorted(only[kt][0]) == ["src/App/Cut.kt", "src/App/K.kt", "src/App/Ren.kt"]
          and [list(only[x][2]) for x in (cs, kt)] == [["src/App/Bad.cs"], []], {k: (list(v[0]), v[2]) for k, v in only.items()})
    both = warm(("kotlin", "csharp"))
    check("S14 存的那份兩種都有 → 只留這次要的那種,只刪了行的與讀不了的也一樣", L._cai_code(rr, base, head, dict(both), cs) == only[cs] and L._cai_code(rr, base, head, dict(both), kt) == only[kt], "")
    swift = warm(("swift", "kotlin", "csharp"))
    check("S14 存的那份含 Swift → 不拿來用,改副檔名的那支檔還在", L._cai_code(rr, base, head, swift, kt) == only[kt], list(L._cai_code(rr, base, head, swift, kt)[0]))
    for langs in (("kotlin", "swift"), ("swift", "kotlin", "csharp")):      # 推送前那一輪會先算含 Swift 的,再濾出只有 Kotlin 的存起來:名字看不出來,內容一樣少一支
        cut = warm(langs)
        L._choice_changed_subset(cut, rng, head, langs, kt)
        check("S14 從含 Swift 的那份濾出來的 → 也不拿來用", ("changed", rng, head, kt) in cut and L._cai_code(rr, base, head, cut, kt) == only[kt], (langs, list(L._cai_code(rr, base, head, cut, kt)[0])))


def t_choice_ai_cs_tip_order():
    """[S27]:C# 的提示照檔案與行排,不看 AI 說的差別、需求有沒有講、風險字;Kotlin 照舊;兩種都有就輪流列。畫面講照什麼排。"""
    import contextlib
    import io
    L, m = _load_lumos_module(), _cai()

    def v(f, i, **kw):
        return {"id": f"{f[0]}{i}", "file": f, "start": i, "result": "survived", "visible": "", "said": False, "situation": "", "alt": "", "code": "", "anchor": {"old": []}, **kw}
    best = {"visible": "金額", "said": True, "alt": "退款給客人"}
    cs = [v("B.cs", 1, **best), v("A.cs", 9, **best), v("A.cs", 2), v("A.cs", 5, visible="金額")]
    kt = [v("Z.kt", 1), v("Z.kt", 2, **best), v("Y.kt", 3, visible="金額")]
    ids = lambda vs: [x["id"] for x in L._cai_tips(m, vs)]      # noqa: E731
    check("S27 前提:那一筆碰得到風險字", L._cai_risky(cs[0]) and not L._cai_risky(cs[2]), "")
    check("S27 C# 照檔案與行", ids(cs) == ["A2", "A5", "A9", "B1"], ids(cs))
    check("S27 Kotlin 照舊:需求有講、看得出、其他", ids(kt) == ["Z2", "Y3", "Z1"], ids(kt))
    check("S27 兩種都有 → 輪流列,各照各的", ids(cs + kt) == ids(kt + cs) == ["Z2", "A2", "Y3", "A5", "Z1", "A9", "B1"], ids(cs + kt))
    check("S27 C# 處置過的、沒存活的照樣不列", ids([v("A.cs", 1, done={"as": "skip"}), v("A.cs", 2, result="caught"), v("A.cs", 3)]) == ["A3"], "")
    say = {k: L._cai_order_words(x) for k, x in {"cs": cs, "kt": kt, "both": cs + kt, "one": cs[:1]}.items()}
    check("S27 C# 那句講照檔案與行、AI 排的沒有比隨機好", "C# 照檔案與行" in say["cs"] and "沒有比隨機抽好" in say["cs"] and "Kotlin" not in say["cs"] and "輪流" not in say["cs"], say["cs"])
    check("S27 Kotlin 那句講照 AI 說的差別,不提 C#", "Kotlin 照" in say["kt"] and "C#" not in say["kt"] and "輪流" not in say["kt"], say["kt"])
    check("S27 兩種都有 → 兩句都在、講輪流列;只有一個就不講", "C# 照檔案與行" in say["both"] and "Kotlin 照" in say["both"] and "輪流" in say["both"] and say["one"] == "", say)
    b = _CaiBox(3)
    b.ask({"P1": [_cai_swap(1)], "P2": [_cai_swap(2)], "P3": [_cai_swap(3, visible="帳單金額", need="滿 1000 免運")]})
    r = b.cli("--run")
    at = [r.stdout.find(f"a{i} >= b{i}") for i in (1, 2, 3)]
    check("S27 真的跑一次:三個存活照行印,那句話印在前面", -1 < r.stdout.find("先後:C# 照檔案與行") < at[0] < at[1] < at[2], r.stdout)
    lines = {"Z.kt": [f"val k{i} = a{i} > b{i}" for i in range(1, 13)]}
    two = [{**v("Z.kt", i, **(best if i == 9 else {})), "place": "", "anchor": m.anchor(lines["Z.kt"], i, i), "dup": "", "done": None, "shown": None, "need": "", "now": "", "stamp": L._cai_stamps(m, lines, "?")["Z.kt"]} for i in (2, 9)]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        L._cai_report("x.md", m, {"asks": [{"got": [1], "points": {}, "parts": [], "base": "x", "head": "y", "code": ""}], "places": [], "variants": two, "runs": []}, lines, L._CaiSweep(None, None, "", m, None, 0), (0, 0, 0), False, 1.0)
    out = out.getvalue()
    check("S27 只有 Kotlin 的也印那句,在清單前面;先後照舊", -1 < out.find("先後:Kotlin 照") < out.find("Z.kt:9") < out.find("Z.kt:2") and "C#" not in out, out)
    lines = {"B.cs": [f"var k{i} = a{i} > b{i};" for i in range(1, 13)]}
    many = [{**v("B.cs", i, **(best if i == 12 else {})), "anchor": m.anchor(lines["B.cs"], i, i), "dup": "", "done": None, "shown": None} for i in range(1, 13)]
    doc = {"variants": many, "runs": []}
    L._cai_finish(m, doc, L._CaiSweep(None, None, "", m, None, 0), lines, False, 1.0)
    got = [x["start"] for x in doc["variants"] if x["shown"]]
    check("S27 超過十個 → 記成提示過的也照檔案與行:前十行", got == list(range(1, 11)), got)


def t_choice_ai_push_switch():
    """[S16]:關掉時推送前印關掉了;寫錯照開並提醒。"""
    b = _CaiBox(1, config={**_CAI_RUN_CFG, "choice_ai": {"gate": "off"}})
    got = _cai_pushed(b)[2]
    check("S16 關掉 → 一行講關掉了", got == ["[spec-gate 推送前] AI 想的換法:專案設定關掉了"], got)
    b = _CaiBox(1, config={**_CAI_RUN_CFG, "choice_ai": {"gate": "offf"}})
    got = _cai_pushed(b)[2]
    check("S16 寫錯 → 提醒而且照開", len(got) == 2 and "只認 on 或 off" in got[0] and "沒查成" in got[1], got)


def t_choice_ai_skip_not_trusted():
    """[S6]:AI 說那一行不用換 → choice-kill 照跑那一行,印的結果跟沒有這份答案時一樣。"""
    def kill(ask):
        b = _CaiBox(2)
        b.beh(rules=[{"when": "a1 >= b1", "fail": {"alphaCase": "Expected 0 but was 80"}}])
        if ask:
            b.ask({"P1": "看不出差別", "P2": "看不出差別"})
        rc, out, err, _f = _cs_run(b.root, b.fake, lambda m: m.cmd_choice_kill(m.Env(Path(b.root) / _KSP_V), diff="main..HEAD"),
                                   env={"CAI_BEH": str(b.tmp / "beh.json"), "CAI_LOG": str(b.tmp / "log"), "LUMOS_KILL_TIMEOUT_FLOOR": "3"})
        return rc, [ln for ln in out.splitlines() if f"{_CS_MAIN}:" in ln], err
    with_ans, without = kill(True), kill(False)
    check("S6 說不用換也照跑,兩行的結果與沒有答案時一樣", with_ans[:2] == without[:2] and sum("殺掉" in x for x in with_ans[1]) == 1 and sum("存活" in x for x in with_ans[1]) >= 1, (with_ans, without))


def _cai_group(L, rdir, files, rc=0, to=False):
    """一個 Kotlin 平台組,測試指令換成「把這幾份結果檔寫進去」→ 跑一次的結果與它記的話。"""
    g = L._CaiGroup.__new__(L._CaiGroup)
    g.m, g.row, g.rdir, g.run_dir, g.notes, g.prof = L._choice_ai_module(), None, str(rdir), str(rdir), [], "android-kotlin"

    def run(*_a, **_k):
        rdir.mkdir(exist_ok=True)      # 跑之前會先把舊的結果資料夾刪掉
        for n, t in files.items():
            (rdir / n).write_text(t, encoding="utf-8")
        return rc, "", 1.0, to
    old, L._kill_run = L._kill_run, run
    try:
        return g._one("x", ["alphaCase"], 9.0), g.notes
    finally:
        L._kill_run = old


def t_choice_ai_junit_half():
    """[S8]:Kotlin 結果檔只寫了一半、讀不懂、指令卻回報失敗——都不丟例外、不算存活。"""
    L = _load_lumos_module()
    good = '<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase classname="T" name="alphaCase" time="0"/></testsuite>'

    def one(files, **kw):
        return _cai_group(L, Path(tempfile.mkdtemp(prefix="gctl-cai-")), files, **kw)
    (got, to, comp, odd, _el), notes = one({"TEST-T.xml": good})
    check("S8 ★對照★ 好的結果檔 → 過了", got == {"alphaCase": ("passed", "")} and not (to or comp or odd) and notes == [], (got, notes))
    (got, to, comp, odd, _el), notes = one({"TEST-T.xml": good[:60]}, to=True)
    check("S8 逾時留下半截檔 → 當成沒有結果、講讀不出來", got == {} and to and any("讀不出來" in x for x in notes), (got, notes))
    (got, to, comp, odd, _el), notes = one({"TEST-A.xml": good, "TEST-Z.xml": good[:60]})
    check("S8 一份好的、一份半截 → 好的那份也不算通過,講讀不出來", got == {} and any("讀不出來" in x for x in notes), (got, notes))
    (got, to, comp, odd, _el), notes = one({"TEST-T.xml": good}, rc=1)
    check("S8 都過、指令卻回報失敗 → 標成不對勁", odd is True and got["alphaCase"][0] == "passed", (got, odd))
    fail = good.replace('failures="0"', 'failures="1"').replace("/></testsuite>", '><failure message="Expected 1">Expected 1</failure></testcase></testsuite>')
    (got, to, comp, odd, _el), notes = one({"TEST-T.xml": fail}, rc=1)
    check("S8 有測試失敗 → 是失敗,不標不對勁,訊息留著", got["alphaCase"][0] == "failed" and "Expected 1" in got["alphaCase"][1] and not odd, (got, odd))


def t_choice_ai_crashed_host():
    """[S8]:換了之後測試主機當掉(結果都過、指令回報失敗)不算存活;原版就這樣則講沒查成。"""
    b = _CaiBox(1)
    b.beh(rules=[{"when": "a1 >= b1", "rc": 1}])
    b.ask({"P1": [_cai_swap(1)]})
    r = b.cli("--run")
    check("S8 主機當掉 → 沒跑乾淨", b.got() == {"a1 >= b1": "unclean"} and r.returncode == 1, (b.got(), r.stdout))
    b.beh(rc=1)
    r = b.cli("--run")
    check("S8 原版就這樣 → 講原因、不跑換法", "指令回報失敗" in r.stdout and b.got()["a1 >= b1"] != "survived", r.stdout)


def t_choice_ai_stale_results():
    """[S15]、[S20]:跑完之後測試或正式碼改過、沒重跑,推送前那一行不能拿舊結果說守住了;被抓到前逾時過一次也照樣記補了測試。"""
    b = _CaiBox(8)
    b.beh(rules=[{"when": "a2 >= b2", "fail": {"alphaCase": "Expected 0 but was 80"}}])
    b.ask({"P1": [_cai_swap(1)], "P2": [_cai_swap(2)], **{f"P{i}": "看不出差別" for i in range(3, 9)}})
    b.cli("--run")
    check("S15 ★對照★ 剛跑完 → 有結論", "有結論 2 個、存活 1 個" in _cai_pushed(b)[2][0], "")
    _cai_commit(b.root, {"src/App.Tests/VmTests.cs": _CS_TEST_SRC + "// 放寬了斷言\n"})
    line = _cai_pushed(b)[2][0]
    check("S15 測試改過、沒重跑 → 沒查成,講改過之後沒重跑、怎麼補", "沒查成(" in line and "改過之後沒重跑 2 個" in line and "--run" in line and "存活" not in line, line)
    b.beh(rules=[{"when": "a1 >= b1", "sleep": 30}])
    b.cli("--run")
    check("S20 重跑時逾時 → 記逾時", b.got()["a1 >= b1"] == "timeout", b.got())
    b.beh(rules=[{"when": "a1 >= b1", "fail": {"alphaCase": "Expected 0 but was 80"}}])
    b.cli("--run")
    v = _cai_state(b.root)["variants"][0]
    check("S20 逾時過一次、再跑被抓到 → 還是記補了測試", v["result"] == "caught" and (v["done"] or {}).get("as") == "test", v)
    _cai_commit(b.root, {_CS_MAIN: _cs_cmp(8)[0].replace("a8 > b8", "a8 > c8")})
    line = _cai_pushed(b)[2][0]
    check("S15 正式碼別處改過、沒重跑 → 也講", "改過之後沒重跑 2 個" in line, line)


def t_choice_ai_unreadable_files():
    """[S15]:改到的檔讀不了(不是 UTF-8)要講明,不能說成這次沒改到。"""
    odd = "src/App/Old.cs"
    for name, n in (("只有那一支", 0), ("混著好的檔", 1)):
        root, fake = _cai_repo(1)
        if not n:
            subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=root, capture_output=True, check=True)
        (Path(root) / odd).write_bytes("class Old { /* 舊的 */ int A; }\n".encode("big5"))
        subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True, check=True)
        subprocess.run(["git", "commit", "-qm", "big5"], cwd=root, capture_output=True, check=True)
        r = _cai_cli(root, fake, _CAI_PLAN, "--template")
        check(f"S15 {name} → 點名那支檔與原因", odd in r.stdout + r.stderr and "UTF-8" in r.stdout + r.stderr and r.returncode == (0 if n else 1), (r.returncode, r.stdout[-300:], r.stderr))
        check(f"S15 {name} → 不說沒有改到", "沒有改到" not in r.stdout, r.stdout[-300:])
    line = _cai_push_line(root, fake)
    check("S15 推送前那一行也講有幾支讀不了", "1 支檔讀不了" in line, line)


def _cai_push_line(root, fake):
    out = _cs_run(root, fake, lambda m: m._choice_push_round(Path(root), "main..HEAD"))[1]
    return next((ln for ln in out.splitlines() if "AI 想的換法" in ln), "")


def t_choice_ai_odd_answers():
    """[S2]、[S5]:答案夾代用字元只退那一筆、其他照收;兩處交同一個換法,兩處都算答過。"""
    root, fake = _cai_repo(3)
    _cai_cli(root, fake, _CAI_PLAN, "--template")
    r = _cai_send(root, fake, {}, raw='{"points":[{"id":"P1","decisions":[%s]},{"id":"P2","decisions":[%s]}]}' % (_cai_json(_cai_swap(1, situation="@@")).replace("@@", "\\ud800"), _cai_json(_cai_swap(2))))
    check("S2 代用字元那一筆退回、另一筆照收", r.returncode == 1 and "P1 的第 1 筆" in r.stdout and [v["code"].split()[1] for v in _cai_state(root)["variants"]] == ["k2"], r.stdout + r.stderr)
    root, fake = _cai_repo(3)
    _cai_cli(root, fake, _CAI_PLAN, "--template")
    r = _cai_send(root, fake, {"P1": [_cai_swap(1)], "P2": [_cai_swap(1)], "P3": [_cai_swap(3)], "P0": "沒有"})
    check("S5 兩處交同一個換法 → 只留一個、兩處都算答過", len(_cai_state(root)["variants"]) == 2 and "沒查到" not in r.stdout, r.stdout + r.stderr)
    r = _cai_cli(root, fake, _CAI_PLAN, "--done", "a-00000000", "--as", "skip", "--note", "x\udc80")
    check("S13 理由夾代用字元 → 擋下,不丟例外", r.returncode == 2 and "看不見" in r.stderr, r.stderr)


def _cai_json(x):
    import json as _j
    return _j.dumps(x, ensure_ascii=False)


def t_choice_ai_narrow_scope():
    """[S4]:指定小範圍重出材料,範圍外跑過的結果留著;之後不指定就回到預設範圍,不會一直沿用。"""
    b = _CaiBox(2)
    b.ask({"P1": [_cai_swap(1)], "P2": [_cai_swap(2)]})
    _cai_commit(b.root, {"src/App/New.cs": "class New\n{\n    int A;\n}\n"})
    base = subprocess.run(["git", "rev-parse", "main", "HEAD~1"], cwd=b.root, capture_output=True, text=True).stdout.split()
    r = b.cli("--template", "--diff", "HEAD~1..HEAD")
    d = _cai_state(b.root)
    check("S4 小範圍重出 → 範圍外的換法與地方都還在", len(d["variants"]) == 2 and len(d["places"]) == 3 and d["asks"][-1]["base"] == base[1], (r.stdout[-200:] + r.stderr, len(d["variants"]), d["asks"][-1]["base"]))
    _cai_commit(b.root, {"src/App/New.cs": "class New\n{\n    int A;\n    int B;\n}\n"})
    b.cli("--template")
    d = _cai_state(b.root)
    check("S4 之後不帶 --diff → 回到預設範圍", d["asks"][-1]["base"] == base[0] and d["asks"][-1]["explicit"] is False, d["asks"][-1])


def t_choice_ai_pending_after_redo():
    """[S5]:還有一份沒收到就先補問 → 那一份還是列成沒收到,不會從帳上消失。"""
    root, fake = _cai_repo(14)
    _cai_cli(root, fake, _CAI_PLAN, "--template")
    first = _cai_state(root)["asks"][0]["list"]
    _cai_send(root, fake, {f"P{i}": [_cai_swap(i)] for i in range(1, 12)})
    _cai_cli(root, fake, _CAI_PLAN, "--template", "--redo")
    r = _cai_send(root, fake, {"P1": "看不出差別"})
    check("S5 補問收下後,仍講原本第 2 份沒收到、是哪一份清單", "還沒收到的:" in r.stdout and f"第 2 份(清單 {first})" in r.stdout, r.stdout + r.stderr)
    line = _cai_push_line(root, fake)
    check("S5 推送前那一行也講還有 1 份沒收到,不說是新改的", "還有 1 份沒收到" in line and "新改的" not in line, line)
    r = _cai_send(root, fake, {"P13": [_cai_swap(13)], "P14": [_cai_swap(14)], "P0": "沒有"}, lid=first, part=2)
    check("S5 收到之後就不列了", "還沒收到的" not in r.stdout and "收下 3 筆" in r.stdout, r.stdout + r.stderr)


def t_choice_ai_nothing_usable():
    """[S15]:答案全部被退、或收下的換法都對不上現在的程式 → 講沒查成,--run 也回 1。"""
    b = _CaiBox(2)
    b.cli("--template")
    _cai_send(b.root, b.fake, {"P1": [_cai_swap(1, ">")], "P2": [_cai_swap(2, ">")]})
    r = b.cli("--run")
    line = _cai_pushed(b)[2][0]
    check("S15 全部被退 → --run 回 1、推送前講沒查成", r.returncode == 1 and "沒查成(" in line and "查過" not in line, (r.returncode, r.stdout, line))
    b = _CaiBox(2)
    b.ask({"P1": [_cai_swap(1)], "P2": "看不出差別"})
    _cai_commit(b.root, {_CS_MAIN: _cs_cmp(2)[0].replace("a1 > b1", "a1 > c1")})
    line = _cai_pushed(b)[2][0]
    check("S15 收下的換法對不上現在的程式 → 沒查成", "沒查成(" in line and "對不上現在的程式" in line, line)


def t_choice_ai_lock_kept():
    """[S21]:清舊材料時不清鎖檔(清掉的話,正在跑的那個就鎖不住第二個)。"""
    import os as _o
    L, root = _load_lumos_module(), Path(tempfile.mkdtemp(prefix="gctl-cai-"))
    wd = root / ".lumos" / "note-audit" / "choice-ai"
    wd.mkdir(parents=True)
    for n in ("run.lock", "old.md"):
        (wd / n).write_text("x", encoding="utf-8")
        _o.utime(wd / n, (1, 1))
    L._choice_layer_prune(root, "choice-ai")
    check("S21 舊材料清掉、鎖檔留著", [p.name for p in wd.iterdir()] == ["run.lock"], list(wd.iterdir()))


def t_choice_ai_queue_moved():
    """[S10]:排隊等名額的時候專案被改過 → 不照舊的跑,講明。"""
    class Slot:
        def __init__(self, *_a, **_k):
            pass

        def moved(self, *_a, **_k):
            return "Vm.cs"

        def close(self):
            pass
    b = _CaiBox(1)
    b.ask({"P1": [_cai_swap(1)]})
    r = b.cli("--run", patch={"_TestSlot": Slot})
    check("S10 排隊時被改過 → 沒跑、講是哪一樣、回 1", r.returncode == 1 and "Vm.cs" in r.stdout and b.calls() == [] and b.got() == {"a1 >= b1": "unrun"}, r.stdout + r.stderr)


def t_choice_ai_switch_shapes():
    """[S16]:開關不是物件、設定檔是捷徑 → 照開並提醒(跟其他開關一樣)。"""
    import json as _j
    L = _load_lumos_module()
    root = Path(tempfile.mkdtemp(prefix="gctl-cai-"))
    check("S16 沒有設定檔 → 開著、不提醒", L._cai_switch(root) == (True, ""), L._cai_switch(root))
    (root / ".lumos").mkdir()
    cfg = root / ".lumos" / "config.json"
    for name, body in (("寫成一個字", _j.dumps({"choice_ai": "off"})), ("整份不是物件", "[]"), ("壞掉", "{")):
        cfg.write_text(body, encoding="utf-8")
        on, warn = L._cai_switch(root)
        check(f"S16 {name} → 開著、要提醒", on and warn, (on, warn))
    cfg.write_text(_j.dumps({"choice_ai": {"gate": "off"}}), encoding="utf-8")
    check("S16 ★對照★ 正常寫 off → 關", L._cai_switch(root) == (False, ""), "")
    cfg.rename(root / "real.json")
    cfg.symlink_to(root / "real.json")
    on, warn = L._cai_switch(root)
    check("S16 設定檔是捷徑 → 開著、講是捷徑", on and "捷徑" in warn, (on, warn))


def t_choice_ai_bom_kept_once():
    """[S11]:Kotlin 檔開頭有檔頭記號的,換上去還是只有一個。"""
    import types
    L = _load_lumos_module()
    rel, raw = "A.kt", b"\xef\xbb\xbfpackage a\nval x = 1\n"
    text = L._choice_decode("kotlin", raw)
    olds = {k: getattr(L, k) for k in ("_choice_changed_cached", "_cai_near")}
    try:
        L._choice_changed_cached, L._cai_near = (lambda *_a, **_k: ({rel: {"text": text}}, [], [])), (lambda *_a: {rel: {2}})
        lines = L._cai_code(".", "a", "b")[0][rel]
    finally:
        for k, v in olds.items():
            setattr(L, k, v)
    tree = types.SimpleNamespace(path=tempfile.mkdtemp(prefix="gctl-cai-"))
    (Path(tree.path) / rel).write_bytes(raw)
    L._cai_swap_in(tree, {"w": 0, "r": 0, "unsure": set()}, {"file": rel}, "\n".join(L._choice_ai_module().apply(lines, 2, 2, "val x = 2")))
    got = (Path(tree.path) / rel).read_bytes()
    check("S11 換完只有一個檔頭記號", got == raw.replace(b"= 1", b"= 2"), got)


def t_choice_ai_state_text():
    """[S15]:狀態檔裡的文字印出來要跳脫;形狀不對的當讀不懂。"""
    b = _CaiBox(1)
    b.ask({"P1": [_cai_swap(1)]})
    good = _cai_state(b.root)
    p = Path(b.root) / _CAI_STATE
    p.write_text(_cai_json({**good, "runs": [{"why": ["壞\n假的一行\x1b[2J"]}]}), encoding="utf-8")
    out = _cai_pushed(b)[1]
    check("S15 換行與控制字元不會原樣印出", "\x1b" not in out and not any(ln.startswith("假的一行") for ln in out.splitlines()), out[-400:])
    p.write_text(_cai_json({**good, "variants": [{**good["variants"][0], "file": "src/App/V\u200bm.cs"}]}), encoding="utf-8")
    r = b.cli("--template")
    check("S2 ★對照★ 檔名帶看不見的字(真的有這種檔)→ 照樣讀得懂", "讀不懂" not in r.stderr, r.stderr)
    for name, d in (("why 不是文字清單", {**good, "runs": [{"why": [1]}]}), ("提示上限不是數字", {**good, "variants": [{**good["variants"][0], "shown": {"cap": "\x1b"}}]}),
                    ("重複的標記不是文字", {**good, "variants": [{**good["variants"][0], "dup": ["x"]}]}),
                    ("處置不認得", {**good, "variants": [{**good["variants"][0], "done": {"as": "x"}}]})):
        p.write_text(_cai_json(d), encoding="utf-8")
        r = b.cli("--template")
        check(f"S2 {name} → 讀不懂、不覆蓋", r.returncode == 2 and "讀不懂" in r.stderr, r.stderr)


class _CaiMovedSlot:
    """排隊時專案被改過的測試名額:一個都不跑。"""

    def __init__(self, *_a, **_k):
        pass

    def moved(self, *_a, **_k):
        return "Vm.cs"

    def close(self):
        pass


def _cai_wide():
    """P1 換兩行、P2 只換第二行,換完的整支檔一樣 → 後面那個算重複、不跑。"""
    return {"P1": [_cai_item(file=_CS_MAIN, start=7, end=8, code="        var k1 = a1 > b1;\n        var k2 = a2 >= b2;")], "P2": [_cai_swap(2)]}


def t_choice_ai_dup_outlived():
    """[S7]、[S15]:重複不跑的那一個,跑過的那個對不上現在的程式之後,不能照說查過;要講沒重跑,再跑就換它跑。"""
    b = _CaiBox(2)
    b.ask(_cai_wide())
    b.cli("--run")
    line = _cai_pushed(b)[2][0]
    check("S7 ★對照★ 剛跑完 → 有結論、重複 1 個", "有結論 1 個、存活 1 個" in line and "重複 1 個" in line, line)
    _cai_commit(b.root, {_CS_MAIN: _cs_cmp(2)[0].replace("int a, int b)", "int a, int b, int c)")})
    line = _cai_pushed(b)[2][0]
    check("S15 跑過的那個對不上了 → 沒查成、叫人再跑,不說查過", "沒查成(" in line and "改過之後沒重跑 1 個" in line and line.endswith("--run") and "查過" not in line, line)
    b.calls()
    r = b.cli("--run")
    got = [v["result"] for v in _cai_state(b.root)["variants"]]
    check("S7 再跑 → 原本重複的那個真的跑了", b.calls() and got == ["survived", "survived"] and r.returncode == 0, (got, r.stdout))
    m = _cai()
    for name, v, stamp, want in (("程式沒變", {"dup": "a-1", "dup_code": "c1"}, "c1:t1", False), ("只有測試變(看跑過的那個)", {"dup": "a-1", "dup_code": "c1"}, "c1:t2", False),
                                 ("程式變了", {"dup": "mechanical", "dup_code": "c1"}, "c2:t1", True), ("沒記當時的程式", {"dup": "a-1"}, "c1:t1", True)):
        check(f"S15 重複的標記還算不算數:{name} → {'不算' if want else '照算'}", m.stale({"result": None, "stamp": "", **v}, stamp) is want, "")


def t_choice_ai_dup_orphan():
    """[S7]、[S15]:代它跑的那個被補問清掉之後,重複的那一處算還沒跑;不能說查過。"""
    b = _CaiBox(2)
    b.beh(rules=[{"when": "a2 >= b2", "compile": True}])
    b.ask(_cai_wide())
    b.cli("--run")
    b.cli("--template", "--redo")
    _cai_send(b.root, b.fake, {"P1": "這裡改不出別的寫法"})      # P1 編不過的那個清掉了;P2 這次沒答
    line = _cai_pushed(b)[2][0]
    check("S15 代跑的那個不在了 → 沒查成、叫人再跑", "沒查成(" in line and "1 個沒跑到" in line and "重複 0 個" not in line.split("沒查成")[0] and line.endswith("--run"), line)
    b.calls()
    r = b.cli("--run")
    check("S7 再跑 → 換它自己跑,編不過就列沒查到", len(b.calls()) >= 1 and "編不過 1 個" in r.stdout and "沒查到 1 處" in r.stdout and r.returncode == 1, r.stdout)
    for i in range(2):                                        # 補問到用完還是編不過
        b.cli("--template", "--redo")
        _cai_send(b.root, b.fake, {k: [_cai_swap(2, ">=", alt=f"又一次 {i}")] for k in _cai_state(b.root)["asks"][-1]["points"]})
        b.cli("--run")
    line = _cai_pushed(b)[2][0]
    check("S5 補問用完了 → 請人看一眼,不再教補問", "沒查成(" in line and "請人看一眼" in line and "--redo" not in line and "--run" not in line, line)


def t_choice_ai_worn_mixed():
    """[S5]、[S15]:有的地方補問用完了、還有別的事能做時,推送前那一行教下一步,不說請人看一眼。"""
    new = _cs_cmp(6)[0].replace("a6 > b6", "a6 > c6")
    hits = {new: [_choice_hit(new, "CS-1", f"a{i} > {'c' if i == 6 else 'b'}{i}", mv={"A": f"a{i}", "B": f"{'c' if i == 6 else 'b'}{i}"}) for i in range(1, 7)]}
    b = _CaiBox(6, hits=hits)          # 第 1 行與第 6 行隔開:改第 6 行時第 1 行那一處還認得出來
    b.beh(rules=[{"when": "a1 >= b1", "compile": True}, {"when": "a6 <= b6", "compile": True}])
    b.ask({"P1": [_cai_swap(1)], **{f"P{i}": "換了也一樣" for i in range(2, 7)}})
    b.cli("--run")
    d = _cai_state(b.root)
    for p in d["places"]:                                      # 當成已經補問過兩次(真的走兩次的在 t_choice_ai_dup_orphan)
        p["asked"] = 2 if p["anchor"] and "a1" in p["anchor"]["old"][0] else p["asked"]
    (Path(b.root) / _CAI_STATE).write_text(_cai_json(d), encoding="utf-8")
    line = _cai_pushed(b)[2][0]
    check("S5 ★對照★ 只剩補問用完的 → 請人看一眼", "請人看一眼" in line, line)
    _cai_commit(b.root, {_CS_MAIN: new})
    b.cli("--run")
    line = _cai_pushed(b)[2][0]
    check("S15 又改了第 6 行(前後兩行內的第 4、5 行也算)還沒問 → 叫人出材料,不說請人看一眼", "新改的 3 處沒問" in line and line.endswith("--template"), line)
    r = b.cli("--template")
    pts = _cai_state(b.root)["asks"][-1]["points"]
    line = _cai_pushed(b)[2][0]
    check("S15 材料出了還沒收到 → 也不說請人看一眼", "請人看一眼" not in line and line.endswith("--template"), line)
    _cai_send(b.root, b.fake, {k: [_cai_swap(6, "<=")] if "a6" in p["anchor"]["old"][0] else "換了也一樣" for k, p in pts.items()})
    b.cli("--run")
    line = _cai_pushed(b)[2][0]
    check("S15 一處用完、另一處還能補問 → 教補問", "沒查到 2 處" in line and line.endswith("--template --redo"), (line, r.stdout[-300:]))


def t_choice_ai_push_next_step():
    """[S5]、[S15]:推送前那一行每種狀態該教哪一步,一格一格列。"""
    from unittest import mock
    L, m = _load_lumos_module(), _cai()
    base = {"unrun_why": "還沒跑", "received": True, "variants": 1, "settled": 0, "survived": 0, "handled": 0, "compile": 1, "open": {}, "dup": 0, "gap": 1, "skip": 0, "pending": 0, "fresh": 0, "stale": 0, "bad": 0, "lost": 0}
    for name, over, asked, want in (("只剩補問用完的", {}, [2], "請人看一眼"), ("還能補問", {}, [1], "--template --redo"), ("一處用完、一處還能補問", {"gap": 2}, [2, 1], "--template --redo"),
                                    ("用完,但另外有結論", {"variants": 2, "settled": 1, "survived": 1}, [2], ""), ("用完,有改過沒重跑的", {"stale": 1}, [2], "--run"), ("用完,有沒結論的", {"open": {m.OPEN[0]: 1}}, [2], "--run"),
                                    ("用完,有新改的沒問", {"fresh": 1}, [2], "--template"), ("用完,有材料沒收到", {"pending": 1}, [2], "--template"), ("沒有缺的,可是一個都不能用", {"gap": 0, "variants": 0, "compile": 0, "lost": 1}, [], "--template"),
                                    ("沒收到答案", {"received": False}, [1], "--template")):
        n = {**base, **over}
        with mock.patch.multiple(L, _cai_load=lambda *a: ({"asks": [1], "variants": []}, ""), _cai_code=lambda *a: ({}, None, []), _cai_mark=lambda *a: [], _cai_numbers=lambda *a, n=n: n,
                                 _cai_gaps=lambda *a, asked=asked: [({"asked": k}, "") for k in asked]):
            line = L._cai_push_text("", "Projects/甲.md", "", "", None)
        ok = line == m.summary(n) if not want else line.endswith(want) and ("請人看一眼" in line) == (want == "請人看一眼")
        check(f"S15 {name} → {want or '不教下一步'}", ok, line)


def t_choice_ai_mech_mark_kept():
    """[S7]:重複於機械換法的標記,讀狀態檔時不能被當成指到不在的東西而清掉。"""
    b = _CaiBox(2)
    b.ask(_cai_wide())
    b.cli("--run")
    path = Path(b.root) / _CAI_STATE
    d = _cai_state(b.root)
    dup = [v for v in d["variants"] if v.get("dup")]
    dup[0]["dup"] = "mechanical"
    path.write_text(_cai_json(d), encoding="utf-8")
    line = _cai_pushed(b)[2][0]
    check("S7 重複於機械換法的標記讀檔後還在 → 照算重複,不說沒跑到", "重複 1 個" in line and "沒跑到" not in line, line)


def t_choice_ai_all_compile():
    """[S5]、[S15]:換法編不過時,跟它重複的那一處也算沒查到;推送前叫人補問,不叫人再跑一次(再跑也不會動)。"""
    b = _CaiBox(2)
    b.beh(rules=[{"when": "a2 >= b2", "compile": True}])
    b.ask(_cai_wide())
    r = b.cli("--run")
    check("S5 編不過、另一處是它的重複 → 兩處都沒查到", "沒查到 2 處" in r.stdout and r.returncode == 1, r.stdout)
    line = _cai_pushed(b)[2][0]
    check("S15 全部編不過 → 叫人補問", "1 個編不過" in line and line.endswith("--template --redo"), line)
    r = b.cli("--template", "--redo")
    check("S15 照著做真的會重問這兩處", r.returncode == 0 and r.stdout.count(f"{_CS_MAIN}:") >= 2, r.stdout[-300:] + r.stderr)
    b = _CaiBox(2)
    b.beh(rules=[{"when": "a1 >= b1", "sleep": 30}, {"when": "a2 >= b2", "compile": True}])
    b.ask({"P1": [_cai_swap(1)], "P2": [_cai_swap(2)]})
    b.cli("--run")
    line = _cai_pushed(b)[2][0]
    check("S15 ★對照★ 有一個逾時 → 還是叫人再跑", "沒查成(" in line and line.endswith("--run"), line)


def t_choice_ai_stopped_keeps_compile():
    """[S10]:停下來時,沒要重跑的「編不過」不能被蓋成沒跑到,那一處照樣列沒查到。"""
    b = _CaiBox(2)
    b.beh(rules=[{"when": "a1 >= b1", "compile": True}])
    b.ask({"P1": [_cai_swap(1)], "P2": [_cai_swap(2)]})
    b.cli("--run")
    r = b.cli("--run", patch={"_TestSlot": _CaiMovedSlot})
    check("S10 編不過的照留", b.got() == {"a1 >= b1": "compile", "a2 >= b2": "survived"}, (b.got(), r.stdout))
    check("S5 那一處照樣列沒查到", "沒查到 1 處" in r.stdout and "換法全部編不過" in r.stdout, r.stdout)


def t_choice_ai_turned_words():
    """[S20]:存活翻成被抓到,印出來的理由要對:只有正式碼改過、什麼都沒變(時好時壞)、對不出測試在哪支檔,三種不同句。"""
    b = _CaiBox(8)
    b.ask({"P1": [_cai_swap(1)], **{f"P{i}": "看不出差別" for i in range(2, 9)}})
    b.cli("--run")
    b.beh(rules=[{"when": "a1 >= b1", "fail": {"alphaCase": "Expected 0 but was 80"}}])
    _cai_commit(b.root, {_CS_MAIN: _cs_cmp(8)[0].replace("a8 > b8", "a8 > c8")})
    r = b.cli("--run")
    check("S20 只有正式碼改過 → 講正式碼改過、怎麼記,不說都沒變", "正式碼改過" in r.stdout and "--as code" in r.stdout and "都沒變" not in r.stdout, r.stdout)
    check("S20 不自動記處置", _cai_state(b.root)["variants"][0]["done"] is None, "")
    L = _load_lumos_module()
    said = L._CAI_TURNED
    check("S20 三種理由都有自己的一句", set(said) == {"flaky", "code", "unsure"} and "時好時壞" in said["flaky"] and "--as test" in said["unsure"], said)
    b = _CaiBox(1)
    b.ask({"P1": [_cai_swap(1)]})
    b.cli("--run")
    b.beh(rules=[{"when": "a1 >= b1", "fail": {"alphaCase": "Expected 0 but was 80"}}])
    p, d = Path(b.root) / _CAI_STATE, _cai_state(b.root)
    d["variants"][0]["result"] = "timeout"                   # 中間逾時過一次,最後一次有結論的還是存活
    p.write_text(_cai_json(d), encoding="utf-8")
    r = b.cli("--run")
    check("S20 程式與測試都沒變 → 講時好時壞", "時好時壞" in r.stdout and "正式碼改過" not in r.stdout, r.stdout)


def t_choice_ai_old_survivor_marked():
    """[S12]:正式碼改過、這次又沒跑到的舊存活,印出來要標是改動前跑的;每次跑完都講狀態檔在哪、要一起提交。"""
    b = _CaiBox(8)
    b.ask({"P1": [_cai_swap(1)], **{f"P{i}": "看不出差別" for i in range(2, 9)}})
    r = b.cli("--run")
    check("S12 ★對照★ 剛跑完的不標", "a1 >= b1" in r.stdout and "改動前跑的" not in r.stdout, r.stdout)
    check("S15 講狀態檔在哪、要一起提交", any(_CAI_STATE in ln and "一起提交" in ln for ln in r.stdout.splitlines()), r.stdout)
    _cai_commit(b.root, {_CS_MAIN: _cs_cmp(8)[0].replace("a8 > b8", "a8 > c8")})
    r = b.cli("--run", patch={"_TestSlot": _CaiMovedSlot})
    check("S12 改過又沒跑到 → 標改動前跑的", "a1 >= b1" in r.stdout and "改動前跑的" in r.stdout, r.stdout)


def t_choice_ai_only_last_redo():
    """[S5]:補問過兩次、第一次沒收到,第二次收了 → 不再列第一次那一份。"""
    root, fake = _cai_repo(2)
    _cai_cli(root, fake, _CAI_PLAN, "--template")
    _cai_send(root, fake, {"P1": [_cai_swap(1)], "P0": "沒有"})
    _cai_cli(root, fake, _CAI_PLAN, "--template", "--redo")
    (Path(root) / _CAI_STATE).write_text(_cai_json({**_cai_state(root), "asks": [*_cai_state(root)["asks"], {**_cai_state(root)["asks"][-1], "list": "b" * 12, "points": {}, "parts": [["P0"]], "got": [1]}]}), encoding="utf-8")
    m, L = _cai(), _load_lumos_module()
    left = L._cai_pending(m, _cai_state(root), {_CS_MAIN: _cs_cmp(2)[0].split("\n")})
    check("S5 更早那次補問沒收到 → 不列(那一處本來就在沒查到裡)", left == [], left)


def t_choice_ai_cut_file_unreadable():
    """[S15]、[S1]:只刪了行的檔讀不了也要點名;讀得了、開頭有檔頭記號的,記號不能留在行裡。"""
    text = "class Old\n{\n    /* 舊的 */ int A;\n    int B;\n}\n"
    for name, enc, odd in (("Big5", "big5", "src/App/Old.cs"), ("有檔頭記號的 UTF-8", "utf-8-sig", "src/App/Old.kt")):      # C# 的解碼本來就會拿掉記號,Kotlin 不會
        root, fake = _cai_repo(1)
        for cut in (False, True):
            (Path(root) / odd).write_bytes((text.replace("    int B;\n", "") if cut else text).encode(enc))
            subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True, check=True)
            subprocess.run(["git", "commit", "-qm", "x"], cwd=root, capture_output=True, check=True)
            if not cut:
                subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=root, capture_output=True, check=True)
        r = _cai_cli(root, fake, _CAI_PLAN, "--template")
        if enc == "big5":
            check(f"S15 只刪行的檔是 {name} → 點名、回 1、不說沒改到", odd in r.stdout and "UTF-8" in r.stdout and "沒有改到" not in r.stdout and r.returncode == 1, (r.returncode, r.stdout[-300:], r.stderr))
        else:
            check(f"S1 只刪行的檔是{name} → 照出材料、沒有檔頭記號", r.returncode == 0 and "1| class Old" in r.stdout and "\ufeff" not in r.stdout, r.stdout[-400:] + r.stderr)


def t_choice_ai_state_ids():
    """[S2]:狀態檔的起點與終點會交給 git,不是完整提交編號就當讀不懂;收答案時不會動到專案外的檔。"""
    root, fake = _cai_repo(1)
    _cai_cli(root, fake, _CAI_PLAN, "--template")
    good, p = _cai_state(root), Path(root) / _CAI_STATE
    out = Path(tempfile.mkdtemp(prefix="gctl-cai-")) / "victim.txt"
    (out.parent / "a" / "b").mkdir(parents=True)              # git 收到的是「起點..終點」,中間那兩點剛好退一層
    ask = good["asks"][0]
    for name, kw in (("起點藏了 git 的選項", {"base": f"--output={out.parent}/a/b/", "head": "/../victim.txt"}), ("終點是分支名", {"head": "main"}), ("起點多一個換行", {"base": ask["base"] + "\n"}),
                     ("少了程式指紋", {"code": None})):
        d = {**ask, **kw}
        p.write_text(_cai_json({**good, "asks": [{k: v for k, v in d.items() if v is not None}]}), encoding="utf-8")
        out.write_text("IMPORTANT", encoding="utf-8")
        r = _cai_send(root, fake, {"P0": "沒有"}, lid=ask["list"])
        check(f"S2 {name} → 讀不懂、擋下", r.returncode == 2 and "讀不懂" in r.stderr, r.stdout + r.stderr)
        check(f"S2 {name} → 專案外的檔沒被動", out.read_text(encoding="utf-8") == "IMPORTANT", "")


def _cai_merge(L, tpl, names, prof="csharp-xunit"):
    """這條測試指令一次跑這幾支時實際會叫哪幾條指令(不真的跑)→ (指令清單, 記的話)。"""
    g = L._CaiGroup(L._choice_ai_module(), ("", ""), {"run_cmd": tpl, "profile_name": prof, "profile": {"name_filter": "ident"}}, names, {}, "", "", "", 1.0)
    g.rdir, ran = "x" if g.shape else None, []
    g._one = lambda cmd, some, cap: (ran.append((cmd, list(some))), ({n: ("passed", "") for n in some}, False, False, False, 1.0))[1]
    got = g.call(sorted(names), 9.0)
    assert set(got[0]) == set(names), got
    return ran, g.notes


def t_choice_ai_once_allowed():
    """[S11]:允許合成一次跑的寫法,真的交給殼層,每個名字原樣交到程式手上、什麼都沒多執行。"""
    L, where = _load_lumos_module(), Path(tempfile.mkdtemp(prefix="gctl-cai-"))
    for prog in ("dotnet", "gradle", "gradlew", "tools/my-app/gradlew"):
        (where / prog).parent.mkdir(parents=True, exist_ok=True)
        (where / prog).write_text(f"#!{sys.executable}\nimport sys;print(sys.argv[1:])\n", encoding="utf-8")
        (where / prog).chmod(0o755)
    before = {str(x) for x in where.rglob("*")}
    names = ["A.plain", "Outer+Inner.it-works", "pays twice", "結算 兩次"]
    cs = "|".join(f"Name~{n}" for n in names)
    kt = [x for n in names for x in ("--tests", f"*{n}")]
    task = ":app:testDebugUnitTest"
    for tpl, prof, want in (
            ("dotnet test --filter Name~{method}", "csharp-xunit", ["test", "--filter", cs]),
            ("dotnet test --filter 'Name~{method}' -v q", "csharp-xunit", ["test", "--filter", cs, "-v", "q"]),
            ('dotnet test "my tests/a.csproj" --filter="Name~{method}"', "csharp-xunit", ["test", "my tests/a.csproj", "--filter", cs]),
            ("dotnet test tests/A.Tests.csproj --filter Name~{method}", "csharp-xunit", ["test", "tests/A.Tests.csproj", "--filter", cs]),
            ("A=1 B='b c' C= ./dotnet test --filter Name~{method}", "csharp-xunit", ["test", "--filter", cs]),
            (f"gradle {task} --tests '*{{method}}'", "android-kotlin", [task, *kt]),
            (f"./gradlew {task} --tests \"*{{method}}\" --info", "android-kotlin", [task, *kt, "--info"]),
            (f"tools/my-app/gradlew -q {task} --tests *{{method}}", "android-kotlin", ["-q", task, *kt])):
        ran, notes = _cai_merge(L, tpl, names, prof)
        check(f"S11 {tpl} → 合成一次跑、沒有多講話", len(ran) == 1 and ran[0][1] == sorted(names) and not notes, (ran, notes))
        r = subprocess.run(ran[0][0], shell=True, cwd=where, capture_output=True, text=True, env={**_os_mod.environ, "PATH": f"{where}:{_os_mod.environ['PATH']}"})
        check(f"S11 {tpl} → 名字原樣交到、沒有多出檔案", r.stdout.strip() == str(want) and {str(x) for x in where.rglob("*")} == before, (ran[0][0], r.stdout, r.stderr))


def t_choice_ai_once_refused():
    """[S11]:不在允許名單裡的寫法一律逐支跑,而且指令跟逐支那條代換一字不差。"""
    L = _load_lumos_module()
    f, k = "--filter Name~{method}", ":app:testDebugUnitTest --tests '*{method}'"
    for tpl in (f"cd x && dotnet test {f}", f"dotnet test {f}; true", f"dotnet test {f} | tee log", f"dotnet test {f} &", f"dotnet test {f} > log", f"(dotnet test {f})", f"dotnet test {f}\ntrue", f"dotnet test\t{f}",
                f"dotnet test $X {f}", f"dotnet test `X` {f}", f'dotnet test "$X" {f}', f'dotnet test "`X`" {f}', f"dotnet test a\\ b {f}", f'dotnet test "a\\b" {f}', f"dotnet test {f} # x", f"dotnet test {{python}} {f}", f"dotnet test '{{python}}' {f}", f'dotnet test "{{python}}" {f}',
                f"time dotnet test {f}", f"env A=1 dotnet test {f}", f"mydotnet test {f}", f"dotnet-x test {f}", f"dotnet/x test {f}", f"'dotnet' test {f}", f"test {f}", f"A-B=1 dotnet test {f}", f"A=$X dotnet test {f}",
                f"dotnet x 'dotnet test {f} -v q'", f'dotnet x "dotnet test {f} -v q"', f"dotnet x 'a \"b' {f}", f'dotnet x "a \'b" {f}', f"dotnet test 'a {f}", f"dotnet test a' {f}", f"dotnet test {f} 'a\nb'",
                "dotnet test --filter 'A=b&Name~{method}'", "dotnet test --filter Name={method}", "dotnet test --list {method}", f"dotnet test {f} {f}",
                *(f"dotnet test a{c}b {f}" for c in ";&|<>(){}#`$\\\n\t"), f'dotnet test "a\nb" {f}'):
        ran, notes = _cai_merge(L, tpl, ["a", "b"])
        check(f"S11 {tpl!r} → 逐支跑、講明", ran == [(L._run_cmd_expand(tpl, n), [n]) for n in ("a", "b")] and notes == ["測試指令的寫法合不成一次跑,改成逐支跑,會慢很多"], (ran, notes))
    for tpl in (f"cd x && gradle {k}", f"gradle {k}; true", f"time gradle {k}", f"my-gradle {k}", f"gradle {k} | tee log", "gradle :app:testDebugUnitTest --tests '* {method}'"):
        ran, notes = _cai_merge(L, tpl, ["a", "b"], "android-kotlin")
        check(f"S11 {tpl!r} → 逐支跑、講明", ran == [(L._run_cmd_expand(tpl, n), [n]) for n in ("a", "b")] and len(notes) == 1, (ran, notes))
    for tpl in ("dotnet x 'a {method}'", 'dotnet x "a {method}"', "dotnet x '{method} a'", "dotnet x 'a{method}", "dotnet x a{method}'", "dotnet x 'a{method}\""):
        check(f"S11 {tpl!r} → 那個字在別的引號裡或引號不成對,不在允許名單", L._CAI_ONCE_RE.fullmatch(tpl) is None, "")


def t_choice_ai_once_loop():
    """[S11]、[S8]:分好幾次跑時:時間合起來算、失敗照要求停、不對勁有一次就算、只講明一次、名字照平台的篩選規則跳脫。"""
    from unittest import mock
    L, tpl = _load_lumos_module(), "x test {method}"
    g = L._CaiGroup(L._choice_ai_module(), ("", ""), {"run_cmd": tpl, "profile_name": "x", "profile": {"name_filter": "regex"}}, ["a.b", "c", "d"], {}, "", "", "", 1.0)

    def run(stop=False, cap=10.0, **res):
        ran = []

        def one(cmd, some, left):
            ran.append((cmd, left))
            st, to, comp, odd = res.get(some[0][0], ("passed", False, False, False))
            return {some[0]: (st, "")}, to, comp, odd, 4.0
        with mock.patch.multiple(g, _one=one):
            return g.call(g.names, cap, stop), ran
    (got, to, comp, odd, secs), ran = run()
    check("S11 三支都跑、秒數加起來、剩下的時間一支比一支少、最少給一秒", list(got) == ["a.b", "c", "d"] and (to, comp, odd, secs) == (False, False, False, 12.0) and [r[1] for r in ran] == [10.0, 6.0, 2.0] and [r[1] for r in run(cap=5.0)[1]] == [5.0, 1.0, 1.0], (got, secs, ran))
    check("S11 名字照正規式跳脫", ran[0][0] == L._run_cmd_expand(tpl, "a.b", name_filter="regex") != L._run_cmd_expand(tpl, "a.b"), ran[0])
    check("S11 跑很多次也只講明一次", len(g.notes) == 1, g.notes)
    bad = ("failed", False, False, False)
    check("S8 要求失敗就停 → 後面不跑;沒要求 → 全跑", [len(run(stop=s, a=bad)[1]) for s in (True, False)] == [1, 3], "")
    for name, one, want in (("逾時", ("passed", True, False, False), (True, False)), ("編不過", ("passed", False, True, False), (False, True))):
        r, ran = run(a=one)
        check(f"S8 {name} → 停下並回報", r[1:3] == want and len(ran) == 1, (r, ran))
    check("S8 第一支不對勁、後面正常 → 整次算不對勁", run(a=("passed", False, False, True))[0][3] is True, "")


def t_choice_ai_once_names():
    """[S11]:名字帶一般字元以外的符號,那一支自己跑、別支照樣一起跑;合起來太長也改逐支。"""
    L, tpl = _load_lumos_module(), "dotnet test --filter Name~{method}"
    for c in ";&|<>()$`\\\"'*?{}!~#^=,:@%/\t\n":
        n = f"a{c}b"
        ran, notes = _cai_merge(L, tpl, ["x", "y", n])
        check(f"S11 名字帶 {c!r} → 那支自己跑", sorted(ran) == sorted([('dotnet test --filter "Name~x|Name~y"', ["x", "y"]), (L._run_cmd_expand(tpl, n), [n])]) and notes == ["名字帶特殊符號的測試不跟別支合成一次跑,會慢一點"], (ran, notes))
    ran, notes = _cai_merge(L, tpl, ["a;b", "c;d"])
    check("S11 每支都帶符號 → 全部逐支、講的是名字", [x[1] for x in ran] == [["a;b"], ["c;d"]] and "特殊符號" in notes[0], (ran, notes))
    long = [f"n{i}" + "x" * 190 for i in range(200)]
    check("S11 合起來太長 → 逐支跑", [x[1] for x in _cai_merge(L, tpl, long)[0]] == [[n] for n in sorted(long)], "")


def t_choice_ai_not_overblocked():
    """[S11]:AI 換法不改測試名怎麼代入、哪些名字能跑:資料夾剛好叫 watch、名字帶括號的照跑,名字原樣交到。"""
    L, where = _load_lumos_module(), Path(tempfile.mkdtemp(prefix="gctl-cai-"))
    (where / "npx").write_text(f"#!{sys.executable}\nimport sys;print(sys.argv[1:])\n", encoding="utf-8")
    (where / "npx").chmod(0o755)
    tpl, name = "./npx jest --rootDir apps/watch -t '{method}'", "shows (500)"
    entry = {"run_cmd": tpl, "profile": {"name_filter": "ident"}, "root": str(where), "profile_name": "x"}
    check("S11 名稱判定不擋", L._name_collision_reason(name, entry, str(where), {}) is None, "")
    r = subprocess.run(L._run_cmd_expand(tpl, name), shell=True, cwd=where, capture_output=True, text=True)
    check("S11 名字原樣交到", r.stdout.strip() == str(["jest", "--rootDir", "apps/watch", "-t", name]), (r.stdout, r.stderr))
    guard = {"tests": [{"plat": "p", "name": n} for n in (name, "-x", "gone")], "gkeys": {("p", name): (("p", ""), ""), ("p", "-x"): (("p", ""), ""), ("p", "gone"): (None, "沒有這個平台")}}
    from types import SimpleNamespace as NS
    from unittest import mock
    why, trees = [], NS(get=lambda *a: (NS(ok=False, err="故意"), None), tops={})
    with mock.patch.multiple(L, _cai_tests=lambda *a, **k: (guard, [], "st", ""), _choice_gkeys=lambda *a: None, _choice_gkey_entry=lambda *a: entry):
        L._cai_groups(None, None, "", None, "", "", 0, trees, why)
    check("S11 AI 換法那條路:帶括號的走到開工作樹;不能用的名字各講各的原因", why[:2] == ["-x:測試名不能放進指令", "gone:沒有這個平台"] and len(why) == 3 and "故意" in why[2], why)


def _cai_kt(n, beh, **kw):
    """Kotlin 專案跑一輪:出材料、每行換成 !==、跑 → (結果碼, 輸出, {第幾行: 結果}, 假 Gradle 的呼叫)。"""
    import json as _j
    root, fake = _ckm_repo(n, beh, tests=("alphaCase", "bravoCase"), **kw)
    for a in (("remote", "add", "origin", "/nonexistent"), ("update-ref", "refs/remotes/origin/main", "main")):
        subprocess.run(["git", *a], cwd=root, capture_output=True, check=True)
    log = Path(tempfile.mkdtemp(prefix="gctl-caikt-")) / "log"

    def cli(*args):
        def fn(m):
            old, sys.argv = sys.argv, ["lumos", "--vault", str(Path(root) / _KSP_V), "choice-ai", _CAI_PLAN, *args]
            try:
                return m._cli()
            except SystemExit as e:
                return e.code
            finally:
                sys.argv = old
        return _ckm_inproc(root, fake, fn, log=log)
    rc, _out, err = cli("--template")
    assert not rc, err
    ask = _cai_state(root)["asks"][-1]
    lines = (Path(root) / _CHOICE_MAIN).read_text(encoding="utf-8").split("\n")
    at = {k: lines.index(p["anchor"]["old"][0]) + 1 for k, p in ask["points"].items()}
    ans = {"points": [{"id": k, "decisions": [_cai_item(file=_CHOICE_MAIN, start=at[k], end=at[k], code=lines[at[k] - 1].replace("===", "!=="))]} for k in at] + [{"id": "P0", "skip": "沒有"}]}
    path = log.parent / "ans.json"
    path.write_text(_j.dumps(ans, ensure_ascii=False), encoding="utf-8")
    cli(str(path), "--list", ask["list"], "--part", "1")
    rc, out, err = cli("--run")
    return rc or 0, out + err, {int(v["code"].split("val k")[1].split(" ")[0]): v["result"] for v in _cai_state(root)["variants"]}, _ckm_calls(log)


def t_choice_ai_kotlin_run():
    """[S11]、[S8]:Kotlin 每個換法只叫一次 Gradle、讀結果檔判;合不成一次跑的指令改逐支跑、第一支失敗就停並講明。"""
    rc, out, got, calls = _cai_kt(3, {"bravoCase": {"kill": [1], "compile": [2]}})
    check("S11 試連線、基準、三個換法 → 叫 Gradle 5 次,每次兩支一起", [c[0] for c in calls] == ["alphaCase"] + ["alphaCase,bravoCase"] * 4, calls)
    check("S8 被抓到、編不過、存活", got == {1: "caught", 2: "compile", 3: "survived"} and rc == 0, (got, out))
    rc, out, got, calls = _cai_kt(2, {"alphaCase": {"kill": [1]}}, run_cmd="gradlew testDebugUnitTest --tests '*{method}'")
    check("S11 合不成一次跑 → 講明、逐支跑、第一支失敗就停", "改成逐支跑" in out and [c for c in calls if c[1] == "1"] == [("alphaCase", "1")] and len([c for c in calls if c[1] == "2"]) == 2, (calls, out))
    check("S8 逐支跑也判得出抓到與存活", got == {1: "caught", 2: "survived"}, got)


_CAI_CS_TEXT = "C# 設定成不跑(要跑:.lumos/config.json 的 choice_ai 底下寫 \"csharp\": \"on\")"


def _cai_cfg(b, sec):
    """改寫專案設定的 choice_ai 那一段(None 是整段拿掉)並提交。"""
    import json as _j
    cfg = _j.loads((Path(b.root) / ".lumos" / "config.json").read_text(encoding="utf-8"))
    cfg.pop("choice_ai", None)
    _cai_commit(b.root, {".lumos/config.json": _j.dumps(cfg if sec is None else {**cfg, "choice_ai": sec}, ensure_ascii=False)})


def _cai_cs_read(b, sec):
    _cai_cfg(b, sec)
    return _load_lumos_module()._cai_cs(Path(b.root))


def t_choice_ai_cs_default_on():
    """[S22]:沒設定 → C# 收了答案就教背景跑、換上去真的跑;寫 off → dotnet 一次都沒叫,推送前、統計、收答案都講設定成不跑,不說查過、沒查成、還沒跑,也不教人補跑。"""
    b = _CaiBox(3, config={**_CAI_RUN_CFG, "choice_ai": {"csharp": "off"}})
    first = _cai_pushed(b)[2]
    check("S22 off、還沒出材料 → 照樣教出材料,並先講 C# 不跑", len(first) == 1 and "--template" in first[0] and first[0].endswith(f";{_CAI_CS_TEXT}"), first)
    sent = b.ask({"P1": [_cai_swap(1)], "P2": [_cai_swap(2)], "P3": "看不出差別"})
    check("S22 off 照樣收答案;不教跑,改講怎麼打開", sent.returncode == 0 and "收下 4 筆" in sent.stdout and "--run(放背景)" not in sent.stdout and _CAI_CS_TEXT in sent.stdout, sent.stdout)
    r = b.cli("--run")
    check("S22 off → dotnet 一次都沒叫、沒有結果、回 0", b.calls() == [] and r.returncode == 0 and b.got() == {"a1 >= b1": None, "a2 >= b2": None}, (r.stdout, r.stderr, b.got()))
    check("S22 off → 講不跑、想好幾個", f"  {_CAI_CS_TEXT},想好的 2 個這次都沒跑測試" in r.stdout.splitlines() and "沒查成" not in r.stdout, r.stdout)
    line = _cai_pushed(b)[2]
    check("S22 off、推送前:整行就是不跑,跟沒查到分開", line == [f"[spec-gate 推送前] AI 想的換法({Path(_CAI_PLAN).name}):{_CAI_CS_TEXT},想好的 2 個這次都沒跑測試;沒查到 0 處"], line)
    r = b.cli("--stats")
    check("S22 off、統計另外講,不算進提示的數字", "還沒有提示過" in r.stdout and f"{_CAI_CS_TEXT},想好的 2 個沒跑測試,不在上面的數字裡" in r.stdout, r.stdout)
    _cai_cfg(b, {"gate": "off", "csharp": "on"})
    r = b.cli("--run")
    check("S22 整個關掉的開關優先", b.calls() == [] and "專案設定關掉了" in r.stdout and "C#" not in r.stdout, r.stdout)
    _cai_cfg(b, None)
    line = _cai_pushed(b)[2]
    check("S22 沒設定、還沒跑 → 推送前教跑,不說不跑;統計也不提", "--run" in line[0] and "不跑" not in line[0] and "想好的" not in b.cli("--stats").stdout, line)
    r = b.cli("--run")
    check("S22 沒設定 → 真的換上去跑、有結論,不提不跑也不提設定", len(b.calls()) == 4 and b.got() == {"a1 >= b1": "survived", "a2 >= b2": "survived"} and not any(w in r.stdout for w in ("不跑", "設定看不懂", "想好的")) and "⚠" not in r.stdout, (r.stdout, b.got()))
    r = b.cli("--stats")
    check("S22 有跑之後統計不再講", "不在上面的數字裡" not in r.stdout and "提示 2 個" in r.stdout, r.stdout)
    b = _CaiBox(1)
    sent = b.ask({"P1": [_cai_swap(1)]})
    check("S22 沒設定、收完答案 → 教放背景跑,不提 C# 不跑", "--run(放背景)" in sent.stdout and "C#" not in sent.stdout, sent.stdout)


def t_choice_ai_cs_bad_setting():
    """[S23]:設定看不懂(寫錯字、型別不對、設定檔讀不出來)→ 講明設定看不懂、C# 照預設跑;跑、推送前、收答案都講。"""
    b = _CaiBox(1)
    for name, sec, word in (("寫錯字", {"csharp": "onn"}, 'choice_ai.csharp 寫的是 "onn",只認 on 或 off'), ("大寫", {"csharp": "OFF"}, "只認 on 或 off"), ("真假值", {"csharp": False}, "寫的是 false,只認"), ("空的", {"csharp": None}, "寫的是 null,只認"),
                            ("清單", {"csharp": ["off"]}, "只認 on 或 off"), ("整段寫成一個字", "off", "choice_ai 不是物件")):
        off, odd = _cai_cs_read(b, sec)
        check(f"S23 {name} → 照預設跑、講設定看不懂", off == "" and odd.startswith("設定看不懂(") and word in odd and odd.endswith("),C# 照預設跑"), (off, odd))
    odd = _cai_cs_read(b, {"csharp": "o" * 500})[1]
    check("S23 寫得很長 → 只印前面一段", "ooo" in odd and len(odd) < 160, odd)
    _cai_cfg(b, {"csharp": "offf"})
    want = '設定看不懂(choice_ai.csharp 寫的是 "offf",只認 on 或 off),C# 照預設跑'
    sent = b.ask({"P1": [_cai_swap(1)]})
    check("S23 收答案時講、照樣教跑", want in sent.stdout.splitlines() and "--run(放背景)" in sent.stdout, sent.stdout)
    r = b.cli("--run")
    check("S23 真的跑了、也講了", len(b.calls()) == 3 and b.got() == {"a1 >= b1": "survived"} and want in r.stdout, (r.stdout, b.got()))
    line = _cai_pushed(b)[2]
    check("S23 推送前:數字照算,後面講設定看不懂", len(line) == 1 and "存活 1 個" in line[0] and line[0].endswith(f";{want}"), line)
    L, root = _load_lumos_module(), Path(tempfile.mkdtemp(prefix="gctl-cai-"))
    (root / ".lumos").mkdir()
    p = root / ".lumos" / "config.json"
    for name, raw, word in (("壞掉", b"{", "設定檔讀不懂("), ("整份不是物件", b"[]", "整份不是物件"), ("不是文字", b"\xff\xfe\x00", "設定檔讀不懂(")):
        p.write_bytes(raw)
        off, odd = L._cai_cs(root)
        check(f"S23 設定檔{name} → 照預設跑、講設定看不懂", off == "" and odd.startswith("設定看不懂(") and word in odd and odd.endswith(",C# 照預設跑"), (off, odd))
    from unittest import mock
    with mock.patch.object(L, "_CAI_CS_RUN", "off"):
        bad = L._cai_cs(root)
        p.unlink()
        none = L._cai_cs(root)
        check("S23 預設值只寫一處:改成 off,沒設定與看不懂都不跑,話也跟著改", bad[0].startswith("C# 預設不跑(") and bad[1].endswith(",C# 照預設不跑") and none == (bad[0], ""), (bad, none))
    check("S23 ★對照★ 沒有設定檔 → 跑,沒有話要講", L._cai_cs(root) == ("", ""), L._cai_cs(root))
    for v, off in (("on", ""), ("off", _CAI_CS_TEXT)):
        p.write_text(f'{{"choice_ai": {{"csharp": "{v}"}}}}', encoding="utf-8")
        check(f"S23 ★對照★ 寫 {v}", L._cai_cs(root) == (off, ""), L._cai_cs(root))
    p.rename(root / "real.json")
    p.symlink_to(root / "real.json")
    off, odd = L._cai_cs(root)
    check("S23 設定檔是捷徑(裡面寫 off)→ 不跟過去讀,照預設跑並講明", off == "" and "捷徑" in odd and odd.startswith("設定看不懂("), (off, odd))


def t_choice_ai_cs_words():
    """[S22]、[S25] 的字:只有 C# 而且關掉時不算沒查成、回 0,沒查到的地方照樣教補問、不教跑;沒有 C# 的專案與這次沒改到 C# 的推送,一個字都不提。"""
    from types import SimpleNamespace as NS
    from unittest import mock
    b = _CaiBox(1, config={**_CAI_RUN_CFG, "choice_ai": {"csharp": "off"}})
    b.ask({"P1": [_cai_swap(1)]})
    r, line = b.cli("--run"), _cai_pushed(b)[2]
    check("S22 只有一個 C# 換法、關掉 → 回 0,不說沒查成、不教跑也不教重出材料", r.returncode == 0 and "沒查成" not in r.stdout + line[0] and "補:" not in line[0] and b.calls() == [], (r.stdout, line))
    L, m = _load_lumos_module(), _cai()
    lines = {"A.kt": ["val a = 1"], "B.cs": ["var b = 1;"]}
    doc = {"asks": [{"got": [1]}], "variants": [], "places": [], "runs": []}
    n0 = {"received": True, "variants": 0, "settled": 0, "survived": 0, "handled": 0, "compile": 0, "open": {k: 0 for k in m.OPEN}, "dup": 0, "gap": 0, "skip": 0, "pending": 0, "fresh": 0, "stale": 0, "bad": 0, "lost": 0, "held": 0, "unrun_why": ""}

    def text(off, here, asked=0, d=doc, **n):
        gaps = [({"id": "x", "asked": asked}, "為什麼")] * n.get("gap", 0)
        with mock.patch.multiple(L, _cai_load=lambda *a: (d, ""), _cai_code=lambda *a: (lines, [], []), _cai_mark=lambda *a: [], _cai_gaps=lambda *a: gaps, _cai_numbers=lambda *a: {**n0, **n}):
            return L._cai_push_text(Path("/x"), "甲.md", "a", "b", [], None, off, here)
    held = "C# 沒跑,想好的 2 個這次都沒跑測試;沒查到 1 處"
    check("S22 全是 C#、有沒查到的 → 教補問", text("C# 沒跑", True, held=2, gap=1) == held + ";補:lumos choice-ai '甲' --template --redo", text("C# 沒跑", True, held=2, gap=1))
    check("S22 補問次數用完 → 不再教", text("C# 沒跑", True, asked=m.ASK_MAX, held=2, gap=1) == held, text("C# 沒跑", True, asked=m.ASK_MAX, held=2, gap=1))
    ok = {"variants": 1, "settled": 1}
    check("S25 這次沒改到 C#、也沒有 C# 換法 → 一個字都不提", text("C# 沒跑", False, **ok) == text("", False, **ok) == m.summary({**n0, **ok}), text("C# 沒跑", False, **ok))
    check("S25 這次沒改到 C#、以前想好過 → 提", text("C# 沒跑", False, held=2, **ok).endswith(";C# 沒跑,想好的 2 個這次都沒跑測試"), text("C# 沒跑", False, held=2, **ok))
    check("S25 這次改到 C#、還沒有 C# 換法 → 提,不印想好 0 個", text("C# 沒跑", True, **ok).endswith(";C# 沒跑"), text("C# 沒跑", True, **ok))
    check("S25 還沒出材料:改到 C# 才提", text("C# 沒跑", True, d=None).endswith(";C# 沒跑") and text("C# 沒跑", False, d=None) == text("", True, d=None) and text("", True, d=None).endswith("--template"), text("", True, d=None))
    with mock.patch.multiple(L, _cai_load=lambda *a: (None, "壞了")):
        check("S16 狀態檔讀不懂 → 只講原因,不教重出材料", L._cai_push_text(Path("/x"), "甲.md", "a", "b", [], None) == "沒查成(壞了);", "")
    for kind, here in (("csharp", True), ("kotlin", False)):
        run = NS(site="push", at="a", rng="a..b", P="頭", rr=Path("/x"), cache=None, box={}, entries={"f": (kind,)})
        with mock.patch.multiple(L, _cai_switch=lambda _r: (True, ""), _cai_cs=lambda _r: ("", "設定看不懂"), _choice_spec_calc=lambda *a, **k: ({"甲": 1}, "", {"vrel": "", "touched": [], "env": NS(notes={})}), _spec_gate_touched_plans=lambda *a: [], _plan_live=lambda *a: True, _cai_push_text=lambda *a: "字"):
            out = _cai_printed(L._cai_push, run)
        check(f"S23 推送前,這次改到的是 {kind} → {'講設定看不懂' if here else '不提 C# 的設定'}", out.strip() == "頭 AI 想的換法(甲):字" + (";設定看不懂" if here else ""), out)
    with mock.patch.multiple(L, _cai_switch=lambda _r: (True, ""), _cai_cs=lambda _r: ("", ""), _choice_spec_calc=lambda *a, **k: ({"長" * 90: 1}, "", {"vrel": "", "touched": [], "env": NS(notes={})}), _spec_gate_touched_plans=lambda *a: [], _plan_live=lambda *a: True, _cai_push_text=lambda *a: repr(a[4])):
        out = _cai_printed(L._cai_push, run)
    check("S15 計劃名太長 → 截短;沒有標到的行時給空清單", out.strip() == f"頭 AI 想的換法({'長' * 60}):[]", out)
    for site in ("ci", "pass"):
        run.site = site
        with mock.patch.object(L, "_cai_switch", lambda _r: (_ for _ in ()).throw(L._ChoiceGitLost("git show"))):
            out = _cai_printed(L._cai_push, run)
        check(f"S14 {site}:一個字都不印、什麼都不讀(雲端讀不到 git 就要擋,提示不可以害它紅)", out == "", out)
    vis = {"place": "", "file": "B.cs", "code": "var b = 2;", "visible": "帳單", "situation": "s", "now": "甲", "alt": "乙", "need": "", "same_as": "", "said": True, "result": m.SURVIVED, "stamp": "", "anchor": m.anchor(lines["B.cs"], 1, 1), "done": None}
    two = lambda: {**doc, "runs": [], "variants": [{**vis, "id": "a-main", "dup": "", "shown": None}, {**vis, "id": "a-copy", "dup": "a-main", "shown": None}]}

    def report(d, off="", **n):
        sw, box = NS(cs_off=off, tests="t", done={}, whys=[], notes=[], flaky=[]), []
        with mock.patch.multiple(L, _cai_gaps=lambda *a: [], _cai_pending=lambda *a: [], _cai_numbers=lambda *a: {**n0, **n}):
            return _cai_printed(lambda: box.append(L._cai_report("甲.md", m, d, lines, sw, (0, 0, 0), False, 1))), box[0]
    out, rc = report(doc, "C# 沒跑", held=2, gap=1)
    check("S22 --run:全是關掉的 C#、答案裡又沒有不用換的 → 照樣不算沒查成、回 0", m.unchecked({**n0, "held": 2, "gap": 1}) and rc == 0 and "沒查成" not in out, out)
    out, rc = report(doc, "", gap=1)
    check("S15 ★對照★ 真的沒查成 → 講、回 1", rc == 1 and "這次沒查成(" in out, out)
    out, rc = report(two(), "", **ok)
    check("S13 存活的提示:重複的那個不再列一次;有結論就回 0、不印沒查成那句", rc == 0 and "a-main" in out and "a-copy" not in out and "這次有結論" not in out, out)
    d = two()
    L._cai_finish(m, d, NS(done={}, whys=[], cs_off="", flaky=[]), lines, False, 1)
    check("S13 重複的那個不記成提示過", [bool(v["shown"]) for v in d["variants"]] == [True, False], str(d["variants"]))
    _cai_cfg(b, {"csharp": "offf"})
    _cai_commit(b.root, {"note.txt": "x"})
    ids = _cai_state(b.root)["asks"][-1]["list"]
    p = Path(tempfile.mkdtemp(prefix="gctl-cai-")) / "ans.json"
    p.write_text('{"points": [{"id": "P0", "decisions": [], "skip": "沒有"}]}', encoding="utf-8")
    for name, r in (("收答案", b.cli(str(p), "--list", ids, "--part", "1", patch={"_cai_is_cs": lambda _f: False})), ("跑", b.cli("--run", patch={"_cai_is_cs": lambda _f: False}))):
        check(f"S23 沒有 C# 的專案,{name}時不提 C# 的設定", r.returncode in (0, 1) and "C#" not in r.stdout + r.stderr, r.stdout + r.stderr)


def _cai_printed(fn, *a):
    import contextlib
    import io
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        fn(*a)
    return o.getvalue()


def t_choice_ai_cs_push_no_wait():
    """[S26]:C# 預設打開時,推送前那一行只讀紀錄:另一個 --run 正在跑、C# 一個都還沒跑,也不等、不開測試、不替你跑;推送跟背景跑排的不是同一隊。"""
    b = _CaiBox(1)
    b.ask({"P1": [_cai_swap(1)]})
    lock = Path(b.root) / ".lumos" / "note-audit" / "choice-ai" / "run.lock"
    p = subprocess.Popen([sys.executable, "-c", "import fcntl,sys,time\nf=open(sys.argv[1],'a')\nfcntl.flock(f,fcntl.LOCK_EX)\nprint('ok',flush=True)\ntime.sleep(300)", str(lock)], stdout=subprocess.PIPE, text=True)
    ran = []
    try:
        p.stdout.readline()
        line = _cai_pushed(b, patch={"_cai_run": lambda *a: ran.append("run"), "_cai_run_locked": lambda *a: ran.append("locked"), "_cai_try": lambda *a: ran.append("try"), "_TestSlot": lambda *a, **k: ran.append("slot")})[2]
        alive = p.poll() is None
    finally:
        p.kill()
        p.wait()
        p.stdout.close()
    check("S26 背景那個還占著鎖,推送前那一行就印完了;教人背景跑", alive and len(line) == 1 and "--run" in line[0], line)
    check("S26 沒有換、沒有領測試名額、dotnet 一次都沒叫", ran == [] and b.calls() == [], ran)
    import importlib.util as _iu
    from unittest import mock
    L, got = _load_lumos_module(), []
    root = Path(L.__file__).resolve().parent.parent
    spec = _iu.spec_from_file_location("push_queue_s26", root / "scripts" / "push_queue.py")
    q = _iu.module_from_spec(spec)
    spec.loader.exec_module(q)
    with mock.patch.dict(os.environ), mock.patch.object(q, "queue", lambda what, lane=q.HEAVY, want=1, **_k: got.append(lane)), mock.patch.object(L, "_load_hook_file", lambda *a, **_k: (q, "")):
        os.environ.pop(q.HELD_ENV, None)
        L._TestSlot(root, "AI 想的換法").close()
        q.acquire("推送檢查")
    check("S26 背景跑排長測試那一隊,推送排另一隊,兩隊沒有共用的鎖", got == [q.LONG, q.HEAVY] and not set(q.SLOT_FILES[q.HEAVY]) & set(q.SLOT_FILES[q.LONG]), got)


def _cai_update_shown(root):
    """把提示過的記號清掉(提示過、後來改掉的不算對不上)。"""
    p = next((Path(root) / "governance" / "choice-ai").glob("*.json"))
    d = json.loads(p.read_text(encoding="utf-8"))
    for v in d["variants"]:
        v["shown"] = None
    _cai_commit(root, {str(p.relative_to(root)): json.dumps(d, ensure_ascii=False)})


def t_choice_ai_cs_off_old_results():
    """[S24]:打開時跑出來的 C# 結果,關掉之後不會被說成這次查過:不算有結論與存活、不再提示、程式改過也不叫人重跑。"""
    b = _CaiBox(3)
    b.beh(rules=[{"when": "a1 >= b1", "fail": {"alphaCase": "Expected 0 but was 80"}}])
    b.ask({"P1": [_cai_swap(1)], "P2": [_cai_swap(2)], "P3": "看不出差別"})
    b.cli("--run")
    b.calls()
    check("S24 ★前置★ 打開時有結論", "有結論 2 個、存活 1 個" in _cai_pushed(b)[2][0], "")
    _cai_cfg(b, {"csharp": "off"})
    r, line = b.cli("--run"), _cai_pushed(b)[2]
    check("S24 沒跑、舊結果不印成存活", b.calls() == [] and r.returncode == 0 and "測試沒有發現" not in r.stdout and "沒有發現" not in r.stdout and "想好的 2 個這次都沒跑測試" in r.stdout, r.stdout)
    stats = b.cli("--stats").stdout
    check("S24 跑過的不算成「想好沒跑」", "不在上面的數字裡" not in stats and "提示 1 個" in stats, stats)
    check("S24 推送前不說有結論、不說存活", len(line) == 1 and "有結論" not in line[0] and "存活" not in line[0] and "查過" not in line[0] and "設定成不跑" in line[0], line)
    _cai_commit(b.root, {_CS_MAIN: _cs_cmp(3)[0] + "// 檔尾改過\n"})      # 換法那幾行沒動:還找得到,只是程式變了
    line = _cai_pushed(b)[2]
    check("S24 程式改過 → 不叫人重跑", "--run" not in line[0] and "沒重跑" not in line[0], line)
    _cai_cfg(b, {"csharp": "on"})
    line = _cai_pushed(b)[2]
    check("S24 ★對照★ 同一份程式,打開時叫人重跑", "--run" in line[0] and "沒重跑 2 個" in line[0], line)
    _cai_cfg(b, {"csharp": "off"})
    _cai_commit(b.root, {_CS_MAIN: _cs_cmp(3)[0].replace("a3 > b3", "a3 > c3")})
    _cai_update_shown(b.root)
    line = _cai_pushed(b)[2]
    check("S24 換法對不上現在的程式 → 不說查過,照樣講幾個沒跑", "查過" not in line[0] and "想好的 2 個這次都沒跑測試" in line[0], line)
    check("S24 舊結果還留在狀態檔,之後打開接得上", b.got() == {"a1 >= b1": "caught", "a2 >= b2": "survived"}, b.got())


def t_choice_ai_cs_off_mixed():
    """[S25]:Kotlin 和 C# 都有的專案,C# 不跑時 Kotlin 照跑,數字、回傳碼跟只有 Kotlin 時一樣;C# 的平台整個不碰。"""
    from types import SimpleNamespace as NS
    from unittest import mock
    L, m = _load_lumos_module(), _cai()
    lines = {"A.kt": [f"val k{i} = a{i} > b{i}" for i in range(12)], "B.cs": [f"var k{i} = a{i} > b{i};" for i in range(12)]}

    def var(f, i, res, **kw):
        anc = m.anchor(lines[f], i, i)
        return {"id": m.variant_id(f, anc, f"x{i}"), "place": "", "file": f, "code": f"x{i}", "visible": "帳單", "situation": "s", "now": "甲", "alt": "乙", "need": "", "same_as": "", "said": False, "dup": "", "result": res, "stamp": stamps[f], "anchor": anc, "shown": None, "done": None, **kw}
    stamps = L._cai_stamps(m, lines, "t")
    kt = [var("A.kt", 2, "caught"), var("A.kt", 6, "survived"), var("A.kt", 9, None)]
    gone = {**var("B.cs", 2, None), "id": "a-gone", "anchor": {"before": [], "old": ["不在了"], "after": []}}
    told = {**gone, "id": "a-told", "shown": {"day": "2027-01-01", "cap": 10}}
    cs = [var("B.cs", 2, "survived"), var("B.cs", 6, None), var("B.cs", 9, "compile", dup="a-1"), gone, told]
    doc = {"asks": [{"got": [1], "points": {}, "parts": [], "base": "x", "head": "y", "code": ""}], "places": [], "variants": kt + cs, "runs": []}
    with mock.patch.multiple(L, _cai_pending=lambda *a: [], _cai_gaps=lambda *a: []):
        only = L._cai_numbers(m, {**doc, "variants": kt}, lines, "t", 0, (), True)
        both = L._cai_numbers(m, doc, lines, "t", 0, (), True)
        on = L._cai_numbers(m, doc, lines, "t", 0, (), False)
    check("S25 Kotlin 的數字跟沒有 C# 時一樣,只多報 C# 想好幾個", {**both, "held": 0} == only and both["held"] == 4 and only["held"] == 0, (both, only))
    check("S25 ★對照★ 打開時兩種一起算", on["variants"] == 6 and on["held"] == 0 and on["lost"] == 1, on)
    check("S25 那一行:Kotlin 的原樣,後面加 C#", L._cai_summary(m, both, "C# 預設不跑") == m.summary(only) + ";C# 預設不跑,想好的 4 個這次都沒跑測試", L._cai_summary(m, both, "C# 預設不跑"))
    n = {**both, "variants": 0, "settled": 0, "gap": 2, "pending": 1, "fresh": 3, "bad": 1}
    check("S25 只剩 C#:沒查到、沒收到、沒問、讀不了的照樣各講各的", L._cai_summary(m, n, "C# 預設不跑") == "C# 預設不跑,想好的 4 個這次都沒跑測試;沒查到 2 處;1 支檔讀不了,沒查;還有 1 份沒收到;新改的 3 處沒問", L._cai_summary(m, n, "C# 預設不跑"))
    check("S25 Kotlin 有對不上的 → 照舊算沒查成,不被 C# 蓋掉", not L._cai_only_held({**n, "lost": 1}) and L._cai_only_held(n) and not L._cai_only_held({**n, "received": False}), "")
    places = [{"id": "P1", "skip": "沒差", "here": True}, {"id": "P2", "skip": "沒差", "here": False}, {"id": "P3", "skip": "", "here": True}]
    with mock.patch.multiple(L, _cai_pending=lambda *a: [], _cai_gaps=lambda *a: [], _cai_here=lambda _m, p, _l: p["here"]):
        check("S25 不用換的只數還在這次改到的程式裡的", L._cai_numbers(m, {**doc, "places": places, "variants": []}, lines, "t", 0, (), True)["skip"] == 1, "")
    spot = {"P1": {"file": "A.kt", "anchor": {}}, "P2": {"file": "B.cs", "anchor": {}}, "P0": {"file": "", "anchor": None}}
    for pid, files, want in (("P1", lines, True), ("P2", lines, False), ("P0", lines, True), ("P0", {"B.cs": lines["B.cs"]}, False)):
        with mock.patch.multiple(L, _cai_pending=lambda *a: [], _cai_gaps=lambda *a, _p=spot[pid]: [(_p, "沒答")]):
            one = L._cai_numbers(m, {**doc, "variants": [cs[1]]}, files, "t", 0, (), True)
        said = L._cai_summary(m, one, "C# 沒跑")
        check(f"S25 C# 想好了、沒查到的是 {pid}({'、'.join(files)})→ {'Kotlin 沒查成照講,回 1' if want else '不算沒查成'}", ("沒查成" in said) is want and (not L._cai_only_held(one)) is want and "想好的 1 個這次都沒跑測試" in said and "沒查到 1 處" in said, said)
    plats = {"p": {"profile_name": "kotlin-junit"}, "q": {"profile_name": "csharp-xunit"}}
    guard = {"tests": [{"plat": t, "name": n} for t, n in (("p", "-x"), ("q", "-y"), ("沒登記", "-z"))], "pdata": {"platforms": plats}, "gkeys": {(t, n): ((t, ""), "") for t, n in (("p", "-x"), ("q", "-y"), ("沒登記", "-z"))}}
    for no_cs, want in ((True, ["-x:測試名不能放進指令", "-z:測試名不能放進指令"]), (False, ["-x:測試名不能放進指令", "-y:測試名不能放進指令", "-z:測試名不能放進指令"])):
        why = []
        asked = []
        with mock.patch.multiple(L, _cai_tests=lambda *a, **k: (guard, [], "st", ""), _choice_gkeys=lambda _e, g, _a=asked: _a.extend(t["plat"] for t in g["tests"])):
            L._cai_groups(None, None, "", None, "", "", 0, NS(), why, no_cs)
        check(f"S25 C# 不跑={no_cs} → {'不看它的指令設定,設定寫錯不會拖累 Kotlin' if no_cs else '設定照看'}", asked == (["p", "沒登記"] if no_cs else ["p", "q", "沒登記"]), asked)
        check(f"S25 C# 不跑={no_cs} → 它的平台{'整個不碰' if no_cs else '照看'}", why == want, why)
    for some, want, name in ((guard["tests"][1:2], "這份計劃綁的都是 C# 的測試,C# 這次不跑", "綁的全是 C# 測試 → 講是因為 C# 不跑"), ([], L._CAI_WHY_NONE, "本來就沒綁測試 → 照舊講沒綁")):
        why = []
        with mock.patch.multiple(L, _cai_tests=lambda *a, _s=some, **k: ({**guard, "tests": _s}, [], "st", ""), _choice_gkeys=lambda *a: None):
            L._cai_groups(None, None, "", None, "", "", 0, NS(), why, True)
        check(f"S25 {name}", why == [want], why)
    b = _CaiBox(2, config={**_CAI_RUN_CFG, "choice_ai": {"csharp": "off"}}, change={"src/App/Old.kt": "package a\n\nval x = 1\nval y = 2\n"})
    b.ask({"P1": [_cai_swap(1)], "P2": "看不出差別"})
    kt_item = _cai_item(file="src/App/Old.kt", start=4, end=4, code="val y = 3")
    _cai_commit(b.root, {"note.txt": "x"})
    b.cli("--template")
    sent = _cai_send(b.root, b.fake, {"P1": [_cai_swap(2, op="<"), kt_item]})
    check("S25 收答案:Kotlin 還是要跑就照教,另外講 C# 不跑", "--run(放背景)" in sent.stdout and _CAI_CS_TEXT in sent.stdout, sent.stdout)
    stats = b.cli("--stats").stdout
    check("S25 統計只數 C# 的", f"{_CAI_CS_TEXT},想好的 {sum(v['file'] == _CS_MAIN for v in _cai_state(b.root)['variants'])} 個沒跑測試" in stats, stats)
    tried, seen = [], []
    group = NS(prof="kotlin-junit", watch=["t"], why="", notes=[], label="k", prepare=lambda left: None)

    def groups(*a):
        seen.append(a[-1])
        return [group], "st"
    r = b.cli("--run", patch={"_cai_groups": groups, "_cai_try": lambda v, *a: tried.append(v["file"]) or [m.CAUGHT]})
    got = {v["file"]: v["result"] for v in _cai_state(b.root)["variants"]}
    check("S25 一起跑:只換 Kotlin 那個,C# 一個都沒換、也沒有被記成沒跑到", tried == ["src/App/Old.kt"] and seen == [True] and got == {_CS_MAIN: None, "src/App/Old.kt": "caught"} and r.returncode == 0, (tried, seen, got, r.stdout, r.stderr))
    check("S25 這次跑 1 個、C# 另外講", "這次跑 1 個" in r.stdout and "C# 設定成不跑" in r.stdout, r.stdout)
