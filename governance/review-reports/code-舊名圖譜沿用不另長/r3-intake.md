# r3 收貨紀錄(code-舊名圖譜沿用不另長)

## 派工與收貨

- 2026-12-06 派兩席全新代理(正確性-sonnet、架構對齊-sonnet),材料依 r3-dispatch.json:完整快照 r3-snapshot.patch(512 行,sha256 5b1941697f2ac20a309e11b684621afb6419a1362b0ed1508edb63e1be967706,範圍 c555d354e..26d52814f)、修補差異 r3-repair.patch(d9cec43ef→26d52814f)、來源 r3-repair-binding.json。派工詞禁讀 r1-、r2- 開頭的卷證。
- 派工前:`lumos loop fix-check code-舊名圖譜沿用不另長 --round r2` rc0「全部通過(194.3s)(修正前 d9cec43e → 修正後 26d52814)」;它點名的殺傷力配方 `guard kill Systems/canary-audit --id 259cf76bb8ae` 重跑 killed;`lint-new --diff c555d354e..HEAD` rc0 clean。
- r2 修補後跑的相關子集:vault_slug_round_trip 11/0、legacy_docs_knowledge 12/0、wire_suggestion 17/0、init 237/0、update 129/0、reinject 48/0、slug 15/0;check_d 第一次 40 過 1 紅、接著兩次重跑全綠(44/0),沒能重現那一紅,判為當時並行負載下的不穩定,不是這次改動(紅的那次輸出沒留下,只記這個事實)。
- 兩份報告從子代理逐字稿抽最後一則回覆存檔;report-normalize 都已正規化;架構對齊席 quote-check 全數錨定,refcheck 7/7 對得上;正確性席判 clean、沒有任何 finding;第一版報告沒有引句,要當載體記帳時被 canary record 擋下(未寫入帳),請該席原樣重交、只在各段補一行對得上凍結快照的引句,重交版 quote-check 全數錨定後才記帳。
- reflog 沒有席位造成的項目;兩席臨時目錄:正確性席自刪,架構對齊席由編排者刪。正確性席改壞驗證留下的 4 份 gctl-run 現場(含 dashrepo)確認沒有程序開著後由編排者刪除。

## 重現表

| id | 來源 | 重現 | 判定 |
|---|---|---|---|
| e6 | 架構對齊 F1 | HIT:cmd_init 與 cmd_update 各寫一次 print 擋下訊息加 return 2(文字已共用常數 `_VAULT_SLUG_UNKNOWN`) | 放行,理由見下 |
| e7 | 架構對齊 F2 | HIT:`_slug_of_vault` 與既有 `_vault_slug_of` 名字只差詞序;r2 已在說明互指 | 放行,理由見下 |

## 先查世界

- PRIOR-ART:(e6/e7,命名與重複兩行)沿用 r1、r2 查過的出處(None 與空字串的分工、轉換要能來回相等);這輪兩條都是命名與重複層次,不改行為,沒有新的方向要查。同類(兩支轉換同名相近)在 r2 已出現過一次(e5)且當時也是 minor,這輪沒有 major,不觸發查方向。

## 放行理由

- e6:文字已集中在一個常數,三處共用;剩下的是「print 到 stderr 再 return 2」這種專案裡逐處手寫的慣例寫法(架構席自己列了 scripts/lumos 前段多處同型),再抽一支只包兩行的函式跟鄰居反而不一致。`_no_vault_msg` 抽出來的理由是同一段六行訊息複製四份,這裡訊息本體沒有複製。
- e7:`_vault_slug_of` 是既有函式,吃 git 樹路徑字串、回資料夾全名;`_slug_of_vault` 回拼路徑用的 slug,兩支的差別已寫進 `_slug_of_vault` 說明(r2 e5 的修法)。改名會動 init、update、doctor 與筆記多處、只換名字不改行為;架構席也判結構對、只列 minor。

## 修補因果

- 本輪 e6、e7 的對象:e6 是 r2 修補(26d52814f)新寫的兩行;e7 的命名在第一個功能提交就存在。兩條都是寫法層次、沒有行為退化,不屬於「修補造成的錯」,regression-set 記 none。
- 正確性席對 r2 修補的三問結論:repair 案例修前 rc0 另建 docs/knowledge、修後 rc2 不寫檔;preserve 三種佈局修前修後 rc、目錄、紀律區塊路徑、Check D 相同;四處改壞各自翻紅。
