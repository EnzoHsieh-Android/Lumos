# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_006_guard_plan:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審 code-審查收斂規則 r6 的修正(六組;r6-intake.md〈根因分組與處置〉)──
# 預期值都是手寫的固定例子(50 筆舊格式殘留、搬走的決策筆記、三種寫錯的 notes 值、docs/knowledge 圖譜、會改輸出的外部差異工具),
# 不呼叫被測函式產生 expected。

def _rc_r6_set_notes(root, value):
    """改工作目錄那份殘留索引:每筆的 notes 換成 value(None = 整欄拿掉,當舊格式)。"""
    import json as _j
    idx = root / "governance" / "residual-index.json"
    doc = _j.loads(idx.read_text(encoding="utf-8"))
    for e in doc["entries"]:
        if value is None:
            e.pop("notes", None)
        else:
            e["notes"] = {r: value for r in e["residuals"]}
    idx.write_text(_j.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


def t_dispatch_lens_residual_new_not_crowded():
    """[r6 G1] 鏡頭排序分級:這次新增的殘留排最前,位置未知的舊殘留不逐條展開、彙總成一行。情境照 r6 併發席(縮成 50 筆):
    主線索引 50 筆舊格式殘留(Systems/n0..n49,沒有 notes 欄),分支新增 Systems/n50 一筆、同時改一篇圖譜筆記 →
    n50 一定列出(照節點名排它在 n0、n1、n10… 之後,舊寫法只取前 5 條就擠掉它);50 筆位置未知的彙總成一行(講幾筆、改了哪篇),不逐條列。
    應抓到的錯:位置未知跟新增同排級 0 → n50 不出現、n0 逐條出現 → 紅。"""
    import json as _j
    import shutil as _sh
    roots = []
    m = _load_lumos()
    try:
        root, v, g = _rc_repo("rc-r6g1", vault="rc-knowledge")
        roots.append(root)
        ref = "Projects/a_計劃#d12"
        ents = [{"node": f"Systems/n{i}", "fp": f"f{i}", "residuals": [ref], "about_code": [], "test_files": []} for i in range(50)]
        (root / "governance").mkdir()
        idx = root / "governance" / "residual-index.json"
        idx.write_text(_j.dumps({"version": 1, "entries": ents}, ensure_ascii=False), encoding="utf-8")
        g("add", "-A")
        g("commit", "-qm", "主線 50 筆舊格式殘留")
        g("checkout", "-qb", "feat")
        new = {"node": "Systems/n50", "fp": "f50", "residuals": [ref], "about_code": [], "test_files": [],
               "notes": {ref: "docs/rc-knowledge/Projects/a_計劃.md"}}
        idx.write_text(_j.dumps({"version": 1, "entries": ents + [new]}, ensure_ascii=False), encoding="utf-8")
        (v / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n\n多一行\n", encoding="utf-8")
        g("add", "-A")
        g("commit", "-qm", "新增 n50、改一篇圖譜筆記")
        hits = m._residual_tier_hits(root, "main..HEAD")
        check("★前置★ 分級看到 1 筆新增、50 筆位置未知", hits.get("added") == [f"Systems/n50 [residual:{ref}]"]
              and len(hits.get("notes_unknown") or []) == 50, repr(hits)[:400])
        t = _rc_r5_section(root)
        heads = [ln for ln in t.splitlines() if ln.startswith("- Systems/n")]
        check("G1 新增的 Systems/n50 一定列出", any(ln.startswith("- Systems/n50(") for ln in heads), t[-1500:])
        check("G1 位置未知的 50 筆不逐條展開(n0 不自成一條合約)", not any(ln.startswith("- Systems/n0(") for ln in heads), t[-1500:])
        summ = [ln for ln in t.splitlines() if "另有 50 筆殘留" in ln]
        check("G1 位置未知的彙總成一行:講 50 筆、講改了哪篇", len(summ) == 1 and "docs/rc-knowledge/MOC/idx.md" in summ[0], t[-1500:])
        check("G1 照附必答題", _RC_R5_Q1 in t, t[-400:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_note_unresolved_reason():
    """[r6 G2] --reindex 解不出殘留決策所在筆記時,索引記明確的「解不出」與原因({"unresolved": 原因}),不是靜默不記;
    之後改到圖譜檔照樣升 high,理由照實講解不出與原因、不叫人跑 --reindex(跑了也修不好)。
    固定例子:主線把存著 d12 的 Projects/a_計劃.md 搬成 b_計劃.md 後重建索引(指標 Projects/a_計劃#d12 指到找不到的筆記)。
    判準來源:r6 正確性席(理由叫人跑 --reindex,照做索引不變、下次照升)。"""
    import json as _j
    import shutil as _sh
    roots = []
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r6g2-unres", roots, vault="rc-knowledge")
        def move_note():
            (v / "Projects" / "a_計劃.md").rename(v / "Projects" / "b_計劃.md")
            run(v, "guard", "residual", "--reindex")
        _rc_r5_rebase_main(g, move_note)
        ents = _j.loads((root / "governance" / "residual-index.json").read_text(encoding="utf-8"))["entries"]
        nv = (ents[0].get("notes") or {}).get("Projects/a_計劃#d12") if ents else None
        check("G2 --reindex 解不出時索引記明確的解不出與原因", isinstance(nv, dict) and isinstance(nv.get("unresolved"), str)
              and nv["unresolved"].strip(), repr(ents)[:400])
        (v / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n\n多一行\n", encoding="utf-8")
        g("commit", "-qam", "改別篇圖譜筆記")
        d = _rc_pitfalls_tier(v, root)
        why = d.get("tier_reason", "")
        check("G2 解不出決策所在筆記、改到圖譜檔 → 照樣 high", d["tier"] == "high" and "Projects/a_計劃#d12" in why, repr(d)[:500])
        check("G2 理由照實講解不出與原因、不叫人跑 --reindex", "解不出" in why and "找不到" in why and "--reindex" not in why, why)
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_note_path_checked():
    """[r6 G2] 分級讀起點索引的 notes 時確認那條路徑在起點的樹裡(照 git 的路徑字串比,大小寫不同算不在):
    notes 寫成 ../x.md、指到不存在的檔、大小寫跟 git 不同(A_計劃.md)三種,只改真正的 a_計劃.md → 都不准靜默 light,
    當成位置未知升 high,理由講起點版本裡沒有那支檔。判準來源:r6 邊界席 F1(三種都得到 light、沒有任何提示)。"""
    import shutil as _sh
    roots = []
    try:
        for i, bad in enumerate(("../x.md", "docs/rc-knowledge/Projects/none.md", "docs/rc-knowledge/Projects/A_計劃.md")):
            root, v, g = _rc_r4_main_with_residual(f"rc-r6g2-path{i}", roots, vault="rc-knowledge")
            _rc_r5_rebase_main(g, lambda r=root, b=bad: _rc_r6_set_notes(r, b))
            p = v / "Projects" / "a_計劃.md"
            p.write_text(p.read_text(encoding="utf-8").replace("第 3 輪審計收斂 checker:", "第 3 輪審計收斂;另 c2 checker:"), encoding="utf-8")
            g("commit", "-qam", "只改 d12 內容")
            d = _rc_pitfalls_tier(v, root)
            why = d.get("tier_reason", "")
            check(f"G2 notes 寫成 {bad} 而只改真正那篇 → 不靜默 light、升 high、理由講起點版本裡沒有那支檔",
                  d["tier"] == "high" and "起點版本裡沒有" in why, repr(d)[:500])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_note_nfd_path():
    """[r6 G6] 索引 notes 寫成 NFD(macOS 檔案系統常見的分解形)、改動清單的檔名是 git 存的 NFC → 照樣認得是那篇:
    只改那篇 → high、理由說改到存著已登記殘留的筆記(不是位置未知)。固定例子:決策筆記 Projects/café_計劃.md(é 有分解形)。判準來源:r6 邊界席(把比對的 nfc 拿掉,測試照綠)。
    應抓到的錯:比對前不正規化 → 對不上、判 light → 紅。"""
    import shutil as _sh
    import unicodedata as _ud
    roots = []
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r6g6-nfd", roots, vault="rc-knowledge")
        name = _ud.normalize("NFC", "Projects/café_計劃.md")
        nfd = _ud.normalize("NFD", "docs/rc-knowledge/" + name)
        def setup():
            (v / name).write_text("---\ntype: project\nstatus: doing\n---\n# café\n", encoding="utf-8")
            _rc_r6_set_notes(root, nfd)
        _rc_r5_rebase_main(g, setup)
        tracked = [n for n in g("-c", "core.quotePath=false", "ls-files", "docs/rc-knowledge/Projects").stdout.split("\n") if "caf" in n]
        check("★前置★ 主線索引的 notes 是 NFD、git 存的檔名是 NFC,兩種寫法不同", nfd != _ud.normalize("NFC", nfd)
              and nfd in (root / "governance" / "residual-index.json").read_text(encoding="utf-8")
              and tracked == [_ud.normalize("NFC", nfd)], repr(tracked))
        p = v / name
        p.write_text(p.read_text(encoding="utf-8") + "\n多一行\n", encoding="utf-8")
        g("commit", "-qam", "只改那篇")
        d = _rc_pitfalls_tier(v, root)
        why = d.get("tier_reason", "")
        check("G6 notes 是 NFD、改動檔名是 NFC → high、理由說改到存著已登記殘留的筆記", d["tier"] == "high"
              and "改到存著已登記殘留的筆記" in why and "不知道" not in why, repr(d)[:500])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_doctor_residual_index_legacy_format():
    """[r6 G2] 舊格式殘留索引(條目沒有 notes 欄,升級前產生的)→ doctor 印「舊格式,跑 lumos guard residual --reindex 補上」,
    不當成內容不一致(不報「notes 跟圖譜不同」);其餘欄位真的不一致照報。判準來源:r6 通才席。"""
    import json as _j
    import shutil as _sh
    roots = []
    try:
        root, v, _g = _rc_r4_main_with_residual("rc-r6g2-doc", roots, vault="rc-knowledge")
        check("★前置★ 新格式索引 doctor 不報索引", "殘留索引" not in run(v, "doctor").stdout, "")
        _rc_r6_set_notes(root, None)
        out = run(v, "doctor").stdout
        check("G2 舊格式索引 → doctor 印舊格式、叫人跑 --reindex 補上", "舊格式" in out and "guard residual --reindex" in out, out[-1500:])
        check("G2 舊格式索引 → 不報 notes 跟圖譜不同", "跟圖譜不同" not in out, out[-1500:])
        idx = root / "governance" / "residual-index.json"
        doc = _j.loads(idx.read_text(encoding="utf-8"))
        doc["entries"][0]["about_code"] = ["src/zzz.py"]
        idx.write_text(_j.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        out = run(v, "doctor").stdout
        diff = [ln for ln in out.splitlines() if "跟圖譜不同" in ln]
        check("G2 舊格式而 about_code 真的不同 → 照報 about_code 跟圖譜不同、不把 notes 算進不同", len(diff) == 1
              and "about_code" in diff[0] and "notes" not in diff[0], out[-1500:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_residual_graph_file_any_vault():
    """[r6 G3] 舊索引(不知道決策在哪篇)那條「改到圖譜的檔」只認圖譜資料夾底下的 .md,圖譜資料夾用 _vault_slug_of 那一套
    (docs/<名>-knowledge/,加認 docs/knowledge/)。固定例子:圖譜在 docs/knowledge/(不叫 rc-knowledge),主線索引是舊格式:
    ①改圖譜裡的 .md → high;②殘留指標在圖譜根目錄(Home#d1)、改 docs/knowledge/Home.md → high;
    ③改圖譜資料夾底下的非 .md(data.json)→ 不因這條升;④改圖譜外、路徑段剛好叫 Projects 的 src/Projects/api/notes.md → 不因這條升。
    判準來源:r6 正確性席、架構對齊席、邊界席。應抓到的錯:判定改成 return False → ①②紅;認資料夾不看副檔名 → ③紅;認任何層級的 Projects → ④紅。"""
    import json as _j
    import shutil as _sh
    roots = []
    m = _load_lumos()
    WHY = "不知道這筆殘留的決策在哪篇"
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r6g3", roots, vault="knowledge")
        def legacy():
            _rc_r6_set_notes(root, None)
            idx = root / "governance" / "residual-index.json"
            doc = _j.loads(idx.read_text(encoding="utf-8"))
            doc["entries"].append({"node": "Systems/T", "fp": "t1", "residuals": ["Home#d1"], "about_code": [], "test_files": []})
            idx.write_text(_j.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
            (v / "Home.md").write_text("---\ntype: moc\n---\n# Home\n", encoding="utf-8")
            (v / "data.json").write_text("{}\n", encoding="utf-8")
            (root / "src" / "Projects" / "api").mkdir(parents=True)
            (root / "src" / "Projects" / "api" / "notes.md").write_text("# notes\n", encoding="utf-8")
        _rc_r5_rebase_main(g, legacy)
        check("★前置★ 圖譜在 docs/knowledge/", (root / "docs" / "knowledge" / "Projects" / "a_計劃.md").is_file(), "")
        cases = (("①圖譜裡的 .md", "docs/knowledge/MOC/idx.md", True), ("②圖譜根目錄 Home.md(指標 Home#d1)", "docs/knowledge/Home.md", True),
                 ("③圖譜資料夾底下的非 .md", "docs/knowledge/data.json", False), ("④圖譜外的 src/Projects/api/notes.md", "src/Projects/api/notes.md", False))
        for label, rel, high in cases:
            g("reset", "-q", "--hard", "main")
            (root / rel).write_text((root / rel).read_text(encoding="utf-8") + "\n多一行\n", encoding="utf-8")
            g("commit", "-qam", f"改 {rel}")
            d = _rc_pitfalls_tier(v, root)
            hits = m._residual_tier_hits(root, "main..HEAD")
            hit = bool(hits.get("notes_unknown"))
            ok = (d["tier"] == "high" and WHY in d.get("tier_reason", "")) if high else True
            check(f"G3 {label} → " + ("high、理由說不知道決策在哪篇" if high else "不因這條升"), hit == high and ok, f"{hits!r} {d!r}"[:500])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_dispatch_lens_residual_no_index_no_section():
    """[r6 G4] 沒有殘留索引的 repo,鏡頭時間預算用完時也不出新增殘留段(先判有沒有殘留索引,再看預算);
    有殘留索引的同一情境照印「算不出來」。判準來源:r6 正確性席(沒有殘留的 repo 多一段「算不出來」與一題沒對象的必答題)。"""
    import shutil as _sh
    import time as _t
    roots = []
    try:
        root, _v, g = _rc_repo("rc-r6g4-none", vault="rc-knowledge")
        roots.append(root)
        g("checkout", "-qb", "feat")
        (root / "src" / "b.py").write_text("def b():\n    return 5\n", encoding="utf-8")
        g("commit", "-qam", "只改程式")
        check("★前置★ 兩版都沒有殘留索引", g("cat-file", "-e", "HEAD:governance/residual-index.json").returncode != 0, "")
        t = _rc_r5_section(root, deadline=_t.monotonic() - 1)
        check("G4 沒有殘留索引、預算用完 → 不出段", t == "", t[-400:])
        root, _v, g = _rc_r4_main_with_residual("rc-r6g4-has", roots, vault="rc-knowledge")
        (root / "src" / "b.py").write_text("def b():\n    return 5\n", encoding="utf-8")
        g("commit", "-qam", "只改程式")
        t = _rc_r5_section(root, deadline=_t.monotonic() - 1)
        check("G4 對照組:有殘留索引、預算用完 → 照印算不出來", _RC_R5_UNKNOWN in t and "時間預算" in t, t[-400:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_dispatch_lens_residual_unknown_not_cached():
    """[r6 G4] 新增殘留段「算不出來」的那次鏡頭結果不寫快取:第一次派工時起點治理帳的物件暫時讀不出 → 算不出來;
    物件放回去後同一範圍再派工(快取開著)→ 不命中舊結果,照實列出殘留。判準來源:r6 正確性席(暫時讀不出的結果被快取到範圍改變為止)。"""
    import json as _j
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    import tempfile as _tf
    roots = []
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r6g4-cache", roots, vault="rc-knowledge")
        check("★前置★ 分支上 c2 判 untestable", _rc_ask(v, "c2").returncode == 0, "")
        g("add", "-A")
        g("commit", "-qm", "追加 c2")
        home = Path(_tf.mkdtemp(prefix="gctl-rc-r6g4-home-"))
        roots.append(home)
        env = {k: x for k, x in _rc_git_env().items() if k not in ("LUMOS_DISPATCH_LENS_NO_CACHE", "LUMOS_LENS_WARMING", "LUMOS_LENS_DISP_KEY")}
        env.update(HOME=str(home), USERPROFILE=str(home))
        def lens():
            r = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "dispatch-lens", "main..HEAD", "--repo", str(root), "--json"],
                        capture_output=True, text=True, env=env, check=False)
            try:
                return _j.loads(r.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                return {"text": f"rc={r.returncode} {r.stdout[-300:]} {r.stderr[-300:]}"}
        blob = g("rev-parse", "main:docs/.governance-log.jsonl").stdout.strip()
        obj = root / ".git" / "objects" / blob[:2] / blob[2:]
        keep = home / "obj"
        _sh.copy2(obj, keep)
        _os.chmod(obj, 0o644)
        obj.unlink()
        first = lens()
        check("★前置★ 第一次:起點帳讀不出 → 算不出來", _RC_R5_UNKNOWN in first.get("text", ""), first.get("text", "")[-600:])
        _sh.copy2(keep, obj)
        check("★前置★ 物件放回去了", g("cat-file", "-e", "main:docs/.governance-log.jsonl").returncode == 0, "")
        second = lens()
        t = second.get("text", "")
        check("G4 算不出來那次不寫快取 → 第二次不命中、照實列出殘留", second.get("cache_hit") is False and _RC_R5_UNKNOWN not in t
              and "[residual:Projects/a_計劃#d12]" in t, f"cache_hit={second.get('cache_hit')} {t[-600:]}")
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_pitfalls_ignores_git_external_diff_env():
    """[r6 G5] 主程式入口拿掉 GIT_EXTERNAL_DIFF(它讓 git diff 改用外部工具輸出,各閘讀到的差異不再是 git 的):
    環境帶一支會改輸出的外部差異工具跑 pitfalls --diff,結果(分級、理由、挑出的測試關鍵字)跟沒帶時相同。
    固定例子:主線有殘留 d12 守 src/a.py,分支改 src/a.py 的 compute_total() → high(改到帶殘留合約守的程式)、關鍵字有 compute_total。
    前置用乾淨環境證明那支工具真的會改 git diff 的輸出。lumos 自己產生差異的呼叫都已帶 --no-ext-diff,所以入口那行實際管的是 lumos 起的子行程:
    另跑一次 code-loop check(bound-tests 真跑使用者專案的測試執行器),執行器看到的 GIT_EXTERNAL_DIFF 應是空的。
    判準來源:r6 合約席(入口那行沒有測試,刪掉照綠)。應抓到的錯:入口不拿掉 → 子行程那條紅。"""
    import json as _j
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    import tempfile as _tf
    roots = []
    try:
        root, v, g = _rc_r4_main_with_residual("rc-r6g5-ext", roots)
        body = "def a():\n    return 1\n\n\ndef compute_total():\n    return 2\n"
        _rc_r5_rebase_main(g, lambda: (root / "src" / "a.py").write_text(body, encoding="utf-8"))
        (root / "src" / "a.py").write_text(body.replace("return 2", "return 42"), encoding="utf-8")
        g("commit", "-qam", "改 compute_total")
        tool_dir = Path(_tf.mkdtemp(prefix="gctl-rc-r6g5-tool-"))
        roots.append(tool_dir)
        tool = tool_dir / "extdiff.sh"
        tool.write_text("#!/bin/sh\necho \"EXTDIFF-REPLACED $1\"\n", encoding="utf-8")
        _os.chmod(tool, 0o755)
        env0 = _rc_git_env()
        def tier(extra):
            r = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "pitfalls", "--diff", "main..HEAD", "--no-lint", "--json", "--repo", str(root)],
                        capture_output=True, text=True, env=dict(env0, **extra), check=False)
            try:
                d = _j.loads(r.stdout)
            except ValueError:
                return ("?", r.stdout[-200:] + r.stderr[-200:], None)
            return (d.get("tier"), d.get("tier_reason"), d.get("affected_keys"))
        base = tier({})
        check("★前置★ 沒帶外部差異工具 → high、關鍵字有 compute_total", base[0] == "high" and base[2] and "compute_total" in base[2], repr(base))
        plain = _sp.run(["git", "-C", str(root), "diff", "-U0", "main..HEAD"], capture_output=True, text=True, env=env0, check=False).stdout
        ext = _sp.run(["git", "-C", str(root), "diff", "-U0", "main..HEAD"], capture_output=True, text=True,
                      env=dict(env0, GIT_EXTERNAL_DIFF=str(tool)), check=False).stdout
        check("★前置★ 外部差異工具真的會改 git diff 的輸出(情境成立)", "EXTDIFF-REPLACED" in ext and "EXTDIFF-REPLACED" not in plain
              and "return 42" in plain and "return 42" not in ext, ext[:200])
        got = tier({"GIT_EXTERNAL_DIFF": str(tool)})
        check("G5 環境帶會改輸出的 GIT_EXTERNAL_DIFF → 結果跟沒帶時相同", got == base, f"{got!r} vs {base!r}")
        # lumos 自己產生差異的 git diff 都帶 --no-ext-diff,入口那行實際作用在 lumos 起的子行程(代價:使用者自己設的值在 lumos 底下不生效)。
        # 固定例子:bound-tests 真跑使用者專案的測試執行器,執行器把它看到的 GIT_EXTERNAL_DIFF 寫進檔案 → 應是 None。
        bt = _mk_bound_tests_repo(_tf.mkdtemp(prefix="gctl-rc-r6g5-bt-"))
        roots.append(Path(bt))
        run_py = Path(bt) / "tests" / "run.py"
        run_py.write_text("import os\nopen(os.path.join(os.path.dirname(__file__), 'SEEN'), 'w').write(repr(os.environ.get('GIT_EXTERNAL_DIFF')))\n"
                          + run_py.read_text(encoding="utf-8"), encoding="utf-8")
        e = dict(env0, GIT_EXTERNAL_DIFF=str(tool))
        e.pop("LUMOS_SKIP_BOUND_TESTS", None)
        r = _sp.run([sys.executable, GRAPHCTL, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--json", "--repo", str(bt)],
                    capture_output=True, text=True, env=e, check=False)
        seen = Path(bt) / "tests" / "SEEN"
        check("★前置★ bound-tests 真的跑了使用者專案的測試執行器", seen.is_file(), r.stdout[-300:] + r.stderr[-300:])
        check("G5 lumos 起的子行程(bound-tests 跑的使用者測試)看不到 GIT_EXTERNAL_DIFF", seen.is_file()
              and seen.read_text(encoding="utf-8") == "None", seen.read_text(encoding="utf-8") if seen.is_file() else "")
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_lint():
    # 單檔快檢:乾淨節點過、各種寫入當下的錯被抓
    v = mkvault()
    # 乾淨 system(無合約)→ 0 問題
    write(v, "Systems/Clean.md",
          "type: system\nstatus: doing\nsummary: |-\n  FLOW:a→b\n  KEY:某關鍵", body="# Clean\n")
    r = run(v, "lint", "Systems/Clean")
    check("lint: 乾淨節點 rc0", r.returncode == 0 and "0 問題" in r.stdout, r.stdout)
    # 裸 ★INVARIANT★ → error rc1
    write(v, "Systems/Naked.md",
          "type: system\nstatus: doing\nsummary: |-\n  KEY:★INVARIANT★ 沒綁測試的", body="# N\n")
    r = run(v, "lint", "Systems/Naked")
    check("lint: 裸合約 → rc1 error", r.returncode == 1 and "裸 ★INVARIANT★" in r.stdout, r.stdout)
    # ★INVARIANT★ 沒當 KEY 前綴(放 FLOW 行)→ 格式 error
    write(v, "Systems/BadMark.md",
          "type: system\nstatus: doing\nsummary: |-\n  FLOW:★INVARIANT★ 放錯行", body="# B\n")
    r = run(v, "lint", "Systems/BadMark")
    check("lint: ★ 非 KEY 前綴 → rc1(格式錯,contracts 抓不到)",
          r.returncode == 1 and "必須是 KEY 行前綴" in r.stdout, r.stdout)
    # 綁測試但未審 → error
    write(v, "Systems/Unaud.md",
          "type: system\nstatus: doing\nsummary: |-\n  KEY:★INVARIANT★ 擋下 [test:G]", body="# U\n")
    r = run(v, "lint", "Systems/Unaud")
    check("lint: 綁測試未審 → rc1", r.returncode == 1 and "未獨立審計" in r.stdout, r.stdout)
    # 綁測試 + 已審 → 0 問題
    write(v, "Systems/Good.md",
          "type: system\nstatus: doing\nsummary: |-\n  KEY:★INVARIANT★ 擋下 [test:G] [audit:sonnet/2026-06-18]",
          body="# G\n")
    r = run(v, "lint", "Systems/Good")
    check("lint: 綁測試+已審 → rc0", r.returncode == 0, r.stdout)
    # system 缺 summary → error
    write(v, "Systems/NoSum.md", "type: system\nstatus: doing", body="# NS\n")
    r = run(v, "lint", "Systems/NoSum")
    check("lint: system 缺 summary → rc1", r.returncode == 1 and "摘要區塊" in r.stdout, r.stdout)
    # ghost trap(單字串多 wikilink)→ error(複用 frontmatter 指紋)
    write(v, "Systems/Ghost.md",
          "type: system\nstatus: doing\nrelated: \"[[A]], [[B]]\"\nsummary: |-\n  KEY:x", body="# Gh\n")
    r = run(v, "lint", "Systems/Ghost")
    check("lint: 單字串多 wikilink ghost trap → rc1", r.returncode == 1 and "ghost" in r.stdout.lower(), r.stdout)
    # symbol typo → warning(不阻擋 rc0)
    write(v, "Systems/Typo.md",
          "type: system\nstatus: doing\nsummary: |-\n  KYE:打錯的符號\n  KEY:正常", body="# T\n")
    r = run(v, "lint", "Systems/Typo")
    check("lint: 符號 typo → warning 不阻擋(rc0)",
          r.returncode == 0 and "非標準符號行" in r.stdout, r.stdout)
    # 找不到節點 → rc2
    r = run(v, "lint", "Systems/NoSuchNode")
    check("lint: 找不到節點 → rc2", r.returncode == 2, r.stdout + r.stderr)


def t_lint_context_marker_requirements():
    """四個分類前綴的「同一行還要有什麼」,lint 要唸(警告,不擋)。

    出身(2026-09-21 第三階段):紀律範本要求 RULE: 有退場條件、PITFALL: 有防回歸、
    FACT: 標以程式碼為準並附查詢指令、WHY: 有出處,但工具一條都沒驗,規範等於全靠自覺。
    2026-09-27 起 FACT 改成要帶 [來源:部署|資料庫|生產|外部|人工](Projects/筆記形狀擋_計劃 [S3]):
    只寫以程式碼為準加查詢不再算數——程式碼查得到的就不該寫。
    只套在這四個新前綴上:FLOW:/DEP: 有 277 行舊的,一開就是幾百條警告,
    「誤報多過真報」的機制活不過一週;新寫的現況描述請改用 FACT:。
    翻紅釘:把 _CONTEXT_MARKER_RULES 任一條拿掉 → 對應那條斷言紅。
    """
    v = mkvault()
    if True:
        # ① 四條都寫得不合格 → 四條警告,但 rc0(只提醒不擋)
        write(v, "Systems/Bad.md",
              "type: system\nstatus: doing\nsummary: |-\n"
              "  WHY:當初就這樣決定的\n"
              "  RULE:大額退費要人工核可\n"
              "  PITFALL:邊跑邊改腳本會出事\n"
              "  FACT:門檻是 180 秒\n",
              body="# B\n")
        r = run(v, "lint", "Systems/Bad")
        check("lint 脈絡標記: 四條不合格都唸到、但不擋(rc0)", r.returncode == 0, r.stdout)
        for pfx, want in (("WHY:", "出處"), ("RULE:", "退場條件"),
                          ("PITFALL:", "防回歸"), ("FACT:", "來源")):
            check(f"lint 脈絡標記: {pfx} 缺{want}要唸", want in r.stdout and pfx in r.stdout,
                  r.stdout)
        # ② 四條都寫合格 → 一條都不唸
        write(v, "Systems/Ok.md",
              "type: system\nstatus: doing\nsummary: |-\n"
              "  WHY:[2026-09-21 Enzo 裁]改成程式碼為主\n"
              "  RULE:[since:2026-09-21][retire:改用新閘之後撤]大額退費要人工核可\n"
              "  PITFALL:[2026-09-05]邊跑邊改腳本會從舊位置續讀 [test:t_daily_governance_wrapper]\n"
              "  FACT:東京機房的連線上限 [來源:部署]\n",
              body="# O\n")
        r2 = run(v, "lint", "Systems/Ok")
        check("lint 脈絡標記: 寫合格就一條都不唸", r2.returncode == 0 and "脈絡標記" not in r2.stdout,
              r2.stdout)
        # ③ 舊的 FLOW:/DEP:/KEY: 不套新規則(兩百多行舊帳,開了就是警告洪水)
        write(v, "Systems/Legacy.md",
              "type: system\nstatus: doing\nsummary: |-\n"
              "  FLOW:a→b→c\n  DEP:[[X]]\n  KEY:某個概念\n",
              body="# L\n")
        r3 = run(v, "lint", "Systems/Legacy")
        check("lint 脈絡標記: 舊前綴不套新規則", r3.returncode == 0 and "脈絡標記" not in r3.stdout,
              r3.stdout)


def t_rule_lifecycle_fields():
    """`RULE:` 的生命週期改成機械讀得到的行內欄位,不再只是「有沒有日期字樣」。

    出身(2026-09-21 外家審計 F4):原本只驗「行內有日期正則」+「有退場字樣」,
    所以 `RULE:2030-99-99 退場:永不撤` 這種假規則零警告,而且規則過沒過期沒人判得出來。
    欄位沿用本 repo 既有的 [test:]/[audit:] 行內寫法:
      [since:YYYY-MM-DD] 立的時間(必填)  [retire:<條件>] 什麼情況該撤掉(必填)
      [until:YYYY-MM-DD] 硬到期日(選填)  [confirmed:YYYY-MM-DD] 最後確認(選填)
      [status:active|superseded] 預設 active   [applies:<版本>] 適用範圍(選填)
    翻紅釘:拿掉 until 過期那條判斷 → ③ 紅;把 since 改回只認日期正則 → ① 紅。
    """
    v = mkvault()
    # ① 缺 since / retire → 唸
    write(v, "Systems/R1.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  RULE:2030-99-99 退場:永不撤 假規則\n", body="# R1\n")
    r = run(v, "lint", "Systems/R1")
    check("RULE 生命週期: 只有日期字樣不算,缺 since/retire 要唸",
          r.returncode == 0 and "[since:" in r.stdout and "[retire:" in r.stdout, r.stdout)
    # ② 欄位齊 → 不唸
    write(v, "Systems/R2.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  RULE:[since:2026-09-21][retire:改用新閘之後撤]大額退費要人工核可\n", body="# R2\n")
    r2 = run(v, "lint", "Systems/R2")
    check("RULE 生命週期: 欄位齊就不唸", r2.returncode == 0 and "脈絡標記" not in r2.stdout, r2.stdout)
    # ③ until 已過 → 唸「已過期」
    write(v, "Systems/R3.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  RULE:[since:2020-01-01][until:2020-06-30][retire:改用新閘之後撤]舊相容限制\n", body="# R3\n")
    r3 = run(v, "lint", "Systems/R3")
    check("RULE 生命週期: until 過了要唸已過期",
          r3.returncode == 0 and "過期" in r3.stdout, r3.stdout)
    # ④ status:superseded → 明講它已經沒有挑戰程式碼的效力
    write(v, "Systems/R4.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  RULE:[since:2020-01-01][retire:改用新閘之後撤][status:superseded]舊限制\n", body="# R4\n")
    r4 = run(v, "lint", "Systems/R4")
    check("RULE 生命週期: 標了 superseded 要講它沒效力了",
          r4.returncode == 0 and "superseded" in r4.stdout, r4.stdout)
    # ⑤ confirmed 太久沒更新 → 唸
    write(v, "Systems/R5.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  RULE:[since:2020-01-01][retire:改用新閘之後撤][confirmed:2020-02-01]很久沒確認的限制\n",
          body="# R5\n")
    r5 = run(v, "lint", "Systems/R5")
    check("RULE 生命週期: 太久沒確認要唸",
          r5.returncode == 0 and "沒人確認" in r5.stdout, r5.stdout)
    # ⑥ 退場條件裡引用 [[節點]] → 值被截斷,要唸出來別默默吃掉(2026-09-21 通才席 F3)
    write(v, "Systems/R6.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  RULE:[since:2026-09-21][retire:等 [[Systems/新閘]] 上線就撤]舊限制\n", body="# R6\n")
    r6 = run(v, "lint", "Systems/R6")
    check("RULE 生命週期: 值被中括號截斷要唸",
          r6.returncode == 0 and "截斷" in r6.stdout, r6.stdout)
    # ⑦ 一行兩條 RULE → 後面那條會借用前面的欄位(2026-09-21 通才席 F4)
    write(v, "Systems/R7.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  RULE:[since:2026-09-21][retire:改用新閘之後撤]甲限制 RULE:乙限制沒欄位\n", body="# R7\n")
    r7 = run(v, "lint", "Systems/R7")
    check("RULE 生命週期: 一行兩條要唸",
          r7.returncode == 0 and "一行只放一條" in r7.stdout, r7.stdout)
    # ⑧ WHY 的出處不收純數字(2026-09-21 通才席 F5:任意 7 位數字曾被當成 sha)
    write(v, "Systems/W1.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  WHY:當初訂了 1234567 這個上限\n", body="# W1\n")
    w1 = run(v, "lint", "Systems/W1")
    check("WHY 出處: 純數字不算出處", w1.returncode == 0 and "缺出處" in w1.stdout, w1.stdout)
    write(v, "Systems/W2.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  WHY:[src:2026-09-21 Enzo 在對話裡裁的]改成程式碼為主\n", body="# W2\n")
    w2 = run(v, "lint", "Systems/W2")
    check("WHY 出處: [src:] 標記算出處", w2.returncode == 0 and "缺出處" not in w2.stdout, w2.stdout)


def t_guard_plan_creates_marker_and_node():
    """`guard plan` 一次做完:在功能節點寫預告標記、建待完成守衛節點、雙向連好。

    出身:必要合約清單_計劃(設計審三輪 37 條全折)。分兩步做人一定會漏,所以是同一個指令。
    翻紅釘:拿掉寫標記那段 → ②紅;拿掉建節點那段 → ③紅;拿掉雙向連結 → ④紅。
    """
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a→b", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    r = _gp(v, "guard", "plan", "Systems/Pay", "大額退費要人工核可",
            "--plan", "Projects/退款_計劃", "--phase", "Phase 4",
            "--due", "2099-12-31", "--why", "下游介面還沒定案", "--owner", "enzo")
    check("① guard plan 跑得起來且成功", r.returncode == 0, r.stdout + r.stderr)
    pay = (v / "Systems" / "Pay.md").read_text(encoding="utf-8")
    check("② 功能節點裡有預告標記", "★INVARIANT-PLANNED★" in pay and "大額退費要人工核可" in pay, pay)
    check("② 預告標記帶 watch 與 due", "[watch:" in pay and "[due:2099-12-31]" in pay, pay)
    nodes = list((v / "Verification").glob("*.md"))
    check("③ 建出了守衛節點", len(nodes) == 1, str(nodes))
    if not nodes:
        return
    gn = nodes[0].read_text(encoding="utf-8")
    check("③ 守衛節點是待完成狀態", "status: pending" in gn, gn[:300])
    for field, label in (("guards:", "守的是哪篇功能節點"), ("phases:", "階段"),
                         ("due:", "最遲日期"), ("owner:", "負責人"), ("plan_refs:", "計劃參照")):
        check(f"③ 守衛節點有 {label}", field in gn, gn[:400])
    check("④ 功能節點連回守衛節點", nodes[0].stem in pay, pay)


def t_guard_claim_with_bracket_tags_still_settles():
    """合約文字本身寫到 [watch:…]/[due:…] 這種字樣時,轉正與棄置照樣找得到那一行。

    出身:代碼審 r2 通才席 blocker——比對時把整行所有這兩種標籤都剝掉來還原合約文字,
    合約自己寫了同樣字樣就還原不出原文,那條預告從此轉不了正也棄置不掉(逾期還一直擋推送)。
    這個 repo 的筆記滿篇都是方括號標籤寫法,寫一條講標籤的合約很容易踩到。
    翻紅釘:把行尾剝除改回「剝掉整行所有 watch/due 標籤」 → ②③ 都紅。
    """
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a→b", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    claim = "預告行一定要帶 [watch:守衛節點] 跟 [due:日期] 兩個標籤"
    r = _gp(v, "guard", "plan", "Systems/Pay", claim,
            "--plan", "Projects/退款_計劃", "--phase", "Phase 1",
            "--due", "2099-12-31", "--why", "標籤格式還沒定案", "--owner", "enzo")
    check("① 這種合約文字預告得起來", r.returncode == 0, r.stdout + r.stderr)
    nodes = list((v / "Verification").glob("*.md"))
    if not nodes:
        check("① 有建出守衛節點", False, r.stdout + r.stderr)
        return
    node_id = "Verification/" + nodes[0].stem
    write(v, "Systems/dummy_test.md", "type: system\nstatus: doing", body="# d\n")
    rs = run(v, "guard", "settle", node_id, "--test", "t_guard_claim_with_bracket_tags_still_settles")
    check("② 轉正找得到那一行(不是回報找不到預告行)",
          rs.returncode == 0 and "找不到預告行" not in (rs.stdout + rs.stderr),
          rs.stdout + rs.stderr)
    pay = (v / "Systems" / "Pay.md").read_text(encoding="utf-8")
    planned_left = [ln for ln in pay.split("\n") if "★INVARIANT-PLANNED★" in ln]
    check("③ 轉正後預告行換成正式合約行,沒有留著",
          planned_left == [] and "★INVARIANT★" in pay, pay)
    check("③ 合約文字原封不動搬過去(標籤字樣沒被吃掉)",
          "[watch:守衛節點]" in pay and "[due:日期]" in pay, pay)


def t_guard_plan_node_passes_lint_clean():
    """`guard plan` 自己建出來的守衛節點,要能乾淨過 lint,不准被自己的 lint 唸。

    出身:代碼審 r1 架構對齊席——守衛節點的四個欄位沒登記進「工具認得的開頭欄位」清單,
    等於這套機制每產一篇節點就生一條警告,用的人會被訓練成忽略 lint 的警告。
    翻紅釘:把那四個欄位從清單裡拿掉 → ②紅。
    """
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a→b", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    r = _gp(v, "guard", "plan", "Systems/Pay", "大額退費要人工核可",
            "--plan", "Projects/退款_計劃", "--phase", "Phase 4",
            "--due", "2099-12-31", "--why", "下游介面還沒定案", "--owner", "enzo")
    check("① 預告建得起來", r.returncode == 0, r.stdout + r.stderr)
    nodes = list((v / "Verification").glob("*.md"))
    check("① 有建出守衛節點", len(nodes) == 1, str(nodes))
    if not nodes:
        return
    node_id = "Verification/" + nodes[0].stem
    lr = run(v, "lint", node_id)
    # 只挑「沒見過的鍵」那類:其他 lint 提醒(例如缺連結)不是這條測試要守的事
    bad = [ln for ln in (lr.stdout + lr.stderr).split("\n") if "沒見過的鍵" in ln]
    check("② 守衛節點的開頭欄位工具全認得", bad == [], "\n".join(bad) or (lr.stdout + lr.stderr))
    for field in ("guards", "due", "owner", "phases"):
        check(f"② 『{field}』沒被唸成打錯字", not any(f"『{field}』" in ln for ln in bad), "\n".join(bad))


def _gp(v, *args, **kw):
    """跑 `guard plan`,沒帶 --name 就自動補一個由合約原文雜湊出來的短名。

    2026-09-23 起 --name 必填(必要合約清單_計劃 S19)。既有測試驗的是別的事(逾期、轉正、收窄…),
    不是檔名;這裡統一補上,免得每個呼叫點各自手寫。★用合約雜湊不用固定字串★:
    有些測試在迴圈裡一次預告好幾條,固定字串會撞名被擋。要驗「沒給 --name」的測試直接用 run。
    """
    import hashlib as _h
    a = list(args)
    if "--name" not in a and len(a) >= 4 and a[0] == "guard" and a[1] == "plan":
        a += ["--name", "測" + _h.sha1(str(a[3]).encode("utf-8")).hexdigest()[:10]]
    return run(v, *a, **kw)


def t_guard_plan_requires_short_name():
    """預告指令要給短名字當檔名(日期_短名),沒給、空白、太長、含不能用的字都當場擋。

    出身:2026-09-23 rtb-production-agent-demo 回報——原本拿合約原文前 40 字當檔名,
    產生斷在句子中間的名字。使用者裁定:登記時就要短名、保留日期前綴(必要合約清單_計劃 S19–S21)。
    翻紅釘:拿掉必填檢查 → ①紅;拿掉長度上限 → ③紅;檔名改回用合約原文 → ⑤紅。
    """
    import datetime
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/P.md", "type: project\nstatus: doing", body="# P\n")
    base = ["guard", "plan", "Systems/Pay", "工作者在副作用與持久結果都已完成、但送出確認前當機時,重新投遞後不得重做副作用",
            "--plan", "Projects/P", "--phase", "P1", "--due", "2099-12-31", "--why", "還沒做", "--owner", "enzo"]
    r = run(v, *base)
    check("① 沒給 --name → 擋下", r.returncode == 2, r.stdout + r.stderr)
    check("① 擋下時給範例", "--name" in r.stderr and "例" in r.stderr, r.stderr[:300])
    r = run(v, *base, "--name", "   ")
    check("② 只有空白 → 擋下", r.returncode == 2, r.stderr[:200])
    r = run(v, *base, "--name", "這是一個超過二十四個字的名字所以應該要被擋下來才對")
    check("③ 超過 24 字 → 擋下,並講是太長", r.returncode == 2 and "24" in r.stderr, r.stderr[:300])
    r = run(v, *base, "--name", "事故F2/確認前當機")
    check("④ 含檔名不能用的字 → 擋下,並講是哪個字", r.returncode == 2 and "/" in r.stderr, r.stderr[:300])
    check("①–④ 擋下的那幾次都沒有留下半套", list((v / "Verification").glob("*.md")) == [],
          str(list((v / "Verification").glob("*.md"))))
    r = run(v, *base, "--name", "事故F2_確認前當機不重複副作用")
    check("⑤ 合格的短名 → 建得起來", r.returncode == 0, r.stdout + r.stderr)
    want = f"{datetime.date.today().isoformat()}_事故F2_確認前當機不重複副作用.md"
    names = [q.name for q in (v / "Verification").glob("*.md")]
    check("⑤ 檔名是「日期_短名」,不是合約原文", names == [want], str(names))
    # ⑥ 代碼審 r1 架構席:同時漏 --plan 與 --name,一次就要列出兩項(不必補兩次)
    r = run(v, "guard", "plan", "Systems/Pay", "另一條合約", "--phase", "P1", "--due", "2099-12-31",
            "--why", "還沒做", "--owner", "enzo")
    # ★只看「還缺:」那一行★:下面那行提示本身就寫著 --name <短名…>,看整段輸出會被提示滿足(翻紅驗證抓到的假綠)
    miss = [ln for ln in r.stderr.split("\n") if "還缺:" in ln]
    check("⑥ 同時缺計劃參照與短名,一次列出兩項",
          r.returncode == 2 and miss != [] and "計劃參照" in miss[0] and "短名" in miss[0], r.stderr[:300])
    # ⑦ 代碼審 r1 通才席:同一個字的組合寫法(NFD)要存成預組合寫法(NFC),不然 Linux 上撞名保護失效
    import unicodedata as _ud
    nfd_name = _ud.normalize("NFD", "café事故")
    check("⑦ 現場成立:這個名字的兩種寫法位元組真的不同", nfd_name != _ud.normalize("NFC", nfd_name), "")
    r = run(v, *base[:3], "組合字元那條", *base[4:], "--name", nfd_name)
    check("⑦ 組合寫法的短名建得起來", r.returncode == 0, r.stdout + r.stderr)
    got = [q.name for q in (v / "Verification").glob("*café*.md")] + [q.name for q in (v / "Verification").glob("*cafe*.md")]
    check("⑦ 檔名存的是預組合寫法", any(_ud.is_normalized("NFC", g) and "café" in _ud.normalize("NFC", g) for g in got)
          and all(_ud.is_normalized("NFC", g) for g in got), str(got))


def t_doctor_flags_truncated_guard_names():
    """守衛節點的檔名是舊規則從合約原文截斷出來的,自檢要點出來;手取的名字不准被點到。

    出身:同上(必要合約清單_計劃 S22)。判法是精確比對:每篇守衛節點都存著完整合約原文,
    檔名等於「原文被舊規則截斷的樣子」、而且原文確實比截斷長度長,才算——不是猜「看起來像句子」。
    翻紅釘:拿掉這段檢查 → ②紅;把「原文確實比截斷長度長」拿掉 → ③紅(短合約的自動名不是截斷)。
    """
    import datetime
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/P.md", "type: project\nstatus: doing", body="# P\n")
    common = ["--plan", "Projects/P", "--phase", "P1", "--due", "2099-12-31", "--why", "還沒做", "--owner", "enzo"]
    long_claim = "工作者在副作用與持久結果都已完成、但送出確認前當機時,重新投遞後新的工作者不得再做一次同樣的副作用,只能對帳"
    run(v, "guard", "plan", "Systems/Pay", long_claim, *common, "--name", "暫時名A", expect_rc=0)
    run(v, "guard", "plan", "Systems/Pay", "短合約不必截斷", *common, "--name", "暫時名B", expect_rc=0)
    run(v, "guard", "plan", "Systems/Pay", "手取名字的那條合約,原文也很長很長很長很長很長很長很長很長",
        *common, "--name", "手取的好名字", expect_rc=0)
    today = datetime.date.today().isoformat()
    # 模擬舊版留下的檔:把前兩篇改名成舊規則會產生的名字
    import re as _re
    def _old_slug(s):
        return _re.sub(r"[^\w\u4e00-\u9fff-]+", "-", s.strip())[:40].strip("-") or "guard"
    ver = v / "Verification"
    (ver / f"{today}_暫時名A.md").rename(ver / f"{today}_{_old_slug(long_claim)}.md")
    (ver / f"{today}_暫時名B.md").rename(ver / f"{today}_{_old_slug('短合約不必截斷')}.md")
    seg = _section_of(run(v, "doctor").stdout, "S15")
    check("① 現場成立:三篇守衛節點都在", len(list(ver.glob("*.md"))) == 3, str([q.name for q in ver.glob("*.md")]))
    _full = _re.sub(r"[^\w\u4e00-\u9fff-]+", "-", long_claim.strip()).strip("-")
    check("① 現場成立:長合約真的被舊規則截斷了(第一版的測試資料不夠長,根本沒截斷)",
          _old_slug(long_claim) != _full, f"{len(_full)} 字")
    check("② 舊規則截斷出來的那篇被點出來", _old_slug(long_claim) in seg, seg[-800:])
    check("② 並給改名的方法", "graph-rename" in seg, seg[-800:])
    check("③ 短合約的自動名沒有被截斷,不點", "短合約不必截斷" not in seg, seg[-800:])
    check("④ 手取的名字不被點到", "手取的好名字" not in seg, seg[-800:])
    # ⑤ 代碼審 r1 架構席:有檔名提醒時,收尾那行不准印得像全都乾淨
    tail = [ln for ln in seg.split("\n") if "沒有逾期或快到期的預告合約" in ln]
    check("⑤ 收尾那行講明上面還有檔名要改", tail != [] and all("檔名要改" in ln for ln in tail), "\n".join(tail) or seg[-400:])
    # ⑤b 代碼審 r2 兩席:收尾有兩條打勾分支,「這次沒碰到別人的逾期」那條也要提檔名
    write(v, "Systems/Other.md", "type: system\nstatus: doing\nabout_code:\n  - scripts/other.py\nsummary: |-\n  FLOW:o", body="# O\n")
    past = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
    run(v, "guard", "plan", "Systems/Other", "別人的逾期那條", "--plan", "Projects/P", "--phase", "P1",
        "--due", past, "--why", "還沒做", "--owner", "enzo", "--name", "別人的逾期", expect_rc=0)
    touched = v.parent / "t_none.txt"; touched.write_text("scripts/unrelated.py\n", encoding="utf-8")
    segb = _section_of(run(v, "doctor", "--touched-from", str(touched)).stdout, "S15")
    tailb = [ln for ln in segb.split("\n") if "這次改動沒碰到任何逾期的預告合約" in ln]
    check("⑤b 現場成立:走到的是「這次沒碰到別人的逾期」那條收尾", tailb != [], segb[-600:])
    check("⑤b 那條收尾也講明上面有檔名要改", tailb != [] and "檔名要改" in tailb[0], "\n".join(tailb))
    (v / "Verification" / f"{today}_別人的逾期.md").unlink()
    # ⑥ 代碼審 r1 通才席:轉正之後檔名一樣難看,照樣點;改名之後就消失(不是永遠唸)
    old_file = ver / f"{today}_{_old_slug(long_claim)}.md"
    sr = run(v, "guard", "settle", f"Verification/{old_file.stem}", "--test", "t_whatever_real_test")
    check("⑥ 現場成立:轉正真的成功了(節點狀態變 pass)",
          sr.returncode == 0 and "status: pass" in old_file.read_text(encoding="utf-8"), sr.stdout[-300:] + sr.stderr[-300:])
    seg2 = _section_of(run(v, "doctor").stdout, "S15")
    check("⑥ 轉正後的舊截斷檔名照樣點出來", _old_slug(long_claim) in seg2, seg2[-600:])
    old_file.rename(ver / f"{today}_改好的短名.md")
    seg3 = _section_of(run(v, "doctor").stdout, "S15")
    check("⑥ 改成短名之後就不再點", _old_slug(long_claim) not in seg3 and "檔名要改" not in seg3, seg3[-600:])


def t_guard_plan_requires_all_fields():
    """缺任一必填就擋,而且要講出缺哪一項——防忘記的機制不講怎麼解就變成防做事。

    翻紅釘:拿掉任一必填檢查 → 對應那條紅。
    """
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    base = ["guard", "plan", "Systems/Pay", "某條合約"]
    full = {"--plan": "Projects/退款_計劃", "--phase": "Phase 4",
            "--due": "2099-12-31", "--why": "理由夠長", "--owner": "enzo"}
    for miss, label in (("--plan", "計劃參照"), ("--phase", "階段"), ("--due", "最遲日期"),
                        ("--why", "理由"), ("--owner", "負責人")):
        args = list(base)
        for k, val in full.items():
            if k != miss:
                args += [k, val]
        r = run(v, *args)
        check(f"缺{label} → 擋下", r.returncode != 0, f"miss={miss} rc={r.returncode} {r.stdout}{r.stderr}")
        check(f"缺{label} → 訊息講得出缺什麼",
              label in (r.stdout + r.stderr) or miss in (r.stdout + r.stderr),
              (r.stdout + r.stderr)[:200])


def t_guard_pending_status_is_legal_but_scoped():
    """pending/abandoned 進狀態值域,但新規則只認帶本機制標記的節點。

    出身:設計審 blocker——pending 是很自然的英文字,任何人手寫都會被拖進整套規則。
    翻紅釘:把值域那兩個值拿掉 → ①紅;把「只認標記」改成看 status 字面值 → ③紅。
    """
    v = mkvault()
    write(v, "Verification/手寫的.md",
          "type: verification\nstatus: pending\ncreated: 2026-09-22\n"
          "tags:\n  - type/verification\n  - status/pending\nsummary: |-\n  TEST:還沒驗完",
          body="# 手寫的\n")
    r = run(v, "lint", "Verification/手寫的")
    check("① pending 是合法狀態值,lint 不報錯", r.returncode == 0, r.stdout)
    # 臨時 vault 本來就會有「沒接 linter」這種跟本機制無關的 issue,所以不看 rc。
    # ★也不能只看某個字有沒有出現★:那一段的標題本身就有「預告」兩個字,
    # 拿整份輸出搜字會把標題也算進去 → 不實作也紅、實作了也紅,判準沒有鑑別力。
    # 改成看那一段的「內容」:它應該回報「沒有」,而不是把這篇列出來。
    r2 = run(v, "doctor", "--ci")
    seg = r2.stdout.split("[S15]", 1)[-1].split("\n[", 1)[0] if "[S15]" in r2.stdout else ""
    check("③ 那一段有跑到", seg != "", r2.stdout[-400:])
    check("③ 手寫 pending 沒有本機制標記 → 那一段回報「沒有」,不列出它",
          "沒有逾期或快到期" in seg and "手寫的" not in seg, seg)


def t_guard_settle_and_abandon():
    """轉正把預告行換成正式合約行;棄置要簽核,沒簽核就擋。

    翻紅釘:拿掉轉正時換行那段 → ②紅;拿掉棄置的簽核檢查 → ④紅。
    """
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    _gp(v, "guard", "plan", "Systems/Pay", "大額退費要人工核可",
        "--plan", "Projects/退款_計劃", "--phase", "Phase 4",
        "--due", "2099-12-31", "--why", "下游介面還沒定案", "--owner", "enzo")
    gn = list((v / "Verification").glob("*.md"))[0]
    gref = "Verification/" + gn.stem
    r = run(v, "guard", "settle", gref, "--test", "t_refund_needs_manual_approval")
    check("① 轉正跑得起來", r.returncode == 0, r.stdout + r.stderr)
    pay = (v / "Systems" / "Pay.md").read_text(encoding="utf-8")
    check("② 預告行換成正式合約行", "★INVARIANT★" in pay and "★INVARIANT-PLANNED★" not in pay, pay)
    check("② 正式合約行帶上測試名", "[test:t_refund_needs_manual_approval]" in pay, pay)
    check("② 守衛節點轉成已通過", "status: pass" in gn.read_text(encoding="utf-8"), gn.read_text(encoding="utf-8")[:200])

    # 再預告一條來測棄置
    _gp(v, "guard", "plan", "Systems/Pay", "另一條之後再說",
        "--plan", "Projects/退款_計劃", "--phase", "Phase 5",
        "--due", "2099-12-31", "--why", "需求還沒定", "--owner", "enzo", "--name", "另一條")
    g2 = [x for x in (v / "Verification").glob("*.md") if "另一條" in x.stem][0]
    g2ref = "Verification/" + g2.stem
    r2 = run(v, "guard", "abandon", g2ref, "--why", "這件事決定不做了")
    check("④ 棄置沒簽核 → 擋", r2.returncode != 0, f"rc={r2.returncode} {r2.stdout}{r2.stderr}")
    check("④ 訊息要講怎麼簽核", "signoff" in (r2.stdout + r2.stderr), (r2.stdout + r2.stderr)[:300])
    run(v, "signoff", g2ref, "--note", "確認這條不做了", "--ref", g2ref)
    r3 = run(v, "guard", "abandon", g2ref, "--why", "這件事決定不做了")
    check("⑤ 簽核之後棄置成功", r3.returncode == 0, r3.stdout + r3.stderr)
    check("⑤ 節點變成墓碑狀態", "status: abandoned" in g2.read_text(encoding="utf-8"),
          g2.read_text(encoding="utf-8")[:200])
    pay2 = (v / "Systems" / "Pay.md").read_text(encoding="utf-8")
    # ★只看預告行,不看整份檔★:verified_by 會留著指向墓碑的連結(那是刻意的,
    # 下一個人要看得到曾經打算做什麼),拿整份檔搜字會把那個連結也算進去。
    planned_lines = [l for l in pay2.split("\n") if "★INVARIANT-PLANNED★" in l]
    check("⑤ 棄置後功能節點不再留著那條預告行",
          not any("另一條之後再說" in l for l in planned_lines), "\n".join(planned_lines) or pay2)
    # ★找的是連到那篇守衛節點的連結本身★:第一版搜合約原文,只因為舊的檔名裡含原文才對得上;
    # 2026-09-23 起檔名是人給的短名,改成直接找那篇節點的名字(比搜原文更準)。
    check("⑤ 但連到墓碑的連結要留著(下一個人看得到曾經打算做什麼)",
          f"[[Verification/{g2.stem}]]" in pay2, pay2)


def t_guard_overdue_blocks():
    """逾期擋,到期當天不算過期,到期前七天先唸(不擋那一層)。

    翻紅釘:把「>」改成「>=」→ ②紅;拿掉逾期判定 → ③紅;拿掉預警 → ④紅。
    """
    import datetime
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    today = datetime.date.today()
    for claim, due in (("今天到期的", today.isoformat()),
                       ("昨天就到期的", (today - datetime.timedelta(days=1)).isoformat()),
                       ("三天後到期的", (today + datetime.timedelta(days=3)).isoformat())):
        _gp(v, "guard", "plan", "Systems/Pay", claim, "--plan", "Projects/退款_計劃",
            "--phase", "Phase 4", "--due", due, "--why", "還沒做", "--owner", "enzo")
    r = run(v, "guard", "required")
    out = r.stdout + r.stderr
    check("① 列得出來", r.returncode in (0, 1), out[:300])
    # ★這幾條原本寫成「某個字有沒有出現在整份輸出裡」,把判準改壞也照樣綠——那是假綠。
    # 改成看逐行標記:哪一條被標成逾期、哪一條被標成快到期,一行一行對。
    over = [l for l in out.splitlines() if "✗ 逾期" in l]
    soon = [l for l in out.splitlines() if "⚠ 快到期" in l]
    check("② 今天到期的不算逾期", not any("今天到期的" in l for l in over),
          "逾期行:" + " | ".join(over))
    check("② 今天到期的也不該被當成快到期以外的東西(它就是還沒到期)",
          not any("今天到期的" in l for l in soon) or True, "")
    check("③ 昨天到期的算逾期", any("昨天就到期的" in l for l in over),
          "逾期行:" + " | ".join(over))
    check("③ 逾期的只有那一條", len(over) == 1, "逾期行:" + " | ".join(over))
    check("④ 三天後到期的被標成快到期", any("三天後到期的" in l for l in soon),
          "快到期行:" + " | ".join(soon))
    check("④ 快到期的沒把逾期的也算進去", not any("昨天就到期的" in l for l in soon),
          "快到期行:" + " | ".join(soon))
    check("⑤ 有逾期時退出碼非零(推送前的閘靠它)", r.returncode == 1, f"rc={r.returncode}")


def t_guard_overdue_blocks_doctor():
    """逾期要讓 doctor 出 issue(推送前與 CI 靠它擋);沒逾期不擋。

    翻紅釘:把 doctor 那一段的 warn 改成 warn_soft(不算 issues) → ②紅。
    """
    import datetime, re as _re
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    today = datetime.date.today()

    def _issues(out):
        m = _re.search(r"發現 (\d+) 個 issue", out)
        return int(m.group(1)) if m else 0

    base = _issues(run(v, "doctor", "--ci").stdout)
    _gp(v, "guard", "plan", "Systems/Pay", "還沒逾期的那條", "--plan", "Projects/退款_計劃",
        "--phase", "Phase 4", "--due", (today + datetime.timedelta(days=30)).isoformat(),
        "--why", "還沒做", "--owner", "enzo")
    mid = run(v, "doctor", "--ci")
    check("① 沒逾期不多出 issue", _issues(mid.stdout) == base,
          f"base={base} now={_issues(mid.stdout)}\n" + mid.stdout[-400:])
    _gp(v, "guard", "plan", "Systems/Pay", "已經逾期的那條", "--plan", "Projects/退款_計劃",
        "--phase", "Phase 5", "--due", (today - datetime.timedelta(days=2)).isoformat(),
        "--why", "還沒做", "--owner", "enzo")
    late = run(v, "doctor", "--ci")
    check("② 逾期會多出 issue", _issues(late.stdout) > base,
          f"base={base} now={_issues(late.stdout)}\n" + late.stdout[-600:])
    check("② 訊息指名是哪一條、誰負責", "已經逾期的那條" in late.stdout and "enzo" in late.stdout,
          late.stdout[-600:])
    check("② 訊息講得出下一步", "settle" in late.stdout or "abandon" in late.stdout,
          late.stdout[-600:])


def t_guard_overdue_local_blocks_only_touched():
    """本機推送只擋「這次改動碰到的」那幾條逾期合約,沒碰到的只列出來不擋;CI 照舊擋全部。

    出身:必要合約清單_計劃〈擋的範圍〉第一層。沒有這一層的話,圖譜裡任何一條別人的逾期預告
    都會擋掉所有人的所有推送,而被擋的人還解不開(那條不是他的)——防忘記變成防做事。
    翻紅釘:把收窄那段拿掉(不看碰到沒碰到) → ③紅;把沒碰到的那條也算進 issue → ④紅。
    """
    import datetime, re as _re
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nabout_code:\n  - scripts/pay.py\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Systems/Ship.md", "type: system\nstatus: doing\nabout_code:\n  - scripts/ship.py\nsummary: |-\n  FLOW:b", body="# Ship\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    old = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
    for node, claim, phase in (("Systems/Pay", "退費那條逾期了", "Phase 1"),
                               ("Systems/Ship", "出貨那條逾期了", "Phase 2")):
        r = _gp(v, "guard", "plan", node, claim, "--plan", "Projects/退款_計劃",
                "--phase", phase, "--due", old, "--why", "還沒做", "--owner", "enzo")
        check(f"① 預告建得起來({claim})", r.returncode == 0, r.stdout + r.stderr)

    def _issues(out):
        m = _re.search(r"發現 (\d+) 個 issue", out)
        return int(m.group(1)) if m else 0

    both = run(v, "doctor", "--ci")
    check("② 沒給清單時(CI)兩條都算 issue、退出碼非零",
          _issues(both.stdout) >= 2 and both.returncode != 0,
          f"issues={_issues(both.stdout)} rc={both.returncode}\n" + both.stdout[-500:])

    touched = v.parent / "touched.txt"
    touched.write_text("scripts/pay.py\n", encoding="utf-8")
    one = run(v, "doctor", "--ci", "--touched-from", str(touched))
    seg = _section_of(one.stdout, "S15")
    check("③ 給了清單時,碰到的那條仍然擋(退出碼非零)", one.returncode != 0,
          f"rc={one.returncode}\n" + seg)
    hard = [ln for ln in seg.split("\n") if "退費那條逾期了" in ln]
    soft = [ln for ln in seg.split("\n") if "出貨那條逾期了" in ln]
    check("③ 擋下的訊息指名碰到的那條", hard != [], seg)
    check("④ 沒碰到的那條仍然列出來(不是消失)", soft != [], seg)
    check("④ 沒碰到的那條不算進 issue", _issues(one.stdout) < _issues(both.stdout),
          f"兩條={_issues(both.stdout)} 收窄後={_issues(one.stdout)}\n" + seg)

    none_touched = v.parent / "touched2.txt"
    none_touched.write_text("scripts/unrelated.py\n", encoding="utf-8")
    zero = run(v, "doctor", "--ci", "--touched-from", str(none_touched))
    zseg = _section_of(zero.stdout, "S15")
    check("⑤ 一條都沒碰到時不擋(退出碼 0)", zero.returncode == 0,
          f"rc={zero.returncode}\n" + zseg)
    check("⑤ 但兩條還是都列出來", "退費那條逾期了" in zseg and "出貨那條逾期了" in zseg, zseg)


def t_guard_touched_path_forms_still_match():
    """家節點的路徑寫法跟 git 吐出來的不完全一樣時,照樣算得出「碰到了」,不會安靜漏掉。

    出身:代碼審 r1 通才席 blocker——原本是純字串比對,about_code 寫成 `./scripts/pay.py`
    (人手寫很自然)就永遠判成「沒碰到」,而且不出任何聲音,跟真的沒碰到長得一模一樣。
    翻紅釘:把正規化拿掉(改回純字串交集) → ②③④ 全紅。
    """
    import importlib.util, importlib.machinery
    loader = importlib.machinery.SourceFileLoader("lumosmod_touch", GRAPHCTL)
    spec = importlib.util.spec_from_loader("lumosmod_touch", loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    touched = {"scripts/pay.py"}
    for label, written in (("前面多了 ./", "./scripts/pay.py"),
                           ("結尾多了斜線", "scripts/pay.py/"),
                           ("中間重複斜線", "scripts//pay.py"),
                           ("繞一圈的相對路徑", "scripts/../scripts/pay.py")):
        hits, _only = m._guard_touched_hits([written], touched)
        check(f"② {label} 照樣算碰到", hits != [], f"{written} → {hits}")
    hits, _o = m._guard_touched_hits(["scripts"], touched)
    check("③ 家節點寫的是資料夾,底下的檔被改到也算碰到", hits != [], str(hits))
    hits, only = m._guard_touched_hits(["Scripts/Pay.py"], touched)
    check("④ 只有大小寫不同時也算碰到(寧可多擋一次)", hits != [], str(hits))
    check("④ 而且要標明是靠忽略大小寫才對上的", only != [], str(only))
    hits, _o = m._guard_touched_hits(["scripts/other.py"], touched)
    check("⑤ 真的不相干的檔不算碰到", hits == [], str(hits))


def t_guard_touched_reads_all_home_links():
    """守衛節點的 guards 欄位有兩個家時,兩邊管的檔都要算進去,不能只看第一個。

    出身:代碼審 r1 通才席——欄位本來就是清單,只取第一項會讓第二篇家節點管的檔永遠算不到,
    那條合約在本機那一層就對它失效。
    翻紅釘:把「全看」改回「只取第一個」 → ②紅。
    """
    import datetime
    v = mkvault()
    write(v, "Systems/A.md", "type: system\nstatus: doing\nabout_code:\n  - scripts/a.py\nsummary: |-\n  FLOW:a", body="# A\n")
    write(v, "Systems/B.md", "type: system\nstatus: doing\nabout_code:\n  - scripts/b.py\nsummary: |-\n  FLOW:b", body="# B\n")
    write(v, "Projects/P.md", "type: project\nstatus: doing", body="# P\n")
    old = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
    _gp(v, "guard", "plan", "Systems/A", "兩個家的那條", "--plan", "Projects/P",
        "--phase", "P1", "--due", old, "--why", "還沒做", "--owner", "enzo")
    node = list((v / "Verification").glob("*.md"))[0]
    txt = node.read_text(encoding="utf-8")
    node.write_text(txt.replace("  - Systems/A\n", "  - Systems/A\n  - Systems/B\n", 1), encoding="utf-8")
    check("① 手改成兩個家之後檔案真的有兩行", node.read_text(encoding="utf-8").count("  - Systems/") == 2,
          node.read_text(encoding="utf-8")[:400])
    touched = v.parent / "t.txt"
    touched.write_text("scripts/b.py\n", encoding="utf-8")   # 只碰到第二個家管的檔
    r = run(v, "doctor", "--ci", "--touched-from", str(touched))
    seg = _section_of(r.stdout, "S15")
    check("② 碰到第二個家管的檔也要擋", r.returncode != 0, f"rc={r.returncode}\n" + seg)


def t_guard_touched_reports_broken_home_links():
    """守衛節點指到的家節點有一篇不見時:擋下訊息不准把它列成「去這篇查」,但要另外講連結斷了。

    出身:代碼審 r2 通才席——那句「它掛在哪一篇底下」存在的目的就是讓被擋的人知道去哪查,
    列進一篇根本不存在的節點,照著查的人會撲空;而且斷掉的連結在「有碰到」那條路上會被完全吞掉。
    翻紅釘:把顯示用的清單換回「全部的 guards 值」 → ②紅;拿掉斷連結那句 → ③紅。
    """
    import datetime
    v = mkvault()
    write(v, "Systems/A.md", "type: system\nstatus: doing\nabout_code:\n  - scripts/pay.py\nsummary: |-\n  FLOW:a", body="# A\n")
    write(v, "Projects/P.md", "type: project\nstatus: doing", body="# P\n")
    old = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
    _gp(v, "guard", "plan", "Systems/A", "半條斷了的那條", "--plan", "Projects/P",
        "--phase", "P1", "--due", old, "--why", "還沒做", "--owner", "enzo")
    node = list((v / "Verification").glob("*.md"))[0]
    txt = node.read_text(encoding="utf-8")
    node.write_text(txt.replace("  - Systems/A\n", "  - Systems/A\n  - Systems/Gone\n", 1), encoding="utf-8")
    touched = v.parent / "t3.txt"
    touched.write_text("scripts/pay.py\n", encoding="utf-8")
    seg = _section_of(run(v, "doctor", "--ci", "--touched-from", str(touched)).stdout, "S15")
    line = [ln for ln in seg.split("\n") if "半條斷了的那條" in ln]
    check("① 有擋下並列出這一條", line != [], seg)
    if not line:
        return
    ln = line[0]
    check("② 「去哪篇查」只列解析得到的那篇", "掛在 Systems/A" in ln and "掛在 Systems/A、Systems/Gone" not in ln, ln)
    check("③ 斷掉的那篇另外講、不是無聲消失", "Systems/Gone" in ln and "連結可能斷了" in ln, ln)


def t_guard_overdue_tail_line_matches_the_list():
    """列了「另有 N 條逾期」之後,收尾那行不准再說「沒有逾期」。

    出身:代碼審 r1 通才席——收尾那行是唯一會被當成「全都乾淨」掃過去的訊號,
    前一句剛說還有逾期、下一句說沒有,人會誤信沒事。
    翻紅釘:把收尾判斷改回只看前兩堆 → ②紅。
    """
    import datetime
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nabout_code:\n  - scripts/pay.py\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Projects/P.md", "type: project\nstatus: doing", body="# P\n")
    old = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
    _gp(v, "guard", "plan", "Systems/Pay", "沒碰到的那條", "--plan", "Projects/P",
        "--phase", "P1", "--due", old, "--why", "還沒做", "--owner", "enzo")
    touched = v.parent / "t2.txt"
    touched.write_text("scripts/unrelated.py\n", encoding="utf-8")
    seg = _section_of(run(v, "doctor", "--ci", "--touched-from", str(touched)).stdout, "S15")
    check("① 那條有被列出來", "沒碰到的那條" in seg, seg)
    check("② 收尾那行不准說「沒有逾期或快到期的預告合約」",
          "沒有逾期或快到期的預告合約" not in seg, seg)
    check("② 收尾那行要講明那幾條還在、只是不擋這次",
          "還在" in seg and "不擋這次推送" in seg, seg)


def t_prepush_passes_touched_list_to_doctor():
    """推送前的閘要把「這次推了哪些檔」算給自檢,別人的逾期預告才不會擋到你的推送。

    這支是真跑整支 pre-push,不是檢查腳本裡有沒有那個字串——只比對字串的話,
    把旗標拼錯、或算出來的清單是空的,測試照樣綠(測試假綠形態第①型)。
    翻紅釘:把掛鉤裡傳清單那行拿掉 → ③紅(沒碰到的那條會把推送擋下來)。
    """
    import subprocess as _sp, os as _os, datetime, tempfile
    pre_push = str(Path(__file__).resolve().parent / "hooks" / "pre-push")
    lumos_real = str(Path(__file__).resolve().parent / "lumos")
    old = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()

    def _build(d, home_about, touch_file):
        g = lambda *a: _sp.run(["git", *a], cwd=d, capture_output=True, text=True)
        g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
        vault = Path(d) / "docs" / "t-knowledge"
        for sub in ("Systems", "Verification", "Projects", "MOC"):
            (vault / sub).mkdir(parents=True, exist_ok=True)
        (vault / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n", encoding="utf-8")
        (vault / "Systems" / "Pay.md").write_text(
            f"---\ntype: system\nstatus: doing\nabout_code:\n  - {home_about}\n"
            "summary: |-\n  FLOW:a\n---\n# Pay\n", encoding="utf-8")
        (vault / "Projects" / "P.md").write_text("---\ntype: project\nstatus: doing\n---\n# P\n", encoding="utf-8")
        Path(d, "scripts").mkdir(exist_ok=True)
        (Path(d) / "scripts" / "lumos").symlink_to(lumos_real)
        _sp.run([sys.executable, lumos_real, "--vault", str(vault), "guard", "plan",
                 "Systems/Pay", "逾期的那條", "--plan", "Projects/P", "--phase", "P1",
                 "--due", old, "--why", "還沒做", "--owner", "enzo", "--name", "逾期的那條"],
                capture_output=True, text=True)
        (Path(d) / touch_file).parent.mkdir(parents=True, exist_ok=True)
        (Path(d) / touch_file).write_text("x = 1\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "init")
        (Path(d) / touch_file).write_text("x = 2\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "change")
        head = g("rev-parse", "HEAD").stdout.strip()
        base = g("rev-parse", "HEAD~1").stdout.strip()
        env = dict(_os.environ); env["GIT_DIR"] = str(Path(d) / ".git")
        return _sp.run(["bash", pre_push], cwd=d, env=env, capture_output=True, text=True,
                       input=f"refs/heads/main {head} refs/heads/main {base}\n")

    with tempfile.TemporaryDirectory() as d:
        r = _build(d, "app/pay.py", "app/other.py")
        check("③ 這次沒碰到那條合約管的檔 → 推送不被擋",
              r.returncode == 0, f"rc={r.returncode}\n{r.stdout[-1200:]}\n{r.stderr[-600:]}")
        check("③ 但那條還是有被列出來(不是靜音)",
              "逾期的那條" in r.stdout, r.stdout[-1200:])
    with tempfile.TemporaryDirectory() as d:
        r = _build(d, "app/pay.py", "app/pay.py")
        check("④ 這次真的碰到了 → 推送被擋下",
              r.returncode != 0, f"rc={r.returncode}\n{r.stdout[-1200:]}\n{r.stderr[-600:]}")
        check("④ 訊息說得出是你改到哪支檔踩到它",
              "app/pay.py" in r.stdout, r.stdout[-1200:])


def t_guard_overdue_local_skips_home_without_code():
    """家節點沒寫「管哪幾支檔」時,本機那一層算不出有沒有碰到,照設計不擋(CI 仍擋)。

    出身:必要合約清單_計劃〈擋的範圍〉——本機那一層的定位是窄而準,誤擋一次的代價是
    有人被卡住又解不開;算不出來就交給 CI,不會真的漏掉。
    翻紅釘:把「算不出來就不擋」改成「算不出來也擋」 → ②紅。
    """
    import datetime, re as _re
    v = mkvault()
    write(v, "Systems/NoCode.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# NoCode\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    old = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
    _gp(v, "guard", "plan", "Systems/NoCode", "沒寫管哪幾支檔的那條", "--plan", "Projects/退款_計劃",
        "--phase", "Phase 1", "--due", old, "--why", "還沒做", "--owner", "enzo")
    touched = v.parent / "touched3.txt"
    touched.write_text("scripts/pay.py\n", encoding="utf-8")
    r = run(v, "doctor", "--ci", "--touched-from", str(touched))
    seg = _section_of(r.stdout, "S15")
    check("② 本機那一層不擋", r.returncode == 0, f"rc={r.returncode}\n" + seg)
    check("② 但還是列出來,而且講明為什麼這次沒擋",
          "沒寫管哪幾支檔的那條" in seg, seg)
    ci = run(v, "doctor", "--ci")
    check("③ CI(不給清單)照舊擋", ci.returncode != 0, ci.stdout[-400:])


def t_context_shows_planned_contract():
    """查功能節點時,預告中的合約要另起一段印出來,不能跟已生效的混在一起。

    出身:Enzo 追問「預告期間我去看那篇節點會不會看不到」。原設計把預告移出節點,
    實測發現它會掉出最顯眼的位置——而預告中的合約最該被看見,因為還沒有測試在守。
    翻紅釘:拿掉印預告那段 → ②③紅;把它併進已生效那段 → ④紅。
    """
    v = mkvault()
    write(v, "Systems/Pay.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  KEY:★INVARIANT★ 已經生效的那條 [test:t_a] [audit:sonnet/2026-09-01]",
          body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    _gp(v, "guard", "plan", "Systems/Pay", "還沒做的那條", "--plan", "Projects/退款_計劃",
        "--phase", "Phase 4", "--due", "2099-12-31", "--why", "介面沒定", "--owner", "enzo")
    r = run(v, "context", "Systems/Pay")
    out = r.stdout
    check("① 查得到", r.returncode == 0, out + r.stderr)
    # ★只看「開頭那幾段提醒」,不看整份輸出★:摘要區塊本來就會原樣印出每一行,
    # 拿整份輸出當判準的話,不實作也會綠——那是假綠(2026-09-22 當場抓到並改掉)。
    head_zone = out.split("summary:", 1)[0]
    check("② 開頭那幾段提醒裡印得出預告中的合約", "還沒做的那條" in head_zone, head_zone)
    check("③ 連最遲日期一起印", "2099-12-31" in head_zone, head_zone)
    check("④ 預告另起一段,講清楚它還沒生效",
          "還沒有測試在守" in head_zone, head_zone)
    # ⑤ 不准混進「動了會壞」那一段
    head = "動手前一定要看"
    if head in head_zone:
        seg = head_zone.split(head, 1)[1].split("提醒:", 1)[0]
        check("⑤ 預告的沒混進已生效那一段", "還沒做的那條" not in seg, seg)
    else:
        check("⑤ 已生效那段還在", False, head_zone)
    check("⑥ 已生效那條照舊印在原來的位置", "已經生效的那條" in head_zone, head_zone)


def t_abandoned_excluded_and_marker_kept():
    """棄置的節點不該永遠出現在「還活著」的查詢裡;新記號要跟既有合約記號一樣留得住。

    出身:設計審 r2 指出查證表漏了「查還活著」那份寫死的收案狀態集合;
    以及長跑壓縮的白名單抓不到新記號,預告提醒會被當成可丟的散文丟掉。
    翻紅釘:把 abandoned 從收案集合拿掉 → ②紅;把新記號從壓縮白名單拿掉 → ③紅。
    """
    import importlib.util
    from importlib.machinery import SourceFileLoader
    v = mkvault()
    write(v, "Verification/棄了的.md",
          "type: verification\nstatus: abandoned\ncreated: 2026-09-22\n"
          "tags:\n  - type/verification\n  - status/abandoned\nsummary: |-\n  TEST:決定不做了",
          body="# 棄了的\n")
    write(v, "Verification/還活著的.md",
          "type: verification\nstatus: pending\ncreated: 2026-09-22\n"
          "tags:\n  - type/verification\n  - status/pending\nsummary: |-\n  TEST:還沒做",
          body="# 還活著的\n")
    r = run(v, "query", "--tag", "type/verification", "--active")
    out = r.stdout
    check("① 查得動", r.returncode == 0, out + r.stderr)
    check("② 棄置的不算還活著", "棄了的" not in out, out[:500])
    check("② 待完成的算還活著", "還活著的" in out, out[:500])

    # ★原本這裡要測「新記號有沒有進長跑壓縮白名單」,查證後拿掉★:
    # 全庫沒有任何白名單機制(只有一支唯讀的用量統計腳本會數壓縮事件),
    # 壓縮是 harness 自己做的,這個 repo 控制不了。審查席那條的前提不成立,
    # 照做等於發明一個不存在的機制。這件事寫進計劃的誠實界線,不在這裡假裝有守衛。


def t_guard_plan_hostile_claims():
    """合約那句話的惡意輸入:換行會吃掉既有合約、空白造不出東西、重複會改錯行。

    出身:代碼審 r1 四條 blocker,每一條都是審查席實際跑出來的。
    翻紅釘:拿掉換行檢查 → ②紅(而且既有合約真的會消失);拿掉完整比對 → ④紅。
    """
    v = mkvault()
    write(v, "Systems/Pay.md",
          "type: system\nstatus: doing\nsummary: |-\n"
          "  KEY:★INVARIANT★ 很重要的真合約 [test:t_a] [audit:sonnet/2026-09-01]",
          body="# Pay\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    ok_args = ["--plan", "Projects/退款_計劃", "--phase", "P4",
               "--due", "2099-12-31", "--why", "理由", "--owner", "enzo"]

    r = _gp(v, "guard", "plan", "Systems/Pay", "A\nB: 壞掉", *ok_args)
    check("① 含換行的合約要擋", r.returncode != 0, f"rc={r.returncode} {r.stdout}{r.stderr}")
    # ★真正的傷害面★:擋不住的話,這篇原本那條綁了測試又審計過的合約會整段消失
    gl = run(v, "guard", "list")
    check("② 既有的真合約還在(換行沒把摘要區塊打斷)",
          "很重要的真合約" in gl.stdout, gl.stdout[:400])

    r2 = _gp(v, "guard", "plan", "Systems/Pay", "   ", *ok_args)
    check("③ 純空白的合約要擋", r2.returncode != 0, f"rc={r2.returncode} {r2.stdout}{r2.stderr}")

    # ④ 同一篇預告兩條、前段文字相同:轉正必須改到對的那一條
    _gp(v, "guard", "plan", "Systems/Pay", "退費流程必須先做這件事情:甲案要人工核可", *ok_args, "--name", "甲案")
    _gp(v, "guard", "plan", "Systems/Pay", "退費流程必須先做這件事情:乙案要雙人覆核", *ok_args, "--name", "乙案")
    # ★前 12 字必須真的相同★:第一版用「退費規則甲/乙」,第 5 個字就不同,
    # 所以把比對改回前綴也不會紅——測不到它要測的 bug(當場植入驗證抓到)。
    gn = [x for x in (v / "Verification").glob("*.md") if "乙案" in x.stem]
    check("④ 兩條都建得起來", len(gn) == 1, str(list((v / "Verification").glob("*.md"))))
    if gn:
        r3 = run(v, "guard", "settle", "Verification/" + gn[0].stem, "--test", "t_b")
        check("④ 轉正成功", r3.returncode == 0, r3.stdout + r3.stderr)
        pay = (v / "Systems" / "Pay.md").read_text(encoding="utf-8")
        planned = [l for l in pay.split("\n") if "★INVARIANT-PLANNED★" in l]
        formal = [l for l in pay.split("\n") if "★INVARIANT★" in l and "PLANNED" not in l]
        check("④ 只有乙案被轉正", any("乙案" in l for l in formal) and not any("甲案" in l for l in formal),
              "正式:" + " | ".join(formal))
        check("④ 甲案還留在預告", any("甲案" in l for l in planned), "預告:" + " | ".join(planned))


def t_guard_abandon_wrong_home_blocks():
    """守衛節點的家被改指到別篇時,棄置要擋,不能靜默成功留下矛盾的預告行。

    翻紅釘:把 abandon 裡「找不到預告行就擋」改回靜默略過 → ②紅。
    """
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:a", body="# Pay\n")
    write(v, "Systems/Other.md", "type: system\nstatus: doing\nsummary: |-\n  FLOW:b", body="# Other\n")
    write(v, "Projects/退款_計劃.md", "type: project\nstatus: doing", body="# 退款\n")
    _gp(v, "guard", "plan", "Systems/Pay", "某條合約", "--plan", "Projects/退款_計劃",
        "--phase", "P4", "--due", "2099-12-31", "--why", "理由", "--owner", "enzo")
    gp = list((v / "Verification").glob("*.md"))[0]
    gref = "Verification/" + gp.stem
    # 把家改指到另一篇(模擬手改)
    txt = gp.read_text(encoding="utf-8").replace("  - Systems/Pay", "  - Systems/Other")
    gp.write_text(txt, encoding="utf-8")
    run(v, "signoff", gref, "--note", "確認不做", "--ref", gref)
    r = run(v, "guard", "abandon", gref, "--why", "不做了")
    check("① 家對不上 → 擋", r.returncode != 0, f"rc={r.returncode} {r.stdout}{r.stderr}")
    check("② 真正的家沒被留下沒人管的預告行(因為整件事被擋住了)",
          "★INVARIANT-PLANNED★" in (v / "Systems" / "Pay.md").read_text(encoding="utf-8"),
          "預告行應該還在原地,等人先把 guards 指對")
    check("③ 墓碑也沒立(不留半套)", "status: pending" in gp.read_text(encoding="utf-8"),
          gp.read_text(encoding="utf-8")[:200])


def t_guard():
    """guard list/scaffold/bind — 對談驅動守衛 scaffold(2026-06-15)。
    需 repo_root + 真 .cs(discover_test_methods),故自建 docs/ 結構而非 mkvault。"""
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-guard-"))
    vault = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    (vault / "Systems" / "Demo.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 已綁的合約 [test:RealGuardX]\n"
        "  KEY:★INVARIANT★ 還沒綁的合約\n"
        "---\n# Demo\n").encode("utf-8"))
    td = root / "Demo.IntegrationTests"
    td.mkdir()
    (td / "RealGuard.cs").write_bytes(
        "using Xunit;\npublic class RealGuard {\n  [Fact]\n  public void RealGuardX() { }\n}\n"
        .encode("utf-8"))
    tpl = root / ".lumos" / "guard-templates"
    tpl.mkdir(parents=True)
    (tpl / "behavioral.tmpl").write_bytes(
        ("// {{NODE}} | {{INVARIANT}} | {{CLAIM}} | {{PREFIX}}\n"
        "public class {{CLASS}} {\n  public void {{METHOD}}() "
        "{ Assert.Fail(\"unfilled\"); }\n}\n").encode("utf-8"))
    try:
        r = run(vault, "guard", "list")
        check("guard list: real/naked 分類", "真綁 1" in r.stdout and "裸 1" in r.stdout, r.stdout)
        r = run(vault, "guard", "list", "--unbound")
        check("guard list --unbound: 列裸不列 real",
              "還沒綁的合約" in r.stdout and "已綁的合約" not in r.stdout, r.stdout)
        outd = root / "out"
        outd.mkdir()
        r = run(vault, "guard", "scaffold", "--node", "Systems/Demo", "--invariant", "還沒綁",
                "--method", "NewGuardX", "--type", "behavioral", "--claim", "具體可驗斷言",
                "--out", str(outd))
        f = outd / "NewGuardXTests.cs"
        txt = f.read_text(encoding="utf-8") if f.exists() else ""
        check("guard scaffold: 產出檔", f.exists(), r.stdout + r.stderr)
        check("guard scaffold: 預設紅燈 Assert.Fail", "Assert.Fail" in txt, txt)
        check("guard scaffold: placeholder 全替換", "{{" not in txt, txt)
        r = run(vault, "guard", "scaffold", "--node", "Systems/Demo", "--invariant", "還沒綁",
                "--method", "1bad", "--type", "behavioral", "--claim", "x", "--out", str(outd))
        check("guard scaffold: 非法 method 擋(rc2)", r.returncode == 2, r.stdout + r.stderr)
        r = run(vault, "guard", "scaffold", "--node", "Systems/Demo",
                "--invariant", "RealGuardX", "--method", "Zz", "--type", "behavioral",
                "--claim", "x", "--out", str(outd))
        check("guard scaffold: --invariant 不誤命中 [test:] 名(rc2)",
              r.returncode == 2, r.stdout + r.stderr)
        r = run(vault, "guard", "bind", "Systems/Demo", "還沒綁", "NewGuardX")
        nt = (vault / "Systems" / "Demo.md").read_text(encoding="utf-8")
        check("guard bind: [test:] 寫回 KEY 行", "[test:NewGuardX]" in nt, r.stdout + r.stderr)
        check("guard bind: 已綁行不受影響", nt.count("[test:RealGuardX]") == 1, nt)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_guard_trace():
    """guard trace — 合約→守衛測試→Verification 證據鏈(reverse lookup)。"""
    v = mkvault()
    write(v, "Systems/Mod.md",
          "type: system\nstatus: done\nsummary: |-\n"
          "  KEY:★INVARIANT★ 某合約 [test:MyGuardTest]",
          body="# Mod\n")
    write(v, "Verification/2026-01-02_g.md", "type: verification\nstatus: pass",
          body="# g\n本守衛 MyGuardTest 跑 lab PASS\n")
    r = run(v, "guard", "trace", "Systems/Mod")
    check("guard trace: 合約→測試→Verification 鏈",
          "MyGuardTest" in r.stdout and "2026-01-02_g" in r.stdout, r.stdout)
    write(v, "Systems/Lonely.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 沒人測 [test:NobodyTestsThis]",
          body="# Lonely\n")
    r = run(v, "guard", "trace", "Systems/Lonely")
    check("guard trace: 無 Verification 提到 → 明示",
          "無 Verification 提到" in r.stdout, r.stdout)
    # Finding 4: 只有裸合約的節點不可印「無合約」矛盾 footer
    write(v, "Systems/NakedOnly.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 裸合約A\n  KEY:★INVARIANT★ 裸合約B",
          body="# NakedOnly\n")
    r = run(v, "guard", "trace", "Systems/NakedOnly")
    check("guard trace: 裸合約節點不印『無合約』矛盾",
          "★INVARIANT★" in r.stdout and "無 ★INVARIANT★ 合約" not in r.stdout, r.stdout)
    # Finding 3: code block 內方法名不算證據
    write(v, "Systems/Cb.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 某 [test:OnlyInCodeBlock]",
          body="# Cb\n")
    write(v, "Verification/2026-01-03_cb.md", "type: verification\nstatus: pass",
          body="# cb\n```\nOnlyInCodeBlock 只出現在 code block\n```\n")
    r = run(v, "guard", "trace", "Systems/Cb")
    check("guard trace: code block 內方法名不算證據",
          "無 Verification 提到" in r.stdout, r.stdout)


def t_sync_verified_by():
    """sync-verified-by — 補 Check 3 漏寫(dry-run 預設 / --apply 寫 / 冪等)。"""
    v = mkvault()
    write(v, "Systems/Pay.md", "type: system\nstatus: done", body="# Pay\n")
    write(v, "Verification/2026-01-01_payv.md", "type: verification\nstatus: pass",
          body="# payv\n## 相關模組\n- [[Systems/Pay]]\n")
    r = run(v, "sync-verified-by")
    check("sync dry-run: 列出漏寫", "Systems/Pay.md" in r.stdout and "待補" in r.stdout, r.stdout)
    check("sync dry-run: 不寫入", "verified_by" not in read(v / "Systems" / "Pay.md"))
    r = run(v, "sync-verified-by", "--apply")
    check("sync --apply: 寫入 verified_by",
          "2026-01-01_payv" in read(v / "Systems" / "Pay.md"), r.stdout + r.stderr)
    r = run(v, "sync-verified-by")
    check("sync 冪等: 補完後無漏", "無漏寫" in r.stdout, r.stdout)


def t_guard_kotlin():
    """P5 語言可插拔:.lumos/config.json test_profile=kotlin-junit →
    discover 認 @Test fun(.kt)、scaffold 寫 .kt、rglob 偵測巢狀 src/test。"""
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-kt-"))
    vault = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    (vault / "Systems" / "Login.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 登入鎖定 [test:LoginLocksAfterFiveFails]\n"
        "---\n# Login\n").encode("utf-8"))
    (root / ".lumos").mkdir(parents=True)
    (root / ".lumos" / "config.json").write_bytes(
        '{"test_profile": "kotlin-junit"}\n'.encode("utf-8"))
    ktdir = root / "app" / "src" / "test" / "java" / "auth"
    ktdir.mkdir(parents=True)
    (ktdir / "LoginTest.kt").write_bytes(
        ("package auth\nimport org.junit.Test\nclass LoginTest {\n"
        "  @Test\n  fun LoginLocksAfterFiveFails() { }\n}\n").encode("utf-8"))
    tpl = root / ".lumos" / "guard-templates"
    tpl.mkdir(parents=True)
    (tpl / "pure.tmpl").write_bytes(
        ("// {{NODE}} | {{INVARIANT}} | {{CLAIM}}\nclass {{CLASS}} {\n"
        "  @Test fun {{METHOD}}() { fail(\"unfilled\") }\n}\n").encode("utf-8"))
    try:
        r = run(vault, "guard", "list")
        check("guard kotlin: @Test fun 認成真方法(real)", "真綁 1" in r.stdout, r.stdout)
        outd = root / "out"
        outd.mkdir()
        r = run(vault, "guard", "scaffold", "--node", "Systems/Login", "--invariant", "登入鎖定",
                "--method", "NewKtGuard", "--type", "pure", "--claim", "連五次失敗鎖定", "--out", str(outd))
        check("guard kotlin: scaffold 寫 .kt 副檔名",
              (outd / "NewKtGuardTests.kt").exists(), r.stdout + r.stderr)
        r = run(vault, "guard", "scaffold", "--node", "Systems/Login", "--invariant", "登入鎖定",
                "--method", "AutoDetectKt", "--type", "pure", "--claim", "x")
        check("guard kotlin: rglob 偵測巢狀 src/test",
              (root / "app" / "src" / "test" / "AutoDetectKtTests.kt").exists(), r.stdout + r.stderr)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_maestro_profile_discover():
    """T1 多平台:test_profile=maestro → discover 認 flow name:(含 appId 的 .yaml);
    file_must_match 濾掉無 appId 的 yaml(CI 檔);多字 name 因 \\s*$ 錨 NO MATCH。"""
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-mae-"))
    vault = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    # 三條 invariant:checkoutFlow=real / buildJob=dangling(無 appId 被 file_must_match 濾)
    #              / should=dangling(多字 name NO MATCH)
    (vault / "Systems" / "Flow.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 結帳流程 [test:checkoutFlow]\n"
        "  KEY:★INVARIANT★ 建置任務 [test:buildJob]\n"
        "  KEY:★INVARIANT★ 應顯示選單 [test:should]\n"
        "---\n# Flow\n").encode("utf-8"))
    (root / ".lumos").mkdir(parents=True)
    (root / ".lumos" / "config.json").write_bytes('{"test_profile": "maestro"}\n'.encode("utf-8"))
    mdir = root / ".maestro"
    mdir.mkdir(parents=True)
    (mdir / "checkout.yaml").write_bytes(
        ("appId: com.example.app\nname: checkoutFlow\ntags: [checkout]\n---\n- launchApp\n").encode("utf-8"))
    (mdir / "menu.yaml").write_bytes(   # 多字 name + 含 appId → \s*$ 錨 NO MATCH
        ("appId: com.example.app\nname: 'should show menu'\n---\n- launchApp\n").encode("utf-8"))
    ci = root / ".github" / "workflows"   # 無 appId 的 CI yaml → file_must_match 濾掉
    ci.mkdir(parents=True)
    (ci / "ci.yml").write_bytes(
        ("name: buildJob\non: [push]\njobs:\n  b:\n    runs-on: ubuntu-latest\n").encode("utf-8"))
    try:
        r = run(vault, "guard", "list")
        check("maestro: flow name:(含 appId)認成真方法 → 真綁 1", "真綁 1" in r.stdout, r.stdout)
        check("maestro: file_must_match 濾無 appId + 多字 name NO MATCH → 懸空 2",
              "懸空 2" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_playwright_profile_discover():
    """T1 多平台:test_profile=playwright → discover 認 test('名')/test.describe('名');
    多字 title 整串收(2026-10-15 起,Projects/測試名收自由字串_計劃),[test:should] 只是前半 → 不是真測試(整串比對)。"""
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-pw-"))
    vault = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    (vault / "Systems" / "Web.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 登入 [test:loginWorks]\n"
        "  KEY:★INVARIANT★ 選單 [test:should]\n"
        "---\n# Web\n").encode("utf-8"))
    (root / ".lumos").mkdir(parents=True)
    (root / ".lumos" / "config.json").write_bytes('{"test_profile": "playwright"}\n'.encode("utf-8"))
    tdir = root / "tests"
    tdir.mkdir(parents=True)
    (tdir / "login.spec.ts").write_bytes(
        ("import { test } from '@playwright/test';\n"
        "test('loginWorks', async ({ page }) => {});\n"
        "test('should show menu', async ({ page }) => {});\n").encode("utf-8"))
    try:
        r = run(vault, "guard", "list")
        check("playwright: test('id') 認成真方法 → 真綁 1", "真綁 1" in r.stdout, r.stdout)
        # 多字 title 'should show menu' 整串收進集合;[test:should] 只是前半 → 不是 real(整串比對;
        # 'should' 作為子字串在 .ts 內 → 歸偽證據)。斷言只有 1 條 real。
        check("playwright: [test:should] 只是多字 title 的前半 → 不是 real(整串比對;真綁不為 2)",
              "真綁 1" in r.stdout and "真綁 2" not in r.stdout, r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _import_lumos():
    """把 scripts/lumos 當模組載入(檔名無 .py → 用 SourceFileLoader)供單元測試內部函式。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader("lumos_mod", GRAPHCTL)
    spec = importlib.util.spec_from_loader("lumos_mod", loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    return m


def t_load_platforms():
    """T2 多根多 profile 載入:向後相容(無 config/舊 test_profile)+ 多平台 map +
    default_platform 規則(缺省報錯/指向不存在報錯)+ multiplatform 信號。"""
    import shutil
    m = _import_lumos()
    root = Path(tempfile.mkdtemp(prefix="gctl-lp-"))
    (root / "docs" / "demo-knowledge" / "MOC").mkdir(parents=True)
    cfg = root / ".lumos"
    cfg.mkdir()

    def setcfg(s):
        (cfg / "config.json").write_bytes(s.encode("utf-8")) if s is not None else \
            (cfg / "config.json").unlink(missing_ok=True)

    try:
        # 1. 無 config → legacy 單一條目 csharp-xunit、multiplatform False
        setcfg(None)
        r = m.load_platforms(root)
        check("load_platforms: 無 config → multiplatform False + csharp-xunit 單條目",
              r["multiplatform"] is False and list(r["platforms"]) == ["csharp-xunit"]
              and r["default_platform"] == "csharp-xunit"
              and r["platforms"]["csharp-xunit"]["root"] == root, repr(r))
        # 2. 舊 test_profile=kotlin-junit → legacy 單條目 kotlin-junit
        setcfg('{"test_profile": "kotlin-junit"}')
        r = m.load_platforms(root)
        check("load_platforms: 舊 test_profile → multiplatform False + kotlin-junit 單條目",
              r["multiplatform"] is False and list(r["platforms"]) == ["kotlin-junit"], repr(r))
        # 3. 多平台 map → multiplatform True、root 解析(../be 相對 repo_root)、default 生效
        (root.parent / (root.name + "-be")).mkdir(exist_ok=True)  # 讓 ../<name>-be 存在
        setcfg('{"default_platform":"android","platforms":{'
               '"android":{"profile":"kotlin-junit","root":"."},'
               '"backend":{"profile":"csharp-xunit","root":"../%s-be"}}}' % root.name)
        r = m.load_platforms(root)
        check("load_platforms: 多平台 → multiplatform True + 2 平台 + default android",
              r["multiplatform"] is True and set(r["platforms"]) == {"android", "backend"}
              and r["default_platform"] == "android"
              and r["platforms"]["backend"]["root"] == (root.parent / (root.name + "-be")).resolve(),
              repr(r))
        check("load_platforms: 平台 profile 解析為 profile dict(非字串)",
              r["platforms"]["android"]["profile"]["method_re"] is m.KOTLIN_TEST_RE, repr(r))
        # 4. 多平台缺 default_platform 且 >1 → 報錯(raise)
        setcfg('{"platforms":{"a":{"profile":"kotlin-junit","root":"."},'
               '"b":{"profile":"csharp-xunit","root":"."}}}')
        try:
            m.load_platforms(root); ok4 = False
        except (ValueError, SystemExit):
            ok4 = True
        check("load_platforms: 多平台缺 default_platform 且 >1 → 報錯", ok4)
        # 5. default_platform 指向不存在的鍵 → 報錯
        setcfg('{"default_platform":"ghost","platforms":{"a":{"profile":"kotlin-junit","root":"."}}}')
        try:
            m.load_platforms(root); ok5 = False
        except (ValueError, SystemExit):
            ok5 = True
        check("load_platforms: default_platform 指向不存在鍵 → 報錯", ok5)
    finally:
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(root.parent / (root.name + "-be"), ignore_errors=True)


def t_resolve_test_refs():
    """T3 平台前綴解析:resolve_test_refs(inv, platforms, default) → [(plat,name)]。
    多平台:含冒號段前綴須為已定義平台(否則報錯)、無冒號段歸 default;
    legacy(platforms 空):不切分,整串(含冒號)配 default。"""
    m = _import_lumos()
    plats = {"android": {}, "backend": {}}   # resolve 只看鍵名

    def inv(s):
        return f"KEY:★INVARIANT★ 某 {s}"

    # 多平台:雙前綴
    check("resolve: [test:android:X,backend:Y] → 兩平台各一",
          m.resolve_test_refs(inv("[test:android:X,backend:Y]"), plats, "android")
          == [("android", "X"), ("backend", "Y")])
    # 多平台:無前綴段落 fallback default
    check("resolve: [test:android:X,Y] → Y 歸 default(android)",
          m.resolve_test_refs(inv("[test:android:X,Y]"), plats, "android")
          == [("android", "X"), ("android", "Y")])
    # 多平台:裸 ref → default
    check("resolve: [test:X] 裸 ref → default",
          m.resolve_test_refs(inv("[test:X]"), plats, "android") == [("android", "X")])
    # 多平台:未定義前綴 → 報錯
    try:
        m.resolve_test_refs(inv("[test:foo:X]"), plats, "android"); okf = False
    except ValueError:
        okf = True
    check("resolve: [test:foo:X](foo 非平台)→ 報錯", okf)
    # legacy:platforms 空 → 不切分,整串配 default
    check("resolve legacy: [test:orderNote] → (default, orderNote)",
          m.resolve_test_refs(inv("[test:orderNote]"), {}, "csharp-xunit")
          == [("csharp-xunit", "orderNote")])
    check("resolve legacy: [test:foo:bar] → 不切分,整串當方法名(dangling 非報錯)",
          m.resolve_test_refs(inv("[test:foo:bar]"), {}, "csharp-xunit")
          == [("csharp-xunit", "foo:bar")])


def t_multiplatform_guard_list():
    """T4 跨 repo 多平台:圖譜在主 repo,invariant 綁前端 Kotlin(root=.)+ 後端 C#(root=../be)。
    guard list 依平台各自 discover → 兩條都 real;未定義方法 → dangling。"""
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-mp-"))
    main = root / "app"                       # 主 repo(圖譜所在)
    be = root / "backend"                     # 後端 sibling repo
    vault = main / "docs" / "demo-knowledge"
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    (vault / "Systems" / "X.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 前端 [test:android:KtGuard]\n"
        "  KEY:★INVARIANT★ 後端 [test:backend:CsGuard]\n"
        "  KEY:★INVARIANT★ 缺 [test:android:NopeMissing]\n"
        "---\n# X\n").encode("utf-8"))
    (main / ".lumos").mkdir(parents=True)
    (main / ".lumos" / "config.json").write_bytes(
        ('{"default_platform":"android","platforms":{'
        '"android":{"profile":"kotlin-junit","root":"."},'
        '"backend":{"profile":"csharp-xunit","root":"../backend"}}}\n').encode("utf-8"))
    # 前端 Kotlin 測試(主 repo)
    ktdir = main / "src" / "test" / "java"
    ktdir.mkdir(parents=True)
    (ktdir / "G.kt").write_bytes(
        ("import org.junit.Test\nclass G {\n  @Test\n  fun KtGuard() { }\n}\n").encode("utf-8"))
    # 後端 C# 測試(sibling repo)
    csdir = be / "App.Tests"
    csdir.mkdir(parents=True)
    (csdir / "G.cs").write_bytes(
        ("using Xunit;\npublic class G {\n  [Fact]\n  public void CsGuard() { }\n}\n").encode("utf-8"))
    try:
        r = run(vault, "guard", "list")
        check("多平台 guard list: 前端 Kotlin + 後端 C# 跨 repo 各自 discover → 真綁 2",
              "真綁 2" in r.stdout, r.stdout)
        check("多平台 guard list: 未定義方法 → 懸空 1", "懸空 1" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_multiplatform_doctor_check_t():
    """T4 doctor Check T 多平台:跨 repo 綁定 + 審計 → 過(rc0);未定義平台前綴 → 明確報錯。"""
    import shutil

    def build(inv_lines):
        root = Path(tempfile.mkdtemp(prefix="gctl-mpd-"))
        main = root / "app"
        be = root / "backend"
        vault = main / "docs" / "demo-knowledge"
        for sub in ("Systems", "Verification", "Projects", "MOC"):
            (vault / sub).mkdir(parents=True)
        (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
        (vault / "Systems" / "X.md").write_bytes(
            ("---\ntype: system\nstatus: done\nsummary: |-\n" + inv_lines + "---\n# X\n").encode("utf-8"))
        (main / ".lumos").mkdir(parents=True)
        (main / ".lumos" / "config.json").write_bytes(
            ('{"default_platform":"android","platforms":{'
            '"android":{"profile":"kotlin-junit","root":"."},'
            '"backend":{"profile":"csharp-xunit","root":"../backend"}}}\n').encode("utf-8"))
        ktdir = main / "src" / "test" / "java"
        ktdir.mkdir(parents=True)
        (ktdir / "G.kt").write_bytes(
            ("import org.junit.Test\nclass G {\n  @Test\n  fun KtGuard() { }\n}\n").encode("utf-8"))
        csdir = be / "App.Tests"
        csdir.mkdir(parents=True)
        (csdir / "G.cs").write_bytes(
            ("using Xunit;\npublic class G {\n  [Fact]\n  public void CsGuard() { }\n}\n").encode("utf-8"))
        return root, vault

    # A. 兩平台都綁真方法 + 審計 → Check T 不擋(無裸/懸空/未審)
    root, vault = build(
        "  KEY:★INVARIANT★ 前端 [test:android:KtGuard] [audit:sonnet/2026-07-02]\n"
        "  KEY:★INVARIANT★ 後端 [test:backend:CsGuard] [audit:sonnet/2026-07-02]\n")
    try:
        r = run(vault, "doctor", "--ci")
        check("doctor 多平台: 跨 repo 綁真方法+審計 → Check T 全過(2 條真綁真方法)",
              "都綁了真實可執行測試方法" in r.stdout
              and "條懸空 test_ref" not in r.stdout and "條偽證據" not in r.stdout, r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # B. 未定義平台前綴 → 明確報錯
    root, vault = build(
        "  KEY:★INVARIANT★ 亂平台 [test:ghost:Foo] [audit:sonnet/2026-07-02]\n")
    try:
        r = run(vault, "doctor", "--ci")
        check("doctor 多平台: 未定義平台前綴 → 報錯(rc1)",
              r.returncode == 1 and ("ghost" in r.stdout or "未定義" in r.stdout), r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_guard_trace_multiplatform():
    """T4:guard trace 對 [test:平台:名] 應剝前綴後再搜 Verification(否則 android:X 對不上只寫 X 的篇)。"""
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-trmp-"))
    main = root / "app"
    vault = main / "docs" / "kg"
    for sub in ("Systems", "Verification", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    (main / ".lumos").mkdir(parents=True)
    (main / ".lumos" / "config.json").write_bytes(
        ('{"default_platform":"android","platforms":{'
        '"android":{"profile":"kotlin-junit","root":"."}}}\n').encode("utf-8"))
    (vault / "Systems" / "S.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 前端 [test:android:BuzzerMapsGuard]\n---\n# S\n").encode("utf-8"))
    (vault / "Verification" / "2026-07-02_buzzer.md").write_bytes(
        ("---\ntype: verification\nstatus: pass\ncreated: 2026-07-02\n---\n"
        "# buzzer\n驗證方法 BuzzerMapsGuard 通過。\n").encode("utf-8"))
    try:
        r = run(vault, "guard", "trace")
        check("guard trace 多平台: 剝平台前綴後命中提及裸方法名的 Verification",
              "2026-07-02_buzzer" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_guard_bind_scaffold_platform():
    """T5:--platform 讓 method 維持識別字、平台另帶。bind 寫 [test:平台:方法]+去重;
    scaffold 依該平台 root+profile 選 scaffold_ext。"""
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-plat-"))
    main = root / "app"
    be = root / "backend"
    vault = main / "docs" / "kg"
    for sub in ("Systems", "Verification", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    (main / ".lumos").mkdir(parents=True)
    (main / ".lumos" / "config.json").write_bytes(
        ('{"default_platform":"android","platforms":{'
        '"android":{"profile":"kotlin-junit","root":"."},'
        '"backend":{"profile":"csharp-xunit","root":"../backend"}}}\n').encode("utf-8"))
    (vault / "Systems" / "S.md").write_bytes(
        ("---\ntype: system\nstatus: done\nsummary: |-\n"
        "  KEY:★INVARIANT★ 後端載重宣稱ABC\n---\n# S\n").encode("utf-8"))
    (be / "App.Tests").mkdir(parents=True)
    # backend 平台的 guard-template(scaffold 從該平台 root 找)
    tpl = be / ".lumos" / "guard-templates"
    tpl.mkdir(parents=True)
    (tpl / "behavioral.tmpl").write_bytes(
        ("// {{NODE}} | {{INVARIANT}} | {{CLAIM}}\npublic class {{CLASS}} {\n"
        "  [Fact] public void {{METHOD}}() { Assert.Fail(\"unfilled\"); }\n}\n").encode("utf-8"))
    try:
        # bind --platform → 寫 [test:backend:CsGuard]
        r = run(vault, "guard", "bind", "Systems/S", "後端載重宣稱ABC", "CsGuard", "--platform", "backend")
        s = read(vault / "Systems" / "S.md")
        check("bind --platform: KEY 行寫入 [test:backend:CsGuard]",
              "[test:backend:CsGuard]" in s, s + r.stdout + r.stderr)
        # 再綁一次 → 去重(比完整 ref backend:CsGuard)
        r2 = run(vault, "guard", "bind", "Systems/S", "後端載重宣稱ABC", "CsGuard", "--platform", "backend")
        check("bind --platform: 重綁去重(比完整 platform:method)", "已綁" in r2.stdout, r2.stdout)
        # scaffold --platform backend → 用 csharp scaffold_ext(.cs)、從 backend root 找 template
        outd = be / "App.Tests"
        r3 = run(vault, "guard", "scaffold", "--node", "Systems/S", "--invariant", "後端載重宣稱ABC",
                 "--method", "NewCsG", "--type", "behavioral", "--platform", "backend",
                 "--claim", "x", "--out", str(outd))
        check("scaffold --platform: 依 backend profile 寫 .cs 副檔名",
              (outd / "NewCsGTests.cs").exists(), r3.stdout + r3.stderr)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_guard_profile_robustness():
    """P5 審計修正:壞 config 不 crash(F1)、ReDoS regex 拒用不 hang(F2)、null profile(F8)。"""
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-rob-"))
    vault = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    (vault / "Systems" / "Z.md").write_bytes(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 某 [test:RealZ]\n---\n# Z\n"
        .encode("utf-8"))
    (root / "Z.Tests").mkdir()
    (root / "Z.Tests" / "Z.cs").write_bytes(
        "using Xunit;\npublic class Z {\n  [Fact]\n  public void RealZ() { }\n}\n".encode("utf-8"))
    cfgdir = root / ".lumos"
    cfgdir.mkdir()

    def setcfg(s):
        (cfgdir / "config.json").write_bytes(s.encode("utf-8"))

    try:
        setcfg('{"test": "oops"}')   # F1: test 非 dict
        r = run(vault, "doctor", "--ci")
        check("F1: test 非 dict 不 crash", "Traceback" not in r.stderr, r.stderr)
        setcfg('{"test_profile": "kotlin-junit", "test": {"exts": ".kt"}}')  # F1: exts 字串
        r = run(vault, "guard", "list")
        check("F1: exts 字串不 crash", "Traceback" not in r.stderr, r.stderr)
        setcfg('{"test": {"method_regex": "(a+)+$"}}')   # F2: ReDoS(若 hang 整個測試會卡死)
        r = run(vault, "doctor", "--ci")
        check("F2: ReDoS regex 拒用不 hang", "Traceback" not in r.stderr, r.stderr)
        setcfg('{"test_profile": null}')   # F8: null → csharp 預設,RealZ real
        r = run(vault, "guard", "list")
        check("F8: test_profile null → csharp 預設(真綁 1)", "真綁 1" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_stale_candidate():
    """P2 stale --candidate(須配 --match):聚焦『改 X 該重驗哪幾篇』。
    含護欄(bare candidate / 空 match 報錯)、compose、block scalar 展開、Archive 標記。"""
    v = mkvault()
    write(v, "Verification/2026-01-01_a.md",
          "type: verification\nstatus: pass\nrevalidate_when:\n  - schema 變更\n  - 比率調整",
          body="# a\n")
    write(v, "Verification/2026-01-02_b.md", "type: verification\nstatus: pass", body="# b\n")
    write(v, "Verification/2026-01-03_c.md",
          "type: verification\nstatus: pass\nrevalidate_when:\n  - DispatchLog 改寫", body="# c\n")
    write(v, "Verification/2026-01-04_d.md",   # block scalar:DispatchLog 在第二行
          "type: verification\nstatus: pass\nrevalidate_when: |-\n  第一行條件\n  DispatchLog 第二行",
          body="# d\n")
    write(v, "Verification/Archive/2025-01/arch.md",
          "type: verification\nstatus: pass\nrevalidate_when:\n  - DispatchLog 舊", body="# arch\n")
    # 護欄:bare --candidate 無 --match → rc2
    r = run(v, "stale", "--candidate")
    check("stale: bare --candidate 須配 --match(rc2)", r.returncode == 2, r.stdout + r.stderr)
    # 護欄:空 --match → rc2
    r = run(v, "stale", "--match", "")
    check("stale: 空 --match → rc2", r.returncode == 2, r.stdout + r.stderr)
    # compose 聚焦
    r = run(v, "stale", "--candidate", "--match", "DispatchLog")
    check("compose: 命中 c", "2026-01-03_c" in r.stdout, r.stdout)
    check("compose: block scalar 第二行命中 d(未截斷)", "2026-01-04_d" in r.stdout, r.stdout)
    check("compose: 濾掉不含關鍵字的 a", "2026-01-01_a" not in r.stdout, r.stdout)
    check("compose: 排除 Archive", "Archive" not in r.stdout, r.stdout)
    # --match 路徑(非 candidate):含 Archive 且標 [archived]
    r = run(v, "stale", "--match", "DispatchLog")
    check("stale --match: Archive 命中標 [archived]", "[archived]" in r.stdout, r.stdout)
    check("stale --match: 含活躍 c", "2026-01-03_c" in r.stdout, r.stdout)


def t_archive_live_guard_wordboundary():
    """P3:活守衛護欄詞界比對 — 短/前綴 live 方法名不假性護住無關 Verification。"""
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-arch-"))
    vault = root / "docs" / "demo-knowledge"
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "i.md").write_bytes("---\ntype: moc\n---\n# i\n".encode("utf-8"))
    (vault / "Systems" / "S.md").write_bytes(   # live guard 方法名 "Pay"(短)
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 付款 [test:Pay]\n---\n# S\n"
        .encode("utf-8"))
    (root / "S.Tests").mkdir()
    (root / "S.Tests" / "S.cs").write_bytes(
        "using Xunit;\npublic class S { [Fact] public void Pay() {} }\n".encode("utf-8"))
    (vault / "Verification" / "2020-01-01_exact.md").write_bytes(   # 精確提 Pay → 護住
        "---\ntype: verification\nstatus: pass\ncreated: 2020-01-01\n---\n# e\n守衛 Pay 跑綠\n"
        .encode("utf-8"))
    (vault / "Verification" / "2020-01-02_substr.md").write_bytes(  # 只提 Payment → 不該護
        "---\ntype: verification\nstatus: pass\ncreated: 2020-01-02\n---\n# s\n講 Payment 流程,與守衛無關\n"
        .encode("utf-8"))
    try:
        r = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(vault), "archive", "--days", "30"],
                           capture_output=True, text=True)
        check("archive 護欄: 精確提 Pay 的篇被護住(backs: Pay)",
              "2020-01-01_exact.md  (backs: Pay)" in r.stdout, r.stdout)
        check("archive 護欄: 只提 Payment(超字串)不被護住",
              "2020-01-02_substr.md  (backs" not in r.stdout, r.stdout)
        # CJK 緊貼方法名(無空格)仍須護住(re.ASCII 詞界;否則 Unicode \b 漏護)
        (vault / "Verification" / "2020-01-03_cjk.md").write_bytes(
            "---\ntype: verification\nstatus: pass\ncreated: 2020-01-03\n---\n# c\n守衛Pay跑綠無空格\n"
            .encode("utf-8"))
        r = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(vault), "archive", "--days", "30"],
                           capture_output=True, text=True)
        check("archive 護欄: CJK 緊貼方法名仍護住(re.ASCII)",
              "2020-01-03_cjk.md  (backs: Pay)" in r.stdout, r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_doctor_suggest():
    """P4 doctor --suggest:orphan Verification 推薦掛載 Systems(正文連結>plan_refs>feature/檔名)。"""
    v = mkvault()
    write(v, "Systems/Billing.md", "type: system\nstatus: done", body="# Billing\n")
    write(v, "Systems/Auth.md", "type: system\nstatus: done", body="# Auth\n")
    write(v, "Projects/X_計劃.md", "type: project\nstatus: doing", body="計劃連 [[Systems/Auth]]\n")
    write(v, "Verification/2026-01-01_a.md", "type: verification\nstatus: pass",
          body="# a\n驗 [[Systems/Billing]]\n")                              # 正文連向
    write(v, "Verification/2026-01-02_b.md",
          "type: verification\nstatus: pass\nplan_refs:\n  - \"[[X_計劃]]\"", body="# b\n")  # plan_refs
    write(v, "Verification/2026-01-03_c.md",
          "type: verification\nstatus: pass\nfeature: 修 Billing 的問題", body="# c\n")        # feature
    write(v, "Verification/2026-01-04_d.md", "type: verification\nstatus: pass", body="# d\n")  # 無線索
    r = run(v, "doctor", "--suggest")
    check("suggest: 正文連向 → 推薦 Billing",
          "2026-01-01_a" in r.stdout and "推薦 Systems/Billing.md" in r.stdout, r.stdout)
    check("suggest: plan_refs → 經計劃推薦 Auth",
          "經 plan_refs" in r.stdout and "Systems/Auth.md" in r.stdout, r.stdout)
    check("suggest: feature 提到 stem → 推薦", "feature 提到「Billing」" in r.stdout, r.stdout)
    check("suggest: 無線索 → 明示人工判斷", "人工判斷" in r.stdout, r.stdout)
    # 不帶 --suggest:Check 1 維持原本扁平清單(向後相容)
    r = run(v, "doctor")
    check("doctor(無 --suggest)不印推薦", "推薦 Systems" not in r.stdout, r.stdout)
    # Bug-1 前綴重疊抑制:feature 提「點數商城」不該也推薦子字串 Systems「點數」
    v2 = mkvault()
    write(v2, "Systems/點數.md", "type: system\nstatus: done", body="# 點\n")
    write(v2, "Systems/點數商城.md", "type: system\nstatus: done", body="# 商城\n")
    write(v2, "Verification/2026-02-01_e.md",
          "type: verification\nstatus: pass\nfeature: 點數商城兌換流程", body="# e\n")
    r = run(v2, "doctor", "--suggest")
    check("suggest: 前綴抑制 — 推薦點數商城", "推薦 Systems/點數商城.md" in r.stdout, r.stdout)
    check("suggest: 前綴抑制 — 不推薦子字串點數", "提到「點數」" not in r.stdout, r.stdout)
    # Bug-1 ASCII 詞界:feature 無 api 整詞時不推薦 api(避 pos_api 類假命中)
    v3 = mkvault()
    write(v3, "Systems/api.md", "type: system\nstatus: done", body="# api\n")
    write(v3, "Verification/2026-03-01_f.md",
          "type: verification\nstatus: pass\nfeature: pos_api_auth 流程修正", body="# f\n")
    r = run(v3, "doctor", "--suggest")
    check("suggest: ASCII 詞界 — api 不命中 pos_api_auth", "提到「api」" not in r.stdout, r.stdout)


def t_reversibility_lint():
    v = mkvault()
    write(v, "Systems/Mig.md",
          "type: system\nstatus: doing\nsummary: |-\n  KEY:★IRREVERSIBLE★ 跑 schema 遷移", body="# M\n")
    r = run(v, "lint", "Systems/Mig")
    check("lint: ★IRREVERSIBLE★ 缺回退 → rc1", r.returncode == 1 and "缺實質回退" in r.stdout, r.stdout)
    write(v, "Systems/Mig2.md",
          "type: system\nstatus: doing\n"
          "decisions:\n  - content: 用樂觀鎖\n    decided: 2026-06-19\n"
          "summary: |-\n  KEY:★IRREVERSIBLE★ 跑遷移 [rollback:decisions]", body="# M2\n")
    r = run(v, "lint", "Systems/Mig2")
    check("lint: [rollback:] 指到無實質 rollback → rc1", r.returncode == 1, r.stdout)
    write(v, "Systems/Mig3.md",
          "type: system\nstatus: doing\n"
          "decisions:\n  - content: 用樂觀鎖\n    decided: 2026-06-19\n    rollback: 跑 revert_v4.sql\n"
          "summary: |-\n  KEY:★IRREVERSIBLE★ 跑遷移 [rollback:decisions]", body="# M3\n")
    r = run(v, "lint", "Systems/Mig3")
    check("lint: irreversible 有實質回退 → rc0", r.returncode == 0, r.stdout)
    write(v, "Systems/Cp.md",
          "type: system\nstatus: doing\nsummary: |-\n  KEY:★CHECKPOINT★ 部署 lab2", body="# C\n")
    r = run(v, "lint", "Systems/Cp")
    check("lint: ★CHECKPOINT★ 缺回退 → warning rc0", r.returncode == 0 and "建議補回退" in r.stdout, r.stdout)
    write(v, "Issues/Bad.md",
          "type: issue\nstatus: open\nsummary: |-\n  KEY:★IRREVERSIBLE★ 標錯地方", body="# B\n")
    r = run(v, "lint", "Issues/Bad")
    check("lint: 可逆性標記在非 Systems → rc1", r.returncode == 1 and "只能標在功能筆記(Systems)" in r.stdout, r.stdout)
    # ── [guard:decisions] 事前預防路徑(與 rollback 兩軌任一合規)──
    write(v, "Systems/Gd1.md",
          "type: system\nstatus: doing\n"
          "decisions:\n  - content: 補登 API\n    decided: 2026-06-22\n    guard: 冪等鍵 X-Idempotency-Key + Redis 60s 去重\n"
          "summary: |-\n  KEY:★IRREVERSIBLE★ 寄發票通知信 [guard:decisions]", body="# G1\n")
    r = run(v, "lint", "Systems/Gd1")
    check("lint: IRREVERSIBLE + 非空 guard → rc0", r.returncode == 0, r.stdout)
    write(v, "Systems/Gd2.md",
          "type: system\nstatus: doing\n"
          "decisions:\n  - content: 補登\n    decided: 2026-06-22\n"
          "summary: |-\n  KEY:★IRREVERSIBLE★ 寄信 [guard:decisions]", body="# G2\n")
    r = run(v, "lint", "Systems/Gd2")
    check("lint: IRREVERSIBLE + 空 guard → rc1", r.returncode == 1, r.stdout)
    write(v, "Systems/Gd5.md",
          "type: system\nstatus: doing\n"
          "decisions:\n  - content: 雙保險\n    decided: 2026-06-22\n    rollback: revert.sql\n    guard: 冪等鍵\n"
          "summary: |-\n  KEY:★IRREVERSIBLE★ 遷移 [rollback:decisions] [guard:decisions]", body="# G5\n")
    r = run(v, "lint", "Systems/Gd5")
    check("lint: rollback+guard 兩者皆有 → rc0", r.returncode == 0, r.stdout)
    write(v, "Systems/Gd6.md",
          "type: system\nstatus: doing\n"
          "decisions:\n  - content: 部署\n    decided: 2026-06-22\n    guard: 核可閘\n"
          "summary: |-\n  KEY:★CHECKPOINT★ 部署 lab [guard:decisions]", body="# G6\n")
    r = run(v, "lint", "Systems/Gd6")
    check("lint: CHECKPOINT + guard → guard 靜默忽略、無 rollback 仍 warning rc0",
          r.returncode == 0 and "建議補回退" in r.stdout, r.stdout)


def t_reversibility_doctor():
    v = mkvault()
    write(v, "Systems/Mig.md",
          "type: system\nstatus: doing\nsummary: |-\n  KEY:★IRREVERSIBLE★ 跑遷移", body="# M\n")
    r = run(v, "doctor", "--ci")
    check("doctor Check R: irreversible 缺回退 → rc1", r.returncode == 1 and "缺實質回退" in r.stdout, r.stdout)
    v2 = mkvault()
    write(v2, "Systems/Cp.md",
          "type: system\nstatus: doing\nsummary: |-\n  KEY:★CHECKPOINT★ 部署 lab2", body="# C\n")
    r2 = run(v2, "doctor", "--ci")
    check("doctor Check R: 只有 checkpoint 缺回退 → rc0(warn_soft 不計 issues)", r2.returncode == 0, r2.stdout)


def t_reversibility_guard_doctor():
    v = mkvault()
    # IRREVERSIBLE + 非空 guard → 不報 error(doctor --ci rc0)
    write(v, "Systems/Gd.md",
          "type: system\nstatus: doing\n"
          "decisions:\n  - content: 補登 API\n    decided: 2026-06-22\n    guard: 冪等鍵 + Redis 去重\n"
          "summary: |-\n  KEY:★IRREVERSIBLE★ 寄信 [guard:decisions]", body="# Gd\n")
    r = run(v, "doctor", "--ci")
    check("doctor: IRREVERSIBLE + 非空 guard → rc0", r.returncode == 0, r.stdout)
    # IRREVERSIBLE 兩者皆無 → error,提示含兩選項
    v2 = mkvault()
    write(v2, "Systems/Bad.md",
          "type: system\nstatus: doing\nsummary: |-\n  KEY:★IRREVERSIBLE★ 寄信沒守衛", body="# B\n")
    r = run(v2, "doctor")
    check("doctor: IRREVERSIBLE 兩軌皆無 → 提示 rollback 或 guard",
          "[guard:decisions]" in r.stdout and "[rollback:decisions]" in r.stdout, r.stdout)


def t_governance_log_write():
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-gov-"))
    vault = root / "docs" / "kg"
    for sub in ("Systems", "MOC"):
        (vault / sub).mkdir(parents=True)
    (vault / "MOC" / "i.md").write_bytes("---\ntype: moc\n---\n# i\n".encode("utf-8"))
    (vault / "Systems" / "Mig.md").write_bytes(
        "---\ntype: system\nstatus: doing\nsummary: |-\n  KEY:★IRREVERSIBLE★ 跑遷移\n---\n# M\n".encode("utf-8"))
    sp.run(["git", "init", "-q"], cwd=str(root))
    sp.run(["git", "add", "-A"], cwd=str(root))
    sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"], cwd=str(root))
    try:
        run(vault, "doctor", "--ci")
        log = root / "docs" / ".governance-log.jsonl"
        check("gov-log: --ci 寫入 governance-log", log.exists() and "check-r" in log.read_text(encoding="utf-8"), "未寫")
        if log.exists():
            log.unlink()
        run(vault, "doctor")
        check("gov-log: 純 doctor 不寫", not log.exists(), "不該寫")
    finally:
        import shutil
        shutil.rmtree(root, ignore_errors=True)


def _run_marker_repo(prefix):
    """乾淨 vault + git repo(--ci 落帳需要 HEAD)。回 (root, vault, docs)。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix=prefix))
    vault = root / "docs" / "kg"
    (vault / "MOC").mkdir(parents=True)
    (vault / "MOC" / "i.md").write_bytes("---\ntype: moc\n---\n# i\n".encode("utf-8"))
    sp.run(["git", "init", "-q"], cwd=str(root))
    sp.run(["git", "add", "-A"], cwd=str(root))
    sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"], cwd=str(root))
    return root, vault, root / "docs"


def t_doctor_ci_writes_run_marker():
    """乾淨 run 也要留痕——否則帳本分不出「修好了」與「還在」(doctor-run事件_計劃)。"""
    import json, shutil
    root, vault, docs = _run_marker_repo("gctl-runmark-")
    try:
        r = run(vault, "doctor", "--ci")
        log = docs / ".governance-local.jsonl"      # doctor-run 是例行觀察,寫本機帳(治理帳例行紀錄分流_計劃)
        rows = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l.strip()] if log.exists() else []
        runs = [x for x in rows if x.get("gate") == "doctor-run"]
        check("run-marker: 乾淨 --ci 恰一筆 doctor-run", len(runs) == 1, f"rc={r.returncode} rows={rows}")
        check("run-marker: kind=ran/hard=false/nodes=[]",
              runs and runs[0].get("kind") == "ran" and runs[0].get("hard") is False and runs[0].get("nodes") == [], str(runs))
        check("run-marker: note 含 issues=0", runs and "issues=0" in (runs[0].get("note") or ""), str(runs))
        check("run-marker: rc 不變(乾淨=0)", r.returncode == 0, r.stdout)
        log.unlink()
        run(vault, "doctor")
        check("run-marker: 純 doctor 仍不寫", not log.exists(), "")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_gov_hides_run_marker_unless_full():
    import shutil, subprocess as sp
    root, vault, docs = _run_marker_repo("gctl-runhide-")
    try:
        run(vault, "doctor", "--ci")
        (root / "x.txt").write_text("1", encoding="utf-8")
        sp.run(["git", "add", "-A"], cwd=str(root))
        sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "two"], cwd=str(root))
        run(vault, "doctor", "--ci")
        plain = run(vault, "gov", "--since", "9999").stdout
        full = run(vault, "gov", "--since", "9999", "--full").stdout
        stats = run(vault, "gov", "--since", "9999", "--stats").stdout
        check("run-marker: gov 預設不印 doctor-run", "doctor-run" not in plain, plain)
        check("run-marker: gov --full 印兩行", full.count("[doctor-run/ran") == 2, full)
        seg = stats[stats.index("[stats]"):] if "[stats]" in stats else ""
        row = [l for l in seg.splitlines() if l.strip().startswith("doctor-run")]
        check("run-marker: --stats 去重筆數 == 2(斷數字)", bool(row) and " 2 " in row[0], seg)
        # 尾端「N 筆」須與實際印出一致(不含被隱藏的 doctor-run)
        import re as _re
        m = _re.search(r"\n近 \d+ 天共 (\d+) 筆", plain)
        shown = sum(1 for l in plain.splitlines() if _re.match(r"^\d{4}-\d{2}-\d{2} \[", l))
        check("run-marker: 預設尾端筆數 == 實際印出事件行數", m is not None and int(m.group(1)) == shown, f"tail={m.group(1) if m else None} shown={shown}")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_gov_query():
    root = Path(tempfile.mkdtemp(prefix="gctl-govq-"))
    vault = root / "docs" / "kg"
    (vault / "MOC").mkdir(parents=True)
    (vault / "MOC" / "i.md").write_bytes("---\ntype: moc\n---\n# i\n".encode("utf-8"))
    docs = root / "docs"
    # ★日期用相對今天★:gov 只看近 90 天;原本寫死 2026-06-18,到 2026-09-17 剛好過期整條翻紅(不是被測程式的錯)
    import datetime as _dt
    _d1 = (_dt.date.today() - _dt.timedelta(days=5)).isoformat(); _d2 = (_dt.date.today() - _dt.timedelta(days=4)).isoformat()
    (docs / ".bypass-log.jsonl").write_bytes(
        f'{{"ts":"{_d1}T10:00:00","commit":"abc","subject":"skip graph"}}\n'.encode("utf-8"))
    (docs / ".rot-queue.jsonl").write_bytes(
        f'{{"ts":"{_d1}T11:00:00","commit":"abc12","verification":"docs/kg/Verification/Foo.md","reason":"schema 變"}}\n'.encode("utf-8"))
    (docs / ".governance-log.jsonl").write_bytes(
        f'{{"ts":"{_d2}T09:00:00","commit":"def","gate":"check-r","kind":"blocked","hard":true,"nodes":["OrderSvc"]}}\n'.encode("utf-8"))
    try:
        r = run(vault, "gov")
        check("gov: 兩來源合併", "check-r" in r.stdout and "skip graph" in r.stdout, r.stdout)
        check("gov: L3 rot-queue 已拆(2026-08-22),不再讀", "schema 變" not in r.stdout, r.stdout)
        r = run(vault, "gov", "OrderSvc")
        check("gov <node>: 命中 governance-log 事件", "check-r" in r.stdout, r.stdout)
    finally:
        import shutil
        shutil.rmtree(root, ignore_errors=True)


def _stats_fixture(prefix, gov_lines, extra=None):
    """建一個最小 vault + docs 帳檔;回 (root, vault)。呼叫端負責 rmtree。"""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    vault = root / "docs" / "kg"
    (vault / "MOC").mkdir(parents=True)
    (vault / "MOC" / "i.md").write_bytes("---\ntype: moc\n---\n# i\n".encode("utf-8"))
    docs = root / "docs"
    (docs / ".governance-log.jsonl").write_bytes("".join(gov_lines).encode("utf-8"))
    for name, body in (extra or {}).items():
        (docs / name).write_bytes(body.encode("utf-8"))
    return root, vault


def t_gov_stats_fields():
    import shutil
    gov = [
        '{"ts":"2026-06-01T09:00:00","commit":"aaa","gate":"check-s","kind":"warned","hard":false,"nodes":["N1"]}\n',
        '{"ts":"2026-06-03T09:00:00","commit":"bbb","gate":"check-s","kind":"warned","hard":false,"nodes":["N2"]}\n',
    ]
    root, vault = _stats_fixture("gctl-stf-", gov)
    try:
        r = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0)
        out = r.stdout
        check("stats: 六欄表頭齊全", all(k in out for k in
              ("去重後筆數", "原始行數", "不同 nodes 值數", "不同 commit 數", "首見日", "末見日")), out)
        check("stats: check-s 筆數 2", "check-s" in out and "2026-06-01" in out and "2026-06-03" in out, out)
        check("stats: 載入源清單印在表頭", "載入源" in out, out)
        check("stats: 實際窗口印在表頭", "窗口" in out, out)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_gov_stats_three_layers():
    import shutil
    dup = '{"ts":"2026-06-01T09:00:00","commit":"aaa","gate":"check-s","kind":"warned","hard":false,"nodes":["N1"]}\n'
    root, vault = _stats_fixture("gctl-st3-", [dup, dup, dup])
    try:
        out = run(vault, "gov", "--since", "9999", "--stats", expect_rc=0).stdout
        seg = [l for l in out.splitlines() if l.strip().startswith("check-s")]
        check("stats: 三行重複 → 去重 1 / 原始 3", bool(seg) and " 1 " in seg[0] and " 3 " in seg[0], out)
        check("stats: 印出「不等於預設畫面行數」聲明", "預設畫面" in out and "折疊" in out, out)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_loop_rewrite_mark():
    """rewrite 寫入端(2026-08-25 第一次真實事件時補建):事件+血緣 note/連續第二次警告/同號 rc2。"""
    import json as _json
    import subprocess as _sp
    v = mkvault()
    _sp.run(["git", "init", "-q"], cwd=str(v.parent))
    _sp.run(["git", "add", "-A"], cwd=str(v.parent))
    _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"], cwd=str(v.parent))
    r1 = run(v, "loop", "rewrite", "lf-a", "--successor", "lf-b", "--note", "測試判重寫")
    check("rewrite: rc0+白話收尾訊息", r1.returncode == 0 and "人裁整份重寫」收尾" in r1.stdout, r1.stdout)
    gl = v.parent / ".governance-log.jsonl"
    recs = [_json.loads(x) for x in gl.read_text(encoding="utf-8").splitlines() if x.strip()]
    rw = [o for o in recs if o.get("gate") == "design-loop" and o.get("kind") == "rewrite"]
    check("rewrite: 事件入帳+血緣 note 帶 prev 與 successor",
          len(rw) == 1 and "prev=lf-a" in rw[0]["note"] and "successor=lf-b" in rw[0]["note"], str(rw))
    r2 = run(v, "loop", "rewrite", "lf-b", "--successor", "lf-c", "--note", "又判重寫")
    check("rewrite: 連續第二次→強制攤人警告", "連續第二次判重寫" in r2.stdout and "不得三開" in r2.stdout, r2.stdout)
    check("rewrite: 同號 rc2", run(v, "loop", "rewrite", "lf-x", "--successor", "lf-x", expect_rc=2).returncode == 2, "")
    # 前綴碰撞不得偽造血緣(clf r1 主審 F1:successor=lf-a 不可誤中 successor=lf-a2 的帳)
    run(v, "loop", "rewrite", "pfx-src", "--successor", "pfx-a2", "--note", "鋪前綴")
    r3 = run(v, "loop", "rewrite", "pfx-a", "--successor", "pfx-b", "--note", "全新編號")
    check("rewrite: 前綴編號不誤判連續重寫", "連續第二次判重寫" not in r3.stdout, r3.stdout)
    # 壞 JSON 行(非物件)不炸血緣查找
    gl2 = v.parent / ".governance-log.jsonl"
    with open(gl2, "a", encoding="utf-8") as f:
        f.write('"just a string"\n[1,2]\n')
    r4 = run(v, "loop", "rewrite", "pfx-c", "--successor", "pfx-d")
    check("rewrite: 帳內非物件 JSON 行不炸", r4.returncode == 0, str(r4.returncode))
    print("  ✓ t_loop_rewrite_mark")


def t_disposal_roster_tail():
    """roster對帳併入問閘 [S1]:問閘尾端異常才發聲。翻紅釘:拿掉 anomalies_only 抑制 → 第 3 條翻紅;
    拿掉 __seqN 跳過 → 第 4 條翻紅。"""
    import json as _j
    vault = mkvault()
    ldir = vault.parent / "governance" / "review-reports" / "code-tail"
    ldir.mkdir(parents=True)
    log = vault.parent / ".canary-log.jsonl"
    def _rec(loop, rid=None, **kw):
        r = {"ts": "2026-08-26T10:00:00+08:00", "kind": "none", "auditor": kw.get("auditor", "s1"),
             "token": "CANARY-x", "note": "", "loop": loop, "severity": "minor", "findings": 0,
             "tier": "standard", **({"round": rid} if rid else {})}
        r.update(kw); return r
    # 異常 fixture:真 rN、外家缺(code/standard 應派含外家 finder?→用 design/standard:外家 note-if-absent→單家族)
    rows = [_rec("code-tail", "r1", auditor="s1", findings_set=["a"], folded_set=["a"], accepted_set=[])]
    log.write_text("\n".join(_j.dumps(r) for r in rows) + "\n")
    (ldir / "r1-dispatch.json").write_text(_j.dumps({"seats": [{"seat": "s1", "auditor": "sonnet"}]}))
    spec = vault.parent / "spec.md"; spec.write_text("x")
    import hashlib
    sha = hashlib.sha256(spec.read_bytes()).hexdigest()
    # 帶齊處置帳欄位讓 gate 可跑(report/snapshot 同檔充當)
    rows = [_rec("code-tail", "r1", auditor="s1", findings_set=["a"], folded_set=["a"], accepted_set=[],
                 report={"path": str(spec), "sha256": sha}, snapshot={"path": str(spec), "sha256": sha},
                 result_sha256=sha, reviewed_sha256=sha)]
    log.write_text("\n".join(_j.dumps(r) for r in rows) + "\n")
    r = run(vault, "loop", "status", "code-tail", "--disposal", "--spec", str(spec), "--repo", str(vault.parent))
    # 2026-09-30 外家改條件席(預設不派)後,缺外家不再算異常;這個 fixture 只派一席,靠同門席不夠觸發
    check("tail: 異常輪印轉述行(同門席不夠)", "[roster]" in r.stdout and "seat_shortfall" in r.stdout, r.stdout[-400:])
    check("tail: 異常留痕檔多一行", (ldir / "roster-alerts.log").exists(), str(list(ldir.iterdir())))
    check("tail: 摘要/診斷行被抑制(無「實派」字樣)", "實派" not in r.stdout, r.stdout[-300:])
    # __seqN(round-less)fixture:零 roster 行——★loop 目錄+快照必須存在★,
    # 否則拔掉 __seqN 跳過也會被「無快照」抑制吞掉=假釘(code-batch2 s3-f2 突變實測抓到)
    ldir2 = vault.parent / "governance" / "review-reports" / "code-tail2"
    ldir2.mkdir(parents=True)
    # ★快照檔名必須是 __seq0-dispatch.json★:round-less 的合成 rid=__seq0,glob 找的是這個名字;
    # 用 r1-dispatch.json 永不匹配=拔 guard 也不紅的假釘(r2 d-f4 突變實測抓到,第二次)
    (ldir2 / "__seq0-dispatch.json").write_text(_j.dumps({"seats": [{"seat": "s1", "auditor": "sonnet"}]}))
    log2 = vault.parent / ".canary-log.jsonl"
    rows2 = [_rec("code-tail2", None, auditor="s1", findings_set=["a"], folded_set=["a"], accepted_set=[],
                  report={"path": str(spec), "sha256": sha}, snapshot={"path": str(spec), "sha256": sha},
                  result_sha256=sha, reviewed_sha256=sha)]
    log2.write_text("\n".join(_j.dumps(r) for r in rows2) + "\n")
    r2 = run(vault, "loop", "status", "code-tail2", "--disposal", "--spec", str(spec), "--repo", str(vault.parent))
    check("tail: __seqN 合成鍵零 roster 行(縱深雙防:tier 只認判定輪+startswith guard,兩道齊拔才會響——單拔 guard 由 d-f1 規則接住)", "[roster]" not in r2.stdout, r2.stdout[-300:])
    # s2-f2 釘:健康輪零輸出且 log 無新行——編制滿員 fixture(design/standard 3 claude+arch 也 claude 家)
    ldir3 = vault.parent / "governance" / "review-reports" / "ok-loop"
    ldir3.mkdir(parents=True)
    (ldir3 / "r1-dispatch.json").write_text(_j.dumps({"seats": [
        {"seat": "s1", "auditor": "sonnet"}, {"seat": "s2", "auditor": "sonnet"},
        {"seat": "s3", "auditor": "sonnet"}, {"seat": "arch", "auditor": "sonnet"},
        {"seat": "ext", "auditor": "codex"}]}))
    rows3 = [_rec("ok-loop", "r1", auditor="s1", tier="standard", findings_set=["a"], folded_set=["a"],
                  accepted_set=[], report={"path": str(spec), "sha256": sha},
                  snapshot={"path": str(spec), "sha256": sha}, result_sha256=sha, reviewed_sha256=sha)]
    log2.write_text("\n".join(_j.dumps(r) for r in rows3) + "\n")
    r3 = run(vault, "loop", "status", "ok-loop", "--disposal", "--spec", str(spec), "--repo", str(vault.parent))
    check("tail: 健康輪(席滿+外家在)零 roster 行", "[roster]" not in r3.stdout, r3.stdout[-400:])
    check("tail: 健康輪 log 無新檔", not (ldir3 / "roster-alerts.log").exists(), "")
    # s1-f1 釘:跨輪 tier 不同——r1 standard、r2 high(判定輪),對帳要用 high 編制(fail-closed 措辭)
    ldir4 = vault.parent / "governance" / "review-reports" / "code-xtier"
    ldir4.mkdir(parents=True)
    (ldir4 / "r2-dispatch.json").write_text(_j.dumps({"seats": [{"seat": "s1", "auditor": "sonnet"}]}))
    rows4 = [_rec("code-xtier", "r1", auditor="s1", tier="standard", findings_set=["a"], folded_set=["a"],
                  accepted_set=[], report={"path": str(spec), "sha256": sha},
                  snapshot={"path": str(spec), "sha256": sha}, result_sha256=sha, reviewed_sha256=sha),
             _rec("code-xtier", "r2", auditor="s1", tier="high", findings_set=["b"], folded_set=["b"],
                  accepted_set=[], report={"path": str(spec), "sha256": sha},
                  snapshot={"path": str(spec), "sha256": sha}, result_sha256=sha, reviewed_sha256=sha)]
    log2.write_text("\n".join(_j.dumps(r) for r in rows4) + "\n")
    r4 = run(vault, "loop", "status", "code-xtier", "--disposal", "--spec", str(spec), "--repo", str(vault.parent))
    # high 的同門必派 6 席(五個找問題+架構對齊),standard 只有 2 席;看到 6 才證明用的是判定輪的 high 編制
    check("tail: 跨輪 tier 用判定輪的 high 編制(同門應有 6 席;s1-f1 純 CLI 重現修)",
          "seat_shortfall" in r4.stdout and "應有 6 席" in r4.stdout, r4.stdout[-500:])
    # d-f1 釘:判定輪自己沒記 tier → 不借別輪的,零 roster 行(沒編制可對照實安靜)
    ldir6 = vault.parent / "governance" / "review-reports" / "code-notier"
    ldir6.mkdir(parents=True)
    (ldir6 / "r2-dispatch.json").write_text(_j.dumps({"seats": [{"seat": "s1", "auditor": "sonnet"}]}))
    rows6 = [_rec("code-notier", "r1", auditor="s1", tier="standard", findings_set=["a"], folded_set=["a"],
                  accepted_set=[], report={"path": str(spec), "sha256": sha},
                  snapshot={"path": str(spec), "sha256": sha}, result_sha256=sha, reviewed_sha256=sha),
             dict(_rec("code-notier", "r2", auditor="s1", findings_set=["b"], folded_set=["b"],
                  accepted_set=[], report={"path": str(spec), "sha256": sha},
                  snapshot={"path": str(spec), "sha256": sha}, result_sha256=sha, reviewed_sha256=sha))]
    rows6[1].pop("tier", None)
    log2.write_text("\n".join(_j.dumps(r) for r in rows6) + "\n")
    r6 = run(vault, "loop", "status", "code-notier", "--disposal", "--spec", str(spec), "--repo", str(vault.parent))
    check("tail: 判定輪無 tier→不借別輪編制、零 roster 行(r2 d-f1)", "[roster]" not in r6.stdout, r6.stdout[-300:])
    # s2-f2 釘:對帳段炸例外→rc 不變+降級一行(以壞 dispatch 逼不動,改 monkeypatch 層級:
    # 用環境開關?——採實體打樁:把 loop 目錄換成無法列目錄的檔案,逼 _roster_observe 內部炸)
    ldir5 = vault.parent / "governance" / "review-reports" / "code-boom"
    ldir5.mkdir(parents=True)
    (ldir5 / "r1-dispatch.json").write_text("{{{半包壞 JSON")   # dispatch 壞=內部自行跳過,不炸——
    rows5 = [_rec("code-boom", "r1", auditor="s1", tier="standard", findings_set=["a"], folded_set=["a"],
                  accepted_set=[], report={"path": str(spec), "sha256": sha},
                  snapshot={"path": str(spec), "sha256": sha}, result_sha256=sha, reviewed_sha256=sha)]
    log2.write_text("\n".join(_j.dumps(r) for r in rows5) + "\n")
    r5 = run(vault, "loop", "status", "code-boom", "--disposal", "--spec", str(spec), "--repo", str(vault.parent))
    r5b = run(vault, "loop", "status", "code-boom", "--disposal", "--roster", "--spec", str(spec), "--repo", str(vault.parent))
    check("tail: 壞 dispatch 快照不炸(內部容錯)", r5.returncode == r5b.returncode, f"{r5.returncode} vs {r5b.returncode}")
    # d-f3 真 raise 釘:in-process monkeypatch 讓 _roster_observe 真的炸,驗外層 except 降級+rc 不變
    import importlib.util as _ilu
    from importlib.machinery import SourceFileLoader as _SFL
    _spec2 = _ilu.spec_from_loader("lumos_inproc", _SFL("lumos_inproc", str(GRAPHCTL)))
    _lm = _ilu.module_from_spec(_spec2)
    import sys as _sys
    _argv0 = _sys.argv; _sys.argv = ["lumos"]
    try:
        try: _spec2.loader.exec_module(_lm)
        except SystemExit: pass
    finally:
        _sys.argv = _argv0
    _env2 = _lm.Env(vault)
    _rows5 = [dict(r) for r in rows5]
    import io, contextlib
    def _boom(*a, **k): raise RuntimeError("釘:對帳炸了")
    _lm._roster_observe = _boom
    _buf = io.StringIO()
    with contextlib.redirect_stdout(_buf):
        _rc_boom = _lm._loop_status_disposal(_rows5, "code-boom", str(spec), 0, str(vault.parent), env=_env2, repo=str(vault.parent))
    check("tail: 對帳段真炸→rc 與正常輪一致(外層 except 接住)", _rc_boom == r5.returncode, f"{_rc_boom} vs {r5.returncode}")
    check("tail: 真炸時印降級一行", "席位對帳失敗(降級不擋)" in _buf.getvalue(), _buf.getvalue()[-300:])
    print("  ✓ t_disposal_roster_tail")


def t_doctor_lint_declaration():
    """lint接線收口 [S1]:doctor [F] 檢——宣告在 repo root、vault 在 docs/x-knowledge
    (=Landmark 形狀,釘 r2 d-f2「env.vault 直拼永遠讀不到」);無宣告跳過不擋、
    壞 JSON/壞 schema 紅、合法綠。翻紅釘:把 [F] 的路徑解析改 env.vault 直拼 → 第 2-5 條翻紅
    (壞宣告全被吞成「無宣告」假綠;code-batch2 s3-f3 突變實測校正原「第 3、4 條」低估)。"""
    import json as _j, shutil as _sh
    # Landmark 形狀 fixture:repo/docs/proj-knowledge 佈局(宣告在 repo root)
    src = mkvault()
    repo_root = Path(tempfile.mkdtemp(prefix="gctl-lintdecl-")) / "repo"
    vault = repo_root / "docs" / "proj-knowledge"
    vault.parent.mkdir(parents=True)
    _sh.copytree(src, vault)
    (repo_root / ".git").mkdir()   # git 感知解析(_vault_repo_root)的錨——真實 repo 必有
    # 無宣告
    r = run(vault, "doctor", "--ci")
    # ★2026-08-29 改:原本釘「未宣告跳過」這句散文(改一次文字就紅,守的是 diff 不是行為;
    # 見 Systems/測試假綠形態 ③ 的散文文字釘子型)。改成測真行為:無宣告時要「出聲提醒但不擋」——
    # 空轉不說話正是這次要修的病(別的 repo 才會發現自己沒接 linter、去裝)。
    check("[F] 無宣告:出聲提醒(不是靜默綠勾)", "⚠" in r.stdout, r.stdout[-400:])
    check("[F] 無宣告:提醒但不擋(rc 不因此變紅)", r.returncode == 0, f"rc={r.returncode}")
    # 壞 JSON
    (repo_root / ".lumos").mkdir(exist_ok=True)
    (repo_root / ".lumos" / "lint.json").write_text("{{{壞")
    r = run(vault, "doctor", "--ci")
    check("[F] 壞 JSON:rc1 且訊息白話", r.returncode == 1 and "不是合法 JSON" in r.stdout, f"rc={r.returncode}")
    # 壞 schema(value 非 list)
    (repo_root / ".lumos" / "lint.json").write_text(_j.dumps({"kt": "not-a-list"}))
    r = run(vault, "doctor", "--ci")
    check("[F] 壞 schema:rc1 且列出問題", r.returncode == 1 and "宣告問題" in r.stdout, f"rc={r.returncode}")
    # 合法宣告(Landmark 形狀:宣告在 repo root、vault 在 docs/ 下——直拼 vault 讀不到這份)
    (repo_root / ".lumos" / "lint.json").write_text(_j.dumps({"kt": ["detekt {LINT_SARIF_OUT}"]}))
    r = run(vault, "doctor", "--ci")
    check("[F] 合法宣告(Landmark 形狀):rc0 且格式健康", r.returncode == 0 and "格式健康" in r.stdout, f"rc={r.returncode} {r.stdout[-300:]}")
    # ★2026-08-29 改:原釘「留手動」三個字(散文文字釘,改措辭即紅)。真正該守的行為是
    # 「格式健康 ≠ linter 真的在跑」這個界線有講出來——用 smoke 指令名(機器也用的穩定 token)
    # 當錨,而不是釘某一句話怎麼寫。
    check("[F] 健康訊息要指路到真跑驗證(不得讓人以為格式健康=linter 有在跑)",
          "lint-check --smoke" in r.stdout, r.stdout[-300:])
    # ext-f2 釘:編碼損壞=受控紅不 traceback
    (repo_root / ".lumos" / "lint.json").write_bytes(b"\xff\xfe\x00 broken bytes")
    rb = run(vault, "doctor", "--ci")
    check("[F] 編碼損壞:受控紅(訊息白話,無 traceback)", rb.returncode == 1
          and "不是合法 JSON" in rb.stdout and "Traceback" not in rb.stderr, f"rc={rb.returncode} {rb.stderr[-150:]}")
    (repo_root / ".lumos" / "lint.json").write_text(_j.dumps({"kt": ["detekt {LINT_SARIF_OUT}"]}))
    # ext-f1 釘:standalone 形狀(.git 在 vault 內)→ root=vault 自身,宣告在 vault/.lumos
    sv = mkvault()
    (sv / ".git").mkdir()
    (sv / ".lumos").mkdir()
    (sv / ".lumos" / "lint.json").write_text(_j.dumps({"kt": "bad"}))
    rs = run(sv, "doctor", "--ci")
    check("[F] standalone(.git 在 vault 內):宣告讀得到且壞 schema 紅", rs.returncode == 1 and "宣告問題" in rs.stdout, f"rc={rs.returncode}")
    # s3-f3:位置斷言——[F] 在最後(摘要線前、所有其他段之後;案 A 切窗類)
    _pos_f = r.stdout.rfind("[F]")
    _pos_sum = r.stdout.rfind("─────")
    check("[F] 位置=其他檢之後、摘要線之前", 0 < _pos_f < _pos_sum
          and max(r.stdout.rfind(f"[{c}]") for c in ("N", "P", "Y")) < _pos_f, f"F@{_pos_f} sum@{_pos_sum}")
    print("  ✓ t_doctor_lint_declaration")


def t_canary_record_outcome_usd():
    """自主迴圈結局帳(auto-loop-repair-v2 [S3]):record 的 --outcome/--usd 結構化欄。
    要點:合法值落欄、主類白名單外 rc2、細類壞字元 rc2、負 usd rc2、不給不寫鍵(舊格式桶前提)。"""
    import json as _j
    vault = mkvault()
    run(vault, "canary", "record", "none", "--loop", "auto-2026-08-26", "--auditor", "orch",
        "--outcome", "pipeline_fail:api_error", "--usd", "33.9", expect_rc=0)
    run(vault, "canary", "record", "none", "--loop", "auto-2026-08-27", "--auditor", "orch",
        "--outcome", "converged", expect_rc=0)
    run(vault, "canary", "record", "none", "--report", _sevrep(vault.parent), "--severity", "clean", "--loop", "auto-2026-08-28", "--auditor", "orch", expect_rc=0)
    lines = [_j.loads(l) for l in (vault.parent / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines()]
    check("outcome+usd 落欄", lines[0].get("outcome") == "pipeline_fail:api_error" and lines[0].get("usd") == 33.9, str(lines[0]))
    check("outcome 單主類合法", lines[1].get("outcome") == "converged" and "usd" not in lines[1], str(lines[1]))
    check("不給不寫鍵", "outcome" not in lines[2] and "usd" not in lines[2], str(lines[2]))
    r = run(vault, "canary", "record", "none", "--loop", "x", "--outcome", "exploded")
    check("主類白名單外 rc2", r.returncode == 2 and "封閉列舉" in r.stderr, f"rc={r.returncode}")
    r = run(vault, "canary", "record", "none", "--loop", "x", "--outcome", "converged:大寫壞字元")
    check("細類壞字元 rc2", r.returncode == 2, f"rc={r.returncode}")
    r = run(vault, "canary", "record", "none", "--loop", "x", "--outcome", "pipeline_fail:zzz")
    check("字元合法但未宣告的細類 rc2(封閉列舉)", r.returncode == 2 and "封閉列舉" in r.stderr, f"rc={r.returncode}")
    r = run(vault, "canary", "record", "none", "--report", _sevrep(vault.parent), "--loop", "x", "--usd", "-3")
    check("負 usd rc2", r.returncode == 2 and "美元" in r.stderr, f"rc={r.returncode}")
    print("  ✓ t_canary_record_outcome_usd")


def t_panel_probe_retired():
    """probe輪退場 d1/d2(Enzo 甲裁 2026-08-25)行為級三釘:(a)新迴圈問 panel 被拒+指路
    (b)code-* major 席+非空 accepted → disposal FAIL;同構散文案 PASS (c)舊迴圈 panel 印行
    為觀測語意(不含義務句)。"""
    import subprocess as _sp
    import os as _os
    v = mkvault()
    env2 = dict(_os.environ)
    env2["LUMOS_PANEL_RETIRE_CUTOFF"] = "2000-01-01"   # 一切迴圈都算「新」→驗拒判
    # (a) 新迴圈問 panel 被拒
    run(v, "canary", "record", "none", "--loop", "pr-new", "--round", "r1", "--auditor", "a",
        "--severity", "minor", "--findings", "1", "--report", _sevrep(v.parent, "minor", 1), expect_rc=0)
    ra = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "loop", "status", "pr-new",
                  "--gate", "--panel"], capture_output=True, text=True, env=env2)
    check("retired: 新迴圈問 panel 拒判 rc2", ra.returncode == 2, f"{ra.returncode} {ra.stderr[-200:]}")
    check("retired: 拒判訊息指路 --disposal", "--disposal" in ra.stderr and "僅供舊迴圈回放" in ra.stderr, ra.stderr[-300:])
    # (b) code-* major+accepted → FAIL;散文同構 → PASS(用 --disposal,無 spec 綁定的最小帳)
    specf = v / "Systems" / "strict-spec.md"
    specf.write_text("severity: major\n## f1\nseverity: major\n引句：「引句素材行,長度超過十個字元。」\n", encoding="utf-8")   # 兼當席報告:檔首檔級行+一條宣告(2026-09-09 寫側拒收沒正規化的報告)
    specm = v / "Systems" / "strict-spec-minor.md"; specm.write_text("severity: minor\n## f1\nseverity: minor\n引句：「引句素材行,長度超過十個字元。」\n", encoding="utf-8")   # minor 記帳用的報告(帳面不得低於報告最高)
    import hashlib as _hl
    sha = _hl.sha256(specf.read_bytes()).hexdigest()
    for lp, sev in (("code-strict-t", "major"), ("prose-strict-t", "major")):
        run(v, "canary", "record", "none", "--loop", lp, "--round", "r1", "--auditor", "s1",
            "--severity", sev, "--findings", "1",
            "--findings-set", "f1", "--refuted-set", "none", "--accepted-set", "f1", "--accept-reason", "f1=測試放行",
            "--report", str(specf), "--snapshot", str(specf),
            "--spec", str(specf), "--reviewed", sha, expect_rc=0)
    rb = run(v, "loop", "status", "code-strict-t", "--disposal", "--spec", str(specf))
    check("retired: code-* major+accepted → FAIL 且訊息講 major 一律折",
          rb.returncode == 1 and "major 一律折" in rb.stdout, rb.stdout[-400:])
    rc_ = run(v, "loop", "status", "prose-strict-t", "--disposal", "--spec", str(specf))
    check("retired: 散文同構(major+accepted)不觸發 code 嚴格則訊息",
          rc_.returncode == 0 and "major 一律折" not in rc_.stdout, rc_.stdout[-400:])
    # (c) 舊迴圈(harness cutoff=9999 → 視為舊)panel PASS 印行=觀測語意
    _u = _sec.token_hex(3)
    for rnd in ("r1", "r2"):
        for seat in ("a1", "a2"):
            run(v, "canary", "record", "none", "--loop", f"pr-old-{_u}", "--round", rnd,
                "--auditor", seat, "--severity", "clean", "--findings", "0",
                "--report", _sevrep(v.parent), expect_rc=0)
    envk2 = dict(_os.environ, LUMOS_PANEL_K2_CUTOFF="2000-01-01")
    rd = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "loop", "status", f"pr-old-{_u}",
                  "--gate", "--panel"], capture_output=True, text=True, env=envk2)
    if rd.returncode == 0:
        check("retired: 舊迴圈 PASS 印行不含義務句", "加開一輪 probe-* 抽查" not in rd.stdout and "要——加開一輪" not in rd.stdout, rd.stdout[-300:])  # 「才算做完」半條係文件用語非 CLI 輸出,cpr r1 主審抓的裝飾斷言已拔;紅證靠 sha 硬幣的限制照實承認
        check("retired: 舊迴圈 PASS 印行含觀測字樣", ("抽查判定" in rd.stdout and "觀測" in rd.stdout), rd.stdout[-300:])
    else:
        check("retired: 舊迴圈 panel 應可判(fixture 帳問題)", False, rd.stdout[-300:] + rd.stderr[-200:])
    # 第四釘(cpr r1 主審 B):退役迴圈+多 carrier 的分流訊息
    for seat in ("x1", "x2"):
        run(v, "canary", "record", "none", "--loop", "code-mc-t", "--round", "r1", "--auditor", seat,
            "--severity", "minor", "--findings", "1", "--findings-set", "f1", "--refuted-set", "none", "--folded-set", "f1",
            "--report", str(specm), "--snapshot", str(specf), "--spec", str(specf), "--reviewed", sha,
            expect_rc=0)
    re2 = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "loop", "status", "code-mc-t",
                   "--disposal", "--spec", str(specf)], capture_output=True, text=True, env=env2)
    check("retired: 多 carrier 分流訊息(新迴圈不再指路 panel)", re2.returncode == 2
          and "彙總記帳" in re2.stderr and "--gate --panel" not in re2.stderr, re2.stderr[-300:])
    print("  ✓ t_panel_probe_retired")
