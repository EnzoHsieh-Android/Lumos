severity: clean

這次修補沒找到要擋的問題。上一輪三個重大問題都修好了,我查到的範圍內沒看到修補弄壞別的行為。這不是整體無回歸保證,只涵蓋下面跑過和讀過的部分。

環境:repo `/Users/enzo/harness/lumos-toolchain-keeps-list`(HEAD `f3bca65a2`,唯讀)。改壞實驗在 `--shared` clone 做,那個臨時目錄已用指定的字面指令刪掉。

## ① 上一輪三條是否真的修好

**A(寫回指令叫人把新測試綁到 `[keeps]` 條款):已修。**
- 輸入與預期:判讀第 3 層、引的條款標 `[keeps]`,跑 `situation-rule --point`。應以離開碼 2 擋下,訊息叫人另開一條,且不出現「在那條條款補」。
- 修後:`-k choice_layer_accepts` 7 過 0 敗。
- 修前行為(把 `out["cite_keeps"] = True` 改成 `pass`):「S3 寫回指令照第 3 層擋…」轉紅,印出舊句「在那條條款補一支驗到這個邊界的測試、綁到它的 [test:]」。

**B(Jest 帶點號的名字只找後半截):已修。**
- 修後:`-k t_keeps_` 91 過 0 敗。
- 修前行為(拿掉 `_keeps_find` 的 `dotted=False`):`-k t_keeps_absent_low_blocks` 是 9 過 1 敗,紅的是「S5 Jest 名字帶點號…」。

**C(兩份手冊沒講例外):已修。**
- 我逐處讀了修補差異:`choice-points.md` 第 3 層那段,以及 `06-代碼審與推送.md` 第 27、29、30 列,都補上了 `[keeps]` 另開一條。
- `--gap` 的說明文字也一併補了。這項只有讀文字,沒有行為測試。

## ② 修補有沒有弄壞別的行為

**`_situation_rule_point_seg` 新增段**(讀碼):

| 情況 | 結果 |
|---|---|
| 守的測試算不出來、逾時、帳讀不到 | 在新段之前就 return,不會走到 |
| 沒有判讀,或判讀檔讀不到 | `seg[0]` 是 None,`cite` 是 None |
| 引的條款已不在 | `gone`,不標 |
| 讀端現場是 None | `seg[0]` 同時是 None;就算傳進去,`_choice_clause_kind` 也回 `gone` |
| 判讀是別的層 | `cite_keeps` 只有第 3 層分支會讀 |

`sc["ctx"]` 由 `_choice_seg_fill` 在非空輸入時一定寫入,這裡固定傳一筆。

**引一般條款時訊息照舊**:把 `how` 改成恆走 `[keeps]` 版,`-k point_gap` 有 2 支轉紅(`t_situation_rule_point_gap_kotlin` 的 S6、`t_situation_rule_point_gap_csharp` 的 S11),13 過 2 敗。正常版是 15 過 0 敗。

**`dotted=False` 會不會誤擋合法綁定**:跟規格閘的取法一致。
- 規格閘走 `clause_bindings` → `_classify_one` → `_test_ref_hit`(預設 `dotted=False`)。
- 直接呼叫函式實測(`python3.14 -B -c` 載入 `scripts/lumos`,方法集合含 `test_bar`、`total`、`cart.count`、`M5`):

| 綁定名 | 規格閘認到 | `_keeps_find` 修前找 | 修後找 |
|---|---|---|---|
| `TestFoo.test_bar`(pytest) | 認不到 | `test_bar` | 整串 |
| `cart.total`(Jest) | 認不到 | `total` | 整串 |
| `cart.count`(Jest) | 整串認到 | `count` | 整串 |
| `PayTests.M5`(C#) | 認到 `M5` | `M5` | `M5` |

- 非 C# 的「類別.方法」本來就過不了規格閘的條款綁定,所以這次修補沒有讓原本能過的寫法變成被擋。
- C# 照舊放行,`t_keeps_existed_low_passes` 在 91 過的那一組裡。
- Kotlin、Swift、Go 沒有逐一實跑,依據是同一條程式路徑。

**同族有沒有漏**:
- 我在 `scripts/lumos` 與三個 lumos skill 資料夾搜了「綁到、綁上、原條款、那條條款」。第 3 層的處置句(存活清單、推送閘、整條放行、草稿、寫回指令、手冊)都有 `[keeps]` 分支,或只在非 `[keeps]` 的條件下印。
- 拿綁定名去舊版本找的只有 `_keeps_find` 這一處走這個用途。另兩個 `_test_in_tree` 呼叫端(筆記綁定、表態)是到推送版本找,這次沒改。

**兩條新斷言改壞會不會紅**:會,見上面 A、B 的實驗。

## ③ 新發現與歸因

沒有新的 finding,所以沒有要做兩版歸因的案例。兩件只讀碼看到、沒有重現的事,**不計入等級**:
- ⚠ 標 `[keeps]` 的條款,如果它綁的測試後來不在了,`_choice_clause_kind` 回的是 `other` 而不是 `keeps`。這時寫回指令仍會印「在那條條款補…綁到它」。我沒造出這個現場,未判定。
- ⚠ 與這次修補無關,未驗證:照「另開一條不標的條款」做之後,風險低計劃若重跑規格閘,新條款的測試在原程式上可能已經是綠的,會碰到「新行為要先紅」那一道。

## 固定席逐條判定

派工詞沒附固定席,我自己跑了 `dispatch-lens`(rc 0),前 8 篇如下:

| 節點 | 判定 |
|---|---|
| `guard-kill`(rc 優先序、`--json` 單行) | 不影響:修補沒碰 `guard kill` 的路徑 |
| `bound-tests-gate`(合約測試紅或懸空就擋) | 不影響:`_classify_test_refs` 與閘本身沒改 |
| `pitfalls-code-loop`(RISK) | 不影響:沒改分級或代碼審留痕的程式 |
| `lumos-cli-read`(search 排除 superseded) | 不影響:沒碰搜尋 |
| `lumos-cli-lifecycle`(re-inject 保留區外內容) | 不影響:沒碰注入 |
| `測試假綠形態`(翻紅釘要有現場前置斷言) | 不違反:兩條新斷言改壞後都實際轉紅,證明現場走得到 |
| `loop-convergence-recording`(RISK) | 不影響:沒改記帳 |
| `測試執行器` | 不影響:只多了測試案例,執行器沒動 |

其餘超出上限只列名的節點沒有逐篇判。

**殘留**:我跑的鏡頭尾端沒有「這次新增的殘留」或「算不出來」;完整改動的檔案清單裡也沒有 `governance/residual-index.json`。

**角色鏡頭**:沒附卡,略過。

總結:本次最高等級是 clean,上一輪三條重大問題在上述查證範圍內已修好。
