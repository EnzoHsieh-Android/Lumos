# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_expected_source:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 計劃的預期結果寫是誰定的(Projects/預期結果寫是誰定的_計劃)═══
# 判準來源:計劃〈預期值表〉各列(輸入照抄、預期照抄)與 governance/eval/expected-source-2026-12/three-rules.md 讀表那張表。
_EX_ON = "2026-12-01"      # 測試用的生效日:_so_plan_text 預設的 2026-12-16 算新計劃
_EX_CL = "- [S1] 當甲時,系統應乙。 [manual:打開看一次]\n- [S2] 當丙時,系統應丁。 [manual:打開看一次]\n- [S3] 當戊時,系統應照舊。 [manual:打開看一次]\n"
_EX_BACK = "\n## 回退\n\n- 還原這一個提交就回到原本的樣子,沒有資料要收拾,也沒有要通知的人。\n"
_EX_HEAD = "| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n"


def _ex_q(n, txt, head="", tail="", day="2026-12-20", who="主人"):
    return f"- [Q{n}] {who} {day}{head}{tail}\n  > {txt}\n"


_EX_Q1 = _ex_q(1, "每頁 50 筆")


def _ex_view(quotes, rows, old=None, clauses=_EX_CL, raw=None):
    """直接讀一份計劃的來源欄。rows 是資料列;raw 給了就取代整節〈預期值表〉;old:{路徑: 舊程式}。"""
    m = _load_lumos_inproc()

    def read(path):
        if old is None:
            return None, "unread", "查不了:算不出改動前是哪一版"
        return (old[path], "", "") if path in old else (None, "bad", f"舊程式沒有:改動前沒有 {path} 這支檔(或讀不到)")
    text = "# P\n\n## 需求原話\n\n" + quotes + "\n## 驗收條款\n\n" + clauses + "\n" + (raw if raw is not None else "## 預期值表\n\n" + _EX_HEAD + rows)
    return m._es_view(text, read)


def _ex_row(src, cid="S1", inp="第一頁", exp="列出 50 筆"):
    return f"| {cid} | {inp} | {exp} | {src} |\n"


def _ex_one(quotes, src, **kw):
    """一格來源 → (哪一類, 原因接成一句)。"""
    r = _ex_view(quotes, _ex_row(src), **kw)["rows"][0]
    return r["kind"], ";".join(r["why"])


class _ex_new:
    """開一份新計劃的臨時專案,離開時清掉、環境還原。since 給 None 就照程式裡的生效日。"""

    def __init__(self, quotes=_EX_Q1, table="", clauses=_EX_CL, since=_EX_ON, created="2026-12-16", extra="", base=None, new=None, **kw):
        self.since = since
        self.args = (_so_plan_text(quotes=quotes, clauses=clauses, table=table, created=created, **kw) + _EX_BACK + extra, base, new)

    def __enter__(self):
        self.was = _os_mod.environ.get("LUMOS_EXPECTED_SOURCE_SINCE")
        if self.since is None:
            _os_mod.environ.pop("LUMOS_EXPECTED_SOURCE_SINCE", None)
        else:
            _os_mod.environ["LUMOS_EXPECTED_SOURCE_SINCE"] = self.since
        self.d, self.v = _so_repo(*self.args)
        self.plan = self.v / "Projects" / "P_計劃.md"
        self.rows_file = self.d / "governance" / "spec-decisions" / "P_計劃.rows.jsonl"
        return self

    def __exit__(self, *_a):
        import shutil
        shutil.rmtree(self.d, ignore_errors=True)
        if self.was is None:
            _os_mod.environ.pop("LUMOS_EXPECTED_SOURCE_SINCE", None)
        else:
            _os_mod.environ["LUMOS_EXPECTED_SOURCE_SINCE"] = self.was

    def run(self, *a, rc=0):
        return run_inproc(*a, vault=self.v, expect_rc=rc)

    def origin(self, *a, rc=0):
        return self.run("spec-origin", "P_計劃", *a, rc=rc)

    def js(self):
        import json as _j
        return _j.loads(self.origin("--json").stdout)

    def gate(self, rc=None):
        return self.run("spec-gate", "P_計劃", "--no-run", rc=rc)

    def edit(self, old, new):
        t = self.plan.read_text(encoding="utf-8")
        assert t.count(old) >= 1, old
        self.plan.write_text(t.replace(old, new), encoding="utf-8")

    def ledger(self):
        return [e for e in _ck_gov(self.d, gate="spec-gate") if e.get("kind") == "expected-source"]

    def material(self, rc=0):
        """出逐列看的材料 → (材料, 清單編號, 結果)。"""
        r = self.origin("--decisions", "rows", rc=rc)
        k = re.search(r"清單 ([0-9a-f]{12})", r.stderr)
        return r.stdout, k and k.group(1), r

    def record(self, lid, ans, rc=0):
        import json as _j
        p = Path(f"{self.d}-ans.json")
        p.write_text(ans if isinstance(ans, str) else _j.dumps(ans, ensure_ascii=False), encoding="utf-8")
        try:
            return self.origin("--record", str(p), "--list", lid, rc=rc)
        finally:
            p.unlink()

    def judge(self, **verdicts):
        """出材料、照輸入欄給判讀(沒給的判 yes)、收件。"""
        _t, lid, _r = self.material()
        rid = {r["rid"]: verdicts.get(r["input"], "yes") for r in self.js()["source"]["rows"]}
        import json as _j
        lst = _j.loads((self.d / ".lumos" / "note-audit" / "spec-decisions" / f"{lid}.json").read_text(encoding="utf-8"))
        return self.record(lid, {"rows": [{"id": i, "verdict": rid[i], "other": "" if rid[i] == "yes" else "改成別的做法也符合那句話"} for i in lst["rows"]],
                                 "left": [{"id": i, "verdict": "hidden", "example": ""} for i in lst["left"]]})


def _ex_part(out, head):
    """輸出裡含 head 的那一行到下一個不縮排的行為止。"""
    ls = out.splitlines()
    i = next((k for k, ln in enumerate(ls) if head in ln), None)
    if i is None:
        return ""
    j = next((k for k in range(i + 1, len(ls)) if ls[k] and not ls[k].startswith(" ")), len(ls))
    return "\n".join(ls[i:j])


_EX_ASKED = _ex_q(5, "A", " 答 d-0123abcd 另有說法") + "  (問的是:一次折完嗎)\n  (選項 A:一次折完)\n  (選項 B:分三次折)\n  (當時的做法不在選項裡,這一題回的是 A)\n"


def t_expsrc_kinds():
    """[預期結果 S1] 四種寫法各分到對的那一類;一格好幾筆取最弱的。
    翻紅釘:取最弱寫成取第一筆 → 「混著寫」那條紅;AI 定的「沒選」收在第一個引號 → 巢狀引號那條紅。"""
    q = _EX_Q1 + _EX_ASKED
    v = _ex_view(q, _ex_row("Q1「每頁 50 筆」") + _ex_row("AI 定:沒選「80 筆」,一頁看得完", inp="第二頁") + _ex_row("待問:要不要分頁", inp="第三頁"))
    m = _load_lumos_inproc()
    check("S1 引句存在 1、AI 定 1、還要問人 1", m._es_counts(v["rows"]) == "引句存在 1、AI 定 1、還要問人 1" and not v["unread"], str(v["rows"]))
    old = {"src/a.py": "LIMIT = 50\n"}
    for name, src, want in (("引舊程式", "`src/a.py`「LIMIT = 50」", "before"), ("混著寫取最弱", "Q1「每頁 50 筆」;`src/a.py`「LIMIT = 50」", "before"), ("對調也一樣", "`src/a.py`「LIMIT = 50」;Q1「每頁 50 筆」", "before"),
                            ("引選中的選項", "Q5「一次折完」", "agreed"), ("原話加選項取同意", "Q1「每頁 50 筆」;Q5「一次折完」", "agreed"), ("全形冒號、逗號、分號", "AI 定\uff1a沒選「80 筆」\uff0c一頁看得完", "ai"),
                            ("沒選裡面還有引號", "AI 定:沒選「顯示「金額不足」」,畫面太擠了", "ai"), ("引句去掉空白再比", "Q1「每頁50筆」", "human"), ("有一筆不合整列不合", "Q1「每頁 50 筆」;Q9「每頁 50 筆」", "bad"),
                            ("不合的寫在前面也一樣", "Q9「每頁 50 筆」;`src/a.py`「LIMIT = 50」", "bad")):
        check(f"S1 {name}", _ex_one(q, src, old=old)[0] == want, str(_ex_one(q, src, old=old)))
    for name, src, want in (("原話加查不了的片段 → 沒查", "Q1「每頁 50 筆」;`src/a.py`「LIMIT = 50」", "unread"), ("選中的選項加查不了的片段 → 沒查", "Q5「一次折完」;`src/a.py`「LIMIT = 50」", "unread"), ("查不了加不合 → 寫法不對", "`src/a.py`「LIMIT = 50」;Q9「每頁 50 筆」", "bad")):
        check(f"S1 {name}", _ex_one(q, src)[0] == want, str(_ex_one(q, src)))
    with _ex_new(table=_ex_row("Q1「每頁 50 筆」") + _ex_row("`app/A.kt`「val top = 50」", inp="第二頁"), base={"app/A.kt": "val top = 50\n"}, new={"app/A.kt": "val top = 60\n", "app/New.kt": "val cap = 70\n"}) as x:
        rows = x.js()["source"]["rows"]
        check("S1 ★整條路★ 引舊程式真的去讀主線那一版", [r["kind"] for r in rows] == ["human", "before"], str(rows))
        for path, frag in (("app/A.kt", "val top = 60"), ("app/New.kt", "val cap = 70")):
            t = x.plan.read_text(encoding="utf-8")
            x.edit("`app/A.kt`「val top = 50」", f"`{path}`「{frag}」")
            r = x.js()["source"]["rows"][1]
            check(f"S1 工作目錄才有的 {path}「{frag}」不算原本就這樣", r["kind"] == "bad" and r["why"][0].startswith("舊程式沒有"), str(r))
            x.plan.write_text(t, encoding="utf-8")
        tr = x.run("spec-trace", "P_計劃", rc=None).stdout
        check("S1 spec-trace 印來源欄各幾列,沒有列的條款講出來", "來源欄:引句存在 1、原本就這樣 1" in tr and "表裡沒有這一條" in tr and "AI 補的" not in tr, tr)
        rep = x.origin().stdout
        check("S1 條款底下印各類幾列,不再說人說的或 AI 補的", "S1 來源欄:引句存在 1、原本就這樣 1" in rep and "S2 表裡沒有這一條" in rep and "S1 AI 補的" not in rep, rep)


def t_expsrc_names_bad_rows():
    """[預期結果 S2] 改過字的引句、錯的編號、不存在的編號、被取代的、交給 AI 的、只有代號的、舊程式沒有的、散文,各講得出是哪一種。
    翻紅釘:引句比對改成只看編號在不在 → 前兩條紅;讀到被取代的照算 → 那條紅。"""
    q = (_ex_q(1, "剛好五百也可以") + _ex_q(3, "限會員") + _ex_q(4, "滿 300 送券", "", " 被 Q6 取代") + _EX_ASKED + _ex_q(6, "改成滿 500") + _ex_q(7, "你先弄", " 交給AI Q3") + "  (問的是:Q3 上限多少)\n" + _ex_q(8, "1A 2B")
         + _ex_q(9, "要排隊", " 答 d-0123abce 另有說法") + _ex_q(10, "改抽籤", " 答 d-0123abce 另有說法"))
    for name, src, want in (("改過字", "Q1「剛好五百不可以」", "引句不在"), ("編號錯,講出在哪一筆", "Q3「剛好五百也可以」", "引句不在 Q3 的原文裡,在 Q1"), ("不存在的編號", "Q99「剛好五百也可以」", "沒有這一筆"),
                            ("引 Q4,Q4 標頭寫被取代", "Q4「滿 300 送券」", "被取代"), ("交給 AI 的那一筆", "Q7「你先弄」", "交給AI的"), ("只有代號", "Q8「1A 2B」", "只有代號"), 
                            ("引沒選的那個選項", "Q5「分三次折」", "引句不在 Q5 的選中的選項裡"), ("引句太短", "Q1「可」;Q1「剛好五百」", "引句太短"), ("登記過的代號引到代號本身", "Q5「A」;Q1「剛好五百」", "引句太短"), ("同一題後來又答過", "Q9「要排隊」", "後來改口"), ("散文", "產品討論時決定的", "看不懂"), ("少了沒選什麼", "AI 定:先這樣做就好", "看不懂"), ("沒選什麼只有一個字", "AI 定:沒選「無」,先這樣比較好懂", "看不懂"),
                            ("理由太短", "AI 定:沒選「折 60」,先這樣", "看不懂"), ("待問後面沒寫", "待問:分頁", "看不懂"), ("AI 定跟原話寫在同一格", "AI 定:沒選「折 60」,先這樣做;Q1「剛好五百也可以」", "看不懂"), ("引提案編號", "P1「剛好五百也可以」", "看不懂"),
                            ("片段不在", "`src/a.py`「LIMIT = 900」", "舊程式沒有"), ("那支檔不在", "`src/b.py`「LIMIT = 50」", "舊程式沒有")):
        got = _ex_one(q, src, old={"src/a.py": "LIMIT = 50\n"})
        check(f"S2 {name} → 點名「{want}」", got[0] == "bad" and got[1].startswith(want), str(got))
    broken = _EX_ASKED.replace("  > A\n", "  > 一次折完比較好\n").replace("這一題回的是 A", "這一題回的是 C")
    got = _ex_one(broken, "Q5「一次折完比較好」")
    check("S2 選項那幾行手改壞了 → 點名只有代號", got[0] == "bad" and got[1].startswith("只有代號"), str(got))
    two = _ex_q(1, "每頁 50 筆") + _ex_q(2, "超過要分頁顯示")
    for mark in ("、", ",", "\uff0c", " ", "和"):
        got = _ex_one(two, f"Q1「每頁 50 筆」{mark}Q2「分頁顯示」")
        check(f"S2 兩筆用「{mark}」隔開 → 講要用分號,不說引句不在", got[0] == "bad" and "用分號" in got[1] and "引句不在" not in got[1], str(got))
    got = _ex_one(two, "`src/a.py`「LIMIT = 50」、Q2「分頁顯示」", old={"src/a.py": "LIMIT = 50\n"})
    check("S2 先引舊程式、再用頓號接原話 → 一樣講要用分號", got[0] == "bad" and "用分號" in got[1], str(got))
    got = _ex_one(two, "Q1「每頁 50 筆」。")
    check("S2 格尾多了句號 → 講最後一個引號後面不能有字", got[0] == "bad" and "後面不能再有字" in got[1], str(got))
    check("S2 ★對照★ 引句裡真的有「…」、Q2「…」這串字 → 照樣引得了", _ex_one(_ex_q(1, "他寫「甲」、Q2「乙丙」就好"), "Q1「他寫「甲」、Q2「乙丙」就好」") == ("human", ""))
    check("S2 改口後的那一筆引得了", _ex_one(q, "Q10「改抽籤」")[0] == "human")
    got = _ex_one(q, "`src/a.py`「LIMIT = 50」")
    check("S2 算不出改動前是哪一版 → 沒查,不算寫錯", got == ("unread", "查不了:算不出改動前是哪一版"), str(got))
    m = _load_lumos_inproc()
    read = m._so_old_reader(".", "HEAD", m._so_deadline())
    check("S2 筆記、絕對路徑、往上層 → 不是程式檔", all(read(p)[1] == "bad" and read(p)[2].startswith("不是程式檔") for p in ("docs/a.md", "/etc/hosts", "../a.py")))
    late = m._so_old_reader(".", "HEAD", m._so_deadline() - 10_000)("scripts/lumos")
    check("S2 讀舊程式的時間用完 → 查不了", late[1] == "unread" and "時間用完" in late[2], str(late))
    with _ex_new(quotes=q, table=_ex_row("Q1「剛好五百不可以」")) as x:
        out = x.gate().stdout
        no = x.plan.read_text(encoding="utf-8").split("\n").index(_ex_row("Q1「剛好五百不可以」").strip()) + 1
        check("S2 規格閘點名第幾行、哪一條、哪一種", f"第 {no} 行 S1:引句不在 Q1 的原文裡" in out, out)


def t_expsrc_consent_not_basis():
    """[預期結果 S17] 整筆只有同意的話、或引出來的那幾個字只有同意,不算依據;含「建議」「同意」字樣的正常需求不被點名;回答某一題的「可以」有明確對象,不算只是同意。
    翻紅釘:改成看到「建議」就點名 → 打九折那條紅;不看是不是回答 → 最後一條紅。"""
    for txt in ("照建議做", "好,可以", "同意", "OK", "就這樣", "好的,照建議做。", "那就照你的建議做吧", "照提案", "沒問題,照上面的做法進行", "我同意", "全部照建議", "都照你的建議做", "Yes, go ahead."):
        got = _ex_one(_ex_q(1, txt), f"Q1「{txt}」")
        check(f"S17 「{txt}」→ 只是同意", got[0] == "bad" and got[1].startswith("只是同意"), str(got))
    for txt, part in (("好\n  > 照做", "好照做"), ("全部照建議。把條款寫完,動手前停下來", "全部照建議"), ("可以,但要登入才看得到", "可以")):
        got = _ex_one(_ex_q(1, txt), f"Q1「{part}」")
        check(f"S17 原話「{txt}」只引「{part}」→ 只是同意,講怎麼改", got[0] == "bad" and got[1].startswith("只是同意") and "--asked" in got[1], str(got))
    got = _ex_one(_ex_q(1, "照建議做"), "Q1「建議」")
    check("S17 整筆只有同意、只引其中兩個字 → 還是只是同意", got[0] == "bad" and got[1].startswith("只是同意"), str(got))
    for name, head in (("手寫的回答,沒附當時問什麼", " 答 v-00000000 照這樣"), ("手寫的回答,別種題號", " 答 d-0123abcd 另有說法")):
        got = _ex_one(_ex_q(1, "照建議做", head), "Q1「照建議做」")
        check(f"S17 {name} → 看不出同意什麼,照樣點名", got[0] == "bad" and got[1].startswith("只是同意"), str(got))
    check("S17 ★對照★ 同一筆附了當時問什麼 → 不點名", _ex_one(_ex_q(1, "照建議做", " 答 d-0123abcd 照這樣") + "  (問的是:滿額一次折完)\n", "Q1「照建議做」") == ("human", ""))
    check("S17 ★對照★ 同一句話引有內容的那一段 → 不點名", _ex_one(_ex_q(1, "可以,但要登入才看得到"), "Q1「可以,但要登入才看得到」") == ("human", ""))
    check("S17 ★對照★ 選中的選項只寫「可以」,當時的題目有登記 → 不算只是同意", _ex_one(_EX_ASKED.replace("一次折完)\n  (選項 B", "可以)\n  (選項 B"), "Q5「可以」") == ("agreed", ""))
    for txt in ("依建議售價打九折", "照建議開卡", "全部照舊價", "都照會員價", "家長同意之後才能送出", "這題你定", "好,但要 99 題", "可以嗎", "我不贊成", "照建議做,另外字要大一點", "交給你裁決", "好是好", "授權失敗要擋下"):
        check(f"S17 「{txt}」不點名", _ex_one(_ex_q(1, txt), f"Q1「{txt}」") == ("human", ""))
    with _ex_new(quotes=_ex_q(1, "滿五百折價"), table=_ex_row("待問:剛好五百算不算", inp="剛好 500 元", exp="折價")) as x:
        tid = x.js()["source"]["rows"][0]["id"]
        x.origin("--answer", tid, "--quote=可以", "--means", "改成別的")
        x.edit("| 折價 | 待問:剛好五百算不算 |", "| 折價 | Q2「可以」 |")
        r = x.js()["source"]["rows"][0]
        check("S17 待問的列人回「可以」,來源改引那筆回答 → 不點名", r["kind"] == "human", str(r))
        x.edit("## 驗收條款", "## 用自己的話重述\n\n- 目標:折價\n- 要解決的問題:沒有折價\n\n## 驗收條款")
        check("S17 材料附當時問的那一列", "(當時問的是:S1:「剛好 500 元」→「折價」;待問:剛好五百算不算)" in x.material()[0], x.material()[0])
    new = {_SO_KT: _so_kt(("a", 'assertEquals(80, size())'))}
    with _ex_new(quotes=_ex_q(1, "滿額送券"), table=_ex_row("Q1「滿額送券」", inp="滿額", exp="送券"), new=new) as x:
        it = next(i for i in x.js()["ask"] if "80" in [v["value"] for v in i["values"]])
        x.origin("--answer", it["id"], "--quote=照這樣就好", "--as-is")
        t = x.plan.read_text(encoding="utf-8")
        check("S17 v- 題的回答也把當時問的值與寫在哪裡記下來", re.search(r"照這樣「80」\n  > 照這樣就好\n  \(問的是:「80」[^\n]*a[^\n]*\)", t) is not None, t[:900])


# (寫法, 整節的內容, 該點名的行(從這一節的標題算第 1 行))
_EX_A, _EX_B = _ex_row("Q1「每頁 50 筆」"), _ex_row("AI 定:沒選「80 筆」,一頁看得完", "S2", "第二頁")
_EX_T = "## 預期值表\n\n"
_EX_BROKEN = (
    ("空一行", _EX_T + _EX_HEAD + _EX_A + "\n" + _EX_B, [7]), ("夾一句話", _EX_T + _EX_HEAD + _EX_A + "再來是\n" + _EX_B, [7]), ("夾三級標題", _EX_T + _EX_HEAD + _EX_A + "### 補充\n" + _EX_B, [7]), ("夾二級標題", _EX_T + _EX_HEAD + _EX_A + "\n## 補充\n\n" + _EX_B, [9]),
    ("少分隔列", _EX_T + "| 條款 | 輸入 | 預期 | 來源 |\n" + _EX_A + _EX_B, [4]), ("少表頭與分隔列", _EX_T + _EX_A + _EX_B, [3, 4]), ("表頭順序不同", _EX_T + "| 條款 | 輸入 | 來源 | 預期 |\n|---|---|---|---|\n" + _EX_A, [3, 4, 5]),
    ("只有三格", _EX_T + _EX_HEAD + _EX_A + "| S2 | 第二頁 | 列出 |\n", [6]), ("五格", _EX_T + _EX_HEAD + _EX_A + _EX_B.replace("50 筆 |", "50|筆 |"), [6]), ("編號加方括號", _EX_T + _EX_HEAD + _EX_A + _EX_B.replace("S2", "[S2]"), [6]),
    ("編號不存在", _EX_T + _EX_HEAD + _EX_A + _EX_B.replace("S2", "S9"), [6]), ("來源空的", _EX_T + _EX_HEAD + _EX_A + "| S2 | 第二頁 | 列出 |  |\n", [6]), ("預期空的", _EX_T + _EX_HEAD + _EX_A + _EX_B.replace("列出 50 筆", " "), [6]),
    ("超過 4000 字", _EX_T + _EX_HEAD + _EX_A + _EX_B.replace("第二頁", "甲" * 1990).replace("列出 50 筆", "乙" * 2010), [6]), ("一格超過 2000 字", _EX_T + _EX_HEAD + _EX_A + _EX_B.replace("第二頁", "甲" * 2010), [6]),
    ("在圍欄裡", _EX_T + _EX_HEAD + _EX_A + "\n```\n" + _EX_B + "```\n", [8]), ("在註解裡", _EX_T + _EX_HEAD + _EX_A + "\n<!-- " + _EX_B.strip() + " -->\n", [7]), ("縮排四格", _EX_T + _EX_HEAD + _EX_A + "    " + _EX_B, [6]), ("定位字元縮排", _EX_T + _EX_HEAD + _EX_A + "\t" + _EX_B, [6]),
    ("在引用裡", _EX_T + _EX_HEAD + _EX_A + "> " + _EX_B, [6]), ("全形直線", _EX_T + _EX_HEAD + _EX_A + _EX_B.replace("|", "\uff5c"), [6]), ("行首沒有直線", _EX_T + _EX_HEAD + _EX_A + _EX_B[2:], [6]),
    ("另一節放第二張表", _EX_T + _EX_HEAD + _EX_A + "\n## 補充的表\n\n" + _EX_HEAD + _EX_B, [9, 11]), ("同名的節寫兩次", _EX_T + _EX_HEAD + _EX_A + "\n" + _EX_T + _EX_HEAD + _EX_B, [7, 9, 10, 11]), ("整節標題多寫了字", "## 預期值表(草稿)\n\n" + _EX_HEAD + _EX_A, [3, 5]),
    ("整張表包在註解裡", "<!--\n" + _EX_T + _EX_HEAD + _EX_A + "-->\n", [4, 5, 6]), ("整張用全形直線", _EX_T + (_EX_HEAD + _EX_A).replace("|", "\uff5c"), [3, 4, 5]),
)
_EX_FINE = (("正常兩列", _EX_T + _EX_HEAD + _EX_A + _EX_B), ("格子裡的直線有跳脫", _EX_T + _EX_HEAD + _EX_A.replace("50 筆 |", "50\\|筆 |") + _EX_B), ("表前說明有一條直線", "## 預期值表\n\n寫成 a|b\n\n" + _EX_HEAD + _EX_A), ("有一條條款沒有列", _EX_T + _EX_HEAD + _EX_A),
            ("換行是 CRLF", (_EX_T + _EX_HEAD + _EX_A + _EX_B).replace("\n", "\r\n")), ("骨架的空表", _EX_T + _EX_HEAD), ("沒有這一節", "## 不做\n\n- 不分頁\n"), ("別節的三欄表第一格是條款編號", _EX_T + _EX_HEAD + _EX_A + "\n## 進度\n\n| 條款 | 狀態 | 誰 |\n|---|---|---|\n| S1 | 完成 | 甲 |\n"))


def t_expsrc_unread_rows_named():
    """[預期結果 S18] 各種壞掉的寫法都逐行點名、一次講完、講怎麼改;讀得懂的列照樣分類;正常寫法一行都不點名。
    翻紅釘:只掃那一節 → 夾二級標題、另一節第二張表、標題多寫了字三條紅;先遇到壞的就停 → 三列各壞一種那條紅。"""
    base = _ex_view(_EX_Q1, "", raw="@@\n")      # 只用來算這一節從第幾行開始
    text = "# P\n\n## 需求原話\n\n" + _EX_Q1 + "\n## 驗收條款\n\n" + _EX_CL + "\n"
    top = text.count("\n")
    check("S18 ★前置★ 空的那份一行都沒點名", not base["unread"] and not base["rows"])
    for name, raw, want in _EX_BROKEN:
        v = _ex_view(_EX_Q1, "", raw=raw)
        got = [u["line"] - top for u in v["unread"]]
        check(f"S18 {name} → 點名第 {'、'.join(map(str, want))} 行、每一行都講怎麼改", got == want and all(u["why"] and u["fix"] for u in v["unread"]), str(v["unread"]))
    for name, raw in _EX_FINE:
        v = _ex_view(_EX_Q1, "", raw=raw)
        check(f"S18 ★不能誤報★ {name}", not v["unread"] and not v["whole"], str((v["unread"], v["whole"])))
    v = _ex_view(_EX_Q1, "", raw=_EX_T + _EX_HEAD + _EX_A + "\n" + _ex_row("Q8「每頁 50 筆」", "S2") + "| S3 | 甲 | 乙 |\n")
    check("S18 S1 引原話、空一行、S2 引錯編號、另一列三格 → 兩行一次點名,S1 照樣分類", len(v["unread"]) == 2 and "搬上去" in v["unread"][0]["fix"] and "補滿四格" in v["unread"][1]["fix"] and [r["kind"] for r in v["rows"]] == ["human"], str(v))
    v = _ex_view(_EX_Q1, "", raw=_EX_T + _EX_HEAD + _EX_A + "\n    | [S9] | 甲 |  | 乙 |\n")
    check("S18 同一行好幾個毛病一次講完", all(w in v["unread"][0]["fix"] for w in ("行首寫半形直線", "不加方括號", "待問")), str(v["unread"]))
    v = _ex_view(_EX_Q1 + "  > | S1 | 甲 | 乙 | 照抄人貼的表 |\n", _EX_A)
    check("S18 ★不能誤報★ 人的原話裡貼的表不點名", not v["unread"] and [r["kind"] for r in v["rows"]] == ["human"], str(v["unread"]))
    with _ex_new(table=_EX_A + "\n" + _EX_B + "| S3 | 甲 | 乙 |\n") as x:
        for nm, o in (("規格閘", x.gate().stdout), ("報告", x.origin().stdout)):
            check(f"S18 {nm}兩行壞的一次都印", "有 2 行沒讀進去" in o and "→ 搬上去" in o and "→ 補滿四格" in o, o)
    with _ex_new(table=_EX_A + "\n" + _EX_B) as x:
        out, rep, tr = x.gate().stdout, x.origin().stdout, x.run("spec-trace", "P_計劃", rc=None).stdout
        for nm, o in (("規格閘", out), ("報告", rep)):
            check(f"S18 {nm}先講清單不完整,再逐行點名", "這張表有 1 行沒讀進去,下面的分類與清單不完整" in o and "→ 搬上去" in o and "引句存在 1" in o, o)
        check("S18 每一條後面都講有行沒讀進去", rep.count("(有 1 行沒讀進去)") == 3 and "(有 1 行沒讀進去)" in tr, rep + tr)
    with _ex_new(extra="\n## 預期值表(草稿)\n\n" + _EX_HEAD + _EX_A) as x:
        check("S18 一列都沒讀進去時規格閘那一段照印", "[spec-gate] 來源欄(只記、不擋): 這張表有 2 行沒讀進去" in x.gate().stdout, x.gate().stdout)


def t_expsrc_gate_records_only():
    """[預期結果 S3] 來源欄寫錯:印出來、記一筆帳,回傳碼跟沒有這一段時相同;連跑兩次只多一筆。
    翻紅釘:不查指紋就寫 → 兩筆而紅;寫錯時回 1 → 回傳碼那條紅。"""
    with _ex_new(table=_ex_row("產品討論時決定的")) as x:
        with _sd_swap(_load_lumos_inproc(), _es_gate_part=lambda *_a, **_k: None):
            x.bare = x.gate().returncode
        check("S3 ★前置★ 沒有這一段時規格閘是過的", x.bare == 0)
        a, b = x.gate(), x.gate()
        check("S3 兩次都印只記不擋那一段,回傳碼跟沒有這一段時一樣", all(r.returncode == x.bare for r in (a, b)) and all("[spec-gate] 來源欄(只記、不擋): 寫法不對 1" in r.stdout for r in (a, b)), a.stdout)
        evs = x.ledger()
        check("S3 帳上多 1 筆,不算擋下", len(evs) == 1 and evs[0]["hard"] is False and evs[0]["counts"] == {"bad": 1} and evs[0]["bad"][0]["why"] == ["看不懂"], str(evs))
        x.edit("產品討論時決定的", "Q1「每頁 50 筆」")
        out = x.gate().stdout
        named = lambda: [(e["unread"], e["named_open"]) for e in x.ledger()]
        evs = x.ledger()
        check("S3 改過內容再記一筆,講還有幾列沒看過", len(evs) == 2 and evs[1]["unseen"] == 1 and "還有 1 列沒請沒參與的 AI 看過" in out, out)
        x.edit("Q1「每頁 50 筆」", "產品討論時決定的")
        x.gate()
        check("S3 改回原樣不再記", len(x.ledger()) == 2)
        check("S3 沒有沒讀進去的行、沒有被點名的列時記 0", named() == [(0, 0), (0, 0)], str(named()))
    with _ex_new(table=_EX_A + _ex_row("Q1「每頁 90 筆」", "S2", "第二頁") + _ex_row("Q9「每頁 50 筆」;散文", "S3", "第三頁") + "| S3 | 甲 | 乙 |\n") as x:
        x.gate()
        ev = x.ledger()[-1]
        check("S3 帳上的原因照每一列各自的寫,沒讀進去 1 行", [b["why"] for b in ev["bad"]] == [["引句不在"], ["看不懂"]] and ev["unread"] == 1 and ev["counts"] == {"bad": 2, "human": 1}, str(ev))
        x.judge(第一頁="no")
        x.gate()
        check("S3 被點名還沒回應 → 帳上記 1", x.ledger()[-1]["named_open"] == 1, str(x.ledger()[-1]))
        x.origin("--reply", x.js()["source"]["rows"][0]["rid"], "--why", "Q1「每頁 50 筆」:講了每頁幾筆,所以決定得了")
        x.gate()
        check("S3 回應過 → 帳上記 0", x.ledger()[-1]["named_open"] == 0, str(x.ledger()[-1]))
    with _ex_new(table="".join(_ex_row("產品討論時決定的", inp=f"第 {n} 種") for n in range(300))) as x:
        x.gate()
        ev = x.ledger()[-1]
        big = max(len(ln.encode()) for f in (x.d / "docs").rglob("*.jsonl") for ln in f.read_text(encoding="utf-8").splitlines())
        check("S3 三百列寫錯:帳那一筆不超過 4096 位元組,講截過,總數照記", big <= 4096 and ev["bad_truncated"] and ev["counts"] == {"bad": 300} and 0 < len(ev["bad"]) < 300, str((big, len(ev["bad"]))))
        x.gate()
        check("S3 截過的也只記一筆", len(x.ledger()) == 1)
    with _ex_new() as x:
        out = x.gate().stdout
        check("S3 沒有表就不印那一段、不記帳", "來源欄(只記" not in out and not x.ledger(), out)
    with _ex_new(table=_EX_A) as x:
        m = _load_lumos_inproc()
        with _sd_swap(m, _es_view=lambda *_a: 1 / 0):
            r = x.gate()
        check("S3 這一段出錯:講沒讀成,規格閘照過", "來源欄這次沒讀成" in r.stdout and "不影響規格閘的結論" in r.stdout, r.stdout)


# 2026-12-29 建的計劃、來源欄寫散文:下面兩段是 2026-12-28 用改動前的程式(提交 4dbaab915)跑出來照抄的,不從現在的程式算
_EX_OLD_REPORT = """需求原話:1 筆算數
條款 3 條:人說的 0/原本就這樣 0/AI 補的 3
  S1 AI 補的 — 還沒有合格的舉證
  S2 AI 補的 — 還沒有合格的舉證
  S3 AI 補的 — 還沒有合格的舉證
  預期值表另有 1 列 AI 補的 — 還沒有合格的舉證
提醒:跟改動前那一版比,程式與測試都還沒有改動,沒有測試寫死的值可查;可以用 --base <提交> 指定改動前是哪一版
提醒:計劃還沒有 ## 用自己的話重述(兩項:- 目標:…、- 要解決的問題:…);動工前用自己的話寫,讓人對照需求原話(只提示不擋)
動工前先問人這 1 題(改成白話再問,值要照抄;都是 AI 補的,還沒有人確認):
  1. v-ef0e9854 「80」 — 預期值表第 23 行,條款 S1
     需求沒說過要用「80」,它出現在「當甲時,系統應乙。」這一條。這是你要的嗎?不是的話要什麼?
     記回答(題號是 v- 開頭那串):lumos spec-origin 'P_計劃' --answer v-ef0e9854 --quote="<那個人的原話>"(照這樣就加 --as-is)
     只記那個人真的說過的話;還沒有人回答就留著,不要自己代填;一般專案沒人回答就停下來等(只停受影響的部分,判不出就當作受影響),標記不等於可以動工
這份清單抓不到:沒有具體值的決定(順序、失敗時怎麼辦;要請沒參與的 AI 列:--decisions)、需求有提但解讀錯、沒寫出來的行為、0、1、2 這種小數字
"""
_EX_OLD_GATE = ("[spec-gate] 細節出處: 條款 人說的 0/原本就這樣 0/AI 補的 3;跟改動前那一版比,程式與測試都還沒有改動,沒有測試寫死的值可查;預期值表裡還沒有人確認的值 1 題(動工前先問:lumos spec-origin 'P_計劃';只提示不擋;"
                "一般專案沒人回答就停下來等(只停受影響的部分,判不出就當作受影響),標記不等於可以動工);沒有具體值的決定(順序、失敗怎麼辦)還沒請 AI 列過:lumos spec-origin 'P_計劃' --decisions before;計劃還沒有 ## 用自己的話重述,動工前用自己的話寫目標與要解決的問題")


def t_expsrc_old_plan_untouched():
    """[預期結果 S4] 生效日(2026-12-30)前一天建的計劃:出處報告、規格閘那一行、spec-trace 都跟改之前逐字相同;同一份改成生效日建的就換成新的。
    翻紅釘:不看生效日 → 前三條紅;生效日寫成晚一天 → 對照那條紅。"""
    kw = dict(table=_ex_row("產品討論時決定的", exp="列出 80 筆"), since=None)
    with _ex_new(created="2026-12-29", **kw) as x:
        out = x.origin().stdout
        check("S4 出處報告逐字相同(第一行是提交編號,不比)", out.split("\n", 1)[1] == _EX_OLD_REPORT, out)
        g = x.gate().stdout
        check("S4 規格閘那一行逐字相同,沒有多一段、沒有記帳", _EX_OLD_GATE in g.splitlines() and "來源欄" not in g and not x.ledger(), g)
        tr = x.run("spec-trace", "P_計劃", rc=None).stdout
        check("S4 spec-trace 照舊", tr.count("→ 出處:AI 補的") == 3 and "來源欄" not in tr, tr)
        check("S4 --json 沒有多出來的欄位", not {"source", "old_sections"} & set(x.js()))
    # 下面幾句預期也是用改動前的程式(提交 580051e80)跑出來照抄的
    for name, q, want in (("引用行忘了寫標頭", "> 每頁 50 筆\n", "需求原話:0 筆算數(## 需求原話 裡沒有照格式寫的原話:把人說過的話逐字放進去)"), ("「誰」那一格有取代兩個字", _ex_q(1, "每頁 50 筆", who="主人(取代前一版)"), "需求原話:1 筆算數"),
                          ("標頭格式錯而裡面有取代兩個字", "- [Q1] 主人說要取代舊版\n  > 每頁 50 筆\n", "  ✗ 第 10 行 Q1 不算原話:格式看不懂,要寫成 - [Q1] 誰 YYYY-MM-DD")):
        with _ex_new(created="2026-12-29", quotes=q, since=None) as x:
            check(f"S4 {name} → 那一行照舊", want in x.origin().stdout.splitlines(), x.origin().stdout)
    with _ex_new(created="2026-12-29", since=None) as x:
        x.edit("## 需求原話\n", "<!--\n## 需求原話\n-->\n")
        tr = x.run("spec-trace", "P_計劃", rc=None).stdout
        check("S4 〈需求原話〉的標題寫在註解裡 → spec-trace 照舊", tr.count("→ 出處:AI 補的") == 3, tr)
    with _ex_new(created="2026-12-29", quotes=_EX_ASKED.replace("一次折完)\n  (選項 B", "折 400 元)\n  (選項 B"), new={_SO_KT: _so_kt(("a", 'assertEquals(400, pay())'))}, since=None) as x:
        check("S4 只在選中的選項找到的值 → 那一句的字照舊", "只在人同意過的 AI 提案找到(1 個)" in x.origin().stdout, x.origin().stdout)
    with _ex_new(created="2026-12-30", **kw) as x:
        check("S4 ★對照★ 生效日當天建的就讀來源欄", "來源欄(只記、不擋): 寫法不對 1" in x.gate().stdout)


def t_expsrc_never_fewer_questions():
    """[預期結果 S5] 引了原話、AI 判過 yes、人回過照這樣,都不讓測試寫死的值與列裡的值少問一題;AI 定的列併成一題,但測試裡同一個值照問。
    翻紅釘:t- 的回答進了一般原話 → 「選了 400」那條紅;舊程式片段的值拿去算舊程式有過 → 777 那條紅;AI 定那一列連測試也不問 → 400 那條紅。"""
    new = {_SO_KT: _so_kt(("a", 'assertEquals(400, pay())'))}
    row = _ex_row("Q1「折 100 元」", inp="滿額", exp="應付 400 元")
    with _ex_new(quotes=_ex_q(1, "折 100 元"), table=row + _ex_row("AI 定:沒選「不提示」,看得比較懂", "S2", "沒滿額", "顯示提示"), new=new) as x:
        def asked():
            j = x.js()
            return "400" in _so_vals([*j["ask"], *j["rest"]])
        check("S5 引了原話、還沒看過 → 400 要問", asked())
        x.judge()
        check("S5 AI 判過 yes → 400 還是要問", asked() and not x.js()["source"]["review"]["unseen"])
        x.origin("--answer", x.js()["source"]["rows"][1]["id"], "--quote=照這樣就好", "--as-is")
        check("S5 對另一列回照這樣 → 400 還是要問", asked())
    with _ex_new(quotes=_ex_q(1, "折 100 元"), table=_ex_row("AI 定:沒選「450 元」,比較好算", inp="滿額", exp="應付 400 元") + _ex_row("`app/Old.kt`「val cap = 777」", "S2", "上限", "照舊上限"),
                 base={"app/Old.kt": "val cap = 777\n"}, new={_SO_KT: _so_kt(("a", 'assertEquals(400, pay())'), ("b", 'assertEquals(777, cap())'))}) as x:
        rows = x.js()["source"]["rows"]
        p = Path(f"{x.d}-asked.json")
        import json as _j
        p.write_text(_j.dumps([{"question": "應付多少?", "options": {"A": "應付 400 元", "B": "應付 450 元"}, "now": "A", "id": rows[0]["id"]}], ensure_ascii=False), encoding="utf-8")
        try:
            x.origin("--asked", str(p), "--quote=A")
        finally:
            p.unlink()
        j = x.js()
        vals = _so_vals([*j["ask"], *j["rest"]])
        check("S5 人用代號選了 400、來源欄引舊檔片段有 777 → 測試的 400 與 777 都照問", {"400", "777"} <= set(vals) and not j["from_agreed"], str((vals, j["from_agreed"])))
        where = [t for it in [*j["ask"], *j["rest"]] for t in it["tests"]]
        check("S5 AI 定那一列的值不再另出一題,問的是測試那一處", where.count("a") == 1 and all(not it["where"].startswith("預期值表") for it in [*j["ask"], *j["rest"]]), str(j["ask"]))
        x.edit("系統應丁。", "系統應丁,最多 640 次。")
        x.edit("| 照舊上限 |", "| 照舊上限 930 |")
        j = x.js()
        vals = _so_vals([*j["ask"], *j["rest"]])
        check("S5 引舊程式的那一列,預期裡的 930 照問", "930" in vals, str(vals))
        src = j["source"]
        with _sd_swap(_load_lumos_inproc(), _es_since=lambda: "9999-12-31"):
            k = x.js()
        check("S5 有沒有來源欄,條款裡的 640 問或不問都一樣", ("640" in vals) == ("640" in _so_vals([*k["ask"], *k["rest"]])) and src and "source" not in k, str(vals))


def t_expsrc_ai_rows_listed():
    """[預期結果 S6] AI 定的 7 列、第 6 列的預期寫「退款 100 元」:第一題是第 6 列,清單 7 列都在、寫明沒回不算同意;待問的排在一般 AI 定的列前面。
    翻紅釘:照表的順序問 → 第一題那條紅;五題以外的收起來 → 7 列都在那條紅。"""
    rows = "".join(_ex_row("AI 定:沒選「別的做法」,先這樣做", "S1", f"第{n}種情況", "退款 100 元" if n == "六" else "顯示提示") for n in "一二三四五六七")
    with _ex_new(table=rows + _ex_row("待問:要不要分頁顯示", "S2", "很多筆", "分頁")) as x:
        j, out = x.js()["source"], x.origin().stdout
        by = {r["input"]: r["id"] for r in j["rows"]}
        check("S6 第一題是退款那一列,第二題是待問的列,一共五題", j["queue"][:2] == [by["第六種情況"], by["很多筆"]] and len(j["queue"]) == 5, str(j["queue"]))
        part = _ex_part(out, "AI 先定的 7 件(你沒回不算同意)")
        check("S6 清單 7 列都在,不用加旗標", all(by[f"第{n}種情況"] in part for n in "一二三四五六七"), out)
        check("S6 還要問人的另列一份", by["很多筆"] in _ex_part(out, "還要問人的 1 件"), out)
        g = x.gate().stdout
        check("S6 規格閘那一行把整列成題的 8 列也算進去,不印 0 題", "還沒有人確認的值與列 8 題" in g, g)
        x.origin("--answer", by["第一種情況"], "--quote=照這樣就好", "--as-is")
        check("S6 人回過一列 → 剩 7 題", "還沒有人確認的值與列 7 題" in x.gate().stdout, x.gate().stdout)
        check("S6 待問的列不收 --as-is", "沒有「這樣」可以照" in x.origin("--answer", by["很多筆"], "--quote=好的好的", "--as-is", rc=2).stderr)


def t_expsrc_queue_order():
    """[預期結果 S6] 四種來源的題同時有時,先後是:改不回來的 AI 定列(看輸入、預期、來源三格)→ 待問 → 沒參與的 AI 列的決定 → 其他 AI 定列 → 測試寫死的值。
    翻紅釘:只看預期那一格 → 只在輸入或來源寫退款的兩列紅;後半段對調 → 順序那條紅。"""
    m = _load_lumos_inproc()
    ai = "AI 定:沒選「別的做法」,先這樣做"
    v = _ex_view(_EX_Q1, _ex_row(ai, inp="一般") + _ex_row("待問:要不要分頁", inp="待問的") + _ex_row(ai, inp="使用者申請退款", exp="顯示提示") + _ex_row("AI 定:沒選「直接退款」,先這樣做", inp="來源才有", exp="顯示提示") + _ex_row(ai, inp="預期才有", exp="退款 100 元"))
    got = [g["src"]["input"] if g.get("src") else g["id"] for g in m._es_queue(v, [{"id": "d-決定"}], [{"id": "v-值"}])]
    check("S6 五種題的先後", got == ["使用者申請退款", "來源才有", "預期才有", "待問的", "d-決定", "一般", "v-值"], str(got))


def t_expsrc_same_row_one_id():
    """[預期結果 S1、S9] 一模一樣的兩列(只差頭尾空白也是)當成同一筆:一個編號、兩個行號、交一次判讀就收;中間空白不同的是兩筆、各有題號;兩條條款原句相同時各有各的編號,不當掉。
    翻紅釘:去重跟編號用不一樣的字 → 中間差一個空白那條紅或當掉;編號不含條款編號 → 最後一段紅。"""
    for name, src in (("AI 定", "AI 定:沒選「80 筆」,一頁看得完"), ("待問", "待問:要不要分頁呢"), ("引原話", "Q1「每頁 50 筆」")):
        for how, exp, n in (("中間差一個空白", "列出50筆", 2), ("只差頭尾空白", "  列出 50 筆 ", 1), ("一模一樣", "列出 50 筆", 1)):
            with _ex_new(table=_ex_row(src) + _ex_row(src, exp=exp), extra="\n## 留給實作\n\n- 函式怎麼切\n- 函式 怎麼切\n") as x:
                r = x.origin()
                rows = x.js()["source"]["rows"]
                check(f"S1 {name}的兩列{how} → {n} 筆、共兩個行號,題號不重複,報告與規格閘都印得出來", len({r_["id"] for r_ in rows}) == len(rows) == n and sum(len(r_["lines"]) for r_ in rows) == 2 and "Traceback" not in r.stderr and "算不出來" not in x.gate().stdout, str(rows) + r.stderr[-300:])
                if name == "引原話":
                    x.judge()
                    check(f"S9 {how}的兩列、兩點各交一次就收", "沒請沒參與的 AI 看過" not in x.origin().stdout, x.origin().stdout)
    same = "- [S1] 當甲時,系統應乙。 [manual:打開看一次]\n- [S2] 當甲時,系統應乙。 [manual:換一台看一次]\n"
    with _ex_new(clauses=same, table=_ex_row("待問:要不要分頁呢") + _ex_row("待問:要不要分頁呢", "S2") + _ex_row("Q1「每頁 50 筆」", inp="第二頁") + _ex_row("Q1「每頁 50 筆」", "S2", inp="第二頁")) as x:
        rows = x.js()["source"]["rows"]
        check("S1 兩條條款原句相同 → 四列各有各的題號與編號", len({r["id"] for r in rows}) == len({r["rid"] for r in rows}) == 4, str(rows))
        x.judge()
        x.origin("--answer", rows[1]["id"], "--quote=要分頁才對")
        out = x.origin().stdout
        check("S7 回答只掛在問的那一列", out.count("人最後回:要分頁才對") == 1, out)


def t_expsrc_manual_examples():
    """[預期結果 S1] 手冊〈動工前〉那段範例照抄進計劃,每一列都讀得懂,四種寫法都有;手冊裡逐字寫的規則跟工具印的一致。
    翻紅釘:範例的理由改回三個字 → 第一條紅。"""
    doc = (Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes" / "commands" / "05-設計審查迴圈.md").read_text(encoding="utf-8")
    block = next(b for b in re.findall(r"```\n(.*?)```", doc, re.S) if "## 預期值表" in b).replace("2026-12-30", "2026-12-20")
    m = _load_lumos_inproc()
    cl = "\n## 驗收條款\n\n" + _EX_CL
    v = m._es_view("# P\n\n" + block + cl, lambda p: ("public const int Max = 30;", "", ""))
    check("S1 手冊的範例照抄:四列都讀得懂,一種各一列", [r["kind"] for r in v["rows"]] == ["human", "before", "ai", "ask"] and not v["unread"] and not v["whole"], str(v))


def _ex_long_asked(m):
    """印一筆「當時的列」超過六百字、後面接著問法的回答 → 印出來的字。"""
    import contextlib
    import io
    a = {"item": "t-00000000", "asked": "S1:「" + "長" * 700 + "」" + m._ES_ASKED_HOW + "門檻怎麼算", "q": None, "line": 3}
    with contextlib.redirect_stdout(io.StringIO()) as out:
        m._es_print_lists({"src": {"rows": [], "gone": [a]}, "ud": None})
    return out.getvalue()


def t_expsrc_asked_keeps_row():
    """[預期結果 S7] 用選項代號回答來源欄的一列:那一列改掉之後,「當時的列」印的是條款、輸入、預期、來源,不是只有另外寫的問題;再登記一次不會越接越長。
    翻紅釘:只寫題目文字 → 第一條紅;整行一起截斷 → 「整列很長」那條紅。"""
    import json as _j
    with _ex_new(table=_ex_row("AI 定:沒選「打折」,門檻不含本身", inp="金額 500", exp="不打折")) as x:
        a = x.js()["source"]["rows"][0]["id"]
        p = Path(f"{x.d}-asked.json")

        def ask(quote):
            p.write_text(_j.dumps([{"id": a, "question": "門檻怎麼算", "options": {"A": "打九折", "B": "不打折"}, "now": "B"}], ensure_ascii=False), encoding="utf-8")
            try:
                x.origin("--asked", str(p), f"--quote={quote}")
            finally:
                p.unlink()
        ask("B")
        x.edit("| 不打折 | AI 定:沒選「打折」", "| 不打折 | AI 定:沒選「全部打折」")
        x.edit("| 不打折 | AI 定", "| 打九折 | AI 定")
        gone = _ex_part(x.origin().stdout, "要再給主人看的 1 件")
        check("S7 代號回答也留下當時的整列與題目", all(w in gone for w in ("S1:「金額 500」→「不打折」", "沒選「打折」", "當時怎麼問:門檻怎麼算", "選了 B")), gone)
        x.edit("| 打九折 | AI 定", "| 不打折 | AI 定")
        ask("A")
        x.edit("| 不打折 | AI 定", "| 打九折 | AI 定")
        gone = _ex_part(x.origin().stdout, "要再給主人看的 1 件")
        check("S7 整列很長時,接在後面的問法照樣印得出來", "怎麼算" in (long_ := _ex_long_asked(_load_lumos_inproc())), long_)
        check("S7 已經不在表上的題再登記一次:整列還在,題目只接一次", "S1:「金額 500」→「不打折」" in gone and gone.count("門檻怎麼算") == 1 and "選了 A" in gone, gone)


def t_expsrc_merge_open_row():
    """[預期結果 S6] 選擇點併題:待問的列不教人加 --as-is(加了會被擋),AI 定的列照教。
    翻紅釘:不分種類都印 → 第一條紅。"""
    from types import SimpleNamespace
    m = _load_lumos_inproc()
    for kind, src, want in (("待問", "待問:要不要分頁呢", False), ("AI 定", "AI 定:沒選「80 筆」,一頁看得完", True)):
        r = _ex_view(_EX_Q1, _ex_row(src))["rows"][0]
        rep_ = {"src": {"rows": [r]}, "ud": SimpleNamespace(rows=[r]), "plan": "Projects/P_計劃.md", "restate": None}
        out = "\n".join(m._sd_merge_asks([], [{"plan": "Projects/P_計劃.md", "g": m._es_group(r), "rep": rep_, "cover": set(), "said": None}])[0][0]["more"])
        check(f"S6 併題時{kind}的列{'照教' if want else '不教'}加 --as-is", ("--as-is" in out) == want and f"--answer {r['id']}" in out, out)


def t_expsrc_big_input_linear():
    """[預期結果 S18] 怪輸入不會越來越慢:一行很長的空白、一個清單項帶幾萬行、五百列引同一筆很長的原話。用秒數上限看,改回重算的寫法會超過好幾倍。
    翻紅釘:先跑正則再看長度 → 第一條紅;逐行字串相加、每列重算原話 → 後兩條紅。"""
    import time as _t
    m = _load_lumos_inproc()

    def took(f):
        a = _t.process_time()
        f()
        return _t.process_time() - a
    gap = " " * 40_000
    s = took(lambda: _ex_view(_EX_Q1 + gap + "x\n", _EX_A + "\n## 別節\n\n甲 | " + gap + "x\n"))
    check("S18 四萬個空白的一行,1.5 秒內", s < 1.5, f"{s:.2f} 秒")
    s = took(lambda: m._es_left("## 留給實作\n\n- 函式怎麼切\n" + "  續行\n" * 60_000))
    check("S18 一個清單項帶六萬行,1.5 秒內", s < 1.5, f"{s:.2f} 秒")
    long_q = "".join(f"  > 第 {n} 段:{'說明' * 900}\n" for n in range(120))
    s = took(lambda: _ex_view("- [Q1] 主人 2026-12-20\n  > 每頁 50 筆\n" + long_q, "".join(_ex_row("Q1「每頁 50 筆」", inp=f"第 {n} 頁") for n in range(500))))
    check("S18 五百列引同一筆二十萬字的原話,1.5 秒內", s < 1.5, f"{s:.2f} 秒")


def t_expsrc_answers_stay_visible():
    """[預期結果 S7] 人回過的列留在清單上、標示不變、旁邊印人最後那一筆;那一列改掉或拿掉之後另一段一直印;最後一筆寫壞時明講、不退回更早那一筆。
    翻紅釘:回過就離開清單 → 第一條紅;壞掉的那筆跳過 → 「最後一筆寫壞了」那條紅。"""
    with _ex_new(table=_ex_row("AI 定:沒選「不退」,先這樣做", exp="退款 100 元") + _ex_row("待問:要不要分頁顯示", "S2", "很多筆", "分頁")) as x:
        a, b = (r["id"] for r in x.js()["source"]["rows"])
        x.origin("--answer", a, "--quote=照這樣", "--as-is")
        out, j = x.origin().stdout, x.js()["source"]
        check("S7 列旁邊印人最後回:照這樣,標示仍是 AI 定,不再占先問的五題", "人最後回:照這樣(Q2)" in _ex_part(out, "AI 先定的 1 件") and j["rows"][0]["kind"] == "ai" and a not in j["queue"], out)
        x.edit("| 退款 100 元 |", "| 退款 100 元整 |")
        out, j = x.origin().stdout, x.js()["source"]
        gone = _ex_part(out, "要再給主人看的 1 件")
        check("S7 改一個字就是新的一題,舊的回答與當時的列印在另一段", j["rows"][0]["id"] in j["queue"] and "退款 100 元」" in gone and "【照這樣】(Q2;" in gone, out)
        x.origin("--answer", b, "--quote=要分頁,每頁 80 筆")
        x.edit(next(ln for ln in x.plan.read_text(encoding="utf-8").splitlines() if ln.startswith("| S2 ")) + "\n", "")
        x.plan.write_text(x.plan.read_text(encoding="utf-8") + "\n## 不做\n\n- 不分頁\n", encoding="utf-8")
        gone = _ex_part(x.origin().stdout, "要再給主人看的 2 件")
        check("S7 待問的列刪掉、〈不做〉寫不分頁 → 當時的列與人的原文仍一直印", "要不要分頁顯示" in gone and "要分頁,每頁 80 筆" in gone, gone)
        check("S7 回答裡的數不算人說過", "80" not in str(x.js()["quotes"]))
        r = x.origin("--answer", b, "--quote=不用分頁了,一次列完")
        check("S7 已經不在表上的題號收得了改口", "記進〈需求原話〉Q4" in r.stdout, r.stdout + r.stderr)
    with _ex_new(table=_ex_row("AI 定:沒選「不退」,先這樣做", exp="退款 100 元")) as x:
        a = x.js()["source"]["rows"][0]["id"]
        x.origin("--answer", a, "--quote=照這樣", "--as-is")
        x.edit("\n## 驗收條款", f"- [Q3] 主人 2199-01-01 答 {a} 另有說法\n  > 不要\n\n## 驗收條款")
        out, j = x.origin().stdout, x.js()["source"]
        part = _ex_part(out, "AI 先定的 1 件")
        check("S7 最後一筆日期寫成未來 → 講寫壞了與行號,不印照這樣,仍在先問的題裡", "最後一筆寫壞了(第 " in part and "人最後回" not in part and j["queue"][0] == a, out)
    with _ex_new(table=_ex_row("AI 定:沒選「不退」,先這樣做")) as x:
        check("S7 題號不在這份計劃裡就不收", "不在現在的表上,也沒登記過" in x.origin("--answer", "t-00000000", "--quote=照這樣做", rc=2).stderr)


def t_expsrc_superseded_shown():
    """[預期結果 S8] 標了被取代的原話整筆不算數、跟取代它的那一筆並列;尾巴寫在回答、授權後面或寫進「誰」那一格都不算數並講正確寫法。
    翻紅釘:照樣算數 → 300 要問那條紅;不比提到同一個值 → 最後一條紅。"""
    q = _ex_q(1, "滿 300 送券", "", " 被 Q2 取代") + _ex_q(2, "改成滿 500")
    new = {_SO_KT: _so_kt(("a", 'assertEquals(300, floor())'), ("b", 'assertEquals(500, floor())'))}
    with _ex_new(quotes=q + _ex_q(3, "照這樣", " 答 d-0123abcd 照這樣", " 被 Q2 取代") + _ex_q(4, "限會員", who="主人 被 Q2 取代"), table=_ex_row("Q2「改成滿 500」", exp="滿 500 送券"), new=new) as x:
        out, j = x.origin().stdout, x.js()
        part = _ex_part(out, "被取代的原話 Q1")
        check("S8 兩句並列", "> " not in part and "[Q1] 滿 300 送券" in part and "[Q2] 改成滿 500" in part and "先問人" not in part, out)
        vals = _so_vals([*j["ask"], *j["rest"]])
        check("S8 300 要問,取代它的 500 不問", "300" in vals and "500" not in vals, str(vals))
        why = {b["id"]: b["why"] for b in j["bad_quotes"]}
        check("S8 尾巴接在回答後面、寫進誰那一格 → 都不算數,印正確寫法", all("被 Q5 取代" in why[k] and "日期後面" in why[k] for k in ("Q3", "Q4")), str(why))
        check("S8 被取代的那一筆不算格式錯", why["Q1"] == "被 Q2 取代,整筆不算數", str(why))
    m = _load_lumos_inproc()
    for name, body, want in (("取代它的不存在", _ex_q(1, "滿 300", "", " 被 Q9 取代"), "Q9 不存在或不算數"), ("自己取代自己", _ex_q(1, "滿 300", "", " 被 Q1 取代"), "自己取代自己"),
                             ("取代它的比較早", _ex_q(1, "滿 300", "", " 被 Q2 取代") + _ex_q(2, "改成滿 500", day="2026-12-01"), "日期比它早")):
        ok, bad = m._so_quotes("## 需求原話\n\n" + body)[1:]
        check(f"S8 {name} → 一樣不算數,講原因", "Q1" not in [q["id"] for q in ok] and want in bad[0]["why"], str(bad))
    note = lambda new_txt: _ex_view(_ex_q(1, "滿 300", "", " 被 Q2 取代") + _ex_q(2, new_txt), "")["replaced"][0]["note"]
    check("S8 沒講改成 → 先問人", note("滿 500 才送") == ["沒看到明講改成,先問人"], str(note("滿 500 才送")))
    check("S8 新的那句也提到 300 → 點名 300", len(note("不要滿 300,改成滿 500")) == 1 and "300" in note("不要滿 300,改成滿 500")[0])


def t_expsrc_review_shape():
    """[預期結果 S9] 逐列看交回的答案少一筆、多一筆、重複、該寫例子沒寫、值不對 → 整份不收、檔不動;原本的檔讀不懂時三個指令都不動它。
    翻紅釘:收下能收的 → 少一列那條紅;讀不懂當空的 → 衝突標記那條紅。"""
    table = "".join(_ex_row("Q1「每頁 50 筆」", "S1", f"第{n}頁") for n in "一二三")
    with _ex_new(table=table, extra="\n## 留給實作\n\n- 函式怎麼切\n  名字也算\n- 暫存放哪\n這一行不是清單\n") as x:
        t, lid, r = x.material()
        rows = [q["rid"] for q in x.js()["source"]["rows"]]
        left = re.findall(r"### (l-[0-9a-f]{8})", t)
        check("S9 材料有人說的話、每一列的條款原句、〈留給實作〉兩點", "> 每頁 50 筆" in t and t.count("條款:當甲時,系統應乙。") == 3 and len(left) == 2 and "函式怎麼切\n名字也算" in t and "3 列、〈留給實作〉2 點" in r.stderr, t)
        check("S9 不是清單的那一行講出來", "行沒被看,要寫成清單" in x.origin().stdout)
        yes = [{"id": i, "verdict": "yes", "other": ""} for i in rows]
        ok = [{"id": i, "verdict": "hidden", "example": ""} for i in left]
        for name, ans in (("只交 2 列", {"rows": yes[:2], "left": ok}), ("同一列交兩次", {"rows": [*yes, yes[0]], "left": ok}), ("no 沒寫另一種做法", {"rows": [*yes[:2], {**yes[2], "verdict": "no"}], "left": ok}),
                          ("多一筆", {"rows": [*yes, {"id": "r-00000000", "verdict": "yes"}], "left": ok}), ("partial 沒寫另一種做法", {"rows": [*yes[:2], {**yes[2], "verdict": "partial"}], "left": ok}), ("值不對", {"rows": [*yes[:2], {**yes[2], "verdict": "ok"}], "left": ok}), ("visible 沒舉例", {"rows": yes, "left": [ok[0], {**ok[1], "verdict": "visible"}]}),
                          ("少了留給實作", {"rows": yes}), ("是陣列", yes), ("id 不是文字", {"rows": [*yes[:2], {"id": [1], "verdict": "yes"}], "left": ok})):
            r = x.record(lid, ans, rc=2)
            check(f"S9 {name} → 整份不收、檔沒有出現", "整份沒收" in r.stderr and not x.rows_file.exists(), r.stderr)
        x.record(lid, {"rows": yes, "left": [ok[0], {**ok[1], "verdict": "visible", "example": "重開之後看得到舊資料"}]})
        out = x.origin().stdout
        check("S9 收下之後:放錯的〈留給實作〉當成漏掉,講搬去哪", "放錯、當成漏掉的 1 點" in out and "重開之後看得到舊資料" in out and "沒請沒參與的 AI 看過" not in out, out)
        check("S9 都看過了就不再出材料", "沒有要看的" in x.material(rc=2)[2].stderr)
        was = x.rows_file.read_text(encoding="utf-8") + "<<<<<<< HEAD\n"
        x.rows_file.write_text(was, encoding="utf-8")
        for name, r in (("出材料", x.material(rc=2)[2]), ("收件", x.record(lid, {"rows": yes, "left": ok}, rc=2)), ("回應", x.origin("--reply", rows[0], "--why", "Q1「每頁 50 筆」:講了每頁幾筆所以決定得了", rc=2))):
            check(f"S9 檔帶衝突標記,{name}不做事、講第幾行、檔不變", "第 6 行讀不懂" in r.stderr and x.rows_file.read_text(encoding="utf-8") == was, r.stderr)
        check("S9 判讀檔讀不懂時規格閘不印成 0", "判讀檔讀不懂,被點名幾列算不出來" in x.gate().stdout and x.ledger()[-1]["unseen"] is None)
    with _ex_new(table=_EX_A) as x:
        one, two, three = (x.material()[1] for _ in range(3))
        rid = x.js()["source"]["rows"][0]["rid"]
        x.record(two, {"rows": [{"id": rid, "verdict": "yes"}], "left": []})
        x.record(one, {"rows": [{"id": rid, "verdict": "no", "other": "每頁 50 筆也可以自動捲動"}], "left": []})
        out = x.origin().stdout
        check("S9 先出的清單後到也照收,一筆不是 yes 就算被點名,講判得不一樣", "決定不了結果的 1 列" in out and "判得不一樣" in out, out)
        x.record(three, {"rows": [{"id": rid, "verdict": "yes"}], "left": []})
        check("S9 後來又有一位判 yes,也洗不掉點名", "決定不了結果的 1 列" in x.origin().stdout, x.origin().stdout)
        import json as _j
        other, ans = x.v / "Projects" / "Q_計劃.md", Path(f"{x.d}-ans.json")
        other.write_text(x.plan.read_text(encoding="utf-8"), encoding="utf-8")
        ans.write_text(_j.dumps({"rows": [{"id": rid, "verdict": "yes"}], "left": []}), encoding="utf-8")
        r = x.run("spec-origin", "Q_計劃", "--record", str(ans), "--list", three, rc=2)
        ans.unlink()
        check("S9 別份計劃的清單 → 不收、檔沒有出現", "不是 Projects/Q_計劃.md 的" in r.stderr and not x.rows_file.with_name("Q_計劃.rows.jsonl").exists(), r.stderr)


def t_expsrc_review_material_fits():
    """[預期結果 S9] 人說過的話加起來超過一份的上限時,一批照樣放得下好幾列,不會一批一列;清單不在了要講怎麼重出逐列看的材料。
    翻紅釘:開頭的字數照算進一份的上限 → 第一條紅。"""
    m = _load_lumos_inproc()
    long_q = "".join(_ex_q(n, "說明" * 900) for n in range(2, 90))
    with _ex_new(quotes=_EX_Q1 + long_q, table="".join(_ex_row("Q1「每頁 50 筆」", inp=f"第 {n} 頁") for n in range(30))) as x:
        t, lid, r = x.material()
        check("S9 ★前置★ 原話真的超過一份的上限", len(t) > m._SD_PART_MAX)
        check("S9 三十列一批放得下", "30 列" in r.stderr and "還有" not in r.stderr, r.stderr)
        r = x.record("0" * 12, {"rows": [], "left": []}, rc=2)
        check("S9 清單不在了 → 講 rows 也重出得來", "清單不在了" in r.stderr and "rows" in r.stderr, r.stderr)


def t_expsrc_review_per_row():
    """[預期結果 S10] 看過之後只改一列、只改一條條款、只改一筆原話,各只有碰到的那幾列變成沒看過;改回原樣又算看過。
    翻紅釘:編號不含條款原句 → 改條款那條紅;整張表算一個指紋 → 改一列那條紅。"""
    q = _EX_Q1 + _ex_q(2, "滿額送券")
    table = _ex_row("Q1「每頁 50 筆」", "S1", "第一頁") + _ex_row("Q1「每頁 50 筆」", "S1", "第二頁") + _ex_row("Q2「滿額送券」", "S2", "滿額", "送券")
    with _ex_new(quotes=q, table=table) as x:
        x.judge()

        def unseen():
            j = x.js()["source"]
            by = {r["rid"]: r["input"] for r in j["rows"]}
            return [by[i] for i in j["review"]["unseen"]]
        check("S10 看過 3 列之後沒有沒看過的", unseen() == [])
        x.edit("| 第二頁 | 列出 50 筆 |", "| 第二頁 | 列出 51 筆 |")
        check("S10 改第 2 列的預期 → 沒看過 1 列", unseen() == ["第二頁"], str(unseen()))
        x.edit("| 第二頁 | 列出 51 筆 |", "| 第二頁 | 列出 50 筆 |")
        x.edit("當甲時,系統應乙。", "當甲時,系統應乙丙。")
        check("S10 只改 S1 的條款原句 → 沒看過的是 S1 底下那兩列", unseen() == ["第一頁", "第二頁"], str(unseen()))
        x.edit("當甲時,系統應乙丙。", "當甲時,系統應乙。")
        x.edit("> 滿額送券", "> 滿額送券,限一次")
        check("S10 只改 Q2 的原話 → 只有引它的那一列", unseen() == ["滿額"], str(unseen()))
        x.edit("> 滿額送券,限一次", "> 滿額送券")
        x.edit("系統應乙。", "系統應乙。 [test:t_x]")
        check("S10 改回原樣、條款只補測試標記 → 舊的判讀照用", unseen() == [], str(unseen()))


def t_expsrc_reply_needs_place():
    """[預期結果 S11] 回應沒指出引句裡哪一段字不收;收下的跟點名一起印,不算通過;沒被點名的列不收。
    翻紅釘:只看字數 → 「已看過」以外那兩條紅;回應過就不印點名 → 最後一條紅;指令改用雙引號 → 「印怎麼回」紅。"""
    with _ex_new(quotes=_ex_q(9, "名額只算一次,取消就還"), table=_ex_row("Q9「名額只算一次」", inp="送三次", exp="只少 1") + _ex_row("Q9「取消就還」", "S2", "取消", "加回 1")) as x:
        x.judge(送三次="no")
        a, b = (r["rid"] for r in x.js()["source"]["rows"])
        for name, why in (("已看過", "已看過"), ("沒引原句", "Q9 講了只算一次,所以只少一個名額"), ("引句外沒寫理由", "Q9「名額只算一次」:對"), ("引別的編號", "Q8「名額只算一次」:講了只算一次,所以只少一"), ("引的字不在那一列的引句裡", "Q9「取消就還」:講了取消就還,所以只少一個")):
            check(f"S11 {name} → 不收", "沒有記" in x.origin("--reply", a, "--why", why, rc=2).stderr)
        why = "Q9「名額只算一次」:講了只算一次,所以送三次只少 1"
        check("S11 沒被點名的列不收", "不在被點名的列裡" in x.origin("--reply", b, "--why", why, rc=2).stderr)
        check("S11 還沒回應時印怎麼回,理由用單引號包(雙引號裡的 $(…) 會被終端機先執行)", f"還沒回應:lumos spec-origin 'P_計劃' --reply {a} --why '<Q 編號>「<引句裡的字>」:<為什麼決定得了>'(照抄單引號;引句與理由裡都不能有單引號)" in x.origin().stdout)
        x.origin("--reply", a, "--why", why)
        out = x.origin().stdout
        check("S11 收下的回應跟點名並列,仍算被點名", "那位 AI 說決定不了:改成別的做法也符合那句話;寫的人說:" + why in out and "決定不了結果的 1 列" in out, out)
        check("S11 規格閘講點名幾列、還沒回應幾列", "點名 1 列,還沒回應的 0 列" in x.gate().stdout)
        check("S11 少帶 --why 或 --reply 就擋", all(x.origin(*z, rc=2).returncode == 2 for z in (("--reply", a), ("--why", why))))


def t_expsrc_old_sections_said():
    """[預期結果 S12] 舊計劃還有〈出處舉證〉或〈AI 提案〉:印一句舊寫法、條款標沒查而不是 AI 補的,測試寫死的值照舊出題;標頭寫同意 P1 的講沒查。
    翻紅釘:標成 AI 補的 → 第二條紅;舊兩節又被讀進來 → 400 那條紅。"""
    claims = "| S1 | 人說的 | Q1「折 100 元」 |"
    new = {_SO_KT: _so_kt(("a", 'assertEquals(400, pay())'))}
    cl = "- [S1] 當滿額,系統應折 100 元。 [test:a]\n"
    with _ex_new(quotes=_ex_q(1, "折 100 元") + _ex_q(2, "照建議做", " 同意 P1"), clauses=cl, claims=claims, extra="\n## AI 提案\n\n- [P1] AI 2026-12-19\n  > 應付 400 元\n", new=new, since=None) as x:
        out, j = x.origin().stdout, x.js()
        say = "這份用的是舊寫法,那一節不再讀,誰定的請看原文"
        check("S12 報告印那一句,S1 是沒查", say in out and "S1 沒查" in out and "AI 補的 —" not in out and j["claims"]["S1"]["state"] == "old", out)
        check("S12 測試寫死的值照舊出題,提案裡寫過也不算", "400" in _so_vals(j["ask"]) and not j["from_agreed"], str(j["ask"]))
        check("S12 綁的測試照舊暫定,理由寫誰定的沒查", any("綁的條款誰定的沒查:S1" in w for p in j["provisional"] for w in p["why"]), str(j["provisional"]))
        check("S12 同意 P1 那一筆講沒查,不說格式錯", "同意 P1 是舊寫法,沒查" in out and "格式看不懂" not in out, out)
        g, tr = x.gate().stdout, x.run("spec-trace", "P_計劃", rc=None).stdout
        check("S12 規格閘與 spec-trace 也印那一句", say in g and say in tr and "AI 補的" not in tr, g + tr)
    with _ex_new(clauses=cl, table=_EX_A, claims=claims) as x:
        out = x.origin().stdout
        check("S12 新計劃還寫舊節:同一句照印,狀態照來源欄", say in out and "S1 來源欄:引句存在 1" in out, out)
    with _ex_new(clauses=cl, extra="\n```\n## 出處舉證\n```\n", since=None) as x:
        check("S12 ★不能誤報★ 標題寫在圍欄裡不算", say not in x.origin().stdout)


def t_expsrc_choice_two_ways_left():
    """[預期結果 S13] 選擇點認「有人確認過」只剩兩路:S1 只有來源欄引原話、S2 只有〈出處舉證〉→ 都不算;S3 條款行寫了使用者日期加原話、S4 治理帳裁過 → 算。
    翻紅釘:〈出處舉證〉那一路沒刪 → S2 那條紅;沒查說成沒有人確認過 → 最後一條紅。"""
    m = _load_lumos_inproc()
    cl = "".join(f"- [S{n}] 當第{n}種,系統應折 100 元。{' 使用者 2026-12-01:「滿額就折 100 元」' if n == 3 else ''}\n" for n in (1, 2, 3, 4))
    text = _so_plan_text(quotes=_ex_q(1, "折 100 元"), clauses=cl, table=_ex_row("Q1「折 100 元」"), created="2026-12-30")
    old = text + "\n## 出處舉證\n\n| 對象 | 誰說的 | 依據 |\n|---|---|---|\n| S2 | 人說的 | Q1「折 100 元」 |\n"
    plan = "Projects/P_計劃.md"
    ruled = [{"kind": "situation-rule", "plan": plan, "clause_id": "S4", "clause_sha": m._clause_sha(cl.splitlines()[3])}]
    ok = lambda t: m._ChoiceClauseOk(lambda _p: t, lambda: (ruled, None))
    got = [ok(old).ok(plan, f"S{n}") for n in (1, 2, 3, 4)]
    check("S13 S1、S2 不算確認過;S3、S4 算", got == [False, False, True, True], str(got))
    check("S13 有舊標題的計劃講沒查,沒有的照舊", "沒查有沒有人確認過" in ok(old).say(plan) and ok(text).say(plan) == m._CHOICE_CLAUSE_NO_OK)
    check("S13 怎麼補那一句不再教人寫〈出處舉證〉", "出處舉證" not in m._CHOICE_CLAUSE_HOW_OK)


def t_expsrc_skeleton():
    """[預期結果 S14] 開新計劃帶出三節;照抄沒改直接跑表格檢查會講「表裡至少要有一列資料」,來源欄那一段不印、不點名。
    翻紅釘:骨架放一列範例 → 第二條紅。"""
    d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "ex1")
    run(kg, "new", "project", "骨架_計劃", expect_rc=0)
    txt = read(kg / "Projects" / "骨架_計劃.md")
    heads = [ln for ln in txt.splitlines() if ln.startswith("## ")]
    at = heads.index("## 驗收條款")
    check("S14 〈驗收條款〉後面接三節", heads[at + 1:at + 4] == ["## 預期值表", "## 留給實作", "## 不做"], str(heads))
    m = _load_lumos_inproc()
    data, probs = m._expected_table(txt, set(), set(), set())
    check("S14 表格檢查講至少要有一列資料", data is None and probs == ["表裡至少要有一列資料"], str(probs))
    check("S14 沒填的骨架不算毛病", m._es_table(txt)[:3] == ([], [], []), str(m._es_table(txt)))
    check("S14 提示寫明六件想過再加列", all(w in txt for w in ("剛好在邊界", "失敗或沒回應", "再來一次或同時來", "空的或多筆", "別人的或不合格的", "舊資料與其他入口")))


def _ex_push(plans, change=None, since="2026-12-20", clauses="", created="2026-12-21"):
    """推一支有比較的 C# 檔。plans:{多放的計劃名: 內文};第一份叫選擇_計劃,條款是 clauses。→ (擋下清單, 輸出)。"""
    src, hits = _cs_cmp()
    fake = _cs_fake_sg({src: hits})
    base = {f"{_KSP_V}/Projects/{n}.md": t for n, t in plans.items()}
    root = _cs_repo({_CS_MAIN: src} if change is None else change, clauses=clauses, created=created, base=base, commit_day=created)
    try:
        got, out, err, _f = _cs_push(root, fake, env={"LUMOS_EXPECTED_SOURCE_SINCE": since}, today="2026-12-28")
        return [str(b) for b in got], out + err
    finally:
        _ck_cleanup(root)
        _ksp_sh.rmtree(fake, ignore_errors=True)


def _ex_plan(clauses, created="2026-12-21"):
    return _cs_plan(clauses, created).replace("選擇_計劃", "另一份")


_EX_BLANK = "- [S1] 當<什麼時候>,系統應<怎樣>。 [scope:1] [test:<測試名>]\n"


def t_empty_plan_is_no_spec():
    """[預期結果 S15] 碰到的進行中計劃全部是沒有驗收條款的新計劃:擋無規格、點名每一份、印要補的那一行;照抄那一行沒改、或只剩撤除的條款也照擋。
    翻紅釘:有一份進行中就照過 → 第一條紅;照抄的範本算一條 → 那條紅。"""
    bad, out = _ex_push({})
    check("S15 零條款的新計劃 → 擋,訊息有計劃名與要補的那一行", len(bad) == 1 and "無規格 1 行" in bad[0] and "選擇_計劃" in bad[0] and "- [S1] 當<什麼時候>,系統應<怎樣>。 [scope:1] [test:<測試名>]" in bad[0] and "範圍沒碰到" not in bad[0], f"{bad} {out[-500:]}")
    bad, _o = _ex_push({"調研": _ex_plan("")})
    check("S15 再加一篇零條款的新調研筆記 → 擋,兩份都點名,講調研不用補", len(bad) == 1 and "選擇_計劃" in bad[0] and "調研" in bad[0] and "本來就不寫程式的不用補" in bad[0], str(bad))
    for name, cl in (("照抄那一行沒改", _EX_BLANK), ("只剩撤除的條款", "- [S1] 當開頁,系統應顯示。 [manual:已撤除,見另一份]\n"), ("只剩標了作廢的條款", "- [S1] 當開頁,系統應顯示。 [test:alphaCase] [status:superseded]\n")):
        bad, _o = _ex_push({}, clauses=cl)
        check(f"S15 {name} → 還是擋", len(bad) == 1 and "一條驗收條款都沒有" in bad[0], str(bad))


def t_empty_plan_allowed_cases():
    """[預期結果 S16] 同時碰到一份有條款的計劃、碰到的是生效日前的計劃、沒有選擇點 → 都不擋無規格;空計劃仍在進行中名單上。
    翻紅釘:只要有一份空的就擋 → 第一條紅;不看生效日 → 第二條紅。"""
    def said(bad, out):
        return "一條驗收條款都沒有" in " ".join(bad) or "無規格" in " ".join(bad) + out
    cases = (("零條款的總路線加一份有條款的計劃", _ex_push({"另一份": _ex_plan(_CK_CLAUSES)})), ("生效日前的零條款計劃", _ex_push({}, created="2026-12-10")), ("一份舊的空計劃加一份新的空計劃", _ex_push({"舊的": _cs_plan("", "2026-12-10")})),
             ("沒有選擇點的推送", _ex_push({}, change={"README.txt": "說明\n"})), ("換行寫條款、綁人工驗", _ex_push({}, clauses="- [S1] 當開頁,系統應顯示。 [manual:打開看]\n")))
    for name, (bad, out) in cases:
        check(f"S16 {name} → 不擋無規格", not said(bad, out), f"{bad} {out[-400:]}")
        check(f"S16 ★前置★ {name}:{'真的沒有' if name.startswith('沒有') else '真的有'}挑到選擇點,不是空過", (_CS_MAIN in " ".join(bad) + out) != name.startswith("沒有"), f"{bad} {out[-400:]}")
    m = _load_lumos_inproc()
    seen = []
    root = _cs_repo({_CS_MAIN: _cs_cmp()[0]}, clauses="", created="2026-12-21", base={f"{_KSP_V}/Projects/另一份.md": _ex_plan(_CK_CLAUSES)})
    try:
        guard, why = m._choice_guard(root, "main..HEAD", _lens_sha(root, "HEAD"), langs=("csharp",))
        check("S16 空計劃仍在進行中名單上,守的測試照舊", not why and [Path(p).stem for p in guard["live"]] == ["另一份", "選擇_計劃"] and len(guard["tests"]) == 2, str((why, guard and guard["live"])))
        with _sd_swap(m, _sd_docs=lambda rr, rel: (seen.append(Path(rel).stem), ({}, []))[1]):
            (root / m._SD_DIR).mkdir(parents=True, exist_ok=True)
            m._sd_points(m.Env(root / _KSP_V), root, "main..HEAD", _lens_sha(root, "HEAD"), {"guard": guard})
        check("S16 併題時空計劃的決定清單照樣去讀", sorted(seen) == ["另一份", "選擇_計劃"], str(seen))
    finally:
        _ck_cleanup(root)
