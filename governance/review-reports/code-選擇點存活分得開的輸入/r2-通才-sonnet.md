severity: minor

我在 `r2-repair.patch` 的 `scripts/lumos` 與測試部分沒有找到會出錯的行為,只有兩條 minor,都在文件與統計口徑。

## G1 計劃 §觀測時窗那一行沒補上「嫌疑太多」,跟同檔另一段互相矛盾
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活分得開的輸入_計劃.md:115`(d9f43b1f 版),對照同檔第 57 行。
歸因:有證據的修復回歸。修補只改了第 57 行與 `_CHOICE_INFECT_WHY` 表,沒改第 115 行。
失敗場景:讀者照第 115 行的枚舉做事,會以為「嫌疑太多」不是「時間與環境」類,把它當成要算進 RETIRE-IF 分母的「套不上」。程式(`_CHOICE_INFECT_WHY`)與第 57 行都把它歸「時間與環境」,不算分母。
重現:
- 命令:`grep -n "嫌疑太多" /tmp/plan_d9.md`(d9f43b1f 版計劃)。
- 結果:第 57 行有「嫌疑太多」,第 115 行的枚舉沒有。
- 修前:966aaaf 版沒有「嫌疑太多」這個詞,不存在矛盾。
- 修後:第 57 行有、第 115 行沒有。
建議改法:第 115 行的枚舉補上「嫌疑太多」。
引句:「「時間與環境」類(時間不夠、呼叫次數上限、HEAD 已變、平台組沒進準備、修改時間沒錯開)與「套不上」分開記,前者整類不算進 RETIRE-IF」

## G2 「嫌疑太多」歸「時間與環境」,讓觀測式編不過的案例依嫌疑數被挪出 RETIRE-IF 分母
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_InfectPrep._solo`、`_CHOICE_INFECT_WHY`。
歸因:有證據的修復回歸(修補自己引入的口徑改變)。
失敗場景:`_choice_compile_suspects` 是「同檔全算」。同一支檔裡超過 8 個觀測式、其中一個編不過時,整組本來記「觀測式編不過」(套不上,進分母)。修後改記「嫌疑太多」(時間與環境,不進分母)。
結果:同樣是觀測式把編譯弄壞,嫌疑 8 個以內算進 RETIRE-IF「套不上超過三成」,9 個以上就不算。存活越集中在同一支檔,這個失敗越容易被排除在統計外。RETIRE-IF 是這個功能要不要保留的判準,所以統計會低估。這個失敗跟時間、環境無關,是觀測式本身造成的編譯錯誤。
重現:`m._CHOICE_INFECT_WHY["嫌疑太多"]` 回「時間與環境」。我只對照程式讀出,沒另跑 RETIRE-IF 的統計。
建議改法:二選一。把「嫌疑太多」改標「套不上」。或保留原類,另在 `gov --stats` 單列這個原因,讓 REVISIT 時看得到。
引句:「嫌疑超過上限時不逐個單獨編,整組記 `unobserved`(嫌疑太多)」

## 對照紀錄(已驗主張與未驗範圍)

三問的回答:

- **原問題是否修復**:下列主張都靠讀碼與本機實算,沒有跑修前修後兩版的完整 choice-kill 流程。因此「已修復」是讀碼加子集推論,不是兩版行為對照。
- **正常、錯誤、相鄰路徑是否仍成立**:`_kotlin_str_lit` 與 `_infect_head_moved` 的相鄰路徑成立(見下)。`_apply` 的兩處 `got is None` 與 CRLF 讀寫都是讀碼推論,沒有實跑修前修後。
- **新發現同一案例的修前修後**:只有 G1、G2 兩條,都是修補引入。上方已寫各自的兩版結果。

**`_kotlin_str_lit` 的 `\f` 跳脫(正向)**
- 輸入:`"a\fb"`、`"C:\\foo"`、`"\\\fx"`(反斜線接換頁)、`"\\\\\f"`、`"a$\f"`、`"\\$f"`。
- 預期:真換頁變 `\u000c`,「跳脫過的反斜線接 f」不被誤換,`$` 照常跳脫成 `\$`。
- 結果:我用 python3.14 把修補內的 regex 與 `json.dumps` 手抄後實跑,結果全如預期(注意是抄出來的版本,不是載入 scripts/lumos)。
- 修前:沒有 `\f` 處理,真換頁會出 `\f`,Kotlin 不認。這只由讀碼得知,沒跑修前版。

**`_infect_head_moved` 改用 `_git_head`(正向,不是回歸)**
- 證據:`_ChoiceKillRun` 的 `head` 傳入的是 `at_sha`,而 `_choice_kill_base` 在 `at_sha != _lens_full_sha(rr, "HEAD")` 時就會擋下。所以 `at_sha` 必是完整 sha,與 `_git_head` 輸出比對的語意跟舊寫法等價。
- 小差異:舊寫法有 `timeout=30`,`_git_head` 沒有。本機 `git rev-parse` 卡住的場景我給不出具體路徑,所以不列 finding。

**`bad_rows` 拿掉(正向,不是回歸)**
- 舊的 `bad_rows` 只被 append、從沒被讀。
- `_KillHooks.on` 在 `should_stop` 非空時仍為真,所以拿掉 `on_row` 不改鉤子啟用狀態。
- 隔離樹建不起來的路徑,`_infect_run` 結尾 `setdefault("平台組沒進準備")` 仍會補記。

**CRLF 的 `newline=""` 讀寫(正向,有一個前提)**
- 證據:`_choice_changed` 讀的 `text` 來自 git 讀檔,保留 `\r`;`_choice_identity` 以 `"\n".join(lines)` 組 `old`,所以 `old` 帶 `\r`。目標檔改成 `newline=""` 讀,才對得上。
- 前提:我沒實跑 CRLF 的真實管線,測試 `t_choice_infect_crlf_apply` 是用 `old + "\r"` 手造輸入。

**`_apply` 的兩處 `got is None`(正向)**
- 兩處都先判 None。第一處用 `fail(list(units), ...)`,涵蓋 `later` 與沒套上的項,不會漏報。
- `_solo` 內由 `_compile_why(None)` 轉成「時間不夠」。

**節點跨行判斷(正向)**
- `ns < 0 or ne > len(old)` 在 `old[ns:ne] != nold` 之前判,把「跨行」與「位移錯一格」分開。測試 `t_choice_infect_node_multiline` 與 `S3` 位移測試分別覆蓋這兩個分支。

**未驗範圍**
- 沒跑 `python3.14 scripts/test_lumos.py -k` 的任何子集。我是讀碼審,沒碰測試執行。
- 沒驗 Kotlin 觀測式的語意(本機沒有編譯器,計劃 S10 標明是人工驗收)。
- 沒驗 `_KillCompile`(壞法側)在 CRLF 檔上的下游:合批編譯現在套得上,後面測試階段的壞法套用是另一條路,我沒查它是否同樣保留 `\r`。
- 沒做臨時目錄實驗;`/tmp/lumos_d9.py` 與 `/tmp/plan_d9.md` 是我從 `git show` 取出的唯讀副本,不在指定的臨時目錄內。收尾的刪除指令沒跑,因為指定的臨時目錄 `/tmp/lumos-seat-work/code-選擇點存活分得開的輸入/通才-sonnet` 我根本沒建立。

最嚴重 severity:minor;blocking 共 0 條
