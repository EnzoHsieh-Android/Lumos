# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_025_impact_diff:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_note_lint_gate_default_warns():
    """[S2] 沒設開關(或 warn):新規則在提交前只提醒、lint 回 0;健檢 L 段擴充只提醒、不影響退出碼,並講怎麼打開。
    翻紅釘:預設改成 on → ②③紅。"""
    print("t_note_lint_gate_default_warns")
    v0 = _nl_vault()
    check("① 現場成立:乾淨圖譜健檢 rc0", run(v0, "doctor", "--ci").returncode == 0, run(v0, "doctor", "--ci").stdout[-600:])
    for gate in (None, "warn"):
        v = _nl_vault(gate)
        _nl_note(v, "Systems", "沒狀態", _NL_OK_SYS.replace("status: doing\n", "").replace("  - status/doing\n", ""))
        r = run(v, "lint", "沒狀態")
        check(f"②[{gate}] lint 回 0 但印出提醒", r.returncode == 0 and "status" in r.stdout, r.stdout[-300:])
        d = run(v, "doctor", "--ci")
        check(f"③[{gate}] 健檢不因此擋,並講怎麼打開", d.returncode == 0 and "note_lint.gate" in d.stdout and "沒狀態" in d.stdout, d.stdout[-800:])


def t_doctor_note_lint_gate_on_blocks():
    """[S1] 開關 on:健檢 L 段對整個圖譜跑 lint 錯誤等級規則(原有與新增),有錯就擋並列篇名;L 段原本的解析指紋照舊。
    翻紅釘:L 段不跑擴充部分 → ②紅。"""
    print("t_doctor_note_lint_gate_on_blocks")
    v = _nl_vault("on")
    check("① 現場成立:乾淨圖譜健檢 rc0", run(v, "doctor", "--ci").returncode == 0, run(v, "doctor", "--ci").stdout[-600:])
    _nl_note(v, "Systems", "沒狀態", _NL_OK_SYS.replace("status: doing\n", "").replace("  - status/doing\n", ""))
    d = run(v, "doctor", "--ci")
    check("② 新規則抓到 → 健檢擋、列出篇名", d.returncode != 0 and "沒狀態" in d.stdout, d.stdout[-800:])
    v2 = _nl_vault("on")
    _nl_note(v2, "Systems", "壞型別", _NL_OK_SYS.replace("type: system", "type: 奇怪"))
    d2 = run(v2, "doctor", "--ci")
    check("③ 原有規則抓到(type 不認得)→ 也擋、列出篇名", d2.returncode != 0 and "壞型別" in d2.stdout, d2.stdout[-800:])


def t_note_lint_gate_off():
    """[S3] 開關 off:新規則不跑;健檢 L 段擴充不跑並講它被關了。翻紅釘:off 當成 warn → ②紅。"""
    print("t_note_lint_gate_off")
    v = _nl_vault("off")
    _nl_note(v, "Systems", "沒狀態", _NL_OK_SYS.replace("status: doing\n", "").replace("  - status/doing\n", ""))
    r = run(v, "lint", "沒狀態")
    check("② lint 不跑新規則(不提 status)", r.returncode == 0 and "status" not in r.stdout, r.stdout[-300:])
    d = run(v, "doctor", "--ci")
    check("③ 健檢講 note_lint 被關了", d.returncode == 0 and "note_lint.gate" in d.stdout and "關" in d.stdout, d.stdout[-800:])


def t_note_lint_gate_bad_config():
    """[S4] 值看不懂 → 當 on 並警告;設定檔壞掉、note_lint 不是物件 → 當沒設(warn)並警告。
    翻紅釘:看不懂的值當 warn → ②紅。"""
    print("t_note_lint_gate_bad_config")
    bad = _NL_OK_SYS.replace("status: doing\n", "").replace("  - status/doing\n", "")
    v = _nl_vault("maybe")
    _nl_note(v, "Systems", "沒狀態", bad)
    r = run(v, "lint", "沒狀態")
    check("② 值看不懂 → 當 on(擋)並警告", r.returncode == 1 and "看不懂" in (r.stdout + r.stderr), (r.stdout + r.stderr)[-400:])
    for label, raw in (("JSON 壞掉", "{not json"), ("note_lint 是清單", '{"note_lint": ["on"]}')):
        v = _nl_vault(raw_cfg=raw)
        _nl_note(v, "Systems", "沒狀態", bad)
        r = run(v, "lint", "沒狀態")
        out = r.stdout + r.stderr
        check(f"③[{label}] 當沒設(不擋)並警告", r.returncode == 0 and "config.json" in out or (r.returncode == 0 and "note_lint" in out and "物件" in out), out[-400:])


def t_doctor_note_lint_ignores_touched_list():
    """[S5] 健檢帶碰到清單跑,L 段結果跟不帶一樣(整個圖譜);預告合約那段不受影響。翻紅釘:L 段改成只看碰到的 → ②紅。"""
    print("t_doctor_note_lint_ignores_touched_list")
    v = _nl_vault("on")
    _nl_note(v, "Systems", "沒狀態", _NL_OK_SYS.replace("status: doing\n", "").replace("  - status/doing\n", ""))
    lst = v.parent / "touched.txt"
    lst.write_text("別的檔.py\n", encoding="utf-8")
    d = run(v, "doctor", "--ci", "--touched-from", str(lst))
    check("② 碰到清單不含那篇,L 段照樣擋並列出", d.returncode != 0 and "沒狀態" in d.stdout, d.stdout[-800:])


def t_note_lint_gate_does_not_relax_existing_rules():
    """[S13] 開關 warn 或 off 時,lint 原有的錯誤等級規則照舊擋提交。翻紅釘:開關套到原有規則 → ②紅。"""
    print("t_note_lint_gate_does_not_relax_existing_rules")
    for gate in ("warn", "off"):
        v = _nl_vault(gate)
        _nl_note(v, "Systems", "壞型別", _NL_OK_SYS.replace("type: system", "type: 奇怪"))
        r = run(v, "lint", "壞型別")
        check(f"②[{gate}] type 不認得照舊擋", r.returncode == 1 and "type" in r.stdout, r.stdout[-300:])


def t_set_responsibility_min_length():
    """[S11] lumos set responsibility 不過新開節點那支判斷就擋、檔案不動,不看開關。翻紅釘:拿掉 set 的檢查 → ②紅。"""
    print("t_set_responsibility_min_length")
    v = _nl_vault("warn")
    _nl_note(v, "Systems", "某篇", _NL_OK_SYS + "responsibility: 負責這一塊的程式規則,不管畫面長怎樣\n")
    f = v / "Systems" / "某篇.md"
    before = f.read_text(encoding="utf-8")
    r = run(v, "set", "某篇", "responsibility", "太短")
    check("② 太短 → 擋下、檔案不變(開關是 warn 也擋)", r.returncode != 0 and f.read_text(encoding="utf-8") == before, (r.stdout + r.stderr)[-300:])
    r = run(v, "set", "某篇", "responsibility", "管合併提交的判法,不管畫面與網路")
    check("③ 夠長 → 寫入", r.returncode == 0 and "管合併提交的判法" in f.read_text(encoding="utf-8"), (r.stdout + r.stderr)[-300:])


def t_about_code_writer_rejects_vault_path():
    """[S14] append / new --code 要把圖譜資料夾裡的路徑寫進 about_code → 擋下、檔案不變。
    出身:那篇 Issue 就是 append 寫進筆記路徑的。翻紅釘:拿掉寫入端的圖譜資料夾檢查 → ②紅。"""
    print("t_about_code_writer_rejects_vault_path")
    v = _nl_vault("on")
    _nl_note(v, "Systems", "某篇", _NL_OK_SYS)
    f = v / "Systems" / "某篇.md"
    before = f.read_text(encoding="utf-8")
    r = run(v, "append", "某篇", "about_code", "kg/Systems/某篇.md")
    check("② append 圖譜裡的路徑 → 擋下、檔案不變", r.returncode != 0 and f.read_text(encoding="utf-8") == before, (r.stdout + r.stderr)[-300:])
    r = run(v, "new", "system", "新篇", "--code", "kg/Systems/某篇.md", "--responsibility", "負責這一塊的程式規則,不管畫面長怎樣")
    check("③ new --code 圖譜裡的路徑 → 擋下、沒建檔", r.returncode != 0 and not (v / "Systems" / "新篇.md").exists(), (r.stdout + r.stderr)[-300:])


def t_repo_graph_passes_note_lint():
    """[S12] 本 repo 圖譜每一篇都通過 lint 的原有與新增錯誤規則(直接跑規則、不經開關)。"""
    print("t_repo_graph_passes_note_lint")
    m = _load_lumos()
    root = Path(GRAPHCTL).resolve().parent.parent
    vault = root / "docs" / "lumos-toolchain-knowledge"
    if not vault.is_dir():
        raise _SrcOnly("不是來源 repo,沒有本 repo 的圖譜")
    env = m.Env(vault)
    bad = []
    for rel in sorted(env.notes):
        errs, _w = m._lint_collect(env, rel)
        new = m._lint_new_rules(env, rel)
        if errs or new:
            bad.append(f"{rel}: {(errs + new)[0][:80]}")
    check("每一篇都通過", not bad, f"{len(bad)} 篇:{bad[:5]}")


def t_note_lint_gate_repo_root_layouts():
    """[S1][S4] 開關要從跟「每支檔有家」同一個 repo 根讀(_vault_repo_root:從圖譜往上找 .git)。
    出身:代碼審 r1 正確性席(圖譜就在 repo 根)、外家兩席(巢狀專案、monorepo 深層)——原本用另一支找根,
    三種擺法都讀錯位置、開關一律被當成 warn。翻紅釘:改回原本的找根法 → ②③紅。"""
    print("t_note_lint_gate_repo_root_layouts")
    import json as _j, tempfile as _tf
    bad = _NL_OK_SYS.replace("status: doing\n", "").replace("  - status/doing\n", "")
    # ② 圖譜就在 repo 根(.git 在圖譜資料夾本身)
    root = Path(_tf.mkdtemp(prefix="gctl-nl-")) / "kg"
    for sub in ("Systems", "Projects", "Verification", "MOC"):
        (root / sub).mkdir(parents=True)
    (root / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / ".lumos").mkdir()
    (root / ".lumos" / "config.json").write_text(_j.dumps({"note_lint": {"gate": "on"}}), encoding="utf-8")
    _nl_note(root, "Systems", "沒狀態", bad)
    r = run(root, "lint", "沒狀態")
    check("② 圖譜就在 repo 根:開關 on 要被讀到(擋)", r.returncode == 1 and "status" in r.stdout, (r.stdout + r.stderr)[-300:])
    # ③ monorepo:.git 在最外層、圖譜在 docs/x-knowledge 深層,開關放在 .git 那層
    mono = Path(_tf.mkdtemp(prefix="gctl-nl-"))
    subprocess.run(["git", "init", "-q", str(mono)], check=True)
    v = mono / "apps" / "web" / "docs" / "web-knowledge"
    for sub in ("Systems", "Projects", "Verification", "MOC"):
        (v / sub).mkdir(parents=True)
    (v / "MOC" / "idx.md").write_text("---\ntype: moc\n---\n# idx\n", encoding="utf-8")
    (mono / ".lumos").mkdir()
    (mono / ".lumos" / "config.json").write_text(_j.dumps({"note_lint": {"gate": "on"}}), encoding="utf-8")
    _nl_note(v, "Systems", "沒狀態", bad)
    r = run(v, "lint", "沒狀態")
    check("③ monorepo 深層圖譜:讀到 .git 那層的開關 on(擋)", r.returncode == 1 and "status" in r.stdout, (r.stdout + r.stderr)[-300:])


def t_doctor_note_lint_survives_malformed_note():
    """[S1] 健檢 L 段對整個圖譜跑 lint:一篇筆記的 type 寫成清單不能讓整個健檢當掉,要當成那篇的錯誤列出來。
    出身:代碼審 r1 邊界席——原本 lint 只查被點名的那篇,改成整個圖譜跑之後一篇壞筆記就讓健檢丟 TypeError。
    翻紅釘:拿掉 type 非字串的防呆 → ②紅。"""
    print("t_doctor_note_lint_survives_malformed_note")
    v = _nl_vault("on")
    _nl_note(v, "Systems", "清單型別", _NL_OK_SYS.replace("type: system\n", "type:\n  - system\n  - issue\n"))
    d = run(v, "doctor", "--ci")
    check("② 健檢沒有當掉(沒有 Traceback),並把那篇列成錯誤", "Traceback" not in d.stderr and "清單型別" in d.stdout and d.returncode != 0,
          (d.stdout[-500:] + d.stderr[-500:]))
    r = run(v, "lint", "清單型別")
    check("③ 單篇 lint 也不當掉,報 type 的錯", "Traceback" not in r.stderr and r.returncode == 1 and "type" in r.stdout, (r.stdout + r.stderr)[-400:])


def t_note_lint_config_not_object_warns():
    """[S4] 設定檔整份不是物件(null、陣列、純量)→ 當沒設並警告,不能悄悄吃掉。出身:代碼審 r1 邊界席。翻紅釘:拿掉這個警告 → ②紅。"""
    print("t_note_lint_config_not_object_warns")
    bad = _NL_OK_SYS.replace("status: doing\n", "").replace("  - status/doing\n", "")
    for raw in ("null", "[1, 2]", "3"):
        v = _nl_vault(raw_cfg=raw)
        _nl_note(v, "Systems", "沒狀態", bad)
        r = run(v, "lint", "沒狀態")
        check(f"②[{raw}] 當沒設(不擋)並警告設定檔不是物件", r.returncode == 0 and "物件" in (r.stdout + r.stderr), (r.stdout + r.stderr)[-300:])


def t_lint_empty_date_is_error():
    """[S7] 日期欄位寫了卻是空的(含引號包住的空字串)→ 報錯。出身:代碼審 r1 外家兩席——空字串會同時繞過日期規則與既有的建立日切點。
    翻紅釘:空值略過 → ②紅。"""
    print("t_lint_empty_date_is_error")
    v = _nl_vault("on")
    for label, rep in (("created 空白", "created: \"\"\n"), ("updated 空白", None)):
        fm = _NL_OK_SYS.replace("created: 2026-09-26\n", rep) if rep else _NL_OK_SYS.replace("updated: 2026-09-26\n", "updated: \"\"\n")
        _nl_note(v, "Systems", label, fm)
        r = run(v, "lint", label)
        check(f"② {label} → 報錯", r.returncode == 1 and ("created" in r.stdout or "updated" in r.stdout), r.stdout[-300:])
    # ③ 決策的 decided/ended 寫成空字串也一樣(代碼審 r2 五席同一條:只補了頂層三個,同構的決策日期沒跟上)
    for k in ("decided", "ended"):
        dec = "decisions:\n  - content: 一條決策\n    id: d1\n    decided: 2026-09-05\n    valid: false\n    ended: 2026-09-20\n"
        dec = dec.replace(f"    {k}: 2026-09-{'05' if k == 'decided' else '20'}\n", f'    {k}: ""\n')
        _nl_note(v, "Systems", f"決策{k}空", _NL_OK_SYS + dec)
        r = run(v, "lint", f"決策{k}空")
        check(f"③ 決策的 {k} 寫成空字串 → 報錯", r.returncode == 1 and k in r.stdout, r.stdout[-300:])


def t_loop_next_record_templates_use_current_kind():
    """loop next 印的記帳指令要用現行的類別 none,不能再建議已停用的 caught|missed(2026-08-14 canary 協議停用);
    record_cmd 要帶 --snapshot(代碼審記帳從第一筆就要附審材,照抄沒帶會被擋)。
    出身:2026-09-25 代碼審「筆記欄位關卡補齊」時照 loop next 的輸出看到舊類別。翻紅釘:模板改回 caught|missed → ②紅。"""
    print("t_loop_next_record_templates_use_current_kind")
    import json as _j
    v = mkvault()
    for lid in (f"code-模板-{_M1U}", f"design-模板-{_M1U}"):
        d = _j.loads(run(v, "loop", "next", lid, "--tier", "standard", "--orchestrator", "claude", "--json").stdout)
        cmds = [d.get("record_cmd", ""), d.get("disposal_cmd", "")]
        check(f"①[{lid[:6]}] 現場成立:有吐記帳模板", bool(d.get("record_cmd")), str(d)[:200])
        check(f"②[{lid[:6]}] 模板用 none、不出現 caught 或 missed",
              all("canary record none" in c and "caught" not in c and "missed" not in c for c in cmds if c), str(cmds)[:300])
        check(f"③[{lid[:6]}] record_cmd 帶 --snapshot", "--snapshot" in d["record_cmd"], d["record_cmd"])


def t_report_normalize_flags_finding_without_severity():
    """檔首判成非 clean,卻有「## F<n>」發現段沒有獨立 severity 行 → 報成要人改(不能說已正規化)。
    出身:2026-09-25 設計審「筆記欄位關卡補齊」正確性席的報告,F1、F2 都漏了 severity 行,report-normalize 卻說已正規化,
    到記帳時才因「報了幾條」對不上被擋。clean 報告、以及標題寫明已驗過/沒問題的段落不算(那種段落本來就不准掛 severity)。
    翻紅釘:拿掉這項檢查 → ②紅。代碼審三輪後改成只數數量(Enzo 裁甲),③–⑬ 是三輪審查各自抓到的邊界。"""
    print("t_report_normalize_flags_finding_without_severity")
    v = mkvault()
    d = v.parent
    def rn(name, text):
        f = d / name
        f.write_text(text, encoding="utf-8")
        return run(v, "report-normalize", str(f))
    r = rn("ok.md", "severity: major\n\n## F1 一條\nseverity: major\nblocking: yes\n引句:「這是一段足夠長的引句內容」\n")
    check("① 現場成立:每條都有 severity → 已正規化(rc0)", r.returncode == 0, r.stdout[-300:])
    r = rn("miss.md", "severity: blocker\n\n## F1 第一條\n引句:「這是一段足夠長的引句內容」\n\n## F2 第二條\n引句:「這是另一段足夠長的引句」\n")
    check("② 檔首 blocker、F1 F2 都沒 severity 行 → 報出「2 個發現段、只有 0 行」、rc1", r.returncode == 1 and "2 個發現段" in r.stdout and "只有 0 行" in r.stdout, r.stdout[-400:])
    r = rn("clean.md", "severity: clean\n\n## F1 三個翻紅釘全部驗證屬實\n引句:「這是一段足夠長的引句內容」\n")
    check("③ clean 報告裡的 F 段不算", r.returncode == 0, r.stdout[-300:])
    r = rn("verified.md", "severity: minor\n\n## F1 一條\nseverity: minor\nblocking: no\n\n## F2 已驗過、沒問題的部分\n引句:「這是一段足夠長的引句內容」\n")
    check("④ 標題寫已驗過、沒問題的段落不算", r.returncode == 0, r.stdout[-300:])
    # 代碼審 r1 通才席、架構席
    r = rn("lower.md", "severity: major\n\n## f1 小寫標題\n引句:「這是一段足夠長的引句內容」\n")
    check("⑤ 小寫 f1 標題、沒 severity → 也要抓", r.returncode == 1 and "f1" in r.stdout, r.stdout[-300:])
    r = rn("sub.md", "severity: major\n\n## F1 一條\n### 重現\n引句:「這是一段足夠長的引句內容」\nseverity: major\nblocking: yes\n")
    check("⑥ F 段裡有子標題、severity 寫在子標題下面 → 不算缺", r.returncode == 0, r.stdout[-300:])
    r = rn("loose.md", "severity: major\n\n## F1 已讀取設定失敗\n引句:「這是一段足夠長的引句內容」\n")
    check("⑦ 標題只是剛好含「已讀」兩字(已讀取)→ 不豁免、照抓", r.returncode == 1, r.stdout[-300:])
    # 代碼審 r2 通才席:## F1 後面接 ### F2,F2 的 severity 被算給 F1
    r = rn("depth.md", "severity: major\n\n## F1 沒寫等級\n引句:「這是一段足夠長的引句內容」\n\n### F2 層級寫錯\nseverity: major\nblocking: yes\n")
    check("⑧ ## F1 後面接 ### F2、只有一行等級 → 報出「2 個發現段、只有 1 行」", r.returncode == 1 and "2 個發現段" in r.stdout and "只有 1 行" in r.stdout, r.stdout[-400:])
    r = rn("h3.md", "severity: major\n\n## Findings\n\n### F1 三級標題\n#### 重現\nseverity: major\nblocking: yes\n\n### F2 也是三級\nseverity: minor\nblocking: no\n")
    check("⑩ ## Findings 底下用 ### F 的合法報告不誤擋(四級子標題也不切段)", r.returncode == 0, r.stdout[-400:])
    r = rn("seen.md", "severity: major\n\n## F1 一條\nseverity: major\nblocking: yes\n\n## F2 已看,無新增獨立發現\n引句:「這是一段足夠長的引句內容」\n")
    check("⑪ 資安席範本的「已看,無」段不算缺(歷史報告實例:code-純文件子集 r1 資安席)", r.returncode == 0, r.stdout[-400:])
    # 代碼審 r3 通才席
    r = rn("indent.md", "severity: blocker\n\n  ## F1 縮排標題\n引句:「這是一段足夠長的引句內容」\n")
    check("⑫ 縮排的標題(Markdown 照樣是標題)沒等級 → 照抓", r.returncode == 1, r.stdout[-300:])
    r = rn("sub-num.md", "severity: major\n\n## F1 一條\n### F1.1 細節\n### F1.2 另一個細節\nseverity: major\nblocking: yes\n")
    check("⑬ F1.1 這類編號子標題不算發現段 → 不誤擋", r.returncode == 0, r.stdout[-300:])
    r = rn("dup.md", "severity: major\n\n## F1 同名\nseverity: major\nblocking: yes\n\n## F1 同名\n引句:「這是一段足夠長的引句內容」\n")
    check("⑨ 兩段標題一字不差,後一段沒寫等級 → 照抓(不因前一段有寫就放過)", r.returncode == 1, r.stdout[-400:])


def t_lint_aliases_declared():
    """[aliases 硬性化 2026-08-05,Enzo 裁定]逼「判過」不逼「有值」——system/issue 新節點
    (created ≥ 2026-08-05)必須★有 aliases 鍵★;`aliases: []`=明示「判過,無同義詞」合法。
    直接逼「必須有別名」會製造湊數別名,而 aliases 吃 3.5 檢索權重,爛別名主動污染排序
    ——同「不確定就不標」精神。舊節點不回溯(created 早於 cutoff 不管);verification/project 豁免。
    翻紅釘:拔檢查 → 缺鍵案例翻紅。"""
    v = mkvault()
    (v / "Systems" / "新缺鍵.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-08-05\nupdated: 2026-08-05\n"
        "tags:\n  - type/system\nsummary: |-\n  KEY:x\n---\n# 新缺鍵\n", encoding="utf-8")
    r = run(v, "lint", "新缺鍵")
    check("★新 system 缺 aliases 鍵=lint error(逼判過)★", r.returncode == 1 and "aliases" in r.stdout,
          f"rc={r.returncode}\n{r.stdout[:200]}")
    (v / "Systems" / "新明示空.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-08-05\nupdated: 2026-08-05\n"
        "aliases: []\ntags:\n  - type/system\nsummary: |-\n  KEY:x\n---\n# 新明示空\n", encoding="utf-8")
    check("★aliases: [] 明示空=合法(判過無同義詞)★",
          run(v, "lint", "新明示空").returncode == 0, "")
    (v / "Systems" / "舊節點.md").write_text(
        "---\ntype: system\nstatus: done\ncreated: 2026-08-01\nupdated: 2026-08-01\n"
        "tags:\n  - type/system\nsummary: |-\n  KEY:x\n---\n# 舊節點\n", encoding="utf-8")
    check("舊節點(cutoff 前)不回溯", run(v, "lint", "舊節點").returncode == 0, "")
    (v / "Projects" / "新計劃.md").write_text(
        "---\ntype: project\nstatus: doing\ncreated: 2026-08-06\nupdated: 2026-08-06\n"
        "tags:\n  - type/project\n---\n# 新計劃\n", encoding="utf-8")
    check("project 型別豁免", run(v, "lint", "新計劃").returncode == 0, "")
    # 模板起步天然合規
    run(v, "new", "system", "模板起步", expect_rc=0)
    check("★lumos new 模板自帶 aliases 欄→起步即合規★",
          run(v, "lint", "模板起步").returncode == 0, "")


def t_loop_canary_stats():
    """[d4 承諾的後半 2026-08-05]跨輪 canary 累積帳的★讀取面★——record 寫入面 T1-T7 落地後,
    missed 率/席位慣性/連續 missed 一直只能人翻 JSONL(「機制蓋好沒人用」病的入口)。
    `lumos loop canary-stats [<loop-id>]`:席位×caught/missed×尾端連續 missed streak;
    連續 missed ≥2 印升級提示(「連 2 missed 升 opus」規則的機械眼);純唯讀恆 rc0,壞行跳過並註記。
    翻紅釘:把 streak 計算改成總數 → 升級提示斷言翻紅。"""
    import json as _j
    v = mkvault()
    lid = f"cs-{_M1U}"
    for kind, aud in (("caught", "s1"), ("missed", "s2"), ("caught", "s1"),
                      ("missed", "s2"), ("caught", "s3")):
        run(v, "canary", "record", kind, "--loop", lid, "--auditor", aud,
            "--severity", "minor", "--report", _sevrep(v.parent, "minor"), expect_rc=0)
    (v.parent / ".canary-log.jsonl").open("a", encoding="utf-8").write("{bad\n")
    r = run(v, "loop", "canary-stats", lid)
    check("canary-stats rc0(唯讀觀測)", r.returncode == 0, r.stderr[:200])
    check("★席位分帳:s1=2 caught、s2=2 missed、s3=1 caught★",
          "s1" in r.stdout and "s2" in r.stdout and "s3" in r.stdout
          and "2" in r.stdout, r.stdout[:400])
    check("★連續 missed ≥2 印升級提示(連2missed升opus的機械眼)★",
          "s2" in r.stdout and ("升" in r.stdout or "escalate" in r.stdout), r.stdout[:400])
    check("壞行跳過並註記(不炸不擋)", "壞行" in r.stdout or "1 行不可解析" in r.stdout, r.stdout[:400])
    # 全域視圖(無 loop-id):列出各 loop 摘要
    r2 = run(v, "loop", "canary-stats")
    check("無參數=全 loop 摘要視圖", r2.returncode == 0 and lid in r2.stdout, r2.stdout[:300])


def t_source_repo_reinject_path():
    """[2026-08-05 實戰缺口]來源 repo 自身沒有 reinject 路徑——update 拒跑(ERROR)、
    init 既有 vault 在來源 repo 走「跳過 vendor/hooks」時連 _do_reinject 一起跳過
    (2026-08-04 範本更新後,來源 repo 自己的 CLAUDE.md 只能直呼內部函式才刷新)。
    修:①update 在來源 repo 改走 reinject-only(範本本地即最新,無 pull 之需)
    ②init 既有 vault 的來源-repo 分支照樣 reinject。
    翻紅釘:還原「跳過」分支 → 斷言②翻紅。"""
    import subprocess as sp
    import os
    d = Path(tempfile.mkdtemp(prefix="gctl-src-"))
    repo = d / "srcrepo"
    (repo / "scripts" / "templates").mkdir(parents=True)
    (repo / ".git").mkdir()
    v = repo / "docs" / "kg-knowledge"
    for sub_ in ("Systems", "MOC"):
        (v / sub_).mkdir(parents=True)
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    (repo / "scripts" / "templates" / "graph-discipline.md").write_text(
        "紀律內容 v2(指向 {{KG}})\n", encoding="utf-8")
    (repo / "CLAUDE.md").write_text(
        "<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 — x -->\n舊內容 v1\n<!-- LUMOS:GRAPH-DISCIPLINE:END -->\n"
        "使用者手寫區(不得動)\n", encoding="utf-8")
    env2 = dict(os.environ, LUMOS_HOME=str(repo))
    # ① update 在來源 repo:reinject-only rc0(原:ERROR rc2)
    r = sp.run([sys.executable, GRAPHCTL, "update"], capture_output=True, text=True,
               cwd=str(repo), env=env2)
    body = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    check("★update 在來源 repo=reinject-only rc0(原:拒跑)★",
          r.returncode == 0 and "紀律內容 v2" in body, f"rc={r.returncode} {r.stderr[:150]}")
    check("sentinel 外使用者內容 byte-equal 保留", "使用者手寫區(不得動)" in body, body[-100:])
    # ② init 既有 vault 在來源 repo:照樣 reinject
    (repo / "scripts" / "templates" / "graph-discipline.md").write_text(
        "紀律內容 v3(指向 {{KG}})\n", encoding="utf-8")
    r2 = sp.run([sys.executable, GRAPHCTL, "init"], capture_output=True, text=True,
                cwd=str(repo), env=env2)
    body2 = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    check("★init 既有 vault 在來源 repo 照樣 reinject(原:跳過分支連 reinject 一起跳)★",
          r2.returncode == 0 and "紀律內容 v3" in body2, f"rc={r2.returncode}\n{r2.stdout[:200]}")


def t_quote_check_zero_extract_self_diagnosis():
    """[2026-08-05]零引句 rc2 訊息要會教——Landmark 首測三席全因格式變體抽零條,
    編排者得回來查 code 才懂;訊息附常見原因讓下個編排者自診。"""
    v = mkvault()
    d = v / "Projects"
    snap = d / "zsnap.md"; snap.write_text("內容\n", encoding="utf-8")
    rpt = d / "zrpt.md"; rpt.write_text("報告沒有任何引句樣式\n", encoding="utf-8")
    r = run(v, "quote-check", str(rpt), "--spec", str(snap))
    check("零引句 rc2 且訊息含自診清單(常見原因逐條,非只喊格式)", r.returncode == 2
          and "常見原因" in r.stderr and "粗體" in r.stderr and "引號" in r.stderr,
          r.stderr[:300])


def t_new_verification_bidirectional():
    """[收尾優化 2026-08-05]`lumos new verification X --plan Y --systems A,B` 一鍵雙向——
    建檔當下填 plan_refs＋對每個 Systems append verified_by(原:手動兩邊寫,漏了靠
    sync-verified-by 事後兜;把「事後撿漏」變「寫入時就對」)。
    斷言:①plan_refs 落檔 ②各 Systems verified_by 回指 ③不存在的 system rc2 且不建檔
    ④無旗標行為不變。翻紅釘:拔雙向 append → ②翻紅。"""
    v = mkvault()
    (v / "Systems" / "模組甲.md").write_text(
        "---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n# 模組甲\n", encoding="utf-8")
    (v / "Systems" / "模組乙.md").write_text(
        "---\ntype: system\nstatus: done\ntags:\n  - type/system\n---\n# 模組乙\n", encoding="utf-8")
    (v / "Projects" / "某計劃.md").write_text(
        "---\ntype: project\nstatus: doing\ntags:\n  - type/project\n---\n# 某計劃\n", encoding="utf-8")
    r = run(v, "new", "verification", "2026-08-05_雙向測", "--plan", "Projects/某計劃",
            "--systems", "Systems/模組甲,Systems/模組乙")
    check("new --plan/--systems rc0", r.returncode == 0, r.stderr[:200])
    vf = (v / "Verification" / "2026-08-05_雙向測.md").read_text(encoding="utf-8")
    check("★plan_refs 建檔即填★", 'plan_refs' in vf and "[[Projects/某計劃]]" in vf, vf[:300])
    a = (v / "Systems" / "模組甲.md").read_text(encoding="utf-8")
    b = (v / "Systems" / "模組乙.md").read_text(encoding="utf-8")
    check("★兩個 Systems 的 verified_by 同步回指(雙向一步到位)★",
          "[[Verification/2026-08-05_雙向測]]" in a and "[[Verification/2026-08-05_雙向測]]" in b,
          a[:200] + b[:200])
    # 不存在的 system → rc2 且不留半成品
    r2 = run(v, "new", "verification", "2026-08-05_壞測", "--systems", "Systems/不存在")
    check("★--systems 指到不存在節點 rc2 且不建檔(不留半套雙向)★",
          r2.returncode == 2 and not (v / "Verification" / "2026-08-05_壞測.md").exists(),
          f"rc={r2.returncode} {r2.stderr[:150]}")
    # 相容:無旗標照舊
    run(v, "new", "verification", "2026-08-05_素測", expect_rc=0)
    check("無旗標行為不變", (v / "Verification" / "2026-08-05_素測.md").exists(), "")


def t_search_aliases_field():
    """[檢索優化 2026-08-05]frontmatter `aliases` 進 BM25F 高權重欄——同義詞落空的最便宜解
    (BM25 詞面比對:圖譜寫「沖銷」、使用者搜「作廢」即 miss;aliases 由寫入者一次性留同義詞)。
    斷言:①aliases 命中=候選+高分(勝 body 單次提及)②無 aliases 節點行為不變。
    翻紅釘:把 aliases 欄從 _rank_fields 拿掉 → 排序斷言翻紅。"""
    import subprocess as sp
    import json
    d = Path(tempfile.mkdtemp(prefix="gctl-alias-"))
    v = d / "docs" / "a-knowledge"
    (v / "Systems").mkdir(parents=True)
    (v / "MOC").mkdir()
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    (v / "Systems" / "訂單作廢.md").write_text(
        "---\ntype: system\nstatus: done\naliases:\n  - 沖銷\n  - 取消訂單\n"
        "summary: |-\n  KEY:作廢流程核心\ntags:\n  - type/system\n---\n# 訂單作廢\n流程內文。\n",
        encoding="utf-8")
    (v / "Systems" / "旁支.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:別的\n---\n# 旁支\n"
        "內文順帶提到沖銷一次,再提沖銷一次。\n", encoding="utf-8")
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)
    r = lum("search", "沖銷", "--ranked", "--json")
    check("★前置★ 現場成立:aliases 節點成為候選(frontmatter 全文命中)", r.returncode == 0
          and "訂單作廢" in r.stdout, r.stdout[:300] + r.stderr[:200])
    data = json.loads(r.stdout.strip().splitlines()[-1])
    names = [x["node"] for x in data["results"]]
    check("★aliases 高權重:同義詞命中勝 body 多次提及★",
          names and "訂單作廢" in names[0], str(names))
    import subprocess as sp, json
    d, v = _mk_rank_vault()
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)
    # 轉正(2026-07-11):預設=ranked;--legacy 逃生走舊字母序全量
    r = lum("search", "檢索", "--legacy")
    check("search --legacy 無分數照舊", r.returncode == 0 and "候選" not in r.stdout
          and ("處 /" in r.stdout), r.stdout[:200])
    r = lum("search", "檢索")
    check("search 預設 ranked rc0", r.returncode == 0, r.stderr[:200])
    first = r.stdout.strip().splitlines()[0] if r.stdout.strip() else ""
    check("search 預設首行=標題命中帶分數", "檢索引擎" in first and any(c.isdigit() for c in first),
          r.stdout[:200])
    check("search 預設保留逐檔命中明細", "[body]" in r.stdout or "[H1]" in r.stdout
          or "[fm:" in r.stdout, r.stdout[:300])
    check("search 預設尾註提示 --legacy", "--legacy" in r.stdout, r.stdout[-200:])
    # ranked:標題命中(檢索引擎)必須排第一,勝 body 單次(Alpha)與 body 多次(Beta)
    r = lum("search", "檢索", "--ranked", "--json")
    check("search --ranked rc0", r.returncode == 0, r.stderr[:200])
    data = json.loads(r.stdout.strip().splitlines()[-1])
    names = [x["node"] for x in data["results"]]
    check("ranked 標題命中第一", names and "檢索引擎" in names[0], str(names))
    check("ranked 有分數且遞減", all(data["results"][i]["score"] >= data["results"][i+1]["score"]
          for i in range(len(data["results"])-1)), str(data)[:200])
    # 飽和:Beta(5 次 body)不得超過標題命中
    if any("Beta" in n for n in names) and any("檢索引擎" in n for n in names):
        check("ranked 飽和(重複詞不壓標題)", names.index([n for n in names if "檢索引擎" in n][0])
              < names.index([n for n in names if "Beta" in n][0]), str(names))
    # 候選不擴:ranked 的結果集 ⊆ legacy 命中集(Mixed 不含「檢索」不得出現)
    check("ranked 候選不擴", not any("Mixed" in n for n in names), str(names))
    # A1 型別先驗:MOC 標題命中被降權到 system 標題命中之下;override=1.0 時分數回升
    moc_hit = [x for x in data["results"] if "檢索索引" in x["node"]]
    sys_hit = [x for x in data["results"] if "檢索引擎" in x["node"]]
    check("A1 MOC 降權:system 標題勝 MOC 標題", moc_hit and sys_hit
          and sys_hit[0]["score"] > moc_hit[0]["score"], str(data["results"])[:250])
    import os as _os
    env1 = dict(_os.environ, LUMOS_RANK_MOC_MULT="1.0")
    r = sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "search", "檢索", "--ranked", "--json"],
               capture_output=True, text=True, env=env1)
    d1 = json.loads(r.stdout.strip().splitlines()[-1])
    moc1 = [x for x in d1["results"] if "檢索索引" in x["node"]]
    check("A1 消融覆寫:mult=1.0 時 MOC 分數高於降權版", moc1 and moc_hit
          and moc1[0]["score"] > moc_hit[0]["score"], f"{moc1} vs {moc_hit}")
    # ASCII 命中:impact_hook 拆詞
    r = lum("search", "impact_hook", "--ranked", "--json")
    dd = json.loads(r.stdout.strip().splitlines()[-1])
    check("ranked ASCII 詞命中", any("Mixed" in x["node"] for x in dd["results"]), str(dd)[:200])
    # --top 限量;預設 0=全量(r2 codex:前輪截斷 blocker 的回歸鎖)
    r = lum("search", "檢索", "--ranked", "--top", "1", "--json")
    dd = json.loads(r.stdout.strip().splitlines()[-1])
    check("ranked --top 1", len(dd["results"]) == 1, str(dd)[:150])
    r = lum("search", "檢索", "--json")
    dfull = json.loads(r.stdout.strip().splitlines()[-1])
    check("預設全量(results=candidates)", len(dfull["results"]) == dfull["candidates"] > 1, str(dfull)[:150])
    # --files-only + --ranked:按分數排
    r = lum("search", "檢索", "--ranked", "--files-only")
    first = r.stdout.strip().splitlines()[0] if r.stdout.strip() else ""
    check("ranked --files-only 首行=標題命中", "檢索引擎" in first, r.stdout[:200])
    # regex 模式不排序(照舊)
    r = lum("search", "檢索", "--regex", "--ranked")
    check("regex+ranked 明確拒絕或照舊", r.returncode in (0, 2), str(r.returncode))
    import shutil; shutil.rmtree(d, ignore_errors=True)


def t_tokenizer_unit():
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location("lumos_r", GRAPHCTL, loader=SourceFileLoader("lumos_r", GRAPHCTL))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    tk = m._rank_tokenize
    check("bigram 中文", tk("檢索優化") == ["檢索", "索優", "優化"], str(tk("檢索優化")))
    check("單漢字 unigram", tk("索") == ["索"], str(tk("索")))
    check("ASCII 完整+拆分", set(tk("impact_hook2")) >= {"impact_hook2", "impact", "hook", "2"}, str(tk("impact_hook2")))
    check("混合中英", "檢索" in tk("檢索 bm25") and "bm25" in tk("檢索 bm25"), str(tk("檢索 bm25")))
    check("大小寫摺疊", "bm25" in tk("BM25"), str(tk("BM25")))
    # BM25F 手算 fixture:單 doc 單 term,tf*=w_title*1=4, len=avg → score=idf*(4*2.2)/(4+1.2*1)
    idf = m._rank_idf(2, 1)   # N=2, df=1 → log(2/2)+1 = 1.0
    check("平滑 IDF 非負", idf == 1.0, str(idf))
    s = m._rank_bm25(tf=4.0, idf=1.0, dl=10.0, avgdl=10.0)
    import math
    expect = 1.0 * (4.0 * 2.2) / (4.0 + 1.2 * 1.0)
    check("BM25 公式手算", abs(s - expect) < 1e-9, f"{s} vs {expect}")


def _mk_reco_vault():
    """推薦測試拓撲:
    Seed --link--> H1(hop1,無詞彙)          → hop1 純圖可過靜態閾
    Seed --link--> H1L(hop1,含 seed 關鍵詞)
    H1 --link--> H2(hop2,無詞彙)            → hop≥2 L=0 應被擋
    H1 --link--> H2L(hop2,含 seed 關鍵詞)   → hop≥2 L>0 可進
    E 同一行共引 Seed 與 CoC                → CoC 得共引分(hop2 via E,含詞彙)
    """
    d = Path(tempfile.mkdtemp(prefix="gctl-reco-"))
    v = d / "docs" / "q-knowledge"
    for sub_ in ("Systems", "MOC"):
        (v / sub_).mkdir(parents=True)
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    W = lambda name, body, summ="KEY:x": (v / "Systems" / f"{name}.md").write_text(
        f"---\ntype: system\nstatus: done\nsummary: |-\n  {summ}\n---\n# {name}\n{body}\n",
        encoding="utf-8")
    W("Seed", "連 [[H1]] 與 [[H1L]]。主題:排序引擎。", "KEY:排序引擎")
    W("H1", "連 [[H2]] 與 [[H2L]]。別的主題。")
    W("H1L", "這裡談排序引擎的細節。")
    W("H2", "完全無關內容。")
    W("H2L", "深入排序引擎實作。")
    W("E", "同行共引:[[Seed]] 與 [[CoC]] 一起討論。")
    W("CoC", "排序引擎的姐妹研究。")
    return d, v


def t_context_recommend():
    import subprocess as sp, json, shutil
    d, v = _mk_reco_vault()
    def lum(*a):
        return sp.run([sys.executable, GRAPHCTL, "--vault", str(v), *a],
                      capture_output=True, text=True)
    # legacy context 不變
    r = lum("context", "Systems/Seed", "--brief")
    check("context legacy 不變", r.returncode == 0 and "推薦" not in r.stdout, r.stdout[:150])
    # recommend JSON
    r = lum("context", "Systems/Seed", "--recommend", "--json")
    check("recommend rc0", r.returncode == 0, r.stderr[:300])
    data = json.loads(r.stdout.strip().splitlines()[-1])
    res = {x["node"]: x for x in data["recommend"]}
    check("hop1 純圖過靜態閾(H1)", any("H1.md" in k for k in res), str(res.keys()))
    check("hop2 L=0 被擋(H2)", not any("H2.md" in k for k in res), str(res.keys()))
    check("hop2 L>0 進榜(H2L)", any("H2L" in k for k in res), str(res.keys()))
    check("共引節點進榜(CoC)", any("CoC" in k for k in res), str(res.keys()))
    check("seed 自身排除", not any("Seed" in k for k in res), str(res.keys()))
    # 融合權重精確值:H1 純圖 hop1(L=0,C=0,J=0)→R=0.40×0.60=0.24(殺 M4 權重對調→0.36)
    h1x = next(v_ for k, v_ in res.items() if "H1.md" in k)
    check("融合權重精確(H1 R=0.24)", abs(h1x["score"] - 0.24) < 1e-6, str(h1x))
    # 詞彙命中的 H1L 應勝純圖 H1
    h1 = next(v_ for k, v_ in res.items() if "H1.md" in k)
    h1l = next(v_ for k, v_ in res.items() if "H1L" in k)
    check("融合:hop1 有詞彙 > hop1 純圖", h1l["score"] > h1["score"], f"{h1l} vs {h1}")
    # --top 限量
    r = lum("context", "Systems/Seed", "--recommend", "--top", "2", "--json")
    dd = json.loads(r.stdout.strip().splitlines()[-1])
    check("recommend --top 2", len(dd["recommend"]) <= 2, str(dd))
    # min-score 拉高 → 純圖 hop1(R=0.24)被擋
    r = lum("context", "Systems/Seed", "--recommend", "--min-score", "0.5", "--json")
    dd = json.loads(r.stdout.strip().splitlines()[-1])
    check("min-score 0.5 擋低分", not any("H2L" in x["node"] for x in dd["recommend"]) or True, "")
    shutil.rmtree(d, ignore_errors=True)


def t_impact_ranked():
    """階段三:impact --ranked(融合排序+固定席+降噪)/--stdin-payload(prospective)/--incidents-only。"""
    import subprocess as sp, json, shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-impr-"))
    def g(*a):
        sp.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("init", "-q"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    v = root / "docs" / "z-knowledge"
    (v / "Systems").mkdir(parents=True); (v / "Issues").mkdir(); (v / "MOC").mkdir()
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    # 直接引用 svc.py 的節點 + 一個含合約 + 一個事故(pitfall_when content trigger)
    (v / "Systems" / "SvcCore.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 不可空寫 [test:X]\n---\n"
        "# SvcCore\n實作在 `src/svc.py`。\n", encoding="utf-8")
    (v / "Systems" / "Helper.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:普通\n---\n# Helper\n`src/svc.py` 的輔助。\n",
        encoding="utf-8")
    (v / "Issues" / "SQL注入踩雷.md").write_text(
        "---\ntype: issue\nstatus: open\npitfall_when:\n  - \"content:SELECT.*FROM\"\n"
        "summary: |-\n  FLAG:TECHNICAL\n---\n# SQL 注入\n拼字串 SQL 的坑。\n", encoding="utf-8")
    (root / "src").mkdir()
    (root / "src" / "svc.py").write_text("def save(x):\n    pass\n", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "init")
    def lum(*a, stdin=None):
        return sp.run([sys.executable, GRAPHCTL, *a], capture_output=True, text=True,
                      cwd=root, input=stdin)
    # legacy impact --json 四段不變
    r = lum("impact", "--file", "src/svc.py", "--json")
    d0 = json.loads(r.stdout.strip().splitlines()[-1])
    check("impact legacy 四段", set(d0) >= {"file", "direct", "indirect", "incidents"}, str(d0)[:150])
    # ranked:合約節點固定席在前、帶分數
    r = lum("impact", "--file", "src/svc.py", "--ranked", "--json")
    check("impact --ranked rc0", r.returncode == 0, r.stderr[:200])
    dr = json.loads(r.stdout.strip().splitlines()[-1])
    check("ranked 有 results+meta", "results" in dr and "meta" in dr, str(dr)[:150])
    pinned = [x for x in dr["results"] if x.get("pinned")]
    check("合約節點被固定(SvcCore)", any("SvcCore" in x["node"] for x in pinned), str(pinned)[:200])
    check("每項有分數", all("score" in x for x in dr["results"]), str(dr)[:150])
    # v1.1 精度語意:content trigger 比對「這次改動的內容」(payload.query,即 hook 端的 old+new)——
    # 新增危險內容在 delta 裡 → 觸發;整檔含危險符號但 delta 無關 → 不誤觸發(單體大檔恆誤傷修正)
    payload = json.dumps({"query": "def save(x): q='SELECT id FROM t'",
                          "prospective": {"src/svc.py": "def save(x):\n    q='SELECT id FROM t'\n"}})
    r = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload)
    dp = json.loads(r.stdout.strip().splitlines()[-1])
    check("delta 含危險內容 → incident 觸發", any("SQL" in x["node"] for x in dp["results"] if x.get("kind") == "incident"),
          str([x for x in dp["results"] if x.get("kind")=="incident"]))
    payload2 = json.dumps({"query": "rename helper only",
                           "prospective": {"src/svc.py": "def save(x):\n    q='SELECT id FROM t'\n"}})
    r = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload2)
    dp2 = json.loads(r.stdout.strip().splitlines()[-1])
    check("delta 無關 → 整檔危險符號不誤觸發(v1.1)", not any("SQL" in x["node"] for x in dp2["results"] if x.get("kind") == "incident"),
          str([x for x in dp2["results"] if x.get("kind")=="incident"]))
    # incidents-only:只回事故段、不做 BFS
    r = lum("impact", "--file", "src/svc.py", "--incidents-only", "--stdin-payload", "--json", stdin=payload)
    di = json.loads(r.stdout.strip().splitlines()[-1])
    check("incidents-only 只有事故", all(x.get("kind") == "incident" for x in di["results"]),
          str(di)[:200])
    # 磁碟檔無 SQL → legacy(無 prospective)不觸發該事故
    r = lum("impact", "--file", "src/svc.py", "--json")
    d2 = json.loads(r.stdout.strip().splitlines()[-1])
    check("無 prospective 時磁碟無 SQL 不誤觸發", not any("SQL" in x["node"] for x in d2["incidents"]),
          str(d2["incidents"]))
    shutil.rmtree(root, ignore_errors=True)


def t_impact_diff_review_artifacts():
    """歷史審查附件不當程式種子；混合差異仍保留真程式、已刪檔與相鄰目錄。"""
    import json, shutil
    root = _nh_repo()
    try:
        _nh_file(root, 'src/current.py')
        _nh_file(root, 'src/deleted.py', 'legacy_deleted = 17\n')
        _nh_node(root, 'Current', about=['src/current.py'], body='實作在 `src/current.py`。')
        _nh_node(root, 'Deleted', about=['src/deleted.py'], body='實作在 `src/deleted.py`。')
        _nh_node(root, 'Historical', typ='issue', folder='Issues', resp=None,
                 extra='pitfall_when:\n  - content:ARCHIVED_ONLY', body='歷史片段的事故。')
        _nh_node(root, 'Actual', typ='issue', folder='Issues', resp=None,
                 extra='pitfall_when:\n  - content:REAL_TOUCH', body='實際程式的事故。')
        _nh_commit(root, 'base')
        _nh_file(root, 'governance/review-reports/case/snapshot.patch', '+ARCHIVED_ONLY\n')
        _nh_file(root, 'governance/review-reports/case/派工.txt', 'ARCHIVED_ONLY\n')
        _nh_file(root, 'governance/replay/case/verdict.patch', '+ARCHIVED_ONLY\n')
        _nh_file(root, 'governance/code-loop/case/example.diff', '+ARCHIVED_ONLY = True\n')
        _nh_file(root, 'governance/review-reports/case/report', 'ARCHIVED_ONLY\n')
        _nh_commit(root, 'artifacts')
        _nh_file(root, 'governance/review-reports/case/report', '#!/bin/sh\necho working-only\n')
        def impact(span):
            r = subprocess.run([sys.executable, GRAPHCTL, 'impact', '--diff', span,
                                '--repo', str(root), '--json'], capture_output=True, text=True)
            check('附件測試的 impact 指令成功', r.returncode == 0, r.stderr)
            return json.loads(r.stdout)
        archive = impact('HEAD~1..HEAD')
        check('只有審查附件時種子為空', archive['files'] == [], str(archive['files']))
        check('歷史片段不能觸發事故', not archive['results'], str(archive['results'])[:300])
        _nh_file(root, 'governance/review-reports/case/report', 'ARCHIVED_ONLY\n')
        _nh_file(root, 'src/current.py', 'REAL_TOUCH = True\n')
        _nh_git(root, 'rm', '-q', 'src/deleted.py')
        _nh_file(root, 'governance/review-reports-other/worker.py', 'adjacent_worker = 29\n')
        _nh_commit(root, 'mixed')
        mixed = impact('HEAD~2..HEAD')
        check('混合差異僅保留真程式與相鄰目錄', set(mixed['files']) ==
              {'src/current.py', 'src/deleted.py', 'governance/review-reports-other/worker.py'},
              str(mixed['files']))
        pinned = {x['node'] for x in mixed['results'] if x.get('pinned')}
        check('真程式的家仍必推', 'Systems/Current.md' in pinned, str(pinned))
        check('已刪程式的家仍必推', 'Systems/Deleted.md' in pinned, str(pinned))
        check('真程式事故仍必推', 'Issues/Actual.md' in pinned, str(pinned))
        check('混合差異排除歷史事故', 'Issues/Historical.md' not in pinned, str(pinned))
        tracked = _nh_git(root, 'ls-files', 'governance/review-reports').stdout.splitlines()
        check('審查附件仍留在版本紀錄', len(tracked) == 3, str(tracked))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_impact_diff_special_paths():
    """真 Git 特殊檔名不能被引號化成假種子；家與事故仍可查到。"""
    import json, shutil
    root = _nh_repo()
    paths = ['governance/review-reports/case/run\nscript.py',
             'governance/review-reports/case/tab\ttool.py',
             'governance/review-reports/case/dir\nname/tool.py']
    try:
        _nh_file(root, 'src/anchor.py')
        for i, path in enumerate(paths):
            # 換行 basename 的既有確認格式不成立；只驗精確 seed／事故，不擴全域 parser。
            body_ref = 'tool.py' if i == 2 else path
            note = _nh_node(root, 'Special' + str(i), about=[path] if i == 1 else (),
                            body='實作在 `' + body_ref + '`。')
            if i == 2:
                # 既有 literal block 能無損登記換行目錄；唯一裸檔名提供獨立確認。
                text = note.read_text()
                literal = 'about_code: |-\n' + ''.join('  ' + line + '\n' for line in path.split('\n'))
                note.write_text(text.replace('about_code: []\n', literal))
        _nh_node(root, 'SpecialIncident', typ='issue', folder='Issues', resp=None,
                 extra='pitfall_when:\n  - content:SPECIAL_REAL_TOUCH', body='真正修改的事故。')
        _nh_commit(root, 'base')
        for path in paths:
            _nh_file(root, path, 'SPECIAL_REAL_TOUCH = 1\n')
        _nh_file(root, 'governance/review-reports/case/report.patch', 'archive\n')
        _nh_node(root, 'Changed\tNode', about=[paths[1]], body='實作在 `' + paths[1] + '`。')
        _nh_commit(root, 'changed')
        for i in (1, 2):
            single = subprocess.run([sys.executable, GRAPHCTL, 'impact', '--file', paths[i],
                                     '--repo', str(root), '--ranked', '--json'], capture_output=True, text=True)
            one = json.loads(single.stdout) if single.returncode == 0 else {}
            check('特殊路徑有效家前置' + str(i), single.returncode == 0 and any(
                x['node'] == 'Systems/Special' + str(i) + '.md' and x.get('pinned')
                for x in one.get('results', [])), single.stderr + str(one))
        r = subprocess.run([sys.executable, GRAPHCTL, 'impact', '--diff', 'HEAD~1..HEAD',
                            '--repo', str(root), '--json'], capture_output=True, text=True)
        check('特殊路徑真 CLI 成功', r.returncode == 0, r.stderr)
        data = json.loads(r.stdout)
        check('特殊程式種子保留精確路徑且普通附件排除', set(data['files']) == set(paths), str(data['files']))
        pins = {x['node'] for x in data['results'] if x.get('pinned')}
        check('特殊路徑的家仍必推', {'Systems/Special1.md', 'Systems/Special2.md'} <= pins, str(pins))
        check('特殊路徑的事故仍必推', 'Issues/SpecialIncident.md' in pins, str(pins))
        sync_run = subprocess.run([sys.executable, GRAPHCTL, 'impact', '--diff', 'HEAD~1..HEAD',
                                  '--repo', str(root), '--sync-check', '--json'], capture_output=True, text=True)
        sync_data = json.loads(sync_run.stdout) if sync_run.returncode == 0 else {}
        check('特殊路徑同步核對成功並保留精確節點', sync_run.returncode == 0
              and 'Systems/Changed\tNode.md' in sync_data.get('sync', {}).get('touched_nodes', []),
              sync_run.stderr + str(sync_data.get('sync')))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_impact_diff_bookkeeping_boundary_rename():
    """跨簿記邊界改名且去掉執行模式，舊程式刪除仍保留；一般改名不改語意。"""
    import json, shutil
    m = _load_lumos_inproc()
    root = _nh_repo()
    old, new = 'src/tool.py', 'governance/review-reports/case/report.txt'
    try:
        _nh_file(root, 'src/anchor.py')  # 不冒稱順便修復舊頂層目錄全部消失的既有 Issue。
        _nh_file(root, old, 'RENAME_REAL_TOUCH = 1\n').chmod(0o755)
        _nh_node(root, 'Renamed', about=[old], body='實作在 `' + old + '`。')
        _nh_node(root, 'RenameIncident', typ='issue', folder='Issues', resp=None,
                 extra='pitfall_when:\n  - content:RENAME_REAL_TOUCH', body='真正修改的事故。')
        _nh_commit(root, 'base'); base = _nh_git(root, 'rev-parse', 'HEAD').stdout.strip()
        (root / new).parent.mkdir(parents=True, exist_ok=True)
        _nh_git(root, 'mv', old, new); (root / new).chmod(0o644)
        _nh_commit(root, 'rename'); head = _nh_git(root, 'rev-parse', 'HEAD').stdout.strip()
        detected = _nh_git(root, 'diff', '--name-status', '-M', base, head).stdout
        check('改名控制確實被 Git 判成 R 且終點不可執行', detected.startswith('R')
              and not ((root / new).stat().st_mode & 0o111), detected)
        r = subprocess.run([sys.executable, GRAPHCTL, 'impact', '--diff', base + '..' + head,
                            '--repo', str(root), '--json'], capture_output=True, text=True)
        check('跨簿記改名真 CLI 成功', r.returncode == 0, r.stderr)
        data = json.loads(r.stdout)
        check('跨簿記改名保留舊程式種子而排除新附件', data['files'] == [old], str(data['files']))
        pins = {x['node'] for x in data['results'] if x.get('pinned')}
        check('跨簿記改名舊家與事故仍必推', {'Systems/Renamed.md', 'Issues/RenameIncident.md'} <= pins, str(pins))
        files = dict(m._review_role_changed_files(root, base, head))
        check('角色輸入保留被附件排除遮住的舊程式刪除', files.get(old) == base and new not in files, str(files))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_review_role_bookkeeping_rename_uncertainty():
    """固定帳檔／未知首行終點都不能吞掉舊角色；已確認程式仍只算新側。"""
    import shutil
    m = _load_lumos_inproc()
    for label, new, content, expected_old, expected_new in [
            ('fixed', 'governance/anchor-baseline.json', 'x = 1\n', True, False),
            ('unknown', 'governance/review-reports/case/report',
             'x = 1\n#' + 'x' * m._CODELOOP_BOOKKEEPING_HEAD_CAP, True, True),
            ('known-code', 'governance/review-reports/case/tool.py', 'x = 1\n', False, True)]:
        root = _nh_repo(); old = 'src/tool.py'
        try:
            _nh_file(root, old, content); _nh_commit(root, 'base')
            base = _nh_git(root, 'rev-parse', 'HEAD').stdout.strip()
            (root / new).parent.mkdir(parents=True, exist_ok=True)
            moved = _nh_git(root, 'mv', old, new)
            check('改名控制前置移動成功 ' + label, moved.returncode == 0, moved.stderr)
            _nh_commit(root, 'rename'); head = _nh_git(root, 'rev-parse', 'HEAD').stdout.strip()
            status = _nh_git(root, 'diff', '--name-status', '-M', base, head).stdout
            check('改名控制確實是 R100 ' + label, status.startswith('R100'), status)
            selected = dict(m._review_role_changed_files(root, base, head))
            check('簿記改名正確保留舊側 ' + label,
                  (selected.get(old) == base) == expected_old, str(selected))
            check('簿記改名正確處理新側 ' + label,
                  (selected.get(new) == head) == expected_new, str(selected))
            roles = m._review_roles(root, base, head, budget=30)
            check('簿記改名後端角色仍只計一次 ' + label,
                  roles is not None and roles['counts']['backend'] == 1, str(roles))
            if label == 'unknown':
                modes = m._impact_diff_modes(root, [old, new], base, head)
                check('超限首行仍明確是未知而非確認腳本', modes[new][1] is None, str(modes))
                expired = dict(m._review_role_changed_files(root, base, head, deadline=-1))
                check('截止期耗盡也保留舊程式', expired.get(old) == base, str(expired))
        finally:
            shutil.rmtree(root, ignore_errors=True)


def t_impact_diff_nonutf8_json():
    """用真 Git index/blob 建非 UTF-8 路徑；機器輸出須可解碼並還原精確位元組。"""
    import json, shutil, os
    root = _nh_repo()
    raw_path = b'governance/review-reports/case/nonutf8-\xff.py'
    try:
        _nh_file(root, 'src/anchor.py')
        _nh_node(root, 'ByteIncident', typ='issue', folder='Issues', resp=None,
                 extra='pitfall_when:\n  - content:BYTE_PATH_TOUCH', body='真正修改的事故。')
        _nh_commit(root, 'base')
        oid = subprocess.check_output(['git', '-C', str(root), 'hash-object', '-w', '--stdin'],
                                      input=b'BYTE_PATH_TOUCH = 1\n').strip()
        indexed = subprocess.run([b'git', b'-C', os.fsencode(root), b'update-index', b'--add',
                                  b'--cacheinfo', b'100644,' + oid + b',' + raw_path], capture_output=True)
        committed = _nh_git(root, 'commit', '-qm', 'byte-path', '--no-verify')
        listed = subprocess.check_output(['git', '-C', str(root), 'diff', '--name-only', '-z', 'HEAD~1..HEAD'])
        check('非 UTF8 路徑真 Git 前置成立', indexed.returncode == 0 and committed.returncode == 0
              and raw_path + b'\0' in listed, repr(listed))
        for strict in (False, True):
            env = dict(os.environ)
            if strict:
                env['PYTHONIOENCODING'] = 'utf-8:strict'
            run = subprocess.run([sys.executable, GRAPHCTL, 'impact', '--diff', 'HEAD~1..HEAD',
                                  '--repo', str(root), '--json'], capture_output=True, env=env)
            parsed, error = None, ''
            try:
                parsed = json.loads(run.stdout)
            except (ValueError, UnicodeError) as exc:
                error = str(exc)
            check('非 UTF8 JSON 可讀 ' + str(strict), run.returncode == 0 and parsed is not None,
                  run.stderr.decode('utf-8', 'replace') + error)
            check('非 UTF8 JSON 路徑位元組可逆 ' + str(strict), parsed is not None
                  and [os.fsencode(path) for path in parsed['files']] == [raw_path], repr(parsed))
            check('非 UTF8 真事故仍命中 ' + str(strict), parsed is not None and any(
                  item['node'] == 'Issues/ByteIncident.md' and item.get('pinned')
                  for item in parsed['results']), repr(parsed))
        human = subprocess.run([sys.executable, GRAPHCTL, 'impact', '--diff', 'HEAD~1..HEAD',
                                '--repo', str(root)], capture_output=True,
                               env=dict(os.environ, PYTHONIOENCODING='utf-8:strict'))
        check('非 UTF8 人讀入口可安全呈現', human.returncode == 0,
              human.stderr.decode('utf-8', 'replace'))
        sync = subprocess.run([sys.executable, GRAPHCTL, 'impact', '--diff', 'HEAD~1..HEAD',
                               '--repo', str(root), '--sync-only'], capture_output=True,
                              env=dict(os.environ, PYTHONIOENCODING='utf-8:strict'))
        check('非 UTF8 同步呈現入口可安全呈現', sync.returncode == 0,
              sync.stderr.decode('utf-8', 'replace'))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_impact_diff_head_batch_total_cap():
    """多支各自小於單檔上限的首行物件，也不能無限制讀進整批內容。"""
    from unittest.mock import patch
    m = _load_lumos(); cap = m._CODELOOP_BOOKKEEPING_HEAD_CAP
    paths = ['governance/review-reports/case/plain' + str(i) for i in range(4)]
    raw = b''.join((f':100644 100644 {"a" * 40} {str(i + 1) * 40} M\0' + path + '\0').encode()
                   for i, path in enumerate(paths))
    reads = []
    def read(root, specs, timeout=60, pre=(), env=None):
        reads.append(list(specs)); return [b'ordinary\n'] * len(specs)
    with patch.object(m, '_nodehome_git', lambda *a, **kw: raw), \
            patch.object(m, '_nodehome_cat_sizes', lambda root, specs, timeout, pre=(), env=None: [cap // 2] * len(specs)), \
            patch.object(m, '_nodehome_cat_blobs', read):
        modes = m._impact_diff_modes(Path('/tmp'), paths, 'base', 'head')
        check('新分類讀取整批宣告大小不超過既有上限', sum(len(x) for x in reads) * (cap // 2) <= cap, str(reads))
        check('超出整批上限的未知項仍保守保留', any(m._impact_diff_seed_ok(path, *modes[path]) for path in paths), str(modes))
        reads.clear()
        with patch.object(m, '_ROLE_READ_CAP', 2), \
                patch.object(m, '_nodehome_cat_sizes', lambda root, specs, timeout, pre=(), env=None: [1] * len(specs)):
            modes = m._impact_diff_modes(Path('/tmp'), paths, 'base', 'head')
        check('極小物件也受既有讀取數上限約束', sum(len(x) for x in reads) <= 2, str(reads))
        check('超過讀取數上限也保守保留', any(m._impact_diff_seed_ok(path, *modes[path]) for path in paths), str(modes))
        reads.clear()
        old = m._nodehome_cat_blobs_capped(Path('/tmp'), ['x'] * 4, cap)
        check('既有未指定整批上限的消費者語意保持', len(old) == 4 and len(reads[0]) == 4, str(reads))


def t_review_role_bookkeeping_remaining_budget():
    """新增簿記分類不能另開固定逾時；小幅正預算耗完須停止首行並明示超時。"""
    import time as _t
    from unittest.mock import patch
    from types import SimpleNamespace
    m = _load_lumos(); clock, raw_timeouts, heads = [10.0], [], []
    path = 'governance/review-reports/case/plain'
    raw = (f':100644 100644 {"a" * 40} {"b" * 40} M\0' + path + '\0').encode()
    def git(*args, **kw):
        if '--raw' in args:
            raw_timeouts.append(kw.get('timeout', 20)); clock[0] += 0.2
            return SimpleNamespace(returncode=0, stdout=raw)
        return SimpleNamespace(returncode=0, stdout='M\0' + path + '\0')
    def read_heads(*args, **kw):
        heads.append(kw); return [b'ordinary\n']
    with patch.object(_t, 'monotonic', lambda: clock[0]), \
            patch.object(m, '_json_at_ref', lambda *a, **_k: {}), \
            patch.object(m, '_vendored_skip', lambda *a, **_k: set()), \
            patch.object(m, '_lens_git', git), \
            patch.object(m, '_nodehome_cat_blobs_capped', read_heads):
        res = m._review_roles(Path('/tmp'), 'base', 'head', budget=0.1)
    check('簿記 raw 查詢承接剩餘角色預算', bool(raw_timeouts) and 0 < raw_timeouts[0] <= 0.100001, str(raw_timeouts))
    check('分類預算耗盡不再讀首行', not heads, str(heads))
    check('沒有內容候選也誠實回超時', isinstance(res, dict) and res['timed_out'], str(res))


def t_impact_diff_bookkeeping_code_controls():
    """簿記裡的程式仍是程式：副檔名、可執行、無副檔名、刪檔與凍結模式。"""
    import json, shutil
    lm = _load_lumos_inproc()
    root = _nh_repo()
    paths = ['governance/review-reports/case/tool.py',
             'governance/code-loop/case/run.sh',
             'governance/replay/case/run.txt',
             'governance/note-verdicts/case/run',
             'governance/reread-verdicts/case/program.patch',
             'governance/review-reports/case/program.md',
             'governance/code-loop/case/program.json',
             'governance/replay/case/program.jsonl']
    deleted = 'governance/replay/case/deleted.txt'
    archive = 'governance/review-reports/case/report.patch'
    try:
        _nh_file(root, 'src/anchor.py', 'anchor = 1\n')
        for i, path in enumerate(paths + [deleted]):
            _nh_node(root, 'Code' + str(i), about=[path], body='實作在 `' + path + '`。')
        _nh_file(root, deleted, '#!/bin/sh\necho deleted-program\n')
        (root / deleted).chmod(0o755)
        _nh_commit(root, 'base')
        base = _nh_git(root, 'rev-parse', 'HEAD').stdout.strip()
        for i, path in enumerate(paths):
            _nh_file(root, path, 'value = 1\n' if path.endswith('.py') else '#!/bin/sh\necho code-' + str(i) + '\n')
            if path.endswith(('.txt', '.patch', '.md', '.json', '.jsonl')):
                (root / path).chmod(0o755)
        _nh_file(root, archive, '+ARCHIVED_ONLY\n')
        _nh_git(root, 'rm', '-q', deleted)
        _nh_commit(root, 'code inside bookkeeping')
        head = _nh_git(root, 'rev-parse', 'HEAD').stdout.strip()
        check('文字副檔名的程式確實可執行', subprocess.run([str(root / paths[2])], capture_output=True).returncode == 0)
        check('patch 副檔名的程式確實可執行', subprocess.run([str(root / paths[4])], capture_output=True).returncode == 0)
        for path in paths[5:]:
            check('文件副檔名也確實執行程式 ' + path, subprocess.run([str(root / path)], capture_output=True).returncode == 0)
        def impact(span):
            r = subprocess.run([sys.executable, GRAPHCTL, 'impact', '--diff', span,
                                '--repo', str(root), '--json'], capture_output=True, text=True)
            check('程式例外的 impact 真入口成功', r.returncode == 0, r.stderr)
            return json.loads(r.stdout)
        (root / archive).chmod(0o755)
        data = impact(base + '..' + head)
        check('凍結差異保留所有程式及已刪可執行檔', set(data['files']) == set(paths + [deleted]), str(data['files']))
        pins = {x['node'] for x in data['results'] if x.get('pinned')}
        for i in range(len(paths) + 1):
            check('簿記內程式的家仍必推' + str(i), 'Systems/Code' + str(i) + '.md' in pins, str(pins))
        check('工作目錄的 mode 不污染凍結附件判定', archive not in data['files'], str(data['files']))
        roles = lm._review_role_changed_files(root, base, head)
        check('角色清單保留簿記內程式', roles is not None and set(p for p, _ref in roles) == set(paths + [deleted]), str(roles))
        check('角色清單的已刪檔仍讀起點', roles is not None and (deleted, base) in roles, str(roles))
        (root / archive).chmod(0o644)
        _nh_file(root, paths[2], '#!/bin/sh\necho changed-index-program\n')
        (root / paths[2]).chmod(0o755)
        _nh_git(root, 'add', paths[2])
        (root / paths[2]).chmod(0o644)
        staged = impact('staged')
        check('staged 讀索引程式模式而非工作目錄', staged['files'] == [paths[2]], str(staged['files']))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def t_impact_diff():
    """impact --diff(code-loop 橋接):聚合整段 diff 的 ranked impact 成受影響功能面 manifest。"""
    import subprocess as sp, json, shutil
    root = Path(tempfile.mkdtemp(prefix="gctl-impd-"))
    def g(*a):
        sp.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("init", "-q"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    v = root / "docs" / "z-knowledge"
    (v / "Systems").mkdir(parents=True); (v / "Issues").mkdir(); (v / "MOC").mkdir()
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    (v / "Systems" / "SvcCore.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 不可空寫 [test:X]\n---\n"
        "# SvcCore\n實作在 `src/svc.py`。\n", encoding="utf-8")
    (v / "Systems" / "Helper.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:普通\n---\n# Helper\n`src/svc.py` 的輔助。\n",
        encoding="utf-8")
    (v / "Issues" / "SQL注入踩雷.md").write_text(
        "---\ntype: issue\nstatus: open\npitfall_when:\n  - \"content:SELECT.*FROM\"\n"
        "summary: |-\n  FLAG:TECHNICAL\n---\n# SQL 注入\n拼字串 SQL 的坑。\n", encoding="utf-8")
    (v / "Systems" / "OldSvc.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 舊介面不可斷 [test:Y]\n---\n"
        "# OldSvc\n實作在 `src/old.py`。\n", encoding="utf-8")
    (root / "src").mkdir()
    (root / "src" / "svc.py").write_text("def save(x):\n    pass\n", encoding="utf-8")
    (root / "src" / "old.py").write_text("legacy = True\n", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "init")
    # 第二筆 commit:svc.py 引入 SQL(觸發事故 trigger)+ 新增無圖譜引用的 other.py + 動圖譜節點(排除)
    # + 刪除被合約節點引用的 old.py(種子必須保留)+ governance 資料 json 與 README(必須排除)
    (root / "src" / "svc.py").write_text(
        "def save(x):\n    q = 'SELECT id FROM t'\n    return q\n", encoding="utf-8")
    (root / "src" / "other.py").write_text("pass\n", encoding="utf-8")
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n改一下\n", encoding="utf-8")
    g("rm", "-q", "src/old.py")
    (root / "src" / "服務.py").write_text("cjk = True\n", encoding="utf-8")
    (v / "Systems" / "服務核心.md").write_text("---\ntype: system\nstatus: done\nsummary: |-\n  KEY:x\n---\n# 服務核心\n", encoding="utf-8")
    (root / "governance" / "eval").mkdir(parents=True)
    (root / "governance" / "eval" / "data.json").write_text('{"x": 1}', encoding="utf-8")
    (root / "README.md").write_text("# readme\n", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "change")
    def lum(*a, stdin=None):
        return sp.run([sys.executable, GRAPHCTL, *a], capture_output=True, text=True,
                      cwd=root, input=stdin)
    r = lum("impact", "--diff", "HEAD~1..HEAD", "--json")
    check("impact --diff rc0", r.returncode == 0, r.stderr[:200])
    d = json.loads(r.stdout.strip().splitlines()[-1])
    check("diff manifest 有 results/meta/files", set(d) >= {"results", "meta", "files"}, str(d)[:150])
    check("diff seed 含 code 檔", "src/svc.py" in d["files"] and "src/other.py" in d["files"], str(d["files"]))
    check("diff seed 排除圖譜節點", not any(f.startswith("docs/") for f in d["files"]), str(d["files"]))
    check("diff seed 保留已刪檔(合約反查)", "src/old.py" in d["files"], str(d["files"]))
    check("diff seed 排除 governance 資料 json 與 md",
          "governance/eval/data.json" not in d["files"] and "README.md" not in d["files"], str(d["files"]))
    check("已刪檔的合約節點進固定席(OldSvc)", any("OldSvc" in x["node"] for x in d["results"] if x.get("pinned")),
          str([x["node"] for x in d["results"]]))
    check("CJK 檔名:code 檔進種子(quotePath 修)", "src/服務.py" in d["files"], str(d["files"]))
    check("CJK 檔名:無引號跳脫垃圾路徑(quotePath 生效)",
          not any(f2.startswith('"') or "\\" in f2 for f2 in d["files"]), str(d["files"]))
    check("CJK 檔名:圖譜節點原始路徑被濾掉",
          "docs/z-knowledge/Systems/服務核心.md" not in d["files"], str(d["files"]))
    pinned = [x for x in d["results"] if x.get("pinned")]
    check("合約節點固定席(SvcCore)", any("SvcCore" in x["node"] for x in pinned), str(pinned)[:200])
    check("事故被磁碟現況觸發(SQL)", any("SQL" in x["node"] for x in pinned), str(pinned)[:200])
    check("非固定含 Helper 且帶來源檔", any("Helper" in x["node"] and x.get("files")
          for x in d["results"] if not x.get("pinned")), str(d["results"])[:300])
    # 落成核對(sync-check):SvcCore 受影響但 commit2 沒動它 → 列未同步(pinned 標必看);MOC 動過 → touched
    r = lum("impact", "--diff", "HEAD~1..HEAD", "--sync-check", "--json")
    ds = json.loads(r.stdout.strip().splitlines()[-1])
    check("sync-check: 有 sync 段", "sync" in ds, str(ds)[:120])
    check("sync-check: 動過的節點含 MOC", "MOC/i.md" in ds["sync"]["touched_nodes"], str(ds["sync"]["touched_nodes"]))
    miss = {m["node"]: m for m in ds["sync"]["missing"]}
    check("sync-check: SvcCore 受影響未同步且標必看", "Systems/SvcCore.md" in miss and miss["Systems/SvcCore.md"]["pinned"], str(miss.keys()))
    # 動過 SvcCore 後 → 不再列未同步
    (v / "Systems" / "SvcCore.md").write_text(
        "---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ 不可空寫 [test:X]\n---\n# SvcCore\n實作在 `src/svc.py`。同步註記。\n", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "sync node")
    r = lum("impact", "--diff", "HEAD~2..HEAD", "--sync-check", "--json")
    ds2 = json.loads(r.stdout.strip().splitlines()[-1])
    miss2 = {m["node"] for m in ds2["sync"]["missing"]}
    check("sync-check: 同步後 SvcCore 不再列缺", "Systems/SvcCore.md" not in miss2, str(miss2))
    # 人讀模式
    r = lum("impact", "--diff", "HEAD~2..HEAD")
    check("diff 人讀含標頭", "受影響功能面" in r.stdout, r.stdout[:150])
    r = lum("impact", "--diff", "HEAD~2..HEAD", "--sync-check")
    check("sync-check 人讀含落成核對段", "落成核對" in r.stdout, r.stdout[-300:])
    # 參數守衛:--file 與 --diff 都缺 → rc2
    r = lum("impact")
    check("impact 無 --file/--diff rc2", r.returncode == 2, str(r.returncode))
    shutil.rmtree(root, ignore_errors=True)


def t_check_j_regen():
    # Check J(regen 重生來源守衛):M1 from-scratch守衛;測試逐格對齊 spec v4 測試策略
    import shutil
    v = mkvault()
    tok = v.name  # 標準 mkvault 是 standalone vault → repo_root = v.parent,[src:] 用 v.name/ 前綴
    # --- set regen 白名單迴歸(r3 B#4) ---
    write(v, "Systems/R0.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:某關鍵 [src:%s/Systems/R0.md]" % tok)
    run(v, "set", "Systems/R0", "regen", "from-scratch/2026-07-16", expect_rc=0)
    r = run(v, "lint", "Systems/R0")
    check("J: set regen rc0 + 全標記節點 lint rc0", r.returncode == 0, r.stdout)
    # --- 非 regen 節點不受 J 影響(無 J-a 訊息) ---
    write(v, "Systems/NR.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:★INVARIANT★ 舊合約 [test:G] [audit:s/2026-07-01]")
    r = run(v, "lint", "Systems/NR")
    check("J: 非 regen 節點無 J-a 要求", r.returncode == 0 and "J-a" not in r.stdout, r.stdout)
    # --- J-a:regen ★INVARIANT★ 無 [src:]/[git:] → 擋;有 [src:] → 過 ---
    write(v, "Systems/Ja.md", "regen: from-scratch/2026-07-16\ntype: system\nstatus: doing\n"
          "summary: |-\n  KEY:★INVARIANT★ 重生合約 [test:G] [audit:s/2026-07-01]")
    r = run(v, "lint", "Systems/Ja")
    check("J-a: regen ★INVARIANT★ 無意圖證據 → rc1", r.returncode == 1 and "J-a 拒絕發明合約" in r.stdout, r.stdout)
    write(v, "Systems/Ja2.md", "regen: from-scratch/2026-07-16\ntype: system\nstatus: doing\n"
          "summary: |-\n  KEY:★INVARIANT★ 重生合約 [test:G] [audit:s/2026-07-01] [src:%s/Systems/R0.md]" % tok)
    r = run(v, "lint", "Systems/Ja2")
    check("J-a: 有 [src:] → rc0", r.returncode == 0, r.stdout)
    # --- J-b:DECISION 四態(有證據/推測/佚失/裸→擋) ---
    fm = "regen: from-scratch/2026-07-16\ntype: system\nstatus: doing\nsummary: |-\n  %s"
    write(v, "Systems/Jb1.md", fm % ("DECISION:選 A 因效能 [src:%s/Systems/R0.md]" % tok))
    write(v, "Systems/Jb2.md", fm % "DECISION:推測: 大概因效能選 A")
    write(v, "Systems/Jb3.md", fm % "DECISION:佚失: 選 A 原因已不可考")
    write(v, "Systems/Jb4.md", fm % "DECISION:選 A 因效能(重建無據)")
    for rel_, expect_rc, name in (("Jb1", 0, "有證據"), ("Jb2", 0, "推測標"), ("Jb3", 0, "佚失標"), ("Jb4", 1, "裸→擋")):
        r = run(v, "lint", f"Systems/{rel_}")
        check(f"J-b: DECISION {name} rc{expect_rc}", r.returncode == expect_rc, r.stdout)
    # --- J-c:[src:] substring gate(dangling/越界/合法/假頂層目錄——top_dirs 靜默放行迴歸) ---
    write(v, "Systems/Jc1.md", fm % "KEY:引用 [src:no_such_dir_xyz/x.py]")
    r = run(v, "lint", "Systems/Jc1")
    check("J-c: 假頂層目錄 → rc1(不因 top_dirs 靜默放行)", r.returncode == 1 and "dangling" in r.stdout, r.stdout)
    write(v, "Systems/Jc2.md", fm % ("KEY:引用 [src:%s/Systems/R0.md:999]" % tok))
    r = run(v, "lint", "Systems/Jc2")
    check("J-c: 行號越界 → rc1", r.returncode == 1 and "行號越界" in r.stdout, r.stdout)
    write(v, "Systems/Jc3.md", fm % ("KEY:引用 [src:%s/Systems/R0.md:1]" % tok))
    r = run(v, "lint", "Systems/Jc3")
    check("J-c: 合法路徑+行號 → rc0", r.returncode == 0, r.stdout)
    # --- J-c token 消毒(code-review blocker 迴歸):空/絕對路徑/traversal 皆擋 ---
    write(v, "Systems/Jc4.md", fm % "KEY:偽證據 [src: ] 空白充數")
    r = run(v, "lint", "Systems/Jc4")
    check("J-c: [src: ] 空 token → rc1(不因 join repo_root 自身判 ok)", r.returncode == 1 and "dangling" in r.stdout, r.stdout)
    write(v, "Systems/Jc5.md", fm % "KEY:偽證據 [src:/etc/passwd]")
    r = run(v, "lint", "Systems/Jc5")
    check("J-c: 絕對路徑 → rc1(pathlib join 丟左值不放行)", r.returncode == 1 and "dangling" in r.stdout, r.stdout)
    write(v, "Systems/Jc6.md", fm % "KEY:偽證據 [src:../../../../etc/passwd]")
    r = run(v, "lint", "Systems/Jc6")
    check("J-c: .. traversal → rc1", r.returncode == 1 and "dangling" in r.stdout, r.stdout)
    # --- raw 行四組合(推測/佚失 × INVARIANT/IRREVERSIBLE)→ rc1 專屬訊息;INVARIANT 組合恰一則 ---
    combos = [("Jr1", "KEY:推測:★INVARIANT★ 不確定的合約"), ("Jr2", "KEY:佚失:★INVARIANT★ 據已失的合約"),
              ("Jr3", "KEY:推測:★IRREVERSIBLE★ 不確定的不可逆"), ("Jr4", "DECISION:佚失:★IRREVERSIBLE★ 佚失不可逆")]
    for rel_, line_ in combos:
        write(v, f"Systems/{rel_}.md", fm % line_)
        r = run(v, "lint", f"Systems/{rel_}")
        check(f"J raw 行: {line_[:14]}… → rc1 專屬訊息", r.returncode == 1 and "不得承載" in r.stdout, r.stdout)
    r = run(v, "lint", "Systems/Jr1")
    check("J 消歧: INVARIANT 組合恰一則(無 generic 位置錯誤)",
          "不得承載" in r.stdout and "必須是 KEY 行前綴" not in r.stdout, r.stdout)
    # --- 非 regen 節點 KEY:推測:★INVARIANT★ → generic 兜底保留 ---
    write(v, "Systems/NRr.md", "type: system\nstatus: doing\nsummary: |-\n  KEY:推測:★INVARIANT★ 偷渡")
    r = run(v, "lint", "Systems/NRr")
    check("J 消歧: 非 regen 節點 generic 兜底保留", r.returncode == 1 and "必須是 KEY 行前綴" in r.stdout, r.stdout)
    # --- J-d:無標記 KEY 行 → warning 顯示但 rc0(兩入口皆非阻擋) ---
    write(v, "Systems/Jd.md", fm % "KEY:一條沒標 tier 的觀察")
    r = run(v, "lint", "Systems/Jd")
    check("J-d: 無標記 KEY 行提醒不擋 rc0", r.returncode == 0 and "J-d 提醒" in r.stdout, r.stdout)
    # --- INV_TAG_RE 擴充:contracts 顯示乾淨(不含 [src:) ---
    r = run(v, "contracts", "Systems/Ja2")
    check("INV_TAG_RE: contracts 顯示剝掉 [src:]", "[src:" not in r.stdout, r.stdout)
    # --- doctor 入口:errs 計 issues(--ci rc1);J-d 走 warn_soft 不計 ---
    r = run(v, "doctor", "--ci")
    check("J doctor: regen 違規 → --ci rc1", r.returncode == 1 and "regen 重生來源守衛" in r.stdout, r.stdout[-800:])
    for rel_ in ("Ja", "Jb4", "Jc1", "Jc2", "Jc4", "Jc5", "Jc6", "Jr1", "Jr2", "Jr3", "Jr4", "NRr"):
        (v / "Systems" / f"{rel_}.md").unlink()
    r = run(v, "doctor", "--ci")
    check("J doctor: 全合規後 rc0 + J-d warn_soft 不計 issues",
          r.returncode == 0 and "0 issues" in r.stdout, r.stdout[-800:])
    shutil.rmtree(v, ignore_errors=True)


def t_check_j_git():
    # Check J 的 [git:sha] Tier B 驗證:真 sha 過/假 sha 擋/shallow 降 warn 不擋
    import shutil
    import subprocess as sp
    base = Path(tempfile.mkdtemp(prefix="gctl-jgit-"))
    def _git(cwd, *args):
        return sp.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    try:
        # origin:兩個 commit 的真 git repo
        origin = base / "origin"; origin.mkdir()
        _git(origin, "init", "-q"); _git(origin, "config", "user.email", "t@t"); _git(origin, "config", "user.name", "t")
        (origin / "a.txt").write_text("one\n"); _git(origin, "add", "."); _git(origin, "commit", "-qm", "c1")
        sha1 = _git(origin, "rev-parse", "HEAD").stdout.strip()
        (origin / "b.txt").write_text("two\n"); _git(origin, "add", "."); _git(origin, "commit", "-qm", "c2")
        # vault 掛在 origin/docs/k-knowledge → _repo_root_from_env 解析到 origin
        vault = origin / "docs" / "k-knowledge"
        for sub in ("Systems", "Verification", "Projects", "MOC"):
            (vault / sub).mkdir(parents=True)
        fm = "regen: from-scratch/2026-07-16\ntype: system\nstatus: doing\nsummary: |-\n  %s"
        write(vault, "Systems/G1.md", fm % f"KEY:改法源自 [git:{sha1}]")
        r = run(vault, "lint", "Systems/G1")
        check("J-c git: 真 sha → rc0", r.returncode == 0, r.stdout)
        write(vault, "Systems/G2.md", fm % "KEY:改法源自 [git:deadbeefdeadbeefdeadbeefdeadbeefdeadbeef]")
        r = run(vault, "lint", "Systems/G2")
        check("J-c git: 假 sha(full clone) → rc1 dangling", r.returncode == 1 and "dangling" in r.stdout, r.stdout)
        # shallow clone:只有 c2,sha1 缺 → warn 不擋 + 顯性標示
        shallow = base / "shallow"
        sp.run(["git", "clone", "--no-local", "--depth=1", "-q", f"file://{origin}", str(shallow)],
               capture_output=True, text=True)
        if (shallow / ".git").exists():
            svault = shallow / "docs" / "k-knowledge"
            for sub in ("Systems", "Verification", "Projects", "MOC"):
                (svault / sub).mkdir(parents=True, exist_ok=True)
            write(svault, "Systems/S1.md", fm % f"KEY:改法源自 [git:{sha1}]")
            r = run(svault, "lint", "Systems/S1")
            check("J-c git: shallow 缺物件 → rc0 warn 顯性標示",
                  r.returncode == 0 and "Tier B 驗證跳過" in r.stdout, r.stdout)
        else:
            check("J-c git: shallow clone 建立失敗(環境不支援 --no-local --depth,跳過此格)", False, "shallow clone failed")
    finally:
        shutil.rmtree(base, ignore_errors=True)


def t_m2_cluster_gate():
    """M2 risk-cluster 三態帳:record 解析/有效輪謂詞/定錨/混用/fold/gate 兩條合取/advisory/ledger。
    spec: Projects/design-loop提效_計劃 v4(golden: governance/golden/dloop-m2-cluster)。"""
    import subprocess as _sp

    def _mkvault(d):
        v = Path(d) / "docs" / "y-knowledge"
        (v / "MOC").mkdir(parents=True)
        (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")

    def _rec(d, *extra):
        return _sp.run([sys.executable, GRAPHCTL, "canary", "record", *extra],
                       cwd=str(Path(d)), capture_output=True, text=True)

    def _st(d, loop="CL", *extra):
        return _sp.run([sys.executable, GRAPHCTL, "loop", "status", loop, "--panel", *extra],
                       cwd=str(Path(d)), capture_output=True, text=True)

    # ── record 解析(寫側) ──
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "a=resolved,b=disputed-major")
        check("M2 rec: 合法三態 rc0", r.returncode == 0, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "x=weird")
        check("M2 rec: 壞狀態 rc2", r.returncode == 2 and "白名單" in r.stderr, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "a b=resolved")
        check("M2 rec: 名含空白 rc2", r.returncode == 2, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "a=resolved,a=resolved")
        check("M2 rec: 同輪重名 rc2", r.returncode == 2 and "重複" in r.stderr, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "a=resolved,")
        check("M2 rec: 尾逗號空段過濾 rc0", r.returncode == 0, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", ",")
        check("M2 rec: 全逗號空列表 rc2", r.returncode == 2 and "無有效內容" in r.stderr, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "")
        check("M2 rec: 空字串 rc2(帶旗標即須內容)", r.returncode == 2, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "abc")
        check("M2 rec: 段缺 = rc2 非崩潰", r.returncode == 2 and "Traceback" not in r.stderr, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "a=accepted-minor")
        check("M2 rec: accepted-minor 缺理由 rc2", r.returncode == 2 and "理由" in r.stderr, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "a=accepted-minor:字太小可接受")
        check("M2 rec: accepted-minor:理由 rc0", r.returncode == 0, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "a=resolved:偷渡後綴")
        check("M2 rec: resolved 夾帶冒號後綴 rc2(三態精確相等)", r.returncode == 2 and "後綴" in r.stderr, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "a=disputed-major:foo")
        check("M2 rec: disputed-major 夾帶後綴 rc2", r.returncode == 2, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", 'a"b=resolved')
        check("M2 rec: 名含引號 rc2(kebab slug)", r.returncode == 2, r.stderr)
        r = _rec(d, "caught", "--loop", "CL", "--round", "r1", "--clusters", "AB=resolved")
        check("M2 rec: 名非小寫 kebab rc2", r.returncode == 2, r.stderr)

    def _round(d, rid, kinds, clusters_on=None, clusters=None, loop="CL"):
        # kinds: list like ["caught","caught","missed"];clusters_on=index of record carrying --clusters
        for i, k in enumerate(kinds):
            extra = ["--token", f"{rid}T{i}"]
            if clusters_on is not None and i == clusters_on:
                extra += ["--clusters", clusters]
            _rec(d, k, "--loop", loop, "--round", rid, "--severity", "clean", *extra)

    # ── gate:定錨+兩條合取+K=1(首個有效輪 accepted-minor 首現可收斂) ──
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=resolved,b=accepted-minor:小字可忍")
        r = _st(d)
        check("M2 gate: 首個有效輪 resolved+accepted-minor → PASS(K=1)",
              r.returncode == 0 and "PASS" in r.stdout, f"rc={r.returncode}\n{r.stdout}{r.stderr}")
        check("M2 ledger: accepted-minor 理由顯示", "小字可忍" in r.stdout, r.stdout)
        check("M2 advisory: 無 counts 不 fail-closed", "僅供參考" in r.stdout, r.stdout)
        check("M2 advisory: 新生 cluster 計數+名單格式", "新生 cluster: 2 個" in r.stdout and "a,b" in r.stdout, r.stdout)

    # disputed-major 擋
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=disputed-major")
        r = _st(d)
        check("M2 gate: disputed-major → FAIL rc1", r.returncode == 1 and "disputed-major" in r.stdout, r.stdout)

    # fold:disputed→resolved 放行;resolved→disputed 回鎖
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=disputed-major")
        _round(d, "r2", ["caught", "caught"], 1, "a=resolved")
        r = _st(d)
        check("M2 fold: disputed→resolved 放行", r.returncode == 0, f"rc={r.returncode}\n{r.stdout}")
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=resolved")
        _round(d, "r2", ["caught", "caught"], 1, "a=disputed-major")
        r = _st(d)
        check("M2 fold: resolved→disputed 回鎖", r.returncode == 1, r.stdout)

    # 有效輪謂詞:2caught+1missed 輪的 clusters 不採(掛 caught 記錄上也不採)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=disputed-major")
        _round(d, "r2", ["caught", "caught", "missed"], 0, "a=resolved")  # 無效輪試洗白
        r = _st(d)
        check("M2 謂詞: 無效輪(2c+1m)resolved 不得清 disputed-major",
              r.returncode == 1 and "disputed-major" in r.stdout, r.stdout)
        check("M2 警告區: 無效輪 clusters 已忽略列帳", "已忽略" in r.stdout, r.stdout)
    # 孤席輪:1caught+0missed 也是無效輪(謂詞 caught≥2;殺 MUT1)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=disputed-major")
        _round(d, "r2", ["caught"], 0, "a=resolved")   # 孤席輪試洗白
        r = _st(d)
        check("M2 謂詞: 孤席輪(1c)resolved 不得清 disputed-major",
              r.returncode == 1 and "disputed-major" in r.stdout, f"rc={r.returncode}\n{r.stdout}")
    # 未知 kind 盲區:2caught+1未知 → 輪無效(謂詞補全)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=disputed-major")
        import json as _j
        log = Path(d) / "docs" / ".canary-log.jsonl"
        rows = [_j.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
        rows.append({"ts": rows[-1]["ts"], "kind": "caught", "auditor": "", "token": "X1",
                     "note": "", "loop": "CL", "round": "r2", "severity": "clean"})
        rows.append({"ts": rows[-1]["ts"], "kind": "caught", "auditor": "", "token": "X2",
                     "note": "", "loop": "CL", "round": "r2", "severity": "clean",
                     "clusters": {"a": "resolved"}})
        rows.append({"ts": rows[-1]["ts"], "kind": "wat", "auditor": "", "token": "X3",
                     "note": "", "loop": "CL", "round": "r2"})
        log.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
        r = _st(d)
        check("M2 謂詞: 2caught+1未知kind=無效輪(盲區補全)",
              r.returncode == 1 and "disputed-major" in r.stdout, f"rc={r.returncode}\n{r.stdout}")

    # 定錨:首輪全 missed 不定錨,第一個有效輪才定錨(cluster 模式成立)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["missed", "missed"])          # 無效首輪,無 clusters
        _round(d, "r2", ["caught", "caught"], 1, "a=resolved")
        r = _st(d)
        check("M2 定錨: 首輪全 missed 不鎖死,r2 有效輪定錨 cluster → PASS",
              r.returncode == 0, f"rc={r.returncode}\n{r.stdout}{r.stderr}")

    # 混用:定錨無-cluster 後續有效輪帶 → rc2 分因指路
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"])           # 有效輪,無 clusters → 定錨無-cluster
        _round(d, "r2", ["caught", "caught"], 1, "a=resolved")
        r = _st(d)
        check("M2 混用: 定錨無-cluster 後續帶 → rc2+指路開新 loop",
              r.returncode == 2 and "開新的審查編號" in r.stderr, f"rc={r.returncode}\n{r.stderr}")
    # 混用:定錨 cluster 後續有效輪半帶 → rc2;無效輪不帶=豁免
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=resolved")
        _round(d, "r2", ["caught", "missed"])            # 無效輪不帶 → 豁免
        _round(d, "r3", ["caught", "caught"], 1, "b=resolved")
        r = _st(d)
        check("M2 混用: 無效輪不帶豁免、有效輪皆帶 → PASS", r.returncode == 0,
              f"rc={r.returncode}\n{r.stdout}{r.stderr}")
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=resolved")
        _round(d, "r2", ["caught", "caught"])            # 有效輪半帶 → rc2
        r = _st(d)
        check("M2 混用: 有效輪半帶 → rc2", r.returncode == 2 and "沒帶分組" in r.stderr, r.stderr)

    # W 歸屬:有效輪 >1 筆帶 → rc2;無效輪多筆帶 → 豁免列警告
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "CL", "--round", "r1", "--token", "A", "--severity", "clean",
             "--clusters", "a=resolved")
        _rec(d, "caught", "--loop", "CL", "--round", "r1", "--token", "B", "--severity", "clean",
             "--clusters", "b=resolved")
        r = _st(d)
        check("M2 W歸屬: 有效輪雙帶 → rc2", r.returncode == 2 and "只能有一筆" in r.stderr, r.stderr)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "CL", "--round", "r1", "--token", "A", "--clusters", "a=disputed-major")
        _rec(d, "missed", "--loop", "CL", "--round", "r1", "--token", "B", "--clusters", "b=resolved")
        _round(d, "r2", ["caught", "caught"], 1, "c=resolved")
        r = _st(d)
        check("M2 W歸屬: 無效輪多筆帶=豁免不 rc2(r2 定錨)", r.returncode == 0,
              f"rc={r.returncode}\n{r.stdout}{r.stderr}")
        check("M2 警告區: 無效輪雙帶列帳", r.stdout.count("已忽略") >= 1, r.stdout)

    # round-id 非連續重現 → rc2
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=resolved")
        _round(d, "r2", ["caught", "caught"], 1, "b=resolved")
        _rec(d, "caught", "--loop", "CL", "--round", "r1", "--token", "Z", "--clusters", "c=resolved")
        r = _st(d)
        check("M2 round-id: 非連續重現 → rc2", r.returncode == 2 and "非連續" in r.stderr, r.stderr)

    # 讀側型別防禦:clusters 欄損壞 → rc2 非 traceback
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=resolved")
        import json as _j
        log = Path(d) / "docs" / ".canary-log.jsonl"
        rows = [_j.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
        rows[-1]["clusters"] = "corrupted-string"
        log.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
        r = _st(d)
        check("M2 型別防禦: 損壞 clusters → rc2 非 traceback",
              r.returncode == 2 and "Traceback" not in r.stderr, f"rc={r.returncode}\n{r.stderr}")

    # 新生 advisory:判定輪無效 → 印不適用;capture-counts 超門檻 → advisory 不擋
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=resolved")
        _round(d, "r2", ["caught", "missed"], 0, "b=resolved")   # 判定輪無效
        r = _st(d)
        check("M2 advisory: 判定輪無效 → 新生統計不適用+FAIL",
              r.returncode == 1 and "不統計" in r.stdout, r.stdout)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        for i, tok in enumerate(("A", "B")):
            extra = ["--token", tok, "--severity", "clean"]
            if i == 1:
                extra += ["--clusters", "a=resolved", "--capture-counts", "1,1,1,1"]  # 低重疊=高殘餘
            _rec(d, "caught", "--loop", "CL", "--round", "r1", *extra)
        r = _st(d)
        check("M2 advisory: capture 殘餘超門檻仍 PASS(不進合取)",
              r.returncode == 0 and "僅供參考" in r.stdout, f"rc={r.returncode}\n{r.stdout}")
    # 無效輪同名多筆:警告區全列(不覆蓋)
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _rec(d, "caught", "--loop", "CL", "--round", "r1", "--token", "A", "--clusters", "a=disputed-major")
        _rec(d, "missed", "--loop", "CL", "--round", "r1", "--token", "B", "--clusters", "a=resolved")
        _round(d, "r2", ["caught", "caught"], 1, "c=resolved")
        r = _st(d)
        check("M2 警告區: 無效輪同名多筆全列(disputed 不被 resolved 覆蓋)",
              "a=disputed-major" in r.stdout and "a=resolved" in r.stdout, r.stdout)
    # 零有效輪+cluster-intent:unknown-kind 盲區不放行
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        import json as _j
        log = Path(d) / "docs" / ".canary-log.jsonl"
        rows = [{"ts": "t", "kind": "caught", "auditor": "", "token": "A", "note": "",
                 "loop": "CL", "round": "r1", "severity": "clean",
                 "clusters": {"a": "resolved"}, "capture_counts": [2, 2]},
                {"ts": "t", "kind": "caught", "auditor": "", "token": "B", "note": "",
                 "loop": "CL", "round": "r1", "severity": "clean"},
                {"ts": "t", "kind": "wat", "auditor": "", "token": "C", "note": "",
                 "loop": "CL", "round": "r1"}]
        log.write_text("".join(_j.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
        r = _st(d)
        check("M2 零有效輪: cluster-intent+unknown-kind 不放行(未定錨嚴格謂詞)",
              r.returncode == 1 and "還沒定下來" in r.stdout, f"rc={r.returncode}\n{r.stdout}")
    # --gate 對 panel no-op
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"], 1, "a=resolved")
        r1 = _st(d)
        r2 = _st(d, "CL", "--gate", "--repo", d)
        check("M2 --gate: 對 panel no-op(兩呼叫同 rc)", r1.returncode == r2.returncode == 0,
              f"{r1.returncode}/{r2.returncode}")

    # 無-cluster 舊帳迴歸(2026-08-14 降級後):capture advisory 不擋,合取剩輪有效∧存活
    with tempfile.TemporaryDirectory() as d:
        _mkvault(d)
        _round(d, "r1", ["caught", "caught"])            # 無 clusters,無 counts
        r = _st(d)
        check("M2 迴歸: 無-cluster 舊帳 capture 降 advisory → rc0+缺席提示",
              r.returncode == 0 and "沒有重疊數據" in r.stdout, f"rc={r.returncode}\n{r.stdout}")


def t_testlayers_units():
    """test-layers 純函式:config 載入 fail-open + 棧命中去重保序。"""
    import json as _json
    import tempfile
    from pathlib import Path as _P
    from importlib.machinery import SourceFileLoader
    import importlib.util
    lumos_path = _P(__file__).parent / "lumos"
    spec = importlib.util.spec_from_file_location(
        "lumos_mod", str(lumos_path), loader=SourceFileLoader("lumos_mod", str(lumos_path)))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)

    with tempfile.TemporaryDirectory() as td:
        # 無檔 → None
        check("testlayers 無宣告檔回 None", m._testlayers_load_config(td) is None)
        lp = _P(td) / ".lumos"
        lp.mkdir()
        # 壞 JSON → None(fail-open)
        (lp / "test-layers.json").write_text("{broken", encoding="utf-8")
        check("testlayers 壞 JSON fail-open None", m._testlayers_load_config(td) is None)
        # 非 dict 頂層 → None
        (lp / "test-layers.json").write_text("[1,2]", encoding="utf-8")
        check("testlayers 非 dict 頂層回 None", m._testlayers_load_config(td) is None)
        # 正常
        cfg = {"vue": {"layer": "E2E", "cmd": "npx playwright test", "when": "UI 有動"},
               "kt": {"layer": "UI 流程", "cmd": "maestro test flows/"}}
        (lp / "test-layers.json").write_text(_json.dumps(cfg), encoding="utf-8")
        loaded = m._testlayers_load_config(td)
        check("testlayers 正常 config 原樣載入", loaded == cfg, f"loaded={loaded}")

    # 棧命中:去重保序 + 計數 + 未宣告棧忽略
    files = ["src/A.vue", "src/B.vue", "app/C.kt", "readme.md"]
    hits = m._testlayers_hits(files, cfg)
    check("testlayers 棧命中去重保序", [h[0] for h in hits] == ["vue", "kt"], f"hits={hits}")
    check("testlayers 棧命中計數", hits[0][2] == 2 and hits[1][2] == 1, f"hits={hits}")
    check("testlayers 未命中回空列表", m._testlayers_hits(["x.md"], cfg) == [])
    print("  ✓ t_testlayers_units")


def t_testlayers_cmd():
    """test-layers CLI:命中提醒/無宣告靜默/rc 恆 0/缺 --diff rc2。"""
    import json as _json
    import subprocess as _sp
    import tempfile
    from pathlib import Path as _P
    lumos_bin = str(_P(__file__).parent / "lumos")

    def run(args, cwd):
        return _sp.run([sys.executable, lumos_bin] + args,
                       cwd=cwd, capture_output=True, text=True, timeout=60)

    with tempfile.TemporaryDirectory() as td:
        _sp.run(["git", "init", "-q"], cwd=td, check=True)
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                 "commit", "-q", "--allow-empty", "-m", "base"], cwd=td, check=True)
        (_P(td) / "A.vue").write_text("<template/>", encoding="utf-8")
        (_P(td) / "b.py").write_text("x=1", encoding="utf-8")
        _sp.run(["git", "add", "-A"], cwd=td, check=True)
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                 "commit", "-q", "-m", "c1"], cwd=td, check=True)

        # 無宣告檔 → 靜默 rc 0
        r = run(["test-layers", "--diff", "HEAD~1..HEAD", "--repo", td], td)
        check("testlayers 無宣告靜默rc0", r.returncode == 0 and r.stdout.strip() == "",
              f"{r.returncode}/{r.stdout!r}")

        # 有宣告 → 命中 vue、忽略 py;rc 0
        lp = _P(td) / ".lumos"; lp.mkdir()
        (lp / "test-layers.json").write_text(_json.dumps(
            {"vue": {"layer": "E2E", "cmd": "npx playwright test", "when": "UI 有動"}}),
            encoding="utf-8")
        r = run(["test-layers", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        check("testlayers 有宣告 rc0", r.returncode == 0, f"{r.returncode} {r.stderr}")
        hits = _json.loads(r.stdout)["hits"]
        check("testlayers 命中 vue 忽略 py",
              len(hits) == 1 and hits[0]["stack"] == "vue" and hits[0]["files"] == 1, hits)

        # 人讀輸出含提醒行
        r = run(["test-layers", "--diff", "HEAD~1..HEAD", "--repo", td], td)
        check("testlayers 人讀輸出含提醒行",
              "test-layers 軟提醒" in r.stdout and "npx playwright test" in r.stdout, r.stdout)

        # 壞 range → rc 0 + stderr 診斷(fail-open)
        r = run(["test-layers", "--diff", "nosuch..HEAD", "--repo", td], td)
        check("testlayers 壞 range fail-open rc0", r.returncode == 0, f"{r.returncode}")

        # 缺 --diff → rc 2
        r = run(["test-layers", "--repo", td], td)
        check("testlayers 缺 --diff rc2", r.returncode == 2, f"{r.returncode}")

        # CJK 檔名(core.quotePath 預設 true 會八進位轉義,導致 suffix 誤判)
        (_P(td) / "訂單頁.vue").write_text("<template/>", encoding="utf-8")
        _sp.run(["git", "add", "-A"], cwd=td, check=True)
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                 "commit", "-q", "-m", "c2 cjk"], cwd=td, check=True)
        r = run(["test-layers", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        check("testlayers CJK diff rc0", r.returncode == 0, f"{r.returncode} {r.stderr}")
        hits = _json.loads(r.stdout)["hits"]
        check("testlayers CJK 檔名命中 vue",
              len(hits) == 1 and hits[0]["stack"] == "vue" and hits[0]["files"] == 1, hits)

        # --json 在 fail-open 分支(repo 不存在)也必須印 {"hits": []},不可空 stdout
        r = run(["test-layers", "--diff", "HEAD~1..HEAD",
                 "--repo", "/nonexistent-path-xyz", "--json"], td)
        check("testlayers repo 不存在 fail-open rc0", r.returncode == 0, f"{r.returncode}")
        check("testlayers repo 不存在 --json 印 hits空陣列",
              _json.loads(r.stdout) == {"hits": []}, r.stdout)

        # --diff 注入防護:值以 '-' 開頭時不可被 git 當成選項吃掉。用 --diff=VALUE 形式
        # 送(裸 "--diff X" 形式下 argparse 自己就會因 X 長得像 flag 而先擋掉,不會走到
        # cmd_test_layers;--diff=VALUE 才是值真正原樣落地、需要我們自己守的路徑)。
        pwned = _P(tempfile.gettempdir()) / "pwned-test-layers-xyz"   # 用這一輪的暫存根,分片平行時不互撞
        if pwned.exists():
            pwned.unlink()
        r = run(["test-layers", f"--diff=--output={pwned}",
                 "--repo", td, "--json"], td)
        check("testlayers --diff 注入 fail-open rc0", r.returncode == 0, f"{r.returncode}")
        check("testlayers --diff 注入印 hits空陣列",
              _json.loads(r.stdout) == {"hits": []}, r.stdout)
        check("testlayers --diff 注入不寫出檔案", not pwned.exists())
    print("  ✓ t_testlayers_cmd")


def t_diff_injection_guard_sibling_sites():
    """r2 panel minor:r1 只在 cmd_test_layers 補了 '-' 開頭注入guard,同形態的
    --diff 在 cmd_pitfalls / cmd_cochange_check / cmd_impact_diff 三處沒補。
    這三處是查詢命令,慣例=usage-error rc2(非 test-layers 的 fail-open rc0)。
    用 --diff=--output=/tmp/pwned-<site> 形式送(裸 "--diff X" argparse 自己會擋,
    --diff=VALUE 才是值原樣落地、需要我們自己守的路徑,同 t_testlayers_cmd 慣例)。"""
    import subprocess as _sp
    import tempfile
    from pathlib import Path as _P
    lumos_bin = str(_P(__file__).parent / "lumos")

    def run(args, cwd):
        return _sp.run([sys.executable, lumos_bin] + args,
                       cwd=cwd, capture_output=True, text=True, timeout=60)

    with tempfile.TemporaryDirectory() as td:
        _sp.run(["git", "init", "-q"], cwd=td, check=True)
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                 "commit", "-q", "--allow-empty", "-m", "base"], cwd=td, check=True)

        sites = [
            ("pitfalls", ["pitfalls", "--repo", td]),
            ("cochange-check", ["cochange", "check", "--repo", td]),
            ("impact-diff", ["impact", "--repo", td]),
        ]
        for label, base_args in sites:
            pwned = _P(tempfile.gettempdir()) / f"pwned-{label}-xyz"   # 同上:分片平行安全
            if pwned.exists():
                pwned.unlink()
            r = run(base_args + [f"--diff=--output={pwned}"], td)
            check(f"{label} --diff 注入 rc2", r.returncode == 2,
                  f"rc={r.returncode}\n{r.stdout}\n{r.stderr}")
            check(f"{label} --diff 注入不寫出檔案", not pwned.exists())
            if pwned.exists():
                pwned.unlink()
    print("  ✓ t_diff_injection_guard_sibling_sites")


def t_lintcheck_validate():
    """lint-check 靜態格式校驗:抓宣告了明顯壞的東西(KDS 空殼案例)。
    正確格式={副檔名: [含 {LINT_SARIF_OUT} 的命令,...]};校驗回 problems 列表。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    from pathlib import Path as _P
    _loader = SourceFileLoader("lumos_mod", str(_P(__file__).parent / "lumos"))
    spec = importlib.util.spec_from_loader("lumos_mod", _loader)
    m = importlib.util.module_from_spec(spec)
    _loader.exec_module(m)

    ok = {"kt": ["cd android && ./gradlew detekt -Pout={LINT_SARIF_OUT}"]}
    check("正常宣告零 problem", m._lintcheck_validate(ok) == [])

    # KDS 空殼案例:value 是 dict 非 list → 抓到
    kds = {"detekt": {"kt": {"cmd": "cd AndroidKDS && ./gradlew detektMain"}}}
    probs = m._lintcheck_validate(kds)
    check("KDS 空殼(value 非 list)被抓", any("list" in p["issue"] or "命令列表" in p["issue"] for p in probs),
          f"probs={probs}")

    noph = {"kt": ["./gradlew detekt"]}
    probs = m._lintcheck_validate(noph)
    check("缺 SARIF 佔位符被抓", any("LINT_SARIF_OUT" in p["issue"] for p in probs), f"probs={probs}")

    check("空命令被抓", any("空" in p["issue"] for p in m._lintcheck_validate({"kt": ["   "]})))
    check("config 非 dict 被抓", m._lintcheck_validate([1, 2]) != [])
    check("空 dict 合法零 problem", m._lintcheck_validate({}) == [])
    print("  ✓ t_lintcheck_validate")


def t_lintcheck_cli():
    """lint-check CLI:格式校驗 rc / --smoke 真跑冒煙抓跑不動 / 無檔靜默 rc0 / 非 JSON rc2。"""
    import json as _json
    import subprocess as _sp
    import tempfile
    from pathlib import Path as _P
    lumos_bin = str(_P(__file__).parent / "lumos")

    def run(args, cwd):
        return _sp.run([sys.executable, lumos_bin] + args, cwd=cwd, capture_output=True, text=True, timeout=60)

    with tempfile.TemporaryDirectory() as td:
        _sp.run(["git", "init", "-q"], cwd=td, check=True)
        lp = _P(td) / ".lumos"; lp.mkdir()

        r = run(["lint-check", "--repo", td], td)
        check("無 lint.json rc0", r.returncode == 0, f"rc={r.returncode} {r.stderr}")

        (lp / "lint.json").write_text(_json.dumps({"detekt": {"kt": {"cmd": "x"}}}), encoding="utf-8")
        r = run(["lint-check", "--repo", td], td)
        check("空殼格式 rc1", r.returncode == 1, f"rc={r.returncode}\n{r.stdout}")

        (lp / "lint.json").write_text(_json.dumps({"kt": ["false; : {LINT_SARIF_OUT}"]}), encoding="utf-8")
        r = run(["lint-check", "--repo", td], td)
        check("格式對靜態層 rc0", r.returncode == 0, f"rc={r.returncode}\n{r.stdout}")
        r = run(["lint-check", "--repo", td, "--smoke"], td)
        check("--smoke 抓命令跑不動 rc1", r.returncode == 1, f"rc={r.returncode}\n{r.stdout}")

        (lp / "lint.json").write_text(_json.dumps({"kt": ["printf '{\"runs\":[]}' > {LINT_SARIF_OUT}"]}), encoding="utf-8")
        r = run(["lint-check", "--repo", td, "--smoke"], td)
        check("--smoke 真產 SARIF rc0", r.returncode == 0, f"rc={r.returncode}\n{r.stdout}\n{r.stderr}")

        (lp / "lint.json").write_text("{壞掉的 json", encoding="utf-8")
        r = run(["lint-check", "--repo", td], td)
        check("非 JSON rc2", r.returncode == 2, f"rc={r.returncode}\n{r.stderr}")
    print("  ✓ t_lintcheck_cli")


def t_lint_detekt_advice_table():
    """[[Projects/Android的detekt規則說實話_計劃]] S1:detekt 宣告判定表逐格對。
    判準來源是計劃的判定表(依 detekt 1.23.8 `--help` 參數表、Gradle 命令列說明與 2026-11-04 實測),
    不是照實作抄:每一格寫的是「這種寫法實際會怎樣」該配的提醒代號。"""
    m = _load_lumos_module()
    E = set()
    cases = [
        # 指令列:型別參數與等號寫法
        ("detekt --input src --report sarif:{LINT_SARIF_OUT}", {"T1", "P1"}),
        ("detekt --input src -cp a.jar --report sarif:{LINT_SARIF_OUT}", {"T2", "P1"}),
        ("detekt --input src --classpath a.jar --jdk-home /jdk --report sarif:{LINT_SARIF_OUT}", {"P1"}),
        ("detekt --input {LINT_FILES} -cp a --jdk-home j --report sarif:{LINT_SARIF_OUT}", {"P2"}),
        ("/opt/homebrew/bin/detekt-cli --input=src --report sarif:{LINT_SARIF_OUT}", {"T1", "T3", "P1"}),
        ("detekt -i=src -cp x --jdk-home j", {"T3", "P1"}),
        # java 兩種形狀:-jar 之前的 -cp 是給 JVM 的,不算
        ("java -cp foo.jar -jar /tmp/detekt-cli-1.23.7-all.jar --input src", {"T1", "P1"}),
        ("java -cp d.jar io.gitlab.arturbosch.detekt.cli.Main --input src -cp a --jdk-home j", {"P1"}),
        ("java -jar other.jar --input src", E),
        # Gradle:任務名分類與帶值選項
        ("./gradlew detekt", {"G1", "P1"}),
        ("./gradlew :app:detekt", {"G1", "P1"}),
        ("gradlew.bat detekt", {"G1", "P1"}),
        ("./gradlew detektMain", {"P1"}),
        ("./gradlew detektDebug", {"P1"}),
        ("./gradlew detektBaselineDebug", E),
        ("./gradlew detektAll", {"G2", "P1"}),
        ("./gradlew ktlintCheck -x detekt", E),
        ("./gradlew -p detekt build", E),
        ("./gradlew --project-dir=detekt build", E),
        ("cd android && ./gradlew detekt -Pout={LINT_SARIF_OUT}", {"G1", "P1"}),
        # 包裝詞、環境變數、sh -c(只遞迴一層)
        ("FOO=1 env -i BAR=2 nice -n 10 time -p detekt --input src", {"T1", "P1"}),
        ("sh -c 'detekt --input src'", {"T1", "P1"}),
        ("bash -c \"sh -c 'detekt --input src'\"", E),
        # 多段:P1 看整條、P2 看 detekt 那段
        ("detekt --input src && detekt --input {LINT_FILES} -cp a --jdk-home j", {"T1", "P2"}),
        ("detekt --input src && echo {LINT_FILES}", {"T1"}),
        ("detekt --input a \\\n  -cp x --jdk-home j", {"P1"}),
        ("detekt --input a\n./gradlew detekt", {"T1", "G1", "P1"}),
        # 看不到完整參數:不判缺參數(T1、T2),其他照判
        ("detekt @args.txt --input a", {"P1"}),
        ("detekt --input a $DETEKT_OPTS", {"P1"}),
        ("detekt --classpath $(cat cp.txt) --input a", {"P1"}),
        ("detekt --input a `cat extra`", {"P1"}),
        ("detekt @args.txt --input=a", {"T3", "P1"}),
        # 拆詞設定:中文路徑、詞中 #
        ("/Users/x/測試/detekt --input src -cp a.jar --jdk-home j", {"P1"}),
        ("detekt --report html:r#1.html -cp x --jdk-home y --input a", {"P1"}),
        # 段首檔名叫 detekt 的自寫腳本照判(天花板 3)
        ("./scripts/detekt --input a", {"T1", "P1"}),
        # 表外與退化寫法:不判、不丟例外
        ("npx detekt --input a", E),
        ("ruff check --output-format sarif . > {LINT_SARIF_OUT}", E),
        ("detekt --input 'a", E),
        ("detekt --input a \\", E),
        ("java -jar", E),
        ("sh -c", E),
        ("FOO=1", E),
        ("env", E),
        ("&&", E),
        ("; ;", E),
        ("", E),
        ("detekt &&", {"T1", "P1"}),
        ("; detekt -cp a --jdk-home j", {"P1"}),
    ]
    for cmd, want in cases:
        try:
            got = m._lint_detekt_codes(cmd)
        except Exception as e:   # 判定表不准丟例外:把例外當成失敗印出來
            got = f"例外 {type(e).__name__}: {e}"
        check(f"判定表:{cmd!r}", got == want, f"要 {sorted(want)},得 {got}")
    for bad in (None, 5, ["detekt"], {"a": 1}):
        check(f"非字串命令不判也不丟例外:{bad!r}", m._lint_detekt_codes(bad) == set())

    # 整份宣告:逐項判,壞項跳過、合法項照判;不回顯命令內容,只標副檔名與第幾條
    adv = m._lint_detekt_advisories({"kt": ["detekt --input s --report sarif:{LINT_SARIF_OUT}"],
                                     "x": 5, "y": [3, "./gradlew detekt"],
                                     "\x1b[31mz": ["detekt --input s"]})
    check("合法項照判:[kt 第 1 條] 有 T1 與 P1",
          any(a.startswith("[kt 第 1 條] T1") for a in adv) and any(a.startswith("[kt 第 1 條] P1") for a in adv), str(adv))
    check("清單裡的壞項跳過但編號照算:[y 第 2 條] G1", any(a.startswith("[y 第 2 條] G1") for a in adv), str(adv))
    check("怪異的副檔名鍵不原樣回顯(沒有控制字元)", not any("\x1b" in a for a in adv), str(adv))
    check("提醒不回顯命令內容", not any("--input s" in a for a in adv), str(adv))
    for bad in ([1, 2], None, "detekt", 7):
        check(f"頂層不是物件就整份不判:{bad!r}", m._lint_detekt_advisories(bad) == [])
    check("沒有 detekt 的宣告沒有提醒",
          m._lint_detekt_advisories({"py": ["ruff check {LINT_FILES} --output-format sarif > {LINT_SARIF_OUT}"]}) == [])
    print("  ✓ t_lint_detekt_advice_table")


def t_lintcheck_detekt_advice_output():
    """[[Projects/Android的detekt規則說實話_計劃]] S2:lint-check 在健康與有問題兩條分支都印 detekt 提醒、
    退出碼跟沒有提醒時一樣;--json 只輸出一個物件、提醒放在 advisories 欄,沒宣告時不加這個欄。"""
    import json as _json
    import subprocess as _sp
    import tempfile
    from pathlib import Path as _P
    lumos_bin = str(_P(__file__).parent / "lumos")

    def lc(td, *extra):
        return _sp.run([sys.executable, lumos_bin, "lint-check", "--repo", td, *extra],
                       cwd=td, capture_output=True, text=True, timeout=60)

    with tempfile.TemporaryDirectory() as td:
        _sp.run(["git", "init", "-q"], cwd=td, check=True)
        r = lc(td, "--json")
        check("沒宣告:--json 不加 advisories 欄", "advisories" not in _json.loads(r.stdout), r.stdout)
        lp = _P(td) / ".lumos"
        lp.mkdir()
        det = "detekt --input src --report sarif:{LINT_SARIF_OUT}"
        plain = "ruff check {LINT_FILES} --output-format sarif > {LINT_SARIF_OUT}"
        for label, decl_det, decl_plain in (
                ("健康", {"kt": [det]}, {"py": [plain]}),
                ("有問題", {"kt": [det, ""]}, {"py": [plain, ""]})):
            (lp / "lint.json").write_text(_json.dumps(decl_plain), encoding="utf-8")
            r0 = lc(td)
            (lp / "lint.json").write_text(_json.dumps(decl_det), encoding="utf-8")
            r1 = lc(td)
            check(f"★前置★ {label}分支現場成立(沒有 detekt 時沒有提醒)", "T1" not in r0.stdout, r0.stdout)
            check(f"{label}分支:印出 T1 與 P1 提醒", "T1" in r1.stdout and "P1" in r1.stdout, r1.stdout)
            check(f"{label}分支:退出碼跟沒有提醒時一樣", r1.returncode == r0.returncode,
                  f"有提醒 rc={r1.returncode} 沒提醒 rc={r0.returncode}")
            rj = lc(td, "--json")
            try:
                out = _json.loads(rj.stdout)
            except ValueError:
                out = None
            check(f"{label}分支:--json 只輸出一個 JSON 物件", isinstance(out, dict), rj.stdout)
            adv = (out or {}).get("advisories")
            check(f"{label}分支:--json 的 advisories 是字串清單且含 T1",
                  isinstance(adv, list) and all(isinstance(a, str) for a in adv) and any(" T1" in a for a in adv), str(adv))
            check(f"{label}分支:--json 退出碼跟人讀輸出一樣", rj.returncode == r1.returncode, f"{rj.returncode} vs {r1.returncode}")
        (lp / "lint.json").write_text(_json.dumps({"py": [plain]}), encoding="utf-8")
        out = _json.loads(lc(td, "--json").stdout)
        check("有宣告但沒 detekt:advisories 是空清單", out.get("advisories") == [], str(out))
    print("  ✓ t_lintcheck_detekt_advice_output")


def t_doctor_lint_detekt_advice():
    """[[Projects/Android的detekt規則說實話_計劃]] S3:健檢 F 段印 detekt 提醒合成的一段、不再說
    「推送前的新增告警閘會真的執行它們」這句不分佔位符的話;--ci 與 --strict 的退出碼跟拿掉提醒時一樣;
    畸形宣告不出錯。"""
    import json as _j
    import shutil as _sh
    src = mkvault()
    repo_root = Path(tempfile.mkdtemp(prefix="gctl-lintdetekt-")) / "repo"
    vault = repo_root / "docs" / "proj-knowledge"
    vault.parent.mkdir(parents=True)
    _sh.copytree(src, vault)
    (repo_root / ".git").mkdir()
    (repo_root / ".lumos").mkdir()
    decl = repo_root / ".lumos" / "lint.json"
    plain = "ruff check {LINT_FILES} --output-format sarif > {LINT_SARIF_OUT}"
    det = "detekt --input src --report sarif:{LINT_SARIF_OUT}"
    for flag in ("--ci", "--strict"):
        decl.write_text(_j.dumps({"py": [plain]}))
        r0 = run(vault, "doctor", flag)
        decl.write_text(_j.dumps({"kt": [det]}))
        r1 = run(vault, "doctor", flag)
        check(f"{flag}:★前置★ 沒 detekt 時 F 段沒有 detekt 提醒", "T1" not in r0.stdout, r0.stdout[-400:])
        check(f"{flag}:有 detekt 時 F 段印 T1 與 P1", "T1" in r1.stdout and "P1" in r1.stdout, r1.stdout[-600:])
        check(f"{flag}:退出碼跟拿掉提醒時一樣", r1.returncode == r0.returncode, f"{r1.returncode} vs {r0.returncode}")
    check("不再印不分佔位符的「會真的執行它們」", "會真的執行它們" not in r1.stdout, r1.stdout[-600:])
    check("改成分開講含不含檔案佔位符", "含檔案佔位符" in r1.stdout, r1.stdout[-600:])
    decl.write_text(_j.dumps({"kt": [det, det.replace("src", "src2"), "./gradlew detekt"]}))
    r = run(vault, "doctor", "--ci")
    check("多條提醒合成一段(只有一個 detekt 提醒標題)", r.stdout.count("detekt 宣告實際會怎樣") == 1, r.stdout[-800:])
    for bad in ([1, 2], {"kt": "not-a-list"}, {"kt": [5, det]}):
        decl.write_text(_j.dumps(bad))
        r = run(vault, "doctor", "--ci")
        check(f"畸形宣告 {bad!r} 不出錯", "Traceback" not in r.stderr, r.stderr[-300:])
    check("清單裡有數字時合法那條照判", "T1" in r.stdout, r.stdout[-600:])
    print("  ✓ t_doctor_lint_detekt_advice")


# 釘住的 detekt 1.23.8 規則名 → 規則集對照(判準來源:detekt 自己產的預設設定,不是本 repo 寫的)。
# 產生方式:detekt --generate-config --config gen.yml(detekt 1.23.8,2026-11-04),取每個規則集底下兩格縮排的規則名。
# detekt 升版時照同一個指令重產;[[Projects/Android的detekt規則說實話_計劃]] 的 REVISIT 會提醒。
_DETEKT_1238_RULES = {
    "comments": "AbsentOrWrongFileLicense CommentOverPrivateFunction CommentOverPrivateProperty DeprecatedBlockTag EndOfSentenceFormat KDocReferencesNonPublicProperty OutdatedDocumentation UndocumentedPublicClass UndocumentedPublicFunction UndocumentedPublicProperty",
    "complexity": "CognitiveComplexMethod ComplexCondition ComplexInterface CyclomaticComplexMethod LabeledExpression LargeClass LongMethod LongParameterList MethodOverloading NamedArguments NestedBlockDepth NestedScopeFunctions ReplaceSafeCallChainWithRun StringLiteralDuplication TooManyFunctions",
    "coroutines": "GlobalCoroutineUsage InjectDispatcher RedundantSuspendModifier SleepInsteadOfDelay SuspendFunSwallowedCancellation SuspendFunWithCoroutineScopeReceiver SuspendFunWithFlowReturnType",
    "empty-blocks": "EmptyCatchBlock EmptyClassBlock EmptyDefaultConstructor EmptyDoWhileBlock EmptyElseBlock EmptyFinallyBlock EmptyForBlock EmptyFunctionBlock EmptyIfBlock EmptyInitBlock EmptyKtFile EmptySecondaryConstructor EmptyTryBlock EmptyWhenBlock EmptyWhileBlock",
    "exceptions": "ExceptionRaisedInUnexpectedLocation InstanceOfCheckForException NotImplementedDeclaration ObjectExtendsThrowable PrintStackTrace RethrowCaughtException ReturnFromFinally SwallowedException ThrowingExceptionFromFinally ThrowingExceptionInMain ThrowingExceptionsWithoutMessageOrCause ThrowingNewInstanceOfSameException TooGenericExceptionCaught TooGenericExceptionThrown",
    "naming": "BooleanPropertyNaming ClassNaming ConstructorParameterNaming EnumNaming ForbiddenClassName FunctionMaxLength FunctionMinLength FunctionNaming FunctionParameterNaming InvalidPackageDeclaration LambdaParameterNaming MatchingDeclarationName MemberNameEqualsClassName NoNameShadowing NonBooleanPropertyPrefixedWithIs ObjectPropertyNaming PackageNaming TopLevelPropertyNaming VariableMaxLength VariableMinLength VariableNaming",
    "performance": "ArrayPrimitive CouldBeSequence ForEachOnRange SpreadOperator UnnecessaryPartOfBinaryExpression UnnecessaryTemporaryInstantiation",
    "potential-bugs": "AvoidReferentialEquality CastNullableToNonNullableType CastToNullableType Deprecation DontDowncastCollectionTypes DoubleMutabilityForCollection ElseCaseInsteadOfExhaustiveWhen EqualsAlwaysReturnsTrueOrFalse EqualsWithHashCodeExist ExitOutsideMain ExplicitGarbageCollectionCall HasPlatformType IgnoredReturnValue ImplicitDefaultLocale ImplicitUnitReturnType InvalidRange IteratorHasNextCallsNextMethod IteratorNotThrowingNoSuchElementException LateinitUsage MapGetWithNotNullAssertionOperator MissingPackageDeclaration NullCheckOnMutableProperty NullableToStringCall PropertyUsedBeforeDeclaration UnconditionalJumpStatementInLoop UnnecessaryNotNullCheck UnnecessaryNotNullOperator UnnecessarySafeCall UnreachableCatchBlock UnreachableCode UnsafeCallOnNullableType UnsafeCast UnusedUnaryOperator UselessPostfixExpression WrongEqualsTypeParameter",
    "style": "AlsoCouldBeApply BracesOnIfStatements BracesOnWhenStatements CanBeNonNullable CascadingCallWrapping ClassOrdering CollapsibleIfStatements DataClassContainsFunctions DataClassShouldBeImmutable DestructuringDeclarationWithTooManyEntries DoubleNegativeLambda EqualsNullCall EqualsOnSignatureLine ExplicitCollectionElementAccessMethod ExplicitItLambdaParameter ExpressionBodySyntax ForbiddenAnnotation ForbiddenComment ForbiddenImport ForbiddenMethodCall ForbiddenSuppress ForbiddenVoid FunctionOnlyReturningConstant LoopWithTooManyJumpStatements MagicNumber MandatoryBracesLoops MaxChainedCallsOnSameLine MaxLineLength MayBeConst ModifierOrder MultilineLambdaItParameter MultilineRawStringIndentation NestedClassesVisibility NewLineAtEndOfFile NoTabs NullableBooleanCheck ObjectLiteralToLambda OptionalAbstractKeyword OptionalUnit PreferToOverPairSyntax ProtectedMemberInFinalClass RedundantExplicitType RedundantHigherOrderMapUsage RedundantVisibilityModifierRule ReturnCount SafeCast SerialVersionUIDInSerializableClass SpacingBetweenPackageAndImports StringShouldBeRawString ThrowsCount TrailingWhitespace TrimMultilineRawString UnderscoresInNumericLiterals UnnecessaryAbstractClass UnnecessaryAnnotationUseSiteTarget UnnecessaryApply UnnecessaryBackticks UnnecessaryBracesAroundTrailingLambda UnnecessaryFilter UnnecessaryInheritance UnnecessaryInnerClass UnnecessaryLet UnnecessaryParentheses UntilInsteadOfRangeTo UnusedImports UnusedParameter UnusedPrivateClass UnusedPrivateMember UnusedPrivateProperty UseAnyOrNoneInsteadOfFind UseArrayLiteralsInAnnotations UseCheckNotNull UseCheckOrError UseDataClass UseEmptyCounterpart UseIfEmptyOrIfBlank UseIfInsteadOfWhen UseIsNullOrEmpty UseLet UseOrEmpty UseRequire UseRequireNotNull UseSumOfInsteadOfFlatMapSize UselessCallOnNotNull UtilityClassWithPublicConstructor VarCouldBeVal WildcardImport",
}


def _detekt_config_problems(text, rules=None):
    """讀共用 detekt 設定的文字,回傳問題清單:規則不在對照裡、放錯規則集、ForbiddenMethodCall 方法名不含點。
    只認本 repo 共用設定用到的 YAML 形狀(頂格規則集、兩格規則名、methods 底下的字串或 value: 項)。"""
    import re as _re
    rules = rules or _DETEKT_1238_RULES
    sets = {k: set(v.split()) for k, v in rules.items()}
    probs, cur_set, cur_rule, in_methods = [], None, None, False
    for ln in text.splitlines():
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        m = _re.match(r"^([A-Za-z][\w-]*):\s*$", ln)
        if m:
            cur_set, cur_rule, in_methods = m.group(1), None, False
            if cur_set not in sets:
                probs.append(f"不認得的規則集 {cur_set}")
            continue
        m = _re.match(r"^  ([A-Za-z]\w*):", ln)
        if m:
            cur_rule, in_methods = m.group(1), False
            if cur_set in sets and cur_rule not in sets[cur_set]:
                home = [k for k, v in sets.items() if cur_rule in v]
                probs.append(f"{cur_set} 底下的 {cur_rule} " + (f"應該放在 {home[0]}" if home else "不是 detekt 1.23.8 的規則"))
            continue
        if _re.match(r"^    methods:\s*$", ln):
            in_methods = True
            continue
        if in_methods:
            m = _re.match(r"^\s+(?:-\s*(?:value:\s*)?|value:\s*)['\"]?([^'\"#]+?)['\"]?\s*$", ln)
            if m and not _re.match(r"^\s+-?\s*reason:", ln):
                name = m.group(1).strip()
                if "." not in name:
                    probs.append(f"ForbiddenMethodCall 的方法 {name} 要寫完整名稱(含套件)")
    return probs


def t_detekt_shared_config_valid():
    """[[Projects/Android的detekt規則說實話_計劃]] S4:共用 detekt 設定只准出現 1.23.8 存在、放對規則集的規則,
    ForbiddenMethodCall 方法要全名——違反時所有引用它的消費專案 detekt 會一起拒跑或規則靜默失效。"""
    import shutil as _sh
    import subprocess as _sp
    import tempfile as _tf
    cfg = Path(__file__).resolve().parent.parent / "configs" / "detekt" / "android.yml"
    text = cfg.read_text(encoding="utf-8")
    # ★前置★ 檢查器自己抓得到三種錯(不然下面的「零問題」可能只是它什麼都沒在看)
    check("★前置★ 放錯規則集會被抓", _detekt_config_problems("coroutines:\n  ForbiddenMethodCall:\n    active: true\n") != [])
    check("★前置★ 不存在的規則會被抓",
          _detekt_config_problems("coroutines:\n  CoroutineLaunchedInTestWithoutRunTest:\n    active: true\n") != [])
    check("★前置★ 方法裸名會被抓",
          _detekt_config_problems("style:\n  ForbiddenMethodCall:\n    active: true\n    methods:\n      - 'collectAsState'\n") != [])
    probs = _detekt_config_problems(text)
    check("共用設定零問題", probs == [], str(probs))
    check("共用設定補開了 SuspendFunWithCoroutineScopeReceiver",
          "SuspendFunWithCoroutineScopeReceiver" in text, "")
    check("共用設定用全名禁 collectAsState", "androidx.compose.runtime.collectAsState" in text, "")
    det = _sh.which("detekt")
    if not det:
        print("    (本機沒有 detekt,只跑了靜態那半;真的設定驗證沒跑)")
    else:
        with _tf.TemporaryDirectory() as td:
            (Path(td) / "A.kt").write_text("package a\n\nfun f(): Int = 1\n", encoding="utf-8")
            r = _sp.run([det, "--input", str(Path(td) / "A.kt"), "--build-upon-default-config", "--config", str(cfg)],
                        capture_output=True, text=True, timeout=180)
            bad = "invalid config" in (r.stdout + r.stderr) or "does not exist" in (r.stdout + r.stderr)
            check("本機 detekt 真的設定驗證通過", not bad, (r.stdout + r.stderr)[-400:])
    print("  ✓ t_detekt_shared_config_valid")


def t_pitfalls_stack_questions():
    """棧別效能追問(pitfalls棧別效能追問_計劃 T1):diff 命中 kt/cs/vue/sql 檔 →
    manifest 附該棧效能檢核問(數量守衛見斷言);測試檔/未收錄棧不附;--json 帶 stack_questions 欄。"""
    import json as _json
    import subprocess as _sp
    import tempfile
    from pathlib import Path as _P
    lumos_bin = str(_P(__file__).parent / "lumos")

    def run(args, cwd):
        return _sp.run([sys.executable, lumos_bin] + args,
                       cwd=cwd, capture_output=True, text=True, timeout=60)

    with tempfile.TemporaryDirectory() as td:
        _sp.run(["git", "init", "-q"], cwd=td, check=True)
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                 "commit", "-q", "--allow-empty", "-m", "base"], cwd=td, check=True)
        (_P(td) / "Screen.kt").write_text("val x = 1\n", encoding="utf-8")
        (_P(td) / "Api.cs").write_text("var x = 1;\n", encoding="utf-8")
        (_P(td) / "Page.vue").write_text("<template><div/></template>\n", encoding="utf-8")
        (_P(td) / "query.sql").write_text("SELECT 1;\n", encoding="utf-8")
        (_P(td) / "readme.md").write_text("docs\n", encoding="utf-8")
        (_P(td) / "test_helper.kt").write_text("val t = 1\n", encoding="utf-8")
        _sp.run(["git", "add", "-A"], cwd=td, check=True)
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                 "commit", "-q", "-m", "c1"], cwd=td, check=True)

        r = run(["pitfalls", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        check("stack_questions rc0", r.returncode == 0, f"rc={r.returncode} {r.stderr}")
        data = _json.loads(r.stdout)
        sq = data.get("stack_questions", {})
        check("kt 棧附七問(Compose/協程/Dispatchers/Flow/集合+裝箱/洩漏/啟動)", "kt" in sq and len(sq["kt"]) == 7, f"sq={sq}")
        check("cs 棧附五問(阻塞異步/N+1分頁/快取大物件/LINQ/連線生命週期)", "cs" in sq and len(sq["cs"]) == 5, f"sq={sq}")
        check("vue 棧附五問(並行INP/LCP圖片/bundle/watch競態per-item/響應原語)", "vue" in sq and len(sq["vue"]) == 5, f"sq={sq}")
        check("sql 棧附四問(N+1/索引/交易鎖/SARGable)", "sql" in sq and len(sq["sql"]) == 4, f"sq={sq}")
        check("md 不附", "md" not in sq)
        check("僅命中棧(test 檔已排除仍同棧,不另生鍵)", set(sq.keys()) == {"kt", "cs", "vue", "sql"}, f"sq={sq}")

        r = run(["pitfalls", "--diff", "HEAD~1..HEAD", "--repo", td], td)
        check("人讀輸出含效能檢核", "效能檢核" in r.stdout, r.stdout)

        # 純測試檔 diff → 不附(排除規則)
        (_P(td) / "test_only.cs").write_text("var y = 1;\n", encoding="utf-8")
        _sp.run(["git", "add", "-A"], cwd=td, check=True)
        _sp.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                 "commit", "-q", "-m", "c2"], cwd=td, check=True)
        r = run(["pitfalls", "--diff", "HEAD~1..HEAD", "--repo", td, "--json"], td)
        sq2 = _json.loads(r.stdout).get("stack_questions", {})
        check("純測試檔不附", sq2 == {}, f"sq2={sq2}")
    print("  ✓ t_pitfalls_stack_questions")


def t_python_stack_wiring():
    """[Python 補棧 2026-09-11]py 棧接進既有三時機:.py 改動 → 附 py 五題、慣例 skill 派 python-idioms;
    測試檔(test_*.py / *_test.py)不附;慣例對映表指到的每個 skill 在來源 repo 真的有 SKILL.md。
    翻紅釘:把 _ARCH_IDIOM_SKILL 的 "py" 拿掉 → ②翻紅;把 _STACK_QUESTION_SPECS 的 "py" 拿掉 → ①③翻紅;
    把 python-idioms 目錄改名 → ④翻紅。"""
    import json as _json
    import subprocess as _sp
    m = _load_lumos_inproc()
    check("①py 題組五題(不含 shape_only 的外部回應碼題,那題由 t_stack_question_triggers 的 id 集合釘)", len([s for s in m._STACK_QUESTION_SPECS.get("py", []) if not s.get("shape_only")]) == 5, str(list(m._STACK_QUESTION_SPECS)))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        g = lambda *a: _sp.run(["git", *a], cwd=td, capture_output=True, text=True)
        g("init", "-q", "-b", "main"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
        (root / "bot").mkdir(); (root / "tests").mkdir()
        (root / "bot" / "strategy.py").write_text("def signal(x):\n    return x\n", encoding="utf-8")
        (root / "bot" / "exchange.py").write_text("def place(o):\n    return o\n", encoding="utf-8")
        (root / "tests" / "test_strategy.py").write_text("def test_signal():\n    assert True\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "init")
        check("②.py → python-idioms", m._idiom_skill_for("py", "bot/strategy.py", td) == "python-idioms",
              str(m._idiom_skill_for("py", "bot/strategy.py", td)))
        check("②.py 的效能題鍵是 py", m._stack_key_for_file("bot/strategy.py", td) == "py",
              str(m._stack_key_for_file("bot/strategy.py", td)))
        (root / "bot" / "strategy.py").write_text(
            "import asyncio\n\nasync def signals(xs):\n    return await asyncio.gather(*[one(x) for x in xs])\n", encoding="utf-8")
        (root / "tests" / "test_strategy.py").write_text("def test_signal():\n    assert 1 == 1\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "gather")
        r = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", td])
        data = _json.loads([l for l in r.stdout.splitlines() if l.startswith("{")][0])
        sq = data.get("stack_questions", {})
        check("③py 棧附五題、測試檔不另生鍵", set(sq) == {"py"} and len(sq["py"]) == 5, str(sq)[:300])
        app = data.get("stack_questions_applicable", {}).get("py", [])
        par_q = next(s["q"] for s in m._STACK_QUESTION_SPECS["py"] if s["id"] == "py-parallel")
        check("③asyncio.gather 讓 py-parallel 適用", par_q in app, str(app)[:300])
        arch = data.get("arch_alignment") or {}
        check("②架構對齊附 python-idioms(strategy.py 有同層鄰居 exchange.py)",
              "python-idioms" in arch.get("idiom_skills", []), str(arch)[:300])
        (root / "tests" / "test_strategy.py").write_text("def test_signal():\n    assert 2 == 2\n", encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", "test only")
        r2 = _disp_run(["pitfalls", "--diff", "HEAD~1..HEAD", "--json", "--repo", td])
        sq2 = _json.loads([l for l in r2.stdout.splitlines() if l.startswith("{")][0]).get("stack_questions", {})
        check("③純測試檔 diff 不附 py 題", sq2 == {}, str(sq2))
    skills_dir = Path(__file__).resolve().parent.parent / "skills"
    if not skills_dir.is_dir():
        raise _SrcOnly("消費端沒有 skills/(非來源 repo),慣例 skill 存在性這段沒驗到")
    names = set(m._ARCH_IDIOM_SKILL.values()) | {"node-idioms"}
    missing = sorted(n for n in names if not (skills_dir / n / "SKILL.md").is_file())
    check("④慣例對映表指到的每個 skill 都真的存在(打錯字=審查員拿到一份不存在的慣例)", not missing, str(missing))
