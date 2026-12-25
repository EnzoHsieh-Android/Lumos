# 第二輪設計審收貨

六席 24 條:major 8、minor 16、blocker 0。引句全部錨得到,引用的檔案都存在。

編號:arc=架構對齊、cor=正確性、rol=回滾、int=整合、res=資源併發、bnd=邊界,數字是該席報告裡的順序。

## 重現

| 編號 | 怎麼試 | 結果 |
|---|---|---|
| bnd1、arc1、cor3、res1、int1 | 讀 `_NsTrJudge.__call__`、`_tree`;小專案把 Jest 設定名寫錯時實際拿到 `('skip', '平台跳過')` | HIT |
| cor2、bnd3 | 兩席各自在小 repo 實跑,上一版只取第一個;我讀碼確認寫的是 `^` | HIT |
| bnd4 | 小 repo 有 `a[b]` 與 `ab`,用 `:(glob)a[b]/**/*.js` 找只在 `ab` 的字 | HIT:找得到;跳脫成 `a\[b\]` 後找不到,`a[b]` 裡的照找得到 |
| rol1 | 讀 `_choice_clause_fix`、`_clause_block_sha`、規格閘那道檢查 | HIT(讀碼;該席有實跑) |
| rol2、cor5 | 讀 `_choice_disposition`、`_choice_bound_names`:不看 `[keeps]` | HIT |
| res2 | 讀 `_plan_first_commit`、`_plan_head` | HIT |
| int2 | 讀 `_submodule_hit`:只列 160000 | HIT |
| cor1、res4、res5 | 讀 `_choice_kill_guard`、`_choice_kill_judge` | HIT;跟一般條款的測試同一套規矩 |
| arc2、arc3、arc4、int3、int4、cor4、bnd2、res3 | 逐句對程式與筆記 | HIT |

## 逐條去向(全部折入)

| 編號 | 去向 |
|---|---|
| bnd1、arc1、cor3、res1、int1、res3、arc2 | 改用 `_test_in_tree` 的固定代碼;沒有 skip、沒有整組預算、不看現在的清單、不用多交平台索引 |
| cor2、bnd3 | 每一個上一版都找,任一個有就算;S4 的例子把測試放在被併進來的那一側 |
| bnd2 | 結果表加順序,先中先算;一個提交都沒有時全列 |
| res2 | 第一次提交那一步把沒查成與沒進歷史分開 |
| bnd4 | 拼平台根時跳脫樣式字元 |
| int2 | 平台根在內層 repo 歸驗不了;平台根是整個 repo 的那種寫進會誤擋 |
| rol1 | 處置訊息改成另開一條不標的條款;S3 加驗 |
| cor1、res4、res5 | 不另設寬待(標錯又會有好處);後果與出路寫進實務隱患 |
| rol2、cor5 | 回退節改正 |
| cor4 | 會誤放的範圍改寫成任何同副檔名的檔 |
| arc3、int3 | 收尾清單補齊 |
| arc4 | 寫明另一個呼叫端照舊 |
| int4 | 訊息列出改風險高還要補什麼 |

## 先查世界

- 判定結果怎麼分類。跟第一輪「git 沒查成跟沒有分不開」同一個根因、這一輪又有重大,所以連方向一起查。PRIOR-ART: GNU grep 用離開碼分開「沒有」與「出錯」(https://www.gnu.org/s/grep/manual/html_node/Exit-Status.html );git grep 找不到回 1(https://docs.rs/git-spawn/0.2.0/src/git_spawn/command/grep.rs.html )。採用:只看代碼,不看文字。
  方向:對 — 要換的是接在哪一層:改接回代碼的那一支,不接回中文原因的那一支。
- 標既有行為的條款有存活時補什麼。PRIOR-ART: 替既有行為補測試是常見做法,叫特徵測試(https://en.wikipedia.org/wiki/Characterization_test )。採用「可以補」,但本專案的標記講的是測試早就存在,所以綁到另一條。
- 平台根帶樣式字元。沒查網路,直接用 git 實跑確認跳脫有效。
