# r1 收貨紀錄(code-沒回答就停與安裝先同意)

standard,兩席(正確性、架構對齊,都是 claude-sonnet-5-6,全新):共 8 條,全是 minor,全折。

| id | 內容 | 重現 | 處置 |
|---|---|---|---|
| f1 | 推送閘的第 1 層清單與規格閘「細節出處」那行沒補停下來等 | HIT:讀 `_choice_push_ask_lines`、`_so_gate_line` | 折:兩處都補 |
| f2 | `lumos test-tools` 完整說明與「升級 Maestro」處方沒講要人同意 | HIT:讀 `_test_tools_full_lines`、`E2E_CHECKS_FIX` | 折:兩處都補;同類的驗收腳本兩句(升級 Maestro、裝截圖工具)一起補 |
| f3 | 瀏覽器下載那條指令沒釘版本 | HIT:`npm view @playwright/mcp dependencies` 顯示每版各自釘一版 playwright | 折:指令帶版本,附查版本的指令 |
| f4 | 「暫定」測試那句分「已經問了」與沒問,裁定沒有這條分界 | HIT:讀那一句 | 折:拿掉分界,依賴那個答案的測試與實作都停;可以先寫只限改 Lumos 本身 |
| f5 | 決策指到的 test-tool-hints 沒有內容 | HIT:那篇 `同意` 0 次 | 折:補一行 WHY 指回決策 d1 |
| a1 | 同 f5,管提示字的那篇沒有紀錄 | HIT:同上 | 折:同 f5 |
| a2 | Android 驗收手冊重述規則、沒指回單一來源 | HIT:讀那一句 | 折:補指路與「無人值守也一樣」 |
| a3 | 新常數前綴跟同區不同 | HIT:同區常數都是 `_CHOICE_` 開頭 | 折:改名 `_CHOICE_ASK_WAIT` |

## 分組(依根因)

1. 同類的印出點沒掃齊(f1、f2、a2):修前重搜 `_CHOICE_OPEN` 的使用處、「升級 Maestro」「裝好」的印出點。只報題數、不請人回答的「其餘 N 題」那幾行不補:同一段開頭已經有一句。
2. 指令沒釘版本(f3)。
3. 多加了裁定沒說的分界(f4)。
4. 筆記與命名沒跟鄰居一致(f5、a1、a3)。

- 正確性席說派工沒附固定席筆記(鏡頭超時),它自己讀了直接牽連的兩篇。

## 先查世界

- PRIOR-ART:第 2 組查 npm 套件庫的 `@playwright/mcp` 相依資料(https://www.npmjs.com/package/@playwright/mcp),每一版釘死自己的 playwright 版本,所以瀏覽器要照那一版下載。
- PRIOR-ART:其他三組是本專案自己的文字與命名,沒有外部做法可比,沒有上網查。
