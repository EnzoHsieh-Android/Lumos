# code-決定分類與等價證據與有值斷言 代碼審 r5 收貨紀錄

第 5 輪,由工作者 AI 代裁加開、待複核(cap-decision extra-round;編排者 2026-12-22 同意)。理由:r4 通過之後又合主線(#372、#373、#374)並改了程式,那些沒有審查席看過。只審整合差異:`git show --remerge-diff` 列出的手動解衝突部分,加沒審過的兩行(提交 fbdfb41c);材料 r5-repair.patch(837 行)、r5-repair-binding.json。三席:正確性、架構對齊、世界,都是 claude-sonnet-5-6——主人 2026-12-22 指定 Sonnet 5.6,而派工工具的 sonnet 選項實測是 5.5,所以改用命令列 `claude -p --model claude-sonnet-5-6` 派,固定席筆記由編排者手動附進派工詞。

## 收貨三道

- quote-check:三席引句全錨(正確性 5、架構對齊 3、世界 4)。
- refcheck:正確性 4、世界 3 處全對;架構對齊 8 處對、1 處檔案不存在(governance/residual-index.json,席位是在說「殘留索引沒有差異」,不是發現的依據)。
- repo 沒被審查席動過。

## 機械重現

| id | 做了什麼 | 結果 |
|---|---|---|
| c1 | 平台 profile 寫成清單,叫六個選擇點入口 | HIT:席位在主線與合併後各跑,列出選擇點、推送前判定、存活判讀材料三個入口兩版都丟 TypeError |
| c2、w4 | 同上的設定跑放行 | HIT:編排者補測試後在修前翻紅(放行成功但沒講原因) |
| c3 | `Assert.Collection(r, i => Assert.NotNull(i))` | HIT:會提醒 |
| c4、a3、w2 | 在 `_TG_LIMITS` 找 C# 的有值限制 | HIT:0 句 |
| c5、a1、a2 | grep 計劃與筆記 | HIT |
| w1 | 餵 43 種 C# 寫法 | HIT:10 種沒列(漏報) |
| w3 | 看 guard-hint 帳的內容 | HIT:只有「N 支」;編排者補測試後在修前翻紅 |

## 分組(依根因)

- 甲 降級照做卻不講原因(c2、w4)。
- 乙 打開 C# 之後說明沒跟上(c4、a3、w2、c5、a1、a2)。
- 丙 提醒帳撐不起撤除條件(w3)。
- 丁 C# 判法名單的邊界(w1、c3):判讀函式是 C# 那份計劃的,這輪不改。
- 戊 主線既有的當掉(c1)。

## 先查世界

- 方向:對 — clig.dev(https://clig.dev/)要求把錯誤改寫成人看得懂的話、改了狀態要說,支持甲「降級可以,但要講」;ESLint 的 `--max-warnings`(https://eslint.org/docs/latest/use/command-line-interface)與 detekt 的 `failOnSeverity`(https://detekt.dev/docs/introduction/configurations)都是先提示、之後由專案決定升不升,支持「先只提醒」,也說明帳要留得夠細才判得了要不要升。

## 去向

| id | 席 | 等級 | 去向 |
|---|---|---|---|
| c1 | 正確性 | minor | 放行:主線原本就這樣,不是整合造成;同族(壞設定不當掉)在主線另有一批修法,這次只保證放行不比主線差 |
| c2 | 正確性 | minor | 折:放行時印一行講原因,指到 .lumos/config.json |
| c3 | 正確性 | minor | 放行:只提醒不擋;寫進抓不到清單 |
| c4 | 正確性 | minor | 折:抓不到清單補 C# 那句 |
| c5 | 正確性 | minor | 折:計劃範圍段落改寫 |
| a1 | 架構對齊 | minor | 折:計劃〈用詞〉〈範圍〉〈實務隱患〉、C# 計劃、兩支測試的舊說明與走不到的分支 |
| a2 | 架構對齊 | minor | 折:計劃第 17 點與 test-guard 筆記照程式現況改寫 |
| a3 | 架構對齊 | minor | 折:同 c4,「抓什麼」也補 |
| w1 | 世界 | minor | 放行:判讀函式屬 C# 那份計劃,只提醒不擋;不列的寫法逐一寫進抓不到清單 |
| w2 | 世界 | minor | 折:同 c4 |
| w3 | 世界 | minor | 折:guard-hint 帳記前 20 支的檔與行,撤除條件改成兩種語言各算 |
| w4 | 世界 | minor | 折:同 c2 |

折入的修正另派一位沒參與的 Sonnet 5.6 只看修正差異(r5-修正驗證-sonnet.md),不另開一輪。
