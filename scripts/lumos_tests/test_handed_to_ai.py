# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_handed_to_ai:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 人把題目交給 AI 決定(Projects/交給AI決定的回答_計劃)═══
# 判準來源:計劃〈預期值表〉各列(輸入照抄、預期照抄)。
_HD_TEXT = "(第 1 批第 3 題)每人最多幾堂;A 3 堂、B 不限;建議 A"
_HD_SRC = "先照 A:每人最多 3 堂;沒選 B:不限"


def _hd_quote(asks=None, say="第三題你先弄", n=4, head=None):
    """一筆交給 AI 的原話。asks:{題號: 題目};head 給了就換掉標頭後面那一段。"""
    asks = {"Q3": _HD_TEXT} if asks is None else asks
    tail = " 交給AI " + "、".join(asks) if head is None else head
    return f"- [Q{n}] 使用者 2026-12-16{tail}\n  > {say}\n" + "".join(f"  (問的是:{q} {t})\n" for q, t in asks.items())


def _hd_pq(*items):
    """開頭欄位那幾行;一題一個 dict。"""
    out = "pending_questions:\n"
    for it in items:
        out += "".join(("  - " if i == 0 else "    ") + f"{k}: {v}\n" for i, (k, v) in enumerate(it.items()))
    return out


def _hd_q(qid="Q3", text=_HD_TEXT, status="待人", **kw):
    return {"id": qid, "text": text, "class": "規則", "stage": "驗證", "status": status, **kw}


def _hd_plan(*items, quotes=None, **kw):
    body = _so_plan_text(quotes=_hd_quote() if quotes is None else quotes, clauses=kw.pop("clauses", _SO_C), **kw)
    return body.replace("\n---\n# P\n", "\n" + (_hd_pq(*items) if items else "") + "---\n# P\n", 1)


class _HdRepo:
    """一份計劃的暫存專案;離開時刪掉。"""

    def __init__(self, plan, **kw):
        self.d, self.v = _so_repo(plan, **kw)
        self.p = self.v / "Projects" / "P_計劃.md"

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        import shutil
        shutil.rmtree(self.d, ignore_errors=True)

    def set(self, *pairs, qid="Q3"):
        return run(self.v, "question-set", "P_計劃", qid, *pairs)

    def hand(self, *pairs, qid="Q3", undo="設定值", source=_HD_SRC):
        return self.set("status=交給AI", f"undo={undo}", f"source={source}", *pairs, qid=qid)

    def gate(self):
        return run(self.v, "spec-gate", "P_計劃", "--no-run")

    def origin(self, *a):
        return run(self.v, "spec-origin", "P_計劃", *a)


def _hd_gate_part(r):
    """規格閘裡待決問題那一道 → (回傳碼或 None, 印出來的字)。"""
    import contextlib
    import io
    m, buf = _load_lumos_inproc(), io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m._spec_gate_pending(m.Env(r.v), r.d, "Projects/P_計劃.md", read(r.p))
    return rc, buf.getvalue()


def _hd_done(qid="Q3", text=_HD_TEXT, **kw):
    """已經交給 AI、合格的一題。"""
    return _hd_q(qid, text, "交給AI", **{"undo": "設定值", "source": _HD_SRC, **kw})


def t_handed_records():
    """[交給 AI S1] 補齊三樣就寫得進去、讀得回來;question-add 也能直接加。
    翻紅釘:狀態或欄位不收 → 前兩條紅;question-add 沒接旗標 → 最後一條紅。"""
    with _HdRepo(_hd_plan(_hd_q())) as r:
        got = r.hand()
        check("S1 回 0", got.returncode == 0, got.stdout + got.stderr)
        m = _load_lumos_inproc()
        _p, qs, errs = m.pq_parse(*m._pq_fm_of_text(read(r.p)))
        q = qs[0] if qs else {}
        check("S1 讀回來狀態與欄位都一樣", not errs and (q.get("status"), q.get("undo"), q.get("source"), q.get("text")) == ("交給AI", "設定值", _HD_SRC, _HD_TEXT), str((qs, errs)))
    with _HdRepo(_hd_plan(quotes=_hd_quote({"Q1": "顏色用哪個;A 藍、B 綠;建議 A"}))) as r:
        got = run(r.v, "question-add", "P_計劃", "顏色用哪個;A 藍、B 綠;建議 A", "--class", "畫面", "--stage", "實作", "--status", "交給AI", "--undo", "畫面", "--source", "先照 A:藍;沒選 B:綠")
        check("S1 question-add 直接加", got.returncode == 0 and "undo: 畫面" in read(r.p), got.stdout + got.stderr)


def t_handed_refuses():
    """[交給 AI S2] 每一種不收的情形各回 2、講出原因,計劃一個位元組都不變;正當的寫法照收。
    翻紅釘:逐條拿掉擋的那一道 → 對應那幾列各自紅;補充字改成片段比 → dropdown 那列紅;連沒選的那一段一起掃 → 「沒選直接刪掉」那列紅;從第一個「;沒選」切 → 「空一格」那列紅;沒選後面不用空格 → 「只有;沒選的」那列紅;空行就不收後面的問的是 → 「空一行」那列紅;問的是改成包含就算 → VIP 那列紅。"""
    def one(nm, items, quotes, pairs, want, why="", qid="Q3", **kw):
        with _HdRepo(_hd_plan(*items, quotes=quotes)) as r:
            old = r.p.read_bytes()
            got = r.hand(*pairs, qid=qid, **kw)
            check(f"S2 {nm}:回 {want}", got.returncode == want, got.stdout + got.stderr)
            if want:
                check(f"S2 {nm}:講出原因", why in got.stderr and "留 待人" in got.stderr, got.stderr)
                check(f"S2 {nm}:計劃不變", r.p.read_bytes() == old, "")
    with _HdRepo(_hd_plan(_hd_q())) as r:
        old = r.p.read_bytes()
        for nm, pairs, why in (("缺 undo", ["status=交給AI", f"source={_HD_SRC}"], "畫面、設定值、程式規則"), ("缺 source", ["status=交給AI", "undo=畫面"], "source")):
            got = r.set(*pairs)
            check(f"S2 {nm}:回 2、講出原因、計劃不變", got.returncode == 2 and why in got.stderr and r.p.read_bytes() == old, got.stderr)
    for u in ("改回舊值就好", "設定"):
        one(f"undo 是「{u}」", [_hd_q()], None, [], 2, "畫面、設定值、程式規則", undo=u)
    one("標了不可逆", [_hd_q(irreversible="true")], None, [], 2, "不可逆")
    one("標了卡住", [_hd_q(blocking="true")], None, [], 2, "阻塞")
    for word, text in (("退款", "幾天內可以退款"), ("刪", "要不要刪掉舊訂單"), ("推播", "幾點發推播給會員"), ("delete", "要不要 \uff44\uff45\uff4c\uff45\uff54\uff45 舊檔"), ("DROP", "要不要 DROP 舊表")):
        one(f"題目有「{word}」", [_hd_q(text=text)], _hd_quote({"Q3": text}), [], 2, word)
    t = "dropdown 選單放哪"
    one("英文照整個字比", [_hd_q(text=t)], _hd_quote({"Q3": t}), [], 0)
    t = "超過一年的舊訂單怎麼處理"
    one("要先做的那一段是刪掉", [_hd_q(text=t)], _hd_quote({"Q3": t}), [], 2, "刪", source="先照 A:直接刪掉舊訂單;沒選 B:隱藏")
    one("沒選的那一段才是刪掉", [_hd_q(text=t)], _hd_quote({"Q3": t}), [], 0, source="先照 B:隱藏;沒選 A:直接刪掉")
    t = "匯入清單裡沒勾的項目怎麼辦"
    for nm, src, why in (("做法裡自己有「;沒選」", "先照 A:只留勾的;沒選的直接刪掉;沒選 B:全部保留", "刪"), ("做法裡有空一格的「;沒選」", "先照 A:只留勾的;沒選 直接刪掉;沒選 B:全部保留", "刪"),
                         ("沒寫另一個、只有「;沒選的…」", "先照 A:只留勾的;沒選的直接刪掉", "先照 <做法>")):
        one(nm, [_hd_q(text=t)], _hd_quote({"Q3": t}), [], 2, why, source=src)
    one("另一個做法裡有「;沒選的刪掉」", [_hd_q(text=t)], _hd_quote({"Q3": t}), [], 0, source="先照 A:全部保留;沒選 B:只留勾的;沒選的刪掉")
    one("沒選的有兩個、寫在同一段,用全形分號", [_hd_q(text=t)], _hd_quote({"Q3": t}), [], 0, source="先照 A:全部保留\uff1b沒選 B:直接刪掉、C:隱藏")
    one("source 沒照固定寫法", [_hd_q()], None, [], 2, "寫法不對的照上面改好再登記", source="照建議")
    one("沒有原話把這一題交給 AI", [_hd_q()], _hd_quote({"Q5": "別題"}), [], 2, "沒有")
    one("標頭有、下面沒有這一題的問的是", [_hd_q()], _hd_quote({}, head=" 交給AI Q3"), [], 2, "問的是")
    one("那一筆缺引用行", [_hd_q()], "- [Q4] 使用者 2026-12-16 交給AI Q3\n  (問的是:Q3 " + _HD_TEXT + ")\n", [], 2, "沒有")
    vip, short = "VIP 每人最多幾堂", "每人最多幾堂"
    both = [_hd_q("Q3", vip), _hd_q("Q5", short)]
    one("都交給你,拿沒列到的那一題來登記", both, _hd_quote({"Q3": vip}, say="都交給你"), [], 2, "沒有", qid="Q5")
    one("題號補上、照抄別題的題目", both, _hd_quote({"Q3": vip, "Q5": vip}, say="都交給你"), [], 2, "問的是", qid="Q5")
    two = {"Q3": vip, "Q5": short}
    one("兩行問的是中間空一行", both, _hd_quote(two, say="都交給你").replace(")\n  (問的是:Q5", ")\n\n  (問的是:Q5"), [], 0, qid="Q5")
    one("都交給你,列到的那一題", both, _hd_quote({"Q3": vip}, say="都交給你"), [], 0)


def _hd_values(*vals, clause="S2", body="- [S2] 當顯示清單,系統 應 照規定的數量 [test:t2]\n"):
    """預期值表寫死幾個值的計劃用的 (clauses, table)。"""
    return _SO_C.strip("\n") + "\n" + body, "".join(f"| {clause} | 第 {i} 種 | 顯示 {v} 筆 | 沒寫 |\n" for i, v in enumerate(vals, 1))


def _hd_ids(r):
    """現在的清單 → [(題號, 值)…](先問的在前)。"""
    import json as _j
    got = _j.loads(r.origin("--json").stdout)
    return [(x["id"], x["values"][0]["value"]) for x in [*got["ask"], *got["rest"]]], got


def t_handed_hand_edited():
    """[交給 AI S3] 手改出來的、原話後來被刪的:健檢講出這一題,規格閘 ✗ 回 1。翻紅釘:規格閘不問規則 → 回傳碼那條紅。"""
    bad = {k: v for k, v in _hd_done().items() if k != "undo"}
    for nm, plan in (("沒有 undo", _hd_plan(bad)), ("原話被刪掉", _hd_plan(_hd_done(), quotes=_SO_Q))):
        with _HdRepo(plan) as r:
            lint = run(r.v, "lint", "P_計劃")
            check(f"S3 {nm}:健檢講出 Q3", "待決問題 Q3" in lint.stdout, lint.stdout[-600:])
            rc, out = _hd_gate_part(r)
            check(f"S3 {nm}:規格閘那一道印 ✗、回 1、講怎麼改回去", rc == 1 and "✗ Q3" in out and "question-set 'Projects/P_計劃.md' Q3 status=待人" in out and "✓" not in out, out)
            g = r.gate()
            check(f"S3 {nm}:整支規格閘停在這裡", g.returncode == 1 and "Q3 不能算交給 AI 決定" in g.stdout and "條款綁定" not in g.stdout, g.stdout[-900:])
    with _HdRepo(_hd_plan(_hd_done())) as r:
        rc, out = _hd_gate_part(r)
        check("S3 合格的那一道放行", rc is None and "✗" not in out and "待決問題 Q3" not in run(r.v, "lint", "P_計劃").stdout, out)


def t_handed_is_not_consent():
    """[交給 AI S4] 交出去的那筆原話裡的值不算人說的、不能當依據、不進列決定的材料;跟題目狀態、清單讀不讀得懂無關。
    翻紅釘:讀原話的那一支不把它拿出去 → 前五條全紅;標頭沒寫的也拿掉 → 最後一條紅。"""
    say = "要 50 還是 80 我不知道,你先弄"
    cl = _SO_C.strip("\n") + "\n- [S2] 當名單超過上限,系統 應 最多收 50 筆 [test:t2]\n"
    table = "| S2 | 人多 | 收 50 筆 | Q4「要 50 還是 80」 |\n"
    m = _load_lumos_inproc()
    h, plain = _hd_quote(say=say), _hd_quote(say=say, head="")
    vid = "v-12345678"
    for nm, quotes, item, human in (
            ("交給 AI", h, _hd_done(), False), ("登記被擋、題目還是待人", h, _hd_q(), False), ("清單讀不懂", h, _hd_q(blocking="True"), False),
            ("先前說過不要 50", f"- [Q1] 使用者 2026-12-16 答 {vid} 另有說法「50」\n  > 不要 50\n" + h, _hd_done(), False), ("標頭沒寫交給 AI", plain, _hd_q(), True)):
        with _HdRepo(_hd_plan(item, quotes=quotes, clauses=cl, table=table)) as r:
            ids, _got = _hd_ids(r)
            row = next(x for x in m._es_view(read(r.p), lambda _p: (None, "", ""))["rows"] if x["clause"] == "S2")      # 來源欄怎麼判這一格(不看計劃建立日)
            check(f"S4 {nm}:50 {'算' if human else '不算'}人說的", (row["kind"] == "human") is human and ("50" in [v for _i, v in ids]) is not human, str((row, ids)))
            if not human:
                check(f"S4 {nm}:講出為什麼不能當依據", row["kind"] == "bad" and any("交給AI" in w for w in row["why"]), str(row))
    with _HdRepo(_hd_plan(_hd_done(), quotes=_SO_Q.strip("\n") + "\n" + h)) as r:
        out = r.origin("--decisions", "before").stdout
        check("S4 列決定的材料沒有這一句", "# 材料" in out and "你先弄" not in out, out[-900:])
        check("S4 選擇點草稿不標成人說的", m._choice_draft_origin({"plans": ["p"]}, {"plan": "p", "where": "需求原話", "quote": "要 50 還是 80"}, read(r.p)) == "ai", "")
        env = m.Env(r.v)
        check("S4 那一題不算結了", not m._pq_settled(env, "Projects/P_計劃.md", {"status": "交給AI"}), "")


def t_handed_stays_visible():
    """[交給 AI S5] 三處各列每一題、先照什麼、之後要換的是什麼;同時有阻塞題時兩件都講。
    翻紅釘:任一處不印 → 那一處的紅;印在阻塞擋下之後 → 規格閘那條紅;階段清單不列 → 最後一條紅。"""
    t2 = "一頁幾筆"
    items = (_hd_done(), _hd_done("Q5", t2, undo="畫面", source="先照 A:20 筆;沒選 B:50 筆"), _hd_q("Q6", "誰有帳號", stage="架構", blocking="true"))
    with _HdRepo(_hd_plan(*items, quotes=_hd_quote({"Q3": _HD_TEXT, "Q5": t2}))) as r:
        def shows(out):
            q3 = next((ln for ln in out.splitlines() if "Q3 " in ln and "先照 A:每人最多 3 堂" in ln), "")
            q5 = next((ln for ln in out.splitlines() if "Q5 一頁幾筆" in ln and "20 筆" in ln), "")
            return "交給 AI 決定 2 題" in out and "改設定值" in q3 and "改畫面" in q5 and "原話 Q4「第三題你先弄」" in q3
        g = r.gate()
        check("S5 規格閘列兩題,同時講卡住那一題、回 1", shows(g.stdout) and "Q6" in g.stdout and "標阻塞" in g.stdout and "question-set 'Projects/P_計劃.md' Q<n> status=已決" in g.stdout and g.returncode == 1, g.stdout[-1200:])
        o = r.origin().stdout
        check("S5 spec-origin 列兩題、講怎麼改口", shows(o) and "status=已決" in o, o[-1200:])
        _so_git(r.d, "add", "-A")
        _so_git(r.d, "commit", "-q", "-m", "plan")
        m = _load_lumos_inproc()
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m._pq_push_remind(m.Env(r.v), r.d, os.path.relpath(r.v, r.d), [os.path.relpath(r.p, r.d)], "main..HEAD")
        check("S5 推送前列兩題", shows(buf.getvalue()), buf.getvalue()[-900:])
        s = run(r.d, "pitfalls", str(r.p), "--repo", str(r.d), "--stage", "驗證").stdout
        check("S5 階段提問列在還沒結的清單", "[Q3]" in s and "[Q5]" in s, s[-600:])


def t_handed_tool_list_untouched():
    """[交給 AI S6] 把題目交給 AI 不會動到工具清單:出處報告的每一份清單、題數、先後,跟同一題還是待人時一個字都不差;交給 AI 那一段另外印。
    翻紅釘:交給 AI 的題從工具清單拿掉任何一題、改了先問的五題、或人讀版有這種題就不印清單 → 紅。"""
    import json as _j
    cl, tb = _hd_values("41", "42", "43", "44", "45", "46", "3000")
    q = _SO_Q.strip("\n") + "\n" + _hd_quote()
    seen = []
    # 兩個欄位先寫好:登記時只換狀態、不多出行,下面印的「第幾行」才能一起比
    with _HdRepo(_hd_plan(_hd_q(undo="設定值", source=_HD_SRC), quotes=q, clauses=cl, table=tb)) as r:
        _t, lid, _r = _sd_mat(r.v, "before")
        _sd_rec(r.d, r.v, lid, [_sd_row(sit=f"第 {i} 種情況", now=f"做法 {i}") for i in range(1, 7)])
        for _step in ("待人", "交給 AI"):
            got = _j.loads(r.origin("--json").stdout)
            seen.append((got.pop("handed", None), got, r.origin("--all").stdout))
            done = r.hand()
        check("S6 登記成功、那一段有列出來", done.returncode == 0 and seen[0][0] is None and [h["id"] for h in seen[1][0]] == ["Q3"], done.stderr + str(seen[1][0]))
        check("S6 工具清單兩份都有題可比", len(seen[0][1]["decisions"]["ask"]) == 5 and len(seen[0][1]["decisions"]["rest"]) == 8, str(seen[0][1]["decisions"])[:900])
        check("S6 機讀版其他欄位一個字都不差", seen[0][1] == seen[1][1], str(seen[1][1])[:900])
        old, new = (s[2].splitlines() for s in seen)
        at = next((i for i, ln in enumerate(new) if "交給 AI 決定 1 題" in ln), len(new))
        check("S6 人讀版拿掉交給 AI 那三行,跟原本一行不差", new[:at] + new[at + 3:] == old and len(new) == len(old) + 3 and "人改口" in new[at + 2], "\n".join(new)[:900])


def t_handed_only_quote_is_counted():
    """[交給 AI S4] 計劃裡只有交給 AI 的原話:出處報告講有幾筆、為什麼不算,不說成格式不對;規格閘照「還沒放原話」提醒;太長的原話截掉要講。
    翻紅釘:不另外講 → 第一條紅;規格閘照舊當有原話 → 第二條紅;無聲截掉 → 第三、四條紅。"""
    long = "你先弄" + "很長" * 150
    with _HdRepo(_hd_plan(_hd_done(), quotes=_hd_quote(say=long))) as r:
        out, g = r.origin().stdout, r.gate().stdout
        check("S4 講有一筆是交給 AI 的、不說格式不對", "需求原話:0 筆算數;另有 1 筆是把決定交給 AI,不算人說過的話" in out and "沒有照格式寫的原話" not in out, out[:600])
        check("S4 規格閘照樣提醒還沒有原話", "裡還沒有算數的原話" in g, g[-900:])
        check("S5 截掉的原話講共幾字", f"…(共 {len(long)} 字,看計劃)" in out, out[-900:])
    ask, src = "一頁幾筆" + "選項" * 230, "先照 A:20 筆" + "說明" * 240 + ";沒選 B:50 筆"
    with _HdRepo(_hd_plan(_hd_done(text=ask, source=src), quotes=_hd_quote({"Q3": ask}))) as r:
        out = r.origin().stdout
        check("S5 截掉的題目與做法各講共幾字", f"…(共 {len(ask)} 字,看計劃) — 先照" in out and f"…(共 {len(src)} 字,看計劃);之後要換" in out, out[-1900:])


def t_handed_unreadable_list():
    """[交給 AI S5] 開頭欄位讀不懂、內文有交給 AI 的原話:出處報告講第幾行、叫人跑健檢;沒有這種原話就不講。翻紅釘:不分有沒有都講 → 第二條紅。"""
    broken = _hd_q(blocking="True")
    with _HdRepo(_hd_plan(broken)) as r:
        out = r.origin().stdout
        check("S5 清單讀不懂時講出來", "待決問題清單讀不懂(第" in out and "lumos lint 'Projects/P_計劃.md'" in out, out[-600:])
        check("S5 規格閘印的健檢指令照貼得上去", "lumos lint 'Projects/P_計劃.md'" in _hd_gate_part(r)[1], "")
    with _HdRepo(_hd_plan(broken, quotes=_SO_Q)) as r:
        check("S5 沒有這種原話就不講", "待決問題清單讀不懂" not in r.origin().stdout, "")


def t_handed_change_of_mind():
    """[交給 AI S7] 還是交給 AI 時,工具清單上的題照樣用 --answer 登記;改成已決之後不再列,舊原話與 undo 還在。翻紅釘:已決還列 → 第二條紅。"""
    cl, tb = _hd_values("41", "42")
    with _HdRepo(_hd_plan(_hd_q(), clauses=cl, table=tb)) as r:
        first = _hd_ids(r)[0][0]
        r.hand()
        a = r.origin("--answer", first[0], "--quote=就用這個", "--as-is")
        check("S7 工具清單上的題用 --answer 登記:回 0、記下那個值", a.returncode == 0 and f"答 {first[0]} 照這樣「{first[1]}」" in read(r.p), a.stdout + a.stderr)
        run(r.v, "decision-add", "P_計劃", "每人最多 3 堂", "--decided", "2026-12-16")
        b = r.set("status=已決", "decision=#d1")
        out = r.gate().stdout + r.origin().stdout
        check("S7 改成已決:回 0、不再列", b.returncode == 0 and "交給 AI 決定 1 題" not in out, b.stderr + out[-900:])
        txt = read(r.p)
        check("S7 舊原話與 undo 還在", "第三題你先弄" in txt and "undo: 設定值" in txt, txt[:900])
        m = _load_lumos_inproc()

        def old_errs():
            with _sd_swap(m, PQ_STATUSES=tuple(s for s in m.PQ_STATUSES if s != "交給AI"), _PQ_KEYS=tuple(k for k in m._PQ_KEYS if k != "undo")):
                return m.pq_parse(*m._pq_fm_of_text(read(r.p)))[2]
        check("S7 改口過、undo 還在時舊版讀不懂(不然下一條沒有在測)", bool(old_errs()), "")
        c = r.set("undo=")
        check("S7 照〈回退〉清掉 undo:回 0、狀態不變、舊版讀得懂", c.returncode == 0 and "status: 已決" in read(r.p) and not old_errs(), c.stderr + str(old_errs()))


def t_handed_old_reader():
    """[交給 AI S8] 不認得新寫法的舊版:清單讀不懂、規格閘回 1,那筆原話不算數、裡面的值不算人說的。
    拿掉新狀態、新欄位、新標頭的讀法當舊版。翻紅釘:標頭改成舊版也讀得懂的寫法 → 後兩條紅。"""
    import contextlib
    import io
    m = _load_lumos_inproc()
    plan = _hd_plan(_hd_done(), quotes=_hd_quote(say="要 50 還是 80 我不知道,你先弄"))
    old = m._SO_QHEAD_PAT.replace(m._SO_HANDED_PAT, "")
    check("S8 新標頭的讀法拿得掉(不然這支沒有在測舊版)", old != m._SO_QHEAD_PAT, "")
    with _sd_swap(m, PQ_STATUSES=tuple(s for s in m.PQ_STATUSES if s != "交給AI"), _PQ_KEYS=tuple(k for k in m._PQ_KEYS if k != "undo"), _SO_QHEAD_PAT=old), _HdRepo(plan) as r:
        _p, _qs, errs = m.pq_parse(*m._pq_fm_of_text(plan))
        check("S8 清單讀不懂", bool(errs), str(errs))
        with contextlib.redirect_stdout(io.StringIO()):
            rc = m._spec_gate_pending(m.Env(r.v), r.d, "Projects/P_計劃.md", plan)
        check("S8 規格閘那一道回 1", rc == 1, str(rc))
        _has, ok, bad = m._so_quotes(plan)
        check("S8 那筆原話列在不算數", (ok, [b["id"] for b in bad]) == ([], ["Q4"]), str((ok, bad)))
        check("S8 裡面的值不算人說的", not m._so_human_source(ok).sets["num"], "")


def t_handed_absent_unchanged():
    """[交給 AI S9] 沒有這種題的計劃:規格閘那一段恰好原本那一行,兩支的輸出都不提。翻紅釘:0 題也印一行 → 兩條都紅。"""
    items = (_hd_q("Q1", "甲", "自答", source="AI 定:甲"), _hd_q("Q2", "乙"), _hd_q("Q3", "丙", "已決", decision='"#d1"'))
    plan = _hd_plan(*items, quotes=_SO_Q).replace("pending_questions:", "decisions:\n  - id: d1\n    content: 丙\n    decided: 2026-12-16\n    valid: true\npending_questions:", 1)
    with _HdRepo(plan) as r:
        g, o = r.gate(), r.origin()
        mine = [ln for ln in g.stdout.splitlines() if ln.startswith("[spec-gate] 待決問題:")]
        check("S9 規格閘恰好一行", mine == ["[spec-gate] 待決問題: ✓ — 3 題,沒有擋進實作的"], str(mine))
        check("S9 兩支都不提", "交給 AI" not in g.stdout + o.stdout and "handed" not in r.origin("--json").stdout, "")
