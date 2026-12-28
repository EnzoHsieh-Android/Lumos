# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_guiding_principle:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 最高指導原則(Projects/最高指導原則寫進Lumos_計劃)═══
# 判準來源:計劃〈預期值表〉各列。原話中間插一個「叉」再拿掉,不然這支測試自己就是第二份(比對只看中文字,插英文字母沒有用)。
_GP_HOME = "docs/lumos-toolchain-knowledge/Systems/最高指導原則.md"
_GP_VAULT = "docs/lumos-toolchain-knowledge/"
_GP_OLD_HOME = "docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md"
_GP_QUOTE = "可以用靜態、機械手段查殺的,叉就不留給AI心證".replace("叉", "")
_GP_QUOTE_END = "也要以客觀證據叉提供AI判斷,並且留下證據".replace("叉", "")      # 只抄後半句也算抄本
_GP_OLD_QUOTE = "能機械處理的Bug叉就不要留到AI審查階段".replace("叉", "")
# 抄的時候可能夾在字與字之間的排版:每一種都插進原話的每個位置試
_GP_BREAKS = (("換行", "\n"), ("換行與引用", "\n> "), ("換行與井號註解", "\n# "), ("換行與雙斜線註解", "\n// "), ("換行與清單", "\n- "), ("換行與區塊註解", "\n * "),
              ("網頁換行", "<br>"), ("自己收尾的網頁換行", "<br />"), ("實體空白", "&nbsp;"), ("很長的實體", "&NonBreakingSpace;"), ("跳脫的換行", "\\n"),
              ("很長的標籤", '<span style="color:red;font-weight:bold;background:#fff">'), ("跨行的標籤", '<span\n class="x">'),
              ("加粗", "**"), ("底線斜體", "_"), ("頓號", "、"), ("零寬空白", "\u200b"), ("全形空白", "\u3000"))
# 用到同樣幾個字、但不是抄本的一般句子
_GP_PLAIN = ("靜態檢查與機械手段查得到的,就不必留給 AI 判斷。", "審查的人要以客觀證據判斷,並且把證據留下。", "機械處理不了的 Bug,才留到審查階段。",
             "可以用靜態分析的手段查;AI 的心證不算證據。", "不留給AI心證", "提供AI判斷", "留到AI審查階段")


def _gp_flat(text):
    """只留中文字再比:換行、標籤、註解記號、標點、英文數字一起消失,不必一種一種列。防的是不小心多抄一份,不是刻意躲:改寫過字句的、中間夾了別的中文字的比不出來,要靠人看。"""
    return re.sub(r"[^\u4e00-\u9fff]+", "", text)


def _gp_live(text):
    """看得見的行:包在 HTML 註解或程式碼圍欄裡的不算有寫。怎麼判用主程式那一份,這裡不另寫。"""
    mod = _load_lumos_inproc()
    return "".join(ln + "\n" for _no, ln in mod._visible_lines(mod._note_lines(mod._plan_sources_uncomment(text))))


def _gp_unspoken(rel, text):
    """拿掉計劃檔〈需求原話〉裡算數的原話,剩下的才拿去找抄本:那一節照規定要逐字放人說過的話,是當時的紀錄。
    只拿掉那幾行引用;同一節的說明、同一份計劃的別節照留。哪些檔是計劃、哪幾筆算數(含後來被取代的)都問主程式,這裡不另寫。"""
    mod = _load_lumos_inproc()
    text = text.removeprefix("\ufeff")      # 主程式讀筆記時也先去掉檔頭記號
    inner = rel.removeprefix(_GP_VAULT)
    if inner == rel or not mod._plan_sources_applies(inner, mod._note_from_text(inner, text, 0)):
        return text
    lines = mod._note_lines(text)
    _has, ok, bad = mod._so_quote_section(text)
    seen = mod._h2_section_lines(mod._plan_sources_uncomment(text), mod._SO_QUOTE_H2_RE) or []      # 跟主程式讀原話看同一批行:註解與圍欄先拿掉
    for q in [*ok, *(b for b in bad if "by" in b and not b["odd"])]:
        for no, ln in seen:
            if no > q["line"] and ln.lstrip().startswith(">"):
                lines[no - 1] = ""
            elif no > q["line"] and ln.strip():
                break
    return "\n".join(lines)


def _gp_files(root):
    """會被人或 AI 讀到的文字檔 → {相對路徑: _gp_flat 過的內文}。名單問 git(進版控的加上還沒加入、沒被忽略的),不列資料夾與副檔名(列了就會漏);
    內容有 NUL 的當成二進位跳過,跟 git 同一個判法。審查卷證(governance)、帳本與逐行紀錄(.jsonl)是當時的紀錄,不算抄本;計劃的〈需求原話〉也是(_gp_unspoken)。"""
    got = subprocess.run(["git", "-C", str(root), "ls-files", "-coz", "--exclude-standard"], capture_output=True, check=True, timeout=60).stdout
    out = {}
    for rel in filter(None, got.decode("utf-8", errors="surrogateescape").split("\0")):
        p = root / rel
        if rel.startswith("governance/") or "/.ledger/" in rel or rel.endswith(".jsonl") or p.is_symlink() or not p.is_file():
            continue
        raw = p.read_bytes()
        if b"\0" not in raw:
            out[rel] = _gp_flat(_gp_unspoken(rel, raw.decode("utf-8", errors="replace")))
    return out


def _gp_copies(flat, quote, home):
    """flat 是 {路徑: _gp_flat 過的內文}。原話該在的那一篇以外,還有誰抄了 → [路徑…];家裡沒有原話時,家自己也列進來。"""
    q = _gp_flat(quote)
    has = {f for f, t in flat.items() if q in t}
    return sorted(has ^ {home})


def _gp_missed(copies, quote, home):
    """copies 是 (名字, 抄法) 一串,每種各當成一支技能檔 → 沒抓到的名字。"""
    return [how for how, copy in copies if _gp_copies({home: _gp_flat(quote), "skills/x.md": _gp_flat(copy)}, quote, home) != ["skills/x.md"]]


def t_guiding_principle_single_home():
    """[最高原則 S1] 主人原話只在原則篇,舊方向的原話只在當初那筆決策的計劃。
    應抓到的錯:有人把原話又抄進技能、守則或程式註解;或家裡那一份被刪掉。"""
    _need_src("skills/lumos-code-loop")
    files = _gp_files(Path(GRAPHCTL).resolve().parent.parent)
    check("S1 ★前置★ 掃得到技能、筆記、主程式、掛鉤、安裝腳本、雲端設定與外掛", {"skills/lumos-code-loop/intake.md", _GP_OLD_HOME, "scripts/lumos", "scripts/hooks/pre-push", "install.sh", ".github/workflows/ci.yml", "mods/claude/lumos-guard/hooks/register.ts"} <= set(files), str(len(files)))
    for what, quote, home in (("最高指導原則", _GP_QUOTE, _GP_HOME), ("最高指導原則後半", _GP_QUOTE_END, _GP_HOME), ("舊方向", _GP_OLD_QUOTE, _GP_OLD_HOME)):
        got = _gp_copies(files, quote, home)
        check(f"S1 {what}的原話只有一個家", not got, f"多出來或不見的:{got};只留 {home},其他地方改成指過去")
        for how, mark in _GP_BREAKS:
            check(f"S1 {what}:每個字之間與標點前後夾{how}都抓得到", not (m := _gp_missed([(i, quote[:i] + mark + quote[i:]) for i in range(1, len(quote))], quote, home)), f"第幾個字後面漏掉:{m}")
        wraps = [(f"{a}…{b}", a + quote + b) for a, b in (("<!--", "-->"), ("文字<!-- ", " -->"), ("<", ">"), ("「", "」"), ("`", "`"))]
        check(f"S1 {what}:包進註解、角括號、引號都抓得到", not (m := _gp_missed(wraps, quote, home)), str(m))
        check(f"S1 {what}:換標點抓得到", not (m := _gp_missed([("頓號", quote.replace(",", "、")), ("全形逗號加句號", quote.replace(",", "，") + "。")], quote, home)), str(m))
        check(f"S1 {what}:加進現在的倉庫也抓得到", "skills/x.md" in _gp_copies({**files, "skills/x.md": _gp_flat(quote)}, quote, home), "")
        quiet = _gp_missed([(t, t) for t in _GP_PLAIN], quote, home)
        check(f"S1 {what}:只有幾個相同中文字的一般句子不誤報", quiet == list(_GP_PLAIN), f"被誤報的:{sorted(set(_GP_PLAIN) - set(quiet))}")
        check(f"S1 {what}:家裡那份不見抓得到", home in _gp_copies({**files, home: ""}, quote, home), "")
        near = {**files, "skills/x.md": _gp_flat(f"原則見 [[{Path(home).stem}]],能寫成檢查的不要只靠 AI 判。")}
        check(f"S1 {what}:只指過去不誤報", _gp_copies(near, quote, home) == got, "")


def t_guiding_principle_scan_sees_text_files():
    """[最高原則 S1] 找抄本時,凡是文字檔都看(不管副檔名),紀錄類、二進位與連結不看。
    應抓到的錯:換一種副檔名就掃不到;或把帳本當成抄本誤報。"""
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        body = _GP_QUOTE.encode()
        for rel, raw in (("docs/a.md", body), ("mods/x/b.ts", body), ("scripts/hooks/c", body), ("configs/d.json", body), ("e.weird", body), (".claude/output-styles/k.md", body), ("新資料夾/l.md", body), ("忽略的/m.md", body),
                         ("skills/壞字.md", b"\xff" + body),
                         ("docs/.ledger/f.md", body), ("docs/g.jsonl", body), ("docs/h.bin", b"\0" + body), ("governance/i.md", body)):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_bytes(raw)
        (root / "skills/連結.md").symlink_to(root / "docs/a.md")
        (root / ".gitignore").write_text("忽略的/\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", d], check=True, capture_output=True, timeout=60)
        (root / "刪掉的.md").write_bytes(body)
        subprocess.run(["git", "-C", d, "add", "刪掉的.md"], check=True, capture_output=True, timeout=60)
        (root / "刪掉的.md").unlink()      # 進了版控但檔已經不在:不能讀檔就炸
        got = _gp_copies(_gp_files(root), _GP_QUOTE, "docs/a.md")
        check("S1 文字檔都看、紀錄與二進位不看", got == [".claude/output-styles/k.md", "configs/d.json", "e.weird", "mods/x/b.ts", "scripts/hooks/c", "skills/壞字.md", "新資料夾/l.md"], str(got))


def _gp_plan(before="", quote="", after="", kind="project"):
    """一份最小的計劃檔:開頭欄位、before、〈需求原話〉裡一筆照規定寫的原話、after。"""
    return f"---\ntype: {kind}\n---\n# 甲_計劃\n\n{before}\n## 需求原話\n\n- [Q1] 主人 2026-12-28\n  > {quote}\n\n## 為什麼\n\n{after}\n"


def t_guiding_principle_spoken_quotes():
    """[最高原則 S1] 計劃檔〈需求原話〉照規定逐字放的原話是當時誰說了什麼的紀錄,不算抄本;別的地方抄了照樣算。
    應抓到的錯:照規定登記的原話被誤報;或放寬過頭,整份計劃、別的檔、看起來像那一節的地方抄了都不紅。"""
    vault, mine = _GP_VAULT, "Projects/甲_計劃.md"
    q, half = _GP_QUOTE, len(_GP_QUOTE) // 2
    good = _gp_plan(quote=q)
    entry = f"- [Q1] 主人 2026-12-28\n  > {q}\n"
    fine = (("照規定登記", good), ("原話折成兩行", _gp_plan(quote=q[:half] + "\n  > " + q[half:])), ("原話中間空一行", _gp_plan(quote="第一段\n\n  > " + q)),
            ("後來被另一句取代", good.replace("2026-12-28\n", "2026-12-28 被 Q2 取代\n").replace("\n## 為什麼", "- [Q2] 主人 2026-12-28\n  > 改成別的\n\n## 為什麼")),
            ("換行是另一種", good.replace("\n", "\r\n")), ("檔頭有位元組順序記號", "\ufeff" + good), ("引用有很多行", _gp_plan(quote="甲\n  > 乙\n  > 丙\n  > 丁\n  > " + q)),
            ("標頭與引用中間有註解", good.replace("  > ", "<!-- 註 -->\n  > ")), ("標頭與引用中間有圍欄", good.replace("  > ", "```\n註\n```\n  > ")), ("前面的註解有好幾行", _gp_plan(before="<!--\n註\n-->\n", quote=q)),
            ("把題目交給 AI 的那句", good.replace("2026-12-28\n", "2026-12-28 交給AI Q3\n")), ("回答來源欄的那句", good.replace("2026-12-28\n", "2026-12-28 答 t-0123abcd 另有說法\n")))
    copied = (("同一份計劃的別節", _gp_plan(quote="照做", after=q)), ("那一節登記過,別節又抄", _gp_plan(quote=q, after=q)), ("那一節前面", _gp_plan(before=q, quote="照做")),
              ("別節也寫成一筆原話", _gp_plan(quote="照做", after=entry)), ("開頭欄位", good.replace("type: project\n", f"type: project\nsummary: {q}\n")),
              ("那一節裡,但不是引用", good.replace(entry, entry.replace("  > ", "  "))), ("引用後面接著寫的說明", good.replace(entry, f"- [Q1] 主人 2026-12-28\n  > 照做\n\n說明:{q}\n")),
              ("說明後面的引用", good.replace(entry, f"- [Q1] 主人 2026-12-28\n  > 照做\n\n說明:\n\n> {q}\n")), ("標頭那一行", good.replace(entry, f"- [Q1] 主人 2026-12-28 {q}\n  > 照做\n")),
              ("緊接在引用下面、帶大於號的說明", good.replace(entry, f"- [Q1] 主人 2026-12-28\n  > 照做\n說明 > {q}\n")),
              ("第一筆標頭前面的引用", good.replace(entry, f"> {q}\n\n- [Q1] 主人 2026-12-28\n  > 照做\n")),
              ("被不存在的那一筆取代", good.replace("2026-12-28\n", "2026-12-28 被 Q9 取代\n")), ("自己取代自己", good.replace("2026-12-28\n", "2026-12-28 被 Q1 取代\n")),
              ("沒寫是誰說的", good.replace("- [Q1] 主人 2026-12-28\n", "")), ("沒寫日期", good.replace(" 2026-12-28\n", "\n")), ("說的是 AI", good.replace("主人", "Claude")),
              ("少一層的標題", good.replace("## 需求原話", "# 需求原話")), ("多一層的標題", good.replace("## 需求原話", "### 需求原話")), ("標題多幾個字", good.replace("## 需求原話", "## 需求原話補充")),
              ("整節包在圍欄裡", good.replace("## 需求原話", "```\n## 需求原話").replace("\n## 為什麼", "```\n\n## 為什麼")), ("標題在圍欄裡", good.replace("## 需求原話", "```\n## 需求原話\n```")),
              ("整節包在註解裡", good.replace("## 需求原話", "<!--\n## 需求原話").replace("\n## 為什麼", "-->\n\n## 為什麼")), ("標題是引用", good.replace("## 需求原話", "> ## 需求原話")),
              ("開頭欄位不是計劃", _gp_plan(quote=q, kind="system")), ("沒有開頭欄位", good.split("---\n", 2)[2]))
    gone = [what for what, text in (*fine, *copied) if _gp_flat(q) not in _gp_flat(text)]
    check("S1 ★前置★ 每一題裡都真的有原話,也真的改到了", not gone and all(text != good for what, text in (*fine[1:], *copied)), str(gone))
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        subprocess.run(["git", "init", "-q", d], check=True, capture_output=True, timeout=60)

        def copies(rel, text):
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(text.encode())
            got = _gp_copies(_gp_files(root), q, _GP_HOME)
            p.unlink()
            return got

        (root / _GP_HOME).parent.mkdir(parents=True)
        (root / _GP_HOME).write_text(q, encoding="utf-8")
        for what, text in fine:
            check(f"S1 需求原話:{what}不誤報", (got := copies(vault + mine, text)) == [], str(got))
        for what, text in copied:
            check(f"S1 需求原話:抄在{what}要抓到", (got := copies(vault + mine, text)) == [vault + mine], str(got))
        for rel in ("skills/x.md", "Projects/甲_計劃.md", "skills/Projects/甲_計劃.md", "scripts/templates/甲_計劃.md", vault + "Systems/甲.md", vault + "Systems/甲_計劃.md", vault + "Projects/甲_調研.md", vault + "Projects/甲_計劃.txt"):
            check(f"S1 需求原話:{rel} 假裝有那一節要抓到", (got := copies(rel, good)) == [rel], str(got))


def t_guiding_principle_pointed_to():
    """[最高原則 S3] 該指到原則篇的地方都指了:圖譜總索引、舊方向的計劃、代碼審收貨章、對外說明。
    應抓到的錯:改字時把指路刪掉,讀的人又找不到上位原則。"""
    _need_src("skills/lumos-code-loop")
    root = Path(GRAPHCTL).resolve().parent.parent
    link = "[[Systems/最高指導原則]]"
    for rel, want in (("docs/lumos-toolchain-knowledge/MOC/index.md", link), (_GP_OLD_HOME, link), ("skills/lumos-code-loop/intake.md", link),
                      ("docs/心智模型.md", "Systems/最高指導原則.md")):
        check(f"S3 {rel} 指到原則篇", want in _gp_live((root / rel).read_text(encoding="utf-8")), f"找不到 {want}")


# 量過效果的那一版,一字不差([[Projects/最高指導原則寫進Lumos_計劃]]〈量測〉);要改字先重量,再改這裡
_GP_BLOCK = """### 最高指導原則（設計、寫程式、審查、裁決都照這個判）
1. 型別、靜態檢查、測試抓得到的，做成檢查；不准只寫成「請注意」。
2. 抓不到、要靠 AI 判斷的，先拿到客觀證據（工具輸出、測試結果、實跑紀錄）再判；不准只憑讀過就判過。
3. 下裁決的人把依據與結果寫進專案既有的紀錄（計劃、審查紀錄或驗證筆記）；只在對話裡講不算留下，沒留就不算過。被派來審查或查資料的寫在回覆裡，不另開檔。
跟速度、花費衝突時，這三條優先。
"""


def _gp_block_problems(text):
    """守則那一段 → 問題清單:整段一字不差、恰好一份,而且前面沒有別的 ## 或 ### 小節。"""
    text = _gp_live(text)
    if text.count(_GP_BLOCK) != 1:
        return [f"整段原文有 {text.count(_GP_BLOCK)} 份,要恰好一份"]
    return ["前面有別的小節"] if re.search(r"(?m)^#{2,} ", text[:text.index(_GP_BLOCK)]) else []


def t_guiding_principle_in_discipline():
    """[最高原則 S4] 三條短規則在守則範本與兩份入口檔都一字不差、恰好一份,前面沒有別的小節。
    應抓到的錯:改守則時漏掉或重複一條、刪掉禁止句或優先序、把整段搬到後面。
    入口檔跟範本其餘內容一不一致由圖譜健檢比;健檢不看這一段在整份入口檔裡排第幾,所以入口檔也在這裡查。"""
    _need_src("skills/lumos-code-loop")
    root = Path(GRAPHCTL).resolve().parent.parent
    for rel in ("scripts/templates/graph-discipline.md", "CLAUDE.md", "AGENTS.md"):
        bad = _gp_block_problems((root / rel).read_text(encoding="utf-8"))
        check(f"S4 {rel} 有整段、排最前面", not bad, f"{bad};範本對而入口檔不對時跑 python3.14 scripts/lumos update --no-pull 重新注入")
    ok = "# 入口\n<!-- 標記 -->\n" + _GP_BLOCK + "\n## 別的\n### 更小的\n"
    check("S4 正確寫法不誤報", not _gp_block_problems(ok), str(_gp_block_problems(ok)))
    lines = _GP_BLOCK.splitlines(True)
    for ln in lines:
        check(f"S4 少一行抓得到:{ln[:12]}", _gp_block_problems(ok.replace(ln, "")) != [], "")
    for ban in ("；不准只寫成「請注意」", "；不准只憑讀過就判過", "，沒留就不算過", "被派來審查或查資料的寫在回覆裡，不另開檔。"):
        check(f"S4 ★前置★ 原文有這一句:{ban[:8]}", ban in _GP_BLOCK, "")
        check(f"S4 刪掉半句抓得到:{ban[:8]}", _gp_block_problems(ok.replace(ban, "")) != [], "")
    for what, bad in (("註解", ok.replace(_GP_BLOCK, f"<!--\n{_GP_BLOCK}-->\n")), ("圍欄", ok.replace(_GP_BLOCK, f"```\n{_GP_BLOCK}```\n")),
                      ("波浪號圍欄", ok.replace(_GP_BLOCK, f"~~~\n{_GP_BLOCK}~~~\n")), ("縮排的圍欄", ok.replace(_GP_BLOCK, f"   ```text\n{_GP_BLOCK}   ```\n")),
                      ("沒收尾的註解", ok.replace(_GP_BLOCK, f"<!--\n{_GP_BLOCK}")), ("沒收尾的圍欄", ok.replace(_GP_BLOCK, f"```\n{_GP_BLOCK}")),
                      ("圍欄,裡面有一行像開頭", ok.replace(_GP_BLOCK, f"```\n```python\n{_GP_BLOCK}```\n")), ("圍欄,裡面有一行混了兩種記號", ok.replace(_GP_BLOCK, f"```\n```~\n{_GP_BLOCK}```\n")), ("四個記號的圍欄,裡面有三個的", ok.replace(_GP_BLOCK, f"````\n```\n{_GP_BLOCK}````\n"))):
        check(f"S4 整段包進{what}抓得到", _gp_block_problems(bad) != [], "")
    check("S4 前後有別的圍欄與註解不誤報", not _gp_block_problems("```\nx\n```\n<!-- a --> <!-- b -->\n" + ok + "~~~\ny\n~~~\n"), "")
    check("S4 內文提到註解記號不誤報", not _gp_block_problems("寫 `<!--` 開頭的那種\n" + ok), "")
    check("S4 前面有縮排的圍欄不誤報", not _gp_block_problems("  ```\nx\n  ```\n" + ok), "")
    check("S4 前面的圍欄收尾比開頭長不誤報", not _gp_block_problems("```sh\nx\n`````  \n" + ok), "")
    check("S4 放兩次抓得到", _gp_block_problems(ok + _GP_BLOCK) != [], "")
    for head in ("## 先講別的", "### 先講別的"):
        check(f"S4 排到 {head.split()[0]} 後面抓得到", _gp_block_problems(f"{head}\n{ok}") == ["前面有別的小節"], "")
