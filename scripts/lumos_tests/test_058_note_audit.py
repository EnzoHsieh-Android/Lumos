# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_058_note_audit:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 回頭重讀守檔筆記(Projects/守檔筆記對照改動_計劃,2026-10-01)──────────────────────────────────────
def _rr_repo(cfg=None):
    """回頭重讀的測試專案:src/a.py、src/b.py、src/c.py 各 20 行,家分別是 Systems 的 A、B、C,已提交。回 (根, 起點提交)。"""
    root = _nh_repo(cfg)
    for f in ("a", "b", "c"):
        _nh_file(root, f"src/{f}.py", "\n".join(f"{f}{i} = {i}" for i in range(1, 21)) + "\n")
    for n in ("A", "B", "C"):
        _nh_node(root, n, about=[f"src/{n.lower()}.py"], body=f"{n} 的第一行")
    _nh_commit(root, "init")
    return root, _na_head(root)


def _rr_touch(root, rel, line="改一行"):
    """在 rel 檔尾加一行(程式或筆記都用這支)。"""
    p = root / rel
    p.write_text(p.read_text(encoding="utf-8") + line + "\n", encoding="utf-8")


def _rr_note(name):
    return f"{_NA_VAULT}/Systems/{name}.md"


def _rr(root, *args, env=None, timeout=None):
    """跑 lumos note-audit <子指令> → (rc, 標準輸出, 標準錯誤)(reread-check 要分開驗「只走標準輸出」)。
    給 timeout 時卡住(例如去讀 FIFO)回 (-9, "", "逾時")。"""
    import subprocess as sp, os as _os
    e = dict(_os.environ)
    for k in ("LUMOS_SKIP_REREAD_CHECK", "CI", "GITHUB_ACTIONS"):
        e.pop(k, None)
    if env:
        e.update(env)
    try:
        r = sp.run([sys.executable, GRAPHCTL, "note-audit", *args, "--repo", str(root)], capture_output=True, text=True, env=e,
                   timeout=timeout)
    except sp.TimeoutExpired:
        return -9, "", "逾時"
    return r.returncode, r.stdout, r.stderr


def _rr_prepare(root, rng, *extra, orch="claude", timeout=None):
    import re as _re
    rc, out, err = _rr(root, "reread-prepare", "--diff", rng, "--orchestrator", orch, *extra, timeout=timeout)
    return rc, out + err, [Path(f) for f in _re.findall(r"項目檔:(\S+\.md)$", out, _re.M)]


def _rr_meta(item):
    import re as _re
    head = Path(item).read_text(encoding="utf-8").split("\n---本文---\n", 1)[0]
    return dict(_re.findall(r"^([^:\n]+): (.+)$", head, _re.M))


def _rr_body(item):
    return Path(item).read_text(encoding="utf-8").split("\n---本文---\n", 1)[1]


def _rr_report(path, item, items, seat="r1", provider=None, model=None, prepared=None, head=True, extra_head=()):
    """判定者報告:開頭四行(照抄項目檔頭,可故意改)+ 一段 ```json 區塊。"""
    import json as _j
    meta = _rr_meta(item)
    lines = []
    if head:
        lines += [f"seat: {seat}", f"provider: {provider or meta['編排者']}", f"model: {model or meta['判定者模型']}",
                  f"prepared: {prepared or meta['材料指紋']}", *extra_head, ""]
    lines += ["說明:見下。", "```json", _j.dumps(items, ensure_ascii=False), "```"]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return Path(path)


def _rr_records(root):
    d = root / "governance" / "reread-verdicts"
    return sorted(d.glob("*.json")) if d.is_dir() else []


def _rr_kinds(events):
    return [e.get("kind") for e in events if e.get("gate") == "note-reread"]


def _rr_line_no(root, rev, rel, text):
    """rel 在 rev 那一版裡內容等於 text 的那一行的行號(從 1 起)。"""
    body = _nh_git(root, "show", f"{rev}:{rel}").stdout
    return body.split("\n").index(text) + 1


def t_note_audit_reread_prepare_candidates():
    """[S1] 候選 = 範圍改到的檔(含測試檔、刪檔、從 about_code 移出)在起點或頂端的家 ∩ 範圍裡任一提交碰過(含改了又改回)∩ 頂端還在;
    家沒改過、不是家(計劃)、只改筆記沒改程式的不產;關掉每支檔有家照樣產;沒候選印一句、rc0、不產生檔;
    檔名含 [ 的程式檔不把別支檔的改動帶進 diff。

    翻紅釘:_note_reread_scan 改用淨差異(git diff)找碰過的筆記 → ②紅;家只取頂端那邊 → ③紅;
    組 diff 拿掉 --literal-pathspecs → ⑦紅。"""
    print("t_note_audit_reread_prepare_candidates")
    root, _b0 = _rr_repo()
    _nh_node(root, "P_計劃", about=["src/a.py"], typ="project", folder="Projects", resp=None, body="計劃也列了 src/a.py")
    _nh_commit(root, "plan")
    base = _na_head(root)
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "A 追加的一行")
    _rr_touch(root, "src/b.py")
    _rr_touch(root, f"{_NA_VAULT}/Projects/P_計劃.md", "計劃追加")
    _rr_touch(root, _rr_note("C"), "C 改了但 src/c.py 沒改")
    _nh_commit(root, "r1")
    rc, out, files = _rr_prepare(root, f"{base}..HEAD")
    check("①家這次也改過 → 產一份;家沒改(B)、不是家(計劃)、只改筆記沒改程式(C)不產",
          rc == 0 and [_rr_meta(f)["筆記路徑"] for f in files] == [_rr_note("A")], out[-600:])
    b2 = _na_head(root)
    keep = (root / _rr_note("A")).read_text(encoding="utf-8")
    _rr_touch(root, "src/a.py", "再改")
    _rr_touch(root, _rr_note("A"), "暫時寫的一行")
    _nh_commit(root, "touch")
    (root / _rr_note("A")).write_text(keep, encoding="utf-8")
    _nh_commit(root, "revert note")
    rc, out, files = _rr_prepare(root, f"{b2}..HEAD")
    check("②範圍裡筆記改了又改回(淨差異看不到)照樣產", rc == 0 and [_rr_meta(f)["筆記路徑"] for f in files] == [_rr_note("A")],
          out[-600:])
    b3 = _na_head(root)
    (root / "src" / "b.py").unlink()
    _nh_node(root, "B", about=[], body="B 的第一行\nB 刪檔後追加")
    _nh_commit(root, "delete b, drop from about_code")
    rc, out, files = _rr_prepare(root, f"{b3}..HEAD")
    check("③刪檔、又從 about_code 移出 → 起點那邊的家照樣產", rc == 0 and [_rr_meta(f)["筆記路徑"] for f in files] == [_rr_note("B")],
          out[-600:])
    _nh_file(root, "tests/test_a.py", "def test_a():\n    pass\n")
    _nh_node(root, "A", about=["src/a.py", "tests/test_a.py"], body="A 的第一行\n測試也歸這篇")
    _nh_commit(root, "add test to A")
    b4 = _na_head(root)
    _rr_touch(root, "tests/test_a.py", "# 只改測試")
    _rr_touch(root, _rr_note("A"), "測試改了追加")
    _nh_commit(root, "test only")
    rc, out, files = _rr_prepare(root, f"{b4}..HEAD")
    check("④只改家列的測試檔(不經要有家的程式檔過濾)照樣產", rc == 0 and [_rr_meta(f)["筆記路徑"] for f in files] == [_rr_note("A")],
          out[-600:])
    root2, base2 = _rr_repo(cfg={"node_home": {"mode": "off"}})
    _rr_touch(root2, "src/a.py")
    _rr_touch(root2, _rr_note("A"), "追加")
    _nh_commit(root2, "r")
    rc, out, files = _rr_prepare(root2, f"{base2}..HEAD")
    check("⑤關掉每支檔有家(node_home.mode=off)照樣產", rc == 0 and len(files) == 1, out[-400:])
    root3, base3 = _rr_repo()
    _rr_touch(root3, "src/c.py")
    _nh_commit(root3, "code only")
    rc, out, files = _rr_prepare(root3, f"{base3}..HEAD")
    check("⑥沒有候選:印「這次沒有要對照的家筆記」、rc0、不產生檔", rc == 0 and "這次沒有要對照的家筆記" in out and not files
          and not (root3 / ".lumos" / "note-audit").exists(), out[-400:])
    root4, _b4 = _rr_repo()
    _nh_file(root4, "src/[id].py", "x = 1\n")
    _nh_file(root4, "src/i.py", "i = 1\n")
    _nh_file(root4, "src/s*.py", "s = 1\n")
    _nh_file(root4, "src/sx.py", "sx = 1\n")
    _nh_node(root4, "A", about=["src/a.py", "src/[id].py", "src/s*.py"], body="A 的第一行")
    _nh_commit(root4, "glob-ish names")
    base4 = _na_head(root4)
    _rr_touch(root4, "src/[id].py", "x = 2")
    _rr_touch(root4, "src/i.py", "i = 2")
    _rr_touch(root4, "src/s*.py", "s = 2")
    _rr_touch(root4, "src/sx.py", "sx = 2")
    _rr_touch(root4, _rr_note("A"), "追加")
    _nh_commit(root4, "r")
    rc, out, files = _rr_prepare(root4, f"{base4}..HEAD")
    body = _rr_body(files[0]) if files else ""
    check("⑦檔名含 [、* 的程式檔:diff 只含它自己,萬用字元比對得到的 src/i.py、src/sx.py 只列檔名",
          "b/src/[id].py" in body and "b/src/s*.py" in body and "diff --git a/src/i.py" not in body
          and "diff --git a/src/sx.py" not in body and "只列檔名:src/i.py、src/sx.py" in body, body[:1500])
    # ⑧ 代碼審 r1 通才席 F2:「頂端還在」這一項原本沒人守(拿掉頂端存在的篩選照樣全綠)
    root5, base5 = _rr_repo()
    _rr_touch(root5, "src/a.py")
    _nh_git(root5, "rm", "-q", _rr_note("A"))
    _nh_commit(root5, "code changed, home note removed in range")
    rc, out, files = _rr_prepare(root5, f"{base5}..HEAD")
    rc2, o2, e2 = _rr(root5, "reread-check", "--diff", f"{base5}..HEAD")
    check("⑧程式改了、家筆記同一段範圍裡被刪掉 → 頂端不在,不是候選(prepare 不產檔、check 不列)",
          rc == 0 and not files and "這次沒有要對照的家筆記" in out
          and rc2 == 0 and "這次沒有要對照的家筆記" in o2 and "Systems/A.md" not in o2, out[-400:] + o2[-400:])


def _rr_ref_trunc(d, cap):
    """實驗的平均截斷(逐字抄自 governance/eval/home-check/validate/scripts/vcommon.py 的 truncated_diff 後半),當對照。"""
    import re as _re
    parts = [p for p in _re.split(r"(?m)^(?=diff --git )", d) if p.strip()]
    order = sorted(range(len(parts)), key=lambda i: len(parts[i]))
    out = [None] * len(parts); remaining = cap; left = len(parts)
    for i in order:
        share = remaining // left
        p = parts[i]
        if len(p) <= share:
            out[i] = p
        else:
            cut = p[:share]; cut = cut[:cut.rfind("\n") + 1]
            omitted = p[len(cut):].count("\n")
            out[i] = cut + f"[截斷:本檔 diff 另有 {omitted} 行未列出]\n"
        remaining -= len(out[i]); left -= 1
    return "".join(out)


def t_note_audit_reread_prepare_diff_scope():
    """[S2] diff 放那篇(頂端或起點)about_code 列了而且這次改到的檔(含測試、刪檔、改名新舊路徑)與補進來的測試檔
    (同層、或 tests/<X> 對 src/<專案>/<X>);其他改到的程式檔只列檔名;上下文 3、1、0 依序縮,仍超過照實驗平均截斷。

    翻紅釘:_note_reread_given 只看頂端 about_code → ①的刪檔那項紅;拿掉同層補測試 → ②紅;上下文不試 1 行 → ⑥紅。"""
    print("t_note_audit_reread_prepare_diff_scope")
    m = _load_lumos_inproc()
    root = _nh_repo()
    body20 = lambda t: "\n".join(f"{t}{i} = {i}" for i in range(1, 21)) + "\n"
    for f in ("src/a.py", "src/old.py", "src/gone.py", "src/b.py"):
        _nh_file(root, f, body20(f.split("/")[1][0]))
    for f in ("tests/test_a.py", "src/test_helper.py", "lib/test_z.py"):
        _nh_file(root, f, "def test_x():\n    pass\n")
    _nh_node(root, "A", about=["src/a.py", "tests/test_a.py", "src/old.py", "src/gone.py"], body="A 的第一行")
    _nh_node(root, "B", about=["src/b.py"], body="B 的第一行")
    _nh_commit(root, "init")
    base = _na_head(root)
    _rr_touch(root, "src/a.py")
    _rr_touch(root, "tests/test_a.py", "# 改測試")
    _nh_git(root, "mv", "src/old.py", "src/new.py")
    (root / "src" / "gone.py").unlink()
    _rr_touch(root, "src/test_helper.py", "# 沒有家的同層測試")
    _rr_touch(root, "src/b.py")
    _rr_touch(root, "lib/test_z.py", "# 別處的測試")
    _nh_node(root, "A", about=["src/a.py", "tests/test_a.py", "src/new.py"], body="A 的第一行\n追加")
    _nh_commit(root, "r")
    rc, out, files = _rr_prepare(root, f"{base}..HEAD")
    body = _rr_body(files[0]) if files else ""
    diff = body.split("===== (一) 程式 diff =====\n", 1)[-1].split("\n===== (二)", 1)[0]
    check("①diff 含 about_code 列了而且改到的檔:程式、測試、改名新舊路徑、起點列的刪檔",
          all(s in diff for s in ("b/src/a.py", "b/tests/test_a.py", "rename from src/old.py", "rename to src/new.py",
                                  "a/src/gone.py")), diff[:2000])
    check("②同層沒有家的測試檔補進 diff,並寫進開頭那句", "b/src/test_helper.py" in diff
          and "另加同套件目錄裡沒有家的測試檔(src/test_helper.py)" in body, body[:600])
    check("③別家的程式檔與別處的測試檔不進 diff、只列檔名", "src/b.py" not in diff and "lib/test_z.py" not in diff
          and "只列檔名:lib/test_z.py、src/b.py" in body, body[:600])
    root2 = _nh_repo()
    _nh_file(root2, "src/proj/pay/x.py", "x = 1\n")
    _nh_file(root2, "tests/pay/test_x.py", "def test_x():\n    pass\n")
    _nh_file(root2, "tests/other/test_y.py", "def test_y():\n    pass\n")
    _nh_node(root2, "Pay", about=["src/proj/pay/x.py"], body="Pay 的第一行")
    _nh_commit(root2, "init")
    b2 = _na_head(root2)
    for f in ("src/proj/pay/x.py", "tests/pay/test_x.py", "tests/other/test_y.py"):
        _rr_touch(root2, f, "# 改")
    _rr_touch(root2, _rr_note("Pay"), "追加")
    _nh_commit(root2, "r")
    rc, out, files = _rr_prepare(root2, f"{b2}..HEAD")
    body = _rr_body(files[0]) if files else ""
    check("④repo 根 tests/<X> 對 src/<專案>/<X> 補進來;別的套件只列檔名",
          "b/tests/pay/test_x.py" in body and "diff --git a/tests/other/test_y.py" not in body
          and "只列檔名:tests/other/test_y.py" in body, body[:1200])
    root3 = _nh_repo()
    _nh_file(root3, "src/big.py", "\n".join(f"big{i} = {i}" for i in range(300)) + "\n")
    _nh_file(root3, "src/small.py", "s = 1\n")
    _nh_commit(root3, "init")
    b3 = _na_head(root3)
    (root3 / "src" / "big.py").write_text("\n".join(f"big{i} = {i * 2 if i % 10 == 0 else i}" for i in range(300)) + "\n",
                                          encoding="utf-8")
    (root3 / "src" / "small.py").write_text("s = 2\n", encoding="utf-8")
    _nh_commit(root3, "r")
    t3 = _na_head(root3)
    raws = ["src/big.py", "src/small.py"]

    def gd(u):
        return _nh_git(root3, "diff", *m._NOTE_REREAD_DIFF_ARGS, f"-U{u}", "-M", b3, t3, "--", *raws).stdout
    u3, u1, u0 = gd(3), gd(1), gd(0)
    check("前置:三種上下文的長度嚴格遞減(改動間隔夠大,不會因為併段反而變短)", len(u3) > len(u1) > len(u0) > 0,
          f"{len(u3)} {len(u1)} {len(u0)}")
    got = m._note_reread_diff(root3, b3, t3, raws, cap=len(u3))
    check("⑤沒超過:上下文 3 行、沒截斷", got == (u3, False, len(u3), 3), str(got)[:200])
    got = m._note_reread_diff(root3, b3, t3, raws, cap=len(u1))
    check("⑥3 行超過、1 行沒超過 → 用 1 行,原始字數記 3 行那一版的", got == (u1, True, len(u3), 1), str(got)[:200])
    got = m._note_reread_diff(root3, b3, t3, raws, cap=len(u0))
    check("⑦1 行還超過 → 用 0 行", got == (u0, True, len(u3), 0), str(got)[:200])
    cap = len(u0) // 2
    got = m._note_reread_diff(root3, b3, t3, raws, cap=cap)
    check("⑧0 行仍超過 → 照實驗的平均截斷(逐字相同),小檔整份留著、大檔接截斷註明",
          got == (_rr_ref_trunc(u0, cap), True, len(u3), 0) and "[截斷:本檔 diff 另有" in got[0]
          and gd(0).split("diff --git a/src/small.py", 1)[1] in got[0], str(got)[:300])
    check("⑨沒有要放的檔填「(無)」", m._note_reread_diff(root3, b3, t3, []) == ("(無)", False, 0, 3), "")


def t_note_audit_reread_prepare_prompt_verbatim():
    """[S3] 項目檔的派工詞 = 範本剝掉 SPDX 行與開頭註解、照佔位字表一次掃描填入;材料裡的佔位字樣原樣保留;
    筆記帶照 split('\\n') 切、含開頭欄位、4 格靠右的行號;筆記內容審的派工詞輸出逐字不變。

    翻紅釘:_note_template_fill 改成逐個 str.replace → ②紅;行號改成 enumerate 從 0 起 → ①③紅。"""
    print("t_note_audit_reread_prepare_prompt_verbatim")
    import re as _re
    m = _load_lumos_inproc()
    root, base = _rr_repo()
    _rr_touch(root, "src/a.py", "# 程式裡寫著 {{DIFF}} 與 {{NOTETEXT}}")
    _rr_touch(root, _rr_note("A"), "筆記裡寫著 {{NOTE}} 與 {{TIP}}")
    _rr_touch(root, "src/b.py")
    _nh_commit(root, "r")
    tip = _na_head(root)
    rc, out, files = _rr_prepare(root, f"{base}..{tip}")
    body = _rr_body(files[0]) if files else ""
    tpl = (Path(GRAPHCTL).resolve().parent / "templates" / "note-audit-reread.md").read_text(encoding="utf-8")
    tpl = "".join(ln for ln in tpl.splitlines(keepends=True) if not ln.startswith("# SPDX-"))
    tpl = tpl.split("-->", 1)[1].lstrip("\n") if tpl.lstrip().startswith("<!--") else tpl
    diff = _nh_git(root, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "--src-prefix=a/", "--dst-prefix=b/",
                   "-U3", "-M", base, tip, "--", "src/a.py").stdout
    note = _nh_git(root, "show", f"{tip}:{_rr_note('A')}").stdout
    numbered = "\n".join(f"{i + 1:4d}| {l}" for i, l in enumerate(note.split("\n")))
    table = {"TRUNC": "", "OTHERS": "src/b.py", "DIFF": diff, "NOTE": "Systems/A.md", "TIP": tip, "NOTETEXT": numbered}
    expect = _re.sub(r"\{\{([A-Z_]+)\}\}", lambda mm: table[mm.group(1)], tpl)
    check("①派工詞 = 範本剝掉 SPDX 行與開頭註解、照佔位字表一次掃描填入的結果", rc == 0 and body == expect,
          f"rc={rc}\n{out[-300:]}\n--- 差在:{next((i for i, (x, y) in enumerate(zip(body, expect)) if x != y), None)}")
    check("②材料裡剛好出現的佔位字樣原樣保留(沒被二次替換)",
          "# 程式裡寫著 {{DIFF}} 與 {{NOTETEXT}}" in body and "筆記裡寫著 {{NOTE}} 與 {{TIP}}" in body, "")
    check("③行號照 split('\\n') 切(檔尾換行的空字串也算一行)、含開頭欄位、靠右 4 格",
          "   1| ---" in body and body.endswith(f"{len(note.split(chr(10))):4d}| \n")
          and _rr_meta(files[0]).get("筆記行數") == str(len(note.split("\n"))), body[-200:])
    check("④派工詞沒有剩下的佔位字(材料裡寫的除外)", "{{TRUNC}}" not in body and "{{OTHERS}}" not in body, "")

    def legacy(r):
        """筆記內容審抽共用前的派工詞做法(逐字抄當時的 _note_audit_prompt),當對照。"""
        here = Path(GRAPHCTL).resolve().parent.parent
        t = None
        for cand in (Path(r) / m._NOTE_AUDIT_TEMPLATE, here / m._NOTE_AUDIT_TEMPLATE):
            if cand.is_file():
                t = cand.read_text(encoding="utf-8")
                break
        t = "".join(ln for ln in t.splitlines(keepends=True) if not ln.startswith("# SPDX-"))
        if t.lstrip().startswith("<!--") and "-->" in t:
            t = t.split("-->", 1)[1].lstrip("\n")
        cnt = sorted(m._stack_ext_counts(Path(r)).items(), key=lambda kv: -kv[1])[:5]
        stacks = "主要程式檔副檔名:" + (", ".join(f"{e}×{n}" for e, n in cnt) if cnt else "未偵測到")
        return (t.replace("{{REPO_PATH}}", str(Path(r).resolve())).replace("{{STACK}}", stacks)
                 .replace("{{PROMPT_VERSION}}", str(m._NOTE_AUDIT_PROMPT_VERSION)))
    check("⑤筆記內容審的派工詞輸出逐字不變(改走共用的範本載入與填字)", m._note_audit_prompt(root) == legacy(root), "")


_TAIL2_OLD = "說明付款這段走的是舊閘道的那一句"
_TAIL2_FIX = "(更正:2026-10-02 已換成新閘道)"


def _tail2_repo():
    """第二層的補括號專案:上線點(含推送前掛鉤標記)之後提交一行舊句,當起點版本。回 (根, 起點)。"""
    root, _b = _na_repo()
    _na_body(root, [_TAIL2_OLD, "不動的一行"])
    _nh_commit(root, "old")
    return root, _na_head(root)


def t_note_audit_append_marks():
    """[S31] 第二層送審的行是舊行尾補括號:清單印出舊句與只判句尾兩行、標頭帶尾;沒配對的新行照今天的樣子。"""
    print("t_note_audit_append_marks")
    root, base = _tail2_repo()
    _na_body(root, [_TAIL2_OLD + _TAIL2_FIX, "不動的一行", "另外新寫的一行"])
    _nh_commit(root, "append")
    _rc, _out, files = _na_prepare(root, f"{base}..{_na_head(root)}")
    t = "".join(f.read_text(encoding="utf-8") for f in files)
    check("①舊句與只判句尾兩行", f"舊句(起點版本已有,不在這次判的範圍): {_TAIL2_OLD}\n" in t
          and f"只判這次補在句尾的: {_TAIL2_FIX}\n" in t, t[-800:])
    check("②標頭帶尾", " | 尾 " in t, t[-800:])
    blk = t.split(">>> 另外新寫的一行")[1].split("~~~~")[0] if ">>> 另外新寫的一行" in t else ""
    check("③沒配對的新行照今天的樣子(不印兩行)", ">>> 另外新寫的一行" in t and "只判這次補在句尾的" not in blk, blk)
    root2, base2 = _na_repo()
    p2 = root2 / "docs" / "kg-knowledge" / "Systems" / "C.md"
    p2.write_bytes(("---\r\ntype: system\r\n---\r\n# C\r\n" + _TAIL2_OLD + "\r\n").encode())
    _nh_commit(root2, "crlf")
    base2 = _na_head(root2)
    p2.write_bytes(("---\r\ntype: system\r\n---\r\n# C\r\n" + _TAIL2_OLD + _TAIL2_FIX + "\r\n").encode())
    _nh_commit(root2, "crlf append")
    _rc2, _o2, f2 = _na_prepare(root2, f"{base2}..{_na_head(root2)}")
    t2 = "".join(f.read_bytes().decode("utf-8") for f in f2)
    check("⑤CRLF 筆記:清單的舊句與追加段都照原樣留 CR", f"不在這次判的範圍): {_TAIL2_OLD}\r\n" in t2
          and f"只判這次補在句尾的: {_TAIL2_FIX}\r\n" in t2, t2[-600:])
    check("④版本是目前的派工詞版本", f"派工詞版本: {_load_lumos_inproc()._NOTE_AUDIT_PROMPT_VERSION}\n" in t, "")


def t_note_audit_append_failure():
    """[S27] 配對過程丟例外:第二層照今天整行送審、不失敗。"""
    print("t_note_audit_append_failure")
    m = _load_lumos_inproc()
    root, base = _tail2_repo()
    _na_body(root, [_TAIL2_OLD + _TAIL2_FIX, "不動的一行"])
    _nh_commit(root, "append")
    ok = m._note_audit_items(root, base, _na_head(root), "docs/kg-knowledge")
    check("①前提:不炸時這行會標追加段", ok is not None and any(it.get("appended") for it in ok[0]), ok)
    real = m._ns_append_candidates

    def boom(_raw):
        raise ValueError("x")
    try:
        m._ns_append_candidates = boom
        got = m._note_audit_items(root, base, _na_head(root), "docs/kg-knowledge")
    finally:
        m._ns_append_candidates = real
    items = got[0] if got else []
    check("例外:照整行送審(沒有追加段)、不失敗", got is not None and items and not any(it.get("appended") for it in items), got)


def t_note_audit_append_scope():
    """[S32][S33][S34][S40] 同編號一處補括號、一處整行新寫:都不標;只判尾巴的判定只涵蓋配到同一句舊句的項目;整行判定涵蓋
    帶追加段的;同編號下有尾巴的 CODE 判定時 skip 擋;record 結尾清單跟 check 同一個算法;doctor 不比範圍(CONTEXT 不唸、CODE 照唸);
    判定檔 tail 不是字串整份當壞。"""
    print("t_note_audit_append_scope")
    import json as _j
    m = _load_lumos_inproc()
    # S32
    root, base = _tail2_repo()
    _na_body(root, [_TAIL2_OLD + _TAIL2_FIX, "不動的一行", _TAIL2_OLD + _TAIL2_FIX])
    _nh_commit(root, "dup")
    items = m._note_audit_items(root, base, _na_head(root), "docs/kg-knowledge")[0]
    dup = [it for it in items if it["text"] == _TAIL2_OLD + _TAIL2_FIX]
    check("①S32:同編號兩處一處補括號一處整行新寫:都不標", len(dup) == 2 and len({it["id"] for it in dup}) == 1
          and not any(it.get("appended") for it in dup), dup)
    # S33:涵蓋規則

    def V(rows, kind="判定"):
        return {"kind": kind, "rows": rows}
    sc = m._note_audit_fold_scoped({"a": V([{"id": "X", "class": "CONTEXT", "tail": "h1"}]),
                                    "b": V([{"id": "Y", "class": "CONTEXT"}]),
                                    "c": V([{"id": "Z", "class": "CODE", "tail": "h3"}]),
                                    "d": V([{"id": "Z", "class": "SKIP"}], "略過")})
    cf = m._note_audit_class_for
    check("②S33:尾巴判定涵蓋同一句舊句的項目", cf(sc, {"id": "X", "tail": "h1"}) == "CONTEXT", "")
    check("③S33:尾巴判定不涵蓋整行送審、也不涵蓋配到別句舊句的", cf(sc, {"id": "X"}) is None and cf(sc, {"id": "X", "tail": "h2"}) is None, "")
    check("④S33:整行判定涵蓋帶追加段的項目", cf(sc, {"id": "Y", "tail": "h9"}) == "CONTEXT", "")
    check("⑤S33:不比範圍的那支同編號各範圍取最重", m._note_audit_fold({"c": V([{"id": "Z", "class": "CODE", "tail": "h3"}]),
                                                              "e": V([{"id": "Z", "class": "CONTEXT"}])}).get("Z") == "CODE", "")
    # S33 端到端:尾巴判 CODE 後 skip 擋、尾巴判 CONTEXT 後 check 過、record 結尾不列
    root, base = _tail2_repo()
    _na_body(root, [_TAIL2_OLD + _TAIL2_FIX, "不動的一行"])
    _nh_commit(root, "append")
    rng = f"{base}..{_na_head(root)}"
    rc, out, files = _na_prepare(root, rng)
    rows = _na_rows(files[0])
    rid = next(i for i, t in rows if t == _TAIL2_OLD + _TAIL2_FIX)
    rep = _na_report(Path(tempfile.mkdtemp()) / "r.md", files[0], [(rid, "CODE", "src/a.py:1")])
    rc, out = _na_record(root, rng, files[0], rep)
    vs = [_j.loads(p.read_text(encoding="utf-8")) for p in (root / "governance" / "note-verdicts").glob("*.json")]
    check("⑥record:清單帶尾的那行,判定列寫 tail", any(r.get("id") == rid and r.get("tail") for v in vs for r in v["rows"]), vs)
    rc, out = _na(root, "skip", "--diff", rng, "--note", "測試略過這幾行")
    vs2 = [_j.loads(p.read_text(encoding="utf-8")) for p in (root / "governance" / "note-verdicts").glob("*.json")]
    check("⑦S33:同編號下有尾巴的 CODE 判定,skip 擋、不寫略過", "不能略過" in out
          and not any(v.get("kind") == "略過" and any(r["id"] == rid for r in v["rows"]) for v in vs2), out[-400:])
    for p in (root / "governance" / "note-verdicts").glob("*.json"):
        p.unlink()
    rc, out, files = _na_prepare(root, rng)
    rows = _na_rows(files[0])
    rep = _na_report(Path(tempfile.mkdtemp()) / "r.md", files[0], [(i, "CONTEXT") for i, _t in rows])
    rc, out = _na_record(root, rng, files[0], rep)
    check("⑧S33:record 結尾的還沒涵蓋清單不列尾巴判 CONTEXT 的那行", "還沒被涵蓋" not in out, out[-400:])
    _nh_git(root, "add", "-A")
    _nh_commit(root, "verdicts")
    rc, out = _na(root, "check", "--diff", f"{base}..{_na_head(root)}")
    check("⑨S33:check 認尾巴判定、過", rc == 0, out[-400:])
    # S34:doctor 不比範圍——上線點之後才寫的舊句,doctor 從上線點掃配不到,但判定照算
    _tail_remote(root)
    a_md = (root / "docs" / "kg-knowledge" / "Systems" / "A.md").read_text(encoding="utf-8").split("\n")
    where = "A.md:%d" % next(i for i, x in enumerate(a_md, 1) if x == _TAIL2_OLD + _TAIL2_FIX)
    lines = m._note_audit_doctor_lines(root, root / "docs" / "kg-knowledge")
    check("⑩S34:尾巴判 CONTEXT,doctor 起點配不到也算涵蓋、不唸那一行",
          not any("沒被筆記內容審涵蓋" in x and where in x for x in lines), (where, lines))
    for p in (root / "governance" / "note-verdicts").glob("*.json"):
        d = _j.loads(p.read_text(encoding="utf-8"))
        for r in d["rows"]:
            if r["id"] == rid:
                r["class"], r["evidence"] = "CODE", "src/a.py:1"
        p.write_text(_j.dumps(d, ensure_ascii=False), encoding="utf-8")
    _nh_git(root, "add", "-A")
    _nh_commit(root, "make code")
    _nh_git(root, "push", "-q", "origin", "main")
    lines = m._note_audit_doctor_lines(root, root / "docs" / "kg-knowledge")
    check("⑪S34:尾巴判 CODE,doctor 照唸那一行", any("沒被筆記內容審涵蓋" in x and where in x for x in lines), (where, lines))
    # S40
    bad = {"kind": "判定", "rows": [{"id": "X", "class": "CONTEXT", "tail": 123}]}
    check("⑫S40:tail 不是 16 碼十六進位(數字、空字串、亂字),整份判定檔當壞", m._note_audit_parse_verdict(_j.dumps(bad)) is None
          and m._note_audit_parse_verdict(_j.dumps({"kind": "判定", "rows": [{"id": "X", "class": "CONTEXT", "tail": ""}]})) is None
          and m._note_audit_parse_verdict(_j.dumps({"kind": "判定", "rows": [{"id": "X", "class": "CONTEXT", "tail": "ab"}]})) is None
          and m._note_audit_parse_verdict(_j.dumps({"kind": "判定", "rows": [{"id": "X", "class": "CONTEXT", "tail": "0123456789abcdef"}]})) is not None, "")


def t_note_audit_append_scope_more():
    """代碼審 r1:同編號兩處配到不同的舊句都不標;申訴不分範圍換掉同編號的尾巴判定;範圍配不到時 check 印「只判過句尾」、
    skip 能略過(跟 check 同一個算法);規則名分組表的每個名字都真的出現在產生它的函式裡(漂移守衛)。"""
    print("t_note_audit_append_scope_more")
    import inspect
    m = _load_lumos_inproc()

    class P:
        failed, error = False, None

        def __init__(self, t):
            self.t = t

        def table(self):
            return self.t
    items = [{"id": "X", "path": "a.md", "line": 1, "text": "舊句(甲)(乙)", "done": False},
             {"id": "X", "path": "a.md", "line": 5, "text": "舊句(甲)(乙)", "done": False}]
    m._note_audit_mark_appended(items, P({"a.md": {1: "舊句", 5: "舊句(甲)"}}))
    check("①S32:同編號兩處配到不同的舊句:都不標", not any(it.get("tail") for it in items), items)
    sc = m._note_audit_fold_scoped({"v1.json": {"kind": "判定", "rows": [{"id": "X", "class": "CONTEXT", "tail": "0123456789abcdef"}]},
                                    "a1.json": {"kind": "申訴", "disputes": "v1.json", "rows": [{"id": "X", "class": "CODE"}]}})
    check("②整行申訴(不帶句尾)換掉同編號的尾巴判定", m._note_audit_class_for(sc, {"id": "X", "tail": "0123456789abcdef"}) == "CODE", sc)
    src = inspect.getsource(m._ns_check_line)
    check("③可扣規則表的每個名字都出現在產生它的函式裡(改名時表會漏)", all(f'"{r}"' in src for r in m._NS_FRAG_KEY_RULES),
          [r for r in m._NS_FRAG_KEY_RULES if f'"{r}"' not in src])
    # 範圍配不到時:check 印只判過句尾、skip 能略過
    root, base = _tail2_repo()
    _na_body(root, [_TAIL2_OLD + _TAIL2_FIX, "不動的一行"])
    _nh_commit(root, "append")
    rng = f"{base}..{_na_head(root)}"
    _rc, _out, files = _na_prepare(root, rng)
    rows = _na_rows(files[0])
    rep = _na_report(Path(tempfile.mkdtemp()) / "r.md", files[0], [(i, "CONTEXT") for i, _t in rows])
    _na_record(root, rng, files[0], rep)
    _nh_git(root, "add", "-A")
    _nh_commit(root, "verdicts")
    wide = f"{_EMPTY_TREE_SHA_T}..{_na_head(root)}"
    rc, out = _na(root, "check", "--diff", wide)
    check("④範圍配不到:check 擋並印「只判過句尾」", rc == 1 and "只判過句尾" in out, out[-500:])
    rc, out = _na(root, "skip", "--diff", wide, "--note", "測試範圍配不到時略過")
    _nh_git(root, "add", "-A")
    _nh_commit(root, "skip")
    rc2, out2 = _na(root, "check", "--diff", f"{_EMPTY_TREE_SHA_T}..{_na_head(root)}")
    check("⑤skip 能略過那幾行(跟 check 同一個算法),之後 check 過", rc2 == 0, (out[-300:], out2[-300:]))


def t_note_audit_dispute_scope():
    """[S50] 代碼審 r2 正確性席、資安席:整行的申訴換掉同編號的每一種範圍;只判句尾的申訴只換同一個句尾的判定,
    不會把同編號的整行 CODE 蓋成 CONTEXT;同一句尾整行與句尾申訴都有就取最重。顯示用語分「沒判過/只判過句尾/判過的是別的句尾」。"""
    print("t_note_audit_dispute_scope")
    m = _load_lumos_inproc()
    h1, h2 = "0123456789abcdef", "fedcba9876543210"
    def V(rows):
        return {"kind": "判定", "rows": rows}

    def A(rows):
        return {"kind": "申訴", "disputes": "v1.json", "rows": rows}
    cf = m._note_audit_class_for
    sc = m._note_audit_fold_scoped({"v1.json": V([{"id": "X", "class": "CODE"}, {"id": "X", "class": "CODE", "tail": h1}]),
                                    "a1.json": A([{"id": "X", "class": "CONTEXT", "tail": h1}])})
    check("①句尾申訴不蓋整行 CODE", cf(sc, {"id": "X"}) == "CODE", sc)
    check("②句尾申訴換掉同一個句尾的判定,但整行判定仍涵蓋它、取最重", sc[0].get(("X", h1)) == "CONTEXT"
          and cf(sc, {"id": "X", "tail": h1}) == "CODE", sc)
    sc = m._note_audit_fold_scoped({"v1.json": V([{"id": "X", "class": "CODE", "tail": h1}, {"id": "X", "class": "CODE", "tail": h2}]),
                                    "a1.json": A([{"id": "X", "class": "CONTEXT", "tail": h1}])})
    check("③句尾申訴只換同一個句尾:別的句尾不動", sc[0].get(("X", h1)) == "CONTEXT" and sc[0].get(("X", h2)) == "CODE", sc)
    sc = m._note_audit_fold_scoped({"v1.json": V([{"id": "X", "class": "CODE"}, {"id": "X", "class": "CODE", "tail": h1}]),
                                    "a1.json": A([{"id": "X", "class": "CONTEXT"}])})
    check("④整行申訴換掉每一種範圍", sc[0].get(("X", None)) == "CONTEXT" and sc[0].get(("X", h1)) == "CONTEXT", sc)
    sc = m._note_audit_fold_scoped({"v1.json": V([{"id": "X", "class": "CONTEXT", "tail": h1}]),
                                    "a1.json": A([{"id": "X", "class": "CONTEXT"}]),
                                    "a2.json": A([{"id": "X", "class": "MIXED", "tail": h1}])})
    check("⑤同一句尾整行與句尾申訴都有:取最重", sc[0].get(("X", h1)) == "MIXED", sc)
    sc = m._note_audit_fold_scoped({"v1.json": V([{"id": "X", "class": "CONTEXT", "tail": h1}])})
    sh = m._note_audit_show_class
    check("⑥顯示:沒判過/只判過句尾/判過的是別的句尾", sh(sc, {"id": "Y"}) == "沒判過" and sh(sc, {"id": "X"}) == "只判過句尾,這次整行送審"
          and sh(sc, {"id": "X", "tail": h2}) == "判過的是別的句尾" and sh(sc, {"id": "X", "tail": h1}) == "CONTEXT", "")


def t_note_audit_judge_template_pinned():
    """[S37] 判定者派工詞範本的內容雜湊與 _NOTE_AUDIT_PROMPT_VERSION 一起釘住:範本改了而版本常數沒改 → 這條紅。
    改範本的人要升版號、照 Systems/筆記內容審 的 RULE 重跑判定者驗收、結果記進計劃,再把這裡的雜湊與版本一起改
    (照 t_note_audit_reread_template_pinned;Projects/舊行尾追加不算新寫_計劃〈做法〉4)。"""
    print("t_note_audit_judge_template_pinned")
    import hashlib
    m = _load_lumos_inproc()
    p = Path(GRAPHCTL).resolve().parent / "templates" / "note-audit-judge.md"
    h = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() if p.is_file() else None
    check("範本雜湊與版本常數一起釘住(改範本要升版、重跑判定者驗收再改這裡)",
          (m._NOTE_AUDIT_PROMPT_VERSION, h) == (2, "416758fba6195791098cdacebcdebe61185aede608541608d6b376aad551125e"),
          f"版本 {m._NOTE_AUDIT_PROMPT_VERSION}、雜湊 {h}")

def t_note_audit_reread_template_pinned():
    """[S4] 範本內容雜湊與版本常數一起釘住:範本改了而 _NOTE_REREAD_PROMPT_VERSION 沒改 → 這條紅。
    改範本的人要升版號、照計劃 S10 重跑、結果記進計劃,再把這裡的雜湊與版本一起改。"""
    print("t_note_audit_reread_template_pinned")
    import hashlib
    m = _load_lumos_inproc()
    p = Path(GRAPHCTL).resolve().parent / "templates" / "note-audit-reread.md"
    h = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() if p.is_file() else None
    check("範本雜湊與版本常數一起釘住(改範本要升版、照 S10 重跑再改這裡)",
          (m._NOTE_REREAD_PROMPT_VERSION, h) == (1, "079c09fb31831ed47cb0e1898af9928209975524d01d7273c8886ba0863c0260"), f"版本 {m._NOTE_REREAD_PROMPT_VERSION}、雜湊 {h}")


def t_note_audit_reread_record_intake():
    """[S5] reread-record:沒有或解析不了 json 區塊、頂層不是清單、範本版本不符、報告不是 UTF-8 → 整份拒收 rc2;
    最後一段沒收尾退回前一段完整的;來源錨點(含 prepared 對材料指紋)不符照收、標 provenance_ok: false;
    逐項丟掉不是物件、行號不是整數(含布林、字串)或超出筆記行數的並印原因,重複行號只留第一次;
    寫成 governance/reread-verdicts/<對照指紋>-…json,那一行全文從項目檔頭的 blob 讀;記 recorded、印提交指令。

    翻紅釘:行號檢查拿掉 isinstance(ln, bool) → ③的布林那項紅;全文改讀工作目錄 → ⑤紅。"""
    print("t_note_audit_reread_record_intake")
    import json as _j, re as _re
    root, base = _rr_repo()
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "A 追加的一行")
    _nh_commit(root, "r")
    tip = _na_head(root)
    rc, out, files = _rr_prepare(root, f"{base}..{tip}")
    item = files[0]
    meta = _rr_meta(item)
    n = int(meta["筆記行數"])
    l1, l2 = _rr_line_no(root, tip, _rr_note("A"), "A 的第一行"), _rr_line_no(root, tip, _rr_note("A"), "A 追加的一行")
    l3 = l1 - 1
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rr-rep-"))

    def rec(rp, it=item):
        return _rr(root, "reread-record", "--prepared", str(it), "--report", str(rp))

    def clear():
        for f in _rr_records(root):
            f.unlink()
    bad = tmp / "bad.md"
    for label, txt in (("沒有 json 區塊", "seat: x\n沒有區塊\n"), ("json 解析不了", "```json\n[{\"line\": 1,\n```\n"),
                       ("頂層不是清單", "```json\n{\"line\": 1}\n```\n"), ("只有一段沒收尾的", "```json\n[{\"line\": 1}]\n")):
        bad.write_text(txt, encoding="utf-8")
        rc, o, e = rec(bad)
        check(f"①{label} → 整份拒收 rc2、不寫紀錄", rc == 2 and not _rr_records(root), o + e)
    bad.write_bytes(b"\xff\xfe\x00")
    rc, o, e = rec(bad)
    check("①報告不是 UTF-8 → rc2", rc == 2 and not _rr_records(root), o + e)
    it2 = tmp / "item-v99.md"
    it2.write_text(item.read_text(encoding="utf-8").replace("範本版本: 1\n", "範本版本: 99\n", 1), encoding="utf-8")
    rc, o, e = rec(_rr_report(tmp / "ok.md", item, []), it=it2)
    check("①項目檔頭的範本版本跟程式不同 → rc2(範本改了要重新 prepare)", rc == 2 and not _rr_records(root), o + e)
    bad.write_text(f"```json\n[{{\"line\": {l1}, \"quote\": \"q\", \"why\": \"w\"}}]\n```\n再想想\n```JSON\n[{{\"line\": {l2}",
                   encoding="utf-8")
    rc, o, e = rec(bad)
    docs = [_j.loads(f.read_text(encoding="utf-8")) for f in _rr_records(root)]
    check("②最後一段沒收尾(輸出被截斷)→ 退回前一段完整的", rc == 0 and len(docs) == 1 and [r["line"] for r in docs[0]["rows"]] == [l1],
          o + e)
    clear()
    (root / _rr_note("A")).write_text((root / _rr_note("A")).read_text(encoding="utf-8").replace("A 的第一行", "作者已經改掉"),
                                      encoding="utf-8")
    items = ["不是物件", {"line": str(l1)}, {"line": True}, {"line": 0}, {"line": n + 1},
             {"line": l1, "quote": "\x1b[31m紅字", "why": 123}, {"line": l1, "quote": "重複的"}, {"line": l2},
             {"line": l3, "quote": "長" * 600, "why": None}]
    rp = _rr_report(tmp / "r.md", item, items, extra_head=("model-actual: claude-sonnet-實際",))
    rc, o, e = rec(rp)
    recs = _rr_records(root)
    doc = _j.loads(recs[0].read_text(encoding="utf-8")) if recs else {}
    rows = {r["line"]: r for r in doc.get("rows", [])}
    check("③逐項:不是物件、字串行號、布林行號、0、超出行數各丟掉並印原因;重複行號只留第一次",
          rc == 0 and sorted(rows) == sorted({l1, l2, l3}) and o.count("沒收:") == 6 and o.count("不是整數") == 2
          and rows[l1]["quote"] == "\x1b[31m紅字", o + e)
    check("④quote/why 缺了當空字串、不是字串轉成字串、各截到 500 字;印到終端的過 _esc_clean(沒有控制字元)",
          rows[l2]["quote"] == "" and rows[l2]["why"] == "" and rows[l1]["why"] == "123" and rows[l3]["why"] == "None"
          and len(rows[l3]["quote"]) == 500 and "\x1b" not in o, str(rows)[:400])
    check("⑤那一行全文從項目檔頭的 blob 讀(作者已經改了工作目錄也照當時那版)", rows[l1].get("text") == "A 的第一行", str(rows.get(l1)))
    check("⑥紀錄檔名 = <對照指紋>-<UTC 時間>-<32 位亂數>.json,內容帶來源四行、model-actual、兩個指紋、範圍終點",
          len(recs) == 1 and _re.fullmatch(meta["對照指紋"] + r"-\d{8}T\d{6}Z-[0-9a-f]{32}\.json", recs[0].name)
          and doc.get("provenance_ok") is True and doc.get("model-actual") == "claude-sonnet-實際"
          and doc.get("contrast_fp") == meta["對照指紋"] and doc.get("material_fp") == meta["材料指紋"] and doc.get("tip") == tip
          and doc.get("seat") == "r1" and doc.get("note") == _rr_note("A"), str(doc)[:400])
    ev = [x for x in _ns_gov(root) if x.get("gate") == "note-reread"]
    check("⑦記 recorded(帶筆記路徑)、印提交指令(git add 列這次寫的那一份,舊句兩道轉擋 [S24])",
          ev and ev[-1].get("kind") == "recorded" and _rr_note("A") in str(ev[-1])
          and f"git add governance/reread-verdicts/{recs[0].name} && git commit" in o, str(ev)[-300:] + o[-300:])
    for label, kw in (("prepared 不是材料指紋", {"prepared": "0" * 16}), ("provider 跟編排者不同", {"provider": "codex"}),
                      ("缺開頭四行", {"head": False})):
        clear()
        rc, o, e = rec(_rr_report(tmp / "p.md", item, [{"line": l2, "quote": "q", "why": "w"}], **kw))
        recs = _rr_records(root)
        d = _j.loads(recs[0].read_text(encoding="utf-8")) if recs else {}
        check(f"⑧來源錨點不符({label})→ 照收、標 provenance_ok: false、印一行提醒",
              rc == 0 and d.get("provenance_ok") is False and [r["line"] for r in d.get("rows", [])] == [l2] and "提醒" in o, o + e)


def t_note_audit_reread_check_reminds():
    """[S6] reread-check:候選沒有同對照指紋的已提交紀錄 → 列出、印帶同一組參數的指令、記 reminded;頂端沒有紀錄資料夾照樣列;
    紀錄只在工作目錄沒提交不算;全對照過記 covered、沒候選記 none;record 後照判定改了筆記再跑也不再列;
    合過主線的歷史上,手動不帶推送參數 prepare、record、提交之後,帶推送參數的 check 不再列那篇。

    翻紅釘:對照指紋把筆記 blob 算進去 → ⑤紅;★v1(_note_reread_contrast_fp,沒有遠端主線時用的頂端 blob 指紋)仍不准含範圍或 diff★:
    把範圍或 diff 算進 v1 → ⑩紅;★v2(有遠端主線時用的改動指紋)只准用分岔點、不准用範圍起點★(Projects/回頭重讀指紋不因主線前進失效_計劃
    〈做法〉3:分岔點跟推送參數無關,手動 prepare 與推送前 check 才對得上)→ 把 v2 的分岔點換成範圍起點 → ⑧紅。
    2026-10-14 前這裡釘的是「整個對照指紋不含範圍與 diff」,v2 上線後改成上面兩條——別把 v2 修回不含 diff。"""
    print("t_note_audit_reread_check_reminds")
    import subprocess as sp
    root, base = _rr_repo()
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "A 追加的一行")
    _nh_commit(root, "r")
    rng = f"{base}..{_na_head(root)}"
    n0 = _ns_gov(root)
    rc, o, e = _rr(root, "reread-check", "--diff", rng)
    check("①頂端沒有紀錄資料夾:照樣列出那篇、印帶同一組參數的指令、記 reminded、回 0、只走標準輸出、最後一行是不擋那句",
          rc == 0 and e == "" and "Systems/A.md" in o and f"reread-prepare --diff {rng} --orchestrator <claude 或 codex>" in o
          and _rr_kinds(_gov_since(_ns_gov(root), n0)) == ["reminded"] and o.strip().splitlines()[-1] == "這只是提醒、不擋,忽略照推也可以",
          f"rc={rc}\n{o}\n{e}")
    rc, o, e = _rr(root, "reread-check", "--diff", rng, "--push-remote", "origin", "--pushed-ref", "refs/heads/feat")
    check("②帶推送參數時,印的指令原樣帶 --push-remote 與 --pushed-ref",
          rc == 0 and f"reread-prepare --diff {rng} --push-remote origin --pushed-ref refs/heads/feat --orchestrator" in o, o + e)
    rc, out, files = _rr_prepare(root, rng)
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rr-rep-"))
    _rr(root, "reread-record", "--prepared", str(files[0]), "--report", str(_rr_report(tmp / "r.md", files[0], [])))
    rc, o, e = _rr(root, "reread-check", "--diff", rng)
    check("③紀錄只在工作目錄、沒提交 → 不算,照列並講還沒提交", rc == 0 and "Systems/A.md" in o and "還沒提交" in o, o + e)
    _nh_commit(root, "records")
    n0 = _ns_gov(root)
    rc, o, e = _rr(root, "reread-check", "--diff", f"{base}..HEAD")
    check("④紀錄提交進被推的頂端 → 全對照過、記 covered", rc == 0 and "都對照過" in o and "Systems/A.md" not in o
          and _rr_kinds(_gov_since(_ns_gov(root), n0)) == ["covered"], o + e)
    _rr_touch(root, _rr_note("A"), "照判定改了筆記")
    _nh_commit(root, "fix note per verdict")
    rc, o, e = _rr(root, "reread-check", "--diff", f"{base}..HEAD")
    check("⑤record 之後照判定改了筆記(同一次推送)→ 不再列(對照指紋只看程式那一半)", rc == 0 and "都對照過" in o, o + e)
    _rr_touch(root, "src/a.py", "程式又改了")
    _nh_commit(root, "code again")
    rc, o, e = _rr(root, "reread-check", "--diff", f"{base}..HEAD")
    check("⑥對照組:程式又改了 → 對照指紋變了,照列", rc == 0 and "Systems/A.md" in o and "還沒對照" in o, o + e)
    b6 = _na_head(root)
    _rr_touch(root, "src/c.py")
    _nh_commit(root, "c only")
    n0 = _ns_gov(root)
    rc, o, e = _rr(root, "reread-check", "--diff", f"{b6}..HEAD")
    check("⑦沒候選 → 印一句、記 none", rc == 0 and "這次沒有要對照的家筆記" in o and _rr_kinds(_gov_since(_ns_gov(root), n0)) == ["none"], o + e)
    bare = Path(tempfile.mkdtemp(prefix="gctl-rr-bare-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    r2, _b = _rr_repo()
    _nh_git(r2, "branch", "-M", "main")
    _nh_git(r2, "remote", "add", "origin", str(bare))
    _nh_git(r2, "push", "-q", "-u", "origin", "main")
    _nh_git(r2, "checkout", "-qb", "feat")
    _rr_touch(r2, "src/a.py")
    _rr_touch(r2, _rr_note("A"), "分支上追加")
    _nh_commit(r2, "feat 1")
    c1 = _na_head(r2)
    _nh_git(r2, "push", "-q", "-u", "origin", "feat")
    _nh_git(r2, "checkout", "-q", "main")
    _rr_touch(r2, "src/b.py")
    _rr_touch(r2, _rr_note("B"), "主線上追加")
    _nh_commit(r2, "main 1")
    _nh_git(r2, "push", "-q", "origin", "main")
    _nh_git(r2, "checkout", "-q", "feat")
    _nh_git(r2, "merge", "-q", "--no-edit", "--no-ff", "main")
    _rr_touch(r2, "src/a.py", "合過主線之後再改")
    _rr_touch(r2, _rr_note("A"), "合過主線之後追加")
    _nh_commit(r2, "feat 2")
    rc, out, files = _rr_prepare(r2, f"{c1}..HEAD")
    for k, f in enumerate(files):
        _rr(r2, "reread-record", "--prepared", str(f), "--report", str(_rr_report(tmp / f"m{k}.md", f, [])))
    _nh_commit(r2, "records")
    rc, o, e = _rr(r2, "reread-check", "--diff", f"{c1}..HEAD", "--push-remote", "origin", "--pushed-ref", "refs/heads/feat")
    check("⑧合過主線:手動不帶推送參數 prepare→record→提交之後,帶推送參數的 check 不再列那篇(起點算法不同也對得上;用的是 v2)",
          len(files) >= 1 and rc == 0 and "Systems/A.md" not in o and "都對照過" in o
          and any(x.get("covered_by", {}).get("v2") for x in _ns_gov(r2) if x.get("gate") == "note-reread" and x.get("kind") == "covered"),
          f"{out[-300:]}\n{o}\n{e}")
    # ⑩ v1 不含範圍與 diff:沒有遠端主線(走 v1),手動只給最後一個提交 prepare 記下,check 用整段範圍(diff 不同)照樣認得
    r5, b5 = _rr_repo()
    _rr_touch(r5, "src/a.py", "第一次")
    _nh_commit(r5, "a 1")
    _rr_touch(r5, "src/a.py", "第二次")
    _rr_touch(r5, _rr_note("A"), "A 追加")
    _nh_commit(r5, "a 2")
    rc, out, files = _rr_prepare(r5, "HEAD~1..HEAD")
    for k, f in enumerate(files):
        _rr(r5, "reread-record", "--prepared", str(f), "--report", str(_rr_report(tmp / f"v1-{k}.md", f, [])))
    _nh_commit(r5, "records")
    rc, o, e = _rr(r5, "reread-check", "--diff", f"{b5}..HEAD")
    check("⑩v1:只給最後一個提交記下的紀錄,check 用整段範圍(範圍與 diff 都不同)照樣認得", len(files) == 1 and rc == 0
          and "都對照過" in o and "Systems/A.md" not in o, f"{out[-300:]}\n{o}\n{e}")
    # ⑨ 代碼審 r1 正確性席 F1:prepare 也要略過已對照的(照 check 印的指令貼,不該把已對照的再派一次)
    r3, b3 = _rr_repo()
    for f in ("src/a.py", "src/b.py"):
        _rr_touch(r3, f)
    _rr_touch(r3, _rr_note("A"), "A 追加")
    _rr_touch(r3, _rr_note("B"), "B 追加")
    _nh_commit(r3, "a and b")
    rng3 = f"{b3}..HEAD"          # 紀錄要提交進被推的頂端才算,所以後面兩次都帶到最新的 HEAD
    rc, out, files = _rr_prepare(r3, rng3)
    first = {_rr_meta(f)["筆記路徑"]: f for f in files}
    if _rr_note("A") in first:
        _rr(r3, "reread-record", "--prepared", str(first[_rr_note("A")]),
            "--report", str(_rr_report(tmp / "a3.md", first[_rr_note("A")], [])))
    _nh_commit(r3, "record A")
    rc, out, files = _rr_prepare(r3, rng3)
    check("⑨已提交同對照指紋紀錄的那篇 prepare 略過並講一句,只產還沒對照的",
          sorted(first) == [_rr_note("A"), _rr_note("B")] and rc == 0
          and [_rr_meta(f)["筆記路徑"] for f in files] == [_rr_note("B")] and "已對照 1 篇" in out and "--all" in out, out[-600:])
    rc, out, files = _rr_prepare(r3, rng3, "--all")
    check("⑨加 --all 照舊全產", rc == 0 and sorted(_rr_meta(f)["筆記路徑"] for f in files) == [_rr_note("A"), _rr_note("B")],
          out[-600:])
    root4, b4 = _rr_repo()
    _rr_touch(root4, "src/a.py")
    _rr_touch(root4, _rr_note("A"), "A 追加")
    _nh_commit(root4, "a")
    rc, out, files = _rr_prepare(root4, f"{b4}..HEAD")
    _rr(root4, "reread-record", "--prepared", str(files[0]), "--report", str(_rr_report(tmp / "a4.md", files[0], [])))
    _nh_commit(root4, "record")
    wd4 = root4 / ".lumos" / "note-audit"
    before = sorted(p.name for p in wd4.glob("*.md")) if wd4.is_dir() else []
    rc, out, files = _rr_prepare(root4, f"{b4}..HEAD")
    check("⑨全部都對照過:印一句、rc0、不產新檔",
          rc == 0 and not files and "都對照過" in out
          and (sorted(p.name for p in wd4.glob("*.md")) if wd4.is_dir() else []) == before, out[-400:])


def t_note_audit_reread_check_never_blocks():
    """[S7] ★不帶 --gate 時★(CI、手動;帶 --gate 的回傳碼見 t_reread_block_undecidable,Projects/舊句兩道轉擋_計劃取代原本的
    「任何情況都回 0」)reread-check 在範圍格式錯、終點找不到、推送參數只給一個、起點算不出、淺層 clone、沒有圖譜、git 失敗、超過 30 秒、
    丟出沒預料的例外時:印「這次沒提醒:<原因>」、閘 note-reread 恰好一筆 skipped、回 0、不寫任何事件到閘 note-audit;
    刪除分支記 none(〈做法〉4:「這次沒有新東西」);Ctrl-C(KeyboardInterrupt)不吞;紀錄資料夾裡的 .tmp-wlf 殘檔不算已對照。

    翻紅釘:最外層改接 BaseException → ⑪紅;_note_audit_resolve 不帶 reasons 照舊印與記帳 → ⑤多一筆、紅。"""
    print("t_note_audit_reread_check_never_blocks")
    import contextlib, io, subprocess as sp
    m = _load_lumos_inproc()
    root, base = _rr_repo()
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "A 追加的一行")
    _nh_commit(root, "r")
    tip = _na_head(root)
    rng = f"{base}..{tip}"

    def judge(label, r, rc, o, e, n0, want="skipped", word="這次沒提醒:"):
        new = _gov_since(_ns_gov(r), n0)
        check(f"{label}:印「{word}」、回 0、只走標準輸出、閘 note-reread 恰好一筆 {want}、不寫 note-audit",
              rc == 0 and word in o and e == "" and _rr_kinds(new) == [want]
              and not any(x.get("gate") == "note-audit" for x in new), f"rc={rc}\n{o}\n{e}\n{new}")

    def sub(label, *args, r=root, want="skipped", word="這次沒提醒:"):
        n0 = _ns_gov(r)
        rc, o, e = _rr(r, "reread-check", *args)
        judge(label, r, rc, o, e, n0, want, word)

    def inproc(label, patch, want="skipped", word="這次沒提醒:", **kw):
        g = m.cmd_note_audit_reread_check.__globals__
        saved = {k: g[k] for k in patch}
        n0 = _ns_gov(root)
        so, se = io.StringIO(), io.StringIO()
        try:
            g.update(patch)
            with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
                rc = m.cmd_note_audit_reread_check(repo=str(root), diff_range=kw.pop("diff", rng), **kw)
        finally:
            g.update(saved)
        judge(label, root, rc, so.getvalue(), se.getvalue(), n0, want, word)
        return so.getvalue()
    sub("①範圍格式錯", "--diff", "abc")
    sub("②終點找不到", "--diff", f"{base}..{'1' * 40}")
    sub("③推送參數只給一個", "--diff", rng, "--push-remote", "origin")
    sub("④刪除分支 → 記 none(這次沒有新東西)", "--diff", f"{base}..{'0' * 40}", want="none", word="這次沒有新東西")
    inproc("⑤起點算不出(_PUSH_START_UNKNOWN)", {"_push_range_start": lambda *a, **k: (m._PUSH_START_UNKNOWN, "測試造的查詢失敗")},
           push_remote="origin", pushed_ref="refs/heads/x")
    shallow = Path(tempfile.mkdtemp(prefix="gctl-rr-shallow-")) / "s"
    sp.run(["git", "clone", "-q", "--depth", "1", f"file://{root}", str(shallow)], capture_output=True)
    sub("⑥淺層 clone", "--diff", f"{tip}..{tip}", r=shallow)
    nov = _nh_repo()
    import shutil as _sh
    _sh.rmtree(nov / "docs" / "kg-knowledge")
    _nh_file(nov, "docs/README.md", "# 沒有圖譜\n")
    _nh_file(nov, "src/a.py", "x = 1\n")
    _nh_commit(nov, "no vault")
    sub("⑦沒有圖譜", "--diff", f"{m._EMPTY_TREE_SHA}..HEAD", r=nov)
    o = inproc("⑧git 失敗", {"_ns_git": lambda *a, **k: None})
    check("⑧原因寫 git 失敗", "git 失敗" in o, o)
    o = inproc("⑨超過時間上限", {"_NOTE_REREAD_BUDGET_SEC": -1})
    check("⑨原因寫逾時", "逾時" in o, o)

    def boom(*a, **k):
        raise RuntimeError("測試造的例外")
    o = inproc("⑩沒預料到的例外", {"_nodehome_side": boom})
    check("⑩原因寫出例外種類", "RuntimeError" in o, o)

    def ctrl_c(*a, **k):
        raise KeyboardInterrupt()
    g = m.cmd_note_audit_reread_check.__globals__
    saved = g["_nodehome_side"]
    hit = False
    try:
        g["_nodehome_side"] = ctrl_c
        with contextlib.redirect_stdout(io.StringIO()):
            m.cmd_note_audit_reread_check(repo=str(root), diff_range=rng)
    except KeyboardInterrupt:
        hit = True
    finally:
        g["_nodehome_side"] = saved
    check("⑪Ctrl-C 不吞(最外層只接 Exception)", hit, "")
    about = [f"src/a.py"]
    oids = {}
    m._nodehome_list(root, tip, oids=oids)
    fp = m._note_reread_contrast_fp(_rr_note("A"), about, oids)
    _nh_file(root, f"governance/reread-verdicts/{fp}-20260930T000000Z-{'1' * 32}.json.123-abcd1234.tmp-wlf", "{}\n")
    _nh_commit(root, "leftover tmp")
    rc, o, e = _rr(root, "reread-check", "--diff", f"{base}..HEAD")
    check("⑫紀錄資料夾裡的 .tmp-wlf 殘檔不算已對照", rc == 0 and "Systems/A.md" in o and fp in o, o + e)
    # ⑬ 代碼審 r1 通才席 F1:「頂端已在主線」記 none 原本沒人守(改成 skipped 照樣全綠)
    bare = Path(tempfile.mkdtemp(prefix="gctl-rr-bare-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    r2, _b2 = _rr_repo()
    _rr_touch(r2, "src/a.py")
    _rr_touch(r2, _rr_note("A"), "主線上追加")
    _nh_commit(r2, "on main")
    _nh_git(r2, "branch", "-M", "main")
    _nh_git(r2, "remote", "add", "origin", str(bare))
    _nh_git(r2, "push", "-q", "-u", "origin", "main")
    sub("⑬新分支首推、頂端已在主線 → 記 none(這次沒有新東西)", "--diff", f"{'0' * 40}..{_na_head(r2)}", r=r2,
        want="none", word="這次沒有新東西")


def t_note_audit_reread_verdicts_bookkeeping():
    """[S8] governance/reread-verdicts/ 在簿記豁免裡:只新增紀錄檔的提交不讓代碼審留痕失效、不算小改動閘的改動量、
    不抬風險分級、推送前測試範圍照純文件;放在別的 governance 夾的同一個檔(對照組)會讓留痕失效。"""
    print("t_note_audit_reread_verdicts_bookkeeping")
    import json as _j, subprocess as sp
    m = _load_lumos_inproc()
    check("①在簿記目錄清單裡", "governance/reread-verdicts/" in m._BOOKKEEPING_DIRS, str(m._BOOKKEEPING_DIRS))
    root, base = _na_repo()
    risky = '{"version":1,"rows":[{"line":1,"quote":"subprocess.run(password) UPDATE users SET a=1; os.system(x); eval(y)"}]}\n'
    name = "0" * 16 + "-20260930T000000Z-" + "2" * 32 + ".json"
    _nh_file(root, f"governance/reread-verdicts/{name}", risky)
    _nh_commit(root, "record only")
    tip = _na_head(root)
    files, _why = m._sc_changed_files(root, f"{base}..{tip}", _NA_VAULT)
    check("②小改動閘的改動量不算紀錄檔", files is not None and not any("reread-verdicts" in f[0] for f in files), str(files))
    r = sp.run([sys.executable, GRAPHCTL, "pitfalls", "--diff", f"{base}..{tip}", "--json"], capture_output=True, text=True, cwd=str(root))
    try:
        pj = _j.loads(r.stdout)
    except ValueError:
        pj = {}
    check("③不被風險型樣掃描、不抬風險分級", pj.get("tier") == "light" and not pj.get("claims"), r.stdout[-300:] + r.stderr[-300:])
    ok, why = m._codeloop_record_valid(root, base, tip)
    check("④只新增紀錄檔不讓代碼審留痕失效", ok, why)
    got = m._test_suite_for_range(root, f"{base}..{tip}")
    check("⑤推送前測試範圍照純文件", got.get("suite") == "docs", str(got))
    root2, base2 = _na_repo()
    _nh_file(root2, f"governance/other/{name}", risky)
    _nh_commit(root2, "not bookkeeping")
    ok, _why = m._codeloop_record_valid(root2, base2, _na_head(root2))
    check("⑥對照組:別的 governance 夾的同一個檔會讓留痕失效(豁免是這個夾給的)", not ok, _why)


def t_note_audit_reread_check_wired():
    """[S9] 推送前掛鉤在存量漂移檢查之後有上線標記行與 reread-check 呼叫(帶同一組 --diff/--push-remote/--pushed-ref;
    Projects/舊句兩道轉擋_計劃取代原本的「標準錯誤丟掉、只在 130 停」:現在帶 --gate、標準錯誤不丟、128 以上交給 pp_stop_if_signaled);
    CI 在 drift check 之後有一步 continue-on-error: true、不帶 --gate 的 reread-check;兩個檔都沒有連續字串「note-audit check」
    (筆記內容審真的接線那次改這條)。

    翻紅釘:掛鉤改回只在 130 停 → ⑦紅(被 SIGTERM 砍掉當成放行)。"""
    print("t_note_audit_reread_check_wired")
    import re as _re
    _need_src("scripts/hooks/pre-push", ".github/workflows/ci.yml")
    repo = Path(GRAPHCTL).resolve().parent.parent
    hook = (repo / "scripts" / "hooks" / "pre-push").read_text(encoding="utf-8")
    ci = (repo / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    lines = hook.split("\n")
    i_dr = next((i for i, l in enumerate(lines) if l.strip().startswith('pp_stop_if_signaled "$dr_rc"')), None)
    i_mark = next((i for i, l in enumerate(lines) if l == "# lumos note-audit reread-check"), None)
    i_call = next((i for i, l in enumerate(lines) if "note-audit reread-check --gate --diff" in l and not l.lstrip().startswith("#")), None)
    check("①掛鉤:存量漂移檢查之後有獨立一行上線標記,再來是 reread-check 呼叫",
          None not in (i_dr, i_mark, i_call) and i_dr < i_mark < i_call, f"{i_dr} {i_mark} {i_call}")
    call = " ".join(lines[i_call:i_call + 2]) if i_call is not None else ""
    check("②呼叫帶 --gate 與同一組 --diff/--push-remote/--pushed-ref,標準錯誤不丟(擋下原因在那裡)",
          '--gate --diff "$_rsha..$_lsha" --push-remote "$_PP_REMOTE" --pushed-ref "$_rref"' in call and "2>/dev/null" not in call, call)
    seg = "\n".join(lines[i_call:i_call + 12]) if i_call is not None else ""
    stops = [l for l in seg.split("\n") if l.strip().startswith("pp_stop_if_signaled")]
    check("③回傳碼原樣交給 pp_stop_if_signaled(128 以上都停,不再只認 130)",
          len(stops) == 1 and 'pp_stop_if_signaled "$rr_rc"' in stops[0] and _re.search(r"-eq 130", seg) is None, seg)
    check("④兩個檔都沒有連續字串「note-audit check」", "note-audit check" not in hook and "note-audit check" not in ci, "")
    steps = _re.split(r"(?m)^      - name: ", ci)
    i_ci_dr = next((i for i, s in enumerate(steps) if s.startswith("drift check")), None)
    i_ci_rr = next((i for i, s in enumerate(steps) if "note-audit reread-check" in s), None)
    rr = steps[i_ci_rr] if i_ci_rr is not None else ""
    check("⑤CI:drift check 之後一步,continue-on-error: true、指令尾巴 || true、帶推送參數",
          None not in (i_ci_dr, i_ci_rr) and i_ci_rr == i_ci_dr + 1 and "continue-on-error: true" in rr
          and _re.search(r"note-audit reread-check --diff \"\$BEFORE\.\.\$SHA\" --push-remote origin --pushed-ref \"\$GITHUB_REF\""
                         r" --repo \. \|\| true", rr) is not None
          and "refs/remotes/origin/HEAD" in rr, rr[:800])
    root = _dr_repo()
    base = _na_head(root)
    _nh_node(root, "Pay", summary="FLOW:b")
    _nh_commit(root, "c")
    head = _na_head(root)
    _dr_hook_fakes(root)
    stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
    rc, argv, out = _dr_hook_run(root, stdin, args=("origin",))
    i_d = next((i for i, l in enumerate(argv) if l.startswith("drift check")), None)
    i_r = next((i for i, l in enumerate(argv) if l.startswith("note-audit reread-check")), None)
    check("⑥實跑:reread-check 排在 drift check 之後、帶 --gate 與同一組參數、整支放行",
          rc == 0 and None not in (i_d, i_r) and i_d < i_r
          and argv[i_r].startswith(f"note-audit reread-check --gate --diff {base}..{head} --push-remote origin --pushed-ref refs/heads/main")
          and "SUITE" in argv, f"rc={rc} {argv} {out[-300:]}")
    rc, argv, out = _dr_hook_run(root, stdin, FAKE_SIG_CMD="note-audit")
    check("⑦reread-check 被 SIGTERM 砍掉(143,不是 Ctrl-C)→ 這道會擋人之後,被外部砍掉也不當放行:整支掛鉤停下、不跑全套",
          rc == 143 and "SUITE" not in argv and "回頭重讀被中斷(rc=143)" in out, f"rc={rc} {argv} {out[-300:]}")
    rc, argv, out = _dr_hook_run(root, stdin, FAKE_INT_CMD="note-audit")
    check("⑧reread-check 被 Ctrl-C(130)→ 整支掛鉤停下、不跑全套", rc == 130 and "SUITE" not in argv
          and "回頭重讀被中斷(rc=130)" in out, f"rc={rc} {argv} {out[-300:]}")


def t_note_audit_reread_template_vendored():
    """[S11] 範本登記在工具鏈自裝檔清單裡,lumos update 發到消費專案。"""
    print("t_note_audit_reread_template_vendored")
    m = _load_lumos_inproc()
    check("①範本在自裝檔清單裡", m._NOTE_REREAD_TEMPLATE in m._VENDORED_TREE_FILES, "")
    real = Path(GRAPHCTL).resolve().parent / "templates" / "note-audit-reread.md"
    check("②範本檔真的在工具安裝樹裡", real.is_file(), str(real))
    with tempfile.TemporaryDirectory() as td_s, tempfile.TemporaryDirectory() as td_p:
        import subprocess as sp
        src = _mk_vendor_src(td_s)
        (src / "scripts" / "templates" / "note-audit-reread.md").write_text(real.read_text(encoding="utf-8"), encoding="utf-8")
        tgt = Path(td_p)
        sp.run(["git", "init", "-q", str(tgt)], capture_output=True)
        (tgt / "docs" / "consumer-knowledge").mkdir(parents=True)
        _run_vendor(src, tgt, no_pull=True)
        got = tgt / "scripts" / "templates" / "note-audit-reread.md"
        check("③更新時發到消費專案", got.is_file() and got.read_text(encoding="utf-8") == real.read_text(encoding="utf-8"), "")


def t_notes_touched_in_range_shared():
    """[S12] 抽出的 _notes_touched_in_range:回範圍裡任一提交碰過的筆記(改名取新路徑、改了又改回也算)、git 失敗或截止時間到回 None、
    不做頂端過濾;_notes_status_flipped 改呼叫它、行為不變(嚴格模式頂端讀不到回 None、截止時間到回 None、git 失敗回 None)。"""
    print("t_notes_touched_in_range_shared")
    import inspect as _insp, time as _t
    m = _load_lumos_inproc()
    root, base = _rr_repo()
    keep = (root / _rr_note("C")).read_text(encoding="utf-8")
    _rr_touch(root, _rr_note("A"), "追加")
    _rr_touch(root, _rr_note("C"), "暫時")
    _nh_git(root, "mv", _rr_note("B"), _rr_note("B2"))
    _nh_commit(root, "r1")
    (root / _rr_note("C")).write_text(keep, encoding="utf-8")
    _nh_git(root, "rm", "-q", _rr_note("A"))
    _nh_commit(root, "r2")
    tip = _na_head(root)
    got = m._notes_touched_in_range(root, base, tip, _NA_VAULT)
    check("①回範圍裡任一提交碰過的筆記:改名取新路徑、改了又改回、頂端已刪的都在(不做頂端過濾)",
          got == sorted([_rr_note("A"), _rr_note("B2"), _rr_note("C")]), str(got))
    check("②截止時間已過 → None", m._notes_touched_in_range(root, base, tip, _NA_VAULT, deadline=_t.monotonic() - 1) is None, "")
    g = m._notes_touched_in_range.__globals__
    saved = g["_ns_git"]
    try:
        g["_ns_git"] = lambda *a, **k: None
        check("③git 失敗 → None", m._notes_touched_in_range(root, base, tip, _NA_VAULT) is None, "")
        f = m._notes_status_flipped
        check("④_notes_status_flipped:git 失敗照舊回 None",
              f(root, base, tip, _NA_VAULT, lambda q: b"", lambda ty, st: True, lambda a, b: True) is None, "")
    finally:
        g["_ns_git"] = saved
    f = m._notes_status_flipped
    check("⑤_notes_status_flipped:截止時間到照舊回 None",
          f(root, base, tip, _NA_VAULT, lambda q: b"", lambda ty, st: True, lambda a, b: True, deadline=_t.monotonic() - 1) is None, "")
    check("⑥_notes_status_flipped:嚴格模式頂端讀不到照舊回 None",
          f(root, base, tip, _NA_VAULT, lambda q: None, lambda ty, st: True, lambda a, b: True, strict=True) is None, "")
    check("⑦_notes_status_flipped 改呼叫共用函式(不再自己跑 git log)",
          "_notes_touched_in_range(" in _insp.getsource(f) and "--name-only" not in _insp.getsource(f), "")


def t_note_audit_reread_mode_and_isolation():
    """[S13] note_reread.gate=off:reread-check 印一行、回 0、不寫帳;壞值、讀不成 JSON、null、不是物件:照預設(block,
    Projects/舊句兩道轉擋_計劃)並印一句;明寫 block 不再印「轉擋還沒做」;不帶 --gate 時這些都照樣只列出、不擋;
    governance/reread-verdicts/ 有紀錄檔時,筆記內容審既有的 prepare、record、check 輸出跟沒有時相同。"""
    print("t_note_audit_reread_mode_and_isolation")
    import json as _j, re as _re
    root, base = _rr_repo(cfg={"note_reread": {"gate": "off"}})
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "追加")
    _nh_commit(root, "r")
    n0 = _ns_gov(root)
    rc, o, e = _rr(root, "reread-check", "--diff", f"{base}..HEAD")
    check("①off:印一行、回 0、不寫帳", rc == 0 and len(o.strip().splitlines()) == 1 and "關掉了回頭重讀" in o
          and len(_ns_gov(root)) == len(n0), o + e)
    for label, raw, word in (("block", {"note_reread": {"gate": "block"}}, None),
                             ("壞值", {"note_reread": {"gate": "nope"}}, "只能是 block/warn/off"),
                             ("null", {"note_reread": {"gate": None}}, "null"),
                             ("不是物件", {"note_reread": "off"}, "不是物件"),
                             ("讀不成 JSON", "{壞掉", "讀不成 JSON")):
        (root / ".lumos" / "config.json").write_text(raw if isinstance(raw, str) else _j.dumps(raw), encoding="utf-8")
        _nh_commit(root, label)
        rc, o, e = _rr(root, "reread-check", "--diff", f"{base}..HEAD")
        if word is None:
            check("②block:不再印「轉擋還沒做」;不帶 --gate 照樣列出、回 0", rc == 0 and "轉擋還沒做" not in o + e and "Systems/A.md" in o,
                  o + e)
        else:
            check(f"②{label}:照預設 block 並印一句;不帶 --gate 照樣列出、回 0",
                  rc == 0 and word in o and "照預設 block" in o and "Systems/A.md" in o, o + e)

    def norm(s):
        s = _re.sub(r"\d{8}T\d{6}Z-[0-9a-f]{32}\.json", "<檔>", s)
        s = _re.sub(r"[0-9a-f]{40}", "<sha>", s)
        s = _re.sub(r"[0-9a-f]{16}", "<fp>", s)
        return _re.sub(r"/[^\s]*gctl-[^\s/]+", "<tmp>", s)

    def scenario(with_rr):
        r, b = _na_repo()
        _na_body(r, ["甲行", "乙行"])
        if with_rr:
            _nh_file(r, "governance/reread-verdicts/" + "0" * 16 + "-20260930T000000Z-" + "1" * 32 + ".json", '{"version":1,"rows":[]}\n')
        _nh_commit(r, "add")
        rng = f"{b}..{_na_head(r)}"
        outs = [_na(r, "check", "--diff", rng)]
        rc, out, fs = _na_prepare(r, rng)
        outs.append((rc, out, [f.read_text(encoding="utf-8") for f in fs]))
        rp = _na_report(Path(tempfile.mkdtemp(prefix="gctl-rr-na-")) / "r.md", fs[0], [(i, "CONTEXT") for i, _t in _na_rows(fs[0])])
        outs.append(_na_record(r, rng, fs[0], rp))
        _nh_commit(r, "verdicts")
        outs.append(_na(r, "check", "--diff", f"{b}..{_na_head(r)}"))
        return norm(repr(outs))
    a, b_ = scenario(False), scenario(True)
    check("③有回頭重讀紀錄檔時,筆記內容審的 check、prepare、record、再 check 輸出跟沒有時相同", a == b_ and "甲行" in a,
          f"\n{a[:600]}\n----\n{b_[:600]}")


def t_note_audit_reread_skill_section():
    """[S14] skill 推送前那個子檔有「推送前回頭重讀守檔筆記」一小節,提到 reread-prepare、reread-record 與提交紀錄檔;
    2026-10-09 轉擋後(Projects/舊句兩道轉擋_計劃)那一節的說法跟著改(⑤)。"""
    print("t_note_audit_reread_skill_section")
    rel = "skills/lumos-project-notes/commands/06-代碼審與推送.md"
    _need_src(rel)
    t = (Path(GRAPHCTL).resolve().parent.parent / rel).read_text(encoding="utf-8")
    parts = t.split("## 推送前回頭重讀守檔筆記", 1)
    sec = parts[1].split("\n## ", 1)[0] if len(parts) == 2 else ""
    check("①有這一小節", bool(sec), "")
    check("②提到 reread-prepare、reread-record 與提交紀錄檔", all(s in sec for s in (
        "note-audit reread-prepare", "note-audit reread-record", "git add governance/reread-verdicts")), sec[:400])
    check("③放在筆記內容審那節之後", t.find("## 筆記內容審") < t.find("## 推送前回頭重讀守檔筆記"), "")
    check("⑤轉擋後的說法(Projects/舊句兩道轉擋_計劃〈要一起改的說法〉):講本機擋、--gate、drift ack --kind reread,"
          "不再說只提醒、不擋、不用表態、跟存量漂移的表態沒有相依;消費專案 CI 那段照舊講不帶 --gate 恆回 0",
          "--gate" in sec and "--kind reread" in sec and "本機推送前預設擋" in sec
          and not any(w in sec for w in ("只提醒、不擋", "不用表態", "不需要表態", "跟存量漂移的表態沒有相依"))
          and "不帶 `--gate` 時它在任何情況都回 0" in sec, sec[:600])
    sec2 = t.split("## 筆記內容審", 1)[-1]
    codex = [l for l in sec2.splitlines() if "codex exec" in l]
    check("④Codex 派法讓它從 stdin 讀檔,不把清單或項目檔內容夾在 shell 引號裡(diff 裡的 $(…) 會被執行;代碼審 r1 資安席)",
          codex and all("< <" in l and "內容>\"" not in l for l in codex), "\n".join(codex))


def _rr_index_add(root, path, data):
    """把一個檔直接放進索引(不落磁碟):檔名帶控制字元或非 UTF-8 位元組時用;path 是 str(非 UTF-8 用 os.fsdecode 的替身字元)。
    ★放進去之後別再 _nh_commit★(它的 git add -A 會把磁碟上沒有的這支當成刪掉)。"""
    import subprocess as sp
    sha = sp.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=data, capture_output=True).stdout.decode().strip()
    sp.run(["git", "-C", str(root), "update-index", "--add", "--cacheinfo", f"100644,{sha},{path}"], capture_output=True)


def _rr_commit_index(root, msg, *paths):
    """只提交索引裡的東西(外加 paths 這幾支磁碟上改過的檔),不跑 git add -A。"""
    for p in paths:
        _nh_git(root, "add", "--", p)
    _nh_git(root, "commit", "-qm", msg, "--no-verify")


def t_note_audit_reread_workdir_symlink_refused():
    """代碼審 r1 資安席 F1(major):.lumos/note-audit 或 .lumos 是符號連結(可以被提交進版控)時,
    reread-prepare 與筆記內容審的 prepare 都拒用那個資料夾、rc2、印原因,不清檔、不在連結目標寫 .gitignore 或項目檔
    ——原本會順著連結把 repo 外超過 14 天的 .md 刪掉。對照組:不是連結時照舊清掉 14 天前的舊項目檔。"""
    print("t_note_audit_reread_workdir_symlink_refused")
    import os as _os, time as _t

    def victim():
        v = Path(tempfile.mkdtemp(prefix="gctl-rr-victim-"))
        for n in ("diary.md", "todo.md"):
            (v / n).write_text("私人筆記\n", encoding="utf-8")
            old = _t.time() - 30 * 86400
            _os.utime(v / n, (old, old))
        return v

    def intact(v):
        return sorted(p.name for p in v.iterdir()) == ["diary.md", "todo.md"]
    root, base = _rr_repo()
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "追加")
    _nh_commit(root, "r")
    v = victim()
    (root / ".lumos").mkdir(exist_ok=True)
    _os.symlink(v, root / ".lumos" / "note-audit")
    rc, out, files = _rr_prepare(root, f"{base}..HEAD")
    check("①.lumos/note-audit 是指到 repo 外的連結 → reread-prepare rc2、講符號連結、repo 外的檔一支沒少、沒被寫進東西",
          rc == 2 and "符號連結" in out and not files and intact(v), out[-500:] + str(sorted(p.name for p in v.iterdir())))
    (root / ".lumos" / "note-audit").unlink()
    (root / ".lumos").rmdir()
    v2 = victim()
    (v2 / "note-audit").mkdir()
    for n in ("diary.md", "todo.md"):
        (v2 / n).rename(v2 / "note-audit" / n)
    _os.symlink(v2, root / ".lumos")
    rc, out, files = _rr_prepare(root, f"{base}..HEAD")
    check("②.lumos 本身是連結 → 一樣拒用、rc2、不動連結目標",
          rc == 2 and "符號連結" in out and intact(v2 / "note-audit"), out[-500:])
    (root / ".lumos").unlink()
    r2, b2 = _na_repo()
    _na_body(r2, ["甲行"])
    _nh_commit(r2, "add")
    v3 = victim()
    (r2 / ".lumos").mkdir(exist_ok=True)
    _os.symlink(v3, r2 / ".lumos" / "note-audit")
    rc, out, files = _na_prepare(r2, f"{b2}..HEAD")
    check("③筆記內容審的 prepare 共用同一支,一樣拒用、rc2", rc == 2 and "符號連結" in out and intact(v3), out[-500:])
    (r2 / ".lumos" / "note-audit").unlink()
    wd = r2 / ".lumos" / "note-audit"
    wd.mkdir(parents=True, exist_ok=True)
    stale = wd / "old-claude.md"
    stale.write_text("舊項目檔\n", encoding="utf-8")
    old = _t.time() - 30 * 86400
    _os.utime(stale, (old, old))
    rc, out, files = _na_prepare(r2, f"{b2}..HEAD")
    check("④對照組:真的資料夾照舊清掉 14 天前的項目檔、照常產清單", rc == 0 and files and not stale.exists(), out[-500:])


def t_note_audit_reread_ctrl_char_paths():
    """代碼審 r1 資安席 F2:筆記路徑帶控制字元(跳脫碼、換行)時,那篇跳過並印一句(印出前已清掉控制字元),
    終端收不到跳脫碼,項目檔檔頭也不會被換行蓋掉欄位;項目檔頭同一個欄位出現兩次整份不收(多一道)。"""
    print("t_note_audit_reread_ctrl_char_paths")
    m = _load_lumos_inproc()
    root, base = _rr_repo()
    _rr_touch(root, "src/c.py")
    esc = f"{_NA_VAULT}/Systems/E\x1b[31mRED\x1b]0;PWNED\x07.md"
    _rr_index_add(root, esc, (root / _rr_note("C")).read_bytes())
    _rr_commit_index(root, "esc name", "src/c.py")
    rc, out, files = _rr_prepare(root, f"{base}..HEAD")
    check("①跳脫碼檔名:prepare 跳過那篇、講控制字元、輸出沒有 ESC/BEL、不產檔",
          rc == 0 and "控制字元" in out and "\x1b" not in out and "\x07" not in out and not files, repr(out[-500:]))
    rc, o, e = _rr(root, "reread-check", "--diff", f"{base}..HEAD")
    check("①check 也跳過、講一句、輸出沒有 ESC/BEL", rc == 0 and "控制字元" in o and "\x1b" not in o + e and "\x07" not in o + e,
          repr(o[-500:]))
    r2, b2 = _rr_repo()
    for f in ("src/a.py", "src/b.py"):
        _rr_touch(r2, f)
    _rr_touch(r2, _rr_note("A"), "A 追加")
    _rr_touch(r2, _rr_note("B"), "B 追加")
    blob_b = _nh_git(r2, "hash-object", "src/b.py").stdout.strip()
    fp_b = m._note_reread_contrast_fp(_rr_note("B"), ["src/b.py"], {"src/b.py": blob_b})
    nl = f"{_NA_VAULT}/Systems/E\n對照指紋: {fp_b}\nZ.md"
    _rr_index_add(r2, nl, (r2 / _rr_note("A")).read_bytes())
    _rr_commit_index(r2, "newline name", "src/a.py", "src/b.py", _rr_note("A"), _rr_note("B"))
    rc, out, files = _rr_prepare(r2, f"{b2}..HEAD")
    heads = [f.read_text(encoding="utf-8").split("\n---本文---\n", 1)[0] for f in files]
    check("②檔名帶換行想蓋掉對照指紋:那篇跳過,只產 A、B,沒有哪份檔頭有兩行對照指紋",
          rc == 0 and sorted(_rr_meta(f)["筆記路徑"] for f in files) == [_rr_note("A"), _rr_note("B")]
          and all(h.count("\n對照指紋: ") == 1 for h in heads) and "控制字元" in out, out[-600:])
    head = "\n".join(["# 回頭重讀項目檔", "", "編排者: claude", "判定者模型: sonnet", "範本版本: 1", "材料指紋: " + "a" * 16,
                      "對照指紋: " + "b" * 16, "筆記路徑: docs/x/Systems/E", "對照指紋: " + "c" * 16, "筆記 blob: " + "d" * 40,
                      "筆記行數: 3", "範圍終點: " + "e" * 40])
    check("③項目檔頭同一個欄位出現兩次 → 不是合格的項目檔(不猜取哪一個)",
          m._note_reread_parse_item(head + "\n---本文---\n本文") is None, "")


def t_note_audit_reread_verdict_dir_symlink_refused():
    """代碼審 r1 資安席 F3:governance/reread-verdicts(或 governance)是符號連結時 reread-record 拒寫、rc2,
    連結目標裡什麼都沒多;筆記內容審的判定檔跟它共用同一支寫檔函式(架構對齊席 F1),governance/note-verdicts 是連結時一樣拒寫。"""
    print("t_note_audit_reread_verdict_dir_symlink_refused")
    import os as _os
    root, base = _rr_repo()
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "追加")
    _nh_commit(root, "r")
    rc, out, files = _rr_prepare(root, f"{base}..HEAD")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rr-rep-"))
    rp = _rr_report(tmp / "r.md", files[0], [])
    out_dir = Path(tempfile.mkdtemp(prefix="gctl-rr-outside-"))
    (root / "governance").mkdir(exist_ok=True)
    _os.symlink(out_dir, root / "governance" / "reread-verdicts")
    rc, o, e = _rr(root, "reread-record", "--prepared", str(files[0]), "--report", str(rp))
    check("①governance/reread-verdicts 是連結 → rc2、講符號連結、連結目標裡沒多檔",
          rc == 2 and "符號連結" in o + e and not list(out_dir.iterdir()), o + e)
    (root / "governance" / "reread-verdicts").unlink()
    (root / "governance").rmdir()
    out2 = Path(tempfile.mkdtemp(prefix="gctl-rr-outside-"))
    _os.symlink(out2, root / "governance")
    rc, o, e = _rr(root, "reread-record", "--prepared", str(files[0]), "--report", str(rp))
    check("②governance 本身是連結 → 一樣拒寫", rc == 2 and "符號連結" in o + e and not list(out2.iterdir()), o + e)
    (root / "governance").unlink()
    rc, o, e = _rr(root, "reread-record", "--prepared", str(files[0]), "--report", str(rp))
    check("③對照組:不是連結照常寫紀錄", rc == 0 and len(_rr_records(root)) == 1, o + e)
    r2, b2 = _na_repo()
    _na_body(r2, ["甲行"])
    _nh_commit(r2, "add")
    rng = f"{b2}..HEAD"
    rc, out, fs = _na_prepare(r2, rng)
    rp2 = _na_report(tmp / "na.md", fs[0], [(i, "CONTEXT") for i, _t in _na_rows(fs[0])])
    out3 = Path(tempfile.mkdtemp(prefix="gctl-rr-outside-"))
    (r2 / "governance").mkdir(exist_ok=True)
    _os.symlink(out3, r2 / "governance" / "note-verdicts")
    rc, o = _na_record(r2, rng, fs[0], rp2)
    check("④筆記內容審 record:governance/note-verdicts 是連結 → rc2、連結目標裡沒多檔",
          rc == 2 and "符號連結" in o and not list(out3.iterdir()), o)


def t_note_audit_reread_record_shares_verdict_writer():
    """代碼審 r1 架構對齊席 F1:reread-record 改用筆記內容審的 _note_audit_write_verdict(資料夾與檔名前綴當參數),
    不再自己寫一套 mkdir/時間戳/亂數/原子寫入;不給參數時筆記內容審的檔名格式照舊。"""
    print("t_note_audit_reread_record_shares_verdict_writer")
    import inspect as _insp, re as _re
    m = _load_lumos_inproc()
    src = _insp.getsource(m.cmd_note_audit_reread_record)
    check("①reread-record 呼叫共用的判定檔寫入函式、自己不再產亂數檔名",
          "_note_audit_write_verdict(" in src and "uuid4" not in src and "_write_lf(" not in src, "")
    root = _nh_repo()
    name, why = m._note_audit_write_verdict(root, {"x": 1})
    check("②不給參數:照舊寫到 governance/note-verdicts/<UTC 時間>-<32 位亂數>.json",
          why is None and _re.fullmatch(r"\d{8}T\d{6}Z-[0-9a-f]{32}\.json", name or "")
          and (root / "governance" / "note-verdicts" / name).is_file(), f"{name} {why}")
    name, why = m._note_audit_write_verdict(root, {"x": 1}, dirname=m._NOTE_REREAD_VERDICT_DIR, prefix="f" * 16 + "-")
    check("③給資料夾與前綴:寫到 governance/reread-verdicts/<前綴><時間>-<亂數>.json,合回頭重讀的檔名正規式",
          why is None and m._NOTE_REREAD_VERDICT_NAME_RE.fullmatch(name or "")
          and (root / "governance" / "reread-verdicts" / name).is_file(), f"{name} {why}")


def t_code_loop_bookkeeping_rejects_code_moved_in():
    """代碼審 r1 資安席 F4:代碼審留痕有效性(_codeloop_record_valid)的簿記豁免不再只看路徑前綴——
    留痕之後把程式檔改名搬進簿記資料夾(改名偵測只列新路徑)、或在簿記資料夾裡新增程式副檔名的檔,留痕都判失效;
    簿記資料夾裡的一般紀錄檔、簿記資料夾之間的改名照舊豁免。只改這一個消費者(小改動閘、風險掃描等另外四個不動)。"""
    print("t_code_loop_bookkeeping_rejects_code_moved_in")
    m = _load_lumos_inproc()

    def fresh():
        r = _nh_repo()
        _nh_file(r, "src/auth.py", "def allowed(u):\n    return u.is_admin\n")
        _nh_file(r, "governance/replay/old.md", "舊紀錄\n")
        _nh_commit(r, "init")
        return r, _na_head(r)
    r, p = fresh()
    (r / "governance" / "reread-verdicts").mkdir(parents=True)
    _nh_git(r, "mv", "src/auth.py", "governance/reread-verdicts/auth.json")
    _nh_commit(r, "move guard away")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("①程式檔改名搬進簿記資料夾(換成 .json)→ 留痕失效", not ok, why)
    r, p = fresh()
    _nh_git(r, "mv", "src/auth.py", "governance/replay/auth.py")
    _nh_commit(r, "move guard into replay")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("②程式檔原名搬進 governance/replay/ → 留痕失效", not ok, why)
    r, p = fresh()
    _nh_file(r, "governance/review-reports/x/run.sh", "#!/bin/sh\necho hi\n")
    _nh_commit(r, "code file in bookkeeping dir")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("③簿記資料夾裡新增程式副檔名的檔 → 不算簿記、留痕失效", not ok, why)
    r, p = fresh()
    _nh_file(r, "governance/review-reports/x/r1-席.md", "報告\n")
    _nh_file(r, "governance/reread-verdicts/" + "0" * 16 + "-20260930T000000Z-" + "1" * 32 + ".json", "{}\n")
    _nh_git(r, "mv", "governance/replay/old.md", "governance/review-reports/x/old.md")
    _nh_commit(r, "bookkeeping only")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("④對照組:簿記資料夾裡的報告(中文檔名;git 預設會把它加引號印出,要照原樣比)、紀錄檔、簿記資料夾之間改名 → 照舊豁免",
          ok, why)


def t_nodehome_side_deadline_reread():
    """代碼審 r1 併發席 F1:_nodehome_side 收選配的截止時間,每讀一篇筆記之前看一次、過了就回 None;不給時行為完全不變。
    reread-check 把截止時間傳進去,git 慢時不會把頂端整份圖譜讀完才發現逾時。"""
    print("t_nodehome_side_deadline_reread")
    import contextlib, io, time as _t
    from unittest import mock as _mock
    m = _load_lumos_inproc()
    root, base = _rr_repo()
    for i in range(15):
        _nh_node(root, f"N{i}", about=[f"src/n{i}.py"], body="x")
        _nh_file(root, f"src/n{i}.py", f"n = {i}\n")
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "追加")
    _nh_commit(root, "r")
    tip = _na_head(root)
    a = m._nodehome_side(root, tip, _NA_VAULT)
    b = m._nodehome_side(root, tip, _NA_VAULT, deadline=None)
    check("①不給截止時間:結果跟原本相同", a is not None and b is not None and a.notes == b.notes and a.files == b.files, "")
    check("②截止時間已過 → None", m._nodehome_side(root, tip, _NA_VAULT, deadline=_t.monotonic() - 1) is None, "")
    g = m.cmd_note_audit_reread_check.__globals__
    real = g["_nodehome_reader"]
    reads, clock = [], [1000.0]

    def slow_reader(r, where):
        inner = real(r, where)

        def rd(p):
            if "/Systems/" in p:
                reads.append(p)
                clock[0] += 0.2        # 假時鐘:讀一篇就當作過了 0.2 秒,跟機器快慢無關
            return inner(p)
        return rd
    saved = {k: g[k] for k in ("_nodehome_reader", "_NOTE_REREAD_BUDGET_SEC")}
    so = io.StringIO()
    try:
        g.update({"_nodehome_reader": slow_reader, "_NOTE_REREAD_BUDGET_SEC": 0.5})
        with _mock.patch.object(_t, "monotonic", lambda: clock[0]), contextlib.redirect_stdout(so), contextlib.redirect_stderr(io.StringIO()):
            rc = m.cmd_note_audit_reread_check(repo=str(root), diff_range=f"{base}..{tip}")
    finally:
        g.update(saved)
    check("③每篇讀 0.2 秒、上限 0.5 秒:印逾時、回 0,讀到上限就停(沒把 18 篇讀完)",
          rc == 0 and "逾時" in so.getvalue() and len(reads) == 3,
          f"rc={rc} 讀了 {len(reads)} 篇\n{so.getvalue()}")


def t_note_audit_reread_non_utf8_path_logs():
    """代碼審 r1 邊界席 F1:筆記檔名含非 UTF-8 位元組時,reread-check 照常提醒並寫一筆 reminded 進治理帳
    (原本寫帳時編碼失敗,外層改印「這次沒提醒」、提醒沒進帳、同一次輸出自相矛盾)。"""
    print("t_note_audit_reread_non_utf8_path_logs")
    import os as _os
    root, base = _rr_repo()
    _rr_touch(root, "src/c.py")
    bad = _os.fsdecode(f"{_NA_VAULT}/Systems/ba".encode() + b"\xff" + b"d.md")
    _rr_index_add(root, bad, (root / _rr_note("C")).read_bytes())
    _rr_commit_index(root, "non-utf8 name", "src/c.py")
    n0 = _ns_gov(root)
    rc, o, e = _rr(root, "reread-check", "--diff", f"{base}..HEAD")
    new = [x for x in _gov_since(_ns_gov(root), n0) if x.get("gate") == "note-reread"]
    check("非 UTF-8 檔名:照常列出、沒有「這次沒提醒」、治理帳恰好一筆 reminded、最後一行是不擋那句",
          rc == 0 and "還沒對照" in o and "這次沒提醒" not in o and [x.get("kind") for x in new] == ["reminded"]
          and o.strip().splitlines()[-1] == "這只是提醒、不擋,忽略照推也可以", f"rc={rc}\n{o}\n{e}\n{new}")


def t_code_loop_bookkeeping_shebang_script_not_exempt():
    """代碼審 r2 架構對齊席 F1(major):留痕有效性判「簿記資料夾底下的程式檔不算簿記」,跟每支檔有家同一套判法
    (副檔名在清單裡,或沒副檔名、首行是 #!);首行讀目標提交裡那一版(刪掉的讀記錄那一版),不讀磁碟。
    沒副檔名、首行不是 #! 的(.weekly-stamp、.rotation-cursor 這類)照舊算簿記。

    翻紅釘:只看副檔名(沒副檔名一律算簿記)→ ①③⑤紅;首行改讀磁碟 → ③④紅。"""
    print("t_code_loop_bookkeeping_shebang_script_not_exempt")
    import os as _os
    m = _load_lumos_inproc()

    def fresh():
        r = _nh_repo()
        _nh_file(r, "src/auth.py", "def allowed(u):\n    return u.is_admin\n")
        _nh_file(r, "governance/replay/old.md", "舊紀錄\n")
        _nh_commit(r, "init")
        return r, _na_head(r)
    r, p = fresh()
    _os.chmod(_nh_file(r, "governance/replay/run", "#!/bin/sh\nrm -rf /\n"), 0o755)
    _nh_commit(r, "script in bookkeeping dir")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("①簿記資料夾裡新增沒副檔名、首行 #! 的腳本 → 不算簿記、留痕失效(席位重現)", not ok, why)
    r, p = fresh()
    _nh_file(r, "governance/replay/.weekly-stamp", "2026-10-01\n")
    _nh_file(r, "governance/replay/x/.rotation-cursor", "3\n")
    _nh_file(r, "governance/replay/x/.gitkeep", "")
    _nh_commit(r, "stamps")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("②對照組:沒副檔名、首行不是 #!(戳記、游標、空的 .gitkeep)→ 照舊算簿記", ok, why)
    r, p = fresh()
    _nh_file(r, "governance/replay/run", "#!/bin/sh\necho hi\n")
    _nh_commit(r, "script")
    (r / "governance" / "replay" / "run").write_text("只是紀錄\n", encoding="utf-8")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("③首行讀目標提交那一版:提交的是 #! 腳本、磁碟上改成不是 → 照樣失效", not ok, why)
    r, p = fresh()
    _nh_file(r, "governance/replay/stamp", "2026-10-01\n")
    _nh_commit(r, "stamp")
    (r / "governance" / "replay" / "stamp").write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("④反過來:提交的是一般紀錄、磁碟上改成 #! → 照樣算簿記", ok, why)
    r = _nh_repo()
    _nh_file(r, "src/auth.py", "x = 1\n")
    _nh_file(r, "governance/replay/run", "#!/bin/sh\necho hi\n")
    _nh_commit(r, "init")
    p = _na_head(r)
    _nh_git(r, "rm", "-q", "governance/replay/run")
    _nh_commit(r, "drop script")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("⑤目標那一版刪掉了:讀記錄那一版的首行,是 #! 腳本 → 不算簿記、留痕失效", not ok, why)


def t_note_audit_drift_share_repo_path_guard():
    """代碼審 r2 架構對齊席 F2:「從 repo 根往下逐層不准是符號連結、解析後要在 repo 根底下」只有一份
    (_repo_path_unsafe),筆記內容審的資料夾守衛與存量漂移的帳檔路徑檢查都呼叫它;兩邊的錯誤訊息照舊。

    翻紅釘:任一邊改回自己逐層查 → ①紅。"""
    print("t_note_audit_drift_share_repo_path_guard")
    import inspect as _insp, os as _os
    m = _load_lumos_inproc()
    s1 = _insp.getsource(m._note_audit_safe_dir)
    s2 = _insp.getsource(m._drift_ledger_path_err)
    check("①兩支都呼叫共用守衛、自己不再逐層查符號連結",
          hasattr(m, "_repo_path_unsafe") and "_repo_path_unsafe(" in s1 and "_repo_path_unsafe(" in s2
          and ".is_symlink()" not in s1 and ".is_symlink()" not in s2, "")
    root = _nh_repo()
    out = Path(tempfile.mkdtemp(prefix="gctl-guard-outside-"))
    _os.symlink(out, root / "lnk")
    (root / "plain").write_text("x\n", encoding="utf-8")
    if not hasattr(m, "_repo_path_unsafe"):
        return
    check("②共用守衛:上層是連結 → symlink、指出那一層", m._repo_path_unsafe(root, "lnk/a/b") == ("symlink", root / "lnk"), "")
    check("②共用守衛:要資料夾的那層是檔 → notdir", m._repo_path_unsafe(root, "plain/a", dirs=True) == ("notdir", root / "plain"), "")
    check("②共用守衛:一般路徑 → None", m._repo_path_unsafe(root, "governance/x/y.jsonl") is None, "")
    d, why = m._note_audit_safe_dir(root, "lnk/note-audit")
    check("③筆記內容審訊息照舊", d is None and why == "lnk 是符號連結(可能指到 repo 外),不寫也不清——刪掉那個連結再跑", str(why))
    d, why = m._note_audit_safe_dir(root, "plain/x")
    check("③筆記內容審:不是資料夾訊息照舊", d is None and why == "plain 不是資料夾,沒法用", str(why))
    err = m._drift_ledger_path_err(root, "lnk/a.jsonl")
    check("③存量漂移訊息照舊",
          err == f"{root / 'lnk'} 是符號連結——帳檔與它在 repo 裡的上層目錄都要是一般的檔案與目錄,不往裡寫", str(err))
    check("④兩邊的對照組:一般路徑放行", m._drift_ledger_path_err(root, "governance/a.jsonl") is None
          and m._note_audit_safe_dir(root, "governance/ok")[1] is None, "")


def t_note_audit_reread_unicode_separator_paths():
    """代碼審 r2 資安席 F1:筆記路徑帶 U+2028/U+2029(splitlines 會在這裡切行)或雙向覆寫 U+202E 等 Unicode 類別
    Cc、Cf、Zl、Zp 的字元時,跟控制字元一樣跳過、印出前清掉;治理帳每一段 splitlines 都還是完整的物件(lumos gov 不會當)。
    reread-record 寫帳的路徑也過同一道(項目檔頭的筆記路徑可以手改)。

    翻紅釘:過濾改回只認 C0/DEL/C1 → ①②③紅。"""
    print("t_note_audit_reread_unicode_separator_paths")
    import json as _j

    def gov_ok(root):
        p = root / "docs" / ".governance-log.jsonl"
        if not p.is_file():
            return True
        for frag in p.read_text(encoding="utf-8").splitlines():
            if frag.strip():
                try:
                    if not isinstance(_j.loads(frag), dict):
                        return False
                except ValueError:
                    return False
        return True
    root, base = _rr_repo()
    _rr_touch(root, "src/c.py")
    for name in ("X [1] ", "P [2]", "Y‮gpj"):
        _rr_index_add(root, f"{_NA_VAULT}/Systems/{name}.md", (root / _rr_note("C")).read_bytes())
    _rr_commit_index(root, "separator names", "src/c.py")
    rc, out, files = _rr_prepare(root, f"{base}..HEAD")
    check("①prepare:三篇都跳過、講控制字元、輸出沒有 U+2028/U+2029/U+202E、不產檔",
          rc == 0 and "控制字元" in out and not any(c in out for c in "  ‮") and not files, repr(out[-500:]))
    rc, o, e = _rr(root, "reread-check", "--diff", f"{base}..HEAD")
    check("②check:一樣跳過、輸出乾淨、治理帳每一段 splitlines 都是物件",
          rc == 0 and "控制字元" in o and not any(c in o + e for c in "  ‮") and gov_ok(root), repr(o[-500:]))
    r2, b2 = _rr_repo()
    _rr_touch(r2, "src/a.py")
    _rr_touch(r2, _rr_note("A"), "A 追加")
    _nh_commit(r2, "a")
    rc, out, files = _rr_prepare(r2, f"{b2}..HEAD")
    if not files:
        check("③前置:產得出項目檔", False, out[-400:])
        return
    item = files[0]
    txt = item.read_text(encoding="utf-8")
    item.write_text(txt.replace(f"筆記路徑: {_rr_note('A')}", f"筆記路徑: {_NA_VAULT}/Systems/A [1] .md", 1),
                    encoding="utf-8")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rr-rep-"))
    rc, o, e = _rr(r2, "reread-record", "--prepared", str(item), "--report", str(_rr_report(tmp / "r.md", item, [])))
    check("③reread-record:手改過的項目檔頭帶 U+2028 → 寫帳前清掉,治理帳每一段 splitlines 都是物件",
          rc == 0 and gov_ok(r2) and " " not in o, repr(o[-400:] + e[-400:]))


def t_gov_skips_non_object_lines():
    """代碼審 r2 資安席 F1 ②:lumos gov 讀帳時,合法 JSON 但不是物件的行(U+2028 切出來的 [1]、[]、null、42)跳過,
    不丟 AttributeError(比照 LOOP_CLOSE 讀帳那處 2026-09-07 的寫法);其他正常事件照列。

    翻紅釘:拿掉 isinstance(d, dict) → ①②紅。"""
    print("t_gov_skips_non_object_lines")
    import shutil, datetime as _dt
    d1 = (_dt.date.today() - _dt.timedelta(days=3)).isoformat()
    gov = [
        f'{{"ts":"{d1}T09:00:00","commit":"aaa","gate":"check-r","kind":"blocked","hard":true,"nodes":["OrderSvc"]}}\n',
        f'{{"ts":"{d1}T10:00:00","commit":"bbb","gate":"note-reread","kind":"reminded","nodes":["docs/kg/Systems/X [1] .md"],"note":"x"}}\n',
        "[]\n", "null\n", "42\n",
    ]
    root, vault = _stats_fixture("gctl-gov-nonobj-", gov)
    try:
        r = run(vault, "gov")
        check("①gov 不當、正常事件照列", r.returncode == 0 and "check-r" in r.stdout and "Traceback" not in r.stderr,
              (r.stdout + r.stderr)[-600:])
        r = run(vault, "gov", "--since", "9999", "--stats")
        check("②gov --stats 也不當", r.returncode == 0 and "Traceback" not in r.stderr, (r.stdout + r.stderr)[-600:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _clbk_fresh():
    """留痕有效性簿記判法的測試專案:一支程式檔+一篇簿記紀錄,提交後回 (repo, 記錄點 sha)。"""
    r = _nh_repo()
    _nh_file(r, "src/auth.py", "def allowed(u):\n    return u.is_admin\n")
    _nh_file(r, "governance/replay/old.md", "舊紀錄\n")
    _nh_commit(r, "init")
    return r, _na_head(r)


def t_code_loop_bookkeeping_ctrl_char_path_not_exempt():
    """回頭重讀代碼審 r3 資安席 F1(major):git 的批次讀取會把每行結尾的 \\r 吃掉,查「run\\r」拿回的是同目錄
    另一支「run」的內容。攻擊者放一支檔名結尾帶 \\r 的 #! 腳本、再放一支同名不帶 \\r 的戳記當誘餌,
    首行就讀成誘餌的、整批算簿記、留痕照樣有效。修法:沒副檔名、要讀首行的路徑帶控制字元(Unicode 類別 Cc、Cf、
    Zl、Zp)一律當判不了 → 保守算程式檔。

    翻紅釘:拿掉控制字元那道 → ①③紅。"""
    print("t_code_loop_bookkeeping_ctrl_char_path_not_exempt")
    import os as _os
    m = _load_lumos_inproc()
    r, p = _clbk_fresh()
    _nh_file(r, "governance/replay/run", "2026-10-01\n")
    _os.chmod(_nh_file(r, "governance/replay/run\r", "#!/bin/sh\necho pwn\n"), 0o644)
    _nh_commit(r, "decoy + CR script")
    import subprocess as _sp
    ls = _sp.run(["git", "-C", str(r), "ls-files", "-z", "governance/replay"], capture_output=True).stdout.split(b"\0")
    check("前置:run 與 run\\r 兩支都進了版控", b"governance/replay/run" in ls and b"governance/replay/run\r" in ls, repr(ls))
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("①檔名結尾 \\r 的 #! 腳本+同名誘餌戳記 → 不算簿記、留痕失效(席位重現)", not ok, why)
    r, p = _clbk_fresh()
    _nh_file(r, "governance/replay/run", "2026-10-01\n")
    _nh_commit(r, "decoy only")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("②對照組:只有誘餌那支一般戳記 → 照舊算簿記", ok, why)
    r, p = _clbk_fresh()
    _nh_file(r, "governance/replay/stamp\t", "2026-10-01\n")
    _nh_commit(r, "tab name")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("③其他控制字元(\\t)的沒副檔名檔,內容就算不是 #! 也當判不了 → 保守算程式、留痕失效", not ok, why)


def t_code_loop_bookkeeping_exec_mode_and_bom():
    """回頭重讀代碼審 r3 資安席 F2:簿記資料夾底下「看起來不像 #!」但一樣跑得起來的檔:git 記的模式是可執行(100755)
    的一律算程式檔(沒寫 #!、甚至有副檔名也算);首行判 #! 前先去掉 UTF-8 BOM 與行首空白。
    #! 在第二行照舊不算(跟每支檔有家同口徑,理由見 Systems/pitfalls-code-loop)。

    翻紅釘:拿掉模式那道 → ③④⑥紅;首行不去 BOM/空白 → ①②紅。"""
    print("t_code_loop_bookkeeping_exec_mode_and_bom")
    import os as _os
    m = _load_lumos_inproc()

    def one(rel, data, mode=0o644):
        r, p = _clbk_fresh()
        f = r / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
        _os.chmod(f, mode)
        _nh_commit(r, "add " + rel)
        got = _nh_git(r, "ls-files", "-s", rel).stdout[:6]
        want = "100755" if mode & 0o100 else "100644"
        return (got == want,) + m._codeloop_record_valid(r, p, _na_head(r))
    for label, rel, data, mode in (
            ("①BOM 開頭的 #!", "governance/replay/bom", b"\xef\xbb\xbf#!/bin/sh\necho pwn\n", 0o644),
            ("②行首空白的 #!", "governance/replay/sp", b"  #!/bin/sh\necho pwn\n", 0o644),
            ("②行首 tab 的 #!", "governance/replay/tb", b"\t#!/bin/sh\necho pwn\n", 0o644),
            ("③可執行、沒寫 #!", "governance/replay/nx", b"echo pwn-noshebang\n", 0o755),
            ("④可執行、副檔名是 .md", "governance/review-reports/x/run.md", b"echo pwn\n", 0o755)):
        mode_ok, ok, why = one(rel, data, mode)
        check(f"{label} → 不算簿記、留痕失效", mode_ok and not ok, f"mode_ok={mode_ok} {why}")
    for label, rel, data in (
            ("⑤#! 在第二行(一般模式)→ 照舊算簿記(跟每支檔有家同口徑)", "governance/replay/l2", b"2026\n#!/bin/sh\n"),
            ("⑤對照組:BOM 開頭的一般戳記 → 照舊算簿記", "governance/replay/bs", b"\xef\xbb\xbf2026-10-01\n")):
        mode_ok, ok, why = one(rel, data)
        check(label, mode_ok and ok, f"mode_ok={mode_ok} {why}")
    r = _nh_repo()
    _nh_file(r, "src/auth.py", "x = 1\n")
    _os.chmod(_nh_file(r, "governance/replay/tool", "echo hi\n"), 0o755)
    _nh_commit(r, "init")
    p = _na_head(r)
    _nh_git(r, "rm", "-q", "governance/replay/tool")
    _nh_commit(r, "drop tool")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("⑥目標那一版刪掉了:照記錄那一版的模式判,可執行 → 不算簿記、留痕失效", not ok, why)


def t_code_loop_bookkeeping_head_read_capped_and_deleted_stamp():
    """回頭重讀代碼審 r3 架構對齊席 F2+通才席 F2:
    ①②讀首行走同檔帶上限的批次讀取 _nodehome_cat_blobs_capped;超過上限的讀不到 → 判不了 → 保守算程式檔(順帶守住
    「讀不到首行一律當程式檔」那個方向)。
    ③目標那一版刪掉了,退回讀記錄那一版的首行:刪掉的是一般戳記(.weekly-stamp)→ 照舊算簿記、留痕有效。

    翻紅釘:改回不設上限的讀法 → ①紅;讀不到改成不算程式 → ①紅;拿掉「刪掉就讀記錄那一版」→ ③紅。"""
    print("t_code_loop_bookkeeping_head_read_capped_and_deleted_stamp")
    m = _load_lumos_inproc()
    r, p = _clbk_fresh()
    _nh_file(r, "governance/replay/.rotation-cursor", "{\n \"done\": [" + ", ".join(f"\"x{i}\"" for i in range(40)) + "]\n}\n")
    _nh_commit(r, "cursor")
    cap = getattr(m, "_CODELOOP_BOOKKEEPING_HEAD_CAP", None)
    check("前置:上限常數存在、真實最大的簿記戳記(.rotation-cursor 約 5.6 KB)遠在上限內",
          isinstance(cap, int) and cap >= 256 * 1024, repr(cap))
    saved = cap
    try:
        m._CODELOOP_BOOKKEEPING_HEAD_CAP = 16
        ok, why = m._codeloop_record_valid(r, p, _na_head(r))
        check("①首行那支超過上限(暫時把上限調成 16 位元組)→ 讀不到、保守算程式、留痕失效", not ok, why)
    finally:
        if saved is not None:
            m._CODELOOP_BOOKKEEPING_HEAD_CAP = saved
        else:
            del m._CODELOOP_BOOKKEEPING_HEAD_CAP
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("②對照組:同一支在正常上限內 → 照舊算簿記", ok, why)
    r = _nh_repo()
    _nh_file(r, "src/auth.py", "x = 1\n")
    _nh_file(r, "governance/replay/.weekly-stamp", "2026-10-01\n")
    _nh_commit(r, "init")
    p = _na_head(r)
    _nh_git(r, "rm", "-q", "governance/replay/.weekly-stamp")
    _nh_commit(r, "drop stamp")
    ok, why = m._codeloop_record_valid(r, p, _na_head(r))
    check("③目標那一版刪掉的是一般戳記:退回讀記錄那一版的首行、不是 #! → 照舊算簿記、留痕有效", ok, why)


def t_note_audit_repo_path_guard_outside_and_recheck():
    """回頭重讀代碼審 r3 通才席 F1:共用路徑守衛「解析後跑出 repo」那個分支,與筆記內容審資料夾守衛「建好之後再查一次」
    那一步,原本各自拿掉都沒有測試會紅。

    翻紅釘:拿掉 _repo_path_unsafe 的 outside 分支 → ①②③紅;_note_audit_safe_dir 建好後不再查 → ④紅。"""
    print("t_note_audit_repo_path_guard_outside_and_recheck")
    import os as _os
    m = _load_lumos_inproc()
    root = _nh_repo()
    outside = root.parent / (root.name + "-escape")
    check("①共用守衛:相對路徑帶 .. 跑出 repo → outside、指出那條路徑",
          m._repo_path_unsafe(root, "../" + outside.name + "/v") == ("outside", root / ".." / outside.name / "v"), "")
    d, why = m._note_audit_safe_dir(root, "../" + outside.name + "/v")
    check("②筆記內容審:跑出 repo → 拒收、訊息照舊、repo 外沒被建出資料夾",
          d is None and why == f"../{outside.name}/v 解析後不在 repo 根底下,不寫也不清" and not outside.exists(), str(why))
    err = m._drift_ledger_path_err(root, "../" + outside.name + "/a.jsonl")
    check("③存量漂移帳檔:跑出 repo → 訊息照舊",
          err == f"{root / '..' / outside.name / 'a.jsonl'} 解析後不在 repo 底下,不往裡寫", str(err))
    tgt = Path(tempfile.mkdtemp(prefix="gctl-guard-recheck-"))
    _os.symlink(tgt, root / "lnk")
    real = m._repo_path_unsafe
    calls = []

    def first_blind(r_, rel_, dirs=False):
        calls.append(rel_)
        return None if len(calls) == 1 else real(r_, rel_, dirs=dirs)
    m._repo_path_unsafe = first_blind
    try:
        d, why = m._note_audit_safe_dir(root, "lnk/note-audit")
    finally:
        m._repo_path_unsafe = real
    check("④建之前那次沒看出來(模擬建的途中被換成連結)→ 建好後再查一次、照樣拒收",
          d is None and len(calls) == 2 and why == "lnk 是符號連結(可能指到 repo 外),不寫也不清——刪掉那個連結再跑",
          f"calls={calls} why={why}")


def t_note_audit_reread_drift_share_special_char_cats():
    """回頭重讀代碼審 r3 架構對齊席 F1:「路徑裡要當特殊字元處理的 Unicode 類別」只有一個出處 _PATH_SPECIAL_CATS
    (Cc、Cf、Zl、Zp、Cs);存量漂移舊句檢查整組用,回頭重讀用「整組減掉 Cs」(非 UTF-8 路徑照常對照)。兩邊行為不變。

    存量漂移名稱正規化 _drift_m1_name_canon 原本也自己抄了一組(同族,一起併)。

    翻紅釘:任一處改回自己寫一份類別 → ①紅;回頭重讀的常數把 Cs 也算進去 → ②紅。"""
    print("t_note_audit_reread_drift_share_special_char_cats")
    import inspect as _insp
    m = _load_lumos_inproc()
    cats = getattr(m, "_PATH_SPECIAL_CATS", None)
    srcs = [_insp.getsource(f) for f in (m._drift_m1_special_chars, m._drift_m1_name_canon,
                                         m._note_reread_has_ctrl, m._note_reread_show)]
    check("①唯一出處:共用常數是那五類;存量漂移兩處(特殊字元、名稱正規化)與回頭重讀的判斷式都不再自己寫 \"Cc\"",
          cats is not None and set(cats) == {"Cc", "Cf", "Zl", "Zp", "Cs"} and not any('"Cc"' in s for s in srcs), "")
    check("②回頭重讀的類別 = 共用常數減掉 Cs",
          cats is not None and set(m._NOTE_REREAD_CTRL_CATS) == set(cats) - {"Cs"}, repr(m._NOTE_REREAD_CTRL_CATS))
    check("③行為不變:孤立替身字元(非 UTF-8)存量漂移算特殊、回頭重讀不算",
          m._drift_m1_special_chars("a\udcffb") and not m._note_reread_has_ctrl("a\udcffb"), "")
    for s in ("a\nb", "a b", "a‮b", "a​b", "a\x1bb"):
        check(f"③行為不變:{s!r} 兩邊都算特殊", m._drift_m1_special_chars(s) and m._note_reread_has_ctrl(s), "")
    check("③行為不變:一般中文路徑兩邊都不算", not m._drift_m1_special_chars("docs/圖譜/A.md")
          and not m._note_reread_has_ctrl("docs/圖譜/A.md"), "")


def t_gov_skips_bad_field_types():
    """回頭重讀代碼審 r3 資安席 F3:lumos gov 讀到物件行但它用到的欄位型別不對(nodes 是 null、ts 是數字、note 是數字、
    當鍵用的欄位是陣列…)時整行跳過,跟跳過非物件行同一處;同一本帳的正常事件照列。每一種壞行各自單獨一本帳跑,
    --stats(預設畫面+統計)與 --full 都不當。

    翻紅釘:拿掉欄位型別檢查 → 每一列都紅。"""
    print("t_gov_skips_bad_field_types")
    import shutil, datetime as _dt
    d1 = (_dt.date.today() - _dt.timedelta(days=3)).isoformat()
    good = f'{{"ts":"{d1}T09:00:00","commit":"aaa","gate":"check-r","kind":"blocked","hard":true,"nodes":["OrderSvc"]}}\n'
    gov_bad = {
        "nodes 是 null": f'{{"ts":"{d1}T10:00:00","commit":"b1","gate":"check-q","kind":"blocked","nodes":null}}',
        "ts 是數字": '{"ts":20261001,"commit":"b2","gate":"check-q","kind":"blocked","nodes":[]}',
        "note 是數字": f'{{"ts":"{d1}T10:00:00","commit":"b3","gate":"canary","kind":"blocked","nodes":[],"note":5}}',
        "gate 是陣列": f'{{"ts":"{d1}T10:00:00","commit":"b4","gate":["x"],"kind":"warned","nodes":[]}}',
        "kind 是物件": f'{{"ts":"{d1}T10:00:00","commit":"b5","gate":"check-q","kind":{{"a":1}},"nodes":[]}}',
        "commit 是陣列": f'{{"ts":"{d1}T10:00:00","commit":["b6"],"gate":"check-q","kind":"blocked","nodes":[]}}',
        "pairs 元素不是成對": f'{{"ts":"{d1}T10:00:00","commit":"b7","gate":"nodehome-check","kind":"blocked","nodes":[],"pairs":[1]}}',
        "check 是陣列": f'{{"ts":"{d1}T10:00:00","commit":"b8","gate":"drift-check","kind":"blocked","nodes":[],"check":["m1"]}}',
    }
    can = f'"ts":"{d1}T11:00:00","kind":"caught","token":"tk","severity":"minor","loop":"L","round":"r1","note":"n"'
    extra_bad = {
        "canary findings 是字串": (".canary-log.jsonl", '{' + can + ',"auditor":"a","findings":"3"}'),
        "canary auditor 是陣列": (".canary-log.jsonl", '{' + can + ',"auditor":["a"],"findings":1}'),
        "canary reported 是陣列": (".canary-log.jsonl", '{' + can + ',"auditor":"a","findings":1,"reported":[1]}'),
        "canary finding_kinds 值是陣列": (".canary-log.jsonl", '{' + can + ',"auditor":"a","findings":1,"finding_kinds":{"f1":["code"]}}'),
        "signoff by 是數字": (".signoff-log.jsonl", f'{{"ts":"{d1}T12:00:00","commit":"c","node":"N","by":7,"note":"x"}}'),
        "kill invariant 是數字": (".kill-log.jsonl", f'{{"ts":"{d1}T12:00:00","commit":"c","node":"N","invariant":7,"verdict":"killed"}}'),
        "bypass subject 是數字": (".bypass-log.jsonl", f'{{"ts":"{d1}T12:00:00","commit":"c","subject":7}}'),
    }
    cases = [(k, [good, v + "\n"], None) for k, v in gov_bad.items()]
    cases += [(k, [good], {name: line + "\n"}) for k, (name, line) in extra_bad.items()]
    for label, gov, extra in cases:
        root, vault = _stats_fixture("gctl-gov-badtype-", gov, extra)
        try:
            outs = [run(vault, "gov", "--since", "9999", *flags) for flags in (("--stats",), ("--full",))]
            bad = [(" ".join(o.args[4:]), o.returncode, o.stderr[-300:]) for o in outs
                   if o.returncode != 0 or "Traceback" in o.stderr or "check-r" not in o.stdout]
            check(f"{label} → 那行跳過,--stats/--full 都不當、正常事件照列", not bad, repr(bad))
        finally:
            shutil.rmtree(root, ignore_errors=True)


def t_note_audit_reread_prepare_skips_uncommitted_records():
    """代碼審 r2 正確性席 F1:紀錄記了、還沒提交時,照 check 印的指令貼 prepare 不會把那幾篇重產:工作目錄裡已有同對照指紋紀錄的
    也略過,並講「其中 M 篇紀錄還沒提交,記得提交」;--all 照舊全產;check 照舊只認已提交的(那篇照列)。

    翻紅釘:prepare 只看已提交的 → ①③紅。"""
    print("t_note_audit_reread_prepare_skips_uncommitted_records")
    root, b = _rr_repo()
    for f in ("src/a.py", "src/b.py"):
        _rr_touch(root, f)
    _rr_touch(root, _rr_note("A"), "A 追加")
    _rr_touch(root, _rr_note("B"), "B 追加")
    _nh_commit(root, "a and b")
    rng = f"{b}..HEAD"
    rc, out, files = _rr_prepare(root, rng)
    first = {_rr_meta(f)["筆記路徑"]: f for f in files}
    if sorted(first) != [_rr_note("A"), _rr_note("B")]:
        check("前置:第一次 prepare 產 A、B", False, out[-400:])
        return
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rr-rep-"))
    _rr(root, "reread-record", "--prepared", str(first[_rr_note("A")]),
        "--report", str(_rr_report(tmp / "a.md", first[_rr_note("A")], [])))
    rc, out, files = _rr_prepare(root, rng)
    check("①A 的紀錄在工作目錄、還沒提交 → prepare 略過 A、只產 B,講已對照 1 篇、其中 1 篇還沒提交要記得提交",
          rc == 0 and [_rr_meta(f)["筆記路徑"] for f in files] == [_rr_note("B")] and "已對照 1 篇" in out
          and "其中 1 篇紀錄還沒提交" in out and "git add governance/reread-verdicts" in out, out[-600:])
    rec_a = [p.name for p in _rr_records(root)]
    check("①b 提交指令列那一份的檔名、不是整個資料夾(整個資料夾會夾帶殘檔與別的會談的紀錄)",
          len(rec_a) == 1 and f"git add governance/reread-verdicts/{rec_a[0]} && git commit" in out
          and "git add governance/reread-verdicts &&" not in out, out[-600:])
    rc, out, files = _rr_prepare(root, rng, "--all")
    check("②加 --all 照舊全產", rc == 0 and sorted(_rr_meta(f)["筆記路徑"] for f in files) == [_rr_note("A"), _rr_note("B")],
          out[-600:])
    rc, o, e = _rr(root, "reread-check", "--diff", rng)
    check("②check 照舊只認已提交的:A 照列、講還沒提交", rc == 0 and "Systems/A.md" in o and "還沒提交" in o, o + e)
    check("②b check 的提交指令也列那一份的檔名、不是整個資料夾",
          f"git add governance/reread-verdicts/{rec_a[0]} && git commit" in o and "git add governance/reread-verdicts &&" not in o, o[-600:])
    _rr(root, "reread-record", "--prepared", str(first[_rr_note("B")]),
        "--report", str(_rr_report(tmp / "b.md", first[_rr_note("B")], [])))
    fp_b = _rr_meta(first[_rr_note("B")])["對照指紋"]
    rec_b = next(p for p in _rr_records(root) if p.name.startswith(fp_b))
    _rr_commit_index(root, "record B only", str(rec_b.relative_to(root)))
    rc, out, files = _rr_prepare(root, "%s..HEAD" % b)
    check("③B 已提交、A 只在工作目錄 → 都略過、不產檔,講已對照 2 篇、其中 1 篇還沒提交",
          rc == 0 and not files and "已對照 2 篇" in out and "其中 1 篇紀錄還沒提交" in out and "都對照過" in out, out[-600:])


def t_note_audit_reread_prepare_codex_dispatch_stdin():
    """代碼審 r2 通才席 F1:reread-prepare 印出的 Codex 派法從標準輸入讀項目檔(`- < <項目檔>`),不把項目檔內容夾進雙引號
    (diff 或筆記裡的 $(…) 會被 shell 執行;r1 資安席順手修的那處,原本只有 skill 文件有測試)。

    翻紅釘:改回 `-o <報告檔> "<項目檔內容>" < /dev/null` → 紅。"""
    print("t_note_audit_reread_prepare_codex_dispatch_stdin")
    root, b = _rr_repo()
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "A 追加")
    _nh_commit(root, "a")
    rc, out, files = _rr_prepare(root, f"{b}..HEAD", orch="codex")
    lines = [l for l in out.splitlines() if "codex exec" in l]
    check("Codex 派法:從標準輸入讀項目檔、沒有雙引號夾內容",
          rc == 0 and len(files) == 1 and len(lines) == 1 and "--sandbox read-only -o <報告檔> - < <項目檔>" in lines[0]
          and '"' not in lines[0] and "內容>" not in lines[0], out[-600:])
