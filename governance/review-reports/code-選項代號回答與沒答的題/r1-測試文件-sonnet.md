severity: major

## F1 用 --asked 重登記「照這樣」的題會被擋,跟輸出叫人重登記的話不符
severity: major
blocking: 是
引句:「對到的是(念給那個人確認,錯了就重登記):」
依據: repro: 先用 `--asked` 帶 id `d-aad2bec4`(清單上的題)登記成 A(當時的做法,即「照這樣」),再用同一個 id 重登記成 B,命令是 `lumos spec-origin P_計劃 --asked q2.json --quote=b`。
```
擋下:第 1 題的題號 d-aad2bec4 不在這次的清單裡;不是清單上的題就不要寫 id。計劃沒有動
rc=2
```
(`--answer d-aad2bec4 --quote=…` 也一樣被擋。)
場景:人回「bbaa」,工具把某題記成「照這樣」。這題之後從「現在的清單」裡掉到 dropped,`_so_answer_target` 找不到它。工具印的是「錯了就重登記」,計劃〈AI 自己補的決定〉第 1 點的理由是「人改口時要能只改其中一題」,範圍 2 也寫「同一題後來又答一次,以後面那次為準」。實際上只有先前記成「另有說法」(against)的題能用 id 重登記;我試過,`d-da2c8d84` 重登記成功。記成「照這樣」的題,在手改計劃之外沒有任何路徑能改。測試 `t_spec_asked_claims` 的「改選之後」用的是不寫 id 的題,所以抓不到。沒寫 id 的題改選可以,是因為 id 由題目文字算出來、永遠找得到。
修法方向:`_sa_match` 認 dropped 的題號,或把輸出的「重登記」說清楚只適用於哪些題。

## F2 只由 A 到 H 字母組成的英文單字被當成選項代號
severity: minor
blocking: 否
引句:「是選項代號,沒有當時的題目與選項,以後沒有人看得懂;改用 --asked <題目.json> --quote=」
依據: repro: `lumos spec-origin P_計劃 --answer d-6c4533df --quote="cache"`
```
擋下:「cache」是選項代號,沒有當時的題目與選項,以後沒有人看得懂;改用 --asked <題目.json> --quote="…"
rc=1... (實際 rc=2)
```
場景:`_sd_only_codes` 只檢查每個字母是否落在 A 到 H。`bad`、`cache`、`face`、`head`、`each` 這類單字都會中,人用英文一個字回答時,`--answer` 被擋,訊息卻叫他用 `--asked`。手寫進〈需求原話〉的同樣單字,會被標成 `bad_quotes`,而且 `_so_human_source` 會略過它的數字原子。風險不大(單人、中文為主),但訊息會誤導,值得在計劃〈實務隱患〉記一句。

## F3 S7 綁的測試沒守「舊符號那段預設只印題數」
severity: minor
blocking: 否
引句:「其餘的題預設只印題數與怎麼展開;--all 才逐題印;機器讀的那份不變。」
依據: repro: 把 `_so_print_degraded` 傳給 `_so_print_rest` 的 `show_all` 改成 `True`(M12b),再跑 `-k spec_decisions_rest`、`-k spec_decisions_degraded`。
```
spec_decisions_rest:['5 passed, 0 failed']
spec_decisions_degraded:['1 passed, 0 failed']
spec_decisions_units_view:['30 passed, 1 failed']
```
場景:計劃範圍 5 第 11 點把「改動前出現過的符號」列為其餘只給題數的三處之一。但 S7 綁的 `t_spec_decisions_rest` 只有其餘的決定和寫死的值,沒有舊符號。只有沒綁 S7 的 `t_spec_decisions_units_view` 會抓到。`t_spec_decisions_degraded` 也只改成加 `--all` 就維持舊斷言,沒有新增預設模式的斷言。這是覆蓋可以更完整,不是條款沒守住。

## F4 問題單「規格閘一條綁多支測試時只印第一支」的根因寫得不精確
severity: minor
blocking: 否
引句:「彙總那一行取的是那一條第一支測試」
依據: file: `scripts/lumos:17640`(`_spec_gate_run_clauses` 的彙總迴圈)
場景:程式在 `prev[0] == "green" and v != "green"` 時會蓋掉第一支。所以第一支綠、第二支紅時,印的是第二支的方法名,不是第一支。問題單〈症狀〉說「只印第一支的名字」,〈修好條件〉要的「其中一支綠」測試案例,剛好就是這個蓋掉的分支。現象(多支只印一支)成立,「第一支」這個說法不精確。

## 其他確認
- 題 1 的 `CSharp改壞檢查只能逐支測試跑太慢`:程式有註解「合併快篩只認 Gradle 單元測試任務,C# 平台一律逐支跑」,站得住。
- 題 3 的 `起點不在主線時證據包產不出來`:程式 `base_not_mainline` 回 rc 4,站得住。
- 題 5 的 `記帳標發現分類要嘛全標要嘛被擋`:`--finding-kind 要每條發現各標一個` 回 2,站得住。
- 題 6 的 `提交時查刪掉的東西會超時放行`:程式有「超時降級…先放行」,站得住。
- `付款與並行…沒被判成高風險`:我沒有逐條重現,只確認程式裡有那句「沒命中風險型樣」。
- 六張問題單與 diff 都沒有真實公司名、個人 email、憑證或本機使用者路徑(grep `/Users/`、`@…`、`enzo`、`token`,只命中治理帳的 SPEC token 與 commit 短碼)。

## 改壞表(在複本上改 `scripts/lumos`,只跑綁定的 `-k` 子集)

| 改壞 | 條款 | 結果 |
|---|---|---|
| as_is 恆為 True | S1 | 紅 |
| 選項行不寫進計劃 | S1 | 紅 |
| 逸出(`_SD_FULL`)不做 | S1 | 紅 |
| 同題重複不擋 | S2 | 紅 |
| 字數少於題數也收 | S2 | 紅 |
| `--answer` 代號不擋 | S2 | 紅 |
| 選項不存在不擋 | S2 | 紅 |
| AI 來源不擋 | S2 | 紅 |
| 回覆長度不限 | S2 | 紅 |
| 手寫代號不提醒 | S2 | 紅 |
| 原話下不附選項 | S3 | 紅 |
| 已問過的題不寫選了哪個 | S3 | 紅 |
| 標頭與選擇一致性不查 | S3 | 紅 |
| 選項行數不查 | S3 | 紅 |
| 所有選項都算同意 | S4 | 紅 |
| 改選後前次仍算 | S4 | 紅 |
| 人說的也算選項 | S4 | 紅 |
| 代號數字算人說的 | S4 | 紅 |
| 取前六個 | S5 | 紅 |
| 當時答過也算問過 | S5 | 紅 |
| 再列出的仍算沒答 | S5 | 紅 |
| 推送前不提醒 | S5 | 紅 |
| 選擇點不多一行 | S5 | 紅 |
| 動工前材料也附 | S5 | 紅 |
| 沒答段不印 | S5 | 紅 |
| 材料 `known` 不含沒答的 | S5 | 紅(`dedup`) |
| 工具檔只看檔名 | S6 | 紅 |
| 工具鏈 repo 也跳 | S6 | 紅 |
| `mine` 不排工具檔 | S6 | 紅 |
| `tip` 當工作目錄比 | S6 | 紅 |
| diff 不排除工具檔 | S6 | 紅 |
| 其餘恆逐題印 | S7 | 紅 |
| 決定那份的其餘恆逐題 | S7 | 紅 |
| 舊符號恆逐題 | S7 | 綠(只有 `units_view` 紅,F3) |

`M10g` 是等價變異(`after` 是非空 dict,`if after` 與 `is not None` 行為一樣),不計。

改過舊斷言的 dedup、degraded、reminder、units_*、print_cap:都守著原本的事,沒有放寬。這幾支多加的是 `--all`、`same_as=` 和 `unconfirmed` 欄位,新增了斷言。dedup 的「指到沒答過的」從預期 `None` 改成 `wait`,是這次新行為(沒答的題現在算已知題號)。測試標籤仍寫「當沒填」,措辭過期但斷言是對的。

## 文件照做
我在臨時 repo 照 05、03 手冊和 `--help` 實做了一遍,以下都對得上:出題、`--decisions before` 收件、`--asked` 題目檔格式、`bbaa` 與 `1B 2A…` 的拆法、被擋時的離開碼與訊息、`--decisions after` 附上的選項與「沒人回答的題」兩段。
- 規模:4000 筆帶選項的原話跑 `--json` 約 2.2 秒,跟驗證紀錄寫的量級一致。
- 手冊、`--help`、計劃三處的講法一致。手冊沒列選項數 2 到 8、鍵 A 到 H、最多 20 題這些限制,只有計劃有。AI 照手冊做出超限的題目檔時會被擋,不會做錯,所以不另報。
- F1 是唯一一處照文件做會不通的地方。

## 固定席
本次沒有附固定席節點(`LUMOS-LENS` 未附,鎖狀態未知)。我自己對 diff 牽連的節點判了下面幾條。
- `Systems/細節出處檢查`:新增的四條 WHY 各有 `[test:]`,`lumos lint` 回 0 問題;邊界段新增 `_sa_` 前綴。實際承載選項代號邏輯的函式叫 `_sd_codes`、`_sd_only_codes`、`_sd_code_tokens`、`_SA_*`,前綴沒有統一,只是歸屬說明稍亂,不影響行為。
- `Projects/沒講定的決定改成直接列_計劃`:第 6、10 點已加「已翻案」註記並指向新計劃,沒有破壞該計劃其他條款。
- `Projects/選項代號回答與沒答的題_計劃`:`lumos spec-trace` 七條都綁了、0 未標、0 懸空。範圍 6、7 的 noclause 寫法合規。
- 「先問的五題必須不變」:`t_spec_decisions_unconfirmed` 與 `units_view` 的 `ask` 斷言未改動,取前六個的變異會紅。我沒有另外對舊版跑差異比對。
- 前一個計劃的 dedup 假設(沒答過的題不會被認):已翻案,新行為由測試守住。

一句總結:測試很紮實(33 個合理改壞只有 1 個漏網,且仍被另一支測試抓到),主要問題是 `--asked` 對「照這樣」的題無法重登記(F1),與計劃「人改口時要能只改其中一題」和工具自己印的「錯了就重登記」不符;其餘為輕微問題。

Cleanup 已做:`rm -rf /tmp/lumos-seat-work/code-選項代號回答與沒答的題/測試文件-sonnet` 與我自己建的 `gctl-so-jqfh6s1b` 暫存 repo 都已刪除。我沒有碰 `.warming` 鎖檔。
