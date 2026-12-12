# r2 設計審收貨紀錄(第 2 輪,6 席)

2026-12-11。六席報告收齊後存進卷證,折回計劃 `docs/lumos-toolchain-knowledge/Projects/CSharp介面契約差異閘_計劃.md`。編號發現 34 條,major 9 條(都是 blocking):C1、C2、E1、E2、I1、U1、V1、V3、H1。34 條全折,沒有放行,也沒有重現不到的。

這一輪換形狀,不再加機制:第 1 輪折了 53 條(10 條重大),計劃從 505 行長到 675 行、條款 36 → 52;第 2 輪 9 條重大幾乎都落在第 1 輪新寫的東西上(抽共用骨架、共用時間預算狀態檔、文件清單取法、撤除條件)。同類問題連兩輪出現,編排者查過方向後定:抽共用整類拿掉,其餘照下表折(形狀改動是編排者定,待使用者複核,計劃〈要人裁〉第 25 項)。折完計劃 675 行、條款 51 條(刪 S28,沒有新條款)、預期值表 119 列。

## 席報告收貨

| 席 | 最高等級 | 條數 | 機械檢查 |
|---|---|---|---|
| r2-正確性-sonnet | major(blocking 2:C1、C2) | 5(C1–C5) | 三道都過(quote-check、refcheck、seat-check,編排者跑,全數錨定) |
| r2-邊界-sonnet | major(blocking 2:E1、E2) | 7(E1–E7) | 三道都過 |
| r2-整合-sonnet | major(blocking 1:I1) | 5(I1–I5) | 三道都過 |
| r2-資源併發-sonnet | major(blocking 1:U1) | 6(U1–U6) | 三道都過 |
| r2-回滾-sonnet | major(blocking 2:V1、V3) | 7(V1–V7) | 三道都過 |
| r2-架構對齊-sonnet | major(blocking 1:H1) | 4(H1–H4) | 三道都過 |

## 先查世界

- 甲(不抽共用:H1、H2、I1、C5、E2、U5):PRIOR-ART: Fowler《Refactoring》的三次法則——第三次出現才抽;Sandi Metz〈The Wrong Abstraction〉「重複比錯的抽象便宜得多」;Stack Overflow Blog〈Don't build the reusable component yet〉。工具鏈內部前例 `_lint_spawn`、`_lint_wait` 是好幾道閘都在用之後才抽。採:這道閘直接叫秘密掃描既有的函式,設定讀法自己寫一支。https://en.wikipedia.org/wiki/Rule_of_three_(computer_programming) ;https://stackoverflow.blog/2026/11/05/don-t-build-the-reusable-component-yet/
  - 方向:要換 — 推送前叫外部工具的閘只有兩道,第二次使用就抽成共用骨架並把既有閘改成舊名包裝,這一輪六條發現全出在那個接縫(驗證順序、例外父子類別、測試替換模組全域名字、狀態檔欄位);照三次法則等第三道再抽。https://en.wikipedia.org/wiki/Rule_of_three_(computer_programming) ;https://stackoverflow.blog/2026/11/05/don-t-build-the-reusable-component-yet/
- 乙(放在哪裡跑):PRIOR-ART: oasdiff 官方 GitHub Action 在 PR 上比目標分支;buf breaking 文件把 CI 列為跑法之一、範例比 `.git#branch=main`(2026-12-11 讀過,頁面沒寫逾時與檔案增刪怎麼算)。採:照工具鏈既有做法放推送前,照實寫本機不是權威,採用說明加「有 CI 權限另跑官方 Action」。
  - 方向:對 — 業界主流把介面破壞檢查放在 PR 的 CI,本機掛鉤是補充、回饋較快;這個工具鏈既有做法是推送前掛鉤,而且使用者對目標公司的 CI 沒有權限,這一版照舊放推送前,限制⑨寫明本機不是權威、工具沒裝時無聲不檢查。https://github.com/oasdiff/oasdiff-action ;https://buf.build/docs/breaking/
- 丙(文件清單:C2、I2、E5):PRIOR-ART: oasdiff 官方 Action 只比基準與這一次兩版同一個路徑;秘密掃描三版取最嚴只用在 `gate`。C2 說明「只看兩版」在主線先開閘時會漏。採:別版(遠端舊值、主線候選)列的路徑也算,但要被推與基準兩版都有這支檔才比——第 1 輪 Z1、B5 兩個誤擋情境都是「兩版都沒有」,照樣不比不印(推演寫進預期值表 S11、S37、S38)。
- 丁(判讀欄位:C1、E1):PRIOR-ART: oasdiff 官方 BREAKING-CHANGES.md 沒寫 JSON 輸出哪些欄位必有(2026-12-11 讀過);實跑 1.43.0,元件層級改動沒有 `operation`、`path`,WARN 是 level 2。採:兩欄選填、缺欄用寫死的 `-`。https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/BREAKING-CHANGES.md
- 戊(時間與資源:U1–U4、U6):PRIOR-ART: GitHub Actions 的 `timeout-minutes` 分工作與步驟兩層,單一步驟逾時不等於整個工作的時間用完(憑既有知識,這次沒重開頁面);秘密掃描 `_ss_scan` 一個 ref 只叫一次工具、上限就是剩下的預算,所以它不用分。採:只有共用預算用完才記 `timed_out`,單檔撞上限只判那一支;每次叫既有函式傳什麼上限逐個寫;總量上限照 `_ss_read_blobs` 傳 `_SS_READ_TOTAL`。https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
- 己(撤除條件與回頭看:V1、V2、V3、V6、I3):PRIOR-ART: 工具鏈自己的度量文法(`_SLOT_METRIC_KINDS`、`_SLOT_METRIC_MAX_WEEKS` 8 週、`_slot_retire_err`);doctor 只判 RULE 行的 `[retire:度量 …]`。查秘密掃描在工具沒裝時有沒有 doctor 提醒:沒有(`_lint_wt_resolve_tool` 只有閘本身與 ast-grep 那道在叫),沒得照搬。採:寫得進文法的照寫、寫不進的改人裁,不擴文法、不加 `_metric_gate_off` 分支;無聲放行三條寫成限制⑲,配一條每台機器照字面做得出來的 REVISIT。
- 庚(其餘小項:E3、E4、E6、E7、C3、C4、H3、H4、I4、I5、V4、V5、V7):PRIOR-ART: YAML 1.2 規格允許文件開頭先寫註解再接 `---`(憑既有知識,這次靠 oasdiff 實跑確認照常比);git 會把 `./`、`//` 正規化(實跑 2.39.2);秘密掃描 `_ss_main` 的 known 遠端判法;每支檔有家的規則(06 指令頁的家是 Systems/每輪修補差異派工)。都照既有做法或規格改字面。https://yaml.org/spec/1.2.2/

## 處置表

| 編號 | 席 | 等級 | 去向 | 一句處理 |
|---|---|---|---|---|
| C1 | 正確性 | major | 折 | `operation`、`path` 改選填,缺欄時指紋與印法的方法、API 路徑寫死 `-`;實測 E7 記元件層級的真實欄位;S6 補兩列(丁組) |
| C2 | 正確性 | major | 折 | 文件清單分「自己的清單」與「別版的清單」,別版列的兩版都有才比;S11 換成 C2 情境與兩列反例,推演 Z1、B5 不會回來(丙組) |
| C3 | 正確性 | minor | 折 | 限制⑮改寫:基準還是 Swagger 2.0 或壞檔時,這條分支每一次推送都被擋直到合進主線 |
| C4 | 正確性 | minor | 折 | 判定順序⑩與取檔步驟統一成一個順序;工具用不到時不找工具,不因沒裝回 3 |
| C5 | 正確性 | minor | 折 | 自己寫 `_cd_cfg_parse`,驗證順序九步寫死,`gate` 關著的那一版 `budget_sec` 也不驗;S43 字面改成「已達 `budget_sec`」(甲組) |
| E1 | 邊界 | major | 同 C1 | 另回答待補實跑①:WARN 是 level 2,寫進實測 E7,〈實作前還要補的實跑〉拿掉那一項 |
| E2 | 邊界 | major | 折 | 狀態檔直接用 `_ss_state_load`、`_ss_state_save`,不傳 `tip`,`tips` 固定寫空清單、這道閘不看;S43 補兩個 ref 靠存檔累計的列(甲組) |
| E3 | 邊界 | minor | 折 | 文件分隔行改看「第一個不是空白也不是註解的行」;`%YAML` 與檔尾 `...` 列進判不出;S41 反例補一列 |
| E4 | 邊界 | minor | 折 | `specs` 每一段不能是空的、`.`、`..`;子模組內部路徑落到「兩版都沒有」寫進取檔第 1 步;S9 補一列 |
| E5 | 邊界 | minor | 折 | 判定順序⑧:要比的集合是空的直接走「沒有要比的」,不叫 `_ls_tree_items`;S11 補一列 |
| E6 | 邊界 | minor | 折 | 舊版取法第 0 步沿用 `_ss_main` 的 known 判法,設定與基準兩處用同一個遠端名 |
| E7 | 邊界 | minor | 折 | 範圍 4 寫明照同一個版本讀法,兩段式判太舊(不擋)、預發布後綴當正式版,兩邊角照收 |
| I1 | 整合 | major | 折 | 不抽共用,秘密掃描一行不動,測試縫與例外父子方向的問題整類消失(甲組) |
| I2 | 整合 | minor | 同 C2、E5 | 空集合列整棵樹同 E5;採用空窗期的無聲放行同 C2 |
| I3 | 整合 | minor | 同 V1 | — |
| I4 | 整合 | minor | 折 | 連帶清單補:`t_prepush_next_step_is_the_call_the_gate_ran` 的 `gates`、掛鉤與 bound-tests-gate 的「11 道閘」、ci.yml「下面四步」、兩支 CI 守衛的「四支」字樣 |
| I5 | 整合 | minor | 折 | SKILL.md 那張是「外洩的路」表,不加列,只在〈參考檔〉那句補半句;回退跟著改 |
| U1 | 資源併發 | major | 折 | 只有共用預算用完(`_ss_late`)才記 `timed_out`,單檔撞 20 秒只判那一支、其餘照比;S5 補條款字面與一列(戊組) |
| U2 | 資源併發 | minor | 折 | 每次叫既有函式傳什麼上限逐個寫;問版本移到共用預算之外,理由寫進範圍 1 |
| U3 | 資源併發 | minor | 折 | 最壞時間重算:約 40 次固定 20 秒加兩次 `_ss_git_each`,約 15 分鐘一個 ref;寫明調高 `budget_sec` 會放寬那兩次 |
| U4 | 資源併發 | minor | 折 | 讀內容照 `_ss_read_blobs` 傳 `max_total_bytes=_SS_READ_TOTAL`;錯誤輸出照 `_ss_read_text` 讀開頭的實際行為寫;S44 補一列 |
| U5 | 資源併發 | minor | 同 E2 | 另把「狀態檔寫不進去時合計上限失效」寫進限制㉑ |
| U6 | 資源併發 | minor | 折 | 限制㉑:暫存殘留附一條 REVISIT;設定檔無上限讀法寫不處理的理由(要專案自己提交巨大設定檔,不在威脅模型) |
| V1 | 回滾 | major | 折 | RETIRE-IF ①改成 `近8週`;②③用到 `not-scanned`、`passed` 改 `[retire:人裁] [until:2027-03-31]`,不擴文法(己組) |
| V2 | 回滾 | minor | 折 | RETIRE-IF 寫明一個 ref 一筆、成立只是攤給人裁;不加 `_metric_gate_off` 分支並寫理由(沒有 RULE 行讀它) |
| V3 | 回滾 | major | 折 | 查過秘密掃描沒有可照搬的提醒;三條無聲放行寫成限制⑲,原本做不出來的 REVISIT 換成每台機器三件照字面做得到的事(己組) |
| V4 | 回滾 | minor | 折 | 回退改成照〈連帶〉十三項反向拆,列出每個要改回的數字,加各篇筆記的句子與新節點;不加 `_metric_gate_off` 分支,所以不用拆 |
| V5 | 回滾 | minor | 折 | 有破壞的出路在逐筆放行那一條補「放行檔要提交、已記的留痕會失效,趕時間用單次略過」 |
| V6 | 回滾 | minor | 折 | 限制⑬(永久放行)與新的限制⑳(舊版 `--ack --all`)各附一條 REVISIT |
| V7 | 回滾 | minor | 折 | 回退寫明兩支分開更新時印既有那句提醒(兩種情況都講到了),不另改 |
| H1 | 架構對齊 | major | 折 | 同甲組:不抽共用,設定讀法自己一支並寫明驗證順序與跟秘密掃描差在哪兩步;〈重用〉寫明為什麼不算第二種做法 |
| H2 | 架構對齊 | minor | 同 I1 | — |
| H3 | 架構對齊 | minor | 同 E6 | 另寫一句為什麼不叫 `_ss_remote_trust`(它防的是 `--remotes=` 排除提交;這裡只用五個確切名字),剩下的推送網址不同那一種寫進限制⑦ |
| H4 | 架構對齊 | minor | 折 | `lands_in` 用 `lumos append` 加 Systems/每輪修補差異派工;csharp規則包的 `responsibility` 補新節寫進連帶第 8 項 |

合計 34 列:折 34(其中寫「同 X」的 6 列:E1、I2、I3、U5、H2、H3),放行 0,重現不到 0。

## 重現表

折回前自己重現過的(都 HIT;實驗目錄 `/private/tmp/claude-501/s/775841488459/scratchpad/cd-fold2/`,oasdiff 1.43.0 定版叫法、工作目錄是空資料夾):

| 編號 | 命令 | 輸出摘要 | 結果 |
|---|---|---|---|
| C1、E1 | `oasdiff breaking ../base.yaml ../rev1.yaml --fail-on ERR --format json --config ../empty.yaml --allow-external-refs=false`(securitySchemes `apiKey` → `http`) | 一筆 `api-security-component-type-changed`、level 3、`section` 是 `components`,沒有 `operation`、`path`;rc=1 | HIT |
| E1 | 同上,`rev2.yaml`(oauth2 兩個網址改掉);`rev3.yaml`(刪請求欄位 `b`) | 兩筆 level 2、沒有 `operation`、`path`、rc=0;一筆 `request-property-removed` level 2、有 `POST` 與 `/orders`、rc=0 | HIT |
| E3 | 同上,兩版開頭都加 `# header` 與 `---` | 照常比出 level 3、rc=1 | HIT |
| E4 | `git --literal-pathspecs ls-tree -r -z --full-tree HEAD -- ./api/o.json`、`api//o.json` | 都回 `api/o.json` | HIT |
| E7 | `_semver_parse("1.43")` | `(1, 43)`,小於 `(1, 43, 0)` | HIT |
| E2、U5、U1、U2、U3、U4、V1、H1、I1、E5、E6 | 讀 `scripts/lumos` 的 `_ss_state_load`、`_ss_state_save`、`_ss_tool_rc`、`_ss_main`、`_nodehome_cat_sizes`、`_ls_tree_items`、`_ss_git_each`、`_ss_read_blobs`、`_ss_read_text`、`_SLOT_METRIC_KINDS`、`_slot_retire_err`、`_ss_cfg_parse`、`_push_mainlines` | 席位描述的行為與程式一致 | HIT |

## 第 3 輪要特別看的

1. 「別版的清單兩版都有才比」(範圍 2、取檔第 1 步):有沒有別的情境讓別版列的路徑被誤擋,或讓只有主線列的文件在分支上被刪、改名時無聲(限制⑦已承認刪除這一種)。
2. 不抽共用之後,這道閘直接叫的 `_ss_*` 函式清單(〈重用〉)每一支的實際語意跟計劃寫的對不對得上,特別是 `_ss_spawn_wait` 的 `cwd`、`_ss_tool_rc` 一律標逾時、`_ss_state_save` 不傳 `tip`。
3. 兩種逾時分開與問版本不吃預算(範圍 1):整次推送的合計上限還有沒有漏洞;最壞時間約 15 分鐘一個 ref 的算法。
4. `operation`、`path` 缺欄用 `-` 之後,指紋會不會在別的規則上撞在一起而一次放行放過兩筆(範圍 4、5)。
5. 限制⑲⑳㉑與 RETIRE-IF 的回頭條件是不是都照字面做得出來,而且條件成立時真的會有人看到。
