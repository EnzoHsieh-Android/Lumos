severity: major

## 摘要

我讀完整份 diff,另外實測了下面幾項:
- 在複本裡改壞實作,看新測試會不會變紅(8 處)。
- 對同意判斷丟了約 150 句中英文回覆。
- 用 3000 份隨機計劃做壓力測試,沒有當機。
- 用 4 倍輸入量測速度,時間是線性的。
- 把 C# 斷言寫法逐種跑過。
- 用 `_so_repo` 造 git 小專案,跑完整的 `--answer` 流程。

Kotlin 兩條名稱規則放寬這一處,我沒找到問題:
- 新增的辨識只限於非 ASCII 字母開頭、且前面有測試標註的函式名。
- 把 `_TG_NAME_RE` 還原成只收英文,`t_zh_test_name_tamper_guard` 會有 3 條紅。
- 既有專案的比對是兩端都用新規則算,所以不會突然大量誤報。
- 殘留索引舊資料的問題,升級前就已存在。

## F1 同意的回覆被當成「人說的」,讓沒有具體值的條款顯示成已有人確認
severity: major
blocking: no
引句:「    if not target["values"] and not _so_shares_word(target["body"], _so_undelegated(items) if want == "human" else seen):」
依據: repro: 用 `_so_claims_report(None, text, _so_deadline(), base_known=True)` 與 `_so_confirmed_clauses(text)` 驗證如下

```
計劃:Q1「使用者 2026-12-02 同意 P1 / 照建議做」;條款 S1「當付款失敗,系統 應 依建議的方式處理」(沒有具體值);
舉證 `| S1 | 人說的 | Q1「照建議做」 |`
→ claims S1 = {'state': 'human', 'basis': ['Q1「照建議做」'], 'no_value': True}
→ _so_confirmed_clauses = frozenset({'S1'})
條款改成「系統 應 同意重試」、回覆「同意」:同樣 state=human、確認集合 {'S1'}
```

- 條款沒有具體值時,只要引句跟條款共用一個詞(例如「建議」「同意」),就判成「人說的」。
- 本次改動只把「交給你裁決」這類概括授權的字拿掉(`_so_undelegated`)。
- 「好」「照建議做」「同意」是同意的回覆,本身不談需求,卻沒被拿掉。
- 這次新增的 `_so_confirmed_clauses` 認「人說的」就算「人確認過」。
- 結果:AI 自己寫的、沒有具體值的條款(例如失敗時怎麼辦),會因為回覆裡剛好有「建議」「同意」,被選擇點判成「有人確認過」,「⚠ 找不到人確認過」的提醒就不出了。這正是這個提醒要抓的情況。
- 這是誤認,不是漏認。
- 只影響提醒文字與放行紀錄的標記,不影響擋不擋。
- 測試只涵蓋概括授權(`t_choice_clause_ok_reads_quotes` 的「概括授權 → 不算」)。同意的詞沒有對照案例,拿掉判斷也不會紅。
- 建議做法:值是空的時候,引句若是標頭帶「同意」的那筆回覆,就不能拿來當「人說的」。

## F2 同意判斷會把反問的語氣詞與讓步句型當成同意
severity: minor
blocking: no
引句:「(?:好|行|對|是|嗯|可以)(?:的|啊|喔|哦|呀|吧|啦)?」
依據: repro: `_so_no_consent("對吧")` 等,載入方式同 F1

```
None(算同意)   對吧、是吧、可以吧、嗯...、嗯…、嗯、好是好、可以是可以、行是行、我沒錯
```

- 「對吧」「是吧」是反問,在回問 AI;「嗯…」是猶豫;「好是好」「可以是可以」是「好是好,但…」的前半句。
- 這幾句拿掉標點後都只剩同意字加語氣詞,通過整句比對,判成同意。
- 計劃自己說「誤認比漏認嚴重」,所以這幾句應該多問一次。
- `t_spec_origin_agreed_not` 只放了帶問號的「對吧?」「好?」,沒放不帶問號的同一批詞。
- 這支指令只提示,所以等級是 minor。

## F3 「同意之後改口」的做法,工具本身產生不出來
severity: minor
blocking: no
引句:「之後有人對同一個值回答另有說法,那個值就不算同意;先說別的、後來才同意,以後面那筆為準。」
依據: repro: 同意 `P1`(值 70)之後,跑 `lumos spec-origin P_計劃 --answer v-00000000 --quote=不對,改成 100`

```
ask: [] [] []  from_agreed ['70']
rc=2  擋下:題號 v-00000000 不在這次的清單裡(先跑一次不帶 --answer 的看題號)
```

- `--answer` 只收「這次要問的題」的題號。已經同意的值不會變成題目(`_so_judge` 直接 continue),所以人沒有題號可以對它回答「另有說法」。
- `t_spec_origin_agreed_values` 裡的改口案例,是手寫一個假的 `答 v-00000000 另有說法「70」` 標頭才成立。
- 這條機制只有手改計劃才走得到,計劃與筆記卻寫成人說一句就能改口。
- 建議:計劃在〈它抓不到什麼〉補一句「同意後要改口,現在只能手寫標頭或改條款與測試」;或讓已同意的值也能出題號。

## F4 「原話 → 人同意的提案 → 測試輸入」的先後順序沒有測試守
severity: minor
blocking: no
引句:「            said = next((k for k, src in (("agreed", agreed), ("input", o["inputs"])) if src.has(kind, v)), None)」
依據: repro: 在複本把 `(("agreed", agreed), ("input", o["inputs"]))` 對調,跑 `python3.14 scripts/test_lumos.py -k t_spec_origin_agreed`

```
78 passed, 0 failed
```

- `_so_judge` 的說明寫「順序固定」,但對調後 78 個案例全綠。
- 一個值同時在人同意的提案和同一支測試的輸入裡時,分到「只在測試輸入找到,可能是巧合」或「人同意過的提案」,現有案例分不出來。
- 另外 7 處改壞我都有抓到(還原收尾的鬧鐘忽略、日期比較改反、略過日期檢查、拿掉 `on.clear()`、拿掉 `Comparer` 判斷、Kotlin 防竄改名稱規則還原、選擇點只收「不是原本就這樣」)。
- 只有這一處漏掉。

## F5 計劃寫「拿掉標點之後」,程式是連標點一起算 60 字
severity: minor
blocking: no
引句:「+    return (None if len(t) <= 60 and _lazy_re(_SO_YES_PAT).fullmatch(t) else」
依據: file: `scripts/lumos:19100`(`_so_no_consent`;`/Users/enzo/orca/workspaces/lumos-toolchain/sauger/scripts/lumos`)

- 計劃〈AI 自己補的決定〉第 2 點寫:「什麼算同意:整句(最多 60 字)拿掉標點之後,只剩」同意的話才算。
- 程式的 `len(t)` 在比對前就量了,算的是含標點、空白的全長。
- 例如「好」加 60 個空白或標點,會被判成太長而多問一次。
- 方向是多問,不是誤認,所以只是措辭不一致。

## 固定席

這次沒有附固定席節點(鏡頭計算超時),沒有筆記可以逐筆回答。我看了 diff 裡動到的筆記,判斷結果如下:
- `Systems/細節出處檢查`、`Systems/規格閘`:會被這次改動影響。F1 影響規格閘裡「找不到人確認過」那一句的判斷。
- `Systems/test-profile-multiplatform`、`Systems/test-guard`:會被影響。Kotlin 中文測試名的放寬我沒找到誤認或放行的問題。這兩篇筆記寫的行為與程式一致。
- `Issues/細節出處檢查第一段末輪小問題下一段先修` 八條的修法與測試對得上。

總結最高等級:major(F1,不阻擋)。
