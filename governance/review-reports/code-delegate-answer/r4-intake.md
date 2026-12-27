# 第 4 輪收貨紀錄

一席 claude-sonnet-5-6(從逐字稿核對),複看第 3 輪的修補。引句全部錨到;沒有動過 repo。報告存自逐字稿最後一則回覆,沒有改字。

## 重現

| 編號 | 席 | 結果 | 怎麼重現 |
|---|---|---|---|
| c14 | 單reviewer F1 | HIT | 另一支測試檔有共用常數 `const val PAGE = 3000`、退款測試 t3 沒用到這個值:登記回 2 講「退款」;拿掉常數檔回 0 |
| c15 | 單reviewer F2 | HIT | 重列的決定位置是 `app/S1Client.kt` 或 `app/s1/Upload.kt`,退款在 S3:兩種都沒抓到;`app/Upload.kt` 抓得到「退款」 |
| c16 | 單reviewer F3 | HIT | 沒綁條款的測試 `assertEquals(1, f("退款上限 3000 元"))`:回 0,應該擋 |
| c17 | 單reviewer F4 | 採信 | 讀程式:編號寫成範圍時只認頭尾;沒有另外跑 |
| c18 | 單reviewer F5 | 採信 | 讀測試:全小寫認不出時落到「每一條都算」,守不住忽略大小寫;沒有另外跑 |

c14 是第 3 輪改壞的(修前收、修後擋);c15、c16、c17 修前也漏,是原有漏查。

## 分組與修法

1. **靠比對文字猜一題牽涉到什麼**(c14–c18;連三輪同一組,第 2 輪 c8、第 3 輪 c10–c13):不再補,整段拿掉。
   - 會需要猜,是因為那一題要離開先問的清單。協調者 2026-12-27 裁定改成不離開:照舊列著、標「已交給 AI 先做」、不算進五題名額。
   - 猜牽涉到什麼的三個函式與收走題目的類別全部刪掉;為了它改過的 `_so_occs`、`_so_items`、`_so_judge`、`_so_answer_target`、`_sd_push_remind` 還原成主線原樣。
   - 前四輪找到的繞過寫法收成一支測試,確認標了之後一題都沒少(t_handed_item_never_hides)。

## 先查世界

- 組 1 PRIOR-ART: 分析工具要不漏就得多算,多算就誤擋,誤報太多就沒人用。排除「整份計劃有這種字就擋」:真流程寫死的值 145 題擋 139、決定 507 題全擋、現有計劃 4450 題擋 3737。https://cacm.acm.org/magazines/2015/2/182650-in-defense-of-soundiness/fulltext https://arxiv.org/pdf/1812.05033
  方向:要換 — 同類工具用明講的標記加人核可,不靠字詞推斷有沒有危險;照這個方向改成就地標註。https://developers.databricks.com/docs/appkit/v0/api/appkit/Interface.ToolAnnotations https://vercel.com/kb/prompts/add-human-approval-to-agent-actions
  已攤給協調者裁:選 A 加調整(標註、不離開清單、不占五題)。這是改掉協調者自己定的「移出前五題」,標 AI 代裁、待主人複核。

preflight-4: ran
