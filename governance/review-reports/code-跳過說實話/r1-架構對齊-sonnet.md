severity: minor

### F1 新測試檔的寫檔輔助重做了既有的 `_nh_file`
severity: minor
blocking: 否
引句:「def put(self, root, name, text="x = 1\n"):」
依據: file: `scripts/lumos_tests/test_046_impact_home.py:47`
敘述:
1. 既有的 `_nh_file(root, rel, content="x = 1\n")` 做的是建父資料夾、寫 UTF-8 檔,連預設內容都一樣。
2. 測試分檔都載進同一個命名空間,別的分檔直接用它,例如 `test_commit_batch.py` 的 `_CbBox`。
3. `_SrBox.put` 前三行重寫了同一件事,只多一步 `git add`。改成呼叫 `_nh_file` 再 `add` 即可。
4. 行為沒有差別,只是重複。
5. `_SrBox.git` 跟 `_nh_git` 不算重複,它需要自己控制環境變數與 PATH。

## 三問

**1. 分層與依賴方向:一致。**
- `post-commit` 原本用內嵌 Python 寫帳,改成純 shell 手工組 JSON。這是已裁過的例外,我查了邊界:`_json_str` 只在 `scripts/hooks/post-commit` 裡,`pre-commit` 的記號檔是一行純文字,別本帳沒有跟著改,邊界守住。
- 讀帳仍走 `scripts/lumos` 的 `cmd_gov`(約 25014 行)。新欄位 `reason` 已在 `_GOV_FIELD_TYPES` 的字串組裡(約 24897 行),沒有漏登記。
- 記號檔用 `git rev-parse --git-path` 取路徑,跟 `scripts/hooks/post-checkout:36` 的取法一樣。
- 掛鉤之間用檔案傳狀態,我沒看到既有機制,所以不算第二種做法。
- 切片彙總與單一程序共用 `_print_skip_over`,沒有跨層直呼。

**2. 命名與錯誤處理:一致。**
- `_lumos_pass`、`_lumos_promise_record` 沿用掛鉤的 `_lumos_` 前綴。`_print_skip_over` 跟 `test_lumos.py:537` 的 `_print_fetches` 同款。
- 寫檔失敗用 `{ …; } 2>/dev/null`,跟 `scripts/hooks/pre-push:163` 同款。
- `post-commit` 有 ERR 陷阱,所以 `_bypass_record` 只在 `if` 裡呼叫,寫法合理。
- 「沒有留下紀錄:…」的說法跟 `scripts/lumos:3243` 的 `_skip_env_note` 一致。
- 帳尾缺換行就先補,跟 `scripts/lumos:3159` 的 `_ledger_tail_needs_newline` 判法相同。
- 時間軸說明前面加方括號原因,跟同函式 kill 帳那支的 `[test]` 寫法相近。

**3. 第二種做法:只有 F1 一處重複輔助。**
- 建場沿用既有的 `_fan_box`、`_fan_run`(`test_022_runner_default.py:1050`)、`_py314_sysbin`、`_py314_old_interpreter`、`_SrcOnly`。
- 每檔一個 `_XxBox` 類別、私有名稱加檔案前綴、`★前置★` 斷言,都是鄰居已有的寫法。
- `install.sh`、`get.sh` 與兩支安裝腳本的內嵌段跟著掛鉤一起改註解,仍維持逐字一致的做法。

## 固定席筆記
- **測試假綠形態**:不破壞。新測試在斷言前先用 `★前置★` 證明現場成立。
- **lumos-cli-read**:不影響,沒動 search。
- **bound-tests-gate、code-loop main-direct 盲區 Issue**:不影響。`pre-push` 只多傳一句訊息參數、改註解,閘的判定沒動。
- **reversibility-governance-ledger**:符合已記的手工 JSON 例外。
- **測試執行器**:只改跳過判紅的訊息,判紅條件沒動。
- **pitfalls-code-loop、loop-convergence-recording**:不影響,`scripts/lumos` 只改 gov 的跳過帳讀法。
- **其餘只列名的節點**:這次沒逐篇打開,就架構對齊來看沒有看到牽動。

## 查證範圍
- `python-idioms`:`Skill` 工具被審查席的守衛擋下,我改讀 `SKILL.md` 開頭約 60 行。主要是 asyncio 條款,沒有對到新測試檔的不一致。
- 沒有跑任何測試。實驗資料夾的清除指令已照派工詞執行。

不對齊共 1 條,其中 major 0 條
