severity: minor

我逐行讀了 diff 與周邊函式,並用 .NET 9.0.117 在臨時 repo 實跑修前(de7bdb399)與修後兩版 `lint-new`,另外在 scripts/ 的複本上做了改壞實驗。沒有 major 或 blocker。有一條 minor,另有幾項沒列成 finding 的觀察。

## Finding

### C1 `--out-dir` 路徑含等號時,整條 C# 閘從「擋下」變成「沒檢查到」(環境類)
severity: minor
blocking: 否
引句:「_DOTNET_SARIF_BAD_CHARS = (",", ";", "%", "=")」
file: `scripts/lumos:70567`(`_DOTNET_SARIF_BAD_CHARS` 與 `cmd_dotnet_sarif` 開頭的檢查);閘自建報告資料夾在 `scripts/lumos:47990` 附近的 `_lint_project_side`(行號為約略值)。

失敗場景:
- 閘在系統暫存區建報告資料夾,所以環境變數 `TMPDIR` 含 `=` 時,轉接指令一開始就回 2、不跑 `dotnet`。
- 閘讀不到任何報告,記成環境類。
- 我確認 `=` 確實會讓建置紀錄檔沒寫出來:修前版在 `o=eq` 資料夾下合成檔只剩 `LUMOS-BUILD-FAILED`,在沒有 `=` 的資料夾下是 `GEN001` 加 `MSB3073`。但編譯器報告不受影響。

同一案例的修前與修後,repo 與第①題的 r1 相同(`Lib/Foo.cs` 被建置前步驟報錯),`TMPDIR=<含 = 的路徑>`:
- 修前:狀態 blocked,新增 1 條 `LUMOS-BUILD-FAILED`,另列沒檢查 `Lib/Foo.cs`。
- 修後:狀態 env-unavailable、退出碼 3,輸出「沒跑:…現在那一版沒有產出任何報告…擋下:--out-dir 的路徑含…等號」。計劃把環境類寫成自動放行。

評估:
- 計劃與 SKILL.md 都寫了這個行為,`TMPDIR` 含 `=` 也很少見,所以只列 minor。
- 但這是把「降級但仍擋」換成「整條不擋」。`,`、`;`、`%` 會破壞編譯器報告,所以擋下合理。`=` 只會讓建置紀錄檔落空,擋下是否划算沒有被評估過,而且我沒找到測試守「閘自建資料夾含 `=` 時的結果」。
- 一個方向:對閘自己建的資料夾,把含這些字元的路徑改建在別處(例如 `/tmp` 底下),不要回 2。

## 三問

**①原問題的修復有行為證據嗎?有。**

- 節點編號(①):
  - 案例:6 個專案、每個都在建置前印 `tool.sh : error 5: weird failure` 後失敗,兩邊相同,只改 `P3/A.cs`。
  - 修前:跑兩次都擋下,新增的是 `LUMOS-BUILD-ERROR` 帶 `4:6>`、`6:6>`、`5:6>` 這類編號,每次是不同的專案。
  - 修後:跑三次都是 not-checked、新增 0 條,只列 `P3/A.cs` 沒被涵蓋。
- 沒被涵蓋的檔上的 error(②):
  - 案例:`Lib/Lib.csproj` 建置前用 Exec 輸出 `Foo.cs(2,1): error GEN001`,另一個獨立專案正常,只改 `Lib/Foo.cs`。
  - 修前:只擋 `MSB3073`,GEN001 被丟掉。
  - 修後:新增兩條,`Lib/Foo.cs:2 [GEN001]` 與 `MSB3073`,另列沒檢查 `Lib/Foo.cs`。
- 放行:對這兩條各跑 `lint-waive` 後,輸出剩 not-checked(退出碼 3),放行指紋對這種連帶錯誤有效。
- 改壞實驗(在 scripts 複本,用 `-k t_cs_gate_project_cross_file_errors`,原版 30 項全過):
  - 把 warning 也收進連帶錯誤,「只有 warning」那項紅。
  - 只收現在那一邊(不收改動前那邊),「改動前也有同一條」那項紅。

**②修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?成立。**

- 重複計數:`_lint_project_keep` 讓 claims 與 cross 以「檔是否在 scan」互斥。`_lint_project_collect` 只處理 claims,所以新塞進 x 的結果不會和 cross 重複(控制組測試也有,只列一次)。
- 改名:`keep` 先把改動前那邊的檔換成現在路徑,collect 再比對 skip,所以改名成立。實測 `Foo.cs` 改成 `Foo2.cs`、`gen.fail` 指向新檔名時,GEN001 因改名對應而抵掉,只剩訊息裡含檔名的 `MSB3073`(兩邊字面不同,屬已知限制)。
- 只有一邊沒被涵蓋(只有改動前那邊沒涵蓋,或兩邊都沒涵蓋):以測試與實跑檢視均無問題。
- 多條整專案命令:skip 以同副檔名所有活著命令的涵蓋清單聯集算,x 各 job 相加,行為與既有 cross 對稱。
- 起點是空樹:`xbase` 為空,現在那邊的 error 全算新增,與 S15 一致。
- 其他呼叫端:`_lint_project_collect` 只有 `_lint_project_settle` 一個呼叫端;`_dotnet_build_log_line` 只有 `_dotnet_build_log_items` 一個呼叫端。
- 顯示、放行、events、JSON:新增清單的指紋用弱身分(規則加檔加訊息),不含行號,所以改到的檔行號位移不影響比對。`--json` 同時帶 `uncovered`。events 的 `uncovered` 數量不變。
- 節點編號正則:
  - 先 `strip()` 再去 `^\d+(?::\d+)?>`。Windows 路徑(`C:\`)、行中間的 `step 3>` 與其他行首都不受影響。
  - 修前會留編號的行,修後去掉。
  - 修前能認的行,認得或認不得的結果不變。我用 12 個樣本比對兩版,只有「看不懂的行」的訊息改變(去掉編號),「認得的行」沒變。
- 新舊版互讀:報告資料夾沒有格式改動,舊版寫的資料夾新版可讀。放行檔指紋只對帶節點編號的 `LUMOS-BUILD-ERROR` 失效,那種指紋本來每次都不同。
- 寫到一半:這次修補沒有新增檔案寫入路徑。

**③你新發現的同一案例在修前、修後各是什麼結果?**

- C1:修前 blocked,修後 env-unavailable。
- 沒列成 finding 的觀察:
  - 去掉節點編號後行首若還有空白,訊息會留空白(例:`5>  x` 變成 `  x`)。真實 .NET 9 紀錄的編號後沒有空白(我看過 od 輸出),所以給不出具體失敗場景。
  - `5>5>x` 只去一層。
  - 去重鍵不含節點編號,兩個專案如果印出完全相同又沒有 `[專案檔]` 後綴的看不懂行,現在會合併成一條。MSBuild 層錯誤都帶 `[專案檔]`,我沒能構造出現實案例。

沒驗到的範圍:`CustomAfterMicrosoftCommonTargets` 衝突;`.cshtml`、`.razor` 的連帶錯誤與②的交互(沒實跑);真專案(LandmarkMember)複本;全套測試(只跑了 `-k t_cs_gate_project_cross_file_errors`)。

我的臨時目錄已用指定的字面指令刪除。
