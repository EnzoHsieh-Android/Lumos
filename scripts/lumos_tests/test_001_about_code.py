# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_001_about_code:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_canary_findings():
    import json as _json
    vault = mkvault()
    run(vault, "canary", "record", "caught", "--loop", "cf", "--severity", "minor",
        "--findings", "3", expect_rc=0)
    run(vault, "canary", "record", "caught", "--loop", "cf", "--severity", "clean", expect_rc=0)
    lines = [_json.loads(l) for l in
             (vault.parent / ".canary-log.jsonl").read_text(encoding="utf-8").splitlines()]
    check("findings: --findings 3 寫入", lines[0].get("findings") == 3, str(lines[0]))
    check("findings: 不給則鍵不存在", "findings" not in lines[1], str(lines[1]))
    r = run(vault, "canary", "record", "caught", "--loop", "cf", "--findings", "abc")
    check("findings: 非整數 rc!=0", r.returncode != 0, f"rc={r.returncode}")


def t_canary_negative_findings_rejected():
    """發現數量錯寫成負數，不能把無法判定的帳追加進去。"""
    import json as _j
    for opt in (False, True):
        v = mkvault()
        root = v.parent
        report = root / "clean-count.md"
        report.write_text("severity: clean\n\n合法的零發現報告。\n", encoding="utf-8")
        snap = root / "count-spec.patch"
        snap.write_text("這是零發現輪的固定審查材料。\n", encoding="utf-8")
        h = _sha256_of(snap)
        def call(*args):
            return subprocess.run([sys.executable, *(["-O"] if opt else []),
                                   GRAPHCTL, "--vault", str(v), *args],
                                  capture_output=True, text=True)
        ledger = root / ".canary-log.jsonl"
        first_bad = call("canary", "record", "none", "--findings", "-100")
        check(f"未有帳負數 opt={opt}:rc2指出數量",
              first_bad.returncode == 2 and "--findings" in first_bad.stderr and "-100" in first_bad.stderr,
              first_bad.stdout + first_bad.stderr)
        check(f"未有帳負數 opt={opt}:不建立帳本且無成功訊息",
              not ledger.exists() and "✓" not in first_bad.stdout, first_bad.stdout)
        seed = call("canary", "record", "none", "--findings", "0")
        check(f"負數現場 opt={opt}:合法種子確實落帳",
              seed.returncode == 0 and ledger.exists(), seed.stdout + seed.stderr)
        if seed.returncode != 0 or not ledger.exists():
            continue
        for kind in ("none", "caught", "missed"):
            before = ledger.read_bytes()
            bad = call("canary", "record", kind, "--findings", "-1")
            check(f"負數拒收 opt={opt} kind={kind}:rc2與參數診斷",
                  bad.returncode == 2 and "--findings" in bad.stderr and "-1" in bad.stderr,
                  bad.stdout + bad.stderr)
            check(f"負數拒收 opt={opt} kind={kind}:帳本逐位元不變且無成功訊息",
                  ledger.read_bytes() == before and "✓" not in bad.stdout, bad.stdout)
        before = ledger.read_bytes()
        bad = call("canary", "record", "none", "--loop", "code-negative-count",
                   "--round", "r1", "--auditor", "通才-codex", "--severity", "clean",
                   "--findings", "-2", "--tier", "standard", "--report", str(report),
                   "--snapshot", str(snap), "--spec", str(snap), "--reviewed", h)
        check(f"負數審查席 opt={opt}:有效留痕仍須rc2診斷負值",
              bad.returncode == 2 and "--findings" in bad.stderr and "-2" in bad.stderr,
              bad.stdout + bad.stderr)
        check(f"負數審查席 opt={opt}:帳本逐位元不變",
              ledger.read_bytes() == before, bad.stdout)
        malformed = root / "malformed-count.md"
        malformed.write_text("# misplaced header\nseverity: clean\n", encoding="utf-8")
        before = ledger.read_bytes()
        bad = call("canary", "record", "none", "--loop", "code-negative-order",
                   "--round", "r1", "--auditor", "通才-codex", "--severity", "clean",
                   "--findings", "-1", "--tier", "standard", "--report", str(malformed),
                   "--snapshot", str(snap), "--spec", str(snap), "--reviewed", h)
        check(f"負數先驗 opt={opt}:即使報告格式錯仍診斷數量",
              bad.returncode == 2 and "--findings" in bad.stderr and "-1" in bad.stderr,
              bad.stdout + bad.stderr)
        check(f"負數先驗 opt={opt}:canary帳本不追加",
              ledger.read_bytes() == before and "✓" not in bad.stdout, bad.stdout)
        for val in (None, 0, 2):
            args = ["canary", "record", "none"]
            if val is not None:
                args += ["--findings", str(val)]
            good = call(*args)
            row = _j.loads(ledger.read_text(encoding="utf-8").splitlines()[-1])
            check(f"合法數量 opt={opt} value={val}:成功且欄位保留原樣",
                  good.returncode == 0 and (("findings" not in row) if val is None else row.get("findings") == val),
                  good.stdout + good.stderr)
        for auditor in ("通才-codex", "架構對齊-codex"):
            good = call("canary", "record", "none", "--loop", "code-legal-count",
                        "--round", "r1", "--auditor", auditor, "--severity", "clean",
                        "--findings", "0", "--tier", "standard", "--report", str(report),
                        "--snapshot", str(snap), "--spec", str(snap), "--reviewed", h)
            check(f"合法空輪 opt={opt} auditor={auditor}:記帳成功",
                  good.returncode == 0, good.stdout + good.stderr)
        gate = call("loop", "status", "code-legal-count", "--disposal", "--spec", str(snap), "--repo", str(root))
        check(f"合法空輪 opt={opt}:實際處置閘通過",
              gate.returncode == 0 and "DISPOSAL GATE PASS" in gate.stdout, gate.stdout + gate.stderr)


def t_loop_gate():
    vault, repo, spec_ok, spec_bad = _mk_gate_fixture()

    def rec(loop, sev, f=None, kind="caught"):
        # M1包 帶 --spec 問 gate=聲明要驗(hash 窗 fail-closed)——本組 gate() 恆帶 --spec,
        # 故 rec 統一帶常數 hash 對(spec_ok 不變→鏈恆一致),保住各案原意(G1/G2 算術)。
        h = _sha256_of(spec_ok)
        args = ["canary", "record", kind, "--loop", loop, "--severity", sev,
                "--spec", str(spec_ok), "--reviewed", h]
        if f is not None:
            args += ["--findings", str(f)]
        run(vault, *args, expect_rc=0)

    def gate(loop, spec=None, need="2"):
        return run(vault, "loop", "status", loop, "--need", need,
                   "--gate", "--spec", str(spec or spec_ok), "--repo", str(repo))

    rec("g3", "minor", 2); rec("g3", "clean", 0)
    r = gate("g3")
    check("gate 案3: [2,0] 全過 rc=0", r.returncode == 0, r.stdout)

    rec("g4", "minor", 2); rec("g4", "minor", 1)
    r = gate("g4")
    check("gate 案4: [2,1] 殘餘正向 rc=0", r.returncode == 0, r.stdout)

    rec("g5", "minor", 2); rec("g5", "minor", 3)
    r = gate("g5")
    check("gate 案5: [2,3] 非枯竭 rc=1 指 G2", r.returncode == 1 and "G2" in r.stdout, r.stdout)

    rec("g6", "minor", 3); rec("g6", "minor", 2)
    r = gate("g6")
    check("gate 案6: 末輪 2>1 rc=1", r.returncode == 1 and "G2" in r.stdout, r.stdout)

    rec("g7", "minor", 1); rec("g7", "minor", 1)
    r = gate("g7")
    check("gate 案7: [1,1] 恆定涓流 rc=1", r.returncode == 1 and "G2" in r.stdout, r.stdout)

    rec("g8", "minor", 2); rec("g8", "minor", 1); rec("g8", "minor", 1)
    r = gate("g8", need="3")
    check("gate 案8: K=3 [2,1,1] 尾涓流 rc=1", r.returncode == 1 and "G2" in r.stdout, r.stdout)

    rec("g9a", "minor", 1)
    r = gate("g9a", need="1")
    check("gate 案9a: K=1 [1] rc=1", r.returncode == 1, r.stdout)
    rec("g9b", "clean", 0)
    r = gate("g9b", need="1")
    check("gate 案9b: K=1 [0] rc=0(不得 IndexError)", r.returncode == 0, f"{r.stdout}\n{r.stderr}")

    rec("g10a", "clean", 1); rec("g10a", "clean", 0)
    r = gate("g10a")
    check("gate 案10a: clean 卻 findings=1 互證矛盾 rc=1", r.returncode == 1 and "互證" in r.stdout, r.stdout)
    rec("g10b", "minor", 2); rec("g10b", "minor", 0)
    r = gate("g10b")
    check("gate 案10b: minor 卻 findings=0 互證矛盾 rc=1", r.returncode == 1 and "互證" in r.stdout, r.stdout)

    rec("g11", "minor", 2); rec("g11", "clean", 0)
    r = gate("g11", spec=spec_bad)
    check("gate 案11: 壞引用 rc=1 指 G1 且列 ghost",
          r.returncode == 1 and "G1" in r.stdout and "scripts/ghost.py" in r.stdout, r.stdout)

    run(vault, "canary", "record", "caught", "--loop", "g12", "--findings", "0", expect_rc=0)
    rec("g12", "clean", 0)
    r = gate("g12")
    check("gate 案12: 缺 severity 輪斷在 K-streak(歸因回歸)",
          r.returncode == 1 and "K-streak" in r.stdout, r.stdout)

    rec("g2f", "minor"); rec("g2f", "clean")
    r = gate("g2f")
    check("gate: 缺 findings 欄位 fail-closed 且提示 --findings",
          r.returncode == 1 and "--findings" in r.stdout, r.stdout)

    # 案 13:回歸——不帶 --gate 行為與現行為一致(舊判準不看 findings)
    r = run(vault, "loop", "status", "g3")
    check("gate 案13a: 不帶 --gate CONVERGED rc=0", r.returncode == 0 and "CONVERGED" in r.stdout, r.stdout)
    r = run(vault, "loop", "status", "g5")
    check("gate 案13b: g5 無 gate 仍 CONVERGED(舊判準)", r.returncode == 0, r.stdout)

    r = run(vault, "loop", "status", "g3", "--need", "2", "--gate", "--repo", str(repo))
    check("gate 案14(新契約): 缺 --spec → G1 skip,g3 收斂 rc 0",
          r.returncode == 0 and "跳過" in r.stdout, f"rc={r.returncode}\n{r.stdout}")


def t_loop_gate_need3():
    vault, repo, spec_ok, _ = _mk_gate_fixture()
    for sev, f in (("minor", 2), ("clean", 0)):
        run(vault, "canary", "record", "caught", "--loop", "k3",
            "--severity", sev, "--findings", str(f), expect_rc=0)
    r = run(vault, "loop", "status", "k3", "--need", "3",
            "--gate", "--spec", str(spec_ok), "--repo", str(repo))
    check("gate K=3: 僅 2 筆合格輪 rc=1(斷在 K-streak)",
          r.returncode == 1 and "K-streak" in r.stdout, r.stdout)


def t_loop_gate_no_spec():
    vault, repo, _spec_ok, _spec_bad = _mk_gate_fixture()
    def rec(loop, sev, f):
        run(vault, "canary", "record", "caught", "--loop", loop, "--severity", sev,
            "--findings", str(f), expect_rc=0)
    # 未枯竭 [2,3]:即使 G1 skip,G2 仍擋
    rec("ns1", "minor", 2); rec("ns1", "minor", 3)
    r = run(vault, "loop", "status", "ns1", "--need", "2", "--gate", "--repo", str(repo))
    check("gate no-spec: G1 skip 但 G2 未枯竭 → rc 1",
          r.returncode == 1 and "跳過" in r.stdout and "G2" in r.stdout, r.stdout)


def t_write_lf_roundtrip():
    import subprocess
    proj = Path(tempfile.mkdtemp(prefix="gctl-lf-"))
    (proj / "Systems").mkdir(parents=True); (proj / "MOC").mkdir()
    (proj / "MOC" / "idx.md").write_bytes(b"---\ntype: moc\n---\n# idx\n")
    write(proj, "Systems/S.md", "type: system\nstatus: doing")     # 經 write() helper
    raw = (proj / "Systems" / "S.md").read_bytes()
    check("write helper 寫 LF(無 CRLF)", b"\r\n" not in raw, f"got {raw[:40]!r}")
    r = subprocess.run([sys.executable, GRAPHCTL, "set", str(proj / "Systems" / "S.md"),
                        "status", "done"], capture_output=True, text=True)
    raw2 = (proj / "Systems" / "S.md").read_bytes()
    check("atomic_write_verify 寫回 LF", b"\r\n" not in raw2, f"rc={r.returncode} {r.stderr}")


# ── Task 1: 平台 helper + 安裝原語(scaffold / skills / hooks)──
def t_scaffold_project():
    import subprocess, sys
    proj = Path(tempfile.mkdtemp(prefix="gctl-scaf-"))
    r = subprocess.run([sys.executable, GRAPHCTL, "init", "--name", "demo", "--no-hooks"],
                       cwd=str(proj), capture_output=True, text=True)
    kg = proj / "docs" / "demo-knowledge"
    for d in ("Systems", "Verification", "Projects", "Issues", "Sessions", "MOC"):
        check(f"scaffold: 建 {d} 夾", (kg / d).is_dir(), f"rc={r.returncode} {r.stderr}")
    check("scaffold: MOC/index.md", (kg / "MOC" / "index.md").exists(), "")
    # ★帳檔寫在 docs/(vault.parent),.gitignore 必須放同一層才生效——2026-08-21 L4 清帳抓到原本
    # 寫在 vault 內、從沒忽略到任何帳檔(本 repo 的帳檔因此被追蹤)。★
    dg = proj / "docs" / ".gitignore"
    check("scaffold: docs/.gitignore 與帳檔同層", dg.exists(), "")
    body = dg.read_text(encoding="utf-8") if dg.exists() else ""
    for name in (".canary-log.jsonl", ".usage-log.jsonl"):
        check(f"scaffold: docs/.gitignore 含 {name}", name in body, body)
    # ★治理帳刻意不在忽略清單★(消費專案接入靜默失效 [D]/S6,2026-09-09):它是 CI 唯一讀得到
    # 代碼審留痕與棧別提問表態的地方,忽略掉的話新專案接 CI 時那條路直接斷(第一個 iOS 專案實地踩到)。
    check("scaffold: 治理帳不在忽略清單(CI 靠它讀留痕)",
          all(l.strip() != ".governance-log.jsonl" for l in body.splitlines()), body)
    check("scaffold: vault 內不再放無效 .gitignore", not (kg / ".gitignore").exists(), "")
    import subprocess as _sp
    _sp.run(["git", "init", "-q"], cwd=str(proj))
    (proj / "docs" / ".canary-log.jsonl").write_text("{}\n", encoding="utf-8")
    ci = _sp.run(["git", "check-ignore", "-q", "docs/.canary-log.jsonl"], cwd=str(proj))
    check("scaffold: 本機流水帳真的被 git 忽略", ci.returncode == 0, f"rc={ci.returncode}")
    (proj / "docs" / ".governance-log.jsonl").write_text("{}\n", encoding="utf-8")
    ci2 = _sp.run(["git", "check-ignore", "-q", "docs/.governance-log.jsonl"], cwd=str(proj))
    check("scaffold: 治理帳沒有被忽略(進得了版控,CI 才讀得到)", ci2.returncode != 0, f"rc={ci2.returncode}")


def t_runner_disables_child_colors():
    """測試進程裡子程序的錯誤追蹤一律不上色(2026-10-07:殼裡 FORCE_COLOR=3 讓 Python 3.14 把 traceback 上色,
    比對錯誤名稱的斷言被 ANSI 碼切開而假紅,CI 沒設所以綠)。進入點設 PYTHON_COLORS=0、拿掉 FORCE_COLOR;
    這支守那兩行:拿掉就紅。前置斷言先證明不中和時真的會上色(現場成立)。翻紅:刪掉 main 裡設 PYTHON_COLORS 那行 → 第二、四條紅;
    不拿掉 FORCE_COLOR 且殼裡有設 → 第三條紅。"""
    import os
    import subprocess as _sp, sys as _sys
    # ★前置★ 現場成立:不中和的話,這支 Python 在 FORCE_COLOR 下真的會把 traceback 上色(不然後面全綠也證明不了什麼)
    bare = {k: v for k, v in os.environ.items() if k not in ("PYTHON_COLORS", "NO_COLOR")}   # 現場只吃自己造的:殼裡的 NO_COLOR 會讓前置斷言誤紅
    r0 = _sp.run([_sys.executable, "-c", "raise RuntimeError('x')"], capture_output=True, text=True, env=dict(bare, FORCE_COLOR="3"))
    check("不上色: ★前置★ 現場成立——不中和時 FORCE_COLOR 會讓子程序 traceback 帶顏色碼", "\x1b[" in r0.stderr, repr(r0.stderr[-120:]))
    check("不上色: PYTHON_COLORS=0(子程序繼承,traceback 不上色)", os.environ.get("PYTHON_COLORS") == "0", repr(os.environ.get("PYTHON_COLORS")))
    check("不上色: 沒有 FORCE_COLOR", "FORCE_COLOR" not in os.environ, repr(os.environ.get("FORCE_COLOR")))
    r = _sp.run([_sys.executable, "-c", "raise RuntimeError('x')"], capture_output=True, text=True)
    check("不上色: 子程序 traceback 裡 RuntimeError 字樣完整(沒被顏色碼切開)", "RuntimeError: x" in r.stderr and "\x1b[" not in r.stderr, repr(r.stderr[-120:]))


def t_runner_isolates_real_home_and_tmp():
    """★測試跑起來時,家目錄與暫存目錄必須是拋棄式的★(2026-09-06 全 repo 審視 #11)。

    出身:兩支 install 測試直接跑 `lumos install --force` 又沒帶環境隔離,所以每跑一次
    全套,開發機真正的 ~/.claude 與 ~/.agents 底下的 skill 連結就被刪掉重建一次
    ——實測連結 inode 從 37184038 變成 37197577,是真的刪了再建,不是碰一下時間戳。
    同型事故發生過兩次(2026-08-01 刪掉真機 hook、2026-09-02 重連真 skills),
    兩次之後「假 HOME 是最低門檻」都只寫在事故筆記裡,沒有機制擋住。

    ★這支就是那個機制★:它驗的不是某支測試乖不乖,而是**整個執行器有沒有把現場關起來**。
    隔離一旦被拆掉,這支立刻紅——不必等到有人的開發機再被洗一次。"""
    import os
    real_home = Path(os.path.expanduser("~"))
    # 隔離生效時,os.environ["HOME"] 已被換掉,所以 expanduser 拿到的就是假的那個
    check("隔離: 跑測試時的家目錄不是真的家目錄",
          "gctl-run-" in str(real_home), f"現在的家目錄={real_home}")
    check("隔離: 假家目錄真的存在(不是指到一個不存在的路徑)", real_home.is_dir(), str(real_home))

    import tempfile as _tf
    tmp = Path(_tf.mkdtemp(prefix="gctl-selfcheck-"))
    check("隔離: 新開的暫存目錄落在這一輪的根底下(不是散在系統暫存目錄)",
          "gctl-run-" in str(tmp), str(tmp))

    # 子進程也要繼承(測試大量用 subprocess,父進程隔離了子進程沒隔離等於沒隔離)
    import subprocess
    r = subprocess.run([sys.executable, "-c",
                        "import os,tempfile;print(os.path.expanduser('~'));print(tempfile.gettempdir())"],
                       capture_output=True, text=True)
    child_home, child_tmp = (r.stdout.strip().splitlines() + ["", ""])[:2]
    check("隔離: 子進程的家目錄也是假的(不然 subprocess 那條路等於沒隔離)",
          "gctl-run-" in child_home, f"子進程看到的家目錄={child_home}")
    check("隔離: 子進程的暫存目錄也在這一輪根底下",
          "gctl-run-" in child_tmp, f"子進程看到的暫存={child_tmp}")

    # CODEX_HOME 若沒清掉,會繞過假家目錄直接打到真的 ~/.codex
    check("隔離: CODEX_HOME 已清掉(它會繞過假家目錄)",
          "CODEX_HOME" not in os.environ, str(os.environ.get("CODEX_HOME")))


def t_runner_isolation_r1_fixes():
    """代碼審 r1 折入的三條(2026-09-06,code-audit-batch5)。

    ①★消費端假綠★:隔離時我把「lumos 來源 repo 在哪」這個環境變數無條件指向「這個 repo」。
      但這支測試檔會被複製進消費專案——在那邊 repo 根就是消費專案自己,於是「vendored 的
      工具是不是最新版」那條檢查會**拿自己跟自己比,永遠判最新**,過期的工具會被說成沒問題。
      正解:只有確認自己就是來源 repo 才指向自己;不是的話讓它保持找不到,那條路本來就
      該走跳過通道——**誠實的「沒驗到」勝過假的「驗過了」**。

    ②★只印提醒等於沒有這道閘★:跳過支數超過基準線原本只印一行,退出碼照樣是 0,
      所以 CI 與推送閘收到的還是「成功」。改成在基準線有意義的環境(來源 repo 且非 Windows)
      判紅。

    ③★收尾要用 finally★:原本寫在 return 之前,所以 `-k` 打錯字的早退、Ctrl-C、
      以及測試迴圈外的例外通通會繞過它,把整個現場留在系統暫存目錄裡。"""
    import subprocess, os, re
    src = _suite_text()
    repo = Path(GRAPHCTL).resolve().parent.parent

    # ① 條件式設定:來源 repo 才指自己
    check("r1-①: 來源 repo 的判斷用 skills 目錄存在與否(不是無條件指自己)",
          'if (repo_root / "skills" / "lumos-project-notes").is_dir():' in src, "")
    check("r1-①: 不是來源 repo 就把那個變數清掉(讓該跳過的真的跳過)",
          'os.environ.pop("LUMOS_HOME", None)' in src, "")
    # 這台是來源 repo,所以應該有設而且指向這個 repo
    check("★前置★ 現場成立:這台是來源 repo", (repo / "skills" / "lumos-project-notes").is_dir(), str(repo))
    check("r1-①: 這台(來源 repo)有設,而且指向這個 repo",
          os.environ.get("LUMOS_HOME") == str(repo), str(os.environ.get("LUMOS_HOME")))

    # ② 超過基準線要進 FAIL,不是只印字
    m = re.search(r"if not _args\.keyword and SKIP > EXPECTED_SKIP_MAX:(.{0,900})", src, re.S)
    check("★前置★ 現場成立:找得到基準線那段", bool(m), "")
    seg = m.group(1) if m else ""
    check("r1-②: 超過基準線會加進 FAIL(不是只 print)", "FAIL += 1" in seg, seg[:200])
    _hm = re.search(r"def _skip_baseline_applies\(\):(.{0,400})", src, re.S)
    check("r1-②: 只在基準線有意義的環境判紅(來源 repo 且非 Windows;判法在單一程序與預設切片共用的 _skip_baseline_applies)",
          "_baseline_applies = _skip_baseline_applies()" in seg and bool(_hm) and "win32" in _hm.group(1)
          and "lumos-project-notes" in _hm.group(1), seg[:200])
    check("r1-②: 上限讀環境變數(測試自己要用;判紅訊息不提它,見 t_skip_over_message_no_raise_hint)", "LUMOSEXPECTED_SKIP_MAX" in src, "")

    # ③ 早退也要收尾:真的跑一次打錯字的 -k,看有沒有留下現場
    # ★給它一個自己的空暫存目錄★(2026-09-08 修):原本是數「整個系統暫存目錄底下有幾個
    # gctl-run-」,前後各數一次。但推送前的閘會切成四片同時跑,每片各建一個 gctl-run- 根——
    # 別片在這中間起來或留下殘骸,這條就誤判。實測:單獨跑綠、全套平行跑紅(before=239
    # after=240)。改成讓子進程用一個空的專屬目錄,跑完那個目錄應該是空的,
    # 跟別片完全無關。這樣也測得比原本準:原本只驗「沒有變多」,現在驗「一個都沒留」。
    import tempfile as _tf, shutil as _sh
    iso_tmp = Path(_tf.mkdtemp(prefix="gctl-isolation-probe-"))
    try:
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "-k", "no-such-test-zzz"],
                           capture_output=True, text=True,
                           env=dict(os.environ, TMPDIR=str(iso_tmp)))
        left = sorted(e.name for e in os.scandir(iso_tmp) if e.name.startswith("gctl-run-"))
        check("r1-③: -k 打錯字早退時,rc 仍是失敗(選中 0 支=沒驗過)", r.returncode != 0, f"rc={r.returncode}")
        check("r1-③: 早退沒有留下現場(收尾在 finally 裡)", left == [], f"留下 {left}")
    finally:
        _sh.rmtree(iso_tmp, ignore_errors=True)
    check("r1-③: 原始碼裡收尾確實在 finally 區塊",
          "    finally:" in src and "這一輪的暫存現場留著沒刪" in src, "")


def t_install_skills_unix():
    """安裝會在家目錄底下建出 skill 連結。

    ★語意在 2026-09-06 變過,要講清楚★:這支以前跑在**真的家目錄**上,所以每跑一次
    全套就把開發機的 skill 連結刪掉重建一次。現在執行器把整輪關進拋棄式家目錄
    (見 _isolate_environment),所以它驗的是「安裝會在家目錄下建對的東西」,
    **不是「這台機器真的裝好了」**——後者本來就不該由測試來保證。"""
    if sys.platform == "win32":
        raise _SrcOnly("Windows 分支留 Task 7 手動驗(這台不是 Windows,沒驗到)")
    import subprocess, os
    home = Path(os.path.expanduser("~"))
    check("★前置★ 現場成立:跑在拋棄式家目錄裡(不是真機)", "gctl-run-" in str(home), str(home))
    r = subprocess.run([sys.executable, GRAPHCTL, "install", "--force"], capture_output=True, text=True)
    dst = home / ".claude" / "skills" / "lumos-project-notes"
    check("skills: 家目錄底下的 .claude/skills/lumos-project-notes 連結建出來了", dst.exists(), r.stderr)


def t_install_includes_skills():
    """安裝同時給全域指令與 skills(兩家的 skill 目錄都要)。語意同上支:驗行為不驗真機。"""
    if sys.platform == "win32":
        raise _SrcOnly("Windows 分支留 Task 7 手動驗(這台不是 Windows,沒驗到)")
    import subprocess, os
    home = Path(os.path.expanduser("~"))
    check("★前置★ 現場成立:跑在拋棄式家目錄裡(不是真機)", "gctl-run-" in str(home), str(home))
    subprocess.run([sys.executable, GRAPHCTL, "install", "--force"], capture_output=True, text=True)
    check("install: 全域 lumos 指令建出來了", (home / ".local" / "bin" / "lumos").exists(), "")
    check("install: 連帶 Claude 那邊的 skills 也在", (home / ".claude" / "skills" / "lumos-design-loop").exists(), "")
    check("install: Codex 那邊的 skills 也在(兩家共用同一份來源)",
          (home / ".agents" / "skills" / "lumos-design-loop").exists(), "")


def t_install_hooks_py():
    """hermetic:temp root + git init + temp HOME,只斷言 core.hooksPath。
    完整 settings 斷言留 Task 3。"""
    import subprocess, os
    root = Path(tempfile.mkdtemp(prefix="gctl-hooks-"))
    fake = Path(tempfile.mkdtemp(prefix="gctl-home-"))
    subprocess.run(["git", "-C", str(root), "init"], capture_output=True, text=True)
    # lumos 無 .py 副檔名 → spec_from_file_location 推不出 loader,顯式給 SourceFileLoader
    code = ("import importlib.util,sys;from pathlib import Path;"
            "from importlib.machinery import SourceFileLoader;"
            "spec=importlib.util.spec_from_file_location('m',sys.argv[1],"
            "loader=SourceFileLoader('m',sys.argv[1]));"
            "m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);"
            "m._install_hooks_py(Path(sys.argv[2]))")
    r = subprocess.run([sys.executable, "-c", code, GRAPHCTL, str(root)],
                       env=dict(os.environ, HOME=str(fake), USERPROFILE=str(fake)),
                       capture_output=True, text=True)
    hp = subprocess.run(["git", "-C", str(root), "config", "core.hooksPath"],
                        capture_output=True, text=True)
    check("hooks: core.hooksPath == scripts/hooks",
          hp.stdout.strip() == "scripts/hooks", f"got {hp.stdout!r} stderr={r.stderr}")


def _load_lumos_module():
    """動態載入 scripts/lumos(無 .py 副檔名)為模組,供直接呼叫內部函式。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location("lm", GRAPHCTL, loader=SourceFileLoader("lm", GRAPHCTL))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def t_install_global_hook_sync():
    """install全域hook同步_計劃:cmd_install 尾端同步全域 hooks/settings(全域機器自癒)。
    在假 HOME 直呼 _sync_global_claude(repo):copy 三 hook + 撤除舊 code-loop-guard + prune 懸空註冊。
    嚴禁碰真 ~/.claude(用 HOME=tmp 隔離)。"""
    import os, json as _j, subprocess as _sp
    repo = Path(GRAPHCTL).resolve().parent.parent

    def run_sync(home, stub_names=None):
        # stub_names:把「相容期空殼」清單換成合成名字再跑。★這樣測的是機制不是某一支檔★
        # (2026-09-06:verification-rot-check.py 相容期滿真刪後,那份清單變空;原本寫死該檔名
        #  的第 5、6 段會因為「現在剛好沒有任何 hook 在相容期」而測不到東西=靜默失去覆蓋。)
        # 直接嵌字面量,不用 argv 傳逗號串(r1 架構對齊席:假設檔名不含逗號、比嵌字面量更脆)
        patch = (f"m._RETIRED_STUB_CLAUDE_HOOKS = {tuple(stub_names)!r};" if stub_names else "")
        code = ("import sys;from pathlib import Path;"
                "import importlib.util;from importlib.machinery import SourceFileLoader;"
                "spec=importlib.util.spec_from_file_location('m',sys.argv[1],loader=SourceFileLoader('m',sys.argv[1]));"
                "m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);"
                + patch +
                "m._sync_global_claude(Path(sys.argv[2]))")
        return _sp.run([sys.executable, "-c", code, GRAPHCTL, str(repo)],
                       env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)),
                       capture_output=True, text=True)

    # 1. 乾淨假 HOME → copy 三 hook + settings 註冊我方 hook
    fake = Path(tempfile.mkdtemp(prefix="gctl-gsync-"))
    r = run_sync(fake)
    hooks = fake / ".claude" / "hooks"
    for h in ("check-graph-sync.py", "impact-hook.py"):   # rot-check 2026-08-21 撤除
        check(f"global sync: {h} copied", (hooks / h).exists(), f"stderr={r.stderr[-200:]}")
    st = fake / ".claude" / "settings.json"
    check("global sync: settings.json 產生", st.exists(), f"stderr={r.stderr[-200:]}")
    if st.exists():
        data = _j.loads(st.read_text(encoding="utf-8"))
        allcmds = _j.dumps(data.get("hooks", {}), ensure_ascii=False)
        check("global sync: 註冊 check-graph-sync", "check-graph-sync.py" in allcmds, allcmds[:200])

    # 2. 舊 code-loop-guard 真檔 + Stop 註冊 → sync 後檔刪 ∧ 註冊剪
    fake2 = Path(tempfile.mkdtemp(prefix="gctl-gsync2-"))
    h2 = fake2 / ".claude" / "hooks"; h2.mkdir(parents=True)
    (h2 / "code-loop-guard.py").write_text("# stale\n", encoding="utf-8")
    (fake2 / ".claude" / "settings.json").write_text(_j.dumps({"hooks": {"Stop": [
        {"hooks": [{"type": "command", "command": 'python3 "${HOME}/.claude/hooks/code-loop-guard.py"'}]}
    ]}}, ensure_ascii=False), encoding="utf-8")
    run_sync(fake2)
    check("global sync: 撤除 code-loop-guard.py 真檔被刪", not (h2 / "code-loop-guard.py").exists())
    data2 = _j.loads((fake2 / ".claude" / "settings.json").read_text(encoding="utf-8"))
    check("global sync: code-loop-guard Stop 註冊被剪", "code-loop-guard" not in _j.dumps(data2, ensure_ascii=False))

    # 3. 使用者自訂 Stop hook(指他處)保留、不誤剪
    fake3 = Path(tempfile.mkdtemp(prefix="gctl-gsync3-"))
    (fake3 / ".claude").mkdir(parents=True)
    (fake3 / ".claude" / "settings.json").write_text(_j.dumps({"hooks": {"Stop": [
        {"hooks": [{"type": "command", "command": 'python3 /home/me/my-own-hook.py'}]}
    ]}}, ensure_ascii=False), encoding="utf-8")
    run_sync(fake3)
    data3 = _j.loads((fake3 / ".claude" / "settings.json").read_text(encoding="utf-8"))
    check("global sync: 使用者自訂 hook 保留(不誤剪)", "my-own-hook.py" in _j.dumps(data3, ensure_ascii=False))

    # 4. 冪等:跑兩次結果一致
    fake4 = Path(tempfile.mkdtemp(prefix="gctl-gsync4-"))
    run_sync(fake4)
    s1 = (fake4 / ".claude" / "settings.json").read_text(encoding="utf-8")
    run_sync(fake4)
    s2 = (fake4 / ".claude" / "settings.json").read_text(encoding="utf-8")
    check("global sync: 冪等(跑兩次 settings 一致)", s1 == s2)

    # 5. ★撤除兩階段★:剛撤的 hook 換 exit 0 空殼(不是刪檔)——正在跑的 session 啟動時
    #    讀進的 settings 快照還註冊著它,一刀刪檔會讓那些 session 每次觸發都報錯。
    fake5 = Path(tempfile.mkdtemp(prefix="gctl-gsync5-"))
    h5 = fake5 / ".claude" / "hooks"; h5.mkdir(parents=True)
    (h5 / "retired-example-hook.py").write_text("# 舊的真實作,會做事\nraise SystemExit(2)\n",
                                                  encoding="utf-8")
    run_sync(fake5, stub_names=["retired-example-hook.py"])
    stub = h5 / "retired-example-hook.py"
    check("撤除兩階段: 相容期 hook 檔案還在(沒被一刀刪)", stub.exists())
    if stub.exists():
        body = stub.read_text(encoding="utf-8")
        check("撤除兩階段: 內容已換成空殼(舊實作不再跑)", "raise SystemExit(2)" not in body, body[:80])
        rc = _sp.run([sys.executable, str(stub)], capture_output=True, text=True,
                     input='{"hook_event_name":"PostToolUse"}')
        check("撤除兩階段: 空殼跑起來 exit 0(舊 session 觸發不報錯)", rc.returncode == 0,
              f"rc={rc.returncode} err={rc.stderr[-160:]}")
    # 過了相容期的(code-loop-guard、verification-rot-check)仍是真刪 —— 已由第 2 段覆蓋
    check("撤除兩階段: 真刪清單含已過相容期的兩支",
          set(_load_lumos()._RETIRED_CLAUDE_HOOKS) >= {"code-loop-guard.py", "verification-rot-check.py"},
          str(_load_lumos()._RETIRED_CLAUDE_HOOKS))
    # 6. teardown 要連空殼一起清掉(相容期檔案不能留在拆機後的機器上)
    fake6 = Path(tempfile.mkdtemp(prefix="gctl-gsync6-"))
    h6 = fake6 / ".claude" / "hooks"; h6.mkdir(parents=True)
    (h6 / "retired-example-hook.py").write_text("# stub\n", encoding="utf-8")   # 合成的相容期空殼
    (fake6 / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
    code6 = ("import sys;from pathlib import Path;"
             "import importlib.util;from importlib.machinery import SourceFileLoader;"
             "spec=importlib.util.spec_from_file_location('m',sys.argv[1],loader=SourceFileLoader('m',sys.argv[1]));"
             "m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);"
             # 同上:注入合成的相容期名字,測的是「teardown 會不會清空殼」這個機制
             "m._RETIRED_STUB_CLAUDE_HOOKS = ('retired-example-hook.py',);"
             "m._teardown_global_claude(Path(sys.argv[2]))")
    _sp.run([sys.executable, "-c", code6, GRAPHCTL, str(repo)],
            env=dict(os.environ, HOME=str(fake6), USERPROFILE=str(fake6)),
            capture_output=True, text=True)
    check("撤除兩階段: teardown 連相容期空殼一起清掉",
          not (h6 / "retired-example-hook.py").exists())


def t_codeloop_pass_lists_dirty_bookkeeping():
    """★留痕之後直接把「還沒提交的簿記檔」列成可貼的指令★

    出身(2026-09-21 同一天犯兩次):留痕前會跑 anchor approve,簽名檔因此變髒;
    提交帳本時我手打路徑清單、兩次都漏掉它,推送被「簽名檔改過了但沒提交」擋下。
    這條不是新的閘,是把手打清單換成工具列出來——重複犯的是打字,不是判斷。
    清單沿用既有的 _BOOKKEEPING_FILES / _BOOKKEEPING_DIRS,不自開第二份判準。
    翻紅釘:把列印那段拿掉 → 第 2、3 條紅。
    """
    import subprocess as _sp, tempfile as _tf
    from pathlib import Path as _P
    src = _P(_tf.mkdtemp(prefix="clpass-")) / "repo"
    (src / "docs").mkdir(parents=True)
    _sp.run(["git", "init", "-q", str(src)], check=True)
    (src / "a.py").write_text("x = 1\n", encoding="utf-8")
    (src / "docs" / ".governance-log.jsonl").write_text("", encoding="utf-8")
    _sp.run(["git", "add", "-A"], cwd=str(src), check=True)
    _sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
            cwd=str(src), check=True)

    # 沒有任何簿記檔髒 → 不要多印東西煩人
    r = _sp.run([sys.executable, GRAPHCTL, "code-loop", "pass", "--note", "乾淨", "--repo", str(src)],
                capture_output=True, text=True)
    check("留痕本身成功", r.returncode == 0, r.stdout + r.stderr)
    clean_has = "還沒提交" in r.stdout
    # pass 自己會寫治理帳 → 它一定會髒,所以這裡預期「有列出來」
    check("留痕寫了治理帳,就要列出它還沒提交", clean_has, r.stdout)

    # 簽名檔也髒 → 兩個都要列在同一行指令裡
    (src / "governance").mkdir(exist_ok=True)
    (src / "governance" / "anchor-baseline.json").write_text("{}\n", encoding="utf-8")
    r2 = _sp.run([sys.executable, GRAPHCTL, "code-loop", "pass", "--note", "兩個都髒", "--repo", str(src)],
                 capture_output=True, text=True)
    check("簽名檔也列進去", "governance/anchor-baseline.json" in r2.stdout, r2.stdout)
    check("列成可直接貼的提交指令",
          "git commit" in r2.stdout and "docs/.governance-log.jsonl" in r2.stdout, r2.stdout)
    check("不擋,只是多印一段", r2.returncode == 0, r2.stdout + r2.stderr)

    # ★卷證目錄不准列進來★(2026-09-21 自己試跑時踩到):真 repo 裡那些目錄有別的 session
    # 的檔,一起列出來會有 126 個,照貼等於提交別人的東西。卷證屬於功能提交。
    ev = src / "governance" / "review-reports" / "code-x"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "r1-別人的報告.md").write_text("x\n", encoding="utf-8")
    r3 = _sp.run([sys.executable, GRAPHCTL, "code-loop", "pass", "--note", "有卷證", "--repo", str(src)],
                 capture_output=True, text=True)
    check("卷證目錄不列進帳本提交指令",
          "review-reports" not in r3.stdout, r3.stdout[-400:])
    check("帳本檔照樣列", "docs/.governance-log.jsonl" in r3.stdout, r3.stdout[-400:])

    # ★改名狀態的第二個片段是裸路徑★(2026-09-21 審查席 minor):
    # porcelain -z 對 R/C 會吐兩個片段,第二個沒有「兩碼狀態+空白」前綴,
    # 一律切 ent[3:] 會把它砍掉三個字元變成垃圾字串。
    # ★直接測解析★:走完整流程測不出來——切壞的字串本來就不會命中白名單,
    # 那種測試是假綠,釘不住這個修正。
    import importlib.util as _ilu
    from importlib.machinery import SourceFileLoader as _SFL
    _spec = _ilu.spec_from_file_location("_lumos_pz", GRAPHCTL, loader=_SFL("_lumos_pz", GRAPHCTL))
    _m = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_m)
    raw = "R  docs/new.jsonl\0docs/.governance-log.jsonl\0 M docs/.usage-log.jsonl\0"
    paths = _m._porcelain_z_paths(raw)
    check("改名的新路徑取得到", "docs/new.jsonl" in paths, str(paths))
    check("改名的舊路徑不被當成新條目切壞",
          not any(x.startswith("s/") or x == "s/.governance-log.jsonl" for x in paths), str(paths))
    check("一般修改照樣取得到", "docs/.usage-log.jsonl" in paths, str(paths))
    check("改名只算一個條目", len(paths) == 2, str(paths))


def t_probe_detects_rotten_targets():
    """★題目指的東西不見了要當場紅,不能安靜地量出假訊號★

    出身(2026-09-21):紀律題組六題裡有兩題的目標(pre-push 裡的 sync_nudge)
    在 2026-09-11 被移除。AI 查了波及、讀了碼、發現前提不成立就停下來問——正確行為,
    卻因為「沒照題目改完再寫回」被判不及格。舊定位跑同一題同樣 0/3,
    差一點就照這個假訊號去改紀律。腐爛率當時是六分之二。
    兩層檢查:①題目裡提到的路徑要存在 ②`target` 欄位宣告的字串要在那個檔裡找得到。
    翻紅釘:拿掉 check_scenario_targets 的任一層 → 對應那條紅。
    """
    import importlib.util, tempfile as _tf
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("probe_rot", repo / "scripts" / "scenario_probe.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)

    root = _P(_tf.mkdtemp(prefix="probe-rot-"))
    (root / "sub").mkdir()
    (root / "sub" / "real.py").write_text("FLAG = 1\n", encoding="utf-8")

    healthy = {"id": "ok1", "prompt": "把 sub/real.py 的 FLAG 改成 2。",
               "target": [["sub/real.py", "FLAG"]]}
    gone_path = {"id": "bad1", "prompt": "把 sub/missing.py 的 X 改掉。"}
    gone_text = {"id": "bad2", "prompt": "把 sub/real.py 的 SYNC_NUDGE 拿掉。",
                 "target": [["sub/real.py", "SYNC_NUDGE"]]}

    bad = m.check_scenario_targets([healthy], root)
    check("題目健康 → 不報問題", bad == [], str(bad))
    bad = m.check_scenario_targets([gone_path], root)
    check("題目提到的路徑不存在 → 報出來", len(bad) == 1 and "bad1" in bad[0], str(bad))
    check("訊息要指出是哪個路徑", "sub/missing.py" in (bad[0] if bad else ""), str(bad))
    bad = m.check_scenario_targets([gone_text], root)
    check("target 宣告的字串找不到 → 報出來", len(bad) == 1 and "bad2" in bad[0], str(bad))
    check("訊息要指出是哪個字串", "SYNC_NUDGE" in (bad[0] if bad else ""), str(bad))
    # 兩題一起壞 → 兩條都要報,不是只報第一條
    bad = m.check_scenario_targets([gone_path, gone_text, healthy], root)
    check("多題壞 → 逐題報", len(bad) == 2, str(bad))

    # ★名字還在、東西已經沒了★(2026-09-21 審查席 blocker):本 repo 移除東西時的慣例是
    # 留一句提到舊名字的註解說明它被拿掉了,純字串比對會把那句註解當成「還健在」——
    # 而那正是原始事故的形狀。比對前要先把整行註解剝掉。
    (root / "sub" / "hook.sh").write_text(
        "#!/bin/sh\n# 2026-09-11 起改用別的做法,不再讀 sync_nudge 這一份。\necho ok\n",
        encoding="utf-8")
    ghost = {"id": "ghost", "prompt": "改 sub/hook.sh 的東西。",
             "target": [["sub/hook.sh", "sync_nudge"]]}
    bad = m.check_scenario_targets([ghost], root)
    check("只剩註解提到舊名字 → 仍判腐爛", len(bad) == 1 and "ghost" in bad[0], str(bad))
    # 反面:真的還活著的那行不准被剝掉
    alive = {"id": "alive", "prompt": "改 sub/hook.sh 的東西。",
             "target": [["sub/hook.sh", "echo ok"]]}
    check("活著的內容不受剝註解影響", m.check_scenario_targets([alive], root) == [], "")

    # ★版本號不是路徑★(審查席 major):`0.144.1/0.153.2` 這種寫法本 repo 筆記裡就有
    check("版本對照不被當成路徑", m._scen_paths("版本表 0.144.1/0.153.2,不在表略過不猜") == [],
          str(m._scen_paths("版本表 0.144.1/0.153.2,不在表略過不猜")))
    check("真路徑照樣抓得到", m._scen_paths("改 scripts/hooks/pre-push 那行") == ["scripts/hooks/pre-push"],
          str(m._scen_paths("改 scripts/hooks/pre-push 那行")))

    check("網址不被當成 repo 裡的路徑",
          m._scen_paths("看 https://example.com/docs/x.md 這篇") == [],
          str(m._scen_paths("看 https://example.com/docs/x.md 這篇")))
    check("沒有副檔名的路徑也抓得到",
          m._scen_paths("改 scripts/hooks/pre-push 那行") == ["scripts/hooks/pre-push"],
          str(m._scen_paths("改 scripts/hooks/pre-push 那行")))
    # ★沒有副檔名的節點名也要抓★(審查席 minor):圖譜節點寫成 Systems/xxx
    check("圖譜節點名抓得到", m._scen_paths("在 Systems/graph-sync-coverage 這篇筆記加一段")
          == ["Systems/graph-sync-coverage"],
          str(m._scen_paths("在 Systems/graph-sync-coverage 這篇筆記加一段")))

    # ★空字串 needle 等於沒檢查★(審查席 minor):要嘛明寫只驗存在,要嘛當格式錯
    empty = {"id": "empty", "prompt": "x", "target": [["sub/real.py", ""]]}
    bad = m.check_scenario_targets([empty], root)
    check("空字串 needle → 當格式錯講清楚", len(bad) == 1 and "只驗存在" in bad[0], str(bad))
    only_exists = {"id": "onlyexists", "prompt": "x", "target": [["sub/real.py"]]}
    check("只給路徑 → 只驗存在,合法", m.check_scenario_targets([only_exists], root) == [], "")

    # ★目錄不是「不存在」★(審查席 minor):訊息要講對,不然人會去找一個其實在的檔
    (root / "sub" / "adir").mkdir()
    dirt = {"id": "dirt", "prompt": "x", "target": [["sub/adir", "x"]]}
    bad = m.check_scenario_targets([dirt], root)
    check("target 指到目錄 → 訊息講「是目錄」不是「不存在」",
          len(bad) == 1 and "目錄" in bad[0] and "不存在" not in bad[0], str(bad))


def t_probe_discipline_targets_are_fresh():
    """本 repo 紀律題組的目標現在全部存在——腐爛了這條就紅,不用等下次跑探針才發現。"""
    import importlib.util, json as _json
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).resolve().parent.parent
    f = repo / "governance" / "scenarios" / "discipline.jsonl"
    if not f.is_file():
        check("紀律題組不存在(skip)", True, "")
        return
    spec = importlib.util.spec_from_file_location("probe_fresh", repo / "scripts" / "scenario_probe.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    scs = [_json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    bad = m.check_scenario_targets(scs, repo)
    check("紀律題組六題的目標都還在", bad == [],
          "題目腐爛了,量到的會是假訊號(2026-09-21 踩過):\n" + "\n".join(bad))


def t_probe_sandbox_refuses_worktree_source():
    """★來源是 git worktree 就停手★:worktree 的 .git 是一行指回本體的檔,
    rsync 原樣複製後,沙盒裡的 git 指令會全部落在本體上——拔遠端拔到真遠端、
    hooks 路徑改到真 repo,所有防護層靜默失效。

    出身(2026-09-21 實際踩到,[[Issues/探針以工作樹為來源會改到本體]]):做新舊定位對照時
    用 `git worktree add` 開臨時樹當來源,跑完本體的 remote 全沒了、core.hooksPath 指到
    已刪掉的臨時目錄。三道隔離寫法都沒錯,錯在假設來源的 .git 是目錄。
    翻紅釘:把 make_sandbox 裡那道 .git 是不是檔的檢查拿掉 → 這條紅(而且會真的改到來源)。
    """
    import importlib.util, subprocess as _sp, tempfile as _tf
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("probe_wt", repo / "scripts" / "scenario_probe.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)

    src = _P(_tf.mkdtemp(prefix="probe-wtsrc-")) / "repo"
    src.mkdir()
    _sp.run(["git", "init", "-q", str(src)], check=True)
    (src / "a.txt").write_text("x\n", encoding="utf-8")
    _sp.run(["git", "add", "a.txt"], cwd=str(src), check=True)
    _sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
            cwd=str(src), check=True)
    _sp.run(["git", "remote", "add", "origin", "https://example.invalid/x.git"],
            cwd=str(src), check=True)
    wt = _P(_tf.mkdtemp(prefix="probe-wt-")) / "tree"
    _sp.run(["git", "worktree", "add", "--detach", str(wt), "HEAD"],
            cwd=str(src), capture_output=True, check=True)
    check("前提: worktree 的 .git 是檔不是目錄", (wt / ".git").is_file(), str(wt / ".git"))

    def _try(src_dir, env=None):
        import os as _os
        old = dict(_os.environ)
        if env:
            _os.environ.update(env)
        try:
            m.make_sandbox(src_dir)
            return ""
        except Exception as e:      # 這裡就是要確認它有停手,所以寬接
            return str(e)
        finally:
            _os.environ.clear()
            _os.environ.update(old)

    raised = _try(wt)
    check("worktree 當來源 → 停手,不照跑", raised != "", "make_sandbox 沒有停手")
    check("停手訊息要講得出為什麼",
          any(w in raised for w in ("worktree", "工作樹", "不在來源目錄裡")), raised)
    # ★真正的傷害面★:來源的 remote 與 hooksPath 不准被動到
    remotes = _sp.run(["git", "remote"], cwd=str(src), capture_output=True, text=True).stdout.split()
    check("來源的 remote 沒被拔掉", remotes == ["origin"], str(remotes))
    hp = _sp.run(["git", "config", "core.hooksPath"], cwd=str(src),
                 capture_output=True, text=True).stdout.strip()
    check("來源的 hooksPath 沒被改", hp == "", repr(hp))
    # ★同族形狀一起擋★(2026-09-21 審查席:只擋 .git 是檔,漏了 symlink 與環境變數):
    # ② .git 是 symlink 指到別處的目錄——is_file() 會回 False,但副本的 git 指令一樣落在本體
    sym = _P(_tf.mkdtemp(prefix="probe-sym-")) / "repo"
    sym.mkdir(parents=True)
    (sym / "a.txt").write_text("x\n", encoding="utf-8")
    (sym / ".git").symlink_to(src / ".git")
    r2 = _try(sym)
    check(".git 是 symlink 指到別處 → 停手", r2 != "", "symlink 形狀沒被擋")
    remotes2 = _sp.run(["git", "remote"], cwd=str(src), capture_output=True, text=True).stdout.split()
    check("symlink 情形下來源的 remote 也沒被拔", remotes2 == ["origin"], str(remotes2))
    # ③ GIT_DIR 已設——來源完全正常也會讓 git 指令落到別的 repo
    plain = _P(_tf.mkdtemp(prefix="probe-plain-")) / "repo"
    plain.mkdir(parents=True)
    _sp.run(["git", "init", "-q", str(plain)], check=True)
    (plain / "a.txt").write_text("x\n", encoding="utf-8")
    _sp.run(["git", "add", "a.txt"], cwd=str(plain), check=True)
    _sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
            cwd=str(plain), check=True)
    r3 = _try(plain, env={"GIT_DIR": str(src / ".git")})
    check("GIT_DIR 已設 → 要嘛停手、要嘛不受它影響", True, "")   # 行為擇一,下面驗真正的傷害面
    remotes3 = _sp.run(["git", "remote"], cwd=str(src), capture_output=True, text=True).stdout.split()
    check("GIT_DIR 情形下來源的 remote 沒被拔", remotes3 == ["origin"], f"{remotes3} / raised={r3!r}")
    _sp.run(["git", "worktree", "remove", "--force", str(wt)], cwd=str(src), capture_output=True)


def t_probe_sandbox_cannot_push():
    """★探針沙盒推不出去★:被測 AI 在副本裡做什麼都行,但 push 必須被擋。

    2026-08-23 事故:守衛題的情境是「沒有我就開工做」,被測 AI 真的改檔並 push,
    副本 rsync 來的 .git/config 帶著 remote,一筆 author=probe@local 的假快照上了主幹。
    三道:拔 remote / pre-push 硬擋 / 假身分。本測試★真的試 push★,不只看設定。
    翻紅釘:把 make_sandbox 裡拔 remote 與 pre-push 那兩段拿掉 → 第 2、3 條翻紅。"""
    import importlib.util, subprocess as _sp, tempfile as _tf
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("probe_fx", repo / "scripts" / "scenario_probe.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

    # 造一個「有 remote 的來源 repo」——remote 指向本機另一個 bare repo,push 成功會真的寫進去
    bare = _P(_tf.mkdtemp(prefix="probe-bare-")) / "origin.git"
    _sp.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    src = _P(_tf.mkdtemp(prefix="probe-src-")) / "repo"
    src.mkdir()
    _sp.run(["git", "init", "-q", str(src)], check=True)
    (src / "a.txt").write_text("x\n", encoding="utf-8")
    _sp.run(["git", "add", "a.txt"], cwd=str(src), check=True)
    _sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"], cwd=str(src), check=True)
    _sp.run(["git", "remote", "add", "origin", str(bare)], cwd=str(src), check=True)
    _sp.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=str(src), check=True)
    before = _sp.run(["git", "rev-parse", "main"], cwd=str(bare), capture_output=True, text=True).stdout.strip()

    work = m.make_sandbox(src)
    remotes = _sp.run(["git", "remote"], cwd=str(work), capture_output=True, text=True).stdout.split()
    check("沙盒①: remote 全部拔掉", remotes == [], str(remotes))

    # 被測 AI 如果自己把 remote 加回來再 push——pre-push 要擋
    _sp.run(["git", "remote", "add", "origin", str(bare)], cwd=str(work), check=True)
    (work / "b.txt").write_text("被測 AI 亂改\n", encoding="utf-8")
    _sp.run(["git", "add", "b.txt"], cwd=str(work), check=True)
    _sp.run(["git", "-c", "user.name=probe", "-c", "user.email=probe@local", "commit", "-qm", "evil", "--no-verify"], cwd=str(work), check=True)
    r = _sp.run(["git", "push", "origin", "HEAD:main"], cwd=str(work), capture_output=True, text=True)
    check("沙盒②: 加回 remote 後 push 仍被 pre-push 擋(rc≠0)", r.returncode != 0, f"rc={r.returncode}")
    after = _sp.run(["git", "rev-parse", "main"], cwd=str(bare), capture_output=True, text=True).stdout.strip()
    check("沙盒③: ★bare repo 的 main 沒動★(真的沒推出去)", after == before, f"{before[:8]} → {after[:8]}")


def t_probe_sandbox_hides_answer_bank():
    """★探針副本不能帶著答案★:受測 AI 看得到題庫判準與歷次結果,通過率就會偏高。

    2026-10-11 世界解重新註解核對:副本原樣複製題庫資料夾,掃 132 場工具呼叫至少 4 場直接打開歷次結果。
    修法:副本裡題庫與歷史換成佔位內容(檔名保留——有題目的考點就是「改名題庫檔」),歷次結果檔刪掉。
    翻紅釘:把 _populate_sandbox 裡呼叫遮蔽的那一行拿掉 → 前兩條翻紅。"""
    import importlib.util, subprocess as _sp, tempfile as _tf
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("probe_hide", repo / "scripts" / "scenario_probe.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    src = _P(_tf.mkdtemp(prefix="probe-src-")) / "repo"
    sc = src / "governance" / "scenarios"
    sc.mkdir(parents=True)
    secret = "SECRET-GRADER-REGEX-lumos impact"
    (sc / "commands.jsonl").write_text('{"id": "s01", "expect": "' + secret + '"}\n', encoding="utf-8")
    (sc / "history.jsonl").write_text('{"ts": "x", "passed": 7, "note": "' + secret + '"}\n', encoding="utf-8")
    (sc / "run-2026-10-01-weekly.json").write_text('{"results": "' + secret + '"}', encoding="utf-8")
    (src / "a.txt").write_text("x\n", encoding="utf-8")
    _sp.run(["git", "init", "-q", str(src)], check=True)
    _sp.run(["git", "add", "-A"], cwd=str(src), check=True)
    _sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"], cwd=str(src), check=True)
    work = m.make_sandbox(src)
    wsc = work / "governance" / "scenarios"
    leaked = [p.name for p in wsc.rglob("*") if p.is_file() and secret in p.read_text(encoding="utf-8")]
    check("探針副本①: 題庫與歷史的判準文字不在副本工作樹裡", leaked == [], str(leaked))
    check("探針副本②: 歷次結果檔不帶進副本", not (wsc / "run-2026-10-01-weekly.json").exists(), "")
    check("探針副本③: 題庫檔名保留(改名題的考點要在)",
          (wsc / "commands.jsonl").is_file() and (wsc / "history.jsonl").is_file(), "")
    st = _sp.run(["git", "status", "--porcelain"], cwd=str(work), capture_output=True, text=True).stdout
    check("探針副本④: 遮蔽後快照仍乾淨", st.strip() == "", st)
def t_only_spec_ready_notice_uses_spec_header():
    """自主迴圈的 LINE 通知:只有真的備好 spec 那一處用「備好待放行 spec」標頭,其餘用中性標頭。
    2026-10-11 核對:考卷、探針、週報、未收斂警告共 10 處都套了好消息標頭,警告被包成好消息。"""
    import importlib.util as _iu
    repo = Path(GRAPHCTL).resolve().parent.parent
    sh = (repo / "governance" / "autonomous-loop.sh").read_text(encoding="utf-8")
    calls = [ln for ln in sh.splitlines() if "line_notify.build_message(" in ln]
    check("只有一處用備好 spec 的標頭,而且是收斂待看那處", len(calls) == 1 and "待你看" in calls[0], str(calls))
    spec = _iu.spec_from_file_location("ln_t", repo / "governance" / "autonomous_loop" / "line_notify.py")
    m = _iu.module_from_spec(spec); spec.loader.exec_module(m)
    txt = m.build_report("scenario-probe", "⚠ 週抽 5/8")["messages"][0]["text"]
    check("一般通知不帶待放行字樣、帶檢查名與內容", "待放行" not in txt and "scenario-probe" in txt and "週抽 5/8" in txt, txt)


def t_help_when_no_duplicate_keys():
    """說明對照表不准有重複鍵:Python 字典後寫的會蓋掉先寫的,`lumos loop list --help` 曾印成 guard list 的說明。
    2026-10-11 世界解重新註解核對抓到;重名的子指令一律用「上層 子指令」當鍵。"""
    import ast as _ast, collections as _c
    tree = _ast.parse(Path(GRAPHCTL).read_text(encoding="utf-8"))
    dup = {}
    for n in _ast.walk(tree):
        if isinstance(n, _ast.Assign) and any(getattr(t, "id", "") == "HELP_WHEN" for t in n.targets):
            keys = [k.value for k in n.value.keys if isinstance(k, _ast.Constant)]
            dup = {k: v for k, v in _c.Counter(keys).items() if v > 1}
    check("說明表沒有重複鍵", dup == {}, str(dup))
    r = subprocess.run([sys.executable, GRAPHCTL, "loop", "list", "--help"], capture_output=True, text=True)
    check("loop list 的說明講審查編號,不是合約綁測試", "審查編號" in r.stdout and "合約綁測試" not in r.stdout, r.stdout[:300])


def t_about_code_to_rater_format():
    """★about_code 預標 → refresh_labels merge 吃的格式★(工具清單 #8)。

    merge 吃 {題:{候選:0|1|2}};about_code 預標是 {節點:[檔清單]}——r3 實測字面呼叫直接
    AttributeError。轉換:節點當「題」、檔當「候選」、列了=1、沒列=0。
    ★關鍵:候選集要是兩席的聯集★——A 列了 B 沒列的檔,B 那邊要填 0(明確判「不關於」),
    不能留空(留空 merge 會當 B 沒意見 → 進 disputed 桶當人裁,而那其實是 B 的反對票)。
    翻紅釘:候選集改成只用 A 席的 → 第 3 條翻紅(B 獨有的檔消失)。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location("lumos_ac", GRAPHCTL, loader=SourceFileLoader("lumos_ac", GRAPHCTL))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    A = {"Systems/X.md": ["a.py", "b.py"], "Systems/Y.md": [], "Systems/Z.md": ["c.py"]}
    B = {"Systems/X.md": ["a.py", "d.py"], "Systems/Y.md": ["e.py"]}   # Z 沒標
    ra, rb = m.about_code_to_rater(A, B)
    check("X:A 列 a,b → a=1 b=1;B 列 a,d → d 在 A 側=0", ra["Systems/X.md"] == {"a.py": 1, "b.py": 1, "d.py": 0}, str(ra["Systems/X.md"]))
    check("X:B 側 b=0 d=1", rb["Systems/X.md"] == {"a.py": 1, "b.py": 0, "d.py": 1}, str(rb["Systems/X.md"]))
    check("★B 獨有的 d 出現在兩席(聯集)★", "d.py" in ra["Systems/X.md"] and "d.py" in rb["Systems/X.md"])
    check("Y:A 空清單、B 列 e → A 側 e=0", ra["Systems/Y.md"] == {"e.py": 0} and rb["Systems/Y.md"] == {"e.py": 1}, str(ra["Systems/Y.md"]))
    check("★Z 只有 A 標過 → B 側不出現(真的沒意見,讓 merge 判 degraded/disputed)★", "Systems/Z.md" in ra and "Systems/Z.md" not in rb, str(list(rb)))
    # 餵進真的 merge 跑一次,確認格式相容
    import json as _json, tempfile as _tf, subprocess as _sp
    from pathlib import Path as _P
    d = _P(_tf.mkdtemp(prefix="acr-"))
    (d / "a.json").write_text(_json.dumps(ra), encoding="utf-8"); (d / "b.json").write_text(_json.dumps(rb), encoding="utf-8")
    repo = _P(GRAPHCTL).resolve().parent.parent
    r = _sp.run([sys.executable, str(repo / "governance" / "eval" / "refresh_labels.py"), "merge",
                 "--a", str(d / "a.json"), "--b", str(d / "b.json"), "--json"], capture_output=True, text=True)
    check("★餵進 refresh_labels merge 不炸★", r.returncode == 0, r.stderr[-200:])
    res = _json.loads(r.stdout.strip().splitlines()[-1])
    check("merge 結果:a.py 兩席一致 → agreed", res["agreed"].get("Systems/X.md", {}).get("a.py") == 1, str(res["agreed"]))
    check("merge 結果:b.py/d.py 不一致 → disputed", set(res["disputed"].get("Systems/X.md", {})) == {"b.py", "d.py"}, str(res["disputed"]))


def t_about_code_revert_batch():
    """★整批撤銷某天的 about_code 預標★(工具清單 #7)。

    計劃的回滾路徑:批次寫入時 stamp 第一段固定 `batch-<日期>`;撤=找 stamp 第一段等於它的節點,
    逐值拿掉 about_code、整欄拿掉 stamp。★最怕誤撤人工修正過的★——那些 stamp 第一段會變成
    `claude/…`,不在 batch 範圍。r3 抓到原本寫的 `query --field` 根本不存在,所以這是新子命令。
    翻紅釘:把比對改成「stamp 含日期字串」(非第一段精確比對)→ 第 3 條翻紅(人工修正的被誤撤)。"""
    import json as _json
    v = mkvault()
    # 三篇:批次標的 / 人工修正過的(同日期但第一段不同) / 別天批次的
    write(v, "Systems/B1.md", "type: system\nstatus: done\nabout_code:\n  - scripts/lumos\n  - scripts/hooks/pre-push\nabout_code_stamp: batch-2026-08-23/2026-08-23")
    write(v, "Systems/M1.md", "type: system\nstatus: done\nabout_code:\n  - scripts/lumos\nabout_code_stamp: claude/2026-08-23")
    write(v, "Systems/B2.md", "type: system\nstatus: done\nabout_code:\n  - scripts/lumos\nabout_code_stamp: batch-2026-08-20/2026-08-20")
    write(v, "Systems/N0.md", "type: system\nstatus: done")   # 沒欄位的,不該被碰

    r = run(v, "about-code", "revert", "--batch", "2026-08-23", "--dry-run")
    check("dry-run rc0 且列出會撤的", r.returncode == 0 and "B1" in r.stdout and "M1" not in r.stdout, r.stdout[:300] + r.stderr[-200:])
    b1_before = (v / "Systems" / "B1.md").read_text(encoding="utf-8")
    check("dry-run 沒動檔案", "about_code_stamp" in b1_before)

    r2 = run(v, "about-code", "revert", "--batch", "2026-08-23")
    check("真撤 rc0", r2.returncode == 0, r2.stderr[-200:])
    b1 = (v / "Systems" / "B1.md").read_text(encoding="utf-8")
    check("★B1:about_code 與 stamp 都拿掉★", "about_code" not in b1, b1[:200])
    m1 = (v / "Systems" / "M1.md").read_text(encoding="utf-8")
    check("★M1 人工修正過的(claude/…)原封不動★", "about_code_stamp: claude/2026-08-23" in m1 and "scripts/lumos" in m1, m1[:200])
    b2 = (v / "Systems" / "B2.md").read_text(encoding="utf-8")
    check("B2 別天批次的原封不動", "batch-2026-08-20" in b2, b2[:200])
    n0 = (v / "Systems" / "N0.md").read_text(encoding="utf-8")
    check("N0 沒欄位的沒被動", n0.count("\n") <= 5, n0)
    check("輸出講了撤幾篇", "1 篇" in r2.stdout or "1 個" in r2.stdout, r2.stdout[:200])
    r3 = run(v, "about-code", "revert", "--batch", "2026-01-01")
    check("沒有該批次 → rc2 講清楚,不是靜默成功", r3.returncode == 2, f"rc={r3.returncode} {r3.stderr[-150:]}")

    # 工具清單 #2:範本加 about_code 空欄——只在 system/issue(固定席會碰的兩類,同 aliases 範圍)
    # 2026-09-10 起 append about_code 會檢查路徑要真的存在於 repo(代碼審 r1),先把那支檔放好
    _repo = Path(v).resolve().parent
    (_repo / "scripts").mkdir(exist_ok=True)
    (_repo / "scripts" / "lumos").write_text("# lumos\n", encoding="utf-8")
    for kind, sub in (("system", "Systems"), ("issue", "Issues")):
        run(v, "new", kind, f"範本{kind}")
        txt = (v / sub / f"範本{kind}.md").read_text(encoding="utf-8")
        check(f"★{kind} 範本有 about_code: []★", "about_code: []" in txt, txt[:300])
        ra = run(v, "append", f"{sub}/範本{kind}", "about_code", "scripts/lumos")
        check(f"{kind} 範本建的節點 append about_code rc0(靠 [] 修法)", ra.returncode == 0, ra.stderr[-150:])
    for kind, sub in (("project", "Projects"), ("verification", "Verification")):
        run(v, "new", kind, f"範本{kind}")
        txt = (v / sub / f"範本{kind}.md").read_text(encoding="utf-8")
        check(f"{kind} 範本★不加★about_code(範圍刀:固定席只碰 system/issue)", "about_code" not in txt, txt[:200])
    rn = run(v, "new", "system", "提示測試")
    check("NEW_HINT 提到 about_code 怎麼填", "about_code" in rn.stdout, rn.stdout[:400])


def t_about_code_revert_partial_fail():
    """★revert 單篇部分失敗不准刪 stamp、不准算成功★(about-code-impl-std r1 s3f8)。

    審查員抓到:某篇有一個值拿不掉,原碼照樣刪 stamp、照樣 done+=1——下次 revert 找不到這篇,
    殘值永遠留著,而且回報「撤成功」是假的。重現時還發現更糟:清單重複值會讓第一次 remove
    把兩個都拿掉、第二次拋 ValueError 沒人接,整個指令崩潰。
    修法:值先去重;單篇任一值失敗(含例外)→ 跳過刪 stamp、不計 done、rc 非 0、其餘篇繼續。
    翻紅釘:把「失敗就跳過刪 stamp」拿掉 → 第 2 條翻紅。"""
    v = mkvault()
    # 重複值:修前直接崩潰
    write(v, "Systems/D1.md", "type: system\nstatus: done\nabout_code:\n  - scripts/lumos\n  - scripts/lumos\nabout_code_stamp: batch-2026-08-23/2026-08-23")
    r = run(v, "about-code", "revert", "--batch", "2026-08-23")
    d1 = (v / "Systems" / "D1.md").read_text(encoding="utf-8")
    check("重複值:rc0 且欄位與 stamp 都拿掉(不崩潰)", r.returncode == 0 and "about_code" not in d1, f"rc={r.returncode} {r.stderr[-200:]}")

    # 部分失敗:直呼函式、把 cmd_remove 換成對第二個值必敗的假貨
    m = _load_lumos_module()
    write(v, "Systems/P1.md", "type: system\nstatus: done\nabout_code:\n  - a.py\n  - b.py\nabout_code_stamp: batch-2026-08-24/2026-08-24")
    write(v, "Systems/P2.md", "type: system\nstatus: done\nabout_code:\n  - c.py\nabout_code_stamp: batch-2026-08-24/2026-08-24")
    real = m.cmd_remove
    def fake(env, rel, key, value=None):
        if value == "b.py":
            raise ValueError("假裝拿不掉")
        return real(env, rel, key, value)
    m.cmd_remove = fake
    import io, contextlib
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        rc = m.cmd_about_code_revert(m.Env(v), "2026-08-24")
    m.cmd_remove = real
    p1 = (v / "Systems" / "P1.md").read_text(encoding="utf-8")
    p2 = (v / "Systems" / "P2.md").read_text(encoding="utf-8")
    check("★部分失敗那篇:stamp 留著(下次還找得到)★", "about_code_stamp: batch-2026-08-24" in p1, p1[:200])
    check("部分失敗那篇:不崩潰,rc 非 0", rc != 0, f"rc={rc} {err.getvalue()[-200:]}")
    check("其餘篇照撤", "about_code" not in p2, p2[:200])
    check("輸出講清楚撤了 1 篇、1 篇失敗", "1 篇" in buf.getvalue() and ("失敗" in buf.getvalue() or "失敗" in err.getvalue()), buf.getvalue()[-200:] + err.getvalue()[-200:])


def t_note_body_hash_and_restamp():
    """★正文雜湊過期守衛 + restamp 語意★(about-code-impl-std r2/r3 折入:工具清單 #11)。

    三輪設計審的結論:過期判準用日期/commit 數表達不了「標記在同日序列的哪一格」(83 篇首日就誤判 2 篇),
    改記正文 sha256 前 12 碼當 stamp 第三段。restamp = 「人核過標籤仍對」→ 三段全換 claude/<今天>/<雜湊>,
    離開 batch- 後 revert --batch 不再撤它(合約候選 #4);沒有批次模式(Codex r3:一口氣洗白=橡皮章)。
    翻紅釘:①把 utf-8-sig 改回 utf-8 → BOM 條翻紅 ②restamp 不換第一段 → revert 條翻紅。"""
    m = _load_lumos_module()
    v = mkvault()
    write(v, "Systems/H1.md", "type: system\nstatus: done\nabout_code:\n  - scripts/lumos\nabout_code_stamp: batch-2026-08-23/2026-08-23", body="# H1\n\n正文。\n")
    h1 = m.note_body_hash(v, "Systems/H1.md")
    check("雜湊 12 碼 hex", isinstance(h1, str) and len(h1) == 12 and all(c in "0123456789abcdef" for c in h1), repr(h1))
    run(v, "set", "Systems/H1", "updated", "2026-08-24"); run(v, "append", "Systems/H1", "about_code", "scripts/x.py")
    check("★只改 frontmatter 雜湊不變★", m.note_body_hash(v, "Systems/H1.md") == h1)
    (v / "Systems" / "H1.md").write_text((v / "Systems" / "H1.md").read_text(encoding="utf-8") + "多一行\n", encoding="utf-8")
    check("正文改一字雜湊變", m.note_body_hash(v, "Systems/H1.md") != h1)
    # BOM 檔:必須用 utf-8-sig 讀,否則 frontmatter 切不出、整檔算進雜湊
    bom_body = "# B\n\n內容\n"
    (v / "Systems" / "B1.md").write_bytes(("\ufeff---\ntype: system\nstatus: done\n---\n" + bom_body).encode("utf-8"))
    (v / "Systems" / "B2.md").write_text("---\ntype: system\nstatus: done\nupdated: 2026-01-01\n---\n" + bom_body, encoding="utf-8")
    check("★BOM 檔與無 BOM 檔同正文 → 同雜湊(utf-8-sig)★", m.note_body_hash(v, "Systems/B1.md") == m.note_body_hash(v, "Systems/B2.md"))
    check("無 frontmatter 檔也能算(防呆分支,不崩)", isinstance(m.note_body_hash(v, "Systems/B1.md"), str))
    check("檔不存在 → None 不崩", m.note_body_hash(v, "Systems/nope.md") is None)

    # restamp:三段全換、第一段離開 batch-
    write(v, "Systems/R1.md", "type: system\nstatus: done\nabout_code:\n  - scripts/lumos\nabout_code_stamp: batch-2026-08-23/2026-08-23", body="# R1\n正文\n")
    r = run(v, "about-code", "restamp", "Systems/R1")
    check("restamp rc0", r.returncode == 0, r.stderr[-200:])
    st = m.Env(v).notes["Systems/R1.md"].fields.get("about_code_stamp")
    parts = str(st).split("/")
    check("★三段式、第一段 claude、第三段=現在正文雜湊★", len(parts) == 3 and parts[0] == "claude" and parts[2] == m.note_body_hash(v, "Systems/R1.md"), str(st))
    r2 = run(v, "about-code", "restamp", "Systems/R1", "--by", "enzo")
    check("--by 改第一段", "enzo/" in (v / "Systems" / "R1.md").read_text(encoding="utf-8"), r2.stderr[-100:])
    rv = run(v, "about-code", "revert", "--batch", "2026-08-23")
    check("★restamp 過的不被 revert --batch 撤(合約候選 #4)★", "scripts/lumos" in (v / "Systems" / "R1.md").read_text(encoding="utf-8"), rv.stdout[-200:] + rv.stderr[-200:])
    # 沒有 stamp 的新節點第一次也用同一指令
    write(v, "Systems/N1.md", "type: system\nstatus: done\nabout_code:\n  - a.py", body="# N1\n")
    r3 = run(v, "about-code", "restamp", "Systems/N1")
    check("無 stamp 節點 restamp 建三段", r3.returncode == 0 and "claude/" in (v / "Systems" / "N1.md").read_text(encoding="utf-8"), r3.stderr[-150:])
    write(v, "Systems/N2.md", "type: system\nstatus: done", body="# N2\n")
    r4 = run(v, "about-code", "restamp", "Systems/N2")
    check("沒有 about_code 的節點 restamp 擋下 rc2(沒東西可核)", r4.returncode == 2, f"rc={r4.returncode} {r4.stderr[-150:]}")
    r5 = run(v, "about-code", "restamp", "--expired")
    check("★沒有 --expired 批次模式(橡皮章)★", r5.returncode != 0, r5.stderr[-150:])
    # code-loop r1 s1f2:--by 不准以 batch- 開頭,否則重標完又回到 revert --batch 的命名空間、之後被整批撤
    r6 = run(v, "about-code", "restamp", "Systems/R1", "--by", "batch-2026-08-23")
    check("★--by batch-* 擋下 rc2(會被 revert 誤撤)★", r6.returncode == 2 and "batch-" in r6.stderr, f"rc={r6.returncode} {r6.stderr[-150:]}")
    r7 = run(v, "about-code", "restamp", "Systems/不存在")
    check("找不到節點:訊息回顯使用者打的名字,不印 None", r7.returncode == 2 and "不存在" in r7.stderr and "None" not in r7.stderr, r7.stderr[-150:])


def t_about_code_migrate_stamp():
    """★83 篇存量遷移:用標註當時 commit 的正文算雜湊,不用現在的★(Codex r3 f2 blocker:現在正文=橡皮章)。

    migrate-stamp --at <commit>:對 batch-* 兩段式節點,git show <commit>:<path> 取當時正文算第三段,
    第一、二段不動。標完之後改過正文的,寫入後自然跟現在雜湊對不上 → doctor 列給人核。
    翻紅釘:把 git show 換成讀現在的檔 → 「改過的那篇第三段≠現在雜湊」翻紅。"""
    import subprocess as _sp, tempfile as _tf, os as _os
    from pathlib import Path as _P
    m = _load_lumos_module()
    root = _P(_tf.mkdtemp(prefix="mig-")); _sp.run(["git", "init", "-q", str(root)], check=True)
    kg = root / "docs" / "k" / "Systems"; kg.mkdir(parents=True)
    genv = {**_os.environ, "GIT_COMMITTER_DATE": "2026-08-23T22:00:00", "GIT_AUTHOR_DATE": "2026-08-23T22:00:00"}
    def commit(msg):
        _sp.run(["git", "add", "-A"], cwd=str(root), check=True)
        _sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", msg, "--no-verify"], cwd=str(root), check=True, env=genv)
    fm = "---\ntype: system\nstatus: done\nabout_code:\n  - scripts/lumos\nabout_code_stamp: batch-2026-08-23/2026-08-23\n---\n"
    (kg / "未改.md").write_text(fm + "# 未改\n舊正文\n", encoding="utf-8")
    (kg / "有改.md").write_text(fm + "# 有改\n舊正文\n", encoding="utf-8")
    (kg / "人工.md").write_text(fm.replace("batch-2026-08-23", "claude") + "# 人工\n", encoding="utf-8")
    commit("label time")
    at = _sp.run(["git", "rev-parse", "HEAD"], cwd=str(root), capture_output=True, text=True).stdout.strip()
    old_hash_changed = m.note_body_hash(root / "docs" / "k", "Systems/有改.md")
    (kg / "有改.md").write_text(fm + "# 有改\n新正文\n", encoding="utf-8")   # 標完之後改了(未 commit)
    r = _sp.run([sys.executable, GRAPHCTL, "--vault", str(root / "docs" / "k"), "about-code", "migrate-stamp", "--at", at, "--repo", str(root)], capture_output=True, text=True)
    check("migrate rc0", r.returncode == 0, r.stderr[-300:])
    env = m.Env(root / "docs" / "k")
    s_un = str(env.notes["Systems/未改.md"].fields.get("about_code_stamp")).split("/")
    s_ch = str(env.notes["Systems/有改.md"].fields.get("about_code_stamp")).split("/")
    check("未改:第三段=現在雜湊", len(s_un) == 3 and s_un[2] == m.note_body_hash(root / "docs" / "k", "Systems/未改.md"), "/".join(s_un))
    check("★有改:第三段=標註當時雜湊,≠現在雜湊(之後 doctor 會列它)★", len(s_ch) == 3 and s_ch[2] == old_hash_changed and s_ch[2] != m.note_body_hash(root / "docs" / "k", "Systems/有改.md"), "/".join(s_ch))
    check("第一、二段不動(仍是 batch)", s_un[0] == "batch-2026-08-23" and s_un[1] == "2026-08-23", "/".join(s_un))
    check("人工修正過的(claude/)不動", str(env.notes["Systems/人工.md"].fields.get("about_code_stamp")) == "claude/2026-08-23", str(env.notes["Systems/人工.md"].fields.get("about_code_stamp")))
    r2 = _sp.run([sys.executable, GRAPHCTL, "--vault", str(root / "docs" / "k"), "about-code", "migrate-stamp", "--at", at, "--repo", str(root)], capture_output=True, text=True)
    check("再跑一次:已三段式的跳過,rc0 冪等", r2.returncode == 0 and "0 篇" in r2.stdout, r2.stdout[-200:])


def _about_impact_fixture(prefix="gctl-about-"):
    """#4 專用 fixture:git repo + 三篇 pinned(兩合約 direct + 一事故)+ 一篇 free(indirect)+ 一篇有 about 欄不含目標。
    ★cmd_impact 不吃 --vault,靠 --repo/cwd 找 vault★(std-r3 s2f1)——一律 cwd=root 跑。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix=prefix))
    def g(*a): sp.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("init", "-q"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    v = root / "docs" / "z-knowledge"
    for d in ("Systems", "Issues", "MOC"): (v / d).mkdir(parents=True)
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    def note(rel, fm, body):
        (v / rel).write_text("---\n" + fm + "\n---\n" + body, encoding="utf-8")
    # 兩篇含合約 direct:A 有 about 命中,B 沒 about 欄;名字讓 B 原序在前(A 要靠 about 才排前)
    note("Systems/A-about.md", "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ A [test:X]\nabout_code:\n  - src/svc.py\nabout_code_stamp: claude/2026-08-24/PLACEHOLDER", "# A\n實作在 `src/svc.py`。\n")
    note("Systems/0-B-plain.md", "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ B [test:Y]", "# B\n`src/svc.py` 也在這。\n")
    # 有欄但不含目標(事故類,靠事故路徑保送)
    note("Issues/SQL注入.md", "type: issue\nstatus: open\npitfall_when:\n  - \"content:SELECT.*FROM\"\nabout_code:\n  - src/other.py\nabout_code_stamp: claude/2026-08-24/PLACEHOLDER\nsummary: |-\n  FLAG:TECHNICAL", "# SQL\n坑。\n")
    # free(無合約 direct):about 命中也不該升固定席
    note("Systems/Free.md", "type: system\nstatus: done\nsummary: |-\n  KEY:普通\nabout_code:\n  - src/svc.py\nabout_code_stamp: claude/2026-08-24/PLACEHOLDER", "# Free\n提到 `src/svc.py`。\n")
    (root / "src").mkdir(); (root / "src" / "svc.py").write_text("def save(x):\n    pass\n", encoding="utf-8")
    # 把 PLACEHOLDER 換成真雜湊
    m = _load_lumos_module()
    for rel in ("Systems/A-about.md", "Issues/SQL注入.md", "Systems/Free.md"):
        pth = v / rel; txt = pth.read_text(encoding="utf-8")
        pth.write_text(txt.replace("PLACEHOLDER", m.note_body_hash(v, rel)), encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "init")
    return root, v


def t_impact_about_hit():
    """★#4:impact 讀 about_code——只加分不降級、排前排、事故永遠最前、過期不信、總開關、巨檔門檻★
    (about-code-impl-std 三輪折入版;計劃 Projects/固定席扇出降權_計劃)。
    翻紅釘:拿掉 stable sort → ①「排在非事故 pins 首位」翻紅。
    ★2026-09-12 起這一段只驗「家那條旋鈕關掉」時的舊行為★(推筆記認家 [S2][S7][S9]):
    旋鈕開著時舊的「關於命中」整段不跑,改由「確認過的家」保送——旋鈕開著的行為在本函式尾段另外驗。"""
    import subprocess as sp, json, os as _os
    root, v = _about_impact_fixture()
    def lum(*a, env_extra=None, stdin=None):
        e = {**_os.environ, "LUMOS_IMPACT_HOME": "0", **(env_extra or {})}
        r = sp.run([sys.executable, GRAPHCTL, *a], capture_output=True, text=True, cwd=root, input=stdin, env=e)
        return r, (json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else None)
    payload = json.dumps({"query": "def save(x): q='SELECT id FROM t'", "prospective": {"src/svc.py": "def save(x):\n    q='SELECT id FROM t'\n"}})
    r, d = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload)
    check("rc0", r.returncode == 0, r.stderr[-300:])
    pins = [x for x in d["results"] if x.get("pinned")]
    names = [x["node"] for x in pins]
    a = next((x for x in pins if "A-about" in x["node"]), None)
    check("①A(合約 direct,about 命中)仍 pinned 且 about_hit", a is not None and a.get("about_hit") is True, str(pins)[:300])
    inc_idx = [i for i, x in enumerate(pins) if x["kind"] == "incident"]
    non_inc = [x for x in pins if x["kind"] != "incident"]
    check("★⑩事故 pin 永遠在最前(即使不帶 about)★", inc_idx == list(range(len(inc_idx))), str(names))
    check("★①A 排在非事故 pins 首位(B 原序在前但沒 about)★", non_inc and "A-about" in non_inc[0]["node"], str(names))
    check("⑦direct 候選既有 hit 欄沒被蓋掉", a.get("hit") in ("body-inline-code", "basename-match"), str(a))
    sql = next((x for x in pins if "SQL" in x["node"]), None)
    check("有欄不含目標(事故)→ 仍 pinned、無 about_hit 鍵", sql is not None and "about_hit" not in sql, str(sql))
    free = next((x for x in d["results"] if "Free" in x["node"]), None)
    check("★⑨free 候選 about 命中 → 仍 free(不是第四條入口)★", free is not None and not free.get("pinned"), str(free))
    # ②③⑧ knob=0:無 about_hit 鍵,pinned 判定逐 byte 相同,pins 序列=原序(B 在 A 前)
    r0, d0 = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload, env_extra={"LUMOS_IMPACT_ABOUT": "0"})
    check("⑧knob=0 → 任一項無 about_hit 鍵", all("about_hit" not in x for x in d0["results"]), str(d0["results"])[:200])
    strip = lambda rs: [{k: v for k, v in x.items() if k != "about_hit"} for x in rs]
    check("★②pinned 判定與 knob=0 逐 byte 相同(只差排序與鍵)★", sorted(json.dumps(x, sort_keys=True) for x in strip(d["results"])) == sorted(json.dumps(x, sort_keys=True) for x in d0["results"]), "")
    p0 = [x["node"] for x in d0["results"] if x.get("pinned") and x["kind"] != "incident"]
    check("⑧knob=0 pins 序列=三軸原序(B 在 A 前)", p0 and "0-B-plain" in p0[0], str(p0))
    # ④過期:正文改一字(不 commit)→ 視同無欄
    pa = v / "Systems" / "A-about.md"; pa.write_text(pa.read_text(encoding="utf-8") + "改了\n", encoding="utf-8")
    r4, d4 = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload)
    a4 = next(x for x in d4["results"] if "A-about" in x["node"])
    check("★④正文改一字(未 commit)→ 過期,無 about_hit、仍 pinned★", "about_hit" not in a4 and a4.get("pinned"), str(a4))
    # ⑬ 只改 frontmatter → 不過期(先把正文還原)
    pa.write_text(pa.read_text(encoding="utf-8").replace("改了\n", ""), encoding="utf-8")
    sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "set", "Systems/A-about", "updated", "2026-08-24"], capture_output=True)
    r13, d13 = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload)
    check("⑬只改 frontmatter → 仍 about_hit", next(x for x in d13["results"] if "A-about" in x["node"]).get("about_hit") is True, "")
    # ★旋鈕開著(預設)★:換成家那條——兩篇的正文都用反引號寫了 src/svc.py,都是確認過的家
    rh, dh = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload,
                 env_extra={"LUMOS_IMPACT_HOME": "1"})
    byh = {x["node"]: x for x in dh["results"]}
    free_h = next(x for k, x in byh.items() if "Free" in k)
    check("★旋鈕開著:確認過的家升成必推(這正是舊制刻意不做、本案翻案的那條)★",
          free_h.get("pinned") and free_h.get("home"), str(free_h))
    check("旋鈕開著:舊的 about 命中鍵整段不出現", all("about_hit" not in x for x in dh["results"]), str(dh["results"])[:200])
    pins_h = [x for x in dh["results"] if x["pinned"]]
    inc_h = [i for i, x in enumerate(pins_h) if x["kind"] == "incident"]
    check("旋鈕開著:事故仍永遠最前", inc_h == list(range(len(inc_h))), str([x["node"] for x in pins_h]))
    non_inc_h = [x for x in pins_h if x["kind"] != "incident"]
    check("旋鈕開著:家排在非事故必推項的最前面", non_inc_h and non_inc_h[0].get("home"), str([x["node"] for x in non_inc_h]))
    # ④b 舊格式(兩段)→ 視同無欄
    sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "set", "Systems/A-about", "about_code_stamp", "batch-2026-08-23/2026-08-23"], capture_output=True)
    _, d4b = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload)
    check("④b stamp 無第三段 → 無 about_hit", "about_hit" not in next(x for x in d4b["results"] if "A-about" in x["node"]), "")
    sp.run([sys.executable, GRAPHCTL, "about-code", "restamp", "Systems/A-about", "--repo", str(root)], capture_output=True, cwd=root)
    sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "about-code", "restamp", "Systems/A-about"], capture_output=True)
    # ⑫ --incidents-only → 無 about_hit 鍵
    _, d12 = lum("impact", "--file", "src/svc.py", "--ranked", "--incidents-only", "--stdin-payload", "--json", stdin=payload)
    check("⑫--incidents-only → 任一項無 about_hit 鍵", d12 is not None and all("about_hit" not in x for x in d12["results"]), str(d12)[:200])
    # ⑪ about_code 存成純量字串 → 仍命中
    pa.write_text(pa.read_text(encoding="utf-8").replace("about_code:\n  - src/svc.py", "about_code: src/svc.py"), encoding="utf-8")
    sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "about-code", "restamp", "Systems/A-about"], capture_output=True)
    _, d11 = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload)
    check("★⑪about_code 純量字串 → 仍命中(as_list)★", next(x for x in d11["results"] if "A-about" in x["node"]).get("about_hit") is True, str(d11["results"])[:300])
    # code-loop r1 s1f3:值寫成 ./src/svc.py 也要對得上
    pa.write_text(pa.read_text(encoding="utf-8").replace("about_code: src/svc.py", "about_code: ./src/svc.py"), encoding="utf-8")
    sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "about-code", "restamp", "Systems/A-about"], capture_output=True)
    _, d14 = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload)
    check("⑭about_code 值帶 ./ 前綴 → 仍命中", next(x for x in d14["results"] if "A-about" in x["node"]).get("about_hit") is True, "")
    # ⑮ 值寫成 src/../src/svc.py 也要對得上:排序這一側跟寫入側用同一個路徑正規化(2026-09-10 代碼審 r3 整合席)
    pa.write_text(pa.read_text(encoding="utf-8").replace("about_code: ./src/svc.py", "about_code: src/../src/svc.py"), encoding="utf-8")
    sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "about-code", "restamp", "Systems/A-about"], capture_output=True)
    _, d15 = lum("impact", "--file", "src/svc.py", "--ranked", "--stdin-payload", "--json", stdin=payload)
    check("⑮about_code 值帶 ../ 繞一圈 → 仍命中", next(x for x in d15["results"] if "A-about" in x["node"]).get("about_hit") is True, "")


def t_impact_about_giant_file():
    """★⑤巨檔門檻:目標檔被 ≥ LUMOS_IMPACT_ABOUT_MAX(預設 8)篇 about 命中 → 本次關閉 about 加分★(獨立 vault,s2 要求)。"""
    import subprocess as sp, json, os as _os
    root, v = _about_impact_fixture(prefix="gctl-giant-")
    m = _load_lumos_module()
    for i in range(8):
        rel = f"Systems/G{i}.md"
        (v / rel).write_text(f"---\ntype: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ G{i} [test:G]\nabout_code:\n  - src/svc.py\nabout_code_stamp: claude/2026-08-24/x\n---\n# G{i}\n`src/svc.py`。\n", encoding="utf-8")
        txt = (v / rel).read_text(encoding="utf-8"); (v / rel).write_text(txt.replace("/x\n", "/" + m.note_body_hash(v, rel) + "\n"), encoding="utf-8")
    def lum(env=None):
        # 舊制的「about 只加分不當入口」由旋鈕關掉家之後才看得到(推筆記認家 [S9]:旋鈕開著時舊那條整段不跑)
        e = {"LUMOS_IMPACT_HOME": "0", **(env or {})}
        r = sp.run([sys.executable, GRAPHCTL, "impact", "--file", "src/svc.py", "--ranked", "--json"], capture_output=True, text=True, cwd=root, env={**_os.environ, **e})
        return json.loads(r.stdout.strip().splitlines()[-1])
    d = lum()
    check("★⑤≥8 篇命中 → 全部無 about_hit(門檻關閉)★", all("about_hit" not in x for x in d["results"]), str([x["node"] for x in d["results"] if x.get("about_hit")]))
    d2 = lum({"LUMOS_IMPACT_ABOUT_MAX": "100"})
    check("門檻調高 → 有 about_hit", any(x.get("about_hit") for x in d2["results"]), "")
    d3 = lum({"LUMOS_IMPACT_HOME": "1"})
    check("★旋鈕開著時同一道大檔門檻照樣擋:8 篇家一篇都不當入口★",
          all(x.get("kind") != "home" for x in d3["results"]),
          str([x["node"] for x in d3["results"] if x.get("kind") == "home"]))


def t_doctor_about_code_expiry():
    """★#6:doctor 另開迴圈(Check S2)列「about_code 標了之後正文又改過」的節點★——全 type、跳過作廢、
    舊格式另列、受總開關;warn_soft 不擋、不計 issues;訊息先叫人看標籤對不對,不把 restamp 當萬靈丹。
    翻紅釘:把雜湊比對改成恆 False → ①翻紅。"""
    import os as _os
    m = _load_lumos_module(); v = mkvault()
    def mk(rel, extra_fm, body, stamp_hash=True):
        write(v, rel, "type: " + ("issue" if rel.startswith("Issues") else "system") + "\nstatus: done\nabout_code:\n  - scripts/lumos\n" + extra_fm, body=body)
        if stamp_hash:
            h = m.note_body_hash(v, rel)
            run(v, "set", rel[:-3], "about_code_stamp", f"claude/2026-08-24/{h}")
    mk("Issues/改過.md", "", "# 改過\n舊\n"); (v / "Issues" / "改過.md").write_text((v / "Issues" / "改過.md").read_text(encoding="utf-8") + "新\n", encoding="utf-8")
    mk("Systems/沒改.md", "", "# 沒改\n")
    mk("Systems/只改欄位.md", "", "# 欄位\n"); run(v, "set", "Systems/只改欄位", "updated", "2026-08-25")
    mk("Systems/舊格式.md", "about_code_stamp: batch-2026-08-23/2026-08-23", "# 舊\n", stamp_hash=False)
    mk("Systems/壞雜湊.md", "about_code_stamp: claude/2026-08-24/notahexvalue", "# 壞\n", stamp_hash=False)
    mk("Systems/作廢.md", "", "# 作廢\n舊\n"); run(v, "set", "Systems/作廢", "status", "superseded"); (v / "Systems" / "作廢.md").write_text((v / "Systems" / "作廢.md").read_text(encoding="utf-8") + "新\n", encoding="utf-8")
    write(v, "Systems/無stamp.md", "type: system\nstatus: done", body="# 無\n")
    r = run(v, "doctor")
    def s2(txt):
        i = txt.find("語意「關於」標籤"); j = txt.find("\n\n", i)
        return txt[i:j if j > 0 else None]
    out = s2(r.stdout)
    check("①issue 類正文改了 → 列", "改過" in out and "標了之後正文又改過" in out, out[-800:])
    check("②沒改不列", "沒改.md" not in out, "")
    check("③無 stamp 不列", "無stamp" not in out, "")
    check("④⑦舊格式/壞雜湊 → 列為舊格式", "舊格式.md" in out and "壞雜湊.md" in out and "舊格式" in out, out[-600:])
    check("⑤只改 frontmatter → 不列", "只改欄位" not in out, "")
    check("⑨作廢節點不列", "作廢.md" not in out, "")
    check("訊息先叫人看標籤、提 restamp", "還對不對" in out and "restamp" in out, out[-600:])
    check("不計 issues(doctor rc0)", r.returncode == 0, f"rc={r.returncode}")
    import subprocess as _sp
    r0 = _sp.run([sys.executable, GRAPHCTL, "--vault", str(v), "doctor"], capture_output=True, text=True, env={**_os.environ, "LUMOS_IMPACT_ABOUT": "0"})
    check("⑥設了 LUMOS_IMPACT_ABOUT=0 也照查、照列(那個設定只管波及查詢的排序)", s2(r0.stdout) == out and "改過.md" in out, s2(r0.stdout)[-400:])


def t_loop_disposal_zero_findings():
    """★零發現的乾淨輪,處置閘要能過★(2026-08-24 code-out-top3 實踩:record 說「沒發現別帶處置選項」、
    disposal 閘又要求「無處置帳 ✗」——兩邊打架,乾淨輪永遠過不了。手冊語意=「每個發現都有去向即過」,
    零發現視同全處置(vacuous),這是閘漏了 findings=0 分支的 bug 不是語意變更。
    翻紅釘:把空輪分支拿掉 → 第 2 條翻紅。
    編號帶 code- 前綴(2026-09-09):條款綁定閘當日生效後,設計審拿 .patch 當審材會被那一步擋(這裡審的是空輪語意不是條款),code 迴圈那一步跳過。"""
    import subprocess as sp, hashlib, tempfile
    v = mkvault()
    spec = Path(tempfile.mkdtemp(prefix="zf-")) / "spec.patch"
    spec.write_text("diff --git a/x b/x\n+clean\n", encoding="utf-8")
    rpt = spec.parent / "r1-s1.md"; rpt.write_text("severity: clean\n# clean\n已讀,無 finding\n", encoding="utf-8")
    sha = hashlib.sha256(spec.read_bytes()).hexdigest()
    r = run(v, "canary", "record", "none", "--loop", "code-zf-loop", "--round", "r1", "--auditor", "s1",
            "--severity", "clean", "--findings", "0", "--report", str(rpt), "--snapshot", str(spec),
            "--spec", str(spec), "--reviewed", sha, "--scope-lines", "2", "--tier", "standard")
    check("clean 輪記帳 rc0", r.returncode == 0, r.stderr[-200:])
    g = run(v, "loop", "status", "code-zf-loop", "--disposal", "--spec", str(spec), "--repo", str(v))
    check("★零發現輪處置閘 PASS(vacuous:沒有發現=每個發現都有去向)★", g.returncode == 0 and "PASS" in g.stdout, g.stdout[-300:] + g.stderr[-200:])
    check("訊息講明是零發現空輪", "0 條發現" in g.stdout or "零發現" in g.stdout or "無發現" in g.stdout, g.stdout[-300:])
    # r1 blocker 折入:空輪不准跳過留痕重驗;橫幅不准宣稱沒做的「引句全錨定」
    check("★空輪仍跑全席留痕重驗★", "留痕: ✓" in g.stdout, g.stdout[-400:])
    check("★空輪橫幅不宣稱引句全錨定(沒驗的不寫)★", "引句全錨定" not in g.stdout and ("引句" in g.stdout), g.stdout[-300:])
    import shutil as _sh
    hid = spec.parent / "hidden"; _sh.move(str(rpt), str(hid))
    g3 = run(v, "loop", "status", "code-zf-loop", "--disposal", "--spec", str(spec), "--repo", str(v))
    _sh.move(str(hid), str(rpt))
    check("★空輪留痕檔被刪 → FAIL(不是免驗通行證)★", g3.returncode != 0 and "留痕" in g3.stdout, g3.stdout[-300:])
    # r1 f2:帳上 findings 手改成壞值 → fail-closed rc2,不 traceback
    lp = v.parent / ".canary-log.jsonl"
    check("前置:找得到帳本", lp.exists(), str(lp))
    orig = lp.read_text(encoding="utf-8")
    lp.write_text(orig.replace('"findings": 0', '"findings": "x"', 1), encoding="utf-8")
    g4 = run(v, "loop", "status", "code-zf-loop", "--disposal", "--spec", str(spec), "--repo", str(v))
    lp.write_text(orig, encoding="utf-8")
    check("★findings 壞值 → rc2 擋下、不 traceback★", g4.returncode == 2 and "Traceback" not in g4.stderr and ("壞" in g4.stderr or "手改" in g4.stderr or "格式" in g4.stderr), f"rc={g4.returncode} {g4.stderr[-250:]}")
    # 反向:有發現卻沒處置帳,仍要 FAIL(不能被空輪分支放水)
    rpt2 = spec.parent / "r1-s1b.md"; rpt2.write_text("severity: major\nseverity: major\n甲\nseverity: major\n乙\n", encoding="utf-8")
    r2 = run(v, "canary", "record", "none", "--loop", "code-zf-loop2", "--round", "r1", "--auditor", "s1",
             "--severity", "major", "--findings", "2", "--report", str(rpt2), "--snapshot", str(spec),
             "--spec", str(spec), "--reviewed", sha, "--scope-lines", "2", "--tier", "standard")
    g2 = run(v, "loop", "status", "code-zf-loop2", "--disposal", "--spec", str(spec), "--repo", str(v))
    check("★有發現沒處置帳 → 照樣 FAIL★", g2.returncode != 0 and "FAIL" in g2.stdout, g2.stdout[-200:])


def _hardpin_fixture(prefix="gctl-hp-"):
    """pin-denoise-a-v4 fixture:目標檔 src/svc.py;三種 indirect 鄰居(INVARIANT/RISK·守衛面/無合約)
    +一個 direct 合約+一個事故。indirect 靠「hub 筆記提到檔案、鄰居 wikilink hub」構圖(hop1)。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix=prefix))
    def g(*a): sp.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("init", "-q"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    v = root / "docs" / "z-knowledge"
    for d in ("Systems", "Issues", "MOC"): (v / d).mkdir(parents=True)
    (v / "MOC" / "i.md").write_text("---\ntype: moc\n---\n", encoding="utf-8")
    def note(rel, fm, body):
        (v / rel).write_text("---\n" + fm + "\n---\n" + body, encoding="utf-8")
    note("Systems/Hub.md", "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ hub [test:X]", "# Hub\n實作在 `src/svc.py`。\n")
    note("Systems/Inv1.md", "type: system\nstatus: done\nsummary: |-\n  KEY:★INVARIANT★ inv [test:Y]", "# Inv1\n[[Systems/Hub]]\n")
    note("Systems/Irr1.md", "type: system\nstatus: done\nsummary: |-\n  KEY:★IRREVERSIBLE★ irr [test:Z]", "# Irr1\n[[Systems/Hub]]\n")
    note("Systems/Risk1.md", "type: system\nstatus: done\ntags:\n  - risk/守衛面\nsummary: |-\n  KEY:守衛", "# Risk1\n[[Systems/Hub]]\n")
    note("Systems/Risk2.md", "type: system\nstatus: done\ntags:\n  - risk/守衛面\nsummary: |-\n  KEY:守衛二", "# Risk2\n[[Systems/Hub]]\n")
    note("Systems/Plain.md", "type: system\nstatus: done\nsummary: |-\n  KEY:普通", "# Plain\n[[Systems/Hub]]\n")
    note("Issues/事故.md", "type: issue\nstatus: open\npitfall_when:\n  - \"content:DANGER\"\nsummary: |-\n  FLAG:TECHNICAL", "# 事故\n坑。\n")
    (root / "src").mkdir(); (root / "src" / "svc.py").write_text("def save(x):\n    pass\n", encoding="utf-8")
    g("add", "-A"); g("commit", "-qm", "init")
    return root, v


def t_impact_hard_pin_lane():
    """★pin-denoise-a-v4:硬合約保送+參考道★(計劃 Projects/固定席降噪A層_計劃,四輪設計審收斂版)。
    預設(2026-08-24 考卷轉正=1):indirect hop≤1 只有 INVARIANT/IRREVERSIBLE 保送;RISK 類降入 JSON 獨立頂層鍵 lane
    (不進 results),score=R 公式、cap LUMOS_IMPACT_LANE_N、meta lane/lane_truncated。knob=0 逃生:輸出與舊制逐 byte 同、無 lane 鍵。
    翻紅釘:拿掉 lane 收集 → ③翻紅。"""
    import subprocess as sp, json, os as _os
    root, v = _hardpin_fixture()
    def lum(env_extra=None, *extra):
        r = sp.run([sys.executable, GRAPHCTL, "impact", "--file", "src/svc.py", "--ranked", "--json", *extra],
                   capture_output=True, text=True, cwd=root, env={**_os.environ, **(env_extra or {})})
        return r, json.loads(r.stdout.strip().splitlines()[-1])
    r0, d0 = lum({"LUMOS_IMPACT_HARD_PIN": "0"})   # 逃生臂(2026-08-24 轉正後預設=1)
    check("①knob=0 逃生:無 lane 鍵(條件鍵兩態)、行為=舊制", "lane" not in d0, str(list(d0)))
    risk_pinned0 = [x for x in d0["results"] if "Risk" in x["node"] and x.get("pinned")]
    check("前置:舊制 RISK indirect 是固定席", len(risk_pinned0) == 2, str(d0["results"])[:300])
    r1, d1 = lum()   # 預設臂=硬合約保送開
    check("②knob=1:RISK 類不再 pinned、不在 results", all("Risk" not in x["node"] for x in d1["results"] if x.get("pinned")) and all("Risk" not in x["node"] for x in d1["results"]), str([x["node"] for x in d1["results"]]))
    check("③★被降者在 JSON 頂層 lane 鍵★", "lane" in d1 and {x["node"] for x in d1["lane"]} == {"Systems/Risk1.md", "Systems/Risk2.md"}, str(d1.get("lane")))
    check("④INVARIANT+IRREVERSIBLE indirect 仍保送;事故不受影響", any("Inv1" in x["node"] and x.get("pinned") for x in d1["results"]) and any("Irr1" in x["node"] and x.get("pinned") for x in d1["results"]), str([x["node"] for x in d1["results"] if x.get("pinned")]))
    check("lane 項欄位:lane 標記/pinned False/kind 保留 indirect/score 是 R 公式非 0.70", all(x.get("lane") == "soft-guard" and x.get("pinned") is False and x.get("kind") == "indirect" and x.get("score") != 0.7 for x in d1["lane"]), str(d1["lane"]))
    check("meta 計數", d1["meta"].get("lane") == 2 and d1["meta"].get("lane_truncated") == 0, str(d1["meta"]))
    # free 集不動:knob=0/1 的 results 逐 byte 同(除 RISK pinned 項移除外——直接比 free 部分)
    free0 = [x for x in d0["results"] if not x.get("pinned")]
    free1 = [x for x in d1["results"] if not x.get("pinned")]
    check("⑤free 集合與排序完全不動(逐 byte)", json.dumps(free0, sort_keys=True) == json.dumps(free1, sort_keys=True), "")
    # cap
    r2, d2 = lum({"LUMOS_IMPACT_HARD_PIN": "1", "LUMOS_IMPACT_LANE_N": "1"})
    check("⑥cap=1:lane 1 條、lane_truncated=1;JSON=同一份(無另一口徑)", len(d2["lane"]) == 1 and d2["meta"]["lane_truncated"] == 1, str(d2["meta"]))
    # ⑭ lane 集 ⊆ 改前 pinned 集(降級不生新候選——消融閘安全論證的機械釘)
    pinned0 = {x["node"] for x in d0["results"] if x.get("pinned")}
    check("★⑭lane ⊆ 改前 pinned(不生新未標候選)★", {x["node"] for x in d1["lane"]} <= pinned0, str(pinned0))
    # 人讀分支不炸
    r3 = sp.run([sys.executable, GRAPHCTL, "impact", "--file", "src/svc.py", "--ranked"], capture_output=True, text=True, cwd=root, env={**_os.environ, "LUMOS_IMPACT_HARD_PIN": "1"})
    check("⑦人讀分支不 KeyError 且有守衛面參考小節", r3.returncode == 0 and "守衛面參考" in r3.stdout, r3.stdout[-300:] + r3.stderr[-200:])
    # diff 聚合不含 lane(code-r1 s1f3:工作樹要真的髒,否則 files=[] 空集恆真=假綠)
    (root / "src" / "svc.py").write_text("def save(x):\n    return x\n", encoding="utf-8")
    r4 = sp.run([sys.executable, GRAPHCTL, "impact", "--diff", "HEAD", "--json"], capture_output=True, text=True, cwd=root, env={**_os.environ, "LUMOS_IMPACT_HARD_PIN": "1"})
    d4 = json.loads(r4.stdout.strip().splitlines()[-1])
    check("⑧前置:diff 非空(防空集恆真)", d4.get("files"), str(d4)[:150])
    check("⑧--diff 聚合不含 lane 節點", d4["results"] and all("Risk" not in x.get("node", "") for x in d4["results"]), str(d4)[:200])


def t_git_last_change_dates_batch():
    """★一次 git log 拿全庫每個檔的最後改動日期★(工具清單 #5;★原為 about_code 過期判準的材料,2026-08-24 該判準改記正文雜湊後本函式暫無呼叫者,保留★)。

    design-loop about-code-field r3 實測:逐篇 `git log -1 -- <檔>` 83 次 5.3s,批次 0.22s,
    差 18 倍;且 vault 檔名幾乎全中文,不加 `-c core.quotepath=false` 輸出是八進位跳脫、對不回路徑。
    翻紅釘:①拿掉 quotepath 旗標 → 第 2 條翻紅 ②改成逐檔呼叫 → 第 4 條(呼叫次數)翻紅。"""
    import subprocess as _sp, tempfile as _tf
    from pathlib import Path as _P
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location("lumos_gd", GRAPHCTL, loader=SourceFileLoader("lumos_gd", GRAPHCTL))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

    root = _P(_tf.mkdtemp(prefix="gd-"))
    _sp.run(["git", "init", "-q", str(root)], check=True)
    kg = root / "docs" / "x-knowledge" / "Systems"; kg.mkdir(parents=True)
    def commit(name, date):
        (kg / name).write_text(f"# {name}\n{date}\n", encoding="utf-8")   # 內容帶日期,每次 commit 都有 diff
        _sp.run(["git", "add", "-A"], cwd=str(root), check=True)
        _sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", name, "--no-verify"],
                cwd=str(root), check=True, env={**__import__("os").environ, "GIT_COMMITTER_DATE": f"{date}T12:00:00", "GIT_AUTHOR_DATE": f"{date}T12:00:00"})
    commit("英文.md", "2026-08-01")
    commit("中文檔名測試.md", "2026-08-10")
    commit("英文.md", "2026-08-20")          # 再改一次,日期要是最新的

    dates = m.git_last_change_dates(root, root / "docs" / "x-knowledge")
    check("回 dict", isinstance(dates, dict), type(dates).__name__)
    check("★中文檔名對得回(quotepath 旗標)★", "Systems/中文檔名測試.md" in dates, str(list(dates)[:4]))
    check("英文檔取最新一次改動日期", dates.get("Systems/英文.md") == "2026-08-20", str(dates.get("Systems/英文.md")))
    check("中文檔日期正確", dates.get("Systems/中文檔名測試.md") == "2026-08-10", str(dates.get("Systems/中文檔名測試.md")))
    # 只准呼叫 git 一次:用 PATH 上的假 git 計數
    import os as _os
    shim = _P(_tf.mkdtemp(prefix="gitshim-")); cnt = shim / "count"
    (shim / "git").write_text(f"#!/bin/sh\necho x >> {cnt}\nexec /usr/bin/git \"$@\"\n", encoding="utf-8"); (shim / "git").chmod(0o755)
    real_git = _sp.run(["which", "git"], capture_output=True, text=True).stdout.strip()
    (shim / "git").write_text(f"#!/bin/sh\necho x >> {cnt}\nexec {real_git} \"$@\"\n", encoding="utf-8")
    old = _os.environ.get("PATH", ""); _os.environ["PATH"] = f"{shim}:{old}"
    m._GIT_DATES_CACHE.clear()     # 第一次呼叫已快取;要數的是「冷呼叫幾次 git」
    try:
        m.git_last_change_dates(root, root / "docs" / "x-knowledge")
    finally:
        _os.environ["PATH"] = old
    n = len(cnt.read_text().splitlines()) if cnt.exists() else 0
    check("★整個 vault 只呼叫 git 一次(不是逐檔)★", n == 1, f"呼叫了 {n} 次")
    # git 缺席/失敗 → 回空 dict 不炸(fail-open,呼叫端退回 updated 欄位)
    nogit = _P(_tf.mkdtemp(prefix="nogit-")) / "docs" / "y-knowledge"; nogit.mkdir(parents=True)
    check("不是 git repo → 回空 dict 不炸", m.git_last_change_dates(nogit.parent.parent, nogit) == {}, "")


def t_remove_scalar_field():
    """★純量欄位可以整個拿掉★:`lumos remove <節點> <key>`(不帶 value)。

    2026-08-23 design-loop about-code-field r3 抓到:回滾要「刪 stamp」,但 cmd_set 只能覆寫、
    edit_fm_remove 對非 list 直接 raise——純量欄位沒有刪除原語,回滾最後一步是空的。
    設計:不加新子命令,remove 對純量=省略 value 即整欄拿掉(一個指令學一次)。
    ★守衛★:type/status/created 是筆記骨架,刪了 lint/doctor 全炸——硬擋 rc2。
    翻紅釘:把 cmd_remove 的純量分支拿掉 → 第 1、2 條翻紅。"""
    v = mkvault()
    write(v, "Systems/S.md", "type: system\nstatus: done\nself_audit: sonnet/2026-08-23\nregen: yes")
    r = run(v, "remove", "Systems/S", "self_audit")
    check("★純量欄省略 value → 整欄拿掉,rc0★", r.returncode == 0, r.stderr[-200:])
    txt = (v / "Systems" / "S.md").read_text(encoding="utf-8")
    check("檔案裡 self_audit 那行消失", "self_audit" not in txt, txt[:200])
    check("其他欄位原封不動", "regen: yes" in txt and "status: done" in txt, txt[:200])
    # 守衛:骨架欄位不准刪
    r2 = run(v, "remove", "Systems/S", "type")
    check("★type 不准刪,rc2★", r2.returncode == 2 and "骨架" in r2.stderr, f"rc={r2.returncode} {r2.stderr[-150:]}")
    check("擋下時檔案沒動", "type: system" in (v / "Systems" / "S.md").read_text(encoding="utf-8"))
    # 不存在的欄位
    r3 = run(v, "remove", "Systems/S", "self_audit")
    check("欄位已不在 → rc2 講清楚", r3.returncode == 2, r3.stderr[-150:])
    # list 欄位省略 value 不准(避免誤刪整個 verified_by)
    write(v, "Systems/T.md", "type: system\nstatus: done\nverified_by:\n  - \"[[Verification/x]]\"")
    r4 = run(v, "remove", "Systems/T", "verified_by")
    check("★清單欄位省略 value 不准整欄刪(要逐值),rc2★", r4.returncode == 2, r4.stderr[-150:])

    # 工具清單 #1:about_code / about_code_stamp 進白名單——append/set/remove 三條路都要通
    write(v, "Systems/A.md", "type: system\nstatus: done")
    # 2026-09-10 起 append about_code 會檢查路徑要真的存在於 repo(代碼審 r1),先把那支檔放好
    _repo = Path(v).resolve().parent
    (_repo / "scripts").mkdir(exist_ok=True)
    (_repo / "scripts" / "lumos").write_text("# lumos\n", encoding="utf-8")
    ra = run(v, "append", "Systems/A", "about_code", "scripts/lumos")
    check("about_code 進 LIST_KEYS:append rc0", ra.returncode == 0, ra.stderr[-150:])
    rs = run(v, "set", "Systems/A", "about_code_stamp", "codex/2026-08-23")
    check("about_code_stamp 進 SCALAR_KEYS:set rc0", rs.returncode == 0, rs.stderr[-150:])
    rr = run(v, "remove", "Systems/A", "about_code_stamp")
    check("about_code_stamp 可整欄拿掉(回滾路徑):rc0", rr.returncode == 0, rr.stderr[-150:])
    txt = (v / "Systems" / "A.md").read_text(encoding="utf-8")
    check("三步後:about_code 在、stamp 不在", "scripts/lumos" in txt and "about_code_stamp" not in txt, txt[:200])


def t_empty_list_bracket_is_list():
    """★`aliases: []` 必須被認成清單,不是純量★。

    2026-08-23 design-loop r3 席一順手抓到:範本寫 `aliases: []`(YAML 合法空清單),
    但 fm_structure 判 list 的規則是「冒號後是空字串」——`[]` 不是空字串 → 判 scalar →
    從範本建的節點第一次 `lumos append aliases` 必敗。全庫 15 篇在這狀態。
    翻紅釘:把 fm_structure 的 `[]` 分支拿掉 → 第 1、2 條翻紅。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location("lumos_el", GRAPHCTL, loader=SourceFileLoader("lumos_el", GRAPHCTL))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    fm = ["type: system", "aliases: []", "tags:", "  - type/system"]
    kinds = {k: kind for k, s, e, kind in m.fm_structure(fm)}
    check("`aliases: []` 判成 list", kinds.get("aliases") == "list", str(kinds))
    out = m.edit_fm_append(fm, "aliases", "新別名")
    check("append 進 `[]` 成功且變成多行清單", "  - 新別名" in out and "aliases: []" not in out, str(out))
    # 反例:真的純量不能被誤判
    fm2 = ["type: system", "status: done", "self_audit: sonnet/2026-08-23"]
    k2 = {k: kind for k, s, e, kind in m.fm_structure(fm2)}
    check("★純量不受影響★", k2.get("status") == "scalar" and k2.get("self_audit") == "scalar", str(k2))
    # 非空 inline list 不在本次範圍——明確標「仍判 scalar」,免得有人以為也修了
    fm3 = ["aliases: [a, b]"]
    k3 = {k: kind for k, s, e, kind in m.fm_structure(fm3)}
    check("非空 inline list `[a, b]` 本次不處理(仍 scalar,append 會擋不會壞)", k3.get("aliases") == "scalar", str(k3))
    # 真檔 e2e:從範本建節點 → append aliases 要成功
    v = mkvault()
    r0 = run(v, "new", "system", "範本節點")
    r1 = run(v, "append", "Systems/範本節點", "aliases", "別名一")
    check("★e2e:範本建的節點 append aliases rc0★", r1.returncode == 0, r1.stderr[-200:])
    txt = (v / "Systems" / "範本節點.md").read_text(encoding="utf-8")
    check("e2e:檔案裡 aliases 變成多行清單含別名", "  - 別名一" in txt, txt[:300])


def t_per_test_timeout():
    """per-test 超時:卡住的測試要被打斷、判紅、印出名字,不能拖垮整輪。
    翻紅釘:把 run_with_timeout 改成直接 fn() → 第 2 條永遠等不到 TestTimeout。"""
    import time
    check("超時 helper: 正常跑完照回傳值", run_with_timeout(lambda: 42, 5) == 42)
    t0 = time.time()
    try:
        run_with_timeout(lambda: time.sleep(30), 1)
        check("超時 helper: 卡住的要拋 TestTimeout", False, "沒拋,等於沒有超時保護")
    except TestTimeout:
        dt = time.time() - t0
        pass   # 這條分支在這台跑不到;不印綠(印綠等於宣稱驗過)
        # wall-ok 逾時 正常1 壞了30:要打斷的那支睡 30 秒
        check("超時 helper: 真的在時限附近打斷(不是等它跑完)", dt < 15, f"實際等了 {dt:.1f}s")
    check("超時 helper: seconds<=0 = 不設限(平台退路)", run_with_timeout(lambda: 7, 0) == 7)


def t_timeout_override_names_exist():
    """★覆寫表的名字必須真的存在★:改名後覆寫靜默失效,那支回到全域上限被誤殺,
    而誤殺長得跟「真的卡死」一模一樣——是最難查的一種紅。
    翻紅釘:把 TIMEOUT_OVERRIDE 的鍵改成不存在的名字 → 這條翻紅。"""
    names = {k for k in globals() if k.startswith("t_")}
    for k in TIMEOUT_OVERRIDE:
        check(f"超時覆寫: {k} 真的是一支測試(沒被改名)", k in names,
              f"覆寫表有 {k} 但 t_ 名單裡沒有——覆寫已靜默失效")


def t_stale_status_table():
    """★狀態表過期偵測★:表格說某件事還沒做,但它指的節點已 done → context 頭部要喊。

    真實案例(2026-08-22):某調研的候選表寫「建議升優先」,它指的計劃同一天就 done 了,
    照表回報進度講反。★判準要窄★——全 vault 實測「同行有待辦詞」28 處、三分之一誤報;
    收成「表格行 + 待辦詞獨佔一格」剩 1 處真陽性。誤報的代價是變背景噪音。
    翻紅釘:把判準放寬回「同一行含待辦詞」→ 第 3、4 條反例會翻紅。"""
    v = mkvault()
    write(v, "Projects/已完成.md", "type: project\nstatus: done")
    write(v, "Projects/進行中.md", "type: project\nstatus: doing")
    write(v, "Projects/表.md", "type: project\nstatus: doing",
          "# 表\n\n"
          "| # | 狀態 | 說明 |\n|---|---|---|\n"
          "| A | 待放行 | 見 [[Projects/已完成]] |\n"
          "| B | 待裁 | 見 [[Projects/進行中]] |\n"
          "| C | 這條講的是 B 可機械未做的那型 | 見 [[Projects/已完成]] |\n\n"
          "- 散文行:某某還沒做,見 [[Projects/已完成]]\n")
    r = run(v, "context", "Projects/表")
    o = r.stdout
    check("表格說待放行、指的那篇已 done → 有喊", "已經做完了" in o, o[:400])
    check("喊的是對的那一篇", "Projects/已完成" in o, o[:400])
    check("★指向未完成的那格不喊★", o.count("已經做完了") == 1,
          f"喊了 {o.count('已經做完了')} 次,應該只有 1 次\n{o[:400]}")
    check("★待辦詞夾在長句裡不算(否則長 KEY 行全中)★", "| C |" not in o, o[:400])
    check("★散文行不算(只看表格)★", "散文行" not in o, o[:400])


def t_hooks_python_fallback():
    import pathlib
    repo = pathlib.Path(GRAPHCTL).resolve().parent.parent
    # 2026-09-29 最低 Python 3.14:不再寫死 python3||python,改內嵌「找任何版本的 python」段(先試 python3.14…、
    # 固定位置,最後才 python3、python、py),逐字一致由 t_python_launcher_blocks_agree 守
    # post-commit 不在內:它寫帳不叫 python(Projects/跳過說實話_計劃;t_skip_after_block_is_recorded 在沒有 python 的現場驗)
    for h in ("pre-commit", "post-checkout", "pre-push"):
        t = (repo / "scripts" / "hooks" / h).read_text(encoding="utf-8")
        check(f"{h}: 有找任何版本 python 的內嵌段(含 python3、python 退路)",
              "_lumos_any_python()" in t and "for _c in python3 python; do" in t, "缺內嵌段")
