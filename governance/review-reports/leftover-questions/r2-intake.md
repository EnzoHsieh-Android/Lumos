# 第 2 輪收貨紀錄

四席都是 claude-sonnet-5-6(從逐字稿的 model 欄核對)。引句全數錨定、引用的檔都存在。只有同一家模型審過。

## 編排者重現

| id | 席與編號 | 重現 | 結論 |
|---|---|---|---|
| b1 | 正確性 F2、邊界 F1 | 讀 `_sa_answer`(只比 `key == now`)、`_sd_asked`、`_sd_view`:不是「照這樣」的回答被 same_as 指到就進「人說過不要這樣」;兩席各自實跑到同一個輸出 | HIT,折:整件移到下一份,由工具認得第三種回答 |
| b2 | 正確性 F1、整合 F2 | `_sd_view` 只排除題號在已答清單裡的;不帶題號的回答對不到那一題 | HIT,折:同 b1 |
| b3 | 邊界 F2 | 讀 `_sa_codes`:夾了別的字整份不收 | HIT,折:同 b1;回別的話照格式手寫 |
| b4 | 整合 F1 | `now` 是空字串時「照這樣」永遠為假 | HIT,折:`now` 寫建議答案的代號;原本要改訊息的那一項拿掉 |
| b5 | 整合 F3 | 讀計劃文字,兩種都是待人 | HIT,折:還沒問的 `待查`、問出去的 `待人`,題目文字寫上選項 |
| b6 | 整合 F4 | 讀計劃文字 | HIT,折:同 b1;「照建議」寫明只算問出去的那一批 |
| b7 | 整合 F5 | 讀計劃文字,已決那種沒有標記 | HIT,折:這一份不再有「你先弄」改成已決的路;AI 定的一律以「AI 定:」開頭 |
| b8 | 整合 F6 | 讀計劃文字,評分材料沒有程式改動與該人定的清單 | HIT,折 |
| b9 | 架構對齊 F1 | `_pq_rule_problems` 只擋不可逆的自答,不擋延後 | HIT,折:不做改記自答「AI 定:不做」,不可逆的工具本來就會擋 |
| b10 | 架構對齊 F2 | 原定義 `source` 是出處 | HIT,折:寫明是擴充與為什麼不走決策 |
| b11 | 正確性 F4、邊界 F3 | 讀計劃文字 | HIT,折 |
| b12 | 正確性 F6、邊界 F4 | `_SA_MAX = 20`;寫窄後最多一次問 21 題 | HIT,折:手冊寫一份最多 20 題、照順序分兩份 |
| b13 | 邊界 F5、整合 F9 | `_so_quote_rows` 只有帶「答」的標頭才讀「問的是」 | HIT,放行:打開計劃看得到;讀法要跟第三種回答一起改,已列進下一份的接手清單 |
| b14 | 正確性 F3 | `_so_gate_line` 被換掉的那行含題數 | HIT,折:只換掉條款統計那一段 |
| b15 | 正確性 F5 | `_so_quotes` 同號兩筆都不算 | HIT,折:手冊寫編號取下一個沒用過的 |
| b16 | 整合 F7 | 技能由安裝腳本連到家目錄,初始化不裝 | HIT,折:寫明怎麼放 |
| b17 | 整合 F8 | `Systems/細節出處檢查` d2 原文 | HIT,折 |
| b18 | 整合 F10 | 兩處手冊原文 | HIT,折 |

邊界席與整合席數「散文寫的」得 39 份、計劃寫 38 份:39 份是「沒有算數的」全部,含 1 份寫了但不算數、1 份生效日前的;38 份是生效日後而且完全沒有 Q 筆的。兩個數字都對,口徑不同,計劃寫的是後者。

## 先查世界

「你先弄」這一組根因連兩輪都有重大發現,第二次被打穿。
PRIOR-ART: MCP 的提問規格把回應分成 accept、decline、cancel 三種(https://modelcontextprotocol.io/specification/2025-11-25/client/elicitation );LangGraph 舊版的人類回應分 accept、ignore、response、edit(https://reference.langchain.com/python/langgraph.prebuilt/interrupt/HumanResponse/type );兩處都沒有「交給 AI 決定」這一種,但都把「沒有給答案」跟「不同意」分開。
方向:要換 — 靠手冊教 AI 繞過只有兩種回答的工具行不通,要讓工具多認一種;https://modelcontextprotocol.io/specification/2025-11-25/client/elicitation 、https://reference.langchain.com/python/langgraph.prebuilt/interrupt/HumanResponse/type 。協調者 2026-12-27 裁:獨立成下一份計劃,這一份拿掉。

PRIOR-ART: 用待決問題的狀態分開「還沒問」與「問出去了」(b5、b9)— 沿用既有六種狀態,沒有查外部。

## 協調者加的量測

「一次問完」那一邊 274 題,兩位盲判都說歸錯的 146 題(53%);判法寫窄後 352 題中 81 題(23%),漏在別處的從 32 題降到 2 題,題數沒有降(每場 7.6 變 9.8)。提示、封存指紋與結果在 `governance/eval/leftover-questions-2026-12/`。

機檢:msg-misleading 正確性-sonnet#F2,邊界-sonnet#F1
