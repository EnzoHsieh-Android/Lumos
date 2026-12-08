# 第二輪折入改了什麼:CSharp資安靜態檢查_計劃(2026-12-08,計劃編寫員)

給第三輪審查員看修補範圍用,只寫事實。逐條發現的去向在計劃〈審計修正紀錄〉,重現方式在同目錄 `r2-intake.md`。

## 動到的檔

| 檔 | 動了什麼 |
|---|---|
| `docs/lumos-toolchain-knowledge/Projects/CSharp資安靜態檢查_計劃.md` | 1158 行變 1350 行(對折入前的備份做文字比對:拿掉 120 行、加進 312 行);標題改成修訂版七;開頭欄位 `lands_in` 多一項 `Systems/回合結束寫法檢查`(用 `lumos append` 加的) |
| `governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/`(新目錄) | 這一輪的補丁與輸出,45 支檔;沒有 `.py`、`.sh`(腳本存成 `.txt`) |
| `governance/review-reports/CSharp資安靜態檢查/evidence/索引.md` | 檔尾加一節,列 `r2fold/` 的內容,寫明現行補丁是哪一支、舊的保留 |
| `governance/review-reports/CSharp資安靜態檢查/r2-intake.md`、`r2-fold-diff.md`(新檔) | 收貨紀錄、這份 |

沒動的:工作樹裡的程式、規則檔、技能文件、測試;六份席報告、`r2-snapshot.md`、`r2-dispatch.json`、所有 `r1-` 開頭的檔;`evidence/` 底下原有的 `l4sec/`、`l4sec2/`、`w9/`、`w27/`、`w30/`、`r1fold/`、裁定檔。`docs/.canary-log.jsonl`、`docs/.governance-log.jsonl` 是 lumos 指令自己寫的帳。沒有提交、沒有推送。

## 規則包補丁(證據,不是工作樹)

現行補丁 `evidence/r2fold/第一批規則包_r2折入後_對主線3dd7780b0.patch`(43 支檔、1045 行;第一輪的補丁 `evidence/r1fold/第一批規則包_r1折入後_對主線3dd7780b0.patch` 也是 43 支檔,原樣保留)。兩支補丁的差別:

| 檔 | 差別 |
|---|---|
| `rules-unwired/cs-auth-cert-validation-disabled.yml`(SGC-8) | 規則本體:正規式加 `(?s)`,等號後、參數列後換行的寫法也認;檔頭註解改寫 |
| `rules-unwired/cs-auth-cors-any-origin-with-credentials.yml`(SGC-10) | 規則本體:多認鏈尾接 `.Build()` 與萬用子網域那個方法;檔頭註解改寫 |
| `rules-unwired/cs-auth-config-flag-false.yml`(SGC-7) | 訊息改寫(83 字變 103 字);檔頭補誤報;`rule:` 沒動 |
| `rules-unwired/cs-auth-minimal-endpoint-without-authorization.yml`(SGC-15) | 訊息改寫(84 字變 109 字);檔頭補誤報與文字比對的限制;`rule:` 沒動 |
| `rules-unwired/cs-auth-open-redirect-nonliteral.yml`(SGC-18) | 訊息改寫(74 字變 109 字);檔頭補字;`rule:` 沒動 |
| `rules-unwired/cs-auth-addauthorization-without-fallbackpolicy.yml`(SGC-11) | 只改檔頭註解(文字比對的限制);`rule:` 沒動 |
| `samples/bad/cs-auth-cert-validation-disabled/CertValidationDisabled.cs` | 命中 2 處變 4 處(第 9、15、22、31 行) |
| `samples/bad/cs-auth-cors-any-origin-with-credentials/CorsAnyOriginWithCredentials.cs` | 命中 5 處變 8 處(第 9、14、19、24、29、34、39、44 行) |
| `samples/good/cs-auth-cors-any-origin-with-credentials/CorsNamedOrigins.cs` | 多一個方法(接 `.Build()` 但沒帶憑證,規則不該命中) |
| `skills/csharp-idioms/checks-catalog.md`〈告警型錄〉 | SGC-7、8、10、11、15、18 六列改字 |
| `skills/csharp-idioms/SKILL.md` | 跟第一輪的補丁相同 |

補丁套在主線 3dd7780b0 乾淨複本後的實跑:`git apply` 套得上;共用自檢最後一行 `告警規則包自檢通過:15 條規則(接閘 1、覆核 0、停放 14)`、結束碼 0(主線的自檢與範圍 7 新原型各跑一次,都是這一行);11 條資安規則的壞例被自己命中 33 處(第一輪的補丁 28 處,差的 5 處在 SGC-8 兩處、SGC-10 三處);已知誤報樣本 8 處(沒變);壞例 12 支、好例 18 支(沒變);三級設定掃整個 `samples/`:接閘 3、覆核 0、停放 52(第一輪的補丁 47);訊息字數 41 到 109;`python3.14 scripts/test_lumos.py -k csharp` 346 過、7 條斷言紅(落在 5 支地基測試,跟第一輪同樣那 5 支,都是範圍 2 寫明要改期望的)。

## 範圍 7 原型(證據,不是工作樹)

`evidence/r2fold/範圍7原型_r2_check.py.diff.txt` 是對主線 `configs/ast-grep/kotlin-android/check.py` 的差異,取代第一輪的原型(`evidence/r1fold/範圍7原型_check.py.diff.txt`,保留)。跟第一輪原型的差別:

- 拿掉:逐檔判斷「有規則檔卻沒讀到 id」與它用的兩支小函式。
- 加:`loaded_rule_ids`(對一份設定檔問掃描工具實際載入的規則 id)、`_alert_loaded_problems`(三份設定檔各比一次,兩個方向都報;問不到報一行問題),在 `alert_sample_problems` 最前面呼叫。
- 改:`_alert_read` 讀之前先看路徑是不是一般檔;`errors` 只收讀不了與不是 UTF-8 兩種。

實跑 25 種情況、主線與兩版原型三版對照在 `evidence/r2fold/範圍7原型實跑_r2.txt`;六種入口改前改後輸出相同在 `evidence/r2fold/範圍7原型_六種入口改前改後對照_r2.txt`。

## 端點授權範本(證據,不是工作樹)

範本定稿 `evidence/r2fold/T1範本全文_r2.cs.txt`(113 行)。跟工作二十七的範本(`evidence/w27/EndpointAuthConventionTests.cs.txt`)差三處:濾掉不參與請求比對的端點;控制器動作的識別字多接「 [控制器.動作]」;SEC02 先查含匿名端點的識別字有沒有被兩個以上端點共用。net9 小專案舊範本 5 次、新範本 16 次實跑,彙總在 `evidence/r2fold/authtpl/變體結果彙總_r2.txt`。

## 計劃各節的改動

| 節 | 改動 |
|---|---|
| 開頭欄位、標題、開場段 | `lands_in` 多一項;修訂版七;現行補丁換成 `r2fold/` 那一支 |
| 摘要 | 加一段「設計審第二輪折入後改了什麼」;「重跑過的」加一條第二輪的數字,第一輪那條標成當時的數字;第 2、5 項與第一輪那段各補一句 |
| 為什麼 | PRIOR-ART 改寫範圍 7 那句;RETIRE-IF 機制 4 拆成之一(總表)、之二(限制段),範圍 7 的條件改寫;撤除清單改寫 |
| 實測 | 「用詞」改兩處;新增〈十一〉(第二輪折入時的重現與重跑);〈一〉到〈十〉內文沒動 |
| 範圍 | 開頭加一段(落地時簽章、上線前查消費專案);範圍 1 加逾時一項;範圍 2 改補丁路徑、SGC-8 與 SGC-10 的規則本體、三條訊息、樣本數、型錄列;範圍 3 加識別字、SEC02 的碰撞檢查、第四個使用前提;範圍 5 寫明動手冊四處、「先不登記」的定義、三種情況;範圍 6 補兩個落點、RULE 補 `[confirmed:]`、總路線那一列;範圍 7 標題行與改法一改寫、改法三整塊換掉(含方向結論與最小解說明) |
| 不做 | 第 9、10 條改寫;新增第 18、19、20 條 |
| REVISIT | 改寫兩條(2027-01-15 獨立計劃的素材路徑與到期開節點、2027-03-05 加第五道) |
| 實務隱患 | 守衛面、誤報、漏報、維護成本各段改寫或加項(文字比對的限制、範本形狀、證據閘三條路、輸出上限、建置逾時、順序規則的掃描秒數、掃描工具版本) |
| 依據來源 | 39 列變 47 列:新增 8 列、改寫 3 列(其中第一輪範圍 7 那列標成已被取代) |
| 舊否決比對 | 改寫 4 處字面 |
| 驗收條款 | 24 條變 25 條:改寫 S2、S7、S8、S10(只改 manual 的做法)、S17、S19、S22、S23、S24;新增 S25 |
| 預期值表 | 88 列變 97 列 |
| 回退 | 範圍 2 那條補整句釘測試與常數;範圍 3、5、7、9 與圖譜各條改寫;「只撤一條規則」第 6 步改字 |
| 已裁定 | 新增第四張表(9 項) |
| 要人裁 | 新增〈交編排者(設計審第二輪折入時作者自己定的)〉9 項;〈列給使用者〉加第 2 項;〈待使用者複核〉補一句 |
| 附錄 | A 改一段;B 改開頭一句與 SGC-8、SGC-10 兩列;B2 改開頭一句與 SGC-7、15、18 三列;C 改一項的字面;D 改寫;E 改寫六項、加一項;G 加第五道、同步清單加兩項、改三句 |
| 審計修正紀錄 | 新增 r2 兩行、30 條逐條去向(折 26、放行 4) |

## 條款與測試名的變動

- 新增條款:S25(範圍 3,人工跑小專案)。
- 測試名改了的:S23,`t_csharp_rulepack_rule_file_without_id` 改成 `t_csharp_rulepack_loaded_rules_match`(內容整條重寫)。
- 測試名沒改、內容有變的:S2(處數與行號要逐一比)、S7(多一條「接閘級目前只有」那一句的斷言)、S8(多建置逾時)、S17(位置、三條路、三張表各一句指路)、S19(多具名管道一例)、S22(保留代號改雙向比對)、S24(三個使用前提變四個)。
- 沒有刪掉的條款。

## 機械檢查(折入後,輸出存在暫存區、沒進卷證)

- `lumos lint`:0 問題。
- `lumos refcheck`:對得上 53、不存在 0、將新增 1。
- `lumos prose-lint`:0 處。
- `lumos pitfalls --check`:有節。
- `lumos fold-check`:結束碼 1;256 條都是「正文提到、開頭欄位摘要沒提」的單邊提醒(折入前的備份是 194 條,同一個形狀),另有一行請人複查〈審計修正紀錄〉的鏡像段提示;沒有別種告警。
- `lumos spec-gate`:結束碼 0;風險高;依據來源 47 列過;範圍覆蓋 9 項過;預期值表 97 列過;條款 25 條全標(綁了 2、靠人 8、懸空 15——都是還沒寫的新測試);S6、S20 綁的既有測試跑綠。
