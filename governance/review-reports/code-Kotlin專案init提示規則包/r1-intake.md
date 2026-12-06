# r1 收貨紀錄(code-Kotlin專案init提示規則包)

## 派工與收貨

- 2026-12-06 派兩席全新代理(正確性-sonnet,派工詞帶 LUMOS-ROLE-CARDS: on;架構對齊-sonnet),材料 r1-snapshot.patch(46bc14c54..74c965b50)。派工前 lint-new rc0(clean),表態 0 題適用,回頭重讀 1 篇點出 1 行(一般 KEY 行,已改寫)。
- 兩份報告收齊後從子代理逐字稿取出存檔(正確性席最後一行原寫成不合法的宣告行,請該席原樣重交只改那一行)。report-normalize 都已正規;quote-check 全數錨定;refcheck missing 0。
- 收貨時 `git -C /Users/enzo/harness/lumos-kotlin-init reflog -5` 只有編排者自己的提交與 amend,席位沒動 git;兩席臨時目錄已自刪(目錄空)。

## 條目

| id | 來源 | 嚴重度 | 摘要 |
|---|---|---|---|
| c1 | 正確性 F1 | major | 健檢範本測試只比對字串片段,拿掉 {LINT_SARIF_OUT} 照綠,貼出去的範本會被 lint-check 判壞 |
| c2 | 正確性 F2 | minor | Kotlin 加 eslint 的 repo:init 說健檢會印 Kotlin 範本,健檢卻只印 eslint 那則 |
| a1 | 架構對齊 F1 | minor | `_kt_lint_unwired` 在健檢 F 段重讀宣告檔,F 段開頭已讀過一份 |

架構對齊另有兩個 ⚠(不計條目):①`$HOME/` 縮寫是專案第一個產生端,沒有既有 helper 可重用,不算第二種做法——同意,不動;②只看 .kt 不判 Android——刻意:detekt 與規則包通用規則對純 Kotlin 專案一樣適用,提醒寧可多講,已在 `_kt_lint_unwired` 的說明寫明。

## 重現表

| id | 重現 | 判定 |
|---|---|---|
| c1 | 讀 `t_doctor_lint_kotlin_hint` 範本那條斷言:只查 `"kt"`、兩支 yml 路徑與 {LINT_FILES_CSV} 四個片段,不解析 JSON、不跑格式校驗;下方 M1 變異在修前測試上照綠 | HIT,折 |
| c2 | 修前程式(git archive 74c965b50)配新測試:`t_doctor_lint_templates_pass_lint_check` 的「Kotlin 加 eslint:兩份範本都印」紅,其餘綠 | HIT,折 |
| a1 | 讀 run_doctor F 段:開頭 `_lf = _lint_load_and_validate(...)`,`_kt_lint_unwired` 內又呼叫一次 | HIT,折 |

## 先查世界

- PRIOR-ART(c1,測試範本的方式):產生設定檔的測試以「用正式解析器讀回」驗,不靠字串片段——Rust sample-config 的產生測試把產出的 YAML/JSON 反序列化回原結構比對(https://docs.rs/crate/sample-config/0.2.0/source/tests/generation.rs );FT 工程部落格主張產生的設定檔要當可執行產物、樣板加測試資料要產出合法設定測試才過(https://medium.com/ft-product-technology/can-we-test-it-yes-we-can-d43c641eee00 );AWS CDK assertions 對產出的範本做結構斷言(https://docs.aws.amazon.com/cdk/api/v2/docs/aws-cdk-lib.assertions.Template.html )。採用:把健檢印出來的每一份範本照字解析成 JSON,丟給 lint-check 同一支 `_lintcheck_validate`,再查每條命令帶檔案佔位符。排除:只加更多字串片段(下一個被拿掉的片段又測不到)。
- PRIOR-ART(c2,健檢提醒彼此獨立):工具鏈既有的健檢 F 段把宣告形狀、detekt、Android 現成檢查各寫成獨立一則(不互斥的 if),同一個 repo 可以同時有好幾種沒接;detekt 官方 CLI 文件(https://detekt.dev/docs/gettingstarted/cli )與 Homebrew 套件頁(https://formulae.brew.sh/formula/detekt )確認範本裡的安裝與 `--report sarif:<路徑>` 寫法。採用:Kotlin 那則改成整段只判一次、獨立一則,不再掛在 eslint 的 elif 鏈上;沒宣告時它取代通用「沒有接 linter」。
- PRIOR-ART(a1):沿用健檢 F 段既有寫法——開頭讀一次 `_lf`,後面各則提醒都吃同一份(`_lint_shape_advisories(_lf.get("config"), …)` 等)。採用:`_kt_lint_unwired` 加選填 `lf`,健檢傳 `_lf`,init 照舊自己讀。

## 出處清單(修前列齊)

- 印給人照抄的 lint.json 範本(c1 同族):健檢 F 段的 Kotlin 範本(`_kt_lint_template`)、eslint 新式設定範本、eslint 舊式設定範本(`_LINTER_CONFIG_MARKERS` 經 `_linter_config_hits`,舊式帶 ESLINT_USE_FLAT_CONFIG=false)。init 收尾不印範本,只指向健檢。三份都納入新測試 `t_doctor_lint_templates_pass_lint_check`。
- Kotlin 提醒的出口(c2 同族):init 收尾 `_init_kt_lint_hint`;健檢 F 段原本兩處(沒宣告的 elif、有宣告那段的 if)——合併成 F 段開頭一處,沒宣告、有宣告、有 eslint 設定三種情況同一條規則。
- `_kt_lint_unwired` 的呼叫端(a1):`_init_kt_lint_hint`(不傳 lf)、健檢 F 段(傳 `_lf`)。
- 說法:議題〈進度〉與 Systems/lint-declaration-health 的 WHY 行寫「健檢 F 段沒有宣告時改印、有宣告但沒 kt 時另起一則」——行為對外不變(只多了 eslint 共存那種),WHY 行補一句共存也印。

## 修補與驗證

- 程式:`_kt_lint_unwired(root, lf=None)`;健檢 F 段開頭判一次 `_kt_unwired`、成立就印 Kotlin 那則,沒宣告時不再疊通用那句;刪掉有宣告段落裡的第二次呼叫。
- 測試:`t_doctor_lint_kotlin_hint` 補 lint-project.json 已宣告、兩支宣告檔各自壞掉三條對照;新 `t_doctor_lint_templates_pass_lint_check`(三份範本照字解析、過 `_lintcheck_validate`、每條命令帶檔案佔位符;Kotlin 加 eslint 兩份都印)。
- 修前紅、修後綠與逐條變異結果見 r1-repro.txt。

## 修補因果

- 第一輪,無上一輪修補;regression-set 不適用。
