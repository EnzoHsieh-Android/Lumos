severity: major

## F1 `return@外層標籤` 寫在內層 lambda 最後一行時,被當成「跳了等於沒跳」而漏掉
severity: major
blocking: 是
引句:「- not: {all: [{regex: '^return@\w+$'}, {inside: {kind: control_structure_body, inside: {matches: lambda-tail}}}]}」
file: `configs/ast-grep/kotlin-choice/rules-choice/sbr.yml:152`(C-78 同一個毛病在第 113 行)
依據: rule:Projects/選擇點表第四批常用語法_計劃#S2

1. 規則只看兩件事:跳出是 `return@任意標籤`,而且它的早退 if 是某個 lambda 的最後一個陳述。它沒有比對標籤指的是不是這一層 lambda。
2. 具體輸入(協程裡很常見):
   ```kotlin
   viewModelScope.launch {
       items.forEach { if (it.invalid) return@launch }
       repo.save(items)
   }
   ```
   原本遇到無效項目就離開 `launch`,不存檔。把 `return@launch` 換成 `Unit` 後,照樣存檔,行為不同,也照樣編得過。結果這一行沒有任何 C-79 壞法,推送前不會要求測試守住它。
3. `xs.forEach outer@{ row -> row.forEach { if (it < 0) return@outer }; commit(row) }` 同樣漏掉。大括號版 `{ log(); return@launch }` 走 C-78,也一樣。
4. 這違反計劃〈用詞〉「跳了等於沒跳」要求的「拿掉一定等價」。樣本與 `t_choice_points_batch4_jump` 只有「標籤就是這一層」的 `return@forEach`,所以測試照綠。
5. 重現(實跑過,對照組是在 `return@launch` 後面多加一個 `; log()`):
   - 上面那段輸入:C-78、C-79 零命中。
   - 對照組 `items.forEach { if (it.invalid) return@launch; log() }`:輸出 `C-79 3 return@launch`。
   ```
   ast-grep scan --rule configs/ast-grep/kotlin-choice/rules-choice/sbr.yml d.kt --json=compact
   ```
   ```
   == d   (原輸入:沒有任何 C-78/C-79)
   == e   (對照組)
   C-79 3 return@launch
   ```

## F2 `mutableListOf()` 這類空集合回傳會產出行為相同的壞法
severity: minor
blocking: 否
引句:「- not: {regex: '^(emptyList|listOf)\s*(<.*>)?\s*\(\s*\)$'}」
file: `configs/ast-grep/kotlin-choice/rules-choice/ret.yml:168`(Set、Map 在第 225、282 行)
依據: repro: 對 `fun f(list: List<Int>): List<Int> = mutableListOf()` 用 lumos 的 `_choice_scan` 加 `_choice_edits` 跑 C-74
```
16 C-74  'fun f(list: List<Int>): List<Int> = mutableListOf()'
            -> 'fun f(list: List<Int>): List<Int> = emptyList()'
```

1. 回傳型別是唯讀的 `List<…>` 時,空的 `mutableListOf()` 換成 `emptyList()`,內容完全一樣,一般測試殺不掉,作者只能人工放行。
2. 排除清單只收 `emptyList`、`listOf`。`arrayListOf()`,以及 Set、Map 的 `mutableSetOf()`、`mutableMapOf()` 形狀相同;這幾個我只讀了規則的正規式,沒有逐一實跑。

## 固定席節點
- **kotlin規則包**:F1 影響它承接的跳出規則「只排除等價的跳出」。其餘不影響。
- **測試假綠形態(合約)**:不影響。這批是新功能,不是修 bug 的還原翻紅釘。
- **授權與歸屬(合約)**:不影響。diff 沒有動 `_VENDORED_TOOLKIT` 或主程式檔頭,新的 `ret.yml` 與新測試檔看得到檔頭或註解;`ret.yml` 開頭沒有 SPDX 行。它是否屬於會被複製到別人 repo 的檔案集合,我沒有查證。
- **bound-tests-gate、canary-audit(合約)**:不影響。沒有改閘的邏輯或記帳路徑。
- **測試執行器、test-quality-handbook、arch-alignment-lens**:不影響。只是新增一支分檔測試、改期待值常數。
- 只列名的超限節點:沒有逐篇讀。

## 其他查過的項目
- **實跑寫法**:自造了超過 25 種 ViewModel、Flow、Compose、when、範圍、`takeIf … ?:` 鏈的寫法,除上述兩項外,命中與替換文字符合計劃。
- **舊表相容**:check.py 只改三個常數,C#、Swift 表沒有 RET 列。
- **測試**:`-k batch4` 跑完是 305 passed、0 failed。
- **角色卡**:`be-api-compat`、`be-authz` 沒有對上的改動(沒有對外端點或回應欄位)。
- **收尾**:自己的臨時目錄已用指定的字面指令刪除,repo 沒有改動。

最高等級是重大:一條會擋(F1),一條輕微(F2)。
