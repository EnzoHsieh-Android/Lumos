severity: minor

這次修補的結構跟鄰居大致一致。有兩處命名或寫法不同,沒有第二套做法,也沒有跨層直呼。

**1. 分層與依賴方向**
- 新增的 `_sd_answers` 放在 `_sd_asked` 旁邊(`scripts/lumos:20975`),屬於 `_sd_*`(沒講定的決定)那一層。
- `_so_answer`(`scripts/lumos:20726`)呼叫 `_sd_answers`,方向跟它原本就呼叫 `_sd_find_group`、`_sd_asked_line` 一樣,不是新開的跨層呼叫。
- `_sd_asked` 與 `_sd_view` 都改成共用 `_sd_answers`,舊的 `_sd_said` 已刪,沒留兩套讀回答的函式。
- 這一問沒有不對齊。

**2. 命名與錯誤處理**
- 命名:`_sd_answers` 回傳 `{題號: 那一筆原話}`,`_sd_asked` 回傳 `{題號: 那一行字}`,都用 `_sd_` 前綴,符合同層慣例。
- 輸入驗證:`_sd_answers` 沒有新增錯誤路徑,擋下與印訊息仍走原來的 `_so_answer_refuse`,沒有改變。
- 唯一的不一致在 `_so_answer` 內(`scripts/lumos:20728`)。鄰居 `_so_answer_atoms`(`scripts/lumos:19406`)讀回答的值時用 `q["answer"] or {}` 的方式防空。新寫法是自己把值重組成 `[{"value": x}]`,形狀要跟 `rep["ask"]` 裡 `values` 的格式(`scripts/lumos:20574`、`20742` 取 `v['value']`)人工對齊。結構沒錯,但同一件事有第二種手寫形狀。

**3. 第二種做法**
- 沒有引入新做法。`_sd_said` 已併進 `_sd_answers`,沒有並存。
- 測試端改用 `*((... ) for k ... for x ...)` 展開迴圈,是測試寫法的整理,沒有第二套測試機制。

**發現**

1. 回答值的形狀在 `_so_answer` 內手工重組,沒有走既有的取值慣例。
severity: minor
blocking: 否 結構與呼叫方向都對,只是同一個資料形狀 `[{"value": x}]` 在這裡手工重建一次,跟鄰居 `_so_answer_atoms` 讀 `q["answer"]["values"]` 的做法不同;風險是以後 `values` 的形狀改動時這一處容易漏改。
依據: file: `scripts/lumos:20728`
引句:「qid, hit, asked = g["id"], [{"values": [{"value": x} for x in last["answer"]["values"]] if last else []}], [_sd_asked_line(g)]」

⚠ 沒有需要交給編排者判斷的項目。
