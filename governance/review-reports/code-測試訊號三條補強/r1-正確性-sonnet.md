severity: major

審的是 `tq/conditional-assert` 的判法、C# T4/T5 測試和文件接線檢查。我在臨時 clone 跑了子集測試、手造輸入和 8 項拿掉判斷的實驗。實驗都在 `/tmp/lumos-seat-work/code-測試訊號三條補強/正確性-sonnet/`,沒動 repo。

## 發現

### c1
severity: major
blocking: 是
位置:`scripts/lumos` 的 `_tg_cond_cb_regions` 與 `t_tq_guard_conditional_assert`。
引句:「        if merged and a <= merged[-1][1]:」
依據: repro: 把 `_tg_cond_all_inside` 裡的 `if merged and a <= merged[-1][1]:` 改成 `if False:`,再跑 `python3.14 scripts/test_lumos.py -k t_tq_guard_conditional_assert`,結果 `54 passed, 0 failed`(`-k t_tq_guard_new_rules_large_input` 也 21 全過)。
```
輸入 if (a) { if (b) { assertEquals(1,n) }
              assertEquals(2,n) }
原版 → 列;拿掉合併 → 不列
輸入 r?.let { q?.let { assertEquals(1,n) }; assertEquals(2,n) }
原版 → 列;拿掉合併 → 不列
```
- **走到哪一行**:外層區塊 `[o1,e1]` 包著內層 `[o2,e2]`,第二個斷言落在內層之後、外層之內。
- 不合併時,`bisect_right(starts,p)-1` 選到內層,`p >= merged[i][1]` 為真,回 `False`,於是漏報。
- 計劃〈做法〉寫明「條件區塊排序合併後,每個斷言起點用二分搜尋查落在哪一段」,這是必要行為,巢狀 `?.let` 與 `if` 很常見。
- 測試的 yes 樣本 y1 到 y18 與 S5 巢狀只有「一個斷言在最深層」,沒有「內層之後還有斷言」的案例,所以抓不到。
- 建議補 y19 `if (a) { if (b) { assertEquals(1,n) }; assertEquals(2,n) }` 和 y20 `r?.let { q?.let { … }; assertEquals(…) }`,都要列。

### c2
severity: minor
blocking: 否
位置:`scripts/lumos` 的 `_tg_cond_cb_regions`。
引句:「        (n1, o1, e1), (n2, o2, e2) = cbs[i], cbs[i + 1]」
依據: repro: 見下
```
輸入(Kotlin)
result.onSuccess { logger?.also { println(it) }; assertEquals(1, it) }.onFailure { assertTrue(it is IOException) }
→ 判成「列」
```
- **走到哪一行**:`cbs` 依出現順序排成 `[onSuccess, also, onFailure]`。`also` 夾在中間,`cbs[i]` 與 `cbs[i+1]` 成了 `(onSuccess, also)` 和 `(also, onFailure)`。
- `{n1,n2} != {"onSuccess","onFailure"}` 成立,沒有任何一對被當成成對。
- 結果三個區塊全進 `regions`,兩邊的斷言都在其中,整支被列。
- 這違反「onSuccess 與 onFailure 緊接成對且兩邊都有斷言就不判」。同樣的輸入,把 `?.also` 放在 `.onFailure` 裡面就不列,可見是順序造成的。
- 建議改成:onSuccess 的右大括號之後直接看緊接的 `.onFailure {`,別用清單相鄰。
- 這是誤報,可用 lint-waive 放行,而且形狀少見,所以標 minor。

### c3
severity: minor
blocking: 否
位置:`scripts/lumos` 的 `_tg_cond_cb_regions`;測試是 `t_tq_guard_conditional_assert` 的 n6、n7。
引句:「        if {n1, n2} != {"onSuccess", "onFailure"} or not (has(o1, e1) and has(o2, e2)):」
依據: repro: 拿掉「緊接」判斷的實驗
- 把 `if mm and e1 + mm.end() == o2:` 改成 `if True:`,測試仍是 54 全過。
- 輸入 `r1.onSuccess { assertEquals(1,it) }` 換行 `r2.onFailure { assertTrue(it is IOException) }`(兩個不同的 Result、兩條獨立敘述):原版列,拿掉後不列(漏報)。
- 把 `{n1,n2} != {...}` 那半句拿掉,測試也全過。輸入 `r.onSuccess{assertEquals(1,it)}.onSuccess{assertEquals(2,it)}` 原本會列,拿掉後會被當成成對。
- 這兩個守衛沒有「不緊接就列」和「同名連兩個就列」的案例。計劃條款寫「緊接」,但漏報形狀偏人造,只算覆蓋面不足。

### c4
severity: minor
blocking: 否
位置:`scripts/lumos` 的 `_TG_COND_CB`。
引句:「                         r"|\.\s*ifPresent\s*\(")」
依據: repro: 見下
```
輸入(Kotlin)opt.ifPresent { assertEquals(1, it) }
→ 不列
```
- **走到哪一行**:正則只認 `.ifPresent(`,Kotlin 對 Java `Optional` 寫的尾隨 lambda `ifPresent {` 沒被認出來。
- 文件寫「Java 的 ifPresent」,所以是已寫明的限制,不是不一致。但 Kotlin 測試呼叫 Java API 是常見寫法,這條漏報得補或明講。
- 同理,`opt.ifPresentOrElse(` 不列,而且文件也沒提。

## 逐項判讀

- **本案鏡頭 (a)**:`_TG_LIMITS` 與標準文件逐字一致,`-k t_tq_guard_cli_contract` 99 全過。
- **本案鏡頭 (b)**:真實寫法與誤報方向的檢查結果如下。
  - 該列的:`result.onSuccess {…}` 單獨、`flow.collect {…}`、`x?.let { assertThat(it)… }`、單句無大括號 if、`if(` 無空白、大括號在下一行、多行條件、中綴 `shouldBe`,都有列。
  - 不該列的:區塊外有一句斷言、`if…else` 兩邊都斷言、`assertTrue(x)` 後接 if、`when`、`throw`/`error`/`TODO`/`fail`、`@Test(expected=…)`,都沒列。
  - 字串或註解裡的 `if (`、`${if …}` 沒有誤判。
  - 不列 `else`/`else if` 的情形、`elsewhere()` 這種以 `else` 開頭的識別名也都正確。
  - 已知的偏差只有 c2、c3、c4。
- **本案鏡頭 (c) 與 C# 實跑**:`LUMOS_CONCURRENCY_DOTNET=1 … -k t_csharp_t5_concurrency_dotnet` 在 .NET 9.0.117 實跑 5 項全過(耗時約 9 秒):正確版無紅,nolock 紅 `['P01','X01']`,reject500 紅 `['P01']`。翻紅說明與實際斷言一致。
  - 另外 `-k t_csharp_t5_concurrency_shape` 13 項全過,`-k t_test_signal_docs_wired` 26 項全過。
  - docstring 說「拿掉歸不了類單句仍紅」是文字紀錄,沒有被執行檢查。去掉那句斷言只由形狀檢查擋,dotnet 實跑不會紅(`售完` 數量斷言會補位),可接受。
- **邊界與效能**:
  - 一行 2000 個 `if(`、200 行各 3000 個 `if(`、20000 個 else-if 鏈、1500 層巢狀 if 或 `?.let`、5000 組 onSuccess/onFailure、3000 項 `||` 的長條件,耗時都在線性範圍內。
  - 最差的 3.6MB 輸入,`_tg_fn_findings` 約 3.2 秒,`_tg_functions` 約 1.1 秒,約 3 倍,在測試門檻邊緣但沒超。
  - 沒有例外:括號配不到時 `br.get` 回 `None`,各處都接了。
- **新舊互讀與指紋**:
  - 新規則 id 進 `_TG_SINGLE_VERSION_RULES` 後,紅燈版鏈會跳過它,S4 測試有守。
  - `_TG_WHY` 新增一條不影響舊放行檔。
  - 指紋是 `{函式鍵}\x00conditional`,key 不含行號。改名或搬檔會換 key,這跟其他單一版本規則一致,屬已寫明的限制。
- **拿掉判斷的實驗**:
  - 會紅:拿掉 `final_else` 判斷(12 紅)、拿掉點號前綴排除(1 紅)、拿掉 `ifPresent`(1 紅)、`if` 後不留空格(1 紅加效能 2 紅)。
  - 不會紅:合併重疊(c1)、緊接檢查與同名集合檢查(c3)。
  - 另外 `chained`、`ELSE_END`、`regions` 空判斷、中綴去重、`else` 字界,各自拿掉測試仍全綠,但屬等價改動或只影響效能,不算漏洞。
- **manifest**:`scripts/lumos` 在改動行附近沒有任何 claim;`scripts/test_lumos.py` 附近只有 ruff 的風格訊息(C901、RUF059、RUF005、RUF002、RUF100),判為誤報或風格。pitfalls 正規式層 0 筆;`secret-scan` 沒掃到(off)。
- **圖譜鏡頭**:證據包 `items` 是空的,派工詞沒附固定席節點(鏡頭計算逾時),所以無節點可逐條答。
  - 這份 diff 動到 `test-guard` 的 `_TG_LIMITS` 與測試品質標準文件的接線,已由 `t_tq_guard_cli_contract` 和 `t_test_signal_docs_wired` 驗證,沒看到破壞合約。
  - 看不到 `Systems/test-guard` 等節點內容,無法逐條判。

severity: major
(最高:c1)
