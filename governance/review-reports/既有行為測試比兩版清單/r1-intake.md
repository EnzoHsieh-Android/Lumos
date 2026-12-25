preflight-4: ran

# 第一輪設計審收貨

前掃的逐條處置在 `r1-preflight.md`。六席 36 條:major 19、minor 17、blocker 0。引句全部錨得到,引用的檔案都存在。

使用者 2026-12-25 裁「換」:選擇點檢查不再跳過標既有行為的條款、風險低的改用現成函式、風險高的只提醒。「風險高多一道擋」與「取出舊版本列清單」兩件拿掉。

編號:arc=架構對齊、cor=正確性、rol=回滾、int=整合、res=資源併發、bnd=邊界,數字是該席報告裡的順序。

## 重現

| 編號 | 怎麼試 | 結果 |
|---|---|---|
| cor3、rol3 | 小 repo 用 `merge --no-commit` 後加計劃再提交,`git log --diff-filter=A` 查 | HIT:查不到;加 `-m` 回那個合併提交 |
| int1 | 小 repo 帶子模組,拿 `_ns_tr_judge` 問子模組裡的測試 | HIT:只看樹會找不到;這支函式回判不出 |
| int2 | Jest 平台根 `a[b]`,計劃後才寫的 `it's new`,同名字先寫在 docs/ | HIT:舊寫法沒有測試守;新做法回沒有 |
| bnd2 | C# 綁 `PayTests.Refund_ok`,只拿方法段找 | HIT:只看方法名就找得到,繼承來的不會被擋(讀碼推得,沒有另造繼承的樣本) |
| rol5 | 讀 `_clause_block_sha`,會剝掉 `[keeps]` 再算 | HIT(讀碼) |
| cor2、bnd1 | 讀 `_test_in_tree`:只找方法名,不看類別 | HIT(讀碼),新做法仍有,見放行理由 |
| 其餘 | 問題所在的機制整件拿掉 | 沒有另外重現 |

## 逐條去向

| 編號 | 去向 |
|---|---|
| arc1、res1、res3、bnd6、bnd8 | 折入:不再取出舊版本的檔,列樹、上限、暫存、檔名、過量讀取都沒有了 |
| arc2 | 折入:不另寫 C# 類別解析 |
| arc3、arc4、int3、int4、int5、int6 | 折入:風險高不擋、不設生效日、推送前不查;撤除條件改用選擇點帳量得到的 |
| cor1 | 折入:舊版本沒有那個資料夾而歷史完整時判當時沒有 |
| cor3、rol3 | 折入:git log 加 `-m`;推送前不查,草稿不受影響 |
| cor4 | 折入:寫進實務隱患 |
| cor6、res2、bnd7 | 折入:拿掉不連外的說法,照實寫部分複製可能連網、有單次上限 |
| rol1、rol4 | 折入:訊息給走得通的出路(改風險高或靠人驗);使用者改變不了的情形只印沒驗 |
| rol2 | 折入:推送前不查,做完的計劃不會被追溯 |
| rol5 | 折入:選擇點不再跳過,補標沒有好處 |
| rol6 | 折入:回退節重寫 |
| int1、int2、int7 | 折入:子模組歸驗不了;引號與方括號補反方向;預期值表八條各一列 |
| int8 | 折入:收尾列出要改的地方 |
| res4 | 折入:沿用既有的整組 20 秒、單次 8 秒 |
| bnd2 | 折入:只看方法名,繼承來的找得到 |
| bnd3 | 折入:風險低時設定壞掉會先在綁定檢查被當成找不到而擋;風險高只提醒 |
| cor2、bnd1 | 放行:同名方法在別的類別會判早就有;C# 有選擇點檢查,標錯仍要受檢 |
| cor5、bnd4、bnd5 | 放行:少見、方向是誤擋,有出路;寫進實務隱患 |

## 先查世界

- 守的測試要不要分新舊。PRIOR-ART: Google 的差異式變異測試照覆蓋率找蓋得到那一行的測試(https://arxiv.org/pdf/2102.11378 );PIT 沿用存活結果的條件是蓋得到的測試沒變(https://pitest.org/quickstart/incremental_analysis )。採用「不分新舊」。以上讀的是搜尋結果的摘要,沒有逐頁讀原文。
- 測試是不是早就有。PRIOR-ART: SWE-bench 把事前事後都該過的測試另分一組(https://huggingface.co/datasets/princeton-nlp/SWE-bench_oracle_llama/raw/main/README.md ),靠實跑分組;舊版本要能建置才跑得起來,不採用,改到舊版本的測試檔找名字。
- 歷史沒抓全。PRIOR-ART: git 文件寫淺複製把邊界提交當成沒有上一個(https://git-scm.com/docs/shallow );採用 `git rev-parse --is-shallow-repository` 認。
