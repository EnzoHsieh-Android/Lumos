severity: minor

我沒有找到會做出錯行為、破壞合約或損壞資料的 major 以上問題。以下 9 條都屬「只提示」那一層的漏報、誤報或清理。每條都標了來源(重現或讀碼)。F1、F2、F4、F5 是我在實驗目錄用 `python3.14 -I` 載入真的 `scripts/lumos` 重現的。實驗目錄已刪。

### F1 一步加減的快取只看值與條款,不看那一列自己的輸入欄,同一條款的多列預期值會漏報
severity: minor
blocking: no
引句:「steps[(v, o["anchor"])] = v in ("0", "1", "2")」
依據: file: `scripts/lumos:19619`
- 預期值表同一條款(`anchor` 都是 S1)有兩列,輸入欄各不同。第一列的 30 是由輸入 10、20 加出來的,算「算得出來」,結果被快取成 True。
- 第二列輸入只有 3,30 不是算出來的,卻直接吃第一列的快取,被當成 trivial 靜默略過,沒有列成題目。
- 重現:我造了兩個 occ,輸入欄分別是 {10, 20} 與 {3},預期值都是 30,載入 `_so_judge` 呼叫。輸出是 `miss 1 []`。意思是 trivial 計 1、題目清單為空,該問的 30 沒被問。
- 更好的改法:快取鍵改成 `(v, id(o["inputs"]))`,或乾脆不快取,因為 `numbers()` 本身已經有快取。

### F2 〈需求原話〉引用區中間有空行,後面的段落被靜默丟掉
severity: minor
blocking: no
引句:「elif cur is not None and ln.lstrip().startswith(">"):」
依據: file: `scripts/lumos:18968`
- `else: cur = None` 會在任何非 `>` 行(含空行)結束這一筆。人貼多段原話,段落之間留一個空行,第二段就不再屬於 Q1,而且沒有任何警告。
- 重現:Q1 寫「> 每頁 50 筆」,空一行,再寫「> 前面加「+」」。`_so_quotes` 回傳 Q1 的 text 只有「每頁 50 筆」,`bad` 是空的。
- 後果:舉證引 `Q1「前面加「+」」` 會變成「引句不在 Q1 的原話裡」,條款被判成 AI 補的。方向是安全的,但原因訊息誤導。
- 補法:空行後的下一行仍是 `>` 就繼續;或寫入端與文件都明講原話不准空行。

### F3 `--answer` 的新題號用鎖外讀到的舊文字算,同時有人寫入時可能撞號,撞號會讓兩筆原話都作廢
severity: minor
blocking: no
引句:「n = 1 + max((int(x) for x in re.findall(r"(?m)^- \[Q([1-9]\d{0,5})\]", text)), default=0)」
依據: file: `scripts/lumos:19877`
- `n` 取自進鎖之前的 `text`,鎖裡才讀 `now`,`entry` 卻是照 `n` 組好的。
- 並行會談在這段空檔寫入一筆 Q<n>,`_so_put_quote(now, entry)` 就會寫出重複的 `[Qn]`。
- `_so_quotes` 對重複編號的處理是兩筆都標「編號重複」而不算數,所以別人剛記的原話與這筆一起失效。
- 改法:把 `n` 的計算搬到 `now, why = _situation_rule_read(path)` 之後,用 `now` 算。

### F4 同一個變數既是測試輸入又是預期值,會被當成「寫死的預期值」問人
severity: minor
blocking: no
引句:「hide.append((x, y)) if nm in local else used_outer.add(nm)」
依據: repro: 載入 `scripts/lumos`,對下面 Kotlin 呼叫 `_so_file_tests(kt, False)`
```
fun pageSize() { val id = "abc-77"; val r = svc.get(id); assertEquals(id, r.id) ... }
→ stmts: ('assertEquals(id, r.id)\x00"abc-77"', [('word','abc','abc-77'), ('num','77','abc-77')])   inputs: []
```
- `id` 先是 `svc.get(id)` 的輸入,又出現在斷言的預期那邊。程式把它的宣告整段從 inputs 隱掉、只算成預期值。
- 後果:`"abc-77"` 是測試自己的輸入,卻被當成「寫死而沒有出處」問人。「讓測試讀起來像規格」這種標準寫法(輸入常數同時當預期)會一直誤報。
- 改法:宣告值同時出現在斷言之外的地方時,保留在 inputs,不要隱掉。

### F5 千分位 `1,000` 被拆成 1 與 000,原話說 1,000 而測試寫 1000 會被問
severity: minor
blocking: no
引句:「"num": "數字", "cjk": "中文片段", "word": "英數詞"」
依據: repro: `_so_atoms("上限 1,000 筆,-5 度, 50%")`
```
[('cjk','上限'), ('num','1'), ('num','000'), ('cjk','筆'), ('num','5'), ('cjk','度'), ('num','50'), ('sym','%')]
```
- 逗號在 `_SO_PUNCT` 裡被濾掉,數字就斷成兩截。測試裡的 `1000` 對不上原話的 `1,000`,會被列成沒出處。
- 同一個函式也把 `-5` 的負號丟掉。原話說 5、測試斷言 -5 時會被當成有出處。
- 這是數字比對,不是措辭問題。`_so_num` 前面應先把 `(?<=\d),(?=\d{3}\b)` 這種千分位併起來。

### F6 中文數字轉換重做了專案裡已有的 `_ns_wd_num`
severity: minor
blocking: no
引句:「_SO_ZH_DIGIT = {c: i for i, c in enumerate("一二三四五六七八九", 1)} | {"兩": 2}」
依據: file: `scripts/lumos:18825`
- `_SO_ZH_DIGIT` 加 `_so_zh_num`(`scripts/lumos:18853`)與 `_NS_WD_ZH_DIGITS` 加 `_ns_wd_num`(`scripts/lumos:61464` 附近)是同一件事:一到九十九的中文數字轉整數,連「兩」都有。
- 現在有兩份常數與兩份轉換,以後一邊補「廿」或「百」,另一邊會漂。
- 改法:新碼改叫 `_ns_wd_num`。它對看不懂的寫法回 None,呼叫端判一下就好。

### F7 每條舉證都重新抓一次改動前的檔、重建一次整檔空白位置表,沒有快取也沒有進 15 秒預算
severity: minor
blocking: no
引句:「got = _nodehome_cat_blobs_capped(rr, [f"{base}:{path}"], _TG_MAX_BYTES)」
依據: file: `scripts/lumos:19660`
- `_so_old_reader` 的 `read(path)` 每次呼叫都是一次 `cat-file` 查大小、再一次 `cat-file` 讀內容,共兩個 git 行程,預設逾時各 60 秒,而且不帶 `deadline`。
- `_so_find_span` 每次呼叫都建整檔的非空白位置表,在 1MB 的檔上實測約 0.13 秒。
- 一份計劃有 30 條「原本就這樣」引同一支檔,就是 60 個 git 行程加 30 次整檔掃描。
- 這些時間不算在 `_SO_BUDGET`,而規格閘每次都會跑。
- 改法:`read` 用 `path` 當鍵快取(文字與位置表都快取),並傳 deadline。

### F8 同一份參數資料列算兩次;舊版的正式程式碼也被當測試檔整份剖析
severity: minor
blocking: no
引句:「params = {nm for _t, cells in _so_param_rows(fn, cs) for nm, _c in cells}」
依據: file: `scripts/lumos:19456`
- `_so_one_test` 先在 19452 行迴圈裡呼叫一次 `_so_param_rows(fn, cs)`,19456 行又呼叫一次。每次都要剝註解、建括號表、切引數,結果相同。
- 改法:呼叫一次存成 `prow`,兩處共用。
- 另外 `_so_scan_old` 對每個舊的 `.kt`、`.cs` 都跑 `_so_file_tests`,只為了收 `seen_old`,連不含測試標註的正式程式也剖析。
- 改法:先用 `_so_scan_new` 同一套 `has_test` 判斷擋掉。

### F9 條款與測試的對應只用函式名,不同檔的同名測試會被綁到別的條款 ⚠
severity: minor
blocking: no
引句:「"clause": (by_test.get(t["name"]) or [None])[0], "where": f"{t['file']}:{t['line']}"」
依據: file: `scripts/lumos:19741`
- `_so_ref_name` 把綁定寫法砍成最後一段函式名,`by_test` 與 `_so_provisional` 的 `prov` 都以名字為鍵。
- 兩個測試類別各有一支 `shouldWork`(常見),條款 S1 綁的是其中一支。另一支也會被掛上 S1,被標「綁的條款是 AI 補的」,題目上的 `clause` 也指錯。
- 只讀碼確認,沒另造 fixture 重現,所以標 ⚠。

## 固定席
這次沒有附固定席節點(鏡頭計算超時),所以這一節沒有對應的筆記可答。

整份最高等級:minor。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/sauger/scripts/lumos`
- `/Users/enzo/orca/workspaces/lumos-toolchain/sauger/governance/review-reports/code-標明細節是誰說的/r1-pack-甲.patch`
