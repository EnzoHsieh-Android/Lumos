severity: minor

我在副本(已刪)裡跑了這些,都過:`t_cs_restore_build_hint`(4 條)、`csharp_t4_recon_shape`(32 條)、`cs_ledger` 三支(29 條)、dotnet 實跑 `csharp_t4_recon_dotnet`(15 條)。dotnet 實跑裡正確版與十二種埋錯版各自紅的性質,都恰好等於預期值表。沒有 blocker 或 major。

## Findings

### 還原失敗的提示放在輸出開頭,實跑測試只印尾端 800 字,提示可能看不到
severity: minor
blocking: 否
引句:「hint = _CS_RESTORE_HINT + "\n" if step == "還原失敗" else ""」
佐證:`scripts/test_lumos.py:121971`;呼叫端 `scripts/test_lumos.py:122220` 的 `check(..., out[-800:])`
- 問題:`_cs_restore_build` 把提示接在輸出最前面,但 dotnet 實跑那條失敗訊息只印 `out[-800:]`。還原失敗的輸出一長,開頭的提示就被截掉,人看不到「多半是離線」。
- 實測:我造了一個連不上 NuGet 的專案,輸出只有 539 字,還印得出提示。真的離線時 NU1301 會重試多次,加上長路徑,通常會超過 800 字。
- 測試缺口:`t_cs_restore_build_hint` 用假 dotnet 只吐一行 `boom`,而且只看 `out[:200]`,測不到長輸出被截尾這條路徑。
- 建議:把提示放進 `st` 的標籤或 check 訊息(例如 `還原失敗(多半是離線…)`),或呼叫端改印 `out[:300] + out[-500:]`。
- 補充:`找不到 dotnet` 與逾時兩條還原失敗路徑也沒測。把逾時那條的提示拿掉,測試照綠。

### `t_cs_restore_build_hint` 結尾恢復 PATH 的寫法
severity: minor
blocking: 否
引句:「os.environ["PATH"] = old」
佐證:`scripts/test_lumos.py:122189`
- 例外有 `try/finally` 保護。本 repo 內有多處同樣改 PATH 的前例,測試也是分片、各自開子程序跑,不會平行互踩。
- 唯一的小缺口:原本若沒有 PATH,`old` 是空字串,結尾會把 PATH 設成空字串,而不是刪掉它。實務上不會發生,記一筆即可。

## 檢查範圍
- `_t4_section` 改呼叫 `_cssec_md_section`:圍欄裡的 `##` 行不再截斷一節,新增的「框內 ## 行不截斷」案例退回舊寫法就會紅。T4 是檔尾最後一節,切到檔尾沒問題。
- `_cs_dotnet_env` 抽出後,`_arch_tpl_cs_dotnet_test` 移除了 `import os`,函式內已沒有其他 `os.` 用法,環境內容與原本逐字一致。
- 形狀測試新增的改壞案例各自點名,另加了「改壞有套上」的保險檢查。
- 觸發字:`\bDebit` 前邊界讓 `IsDebit` 不亮,`Balance`、`Refund` 不亮,400 行一般寫法不亮。`Settlement`、`Reversal` 比較寬,但這是計劃明寫的取捨。
- 證據只收測試:寫側(`dispositions` 回 rc2)與讀側(`code-loop check` 讀帳)兩邊都有測試,各題分別驗證。
- 範本 C#:對 L00 到 L05、R01、R02、產生器邊界、容差等於與大於的方向逐條讀過。dotnet 實跑也印證各性質抓得到它宣稱的錯。
- 資料狀態五問:本改動沒有存檔格式、遷移或不可逆操作,不適用。

最高等級:minor
