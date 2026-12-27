# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_028_slim_install:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


def t_slim_uninstall_removes_manifest_when_bin_cleared():
    """★真跑冒煙抓到的殘留(2026-08-01)★:整套測試全綠、卸載彙總印「✓ 全部
    完成」,實際跑完卻在 `~/.local/share/lumos-slim/` 底下留著 manifest.json
    ——沒有任何一條測試斷言過它該消失(不是斷言寫錯,是根本沒去驗)。

    ★驗的是行為不是寫法★:真的跑一次安裝再跑一次卸載,然後對檔案系統做
    存在性斷言(`.exists()`),不看原始碼有沒有出現 `manifest_path.unlink()`
    這種字面。把 ⑤ 整段刪掉、或把 `unlink()` 換成 no-op,這條都會翻紅。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimmanifest-"))

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    proj = root / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 專案標題\n\n原有內容\n", encoding="utf-8")

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ install.sh rc0", ri.returncode == 0, ri.stdout + ri.stderr)

    manifest = fake_home / ".local" / "share" / "lumos-slim" / "manifest.json"
    check("★前置★ 安裝後 manifest 存在", manifest.is_file(), str(manifest))

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★卸載後 manifest 檔案真的不存在★(存在性斷言,不是掃原始碼)",
          not manifest.exists(), ru.stdout + ru.stderr)
    # ★2026-08-03 行為變更★:skill 備份現在落在 lumos-slim/backups/(不再留在
    # ~/.claude/skills/,那會被當成新 skill 載入)。於是 lumos-slim/ 不再是空的,
    # 「清空目錄」那步★正確地★不會觸發——但★刻意保留 ≠ 可以不講★,
    # 彙總必須明說留了什麼、留在哪(否則就是原本 manifest 殘留那條缺陷的同一形狀)。
    _bak = manifest.parent / "backups"
    check("★前置★ 現場成立:這次卸載真的產生了 skill 備份(否則下面在測不成立的現場)",
          _bak.is_dir() and any(_bak.iterdir()), ru.stdout + ru.stderr)
    check("★有備份時 lumos-slim/ 正確地保留(它不是空的)★",
          manifest.parent.exists(), ru.stdout + ru.stderr)
    check("★但彙總必須明講留了什麼、留在哪(刻意保留不等於可以靜默)★",
          "刻意保留" in ru.stdout and "backups" in ru.stdout, ru.stdout)
    check("★但 ~/.local/share 本身絕不能被動★(那是眾多工具共用的地方)",
          (fake_home / ".local" / "share").is_dir(), ru.stdout + ru.stderr)
    check("★乾淨卸載 rc0★", ru.returncode == 0, ru.stdout + ru.stderr)


def t_slim_uninstall_keeps_manifest_when_shim_remains():
    """★代碼審 r4 抓到的漏分支★:「bin 沒清乾淨就別刪 manifest」原本是靠在①/①b
    每一條「沒移除」分支手動設 `bin_cleared = False` 來簿記,①b 的 `OSError`
    分支★漏設了一條★——Windows 上 `lumos.cmd` 讀不到(權限/被別的程序鎖住)時
    shim 明明還在,manifest 卻照樣被刪,把使用者重試時唯一的比對基準銷毀。

    ★修法不是補那一條分支,是換掉整個機制★:改成事後直接查檔案系統實況
    (`dst_script.exists() or dst_shim.exists()`)——分支簿記天生會漏(這次就
    漏了),查實況對每一條現有與未來新增的分支都自動成立。

    ★驗行為★:布置「`lumos` 已清掉、但有一個內容不符本包樣板的 `lumos.cmd`
    孤兒還在」的現場(不帶 --force 時卸載器會拒絕移除它),斷言 manifest ★仍在★。
    把修法還原成 `bin_cleared = True` 的旗標簿記,這條會翻紅。"""
    import tempfile as _tf, os as _os, json as _json
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimmanifest-shim-"))

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home), LUMOS_SLIM_SIMULATE_WINDOWS="1")

    proj = root / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 專案標題\n\n原有內容\n", encoding="utf-8")

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ Windows 模擬安裝 rc0", ri.returncode == 0, ri.stdout + ri.stderr)

    manifest = fake_home / ".local" / "share" / "lumos-slim" / "manifest.json"
    shim = fake_home / ".local" / "bin" / "lumos.cmd"
    check("★前置★ 安裝後 manifest 與 shim 都在", manifest.is_file() and shim.is_file(), "")

    # 把 shim 換成「使用者自己的東西」——卸載器會拒絕移除它(不帶 --force)
    shim.write_bytes("@echo off\r\nrem 使用者自己的東西\r\n".encode("utf-8"))

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    out = ru.stdout + ru.stderr
    check("★前置★ 現場成立:shim 確實沒被移除(仍在原地)", shim.is_file(), out)
    check("★shim 還在 → manifest 必須留著(它是重試時唯一的比對基準)★",
          manifest.is_file(), out)
    kept = _json.loads(manifest.read_text(encoding="utf-8")).get("bin_sha256", "")
    check("★留下來的 manifest 仍可用作基準★", bool(kept), repr(kept))


def t_slim_uninstall_manifest_ignores_stray_cmd_on_posix():
    """★代碼審 r5 抓到,r4 修法自己引入的邊界(a)★:`bin_cleared` 原本無條件檢查
    `dst_shim.exists()`,但①b 整段包在 `if IS_WIN:` 底下——非 Windows 機器
    根本不會去看、去動 `~/.local/bin/lumos.cmd`。於是 macOS/Linux 上只要那個
    路徑上剛好有別的東西(`~/.local/bin` 是很多工具共用的地方,也可能是先前
    用 LUMOS_SLIM_SIMULATE_WINDOWS=1 測試留下的殘留),manifest 就永遠刪不掉,
    訊息還誤導成「上面 bin 有項目未移除」——但①b 從沒嘗試移除它。★而且⑤沒有
    `--force` 分支(①/①b 才有)★,使用者照著彙總訊息重跑 --force 也解不開。

    ★驗行為★:非 Windows(不設 SIMULATE_WINDOWS)、`lumos.cmd` 路徑上放一個
    不相干的檔案,斷言①manifest 仍被正常清掉 ②那個不相干的檔案原封不動。
    把 `IS_WIN and` 拿掉,這條翻紅。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimmanifest-stray-"))

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))
    env.pop("LUMOS_SLIM_SIMULATE_WINDOWS", None)

    proj = root / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 專案標題\n\n原有內容\n", encoding="utf-8")

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ 非 Windows 安裝 rc0", ri.returncode == 0, ri.stdout + ri.stderr)

    manifest = fake_home / ".local" / "share" / "lumos-slim" / "manifest.json"
    stray = fake_home / ".local" / "bin" / "lumos.cmd"
    stray_bytes = "別的東西,跟本包無關\n".encode("utf-8")
    stray.write_bytes(stray_bytes)

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    out = ru.stdout + ru.stderr
    check("★非 Windows 上不相干的 lumos.cmd 不得卡住 manifest 清理★",
          not manifest.exists(), out)
    check("★那個不相干的檔案原封不動(非 Windows 下①b 本來就不該碰它)★",
          stray.is_file() and stray.read_bytes() == stray_bytes, out)


def t_slim_uninstall_keeps_manifest_when_shim_is_broken_symlink():
    """★代碼審 r5 抓到,r4 修法自己引入的邊界(b)★:判斷式左右兩半不對稱——
    `dst_script` 那半寫了 `exists() or is_symlink()`,`dst_shim` 那半只有
    `exists()`。`Path.exists()` 對「目標已被刪掉的斷鏈 symlink」回傳 False,
    但那個 symlink 本身仍佔著 `~/.local/bin/lumos.cmd` 這個路徑、①b 也確實
    沒把它移除(讀內容會拋 OSError,走「無法安全比對→跳過移除」那條)。
    於是 shim 還在,manifest 卻被判成「可以清了」而刪掉——正是 r4 要修的那條
    資料相依被繞過。

    ★驗行為★:Windows 模擬下把 lumos.cmd 做成指向不存在目標的斷鏈 symlink,
    斷言 manifest ★仍在★。把 `or dst_shim.is_symlink()` 拿掉,這條翻紅。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimmanifest-brokenlink-"))

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home), LUMOS_SLIM_SIMULATE_WINDOWS="1")

    proj = root / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 專案標題\n\n原有內容\n", encoding="utf-8")

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ Windows 模擬安裝 rc0", ri.returncode == 0, ri.stdout + ri.stderr)

    manifest = fake_home / ".local" / "share" / "lumos-slim" / "manifest.json"
    shim = fake_home / ".local" / "bin" / "lumos.cmd"
    shim.unlink()
    shim.symlink_to(root / "這個目標不存在")
    check("★前置★ 現場成立:斷鏈 symlink(exists() 為假但 is_symlink() 為真)",
          (not shim.exists()) and shim.is_symlink(), "")

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    out = ru.stdout + ru.stderr
    check("★前置★ 斷鏈 shim 確實沒被移除(仍佔著那個路徑)", shim.is_symlink(), out)
    check("★shim 還佔著路徑 → manifest 必須留著★", manifest.is_file(), out)


def t_slim_uninstall_manifest_parent_cleanup_is_best_effort():
    """★代碼審 r3 抓到的錯誤歸因★:manifest 刪掉之後「順帶清掉空的 lumos-slim/
    父目錄」是選配收尾,原本跟 `unlink()` 共用同一個 try/except——父目錄清不掉時
    會印成「⚠ 移除 manifest 失敗」並把 rc 升到 2(真正的錯誤),但 manifest 其實
    已經刪成功、`✓ 已移除` 都印出來了。使用者會同時看到 ✓ 和 ⚠,以為要手動處理。

    ★這條測試的第一版是錯的,記在這裡當教訓★:第一版用「父目錄裡塞一個別的
    檔案讓它非空」當現場——但那樣 `if ... and not any(parent.iterdir())` 直接
    判假,`rmdir()` ★根本不會被執行★,例外路徑一次都沒跑到,把修法還原成共用
    try 的突變照樣全綠。這正是本專案已撞十一次的「測試存在但沒在驗它宣稱要驗
    的」——**要驗例外處理,現場就必須真的讓那個呼叫拋例外**。

    ★真正的現場★:把 `~/.local/share` 設成唯讀(r-x)。`unlink()` 需要的是
    `lumos-slim/` 的寫權限(仍有)故會成功;`rmdir("lumos-slim")` 需要的是
    父目錄 `share/` 的寫權限(已拿掉)故必定拋 PermissionError(OSError 子類)。
    斷言:①manifest 真的被刪 ②rc 仍是 0 ③輸出沒有誤導的「移除 manifest 失敗」。"""
    import tempfile as _tf, os as _os, stat as _st
    from pathlib import Path as _P
    if hasattr(_os, "geteuid") and _os.geteuid() == 0:
        check("★skip★ root 身分下權限不生效,此測試無意義", True, "running as root")
        return
    root = _P(_tf.mkdtemp(prefix="gctl-slimmanifest-parent-"))

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    proj = root / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 專案標題\n\n原有內容\n", encoding="utf-8")

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ install.sh rc0", ri.returncode == 0, ri.stdout + ri.stderr)

    manifest = fake_home / ".local" / "share" / "lumos-slim" / "manifest.json"
    # ★2026-08-03:先把 skill 拿掉,讓卸載★不會★產生備份★——備份會落在
    # lumos-slim/backups/,那樣 lumos-slim/ 就不是空的、`rmdir` 這一步根本不會被
    # 呼叫到,現場就不成立了(第④型)。這條測的是「rmdir 失敗時只印一句、不升級 rc」,
    # 前提是 rmdir 真的會被嘗試。
    import shutil as _sh
    _skill = fake_home / ".claude" / "skills" / "lumos-project-notes"
    if _skill.is_dir():
        _sh.rmtree(_skill)
    share = manifest.parent.parent
    orig_mode = share.stat().st_mode
    _os.chmod(share, 0o500)          # r-x:lumos-slim/ 仍可寫(unlink 過),但不能被 rmdir
    try:
        ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                            capture_output=True, text=True, env=env)
        out = ru.stdout + ru.stderr
        check("★前置★ 現場成立:rmdir 這一步真的拋了例外(輸出有順帶清理沒成功的字樣)",
              "順帶清理空目錄" in out, out)
        check("★manifest 仍被刪掉(父目錄清不掉不該擋住它)★", not manifest.exists(), out)
        check("★rc 仍是 0(選配收尾失敗不得升級成『真正的錯誤』)★", ru.returncode == 0, out)
        check("★輸出不得出現誤導的『移除 <manifest> 失敗』★",
              f"移除 {manifest} 失敗" not in out, out)
    finally:
        _os.chmod(share, orig_mode)


def t_slim_uninstall_claude_md_write_failure_does_not_abort_remaining_steps():
    """★2026-08-02 對照實驗抓到的合約違反(不是 reviewer 抓到的——四席裡三席
    明確宣稱「各步互不阻擋、沒有任何一步會中止其他步驟」,而且講反了)★。

    本檔 docstring 與圖譜宣告的 ★INVARIANT★ 是「五個步驟各自獨立、互不阻擋」。
    但 `_restore_claude_md()`(步驟④)裡的 `unlink()`/`write_text()` 是裸呼叫,
    `main()` 呼叫它時也沒有 try——CLAUDE.md 唯讀/磁碟滿/檔案被鎖住時直接拋
    `PermissionError` 炸穿 `main()`,★排在它後面的步驟⑤(manifest)完全不會執行★,
    使用者只看到一段 traceback。合約在 code 裡根本沒被兌現。

    ★現場必須真的拋例外,不能只是讓它不被執行★(第④型假綠的教訓):把
    `CLAUDE.md` 本身 chmod 成 `r--r--r--`——區塊移除算出來的新內容非空,走的是
    `target.write_text(new)` 那一支,對唯讀檔開 'w' 必定 PermissionError。
    父目錄權限不動,所以步驟⑤要動的 `~/.local/share/` 完全不受影響,⑤沒跑成
    只可能是被④炸斷。

    ★翻紅釘★:把 `_restore_claude_md()` 的 try/except 拿掉還原成裸呼叫,
    「manifest 仍被移除」與「rc 是 2 不是 1」兩條斷言會翻紅(未捕捉例外的
    exit code 正好是 1——所以 rc 那條刻意釘死 2,不收 `in (1, 2)`,否則就掉進
    第②型「斷言太鬆」)。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    if hasattr(_os, "geteuid") and _os.geteuid() == 0:
        check("★skip★ root 身分下權限不生效,此測試無意義", True, "running as root")
        return
    root = _P(_tf.mkdtemp(prefix="gctl-slimclaudemd-blocked-"))

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    proj = root / "proj"
    proj.mkdir()
    claude_md = proj / "CLAUDE.md"
    claude_md.write_text("# 專案標題\n\n原有內容\n", encoding="utf-8")

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ install.sh rc0", ri.returncode == 0, ri.stdout + ri.stderr)

    manifest = fake_home / ".local" / "share" / "lumos-slim" / "manifest.json"
    check("★前置★ 安裝後 manifest 存在(否則⑤本來就沒事可做,測不到東西)",
          manifest.is_file(), str(manifest))
    before = claude_md.read_text(encoding="utf-8")
    check("★前置★ 安裝後 CLAUDE.md 真的有 LUMOS-SLIM 區塊(④才有事可做)",
          "LUMOS-SLIM:START" in before, before[:200])

    orig_mode = claude_md.stat().st_mode
    _os.chmod(claude_md, 0o444)
    try:
        ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                            capture_output=True, text=True, env=env)
        out = ru.stdout + ru.stderr
        check("★前置★ 現場成立:④ 真的踩到檔案系統錯誤(不是被跳過)",
              "區塊移除/還原失敗" in out, out)
        check("★前置★ 沒有未捕捉例外炸出 traceback",
              "Traceback (most recent call last)" not in out, out)
        check("★合約:④ 失敗不得阻擋⑤——manifest 仍被移除★",
              not manifest.exists(), out)
        check("★rc 必須是 2(彙總出來的錯誤),不是 1(未捕捉例外的 exit code)★",
              ru.returncode == 2, f"rc={ru.returncode}\n{out}")
        check("★④ 失敗時 CLAUDE.md 必須原封不動(不得半殘)★",
              claude_md.read_text(encoding="utf-8") == before, out)
    finally:
        _os.chmod(claude_md, orig_mode)


def t_slim_install_filesystem_error_reports_cleanly_without_traceback():
    """★install 的例外處理跟 uninstall 是相反的語意,這條測試守的是這個差別★。

    uninstall 宣告「各步互不阻擋」,所以它逐步吞 OSError 再彙總;install 的
    `main()` 是★遇錯早退★(每一步依賴前一步,裝到一半就該停,而不是把 skill
    裝進一個沒有 CLI 的環境)。所以 install 這邊★不能★學 uninstall 逐處包
    try/except 讓它繼續跑——那會改掉它的順序語意。

    install 真正該修的只有一件:例外別以 traceback 的形式丟給使用者。
    `PermissionError` 的堆疊對使用者毫無用處,「權限不足,請確認 X 可寫」才有。

    ★現場★:把 `~/.local/bin` chmod 成 `r-x`,`shutil.copyfile()` 寫不進去,
    必定 PermissionError。★翻紅釘★:把 `_main_guarded()` 的 except 拿掉、
    入口改回 `main()`,「沒有 traceback」與「rc==2」兩條會翻紅(未捕捉例外的
    exit code 是 1)。

    ★這條刻意不斷言「已完成的步驟被回滾」★——精簡版明確不做交易式回滾
    (回滾自己也會失敗,而且刪使用者的東西風險更高),半成品狀態是已知且
    刻意保留的,重跑 `--force` 收斂。斷言不存在的行為會變成假需求。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    if hasattr(_os, "geteuid") and _os.geteuid() == 0:
        check("★skip★ root 身分下權限不生效,此測試無意義", True, "running as root")
        return
    root = _P(_tf.mkdtemp(prefix="gctl-sliminstall-perm-"))

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    bin_dir = fake_home / ".local" / "bin"
    bin_dir.mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    proj = root / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 專案標題\n\n原有內容\n", encoding="utf-8")

    orig_mode = bin_dir.stat().st_mode
    _os.chmod(bin_dir, 0o500)
    try:
        ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                            capture_output=True, text=True, env=env)
        out = ri.stdout + ri.stderr
        check("★前置★ 現場成立:安裝真的踩到檔案系統錯誤(不是悄悄成功了)",
              "檔案系統錯誤" in out, out)
        check("★不得把 traceback 丟給使用者★",
              "Traceback (most recent call last)" not in out, out)
        check("★rc 必須是 2(可辨識的錯誤),不是 1(未捕捉例外的 exit code)★",
              ri.returncode == 2, f"rc={ri.returncode}\n{out}")
        check("★訊息必須可行動(講得出常見原因與下一步)★",
              "權限" in out and "重跑" in out, out)
        check("★CLAUDE.md 不得被動過(③ 排在失敗的① 之後,早退代表它沒跑到)★",
              "LUMOS-SLIM" not in (proj / "CLAUDE.md").read_text(encoding="utf-8"), out)
    finally:
        _os.chmod(bin_dir, orig_mode)


def t_slim_uninstall_claude_md_read_failure_does_not_abort_remaining_steps():
    """★同一條合約的第二個破口,單 reviewer 抓到(2026-08-02)★:第一版修法只把
    `_restore_claude_md()` 裡的 `unlink()`/`write_text()` 包進 try,★`read_text()`
    留在 try 外面★——「檔案系統寫入」這個字眼讓我只掃了「寫」。

    兩種真實觸發:①CLAUDE.md 讀不到(`chmod 000`)→ `PermissionError`(OSError
    子類)②CLAUDE.md 內容不是合法 utf-8(中文專案裡別的編輯器存成 Big5、貼進
    壞位元組都很真實)→ ★`UnicodeDecodeError` 不是 OSError 子類★(繼承
    `ValueError`),連寫入那邊的 `except OSError` 都攔不到。兩者都炸穿 `main()`、
    步驟⑤永遠不執行——★跟修之前的症狀一模一樣★,只是入口從寫換成讀。

    ★翻紅釘★:把 `read_text()` 的 try/except 拿掉還原成裸呼叫,兩個場景的
    「無 traceback」「manifest 仍被移除」「rc==2」都會翻紅。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    if hasattr(_os, "geteuid") and _os.geteuid() == 0:
        check("★skip★ root 身分下權限不生效,此測試無意義", True, "running as root")
        return

    def _one(label, corrupt, expect_kw):
        root = _P(_tf.mkdtemp(prefix="gctl-slimread-"))
        fake_home = root / "home"
        pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
        _slim_copy_uninstall_files(pkg)
        (fake_home / ".local" / "bin").mkdir(parents=True)
        env = dict(_os.environ, HOME=str(fake_home))
        proj = root / "proj"
        proj.mkdir()
        claude_md = proj / "CLAUDE.md"
        claude_md.write_text("# 專案標題\n\n原有內容\n", encoding="utf-8")

        ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                            capture_output=True, text=True, env=env)
        check(f"★前置★[{label}] install.sh rc0", ri.returncode == 0, ri.stdout + ri.stderr)
        manifest = fake_home / ".local" / "share" / "lumos-slim" / "manifest.json"
        check(f"★前置★[{label}] 安裝後 manifest 存在(⑤才有事可做)",
              manifest.is_file(), str(manifest))

        corrupt(claude_md)
        ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                            capture_output=True, text=True, env=env)
        out = ru.stdout + ru.stderr
        check(f"★前置★[{label}] 現場成立:④ 真的踩到讀取失敗",
              expect_kw in out, out)
        check(f"[{label}] ★不得炸出 traceback★",
              "Traceback (most recent call last)" not in out, out)
        check(f"[{label}] ★合約:④ 讀失敗不得阻擋⑤——manifest 仍被移除★",
              not manifest.exists(), out)
        check(f"[{label}] ★rc 必須是 2,不是 1(未捕捉例外的 exit code)★",
              ru.returncode == 2, f"rc={ru.returncode}\n{out}")
        _os.chmod(claude_md, 0o644)

    _one("讀不到", lambda f: _os.chmod(f, 0o000), "讀不到")
    _one("非 utf-8",
         lambda f: f.open("ab").write(b"\xff\xfe not utf-8\n"),
         "不是合法 utf-8")


def t_slim_install_non_utf8_claude_md_reports_cleanly():
    """★install 側的姊妹漏洞(同一次 review 抓到)★:`_main_guarded()` 第一版
    只接 `OSError`,但 `_merge_claude_md_text()` 讀的是★使用者既有的★
    CLAUDE.md——那份檔案不是我們寫的、編碼不歸我們管。不是合法 utf-8 時拋的是
    `UnicodeDecodeError`(繼承 `ValueError`,★不是 OSError★),攔不到,照樣
    traceback + rc1,違反這次修法自己承諾的「例外別以 traceback 丟給使用者」。

    ★同時守一條更重要的行為★:看不懂內容時★不得改寫使用者的 CLAUDE.md★
    ——斷言那個位元組序列原封不動還在。

    ★翻紅釘★:拿掉 `_main_guarded` 的 `except UnicodeDecodeError` 分支,
    「無 traceback」與「rc==2」翻紅。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminstall-enc-"))
    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))
    proj = root / "proj"
    proj.mkdir()
    claude_md = proj / "CLAUDE.md"
    raw = b"# Title\n\n\xff\xfe invalid utf8 content\n"
    claude_md.write_bytes(raw)

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    out = ri.stdout + ri.stderr
    check("★前置★ 現場成立:安裝真的踩到編碼問題(不是悄悄成功了)",
          "不是合法 utf-8" in out, out)
    check("★不得炸出 traceback★",
          "Traceback (most recent call last)" not in out, out)
    check("★rc 必須是 2,不是 1(未捕捉例外的 exit code)★",
          ri.returncode == 2, f"rc={ri.returncode}\n{out}")
    check("★看不懂內容就不准改寫使用者的 CLAUDE.md(位元組原封不動)★",
          claude_md.read_bytes() == raw, repr(claude_md.read_bytes()[:60]))
    # ★2026-08-02 對交付包端到端真跑時發現的不對稱★:OSError 分支有講「已完成的
    # 步驟不會被回滾」,這條沒講——但這時 ①CLI 與 ②skill 其實已經裝好了,不講
    # 使用者會以為整件事失敗、跑去手動清理。訊息不對稱本身就是缺陷。
    check("★必須講明半成品狀態(①②已裝好、只有③沒動),否則使用者會誤以為全失敗★",
          "不會被回滾" in out and "冪等" in out, out)
    check("★前置★ 現場成立:①②這時真的已經裝好了(否則上一條在講一件沒發生的事)",
          (fake_home / ".local" / "bin" / "lumos").exists()
          and (fake_home / ".claude" / "skills" / "lumos-project-notes").is_dir(),
          str(sorted(_os.listdir(fake_home / ".local" / "bin"))))


def t_slim_uninstall_readonly_pkg_files_still_removed():
    """★2026-08-03 中文 Windows 真機驗證的 MAJOR★:卸載 `~/.lumos-slim` 時撞上
    git 設成唯讀的 pack 檔(.idx/.pack)——`shutil.rmtree` 預設 `PermissionError`。

    ★真正的傷害不是「刪不掉」,是「刪到一半」★:訊息只說「移除失敗」,聽起來像
    什麼都沒動;實測 `.git` 目錄還在但 HEAD/config/index 已被刪掉,留下一個
    「看起來像 repo、實際已損壞」的目錄。而 `get.ps1` 用 `Test-Path "$Dest\\.git"`
    判斷「是不是我們的 clone」→ True → 跑 `git pull` → rc=128 → 使用者看到
    「可能有本地改動,或不是 fast-forward」——★完全指錯方向,把人鎖死★。

    ★本測試驗真行為(不是掃長相)★:真的建一個含唯讀檔的 pkg,真的跑卸載,
    斷言目錄★完全消失★。macOS 上的唯讀語意足以觸發同一條 rmtree 例外路徑。

    ★翻紅釘★:把 `onerror`/`onexc` 拿掉 → 「完全移除」翻紅。"""
    import tempfile as _tf, os as _os, stat as _st, shutil as _sh
    from pathlib import Path as _P
    if hasattr(_os, "geteuid") and _os.geteuid() == 0:
        check("★skip★ root 身分下權限不生效", True, "running as root")
        return
    root = _P(_tf.mkdtemp(prefix="gctl-rdonly-"))
    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))
    proj = root / "proj"; proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 專案\n\n內容\n", encoding="utf-8")
    subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                   capture_output=True, text=True, env=env)

    # ★模擬 Windows 上 git 對 pack 檔設的唯讀屬性★
    packdir = fake_home / ".lumos-slim" / ".git" / "objects" / "pack"
    packdir.mkdir(parents=True, exist_ok=True)
    idx = packdir / "p.idx"
    idx.write_text("packdata\n", encoding="utf-8")
    _os.chmod(idx, 0o444)
    # ★這段第一版是假綠(第 15 次),記為教訓★:原本只 `chmod 444` 那個★檔案★,
    # 以為就重現了 Windows 的情境——但 ★POSIX 與 Windows 的擋法根本不同★:
    #   Windows:檔案的「唯讀屬性」本身就擋刪除
    #   POSIX  :刪檔只看★父目錄★的寫入權,檔案自己 444 照刪不誤
    # 於是 macOS 上 rmtree 兩種寫法都成功,把 onerror 拿掉的翻紅釘★照樣全綠★。
    # 修法:改成讓★父目錄★不可寫(POSIX 上真的會擋),這是同一條 rmtree 例外路徑的
    # 可及類比。★誠實邊界:這不是與 Windows 相同的機制,只是同樣會逼出 PermissionError
    # 並讓 _on_rm_error 有機會補權限;真機 Windows 的唯讀屬性路徑仍未驗過。★
    _os.chmod(packdir, 0o555)
    check("★前置★ 現場成立:pack 目錄不可寫(POSIX 上這才擋得住 rmtree)",
          not (packdir.stat().st_mode & _st.S_IWUSR), oct(packdir.stat().st_mode))
    check("★前置★ 現場成立:pkg 內容像本包(否則 rmtree 那條分支根本不會走到)",
          (fake_home / ".lumos-slim" / "scripts" / "lumos").is_file()
          and (fake_home / ".lumos-slim" / "install.sh").is_file(), "pkg 結構不對")

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    out = ru.stdout + ru.stderr
    check("★唯讀檔不得擋住移除——~/.lumos-slim 必須完全消失★",
          not (fake_home / ".lumos-slim").exists(), out)
    check("★不得留下半殘的目錄(那會讓 get.ps1 誤判成『可用的 clone』把人鎖死)★",
          not (fake_home / ".lumos-slim" / ".git").exists(), out)
    _sh.rmtree(root, ignore_errors=True)


def t_slim_uninstall_skill_backup_leaves_skills_dir_clean():
    """★2026-08-03 真機驗證的 MINOR⑤★:卸載後 `~/.claude/skills/` 底下留下
    `lumos-project-notes.bak.<timestamp>`,而那個目錄含 `SKILL.md`——
    ★下一個 Claude Code session 把它當成一個有效 skill 載入★,實測 skill 清單
    真的多出一條。也就是★卸載沒有讓這個 skill 停止作用,只是換了個怪名字繼續生效★,
    而訊息還印「已備份並移除」——它根本沒離開那個目錄。

    設計意圖(怕誤刪使用者塞的東西)是對的,★落點錯了★:`~/.claude/skills/` 正是
    Claude Code 掃描 skill 的目錄。改落 `~/.local/share/lumos-slim/backups/`
    ——那裡已經是安裝器放 manifest 的地方,語意一致且不在任何掃描範圍。

    ★同時釘住「刻意保留 ≠ 可以靜默」★:備份會讓 lumos-slim/ 不再是空的,
    「清空目錄」那步正確地不觸發,但彙總必須明講留了什麼、留在哪——
    否則就是原本 manifest 殘留那條缺陷的同一形狀。

    ★翻紅釘★:落點改回 `_unique_backup_path(skill)` → 前兩條翻紅。"""
    import tempfile as _tf, os as _os, shutil as _sh
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-bakloc-"))
    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))
    proj = root / "proj"; proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 專案\n\n內容\n", encoding="utf-8")
    subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                   capture_output=True, text=True, env=env)

    skills_dir = fake_home / ".claude" / "skills"
    skill = skills_dir / "lumos-project-notes"
    check("★前置★ 現場成立:skill 真的裝好了(否則備份分支不會走到)", skill.is_dir(), str(skill))
    (skill / "MY_NOTE.md").write_text("使用者自己塞的筆記\n", encoding="utf-8")

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    out = ru.stdout + ru.stderr
    leftovers = sorted(x.name for x in skills_dir.iterdir()) if skills_dir.is_dir() else []
    check("★~/.claude/skills/ 底下不得留下任何東西(留了會被當成新 skill 載入)★",
          leftovers == [], str(leftovers))
    bak_root = fake_home / ".local" / "share" / "lumos-slim" / "backups"
    baks = sorted(bak_root.glob("lumos-project-notes.bak.*")) if bak_root.is_dir() else []
    check("★備份必須真的存在於新落點(不是被直接刪掉)★", len(baks) == 1, str(baks))
    check("★使用者自己塞的檔必須完好跟著搬過去★",
          bool(baks) and (baks[0] / "MY_NOTE.md").is_file(), str(baks))
    check("★彙總必須明講留了什麼、留在哪(刻意保留不等於可以靜默)★",
          "刻意保留" in out and "backups" in out, out)
    _sh.rmtree(root, ignore_errors=True)


def t_slim_install_skill_backup_also_leaves_skills_dir_clean():
    """★2026-08-03 Windows 真機回歸測試:⑤ 只修了卸載端,★安裝端漏了★★。

    `install.py` 的 `_install_skill` 仍把既有 skill 備份到 `~/.claude/skills/` 底下
    改名——那正是 Claude Code 掃描 skill 的目錄,實測清單真的出現
    `lumos-project-notes.bak.<ts>`。

    ★而且安裝端留下的比卸載端更糟★:**卸載器不會清它**(卸載只認
    `lumos-project-notes` 這個名字),於是那份備份會★永遠留在 skills 目錄裡持續生效★。

    修法:兩邊共用同一個落點 `~/.local/share/lumos-slim/backups/`。
    ★不同落點就等於又製造一次「同一件事兩份實作」★——那是本專案今天已經
    收編過三次的形狀。

    ★翻紅釘★:把 `_skill_backup_path` 換回 `_unique_backup_path` → 前兩條翻紅。"""
    import tempfile as _tf, os as _os, shutil as _sh
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-instbak-"))
    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))
    proj = root / "proj"; proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 專案\n\n內容\n", encoding="utf-8")

    subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                   capture_output=True, text=True, env=env)
    skills_dir = fake_home / ".claude" / "skills"
    skill = skills_dir / "lumos-project-notes"
    check("★前置★ 現場成立:第一次安裝真的裝好了 skill", skill.is_dir(), str(skill))
    (skill / "MY_NOTE.md").write_text("使用者自己塞的\n", encoding="utf-8")

    # ★重裝★才會觸發「備份既有 skill」那條分支
    r2 = subprocess.run(["bash", str(pkg / "install.sh"), "--force"], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    out = r2.stdout + r2.stderr
    check("★前置★ 現場成立:重裝真的走到了「備份既有 skill」那條分支",
          "已備份既有 skill" in out, out)

    leftovers = sorted(x.name for x in skills_dir.iterdir())
    check("★安裝端的備份也不得留在 ~/.claude/skills/(會被當新 skill 載入,"
          "而且★卸載器不會清它★)★",
          leftovers == ["lumos-project-notes"], str(leftovers))
    bak_root = fake_home / ".local" / "share" / "lumos-slim" / "backups"
    baks = sorted(bak_root.glob("lumos-project-notes.bak.*")) if bak_root.is_dir() else []
    check("★備份必須落在與卸載端相同的位置(不同落點=又一次兩份實作)★",
          len(baks) == 1, str(baks))
    check("★使用者塞的檔必須完好跟著搬過去★",
          bool(baks) and (baks[0] / "MY_NOTE.md").is_file(), str(baks))
    _sh.rmtree(root, ignore_errors=True)


def t_slim_ps1_real_parser_accepts_both_execution_paths():
    """★2026-08-03:推翻本專案長期掛著的「這台機器沒有 PowerShell,驗不了」★。

    那句誠實邊界被當成免驗證通行證寫進多個節點,而它★對其中兩個機制是錯的★:
      ・`$Args` 自動變數遮蔽 → PowerShell ★語言層★行為,跨平台一致
      ・BOM 讓 `iex` 炸第 1 行 → 同上(`irm` 回字串、BOM 不被剝)
    只有「Windows 磁碟執行時用系統 ANSI codepage 讀檔」才是真正 Windows-only。
    PowerShell 7 Core 可 `brew install powershell`,前兩者在 macOS 上就驗得到。

    ★通則(值得記進圖譜)★:遇到「跨平台語言層行為」不要直接套用「沒有那個執行環境」
    這個免驗證通行證——★先問它到底是不是該平台獨有的行為★。

    本測試在有 `pwsh` 時做兩件真事:
      ① 用真 parser 解析三支 .ps1(磁碟路徑)
      ② 讀成字串再 ParseInput(模擬 `irm | iex`,★不剝 BOM★)
    沒有 pwsh 時明確 skip(不假裝驗過)。"""
    import shutil as _sh, subprocess as _sp
    from pathlib import Path as _P
    pwsh = _sh.which("pwsh")
    if not pwsh:
        check("★skip★ 本機無 pwsh——★這是環境限制,不是「驗過了」★"
              "(pwsh 可 brew install;有裝就會真的跑 parser)", True, "no pwsh")
        return
    repo = _P(GRAPHCTL).parent.parent
    script = (
        '$bad = 0\n'
        'foreach ($f in @("slim/get.ps1","slim/install.ps1","slim/uninstall.ps1")) {\n'
        '  $p = Join-Path $env:LUMOS_REPO $f\n'
        '  $e1 = $null; $t1 = $null\n'
        '  [void][System.Management.Automation.Language.Parser]::ParseFile($p, [ref]$t1, [ref]$e1)\n'
        '  if ($e1.Count -ne 0) { "FILE-FAIL $f " + $e1[0].Message; $bad = 1 }\n'
        '  $raw = [System.Text.Encoding]::UTF8.GetString([System.IO.File]::ReadAllBytes($p))\n'
        '  $first = $raw.Split([char]10)[0]\n'
        # ★不可用 $first.StartsWith("#")★:.NET 的 String.StartsWith(string) 預設是
        # ★文化相關比對,會忽略 U+FEFF 這類零寬字元★——第一個字元明明是 BOM 也回 True,
        # 這條檢查就永遠不會翻紅(自測踩到,第 16 次假綠的第二層)。改直接比對字元。
        '  if ($first.Length -eq 0 -or $first[0] -ne [char]0x23) { "IEX-FAIL $f U+" + ("{0:X4}" -f [int][char]$first[0]); $bad = 1 }\n'
        '}\n'
        '$snippet = "# entry (Windows/PowerShell)" + [Environment]::NewLine + "Write-Output SNIP"\n'
        '$plain  = try { Invoke-Expression $snippet | Out-Null; "OK" } catch { "FAIL" }\n'
        '$bommed = try { Invoke-Expression ([char]0xFEFF + $snippet) | Out-Null; "OK" } catch { "FAIL" }\n'
        '"MECH plain=$plain bommed=$bommed"\n'
        'if ($bad -eq 0) { "ALL-OK" }\n')
    import os as _os
    r = _sp.run([pwsh, "-NoProfile", "-Command", script],
                capture_output=True, text=True,
                env=dict(_os.environ, LUMOS_REPO=str(repo)))
    check("★前置★ 現場成立:pwsh 真的跑起來並回了結果(不是靜默失敗)",
          r.returncode == 0 and r.stdout.strip() != "", f"rc={r.returncode}\n{r.stdout}\n{r.stderr}")
    check("★真 parser:三支 .ps1 從★磁碟★解析必須零錯誤★",
          "FILE-FAIL" not in r.stdout, r.stdout + r.stderr)
    # ★這段第一版是假綠(第 16 次)★:原本用 `ReadAllText` 讀檔再 `ParseInput`,兩處都錯——
    #   ①`ReadAllText` ★會自動剝掉 BOM★,根本沒模擬到 irm 的行為
    #   ②`ParseInput`／`ScriptBlock::Create` 都★容忍★開頭的 U+FEFF;
    #     ★只有實際執行(`Invoke-Expression`)才失敗★——回報者的錯誤本來就是執行期的
    #     command-not-found(他也寫了「非終止型、後續照跑」),不是 parse error。
    # 於是把 BOM 加回去的翻紅釘★照樣全綠★。修法兩件:①改用保留 BOM 的讀法,檢查
    # 第 1 行的第一個字元是不是 `#`(BOM 在前面時它就不再是註解)②另用合成片段
    # ★真的執行★,自證這個機制存在。
    check("★保留 BOM 的讀法下,每支 .ps1 的第 1 行仍必須是註解(BOM 會讓它不是)★",
          "IEX-FAIL" not in r.stdout, r.stdout + r.stderr)
    check("★前置★ 機制自證:無 BOM 的合成片段執行得起來",
          "plain=OK" in r.stdout, r.stdout)
    check("★機制自證:同一片段加上 BOM 就★執行失敗★——這正是 ASCII-only 勝過 BOM 的地方★",
          "bommed=FAIL" in r.stdout, r.stdout)
    check("★整體:磁碟與 irm 兩條路徑都過★", "ALL-OK" in r.stdout, r.stdout + r.stderr)


def t_ps1_args_shadowing_is_real_language_behavior():
    """★用真 PowerShell 證明 `$Args` 遮蔽不是傳說★——本專案先前只能掃原始碼長相,
    現在可以直接跑(見 t_slim_ps1_real_parser_accepts_both_execution_paths 的說明)。

    這條★不是在測本專案的碼★,是在測「合約背後的那個語言事實」還成不成立。
    ★為什麼值得留★:合約 `param() 不得用 $Args` 的正當性完全建立在這個事實上;
    哪天 PowerShell 改掉這個行為,這條會翻紅,提醒我們重新檢視合約是否還需要。"""
    import shutil as _sh, subprocess as _sp
    pwsh = _sh.which("pwsh")
    if not pwsh:
        check("★skip★ 本機無 pwsh——環境限制,不是「驗過了」", True, "no pwsh")
        return
    script = (
        'function Bad  { param($Pkg, $Args)       ; "BAD="  + $Args.Count }\n'
        'function Good { param($Pkg, $ScriptArgs) ; "GOOD=" + $ScriptArgs.Count }\n'
        'Bad  -Pkg x -Args       @("--force","--here")\n'
        'Good -Pkg x -ScriptArgs @("--force","--here")\n')
    r = _sp.run([pwsh, "-NoProfile", "-Command", script], capture_output=True, text=True)
    check("★前置★ 現場成立:pwsh 真的跑了兩個函式", "BAD=" in r.stdout and "GOOD=" in r.stdout,
          r.stdout + r.stderr)
    check("★語言事實:param 叫 $Args 時,傳進來的值★被自動變數蓋掉、count 為 0★",
          "BAD=0" in r.stdout, r.stdout)
    check("★對照:改名 $ScriptArgs 後 count 正確為 2(證明差異來自名字不是別的)★",
          "GOOD=2" in r.stdout, r.stdout)


def t_slim_ps1_ascii_only_no_bom():
    """★2026-08-03 Windows 真機回歸測試:BOM 只是把問題搬家,不是解法★。

    v1.4 給三支 `.ps1` 加了 BOM 修好「磁碟執行」,卻弄壞了 README 唯一教的
    `irm ... | iex`——`irm` 回傳的是★普通字串★,PowerShell 不會替它剝 BOM,
    於是 `U+FEFF` 成了第 1 行的內容,那行註解被當成指令執行:

        Windows/PowerShell : The term 'Windows/PowerShell' is not recognized...
        + ﻿# get.ps1 — ...一行安裝入口(Windows/PowerShell)

    ★兩難★:無 BOM → 磁碟執行被 cp950 誤解碼;有 BOM → `irm | iex` 炸第 1 行。

    ★正解是消滅問題不是搬家:ASCII-only + 無 BOM★,兩條路徑都不再需要 BOM。
    中文說明搬到 `slim/WINDOWS-NOTES.md`(知識不丟,但不進 .ps1)。

    ★這條紀律組織內部早就有★:LandmarkMember 的 CLAUDE.md〈Deploy 腳本踩雷規則〉
    第 1 條「ASCII-only 規則」,理由一字不差,而且是踩了三輪 prod deploy 失敗才立的。
    ★我設計這幾支檔案時沒有去查過——那正是 CLAUDE.md 第一條「圖譜先行」要防的。★

    ★本測試是機械完備的★:斷言「零個非 ASCII 位元組」直接消滅整個問題類別
    (不需要再模擬 DBCS 規則、也不需要判斷哪些字元危險)。"""
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    # ★2026-09-07 #7 起把 repo 根的 get.ps1 也納入★:它一直帶著中文,只是沒被這條蓋到。
    # 理由跟精簡版那三支一字不差(磁碟執行用系統 ANSI codepage 解碼、CJK 前導位元組吃掉
    # 下一個位元組),而「沒人回報」不等於沒問題——這個節點自己就寫過「沒人用過的路徑
    # 不會有人回報」。中文說明搬到圖譜節點,不進 .ps1。
    targets = [repo / "slim" / n for n in ("get.ps1", "install.ps1", "uninstall.ps1")]
    targets.append(repo / "get.ps1")
    for path in targets:
        name = ("slim/" if path.parent.name == "slim" else "") + path.name
        raw = path.read_bytes()
        check(f"★{name} 不得有 BOM(有 BOM 會讓 `irm | iex` 在第 1 行就炸)★",
              raw[:3] != b"\xef\xbb\xbf", repr(raw[:8]))
        bad = [(i, b) for i, b in enumerate(raw) if b > 127]
        check(f"★{name} 必須是 ASCII-only(非 ASCII 位元組會在 cp950 下撞壞引號配對)★",
              not bad,
              f"發現 {len(bad)} 個非 ASCII 位元組,前幾個位移: {[i for i, _ in bad[:8]]}\n"
              + (raw.decode("utf-8", "replace")[max(0, bad[0][0] - 60):bad[0][0] + 60] if bad else ""))

    notes = repo / "slim" / "WINDOWS-NOTES.md"
    check("★中文設計說明必須有落點(不是刪掉,是搬家)★",
          notes.is_file() and len(notes.read_text(encoding="utf-8")) > 500,
          str(notes))


def t_slim_ps1_args_param_not_shadowed_by_automatic_variable():
    """★2026-08-03 Windows 真機回歸測試的 MAJOR★:`param($Pkg, $Args)` 讓
    ★所有命令列參數靜默失效★——`--force` / `--here` / `-y` 全部收不到。

    現象:明明加了 `--force`,卻仍印「已存在,加 --force 覆寫」。
    根因:`$Args` 是 PowerShell ★自動變數★(該函式自己「未綁定的參數」),
    會蓋掉呼叫端傳進來的值;於是 `@Args` splatting 展開成★空★。
    最小重現(回報者提供,已納入 WINDOWS-NOTES.md):

        function Invoke-Test { param($Pkg, $Args); ... }
        Invoke-Test -Pkg "x" -Args @("--force")
        → 函式內 $Args = []  count=0

    ★這不是 v1.4 引入的★——前一版把邏輯包進函式時就在了,前一份回報沒抓到是
    因為當時沒傳過任何參數。★「沒人用過的路徑不會有人回報」是真的盲區★。

    ★誠實邊界★:這條是原始碼長相檢查(假綠第③型),★刻意如此★——開發機沒有
    PowerShell 跑不了。它買的是「不會退回到已知會壞的寫法」。"""
    import re as _re
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    for name in ("get.ps1", "install.ps1", "uninstall.ps1"):
        text = (repo / "slim" / name).read_text(encoding="utf-8")
        code = [ln for ln in text.splitlines() if not ln.strip().startswith("#")]
        code_text = "\n".join(code)
        check(f"★前置★ {name} 真的有 param(...) 與 splatting(否則本測試空轉)",
              "param(" in code_text and "@" in code_text, code_text[:300])
        check(f"★{name} 的 param 不得使用保留名 $Args(會被自動變數蓋掉)★",
              not _re.search(r"param\([^)]*\$Args\b", code_text), code_text)
        check(f"★{name} 不得對 $Args 做 splatting(@Args 會展開成空)★",
              "@Args" not in code_text, code_text)
        check(f"★{name} 入口必須把 $args 傳給非保留名的參數★",
              _re.search(r"-ScriptArgs\s+\$args", code_text) is not None, code_text)


def t_slim_ps1_subprocess_output_does_not_pollute_return():
    """★2026-08-03 真機驗證的 MAJOR★:安裝★成功★那次的收尾爆:

        Cannot convert argument "exitCode", with value: "System.Object[]",
        for "SetShouldExit" to type "System.Int32"

    根因:PowerShell 函式的 `return` 會帶出函式內★所有未被消費的輸出★。
    `& $Py.Source ...` 的 stdout 沒被指派給任何變數就進了輸出流,
    `return $LASTEXITCODE` 再追加一個數字 → 呼叫端收到 ★Object[]★ 不是數字。

    ★`$code = $LASTEXITCODE; return $code` 解決不了★——問題出在 `&` 的 stdout
    進了輸出流,不是 return 的寫法。正解是 `| Out-Host`(直接進主機,不進 pipeline)。

    ★誠實邊界★:這條是第③型(驗寫法不驗行為),★而且刻意如此★——開發機沒有
    PowerShell,一行 .ps1 都跑不了。它買的是「每個 `&` 呼叫外部程式的地方都接了
    `| Out-Host`」這個對稱性,不是「Windows 上真的回數字」。"""
    import re as _re
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    for name in ("get.ps1", "install.ps1", "uninstall.ps1"):
        txt = (repo / "slim" / name).read_text(encoding="utf-8-sig")
        lines = [l for l in txt.splitlines() if not l.strip().startswith("#")]
        calls = [l for l in lines if _re.match(r"\s*&\s+\$", l)]
        check(f"★前置★ {name} 真的有 `&` 呼叫外部程式(找不到代表正則失效、測試空轉)",
              len(calls) >= 1, "\n".join(lines[:40]))
        for c in calls:
            check(f"★{name} 的 `&` 呼叫必須接 | Out-Host(否則 return 帶出整包輸出變 Object[])★",
                  "Out-Host" in c, c)


def t_slim_get_ps1_every_git_call_checks_lastexitcode():
    """★2026-08-02 對照實驗抓到的不對稱★:`get.ps1` 的 `git pull` 那一支有檢
    `$LASTEXITCODE`、`git clone` 那一支沒有——同一個函式裡一個有一個沒有,是
    漏寫不是設計。漏掉時 clone 失敗(沒網路/沒權限/磁碟滿)會照樣往下走,
    使用者拿到的錯誤訊息是「交付包內容可能不完整」,查錯方向整個被帶偏。

    ★為什麼不能靠 `$ErrorActionPreference = "Stop"` 兜★:它只管 PowerShell
    cmdlet,原生執行檔(git.exe)回非零 exit code 不會觸發終止;PS 7.3 起的
    `$PSNativeCommandUseErrorActionPreference` 才改這行為,而本包要支援
    Windows PowerShell 5.1。

    ★這條測試驗得到什麼、驗不到什麼(誠實邊界)★——它是本專案假綠清單第③型
    「驗寫法不驗行為」,★而且是刻意的★:這台機器沒有 PowerShell(開發環境是
    macOS),無法執行任何一行 ps1。
    - 驗得到:每一個呼叫 `git` 的行,後面幾行內出現 `$LASTEXITCODE` 檢查
      ——也就是「新增 git 呼叫時不會忘了配一道檢查」這個★對稱性★。
    - 驗不到:`$LASTEXITCODE` 在真實 PowerShell 裡對這些呼叫路徑是否確實
      被設定、`return 2` 是否真的傳得回呼叫端。那需要真機,見
      `t_slim_ps1_write_error_noterminating_under_stop_preference` 的同款聲明。
      ★不得因為這條綠了就宣稱 get.ps1 在 Windows 上正確★。"""
    import re as _re
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    text = (repo / "slim" / "get.ps1").read_text(encoding="utf-8")
    code_lines = [ln for ln in text.splitlines() if not ln.strip().startswith("#")]

    # ★只認「行首(可帶變數指派)的 git 呼叫」★——第一版用 `(?<![\w-])git\s`
    # 掃全行,把錯誤訊息字串裡的「找不到 git 指令」「不是本包的 git clone」也
    # 算成呼叫,三條斷言裡有一條當場翻紅。字串裡的 git 不是呼叫。
    # 已知限制:管線中段的 git(`... | git ...`)抓不到——目前這支沒有,真要
    # 新增那種寫法時這條會靜默漏掉,不是萬用偵測器。
    git_lines = [i for i, ln in enumerate(code_lines)
                 if _re.match(r'\s*(\$\w+\s*=\s*)?git\s', ln)]
    check("★前置★ 真的找得到 git 呼叫行(找不到代表這條正則已經失效、測試在空轉)",
          len(git_lines) >= 2, "\n".join(code_lines[i] for i in git_lines))

    for i in git_lines:
        window = "\n".join(code_lines[i + 1:i + 6])
        check(f"★git 呼叫(行內容: {code_lines[i].strip()[:48]!r})後必須檢 $LASTEXITCODE★",
              "$LASTEXITCODE" in window, window)


def t_slim_uninstall_keeps_manifest_when_bin_refused():
    """★manifest 的清除有一個資料相依,不能無腦刪★:①bin 基於安全考量沒被
    移除時,manifest 必須留著——它是使用者之後加 `--force` 或手動確認時唯一的
    比對基準,先刪掉等於銷毀判斷依據,下次重跑只會落到「基準缺失」而不是
    「內容不符」,使用者反而更難判斷。

    ★驗行為★:製造「bin 被換成使用者自己的檔」現場、跑不帶 --force 的卸載,
    斷言 manifest 檔案★仍然存在★,而且它仍然能當基準用(內容可解析出
    bin_sha256)。把 ⑤ 的 `if bin_cleared:` 拿掉改成無條件刪,這條翻紅。"""
    import tempfile as _tf, os as _os, json as _json
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimmanifest-keep-"))

    fake_home = root / "home"
    pkg = _slim_make_pkg_at(fake_home / ".lumos-slim")
    _slim_copy_uninstall_files(pkg)
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    proj = root / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text("# 專案標題\n\n原有內容\n", encoding="utf-8")

    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ install.sh rc0", ri.returncode == 0, ri.stdout + ri.stderr)

    manifest = fake_home / ".local" / "share" / "lumos-slim" / "manifest.json"
    bin_path = fake_home / ".local" / "bin" / "lumos"
    bin_path.unlink()
    bin_path.write_text("#!/bin/sh\necho USER OWN BINARY\n", encoding="utf-8")

    # 先把卸載器複製到 pkg 外面(第一次卸載的步驟③會把 `~/.lumos-slim` 整包移除,
    # 那是它該做的;第二次重跑必須從別的地方叫,模擬 README 明列的「從自己 clone
    # 的目錄跑」那條支援路徑)。
    import shutil as _sh2
    outside = root / "pkg-copy"
    outside.mkdir()
    for fn in ("uninstall.sh", "uninstall.py"):
        _sh2.copy2(pkg / fn, outside / fn)

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★bin 拒絕移除時 manifest 必須留著(它是重試的比對基準)★",
          manifest.is_file(), ru.stdout + ru.stderr)
    kept = _json.loads(manifest.read_text(encoding="utf-8")).get("bin_sha256", "")
    check("★留下來的 manifest 仍可用作基準(bin_sha256 解析得出)★",
          bool(kept), repr(kept))
    check("★rc 仍是安全性跳過 rc1★", ru.returncode == 1, ru.stdout + ru.stderr)

    # ★同一份現場加 --force 重跑:bin 清掉了,manifest 這次就該一起消失★
    # ——證明「留著」不是永久豁免,而是等使用者裁定後照樣收乾淨。
    # ⚠ 第一次卸載的步驟③已經把 `~/.lumos-slim` 整包移除(那是它該做的),所以
    # 第二次不能再從 pkg 路徑叫——先把兩支檔案複製到 pkg 外面,模擬使用者
    # 「從自己 clone 的目錄再跑一次」那條路(README 明列的支援用法)。
    rf = subprocess.run(["bash", str(outside / "uninstall.sh"), "--force"], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★--force 重跑後 bin 清掉,manifest 也跟著消失★",
          not bin_path.exists() and not manifest.exists(), rf.stdout + rf.stderr)


def t_slim_get_idempotent():
    """★get.sh 冪等★:~/.lumos-slim 已存在時再跑一次不得產生 git clone 對非空
    目錄的『爆炸』式錯誤,而是 git pull 或直接沿用。用本地 git repo 當 clone
    來源(`LUMOS_SLIM_REPO_URL` 覆蓋預設 GitHub URL),不打真網路。"""
    import tempfile as _tf, os as _os, shutil as _sh
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimget-"))
    (root / ".git").mkdir()   # ★install.sh 注入目標守衛第一層要求★:get.sh 不 cd,
                               # install.sh 的目標 cwd 就是呼叫 get.sh 時的 root
    repo = _P(GRAPHCTL).parent.parent

    src_repo = root / "src_repo"
    src_repo.mkdir()
    subprocess.run(["git", "init", "-q", str(src_repo)], check=True)
    _slim_make_pkg_at(src_repo)
    _sh.copy2(repo / "slim" / "get.sh", src_repo / "get.sh")
    _slim_copy_uninstall_files(src_repo)
    subprocess.run(["git", "-C", str(src_repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(src_repo), "-c", "user.email=t@t", "-c", "user.name=t",
                    "commit", "-qm", "init"], check=True)

    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home), LUMOS_SLIM_REPO_URL=str(src_repo))
    get_sh = str(repo / "slim" / "get.sh")

    r1 = subprocess.run(["bash", get_sh], cwd=str(root), capture_output=True, text=True, env=env)
    check("get.sh 首次執行 rc0", r1.returncode == 0, r1.stdout + r1.stderr)
    check("~/.lumos-slim 已建立(git clone)",
          (fake_home / ".lumos-slim" / ".git").is_dir(), "")
    check("全域指令已裝(經由 get.sh → install.sh)",
          (fake_home / ".local" / "bin" / "lumos").exists(), "")

    r2 = subprocess.run(["bash", get_sh], cwd=str(root), capture_output=True, text=True, env=env)
    check("★冪等★ 第二次執行不出現 git clone 式爆炸訊息",
          "already exists and is not an empty directory" not in (r2.stdout + r2.stderr),
          r2.stdout + r2.stderr)
    check("★冪等★ 第二次執行 stderr 無 Python/bash 未捕例外 traceback",
          "Traceback" not in r2.stderr, r2.stderr)
    check("~/.lumos-slim 二次執行後仍是合法 git repo(未被破壞)",
          (fake_home / ".lumos-slim" / ".git").is_dir(), "")

    # 帶 --force 轉發給 install.sh,驗證冪等更新 + 強制重裝可以完整跑到底
    r3 = subprocess.run(["bash", get_sh, "--force"], cwd=str(root),
                        capture_output=True, text=True, env=env)
    check("get.sh --force 轉發給 install.sh,第二次仍可完整跑完 rc0",
          r3.returncode == 0, r3.stdout + r3.stderr)


def t_slim_get_no_git():
    """git 不存在時 get.sh 要給清楚錯誤訊息、rc2,不是 traceback。用限縮 PATH
    (不含 git 所在目錄)模擬 git 缺失。"""
    import tempfile as _tf
    import shutil as _sh2
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-slimget-nogit-"))
    repo = _P(GRAPHCTL).parent.parent
    fake_home = root / "home"
    fake_home.mkdir()
    empty_bin = root / "empty-bin"
    empty_bin.mkdir()

    bash_bin = _sh2.which("bash") or "/bin/bash"
    env = {"HOME": str(fake_home), "PATH": str(empty_bin)}
    get_sh = str(repo / "slim" / "get.sh")
    r = subprocess.run([bash_bin, get_sh], capture_output=True, text=True, env=env)
    check("git 缺失時 get.sh rc2(非 0)", r.returncode == 2, r.stdout + r.stderr)
    check("git 缺失時給清楚錯誤訊息(非 traceback)",
          "git" in r.stderr and "Traceback" not in r.stderr, r.stderr)
    check("~/.lumos-slim 未被建立(失敗於 git 檢查,未走到 clone)",
          not (fake_home / ".lumos-slim").exists(), "")


def t_slim_readme_assertions():
    """README 必要章節與關鍵句的內容斷言(spec [S5])。"""
    from pathlib import Path as _P
    p = _P(GRAPHCTL).parent.parent / "slim" / "README.md"
    txt = p.read_text(encoding="utf-8")
    for key, name in (
        ("lumos search", "進場三步"),
        ("lumos context", "進場三步-context"),
        ("lumos contracts", "進場三步-contracts"),
        ("鐵則", "frontmatter 四條鐵則"),
        ("移除的是入口不是全部程式碼", "功能子集聲明(★後半句才是 helper 澄清★)"),
        ("lumos update", "〈更新方式〉章(2026-08-19 取代凍結聲明)"),
        ("install-hooks.sh", "明講不要跑哪些"),
        ("doctor", "合約鏈與 doctor 解法"),
    ):
        check(f"README 含「{name}」", key in txt, f"缺 {key!r}")
    # ★交付文字掃描器也要掃 README★
    # ★C1 例外(2026-07-31 終審後已人工審查,故意保留;2026-07-31 接手者演練複審追加
    # 第 4 支)★:README 的「doctor 有些建議指向本包沒給的指令」揭露段故意寫出
    # `lumos init`/`lumos update`/`lumos self-audit`/`lumos signoff` 告訴讀者
    # 「這些指令不存在,看到請忽略」——這是自我指涉的誠實揭露,不是意外的懸空引用
    # (不會誤導讀者以為指令存在)。`signoff` 是複審查出的第 4 支:`scripts/lumos`
    # 的 check_regen_provenance()(lint 與 doctor 共用)在 regen 節點缺證據指針時
    # 會建議「走 signoff 升級」,同型未交付指令,同一段揭露一併白名單。掃描器仍要
    # 跑、仍要對其餘內容零容忍,只白名單這四個已審查過的候選——★不寫死數量★:
    # 這份列舉不保證窮盡(該 spec 已被「我列了 N 種/N 支」打臉四次)。
    scanner = str(_P(GRAPHCTL).parent / "slim-scan.py")
    r = subprocess.run([sys.executable, scanner, str(p), "--json"],
                       capture_output=True, text=True)
    import json as _j3
    cands = _j3.loads(r.stdout)["candidates"] if r.stdout.strip() else []
    reviewed_exception = {("init", "prefixed"),   # ("update","prefixed") 2026-08-19 刪:update 已存在,舊「本包沒有」豁免語意反轉
                          ("self-audit", "prefixed"), ("signoff", "prefixed")}
    # ★2026-08-01 新增的「程式碼註解裡也會提到本包沒交付的檔案」揭露段★——同樣是
    # 自我指涉的誠實揭露(告訴讀者這些字串在註解裡看到是正常的)。★但這裡不放行
    # 整個 (token, form)★:上面那組 (token, form) 白名單天生偏寬,同 token/form 的
    # 候選出現在 README 任何一行都會被靜默吃掉(skill 那支守衛就是因此改用四元組)。
    # 這兩條改綁「該段獨有的特徵字串」——換句話說,只有出現在這段揭露裡才放行,
    # 同一個 token 若在別處新長出來仍會炸開。
    reviewed_in_context = (
        ("design-loop", "skill-name", "這些檔案本包都沒交付"),
        ("code-loop", "prose", "這些檔案本包都沒交付"),
    )
    unexpected = [
        c for c in cands
        if (c["token"], c["form"]) not in reviewed_exception
        and not any(c["token"] == t and c["form"] == f and sub in c["text"]
                    for t, f, sub in reviewed_in_context)
    ]
    check("README 無非預期的懸空引用(排除 C1 已審查揭露段例外)",
          not unexpected, str(unexpected))


def t_slim_skill_reference_scan_assertions():
    """★minor-2(2026-07-31 代碼審)★:交付 skill 的 `SKILL.md`/`reference.md` 從來
    沒被任何測試餵進 `slim-scan.py`——`t_slim_readme_assertions` 只掃 README.md。
    這是既有缺口:reference.md 裡確實有一批已人工審過的自我揭露句(告訴讀者「這些
    指令沒交付,看到請忽略」),但沒有任何機械測試守住它們不會被之後的編輯不小心
    改壞、或悄悄多長出新的懸空引用。

    ★白名單求精確,不求寬鬆★:比照 README 用 (token, form) 的作法還不夠精確——
    (token, form) 允許同一 token/form 出現在任何一行都被放行,新增的懸空引用只要
    湊巧撞上已核准的 (token, form) 組合就會被靜默吃掉。這裡改用 (檔名, 行號,
    token, form) 四元組——每一條白名單項目對應唯一一行,新增/搬動都會被判成
    「非預期」而炸開。"""
    from pathlib import Path as _P
    skill_dir = _P(GRAPHCTL).parent.parent / "slim" / "skills" / "lumos-project-notes"
    skill_md = skill_dir / "SKILL.md"
    ref_md = skill_dir / "reference.md"
    scanner = str(_P(GRAPHCTL).parent / "slim-scan.py")
    r = subprocess.run([sys.executable, scanner, str(skill_md), str(ref_md), "--json"],
                       capture_output=True, text=True)
    import json as _j4
    cands = _j4.loads(r.stdout)["candidates"] if r.stdout.strip() else []

    # 已人工審過的自我揭露句(reference.md)—— 每條都是「明講這條指令本精簡版沒
    # 交付」的誠實揭露,不是意外的懸空引用。行號釘死,任何搬動/新增都會落到白
    # 名單外而被下面的斷言抓到。
    reviewed = {
        ("reference.md", 18, "install", "prefixed"),
        ("reference.md", 18, "init", "bare-token"),
        ("reference.md", 59, "install", "bare-token"),
        ("reference.md", 59, "uninstall", "bare-token"),
        ("reference.md", 59, "bootstrap", "bare-token"),
        ("reference.md", 59, "init", "bare-token"),
        ("reference.md", 59, "deinit", "bare-token"),
        ("reference.md", 59, "teardown", "bare-token"),
        ("reference.md", 61, "init", "prefixed"),
        ("reference.md", 61, "self-audit", "prefixed"),
        ("reference.md", 61, "signoff", "prefixed"),
        ("reference.md", 61, "init", "bare-token"),
        ("reference.md", 246, "gov", "bare-token"),
        ("reference.md", 497, "spec-trace", "bare-token"),
        ("reference.md", 653, "self-audit", "prefixed"),
        ("reference.md", 699, "signoff", "bare-token"),
        ("reference.md", 768, "signoff", "bare-token"),
        # ★已審查的假陽性★:這行講的是 `npx playwright install` 裝瀏覽器,跟
        # 「lumos install」無關——prose 形態的已知代價(裸 token 無法分辨語境)。
        ("reference.md", 343, "install", "prose"),
        # ★已審查的假陽性★(2026-09-02):「enforcement 只管『鏈的存在與一致』」這句的
        # enforcement 是英文常用詞(強制力),不是指令引用;2026-09-02 新增 lumos enforcement
        # 指令後才與指令名撞號。prose 形態、語境無關,同 playwright 那條。
        ("reference.md", 484, "enforcement", "prose"),
        # ★已審查的假陽性★(2026-09-29):這三處的 drift 是英文常用詞(漂移),不是指令引用;
        # 新增 lumos drift 指令(存量漂移守衛)後才與指令名撞號。prose 形態、語境無關,同 enforcement 那條。
        ("SKILL.md", 43, "drift", "prose"),
        ("reference.md", 482, "drift", "prose"),
        ("reference.md", 495, "drift", "prose"),
    }
    unexpected = [c for c in cands
                  if (_P(c["file"]).name, c["line"], c["token"], c["form"]) not in reviewed]
    check("skill 交付文字(SKILL.md+reference.md)無非預期的懸空引用",
          not unexpected, str(unexpected))
    # ★反鎖死★:白名單本身不能偷偷變成「反正全部放行」——候選數要等於白名單數,
    # 否則代表掃描器行為變了(候選變少)卻沒人發現、白名單裡有死條目。
    check("skill 候選總數與白名單一一對應(無死條目、無漏網)",
          len(cands) == len(reviewed), f"候選 {len(cands)} / 白名單 {len(reviewed)}")


def t_slim_gate():
    """交付前四道機械驗證(spec [S6])。★四道都不可跳★"""
    import tempfile as _tf, re as _re, json as _j, os as _os, shutil as _sh
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    root = _P(_tf.mkdtemp(prefix="gctl-slimgate-"))
    dist = root / "dist"
    r = subprocess.run([sys.executable, str(repo / "scripts" / "slim-gen.py"),
                        "--outfile", str(dist / "scripts" / "lumos")],
                       capture_output=True, text=True)
    check("gate: 生成 rc0", r.returncode == 0, r.stdout + r.stderr)
    cli = dist / "scripts" / "lumos"

    # 第 1 道 負向:--help choices 不得出現任何移除指令(逐支列名)
    keep = set("""append archive backlinks context contracts decision-add decision-reindex
decision-supersede decisions delguard doctor export guard links lint map new query recent
rel-cascade search set show stale stats sync-verified-by""".split())
    full = subprocess.run([sys.executable, GRAPHCTL, "--help"],
                          capture_output=True, text=True).stdout
    allc = set(_re.search(r"\{([a-z0-9,\-]+)\}", full).group(1).split(","))
    removed = allc - keep
    h = subprocess.run([sys.executable, str(cli), "--help"],
                       capture_output=True, text=True).stdout
    got = set(_re.search(r"\{([a-z0-9,\-]+)\}", h).group(1).split(","))
    check("★第1道 負向★ choices 不含任何移除指令", not (got & removed),
          str(sorted(got & removed)))
    check("★全覆蓋★ 保留∪移除 == --help 全集且零交集",
          (keep | removed) == allc and not (keep & removed), "")

    # 第 2 道 正向:子模式 —— ★驗 spec S6-3 的三來源判準,對真 parser 斷言★
    def _help(*a):
        return subprocess.run([sys.executable, str(cli), *a, "--help"],
                              capture_output=True, text=True).stdout
    # 來源③ 旗標帶 choices → 機械枚舉那類
    check("S6-3: export --format 有 choices(→機械枚舉)",
          "{mermaid,dot,html}" in _help("export").replace(" ", ""), _help("export")[:300])
    # 來源② positional 帶 choices
    check("S6-3: rel-cascade verb 有 choices(→機械枚舉)",
          "{confirm,prune,list,resume,visited}" in _help("rel-cascade").replace(" ", ""),
          _help("rel-cascade")[:300])
    # 來源① subparsers
    g = _help("guard")
    # ★釘的是「子指令能被機械枚舉」,不是「剛好幾支」★:加子指令時照實更新這一行,
    # 不要為了讓它綠而不加子指令。2026-09-22 加了 plan/settle/abandon/required 四支;2026-10-01 加了 kill-rm;2026-10-14 加了 residual-ask/residual。
    check("S6-3: guard 的子指令能被機械枚舉(→有 choices 清單)",
          "{list,scaffold,plan,settle,abandon,required,bind,audit,residual-ask,residual,trace,kill-add,kill-rm,kill}" in g.replace(" ", ""), g[:300])
    # 純旗標型:整份 help 不得出現任何 choices 的 {..} 形式
    for cmd in ("search", "archive"):
        check(f"S6-3: {cmd} 無任何 choices(→純旗標型)", "{" not in _help(cmd), _help(cmd)[:300])
    vault = mkvault()
    d = subprocess.run([sys.executable, str(cli), "--vault", str(vault), "doctor"],
                       capture_output=True, text=True)
    # ★C3(2026-07-31 終審)★:純 rc in (0,1) 收不住「未捕捉例外」——Python 未捕例外
    # 就是 exit 1,跟正常「發現 issue」的 rc=1 撞號;審查員注入
    # `_totally_undefined_helper()` 進 run_doctor,rc=1 + 完整 traceback 照樣被這條
    # 斷言收下。加兩道:①stderr 不得含 Traceback ②stdout 必須真的跑到收尾摘要行
    # (「─────」分隔線後的「圖譜健康」或「發現 N 個 issue」)——這行只有 run_doctor
    # 正常跑完全部檢查才會印,NameError 會在印到這裡前就整支炸掉,stdout 提早截斷。
    check("★正向 doctor 實跑★(不只 --help)",
          d.returncode in (0, 1) and "Traceback" not in d.stderr,
          d.stderr[:300])
    check("★正向 doctor 實跑★ stdout 真的跑到收尾摘要(未被例外提早截斷)",
          ("圖譜健康" in d.stdout or "個 issue" in d.stdout) and "篇)" in d.stdout,
          d.stdout[-300:] + "|STDERR|" + d.stderr[:300])

    # 第 3 道 等價:goldset search 30 條,完整版 vs 精簡版結果一致
    # ★C2(2026-07-31 終審)★:原本跑在 mkvault() 的空 vault 上——四個空資料夾 + 一篇
    # MOC,兩邊 search 都回空字串,這道閘等於在比 '' == ''、把 cmd_search 掏空也
    # 10/10 PASS。改跑在本 repo 自己的 docs/lumos-toolchain-knowledge(唯讀 search,
    # 不寫入;spec:243 要求「須先定死跑哪個 vault」——goldset 的 snapshot_commit
    # 就是這份 vault 某個舊版本,用同一份 vault 最貼近原意)。先驗證完整版在這個
    # vault 上 30 條全部非空,否則等於只是換了個空 vault、沒解掉真問題。
    real_vault = repo / "docs" / "lumos-toolchain-knowledge"
    gs = _j.loads((repo / "governance" / "eval" / "retrieval-goldset.json")
                  .read_text(encoding="utf-8"))
    all_qs = [q["query"] for q in gs["search"]]
    nonempty = 0
    for q in all_qs:
        a0 = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(real_vault),
                             "search", q, "--files-only"], capture_output=True, text=True)
        if a0.stdout.strip():
            nonempty += 1
    check("★C2★ 完整版在真 vault 上 30 條 goldset 查詢皆非空(防退化成空 vault假守衛)",
          nonempty == len(all_qs), f"{nonempty}/{len(all_qs)} 非空")

    qs = [q["query"] for q in gs["search"][:10]]      # 取前 10 條做冒煙,全量在 Step 4
    same = 0
    for q in qs:
        a = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(real_vault),
                            "search", q, "--files-only"], capture_output=True, text=True)
        b = subprocess.run([sys.executable, str(cli), "--vault", str(real_vault),
                            "search", q, "--files-only"], capture_output=True, text=True)
        if a.stdout == b.stdout:
            same += 1
    check("★第3道 等價★ search 前10條兩版一致(真 vault)", same == len(qs), f"{same}/{len(qs)}")

    # 第 4 道 真機預演在 Step 4 手動跑(需乾淨 HOME)


def t_slim_gate_search_equivalence_counterfactual():
    """★C2 反事實(spec:268)★:第 3 道等價驗證的價值全在「壞掉時會不會擋」。
    故意在精簡版產物副本裡竄改排序(reverse 掉 `_rank_score_candidates` 的回傳
    順序,模擬「行級手術動到排序參數」這種真會發生的壞法),重跑與 t_slim_gate
    完全同款的比對邏輯,斷言 same != 10——這道閘必須翻紅,不能永遠 PASS。"""
    import tempfile as _tf, json as _j
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    root = _P(_tf.mkdtemp(prefix="gctl-slimgate-cf3-"))
    dist_cli = root / "lumos"
    r = subprocess.run([sys.executable, str(repo / "scripts" / "slim-gen.py"),
                        "--outfile", str(dist_cli)],
                       capture_output=True, text=True)
    check("★C2 反事實★ fixture: 生成 rc0", r.returncode == 0, r.stdout + r.stderr)

    text = dist_cli.read_text(encoding="utf-8")
    marker = "        scored = _rank_score_candidates(env, term, list(_cand_hits))"
    check("★C2 反事實★ 產物含預期的排序呼叫(竄改點存在,前提沒漂移)",
          marker in text, "")
    tampered = text.replace(marker, marker + "\n        scored = list(reversed(scored))", 1)
    check("★C2 反事實★ 竄改確實改到檔案內容", tampered != text, "")
    dist_cli.write_text(tampered, encoding="utf-8")
    dist_cli.chmod(0o755)

    real_vault = repo / "docs" / "lumos-toolchain-knowledge"
    gs = _j.loads((repo / "governance" / "eval" / "retrieval-goldset.json")
                  .read_text(encoding="utf-8"))
    qs = [q["query"] for q in gs["search"][:10]]
    same = 0
    diverged = []
    for q in qs:
        a = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(real_vault),
                            "search", q, "--files-only"], capture_output=True, text=True)
        b = subprocess.run([sys.executable, str(dist_cli), "--vault", str(real_vault),
                            "search", q, "--files-only"], capture_output=True, text=True)
        if a.stdout == b.stdout:
            same += 1
        else:
            diverged.append(q)
    check("★C2 反事實★ 竄改排序後,等價閘必翻紅(same 不再是 10/10)",
          same != len(qs), f"same={same}/{len(qs)}, 有差異的查詢={diverged}")


def t_slim_gate_doctor_nameerror_counterfactual():
    """★C3 反事實★:第 2 道「doctor 實跑」的斷言(★正向 doctor 實跑★)存在的理由
    正是「精簡版 doctor 會壞要抓得到」——行級手術最典型的故障就是砍到還被引用的
    函式,執行期 NameError。故意在精簡版產物副本裡的 `run_doctor` 開頭塞一顆地雷
    (`_totally_undefined_helper()`),斷言 t_slim_gate 現在用的斷言邏輯
    (`Traceback not in stderr` 且 stdout 有收尾摘要)會抓到它翻紅。"""
    import tempfile as _tf
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    root = _P(_tf.mkdtemp(prefix="gctl-slimgate-cf2-"))
    dist_cli = root / "lumos"
    r = subprocess.run([sys.executable, str(repo / "scripts" / "slim-gen.py"),
                        "--outfile", str(dist_cli)],
                       capture_output=True, text=True)
    check("★C3 反事實★ fixture: 生成 rc0", r.returncode == 0, r.stdout + r.stderr)

    text = dist_cli.read_text(encoding="utf-8")
    marker = "def run_doctor(env: Env, strict: bool, color: bool, suggest=False, ci=False, verbose=False, touched=None, capped=False):"  # 2026-08-21 +verbose(體檢 #10);2026-09-22 +touched(本機只擋碰到的);2026-12-15 +capped(--ci 的全列拆出來)
    check("★C3 反事實★ 產物含預期的 run_doctor 簽名(竄改點存在,前提沒漂移)",
          marker in text, "")
    tampered = text.replace(
        marker, marker + "\n    _totally_undefined_helper()  # ★注入的 NameError★", 1)
    check("★C3 反事實★ 竄改確實改到檔案內容", tampered != text, "")
    dist_cli.write_text(tampered, encoding="utf-8")
    dist_cli.chmod(0o755)

    vault = mkvault()
    d = subprocess.run([sys.executable, str(dist_cli), "--vault", str(vault), "doctor"],
                       capture_output=True, text=True)
    check("★C3 反事實★ 注入 NameError 後確實 rc=1(前提成立)", d.returncode == 1,
          f"rc={d.returncode} stderr={d.stderr[:200]}")
    gate_ok = (d.returncode in (0, 1) and "Traceback" not in d.stderr
               and (("圖譜健康" in d.stdout or "個 issue" in d.stdout) and "篇)" in d.stdout))
    check("★C3 反事實★ 注入 NameError 後,doctor 實跑閘必翻紅(不是被 rc in (0,1) 放行)",
          not gate_ok, f"stderr含Traceback={'Traceback' in d.stderr}, stdout尾={d.stdout[-200:]!r}")


def t_slim_gen_dist_ships_entrypoints():
    """★交付包完整性★:slim-gen 組交付包時只複製了 install.sh/README.md/skills,
    漏了 get.sh(curl|bash 入口)與 uninstall.sh——接手者拿到的包裡沒有一行安裝
    入口、也沒有卸載腳本,等於那些功能不存在。★2026-08 Task 13 擴充★:安裝/卸載
    邏輯搬進 Python 後,`install.py`/`uninstall.py` 才是真正的邏輯所在,`.sh`
    只是薄殼——漏了任一個都會讓 `.sh` 呼叫失敗;`.ps1` 三支(install/uninstall/
    get)是 Windows 入口,同樣不可漏。斷言生成後 dist/ 內含全部入口,且 `.sh`
    三支保留可執行位元(組包用 shutil.copy2 保留 mode,但仍要機械鎖住,防止改用
    別的複製方式時悄悄退化成 0o644)——`.py`/`.ps1` 的可執行性不靠 Unix mode
    bit(前者一律經薄殼 `python <path>` 呼叫,後者靠 Windows PowerShell 執行
    原則),不檢查可執行位元。"""
    import tempfile as _tf
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    root = _P(_tf.mkdtemp(prefix="gctl-slimdist-"))
    dist = root / "dist"
    r = subprocess.run([sys.executable, str(repo / "scripts" / "slim-gen.py"),
                        "--outfile", str(dist / "scripts" / "lumos")],
                       capture_output=True, text=True)
    check("slim-gen rc0", r.returncode == 0, r.stdout + r.stderr)

    expected = ["get.sh", "get.ps1",
                "uninstall.sh", "uninstall.py", "uninstall.ps1",
                "install.sh", "install.py", "install.ps1",
                "README.md", "claude-block.md",
                "scripts/lumos", "skills/lumos-project-notes/SKILL.md"]
    for rel in expected:
        p = dist / rel
        check(f"dist/{rel} 存在", p.is_file(), f"{p} 不存在")

    for rel in ("get.sh", "uninstall.sh", "install.sh"):
        p = dist / rel
        if p.is_file():
            mode = p.stat().st_mode & 0o111
            check(f"dist/{rel} 有可執行位元", mode != 0, oct(p.stat().st_mode))


def t_slim_install_guard_rejects_empty_dir():
    """★注入目標守衛,第一層★:空目錄(無 `.git`/無 `docs/*-knowledge/`/無既有
    `CLAUDE.md`)——這裡看起來不是專案根,拒絕 rc=2,且 `CLAUDE.md` 不得被建立。
    ★誠實邊界★:這層擋的是「在 `~` 或隨便一個目錄下誤跑」,不是那兩次真實事故
    (事故發生的目錄本身就有 .git/CLAUDE.md/docs/*-knowledge,像不像專案根這層
    完全擋不住——那是第二層的事,見 `t_slim_install_guard_rejects_source_repo`)。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-guard-empty-"))
    repo = _P(GRAPHCTL).parent.parent

    pkg = _slim_make_pkg_at(root / "pkg")
    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    empty = root / "empty"
    empty.mkdir()

    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(empty),
                       capture_output=True, text=True, env=env)
    check("★第一層★ 空目錄 → rc=2", r.returncode == 2, r.stdout + r.stderr)
    check("★第一層★ CLAUDE.md 未被建立", not (empty / "CLAUDE.md").exists(), "")
    check("★第三層★ 輸出含目標絕對路徑(即使被拒絕也要印)",
          str(empty) in r.stdout, r.stdout)
    check("拒絕訊息講清楚檢查了什麼",
          ".git" in (r.stdout + r.stderr) and "docs" in (r.stdout + r.stderr), r.stdout + r.stderr)


def t_slim_install_guard_rejects_home_dir():
    """★注入目標守衛,第一層特例★:`$(pwd)` == `$HOME` → 一律拒絕,就算
    `$HOME` 底下剛好有 `.git`(一般規則會因為有 .git 而放行,這條特例硬擋
    優先於一般規則)。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-guard-home-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    (fake_home / ".git").mkdir(parents=True)   # ★就算 $HOME 底下有 .git 也要拒絕★
    env = dict(_os.environ, HOME=str(fake_home))

    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(fake_home),
                       capture_output=True, text=True, env=env)
    check("★第一層特例★ cwd==$HOME(即使有 .git)→ rc=2", r.returncode == 2, r.stdout + r.stderr)
    check("★第一層特例★ CLAUDE.md 未被建立", not (fake_home / "CLAUDE.md").exists(), "")


def t_slim_install_guard_rejects_source_repo():
    """★注入目標守衛,第二層(核心)★:目標目錄同時具備
    `skills/lumos-project-notes/`+`scripts/lumos`+`scripts/templates/graph-
    discipline.md` 三件套 → 判定是 lumos 工具鏈的來源 repo,不是要交接的專案,
    拒絕 rc=2、`CLAUDE.md` 不得被動。這個假目錄★刻意也帶 `.git`/既有
    `CLAUDE.md`★(模擬真實事故現場——第一層完全擋不住,只有這層擋得住)。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-guard-src-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    # 假的「來源 repo」目標——三件套齊備,且★也★有 .git/docs/*-knowledge/
    # CLAUDE.md(第一層那些條件全部成立),證明真正擋下它的是第二層。
    src = root / "fake-source-repo"
    (src / "skills" / "lumos-project-notes").mkdir(parents=True)
    (src / "skills" / "lumos-project-notes" / "SKILL.md").write_text("# skill\n", encoding="utf-8")
    (src / "scripts" / "templates").mkdir(parents=True)
    (src / "scripts" / "lumos").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (src / "scripts" / "templates" / "graph-discipline.md").write_text("# tpl\n", encoding="utf-8")
    (src / ".git").mkdir()
    (src / "docs" / "fake-knowledge").mkdir(parents=True)
    original = "# 來源 repo 自己的 CLAUDE.md\n\n不該被動。\n"
    (src / "CLAUDE.md").write_text(original, encoding="utf-8")

    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(src),
                       capture_output=True, text=True, env=env)
    check("★第二層★ 三件套齊備 → rc=2(即使第一層條件全成立)",
          r.returncode == 2, r.stdout + r.stderr)
    check("★第二層★ CLAUDE.md 完全未被動(byte-equal)",
          (src / "CLAUDE.md").read_text(encoding="utf-8") == original, "")
    check("★第二層★ 訊息明講這是來源 repo",
          "來源 repo" in (r.stdout + r.stderr), r.stdout + r.stderr)


def t_slim_install_guard_repro_real_incident():
    """★重現真實事故,對本 repo 實跑★:那兩次子代理忘記先 cd 進交付包
    clone,直接在本 repo(lumos 工具鏈來源 repo)根目錄跑的是**生成出來的
    `dist/install.sh`**——用 `scripts/slim-gen.py` 重新生成一份 `dist/`
    (與那兩次事故實際執行的產物同形),以 cwd=本 repo 根目錄執行它,必須被
    第二層擋下、rc=2、`CLAUDE.md` 完全未被動。
    ★2026-08-01 獨立審計抓到的假陽性,回歸測試(不要重蹈)★:原版直接對
    `slim/install.sh` 原始檔以 repo 根為 cwd 執行——但 `slim/` 底下沒有
    `scripts/lumos`,會先撞上與本守衛完全無關的套件完整性檢查
    `[ -f "${PKG}/scripts/lumos" ]` 提前以 rc=2 退出,測試斷言剛好也是
    rc=2/CLAUDE.md 未變,**看起來像綠燈但其實沒測到守衛邏輯本身**——把
    layer 2 的判斷式整段刪掉,這個(舊版的)測試依然會通過。改用真正生成的
    `dist/install.sh`(PKG 解到 `dist/`,`scripts/lumos`/`skills/lumos-
    project-notes` 都在,套件完整性檢查會過,測試才會真的走進守衛邏輯)
    並額外斷言訊息含「來源 repo」字樣,確保真的是第二層擋下而非其他原因。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-realrepo-"))
    dist = root / "dist"
    g = subprocess.run([sys.executable, str(repo / "scripts" / "slim-gen.py"),
                        "--outfile", str(dist / "scripts" / "lumos")],
                       capture_output=True, text=True)
    check("★重現事故★ fixture: slim-gen 生成 rc0", g.returncode == 0, g.stdout + g.stderr)

    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    before = (repo / "CLAUDE.md").read_bytes()
    r = subprocess.run(["bash", str(dist / "install.sh")], cwd=str(repo),
                       capture_output=True, text=True, env=env)
    after = (repo / "CLAUDE.md").read_bytes()
    check("★重現事故★ 在本 repo 根目錄跑生成出來的 dist/install.sh → rc=2",
          r.returncode == 2, r.stdout + r.stderr)
    check("★重現事故★ 本 repo 的 CLAUDE.md 完全未被動(byte-equal)",
          after == before, "")
    check("★重現事故★ 訊息明講這是來源 repo(確認真的是第二層擋下,不是套件完整性檢查誤打誤撞)",
          "來源 repo" in (r.stdout + r.stderr), r.stdout + r.stderr)


def t_slim_install_guard_here_bypasses():
    """★逃生閥★:`--here` 能繞過第一、二層——連來源 repo 三件套都齊備的目錄,
    加了 `--here` 也放行(第三層的印出目標仍然要出現)。
    ★2026-08-01 代碼審第四輪抓到的稻草人回歸測試,不要重蹈★:舊版 fixture 是
    一個空目錄——空目錄永遠不會滿足第二層(需 `skills/lumos-project-notes/`+
    `scripts/lumos`+`scripts/templates/graph-discipline.md` 三件套齊備)的判定
    條件,所以舊版只驗到「`--here` 繞過第一層」,把第二層判斷式整段刪掉這條測試
    照樣綠——那半個逃生閥零回歸覆蓋。改用與 `t_slim_install_guard_rejects_
    source_repo` 同款的假來源 repo fixture(三件套齊備 + 也帶 .git/CLAUDE.md,
    模擬真實事故現場),先跑一次不帶 `--here` 斷言確實被第二層擋下(rc=2),
    再跑一次帶 `--here` 斷言確實放行(rc=0、CLAUDE.md 被更新)——這樣才是真的
    證明 `--here` 繞過的是第二層,不是巧合。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-guard-here-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    # 假的「來源 repo」目標——三件套齊備,且也有 .git/docs/*-knowledge/
    # CLAUDE.md(第一層條件全部成立),與 t_slim_install_guard_rejects_source_repo
    # 同款,確保這是第二層在擋、不是第一層。
    src = root / "fake-source-repo"
    (src / "skills" / "lumos-project-notes").mkdir(parents=True)
    (src / "skills" / "lumos-project-notes" / "SKILL.md").write_text("# skill\n", encoding="utf-8")
    (src / "scripts" / "templates").mkdir(parents=True)
    (src / "scripts" / "lumos").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (src / "scripts" / "templates" / "graph-discipline.md").write_text("# tpl\n", encoding="utf-8")
    (src / ".git").mkdir()
    (src / "docs" / "fake-knowledge").mkdir(parents=True)
    original = "# 來源 repo 自己的 CLAUDE.md\n\n不該被動。\n"
    (src / "CLAUDE.md").write_text(original, encoding="utf-8")

    # 不帶 --here:先證明這個 fixture 真的會被第二層擋下(不是空手放行)。
    r_blocked = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(src),
                               capture_output=True, text=True, env=env)
    check("★前置★ 不帶 --here → 確實被第二層擋下(rc=2)",
          r_blocked.returncode == 2, r_blocked.stdout + r_blocked.stderr)
    check("★前置★ 擋下時 CLAUDE.md 未被動(byte-equal)",
          (src / "CLAUDE.md").read_text(encoding="utf-8") == original, "")

    # 帶 --here:同一個來源 repo 三件套齊備的目錄,加了 --here 應該放行。
    r = subprocess.run(["bash", str(pkg / "install.sh"), "--here"], cwd=str(src),
                       capture_output=True, text=True, env=env)
    check("★--here★ 來源 repo 三件套齊備 + --here → rc=0(繞過第二層)",
          r.returncode == 0, r.stdout + r.stderr)
    check("★--here★ CLAUDE.md 確實被更新(不再是安裝前原文)",
          (src / "CLAUDE.md").read_text(encoding="utf-8") != original, "")
    check("★--here★ 第三層印出仍然出現(不因 --here 而略過)",
          str(src) in r.stdout, r.stdout)


def t_slim_install_guard_normal_project_still_works():
    """★既有行為不得退化★:正常專案(有 `.git`)照常成功——守衛只擋不像專案根
    /來源 repo 的情境,不影響一般用法。附帶斷言第三層的目標印出確實存在。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-guard-normal-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)
    env = dict(_os.environ, HOME=str(fake_home))

    proj = root / "proj"
    proj.mkdir()
    subprocess.run(["git", "init", "-q", str(proj)], check=True)

    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                       capture_output=True, text=True, env=env)
    check("★正常專案★ 有 .git → rc=0", r.returncode == 0, r.stdout + r.stderr)
    check("★正常專案★ CLAUDE.md 確實被建立/更新", (proj / "CLAUDE.md").exists(), "")
    check("★第三層★ 目標絕對路徑印在輸出裡", str(proj) in r.stdout, r.stdout)


def t_slim_install_symlink_cwd_audit_path_matches_write_path():
    """★MINOR(2026-08-01 代碼審第四輪,bash 版本的原始缺陷/回歸情境)★:第三層
    守衛與 CLAUDE.md 寫入路徑計算必須用同一套「已解 symlink 的實體路徑」,不能
    一個用 `pwd -P`、另一個用素樸 `$(pwd)`——否則透過 symlink 進入專案目錄時,
    守衛稽核印出的「將修改: …」路徑會跟真正寫入完成後回報的路徑字串不一致。

    ★2026-08 Task 13 搬成 Python 後,這整類 bug 已被結構性消滅★:邏輯全部搬進
    `install.py`,`目標專案`/`將修改` 兩行印出的路徑與實際寫入用的路徑都來自
    同一個 `target_dir = Path.cwd().resolve()`(`Path.cwd()` 底層呼叫
    `os.getcwd()`,這一律回傳實體路徑,不像 bash 的 `pwd` 內建指令有「邏輯路徑
    ($PWD 追蹤)」與「實體路徑(`-P`)」兩種形式可能被混用)——沒有第二種路徑
    表示法可以拿來跟它打架,也就不存在「一個用 -P、另一個沒用」這種可以犯的
    錯誤。本測試因此從「回歸測試」變成「結構不可能重現的反事實確認」:即使刻意
    透過 symlink cwd + 模擬互動 shell 已 `cd` 進 symlink 的情境(`env
    PWD=<symlink 路徑>`,原 bash 版本用來逼出分歧的手法,這裡沿用只是為了不
    削弱涵蓋面),斷言仍然必須成立——如果將來有人回頭在 install.sh 薄殼裡加
    了什麼繞過 install.py、自己算路徑的邏輯,這條測試才擋得住。"""
    import tempfile as _tf, os as _os, re as _re
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-symlink-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)

    real_proj = root / "real-proj"
    real_proj.mkdir()
    subprocess.run(["git", "init", "-q", str(real_proj)], check=True)

    link_proj = root / "link-proj"
    link_proj.symlink_to(real_proj, target_is_directory=True)

    # ★關鍵★:顯式把 $PWD 設成 symlink 路徑,模擬互動 shell 已 cd 進 symlink
    # 後再呼叫本腳本的情境——沒有這行,子行程的 bash 起手 PWD 會直接落回
    # getcwd() 的實體路徑,測不出 `pwd` 與 `pwd -P` 的分歧。
    env = dict(_os.environ, HOME=str(fake_home), PWD=str(link_proj))

    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(link_proj),
                       capture_output=True, text=True, env=env)
    check("symlink cwd 安裝 rc0", r.returncode == 0, r.stdout + r.stderr)

    m_target = _re.search(r"^將修改: (.+)$", r.stdout, _re.MULTILINE)
    m_done = _re.search(r"^✓ CLAUDE\.md 精簡版紀律區塊已安裝/更新: (.+)$", r.stdout, _re.MULTILINE)
    check("輸出含「將修改:」稽核行", m_target is not None, r.stdout)
    check("輸出含「✓ …已安裝/更新:」收尾行", m_done is not None, r.stdout)

    if m_target and m_done:
        audit_path = m_target.group(1).strip()
        written_path = m_done.group(1).strip()
        check("★稽核路徑與實際寫入路徑字串一致★ (改回素樸 $(pwd) 會在這裡翻紅)",
              audit_path == written_path,
              f"稽核: {audit_path!r}  實際寫入: {written_path!r}")
        check("★兩者皆已解 symlink(實體路徑,非 symlink 邏輯路徑)★",
              str(link_proj) not in audit_path and str(link_proj) not in written_path,
              f"稽核: {audit_path!r}  實際寫入: {written_path!r}  symlink路徑: {link_proj}")

    real_claude_md = real_proj / "CLAUDE.md"
    check("CLAUDE.md 確實寫在實體路徑底下", real_claude_md.exists(), "")


def _slim_min_path_env():
    """組一個「足夠跑 bash/python3/git,但不含任何 ~/.local/bin」的最小 PATH
    字串——供 Windows PATH 提示測試模擬「使用者 PATH 沒加這個路徑」的情境,
    同時不因為限縮過頭連 python3/bash/git 本身都找不到而讓 fixture 先炸掉。"""
    import shutil as _sh2
    from pathlib import Path as _P
    dirs = []
    for exe in (sys.executable, _sh2.which("bash"), _sh2.which("git")):
        if exe:
            d = str(_P(exe).parent)
            if d not in dirs:
                dirs.append(d)
    dirs += ["/usr/bin", "/bin"]
    return ":".join(dirs)


def t_slim_install_sh_forwards_args():
    """★薄殼轉發參數(2026-08 Task 13 新增)★:`install.sh` 現在只是薄殼,真正
    邏輯全在同目錄的 `install.py`——這條測試只驗「轉發」這一件事本身,不牽涉
    `install.py` 的任何業務邏輯:用一支*假* `install.py`(只把收到的 `sys.argv`
    原樣印成 JSON)取代真正的實作,跑 `install.sh --force --here extra-arg`,
    斷言 `install.sh` 轉發給它的參數逐一、逐序與命令列輸入相同。★不用真正的
    install.py★是刻意的——這樣才是對「轉發」這個行為的獨立單元測試,不會被
    `install.py` 內部邏輯(例如三層守衛提前 rc2)污染,那些已經有專屬測試蓋。"""
    import tempfile as _tf, json as _j
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-fwd-"))
    repo = _P(GRAPHCTL).parent.parent

    pkg = root / "pkg"
    pkg.mkdir()
    import shutil as _sh
    _sh.copy2(repo / "slim" / "install.sh", pkg / "install.sh")
    (pkg / "install.sh").chmod(0o755)
    (pkg / "install.py").write_text(
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        "print(json.dumps(sys.argv[1:]))\n",
        encoding="utf-8")

    r = subprocess.run(["bash", str(pkg / "install.sh"), "--force", "--here", "extra-arg"],
                       cwd=str(root), capture_output=True, text=True)
    check("薄殼轉發:rc0(假 install.py 直接印完就結束)", r.returncode == 0, r.stdout + r.stderr)
    got = _j.loads(r.stdout.strip())
    check("★薄殼原樣轉發參數,逐一逐序相同★",
          got == ["--force", "--here", "extra-arg"], f"轉發到: {got}")


def t_slim_uninstall_sh_forwards_args():
    """★薄殼轉發參數★:與 `t_slim_install_sh_forwards_args` 對稱,驗
    `uninstall.sh` → `uninstall.py` 的參數轉發。"""
    import tempfile as _tf, json as _j
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-fwd2-"))
    repo = _P(GRAPHCTL).parent.parent

    pkg = root / "pkg"
    pkg.mkdir()
    import shutil as _sh
    _sh.copy2(repo / "slim" / "uninstall.sh", pkg / "uninstall.sh")
    (pkg / "uninstall.sh").chmod(0o755)
    (pkg / "uninstall.py").write_text(
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        "print(json.dumps(sys.argv[1:]))\n",
        encoding="utf-8")

    r = subprocess.run(["bash", str(pkg / "uninstall.sh"), "--force"],
                       cwd=str(root), capture_output=True, text=True)
    check("薄殼轉發:rc0(假 uninstall.py 直接印完就結束)", r.returncode == 0, r.stdout + r.stderr)
    got = _j.loads(r.stdout.strip())
    check("★薄殼原樣轉發參數★", got == ["--force"], f"轉發到: {got}")


def t_slim_install_windows_creates_cmd_shim():
    """★Windows 分支邏輯測試,非真機驗證★(2026-08 Task 13)——這台機器沒有
    Windows,無法驗證真實 `.cmd` 檔案系統/PATH 行為;用
    `LUMOS_SLIM_SIMULATE_WINDOWS=1` 環境變數(見 `install.py` 的 `IS_WIN`
    定義)逼同一份 Python 程式碼走 Windows 分支,驗證的是★程式邏輯本身★:
    ①產生 `lumos.cmd` shim,內容用 `%~dp0`(批次檔自己所在目錄)相對定位、
    不寫死 PKG 絕對路徑(維持「複製後與交付包解耦」,`~/.lumos-slim` 事後被
    砍掉也不影響已裝好的東西——這是 Unix 版 `cp` 就自帶的特性,Windows shim
    若寫死 PKG 路徑就會喪失這個特性)②同時複製一份 `lumos`(shim 實際呼叫的
    目標,內容與 `scripts/lumos` 逐位元組相同)③★不★對 `lumos` 執行
    chmod +x(Windows 不需要;驗證「真的沒呼叫 chmod」最直接的方式就是看
    可執行位元有沒有被設起來——Unix 分支跑同一支 fixture 一定會設起來)
    ④manifest 記錄的 `bin_sha256` 是 `lumos`(內容副本)的雜湊,直接可以拿
    `scripts/lumos` 來源比對,語意跟 Unix 版一致(shim 本身內容固定、跟安裝
    位置無關,拿它當比對基準沒有鑑別力,故不採用它)。
    ★測不到什麼★:mklink、真實 cmd.exe/PowerShell 執行 `.cmd` 的行為、
    Windows PATH 環境變數的真實生效方式——這些只有真機才驗得到,見
    `slim/README.md`〈支援平台〉的誠實聲明,不要把這條測試的綠燈誤讀成
    「Windows 已完整驗證」。"""
    import tempfile as _tf, os as _os, hashlib as _hl, json as _j
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-win-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)

    proj = root / "proj"
    proj.mkdir()
    subprocess.run(["git", "init", "-q", str(proj)], check=True)

    env = dict(_os.environ, HOME=str(fake_home), LUMOS_SLIM_SIMULATE_WINDOWS="1")
    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                       capture_output=True, text=True, env=env)
    check("Windows 模擬安裝 rc0", r.returncode == 0, r.stdout + r.stderr)

    dst_shim = fake_home / ".local" / "bin" / "lumos.cmd"
    dst_script = fake_home / ".local" / "bin" / "lumos"
    check("★產生 .cmd shim★", dst_shim.is_file(), "")
    shim_text = dst_shim.read_text(encoding="utf-8") if dst_shim.is_file() else ""
    check("★shim 用 %~dp0 相對定位★", "%~dp0" in shim_text, shim_text)
    check("★shim 不寫死 PKG 絕對路徑(維持與交付包解耦)★", str(pkg) not in shim_text, shim_text)
    check("★同時複製 lumos 內容副本(shim 呼叫的目標)★", dst_script.is_file(), "")
    if dst_script.is_file():
        check("★不 chmod +x(Windows 分支跳過,證明走的是那個分支而非誤判)★",
              dst_script.stat().st_mode & 0o111 == 0, oct(dst_script.stat().st_mode))
        check("★lumos 內容副本與 PKG 來源逐位元組相同★",
              dst_script.read_bytes() == (pkg / "scripts" / "lumos").read_bytes(), "")

    manifest_path = fake_home / ".local" / "share" / "lumos-slim" / "manifest.json"
    check("manifest 已寫", manifest_path.is_file(), "")
    if manifest_path.is_file() and dst_script.is_file():
        data = _j.loads(manifest_path.read_text(encoding="utf-8"))
        expect_sha = _hl.sha256(dst_script.read_bytes()).hexdigest()
        check("★manifest bin_sha256 對應 lumos 內容副本,與 Unix 版語意一致★",
              data.get("bin_sha256") == expect_sha, str(data))


def t_slim_install_windows_path_hint_message():
    """★Windows 分支邏輯測試,非真機驗證★:PATH 缺 `~/.local/bin` 時,提示
    文字要分平台——Windows 講「系統環境變數」,Unix 講 shell 設定檔(見
    `install.py` main() 結尾的分支)。用同一個假交付包分別跑兩次安裝(一次
    一般環境、一次 `LUMOS_SLIM_SIMULATE_WINDOWS=1`),兩次都把 PATH 限縮成
    不含 `~/.local/bin`(但仍含 python3/bash/git,見 `_slim_min_path_env`,
    否則薄殼自己會先因為找不到 python 而 rc2,測不到真正要測的分支),斷言
    兩次印出的提示文字確實不同、且各自命中各自平台的關鍵字。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-winpath-"))
    pkg = _slim_make_pkg_at(root / "pkg")
    min_path = _slim_min_path_env()

    def _run(simulate_win):
        tag = "win" if simulate_win else "unix"
        fake_home = root / f"home-{tag}"
        (fake_home / ".local" / "bin").mkdir(parents=True)
        proj = root / f"proj-{tag}"
        proj.mkdir()
        subprocess.run(["git", "init", "-q", str(proj)], check=True)
        env = dict(_os.environ, HOME=str(fake_home), PATH=min_path)
        if simulate_win:
            env["LUMOS_SLIM_SIMULATE_WINDOWS"] = "1"
        else:
            env.pop("LUMOS_SLIM_SIMULATE_WINDOWS", None)
        return subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                              capture_output=True, text=True, env=env)

    r_unix = _run(False)
    r_win = _run(True)
    check("Unix 模擬安裝 rc0", r_unix.returncode == 0, r_unix.stdout + r_unix.stderr)
    check("Windows 模擬安裝 rc0", r_win.returncode == 0, r_win.stdout + r_win.stderr)
    check("★Unix 提示含「shell 設定檔」字樣★", "shell 設定檔" in r_unix.stderr, r_unix.stderr)
    check("★Windows 提示含「系統環境變數」字樣★", "系統環境變數" in r_win.stderr, r_win.stderr)
    check("★兩平台提示文字確實不同★", r_unix.stderr != r_win.stderr, "")


def t_slim_uninstall_windows_removes_paired_files():
    """★Windows 分支邏輯測試,非真機驗證★:卸載時 `lumos.cmd` shim 與 `lumos`
    內容副本要成對移除(不是只清掉其中一個留下孤兒檔)。用
    `LUMOS_SLIM_SIMULATE_WINDOWS=1` 裝一次、卸載一次(--force,聚焦驗證『配
    對』這件事本身,不糾結 sha256 比對邏輯——那條已有 Unix 版的等價測試蓋過,
    Windows 分支共用同一段比對程式碼)。斷言卸載後兩個檔案都不見了。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-winrm-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    _slim_copy_uninstall_files(pkg)
    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)

    proj = root / "proj"
    proj.mkdir()
    subprocess.run(["git", "init", "-q", str(proj)], check=True)

    env = dict(_os.environ, HOME=str(fake_home), LUMOS_SLIM_SIMULATE_WINDOWS="1")
    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ Windows 模擬安裝 rc0", ri.returncode == 0, ri.stdout + ri.stderr)

    dst_shim = fake_home / ".local" / "bin" / "lumos.cmd"
    dst_script = fake_home / ".local" / "bin" / "lumos"
    check("★前置★ .cmd shim 與內容副本都已裝上", dst_shim.is_file() and dst_script.is_file(), "")

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh"), "--force"], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("Windows 模擬卸載 rc0", ru.returncode == 0, ru.stdout + ru.stderr)
    check("★lumos.cmd shim 已移除★", not dst_shim.exists(), "")
    check("★lumos 內容副本已移除(成對清除,無孤兒檔)★", not dst_script.exists(), "")


def t_slim_uninstall_windows_orphan_cmd_shim_removed():
    """★Windows 分支邏輯測試,非真機驗證★(2026-08 Task 16,②MAJOR,紅→綠鎖
    行為):修復前 `uninstall.py` 的 `if dst_script.exists() or
    dst_script.is_symlink():` 把整個 `lumos.cmd`(`dst_shim`)移除邏輯都巢狀在
    底下——`lumos` 不存在但 `lumos.cmd` 還在(使用者手滑只刪了 `lumos`,忘了
    刪 `.cmd`)時,外層 `if` 直接判假,整段(含 `--force` 分支)都跳過,孤兒
    `lumos.cmd` 永遠清不掉、`--force` 也救不了——牴觸 `uninstall.py` 自己
    docstring 講的「兩者總是成對安裝/移除」,也是 install.py 那邊 Task 14②
    已經修過的「碰撞偵測要同時看兩個檔案」的鏡像缺口。

    先用 `LUMOS_SLIM_SIMULATE_WINDOWS=1` 做一次真實安裝(產生真正的
    `lumos`+`lumos.cmd` 配對,shim 內容是 install.py 實際偵測出的直譯器,不是
    自己憑空編的假字串),接著只刪 `lumos`(模擬使用者手滑),留下孤兒
    `lumos.cmd`;跑一次不帶 `--force` 的模擬 Windows 卸載,斷言:①rc 仍是
    0(乾淨卸載,因為孤兒 shim 內容比對得上 install.py 產生的固定樣板,不需要
    `--force` 這條保護)②孤兒 `lumos.cmd` 確實被清掉,不是永遠殘留。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-orphancmd-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    _slim_copy_uninstall_files(pkg)
    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)

    proj = root / "proj"
    proj.mkdir()
    subprocess.run(["git", "init", "-q", str(proj)], check=True)

    env = dict(_os.environ, HOME=str(fake_home), LUMOS_SLIM_SIMULATE_WINDOWS="1")
    ri = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★前置★ Windows 模擬安裝 rc0", ri.returncode == 0, ri.stdout + ri.stderr)

    dst_shim = fake_home / ".local" / "bin" / "lumos.cmd"
    dst_script = fake_home / ".local" / "bin" / "lumos"
    check("★前置★ .cmd shim 與內容副本都已裝上", dst_shim.is_file() and dst_script.is_file(), "")

    # ★模擬使用者手滑只刪了 lumos,忘了刪 lumos.cmd★——不透過 uninstall,直接
    # 手動製造孤兒現場。
    dst_script.unlink()
    check("★前置★ lumos 已不存在、lumos.cmd 仍孤兒殘留(現場已布置)",
          not dst_script.exists() and dst_shim.is_file(), "")

    ru = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★孤兒現場下卸載仍 rc0(乾淨卸載,shim 內容比對得上,不需要 --force)★",
          ru.returncode == 0, ru.stdout + ru.stderr)
    check("★孤兒 lumos.cmd 確實被清掉(不是永遠殘留)★", not dst_shim.exists(), "")


def t_slim_uninstall_windows_orphan_cmd_shim_foreign_content_needs_force():
    """★反誤傷 + Windows 分支邏輯測試,非真機驗證★(2026-08 Task 16,②MAJOR,
    對稱驗證):驗證 `t_slim_uninstall_windows_orphan_cmd_shim_removed` 的修法
    不是矯枉過正變成「lumos 不存在時無腦刪掉任何 lumos.cmd」——內容比對規則
    要真的有鑑別力。孤兒 `lumos.cmd` 若內容不符合 install.py 產生的固定樣板
    (可能是使用者自己的東西),不帶 `--force` 應該拒絕移除(rc=1,安全性
    跳過,不是硬錯誤);帶 `--force` 才能覆蓋這條保護。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-orphancmdfg-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    _slim_copy_uninstall_files(pkg)
    fake_home = root / "home"
    bin_dir = fake_home / ".local" / "bin"
    bin_dir.mkdir(parents=True)
    foreign_shim = bin_dir / "lumos.cmd"
    foreign_bytes = "@echo off\r\nrem 使用者自己的東西,不是本包產生的 shim\r\n".encode("utf-8")
    foreign_shim.write_bytes(foreign_bytes)

    proj = root / "proj"
    proj.mkdir()
    subprocess.run(["git", "init", "-q", str(proj)], check=True)

    env = dict(_os.environ, HOME=str(fake_home), LUMOS_SLIM_SIMULATE_WINDOWS="1")
    r = subprocess.run(["bash", str(pkg / "uninstall.sh")], cwd=str(proj),
                       capture_output=True, text=True, env=env)
    check("★內容不符本包樣板 → rc1(安全性跳過,非硬錯誤)★", r.returncode == 1, r.stdout + r.stderr)
    check("★該檔內容未被動(位元組級比對)★",
          foreign_shim.read_bytes() == foreign_bytes, repr(foreign_shim.read_bytes()))

    rf = subprocess.run(["bash", str(pkg / "uninstall.sh"), "--force"], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★帶 --force 才允許移除★", rf.returncode == 0, rf.stdout + rf.stderr)
    check("--force 後檔案確實被移除", not foreign_shim.exists(), "")


def _slim_python3_only_path_env(root):
    """建一個「PATH 上保證只有 `python3`、沒有 `python`」的環境字串——供
    `t_slim_install_windows_shim_does_not_hardcode_python_*` 用,★不依賴宿主
    機器剛好沒裝 `python` 這個巧合★(即使巧合成立,也不該讓測試的紅/綠取決於
    跑測試那台機器裝了什麼):在 `root` 下自建一個 stub bin 目錄,裡面放一支
    只轉呼叫真正直譯器(`sys.executable`)的 `python3` shell script,PATH 只
    含這個 stub 目錄 + `bash`/`git` 所在目錄(薄殼與 git 操作需要),刻意不
    帶系統其他可能藏著 `python` 這個名字的目錄。回傳組好的 PATH 字串。"""
    import shutil as _sh2
    stub_dir = root / "stubbin"
    stub_dir.mkdir(parents=True, exist_ok=True)
    py3 = stub_dir / "python3"
    py3.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
    py3.chmod(0o755)
    dirs = [str(stub_dir)]
    for exe in (_sh2.which("bash"), _sh2.which("git")):
        if exe:
            d = str(Path(exe).parent)
            if d not in dirs:
                dirs.append(d)
    return ":".join(dirs)


def t_slim_install_windows_shim_does_not_hardcode_python_when_only_python3_available():
    """★Windows 分支邏輯測試,非真機驗證★(2026-08 Task 14,①★必修★,紅→
    綠鎖行為):修復前 `.cmd` shim 寫死呼叫字面 `python`(`install.py` 舊版
    `_install_cli()` 的 `shim_text = '@echo off\\r\\npython "%~dp0lumos"
    %*\\r\\n'`),但同專案 `install.sh`/`install.ps1` 兩支薄殼都承認 `python`
    可能不存在(先試 `python3`,找不到才退 `python`)——只有 `python3.exe`、
    沒有 `python.exe` 的 Windows 機器上,`install.ps1` 用 `python3` 把安裝
    跑完、印出「裝好了」,但產生的 shim 卻寫死呼叫 `python`,之後每次打
    `lumos` 都得到 `'python' is not recognized`,裝完即壞。

    用 `_slim_python3_only_path_env()` 組一個 PATH 上保證只有 `python3`(自製
    stub,`exec` 真正的直譯器,不依賴宿主機器巧合沒裝 `python`)的環境,跑一次
    模擬 Windows 安裝,斷言產生的 shim 裡呼叫 lumos 腳本前的那個指令詞恰好是
    `python3`——★精確比對,不是子字串比對★(`"python3" in shim_text` 這種
    寫法測不出寫死 bug,因為 `python3` 這個字串本身就包含 `python` 這個子
    字串,子字串比對永遠是真)。"""
    import tempfile as _tf, os as _os, re as _re
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-wshimpy-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    fake_home = root / "home"
    (fake_home / ".local" / "bin").mkdir(parents=True)

    proj = root / "proj"
    proj.mkdir()
    subprocess.run(["git", "init", "-q", str(proj)], check=True)

    only_python3_path = _slim_python3_only_path_env(root)
    env = dict(_os.environ, HOME=str(fake_home), PATH=only_python3_path,
               LUMOS_SLIM_SIMULATE_WINDOWS="1")
    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                       capture_output=True, text=True, env=env)
    check("模擬 Windows 安裝(PATH 只有 python3)rc0", r.returncode == 0, r.stdout + r.stderr)

    dst_shim = fake_home / ".local" / "bin" / "lumos.cmd"
    shim_text = dst_shim.read_text(encoding="utf-8") if dst_shim.is_file() else ""
    m = _re.search(r'^(\S+)\s+"%~dp0lumos"', shim_text, _re.MULTILINE)
    interpreter = m.group(1) if m else None
    check("★shim 有記錄呼叫用的直譯器★", interpreter is not None, shim_text)
    check("★不是寫死字面 python(精確比對,非子字串)★", interpreter != "python", shim_text)
    check("★確實記錄成偵測到的 python3★", interpreter == "python3", shim_text)


def t_slim_install_windows_collision_detects_orphan_cmd_shim():
    """★Windows 分支邏輯測試,非真機驗證★(2026-08 Task 14,②,紅→綠鎖行為):
    修復前碰撞偵測 `collided = dst_script.exists() or dst_script.is_symlink()`
    只看 `lumos`(dst_script)不看 `lumos.cmd`(dst_shim)——使用者若手動刪了
    `lumos` 忘了刪 `lumos.cmd`(單獨殘留),非 `--force` 重裝時 `collided` 判
    成假,會直接跳過碰撞保護、無聲覆寫殘留的 `lumos.cmd`,繞過「碰撞需要
    --force」這條保護的存在意義。

    這裡的 fake bin 目錄只放一個殘留的 `lumos.cmd`(內容是可辨識的假字串),
    刻意不放 `lumos`,模擬「使用者砍過 lumos、忘了砍 .cmd」的現場,跑一次不帶
    --force 的模擬 Windows 安裝,斷言:①rc 非 0(視為碰撞,不是靜默成功)
    ②殘留的 `lumos.cmd` 內容原封不動(沒被蓋掉)③沒有產生 `lumos`(證明真的
    在碰撞保護那一步就退出,沒有往下跑完安裝)。"""
    import tempfile as _tf, os as _os
    from pathlib import Path as _P
    root = _P(_tf.mkdtemp(prefix="gctl-sliminst-cmdcollide-"))

    pkg = _slim_make_pkg_at(root / "pkg")
    fake_home = root / "home"
    bin_dir = fake_home / ".local" / "bin"
    bin_dir.mkdir(parents=True)
    orphan_shim = bin_dir / "lumos.cmd"
    # ★用 write_bytes/read_bytes 比對,不用 write_text/read_text★——後者預設
    # universal-newline 轉譯,讀回時會把 \r\n 正規化成 \n,拿它跟原始字串比較
    # 即使檔案位元組完全沒被動過也會誤判成「內容變了」(假紅),掩蓋掉真正要
    # 驗的事:檔案位元組有沒有被 install.py 動過。
    orphan_bytes = "@echo off\r\nrem 使用者手動殘留的舊 shim,lumos 本體已被刪除\r\n".encode("utf-8")
    orphan_shim.write_bytes(orphan_bytes)

    proj = root / "proj"
    proj.mkdir()
    subprocess.run(["git", "init", "-q", str(proj)], check=True)

    env = dict(_os.environ, HOME=str(fake_home), LUMOS_SLIM_SIMULATE_WINDOWS="1")
    r = subprocess.run(["bash", str(pkg / "install.sh")], cwd=str(proj),
                       capture_output=True, text=True, env=env)
    check("★孤兒 lumos.cmd 視為碰撞,非 0 退出(不是靜默成功)★",
          r.returncode != 0, r.stdout + r.stderr)
    check("★孤兒 lumos.cmd 內容未被覆寫(位元組級比對)★",
          orphan_shim.read_bytes() == orphan_bytes,
          repr(orphan_shim.read_bytes()))
    check("★仍未產生 lumos(dst_script),證明真的沒往下跑完安裝步驟★",
          not (bin_dir / "lumos").exists(), "")

    # ★對稱驗證★:同一份殘留現場,帶 --force 應該能正常覆寫成功(不是从此
    # 卡死),避免這條修復矯枉過正變成「Windows 上 --force 也救不了」。
    rf = subprocess.run(["bash", str(pkg / "install.sh"), "--force"], cwd=str(proj),
                        capture_output=True, text=True, env=env)
    check("★帶 --force 能正常覆寫孤兒殘留,重新裝成功★", rf.returncode == 0, rf.stdout + rf.stderr)
    check("★--force 之後 lumos.cmd 內容已更新(不再是孤兒殘留文字,位元組級比對)★",
          orphan_shim.read_bytes() != orphan_bytes,
          repr(orphan_shim.read_bytes()))
    check("★--force 之後 lumos 也已產生★", (bin_dir / "lumos").exists(), "")


def t_slim_ps1_scripts_avoid_session_killing_trailing_exit():
    """★靜態結構檢查,非真機驗證★(2026-08 Task 14,③保險性修法;★Task 15
    擴大範圍★——Task 14 只改了三支檔案「結尾」那個 `exit $LASTEXITCODE`,
    早期錯誤分支(找不到 python3/python、找不到 git、clone/pull 失敗、交付包
    不完整)留下的 6 處 `exit 2` 沒有一併修,反而更該修:它們全在錯誤路徑上,
    使用者最需要看到錯誤訊息的時候,視窗反而被關掉、連錯在哪都來不及讀)。
    PowerShell 的 `exit` 在 `irm ... | iex` 或 `& "路徑\\install.ps1"` 這種
    呼叫鏈裡會終止整個呼叫端 session(不像 bash 子行程只結束自己),而 README
    教的兩種呼叫方式(`irm ... | iex` 一行版、`& "$HOME\\.lumos-slim\\install.ps1"`
    兩行版)都會踩到。

    ★這台機器沒有 PowerShell,無法真機驗證這段語意★——只能做靜態結構檢查:
    斷言三支 `.ps1` 的**程式碼行完全不含裸 `exit`**(不只結尾的
    `exit $LASTEXITCODE`,也涵蓋早期分支的 `exit 2`;排除註解行,避免被修復
    說明自己的文字誤觸發),同時仍把 rc 寫回 `$LASTEXITCODE`(供呼叫端在同一
    個 session 內讀到)、且都留著「這段修法未經真機驗證」的誠實聲明,不能
    包裝成已解決。★反向斷言(驗『沒有把守衛拆成不擋』)另見
    `t_slim_ps1_error_branches_still_halt_via_return`。"""
    import re as _re
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    slim = repo / "slim"

    for name in ("install.ps1", "uninstall.ps1", "get.ps1"):
        text = (slim / name).read_text(encoding="utf-8")
        # ★只看真正的程式碼行,不看註解★——修復說明的註解文字裡本來就會提到
        # 舊寫法的字面 `exit $LASTEXITCODE`/`exit 2`(拿來解釋改了什麼),對
        # 整份檔案做無腦字串比對會被自己的說明文字誤觸發成「還有裸 exit」假紅。
        code_lines = [ln for ln in text.splitlines() if not ln.strip().startswith("#")]
        code_text = "\n".join(code_lines)
        check(f"★{name} 程式碼行完全不含裸 exit(涵蓋早期錯誤分支的 exit 2,不只結尾)★",
              not _re.search(r'(?im)^\s*exit(?![\w-])', code_text),
              code_text)
        check(f"★{name} 仍把 rc 寫回 $LASTEXITCODE 供呼叫端讀取★",
              "$LASTEXITCODE = $LASTEXITCODE" in text or "$global:LASTEXITCODE" in text,
              text)
        # ★2026-08-03 改判準★:三支 .ps1 已改為 ASCII-only(見下方 BOM/DBCS 那條測試),
        # 中文說明搬到 slim/WINDOWS-NOTES.md。誠實聲明因此也必須是英文,且改為
        # ★指向那份筆記★——把「為什麼這樣寫」留在檔案裡是重點,語言是次要。
        check(f"★{name} 必須指向 WINDOWS-NOTES.md(中文設計說明的落點)★",
              "WINDOWS-NOTES.md" in text, text)


def t_slim_ps1_error_branches_still_halt_via_return():
    """★反向斷言,防止「拔掉 exit 但守衛被拆成不擋」★(2026-08 Task 15,
    接續 Task 14 殘留缺陷):把 `exit 2` 改成別的寫法,很容易一不小心寫成
    「印完錯誤訊息但沒有真的中止」,導致守衛形同虛設(例如找不到 python 卻
    繼續往下跑 install.py)。這裡做的是**靜態結構檢查**,驗的是:每一處
    `Write-Error`(程式碼行,排除註解)緊接著的下一行程式碼必須是
    `return <整數>`——在 PowerShell 裡,函式本體內的 `return` 會直接結束
    整個函式(不只是結束當下的 if/elseif 區塊),只要這個 `return` 是函式
    本體內、沒有巢狀在別的迴圈/scriptblock 裡面,後面真正的安裝/卸載動作
    就不會被跑到;另外檢查函式回傳值真的有被外層收進變數、寫回
    `$global:LASTEXITCODE`,不是函式內部對了但外層沒接住。

    ★這條驗得到什麼、驗不到什麼(誠實邊界)★:
    - 驗得到:原始碼結構上「錯誤訊息後面緊接著就是 `return <int>`,不是繼續
      往下的其他陳述式」;3 支檔案裡 6 個 `Write-Error` 一一對應 6 個
      `return`;邏輯確實包進 `function`;函式回傳值確實被外層變數接住並寫回
      `$global:LASTEXITCODE`。
    - 驗不到:PowerShell 真實執行語意——這個 `return` 在實際執行時是否真的
      結束整個函式(而非某個巢狀 scriptblock/迴圈,本檔案的函式本身沒有這種
      巢狀,但這條測試不是靠追蹤大括號配對驗證這件事,是靠人工確認結構後
      寫死的正則);函式呼叫鏈、`$LASTEXITCODE`/`$global:LASTEXITCODE` 在
      PowerShell 各種呼叫路徑(`&`/`iex`/dot-source)下是否真的对呼叫端可見,
      都需要真機驗證,這台機器沒有 PowerShell 做不到。

    ★2026-08 Task 16 事後補述(這條測試實際踩到的邊界)★:這條測試連續撐過
    Task 14/15 兩輪(含 mutant 驗證),但完全沒抓到 ①的 `$ErrorActionPreference
    = "Stop"` 讓 `Write-Error` 本身變終止型例外的問題——因為它驗的是「原始碼
    長相」(Write-Error 後面那一行寫的是不是 `return <int>`),不是「執行到
    那一行時,`Write-Error` 這個陳述式本身會不會先拋例外讓 `return` 永遠執行
    不到」。這是本專案第十次撞到「測試存在但沒在驗它宣稱要驗的」——mutant
    驗證只證明「抓得到我想到的失敗模式」,不證明「抓得到真正的失敗模式」,
    不能當作「測試夠格」的證據。真正涵蓋這個語意規則的是
    `t_slim_ps1_write_error_noterminating_under_stop_preference`(見該測試
    docstring 對自己驗得到/驗不到的誠實邊界)。"""
    import re as _re
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    slim = repo / "slim"

    expected_write_error_count = {
        "install.ps1": 1,
        "uninstall.ps1": 1,
        "get.ps1": 5,
    }

    for name, expected_count in expected_write_error_count.items():
        text = (slim / name).read_text(encoding="utf-8")
        code_lines = [ln for ln in text.splitlines() if not ln.strip().startswith("#")]

        write_error_count = 0
        for i, ln in enumerate(code_lines):
            if not _re.search(r'\bWrite-Error\b', ln):
                continue
            write_error_count += 1
            j = i + 1
            while j < len(code_lines) and code_lines[j].strip() == "":
                j += 1
            next_line = code_lines[j].strip() if j < len(code_lines) else ""
            check(f"★{name} 第{write_error_count}處 Write-Error 後緊接著 return <int>(不是繼續往下跑)★",
                  bool(_re.match(r'^return\s+\d+$', next_line)),
                  f"下一行程式碼是: {next_line!r}\n完整檔案:\n{text}")

        check(f"★{name} 錯誤分支(Write-Error)數量符合預期({expected_count}),沒有分支被漏改或多算★",
              write_error_count == expected_count,
              f"實際找到 {write_error_count} 處\n{text}")

        check(f"★{name} 邏輯已包進函式(function),不是留在裸的頂層★",
              bool(_re.search(r'(?im)^\s*function\s+\S+', text)),
              text)

        m_call = _re.search(r'\$(\w+)\s*=\s*Invoke-\w+', text)
        check(f"★{name} 函式回傳值有被外層變數接住★", bool(m_call), text)
        if m_call:
            varname = m_call.group(1)
            check(f"★{name} 接住的變數有寫回 $global:LASTEXITCODE(呼叫端讀得到 rc)★",
                  bool(_re.search(rf'\$global:LASTEXITCODE\s*=\s*\${varname}\b', text)),
                  text)


def t_slim_ps1_write_error_noterminating_under_stop_preference():
    """★靜態結構檢查,非真機驗證★(2026-08 Task 16,①BLOCKER,補 Task 15
    真正的漏洞):三支 `.ps1` 頂部都設 `$ErrorActionPreference = "Stop"`——
    PowerShell 語意:`Stop` 會把 `Write-Error` 這種非終止型錯誤升級成終止型
    例外(等同 `throw`)。後果:①`Write-Error` 那行直接拋例外,它後面的
    `return <int>`(`t_slim_ps1_error_branches_still_halt_via_return` 驗的
    正是這一行的長相)是死碼,永遠執行不到 ②例外炸穿 `Invoke-Install`/
    `Invoke-Uninstall`/`Invoke-Get`,連 `$rc = Invoke-* ...` 的賦值都完成不了
    ③檔尾 `$global:LASTEXITCODE = $rc` 永遠不執行,呼叫端讀到的是殘留舊值
    (很可能是 0)——把失敗誤判成成功;使用者看到的也不是設計中的乾淨 ERROR
    訊息,而是未捕捉例外的堆疊。★這正好打掉 Task 14/15 整段修法的目的,而且
    發生在它最該保護的錯誤路徑上★——這是本專案第十次撞到「測試存在但沒在驗
    它宣稱要驗的」,細節見 `t_slim_ps1_error_branches_still_halt_via_return`
    docstring 的事後補述。

    修法:每一處 `Write-Error` 呼叫都明確加 `-ErrorAction Continue`——這是
    PowerShell 官方支援的逐次呼叫覆寫機制,對單一 cmdlet 呼叫的 `-ErrorAction`
    參數會蓋過 `$ErrorActionPreference` 這個全域偏好設定(其餘沒有明確覆寫的
    cmdlet 仍然照 `Stop` 該終止就終止,這是刻意保留的行為,只放行 Write-Error
    這條刻意設計成非終止的分支)。

    ★這條驗得到什麼、驗不到什麼(誠實邊界,不能再犯同一種「驗長相不驗語意」
    的錯)★:
    - 驗得到:①三支檔案的 `$ErrorActionPreference = "Stop"` 賦值仍在(沒有
      順手拔掉,拔掉會弱化其他未加 -ErrorAction 覆寫的 cmdlet 該終止卻不終止
      的保護)②每一處 `Write-Error` 呼叫「那一行本身」帶有
      `-ErrorAction Continue`/`SilentlyContinue`/`Ignore` 這種明確覆寫寫法
      (不是靠猜隔壁行、不是子字串比對整份檔案)③`Write-Error` 出現次數符合
      預期(7 處:install.ps1=1、uninstall.ps1=1、get.ps1=5),沒有分支被漏改
      或多算 ④結構順序上,`$ErrorActionPreference = "Stop"` 賦值出現在所有
      `Write-Error` 呼叫「之前」(粗略對應函式內由上而下的執行順序;三支檔案
      邏輯本身是線性、沒有前置分支會跳過賦值,行號順序在這裡足以近似執行
      順序,但這不是控制流分析)。
    - 驗不到(這才是核心誠實聲明):`-ErrorAction Continue` 這個參數在真實
      PowerShell 執行時是否確實蓋過 `$ErrorActionPreference`(這是 PowerShell
      官方文件記載的行為,但這台機器沒有 PowerShell,沒有辦法實際執行一行
      `$ErrorActionPreference = "Stop"; Write-Error "x" -ErrorAction Continue;
      Write-Host "still alive"` 去驗證「still alive」真的印得出來);函式
      scope 内對 `$ErrorActionPreference` 的區域賦值(Task 16③也順手把它從
      頂層搬進函式,見 `slim/install.ps1`/`slim/uninstall.ps1`/`slim/get.ps1`
      同一段修復註解)在函式呼叫當下是否真的先於函式內任何 cmdlet 生效,是
      PowerShell scope 解析規則,同樣沒有真機可以驗;`$LASTEXITCODE`/
      `$global:LASTEXITCODE` 在 `irm | iex`/`&`/dot-source 各種呼叫路徑下
      是否真的對呼叫端可見,一樣需要真機驗證。★不把 mutant 驗證(把
      `-ErrorAction Continue` 拿掉確認這條測試會翻紅)當作「測試夠格」的
      證據★——mutant 只證明「抓得到我想到的這一種失敗模式」,不證明「抓
      得到 PowerShell 真實執行時所有可能讓 Write-Error 變終止型的失敗模式」
      (例如:若之後有人在 `-ErrorAction Continue` 後面誤加了會覆寫回 `Stop`
      的參數、或把整行搬進一個自己又設了 `$ErrorActionPreference = "Stop"`
      的巢狀 scriptblock,這條正則不保證抓得到)。"""
    import re as _re
    from pathlib import Path as _P
    repo = _P(GRAPHCTL).parent.parent
    slim = repo / "slim"

    expected_write_error_count = {
        "install.ps1": 1,
        "uninstall.ps1": 1,
        "get.ps1": 5,
    }

    for name, expected_count in expected_write_error_count.items():
        text = (slim / name).read_text(encoding="utf-8")
        code_lines = [ln for ln in text.splitlines() if not ln.strip().startswith("#")]

        stop_idx = None
        for i, ln in enumerate(code_lines):
            if _re.search(r'\$ErrorActionPreference\s*=\s*"Stop"', ln):
                stop_idx = i
                break
        check(f"★{name} 仍設 $ErrorActionPreference = \"Stop\"(沒有為了閃避這個 bug 順手拔掉,"
              "弱化其他 cmdlet 該終止卻不終止的保護)★",
              stop_idx is not None, text)

        write_error_count = 0
        for i, ln in enumerate(code_lines):
            if not _re.search(r'\bWrite-Error\b', ln):
                continue
            write_error_count += 1
            check(f"★{name} 第{write_error_count}處 Write-Error 本行有明確非終止 -ErrorAction 覆寫"
                  "(不依賴猜測隔壁行、不是整份檔案子字串比對)★",
                  bool(_re.search(r'-ErrorAction\s+(Continue|SilentlyContinue|Ignore)\b', ln)),
                  ln)
            if stop_idx is not None:
                check(f"★{name} 第{write_error_count}處 Write-Error 出現在 $ErrorActionPreference = \"Stop\" "
                      "賦值之後(結構順序近似執行順序,不是控制流分析)★",
                      i > stop_idx, f"Write-Error 在第 {i} 行,Stop 賦值在第 {stop_idx} 行\n{text}")

        check(f"★{name} Write-Error 出現次數符合預期({expected_count}),沒有分支被漏改或多算★",
              write_error_count == expected_count,
              f"實際找到 {write_error_count} 處\n{text}")


def t_suite_strips_git_env_from_hook_invocation():
    """★pre-push 假紅回歸釘(2026-08-01)★:`git push` 會把 `GIT_DIR` export 給
    hook,hook 再把整個 env 傳給測試進程。大量測試會自己 `git init` 臨時 repo
    再對它下 git 指令——`GIT_DIR` 一旦存在就★覆蓋 cwd 推斷★,那些指令全部打到
    本 repo 而不是臨時 repo。症狀是同一個 commit 人手跑全綠、由 pre-push 跑就
    紅個三五條,而且每次紅的條數還不一樣;把 `GIT_DIR` 指向本 repo 實測,紅的
    條數暴增到 65。

    ★驗行為不是驗寫法★:真的用被污染的 env 去 spawn 一個子進程跑一條 git 重的
    測試,斷言它 rc0。把 `main()` 開頭那段 `environ.pop` 拿掉,這條會翻紅
    (已驗證:拿掉後同一條在污染 env 下確實失敗)。"""
    import os as _os5
    env = dict(_os5.environ)
    env["GIT_DIR"] = str(Path(GRAPHCTL).resolve().parent.parent / ".git")
    # 這一輪有編好的共用主程式就刻意交給子程序用:帶 -k 的執行器自己不編,每次啟動都重編,同一組案例要多跑好幾倍的時間。
    # 執行器進入時會清掉「誤傳進來」的那份(認上一層資料夾的名字),所以換一個資料夾放連結;內容不同就不採用的檢查照舊。
    shared = _os5.environ.get("PYTHONUSERBASE", "")
    if Path(shared).name.startswith("shared-") and Path(shared).is_dir():
        link = Path(tempfile.mkdtemp(prefix="gctl-lend-")) / Path(shared).name
        link.symlink_to(shared, target_is_directory=True)
        env["PYTHONUSERBASE"] = str(link)
    r = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                        "-k", "codeloop_guard_prepush"],
                       capture_output=True, text=True, env=env)
    check("★GIT_DIR 被污染時,建臨時 repo 的測試仍該全綠(env 已在進入點清掉)★",
          r.returncode == 0, (r.stdout + r.stderr)[-1500:])
