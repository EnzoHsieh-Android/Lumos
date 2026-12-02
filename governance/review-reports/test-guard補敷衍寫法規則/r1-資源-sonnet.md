severity: major

量測方式:用 importlib 載入 `scripts/lumos`,實跑既有的 `_tg_functions`、`_tg_statements`、`_rg_bracket_map`,另外照〈用詞〉字面寫了 mock 回聲的原型。四條新規則尚未實作,新規則的耗時都來自這支原型。

既有函式的現況耗時:
- 一支函式 2000 句 `assertThat(x)`:`_tg_functions` 0.03s、`_tg_statements` 0.02s。
- 400 層巢狀大括號:兩者都在 0.01s 內。
- 20000 層巢狀大括號:兩者都在 0.12s 內。
- 一支檔 5000 支測試:0.5s。
- 300 支檔、每支 100 支測試:`_tg_functions` 加一次 `_tg_statements` 約 2.1s。
- 一支 4.6MB 的函式:`_tg_functions` 1.2s、`_tg_statements` 0.6s。

## R1 mock 回聲的「值」取到同一行結尾,單行內平方級,S7 沒涵蓋這條路
severity: major
blocking: 是

〈用詞〉規定 `returns` 後的值取到「同一行結尾或 `andThen` 之前」,而且每筆都要經 `_tg_ws_keep_strings` 正規化。同一行有 N 筆 `every { … } returns …` 時,第 i 筆的值是「從這裡到行尾」,總工作量是 N 的平方。

行長上限 `_TG_MAX_LINE_CHARS`(2 萬字)只把單行壓在 2 萬字,不管整檔有幾行這種線。實測原型:
- 一行 520 筆 stub(18.5KB),建表耗時約 0.64s(開了 tracemalloc)。
- 3 行約 1.9s,6 行約 3.9s,線性疊加。
- 在 `_TG_MAX_BYTES`(5MB)之內放 250 行這種線,我跑了 20 秒仍未完成,被我中止。
- `_tg_test_rules` 只在函式與函式之間檢查截止時間,一支函式內不會被打斷,所以這會越過 deadline。

S7 的輸入形狀也選錯:
- 8000 筆 `every { r.load(i) } just Runs` 不是 `returns`,規則①根本不進建表路徑。實測這種輸入連現有 `_tg_functions` 都只要 0.04s,所以 S7 在平方級實作下照樣過。
- 同一條也沒涵蓋〈實務隱患〉說的「懶惰比對平方級」。
- 8000 筆也超過 `_TG_MAX_STMTS`=2000,表本來就放不下。

建議改法:
- 值只取到第一個頂層的 `;`、`andThen` 或行尾,而且用 `_rg_bracket_map` 已算好的括號對界定,不要用「到行尾」。
- S7 改成 8000 筆 `returns` 分行,另加「一行 500 筆 returns × 數十行」。

引句:「右大括號後同一行接 `returns` 才算;大括號內是「呼叫」、`returns` 後到同一行結尾或 `andThen` 之前是「值」」

## R2 S11 與 S7 的輸入量太小,2 秒與 1 秒門檻量不出退化
severity: major
blocking: 是

S11 的兩個輸入(2000 句 `assertThat(x)`、400 層巢狀)在現有程式上分別只要 0.03s 與 0.00s,離 2 秒有 50 倍以上的餘裕。就算新判讀每支函式多切兩次、或對每句往前做 `rstrip` 的平方寫法,也過得了。

我用 4.6MB 本體、2000 句 `assertThat(x)` 放在 9 萬行填充之後,實測往前找前一個非空字的前綴複製寫法:2000 次約 0.5s。這個平方寫法還不到爆炸,但 S11 的 26KB 輸入完全看不到它。

S11 也沒測三件事:
1. 超過 `_TG_MAX_STMTS` 的輸入,即 2001 句以上。
2. 會被 2 秒門檻抓到的形狀,即大本體加多句斷言。
3. 整支推送的總量:300 支檔、每支 100 支測試,基線約 2s。這裡四條規則都要加一次,沒有任何條款釘它。

建議改法:把量到的基線寫進條款,門檻訂成基線的幾倍。另外補兩個輸入:2 到 5MB 本體加 2000 句斷言,以及 300 檔乘 100 測試的整體耗時。

引句:「當一支測試有 2000 筆 `assertThat(x)` 敘述、或 400 層巢狀大括號,四條規則的判讀應在 2 秒內完成、不丟例外」

## R3 mock 表上限「超過的不進表」與括號內「這支函式不判」互相矛盾,超過 2000 句也沒有訊號
severity: major
blocking: 是

同一句話有兩種讀法,實作者會各做各的:
- 讀法 A:前 2000 筆進表,表裡的照判。
- 讀法 B:一超過就整支函式不判。

兩種讀法在邊界的行為不同,而且沒有條款釘它。

另外,斷言敘述一樣被 `_tg_statements` 截在 2000 句。第 2001 句起的 `assertThat(x)` 孤兒、`assertEquals(x, x)` 都不判,整支函式也沒有任何 `tq/too-large` 之類的候選。使用者無從知道這支函式只判了前面一部分。

`_tg_statements` 還把中綴 `shouldBe` 接在非中綴之後、共用同一個上限。有 2000 句以上 `assertThat` 的函式,後面所有 `shouldBe` 比自己、mock 回聲都被擠掉。`_tg_statement_spans` 要求「共用切法」,這個順序問題也會繼承進來。

建議改法:
- 明寫採用哪一種讀法,並加一條釘邊界的條款(恰好 2000、2001 的輸入)。
- 超過上限時至少列一條可放行的候選,或在 `_TG_LIMITS` 寫明這件事。
- 中綴與非中綴要分開計數,或依原文位置排序後再截。

引句:「一支函式最多 `_TG_MAX_STMTS` 筆,超過的不進表(這支函式的 mock 回聲不判,不丟例外)」

## R4 新欄位 `assertj` 若逐函式在整檔文字上找 import,會變成函式數乘檔案大小
severity: minor
blocking: 否

〈用詞〉把 `assertj` 定義成「這支檔 import `org.assertj`」,卻掛在每支函式的資訊上。照字面,最直接的寫法是在 `_tg_functions` 的迴圈裡對整檔 `text` 找。

實測 1.3MB、3 萬支測試的檔:`"org.assertj" in t` 做 3000 次要 1.6s,換算 3 萬次約 16s。
- 5MB 上限內的檔最壞約數十秒。
- 實際測試檔通常小很多,所以不是 major。
- 一旦實作者用 `re.search(r"^\s*import…", re.M)` 逐函式找,又會慢更多。

建議改法:在 `_tg_functions` 迴圈外算一次,各函式只放引用。

引句:「`assertj`(這支檔 import `org.assertj`)」

## R5 紅燈版鏈每一步都跑完整的新規則,再丟掉單一版本的結果
severity: minor
blocking: 否

`_tg_rb_chain` 對鏈上每一步呼叫 `_tg_fn_cands`,而 `_tg_fn_cands` 現在會先呼叫 `_tg_fn_findings`(含四條新規則)。這些結果在 `_tg_rb_chain` 裡因為 `_TG_SINGLE_VERSION_RULES` 被丟掉。

每步多切一次敘述位置,再加上 mock 表和自比對,浪費約一次完整的敘述切分。

- 每支函式本來就要切 4 次(prev 與 cur 的 `so`、`sn`),加上 `_tg_fn_findings` 變 5 次,每次約 0.6s/4.6MB。
- 鏈越長越多。這個成本不算大,但沒有必要。

建議改法:給 `_tg_fn_cands` 加參數,`_tg_rb_chain` 傳「跳過單一版本規則」。同時 `_tg_statement_spans` 與 `_tg_statements` 共用同一次切分結果,不要各切一次。

引句:「`_tg_rb_chain`)照這份常數跳過,不再手寫兩條(跳過的理由同既有:由分岔點比對列,不重複」

最嚴重 severity:major;blocking 共 3 條

臨時目錄已用派工詞指定的那一行刪除。
