# 第一輪收貨

preflight-4: ran

前掃(派審前,一位便宜代理讀程式核對語意):五處語意不符,修進真檔後才凍結——
- 修前「出口有三個」→ 修後「到上限才有接受風險」(cmd_loop_cap_decision 未到上限回 2)
- 修前「超過上限回到上限的階段」→ 修後列成新分支(處置閘過了直接回 converged)
- 修前「收斂記號等真的收斂才寫」→ 修後寫明處置閘自己也寫
- 修前「只附加一個欄位」→ 修後寫明名冊、人數、提醒要改
- 修前「多印一行」→ 修後換掉提示那句

## 重現表

| id | 席 | 問題 | 編排者怎麼驗 | 結果 |
|---|---|---|---|---|
| c1 | 正確性 F1 | 超過上限後照 pass 訊息再開一輪就能過,人沒被問 | 讀 _cap_retro_record_block:沒有人裁就回 None | HIT |
| c2 | 正確性 F2 | 有人裁沒回顧時處置閘先判不過,表走不到 | 讀 _disposal_retro_step 與 _cap_retro_status 的 none 狀態 | HIT |
| c3 | 正確性 F3 | 壞時間判成不適用 | 直接呼叫 _cap_hint_scope,壞時間回 None | HIT |
| c4 | 正確性 F4 | 閘行仍印可以收 | 直接呼叫 _cap_hint_lines,三輪 major 印「已過閘,可以收」 | HIT |
| c5 | 正確性 F5 | 認不出哪輪是複看輪 | 讀 _roster_observe,帳上無標記 | HIT |
| b1 | 邊界 F1 | 同 c3 | 同上 | HIT |
| b2 | 邊界 F2 | 同 c2 | 同上 | HIT |
| b3 | 邊界 F3 | loop next 提示拿不到閘結果、照叫人裁 | 讀 emit 裡 _cap_hint(rounds) 沒傳 gate | HIT |
| b4 | 邊界 F4 | 複看乾淨後仍印換做法 | 直接呼叫,第 4 輪 minor 印「換做法」 | HIT |
| b5 | 邊界 F5 | S7 後半不實作也綠 | 讀 _roster_observe 沒快照不印 | HIT |
| b6 | 邊界 F6 | 只記一席可解除;舊說法漏一處 | grep cap-decision,手冊第 66 行 | HIT |
| i1 | 整合 F1 | 同 b3、c4 | 同上 | HIT |
| i2 | 整合 F2 | 同 c5 | 同上 | HIT |
| i3 | 整合 F3 | 沒到上限時處置閘不提要複看 | 讀 _cap_hint 沒到上限回 None | HIT |
| i4 | 整合 F4 | 收斂記號讓統計算成放行 | 讀 _disposal_judge 過閘就寫 | HIT |
| i5 | 整合 F5 | 架構對齊席例外沒交代 | 手冊第 12 行 | HIT |
| i6 | 整合 F6 | 舊說法漏搬檔那處 | 手冊第 35 行 | HIT |
| a1 | 架構 1 | 部分壞時間方向跟鄰居相反 | 讀 _finding_seat_required_block | HIT |
| a2 | 架構 2 | 讀最新人裁沒指定共用 | 讀 _codeloop_pass_accept_risk 只回是否接受 | HIT |
| a3 | 架構 3 | 縮小名冊有第四個呼叫端 | 同 c5 | HIT |
| a4 | 架構 4 | 同 i5 | 同上 | HIT |
| a5 | 架構 5 | lands_in 漏每輪修補差異派工 | 該篇 about_code 列了手冊與範本 | HIT |

## 根因分組與處置

- 各處各判(c1 c2 c4 b2 b3 b4 i1 i3 i4 a2):收成一支決定函式加一張「結論→各處做什麼」的表;記帳端也接上。
- 時間與適用邊界(c3 b1 a1):不沿用跑滿提示的範圍函式,照出處席位那條。
- 複看輪認不出來(c5 b5 i2 a3):拿掉縮小缺席名冊,不需要認。
- 編制與手冊清單(b6 i5 i6 a4 a5):補例外理由、補齊舊說法位置、補落點、寫進天花板。

## 先查世界

- PRIOR-ART: 各處各判——NIST 零信任詞彙把決定點與執行點分開(https://pages.nist.gov/zero-trust-architecture/glossary.html ),採用:一支決定、多處執行。不採它的元件拆分,這裡是單檔工具。
- PRIOR-ART: 時間邊界、認輪次、手冊清單三組——是本專案自己的慣例對齊,沒有外部做法可查;比對的是 repo 內出處席位生效日的寫法。
