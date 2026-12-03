severity: major

## C1 修補 B1(CRLF 保留換行)的前提不成立,而且讓 CRLF 檔上的多行身分 old 套不上
severity: major
blocking: 是

file: `scripts/lumos:30111-30140`(`apply_compile` 讀寫改成 `newline=""`)與 `scripts/lumos:30322`(`_choice_file_text`)。上游是 `_kt_sit_read_many`(`scripts/lumos@d9f43b1f` 該函式倒數第三行):它把被讀版本的全文先做 `.replace("\r\n", "\n")`。

失敗場景:
- 選擇點流程的 `text` 在進入 `_choice_identity` 之前,就已經是 LF-only。所以真實的身分 `old` 不會帶行尾 `\r`。計劃與測試宣稱「CRLF 檔的身分 old 帶 \r」,這個前提不成立。
- 單行 `old` 沒有換行字元,CRLF 或 LF 的檔都對得上。這條路徑修前就正常。
- 身分不唯一時,`old` 會往外多帶前後行,用 `\n` 串接,所以是多行。修後檔案以 `newline=""` 讀進來,行與行之間是 `\r\n`,`_count_overlapping(src, old)` 找不到,該壞法被丟進 `later`。
- 修前的行為相反:檔案以預設的換行轉換讀成 LF,多行 `old` 對得上,編譯與還原都正常。
- 後果在合批編譯路徑:這個壞法沒有被編譯檢查,直接交給測試階段。
- 後果在觀測路徑:`_InfectPrep._apply` 把它記成「跟其他觀測重疊」。這是錯的原因,而且歸在「套不上」類,會灌高 RETIRE-IF 的分母。

重現(同一支 probe,在 CRLF 化並提交的 Vm.kt 上呼叫 `_KillCompile.apply_compile`,`old` 用真實管線產出的 LF 版):

```
修前 966aaaf7:單行 LF old   -> ranges {'g': (5, 5)} later [] restored True
修前 966aaaf7:多行 LF old   -> ranges {'g': (5, 6)} later [] restored True
修後 d9f43b1f:單行 LF old   -> ranges {'g': (5, 5)} later [] restored True
修後 d9f43b1f:多行 LF old   -> ranges {}          later ['g'] restored True
```

測試獨立性:`t_choice_infect_crlf_apply` 用 `dict(_cki_item(i), old=...+"\r")` 手造帶 `\r` 的 old,和真實管線不同。它守的是一個不會發生的輸入,卻漏掉了真正的輸入(LF 的多行 old)。我在 d9f43b1f 上跑它是 3 條全綠,所以這個回歸測試抓不到。

歸因:有證據的修復回歸(多行 old 在修前能套、修後套不上),也是修補測試用不真實輸入的漏查。

建議改法:
- 讀入後的來源文字與 `old` 統一用同一種換行比對。例如讀進來先轉 LF,套完壞法再把整檔轉回原換行。
- 或者保留 `newline=""`,但套用前先偵測檔案是否 CRLF,並把 `old` 與 `new` 的 `\n` 展成 `\r\n`。
- 測試要加「LF 的多行 old 打在 CRLF 檔」這個案例,並把 `"\r"` 那個手造案例拿掉或標明不是真實輸入。
- 另外,新壞法含多行時也會在 CRLF 檔裡混入裸 `\n`。還原是逐位元組比對,所以不影響還原,只影響編譯那一次的輸入。

引句:「with open(t, encoding="utf-8", newline="") as fh:   # 保留原換行(CRLF 檔的身分 old 帶 \r;代碼審 r1 邊界 B1)」

## 對照紀錄(不是發現)
- **新增原因字串與新舊互讀:成立。**
  - 新版讀舊帳:舊原因(例如把嫌疑太多記成的「觀測式編不過」)仍在 `_CHOICE_INFECT_WHY`,統計照常。
  - `scripts/lumos:18553` 對不認得的原因預設歸「套不上」,所以舊版安裝讀到新原因「節點跨行」「嫌疑太多」時只會歸錯類,不會壞。這是單人工具、版本錯開的情況,我沒有給嚴重度。
  - 「節點跨行」是資格類,「嫌疑太多」是時間與環境類,表格有對上。
- **`_apply` 的 `got is None` 提前回報:成立。** `apply_compile` 回 `None` 時沒有寫檔也沒有 `kept`;`fail(list(units), "時間不夠") or set()` 回空集合,`later` 內的組也被涵蓋。第二次編譯的 `got2 is None` 同理。
- **`_solo` 嫌疑太多分支:成立。** `not sus` 仍記觀測式編不過,超過 `_CHOICE_COMPILE_SOLO_MAX` 才記嫌疑太多,不逐個單獨編。
- **`_choice_infect_elig` 新增「節點跨行」判斷:成立。**
  - `ns<0 or ne>len(old)` 排在原本的「節點不是運算式」判斷之前。
  - 手造位移一格(仍在 old 內)仍記「節點不是運算式」。
- **`_kotlin_str_lit` 換頁字元跳脫:成立。**
  - 我用「模擬 Kotlin 跳脫解析」逐字還原做了 200000 組隨機字串模糊測試(字母表含 `\` `f` `\f` `$` `"` `\n` `\x00` `\x1f` `\x7f`),零不一致。
  - 這支測試與被測碼獨立,因為它的解析器是照 Kotlin 規則另寫的,不是把實作重寫一次。
- **`_choice_infect_line`:成立。**
  - `cmd=False` 不再接第 4 層那句。
  - 任一方 `tests_sha` 帶 `?` 就當過期。
  - 對應測試 `t_choice_infect_unknown_tests_stale`、`t_choice_infect_layer_redo_no_l4` 在 d9f43b1f 全綠。
- **`_infect_head_moved`:成立。**
  - `at_sha` 來自 `_lens_full_sha(root, at or "HEAD")`(`scripts/lumos@d9f43b1f:66633`),是完整提交編號,所以 `_git_head(rr) != str(self.head)` 語意同修前。
  - 此處兩版查證只靠讀碼比對,沒有實跑。
- **移除 `on_row=bad_rows.append`:成立。**
  - `_KillHooks.on` 仍因 `should_stop` 為真,行為不變。
  - 隔離樹建不起來等錯誤由結尾的「平台組沒進準備」補記。
- 8 支新測試用 `python3.14 scripts/test_lumos.py -k <關鍵字>` 在 d9f43b1f 逐支跑,全過。
- 58c8de777 與 d9f43b1f 之間 `scripts/` 無差異,所以修後版本就是 d9f43b1f。

## 三問
1. **原問題修復效果。**
   - B2(節點跨行)、B3(嫌疑太多)、B4(換頁)、R1(時間不夠)、C1、C2 的修復都有行為證據,見上面對照紀錄。
   - B1(CRLF)沒有真修好:原假設不成立,而且引入 C1 這個回歸。
2. **修補處的正常、錯誤與相鄰路徑。**
   - LF 檔、CRLF 的單行 old、還原的逐位元組比對都仍成立。
   - CRLF 的多行 old 不成立(C1)。
3. **同一案例修前與修後。** 見 C1 的四行重現表。

## 未驗範圍
- 圖譜鏡頭:派工詞沒附固定席節點,我沒有自行補算。
- 角色卡 be-api-compat、be-authz:這次是 CLI 工具鏈,沒有對外 API 或端點,不適用。
- 沒有 Kotlin 編譯器,觀測式的實際求值只看字串形狀。
- 文件與帳本 hunk(計劃、`guard-kill.md`、`規格閘.md`、`r1-fix.json`)沒有逐行審。

## 備註
我在 `/tmp/lumos-seat-work-x.py` 留了一份 `scripts/lumos@d9f43b1f` 的讀取副本,不在派工詞指定的臨時目錄內。收尾只跑了指定的那一行刪除,所以那個檔還在,請由編排者處理。

最嚴重 severity:major;blocking 共 1 條
