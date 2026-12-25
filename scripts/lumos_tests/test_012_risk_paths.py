# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_012_risk_paths:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_risk_paths_worktree_parent_symlink():
    """[S64] 讀工作目錄的宣告檔之前先過共用的路徑檢查:.lumos 這一層是符號連結(指到專案外或專案內別的資料夾都一樣)→ 讀不懂、
    不順著連結讀;原因句講是所在的資料夾有問題。宣告檔本身是符號連結照舊講不是一般檔案。
    翻紅釘:不過路徑檢查 → 讀到連結另一頭的清單、state 是 ok。"""
    import os as _os
    m = _load_lumos_inproc()
    d, g, w, c, _head = _rkp_repo(None, branch=False)
    g("branch", "-m", "main", "trunk")
    outside = Path(tempfile.mkdtemp(prefix="gctl-rp-outside-"))
    (outside / "risk-paths.json").write_text(_rkp_decl("src/Payments/**"), encoding="utf-8")
    _os.symlink(outside, d / ".lumos")
    check("S64 前置:.lumos 是指到專案外的符號連結、順著它讀得到一份合法宣告",
          _os.path.islink(d / ".lumos") and (d / _RKP_REL).read_text(encoding="utf-8") == _rkp_decl("src/Payments/**"), "")
    got = m._risk_paths_at(d, None)
    check("S64: .lumos 是指到專案外的符號連結 → 讀不懂、清單是空的、原因講所在的資料夾", got == ([], "unreadable", m._RISK_PATHS_BAD_PARENT), str(got))
    check("S64: 那句原因跟「不是一般檔案」不是同一句、講到符號連結", m._RISK_PATHS_BAD_PARENT != m._RISK_PATHS_BAD_KIND and "符號連結" in m._RISK_PATHS_BAD_PARENT,
          m._RISK_PATHS_BAD_PARENT)
    out = _rkp_quick(d, _RKP_EMPTY_TREE, [_RKP_CS])
    check("S64: 範圍終點是工作目錄時走到那條路 → high、理由含「讀不懂」、state 是 unreadable、沒有命中",
          out.get("tier") == "high" and "讀不懂" in out.get("tier_reason", "") and (out.get("risk_paths") or {}).get("state") == "unreadable"
          and (out.get("risk_paths") or {}).get("ref") == "worktree" and (out.get("risk_paths") or {}).get("hits") == [], str(out))
    # 指到專案內另一個資料夾:共用的路徑檢查對任何一層符號連結都擋,所以同樣讀不懂
    _os.unlink(d / ".lumos")
    w("conf/risk-paths.json", _rkp_decl("src/Payments/**"))
    _os.symlink(d / "conf", d / ".lumos")
    check("S64 前置:共用的路徑檢查對指到專案內的符號連結也回 symlink", (m._repo_path_unsafe(d, _RKP_REL) or ("",))[0] == "symlink", str(m._repo_path_unsafe(d, _RKP_REL)))
    got = m._risk_paths_at(d, None)
    check("S64: .lumos 是指到專案內另一個資料夾的符號連結 → 同樣讀不懂", got == ([], "unreadable", m._RISK_PATHS_BAD_PARENT), str(got))
    # .lumos 是連結、連結另一頭沒有宣告檔 → 照舊算沒有
    (d / "conf" / "risk-paths.json").unlink()
    check("S64: .lumos 是符號連結、另一頭沒有宣告檔 → missing", m._risk_paths_at(d, None) == ([], "missing", ""), str(m._risk_paths_at(d, None)))
    # 宣告檔本身是符號連結(所在的資料夾是真的資料夾):照舊講不是一般檔案
    _os.unlink(d / ".lumos")
    (d / ".lumos").mkdir()
    _os.symlink(d / "conf" / "elsewhere.json", d / _RKP_REL)
    w("conf/elsewhere.json", _rkp_decl("src/Payments/**"))
    check("S64: 宣告檔本身是符號連結 → 讀不懂、原因照舊是不是一般檔案", m._risk_paths_at(d, None) == ([], "unreadable", m._RISK_PATHS_BAD_KIND), str(m._risk_paths_at(d, None)))
    # 都是真的資料夾與一般檔:照常讀得到
    _os.unlink(d / _RKP_REL)
    w(_RKP_REL, _rkp_decl("src/Payments/**"))
    check("S64: 沒有任何一層是符號連結 → 照常讀得到", m._risk_paths_at(d, None) == (["src/Payments/**", "src/Payments"], "ok", ""), str(m._risk_paths_at(d, None)))
    print("  ✓ t_risk_paths_worktree_parent_symlink")


def t_risk_paths_precheck_not_recursive():
    """[S65] 預檢某個版本裡宣告檔那個路徑的種類時不遞迴列樹:那個路徑是塞了很多檔的資料夾,列到的項目也只有它自己那一筆,
    git 指令不帶 -r;結果照舊是「不是一般檔案」。翻紅釘:預檢改回遞迴列 → 列到的項目數跟著檔數長、指令帶 -r。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    many = {f"{_RKP_REL}/f{i:04d}.json": "{}\n" for i in range(2000)}
    d, g, w, c, base = _rkp_repo(None, extra=many)
    tree = g("rev-parse", f"{base}:{_RKP_REL}").stdout.strip()
    check("S65 前置:那一版裡宣告檔的路徑是資料夾、底下有 2000 支檔",
          g("cat-file", "-t", tree).stdout.strip() == "tree" and len(g("ls-tree", "-r", "--name-only", base, "--", _RKP_REL).stdout.split()) == 2000, tree)
    real_items, real_git, sizes, cmds = m._ls_tree_items, m._lens_git, [], []

    def items_spy(*a, **k):
        got = real_items(*a, **k)
        sizes.append(None if got is None else len(got))
        return got

    def git_spy(root, *a, **k):
        if "ls-tree" in a:
            cmds.append(a)
        return real_git(root, *a, **k)
    with patch.object(m, "_ls_tree_items", items_spy), patch.object(m, "_lens_git", git_spy):
        pre = m._git_path_precheck(d, base, _RKP_REL)
        got = m._risk_paths_at(d, base)
    check("S65: 預檢回「其他種類」與那個資料夾的物件編號", pre == ("other", tree, None), str(pre))
    check("S65: 列到的項目只有那個路徑自己一筆(不跟著底下的檔數長)", sizes == [1, 1], str(sizes))
    check("S65: 列樹的 git 指令不帶 -r、照字面比路徑", len(cmds) == 2 and all("-r" not in a and "--literal-pathspecs" in a and a[-1] == _RKP_REL for a in cmds), str(cmds))
    check("S65: 結果照舊是讀不懂(不是一般檔案)", got == ([], "unreadable", m._RISK_PATHS_BAD_KIND), str(got))
    # 共用的列樹函式預設照舊遞迴(別的呼叫端不受影響)
    check("S65: 共用的列樹函式不帶新參數時照舊遞迴列", len(real_items(d, base, [_RKP_REL]) or {}) == 2000, "")
    # 一般檔、沒有這個路徑、所在的資料夾在那一版是一般檔:結果照舊
    e, eg, ew, ec, ebase = _rkp_repo(_rkp_decl("src/Payments/**"), branch=False)
    blob = eg("rev-parse", f"{ebase}:{_RKP_REL}").stdout.strip()
    check("S65: 一般檔照舊回種類、物件編號與大小", m._git_path_precheck(e, ebase, _RKP_REL) == ("file", blob, len(_rkp_decl("src/Payments/**").encode())),
          str(m._git_path_precheck(e, ebase, _RKP_REL)))
    f, fg, fw, fc, fbase = _rkp_repo(None, extra={".lumos": "not a folder\n"}, branch=False)
    check("S65: 所在的資料夾在那一版是一般檔 → 照舊算沒有這個路徑", m._git_path_precheck(f, fbase, _RKP_REL) == ("missing", None, None),
          str(m._git_path_precheck(f, fbase, _RKP_REL)))
    print("  ✓ t_risk_paths_precheck_not_recursive")


def t_risk_paths_names_listed_once():
    """[S66] 一次差異分級裡,改動檔名只列一次、殘留分級與敏感路徑共用同一份;兩支各自被單獨呼叫、不帶檔名清單時照舊自己列。
    翻紅釘:差異收集不把檔名清單傳下去 → 列了三次;收到的清單沒被拿來用 → 給定清單那幾組翻紅。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    real, calls = m._diff_changed_names, []

    def counting(root, rng):
        calls.append(rng)
        return real(root, rng)
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"), extra={"a.py": "def a():\n    return 1\n", "governance/residual-index.json": _RKP_RESIDUAL_INDEX})
    w("a.py", "def a():\n    return 3\n")
    _rkp_edit(w, _RKP_CS)
    c("both")
    rng = f"{base}..HEAD"
    with patch.object(m, "_diff_changed_names", counting):
        data = m._pitfall_diff_collect(rng, d, no_lint=True)
    check("S66: 一次差異分級只列一次改動檔名", calls == [rng], str(calls))
    check("S66: 殘留與敏感路徑兩種理由都還在(同一份清單兩邊都用到)",
          data.get("tier") == "high" and "改到帶殘留合約守的程式(a.py" in data.get("tier_reason", "") and (data.get("risk_paths") or {}).get("hits") == [_RKP_CS],
          str(data.get("tier_reason")))
    w(".lumos/lint.json", "{}")
    calls.clear()
    with patch.object(m, "_diff_changed_names", counting):
        full = m._pitfall_diff_collect(rng, d, no_lint=False)
    check("S66: 有檢查工具設定的那個回傳點也只列一次", calls == [rng] and "lint_ran" in full and full.get("tier") == "high"
          and "改到帶殘留合約守的程式(a.py" in full.get("tier_reason", "") and (full.get("risk_paths") or {}).get("hits") == [_RKP_CS], str((calls, full.get("tier_reason"))))
    # 各自被單獨呼叫:不帶清單照舊自己列一次;帶了就用帶進來的那份、不再列
    calls.clear()
    with patch.object(m, "_diff_changed_names", counting):
        own_res = m._residual_tier_hits(d, rng)
        own_rp = m._risk_paths_result(d, rng)
    check("S66: 不帶檔名清單時兩支各自列一次、結果照舊", calls == [rng, rng] and own_res.get("files") == ["a.py"] and own_rp.get("hits") == [_RKP_CS],
          str((calls, own_res, own_rp)))
    calls.clear()
    with patch.object(m, "_diff_changed_names", counting):
        given_res = m._residual_tier_hits(d, rng, names=[_RKP_CAT])
        given_rp = m._risk_paths_result(d, rng, names=[_RKP_OLD])
        safe_rp = m._risk_paths_safe(d, rng, names=[_RKP_OLD])
        tier = m._pitfall_tier([], [], d, rng, names=[_RKP_CAT])
    check("S66: 帶了檔名清單就照帶進來的那份判、不再列", calls == [] and "files" not in given_res and given_rp.get("hits") == [_RKP_OLD]
          and safe_rp.get("hits") == [_RKP_OLD] and tier[0] == "light", str((calls, given_res, given_rp, safe_rp, tier)))
    print("  ✓ t_risk_paths_names_listed_once")


def t_risk_paths_fork_kept_when_extra_fails():
    """[S67] 有分岔點、分岔點那版有清單,補讀其他版本失敗(主線頂端超過上限、列主線頂端時 git 失敗)時,分岔點那版的清單照比:
    分支分兩次推(第一次刪清單、第二次改付款那支)→ high、命中、理由講分岔點那一版;沒改到清單列的路徑 → 照退路判(終點那版沒有清單,不升)。
    翻紅釘:補讀失敗就丟掉分岔點那版的清單 → 第一組回 standard。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"))
    g("update-ref", "refs/remotes/origin/main", base)
    for i in range(1, 9):
        g("checkout", "-q", "--detach", base)
        w(_RKP_REL, _rkp_decl(f"docs/r{i}/**"))
        g("update-ref", f"refs/remotes/r{i}/main", c(f"tip {i}"))
    g("checkout", "-q", "feat")
    g("rm", "-q", _RKP_REL)
    f1 = c("drop list")
    g("update-ref", "refs/remotes/origin/feat", f1)
    _rkp_edit(w, _RKP_CS)
    c("pay")
    check("S67 前置:主線頂端 9 個、各帶內容不同的清單(超過上限)、分岔點那版有清單、範圍起點那版沒有",
          m._risk_paths_mainline_tips(d) == ([], "too-many-mainlines") and m._risk_paths_at(d, base)[1] == "ok"
          and m._risk_paths_at(d, f1)[1] == "missing", str(m._risk_paths_mainline_tips(d)))
    out = _rkp_quick(d, "origin/feat..HEAD", [_RKP_CS])
    rp = out.get("risk_paths") or {}
    check("S67(主線頂端超過上限): high、命中付款那支、理由講分岔點那一版、ref 是分岔點",
          out.get("tier") == "high" and rp.get("hits") == [_RKP_CS] and rp.get("ref") == base
          and out.get("tier_reason") == f"改到專案宣告的敏感路徑({_RKP_CS};清單讀的是跟主線分岔點 {base[:12]} 那一版)", str(out))
    with patch.object(m, "_risk_paths_mainline_tips", lambda root: ([], "decl-git-failed")):
        gf = _rkp_quick(d, "origin/feat..HEAD", [_RKP_CS])
    check("S67(列主線頂端時 git 失敗): 一樣 high、命中付款那支", gf.get("tier") == "high" and (gf.get("risk_paths") or {}).get("hits") == [_RKP_CS], str(gf))
    real_at = m._risk_paths_at

    def tip_fails(root, ref):
        return ([], "git-failed", "") if ref and ref.startswith(g("rev-parse", "refs/remotes/r1/main").stdout.strip()) else real_at(root, ref)
    with patch.object(m, "_risk_paths_mainline_tips", lambda root: ([g("rev-parse", "refs/remotes/r1/main").stdout.strip()], None)), \
            patch.object(m, "_risk_paths_at", tip_fails):
        rf = _rkp_quick(d, "origin/feat..HEAD", [_RKP_CS])
    check("S67(補讀主線頂端那一版 git 讀不出): 一樣 high、命中付款那支", rf.get("tier") == "high" and (rf.get("risk_paths") or {}).get("hits") == [_RKP_CS], str(rf))
    with patch.object(m, "_risk_paths_mainline_tips", lambda root: ([], "decl-git-failed")), \
            patch.object(m, "_diff_changed_names", lambda *a, **k: None):
        nu = m._risk_paths_result(d, "origin/feat..HEAD")
    check("S67(補讀失敗、改動檔名列不出來): 照分岔點那版的清單升(當成改到)、停在那裡——why 照舊是空的、ref 是分岔點,不掉進退路",
          nu.get("_up") == "names-unknown" and nu.get("why") == "" and nu.get("ref") == base, str(nu))
    ud, _ug, uw, uc, ubase = _rkp_repo("{壞")
    _rkp_edit(uw, _RKP_CS)
    uc("pay")
    with patch.object(m, "_risk_paths_mainline_tips", lambda root: ([], "decl-git-failed")):
        un = m._risk_paths_result(ud, f"{ubase}..HEAD")
    check("S67(分岔點那版讀不懂、補讀失敗): 照讀不懂當成改到、停在那裡——why 照舊是空的、ref 是分岔點,不掉進退路",
          un.get("_up") == "unreadable" and un.get("why") == "" and un.get("ref") == ubase and un.get("state") == "unreadable", str(un))
    od, _og, ow, oc, _o1, o2 = _rkp_orphan(_rkp_decl("src/Payments/**"))
    _rkp_edit(ow, _RKP_CS)
    o3 = oc("orphan pay")
    with patch.object(m, "_risk_paths_mainline_tips", lambda root: ([], "decl-git-failed")):
        lo = m._risk_paths_result(od, f"{o2}..{o3}")
    check("S67(算不出分岔點、補讀失敗): 照保守判斷當成改到,不拿被審分支自己的清單列命中",
          lo.get("_up") == "no-common-ancestor" and lo.get("hits") == [] and lo.get("why") == "no-common-ancestor", str(lo))
    g("checkout", "-q", f1)
    g("checkout", "-qb", "cat")
    _rkp_edit(w, _RKP_CAT)
    c("catalog")
    with patch.object(m, "_risk_paths_mainline_tips", lambda root: ([], "decl-git-failed")), \
            patch.object(m, "_risk_paths_remote_tips", lambda root: ([], "decl-git-failed")):
        cat = _rkp_quick(d, f"{f1}..HEAD", [_RKP_CAT])
    check("S67(沒改到清單列的路徑、補讀時 git 失敗): 終點那版沒有清單 → 照退路判、不升", cat.get("tier") == "standard", str(cat))
    over = _rkp_quick(d, f"{f1}..HEAD", [_RKP_CAT])
    check("S67(沒改到清單列的路徑、內容不同的清單超過上限): 讀不完 → 往嚴的那邊倒(high)",
          over.get("tier") == "high" and "內容不同的敏感路徑清單超過" in (over.get("tier_reason") or ""), str(over))
    print("  ✓ t_risk_paths_fork_kept_when_extra_fails")


def t_risk_paths_pushed_boundary_unnamed_mainline():
    """[S68] 主線不叫 main 或 master、遠端也沒設 HEAD(主線頂端一個也列不到),範圍從空樹算(新分支第一次推)、同一個提交刪掉清單又改付款那支:
    遠端已有的提交(範圍終點可達、不在任何遠端追蹤分支上的提交的邊界)那一版的清單也併 → high、命中、理由講另併了遠端已有的提交的清單。
    本機一個遠端追蹤分支都沒有時沒有已推的版本可讀(計劃已寫的缺口)→ 不升,也不列整條歷史。翻紅釘:不併遠端已有的提交 → 第一組回 standard。"""
    from types import SimpleNamespace
    from unittest.mock import patch
    m = _load_lumos_inproc()
    d, g, w, c, base = _rkp_repo(_rkp_decl("src/Payments/**"), branch=False)
    g("branch", "-m", "main", "trunk")
    g("update-ref", "refs/remotes/origin/trunk", base)
    g("checkout", "-qb", "feat")
    g("rm", "-q", _RKP_REL)
    _rkp_edit(w, _RKP_CS)
    c("drop list and pay")
    check("S68 前置:主線頂端一個也列不到、遠端已有的提交是主線那一個",
          m._risk_paths_mainline_tips(d) == ([], None) and m._risk_paths_pushed_boundary(d, None) == ([base], None),
          str((m._risk_paths_mainline_tips(d), m._risk_paths_pushed_boundary(d, None))))
    out = _rkp_quick(d, f"{_RKP_EMPTY_TREE}..HEAD", [_RKP_CS])
    rp = out.get("risk_paths") or {}
    check("S68: high、命中付款資料夾那兩支(從空樹算每支檔都是新增)、why 是 no-base",
          out.get("tier") == "high" and rp.get("hits") == [_RKP_OLD, _RKP_CS] and rp.get("why") == "no-base", str(out))
    check("S68: 理由講範圍從空樹算、另併了遠端已有的提交的清單",
          out.get("tier_reason") == f"改到專案宣告的敏感路徑({_RKP_OLD}、{_RKP_CS};範圍從空樹算,讀的是範圍終點那一版的清單,另併了遠端已有的提交的清單)",
          str(out.get("tier_reason")))
    wt = _rkp_quick(d, _RKP_EMPTY_TREE, [_RKP_CS])
    check("S68(範圍終點是工作目錄): 一樣 high、命中", wt.get("tier") == "high" and (wt.get("risk_paths") or {}).get("hits") == [_RKP_OLD, _RKP_CS], str(wt))
    with patch.object(m, "_risk_paths_pushed_boundary", lambda root, head: ([], "decl-git-failed")):
        gf = _rkp_quick(d, f"{_RKP_EMPTY_TREE}..HEAD", [_RKP_CS])
    check("S68(列遠端已有的提交時 git 失敗): 只略過那一類,遠端分支頂端那版的清單照併 → high、命中",
          gf.get("tier") == "high" and _RKP_CS in ((gf.get("risk_paths") or {}).get("hits") or []), str(gf))
    feat = g("rev-parse", "HEAD").stdout.strip()
    with patch.object(m, "_risk_paths_pushed_boundary", lambda root, head: ([], "decl-git-failed")):
        ex = m._risk_paths_extra_refs(d, _RKP_EMPTY_TREE, "no-base", feat, feat)
    check("S68(列遠端已有的提交失敗): 回失敗、但其他類照列(遠端分支頂端那一版)", ex == ([(base, "遠端分支頂端")], "decl-git-failed"), str(ex))
    with patch.object(m, "_risk_paths_mainline_tips", lambda root: ([base], None)):
        ex = m._risk_paths_extra_refs(d, _RKP_EMPTY_TREE, "no-base", feat, feat)
    check("S68(主線頂端跟遠端已有的提交是同一個): 只列一次", ex == ([(base, "主線頂端")], None), str(ex))
    real = m._lens_git

    def fail_at(word):
        def f(root, *a, **k):
            return SimpleNamespace(returncode=128, stdout="", stderr="boom") if a and a[0] == word else real(root, *a, **k)
        return f
    for word in ("for-each-ref", "rev-list"):
        with patch.object(m, "_lens_git", fail_at(word)):
            got = m._risk_paths_pushed_boundary(d, None)
        check(f"S68(列遠端已有的提交、{word} 失敗): 回失敗、不當成沒有", got == ([], "decl-git-failed"), str(got))
    got = m._risk_paths_pushed_boundary(d, "no-such-ref")
    check("S68(範圍終點解不出提交): 回失敗、不當成沒有", got == ([], "decl-git-failed"), str(got))
    for n_b, want in ((m._RISK_PATHS_MAINLINE_MAX, "ok"), (m._RISK_PATHS_MAINLINE_MAX + 1, "too-many-mainlines")):
        lines = "\n".join(["-" + f"{i:040x}" for i in range(1, n_b + 1)] + [feat])

        def many(root, *a, _lines=lines, **k):
            if a and a[0] == "cat-file":   # 每個候選各帶一份內容不同的清單(假的物件編號,逐行一個)
                return SimpleNamespace(returncode=0, stdout="".join(f"{0xabc000 + i:040x}\n" for i in range(k.get("data", "").count("\n"))), stderr="")
            return SimpleNamespace(returncode=0, stdout=_lines + "\n", stderr="") if a and a[0] == "rev-list" else real(root, *a, **k)
        with patch.object(m, "_lens_git", many):
            got = m._risk_paths_pushed_boundary(d, None)
        ok = (len(got[0]) == n_b and got[1] is None) if want == "ok" else got == ([], "too-many-mainlines")
        check(f"S68(遠端已有的提交 {n_b} 個、各帶不同清單): 上限 {m._RISK_PATHS_MAINLINE_MAX} 份以內照列、超過回超過上限", ok, str(got))
    g("checkout", "-q", "trunk")
    far = _rkp_quick(d, f"{_RKP_EMPTY_TREE}..feat", [_RKP_CS])
    check("S68(範圍終點不是目前所在的提交): 照範圍終點找遠端已有的提交 → 一樣 high", far.get("tier") == "high", str(far))
    g("checkout", "-q", "feat")
    g("update-ref", "-d", "refs/remotes/origin/trunk")
    calls = []
    real = m._lens_git

    def spy(root, *a, **k):
        calls.append(a)
        return real(root, *a, **k)
    with patch.object(m, "_lens_git", spy):
        none = m._risk_paths_pushed_boundary(d, None)
    check("S68(本機沒有任何遠端追蹤分支): 回空的、沒有跑列歷史的那一次 git", none == ([], None) and not any("rev-list" in x for x in calls), str((none, calls)))
    no = _rkp_quick(d, f"{_RKP_EMPTY_TREE}..HEAD", [_RKP_CS])
    check("S68(本機沒有任何遠端追蹤分支): 不升", no.get("tier") == "standard", str(no))
    print("  ✓ t_risk_paths_pushed_boundary_unnamed_mainline")


def t_risk_paths_local_mainline_tag_shadow():
    """[S69] 有一個叫 main 的標籤指到舊提交時,本機主線頂端照讀 main 這個分支(不被同名標籤蓋過)。
    翻紅釘:照裸名 main 解 → 列到的是標籤那個舊提交、分支頂端不在清單裡。"""
    m = _load_lumos_inproc()
    d, g, w, c, base = _rkp_repo(None, branch=False)
    g("tag", "main", base)
    w(_RKP_REL, _rkp_decl("src/Payments/**"))
    tip = c("main adds list")
    tips, err = m._risk_paths_mainline_tips(d)
    check("S69: 本機主線頂端是 main 分支的頂端、不是同名標籤", err is None and tip in tips and base not in tips, str((tips, err, base, tip)))
    print("  ✓ t_risk_paths_local_mainline_tag_shadow")


def t_risk_paths_bare_dir_pattern():
    """[S70] 樣式沒有萬用字元時照 git 的路徑樣式規則,同時比對同名的檔與同名資料夾底下的檔:寫 src/Payments 時改付款資料夾裡的檔 → high;
    寫一支檔的完整路徑照舊只比那支檔;只是開頭相同的較短名字(src/Pay)不比到 src/Payments 底下。翻紅釘:沒有萬用字元時只照字面比 → 第一組回 standard。"""
    m = _load_lumos_inproc()
    out = _rkp_one(_rkp_decl("src/Payments"), _RKP_CS)
    check("S70: 寫 src/Payments、改 src/Payments 底下的檔 → high、命中", out.get("tier") == "high" and (out.get("risk_paths") or {}).get("hits") == [_RKP_CS], str(out))
    f = _rkp_one(_rkp_decl(_RKP_CS), _RKP_CS)
    check("S70: 寫一支檔的完整路徑 → 照舊命中那支", f.get("tier") == "high" and (f.get("risk_paths") or {}).get("hits") == [_RKP_CS], str(f))
    p = _rkp_one(_rkp_decl("src/Pay"), _RKP_CS)
    check("S70: 寫 src/Pay → 不比到 src/Payments 底下", p.get("tier") == "standard", str(p))
    wild = m._risk_paths_shape({"paths": ["src/Pay*/x.cs", "src/Pay?ents/y.cs", "src/Payments/**", "src/Payments"]})
    check("S70: 結尾不是 /** 的樣式(有沒有星號、問號都一樣)多一條底下的寫法,結尾是 /** 的照原樣、不重複",
          wild == (["src/Pay*/x.cs", "src/Pay*/x.cs/**", "src/Pay?ents/y.cs", "src/Pay?ents/y.cs/**", "src/Payments/**", "src/Payments"], None), str(wild))
    for pat, f in (("src/Pay?ents", "src/Payments/a.cs"), ("src/*/Payments", "src/x/Payments/a.cs"), ("**/app/Secrets", "x/y/app/Secrets/k"),
                   ("src/*Pay", "src/FooPay/z.cs")):
        pats, err = m._risk_paths_shape({"paths": [pat]})
        check(f"S70(有萬用字元的資料夾 {pat}): 比到底下的 {f}", err is None and m._glob_first_match(f, pats) is not None, str((pats, err)))
    q = _rkp_one(_rkp_decl("src/Pay?ents"), _RKP_CS)
    check("S70: 寫 src/Pay?ents、改付款資料夾裡的檔 → high、命中", q.get("tier") == "high" and (q.get("risk_paths") or {}).get("hits") == [_RKP_CS], str(q))
    print("  ✓ t_risk_paths_bare_dir_pattern")


def t_risk_paths_remote_tips_unnamed():
    """[S71] 主線不叫 main 或 master、遠端沒設 HEAD、本機沒有主線分支,分支在主線還沒有清單時開出去、主線之後才加清單:
    遠端分支頂端那一版的清單也併(不看名字)→ 範圍從空樹算、從分岔點算都 high、命中。遠端分支頂端照宣告檔的物件編號去重:
    清單一樣的不重讀、沒有宣告檔的不列;列頂端或查物件編號時 git 失敗回失敗;不同的清單超過 8 份回超過上限。
    翻紅釘:不併遠端分支頂端 → 第一組回 standard。"""
    from types import SimpleNamespace
    from unittest.mock import patch
    m = _load_lumos_inproc()
    d, g, w, c, base = _rkp_repo(None, branch=False)
    g("branch", "-m", "main", "trunk")
    g("checkout", "-qb", "feat")
    g("checkout", "-q", "trunk")
    w(_RKP_REL, _rkp_decl("src/Payments/**"))
    listed = c("trunk adds list")
    g("update-ref", "refs/remotes/origin/trunk", listed)
    g("checkout", "-q", "feat")
    g("branch", "-qD", "trunk")
    _rkp_edit(w, _RKP_CS)
    c("pay")
    check("S71 前置:主線頂端一個也列不到、遠端已有的提交只有分岔那一版(沒有清單,不列)",
          m._risk_paths_mainline_tips(d) == ([], None) and m._risk_paths_pushed_boundary(d, None) == ([], None)
          and m._risk_paths_at(d, base)[1] == "missing", str(m._risk_paths_pushed_boundary(d, None)))
    for rng in (f"{_RKP_EMPTY_TREE}..HEAD", f"{base}..HEAD"):
        out = _rkp_quick(d, rng, [_RKP_CS])
        check(f"S71({rng[:12]}…): high、命中付款那支、理由講另併了遠端分支頂端的清單",
              out.get("tier") == "high" and _RKP_CS in ((out.get("risk_paths") or {}).get("hits") or [])
              and "另併了遠端分支頂端的清單" in (out.get("tier_reason") or ""), str(out))
    tree = g("rev-parse", listed + "^{tree}").stdout.strip()
    g("update-ref", "refs/remotes/origin/same", g("commit-tree", tree, "-p", listed, "-m", "same list").stdout.strip())
    g("update-ref", "refs/remotes/origin/none", base)
    same = g("rev-parse", "refs/remotes/origin/same").stdout.strip()
    got = m._risk_paths_remote_tips(d)
    check("S71(清單一樣的另一條、沒有清單的一條): 只列一個頂端(清單一樣的兩條取一條、沒有清單的不列)",
          got[1] is None and len(got[0]) == 1 and got[0][0] in (listed, same), str(got))
    real = m._lens_git
    for word in ("for-each-ref", "cat-file"):
        def f(root, *a, _w=word, **k):
            return SimpleNamespace(returncode=128, stdout="", stderr="boom") if a and a[0] == _w else real(root, *a, **k)
        with patch.object(m, "_lens_git", f):
            got = m._risk_paths_remote_tips(d)
        check(f"S71({word} 失敗): 回失敗、不當成沒有", got == ([], "decl-git-failed"), str(got))
    for i in range(1, m._RISK_PATHS_MAINLINE_MAX + 1):
        w(_RKP_REL, _rkp_decl(f"src/P{i}/**"))
        g("update-ref", f"refs/remotes/v{i}/x", c(f"list v{i}"))
    got = m._risk_paths_remote_tips(d)
    check(f"S71(不同的清單 {m._RISK_PATHS_MAINLINE_MAX + 1} 份): 回超過上限", got == ([], "too-many-mainlines"), str(got))
    g("update-ref", "-d", "refs/remotes/v1/x")
    got = m._risk_paths_remote_tips(d)
    check(f"S71(不同的清單 {m._RISK_PATHS_MAINLINE_MAX} 份): 照列", got[1] is None and len(got[0]) == m._RISK_PATHS_MAINLINE_MAX, str(got))
    print("  ✓ t_risk_paths_remote_tips_unnamed")


def t_risk_paths_extra_category_fail_keeps_others():
    """[S72] 補讀的某一類失敗(遠端已有的提交超過上限、或 git 失敗)只略過那一類,其他類(主線頂端、範圍起點、遠端分支頂端)讀到的照併、照比:
    本機 main 落後在沒有清單的提交、遠端追蹤分支 main 有清單,分支合進 9 個遠端分支後改付款那支 → 一樣 high、命中。
    翻紅釘:一類失敗就整份補讀作廢 → 合併後回 standard。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    d, g, w, c, base = _rkp_repo(None, branch=False)
    w(_RKP_REL, _rkp_decl("src/Payments/**"))
    listed = c("list")
    g("update-ref", "refs/remotes/origin/main", listed)
    g("reset", "-q", "--hard", base)
    for i in range(1, 10):
        g("checkout", "-qb", f"b{i}", base)
        w(f"f{i}.txt", f"{i}\n")
        w(_RKP_REL, _rkp_decl(f"docs/b{i}/**"))
        g("update-ref", f"refs/remotes/origin/b{i}", c(f"b{i}"))
    g("checkout", "-qb", "feat", "main")
    _rkp_edit(w, _RKP_CS)
    c("pay")
    before = _rkp_quick(d, f"{base}..HEAD", [_RKP_CS])
    for i in range(1, 10):
        g("merge", "-q", "--no-ff", "-s", "ours", "-m", f"m{i}", f"refs/remotes/origin/b{i}")   # 各帶不同清單,照自己這邊的樹合(不衝突)
    check("S72 前置:合併前 high;合併後遠端已有的提交帶內容不同的清單超過上限",
          before.get("tier") == "high" and m._risk_paths_pushed_boundary(d, None) == ([], "too-many-mainlines"), str(before))
    out = _rkp_quick(d, f"{base}..HEAD", [_RKP_CS])
    check("S72(遠端已有的提交超過上限): 主線頂端那版照併 → high、命中付款那支",
          out.get("tier") == "high" and _RKP_CS in ((out.get("risk_paths") or {}).get("hits") or []), str(out))
    ex, err = m._risk_paths_extra_refs(d, base, "", base, None)
    check("S72: 補讀清單回超過上限、但主線頂端照列", err == "too-many-mainlines" and (listed, "主線頂端") in ex, str((ex, err)))
    ex2, err2 = m._risk_paths_extra_refs(d, "no-such-ref", "", base, None)
    check("S72: 範圍起點解不出提交、另一類超過上限 → 回超過上限(讀不完的不能被 git 失敗蓋掉)、其他類照列",
          err2 == "too-many-mainlines" and (listed, "主線頂端") in ex2, str((ex2, err2)))
    with patch.object(m, "_risk_paths_pushed_boundary", lambda root, head: ([], None)), \
            patch.object(m, "_risk_paths_remote_tips", lambda root: ([], None)):
        ex3, err3 = m._risk_paths_extra_refs(d, "no-such-ref", "", base, None)
    check("S72: 範圍起點解不出提交(別類沒失敗)→ 記這一類的 git 失敗、其他類照列",
          err3 == "decl-git-failed" and (listed, "主線頂端") in ex3, str((ex3, err3)))
    for i in range(1, 10):
        g("update-ref", "-d", f"refs/remotes/origin/b{i}")
    with patch.object(m, "_risk_paths_mainline_tips", lambda root: ([], "decl-git-failed")), \
            patch.object(m, "_risk_paths_pushed_boundary", lambda root, head: ([], "decl-git-failed")):
        rt = _rkp_quick(d, f"{base}..HEAD", [_RKP_CS])
    check("S72(主線頂端與遠端已有的提交都失敗): 遠端分支頂端那版照併 → high、命中",
          rt.get("tier") == "high" and _RKP_CS in ((rt.get("risk_paths") or {}).get("hits") or []), str(rt))
    print("  ✓ t_risk_paths_extra_category_fail_keeps_others")


def t_risk_paths_over_cap_fails_closed():
    """[S73] 補讀時只算真的帶清單、內容不同的版本;內容不同的清單超過 8 份讀不完時往嚴的那邊倒(當成改到),不整類丟掉再走只看終點那一版的退路:
    主線叫 trunk、分支開出去後 trunk 才加清單、本機沒有 trunk,另有 8 條遠端分支各帶不同清單(共 9 份)→ 改付款那支仍是 high、理由講清單太多;
    遠端或主線候選很多但都沒有清單 → 不算超過上限(沒有東西要讀)、不升。翻紅釘:超過上限整類丟掉 → 第一組回 standard。"""
    m = _load_lumos_inproc()
    cap = m._RISK_PATHS_MAINLINE_MAX
    d, g, w, c, base = _rkp_repo(None, branch=False)
    g("branch", "-m", "main", "trunk")
    g("checkout", "-qb", "feat")
    g("checkout", "-q", "trunk")
    w(_RKP_REL, _rkp_decl("src/Payments/**"))
    g("update-ref", "refs/remotes/origin/trunk", c("trunk adds list"))
    for i in range(1, cap + 1):
        w(_RKP_REL, _rkp_decl(f"docs/x{i}/**"))
        g("update-ref", f"refs/remotes/o{i}/x", c(f"list {i}"))
    g("checkout", "-q", "feat")
    g("branch", "-qD", "trunk")
    _rkp_edit(w, _RKP_CS)
    c("pay")
    check("S73 前置:遠端分支頂端帶清單、內容不同的超過上限", m._risk_paths_remote_tips(d) == ([], "too-many-mainlines"), str(m._risk_paths_remote_tips(d)))
    for rng in (f"{base}..HEAD", f"{_RKP_EMPTY_TREE}..HEAD"):
        out = _rkp_quick(d, rng, [_RKP_CS])
        check(f"S73({rng[:12]}…,清單 {cap + 1} 份): 往嚴的那邊倒 → high、理由講內容不同的清單太多",
              out.get("tier") == "high" and "內容不同的敏感路徑清單超過" in (out.get("tier_reason") or ""), str(out))
    e, ge, we, ce, eb = _rkp_repo(None)
    for i in range(1, cap + 2):
        we(f"n{i}.txt", f"{i}\n")
        sha = ce(f"n{i}")
        ge("update-ref", f"refs/remotes/r{i}/main", sha)
        ge("update-ref", f"refs/remotes/r{i}/side", sha)
    check("S73(候選很多但都沒有清單): 主線頂端、遠端分支頂端都回空、不算超過上限",
          m._risk_paths_mainline_tips(e) == ([], None) and m._risk_paths_remote_tips(e) == ([], None),
          str((m._risk_paths_mainline_tips(e), m._risk_paths_remote_tips(e))))
    none = _rkp_quick(e, f"{eb}..HEAD", [_RKP_CAT])
    check("S73(候選很多但都沒有清單): 不因敏感路徑升級", not (none.get("risk_paths") or {}).get("hits") and none.get("tier") != "high", str(none))
    f, gf, wf, cf, fb = _rkp_repo(None)
    for i in range(1, cap + 2):
        wf(_RKP_REL, _rkp_decl(f"docs/m{i}/**"))
        gf("update-ref", f"refs/remotes/m{i}/main", cf(f"m{i}"))
    check(f"S73(主線候選帶 {cap + 1} 份不同清單): 主線頂端那一類也回超過上限",
          m._risk_paths_mainline_tips(f) == ([], "too-many-mainlines"), str(m._risk_paths_mainline_tips(f)))
    calls = []
    orig_git = m._lens_git
    m._lens_git = lambda *a, **k: calls.append(a) or orig_git(*a, **k)
    try:
        empty = m._risk_paths_listed(f, [])
    finally:
        m._lens_git = orig_git
    check("S73(沒有候選): 回空、不呼叫 git(沒有遠端的專案每次分級不多跑一次)", empty == ([], None) and not calls, str((empty, calls)))
    print("  ✓ t_risk_paths_over_cap_fails_closed")


def t_risk_paths_dir_pattern_any_level_and_self():
    """[S74] 樣式照 git 路徑樣式規則:只有一段、結尾帶斜線的資料夾寫法(Payments/)比對任何層級的同名資料夾底下;
    結尾是斜線或 /** 的資料夾寫法另比對資料夾路徑本身(子模組在 git 裡是一筆路徑,換指標時改動檔名只列 src/Payments)。只會多比到。
    翻紅釘:Payments/ 只錨在專案根 → 改 src/Payments 底下的檔回 standard;結尾 /** 不比本身 → 子模組換指標回 standard。"""
    m = _load_lumos_inproc()
    pats, err = m._risk_paths_shape({"paths": ["Payments/"]})
    check("S74(Payments/): 比到任何層級的 Payments 底下、不比到 PaymentsX",
          err is None and all(m._glob_first_match(x, pats) is not None for x in ("Payments/a.cs", "src/Payments/a.cs", "a/b/Payments/c/d.cs"))
          and m._glob_first_match("src/PaymentsX/a.cs", pats) is None, str((pats, err)))
    bad = m._risk_paths_shape({"paths": ["*/"]})
    check("S74(*/): 只有一段而且是萬用字元 → 太寬、讀不懂", bad[1] is not None, str(bad))
    for pat, path in (("src/Payments/", "src/Payments"), ("src/Payments/**", "src/Payments"), ("**/app/Secrets/**", "x/app/Secrets"),
                      ("Payments/", "src/Payments")):
        pats, err = m._risk_paths_shape({"paths": [pat]})
        check(f"S74({pat}): 比到資料夾路徑本身 {path}", err is None and m._glob_first_match(path, pats) is not None, str((pats, err)))
    for pat in ("src/Payments/", "src/Payments/**", "Payments/"):
        d, g, w, _c = _role_git_repo()   # 子模組資料夾不在工作目錄,不能用 add -A(會把那一筆從索引拿掉),直接提交索引
        w(_RKP_REL, _rkp_decl(pat))
        g("add", _RKP_REL)
        g("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",src/Payments")
        g("commit", "-qm", "base")
        base = g("rev-parse", "HEAD").stdout.strip()
        g("checkout", "-qb", "feat")
        g("update-index", "--cacheinfo", "160000," + "2" * 40 + ",src/Payments")
        g("commit", "-qm", "bump submodule")
        check(f"S74({pat}) 前置:分支只換了子模組指標", g("diff", "--name-only", f"{base}..HEAD").stdout.split() == ["src/Payments"],
              g("diff", "--name-only", f"{base}..HEAD").stdout)
        out = _rkp_quick(d, f"{base}..HEAD", ["src/Payments"])
        check(f"S74({pat}): 子模組換指標 → high、命中 src/Payments",
              out.get("tier") == "high" and (out.get("risk_paths") or {}).get("hits") == ["src/Payments"], str(out))
    one = _rkp_one(_rkp_decl("Payments/"), _RKP_CS)
    check("S74(Payments/): 改 src/Payments 底下的付款檔 → high、命中", one.get("tier") == "high" and (one.get("risk_paths") or {}).get("hits") == [_RKP_CS], str(one))
    print("  ✓ t_risk_paths_dir_pattern_any_level_and_self")


def t_risk_paths_extra_unreadable_with_category_fail():
    """[S75] 補讀的某一版讀不懂、同時另一類補讀失敗(git 讀不出或內容不同的清單超過上限)→ 照讀不懂升 high、理由講讀不懂的是哪一版,
    不走只看終點那一版的退路(終點那版沒有宣告檔時退路不升)。有分岔點與算不出分岔點(跟主線沒有共同祖先)兩條路各一組。
    翻紅釘:補讀失敗時先比那一步不把補讀那一版讀不懂當成改到 → 回 standard。"""
    from unittest.mock import patch
    m = _load_lumos_inproc()
    t, tg, tw, tc, old = _rkp_repo(None, branch=False)
    tw(_RKP_REL, "{壞")
    broken = tc("mainline adds broken list")
    tg("checkout", "-qb", "feat", old)
    tg("update-ref", "refs/heads/main", old)
    tg("update-ref", "refs/remotes/origin/main", broken)
    _rkp_edit(tw, _RKP_CS)
    tc("pay")
    want = f"敏感路徑宣告檔讀不懂({m._RISK_PATHS_BAD_JSON};讀不懂的是主線頂端 {broken[:12]} 那一版),當成改到"
    for label, fail in (("另一類 git 讀不出", ([], "decl-git-failed")), ("另一類超過上限", ([], "too-many-mainlines"))):
        with patch.object(m, "_risk_paths_pushed_boundary", lambda root, head, _f=fail: _f):
            out = _rkp_quick(t, f"{old}..HEAD", [_RKP_CS])
        check(f"S75(有分岔點、{label}): 主線頂端讀不懂 → high、理由逐字講讀不懂的是主線頂端那一版",
              out.get("tier") == "high" and out.get("tier_reason") == want, str(out))
    d, g, w, c, main_sha, o1 = _rkp_lone_second_push(main_decl="{壞")
    w(_RKP_CS, "class P {}\n")
    c("orphan adds payment file")
    check("S75 前置:孤兒分支跟主線沒有共同祖先、孤兒分支沒有宣告檔、主線頂端讀不懂",
          g("merge-base", o1, "main").returncode == 1 and m._risk_paths_at(d, o1)[1] == "missing" and m._risk_paths_at(d, main_sha)[1] == "unreadable", "")
    with patch.object(m, "_risk_paths_pushed_boundary", lambda root, head: ([], "decl-git-failed")):
        lost = _rkp_quick(d, f"{o1}..HEAD", [_RKP_CS])
    check("S75(算不出分岔點、另一類 git 讀不出): 主線頂端讀不懂 → high、理由講讀不懂的是主線頂端那一版",
          lost.get("tier") == "high" and "讀不懂的是主線頂端" in (lost.get("tier_reason") or ""), str(lost))
    print("  ✓ t_risk_paths_extra_unreadable_with_category_fail")


def t_risk_paths_star_tail_matches_self():
    """[S76] 結尾是 /* 的樣式(星號會跨斜線,管的範圍跟 /** 一樣)也比對資料夾路徑本身:子模組換指標時改動檔名只列 src/Payments,
    寫 src/Payments/* 要跟 src/Payments/** 一樣升 high;結尾是 /*.cs 這種帶副檔名的不多比路徑本身。
    翻紅釘:只有結尾 /** 才比路徑本身 → 子模組那組回 standard。"""
    m = _load_lumos_inproc()
    pats, err = m._risk_paths_shape({"paths": ["src/Payments/*"]})
    check("S76(src/Payments/*): 比到資料夾路徑本身 src/Payments", err is None and m._glob_first_match("src/Payments", pats) is not None, str((pats, err)))
    pats2, _e = m._risk_paths_shape({"paths": ["src/Payments/*.cs"]})
    check("S76(src/Payments/*.cs): 不比資料夾路徑本身、展開只多一條底下的每支檔",
          m._glob_first_match("src/Payments", pats2) is None and pats2 == ["src/Payments/*.cs", "src/Payments/*.cs/**"], str(pats2))
    d, g, w, _c = _role_git_repo()
    w(_RKP_REL, _rkp_decl("src/Payments/*"))
    g("add", _RKP_REL)
    g("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",src/Payments")
    g("commit", "-qm", "base")
    base = g("rev-parse", "HEAD").stdout.strip()
    g("checkout", "-qb", "feat")
    g("update-index", "--cacheinfo", "160000," + "2" * 40 + ",src/Payments")
    g("commit", "-qm", "bump submodule")
    out = _rkp_quick(d, f"{base}..HEAD", ["src/Payments"])
    check("S76(src/Payments/*): 子模組換指標 → high、命中 src/Payments",
          out.get("tier") == "high" and (out.get("risk_paths") or {}).get("hits") == ["src/Payments"], str(out))
    print("  ✓ t_risk_paths_star_tail_matches_self")


def t_risk_paths_listed_keeps_submodule_decl():
    """[S77] 補讀候選那一版的宣告檔位置是子模組(cat-file 不管自訂格式、回「<編號> submodule」)時不篩掉:留給讀宣告檔那一步判讀不懂、
    照讀不懂升 high,跟主要那一版遇到同樣狀態的判法一致;git 回不認得的格式時回讀不出,不當成沒有清單。
    翻紅釘:只認 40 碼那一種輸出 → 子模組那一版被篩掉、回 standard。"""
    import types
    from unittest.mock import patch
    m = _load_lumos_inproc()
    d, g, w, c, base = _rkp_repo(None, branch=False)
    g("checkout", "-q", "--detach")
    g("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + "," + _RKP_REL)
    g("commit", "-qm", "list path is a submodule")
    sm = g("rev-parse", "HEAD").stdout.strip()
    g("update-ref", "refs/remotes/o1/x", sm)
    g("checkout", "-qb", "feat", base)
    _rkp_edit(w, _RKP_CS)
    c("pay")
    check("S77 前置:那一版的宣告檔位置是子模組、讀宣告檔那一步判讀不懂", m._risk_paths_at(d, sm)[1] == "unreadable", str(m._risk_paths_at(d, sm)))
    check("S77: 遠端分支頂端那一類照列子模組那一版", m._risk_paths_remote_tips(d) == ([sm], None), str(m._risk_paths_remote_tips(d)))
    out = _rkp_quick(d, f"{base}..HEAD", [_RKP_CS])
    check("S77: 補讀那一版的宣告檔位置是子模組 → high、理由講讀不懂的是遠端分支頂端那一版",
          out.get("tier") == "high" and "讀不懂的是遠端分支頂端" in (out.get("tier_reason") or ""), str(out))
    fake = types.SimpleNamespace(returncode=0, stdout=f"{sm} weird\n", stderr="")
    with patch.object(m, "_lens_git", lambda *a, **k: fake):
        odd = m._risk_paths_listed(d, [sm])
    check("S77: cat-file 回不認得的格式 → 讀不出(decl-git-failed),不當成沒有清單", odd == ([], "decl-git-failed"), str(odd))
    miss = types.SimpleNamespace(returncode=0, stdout=f"{sm}:{_RKP_REL} missing\n", stderr="")
    with patch.object(m, "_lens_git", lambda *a, **k: miss):
        gone = m._risk_paths_listed(d, [sm])
    check("S77: 沒有那支檔(missing)照舊不列、不算失敗", gone == ([], None), str(gone))
    print("  ✓ t_risk_paths_listed_keeps_submodule_decl")


def t_risk_paths_every_tier_call_passes_risk():
    """[S78] 主程式裡每一個呼叫分級函式 _pitfall_tier 的地方都明帶 risk=(敏感路徑的判定):不帶時那一條升級來源會悄悄少掉
    (預設是少升的方向)。翻紅釘:任一呼叫點拿掉 risk= → 紅。"""
    import ast
    tree = ast.parse(open(GRAPHCTL, encoding="utf-8").read())
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "_pitfall_tier"]
    missing = [n.lineno for n in calls if not any(k.arg == "risk" for k in n.keywords)]
    check("S78: 至少有一個呼叫點、每個呼叫點都帶 risk=", bool(calls) and not missing, f"呼叫點 {len(calls)} 個,沒帶 risk 的行 {missing}")
    print("  ✓ t_risk_paths_every_tier_call_passes_risk")


def t_pitfalls_diff_node_flavor_by_package_json():
    """[iOS/Node 補棧 2026-09-08]同樣是 .ts 檔,後端專案(package.json 沒前端框架)附 node 效能追問
    + node-idioms;前端專案(依賴有 vue)維持舊行為:不附 node 追問、慣例 skill 仍是 vue-idioms;
    沒有 package.json 也維持舊行為。.swift 檔附 swift 追問 + swift-idioms。
    翻紅釘:把 _stack_key_for_file 的 package.json 分流拔掉 → ①或②翻紅。"""
    import json as _json, subprocess as sp

    def mkrepo(pkg_deps, ext="ts"):
        root = Path(tempfile.mkdtemp(prefix="gctl-nodeflv-"))
        def git(*a): sp.run(["git", *a], cwd=root, capture_output=True)
        def commit(msg): git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", msg)
        git("init")
        if pkg_deps is not None:
            (root / "package.json").write_text(_json.dumps({"name": "x", "dependencies": pkg_deps}), encoding="utf-8")
        svc = root / "src" / "services"; svc.mkdir(parents=True)
        (svc / f"OrderService.{ext}").write_text("export const a = 1;\n", encoding="utf-8")
        commit("init")
        (svc / f"RefundService.{ext}").write_text("export const b = 2;\n", encoding="utf-8")
        commit("add")
        r = run(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root), "--json")
        return _json.loads([l for l in r.stdout.splitlines() if l.strip().startswith("{")][0])

    d_node = mkrepo({"fastify": "^5"})
    check("①後端 .ts:附 node 效能追問 + node-idioms",
          "node" in (d_node.get("stack_questions") or {}) and "node-idioms" in (d_node.get("arch_alignment") or {}).get("idiom_skills", []),
          str(d_node.get("stack_questions", {}).keys()) + str(d_node.get("arch_alignment")))
    d_vue = mkrepo({"vue": "^3"})
    check("②前端 .ts(依賴有 vue):不附 node 追問、慣例仍 vue-idioms",
          "node" not in (d_vue.get("stack_questions") or {}) and "vue-idioms" in (d_vue.get("arch_alignment") or {}).get("idiom_skills", []),
          str(d_vue.get("stack_questions", {}).keys()) + str(d_vue.get("arch_alignment")))
    d_none = mkrepo(None)
    check("③沒 package.json:舊行為(不附 node 追問、vue-idioms)",
          "node" not in (d_none.get("stack_questions") or {}) and "vue-idioms" in (d_none.get("arch_alignment") or {}).get("idiom_skills", []),
          str(d_none.get("arch_alignment")))
    d_swift = mkrepo(None, ext="swift")
    check("④.swift:附 swift 效能追問 + swift-idioms",
          "swift" in (d_swift.get("stack_questions") or {}) and "swift-idioms" in (d_swift.get("arch_alignment") or {}).get("idiom_skills", []),
          str(d_swift.get("stack_questions", {}).keys()) + str(d_swift.get("arch_alignment")))
    print("  ✓ t_pitfalls_diff_node_flavor_by_package_json")


def t_pitfalls_diff_prints_impact_lens_hint_human_only():
    """★2026-08-02:code-loop 的「派 reviewer 前跑 impact --diff 附 manifest」原本
    純紀律層、沒有任何機械提醒——當天編排者自己就忘了跑,而事後補跑第一行就是後來
    被證實違反合約的那個節點。★本測試釘住那句提示存在,而且只存在於人可讀輸出。★

    兩個斷言方向缺一不可:
    ① 人可讀輸出要有提示,★且必須帶真實的 range★(印成寫死的佔位符等於沒用——
       使用者無法直接複製貼上,提示的價值就沒了)。
    ② `--json` ★絕不能★有這行。`--json` 是 pre-push 讀 verdict 的路徑
       (scripts/hooks/pre-push:98),混進非 JSON 文字會讓解析端直接壞掉。

    ★刻意不驗的事★:不驗「impact 真的被跑了」「manifest 真的餵進 reviewer」——
    那不可觀測(派工在模型腦內),見 Projects/送審前impact鏡頭機械化_計劃 的誠實天花板。
    這條只買「提示印得出來、且沒污染 JSON」。

    ★翻紅釘★:把那行 print 拿掉 → ①翻紅;把它從 else 分支移到 as_json 分支外
    (兩邊都印)→ ②翻紅。"""
    import json as _json, subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-pflens-"))
    def git(*a): sp.run(["git", *a], cwd=root, capture_output=True)
    git("init"); git("config", "user.email", "t@t"); git("config", "user.name", "t")
    (root / "app.py").write_text("x = 1\n", encoding="utf-8")
    git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "init")
    (root / "app.py").write_text("x = 2\n", encoding="utf-8")
    git("add", "-A"); git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "c2")

    rng = "HEAD~1..HEAD"
    r = run(root, "pitfalls", "--diff", rng, "--repo", str(root))
    check("★前置★ 現場成立:人可讀分支真的跑到了(印得出 tier 行)",
          any(l.startswith("tier: ") for l in r.stdout.splitlines()), r.stdout)
    check("★人可讀輸出要有送審前 impact 鏡頭提示★",
          "lumos impact --diff" in r.stdout, r.stdout)
    check("★提示必須帶真實 range,不能是寫死的佔位符(否則無法直接複製)★",
          f"lumos impact --diff {rng}" in r.stdout, r.stdout)
    check("★提示要接上最後一里(2026-08-30 爆炸半徑供糧案唯一交付):跑完要貼進派工詞★",
          "貼進每一席的派工詞" in r.stdout and "貼內容不貼路徑" in r.stdout, r.stdout)

    rj = run(root, "pitfalls", "--diff", rng, "--repo", str(root), "--json")
    check("★前置★ 現場成立:--json 這一跑確實產出了 JSON",
          any(l.strip().startswith("{") for l in rj.stdout.splitlines()), rj.stdout)
    check("★--json 絕不能混進提示文字(pre-push 讀它拿 verdict,混了就解析壞)★",
          "lumos impact --diff" not in rj.stdout, rj.stdout)
    body = [l for l in rj.stdout.splitlines() if l.strip()]
    ok = True
    for l in body:
        try:
            _json.loads(l)
        except Exception:
            ok = False
    check("★--json 的每一行都必須是合法 JSON(沒有夾雜任何散文)★", ok, rj.stdout)


def t_pitfalls_spec():
    root = Path(tempfile.mkdtemp(prefix="gctl-pf-"))
    (root / ".git").mkdir()
    # 命中 payment + external-send
    md_hit = root / "hit.md"
    md_hit.write_text("# s\n## 目標\n接 stripe 收款後寄送通知。\n## 組件\n扣款流程。\n", encoding="utf-8")
    r = run(root, "pitfalls", str(md_hit), "--repo", str(root))
    check("pitfalls spec: 印通用 3 問", "併發" in r.stdout and "效能" in r.stdout and "資源" in r.stdout, r.stdout)
    check("pitfalls spec: 命中 payment 追問", "冪等" in r.stdout, r.stdout)
    check("pitfalls spec: 命中 external-send 追問", "去重" in r.stdout or "重試" in r.stdout, r.stdout)
    # --check 命中且無節 → rc 1
    r = run(root, "pitfalls", str(md_hit), "--repo", str(root), "--check")
    check("pitfalls --check: 命中無節 rc 1", r.returncode == 1, f"rc={r.returncode}\n{r.stdout}")
    # 補節 → rc 0
    md_ok = root / "ok.md"
    md_ok.write_text("# s\n## 目標\n接 stripe 收款。\n## 實務隱患\n冪等鍵用訂單號。\n", encoding="utf-8")
    r = run(root, "pitfalls", str(md_ok), "--repo", str(root), "--check")
    check("pitfalls --check: 有節 rc 0", r.returncode == 0, f"rc={r.returncode}\n{r.stdout}")
    # 零命中 → rc 0(無節也不擋)
    md_clean = root / "clean.md"
    md_clean.write_text("# s\n## 目標\n重構內部排序,無外部行為。\n## 組件\n拆函數。\n", encoding="utf-8")
    r = run(root, "pitfalls", str(md_clean), "--repo", str(root), "--check")
    check("pitfalls --check: 零命中無節 rc 0", r.returncode == 0, f"rc={r.returncode}\n{r.stdout}")
    check("pitfalls spec: 零命中只印通用問", "冪等" not in r.stdout, r.stdout)
    # 剝除:風險詞只在黑名單樣板節 → 不觸發
    md_tmpl = root / "tmpl.md"
    md_tmpl.write_text("# s\n## 目標\n" + "純內部整理。" * 20 +
                       "\n## 組件\n" + "改函數命名。" * 20 +
                       "\n## 審計修正紀錄\nr1 canary 抓到金流 stripe 扣款壞 ref。\n", encoding="utf-8")
    r = run(root, "pitfalls", str(md_tmpl), "--repo", str(root), "--check")
    check("pitfalls 剝除: 風險詞只在審計紀錄節 → --check rc 0", r.returncode == 0, f"rc={r.returncode}\n{r.stdout}")
    # md 不存在 → rc 2
    r = run(root, "pitfalls", str(root / "ghost.md"), "--repo", str(root))
    check("pitfalls: md 不存在 rc 2", r.returncode == 2, f"rc={r.returncode}")


def t_pitfalls_ask_risk_classes():
    """[已知坑機械前置 S0]pitfalls spec 模式加「反問風險類」廣度問——在場 LLM 自我分類,
    補寫死 4 類太少。①反問行出現(子字串對齊實際問句)②固定 3 問仍在③--check rc 語意不變。
    翻紅釘:拔反問行 → ①翻紅。"""
    print("t_pitfalls_ask_risk_classes")
    v = mkvault()
    root = v.parent
    md = root / "feat.md"
    md.write_text("# s\n## 目標\n前端加 refresh token 靜默續期。\n## 實務隱患\n併發見下。\n",
                  encoding="utf-8")
    r = run(root, "pitfalls", str(md), "--repo", str(root))
    check("★反問行:列出此功能碰到的風險類★", "列出此功能碰到的風險類" in r.stdout, r.stdout[:500])
    check("固定 3 問仍在(併發/效能/資源)",
          all(w in r.stdout for w in ("併發", "效能", "資源")), r.stdout[:500])
    # --check rc 語意不變(有實務隱患節 → rc0)
    rc = run(root, "pitfalls", str(md), "--repo", str(root), "--check")
    check("--check rc 語意不變(有節 rc0)", rc.returncode == 0, f"rc={rc.returncode}")


def t_pitfalls_known_pitfall():
    """[已知坑策展庫 v2]pitfalls 接 known-pitfall 節點(有 pitfall_ask+content-trigger)。
    ①白名單擴充:append pitfall_when/set pitfall_ask/pitfall_source 可用 ②spec 文本命中 corpus
    →pitfall_ask+source 攤出 ③無 pitfall_ask 的事故節點不誤觸 ④無 vault 降級=現況 ⑤--check rc 不變。
    翻紅釘:拔 vault 掃描 → ②翻紅;拔白名單擴充 → ①翻紅。★正向案用 --repo str(v)★"""
    print("t_pitfalls_known_pitfall")
    import subprocess
    v = mkvault()
    # ① 白名單:建 known-pitfall 節點(走 lumos new/append/set)
    r = run(v, "new", "system", "known-pitfall-rt")
    node = "Systems/known-pitfall-rt.md"
    ra = run(v, "append", node, "pitfall_when", "content:refresh.?token|refreshToken")
    check("★白名單:append pitfall_when 可用(非 rc2)★", ra.returncode == 0, ra.stdout + ra.stderr)
    rs1 = run(v, "set", node, "pitfall_ask", "並發 refresh:single-flight?token 輪換?")
    rs2 = run(v, "set", node, "pitfall_source", "https://owasp.org/x")
    check("★白名單:set pitfall_ask/source 可用★",
          rs1.returncode == 0 and rs2.returncode == 0, rs1.stdout + rs2.stderr)
    check("known-pitfall 節點 lint 過(含 aliases)", run(v, "lint", "known-pitfall-rt").returncode == 0, "")
    # ② 正向命中:含 refresh token 的 spec,--repo str(v)(vault 本身當 root)
    md = v / "MOC" / "feat.md"  # 放 vault 內任一位置
    md.write_text("# s\n## 目標\n前端 refreshToken 靜默續期。\n## 實務隱患\n待答。\n", encoding="utf-8")
    r = run(v, "pitfalls", str(md), "--repo", str(v))
    check("★known-pitfall 命中:pitfall_ask 攤出★", "single-flight" in r.stdout, r.stdout[:600])
    check("known-pitfall 命中:來源 URL 印出", "owasp.org" in r.stdout, r.stdout[:600])
    # ③ 無 pitfall_ask 的事故節點不誤觸
    (v / "Issues").mkdir(exist_ok=True)
    (v / "Issues" / "incid.md").write_text(
        "---\ntype: issue\nstatus: open\ncreated: 2026-08-09\nupdated: 2026-08-09\n"
        "aliases: []\npitfall_when:\n  - \"content:refreshToken\"\n"
        "tags:\n  - type/issue\nsummary: |-\n  KEY:x\n---\n# incid\n", encoding="utf-8")
    r = run(v, "pitfalls", str(md), "--repo", str(v))
    check("★無 pitfall_ask 的事故節點不誤觸(不進 known-pitfall)★",
          r.stdout.count("incid") == 0, r.stdout[:600])
    # ④ 無 vault 降級:對純 .git repo(無 vault)跑 → 不炸、無 known-pitfall
    import tempfile as _tf
    nov = Path(_tf.mkdtemp(prefix="gctl-novault-"))
    (nov / ".git").mkdir()
    md2 = nov / "s.md"
    md2.write_text("# s\n## 目標\nrefreshToken 續期。\n## 實務隱患\n待答。\n", encoding="utf-8")
    r = run(nov, "pitfalls", str(md2), "--repo", str(nov))
    check("★無 vault 降級:不炸 rc0 且無 known-pitfall 段★",
          r.returncode == 0 and "single-flight" not in r.stdout, f"rc={r.returncode}\n{r.stdout[:300]}")
    # ⑤ --check rc 語意不變(known-pitfall 命中不改 rc)
    rc = run(v, "pitfalls", str(md), "--repo", str(v), "--check")
    check("--check rc 不變(known-pitfall advisory-only)", rc.returncode == 0, f"rc={rc.returncode}")


def t_pitfalls_lint_integration():
    """Task 4: _pitfall_diff_mode 尾段整合——lint claims 合併/過濾/tier/fallback。"""
    import json as _json
    import subprocess as sp
    import sys as _sys

    # ── 共用 git fixture 建立 helper ──────────────────────────────────────
    def make_repo():
        root = Path(tempfile.mkdtemp(prefix="gctl-pli-"))
        def git(*a):
            sp.run(["git", *a], cwd=root, capture_output=True)
        git("init")
        git("config", "user.email", "t@t")
        git("config", "user.name", "t")
        return root, git

    def commit_file(root, git, name, content):
        (root / name).write_text(content, encoding="utf-8")
        git("add", "-A")
        git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", f"add {name}")

    # 寫假 linter 腳本到臨時目錄,避免 shell 引號問題
    helper_dir = Path(tempfile.mkdtemp(prefix="gctl-pli-helper-"))

    def make_linter(name, sarif_dict):
        """生成 fake linter 腳本:把 sarif 寫到 argv[1]"""
        sarif_json = _json.dumps(sarif_dict)
        script_path = helper_dir / name
        script_path.write_text(
            "import sys, json\n"
            f"data = {repr(sarif_json)}\n"
            "open(sys.argv[1], 'w').write(data)\n",
            encoding="utf-8",
        )
        return f"{_sys.executable} {script_path} {{LINT_SARIF_OUT}}"

    # SARIF 含兩個 finding: line 2 (在 diff-added) + line 99 (不在 diff-added)
    sarif_multi_dict = {
        "runs": [{
            "tool": {"driver": {"name": "FakeLint"}},
            "originalUriBaseIds": {},
            "results": [
                {
                    "ruleId": "FAKE001",
                    "message": {"text": "fake warning line 2"},
                    "locations": [{"physicalLocation": {
                        "artifactLocation": {"uri": "base.kt"},
                        "region": {"startLine": 2},
                    }}]
                },
                {
                    "ruleId": "FAKE002",
                    "message": {"text": "fake warning line 99"},
                    "locations": [{"physicalLocation": {
                        "artifactLocation": {"uri": "base.kt"},
                        "region": {"startLine": 99},
                    }}]
                },
            ]
        }]
    }
    fake_cmd = make_linter("fakelint_multi.py", sarif_multi_dict)

    # ── Case 1+2: config 存在, aligned diff ──────────────────────────────
    # base.kt: 第 1 行舊, 第 2 行新增(含 requests.get(→regex 命中), 第 3 行新增
    # diff HEAD~1..HEAD 新增行 = {2, 3}
    # .lumos/lint.json 在 init commit 提交,保持 dirty tree 清空 → aligned=True
    root, git = make_repo()
    (root / ".lumos").mkdir()
    (root / ".lumos" / "lint.json").write_text(_json.dumps({"kt": [fake_cmd]}), encoding="utf-8")
    commit_file(root, git, "base.kt", "// base\n")  # 含 .lumos 一起提交
    (root / "base.kt").write_text(
        "// base\n"
        "    val r = requests.get('http://x')\n"
        "    val x = 1\n",
        encoding="utf-8",
    )
    git("add", "-A")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "add kt code")

    r = run(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root), "--json")
    check("pitfalls-lint: rc 0", r.returncode == 0, f"rc={r.returncode}\n{r.stderr}")
    data = _json.loads(next(ln for ln in r.stdout.splitlines() if ln.strip().startswith("{")))

    sources = [c.get("source", "") for c in data["claims"]]
    # Case 1: 兩種 source 都在
    check("pitfalls-lint: lint source 出現(lint:FakeLint)",
          any("lint:FakeLint" in s for s in sources), str(data))
    check("pitfalls-lint: regex source 出現(pitfalls-builtin)",
          any(s == "pitfalls-builtin" for s in sources), str(data))

    # Case 2: aligned → line 2 保留, line 99 過濾掉
    lint_lines = [c["line"] for c in data["claims"] if "lint:" in c.get("source", "")]
    check("pitfalls-lint: aligned 過濾 line 2 保留", 2 in lint_lines, f"lint_lines={lint_lines}")
    check("pitfalls-lint: aligned 過濾 line 99 剔除", 99 not in lint_lines, f"lint_lines={lint_lines}")

    # lint_ran 有記錄 cmd
    check("pitfalls-lint: lint_ran 非空", bool(data.get("lint_ran")), str(data))
    # tier high(有 claims)
    check("pitfalls-lint: tier high", data["tier"] == "high", str(data))

    # ── Case 3: dirty tree (unaligned) → 全收 + filtered:false ──────────
    root3, git3 = make_repo()
    commit_file(root3, git3, "base.kt", "// base\n")
    (root3 / "base.kt").write_text(
        "// base\n"
        "    val r = requests.get('http://x')\n",
        encoding="utf-8",
    )
    git3("add", "-A")
    git3("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "add kt")

    # 製造 dirty tree: 新增未 commit 的改動 → _lint_aligned 回 False
    (root3 / "dirty_untracked.kt").write_text("// dirty\n", encoding="utf-8")

    sarif_line99_dict = {
        "runs": [{
            "tool": {"driver": {"name": "FakeLint"}},
            "originalUriBaseIds": {},
            "results": [{
                "ruleId": "FAKE001",
                "message": {"text": "fake warning line 99"},
                "locations": [{"physicalLocation": {
                    "artifactLocation": {"uri": "base.kt"},
                    "region": {"startLine": 99},
                }}]
            }]
        }]
    }
    fake_dirty_cmd = make_linter("fakelint_dirty.py", sarif_line99_dict)
    (root3 / ".lumos").mkdir()
    (root3 / ".lumos" / "lint.json").write_text(
        _json.dumps({"kt": [fake_dirty_cmd]}), encoding="utf-8"
    )

    r3 = run(root3, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root3), "--json")
    data3 = _json.loads([l for l in r3.stdout.splitlines() if l.strip().startswith("{")][0])
    lint_lines3 = [c["line"] for c in data3["claims"] if "lint:" in c.get("source", "")]
    check("pitfalls-lint: unaligned line 99 保留(全收)",
          99 in lint_lines3, f"lint_lines3={lint_lines3} data3={data3}")
    check("pitfalls-lint: unaligned filtered:false 標記",
          data3.get("filtered") is False, str(data3))

    # ── Case 4: 無 .lumos/lint.json → regex-only, 無 lint_ran ───────────
    root4, git4 = make_repo()
    commit_file(root4, git4, "app.py", "x = 1\n")
    (root4 / "app.py").write_text(
        "import requests\n"
        "requests.post('http://x')\n",
        encoding="utf-8",
    )
    git4("add", "-A")
    git4("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "c2")

    r4 = run(root4, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root4), "--json")
    data4 = _json.loads([l for l in r4.stdout.splitlines() if l.strip().startswith("{")][0])
    check("pitfalls-lint: 無 config → 無 lint_ran key", "lint_ran" not in data4, str(data4))
    check("pitfalls-lint: 無 config → regex claims 存在", len(data4.get("claims", [])) > 0, str(data4))

    # ── Case 5: lint cmd 失敗 → lint_skipped 記錄, rc 0, regex claims 在 ─
    root5, git5 = make_repo()
    commit_file(root5, git5, "base.kt", "// base\n")
    (root5 / "base.kt").write_text(
        "// base\n"
        "    val r = requests.get('http://x')\n",
        encoding="utf-8",
    )
    git5("add", "-A")
    git5("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "add kt")

    fail_script = helper_dir / "fakelint_fail.py"
    fail_script.write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
    fail_cmd = f"{_sys.executable} {fail_script} {{LINT_SARIF_OUT}}"
    (root5 / ".lumos").mkdir()
    (root5 / ".lumos" / "lint.json").write_text(
        _json.dumps({"kt": [fail_cmd]}), encoding="utf-8"
    )

    r5 = run(root5, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root5), "--json")
    check("pitfalls-lint: cmd 失敗 rc 0", r5.returncode == 0, f"rc={r5.returncode}\n{r5.stderr}")
    data5 = _json.loads([l for l in r5.stdout.splitlines() if l.strip().startswith("{")][0])
    check("pitfalls-lint: cmd 失敗 → lint_skipped 有記錄", bool(data5.get("lint_skipped")), str(data5))
    check("pitfalls-lint: cmd 失敗 → regex claims 仍在", len(data5.get("claims", [])) > 0, str(data5))

    # ── Case 6: diff 未碰宣告棧 → lint_ran 空 ────────────────────────────
    root6, git6 = make_repo()
    commit_file(root6, git6, "readme.txt", "hello\n")
    (root6 / "readme.txt").write_text("hello world\n", encoding="utf-8")
    git6("add", "-A")
    git6("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "update txt")

    # config 只宣告 kt,但 diff 是 txt
    (root6 / ".lumos").mkdir()
    (root6 / ".lumos" / "lint.json").write_text(_json.dumps({"kt": [fake_cmd]}), encoding="utf-8")

    r6 = run(root6, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root6), "--json")
    data6 = _json.loads(next(ln for ln in r6.stdout.splitlines() if ln.strip().startswith("{")))
    check("pitfalls-lint: 未碰宣告棧 → lint_ran 空", data6.get("lint_ran") == [], str(data6))


def t_pitfalls_lint_gets_the_changed_files():
    """★算風險時,宣告的 linter 指令要真的收到「這次改了哪些檔」★
    (Issues/風險掃描的linter那隻手沒送檔進去,2026-09-16)。

    出身:宣告檔裡的指令寫著兩個佔位符,一個是「結果寫到哪」、一個是「要檢查哪些檔」。
    ★只有前者被換掉★,後者原樣送給工具,工具當場回報「找不到這個檔」。兩個方向都傷到:
    ①真問題完全看不到(工具根本沒讀到任何一支檔)②那句「找不到檔」自己被當成一條發現、
    把風險分級撐成最高級,等於為了一個工具 bug 白跑一整輪多席審查。

    ★這個洞躲過既有測試的原因★:既有 fixture 的假 linter 不使用那個佔位符,
    所以它收到什麼檔都無所謂。這支測試的假 linter ★會把自己實際收到的參數寫出來★。

    四個呼叫端裡只有算風險這一條漏換;冒煙、規則索引、新增告警閘三條都有換。

    翻紅釘:把換佔位符那一步拿掉 → 第 2、3、4 條翻紅。"""
    import json as _json
    import subprocess as sp
    import sys as _sys

    root = Path(tempfile.mkdtemp(prefix="gctl-lintfiles-"))

    def git(*a):
        sp.run(["git", *a], cwd=root, capture_output=True)
    git("init")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")

    helper = Path(tempfile.mkdtemp(prefix="gctl-lintfiles-h-")) / "recorder.py"
    got = root / "收到的參數.txt"
    # 假 linter:argv[1]=SARIF 輸出路徑,argv[2:]=它實際收到的檔清單。
    # 把收到的檔原樣記下來,並且★針對真的收到的那支檔★報一條 finding(行號 2 = 這次新增的行)。
    helper.write_text(
        "import sys, json\n"
        "out, files = sys.argv[1], sys.argv[2:]\n"
        f"open({str(got)!r}, 'w').write(repr(files))\n"
        "res = [{'ruleId': 'REAL001', 'message': {'text': '真的讀到檔了'},\n"
        "        'locations': [{'physicalLocation': {\n"
        "            'artifactLocation': {'uri': f}, 'region': {'startLine': 2}}}]}\n"
        "       for f in files]\n"
        "json.dump({'runs': [{'tool': {'driver': {'name': 'RecLint'}},\n"
        "                     'originalUriBaseIds': {}, 'results': res}]}, open(out, 'w'))\n",
        encoding="utf-8")
    cmd = f"{_sys.executable} {helper} {{LINT_SARIF_OUT}} {{LINT_FILES}}"

    (root / ".lumos").mkdir()
    (root / ".lumos" / "lint.json").write_text(_json.dumps({"kt": [cmd]}), encoding="utf-8")
    (root / "base.kt").write_text("// base\n", encoding="utf-8")
    git("add", "-A")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "init")
    (root / "base.kt").write_text("// base\n    val x = 1\n", encoding="utf-8")
    git("add", "-A")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "change kt")

    r = run(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root), "--json")
    data = _json.loads(next(ln for ln in r.stdout.splitlines() if ln.strip().startswith("{")))

    check("★前置★ 現場成立:這條宣告的指令真的跑了",
          bool(data.get("lint_ran")), str(data)[:300])
    received = got.read_text(encoding="utf-8") if got.exists() else "(檔沒被寫出來=linter 沒跑)"
    check("★linter 要收到這次真的改到的那支檔★",
          "base.kt" in received, f"它實際收到的是:{received}")
    check("★不准把佔位符原樣送出去★(送出去等於一支檔都沒檢查)",
          "LINT_FILES" not in received, f"它實際收到的是:{received}")

    claims = data.get("claims", [])
    files = [c.get("file", "") for c in claims]
    check("★工具報的問題要進得來★(收得到檔才報得出真問題)",
          any(f.endswith("base.kt") for f in files), str(claims)[:400])
    check("★不准出現檔名是佔位符字串的假發現★(那是工具在喊找不到檔,不是真問題)",
          not any("LINT_FILES" in f for f in files), str(claims)[:400])

    # ── 對不齊座標時,linter 的發現不准自己把分級撐高 ──────────────────
    # ★量出來的事實★(2026-09-16):佔位符修好、linter 真的開始讀檔之後,對不齊那條路
    # (工作目錄不乾淨、或審的是比 HEAD 舊的範圍)會把★改到的檔裡所有舊有問題★全收進來——
    # 這個 repo 實測是 1446 條,分級必定最高級。對齊時只有 3 條,而且都落在新增的行上。
    # 這條路以前無害只是因為 linter 根本沒讀到檔,現在它會讓分級永遠喊最高級。
    # ★處置★:對不齊時 linter 的發現照樣列出來(資訊不丟),但不參與分級——
    # 分級的意思是「這次改動有多risky」,而對不齊時根本分不出哪條是這次帶進來的。
    # 真正擋「新帶進來的告警」的是推送前那道閘(它比對兩份快照,跟對齊無關),不是這裡。
    (root / "dirty.txt").write_text("讓工作目錄變髒\n", encoding="utf-8")
    r2 = run(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root), "--json")
    d2 = _json.loads(next(ln for ln in r2.stdout.splitlines() if ln.strip().startswith("{")))
    check("★前置★ 現場成立:這次真的是對不齊的那條路",
          d2.get("filtered") is False, str(d2)[:300])
    check("對不齊時 linter 的發現照樣列出來(資訊不丟)",
          any("lint:" in c.get("source", "") for c in d2.get("claims", [])), str(d2)[:400])
    check("★對不齊時 linter 的發現不准自己把分級撐高★(分不出是不是這次帶進來的)",
          d2["tier"] == "standard", f"tier={d2['tier']} claims={len(d2.get('claims', []))}")

    # ── 沒有副檔名的程式檔也要被認出來 ────────────────────────────────
    # ★這個 repo 最重要的那支檔就是這種★:主程式 scripts/lumos 是 python3 但沒有 .py。
    # 專案裡早就有一支「沒有副檔名就看第一行 shebang」的函式(2026-09-13 為了這件事寫的),
    # 但算風險這條路沒用它、自己用副檔名 → 主程式對整道 linter 檢查是隱形的。
    root7 = Path(tempfile.mkdtemp(prefix="gctl-lintfiles-noext-"))

    def git7(*a):
        sp.run(["git", *a], cwd=root7, capture_output=True)
    git7("init")
    git7("config", "user.email", "t@t")
    git7("config", "user.name", "t")
    got7 = root7 / "收到的參數.txt"
    helper7 = Path(tempfile.mkdtemp(prefix="gctl-lintfiles-h7-")) / "recorder.py"
    helper7.write_text(
        "import sys, json\n"
        "out, files = sys.argv[1], sys.argv[2:]\n"
        f"open({str(got7)!r}, 'w').write(repr(files))\n"
        "json.dump({'runs': [{'tool': {'driver': {'name': 'RecLint'}},\n"
        "                     'originalUriBaseIds': {}, 'results': []}]}, open(out, 'w'))\n",
        encoding="utf-8")
    cmd7 = f"{_sys.executable} {helper7} {{LINT_SARIF_OUT}} {{LINT_FILES}}"
    (root7 / ".lumos").mkdir()
    (root7 / ".lumos" / "lint.json").write_text(_json.dumps({"py": [cmd7]}), encoding="utf-8")
    (root7 / "主程式").write_text("#!/usr/bin/env python3\nx = 1\n", encoding="utf-8")
    git7("add", "-A")
    git7("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "init")
    (root7 / "主程式").write_text("#!/usr/bin/env python3\nx = 1\ny = 2\n", encoding="utf-8")
    git7("add", "-A")
    git7("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "change")

    r7 = run(root7, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root7), "--json")
    d7 = _json.loads(next(ln for ln in r7.stdout.splitlines() if ln.strip().startswith("{")))
    check("★沒有副檔名但第一行寫了語言的程式檔,也要跑它那個棧的檢查★",
          bool(d7.get("lint_ran")), str(d7)[:300])
    got7_txt = got7.read_text(encoding="utf-8") if got7.exists() else "(linter 根本沒跑)"
    check("★而且要真的把那支檔送進去★",
          "主程式" in got7_txt, f"它實際收到的是:{got7_txt}")

    # ── 對不齊的降級只准套用在「推送閘接得住」的那種宣告 ──────────────
    # ★r1 外家席打臉★:編排者原本的理由是「真正擋新帶進來的告警的是推送前那道閘」,
    # 但★那道閘對沒有帶檔清單佔位符的宣告根本不跑★(把它降級成只報不擋)。所以那種宣告
    # 會同時失去兩邊:分級不升、推送閘也不擋。降級只能套在推送閘真的涵蓋得到的那種。
    root8 = Path(tempfile.mkdtemp(prefix="gctl-lintfiles-noplace-"))

    def git8(*a):
        sp.run(["git", *a], cwd=root8, capture_output=True)
    git8("init")
    git8("config", "user.email", "t@t")
    git8("config", "user.name", "t")
    helper8 = Path(tempfile.mkdtemp(prefix="gctl-lintfiles-h8-")) / "always.py"
    helper8.write_text(
        "import sys, json\n"
        "json.dump({'runs': [{'tool': {'driver': {'name': 'NoPlaceLint'}},\n"
        "  'originalUriBaseIds': {}, 'results': [{'ruleId': 'NP001',\n"
        "    'message': {'text': '這條宣告沒有檔清單佔位,推送閘接不住'},\n"
        "    'locations': [{'physicalLocation': {\n"
        "      'artifactLocation': {'uri': 'a.kt'}, 'region': {'startLine': 2}}}]}]}]},\n"
        "  open(sys.argv[1], 'w'))\n",
        encoding="utf-8")
    # ★刻意不帶 {LINT_FILES}★:這是合法宣告(例如直接掃整個資料夾),但推送閘不跑它
    cmd8 = f"{_sys.executable} {helper8} {{LINT_SARIF_OUT}}"
    (root8 / ".lumos").mkdir()
    (root8 / ".lumos" / "lint.json").write_text(_json.dumps({"kt": [cmd8]}), encoding="utf-8")
    (root8 / "a.kt").write_text("// base\n", encoding="utf-8")
    git8("add", "-A")
    git8("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "init")
    (root8 / "a.kt").write_text("// base\n// 第二行\n", encoding="utf-8")
    git8("add", "-A")
    git8("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "change")
    (root8 / "dirty.txt").write_text("讓工作目錄變髒\n", encoding="utf-8")

    r8 = run(root8, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root8), "--json")
    d8 = _json.loads(next(ln for ln in r8.stdout.splitlines() if ln.strip().startswith("{")))
    check("★前置★ 現場成立:這次是對不齊的那條路,而且 linter 真的報了東西",
          d8.get("filtered") is False
          and any("lint:" in c.get("source", "") for c in d8.get("claims", [])), str(d8)[:400])
    check("★沒有檔清單佔位的宣告,對不齊時仍要把分級撐高★"
          "(推送閘不跑它,這裡再放掉就兩邊都漏)",
          d8["tier"] == "high", f"tier={d8['tier']}")

    print("  ✓ t_pitfalls_lint_gets_the_changed_files")


def t_tier_lint_only_matches_codeloop_check():
    """同一段改動,手跑 pitfalls --diff 與推送前的 code-loop check 要算出同一個分級
    (Issues/pitfalls與code-loop-check分級不一致,2026-12-06)。

    出身:改動只有一行註解帶了檢查工具會報的字元(推送閘接得住的宣告,也就是帶檔清單佔位的命令),
    手跑 pitfalls 判 high、check 判 standard。check 算分級時刻意不跑檢查工具(d7:分級照舊快算,
    新帶進的告警由新增告警閘另外擋),手跑卻把那條命中算進分級。
    三種形狀都要一致:①改產品碼、空白相接佔位 {LINT_FILES}(新增告警閘會擋)②只改測試檔(新增告警閘預設不看測試路徑)
    ③改產品碼、逗號佔位 {LINT_FILES_CSV}(兩種佔位各自一案,只認其中一種的改壞會紅;代碼審 r1 正確性席 F2)。
    人讀提示不替新增告警閘講它判不判(閘的模式與掃描範圍連兩輪各漏一種,代碼審 r1、r2),只指向 lumos lint-new;
    對不齊時講明數字含原有告警(r1 F3)。
    沒帶檔清單佔位的宣告(④)推送閘不跑它,仍升分級。
    翻紅釘:把分級改回連推送閘接得住的命中也算 → ①②③ 的「跟 check 一樣」翻紅;只認 {LINT_FILES} → ③ 翻紅。"""
    import json as _json
    import shutil as _sh
    import sys as _sys

    roots = []
    try:
        helper_dir = Path(tempfile.mkdtemp(prefix="gctl-tierlint-h-"))
        roots.append(helper_dir)
        helper = helper_dir / "every_line2.py"
        # 假檢查工具:對收到的每支檔第 1、2 行各報一條(第 2 行是這次新增的,第 1 行是原有的);逗號佔位換進來的是一個逗號串
        helper.write_text(
            "import sys, json\n"
            "out = sys.argv[1]\n"
            "files = [x for a in sys.argv[2:] for x in a.split(',') if x]\n"
            "res = [{'ruleId': 'TL001', 'message': {'text': 'line'},\n"
            "        'locations': [{'physicalLocation': {\n"
            "            'artifactLocation': {'uri': f}, 'region': {'startLine': ln}}}]}\n"
            "       for f in files for ln in (1, 2)]\n"
            "json.dump({'runs': [{'tool': {'driver': {'name': 'TierLint'}},\n"
            "                     'originalUriBaseIds': {}, 'results': res}]}, open(out, 'w'))\n",
            encoding="utf-8")

        def mkrepo(rel, cmd, prefix="gctl-tierlint-"):
            root = Path(tempfile.mkdtemp(prefix=prefix))
            roots.append(root)

            def git(*a):
                subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=root, capture_output=True, check=False)
            git("init", "-q")
            (root / ".lumos").mkdir()
            (root / ".lumos" / "lint.json").write_text(_json.dumps({"py": [cmd]}), encoding="utf-8")
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("def f(x):\n    return x\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "init")
            p.write_text("def f(x):\n    # note\n    return x\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "change")
            return root

        def js(root, *args):
            r = run(root, *args, "--repo", str(root), "--json")
            return next((_json.loads(x) for x in reversed(r.stdout.splitlines()) if x.strip().startswith("{")),
                        {"_raw": r.stdout[-300:] + r.stderr[-300:]})

        def human(root):
            return run(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--repo", str(root)).stdout

        def one(label, rel, token, with_fast=False, chk_tier=None):
            # chk_tier:同一段改動在別的宣告形狀下 check 算出的分級(check 帶 --no-lint、看不到宣告,佔位形狀不影響它),
            # 給了就不再為這個形狀開一次 check 子程序(r2 F4:這支測試子程序太多)
            root = mkrepo(rel, f"{_sys.executable} {helper} {{LINT_SARIF_OUT}} {token}")
            full = js(root, "pitfalls", "--diff", "HEAD~1..HEAD")
            chk = {"tier": chk_tier} if chk_tier else js(root, "code-loop", "check", "--diff", "HEAD~1..HEAD")
            check(f"{label} ★前置★ 檢查工具真的跑了、命中落在新增行、沒有內建型樣命中",
                  bool(full.get("lint_ran")) and "filtered" not in full
                  and [c.get("line") for c in full.get("claims", []) if c.get("source") == "lint:TierLint"] == [2]
                  and not any(c.get("source") == "pitfalls-builtin" for c in full.get("claims", [])), str(full)[:400])
            check(f"{label} 手跑 pitfalls 的分級跟 code-loop check 一樣",
                  full.get("tier") is not None and full.get("tier") == chk.get("tier"),
                  f"pitfalls={full.get('tier')} check={chk.get('tier')}")
            if with_fast:     # 帶 --no-lint 就是 check 算分級的那條路,一種形狀驗一次就夠(省子程序,r2 F4)
                fast = js(root, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint")
                check(f"{label} 帶不帶 --no-lint 分級一樣", full.get("tier") == fast.get("tier"),
                      f"帶={fast.get('tier')} 不帶={full.get('tier')}")
            check(f"{label} 檢查工具的命中照樣列出來,並標明幾條沒算進分級",
                  full.get("lint_not_in_tier") == 1, str(full.get("lint_not_in_tier")))
            out = human(root)
            # 提示指向 lint-new(照抄得能跑的完整指令,r2 F3),不替閘講判不判:②的測試檔閘根本不掃(r2 F1)
            check(f"{label} 人讀輸出講明命中不算進分級、指向 lumos lint-new,不替閘講判不判",
                  "1 條不算進分級" in out and "lumos lint-new --diff HEAD~1..HEAD" in out
                  and not any(w in out for w in ("另外判", "只提醒", "沒有人判", "原有的告警")), out[-400:])
            return root, chk.get("tier")

        r1, tier1 = one("①產品碼", "app.py", "{LINT_FILES}", with_fast=True)
        one("②測試檔", "tests/test_a.py", "{LINT_FILES}")
        one("③逗號佔位", "app.py", "{LINT_FILES_CSV}", chk_tier=tier1)   # 跟①同一段改動,只換佔位形狀

        # ①續:對不齊(工作目錄有未提交的檔)時全收,數字含原有告警(假工具也報了原有的第 1 行),提示照實講(r1 F3)
        (r1 / "junk.txt").write_text("x\n", encoding="utf-8")
        out = human(r1)
        check("①對不齊:數字含原有告警,提示講明", "2 條不算進分級" in out and "原有的告警" in out, out[-300:])

        # ④ 對照組:沒帶檔清單佔位的宣告(推送閘不跑它),座標對齊時命中照舊算進分級
        np_helper = helper_dir / "fixed_app.py"
        np_helper.write_text(
            "import sys, json\n"
            "json.dump({'runs': [{'tool': {'driver': {'name': 'NoPlace'}}, 'originalUriBaseIds': {},\n"
            "  'results': [{'ruleId': 'NP1', 'message': {'text': 'x'}, 'locations': [{'physicalLocation': {\n"
            "    'artifactLocation': {'uri': 'app.py'}, 'region': {'startLine': 2}}}]}]}]}, open(sys.argv[1], 'w'))\n",
            encoding="utf-8")
        root4 = mkrepo("app.py", f"{_sys.executable} {np_helper} {{LINT_SARIF_OUT}}", prefix="gctl-tierlint-noplace-")
        d4 = js(root4, "pitfalls", "--diff", "HEAD~1..HEAD")
        check("④ ★前置★ 座標對齊、命中來自沒帶佔位的宣告",
              "filtered" not in d4 and any(c.get("source") == "lint:NoPlace" for c in d4.get("claims", [])), str(d4)[:400])
        check("④ 沒帶佔位的宣告:對齊時命中照舊把分級撐高、不算進沒計的條數",
              d4.get("tier") == "high" and d4.get("lint_not_in_tier") == 0, f"tier={d4.get('tier')} n={d4.get('lint_not_in_tier')}")
        out4 = human(root4)
        check("④ 沒有沒算進去的命中:人讀輸出不印那行", "tier: high" in out4 and "不算進分級" not in out4, out4[-300:])
    finally:
        for r_ in roots:
            _sh.rmtree(r_, ignore_errors=True)


def t_never_create_dirs_under_an_untrusted_path():
    """★不可信的路徑上連一個空資料夾都不准建★(2026-09-16 收尾)。

    出身:家目錄底下那幾個寫入點(派工鏡頭快取、武裝目錄、綁定測試快取、筆記庫寫入鎖)
    都是「先 mkdir 出整條路徑,再檢查這條路徑可不可信」。★順序反了★:檢查不過的時候,
    連結指到的地方(可能是別人的目錄)已經被建出一層空資料夾了。真正危險的動作
    (寫檔、改權限、刪目錄)確實都在檢查之後,所以以前只當成殘留記在註解裡——
    但「在別人的目錄裡留東西」本來就不該做,而且這是這幾處★共用的★缺口。

    正解是從家目錄往下逐層建、逐層檢查:每建一層就確認它是真目錄、是自己的、
    別人不可寫;任何一層不過就停手,已經建的不回頭刪(那反而是在動別人的東西)。

    翻紅釘:把逐層檢查改回一次 mkdir 整條路徑 → 第 2 條翻紅。"""
    import os as _os
    m = _lm()
    home = Path(tempfile.mkdtemp(prefix="gctl-mkdir-home-"))
    victim = Path(tempfile.mkdtemp(prefix="gctl-mkdir-victim-"))
    (home / ".cache").mkdir()
    (home / ".cache" / "lumos").symlink_to(victim)     # 中間一層換成指向別人的連結

    old_home = _os.environ.get("HOME")
    _os.environ["HOME"] = str(home)
    try:
        before = sorted(q.name for q in victim.iterdir())
        check("★前置★ 現場成立:受害者的目錄本來是空的", before == [], str(before))
        ok = m._mkdir_trusted_under_home(".cache", "lumos", "dispatch-lens")
        check("★不可信就回報失敗★", not ok, "它說可以建")
        after = sorted(q.name for q in victim.iterdir())
        check("★而且不准在連結指到的地方留下任何東西(連空資料夾都不行)★",
              after == [], f"受害者目錄多了:{after}")

        # 對照:路徑正常時照樣建得起來、而且回報成功
        (home / ".cache" / "lumos").unlink()
        ok2 = m._mkdir_trusted_under_home(".cache", "lumos", "dispatch-lens")
        made = home / ".cache" / "lumos" / "dispatch-lens"
        check("路徑正常時照樣建得起來(別把功能一起關掉)",
              ok2 and made.is_dir(), f"ok={ok2} exists={made.exists()}")
    finally:
        if old_home is not None:
            _os.environ["HOME"] = old_home

    # ── 路徑段不准帶人跳出家目錄 ──────────────────────────────────────
    # ★外家備援席(gemini)抓到★:這支函式的名字就叫「留在家目錄底下」,但 Python 的路徑
    # 接合遇到絕對路徑會★整個重置★,`..` 也照走——實測絕對路徑段直接在別的地方建出資料夾,
    # 而且回報成功。目前所有呼叫端都是寫死的字面段、利用不到,但守衛沒做到它名字說的事。
    escape = Path(tempfile.mkdtemp(prefix="gctl-mkdir-escape-"))
    _os.environ["HOME"] = str(home)
    try:
        for name, segs in (("絕對路徑段", (str(escape / "壞"),)),
                           ("上層跳脫段", ("..", "壞")),
                           ("夾了路徑分隔符", ("a/b",)),
                           ("空字串段", ("", "壞")),
                           ("單點", (".", "壞"))):
            ok = m._mkdir_trusted_under_home(*segs)
            check(f"★{name}不准放行★(這支的職責就是留在家目錄底下)", not ok, f"它說可以建")
        left = sorted(q.name for q in escape.iterdir())
        check("★而且不准在家目錄外面留下任何東西★", left == [], f"外面多了:{left}")
    finally:
        if old_home is not None:
            _os.environ["HOME"] = old_home

    print("  ✓ t_never_create_dirs_under_an_untrusted_path")


def t_stop_block_dir_does_not_touch_someone_elses_dir():
    """★收工擋停的標記目錄也不准在別人的地方留東西★(2026-09-16 補審 delta 那一輪)。

    出身:那支 hook 的註解寫著「不在別人的目錄上寫標記」,實際卻是
    ★先一次 mkdir 出整條路徑、再檢查可不可信★——上層被換成指向別處的連結時,
    別人的目錄裡已經多出一個 stop-block 資料夾了,檢查才說「不碰它」。
    跟註解自己的承諾矛盾。

    ★同一個形狀今天第五次★:主程式那邊當天剛改成逐層建逐層檢查,這支 hook 沒跟上,
    兩份判準就此不一致——而這支 hook 的說明還寫著「跟主程式同一套威脅模型」。

    翻紅釘:把逐層那道拿掉、改回一次 mkdir 整條路徑 → 第 2 條翻紅。"""
    import os as _os
    import subprocess as _sp
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"
    if not hook.is_file():
        raise _SrcOnly("找不到收工檢查那支 hook(非來源 repo),這段沒驗到")
    home = Path(tempfile.mkdtemp(prefix="gctl-stopdir-home-"))
    victim = Path(tempfile.mkdtemp(prefix="gctl-stopdir-victim-"))
    (home / ".cache").mkdir()
    (home / ".cache" / "lumos").symlink_to(victim)      # 上層換成指向別人目錄的連結

    code = ("import importlib.util as U;"
            f"spec=U.spec_from_file_location('cgs', {str(hook)!r});"
            "m=U.module_from_spec(spec);\n"
            "try: spec.loader.exec_module(m)\n"
            "except SystemExit: pass\n"
            "m._stop_block_dir()\n")
    r = _sp.run([sys.executable, "-c", code],
                env={**_os.environ, "HOME": str(home)}, capture_output=True, text=True)
    check("★前置★ 現場成立:那支 hook 真的跑得起來(不然這條等於沒在驗)",
          "Traceback" not in r.stderr or "SystemExit" in r.stderr, r.stderr[-300:])
    left = sorted(q.name for q in victim.rglob("*"))
    check("★不准在連結指到的地方留下任何東西★(那支 hook 的註解自己承諾過不碰別人的目錄)",
          left == [], f"別人的目錄裡多了:{left}")

    print("  ✓ t_stop_block_dir_does_not_touch_someone_elses_dir")


def t_arm_dir_chmod_must_not_follow_a_symlink():
    """★改權限不准跟著連結走★(2026-09-16 代碼審 資安席)。

    出身:武裝目錄那處,父層改成逐層建逐層檢查了,★但葉節點那一層還是舊寫法★——
    先 mkdir、先改權限、才驗。葉節點如果在檢查之後被換成指向別人目錄的連結,
    `os.chmod` 會跟著連結把★別人目錄的權限★改掉;最後那道驗證雖然會擋下寫入,
    但權限已經動過、回不去了。

    ★誠實前提★:要同一個 OS 帳號、而且要贏一個很窄的競速窗口;同帳號本來就能直接改
    自己任何目錄的權限,所以實際多拿到的東西趨近於零。這條的價值是★完整性★——
    新函式宣稱覆蓋四個寫入點的每一層,實際漏了這一層。

    翻紅釘:把 O_NOFOLLOW 那道拿掉、改回直接 os.chmod → 第 2 條翻紅。"""
    import os as _os
    m = _lm()
    armed = Path(tempfile.mkdtemp(prefix="gctl-chmod-armed-"))
    other = Path(tempfile.mkdtemp(prefix="gctl-chmod-other-"))
    _os.chmod(other, 0o755)
    d = armed / "指紋"
    d.symlink_to(other)
    before = oct(other.stat().st_mode & 0o777)
    check("★前置★ 現場成立:別人的目錄現在是 0o755", before == "0o755", before)
    ok = m._chmod_no_follow(d, 0o700)
    after = oct(other.stat().st_mode & 0o777)
    check("★連結指到的目錄權限不准被改★", after == before, f"{before} → {after}")
    check("而且要回報失敗,不能默默當成功", not ok, "它說改成功了")

    # 對照:真的是自己的目錄時照樣改得動
    real = armed / "真目錄"
    real.mkdir(mode=0o755)
    ok2 = m._chmod_no_follow(real, 0o700)
    check("真目錄照樣改得動(別把功能一起關掉)",
          ok2 and oct(real.stat().st_mode & 0o777) == "0o700",
          f"ok={ok2} mode={oct(real.stat().st_mode & 0o777)}")

    print("  ✓ t_arm_dir_chmod_must_not_follow_a_symlink")


def t_vault_lock_message_says_the_real_reason():
    """★鎖的位置不對勁時,訊息要講對是哪一種不對勁★(2026-09-16 代碼審 資安席)。

    出身:改用逐層建之後,「決定鎖放哪」那支★已經不可能再回報「資料夾建不起來」★
    (逐層那支回的是 True/False,不再拋例外),但呼叫端還留著一整段在處理那個情況——死碼。
    而且兩種原因被混成同一句話,使用者會被叫去檢查一條其實沒有連結問題的路徑。

    行為上沒有變得比較不安全(兩種都退到同一條退路),壞的是★診斷不準★。"""
    m = _lm()
    import inspect as _i
    src = _i.getsource(m._vault_lock_where)
    check("★決定位置那支不再產出「建不起來」這種原因★(不然下面的斷言等於沒在驗)",
          "no-dir" not in src, src[-400:])
    src2 = _i.getsource(m._vault_write_lock) + _i.getsource(m._vault_lock_say)
    check("★呼叫端也不准留著處理那個情況的死碼★", "no-dir" not in src2, "還留著 no-dir 分支")

    print("  ✓ t_vault_lock_message_says_the_real_reason")


def t_vault_lock_falls_back_instead_of_giving_up():
    """★鎖的地方不可信時要換個地方鎖,不是乾脆不鎖★
    (2026-09-16 代碼審 r1 外家席)。

    出身:同一天補了「鎖檔的資料夾也要過信任檢查」,不過關就直接放行不上鎖。
    ★那是把一個安全問題換成一個正確性問題★:修之前鎖檔雖然建在不可信的地方,
    ★鎖本身仍然有效★;修之後不可信就完全沒有鎖,兩個程序可以同時做讀—改—寫,
    後寫的蓋掉先寫的。而且觸發條件不需要攻擊者——把快取目錄搬到別的磁碟這種
    正常設定就會踩到。

    正解是換一個一定屬於使用者自己的地方鎖:★筆記庫自己★。要寫的就是它,
    使用者一定擁有它,而且兩個程序算出來的路徑一樣,互斥照樣成立。

    翻紅釘:把退路拿掉、改回「不可信就直接 yield」→ 第 3、4 條翻紅。"""
    import os as _os
    m = _lm()
    v = mkvault()
    home = Path(tempfile.mkdtemp(prefix="gctl-lock-home-"))
    victim = Path(tempfile.mkdtemp(prefix="gctl-lock-victim-"))
    (home / ".cache").mkdir()
    (home / ".cache" / "lumos").symlink_to(victim)      # 中間一層換成指向別處的連結

    old_home = _os.environ.get("HOME")
    _os.environ["HOME"] = str(home)
    try:
        check("★前置★ 現場成立:那條路徑的信任檢查真的不過",
              not m._trusted_private_dir(Path.home() / ".cache" / "lumos" / "vault-lock",
                                         ".cache", "lumos", "vault-lock"), "")
        seen = []
        with m._vault_write_lock(v):
            # 鎖拿著的時候,找找看鎖檔到底落在哪
            seen = [str(q) for q in Path(v).rglob("*.lock")] + \
                   [str(q) for q in victim.rglob("*.lock")]
        check("★不可信時不准把鎖檔寫進連結指到的地方★",
              not any(str(victim) in s for s in seen), str(seen))
        check("★但還是要有鎖★(沒有鎖=兩個程序互相蓋掉修改,比原本更糟)",
              any(str(v) in s for s in seen), f"一個鎖檔都沒有:{seen}")
        # ★真的巢狀,不是前後兩個區塊★(r2 修正差異席):上一版寫成兩個不重疊的 with,
        # 根本沒測到巢狀——而退路分支剛好把可重入的鍵算錯,真巢狀會卡滿 60 秒才拋
        # 「別的程序在寫」這句假訊息。用短逾時代替 60 秒,卡住就當場失敗而不是讓整套測試停擺。
        # 借鬧鐘走 _guard_hang:用完還原原本的處理器與執行器剩下的逾時鬧鐘,卡住丟的不是 OSError(不會被受測碼的 except OSError 吞掉;代碼審 r4 F2)
        why = None
        with _guard_hang(8) as hung:
            try:
                with m._vault_write_lock(v):
                    with m._vault_write_lock(v):       # ← 外層還沒退出,內層再拿一次
                        pass
            except RuntimeError as e:
                why = f"拋了假訊息:{e}"
        if hung:
            why = "巢狀拿同一把鎖卡住了(可重入判斷沒認出是自己)"
        check("★同一個程序真巢狀拿同一把鎖不會卡死自己★(退路換了位置,可重入的鍵要跟著換)",
              why is None, why or "")
    finally:
        if old_home is not None:
            _os.environ["HOME"] = old_home

    print("  ✓ t_vault_lock_falls_back_instead_of_giving_up")


def t_smoke_says_no_files_instead_of_crying_broken():
    """★棧裡一支檔都沒有時,冒煙要說「沒檔可驗」,不准說「命令壞了」★
    (2026-09-16 代碼審 r1 單reviewer 席)。

    出身:同一天為了修「linter 從沒真的檢查過」,在執行入口加了一道 fail-closed
    ——命令裡還留著檔清單佔位符就不跑。對它要修的那條路(算風險)是對的,
    ★但冒煙驗收那條路原本就刻意設計成「這個棧一支檔都沒有時把命令原樣送出去,
    只驗命令本身跑不跑得動」★,於是變成保證失敗。

    ★而且假警報的內容還是錯的診斷★:回「task 不存在/工具沒裝?」,而工具完全正常,
    只是專案裡還沒有那個副檔名的檔。這正是「剛裝好宣告、還沒寫第一支檔」這個最常見的
    驗收時序,也跟這批改動要修的原始症狀同一族(明明是好的卻被判壞)。

    翻紅釘:把「沒檔可驗就別跑」那段拿掉 → 第 2、3 條翻紅。"""
    import json as _json
    import subprocess as sp
    import sys as _sys

    root = Path(tempfile.mkdtemp(prefix="gctl-smoke-nofiles-"))

    def git(*a):
        sp.run(["git", *a], cwd=root, capture_output=True)
    git("init")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    helper = Path(tempfile.mkdtemp(prefix="gctl-smoke-h-")) / "always_ok.py"
    helper.write_text(
        "import sys, json\n"
        "json.dump({'runs': [{'tool': {'driver': {'name': 'OkLint'}},\n"
        "                     'originalUriBaseIds': {}, 'results': []}]}, open(sys.argv[1], 'w'))\n",
        encoding="utf-8")
    cmd = f"{_sys.executable} {helper} {{LINT_SARIF_OUT}} {{LINT_FILES}}"
    (root / ".lumos").mkdir()
    (root / ".lumos" / "lint.json").write_text(_json.dumps({"kt": [cmd]}), encoding="utf-8")
    git("add", "-A")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "init")

    # 現場:宣告好好的、工具好好的,就是還沒有任何一支 .kt
    r = run(root, "lint-check", "--smoke", "--repo", str(root), "--json")
    out = _json.loads(next(ln for ln in r.stdout.splitlines() if ln.strip().startswith("{")))
    probs = out.get("problems", [])
    check("★前置★ 現場成立:這個專案真的一支 kt 都沒有",
          not list(root.glob("*.kt")), str(list(root.glob("*.kt"))))
    check("★不准說命令壞了★(工具好好的,只是沒檔可驗)",
          not any("跑不出可解析" in pr.get("issue", "") for pr in probs), str(probs))
    check("★也不准假裝驗過了★:要講出「這個棧還沒有檔」",
          r.returncode == 0 or any("沒有" in pr.get("issue", "") for pr in probs),
          f"rc={r.returncode} problems={probs}")

    # 對照:有檔的時候照常真跑、照常通過
    (root / "a.kt").write_text("// x\n", encoding="utf-8")
    r2 = run(root, "lint-check", "--smoke", "--repo", str(root), "--json")
    out2 = _json.loads(next(ln for ln in r2.stdout.splitlines() if ln.strip().startswith("{")))
    check("有檔的時候照常驗、照常通過(別把冒煙整個關掉)",
          out2.get("problems") == [], str(out2))

    print("  ✓ t_smoke_says_no_files_instead_of_crying_broken")


def t_closing_fence_must_not_carry_a_language_tag():
    """★收尾圍欄不准帶語言標記★(2026-09-16 代碼審 r1 外家席)。

    出身:全檔唯一那支剝圍欄實作,判「這行關不關得掉圍欄」時只看「同一個字元、長度夠」,
    ★沒看後面還有沒有東西★。CommonMark 規定收尾圍欄不得帶語言標記,所以巢狀範例裡的
    `~~~python` 其實還在外層圍欄裡面,它卻拿來把圍欄關掉——結果貼在範例裡的樣板文字
    變成「看得見」,被下游當成真的宣告。

    ★改這支之前先量過影響面★:把判定改嚴之後對整個圖譜 537 篇逐篇比對「看得見哪些行」,
    只有 1 篇結果會變(一篇 markdown 範例裡包了 yaml 區塊的計劃筆記),而且那篇★改嚴才是對的★
    ——照 CommonMark,那個 yaml 區塊本來就算在外層範例裡面。

    翻紅釘:把「後面必須只有空白」那個條件拿掉 → 第 2、3 條翻紅。"""
    m = _lm()
    vis = m._visible_lines

    def seen(txt):
        return [ln for _no, ln in vis(txt.rstrip("\n").split("\n"))]

    plain = "一般散文\n```\n程式碼\n```\n後面的散文\n"
    check("★前置★ 現場成立:正常成對的圍欄照舊被剝掉,前後散文照舊看得見",
          seen(plain) == ["一般散文", "後面的散文"], str(seen(plain)))
    tagged_close = "~~~\n```\n~~~python\n藏在範例裡的字\n```\n~~~\n"
    check("★帶語言標記的那行不能把圍欄關掉★(它其實是範例內容)",
          "藏在範例裡的字" not in seen(tagged_close), str(seen(tagged_close)))
    check("整段範例都該被剝掉,一行都不該漏出來",
          seen(tagged_close) == [], str(seen(tagged_close)))
    open_tag = "```python\n程式碼\n```\n後面\n"
    check("開頭圍欄帶語言標記是合法的,別一起改壞",
          seen(open_tag) == ["後面"], str(seen(open_tag)))
    trailing_ws = "```\n程式碼\n```   \n後面\n"
    check("收尾圍欄後面只有空白照樣算收尾", seen(trailing_ws) == ["後面"], str(seen(trailing_ws)))

    # ★收緊之後不准讓打錯字變成災難★(r2 修正差異席):嚴格讀法(收尾不得帶任何東西)
    # 比題目寬——題目是「語言標記」,但打錯一個字、多敲一鍵也會變成「關不掉」,
    # 後面到檔尾所有內容★包含合約行★全部無聲隱形。這正是這支函式自己警告過的最危險模式,
    # 換個門重新長出來。做法:先照規格讀;規格讀出「有圍欄一直沒關到檔尾」才退回寬鬆讀法。
    typo = "前面\n```\n程式碼\n```x\n中間的真內容\n★INVARIANT★ 不能破壞的規則\n後面\n"
    got = seen(typo)
    check("★收尾打錯字不准讓後面整段消失★(合約行消失是這裡最嚴重的失敗模式)",
          "★INVARIANT★ 不能破壞的規則" in got, str(got))
    check("打錯字那種情況,前後的散文都要看得見",
          got == ["前面", "中間的真內容", "★INVARIANT★ 不能破壞的規則", "後面"], str(got))
    # 但退回寬鬆只在「規格讀法讀不完」時才發生:巢狀那題規格讀得完,照樣要擋得住偽造
    check("巢狀那題規格讀得完,不會因為有退路就被放水",
          seen(tagged_close) == [], str(seen(tagged_close)))

    print("  ✓ t_closing_fence_must_not_carry_a_language_tag")


def t_intake_declaration_uses_shared_fence_stripping():
    """★前掃留痕的宣告行判定要走全檔唯一那支剝圍欄實作★
    (2026-09-16 同族掃描 B 類)。

    出身:那支判定自己寫了一個 ````…```` 的正則,而專案裡早就有一支「全檔唯一的
    圍欄判定」——它的說明白紙黑字寫著「所有人都必須走這裡」,因為自己寫的正則有兩個
    致命假設(圍欄一定成對、標記一定在第 0 欄)。這處沒走,於是兩邊對同一段文字給出
    不同答案。

    ★後果★:這個宣告行是用來觀測「首輪前掃到底有沒有真的跑過」的(處置閘印它、
    體檢的滾動窗也數它,兩邊都只觀測不擋)。把樣板原樣貼進圍欄裡就算數的話,
    那個觀測數字就不再代表任何事——而那支判定的說明自己就寫著要防「模板照抄即偽造」。

    翻紅釘:改回自己寫的正則 → 第 2、3 條翻紅。"""
    m = _lm()
    decl, vis = m._intake_declared, m._visible_lines

    def visible(txt):
        return any("preflight-4:" in str(ln) for _no, ln in vis(txt.split("\n")))

    plain = "preflight-4: ran\n"
    check("★前置★ 現場成立:沒被圍欄包住時兩邊都算數",
          decl(plain) and visible(plain), "")
    nested = "````\n```\npreflight-4: ran\n````\n"
    check("★四個反引號外層、三個反引號內層:貼在裡面的樣板不算數★",
          not decl(nested), f"共用那支的答案是 {visible(nested)}")
    tilde = "~~~\npreflight-4: ran\n~~~\n"
    check("★波浪號也是圍欄:貼在裡面的樣板不算數★",
          not decl(tilde), f"共用那支的答案是 {visible(tilde)}")
    fenced = "```\npreflight-4: ran\n```\n"
    check("三個反引號包住的照樣不算數(原本就對,別改壞)", not decl(fenced), "")

    print("  ✓ t_intake_declaration_uses_shared_fence_stripping")


def t_lint_files_substitution_has_one_implementation():
    """★「要檢查哪些檔」的替換只准有一份實作★
    (Issues/風險掃描的linter那隻手沒送檔進去,2026-09-16)。

    出身:這件事原本在四個地方各寫一次,★算改動風險那一條漏了★,於是那條路等於從來
    沒檢查過任何一支檔。抽成共用函式之後我在註解裡寫了「唯一實作,不會再漏第四個地方」
    ——同族掃描當場打臉:另外兩處(冒煙、規則索引核對)還是各自手寫一份,那句話名不副實。

    ★這條測試就是那句話的機械保證★:除了共用函式自己那一行,整支程式不准再有別人
    直接對這個佔位符做替換。純字串檢查,便宜而且擋得住未來的分裂。"""
    # ★用語法樹找,不要用字串比對★(r1 架構席:字串比對版拆成多行、換個寫法、
    # 多一個空白就繞過去了,「機械保證」四個字名不副實)。這裡走 ast:找所有
    # 「拿那個佔位符去做替換」的呼叫,不管它寫成幾行、縮排怎麼排。
    import ast as _ast
    src = (Path(__file__).resolve().parent / "lumos").read_text(encoding="utf-8")
    tree = _ast.parse(src)

    # 兩種檔案佔位符都認(2026-11-06 [[Projects/Android的detekt推送前真的擋_計劃]] 新增逗號佔位符 {LINT_FILES_CSV}):
    # 准許的替換處仍只有共用那支,新佔位符不准另開第二支替換函式
    def _mentions_token(node):
        for sub in _ast.walk(node):
            if isinstance(sub, _ast.Name) and sub.id in ("_LINT_NEW_FILES_TOKEN", "_LINT_NEW_FILES_CSV_TOKEN"):
                return True
            if isinstance(sub, _ast.Constant) and sub.value in ("{LINT_FILES}", "{LINT_FILES_CSV}"):
                return True
        return False

    # ★改成白名單制★(r2 修正差異席):上一版只找「直接把佔位符當參數丟給 replace」的呼叫,
    # 而 r1 明明示範過「先賦值給變數再用」這招——實測它完全沒防住,我卻在註解裡寫了
    # 「拿變數繞也擋得住」。這是同一個毛病第三次:把守衛的能力講得比實際寬。
    # 白名單制不看你怎麼寫,只看★哪些函式碰得到這個佔位符★:名單外的函式只要提到它就紅,
    # 逼人當場說明為什麼要碰。
    ALLOWED = {
        "_lint_cmd_with_files",   # 唯一准做替換的那支
        "_lint_placeholder_words",  # 2026-11-07 [[Projects/Android寫法回合結束檢查與改檔前推列_計劃]] 佔位符 → 詞的共用核心(代碼審 r2 架構對齊 F1:shell 字串版與參數清單版原本各寫一份相對路徑改寫,收成這一支);只算詞、不做替換
        "_lint_gate_covers",      # 只做「這條命令有沒有檔案佔位符(哪一種)」的判斷;新增告警閘、執行入口「沒換掉就別跑」、
                                  # 冒煙、規則索引、風險分級、detekt 宣告判定全部共用這一支
                                  # (2026-11-04 [[Projects/Android的detekt規則說實話_計劃]] 抽出;2026-11-06 多認逗號佔位符時,
                                  # 原本各自比字面的執行入口、冒煙、規則索引三處改呼叫它,所以從名單拿掉——兩種佔位符要認的地方只剩一份)
        "_lint_csv_quoted_alone",  # 只判「逗號佔位符被一對引號單獨包住」這個宣告格式問題(lint-check 記成格式問題);不做替換
                                  # (2026-11-06 [[Projects/Android的detekt推送前真的擋_計劃]] 範圍 5 最後一點)
    }
    touchers = {}
    for fn in _ast.walk(tree):
        if not isinstance(fn, (_ast.FunctionDef, _ast.AsyncFunctionDef)):
            continue
        if _mentions_token(fn):
            touchers[fn.name] = True
    check("★前置★ 現場成立:白名單裡的函式真的都還在(名單過期了這條就等於沒在驗)",
          ALLOWED <= set(touchers), f"名單裡有幾支已經不碰它了:{sorted(ALLOWED - set(touchers))}")
    check("★名單外的函式不准碰這個佔位符★"
          "(要換檔就呼叫共用那支;真的需要碰,先把函式名加進這份名單並寫清楚為什麼)",
          set(touchers) <= ALLOWED, f"名單外碰到它的:{sorted(set(touchers) - ALLOWED)}")

    subs = []          # 名單內的那幾支裡面,真的做替換的有幾處
    for fn in _ast.walk(tree):
        if not isinstance(fn, (_ast.FunctionDef, _ast.AsyncFunctionDef)):
            continue
        for call in _ast.walk(fn):
            if not isinstance(call, _ast.Call):
                continue
            f = call.func
            name = f.attr if isinstance(f, _ast.Attribute) else getattr(f, "id", "")
            if name in ("replace", "sub") and any(_mentions_token(a) for a in call.args):
                subs.append((fn.name, call.lineno))
    check("★真的動手替換的只准有一處,而且在共用函式裡★",
          len(subs) == 1 and subs[0][0] == "_lint_cmd_with_files", str(subs))
    # ★這條買到什麼、沒買到什麼★:白名單擋得住「新開一支函式自己做替換」,不管它寫成幾行、
    # 用不用變數、用 replace 還是 re.sub。擋不住「在名單內的函式裡多做一次替換」
    # (第三條斷言接住直接寫的那種,但同樣用變數繞就看不到)、也擋不住 getattr 取方法。
    # 不宣稱密不透風——上一版就是因為宣稱過頭被抓。

    # 共用函式的行為本身也釘一下:沒有佔位符照原樣、檔清單空的照原樣、多檔各自跳脫
    m = _lm()
    f = m._lint_cmd_with_files
    check("沒有那個佔位符的指令原樣回傳(掃整個資料夾的宣告是合法的)",
          f("lint --all {LINT_SARIF_OUT}", ["a.py"]) == "lint --all {LINT_SARIF_OUT}", "")
    check("檔清單是空的就原樣回傳(塞空字串進去等於叫工具檢查空檔名)",
          f("lint {LINT_FILES}", []) == "lint {LINT_FILES}", "")
    check("★多支檔要各自跳脫再以空白相接★(整串一起跳脫會把好幾個路徑黏成一個參數)",
          f("lint {LINT_FILES}", ["a b.py", "c.py"]) == "lint 'a b.py' c.py",
          f("lint {LINT_FILES}", ["a b.py", "c.py"]))

    print("  ✓ t_lint_files_substitution_has_one_implementation")


def t_lint_watch_semver():
    import importlib.util as U
    from importlib.machinery import SourceFileLoader
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec); spec.loader.exec_module(m)
    # _semver_parse
    check("parse 1.23.7", m._semver_parse("1.23.7") == (1,23,7), str(m._semver_parse("1.23.7")))
    check("parse v 前綴剝除", m._semver_parse("v1.2.3") == (1,2,3), str(m._semver_parse("v1.2.3")))
    check("parse 非數字段→None", m._semver_parse("1.x.3") is None, str(m._semver_parse("1.x.3")))
    # _is_prerelease 正例
    for v in ["1.24.0-RC1","0.5.0b1","2.22.0.dev20260702"]:
        check(f"prerelease True {v}", m._is_prerelease(v) is True, v)
    # _is_prerelease 負例(不可假陽性)
    for v in ["1.24.0","5.0.2.4997","cobra"]:
        check(f"prerelease False {v}", m._is_prerelease(v) is False, v)
    # _compare_versions 三態
    check("behind", m._compare_versions("1.23.7","1.24.0") == ("behind",""), str(m._compare_versions("1.23.7","1.24.0")))
    check("current(反向)", m._compare_versions("1.24.0","1.23.7")[0] == "current", str(m._compare_versions("1.24.0","1.23.7")))
    check("current(相等)", m._compare_versions("1.2.3","1.2.3")[0] == "current", "")
    check("skip unparseable", m._compare_versions("1.x","1.2.3") == ("skip","unparseable"), str(m._compare_versions("1.x","1.2.3")))
    check("skip prerelease", m._compare_versions("1.0.0","1.1.0-RC1") == ("skip","prerelease"), str(m._compare_versions("1.0.0","1.1.0-RC1")))
    check("skip 段數不一(calendar)", m._compare_versions("1.23.7","2024.1") == ("skip","segment-count-mismatch"), str(m._compare_versions("1.23.7","2024.1")))
    check("skip 段數不一(4段maven)", m._compare_versions("5.0.1","5.0.1.3006") == ("skip","segment-count-mismatch"), "")
    # 數值排序見證(同段數,證非字串比較:字串 '1.9.0' > '1.20.0' 但數值應 behind)
    check("數值 behind 1.9.0→1.20.0", m._compare_versions("1.9.0","1.20.0") == ("behind",""), str(m._compare_versions("1.9.0","1.20.0")))


def t_lint_watch_registry():
    import importlib.util as U, json as J, os, tempfile
    from importlib.machinery import SourceFileLoader
    spec = U.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = U.module_from_spec(spec); spec.loader.exec_module(m)
    # 四型 registry 的假 response,key = _registry_latest 內部組出的 url
    pypi_url = "https://pypi.org/pypi/ruff/json"
    npm_url  = "https://registry.npmjs.org/eslint/latest"
    gh_url   = "https://api.github.com/repos/detekt/detekt/releases/latest"
    import urllib.parse as UP
    mvn_url  = ("https://search.maven.org/solrsearch/select?q="
               + UP.quote('g:"org.sonarsource.scanner.cli" AND a:"sonar-scanner-cli"')
               + "&core=gav&sort=timestamp+desc&rows=20&wt=json")
    fixture = {
        pypi_url: {"info": {"version": "0.4.9"}},
        npm_url:  {"version": "9.0.0"},
        gh_url:   {"tag_name": "v1.24.0"},
        # maven docs 含 3.9 / 3.20.0 / 一個 RC → 過濾 RC、數值 max 應回 3.20.0
        mvn_url:  {"response": {"docs": [
            {"v": "3.9"}, {"v": "3.20.0"}, {"v": "3.21.0-RC1"}, {"v": "3.11"}]}},
    }
    fx = Path(tempfile.mkdtemp(prefix="gctl-lw-")) / "fx.json"
    fx.write_text(J.dumps(fixture), encoding="utf-8")
    os.environ["LUMOS_LINT_WATCH_FIXTURE"] = str(fx)
    try:
        check("pypi", m._registry_latest("pypi:ruff") == ("0.4.9", None), str(m._registry_latest("pypi:ruff")))
        check("npm", m._registry_latest("npm:eslint") == ("9.0.0", None), str(m._registry_latest("npm:eslint")))
        check("github 剝 v", m._registry_latest("github:detekt/detekt") == ("1.24.0", None), str(m._registry_latest("github:detekt/detekt")))
        check("maven 數值 max 過濾 RC",
              m._registry_latest("maven:org.sonarsource.scanner.cli:sonar-scanner-cli") == ("3.20.0", None),
              str(m._registry_latest("maven:org.sonarsource.scanner.cli:sonar-scanner-cli")))
        # pypi info.version 為 prerelease → (None, "latest is prerelease")
        fixture[pypi_url] = {"info": {"version": "0.4.3a1"}}
        fx.write_text(J.dumps(fixture), encoding="utf-8")
        check("pypi prerelease", m._registry_latest("pypi:ruff") == (None, "latest is prerelease"), str(m._registry_latest("pypi:ruff")))
        # 抓取回 None(fixture 無此 key)→ (None, "registry query failed: ...")
        latest, reason = m._registry_latest("npm:does-not-exist")
        check("抓取失敗", latest is None and reason.startswith("registry query failed"), f"{latest},{reason}")
    finally:
        os.environ.pop("LUMOS_LINT_WATCH_FIXTURE", None)


def t_lint_watch_cli():
    import subprocess as sp, json as J, os, tempfile
    root = Path(tempfile.mkdtemp(prefix="gctl-lwcli-"))
    (root / ".lumos").mkdir()
    watch = [
        {"name":"ruff","registry":"pypi:ruff","current":"0.4.2"},        # behind
        {"name":"eslint","registry":"npm:eslint","current":"9.0.0"},     # current(相等)
        {"name":"cal","registry":"npm:cal","current":"1.23.7"},          # skip(段數不一 2024.1)
        {"name":"down","registry":"npm:down","current":"0.0.0"},         # fetch 失敗→failed
    ]
    (root / ".lumos" / "lint-watch.json").write_text(J.dumps(watch), encoding="utf-8")
    fixture = {
        "https://pypi.org/pypi/ruff/json": {"info":{"version":"0.4.9"}},
        "https://registry.npmjs.org/eslint/latest": {"version":"9.0.0"},
        "https://registry.npmjs.org/cal/latest": {"version":"2024.1"},
        # down 無 fixture key → fetch None → failed
    }
    fx = root / "fx.json"; fx.write_text(J.dumps(fixture), encoding="utf-8")
    env = dict(os.environ, LUMOS_LINT_WATCH_FIXTURE=str(fx))
    r = sp.run([sys.executable, GRAPHCTL, "lint-watch", "--repo", str(root), "--json"],
               capture_output=True, text=True, env=env)
    check("rc 0", r.returncode == 0, r.stderr)
    d = J.loads(r.stdout)
    check("1 candidate(ruff)", len(d["candidates"]) == 1 and d["candidates"][0]["name"] == "ruff", str(d["candidates"]))
    check("candidate latest", d["candidates"][0]["latest"] == "0.4.9", str(d["candidates"][0]))
    check("checked = behind+current = 2", d["checked"] == 2, str(d["checked"]))
    failed_names = {f["name"] for f in d["failed"]}
    check("failed 含 cal(段數) + down(抓取)", failed_names == {"cal","down"}, str(d["failed"]))
    # 缺清單 → rc 0 空候選
    root2 = Path(tempfile.mkdtemp(prefix="gctl-lwcli2-"))
    r2 = sp.run([sys.executable, GRAPHCTL, "lint-watch", "--repo", str(root2), "--json"], capture_output=True, text=True, env=env)
    check("缺清單 rc0", r2.returncode == 0 and J.loads(r2.stdout)["candidates"] == [], r2.stdout)
    # 壞清單(非 list)→ rc 2
    (root2 / ".lumos").mkdir()
    (root2 / ".lumos" / "lint-watch.json").write_text('{"not":"a list"}', encoding="utf-8")
    r3 = sp.run([sys.executable, GRAPHCTL, "lint-watch", "--repo", str(root2), "--json"], capture_output=True, text=True, env=env)
    check("壞清單 rc2", r3.returncode == 2, f"rc={r3.returncode}")
    # 清單條目缺必填欄位(missing current)→ rc 2
    root3 = Path(tempfile.mkdtemp(prefix="gctl-lwcli3-"))
    (root3 / ".lumos").mkdir()
    (root3 / ".lumos" / "lint-watch.json").write_text(
        '[{"name":"x","registry":"npm:x"}]', encoding="utf-8"
    )
    r4 = sp.run([sys.executable, GRAPHCTL, "lint-watch", "--repo", str(root3), "--json"],
                capture_output=True, text=True, env=env)
    check("malformed entry rc2", r4.returncode == 2, f"rc={r4.returncode} stderr={r4.stderr}")
