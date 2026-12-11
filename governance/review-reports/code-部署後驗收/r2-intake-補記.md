# 第 2 輪收貨補記(拆函式之後補跑的改壞驗證)

r2-intake.md 已入帳、不再改;這份只補它記完之後才發生的事。

## 起因

修補提交之後,新增告警檢查點名鉤子裡呼叫 kubectl 的那個函式太複雜,所以把它拆成三段(開子程序 `_spawn`、邊讀邊數 `_read_capped`、本體 `_kubectl`)。照手冊,修補又改了程式就要對這些行再跑一次改壞,統計以最後一次程式改動之後那次為準。

## 第一次補跑(拆函式之後,11 處)

7 處翻紅、4 處存活:

| 改壞 | 結果 | 處理 |
|---|---|---|
| 輸出超過上限之後不收子程序群組 | 存活 | 改形狀:超過上限改成丟例外,跟逾時走同一條收尾路(少一個分支),訊息合成一句 |
| kubectl 以失敗結束時照樣採信它印的內容 | 存活 | 補案例:假 kubectl 印完內容以非 0 結束,期望記成未定 |
| 找不到 kubectl 時照樣往下讀 | 存活 | 補案例:PATH 裡沒有 kubectl,期望鉤子照常結束、記一筆未定 |
| 找不到 kubectl 之後不記住「不用再試」 | 存活 | 等價:這行只省下同一次鉤子裡的重試,每次重試都一樣落到「找不到、回空」,外部行為沒有差別 |

## 最後一次補跑(上面改完之後,6 處)

5 處翻紅、1 處存活(就是上表判等價的那一行)。原始輸出在編排者的暫存目錄,沒進卷證;重跑方式是在工作樹複本上逐處改壞後跑 `python3.14 scripts/test_lumos.py -k t_deploy_hook_kustomize_timeout_kills_children` 與 `-k t_deploy_hook_big_inputs_stay_in_budget`。

## 改完之後的整組結果

- `-k t_deploy_`:439 過、0 紅(輸出在 r2-final-t_deploy.txt)。
- 讀鉤子原文的守衛測試(`t_hooks_never` 59、`t_hook_inner_timeout` 47、`t_lumos_content_diffs` 87、`t_license_headers` 8、`t_codex_entries` 7):全過。
