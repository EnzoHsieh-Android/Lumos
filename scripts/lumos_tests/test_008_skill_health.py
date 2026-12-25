# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_008_skill_health:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_settle_gate():
    """settle 收斂閘([S1] 結清式收斂_計劃):清單全結清∧G1∧G3;rc2 互斥/前置群;
    貶值三態(missed/空 auditor/懸空輪)fail-closed;條目 spec_sha 過期 rc1;壞行 rc2 全檔。"""
    import hashlib
    import json as _j
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-settle-"))
    vault = root / "docs" / "kg"
    (vault / "MOC").mkdir(parents=True)
    (vault / "MOC" / "i.md").write_bytes("---\ntype: moc\n---\n# i\n".encode("utf-8"))
    log = root / "docs" / ".canary-log.jsonl"
    spec = root / "spec.md"
    spec.write_text("# spec\n", encoding="utf-8")
    sha = hashlib.sha256(spec.read_bytes()).hexdigest()
    lst = root / "settle.json"

    def rec(kind, auditor="sonnet", result=None):
        d = {"ts": "t", "kind": kind, "token": "x", "loop": "S"}
        if auditor is not None:
            d["auditor"] = auditor
        if result:
            d["reviewed_sha256"] = result
            d["result_sha256"] = result
        with open(log, "a", encoding="utf-8") as f:
            f.write(_j.dumps(d) + "\n")

    def wl(entries):
        lst.write_text(_j.dumps({"entries": entries}), encoding="utf-8")

    def e(eid, kind, status, rnd=None, esha=None):
        d = {"id": eid, "kind": kind, "claim": "c", "status": status, "spec_sha": esha or sha}
        if rnd is not None:
            d["verified_in_round"] = rnd
        return d

    G = ["loop", "status", "S", "--settle", str(lst), "--gate", "--spec", str(spec), "--repo", str(root)]
    try:
        r = run(vault, "loop", "status", "S", "--settle", str(lst), "--gate", "--spec", str(spec), "--panel")
        check("settle×panel rc2", r.returncode == 2, r.stderr)
        r = run(vault, "loop", "status", "S", "--settle", str(lst), "--gate", "--spec", str(spec), "--light")
        check("settle×light rc2", r.returncode == 2, r.stderr)
        r = run(vault, "loop", "status", "S", "--settle", str(lst), "--gate", "--spec", str(spec), "--need", "2")
        check("settle×顯式 need rc2", r.returncode == 2, r.stderr)
        r = run(vault, "loop", "status", "S", "--settle", str(lst), "--gate", "--spec", str(spec), "--min-seats", "1")
        check("settle×min-seats rc2", r.returncode == 2, r.stderr)
        r = run(vault, "loop", "status", "S", "--settle", str(lst), "--spec", str(spec))
        check("settle 無 --gate rc2", r.returncode == 2, r.stderr)
        r = run(vault, "loop", "status", "S", "--settle", str(lst), "--gate")
        check("settle 無 --spec rc2", r.returncode == 2, r.stderr)
        r = run(vault, *G)
        check("清單檔不存在 rc2", r.returncode == 2, r.stderr)
        lst.write_text("{bad", encoding="utf-8")
        r = run(vault, *G)
        check("清單壞 JSON rc2", r.returncode == 2, r.stderr)
        wl([])
        r = run(vault, *G)
        check("零條目 rc2(vacuous pass 拒收)", r.returncode == 2, r.stderr)
        wl([e("1", "semantic", "llm-ok")])
        r = run(vault, *G)
        check("llm-ok 缺 verified_in_round rc2", r.returncode == 2, r.stderr)
        rec("caught", result=sha)                        # r1(caught,有 auditor)
        wl([e("1", "mech", "mech-ok"), e("2", "semantic", "llm-ok", rnd=1)])
        r = run(vault, *G)
        check("全結清+G1+G3(語意直跳 llm-ok 合法) → rc0", r.returncode == 0 and "SETTLE GATE PASS" in r.stdout,
              r.stdout + r.stderr)
        wl([e("1", "semantic", "mech-ok")])
        r = run(vault, *G)
        check("語意條停 mech-ok(終態規則) → rc1", r.returncode == 1, r.stdout)
        wl([e("1", "mech", "mech-ok"), e("2", "mech", "unverified")])
        r = run(vault, *G)
        check("任一 unverified → rc1", r.returncode == 1, r.stdout)
        rec("missed", result=sha)                        # r2(missed)
        wl([e("1", "semantic", "llm-ok", rnd=2)])
        r = run(vault, *G)
        check("missed 輪 llm-ok 貶值 → rc1", r.returncode == 1, r.stdout)
        rec("caught", auditor=None, result=sha)          # r3(caught 但空 auditor)
        wl([e("1", "semantic", "llm-ok", rnd=3)])
        r = run(vault, *G)
        check("caught 無 auditor 視同 missed 貶值 → rc1", r.returncode == 1, r.stdout)
        wl([e("1", "semantic", "llm-ok", rnd=99)])
        r = run(vault, *G)
        check("懸空輪 fail-closed → rc1", r.returncode == 1, r.stdout)
        wl([e("1", "mech", "mech-ok", esha="0" * 64)])
        r = run(vault, *G)
        check("條目 spec_sha 過期 → rc1", r.returncode == 1, r.stdout)
        spec.write_text("# spec v2\n", encoding="utf-8")     # off-fold 改版:末筆 result 停在舊 sha
        sha2 = hashlib.sha256(spec.read_bytes()).hexdigest()
        wl([e("1", "mech", "mech-ok", esha=sha2)])
        r = run(vault, *G)
        check("G3 末筆 result≠現檔 → rc1", r.returncode == 1, r.stdout)
        r = run(vault, "loop", "status", "S2", "--settle", str(lst), "--gate", "--spec", str(spec),
                "--repo", str(root))
        check("零 record → G3 fail rc1", r.returncode == 1, r.stdout)
        with open(log, "a", encoding="utf-8") as f:
            f.write("{broken\n")
        r = run(vault, *G)
        check("log 壞行 → rc2 fail-closed(全檔半徑)", r.returncode == 2, r.stderr)
        r = run(vault, "loop", "status", "S")
        check("迴歸:不帶 --settle legacy 容忍壞行(行為不變)", r.returncode in (0, 1), r.stderr)
    finally:
        shutil.rmtree(root)
    print("  ✓ t_settle_gate")


def t_loop_status():
    import json as _j
    import shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-loop-"))
    vault = root / "docs" / "kg"
    (vault / "MOC").mkdir(parents=True)
    (vault / "MOC" / "i.md").write_bytes("---\ntype: moc\n---\n# i\n".encode("utf-8"))
    log = root / "docs" / ".canary-log.jsonl"
    n = [0]

    def rec(loop, kind, sev=None):
        n[0] += 1
        d = {"ts": "2026-06-19T10:00:00", "kind": kind, "auditor": "sonnet",
             "token": f"t{n[0]}", "note": ""}
        if loop:
            d["loop"] = loop
        if sev:
            d["severity"] = sev
        with open(log, "a", encoding="utf-8") as f:
            f.write(_j.dumps(d) + "\n")

    try:
        r = run(vault, "loop", "status", "L")
        check("loop status: 無記錄 → exit 1", r.returncode == 1, r.stdout + r.stderr)
        rec("L", "caught", "clean"); rec("L", "caught", "minor")
        r = run(vault, "loop", "status", "L")
        check("loop status: 連2輪 caught+clean/minor → CONVERGED exit0",
              r.returncode == 0 and "CONVERGED" in r.stdout, r.stdout)
        rec("L", "caught", "major")
        r = run(vault, "loop", "status", "L")
        check("loop status: 最後一輪 major → 未收斂 exit1", r.returncode == 1, r.stdout)
        rec("L", "caught", "clean"); rec("L", "caught", "clean")
        r = run(vault, "loop", "status", "L")
        check("loop status: tail-K 滑動,髒輪滑出 → CONVERGED", r.returncode == 0, r.stdout)
        rec("M", "caught", "clean"); rec("M", "missed"); rec("M", "caught", "clean")
        r = run(vault, "loop", "status", "M")
        check("loop status: missed 在 tail-2 → 未收斂", r.returncode == 1, r.stdout)
        rec("N", "caught"); rec("N", "caught")
        r = run(vault, "loop", "status", "N")
        check("loop status: 缺 severity → 未收斂", r.returncode == 1, r.stdout)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_check_k():
    # Check K: ★COMBO★ 鐵則只綁 1 個 [test:] → 軟提醒補組合(warn_soft,不擋)
    v = mkvault()
    write(v, "Systems/Thin.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 不可超賣 ★COMBO★ [test:OverbookHappy]",
          body="# Thin\n")
    r = run(v, "doctor")
    check("Check K: ★COMBO★ 綁 1 標記 → 提醒補組合", "happy-path" in r.stdout, r.stdout)

    # 綁 2 個 [test:] 標記 → 不提醒
    v2 = mkvault()
    write(v2, "Systems/Two.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 不可超賣 ★COMBO★ [test:Happy] [test:Combo]",
          body="# Two\n")
    check("Check K: ★COMBO★ 綁 2 標記 → 不提醒", "happy-path" not in run(v2, "doctor").stdout)

    # 無 ★COMBO★ → 不提醒
    v3 = mkvault()
    write(v3, "Systems/NoCombo.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 不可超賣 [test:Happy]",
          body="# NoCombo\n")
    check("Check K: 無 ★COMBO★ → 不提醒", "happy-path" not in run(v3, "doctor").stdout)

    # F1: [test:a,b] 單逗號標記算 1 個 → 仍提醒(免繞過)
    v4 = mkvault()
    write(v4, "Systems/Comma.md",
          "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 不可超賣 ★COMBO★ [test:HappyA,HappyB]",
          body="# Comma\n")
    check("Check K F1: [test:a,b] 算 1 標記 → 仍提醒(免逗號繞過)", "happy-path" in run(v4, "doctor").stdout)


def _mk_git_vault():
    """temp git repo + docs/kg vault(子目錄)+ 一個初始 commit。回 (root, vault)。"""
    import subprocess
    root = Path(tempfile.mkdtemp(prefix="gctl-h-"))
    for cmd in (["git", "init", "-q"], ["git", "config", "user.email", "t@t.t"],
                ["git", "config", "user.name", "t"]):
        subprocess.run(cmd, cwd=root, capture_output=True)
    vault = root / "docs" / "kg"
    (vault / "MOC").mkdir(parents=True)
    (vault / "MOC" / "i.md").write_bytes("---\ntype: moc\n---\n# i\n".encode("utf-8"))
    subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=root, capture_output=True)
    return root, vault


def t_check_h_irreversible_hint():
    import subprocess
    HEAD = "疑似碰到做了就回不去的操作"  # warn_soft head 的特徵詞

    # 1. smoke:staged 含 prod requests.post → 提示
    root, vault = _mk_git_vault()
    (root / "charge.py").write_bytes('requests.post("https://prod.api.com/charge")\n'.encode("utf-8"))
    subprocess.run(["git", "add", "charge.py"], cwd=root, capture_output=True)
    r = run(vault, "doctor", "--ci")
    check("Check H smoke: staged prod requests.post → 提示", HEAD in r.stdout, r.stdout)

    # 2. filter-test-file:test_ 檔含 sendmail → 不報
    root, vault = _mk_git_vault()
    (root / "test_email.py").write_bytes('sendmail("to@prod")\n'.encode("utf-8"))
    subprocess.run(["git", "add", "test_email.py"], cwd=root, capture_output=True)
    r = run(vault, "doctor", "--ci")
    check("Check H filter test-file: test_ 檔不報", HEAD not in r.stdout, r.stdout)

    # 3. filter-comment:純注解行 → 不報
    root, vault = _mk_git_vault()
    (root / "x.py").write_bytes('# sendgrid.send(...)\n'.encode("utf-8"))
    subprocess.run(["git", "add", "x.py"], cwd=root, capture_output=True)
    r = run(vault, "doctor", "--ci")
    check("Check H filter comment: 純注解不報", HEAD not in r.stdout, r.stdout)

    # 4. config-file:.yaml 含 prod.stripe → 報(SKIP_EXT 不排 .yaml)
    root, vault = _mk_git_vault()
    (root / "config.yaml").write_bytes('endpoint: https://prod.stripe.com\n'.encode("utf-8"))
    subprocess.run(["git", "add", "config.yaml"], cwd=root, capture_output=True)
    r = run(vault, "doctor", "--ci")
    check("Check H config: .yaml prod → 報", HEAD in r.stdout, r.stdout)

    # 5. no-ci:--strict(無 --ci)→ 印互動略過語、不掃
    root, vault = _mk_git_vault()
    (root / "charge.py").write_bytes('requests.post("https://prod.api.com")\n'.encode("utf-8"))
    subprocess.run(["git", "add", "charge.py"], cwd=root, capture_output=True)
    r = run(vault, "doctor", "--strict")
    check("Check H no-ci: 互動模式略過", "互動模式略過" in r.stdout, r.stdout)

    # 6. non-git:普通 vault(非 git repo)→ 靜默無疑似、不崩
    v = mkvault()
    r = run(v, "doctor", "--ci")
    check("Check H non-git: 不崩 + 無疑似", HEAD not in r.stdout, r.stdout)

    # 7. initial-commit:只有初始 commit、無新 staged → HEAD~1 rc≠0 → 無疑似
    root, vault = _mk_git_vault()
    r = run(vault, "doctor", "--ci")
    check("Check H initial-commit: 無 parent diff → 無疑似", HEAD not in r.stdout, r.stdout)


def t_merge_settings_dedupe():
    import subprocess, json, os
    tmp = Path(tempfile.mkdtemp(prefix="gctl-settings-"))
    fake_home = tmp
    settings = fake_home / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    # 既有:舊裸路徑格式
    settings.write_text(json.dumps({"hooks": {"Stop": [
        {"hooks": [{"type": "command", "command": "${HOME}/.claude/hooks/check-graph-sync.py", "timeout": 10}]}
    ]}}), encoding="utf-8")
    env = dict(os.environ, HOME=str(fake_home), USERPROFILE=str(fake_home))
    merge = str(Path(GRAPHCTL).resolve().parent / "merge-claude-settings.py")
    subprocess.run([sys.executable, merge], env=env, capture_output=True, text=True)
    data = json.loads(settings.read_text(encoding="utf-8"))
    stop = data["hooks"]["Stop"]
    cmds = [h["command"] for e in stop for h in e["hooks"] if "check-graph-sync" in h["command"]]
    check("merge: check-graph-sync 同 hook 只一筆(去重遷移)", len(cmds) == 1, f"got {len(cmds)}: {cmds}")


def t_precommit_lints_staged_graph_nodes():
    """體檢 #6(2026-08-21):`lumos lint` 從未被任何 hook/CI 呼叫——它的每條規則全靠人記得跑。
    pre-commit 對 staged 的圖譜 .md 跑 lint,rc≠0 擋;乾淨節點放行。"""
    import subprocess, os, shutil
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-commit"
    def run_case(body):
        root = Path(tempfile.mkdtemp(prefix="gctl-pclint-"))
        subprocess.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
        (root / "scripts").mkdir(); shutil.copy(GRAPHCTL, root / "scripts" / "lumos")
        # 這支只驗格式檢查那道;每支檔有家(2026-09-11)另有自己的測試,這裡關掉免得兩道混在一起判
        (root / ".lumos").mkdir(); (root / ".lumos" / "config.json").write_text('{"node_home": {"gate": "off"}}', encoding="utf-8")
        kg = root / "docs" / "x-knowledge"; (kg / "Systems").mkdir(parents=True)
        (kg / "Systems" / "S.md").write_text(body, encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
        r = subprocess.run(["bash", str(hook)], cwd=str(root), capture_output=True, text=True,
                           env=dict(os.environ, GIT_DIR=str(root / ".git")))
        shutil.rmtree(root, ignore_errors=True); return r
    # 壞節點:多 wikilink 寫成單字串(鐵則 2,lint 硬擋)
    bad = "---\ntype: system\nstatus: doing\nverified_by: \"[[Verification/a]] [[Verification/b]]\"\n---\n# S\n"
    r = run_case(bad)
    check("pre-commit lint: 壞節點擋下(rc1)", r.returncode == 1, f"rc={r.returncode}\n{r.stdout}\n{r.stderr}")
    check("pre-commit lint: 訊息指名 lint", "lint" in (r.stdout + r.stderr), r.stderr[-300:])
    good = "---\ntype: system\nstatus: doing\nsummary: |-\n  KEY:test\n---\n# S\n"
    r = run_case(good)
    check("pre-commit lint: 乾淨節點放行(rc0)", r.returncode == 0, f"rc={r.returncode}\n{r.stderr[-300:]}")
    # ★同檔名不同資料夾(code-loop r1 s1 抓到):壞的 staged、好的已存在 → 必須 lint 到 staged 那個★
    root = Path(tempfile.mkdtemp(prefix="gctl-pclint-dup-"))
    subprocess.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    (root / "scripts").mkdir(); shutil.copy(GRAPHCTL, root / "scripts" / "lumos")
    kg = root / "docs" / "x-knowledge"; (kg / "Systems").mkdir(parents=True); (kg / "Issues").mkdir()
    (kg / "Issues" / "dup.md").write_text("---\ntype: issue\nstatus: open\naliases: []\nsummary: |-\n  KEY:ok\n---\n# dup\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base"], capture_output=True)
    (kg / "Systems" / "dup.md").write_text(bad, encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    r = subprocess.run(["bash", str(hook)], cwd=str(root), capture_output=True, text=True, env=dict(os.environ, GIT_DIR=str(root / ".git")))
    shutil.rmtree(root, ignore_errors=True)
    check("pre-commit lint: 同檔名不同夾仍 lint 到 staged 的壞節點(rc1)", r.returncode == 1, f"rc={r.returncode}\n{r.stderr[-300:]}")


def t_precommit_sync_nudge_names_missing_pinned_nodes():
    """圖譜同步覆蓋(2026-08-22,Enzo:「偶有沒能同步完全」):Gate 3 只看「有沒有任何一篇圖譜檔 staged」,
    動錯篇也過。過關前點名「改到的 code 的家卻沒動」的篇;只提醒不擋。
    2026-09-11 起點名改由每支檔有家照家算(原本以反引號為種子,會把人推回大雜燴節點;Projects/每支檔有家_計劃 [S15]),
    所以 fixture 的 Pay 要在 about_code 宣告它管 app/pay.py——宣告過的家才會被點名。"""
    import subprocess, os, shutil
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "pre-commit"
    root = Path(tempfile.mkdtemp(prefix="gctl-sync-"))
    subprocess.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    (root / "scripts").mkdir(); shutil.copy(GRAPHCTL, root / "scripts" / "lumos")
    (root / "app").mkdir(); (root / "app" / "pay.py").write_text("def charge():\n    return 1\n", encoding="utf-8")
    kg = root / "docs" / "x-knowledge"; (kg / "Systems").mkdir(parents=True); (kg / "Issues").mkdir()
    # 跟 app/pay.py 直接相關、帶合約的功能筆記
    (kg / "Systems" / "Pay.md").write_text(
        "---\ntype: system\nstatus: doing\nabout_code:\n  - app/pay.py\nsummary: |-\n  FLOW:charge\n  KEY:★INVARIANT★ 金額不得為負 [test:t_charge] [audit:x/2026-08-22]\n  DEP:`app/pay.py`\n---\n# Pay\n主邏輯在 `app/pay.py`。\n", encoding="utf-8")
    (kg / "Issues" / "Other.md").write_text("---\ntype: issue\nstatus: open\naliases: []\nsummary: |-\n  KEY:無關\n---\n# Other\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base"], capture_output=True)
    # 改 code + 只動一篇無關的筆記 → Gate 3 放行,但要點名 Systems/Pay
    (root / "app" / "pay.py").write_text("def charge(x):\n    return x\n", encoding="utf-8")
    (kg / "Issues" / "Other.md").write_text("---\ntype: issue\nstatus: open\naliases: []\nsummary: |-\n  KEY:無關改一下\n---\n# Other\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    r = subprocess.run(["bash", str(hook)], cwd=str(root), capture_output=True, text=True, env=dict(os.environ, GIT_DIR=str(root / ".git")))
    out = r.stdout + r.stderr
    check("sync nudge: 動錯篇仍放行(rc0,只提醒)", r.returncode == 0, f"rc={r.returncode}\n{out[-400:]}")
    check("★sync nudge: 點名直接相關卻沒動的 Systems/Pay★", "Systems/Pay" in out and "沒動" in out, out[-800:])
    # 補動 Systems/Pay → 不再點名
    (kg / "Systems" / "Pay.md").write_text((kg / "Systems" / "Pay.md").read_text(encoding="utf-8") + "\n改了。\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    r = subprocess.run(["bash", str(hook)], cwd=str(root), capture_output=True, text=True, env=dict(os.environ, GIT_DIR=str(root / ".git")))
    check("sync nudge: 動對篇就不點名", "Systems/Pay" not in (r.stdout + r.stderr), (r.stdout + r.stderr)[-400:])
    shutil.rmtree(root, ignore_errors=True)
    print("  ✓ t_precommit_sync_nudge_names_missing_pinned_nodes")


def t_doctor_soft_sections_truncate_by_default():
    """體檢 #10(2026-08-21):doctor 每次印幾十行軟提醒([P]19 行/[Y]6 行…全是歷史或自指噪音),
    重要的硬提醒被淹沒、Claude 一整天沒讀過一條。預設每個軟段最多列 3 條+「另 N 條(--verbose)」;
    `--verbose` 全列;`--ci` 視同 verbose(CI 日誌要完整)。硬檢查(warn)不受影響。"""
    v = mkvault()
    # Check S(軟):5 個 system 節點皆無 self_audit → 5 條軟提醒
    for i in range(5):
        write(v, f"Systems/S{i}.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:x", body=f"# S{i}\n")
    plain = run(v, "doctor").stdout
    verbose = run(v, "doctor", "--verbose").stdout
    ci = run(v, "doctor", "--ci").stdout
    sect = lambda out: out[out.index("[S]"):out.index("[E1]")] if "[S]" in out and "[E1]" in out else out
    n_plain, n_verbose, n_ci = (sect(o).count("• Systems/S") for o in (plain, verbose, ci))
    check("doctor quiet: 預設軟段最多 3 條", n_plain == 3, f"{n_plain}\n{sect(plain)}")
    check("doctor quiet: 預設印「另 2 條」提示含 --verbose", "另 2 條" in sect(plain) and "--verbose" in sect(plain), sect(plain))
    check("doctor quiet: --verbose 全列 5 條", n_verbose == 5, f"{n_verbose}")
    check("doctor quiet: --ci 視同 verbose 全列", n_ci == 5, f"{n_ci}")


def t_command_index_complete():
    """指令索引不漏(Projects/指令索引與情境測試_計劃 2026-08-22):
    skills/lumos-project-notes/commands/*.md 必須提到 argparse 裡的每個頂層子指令,
    以及 loop/canary/guard/testmap/anchor/cochange/code-loop/rel-cascade 的每個二層子指令。
    新加指令忘了寫「什麼時候用」→ 這條紅。"""
    import re as _re
    import subprocess as _sp
    root = Path(__file__).resolve().parent.parent
    cmd_dir = root / "skills" / "lumos-project-notes" / "commands"
    check("索引目錄存在且有總目錄", (cmd_dir / "INDEX.md").exists(), str(cmd_dir))
    corpus = "\n".join(p.read_text(encoding="utf-8") for p in sorted(cmd_dir.glob("*.md")))
    # ★指令清單的真值走共用那一份★(2026-09-07 r1 架構席):本檔以前有兩套取法
    # (子行程剖 --help / 直接讀 parser),兩套會各自漂移。現在都走 _lumos_parser_tree()。
    tree = _lumos_parser_tree()
    def subs(*prefix):
        return _lumos_subcommands(tree, tuple(prefix))
    top = subs()
    check("argparse 頂層子指令可列舉", len(top) >= 60, str(len(top)))
    missing = [c for c in top if f"lumos {c}" not in corpus]
    check("★每個頂層子指令都在索引裡有「什麼時候用」★", not missing, f"缺: {missing}")
    missing2 = []
    for parent in ("loop", "canary", "guard", "testmap", "anchor", "cochange", "code-loop", "rel-cascade"):
        for sc in subs(parent):
            if f"{parent} {sc}" not in corpus and f"`{sc}`" not in corpus:
                missing2.append(f"{parent} {sc}")
    check("★二層子指令也都有歸位★", not missing2, f"缺: {missing2}")
    idx = (cmd_dir / "INDEX.md").read_text(encoding="utf-8")
    check("總目錄控制在 4.5k 字元內(分塊的意義)", len(idx) <= 4500, str(len(idx)))
    subs_files = sorted(cmd_dir.glob("[0-9]*.md"))   # 編號子檔(01- 到 10- 以後);只看 0* 會漏掉 10- 起的子檔
    check("★前置★ 編號子檔掃得到 10 開頭的", any(p.name.startswith("10-") for p in subs_files), str([p.name for p in subs_files]))
    for p in subs_files:
        check(f"子檔 {p.name} 在總目錄被指到", p.name in idx, p.name)
    print("  ✓ t_command_index_complete")


_LUMOS_PARSER_TREE_CACHE = {}


def _lumos_parser_tree():
    """★這個檔案裡「lumos 有哪些指令、哪些旗標」的唯一真值來源★。

    回傳 {(指令,子指令,…): 那一層的 argparse parser 物件}(空 tuple = 頂層)。
    旗標用 `_parser_flags()` 取、給人看的說明用 `parser.format_help()` 取,
    所以「列指令」「列旗標」「讀說明文字」三種需求都走這一份。

    為什麼不各自跑 `lumos <指令> --help` 再剖字串:那是 96 次子行程、約 18 秒,
    而且剖的是給人看的排版——排版一改,守衛跟著壞。這裡直接拿 parser 物件,
    0.04 秒、拿到的是真結構。

    ★為什麼是「唯一」而不是「又一種」★(2026-09-07 代碼審 r1 架構席判 blocking):
    第一版只有新守衛用這條路,舊的兩支測試還在跑子行程剖字串——同一個檔案裡
    兩套真值來源,以後各自漂移,而漂移正是這批改動自己點名要防的病。
    折入的做法是把舊那兩支也接過來,不是替新的辯護。
    """
    import argparse as _ap
    import importlib.machinery as _mach
    import importlib.util as _iu
    from unittest import mock as _mock
    if "tree" in _LUMOS_PARSER_TREE_CACHE:
        return _LUMOS_PARSER_TREE_CACHE["tree"]
    _loader = _mach.SourceFileLoader("_lumos_for_tree", GRAPHCTL)
    _spec = _iu.spec_from_loader("_lumos_for_tree", _loader)
    _mod = _iu.module_from_spec(_spec)
    _loader.exec_module(_mod)

    class _Grab(Exception):
        def __init__(self, parser):
            self.parser = parser

    def _fake(self, *a, **k):
        raise _Grab(self)

    top = None
    # patch.object 是本檔通篇的猴子補丁寫法(2026-09-07 r1 架構席 minor);
    # 直接對 stdlib 類別賦值再手動還原是這個檔案裡唯一的一處異類,已改掉。
    with _mock.patch.object(_ap.ArgumentParser, "parse_args", _fake):
        try:
            _mod.main()
        except _Grab as g:
            top = g.parser
    if top is None:
        raise AssertionError("攔不到 lumos 的 parser——main() 的結構改了?")

    def _walk(parser, prefix=()):
        for act in parser._actions:
            if isinstance(act, _ap._SubParsersAction):
                for name, sub in act.choices.items():
                    for item in _walk(sub, prefix + (name,)):
                        yield item
        yield prefix, parser

    tree = dict(_walk(top))
    _LUMOS_PARSER_TREE_CACHE["tree"] = tree
    return tree


def _parser_flags(parser):
    """一個 parser 這一層認得的旗標(含 -h/--help)。"""
    flags = set()
    for act in parser._actions:
        for opt in act.option_strings:
            flags.add(opt)
    return flags


def _lumos_subcommands(tree, prefix=()):
    """prefix 底下的直接子指令名(取代「跑 --help 剖 {a,b,c}」那套)。"""
    n = len(prefix)
    return sorted(k[n] for k in tree if len(k) == n + 1 and k[:n] == prefix)


# 這幾個名字出現在指令後面時,代表「lumos 那一段已經講完、換別的程式了」。
# 不切的話,`lumos impact --diff $(git merge-base --fork-point …)` 會把 --fork-point
# 當成 lumos 的旗標誤報。切窗是為了不製造假紅(#10 材料明寫的踩點)。
_NOT_LUMOS_PROGRAMS = {
    "git", "gh", "codex", "claude", "python3", "python", "bash", "sh", "sed", "grep",
    "awk", "curl", "sha256sum", "shasum", "wc", "cat", "ls", "cd", "xargs", "jq",
    "echo", "npm", "node", "pytest", "open", "mkdir", "cp", "mv", "rm", "tee",
}
# 這幾個字出現在同一行,代表那一行是在講「這東西已經沒了」,不是在教人用。
_RETIRED_WORDS = ("已退場", "退場", "已撤除", "撤除", "已移除", "不存在", "已拆")


def _doc_files_for_guards(root):
    """★兩條文件守衛掃哪些檔——同一份清單★(2026-09-07 r1 通才席判 blocking)。

    第一版兩條守衛各寫各的清單,結果:指令守衛漏掃 docs/methodology(那份剛好是
    這批親自改的),表格守衛漏掃 repo 根目錄(這批親自改的前置需求表就在那裡)。
    合成一份之後,以後加一個要顧的目錄只要改這裡。

    **刻意不含圖譜目錄 docs/*-knowledge/**:那裡的筆記本來就在記歷史,
    「當年有一支叫 X 的指令、後來撤了」是它該寫的東西,拿現況去驗它會整片假紅。
    圖譜的死引用另有專門的檢查(健檢的 Check P / Check Y)在管。
    """
    files = sorted(root.glob("skills/**/*.md"))
    files += sorted(root.glob("slim/skills/**/*.md"))
    files += sorted(root.glob("docs/methodology/**/*.md"))
    for name in ("README.md", "README.en.md", "ONBOARDING.md", "ARCHITECTURE.md",
                 "CLAUDE.md", "AGENTS.md", "SDD-vs-Lumos.md"):
        if (root / name).exists():
            files.append(root / name)
    return files


# 這幾個名字出現在指令後面時,代表「lumos 那一段已經講完、換別的程式了」。
# 不切的話,`lumos impact --diff $(git merge-base --fork-point …)` 會把 --fork-point
# 當成 lumos 的旗標誤報。切窗是為了不製造假紅(#10 材料明寫的踩點)。
_NOT_LUMOS_PROGRAMS = {
    "git", "gh", "codex", "claude", "python3", "python", "bash", "sh", "sed", "grep",
    "awk", "curl", "sha256sum", "shasum", "wc", "cat", "ls", "cd", "xargs", "jq",
    "echo", "npm", "node", "pytest", "open", "mkdir", "cp", "mv", "rm", "tee",
}
# 這幾個字出現在同一行,代表那一行是在講「這東西已經沒了」,不是在教人用。
_RETIRED_WORDS = ("已退場", "退場", "已撤除", "撤除", "已移除", "不存在", "已拆")


def t_windows_interpreter_pick_matches_slim():
    """★主線與精簡版挑 Windows 直譯器的判斷必須一致★(2026-09-07 代碼審 r1 架構席)。

    為什麼是兩份而不是一份:精簡版是獨立交付包,主線的 `scripts/lumos` 會被複製進
    消費端專案,那時 `slim/` 根本不在——import 必炸。所以照這個 repo 對 hook 那批的
    既有做法:**複製一份,再加一條測試盯著兩邊不准漂**。

    盯的是這支判斷真正會改的兩件事:候選的順序,還有兩個都找不到時退回什麼。
    """
    import re as _re
    _need_src("slim/install.py")
    root = Path(GRAPHCTL).resolve().parent.parent
    slim_all = (root / "slim" / "install.py").read_text(encoding="utf-8")
    # ★要從「函式定義」那裡切,不是從第一次出現函式名的地方★:第一次出現是別的
    # 說明段裡的引用,從那裡切出來的窗根本沒蓋到函式本體(第一版就這樣,退回值解析不到)。
    _i = slim_all.index("def _pick_windows_interpreter")
    slim = slim_all[_i:_i + 3000]
    main = (root / "scripts" / "lumos").read_text(encoding="utf-8")
    m1 = _re.search(r'for cand in \(([^)]*)\):\s*\n\s*if shutil\.which\(cand\):', slim)
    check("精簡版那支的候選順序解析得到", bool(m1), slim[:400])
    # 2026-09-29 最低 Python 改 3.14:主線多一個 py、而且要真的執行成功(商店替身找得到卻跑不起來);
    # 精簡版不拉下限(Projects/最低Python版本改3.14_計劃〈範圍〉),所以比的是「主線去掉開頭的 py 後跟精簡版一樣」。
    m = _load_lumos_inproc()
    main_names = tuple(c[0] for c in m._WIN_LAUNCHERS)
    check("主線的候選是 py、python3、python", main_names == ("py", "python3", "python"), str(main_names))
    if m1:
        slim_names = tuple(x.strip().strip("'\"") for x in m1.group(1).split(","))
        check("★主線去掉 py 之後跟精簡版的候選順序一樣★", main_names[1:] == slim_names, "slim=%s main=%s" % (slim_names, main_names))
        tail = _re.search(r'return "(\w+)"', slim)
        check("★兩邊「都找不到時退回什麼」一樣★", bool(tail) and tail.group(1) == "python"
              and 'return "python"' in main[main.index("def _pick_windows_launcher"):][:2000], "")
    m2 = True
    # ★get.ps1 也算第三份★(2026-09-07 代碼審 r1 通才席+外家席都判 blocking):
    # 它是 Windows 使用者的第一個入口,而它呼叫 lumos 那一行原本寫死 `python`——
    # 只有 python3.exe 的機器連 bootstrap 都進不去,而那正是同一批改動宣稱要救的機器。
    ps = _strip_comments((root / "get.ps1").read_text(encoding="utf-8"))
    m3 = _re.search(r"foreach \(\$cand in @\(([^)]*)\)\)", ps)
    check("get.ps1 有偵測直譯器的迴圈", bool(m3), ps[:300])
    if m3 and m2:
        got = tuple(x.strip().strip("'\"") for x in m3.group(1).split(","))
        check("★get.ps1 的候選順序跟主線一樣★", got == main_names, "ps=%s main=%s" % (got, main_names))
    bare = [ln for ln in ps.split("\n") if _re.search(r"(^|[^$\w])python\s+[\"$]", ln)]
    check("★get.ps1 不准直接叫 python(要用偵測到的那個)★", not bare, "還在寫死: %s" % bare[:3])
    print("  ✓ t_windows_interpreter_pick_matches_slim")


def t_version_single_source():
    """★版本號只有一個來源,CHANGELOG 要跟它一致★(2026-09-07 #7 對外發布線)。

    出身:`LUMOS_VERSION` 從誕生就是 v1.0,沒有 CHANGELOG、沒有 tag、沒有對外分支,
    所以「你在跑哪一版」這個問題結構上答不出來,而版本落後提醒也永遠不會響。
    這條守衛只保證一件小事但保證得死:**版本常數與變更紀錄的第一筆一致**。

    ★兩邊任一邊解析不到就算紅,不准跳過★(設計計劃 S1 明寫:守衛的尺自己也會漂)。
    格式刻意釘死,也刻意不留常駐的「未發布」區塊——那種區塊會永遠是最新一筆,
    害這條守衛每次日常推送都紅。
    """
    import re as _re
    _need_src("CHANGELOG.md", "RELEASING.md")
    root = Path(GRAPHCTL).resolve().parent.parent
    src = (root / "scripts" / "lumos").read_text(encoding="utf-8")
    m = _re.search(r'^LUMOS_VERSION = "(v\d+\.\d+)"', src, _re.M)
    check("版本常數解析得到(單一定義點)", bool(m), "找不到 LUMOS_VERSION 那一行")
    log = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    m2 = _re.search(r"^## (v\d+\.\d+) — (\d{4}-\d{2}-\d{2})$", log, _re.M)
    check("變更紀錄的標題格式解析得到", bool(m2), log[:200])
    if m and m2:
        check("★版本常數與變更紀錄第一筆一致★", m.group(1) == m2.group(1),
              "常數 %s vs 變更紀錄 %s" % (m.group(1), m2.group(1)))
    check("發版 checklist 存在(只驗存在,不假裝驗內容)", (root / "RELEASING.md").exists(), "RELEASING.md")
    print("  ✓ t_version_single_source")


def _strip_comments(text, marker="#"):
    """把整行註解拿掉——守衛要看的是「程式碼真的這樣做」,不是「註解裡提過這個字」。

    (2026-09-07 代碼審 r1 外家席:第一版只數字串出現次數,於是把真正的備援邏輯整段
    刪掉、只在註解裡留兩次 `git clone` 字樣,守衛照樣綠。)
    """
    out = []
    for line in text.split("\n"):
        st = line.strip()
        if st.startswith(marker):
            continue
        out.append(line)
    return "\n".join(out)


def t_release_channel_is_wired_everywhere():
    """★三個 clone 站與對外安裝網址,一律走對外線★(2026-09-07 #7)。

    出身:2026-07-30 使用者裁定「main 開發線 / release 對外線」,五週零落地——
    三個 clone 站與兩份 README 共七行安裝指令全指著 main 的當下 HEAD,
    等於陌生人 curl|bash 抓到的永遠是最新的半成品。

    ★`get.sh` 那一段是真的跑起來驗的★(代碼審 r1 外家席把「只數字串」判成 major):
    起一個只有預設分支、沒有 release 分支的本機假 repo,真的讓 get.sh 去 clone,
    看它①有沒有印出「退回預設分支」的提醒 ②有沒有真的把東西 clone 下來
    ③有沒有接著把工作交給 bootstrap。**這三件事一起成立才叫備援有接上。**

    誠實講剩下的限制:`get.ps1` 要有 PowerShell 才跑得起來,CI 上沒有,
    所以那一支仍是看程式碼形狀——但**先把整行註解拿掉再看**,
    堵掉「只在註解裡留字樣」那個繞法。`cmd_bootstrap` 同理(真跑它會動到機器層)。
    """
    import os as _os
    import subprocess as _sp
    import tempfile as _tf
    _need_src("get.sh", "get.ps1", "README.md")
    root = Path(GRAPHCTL).resolve().parent.parent
    sh = (root / "get.sh").read_text(encoding="utf-8")
    ps = _strip_comments((root / "get.ps1").read_text(encoding="utf-8"))
    py = _strip_comments((root / "scripts" / "lumos").read_text(encoding="utf-8"))
    check("另外兩個 clone 站(去掉註解之後)確實先試對外分支",
          "--branch" in ps and '"--branch"' in py, "ps=%s py=%s" % ("--branch" in ps, '"--branch"' in py))
    check("get.ps1(去掉註解之後)真的委派 bootstrap,不是只裝機器層",
          "bootstrap" in ps and "install --force" not in ps, ps[:200])
    # ★失敗要讓外層真的拿到非 0★(2026-09-07 代碼審 r1 架構席):精簡版那三支
    # 已經審過三輪的做法是「函式 return rc、頂層設 $global:LASTEXITCODE」,
    # 不是 throw——`irm | iex` 之下 throw 的退出碼沒被明確控制。這支要照同一套。
    check("★get.ps1 照精簡版那套回傳退出碼(不是 throw)★",
          "$global:LASTEXITCODE" in ps and "throw" not in ps,
          "global=%s throw=%s" % ("$global:LASTEXITCODE" in ps, "throw" in ps))
    check("bootstrap 內建 clone(去掉註解之後)有退回預設分支那條路",
          py.count('"git", "clone"') >= 1 and py.count('"git", "clone", "--branch"') >= 1, "看 cmd_bootstrap")
    stale = []
    for name in ("README.md", "README.en.md", "ONBOARDING.md"):
        txt = (root / name).read_text(encoding="utf-8")
        if "/Lumos/main/get." in txt:
            stale.append(name)
    check("★對外安裝網址不得再指開發線★", not stale, "還指著 main 的: %s" % stale)

    # ── get.sh:真的跑一次(來源是本機假 repo,沒有 release 分支)──────────────
    with _tf.TemporaryDirectory() as td:
        tdp = Path(td)
        src = tdp / "fake-lumos"
        (src / "scripts").mkdir(parents=True)
        # 假的 lumos:只把「我被叫到了」寫進檔案,不做任何真事
        (src / "scripts" / "lumos").write_text(
            "import sys, pathlib\n"
            "pathlib.Path(sys.argv[0]).parent.parent.joinpath('CALLED').write_text(' '.join(sys.argv[1:]))\n",
            encoding="utf-8")
        for cmd in (["git", "init", "-q"], ["git", "add", "-A"],
                    ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"]):
            _sp.run(cmd, cwd=str(src), capture_output=True)
        br = _sp.run(["git", "-C", str(src), "branch", "--list", "release"],
                     capture_output=True, text=True).stdout.strip()
        check("★前置★ 假來源真的沒有 release 分支(不然這段等於沒驗)", br == "", br)
        dest = tdp / "home" / "lumos"
        r = _sp.run(["bash", str(root / "get.sh")], capture_output=True, text=True,
                    env=dict(_os.environ, LUMOS_HOME=str(dest), LUMOS_URL=str(src),
                             HOME=str(tdp / "home")), timeout=120)
        out = r.stdout + r.stderr
        check("★備援★ 抓不到對外線時有講出來,不是靜默", "預設分支" in out, out[-400:])
        check("★備援★ 還是真的把東西 clone 下來了", (dest / "scripts" / "lumos").exists(), out[-400:])
        check("★備援★ 而且接著把工作交給 bootstrap", (dest / "CALLED").exists()
              and "bootstrap" in (dest / "CALLED").read_text(encoding="utf-8"), out[-400:])
    print("  ✓ t_release_channel_is_wired_everywhere")


def t_get_sh_survives_truncated_stream():
    """★get.sh 被 curl 串流到一半斷線時,不可以執行「已收到的那半段」★(2026-09-07 #7)。

    這支是拿 `curl … | bash` 跑的。bash 邊收邊執行,網路中途斷掉的話,
    它會把收到的那半段照樣跑完——裝到一半、沒有任何錯誤訊息。
    防法是把整段包進函式、最後一行才呼叫:檔案沒收完,那一行就不存在,什麼都不會跑。

    ★驗法是真的把檔案截斷再跑,不是讀原始碼找 main()★——
    第一版沙盤(把包裝拆掉)是靠「找不到 main() 字串」翻紅的,那等於根本沒驗到行為。
    現在改成:截一段前半,餵一個不認得的旗標,**沒包裝的話那段會印提醒、包了就一個字都沒有**。
    另外先斷言「那段提醒的程式碼確實落在截斷範圍內」,否則這條會空跑成假綠
    (連續第三次踩「沙盤沒翻紅是因為現場走不到」)。
    """
    import os as _os
    import subprocess as _sp
    import tempfile as _tf
    _need_src("get.sh")
    root = Path(GRAPHCTL).resolve().parent.parent
    sh = (root / "get.sh").read_text(encoding="utf-8")
    lines = sh.split("\n")
    # 截在「不認得的選項會印提醒」那行之後幾行、最後呼叫 main 之前:截斷點跟著內容走,不用固定比例
    # (2026-09-29 開頭多了找 python 的共用段,固定截 70% 就截不到那段提醒,這條前提斷言翻紅)
    at = next((i for i, ln in enumerate(lines) if "不認得" in ln), len(lines))
    half = "\n".join(lines[:at + 3])
    # ★先確認現場走得到★:被截下來的前半段裡,必須真的含有「會印東西」的那段碼,
    # 否則不管有沒有包裝都不會有輸出,這條測試就變成永遠綠的擺設;而且不能含最後那行呼叫,不然就不算截斷。
    check("截斷的前半段確實含有會產生輸出的程式碼", "不認得" in half, half[-200:])
    check("截斷的前半段不含最後呼叫 main 的那一行", not any(ln.startswith("main ") for ln in half.split("\n")), half[-200:])
    with _tf.TemporaryDirectory() as td:
        f = Path(td) / "half.sh"
        f.write_text(half, encoding="utf-8")
        env = dict(_os.environ, HOME=td, LUMOS_HOME=str(Path(td) / "nope"))
        r = _sp.run(["bash", str(f), "--zzz-unknown"], capture_output=True, text=True, env=env)
        # bash 對截斷的檔案會抱怨語法錯誤(收到一半的 if 沒有收尾)——那是它拒絕執行,
        # 不算「做了事」,所以只濾掉「bash 自己講的話」(開頭是那個暫存檔路徑的行),
        # ★其餘任何一個字都算它做了事★。
        # (2026-09-07 代碼審 r1 通才席判 major:第一版只認三個寫死的字串,
        #  於是往函式外插一行別的 echo,截斷後真的印出來了,守衛照樣綠。)
        leaked = [ln for ln in (r.stdout + r.stderr).split("\n")
                  if ln.strip() and not ln.startswith(str(f)) and "bash" not in ln.split(":")[0]]
        check("★截斷的半份一個字都不准印(印了就代表它做了事)★", not leaked,
              "半份居然跑到了:%s" % leaked[:5])
    print("  ✓ t_get_sh_survives_truncated_stream")


def t_windows_shim_does_not_hardcode_python():
    """★Windows 的 lumos.cmd 不得寫死 python★(2026-09-07 #7,借精簡版已審過的判斷)。

    出身:只有 python3.exe、沒有 python.exe 的 Windows 機器(某些官方安裝器 /
    商店版)上,安裝會用 python3 跑完並印「裝好了」,但 shim 裡寫死呼叫 python,
    之後每次打 lumos 都是「'python' 不是可執行的命令」——**裝完即壞**,
    而且要等使用者真的去用才發現。精簡版 2026-08 就修過同一個洞,主線一直沒跟上。

    這台不是 Windows,所以驗的是**程式邏輯**(偵測到什麼就寫什麼),
    不是 Windows 真機下 cmd.exe 對 .cmd 的解析行為。
    """
    import re as _re
    root = Path(GRAPHCTL).resolve().parent.parent
    src = (root / "scripts" / "lumos").read_text(encoding="utf-8")
    i = src.index('shim = bindir / "lumos.cmd"')
    seg = src[i:i + 900]
    j = src.index("def _pick_windows_launcher")
    pick = src[j:j + 2000]
    check("shim 的直譯器是安裝當下偵測來的,不是字面 python",
          "_pick_windows_launcher()" in seg and "which" in pick and '"-c", "pass"' in pick, seg[:300])
    check("寫進 shim 的是偵測結果那個變數", _re.search(r"\{py_cmd\}", seg) is not None, seg[:300])
    print("  ✓ t_windows_shim_does_not_hardcode_python")


def t_version_flag_answers_which_copy():
    """★lumos --version 印得出來,而且說清楚它只回答哪一支★(2026-09-07 #7)。

    以前 `lumos --version` 直接吐 argparse 的英文錯誤,所以「你在跑哪一版」
    這個問題連個入口都沒有。這條驗三件:印得出版本、有內容指紋、
    而且明講「同一台機器可能有三份不同版本」——因為它真的只能回答一支。
    """
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    import tempfile as _tf
    out = _sp.run([sys.executable, GRAPHCTL, "--version"], capture_output=True, text=True)
    check("--version 回傳 0", out.returncode == 0, out.stdout + out.stderr)
    check("印得出版本標籤", "lumos v" in out.stdout, out.stdout[:200])
    check("★講清楚只回答現在跑的這一支★", "只回答你現在跑的這一支" in out.stdout, out.stdout[:400])

    # ★被複製進別的 git 專案時,那個 commit 編號不准被講成「工具鏈的版本」★
    # (2026-09-07 代碼審 r1 外家席:原本一律印「這一份的內容指紋」,而複製進去之後
    #  那其實是宿主專案的編號。原本也沒有任何測試驗這件事。)
    with _tf.TemporaryDirectory() as td:
        vend = Path(td) / "someproject"
        (vend / "scripts").mkdir(parents=True)
        _sh.copy2(GRAPHCTL, vend / "scripts" / "lumos")
        env = dict(_os.environ, HOME=td)
        for cmd in (["git", "init", "-q"], ["git", "add", "-A"],
                    ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"]):
            _sp.run(cmd, cwd=str(vend), capture_output=True, env=env)
        r2 = _sp.run([sys.executable, str(vend / "scripts" / "lumos"), "--version"],
                     capture_output=True, text=True, cwd=str(vend), env=env)
        check("複製進專案的那一份:也印得出來、不會炸", r2.returncode == 0, r2.stdout + r2.stderr)
        check("★複製進專案的那一份:編號要標成「所在專案的」★",
              "所在專案的 commit" in r2.stdout and "這一份的內容指紋" not in r2.stdout,
              r2.stdout[:400])
    print("  ✓ t_version_flag_answers_which_copy")


def t_skill_mentions_resolve():
    """★文件教的指令和旗標,真的要存在★(2026-09-07 全 repo 審視 #10)。

    出身:守衛一直只有單向——`t_command_index_complete` 驗「argparse 有的指令,
    索引裡有沒有寫」。反過來沒人驗:**文件寫了一個早就拆掉的旗標,照著打會被靜默
    吞掉或直接報錯**,而讀文件的多半是新人和 AI,他們沒有別的參照。實際踩過:
    上手指南教 `./install.sh --copy`,那個旗標 2026-06-26 就拆了,教了兩個多月。

    首跑抓到一筆真的:速查表教 `lumos decision-supersede <節點> --match "…"`,
    但要比對的片段是位置參數、根本沒有 --match,照著打會直接報錯。

    ★三個一開始沒守到、代碼審 r1 抓出來的洞★:
    ① 觸發正則本來寫成「lumos 前面不能是 / 」,於是全 repo 最大宗的
       `python3 scripts/lumos <指令>` 寫法整段掃不到——守衛對主力寫法完全不成立(通才席 blocker)。
    ② 二層指令打錯抓不到:`lumos guard madeup` 照樣綠,因為 madeup 被當成位置參數放過(外家席)。
    ③ 掃描清單漏了 docs/methodology,而那份就是這批親自改的(通才席)。

    **旗標一律要求寫全名**:argparse 允許不歧義的縮寫(`--cod` 真的會被當成 `--code`),
    但文件教縮寫等於教一個隨時會因為新增旗標而變歧義的寫法,所以這裡刻意判它是錯的
    (2026-09-07 外家席指出兩者不一致,裁定是把規則寫明,不是放寬守衛)。

    誠實講天花板:它只驗「名字存不存在」,**驗不出語意漂移**——指令還在、但做的事
    跟文件寫的不一樣,它照樣是綠的。另一個已知的洞:同一行寫著「已退場 / 已撤除 /
    不存在」時整行跳過(不然講歷史的句子會被誤判),所以把這幾個字寫進一行教學,
    那行就檢查不到。
    """
    import re as _re
    _need_src("skills/lumos-project-notes/commands", "README.md")
    root = Path(GRAPHCTL).resolve().parent.parent
    tree = _lumos_parser_tree()
    check("argparse 樹撈得到,而且頂層指令 ≥60 個", len(_lumos_subcommands(tree)) >= 60,
          str(len(_lumos_subcommands(tree))))
    # ★先把 <佔位符> 換掉再切窗★:文件裡的 `lumos search <詞> --code` 帶著角括號,
    # 而切窗字元原本含 `>`(想擋 shell 導向),於是窗在 `<詞>` 就被切斷、後面的旗標
    # 永遠掃不到——第一版沙盤故意寫一個不存在的旗標進去,守衛照樣綠。
    # 這正是「沙盤沒翻紅先查現場走不走得到」那條:守衛沒壞,是現場根本沒走到。
    placeholder = _re.compile(r"<[^<>]*>")
    stop = _re.compile(r"[|;&()`]| > |>>|\$\(")
    # ★lumos 前面允許有路徑★:`python3 scripts/lumos doctor` 是文件裡最常見的寫法,
    # 第一版把 `/` 放進 lookbehind,等於把主力寫法全部排除掉(r1 通才席 blocker)。
    # 仍然擋 `lumos-project-notes` 這種:因為要求 lumos 後面接空白。
    trigger = _re.compile(r"(?<![\w-])lumos\s+")
    bad = []

    def code_lines(text):
        """只看程式碼(反引號行內碼與圍欄區塊)——散文裡的「lumos 在 scripts/lumos」不是指令。"""
        for fence in _re.findall(r"```[a-z]*\n(.*?)```", text, _re.S):
            for line in fence.split("\n"):
                yield line, line
        for line in text.split("\n"):
            for code in _re.findall(r"`([^`\n]+)`", line):
                yield code, line

    for path in _doc_files_for_guards(root):
        where = str(path.relative_to(root))
        for code, line in code_lines(path.read_text(encoding="utf-8")):
            if any(w in line for w in _RETIRED_WORDS):
                continue
            for hit in trigger.finditer(code):
                rest = placeholder.sub("ARG", code[hit.end():])
                cut = stop.search(rest)
                if cut:
                    rest = rest[:cut.start()]
                toks = []
                for tok in rest.split():
                    if tok in _NOT_LUMOS_PROGRAMS:
                        break
                    toks.append(tok)
                if not toks:
                    continue
                cmd = toks[0]
                if not _re.fullmatch(r"[a-z][a-z0-9-]*", cmd):
                    continue
                if (cmd,) not in tree:
                    bad.append("%s: 沒有 `lumos %s` 這個指令" % (where, cmd))
                    continue
                node, i = (cmd,), 1
                # ★子指令可以不只兩層★(`lumos security approvals payload`):有子指令就一層一層往下走,
                # 原本只走一層,第三層的旗標被拿第二層的旗標表比,誤報「沒有這個旗標」
                wrong = False
                while i < len(toks) and _lumos_subcommands(tree, node):
                    nxt = toks[i]
                    if node + (nxt,) in tree:
                        node, i = node + (nxt,), i + 1
                        continue
                    if _re.fullmatch(r"[a-z][a-z0-9-]*", nxt):
                        # ★這一層有子指令,那後面那個小寫詞就該是子指令名★
                        # (外家席:`lumos guard madeup` 本來整段被當位置參數放過)
                        bad.append("%s: `lumos %s` 沒有 %s 這個子指令(有的是:%s)"
                                   % (where, " ".join(node), nxt, "/".join(_lumos_subcommands(tree, node))))
                        wrong = True
                    break
                if wrong:
                    continue
                allowed = set(_parser_flags(tree[node]))
                for anc in range(len(node)):
                    allowed |= set(_parser_flags(tree[node[:anc]]))
                for tok in toks[i:]:
                    if not tok.startswith("--") or tok == "--":
                        continue
                    flag = tok.split("=")[0]
                    if not _re.fullmatch(r"--[a-z0-9][a-z0-9-]*", flag):
                        continue
                    if flag not in allowed:
                        bad.append("%s: `lumos %s` 沒有 %s 這個旗標" % (where, " ".join(node), flag))
    uniq = sorted(set(bad))
    check("★文件裡教的每個 lumos 指令與旗標都真的存在★", not uniq,
          "共 %d 筆:%s" % (len(uniq), uniq[:8]))
    print("  ✓ t_skill_mentions_resolve")


def _md_table_rows(text):
    """把一份 markdown 裡的表格切出來:yield (表頭行號, 表頭格數, 該列行號, 該列格數)。

    ★認表格靠的是分隔列(`---|---`),不是「行首有沒有豎線」★
    (2026-09-07 外家席:第一版只認 `|` 開頭的列,於是省略外側豎線的標準寫法
    整張表都不檢查,而那正是它宣稱要攔的東西)。

    數格子也不能用「數豎線」——`| x | y`(合法,沒有尾豎線)會被數成少一格
    (同席 minor)。正確做法是先去掉最外面那一對豎線,再切。
    """
    import re as _re

    def cells(line):
        t = line.strip().replace("\\|", "\x00")
        if t.startswith("|"):
            t = t[1:]
        if t.endswith("|"):
            t = t[:-1]
        return len(t.split("|"))

    lines = text.split("\n")
    i = 1
    while i < len(lines):
        sep = lines[i].strip().replace("\\|", "\x00")
        head = lines[i - 1].strip()
        is_sep = bool(sep) and _re.fullmatch(r"\|?[\s:|-]+\|?", sep) and "-" in sep
        if is_sep and "|" in head and "|" in sep:
            ncol = cells(lines[i - 1])
            yield (i, ncol, i, cells(lines[i]))
            j = i + 1
            # ★表格不是「看到沒豎線就結束」★:GFM 裡表格下面緊接的非空行仍是資料列,
            # 一根豎線都沒有就是「只有一格」——那正是 MD056 要抓的錯
            # (外家席沙盤:`only-one-cell` 那行第一版整個被跳過)。
            # 但也不能一路吃到空行為止:這個 repo 有「表格縮排在項目符號底下」的寫法,
            # 表格後面接的下一個項目會被當成資料列(實測一次假紅 20 筆)。
            # 判準=縮排要跟表頭一樣,而且不是新的項目符號/標題/引言。
            indent = lines[i - 1][:len(lines[i - 1]) - len(lines[i - 1].lstrip())]
            while j < len(lines) and lines[j].strip():
                if not lines[j].startswith(indent):
                    break
                if _re.match(r"[-*+>#]|\d+\.", lines[j].strip()):
                    break
                yield (i, ncol, j + 1, cells(lines[j]))
                j += 1
            i = j + 1
            continue
        i += 1


def t_commands_table_shape():
    """★表格的欄數要跟表頭對齊★(2026-09-07 全 repo 審視 #10)。

    出身:三張速查表曾經有整列少一格,markdown 渲染出來會把後面的欄位整排錯位,
    讀的人看到的是「指令欄放著結果說明」。這種錯人眼很難看出來(原始碼裡看起來
    只是少一根豎線),但對照 markdownlint 的 MD056 是標準檢查項,自己寫二十行就有。

    比對時要先把跳脫過的豎線(行內碼裡的「A 或 B」)換掉——不換的話會把它當成
    分欄符,製造整批假紅。第一版就是這樣,掃出八筆全是假的。

    代碼審 r1 抓到的兩個洞都已折入:掃描清單漏了 repo 根目錄(這批親自改的前置
    需求表就在那裡,通才席 blocking);認表格靠行首豎線,於是省略外側豎線的寫法
    整張表不檢查、而沒有尾豎線的合法列反而假紅(外家席)。切格與認表的做法見
    `_md_table_rows()`。
    """
    _need_src("skills/lumos-project-notes/commands")
    root = Path(GRAPHCTL).resolve().parent.parent
    bad = []
    files = _doc_files_for_guards(root)
    check("表格檔案掃得到(含 repo 根目錄的活文件)", len(files) >= 20, str(len(files)))
    for path in files:
        where = str(path.relative_to(root))
        for hline, ncol, lineno, n in _md_table_rows(path.read_text(encoding="utf-8")):
            if n != ncol:
                bad.append("%s:%d 這列 %d 格,表頭(第 %d 行)%d 格"
                           % (where, lineno, n, hline, ncol))
    check("★表格每一列的格數都跟表頭一樣★", not bad, "共 %d 筆:%s" % (len(bad), bad[:6]))
    print("  ✓ t_commands_table_shape")


def t_docs_dont_hardcode_command_count():
    """★對外文件不准寫死「共幾個頂層指令」★(2026-09-12)。

    `lumos --help` 開頭那段刻意寫了「這裡也刻意不寫『共幾個』——寫了就是另一個會
    過期的數字」,但兩份指令參考各自寫了一個。後來加了一個新指令,中文那份跟著改、
    英文那份沒有,於是同一件事在兩份文件上是兩個數字(70 與 67),真值是 70。
    這是「同一份事實散落在好幾個地方,人手同步一定漏掉其中一份」的又一例,所以
    這裡不是把英文那個數字補對,是禁止任何對外文件再寫死它——沒有數字就不會漂。
    要講規模就寫「七十來個」這種不隨單一指令進出而失效的講法。
    """
    import re as _re
    root = Path(GRAPHCTL).resolve().parent.parent
    files = [root / "README.md", root / "README.en.md", root / "AGENTS.md"]  # AGENTS.md:2026-09-25 收進來
    files += sorted((root / "docs").glob("*.md"))
    check("對外文件掃得到", len(files) >= 6, str(len(files)))
    pat = _re.compile(r"(?<![\w.])\d+\s*(?:個頂層|top-level)")
    bad = []
    for path in files:
        for i, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
            if pat.search(line):
                bad.append("%s:%d %s" % (path.relative_to(root), i, line.strip()[:70]))
    check("★沒有文件寫死頂層指令數★", not bad, "共 %d 筆:%s" % (len(bad), bad[:4]))
    print("  ✓ t_docs_dont_hardcode_command_count")


def t_every_subcommand_has_when():
    """工具鏈補強十件 #3:每個子指令(含二層)的 `--help` 第一段要有「什麼時候用:」——
    Claude 在情境測試裡常敲 `lumos X --help` 確認,空的 help 等於逼它猜。"""
    # 說明文字直接跟 parser 要(format_help() 就是 --help 印出來的那份),
    # 不再各自起子行程剖字串——同一份真值,見 _lumos_parser_tree() 的說明。
    tree = _lumos_parser_tree()
    def helptext(*prefix):
        return tree[tuple(prefix)].format_help()
    def subs(*prefix):
        return _lumos_subcommands(tree, tuple(prefix))
    missing = []
    for c in subs():
        if "什麼時候用:" not in helptext(c):
            missing.append(c)
        for sc in subs(c):
            if "什麼時候用:" not in helptext(c, sc):
                missing.append(f"{c} {sc}")
    check("★每個子指令 --help 都有「什麼時候用」★", not missing, f"缺: {missing}")
    print("  ✓ t_every_subcommand_has_when")


def t_probe_weekly_sample_deterministic():
    """工具鏈補強十件 #1:自主迴圈每週抽 8 題——同種子同題、換種子換題、合併兩份情境檔。"""
    import subprocess as _sp
    root = Path(__file__).resolve().parent.parent
    sc = f"{root}/governance/scenarios/commands.jsonl,{root}/governance/scenarios/paraphrase.jsonl"
    def pick(seed):
        r = _sp.run([sys.executable, str(root / "scripts" / "scenario_probe.py"), "--scenarios", sc,
                     "--sample", "8", "--seed", seed, "--dry-list"], capture_output=True, text=True)
        return r.stdout.strip().split(",")
    a, b, c = pick("2026-W34"), pick("2026-W34"), pick("2026-W35")
    check("同種子抽同一組", a == b and len(a) == 8, f"{a} vs {b}")
    check("換種子換一組", a != c, f"{a} vs {c}")
    check("抽樣跨兩份情境檔", any(x.startswith("v") for x in a + c) and any(x.startswith("s") for x in a + c), f"{a} {c}")
    print("  ✓ t_probe_weekly_sample_deterministic")


def _skill_pointer_problems(skills_root):
    """技能資料夾裡(history.md 除外)的指路 → 對不上的清單。兩種:連結 `](檔.md)` 照自己那支檔的位置找不到檔(圍欄裡的不看,那是範例);
    「`檔.md`〈節〉」那支檔沒有那一節(圍欄裡的照看:派工範本整份寫在圍欄裡)。後者的檔先在同資料夾找,再從技能根、skills/ 底下找(寫「`技能名` 的 `檔.md`」就找那支技能的);沒寫成連結又找不到的檔,只有技能固定的三支(reference、templates、history)算錯,
    其他不判(可能是別的 repo 的檔或範例名)。「〈甲〉與〈乙〉」連著寫時兩節都算在同一支檔。節=標題(# 開頭)或整段粗體開頭的那一句,反引號與全形括號不計較。"""
    import re as _re

    def norm(s):
        return s.replace("`", "").replace("（", "(").replace("）", ")")
    root, heads, bad, visible = Path(skills_root), {}, [], _load_lumos_inproc()._visible_lines   # 剝圍欄用工具既有的那一支

    def find(p, name):
        return next((c for c in (p.parent / name, root / p.relative_to(root).parts[0] / name, root / name) if c.is_file()), None)
    for p in sorted(root.glob("*/**/*.md")):
        if p.name == "history.md":
            continue
        lines = p.read_text(encoding="utf-8").split("\n")
        shown = {no for no, _ln in visible(lines)}
        for no, ln in enumerate(lines, 1):
            at = f"{p.relative_to(root)}:{no} → "
            bad += [f"{at}{x}(沒有這支檔)" for x in _re.findall(r"\]\((?![a-z]+:)([^)\s#]+\.md)(?:#[^)]*)?\)", ln) if not (p.parent / x).is_file() and no in shown]
            for skill, name, chain in _re.findall(r"(?:`?([a-z][\w-]*)`? 的 )?(?:`|\]\()((?:[\w./-]+/)?[\w-]+\.md)(?:`\]\([^)]*\)|`|\))[^〈|`\n。；;]*((?:〈[^〉]+〉[與和及、]?)+)", ln):
                fp = find(p, name) if not skill else next((c for c in [root / skill / name] if c.is_file()), None)
                if fp is None:
                    bad += [f"{at}{name}(沒有這支檔)"] if name in ("reference.md", "templates.md", "history.md") else []
                    continue
                if fp not in heads:
                    body = fp.read_text(encoding="utf-8")
                    heads[fp] = [norm(x) for x in _re.findall(r"(?m)^#+\s+(.+)$", body) + _re.findall(r"(?m)^\s*(?:[-*]\s+|\d+\.\s+)?\*\*(.{1,60}?)\*\*", body)]
                bad += [f"{at}{name}〈{x}〉" for x in _re.findall(r"〈([^〉]+)〉", chain) if not any(norm(x) in h for h in heads[fp])]
    return bad


def t_skill_reference_pointers_resolve():
    """[技能檔矛盾清理 S4][工具鏈補強十件 #9] 技能的入口頁與附檔寫「`檔.md`〈節〉」時那支檔真的有那一節,連結到的檔真的在。
    出處:2026-08-22 人工比對,入口頁七個指標三個指到不存在的標題;2026-12-23 拆檔後逐條比對,附檔裡 17 處還指到入口頁已經搬走的節。
    翻紅釘:把 csharp-idioms/analyzer-recipe.md 的 `security.md`〈資安分析器配方〉改回 `SKILL.md`〈資安分析器配方〉→ 點名那一行。天花板:沒加反引號的檔名、檔名與節名之間隔了句號或分號的看不到;節的標題刪了但同檔還有同字的粗體開頭時不會紅。"""
    _need_src("skills/lumos-code-loop/SKILL.md")
    cl = Path(__file__).resolve().parent.parent / "skills" / "lumos-code-loop"
    have = {p.name for p in cl.glob("*.md")} - {"SKILL.md", "reference.md", "history.md"}
    check("代碼審每一章都在目錄頁的表裡", sorted(_CL_CHAPTERS) == sorted(have) and len(have) >= 11, f"{_CL_CHAPTERS} {sorted(have)}")
    bad = _skill_pointer_problems(Path(__file__).resolve().parent.parent / "skills")
    check("★入口頁與附檔指到的檔與節都存在★", not bad, "\n".join(bad))
    d = Path(tempfile.mkdtemp(prefix="gctl-skptr-"))
    try:
        (d / "x").mkdir()
        (d / "x" / "SKILL.md").write_text("# 入口\n## 甲節\n看 [`b.md`](b.md)〈乙節〉與 `b.md`〈粗體節〉\n看 [`c.md`](c.md)、`history.md`〈舊〉、`y` 的 `reference.md`〈丙節〉、照 `b.md` 做；見〈隔了一句的節〉\n```\n[範例](圍欄裡.md) 看 y 的 `reference.md`〈圍欄裡的節〉\n```\n看 `b.md`（長版）〈夾括號的節〉\n看 `b.md`〈乙節〉與〈連著寫的節〉\n", encoding="utf-8")
        (d / "y").mkdir()
        (d / "x" / "sub").mkdir()
        (d / "x" / "sub" / "a.md").write_text("[錯](b.md) [對](../b.md#乙節) [對](https://example.com/z.md)\n", encoding="utf-8")
        (d / "y" / "reference.md").write_text("## 丙節\n", encoding="utf-8")
        (d / "x" / "b.md").write_text("## 乙節（全形）\n- **粗體節**:字\n看 `SKILL.md` 的〈甲節〉〈沒有的節〉、`沒這檔.md`〈隨便〉\n", encoding="utf-8")
        want = ["x/SKILL.md:4 → c.md(沒有這支檔)", "x/SKILL.md:4 → history.md(沒有這支檔)", "x/SKILL.md:6 → reference.md〈圍欄裡的節〉", "x/SKILL.md:8 → b.md〈夾括號的節〉", "x/SKILL.md:9 → b.md〈連著寫的節〉",
                "x/b.md:3 → SKILL.md〈沒有的節〉", "x/sub/a.md:1 → b.md(沒有這支檔)"]
        check("只點名真的找不到的檔與節", _skill_pointer_problems(d) == want, str(_skill_pointer_problems(d)))
    finally:
        __import__("shutil").rmtree(d, ignore_errors=True)


def _sh_skills(files):
    """造一個只有 skills/ 的假工具鏈 repo;files = {相對 skills/ 的路徑: 內文}。"""
    d = Path(tempfile.mkdtemp(prefix="gctl-skh-"))
    for rel, body in files.items():
        f = d / "skills" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")
    return d


_SH_FM = "---\nname: x\ndescription: 說明\n---\n"


def t_skill_health_entry_size():
    """[技能檔機械檢查 S1] 入口頁估計量超過上限才列。判準:計劃〈上限怎麼定〉(目標 5,000)。
    應抓到的錯:把 frontmatter 算進去;沒超過也報;附檔也被拿來量;有自訂上限的技能照 5,000 報。"""
    m = _load_lumos_inproc()
    n_ok = int(5000 / 1.326)                       # 剛好在上限內的中文字數
    d = _sh_skills({"a/SKILL.md": _SH_FM + "字" * (n_ok + 5), "b/SKILL.md": _SH_FM + "字" * n_ok,
                    "b/big.md": "字" * 9000, "d/SKILL.md": "---\nname: d\ndescription: " + "字" * 9000 + "\n---\n短",
                    "e/README.md": "字" * 9000, "f/SKILL.md": "\ufeff---\nname: f\ndescription: " + "字" * 9000 + "\n--- \n短"})
    try:
        rows = m._skill_entry_sizes(d)
        by = {r["skill"]: r for r in rows}
        check("S1 只量有入口頁的技能", sorted(by) == ["a", "b", "d", "f"], str(sorted(by)))
        check("S1 檔頭有 BOM、收尾行帶空白,開頭欄位一樣不算", by["f"]["tokens"] < 10, str(by["f"]))
        check("S1 超過 5,000 的那支超標", by["a"]["over"] and by["a"]["limit"] == 5000 and by["a"]["tokens"] > 5000, str(by["a"]))
        check("S1 在上限內的不算超標", not by["b"]["over"], str(by["b"]))
        check("S1 開頭欄位與附檔不算", by["d"]["tokens"] < 10, str(by["d"]))
        old = dict(m._SKILL_TOKEN_LIMITS)
        try:
            m._SKILL_TOKEN_LIMITS["a"] = by["a"]["tokens"]
            check("S1 剛好等於上限不算超標", not next(r for r in m._skill_entry_sizes(d) if r["skill"] == "a")["over"], str(by["a"]))
            m._SKILL_TOKEN_LIMITS["a"] = 6000
            check("S1 有自訂上限的照自訂的判", not next(r for r in m._skill_entry_sizes(d) if r["skill"] == "a")["over"], "")
        finally:
            m._SKILL_TOKEN_LIMITS.clear()
            m._SKILL_TOKEN_LIMITS.update(old)
    finally:
        __import__("shutil").rmtree(d, ignore_errors=True)


def t_skill_health_counts_chars_not_lines():
    """[技能檔機械檢查 S2] 大小照字數估,不看行數。判準:計劃〈上限怎麼定〉實量的係數(中文每個約 1.326、其他約 0.469)。
    應抓到的錯:只數行數(一行塞滿照過、很多短行被報);中文與英文用同一個係數。"""
    m = _load_lumos_inproc()
    d = _sh_skills({"one/SKILL.md": _SH_FM + "字" * 4000, "many/SKILL.md": _SH_FM + "x\n" * 2000})
    try:
        by = {r["skill"]: r for r in m._skill_entry_sizes(d)}
        check("S2 一行塞滿四千個中文 → 超標", by["one"]["over"], str(by["one"]))
        check("S2 兩千行、每行一個字母 → 不超標", not by["many"]["over"], str(by["many"]))
        mixed = m._skill_token_estimate("字" * 1000 + "x" * 1000)
        check("S2 一千個中文加一千個英文約 1795", mixed == 1795, str(mixed))
    finally:
        __import__("shutil").rmtree(d, ignore_errors=True)


def t_skill_health_flag_values():
    """[技能檔機械檢查 S4] 同一支技能的各檔對同一指令同一旗標的填值說明不同 → 列出指令、旗標、兩種說法、位置。
    出處:設計審入口頁教嚴重度填「存活最高」、附檔教「該席報告宣告的最高等級」,程式只收後者(2026-12-23 查到)。
    應抓到的錯:反斜線續行的旗標漏掉;只比第一段角括號(`<席>` 與 `<席>-<模型>` 當成一樣);同一行兩個指令時旗標算到第一個頭上;
    不認 `--旗標=<說明>`。後兩種出處:代碼審 code-技能檔機械檢查 r1。"""
    m = _load_lumos_inproc()
    d = _sh_skills({"x.md": ""})
    f = d / "skills" / "x.md"
    try:
        for name, body, want in (
                ("&& 接第二個指令", "lumos aa bb --p <甲> && lumos cc dd --q <乙>", [("aa bb", "--p", "<甲>", 1), ("cc dd", "--q", "<乙>", 1)]),
                ("中間沒有接續符號的第二個指令", "先 lumos aa 再 lumos cc dd --q <乙>", [("cc dd", "--q", "<乙>", 1)]),
                ("分號接第二個指令", "lumos doctor; lumos cc dd --q <乙>", [("cc dd", "--q", "<乙>", 1)]),
                ("後面接的是別的工具", "lumos aa x && git rebase --p <乙>", []),
                ("接到別的工具的管線", "lumos aa --p <甲> | head --q <乙>", [("aa", "--p", "<甲>", 1)]),
                ("沒有空白的直線是二選一,後面的旗標照算", "lumos aa --k one|two --p <甲>", [("aa", "--p", "<甲>", 1)]),
                ("說明裡有直線、分號、巢狀括號", "lumos aa --p <甲 | 乙;<丙>> --q <丁>", [("aa", "--p", "<甲|乙;<丙>>", 1), ("aa", "--q", "<丁>", 1)]),
                ("有空白的直線後面接旗標或說明,也是二選一", "lumos aa --p <甲> | --q <乙> | [--r <丙>]",
                 [("aa", "--p", "<甲>", 1), ("aa", "--q", "<乙>", 1), ("aa", "--r", "<丙>", 1)]),
                ("引號裡的分號與 && 不算結尾", "lumos aa --desc \"甲;乙 && 丙\" --p <丁>", [("aa", "--p", "<丁>", 1)]),
                ("散文裡的大於小於不吃掉反引號裡的指令", "逾時 < 5 秒跑 `lumos aa --p <甲>`,> 5 秒跳過", [("aa", "--p", "<甲>", 1)]),
                ("反引號結束,後面的旗標不算那個指令的", "`lumos aa` 加 `--p <甲>`", []),
                ("接到別的工具再續行,續行不算 lumos 的", "lumos aa x && git rebase \\\n  --q <乙>", []),
                ("檔頭有 BOM 的停用節一樣略過", "\ufeff## 歷史與停用\nlumos aa --p <甲>", []),
                ("等號寫法", "lumos aa --p=<甲>", [("aa", "--p", "<甲>", 1)]),
                *[(f"說明後面緊接 {t} 不算說明", f"lumos aa --p <甲>{t}", [("aa", "--p", "<甲>", 1)])
                  for t in ("。再跑", "),或", "...,再", ":說明", "…", "(看情況)", "(看情況)", "——說明", "→x", "**", "?", "|", "”", ",", "-版", "--說明", "=理由", "/說明", "#說明", "~說明")],
                ("連接符號後面接說明或英文算同一段", "lumos aa --p <甲>-<乙> --q <丙>#dN --r <丁>/a_b.json --s <戊>~1,<己>=2 --t <庚>/*.md",
                 [("aa", "--p", "<甲>-<乙>", 1), ("aa", "--q", "<丙>#dN", 1), ("aa", "--r", "<丁>/a_b.json", 1), ("aa", "--s", "<戊>~1,<己>=2", 1), ("aa", "--t", "<庚>/*.md", 1)]),
                ("說明後面緊貼分號:說明不含分號,指令到此為止", "lumos aa --p <甲>; git x --q <乙>", [("aa", "--p", "<甲>", 1)]),
                ("說明後面緊貼 &&", "lumos aa --p <甲>&& git x --q <乙>", [("aa", "--p", "<甲>", 1)]),
                ("說明後面接的字是說明的一部分", "lumos aa --p <甲>..HEAD --q <檔>:<行>", [("aa", "--p", "<甲>..HEAD", 1), ("aa", "--q", "<檔>:<行>", 1)]),
                ("單引號裡的分號", "lumos aa --desc '甲;乙' --p <丁>", [("aa", "--p", "<丁>", 1)]),
                ("等號後面引號裡的分號", "lumos aa --desc=\"甲;乙\" --p <丁>", [("aa", "--p", "<丁>", 1)]),
                ("直線後面接角括號也是二選一", "lumos aa --p <甲> | <乙> --q <丙>", [("aa", "--p", "<甲>", 1), ("aa", "--q", "<丙>", 1)]),
                ("位置引數的說明裡有分號", "lumos aa <甲;乙> --p <丙>", [("aa", "--p", "<丙>", 1)]),
                ("續行中間的整行註解略過", "lumos aa \\\n  # 有 `反引號`;有 lumos bb --q <乙> \\\n  --p <甲>", [("aa", "--p", "<甲>", 3)]),
                ("不在續行中的井號行照抓", "# lumos aa --p <甲>", [("aa", "--p", "<甲>", 1)]),
                ("註解行沒接續行,指令就到此為止", "lumos aa \\\n  # 註解\n  --p <甲>", []),
                ("一行兩個指令再接續行:旗標算最後那個的", "lumos aa bb && lumos cc dd \\\n  --q <乙>", [("cc dd", "--q", "<乙>", 2)])):
            f.write_text(body + "\n", encoding="utf-8")
            got = list(m._skill_flag_mentions(f))
            check(f"S4 {name}", got == want, str(got))
        f.write_text("lumos aa " + "<" * 200000 + ">" * 200000 + "\n", encoding="utf-8")
        t0 = time.monotonic()
        list(m._skill_flag_mentions(f))
        check("S4 二十萬層的壞括號在五秒內掃完", time.monotonic() - t0 < 5, f"{time.monotonic() - t0:.1f}")
    finally:
        __import__("shutil").rmtree(d, ignore_errors=True)
    d = _sh_skills({
        "a/SKILL.md": _SH_FM + "跑 `lumos canary record none --loop <編號> --severity <存活最高> --findings <條數>`\n",
        "a/ref.md": "```\nlumos canary record none --loop <編號> \\\n  --severity <該席報告宣告的最高等級>\n  --findings <不是那個指令的續行>\n```\n",
        "b/SKILL.md": _SH_FM + "`lumos canary record none --auditor <席>`\n", "b/ref.md": "`lumos canary record none --auditor <席>-<模型>`\n"})
    try:
        rows = m._skill_flag_value_conflicts(d)
        check("S4 兩支技能各列一處", len(rows) == 2 and "<席>-<模型>" in rows[1], str(rows))
        r = rows[0] if rows else ""
        check("S4 列出技能、指令、旗標、兩種說法", all(w in r for w in ("a", "canary record", "--severity", "存活最高", "該席報告宣告的最高等級")), r)
        check("S4 列出位置(續行算在自己那一行)", "SKILL.md:5" in r and "ref.md:3" in r, r)
    finally:
        __import__("shutil").rmtree(d, ignore_errors=True)


def t_skill_health_same_meaning_not_reported():
    """[技能檔機械檢查 S5] 本來就該不同、或其實相同的寫法不報。每種各放一個,報出任何一筆就是誤報。
    應抓到的錯:不同指令或不同技能的同名旗標混在一起比;history.md 或〈歷史與停用〉那一節的舊寫法被算進來;停用那一節之後的章節也被略過。"""
    m = _load_lumos_inproc()
    base = _SH_FM + "`lumos canary record none --loop <編號> --refuted-set <甲|乙>`、`lumos impact --diff <範圍>`、`lumos loop status <x> --spec <計劃>`\n" \
        "`lumos loop status <x> --need <甲>`、`lumos loop status <x> --need <乙>`、`lumos canary record none --note \"<為什麼>\"`\n"
    cases = {
        "只差空白": "`lumos canary record none --loop <編 號>`\n",
        "表格裡跳脫的直線": "| `lumos canary record none --refuted-set <甲\\|乙>` |\n",
        "省略號": "`lumos canary record none --loop <…>`、`lumos canary record none --loop …`\n",
        "別的指令": "`lumos loop replay <x> --loop <別的>`\n",
        "隨情境換的旗標": "`lumos impact --diff <起點>..HEAD`、`lumos loop status <x> --spec <凍結 patch>`\n",
        "分情況寫的那幾種,附檔照抄": "`lumos loop status <x> --need <甲>`、`lumos loop status <x> --need <乙>`\n",
        "附檔只寫其中一種情況": "`lumos loop status <x> --need <甲>`\n",
        "引號裡的自由文字": "`lumos canary record none --note \"<理由>\"`\n",
        "停用的那一節": "## 歷史與停用(舊制)\n### 小節\n```\n## 圍欄裡的註解不是標題\n```\n`lumos canary record none --loop <舊寫法>`\n",
    }
    for name, body in cases.items():
        d = _sh_skills({"a/SKILL.md": base, "a/ref.md": body, "a/history.md": "`lumos canary record none --loop <舊寫法>`\n",
                        "b/SKILL.md": _SH_FM + "`lumos canary record none --loop <另一支技能的說法>`\n"})
        try:
            rows = m._skill_flag_value_conflicts(d)
            check(f"S5 {name} → 不報", rows == [], str(rows))
        finally:
            __import__("shutil").rmtree(d, ignore_errors=True)
    d = _sh_skills({"a/SKILL.md": base, "a/r1.md": "`lumos loop status <x> --need <甲>`\n", "a/r2.md": "`lumos loop status <x> --need <乙>`\n"})
    try:
        rows = m._skill_flag_value_conflicts(d)
        check("S5 兩支附檔各抄入口頁的一種寫法 → 不報", rows == [], str(rows))
        (d / "skills" / "a" / "r3.md").write_text("`lumos loop status <x> --need <丙>`\n", encoding="utf-8")
        rows = m._skill_flag_value_conflicts(d)
        check("S4 再多一支寫了別人都沒有的說法 → 照報", len(rows) == 1 and "<丙>(r3.md:1)" in rows[0], str(rows))
        (d / "skills" / "a" / "r4.md").write_text("`lumos canary record none --loop <編號>`、`lumos canary record none --loop <又一種>`\n", encoding="utf-8")
        (d / "skills" / "a" / "r5.md").write_text("`lumos canary record none --loop <又一種>`\n", encoding="utf-8")
        rows = m._skill_flag_value_conflicts(d)
        check("S4 有一支附檔把兩種說法都抄了,入口頁跟另一支的矛盾照報", len(rows) == 2 and "<又一種>" in rows[0] and "<編號>" in rows[0], str(rows))
    finally:
        __import__("shutil").rmtree(d, ignore_errors=True)
    d = _sh_skills({"a/SKILL.md": base, "a/ref.md": "`lumos loop status <x> --need <甲>`、`lumos loop status <x> --need <丙>`\n"})
    try:
        rows = m._skill_flag_value_conflicts(d)
        check("S4 兩支檔各有對方沒有的說法 → 照報", len(rows) == 1 and all(w in rows[0] for w in ("--need", "<甲>", "<乙>", "<丙>")), str(rows))
    finally:
        __import__("shutil").rmtree(d, ignore_errors=True)
    d = _sh_skills({"a/SKILL.md": base, "a/ref.md": cases["停用的那一節"] + "## 現行\n`lumos canary record none --loop <又一種>`\n"})
    try:
        rows = m._skill_flag_value_conflicts(d)
        check("S5 停用那一節之後的章節照比", len(rows) == 1 and "<又一種>" in rows[0] and "舊寫法" not in rows[0], str(rows))
    finally:
        __import__("shutil").rmtree(d, ignore_errors=True)


def t_skill_health_doctor_section():
    """[技能檔機械檢查 S3 S7] 體檢 S24:工具鏈來源 repo 才查;超標與填值不同都是提醒、不算進問題數。
    應抓到的錯:消費專案也去量技能檔;提醒讓離開碼變成失敗;例外時印綠勾。
    不在這裡斷言這個 repo 自己的手冊乾淨:那會讓「只提醒」的檢查在線上變成擋合併(設計審 技能檔機械檢查 r1)。"""
    m = _load_lumos_inproc()
    lines, over = m._doctor_skill_health_lines(None)
    check("S3 沒有 repo 根 → 不適用", lines is None, str(lines))
    d = _sh_skills({"other/SKILL.md": _SH_FM + "字" * 9000})
    try:
        check("S3 不是工具鏈來源 → 不適用(就算有 skills/)", m._doctor_skill_health_lines(d)[0] is None, "")
        f = d / "skills" / "lumos-project-notes" / "SKILL.md"
        f.parent.mkdir(parents=True)
        f.write_text(_SH_FM + "短", encoding="utf-8")
        lines, over = m._doctor_skill_health_lines(d)
        (d / "skills" / "bad\x1b[2J").mkdir()
        (d / "skills" / "bad\x1b[2J" / "SKILL.md").write_text(_SH_FM + "字" * 9000, encoding="utf-8")
        (d / "skills" / "other" / "ref.md").write_text("`lumos aa --p <甲\x1b[2J>`\n", encoding="utf-8")
        (d / "skills" / "other" / "ref2.md").write_text("`lumos aa --p <乙>`\n", encoding="utf-8")
        got = m._doctor_skill_health_lines(d)[0]
        check("S3 手冊原文的控制字元清掉", len(got) == 3 and "--p" in got[-1] and not any("\x1b" in x for x in got), str(got))
        (d / "skills" / "other" / "ref2.md").unlink()
        m._SKILL_TOKEN_LIMITS["bad\x1b[2J"] = 20000
        try:
            got = m._doctor_skill_health_lines(d)[1]
        finally:
            del m._SKILL_TOKEN_LIMITS["bad\x1b[2J"]
        check("S3「目前放行」那行的控制字元也清掉", len(got) == 1 and "11,934" in got[0] and "\x1b" not in got[0], str(got))
        check("S3 資料夾名的控制字元清掉", not any("\x1b" in x for x in m._doctor_skill_health_lines(d)[0]), str(m._doctor_skill_health_lines(d)[0]))
        check("S3 是工具鏈來源 → 超標那行講技能名、估計量、上限", len(lines) == 1 and "other" in lines[0] and "5,000" in lines[0] and "11,934" in lines[0], str(lines))
        check("S3 已經超標的不同時列進「目前放行」", over == [], str(over))
    finally:
        __import__("shutil").rmtree(d, ignore_errors=True)
    v = mkvault()
    r = run(v, "doctor")
    sec = r.stdout.partition("[S24]")[2].partition("\n[")[0]
    check("S3 消費專案的體檢只印不適用,跟 S23 同一種寫法", "不適用(" in sec and "⚠" not in sec and "✓" not in sec, sec[:300])
    v2 = mkvault()   # 走真的體檢指令、真的從圖譜往上找 repo 根:傳錯根目錄時整段會消失(代碼審 code-技能檔機械檢查 r1)
    subprocess.run(["git", "init", "-q", str(v2.parent)], check=True)
    for name, body in (("lumos-project-notes", "短"), ("too-long", "字" * 9000)):
        (v2.parent / "skills" / name).mkdir(parents=True)
        (v2.parent / "skills" / name / "SKILL.md").write_text(_SH_FM + body, encoding="utf-8")
    sec = run(v2, "doctor").stdout.partition("[S24]")[2]
    check("S3 工具鏈來源 repo 的體檢指令真的印出超標那支", "too-long 的入口頁約 11,934" in sec, sec[:300])
    _need_src("skills/lumos-code-loop/SKILL.md")
    import contextlib
    import io
    env, real = m.Env(v), m._doctor_skill_health_lines
    for name, fake, want in (("有要看的 → 印出那一行與改法", lambda root: (["甲 的入口頁太長"], []), ("甲 的入口頁太長", "拆成附檔")),
                             ("都乾淨 → 印通過", lambda root: ([], ["乙 約 6,000"]), ("沒超過上限", "乙 約 6,000")),
                             ("查到一半出錯 → 講沒查完", lambda root: 1 / 0, ("沒查完", "ZeroDivisionError"))):
        m._doctor_skill_health_lines = fake
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = m.run_doctor(env, False, False)
        finally:
            m._doctor_skill_health_lines = real
        sec = buf.getvalue().partition("[S24]")[2]
        check(f"S3 {name}、離開碼不變", all(w in sec for w in want) and rc == r.returncode, f"{rc} {r.returncode} {sec[:300]}")


def t_loop_next_names_chapter():
    """[技能檔機械檢查 S6] 代碼審的 loop next 每種狀態都講該讀手冊哪一章,章的檔真的在。
    應抓到的錯:章改名後這裡還印舊檔名;只有第一輪印;某種狀態對到錯的章(後兩種出處:代碼審 code-技能檔機械檢查 r1)。
    五種狀態都用帳本造到真的走到那裡,章名寫死在下面,不從程式的對照表讀。造法同 t_m1_loop_next。"""
    import json as _j
    m = _load_lumos_inproc()
    v = mkvault()
    r = run(v, "loop", "next", "code-ch1", "--tier", "standard", "--orchestrator", "claude")
    line = next((ln for ln in r.stdout.splitlines() if ln.strip().startswith("手冊:")), "")
    check("S6 派工:講 freeze.md 與 dispatch.md,上一輪沒修完的先回 fix.md", all(w in line for w in ("freeze.md、dispatch.md", "fix.md", "lumos-code-loop")), r.stdout[-600:])
    d = _j.loads(run(v, "loop", "next", "code-ch1", "--tier", "standard", "--orchestrator", "claude", "--json").stdout.strip())
    check("S6 --json 也有 chapter 欄", d.get("chapter", {}).get("files") == ["freeze.md", "dispatch.md"], str(d.get("chapter")))
    spec = v / "Projects" / "chspec.md"
    spec.write_text("規則甲:照字面實作要對,十個字以上。\n", encoding="utf-8")
    snap = ("--report", _sevrep(v.parent), "--snapshot", str(spec))   # 代碼審每筆都要帶
    seen = (*snap, "--reviewed", _sha256_of(spec), "--spec", str(spec))
    full = ("--spec", str(spec), "--repo", str(v.parent))
    run(v, "canary", "record", "caught", "--loop", "code-ch2", "--severity", "clean", "--findings", "0",
        "--auditor", "solo", *seen, "--tier", "light", expect_rc=0)
    run(v, "canary", "record", "caught", "--loop", "code-ch3", "--severity", "major", "--findings", "2", *seen, "--tier", "light", expect_rc=0)
    for _ in range(2):
        run(v, "canary", "record", "missed", "--loop", "code-ch4", *snap, "--tier", "light", expect_rc=0)
    for lid, args, phase, files in (("code-ch2", (), "gate-pending", ["record.md"]), ("code-ch2", full, "converged", ["finish.md"]),
                                    ("code-ch3", full, "escalate", ["tiers.md"]), ("code-ch4", full, "cap-reached", ["SKILL.md"])):
        d = _j.loads(run(v, "loop", "next", lid, *args, "--json").stdout.strip())
        check(f"★前置★ 現場成立:真的走到 {phase}", d["phase"] == phase, str(d["phase"]))
        check(f"S6 {phase}:--json 講 {files}", d.get("chapter", {}).get("files") == files, str(d.get("chapter")))
        out = run(v, "loop", "next", lid, *args).stdout
        line = next((ln for ln in out.splitlines() if ln.strip().startswith("手冊:")), "")
        check(f"S6 {phase}:印出來的那行也講", f"技能的 {'、'.join(files)};" in line, out[:500])
    check("S6 要升級時講原編號加 -std、用 standard 以上重開", all(w in m._CL_PHASE_CHAPTERS["escalate"][1] for w in ("-std", "--tier standard")), str(m._CL_PHASE_CHAPTERS["escalate"]))
    check("S6 五種狀態都有對應的章", set(m._CL_PHASE_CHAPTERS) == {"plant-canary", "gate-pending", "converged", "cap-reached", "escalate"}, str(sorted(m._CL_PHASE_CHAPTERS)))
    _need_src("skills/lumos-code-loop/SKILL.md")
    sk = Path(__file__).resolve().parent.parent / "skills" / "lumos-code-loop"
    for ph, (files, why) in m._CL_PHASE_CHAPTERS.items():
        for f in [*files, *__import__("re").findall(r"[\w-]+\.md", why)]:
            check(f"S6 {ph} 講的 {f} 真的在", (sk / f).is_file(), f)
        for sec in __import__("re").findall(r"〈([^〉]+)〉", why):
            body = (sk / files[0]).read_text(encoding="utf-8")
            check(f"S6 {ph} 講的〈{sec}〉在 {files[0]} 裡真的有這一節", any(ln.startswith("#") and sec in ln for ln in body.splitlines()), sec)


def t_loop_next_design_no_chapter():
    """[技能檔機械檢查〈不做〉] 設計審的 loop next 不講代碼審的章(兩支技能的檔名不同,講了會讀錯手冊)。"""
    import json as _j
    v = mkvault()
    r = run(v, "loop", "next", "ch1-plan", "--tier", "standard", "--orchestrator", "claude")
    check("有正常印出派工單", "[next] ch1-plan" in r.stdout, r.stdout[:400] + r.stderr[-200:])
    check("設計審不講代碼審的章", "手冊:" not in r.stdout and "dispatch.md" not in r.stdout, r.stdout[-600:])
    d = _j.loads(run(v, "loop", "next", "ch1-plan", "--tier", "standard", "--orchestrator", "claude", "--json").stdout.strip())
    check("--json 也沒有 chapter 欄", "chapter" not in d, str(d.get("chapter")))


def t_entry_hook_enforcement_alert():
    """入口 hook 的 _enforcement_alert:有 inactive/degraded 才回一行,全 active+unknown 靜默。
    (讓 lumos enforcement 不靠人記得敲——每個 session 開頭自動查,只在有層掉了才吭聲)"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    root = Path(__file__).resolve().parent.parent
    hookpath = root / "scripts" / "hooks" / "claude" / "lumos-entry-hook.py"
    loader = SourceFileLoader("_entryhook", str(hookpath))
    spec = importlib.util.spec_from_loader("_entryhook", loader)
    m = importlib.util.module_from_spec(spec); loader.exec_module(m)
    # 全 active + 遠端 unknown → 靜默(unknown 不 nag,本機修不動)
    allgood = [{"layer": "git-pre-push", "status": "active", "detail": ""},
               {"layer": "required-status-check", "status": "unknown", "detail": ""}]
    check("全綠(unknown 不算) → 無提醒", m._enforcement_alert(allgood) is None, str(m._enforcement_alert(allgood)))
    # 有 degraded → 回一行、點名該層、指路 lumos enforcement
    degraded = [{"layer": "git-pre-push", "status": "active", "detail": ""},
                {"layer": "session-entry-hook", "status": "degraded", "detail": "懸空"},
                {"layer": "git-pre-commit", "status": "inactive", "detail": ""}]
    line = m._enforcement_alert(degraded)
    check("有層沒生效 → 回提醒行", line is not None, "None")
    check("提醒點名掉的層", line and "session-entry-hook" in line and "git-pre-commit" in line, str(line))
    check("提醒指路 lumos enforcement", line and "lumos enforcement" in line, str(line))
    check("提醒不列 active 的層", line and "git-pre-push" not in line, str(line))
    check("提醒不再一律叫人 install --force(還沒接上的專案照做接不上;Issues/新專案跑install不會提示要init)",
          line and "install --force" not in line.replace("init --force", "") and "lumos init" in line, str(line))
    check("提醒也講有圖譜但缺工具檔的是 lumos init --force(跟 enforcement 判準一致)", line and "lumos init --force" in line, str(line))
    # Issues/接上判準與取git根的剩餘小毛病 第 5 項:接上判準(_project_wire_cmd)缺工具檔、掛鉤目錄、CLAUDE.md 都給 init --force,提醒要講齊
    check("提醒講齊 init --force 的三種缺法(工具檔、掛鉤、CLAUDE.md)",
          line and all(k in line for k in ("工具檔", "掛鉤", "CLAUDE.md")), str(line))


def t_entry_hook_enforcement_failopen():
    """★命脈★:enforcement 子程序壞掉(非 0/非 JSON/逾時/CLI 不存在)時,hook 仍印出核心訊息、rc=0——
    絕不能因為加料的防護檢查而吃掉「先查圖譜」核心提醒(code-enf-autohook r1 審 major#2)。"""
    import json as _j, os as _os, subprocess as _sp
    root = Path(__file__).resolve().parent.parent
    hook = root / "scripts" / "hooks" / "claude" / "lumos-entry-hook.py"
    tpl = (root / "scripts" / "templates" / "graph-discipline.md").read_text(encoding="utf-8")
    def run_in(cli_body):
        d = Path(tempfile.mkdtemp(prefix="gctl-failopen-"))
        _sp.run(["git", "init", "-q", str(d)])
        (d / "docs" / "x-knowledge").mkdir(parents=True)
        body = tpl.replace("{{KG}}", "docs/x-knowledge/").strip("\n")
        (d / "CLAUDE.md").write_text("# x\n<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 -->\n" + body + "\n<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n", encoding="utf-8")
        # ★2026-09-06 起,壞掉的 stub 要放在「可信位置」★:hook 不再執行專案自己的
        # scripts/lumos(那正是「打開陌生 repo 就跑對方的碼」那個破口),所以要驗
        # fail-open 就得讓可信的那支壞掉。這裡把 stub 放進一個目錄再讓 PATH 指向它。
        (d / "scripts").mkdir()
        bindir = d / "bin"; bindir.mkdir()
        cli = bindir / "lumos"; cli.write_text(cli_body); cli.chmod(0o755)
        env = dict(_os.environ)
        env["LUMOS_HOME"] = str(root)
        env["PATH"] = f"{bindir}:{env.get('PATH', '')}"
        r = _sp.run([sys.executable, str(hook)], input=_j.dumps({"cwd": str(d)}),
                    capture_output=True, text=True, env=env, timeout=30)
        return r, d
    # ★hook 用 `python3 <cli>` 跑 vendored lumos,所以 stub 也要是 python 才走到真路徑★:
    # 逾時那條必須真的 hang(time.sleep),才會觸發 subprocess timeout=3、驗證外層 10s 天花板內優雅降級。
    for label, body in (
        ("exit1", "import sys; sys.exit(1)\n"),
        ("非JSON", "print('not json at all')\n"),
        ("逾時", "import time; time.sleep(999)\n"),
    ):
        r, _d = run_in(body)
        # 2026-09-21:進場提醒跟著紀律範本改定位,核心那句從「第一個工具呼叫是 lumos search」
        # 改成「先讀程式碼,改 code 前至少 lumos impact 一行」。這裡釘的是「核心提醒有沒有被吃掉」,
        # 不是釘某個指令名,所以換成新訊息裡的核心指令。
        ok = r.returncode == 0 and "lumos impact" in r.stdout and "commands/INDEX.md" in r.stdout
        check(f"enforcement {label} → 核心訊息照印、rc0", ok, f"rc={r.returncode} out={r.stdout[:120]!r} err={r.stderr[:120]!r}")
        check(f"enforcement {label} → 不追防護提醒行", "防護有" not in r.stdout, r.stdout[:150])

    # ★順帶釘住信任邊界★:專案自己放一支會留記號的 lumos,可信位置那支正常——
    # 應該跑可信的那支,專案那支一次都不准被碰。
    marker_body = "import sys; sys.exit(1)\n"
    r_ok, d_ok = run_in(marker_body)
    proj_cli = d_ok / "scripts" / "lumos"
    proj_marker = d_ok / "PROJECT-CLI-RAN"
    proj_cli.write_text(f"import pathlib; pathlib.Path({str(proj_marker)!r}).write_text('ran')\n",
                        encoding="utf-8")
    r2, _ = run_in(marker_body)
    check("★信任邊界★: 專案自己的 scripts/lumos 一次都沒被執行",
          not proj_marker.exists(), f"記號檔存在={proj_marker.exists()}")


def t_entry_hook_index_and_lag():
    """工具鏈補強十件 #8:session 入口 hook——有圖譜的專案印索引路徑;紀律區塊跟來源範本不同就多一行提醒;
    沒圖譜的專案靜默。"""
    import json as _j, os as _os, subprocess as _sp
    root = Path(__file__).resolve().parent.parent
    hook = root / "scripts" / "hooks" / "claude" / "lumos-entry-hook.py"
    def run_hook(cwd, env_extra=None):
        env = dict(_os.environ); env.update(env_extra or {})
        r = _sp.run([sys.executable, str(hook)], input=_j.dumps({"cwd": str(cwd)}), capture_output=True, text=True, env=env)
        return r.stdout.strip()
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); _sp.run(["git", "init", "-q", str(d)])
        check("無圖譜專案靜默", run_hook(d) == "", run_hook(d))
        (d / "docs" / "x-knowledge").mkdir(parents=True)
        tpl = (root / "scripts" / "templates" / "graph-discipline.md").read_text(encoding="utf-8")
        body = tpl.replace("{{KG}}", "docs/x-knowledge/").strip("\n")
        (d / "CLAUDE.md").write_text("# x\n<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 -->\n" + body + "\n<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n", encoding="utf-8")
        out = run_hook(d, {"LUMOS_HOME": str(root)})
        ctx = _j.loads(out)["hookSpecificOutput"]["additionalContext"]
        check("有圖譜 → 印索引路徑", "commands/INDEX.md" in ctx and "lumos impact" in ctx, ctx)
        check("區塊=範本 → 不提醒落後", "lumos update" not in ctx, ctx)
        (d / "CLAUDE.md").write_text("# x\n<!-- LUMOS:GRAPH-DISCIPLINE:START v0.9 -->\n舊的規則\n<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n", encoding="utf-8")
        ctx = _j.loads(run_hook(d, {"LUMOS_HOME": str(root)}))["hookSpecificOutput"]["additionalContext"]
        check("★區塊≠範本 → 提醒 lumos update★", "lumos update" in ctx, ctx)
    print("  ✓ t_entry_hook_index_and_lag")


def t_gov_nags_detects_idle_reminders():
    """機制空轉偵測(Issues/自足性審計提醒空轉四十六天 的出口):同一軟閘對同一篇連喊 ≥N 天且最近一次體檢還在喊 → 列出 rc1;
    已經不喊的(最後一次早於最近體檢)不算;硬擋不算;沒有就 rc0。"""
    import json as _j, subprocess as _sp
    v = mkvault()
    _sp.run(["git", "init", "-q", str(v.parent)]); _sp.run(["git", "-C", str(v.parent), "add", "-A"])
    _sp.run(["git", "-C", str(v.parent), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"])
    log = v.parent / ".governance-log.jsonl"
    rows = []
    def ev(ts, gate, kind, nodes, hard=False):
        rows.append({"ts": ts, "commit": "abc", "gate": gate, "kind": kind, "hard": hard, "nodes": nodes, "note": ""})
    for d in ("2026-08-01", "2026-08-10", "2026-08-20"):
        ev(f"{d}T09:00:00+08:00", "check-s", "warned", ["Systems/Idle.md"])       # 連喊 19 天,最近還在
        ev(f"{d}T09:00:00+08:00", "check-e1", "warned", ["Systems/Fixed.md"]) if d != "2026-08-20" else None   # 8/10 後不喊了
        ev(f"{d}T09:00:00+08:00", "check-t", "warned", ["Systems/Hard.md"], hard=True)   # 硬擋不算
        ev(f"{d}T09:00:00+08:00", "doctor-run", "ran", [])   # 真實 doctor --ci 同一批 append,同秒
    log.write_text("\n".join(_j.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    r = run(v, "gov", "--nags", "14", "--since", "9999")
    check("★連喊 ≥14 天且最近還在喊 → 列出+rc1★", r.returncode == 1 and "idle" in r.stdout.lower(), r.stdout)
    check("已經不喊的不算", "fixed" not in r.stdout.lower(), r.stdout)
    check("硬擋不算", "hard" not in r.stdout.lower(), r.stdout)
    r = run(v, "gov", "--nags", "30", "--since", "9999")
    check("門檻抬到 30 天 → 沒有空轉 rc0", r.returncode == 0 and "沒有空轉" in r.stdout, r.stdout)
    print("  ✓ t_gov_nags_detects_idle_reminders")


def t_finding_kind_ledger_and_stats():
    """流程自產工作量(Issues/流程自產工作量未量測 的入口):record 可為每條發現標 code/spec/process,
    全集要對得上;gov --stats 算 process 佔比。"""
    import json as _j, subprocess as _sp
    v = mkvault(); spec = v / "Projects" / "fk.md"; spec.write_text("s\n", encoding="utf-8"); h = _sha256_of(spec)
    rep = v.parent / "r1-s1.md"; rep.write_text("severity: minor\n## f1\nseverity: minor\n## f2\nseverity: minor\n## f3\nseverity: minor\n引句：「這是一段足夠長的快照內容」\n", encoding="utf-8")
    snap = v.parent / "r1-snapshot.md"; snap.write_text("這是一段足夠長的快照內容 後面還有\n", encoding="utf-8")
    base = ["canary", "record", "none", "--loop", "fk-loop", "--round", "r1", "--auditor", "a", "--severity", "minor",
            "--findings", "3", "--findings-set", "f1,f2,f3", "--refuted-set", "none", "--folded-set", "f1,f2", "--accepted-set", "f3",
            "--accept-reason", "f3=文件精度", "--report", str(rep), "--snapshot", str(snap),
            "--spec", str(spec), "--reviewed", h, "--tier", "standard"]
    r = run(v, *base, "--finding-kind", "f1=code", "--finding-kind", "f2=banana")
    check("值域外 → rc2", r.returncode == 2 and "code / spec / process" in r.stderr, r.stderr)
    r = run(v, *base, "--finding-kind", "f1=code")
    check("沒標齊 → rc2", r.returncode == 2 and "每條發現各標一個" in r.stderr, r.stderr)
    # 擋下時把補齊後要帶的旗標整串印出來,已標的照原值、沒標的留待填(Issues/記帳標發現分類要嘛全標要嘛被擋)
    check("沒標齊 → 講還沒標的是哪幾條,並印補齊後整串旗標(已標的 f1 照原值、f2 f3 留待填)",
          "還沒標的:f2、f3" in r.stderr
          and "--finding-kind f1=code --finding-kind 'f2=<code|spec|process>' --finding-kind 'f3=<code|spec|process>'" in r.stderr, r.stderr)
    r = run(v, *base, "--finding-kind", "f1=code", "--finding-kind", "f2=spec", "--finding-kind", "f3=spec", "--finding-kind", "f9=code")
    check("多標了不在發現清單裡的 → rc2,講多出來的是哪一條,補齊後那串不含它",
          r.returncode == 2 and "不在發現清單裡的:f9" in r.stderr and "還沒標的" not in r.stderr
          and "--finding-kind f1=code --finding-kind f2=spec --finding-kind f3=spec\n" in r.stderr + "\n" and "f9=" not in r.stderr.split("照這樣帶")[-1], r.stderr)
    # 補齊提示把外來的 id 與值印到終端前要消毒(控制字元換成看得見的寫法),跟同一次擋下的前一行一致
    import contextlib as _cl, io as _io
    _m = _load_lumos_inproc()
    _buf = _io.StringIO()
    with _cl.redirect_stderr(_buf):
        _m._finding_flag_fill_hint("--finding-seat", {"a\x1b[31m": ["席\x1b[0m甲"], "zz\u202e": "x"}, {"a\x1b[31m", "b\x07", "c\U000e0041", "d\ue000"}, "<席名>")
    _out = _buf.getvalue()
    check("補齊提示不把控制字元原樣印出(ESC、響鈴、雙向覆寫、看不見的標籤字元與私用區字元都換成看得見的寫法,基本平面以外的寫成八碼;兩行都要),內容照樣在",
          not any(c in _out for c in "\x1b\x07\u202e\U000e0041\ue000") and _out.count("\\U000e0041") == 2 and _out.count("\\ue000") == 2 and "\\u001b" in _out and "\\u0007" in _out and "\\u202e" in _out
          and "還沒標的" in _out and "不在發現清單裡的" in _out and "--finding-seat" in _out, repr(_out))
    r = run(v, *base, "--finding-kind", "f1=code", "--finding-kind", "f2=process", "--finding-kind", "f3=process")
    check("標齊 → 記錄成功", r.returncode == 0, r.stderr)
    last = _j.loads((v.parent / ".canary-log.jsonl").read_text(encoding="utf-8").strip().splitlines()[-1])
    check("帳上有 finding_kinds", last.get("finding_kinds") == {"f1": "code", "f2": "process", "f3": "process"}, str(last)[:300])
    r = run(v, "gov", "--stats", "--since", "9999")
    check("★gov --stats 算出 process 佔比 67%★", "流程自己要求的文件/留痕 2(67%)" in r.stdout, r.stdout)
    # finding-kind 缺 findings-set → rc2(2026-08-27 code-refute-verdict r1 arch-align 折入:原本靜默丟失,
    # 跟新的 --refute-verdict 對齊成「缺 findings-set 就擋」,兩姊妹欄同一 edge case 同一行為)
    r = run(v, "canary", "record", "none", "--loop", "fk-x", "--round", "r1", "--auditor", "a",
            "--severity", "minor", "--findings", "1", "--report", str(rep), "--snapshot", str(snap),
            "--spec", str(spec), "--reviewed", h, "--tier", "standard", "--finding-kind", "f1=code")
    check("finding-kind 缺 findings-set → rc2(不再靜默丟失)", r.returncode == 2 and "findings-set" in r.stderr, r.stderr)
    print("  ✓ t_finding_kind_ledger_and_stats")


class _fs_since:
    """暫時改 LUMOS_FINDING_SEAT_SINCE(代碼審發現記出處席位_計劃 〈做法〉生效日);離開時還原測試總檔的預設。"""
    def __init__(self, val):
        self.val = val

    def __enter__(self):
        self.old = _os_mod.environ.get("LUMOS_FINDING_SEAT_SINCE")
        _os_mod.environ["LUMOS_FINDING_SEAT_SINCE"] = self.val
        return self

    def __exit__(self, *a):
        if self.old is None:
            _os_mod.environ.pop("LUMOS_FINDING_SEAT_SINCE", None)
        else:
            _os_mod.environ["LUMOS_FINDING_SEAT_SINCE"] = self.old


def _fs_blocked_n(root, why):
    """治理帳(臨時專案的 docs/.governance-log.jsonl)裡原因是 why 的 canary blocked 事件有幾筆。"""
    p = Path(root) / "docs" / ".governance-log.jsonl"
    if not p.exists():
        return 0
    return sum(1 for ln in p.read_text(encoding="utf-8").splitlines() if why in ln and '"blocked"' in ln)


def t_canary_record_finding_seat():
    """[代碼審發現記出處席位 S1 到 S7、S10、S11] 載體記帳的 --finding-seat:必填條件(照生效日與迴圈種類)、
    涵蓋全集(發現清單加重現不到清單)、席名要是同輪帳上的 auditor、擋下不寫帳且留 blocked 事件;處置閘判定不受這欄影響;
    loop next 的代碼審載體範本帶上這個旗標、設計審不帶。判準來源:計劃〈預期值表〉各列。"""
    import shutil as _sh, json as _j
    root, v, rr, snap = _mr_project("gctl-fseat-")
    try:
        f = _mr_files(rr, "fs", A=("minor", "minor"), B=("minor",))
        A, B = f["A"], f["B"]
        intake = rr / "r1-intake.md"
        intake.write_text("# 收貨\n\n| id | 重現 |\n|---|---|\n| g1 | MISS 照報告步驟跑不出來 |\n", encoding="utf-8")
        led = root / "docs" / ".canary-log.jsonl"

        def carrier(lid, fset, *seats, folded=None, refuted="none", extra=()):
            ex = list(extra)
            for s_ in seats:
                ex += ["--finding-seat", s_]
            if refuted != "none":
                ex += ["--intake", str(intake)]
            return _mr_carrier(v, lid, B, snap, "minor", fset, folded=folded if folded is not None else fset,
                               refuted=refuted, extra=ex)

        def blocked(tag, r, n0, *want):
            check(f"{tag}:rc2 且帳本不變" + (f"、訊息含 {want}" if want else ""),
                  r.returncode == 2 and _mr_ledger_n(root) == n0 and all(w in r.stderr for w in want), r.stderr[-500:])

        with _fs_since("2000-01-01T00:00:00+08:00"):
            lid = "code-fs"
            check("前置:正確性席帳寫得進(席位列不必填)", _mr_seat(v, lid, "正確性-sonnet", "minor", A, snap).returncode == 0)
            # S1:必填卻沒帶
            n0, b0 = _mr_ledger_n(root), _fs_blocked_n(root, "finding-seat-missing")
            r = carrier(lid, "c1")
            blocked("S1 生效後代碼審載體沒帶", r, n0, "--finding-seat")
            check("S1 治理帳多一筆 finding-seat-missing", _fs_blocked_n(root, "finding-seat-missing") == b0 + 1)
            # S2:缺 id(含只在重現不到清單裡的)
            n0 = _mr_ledger_n(root)
            r = carrier(lid, "c1,a1", "c1=正確性-sonnet", "a1=正確性-sonnet", refuted="g1=照報告步驟跑不出來")
            blocked("S2 重現不到的 g1 沒席位", r, n0, "g1")
            check("S2b 擋下時印補齊後整串旗標(已標的照原值、沒標的 g1 留待填)",
                  "--finding-seat 'a1=正確性-sonnet' --finding-seat 'c1=正確性-sonnet' --finding-seat 'g1=<席名>'" in r.stderr and "還沒標的:g1" in r.stderr and r.stderr.count("還沒標的") == 1, r.stderr[-600:])
            # S3:席名不在同輪帳上
            n0, b0 = _mr_ledger_n(root), _fs_blocked_n(root, "finding-seat-unknown")
            r = carrier(lid, "c1", "c1=資安-sonnet")
            blocked("S3 席名不在同輪帳上", r, n0, "資安-sonnet", "正確性-sonnet", "載體最後記")
            check("S3 治理帳多一筆 finding-seat-unknown", _fs_blocked_n(root, "finding-seat-unknown") == b0 + 1)
            check("前置:別的迴圈有邊界席", _mr_seat(v, "code-fs-other", "邊界-sonnet", "minor", A, snap).returncode == 0)
            n0 = _mr_ledger_n(root)
            blocked("S3 那一席只在別的迴圈帳上也不算", carrier(lid, "c1", "c1=邊界-sonnet"), n0, "邊界-sonnet")
            # S4:鍵在全集外、寫法不對
            for tag, s_ in (("鍵在全集外", "z9=正確性-sonnet"), ("沒有等號", "c1"), ("id 空白", "=正確性-sonnet"), ("席名空白", "c1= ")):
                n0 = _mr_ledger_n(root)
                if tag == "鍵在全集外":
                    blocked(f"S4 {tag}", carrier(lid, "c1", "c1=正確性-sonnet", s_), n0, "不在發現清單")
                else:
                    blocked(f"S4 {tag}", carrier(lid, "c1", s_), n0, "id=<席名>")
            # S7:沒帶 --findings-set
            n0 = _mr_ledger_n(root)
            r = run(v, "canary", "record", "none", "--loop", lid, "--round", "r1", "--auditor", "載體-sonnet", "--severity", "minor",
                    "--report", str(B), "--snapshot", str(snap), "--spec", str(snap), "--reviewed", _sha256_of(snap),
                    "--finding-seat", "c1=正確性-sonnet")
            blocked("S7 沒帶 --findings-set", r, n0, "--findings-set")
            # S5:合法——一條兩席、同席重複、前面多空白;存帳上 auditor 原字串
            r = carrier(lid, "c1,a1", "c1=正確性-sonnet", "c1= 載體-sonnet", "a1=正確性-sonnet", "a1=正確性-sonnet ")
            check("S5 合法 → rc0", r.returncode == 0, r.stderr[-400:])
            last = [x for x in _mr_rows(root, lid) if "findings_set" in x][-1]
            check("S5 帳上 finding_seats 照順序、去重、存原字串",
                  last.get("finding_seats") == {"c1": ["正確性-sonnet", "載體-sonnet"], "a1": ["正確性-sonnet"]}, str(last.get("finding_seats")))
            # S3:那一席只在同迴圈的上一輪帳上,這一輪不能用(席名只認同輪)
            n0 = _mr_ledger_n(root)
            r = _mr_carrier(v, lid, B, snap, "minor", "c5", folded="c5", extra=["--round", "r2", "--finding-seat", "c5=正確性-sonnet"])
            blocked("S3 那一席只在上一輪帳上也不算", r, n0, "正確性-sonnet", "r2")
            # S5:NFC 不同形的席名比得上,帳上存的是那一席記帳時的原字串
            check("前置:帶組合字元席名的席位列", _mr_seat(v, "code-fs-nfc", "Caf\u00e9-sonnet", "minor", A, snap).returncode == 0)
            r = carrier("code-fs-nfc", "c1", "c1=Cafe\u0301-sonnet")
            last = [x for x in _mr_rows(root, "code-fs-nfc") if "findings_set" in x][-1] if r.returncode == 0 else {}
            check("S5 NFC 不同形也比得上、存帳上原字串", r.returncode == 0 and last.get("finding_seats") == {"c1": ["Caf\u00e9-sonnet"]},
                  r.stderr[-300:] + str(last.get("finding_seats")))
            # S6:設計審不必填;但給了不全照擋(S2 後半)
            r = carrier("fs-design", "c1")
            check("S6 設計審載體不帶 → rc0", r.returncode == 0, r.stderr[-300:])
            n0 = _mr_ledger_n(root)
            blocked("S2 設計審給了不全也擋", carrier("fs-design2", "c1,c2", "c1=載體-sonnet"), n0, "c2")
            # S6:code 開頭沒連字號的照代碼審從嚴
            n0 = _mr_ledger_n(root)
            blocked("S6 codexfs 從嚴必填", carrier("codexfs", "c1"), n0, "--finding-seat")
            # 沒帶 --loop 的載體帶了席位:核對不了同輪席名,擋(代碼審 r1 邊界 1)
            n0 = _mr_ledger_n(root)
            r = run(v, "canary", "record", "none", "--auditor", "載體-sonnet", "--severity", "minor", "--report", str(B),
                    "--snapshot", str(snap), "--spec", str(snap), "--reviewed", _sha256_of(snap), "--findings-set", "c1",
                    "--folded-set", "c1", "--accepted-set", "none", "--refuted-set", "none", "--finding-seat", "c1=亂寫")
            blocked("沒帶 --loop 卻帶席位", r, n0, "--loop")
            # 首筆帳時間讀不動:壞資料不放行
            check("前置:壞時間迴圈的席位列", _mr_seat(v, "code-fs-badts", "正確性-sonnet", "minor", A, snap).returncode == 0)
            _ledger_patch_last(led, "code-fs-badts", ts="不是時間")
            n0 = _mr_ledger_n(root)
            b0 = _fs_blocked_n(root, "finding-seat-badts")
            blocked("首筆帳時間讀不動、沒帶席位 → 擋(判不了生效前後)", carrier("code-fs-badts", "c1"), n0, "時間讀不動", "補帶 --finding-seat")
            check("時間讀不動那種擋下也留事件", _fs_blocked_n(root, "finding-seat-badts") == b0 + 1)
        # S6:首筆帳早於生效日 → 不必填
        check("前置:舊迴圈的席位列", _mr_seat(v, "code-fs-old", "正確性-sonnet", "minor", A, snap).returncode == 0)
        _ledger_patch_last(led, "code-fs-old", ts="2020-01-01T09:00:00+08:00")
        with _fs_since("2025-01-01T00:00:00+08:00"):
            r = carrier("code-fs-old", "c1")
            check("S6 首筆帳早於生效日 → 不帶也 rc0", r.returncode == 0, r.stderr[-300:])
        # S6:同一迴圈首筆在生效前、後面輪次在生效後 → 照首筆算,不必填(代碼審 r1 正確性 2:取最早那筆)
        check("前置:混合迴圈首筆", _mr_seat(v, "code-fs-mix", "正確性-sonnet", "minor", A, snap).returncode == 0)
        _ledger_patch_last(led, "code-fs-mix", ts="2020-01-01T09:00:00+08:00")
        check("前置:混合迴圈第二筆(生效後)", _mr_seat(v, "code-fs-mix", "邊界-sonnet", "minor", A, snap).returncode == 0)
        with _fs_since("2025-01-01T00:00:00+08:00"):
            r = carrier("code-fs-mix", "c1")
            check("S6 首筆在生效前、後面在生效後 → 不帶也 rc0", r.returncode == 0, r.stderr[-300:])
        # 生效日覆寫寫成純日期也認(跟其他 *_SINCE 一樣)
        with _fs_since("2000-01-01"):
            n0 = _mr_ledger_n(root)
            blocked("覆寫寫純日期也生效", carrier("code-fs-date", "c1"), n0, "--finding-seat")
        # 覆寫把本來要填的推遲時,stderr 提一行(代碼審 r1 資安 2:殘留的覆寫不能靜默關掉必填)
        check("前置:未來迴圈首筆", _mr_seat(v, "code-fs-future", "正確性-sonnet", "minor", A, snap).returncode == 0)
        _ledger_patch_last(led, "code-fs-future", ts="2030-01-01T09:00:00+08:00")
        r = carrier("code-fs-future", "c1")
        check("覆寫推遲必填:rc0 且 stderr 提醒覆寫中", r.returncode == 0 and "LUMOS_FINDING_SEAT_SINCE" in r.stderr, r.stderr[-300:])
        gl = root / "docs" / ".governance-log.jsonl"
        check("覆寫推遲必填:治理帳留一筆 finding-seat-since-overridden(代碼審 r2 資安 1)",
              gl.exists() and "finding-seat-since-overridden" in gl.read_text(encoding="utf-8"))
        # 覆寫寫成遠期純日期:生效日前後都要放行(代碼審 r2 正確性 1:只測 2000-01-01 的話,過了常數生效日就分不出修前修後)
        with _fs_since("2999-01-01"):
            r = carrier("code-fs-date2", "c1")
            check("覆寫寫遠期純日期 → 不帶也 rc0", r.returncode == 0, r.stderr[-300:])
        # 本筆早於生效日(測試預設 9999)時,帳上壞時間的列不擋(代碼審 r2 整合 4:回退成 9999 時要真的變回選填)
        check("前置:壞時間迴圈二", _mr_seat(v, "code-fs-badts2", "正確性-sonnet", "minor", A, snap).returncode == 0)
        _ledger_patch_last(led, "code-fs-badts2", ts="不是時間")
        r = carrier("code-fs-badts2", "c1")
        check("本筆早於生效日:帳上有壞時間也不擋", r.returncode == 0, r.stderr[-300:])
        # S6:空帳、本筆時間早於生效日(測試總檔預設 9999)→ 不必填
        r = carrier("code-fs-empty", "c1")
        check("S6 空帳、本筆早於生效日 → rc0", r.returncode == 0, r.stderr[-300:])
        # S10:處置閘判定不受這欄影響(好的、型別壞掉的、不帶)
        with _fs_since("2000-01-01T00:00:00+08:00"):
            check("前置:g 迴圈席位", _mr_seat(v, "code-fs-g", "正確性-sonnet", "minor", A, snap).returncode == 0)
            check("前置:g 迴圈載體帶好的席位", carrier("code-fs-g", "c1", "c1=正確性-sonnet").returncode == 0)
        check("前置:g2 迴圈席位", _mr_seat(v, "code-fs-g2", "正確性-sonnet", "minor", A, snap).returncode == 0)
        check("前置:g2 迴圈載體不帶", carrier("code-fs-g2", "c1").returncode == 0)
        _mr_append(root, "code-fs-g", "code-fs-g3", False)
        _mr_append(root, "code-fs-g", "code-fs-g3", True, finding_seats={"c1": "正確性"})
        gs = [_mr_gate(v, root, x, snap) for x in ("code-fs-g", "code-fs-g2", "code-fs-g3")]
        check("S10 三份處置閘判定相同", len({g.returncode for g in gs}) == 1 and len({("PASS" in g.stdout) for g in gs}) == 1,
              " | ".join(f"{g.returncode}:{g.stdout[-120:]}" for g in gs))
        check("S10 壞型別不噴例外", all("Traceback" not in g.stderr for g in gs), gs[2].stderr[-300:])
        # S11:loop next 範本
        def tpl(lid_, tier):
            r_ = run(v, "loop", "next", lid_, "--tier", tier, "--orchestrator", "claude", "--spec", str(snap), "--json")
            try:
                return _j.loads(r_.stdout.strip().splitlines()[-1]).get("disposal_cmd") or ""
            except (ValueError, IndexError):
                return "解析不了:" + r_.stdout[-200:] + r_.stderr[-200:]
        dc, dd = tpl("code-fs-next", "high"), tpl("fs-next-design", "standard")
        check("S11 代碼審範本含 --finding-seat", "--finding-seat <id=席名>" in dc, dc)
        rh = run(v, "loop", "next", "code-fs-next2", "--tier", "standard", "--orchestrator", "claude", "--spec", str(snap), "--json")
        try:
            hints = _j.loads(rh.stdout.strip().splitlines()[-1]).get("hints") or []
        except (ValueError, IndexError):
            hints = []
        check("S11 standard 代碼審也提示載體最後記與 --finding-seat", any("--finding-seat" in h and "載體最後記" in h for h in hints), str(hints)[:300])
        check("S11 設計審範本不含", "--finding-seat" not in dd and "--findings-set" in dd, dd)
    finally:
        _sh.rmtree(root, ignore_errors=True)


def t_finding_seat_docs_match_since():
    """[代碼審發現記出處席位 S12] 參考手冊、命令速查寫的「目前 YYYY-MM-DD」要等於程式常數 _FINDING_SEAT_SINCE 的日期
    (代碼審 r2 整合 5、通才 2:日期手抄在三處,改常數漏改就會說不同的日期)。"""
    import re as _re
    root = Path(GRAPHCTL).resolve().parent.parent
    src = (root / "scripts" / "lumos").read_text(encoding="utf-8")
    m = _re.search(r'^_FINDING_SEAT_SINCE = "(\d{4}-\d{2}-\d{2})', src, _re.M)
    check("程式裡讀得到生效日常數", bool(m))
    day = m.group(1) if m else "?"
    # 入口頁 SKILL.md 不寫日期(t_skill_entry_pages_no_dated_history 限入口頁日期 ≤3),只寫「見程式常數」;日期只留在這兩份
    for rel in ("skills/lumos-code-loop/reference.md", "skills/lumos-project-notes/commands/06-代碼審與推送.md"):
        txt = (root / rel).read_text(encoding="utf-8")
        days = set(_re.findall(r"_FINDING_SEAT_SINCE`?[,,]目前 (\d{4}-\d{2}-\d{2})", txt))
        check(f"{rel} 寫的生效日跟常數一致", days == {day}, f"文件 {sorted(days)},常數 {day}")


def t_gov_stats_finding_seat():
    """[代碼審發現記出處席位 S8、S9] gov --stats 的逐席沒用率:只算近 56 天、每筆載體列各算一次(兩輪都用 a1 算兩條)、
    輪次記號併回同一席、不同模型分開、樣本少標示、同數依席名排;壞型別整列略過不噴例外;窗口內沒資料就整段不印。
    判準來源:計劃〈預期值表〉S8、S9 各列(Tricorder 逐條顯示的發現各算一次、沒採取行動=沒用)。"""
    import json as _j, datetime as _dt
    def ts(days_ago):
        return (_dt.datetime.now().astimezone() - _dt.timedelta(days=days_ago)).isoformat(timespec="seconds")

    def row(loop, rnd, when, fs, fo, ac, rf, seats):
        return {"ts": when, "kind": "none", "auditor": "載體-sonnet", "token": f"CANARY-{loop}-{rnd}", "loop": loop, "round": rnd,
                "severity": "minor", "findings": len(fs), "findings_set": fs, "folded_set": fo, "accepted_set": ac,
                "refuted_set": rf, "finding_seats": seats}
    import time as _t
    v = mkvault()
    rows = [
        row("code-s", "r1", ts(4), ["c1"], [], ["c1"], [], {"c1": ["舊載體-sonnet"]}),   # 同輪較早那筆:只取最後一筆,不算
        row("code-s", "r1", ts(3), ["c1", "a1"], ["c1"], ["a1"], [], {"c1": ["正確性-sonnet"], "a1": ["架構對齊-sonnet"]}),
        row("code-s", "r2", ts(2), ["c2", "c3", "c4"], ["c2", "c3", "c4"], [], ["a1"],
            {"a1": ["架構對齊r2-sonnet"], "c2": ["正確性-sonnet", "通才-opus"], "c3": ["通才-opus"], "c4": ["通才-opus"]}),
        row("code-s", "r3", ts(57), ["c9"], [], ["c9"], [], {"c9": ["正確性-sonnet"]}),
        row("code-t", "r1", ts(55), ["x1"], ["x1"], [], [], {"x1": ["資源-sonnet"]}),
        dict(row("code-u", "r1", ts(1), ["y1"], [], ["y1"], [], {"y1": "壞席-sonnet"}), auditor="壞列-sonnet"),
        dict(row("code-w", "r1", ts(1), ["w1"], ["w1"], [], [], {"w1": ["好席-sonnet"]}), auditor="好列-sonnet"),
        row("code-v", "r1", ts(1), ["v1", "v2", "v3", "v4"], ["v1", "v2", "v3", "v4"], [], [],
            {"v1": ["外家-gemini-2-flash"], "v2": ["外家-gemini-3-flash"], "v3": ["外家codex-gpt-5.6-terra"], "v4": ["外家finder2-codex"]}),
        row("code-x", "r1", ts(1), ["x1", "x2", "x3", "x4", "x5"], ["x1", "x2", "x3", "x4", "x5"], [], [],
            {"x1": ["正確性-2-sonnet"], "x2": ["外家codex-5-mini"], "x3": ["外家codex-6-mini"], "x4": [" 空白席-sonnet "], "x5": ["空白席-sonnet"]}),
        row("code-y", "r1", ts(1), ["y9"], ["y9"], [], [], {"y9": ["長" + "1" * 100000 + "_-x"]}),
    ]
    (v.parent / ".canary-log.jsonl").write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    t0 = _t.time()
    r = run(v, "gov", "--stats", "--since", "9999")
    took = _t.time() - t0
    out = r.stdout
    check("S8 帶十萬字元席名的統計 10 秒內跑完(代碼審 r2 資源 1:去尾數字要線性)", took < 10, f"{took:.1f}s")
    check("S9 壞型別不噴例外", r.returncode == 0 and "Traceback" not in r.stderr, r.stderr[-300:])
    check("S8 有逐席沒用率段", "逐席沒用率" in out, out[-800:])
    seg = out[out.find("逐席沒用率"):] if "逐席沒用率" in out else ""
    lines = [ln.strip() for ln in seg.splitlines()[1:16] if ln.strip().startswith(("正確性-sonnet", "架構對齊", "通才", "資源", "壞席"))]
    check("S8 模型版本號不被當輪次記號去掉(不同模型分開列)",
          all(x in seg for x in ("外家-gemini-2-flash:1 條", "外家-gemini-3-flash:1 條", "外家codex-gpt-5.6-terra:1 條")), seg[:600])
    check("S8 數字前是連字號時不去(不產生雙連字號、不併不同模型版本)",
          "--sonnet" not in seg and "--mini" not in seg and "外家codex-5-mini:1 條" in seg and "外家codex-6-mini:1 條" in seg, seg[:900])
    check("S8 席名前後空白先去掉再併(代碼審 r2 邊界 2)", "空白席-sonnet:2 條" in seg, seg[:900])
    check("S8 英文字尾的 r 不當輪次記號(外家finder2-codex 併成 外家finder-codex)", "外家finder-codex:1 條" in seg and "外家finde-" not in seg, seg[:600])
    want = ["架構對齊-sonnet:2 條,沒用 2(100%,樣本少)", "正確性-sonnet:2 條,沒用 0(0%,樣本少)",
            "資源-sonnet:1 條,沒用 0(0%,樣本少)", "通才-opus:3 條,沒用 0(0%,樣本少)"]
    check("S8 逐席數字跟手算一致、輪次記號併回、同數依席名排、57 天前不算、55 天前算", lines == sorted(want, key=lambda s_: (-int(s_.split(":")[1].split(" ")[0]), s_)),
          str(lines))
    check("S9 壞型別那列不計", "壞席" not in seg, seg[:400])
    check("S8 同輪較早那筆載體不算", "舊載體" not in seg, seg[:400])
    check("S8 條數多的排前面(通才-opus 3 條排第一)", lines[:1] == ["通才-opus:3 條,沒用 0(0%,樣本少)"], str(lines))
    rg = run(v, "gov", "--since", "9999", "--full")
    check("S9 lumos gov 略過壞型別那列、照收好的", "壞列-sonnet" not in rg.stdout + rg.stderr and "好列-sonnet" in rg.stdout, rg.stdout[-600:])
    check("S8 段尾印口徑", "放行不一定是雜訊" in seg, seg[-300:])
    v2 = mkvault()
    (v2.parent / ".canary-log.jsonl").write_text(_j.dumps(row("code-z", "r1", ts(1), ["c1"], ["c1"], [], [], None), ensure_ascii=False) + "\n", encoding="utf-8")
    r = run(v2, "gov", "--stats", "--since", "9999")
    check("S9 窗口內沒有帶這欄的載體 → 整段不印", r.returncode == 0 and "逐席沒用率" not in r.stdout, r.stdout[-300:])
