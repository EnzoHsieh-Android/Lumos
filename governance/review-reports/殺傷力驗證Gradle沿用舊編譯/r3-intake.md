# r3 收貨紀錄

## 席報告收貨

四席(正確性、邊界、整合、架構對齊,皆 sonnet,全新派)從逐字稿存檔;四份都已是正規化格式;quote-check 四份全數錨定;refcheck 全 ok;seat-check 只觀測。

編號:c=正確性 1–4,b=邊界 1–6,i=整合 1–6,a=架構對齊三條(a1 參數預設方向、a2 回傳形狀與非字串、a3 bound-tests-gate 落點),依報告出現順序。

## 機械重現

| id | 命令 | 結果 |
|---|---|---|
| c1 i1 | `grep -n "def bare_kr\|def to_kr" scripts/test_lumos.py`;`sed -n 30300,30310p scripts/lumos` | HIT:替身簽名 `(cmd, cwd, timeout, keep_re=None, extra_env=None)` 不收新參數;`_cs_trx_run` 對 `started` 是「None 就不傳」。採信 |
| i2 | `ls /Users/enzo/harness/lumos-android-lab`;`grep include settings.gradle.kts` | HIT:實驗專案只剩 `:app` 一個模組,調研筆記記多模組複製品已刪。採信 |

## 先查世界

- PRIOR-ART:新參數預設開、替身不收的問題,沿用本 repo 既有寫法(`scripts/lumos` 的 `_cs_trx_run` 對 `started` 只在有值時才轉傳),不另查外部。
- PRIOR-ART:冒煙確認的樣本數以二項機率估(漏抓率 2.5%:80 次全對 0.975^80≈13%、200 次全同 <1%),跟前兩輪同一算法;不另找文獻。
- 方向:不適用——這輪的 major 是參數轉傳與驗收可行性,跟前兩輪各組根因不同(r1 第二層判讀、r2 環境變數被蓋);「測試指令蓋掉工具設定」那組這輪沒有 major(只剩 b2 的 `env -i` 屬 minor,已寫進看不到的清單)。

## 處置(全部折入,無放行、無重現不到)

| id | 一句 | 去向 |
|---|---|---|
| c1 i1 | 照字面全傳 nowatch 會讓既有替身丟例外 | 折:照 `started` 寫法只在為假時傳;吃預設的呼叫端一律不寫;S3 加替身不收參數的案例 |
| i2 | S5 的 Android library 與 app 模組現場已刪、做不到 | 折:S5 縮成最小專案與重建純 Kotlin 模組兩組冒煙;Issue 第三條明寫未做,加綁「多模組只能設一條測試指令」Issue 的 REVISIT |
| c3 b5 | S5 次數證不了有效 | 折:問題節與 S5 寫明只是冒煙,有效性靠 RETIRE-IF 對照 |
| i6 | RETIRE-IF 第一句沒資料來源、第三句要開關才跑得出 | 折:第一句改人工查 wrapper 版本;第三句改不經工具的手動腳本對照 |
| c4 b1 | 值的切法沒定義、帶引號的 false 會誤擋 | 折:寫明切法(跳過一個引號、取英數底線連字號、後界),預期值表加帶引號與 falsex 兩列 |
| b2 | `env -i` 一次清掉環境、字面看不到,「只會多擋」不成立 | 折:改成「在字面看得到的寫法上」只多擋;`env -i` 列進看不到的清單 |
| b3 | 原值反斜線結尾時屬性被吃 | 折:寫明原值本身壞就照接、結果跟原值一樣壞 |
| b4 a2 | 非字串 run_cmd、extra_env 值 None、插入位置、回傳形狀 | 折:回理由或 None、非字串或空回 None、放在既有「沒設 run_cmd」之後;extra_env 值 None 當原值沒有 |
| b6 | 預期值表放行列缺、分不出哪條壞 | 折:加只寫 false、只改寫 JAVA_OPTS 兩列 |
| a1 | `_kill_run` 第一個預設就改變行為的參數 | 折:做法寫明並要求 docstring 註明方向 |
| a3 i4 | bound-tests-gate 沒進落點與同步 | 折:lands_in 加它;同步舊句補兩句與一條 WHY |
| i3 | 修正關卡的紅樹也是換檔再跑 | 折:問題節寫明為什麼不關(新樹、症狀是誤擋) |
| i5 c2 | 三處、四處數目不一 | 折:全文改四處 |

## 鏡像核對(sonnet 一席,唯讀)

報 7 條,編排者逐條看過引句位置,全修進計劃:①問題節還有「這三處」改成列名;②PRIOR-ART「判錯只多擋」加字面看得到的限定;③S3 替身案例補預期值表一列;④空值擋補一列;⑤S4 條款補值的切法;⑥非字串 run_cmd 改寫成「照今天的行為往下跑、不新增例外」(既有檢查只擋空值);⑦RETIRE-IF 第三句改成整條拿掉、逐專案要另開計劃。
