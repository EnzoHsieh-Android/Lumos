# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_032_enforcement_vendored:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ══ query 結構化查詢(WHERE over 標籤家族;[[Projects/圖譜結構化查詢_計劃]]) ══

def _mk_query_vault():
    """query 測試共用小庫:標籤家族×狀態×合約×連結 交叉樣本。"""
    v = mkvault()
    write(v, "Systems/Pay.md",
          "type: system\nstatus: done\ntags:\n  - type/system\n  - status/done\n  - risk/金流\n"
          "summary: |-\n  KEY:★INVARIANT★ 金流恆等一條 [test:t_dummy]\n",
          body="# Pay\n[[Systems/Hub]]\n")
    write(v, "Systems/Prose.md",
          "type: system\nstatus: done\ntags:\n  - type/system\n  - status/done\n  - risk/金流\n",
          body="# Prose\n散文裡提到 ★INVARIANT★ 三個字但不是合約行\n")
    write(v, "Issues/OpenPay.md",
          "type: issue\nstatus: open\ntags:\n  - type/issue\n  - status/open\n  - risk/金流\n  - priority/P1\n",
          body="# OpenPay\n[[Systems/Hub]]\n")
    write(v, "Issues/DonePay.md",
          "type: issue\nstatus: done\ntags:\n  - type/issue\n  - status/done\n  - risk/金流\n",
          body="# DonePay\n")
    write(v, "Systems/Hub.md",
          "type: system\nstatus: doing\ntags:\n  - type/system\n  - status/doing\n",
          body="# Hub\n[[Issues/Free]]\n")
    write(v, "Issues/Free.md",
          "type: issue\nstatus: open\ntags:\n  - type/issue\n  - status/open\n",
          body="# Free\n")
    write(v, "Systems/DeadPay.md",
          "type: system\nstatus: superseded\ntags:\n  - type/system\n  - status/superseded\n  - risk/金流\n",
          body="# DeadPay\n")
    return v


def t_query_tag_and():
    """--tag 可重複=AND;命中列出 rel [status]。"""
    v = _mk_query_vault()
    r = run(v, "query", "--tag", "risk/金流", expect_rc=0)
    for rel in ("Systems/Pay.md", "Systems/Prose.md", "Issues/OpenPay.md", "Issues/DonePay.md"):
        check(f"單 tag 命中 {rel}", rel in r.stdout, r.stdout)
    check("單 tag 不含無標節點 Hub", "Systems/Hub.md" not in r.stdout, r.stdout)
    check("輸出帶狀態欄", "[open]" in r.stdout and "[done]" in r.stdout, r.stdout)
    r2 = run(v, "query", "--tag", "risk/金流", "--tag", "priority/P1", expect_rc=0)
    check("雙 tag=AND 只剩 OpenPay", "Issues/OpenPay.md" in r2.stdout, r2.stdout)
    check("雙 tag=AND 排除單命中 Pay", "Systems/Pay.md" not in r2.stdout, r2.stdout)


def t_query_no_tag_and_active():
    """--no-tag 排除;--active=狀態不在收案態。"""
    v = _mk_query_vault()
    r = run(v, "query", "--tag", "risk/金流", "--no-tag", "type/issue", expect_rc=0)
    check("--no-tag 排除 issue 型", "Issues/OpenPay.md" not in r.stdout and "Issues/DonePay.md" not in r.stdout, r.stdout)
    check("--no-tag 保留 system 型", "Systems/Pay.md" in r.stdout, r.stdout)
    r2 = run(v, "query", "--tag", "risk/金流", "--active", expect_rc=0)
    check("--active 保留 open", "Issues/OpenPay.md" in r2.stdout, r2.stdout)
    check("--active 排除 done", "Issues/DonePay.md" not in r2.stdout and "Systems/Pay.md" not in r2.stdout, r2.stdout)


def t_query_contract_uses_real_parser():
    """--contract 沿用 extract_contracts:只認 KEY 行標準格式,散文提及不算。"""
    v = _mk_query_vault()
    r = run(v, "query", "--tag", "risk/金流", "--contract", expect_rc=0)
    check("真合約節點 Pay 命中", "Systems/Pay.md" in r.stdout, r.stdout)
    check("★散文提及 Prose 不命中(真解析器)★", "Systems/Prose.md" not in r.stdout, r.stdout)
    check("無合約 issue 不命中", "Issues/OpenPay.md" not in r.stdout, r.stdout)


def t_query_linked_scope():
    """--linked <節點>:範圍縮到連入+連出 1-hop 鄰居(不含錨點自己)。"""
    v = _mk_query_vault()
    # Hub 的鄰居:連入 Pay/OpenPay,連出 Free。DonePay/Prose 無連結不在鄰域。
    r = run(v, "query", "--linked", "Hub", "--tag", "status/open", expect_rc=0)
    check("鄰域內 open 命中 OpenPay", "Issues/OpenPay.md" in r.stdout, r.stdout)
    check("鄰域內連出方向也算(Free)", "Issues/Free.md" in r.stdout, r.stdout)
    check("鄰域外不入列(DonePay)", "Issues/DonePay.md" not in r.stdout, r.stdout)
    check("錨點自己不入列", "Systems/Hub.md" not in r.stdout, r.stdout)
    rbad = run(v, "query", "--linked", "沒這個節點", "--tag", "risk/金流")
    check("--linked 查無節點 rc2", rbad.returncode == 2, f"rc={rbad.returncode}")


def t_query_forget_superseded():
    """預設排除 superseded(對齊 search 真遺忘鐵則);--include-superseded 逃生;隱藏數走 stderr。"""
    v = _mk_query_vault()
    r = run(v, "query", "--tag", "risk/金流", expect_rc=0)
    check("預設排除 superseded(DeadPay 不出)", "Systems/DeadPay.md" not in r.stdout, r.stdout)
    check("隱藏提示走 stderr 且計數=1", "已隱藏 1" in r.stderr, r.stderr)
    check("隱藏提示不污染 stdout", "已隱藏" not in r.stdout, r.stdout)
    r2 = run(v, "query", "--tag", "risk/金流", "--include-superseded", expect_rc=0)
    check("--include-superseded 召回 DeadPay", "Systems/DeadPay.md" in r2.stdout, r2.stdout)
    check("逃生模式不印隱藏提示", "已隱藏" not in r2.stderr, r2.stderr)


def t_query_bare_rc2():
    """無任何篩選旗標=rc2 拒絕(對齊 stale --candidate 慣例,不列全庫)。"""
    v = _mk_query_vault()
    r = run(v, "query")
    check("bare query rc2", r.returncode == 2, f"rc={r.returncode}\n{r.stderr}")
    check("錯誤訊息說明要帶條件", "--tag" in r.stderr, r.stderr)


def t_query_json():
    """--json:stdout 純 JSON,含 results(node/status/tags)與 hidden_superseded。"""
    import json as _json
    v = _mk_query_vault()
    r = run(v, "query", "--tag", "risk/金流", "--json", expect_rc=0)
    parsed = None
    try:
        parsed = _json.loads(r.stdout)
    except Exception:
        pass
    check("--json stdout 合法 JSON", parsed is not None, r.stdout)
    check("--json hidden_superseded=1", bool(parsed) and parsed.get("hidden_superseded") == 1, r.stdout)
    nodes = [x.get("node") for x in (parsed or {}).get("results", [])]
    check("--json results 含 Pay", "Systems/Pay.md" in nodes, r.stdout)
    check("--json results 不含 DeadPay", "Systems/DeadPay.md" not in nodes, r.stdout)
    st = next((x.get("status") for x in (parsed or {}).get("results", []) if x.get("node") == "Issues/OpenPay.md"), None)
    check("--json 帶 status 欄", st == "open", r.stdout)


def t_vendored_consumer_srconly_skip_regression():
    """★消費端假紅回歸釘([[Issues/vendored自測3紅_來源repo專用測試漏標skip]] 2026-08-17)★:
    Landmark 跑 lumos update 後 vendored 自測 3 紅,全是引用來源 repo 資產的測試
    漏掛(或掛太粗)「來源 repo 專用」skip 守衛:
    - t_precommit_whitelist_drift_guard 直讀 docs/lumos-toolchain-knowledge/Systems/
      pitfalls-code-loop.md,無守衛 → 消費端 FileNotFoundError;
    - t_s2_snr_synthetic 守衛掛在 `governance/eval`(目錄),但 Landmark **自己有**
      governance/eval(檢索考卷),只是沒有 canary_snr.py → 守衛放行後炸兩條
      (「snr 腳本 rc0」+ json 解析 EXCEPTION)。判準粒度必須到「真正要用的檔」。
      (歷史敘述;snr 測試 2026-08-26 已隨機制退場,樣本換 t_difficulty_panel_width
      ——同款精確檔守衛 governance/autonomous_loop/difficulty.py,陷阱形狀與牙齒不變)

    ★驗行為不是驗寫法★:真的搭一個消費端模擬環境(scripts/ 有、docs/ 無、
    governance/eval 目錄在但腳本不在——復刻 Landmark 的陷阱形狀),spawn 子進程
    跑這兩支,斷言 rc0 + 記成 skip + 零 ✗。把守衛拿掉/改回目錄粒度,這條會紅。"""
    import shutil as _sh
    root = Path(tempfile.mkdtemp(prefix="gctl-consumer-sim-"))
    (root / "scripts").mkdir()
    src_scripts = Path(GRAPHCTL).resolve().parent
    _sh.copy(src_scripts / "lumos", root / "scripts" / "lumos")
    (root / "scripts" / "test_lumos.py").write_text(_suite_text(), encoding="utf-8")   # 消費專案裝的是單檔包
    if (src_scripts / "hooks").is_dir():
        _sh.copytree(src_scripts / "hooks", root / "scripts" / "hooks")
    # 陷阱形狀:governance/eval 與 autonomous_loop 目錄存在(消費端有自己的考卷/腳本)
    # 但精確檔不存在(原樣本 canary_snr.py 已隨機制退場,2026-08-26 換 difficulty.py——
    # 同款「精確檔守衛」,釘的牙齒不變:守衛改回目錄粒度這條就紅)
    (root / "governance" / "eval").mkdir(parents=True)
    (root / "governance" / "autonomous_loop").mkdir(parents=True)
    # docs/ 整個不存在(消費端 vault 是自己專案的,不叫 lumos-toolchain-knowledge)
    for kw, tname in (("precommit_whitelist_drift_guard", "t_precommit_whitelist_drift_guard"),
                      ("difficulty_panel_width", "t_difficulty_panel_width"),
                      ("vendored_file_list_matches_what_install_ships", "t_vendored_file_list_matches_what_install_ships")):
        r = subprocess.run([sys.executable, str(root / "scripts" / "test_lumos.py"), "-k", kw],
                           capture_output=True, text=True)
        check(f"★消費端模擬:{tname} rc0(不紅)★", r.returncode == 0,
              (r.stdout + r.stderr)[-800:])
        check(f"消費端模擬:{tname} 記成 skip(不是靜默綠)", f"skip {tname}" in r.stdout,
              r.stdout[-800:])
        check(f"消費端模擬:{tname} 零 ✗", "✗" not in r.stdout, r.stdout[-800:])


def _enforcement_fixture(all_active=True, with_hook_events=True):
    """建一個臨時 repo+home,可選全裝好或全缺,回 (root, home)。

    ★with_hook_events 是 2026-09-08 #19 S4 加的★:判準從「有註冊就算生效」
    升格成「現在有註冊 ∧ 現在的檔案指紋對得上 ∧ 最近有一筆成功完成的事件」,
    所以「全裝好」的現場必須連事件也造出來,否則五支 hook 會是 stale/unknown。
    ★這個開關本身就是那條判準的反向對照★:關掉它,那五列必須從 active 掉下來。
    """
    import json as _j
    root = Path(tempfile.mkdtemp(prefix="gctl-enf-repo-"))
    home = Path(tempfile.mkdtemp(prefix="gctl-enf-home-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True, text=True)
    if all_active:
        # hooks 目錄 + core.hooksPath
        (root / "scripts" / "hooks").mkdir(parents=True)
        for h in ("pre-commit", "pre-push"):
            p = root / "scripts" / "hooks" / h
            p.write_text("#!/bin/sh\nexit 0\n"); p.chmod(0o755)
        subprocess.run(["git", "-C", str(root), "config", "core.hooksPath", "scripts/hooks"], capture_output=True)
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / ".github" / "workflows" / "ci.yml").write_text("name: CI\n")
        # 全域 settings 四 hook 註冊 + ★真的建出目標 .py 檔★(r1 審:註冊≠檔在,active 要兩者都成立)
        chd = home / ".claude"; (chd / "hooks").mkdir(parents=True)
        hooks = {"SessionStart": ["lumos-entry-hook.py", "ci-status-hook.py"],
                 "PreToolUse": ["impact-hook.py"], "Stop": ["check-graph-sync.py"]}
        cfg = {}
        _hook_layer = {"lumos-entry-hook.py": "session-entry-hook",
                       "ci-status-hook.py": "sessionstart-ci-status-hook",
                       "impact-hook.py": "pretooluse-impact-hook",
                       "check-graph-sync.py": "stop-graph-sync-hook",
                       "dispatch-lens-hook.py": "pretooluse-dispatch-lens-hook"}
        for ev, files in hooks.items():
            grp = {"hooks": [{"command": "python3 " + str(chd / "hooks" / f)} for f in files]}
            if ev == "PreToolUse":
                grp["matcher"] = "Edit|Write"
            cfg[ev] = [grp]
            for f in files:
                (chd / "hooks" / f).write_text("# stub\n")   # 目標檔真的存在
        (chd / "settings.json").write_text(_j.dumps({"hooks": cfg}), encoding="utf-8")
    if all_active and with_hook_events:
        # ★三條件裡的第②③條★:同 repo、同版本、近期成功完成的事件。
        # 指紋要對得上實際的 hook 檔——換版之後沒跑過就不該算生效。
        import hashlib as _h, json as _hj, datetime as _hd
        rt = root / "governance" / "runtime"; rt.mkdir(parents=True, exist_ok=True)
        _now = _hd.datetime.now().astimezone().isoformat()
        _lines = []
        for _f, _layer in _hook_layer.items():
            _fp_path = home / ".claude" / "hooks" / _f
            if not _fp_path.exists():
                continue
            _fp = _h.sha256(_fp_path.read_bytes()).hexdigest()[:16]
            _lines.append(_hj.dumps({"ts": _now, "hook": _layer, "kind": "ok",
                                     "repo": str(root.resolve()), "fp": _fp},
                                    ensure_ascii=False))
        (rt / "hook-events.jsonl").write_text("\n".join(_lines) + ("\n" if _lines else ""),
                                              encoding="utf-8")
    return root, home


def t_enforcement_all_active():
    m = _load_lumos_inproc()
    root, home = _enforcement_fixture(all_active=True)
    rows = m.enforcement_status(root=root, home=home)
    by = {r["layer"]: r["status"] for r in rows}
    check("enforcement: 入口 hook active", by.get("session-entry-hook") == "active", str(by))
    check("enforcement: impact hook active", by.get("pretooluse-impact-hook") == "active", str(by))
    check("enforcement: 圖譜同步 hook active", by.get("stop-graph-sync-hook") == "active", str(by))
    check("enforcement: ci-status hook active(r1:第 4 支不漏檢)", by.get("sessionstart-ci-status-hook") == "active", str(by))
    check("enforcement: pre-commit active", by.get("git-pre-commit") == "active", str(by))
    check("enforcement: pre-push active", by.get("git-pre-push") == "active", str(by))
    check("enforcement: python active", by.get("python") == "active", str(by))
    check("enforcement: CI workflow active", by.get("ci-workflow") == "active", str(by))
    check("enforcement: 遠端檢查恆 unknown", by.get("required-status-check") == "unknown", str(by))

    # ★反向對照:判準從「有註冊」升格成「最近真的跑過」★(2026-09-08 #19 S4)。
    # r1 外家否決席判 blocker:只用「有註冊」判不出「現在」有沒有效——
    # hook 今天上午跑過、下午被移除,舊判準照樣顯示 active。
    # 這一段把「最近成功跑過」的證據拿掉,那五列必須從 active 掉下來;
    # ★而且不准掉成 inactive★——那可能只是七天內沒被觸發,講成「沒裝」是另一種假訊號。
    root2, home2 = _enforcement_fixture(all_active=True, with_hook_events=False)
    by2 = {r["layer"]: r["status"] for r in m.enforcement_status(root=root2, home=home2)}
    for _layer in ("session-entry-hook", "pretooluse-impact-hook",
                   "stop-graph-sync-hook", "sessionstart-ci-status-hook"):
        check("★沒有近期成功紀錄 → %s 不准是 active★" % _layer,
              by2.get(_layer) != "active", str(by2))
        check("★而且不准掉成 inactive(那是「沒裝」的意思)★",
              by2.get(_layer) in ("stale", "unknown"), "%s=%s" % (_layer, by2.get(_layer)))
    check("★同一份現場裡,git 那兩道不受 hook 事件影響★(免得改判準時誤傷別列)",
          by2.get("git-pre-push") == "active" and by2.get("git-pre-commit") == "active", str(by2))


def t_enforcement_dangling_hook_degraded():
    # r1 審核心:hook 有註冊但目標 .py 檔不在 → degraded,不是 active(懸空註冊假綠)
    import json as _j
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-enf-dh-"))
    home = Path(tempfile.mkdtemp(prefix="gctl-enf-dh-home-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True)
    chd = home / ".claude"; chd.mkdir()
    # 註冊了 entry hook,但故意不建目標檔
    (chd / "settings.json").write_text(_j.dumps({"hooks": {"SessionStart": [
        {"hooks": [{"command": "python3 " + str(chd / "hooks" / "lumos-entry-hook.py")}]}]}}), encoding="utf-8")
    by = {r["layer"]: r["status"] for r in m.enforcement_status(root=root, home=home)}
    check("enforcement: 懸空 hook 註冊 → degraded 不是 active", by.get("session-entry-hook") == "degraded", str(by))


def t_enforcement_vendored_no_claudemd_unknown():
    # r1 審核心:沒 CLAUDE.md(非 lumos 專案)vendored-cli 該 unknown,不是假綠 active
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-enf-nv-"))
    home = Path(tempfile.mkdtemp(prefix="gctl-enf-nv-home-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True)
    by = {r["layer"]: r["status"] for r in m.enforcement_status(root=root, home=home)}
    check("enforcement: 無 CLAUDE.md → vendored unknown", by.get("vendored-cli") == "unknown", str(by))


def t_enforcement_vendored_source_unreachable_unknown():
    # r2 審核心:有 CLAUDE.md+版本戳,但來源 clone 不可達 → unknown,不是假綠 active
    import os
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-enf-vsu-"))
    home = Path(tempfile.mkdtemp(prefix="gctl-enf-vsu-home-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True)
    (root / "CLAUDE.md").write_text("<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 -->\nx\n<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n", encoding="utf-8")
    nowhere = Path(tempfile.mkdtemp(prefix="gctl-enf-nosrc-")) / "nope"
    old = os.environ.get("LUMOS_HOME")
    os.environ["LUMOS_HOME"] = str(nowhere)
    try:
        by = {r["layer"]: r["status"] for r in m.enforcement_status(root=root, home=home)}
    finally:
        if old is None:
            os.environ.pop("LUMOS_HOME", None)
        else:
            os.environ["LUMOS_HOME"] = old
    check("enforcement: 版本戳在但來源不可達 → unknown 不假綠", by.get("vendored-cli") == "unknown", str(by))


def t_enforcement_vendored_uptodate_active():
    # r2 審:版本戳與來源相等且來源可達 → active(來源用本 repo 自己,版本戳抄本 repo 現行常數)
    import os, re as _re
    m = _load_lumos_inproc()
    src = Path(os.environ.get("LUMOS_HOME") or (Path.home() / "harness" / "lumos-toolchain"))
    srclumos = src / "scripts" / "lumos"
    if not srclumos.exists():
        raise _SrcOnly("來源不可達,uptodate 這段沒驗到")
    mm = _re.search(r'^LUMOS_VERSION\s*=\s*"(v\d+\.\d+)"', srclumos.read_text(encoding="utf-8", errors="replace"), _re.M)
    if not mm:
        raise _SrcOnly("來源沒有版本常數,uptodate 這段沒驗到")
    ver = mm.group(1)
    root = Path(tempfile.mkdtemp(prefix="gctl-enf-vut-"))
    home = Path(tempfile.mkdtemp(prefix="gctl-enf-vut-home-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True)
    (root / "CLAUDE.md").write_text(f"<!-- LUMOS:GRAPH-DISCIPLINE:START {ver} -->\nx\n<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n", encoding="utf-8")
    by = {r["layer"]: r["status"] for r in m.enforcement_status(root=root, home=home)}
    check("enforcement: 版本戳=來源且可達 → active", by.get("vendored-cli") == "active", str(by))


def t_enforcement_anchor_degraded():
    # 補分支覆蓋:anchor baseline 存在但某錨點 sha 不符 → degraded
    import json as _j, hashlib
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gctl-enf-anc-"))
    home = Path(tempfile.mkdtemp(prefix="gctl-enf-anc-home-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True)
    (root / "scripts").mkdir()
    f = root / "scripts" / "x.py"; f.write_text("real\n")
    (root / "governance").mkdir()
    (root / "governance" / "anchor-baseline.json").write_text(
        _j.dumps({"anchors": {"scripts/x.py": hashlib.sha256(b"DIFFERENT\n").hexdigest()}}), encoding="utf-8")
    by = {r["layer"]: r["status"] for r in m.enforcement_status(root=root, home=home)}
    check("enforcement: anchor sha 不符 → degraded", by.get("anchor-baseline") == "degraded", str(by))


def t_enforcement_all_inactive():
    m = _load_lumos_inproc()
    root, home = _enforcement_fixture(all_active=False)
    rows = m.enforcement_status(root=root, home=home)
    by = {r["layer"]: r["status"] for r in rows}
    check("enforcement: 缺 hook 註冊 inactive", by.get("session-entry-hook") == "inactive", str(by))
    check("enforcement: 缺 pre-commit inactive", by.get("git-pre-commit") == "inactive", str(by))
    check("enforcement: 缺 CI inactive", by.get("ci-workflow") == "inactive", str(by))


def t_install_hints_init_in_uninit_repo():
    """新專案根跑 install 要指到 lumos init(Issues/新專案跑install不會提示要init)。
    輸入:①沒接上的 git repo(無圖譜、無 vendored 工具)②已接上的(有 docs/x-knowledge、scripts/lumos 與 CLAUDE.md)③非 git 目錄④只有圖譜。
    預期:只有①印「還沒接上…lumos init」。判準來源:Issue〈什麼條件算修好〉。
    應抓到:install 不看目前目錄(原缺陷)、或不分接上與否一律印(退化成噪音)。"""
    if sys.platform == "win32":
        raise _SrcOnly("Windows 不跑 symlink 安裝")
    import subprocess, os, re as _re
    home = Path(os.path.expanduser("~"))
    check("★前置★ 跑在拋棄式家目錄裡(install 會寫家目錄)", "gctl-run-" in str(home), str(home))
    raw = Path(tempfile.mkdtemp(prefix="gctl-inst-raw-"))
    subprocess.run(["git", "-C", str(raw), "init", "-q"], capture_output=True)
    wired = Path(tempfile.mkdtemp(prefix="gctl-inst-wired-"))
    subprocess.run(["git", "-C", str(wired), "init", "-q"], capture_output=True)
    (wired / "docs" / "w-knowledge" / "Systems").mkdir(parents=True)
    (wired / "scripts" / "hooks").mkdir(parents=True)   # 掛鉤目錄也算接上判準的一部分(缺它也算沒接上)
    (wired / "scripts" / "lumos").write_text("# vendored\n", encoding="utf-8")
    (wired / "CLAUDE.md").write_text("# CLAUDE.md\n", encoding="utf-8")   # init 過的專案一定有(缺它也算沒接上)
    plain = Path(tempfile.mkdtemp(prefix="gctl-inst-plain-"))
    half = Path(tempfile.mkdtemp(prefix="gctl-inst-half-"))   # 只有圖譜、沒有 vendored 工具(中間態)
    subprocess.run(["git", "-C", str(half), "init", "-q"], capture_output=True)
    (half / "docs" / "h-knowledge" / "Systems").mkdir(parents=True)
    outs = {}
    for tag, d in (("raw", raw), ("wired", wired), ("plain", plain), ("half", half)):
        r = subprocess.run([sys.executable, GRAPHCTL, "install", "--force"], cwd=str(d),
                           capture_output=True, text=True, env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(d.parent)))
        outs[tag] = r.stdout + r.stderr
        outs[tag + ".out"] = r.stdout
    check("沒接上的 repo:install 結尾提示要在專案根跑 lumos init(沒有圖譜,不用 --force)",
          "還沒接上" in outs["raw"] and _re.search(r"^\s*lumos init$", outs["raw"], _re.M) is not None, outs["raw"][-400:])
    check("⚠ 提示走 stderr(跟同一指令的 PATH 提醒同管道),stdout 沒有", "還沒接上" not in outs["raw.out"], outs["raw.out"][-400:])
    check("已接上的 repo:不印還沒接上", "還沒接上" not in outs["wired"], outs["wired"][-400:])
    check("只有圖譜、沒有 vendored 工具:也算還沒接上,而且要帶 --force(不帶 --force 的 init 在既有圖譜上只刷紀律區塊)",
          "還沒接上" in outs["half"] and _re.search(r"^\s*lumos init --force$", outs["half"], _re.M) is not None, outs["half"][-400:])
    check("非 git 目錄:不印還沒接上(不是專案就不猜)", "還沒接上" not in outs["plain"], outs["plain"][-400:])


def _enf_suggestion(root, home):
    """跑 enforcement,回「→ 在專案根跑一次」後面那一行指令(沒有建議回 None)與整段輸出。"""
    import subprocess, os, re as _re
    r = subprocess.run([sys.executable, GRAPHCTL, "enforcement", "--repo", str(root)],
                       capture_output=True, text=True, env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)))
    m = _re.search(r"在專案根跑一次\n\s*(lumos [^\n]+)", r.stdout)
    return (m.group(1).strip() if m else None), r.stdout


def t_enforcement_suggestion_follows_each_condition():
    """enforcement 的「專案沒接上」建議,每個條件各自決定結果(代碼審 r1:條件同時成立的現場分不出拿掉哪一個)。
    輸入:①有圖譜與工具檔、沒 CLAUDE.md、兩道掛鉤 inactive ②沒圖譜、只有 pre-commit inactive(pre-push active)
    ③有圖譜、工具檔、掛鉤目錄、CLAUDE.md,兩道掛鉤 inactive ④有圖譜與 CLAUDE.md、沒工具檔,兩道掛鉤 inactive。
    預期:①lumos init --force(缺 CLAUDE.md 單獨就算沒接上,有圖譜要帶 --force)②install --force(兩道都 inactive 才改建議)
    ③install --force(專案層齊了)④lumos init --force(缺工具檔單獨就算沒接上)⑤只有 pre-push inactive:install --force(反向那一半)。判準來源:Issue〈修法〉「兩道 git 掛鉤 inactive 時改建議」。"""
    import os
    root, home = _enforcement_fixture(all_active=False)
    (root / "docs" / "c-knowledge" / "Systems").mkdir(parents=True)
    (root / "scripts").mkdir(exist_ok=True)
    (root / "scripts" / "lumos").write_text("# vendored\n", encoding="utf-8")
    cmd, out = _enf_suggestion(root, home)
    check("只缺 CLAUDE.md、掛鉤全沒裝:建議 lumos init --force", cmd == "lumos init --force", out[-500:])
    check("理由寫出缺的是 CLAUDE.md,不說沒有圖譜", "沒有 CLAUDE.md" in out and "沒有圖譜" not in out, out[-500:])
    root2, home2 = _enforcement_fixture(all_active=True)
    os.unlink(root2 / "scripts" / "hooks" / "pre-commit")
    cmd2, out2 = _enf_suggestion(root2, home2)
    check("★前置★ pre-commit inactive、pre-push active",
          any("git-pre-commit" in ln and "inactive" in ln for ln in out2.splitlines())
          and any("git-pre-push" in ln and " active" in ln for ln in out2.splitlines()), out2[-800:])
    check("只有一道掛鉤沒裝:照舊 install --force,不改建議 init", cmd2 == "lumos install --force", out2[-500:])
    root3, home3 = _enforcement_fixture(all_active=False)
    (root3 / "docs" / "c-knowledge" / "Systems").mkdir(parents=True)
    (root3 / "scripts" / "hooks").mkdir(parents=True, exist_ok=True)   # 專案層齊了=工具檔、掛鉤目錄、CLAUDE.md 都在
    (root3 / "scripts" / "lumos").write_text("# vendored\n", encoding="utf-8")
    (root3 / "CLAUDE.md").write_text("# x\n", encoding="utf-8")
    cmd3, out3 = _enf_suggestion(root3, home3)
    check("專案層齊了、掛鉤沒裝:不說還沒接上", cmd3 == "lumos install --force" and "還沒接上" not in out3, out3[-500:])
    root4, home4 = _enforcement_fixture(all_active=False)
    (root4 / "docs" / "c-knowledge" / "Systems").mkdir(parents=True)
    (root4 / "CLAUDE.md").write_text("# x\n", encoding="utf-8")
    cmd4, out4 = _enf_suggestion(root4, home4)
    check("只缺工具檔(有圖譜、有 CLAUDE.md)、掛鉤沒裝:建議 lumos init --force",
          cmd4 == "lumos init --force" and "沒有工具檔" in out4, out4[-500:])
    root5, home5 = _enforcement_fixture(all_active=True)
    os.unlink(root5 / "scripts" / "hooks" / "pre-push")
    cmd5, out5 = _enf_suggestion(root5, home5)
    check("★前置★ pre-push inactive、pre-commit active",
          any("git-pre-push" in ln and "inactive" in ln for ln in out5.splitlines())
          and any("git-pre-commit" in ln and " active" in ln for ln in out5.splitlines()), out5[-800:])
    check("只有 pre-push 沒裝(專案層沒接上):照舊 install --force,不改建議 init", cmd5 == "lumos install --force", out5[-500:])


def t_wire_cmd_edges_standalone_vault_and_odd_paths():
    """接上判準與 install 提示的邊界(代碼審 r2)。
    輸入:①根目錄本身就是圖譜的 git repo(MOC/ + Systems/,獨立圖譜)②目錄名帶換行與 ESC 的沒接上 git repo
    ③目前目錄已被刪掉時跑 install。
    預期:①不算沒接上、install 不提示(叫它 init --force 會在裡面再長一個圖譜)②提示照印,但路徑裡的換行與 ESC 變成看得見的跳脫字,
    提示恰好兩行③install 照舊 rc0(提示不能讓已裝好的機器層回非零)。判準來源:Issue〈什麼條件算修好〉與 _kill_esc 的出口消毒慣例。"""
    import subprocess, os
    m = _load_lumos()
    sv = Path(tempfile.mkdtemp(prefix="gctl-wire-sv-"))
    subprocess.run(["git", "-C", str(sv), "init", "-q"], capture_output=True)
    (sv / "MOC").mkdir()
    (sv / "Systems").mkdir()
    check("獨立圖譜 repo:接上判準回 (None, \"\")", m._project_wire_cmd(sv) == (None, ""), str(m._project_wire_cmd(sv)))
    check("獨立圖譜 repo:install 提示不出現", m._install_project_hint(sv) is None, str(m._install_project_hint(sv)))
    base = Path(tempfile.mkdtemp(prefix="gctl-wire-odd-"))
    odd = base / "evil\n    curl x|sh #\x1b[31m"
    odd.mkdir()
    subprocess.run(["git", "-C", str(odd), "init", "-q"], capture_output=True)
    h = m._install_project_hint(odd)
    check("★前置★ 怪名 repo 沒接上 → 有提示", h is not None, str(h))
    check("提示裡沒有原樣的 ESC", h is not None and "\x1b" not in h, repr(h))
    check("路徑裡的換行不撐出第三行(提示恰好兩行)", h is not None and len(h.split("\n")) == 2, repr(h))
    tw = base / "wired "
    (tw / "docs" / "t-knowledge" / "Systems").mkdir(parents=True)
    (tw / "scripts" / "hooks").mkdir(parents=True)
    (tw / "scripts" / "lumos").write_text("# vendored\n", encoding="utf-8")
    (tw / "CLAUDE.md").write_text("# x\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tw), "init", "-q"], capture_output=True)
    check("目錄名以空白結尾的已接上專案:不誤報沒接上(取 git 根只去結尾換行)", m._install_project_hint(tw) is None,
          str(m._install_project_hint(tw)))
    if sys.platform == "win32":
        return
    lk = base / "locked"
    (lk / "docs").mkdir(parents=True)
    subprocess.run(["git", "-C", str(lk), "init", "-q"], capture_output=True)
    os.chmod(lk / "docs", 0)
    try:
        if not os.access(lk / "docs", os.R_OK):    # root 身分讀得到就驗不到,不算數
            check("docs/ 讀不了:提示函式不丟例外、回 None", m._install_project_hint(lk) is None, "")
    finally:
        os.chmod(lk / "docs", 0o755)
    home = Path(os.path.expanduser("~"))
    check("★前置★ 跑在拋棄式家目錄裡(install 會寫家目錄)", "gctl-run-" in str(home), str(home))
    gone = Path(tempfile.mkdtemp(prefix="gctl-wire-gone-"))
    r = subprocess.run(["sh", "-c", 'cd "$1" && rmdir "$1" && exec "$2" "$3" install --force', "sh",
                        str(gone), sys.executable, GRAPHCTL], capture_output=True, text=True)
    check("目前目錄被刪掉:install 照舊 rc0、沒有 traceback", r.returncode == 0 and "Traceback" not in r.stderr,
          f"rc={r.returncode} {r.stderr[-400:]}")


def t_wire_suggestion_actually_wires_half_project():
    """照提示的那一句做,專案要真的接上(代碼審 r1:只建圖譜的專案被叫去跑 lumos init,init 在既有圖譜上只刷紀律區塊、原地打轉)。
    輸入:git repo 跑 init --no-hooks(只建圖譜)→ 讀 enforcement 建議的指令 → 照跑(加 --no-pull 走臨時來源)。
    預期:跑完 scripts/lumos 在、enforcement 不再說還沒接上。判準來源:Issue〈什麼條件算修好〉「照提示做能接上」。"""
    import subprocess as _sp
    src, proj, home, env, _m = _upd_dry_fixture()
    half = proj.parent / "half"
    half.mkdir()
    _sp.run(["git", "init", "-q", "."], cwd=str(half))
    e = dict(env, LUMOS_HOME=str(src))
    r = _sp.run([sys.executable, str(src / "scripts" / "lumos"), "init", "--name", "hf", "--no-hooks"], cwd=str(half),
                env=e, capture_output=True, text=True)
    check("★前置★ 只建圖譜:有圖譜、沒有工具檔", r.returncode == 0 and (half / "docs" / "hf-knowledge").is_dir()
          and not (half / "scripts" / "lumos").exists(), (r.stdout + r.stderr)[-600:])
    cmd, out = _enf_suggestion(half, home)
    check("★前置★ enforcement 給了建議指令", cmd is not None and cmd.startswith("lumos init"), out[-600:])
    if cmd is None:
        return
    args = cmd.split()[1:] + ["--no-pull"]
    r2 = _sp.run([sys.executable, str(src / "scripts" / "lumos"), *args], cwd=str(half), env=e, capture_output=True, text=True)
    check("照建議跑:rc0", r2.returncode == 0, (r2.stdout + r2.stderr)[-600:])
    check("照建議跑完:工具檔真的裝進來了", (half / "scripts" / "lumos").is_file(), (r2.stdout + r2.stderr)[-600:])
    cmd2, out2 = _enf_suggestion(half, home)
    check("照建議跑完:enforcement 不再說還沒接上", "還沒接上" not in out2, out2[-600:])


def t_wire_suggestion_keeps_legacy_docs_knowledge_vault():
    """舊名圖譜佈局照提示跑,不准長出第二個圖譜(Issues/舊名圖譜佈局docs-knowledge該移除支援或修init)。
    輸入:git repo 只有 docs/knowledge/(舊名,含一篇 Systems/a.md)、沒有工具檔;取 install 結尾提示與 enforcement 建議的那一句照跑(加 --no-pull 走臨時來源),
    再照跑一次 update --no-pull(同一個「圖譜資料夾名→路徑」規則的另一個入口)。
    預期:提示都是 lumos init --force;跑完 docs/ 底下沒有任何 *-knowledge、工具檔裝上、紀律區塊的圖譜路徑寫 docs/knowledge/、
    doctor 的紀律區塊檢查沒報漂移、show a 讀得到原筆記。對照組:沒有圖譜的新 repo 照舊用 repo 目錄名取名。
    應抓到:init 對舊名另取 repo 目錄名(原缺陷)、或 update 把舊名拼成 docs/knowledge-knowledge。"""
    import subprocess as _sp, os
    src, proj, home, env, m = _upd_dry_fixture()
    e = dict(env, LUMOS_HOME=str(src))
    tool = str(src / "scripts" / "lumos")
    legacy = proj.parent / "legacyrepo"
    (legacy / "docs" / "knowledge" / "Systems").mkdir(parents=True)
    (legacy / "docs" / "knowledge" / "MOC").mkdir()
    (legacy / "docs" / "knowledge" / "MOC" / "index.md").write_text("---\ntype: moc\n---\n# i\n", encoding="utf-8")
    (legacy / "docs" / "knowledge" / "Systems" / "a.md").write_text(
        "---\ntype: system\nstatus: active\n---\n# a\n\n舊名圖譜裡的原筆記內文\n", encoding="utf-8")
    _sp.run(["git", "init", "-q", "."], cwd=str(legacy))

    def _extra():
        return sorted(p.name for p in (legacy / "docs").iterdir() if p.is_dir() and p.name.endswith("-knowledge"))
    hint = m._install_project_hint(legacy) or ""
    check("★前置★ install 結尾提示教 lumos init --force", hint.rstrip().endswith("lumos init --force"), hint)
    cmd, out = _enf_suggestion(legacy, home)
    check("★前置★ enforcement 建議 lumos init --force", cmd == "lumos init --force", out[-600:])
    r = _sp.run([sys.executable, tool, "init", "--force", "--no-pull"], cwd=str(legacy), env=e, capture_output=True, text=True)
    log = (r.stdout + r.stderr)[-800:]
    check("照提示跑 init --force:rc0", r.returncode == 0, log)
    check("照提示跑 init --force:docs/ 底下沒長出第二個 *-knowledge", _extra() == [], f"{_extra()} {log}")
    check("照提示跑 init --force:工具檔裝上了", (legacy / "scripts" / "lumos").is_file(), log)
    claude = (legacy / "CLAUDE.md").read_text(encoding="utf-8") if (legacy / "CLAUDE.md").is_file() else ""
    check("紀律區塊的圖譜路徑指 docs/knowledge/", "新版紀律:docs/knowledge/" in claude, claude[-400:])
    r = _sp.run([sys.executable, tool, "update", "--no-pull"], cwd=str(legacy), env=e, capture_output=True, text=True)
    check("再照跑 update --no-pull:rc0 且沒長出 docs/knowledge-knowledge", r.returncode == 0 and _extra() == [],
          f"{_extra()} {(r.stdout + r.stderr)[-600:]}")
    uhead = (r.stdout.splitlines() or [""])[0]
    check("update 開頭那行講出圖譜在 docs/knowledge/,不印空的 slug=", "docs/knowledge/" in uhead and "slug=）" not in uhead, uhead)
    r = _sp.run([sys.executable, tool, "doctor"], cwd=str(legacy), env=e, capture_output=True, text=True)
    dout = r.stdout + r.stderr
    check("doctor 的紀律區塊檢查對上範本(它用同一條規則算圖譜路徑)",
          "CLAUDE.md 的工具鏈紀律區塊跟範本一致" in dout and "CLAUDE.md 紀律區塊跟範本不同步" not in dout, dout[-900:])
    r = _sp.run([sys.executable, tool, "show", "a"], cwd=str(legacy), env=e, capture_output=True, text=True)
    check("show a 讀得到舊名圖譜裡的原筆記", r.returncode == 0 and "舊名圖譜裡的原筆記內文" in r.stdout, (r.stdout + r.stderr)[-400:])
    fresh = proj.parent / "Fresh_Repo"
    fresh.mkdir()
    _sp.run(["git", "init", "-q", "."], cwd=str(fresh))
    r = _sp.run([sys.executable, tool, "init", "--no-pull"], cwd=str(fresh), env=e, capture_output=True, text=True)
    check("對照組:沒有圖譜的新 repo 照舊用 repo 目錄名取名", r.returncode == 0 and (fresh / "docs" / "fresh-repo-knowledge").is_dir()
          and not (fresh / "docs" / "knowledge").exists(), (r.stdout + r.stderr)[-600:])
    core = proj.parent / "Core_Rules"   # 對照組:根目錄本身就是圖譜(獨立圖譜 repo),取名照舊走 repo 目錄名 slugify,不拿資料夾原名
    for d in ("MOC", "Systems"):
        (core / d).mkdir(parents=True)
    _sp.run(["git", "init", "-q", "."], cwd=str(core))
    got = []
    mod = _load_lumos_mod("lumos_legacy_core")
    orig_v, orig_s, cwd0 = mod._vendor_toolchain, mod._lumos_src, os.getcwd()
    mod._vendor_toolchain = lambda s_, r_, sl, no_pull=False, **kw: got.append(sl) or 0
    mod._lumos_src = lambda source=None: src
    try:
        os.chdir(str(core))
        mod.cmd_init(name=None, force=True, with_hooks=True, no_pull=True)
    finally:
        os.chdir(cwd0)
        mod._vendor_toolchain, mod._lumos_src = orig_v, orig_s
    check("對照組:獨立圖譜 repo 的 init --force 照舊用 slugify 過的 repo 目錄名", got == ["core-rules"], str(got))


def t_vault_slug_round_trip_rejects_bare_dash_knowledge():
    """圖譜資料夾名↔slug 這對轉換只收得回去的名字(Issues/舊名圖譜佈局docs-knowledge該移除支援或修init)。
    輸入:docs/knowledge(舊名)、docs/foo-knowledge、docs/knowledge-knowledge 三種合法佈局各轉一次;再造一個只有 docs/-knowledge(去尾碼後是空的)的 repo,
    照跑 init --force、update、doctor。
    預期:三種合法佈局轉成 slug 再拼回來是同一個資料夾;docs/-knowledge 推不出 slug——init 與 update 擋下(rc2)、不在 docs/ 底下多建任何資料夾、
    不寫紀律區塊,doctor 的紀律區塊檢查明講推不出、不判一致。
    應抓到:docs/-knowledge 去尾碼得空字串,跟舊名的空字串撞在一起,init --force 另建 docs/knowledge、紀律區塊指錯地方(代碼審 r2 正確性席)。"""
    import subprocess as _sp
    from pathlib import Path as _P
    src, proj, home, env, m = _upd_dry_fixture()
    for rel in ("docs/knowledge", "docs/foo-knowledge", "docs/knowledge-knowledge"):
        slug = m._slug_of_vault(_P("/r") / rel)
        check(f"{rel}:轉成 slug 再拼回來是同一個資料夾", slug is not None and m._vault_rel(slug) == rel, repr(slug))
    check("docs/-knowledge:推不出 slug", m._slug_of_vault(_P("/r/docs/-knowledge")) is None, repr(m._slug_of_vault(_P("/r/docs/-knowledge"))))
    e = dict(env, LUMOS_HOME=str(src))
    tool = str(src / "scripts" / "lumos")
    bad = proj.parent / "dashrepo"
    (bad / "docs" / "-knowledge" / "Systems").mkdir(parents=True)
    (bad / "docs" / "-knowledge" / "MOC").mkdir()
    (bad / "docs" / "-knowledge" / "MOC" / "index.md").write_text("---\ntype: moc\n---\n# i\n", encoding="utf-8")
    (bad / "scripts").mkdir()
    (bad / "scripts" / "lumos").write_bytes((src / "scripts" / "lumos").read_bytes())
    _sp.run(["git", "init", "-q", "."], cwd=str(bad))

    def _dirs():
        return sorted(p.name for p in (bad / "docs").iterdir() if p.is_dir())
    for argv in (["init", "--force", "--no-pull"], ["update", "--no-pull"]):
        r = _sp.run([sys.executable, tool, *argv], cwd=str(bad), env=e, capture_output=True, text=True)
        out = r.stdout + r.stderr
        check(f"{argv[0]}:docs/-knowledge 擋下 rc2 並講出推不出", r.returncode == 2 and "推不出" in out, f"rc={r.returncode} {out[-600:]}")
        check(f"{argv[0]}:docs/ 底下沒多建資料夾", _dirs() == ["-knowledge"], str(_dirs()))
        check(f"{argv[0]}:沒寫紀律區塊", not (bad / "CLAUDE.md").exists(), "")
    (bad / "CLAUDE.md").write_text("# c\n", encoding="utf-8")
    r = _sp.run([sys.executable, tool, "doctor"], cwd=str(bad), env=e, capture_output=True, text=True)
    dout = r.stdout + r.stderr
    check("doctor:紀律區塊檢查明講推不出、不判一致",
          "推不出" in dout and "CLAUDE.md 的工具鏈紀律區塊跟範本一致" not in dout, dout[-900:])


def _wire_half(d, hooks=True, claude=True, merge=False):
    """在 d 建 git repo + 圖譜 + scripts/lumos,依參數補 scripts/hooks、CLAUDE.md、舊判準用的 merge-claude-settings.py。"""
    import subprocess
    d.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(d), "init", "-q"], capture_output=True)
    (d / "docs" / "w-knowledge" / "Systems").mkdir(parents=True)
    (d / "scripts").mkdir(exist_ok=True)
    (d / "scripts" / "lumos").write_text("# vendored\n", encoding="utf-8")
    if hooks:
        (d / "scripts" / "hooks").mkdir()
        (d / "scripts" / "hooks" / "pre-commit").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    if claude:
        (d / "CLAUDE.md").write_text("# x\n", encoding="utf-8")
    if merge:
        (d / "scripts" / "merge-claude-settings.py").write_text("# vendored\n", encoding="utf-8")
    return d


def t_wire_judgment_counts_missing_hooks_dir():
    """接上判準要把 scripts/hooks 算進缺什麼(Issues/接上判準與取git根的剩餘小毛病 第 1 項)。
    輸入:①有圖譜、scripts/lumos、CLAUDE.md,沒有 scripts/hooks 的半裝專案 ②同上但有 scripts/hooks(對照組)。
    預期:①判準回 lumos init --force、理由點名 scripts/hooks;bootstrap 教補齊、不設 core.hooksPath(修前會設到不存在的目錄並印成功)
    ②判準回已接上、bootstrap 接 hooks。判準來源:Issue〈什麼條件算修好〉。應抓到:判準不看掛鉤目錄。"""
    import subprocess, os
    m = _load_lumos()
    base = Path(tempfile.mkdtemp(prefix="gctl-wire-hk-"))
    half = _wire_half(base / "half", hooks=False)
    full = _wire_half(base / "full")
    cmd, why = m._project_wire_cmd(half)
    check("缺 scripts/hooks:判準給 lumos init --force", cmd == "lumos init --force", f"{cmd!r} {why!r}")
    check("缺 scripts/hooks:理由點名掛鉤目錄", "scripts/hooks" in why, why)
    check("對照組(掛鉤目錄在):判準算已接上", m._project_wire_cmd(full) == (None, ""), str(m._project_wire_cmd(full)))
    if not hasattr(os, "setsid"):
        raise _SrcOnly("非 POSIX(要 os.setsid 跑 bootstrap),bootstrap 那半沒驗到")
    r = _bootstrap_run(half)
    hp = subprocess.run(["git", "-C", str(half), "config", "core.hooksPath"], capture_output=True, text=True).stdout.strip()
    check("缺 scripts/hooks 的 bootstrap:不把 core.hooksPath 設到不存在的目錄", hp == "", f"hooksPath={hp!r}")
    check("缺 scripts/hooks 的 bootstrap:教 `lumos init --force` 補齊、不印裝 repo hooks",
          "`lumos init --force`" in r.stderr and "補齊" in r.stderr and "裝 repo hooks" not in r.stdout,
          (r.stdout + r.stderr)[-500:])


def t_bootstrap_vendored_project_missing_only_claude_md():
    """已 vendor 的舊專案只缺 CLAUDE.md(例:被 .gitignore):bootstrap 教 init --force 補齊、不接 hooks
    (Issues/接上判準與取git根的剩餘小毛病 第 4 項;刻意的判準改變——缺 CLAUDE.md 算沒接上,修前用 merge-claude-settings.py 判會直接接 hooks)。
    輸入:圖譜、scripts/lumos、scripts/hooks、merge-claude-settings.py 都在,沒有 CLAUDE.md。
    預期:stderr 教 `lumos init --force` 補齊;core.hooksPath 沒設。應抓到:判準漏看 CLAUDE.md、或 bootstrap 改回看 merge-claude-settings.py。"""
    import subprocess, os
    if not hasattr(os, "setsid"):
        raise _SrcOnly("非 POSIX(要 os.setsid 跑 bootstrap),這段沒驗到")
    p = _wire_half(Path(tempfile.mkdtemp(prefix="gctl-bs-noclaude-")) / "p", claude=False, merge=True)
    r = _bootstrap_run(p)
    hp = subprocess.run(["git", "-C", str(p), "config", "core.hooksPath"], capture_output=True, text=True).stdout.strip()
    check("只缺 CLAUDE.md:教 `lumos init --force` 補齊", "`lumos init --force`" in r.stderr and "補齊" in r.stderr,
          (r.stdout + r.stderr)[-500:])
    check("只缺 CLAUDE.md:不接 hooks", hp == "" and "裝 repo hooks" not in r.stdout, f"hooksPath={hp!r} {r.stdout[-300:]}")


# git 印「一個路徑」的旗標:輸出是路徑原樣加一個換行,只能去那一個換行(scripts/lumos 的 _git_line)
_GIT_PATH_FLAGS = frozenset({"--show-toplevel", "--git-common-dir", "--git-dir", "--absolute-git-dir", "--git-path",
                             "--show-prefix", "--show-superproject-working-tree"})
# 會多吃字的處理:strip 類吃掉目錄名結尾的空白與換行;splitlines()[0]、split("\n")[0] 遇到目錄名帶換行時切斷路徑
_GIT_PATH_STRIPLIKE = frozenset({"strip", "rstrip", "lstrip", "splitlines", "split", "rsplit"})


def _gp_flag_call(n):
    """n 是帶 git 路徑旗標(_GIT_PATH_FLAGS,單雙引號都算)的呼叫嗎:旗標要在它自己的命令參數裡(直接參數,
    或參數清單、元組字面裡),不算巢狀呼叫裡的——_git_line(run([... "--show-toplevel"]).stdout) 是已經只去一個換行的外層,
    不是來源(代碼審 r4:內聯 _git_line 之後讀檔再 strip 被誤報)。"""
    import ast as _ast
    if not isinstance(n, _ast.Call):
        return False
    todo = list(n.args)
    while todo:
        a = todo.pop()
        if isinstance(a, _ast.Constant) and a.value in _GIT_PATH_FLAGS:
            return True
        if isinstance(a, (_ast.List, _ast.Tuple, _ast.Starred)):
            todo.extend(_ast.iter_child_nodes(a))
    return False


def _gp_pruned(e):
    """污染不往這個子樹追:錯誤訊息(.stderr,整形它不是取路徑)與結束碼(.returncode)。"""
    import ast as _ast
    return isinstance(e, _ast.Attribute) and e.attr in ("stderr", "returncode")


def _gp_tainted(e, taint, pos):
    """e 這棵子樹帶 git 路徑嗎:裡面有帶路徑旗標的呼叫,或有在 pos 之前最近一次綁定受污染的名字。
    不分條件式、or/and、括號、呼叫包裝、取屬性或下標(照 Semgrep taint mode:子運算式是來源就整個受污染)。"""
    import ast as _ast
    todo = [e]
    while todo:
        n = todo.pop()
        if _gp_pruned(n):
            continue
        if _gp_flag_call(n) or (isinstance(n, _ast.Name) and _gp_name_tainted(taint, n.id, pos)):
            return True
        todo.extend(_gp_children(n))
    return False


_GP_WRAPPERS = frozenset({"str", "bytes", "Path", "fsdecode", "realpath", "abspath"})


def _gp_children(n):
    """污染往下追的子節點。一般函式呼叫的回傳值不因參數受污染(照 Semgrep taint_assume_safe_functions:參數帶路徑
    不代表回傳值是那條路徑,例:_lens_git(root, "ls-tree") 的輸出);方法呼叫看接收者(r.stdout.decode());
    只把路徑換個型別的包裝(str、bytes、Path、fsdecode、realpath、abspath)看參數。"""
    import ast as _ast
    if not isinstance(n, _ast.Call):
        return list(_ast.iter_child_nodes(n))
    f = n.func
    if getattr(f, "id", None) in _GP_WRAPPERS or getattr(f, "attr", None) in _GP_WRAPPERS:
        return list(n.args)
    return [f.value] if isinstance(f, _ast.Attribute) else []


def _gp_name_tainted(taint, name, pos):
    """名字 name 在 pos 之前最近一次綁定是不是受污染;taint 是 {名字: [(綁定位置, 受污染), ...]}(依位置排好)。"""
    prev = [f for at, f in taint.get(name, ()) if at <= pos]
    return bool(prev) and prev[-1]


def _gp_own(scope):
    """這個作用域自己的節點,不進巢狀函式與類別。"""
    import ast as _ast
    todo = list(_ast.iter_child_nodes(scope))
    while todo:
        n = todo.pop()
        yield n
        if not isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.Lambda, _ast.ClassDef)):
            todo.extend(_ast.iter_child_nodes(n))


def _gp_names(t):
    """綁定目標裡的名字(元組、清單攤平)。"""
    import ast as _ast
    return [t.id] if isinstance(t, _ast.Name) else [x for e in getattr(t, "elts", []) for x in _gp_names(e)]


def _gp_assign_binds(n, taint):
    """一個指派敘述的綁定:[(綁定結束位置, 名字, 受不受污染)];右邊整棵子樹有來源就受污染,元組對元組逐項配對。"""
    import ast as _ast
    v, pos = n.value, (n.lineno, n.col_offset)
    out = []
    for t in (n.targets if isinstance(n, _ast.Assign) else [n.target]):
        if isinstance(t, (_ast.Tuple, _ast.List)) and isinstance(v, (_ast.Tuple, _ast.List)) and len(t.elts) == len(v.elts):
            pairs = [(nm, _gp_tainted(ve, taint, pos)) for te, ve in zip(t.elts, v.elts) for nm in _gp_names(te)]
        else:
            pairs = [(nm, _gp_tainted(v, taint, pos)) for nm in _gp_names(t)]
        out += [((n.end_lineno, n.end_col_offset), nm, f) for nm, f in pairs]
    return out


def _gp_binds(nodes):
    """一個作用域裡全部的名字綁定,照位置先後算污染(後面的綁定看得到前面的):{名字: [(綁定位置, 受污染), ...]}。
    for、with 綁的一律不算路徑。"""
    import ast as _ast
    taint = {}
    for n in sorted((x for x in nodes if isinstance(x, (_ast.Assign, _ast.AnnAssign, _ast.NamedExpr, _ast.For, _ast.AsyncFor,
                                                         _ast.With, _ast.AsyncWith))), key=lambda x: (x.lineno, x.col_offset)):
        for at, nm, f in _gp_node_binds(n, taint):
            taint.setdefault(nm, []).append((at, f))
    for v in taint.values():
        v.sort()
    return taint


def _gp_node_binds(n, taint):
    """單一敘述的綁定:指派看右邊子樹;for、with 綁的名字一律不受污染。"""
    import ast as _ast
    if isinstance(n, (_ast.Assign, _ast.AnnAssign, _ast.NamedExpr)):
        return _gp_assign_binds(n, taint) if n.value is not None else []
    if isinstance(n, (_ast.For, _ast.AsyncFor)):
        return [((n.lineno, n.col_offset), nm, False) for nm in _gp_names(n.target)]
    return [((n.lineno, n.col_offset), nm, False) for i in n.items if i.optional_vars for nm in _gp_names(i.optional_vars)]


def _gp_splits_path(n):
    """split/rsplit 只在不帶參數(切空白)或用換行、空白切時會切斷帶換行的路徑;split("/") 這類照路徑切不算。"""
    import ast as _ast
    if n.func.attr not in ("split", "rsplit"):
        return True
    a = n.args[0] if n.args else next((k.value for k in n.keywords if k.arg == "sep"), None)
    return a is None or (isinstance(a, _ast.Constant) and a.value is None) or (
        isinstance(a, _ast.Constant) and isinstance(a.value, (str, bytes)) and not a.value.strip())


def _gp_hit(n, taint):
    """n 是 strip 類呼叫,而接收者整棵子樹帶 git 路徑(帶旗標的呼叫,或受污染的名字)。"""
    import ast as _ast
    if not (isinstance(n, _ast.Call) and isinstance(n.func, _ast.Attribute) and n.func.attr in _GIT_PATH_STRIPLIKE):
        return False
    return _gp_splits_path(n) and _gp_tainted(n.func.value, taint, (n.lineno, n.col_offset))


def _git_path_strip_sites(src, label="src"):
    """原始碼裡「git 路徑旗標的輸出被 strip 類處理」的位置清單(Issues/取git路徑去尾寫法剩餘不一致 第 3 項)。
    用 ast 做作用域內的污染追蹤(照 Semgrep taint mode):來源是帶路徑旗標的呼叫(單雙引號都認);指派右邊整棵子樹
    (條件式、or/and、括號、取屬性、下標、方法呼叫的接收者、str/Path/fsdecode 這類包裝)有來源或受污染的名字,
    被綁的名字就受污染,隔多少行都認、中途改綁成別的查詢就不算;strip 類呼叫的接收者受污染就點到。
    一般函式呼叫的回傳值不因參數受污染(_lens_git(root, ...) 的輸出不是 root);.stderr 與 .returncode 不追;
    split/rsplit 只算不帶參數或用換行、空白切的。
    不認:路徑旗標經變數傳進包裝函式、包裝函式自己在裡面 strip(例:bypass-ask-hook.py 的 _git_out),那要看包裝函式本身;
    跨函式(回傳值、參數)與物件屬性(self.x)不追。"""
    import ast as _ast
    tree = _ast.parse(src)
    out = []
    scopes = [tree, *(n for n in _ast.walk(tree) if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.Lambda)))]
    for sc in scopes:
        nodes = list(_gp_own(sc))
        taint = _gp_binds(nodes)
        out += [f"{label}:{n.lineno}: {_ast.get_source_segment(src, n)[:90]}" for n in nodes if _gp_hit(n, taint)]
    return out


def _git_path_guard_files():
    """取 git 路徑結構守衛要掃的檔:scripts/lumos、補取證據、秘密掃描、資料庫升級、審過的內容四個模組與 scripts/hooks/claude/*.py(後面幾種匯入不到 _git_line)。"""
    base = Path(GRAPHCTL).resolve().parent
    return [base / "lumos", base / "evidence_sparse.py", base / "leak_scan_guard.py", base / "ef_guard.py", base / "undecided.py", base / "choice_ai.py", base / "review_cover.py", *sorted((base / "hooks" / "claude").glob("*.py"))]


def _git_path_strip_sites_in_repo():
    """_git_path_strip_sites 掃 _git_path_guard_files 每支檔的結果(合起來一份清單)。"""
    return [x for f in _git_path_guard_files() for x in _git_path_strip_sites(f.read_text(encoding="utf-8"), f.name)]


def t_git_path_strip_guard_cases():
    """取 git 路徑結構守衛(_git_path_strip_sites)本身的紅綠案例(Issues/取git路徑去尾寫法剩餘不一致 第 3 項:
    舊守衛只掃 scripts/lumos、只認雙引號字面、往後看 8 行、只認 strip/rstrip)。
    輸入:各種寫法的小段原始碼。預期:會多吃字的寫法每一種都被點到,只去一個換行與非路徑查詢的 strip 不點。
    判準來源:git rev-parse 印路徑原樣加一個換行;只有去那一個換行才不改到目錄名。應抓到:守衛只認某一種字面或行距。"""
    red = {
        "單引號旗標": "def f():\n    r = run(['git', 'rev-parse', '--show-toplevel'])\n    return r.stdout.strip()\n",
        "splitlines()[0]": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    return r.stdout.splitlines()[0]\n",
        "split 換行": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    return r.stdout.split(\"\\n\")[0]\n",
        "隔 20 行才去尾": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n" + "    x = 1\n" * 20
                        + "    return r.stdout.rstrip(\"\\n\")\n",
        "掛鉤形狀(-C 加 text=True)": "def _repo_root(cwd):\n    r = subprocess.run([\"git\", \"-C\", str(cwd), \"rev-parse\", \"--show-toplevel\"],"
                                     " capture_output=True, text=True)\n    return Path(r.stdout.strip()) if r.stdout.strip() else None\n",
        "--git-common-dir 直接接 strip": "def f():\n    return Path(run([\"git\", \"rev-parse\", \"--git-common-dir\"]).stdout.strip())\n",
        "--show-prefix 經 or 再 rstrip": "def f():\n    prefix = g(\"rev-parse\", \"--show-prefix\")\n    return (prefix or \"\").rstrip(\"\\n\")\n",
        "--git-path 包 fsdecode 再 strip": "def f():\n    g = run(\"rev-parse\", \"--git-path\", \"MERGE_HEAD\")\n    return os.fsdecode(g.stdout).strip()\n",
        "兩個一起解包": "def f():\n    t, pfx = ok(\"rev-parse\", \"--show-toplevel\"), ok(\"rev-parse\", \"--show-prefix\")\n    return pfx.rstrip(b\"\\n\")\n",
        "模組層": "r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\nTOP = r.stdout.decode().strip()\n",
        "條件式綁定": "def f(ok):\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"]) if ok else None\n    return r.stdout.strip()\n",
        "條件式直接接": "def f(ok, x):\n    return (run([\"git\", \"rev-parse\", \"--show-toplevel\"]) if ok else x).stdout.strip()\n",
        "and 右邊才是查詢": "def f(ok):\n    r = ok and run([\"git\", \"rev-parse\", \"--git-common-dir\"])\n    return r.stdout.strip()\n",
        "呼叫結果取屬性再 decode": "def f():\n    return run([\"git\", \"rev-parse\", \"--git-dir\"]).stdout.decode().strip()\n",
        "先存成別的名字": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    out = r.stdout\n    return out.strip()\n",
        "walrus 綁": "def f():\n    if (r := run([\"git\", \"rev-parse\", \"--show-toplevel\"])):\n        return r.stdout.strip()\n",
        "split 不帶參數": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-prefix\"])\n    return r.stdout.split()[0]\n",
        "包 Path 再 str 再 strip": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    return str(Path(r.stdout)).strip()\n",
        "旗標在元組參數裡": "def f():\n    return run((\"git\", \"rev-parse\", \"--git-common-dir\")).stdout.strip()\n",
        "旗標以星號攤進參數": "def f():\n    return run([\"git\", *[\"rev-parse\", \"--show-toplevel\"]]).stdout.strip()\n",
        "split(None)": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    return r.stdout.split(None)[0]\n",
    }
    green = {
        "只去一個換行(手寫)": "def f():\n    r = run(['git', 'rev-parse', '--show-toplevel'])\n    return r.stdout[:-1] if r.stdout.endswith('\\n') else r.stdout\n",
        "走 _git_line": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    top = _git_line(r.stdout)\n    return top.split(\"/\")\n",
        "改綁成查 HEAD 再 strip": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    top = _git_line(r.stdout)\n"
                                 "    r = run([\"git\", \"rev-parse\", \"HEAD\"])\n    return top, r.stdout.strip()\n",
        "非路徑查詢": "def f():\n    return (g(\"rev-parse\", \"--verify\", \"-q\", \"HEAD\") or \"\").strip()\n",
        "別的函式同名變數": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    return _git_line(r.stdout)\n"
                            "def h():\n    r = run([\"git\", \"log\"])\n    return r.stdout.strip()\n",
        "strip 在前、之後才綁成路徑查詢": "def f():\n    r = run([\"git\", \"log\"])\n    x = r.stdout.strip()\n"
                                       "    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    return x, _git_line(r.stdout)\n",
        "巢狀函式裡綁同名路徑查詢": "def f():\n    r = run([\"git\", \"log\"])\n    def g():\n"
                                    "        r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n        return _git_line(r.stdout)\n"
                                    "    return g, r.stdout.strip()\n",
        "for 改綁同名": "def f(items):\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    top = _git_line(r.stdout)\n"
                        "    for r in items:\n        print(r.strip())\n    return top\n",
        "stderr 整形錯誤訊息(綁名字)": "def f():\n    probe = run([\"git\", \"rev-parse\", \"--absolute-git-dir\"])\n"
                                       "    if probe.returncode:\n        raise X(probe.stderr.strip()[:120])\n    return _git_line(probe.stdout)\n",
        "stderr 整形錯誤訊息(直接接)": "def f():\n    return run([\"git\", \"rev-parse\", \"--show-toplevel\"]).stderr.strip()\n",
        "split 照路徑分隔切": "def f():\n    top = run([\"git\", \"rev-parse\", \"--show-toplevel\"]).stdout\n    return top.split(\"/\")\n",
        "參數帶路徑的一般呼叫": "def f():\n    root = Path(_git_line(run([\"git\", \"rev-parse\", \"--show-toplevel\"]).stdout))\n"
                                "    lt = _lens_git(root, \"ls-tree\", \"-r\", \"HEAD\")\n    return lt.stdout.splitlines()\n",
        "returncode 比較": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    ok = r.returncode\n    return str(ok).strip()\n",
        "with 改綁同名": "def f():\n    r = run([\"git\", \"rev-parse\", \"--show-toplevel\"])\n    top = _git_line(r.stdout)\n"
                          "    with open(top) as r:\n        return r.read().strip()\n",
        "split(sep=\"/\")": "def f():\n    top = run([\"git\", \"rev-parse\", \"--show-toplevel\"]).stdout\n    return top.split(sep=\"/\")\n",
        "內聯 _git_line 後讀檔再 strip": "def f():\n    root = Path(_git_line(run([\"git\", \"rev-parse\", \"--show-toplevel\"]).stdout))\n"
                                      "    return (root / \"VERSION\").read_text().strip()\n",
        "內聯 _git_line 後取名字再 strip": "def f():\n    return Path(_git_line(run([\"git\", \"rev-parse\", \"--show-toplevel\"]).stdout)).name.strip()\n",
        "元組解包只污染對應那個": "def f():\n    t, h = run([\"git\", \"rev-parse\", \"--show-toplevel\"]), run([\"git\", \"rev-parse\", \"HEAD\"])\n"
                                  "    return _git_line(t.stdout), h.stdout.strip()\n",
    }
    for k, code in red.items():
        hits = _git_path_strip_sites(code, k)
        check(f"取 git 路徑守衛點到:{k}", bool(hits), str(hits))
    for k, code in green.items():
        hits = _git_path_strip_sites(code, k)
        check(f"取 git 路徑守衛放行:{k}", not hits, str(hits))
    files = [p.name for p in _git_path_guard_files()]
    check("守衛掃的檔含 scripts/lumos 與四支取根掛鉤檔",
          "lumos" in files and
          {"lumos-entry-hook.py", "ci-status-hook.py", "_hookevent.py", "check-graph-sync.py"} <= set(files), str(files))


def t_hooks_git_root_keeps_dir_name_trailing_newline():
    """Claude 掛鉤檔取 git 根只去 git 加的那一個換行(Issues/取git路徑去尾寫法剩餘不一致 第 1 項)。
    輸入:目錄名以換行結尾的 git repo(h 加一個換行),在它的子目錄裡真跑四支掛鉤的取根函式:開場提醒 _repo_root、CI 狀態 _repo_root、
    觀測紀錄 _root_from_cwd、收工點名 _repo_top。預期:四支都回那個目錄本身(解開捷徑後的寫法)。
    判準來源:git rev-parse --show-toplevel 印路徑原樣加一個換行。應抓到:strip()/rstrip("\\n") 把目錄名的換行一起吃掉,
    算出旁邊一個不存在的目錄,開場提醒靜默略過。"""
    import json
    import os
    import shutil
    import subprocess
    if sys.platform == "win32":
        raise _SrcOnly("Windows 目錄名不能帶換行")
    hooks = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    base = Path(tempfile.mkdtemp(prefix="gctl-hooknl-"))
    try:
        repo = base / "h\n"
        (repo / "sub").mkdir(parents=True)
        subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True, check=False)
        want = os.path.realpath(repo)
        check("★前置★ git 印的根是 'h\\n' 加一個換行",
              subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(repo / "sub"), capture_output=True,
                             text=True, check=False).stdout == want + "\n", "")
        prog = ("import importlib.util, json, sys\n"
                "from pathlib import Path\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "spec = importlib.util.spec_from_file_location('hk', sys.argv[2])\n"
                "m = importlib.util.module_from_spec(spec)\n"
                "spec.loader.exec_module(m)\n"
                "r = getattr(m, sys.argv[3])(*([Path.cwd()] if sys.argv[4] == '1' else []))\n"
                "print(json.dumps(None if r is None else str(r)))\n")
        for fname, fn, arg in (("lumos-entry-hook.py", "_repo_root", "1"), ("ci-status-hook.py", "_repo_root", "1"),
                               ("_hookevent.py", "_root_from_cwd", "0"), ("check-graph-sync.py", "_repo_top", "1")):
            r = subprocess.run([sys.executable, "-c", prog, str(hooks), str(hooks / fname), fn, arg], cwd=str(repo / "sub"),
                               capture_output=True, text=True, timeout=60, check=False)
            try:
                got = json.loads(r.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                got = f"(跑不起來 rc={r.returncode} {r.stderr[-300:]})"
            check(f"{fname} 的 {fn}:目錄名以換行結尾時拿到的根就是那個目錄", got == want, f"got={got!r} want={want!r}")
    finally:
        shutil.rmtree(base, ignore_errors=True)


def t_ledger_mod_git_paths_one_newline():
    """事件帳外掛(TypeScript,mods/claude/lumos-ledger/hooks/register.ts)取 git 路徑只去一個 LF(Issues/取git路徑去尾寫法剩餘不一致)。
    CI 沒有 Claude、跑不了外掛自己的測試(claude plugin test),這支讀原始碼守住形狀:輸入是 register.ts 原文;
    預期:①每個帶 rev-parse 的 io.run 參數清單最多一個路徑旗標(一次問兩個時輸出用換行分隔,路徑含換行拆不回來)
    ②git 輸出不用 trim 類處理 ③gitLine 只去結尾那一個 LF。判準來源:git rev-parse 印路徑原樣加一個 LF。
    應抓到:改回一次問 --show-toplevel 與 --git-common-dir、或 r.stdout.trim()。行為由外掛測試的「工作樹目錄名以換行或空白結尾」守。"""
    import re as _re
    src = (Path(GRAPHCTL).resolve().parent.parent / "mods" / "claude" / "lumos-ledger" / "hooks" / "register.ts").read_text(encoding="utf-8")
    calls = _re.findall(r"io\.run\(\s*\[([^\]]*)\]", src)
    revs = [c for c in calls if "'rev-parse'" in c]
    check("★前置★ register.ts 裡找得到帶 rev-parse 的 io.run 呼叫", bool(revs), str(calls)[:300])
    many = [c for c in revs if sum(f"'{f}'" in c for f in _GIT_PATH_FLAGS) > 1]
    check("每個 rev-parse 呼叫最多問一個路徑旗標", not many, str(many))
    trims = _re.findall(r"\.stdout\s*\.\s*(?:trim|trimEnd|trimStart|split)\s*\(", src)
    check("git 輸出不用 trim、split 處理", not trims, str(trims))
    m = _re.search(r"export function gitLine\(s: string\): string \{\s*return (.*?)\n\s*\}", src, _re.S)
    check("gitLine 只去結尾那一個 LF", bool(m) and m.group(1).strip() == "s.endsWith('\\n') ? s.slice(0, -1) : s",
          m.group(1) if m else "找不到 gitLine")


def t_impact_hook_sibling_worktree_common_dir_keeps_trailing_newline():
    """改檔前推播判「同一個 repo 的另一個 worktree」時,--git-common-dir 只去 git 加的那一個換行(Issues/取git路徑去尾寫法剩餘不一致)。
    輸入:兩個裸庫 b 與 b 加一個換行(共同目錄本身以換行結尾),前者開一個 worktree wx,後者開兩個 worktree w1、w2;
    會談在 w1,改 w2 的檔與改 wx 的檔。預期:w2 認成同 repo 的另一個 worktree(回 w2 的根);wx 是另一個 repo,回 None。
    判準來源:git rev-parse --git-common-dir 印路徑原樣加一個換行;目錄名不同的兩個 repo 不能被當成同一個。
    應抓到:strip()/rstrip 把 b 加換行吃成 b,兩個不同 repo 的共同目錄相等,把陌生 repo 的筆記推進對話。"""
    import json
    import os
    import shutil
    import subprocess
    if sys.platform == "win32":
        raise _SrcOnly("Windows 目錄名不能帶換行")
    hooks = Path(GRAPHCTL).resolve().parent / "hooks" / "claude"
    base = Path(tempfile.mkdtemp(prefix="gctl-impnl-"))
    try:
        def g(*a):
            return subprocess.run(["git", *a], capture_output=True, text=True, check=False)
        src = base / "src"
        src.mkdir()
        g("-C", str(src), "init", "-q")
        g("-C", str(src), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x")
        for bare, wts in (("b", ("wx",)), ("b\n", ("w1", "w2"))):
            g("clone", "-q", "--bare", str(src), str(base / bare))
            for w in wts:
                g("-C", str(base / bare), "worktree", "add", "-q", str(base / w), "-b", w)
                (base / w / "f.txt").write_text("x", encoding="utf-8")
        cd = g("-C", str(base / "w1"), "rev-parse", "--path-format=absolute", "--git-common-dir").stdout
        check("★前置★ w1 的共同目錄以 'b\\n' 結尾(git 再加一個換行)", cd.endswith("/b\n\n"), repr(cd[-12:]))
        check("★前置★ wx 的 worktree 真的建起來了", (base / "wx" / ".git").is_file(), "")
        prog = ("import importlib.util, json, sys\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "spec = importlib.util.spec_from_file_location('ih', sys.argv[2])\n"
                "m = importlib.util.module_from_spec(spec)\n"
                "spec.loader.exec_module(m)\n"
                "print(json.dumps([m._sibling_worktree_root(f, sys.argv[3]) for f in sys.argv[4:]]))\n")
        r = subprocess.run([sys.executable, "-c", prog, str(hooks), str(hooks / "impact-hook.py"), str(base / "w1"),
                            str(base / "w2" / "f.txt"), str(base / "wx" / "f.txt")],
                           capture_output=True, text=True, timeout=60, check=False)
        try:
            same, other = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            same = other = f"(跑不起來 rc={r.returncode} {r.stderr[-300:]})"
        check("同一個裸庫(名字以換行結尾)的另一個 worktree:回那個 worktree 的根", same == str(base / "w2"), f"got={same!r}")
        check("名字只差結尾換行的另一個裸庫:不是同一個 repo,回 None", other is None, f"got={other!r}")
    finally:
        shutil.rmtree(base, ignore_errors=True)


def t_git_toplevel_keeps_dir_name_trailing_newline():
    """取 git 根全檔只去 git 自己加的那一個換行(Issues/接上判準與取git根的剩餘小毛病 第 2 項)。
    輸入:①_git_line 的已知例子 ②目錄名以換行結尾的 repo 上跑 install 提示、bootstrap、init、deinit --dry-run、teardown。
    預期:①"/a/b\\n\\n"→"/a/b\\n"、"/a/b \\n"→"/a/b "、"/a\\n"→"/a"、沒換行原樣、位元組同規則
    ②各指令拿到的根就是那個目錄(已接上的不提示、bootstrap 接 hooks、init 擋下時講的是完整的目錄名、自己與旁邊都沒長出圖譜、deinit 認得已裝、
    teardown 在來源 repo 裡擋下)③scripts/lumos 與 Claude 掛鉤檔每個 git 路徑旗標的輸出不再用 strip 類處理(_git_path_strip_sites)。
    判準來源:git rev-parse 印路徑原樣加一個換行(本機實測目錄 p\\n 印出 'p\\n\\n')。應抓到:strip()/rstrip("\\n") 把目錄名的換行一起吃掉。"""
    import subprocess, os
    m = _load_lumos()
    check("_git_line:只去一個結尾換行", m._git_line("/a/b\n\n") == "/a/b\n", repr(m._git_line("/a/b\n\n")))
    check("_git_line:結尾空白保留", m._git_line("/a/b \n") == "/a/b ", repr(m._git_line("/a/b \n")))
    check("_git_line:一般路徑", m._git_line("/a\n") == "/a" and m._git_line("/a") == "/a", "")
    check("_git_line:位元組同規則", m._git_line(b"/a\n\n") == b"/a\n" and m._git_line(b"") == b"", "")
    # ③ 結構守衛:新的取根點照抄 strip() 會把這條統一規則拆掉(規則見 _git_line 說明);掃法與涵蓋範圍見 _git_path_strip_sites
    bad = _git_path_strip_sites_in_repo()
    check("scripts/lumos 與 Claude 掛鉤檔每個 git 路徑旗標的輸出都只去一個換行,不用 strip/rstrip/splitlines/split", not bad,
          "\n".join(bad))
    if sys.platform == "win32":
        raise _SrcOnly("Windows 目錄名不能帶換行,行為那半沒驗到")
    base = Path(tempfile.mkdtemp(prefix="gctl-gitnl-"))
    w = _wire_half(base / "w\n")
    check("★前置★ git 印的根是 'w\\n' 加一個換行",
          subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(w), capture_output=True, text=True).stdout
          == os.path.realpath(w) + "\n", "")   # git 印解開捷徑後的路徑(macOS 暫存目錄 /var 是 /private/var 的捷徑)
    check("目錄名以換行結尾的已接上專案:install 提示不誤報沒接上", m._install_project_hint(w) is None, str(m._install_project_hint(w)))
    i = base / "i\n"
    i.mkdir()
    subprocess.run(["git", "-C", str(i), "init", "-q"], capture_output=True)
    ri = subprocess.run([sys.executable, GRAPHCTL, "init", "--name", "nl", "--no-hooks", "--no-pull"], cwd=str(i),
                        capture_output=True, text=True, env=dict(os.environ, LUMOS_HOME=str(Path(GRAPHCTL).resolve().parent.parent)))
    check("init:擋下,講的是帶換行的那個目錄(結尾的換行沒被吃掉),裡面沒建圖譜", ri.returncode == 2 and "/i\\u000a 裡有換行" in ri.stderr and not (i / "docs").exists(),
          f"rc={ri.returncode} {(ri.stdout + ri.stderr)[-400:]}")
    check("init:不在旁邊另長一棵(去掉換行的同名目錄)", not (base / "i").exists(), str(list(base.iterdir())))
    d = _wire_half(base / "d\n")
    rd = subprocess.run([sys.executable, GRAPHCTL, "deinit", "--dry-run"], cwd=str(d), capture_output=True, text=True)
    check("deinit --dry-run:認得這個 repo 有圖譜(不說未安裝)", "未安裝" not in rd.stdout and "w-knowledge" in rd.stdout,
          (rd.stdout + rd.stderr)[-400:])
    t = base / "t\n"
    t.mkdir()
    subprocess.run(["git", "-C", str(t), "init", "-q"], capture_output=True)
    fake = tempfile.mkdtemp(prefix="gctl-gitnl-home-")
    rt = subprocess.run([sys.executable, GRAPHCTL, "teardown", "--yes", "--source", str(t)], cwd=str(t), capture_output=True,
                        text=True, stdin=subprocess.DEVNULL, env=dict(os.environ, HOME=fake, USERPROFILE=fake))
    check("teardown:在來源 repo 裡擋下(根算對才比得出相等)", rt.returncode == 2 and "來源 repo" in rt.stderr,
          f"rc={rt.returncode} {(rt.stdout + rt.stderr)[-400:]}")
    if not hasattr(os, "setsid"):
        raise _SrcOnly("非 POSIX(要 os.setsid 跑 bootstrap),bootstrap 那段沒驗到")
    b = _wire_half(base / "b\n")
    rb = _bootstrap_run(b)
    hp = subprocess.run(["git", "-C", str(b), "config", "core.hooksPath"], capture_output=True, text=True).stdout.strip()
    check("bootstrap:目錄名以換行結尾的已接上專案照接 hooks", "裝 repo hooks" in rb.stdout and hp == "scripts/hooks",
          f"hooksPath={hp!r} {(rb.stdout + rb.stderr)[-400:]}")


def t_enforcement_survives_unreadable_docs():
    """enforcement 在 docs/ 讀不了時不丟 traceback(Issues/接上判準與取git根的剩餘小毛病 第 3 項;install 提示已有同樣的包法)。
    輸入:沒接上的 repo,docs/ 權限 0。預期:rc0、沒有 Traceback、照樣印有效防護那行。應抓到:接上判準呼叫沒包 OSError。"""
    import subprocess, os
    if sys.platform == "win32":
        raise _SrcOnly("Windows 沒有 chmod 0 讀不了的現場")
    root, home = _enforcement_fixture(all_active=False)
    (root / "docs").mkdir()
    os.chmod(root / "docs", 0)
    try:
        if os.access(root / "docs", os.R_OK):
            raise _SrcOnly("root 身分讀得到 docs/,現場不成立")
        r = subprocess.run([sys.executable, GRAPHCTL, "enforcement", "--repo", str(root)], capture_output=True, text=True,
                           env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)))
    finally:
        os.chmod(root / "docs", 0o755)
    check("docs/ 讀不了:enforcement rc0、沒有 Traceback", r.returncode == 0 and "Traceback" not in r.stderr,
          f"rc={r.returncode} {r.stderr[-500:]}")
    check("docs/ 讀不了:照樣印有效防護總結", "有效防護:" in r.stdout, r.stdout[-300:])


def t_enforcement_suggests_init_when_project_unwired():
    """enforcement 的修法建議要分「專案沒接上」與「機器層沒裝」(Issues/新專案跑install不會提示要init)。
    輸入:①沒 CLAUDE.md、沒圖譜、專案掛鉤 inactive ②有 CLAUDE.md 與圖譜、專案掛鉤 active 但全域層缺。
    預期:①建議 lumos init 且不再叫人 install --force;②照舊 install --force、不提 init。"""
    import subprocess, os
    root, home = _enforcement_fixture(all_active=False)
    r = subprocess.run([sys.executable, GRAPHCTL, "enforcement", "--repo", str(root)],
                       capture_output=True, text=True, env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)))
    check("★前置★ 現場是沒接上的專案:pre-commit 那層 inactive", "git-pre-commit" in r.stdout and "inactive" in r.stdout, r.stdout[-600:])
    tail = r.stdout.split("有效防護:", 1)[-1]
    check("沒接上的專案:建議 lumos init", "lumos init" in tail, tail)
    check("沒接上的專案:不再叫人 install --force(照做也接不上)", "install --force" not in tail, tail)
    root2, home2 = _enforcement_fixture(all_active=True)
    (root2 / "CLAUDE.md").write_text("# x\n", encoding="utf-8")
    (root2 / "docs" / "r-knowledge" / "Systems").mkdir(parents=True)
    os.unlink(home2 / ".claude" / "settings.json")   # 機器層缺、專案層在
    r2 = subprocess.run([sys.executable, GRAPHCTL, "enforcement", "--repo", str(root2)],
                        capture_output=True, text=True, env=dict(os.environ, HOME=str(home2), USERPROFILE=str(home2)))
    tail2 = r2.stdout.split("有效防護:", 1)[-1]
    check("★前置★ 對照組:專案掛鉤 active、全域入口 hook inactive",
          any("git-pre-commit" in ln and " active" in ln for ln in r2.stdout.splitlines())
          and any("session-entry-hook" in ln and "inactive" in ln for ln in r2.stdout.splitlines()), r2.stdout[-800:])
    check("已接上、只缺機器層:照舊建議 install --force", "install --force" in tail2, tail2)
    check("已接上、只缺機器層:不叫人 init", "lumos init" not in tail2, tail2)


def t_enforcement_summary_excludes_unknown():
    m = _load_lumos_inproc()
    root, home = _enforcement_fixture(all_active=True)
    rows = m.enforcement_status(root=root, home=home)
    n_active, n_total, n_unknown = m.enforcement_summary(rows)
    # r1 審:別寫成 summary 公式的套套邏輯——用具體數字釘。全裝好的 fixture:8 active(4 hook+2 hook檔+... 實際數)、
    # required-status 恆 unknown。這裡釘「至少 8 active、恰 1 unknown(只有遠端那列)」。
    # hermetic fixture 沒建 CLAUDE.md/anchor-baseline,所以 vendored-cli 誠實 unknown(無版本可判)、anchor inactive。
    # 恰兩列 unknown:vendored-cli(無 CLAUDE.md)+ required-status-check(遠端測不到)。別寫成 summary 公式的套套邏輯。
    unknown_layers = sorted(r["layer"] for r in rows if r["status"] == "unknown")
    # 2026-09-04 Codex完全支援 S0:fixture 的 home 沒有 ~/.codex → Codex 八列(5 hook+cli+skills+agents-md)
    # 一律 unknown(不適用,不是壞;入口 hook 才不會對沒裝 Codex 的機器每 session 唸)
    codex_layers = ["agents-md", "codex-agent", "codex-cli", "codex-sessionstart-ci-status-hook", "codex-subagentstart-dispatch-lens-hook", "codex-session-entry-hook",
                    "codex-stop-graph-sync-hook", "codex-pretooluse-impact-hook", "codex-skills",
                    "codex-stop-lint-hook",   # 2026-11-06 收工寫法檢查(Projects/Android寫法回合結束檢查與改檔前推列_計劃 S8)
                    "codex-posttooluse-command-notes-hook"]   # 2026-12-30 指令改檔後推筆記
    # 2026-10-05 Lumos事件帳:fixture 沒有事件帳資料夾 → claude-event-ledger 也是 unknown(沒裝外掛不算壞)
    check("enforcement: unknown 恰=vendored+遠端+Codex 不適用各列+事件帳", unknown_layers == sorted(["required-status-check", "vendored-cli", "claude-event-ledger"] + codex_layers), str(unknown_layers))
    check("enforcement: n_unknown 恰 14(11-06 加 codex-stop-lint-hook;12-30 加指令改檔後推筆記)", n_unknown == 14, f"{n_unknown}")
    check("enforcement: 四 hook+pre-commit+pre-push+python+ci 共 8 active", n_active == 8, f"active={n_active} rows={[(r['layer'],r['status']) for r in rows]}")
    check("enforcement: total = 非unknown列數", n_total == len(rows) - n_unknown, f"total={n_total} rows={len(rows)}")


def t_enforcement_never_raises_on_missing():
    m = _load_lumos_inproc()
    # 完全不存在的 root/home 也不該炸(fail-open 自身可觀測)
    bad = Path(tempfile.mkdtemp(prefix="gctl-enf-bad-")) / "nope"
    rows = m.enforcement_status(root=bad, home=bad)
    # r1 審:別留 >=8 的鬆口,釘死列數(5 hook+pre-commit+pre-push+python+vendored+ci+anchor+required = 12;2026-09-03 加 dispatch-lens;
    # 2026-09-04 Codex完全支援 S0 加 9 列:codex-hook×5+codex-cli+claude-skills+codex-skills+agents-md = 21)
    check("enforcement: 缺目錄不炸、回恰 30 列(d6 加 codex-agent;09-14 加記憶過期清掃;10-05 加 claude-event-ledger;10-14 加繞閘問人;11-06 加收工寫法檢查兩家各一列;12-11 加部署後驗收;12-30 加指令改檔後推筆記兩家各一列)", isinstance(rows, list) and len(rows) == 30, f"{len(rows)}: {[r['layer'] for r in rows]}")
