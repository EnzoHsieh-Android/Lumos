# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_undecided_rows:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 預期值表每一列固定編號(Projects/預期值表每一列固定編號_計劃)═══
# 判準來源:計劃〈預期值表〉各列。在真的 git 專案上跑指令,看回傳碼、計劃的字、治理帳;預期照計劃寫死,不拿被測程式自己的答案。
_RN_MARK_RE = re.compile(r" <!-- lumos:row=(n-[0-9a-f]{8}) -->")
_RN_NO = "要再問主人一次"
_RN_OLD = "主人否決過的內容"


class _rn(_ud):
    """_ud 加上看編號、搬列、登記用的幾個動作。"""

    def line(self, cid, n=0):
        return _ud_lines(self.text(), cid)[n]

    def num(self, cid, n=0):
        m = _RN_MARK_RE.search(self.line(cid, n))
        return m and m[1]

    def nums(self):
        return [m[1] for m in map(_RN_MARK_RE.search, (ln for ln in self.text().splitlines() if ln.startswith("| S"))) if m]

    def number(self, rc=0):
        return self.origin("--number", rc=rc)

    def stamped(self):
        return [r for e in self.gov("spec-gate", "row-numbered") for r in e["rows"]]

    def no(self, cid, said="不要折 30 元", **kw):
        return self.say(cid, said, "--means", "不要這樣", **kw)

    def other(self, cid, said="改成 20 元", **kw):
        return self.say(cid, said, "--means", "改成別的", **kw)

    def yes(self, cid, said="對的", **kw):
        return self.say(cid, said, "--as-is", **kw)

    def retype(self, cid, n=0):
        """拿掉編號、四格照舊:等於刪掉重打一模一樣的一列。"""
        self.edit(self.line(cid, n), _RN_MARK_RE.sub("", self.line(cid, n)))

    def drop(self, cid, n=0):
        ln = self.line(cid, n)
        self.edit(ln + "\n", "")
        return ln

    def after(self, cid, extra, n=0):
        ln = self.line(cid, n)
        self.edit(ln, ln + "\n" + extra)
        return self.text().splitlines().index(extra.split("\n")[0]) + 1

    def plan2(self, name, text):
        """另開一份計劃(不動治理帳)。"""
        self.plan.with_name(f"{name}_計劃.md").write_text(text, encoding="utf-8")

    def at(self, name):
        """換成操作另一份計劃。"""
        self.plan = self.plan.with_name(f"{name}_計劃.md")
        return self

    def origin(self, *a, rc=0):
        return self.run("spec-origin", self.plan.stem, *a, rc=rc)

    def view(self, plan=None):
        return super().view(plan or self.plan.stem)

    def sign(self, rc=0, plan=None):
        return super().sign(rc, plan or self.plan.stem)

    def und(self, rc=0):
        """機器讀的那一份。"""
        import json as _j
        return _j.loads(self.origin("--json", rc=rc).stdout).get("undecided")

    def stops(self, word, cid="S2"):
        """簽不了,而且那一條的那一句講到 word。"""
        r = self.sign(rc=2)
        return not self.signed() and any(f"{cid}:" in ln and word in ln for ln in r.stderr.splitlines()), r.stderr

    def passes(self):
        """簽得過 → (有沒有多一筆簽核, 畫面)。"""
        n = len(self.signed())
        r = self.run("signoff", self.plan.stem, "--expected", "--note", "對過需求了", rc=None)
        return r.returncode == 0 and len(self.signed()) == n + 1, r.stdout + r.stderr

    def stations(self):
        """選擇點的兩站(看工作目錄、推送時看提交)各自算主人確認過的條款 → (工作目錄的, 推送的)。
        推送那一站照雲端補查的嚴格模式再算一次(git 沒接上保護就丟例外),答案不一樣就多一格「雲端不同」。"""
        m = _load_lumos_inproc()
        _so_git(self.d, "add", "-A")
        _so_git(self.d, "commit", "-qm", "存一版", "--no-verify", "--allow-empty")
        text, plan, sha = self.text(), f"Projects/{self.plan.name}", _lens_sha(self.d, "HEAD")

        class ctx:
            @staticmethod
            def text_of(_p):
                return text
        here, push = m._choice_clause_ok_here(self.d, ctx), m._choice_clause_ok_at(self.d, sha, ctx, "push")
        cids = sorted(self.view().clauses)
        pushed = [c for c in cids if push.ok(plan, c)]
        m._git_strict_watch()
        m._GIT_STRICT[:] = [{}]
        try:
            cloud = m._choice_clause_ok_at(self.d, sha, ctx, "ci")
            again = [c for c in cids if cloud.ok(plan, c)]
        finally:
            m._GIT_STRICT.clear()
        return [c for c in cids if here.ok(plan, c)], pushed if again == pushed else [*pushed, f"雲端不同:{again}"]

    def halted(self):
        """有一筆沒有編號的否決:整張表簽不了,選擇點兩站也都不說哪一條主人確認過 → (對不對, 細節)。"""
        err, both = self.sign(rc=2).stderr, self.stations()
        return "沒有編號" in err and "整張表簽不了" in err and "沒有重問過就不要拿掉" in err + "沒有重問過就不要拿掉" * ("這一列沒改過" in err) and not self.signed() and both == ([], []), f"{both}\n{err}"

    def untag(self, q):
        """照畫面的第二步:拿掉那一筆標頭的「答 …」,原話留著。"""
        ln = next(ln for ln in self.text().splitlines() if ln.startswith(f"- [{q}] "))
        self.edit(ln, ln.split(" 答 ")[0])


def _rn_two(source=_UD_AI, body="折 30 元", **kw):
    return _rn([_UD_OK, ("S2", "部分退貨", body, source)], **kw)


def _rn_bar(text):
    return text.replace("|", "\uff5c")


def _rn_five(name, x, cid, want):
    got = [g[cid] for g in _ud_five(x, [cid])]
    check(name, got[3] in (want, None) and got[:3] + got[4:] == [want] * 4, str(got))      # 擋下時簽核只講擋下的原因,沒有逐條狀態


def t_row_no_stamped():
    """[固定編號 S1] 登記任何一筆回答、或跑蓋號指令時,整張表一起蓋;題號與簽核指紋不變。
    翻紅釘:只蓋回答的那一列 → 三列那條紅;讀格子時不拿掉標記 → 簽核那條紅;重跑又蓋 → 一字不變那條紅。"""
    rows = [("S1", "300 點", "折 30 元", _UD_AI), ("S2", "部分退貨", "照比例退", _UD_AI), ("S3", "過期", "不能用", _UD_AI)]
    with _rn(rows) as x:
        x.yes("S2")
        got, tail = x.nums(), next(ln for ln in x.text().splitlines() if "記的人:" in ln)
        check("S1 三列都有不同的編號,帳記三個,回答帶著自己的編號與指紋", len(set(got)) == 3 == len(got) and sorted(r["n"] for r in x.stamped()) == sorted(got) and re.search(rf";編號:{x.num('S2')};指紋:1-[0-9a-f]{{16}}-[0-9a-f]{{16}}\)$", tail), x.text())
        rec = next(r for r in x.stamped() if r["n"] == x.num("S2"))
        check("S1 帳上那一筆有計劃、題號、指紋與四格", [rec[k] for k in ("item", "clause", "input", "body", "source")] == [x.tid("S2"), "S2", "部分退貨", "照比例退", _UD_AI] and rec["fp"] in tail and x.gov("spec-gate", "row-numbered")[0]["plan"] == "Projects/P_計劃.md", str(rec))
        ans = x.gov("spec-gate", "answer-recorded")[0]["answers"][0]
        check("S1 登記回答的帳也記編號與指紋", (ans["n"], ans["fp"]) == (rec["n"], rec["fp"]), str(ans))
        was, n = x.text(), len(x.stamped())
        x.number()
        check("S1 已經全部有編號再跑一次:計劃一字不變、帳不多一筆", x.text() == was and len(x.stamped()) == n)
        x.edit(_ud_cl("S3"), _ud_cl("S3", "S4"))
        x.after("S3", f"| S4 | 換貨 | 不折 | {_UD_AI} |")
        x.yes("S4")
        check("S1 之後才加的列:登記時先蓋號,算主人確認過;別列的編號不動", x.view().clause("S4") == "owner" and x.nums()[:3] == got and x.num("S4") not in got, x.text())
        x.no("S3", "過期的不要擋")
        check("S1 回不要這樣:來源改成待問,編號還在", x.num("S3") == got[2] and x.line("S3").endswith("| 待問:主人另有說法(見 Q4) |"), x.line("S3"))
    with _rn(rows) as x:
        ids = [r["id"] for r in x.view().rows]
        was, before = x.text(), x.passes()[0]
        check("S1 沒登記過、沒蓋過號:照舊簽得過,表一字不變", before and x.text() == was)
        sha = x.signed()[0]["table_sha"]
        r = x.number()
        check("S1 簽過再蓋號:題號不變、指紋一樣、講蓋了幾列", [r_["id"] for r_ in x.view().rows] == ids and "3 列" in r.stdout and x.passes()[0] and x.signed()[1]["table_sha"] == sha, r.stdout)
        check("S1 蓋號之後計劃其他字都沒動", _RN_MARK_RE.sub("", x.text()) == was)
    with _rn([_UD_OK, ("S2", "部分退貨", "照比例退", _UD_AI + " <!-- 晚點補"), ("S2", "部分退貨", "折 30 元", _UD_AI), ("S2", "部分退貨", "折 30 元", _UD_AI)]) as x:
        odd = x.line("S2")
        r = x.number()
        no = x.text().splitlines().index(odd) + 1
        check("S1 有一列來源格有沒收尾的註解:其他列照蓋,那一列不動、講第幾行", x.num("S1") and x.num("S2", 1) and f"第 {no} 行" in r.stdout, r.stdout)
        check("S1 四格一樣的兩行:同一個編號,不算重複", x.num("S2", 1) == x.num("S2", 2) and not x.view().problems, x.text())
        was = x.text()
        r = x.say("S2", "對的", "--as-is", rc=2)
        check("S1 要登記的正是蓋不了的那一列:整件不登記、講第幾行", x.text() == was and f"第 {no} 行" in r.stderr, r.stderr)
    with _rn([_UD_OK], clauses=_ud_cl("S1", "S1")) as x:
        was = x.text()
        check("S1 條款寫了兩次:不蓋、講原因", "寫了兩次" in x.number().stdout and x.text() == was)
    with _rn_two() as x:
        x.origin("--number", "--json", rc=2)
        x.origin("--number", "--answer", x.tid("S2"), "--quote=對的", rc=2)
        check("S1 蓋號不跟別的一起用", not x.nums())


def t_row_no_checked():
    """[固定編號 S2] 編號重複、查不到、抄來的、貼反、寫壞都不簽,逐件講怎麼改;搬走、改檔名的照認。
    翻紅釘:驗編號任一種拿掉 → 對應那條紅;只認蓋號那一份的檔名 → 改檔名與整列搬走那兩條紅。"""
    import shutil
    with _rn_two() as x:
        x.yes("S2")
        ln = x.line("S2")
        x.after("S2", ln.replace("折 30 元", "折 50 元"))
        r = x.sign(rc=2)
        check("S2 複製一整列只改預期:講同一個編號與怎麼改", x.num("S2") in r.stderr and "同一個編號" in r.stderr and "--number" in r.stderr, r.stderr)
        check("S2 編號分不出是誰的:兩列都不說主人確認過", {r_["state"] for r_ in x.view().rows if r_["clause"] == "S2"} == {"ai"})
    with _rn_two() as x:
        x.number()
        base = x.text()
        x.edit(x.line("S1"), x.line("S1") + f"\n| S1 | 500 點 | 折 50 元 | {_UD_AI} |")
        x.number()
        left = x.text()
        x.plan.write_text(base, encoding="utf-8")
        x.edit(x.line("S2"), x.line("S2") + f"\n| S2 | 整筆退貨 | 不折 | {_UD_AI} |")
        x.number()
        new = next(ln for ln in left.splitlines() if "500 點" in ln)
        x.after("S1", new)
        check("S2 兩個分支各加一列、各自蓋號再合併:編號不同,簽得過", len(set(x.nums())) == 4 and x.passes()[0], x.text())
    for name, bad in (("改一個字", lambda n: n[:-1] + ("0" if n[-1] != "0" else "1")), ("自己打一個", lambda n: "n-00000001")):
        with _rn_two() as x:
            x.number()
            n, wrong = x.num("S2"), bad(x.num("S2"))
            x.edit(n, wrong)
            r = x.sign(rc=2)
            check(f"S2 編號{name}:講查不到是工具蓋的", wrong in r.stderr and "--number" in r.stderr, r.stderr)
            was = x.text()
            check(f"S2 編號{name}:登記到那一列也不收(登記了就會變成認得)", x.yes("S2", rc=2).returncode == 2 and x.text() == was)
            x.number()
            check(f"S2 編號{name}:再跑蓋號指令換一個新的,簽得過", x.num("S2") not in (n, wrong, None) and x.passes()[0], x.text())
    with _rn_two() as x:
        x.number()
        a, b = x.num("S1"), x.num("S2")
        x.plan.write_text(x.text().replace(a, "n-tmp").replace(b, a).replace("n-tmp", b), encoding="utf-8")
        r = x.sign(rc=2)
        check("S2 兩列的編號互換:講貼反了", "貼反" in r.stderr and a in r.stderr and b in r.stderr, r.stderr)
    with _rn([_UD_OK, ("S2", "部分退貨", "折 30 元", _UD_AI), ("S2", "部分退貨", "折 40 元", _UD_AI)]) as x:
        x.number()
        x.row("S2", body="折 20 元", n=0)
        x.row("S2", body="折 30 元", n=1)
        check("S2 門檻表往下移一格:不算貼反", not x.view().problems and x.passes()[0], str(x.view().problems))
    with _rn([_UD_OK, ("S2", "部分退貨", "折 30 元", _UD_AI), ("S2", "部分退貨", "折 30 元", "AI 定:沒選「40 元」,另一個理由")]) as x:
        x.number()
        check("S2 兩列只有來源不同:各有編號、不算貼反,簽得過", x.num("S2") != x.num("S2", 1) and x.passes()[0], str(x.view().problems))
    with _rn_two() as x:
        x.number()
        whole = x.text()
        x.plan2("乙", whole)
        r = x.sign(rc=2, plan="乙_計劃")
        check("S2 一列連編號複製到別份:抄的那一份不簽、講哪一份也有", "P_計劃" in r.stderr and "拿掉" in r.stderr, r.stderr)
        check("S2 蓋號的那一份照簽", x.passes()[0])
        x.plan.unlink()
        check("S2 原本那一份不在了(整份搬走、改檔名):照認", x.at("乙").passes()[0])
        x.plan2("丙", whole)
        check("S2 從甲搬到乙、再從乙複製到丙:抄的那一份不簽", "乙_計劃" in x.sign(rc=2, plan="丙_計劃").stderr)
    with _rn_two() as x:
        x.yes("S2")
        for p in x.d.rglob("*governance*"):
            if p.is_file() and "spec" not in p.name:
                p.write_text("\n".join(ln for ln in p.read_text(encoding="utf-8").splitlines() if "row-numbered" not in ln) + "\n", encoding="utf-8")
        check("S2 蓋號那一段帳漏了提交:有回答的那一列照認", not x.stamped() and x.view().clause("S2") == "owner" and not any(x.num("S2") in p for p in x.view().problems), str(x.view().problems))
    for where in ("甲", "丙"):
        with _rn_two() as x:
            x.plan = x.plan.rename(x.plan.with_name("甲_計劃.md"))
            x.number()
            row, rest = x.line("S2"), x.text()
            x.plan2("乙", rest)
            x.drop("S2")
            x.edit(_ud_cl("S2"), "")
            home = x.text()
            x.at("乙").drop("S1")
            x.edit(_ud_cl("S1"), "")
            x.no("S2")
            x.row("S2", body="折 20 元", source=_UD_AI)
            row = x.line("S2")
            x.drop("S2")
            x.at(where).plan.write_text(home.replace(_ud_cl("S1"), _ud_cl("S1", "S2")), encoding="utf-8")
            x.after("S1", row)
            ok, err = x.stops(_RN_NO)
            check(f"S2 搬到乙、在乙登記不要這樣並改好,再搬到{where}:照樣要再問", ok, err)
    with _rn_two() as x:
        x.no("S2")
        x.row("S2", body="折 20 元", source=_UD_AI)
        was = x.text()
        shutil.copy(x.plan, x.plan.with_name("乙_計劃.md"))
        x.plan.unlink()
        x.at("乙").yes("S2", "20 元可以")
        x.plan.unlink()
        x.at("P").plan.write_text(was, encoding="utf-8")
        check("S2 甲有一筆不要這樣,搬到乙回照這樣,再搬回甲:算主人確認過", x.view().clause("S2") == "owner", str([(a["q"], a["plan"], a["at"]) for a in x.view().answers]))
    for name, wrong in (("前面多一個字", lambda s: s.replace("row=n-", "row=xn-")), ("寫成大寫", lambda s: s.replace(_RN_MARK_RE.search(s)[0], _RN_MARK_RE.search(s)[0].upper()))):
        with _rn_two() as x:
            x.number()
            rc = x.gate().returncode
            x.edit(x.line("S2"), wrong(x.line("S2")))
            r, g = x.sign(rc=2), x.gate()
            no = next(i for i, ln in enumerate(x.text().splitlines(), 1) if "| 部分退貨 |" in ln)
            check(f"S2 編號{name}:簽核講位置或寫法不對、第幾行;規格閘的回傳碼不變", f"第 {no} 行" in r.stderr and "寫法" in r.stderr and g.returncode == rc and "條款欄要寫成" not in g.stdout + g.stderr, r.stderr + g.stdout)
    with _rn_two() as x:
        x.number()
        m = _RN_MARK_RE.search(x.line("S2"))[0]
        x.edit(x.line("S2"), x.line("S2").replace(m, "").replace("部分退貨", "部分退貨" + m))
        check("S2 編號搬到別格:講位置不對", "位置" in x.sign(rc=2).stderr)
    with _rn_two("AI 定:沒選「別種」,註解寫成 `<!-- lumos:row=n-3fa91c02 -->` 這樣") as x:
        check("S2 ★不能誤報★ 行內程式碼裡的範例不算", x.passes()[0], str(x.view().problems))
    with _rn([_UD_OK, ("S2", "部分退貨", "顯示 10 20", _UD_AI), ("S2", "部分退貨", "顯示 1020", _UD_AI)]) as x:
        r = x.number()
        check("S2 去掉空白後一樣、字義不同的兩行:是兩列,各蓋各的,簽得過", x.num("S2") and x.num("S2", 1) and x.num("S2") != x.num("S2", 1) and x.passes()[0], r.stdout)


def t_row_no_twice():
    """[固定編號 S2] 一行有兩個編號(別列的貼進別的格子):講第幾行,不簽。翻紅釘:只看條款格 → 紅。"""
    with _rn_two() as x:
        x.number()
        x.row("S2", source=f"{x.source('S2')}{_RN_MARK_RE.search(x.line('S1'))[0]}")
        no, r = x.text().splitlines().index(x.line("S2")) + 1, x.sign(rc=2)
        check("S2 別列的編號貼進來源格:講第幾行、位置不對", f"第 {no} 行有編號的註解,但位置或寫法不對" in r.stderr, r.stderr)


def t_row_print_fields():
    """[固定編號 S3] 兩個指紋各算哪些字。預期照計劃寫死「變」或「不變」。
    翻紅釘:空白拿掉或併成一個 → 空白那幾條紅;只用一個指紋 → 條款原句那條紅;直接接在一起 → 格子分界那條紅;換字形 → Q9 那幾條紅。"""
    m = _load_lumos_inproc()

    def fp(sent="應折 30 元。", given="300 點", body="折 30元"):
        ver, c, k = m._ud_module().fingerprint(*map(m._ud_content, (sent, given, body))).split("-")
        check("S3 指紋的長相", ver == "1" and len(c) == len(k) == 16)
        return c, k
    base = fp()
    for name, body in (("30元改 30 元", "折 30 元"), ("兩個半形空格", "折  30元"), ("全形空格", "折\u300030元"), ("跳格", "折\t30元")):
        check(f"S3 {name}:中間的空白算內容,內容指紋變", fp(body=body)[1] != base[1] and fp(body=body)[0] == base[0])
    for name, kw in (("夾看不見的字", {"body": "折 3\u200b0元"}), ("輸入前後多空白", {"given": " 300 點 "}), ("預期前後多空白", {"body": " 折 30元 "})):
        check(f"S3 {name}:兩個都不變", fp(**kw) == base)
    c = fp(sent="不應折 30 元。")
    check("S3 條款原句改反:只有條款句指紋變", c[0] != base[0] and c[1] == base[1])
    for name, a, b in (("30 改 300", "折 30 元", "折 300 元"), ("少一個逗號", "不,可以", "不可以"), ("英數字之間的空白", "顯示 10 20", "顯示 1020"), ("全形數字之間的空白", "顯示 \uff11\uff10 \uff12\uff10", "顯示 \uff11\uff10\uff12\uff10"),
                       ("英文字之間的空白", "is not able", "is notable"), ("大小寫", "5MB", "5Mb"), ("引號換字形", "「折」", "『折』"), ("方括號換字形", "[折]", "\uff3b折\uff3d"), ("角括號換字形", "<折>", "\uff1c折\uff1e"), ("反引號換字形", "`折`", "\uff40折\uff40")):
        x, y = fp(body=a), fp(body=b)
        check(f"S3 {name}:內容指紋變、條款句的不變", x[1] != y[1] and x[0] == y[0])
    check("S3 輸入「甲」預期「乙丙」跟輸入「甲乙」預期「丙」不一樣", fp(given="甲", body="乙丙")[1] != fp(given="甲乙", body="丙")[1])
    for name, a, b in (("單引號裡", "名字是 '王 A'", "名字是 '王A'"), ("「」裡", "顯示「王 A」", "顯示「王A」"), ("『』裡", "顯示『折 30 元』", "顯示『折30元』"), ("彎引號裡", "顯示\u201c折 3\u201d", "顯示\u201c折3\u201d"), ("彎單引號裡", "顯示\u2018折 3\u2019", "顯示\u2018折3\u2019"),
                       ("雙引號裡", '存成 "王 A"', '存成 "王A"'), ("反引號裡", "跑 `折 A`", "跑 `折A`"), ("引號裡的空白加到頭尾", "顯示「折」", "顯示「 折」"), ("前面有撇號", "don't 顯示 '王 A'", "don't 顯示 '王A'"), ("前面有吋號", '12" 螢幕顯示 "王 A"', '12" 螢幕顯示 "王A"'),
                       ("單引號前面貼著英文", "N'王 A'", "N'王A'"), ("單引號前面貼著數字", "錯誤碼 E01'查無 A'", "錯誤碼 E01'查無A'"), ("雙引號前面貼著數字", '回 400"餘額 A"', '回 400"餘額A"'), ("前面有一對空的", "b' ' + '王 A'", "b' ' + '王A'"), ("單引號開頭的年代", "'90s 顯示 '王 A'", "'90s 顯示 '王A'"), ("同一種引號包兩層", "顯示「甲「乙」丙 A」", "顯示「甲「乙」丙A」"), ("兩種引號交錯", "顯示「它's 王 A」", "顯示「它's 王A」"), ("兩對引號之間", "「王」 或 B「李」", "「王」或B「李」"), ("引號裡兩個空白改一個", "顯示「a  b」", "顯示「a b」"),
                       ("英文逗號後面", "顯示 a, b", "顯示 a,b"), ("負號前面", "3 -2", "3-2"), ("兩個中文字之間", "存成王 小明", "存成王小明")):
        check(f"S3 {name}:有沒有空白是內容,指紋變", fp(body=a)[1] != fp(body=b)[1], f"{a} / {b}")
    for name, a, b in (("中文與括號之間", "折 30 元 (含稅)", "折30元(含稅)"), ("全形標點旁邊", "先折 , 再退。 完成 ,好", "先折, 再退。完成,好"), ("中文與百分比", "打 9% 折", "打9%折"), ("全形標點後面接英文", "顯示\uff0c abc", "顯示\uff0cabc"), ("英文後面接全形標點", "顯示 abc \uff0c好", "顯示 abc\uff0c好"), ("引號外面", "顯示 「折」 就好", "顯示「折」就好"), ("沒配對的引號", "折 30 元「", "折30元「"), ("只有一個撇號", "don't 顯示 5 元", "don't 顯示5元"), ("引號外面、前後都有", "先 1 顯示「折」 再 2", "先1顯示「折」再2"), ("英數字之間一個改兩個", "10 20", "10  20")):
        check(f"S3 {name}:機器分不出是不是排版,一律算內容,指紋變", fp(body=a)[1] != fp(body=b)[1], f"{a} / {b}")
    for o, c in ("\uff02\uff02", "\uff07\uff07", "\uff40\uff40", "\u301d\u301e", "\u301d\u301f", "\uff62\uff63", "\ufe41\ufe42", "\ufe43\ufe44", "\xab\xbb", "\u2039\u203a", "\u201e\u201c", "\u201a\u2018", "\u201f\u201d", "\u201b\u2019", "\u2e42\u201f"):
        check(f"S3 {o}{c} 裡:有沒有空白是內容,指紋變", fp(body=f"顯示 {o}王 A{c}")[1] != fp(body=f"顯示 {o}王A{c}")[1])
    for c in "\u3001\u3002\u300a\u3011\uff01\uff08\uff0c\uff0f\uff1a\uff1b\uff1f\uff20\uff3b\uff3d\uff5b\uff5d\uff5e":
        check(f"S3 全形標點 {c} 旁邊接英文:空白算內容", fp(body=f"a {c} b") != fp(body=f"a{c}b"))
    for c in "\u2e9f\u3042\u3105\u4e00\u9fa5\ufa11\U00020bb7":
        check(f"S3 {c} 跟英數之間、跟中文之間的空白都算內容", fp(body=f"{c} 5") != fp(body=f"{c}5") and fp(body=f"{c} 元") != fp(body=f"{c}元"))
    for name, pair in (("引號", ("顯示「餘額不足」", "顯示『餘額不足』")), ("方括號", ("顯示 [退]", "顯示 \uff3b退\uff3d")), ("角括號", ("顯示 <退>", "顯示 \uff1c退\uff1e")), ("反引號", ("顯示 `退`", "顯示 \uff40退\uff40"))):
        with _rn_two(body=pair[0]) as x:
            x.yes("S2")
            was = x.view().clause("S2")
            x.row("S2", body=pair[1])
            check(f"S3 確認過之後{name}換字形:不再算主人確認過", (was, x.view().clause("S2")) == ("owner", "ai"), x.line("S2"))
    with _rn_two(body="折 30元") as x:
        x.yes("S2")
        x.row("S2", body="折 30 元")
        check("S3 加一個空白:不再算主人確認過", x.view().clause("S2") == "ai", x.text())
        x.row("S2", body="折 30元", source="AI 定:沒選「別種」,換個理由")
        x.edit(x.line("S2"), x.line("S2").replace("| S2 ", "| S3 "))
        x.edit("- [S2]", "- [S3]")
        x.after("S1", f"| S1 | 新的 | 插在前面 | {_UD_AI} |")
        check("S3 空白改回來、改來源、換條款編號、往下搬一行:還是主人確認過", x.view().clause("S3") == "owner", x.text())


def t_row_confirm_by_number():
    """[固定編號 S4] 確認過只認同一個編號、兩個指紋都相同的那一筆照這樣。
    翻紅釘:不看編號 → 重打那條紅;手寫的也認 → 手寫那條紅;只看內容指紋 → 條款改反那條紅。"""
    with _rn_two() as x:
        x.yes("S2")
        check("S4 照這樣、沒再動:主人確認過", x.view().clause("S2") == "owner")
        ln = x.drop("S2")
        x.after("S1", ln)
        check("S4 拿掉又原樣貼回來:照拿掉之前算、不列成拿掉", x.view().clause("S2") == "owner" and not x.view().gone)
        x.edit(" 2 種情形時,系統應照", " 2 種情形時,系統不應照")
        check("S4 條款原句改反:不算", x.view().clause("S2") == "ai")
        x.edit("系統不應照", "系統應照")
        x.row("S2", body="折 300 元")
        check("S4 改掉預期:不算", x.view().clause("S2") == "ai")
        x.row("S2", body="折 30 元")
        check("S4 改回一字不差:又算", x.view().clause("S2") == "owner")
        x.retype("S2")
        check("S4 拿掉編號重打一模一樣的:不算", x.view().clause("S2") == "ai")
        x.number()
        check("S4 重打之後蓋新編號:也不算,但簽得過", x.view().clause("S2") == "ai" and x.passes()[0])
    with _rn_two() as x:
        x.number()
        tid = x.tid("S2")
        x.edit("## 驗收條款", f"- [Q2] 主人 2026-12-22 答 {tid} 照這樣\n  > 對的\n  (問的是:S2:「部分退貨」→「折 30 元」;{_UD_AI})\n\n## 驗收條款")
        out = x.sign().stdout
        check("S4 手寫的照這樣:不算確認過,講用指令再登記", x.view().clause("S2") == "ai" and any("沒有編號" in ln and "--answer" in ln for ln in out.splitlines()), out)
    with _rn([_UD_OK, ("S2", "部分退貨", "照比例退", _UD_AI)]) as x:
        x.yes("S2")
        x.edit("- [S2]", "- [S7]")
        x.edit("| S2 ", "| S7 ")
        check("S4 條款改編號、原句沒動:仍算主人確認過", x.view().clause("S7") == "owner")
        x.edit("| S7 ", "| S2 ")
        x.edit("- [S7]", "- [S2]")
        x.row("S2", source="AI 定:沒選「全退」,換個理由")
        ask = x.origin().stdout.partition("要再給主人看的")[0].partition("AI 先定的")[0]
        check("S4 確認過之後只換來源的理由:題號變了也不再拿去問", x.view().clause("S2") == "owner" and x.tid("S2") not in ask, ask)


def t_row_change_must_change():
    """[固定編號 S5] 現在的內容是主人否決過的、或有一筆否決沒有編號 → 不簽;問他之後表改過就不登記。
    翻紅釘:第 4、5 種判斷拿掉 → 內容沒改那幾條紅;手寫的否決只印 → 手寫那兩條紅;記現在表上的 → 題號那條紅。"""
    src = "Q2「改成 20 元」"
    with _rn_two() as x:
        x.other("S2")
        x.row("S2", source=src)
        ok, err = x.stops("內容還沒改")
        check("S5 改成別的、表沒照改:不簽,講主人講了別的答案、內容還沒改", ok and "別的答案" in err, err)
        check("S5 講他又要現在這個的話,把同一句原話登記照這樣", "--as-is" in err, err)
        x.edit("第 2 種情形時", "第 2 種狀況時")
        check("S5 只改條款句子:照樣不簽", x.stops("內容還沒改")[0])
        x.row("S2", body="折 20 元")
        ok, out = x.passes()
        check("S5 預期改好:簽得過,列進要再給主人看", ok and "改成 20 元" in _ex_part(out, "要再給主人看的 1 件"), out)
    with _rn_two() as x:
        x.no("S2")
        x.other("S2", "20 元")
        x.row("S2", source="Q3「20 元」")
        check("S5 先回不要這樣、再回 20 元,預期仍是 30 元:不簽", x.stops("內容還沒改")[0])
    with _rn_two() as x:
        x.other("S2")
        x.row("S2", body="折 20 元", source=src)
        x.other("S2", "還是 30 元好")
        x.row("S2", body="折 30 元", source="Q3「還是 30 元好」")
        ok, err = x.stops("同一句原話")
        check("S5 改成 20 又說還是 30 好:不簽,講把同一句原話對這一列登記照這樣", ok, err)
        x.yes("S2", "還是 30 元好")
        check("S5 登記之後簽得過、算主人確認過", x.passes()[0] and x.view().clause("S2") == "owner")
    with _rn_two() as x:
        x.no("S2")
        x.say("S2", "不知道,你先弄", "--means", "你先弄", "--undo", "設定值")
        x.row("S2", source="Q3「你先弄」")
        check("S5 不要 30 元之後回你先弄、預期還是 30 元:不簽,講是否決過的內容", x.stops(_RN_OLD)[0], x.stops(_RN_OLD)[1])
        x.row("S2", body="折 10 元")
        check("S5 改成別的值就簽得過", x.passes()[0])
    with _rn_two() as x:
        old, was = x.tid("S2"), x.line("S2")
        x.row("S2", body="折 20 元")
        keep = x.text()
        r = x.other(old, rc=2)
        check("S5 問他之後表先改過才登記:不登記,講改回問他時的樣子、登記完再改", x.text() != keep and not x.gov("spec-gate", "answer-recorded") and "改回" in r.stderr and "登記完再改" in r.stderr and "現在的題號" in r.stderr and "--answer" in r.stderr and "照這樣" in r.stderr, r.stderr)
        x.edit(x.line("S2"), was)
        x.other(old)
        x.edit(x.text().split("- [Q2]")[1].split("\n")[0], " 主人 2026-12-22")      # 擋下時記的那一筆:照畫面拿掉「答 …」
        x.row("S2", body="折 20 元", source="Q3「改成 20 元」")
        check("S5 照做之後簽得過", x.passes()[0], x.text())
    with _rn_two() as x:
        x.no("S2")
        x.row("S2", body="折 20 元", source=_UD_AI)
        x.yes("S2", "20 元可以")
        check("S5 前提:20 元算主人確認過", x.view().clause("S2") == "owner")
        x.row("S2", body="折 30 元")
        check("S5 又改回 30 元:不簽,講是否決過的內容", x.stops(_RN_OLD)[0], x.stops(_RN_OLD)[1])
    with _rn_two() as x:
        x.other("S2")
        x.row("S2", source=src, body="折  30元")
        ok, err = x.stops("內容還沒改")
        check("S5 改成別的、表只動了空白:不算改過,簽不過", ok, err)
        check("S5 改成別的、表只動了空白:出處報告把兩版並排、講只有空白不同", "只有空白不同" in _ex_part(x.origin().stdout, "要再給主人看的 1 件"))
    with _rn_two() as x:
        x.no("S2")
        x.row("S2", source=_UD_AI, body="折  30元")
        check("S5 不要這樣、表只動了空白:照樣要再問", x.stops(_RN_NO)[0])
    for means in ("不要這樣", "改成別的"):
        with _rn_two() as x:
            tid, n = x.tid("S2"), x.text().splitlines().index("## 驗收條款") + 1
            x.edit("## 驗收條款", f"- [Q2] 主人 2026-12-22 答 {tid} 另有說法\n  > 我不要這個\n  (這一筆是:{means};記的人:AI 代記)\n\n## 驗收條款")
            for name, change in (("什麼都沒動", lambda: None), ("只改來源的理由", lambda: x.row("S2", source="AI 定:沒選「別種」,換個理由")), ("只改條款句子", lambda: x.edit("第 2 種情形時", "第 2 種狀況時"))):
                change()
                r = x.sign(rc=2)
                check(f"S5 手寫一筆{means}、{name}:整張不簽,講第幾行、用指令再登記", f"第 {n} 行" in r.stderr and "沒有編號" in r.stderr and "--answer" in r.stderr, r.stderr)
            x.edit(f" 答 {tid} 另有說法", "")
            check(f"S5 拿掉手寫{means}那一行標頭的「答 …」:簽得過", x.passes()[0])
    with _rn_two("待問:要不要折 30 元") as x:
        r = x.say("S2", "對", "--as-is", rc=2)
        check("S5 待問、主人回對:講先把來源從待問改掉再登記照這樣,不叫人登記成改成別的", "先把來源" in r.stderr and "也這樣寫" not in r.stderr, r.stderr)
        x.row("S2", source=_UD_AI)
        x.say("S2", "對", "--as-is")
        check("S5 改掉待問之後,一個字的「對」登記得進去、算主人確認過", x.view().clause("S2") == "owner" and "  > 對\n" in x.text(), x.text())
        check("S5 其他種類照舊要兩個字以上", "2 個實字" in x.say("S1", "不", "--means", "不要這樣", rc=2).stderr)
    with _rn_two("待問:要不要折 30 元") as x:
        x.other("S2")
        x.row("S2", source=src)
        check("S5 待問、主人回改成 20 元,預期不動:不簽", x.stops("內容還沒改")[0])


def t_row_bare_reject_way_out():
    """[固定編號 S5] 手寫的否決擋住整張表時,照畫面上寫的做要走得通,而且否決要記在他當時看到的內容上。
    翻紅釘:只教拿掉、不先教重問 → 講法那幾條紅。"""
    how = "把那一列(連來源)與那一條條款的句子改回問他時的樣子"
    for name, kw in (("只改來源", {"source": "AI 定:沒選「別種」,換個理由"}), ("預期也改了", {"body": "折 20 元"}), ("只改條款句子", None)):
        with _rn_two() as x:
            old, was, sent = x.tid("S2"), x.line("S2"), _ud_cl("S2")
            x.edit("## 驗收條款", f"- [Q2] 主人 2026-12-22 答 {old} 另有說法\n  > 不要折 30 元\n\n## 驗收條款")
            r = x.sign(rc=2)
            check("S5 題號還在表上:給得出可以照抄的指令", f"--answer {old} " in r.stderr and how not in r.stderr, r.stderr)
            if kw:
                x.row("S2", **kw)
            else:
                x.edit(sent, sent.replace("應", "不應", 1))
            r, r2 = x.sign(rc=2), x.no(old, rc=2)
            check(f"S5 {name}、題號跟著變:簽核與登記都先教重問、用現在的題號登記,再教拿掉;要記他對舊那一版怎麼說就改回問他時的樣子", all(how in y.stderr and old in y.stderr and "①照現在這一版重問主人,用現在的題號登記;②登記好,才把 Q2 標頭" in y.stderr and "沒有重問過就不要拿掉" in y.stderr for y in (r, r2)) and "整個拿掉、表上沒有東西可問的才直接做②" in r2.stderr and "已經記在 Q2" in r2.stderr, r.stderr + r2.stderr)
            x.edit(x.line("S2"), was)
            if not kw:
                x.edit(sent.replace("應", "不應", 1), sent)
            x.no(old)
            x.edit(f" 答 {old} 另有說法", "")
            x.row("S2", source=_UD_AI)
            check(f"S5 {name}:照做之後否決還在,內容沒改就簽不了", x.stops(_RN_NO)[0], x.stops(_RN_NO)[1])
            x.row("S2", body="折 20 元")
            x.yes("S2", "20 元可以")
            check(f"S5 {name}:改成 20 元、他說可以:簽得過", x.passes()[0])
            x.row("S2", body="折 30 元")
            r = x.sign(rc=2)
            check(f"S5 {name}:再改回他否決過的 30 元:簽不了", any("S2:" in ln and _RN_OLD in ln for ln in r.stderr.splitlines()) and len(x.signed()) == 1, r.stderr)


def t_row_hint_says_all():
    """[固定編號 S2 S5] 問他之後改過字:改哪一種(輸入、預期、來源、條款句子)、在哪一站碰到,畫面都講齊要改回什麼、用哪個題號、登記完再改;照做走得通。
    翻紅釘:BACK 少講一樣 → 那一樣的 16 條紅;任一站不用 BACK → 那一站的紅。"""
    sent = _ud_cl("S2")
    flip = sent.replace("應", "不應", 1)
    must = ("把那一列", "連來源", "那一條條款的句子", "改回問他時的樣子", "登記完再改")
    hurts = {"輸入": {"given": "整筆退貨"}, "預期": {"body": "折 20 元"}, "來源": {"source": "AI 定:沒選「別種」,換個理由"}, "條款句子": None}

    def bare(x, old):
        x.edit("## 驗收條款", f"- [Q2] 主人 2026-12-22 答 {old} 另有說法\n  > 不要折 30 元\n\n## 驗收條款")

    def copied(x, old):
        x.yes("S2")
        x.plan2("乙", x.text())
        x.at("乙")

    def again(x):
        x.retype("S1")
        x.retype("S2")
        x.number()
    sites = (("簽核碰到手寫的否決", bare, lambda x, old: x.sign(rc=2), None), ("登記手寫過的否決", bare, lambda x, old: x.no(old, rc=2), None),
             ("登記沒登記過的題號", lambda x, old: None, lambda x, old: x.no(old, rc=2), None), ("登記抄來的那一份", copied, lambda x, old: x.no(old, rc=2), again))
    for site, setup, ask, then in sites:
        for what, kw in hurts.items():
            with _rn_two() as x:
                old = x.tid("S2")
                setup(x, old)
                was = x.line("S2")
                if kw:
                    x.edit(was, was.replace("部分退貨", kw["given"])) if "given" in kw else x.row("S2", **kw)
                else:
                    x.edit(sent, flip)
                check(f"S5 {site}、改{what}:現場成立(題號真的變了)", x.tid("S2") != old)
                err = ask(x, old).stderr
                check(f"S5 {site}、改{what}:該講的都講", not [w for w in (*must, f"--answer {old}") if w not in err], f"少講 {[w for w in (*must, f'--answer {old}') if w not in err]}\n{err}")
                x.edit(x.line("S2"), was)
                if not kw:
                    x.edit(flip, sent)
                if then:
                    then(x)
                x.no(old)
                check(f"S5 {site}、改{what}:照做登記得進去,記成他說不要", x.view().clause("S2") == "undecided" and any("不要" in str(e) for e in x.gov("spec-gate", "answer-recorded")), x.text())


_RN_GAPS = (("數字", "顯示 10 20", "顯示 1020"), ("引號裡", "顯示「王 A」", "顯示「王A」"), ("兩個中文字之間", "存成王 小明", "存成王小明"), ("引號前面貼英文", "名字是 N'王 A'", "名字是 N'王A'"))

_RN_MARKS = (("句尾句號", "折 30 元", "折 30 元。"), ("全形逗號", "先折,再算", "先折\uff0c再算"), ("全形數字", "折 30 元", "折 \uff13\uff10 元"), ("大小寫", "顯示 VIP", "顯示 vip"))      # 看得見的字不一樣,讀表那一段也不准自己換掉


def t_row_gap_stale_item():
    """[固定編號 S3 S5] 問完主人、還沒登記就改表,再拿問他時的題號登記:都不收,講內容改過、拿現在這一版重問;只差空白的另外講明,舊的新的並排。他說的是不要或要改的,寫回原話、整張表簽不了,表上的字不動。照這樣之後才改的,不再算確認過。
    翻紅釘:讀表時先把句號、全半形或大小寫換掉 → 那幾組紅;題號不看空白 → 前四組全紅;只差空白的那句拿掉 → 講法那幾條紅;問之前沒蓋過號的不講 → 最後一條紅。"""
    import json as _j
    for name, old, new in (*_RN_GAPS, ("中英文之間", "折 30元", "折 30 元"), ("換了字", "折 30 元", "折 20 元"), *_RN_MARKS):
        gap = name not in ("換了字", *(c[0] for c in _RN_MARKS))
        for how, flags in (("照這樣", ("--as-is",)), ("不要這樣", ("--means", "不要這樣")), ("改成別的", ("--means", "改成別的"))):
            with _rn_two(body=old) as x:
                x.number()
                tid = x.tid("S2")
                x.row("S2", body=new)
                was = x.text()
                err = x.say(tid, "就照這樣好了" if how == "照這樣" else "不要這個", *flags, rc=2).stderr
                lines = err.splitlines()
                check(f"S5 {name}改過再用舊題號登記「{how}」:不收、帳上沒有", not x.gov("spec-gate", "answer-recorded"), err)
                if how == "照這樣":
                    check(f"S5 {name}「照這樣」:計劃沒動,講現在的題號", x.text() == was and x.tid("S2") in err, err)
                else:
                    ok, more = x.halted()
                    check(f"S5 {name}「{how}」:寫成沒有編號的一筆、那一列的字不動,直接去簽不過", ok and "記成 Q2" in err and x.line("S2") in was, err + more)
                check(f"S5 {name}「{how}」:講內容改過、拿現在這一版重問", "內容改過" in err and "重問" in err and tid in err, err)
                check(f"S3 {name}「{how}」:{'講只有空白不同' if gap else '不講只有空白不同'},舊的新的各一行", ("只有空白不同" in err) == gap and any(ln.strip().startswith("舊:") for ln in lines) and any(ln.strip().startswith("新:") for ln in lines), err)
                if gap:
                    check(f"S3 {name}「{how}」:空白印得出來", "\u2423" in err, err)
        with _rn_two(body=old) as x:
            x.number()
            q, tid = x.d / "q.json", x.tid("S2")
            x.row("S2", body=new)
            q.write_text(_j.dumps([{"id": tid, "question": "怎麼做", "options": {"A": old, "B": "別的做法"}, "now": "A"}], ensure_ascii=False), encoding="utf-8")
            err = x.origin("--asked", str(q), "--quote=A", rc=2).stderr
            check(f"S5 {name}用選項代號登記:也不收,講法一樣", "內容改過" in err and "重問" in err and ("只有空白不同" in err) == gap, err)
        with _rn_two(body=old) as x:
            x.yes("S2")
            x.row("S2", body=new)
            out = x.sign().stdout
            check(f"S3 照這樣之後{name}才改:不再算確認過,簽核清單講{'只有空白不同' if gap else '現在的內容'}", x.view().clause("S2") == "ai" and "他確認過之後又改了" in out and ("只有空白不同" in out) == gap, out)
    with _rn_two(body="顯示 10 20") as x:
        tid = x.tid("S2")
        x.row("S2", body="顯示 1020")
        err = x.no(tid, rc=2).stderr
        check("S5 問之前沒蓋過號:不收,講查不到當時那一版、下次先跑 --number", "查不到" in err and "--number" in err and "只有空白不同" not in err, err)
    with _rn_two(body="顯示 10 20") as x:
        x.number()
        x.row("S2", body="顯示 10 30")
        x.number()
        tid = x.tid("S2")
        x.row("S2", body="顯示 1030")
        err = x.no(tid, rc=2).stderr
        check("S3 蓋過號又改過的列,問之前再跑一次 --number:講得出問他時那一版", "只有空白不同" in err and "10\u242330" in err, err)
        check("S3 補記那一版不換編號、不算新蓋的", len({r["n"] for r in x.stamped()}) == 2, str(x.stamped()))
    with _rn_two(body="長" * 300 + " 尾") as x:
        x.number()
        tid = x.tid("S2")
        x.row("S2", body="長" * 300 + "尾")
        err = x.no(tid, rc=2).stderr
        check("S3 差在紀錄截斷的後面:照樣判得出只差空白,講明截斷", "只有空白不同" in err and "截斷" in err, err)
    with _rn_two() as x:
        x.number()
        tid = x.tid("S2")
        sent = _ud_cl("S2")
        x.edit(sent, sent.replace("系統應", "系統 應"))
        err = x.no(tid, rc=2).stderr
        check("S3 只在條款句子加一個空白:也不收,講只有空白不同、印條款句", "只有空白不同" in err and "系統\u2423應" in err, err)


def t_row_stale_after_answer():
    """[固定編號 S5 S13] 以前登記過的題號,那一列的內容改過之後再拿來登記:跟沒登記過的一樣不收;他說不要或要改的,整張表簽不了、選擇點兩站也都不說主人確認過;照畫面兩步做完才簽得過。
    只有來源動過、或整列拿掉的,照舊可以改口。組合全部走一遍的那一支在計劃的審查卷證。
    翻紅釘:以前登記過就照收 → 「不收」那幾條紅;只印請重問 → 「直接去簽」那幾條紅;只看那一列、不停整張表 → 改回確認過那一版那條紅;選項代號不擋 → 代號那幾條紅。"""
    import json as _j
    for name, new in (("只差空白", "顯示 1020"), ("夾看不見的字", "顯示 10\u200d 20"), ("換了字", "顯示 30")):
        for before in ("照這樣", "不要這樣", "改成別的"):
            for how in ("不要這樣", "改成別的", "代號"):
                with _rn_two(body="顯示 10 20") as x:
                    x.number()
                    tid = x.tid("S2")
                    x.yes("S2") if before == "照這樣" else x.say("S2", "這個不行", "--means", before)
                    x.row("S2", body=new, source=_UD_AI)
                    if how == "代號":
                        q = x.d / "q.json"
                        q.write_text(_j.dumps([{"id": tid, "question": "怎麼做", "options": {"A": "顯示 10 20", "B": "別的做法"}, "now": "A"}], ensure_ascii=False), encoding="utf-8")
                        err = x.origin("--asked", str(q), "--quote=B", rc=2).stderr
                    else:
                        err = x.say(tid, "這樣不對要改", "--means", how, rc=2).stderr
                    tag = f"S5 登記過{before}、{name}之後拿舊題號登記{how}"
                    check(f"{tag}:不收,講內容改過、請重問、兩步的順序", len(x.gov("spec-gate", "answer-recorded")) == 1 and "內容改過" in err and "①照現在這一版重問主人" in err and "②登記好" in err and "沒有重問過就不要拿掉" in err, err)
                    ok, err = x.halted()
                    check(f"{tag}:直接去簽,擋下", ok and ("別的做法" if how == "代號" else "這樣不對要改") in x.text(), err)
                    x.row("S2", body="顯示 10 20", source=_UD_AI)
                    x.retype("S2")
                    ok, err = x.halted()
                    check(f"{tag}:改回他看過的那一版、編號也掉了,還是擋著", ok, err)
                    x.row("S2", body=new)
                    x.number()
                    x.yes("S2", "現在這樣可以")
                    ok, err = x.halted()
                    check(f"{tag}:只做第一步(重問並登記)還是擋著", ok, err)
                    x.untag("Q3")
                    check(f"{tag}:兩步都做完就簽得過,兩站都算主人確認過", x.passes()[0] and x.view().clause("S2") == "owner" and x.stations() == (["S2"], ["S2"]), x.text())
    with _rn_two() as x:
        tid = x.tid("S2")
        x.yes("S2")
        x.row("S2", source="AI 定:沒選「別種」,換個理由")
        x.no(tid)
        check("S5 ★不能誤擋★ 登記過、只有來源動過:照舊可以改口,而且簽不過", x.stops(_RN_NO)[0], x.text())
    with _rn_two() as x:
        tid = x.tid("S2")
        x.yes("S2")
        x.drop("S2")
        x.edit(_ud_cl("S2"), "")
        x.no(tid, "拿掉就對了")
        check("S5 ★不能誤擋★ 登記過、整列拿掉:照舊可以改口,簽得過", len(x.gov("spec-gate", "answer-recorded")) == 2 and x.passes()[0])
    with _rn_two() as x:
        x.number()
        tid = x.tid("S2")
        x.row("S2", body="折 20 元")
        x.no(tid, rc=2)
        x.other("S2", "改成 25 元")
        x.untag("Q2")
        check("S5 重問時他講了別的答案:照一般的待問擋,講有人回了、表還沒改", x.stops("表還沒改")[0], x.stops("表還沒改")[1])
        x.row("S2", body="折 25 元", source="Q3「改成 25 元」")
        check("S5 照他講的改好:簽得過", x.passes()[0])
    with _rn_two() as x:
        x.number()
        q, one, tid = x.d / "q.json", x.tid("S1"), x.tid("S2")
        x.row("S2", body="折 20 元")
        q.write_text(_j.dumps([{"id": i, "question": k, "options": {"A": "折 30 元", "B": "別的做法"}, "now": "A"} for i, k in ((one, "第一題"), (tid, "第二題"))], ensure_ascii=False), encoding="utf-8")
        err = x.origin("--asked", str(q), "--quote=BA", rc=2).stderr
        ok, more = x.halted()
        check("S5 同一份題目檔有一題是舊題號、整份不收:另一題他要改的也寫回、擋住,講那一列沒改過、用原題號再登記", ok and f"①這一列沒改過,用 --answer {one} 把這句話再登記一次" in err and "--means" in err and "--asked" in err and "沒有登記過就不要拿掉" in err and x.source("S1") == _UD_SRC1, err + more)
        check("S5 他回的是選項代號:講題目檔要先拿掉舊題號的那幾題", "題目檔先拿掉題號是舊的那幾題、代號也跟著拿掉" in err, err)
        was = x.text()
        x.origin("--asked", str(q), "--quote=BA", rc=2)
        check("S5 題目檔重跑一次:不多記", x.text() == was)
        q.write_text(_j.dumps(_j.loads(q.read_text(encoding="utf-8"))[:1], ensure_ascii=False), encoding="utf-8")
        n = len(x.gov("spec-gate", "answer-recorded"))
        x.origin("--asked", str(q), "--quote=B")
        check("S5 照畫面講的,題目檔拿掉舊題號那一題、代號跟著拿掉:登記得進去,還是簽不過", len(x.gov("spec-gate", "answer-recorded")) == n + 1 and x.sign(rc=2).returncode == 2)
        x.other("S1", "別的做法")
        x.row("S1", body="折 99 元", source="Q4「別的做法」")
        x.untag("Q2")
        check("S5 那一題重新登記、照改之後簽得過", x.passes()[0], x.text())


def t_row_stale_no_row():
    """[固定編號 S5] 舊題號查不到是哪一列(問之前沒蓋過號)、或編號是抄來的:他說不要或要改的記成沒有編號的一筆,整張表簽不了;重跑同一個指令不重記。沒登記過就整列拿掉的也一樣,拿掉標頭才解開。
    翻紅釘:只印請重問 → 前兩條紅;每跑一次多記一筆 → 第三條紅;拿掉的不寫 → 整列拿掉那條紅;只比原話、不比題號與種類 → 「另外記一筆」紅。"""
    with _rn_two() as x:
        old = x.tid("S2")
        x.edit("## 驗收條款", f"- [Q2] 主人 2026-12-22 答 {old} 照這樣\n  > 不要折 30 元\n\n## 驗收條款")
        x.row("S2", body="折 20 元")
        check("S5 手寫的照這樣沒有編號:不是否決,不擋", x.view().blocked() == [], str(x.view().blocked()))
        err = x.no(old, rc=2).stderr
        check("S5 同一句話手寫成照這樣過:這次說不要,另外記一筆、擋住", "記成 Q3" in err and x.halted()[0], err)
    with _rn_two() as x:
        old = x.tid("S2")
        x.row("S2", body="折 20 元")
        err = x.no(old, rc=2).stderr
        r = x.sign(rc=2)
        check("S5 問之前沒蓋過號:講查不到、記成 Q2、整張表簽不了", "查不到" in err and "記成 Q2" in err and "沒有編號" in r.stderr and not x.gov("spec-gate", "answer-recorded"), err + r.stderr)
        was = x.text()
        x.no(old, rc=2)
        check("S5 重跑同一個指令:計劃不變", x.text() == was)
        x.yes("S2", "20 元可以")
        check("S5 重問登記了、那一筆還沒處理:照樣簽不過", "沒有編號" in x.sign(rc=2).stderr)
        x.edit(x.text(), was)
        for name, said in (("換行寫成別種", "不要折\r\n30 元"), ("單獨的歸位字", "不要折\r31 元"), ("分行記號", "不要折\u202832 元"), ("分解形的字", "不要 cafe\u0301 折扣"), ("行尾空白", "不要折 \n33 元")):
            x.no(old, said, rc=2)
            keep = x.text()
            err = x.no(old, said, rc=2).stderr
            check(f"S5 原話有{name}:記了一筆,重跑不多記", keep != was and x.text() == keep and "已經記在" in err, err)
            x.edit(keep, was)
        x.say(old, "這樣太多了", "--means", "改成別的", rc=2)
        check("S5 同一題、另一句話:另外記一筆;他說改成別的就照那一種記", x.text().count(f" 答 {old} 另有說法") == 2 and "  > 這樣太多了\n  (這一筆是:改成別的;" in x.text(), x.text())
        x.edit(x.text(), was)
        x.yes("S2", "20 元可以")
        x.no(one := "t-0000beef", rc=2)
        check("S5 同一句話、另一個題號:另外記一筆", f"答 {old} 另有說法" in x.text() and f"答 {one} 另有說法" in x.text(), x.text())
        x.edit(f" 答 {one} 另有說法", "")
        x.edit(f" 答 {old} 另有說法", "")
        check("S5 照畫面拿掉標頭的「答 …」:簽得過,原話還在", x.passes()[0] and "  > 不要折 30 元" in x.text())
    with _rn_two() as x:
        x.yes("S2")
        old = x.tid("S2")
        x.plan2("乙", x.text())
        x.at("乙").row("S2", body="折 50 元")
        x.no(old, rc=2)
        for c in ("S1", "S2"):
            x.retype(c)
        x.number()
        x.row("S2", source=_UD_AI)
        check("S5 抄來的那一份:換好編號、把待問改掉也還簽不過", "沒有編號" in x.sign(rc=2).stderr, x.text())
        check("S5 抄來的那一份擋住時,原本那一份不受影響", x.at("P").passes()[0] and x.view().clause("S2") == "owner")
    with _rn_two() as x:
        x.number()
        old = x.tid("S2")
        x.drop("S2")
        x.edit(_ud_cl("S2"), "")
        err = x.no(old, rc=2).stderr
        ok, more = x.halted()
        check("S5 沒登記過、整列拿掉的:寫成沒有編號的一筆、擋住,講表上沒有東西可問的才直接做第二步", ok and "已經不在這張表上了" in err and "直接做②" in err, err + more)
        x.untag("Q2")
        check("S5 ★不能誤擋★ 真的拿掉了、標頭也拿掉:簽得過,原話還在", x.passes()[0] and "  > 不要折 30 元" in x.text())
    with _rn_two() as x:
        x.number()
        old = x.tid("S2")
        x.drop("S2")
        x.after("S1", f"| S2 | 部分退貨 | 扣 20 元 | {_UD_AI} |")
        err = x.no(old, rc=2).stderr
        check("S5 刪掉重打、換了字:分不出是不是同一列,當成改過、擋住", "分不出是不是同一列" in err and x.halted()[0], err)


def t_row_split_advice():
    """[固定編號 S5] 簽不了的時候,哪一種情況都不建議先簽其他條款:只是待問、說過不要或要改、後來又回了別的、有一行讀不進去、舊題號寫成沒有編號的一筆。
    翻紅釘:_ud_sign_stop 加回那一句 → 每一條都紅;只在某一種加回 → 那一條紅。"""
    def quiet(name, x, more=""):
        err = x.sign(rc=2).stderr + more
        check(f"S5 {name}:不建議先簽其他條款", "擋下" in err and "先簽" not in err and "搬到" not in err, err)
    with _rn_two(source=_UD_ASK) as x:
        quiet("只是待問、沒有人回過", x)
    for means in ("不要這樣", "改成別的"):
        with _rn_two() as x:
            x.say("S2", "這個不行", "--means", means)
            quiet(f"說過{means}、表還沒改", x)
            x.row("S2", source=_UD_AI)
            quiet(f"說過{means}、只換來源", x)
            x.say("S2", "不知道,你先弄", "--means", "你先弄", "--undo", "設定值")
            x.row("S2", source=_UD_AI)
            quiet(f"說過{means}、後來說你先弄", x)
        with _rn_two() as x:
            x.say("S2", "這個不行", "--means", means)
            x.edit(x.line("S2"), x.line("S2").replace("|", "\uff5c"))
            quiet(f"說過{means}、那一列變成讀不進去", x)
        with _rn_two() as x:
            x.number()
            tid = x.tid("S2")
            x.row("S2", body="折 20 元")
            quiet(f"舊題號說{means}、寫成沒有編號的一筆,登記與簽核兩個畫面", x, x.say(tid, "這個不行", "--means", means, rc=2).stderr)


def t_row_stale_cannot_write():
    """[固定編號 S5 S14] 擋下時計劃寫不進去、或讀不了:回傳 2,講沒有全部做到、重跑同一個指令,不說已經擋住;寫得進去之後重跑就擋得住。
    翻紅釘:寫失敗照樣印記成哪一筆 → 第二條紅;失敗當沒事 → 第一條紅。"""
    m = _load_lumos_inproc()
    for name, fn, fake in (("寫", "_situation_rule_write", lambda _p, _t: ("計劃寫不進去(測試);計劃沒動", False)), ("讀", "_situation_rule_read", lambda _p: (None, "計劃讀不了(測試)"))):
        with _rn_two() as x:
            x.number()
            tid, was = x.tid("S2"), getattr(m, fn)
            x.row("S2", body="折 20 元")
            keep = x.text()
            setattr(m, fn, fake)
            try:
                err = x.no(tid, rc=2).stderr
            finally:
                setattr(m, fn, was)
            check(f"S14 計劃{name}不了:講沒有全部做到、為什麼、重跑同一個指令", "沒有全部做到" in err and "(測試)" in err and "重跑同一個指令" in err, err)
            check(f"S14 計劃{name}不了:計劃一字沒動,也不說記成哪一筆", x.text() == keep and "記成 Q" not in err and "整張表簽不了" not in err, err)
            x.no(tid, rc=2)
            check(f"S14 計劃{name}得了之後重跑:擋得住", x.halted()[0])
    with _rn_two() as x:
        x.number()
        tid = x.tid("S2")
        x.row("S2", body="折 20 元")
        keep = x.text()
        err = x.no(tid, "[S9] 當甲時,系統應乙", rc=2).stderr
        check("S14 原話會被當成條款:不寫,講沒有全部做到", x.text() == keep and "沒有全部做到" in err and "當成條款" in err, err)


def t_row_refused_gap_same():
    """[固定編號 S5] 他不要的、要改的那個內容,表上只動空白或夾看不見的字不算改過:簽不過,講他要的就是改空白時怎麼辦;確認過的反過來,只差空白就不算確認過。
    翻紅釘:否決也要一字不差才算同一個內容 → 前面各組紅;條款句跟內容一起比 → 「連條款句也動」那組紅。"""
    for name, new in (("空白拿掉", "顯示 1020"), ("空白多一個", "顯示 10  20"), ("全形空白", "顯示 10\u300020"), ("零寬連字", "顯示 10\u200d 20"), ("方向記號", "顯示 10 \u202e20"), ("變體選擇", "顯示 10 20\ufe0f"), ("盲文空白", "顯示 10 20\u2800")):
        for means in ("不要這樣", "改成別的"):
            with _rn_two(body="顯示 10 20") as x:
                x.say("S2", "這個不行", "--means", means)
                x.row("S2", body=new, source="Q2「這個不行」")
                ok, err = x.stops(_RN_NO if means == "不要這樣" else "內容還沒改")
                check(f"S5 {means}、表只動了{name}:簽不過", ok, err)
                if means == "改成別的":
                    check(f"S5 {means}、{name}:講只差空白不算改過、他要的就是改空白怎麼辦", "不算改過" in err and "就是改空白" in err and "再問他一次" in err, err)
                x.row("S2", source=_UD_AI)
                check(f"S5 {means}、{name},來源也換掉:照樣簽不過", not x.passes()[0])
                x.yes("S2", "就是要這樣排")
                check(f"S5 {means}、{name}:再問過、他說好就簽得過", x.passes()[0])
    with _rn_two(body="顯示 10 20") as x:
        x.other("S2", "這個不行")
        x.row("S2", body="顯示 1020", source="Q2「這個不行」")
        x.edit("第 2 種情形時", "第 2 種狀況時")
        check("S5 連條款句也動:內容只差空白,照樣簽不過", x.stops("內容還沒改")[0])
        x.row("S2", body="顯示 1021")
        check("S5 ★不能誤擋★ 內容真的換了字:簽得過,列給主人看", "他說改成別的" in x.passes()[1] and len(x.signed()) == 1)
    with _rn_two(body="顯示 10 20") as x:
        x.no("S2", "這個不行")
        x.row("S2", body="顯示 30", source=_UD_AI)
        x.yes("S2", "30 可以")
        x.row("S2", body="顯示 1020")
        check("S5 改好確認過,又改回只跟否決那一版差空白的:簽不過", x.stops(_RN_OLD)[0], x.stops(_RN_OLD)[1])


def t_row_moved_words():
    """[固定編號 S5] 舊題號不收時講的是哪一種:換了條款編號、整列拿掉、刪掉重打只差空白,各講各的。翻紅釘:換條款編號也說只有空白不同 → 第一條紅;只認編號 → 第三條紅。"""
    with _rn_two() as x:
        x.number()
        tid = x.tid("S2")
        x.edit(x.line("S2"), x.line("S2").replace("| S2 ", "| S3 "))
        x.edit("- [S2]", "- [S3]")
        err = x.no(tid, rc=2).stderr
        check("S5 只換條款編號:不說只有空白不同,舊的新的印條款編號", "只有空白不同" not in err and "舊:條款編號「S2」" in err and "新:條款編號「S3」" in err, err)
    with _rn_two() as x:
        x.number()
        tid = x.tid("S2")
        x.row("S2", body="顯示 10 20")
        x.drop("S2")
        x.edit(_ud_cl("S2"), "")
        err = x.no(tid, rc=2).stderr
        check("S5 整列拿掉:講拿掉了、當時寫什麼、原話怎麼留", "那一列已經不在這張表上了" in err and "部分退貨" in err and "一般的一筆" in err, err)
    with _rn_two(body="顯示 10 20") as x:
        x.number()
        tid = x.tid("S2")
        x.retype("S2")
        x.row("S2", body="顯示 1020")
        err = x.no(tid, rc=2).stderr
        check("S5 刪掉編號重打、只差空白:照樣講得出只有空白不同", "只有空白不同" in err and "10\u242320" in err, err)


def t_row_stale_details():
    """[固定編號 S5 S8 S14] 擋下之後各處講的、記的細節。
    翻紅釘:照這樣也放寬成只差空白 → 第一條紅;其他每一條各守一處,名字就是那一處。"""
    with _rn_two(body="顯示 10 20") as x:
        x.no("S2", "這個不行")
        x.row("S2", body="顯示 1020", source=_UD_AI)
        ok, err = x.stops("不要這樣")
        check("S5 換成只差空白的、還沒再問:簽不過", ok, err)
        x.yes("S2", "黏在一起的可以")
        check("S5 他對只差空白的那一版說好:簽得過", x.passes()[0])
        x.row("S2", body="顯示 10 20")
        err = x.sign(rc=2).stderr
        check("S5 又改回他否決過的那一版:對另一版說好不算,簽不過;內容一模一樣時不講只差空白", _RN_OLD in err and "不算改過" not in err, err)
        x.row("S2", body="顯示 10  20")
        err = x.sign(rc=2).stderr
        check("S5 改回去又多一個空白:也簽不過,講不算改過、他要的就是改空白怎麼辦", _RN_OLD in err and "不算改過" in err and "就是改空白" in err, err)
    with _rn_two() as x:
        x.number()
        tid = x.tid("S2")
        x.row("S2", body="折 20 元")
        was = x.text()
        x.say(tid, "!", "--means", "不要這樣", rc=2)
        check("S5 引的話不成話:先講那件事,計劃不動", x.text() == was)
        for name, said, flags in (("你先弄", "不知道,你先弄", ("--means", "你先弄", "--undo", "設定值")), ("照這樣", "就照這樣好了", ("--as-is",)), *((f"沒寫種類、只回「{w}」", w, ()) for w in ("好的", "可以", "照建議做", "ok"))):
            err = x.say(tid, said, *flags, rc=2).stderr
            check(f"S5 {name}不是否決:走到題號那一關(講內容改過,不是別的原因先退掉),計劃不動、簽得過", "內容改過" in err and "整張表簽不了" not in err and x.text() == was and x.passes()[0], err)
        x.say(tid, "這樣不對", rc=2)
        check("S5 沒寫種類的當成不要這樣:擋住", "(這一筆是:不要這樣;記的人:AI 代記)" in x.text(), x.text())
        x.run("signoff", "P_計劃", "--expected", "--note", "對過需求了", rc=2)
        check("S8 簽不了的紀錄把它算進要再問", x.gov("signoff", "expected-undecided")[-1]["undecided_rows"]["again"] == 1, str(x.gov("signoff", "expected-undecided")[-1]))
    with _rn_two() as x:
        tid = x.tid("S2")
        x.other("S2")
        src = x.source("S2")
        x.row("S2", body="折 20 元")
        x.no(tid, rc=2)
        check("S5 來源本來就是待問:不動它,另外擋住整張表", x.source("S2") == src and "Q2" in src and x.halted()[0], x.line("S2"))
    with _rn([_UD_OK, ("S2", "部分退貨", "折 30 元", _UD_AI), ("S2", "整筆退貨", "不折", _UD_AI)]) as x:
        x.number()
        tid = x.tid("S2")
        x.drop("S2")
        err = x.no(tid, rc=2).stderr
        check("S5 同一條還有一列、本來就在的:講那一列拿掉了,不說變成了另一列;照樣擋住", "已經不在這張表上了:" in err and "整筆退貨" not in err and x.halted()[0], err)
    with _rn_two(body="顯示 10 20") as x:
        x.number()
        tid = x.tid("S2")
        x.retype("S2")
        x.row("S2", body="顯示 1020")
        x.edit(x.line("S2"), x.line("S2").replace("| S2 ", "| S3 "))
        x.edit("- [S2]", "- [S3]")
        err = x.no(tid, rc=2).stderr
        check("S5 編號不見、條款也換號、只差空白:認得出來,擋住", "舊:條款編號「S2」" in err and "新:條款編號「S3」" in err and x.halted()[0], err)
    with _rn_two() as x:
        x.yes("S2")
        tid = x.tid("S2")
        for p in x.d.rglob("*governance*"):
            if p.is_file() and "spec" not in p.name:
                p.write_text("\n".join(ln for ln in p.read_text(encoding="utf-8").splitlines() if "row-numbered" not in ln) + "\n", encoding="utf-8")
        x.row("S2", body="折 20 元")
        err = x.no(tid, rc=2).stderr
        check("S5 蓋號那一段帳漏了、有登記過的回答:照樣講得出舊的新的,擋住", "舊:預期「折 30 元」" in err and x.halted()[0], err)
    with _rn_two() as x:
        x.number()
        x.row("S1", body="改成別種結果")
        x.yes("S2")
        seen = [r for g in x.gov("spec-gate", "row-numbered") for r in g["rows"] if r.get("again")]
        check("S3 登記別列的回答時,改過還沒記的那一列也補記這一版", [r["item"] for r in seen] == [x.tid("S1")], str(seen))
    m = _load_lumos_inproc()
    got, was = [], m._ud_book_rows
    m._ud_book_rows = lambda *a, **_k: got.extend(a[5])
    try:
        m._ud_record_stamps(None, "P", [{"n": "補", "again": 1}, {"n": "新"}])
    finally:
        m._ud_book_rows = was
    check("S14 新蓋的先寫、補記的後寫:寫到一半斷掉時漏的是補記", [g["n"] for g in got] == ["新", "補"], str(got))


def t_row_seen_versions():
    """[固定編號 S3 S5 S14] 補記他看過的那一版與並排講法的細節,直接餵資料,不開專案。
    翻紅釘:補記每次都記、有毛病或帳讀不到也記、補記當成蓋號、空白記號少一種、沒動過的格子也印、紀錄寫壞就當掉 → 各自那條紅。"""
    m = _load_lumos_inproc()
    u = m._ud_module()
    plan = "Projects/P_計劃.md"

    def table(*rows):
        return "## 需求原話\n\n- [Q1] 主人 2026-12-22\n  > 好的好的\n\n## 驗收條款\n\n- [S1] 當甲時,系統應乙。 [manual:打開看一次]\n\n## 預期值表\n\n| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n" + "".join(f"| S1 | {a} | {b} | {c} |\n" for a, b, c in rows)

    def view(text, recs, error=None):
        return m._ud_view(plan, text, True, [{"kind": "row-numbered", "plan": plan, "ts": "1", "rows": recs}], error)
    src = "AI 定:沒選「丙」,理由夠長"
    text, first, _skip, _err = m._ud_number(view(table(("甲 乙", "折 30 元", src)), []), table(("甲 乙", "折 30 元", src)))
    item = first[0]["item"]
    check("S3 前提:第一次是蓋號,不是補記", len(first) == 1 and "again" not in first[0], str(first))
    check("S3 沒改過再跑一次:不多記", m._ud_number(view(text, first), text)[:2] == (text, []))
    moved = text.replace("折 30 元", "折 30  元")
    out, more, _skip, _err = m._ud_number(view(moved, first), moved)
    check("S3 改過再跑:補記一筆、編號不換、表不動", out == moved and [(r["n"], r.get("again")) for r in more] == [(first[0]["n"], 1)], str(more))
    check("S3 補記過再跑:不再記", m._ud_number(view(moved, [*first, *more]), moved)[1] == [])
    only_src = text.replace("理由夠長", "換個理由")
    check("S3 只改來源(指紋沒變、題號變了):也補記", len(m._ud_number(view(only_src, first), only_src)[1]) == 1)
    book = view(moved, [*first, *more]).book
    check("S3 補記的不算蓋過號,只進看過的版本", len(book.stamps) == 1 and len(book.seen) == 2, str(book))
    check("S14 帳讀不到:不補記", m._ud_number(view(moved, first, error="壞了"), moved)[1] == [])
    check("S14 沒給帳(選擇點):判不出記過沒有,不補記", u.View(view(moved, first).rows, [], view(moved, first).tools, new=True).unrecorded() == [])
    row = next(ln for ln in moved.splitlines() if "lumos:row" in ln)
    twice = moved.replace(row, row + "\n" + row.replace("甲 乙", "丁"))
    check("S3 編號有毛病的列:不補記", view(twice, first).problems and not [r for r in m._ud_number(view(twice, first), twice)[1] if r.get("again")], str(view(twice, first).problems))
    check("S3 說幾列:補記的分開講", m._ud_stamped_zh([*first, *more]) == "預期值表蓋了 1 列編號,另有 1 列改過內容、補記這一版" and m._ud_stamped_zh(first) == "預期值表蓋了 1 列編號")
    for name, now, old, new in (("半形", "折 30  元", "預期「折␣30␣元」", "預期「折␣30␣␣元」"), ("全形", "折 30\u3000元", "預期「折␣30␣元」", "預期「折␣30□元」"), ("跳格", "折 30\t元", "預期「折␣30␣元」", "預期「折␣30<U+0009>元」")):
        got = view(text.replace("折 30 元", now), first).moved(item)
        check(f"S3 {name}空白印成看得見的記號,沒動過的格子不印", got[1:] == ["舊:" + old, "新:" + new], str(got))
    got = view(only_src, first).moved(item)
    check("S3 只改來源:並排印來源,空白照原樣", got[1:] == [f"舊:來源「{src}」", "新:來源「AI 定:沒選「丙」,換個理由」"] and "只有空白" not in got[0], str(got))
    got = view(text.replace("理由夠長", "理由 夠長"), first).moved(item)
    check("S3 來源只差空白:也講只有空白不同", "只有空白不同" in got[0] and "理由␣夠長" in got[2], str(got))
    long = "很長的情形" * 60
    text2, got2, _skip, _err = m._ud_number(view(table((long, "折 30 元", src)), []), table((long, "折 30 元", src)))
    got = view(text2.replace("折 30 元", "折 20 元"), got2).moved(got2[0]["item"])
    check("S3 沒動過的長格子(紀錄裡截斷的)不印,只印改過的那一格", got[1:] == ["舊:預期「折 30 元」", "新:預期「折 20 元」"], str(got)[:300])
    now, said = view(moved, first), lambda fp: {"n": first[0]["n"], "fp": fp}
    check("S8 清單上只差空白的:講一句、舊的新的各一行", now.gap_lines(now.rows[0], said(first[0]["fp"])) == [u.ONLY_GAPS, "舊:預期「折␣30␣元」", "新:預期「折␣30␣␣元」"])
    flip = moved.replace("系統應乙", "系統應丙")
    check("S8 條款句也改了:不講只有空白不同", view(flip, first).gap_lines(view(flip, first).rows[0], said(first[0]["fp"])) == [])
    got = view(text.replace("折 30 元", "折\u200d 30 元"), first).moved(item)
    check("S3 只差看不見的字:印成看得見的記號", "只有空白不同" in got[0] and "折<U+200D>\u242330" in got[2], str(got))
    check("S14 帳上的短碼格數不對(寫壞、別的版本):當成沒有,不拿來比", view(text, [{**first[0], "loose": first[0]["loose"][:2]}]).book.seen[0]["loose"] == ["", "", ""])
    both = moved.replace("理由夠長", "換個理由")
    check("S8 來源也改了:清單上照樣只講內容的空白", view(both, first).gap_lines(view(both, first).rows[0], said(first[0]["fp"])) == [u.ONLY_GAPS, "舊:預期「折␣30␣元」", "新:預期「折␣30␣␣元」"])
    check("S8 內容沒動:不講", now.gap_lines(now.rows[0], said(now.rows[0]["fp"])) == [] and view(text, first).gap_lines(view(text, first).rows[0], said(first[0]["fp"])) == [])
    other = m._ud_number(view(text.replace("折 30 元", "打九折"), first), text.replace("折 30 元", "打九折"))[1]
    third = view(moved, [*other, *first])
    check("S8 同一個編號有好幾版:照他回答的那一版比", third.gap_lines(third.rows[0], said(other[0]["fp"])) == [] and len(third.gap_lines(third.rows[0], said(first[0]["fp"]))) == 3)
    for name, bad in (("沒有", None), ("不是清單", "字"), ("空的", []), ("少一格", ["a"])):
        v = view(moved, [{**first[0], "loose": bad}])
        check(f"S14 紀錄的短碼{name}:不當掉,講內容改過、不說只有空白不同", "內容改過" in v.moved(item)[0] and "只有空白" not in v.moved(item)[0] and v.gap_lines(v.rows[0], said(first[0]["fp"])) == [])
    renum = {**first[0], "n": "n-0000000b"}
    got = view(moved.replace(first[0]["n"], "n-0000000b").replace("折 30  元", "打九折"), [first[0], renum]).moved(item)
    check("S5 同一版換過編號:照最後那個編號找現在的列", "內容改過" in got[0] and got[2] == "新:預期「打九折」", str(got))
    got = view(text.replace("系統應乙", "系統應丙"), first).moved(item)
    check("S5 條款句子換了字:不說只有空白不同,印條款句", "只有空白" not in got[0] and got[1:] == ["舊:條款句「當甲時,系統應乙。」", "新:條款句「當甲時,系統應丙。」"], str(got))
    told = m._ud_moved(view(moved, first), item)
    check("S5 整段話:講重問、講改回去、講不要拿現在的題號登記他對舊那一版的回答", all(w in told for w in (u.ASK_AGAIN, u.BACK.format(item), "不要拿現在的題號登記他對舊那一版的回答")), told)
    three = text.replace(line := next(ln for ln in text.splitlines() if "lumos:row" in ln), "\n".join((line, line.replace(first[0]["n"], "n-0000000c"), line.replace(f" <!-- lumos:row={first[0]['n']} -->", ""))))
    out, more, skip, _err = m._ud_number(view(three, first), three)
    check("S2 內容一樣的三行,兩行編號不同、一行沒有:不蓋、講只留一行", out == three and more == [] and "只留一行" in skip[0], str((more, skip)))
    check("S5 沒給帳:不當掉,講查不到", "查不到" in u.View(now.rows, [], now.tools, new=True).moved(item)[0])
    check("S3 拆開寫跟合起來寫的同一個字(NFC):算一樣", m._ud_content("cafe\u0301") == m._ud_content("caf\xe9"))
    check("S5 問他的那一行:格子裡的空白照原樣留著", "「甲  乙」" in m._ud_asked("S1", "甲  乙", "折", src), m._ud_asked("S1", "甲  乙", "折", src))
    bare = view(moved, first)._bare_zh(item)
    check("S5 手寫的否決、題號變了:簽核那一句也講改了什麼", "只有空白不同" in bare and "新:預期" in bare, bare)


def t_row_one_cleaner():
    """[固定編號 S3] 題號、指紋、登記、簽核比「是不是同一版」都用同一支整理函式。做法有兩道:把那一支換成別的整理法,每一處要一起變;
    這幾塊程式裡不准再出現自己整理字的呼叫,要用的列明是哪一支、為什麼。
    翻紅釘:任何一處改成自己 strip、split、換字 → 至少一道紅。"""
    import ast
    m = _load_lumos_inproc()
    real, table = m._ud_content, "## 需求原話\n\n- [Q1] 主人 2026-12-22\n  > 好的好的\n\n## 驗收條款\n\n- [S1] 當甲時,系統應{}。 [manual:打開看一次]\n\n## 預期值表\n\n| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n| S1 | {} | {} | AI 定:沒選「丙」,{} |\n"

    def one(*c):
        r = m._ud_view("Projects/P_計劃.md", table.format(*c), True, []).rows[0]
        return r["id"], r["fp"]
    base = ("做事", "三元", "折四元", "理由夠長")
    try:
        m._ud_content = lambda s: real(s).replace("四", "五").replace("三", "五").replace("做", "辦").replace("夠", "很")
        for name, c in (("條款句", ("辦事", *base[1:])), ("輸入", (base[0], "五元", *base[2:])), ("預期", (*base[:2], "折五元", base[3])), ("來源", (*base[:3], "理由很長"))):
            check(f"S3 整理函式換掉,{name}的題號與指紋一起跟著變", one(*base) == one(*c), f"{one(*base)} {one(*c)}")
        rep = {"ud": m._ud_view("Projects/P_計劃.md", table.format(*base), True, [])}
        check("S3 整理函式換掉,選項對現況的比對跟著變", m._sa_now_refuse(rep, rep["ud"].rows[0]["id"], "A", "折五元") is None)
    finally:
        m._ud_content = real
    for name, a, b in (*_RN_GAPS, ("中英文之間", "折 30元", "折 30 元"), ("空白改兩個", "a b", "a  b"), ("跳格", "a b", "a\tb"), ("全形空白", "a b", "a\u3000b"), ("不斷行空白", "a b", "a\u00a0b"), *_RN_MARKS):
        for k, where in enumerate(("條款句", "輸入", "預期", "來源")):
            x, y = (one(*base[:k], s + "夠長夠長" * (k == 3), *base[k + 1:]) for s in (a, b))
            check(f"S3 {where}的{name}不一樣:題號變" + ("" if k == 3 else "、指紋變"), x[0] != y[0] and (k == 3 or x[1] != y[1]), f"{x} {y}")
        rep = {"ud": m._ud_view("Projects/P_計劃.md", table.format("做事", "三元", a, "理由夠長"), True, [])}
        check(f"S3 選項跟表上只差{name}:不算同一格", m._sa_now_refuse(rep, rep["ud"].rows[0]["id"], "A", b) is not None)
    ok = {"_ud_content": {"nfc", "strip"}, "_es_view": {"nfc"}, "_ud_view": {"nfc"}, "_ud_put_back_edit": {"nfc"}, "_ud_holders": {"nfc"}, "_ud_record": {"nfc"}, "_ud_ruled": {"nfc"}, "_ud_plan_key": {"nfc"},      # 後六支:整篇讀進來時、比計劃名字時
          "_ud_hand": {"normalize", "_strip_zero_width", "lower"}, "_ud_answers": {"lstrip"}, "_ud_leftover": {"strip"}, "_ud_numbers": {"sub"}, "_ud_line_mark": {"sub"},      # 認手寫的題號、登記行、空行、註解的位置
          "_ud_asked": {"replace", "translate"}, "_ud_print_sign": {"split"}, "said": {"split"}, "_ud_not_wanted": {"strip", "split"}, "derived": {"strip", "rstrip"}, "_one": {"lstrip"},      # 印給人看的那一行、他的原話
          "_ud_number": {"nfc", "split", "sub"}, "_ud_edit": {"nfc", "split"}, "read_tail": {"rstrip"}, "set_source": {"strip", "rstrip", "replace"},      # 切行、改寫計劃
          "_sent_of": {"split"}, "_body_of": {"split"}, "loose": {"split"},      # 前兩支切指紋字串;loose 只拿來講「只有空白不同」、認出他否決過的內容
          "_clause_body_of": {"strip", "sub"}, "_expected_cells": {"strip"}, "_expected_split_cells": {"strip"}, "_expected_table_lines": {"lstrip"}, "_h2_section_lines": {"strip"}, "_so_table": {"split"}, "_ledger_lines": {"split"},      # 從計劃讀到格子:切行、找節、拆格、去頭尾空白、拿掉條款句的標記
          "_row_marks": {"normalize", "split", "lower"}, "_strip_spans_ws": {"strip", "lstrip", "rstrip"}}
    reads = {"_es_table", "_so_table", "_expected_table_lines", "_h2_section_lines", "_expected_cells", "_expected_split_cells", "_note_lines", "_ledger_lines", "_plan_sources_uncomment", "_clause_body_of", "_scope_marks_strip", "_strip_spans_ws", "_row_marks"}
    bad, seen = {"removeprefix", "removesuffix", "expandtabs", "strip", "split", "lstrip", "rstrip", "translate", "normalize", "casefold", "lower", "upper", "sub", "replace", "nfc", "_so_flat", "_strip_zero_width", "_sd_line", "_kill_esc"}, set()
    for path, want in ((Path(GRAPHCTL), lambda n: n.startswith("_ud_") or n in ("_es_view", "_sa_now_refuse", *reads)), (Path(GRAPHCTL).with_name("undecided.py"), lambda _n: True)):
        for f in (n for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef) and want(n.name)):
            seen.add(f.name)
            used = {c.func.attr if isinstance(c.func, ast.Attribute) else getattr(c.func, "id", "") for c in ast.walk(f) if isinstance(c, ast.Call)} & bad
            check(f"S3 {path.name} 的 {f.name} 沒有自己另外整理字", used <= ok.get(f.name, set()), str(sorted(used - ok.get(f.name, set()))))
    check("S3 前提:真的掃到那幾支,讀表那一段也在", {"_es_view", "_ud_view", "_sa_now_refuse", "fingerprint", "confirmed", *reads} <= seen, str(len(seen)))


def t_row_unseen_list():
    """[固定編號 S3] 看不見而可以不管的字是一張寫死的清單,不在上面的一律算內容;表格工具重排欄寬只動頭尾空白,不會因此重問。
    翻紅釘:清單多一個或少一個 → 紅;頭尾空白算內容 → 對齊那條紅。"""
    m = _load_lumos_inproc()
    check("S3 清單就是這五個", sorted(m._UD_UNSEEN) == ["\u00ad", "\u200b", "\u200c", "\u2060", "\ufeff"], ascii(m._UD_UNSEEN))
    for c in "\u00ad\u200b\u200c\u2060\ufeff":
        check(f"S3 U+{ord(c):04X} 夾在中間、放在頭尾:不算內容", m._ud_content(f"折{c} 30 元") == m._ud_content(f" {c}折 30 元{c} ") == "折 30 元")
    for c in "\u200d\u200e\u200f\u202e\u2066\ufe0f\u180e\u0301\u2800\u3164\u00a0\u3000\t\x07\ue000":
        check(f"S3 U+{ord(c):04X} 不在清單上:算內容", m._ud_content(f"折{c}30") != m._ud_content("折30"))
    with _rn_two() as x:
        x.yes("S2")
        tid, fp = x.tid("S2"), x.view().rows[1]["fp"]
        rows = [ln for ln in x.text().splitlines() if ln.startswith("|")]
        for how, wide in (("補寬", lambda c: f" {c.strip():<60} "), ("靠右", lambda c: f" {c.strip():>60} "), ("貼緊", str.strip), ("補全形空白", lambda c: f"\u3000{c.strip()}\u3000"), ("補跳格", lambda c: f"\t{c.strip()}\t")):
            was = x.text()
            for ln in rows:
                if "---" not in ln:
                    x.edit(ln, "|" + "|".join(wide(c) for c in ln.strip().strip("|").split("|")) + "|")
            v = x.view()
            check(f"S3 表格工具重排欄寬({how}):題號、指紋不變,還是主人確認過、簽得過", (v.rows[1]["id"], v.rows[1]["fp"], v.clause("S2")) == (tid, fp, "owner") and x.passes()[0], x.text())
            x.plan.write_text(was, encoding="utf-8")
        sent = _ud_cl("S2").rstrip("\n")
        x.edit(sent, sent + " [test:t_a]")
        check("S3 條款行尾補上綁的測試:還是主人確認過", x.view().clause("S2") == "owner", x.text())


def t_row_fix_hints_work():
    """[固定編號 S2 S8] 編號有問題時,照畫面上寫的做要走得通,而且主人說過的不要照樣攔得住,或列在要再給主人看的清單裡。
    翻紅釘:換新號時把舊編號的否決丟掉 → 改一個字那條紅;抄來的拿掉編號還是當抄的 → 抄來的那條紅。"""
    def mark(x, n=0):
        return _RN_MARK_RE.search(x.line("S2", n))[0]

    def wrong(x):
        n = x.num("S2")
        x.edit(x.line("S2"), x.line("S2").replace(n, n[:-1] + ("0" if n[-1] != "0" else "1")))
        return lambda: x.number()

    def odd(x):
        good = mark(x)
        x.edit(good, good.replace("row=", "row=x"))
        return lambda: x.edit(good.replace("row=", "row=x"), good)

    def odd_lost(x):
        bad = mark(x).replace("row=", "row=x")
        x.edit(mark(x), bad)
        return lambda: (x.edit(bad, ""), x.number())

    def twice(x):
        x.after("S2", x.line("S2").replace("部分退貨", "整筆退貨"))
        return lambda: (x.retype("S2", 1), x.number())

    def same(x):
        x.after("S2", x.line("S2").replace(x.num("S2"), x.num("S1")))
        return lambda: x.drop("S2", 1)

    def swap(x):
        def flip():
            (a, one), (b, two) = ((x.num(c), x.line(c)) for c in ("S1", "S2"))
            x.edit(one, one.replace(a, b))
            x.edit(two, two.replace(b, a))
        flip()
        return flip
    for name, hurt, word, kept in (("改一個字", wrong, "查不到是工具蓋的", False), ("寫法不對、照原樣貼回", odd, "位置或寫法不對", True), ("寫法不對、找不回來", odd_lost, "位置或寫法不對", False),
                                   ("兩列同一個編號", twice, "是同一個編號", True), ("同一列兩行編號不同", same, "只留一行", True), ("兩列貼反", swap, "貼反了", True)):
        with _rn_two() as x:
            x.no("S2")
            x.row("S2", body="折 30 元" if hurt is swap else "折 20 元", source=_UD_AI)      # 貼反要兩列都還是蓋號時的內容才認得出
            x.number()
            fix = hurt(x)
            r = x.sign(rc=2)
            check(f"S2 {name}:現場成立(擋在這一種)", word in r.stderr, r.stderr)
            fix()
            if kept:
                check(f"S2 {name}:照做之後編號沒問題了,否決照樣攔得住", not x.view().problems and x.stops(_RN_NO)[0], str(x.view().problems))
            else:
                ok, out = x.passes()
                check(f"S8 {name}:照做之後簽得過,主人說過的不要列在清單裡", ok and "不要折 30 元" in out and x.signed()[-1].get("gone_n") == 1, out)
    with _rn_two() as x:
        x.no("S2")
        x.row("S2", body="折 20 元", source=_UD_AI)
        x.plan2("乙", x.text())
        x.at("乙")
        check("S2 抄來的:現場成立", "在別份計劃也有" in x.sign(rc=2).stderr)
        for cid in ("S1", "S2"):
            x.retype(cid)
        x.number()
        ok, out = x.passes()
        check("S2 抄來的:照做之後簽得過,〈需求原話〉抄過來的那筆不要列在清單裡", ok and "不要折 30 元" in out, out)


def t_row_copied_is_nobodys():
    """[固定編號 S2 S4] 整份計劃抄成新的一份:抄來的編號在那一份不算主人確認過,也登記不進去;原本那一份不受影響。
    翻紅釘:抄來的不放進分不清的那一堆 → 三條都紅。"""
    with _rn_two() as x:
        x.yes("S2")
        x.plan2("乙", x.text())
        check("S4 抄的那一份:S2 不說主人確認過", x.at("乙").view().clause("S2") == "ai", x.view().clause("S2"))
        check("S12 給別的工具讀的也一樣", [r["state"] for r in x.und()["rows"] if r["clause"] == "S2"] == ["ai"])
        keep = x.text()
        r = x.no("S2", rc=2)
        check("S2 抄的那一份登記不進去,講哪一份也有、怎麼改", x.text() == keep and "P_計劃" in r.stderr and "--number" in r.stderr, r.stderr)
        check("S2 原本那一份還是主人確認過、簽得過", x.at("P").view().clause("S2") == "owner" and x.passes()[0])
        x.at("乙").retype("S1")
        x.retype("S2")
        x.number()
        x.no("S2")
        check("S2 照講的拿掉編號再蓋:登記得進去,原本那一份不受影響", x.view().clause("S2") == "undecided" and x.at("P").view().clause("S2") == "owner", x.text())


def t_row_mark_any_space():
    """[固定編號 S1] 條款編號後面是跳格或全形空白,也蓋得了號。翻紅釘:只認半形空格 → 紅。"""
    for name, gap in (("跳格", "\t"), ("全形空白", "\u3000"), ("沒有空白", "")):
        with _rn_two() as x:
            x.edit("| S2 |", f"| S2{gap}|")
            x.yes("S2")
            ln = next(ln for ln in x.text().splitlines() if ln.startswith("| S2"))
            check(f"S1 {name}:蓋得了、算主人確認過,後面三格一字不動", _RN_MARK_RE.search(ln) and x.view().clause("S2") == "owner" and ln.endswith(f"{gap}| 部分退貨 | 折 30 元 | {_UD_AI} |"), ln)
    for name, more in (("有收尾的註解", " <!-- 晚點補 -->"), ("行內程式碼裡的註解開頭", " `<!--` 照印")):
        with _rn_two(_UD_AI + more) as x:
            x.number()
            check(f"S1 ★不能漏蓋★ 格子裡有{name}:照蓋", bool(x.num("S2")) and x.line("S2").endswith(f"{more} |"), x.line("S2"))


def t_row_book_line_size():
    """[固定編號 S14] 蓋號的帳分筆:每一行含換行不超過 4096 位元組,也不會早早就切;一筆都不丟。翻紅釘:量法少算一點 → 剛好裝滿那幾種長度紅。"""
    import json as _j
    m, lines = _load_lumos_inproc(), []

    def keep(rr, gate, kind, note, nodes=None, extra=None):
        lines.append((_j.dumps(m._gate_event_build(rr, gate, kind, note, head_sha="0" * 40, nodes=nodes, extra=extra), ensure_ascii=False) + "\n", extra["rows"]))
        return True
    real, m._gate_event = m._gate_event, keep
    try:
        with _rn_two() as x:
            most = 0
            for n in range(1500, 1950):
                lines.clear()
                rows = [{"n": str(i), "body": "a" * n} for i in range(4)]
                lost = m._ud_book_rows(x.d, "Projects/P_計劃.md", "row-numbered", "蓋了 4 個編號", "rows", rows)
                sizes = [len(ln.encode("utf-8")) for ln, _r in lines]
                most = max(most, *sizes)
                if lost or max(sizes) > 4096 or [r for _ln, part in lines for r in part] != rows:
                    check("S14 分筆:不超過、不丟、順序不變", False, f"一格 {n} 字:{sizes}")
                    break
            check("S14 分筆:剛好裝滿的長度有試到", 4090 <= most <= 4096, str(most))
    finally:
        m._gate_event = real


def t_row_stats_many_plans():
    """[固定編號 S8] 統計的列數:各計劃分開算再加;一筆的編號記不滿時照那一筆的件數;拿掉與改過的各算各的。
    翻紅釘:不分計劃、只數編號、只看件數 → 各自紅;帳欄型別沒登記 → 最後一條紅。"""
    m = _load_lumos_inproc()

    def ev(plan, n, ids, word="gone"):
        return {"gate": "signoff", "kind": "expected-signed", "plan": plan, f"{word}_n": n, f"{word}_rows": ids}

    def says(*evs):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m._render_gov_undecided(list(evs))
        got = re.search(r"拿掉 (\d+) 列、改過還沒再確認 (\d+) 列", buf.getvalue())
        return got and (int(got[1]), int(got[2]))
    full = [f"n-{i:08x}" for i in range(60)]
    check("S8 兩份計劃各拿掉 70 列、編號只記得下 60 個:140 列", says(ev("甲", 70, full), ev("乙", 70, full[::-1])) == (140, 0), str(says(ev("甲", 70, full), ev("乙", 70, full[::-1]))))
    check("S8 同一份先拿掉一列、再拿掉另一列:兩列", says(ev("甲", 1, full[:1]), ev("甲", 1, full[1:2])) == (2, 0))
    check("S8 先記 70 列、後來那一筆只剩 1 列:照最多的那一次", says(ev("甲", 70, full), ev("甲", 1, full[:1])) == (70, 0) == says(ev("甲", 1, full[:1]), ev("甲", 70, full)))
    check("S8 只有改過的:不算成拿掉", says(ev("甲", 1, full[:1], "changed")) == (0, 1))
    for k in ("rows", "gone_rows", "changed_rows"):
        check(f"S14 帳上 {k} 寫成字串:那一筆跳過,寫成清單的照收", not m._gov_event_types_ok({k: "n-00000001"}) and m._gov_event_types_ok({k: full[:1]}))


def t_row_gone_counted_once():
    """[固定編號 S8] 統計拿掉幾列時,同一列簽幾次都算一列;只有簽核、沒人回答過也印。翻紅釘:照簽核次數加 → 紅;沒有回答就不印 → 第一條紅。"""
    with _rn_two() as x:
        x.number()
        x.drop("S2")
        x.edit(_ud_cl("S2"), "")
        for _i in range(3):
            check("S8 前提:簽得過", x.passes()[0])
        out = run_inproc("gov", "--stats", vault=x.v).stdout
        check("S8 沒人回答過、簽三次:拿掉 1 列", "簽核時要再給主人看的:拿掉 1 列、改過還沒再確認 0 列" in out, out)
    with _rn([("S1", "300 點", "折 30 元", "主人在會議上說的")], new=False) as x:
        x.number()
        x.retype("S1")
        x.row("S1", body="折 50 元")
        check("S12 舊計劃蓋過號的列全拿掉:給別的工具讀的也看得到", [g["body"] for g in (x.und() or {}).get("gone", ())] == ["折 30 元"], str(x.und()))


def t_row_copied_old_item():
    """[固定編號 S2] 整份抄成新的一份之後,那一列改過或拿掉,再用舊題號登記:不收,原本那一份的答案不變;原本那份不在了(搬走)才收。
    翻紅釘:題號不在表上那一支不看編號是誰的 → 前三條紅;他說的不要寫到別份去 → 「原本那一份還是主人確認過」紅;一律不收 → 最後一條紅。"""
    def renumber(x):
        for c in ("S1", "S2"):
            x.retype(c)
        x.number()
        x.row("S2", body="折 50 元")
    for name, hurt in (("換號之後改預期", renumber), ("直接改預期", lambda x: x.row("S2", body="折 50 元")), ("整列拿掉", lambda x: (x.drop("S2"), x.edit(_ud_cl("S2"), ""))), ("只改條款句子", lambda x: x.edit(_ud_cl("S2"), _ud_cl("S2").replace("應", "不應", 1)))):
        with _rn_two() as x:
            x.yes("S2")
            old = x.tid("S2")
            x.plan2("乙", x.text())
            hurt(x.at("乙"))
            was = x.line("S2") if name != "整列拿掉" else ""
            r = x.no(old, rc=2)
            check(f"S2 抄來的那一份{name}:舊題號不收、講在哪一份(換過號的已經是自己的,不用講)", ("Projects/P_計劃" in r.stderr or name == "換號之後改預期") and len(x.gov("spec-gate", "answer-recorded")) == 1, r.stderr)
            check(f"S2 抄來的那一份{name}:講連條款的句子一起改回", "與那一條條款的句子改回" in r.stderr, r.stderr)
            if name == "只改條款句子":
                x.edit(_ud_cl("S2").replace("應", "不應", 1), _ud_cl("S2"))
                x.edit(x.line("S2"), was)
                check("S2 照講的改回來:擋在抄來的編號,講拿掉再蓋", "--number" in x.no(old, rc=2).stderr)
                x.retype("S1")
                x.retype("S2")
                x.number()
                x.no(old)
                check("S2 照講的拿掉再蓋:登記得進去", x.view().clause("S2") == "undecided", x.text())
            if name != "只改條款句子":
                check(f"S2 抄來的那一份{name}:他說的不要記在登記的這一份,整張表簽不了", *x.halted())
            check(f"S2 抄來的那一份{name}:原本那一份還是主人確認過", x.at("P").view().clause("S2") == "owner")
    with _rn_two() as x:
        x.yes("S2")
        old = x.tid("S2")
        x.plan2("乙", x.text())
        x.plan.unlink()
        x.at("乙").row("S2", source="AI 定:沒選「別種」,換個理由")
        x.no(old)
        check("S2 ★不能誤擋★ 整份搬過去、只動過來源的:舊題號照收", len(x.gov("spec-gate", "answer-recorded")) == 2)
        x.row("S2", body="折 50 元")
        err = x.no(old, rc=2).stderr
        check("S2 整份搬過去、內容改過的:跟自己的一樣,講內容改過,不說是抄來的", "內容改過" in err and "抄過來" not in err, err)


def t_row_reject_only_in_ledger():
    """[固定編號 S6] 這一份登記過的否決,連原話一起從計劃刪掉、重打一列:帳上還有,照樣不簽。翻紅釘:帳上自己那幾筆當成別份的 → 紅。"""
    with _rn_two() as x:
        x.no("S2")
        said = x.text().split("- [Q2]")[1].split("\n\n")[0]
        x.edit("- [Q2]" + said, "")
        x.row("S2", source=_UD_AI)
        x.retype("S2")
        x.number()
        check("S6 前提:計劃裡已經沒有那一筆", "[Q2]" not in x.text() and "不要折 30 元" not in x.text(), x.text())
        ok, err = x.stops(_RN_OLD)
        check("S6 原話刪掉、重打一列:不簽,講是他否決過的;是這一份登記的,不講別份", ok and "登記的" not in err, err)


def t_row_reject_asks_again():
    """[固定編號 S6] 主人回不要這樣,就要再問到他對那一題另有回答為止。
    翻紅釘:只看編號 → 拿掉編號那幾條紅;引到同意就解開 → 引別題那條紅;只讀這一份的回答 → 搬走那條紅。"""
    src = "Q2「不要折 30 元」"
    with _rn_two() as x:
        x.no("S2")
        check("S6 待問還沒改掉:不簽,講有人回了", x.stops("有人回了(Q2)")[0])
        x.row("S2", body="折 20 元", source=src)
        check("S6 改好內容、引那句話:不簽,講要再問", x.stops(_RN_NO)[0], x.stops(_RN_NO)[1])
        x.row("S2", source=_UD_AI)
        check("S6 來源改寫成 AI 定:照樣", x.stops(_RN_NO)[0])
        kept = x.text()
        x.edit("| S2 ", "| S5 ")
        x.edit("- [S2]", "- [S5]")
        check("S6 換條款編號:照樣", x.stops(_RN_NO, "S5")[0])
        x.plan.write_text(kept, encoding="utf-8")
        x.edit("## 驗收條款", f"備註:{x.num('S2')} 那一題等主人\n\n## 驗收條款")
        no = x.text().splitlines().index(f"備註:{x.num('S2')} 那一題等主人") + 1
        check("S6 手寫一行備註提到這個編號:照樣不簽,講第幾行", x.stops(_RN_NO)[0] and f"第 {no} 行" in x.origin().stdout + x.sign(rc=2).stderr, x.origin().stdout)
        x.plan.write_text(kept, encoding="utf-8")
        x.yes("S2", "20 元可以")
        check("S6 再問、他回照這樣:簽得過、算主人確認過", x.passes()[0] and x.view().clause("S2") == "owner")
        x.retype("S2")
        x.number()
        check("S6 他改口之後拿掉編號重打一模一樣的:簽得過、不算確認過", x.passes()[0] and x.view().clause("S2") == "ai")
    for name, change, word in (("拿掉編號、內容不變", lambda x: x.row("S2", source=_UD_AI), _RN_OLD), ("拿掉編號、內容也改、來源仍引那句話", lambda x: x.row("S2", body="折 20 元", source=src), _RN_NO),
                               ("拿掉編號、內容不變、條款句子改一個字", lambda x: (x.row("S2", source=_UD_AI), x.edit("第 2 種情形時", "第 2 種狀況時")), _RN_OLD)):
        with _rn_two() as x:
            x.no("S2")
            x.retype("S2")
            change(x)
            x.number()
            ok, err = x.stops(word)
            check(f"S6 {name}、蓋新編號:不簽", ok, err)
    with _rn([_UD_OK, ("S2", "部分退貨", "折 30 元", _UD_AI), ("S3", "整筆退貨", "折 20 元", _UD_AI)]) as x:
        x.other("S2")
        x.row("S2", body="折 20 元", source="Q2「改成 20 元」")
        x.row("S3", source="Q2「改成 20 元」")
        x.no("S2", "算了都不要")
        x.drop("S2")
        x.edit(_ud_cl("S2"), "")
        ok, out = x.passes()
        check("S6 別條借主人對這一題的話當來源,之後這一題又被回不要這樣:別條照舊簽得過", ok, out)
    with _rn([("S1", "300 點", "折 30 元", _UD_AI), ("S2", "部分退貨", "折 30 元", _UD_AI)]) as x:
        x.no("S2")
        x.yes("S1", "這樣很好")
        x.row("S2", body="折 20 元", source="Q3「這樣很好」")
        check("S6 不要這樣的列改引別題的一句照這樣:照樣不簽", x.stops(_RN_NO)[0], x.stops(_RN_NO)[1])
    with _rn_two() as x:
        x.no("S2")
        row = x.line("S2")
        x.plan2("乙", x.text().replace(_RN_MARK_RE.search(x.line("S1"))[0], ""))
        x.drop("S2")
        x.edit(_ud_cl("S2"), "")
        x.at("乙")
        for ln in [ln for ln in x.text().splitlines() if ln.startswith(("- [Q2]", "  > 不要折 30 元", "  (問的是:", "  (這一筆是:"))]:
            x.edit(ln + "\n", "")
        x.edit(x.line("S2"), row.rsplit(" | ", 2)[0] + f" | 折 20 元 | {_UD_AI} |")
        check("S6 前提:乙計劃自己沒有那一筆回答", "不要折 30 元" not in x.text(), x.text())
        ok, err = x.stops(_RN_NO)
        check("S6 整列連編號搬到另一份再改內容:照樣要再問,講是在哪一份登記的", ok and "P_計劃" in err, err)
        x.row("S2", source=_UD_AI)
        check("S6 別份登記的、AI 代記的,清單照樣寫 AI 代記,不寫成本人打的", "AI 代記" in _ex_part(x.origin().stdout, "要再給主人看的"), x.origin().stdout)
    with _rn_two() as x:
        x.no("S2")
        x.drop("S2")
        x.edit(_ud_cl("S2"), "")
        ok, out = x.passes()
        check("S6 整列拿掉:簽得過,列在拿掉的那幾件", ok and "拿掉" in _ex_part(out, "要再給主人看的 1 件"), out)


def t_row_no_false_block():
    """[固定編號 S7] ★不能誤擋★ 第五輪代碼審點名的正當改法都簽得過。翻紅釘:比內容像不像、預期一定要改、每一列都要改、看到待問就擋 → 各自那條紅。"""
    for name, other in (("別條同一個數字", ("S1", "滿千", "折 30 元", _UD_AI)), ("別條同樣的輸入", ("S1", "部分退貨", "寄通知信", _UD_AI)), ("別條輸入與預期都一樣", ("S1", "部分退貨", "折 30 元", _UD_AI))):
        with _rn([other, ("S2", "部分退貨", "折 30 元", _UD_AI)]) as x:
            x.no("S2")
            x.drop("S2")
            x.edit(_ud_cl("S2"), "")
            check(f"S7 主人說不要的列拿掉,{name}:簽得過", x.passes()[0])
    with _rn_two() as x:
        x.other("S2", "只有全新品才這樣")
        ln = x.line("S2")
        x.edit(ln, ln.replace("部分退貨", "全新品部分退貨").rsplit(" | ", 1)[0] + " | Q2「只有全新品才這樣」 |")
        check("S7 改成別的、只改輸入:簽得過", x.passes()[0])
    with _rn_two() as x:
        x.other("S2", "拆封過的改成 20 元")
        ln = x.line("S2")
        x.edit(ln, ln.replace("部分退貨", "沒拆封的部分退貨").rsplit(" | ", 1)[0] + f" | {_UD_AI} |")
        x.after("S2", "| S2 | 拆封過的部分退貨 | 折 20 元 | Q2「拆封過的改成 20 元」 |")
        check("S7 改成別的、拆成兩列:簽得過", x.passes()[0])
    with _rn_two("已回答,不再待問", new=False) as x:
        check("S7 舊計劃的來源寫「已回答,不再待問」:簽得過", x.passes()[0])


def t_row_gone_listed():
    """[固定編號 S8] 拿掉的、改過還沒再確認的,印在同一張清單,簽核事件記件數與編號。
    翻紅釘:只列有回答的 → 沒人回答過那條紅;只看現在的檔名 → 改檔名那條紅;另開一段 → 順序那條紅。"""
    with _rn_two() as x:
        x.no("S2")
        n = x.num("S2")
        x.drop("S2")
        x.after("S1", f"| S2 | 部分退貨時 | 扣 30 元 | {_UD_AI} |")
        ok, out = x.passes()
        e, part = x.signed()[-1], _ex_part(out, "要再給主人看的 1 件")
        check("S8 刪掉重打成換說法的一列:簽得過,事件記拿掉 1 與那個編號", ok and (e["gone_n"], e["gone_rows"], e["changed_n"], e["changed_rows"]) == (1, [n], 0, []), str(e))
        check("S8 畫面印主人原話、當時的內容、那一條現在的列", all(w in part for w in ("不要折 30 元", "「折 30 元」", "扣 30 元")), part)
        rep = x.origin().stdout
        check("S8 出處報告:拿掉的排在 AI 先定的前面", 0 < rep.find("要再給主人看的 1 件") < rep.find("AI 先定的 1 件") and "已經改掉或拿掉" not in rep, rep)
        was = x.text()
        tid = next(a["item"] for a in x.view().answers)
        r = x.yes(tid, "拿掉沒關係", rc=2)
        check("S8 對拿掉的那一題回照這樣:不登記、照舊列著", x.text() == was and "不在這張表上" in r.stderr and len(x.view().gone) == 1, r.stderr)
    with _rn_two() as x:
        x.number()
        n = x.num("S2")
        x.plan = x.plan.rename(x.plan.with_name("換名_計劃.md"))
        x.drop("S2")
        x.edit(_ud_cl("S2"), "")
        x.passes()
        check("S8 計劃改檔名之後,拿掉一列沒人回答過的:一樣列出來、記進去", x.signed()[-1]["gone_rows"] == [n], str(x.signed()))
    with _rn_two() as x:
        x.number()
        x.plan2("乙", x.text())
        x.drop("S1")
        x.edit(_ud_cl("S1"), "")
        x.at("乙").drop("S2")
        x.edit(_ud_cl("S2"), "")
        check("S8 一列搬到別份、原本那一份還在:搬到的那一份不把原本那份的其他列當成拿掉", not x.view().gone and [g["clause"] for g in x.at("P").view().gone] == ["S1"], str(x.view().gone))
    with _rn_two() as x:
        x.yes("S2")
        x.row("S2", body="折 50 元")
        ok, out = x.passes()
        e, part = x.signed()[-1], _ex_part(out, "要再給主人看的 1 件")
        check("S8 確認過之後又改:列進清單、事件記 1 件", ok and (e["changed_n"], e["changed_rows"]) == (1, [x.num("S2")]) and "折 30 元" in part and "折 50 元" in part, out)
        x.retype("S2")
        x.row("S2", body="折 30 元")
        x.number()
        check("S8 ★不能多列★ 只是換了編號、內容一樣的:不算拿掉", not x.view().gone, str(x.view().gone))
    with _rn_two() as x:
        x.no("S2")
        x.row("S2", body="折 20 元", source=_UD_AI)
        x.sign(rc=2)
        e = x.gov("signoff", "expected-undecided")[-1]["undecided_rows"]
        check("S8 擋下的那一筆:要再問 1、內容否決過 0、編號有問題 0", (e["again"], e["rejected"], e["numbers"]) == (1, 0, 0), str(e))
        out = run_inproc("gov", "--stats", vault=x.v).stdout
        check("S8 gov --stats 看得到為什麼擋、拿掉與改過的各幾列", "擋下的原因:要再問 1、內容是否決過的 0、編號有問題 0" in out and "要再給主人看的" not in out, out)
        x.row("S1", body="折 99 元")
        x.drop("S1")
        x.edit(_ud_cl("S1"), "")
        x.sign(rc=2)
        e, out = x.gov("signoff", "expected-undecided")[-1], run_inproc("gov", "--stats", vault=x.v).stdout
        check("S8 擋下的那一筆也記拿掉幾列,統計印得出來", (e["gone_n"], e["changed_n"], len(e["gone_rows"])) == (1, 0, 1) and "簽核時要再給主人看的:拿掉 1 列、改過還沒再確認 0 列" in out, out)
    with _rn([("S1", "300 點", "折 30 元", "主人在會議上說的"), ("S2", "部分退貨", "照比例退", "主人在會議上說的")], new=False) as x:
        x.number()
        x.drop("S2")
        x.edit(_ud_cl("S2"), "")
        check("S8 舊計劃沒有 AI 先定的那一段:單獨印", "要再給主人看的 1 件" in x.origin().stdout)


def t_section_every_line():
    """[固定編號 S9] 新計劃那一節每一行要嘛是一列,要嘛是列明的例外;不看那一行用了什麼字。
    翻紅釘:只認有直線的 → 沒聽過的分隔字與沒寫說明兩條紅;說明後面不看直線 → 藏一列那條紅。"""
    cells = ("S2", "整筆退貨", "全退", _UD_ASK)
    for name, bad in (("用沒聽過的分隔字寫的一列", " \u2e3d ".join(cells)), ("用斜線", " / ".join(cells)), ("用頓號", "、".join(cells)), ("沒寫說明的一句話", "金額都是新台幣"), ("小標題", "### 退貨"), ("一條橫線", "---"), ("HTML 註解", "<!-- 等主人回 -->"),
                      ("說明後面接一整列表格", "說明:| " + " | ".join(cells) + " |"), ("說明後面接全形直線的一列", "說明:" + _rn_bar(" | ".join(cells))), ("說明裡只有一條直線", "說明:整筆退貨 | 全退"), ("行首多一個空白的說明", " 說明:金額都是新台幣"), ("說明兩個字前面有字", "補充說明:金額都是新台幣")):
        with _rn_two() as x:
            x.after("S2", "\n" + bad)
            ls = x.text().splitlines()
            no = len(ls) - ls[::-1].index(bad)      # 「---」檔頭也有,要最後那一個
            r = x.sign(rc=2)
            check(f"S9 新計劃,{name}:不簽、講第幾行", f"第 {no} 行" in r.stderr and not x.signed(), r.stderr)
    for name, line in (("半形冒號", "說明:金額都是新台幣"), ("全形冒號", "說明\uff1a金額都是新台幣")):
        with _rn_two() as x:
            x.edit("| 條款 | 輸入 | 預期 | 來源 |", line + "\n\n| 條款 | 輸入 | 預期 | 來源 |")
            check(f"S9 新計劃,「說明」接{name}:簽得過", x.passes()[0], x.text())
    with _rn_two() as x:
        x.after("S2", "\n金額都是新台幣")
        check("S9 訊息講怎麼改", "說明:" in x.sign(rc=2).stderr)
    _d, kg = _mk_spec_gate_repo(mkvault().parent.parent / "rn1")
    run_inproc("new", "project", "骨架_計劃", vault=kg, expect_rc=0)
    m = _load_lumos_inproc()
    v = m._ud_view("Projects/骨架_計劃.md", read(kg / "Projects" / "骨架_計劃.md"), True)
    check("S9 剛開的新計劃骨架:提示句用說明開頭,不算沒讀進去", not v.unread, str(v.unread))


def t_section_old_plan():
    """[固定編號 S10] 舊計劃:有直線而沒讀進去的不簽;沒有直線的只講第幾行。翻紅釘:照舊只講 → 第一條紅;跟新計劃一樣擋 → 第二條紅。"""
    old = "主人在會議上說的"
    with _rn([("S1", "300 點", "折 30 元", old), ("S2", "部分退貨", "折 30 元", old)], new=False) as x:
        no = x.after("S2", "| S2 | 整筆退貨 | 全退 |")
        r = x.run("signoff", "P_計劃", "--expected", "--note", "對過需求了", rc=2)
        check("S10 表尾多一行少一格:不簽、講第幾行", f"第 {no} 行" in r.stderr and not x.signed(), r.stderr)
    with _rn([("S1", "300 點", "折 30 元", old), ("S2", "部分退貨", "折 30 元", old)], new=False) as x:
        x.after("S2", "\n金額都是新台幣")
        no = x.text().splitlines().index("金額都是新台幣") + 1
        ok, out = x.passes()
        check("S10 表後一行說明文字:簽得過,講第幾行沒讀", ok and f"第 {no} 行" in out, out)


def t_tool_lines_not_answers():
    """[固定編號 S11] 工具自己寫的紀錄行提到別題,不影響別題;人手寫的照舊講第幾行。
    翻紅釘:工具寫的行也算 → 第一條紅;緊接在後面就放過 → 第二條紅。"""
    with _rn_two() as x:
        t = x.tid("S1")
        x.row("S2", source=f"AI 定:沒選「別種」,跟 {t} 同一個理由")
        x.yes("S1")
        x.yes("S2")
        check("S11 第二題的來源提到第一題的題號,兩題都回照這樣:都算主人確認過", (x.view().clause("S1"), x.view().clause("S2")) == ("owner", "owner"), x.text())
        tail = next(ln for ln in x.text().splitlines() if x.num("S1") in ln and "記的人" in ln)
        x.edit(tail, tail + f"\n  後來他說 {t} 先不要")
        no = x.text().splitlines().index(f"  後來他說 {t} 先不要") + 1
        out = x.sign().stdout
        cut = x.text()
        x.edit(f"\n  後來他說 {t} 先不要", "")
        x.edit(next(ln for ln in x.text().splitlines() if x.num("S2") in ln and "記的人" in ln) + "\n", "")
        check("S11 登記的紀錄少了最後那一行:不當成工具寫的,裡面提到的第一題不算確認過", x.view().clause("S1") == "said", x.text())
        x.plan.write_text(cut, encoding="utf-8")
        check("S11 人在下面手寫一行提到第一題:講第幾行、第一題不算確認過", f"第 {no} 行" in out and (x.view().clause("S1"), x.view().clause("S2")) == ("said", "owner"), out)
    import json as _j
    with _rn_two() as x:
        t, q = x.tid("S1"), x.d / "q.json"
        x.yes("S1")
        q.write_text(_j.dumps([{"id": x.tid("S2"), "question": f"要不要跟 {t} 一樣", "options": {"A": "折 30 元", "B": f"照 {t} 那樣"}, "now": "A"}], ensure_ascii=False), encoding="utf-8")
        x.origin("--asked", str(q), "--quote=A")
        check("S11 題目與選項提到別題:兩題都還是主人確認過", (x.view().clause("S1"), x.view().clause("S2")) == ("owner", "owner"), x.text())


def t_row_no_json():
    """[固定編號 S12] 給別的工具用的 JSON:欄位照計劃寫定,問過沒、確認過沒跟簽核同一個答案。
    翻紅釘:拿掉的不回 → gone 那條紅;只降條款 → 沒讀進去那條紅;重複不講 → problems 那條紅。"""
    with _rn([_UD_OK, ("S2", "部分退貨", "照比例退", _UD_AI), ("S3", "過期", "不能用", _UD_AI)]) as x:
        x.yes("S2")
        x.no("S3", "過期也要能用")
        n3, t3 = x.num("S3"), x.view().rows[2]["id"]
        x.drop("S3")
        x.edit(_ud_cl("S3"), "")
        u = x.und()
        check("S12 每一列的欄位照寫定的", all(list(r) == ["row", "id", "clause", "input", "body", "source", "state", "fp", "answer"] for r in u["rows"] + u["gone"]), str(u))
        check("S12 列過沒回的 answer 是 null;回過的是那一筆", u["rows"][0]["answer"] is None and [u["rows"][1][k] for k in ("row", "clause", "state")] == [x.num("S2"), "S2", "owner"]
              and u["rows"][1]["answer"] | {"day": ""} == {"plan": None, "q": "Q2", "means": "照這樣", "who": "使用者", "day": "", "by": "AI 代記", "unchanged": True}, str(u["rows"]))
        g = u["gone"][0]
        check("S12 拿掉的在 gone,帶當時的內容與那一筆回答", len(u["gone"]) == 1 and [g[k] for k in ("row", "clause", "input", "body", "state")] == [n3, "S3", "過期", "不能用", "gone"] and (g["answer"]["q"], g["answer"]["means"], g["answer"]["unchanged"]) == ("Q3", "不要這樣", True) and t3 not in str(u["rows"]), str(g))
        check("S12 沒有問題時 problems 是空的", u["problems"] == [])
        x.row("S2", body="折 10 元")
        check("S12 內容動過:unchanged 是 false", x.und()["rows"][1]["answer"]["unchanged"] is False)
        x.after("S2", x.line("S2").replace("折 10 元", "折 50 元"))
        check("S12 編號重複:problems 有一句", len(x.und()["problems"]) == 1, str(x.und()["problems"]))
    with _rn_two() as x:
        check("S12 沒蓋過號的列 row 是 null", [r["row"] for r in x.und()["rows"]] == [None, None])
        x.yes("S2")
        x.after("S2", f"\n| S2 | 整筆退貨 | 全退 | {_UD_AI} |")
        check("S12 有行沒讀進去:那一列的 state 不是 owner", [r["state"] for r in x.und()["rows"]] == ["said", "ai"], str(x.und()))
    with _rn_two() as x:
        x.no("S2")
        n = x.num("S2")
        x.retype("S2")
        x.row("S2", source=_UD_AI)
        x.number()
        r = x.und()["rows"][1]
        check("S12 換過編號、內容是他否決過的:answer 是擋下它的那一筆", r["row"] != n and r["state"] == "undecided" and r["answer"]["q"] == "Q2", str(r))
    old = "主人在會議上說的"
    with _rn([("S1", "300 點", "折 30 元", old)], new=False) as x:
        (x.d / "別的改動.txt").write_text("x\n", encoding="utf-8")      # 圖譜外有沒有檔案動過會影響提醒那一句;治理帳也算,所以先放一支
        said = x.origin().stdout, x.gate().stdout
        check("S12 舊計劃沒東西可講:照舊沒有 undecided", x.und() is None)
        x.number()
        check("S12 舊計劃蓋過號就有;其他畫面不因此多印", x.und()["rows"][0]["row"] == x.num("S1") and (x.origin().stdout, x.gate().stdout) == said, "\n".join(set((x.origin().stdout + x.gate().stdout).splitlines()) ^ set("".join(said).splitlines())))


def t_row_same_everywhere():
    """[固定編號 S13] 五站看同一份蓋過號的計劃,逐條同一個狀態;選擇點判某個提交時讀那個提交的帳。
    翻紅釘:選擇點只讀人裁寫回 → 第一條紅;讀現在的帳 → 提交那條紅。"""
    import json as _j
    m = _load_lumos_inproc()
    rows = [("S1", "300 點", "折 30 元", _UD_AI), ("S2", "部分退貨", "照比例退", _UD_AI), ("S3", "過期", "不能用", _UD_AI), ("S4", "沒點數", "不折", _UD_AI), ("S5", "換貨", "照舊", _UD_AI)]
    with _rn(rows) as x:
        x.yes("S1")
        x.other("S2", "整筆退")
        x.row("S2", source="Q3「整筆退」")
        x.no("S3", "過期也要能用")
        x.row("S3", body="可以用", source=_UD_AI)
        x.no("S4", "沒點數也要折")
        x.row("S4", body="折 5 元", source=_UD_AI)
        x.yes("S4", "5 元可以")
        x.row("S4", body="不折")
        moved = x.text()
        x.plan2("乙", moved)
        x.plan.unlink()
        x.at("乙").no("S5", "換貨不可以用")
        away = _RN_MARK_RE.search(x.line("S5"))[0]
        x.plan.unlink()
        x.at("P").plan.write_text(moved, encoding="utf-8")
        check("S13 前提:第 5 條的回答只在治理帳(別份計劃登記的)", "換貨不可以用" not in x.text() and away in x.text())
        x.row("S5", body="照新的")
        five = _ud_five(x, ["S1", "S2", "S3", "S4", "S5"])
        want = {"S1": "主人確認過", **dict.fromkeys(("S2", "S3", "S4", "S5"), "還沒決定")}
        five[3] = {c: s or want[c] if c == "S1" else s for c, s in five[3].items()}      # 簽不了時簽核只列擋下的那幾條
        check("S13 五站逐條相同", all(g == want for g in five), "\n".join(map(str, five)))
    with _rn([_UD_OK, ("S2", "部分退貨", "照比例退", _UD_AI)]) as x:
        x.number()
        _so_git(x.d, "add", "-A")
        _so_git(x.d, "commit", "-qm", "蓋號", "--no-verify")
        one = _lens_sha(x.d, "HEAD")
        x.yes("S2")
        _so_git(x.d, "add", "-A")
        _so_git(x.d, "commit", "-qm", "回答", "--no-verify")
        two, rel = _lens_sha(x.d, "HEAD"), x.plan.relative_to(x.d).as_posix()

        class ctx:
            at = one

            @classmethod
            def text_of(cls, _p):
                import subprocess as _sp
                return _sp.run(["git", "-C", str(x.d), "show", f"{cls.at}:{rel}"], capture_output=True, text=True, check=True).stdout
        got = []
        for ctx.at in (one, two):
            okc = m._choice_clause_ok_at(x.d, ctx.at, ctx, "push")
            got.append((okc.ok("Projects/P_計劃.md", "S2"), okc.view("Projects/P_計劃.md").problems))
        check("S13 選擇點判某個提交:讀那個提交的帳,蓋號認得、之後的回答不算進去", got == [(False, []), (True, [])], _j.dumps(got, ensure_ascii=False))


def t_row_choice_copied():
    """[固定編號 S13] 抄來的編號:簽核不說主人確認過,選擇點看工作目錄、推送前看提交也一樣;換成自己的編號、重問過,三站都說。
    翻紅釘:選擇點不查別份計劃 → 「抄來的」紅;git 查不出來當成沒有 → 「查不出來」紅;判提交時看工作目錄、連不是筆記的檔也算 → 「只在工作目錄拿掉」紅。"""
    m, plan = _load_lumos_inproc(), "Projects/乙_計劃.md"
    with _rn_two() as x:
        x.yes("S2")
        x.plan2("乙", x.text())
        check("S13 現場成立:原本那一份三站都說主人確認過", (x.view().clause("S2"), x.stations()) == ("owner", (["S2"], ["S2"])), str(x.stations()))
        x.at("乙")
        check("S13 抄來的:三站都不說主人確認過", (x.view().clause("S2"), x.stations()) == ("ai", ([], [])), str(x.stations()))
        text, sha = x.text(), _lens_sha(x.d, "HEAD")

        class ctx:
            @staticmethod
            def text_of(_p):
                return text
        home = x.plan.parent / "P_計劃.md"
        keep = home.read_text(encoding="utf-8")
        for bad, fake in (("_nodehome_cat_blobs_capped", lambda _r, specs, *_a, **_k: [None] * len(specs)), ("_retro_read_bytes", lambda *_a: (None, "讀不到"))):
            was = getattr(m, bad)
            setattr(m, bad, fake)
            try:
                okc = m._choice_clause_ok_at(x.d, sha, ctx, "push") if "blobs" in bad else m._choice_clause_ok_here(x.d, ctx)
                check(f"S13 別份計劃讀不出來({bad}):講判不出,不說主人確認過", okc.ok(plan, "S2") is False and "別份計劃讀不出來" in okc.say(plan, "S2"), okc.say(plan, "S2"))
            finally:
                setattr(m, bad, was)
        home.unlink()
        (x.plan.parent / "新的_計劃.md").write_text(keep, encoding="utf-8")
        check("S13 別份還沒加進 git:工作目錄照樣查得到", m._choice_clause_ok_here(x.d, ctx).ok(plan, "S2") is False)
        (x.plan.parent / "新的_計劃.md").rename(x.plan.parent / "新的_計劃.txt")
        here, push = m._choice_clause_ok_here(x.d, ctx), m._choice_clause_ok_at(x.d, sha, ctx, "push")
        check("S13 原本那一份只在工作目錄拿掉:工作目錄算搬過來的,那個提交還是抄的", (here.ok(plan, "S2"), push.ok(plan, "S2")) == (True, False), str((here.say(plan, "S2"), push.say(plan, "S2"))))
        was, m._lens_git_dl = m._lens_git_dl, lambda *_a, **_k: None
        try:
            for name, okc in (("工作目錄", m._choice_clause_ok_here(x.d, ctx)), ("提交", m._choice_clause_ok_at(x.d, sha, ctx, "push"))):
                check(f"S13 git 查不出來({name}):講判不出,不說主人確認過", okc.ok(plan, "S2") is False and "查不出別份計劃" in okc.say(plan, "S2") and "lumos update" not in okc.say(plan, "S2"), okc.say(plan, "S2"))
        finally:
            m._lens_git_dl = was
        x.retype("S1")
        x.retype("S2")
        x.number()
        x.yes("S2")
        check("S13 ★不能誤擋★ 換成自己的編號、重問過:三站都說", (x.view().clause("S2"), x.stations()) == ("owner", (["S2"], ["S2"])), str(x.stations()))


def t_row_choice_layout():
    """[固定編號 S13] 圖譜在倉庫最上層、在子資料夾、git 設成連子模組一起查、別份被 git 忽略:抄來的編號照樣查得到,跟簽核同一個答案。
    翻紅釘:圖譜在最上層時路徑多一個「./」→ 最上層那格紅;不擋掉子模組設定 → 那格「自己的」紅;不查被忽略的檔 → 那格紅。"""
    import shutil as _sh
    with tempfile.TemporaryDirectory() as d:
        check("S13 倉庫裡沒有圖譜:路徑前綴是空的", _load_lumos_inproc()._choice_vault_pre(d) == "")
    for name in ("子資料夾", "最上層", "連子模組一起查", "別份被 git 忽略"):
        with _rn_two() as x:
            x.yes("S2")
            if name == "最上層":
                for p in list(x.v.iterdir()):
                    _sh.move(str(p), str(x.d / p.name))
                _sh.rmtree(x.d / "docs")
                for k in ("MOC", "Systems"):
                    (x.d / k).mkdir(exist_ok=True)
                x.plan, x.v = x.d / x.plan.relative_to(x.v), x.d
            if name == "連子模組一起查":
                _so_git(x.d, "config", "submodule.recurse", "true")
            check(f"S13 圖譜{name},自己的:三站都說主人確認過", (x.view().clause("S2"), x.stations()) == ("owner", (["S2"], ["S2"])), str(x.stations()))
            x.plan2("乙", x.text())
            if name == "別份被 git 忽略":
                _so_git(x.d, "rm", "-q", "--cached", str(x.plan))
                (x.d / ".gitignore").write_text("P_*.md\n", encoding="utf-8")
            x.at("乙")
            here, push = x.stations()
            check(f"S13 圖譜{name},抄來的:簽核與看工作目錄都不說主人確認過", (x.view().clause("S2"), here) == ("ai", []), str(here))
            if name != "別份被 git 忽略":      # 被忽略的不在提交裡:判提交時看不到它
                check(f"S13 圖譜{name},抄來的:推送前看提交也不說", push == [], str(push))
            (x.plan.parent / "P_計劃.md").unlink()
            check(f"S13 ★不能誤擋★ 圖譜{name},計劃改檔名:三站都說", (x.view().clause("S2"), x.stations()) == ("owner", (["S2"], ["S2"])), str(x.stations()))


def t_row_choice_hidden():
    """[固定編號 S13] 圖譜裡有 git 查不進去、簽核卻讀得到的地方(子模組、直接放進去的倉庫、捷徑檔),抄來的編號藏在裡面:簽核說抄來的,選擇點兩站就不說主人確認過,講判不出、點名是哪裡、怎麼處理。
    沒有要判抄來的、或那些地方不在圖譜裡:跟以前一樣。
    翻紅釘:不走工作目錄 → 直接放進去的與捷徑檔紅;不看提交裡登記的 → 只登記、沒抓下來的紅;不分在不在圖譜裡 → 圖譜外那條紅;不點名 → 講哪裡那條紅。"""
    import shutil as _sh
    import time
    m = _load_lumos_inproc()

    def words(x, sha=None):
        try:
            m._choice_marked(x.d, sha)
        except ValueError as e:
            return str(e)
        return ""

    def inner(x, where):
        where.mkdir(parents=True)
        _so_git(where, "init", "-q")
        (where / "別的.md").write_text("別的\n", encoding="utf-8")
        return where

    def save(where):
        _so_git(where, "add", "-A")
        _so_git(where, "commit", "-qm", "裡面", "--no-verify")
    for name in ("子模組", "連子模組一起查", "直接放進去", "捷徑檔"):
        with _rn_two() as x:
            x.yes("S2")
            x.plan2("乙", x.text())
            if name == "捷徑檔":
                x.plan.rename(x.d / "外面.md")
                x.plan.symlink_to(x.d / "外面.md")
                spot = "Projects/P_計劃.md"
            else:
                sub = inner(x, x.v / "Projects" / "子")
                x.plan.rename(sub / "P_計劃.md")
                spot = "Projects/子"
                if name == "直接放進去":
                    (x.d / ".gitignore").write_text("子/\n", encoding="utf-8")
                save(sub)
            if name == "連子模組一起查":
                _so_git(x.d, "config", "submodule.recurse", "true")
            x.at("乙")
            got = (x.view().clause("S2"), x.stations())
            check(f"S13 {name}裡有同一個編號:簽核說抄來的,兩站都不說主人確認過", got == ("ai", ([], [])) and any("在別份計劃也有" in w for w in x.view().problems), str(got))
            for sha in (None, _lens_sha(x.d, "HEAD")):
                w = words(x, sha)
                check(f"S13 {name},{'看提交' if sha else '看工作目錄'}:講是哪裡、怎麼處理", spot in w and "搬出圖譜" in w and "--number" in w, w)
    with _rn_two() as x:
        x.yes("S2")
        x.plan2("乙", x.text())
        x.plan.unlink()
        x.at("乙")
        sub = inner(x, x.v / "Projects" / "子")
        save(sub)
        x.stations()
        _sh.rmtree(sub)
        sub.mkdir()
        check("S13 子模組只登記、沒抓下來:兩站都不說主人確認過", x.stations() == ([], []), str(x.stations()))
        check("S13 子模組只登記、沒抓下來:點名", all("Projects/子" in words(x, s) for s in (None, _lens_sha(x.d, "HEAD"))))
    with _rn_two() as x:
        sub = inner(x, x.v / "Projects" / "子")
        save(sub)
        link = x.v / "Projects" / "捷徑.md"
        link.symlink_to(x.d / "README.md")
        was = _lens_sha(x.d, "HEAD")
        _so_git(x.d, "add", "-A")
        _sh.rmtree(sub)
        link.unlink()
        both = lambda sha=None: [p.rsplit("/", 1)[1] for p in m._choice_hidden(x.d, sha, time.monotonic() + 20)]
        check("S13 只加進 git、還沒提交也不在工作目錄:看工作目錄那一站認得,看舊提交的不算", (both(), both(was)) == (["子", "捷徑.md"], []), str((both(), both(was))))
        check("S13 列子模組的那一支,沒另外要求時只給子模組", m._tree_gitlinks(x.d, None, 20)[0] == [f"{x.v.relative_to(x.d).as_posix()}/Projects/子"])
        _so_git(x.d, "commit", "-qm", "存一版", "--no-verify")
        sha = _lens_sha(x.d, "HEAD")
        sub.mkdir()
        _so_git(x.d, "rm", "-rq", "--cached", str(x.v / "Projects"))
        check("S13 提交裡有、現在已經拿掉:看那個提交的認得,看工作目錄的不算", (both(), both(sha)) == ([], ["子", "捷徑.md"]), str((both(), both(sha))))
        (x.d / ".gitignore").write_text("*\n", encoding="utf-8")
        link.symlink_to(x.d / "README.md")
        (sub / ".git").write_text("gitdir: /nowhere\n", encoding="utf-8")
        check("S13 沒加進 git 的捷徑檔、.git 是一支檔的倉庫:看工作目錄認得", both() == ["子", "捷徑.md"], str(both()))
    with tempfile.TemporaryDirectory() as d:
        check("S13 倉庫裡沒有圖譜:沒有看不進去的地方", m._choice_hidden(d, None, time.monotonic() + 20) == [])
    with _rn_two() as x:
        for p in list(x.v.iterdir()):
            _sh.move(str(p), str(x.d / p.name))
        _sh.rmtree(x.d / "docs")
        for k in ("MOC", "Systems"):
            (x.d / k).mkdir(exist_ok=True)
        (x.d / ".git" / "勾.md").symlink_to(x.d / "README.md")
        check("S13 ★不能誤擋★ 圖譜就是倉庫最上層:自己的 .git 不算,裡面也不看", m._choice_hidden(x.d, None, time.monotonic() + 20) == [], str(m._choice_hidden(x.d, None, time.monotonic() + 20)))
    with _rn_two() as x:
        x.yes("S2")
        save(inner(x, x.v / "Projects" / "子"))
        check("S13 ★不能誤擋★ 圖譜裡有別的倉庫,但編號是這一份自己蓋的:兩站照說", x.stations() == (["S2"], ["S2"]), str(x.stations()))
    with _rn_two() as x:
        x.yes("S2")
        x.plan2("乙", x.text())
        x.plan.unlink()
        x.at("乙")
        save(inner(x, x.d / "外面的"))
        (x.d / "外面.md").symlink_to(x.d / "README.md")
        (x.v / "Projects" / "圖.png").symlink_to(x.d / "README.md")
        check("S13 ★不能誤擋★ 別的倉庫與捷徑檔不在圖譜裡、捷徑不是筆記,計劃改檔名:兩站照說", x.stations() == (["S2"], ["S2"]), str(x.stations()) + words(x))
        was = m._tree_gitlinks
        m._tree_gitlinks = lambda *_a, **_k: (None, True)
        try:
            check("S13 列不出有沒有子模組:不當成沒有", "列不出" in words(x))
        finally:
            m._tree_gitlinks = was


def t_row_choice_ledger():
    """[固定編號 S13] 選擇點拿得到主人說過的話:推送判某個提交、與直接看工作目錄都一樣;帳讀不到就講,不說主人確認過。
    翻紅釘:只讀蓋號不讀回答 → 第一條紅;只讀人裁寫回 → 第二條紅;讀不到當沒事 → 第三條紅。"""
    m = _load_lumos_inproc()
    with _rn([_UD_OK, ("S2", "部分退貨", "照比例退", _UD_AI)]) as x:
        x.yes("S2")
        kept = x.text()

        class ctx:
            @staticmethod
            def text_of(_p):
                return kept
        plan = "Projects/P_計劃.md"
        here = m._choice_clause_ok_here(x.d, ctx)
        check("S13 看工作目錄:主人確認過的算數", (here.ok(plan, "S2"), here.view(plan).problems) == (True, []), str(here.view(plan).problems))
        x.plan2("乙", kept)
        x.plan.unlink()      # 整份搬過去;原本那份還在就是抄的,登記不進去
        x.at("乙").no("S2", "照比例不行")
        x.plan.unlink()
        x.at("P")
        _so_git(x.d, "add", "-A")
        _so_git(x.d, "commit", "-qm", "別份計劃登記的", "--no-verify")
        sha = _lens_sha(x.d, "HEAD")
        okc = m._choice_clause_ok_at(x.d, sha, ctx, "push")
        check("S13 推送判某個提交:別份計劃登記的不要這樣也算", okc.ok(plan, "S2") is False and "照比例不行" in okc.view(plan).said_rows[-1]["text"], str(okc.view(plan).rows[1]["state"]))
        was, m._gov_rows_at = m._gov_rows_at, lambda *_a, **_k: ("git-failed", [])
        try:
            okc = m._choice_clause_ok_at(x.d, sha, ctx, "push")
            check("S13 那個版本的帳讀不出來:講出來,不說主人確認過", okc.ok(plan, "S2") is False and any("治理帳讀不到" in w for w in okc.view(plan).problems), str(okc.view(plan).problems))
        finally:
            m._gov_rows_at = was


def t_row_no_failures():
    """[固定編號 S14] 帳寫不進去、讀不到、途中被別人改過:講出來,不當成蓋好了。
    翻紅釘:不看寫帳的結果 → 第一條紅;補記失敗講成要換新的 → 「照舊能用」紅;帳讀不到當沒問題 → 第二組紅;照行號硬寫 → 最後一條紅。"""
    m = _load_lumos_inproc()
    with _rn_two() as x:
        was, m._gate_event = m._gate_event, lambda *_a, **_k: False
        try:
            r = x.number(rc=2)
        finally:
            m._gate_event = was
        check("S14 帳寫不進去:回傳 2、講帳沒記到、再跑一次會換新的", "帳" in r.stderr and "--number" in r.stderr and len(x.nums()) == 2, r.stderr)
        n = x.nums()
        x.sign(rc=2)
        x.number()
        check("S14 再跑一次:換成記得到的編號,簽得過", not set(n) & set(x.nums()) and x.passes()[0], x.text())
    with _rn_two() as x:
        x.number()      # 先蓋好,這樣只有回答那一筆寫不進去
        was, m._gate_event = m._gate_event, lambda *_a, **_k: False
        try:
            r = x.yes("S2", rc=2)
        finally:
            m._gate_event = was
        check("S14 登記回答時帳寫不進去:話留著、回傳 2、講會被當成 AI 代記、重新登記", "  > 對的\n" in x.text() and "當成 AI 代記" in r.stderr and "重新登記" in r.stderr, r.stderr)
    with _rn_two() as x:
        x.number()
        n = x.nums()
        x.row("S2", body="折 20 元")
        was, m._gate_event = m._gate_event, lambda *_a, **_k: False
        try:
            r = x.number(rc=2)
        finally:
            m._gate_event = was
        check("S14 編號早就有、只有補記寫不進去:講編號照舊能用、之後講不出改了哪裡,不印成功", "照舊能用" in r.stderr and "講不出" in r.stderr and "換新的" not in r.stderr and "✓" not in r.stdout, r.stdout + r.stderr)
        x.number()
        check("S14 帳寫得進去之後再跑:編號不換、補記得到", x.nums() == n and len([g for e in x.gov("spec-gate", "row-numbered") for g in e["rows"] if g.get("again")]) == 1)
    with _rn_two() as x:
        x.yes("S2")
        was, m._retro_gov_path_err = m._retro_gov_path_err, lambda _r: "治理帳讀不到"
        try:
            r = x.sign(rc=2)
            check("S14 帳讀不到而計劃有編號:不簽,講編號對不了", "編號" in r.stderr and "對不了" in r.stderr, r.stderr)
            _rn_five("S14 帳讀不到:五站都不說主人確認過", x, "S2", "AI 定")
            keep = x.text()
            x.number(rc=2)
            check("S14 帳讀不到:蓋號不動計劃", x.text() == keep)
        finally:
            m._retro_gov_path_err = was
        check("S14 帳讀得到就照舊", x.view().clause("S2") == "owner")
    with _rn_two() as x:
        was = m._vault_write_lock

        def slow(vault):
            x.row("S2", body="別人剛改的")
            return was(vault)
        m._vault_write_lock = slow
        try:
            r = x.number(rc=2)
        finally:
            m._vault_write_lock = was
        check("S14 讀完之後有人改了表:整件不寫、叫人重跑", not x.nums() and "重跑" in r.stderr and "別人剛改的" in x.text() and not x.stamped(), r.stderr)


def t_row_write_places():
    """[固定編號 S1 S14] 寫進計劃的位置與蓋號時留的內容。翻紅釘:照讀表那時的行號改 → 第一條紅;改完不核對 → 第二條紅;不截斷 → 第三條紅。"""
    m = _load_lumos_inproc()
    with _rn_two() as x:
        was = m._vault_write_lock

        def slow(vault):
            x.edit("## 需求原話", "另一個人剛加的一段。\n\n## 需求原話")      # 表沒動,但每一列都往下移兩行
            return was(vault)
        m._vault_write_lock = slow
        try:
            x.no("S2")
        finally:
            m._vault_write_lock = was
        check("S14 登記途中表的上面多了幾行:改到的還是那一列", x.source("S2").startswith("待問:主人另有說法(見 Q2)") and "待問" not in x.source("S1"), x.text())
        row = x.view().rows[1]
        no = x.text().splitlines().index("## 預期值表") + 2
        got = m._ud_edit("\n".join([*["字"] * no, "不是表的 | 一行"]), [{"as_is": False, "row": {**row, "source": "AI 定", "kind": "ai", "lines": [no + 1]}}], 5)
        check("S14 改完讀不出待問:整件不寫,講第幾行", got[0] is None and f"第 {no + 1} 行" in got[1], str(got))
    with _rn_two() as x:
        keep, was = x.text(), m._ud_line_mark
        m._ud_line_mark = lambda ln, num: was(ln, num).replace("折 30 元", "折 3 元")
        try:
            r = x.number(rc=2)
        finally:
            m._ud_line_mark = was
        check("S1 蓋號會讓表讀起來不一樣:整件不寫", x.text() == keep and not x.stamped() and "讀起來不一樣" in r.stderr, r.stderr)
        tid = x.tid("S2")
        x.edit("## 驗收條款", f"- [Q2] 主人 2026-12-22 答 {tid} 另有說法\n  > 我不要這個\n  (這一筆是:不要這樣;記的人:AI 代記)\n\n## 驗收條款")
        x.row("S2", body="折 20 元")
        r = x.other(tid, rc=2)
        check("S1 舊登記沒有編號、那一列也改掉了:對不到是哪一列,不登記,整張表簽不了", not x.gov("spec-gate", "answer-recorded") and "記成 Q3(沒有編號),整張表簽不了" in r.stderr and not x.passes()[0], r.stderr)
    good = {"n": _RN_A, "fp": "1-" + "a" * 16 + "-" + "b" * 16}
    bad = [{**good, "fp": "1-a-b"}, {**good, "fp": None}, {"fp": good["fp"]}, "字"]
    book = m._ud_book("Projects/P_計劃.md", [{"kind": "row-numbered", "plan": "Projects/P_計劃.md", "rows": [*bad, good]}, {"kind": "row-numbered", "plan": None, "rows": [good]}, {"kind": "row-numbered", "plan": "Projects/P_計劃.md", "rows": "字"}])
    check("S14 帳上寫壞的那幾格跳過,好的照收", [(x["n"], x["fp"]) for x in book.stamps] == [(good["n"], good["fp"])], str(book.stamps))
    with _rn([_UD_OK, ("S2", "很長" * 100, "照比例退", _UD_AI)]) as x:
        x.number()
        check("S1 蓋號時留的內容每格最多 150 字、截斷的講明", x.stamped()[1]["input"] == ("很長" * 100)[:144] + "…(截斷)", str(x.stamped()))


def t_row_verdict_exhaustive():
    """[固定編號 S4 S5 S6] 兩題、最多兩筆回答全列、三筆的抽樣,每一種現在的樣子:六條寫死的性質都要成立。性質照計劃那兩個問題寫,不重寫判法。
    翻紅釘:_refused 的五道判斷、confirmed 的兩個指紋,任一道拿掉 → 至少一條紅(設計審的窮舉腳本同一套,卷證 r2-窮舉.txt)。"""
    import itertools
    import random
    m = _load_lumos_inproc()
    u = m._ud_module()
    ok, change, hand, no = "照這樣", "改成別的", "你先弄", "不要這樣"
    tools = u.Tools(m._ud_asked, m._UD_ASKED_MAX)
    home, nums = {"A": ("S1", "p"), "K": ("S9", "q")}, {"A": "n-0000000a", "B": "n-0000000b", "K": "n-0000000c"}
    fp = lambda line, c: f"1-{line.ljust(16, '0')}-{c.ljust(16, '0')}"
    spots = [(n, cid, line, c) for n in "ABK" for cid, line in (("S1", "p"), ("S1", "p2"), ("S2", "p"), ("S2", "p2"), ("S9", "q")) for c in "XYZ"]
    combos = [a for k in (1, 2) for a in itertools.product(itertools.product((ok, change, hand, no), "XY", "AK"), repeat=k)]
    rnd = random.Random(20270101)
    combos += rnd.sample(list(itertools.product(itertools.product((ok, change, hand, no), "XY", "AK"), repeat=3)), 500)
    bad, count = {}, 0
    for ans in combos:
        said = [{"q": f"Q{i}", "item": "t-0000000" + n.lower(), "line": 100 + i, "as_is": k == ok, "means": None if k == ok else k, "undo": None, "own": False, "asked": f"{home[n][0]}:「甲」→「{c}」;", "text": "好", "who": "主人", "day": "2026-12-22", "by": None,
                 "n": nums[n], "fp": fp(home[n][1], c), "plan": None, "at": ""} for i, (k, c, n) in enumerate(ans, 1)]
        rows = [{"id": "t-00000000", "lines": [i], "clause": cid, "input": "甲", "body": c, "source": "AI 定", "kind": "ai", "bad": [], "qids": [f"Q{q}"] if q else [], "nums": [nums[n]], "fp": fp(line, c)}
                for i, ((n, cid, line, c), q) in enumerate(itertools.product(spots, range(len(ans) + 1)), 1)]
        v = u.View(rows, said, tools)
        for r, ((n, cid, line, c), q) in zip(v.rows, itertools.product(spots, range(len(ans) + 1))):
            count += 1
            blocked, owner = r["state"] == u.UNDECIDED, r["state"] == u.OWNER
            own = [a for a in ans if a[2] == n]
            stance = lambda xs, c=c: [a for a in xs if a[1] == c and a[0] != hand]
            kin = stance(a for a in ans if home[a[2]][0] == cid or home[a[2]][1] == line)
            case = (ans, n, cid, line, c, q, r["state"])

            def need(name, good, case=case):
                if not good:
                    bad.setdefault(name, case)
            if own and own[-1][0] == no:
                need("不要之後沒再問就過", blocked)
            if kin and kin[-1][0] != ok and not [a for a in stance(own) if a not in kin]:
                need("否決過的內容簽得過", blocked)
            if q and ans[q - 1][0] == no and not own and all(a[0] == no for a in ans[q - 1:] if a[2] == ans[q - 1][2]):
                need("引著不要那句就過", blocked)
            need("亂說主人確認過", not owner or (own and own[-1][0] == ok and own[-1][1] == c and home[n][1] == line))
            if own and ans[-1][2] == n and own[-1][0] == ok and own[-1][1] == c:
                need("他改口了還擋", not blocked)
            cited = ans[q - 1][2] if q else None
            about = [a for a in ans if a[2] in (n, cited) or home[a[2]][0] == cid or home[a[2]][1] == line]
            if not any(a[1] == c and a[0] in (no, change) for a in about) and not (own and own[-1][0] == no) and not (q and ans[q - 1][0] == no):
                need("沒有人否決卻擋", not blocked)
    check("S4 前提:真的判了夠多種", count > 50000, str(count))
    check("S4 S5 S6 六條性質全部成立", not bad, "\n".join(f"{k}:{w}" for k, w in bad.items()))


def _rn_mod_row(no, n, fp, cid="S1", body="乙", source="AI 定:沒選「丙」,理由", kind="ai", **kw):
    """直接餵判斷模組的一列;n 可以給一串,一行一個。"""
    ns = n if isinstance(n, list) else [n]
    return {"id": f"t-{no:08d}", "lines": [no + i for i in range(len(ns))], "clause": cid, "input": "甲", "body": body, "source": source, "kind": kind, "bad": [], "qids": [], "nums": ns, "fp": fp, **kw}


def _rn_mod_say(q, n, fp, means="照這樣", plan=None, at="", **kw):
    return {"q": q, "item": "t-0000000a", "line": 50, "as_is": means == "照這樣", "means": means, "undo": None, "own": False, "asked": "S1:「甲」→「乙」;AI 定", "text": "好", "who": "主人", "day": "2027-01-04", "by": None, "n": n, "fp": fp, "plan": plan, "at": at, "sha": q, **kw}


def _rn_mod_stamp(n, fp, plan="P", at="1", cid="S1", body="乙"):
    return {"n": n, "fp": fp, "plan": plan, "at": at, "item": "t-0000000a", "clause": cid, "input": "甲", "body": body, "source": "AI 定"}


_RN_A, _RN_B, _RN_C = "n-0000000a", "n-0000000b", "n-0000000c"


def _rn_mod_view(rows, answers=(), stamps=(), booked=(), error=None, holders=None, alive=None, book=True, **kw):
    m = _load_lumos_inproc()
    u = m._ud_module()
    return u.View(rows, list(answers), u.Tools(m._ud_asked, m._UD_ASKED_MAX), book=u.Book("P", list(stamps), list(booked), error, holders, alive) if book else None, **kw)


def t_undecided_module_fingerprint():
    """[固定編號 S3] 指紋的算法寫死:進了主線之後換算法,一定要換開頭的版本號,不然登記過的回答全部對不上。相同與不同的各列幾組。
    翻紅釘:_ud_content、fingerprint 任一步改掉 → 寫死的那條紅。"""
    import hashlib
    import json as _j
    m = _load_lumos_inproc()
    u = m._ud_module()
    fp = lambda *a: u.fingerprint(*map(m._ud_content, a))
    half = lambda *p: hashlib.sha256(_j.dumps(p).encode()).hexdigest()[:16]
    check("S3 算法寫死:條款句、內容各一半,整理後的字照順序各自成格", fp("系統 應\u200b照 表", " 300  點 x\u3000y", "折 30 元 ") == f"1-{half('系統 應照 表')}-{half('300  點 x\u3000y', '折 30 元')}", fp("系統 應\u200b照 表", " 300  點 x\u3000y", "折 30 元 "))
    one = fp("句", "甲", "30 元 a b")
    for name, other, same in (("頭尾的空白", fp(" 句", " 甲", "30 元 a b\u3000"), True), ("中文旁的空白", fp("句", "甲", "30元 a b"), False), ("空白改兩個", fp("句", "甲", "30 元 a  b"), False), ("全形空白", fp("句", "甲", "30\u3000元 a b"), False), ("英數字之間的空白不見", fp("句", "甲", "30 元 ab"), False), ("換一個字", fp("句", "甲", "31 元 a b"), False),
                              ("字挪到另一格", fp("句", "甲30", "元 a b"), False), ("全形數字之間", fp("句", "甲", "\uff11 \uff12") == fp("句", "甲", "\uff11\uff12"), False)):
        check(f"S3 {name}:{'一樣' if same else '不一樣'}", (other == one if isinstance(other, str) else other) is same, str(other))
    a, b = fp("句", "甲", "乙").split("-"), fp("句二", "甲", "乙").split("-")
    check("S3 只改條款句:前半不同、後半相同", a[1] != b[1] and a[2] == b[2])


def t_undecided_module_halted():
    """[固定編號 S13] 有一筆沒有編號的否決:人裁寫回的條款也不說主人確認過,沒有列的講還沒決定;沒有編號的照這樣、你先弄不停。
    翻紅釘:clause 不看 halted → 前兩條紅;不分種類都停 → 後兩條紅。"""
    for means in ("不要這樣", "改成別的", None, "照這樣", "你先弄"):
        said = {"q": "Q2", "item": "t-0000000b", "line": 9, "as_is": means == "照這樣", "means": means, "undo": "設定值", "own": False, "asked": "", "text": "他說的話", "who": "主人", "day": "2026-12-22", "by": None, "n": None, "fp": None, "plan": None, "at": ""}
        row = {"id": "t-0000000a", "lines": [10], "clause": "S1", "input": "甲", "body": "乙", "source": "AI 定", "kind": "ai", "bad": [], "qids": [], "nums": [None], "fp": "1-a-b"}
        v = _rn_mod_view([row], [said], ruled=("S1", "S9"))
        stop = means not in ("照這樣", "你先弄")
        want = ("ai", "undecided") if stop else ("owner", "owner")
        check(f"S13 沒有編號的「{means}」:{'停' if stop else '不停'}整張表", (v.clause("S1"), v.clause("S9")) == want and bool(v.blocked()) is stop, str((v.clause("S1"), v.clause("S9"), v.blocked())))


def t_undecided_module_numbers():
    """[固定編號 S2 S14] 編號的每一種毛病各一份,講哪幾行;正當的各一份,一件都沒有。
    翻紅釘:_check_numbers、_copied、_swapped 任一個條件拿掉一半 → 對應那條紅。"""
    row, stamp, say = _rn_mod_row, _rn_mod_stamp, _rn_mod_say
    x, y, z = "1-s-x", "1-s-y", "1-s-z"
    both = [stamp(_RN_A, x), stamp(_RN_B, y)]
    held = lambda _ns: {_RN_A: ["乙", "丙", "丁", "戊"]}
    for name, view, want in (
            ("都對", _rn_mod_view([row(10, _RN_A, x), row(11, _RN_B, y)], stamps=both), []),
            ("沒蓋過號", _rn_mod_view([row(10, None, x)]), []),
            ("沒給帳就不驗", _rn_mod_view([row(10, _RN_A, x)], book=False), []),
            ("兩列同一個", _rn_mod_view([row(10, _RN_A, x), row(12, _RN_A, y)], stamps=both), ["第 10 行、第 12 行 是同一個編號 n-0000000a → 留原本那一列"]),
            ("同一列兩行、編號字都一樣", _rn_mod_view([row(10, [_RN_A, _RN_A], x)], stamps=both), []),
            ("同一列兩行、一行還沒蓋", _rn_mod_view([row(10, [_RN_A, None], x)], stamps=both), []),
            ("同一列兩行、編號不同", _rn_mod_view([row(10, [_RN_A, _RN_B], x)], stamps=both), ["第 10、11 行 內容一樣、編號卻不同 → 只留一行"]),
            ("查不到", _rn_mod_view([row(10, _RN_C, x)], stamps=both), ["第 10 行 的編號 n-0000000c 查不到是工具蓋的 → 再跑 --number"]),
            ("蓋號的帳沒了、回答裡還有", _rn_mod_view([row(10, _RN_A, x)], [say("Q2", _RN_A, x)]), []),
            ("位置不對", _rn_mod_view([row(10, None, x)], odd=[14]), ["第 14 行有編號的註解,但位置或寫法不對"]),
            ("帳讀不到、有編號", _rn_mod_view([row(10, _RN_A, x)], error="壞了"), ["這份計劃有編號,可是治理帳讀不到,編號對不了(壞了)"]),
            ("帳讀不到、沒編號", _rn_mod_view([row(10, None, x)], error="壞了"), []),
            ("帳讀不到、只有回答帶編號", _rn_mod_view([row(10, None, x)], [say("Q2", _RN_A, x)], error="壞了"), ["這份計劃有編號,可是治理帳讀不到"]),
            ("貼反", _rn_mod_view([row(10, _RN_A, y), row(11, _RN_B, x)], stamps=both), ["第 10 行 與 第 11 行 的編號貼反了(n-0000000a、n-0000000b)→ 換回來"]),
            ("只有一邊像對方", _rn_mod_view([row(10, _RN_A, z), row(11, _RN_B, x)], stamps=both), []),
            ("只有另一邊像對方", _rn_mod_view([row(10, _RN_A, y), row(11, _RN_B, z)], stamps=both), []),
            ("重複的那一列剛好像另一列:只講重複", _rn_mod_view([row(10, _RN_A, y), row(11, _RN_B, x), row(12, _RN_A, z)], stamps=both), ["第 10 行、第 12 行 是同一個編號"]),
            ("互換過,但各自也有過那個內容", _rn_mod_view([row(10, _RN_A, y), row(11, _RN_B, x)], stamps=[*both, stamp(_RN_A, y)]), []),
            ("不是這一份蓋的、別份也有", _rn_mod_view([row(10, _RN_A, x)], stamps=[stamp(_RN_A, x, plan="乙")], holders=held), ["第 10 行 的編號 n-0000000a 在別份計劃也有(乙、丙、丁)→"]),
            ("這一份蓋的、別份也有", _rn_mod_view([row(10, _RN_A, x)], stamps=[stamp(_RN_A, x)], holders=lambda ns: held(ns) if ns else {}), []),
            ("不是這一份蓋的、別份沒有", _rn_mod_view([row(10, _RN_A, x)], stamps=[stamp(_RN_A, x, plan="乙")], holders=lambda _ns: {}), []),
            ("不是這一份蓋的、沒得查", _rn_mod_view([row(10, _RN_A, x)], stamps=[stamp(_RN_A, x, plan="乙")]), [])):
        got = view.problems
        check(f"S2 {name}:{len(want)} 件", len(got) == len(want) and all(g.startswith(w) for g, w in zip(got, want)), str(got))
    asked = []
    _rn_mod_view([row(10, _RN_A, x), row(11, _RN_C, y)], stamps=[stamp(_RN_A, x, plan="乙")], holders=lambda ns: asked.append(set(ns)) or {})
    _rn_mod_view([row(10, _RN_A, x)], stamps=both, holders=lambda ns: asked.append(set(ns)) or {})
    check("S2 查別份只問真的蓋過、又不是這一份蓋的;沒有要問的就不查", asked == [{_RN_A}], str(asked))
    say_ok = [say("Q2", _RN_A, x)]
    for name, view, want in (("沒毛病", _rn_mod_view([row(10, _RN_A, x)], say_ok, both), "owner"), ("重複", _rn_mod_view([row(10, _RN_A, x), row(12, _RN_A, y)], say_ok, both), "ai"), ("帳讀不到", _rn_mod_view([row(10, _RN_A, x)], say_ok, error="壞了"), "ai"),
                             ("貼反", _rn_mod_view([row(10, _RN_A, y), row(11, _RN_B, x)], [say("Q2", _RN_A, x), say("Q3", _RN_B, y)], both), "ai"), ("同列兩行編號不同", _rn_mod_view([row(10, [_RN_A, _RN_B], x)], say_ok, both), "ai"),
                             ("有行沒讀進去", _rn_mod_view([row(10, _RN_A, x)], say_ok, both, unread=["第 9 行:…"]), "ai")):
        check(f"S14 {name}:那一列的狀態是 {want}", view.rows[0]["state"] == want, view.rows[0]["state"])
    many = _rn_mod_view([row(10, _RN_A, x), row(12, _RN_A, y)], stamps=both, unread=["第 9 行:…"], odd=[14])
    check("S2 每一件都擋,件數分開記", len(many.blocked()) == 3 and {k: many.blocked_counts()[k] for k in ("numbers", "unread", "again", "rejected", "ask", "no_owner")} == {"numbers": 2, "unread": 1, "again": 0, "rejected": 0, "ask": 0, "no_owner": 0}, str(many.blocked()))


def t_undecided_module_gone():
    """[固定編號 S8 S12] 拿掉的列:這一份蓋過或回答裡寫著的編號,現在表上沒有;換了編號、搬走又搬回、改檔名的各一份。
    翻紅釘:_gone、_stamps_here、_asked_cells 任一個條件拿掉一半 → 對應那條紅。"""
    row, stamp, say = _rn_mod_row, _rn_mod_stamp, _rn_mod_say
    x, y = "1-s-x", "1-s-y"
    here = [row(10, _RN_A, x)]
    for name, view, want in (
            ("還在", _rn_mod_view(here, stamps=[stamp(_RN_A, x)]), []), ("這一份蓋過、不見了", _rn_mod_view(here, stamps=[stamp(_RN_A, x), stamp(_RN_B, y)]), [_RN_B]),
            ("別份蓋的不算", _rn_mod_view(here, stamps=[stamp(_RN_A, x), stamp(_RN_B, y, plan="乙")]), []), ("只是換了編號", _rn_mod_view(here, stamps=[stamp(_RN_A, x), stamp(_RN_B, x)]), []),
            ("沒蓋過的帳、回答裡寫著", _rn_mod_view(here, [say("Q2", _RN_B, y)], [stamp(_RN_A, x)]), [_RN_B]), ("別份登記的回答不算", _rn_mod_view(here, (), [stamp(_RN_A, x)], [say("Q2", _RN_B, y, plan="乙", asked="")]), []),
            ("帳讀不到:判不出就不列", _rn_mod_view(here, [say("Q2", _RN_B, y)], error="壞了"), []), ("沒給帳", _rn_mod_view(here, [say("Q2", _RN_B, y)], book=False), []),
            ("別份已經不在了,但那一列不是從那裡來的", _rn_mod_view(here, stamps=[stamp(_RN_B, y, plan="舊", at="1"), stamp(_RN_A, x, at="2")], alive=lambda _p: False), []),
            ("改過檔名", _rn_mod_view(here, stamps=[stamp(_RN_A, x, plan="舊"), stamp(_RN_B, y, plan="舊")], alive=lambda _p: False), [_RN_B]),
            ("舊檔名還在:是搬過來的", _rn_mod_view(here, stamps=[stamp(_RN_A, x, plan="舊"), stamp(_RN_B, y, plan="舊")], alive=lambda _p: True), []),
            ("沒得查舊檔名在不在", _rn_mod_view(here, stamps=[stamp(_RN_A, x, plan="舊"), stamp(_RN_B, y, plan="舊")]), []),
            ("這一份更早就蓋過號:不是改檔名", _rn_mod_view([*here, row(11, _RN_C, "1-s-z")], stamps=[stamp(_RN_C, "1-s-z", at="1"), stamp(_RN_A, x, plan="舊", at="2"), stamp(_RN_B, y, plan="舊", at="2")], alive=lambda _p: False), []),
            ("改過檔名、之後又在這一份蓋號", _rn_mod_view([*here, row(11, _RN_C, "1-s-z")], stamps=[stamp(_RN_A, x, plan="舊", at="1"), stamp(_RN_B, y, plan="舊", at="1"), stamp(_RN_C, "1-s-z", at="2")], alive=lambda _p: False), [_RN_B]),
            ("改過檔名、回答過的那一列拿掉了", _rn_mod_view([row(10, None, "1-s-z")], [say("Q2", _RN_A, x)], [stamp(_RN_A, x, plan="舊"), stamp(_RN_B, y, plan="舊")], alive=lambda _p: False), [_RN_B, _RN_A])):
        got = [g["row"] for g in view.gone]
        check(f"S8 {name}:{len(want)} 列", sorted(got) == sorted(want), str(got))
    long = "很長" * 100
    v = _rn_mod_view(here, [say("Q2", _RN_B, y, "不要這樣", asked=f"S7:「{long}」→「顯示『A』→『B』」;待問:怎麼辦")], [stamp(_RN_A, x), stamp(_RN_B, "1-s-old", body="更早的")])
    g = v.gone[0]
    check("S12 拿掉的列印最後一次問他時的樣子,每格最多 150 字、截斷的講明", (g["clause"], g["input"], g["body"], g["source"], g["fp"], g["state"]) == ("S7", long[:144] + "…(截斷)", "顯示『A』→『B』", "待問:怎麼辦", y, "gone") and g["answer"]["q"] == "Q2", str(g))
    check("S8 沒回答過的拿掉:answer 是空的、內容是蓋號時的", [(g["answer"], g["body"]) for g in _rn_mod_view(here, stamps=[stamp(_RN_A, x), stamp(_RN_B, y)]).gone] == [(None, "乙")])
    g = _rn_mod_view(here, (), [stamp(_RN_A, x), stamp(_RN_B, y)], [say("Q2", _RN_B, y, at="3", asked="")]).gone[0]
    check("S8 回答只剩帳上有:照樣找得到他說過什麼,內容用蓋號時的", (g["answer"] and g["answer"]["q"], g["body"]) == ("Q2", "乙"), str(g))
    check("S12 剛好 150 字不截", _rn_mod_view(here, [say("Q2", _RN_B, y, asked=f"S7:「{'字' * 150}」→「乙」;待問")]).gone[0]["input"] == "字" * 150)


def t_undecided_module_review():
    """[固定編號 S5 S6 S8] 要再給主人看的四種各一列,件數與編號照記;沒有編號的否決整張不簽;別份登記的回答照時間排。
    翻紅釘:review、review_counts、bare、merge_answers 任一個條件拿掉一半 → 對應那條紅。"""
    row, stamp, say = _rn_mod_row, _rn_mod_stamp, _rn_mod_say
    for means, want in (("不要這樣", "Q9"), ("改成別的", "Q9"), ("照這樣", "Q2"), ("你先弄", "Q2")):
        last = _rn_mod_view([row(10, _RN_A, "1-s-x")], [say("Q2", _RN_A, "1-s-x")], [stamp(_RN_A, "1-s-x")], [say("Q9", _RN_A, "1-s-x", means, plan="乙", at="5")]).said_rows[-1]["q"]
        check(f"S6 這一份的照這樣沒有時間、別份有一筆{means}:{want} 算最後", last == want, last)
    x, y, z = "1-s-x", "1-s-y", "1-s-z"
    ids = [f"n-{i:08x}" for i in range(1, 9)]
    no, change, hand = "不要這樣", "改成別的", "你先弄"
    rows = [row(10 + i, n, y, cid=f"S{i + 1}") for i, n in enumerate(ids[:6])]
    for i, r in enumerate(rows):
        r["fp"] = f"1-s{i}-y{i}"
    was = lambda i: f"1-s{i}-x{i}"
    rows[5]["source"], rows[5]["kind"] = "待問:主人另有說法(見 Q7)", "ask"
    said = [say("Q2", ids[0], was(0), no), say("Q3", ids[1], was(1), change), say("Q4", ids[2], was(2)), say("Q5", ids[3], rows[3]["fp"]), say("Q6", ids[4], was(4), hand), say("Q7", ids[5], was(5), no)]
    v = _rn_mod_view(rows, said, [stamp(n, was(i)) for i, n in enumerate(ids[:7])])
    got = [(k, r["row"], a and a["q"]) for k, r, a in v.review()]
    check("S8 清單:否決過的、改成別的、確認過又改的、拿掉的,照這個順序;沒動的、你先弄、還是待問的都不列", got == [("blocked", ids[0], "Q2"), ("changed", ids[1], "Q3"), ("after", ids[2], "Q4"), ("gone", ids[6], None)], str(got))
    check("S8 件數與編號", v.review_counts() == {"gone_n": 1, "gone_rows": [ids[6]], "changed_n": 2, "changed_rows": [ids[1], ids[2]]}, str(v.review_counts()))
    many = [f"n-{i:08x}" for i in range(100, 170)]
    c = _rn_mod_view([row(10, _RN_A, z)], stamps=[stamp(n, f"1-s-{n}") for n in many]).review_counts()
    check("S8 編號最多記 60 個,件數照實", c["gone_n"] == 70 and c["gone_rows"] == many[:60], str(c["gone_n"]))
    check("S8 被擋的種類分開數", {k: v.blocked_counts()[k] for k in ("ask", "again", "rejected", "no_owner")} == {"ask": 1, "again": 1, "rejected": 0, "no_owner": 0}, str(v.blocked_counts()))
    v = _rn_mod_view([row(10, _RN_A, y, source="待問:主人另有說法(見 Q9)", kind="ask")], [say("Q2", _RN_A, x)], [stamp(_RN_A, x)])
    check("S8 確認過之後又改成待問:還沒決定,不另外列", v.review() == [], str(v.review()))
    v = _rn_mod_view([row(10, _RN_A, x)], [say("Q2", _RN_A, x, change)], [stamp(_RN_A, x)])
    check("S5 改成別的、內容沒動:算內容否決過的那一種", v.blocked_counts()["rejected"] == 1 and "主人講了別的答案(Q2),內容還沒改" in v.rows[0]["why"], v.rows[0]["why"])
    v0 = _rn_mod_view([row(10, _RN_A, y)], [say("Q2", _RN_A, x, no)], [stamp(_RN_A, x)]).rows[0]["why"]
    v = _rn_mod_view([row(10, _RN_A, x)], [say("Q2", _RN_A, x, no), say("Q3", _RN_A, y)], [stamp(_RN_A, x)])
    check("S5 否決過、確認了別的、又改回來:講是他否決過的內容", "現在寫的是主人否決過的內容(Q2)" in v.rows[0]["why"], v.rows[0]["why"])
    check("S5 他說不要這樣:講改好也要再問", v0 == "主人說不要這樣(Q2),改好也要再問主人一次,他說好就對這一列登記 --as-is", v0)
    for name, a, want in (("不要這樣", say("Q2", None, None, no), 1), ("改成別的", say("Q2", None, None, change), 1), ("沒寫種類", say("Q2", None, None, None), 1), ("照這樣", say("Q2", None, None), 0), ("你先弄", say("Q2", None, None, hand), 0),
                          ("有編號的", say("Q2", _RN_B, y, no), 0), ("讀不懂的", say("Q2", None, None, no, broken=True), 0)):
        v = _rn_mod_view([row(10, _RN_A, x)], [a], [stamp(_RN_A, x), stamp(_RN_B, y)])
        check(f"S5 沒有編號的回答,{name}:{'整張不簽、講第幾行' if want else '不擋'}", len(v.blocked()) == want == v.blocked_counts()["again"] and all("第 50 行主人的回答沒有編號" in w for w in v.blocked()), str(v.blocked()))
    away = lambda at, means, q="Q9", **kw: say(q, _RN_A, x, means, plan="乙", at=at, **kw)
    mine = lambda at, means, q="Q2": (say(q, _RN_A, x, means), say(q, _RN_A, x, means, at=at))      # 計劃裡的那一筆沒有時間,帳上同一筆有
    for name, near, far, want in (("這份不要、別份之後說好", mine("2", no), [away("3", "照這樣")], "owner"), ("別份不要、這份之後說好", mine("3", "照這樣"), [away("2", no)], "owner"), ("這份說好、別份之後不要", mine("2", "照這樣"), [away("3", no)], "undecided"),
                                  ("這份說好、帳上查不到那一筆的時間,別份不要", (mine("", "照這樣")[0], None), [away("2", no)], "undecided"), ("這份不要、帳上查不到那一筆的時間,別份說好", (mine("", no)[0], None), [away("2", "照這樣")], "undecided"), ("同一個時間:不要排後面", mine("2", "照這樣"), [away("2", no)], "undecided"), ("同一個時間:說好不能蓋掉不要", mine("2", no), [away("2", "照這樣")], "undecided"),
                                  ("別份兩筆照時間", (say("Q2", _RN_B, y), None), [away("5", "照這樣", "Q8"), away("4", no)], "owner"), ("別的編號不收", (say("Q2", _RN_A, x), None), [say("Q9", _RN_C, x, no, plan="乙", at="9")], "owner")):
        v = _rn_mod_view([row(10, _RN_A, x), row(11, _RN_B, y)], [near[0]], [stamp(_RN_A, x), stamp(_RN_B, y)], [*([near[1]] if near[1] else ()), *far])
        check(f"S2 {name}:{want}", v.rows[0]["state"] == want, str([(a["q"], a["at"]) for a in v.said_rows]))
    v = _rn_mod_view([row(10, _RN_A, x)], [mine("5", "照這樣")[0], mine("1", "照這樣", "Q3")[0]], [stamp(_RN_A, x)], [mine("5", "照這樣")[1], mine("1", "照這樣", "Q3")[1], away("3", no)])
    check("S2 計劃裡的先後跟帳上的時間相反:別份的不要排在最後,不會被蓋掉;同一筆不重複算", [a["q"] for a in v.said_rows] == ["Q2", "Q3", "Q9"] and v.rows[0]["state"] == "undecided", str([(a["q"], a["at"]) for a in v.said_rows]))
    v = _rn_mod_view([row(10, _RN_A, x), row(11, _RN_B, y)], [say("Q2", _RN_B, x, no)], [stamp(_RN_A, x), stamp(_RN_B, y)], [say("Q2", _RN_B, x, no, at="2"), say("Q9", _RN_B, x, plan="乙", at="3")])
    check("S6 別題否決過一樣的內容,別份替那一題說好:這一列照擋", v.rows[0]["state"] == "undecided" and v.rows[0]["answer"]["q"] == "Q2", v.rows[0]["why"])
    v = _rn_mod_view([row(10, _RN_A, x)], (), [stamp(_RN_A, x)], [away("3", no)])
    check("S6 在別份登記的:講是哪一份", "(Q9,在 乙 登記的)" in v.rows[0]["why"] and ",在 乙 登記的;" in v.said(v.rows[0]["answer"]), v.rows[0]["why"])
    check("S6 帳上有、計劃裡刪掉的那一筆照算", _rn_mod_view([row(10, _RN_A, x)], (), [stamp(_RN_A, x)], [say("Q2", _RN_A, x, no, at="3")]).rows[0]["state"] == "undecided")
    v = _rn_mod_view([row(10, _RN_A, x)], [say("Q2", _RN_A, x), say(None, None, None, line=60, broken=True, item=_RN_A)], [stamp(_RN_A, x)])
    check("S4 照這樣之後有讀不懂的行提到它的編號:不算確認過,而且講那是編號", v.rows[0]["state"] == "ai" and "第 60 行提到編號 n-0000000a" in v.said(v.answers[1]), v.said(v.answers[1]))
    check("S4 讀不懂的行在前面、後面照格式重寫:算", _rn_mod_view([row(10, _RN_A, x)], [say(None, None, None, line=40, broken=True, item=_RN_A), say("Q2", _RN_A, x)], [stamp(_RN_A, x)]).rows[0]["state"] == "owner")
    check("S4 別份登記的照這樣,這一份有讀不懂的行:不算", _rn_mod_view([row(10, _RN_A, x)], [say(None, None, None, line=1, broken=True, item=_RN_A)], [stamp(_RN_A, x)], [away("3", "照這樣")]).rows[0]["state"] == "ai")
    v = _rn_mod_view([row(10, _RN_A, x)], [say("Q2", _RN_A, x, item="t-00000099"), say("Q3", _RN_B, y, item="t-00000077"), say(None, None, None, line=60, broken=True, item="t-00000077")], [stamp(_RN_A, x)])
    check("S4 讀不懂的行提到的是別題:照樣算確認過,回答就是那一筆", v.rows[0]["state"] == "owner" and v.rows[0]["answer"]["q"] == "Q2" and "第 60 行提到題號 t-00000077" in v.said(v.answers[2]), v.rows[0]["state"])
    v = _rn_mod_view([row(10, _RN_A, x)], [say("Q2", _RN_A, x, item="t-00000099"), say(None, None, None, line=60, broken=True, item="t-00000099")], [stamp(_RN_A, x)])
    check("S4 讀不懂的行提到它登記時的舊題號:不算", v.rows[0]["state"] == "ai", v.rows[0]["state"])
    old = {"source": "開會說的", "kind": "bad", "bad": ["看不懂"]}
    check("S12 舊計劃引得到話、別份否決過:要講", _rn_mod_view([row(10, _RN_A, x, kind="human")], (), [stamp(_RN_A, x)], [away("3", no)]).plain() is False)
    check("S12 舊計劃只蓋過號:照以前不多印", _rn_mod_view([row(10, _RN_A, x, **old)], stamps=[stamp(_RN_A, x)]).plain() is True)
    check("S12 舊計劃編號有毛病、有行沒讀進去、別份否決過:要講", [_rn_mod_view([row(10, _RN_A, x, **old)]).plain(), _rn_mod_view([row(10, _RN_A, x, **old)], stamps=[stamp(_RN_A, x)], unread=["第 9 行"]).plain(),
                                                                                               _rn_mod_view([row(10, _RN_A, x, **old)], (), [stamp(_RN_A, x)], [away("3", no)]).plain()] == [False] * 3)


def t_undecided_module_cites():
    """[固定編號 S4 S5 S14] 來源欄引到別題的回答:只能多擋、不能幫忙解開;沒編號的照引。一條條款取最弱的那一列,再看人裁寫回。
    翻紅釘:_refused 引到話的那兩段、_by_source、clause、undecided_clauses 任一個條件拿掉一半 → 對應那條紅。"""
    row, stamp, say = _rn_mod_row, _rn_mod_stamp, _rn_mod_say
    x, y, far = "1-s-x", "1-s-y", "1-s2-x"      # far:別條條款、一樣的內容
    no, change, hand = "不要這樣", "改成別的", "你先弄"
    cite = {"source": "Q2「好」", "kind": "human", "qids": ["Q2"]}
    both = [stamp(_RN_A, x), stamp(_RN_B, y)]
    other = {"asked": "S9:「甲」→「乙」;AI 定"}
    for name, a, want, word in (
            ("引的那題說改成別的、內容就是他講的那時候", [say("Q2", _RN_B, far, change, **other)], "undecided", "主人講了別的答案(Q2)"),
            ("引的那題說改成別的、現在不是那個內容", [say("Q2", _RN_B, "1-s2-y", change, **other)], "said", ""),
            ("引的那題說改成別的,這一題後來說好", [say("Q2", _RN_B, far, change, **other), say("Q3", _RN_A, x)], "owner", ""),
            ("引的那題說不要這樣", [say("Q2", _RN_B, "1-s2-y", no, **other)], "undecided", "要再問主人一次"),
            ("引的那題照這樣", [say("Q2", _RN_B, far, **other)], "said", ""), ("引的那筆沒有編號", [say("Q2", None, None)], "said", ""),
            ("引的那筆是你先弄", [say("Q2", None, None, hand)], "handed", "")):
        r = _rn_mod_view([row(10, _RN_A, x, **cite)], a, both).rows[0]
        check(f"S5 {name}:{want}", r["state"] == want and word in r["why"] and (want != "undecided" or r["answer"]["q"] == "Q2"), str((r["state"], r["why"])))
    ask = {"source": "待問:要嗎要嗎", "kind": "ask"}
    v = _rn_mod_view([row(10, _RN_A, x), row(11, _RN_B, y, **ask), row(12, None, y, cid="S2"), row(13, None, y, cid="S3"), row(14, None, y, cid="S4", source="看不懂", kind="bad", bad=["看不懂"])], stamps=both, new=True, ruled=["S1", "S2", "S5"], said_old=["S3"])
    check("S14 一條取最弱的;還沒決定的不會被人裁蓋過;沒有列的看人裁", [v.clause(f"S{i}") for i in range(1, 7)] == ["undecided", "owner", "owner", "undecided", "owner", None], str([v.clause(f"S{i}") for i in range(1, 7)]))
    check("S14 講給人看的字", (v.clause_zh("S1"), v.clause_zh("S6")) == ("還沒決定", "表裡沒有這一條") and v.undecided_clauses() == ["S1", "S4"], str(v.undecided_clauses()))
    check("S14 沒有人裁的照那一列", _rn_mod_view([row(10, None, x)]).clause("S1") == "ai")
    check("S8 看不出誰定的分開數", {k: v.blocked_counts()[k] for k in ("ask", "no_owner", "again")} == {"ask": 1, "no_owner": 1, "again": 0}, str(v.blocked_counts()))
    u = _load_lumos_inproc()._ud_module()
    check("S8 沒留下當時問什麼:當成沒列過、不知道是哪一條", (u._was_listed({"asked": None}), u._cid({"asked": None})) == (False, ""))


def t_undecided_module_tail():
    """[固定編號 S1 S11] 登記的那一行帶編號與指紋:寫得出、讀得回,缺一半或寫壞的讀不懂。翻紅釘:tail、read_tail 任一個條件拿掉一半 → 對應那條紅。"""
    u = _load_lumos_inproc()._ud_module()
    fp = "1-" + "a" * 16 + "-" + "b" * 16
    got = u.tail("改成別的", num=_RN_A, fp=fp)
    check("S1 寫出來的樣子照計劃", got == f"  (這一筆是:改成別的;記的人:AI 代記;編號:n-0000000a;指紋:{fp})", got)
    check("S1 讀得回來", u.read_tail(got) == {"means": "改成別的", "undo": None, "own": False, "by": "AI 代記", "n": _RN_A, "fp": fp}, str(u.read_tail(got)))
    check("S1 沒有編號的舊寫法照讀", u.read_tail("  (記的人:本人在終端)") == {"means": None, "undo": None, "own": False, "by": "本人在終端", "n": None, "fp": None})
    for bad in (got.replace(f";指紋:{fp}", ""), got.replace(";編號:n-0000000a", ""), got.replace("n-0", "N-0"), got + "x", got.replace("1-a", "2-a")):
        check(f"S1 寫壞的讀不懂:{bad.strip()[:40]}", u.read_tail(bad) is None, str(u.read_tail(bad)))
