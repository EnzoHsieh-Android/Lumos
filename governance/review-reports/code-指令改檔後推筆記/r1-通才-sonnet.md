severity: major

### F1 安裝時把合併器輸出改接管線,非 UTF-8 的 Windows 會裝不成或吞掉重新信任提醒
severity: major
blocking: 是
依據: repro: 用 `PYTHONIOENCODING` 模擬 Windows 管線編碼直接跑合併器(家目錄是臨時的,掛鉤檔已先複製進去)
```
# PYTHONIOENCODING=cp1252,輸出接管線
  File ".../scripts/merge-claude-settings.py", line 536, in main
    print(REGISTERED_LINE)
UnicodeEncodeError: 'charmap' codec can't encode characters in position 2-8
rc=1        # 事後 $HOME/.claude/ 只有 hooks/,沒有 settings.json

# PYTHONIOENCODING=cp950,父程序照新寫法用 utf-8 解
rc 0 REGISTERED match: False        # 輸出是亂碼

# PYTHONIOENCODING=utf-8(等同改前接主控台)
  掛鉤註冊有增改
已更新: .../.claude/settings.json
```
引句:「r = subprocess.run(args, stdout=subprocess.PIPE, encoding="utf-8", errors="replace")」

`scripts/lumos` 的 `_sync_global_hooks` 原本讓合併器直接繼承輸出。Windows 主控台下 Python 走 Unicode 寫入,中文印得出來。改接管線後,子程序用系統碼頁編碼(Python 3.14 還沒預設 UTF-8 模式),父程序卻固定用 utf-8 解。

- **英文等 cp1252 機器**:合併器在寫設定檔之前就因印中文而崩潰。`lumos install` 或 `update` 回 `merge-failed`,使用者看到的是「設定檔損毀」,所有掛鉤都沒註冊。
- **繁中 cp950 機器**:設定寫得進去,但畫面是亂碼。`掛鉤註冊有增改` 永遠比不中,Codex 的「要重新信任」提醒不會出現,新掛鉤就一直不生效。

這裡弄壞的是原本能用的安裝,不在「新掛鉤沒驗 Windows」這條限制的範圍。我沒有 Windows 機器,上面是用編碼模擬的;「主控台繼承時印得出來」是依 Python 在 Windows 主控台的行為推定。

最小改法:呼叫合併器時傳 `env=dict(os.environ, PYTHONIOENCODING="utf-8")`。補一題:父程序環境帶 `PYTHONIOENCODING=cp1252` 時,`_sync_global_hooks` 仍回 ok,且提醒照印。

### F2 兩條路的冷卻標記用不同寫法的路徑當鍵,專案路徑含符號連結時同一支檔會重推整份
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/_changedfiles.py:96`
引句:「items = [_claim_item({"tool_name": "Write", "tool_input": {"content": text}}, repo, path, who, mark=False) for path, text in files]」

指令這條路傳進來的 `path` 來自 `find_root`,做過 `os.path.realpath`。編輯工具那條路用 `tool_input.file_path` 原字串算 `_ttl_marker_path`。專案是經符號連結開的時候(例如 macOS 的 `/tmp/...` 對 `/private/tmp/...`),兩邊雜湊不同。

結果是:用 Edit 改 `a.py` 推過一次後,20 分鐘內再用 `sed` 改同一支,整份筆記又推一次。反過來的順序也一樣。這違反計劃「跟編輯工具那條路共用同一份標記」。後果只是多推,所以列 minor。這一條是讀碼推得的,沒有實跑。

最小改法:`_ttl_marker_path` 內先對路徑做 `os.path.realpath` 再雜湊。

### 固定席筆記逐條判
- **`lumos-cli-lifecycle`**:re-inject 合約不受影響,這次沒動注入段。安裝流程本身受 F1 影響。
- **`改檔前推播`**:冷卻改成子代理各一份,是寫明的設計;共用標記受 F2 影響。
- **`測試假綠形態`**:不影響。我看過的新舊考題有現場成立或對照斷言。
- **`測試執行器`**:不影響。新考題檔照既有方式載入,沒改執行器。
- **`bound-tests-gate`、`pitfalls-code-loop`、`guard-kill`、`lumos-cli-read`**:不影響。`scripts/lumos` 的改動只在安裝清單、防護狀態、合併器呼叫和派審附筆記,沒碰這些指令的路徑。
- **只列名的節點**:`lumos-deinit` 依我的推斷不受影響,因為兩支新檔進了 `_GLOBAL_CLAUDE_HOOKS`;`hook逾時預算` 有在 `HOOK_BUDGET` 登記新掛鉤。其餘只列名的節點沒有逐篇打開讀。

### 看過、判為沒問題的重點
- **改檔前掛鉤搬到共用檔的判斷**:副檔名、排除路徑、shebang、判圖譜、解 patch 與原版行為相同。共用檔缺少或太舊時會講沒推成,離開碼 0。
- **防護順序**:`_harden_git_env` 在開任何子程序之前。
- **`_finish_item`、`_rows_to_voice` 的「先不寫記號」路徑**:冷卻標記與決策列記號只在 `mark_sent` 寫;原本編輯那條路的呼叫形狀沒變。
- **派審附筆記的修正**:`_lens_hunks_base_ranges` 只有一個呼叫者,回 `None` 有接住,會標成部分附上,不再印 0。
- **考題改動**:`test_098` 放寬的那條只准 `command-notes-hook.py` 載 `impact-hook.py`;計數類斷言的增量對得上新增的列。
- **實跑**:`python3.14 scripts/test_lumos.py -k cmdpush_old_lumos` 結果 20 passed、0 failed。其他考題沒有跑。
- **表態記錄**:五題裡我沒有找到能推翻的,但也沒有逐題重驗。

自己的實驗資料夾已用指定的整行指令刪掉。

總結:一條會擋住非 UTF-8 Windows 安裝的 major(F1),一條重推的 minor(F2);沒有資安發現。
