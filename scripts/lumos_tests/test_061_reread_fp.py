# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_061_reread_fp:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 代碼審 code-回頭重讀指紋 r5 修正(2026-10-14):批次 diff 不帶太大的檔、不重算;切檔頭的邊界;子行程看不到外部差異工具 ──────────
def _rfp_diff_spy(m):
    """攔指紋那次逐檔 diff(帶 -U3 的 git diff)→ (給 _rfp_inproc 的 patch, 每次呼叫的路徑參數清單)。"""
    real, calls = m._note_reread_git, []

    def spy(r, *a, **k):
        if "diff" in a and "-U3" in a and "--" in a:
            calls.append(list(a[a.index("--") + 1:]))
        return real(r, *a, **k)
    return {"_note_reread_git": spy}, calls


def t_reread_fp_batch_skips_oversize():
    """批次 diff 不帶太大的檔(代碼審 r5 併發 1):三篇筆記各管「小檔、超過上限的新增文字檔、小檔」,上限壓到 4 KB、新增檔約 20 KB
    → ①前置:三篇都因「太大」退回舊版(情境成立:大檔真的會被判太大、不會被要求 diff);②問 git 要逐檔 diff 的每一次,路徑參數裡都沒有
    那三支大檔。判準來源:〈做法〉5(任一邊超過上限就退回 v1、不碰 git diff;r4 以前逐支問時就是這樣)。
    應抓到的錯:建批次時不看大小,把之後才判「太大」的檔一起 diff(單側新增只算一側成本,塞得進批次上限)→ ②紅。"""
    print("t_reread_fp_batch_skips_oversize")
    m = _load_lumos_inproc()
    names = [f"G{i}" for i in range(3)]

    def setup(r):
        for n in names:
            for s in ("a", "c"):
                _nh_file(r, f"src/{n}_{s}.py", "".join(f"v{j} = {j}\n" for j in range(20)))
            _nh_node(r, n, about=[f"src/{n}_a.py", f"src/{n}_big.txt", f"src/{n}_c.py"], body=f"{n} 的第一行")
    root, base = _rfp_repo(setup)
    for n in names:
        _rfp_line(root, f"src/{n}_a.py", 10, "v9 = 900")
        _rfp_line(root, f"src/{n}_c.py", 10, "v9 = 900")
        _nh_file(root, f"src/{n}_big.txt", "".join(f"line {j}\n" for j in range(2500)))
        _rr_touch(root, _rr_note(n), "追加")
    _nh_commit(root, "feat")
    patch, calls = _rfp_diff_spy(m)
    patch["_NOTE_REREAD_FP_MAX"] = 4096
    _rc, o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, f"{base}..HEAD", patch)
    check("①前置:三篇都因「太大」退回舊版", _rfp_why(ev) == (0, {"太大": 3}), f"{_rfp_why(ev)}\n{o[-400:]}")
    big = {f"src/{n}_big.txt" for n in names}
    check("②逐檔 diff 的路徑參數裡沒有太大的檔", not any(big & set(c) for c in calls), str(calls))


def t_reread_fp_batch_no_rediff():
    """已算過的檔不再進下一批 diff(代碼審 r5 併發 2):Q0 管「一支太大的新增檔(排第一、Q0 在它就退回)、f1..f5」,Q1..Q5 各管 f5..f1 一支
    → 實際要求的順序跟批次順序(f1..f5)相反;路徑參數上限壓到剛好兩支。①前置:Q1..Q5 都用新版指紋;②每支檔只出現在一次逐檔 diff 裡。
    判準來源:批次只是把逐支問 git 併起來,一支檔在同一次檢查裡只要 diff 一次。應抓到的錯:批次從被要求的那支往後收、不看後面的
    已經算過 → f5、f4… 每次都被重 diff,②紅(反序三千支時是二次方)。"""
    print("t_reread_fp_batch_no_rediff")
    m = _load_lumos_inproc()
    fs = [f"src/f{i}.py" for i in range(1, 6)]

    def setup(r):
        for rel in fs:
            _nh_file(r, rel, "".join(f"v{j} = {j}\n" for j in range(20)))
        _nh_node(r, "Q0", about=["src/0big.txt", *fs], body="Q0 的第一行")
        for i, rel in enumerate(reversed(fs), 1):
            _nh_node(r, f"Q{i}", about=[rel], body=f"Q{i} 的第一行")
    root, base = _rfp_repo(setup)
    for rel in fs:
        _rfp_line(root, rel, 10, "v9 = 900")
    _nh_file(root, "src/0big.txt", "".join(f"line {j}\n" for j in range(2500)))
    for i in range(6):
        _rr_touch(root, _rr_note(f"Q{i}"), "追加")
    _nh_commit(root, "feat")
    patch, calls = _rfp_diff_spy(m)
    patch.update({"_NOTE_REREAD_FP_MAX": 4096, "_NOTE_REREAD_FP_DIFF_ARGLEN": 2 * (len("src/f1.py") + 1)})
    _rc, o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, f"{base}..HEAD", patch)
    check("①前置:Q1..Q5 用新版、Q0 因太大退回", _rfp_why(ev) == (5, {"太大": 1}), f"{_rfp_why(ev)}\n{o[-400:]}")
    seen = [p for c in calls for p in c]
    check("②每支檔只 diff 一次", sorted(seen) == sorted(fs), str(calls))


def t_reread_fp_entry_hides_external_diff_from_children():
    """lumos 起的子行程看不到 GIT_EXTERNAL_DIFF、GIT_DIFF_OPTS(代碼審 r5 合約 3):環境帶這兩個變數跑 code-loop check,bound-tests 真跑
    使用者專案的測試執行器,執行器把它看到的兩個值寫進檔案 → 都是 None。前置:執行器真的跑了。
    判準來源:〈做法〉9 的 WHY(入口統一清,lumos 自己與所有子行程的 git 都繼承;lumos 自己的指紋 diff 另帶 --no-ext-diff,所以入口
    那行獨立管的就是子行程)。應抓到的錯:入口拿掉 `GIT_EXTERNAL_DIFF` 那行 → 紅(t_reread_fp_ignores_external_diff 那支要兩道都拿掉才紅)。"""
    print("t_reread_fp_entry_hides_external_diff_from_children")
    import os as _os
    import subprocess as sp
    bt = Path(_mk_bound_tests_repo(tempfile.mkdtemp(prefix="gctl-rfp-bt-")))
    run_py = bt / "tests" / "run.py"
    run_py.write_text("import os\nopen(os.path.join(os.path.dirname(__file__), 'SEEN'), 'w').write("
                      "repr((os.environ.get('GIT_EXTERNAL_DIFF'), os.environ.get('GIT_DIFF_OPTS'))))\n"
                      + run_py.read_text(encoding="utf-8"), encoding="utf-8")
    e = {k: v for k, v in _os.environ.items() if k not in _RFP_GIT_ENV + ("LUMOS_SKIP_BOUND_TESTS",)}
    e.update({"GIT_EXTERNAL_DIFF": "/nonexistent/extdiff.sh", "GIT_DIFF_OPTS": "-u0"})
    r = sp.run([sys.executable, GRAPHCTL, "code-loop", "check", "--diff", "HEAD~1..HEAD", "--json", "--repo", str(bt)],
               capture_output=True, text=True, env=e, check=False)
    seen = bt / "tests" / "SEEN"
    check("前置:bound-tests 真的跑了使用者專案的測試執行器", seen.is_file(), r.stdout[-300:] + r.stderr[-300:])
    check("子行程看到的 GIT_EXTERNAL_DIFF、GIT_DIFF_OPTS 都是空的",
          seen.is_file() and seen.read_text(encoding="utf-8") == "(None, None)",
          seen.read_text(encoding="utf-8") if seen.is_file() else "")


def t_reread_fp_mainline_name_edges():
    """推主線判定的邊界(代碼審 r5 邊界 2):偽造 origin/main 之後,被推的 ref 是 `refs/heads/master` → 跟 main 一樣用遠端舊值、擋下;
    `refs/heads/main2`、`refs/heads/feat/main`、`refs/tags/main`、`refs/notes/main` → 不算推主線,照功能分支用本機追蹤 ref(記好的紀錄命中、放行)。
    判準來源:〈做法〉3(只有 refs/heads/<主線分支名> 算推主線,主線分支名固定含 main、master)。應抓到的錯:固定名拿掉 master → ①紅;
    拿掉 refs/heads/ 前綴檢查 → refs/notes/main(前綴一樣 11 字)算成推主線 → ②紅;分支名改取最後一段 → refs/heads/feat/main 紅。"""
    print("t_reread_fp_mainline_name_edges")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rfp-"))
    root, base = _rfp_forged(tmp)
    rc, o, e = _rr(root, "reread-check", "--gate", "--diff", f"{base}..HEAD", "--push-remote", "origin",
                   "--pushed-ref", "refs/heads/master")
    check("①推 refs/heads/master → 算推主線、擋下", rc == 1 and "Systems/A.md" in e and "沒有紀錄" in e, f"rc={rc}\n{e[-600:]}")
    for ref in ("refs/heads/main2", "refs/heads/feat/main", "refs/tags/main", "refs/notes/main"):
        rc, o, e = _rr(root, "reread-check", "--gate", "--diff", f"{base}..HEAD", "--push-remote", "origin", "--pushed-ref", ref)
        check(f"②推 {ref} → 不算推主線、照功能分支放行", rc == 0 and "都對照過" in o, f"rc={rc}\n{o[-300:]}\n{e[-400:]}")


def t_patch_fingerprint_b_in_path_name():
    """逐檔改動指紋的檔名:沒有 `---`/`+++` 的段(只改權限、二進位)從 `diff --git a/X b/X` 兩半相同取名(代碼審 r5 正確性 1、邊界 1;
    資安席的凍結 patch 與回頭重讀共用 _patch_file_changes,一條規則管全部呼叫端)。手寫的 patch:`x b/y2` 只改權限、`opt b/z.bin`
    二進位、引號包起來的 `"q b/\\344\\270\\255"` 只改權限 → 檔名各是 `x b/y2`、`opt b/z.bin`、`q b/中`。
    應抓到的錯:取最後一個「 b/」之後 → 得到 `y2`、`z.bin`、`中`。"""
    print("t_patch_fingerprint_b_in_path_name")
    m = _load_lumos_inproc()
    text = ("diff --git a/x b/y2 b/x b/y2\nold mode 100644\nnew mode 100755\n"
            "diff --git a/opt b/z.bin b/opt b/z.bin\nindex 1111111..2222222 100644\nBinary files a/opt b/z.bin and b/opt b/z.bin differ\n"
            'diff --git "a/q b/\\344\\270\\255" "b/q b/\\344\\270\\255"\nold mode 100644\nnew mode 100755\n')
    got = sorted(m._patch_file_changes(text, headers=False, lf_only=True))
    check("三支檔名都照兩半相同還原", got == sorted(["x b/y2", "opt b/z.bin", "q b/中"]), str(got))


def _rfp_fp_both(m, root, rng, note):
    """同一個範圍跑兩次 check:預設批次、每批一支(_NOTE_REREAD_FP_DIFF_BATCH=1,單支問 git)→ ((v2 篇數, 退回原因, 那篇指紋) × 2)。"""
    out = []
    for patch in (None, {"_NOTE_REREAD_FP_DIFF_BATCH": 1}):
        _rc, _o, ev = _rfp_inproc(m, m.cmd_note_audit_reread_check, root, rng, patch)
        fps = {x["path"]: x["fp"] for x in (_rfp_ev(ev).get("layer1_fps") or [])}
        out.append((*_rfp_why(ev), fps.get(_rr_note(note))))
    return out


def t_reread_fp_split_b_in_path_mode_only():
    """路徑含「 b/」、只改權限的檔(沒有 +++ 行)切段後照樣認得(代碼審 r5 邊界 1):`src/x b/y2` chmod +x、同篇另一支檔改一行
    → ①預設批次與每批一支兩種問法,那篇都用新版指紋、指紋相同;②預設批次問 git 一次就切得出;③檔名還原那道拿掉(替身)時,
    只問這一支就整段給它,指紋照樣跟①相同。判準來源:這支檔有改動(權限變了),新版指紋算得出;r4 以前逐支問 git、整段輸出直接用,
    這情形是 v2。應抓到的錯:檔名從 `diff --git` 行取最後一個「 b/」之後(得到 `y2`)、依名字查不到就當 diff 空 → ①紅;
    不從兩半相同還原 → ②紅(多一次單支再問);只問一支時仍依名字查 → ③紅。"""
    print("t_reread_fp_split_b_in_path_mode_only")
    import os as _os
    m = _load_lumos_inproc()
    rels = ["src/x b/y2", "src/k.py"]

    def setup(r):
        for rel in rels:
            _nh_file(r, rel, "".join(f"v{j} = {j}\n" for j in range(20)))
        _nh_node(r, "X", about=rels, body="X 的第一行")
    root, base = _rfp_repo(setup)
    _os.chmod(root / rels[0], 0o755)
    _rfp_line(root, rels[1], 10, "v9 = 900")
    _rr_touch(root, _rr_note("X"), "追加")
    _nh_commit(root, "feat")
    raw = _nh_git(root, "diff", "--name-status", base, "HEAD").stdout
    check("前置:那支檔只改了權限(在清單裡、是 M)", "M\tsrc/x b/y2" in raw, raw)
    rng = f"{base}..HEAD"
    both = _rfp_fp_both(m, root, rng, "X")
    check("①預設批次與每批一支都用新版指紋、指紋相同", all(b[0] == 1 for b in both) and both[0][2] == both[1][2] and both[0][2],
          str(both))
    patch, calls = _rfp_diff_spy(m)
    _rfp_inproc(m, m.cmd_note_audit_reread_check, root, rng, patch)
    check("②預設批次問 git 一次就切得出(檔名從 diff --git 那行兩半相同還原,不必單支再問)", len(calls) == 1, str(calls))
    g = m._note_reread_split_diff.__globals__
    real = g["_diff_git_same_name"]
    try:
        g["_diff_git_same_name"] = lambda line: None     # 模擬檔頭還原不出檔名:只剩「只問這一支就整段給它」那道
        blind = _rfp_fp_both(m, root, rng, "X")
    finally:
        g["_diff_git_same_name"] = real
    check("③檔名還原不出來時,只問這一支 → 整段給它,指紋跟①相同", [b[2] for b in blind] == [both[0][2]] * 2
          and all(b[0] == 1 for b in blind), f"{blind} {both}")


def t_reread_fp_split_b_in_path_binary():
    """路徑含「 b/」的二進位檔(沒有 +++ 行)切段後照樣認得(代碼審 r5 正確性 1):`opt b/z.bin` 換成另一份二進位內容
    → ①預設批次與每批一支兩種問法都用新版指紋、指紋相同;②再換一次內容 → 指紋跟著變、仍是新版(切出來的是這支檔自己的那段,不是空的)。
    判準來源:二進位檔的指紋記改後那一邊的物件編號(〈做法〉1),內容換了指紋就要變。應抓到的錯:檔名取成 `z.bin` 對不上
    → 退回舊版(「diff 空」),①紅。"""
    print("t_reread_fp_split_b_in_path_binary")
    m = _load_lumos_inproc()
    rel = "opt b/z.bin"

    def setup(r):
        (r / "opt b").mkdir()
        (r / rel).write_bytes(b"\x00\x01\x02 old\x00")
        _nh_file(r, "src/k.py", "".join(f"v{j} = {j}\n" for j in range(20)))
        _nh_node(r, "Z", about=[rel, "src/k.py"], body="Z 的第一行")
    root, base = _rfp_repo(setup)
    (root / rel).write_bytes(b"\x00\x01\x02 new\x00")
    _rfp_line(root, "src/k.py", 10, "v9 = 900")
    _rr_touch(root, _rr_note("Z"), "追加")
    _nh_commit(root, "feat")
    both = _rfp_fp_both(m, root, f"{base}..HEAD", "Z")
    check("①預設批次與每批一支都用新版指紋、指紋相同", all(b[0] == 1 for b in both) and both[0][2] == both[1][2] and both[0][2],
          str(both))
    (root / rel).write_bytes(b"\x00\x01\x02 newer\x00")
    _nh_commit(root, "再換一次")
    again = _rfp_fp_both(m, root, f"{base}..HEAD", "Z")
    check("②內容再換一次 → 指紋變了、仍是新版", all(b[0] == 1 for b in again) and again[0][2] != both[0][2], f"{again} {both}")


def t_reread_fp_file_replaced_by_dir():
    """檔案換成同名資料夾(代碼審 r5 通才 1):`src/d` 刪掉、新增 `src/d/e`,那篇的 about_code 只列 `src/d` → ①預設批次與每批一支
    指紋相同;②只改 `src/d/e` 的內容 → 那篇指紋不變(`git diff -- src/d` 會連 `src/d/e` 一起印,但那不是這篇管的檔)。
    判準來源:指紋只算那篇 about_code 列到的檔的改動(〈做法〉1);r4 以前逐支問、整段輸出直接用,會把 `src/d/e` 併進來,
    新做法較精確。應抓到的錯:只問一支時不分段、整段輸出直接用 → ①②紅(每批一支那次把 `src/d/e` 算進來)。"""
    print("t_reread_fp_file_replaced_by_dir")
    m = _load_lumos_inproc()

    def setup(r):
        _nh_file(r, "src/d", "".join(f"v{j} = {j}\n" for j in range(20)))
        _nh_file(r, "src/k.py", "".join(f"v{j} = {j}\n" for j in range(20)))
        _nh_node(r, "D", about=["src/d", "src/k.py"], body="D 的第一行")
    root, base = _rfp_repo(setup)
    (root / "src" / "d").unlink()
    _nh_file(root, "src/d/e", "e = 1\n")
    _rfp_line(root, "src/k.py", 10, "v9 = 900")
    _rr_touch(root, _rr_note("D"), "追加")
    _nh_commit(root, "feat")
    out = _rfp_git_raw(root, "--literal-pathspecs", "diff", base, "HEAD", "--", "src/d").stdout
    check("前置:git diff -- src/d 連 src/d/e 一起印", out.count("diff --git ") == 2 and "b/src/d/e" in out, out)
    both = _rfp_fp_both(m, root, f"{base}..HEAD", "D")
    check("①預設批次與每批一支都用新版指紋、指紋相同", all(b[0] == 1 for b in both) and both[0][2] == both[1][2] and both[0][2],
          str(both))
    _nh_file(root, "src/d/e", "e = 2\n")
    _nh_commit(root, "只改資料夾裡的檔")
    again = _rfp_fp_both(m, root, f"{base}..HEAD", "D")
    check("②只改 src/d/e → 那篇指紋不變", [b[2] for b in again] == [both[0][2]] * 2, f"{again} {both}")


def t_drift_ack_reread_kind():
    """[S20][S21][S22] drift ack --kind reread:非規則類、沒有判定點出、不是條目開頭 → rc2 不寫帳;
    有判定點出的規則類條目開頭 → 記 kind、path、整條 text、reason、verdicts;drift scan 種類計數不出現 reread。

    翻紅釘:不驗工作目錄有判定點出 → ②紅;不看紀錄的 note 欄 → ②b 紅;text 記實體行不記整條 → ④紅。"""
    print("t_drift_ack_reread_kind")
    import json as _j, subprocess as sp
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rrb4-"))
    summ = "\n".join([_RRB_RULE, "WHY:之所以這樣選是因為比較快 [出處:討論] [因:速度]",
                      "RULE:沒有被點出的另一條規則 [依據:人] [since:2026-10-01]\n  接續行在這裡 [retire:人裁] [until:2026-12-01]"])
    root, base = _rrb_repo(summ)
    l_rule, l_why = _rrb_line(root, "推送前一定要先跑全套測試"), _rrb_line(root, "之所以這樣選")
    l_other, l_cont = _rrb_line(root, "沒有被點出的另一條規則"), _rrb_line(root, "接續行在這裡")
    name, fp = _rrb_judge(root, f"{base}..HEAD", [{"line": l_rule, "quote": "推送前一定要先跑全套測試"},
                                                   {"line": l_why, "quote": "之所以這樣選是因為比較快"},
                                                   {"line": l_cont, "quote": "接續行在這裡"}], tmp)
    acks = root / "governance" / "drift-acks.jsonl"

    def ack(line):
        r = sp.run([sys.executable, GRAPHCTL, "drift", "ack", "Systems/A", str(line), "--kind", "reread", "--reason", "照留理由寫在這"],
                   capture_output=True, text=True, cwd=str(root))
        return r.returncode, r.stdout + r.stderr

    def rows():
        return [_j.loads(x) for x in acks.read_text(encoding="utf-8").splitlines() if x.strip()] if acks.is_file() else []
    for label, line, word in (("非規則類條目(WHY:)", l_why, "非規則類"),
                              ("不是條目開頭(接續行)", l_cont, f"開頭在第 {l_other} 行")):
        rc, out = ack(line)
        check(f"①[S20]{label} → rc2、講原因、不寫帳", rc == 2 and word in out and rows() == [], out)
    root2, b2 = _rrb_repo(summ)
    _rrb_judge(root2, f"{b2}..HEAD", [{"line": _rrb_line(root2, "推送前一定要先跑全套測試"), "quote": "推送前一定要先跑全套測試"}], tmp, tag="x")
    r = sp.run([sys.executable, GRAPHCTL, "drift", "ack", "Systems/A", str(_rrb_line(root2, "沒有被點出的另一條規則")), "--kind",
                "reread", "--reason", "照留理由寫在這"], capture_output=True, text=True, cwd=str(root2))
    check("②[S20]沒有任何判定紀錄點出的規則類條目 → rc2、講沒有判定點出、不寫帳",
          r.returncode == 2 and "沒有判定" in r.stdout + r.stderr and not (root2 / "governance" / "drift-acks.jsonl").is_file(),
          r.stdout + r.stderr)
    # 紀錄的 note 欄要等於這篇:點出同一句原文、但 note 欄是別篇的紀錄,不能拿來表態這篇
    rec = _rr_records(root2)[0]
    doc = _j.loads(rec.read_text(encoding="utf-8"))
    rec.write_text(_j.dumps(dict(doc, note=_rr_note("B")), ensure_ascii=False), encoding="utf-8")
    r = sp.run([sys.executable, GRAPHCTL, "drift", "ack", "Systems/A", str(_rrb_line(root2, "推送前一定要先跑全套測試")), "--kind",
                "reread", "--reason", "照留理由寫在這"], capture_output=True, text=True, cwd=str(root2))
    check("②b[S20]點出這一條的紀錄 note 欄是別篇 → rc2、講沒有判定點出、不寫帳",
          doc.get("note") == _rr_note("A") and r.returncode == 2 and "沒有判定" in r.stdout + r.stderr
          and not (root2 / "governance" / "drift-acks.jsonl").is_file(), r.stdout + r.stderr)
    rc, out = ack(l_rule)
    got = rows()
    check("③[S21]有判定點出的規則類條目開頭 → rc0、印成功訊息", rc == 0 and "表態記下了" in out and len(got) == 1, out)
    g = got[0] if got else {}
    check("④[S21]表態含 kind=reread、path、整條 text、reason、verdicts(點出它的紀錄指紋)",
          g.get("kind") == "reread" and g.get("path") == _rr_note("A") and g.get("text") == _RRB_RULE
          and g.get("reason") == "照留理由寫在這" and g.get("verdicts") == [fp], str(g))
    rc, out = ack(l_other)
    check("⑤[S21]接續行被點出的那一條:以開頭行號表態、記整條(接續行併回)",
          rc == 0 and rows()[-1].get("text") == "RULE:沒有被點出的另一條規則 [依據:人] [since:2026-10-01] 接續行在這裡 [retire:人裁] [until:2026-12-01]",
          out + str(rows()[-1:]))
    r = run(root / _NA_VAULT, "drift", "scan")
    head = next((ln for ln in r.stdout.splitlines() if ln.startswith("存量漂移健檢")), "")
    check("⑥[S22]drift scan 讀到 kind=reread 的表態,種類計數不出現 reread", head and "reread" not in head, r.stdout[:600])


def t_reread_block_hook_and_ci_wiring():
    """[S23][S24][S25] 掛鉤 reread-check 段帶 --gate、rc1 擋下印逃生段、128 以上交中斷處理、其他非零講一句放行;CI 那步照舊不帶 --gate;
    reread-record 收尾不再說不需要表態、git add 列具體檔名、來源核對沒過講這份不算對照;舊掛鉤搭新工具印一句、enforcement 查得到。

    翻紅釘:掛鉤拿掉 --gate → ①紅;enforcement 不讀生效的 pre-push → ⑨紅;帳的來源欄寫死 ci 或 hook → ⑨b 紅。"""
    print("t_reread_block_hook_and_ci_wiring")
    import re as _re
    _need_src("scripts/hooks/pre-push", ".github/workflows/ci.yml")
    repo = Path(GRAPHCTL).resolve().parent.parent
    hook = (repo / "scripts" / "hooks" / "pre-push").read_text(encoding="utf-8").replace("\\\n", " ")
    ci = (repo / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    calls = [ln for ln in hook.split("\n") if '"$GRAPHCTL" note-audit reread-check' in ln and not ln.lstrip().startswith("#")]
    check("①[S23]掛鉤的 reread-check 呼叫帶 --gate、標準錯誤不丟", len(calls) == 1 and "--gate" in calls[0] and "2>/dev/null" not in calls[0],
          str(calls))
    steps = _re.split(r"(?m)^      - name: ", ci)
    rr = next((s for s in steps if "note-audit reread-check" in s), "")
    check("②[S23]CI 的 reread-check 那一步照舊不帶 --gate", rr and "--gate" not in rr and "continue-on-error: true" in rr, rr[:600])
    root = _dr_repo()
    base = _na_head(root)
    _nh_node(root, "Pay", summary="FLOW:b")
    _nh_commit(root, "c")
    head = _na_head(root)
    _dr_hook_fakes(root)
    stdin = f"refs/heads/main {head} refs/heads/main {base}\n"
    rc, argv, out = _dr_hook_run(root, stdin, args=("origin",))
    i_r = next((i for i, ln in enumerate(argv) if ln.startswith("note-audit reread-check")), None)
    check("③[S23]實跑:reread-check 帶 --gate、整支放行", rc == 0 and i_r is not None and "--gate" in argv[i_r] and "SUITE" in argv,
          f"rc={rc} {argv} {out[-300:]}")
    rc, argv, out = _dr_hook_run(root, stdin, FAKE_RC_CMD="note-audit:1")
    check("④[S23]reread-check 回 1 → 擋下、印逃生段(單次略過、note_reread.gate 改 warn)、不跑全套",
          rc == 1 and "SUITE" not in argv and "LUMOS_SKIP_REREAD_CHECK=1 git push" in out and "note_reread.gate" in out,
          f"rc={rc} {argv} {out[-500:]}")
    rc, argv, out = _dr_hook_run(root, stdin, FAKE_SIG_CMD="note-audit")
    check("⑤[S23]reread-check 被 SIGTERM 砍掉(143)→ 交給中斷處理、整支停下、不跑全套",
          rc == 143 and "SUITE" not in argv and "被中斷(rc=143)" in out, f"rc={rc} {argv} {out[-300:]}")
    rc, argv, out = _dr_hook_run(root, stdin, FAKE_RC_CMD="note-audit:2")
    check("⑥[S23]其他非零(例如舊版工具不認得 --gate 回 2)→ 講一句這次沒檢查、放行、照跑全套",
          rc == 0 and "SUITE" in argv and "這次沒檢查" in out, f"rc={rc} {argv} {out[-300:]}")
    # [S24]
    r2, b2 = _rr_repo()
    _rr_touch(r2, "src/a.py")
    _rr_touch(r2, _rr_note("A"), "A 追加")
    _nh_commit(r2, "r")
    rc, o, files = _rr_prepare(r2, f"{b2}..HEAD")
    tmp = Path(tempfile.mkdtemp(prefix="gctl-rrb5-"))
    rc, o, e = _rr(r2, "reread-record", "--prepared", str(files[0]), "--report", str(_rr_report(tmp / "a.md", files[0], [])))
    name = _rr_records(r2)[0].name if _rr_records(r2) else "?"
    check("⑦[S24]record 收尾不再出現「不需要表態」、git add 列這次寫的具體檔名",
          rc == 0 and "不需要表態" not in o + e and f"git add governance/reread-verdicts/{name} && git commit" in o
          and "drift ack" in o, o + e)
    rc, o, e = _rr(r2, "reread-record", "--prepared", str(files[0]),
                   "--report", str(_rr_report(tmp / "b.md", files[0], [], provider="codex")))
    check("⑧[S24]來源核對沒過 → 講這份不算對照、請重派", rc == 0 and "這份不算對照,請重派" in o + e, o + e)
    # [S25]
    rc, o, e = _rr(r2, "reread-check", "--diff", f"{b2}..HEAD", "--push-remote", "origin", "--pushed-ref", "refs/heads/x")
    check("⑨[S25]帶 --push-remote、不帶 --gate、設定是 block、不在 CI → 多印一句掛鉤沒帶 --gate、這次不擋",
          rc == 0 and "掛鉤沒帶 --gate" in o, o + e)
    for label, env, extra in (("CI 設了", {"CI": "true"}, ()), ("GITHUB_ACTIONS 設了", {"GITHUB_ACTIONS": "true"}, ()),
                              ("帶了 --gate", None, ("--gate",))):
        n0 = _ns_gov(r2)
        rc, o, e = _rr(r2, "reread-check", *extra, "--diff", f"{b2}..HEAD", "--push-remote", "origin", "--pushed-ref", "refs/heads/x",
                       env=env)
        check(f"⑨對照組:{label} → 不印那一句", "掛鉤沒帶 --gate" not in o + e, o + e)
        # 同一支指令判「是不是 CI」只有一個條件:只設 GITHUB_ACTIONS 時帳的來源也記 ci(原本帳只看 CI、提示看兩個);
        # 兩個都沒設(_rr 會清掉外面的)記 hook——兩邊都驗,來源欄寫死哪一邊都紅
        got = [x for x in _gov_since(_ns_gov(r2), n0) if x.get("gate") == "note-reread"]
        src = "ci" if env else "hook"
        check(f"⑨b {label} → 帳的來源記 {src}", got and got[-1].get("note", "").endswith(f"來源 {src}"), str(got)[:400])
    rc, o, e = _rr(r2, "reread-check", "--diff", f"{b2}..HEAD")
    check("⑨對照組:沒帶 --push-remote(手動跑)→ 不印那一句", "掛鉤沒帶 --gate" not in o + e, o + e)
    m = _load_lumos_inproc()
    eroot, home = _enforcement_fixture(all_active=True)
    pp = eroot / "scripts" / "hooks" / "pre-push"
    pp.write_text('#!/bin/sh\n# lumos note-audit reread-check\n"$PY" "$GRAPHCTL" note-audit reread-check --diff "$r" \\\n'
                  '  --repo "$REPO_ROOT" || rr_rc=$?\nexit 0\n')
    by = {r["layer"]: r for r in m.enforcement_status(root=eroot, home=home)}
    check("⑩[S25]enforcement:生效的 pre-push 的 reread-check 沒有 --gate → 列為沒接上(inactive),說明講 --gate",
          by.get("git-pre-push", {}).get("status") == "inactive" and "--gate" in by.get("git-pre-push", {}).get("detail", ""),
          str(by.get("git-pre-push")))
    pp.write_text('#!/bin/sh\n"$PY" "$GRAPHCTL" note-audit reread-check --gate --diff "$r" \\\n  --repo "$REPO_ROOT" || rr_rc=$?\nexit 0\n')
    by = {r["layer"]: r for r in m.enforcement_status(root=eroot, home=home)}
    check("⑩對照組:帶 --gate → active", by.get("git-pre-push", {}).get("status") == "active", str(by.get("git-pre-push")))


def t_nodehome_side_deadline_reread_base_side():
    """代碼審 r2 通才席 F2:reread-check 的截止時間也傳給起點那一側的 _nodehome_side(起點那側只讀範圍裡有變動的筆記,
    變動的篇數一多照樣會慢)。起點每篇讀 0.2 秒、範圍裡改了 16 篇;上限=先實測「走到起點那側第一次讀」花的時間 + 0.5 秒
    (原本寫死 0.5 秒,假設頂端那側幾乎不花時間;2026-10-02 這台機器光走到起點就要 1 秒,起點一篇都沒讀到、每次紅,
    見 [[Issues/起點時限測試寫死半秒隨機器快慢紅]])。

    翻紅釘:起點那行拿掉 deadline → 起點 16 篇全讀完才逾時 → 紅。"""
    print("t_nodehome_side_deadline_reread_base_side")
    import contextlib, io, time as _t
    m = _load_lumos_inproc()
    root, _b0 = _rr_repo()
    for i in range(15):
        _nh_node(root, f"N{i}", about=[f"src/n{i}.py"], body="x")
        _nh_file(root, f"src/n{i}.py", f"n = {i}\n")
    _nh_commit(root, "many homes")
    base = _na_head(root)
    _rr_touch(root, "src/a.py")
    _rr_touch(root, _rr_note("A"), "追加")
    for i in range(15):
        _rr_touch(root, _rr_note(f"N{i}"), "範圍裡改了")
    _nh_commit(root, "touch many notes")
    tip = _na_head(root)
    g = m.cmd_note_audit_reread_check.__globals__
    real = g["_nodehome_reader"]
    reads = []
    first = []

    def probe_reader(r, where):
        inner = real(r, where)

        def rd(p):
            if where == base and "/Systems/" in p and not first:
                first.append(_t.monotonic() - t0)
            return inner(p)
        return rd
    saved = {k: g[k] for k in ("_nodehome_reader", "_NOTE_REREAD_BUDGET_SEC")}
    try:        # 先量這台機器走到起點那側第一次讀要多久(不慢讀、上限放寬)
        g.update({"_nodehome_reader": probe_reader, "_NOTE_REREAD_BUDGET_SEC": 60})
        t0 = _t.monotonic()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.cmd_note_audit_reread_check(repo=str(root), diff_range=f"{base}..{tip}")
    finally:
        g.update(saved)
    budget = (first[0] if first else 0.0) + 0.5

    def slow_reader(r, where):
        inner = real(r, where)

        def rd(p):
            if where == base and "/Systems/" in p:
                reads.append(p)
                _t.sleep(0.2)
            return inner(p)
        return rd
    saved = {k: g[k] for k in ("_nodehome_reader", "_NOTE_REREAD_BUDGET_SEC")}
    so = io.StringIO()
    try:
        g.update({"_nodehome_reader": slow_reader, "_NOTE_REREAD_BUDGET_SEC": budget})
        t0 = _t.monotonic()
        with contextlib.redirect_stdout(so), contextlib.redirect_stderr(io.StringIO()):
            rc = m.cmd_note_audit_reread_check(repo=str(root), diff_range=f"{base}..{tip}")
        spent = _t.monotonic() - t0
    finally:
        g.update(saved)
    check("起點那側每篇讀 0.2 秒、上限=走到起點的實測時間+0.5 秒:印逾時、回 0,起點讀到上限就停(沒把 16 篇讀完)",
          rc == 0 and "逾時" in so.getvalue() and 0 < len(reads) < 10 and spent < budget + 2.0,
          f"rc={rc} 起點讀了 {len(reads)} 篇、花 {spent:.1f} 秒、上限 {budget:.1f} 秒\n{so.getvalue()}")


def t_discipline_block_stamp_matches_version():
    """代碼審 r1 合約圖譜席 F1:本 repo 自己的 CLAUDE.md、AGENTS.md 紀律區塊戳記要等於 LUMOS_VERSION
    (升版的同一個提交要重注入;不然工具鏈自己的健檢在自家 repo 上帶一條「落後、跑 lumos update」)。只在來源 repo 跑。"""
    print("t_discipline_block_stamp_matches_version")
    import re as _re
    _need_src("skills/lumos-project-notes/SKILL.md", "CLAUDE.md", "AGENTS.md")
    m = _load_lumos_inproc()
    repo = Path(GRAPHCTL).resolve().parent.parent
    for t in ("CLAUDE.md", "AGENTS.md"):
        mm = _re.search(r"LUMOS:GRAPH-DISCIPLINE:START (v[0-9.]+)", (repo / t).read_text(encoding="utf-8"))
        check(f"{t} 紀律區塊戳記 = LUMOS_VERSION", mm is not None and mm.group(1) == m.LUMOS_VERSION,
              f"{mm.group(1) if mm else None} vs {m.LUMOS_VERSION}")


def t_set_plan_closed_lists_satisfied_status_probes():
    """[S15] lumos set 把計劃收尾時,另列 [when-status:<這份計劃>=…] 的 status 條件因此成立的回頭條件(只做文字比對);
    同一行還有別的條件時註明另有條件。

    翻紅釘:拿掉 _drift_plan_followups 的第③項 → ①紅。
    """
    print("t_set_plan_closed_lists_satisfied_status_probes")
    v = mkvault()
    (v / "Issues").mkdir()
    write(v, "Projects/P_計劃.md", "type: project\nstatus: doing", body="# P\n")
    write(v, "Issues/I.md", "type: issue\nstatus: open",
          body="# I\nREVISIT:[when-status:Projects/P_計劃=done|superseded][by:2099-01-01] P 收尾了把這篇結案\n"
               "REVISIT:[when-status:Projects/P_計劃=done][when-file:x.py][by:2099-01-01] 另有條件的\n"
               "REVISIT:[when-status:Projects/P_計劃=superseded][by:2099-01-01] 只在翻案時\n")
    r = run(v, "set", "Projects/P_計劃", "status", "done")
    out = r.stdout
    check("①status 條件因收尾成立的回頭條件列出", "第 6 行的 status 條件因這次收尾成立" in out, out)
    check("②同一行另有條件:註明", "第 7 行" in out and "另有條件" in out, out)
    check("③值不含新狀態的不列", "第 8 行" not in out, out)


def t_drift_probe_scan_and_doctor():
    """[S2][S14](乙的部分)scan 列出條件已成立的行、寫錯的條件、沒帶期限、指不到的筆記、寫在不評估的地方;
    doctor Z 段印條件式的條數、沒帶期限與寫錯的條數,不跑條件評估。

    翻紅釘:scan 不列 probe 發現 → ①紅;Z 段不算條件式 → ③紅。
    """
    print("t_drift_probe_scan_and_doctor")
    import json as _j
    root = _nh_repo()
    _nh_file(root, "src/a.py", "x = 1\n")
    _nh_node(root, "A", body="REVISIT:[when-file:src/a.py][by:2099-01-01] 已成立的\n"
                             "REVISIT:[when-file:src/none.py][by:2099-01-01] 還沒成立的\n"
                             "REVISIT:[when-status:Projects/不存在=done][by:2099-01-01] 指不到\n"
                             "REVISIT:[when-file:src/b.py] 沒帶期限\n")
    _nh_commit(root, "c")
    vault = root / "docs" / "kg-knowledge"
    r = run(vault, "drift", "scan", "--json")
    d = _j.loads(r.stdout)
    probe = [f for f in d["findings"] if f["kind"] == "probe"]
    check("①成立的列成發現、沒成立的不列", [f["text"].split("] ", 1)[-1] for f in probe] == ["已成立的"], str(probe) + str(d.get("problems")))
    whys = " ".join(x["why"] for x in d["problems"])
    check("②指不到的筆記與沒帶期限列成問題", "找不到" in whys and "沒帶期限" in whys, whys)
    rd = run(vault, "doctor")
    check("③doctor Z 段印條件式條數與沒帶期限", "條件式回頭條件 4 條" in rd.stdout and "沒帶期限 1 條" in rd.stdout, rd.stdout[-800:])


def t_drift_exam_probe_mode():
    """[S13](乙的部分)probe 題照改寫檔把那一行在起點與終點兩版換掉,對 event_commit 跑 check,在要處理算擋到;
    改寫檔沒有那一題記成略過。

    翻紅釘:只換終點不換起點 → ①照樣擋到(起點沒有同一條也算新寫)——所以另釘 ②:event_commit 換成跟條件無關的提交要漏。
    """
    print("t_drift_exam_probe_mode")
    import json as _j, subprocess as sp
    root = _dr_repo()
    _nh_node(root, "Pay", summary="FLOW:a", body="REVISIT:2099-12-31 有啟動程式時補測試")
    _nh_commit(root, "base")
    _nh_file(root, "src/other.py", "x = 1\n")
    _nh_commit(root, "無關")
    unrelated = _na_head(root)
    _nh_file(root, "src/runner.py", "def main():\n    pass\n")
    _nh_commit(root, "加啟動程式")
    ev = _na_head(root)
    exam = [{"id": "B", "exam_event": "probe", "note": "Systems/Pay.md", "line": 18, "text": "REVISIT:2099-12-31 有啟動程式時補測試"},
            {"id": "N", "exam_event": "probe", "note": "Systems/Pay.md", "line": 18, "text": "REVISIT:2099-12-31 有啟動程式時補測試"},
            {"id": "X", "exam_event": "probe", "note": "Systems/Pay.md", "line": 18, "text": "x"}]
    rw = "REVISIT:[when-file:src/runner.py][by:2099-12-31] 有啟動程式了補測試"
    probes = [{"id": "B", "rewrite": rw, "event_commit": ev}, {"id": "N", "rewrite": rw, "event_commit": unrelated}]
    (root / "exam.json").write_text(_j.dumps(exam, ensure_ascii=False), encoding="utf-8")
    (root / "probes.json").write_text(_j.dumps(probes, ensure_ascii=False), encoding="utf-8")
    r = sp.run([sys.executable, GRAPHCTL, "drift", "exam", str(root / "exam.json"), "--repo", str(root),
                "--probes", str(root / "probes.json"), "--json"], capture_output=True, text=True)
    try:
        res = {x["id"]: x["result"] for x in _j.loads(r.stdout)["rows"]}
    except (ValueError, KeyError):
        res = {}
    check("①事件提交讓條件成立:擋到", res.get("B") == "擋到", r.stdout + r.stderr)
    check("②跟條件無關的提交:漏(不是每次都擋)", res.get("N") == "漏", str(res))
    check("③改寫檔沒有這一題:略過", str(res.get("X", "")).startswith("略過"), str(res))


def t_drift_code_review_yi_r1_regressions():
    """乙代碼審 r1 折入的回歸釘(存量漂移防線,條件式回頭條件)。每條 check 名後面括號是對應的發現。

    翻紅釘:corpus 只收有副檔名的 → A1、C1 紅;Python 定義改回逐行正則 → A3 紅;parse 不正規化路徑 → A4、C4 紅;
    status 不看讀不讀得出 → A5 紅;帶路徑仍讀整批 → A6 紅;工作目錄模式改回讀 index → B1 紅;
    status 放在列樹之後 → B3 紅;diff 不帶 --text → C2 紅;scan 的樹清單不記住 → C6 紅;
    code_shape 不排 governance/ → C7 紅;set 第③項不看舊狀態 → D1 紅;E5 改回只剝單反引號 → D2 紅;
    other 區不對淨差異 → D3 紅;改寫檔不驗文法 → D4 紅。
    """
    print("t_drift_code_review_yi_r1_regressions")
    import contextlib, io, json as _j, time as _time, unicodedata as _ud, subprocess as sp
    m = _load_lumos_inproc()
    V = "docs/kg-knowledge"
    by = "[by:2099-12-31]"
    # ── A 在某一版上判條件 ──
    root = _nh_repo()
    _nh_file(root, "scripts/tool", "#!/usr/bin/env python3\ndef cmd_old():\n    pass\n")
    _nh_file(root, "src/doc.py", 'DOC = """\ndef launch():\n    pass\n"""\n\n\ndef helper():\n'
                                 '    """範例:\n    def ghost():\n        pass\n    """\n')
    _nh_file(root, "src/café.py", "x = 1\n")
    _nh_file(root, "src/plain.py", "def only_here():\n    pass\n")
    _nh_file(root, "tests/test_a.py", "def test_ok():\n    pass\n")
    _nh_file(root, "tests/test_b.py", "def test_other():\n    pass\n")
    _nh_node(root, "P_計劃", typ="project", folder="Projects", resp=None, status="doing", summary="KEY:p")
    _nh_commit(root, "tree")
    tip = _na_head(root)
    tenv = m._drift_tree_env(root, tip, V)
    tr = m._drift_probe_tree(root, tip)

    def one(k, v, t=tr, env=tenv):
        return m._drift_probe_one(t, env, k, v)
    got = (one("symbol", "scripts/tool::cmd_old"), one("symbol", "cmd_old"))
    check("A1 沒副檔名、#! 開頭的 Python 檔:帶路徑與不帶路徑的 symbol 都找得到(正確性 F1)", got == (True, True), str(got))
    got = (one("test", "src/plain.py::only_here"), one("symbol", "tests/test_a.py::test_ok"))
    check("A2 帶路徑就讀那支檔,不看它算不算測試檔(正確性 F1 第 4 點)", got == (True, True), str(got))
    got = (one("symbol", "launch"), one("symbol", "ghost"), one("symbol", "helper"), one("symbol", "DOC"))
    check("A3 字串與 docstring 裡的 def 不算定義,真的定義照認(外家 F1、架構 F5)", got == (False, False, True, True), str(got))
    conds = [m._probe_parse(f"[when-file:{p}]{by}")["conds"][0] for p in ("./src/plain.py", _ud.normalize("NFD", "src/café.py"))]
    got = [one(k, v) for k, v in conds]
    check("A4 ./ 開頭與 NFD 寫法的路徑解析時就正規化、照認(外家 F3、邊界 F1、正確性 F7)",
          conds[0] == ("file", "src/plain.py") and got == [True, True], str(conds) + str(got))
    uenv = m.Env.from_texts(root / V, {}, unreadable=["Projects/Q.md"])
    check("A5 status 指到讀不出的筆記:判不了,不是不成立(外家 F2)", one("status", "Projects/Q=done", env=uenv) is None, "")
    sizes, orig_cat = [], m._nodehome_cat_blobs
    m._nodehome_cat_blobs = lambda r, specs, **k: (sizes.append(len(specs)), orig_cat(r, specs, **k))[1]
    try:
        r6 = m._drift_probe_one(m._drift_probe_tree(root, tip), tenv, "test", "tests/test_a.py::test_ok")
    finally:
        m._nodehome_cat_blobs = orig_cat
    check("A6 帶路徑的條件只讀那一支檔(併發 F2)", r6 is True and sizes == [1], str(sizes))
    check("A7 預算用完就不列樹、判不了(併發 F1)", m._drift_probe_tree(root, tip, deadline=_time.monotonic() - 1) is None, "")
    # ── B scan ──
    _nh_file(root, "src/untracked.py", "y = 1\n")
    (root / "src/plain.py").unlink()
    try:
        td = m._drift_probe_tree(root, "disk")
        got = (m._drift_probe_one(td, None, "file", "src/untracked.py"), m._drift_probe_one(td, None, "file", "src/plain.py"))
    finally:
        _nh_git(root, "checkout", "--", "src/plain.py")
        (root / "src/untracked.py").unlink()
    check("B1 工作目錄模式看磁碟:沒追蹤的檔算在、刪掉還沒 stage 的算不在(外家 F5)", got == (True, False), str(got))
    vault = root / V
    _nh_node(root, "Q", body=f"REVISIT:[when-symbol:Config::load]{by} 型別::方法寫法\n"
                             f"REVISIT:[when-file:src/zzz.py]{by} 還沒成立")
    r = run(vault, "drift", "scan", "--json", "--budget", "5")
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {"problems": [], "findings": []}
    check("B2 scan 收 --budget(外家 F6)", r.returncode == 0, r.stdout + r.stderr)
    whys = " ".join(x["why"] for x in d["problems"])
    check("B4 symbol 路徑那段不像檔案路徑(型別::方法)列成問題(正確性 F7)", "Config" in whys and "不像" in whys, whys)
    pr_tx = m.env_text(m.Env(vault), "Systems/Q.md")
    _f, probs = m._drift_probe_scan(m.Env.from_texts(vault, {"Systems/Q.md": pr_tx}), None,
                                    deadline=_time.monotonic() - 1)
    check("B5 scan 預算用完:條件列成判不了(超過預算)(外家 F6)", any("預算" in p[3] for p in probs), str(probs))
    v = mkvault()
    (v / "Issues").mkdir()
    write(v, "Projects/P_計劃.md", "type: project\nstatus: doing", body="# P\n")
    write(v, "Issues/I.md", "type: issue\nstatus: open", body=f"# I\nREVISIT:[when-status:Projects/P_計劃=doing|done]{by} 開工了\n")
    r = run(v, "drift", "scan", "--json")
    try:
        d = _j.loads(r.stdout)
    except ValueError:
        d = {"problems": [], "findings": []}
    got = ([f["kind"] for f in d["findings"]], [x["why"] for x in d["problems"]])
    check("B3 不是 git 專案:純 status 條件照判、不列判不了(正確性 F5)", got == (["probe"], []), str(got))
    # ── C check ──
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "scripts/tool", "#!/usr/bin/env python3\ndef cmd_old():\n    pass\n")
    _nh_file(root, ".gitattributes", "src/gen.py -diff\n")
    _nh_file(root, "src/gen.py", "x = 1\n")
    _nh_node(root, "Pay", summary="FLOW:a",
             body=f"REVISIT:[when-symbol:scripts/tool::cmd_new]{by} 帶路徑的\nREVISIT:[when-symbol:cmd_extra]{by} 不帶路徑的\n"
                  f"REVISIT:[when-file:./src/runner.py]{by} 點斜線開頭的\nREVISIT:[when-symbol:Bar]{by} 標了負差異的")
    _nh_commit(root, "base")
    b0 = _na_head(root)
    _nh_file(root, "scripts/tool", "#!/usr/bin/env python3\ndef cmd_old():\n    pass\n\n\ndef cmd_new():\n    pass\n\n\n"
                                   "def cmd_extra():\n    pass\n")
    _nh_file(root, "src/runner.py", "def main():\n    pass\n")
    _nh_commit(root, "事件")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("C1 沒副檔名的 Python 檔新增定義:帶路徑與不帶路徑的都擋(正確性 F1)",
          rc == 1 and "帶路徑的" in out and "不帶路徑的" in out and "標了負差異的" not in out, out)
    check("C3 條件式的要處理不印預告句的修法,給 --kind probe 的表態指令(正確性 F3)",
          "預告句" not in out and "--kind probe" in out, out)
    check("C4 ./ 開頭的路徑:候選與判定都對得上、擋(外家 F3)", "點斜線開頭的" in out, out)
    tip = _na_head(root)
    # 只改標了 -diff 的那支檔(沒有檔被新增或刪除,候選只能靠新增行裡找得到名稱)
    _nh_file(root, "src/gen.py", "x = 1\n\n\nclass Bar:\n    pass\n")
    _nh_commit(root, "只改負差異檔")
    rc, out = _dr(root, "check", "--diff", f"{tip}..HEAD")
    check("C2 程式檔標了 -diff 屬性:照樣看得到新增行、擋(正確性 F2)", rc == 1 and "標了負差異的" in out, out)
    calls, orig_git, orig_ns = [], m._nodehome_git, m._ns_git
    m._nodehome_git = lambda r, *a, **k: (calls.append(a), orig_git(r, *a, **k))[1]
    m._ns_git = lambda r, *a, **k: (calls.append(a), orig_ns(r, *a, **k))[1]
    try:
        tenv = m._drift_tree_env(root, tip, V)
        calls.clear()
        m._drift_probe_check(root, b0, tip, V, tenv, deadline=_time.monotonic() + 60)
        probe_calls = list(calls)
        calls.clear()
        m._drift_check_core(root, b0, tip, V, deadline=_time.monotonic() + 60)
        core_calls = list(calls)
    finally:
        m._nodehome_git, m._ns_git = orig_git, orig_ns
    ns = [a for a in probe_calls if "--name-status" in a]
    check("C5 乙的範圍改動只算一次 name-status(改名對照不另起 git)(圖譜一致 F1、架構 F4)", len(ns) == 1, str(ns))
    lt = [a[-1] for a in core_calls if a and a[0] == "ls-tree"]
    check("C6 一次 check 裡同一棵樹只列一次(併發 F1)", len(lt) == len(set(lt)), str(lt))
    b1 = _na_head(root)
    _nh_file(root, "governance/eval/x.py", "def z():\n    pass\n")
    _nh_commit(root, "治理資料夾的工具")
    ch = m._drift_probe_changes(root, b1, _na_head(root))
    check("C7 governance/ 底下新增程式檔不算程式檔形狀改變(圖譜一致 F4)", ch is not None and ch["code_shape"] is False, str(ch))
    # ── D 其他 ──
    v = mkvault()
    (v / "Issues").mkdir()
    write(v, "Projects/P_計劃.md", "type: project\nstatus: doing", body="# P\n")
    write(v, "Issues/I.md", "type: issue\nstatus: open", body=f"# I\nREVISIT:[when-status:Projects/P_計劃=doing|done]{by} 開工了\n")
    r = run(v, "set", "Projects/P_計劃", "status", "done")
    check("D1 收尾前條件就已成立:不說成「因這次收尾成立」(正確性 F4、外家 F9)", "因這次收尾成立" not in r.stdout, r.stdout)
    v = mkvault()
    write(v, "Systems/A.md", "type: system\nstatus: doing",
          body="# A\n``REVISIT:[when-file:x.py][by:2020-01-01] 雙反引號範例``\n")
    r = run(v, "doctor")
    check("D2 E5 跟另外兩層一樣把雙反引號當範例(正確性 F6、外家 F8)", "雙反引號範例" not in r.stdout, r.stdout[-600:])
    root = _nh_repo()
    ln = f"REVISIT:[when-file:x.py]{by} 同一句"
    _nh_node(root, "A", extra="valid_under: |-\n  " + ln)
    _nh_commit(root, "base")
    base = _na_head(root)
    _nh_node(root, "A", extra="valid_under: |-\n  " + ln, body=ln)
    _nh_commit(root, "正文新寫同一句")
    tip = _na_head(root)
    res = m._notelines_new(root, False, base, tip, V, reader=m._nodehome_reader(root, tip), mark="x", keep_other=True)
    regs = [reg for _p, _t, rows in (res[0] if res else []) for _n, _l, reg in rows]
    check("D3 推送範圍:開頭欄位裡同一句的舊行不算新行(外家 F4)", "other" not in regs and "body" in regs, str(regs))
    root = _dr_repo()
    (root / "p.json").write_text(_j.dumps([{"id": "A", "rewrite": "REVISIT:[when-file:a.py] 沒期限", "event_commit": "HEAD"}]),
                                 encoding="utf-8")
    (root / "e.json").write_text(_j.dumps([{"id": "A", "exam_event": "probe", "note": "Systems/Pay.md", "line": 1, "text": "x"}]),
                                 encoding="utf-8")
    r = sp.run([sys.executable, GRAPHCTL, "drift", "exam", str(root / "e.json"), "--repo", str(root),
                "--probes", str(root / "p.json")], capture_output=True, text=True)
    check("D4 改寫檔的條件式不合文法(沒帶期限):擋下 rc2(外家 F7、正確性 F8)",
          r.returncode == 2 and "期限" in r.stderr, r.stdout + r.stderr)
    real = m._drift_exam_load_probes(str(Path(GRAPHCTL).resolve().parent.parent / "governance/eval/drift-exam/rtb-2026-09-28-probes.json"))
    check("D5 正式改寫檔每一題都合文法(外家 F7)", isinstance(real, dict) and len(real) == 5, str(real)[:200])


def t_drift_code_review_yi_r2_regressions():
    """乙代碼審 r2 折入的回歸釘(存量漂移防線,條件式回頭條件修正差異)。每條 check 名後面括號是對應的發現。

    翻紅釘:ast 只接 SyntaxError/ValueError → A1 紅;候選改回只看新增行 → B1、B2 紅;單一檔讀不到當成不成立 → C1 紅;
    筆記讀不到當不存在 → C2 紅;不換 NFD 重讀 → C3 紅;反斜線不驗 → D1 紅;讀檔不去 BOM → E1、E2 紅;
    工作目錄讀檔不看預算 → F1 紅;帶路徑的條件逐支讀 → F2 紅;提示把種類接成 c1|probe → G1 紅;
    重放拿改完的圖譜算第③項 → G2 紅;--budget 收 inf → G3 紅;淨差異一律先算 → G4 紅;v1.2 當成檔案路徑 → G5 紅。
    """
    print("t_drift_code_review_yi_r2_regressions")
    import contextlib, io, json as _j, time as _time, unicodedata as _ud, subprocess as sp
    m = _load_lumos_inproc()
    V = "docs/kg-knowledge"
    by = "[by:2099-12-31]"
    bom = "﻿"
    # ── A 解析不了的大檔不讓整支當掉 ──
    deep = "# cmd_new 只在註解\n" + "-" * 200000 + "1\n"
    try:
        got = m._drift_py_names(deep)
        ok = True
    except (MemoryError, RecursionError) as ex:       # noqa: F841
        ok, got = False, repr(ex)
    check("A1 巢狀太深解析不了:退回逐行比對,不丟例外(邊界 F1)", ok and got is None, str(got)[:80])
    # ── B 判定放寬之後,候選篩選要跟上 ──
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "src/api.py", "X = 1\n'''\ndef new_api():\n    return 1\n'''\n")
    _nh_file(root, "bin/tool", "def max_x():\n    pass\n")
    _nh_node(root, "Pay", summary="FLOW:a",
             body=f"REVISIT:[when-symbol:new_api]{by} 刪掉三引號才出現的\nREVISIT:[when-symbol:max_x]{by} 加了井號驚嘆號才算的")
    _nh_commit(root, "base")
    b0 = _na_head(root)
    _nh_file(root, "src/api.py", "X = 1\ndef new_api():\n    return 1\n")
    _nh_commit(root, "只刪三引號")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("B1 只刪掉包住定義的三引號:條件翻成立,擋(正確性 F1)", rc == 1 and "刪掉三引號才出現的" in out, out)
    b1 = _na_head(root)
    _nh_file(root, "bin/tool", "#!/usr/bin/env python3\ndef max_x():\n    pass\n")
    _nh_commit(root, "只加井號驚嘆號")
    rc, out = _dr(root, "check", "--diff", f"{b1}..HEAD")
    check("B2 沒副檔名的檔只加上 #!:條件翻成立,擋(正確性 F1)", rc == 1 and "加了井號驚嘆號才算的" in out, out)
    # ── C 讀不到的算判不了 ──
    tip = _na_head(root)
    tr = m._drift_probe_tree(root, tip)
    orig_cat = m._nodehome_cat_blobs
    m._nodehome_cat_blobs = lambda r, specs, **k: [None] * len(specs)
    try:
        c1 = m._drift_probe_one(tr, None, "symbol", "src/api.py::new_api")
        tenv_bad = m._drift_tree_env(root, tip, V)
    finally:
        m._nodehome_cat_blobs = orig_cat
    check("C1 樹上有這支檔、讀出來卻是空的:判不了,不是不成立(外家 F1)", c1 is None, repr(c1))
    n = tenv_bad.notes.get("Systems/Pay.md") if tenv_bad is not None else None
    check("C2 筆記讀出來是空的:建成讀不出的筆記,不當成不存在(外家 F1 第 2 點)",
          n is not None and m._note_unreadable(n), str(tenv_bad and sorted(tenv_bad.notes))[:200])
    nfd = _ud.normalize("NFD", "src/café.py")
    r = sp.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input="def cafe_fn():\n    pass\n",
               capture_output=True, text=True)
    blob = r.stdout.strip()
    sp.run(["git", "-C", str(root), "-c", "core.precomposeunicode=false", "update-index", "--add", "--cacheinfo",
            f"100644,{blob},{nfd}"], capture_output=True)
    sp.run(["git", "-C", str(root), "-c", "core.precomposeunicode=false", "commit", "-qm", "NFD 檔名", "--no-verify"],
           capture_output=True)
    ls = _nh_git(root, "ls-tree", "-r", "--name-only", "-z", "HEAD").stdout
    stored_nfd = nfd in ls.split("\0")
    tr = m._drift_probe_tree(root, _na_head(root))
    c3 = m._drift_probe_one(tr, None, "symbol", "src/café.py::cafe_fn")
    check("C3 以 NFD 存進 git 的檔名:換寫法重讀、判得到(外家 F1 第 2 點)", stored_nfd and c3 is True,
          f"stored_nfd={stored_nfd} got={c3!r}")
    # ── D 反斜線 ..
    errs = [m._probe_parse(f"[when-{v}]{by}")["errs"] for v in ("file:..\\x.py", "symbol:..\\a.py::f", "file:a/..")]
    check("D1 反斜線寫的 ..、收成 . 的路徑:算寫錯(正確性 F2、邊界 F3)", all(errs), str(errs))
    # ── E BOM ──
    root = _nh_repo()
    _nh_file(root, "src/b.py", bom + 'def real_b():\n    """範例:\n    def ghost_b():\n        pass\n    """\n')
    (root / "scripts").mkdir(exist_ok=True)
    (root / "scripts/runner").write_bytes((bom + "#!/usr/bin/env python3\ndef cmd_bom():\n    pass\n").encode("utf-8"))
    _nh_commit(root, "bom")
    tip = _na_head(root)
    tr = m._drift_probe_tree(root, tip)
    got = (m._drift_probe_one(tr, None, "symbol", "real_b"), m._drift_probe_one(tr, None, "symbol", "ghost_b"))
    check("E1 帶 BOM 的 Python 檔照 ast 判:docstring 範例不算(正確性 F4)", got == (True, False), str(got))
    check("E2 帶 BOM 的 #! 腳本進語料:不帶路徑照找得到(邊界 F2)",
          m._drift_probe_one(tr, None, "symbol", "cmd_bom") is True, "")
    # ── F 預算與讀檔次數 ──
    td = m._drift_probe_tree(root, "disk", deadline=_time.monotonic() + 60)
    td.deadline = _time.monotonic() - 1
    check("F1 工作目錄模式讀檔也看預算:用完就判不了(併發 F1)", m._drift_probe_one(td, None, "symbol", "real_b") is None, "")
    for i in range(4):
        _nh_file(root, f"src/f{i}.py", f"def s{i}():\n    pass\n")
    _nh_node(root, "Q", body="\n".join(f"REVISIT:[when-symbol:src/f{i}.py::s{i}]{by} 第 {i} 支" for i in range(4)))
    _nh_commit(root, "四支")
    tip = _na_head(root)
    tenv = m._drift_tree_env(root, tip, V)
    calls = []
    m._nodehome_cat_blobs = lambda r, specs, **k: (calls.append(len(specs)), orig_cat(r, specs, **k))[1]
    try:
        found, _pr = m._drift_probe_scan(tenv, m._drift_probe_tree(root, tip))
    finally:
        m._nodehome_cat_blobs = orig_cat
    check("F2 帶路徑的條件一批讀完,不是一支檔開一次 git(併發 F2)",
          len([f for f in found if f["path"] == "Systems/Q.md"]) == 4 and calls == [4], str(calls))
    # ── G 其他 ──
    err = io.StringIO()
    orig_ev = m._gate_event_or_warn
    m._gate_event_or_warn = lambda *a, **k: None
    try:
        with contextlib.redirect_stderr(err):
            m._drift_report_must(root, "warn", [{"kind": "c1", "path": "Verification/G.md", "line": 3, "text": "x", "why": "y"},
                                               {"kind": "probe", "path": "Systems/Q.md", "line": 5, "text": "z", "why": "w"}], [], [])
    finally:
        m._gate_event_or_warn = orig_ev
    e = err.getvalue()
    check("G1 兩種發現都有:表態指令一種一行,不印成 c1|probe(正確性 F5、圖譜一致 F1、外家 F3)",
          "c1|probe" not in e and "--kind c1 " in e and "--kind probe " in e, e)
    root = _nh_repo()
    _nh_node(root, "P", typ="project", folder="Projects", resp=None, status="doing", summary="KEY:p")
    _nh_node(root, "N", typ="issue", folder="Issues", resp=None, status="open", summary="KEY:n",
             body=f"REVISIT:[when-status:Projects/P=done]{by} P 收尾了就結案")
    _nh_commit(root, "c")
    fu = m._drift_exam_replay(root, _na_head(root), V, ["Projects/P"])
    check("G2 考試重放跟 lumos set 一樣列第③項(正確性 F3)", isinstance(fu, set) and "Issues/N.md" in fu, str(fu))
    vault = root / V
    rcs = [run(vault, "drift", "scan", "--budget", b).returncode for b in ("inf", "nan")]
    check("G3 --budget 收到 inf、nan:擋下 rc2,不丟例外(外家 F2)", rcs == [2, 2], str(rcs))
    base = _na_head(root)
    _nh_node(root, "N", typ="issue", folder="Issues", resp=None, status="open", summary="KEY:n",
             body=f"REVISIT:[when-status:Projects/P=done]{by} P 收尾了就結案\n新的一句")
    _nh_commit(root, "只改正文")
    _nh_node(root, "N", typ="issue", folder="Issues", resp=None, status="open", summary="KEY:n",
             body=f"REVISIT:[when-status:Projects/P=done]{by} P 收尾了就結案\n新的一句\n再一句")
    _nh_commit(root, "再改正文")      # 兩個提交:逐提交那幾次 diff 的參數才不會跟淨差異撞在一起
    tip = _na_head(root)
    net_calls, orig_diff = [], m._ns_diff
    m._ns_diff = lambda r, *a, **k: (net_calls.append(a) if a[:2] == (base, tip) else None, orig_diff(r, *a, **k))[1]
    try:
        m._notelines_new(root, False, base, tip, V, reader=m._nodehome_reader(root, tip), mark="x", keep_other=True)
    finally:
        m._ns_diff = orig_diff
    check("G4 開頭欄位其他欄沒有新行時,不多算一次淨差異(併發 F3)", net_calls == [], str(net_calls))
    fake = type("T", (), {"files": set()})()
    got = (m._drift_probe_path_warn("symbol", "v1.2::x", fake), m._drift_probe_path_warn("symbol", "src/new.py::main", fake),
           m._drift_probe_path_warn("symbol", "Makefile::build", fake) or "")
    check("G5 v1.2::x 列成不像檔案路徑、還沒建的 src/new.py 不列、Makefile 提示可能是還沒建的根目錄檔(邊界 F4)",
          got[0] is not None and got[1] is None and "還沒建" in got[2], str(got))


def t_drift_code_review_yi_r3_regressions():
    """乙代碼審 r3 折入的回歸釘(存量漂移防線,條件式回頭條件第二次修正差異)。每條 check 名後面括號是對應的發現。

    翻紅釘:讀檔改回「版本:路徑」→ A1、A2、A3 紅;判不了不點名檔 → A4 紅;候選迴圈不看預算 → B1 紅;
    名稱改回對全文跑正則 → B2 紅;候選遇到判不了就停 → B3 紅;拿掉接 MemoryError/RecursionError → C1 紅(3.12 以前的事先量測
    已隨工具最低版本改 3.14 刪掉,C1 改驗 3.14 上的極端輸入);
    版面改變不算形狀改變 → D1 紅;反斜線不先轉斜線 → D2 紅;check 拿存下的值重驗 → D3 紅;--budget 不設上限 → E1 紅;
    副檔名規則改回字母數字 → E2 紅;候選判不了不記 → F1 紅;語料有讀不出的檔當成不成立 → F2 紅。
    """
    print("t_drift_code_review_yi_r3_regressions")
    import subprocess as sp, time as _time
    m = _load_lumos_inproc()
    V = "docs/kg-knowledge"
    by = "[by:2099-12-31]"

    def _add_raw(root, raw_path, content):
        """用 git 原樣路徑存一支檔(不經檔案系統,檔名寫法不被改)。"""
        blob = sp.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=content,
                      capture_output=True, text=True).stdout.strip()
        sp.run(["git", "-C", str(root), "-c", "core.precomposeunicode=false", "update-index", "--add", "--cacheinfo",
                f"100644,{blob},{raw_path}"], capture_output=True)

    # ── A 用內容編號讀:檔名寫法怪的照讀得到 ──
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    compat = "src/豈文.py"                                   # 相容表意字,NFC 與 NFD 都會把它換掉
    mixed = "café/café.py"                             # 資料夾組合字、檔名分解字
    _add_raw(root, compat, "def compat_fn():\n    pass\n")
    _add_raw(root, mixed, "def mixed_fn():\n    pass\n")
    _add_raw(root, "src/a\nb.py", "def nl_fn():\n    pass\n")
    sp.run(["git", "-C", str(root), "commit", "-qm", "怪檔名", "--no-verify"], capture_output=True)
    b0 = _na_head(root)
    tr = m._drift_probe_tree(root, b0)
    got = (tr.one("symbol", "compat_fn"), tr.one("symbol", m.nfc(mixed) + "::mixed_fn"), tr.one("symbol", "nl_fn"),
           tr.one("symbol", "not_yet_written"))
    check("A1 相容表意字檔名的檔:讀得到,不帶路徑的條件照判(正確性 F1)", got[0] is True and got[3] is False, str(got))
    check("A2 資料夾與檔名寫法混用:帶路徑的條件讀得到(正確性 F1)", got[1] is True, str(got))
    check("A3 檔名含換行的檔:不讓整批讀取失敗(邊界 F2)", got[2] is True, str(got))
    _nh_node(root, "Pay", summary="FLOW:a", body=f"REVISIT:[when-symbol:not_yet_written]{by} 等它出現")
    _nh_commit(root, "新寫一條還沒成立的")
    rc, out = _dr(root, "check", "--diff", f"{b0}..HEAD")
    check("A1 有怪檔名的專案:新寫還沒成立的條件不擋(正確性 F1)", rc == 0 and "判不了" not in out, out)
    tb = m._drift_probe_tree(root, b0)
    tb._text["src/壞.py"] = None
    note = m._drift_bad_note(m._drift_row_unread([("symbol", "anything")], (), (tb,)))
    check("A4 判不了時點名讀不出的檔(正確性 F1 第 4 點)", "src/壞.py" in note, note)
    # ── B 候選迴圈 ──
    pr = m._probe_parse(f"[when-symbol:foo]{by}")
    lines = [("Systems/Pay.md", i, "x", pr) for i in range(1, 6)]
    ch = {"renames": {}, "touched": set(), "code_shape": False, "code_touched": ["a.py"]}
    todo, unk = m._drift_probe_candidates(lines, ch, V + "/", None, None, None, lambda: True)
    check("B1 預算用完:每一行都記成超過預算,不再往下篩(併發 F1)",
          todo == [] and len(unk) == 5 and all("超過預算" in u for u in unk), str(unk))
    names = m._DriftNames(["x_1 " * 1500000])
    t0 = _time.monotonic()
    hits = [m._drift_probe_cond_candidate("symbol", f"missing_{i}", ch, V + "/", None, lambda _t: names) for i in range(300)]
    el = _time.monotonic() - t0
    check("B2 名稱查識別字集合:300 條不在 6MB 全文裡的名稱 1 秒內判完(併發 F1)", el < 1 and not any(hits), f"{el:.2f}s")
    E = type("E", (), {"resolve": lambda s, x: "Projects/P.md"})
    ch2 = {"touched": {"x.txt"}, "code_shape": False, "code_touched": ["bad.py"]}
    got = m._drift_probe_is_candidate([("symbol", "foo"), ("file", "x.txt")], ch2, V + "/", E(), lambda _t: None)
    check("B3 一條判不了、另一條確定受影響:算候選(外家 F2)", got is True, repr(got))
    # ── C 極深的程式:3.14 的解析器丟接得住的例外,退回正則(工具最低版本改 3.14 後,原本 3.9 會 SIGSEGV 的事先量測已刪)──
    deep = "# foo\n" + "-" * 300000 + "1\n"
    elifs = "if a:\n    pass\n" + "elif a:\n    pass\n" * 170000
    flat = "".join(f"def f{i}():\n    return {i}\n" for i in range(12000))
    c1 = (m._drift_py_names(deep), m._drift_py_names(elifs))
    got = m._drift_py_names(flat)
    check("C1 極長的一行、極長的 elif 鏈:不崩潰、回 None 退回正則;一般大檔照解析(外家 F1、r4 正確性 F1)",
          c1 == (None, None) and got is not None and "f11999" in got[0], f"{c1} {None if got is None else len(got[0])}")
    # ── D 版面、路徑 ──
    root = _dr_repo(cfg={"drift_check": {"gate": "block"}})
    _nh_file(root, "Foo/Main.SWIFT", "x\n")
    _nh_file(root, "FooTests/Helper.swift", "func makeFixture() {}\n")
    _nh_node(root, "Pay", summary="FLOW:a", body=f"REVISIT:[when-symbol:makeFixture]{by} 輔助函式變成正式程式")
    _nh_commit(root, "base")
    b1 = _na_head(root)
    _nh_git(root, "rm", "-q", "Foo/Main.SWIFT")
    _nh_commit(root, "只刪一支不算程式檔的檔")
    rc, out = _dr(root, "check", "--diff", f"{b1}..HEAD")
    check("D1 刪一支檔讓別的檔從測試檔變程式檔:條件翻成立,擋(正確性 F2)", rc == 1 and "輔助函式變成正式程式" in out, out)
    got = [m._probe_parse(f"[when-{v}]{by}") for v in ("file:a\\..\\x.py", "file:..\\x.py", "file:a/../x.py", "file:src\\a.py")]
    check("D2 反斜線寫的 .. 段一律算寫錯,正常的反斜線路徑照收(正確性 F3)",
          [g["bad"] for g in got] == [True, True, True, False] and got[3]["conds"] == [("file", "src/a.py")], str(got))
    b2 = _na_head(root)
    _add_raw(root, "a\\..\\x.py", "x\n")                    # 樹上真的有一支檔就叫 a\..\x.py
    sp.run(["git", "-C", str(root), "commit", "-qm", "反斜線檔名", "--no-verify"], capture_output=True)
    bad_pr = m._probe_parse(f"[when-file:a\\..\\x.py]{by}")
    tenv = type("T", (), {})()
    tenv.notes = {"Systems/Pay.md": None}
    orig = m.env_text, m._probe_lines
    m.env_text = lambda e, p: "tip" if e is tenv else "base"
    m._probe_lines = lambda t: ([(3, "REVISIT", bad_pr)], []) if t == "tip" else ([], [])
    try:
        res = m._drift_probe_check(root, b2, _na_head(root), V, tenv)
    finally:
        m.env_text, m._probe_lines = orig
    check("D3 寫錯的條件不評估:check 看解析的旗標,不拿存下的原文重驗(正確性 F3)",
          bad_pr["bad"] and res == ([], [], []), str(res))
    # ── E 參數與提示 ──
    vault = root / V
    r = run(vault, "drift", "scan", "--at", "HEAD", "--budget", "1e10")
    check("E1 --budget 超過一天:擋下 rc2,不溢位(邊界 F1)", r.returncode == 2, (r.stdout + r.stderr)[-200:])
    fake = type("T", (), {"files": set()})()
    got = {v: m._drift_probe_path_warn("symbol", v, fake) is not None
           for v in ("app.Config::load", "plugin.c++::load", "script.R::f", "v1.2::x", "src/new.py::main")}
    check("E2 像不像檔名:app.Config、v1.2 列;.c++、.R、還沒建的 src/new.py 不列(邊界 F3、外家 F4)",
          got == {"app.Config::load": True, "plugin.c++::load": False, "script.R::f": False, "v1.2::x": True,
                  "src/new.py::main": False}, str(got))
    # ── F 兩條判不了的路有測試守著 ──
    stub = type("S", (), {"names_in": lambda s, paths, test: None, "bad_paths": lambda s: ["src/壞.py"],
                          "unread_for": lambda s, k, v: ["src/壞.py"]})()
    orig_old = m._drift_probe_old
    m._drift_probe_old = lambda *a, **k: True
    try:
        todo, unk = m._drift_probe_candidates([("Systems/Pay.md", 7, "x", m._probe_parse(f"[when-symbol:foo]{by}"))],
                                             ch, V + "/", None, None, stub, lambda: False)
    finally:
        m._drift_probe_old = orig_old
    check("F1 候選判不了:記成判不了並點名那支檔,不當成不是候選(圖譜一致 F1)",
          todo == [] and len(unk) == 1 and "src/壞.py" in unk[0], str(unk))
    root = _nh_repo()
    _nh_file(root, "src/a.py", "def here():\n    pass\n")
    _nh_file(root, "src/b.py", "x = 1\n")
    _nh_commit(root, "c")
    tr = m._drift_probe_tree(root, _na_head(root))
    orig_cat = m._nodehome_cat_blobs
    m._nodehome_cat_blobs = lambda r, specs, **k: [None if i == 1 else orig_cat(r, [s], **k)[0] for i, s in enumerate(specs)]
    try:
        got = (tr.one("symbol", "here"), tr.one("symbol", "nothere"))
    finally:
        m._nodehome_cat_blobs = orig_cat
    check("F2 語料有一支讀不出:找到定義照成立,找不到算判不了(圖譜一致 F1)", got == (True, None), str(got))


def t_drift_code_review_yi_r4_regressions():
    """乙代碼審 r4(上限後的破例輪)查出的洞:SHA-256 repo 記不到內容編號、一支讀不出就把另一支的確定命中降成判不了、
    判不了時點名無關的檔、點名的檔名沒跳脫控制字元。3.9 崩潰那幾條隨最低版本改 3.14 整段拿掉(見 r3 回歸測試 C1)。
    翻紅釘:只認 40 碼 → A1 紅;有一支讀不出就回 None → B1 紅;點名整棵樹 → C1 紅;不跳脫 → D1 紅。"""
    print("t_drift_code_review_yi_r4_regressions")
    import subprocess as sp, tempfile as _tf, unicodedata as _ud
    m = _load_lumos_inproc()
    # ── A SHA-256 物件格式的 repo:用內容編號讀 NFD 檔名的程式檔 ──
    tmp = Path(_tf.mkdtemp(prefix="gctl-yi-r4-"))
    root = tmp / "r256"
    ok = sp.run(["git", "init", "-q", "--object-format=sha256", str(root)], capture_output=True).returncode == 0
    if ok:
        for kv in (("user.email", "t@t"), ("user.name", "t"), ("core.precomposeunicode", "false")):
            sp.run(["git", "-C", str(root), "config", *kv], capture_output=True)
        blob = sp.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=b"def cafe_fn():\n    pass\n",
                      capture_output=True).stdout.decode().strip()
        nfd = _ud.normalize("NFD", "src/café.py")
        sp.run(["git", "-C", str(root), "update-index", "--add", "--cacheinfo", f"100644,{blob},{nfd}"], capture_output=True)
        sp.run(["git", "-C", str(root), "commit", "-qm", "c"], capture_output=True)
        head = sp.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        m._DRIFT_LS_CACHE.clear()
        m._DRIFT_OID_CACHE.clear()
        t = m._drift_probe_tree(str(root), head, None)
        got = (t.one("symbol", "cafe_fn"), t.one("symbol", "src/café.py::cafe_fn")) if t else None
        check("A1 SHA-256 repo(64 碼提交編號)、git 裡存 NFD 檔名:帶路徑與不帶路徑的條件都判得出成立",
              len(head) == 64 and got == (True, True), f"{len(head)} {got}")
    else:
        print("  (沒驗到 A1:這台機器的 git 不支援 --object-format=sha256)")
    # ── B 一支讀不出、另一支確定命中 ──
    t = m._DriftProbeTree(".", "tip", {"good.py", "bad.py"}, ({}, {}))
    t._text = {"good.py": "def target():\n    pass\n", "bad.py": None}
    ch = {"touched": {"good.py", "bad.py"}, "renames": {}, "code_shape": False, "code_touched": ["good.py", "bad.py"]}
    names = lambda test: t.names_in(ch["code_touched"], test)  # noqa: E731
    hit = m._drift_probe_is_candidate([("symbol", "target")], ch, "docs/kg-knowledge/", None, names)
    miss = m._drift_probe_is_candidate([("symbol", "elsewhere")], ch, "docs/kg-knowledge/", None, names)
    check("B1 讀得出的那支找到名稱:算候選;找不到而有檔讀不出:判不了(不是不成立)", hit is True and miss is None,
          f"hit={hit} miss={miss}")
    # ── C 判不了只點名這一行碰到的 ──
    E = type("E", (), {"notes": {}, "resolve": lambda s, x: "Projects/壞.md"})
    env = E()
    env.notes = {"Projects/壞.md": object()}
    real = m._note_unreadable
    m._note_unreadable = lambda n: True
    try:
        st = m._drift_row_unread([("status", "[[Projects/壞]]=done")], (env,), (t,))
    finally:
        m._note_unreadable = real
    sym = m._drift_row_unread([("symbol", "other.py::f")], (), (t,))
    check("C1 status 判不了點名指到的那篇筆記、不點名無關的程式檔;帶路徑的只點名那一支",
          st == ["Projects/壞.md"] and sym == [], f"st={st} sym={sym}")
    # ── D 檔名裡的控制字元 ──
    note = m._drift_bad_note(["src/a\x1b[2Kb.py"])
    check("D1 點名的檔名先把控制字元換成空格才印", "\x1b" not in note and "src/a" in note, repr(note))


def t_drift_code_review_yi_r5_regressions():
    """乙代碼審 r5(上限後第二次破例輪)查出的洞:程式檔與測試檔的讀不出混在一起、帶標點的名稱每條掃全文耗光預算、
    SHA-256 repo 的空樹、印到終端的筆記路徑與原文沒跳脫。
    翻紅釘:names_in 不分類 → A1 紅;點名不分類 → A2 紅;帶標點的名稱不先查字詞 → B1 紅;空樹寫死 SHA-1 → C1 紅;
    印出不消毒 → D1 紅。"""
    print("t_drift_code_review_yi_r5_regressions")
    import io as _io, pathlib as _pl, subprocess as sp, tempfile as _tf, time as _time, types as _types
    m = _load_lumos_inproc()
    # ── A 程式檔與測試檔分開算 ──
    f = {"src/good.py", "tests/test_bad.py"}
    t = m._DriftProbeTree(".", "tip", f, m._nodehome_layout(sorted(f)))
    t._text = {"src/good.py": "def target(): pass\n", "tests/test_bad.py": None}
    ch = {"touched": set(f), "renames": {}, "code_shape": False, "code_touched": sorted(f)}
    cand = m._drift_probe_is_candidate([("symbol", "elsewhere")], ch, "docs/kg-knowledge/", None,
                                       lambda test: t.names_in(ch["code_touched"], test))
    check("A1 讀不出的是測試檔:symbol 條件的候選判定照常(不成立),跟正式判定一致(正確性 F1)",
          cand is False and t.one("symbol", "elsewhere") is False, f"cand={cand}")
    files = {"zz/a.py", *[f"tests/t{i}.py" for i in range(6)]}
    tree = m._DriftProbeTree(".", "tip", files, m._nodehome_layout(sorted(files)))
    tree._read = _types.MethodType(lambda self, paths: self._text.update({p: None for p in paths}) is None, tree)

    def note(cond):
        return "---\ntype: system\nstatus: doing\nsummary: x\n---\n" f"REVISIT:{cond}[by:2099-12-31] x\n"
    env = m.Env.from_texts(_pl.Path("/unused"), {"Systems/A.md": note("[when-test:missing]"),
                                                  "Systems/B.md": note("[when-symbol:missing]")})
    _found, probs = m._drift_probe_scan(env, tree)
    by = {p: w for p, _n, _t, w in probs}
    check("A2 前一行讀過的測試檔不混進這一行的點名:symbol 那行只點名讀不出的程式檔(外家 F3)",
          "zz/a.py" in by.get("Systems/B.md", "") and "tests/" not in by.get("Systems/B.md", "")
          and "tests/t0.py" in by.get("Systems/A.md", ""), str(by))
    # ── B 帶標點的名稱 ──
    names = m._DriftNames(["x_1 " * 1500000])
    t0 = _time.monotonic()
    hits = [names.has(f"missing-{i}") for i in range(850)]
    el = _time.monotonic() - t0
    check("B1 帶標點的名稱先查字詞:850 條不在 6MB 全文裡的名稱 1 秒內判完(外家 F2)", el < 1 and not any(hits), f"{el:.2f}s")
    check("B1 字詞都在時照樣對全文確認(整字)", m._DriftNames(["call foo-bar(x)"]).has("foo-bar")
          and not m._DriftNames(["foo bar"]).has("foo-bar"), "")
    # ── C SHA-256 repo 的空樹 ──
    root = Path(_tf.mkdtemp(prefix="gctl-yi-r5-")) / "r"
    if sp.run(["git", "init", "-q", "--object-format=sha256", str(root)], capture_output=True).returncode == 0:
        (root / "a.py").write_text("x = 1\n", encoding="utf-8")
        sp.run(["git", "-C", str(root), "add", "a.py"], capture_output=True)
        sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "c"], capture_output=True)
        head = sp.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        m._DRIFT_EMPTY_TREE.clear()
        et = m._drift_empty_tree(str(root))
        chg = m._drift_probe_changes(str(root), None, head)
        check("C1 SHA-256 repo 沒有起點(首推):用這個 repo 的空樹算改動,不是 SHA-1 那個(外家 F1、正確性 F4)",
              len(et) == 64 and chg is not None and "a.py" in chg["touched"], f"{et} {chg}")
    else:
        print("  (沒驗到 C1:這台機器的 git 不支援 --object-format=sha256)")
    # ── D 印出消毒 ──
    buf = _io.StringIO()
    m._drift_print_findings([{"kind": "probe", "path": "Systems/a\x1b[2K.md", "line": 3, "text": "REVISIT:\x1b]0;x\x07",
                              "why": "因為\x1b[31m"}], buf)
    check("D1 筆記路徑、原文、說明印到終端前換掉控制字元(資安 F1)", "\x1b" not in buf.getvalue() and "\x07" not in buf.getvalue(),
          repr(buf.getvalue()))
