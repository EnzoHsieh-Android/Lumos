severity: clean

我沒有找到可利用的洞。寫檔圍欄與還原比對在撤回保留原換行之後仍擋得住越界。

## 對照紀錄(不是發現)

**①提示注入:已看,無。**
- 感染觀測式拼進 Kotlin 原始碼的外來文字只有觀測檔路徑,而它走 `_kotlin_str_lit`。
- 該函式用 JSON 編碼,再把 `$` 跳脫成 `\$`,所以路徑裡的 `$` 不會被當成 Kotlin 字串樣板。
- 觀測檔是 `lumos-infect.txt`,放在 `c.scratch` 底下。
- 讀觀測檔時有大小上限,只認 `R` 或 `D` 加本批編號這種兩欄行,其餘行略過。
- 事件裡的 `infect_why` 來自固定字串表 `_CHOICE_INFECT_WHY`,沒有自由文字進給 AI 的派工詞。

**②讀寫與執行越界:已看,無。**
- 引句:「target = os.path.realpath(os.path.join(wt, str(file or "")))」
- file: `scripts/lumos:31015`
- `_kill_target` 先對目標做 realpath,再要求路徑落在 `wt_real + os.sep` 底下,並擋掉 `.git` 底下的路徑(不分大小寫)。
- 捷徑跟過去的情況在 realpath 這一步就解開了。
- `apply_compile` 實際寫檔用的就是這個 realpath 後的 `t`,圍欄結果與寫入路徑一致。
- 觀測路徑在 `_run` 裡先過 `_kill_target`,被擋的那一項記 `unobserved`(觀測式沒套上)。
- 被擋的項目沒有進 `units`,因此沒有任何寫入發生,也沒有被靜默吞掉。
- 原因有落到事件欄位,並歸在「套不上」類。
- 還原步驟 `restore` 先走 `_kill_revert`(git checkout),內容對不上才直接寫回原文,仍對不上就丟 `_KillPrepAbort`,再由 `_run` 記「還原失敗」。
- 這一輪修補只動讀寫的換行模式,沒有碰路徑,圍欄與還原比對的對象仍是同一批 realpath 目標。
- 本輪沒有新增 hook、安裝腳本、下載網址、密鑰或信箱。

**③非刻意、一步就能繞過的守衛:已看,無。**
- 撤回後讀寫都改成文字模式,原文與還原後的比對用同一種讀法(`_choice_file_text`),兩邊一致。
- CRLF 檔在 git checkout 失敗時,直接寫回的內容會把換行正規化成 `\n`。這只發生在隔離工作樹裡,而且寫回後一樣比對內容,所以是正確性問題、不是安全洞,不報。
- HEAD 改用 `_lens_full_sha(rr, "HEAD")` 比對。讀不到時算「已變」並記 `unobserved`,偏向不觀測,沒有放過任何守衛。

最嚴重等級 clean;blocking 共 0 條
