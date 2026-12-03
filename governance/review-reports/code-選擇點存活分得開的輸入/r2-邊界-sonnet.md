severity: major

鎖檔 `…7751f6dc….json.warming` 不存在,沒有要處理的鎖。實驗檔都放在派工詞給的臨時目錄,已用指定那行指令刪掉。

## B1 CRLF 修補的前提是假的:`apply_compile` 改成保留原換行後,CRLF 檔上多行身分 `old` 反而套不上
severity: major
blocking: 是
file: `scripts/lumos:30121`(`_KillCompileCore.apply_compile` 讀檔)、`scripts/lumos:30141`、`scripts/lumos:30170`、`scripts/lumos:30323`(`_choice_file_text`)。

**失敗場景**
- 目標檔是 CRLF,而且壞法所在的行跟別行重複,身分 `old` 得往外多帶幾行。
- 身分 `old` 用 `"\n".join(行)` 組出來。文字來源 `_kt_sit_read_many`(`scripts/lumos:43422`)已經 `.replace("\r\n", "\n")`,所以真實流程裡 `old` 永遠不帶 `\r`。
- 修補後 `apply_compile` 用 `newline=""` 讀檔,原文保留 `\r\n`。多行 `old` 在原文裡一次都對不上,`_count_overlapping != 1`,落進 `later`。
- 觀測那邊 `_InfectPrep._apply` 把 `later` 記成「跟其他觀測重疊」,原因是錯的。合批編譯那邊 `_KillCompile` 的 `later` 也一樣套不上。
- 同族的 `_kill_merge_apply`(`scripts/lumos:31177`)仍是文字模式讀檔,CRLF 多行 `old` 可以套。修補後兩條路不一致。

**重現與歸因:有證據的修復回歸。** 同一案例在修前通過、修後失敗。
- 命令:`python3.14 t4.py`。腳本載入 `git show 966aaaf7:scripts/lumos` 與 `git show d9f43b1f:scripts/lumos` 兩版,用同一份 CRLF 原文、同一個多行 `old` 呼叫 `_choice_compile_apply`。原文的讀法照兩版 `apply_compile` 各自的寫法:修前預設換行,修後 `newline=""`。腳本已隨臨時目錄刪除,指令的細節見下。
- 結果:`多行 old(真實流程:\n 相接) before 套上`、`多行 old(真實流程:\n 相接) after later`。
- 單行 `old` 兩版都套得上。
- `_choice_identity` 在重複兩段 `if (a > 1) {` 的文字上實際產出 `'fun f(a: Int) {\n    if (a > 1) {'`,確認多行 `old` 是真實流程會出現的形狀。

**測試抓不住這個錯:** 新測試 `t_choice_infect_crlf_apply` 把身分改成 `_cki_item(i)["old"] + "\r"` 和 `"        val k1 = a1 === b1\r"`。這種帶 `\r` 的 `old` 真實流程不會產生,所以測試只驗證了一個假前提。它也沒有多行 `old` 的案例,把 `newline=""` 改掉之後,真實的多行案例沒有任何測試會紅。

**建議改法**
- 兩種都可以:`apply_compile` 與還原比對一律照 `_kill_merge_apply` 的做法,文字模式讀、換行正規化;或者讀進來保留 CRLF,再把 `old`、`new` 的 `\n` 換成檔案的換行風格後才比對與套用,寫回時保持原換行。
- 測試要改成餵真實的 `_choice_identity` 輸出:CRLF 檔、重複行、多行 `old`。

引句:「CRLF 檔的身分 old 帶 \r;代碼審 r1 邊界 B1」
補充引句(測試的捏造前提):「its = [dict(_cki_item(i), old=_cki_item(i)["old"] + "\r") for i in (1, 2)]」

## B2 圖譜筆記寫著錯的根因
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:89`。筆記照 B1 的假前提寫。程式碼看得到真正的行為,所以以程式碼為準,這句筆記的根因是錯的。B1 修掉之後,這行 PITFALL 要一起改寫,否則會誤導下一個 session。

引句:「[根因:身分 old 帶行尾 \r,_KillCompileCore 讀目標檔用預設換行轉換把 \r 吃掉]」

## 已驗,沒有問題(附同一案例證據)
- **`_kotlin_str_lit` 換頁字元正規式正確。**
  - 命令:`python3.14 t1.py`,對 12 個固定案例(`C:\foo`、`C:\` 接 `\f`、`\\f`、`\\\f`、字串尾的 `\f`、連續 `\f`、含 `$`、中文)逐一用 Kotlin 跳脫規則解碼,再跟原字串比對,全部相符。
  - 另外隨機 20 萬組字串,字母表取自反斜線、`f`、換頁字元、`$`、引號、換行、`u`、NUL、DEL、中文,零不符。
  - 修前版本(`\f` 原樣留給 Kotlin)沒跑對照,歸因只涵蓋「修後行為正確」。
- **節點跨行判定的邊界成立。** `ns == 0`、`ne == len(old)` 不會誤判為跨行;只有 `ns < 0` 或 `ne > len(old)` 才記「節點跨行」。`_choice_node_info` 在節點起點在 `old` 之前時才會給負的 `ns`,跟判定吻合。這項只靠讀碼,沒有實跑 `ns == 0` 與 `ne == len(old)` 的輸入。
- **時窗剛好 60 秒時 `got is None` 的路徑成立。** `_InfectCompile.cap()` 是 `left >= 60` 才開跑。`apply_compile` 在寫檔之前就回 `None`,所以 `_apply` 新加的 `got is None` 分支記「時間不夠」時沒有檔案殘留需要還原,第二次編譯 `got2` 同理。這項只靠讀碼。
- **`tests_sha` 帶不明標記:** 標記 `"?"` 只由 `_choice_tests_sha` 加在雜湊尾端,`in str(...)` 的判法能涵蓋兩邊任一方帶標記的組合。這項只靠讀碼。
- **N-1 建議值:** 型別下界由 `lo <= v <= hi` 擋住;`count < 5` 壞成 `false` 會得 `count = 4`,符合 S2 新列。這項只靠讀碼,沒有實跑 `count < 5` 這一列。

## 修補鏡頭三問
1. **原問題修復效果:** 只有 B4(換頁字元)、C2(不明標記)、R1(`got is None`)這幾項有上面的行為證據。B1 的修復沒有解決任何真實流程問題,還造成回歸。
2. **修補處的相鄰路徑:** `_choice_file_text`、`apply_compile`、`restore` 三處一起改成保留換行,真實流程的「單行 `old`」仍成立,「多行 `old`」不成立(B1)。
3. **同一案例修前修後:** 見 B1 的命令與結果。

## 未驗範圍
- 只有 `\r` 的換行與混合換行:`_kt_sit_read_many` 只處理 `\r\n`,mixed 或 lone-`\r` 檔的行為沒有實跑,但多行 `old` 跨過 CRLF 行時,推論與 B1 同類。
- BOM 檔:讀碼看,`text` 與 `apply_compile` 兩邊都保留 U+FEFF,應該一致,沒有實跑。
- 嫌疑剛好 8 與 9:沒查。
- 各項只靠讀碼的結論都不能當作無回歸保證。

最嚴重 severity:major;blocking 共 1 條
