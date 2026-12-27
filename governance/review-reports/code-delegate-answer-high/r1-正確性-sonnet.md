severity: minor

## F1 同一筆原話下面兩行「問的是」中間空一行,後面那題被悄悄丟掉,錯誤訊息還說沒寫

severity: minor
blocking: 否
引句:「elif (hand := next((x for x in (cur, was) if x and x.get("handed")), None)) and ln.startswith(_SD_ASKED):」
file: `scripts/lumos:20590`
依據: repro: 載入 `scripts/lumos`,對「`交給AI Q3、Q5` + 引用行 + `(問的是:Q3 甲題)` + 空行 + `(問的是:Q5 乙題)`」呼叫 `_so_handed` 與 `_pq_handed_quote`
```
== blank between asks [(['Q3', 'Q5'], [('Q3', '甲題')])]
   Q3 None
   Q5 原話 Q4 下面沒有寫當時問的是什麼(寫法:  (問的是:Q5 <題目逐字>))
```
- **失敗場景**:AI 照手冊手寫一筆原話,兩行「問的是」之間多空一行(Markdown 裡很常見)。`question-set Q5 status=交給AI` 會回 2,訊息說「下面沒有寫當時問的是什麼」,但那一行明明寫了。
- **原因**:空行讓 `opts` 在下一輪變成 None,而第一行「問的是」之後 `cur` 也是 None,所以後面那行落進最後的 `else`,沒有任何提示。
- **後果**:方向是擋下,不是放行。但手冊寫「被擋就留 `待人` 再問」,AI 可能因此多問人一次,或找不出原因。
- **建議**:空行時保留 `opts`,或在訊息裡補一句「兩行之間不要空行」。

## 兩處沒人看過的修補
- **① 對照測試改成人讀版整份比:對。** `new[:at] + new[at+3:] == old` 再加長度檢查,找不到那一段時 `at == len(new)`,長度條件會讓它紅,不會假綠。`-k t_handed` 是 98 passed、0 failed,含 S6 三條。我沒有另外做改壞驗證。
- **② 手冊補「五題扣掉已交給 AI 的就沒題可問時加 `--all`」:對。** 交給 AI 的題不會離開工具清單,所以只有 `--all` 看得到其餘的題,跟計劃〈已知限制〉那句一致。前五題只有部分交出去時,答掉剩下的題會讓後面的遞補進來,不需要這個旗標。

## 固定席筆記:會不會破壞它
- **lumos-cli-read(search 預設排除 superseded)**:不會。diff 沒動搜尋,只加一行 lint 說明。
- **design-loop、pitfalls-code-loop(處置閘、風險分級)**:不會。`_pitfalls_stage` 只多列「交給AI」狀態的題。
- **bound-tests-gate、guard-kill、lumos-cli-lifecycle、測試假綠形態**:不會。diff 沒碰合約測試真跑、guard kill、re-inject,也沒改既有修 bug 的翻紅釘。
- **規格閘(固定席外,有改到)**:`_door_line_scans` 抽出來後跟原本的判法逐項一致,`t_door_scan_logic_version_pin` 4 passed。
- **其餘只列名的節點**:沒有打開讀。

## 看了哪些、跑了什麼
- **讀過**:`r1-pack.patch` 全部、`r1-unseen.patch`,以及 `scripts/lumos` 裡讀原話、待決問題讀寫、規格閘、推送前提醒與寫回原話的相關函式。
- **直接呼叫函式試過的輸入,除 F1 外都照預期**:
  - 同一筆交兩題。
  - 題號跳號。
  - 同一題兩筆原話:取檔案裡最後一筆;題目改過字就擋。
  - 題目以括號結尾。
  - 全形括號的「問的是」:擋下。
  - 題目裡帶反引號。
- **讀程式確認**:
  - `--answer` 的 Q 編號用原文正則算,含交給 AI 的那幾筆,不會撞號。
  - 改口改成已決後不再列。
  - 清單讀不懂時走擋下或一句提示。
- **接上主線**:`.lumos/lint-waivers.json` 只有新增 230 行、沒有刪除,沒有重複的「指紋+檔」。
- **跑的測試**:`-k t_handed`(98 passed)、`-k t_door_scan_logic_version_pin`(4 passed)。

## 沒驗到
- 沒跑整套測試;秘密掃描那 23 筆放行沒有逐筆打開看。
- 主線新進的測試名額與歷史取回,跟這條分支的互動沒有實跑。
- 證據包 E 開頭的各筆沒有逐筆判讀(都是放行清單,屬資安席範圍)。
- 一個沒列為發現的觀察:人改口、題目退回 `待人` 之後,舊的「交給AI」原話仍在,之後可以用它再把同一題登記回 `交給AI`。這需要 AI 違反手冊才會發生。

臨時目錄 `/tmp/lumos-seat-work/code-delegate-answer-high/正確性-sonnet` 已刪。repo 裡沒改任何檔。

最高等級:minor
