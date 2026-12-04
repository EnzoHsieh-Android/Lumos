severity: major

我實跑了五支 `t_honest_*`,四支綠、一支紅。`scripts/lumos` 的邏輯我另外在暫存 repo 走過幾條路徑,沒找到會讓 rc 變、寫帳或留殘留的洞。

1. S2 測試 `t_honest_test_guard_names_unseen_cs` 對自己這份 diff 固定翻紅
severity: major
blocking: 是(該測試是驗收條款 S2 綁定的 `[test:]`,綁定測試閘會逐支真跑,紅了就擋推送)
- **哪個輸入、走到哪一行:** `_TG_SRC_EXTS` 換成含 `.cs`、`test-guard` 文字輸出。
- **紅在哪:** 測試最後一條斷言要求輸出不含 `"沒比過"`。但同一份 diff 把 `_TG_LIMITS` 第一條改成「…的檔會在提醒裡講沒比過」,而 `test-guard` 文字輸出每次都會印出整份 `_TG_LIMITS`。所以輸出裡永遠有「沒比過」,與有沒有唸 `.cs` 無關,斷言恆假。
- **測試檢查的是什麼:** 它不是在驗「提醒行消失」,而是被靜態文字撞上。
- **S2 保護力:** 即使修好,`"沒比過" not in out1` 也沒有獨立判準。換成只認 `"提醒:這次改到"` 才能分辨。
- **重現:** `python3.14 scripts/test_lumos.py -k t_honest_test_guard_names_unseen_cs` 回 `9 passed, 1 failed`,失敗行是 `✗ S2 _TG_SRC_EXTS 換成含 .cs → 不再出現沒看提醒行`。跑 `-k t_honest` 兩次都是 `59 passed, 1 failed`,紅的都是這一條。
- **根因:** 計劃 S6 要求 `_TG_LIMITS` 含「沒比過」,S2 又拿同一個詞當「提醒行已消失」的判準,兩條互撞。
- 引句:「check("S2 _TG_SRC_EXTS 換成含 .cs → 不再出現沒看提醒行", "作弊比對只看" not in out1 and "沒比過" not in out1, out1[-400:])」
- file: `scripts/test_lumos.py:160472`
- file: `scripts/lumos:58140`(`_TG_LIMITS` 在 `cmd_test_guard` 前,含「沒比過」那條)
- **修法:** 斷言改用 `"提醒:這次改到" not in out1`,或只比對 `_unseen_guard_lines` 產生的行,不掃整份輸出。

## 逐鏡頭走查(未發現問題)

- **鏡頭 1,邊界與時間:**
  - 截止時間剛好剩 0 秒:`_unseen_files` 回 `{"files": [], "error": "逾時"}`,不呼叫 git。
  - 新分支首推起點 40 個 0、merge-base 等於 HEAD、頂端已在主線:`_codeloop_unseen_step` 分別回 `git 讀不到`、`None`、`None`,與規格一致。
  - 路徑已 `nfc` 化,`path not in tree` 的比對一致。
  - 純改名只進作弊比對:`mode == "adds"` 要求 `la > 0 or binary`,純改名 0/0 不算選擇點與告警閘。
- **鏡頭 1,資源與衍生資料:**
  - `_UNSEEN_MEMO` 由 `finally` 還原成 None。
  - `last_unseen` 在判定函式開頭清空。
  - `_PLATFORM_ROOT_WARNED` 由 `try/finally` 還原。
  - 所有放行早退路徑都經過 `_CodeloopKg.fin`,擋下時 `on_ok` 不呼叫。
  - 掛勾內的例外全由 `_codeloop_unseen_step` 內的 `try` 接住,不寫治理帳、不改 rc。
- **鏡頭 1,新舊互讀:**
  - `.lumos/config.json` 不存在、最外層不是物件、`profile` 或 `test_profile` 打錯名字、`exts` 含非字串、JSON 壞掉:`_unseen_decl_exts` 都回 None 或被外層 `except` 接住,不唸。
  - 新舊掛鉤與主檔:`提醒` 關鍵字不變,舊掛鉤與新主檔、新掛鉤與舊主檔都照樣轉印。
  - 掛鉤的 `_cl_ok_forward_re` 排在 `set -u` 之後、`REPO_ROOT=… || exit 0` 之前,每條路徑都有值。
- **鏡頭 1,不可逆:** 這段不寫檔、不寫帳。我實跑 `code-loop check` 後,暫存 repo 只多出我自己建的 `.lumos/lint.json`。
- **鏡頭 4,三格口徑:** 用 C# 暫存專案走過一遍:
  - 有增行、終點還在、測試檔排除:`Svc/A.cs`、`Svc/B.cs` 進選擇點格,測試檔 `FooTests.cs` 只進作弊比對格。
  - `lint.json` 宣告了 `cs` 工具:新增告警閘格變空。
  - 數字都對。

## manifest 與圖譜鏡頭

- **manifest(`scripts/lumos:86594` 共享狀態有沒有鎖保護):** 判範圍外、誤報。`_UNSEEN_MEMO` 與 `last_unseen` 是單程序內、單執行緒的狀態,`finally` 已還原,這個 repo 不審兩個程序同寫。
- **Issues/code-loop守衛main-direct盲區:** 沒破壞。`scripts/hooks/pre-push` 只把過濾樣式抽成具名變數、內容一字未改。
- **Systems/bound-tests-gate:** 合約本身沒壞,綁定測試閘本身邏輯沒動。但 S2 綁的測試現在是紅的(見 finding 1),會讓閘判紅。
- **Systems/pitfalls-code-loop:** `_codeloop_guard_verdict` 的 rc 與 blocked 語意沒變,多的只是 `fin` 收尾掛勾與 `last_unseen`。
- **Systems/guard-kill、Systems/design-loop、Systems/lumos-cli-lifecycle、Systems/lumos-cli-read、Systems/測試假綠形態:** 這份 diff 沒動到它們宣稱的行為。
- **residual:** 沒改到 `governance/residual-index.json` 或治理帳的 residual-ask 列,不答。

最高 severity:major;blocking 1 條。

我已刪掉自己的暫存目錄與三份 `gctl-run-*` 現場。
