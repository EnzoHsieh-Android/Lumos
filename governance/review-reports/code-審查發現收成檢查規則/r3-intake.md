# r3 收貨紀錄

- 派七席,一律 Sonnet 5.6(主人 2026-12-22 原話「subagent統一使用sonnet 5.6」):正確性、邊界、整合、資源、通才(八角度)、架構對齊、資安。高風險級,外家條件席不派(單家族視角下未發現)。
- 派法同 r1、r2:外層用命令列 `claude -p --model claude-sonnet-5-6` 派真正的審查席(協調者交代「Agent 工具的 sonnet 別名可能指到 5.5」,所以不用 Agent 工具的別名)。收貨後從逐字稿核對:七席內層每一則回覆的型號都是 claude-sonnet-5-6。這輪交回的報告第一行就是檔級宣告、沒有縮排,存檔一字未動。
- 審的是修補後的固定提交 214c70c5ca071700b6b9ee8b1677e425e0bfd8d6;修補鏡頭照共用範本 §3.1 附 r3-repair.patch(修補前 800b65d5355f9acf9bf17c45de087521eb3faa56 → 修補後 214c70c5…)與 r3-repair-binding.json,每席每條寫「歸因」。派工鏡頭由編排者手跑 `dispatch-lens` 貼進派工詞(同 r1、r2)。
- 七份報告都過 `report-normalize`(本來就是正規格式)、`quote-check`(全部錨定)、`refcheck`、`seat-check`;31 條發現,major 8 條、minor 23 條,沒有 blocker。
- 處置:31 條全折,沒有放行、沒有駁回。

## 編號對照(帳上編號 = 席位字母 + 報告編號)

- 正確性-sonnet56:k1=F1(JSON 第二次讀取讓第一次漏報,major)、k2=F2(三點範圍右端的 -)、k3=F3(幾種標記寫法默默丟掉)、k4=F4(常數表讓無關小改動整支不檢查)、k5=F5(條件式 import 被丟)、k6=F6(分段行號對齊沒測試)、k7=F7(註解的斷詞耗時不對)
- 邊界-sonnet56:b1=F1(挑頂層區塊平方時間,major)、b2=F2(JSON 第二次讀取,major)、b3=F3(條件式 import、常數表)、b4=F4(數語法單元吃 1.4GB)、b5=F5(三點範圍右端的 -)、b6=F6(引號檔名的二進位)
- 整合-sonnet56:i1=F1(JSON 第二次讀取,major)、i2=F2(句中標記那條測試擋不住改壞,major)、i3=F3(防竄改基準線對不上)、i4=F4(只報不擋那條 RULE 綁的測試只驗一半)、i5=F5(S17 寫 2、測試用 1)、i6=F6(一支都沒檢查仍印沒有命中)
- 資源-sonnet56:m1=F1(挑頂層區塊平方,major)、m2=F2(整個範圍讀進記憶體)、m3=F3(同一行重複 json 指派平方)、m4=F4(標題正規式平方)
- 通才-sonnet56:g1=F1(JSON 第二次讀取,major)、g2=F2(`A...-x`)、g3=F3(不在行首的標記默默丟掉)、g4=F4(條件式 import 被丟)
- 架構對齊-sonnet56:s1=F1(範圍另寫一套、不收空樹縮寫,major)、s2=F2(引號檔名的二進位)
- 資安-sonnet56:x1=F1(三點範圍右端的 -)、x2=F2(docs 是捷徑時寫到 repo 外)

## 重現表(修補前那一版 = 提交 214c70c5ca071700b6b9ee8b1677e425e0bfd8d6 的 scripts/lumos,配新測試檔;輸出全文在 r3-repro.txt)

| 發現 | 結果 | 證據 |
|---|---|---|
| k1 b2 i1 g1 | HIT | t_finding_rules_json_branch_both_loads 在修補前 if/else、try/except、先讀再條件覆寫三條只報後一次([6]、[6]、[5]),--diff 只改到 if 分支印「三條規則都沒有命中」 |
| m3 | HIT | 同一支「同一行重複 8000 次 json 指派 15 秒內」在修補前 32.7 秒 |
| b1 m1 | HIT | 修補前對 30 萬行 `a.b()` 的新檔跑 `check --diff` 300 秒未完成(席位重現);修補後 2.3 秒、列進沒檢查 |
| k4 k5 b3 g4 k6 | HIT | 同一條路(只解析改到的區塊);t_finding_rules_token_cap 改寫後在修補前「數語法單元到上限加一就停」紅(數了 824 個);條件式 import、常數表兩種照席位重現在修補前漏報與誤指,修補後整條路刪掉 |
| b4 k7 | HIT | 修補前 16MB 密集短行 32 秒、1.44GB(席位重現);修補後 1.9 秒、0.59GB |
| s1 | HIT | t_finding_rules_diff_from_empty_tree 在修補前 `4b825dc..HEAD`、`4B825DC642CB..HEAD` 兩條 rc 2 |
| k2 b5 g2 x1 | HIT | 同一支在修補前 `HEAD...--all`、`HEAD...-x` 兩條紅(GIT_TRACE 看到 merge-base 收到 -x) |
| i2 k3 g3 | HIT | t_finding_rules_tag_at_line_start 改寫後在修補前粗體、引用、勾選框、表格、• 五條紅;句中那條改成出處停在行尾,用改壞(match 換 search)驗證會紅(r3-mutation.txt) |
| b6 s2 | HIT | t_finding_rules_diff_only_python 在修補前「檔名帶引號的二進位 .py 算進認不出的那幾支」紅 |
| m2 | HIT | 同一支在修補前「--diff 只帶 Python 候選檔的路徑」與「照宣告大小分批讀」紅;修補前從空樹起算本 repo 144 秒、10.2GB(席位重現),修補後 14.5 秒、1.5GB |
| m4 | HIT | t_finding_rules_head_re_linear 在修補前逾時(180 秒) |
| x2 | HIT | t_finding_rules_log_dir_symlink 在修補前兩條紅(決策帳寫到外面的資料夾) |
| i6 | HIT | t_finding_rules_nothing_checked 在修補前兩條紅(印「三條規則都沒有命中」) |
| i5 | HIT | 讀測試:t_finding_rules_cli_wiring 只造一個迴圈、跑 `--min-loops 1` |
| i4 | HIT | 讀測試:綁定的 t_finding_rules_range_changed_lines 沒有讀 .lumos/lint.json 與 .lumos/rules/ 的斷言 |
| i3 | HIT | `lumos anchor verify` 在 214c70c5 失敗(測試總檔在簽核後又改過) |

## 根因分組與修法

- **AE JSON 第二次讀取**(k1 b2 i1 g1,major;m3):每次讀取照舊先看「到同名下一次 json 讀取為止」那段的取值;那段沒有取值時,指到後面第一個取值(兩條分支都讀 json 時,前一次讀取一樣流得到後面)。停點與起點都改用「那個運算式的結尾位置」比,不只比行號,同一行重複寫也線性。取值的位置每個(作用域, 名字)只算一次、二分搜尋取段。
- **AF 只解析改到的區塊整類拿掉**(b1 m1,major;k4 k5 b3 g4 k6 k7 b4):超過語法單元上限一律列進「沒檢查」,給路徑與 --diff 同一個判法;數語法單元改成串流、數到上限加一就停。刪掉 `_fr_top_spans`、`_fr_top_starts`、`_fr_tok_seen`、`_fr_group_spans`、`_fr_chunk`,`_fr_check_source` 不再收改到的行。測試總檔(282 萬個語法單元)因此照實列在「沒檢查」;完整檢查它要 40 秒、2.7GB、報 886 處(幾乎都是測試刻意呼叫原始 API 的雜訊)。
- **AG 範圍解析改用既有那套**(s1,major;k2 b5 g2 x1):跟 choice-points、lint-waive 同一套——形狀走 `_lens_range_ok`(恰好一個 `..`、兩端非空、沒有三個點、不以 - 開頭;只給起點補成 `..HEAD`),起點走 `_range_start_sha`(提交或空樹完整碼與至少 7 碼縮寫),終點走 `_lens_full_sha`(要是提交);兩支都帶 `--end-of-options`。解出來的完整編號寫回範圍再交給 git diff。三個點不再收。
- **AH 行首標記照 CommonMark**(i2,major;k3 g3):先拿掉粗體 `**` 與反引號(行內格式),再跳過容器記號(引用 `>`、清單記號、勾選框 `[ ]`、表格的 `|`、`•`)看段落開頭是不是「機檢:」;出處去掉尾端的 `|`。句中那條測試改成出處停在行尾,改成 search 時真的會被算進去。
- **AI 引號檔名的二進位**(b6 s2):`Binary files … and "b/…" differ` 這種被 git 加了引號的二進位檔算進「認不出是哪支檔」那一筆。
- **AJ --diff 只取 Python 候選檔**(m2):先用 `--name-status -z` 列改到的檔,只把 .py 與沒副檔名的(改名時連舊路徑)交給 `git diff`,一次帶 200 組 `:(literal)` 路徑;範圍右端的內容照宣告大小分批讀,每批合計不超過單檔上限。
- **AK 標題正規式**(m4):`\s*(?:\*\*)?\s*` 改成 `\s*(?:\*\*\s*)?`,空白不再能被兩個 `\s*` 窮舉分割。
- **AL 帳檔資料夾是捷徑**(x2):共用的 `_escape_log_guard` 另擋「帳檔所在的資料夾是捷徑」(決策帳與逃逸帳都直接放在 docs 底下);不往更上層查,macOS 的暫存目錄本身就經過系統捷徑。
- **AM 一支都沒檢查**(i6):`check` 記下真的檢查了幾支;一支都沒有時印「沒有可檢查的 Python 檔」,不印「沒有命中」;JSON 輸出加 `checked`。
- **AN 綁定測試補齊**(i4 i5):新增 t_finding_rules_not_wired_to_gate(lint.json 與 rules/ 沒有 fr/、有命中結束碼照樣 0),RULE 改綁它;S17 的命令列測試改造兩個迴圈、跑 `--min-loops 2`。
- **AO 防竄改基準線**(i3):測試總檔這輪又改,推送前照流程重簽(代簽,引主人原話)。

## 歸因(修補因果)

- 修補造成(帶進 --regression-set):k1 b2 i1 g1(r2 的 S 組把停點改成下一次 json 讀取)、b1 m1 k4 k5 b3 g4 k6 k7 b4(r2 的 T 組新增「只解析改到的區塊」與數語法單元)、k3 g3 i2(r2 的 P 組把標記改成要在行首、新測試的句中案例擋不住改壞)、i3(r2 修正關卡之後又改測試總檔、沒重簽)。
- 原有漏查:k2 b5 g2 x1(修補前只看整串開頭,三點右端一樣放行)、s1(範圍一直是另寫的一套,r2 只補了完整 40 碼)、b6 s2(r2 才開始認二進位,引號那種修補前後都不列)、m2 m3 m4 x2 i4 i5 i6(修補前後同樣行為,席位兩版實跑或讀碼佐證)。
- 席位寫「未判定」的六條(k2 k4 k5 k6 k7 b3)由編排者判定:k4 k5 k6 k7 b3 走的是 r2 才新增的那條路、修補前不存在,算修補造成;k2 依讀碼,修補前只檢查整串開頭,同樣放行,算原有漏查。

## 機檢標記

- 機檢:perf 邊界-sonnet56#F1,資源-sonnet56#F1,資源-sonnet56#F2,資源-sonnet56#F3,資源-sonnet56#F4,邊界-sonnet56#F4
- 機檢:git-range 架構對齊-sonnet56#F1,正確性-sonnet56#F2,邊界-sonnet56#F5,通才-sonnet56#F2,資安-sonnet56#F1
- 機檢:dup-impl 架構對齊-sonnet56#F1
- 機檢:test-gap 整合-sonnet56#F2,整合-sonnet56#F4,整合-sonnet56#F5,正確性-sonnet56#F6
- 機檢:path-boundary 資安-sonnet56#F2
- 機檢:msg-misleading 整合-sonnet56#F6

(perf、git-range、msg-misleading 在類別表是「要判斷」;這裡標它們是因為各自寫成了會紅的測試。)

## 先查世界

- PRIOR-ART:AF 組查同類工具怎麼處理超大的檔。Semgrep 預設 `--max-target-bytes` 1MB,超過的檔直接略過、加 `--verbose` 列出(https://semgrep.dev/docs/cli-reference 、https://semgrep.dev/docs/ignoring-files-folders-code);SonarQube 的 `sonar.filesize.limit` 預設 20MB,超過的檔排除在分析範圍外(https://docs.sonarsource.com/sonarqube-server/9.9/analyzing-source-code/analysis-parameters)。兩家都是「超過就略過、照實講」,沒有人做「只解析改到的區塊」。採用:超過上限一律列進沒檢查,數語法單元串流、到上限就停。排除:r2 採的「分段解析」——這輪三席各自打出平方時間、條件式 import 漏報、常數表誤指,下一輪還會從別的語法形狀打穿。
- 方向:要換 — T 組(r1 的 F、r2 的 T、這輪的 AF)連三輪都有 major;上面兩個來源都是略過大檔、照實列出,r2 判「不採略過」的理由(兩支大檔最常改)這輪用實測推翻:lumos 本體 106 萬個語法單元照樣在上限內被檢查,只有測試總檔被略過,而完整檢查它的 886 處幾乎都是雜訊。無人值守模式下由我代裁換方向(見「代裁」)。
- PRIOR-ART:AE 組查「兩條分支都賦值時,後面的使用算誰的」。到達定義是「可能」分析,分支匯合處取前驅輸出的聯集,兩條分支的定義都流得到匯合點(https://groups.seas.harvard.edu/courses/cs252/2015fa/lectures/Lec02-Dataflow.pdf 、https://www.uio.no/studier/emner/matnat/ifi/IN5440/h22/slides/02-dfa.pdf)。採用:前一次讀取也算流得到後面的取值;不做控制流圖,用「那段沒有取值就指到後面第一個取值」近似聯集,寧可多報。
- 方向:對 — AE 組 r2(S 組)與這輪都出現、這輪有 major;改回「聯集」是到達定義的標準語意(上兩個來源),r2 錯在把「下一次 json 讀取」當成殺掉前一次定義的點,形狀本身(排序加二分搜尋)不用換。
- PRIOR-ART:AG 組查外來的版本字串怎麼交給 git。git 官方文件建議對不可信的名稱用 `--end-of-options`(https://git-scm.com/docs/git-rev-parse.html),同類問題整理(https://nesbitt.io/2026/07/21/end-of-options.html)把這類歸為參數注入 CWE-88,修法是加 `--end-of-options`、路徑前加 `--`。採用:改用專案既有、已帶 `--end-of-options` 的 `_lens_full_sha` 與 `_range_start_sha`,形狀用既有 `_lens_range_ok`。排除:r2 自己逐段比字首的做法(三點右端照樣漏)。
- 方向:對 — AG 組 r2(Q 組)與這輪都出現、這輪有 major;換成專案既有的同一套就是最小解,兩個來源都指向「交給 git 時用 --end-of-options,不靠字面猜」。
- PRIOR-ART:AH 組查 Markdown 的行首怎麼算。CommonMark 把引用與清單項目定為「容器區塊」、段落是裝行內內容的「葉區塊」(https://spec.commonmark.org/0.31.2/ 的 Container blocks 與 Leaf blocks);GFM 的勾選框與表格也是區塊結構(https://github.github.com/gfm)。粗體與行內程式碼是行內格式。採用:先剝容器記號、去行內格式,再看段落開頭。
- 方向:對 — AH 組 r2(P 組)與這輪都出現、這輪有 major(測試缺口);照規格的容器與行內之分來剝,比 r2 只認清單記號完整,是同一方向往規格補齊。
- PRIOR-ART:AJ 組:git 的 pathspec 用 `:(literal)` 關掉萬用字元(https://git-scm.com/docs/gitglossary#Documentation/gitglossary.txt-aiddefpathspecapathspec),`--name-status -z` 印出不加引號的原始路徑(https://git-scm.com/docs/git-diff)。採用。
- PRIOR-ART:AK 組:正規式窮舉回溯的成因是相鄰、可重疊的量詞(https://www.regular-expressions.info/catastrophic.html)。採用:把選填的 `**` 跟它後面的空白綁在一起,兩段空白不再相鄰。
- PRIOR-ART:AL 組:CWE-59 跟著連結寫檔(https://cwe.mitre.org/data/definitions/59.html)。沿用既有 `_escape_log_guard`,只補「所在資料夾」一層。
- PRIOR-ART:AI、AM、AN、AO 組是補判斷、補輸出、補測試與照流程重簽,沒另上網查。

## 代裁(無人值守,主人 2026-12-22 交代「要人選的照建議裁並記理由;同一審查迴圈超過三輪先上網找業界最佳解」)

- 換方向:AF 組照上面的世界查證,由「只解析改到的區塊」換成「超過上限就略過、照實列出」。理由寫在〈先查世界〉。待複核。
- 加開第四輪:這是上限那一輪而且有 major,全部折入之後代裁 `cap-decision extra-round`,寫跑滿回顧,第四輪起每輪多派一席世界鏡頭。待複核。
