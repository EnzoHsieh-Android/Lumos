severity: minor

資安席 r2 報告。我讀了整份 r2-snapshot.patch 的掛鉤(`scripts/hooks/pre-push`)、`scripts/lumos` 的 `hook-api` 與 `push-summary`,以及測試檔的新增行。沒有開臨時目錄重現,也沒有設任何 `LUMOS_SKIP_*`。我是靜態讀碼,加上 `git grep` 比對 `scripts/lumos` 現行程式。

## 發現

1. 握手只判版本下限,不判相容性。
   - 誰:使用者本人或照常操作的 AI。
   - 從哪:在主目錄掛鉤落後、工作樹的 `scripts/lumos` 比掛鉤新的狀態下,照常 `git push`。
   - 送什麼:一般推送。要成立,還得先有一次 lumos 改動把掛鉤帶的某個旗標改名或移除,但不加 `_HOOK_API_VERSION`。
   - 拿到什麼:握手過了(版本大於等於 1)。被改掉旗標的那道閘回 2,掛鉤把非 1 非 0 的回傳碼記成 `skipped` 並放行,原本會擋的閘被意外放行。
   - 為什麼只能標推論:現在掛鉤和 lumos 都是第 1 版,今天沒有實際缺口。目前也只有「掛鉤要求更多」這個方向有測試守(`t_prepush_hook_api_flags_pinned`),「lumos 拿掉掛鉤在用的東西」這個方向沒有。我沒有重現,所以標 ⚠ 推論。
   - 引句:「-ge "$_PP_HOOK_API_MIN" ]] && _ha_ok=1」
severity: minor
   - blocking: 否
   - file: `scripts/hooks/pre-push:392`

## 逐類結果

**①提示注入:已看,無。**
- 握手輸出只拿第一行,先去掉 `[[:cntrl:]]`、再截 120 字才印到終端。
- `push-summary` 印的閘名、ref、一句都過 `_esc_clean`,它會清 C0/DEL/C1 和雙向覆寫字元。
- git 的 ref 名本身不能帶控制字元。
- 沒有新的外來文字進到派工詞或 hook 附加段。

**②讀寫與執行越界:已看,無新增。**
- 擋下檔放在 `mktemp -d` 建的 `$_PP_TMP` 裡,建不出來就整次擋下,EXIT 陷阱會清。
- `--blocks-file` 只是 `push-summary` 的讀取入口,印出來的只有認得形狀的行,內容有消毒。
- 測試檔裡沒有真實憑證,也沒有 `shell=True` 或 `os.system`。`example.invalid` 是假網址。`rmtree` 用在測試自己建的臨時目錄。
- 掛鉤執行工作樹的 `scripts/lumos`,所以分支作者能偽造 `LUMOS-HOOK-API: 1`。這是既有的「掛鉤執行 repo 自己的程式」邊界,不是這次 diff 新增的,也屬於刻意偽造。

**③非刻意、一步就能繞過的守衛:已看,握手本身安全,只有上面那條推論。**

- **握手失敗一律擋下。** 三種情況都 `exit 1`:lumos 回 2、輸出格式不對、其他非零。
  - 舊 lumos 沒有 `hook-api` 子命令,回 2,擋下。
  - 輸出被別的東西污染(多印一行、BOM、`PYTHONPATH` 殘留拖垮 import),都會變成第一行對不上或離開碼非零,同樣擋下,不會放行。
  - 這幾個狀態只會誤擋,不會誤放。
  - 離開碼 128 以上走 `pp_stop_if_signaled`,Ctrl-C 不會變成放行。
  - `10#` 處理了前導零,9 位數字不會讓 bash 算術溢位。
- **擋下回 0 的路徑沒有找到。** `exit 1` 只看記憶體裡的 `_PP_BLOCKED`。
  - 擋下檔寫失敗、形狀不對、被 `push-summary` 讀成空,都不影響結果。
  - `push-summary` 回非零只多印一行,不改擋不擋。
  - 訊號殺掉(128 以上)會停下。
  - 全部擋下檔形狀在 `push-summary` 裡最多造成顯示不準,`n = max(--count, 檔內 blocked 行數)`,所以不會把有擋下印成「沒有擋下」。
- **`have_vault` 的判法跟 `scripts/lumos` 的 `_vault_in` 一致。**
  - 兩邊的候選規則相同:`docs/*-knowledge`、`docs/knowledge`、根目錄有 `MOC/` 加 `Verification/` 或 `Systems/`。
  - `spec-gate` 在沒有知識庫時被跳過,等同它原本回 2 後被記為這次沒檢查,所以沒有放寬。
  - 我只查到 `--vault` 全域參數和 `find_vault`(從 cwd 往上找),沒有環境變數(`LUMOS_VAULT`)或設定檔另指知識庫位置,掛鉤的判法沒有漏掉的來源。
- **`push-summary` 讀到空檔或沒有任何四欄行時**,印「沒有閘留下結果」並回 0,不會講成「沒有閘擋下」。這只影響顯示,不改放行。

## 最高嚴重度

總結:最高嚴重度 minor(只有 1 條,標為推論)
