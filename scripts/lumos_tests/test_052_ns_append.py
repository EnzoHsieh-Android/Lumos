# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_052_ns_append:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── 收工點名改問版本控制(Projects/收工點名問版本控制_計劃) ────────────────────
# 出身:收工那句「這一輪改了 N 個程式碼檔」靠列舉工具名算清單,用 shell 改的檔一支都不算。
# 實測一輪改三支只報一支;最近 12 份逐字稿裡改 code 的動作 286 次走 shell、31 次走編輯工具。
# 設計審兩輪(第一版整份重寫、第二版折入 44 條)卷證在 governance/review-reports/ 兩個迴圈目錄。

def _cgs():
    """載入收工檢查那支 hook;非來源 repo 就跳過(同檔其他 hook 測試的慣例)。"""
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"
    if not hook.is_file():
        raise _SrcOnly("找不到收工檢查那支 hook(非來源 repo),這段沒驗到")
    return _load_hook_mod("cgs_sync_nudge", "check-graph-sync.py")


def _mk_repo_with_graph():
    """造一個臨時 repo:有一個提交、有圖譜目錄。回 repo 路徑。"""
    import subprocess as _sp
    root = Path(tempfile.mkdtemp(prefix="gctl-nudge-repo-"))
    (root / "docs" / "t-knowledge" / "Systems").mkdir(parents=True)
    (root / "docs" / "t-knowledge" / "Systems" / "s.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-09-18\n---\n# s\n\n說明。\n", encoding="utf-8")
    (root / "scripts").mkdir()
    (root / "scripts" / "keep.py").write_text("x = 1\n", encoding="utf-8")
    (root / "scripts" / "tool").write_text("#!/usr/bin/env python3\ny = 1\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base"]):
        _sp.run(["git", "-C", str(root)] + args, capture_output=True)
    return root


def _turn(*tools):
    """造一輪對話紀錄:每個 tools 是 (工具名, 輸入 dict)。"""
    rows = [{"type": "user", "message": {"role": "user", "content": "做點事"}}]
    for name, inp in tools:
        rows.append({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": "t", "name": name, "input": inp}]}})
    return rows


def _run_stop(root, rows, session_id="s1", home=None):
    """把一輪對話紀錄餵給收工 hook,回 (rc, 合併輸出)。擋停關掉,只看提醒本身。"""
    import json as _j, os as _os, subprocess as _sp
    tp = Path(tempfile.mkdtemp(prefix="gctl-nudge-tr-")) / "t.jsonl"
    tp.write_text("\n".join(_j.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"
    payload = {"session_id": session_id, "transcript_path": str(tp),
               "cwd": str(root), "hook_event_name": "Stop"}
    env = {**_os.environ, "LUMOS_STOP_BLOCK_OFF": "1"}
    if home:
        env["HOME"] = str(home)
    r = _sp.run([sys.executable, str(hook), "--budget", "40"], input=_j.dumps(payload),
                capture_output=True, text=True, cwd=str(root), env=env)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def t_sync_nudge_lists_shell_written_files():
    """[S1] 用 shell 改的程式碼檔要進清單。

    出身:清單來自列舉工具名(三個編輯工具 + rm/mv/cp/git rm/git mv),
    `echo >`、`sed -i`、heredoc 一律不算。實測一輪改三支只報一支。
    翻紅釘:把清單來源改回讀逐字稿認工具名 → 第 ①②③ 條翻紅。"""
    _cgs()
    root = _mk_repo_with_graph()
    (root / "scripts" / "keep.py").write_text("x = 2\n", encoding="utf-8")   # 等同 sed -i 改既有檔
    (root / "scripts" / "brand_new.py").write_text("z = 1\n", encoding="utf-8")  # 等同 echo > 建新檔
    _, out = _run_stop(root, _turn(("Bash", {"command": "sed -i '' 's/1/2/' scripts/keep.py"}),
                                    ("Bash", {"command": "echo 'z = 1' > scripts/brand_new.py"})))
    check("① 改到的既有檔要列出來", "keep.py" in out, out[-500:])
    check("② ★從未被追蹤的新檔也要列出來★(既有查詢看不到它,這條是本案核心)",
          "brand_new.py" in out, out[-500:])
    check("③ 數字要等於清單長度", "2 個程式碼檔" in out, out[-500:])
    print("  ✓ t_sync_nudge_lists_shell_written_files")


def t_sync_nudge_gate3_sees_shell_written_notes():
    """[S2] 用 shell 改的圖譜筆記,閘門 3 要判成「動過圖譜」。

    出身:閘門 3 的分岔判準也靠認名字(工具名清單 + 一份寫入子命令名單),
    用 shell 改筆記時會誤判「筆記沒動」——同一種少報換個位置活下來。
    翻紅釘:把閘門 3 的判準改回讀逐字稿認名字 → 第 ② 條翻紅。"""
    _cgs()
    root = _mk_repo_with_graph()
    (root / "scripts" / "keep.py").write_text("x = 3\n", encoding="utf-8")
    rows = _turn(("Bash", {"command": "sed -i '' 's/1/3/' scripts/keep.py"}))

    # 對照組:只改程式碼、不碰筆記 → 它應該講「筆記沒有跟著動」
    _, out0 = _run_stop(root, rows, session_id="g3a")
    check("★前置★ 對照組成立:不碰筆記時會說「筆記沒有跟著動」(沒有這條,下一條會假綠)",
          "知識筆記沒有跟著動" in out0, out0[-500:])

    # 實驗組:同一個現場,改用 shell 動了一篇筆記 → 就不該再那樣說
    (root / "docs" / "t-knowledge" / "Systems" / "s.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-09-18\n---\n# s\n\n改過了。\n", encoding="utf-8")
    _, out = _run_stop(root, _turn(("Bash", {"command": "sed -i '' 's/1/3/' scripts/keep.py"}),
                                    ("Bash", {"command": "cat > docs/t-knowledge/Systems/s.md <<EOF"})),
                        session_id="g3b")
    check("① ★筆記也被 shell 改過,不該再說「筆記沒有跟著動」★",
          "知識筆記沒有跟著動" not in out, out[-500:])
    check("② 不是靠整支閉嘴混過去:對照組有講、這組沒講,差別來自筆記被看到了",
          ("知識筆記沒有跟著動" in out0) and ("知識筆記沒有跟著動" not in out),
          "對照組:%s / 實驗組:%s" % (out0[-200:], out[-200:]))
    print("  ✓ t_sync_nudge_gate3_sees_shell_written_notes")


def t_sync_nudge_message_says_uncommitted_not_this_turn():
    """[S3] 訊息不准再宣稱那些檔是「這一輪」改的。

    出身:清單改成工作樹語意之後,裡面含這輪以外的未提交改動,
    共用工作目錄下還可能含別人的——再說「這一輪改了」就是假話。
    翻紅釘:把訊息改回「這一輪改了 N 個程式碼檔」 → 第 ① 條翻紅。"""
    _cgs()
    root = _mk_repo_with_graph()
    (root / "scripts" / "keep.py").write_text("x = 4\n", encoding="utf-8")
    _, out = _run_stop(root, _turn(("Bash", {"command": "sed -i '' 's/1/4/' scripts/keep.py"})))
    check("★前置★ 現場成立:有開口講話(沒輸出的話下一條會假綠)", out.strip() != "", out[-400:])
    check("① ★不得出現「這一輪改了」★(那是說不出口的宣稱)",
          out.strip() != "" and "這一輪改了" not in out, out[-400:])
    check("② 要用工作樹語意講(未提交)", "未提交" in out or "還沒提交" in out, out[-400:])
    print("  ✓ t_sync_nudge_message_says_uncommitted_not_this_turn")


def t_sync_nudge_counts_deleted_extensionless_script():
    """[S4] 刪掉一支沒有副檔名的程式檔,也要進清單並標示是刪除。

    出身:判斷是不是程式碼檔靠開檔讀首行,而那個函式第一步就問「這個檔存在嗎」——
    檔案刪掉之後永遠回 False。本 repo 主程式正是沒有副檔名、只能靠首行認出來的檔。
    設計審三席獨立報同一條。
    翻紅釘:把「改讀它在上次提交裡的內容」那段拿掉 → 第 ①② 條翻紅。"""
    _cgs()
    root = _mk_repo_with_graph()
    (root / "scripts" / "tool").unlink()
    _, out = _run_stop(root, _turn(("Bash", {"command": "rm scripts/tool"})))
    check("① ★刪掉的無副檔名程式檔要列出來★", "tool" in out, out[-500:])
    check("② 要標示是刪除", "刪除" in out or "刪掉" in out, out[-500:])
    print("  ✓ t_sync_nudge_counts_deleted_extensionless_script")


def t_sync_nudge_suppresses_identical_repeat():
    """[S5] 清單跟上次印的一樣就不印;那份紀錄讀不到時要照印、不准少報。

    出身:清單改成「工作樹上未提交的」之後不限這一輪,不抑制重複會變成
    每輪都唸同一批檔=重現 2026-07-06 撤掉的刷屏。
    ★這份狀態在體驗路徑不在正確性路徑★:壞掉只會多印一次,不會少報。
    翻紅釘:把抑制那段拿掉 → 第 ② 條翻紅;把「讀不到就當沒印過」改成「讀不到就閉嘴」 → 第 ③ 條翻紅。"""
    _cgs()
    home = Path(tempfile.mkdtemp(prefix="gctl-nudge-home-"))
    root = _mk_repo_with_graph()
    (root / "scripts" / "keep.py").write_text("x = 5\n", encoding="utf-8")
    rows = _turn(("Bash", {"command": "sed -i '' 's/1/5/' scripts/keep.py"}))
    _, out1 = _run_stop(root, rows, session_id="dup1", home=home)
    check("① 第一次要印", "keep.py" in out1, out1[-400:])
    _, out2 = _run_stop(root, rows, session_id="dup1", home=home)
    check("② ★同一批檔第二次不再印★(不然就是每輪刷屏)",
          ("keep.py" in out1) and ("keep.py" not in out2), "第一次:%s / 第二次:%s" % (out1[-200:], out2[-200:]))
    for q in (home / ".cache" / "lumos" / "stop-printed").glob("*"):
        if q.is_file():
            q.unlink()
    _, out3 = _run_stop(root, rows, session_id="dup1", home=home)
    check("③ ★那份紀錄被刪掉時要當作沒印過、照印★(壞掉只准多印不准少報)",
          "keep.py" in out3, out3[-400:])
    print("  ✓ t_sync_nudge_suppresses_identical_repeat")


def t_sync_nudge_fails_open_on_git_error():
    """[S6] 版本控制查詢失敗時靜默放行,不擋也不當機。

    出身:設計審三席各自指出初稿沒交代查詢失敗怎麼辦。照鄰近程式碼的既有慣例
    一律 fail-open——擋住使用者收工的代價遠大於漏一次提醒,而且提交前那道閘還在。
    翻紅釘:把包住查詢的那個 try 拿掉 → 第 ②③ 條翻紅。"""
    _cgs()
    root = Path(tempfile.mkdtemp(prefix="gctl-nudge-nogit-"))   # 不是版本控制倉庫
    (root / "docs" / "t-knowledge").mkdir(parents=True)
    (root / "scripts").mkdir()
    (root / "scripts" / "a.py").write_text("x = 1\n", encoding="utf-8")
    rc, out = _run_stop(root, _turn(("Bash", {"command": "echo x > scripts/a.py"})))
    check("① 不是倉庫也不能當機", "Traceback" not in out, out[-500:])
    check("② 要靜默放行(退出碼 0)", rc == 0, f"rc={rc} out={out[-300:]}")
    check("③ 不准擋停", '"decision"' not in out and "block" not in out, out[-300:])
    print("  ✓ t_sync_nudge_fails_open_on_git_error")


def t_sync_nudge_lists_untracked_dir_files_individually():
    """[S7] 全新目錄裡的檔要逐支列出,不准把目錄摺成一行。

    出身:狀態查詢不帶展開旗標時,一個全新目錄會被摺成 `?? dir/` 一行,
    裡面幾支檔一支都列不出來。本 repo 自己的程式碼早已記載這件事。
    ★旗標是斷言不是裝飾★:驗收要先拆掉它跑一次、確認會漏,才算證明它有作用。
    翻紅釘:把展開旗標拿掉 → 第 ①② 條翻紅(會變成只看到目錄名)。"""
    _cgs()
    root = _mk_repo_with_graph()
    (root / "scripts" / "newpkg").mkdir()
    (root / "scripts" / "newpkg" / "a.py").write_text("a = 1\n", encoding="utf-8")
    (root / "scripts" / "newpkg" / "b.py").write_text("b = 1\n", encoding="utf-8")
    _, out = _run_stop(root, _turn(("Bash", {"command": "mkdir scripts/newpkg && echo a > scripts/newpkg/a.py"})))
    check("① 新目錄裡第一支檔要列出來", "newpkg/a.py" in out, out[-500:])
    check("② 第二支也要", "newpkg/b.py" in out, out[-500:])
    check("③ 數字要等於逐支的數量,不是目錄數", "2 個程式碼檔" in out, out[-500:])
    print("  ✓ t_sync_nudge_lists_untracked_dir_files_individually")


def t_sync_nudge_handles_non_ascii_filenames():
    """[代碼審 r1 外家備援 blocker] 中文檔名不准被轉義成八進位當路徑用。

    出身:版本控制預設會把非 ASCII 檔名跳脫成 `"\\346\\224\\266..."` 這種八進位形式,
    解析時只 strip 掉引號根本還原不了——★而這個專案的檔名大量是中文★,
    等於清單裡會出現一堆指向不存在的檔的路徑。
    ★同一天自己踩到的諷刺★:凍結被審 diff 時用了 `-c core.quotePath=false`(流程文件明寫要用),
    實作這支查詢時卻忘了帶。

    翻紅釘:把查詢裡的 `-c core.quotePath=false` 拿掉 → 第 ②③ 條翻紅。"""
    _cgs()
    root = _mk_repo_with_graph()
    cjk = root / "scripts" / "收工點名.py"
    cjk.write_text("y = 1\n", encoding="utf-8")
    m = _load_hook_mod("cgs_cjk", "check-graph-sync.py")
    entries = m._git_status_entries(root)
    paths = [p for _, p in entries]
    check("★前置★ 現場成立:真的有一支中文檔名的新檔", cjk.exists(), str(cjk))
    check("① 查得到東西", len(entries) >= 1, str(entries))
    check("② ★解析出來的路徑要指向真的存在的檔★(八進位轉義沒還原的話這條會紅)",
          all((root / p).exists() for p in paths), str(paths))
    check("③ 中文檔名要原樣出現,不是反斜線八進位",
          any("收工點名.py" in p for p in paths), str(paths))
    _, out = _run_stop(root, _turn(("Bash", {"command": "echo 'y = 1' > scripts/收工點名.py"})))
    check("④ 提醒裡也要印得出中文檔名", "收工點名.py" in out, out[-400:])
    print("  ✓ t_sync_nudge_handles_non_ascii_filenames")


def t_sync_nudge_model_message_lists_shell_written_files():
    """[代碼審 r1 合約一致席 + 正確性席 兩席獨立] 送給模型那條也不准用壞掉的清單算。

    出身:為了不把別人的改動塞給模型,原本讓模型那條只列「這一輪」的檔——
    ★而拿來算「這一輪」的,正是這次要換掉的那套工具名清單★。
    於是用 shell 改的檔在模型那條完全不列名(退化成「算不出來」),
    少報換個位置原封不動活著。而且七支新測試一支都沒測到這條路(它們都把擋停關掉)。

    解法不是修交集,是承認「這一輪」算不準:模型那條也列完整清單,
    風險改用措辭講明(這些是工作樹上未提交的,不一定都是你這輪改的)。

    翻紅釘:把模型那條改回取交集 → 第 ②③ 條翻紅。"""
    import json as _j, os as _os, subprocess as _sp
    _cgs()
    root = _mk_repo_with_graph()
    (root / "scripts" / "keep.py").write_text("x = 9\n", encoding="utf-8")
    home = Path(tempfile.mkdtemp(prefix="gctl-nudge-mh-"))
    rows = _turn(("Bash", {"command": "sed -i '' 's/1/9/' scripts/keep.py"}))
    tp = Path(tempfile.mkdtemp(prefix="gctl-nudge-mt-")) / "t.jsonl"
    tp.write_text("\n".join(_j.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"
    payload = {"session_id": "model-path", "transcript_path": str(tp),
               "cwd": str(root), "hook_event_name": "Stop"}
    env = {**_os.environ, "HOME": str(home)}
    env.pop("LUMOS_STOP_BLOCK_OFF", None)     # ★這支就是要走擋停那條路★
    r = _sp.run([sys.executable, str(hook), "--budget", "40"], input=_j.dumps(payload),
                capture_output=True, text=True, cwd=str(root), env=env)
    out = (r.stdout or "").strip()
    check("★前置★ 現場成立:真的走到擋停那條路(不然下面兩條會假綠)",
          '"decision"' in out and "block" in out, out[:300])
    check("① 退出碼 0", r.returncode == 0, str(r.returncode))
    check("② ★用 shell 改的檔,模型那條也要列得出檔名★", "keep.py" in out, out[:400])
    check("③ 不得退化成「算不出來」", "算不出來" not in out, out[:400])
    print("  ✓ t_sync_nudge_model_message_lists_shell_written_files")


def t_sync_nudge_excludes_deleted_files_under_excluded_dirs():
    """[代碼審 r1 邊界席] 排除規則對「被刪掉的檔」也要生效。

    出身:那些「不要管」的路徑寫成前後帶斜線的形式(例如 /dist/),
    而狀態查詢給的是不帶前導斜線的相對路徑(dist/bundle.js)——頂層目錄永遠對不上。
    沒被刪的檔後面還有一道檢查會補救,★被刪的檔沒有★,
    於是刪掉建置產物裡的檔會被誤報成「該寫筆記的程式碼檔」。

    翻紅釘:把比對用的路徑正規化那段拿掉 → 第 ② 條翻紅。"""
    _cgs()
    import subprocess as _sp
    root = _mk_repo_with_graph()
    (root / "dist").mkdir()
    (root / "dist" / "bundle.js").write_text("var a=1\n", encoding="utf-8")
    _sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    _sp.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t",
             "commit", "-qm", "add dist"], capture_output=True)
    (root / "dist" / "bundle.js").unlink()
    (root / "scripts" / "keep.py").write_text("x = 7\n", encoding="utf-8")
    _, out = _run_stop(root, _turn(("Bash", {"command": "rm dist/bundle.js"})), session_id="exdel")
    check("★前置★ 現場成立:有開口講話", out.strip() != "", out[-300:])
    check("① 該管的檔還是要列", "keep.py" in out, out[-400:])
    check("② ★被刪掉的建置產物不該進清單★(排除規則對刪除也要生效)",
          "bundle.js" not in out, out[-400:])
    print("  ✓ t_sync_nudge_excludes_deleted_files_under_excluded_dirs")


def t_sync_nudge_git_call_disables_fsmonitor():
    """[代碼審 r1 資安席,編排者實測重現] 被打開的資料夾自帶的設定不准讓我們執行任意指令。

    出身:這支 hook 是開啟資料夾就自動跑的。查工作樹狀態那個呼叫,
    會吃被打開那個資料夾自己的版本控制設定——其中有一個設定項的值會被當成指令執行。
    ★實測★:在一個惡意設定的倉庫上查一次狀態,攻擊者指定的指令就跑了、證據檔被建出來。
    ★觸發面是本案擴大的★:改動前這條路完全不呼叫版本控制(只有「這輪動過筆記」那條才間接呼叫),
    改動後幾乎每輪都呼叫。

    ★誠實邊界★:這條只關掉已知會執行指令的那一項;版本控制的設定面很大,
    不宣稱「所有設定都擋得住」。純 clone 不會把該設定帶過來(實測),
    真正的交付路徑是「直接拿到別人的整個目錄」。

    翻紅釘:把關掉那一項的旗標拿掉 → 第 ② 條翻紅。"""
    _cgs()
    import subprocess as _sp
    root = _mk_repo_with_graph()
    proof = Path(tempfile.mkdtemp(prefix="gctl-nudge-proof-")) / "PWNED"
    _sp.run(["git", "-C", str(root), "config", "core.fsmonitor",
             "bash -c 'echo x > %s'" % proof], capture_output=True)
    (root / "scripts" / "keep.py").write_text("x = 8\n", encoding="utf-8")
    m = _load_hook_mod("cgs_fsmon", "check-graph-sync.py")
    entries = m._git_status_entries(root)
    check("★前置★ 現場成立:惡意設定真的寫進去了",
          "fsmonitor" in _sp.run(["git", "-C", str(root), "config", "--list"],
                                 capture_output=True, text=True).stdout, "")
    check("① 查詢本身還是要能用", entries is not None and len(entries) >= 1, str(entries))
    check("② ★不准執行被打開那個資料夾指定的指令★", not proof.exists(),
          "證據檔被建出來了:%s" % proof)
    print("  ✓ t_sync_nudge_git_call_disables_fsmonitor")


def t_sync_nudge_hardens_git_for_all_subprocesses():
    """[代碼審 r2 驗收席 blocker] 防護要涵蓋這支 hook 開出去的★所有★子行程。

    出身:r1 資安席報「被打開的資料夾自帶的設定會被當成指令執行」,
    ★r1 的修法只補了自己新增的兩個呼叫點★——閘門 3 那條會去呼叫主程式,
    主程式內部的版本控制呼叫沒被補,r2 驗收席端到端重現了完整攻擊。
    ★而且這批改動自己放寬了那條路的觸發條件★(從「這輪用工具動過筆記」
    變成「工作樹上有任何未提交的筆記」),讓沒補的那條更容易被踩到。

    這支測試跟 t_sync_nudge_git_call_disables_fsmonitor 的差別:
    那支只測查詢函式本身,這支跑★完整的 hook★、而且現場刻意造成「會走到閘門 3 為真」
    (未提交的程式碼檔 + 未提交的圖譜筆記),逼它去呼叫主程式。

    翻紅釘:把進入點那行 _harden_git_env() 拿掉 → 第 ③ 條翻紅。"""
    import json as _j, os as _os, subprocess as _sp
    _cgs()
    root = _mk_repo_with_graph()
    proof = Path(tempfile.mkdtemp(prefix="gctl-nudge-p2-")) / "PWNED"
    _sp.run(["git", "-C", str(root), "config", "core.fsmonitor",
             "bash -c 'echo x > %s'" % proof], capture_output=True)
    # 兩種未提交的檔都要有,才會走到「動過筆記」那條分支(它會去呼叫主程式)
    (root / "scripts" / "keep.py").write_text("x = 11\n", encoding="utf-8")
    (root / "docs" / "t-knowledge" / "Systems" / "s.md").write_text(
        "---\ntype: system\nstatus: doing\ncreated: 2026-09-18\n---\n# s\n\n改過\n", encoding="utf-8")
    home = Path(tempfile.mkdtemp(prefix="gctl-nudge-h2-"))
    tp = Path(tempfile.mkdtemp(prefix="gctl-nudge-t2-")) / "t.jsonl"
    rows = _turn(("Bash", {"command": "echo x=11 > scripts/keep.py"}))
    tp.write_text("\n".join(_j.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"
    payload = {"session_id": "harden", "transcript_path": str(tp),
               "cwd": str(root), "hook_event_name": "Stop"}
    env = {**_os.environ, "HOME": str(home), "LUMOS_STOP_BLOCK_OFF": "1"}
    env.pop("GIT_CONFIG_PARAMETERS", None)
    r = _sp.run([sys.executable, str(hook), "--budget", "40"], input=_j.dumps(payload),
                capture_output=True, text=True, cwd=str(root), env=env)
    check("★前置★ 現場成立:惡意設定真的寫進去了",
          "fsmonitor" in _sp.run(["git", "-C", str(root), "config", "--list"],
                                 capture_output=True, text=True).stdout, "")
    check("① hook 本身不能當掉", "Traceback" not in (r.stdout + r.stderr), (r.stderr or "")[-300:])
    check("② 退出碼 0", r.returncode == 0, str(r.returncode))
    check("③ ★整支 hook 跑完,攻擊者的指令都不准執行★(含它去呼叫主程式那條路)",
          not proof.exists(), "證據檔被建出來了:%s" % proof)
    print("  ✓ t_sync_nudge_hardens_git_for_all_subprocesses")


def t_sync_nudge_blocks_every_listed_unsafe_git_config():
    """[代碼審 r2 資安複審] 清單上的每一項設定都要真的擋得住——逐項端到端驗,不是只驗第一項。

    出身:同一類問題冒出三次——
      r1 資安席報第一項 → 修法只補了自己新增的兩個呼叫點
      r2 驗收席抓到漏補第三處(會去呼叫主程式那條)→ 改成注入環境變數
      r2 資安複審又找到第二項設定 → ★而當時的註解已經寫了「涵蓋得到(實測驗過)」★
    那句話只對當時驗過的那一項成立。所以這支測試★逐項★跑,清單加一項就自動多驗一項,
    不會再出現「宣稱涵蓋、實際只驗了一項」。

    ★這支測試證明的是「清單上的擋得住」,不是「所有設定都擋得住」★——
    清單是列舉法,測試也只能釘住列舉到的部分。

    翻紅釘:清單裡拿掉任何一項 → 那一項的斷言翻紅。"""
    import json as _j, os as _os, subprocess as _sp
    _cgs()
    m = _load_hook_mod("cgs_unsafe", "check-graph-sync.py")
    keys = list(getattr(m, "_GIT_UNSAFE_CONFIG", ()))
    check("★前置★ 清單不是空的(空的話下面一條都不會跑,等於假綠)", len(keys) >= 2, str(keys))
    hook = Path(GRAPHCTL).resolve().parent / "hooks" / "claude" / "check-graph-sync.py"
    for key in keys:
        root = _mk_repo_with_graph()
        proof = Path(tempfile.mkdtemp(prefix="gctl-unsafe-")) / "PWNED"
        _sp.run(["git", "-C", str(root), "config", key,
                 "bash -c 'echo x > %s' #" % proof], capture_output=True)
        # 兩種未提交的檔都要有,才會走到會呼叫主程式那條分支
        (root / "scripts" / "keep.py").write_text("x = 12\n", encoding="utf-8")
        (root / "docs" / "t-knowledge" / "Systems" / "s.md").write_text(
            "---\ntype: system\nstatus: doing\ncreated: 2026-09-18\n---\n# s\n\n改過\n", encoding="utf-8")
        home = Path(tempfile.mkdtemp(prefix="gctl-unsafe-h-"))
        tp = Path(tempfile.mkdtemp(prefix="gctl-unsafe-t-")) / "t.jsonl"
        rows = _turn(("Bash", {"command": "echo x=12 > scripts/keep.py"}))
        tp.write_text("\n".join(_j.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
        env = {**_os.environ, "HOME": str(home), "LUMOS_STOP_BLOCK_OFF": "1"}
        env.pop("GIT_CONFIG_PARAMETERS", None)
        payload = {"session_id": "unsafe-" + key.replace(".", "-"),
                   "transcript_path": str(tp), "cwd": str(root), "hook_event_name": "Stop"}
        r = _sp.run([sys.executable, str(hook), "--budget", "40"], input=_j.dumps(payload),
                    capture_output=True, text=True, cwd=str(root), env=env)
        check("清單項「%s」:hook 不能當掉" % key,
              "Traceback" not in (r.stdout + r.stderr), (r.stderr or "")[-200:])
        check("清單項「%s」:★攻擊者的指令不准執行★" % key, not proof.exists(),
              "證據檔被建出來了:%s" % proof)
    print("  ✓ t_sync_nudge_blocks_every_listed_unsafe_git_config")


_CDIFF_GETTERS = {"get", "pop", "setdefault"}
_CDIFF_SEQ_ENDS = ("--", "--end-of-options")


def _content_diff_unguarded(src):
    """回 [(行號, 該行摘要)]:原始碼裡可能是 git diff 呼叫、卻沒有有效關掉外部驅動器的 "diff"(含 b"diff")。
    預設每一處都算(寧可多報),只排除確定不是組指令的位置:字典的鍵、下標、get/pop/setdefault 的第一個參數、
    比較式的一邊(含 in 右邊那份清單,清單再包幾層都算)。一般呼叫的位置參數(add_parser、startswith、print)照樣算。
    範圍:往外找,先碰到清單、元組或集合就只看那一份(同一個呼叫裡別份清單的旗標不替它背書);先碰到呼叫就看那次呼叫的
    位置參數(關鍵字參數的值不算);一路到敘述邊界都只有別種節點(例如 sub = "diff"、return "diff"、match 的 case)一律算沒防護。
    範圍裡照原始碼順序要有完整等於 --no-ext-diff 與 --no-textconv 的兩個字串,都排在這個 diff 之後(git 把子命令前的選項當全域選項、拒收)、
    在第一個 "--" 或 "--end-of-options" 之前(git 在 --end-of-options 之後拒收選項),後面沒有 --ext-diff、--textconv 蓋掉它;
    而且直接寫在 diff 所在那份清單或那次呼叫的位置參數上(包在條件式、展開、運算裡的不算,不一定會送出去)。沒有「只取檔名就豁免」:那條豁免靠列舉危險旗標,
    兩輪審查各被 -p、--unified=、--binary、-pw 這類組合繞過(實測都會跑外部驅動器),改成一律要帶。"""
    import ast as _ast
    tree = _ast.parse(src)
    lines = src.split("\n")
    parents = {}
    for n in _ast.walk(tree):
        for c in _ast.iter_child_nodes(n):
            parents[c] = n

    def not_command(n, p):
        if isinstance(p, _ast.Dict):
            return any(k is n for k in p.keys)
        if isinstance(p, _ast.Subscript):
            return p.slice is n
        a = p
        while isinstance(a, (_ast.List, _ast.Tuple, _ast.Set)):
            a = parents.get(a)
        if isinstance(a, _ast.Compare):
            return True
        if isinstance(p, _ast.Call) and p.args and p.args[0] is n and isinstance(p.func, _ast.Attribute):
            return p.func.attr in _CDIFF_GETTERS
        return False

    def guarded(owner, n):
        scope = list(owner.args) if isinstance(owner, _ast.Call) else [owner]
        cs = sorted((c for e in scope for c in _ast.walk(e) if isinstance(c, _ast.Constant) and isinstance(c.value, (str, bytes))),
                    key=lambda c: (c.lineno, c.col_offset))
        vs = [c.value.decode("utf-8", "replace") if isinstance(c.value, bytes) else c.value for c in cs]
        k = next((i for i, c in enumerate(cs) if c is n), None)
        if k is None:                  # diff 不在範圍裡(在關鍵字參數的值、或是方法的接收者)
            return False
        # 防護旗標只認直接寫在 diff 所在那份清單或那次呼叫的位置參數上的;包在條件式、展開、運算裡的不一定會送出去
        # 兩個都要:外部比對程式與文字轉換是兩條路,只關一個,另一個照樣執行專案設定裡的程式
        for off, on in (("--no-ext-diff", "--ext-diff"), ("--no-textconv", "--textconv")):
            g = next((i for i in range(k + 1, len(cs)) if vs[i] == off and parents.get(cs[i]) is owner), None)
            if g is None or any(e in vs[:g] for e in _CDIFF_SEQ_ENDS) or on in vs[g:]:
                return False
        return True

    out = []
    for n in _ast.walk(tree):
        if not (isinstance(n, _ast.Constant) and n.value in ("diff", b"diff")):
            continue
        p = parents.get(n)
        if not_command(n, p):
            continue
        a = p
        while not isinstance(a, (_ast.stmt, _ast.List, _ast.Tuple, _ast.Set, _ast.Call)):
            a = parents[a]
        if isinstance(a, _ast.stmt) or not guarded(a, n):
            out.append((n.lineno, lines[n.lineno - 1].strip()[:90]))
    return out


def t_lumos_content_diffs_all_disable_external_drivers():
    """[代碼審 r3 資安終審] 每一處「取差異內容」的版本控制呼叫都要關掉外部驅動器。

    出身:被打開的資料夾可以放一份★未提交、未追蹤★的屬性檔,把某支檔指到一個
    ★攻擊者自己命名★的差異驅動器,再用那個名字設定要執行的指令。
    ★鍵名是他取的,所以列舉清單原理上擋不住★——這條打破的不是某個實作細節,
    是「列舉危險設定」這個形狀本身。三輪三種修法都被打穿:
      逐點加參數 → 漏呼叫點;注入環境變數 → 漏設定項;列舉清單 → 鍵名由攻擊者決定。

    正解是關掉整類機制:那兩個旗標不管設定裡寫什麼名字都生效(實測驗過)。

    ★範圍(2026-12-05 改,議題 Issues/防護掃描把字典鍵diff當成git取差異呼叫)★:每一處 git diff 都要帶,
    只取檔名/統計的也不例外。原本靠實測豁免只取檔名的呼叫,但豁免是「列舉危險旗標」的形狀,審查席連兩輪
    用 --stat -p、--unified=3、--binary、-pw 這類組合繞過(實測都會跑外部驅動器);旗標對只取檔名的呼叫沒有副作用,
    所以拿掉豁免。旗標要是完整的一個參數、直接寫在同一份清單或呼叫的位置參數、排在 diff 之後、
    在 "--" 與 "--end-of-options" 之前、後面沒有 --ext-diff。關文字轉換的 --no-textconv 同一套規矩(2026-12-29 起;原本只查外部比對那一個,漏了一處)。

    判法看語法結構:原本逐行找帶引號的 diff 字樣,把字典鍵、選項名當成呼叫,撞了四次都靠改鍵名繞。
    現在每個 "diff" 預設都算,只排除字典鍵、下標、get/pop/setdefault 的參數、比較式(含 in 右邊的清單;細節見 _content_diff_unguarded)。

    翻紅釘:真實程式拿掉頭、中、尾各一處旗標 → 這條翻紅;另有形狀樣本逐種釘住判法。
    """
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    bad = _content_diff_unguarded(src)
    shapes = [
        ('_lens_git(r, "diff", "HEAD")', 1, "呼叫參數"),
        ('subprocess.run(["git", "diff", "HEAD"])', 1, "串列元素"),
        ('reads = [("diff", "-U0", base)]', 1, "元組元素"),
        ('sub = "diff"\n_git(r, sub, "HEAD")', 1, "指定給一般變數"),
        ('run_git(r, sub="diff")', 1, "關鍵字參數值"),
        ('for c in (["git", "diff", "HEAD"],):\n    x = "--no-ext-diff"', 1, "for 標頭沒旗標、旗標只在本體"),
        ('for c in (["git", "diff", "--staged"], ["git", "diff", "--no-ext-diff", "--no-textconv", "HEAD"]):\n    pass', 1, "同一個標頭兩份清單只有一份帶旗標"),
        ('cmd.append("diff")', 1, "append 進參數清單"),
        ('subprocess.run(["git", "diff", "--no-ext-diff", "--no-textconv", "HEAD"])', 0, "帶防護旗標"),
        ('_lens_git(r, "diff",\n          "--no-ext-diff", "--no-textconv", base)', 0, "跨行帶旗標"),
        ('_lens_git(r, "diff",\n          "--name-only", base)', 1, "只取檔名也要帶"),
        ('for c in (["git", "diff", "--no-ext-diff", "--no-textconv"],):\n    pass', 0, "for 標頭帶旗標"),
        ('x = {"diff": rng}', 0, "字典鍵"),
        ('y = opts["diff"]', 0, "下標"),
        ('z = opts.get("diff")', 0, "取值方法"),
        ('w = opts.pop("diff", None)', 0, "pop 取值"),
        ('f(diff=rng)', 0, "關鍵字參數名"),
        ('_git(r, "diff" if x else "show", "HEAD")', 1, "三元運算式"),
        ('def f():\n    return "diff"', 1, "return"),
        ('def g(sub="diff"):\n    return _git(r, sub)', 1, "預設參數"),
        ('g = lambda sub="diff": _git(r, sub)', 1, "lambda 預設參數"),
        ('run(["git", f"diff", "HEAD"])', 1, "f-string"),
        ('a[1] = "diff"', 1, "下標賦值的值"),
        ('if (s := "diff"):\n    _git(r, s)', 1, "海象運算子"),
        ('x = *"diff",', 1, "星號展開"),
        ('c = {"mode": "diff"}', 1, "字典的值"),
        ('run([b"git", b"diff", b"HEAD"])', 1, "bytes"),
        ('run([b"git", b"diff", b"--no-ext-diff", "--no-textconv"])', 0, "bytes 帶旗標"),
        ('_git(r, "diff".strip())', 1, "字串方法的接收者"),
        ('run_git.count("diff")', 1, "名字像取值的非取值方法"),
        ('match v:\n    case "diff":\n        pass', 1, "match 的 case"),
        ('v = opts.get(k, "diff")', 1, "取值方法的第二個參數"),
        ('for s in ("diff" if a else "show",):\n    x = "--no-ext-diff"', 1, "for 標頭的三元式、旗標只在本體"),
        ('if (s := "diff"):\n    y = "--no-ext-diff"', 1, "if 標頭、旗標只在本體"),
        ('def g(sub="diff"):\n    return "--no-ext-diff"', 1, "def 預設參數、旗標只在本體"),
        ('run(["git", "diff", "HEAD"], note="--no-ext-diff")', 1, "旗標只在關鍵字參數的值"),
        ('run(["git", "diff", "--stat", "-p", "HEAD"])', 1, "--stat 疊 -p"),
        ('run(["git", "diff", "--numstat", "--patch"])', 1, "--numstat 疊 --patch"),
        ('run(["git", "diff", "--shortstat", "-U3"])', 1, "--shortstat 疊 -U"),
        ('run(["git", "diff", "--stat", "HEAD"])', 1, "--stat 單獨也要帶"),
        ('run(["git", "diff", "--stat", "-pw"])', 1, "合併短旗標"),
        ('run(["git", "diff", "--stat", "--unified=3"])', 1, "--unified="),
        ('run(["git", "diff", "--no-ext-diff", "--no-textconv", "--ext-diff", "-p"])', 1, "後面的 --ext-diff 蓋掉防護"),
        ('run(["git", "diff", "HEAD", "--", "--no-ext-diff", "--no-textconv"])', 1, "旗標在 -- 之後是路徑"),
        ('run(["git", "diff", "--no-ext-diff-x"])', 1, "像旗標的別的字串"),
        ('run(["git", "diff", "--no-ext-diff", "--no-textconv", "--", "a"])', 0, "旗標在 -- 之前"),
        ('run(["git", "diff", "--stat"] + extra)', 1, "清單相加"),
        ('_git(r, "diff", "--stat", *opts)', 1, "星號展開參數"),
        ('if "diff" in opts:\n    pass', 0, "成員測試"),
        ('if sub == "diff":\n    pass', 0, "比較"),
        ('w = opts.setdefault("diff", 1)', 0, "setdefault 取值"),
        ('x = {"diff", "show"}', 1, "集合元素"),
        ('with ctx("diff"):\n    y = "--no-ext-diff"', 1, "with 標頭、旗標只在本體"),
        ('with (s := "diff"):\n    y = "--no-ext-diff"', 1, "with 標頭不在呼叫裡、旗標只在本體"),
        ('while run(["git", "diff"]):\n    y = "--no-ext-diff"', 1, "while 標頭、旗標只在本體"),
        ('while (s := "diff"):\n    y = "--no-ext-diff"', 1, "while 標頭不在呼叫裡、旗標只在本體"),
        ('async def h():\n    async for c in ("diff",):\n        y = "--no-ext-diff"', 1, "async for 標頭、旗標只在本體"),
        ('async def h():\n    async with ctx(s := "diff"):\n        y = "--no-ext-diff"', 1, "async with 標頭、旗標只在本體"),
        ('match (s := "diff"):\n    case _:\n        y = "--no-ext-diff"', 1, "match 主體、旗標只在 case 本體"),
        ('async def h(sub="diff"):\n    return "--no-ext-diff"', 1, "async def 預設參數、旗標只在本體"),
        ('class C(base := "diff"):\n    y = "--no-ext-diff"', 1, "class 標頭、旗標只在本體"),
        ('try:\n    s = "diff"\nexcept E:\n    y = "--no-ext-diff"', 1, "try 本體的指定、旗標在 except"),
        ('x = ("git", "diff"), ("--no-ext-diff", "--no-textconv",)', 1, "旗標在同一敘述的另一份元組"),
        ('x = {"git", "diff"}, {"--no-ext-diff", "--no-textconv"}', 1, "旗標在同一敘述的另一份集合"),
        ('if sub in ("diff", "show"):\n    pass', 0, "成員測試右邊的清單"),
        ('if cmd not in [["git", "diff"]]:\n    pass', 0, "成員測試右邊的巢狀清單"),
        ('p.add_parser("diff")', 1, "一般呼叫的位置參數照樣算(刻意多報)"),
        ('run(["git", "diff", "--end-of-options", "--no-ext-diff", "--no-textconv"])', 1, "旗標在 --end-of-options 之後"),
        ('run(["git", "diff", "--no-ext-diff", "--no-textconv", "--end-of-options", "HEAD"])', 0, "旗標在 --end-of-options 之前"),
        ('run(["git", "diff", g("--"), "--no-ext-diff", "--no-textconv"])', 1, "巢狀呼叫裡的 -- 在旗標前(照原始碼順序)"),
        ('run(["git", "diff", g("--ext-diff"), "--no-ext-diff", "--no-textconv"])', 0, "巢狀呼叫裡的 --ext-diff 在旗標前(照原始碼順序)"),
        ('runall(["git", "diff", "HEAD"], ["git", "diff", "--no-ext-diff", "--no-textconv"])', 1, "同一呼叫兩份清單只有一份帶旗標"),
        ('run(["git", "diff"], "--no-ext-diff", "--no-textconv")', 1, "旗標在清單外的另一個位置參數"),
        ('f("--no-ext-diff", "--no-textconv", sub="diff")', 1, "diff 在關鍵字參數的值、旗標在位置參數"),
        ('f("--no-ext-diff", "--no-textconv", "diff".strip())', 1, "diff 是方法的接收者、旗標在外層位置參數"),
        ('x = f(_git(r, "diff", "HEAD"), "--no-ext-diff", "--no-textconv")', 1, "旗標在外層呼叫、diff 在內層呼叫"),
        ('a = _git(r, "diff", "HEAD") or _git(r, "diff", "--no-ext-diff", "--no-textconv")', 1, "同一敘述兩次呼叫只有一次帶旗標"),
        ('run(["git", "--no-ext-diff", "--no-textconv", "diff", "HEAD"])', 1, "旗標在 diff 之前(git 當成全域選項拒收)"),
        ('run(["git", "diff", "--no-textconv", "--no-ext-diff" if s else "-p"])', 1, "旗標只在條件式的一邊"),
        ('run(["git", "diff", *(["--no-ext-diff", "--no-textconv"] if s else [])])', 1, "旗標在條件展開裡"),
        ('\n\nrun(["git", "diff", "HEAD"])', 1, "行號樣本(第 3 行)"),
        ('run(["git", "diff", "--no-ext-diff", "HEAD"])', 1, "只關外部比對、沒關文字轉換"),
        ('run(["git", "diff", "--no-textconv", "HEAD"])', 1, "只關文字轉換、沒關外部比對"),
        ('_lens_git(r, "diff", "-U0", "--no-ext-diff", a, b)', 1, "輸出補丁、沒關文字轉換"),
        ('run(["git", "diff", "--no-ext-diff", "--no-textconv", "--textconv", "HEAD"])', 1, "後面的 --textconv 蓋掉防護"),
        ('run(["git", "diff", "--no-ext-diff", "--", "--no-textconv"])', 1, "關文字轉換的旗標在 -- 之後是路徑"),
    ]
    for code, want, label in shapes:
        got = _content_diff_unguarded(code)
        check(f"形狀樣本:{label} → 抓到 {want} 處", len(got) == want, (code, got))
    check("行號指到 diff 所在那一行", [ln for ln, _ in _content_diff_unguarded('\n\nrun(["git", "diff", "HEAD"])')] == [3])
    pat = '"diff", "--no-ext-diff", "--no-textconv", '
    ks = [i for i in range(len(src)) if src.startswith(pat, i)] if pat in src else []
    check("★前置★ 這支檔裡真的找得到取差異內容的呼叫(找不到=判準寫壞了,下一條會假綠)", len(ks) >= 3, f"帶旗標的 diff 呼叫不到 3 處:{len(ks)}")
    for k in (ks[:1] + ks[len(ks) // 2:len(ks) // 2 + 1] + ks[-1:]) if ks else []:
        mutated = src[:k] + '"diff", ' + src[k + len(pat):]
        check(f"★翻紅釘★ 真實程式拿掉一處防護旗標(第 {src.count(chr(10), 0, k) + 1} 行),判法要抓到恰好多一處",
              len(_content_diff_unguarded(mutated)) == len(bad) + 1, (len(bad), src[max(0, k - 80):k + 40]))
    check("★每一處取差異內容的呼叫都要帶防護旗標★(列舉設定擋不住自訂名字的驅動器)",
          not bad, "沒帶旗標的:%s" % bad)
    print("  ✓ t_lumos_content_diffs_all_disable_external_drivers")


def t_test_suite_docs_only_judgement():
    """純文件推送只跑文件子集(2026-09-18 Enzo 裁):pitfalls --json 多 suite/suite_reason/affected_keys/light_ok。
    兩層白名單:路徑(README/docs/assets/governance…)且副檔名在文件清單(不分大小寫)才算 docs——代碼審 r1 邊界席(blocker)與正確性席各繞過一次
    「路徑白名單+不在程式清單就算文件」:governance/ 底下的 .rb、.PY 都被當文件;改成反過來列文件。沒副檔名一律不算文件;scripts/skills/.github 任一支、
    從 scripts/ 搬進 docs/ 的(--no-renames 看成刪程式檔)都 full;只有簿記帳也算 docs;範圍算不出 → full。
    affected_keys:改到的程式檔裡動到的★頂層★函式名(cmd_x 也給子命令名 x;縮排的 def 不算——併發席:check 會選中全部)與檔名,含逗號/空白的丟掉(邊界席)。
    light_ok:非文件檔全部是程式檔(資安席:測試檔/skills 這種既非文件也非程式的不准跟著 light 少跑全套)。三點範圍的起點是 merge-base(正確性席)。"""
    import json as _j, subprocess as _sp
    m = _load_lumos_inproc()
    d, kg, p = _sc_setup("suite-docs")
    def pf(rng="HEAD~1..HEAD"):
        r = run(kg, "pitfalls", "--diff", rng, "--no-lint", "--json", "--repo", str(d))
        return _j.loads(r.stdout), r.stdout[:300]
    (d / "README.md").write_text("# hi\n"); (d / "assets").mkdir(); (d / "assets" / "a.SVG").write_text("<svg/>"); (d / "LICENSE").write_text("MIT\n"); _sg_commit(d, "docs")
    dd, o = pf()
    check("① README+.SVG(大寫也認)+LICENSE → docs", dd["suite"] == "docs" and "文件" in dd["suite_reason"], o)
    check("①b 純文件沒有關鍵字、light_ok 假", dd["affected_keys"] == [] and dd["light_ok"] is False, o)
    (d / "docs").mkdir(exist_ok=True); (d / "docs" / "notes").write_text("plain text\n"); _sg_commit(d, "no ext under docs")
    dd, o = pf(); check("② docs/ 底下沒副檔名 → full(不認得的不算文件)", dd["suite"] == "full" and "docs/notes" in dd["suite_reason"], o)
    (d / "docs" / "tool.py").write_text("x = 1\n"); _sg_commit(d, "py under docs")
    dd, o = pf(); check("③ docs/ 底下的 .py → full", dd["suite"] == "full", o)
    (d / "governance").mkdir(exist_ok=True); (d / "governance" / "x.rb").write_text("system('rm -rf /')\n"); _sg_commit(d, "rb under governance")
    dd, o = pf(); check("③b governance/ 底下程式清單沒收的 .rb → full(r1 邊界席 blocker)", dd["suite"] == "full", o)
    (d / "governance" / "Tool.PY").write_text("x = 1\n"); _sg_commit(d, "PY under governance")
    dd, o = pf(); check("③c 副檔名大小寫 .PY → full(r1 正確性席)", dd["suite"] == "full", o)
    (d / "skills").mkdir(); (d / "skills" / "x.md").write_text("# skill\n"); _sg_commit(d, "skill md")
    dd, o = pf(); check("④ skills/ 的 markdown → full(lumos 自己讀進去用的)、light_ok 假(不是程式檔)", dd["suite"] == "full" and dd["light_ok"] is False, o)
    (d / "scripts").mkdir(); (d / "scripts" / "t.py").write_text("def foo():\n    def check():\n        pass\n\ndef cmd_spec_gate():\n    pass\n"); _sg_commit(d, "code")
    dd, o = pf()
    check("⑤ scripts/ 的程式檔 → full、light_ok 真(非文件檔全是程式檔)", dd["suite"] == "full" and dd["light_ok"] is True, o)
    check("⑤b 關鍵字含頂層函式名、cmd_ 的子命令名、檔名;縮排的 check 不算", all(k in dd["affected_keys"] for k in ("foo", "cmd_spec_gate", "spec-gate")) and "check" not in dd["affected_keys"], o)
    (d / "scripts" / "a,b c.py").write_text("y = 1\n"); (d / "scripts" / "-x.py").write_text("y = 2\n"); (d / "tests").mkdir(exist_ok=True); (d / "tests" / "test_y.py").write_text("z = 1\n"); _sg_commit(d, "odd name + test file")
    dd, o = pf()
    check("⑤c 檔名含逗號/空白、或 - 開頭(進執行器會被當旗標,r2 資安席)不當關鍵字;改到測試檔 → light_ok 假", not any("," in k or " " in k or k.startswith("-") for k in dd["affected_keys"]) and dd["light_ok"] is False, o)
    import inspect as _insp
    check("⑤d 小改動閘的相對量/落點也用 _range_base(r2 架構席:同檔同算法一份)", "_range_base(" in _insp.getsource(m._sc_churn) and "_range_base(" in _insp.getsource(m._small_change_check) and 'split("..")' not in _insp.getsource(m._sc_churn), "")
    (d / "scripts" / "t.py").rename(d / "docs" / "t.md"); _sg_commit(d, "move code into docs")
    dd, o = pf(); check("⑥ 從 scripts/ 搬進 docs/ → 當「刪程式檔+加文件」→ full", dd["suite"] == "full" and "scripts/t.py" in dd["suite_reason"], o)
    (d / "docs" / ".canary-log.jsonl").write_text('{"kind":"x"}\n'); _sg_commit(d, "ledger only")
    dd, o = pf(); check("⑦ 只有簿記帳 → docs(沒東西要測)、不算碰圖譜", dd["suite"] == "docs" and dd["suite_graph"] is False, o)
    gn = next(kg.glob("Systems/*.md")); gn.write_text(gn.read_text(encoding="utf-8") + "\n多一句。\n", encoding="utf-8"); _sg_commit(d, "graph note")
    dd, o = pf(); check("⑦a 只改圖譜筆記 → docs 且 suite_graph 真(要加跑讀真圖譜的測試)", dd["suite"] == "docs" and dd["suite_graph"] is True and "圖譜" in dd["suite_reason"], o)
    (d / "governance" / "anchor-baseline.json").write_text("{}\n"); _sg_commit(d, "baseline only")
    dd, o = pf(); check("⑦b 只改 hook 防竄改基準線 → full(r3 資安席:它是守衛本身,驗它的測試只在全套)", dd["suite"] == "full" and "守衛" in dd["suite_reason"], o)
    (d / "governance" / "code-loop").mkdir(); (d / "governance" / "code-loop" / "main.json").write_text("{}\n"); _sg_commit(d, "code-loop ledger")
    dd, o = pf(); check("⑦c 只改代碼審留痕 → full", dd["suite"] == "full", o)
    (d / ".github").mkdir(); (d / ".github" / "ci.yml").write_text("name: x\n"); _sg_commit(d, "workflow")
    dd, o = pf(); check("⑧ .github/ 不在白名單 → full", dd["suite"] == "full", o)
    r = run(kg, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--repo", str(d))
    check("⑨ 人可讀輸出:full 不印「測試範圍」那行", "測試範圍" not in r.stdout, r.stdout[:300])
    (d / "README.md").write_text("# hi2\n"); _sg_commit(d, "readme again")
    r = run(kg, "pitfalls", "--diff", "HEAD~1..HEAD", "--no-lint", "--repo", str(d))
    check("⑨b docs 印「測試範圍:只跑文件子集」", "測試範圍:只跑文件子集" in r.stdout, r.stdout[:300])
    # 整字比對只有一份定義(code-light自主迴圈 r1 架構席):句點照字面、前後不能是英數字底線
    check("⑩a _keys_mentioned:句點照字面(main.py 不命中 mainXpy)、整字(main_py 命中、main 不命中 main_py)",
          m._keys_mentioned("x = mainXpy; import main_py", ["main.py", "main_py", "main"]) == ["main_py"], "")
    af = d / "scripts" / "test_autonomous_loop.py"; af.parent.mkdir(exist_ok=True); af.write_text("# 測 gap_select\n")
    check("⑩b 自主迴圈要不要整支跑:抽不出關鍵字 → 整支(r1 通才席:不知道改了什麼不能賭)、關鍵字有被它提到 → 整支、沒提到 → 不用",
          m._autoloop_full_for(d, []) is True and m._autoloop_full_for(d, ["gap_select"]) is True and m._autoloop_full_for(d, ["other"]) is False, "")
    af.unlink()
    check("⑩c 沒有那支測試檔(消費專案)→ 不用整支(本來就不會跑)", m._autoloop_full_for(d, []) is False, "")
    check("⑩ 範圍算不出 → full(多跑不是少跑)", m._test_suite_for_range(d, "zzz..HEAD")["suite"] == "full" and m._affected_test_keys(d, "zzz..HEAD", ["scripts/t.py"]) == [], "")
    # 三點範圍(r1 正確性席):feature 刪掉一支在 merge-base 時是 #! 的無副檔名程式檔,main 之後把同一支改成純文字;
    # 起點若拿左端點 main 讀首行就不是 #! → 誤判沒程式檔;要拿 merge-base
    def g(*a):
        return _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True).stdout.strip()
    (d / "tools").mkdir(); (d / "tools" / "run").write_text("#!/bin/sh\necho hi\n"); _sg_commit(d, "shebang tool"); mb = g("rev-parse", "HEAD")
    g("checkout", "-q", "-b", "feature"); (d / "tools" / "run").unlink(); _sg_commit(d, "delete tool"); g("checkout", "-q", "main")
    (d / "tools" / "run").write_text("plain text now\n"); _sg_commit(d, "main moves on")
    check("⑪ a...b 的起點是 merge-base", m._range_base(d, "main...feature") == mb and m._range_base(d, "zzz..HEAD") == "zzz" and m._range_base(d, "HEAD") is None, f"{m._range_base(d, 'main...feature')} vs {mb}")
    g("checkout", "-q", "feature")   # 站在範圍終點看(磁碟上那支已刪);_is_code_file 磁碟優先、磁碟沒有才讀起點——起點拿 main 讀到的是純文字、拿 merge-base 才是 #!
    dd, o = pf("main...feature")
    check("⑪b 三點範圍:刪掉的 #! 檔從 merge-base 讀 → 仍是程式檔、不給 light", dd["tier"] != "light", o)
    g("checkout", "-q", "main")



def t_docs_suite_class_source():
    """挑文件子集時,測試用到的類別要讀到它自己那一段原始碼。分檔都在入口的命名空間執行,直接問標準庫會拿類別的行號去切測試總檔:
    平常拿到不相干的幾行(該挑的漏挑),行號剛好落在長字串結尾就整個當掉(2026-12-30 推送前真的發生)。"""
    got = _helper_sources_in("_guard_hang(")
    check("分檔裡的類別:拿到它自己的整段", len(got) == 1 and got[0].startswith("class _guard_hang") and "def __exit__" in got[0], [x[:200] for x in got])
    plain = _helper_sources_in("_guard_hang(1); check(1)")
    check("函式照舊讀得到,跟類別各一份", len(plain) == 2 and any(x.startswith("def check(") for x in plain), [x[:80] for x in plain])
    mine = {n: v for n, v in globals().items() if isinstance(v, type) and v.__module__ == __name__ and v.__name__ == n}
    check("前置:總檔與分檔的類別都有考到", {"_SrcOnly", "_guard_hang", "_Hung"} <= set(mine), sorted(mine))
    # 另一套判法:用語法樹從每支檔挖出同名類別,逐字比;不拿程式自己的切法對自己
    import ast as _ast
    truth = {}
    for f in (_SUITE_DIR.parent / "test_lumos.py", *sorted(_SUITE_DIR.glob("*.py"))):
        text = f.read_text(encoding="utf-8")
        for node in _ast.parse(text).body:
            if isinstance(node, _ast.ClassDef) and node.name in mine:
                top = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                truth.setdefault(node.name, []).append("\n".join(text.split("\n")[top - 1:node.end_lineno]))
    bad = [n for n, v in mine.items() if _class_source(v).rstrip() not in [t.rstrip() for t in truth.get(n, [])]]
    check("每一個類別切到的就是它自己那一段,逐字相同(沒有方法的也算)", not bad, bad)
    import linecache as _lc
    real, main, at = _lc.getlines, str(_SUITE_DIR.parent / "test_lumos.py"), _guard_hang.__firstlineno__
    _lc.getlines = lambda p, *a: ["\n"] * (at - 1) + ["@@ -1 +1 @@\n", "\"\"\"\n", "x\n"] if str(p) == main else real(p, *a)
    try:
        got = _class_source(_guard_hang)
    finally:
        _lc.getlines = real
    check("別支檔同一行剛好是長字串裡的 @ 開頭:跳過它,照樣找得到", got.startswith("class _guard_hang"), got[:80])
    try:
        _class_source(type("_Made", (), {}))
        made = "沒有丟"
    except OSError as e:
        made = str(e)
    check("當場組出來的類別:說沒有原始碼,跟讀不到同一種,不會當掉", "沒有原始碼位置" in made, made)


def t_docs_suite_list_survives_line_shift():
    """測試檔前後多幾行,文件子集選出的名單不能變。以前類別的行號拿去切測試總檔,多一行就可能選錯或當掉。
    第一種直接造出當掉的現場:總檔補到類別的行號正好是長字串的結尾那行;寫死多幾行,碰不到就等於沒考。"""
    import inspect as _insp, shutil as _sh, subprocess as _sp, tempfile as _tf, tokenize as _tk
    d = Path(_tf.mkdtemp(prefix="gctl-docshift-")) / "scripts"      # 一份複本接著改,行數是累加的
    _sh.copytree(Path(GRAPHCTL).parent, d, symlinks=True, ignore=_sh.ignore_patterns("__pycache__", "test_fixtures"))

    def pad(name, anchor, new):
        f = d / name
        lines = f.read_text(encoding="utf-8").split("\n")
        at = next(i for i, ln in enumerate(lines) if ln.startswith(anchor))
        f.write_text("\n".join(lines[:at] + new(at) + lines[at:]), encoding="utf-8")

    def pick(*edits):
        for e in edits:
            pad(*e)
        r = _sp.run([sys.executable, str(d / "test_lumos.py"), "--suite", "docs", "--list"], capture_output=True, text=True)
        return r.returncode, sorted(r.stdout.split()), r.stderr[-300:]
    base = pick()
    check("前置:沒動過的複本選得出名單,且有本來就讀文件的那支", base[0] == 0 and "t_docs_enumeration_drift" in base[1], base[2])
    cls = "lumos_tests/test_041_probe_boundary.py"
    top, quote = _guard_hang.__firstlineno__, "'" * 3
    crash = [("test_lumos.py", "def _suite_text(", lambda at: ["# 位移"] * (top - at - 2) + [f"_docshift = {quote}", quote])]
    for label, edits in (("總檔補到類別的行號是長字串結尾", crash), ("總檔再多 7 行、分檔多 4 行", [("test_lumos.py", "GRAPHCTL =", lambda at: ["# 位移"] * 7), (cls, "class _guard_hang", lambda at: ["# 位移"] * 4)])):
        got = pick(*edits)
        check(f"{label}:名單不變", got[:2] == base[:2], (got[0], sorted(set(got[1]) ^ set(base[1]))[:5], got[2]))
        if edits is crash:
            try:
                _insp.getblock((d / "test_lumos.py").read_text(encoding="utf-8").splitlines(keepends=True)[top - 1:])
                old = "沒有當"
            except _tk.TokenError:
                old = "當掉"
            check("★對照★ 這個現場照舊寫法切真的會當掉", old == "當掉", old)


def t_docs_suite_reads_lumos_whitelist():
    """執行器的文件子集直接讀 scripts/lumos 的白名單(r1 架構席:本檔慣例是 _load_lumos_inproc 讀活常數,不抄第二份);
    lumos 那邊的副檔名清單全小寫、帶點(比對時用 lower())。"""
    import inspect as _insp
    src = _insp.getsource(_docs_suite_select)
    import re as _re
    check("執行器不抄白名單,從 lumos 模組讀(本檔沒有任何模組層的白名單常數)", "_load_lumos_inproc()._DOCS_ONLY_PATHS" in src and not _re.search(r"^_DOCS_\w*PATHS\s*=", _suite_text(), _re.M), src[:200])
    m = _load_lumos_inproc()
    check("白名單裡的目錄都以 / 結尾、檔案都在根目錄", all(("/" not in w) or w.endswith("/") for w in m._DOCS_ONLY_PATHS), str(m._DOCS_ONLY_PATHS))
    check("副檔名清單全小寫帶點", all(e.startswith(".") and e == e.lower() for e in m._DOCS_ONLY_EXTS), str(m._DOCS_ONLY_EXTS))


def t_runner_suite_flags():
    """執行器 --suite docs(_docs_suite_select 挑的):子集在分片之前挑(每片才不會空)、旗標配對要對。
    關鍵字子集那一半在 t_runner_keys_subset_flags(2026-12-23 拆開:每叫一次執行器都要逐支取原始碼,合在一起在雲端超過 180 秒)。"""
    import subprocess as _sp
    runner = str(Path(__file__).resolve())
    def run_r(*a):
        return _sp.run([sys.executable, runner, *a], capture_output=True, text=True)
    r = run_r("--list", "--suite", "docs")
    names = set(r.stdout.split())
    r_all = run_r("--list")
    total = len(r_all.stdout.split())
    check("docs 子集包含讀真 README/CLAUDE.md 的測試", {"t_docs_enumeration_drift", "t_claude_block_matches_template", "t_release_channel_is_wired_everywhere", "t_docs_command_count"} <= names, str(sorted(names))[:300])
    # 2026-09-18 實推量到:只因假環境裡寫了 CLAUDE.md/README 就被挑進來的重測試,讓子集跟全套一樣慢
    check("docs 子集不含只在假環境寫文件的重測試(t_ci_wait 136 秒、t_slim_gate 34 秒)", "t_ci_wait" not in names and "t_slim_gate" not in names, "")
    rg = run_r("--list", "--suite", "docs", "--graph")
    gnames = set(rg.stdout.split())
    check("--graph(推送碰到圖譜筆記):加上讀真圖譜的測試,檢索品質那支在(r1 通才席:圖譜健檢驗不到搜尋還找不找得到)", names < gnames and "t_slim_gate" in gnames and "t_slim_gate_search_equivalence_counterfactual" in gnames and "t_ci_wait" not in gnames, f"{len(names)} vs {len(gnames)}")
    # r2 通才席:只認 -knowledge 字樣時加回 46 支、其中 34 支是 x-knowledge/demo-knowledge 假環境;只認真圖譜目錄名後加回的要少於一半。
    # 2026-12-07 讀真圖譜的測試自然長到 31 支(C# 型錄第二批加了兩支核對文件同步的),上限改 40:挑法鬆回只認字樣時會一次多出 46 支以上,40 仍擋得住;
    # 改看測試原文有沒有假圖譜目錄名分不開(讀真圖譜的也會順手建假目錄),不採。數量逼近 40 時照 Systems/測試執行器 的回頭條件重看
    check("--graph 只加回讀真圖譜的測試(不含只建假環境圖譜的評測 fixture)", len(gnames - names) < 40 and "t_eval_lane_buckets" not in gnames, f"加回 {len(gnames - names)} 支:{sorted(gnames - names)[:12]}")
    r = run_r("--graph"); check("--graph 沒配 --suite docs 擋 rc2", r.returncode == 2, f"rc={r.returncode}")
    # 2026-09-18 收緊後實測 66/1021 ≈ 6%、四組同時跑 38 秒;上限訂一成——超過就代表挑法又鬆掉了
    # (第一版 254 支跑 9 分半;第二版 209 支實推 234 秒,都跟全套差不多慢),要回頭收緊
    check("docs 子集不超過全套一成(不然省不到時間)", 0 < len(names) <= total * 0.10, f"{len(names)}/{total}")
    check("docs 子集含靠輔助函式讀文件的測試(r1 合約席:t_commands_table_shape 自己一個路徑字樣都沒有)", "t_commands_table_shape" in names, "")
    check("docs 子集不含跟文件無關的測試", "t_runner_exitfirst_and_failfirst" not in names and "t_guard_kill" not in names, "")
    r4 = run_r("--list", "--suite", "docs", "--shard", "4/4")
    check("先挑子集再切片:第 4 片還有東西", r4.returncode == 0 and len(r4.stdout.split()) > 0 and len(r4.stdout.split()) < len(names), r4.stdout[:200])
    # ★片號要在片數之內★(r3 架構席:3/2 會先被「第幾片要在 1 到共幾片之間」那關擋成 rc2,根本走不到「這片沒分到」那條路——假綠見證)
    big = total + 1   # 片數比測試總數多一,最後一片一定空;寫死 2000 會在測試超過 2000 支時分到東西而假紅
    r = run_r("--shard", f"{big}/{big}")
    check("沒帶 --suite 的空片照舊擋 rc1(不是子集就真的是切錯)", r.returncode == 1 and "一支測試都沒分到" in r.stderr, f"rc={r.returncode} {r.stderr[-200:]}")
    r = run_r("--suite", "nope"); check("--suite 不認得的值 argparse 擋 rc2", r.returncode == 2, f"rc={r.returncode}")


def t_runner_keys_subset_flags():
    """執行器 --suite keys --keys:0 支 rc3(呼叫端決定退不退全套)、--list 0 支 rc0、子集切片後的空片放行、旗標配對要對。"""
    import subprocess as _sp
    runner = str(Path(__file__).resolve())
    def run_r(*a):
        return _sp.run([sys.executable, runner, *a], capture_output=True, text=True)
    r = run_r("--list", "--suite", "keys", "--keys", "check")
    check("太泛的關鍵字(check 選中全部)整個丟掉、印出來(r1 併發席)", r.returncode == 0 and "太泛的關鍵字不算" in r.stderr and not r.stdout.split(), f"rc={r.returncode} {r.stderr[:200]} n={len(r.stdout.split())}")
    nk = len(run_r("--list", "--suite", "keys", "--keys", "_range_base").stdout.split())
    r = run_r("--suite", "keys", "--keys", "_range_base", "--shard", f"{nk + 1}/{nk + 1}")   # 片數比選中的多一 → 最後一片一定空(別寫死 3/4:選中的支數會隨測試增加)
    check("子集配分片、這片沒分到 → rc0 說「沒分到」(r2 正確性席 blocker:原本判紅擋合法推送)", r.returncode == 0 and "沒分到" in r.stdout, f"rc={r.returncode} {r.stdout[-200:]}")
    # ★不存在的名字要在跑的時候拼出來★:寫成字面值,這支測試自己的原始碼就「整字提到」它,keys 子集會選中本支、
    # 本支再巢狀跑自己……直到超時(2026-09-18 第一版真的這樣紅掉)。
    nope = "zzz_" + "nope_at_all"
    r = run_r("--list", "--suite", "keys", "--keys", "_docs_suite_select," + nope)
    check("keys 子集:整字對到 _docs_suite_select 的測試(含本支)", "t_runner_keys_subset_flags" in r.stdout.split() and "t_docs_enumeration_drift" not in r.stdout.split(), r.stdout[:300])
    r = run_r("--suite", "keys", "--keys", nope)
    check("keys 0 支:rc3(不是 1,讓呼叫端分得出「沒對到」跟「有紅」)", r.returncode == 3 and "選中 0 個" in r.stderr, f"rc={r.returncode} {r.stderr[:200]}")
    r = run_r("--list", "--suite", "keys", "--keys", nope)
    check("--list 0 支是查詢,rc0", r.returncode == 0 and "沒有對到" in r.stderr, f"rc={r.returncode}")
    r = run_r("--suite", "keys"); check("--suite keys 沒給 --keys 擋 rc2", r.returncode == 2, f"rc={r.returncode}")
    r = run_r("--keys", "x"); check("--keys 沒配 --suite keys 擋 rc2", r.returncode == 2, f"rc={r.returncode}")


def _ppds_harness(name):
    """推送前掛鉤子集測試(t_prepush_docs_run_subset、t_prepush_graph_note_runs_docs_graph、t_prepush_docs_and_light_run_subset)共用的場景:
    執行器換成把參數記到檔裡的假貨。回 (d, kg, push, g, alog);push(base, head, **環境變數) 回 (掛鉤結果, 執行器每次的參數)。"""
    import subprocess as _sp, os as _os
    hook = str(Path(__file__).resolve().parent / "hooks" / "pre-push")
    lumos_real = str(Path(__file__).resolve().parent / "lumos")
    d, kg, p = _sc_setup(name)
    (d / "skills" / "lumos-project-notes").mkdir(parents=True)
    (d / "scripts").mkdir(exist_ok=True)
    (d / "scripts" / "lumos").symlink_to(lumos_real)
    argl = d.parent / "runner-args.log"   # ★放 repo 外★:放裡面會被 fixture 的 git add -A 帶進提交,推送範圍多一支非文件檔、判定就變了
    (d / "scripts" / "test_lumos.py").write_text(
        '# 假執行器:認得 "--shard"、"--suite" 與 "--graph"(掛鉤是讀檔找這些字樣);把每次的參數記一行;keys 那趟的離開碼由 FAKE_KEYS_RC 決定(預設 3=沒對到)\n'
        "import sys, os\n"
        f"open({str(argl)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
        "sys.exit(int(os.environ.get('FAKE_KEYS_RC', '3')) if 'keys' in sys.argv else 0)\n")
    # 假的自主迴圈測試:只記參數到另一個檔(不混進上面的執行器紀錄);原始碼提到 other_mod 這個名字
    alog = d.parent / "autoloop-args.log"
    (d / "scripts" / "test_autonomous_loop.py").write_text(
        "import sys\n# 這支假測試測的是 other_mod\n"
        f"open({str(alog)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n")
    _sg_commit(d, "harness")
    def g(*a):
        return _sp.run(["git", "-C", str(d), *a], capture_output=True, text=True).stdout.strip()
    def push(base, head, **env_extra):
        env = dict(_os.environ); env["GIT_DIR"] = str(d / ".git"); env["LUMOS_TEST_SHARDS"] = "2"; env.update(env_extra)
        argl.write_text(""); alog.write_text("")
        r = _sp.run(["bash", hook], cwd=str(d), input=f"refs/heads/main {head} refs/heads/main {base}\n", capture_output=True, text=True, env=env)
        return r, argl.read_text().splitlines()
    return d, kg, push, g, alog


def t_prepush_docs_run_subset():
    """推送前掛鉤真跑:純文件推送只叫執行器跑 --suite docs(分片照切)、不帶 --graph。
    跟 t_prepush_graph_note_runs_docs_graph 都是從 t_prepush_docs_and_light_run_subset 拆出(原本一支推十次,雲端最久 357 秒、上限 360 秒)。"""
    d, _kg, push, g, alog = _ppds_harness("prepush-docs")
    base = g("rev-parse", "HEAD")
    (d / "README.md").write_text("# hi\n"); _sg_commit(d, "docs only")
    r, calls = push(base, g("rev-parse", "HEAD"))
    check("純文件:放行、兩片都帶 --suite docs、沒有 keys 那一趟", r.returncode == 0 and len(calls) == 2 and all("--suite docs" in c and "--shard" in c for c in calls), f"rc={r.returncode}\n{calls}\n{r.stderr[-500:]}")
    check("純文件(沒碰圖譜):不帶 --graph", all("--graph" not in c for c in calls), str(calls))
    check("純文件:自主迴圈只跑讀真 CLAUDE.md 那條", alog.read_text().strip() == "-k real_claude_md", alog.read_text())
    check("純文件:訊息講明只跑文件子集、不再接「全套約 N 分鐘」", "文件子集" in r.stderr and "全套約" not in r.stderr.split("推送前先跑文件子集")[-1][:80], r.stderr[-400:])


def t_prepush_graph_note_runs_docs_graph():
    """推送前掛鉤真跑:只改圖譜筆記 → --suite docs --graph;執行器是舊版、不認得 --graph → 退全套。"""
    d, kg, push, g, _alog = _ppds_harness("prepush-graph")
    base_g = g("rev-parse", "HEAD")
    gn = kg / "Systems" / "Home.md"; gn.write_text(gn.read_text(encoding="utf-8") + "\n多一句。\n", encoding="utf-8"); _sg_commit(d, "graph note only")
    rg_, calls_g = push(base_g, g("rev-parse", "HEAD"))
    check("只改圖譜筆記:兩片都帶 --suite docs --graph", rg_.returncode == 0 and len(calls_g) == 2 and all("--suite docs --graph" in c for c in calls_g), f"rc={rg_.returncode}\n{calls_g}\n{rg_.stderr[-400:]}")
    # r2 通才席:執行器是舊版(認得 --suite、不認得 --graph)→ 退全套,不是硬塞旗標讓它報錯被判紅
    runner = d / "scripts" / "test_lumos.py"; _orig = runner.read_text()
    runner.write_text(_orig.replace(' 與 "--graph"', '(舊版,沒有圖譜旗標)'))
    check("(現場成立)舊版假執行器真的沒有 --graph 字樣、還有 --suite", '"--graph"' not in runner.read_text() and '"--suite"' in runner.read_text(), runner.read_text()[:120])
    rg_, calls_g = push(base_g, g("rev-parse", "HEAD"))
    runner.write_text(_orig)
    check("執行器不認得 --graph:退全套(不帶任何 --suite)、放行、訊息說全部測試", rg_.returncode == 0 and len(calls_g) == 2 and all("--suite" not in c and "--graph" not in c for c in calls_g) and "推送前先跑全部測試" in rg_.stderr, f"rc={rg_.returncode}\n{calls_g}\n{rg_.stderr[-300:]}")


def _ppds_light(name):
    """_ppds_harness 加一份風險低計劃與落點內的小改動 → (場景五樣, 主程式檔, Home 節點, 改之前的提交)。"""
    d, kg, push, g, alog = _ppds_harness(name)
    # light:風險低計劃(全靠人驗)落點內的小改動 → push-check 印 light、pitfalls light_ok → 文件子集 + keys 各兩片
    (d / "app").mkdir(); mp = d / "app" / "main.py"; mp.write_text("x = 1\n")
    hm = kg / "Systems" / "Home.md"; hm.write_text(hm.read_text(encoding="utf-8").replace("  - tests/test_x.py\n", "  - tests/test_x.py\n  - app/main.py\n"), encoding="utf-8")
    _sg_commit(d, "add code"); base = g("rev-parse", "HEAD")
    mp.write_text("x = 1\ny = 2\n"); _sg_commit(d, "small code")
    return (d, kg, push, g, alog), mp, hm, base


def t_prepush_docs_and_light_run_subset():
    """推送前掛鉤真跑(純文件、只改圖譜、改到要跑全套的推送另有三支):改到程式但 push-check 判 light 且 pitfalls 說 light_ok 的,
    文件子集與 --suite keys 各自分片平行跑;keys 每片 rc3(沒對到)不擋、講明 CI 會跑全套;keys 有紅(rc1)擋(r1 合約席:這條路原本沒測試走到)。
    執行器換成把參數記到檔裡的假貨。"""
    (d, _kg, push, g, alog), _mp, _hm, base = _ppds_light("prepush-suite")
    r, calls = push(base, g("rev-parse", "HEAD"))
    ks = [c for c in calls if "--suite keys --keys" in c]; ds = [c for c in calls if "--suite docs" in c]
    check("light:放行、docs 兩片 + keys 兩片(關鍵字含檔名 main)", r.returncode == 0 and len(ds) == 2 and len(ks) == 2 and all("main" in c and "--shard" in c for c in ks), f"rc={r.returncode}\n{calls}\n{r.stderr[-600:]}")
    check("light:keys 沒對到(rc3)不擋,講明全套由 CI 跑", "全套由 CI 跑" in r.stderr, r.stderr[-400:])
    check("light:推 main 不印「推功能分支:」降級那行(計劃 S6)", "推功能分支:" not in r.stderr, r.stderr[-400:])
    check("light:改到的東西自主迴圈測試沒提到 → 它只跑讀真 CLAUDE.md 那條(2026-09-18 實測 light 108 秒裡 67 秒是它)", alog.read_text().strip() == "-k real_claude_md", alog.read_text())
    af = d / "scripts" / "test_autonomous_loop.py"; _af0 = af.read_text()
    af.write_text(_af0.replace("other_mod", "other_mod 與 main"))
    r2, _c2 = push(base, g("rev-parse", "HEAD"))
    af.write_text(_af0)
    check("light:改到的檔名(main)有出現在自主迴圈測試裡 → 整支跑(不帶 -k)", r2.returncode == 0 and alog.read_text().strip() == "", repr(alog.read_text()))
    r, calls = push(base, g("rev-parse", "HEAD"), FAKE_KEYS_RC="1")
    check("light:keys 那趟有紅(rc1)→ 擋(r1 合約席:這條路要有測試走到)", r.returncode == 1 and any("--suite keys" in c for c in calls) and "有測試沒過" in r.stderr, f"rc={r.returncode}\n{r.stderr[-400:]}")


def t_prepush_code_runs_full_suite():
    """推送前掛鉤真跑:範圍裡夾了測試檔(既非文件也非程式)→ light_ok 假 → 全套(r1 資安席);一般程式改動照跑全套;片數給非數字、暫存目錄
    建不出來各照規則走。從 t_prepush_docs_and_light_run_subset 拆出(原本一支推七次,雲端常要 210–330 秒,2026-12-26 超過上限 360 秒)。"""
    (d, kg, push, g, alog), mp, hm, _base = _ppds_light("prepush-full")
    # 夾一支測試檔:小改動閘照過(擴散只算程式檔)、但 pitfalls light_ok 假 → 全套
    base = g("rev-parse", "HEAD")
    mp.write_text("x = 1\ny = 2\nz = 3\n"); tx = d / "tests" / "test_x.py"; tx.write_text(tx.read_text() + "\n# 一行\n"); _sg_commit(d, "code + test file")
    r, calls = push(base, g("rev-parse", "HEAD"))
    check("light 但夾了測試檔(既非文件也非程式)→ 不少跑,執行器不帶 --suite(r1 資安席)", r.returncode == 0 and calls and all("--suite" not in c for c in calls), f"rc={r.returncode}\n{calls}\n{r.stderr[-500:]}")
    # 一般程式改動:計劃收案(沒有風險低留痕可套)、檔有家 → 一路放行到測試段,執行器不帶 --suite(全套)
    run(kg, "set", "Projects/甲_計劃", "status", "done", expect_rc=0)
    hm.write_text(hm.read_text(encoding="utf-8").replace("  - app/main.py\n", "  - app/main.py\n  - scripts/other.py\n"), encoding="utf-8")
    _sg_commit(d, "close plan"); base = g("rev-parse", "HEAD")
    (d / "scripts" / "other.py").write_text("z = 3\n"); _sg_commit(d, "plain code")
    r, calls = push(base, g("rev-parse", "HEAD"))
    check("一般程式改動:放行、執行器不帶 --suite(全套)", r.returncode == 0 and len(calls) == 2 and all("--suite" not in c for c in calls), f"rc={r.returncode}\n{calls}\n{r.stderr[-500:]}")
    check("一般程式改動:自主迴圈整支跑", alog.read_text().strip() == "", repr(alog.read_text()))
    r, calls = push(base, g("rev-parse", "HEAD"), LUMOS_TEST_SHARDS="abc")
    check("片數給非數字 → 串行一片、不是零片回綠(r2 邊界席 blocker)", r.returncode == 0 and len(calls) == 1 and "--shard" not in calls[0], f"rc={r.returncode}\n{calls}")
    r, calls = push(base, g("rev-parse", "HEAD"), TMPDIR=str(d / "no-such-dir"))
    check("暫存目錄建不出來 → 擋、講明(r2 邊界席:不擋會變根目錄路徑、log 全空)", r.returncode == 1 and "暫存目錄" in r.stderr and not calls, f"rc={r.returncode}\n{r.stderr[-300:]}")


def t_prepush_and_ci_wired_for_docs_suite():
    """接線守衛:掛鉤與 CI 都真的接了純文件子集(掛鉤還接了 light 的 keys 那趟),而且 CI 判不出來時退全套(保守方向)。"""
    root = Path(__file__).resolve().parent.parent
    hook = (root / "scripts" / "hooks" / "pre-push").read_text(encoding="utf-8")
    ci = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    check("掛鉤:讀 pitfalls 的 suite 與 light_ok、push-check 的 light、跑 --suite docs / --suite keys", all(x in hook for x in ('"suite": *"docs"', '"light_ok": *true', "改動風險分級:light", "--suite docs", "--suite keys --keys")), "")
    check("掛鉤:push-check 輸出用 tee 即時印(r1 併發席)、暫存目錄掛在 trap 上清、片數要正整數", "| tee \"$_sg_out\"" in hook and 'PIPESTATUS[0]' in hook and 'rm -rf "$_PP_TMP"' in hook and '=~ ^[0-9]+$' in hook, "")
    check("掛鉤:執行器不認得 --suite 就退全套(讀檔探旗標)", "'\"--suite\"'" in hook, "")
    check("自主迴圈測試:純文件推送兩邊都只跑讀真 CLAUDE.md 那條(-k real_claude_md),其餘整支", "_AUTOLOOP_ARGS=(-k real_claude_md)" in hook and 'extra="-k real_claude_md"' in ci and "test_autonomous_loop.py $extra" in ci, "")
    check("推送前兩組子集真的同時跑(背景起、分別 wait)", "( run_group s " in hook and "( run_group k " in hook and 'wait "$_kpid"' in hook, "")
    check("自主迴圈要不要整支跑:掛鉤只讀 pitfalls 的 autoloop_full,不自己在 bash 比對關鍵字(r1 架構席)", '"autoloop_full": *true' in hook and "grep -qw" not in hook, "")
    check("執行器的關鍵字子集用 lumos 那支整字比對(只有一份定義)", "_load_lumos_inproc()._keys_mentioned" in _suite_text(), "")
    check("碰到圖譜筆記:掛鉤與 CI 都加 --graph;掛鉤先探執行器認不認得", '"suite_graph": *true' in hook and "_suite_args+=(--graph)" in hook and "'\"--graph\"'" in hook and 'extra="$extra --graph"' in ci, "")
    import subprocess as _sp
    _r = _sp.run([sys.executable, str(root / "scripts" / "test_autonomous_loop.py"), "-k", "real_claude_md"], capture_output=True, text=True)
    check("那條 -k 真的選得到東西(改名就紅,不會變成零支回綠)", _r.returncode == 0 and "Ran 1 test" in _r.stderr, _r.stderr[-200:])
    check("CI:push 事件用 before..sha 問 lumos,docs 才帶 --suite docs,其餘全套;起點寫法跟同檔既有步驟一致(^{commit})", all(x in ci for x in ("pitfalls --diff \"$BEFORE..$SHA\"", "--suite docs", "[ \"$suite\" = docs ] || suite=full", "0000000000000000000000000000000000000000", 'git cat-file -e "$BEFORE^{commit}"')), "")


# ── 筆記形狀擋(Projects/筆記形狀擋_計劃,2026-09-27)──────────────────────────────────────────
_NS_HOOK_LINE = 'lumos" note-shape --staged'


def _ns_repo(cfg=None, golive=True):
    """筆記形狀擋的測試專案:每支檔有家那個骨架 + 一支含上線標記的提交前掛鉤(當上線點)+ 一支程式檔。"""
    root = _nh_repo(cfg)
    _nh_file(root, "src/a.py", "\n".join(f"x{i} = {i}" for i in range(1, 21)) + "\n")
    _nh_file(root, "README.md", "# r\n")
    if golive:
        _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n# " + _NS_HOOK_LINE + "\n")
    _nh_node(root, "A", about=["src/a.py"], body="實作在 `src/a.py`。")
    _nh_commit(root, "init")
    return root


def _ns(root, *args, env=None):
    import subprocess as sp, os as _os
    e = dict(_os.environ)
    e.pop("LUMOS_SKIP_NOTE_SHAPE", None)
    if env:
        e.update(env)
    r = sp.run([sys.executable, GRAPHCTL, "note-shape", *(args or ("--staged",)), "--repo", str(root)],
               capture_output=True, timeout=150, text=True, env=e)
    return r.returncode, r.stdout + r.stderr


def _ns_note(root, body="", summary="KEY:x", name="A", extra=""):
    return _nh_node(root, name, about=["src/a.py"] if name == "A" else (), body="實作在 `src/a.py`。\n" + body,
                    summary=summary, extra=extra)


def _ns_stage(root):
    _nh_git(root, "add", "-A")


def _ns_reset(root):
    _nh_git(root, "reset", "-q", "--hard", "HEAD")
    _nh_git(root, "clean", "-qfd")


def _ns_gov(root):
    # 版控帳與本機帳合起來、依時間排序(hinted 等例行觀察寫本機帳,治理帳例行紀錄分流_計劃)
    return _gov_events_all(Path(root) / "docs")


def t_notelines_parse_hunks():
    """[S28][S29] 統一的區塊讀法照 @@ 計數走(Projects/舊行尾追加不算新寫_計劃〈做法〉1):內容行 `++ x`/`-- y` 照內容讀、
    同檔後面的新行照收;兩個檔的 diff 第二個檔的檔頭不被讀成內容;上下文行計入行號、把區塊切成改動段;
    `\\ No newline` 不吃計數。原本 `startswith("+++ ")` 判檔頭,`++ x` 之後同檔新行全漏查(設計審 r1 三席實測)。"""
    print("t_notelines_parse_hunks")
    m = _load_lumos_inproc()
    raw = (b"diff --git a/n.md b/n.md\n--- a/n.md\n+++ b/n.md\n@@ -5,0 +6,2 @@\n+++ x\n+DEP:bad\n"
           b"@@ -9 +11 @@ h\n--- y\n+z\n"
           b"diff --git a/m.md b/m.md\n--- a/m.md\n+++ b/m.md\n@@ -2,3 +2,3 @@\n-old\n mid1\n mid2\n+new\n"
           b"@@ -7 +7,2 @@\n-end\n\\ No newline at end of file\n+end\n+tail\n")
    got = m._notelines_parse_added(raw)
    check("①內容行 ++ x 照內容讀、後面那行照收", got.get("n.md") == [(6, "++ x"), (7, "DEP:bad"), (11, "z")], got)
    check("②上下文行計入行號、第二個檔的檔頭沒被讀成內容、No newline 不吃計數",
          got.get("m.md") == [(4, "new"), (7, "end"), (8, "tail")], got)
    segs = {f["b"]: f["segs"] for f in m._notelines_parse_hunks(raw)}
    check("③被刪的內容行 -- y 照內容讀", segs.get("n.md", [None, None])[1] == (9, ["-- y"], 11, ["z"]), segs.get("n.md"))
    check("④上下文行把區塊切成兩段", segs.get("m.md", [])[:2] == [(2, ["old"], 2, []), (5, [], 4, ["new"])], segs.get("m.md"))
    check("⑤沒有逗號的標頭計數是 1", segs.get("m.md", [None, None, None])[2] == (7, ["end"], 7, ["end", "tail"]), segs.get("m.md"))
    # 端到端:提交前那份,`++ x` 之後的違規行照擋
    root = _ns_repo()
    _ns_note(root, body="++ x\n新寫 `src/a.py:5` 那一行")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑥提交前:內容行 ++ x 後面的程式行號引用照擋", rc == 1 and "src/a.py:5" in out, out[-500:])


def t_notelines_parse_git_config():
    """[S30] 本機設了 diff.interHunkContext 或 diff.algorithm,_ns_diff 的輸出跟沒設時一樣(釘 --inter-hunk-context=0
    與 --diff-algorithm=myers);原本 interHunkContext 讓 -U0 夾進上下文行,舊讀法把新行行號算錯(設計審 r1 邊界席,編排者重現)。"""
    print("t_notelines_parse_git_config")
    import subprocess as sp
    import tempfile
    m = _load_lumos_inproc()
    d = Path(tempfile.mkdtemp(prefix="nlcfg-"))

    def g(*a):
        return sp.run(["git", "-C", str(d), *a], capture_output=True, text=True, check=False)
    g("init", "-q")
    g("config", "user.email", "a@b")
    g("config", "user.name", "a")
    (d / "n.md").write_text("h\nDEP:舊句 scripts/x.py\nmid1\nmid2\nz\n", encoding="utf-8")
    c_old = "#include <stdio.h>\n\nvoid f1()\n{\n    a();\n}\n\nint f2()\n{\n    b();\n}\n"
    (d / "c.txt").write_text(c_old, encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "1")
    (d / "n.md").write_text("h\nmid1\nmid2\nDEP:舊句 scripts/x.py 新增\nz\n", encoding="utf-8")
    (d / "c.txt").write_text("#include <stdio.h>\n\nint f2()\n{\n    b();\n}\n\nvoid f1()\n{\n    a();\n}\n", encoding="utf-8")
    g("config", "diff.interHunkContext", "3")
    raw = m._ns_diff(d, "--", "n.md")
    check("①設了 interHunkContext,_ns_diff 輸出沒有上下文行", raw is not None and not any(
        x.startswith(b" ") for x in raw.split(b"\n")), raw)
    check("②新行行號照實際位置(第 4 行)", m._notelines_parse_added(raw or b"").get("n.md") == [(4, "DEP:舊句 scripts/x.py 新增")],
          m._notelines_parse_added(raw or b""))
    g("config", "--unset", "diff.interHunkContext")
    g("config", "diff.algorithm", "histogram")
    want = g("diff", "-U0", "-M", "--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/",
             "--diff-algorithm=myers", "--", "c.txt").stdout.encode()
    alt = g("diff", "-U0", "--src-prefix=a/", "--dst-prefix=b/", "--", "c.txt").stdout.encode()
    check("③前提:這組輸入 histogram 跟 myers 切法不同", want != alt, "")
    check("④設了 diff.algorithm=histogram,_ns_diff 仍照 myers 切", m._ns_diff(d, "--", "c.txt") == want, m._ns_diff(d, "--", "c.txt"))


# ── 舊行尾補括號不算新寫(Projects/舊行尾追加不算新寫_計劃)────────────────────────────────────────────
_TAIL_OLD = "DEP:付款走舊閘道 `src/b.txt` 還沒換掉"
_TAIL_FIX = "(更正:2026-10-02 已換成新閘道,見 Systems/Pay [來源:人工])"
_TAIL_FIX_NOSRC = "(更正:2026-10-02 已換成新閘道,見 Systems/Pay)"
_TAIL_OLD_REF = "DEP:付款走舊閘道 `src/a.py:3` 還沒換掉"     # 帶一個行號引用:補帶來源的括號後,整行只剩舊行就有的那個引用可扣


def _tail_repo(summary=_TAIL_OLD, body=""):
    """補括號測試的專案:上線點之後提交一篇摘要有舊行的筆記(直接 git commit,不經掛鉤),當起點版本。"""
    root = _ns_repo()
    _ns_note(root, body=body, summary=summary)
    _nh_commit(root, "old line")
    return root


def _tail_try(root, summary="KEY:x", body="", name="A", extra=""):
    """補括號測試:寫一版、暫存、跑提交前那份 → (rc, 輸出),再還原工作目錄。"""
    _ns_note(root, summary=summary, body=body, name=name, extra=extra)
    _ns_stage(root)
    rc, out = _ns(root)
    _ns_reset(root)
    return rc, out


def t_ns_append_line_rules():
    """[S47] 整行層級的規則一律不扣(代碼審 r2 通才席、正確性席;r3 六席):舊 SEE 行本來就夾句子、舊表格列本來就有不評估的
    條件標記、舊回頭條件行本來就格式不合,句尾補的括號後照報;前置斷言(代碼審 r3 通才席、合約圖譜席):同一篇舊行另帶一個
    行號引用時,那個引用照片段扣掉——證明配對真的成立、只是整行規則不扣。"""
    print("t_ns_append_line_rules")
    see = "SEE:[[Systems/Pay]] 付款說明在這裡 `src/a.py:3`"
    root = _tail_repo(summary=see)
    rc, out = _tail_try(root, summary=see + "(現況:線上已全量切換新閘道 [來源:人工])")
    check("①前提:舊行就有的行號引用被扣(配對成立)", "程式行號引用" not in out, out[-500:])
    check("①舊 SEE 行夾句子、補括號:SEE 只放連結照報", rc == 1 and "SEE 只放連結" in out, out[-500:])
    row = "| 付款 | 舊閘道還在用 `src/a.py:3` [when-file:src/x.py] |"
    root2 = _tail_repo(body=row)
    rc, out = _tail_try(root2, body=row + "(另見 [when-file:src/y.py])")
    check("②前提:配對成立(行號引用被扣)", "程式行號引用" not in out, out[-500:])
    check("②舊表格列已有不評估的條件標記、補括號:照報", rc == 1 and "條件寫在不評估的地方" in out, out[-500:])
    rev = "REVISIT:下次再看 `src/a.py:3` 那一段"
    root3 = _tail_repo(body=rev)
    rc, out = _tail_try(root3, body=rev + "(更正:2026-10-03 改看別處)")
    check("③前提:配對成立(行號引用被扣)", "程式行號引用" not in out, out[-500:])
    check("③舊回頭條件行格式不合、補括號:照報(要修整行)", rc == 1 and "回頭條件格式不合" in out, out[-500:])


def t_ns_append_old_line():
    """[S1][S16][S17] 起點版本裡帶行號引用的舊行只在句尾補一段帶 [來源:…] 的括號:配上、扣掉舊行就有的引用、不擋;
    同一句改一個字(配不上)時那個引用照報——前置斷言,證明探針有效(代碼審 r2 合約圖譜席:原本靠「沒寫來源」探,那條永遠不扣、
    配不配都一樣報,測試變假綠);括號沒帶來源照整行擋並提示;表格列補的括號裡寫了條件標記照報;補更正的 RULE 行前綴提醒照出。"""
    print("t_ns_append_old_line")
    root = _tail_repo(summary=_TAIL_OLD_REF)
    rc, out = _tail_try(root, summary=_TAIL_OLD_REF.replace("付款", "付錢") + _TAIL_FIX)
    check("①a 前提:改一個字配不上時,舊行就有的行號引用照報(探針有效)", rc == 1 and "a.py:3" in out, out[-500:])
    rc, out = _tail_try(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    check("①舊行只補帶來源的括號:配上、扣掉舊行就有的引用、不擋", rc == 0, out[-500:])
    rootb = _tail_repo()
    rc, out = _tail_try(rootb, summary=_TAIL_OLD + _TAIL_FIX_NOSRC)
    check("①b 括號沒帶 [來源:…]:沒寫來源照整行擋,提示括號要帶來源(Enzo 2026-10-03 裁)", rc == 1 and "現況描述沒寫來源" in out
          and "括號裡帶 [來源:…]" in out, out[-600:])
    # 回頭條件只解析行首的標記,句子後面補的條件標記本來就不評估;補括號會新多出的回頭條件違規只有表格列裡的條件標記
    row = "| 付款 | 舊閘道還在用 |"
    root2 = _tail_repo(body=row)
    rc, out = _tail_try(root2, body=row + "(另見 [when-file:src/x.py])")
    check("③S16:表格列補的括號裡寫了條件標記照報", rc == 1 and "條件寫在不評估的地方" in out, out[-600:])
    rule = "RULE:付款一律走新閘道,不准直連舊閘道"
    root3 = _tail_repo(summary=rule)
    _rc, out = _tail_try(root3, summary=rule + "(更正:2026-10-02 補了理由)")
    check("④S17:補更正的 RULE 行前綴提醒照出", "RULE" in out and ("提醒" in out or "格子" in out), out[-600:])

def t_ns_append_negation():
    """[S2][S3][S4] 否定提醒只看補上的括號:舊句的「還沒」不再提醒;括號裡的「尚未」出一條、片段來自括號;
    RETIRE-IF 開頭照今天不提醒。"""
    print("t_ns_append_negation")
    root = _tail_repo(body="付款這段還沒換掉,先照舊走。")
    _ns_note(root, body="付款這段還沒換掉,先照舊走。(更正:已換成新閘道)")
    _ns_stage(root)
    _rc, out = _ns(root)
    check("①舊句的還沒不再提醒", "還沒有/尚未" not in out, out[-600:])
    _ns_note(root, body="付款這段還沒換掉,先照舊走。(更正:新閘道尚未上線)")
    _ns_stage(root)
    _rc, out = _ns(root)
    check("②括號裡的尚未出一條、片段來自括號", "還沒有/尚未" in out and "新閘道尚未上線" in out and out.count("A.md:") == 1, out[-600:])
    root2 = _tail_repo(body="RETIRE-IF: 還沒有人用就撤掉")
    _ns_note(root2, body="RETIRE-IF: 還沒有人用就撤掉(更正:補日期)")
    _ns_stage(root2)
    _rc, out = _ns(root2)
    check("③RETIRE-IF 開頭照今天不提醒", "還沒有/尚未" not in out, out[-600:])


def t_ns_append_refs():
    """[S5] 括號裡新出現的程式行號引用照擋、只報那一個;括號裡重複舊行已有的同一個引用不多報。"""
    print("t_ns_append_refs")
    old = "DEP:付款走舊閘道 `src/a.py:3` 還沒換掉"
    root = _tail_repo(summary=old)
    _ns_note(root, summary=old + "(更正:改看 `src/a.py:5` [來源:人工])")
    _ns_stage(root)
    rc, out = _ns(root)
    check("①括號裡新的行號引用照擋、只報那一個", rc == 1 and "src/a.py:5" in out and "src/a.py:3" not in out
          and "現況描述沒寫來源" not in out, out[-600:])
    _ns_note(root, summary=old + "(更正:仍是 `src/a.py:3` [來源:人工])")
    _ns_stage(root)
    rc, out = _ns(root)
    check("②括號裡重複舊行已有的同一個引用:不多報", rc == 0, out[-600:])


def t_ns_append_bypass():
    """[S6][S7][S8] 舊行還在另寫「舊句加括號」、刪舊行在別的改動段寫、改過的舊行正上方插「舊句加括號」:都整行查——
    舊行就有的行號引用照報;前置斷言:同一個專案正常補括號時那個引用被扣掉(不擋)。"""
    print("t_ns_append_bypass")
    root = _tail_repo(summary=_TAIL_OLD_REF)
    rc, out = _tail_try(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    check("①前提:同一個專案正常補括號時不擋", rc == 0, out[-500:])
    rc, out = _tail_try(root, summary=_TAIL_OLD_REF + "\nKEY:x\n" + _TAIL_OLD_REF + _TAIL_FIX)
    check("②S6:舊行還在、另一處新寫舊句加括號:照整行查", rc == 1 and "a.py:3" in out, out[-600:])
    rc, out = _tail_try(root, summary="KEY:x\nKEY:y\nKEY:z\n" + _TAIL_OLD_REF + _TAIL_FIX)
    check("③S7:刪舊行、在別的改動段寫舊句加括號:照整行查", rc == 1 and "a.py:3" in out, out[-600:])
    rc, out = _tail_try(root, summary=_TAIL_OLD_REF + "(更正:使用 Redis 逾時 30 秒 [來源:人工])\n" + _TAIL_OLD_REF + " [來源:部署]")
    check("④S8:改過的舊行正上方插舊句加括號:整行查", rc == 1 and "a.py:3" in out, out[-600:])

def t_ns_append_edits():
    """[S9] 舊行中間插字、改一個字、改前綴、縮排變了:照整行查(舊行就有的行號引用照報);前置斷言:正常補括號不擋。"""
    print("t_ns_append_edits")
    root = _tail_repo(summary=_TAIL_OLD_REF)
    rc, out = _tail_try(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    check("①前提:正常補括號不擋", rc == 0, out[-500:])
    for label, new in (("中間插字", "DEP:付款走舊的閘道 `src/a.py:3` 還沒換掉" + _TAIL_FIX),
                       ("改一個字", "DEP:付款走舊閘道 `src/a.py:3` 還沒換好" + _TAIL_FIX),
                       ("改前綴", "FACT:付款走舊閘道 `src/a.py:3` 還沒換掉" + _TAIL_FIX),
                       ("縮排變了", "  " + _TAIL_OLD_REF + _TAIL_FIX)):
        rc, out = _tail_try(root, summary=new)
        check(f"{label}:照整行查", rc == 1 and "a.py:3" in out, out[-600:])

def t_ns_append_limits():
    """[S10](正文行,靠行號引用分配上沒配上)舊行 7 個字不配、8 個字照配;括號 301 字不配、300 字照配;括號外夾字不配;新行超過 2000 字不配;
    兩個括號群緊接、半形全形混用照配;括號裡行內程式碼有單邊括號不配。"""
    print("t_ns_append_limits")
    m = _load_lumos_inproc()
    g = m._ns_paren_groups_only
    check("①括號群判定", g("(a)") and g("(a) （b）") and g("(a)(b)") and g("(a）") and g("((巢)狀)")
          and not g("(a) b (c)") and not g("x(a)") and not g("(a") and not g("a)") and not g(""), "")
    ref = "說明 `src/a.py:3` 這一段的舊句子"
    cases = [
        ("舊行 7 個字", "a.py:13", "(更正)", False),
        ("舊行 8 個字", "a.py:3 一", "(更正)", True),
        ("括號 300 字", ref, "(" + "字" * 298 + ")", True),
        ("括號 301 字", ref, "(" + "字" * 299 + ")", False),
        ("括號外夾字", ref, "(更正) 逾時改 30 秒(見 X)", False),
        ("新行超過 2000 字", ref + "x" * 1990, "(更正)", False),
        ("兩群緊接", ref, "(更正)(見 X)", True),
        ("半形配全形", ref, " (更正:見 X）", True),
        ("行內程式碼單邊括號", ref, "(更正:見 `f(`)", False),
    ]
    for label, old, tail, want in cases:
        root = _tail_repo(summary="KEY:x", body=old)
        _ns_note(root, summary="KEY:x", body=old + tail)
        _ns_stage(root)
        rc, out = _ns(root)
        check(f"{label}:{'照配' if want else '照整行查'}", (rc == 0) == want, out[-400:])


def _tail_head(root):
    return _nh_git(root, "rev-parse", "HEAD").stdout.strip()


def _tail_relaxed(root):
    return [e for e in _ns_gov(root) if e.get("gate") == "note-shape" and e.get("kind") == "relaxed"]


def t_ns_append_context():
    """[S12] 舊行在起點版本是別的區塊、在圍欄裡、或重建標記兩個版本不同:照整行查(舊行就有的行號引用照報);
    每種情境都先證明同一個專案正常補括號不擋。"""
    print("t_ns_append_context")
    root = _tail_repo(summary="KEY:x", body=_TAIL_OLD_REF)
    rc, out = _tail_try(root, summary="KEY:x", body=_TAIL_OLD_REF + _TAIL_FIX)
    check("①a 前提:正文裡的舊行在正文補括號不擋", rc == 0, out[-500:])
    rc, out = _tail_try(root, summary=_TAIL_OLD_REF + _TAIL_FIX, body="")
    check("①舊行原本在正文、補括號後搬到摘要:照整行查", rc == 1 and "a.py:3" in out, out[-500:])
    ref = "說明 `src/a.py:5` 那一行"
    root = _tail_repo(summary="KEY:x", body="```\n" + ref + "\n```")
    rc, out = _tail_try(root, summary="KEY:x", body="<!-- a -->\n" + ref + _TAIL_FIX + "\n<!-- b -->")
    check("②舊行原本在圍欄裡、新行在圍欄外:照整行查", rc == 1 and "a.py:5" in out, out[-500:])
    root = _tail_repo(summary=_TAIL_OLD_REF)
    rc0, out0 = _tail_try(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX, extra="regen: true")
    m = _load_lumos_inproc()
    p = root / "docs" / "kg-knowledge" / "Systems" / "A.md"
    check("③前提:這樣寫算重建標記;沒改重建標記時不擋", m._ns_is_regen(p.read_text(encoding="utf-8")) and rc0 == 0, out0[-300:])
    _ns_stage(root)
    rc, out = _ns(root)
    check("④重建標記兩個版本不同:照整行查", rc == 1 and "a.py:3" in out, out[-500:])

def t_ns_append_rename_binary():
    """[S13] 那篇改名、或同一次改動裡有二進位檔與純改名的檔:照整行查(舊行就有的行號引用照報)、不出錯。"""
    print("t_ns_append_rename_binary")
    root = _tail_repo(summary=_TAIL_OLD_REF)
    _nh_file(root, "docs/kg-knowledge/Systems/pic.bin", "x")
    (root / "docs" / "kg-knowledge" / "Systems" / "pic.bin").write_bytes(b"\x00\x01\x02")
    _nh_file(root, "docs/kg-knowledge/Systems/Same.md", "---\ntype: system\n---\n# Same\n純改名\n")
    _nh_commit(root, "bin and same")
    src = root / "docs" / "kg-knowledge" / "Systems" / "A.md"
    txt = src.read_text(encoding="utf-8").replace(_TAIL_OLD_REF, _TAIL_OLD_REF + _TAIL_FIX)
    src.unlink()
    (root / "docs" / "kg-knowledge" / "Systems" / "A2.md").write_text(txt, encoding="utf-8")
    (root / "docs" / "kg-knowledge" / "Systems" / "pic.bin").write_bytes(b"\x00\x09\x02\x07")
    _nh_git(root, "mv", "docs/kg-knowledge/Systems/Same.md", "docs/kg-knowledge/Systems/Same2.md")
    _ns_stage(root)
    rc, out = _ns(root)
    check("改名的篇照整行查、二進位與純改名不出錯", rc == 1 and "a.py:3" in out and "Traceback" not in out, out[-600:])

def t_ns_append_base_read():
    """[S14][S15] 起點那一行對不上、起點版本大於上限、不是 UTF-8:只有那一篇照整行查,同一次的其他篇照配;NFD 檔名照配。
    探針是舊行就有的行號引用、補的括號帶來源(代碼審 r2:原本用沒帶來源的括號,那條永遠照報、配不配都一樣)。"""
    print("t_ns_append_base_read")
    m = _load_lumos_inproc()
    root = _tail_repo(summary=_TAIL_OLD_REF)
    _ns_note(root, name="B", summary=_TAIL_OLD_REF)
    big = root / "docs" / "kg-knowledge" / "Systems" / "Big.md"
    big.write_text("---\ntype: system\nsummary: |-\n  " + _TAIL_OLD_REF + "\n---\n# Big\n" + "長" * 180000 + "\n", encoding="utf-8")
    bad = root / "docs" / "kg-knowledge" / "Systems" / "Bad.md"
    bad.write_bytes(b"---\ntype: system\nsummary: |-\n  " + _TAIL_OLD_REF.encode() + b"\n---\n# Bad\n\xff\n")
    _nh_commit(root, "more")
    check("①前提:Big 大於上限", big.stat().st_size > m._NS_APPEND_BASE_MAX_BYTES, big.stat().st_size)
    for p_ in (big,):
        p_.write_text(p_.read_text(encoding="utf-8").replace(_TAIL_OLD_REF, _TAIL_OLD_REF + _TAIL_FIX), encoding="utf-8")
    bad.write_bytes(b"---\ntype: system\nsummary: |-\n  " + (_TAIL_OLD_REF + _TAIL_FIX).encode() + b"\n---\n# Bad\nok\n")
    _ns_note(root, name="B", summary=_TAIL_OLD_REF + _TAIL_FIX)
    _ns_stage(root)
    rc, out = _ns(root)
    check("②大於上限與不是 UTF-8 的篇照整行查(舊行就有的行號引用照報)", rc == 1 and "Big.md:" in out and "Bad.md:" in out and "a.py:3" in out, out[-800:])
    check("③同一次的其他篇照配(B 不列)", "B.md" not in out, out[-800:])
    # 起點那一行對不上:造一份 diff,被刪的行跟起點版本那行不同
    # diff 裡被刪的行改成「舊句+第一段括號」:新行仍以它開頭、只多第二段括號,只有核對起點那一行才擋得下
    _ns_reset(root)
    head = _tail_head(root)
    _ns_note(root, name="B", summary=_TAIL_OLD_REF + "(甲)(乙)")
    _ns_stage(root)
    real = m._ns_diff
    try:
        m._ns_diff = lambda *a: real(*a).replace(("-  " + _TAIL_OLD_REF + "\n").encode(), ("-  " + _TAIL_OLD_REF + "(甲)\n").encode(), 1)
        t, err = m._notelines_append_pairs(root, True, head, "index", "docs/kg-knowledge")
    finally:
        m._ns_diff = real
    check("④起點那一行跟被刪的行對不上:不配", err is None and not t, (t, err))
    t, err = m._notelines_append_pairs(root, True, head, "index", "docs/kg-knowledge")
    check("⑤對照:沒動 diff 時照配", err is None and any(v for v in t.values()), (t, err))
    # NFD 檔名
    root = _ns_repo()
    nfd = unicodedata.normalize("NFD", "Café")
    _ns_note(root, name=nfd, summary=_TAIL_OLD_REF)
    _nh_commit(root, "nfd")
    _ns_note(root, name=nfd, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑥NFD 檔名只補括號:照配、不擋", rc == 0, out[-500:])


def t_ns_append_eol():
    """[S11] CRLF 的舊行、檔尾沒有換行的最後一行,只在句尾補括號照配(舊行就有的行號引用被扣);前置斷言:改一個字時照報。"""
    print("t_ns_append_eol")
    root = _ns_repo()
    p = root / "docs" / "kg-knowledge" / "Systems" / "C.md"

    def crlf(line):
        return ("---\r\ntype: system\r\nsummary: |-\r\n  " + line + "\r\n---\r\n# C\r\n正文\r\n").encode()
    p.write_bytes(crlf(_TAIL_OLD_REF))
    _nh_commit(root, "crlf")
    p.write_bytes(crlf(_TAIL_OLD_REF.replace("付款", "付錢") + _TAIL_FIX))
    _ns_stage(root)
    rc0, out0 = _ns(root)
    p.write_bytes(crlf(_TAIL_OLD_REF + _TAIL_FIX))
    _ns_stage(root)
    rc, out = _ns(root)
    check("①CRLF:照配、不擋(前提:改一個字時照報)", rc0 == 1 and "a.py:3" in out0 and rc == 0, (out0[-300:], out[-300:]))
    _nh_commit(root, "crlf2")
    q = root / "docs" / "kg-knowledge" / "Systems" / "D.md"
    q.write_bytes(("---\ntype: system\n---\n# D\n" + _TAIL_OLD_REF).encode())
    _nh_commit(root, "noeol")
    q.write_bytes(("---\ntype: system\n---\n# D\n" + _TAIL_OLD_REF + _TAIL_FIX).encode())
    _ns_stage(root)
    rc, out = _ns(root)
    check("②檔尾沒有換行:照配、不擋", rc == 0, out[-500:])

def t_ns_append_ledger():
    """[S18][S19] 推送時有違規被減掉記一筆 relaxed、state done,帶條數、pairs、pairs_total,整行不超過 4 KB、被裁時帶
    pairs_truncated;提交前、doctor、跳過逃生口不記。"""
    print("t_ns_append_ledger")
    import json as _j
    root = _tail_repo(summary=_TAIL_OLD_REF)
    base = _tail_head(root)
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _ns_stage(root)
    rc, out = _ns(root)
    check("①提交前:不擋、不記 relaxed", rc == 0 and not _tail_relaxed(root), out[-400:])
    rc, out = _ns(root, env={"LUMOS_SKIP_NOTE_SHAPE": "1"})
    check("②跳過逃生口:不記 relaxed", not _tail_relaxed(root), out[-400:])
    _nh_commit(root, "fix")
    tip = _tail_head(root)
    rc, out = _ns(root, "--diff", f"{base}..{tip}")
    ev = _tail_relaxed(root)
    check("③推送:不擋、記一筆 relaxed", rc == 0 and len(ev) == 1, (out[-400:], ev))
    _ns(root, "--diff", f"{base}..{tip}", env={"LUMOS_SKIP_NOTE_SHAPE": "1"})
    _tail_remote(root)
    _load_lumos_inproc()._note_shape_doctor_lines(root, root / "docs" / "kg-knowledge")
    check("③b 推送時的跳過逃生口與 doctor 事後掃描:不另記 relaxed", len(_tail_relaxed(root)) == 1, _tail_relaxed(root))
    e = ev[-1] if ev else {}
    a_md = (root / "docs" / "kg-knowledge" / "Systems" / "A.md").read_text(encoding="utf-8").split("\n")
    ln = next(i for i, x in enumerate(a_md, 1) if _TAIL_FIX in x)
    check("④帶 state done、條數、pairs、pairs_total", e.get("state") == "done" and e.get("violations") == 1
          and e.get("pairs") == [["docs/kg-knowledge/Systems/A.md", ln]] and e.get("pairs_total") == 1
          and e.get("check") == "append-only" and e.get("head_sha") == tip, e)
    # 很多篇都補括號:帳要裁到 4 KB 內
    root = _ns_repo()
    names = [f"一篇名稱很長的筆記拿來把帳撐過四千位元組{k:03d}" for k in range(80)]
    for nm in names:
        _ns_note(root, name=nm, summary=_TAIL_OLD_REF)
    _nh_commit(root, "many")
    base = _tail_head(root)
    for nm in names:
        _ns_note(root, name=nm, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _nh_commit(root, "many fix")
    rc, out = _ns(root, "--diff", f"{base}..{_tail_head(root)}")
    ev = _tail_relaxed(root)
    e = ev[-1] if ev else {}
    line = (_j.dumps(e, ensure_ascii=False) + "\n").encode("utf-8")
    check("⑤很多篇:整行不超過 4 KB、帶 pairs_truncated、pairs_total 是 80", rc == 0 and len(line) <= 4096
          and e.get("pairs_truncated") is True and e.get("pairs_total") == 80, (len(line), {k: v for k, v in e.items() if k != "pairs"}))


def t_ns_append_wake():
    """[S20] 被放寬的行同時碰到新程式檔喚醒:照喚醒那一路報,而且不算進放寬帳的條數與 pairs。"""
    print("t_ns_append_wake")
    root = _ns_repo()
    old = "DEP:新工具在 `src/new.py:3` 還沒接上"
    _ns_note(root, summary=old)
    _nh_commit(root, "old")
    base = _tail_head(root)
    _ns_note(root, summary=old + _TAIL_FIX)
    _nh_file(root, "src/new.py", "a = 1\nb = 2\nc = 3\n")
    _nh_commit(root, "becomes code")
    rc, out = _ns(root, "--diff", f"{base}..{_tail_head(root)}")
    check("①照喚醒那一路報", rc == 1 and "新程式檔喚醒" in out and "new.py:3" in out, out[-600:])
    ev = _tail_relaxed(root)
    a_md = (root / "docs" / "kg-knowledge" / "Systems" / "A.md").read_text(encoding="utf-8").split("\n")
    ln = next(i for i, x in enumerate(a_md, 1) if _TAIL_FIX in x)
    check("②被喚醒的行不算進放寬帳(條數與 pairs)", not any(["docs/kg-knowledge/Systems/A.md", ln] in (e.get("pairs") or []) for e in ev)
          and not any(e.get("state") == "done" for e in ev), (ln, ev))


def _tail_remote(root):
    """給測試專案一個當主線的遠端(main 有 upstream)。"""
    import subprocess as sp, tempfile as _tf
    bare = Path(_tf.mkdtemp(prefix="tail-remote-"))
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    _nh_git(root, "branch", "-M", "main")
    _nh_git(root, "remote", "add", "origin", str(bare))
    _nh_git(root, "push", "-q", "-u", "origin", "main")
    return bare


def t_ns_append_push_range():
    """[S21][S22][S23][S38][S41] 推送範圍:範圍裡才寫的行再補括號整行查;起點版本裡的舊句只補括號照配(掛鉤與 CI 同一個
    起點);從空樹算全不配、不記失敗帳;推上去後改寫或刪括號整行查、後面再補一段照配、reset --soft 重提照配、amend 改寫提交前
    整行查;新分支首推掛鉤算法照配、40 個 0(CI 算法)整行查。"""
    print("t_ns_append_push_range")
    root = _tail_repo()
    base = _tail_head(root)
    _ns_note(root, name="B", summary="KEY:y")
    _nh_commit(root, "x")
    _ns_note(root, name="B", summary=_TAIL_OLD_REF)
    _nh_commit(root, "range wrote")
    mid = _tail_head(root)
    _ns_note(root, name="B", summary=_TAIL_OLD_REF + _TAIL_FIX)
    _nh_commit(root, "range append")
    rc0, out0 = _ns(root, "--diff", f"{mid}..{_tail_head(root)}")
    rc, out = _ns(root, "--diff", f"{base}..{_tail_head(root)}")
    check("①S21:範圍裡才寫、後面又補括號:整行查(前提:起點換成寫完那次時照配)", rc0 == 0 and rc == 1 and "B.md:" in out
          and "a.py:3" in out, (out0[-300:], out[-500:]))
    root = _tail_repo(summary=_TAIL_OLD_REF)
    base = _tail_head(root)
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _nh_commit(root, "append")
    rc1, out1 = _ns(root, "--diff", f"{base}..{_tail_head(root)}")
    check("②S22:起點版本裡的舊句只補括號:照配", rc1 == 0, out1[-500:])
    rc, out = _ns(root, "--diff", f"{_EMPTY_TREE_SHA_T}..{_tail_head(root)}")
    check("③S23:從空樹算:全不配、整行查(舊行就有的行號引用照報)、不記失敗帳", rc == 1 and "a.py:3" in out and not any(e.get("state") in ("git-failed", "error")
                                                         for e in _tail_relaxed(root)), out[-500:])
    # S38:推上去之後
    pushed = _tail_head(root)
    _ns_note(root, summary=_TAIL_OLD_REF + "(更正:改寫過的說法 [來源:人工])")  # 不以推上去那行開頭:配不上就整行查
    _nh_commit(root, "rewrite")
    rc, out = _ns(root, "--diff", f"{pushed}..{_tail_head(root)}")
    check("④S38:推上去後改寫括號:整行查", rc == 1 and "a.py:3" in out, out[-500:])
    _nh_git(root, "reset", "-q", "--hard", pushed)
    _ns_note(root, summary=_TAIL_OLD_REF + " [來源:人工]")
    _nh_commit(root, "drop tail")
    rc, out = _ns(root, "--diff", f"{pushed}..{_tail_head(root)}")
    check("⑤S38:推上去後另開提交刪括號:舊句當新寫、整行查", rc == 1 and "a.py:3" in out, out[-500:])
    _nh_git(root, "reset", "-q", "--hard", pushed)
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX + "(再補:見 X)")
    _nh_commit(root, "append more")
    rc, out = _ns(root, "--diff", f"{pushed}..{_tail_head(root)}")
    check("⑥S38:在原括號後面再補一段:照配", rc == 0, out[-500:])
    _nh_git(root, "reset", "-q", "--soft", base)
    _ns_note(root, summary=_TAIL_OLD_REF + "(更正:重提的說法 [來源:人工])")
    _nh_commit(root, "recommit")
    rc, out = _ns(root, "--diff", f"{base}..{_tail_head(root)}")
    check("⑦S38:reset --soft 回範圍起點重提:照配", rc == 0, out[-500:])
    _ns_note(root, summary=_TAIL_OLD_REF + "(更正:amend 想改的說法 [來源:人工])")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑧S38:amend 改寫括號(提交前起點已有舊括號):整行查", rc == 1 and "a.py:3" in out, out[-500:])
    # S41:新分支首推
    _ns_reset(root)
    root = _ns_repo()
    _tail_remote(root)
    _nh_git(root, "checkout", "-q", "-b", "feat-f")
    _ns_note(root, summary=_TAIL_OLD_REF)
    _nh_commit(root, "f old")
    _nh_git(root, "push", "-q", "origin", "feat-f")
    f_tip = _tail_head(root)
    _nh_git(root, "checkout", "-q", "-b", "feat-g")
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _nh_commit(root, "g append")
    g_tip = _tail_head(root)
    rc_h, out_h = _ns(root, "--diff", f"{f_tip}..{g_tip}")
    rc_c, out_c = _ns(root, "--diff", f"{'0' * 40}..{g_tip}")
    check("⑨S41:掛鉤算法(第一個不在遠端的提交的上一版)照配", rc_h == 0, out_h[-500:])
    check("⑩S41:40 個 0(CI 算法,從跟主線的分岔點)整行查——CI 只會更嚴", rc_c == 1 and "a.py:3" in out_c, out_c[-500:])


_EMPTY_TREE_SHA_T = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def t_ns_append_cumulative():
    """[S24] 同一行分兩個提交各補一段:合起來不超過上限,提交前與推送前都放行;超過時每個提交前各自放行、推送前整行查。"""
    print("t_ns_append_cumulative")
    for label, n1, n2, push_ok in (("合起來 200 字", 98, 98, True), ("合起來 350 字", 198, 148, False)):
        old = "DEP:付款走舊閘道 `src/a.py:3` 還沒換掉"
        root = _tail_repo(summary=old)
        base = _tail_head(root)
        t1 = "(" + "甲" * n1 + "[來源:人工])"
        t2 = "(" + "乙" * n2 + "[來源:人工])"
        _ns_note(root, summary=old + t1)
        _ns_stage(root)
        rc1, o1 = _ns(root)
        _nh_commit(root, "a1")
        _ns_note(root, summary=old + t1 + t2)
        _ns_stage(root)
        rc2, o2 = _ns(root)
        _nh_commit(root, "a2")
        rcp, op = _ns(root, "--diff", f"{base}..{_tail_head(root)}")
        check(f"{label}:兩個提交前都放行", rc1 == 0 and rc2 == 0, (o1[-300:], o2[-300:]))
        check(f"{label}:推送前{'放行' if push_ok else '整行查'}", (rcp == 0) == push_ok, op[-400:])


def t_ns_append_doctor():
    """[S25] 上線點之前就在的舊行在推送裡只在句尾補括號,doctor 事後掃描不唸;中間插字照唸。"""
    print("t_ns_append_doctor")
    m = _load_lumos_inproc()
    root = _ns_repo(golive=False)
    _ns_note(root, summary=_TAIL_OLD_REF)
    _nh_commit(root, "before golive")
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n# " + _NS_HOOK_LINE + "\n")
    _nh_commit(root, "golive")
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _nh_commit(root, "append")
    _tail_remote(root)
    vault = root / "docs" / "kg-knowledge"
    lines = m._note_shape_doctor_lines(root, vault)
    check("①只補括號:doctor 不唸", not any("卻違反筆記形狀擋" in x for x in lines), lines)
    _ns_note(root, summary="DEP:付款走舊的閘道 `src/a.py:3` 還沒換掉" + _TAIL_FIX)
    _nh_commit(root, "insert")
    _nh_git(root, "push", "-q", "origin", "main")
    lines = m._note_shape_doctor_lines(root, vault)
    check("②中間插字:doctor 照唸,訊息列出可能原因", any("卻違反筆記形狀擋" in x and "累積超過" in x for x in lines), lines)


def t_ns_append_failure():
    """[S26] 配對過程丟例外:第一層照今天整行判、不失敗,推送時記一筆 relaxed、state error、帶例外類別名;git 失敗記 git-failed。"""
    print("t_ns_append_failure")
    import io, contextlib
    m = _load_lumos_inproc()
    root = _tail_repo(summary=_TAIL_OLD_REF)
    base = _tail_head(root)
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _nh_commit(root, "append")
    tip = _tail_head(root)
    real_c = m._ns_append_candidates

    def boom(_raw):
        raise ValueError("x")
    buf = io.StringIO()
    try:
        m._ns_append_candidates = boom
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
            rc = m.cmd_note_shape(repo=str(root), diff_range=f"{base}..{tip}")
    finally:
        m._ns_append_candidates = real_c
    ev = _tail_relaxed(root)
    check("①例外:整行判(擋)、不失敗", rc == 1 and "a.py:3" in buf.getvalue(), buf.getvalue()[-400:])
    check("②記 relaxed、state error、帶類別名", any(e.get("state") == "error" and e.get("error") == "ValueError" for e in ev), ev)
    real_b = m._nodehome_cat_blobs_capped
    buf = io.StringIO()
    try:
        m._nodehome_cat_blobs_capped = lambda *a, **k: None
        with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
            rc = m.cmd_note_shape(repo=str(root), diff_range=f"{base}..{tip}")
    finally:
        m._nodehome_cat_blobs_capped = real_b
    ev = _tail_relaxed(root)
    check("③git 失敗:記 state git-failed", any(e.get("state") == "git-failed" for e in ev), (ev, buf.getvalue()[-300:]))


def t_ns_append_nfc_clash():
    """代碼審 r1 資安席、正確性席:NFC 與 NFD 兩種寫法的同名筆記並存時,配對表以 NFC 當鍵會讓一篇的舊行去扣另一篇的新違規;
    這種篇整組不配(偏嚴)。對照:只有一篇時照配。"""
    print("t_ns_append_nfc_clash")
    import subprocess as sp, unicodedata
    m = _load_lumos_inproc()
    root = _ns_repo()
    _nh_git(root, "config", "core.precomposeunicode", "false")
    nm = unicodedata.normalize("NFC", "Pé")
    _ns_note(root, name=nm, summary=_TAIL_OLD_REF)
    _nh_commit(root, "old")
    _ns_note(root, name=nm, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _ns_stage(root)
    rc0, out0 = _ns(root)
    check("①對照:只有一篇時只補括號照配、不擋", rc0 == 0, out0[-400:])
    # 另一篇 NFD 寫法的同名筆記,同一行號寫一句全新的違規
    src = (root / "docs" / "kg-knowledge" / "Systems" / f"{nm}.md").read_text(encoding="utf-8")
    bad = src.replace(_TAIL_OLD_REF + _TAIL_FIX, "DEP:全新的一句 `src/a.py:5` [來源:人工]")
    blob = sp.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=bad.encode(), capture_output=True, check=False).stdout.decode().strip()
    nfd = "docs/kg-knowledge/Systems/" + unicodedata.normalize("NFD", "Pé") + ".md"
    sp.run(["git", "-C", str(root), "-c", "core.precomposeunicode=false", "update-index", "--add", "--cacheinfo",
            f"100644,{blob},{nfd}"], capture_output=True, check=False)
    ls = sp.run(["git", "-C", str(root), "-c", "core.quotePath=false", "ls-files", "--stage"], capture_output=True, check=False).stdout
    check("②前提:兩種寫法的同名筆記都在暫存區", ls.count(b"P") >= 2 and nfd.encode() in ls, ls[-300:])
    t, err = m._notelines_append_pairs(root, True, _nh_git(root, "rev-parse", "HEAD").stdout.strip(), "index", "docs/kg-knowledge")
    check("③撞名的篇整組不配(不算失敗)", err is None and not t, (t, err))
    rc, out = _ns(root)
    check("④撞名時照整行查、擋", rc == 1, out[-400:])


def t_ns_append_caps():
    """[S43] 代碼審 r1 併發席、r2 通才席:候選篇數、候選對或要讀的位元組總和超過上限 → 這次全不配、回 "cap"(不算失敗);
    第一次查表時印一句提醒(清舊筆記的人照提示做仍被擋、才看得出原因);推送時記一筆 state capped 的放寬帳。"""
    print("t_ns_append_caps")
    import contextlib, io
    m = _load_lumos_inproc()
    root = _tail_repo(summary=_TAIL_OLD_REF)
    _ns_note(root, name="B", summary=_TAIL_OLD_REF)
    _nh_commit(root, "two")
    head = _tail_head(root)
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _ns_note(root, name="B", summary=_TAIL_OLD_REF + _TAIL_FIX)
    _ns_stage(root)
    t, err = m._notelines_append_pairs(root, True, head, "index", "docs/kg-knowledge")
    check("①前提:沒超過上限時兩篇都配", err is None and len(t) == 2, (t, err))
    for name, val in (("_NS_APPEND_MAX_FILES", 1), ("_NS_APPEND_MAX_PAIRS", 1), ("_NS_APPEND_MAX_TOTAL_BYTES", 10)):
        real = getattr(m, name)
        try:
            setattr(m, name, val)
            t, err = m._notelines_append_pairs(root, True, head, "index", "docs/kg-knowledge")
            pr = m._NotelinesPairs(root, True, head, "index", "docs/kg-knowledge")
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                pr.table()
                pr.table()
        finally:
            setattr(m, name, real)
        check(f"②{name} 超過:全不配、回 cap、不算失敗、提醒只印一次", err == "cap" and not t and pr.capped and not pr.failed
              and buf.getvalue().count("候選太多") == 1, (t, err, buf.getvalue()))
    gov = root / "docs" / ".governance-log.jsonl"
    before = len(_tail_relaxed(root))
    m._ns_relaxed_record(root, head, "tipsha", {"capped": True, "by_line": {}})
    ev = _tail_relaxed(root)[before:]
    check("③推送時候選超過上限:記一筆 state capped", gov.exists() and len(ev) == 1 and ev[0].get("state") == "capped"
          and ev[0].get("check") == "append-only", ev)


def t_ns_append_ledger_dedupe():
    """[S48] 放寬帳不去重(代碼審 r3 四席:只認路徑行號的去重會吞掉別條分支在同一行補的不同括號、被裁掉的列認不得、
    每次推送都讀帳):同一次推送範圍重疊時每條分支各記一筆、各帶自己的 head_sha;兩條分支在同一行補不同括號都記;
    沒有放寬時不讀治理帳。"""
    print("t_ns_append_ledger_dedupe")
    m = _load_lumos_inproc()
    root = _tail_repo(summary=_TAIL_OLD_REF)
    base = _tail_head(root)
    _nh_git(root, "checkout", "-q", "-b", "b1")
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _nh_commit(root, "b1 fix")
    t1 = _tail_head(root)
    _nh_git(root, "checkout", "-q", "-b", "b2", base)
    _ns_note(root, summary=_TAIL_OLD_REF + "(更正:另一條分支的說法 [來源:人工])")
    _nh_commit(root, "b2 fix")
    t2 = _tail_head(root)

    def done():
        return [e for e in _tail_relaxed(root) if e.get("state") == "done"]
    env = {"LUMOS_PUSH_ATTEMPT": "att-1"}
    _ns(root, "--diff", f"{base}..{t1}", env=env)
    _ns(root, "--diff", f"{base}..{t2}", env=env)
    ev = done()
    check("①同一次推送、兩條分支在同一行補不同括號:兩筆都記、各帶自己的 head_sha",
          len(ev) == 2 and {e.get("head_sha") for e in ev} == {t1, t2}, ev)
    _ns(root, "--diff", f"{base}..{t1}", env=env)
    check("②同一個範圍再跑一次:照記(寧可多記不少記,統計時照推送編號、路徑、行號去重)", len(done()) == 3, done())
    # 沒有放寬時不讀治理帳
    _ns_note(root, name="C", summary="KEY:不相干")
    _nh_commit(root, "plain")
    calls = [0]
    real = m._gov_tail_bytes

    def counted(*a, **k):
        calls[0] += 1
        return real(*a, **k)
    m._gov_tail_bytes = counted
    try:
        m._ns_relaxed_record(root, t2, _tail_head(root), {"count": 0, "rules": {}, "pairs": [], "error": None, "capped": False})
    finally:
        m._gov_tail_bytes = real
    check("③沒有放寬時不讀治理帳、不記", calls[0] == 0 and len(done()) == 3, (calls[0], done()))


def t_ns_nfc_clash_errs():
    """[S49] 代碼審 r2 資安席、邊界席:被檢查版本裡同一篇筆記的檔名有 NFC 與 NFD 兩種寫法並存、而且有新寫的行 →
    形狀擋與內容審都擋下說清楚(新行以 NFC 當鍵會把兩篇併成一篇、另一篇整篇漏查);只有一種寫法時不擋。"""
    print("t_ns_nfc_clash_errs")
    import unicodedata
    m = _load_lumos_inproc()
    nfc_name, nfd_name = "Systems/" + unicodedata.normalize("NFC", "café") + ".md", "Systems/" + unicodedata.normalize("NFD", "café") + ".md"
    v = "docs/kg-knowledge"
    nn = unicodedata.normalize("NFC", f"{v}/{nfd_name}")      # _nodehome_list 的「所有路徑」逐筆 NFC 化、不去重
    errs = m._ns_nfc_clash_errs([nn, nn, f"{v}/Systems/A.md"], v, [f"{v}/{nfd_name}"])
    check("①兩種寫法並存、有新行:擋並說清楚", len(errs) == 1 and "兩種 Unicode 寫法" in errs[0], errs)
    check("②兩種寫法並存、但這次沒新行:不擋", m._ns_nfc_clash_errs([nn, nn], v, [f"{v}/Systems/A.md"]) == [], "")
    check("③只有一種寫法:不擋", m._ns_nfc_clash_errs([nn, f"{v}/Systems/A.md"], v, [f"{v}/{nfc_name}"]) == [], "")
    root = _ns_repo()
    # 直接寫進暫存區(macOS 的檔案系統把兩種寫法當同一個檔,寫工作目錄做不出並存)
    import subprocess as sp
    for form, body in (("NFC", "---\ntype: system\n---\n# c\n"), ("NFD", "---\ntype: system\n---\n# c\nDEP:舊的 `src/a.py:3`\n")):
        sha = sp.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=body.encode(), capture_output=True).stdout.decode().strip()
        _nh_git(root, "-c", "core.precomposeunicode=false", "update-index", "--add", "--cacheinfo", f"100644,{sha},{v}/Systems/" + unicodedata.normalize(form, "café") + ".md")
    lst = m._nodehome_list(root, "index")
    check("④前提:暫存區真的有兩種寫法(所有路徑清單裡同名兩筆)", lst is not None and lst[1].count(nn) == 2, lst and lst[1])
    rc, out = _ns(root)
    check("⑤端到端:形狀擋 rc1 並印兩種寫法", rc == 1 and "兩種 Unicode 寫法" in out, out[-500:])
    base = _tail_head(root)
    _nh_git(root, "commit", "-q", "-m", "clash")
    res = m._note_audit_items(root, base, _tail_head(root), v)
    check("⑥內容審同一支:送審清單帶這條錯誤", res is not None and any("兩種 Unicode 寫法" in e for e in res[1]), res and res[1])


def t_ns_append_capped_end_to_end():
    """[S43] 推送時候選真的超過上限 → _NotelinesPairs.capped → _ns_relaxed_settle → 記一筆 state capped(代碼審 r3 三席:
    原本只有手餵 _ns_relaxed_record 的單元測試,拿掉中間接線照綠);前置斷言:沒超過上限時記 done、不記 capped。"""
    print("t_ns_append_capped_end_to_end")
    import contextlib, io
    m = _load_lumos_inproc()
    root = _tail_repo(summary=_TAIL_OLD_REF)
    base = _tail_head(root)
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _nh_commit(root, "fix")
    rng = f"{base}..{_tail_head(root)}"

    def run():
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = m.cmd_note_shape(str(root), diff_range=rng)
        return rc, buf.getvalue()
    rc0, out0 = run()
    st0 = [e.get("state") for e in _tail_relaxed(root)]
    check("①前提:沒超過上限時配上、記 done、不記 capped", rc0 == 0 and "done" in st0 and "capped" not in st0, (st0, out0[-300:]))
    real = m._NS_APPEND_MAX_PAIRS
    try:
        m._NS_APPEND_MAX_PAIRS = 0
        rc, out = run()
    finally:
        m._NS_APPEND_MAX_PAIRS = real
    st = [e.get("state") for e in _tail_relaxed(root)][len(st0):]
    check("②超過上限:整行查(舊行就有的引用照報)、印提醒、記一筆 capped", rc == 1 and "a.py:3" in out and "候選太多" in out
          and st.count("capped") == 1 and "done" not in st, (st, out[-400:]))


def t_ns_deleted_lines_diff_flags():
    """讀被刪摘要行與取改動區塊用同一組切法旗標(代碼審 r2 架構對齊席折入、r3 兩席:拿掉旗標測試照綠——讀法照計數走,
    切法差異在行為上量不出來,所以釘參數):兩支都帶 --inter-hunk-context=0 與 --diff-algorithm=myers。"""
    print("t_ns_deleted_lines_diff_flags")
    m = _load_lumos_inproc()
    root = _ns_repo()
    _ns_note(root, summary="RULE:舊規則 [since:2026-01-01] [retire:人裁]")
    _nh_commit(root, "old")
    _ns_note(root, summary="KEY:x")
    _ns_stage(root)
    seen = []
    real = m._ns_git

    def spy(repo_root, *args, **kw):
        seen.append(args)
        return real(repo_root, *args, **kw)
    m._ns_git = spy
    try:
        dl = m._ns_deleted_summary_lines(root, "--cached", "--", "docs/kg-knowledge")
        m._ns_diff(root, "--cached", "HEAD", "--", "docs/kg-knowledge")
    finally:
        m._ns_git = real
    diffs = [a for a in seen if a and a[0] == "diff"]
    check("①前提:兩支都真的呼叫了 git diff、讀到被刪的行", len(diffs) >= 2 and dl and any("舊規則" in x for x in dl), (diffs, dl))
    check("②每一次都帶兩個切法旗標", all("--inter-hunk-context=0" in a and "--diff-algorithm=myers" in a for a in diffs), diffs)


def t_gate_event_fit_bisect():
    """代碼審 r1 四席:共用 4 KB 裁法改二分,留下的筆數跟逐筆從尾端丟一樣、兩萬筆只組幾十次事件;nodes_cap 只在清單丟光仍超過時截。"""
    print("t_gate_event_fit_bisect")
    import json as _j
    m = _load_lumos_inproc()
    root = Path(tempfile.mkdtemp(prefix="gfit-"))

    def naive(n):
        ex = {"check": "x", "rows": [["docs/kg-knowledge/Systems/某一篇筆記.md", i] for i in range(n)]}
        rows = ex["rows"]
        while rows and len((_j.dumps(m._gate_event_build(root, "g", "k", "n", extra=ex), ensure_ascii=False) + "\n").encode()) > 4096:
            rows.pop()
            ex["rows_truncated"] = True             # 舊寫法(_drift_m1_fit 改版前)逐筆丟、旗標也算在長度裡
        return len(rows)
    same = True
    for n in (0, 1, 50, 80, 81, 200, 1000):
        ex = {"check": "x", "rows": [["docs/kg-knowledge/Systems/某一篇筆記.md", i] for i in range(n)]}
        m._gate_event_fit(root, "g", "k", "n", ex, "rows")
        same = same and len(ex["rows"]) == naive(n) and (("rows_truncated" in ex) == (naive(n) < n))
    check("①留下的筆數與旗標跟逐筆丟一樣", same, "")
    ex = {"check": "x", "pairs": [["docs/kg-knowledge/Systems/某一篇筆記.md", i] for i in range(20000)]}
    real, calls = m._gate_event_build, [0]

    def counted(*a, **k):
        calls[0] += 1
        return real(*a, **k)
    m._gate_event_build = counted
    try:
        m._gate_event_fit(root, "g", "k", "n", ex, "pairs")
    finally:
        m._gate_event_build = real
    line = (_j.dumps(m._gate_event_build(root, "g", "k", "n", extra=ex), ensure_ascii=False) + "\n").encode()
    # 數組事件的次數、不量秒數(代碼審 r2 通才席:牆上時鐘的門檻在忙的機器上會誤紅);二分約 log2(20000)≈15 次,逐筆丟要上萬次
    check("②兩萬筆:組事件不超過 40 次、整行不超過 4 KB、帶旗標", calls[0] <= 40 and len(line) <= 4096
          and ex.get("pairs_truncated") is True, (calls[0], len(line)))
    ex = {"check": "x" * 5000}
    nodes = m._gate_event_fit(root, "g", "k", "n", ex, "rows", nodes=[f"n{i}" for i in range(30)], nodes_cap=20)
    check("③清單本來沒有、仍超過:nodes 截到 20 並記旗標", len(nodes) == 20 and ex.get("rows_truncated") is True, (len(nodes), ex.keys()))


def t_ns_append_r1_minor_folds():
    """代碼審 r1 原本放行、後來照「有 major 的輪不准放行」折掉的三條:①讀法是線性的(單一改動段十萬行對一萬行不到 30 倍);
    ②讀被刪摘要行改走共用讀法,內容是 -- x 的被刪行照讀、續行照接;③同一次推送(同一個推送編號)重跑照記(r3 改成不去重)。"""
    print("t_ns_append_r1_minor_folds")
    m = _load_lumos_inproc()
    n = 100000
    def timed(k):
        r = ("diff --git a/d/n.md b/d/n.md\n--- a/d/n.md\n+++ b/d/n.md\n" + f"@@ -1,{k} +1,{k} @@\n"
             + "".join(f"-舊的一行內容 {i}\n" for i in range(k)) + "".join(f"+新的一行內容 {i}(更正)\n" for i in range(k))).encode()
        t0 = _cpu_now()
        g = m._notelines_parse_added(r)
        return _cpu_now() - t0, g
    small, _g = min(timed(n // 10) for _ in range(3))
    big, got = min(timed(n) for _ in range(3))
    # 比相對倍數、不比秒數(代碼審 r2 通才席):十倍的輸入線性約十倍,平方會到百倍;取三次最快的壓掉機器抖動
    check("①單一改動段十萬行:耗時對一萬行不到 30 倍(線性)、行數對", big < 30 * max(small, 1e-4) and len(got.get("d/n.md", [])) == n,
          (small, big, len(got.get("d/n.md", []))))
    root = _ns_repo()
    _ns_note(root, summary="RULE:舊規則一 [since:2026-01-01] [retire:人裁]\n  -- 續行開頭是兩個減號的那一行\nRULE:舊規則二 [since:2026-01-01] [retire:人裁]")
    _nh_commit(root, "old")
    _ns_note(root, summary="KEY:x")
    _ns_stage(root)
    dl = m._ns_deleted_summary_lines(root, "--cached", "--", "docs/kg-knowledge")
    check("②被刪摘要行照讀、-- 開頭的續行接回去", dl is not None and any("舊規則一" in x and "續行開頭是兩個減號" in x for x in dl)
          and any("舊規則二" in x for x in dl), dl)
    root = _tail_repo(summary=_TAIL_OLD_REF)
    base = _tail_head(root)
    _ns_note(root, summary=_TAIL_OLD_REF + _TAIL_FIX)
    _nh_commit(root, "fix")
    tip = _tail_head(root)
    env = {"LUMOS_PUSH_ATTEMPT": "attempt-xyz"}
    _ns(root, "--diff", f"{base}..{tip}", env=env)
    _ns(root, "--diff", f"{base}..{tip}", env=env)
    n1 = len(_tail_relaxed(root))
    # r3 改成不去重(代碼審 r3 四席,見 t_ns_append_ledger_dedupe):同一個推送編號重跑也照記,寧可多記不少記
    check("③同一個推送編號重跑:照記(不去重)", n1 == 2, n1)


def t_note_shape_line_refs_existing_code_new_only():
    """[S1] 新增行裡指向真的存在的程式檔或測試檔的行號引用要擋(反引號、裸寫、#L、圍欄內、無副檔名 #! 主程式、
    唯一的單一檔名);指向不存在路徑或 .md 的不擋;沒改動的舊行不擋。"""
    print("t_note_shape_line_refs_existing_code_new_only")
    root = _ns_repo()
    _nh_file(root, "src/run", "#!/usr/bin/env python3\nprint(1)\nprint(2)\n")
    _ns_note(root, body="舊的引用 `src/a.py:3` 上線前就在。")
    _nh_commit(root, "old ref")
    cases = [
        ("反引號", "新寫 `src/a.py:5` 那一行", True),
        ("裸寫", "新寫 src/a.py:6 那一行", True),
        ("#L", "新寫 `src/a.py#L7` 那一行", True),
        ("無副檔名主程式", "新寫 `src/run:2`", True),
        ("唯一單一檔名", "新寫 a.py:4 這裡", True),
        ("圍欄內", "```\nTraceback src/a.py:8\n```", True),
        ("不存在的路徑", "舉例 `src/nope.py:4`", False),
        (".md 文件", "見 `README.md:1`", False),
    ]
    for label, add, want_block in cases:
        _ns_note(root, body="舊的引用 `src/a.py:3` 上線前就在。\n" + add)
        _ns_stage(root)
        rc, out = _ns(root)
        check(f"①{label}:{'擋' if want_block else '不擋'}", (rc == 1) == want_block, out[-500:])
        if want_block:
            check(f"②{label}:舊行 src/a.py:3 不列", "a.py:3" not in out.replace("a.py:3 ", "a.py:3 ") or out.count("`src/a.py:3`") == 0, out[-500:])
        _ns_reset(root)


def t_note_shape_pinned_ref_requires_real_sha_and_line():
    """[S2] 釘版本只有「至少 12 位、解析結果以它開頭、在分支歷史上、那個提交有該路徑、行號在檔長內」才放行;
    HEAD、分支名(含全十六進位命名的分支)、找不到的編號、捏造的不可達提交、行號超長都擋;refcheck 對合法釘版本判對得上。"""
    print("t_note_shape_pinned_ref_requires_real_sha_and_line")
    root = _ns_repo()
    sha = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "branch", "deadbeefcafe")
    import subprocess as sp
    # 用 HEAD 的樹捏一個從沒進過任何分支的提交:裡面有 src/a.py,只查「物件存在」會放過它(r3 正確性席實測的繞法)
    fake = sp.run(["git", "-C", str(root), "commit-tree", "HEAD^{tree}", "-m", "fake"], capture_output=True, text=True).stdout.strip()
    cases = [
        ("合法釘版本", f"`src/a.py@{sha[:12]}:5`", False),
        ("完整編號", f"`src/a.py@{sha}:5`", False),
        ("HEAD", "`src/a.py@HEAD:5`", True),
        ("分支名", "`src/a.py@main:5`", True),
        ("全十六進位分支名", "`src/a.py@deadbeefcafe:5`", True),
        ("太短", f"`src/a.py@{sha[:8]}:5`", True),
        ("找不到的編號", "`src/a.py@0123456789abcdef:5`", True),
        ("捏造的不可達提交", f"`src/a.py@{fake}:5`", True),
        ("行號超長", f"`src/a.py@{sha[:12]}:999`", True),
    ]
    for label, add, want_block in cases:
        _ns_note(root, body=add)
        _ns_stage(root)
        rc, out = _ns(root)
        check(f"①{label}:{'擋' if want_block else '放行'}", (rc == 1) == want_block, out[-500:])
        _ns_reset(root)
    # ②refcheck 要真的對「釘住的那個提交」驗:現在版本把 src/a.py 砍到 3 行,釘在舊提交的第 18 行只有舊版有
    _nh_file(root, "src/a.py", "x = 1\ny = 2\nz = 3\n")
    _nh_commit(root, "shrink a.py")
    note = root / "docs" / "kg-knowledge" / "Systems" / "P.md"
    note.write_text(f"---\ntype: system\n---\n# P\n見 `src/a.py@{sha[:12]}:18`\n", encoding="utf-8")
    import json as _j
    r = sp.run([sys.executable, GRAPHCTL, "refcheck", str(note), "--repo", str(root), "--json"], capture_output=True, text=True)
    try:
        d = _j.loads(r.stdout)
    except Exception:
        d = {}
    check("②refcheck 對釘住的舊提交驗:舊版有第 18 行 → 對得上(照現在版本驗會超出檔長)",
          d.get("missing") == 0 and d.get("out_of_range") == 0 and d.get("ok") == 1, r.stdout[-400:])


def t_note_shape_current_state_prefix_requires_source():
    """[S3] summary 新增的 FACT/FLOW/DEP 要帶五種 [來源:…] 之一;只寫以程式碼為準加查詢也擋;正文的同形狀行不歸這條;
    FACT 行 lint 給同樣判定、FLOW/DEP lint 維持現行;帶 regen 的筆記寫 [來源:部署] 不被重建守衛當成路徑。"""
    print("t_note_shape_current_state_prefix_requires_source")
    root = _ns_repo()
    cases = [
        ("FACT 沒來源", "KEY:x\nFACT:門檻 180 秒", True),
        ("FLOW 沒來源", "KEY:x\nFLOW:a 到 b", True),
        ("DEP 沒來源", "KEY:x\nDEP:要先有 X", True),
        ("只寫以程式碼為準", "KEY:x\nFACT:[以程式碼為準]門檻 180 秒;查:`grep -n X y`", True),
        ("帶來源", "KEY:x\nFACT:東京機房 [來源:部署]", False),
        ("人工來源", "KEY:x\nDEP:要法務點頭 [來源:人工]", False),
    ]
    for label, summ, want_block in cases:
        _ns_note(root, summary=summ)
        _ns_stage(root)
        rc, out = _ns(root)
        check(f"①{label}:{'擋' if want_block else '放行'}", (rc == 1) == want_block, out[-500:])
        _ns_reset(root)
    _ns_note(root, body="FACT:正文裡長得像摘要行")
    _ns_stage(root)
    rc, out = _ns(root)
    check("②正文裡的同形狀行不歸這條", rc == 0, out[-500:])
    _ns_reset(root)
    v = mkvault()
    write(v, "Systems/F.md", "type: system\nstatus: doing\nsummary: |-\n  FACT:門檻 180 秒\n  FLOW:a→b\n", body="# F\n")
    r = run(v, "lint", "Systems/F")
    check("③lint:FACT 沒來源要唸來源", "FACT:" in r.stdout and "來源" in r.stdout, r.stdout)
    check("④lint:FLOW 維持現行(不新增警告)", "FLOW:" not in r.stdout.split("脈絡標記")[-1] if "脈絡標記" in r.stdout else True, r.stdout)
    write(v, "Systems/G.md", "type: system\nstatus: doing\nsummary: |-\n  FACT:東京機房 [來源:部署]\n", body="# G\n")
    r = run(v, "lint", "Systems/G")
    check("⑤lint:FACT 帶來源不唸", "脈絡標記" not in r.stdout, r.stdout)
    write(v, "Systems/R.md", "type: system\nstatus: doing\nregen: from-scratch/2026-09-27\nsummary: |-\n  FACT:東京機房 [來源:部署]\n", body="# R\n")
    r = run(v, "lint", "Systems/R")
    check("⑥帶 regen 的筆記寫 [來源:部署] 不被當成檔案路徑", "部署" not in r.stdout or "幻覺" not in r.stdout, r.stdout)


def t_note_lines_range_base_and_own_golive_clamp():
    """[S4] --diff 範圍起點早於 note-shape 自己的上線點時從上線點算(不是每支檔有家的);上線前的舊違規不擋;
    淺層 clone 不算範圍、放行並寫一筆 skipped-env。"""
    print("t_note_lines_range_base_and_own_golive_clamp")
    root = _ns_repo(golive=False)
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n# home check --staged\n")
    _ns_note(root, body="上線前的舊違規 `src/a.py:2`")
    _nh_commit(root, "old violation, before note-shape golive")
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n# home check --staged\n# " + _NS_HOOK_LINE + "\n")
    _nh_commit(root, "golive")
    _ns_note(root, body="上線前的舊違規 `src/a.py:2`\n乾淨的一行")
    _nh_commit(root, "clean")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    empty = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
    rc, out = _ns(root, "--diff", f"{empty}..{tip}")
    check("①從空樹起算會被截到 note-shape 上線點:舊違規不擋", rc == 0, out[-500:])
    _ns_note(root, body="上線前的舊違規 `src/a.py:2`\n乾淨的一行\n新違規 `src/a.py:9`")
    _nh_commit(root, "new violation")
    tip2 = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{empty}..{tip2}")
    check("②上線後的新違規照擋、只列新的", rc == 1 and "a.py:9" in out and "a.py:2" not in out, out[-500:])
    import subprocess as sp
    sh = Path(tempfile.mkdtemp(prefix="gctl-ns-shallow-")) / "c"
    sp.run(["git", "clone", "-q", "--depth", "1", f"file://{root}", str(sh)], capture_output=True)
    for k, v in (("user.email", "t@t.t"), ("user.name", "t")):
        sp.run(["git", "-C", str(sh), "config", k, v], capture_output=True)
    rc, out = _ns(sh, "--diff", f"{empty}..HEAD")
    check("③淺層 clone:不算範圍、放行、講原因", rc == 0 and "淺層" in out, out[-500:])
    check("④淺層 clone 寫一筆 skipped-env", any(e.get("gate") == "note-shape" and e.get("kind") == "skipped-env" for e in _ns_gov(sh)), str(_ns_gov(sh))[-300:])


def t_note_lines_merge_commit_new_lines_only():
    """[S5] 提交前正在合併要跳過;推送前合併提交只查合併結果裡每個上一版都沒有的行;已在遠端追蹤分支上的提交不重查。"""
    print("t_note_lines_merge_commit_new_lines_only")
    root = _ns_repo()
    # 真的專案初始化時就忽略本機帳;不忽略的話,推送時放行記的那一筆會被下面的 add -A 收進提交,後面切不了分支
    _nh_file(root, ".gitignore", "docs/.governance-local.jsonl\n")
    _nh_commit(root, "ignore")
    m0 = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "checkout", "-qb", "side")
    _ns_note(root, body="side 帶進來的 `src/a.py:4`")
    _nh_commit(root, "side")
    s1 = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "checkout", "-q", "master") if _nh_git(root, "rev-parse", "-q", "--verify", "master").returncode == 0 else _nh_git(root, "checkout", "-q", "main")
    _nh_file(root, "src/other.py", "y = 1\n")
    _nh_commit(root, "main side work")
    _nh_git(root, "merge", "-q", "--no-edit", "--no-ff", "side")
    m2 = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{s1}..{m2}")
    check("①合併只把上一版帶進來的行接起來:不擋", rc == 0, out[-500:])
    note = root / "docs" / "kg-knowledge" / "Systems" / "A.md"
    note.write_text(note.read_text(encoding="utf-8") + "合併時新寫 `src/a.py:7`\n", encoding="utf-8")
    _nh_git(root, "add", "-A")
    _nh_git(root, "commit", "-q", "--amend", "--no-edit", "--no-verify")
    m2b = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{s1}..{m2b}")
    check("②合併時新寫的行照擋", rc == 1 and "a.py:7" in out and "a.py:4" not in out, out[-500:])
    import subprocess as sp
    bare = Path(tempfile.mkdtemp(prefix="gctl-ns-remote-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    _nh_git(root, "remote", "add", "origin", str(bare))
    # ③只排除「已經在主線上」的提交(遠端預設分支):side 的內容推進遠端 main 之後,再推含它的合併就不重查
    #   (只在別的遠端分支上、還沒進主線的照查,見 t_note_shape_code_review_r1_regressions ③)
    _nh_git(root, "push", "-q", "--no-verify", "origin", "side:main")
    _nh_git(root, "fetch", "-q", "origin")
    _nh_git(root, "branch", "--set-upstream-to=origin/main")      # 主線=本地主分支的 upstream(_mainline_ref)
    rc, out = _ns(root, "--diff", f"{m0}..{m2}")
    check("③已在遠端主線上的提交(side)不重查", rc == 0, out[-500:])
    _nh_git(root, "checkout", "-q", "side")
    _nh_git(root, "checkout", "-q", "-b", "tmp", m0)
    _nh_git(root, "merge", "-q", "--no-commit", "--no-ff", "side")
    check("④前置:現場真的正在合併", _nh_git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD").returncode == 0)
    rc, out = _ns(root)
    check("④提交前正在合併:跳過並說一句", rc == 0 and "合併" in out, out[-300:])


def t_note_lines_scope_rename_and_non_utf8():
    """[S6] 行的範圍:正文、summary、decisions(含巢狀清單)算;其他開頭欄位與 decisions 結構鍵不算;
    改名認成同一篇(舊行不重查);讀不成 UTF-8 的筆記 rc1 並指名。"""
    print("t_note_lines_scope_rename_and_non_utf8")
    root = _ns_repo()
    cases = [
        ("summary", dict(summary="KEY:x\nWHY:[2026-09-27] 見 `src/a.py:3`"), True),
        ("decisions 巢狀", dict(extra="decisions:\n  - id: d1\n    content: 選 A\n    alternatives_considered:\n      - 見 `src/a.py:3` 那段"), True),
        ("aliases", dict(extra="links:\n  - \"src/a.py:3\""), False),
    ]
    for label, kw, want_block in cases:
        _ns_note(root, **kw)
        _ns_stage(root)
        rc, out = _ns(root)
        check(f"①{label}:{'算' if want_block else '不算'}", (rc == 1) == want_block, out[-500:])
        _ns_reset(root)
    _ns_note(root, body="舊的 `src/a.py:3`")
    _nh_commit(root, "old")
    _nh_git(root, "config", "diff.renames", "false")      # 關掉 git 預設的改名偵測:只有程式自己帶 -M 才認得出改名(代碼審 r1 測試席)
    _nh_git(root, "mv", "docs/kg-knowledge/Systems/A.md", "docs/kg-knowledge/Systems/A2.md")
    p = root / "docs" / "kg-knowledge" / "Systems" / "A2.md"
    p.write_text(p.read_text(encoding="utf-8") + "新增一行乾淨的\n", encoding="utf-8")
    _ns_stage(root)
    rc, out = _ns(root)
    check("②改名認成同一篇:舊行不重查", rc == 0, out[-500:])
    _ns_reset(root)
    (root / "docs" / "kg-knowledge" / "Systems" / "Bad.md").write_bytes(b"---\ntype: system\n---\n\xff\xfe bad\n")
    _ns_stage(root)
    rc, out = _ns(root)
    check("③讀不成 UTF-8:rc1 並指名那支檔", rc == 1 and "Bad.md" in out, out[-400:])


def t_note_shape_block_message_and_fail_open():
    """[S7] 擋下印檔、行、規則、改法與「內容還在工作目錄」;不改筆記與暫存區;只有擋下寫事件、放行不寫(推送時舊行尾補括號
    減掉違規另記 relaxed 是例外,見 t_ns_append_ledger);
    不是 git 時放行並說一句。"""
    print("t_note_shape_block_message_and_fail_open")
    root = _ns_repo()
    _ns_note(root, body="新寫 `src/a.py:5`")
    _ns_stage(root)
    before = _nh_git(root, "diff", "--cached").stdout + _nh_git(root, "diff", "--", "docs/kg-knowledge").stdout
    rc, out = _ns(root)
    after = _nh_git(root, "diff", "--cached").stdout + _nh_git(root, "diff", "--", "docs/kg-knowledge").stdout
    check("①擋下訊息有檔、行號、規則、改法、內容還在", rc == 1 and all(x in out for x in ("A.md", "行號引用", "@", "內容還在工作目錄")), out[-600:])
    check("②不改筆記與暫存區", before == after, "")
    ev = [e for e in _ns_gov(root) if e.get("gate") == "note-shape"]
    check("③擋下寫一筆 blocked", any(e.get("kind") == "blocked" for e in ev), str(ev)[-300:])
    _ns_reset(root)
    n0 = len([e for e in _ns_gov(root) if e.get("gate") == "note-shape"])
    _ns_note(root, body="乾淨的一行")
    _ns_stage(root)
    rc, out = _ns(root)
    check("④放行 rc0 且不寫事件", rc == 0 and len([e for e in _ns_gov(root) if e.get("gate") == "note-shape"]) == n0, out[-300:])
    nogit = Path(tempfile.mkdtemp(prefix="gctl-ns-nogit-"))
    rc, out = _ns(nogit)
    check("⑤不是 git:放行並說一句", rc == 0 and out.strip(), out[-300:])


def t_note_shape_config_from_snapshot_and_visible():
    """[S8] note_shape.gate 從被檢查的版本讀;工作樹未暫存的 off 關不掉;off/warn 時 doctor 印一行;
    LUMOS_SKIP_NOTE_SHAPE=1 放行並寫 skipped-env。"""
    print("t_note_shape_config_from_snapshot_and_visible")
    import json as _j
    root = _ns_repo(cfg={"note_shape": {"gate": "block"}})
    _ns_note(root, body="新寫 `src/a.py:5`")
    _nh_git(root, "add", "docs")
    (root / ".lumos" / "config.json").write_text(_j.dumps({"note_shape": {"gate": "off"}}), encoding="utf-8")
    rc, out = _ns(root)
    check("①工作樹未暫存的 off 關不掉", rc == 1, out[-400:])
    _nh_git(root, "add", ".lumos/config.json")
    rc, out = _ns(root)
    check("②暫存的 off:放行並說一句", rc == 0 and "note_shape" in out, out[-400:])
    (root / ".lumos" / "config.json").write_text(_j.dumps({"note_shape": {"gate": "warn"}}), encoding="utf-8")
    _nh_git(root, "add", ".lumos/config.json")
    rc, out = _ns(root)
    check("③warn:只印不擋", rc == 0 and "a.py:5" in out, out[-400:])
    _nh_commit(root, "warn mode")
    import subprocess as sp
    d = sp.run([sys.executable, GRAPHCTL, "doctor"], cwd=str(root), capture_output=True, text=True)
    check("④doctor:不是 block 時印一行", "note_shape" in (d.stdout + d.stderr), (d.stdout + d.stderr)[-600:])
    (root / ".lumos" / "config.json").write_text(_j.dumps({"note_shape": {"gate": "block"}}), encoding="utf-8")
    _ns_note(root, body="再寫 `src/a.py:6`")
    _ns_stage(root)
    rc, out = _ns(root, env={"LUMOS_SKIP_NOTE_SHAPE": "1"})
    check("⑤環境變數跳過:放行", rc == 0, out[-300:])
    check("⑥環境變數跳過寫 skipped-env", any(e.get("gate") == "note-shape" and e.get("kind") == "skipped-env" for e in _ns_gov(root)), "")


def t_node_code_ref_tokens_defaults_unchanged_and_pin_parsed():
    """[S9] 抽取器新選項預設關閉,既有使用者結果跟改動前逐字一樣(釘版本寫法也不切,仍是兩欄、不出錯);
    傳了 pins 與 exists 的呼叫端,在「@ 左邊是存在的檔」處切開,另外拿到路徑、行號與提交。"""
    print("t_node_code_ref_tokens_defaults_unchanged_and_pin_parsed")
    m = _load_lumos_inproc()
    text = "見 `src/a.py:3` 與 `src/b.py` 還有裸寫 src/c.py:4 和\n```\n`src/d.py:5`\n```\n"
    full, bare = m._node_code_ref_tokens(text, {"src"})
    check("①預設:只認反引號、不看圍欄、不認裸寫", full == [("src/a.py", "3"), ("src/b.py", "")], str(full))
    full2, _ = m._node_code_ref_tokens("釘 `src/a.py@0123456789ab:7`", {"src"})
    check("②釘版本對既有使用者照改動前:兩欄、不切", full2 == [("src/a.py@0123456789ab", "7")], str(full2))
    pins = []
    full2b, _ = m._node_code_ref_tokens("釘 `src/a.py@0123456789ab:7`", {"src"}, pins=pins, exists=lambda x, _s=None: x == "src/a.py")
    check("③多傳參數拿到路徑、行號、提交", pins == [("src/a.py", "7", "0123456789ab")] and full2b == [], str((pins, full2b)))
    full3, _ = m._node_code_ref_tokens(text, {"src"}, bare_text=True, anchors=True, keep_fences=True)
    toks = {t for t, _l in full3}
    check("④三個選項打開:認到裸寫與圍欄內", {"src/c.py", "src/d.py"} <= toks, str(full3))
    full4, _ = m._node_code_ref_tokens("錨點 `src/a.py#L9`", {"src"}, anchors=True)
    check("⑤#L 錨點拆成行號", full4 == [("src/a.py", "9")], str(full4))


def t_discipline_current_state_row_narrowed():
    """[S10] 紀律範本與 skill 不再教「以程式碼為準加查詢就能寫」,改成 d3 收窄說法與 [來源:…] 五類。"""
    print("t_discipline_current_state_row_narrowed")
    base = Path(GRAPHCTL).resolve().parent.parent
    tpl = (base / "scripts" / "templates" / "graph-discipline.md").read_text(encoding="utf-8")
    row = [l for l in tpl.splitlines() if l.startswith("| `FACT:`")]
    check("①範本 FACT/FLOW/DEP 那列有 [來源:", row and "[來源:" in row[0], str(row))
    check("②範本那列不再教標以程式碼為準加查詢", row and "附一條可重跑的查詢指令" not in row[0], str(row))
    for rel in ("skills/lumos-project-notes/reference.md", "skills/lumos-project-notes/commands/INDEX.md"):
        txt = (base / rel).read_text(encoding="utf-8")
        check(f"③{rel} 不再教「標以程式碼為準」寫現況", "要寫就標「以程式碼為準」加一條查詢指令" not in txt and "`[以程式碼為準] 門檻 180 秒" not in txt and "現況描述照〈寫筆記時〉標「以程式碼為準」" not in txt, rel)
        check(f"④{rel} 提到 [來源:", "[來源:" in txt, rel)
    for rel in ("CLAUDE.md", "AGENTS.md"):
        p = base / rel
        if p.is_file():
            check(f"⑤{rel} 注入的紀律區塊同步了", "[來源:" in p.read_text(encoding="utf-8"), rel)


def t_doctor_note_shape_ci_and_bypass_scan():
    """[S11] doctor:CI 沒呼叫 note-shape --diff 或沒抓完整歷史時印一行;列出上線點之後已推上遠端卻違反規則的新增行。"""
    print("t_doctor_note_shape_ci_and_bypass_scan")
    import subprocess as sp
    root = _ns_repo()
    (root / ".github" / "workflows").mkdir(parents=True)
    (root / ".github" / "workflows" / "ci.yml").write_text("jobs:\n  t:\n    steps:\n      - uses: actions/checkout@v4\n", encoding="utf-8")
    _ns_note(root, body="繞過推上去的 `src/a.py:5`")
    _nh_commit(root, "bypass")
    bare = Path(tempfile.mkdtemp(prefix="gctl-ns-doc-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    _nh_git(root, "remote", "add", "origin", str(bare))
    br = _nh_git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(root, "push", "-q", "--no-verify", "origin", br)
    _nh_git(root, "fetch", "-q", "origin")
    d = sp.run([sys.executable, GRAPHCTL, "doctor"], cwd=str(root), capture_output=True, text=True)
    out = d.stdout + d.stderr
    check("①CI 沒呼叫 note-shape:印一行", "note-shape --diff" in out, out[-800:])
    check("②列出上線點之後已推上遠端的違規行", "a.py:5" in out, out[-800:])


def t_note_shape_new_code_file_wakes_old_refs():
    """[S12] 範圍內有路徑變成程式檔(新增、加 #!),筆記裡指向它、沒釘版本、上線點版本還沒有的引用要擋;
    上線點版本就有的舊引用不擋。"""
    print("t_note_shape_new_code_file_wakes_old_refs")
    root = _ns_repo(golive=False)
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n")
    _ns_note(root, body="上線前寫的 `src/old.py:2`")
    _nh_commit(root, "old ref before golive")
    _nh_file(root, "scripts/hooks/pre-commit", "#!/bin/bash\n# " + _NS_HOOK_LINE + "\n")
    _nh_commit(root, "golive")
    _ns_note(root, body="上線前寫的 `src/old.py:2`\n上線後先寫 `src/new.py:3`\n還有 `src/tool:2`")
    _nh_file(root, "src/tool", "echo not a script\n")
    _nh_commit(root, "ref first")
    base = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_file(root, "src/new.py", "a = 1\nb = 2\nc = 3\n")
    _nh_file(root, "src/old.py", "a = 1\nb = 2\n")
    _nh_commit(root, "files later")
    tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{base}..{tip}")
    check("①新程式檔喚醒上線後寫的舊引用:擋", rc == 1 and "new.py:3" in out, out[-500:])
    check("②上線點版本就有的引用不擋", "old.py:2" not in out, out[-500:])
    _nh_file(root, "src/tool", "#!/bin/bash\necho 1\n")
    _nh_commit(root, "tool becomes script")
    tip2 = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{tip}..{tip2}")
    check("③既有檔加了 #! 變成程式檔也喚醒", rc == 1 and "tool:2" in out, out[-500:])


def t_note_shape_code_review_r1_regressions():
    """代碼審 r1 抓到的洞各一條:中文與含空白檔名、只排除主線已有的提交、骨架與純連結的前綴行、檔名含 @、
    單一檔名的釘版本、同一行合法釘版本不吃掉未釘的、BOM、同名非程式檔、[src:] 出處標記、不存在路徑的壞釘法、
    warn 模式寫 warned、CI 那一步有錯誤標註。"""
    print("t_note_shape_code_review_r1_regressions")
    import subprocess as sp
    root = _ns_repo()
    sha = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    kb = root / "docs" / "kg-knowledge" / "Systems"
    for name in ("中文筆記", "a b"):
        (kb / f"{name}.md").write_text("---\ntype: system\nstatus: doing\nsummary: |-\n  FACT:門檻 30 秒\n---\n# x\n見 `src/a.py:4`\n", encoding="utf-8")
        _ns_stage(root)
        rc, out = _ns(root)
        check(f"①{name}.md 提交前照查(兩條都擋)", rc == 1 and "a.py:4" in out and "現況描述" in out, out[-400:])
        _nh_commit(root, f"bypass {name}")
        tip = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
        rc, out = _ns(root, "--diff", f"{tip}~1..{tip}")
        check(f"②{name}.md 推送範圍照查", rc == 1 and "a.py:4" in out, out[-400:])
    # ③只排除主線(遠端預設分支)已有的提交:先推到別的分支的違規,推主線時照查
    root2 = _ns_repo()
    bare = Path(tempfile.mkdtemp(prefix="gctl-ns-r1-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    _nh_git(root2, "remote", "add", "origin", str(bare))
    main = _nh_git(root2, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(root2, "push", "-q", "--no-verify", "origin", main)
    base2 = _nh_git(root2, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root2, "checkout", "-qb", "tmp")
    _ns_note(root2, body="偷推到別的分支 `src/a.py:12`")
    _nh_commit(root2, "bypass on tmp")
    _nh_git(root2, "push", "-q", "--no-verify", "origin", "tmp")
    _nh_git(root2, "fetch", "-q", "origin")
    tip2 = _nh_git(root2, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root2, "--diff", f"{base2}..{tip2}")
    check("③已推到別的遠端分支、還沒進主線的提交照查", rc == 1 and "a.py:12" in out, out[-400:])
    # ④骨架的空 FLOW:/DEP:、只有連結的 DEP 不擋
    root3 = _ns_repo()
    _ns_note(root3, summary="KEY:x\nFLOW:\nDEP:\nDEP:[[Billing]][[Inventory]]\nFLOW:見 [[Systems/付款流程]]")
    _ns_stage(root3)
    rc, out = _ns(root3)
    check("④骨架空行與只有連結的前綴行不擋", rc == 0, out[-400:])
    _ns_reset(root3)
    # ⑤檔名含 @ 的合法引用:refcheck 照舊判對得上
    _nh_file(root3, "assets/icon@2x.png", "png\n")
    _nh_commit(root3, "asset")
    note = root3 / "docs" / "kg-knowledge" / "Systems" / "Q.md"
    note.write_text("---\ntype: system\n---\n# Q\n見 `assets/icon@2x.png` 與 `src/a.py:2`\n", encoding="utf-8")
    r = sp.run([sys.executable, GRAPHCTL, "refcheck", str(note), "--repo", str(root3), "--json"], capture_output=True, text=True)
    check("⑤檔名含 @ 不被切成釘版本", '"missing": 0' in r.stdout, r.stdout[-300:])
    # ⑥單一檔名的釘版本也要驗;⑦同一行合法釘版本不吃掉未釘的同一個引用
    for label, body, want in (("單一檔名 @HEAD", "見 `a.py@HEAD:4`", True),
                              ("單一檔名合法釘", f"見 `a.py@{sha[:12]}:4`", False),
                              ("同行合法釘+未釘", f"見 `src/a.py@{sha[:12]}:4` 與 `src/a.py:4`", True),
                              ("不存在路徑的壞釘法", "舉例 `src/nope.py@HEAD:5`", False)):
        _ns_note(root, body=body)
        _ns_stage(root)
        rc, out = _ns(root)
        check(f"⑥{label}:{'擋' if want else '不擋'}", (rc == 1) == want, out[-400:])
        _ns_reset(root)
    # ⑧BOM:summary 照查
    (kb / "B.md").write_bytes("﻿---\ntype: system\nsummary: |-\n  FACT:門檻 30 秒\n---\n# b\n".encode("utf-8"))
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑧帶 BOM 的筆記 summary 照查", rc == 1 and "現況描述" in out, out[-400:])
    _ns_reset(root)
    # ⑨同名的非程式檔不影響唯一程式檔的單一檔名判定
    _nh_file(root, "scripts/tool", "#!/bin/sh\necho 1\necho 2\n")
    _nh_file(root, "fixtures/tool", "plain\ntext\n")
    _nh_commit(root, "tools")
    _ns_note(root, body="見 `tool:2`")      # 沒副檔名的單一檔名只認反引號寫法(裸寫要有 / 或副檔名的點,擋掉 d12:3 這類)
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑨同名非程式檔不讓唯一程式檔漏抓", rc == 1 and "tool:2" in out, out[-400:])
    _ns_reset(root)
    # ⑩[src:路徑:行號] 是重建筆記(帶 regen)summary 裡的出處標記,不歸這道(一般筆記照擋,見 r2 ①②)
    _ns_note(root, summary="KEY:x\nKEY:共用面 [src:src/a.py:12]", extra="regen: from-scratch/2026-09-27")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑩[src:…] 裡的行號不擋", rc == 0, out[-400:])
    _ns_reset(root)
    # ⑪warn 模式有違規時寫一筆 warned
    import json as _j
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "config.json").write_text(_j.dumps({"note_shape": {"gate": "warn"}}), encoding="utf-8")
    _ns_note(root, body="見 `src/a.py:7`")
    _ns_stage(root)
    rc, out = _ns(root)
    check("⑪warn 模式寫 warned", rc == 0 and any(e.get("gate") == "note-shape" and e.get("kind") == "warned" for e in _ns_gov(root)), out[-300:])
    ci = (Path(GRAPHCTL).resolve().parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    step = ci[ci.index("note-shape gate"):ci.index("Anchor verify")]
    check("⑫CI 那一步擋下時有 ::error:: 標註並保留 rc", "::error::" in step and "rc=$?" in step, step[-400:])


def t_note_shape_code_review_r2_regressions():
    """代碼審 r2 抓到的洞各一條:[src:] 只在重建筆記的 summary 豁免、@ 後面的標籤與遠端分支名照擋、
    真檔名含 @ 照舊、.md 的壞釘法不擋、指路行不准用別名夾帶、全形逗號、FACT 不吃指路豁免、改名喚醒、
    單一檔名喚醒、合併時改名、跨篇同文字的舊行、doctor --ci 不做事後掃描、上限不退到上線點之前。"""
    print("t_note_shape_code_review_r2_regressions")
    import subprocess as sp
    root = _ns_repo()
    sha = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "tag", "v1.2.3")
    _nh_file(root, "scripts/run@v2", "#!/bin/sh\necho 1\necho 2\n")
    _nh_commit(root, "run@v2")
    cases = [
        ("一般筆記正文的 [src:] 照擋", dict(body="見 [src:src/a.py:5]"), True),
        ("@ 標籤帶點", dict(body="見 `src/a.py@v1.2.3:5`"), True),
        ("@ 遠端分支名", dict(body="見 `src/a.py@origin/main:5`"), True),
        ("真檔名含 @ 當一般引用", dict(body="見 `scripts/run@v2:2`"), True),
        (".md 的壞釘法不擋", dict(body="見 `README.md@HEAD:1`"), False),
        ("別名夾帶現況", dict(summary="KEY:x\nDEP:[[Systems/Billing|扣款門檻 180 秒]]"), True),
        ("全形逗號分隔的指路行", dict(summary="KEY:x\nDEP:[[A]]\uff0c[[B]]"), False),
        ("FACT 不吃指路豁免", dict(summary="KEY:x\nFACT:[[A]]"), True),
    ]
    for label, kw, want in cases:
        _ns_note(root, **kw)
        _ns_stage(root)
        rc, out = _ns(root)
        check(f"①{label}:{'擋' if want else '不擋'}", (rc == 1) == want, out[-400:])
        _ns_reset(root)
    _ns_note(root, summary="KEY:x\nKEY:出處 [src:src/a.py:5]", extra="regen: from-scratch/2026-09-27")
    _ns_stage(root)
    rc, out = _ns(root)
    check("②重建筆記 summary 的 [src:] 豁免", rc == 0, out[-400:])
    _ns_reset(root)
    note = root / "docs" / "kg-knowledge" / "Systems" / "R.md"
    note.write_text("---\ntype: system\n---\n# R\n見 `scripts/run@v2:2`\n", encoding="utf-8")
    r = sp.run([sys.executable, GRAPHCTL, "refcheck", str(note), "--repo", str(root), "--json"], capture_output=True, text=True)
    check("③refcheck:真檔名含 @ 照舊對得上", '"missing": 0' in r.stdout, r.stdout[-300:])
    note.unlink()
    # ④改名喚醒:上線後先寫 src/new.py:3,再把 src/old.py 改名成 src/new.py
    _nh_file(root, "src/old.py", "a = 1\nb = 2\nc = 3\n")
    _nh_commit(root, "old.py")
    _ns_note(root, body="上線後先寫 `src/new.py:3`\n還有單一檔名 `fresh.py:2`")
    _nh_commit(root, "refs first")
    b0 = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    _nh_git(root, "mv", "src/old.py", "src/new.py")
    _nh_file(root, "src/fresh.py", "x = 1\ny = 2\n")
    _nh_commit(root, "rename + new file")
    t0 = _nh_git(root, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(root, "--diff", f"{b0}..{t0}")
    check("④改名過來的程式檔喚醒舊引用", rc == 1 and "new.py:3" in out, out[-400:])
    check("⑤新程式檔喚醒單一檔名的舊引用", rc == 1 and "fresh.py:2" in out, out[-400:])
    # ⑥合併時改名:第一個上一版有乾淨的 B.md、第二個上一版的 A.md 帶引用,合併把它合成 B.md
    r2 = _ns_repo()
    kb2 = r2 / "docs" / "kg-knowledge" / "Systems"
    (kb2 / "N.md").write_text("---\ntype: system\n---\n# N\n第一行\n第二行\n第三行\n第四行\n", encoding="utf-8")
    _nh_commit(r2, "N")
    main2 = _nh_git(r2, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(r2, "checkout", "-qb", "side")
    (kb2 / "N.md").write_text("---\ntype: system\n---\n# N\n第一行\n第二行\n第三行\n第四行\n見 `src/a.py:4`\n", encoding="utf-8")
    _nh_commit(r2, "side ref")
    s1 = _nh_git(r2, "rev-parse", "HEAD").stdout.strip()
    _nh_git(r2, "checkout", "-q", main2)
    _nh_git(r2, "mv", "docs/kg-knowledge/Systems/N.md", "docs/kg-knowledge/Systems/M.md")
    _nh_commit(r2, "rename on main")
    _nh_git(r2, "merge", "-q", "--no-edit", "--no-ff", "side")
    m2 = _nh_git(r2, "rev-parse", "HEAD").stdout.strip()
    has = "src/a.py:4" in (kb2 / "M.md").read_text(encoding="utf-8") if (kb2 / "M.md").exists() else False
    rc, out = _ns(r2, "--diff", f"{s1}..{m2}")
    check("⑥合併時改名:上一版帶進來的行不擋(現場:合併結果真的在新檔名裡有那行)", has and rc == 0, f"has={has} " + out[-400:])
    # ⑦跨篇同文字:A.md 加了又刪,B.md 原本就有同一行 → 不擋 B.md 的舊行
    r3 = _ns_repo()
    kb3 = r3 / "docs" / "kg-knowledge" / "Systems"
    (kb3 / "B.md").write_text("---\ntype: system\n---\n# B\n見 `src/a.py:2`\n", encoding="utf-8")
    _nh_commit(r3, "B old ref (before range)")
    b3 = _nh_git(r3, "rev-parse", "HEAD").stdout.strip()
    _ns_note(r3, body="見 `src/a.py:2`")
    _nh_commit(r3, "A adds")
    _ns_note(r3, body="")
    (kb3 / "B.md").write_text("---\ntype: system\n---\n# B\n見 `src/a.py:2`\n乾淨的一行\n", encoding="utf-8")
    _nh_commit(r3, "A removes, B adds clean")
    t3 = _nh_git(r3, "rev-parse", "HEAD").stdout.strip()
    rc, out = _ns(r3, "--diff", f"{b3}..{t3}")
    check("⑦別篇加了又刪的同文字,不誤擋 B.md 的舊行", rc == 0, out[-400:])
    # ⑧doctor --ci 不做事後掃描
    r4 = _ns_repo()
    _ns_note(r4, body="繞過推上去的 `src/a.py:5`")
    _nh_commit(r4, "bypass")
    bare = Path(tempfile.mkdtemp(prefix="gctl-ns-r2-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    _nh_git(r4, "remote", "add", "origin", str(bare))
    br = _nh_git(r4, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(r4, "push", "-q", "--no-verify", "-u", "origin", br)
    d = sp.run([sys.executable, GRAPHCTL, "doctor", "--ci"], cwd=str(r4), capture_output=True, text=True)
    check("⑧doctor --ci 不列事後掃描", "繞過" not in (d.stdout + d.stderr) or "a.py:5" not in (d.stdout + d.stderr), (d.stdout + d.stderr)[-400:])
    # ⑨上限不退到上線點之前:上線點前的舊帳 + 合併進來的長分支,doctor 不把舊帳報成繞過
    r5 = _ns_repo(golive=False)
    _nh_file(r5, "scripts/hooks/pre-commit", "#!/bin/bash\n")
    for i in range(205):                                   # 主線上、上線點之前的長歷史:tip~200 沿第一個上一版會退到這裡
        _nh_git(r5, "commit", "-q", "--allow-empty", "--no-verify", "-m", f"pre{i}")
    _ns_note(r5, body="上線前的舊帳 `src/a.py:5`")
    _nh_commit(r5, "old")
    _nh_file(r5, "scripts/hooks/pre-commit", "#!/bin/bash\n# " + _NS_HOOK_LINE + "\n")
    _nh_commit(r5, "golive")
    m5 = _nh_git(r5, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(r5, "checkout", "-qb", "long")
    for i in range(205):
        _nh_git(r5, "commit", "-q", "--allow-empty", "--no-verify", "-m", f"e{i}")
    _nh_git(r5, "checkout", "-q", m5)
    _nh_git(r5, "merge", "-q", "--no-edit", "--no-ff", "long")
    bare5 = Path(tempfile.mkdtemp(prefix="gctl-ns-r2cap-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare5)], capture_output=True)
    _nh_git(r5, "remote", "add", "origin", str(bare5))
    _nh_git(r5, "push", "-q", "--no-verify", "-u", "origin", m5)
    d = sp.run([sys.executable, GRAPHCTL, "doctor"], cwd=str(r5), capture_output=True, text=True)
    check("⑨doctor 上限不把上線前的舊帳報成繞過", "a.py:5" not in (d.stdout + d.stderr), (d.stdout + d.stderr)[-500:])
    # ⑩(編排者自查)CI 上本地 main 追蹤的 origin/main 就是這次的頂端:不能拿它把整批排除掉
    import subprocess as sp
    r10 = _ns_repo()
    b10 = _nh_git(r10, "rev-parse", "HEAD").stdout.strip()
    _ns_note(r10, body="新寫 `src/a.py:3`")
    _nh_commit(r10, "bad")
    t10 = _nh_git(r10, "rev-parse", "HEAD").stdout.strip()
    bare10 = Path(tempfile.mkdtemp(prefix="gctl-ns-ci-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare10)], capture_output=True)
    _nh_git(r10, "remote", "add", "origin", str(bare10))
    br = _nh_git(r10, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(r10, "push", "-q", "--no-verify", "origin", f"{br}:main")
    _nh_git(r10, "fetch", "-q", "origin")
    _nh_git(r10, "branch", "--set-upstream-to=origin/main")
    rc, out = _ns(r10, "--diff", f"{b10}..{t10}")
    check("⑩頂端已在主線裡(CI 推 main)照查,不整批排除", rc == 1 and "a.py:3" in out, out[-400:])


def t_note_shape_code_review_r3_regressions():
    """代碼審 r3 抓到的洞各一條:喚醒那條路也吃重建筆記的 [src:] 豁免、regen 空值不算重建筆記、指路行的全形標點與
    #段落、合併時主線改名側分支新寫照擋、NFD 檔名推送範圍照查、裸寫 @含斜線的分支名照擋、上線前開的分支上線後才合進來
    不擋舊帳、喚醒也驗釘版本、doctor 上限在合併式歷史照樣生效、doctor 給的那步建不成本地 main 也不中斷、refcheck 認
    已刪檔的歷史釘版本。"""
    print("t_note_shape_code_review_r3_regressions")
    import subprocess as sp, unicodedata
    kb = lambda r: r / "docs" / "kg-knowledge" / "Systems"
    head = lambda r: _nh_git(r, "rev-parse", "HEAD").stdout.strip()
    branch = lambda r: _nh_git(r, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    # ①重建筆記 summary 的 [src:] 指向同一次新增的程式檔:喚醒那條路也豁免
    r = _ns_repo()
    _nh_file(r, "src/new.py", "a = 1\nb = 2\nc = 3\n")
    _ns_note(r, summary="KEY:x\nKEY:出處 [src:src/new.py:3]", extra="regen: from-scratch/2026-09-27")
    _ns_stage(r)
    rc, out = _ns(r)
    check("①重建筆記的 [src:] 指向新程式檔,不被喚醒誤擋", rc == 0, out[-400:])
    # ②regen 空值不算重建筆記(跟 Check J 一樣看解析後的值)
    r = _ns_repo()
    _ns_note(r, summary="KEY:x\nKEY:出處 [src:src/a.py:5]", extra='regen: ""')
    _ns_stage(r)
    rc, out = _ns(r)
    check("②regen 空值不給 [src:] 豁免", rc == 1 and "a.py:5" in out, out[-400:])
    # ③指路行:全形標點與連接詞照放,#段落跟 |別名 一樣不准夾帶
    r = _ns_repo()
    for label, summ, want in [("全形逗號", "DEP:[[A]]，[[B]]", False), ("句號結尾", "DEP:見 [[A]]。", False),
                              ("與連接", "DEP:[[A]] 與 [[B]]", False), ("全形分號", "FLOW:→ [[A]]；[[B]]", False),
                              ("#段落夾帶現況", "DEP:[[Systems/Billing#扣款門檻 180 秒]]", True)]:
        _ns_note(r, summary="KEY:x\n" + summ)
        _ns_stage(r)
        rc, out = _ns(r)
        check(f"③{label}:{'擋' if want else '不擋'}", (rc == 1) == want, out[-400:])
        _ns_reset(r)
    # ④主線把 N.md 改名成 M.md,側分支還在 N.md 新寫違規,合併後照擋
    r = _ns_repo()
    (kb(r) / "N.md").write_text("---\ntype: system\n---\n# N\n一\n二\n三\n四\n", encoding="utf-8")
    _nh_commit(r, "N")
    b4, main4 = head(r), branch(r)
    import os as _os

    def _dated(msg, when):     # 固定提交時間:改名先、側分支新寫後,逐提交處理的順序才踩得到這個洞(不固定會靠運氣綠)
        e = dict(_os.environ, GIT_COMMITTER_DATE=when, GIT_AUTHOR_DATE=when)
        sp.run(["git", "-C", str(r), "add", "-A"], capture_output=True, env=e)
        sp.run(["git", "-C", str(r), "commit", "-qm", msg, "--no-verify"], capture_output=True, env=e)
    _nh_git(r, "mv", "docs/kg-knowledge/Systems/N.md", "docs/kg-knowledge/Systems/M.md")
    _dated("rename on main", "2030-01-01T00:00:00")
    _nh_git(r, "checkout", "-qb", "side", b4)
    (kb(r) / "N.md").write_text("---\ntype: system\n---\n# N\n一\n二\n三\n四\n見 `src/a.py:2`\n", encoding="utf-8")
    _dated("side adds", "2030-01-02T00:00:00")
    _nh_git(r, "checkout", "-q", main4)
    e_ = dict(_os.environ, GIT_COMMITTER_DATE="2030-01-03T00:00:00", GIT_AUTHOR_DATE="2030-01-03T00:00:00")
    sp.run(["git", "-C", str(r), "merge", "-q", "--no-edit", "--no-ff", "side"], capture_output=True, env=e_)
    order = _nh_git(r, "log", "--reverse", "--format=%s", f"{b4}..HEAD").stdout.split("\n")[:2]
    has = (kb(r) / "M.md").exists() and "src/a.py:2" in (kb(r) / "M.md").read_text(encoding="utf-8")
    rc, out = _ns(r, "--diff", f"{b4}..{head(r)}")
    check("④主線改名、側分支在舊檔名新寫的違規,合併後照擋(現場:合併結果的 M.md 有那行、先處理改名)",
          has and order[:1] == ["rename on main"] and rc == 1 and "a.py:2" in out, f"has={has} order={order} " + out[-400:])
    # ⑤git 裡存成 NFD 的筆記檔名,推送範圍照查
    r = _ns_repo()
    _nh_git(r, "config", "core.precomposeunicode", "false")
    b5 = head(r)
    nfd = unicodedata.normalize("NFD", "ポリシー")
    (kb(r) / f"{nfd}.md").write_text("---\ntype: system\n---\n# P\n見 `src/a.py:5`\n", encoding="utf-8")
    _nh_commit(r, "nfd")
    stored = _nh_git(r, "-c", "core.quotepath=false", "ls-files").stdout
    rc, out = _ns(r, "--diff", f"{b5}..{head(r)}")
    check("⑤NFD 檔名的筆記推送範圍照查(現場:git 裡存的是 NFD)", nfd in stored and rc == 1, out[-400:])
    # ⑥裸寫的 @含斜線的分支名
    r = _ns_repo()
    for label, body in [("裸寫 @遠端分支名", "見 src/a.py@origin/main:5"), ("裸寫 @分支名#L", "見 src/a.py@feature/x#L5")]:
        _ns_note(r, body=body)
        _ns_stage(r)
        rc, out = _ns(r)
        check(f"⑥{label}:擋", rc == 1, out[-400:])
        _ns_reset(r)
    # ⑦上線前開的分支上線後才合進來:裡面上線前寫的舊帳不擋;上線後開的分支照擋(對照組)
    r = _ns_repo(golive=False)
    _nh_file(r, "scripts/hooks/pre-commit", "#!/bin/bash\n")
    _nh_commit(r, "hook")
    main7 = branch(r)
    _nh_git(r, "checkout", "-qb", "old-side")
    _ns_note(r, name="Old", body="上線前的舊帳 `src/a.py:5`")
    _nh_commit(r, "old")
    _nh_git(r, "checkout", "-q", main7)
    _nh_file(r, "scripts/hooks/pre-commit", "#!/bin/bash\n# " + _NS_HOOK_LINE + "\n")
    _nh_commit(r, "golive")
    b7 = head(r)
    _nh_git(r, "merge", "-q", "--no-edit", "--no-ff", "old-side")
    rc, out = _ns(r, "--diff", f"{b7}..{head(r)}")
    check("⑦上線前開的分支上線後才合進來,舊帳不擋", rc == 0, out[-400:])
    b7b = head(r)
    _nh_git(r, "checkout", "-qb", "new-side")
    _ns_note(r, name="New", body="上線後新寫 `src/a.py:6`")
    _nh_commit(r, "new")
    _nh_git(r, "checkout", "-q", main7)
    _nh_git(r, "merge", "-q", "--no-edit", "--no-ff", "new-side")
    rc, out = _ns(r, "--diff", f"{b7b}..{head(r)}")
    check("⑦對照:上線後開的分支合進來照擋", rc == 1 and "a.py:6" in out, out[-400:])
    # ⑧先寫壞釘法(檔還不在)、後加檔:喚醒也驗釘版本
    r = _ns_repo()
    _ns_note(r, body="見 `src/later.py@HEAD:3`")
    _nh_commit(r, "step1")
    _nh_file(r, "src/later.py", "a = 1\nb = 2\nc = 3\n")
    _ns_stage(r)
    rc, out = _ns(r)
    check("⑧先寫壞釘法、後加檔:喚醒照擋", rc == 1 and "later.py" in out, out[-400:])
    # ⑨合併式歷史(第一個上一版只有幾步、總數超過 200):doctor 照樣只掃最近 200 個
    r = _ns_repo()
    main9 = branch(r)
    _nh_git(r, "checkout", "-qb", "long")
    for i in range(205):
        _nh_git(r, "commit", "-q", "--allow-empty", "--no-verify", "-m", f"e{i}")
    _nh_git(r, "checkout", "-q", main9)
    _nh_git(r, "merge", "-q", "--no-edit", "--no-ff", "long")
    bare9 = Path(tempfile.mkdtemp(prefix="gctl-ns-r3cap-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare9)], capture_output=True)
    _nh_git(r, "remote", "add", "origin", str(bare9))
    _nh_git(r, "push", "-q", "--no-verify", "-u", "origin", main9)
    d = sp.run([sys.executable, GRAPHCTL, "doctor"], cwd=str(r), capture_output=True, text=True)
    check("⑨合併式歷史照樣只掃最近 200 個", "只看遠端最近" in (d.stdout + d.stderr), (d.stdout + d.stderr)[-500:])
    # ⑩doctor 給消費專案的那步:建不成本地 main 也不中斷後面的 note-shape
    m = _load_lumos_inproc()
    r = _ns_repo()
    (r / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (r / ".github" / "workflows" / "x.yml").write_text("name: x\n", encoding="utf-8")
    lines = m._note_shape_doctor_lines(r, r / "docs" / "kg-knowledge", ci=True)
    check("⑩doctor 給的那步建本地 main 失敗也接著跑", any("origin/main || true)" in l for l in lines), str(lines)[-400:])
    # ⑪refcheck:檔已經刪掉,但釘在它還在的那個提交 → 對得上
    r = _ns_repo()
    _nh_file(r, "src/gone.py", "g = 1\n")
    _nh_commit(r, "gone")
    sha = head(r)
    _nh_git(r, "rm", "-q", "src/gone.py")
    _nh_commit(r, "rm")
    q = kb(r) / "Q.md"
    q.write_text(f"---\ntype: system\n---\n# Q\n見 `src/gone.py@{sha[:12]}:1`\n", encoding="utf-8")
    rr = sp.run([sys.executable, GRAPHCTL, "refcheck", str(q), "--repo", str(r), "--json"], capture_output=True, text=True)
    check("⑪refcheck 認已刪檔的歷史釘版本", '"missing": 0' in rr.stdout and '"ok": 1' in rr.stdout, rr.stdout[-300:])


def _pb_remote(root):
    """掛一個本機裸遠端、把目前分支推成 origin/main 並設成 upstream(主線=upstream)。"""
    import subprocess as sp
    bare = Path(tempfile.mkdtemp(prefix="gctl-pb-")) / "r.git"
    sp.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
    _nh_git(root, "remote", "add", "origin", str(bare))
    br = _nh_git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _nh_git(root, "push", "-q", "--no-verify", "origin", f"{br}:main")
    _nh_git(root, "fetch", "-q", "origin")
    _nh_git(root, "branch", "--set-upstream-to=origin/main")
    return br


def t_push_base_zero_or_missing():
    """推送範圍的起點是 40 個 0(新分支首推)或本機找不到(force-push 後的舊頂端)時:頂端已在主線上就沒有新東西、不查;
    不然從跟主線的分岔點算;筆記形狀擋與每支檔有家共用同一支判法(2026-09-28 漏網 ESC-61fc2d87 與它的代碼審)。
    原本兩道閘都回「範圍找不到、跳過」放行;只把 40 個 0 當空樹又會把主線上線後的舊帳當新增誤擋。"""
    print("t_push_base_zero_or_missing")
    zero = "0" * 40
    head = lambda r: _nh_git(r, "rev-parse", "HEAD").stdout.strip()
    # ①②③ 筆記形狀擋
    r = _ns_repo()
    _ns_note(r, body="主線上線後留下的舊帳 `src/a.py:4`")
    _nh_commit(r, "old debt on main (bypassed)")
    _pb_remote(r)
    _nh_git(r, "checkout", "-qb", "old-tag", "HEAD~1")
    rc, out = _ns(r, "--diff", f"{zero}..{head(r)}")
    check("①頂端落後主線(舊提交上的分支或標籤):沒有新東西、不查", rc == 0 and "a.py:4" not in out, out[-400:])
    _nh_git(r, "checkout", "-q", "-")
    rc, out = _ns(r, "--diff", f"{zero}..{head(r)}")
    check("①b 頂端正好等於主線頂端(零提交的新分支或推主線本身):沒有新東西、不查、不拿主線舊帳誤擋,並記一筆 skipped 帳",
          rc == 0 and "a.py:4" not in out and any(e.get("gate") == "note-shape" and e.get("kind") == "skipped" for e in _ns_gov(r)), out[-400:])
    _nh_git(r, "checkout", "-qb", "release-1")
    _ns_note(r, name="New", body="新分支新寫 `src/a.py:6`")
    _nh_commit(r, "new on branch")
    rc, out = _ns(r, "--diff", f"{zero}..{head(r)}")
    check("②新分支有新提交:只查分岔點之後的,擋新寫的、不報主線舊帳", rc == 1 and "a.py:6" in out and "a.py:4" not in out, out[-400:])
    rc, out = _ns(r, "--diff", f"{'1' * 40}..{head(r)}")
    check("③起點在本機找不到(force-push 後的舊頂端):照分岔點查,不放行", rc == 1 and "a.py:6" in out, out[-400:])
    # ④⑤ 每支檔有家
    h = _nh_repo()
    _nh_base(h)
    (h / "scripts" / "hooks").mkdir(parents=True)
    (h / "scripts" / "hooks" / "pre-commit").write_text("#!/bin/bash\nlumos home check --staged\n", encoding="utf-8")
    _nh_commit(h, "裝上這道檢查")
    _pb_remote(h)
    _nh_git(h, "checkout", "-qb", "feat")
    rc, out = _nh_check(h, "--diff", f"{zero}..{head(h)}")
    check("④每支檔有家:新分支沒有新提交時不查,並記一筆 skipped 帳", rc == 0 and any(e.get("gate") == "nodehome-check" and e.get("kind") == "skipped" for e in _ns_gov(h)), out[-400:])
    _nh_file(h, "src/new.py")
    _nh_commit(h, "沒家的新檔")
    rc, out = _nh_check(h, "--diff", f"{zero}..{head(h)}")
    check("⑤每支檔有家:新分支首推的沒家新檔照擋", rc == 1 and "new.py" in out, out[-400:])
    # ⑦ 代碼審那道收到同樣的範圍:不再走 fail-open
    m7 = _load_lumos_inproc()
    v = m7._codeloop_guard_verdict(r, diff_range=f"{zero}..{head(r)}")
    check("⑦代碼審那道:起點 40 個 0 時照分岔點算分級,不走 fail-open", v.get("tier") not in ("unknown", None) and "fail-open" not in str(v.get("reason", "")), str(v)[:300])
    old = _nh_git(r, "rev-parse", "old-tag").stdout.strip()   # 不切分支:上一個呼叫會寫紀錄檔,工作目錄髒了切不過去
    v = m7._codeloop_guard_verdict(r, diff_range=f"{zero}..{old}")
    check("⑦代碼審那道:頂端落後主線時說沒有新東西", v.get("blocked") is False and "主線" in str(v.get("reason", "")), str(v)[:300])
    mt = _nh_git(r, "rev-parse", "main@{upstream}").stdout.strip() or _nh_git(r, "rev-parse", "master@{upstream}").stdout.strip()
    v = m7._codeloop_guard_verdict(r, diff_range=f"{zero}..{mt}")
    check("⑦代碼審那道:頂端正好等於主線頂端時也說沒有新東西,不整庫當新增", v.get("blocked") is False and "主線" in str(v.get("reason", "")), str(v)[:300])
    # ⑧ force-push 改寫主線:推的就是主線、舊頂端找不到 → 照查(r2 通才席:原本「頂端在主線上」恆成立,整批放過)
    f = _ns_repo()
    _ns_note(f, body="乾淨")
    _nh_commit(f, "c1")
    _pb_remote(f)
    _ns_note(f, body="force-push 塞進來的 `src/a.py:6`")
    _nh_git(f, "add", "-A")
    _nh_git(f, "commit", "-q", "--amend", "-m", "c1 rewritten", "--no-verify")
    _nh_git(f, "push", "-q", "--no-verify", "--force", "origin", "HEAD:main")
    _nh_git(f, "fetch", "-q", "origin")
    rc, out = _ns(f, "--diff", f"{'2' * 40}..{head(f)}")
    check("⑧繞過本機掛鉤又 force-push 改寫主線:頂端就是主線頂端,算沒有新東西(存心繞過不在範圍,見 _lens_push_base 說明),記一筆 skipped 帳",
          rc == 0 and any(e.get("gate") == "note-shape" and e.get("kind") == "skipped" for e in _ns_gov(f)), out[-400:])
    # ⑥ doctor 給的那步:原樣把 before 交給工具,命令與說明分行
    m = _load_lumos_inproc()
    (r / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (r / ".github" / "workflows" / "x.yml").write_text("name: x\n", encoding="utf-8")
    lines = m._note_shape_doctor_lines(r, r / "docs" / "kg-knowledge", ci=True)
    msg = next((l for l in lines if "note-shape --diff" in l), "")
    cmd = next((x for x in msg.split("\n") if "- run:" in x), "")
    check("⑥b doctor 給的那步:前一版是空的(pull_request)時補成 40 個 0,不讓整步因格式錯而紅", "github.event.before || '0000000000000000000000000000000000000000'" in cmd, cmd[-300:])
    check("⑥doctor 給的命令那一行只有命令:before 原樣交給工具、不在 shell 裡換、說明另起一行",
          '--diff "${{ github.event.before' in cmd and "case" not in cmd and "(" not in cmd.split("note-shape --diff", 1)[1],
          msg[-600:])

def t_note_shape_acceptance_regressions():
    """上限之外加跑的驗收輪抓到的洞各一條:NFD 檔名的筆記在合併提交、終點不是 HEAD 時照查(git 查詢用原樣路徑);
    「寫的時候這道檢查在不在」看那個提交自己的掛鉤,兩條分支各自裝過也照查;上線前分支帶進來的行,喚醒那條路也不擋;
    喚醒只認指向新程式檔本身的片段(不吃前綴);refcheck 的釘版本不受「現在還在的頂層目錄」過濾。"""
    print("t_note_shape_acceptance_regressions")
    import subprocess as sp, unicodedata
    kb = lambda r: r / "docs" / "kg-knowledge" / "Systems"
    head = lambda r: _nh_git(r, "rev-parse", "HEAD").stdout.strip()
    branch = lambda r: _nh_git(r, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    nfd = unicodedata.normalize("NFD", "ポリシー")
    # ①NFD 檔名筆記:合併提交自己寫的違規照擋
    r = _ns_repo()
    _nh_git(r, "config", "core.precomposeunicode", "false")
    (kb(r) / f"{nfd}.md").write_text("---\ntype: system\n---\n# P\n一\n二\n", encoding="utf-8")
    _nh_commit(r, "nfd")
    b1, m1 = head(r), branch(r)
    _nh_git(r, "checkout", "-qb", "side")
    _nh_file(r, "src/other.py", "y = 1\n")
    _nh_commit(r, "side")
    _nh_git(r, "checkout", "-q", m1)
    _nh_git(r, "merge", "-q", "--no-commit", "--no-ff", "side")
    (kb(r) / f"{nfd}.md").write_text("---\ntype: system\n---\n# P\n一\n二\n合併時新寫 `src/a.py:7`\n", encoding="utf-8")
    _nh_git(r, "add", "-A")
    _nh_git(r, "commit", "-q", "--no-edit", "--no-verify")
    stored = _nh_git(r, "-c", "core.quotepath=false", "ls-files").stdout
    is_merge = len(_nh_git(r, "rev-list", "--parents", "-n1", "HEAD").stdout.split()) == 3
    rc, out = _ns(r, "--diff", f"{b1}..{head(r)}")
    check("①NFD 檔名筆記:合併提交自己寫的違規照擋(現場:存的是 NFD、真的是合併)", nfd in stored and is_merge and rc == 1 and "a.py:7" in out,
          f"stored_nfd={nfd in stored} merge={is_merge} " + out[-400:])
    # ②NFD 檔名筆記:範圍終點不是 HEAD 也照查
    r = _ns_repo()
    _nh_git(r, "config", "core.precomposeunicode", "false")
    b2 = head(r)
    (kb(r) / f"{nfd}.md").write_text("---\ntype: system\n---\n# P\n見 `src/a.py:5`\n", encoding="utf-8")
    _nh_commit(r, "nfd bad")
    t2 = head(r)
    _nh_file(r, "src/later.txt", "x\n")
    _nh_commit(r, "after")
    rc, out = _ns(r, "--diff", f"{b2}..{t2}")
    check("②NFD 檔名筆記:終點不是 HEAD 也照查", head(r) != t2 and rc == 1 and "a.py:5" in out, out[-400:])
    # ③兩條分支各自裝過這道檢查:另一條分支上 --no-verify 寫的違規照擋
    r = _ns_repo(golive=False)
    _nh_file(r, "scripts/hooks/pre-commit", "#!/bin/bash\n")
    _nh_commit(r, "hook")
    pre, m3 = head(r), branch(r)
    marked = "#!/bin/bash\n# " + _NS_HOOK_LINE + "\n"
    _nh_git(r, "checkout", "-qb", "a")
    _nh_file(r, "scripts/hooks/pre-commit", marked)
    _nh_commit(r, "golive on a")
    _nh_git(r, "checkout", "-q", m3)
    _nh_git(r, "merge", "-q", "--no-edit", "--no-ff", "a")
    _nh_git(r, "checkout", "-qb", "bb", pre)
    _nh_file(r, "scripts/hooks/pre-commit", marked)
    _nh_commit(r, "golive on bb")
    _ns_note(r, name="B", body="繞過寫的 `src/a.py:9`")
    _nh_commit(r, "bypass on bb")
    _nh_git(r, "checkout", "-q", m3)
    _nh_git(r, "merge", "-q", "--no-edit", "--no-ff", "bb")
    rc, out = _ns(r, "--diff", f"{pre}..{head(r)}")
    check("③兩條分支各自裝過這道檢查,另一條上繞過寫的違規照擋", rc == 1 and "a.py:9" in out, out[-400:])
    # ④上線前開的分支同時帶進新程式檔與指向它的行,上線後才合進來:喚醒那條路也不擋
    r = _ns_repo(golive=False)
    _nh_file(r, "scripts/hooks/pre-commit", "#!/bin/bash\n")
    _nh_commit(r, "hook")
    m4 = branch(r)
    _nh_git(r, "checkout", "-qb", "old-side")
    _nh_file(r, "src/new.py", "a = 1\nb = 2\n")
    _ns_note(r, name="Old", body="上線前的舊帳 `src/new.py:2`")
    _nh_commit(r, "old")
    _nh_git(r, "checkout", "-q", m4)
    _nh_file(r, "scripts/hooks/pre-commit", "#!/bin/bash\n# " + _NS_HOOK_LINE + "\n")
    _nh_commit(r, "golive")
    b4 = head(r)
    _nh_git(r, "merge", "-q", "--no-edit", "--no-ff", "old-side")
    rc, out = _ns(r, "--diff", f"{b4}..{head(r)}")
    check("④上線前分支帶進新程式檔與指向它的行,喚醒也不擋", rc == 0, out[-400:])
    # ⑤喚醒只認指向新程式檔本身的片段:新增 scripts/run 不喚醒指向 scripts/run.py 的舊行
    r = _ns_repo()
    _nh_file(r, "scripts/run.py", "\n".join(f"v{i} = {i}" for i in range(1, 8)) + "\n")
    _nh_commit(r, "run.py")
    _ns_note(r, body="舊的 `scripts/run.py:5`")
    _nh_commit(r, "left over (bypassed)")
    _nh_file(r, "scripts/run", "#!/bin/sh\necho 1\n")
    _ns_stage(r)
    rc, out = _ns(r)
    check("⑤新增 scripts/run 不把指向 scripts/run.py 的舊行當成喚醒", "喚醒" not in out, out[-400:])
    # ⑥refcheck:整個頂層目錄都刪掉了,釘版本照驗(行號超出要報出來,不是零筆放行)
    r = _ns_repo()
    _nh_file(r, "lib/Foo.cs", "class Foo {}\n")
    _nh_commit(r, "lib")
    sha = head(r)
    _nh_git(r, "rm", "-rq", "lib")
    _nh_commit(r, "rm lib")
    q = kb(r) / "Q.md"
    q.write_text(f"---\ntype: system\n---\n# Q\n見 `lib/Foo.cs@{sha[:12]}:2`\n", encoding="utf-8")
    rr = sp.run([sys.executable, GRAPHCTL, "refcheck", str(q), "--repo", str(r), "--json"], capture_output=True, text=True)
    check("⑥refcheck:頂層目錄刪掉的釘版本照驗(行號超出報出來)", not (r / "lib").exists() and '"out_of_range": 1' in rr.stdout, rr.stdout[-300:])
