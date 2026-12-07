# code-CSharp型錄與業務選擇點 r1 收貨紀錄

分級 standard(`pitfalls --diff` 算出;有程式檔改動、沒命中風險型樣)。三席:正確性-sonnet(主審程式包 r1-pack-C)、測試-sonnet(主審測試包 r1-pack-T;程式加測試超過 1800 行,照手冊拆給第二席)、架構對齊-sonnet(程式包加文件包)。三席都交 minor,沒有 major。

## 機械收貨
- report-normalize:三份都已是正規化格式。
- quote-check:正確性 1/1、測試 3/3、架構對齊 1/1 全數錨定(各對自己主審那一包)。
- refcheck:錨不到的只有 `governance/residual-index.json`(席位提到「沒去翻」的檔,不是證據引用);其餘全部對得上。
- seat-check:正確性、架構對齊兩席報告沒寫出材料檔名(只觀測不擋);引句都錨在派給它的那一包,判為有讀。
- 「這次新增的殘留」一題:`pitfalls` 理由沒有「新增了殘留」「改到存著已登記殘留的筆記」,鏡頭也標算不出來;這份改動不碰殘留帳,不適用。
- reflog:三席都沒動 repo 的 git。

## 重現表
| id | 席 | 編排者重現 | 結果 |
|---|---|---|---|
| c1 | 正確性-sonnet | 測試 t_cs_choice_fix6_gc_limit_aliases 加「四個名字各設成空字串與兩個空白」八條,修前跑:DOTNET_GCHeapHardLimit 設空 → 子程序看到 `GC=[]`(工具沒帶上限)、其餘名字設空 → `GC=[unset]`,八條全紅;另在 .NET 9.0.117 小程式實測 `DOTNET_GCHeapHardLimit=` 與 `=' '` 時 TotalAvailableMemoryBytes 34359738368(跟沒設相同)、`=100000000` 時 4294967296 | HIT,折 |
| t1 | 測試-sonnet | 正例補三段、四段 ForContext 鏈;改壞 arid.yml 兩處 `{matches: sl-fc4}` → `sl-fc3` 後 t_cs_choice_fix6_serilog_arid_structure 紅,還原後 19/0 綠 | HIT,折 |
| t2 | 測試-sonnet | t_cs_choice_r1fix_old_plans_reminder 補「生效日等於今天」情境;改壞 _choice_push_scan 那處成 `_choice_lang_since(lang) < _choice_today()` 後紅,還原後綠 | HIT,折 |
| t3 | 測試-sonnet | 讀碼確認 t_cs_choice_biz_samples 沒裝 ast-grep 時 print 後 return、不計 SKIP;同批 S3 起是 raise _SrcOnly | HIT,折 |
| a1 | 架構對齊-sonnet | 讀 arid.yml:CA-1 的 Serilog 分支看語法結構、Console/Debug/Trace/LogXxx 分支仍是正則;席位自己判 ⚠ minor(展開四段有寫明的理由、repo 已有 utils 加結構先例) | 採信,放行 |

## 先查世界
- PRIOR-ART:c1(環境變數「有設」的判法)——查 .NET GC 設定官方文件(https://learn.microsoft.com/dotnet/core/runtime-config/garbage-collector)與 GC 團隊部落格(https://devblogs.microsoft.com/dotnet/running-with-server-gc-in-a-small-container-scenario-part-1-hard-limit-for-the-gc-heap/):文件只寫設了硬上限時 Percent 被忽略、沒講空值;搜尋找不到空值的說法,所以改用實測當依據(見重現表 c1:.NET 9 把空字串與空白當成沒設)。採用「值去掉空白後非空才算有設」,同一條統一規則套在四個名字上,不逐名補。
- PRIOR-ART:t1–t3(測試缺口)——照 lumos-code-loop〈首輪派審前先自己變異〉與 Google〈Practical Mutation Testing at Scale〉(https://arxiv.org/pdf/2102.11378)的差異式變異:每條守衛各改壞一次確認翻紅(重現表 t1、t2、c1);t3 照本 repo 零斷言守衛的既有寫法(raise _SrcOnly)統一,不另立一套。

## 同族掃描
- c1:`_CHOICE_RUN_ENV_USER_FIRST` 的讀者只有 `_ChoiceCsRun.run` 一處(架構對齊席與 grep 都確認),四個名字共用同一個判斷,一次改完。
- t3:全檔掃「印沒驗到後 return」:8 處,其中 C# 選擇點家族 4 處(第二批 S2,與前半已在主線的 S7、S9、S10——前半合併後 rebase 時因結束前已跑過斷言、零斷言守衛沒點名而照留)一起改成 raise _SrcOnly;模擬沒裝 ast-grep 跑四支都記「略過 1 支」。其餘 4 處是 dart、detekt、舊版 Python 直譯器的真機那段,不同工具與家族,不在這份範圍。

## 處置
- 折:c1、t1、t2、t3。
- 放行:a1(minor;理由:混合寫法有寫明的原因——遞迴寫法在 500 段以上讓 ast-grep 堆疊溢位、其他分支的呼叫形狀用正則已足夠,repo 已有 utils 加結構的先例,四段展開有 t_cs_choice_fix6_serilog_arid_structure 守)。
- 重現不到:無。
