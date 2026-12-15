severity: major

我逐 hunk 讀完 diff，也跑了 `python3.14 scripts/test_lumos.py -k test_tools`（111 條全過）。另外在臨時副本上做了兩次改壞實驗，並用臨時 repo 走了三條路徑：C# 專案、被註解掉的相依、choice-kill 分份平行。

## F1 C# 的「專案已經有就不提」整條路徑沒有任何測試，改壞兩處測試都照綠
severity: major
blocking: 是
引句:「return any(base.endswith(q[1:]) if q.startswith("*") else base == q for q in pats)」
file: `scripts/lumos:75800`（`_test_tools_is_build`）、`scripts/lumos:75833`（`_TestToolsScan.has`）

這兩處是「專案已經有這個工具就不提」的判法。建議表檔頭明寫 `have` 不分大小寫，C# 的 `have` 值又全帶大寫（`Testcontainers`、`NSubstitute`、`Microsoft.AspNetCore.Mvc.Testing` 等）。C# 的建置檔也只靠萬用字元 `*.csproj` 才認得到。

測試裡所有「已經有」的案例都是 Kotlin，建置檔名是 `build.gradle.kts` 精確比對，`have` 值也全是小寫。

**改壞 A**：把 `has` 裡的 `h.lower() in text` 改成 `h in text`。
- 受影響的測試：`t_test_tools_cmd_file`、`t_test_tools_bounds`、`t_test_tools_cmd_edges`、`t_test_tools_situation_rule_hint` 全過。
- 我的臨時副本沒有跑通 choice-kill 兩個測試（缺選擇點自檢程式），它們這次沒有驗到；它們用的 `have` 也是小寫。

**改壞 B**：把 `_test_tools_is_build` 改成只比 `base == q`。
- 受影響的測試：`t_test_tools_cmd_file`、`t_test_tools_bounds`、`t_test_tools_cmd_edges`、`t_test_tools_situation_rule_hint`、`t_test_tools_data_format` 全過。

**重現**：臨時 repo 有 `Svc.cs`（內文含 `SqlConnection`）和 `A.csproj`（含 `Testcontainers.MsSql`）。呼叫 `_test_tools_brief(root, [("Svc.cs", 1)])`。
- 原碼回 `[]`，也就是不提。
- 改壞 A 或改壞 B 後，都會印出「C#/.NET · 資料庫存取…優先:Testcontainers」，也就是專案已有仍照提。

涵蓋 C# 的測試只有表格解析，沒有任何一條跑到 C# 的檔案認棧、建置檔讀取或 `have` 比對。

## F2 被註解掉的相依會被當成專案已有
severity: minor
blocking: 否
引句:「return any(h.lower() in text for h in tool["have"])」
file: `scripts/lumos:75833`

`build_text` 把整份建置檔轉小寫後做子字串比對，沒有剝掉註解。

**重現**：`app/build.gradle.kts` 內容只有 `// testImplementation("org.robolectric:robolectric:4.18.1")`，`K.kt` 含 `@Composable`。呼叫 `_test_tools_brief` 回 `[]`，也就是專案其實沒有 Robolectric 卻不提。

同一個機制也有反向的例子。C# 的 fake-data 情境把 `Bogus` 列進 `have`，只要建置檔出現 `bogus` 這幾個字，整個情境就被當成「已有工具」而不提，雖然 Bogus 的 `solves` 欄位自己寫著它不解「寫不出測試」。這只影響建議的準確度，不影響回傳碼。

## F3 分份平行時，主程序的建議可能漏算「換過候選」的存活行
severity: minor
blocking: 否（⚠ 未能重現，已降級）
引句:「_choice_kill_survivor_list(rr, ck["at_sha"], ck["res"], ck["guard"], ck["blobs"], keep=keep)」
file: `scripts/lumos:95784`，對照 `scripts/lumos:95962-95964`

單份路徑特地用 `now`（plan_of 裡換候選後的壞法）重算 `lines`，注解說不這樣做會對不上。主程序卻傳未換過的 `ck["res"]`。

這次改動把建議改成用 `every`（帳上全部存活行，含各份跑過的行）。`_choice_layer_survivors` 走 `_choice_disposition`：存活而且不是依覆蓋判的，只要帳上 `new_sha` 和傳入的不同，就回 None。

預期場景：平行跑、沒開覆蓋、某行第一個候選編不過、換到第二個候選後存活。這一行在主程序會被排除，建議的「存活 N 行」少算，最壞整段不印。

我試著用測試輔助函式造這個場景，換候選後第二個候選取不到，沒走到「換後存活」，所以沒有證實。

## 本案特定鏡頭
- **(a) 回傳碼與既有輸出**：沒找到能改變 rc、漏印既有清單或丟例外到外面的路徑。
  - `_test_tools_hint_print` 只吞 `Exception`，且整段在 try 內。
  - choice-kill 的 rc 在 `_choice_kill_report` / `_choice_kill_rc` 已先算好。
  - `_choice_kill_survivor_list` 裡先印清單、再印建議，順序固定。
  - `_situation_rule_kill` 的 `return None, 2` 在建議之後，不受影響。
  - 子程序拆出的 `_choice_kill_survivor_rows` 只用到 `sc`、`res`、`guard`、`xs`，沒有變數遺漏。
- **(b) 平行只印一次**：成立。子程序傳 `tools=shard is None`，也就是 False；主程序用預設 True，`keep` 為空集合時清單不印、建議照印。
  - 主程序現在在 `keep` 為空時也會讀帳並跑 `_choice_layer_survivors`；它在單份路徑本來就會跑，未見新增例外面。
- **(c) 判法**：大小寫已由 `.lower()` 處理（F1 講測試缺口）。註解掉的相依誤判見 F2。子字串誤命中也見 F2。
- **kfile 路徑**：`_situation_rule_kill` 的 `kfile` 是相對於「該檔所在 git 頂層」。若平台 repo 不是 `rr`，`HEAD:kfile` 會 missing，建議靜默不印（不是錯誤）。

## 其他檢查過、判定沒問題
- **`_test_tools_blobs`**：`cat-file --batch` 的 missing、tree、空白路徑與位移計算都對得上；`pos += size + 1` 正確。
- **建議表讀取**：用 `with open`，單檔上限 512KiB 用 `read(MAX+1)` 判斷。
  - 建議表格式驗證沒有發現能放過壞表的洞。
- **meta 日期**：`fromisoformat` 的 ValueError 有接。
- **過期門檻**：`> 365` 天才提醒，剛好 365 天不提醒。
- **舊 lumos 旁邊沒有建議表**：`_test_tools_load` 的 OSError 被接住，只是靜默不印。

## pitfalls manifest
`scripts/lumos:75751 [資源] 檔案 handle 有沒有 with/確定 close?`：誤報。該行是 `_test_tools_load` 的 `with open(p, "rb") as fh:`，離開區塊即釋放；`_lens_git` 的子程序用 `subprocess.run`，同樣由 run 自己收尾。

## 圖譜鏡頭
這次沒附固定席節點（鏡頭計算超時）。diff 內也沒有新增殘留決策或 `REVISIT` 行。
