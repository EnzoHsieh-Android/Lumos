severity: clean

我沒找到會讓行為出錯的輸入,所以沒有 finding。這個結論有兩個前提。我只讀了 diff 並跑了相關測試。沒做修前版的對照,也沒跑會翻紅的變異實驗。

## repair 與 preserve 逐項核對

1. **`_impact_home_pool` 抽出後,`_impact_confirmed_homes` 的每個呼叫端行為不變。**
   - 呼叫端有三處:`_impact_mark_home`(`scripts/lumos:80399`)、`scripts/lumos:80982` 和 `scripts/lumos:81439`。
   - 修前 `_impact_confirmed_homes` 本身不看旋鈕。修後旋鈕關掉時,它會在 pool 裡早退並回 `([], False)`。
   - 這個差別不會影響推送名單:`:80862` 用 `_home_on` 擋、`:80982` 和 `:81439` 各自先判旋鈕,旋鈕為 0 時三處都走不到它。
   - 大檔判斷也不變:修前先用「過濾前」的家數算 `big`,修後 pool 一樣用過濾前的家數算。
   - 家都不在圖譜時,修前回 `([], big)`,修後也回 `([], big)`。
   - `LUMOS_IMPACT_ABOUT_MAX` 設 0 時,`_impact_about_max()` 會退回預設 8(`scripts/lumos:80456` 起),所以「空家清單被誤判成大檔」不會發生。

2. **確認過與沒確認的家判大檔一致。**
   - `_impact_unconfirmed_homes` 改成同用 pool 的 `big`。
   - 家對照表含已不在圖譜的節點時,兩邊都是先數過濾前再比較,結果一致。

3. **相等類改由 `_CHOICE_CMP_EQ` 子表判。**
   - `_CHOICE_CMP` 是 `**_CHOICE_CMP_EQ` 展開得來的,兩張表的運算子不會漂移。
   - 空字串運算子不在子表裡,不會誤判成相等類。

4. **零覆蓋狀態的手冊與筆記同步。**
   - `_BOUND_ZERO_REASONS` 現在有 `no-vault`、`no-pins`、`no-contract`、`no-bound` 四種有效狀態,加上已無來源的 `diff-unavailable`。
   - `t_bound_tests_zero_kinds_listed_in_docs` 用字界正則比對 `reference.md` 的那一列,並用反引號比對 `bound-tests-gate.md` 的〈帳的類別〉節,逐鍵檢查。
   - `no-vault` 原本漏列,這次已補進筆記。

## 測試結果(只帶 -k,HEAD 是 e0b21dab8)

| 測試 | 結果 |
|---|---|
| `impact_unconfirmed` | 3 通過 |
| `impact_home_pool` | 2 通過 |
| `t_bound_tests_zero` | 8 通過 |
| `t_bound_tests_no_contract` | 5 通過 |

另外 `-k choice_hint` 選中 0 個測試,被執行器判失敗。這是我用的關鍵字沒有對應的測試名,不是程式問題,選擇點提示那部分我沒另外跑。

## 回答三問

1. **原問題的修復效果有何行為證據?** `t_impact_unconfirmed_home_knob_and_big_file`(旋鈕 0 與大檔門檻前後對照)、`t_impact_home_pool_counts_once`(含已刪節點的家對照表)和 `t_bound_tests_zero_kinds_listed_in_docs`(手冊與筆記列齊每種狀態)都通過。這些是修後版本的結果,我沒跑修前版,所以只能說修後行為符合預期。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 成立。三個呼叫端都先判旋鈕,推送名單與 `--json` 路徑不受影響,對照見上面第 1 條。
3. **新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現的案例,所以沒有修前修後對照。

總結:整份最高等級 clean
