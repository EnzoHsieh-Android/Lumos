# code-選擇點覆蓋快取看內容 第 1 輪收貨(2026-11-30,standard,2 席)

材料:r1-snapshot.patch(823086f7..e47f4005,只含程式與筆記,755 行)。兩席全部交回後才一次存檔(從逐字稿存;架構對齊席初交第一行不是 severity,退回原席只刪那一行重交,存的是重交版)。

## 機械收貨

- 2 份已正規化、引句全錨定。正確性 3 條(1 major)、架構對齊 4 條(1 major)。

## 發現與處置

| id | 席 | 一句 | 處置 |
|---|---|---|---|
| A1 | 架構對齊 | `_choice_cov_key` 另寫一份 ls-tree 解析(專案第三份) | 折:抽共用 `_ls_tree_items`,`_e2e_fingerprint` 與 `_choice_cov_key` 都改用它;e2e 指紋格式不變(-k e2e_fingerprint 18 綠) |
| A2 | 架構對齊 | 列樹時限用預設 20 秒,鄰居給 120 秒 | 折:`_ls_tree_items` 預設 120 秒,同 `_e2e_fingerprint` |
| A6 | 架構對齊 | `_ccov_git` 有死參數、同支測試兩種呼叫 git 寫法 | 折:拿掉 inp、改用 `_ccov_git` |
| A3 | 架構對齊 | prune 搬進取資料夾函式,跟 `_choice_layer_prune` 擺法不對稱 | 放行:計劃〈做法〉2 明寫要這樣(沒開覆蓋不列樹),只有一個呼叫端、docstring 寫了副作用 |
| C1 | 正確性 | `_measure` 傳的 cold 沒測試守,改成恆 False 或恆 True 都綠 | 折:新測試 `t_choice_cov_analyze_cold_flag` 在行程內跑 choice-kill 記下 cold(第一次 False、全部命中 True、部分命中 False);改壞兩種各紅 |
| C3 | 正確性 | 只有基準檔過期那一半的期限檢查沒測試守 | 折:S4 測試加「只把 .base.json 改舊 → 那支重量」;拿掉那道檢查紅 |
| C2 | 正確性 | cold 加 600 秒在樹已編好時讓緊時限重跑把分析跳過 | 放行:只會變慢不會判錯(分析跳過時覆蓋不明、改跑全部守的測試,方向安全);分得出「樹已編好」要另讀合批編譯狀態,超出本次範圍 |

## 先查世界

- PRIOR-ART:不另寫 ls-tree 解析是本工具既有家規(scripts/lumos `_drift_list` 那段註解),直接照它抽共用,不另查。
- 呼叫端傳值沒測試守:照〈實作測試品質〉「共用函式每個呼叫端補案例」,不另查。
