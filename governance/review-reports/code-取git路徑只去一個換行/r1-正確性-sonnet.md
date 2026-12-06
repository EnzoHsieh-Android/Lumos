severity: minor

白話:這次把取 git 路徑「只去一個換行」的修法逐處走過一遍,主要行為都對。我只找到三條輕微問題,都不擋推送。

## F1 目錄名以 `\r` 結尾或含 `\r` 時,四支掛鉤仍算出不存在的根
severity: minor
blocking: 否
引句:「return r.stdout.removesuffix("\n") or None」
- 輸入:git repo 目錄名 `h\r`(或 `a\rb`)。
- 走到:四支掛鉤都用 `subprocess.run(..., text=True)`,Python 的 universal newlines 會把輸出的 `\r\n` 轉成 `\n`、中間的 `\r` 也轉成 `\n`。
- 結果:`removesuffix("\n")` 之後,`h\r` 變成 `.../h`,`a\rb` 變成 `.../a\nb`。這跟原本被修的「多吃字」是同一類壞法,只是換成 `\r`。
- 實測:四支掛鉤 `_repo_root`(開場提醒與 CI 狀態)、`_root_from_cwd`、`_repo_top` 都回錯,`h\r` 只剩 `.../h`。目錄名 `h\n`、`h\n\n`、`h `、`h  \n`、`h\t`、一般目錄全部正確。
- `scripts/lumos` 的 `_lens_git` 同樣用 text 模式,所以主程式那邊會有同樣的問題。
- 修法:改用 `text=False` 取位元組,或加 `newline=""`。
- 這不影響本次要修的「換行或空白結尾」。

## F2 新守衛 `_git_path_strip_sites` 有幾種寫法會漏掉,repo 裡目前都不存在
severity: minor
blocking: 否
引句:「pairs = [(nm, _gp_flag_call(v)) for nm in _gp_names(t)]」
- 我用 ast 抽出守衛函式,對假想寫法試跑,下面幾種都沒被點到(回 False):
  - `out = r.stdout; out.strip()`(先存成別的名字再 strip)。
  - `[:-1]`。
  - `str.strip(r.stdout)`。
  - `.partition("\n")[0]`。
  - `re.sub`。
  - 旗標放在變數或 `*F` 裡再傳進去。
  - `with run(...) as r:` 綁的名字(守衛刻意不算)。
  - 條件分支裡把 `r` 改綁成別的查詢,之後才 strip。
  - 存進 dict 再取出來 strip。
- 這些在 `scripts/lumos` 和 `scripts/hooks/claude/*.py` 裡一處都沒有。我對真檔跑守衛,結果是 0 筆,與它宣稱的一致。
- 反向驗證:我把 11 個被改的取用點(5 處在 scripts/lumos、6 處在掛鉤)逐一在記憶體裡改回 strip/rstrip,守衛每處都點得到,守衛有效。
- 「`out = r.stdout` 再 strip」是最可能出現的新寫法,但目前不存在,所以判 minor。

## F3 守衛會把「旗標呼叫綁的名字」上的 `.stderr.strip()` 也當成違規
severity: minor
blocking: 否
引句:「prev = [b for b in binds if b[1] == r.id and b[0] <= (n.lineno, n.col_offset)]」
- `_gp_hit` 只看接收者的源頭是不是路徑旗標呼叫,沒限制是 `.stdout`。
- 輸入:`probe = run([... "--absolute-git-dir"]); raise X(probe.stderr.strip()[:120])`。
- 實測:守衛對 `scripts/scenario_probe.py:711` 的 `probe.stderr.strip()` 回報命中。那支檔現在不在掃描範圍,所以平時看不到。
- 如果之後在被掃的檔裡寫出這種錯誤訊息整形,推送閘會誤擋,只能改寫或加例外。

---

## 本案特定鏡頭

**a. 四支掛鉤取根(附實測)**
- 我在臨時目錄造了目錄名 `h\n`、`h\n\n`、`h `、`h  \n`、`h\t`、`plain`,各建 `sub/`,在子目錄裡載入掛鉤呼叫取根函式。
- `lumos-entry-hook._repo_root`、`ci-status-hook._repo_root`、`_hookevent._root_from_cwd`、`check-graph-sync._repo_top` 在上述目錄名都等於 `os.path.realpath` 後的正確根,已避開 macOS 的 `/tmp` 到 `/private/tmp` 捷徑。
- 不在 git repo 裡:前三支回 None,`_repo_top` 照設計退回 `project_root`,`ci-status-hook._repo_root` 回 None。
- 唯一的例外是 F1 的 `\r`。
- `impact-hook` 的 `_common` 我另造裸庫 `b\n` 與 `b ` 各加兩個 worktree,呼叫 `_sibling_worktree_root`。兩個都正確認出同一個 repo 的另一個 worktree。
- 一般 repo 的 `--git-common-dir` 結尾固定是 `.git`,所以 strip 與 removesuffix 結果相同,只有裸庫才看得出差別。

**b. `_wt_changed_nofilter` 兩份複本**
- 我用 ast 取出 `scripts/lumos` 與 `scripts/hooks/claude/check-graph-sync.py` 兩份的完整原始碼,比對結果完全相同(6536 字)。
- `-k nofilter_verbatim` 是對這兩份函式整段原始碼比一字不差,每支檔恰好一個定義,所以兩份漂移會紅。
- 這次改的 `--git-path index` 結尾一定是 `index`,新舊寫法行為其實相同,只在帳面上統一。
- 同一函式裡還混著 `t[:-1] if t.endswith(b"\n")` 與 `removesuffix(b"\n")` 兩種寫法,只是風格不同,不影響正確性。

**c. 新守衛的召回與誤報**
- 對真實的 scripts/lumos 與 hooks/claude,守衛都回 0 筆。
- 我另外掃了 repo 的 `scripts/scenario_probe.py`(不在守衛掃描範圍):
  - `probe.stdout.strip()` 對 `--absolute-git-dir`。因為輸出結尾固定是 `.git`,實測目錄 `h\n` 時結果不變,無行為差別。
  - `probe.stdout.splitlines()` 對三個旗標,但它的 `work` 是工具自己建的暫存副本,名字不含換行,所以也無風險。
- `scripts/hooks/claude/bypass-ask-hook.py` 的 `_git_out` 包裝函式對所有輸出 strip,呼叫端傳 `--git-common-dir`。守衛看不到包裝函式內部,議題檔已寫明刻意不改,理由合理。
- 檢查的 repo 內路徑旗標取用點:`scripts/lumos` 約 30 處已全過 `_git_line`;shell 掛鉤用命令替換,議題已劃在範圍外。
- 結論:沒有找到「真實在 repo 裡、會讓守衛照綠的漏網取用點」,所以不到 major。

## 其他檢查
- 我跑了四組測試:`-k nofilter_verbatim`(7 通過)、`-k git_path_strip_guard`(19 通過)、`-k hooks_git_root_keeps`(5 通過)、`-k git_toplevel_keeps_dir`(12 通過)。
- `_lens_git` 回字串,`_lint_wt_git` 回位元組。`_git_line` 兩種都收,`os.fsdecode(_git_line(g.stdout))` 型別沒問題。
- git 失敗(returncode≠0)時,新寫法與舊寫法一致:`_events_root`、`_note_reread_git`、ci/entry 掛鉤都會退回原根或 None。
- `lumos anchor verify` 目前失敗,理由是 6 個驗證器檔(5 支掛鉤加 `scripts/test_lumos.py`)跟基準線不同:
  - 這是流程閘,不是程式缺陷。
  - 推送前要由使用者核可後跑 `lumos anchor approve`。
  - 差異檔只列了 5 支掛鉤中的 4 支加 `lumos-entry-hook.py`,報告裡的數字以我實際跑的輸出為準。

## 圖譜固定席
- **`Systems/lumos-cli-lifecycle.md`(★INVARIANT★ re-inject 只覆蓋 sentinel 內)**:不影響。這份 diff 只改取 git 路徑的去尾,沒碰 re-inject 的寫入邏輯;新增的 WHY 行綁的測試 `t_git_path_strip_guard_cases` 存在且綠。
- **`Systems/lumos-cli-read.md`(★INVARIANT★ search 排除 superseded)**:不影響。diff 沒動 search 濾網。
- **`Systems/測試假綠形態.md`(★INVARIANT★ 還原翻紅釘要有前置斷言)**:新測試 `t_hooks_git_root_keeps_dir_name_trailing_newline` 有 `★前置★ git 印的根是 'h\n' 加一個換行`,符合。我把四處掛鉤改回 strip,新取根會回 `.../h`,行為測試與守衛都會翻紅。
- **`掛鉤存活事件.md` / `CI回流開場提醒.md` / `改檔前推播.md` / `graph-sync-coverage.md`**:新增的 PITFALL 行描述與程式一致。
  - `改檔前推播.md` 那行 `[test:t_git_toplevel_keeps_dir_name_trailing_newline]` 其實只是靜態掃描。`impact-hook._common` 沒有行為測試,我用實測補了,結果正確。
  - `graph-sync-coverage.md` 那行也只有 `_repo_top` 有行為測試;`--git-path index` 在實務上無差別。這兩處的測試綁定偏弱,但改壞時靜態守衛會紅,所以不升級。
- **殘留段**:鏡頭算不出來。diff 裡只有 `docs/.governance-log.jsonl` 新增的 3 行(1 行 anchor 擋下、2 行 delguard timeout),沒有新的殘留決策。這次沒有換編號重問或換代理的跡象。

## manifest 判定
只附 py 事件迴圈題:這次沒有 async def,不適用。

## 角色卡(後端卡)
- **be-api-compat**:不適用。掛鉤的輸出型別(`Path` 或 `None`)和呼叫端介面都不變,沒有對外 API 欄位改動。
- **be-authz**:`impact-hook._sibling_worktree_root` 用 `--git-common-dir` 判斷是不是同一個 repo。新舊寫法在兩邊用同一規則處理,沒有放寬信任,也沒有把兩個不同 repo 誤判成相同。我另外實測裸庫 `b\n` 與 `b `,仍只認同一 repo 的 worktree。

全份最高:minor
