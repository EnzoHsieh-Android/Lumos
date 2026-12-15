severity: major

## 作廢條目的續行前面隔了空行或註解行,續行會漏印,還會變成鄰居提示
severity: major
blocking: 是
引句:「kept = [ln for no, ln in enumerate(n.fm_lines, 2) if no not in dead and cont.get(no) not in dead]」
依據: rule:Projects/查脈絡不列作廢行_計劃#S1
file: `scripts/lumos:60720`(`_ns_summary_logical`;空行或不以前綴開頭的行會走 else,把 `last` 設成 None,所以後面更深縮排的行不記進 `cont`)
具體失敗場景:
- 輸入的摘要如下,條目乙標了作廢,它的續行前隔了一個空行(`parse_frontmatter` 讀區塊寫法時會忽略空行,所以讀的人看到的是同一條):
  ```
  summary: |
    WHY:乙 [status:superseded] [被取代:無 測試]

      乙的續行(空行後)
    WHY:丙
  ```
- 走法:`_ns_summary_logical` 讀到空行時進 else 分支,`last=None`。「乙的續行」就不會進 `cont`。`dead` 只含乙那一行,所以 `kept` 留下續行。
- 我跑了 `lumos context Systems/Blank`。標準輸出的 summary 是「乙的續行(空行後)」加「WHY:丙」。stderr 說隱藏了 1 條。作廢條目的內文照印,而且前面沒有任何標記,讀的人看不出它已作廢。
- 同一篇被別篇連到時,鄰居那行是 `Systems/Blank.md [done] — 乙的續行(空行後)`。提示取到的第一行是被藏條目的殘渣。
- 夾在中間的是 `# 註解` 這種不以前綴開頭、縮排跟條目一樣的行,也是同樣的結果。條目乙的「乙續」留了下來(`CommentMid` 實測)。
- 規格 S1 說「不印那一條與它的續行」。計劃的「不屬於任何一條的散行照留」並沒有說明這種內容該怎麼處理。
- 這份 diff 的四支測試,續行都緊接在條目後面,沒有任何一支覆蓋空行或註解行夾在中間的情況。
- 要修的話,續行的判法得跟 `parse_frontmatter` 一致(空行不斷鏈),或把這個限制寫進計劃並印出警告。
- 未能提供一條現成的測試紅燈指令。上面是手工對臨時筆記跑出來的輸出。

## 旗標對鄰居提示的效果沒有測試守著
severity: minor
blocking: 否
引句:「s = _context_view(env.notes[d], include_superseded)[0].fields.get("summary")」
依據: rule:Projects/查脈絡不列作廢行_計劃#S4
file: `scripts/test_lumos.py`(`t_context_include_superseded_flag`)
具體失敗場景:
- 具體合理的改壞:把鄰居那行寫死成 `_context_view(env.notes[d], False)`,帶旗標時鄰居提示仍會濾掉作廢條目。
- S4 的測試裡,被連的 A 的第一行 `WHY:甲條` 本來就有效,兩種寫法的提示都是「WHY:甲條」,所以這個改壞會照綠。
- 沒有任何一支測試在「帶旗標」時看一個第一行作廢的鄰居。S3 的鄰居測試沒帶旗標。
- 旗標接到鄰居提示這條路徑,等於沒人測。

## 其他逐項檢查,沒有發現問題
- 行號對齊:`_note_summary_entries` 用 `"---\n"+fm_lines`,第一行 fm 是第 2 行。`_summary_without_superseded` 的 `enumerate(n.fm_lines, 2)` 與它一致。
- 單行摘要:`summary: WHY:舊 [status:superseded]` 會整段被拿掉,不印 `summary:` 標題,stderr 說 1 條,實測符合。
- 摘要寫法:`|`、`|-`、`>` 都靠 `BLOCK_SCALAR_HEADERS` 讀得到,折疊寫法實測正常。
- 續行帶標記:標記在續行的合約會被濾掉,實測正常。
- 筆記物件:用 `copy.copy` 加換新的 `fields` 字典,沒有改到 env 裡那份。`cmd_context` 只有 `main` 一個呼叫點,所以不會有同一程序後面的讀者讀到被濾過的摘要。
- `_note_summary_entries` 與 `_ns_summary_logical` 多傳的 `cont` 是選用參數,預設 None,其他呼叫者行為沒有變。
- 測試:`python3.14 scripts/test_lumos.py -k t_context_` 77 個全過。
- 圖譜鏡頭:diff 沒有碰 search 的篩選。`Systems/lumos-cli-read` 的「search 預設排除 superseded 節點但不排除 stale」不受影響。新增的 KEY 與 WHY 句也寫明 context 只藏條目,不藏節點。

總結最高等級:major(作廢條目的續行前有空行或註解行時,內文照印,還會變成鄰居提示)。
