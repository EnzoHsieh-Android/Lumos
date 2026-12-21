severity: major

三處行為我都走了一遍。有兩條 major,一條是分份交件重交同一份時「這類沒有」判錯,一條是試過的輸入印出時被截掉關鍵部分。另有 3 條 minor。實驗都在我自己的臨時目錄做,repo 沒動,臨時目錄已刪。

### F1 同一份答案重交,「這類沒有」被誤判成掃齊
severity: major
blocking: 是
引句:「scans = [*(old.get("scans") or [] if same else []), none]」
file: `scripts/lumos:21490-21500`(`_sd_record`)
依據: repro: 把 `scripts/` 複製到臨時目錄,在複本的 `test_lumos.py` 加一支測試,以 `python3.14 scripts/test_lumos.py -k t_zz_parts_idem` 跑。材料分兩份,對同一個清單編號連交兩次第 1 份答案(`none:["權限"]`)。
```
after 1st: {'異常輸入': '有 1 題', '權限': '沒掃齊(收到 1 份答案,材料共 2 份)', ...}
after SAME part re-recorded: {'異常輸入': '有 1 題', '權限': '這類沒有', ...}
```
1. 分份材料(`len(lst["parts"])>1`)時,`_sd_record` 每次收件都把這次的 `none` 加進 `scans`。
2. 收件沒有記是哪一份,所以同一份重交會被當成兩份。
3. `_sd_scan` 用 `len(scans) < parts` 判「沒掃齊」。重交後 `len(scans)==2==parts`,而第 2 份其實沒交過,「權限」就顯示「這類沒有」。
4. 這句狀態會讓人以為權限已全掃過、確定沒有,實際上第 2 份還沒掃。
5. 測試 `t_sd_category_parts` 只涵蓋「兩份各交一次」和「只交一份」,沒有重交同一份的案例。把重複計數改回原樣,這支測試仍然全綠。

### F2 試過的輸入印出時截到 80 字,把「改壞前、改壞後」的結果切掉
severity: major
blocking: 是
引句:「_CHOICE_TRIED_SHOW = 80                          # 印出時每項截到幾個字」
file: `scripts/lumos:101654`、`scripts/lumos:101923`(`_choice_tried_lines`),放行提示在 `cmd_lint_waive` 的 `choice[8]` 那段
依據: repro: `python3.14 /tmp/.../t2.py`(已刪),對一筆 90 字、合格的 tried 呼叫 `_choice_tried_lines`:
```
_choice_tried_errs([t2]) -> []        # 90 字,收得下
['      試過:商品清單含 12 筆、…、運費免運門檻剛好 1000 元 → 回 0']
```
原文是「… → 回 0 元 → 回 1 元」,印出來只剩「→ 回 0」,後面的「回 1 元」不見了,也沒有省略記號。
1. 收件允許每項 300 字,印出只截 80 字。
2. 一組「輸入 → 改壞前 → 改壞後」的輸入描述超過約 60 到 70 字時,關鍵的「改壞後」就被截掉。
3. 這幾行是讓人放行前「對一下」的證據。choice-points、〈要人處理的〉、lint-waive 放行後那段都用同一個上限。
4. 人看到的是被切斷的證據,可能把改壞後其實不同的輸入當成等價放行。
5. 測試 `t_choice_layer_equiv_evidence` 的 `_CKE_TRIED` 都很短,沒有超過 80 字的案例。

### F3 有值提醒的兩個誤報:中綴 `should`、`check(...)`、`expect(...)`
severity: minor
blocking: 否
引句:「words = list(re.finditer(r"\bshould[A-Z]\w*\b", line))」
依據: repro: 在臨時 git repo 加 Kotlin 測試後跑 `lumos test-guard --diff HEAD~1..HEAD`(測試檔已隨臨時目錄刪除):
```
src/test/kotlin/AT.kt:6  [tq/presence-only] ...   (r.shouldNotBeNull() should beGreaterThan(3))
src/test/kotlin/BT.kt:19 [tq/presence-only] ...   (assertNotNull(r); check(r.size == 3))
src/test/kotlin/BT.kt:46 [tq/presence-only] ...   (assertNotNull(foo()); assertThat(x).isNotNull(); expect(5) { r.size })
```
1. `_tg_present_infix` 只掃 `should[A-Z]…` 這種字。純中綴的 ` should beGreaterThan(3)` 不被看見,整行被當成只檢查有值。`r.shouldNotBeNull() should beGreaterThan 3` 的呼叫結果是 True。
2. Kotlin 標準庫的 `check(...)` 和 kotlin.test 的 `expect(...)` 不在斷言切句名單裡,所以只剩有值那句被判成「每一句都只檢查有值」。
3. 這條只提醒、不擋,但提醒文字說「每一句斷言都只檢查有值」是錯的。

### F4 tried 的形狀檢查接受「改壞前、後不同」的證據
severity: minor
blocking: 否
引句:「if len(segs) < 2 or any(not x.strip() for x in segs) or _real_chars(t) < 2:」
依據: repro: `_choice_tried_errs(["空清單 → 回 0 → 回 1"])` 和 `_choice_tried_errs(["a → b"])` 都回 `[]`。
1. 提示要求每項寫「輸入 → 改壞前 → 改壞後」,程式只要求至少一個箭頭、兩邊有字。
2. 「回 0 → 回 1」這種前後不同的項,以及只有兩段的項,都會被當成等價證據,顯示成「建議等價」並附試過幾組。
3. 計劃有明講工具不驗 AI 真的試過,只驗形狀。我是把這點留給編排者,看要不要把「恰好三段」或「改壞前等於改壞後」這種機械可驗的部分補上。

### F5 放行時記的工具標記是待複核,但畫面上仍列成建議等價
severity: minor
blocking: 否
引句:「return "等價" if _choice_layer_tried(st["doc"]) else "未決"」
依據: file: `scripts/lumos:104941` 與 `scripts/lumos:105048`
1. `_choice_waive_target` 在判讀待複核時,`choice[8]`(tried)給 None,所以放行時不印試過的輸入,`tool_mark` 記「待複核」。
2. 同一筆在 choice-points 的〈要人處理的〉(`_choice_human_split`,不看 pending)仍分到「建議等價」並逐項印試過的輸入。
3. 同一筆判讀在一處顯示附證據的等價,另一處放行時看不到證據。

### 其他本案鏡頭的結論

- (a) 未決與等價的判定,在 choice-points 那行、〈要人處理的〉分組、situation-rule、lint-waive 的 `tool_mark`、推送閘建議句都用同一個函式 `_choice_layer_tried`。除了 F5 的待複核情形,一致。
- (b) tried 在收件就擋換行、控制字元和 Unicode 行分隔字元。印出時加固定前綴「試過:」,並經 `_kill_esc` 處理,印不出換行,偽造不了另一行。箭頭字樣只影響切段檢查。
- (c) 舊的純陣列和新格式混在同一份紀錄時,舊筆記錄的 category 存 None,挑題時當「其他」、印出時不標類別,狀態行把那次交件當沒掃。邊界我試了 tried 剛好 8 筆與 9 筆、300 字與 301 字,收件都照規格。
- 新舊互讀:判讀檔讀取端只驗 layer、basis、plans,多一欄 tried 不會被當壞檔。清單檔讀取端把 `scans`、`parts` 當選用,舊格式照讀。
- 固定席筆記:派工詞說這次鏡頭計算超時,沒有附固定席節點,所以沒有節點可逐條判。
- pitfalls:我沒發現命中內建風險題的 hunk。

總結:最高等級 major。
