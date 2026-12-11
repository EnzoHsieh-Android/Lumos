---
type: project
status: todo
created: 2026-12-11
updated: 2026-12-11
tags:
  - type/project
  - status/todo
  - scope/loop-engineering
lands_in:
  - Systems/loop-convergence-recording
  - Systems/reversibility-governance-ledger
related:
  - "[[Projects/證據先行代碼審_計劃]]"
  - "[[Projects/證據包產生與派工注入_計劃]]"
  - "[[Projects/代碼審minor解綁_計劃]]"
---
# 記帳依據判讀與誤報紀錄_計劃

## 白話

[[Projects/證據先行代碼審_計劃]] 拆出來的第二份(2026-12-11 使用者裁「拆成三份小計劃」):代碼審記帳(`canary record --report`)時,lumos 逐條看席報告的每個發現有沒有寫出依據(證據編號、規則、改動以外的對照檔、跑得出紅的重現),把判讀結果記進帳、印出該怎麼處理;審查員判某筆證據是誤報時也記進帳,給人抽查。**處置閘、回放、凍結判定一律不改**(總綱 d6):這份只產生紀錄與提示,放不放行仍照既有規則由編排者處置。

沿用總綱已裁 d1(沒依據降成建議)、d4(翻紅重現算第四種依據)、d5(沒依據的 major 先重現再降)、d6(判讀只在記帳做、閘不改)、d7(密鑰命中要有去向、只印清單不擋)。證據包從哪來在 [[Projects/證據包產生與派工注入_計劃]]。

## 為什麼

總綱〈為什麼〉:AI 審查員會拿自己的偏好當標準,結論不可重現。總綱設計審第二輪證實把判讀接進處置閘會跟既有逐條放行核對互卡,使用者裁 d6 改成只留帳與提示;第三輪指出記帳時沒有範圍可判對照檔依據、證據包壞檔會不會擋記帳、帳欄沒有上限。這份只解決這幾件。

## 舊否決比對

- 撞到的舊否決:「逐段找範圍」(`_report_findings_missing_severity` 說明記的使用者裁甲:依標題結構找每條的範圍,三輪都被子標題、層級錯位、同名標題、縮排、編號子標題打穿)。
- 這份怎麼避開:區塊只用 `_report_severity_lines` 已經找到的 `severity:` 宣告行切(跟 `report-normalize --items` 的序號同一套),**完全不讀標題**;標題怎麼寫都不改變歸屬(S1 驗中間夾子標題)。代價是 `依據:` 必須寫在自己那條的 `severity:` 行之後,寫錯位置會算給上一條——派工詞照寫,寫錯的後果是那條記成沒依據並印提示,不擋任何閘。

PRIOR-ART: 業界 AI 分流做法把疑似誤報保留在報告並標判讀、閘只擋確定性結果(https://dev.to/aws-builders/let-an-ai-clear-out-your-false-positives-without-letting-it-hide-a-real-bug-1akl);證據接地的審查留言(https://arxiv.org/html/2510.10290v1)。最小解層級=記帳既有的讀報告路徑多讀兩種行、帳上多五個欄位;不改任何閘。

RETIRE-IF: 上線跑滿十個代碼審迴圈後,印出「沒依據」的條目被編排者照提示處置(放行或重現)的比例低於兩成,或人抽查誤報紀錄發現判讀錯誤多於判對——就拿掉判讀,只留誤報紀錄。

## 範圍

1. **依據的寫法與區塊**:只判代碼審迴圈(`_roster_kind(<迴圈>)` 不是 `"design"` 的);設計審迴圈記帳時整段不跑、不寫新欄位。席報告每條發現寫一行 `依據:`,四選一:`E<編號>`(`E` 加 12 個十六進位字,可能帶 `-2` 這類尾碼,算法見 [[Projects/證據包產生與派工注入_計劃]])、`rule:<代號>`、``file: `路徑:行號` ``、`repro:` 後接指令並在下一個圍欄附跑出的輸出。**區塊只用 severity 宣告行切、不讀任何標題**(見〈舊否決比對〉):各條發現的位置取 `_report_severity_lines` 去掉檔首檔級那行之後的清單(序號同 `report-normalize --items`,clean 也佔序號);某條的區塊是它的 `severity:` 行到下一條的 `severity:` 行之前,最後一條到檔尾;寫在第一條之前的 `依據:` 不算任何一條。區塊內只看可見行:圍欄內(`_visible_lines` 預設)與引句行(以 `引句:` 開頭)不算,符合 `_SEV_SUMMARY_LINE_RE` 的總結句行也不算;例外是 `repro:` 要讀它下一個圍欄的內容(`_visible_lines(keep_fenced=True)` 那一份)。`依據:` 要在行首(容許前面的空白與 `-`、`*`、`+` 列表符號)。`severity: clean` 的條不判。一條有好幾行 `依據:` 時任一行合格就算有。
2. **合格判法與範圍來源**:判讀要的證據清單與範圍都從記帳帶的 `--evidence <rN-evidence.json>` 讀。讀檔照 [[Projects/證據包產生與派工注入_計劃]] 讀端那一套(只收 `governance/review-reports/` 底下、逐段擋符號連結、上限 1 MB),讀出 JSON 物件後核對三件事:頂層 `format` 等於 `evidence_pack_v1`;頂層 `head` 等於本輪派工單的 `base_commit`(讀法照 `_fix_dispatch_base`:派工當下記的 HEAD,也就是凍結 patch 的頭);`base`、`head` 都是 40 碼十六進位。本計劃讀的鍵名:頂層 `format`、`base`、`head`、`items`(清單),每筆讀 `id`、`rule`、`source`;密鑰命中是 `source` 等於 `secret-scan` 的那幾筆。這組鍵名證據包計劃只寫了欄位內容、沒寫字面鍵名,實作那邊照這組命名(回頭條件見文末)。判法:`E`:編號要等於 `items` 某筆的 `id`。`rule:`:要等於 `items` 某筆的 `rule`;或等於 lumos 內建題庫的題目編號(`_STACK_QUESTION_SPECS` 各棧清單每題的 `id`)或類別(`_PITFALL_QUESTIONS` 的鍵),不現跑 pitfalls;或寫成 `Projects/<計劃>#S<n>`,而 head 樹裡那篇計劃(`git show <head>:<圖譜根>/Projects/<計劃>.md`)用 `_clause_rows_noindex` 讀得到 `[S<n>]` 的定義行。`file:`:用 head 的樹判(`git show <head>:<路徑>`,不讀工作目錄,記帳時已折入的修補不影響行號),檔要在、行號在檔長內、那一行不是 base..head 新增或修改的行;絕對路徑或用 `..` 跳出 repo 的不合格。`repro:`:下一個圍欄要有至少一行非空輸出。證據包判不了時(沒帶 `--evidence`,或讀檔被擋、不是合法 JSON、三項核對任一不過):`E`、`rule:`、`file:` 一律記「判不了:<原因>」(跟「沒依據」分開;`rule:` 的內建題庫與條款那兩條路也要 head 才判得了,所以整種判不了),`repro:` 照判,並印一行說明;**不擋記帳**(判讀不是閘,不讓它卡住寫帳)。
3. **記進帳**:`canary record --report` 生效後把結果寫進那筆帳的新欄位。五個欄位,型別都登記進 `_GOV_FIELD_TYPES`:`basis_items`(list,每筆是物件,鍵 `n` 序號、`sev` 原報等級、`state` 值 `has`/`none`/`undetermined`、`kind` 值 `E`/`rule`/`file`/`repro`/空字串、`why` 原因一句;最多 200 筆)、`basis_total`(int,總條數;超過 200 筆時靠它知道被截幾筆)、`basis_rev`(str,判法版本,程式常數,判法改了就改版,統計時分得開新舊判法)、`evidence_path` 與 `evidence_sha256`(str,帶 `--evidence` 而且檔讀得到時才寫,不管核對過不過)。新欄位隨帳列整行進凍結閉包的指紋(閉包本來就收整行),但處置閘、凍結判定、回放都不讀它們。
4. **印處理提示**:沒依據的 minor:「可附理由放行,理由寫『沒依據,依 d1 降成建議』;有 blocker 席或有原報 major 被排除的輪,照既有規則要全折」。沒依據的 major 以上:「先機械重現(d5):重現得出照 major 折;重現不到列進 refuted-set、intake 重現表同一列寫 MISS」。判不了的條目:「證據包判不了(<原因>),這幾條的依據沒判」。只印不擋,回傳碼跟不印時相同。
5. **誤報紀錄**:席報告寫 `誤報: E<編號>[, E<編號>…] 理由:<一句>`(行首開頭、只看可見行,圍欄內與引句行不算;一行可列多個編號)。記帳時逐個編號記進那筆帳的 `false_positives`(list,每筆是物件,鍵 `id` 編號、`source` 取證據包那筆的 `source`(證據包判不了或編號不在證據包時寫空字串)、`why` 理由、`seat` 那筆帳的 `--auditor`;最多 500 筆),筆數另記 `false_positives_total`(int);兩欄都登記進 `_GOV_FIELD_TYPES`。
6. **密鑰去向清單**(d7):載體記帳時,讀同一輪已記帳的所有席報告與載體報告,證據包裡 `source` 是 `secret-scan` 的每一筆,編號若沒有在任何報告的 `誤報:` 行或任何發現區塊的 `依據:` 行出現,就把它的編號印成一份清單。證據包判不了時印一行「證據包判不了,密鑰去向沒核」。只印不擋。
7. **gov --stats 的誤報段**:印近 90 天 AI 判誤報的筆數(依 `source` 分)與抽查指令;同一席同一份報告記了兩筆帳(留痕一筆、當載體一筆)時,以「席名、報告 sha256、證據編號」去重(席名加報告 sha256 併筆的做法照 `_review_yield_round`)。canary 帳進統計的欄位對映(`cmd_gov` 的 canary mapper)要加 `false_positives`。
8. **生效日與開關**:程式常數 `_REVIEW_BASIS_SINCE`(帶時區的時間字串,寫法同 `_FINDING_SEAT_SINCE`,值定為合進主線的隔天 00:00),可用環境變數 `LUMOS_REVIEW_BASIS_SINCE` 覆寫(讀法照 `_finding_seat_since_key`:純日期當台北 00:00,看不懂時用常數);測試總檔比照 `LUMOS_FINDING_SEAT_SINCE` 預設推到 9999-12-31,讓既有造帳測試停在生效前,新測試自己改回。比的是迴圈首筆帳的 `ts`(`_loop_ts_key`);首筆帳讀不出時間時當生效前(不判)。生效前的迴圈不判、不寫五個新欄位任何一個、不印提示與清單。開關 `.lumos/config.json` 的 `review_basis.gate`,值 on/off,沒設時是 on;讀法照 `_note_lint_config` 的形狀(`_review_basis_config` 回 `{"mode","warnings"}`,看不懂的值當 on 並印一行警告)。off 時:不判、不寫五個新欄位任何一個(`--evidence` 照收,但連路徑與 sha256 也不記)、不印提示與清單。[[Projects/證據包產生與派工注入_計劃]] 的 `evidence_pack.gate` 是 off 時,「證據包判不了」那行說明不印(那時本來就沒有證據包),條目照記判不了。

## 驗收條款

- [S1] 當 `依據:` 行寫在下一條發現的 `severity:` 行之後,應算給下一條;中間隔著任何標題都不影響歸屬;寫在第一條之前、總結句行、圍欄內或引句行的不算;`severity: clean` 的條不判;設計審迴圈(`_roster_kind` 為 design)記帳時不判 [scope:1] [test:t_basis_item_block_bounds]
- [S2] 當依據寫的證據編號不在 `--evidence` 那份證據包裡,應記沒依據 [scope:2] [test:t_basis_unknown_evidence_id]
- [S3] 當依據寫 `rule:<代號>`,代號不是證據包任何一筆的 `rule` 欄、不是內建題庫的題目編號或類別、也不是 head 樹裡存在的 `Projects/<計劃>#S<n>` 條款,應記沒依據 [scope:2] [test:t_basis_rule_must_exist]
- [S4] 當依據寫 ``file: `路徑:行號` ``,而那支檔不在 head 提交的樹、行號超出檔長、那一行是 base..head 新增或修改的、或路徑是絕對路徑或跳出 repo,應記沒依據;工作目錄在 head 之後多了修補提交時,判法結果不變 [scope:2] [test:t_basis_file_uses_head_tree]
- [S5] 當依據寫 `repro:` 卻沒附輸出圍欄,應記沒依據;附了的記有 [scope:2] [test:t_basis_repro_needs_output]
- [S6] 當記帳沒帶 `--evidence`,或帶的檔不是合法 JSON、是符號連結、超過 1 MB、在 `governance/review-reports/` 以外,`E`、`rule:`、`file:` 依據應記「判不了」,記帳應照常寫入(回傳碼跟沒有判讀時相同)並印一行說明;證據包檔頭的 base 或 head 不是這個迴圈本輪凍結 patch 的範圍兩端時也一樣 [scope:2] [test:t_basis_no_evidence_not_blocking]
- [S7] 當生效後、`review_basis.gate` 是 on,記帳應在那筆帳寫 `basis_items`、`basis_rev`;同一份帳去掉五個新欄位,`loop status --disposal`、凍結判定與 `loop replay` 回放的判定結果應相同(新欄位隨帳列進凍結閉包的整行指紋,但判定不讀) [scope:3] [test:t_basis_recorded_gates_unchanged]
- [S8] 當報告有 250 條發現,`basis_items` 應只記 200 條並記總條數 [scope:3] [test:t_basis_items_cap]
- [S9] 當一條 minor 沒依據、一條 major 沒依據,記帳應印出各自的處理提示,回傳碼跟不印時相同 [scope:4] [test:t_basis_hints_printed]
- [S10] 當席報告有 `誤報: E1a2b3c4d5e6f 理由:…` 與 `誤報: E111111111111, E222222222222-2 理由:…`,帳上應有三筆誤報紀錄;引句行與圍欄內的同字樣不算 [scope:5] [test:t_false_positive_logged]
- [S11] 當證據包有兩筆密鑰命中,一筆出現在某席的 `依據:` 行、另一筆哪裡都沒出現,載體記帳應只印後一筆的編號 [scope:6] [test:t_secret_hits_without_disposition_listed]
- [S12] 當同一席同一份報告記了兩筆帳、都帶同一筆誤報,`gov --stats` 的誤報段應只算一次 [scope:7] [test:t_gov_stats_false_positive_dedupe]
- [S13] 當迴圈首筆帳早於 `_REVIEW_BASIS_SINCE`,或 `review_basis.gate` 是 off,記帳應不寫五個新欄位任何一個、不印提示與清單;首筆帳時間讀不出時當生效前;`review_basis.gate` 是看不懂的值時當 on 並印一行警告 [scope:8] [test:t_basis_since_and_off]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 第 1 條沒依據、第 2 條 `severity:` 後隔一個 `####` 子標題再寫 `依據: E…`;報告尾「總結:依據: E…」;一條 clean;另一份同樣內容記在設計審迴圈 | 第 1 條沒有、第 2 條有;總結不算;clean 不判;設計審那筆沒有 basis 欄位 | 本計劃範圍第 1 項 |
| S2 | `依據: E000000000000`,證據包沒有 | 記沒依據 | 總綱 d1;範圍 2 |
| S3 | `rule:no-such-rule`;`rule:kt-compose`(題庫題目編號、證據包沒有);`rule:Projects/證據先行代碼審_計劃#S3`(head 樹裡沒有這條) | 第一、三沒依據;第二有 | 本計劃範圍第 2 項 |
| S4 | 指到 base..head 新增的行、head 沒有的檔、`../x.py:1`、沒改的既有檔第 3 行;另在 head 之後提交一筆在檔頭插 10 行的修補再記帳 | 前三者沒依據、第四者有;插行後結果不變 | 範圍 2:用 head 提交的樹 |
| S5 | `repro:` 有指令沒輸出 | 沒依據;補上輸出後有 | 總綱 d4 |
| S6 | 不帶 `--evidence`;帶一個內容是 `{壞` 的檔;帶一個符號連結;帶一份 base 是上一輪範圍的合法證據包 | 四次都寫帳成功、E、rule、file 記判不了、各印說明 | 範圍 2:判讀不擋記帳 |
| S7 | 生效後記一筆;另造一份去掉五個新欄位的帳 | 兩份帳問處置閘、凍結判定、回放的判定結果相同 | 總綱 d6 |
| S8 | 250 條發現 | basis_items 200 筆、總條數 250 | 範圍 3:欄位上限 |
| S9 | 一條 minor、一條 major 沒依據 | 印兩段提示;回傳碼同不印 | 總綱 d1、d5 |
| S10 | 兩行誤報共三個編號(含一個帶 `-2` 尾碼);引句行也有 E1a2b3c4d5e6f | 三筆紀錄;引句那串不算 | 本計劃範圍第 5 項 |
| S11 | 兩筆密鑰命中,一筆在依據行 | 清單只有另一筆 | 總綱 d7;範圍 6 |
| S12 | 同席同報告兩筆帳都帶 E1a2b3c4d5e6f 誤報 | 誤報段只算 1 筆 | 本計劃範圍第 7 項 |
| S13 | 生效日前的迴圈;生效後 gate off;首筆帳 ts 是 `壞`;gate 值 `maybe` | 前三者都沒有新欄位、沒印提示;`maybe` 照判並多一行警告 | 本計劃範圍第 8 項 |

## 實務隱患

- 守衛面:判讀寫錯會讓編排者照提示把真問題放掉。處理:閘一律不改(S7 驗帶不帶欄位判定相同);原報 major 的提示是「先重現」,照既有規則只能折;四種依據各有反向測試。
- 不可逆:審查帳只能追加,欄位寫錯改不回來。處理:欄位不進閘、有上限(S8)、帶判法版本 `basis_rev`,統計時能分開新舊判法;可用開關關掉(S13)。
- 自我治理:審查系統量自己。處理:只記錄與提示,不改判準;RETIRE-IF 看提示有沒有被用上與抽查結果。
- 已排除:對外送出:只讀本機報告與卷證檔,不送任何東西出去。
- 已排除:金流:不碰付款或點數。
- 資源:讀報告與證據包都在記帳當下、單檔;證據包上限 1 MB(由產生端保證),帳欄有上限。

## 回退

- `review_basis.gate` 設 off:記帳不判、不寫新欄位、不印提示(S13)。已寫的欄位沒有讀者會因此改判(閘不讀它們),`gov --stats` 照讀誤報段。
- 判法改錯:改 `basis_rev` 版、修判法;舊筆照舊版留著,統計分版看。

## 不做

- 不改處置閘、回放、凍結判定的判法;新欄位隨帳列整行進凍結閉包的指紋(既有寫法,不另排除),但判定不讀。
- 不驗依據跟發現的相關性(只驗存在、形狀合格;跟帳上其他自填欄位同一個天花板)。
- 不擋記帳:依據判讀任何錯誤都只印說明。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 判讀只留帳與提示、閘不改 | 使用者 d6 | [[Projects/證據先行代碼審_計劃]] d6 |
| 證據不足降成建議並留紀錄 | 業界 AI 分流做法 | https://dev.to/aws-builders/let-an-ai-clear-out-your-false-positives-without-letting-it-hide-a-real-bug-1akl |
| 依據接地 | 證據接地的審查留言 | https://arxiv.org/html/2510.10290v1 |
| 沒依據 major 先重現 | 使用者 d5;代碼審原報 major 只能折 | [[Projects/代碼審minor解綁_計劃]] |
| 生效日與環境變數覆寫 | 發現記出處席位的生效日做法 | [[Projects/代碼審發現記出處席位_計劃]] |
| 誤報留紀錄給人抽查 | Semgrep Assistant 判誤報同意率 41% | https://semgrep.dev/blog/2025/building-an-appsec-ai-that-security-researchers-agree-with-96-of-the-time/ |
| 去重鍵 | `_review_yield_round` 的說明:同席同報告的留痕與載體兩筆以席名加報告 sha256 併成一筆 | `scripts/lumos` 的 `_review_yield_round` |

REVISIT:[when-status:Projects/證據包產生與派工注入_計劃=done][by:2027-06-30] 證據包上線後才有 E 依據可判;到時確認證據包實作用的鍵名(檔頭 format、base、head,清單 items,每筆 id、rule、source,密鑰命中 source 為 secret-scan)跟範圍 2 寫的讀法一致再實作範圍 2;不一致就改這份範圍 2 或在證據包計劃補鍵名
