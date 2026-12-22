# r4 收貨紀錄

- 這輪是跑滿三輪之後代裁加開的第四輪(人裁紀錄 `cap-decision extra-round`,跑滿回顧在 cap-retro.json)。派八席,一律 Sonnet 5.6(主人 2026-12-22 原話「subagent統一使用sonnet 5.6」):正確性、邊界、整合、資源、通才(八角度)、架構對齊、資安,外加第四輪起的世界鏡頭一席(上網查規格與同類工具對照)。高風險級,外家條件席不派(單家族視角下未發現)。
- 派法同前三輪:外層用命令列 `claude -p --model claude-sonnet-5-6` 轉交真正的審查席。收貨後從逐字稿核對:八席內層每一則回覆的型號都是 claude-sonnet-5-6(另一個型號字樣只出現在附件欄位)。
- 正確性、資源、架構對齊三份交回時被外層轉交包了一層:開頭一段轉交說明、每行多兩格縮排、尾端附代理編號與用量。編排者只去掉轉交說明、縮排與尾端那幾行(內容一字不改,原樣另存在暫存區);其餘五份原樣存檔。
- 架構對齊那份第 18 行把等級理由寫成條列裡的「**嚴重度**:」,收貨機器當成格式錯;退回同一個子代理(續接同一場會談、SendMessage 給它)自己改寫成「**等級說明**:」,前後比對只差那一行,改寫出現在該子代理自己的逐字稿裡。
- 審的是固定提交 34888c5b6f5abd53426b3e8fc76908c7c272bdf4;修補鏡頭照共用範本 §3.1 附 r4-repair.patch(修補前 214c70c5ca071700b6b9ee8b1677e425e0bfd8d6 → 修補後 34888c5b…)與 r4-repair-binding.json,每席每條寫「歸因」。派工鏡頭由編排者手跑 `dispatch-lens` 貼進派工詞。
- 八份報告都過 `report-normalize`、`quote-check`(全部錨定;資安席 clean、沒有引句)、`refcheck`、`seat-check`;33 條發現,major 7 條、minor 26 條,沒有 blocker。
- 處置:27 條折入,6 條原報 minor 附理由放行(帶逐條來源),沒有駁回。

## 編號對照(帳上編號 = 席位字母 + 報告編號)

- 正確性-sonnet56:k1=F1(--repo 指到子資料夾或環境開了照字面比對時整批取不到差異,major)、k2=F2(只刪行被說成沒改到 Python 檔)、k3=F3(同一串陳述裡直接再讀一次也報前一次)、k4=F4(計劃仍寫只解析改到的區塊)
- 邊界-sonnet56:b1=F1(--repo 子資料夾,major)、b2=F2(分批累加改壞測試照綠,major)、b3=F3(只刪行)、b4=F4(計劃仍寫只解析改到的區塊)
- 整合-sonnet56:i1=F1(上限測試擋不住改回只解析改到的區塊,major)、i2=F2(計劃第 8 項過時、副檔名說法矛盾)、i3=F3(只刪行)、i4=F4(候選清單把沒接的 kt-zip-slip 列成既有覆蓋)、i5=F5(測試總檔核可基準線停在舊內容)
- 資源-sonnet56:m1=F1(先讀整份差異才套上限)、m2=F2(try 豁免判斷平方)
- 通才-sonnet56:g1=F1(子資料夾、照字面比對、NFD 檔名三種整批取不到差異,major)、g2=F2(docs 指向 repo 內時手動逃逸記帳被擋,major)、g3=F3(只刪行)
- 架構對齊-sonnet56:s1=F1(另寫一份 name-status 解析)
- 資安-sonnet56:clean,沒有發現
- 世界-sonnet56:w1=F1(--repo 子資料夾,major)、w2=F2(引用區塊裡的圍欄範例被當成標記)、w3=F3(SARIF 沒有「沒檢查」的資訊)、w4=F4(SARIF 缺 GitHub 文件列的欄位)、w5=F5(.py 符號連結算成檢查了 1 支)、w6=F6(只用 CR 換行的檔漏報)、w7=F7(直線覆寫也報前一次)、w8=F8(try 豁免清單跟實際會丟的例外對不上)、w9=F9(原始 API 只抓直接呼叫)、w10=F10(`or {}`、海象、別名不報)、w11=F11(幾種 Markdown 寫法的標記默默不算)、w12=F12(計劃仍寫只解析改到的區塊)、w13=F13(說明字串仍寫兩端可以是樹)、w14=F14(超過 2MB 的席報告截斷沒提示)

## 重現表(修補前那一版 = 提交 34888c5b6f5abd53426b3e8fc76908c7c272bdf4 的 scripts/lumos,配新測試檔;輸出全文在 r4-repro.txt)

| 發現 | 結果 | 證據 |
|---|---|---|
| k1 b1 g1 w1 | HIT | t_finding_rules_diff_pathspec_from_top 在修補前「--repo 指到子資料夾」「GIT_LITERAL_PATHSPECS」「NFD 檔名」三條紅(印「範圍裡沒改到 Python 檔」或漏掉 café.py) |
| k2 b3 g3 i3 | HIT | 同一支在修補前「只刪行的 Python 改動不說成沒改到 Python 檔」紅 |
| w5 | HIT | 同一支在修補前「.py 符號連結不算檢查了」紅(checked 1) |
| b2 | HIT | 修補前沒有分批常數、這支在修補前整支例外;改壞「raw += part 改成 raw = part」在修補前的測試照綠(席位重現 260 passed),修補後同一改壞紅(r4-mutation.txt) |
| m1 | HIT | 同上一支「超過上限的檔不取差異」在修補前例外;席位重現 100MB 的 .py 先讀進差異常駐 2.9GB |
| w3 w4 | HIT | t_finding_rules_sarif_skipped_and_fields 在修補前兩條紅(沒有 invocations、規則沒有 fullDescription 與 help) |
| m2 | HIT | t_finding_rules_try_exempt_linear 在修補前 19.6 秒(上限 6 秒) |
| w14 | HIT | t_finding_rules_report_truncated_counted 在修補前紅(stats 沒講截斷) |
| g2 | HIT | t_finding_rules_decide_log_in_repo_symlink 在修補前兩條紅(決策帳與逃逸帳都擋 repo 內的資料夾捷徑) |
| k3 w7 | HIT | t_finding_rules_json_branch_both_loads 新增的直接再讀那條在修補前紅([3, 5]) |
| i1 | HIT | t_finding_rules_token_cap 換成函式填充後,配 214c70c5 那一版(還在只解析改到的區塊)的 scripts/lumos 跑,--diff 那條紅(報出 t.py:4);修補前的填充在同一版照綠(席位重現) |
| k4 b4 i2 w12 w13 | HIT | 讀計劃〈範圍〉第 8 項與 `_fr_check_diff` 的說明字串:仍寫只解析改到的區塊、兩端可以是樹、副檔名不是 .py 不讀內容,跟程式不符 |
| s1 | HIT | 讀碼:`_fr_diff_py_paths` 自己切 NUL、判 R/C,專案已有 `_nodehome_name_status` |
| i4 | HIT | `finding-rules candidates --all` 的 path-boundary 既有覆蓋寫 kt-zip-slip,kotlin-idioms 寫它放在 rules-unwired、預設沒接 |
| i5 | HIT | `lumos anchor verify` 在 34888c5b 失敗(測試總檔在簽核後又改過) |
| w2 w6 w8 w9 w10 w11 | HIT | 照席位附的重現輸入在修補前後都成立(放行,見下) |

## 根因分組與修法

- **AP 取差異的路徑從 repo 根算、照字面比**(k1 b1 g1 w1,major):改成在 repo 根跑(`_git_toplevel`),全域帶 `--literal-pathspecs` 與 `core.precomposeunicode=false`、路徑照 git 原樣不加 `:(literal)` 前綴——寫法同回頭重讀的 `_NOTE_REREAD_FP_GIT`(那裡的註解早就記了「加前綴跟照字面併用時輸出變空」「macOS 轉 NFC 比不到 NFD」)。內容讀取與後面的步驟也在 repo 根跑。
- **AQ 分批有測試**(b2,major):一次帶幾組改成常數 `_FR_DIFF_BATCH`,測試調成 2、造 5 支檔,斷言五支都報、取差異至少三次。
- **AR 決策帳看實際落點**(g2,major):共用的逃逸帳檢查退回 r3 之前(只擋帳檔本身是捷徑);決策帳那一處另判「帳所在資料夾解開捷徑之後在不在 repo 裡」,在裡面照寫、在外面擋。
- **AS 上限測試的填充**(i1,major):填充從頂層常數換成函式定義;舊的只解析改到的區塊只會留改到的函式,挑出來的內容在上限內、會報出命中,改回去那條就紅(已用 214c70c5 那一版驗過)。
- **AT 只刪行的訊息**(k2 b3 g3 i3):範圍裡有 Python 候選檔時記下來;沒有新增行時改說「範圍裡的 Python 檔只有刪行、改名或改權限,沒有新增或改寫的行」,只有一支 Python 檔都沒改到才說「沒改到 Python 檔」。
- **AU 文件跟上程式**(k4 b4 i2 w12 w13):計劃〈範圍〉第 8 項改寫成現在的做法(剔除符號連結與大檔、從 repo 根照字面取差異、超過上限整支不檢查、沒副檔名讀第一行、只刪行的說法、SARIF 新欄位);`_fr_check_diff` 的說明字串改成「起點可以是提交或空樹,終點要是提交」。
- **AV 同一串陳述裡直接再讀一次**(k3 w7):那段沒有取值時,下一次讀取跟這次在同一個父節點的同一串陳述裡(中間沒有分支)就不往後借取值——前一次的值一定被蓋掉;不在同一串(if/else、try/except、條件覆寫)照舊取聯集。
- **AW 大檔先剔再取差異**(m1):取差異之前先問範圍右端每支候選檔的大小,超過單檔上限的列進沒檢查、不取差異。
- **AX try 豁免記結果**(m2):每個節點「在不在接得住的 try 本體裡」算一次記下來,往上走遇到記過的就停,一長串取值共用同一條父節點鏈時總共線性(16000 項 19.6 秒 → 1 秒內)。
- **AY 共用 name-status 解析**(s1):改用 `_nodehome_name_status(raw, norm=False, codes=…)`,改名掉的舊路徑照狀態字母 R 跟著新路徑走。
- **AZ SARIF**(w3 w4):沒檢查的檔寫進 `invocations[0].toolExecutionNotifications`(level warning),`executionSuccessful` 照實寫 true;規則補 `fullDescription` 與 `help`。`partialFingerprints` 不填,GitHub 的 upload-sarif 會自己補(文件原話),計劃照寫。
- **BA 符號連結與子模組**(w5):取差異前用既有 `_ls_tree_items` 看範圍右端的檔案模式,120000、160000 列進沒檢查、不讀內容。
- **BB 截斷的席報告**(w14):`stats` 數有幾份席報告超過 2MB、只讀了前面,有就印一行。
- **BC Kotlin 那條既有覆蓋**(i4):候選清單寫明 kt-zip-slip 放在 rules-unwired、預設沒接、要專案自己接。
- **BD 防竄改基準線**(i5):測試總檔這輪又改,推送前照流程重簽(代簽,引主人原話)。

### 放行(原報 minor,逐條來源指回原報;理由也寫進計劃〈天花板〉)

- w2 引用區塊裡的圍欄範例被當成標記:要照 CommonMark 在引用容器內另算圍欄,是另一套判讀;卷證裡沒有這種寫法,誤算只多一條候選計數、只報不擋。寫進計劃天花板。
- w6 只用 CR 換行的檔:git 只認 LF,行號跟 Python 對不上;這種檔極少見,給路徑模式照報。寫進天花板。
- w8 try 豁免清單:清單照計劃定義(接 Exception、TypeError、AttributeError、KeyError 或光禿 except 就不報),比對實際會丟哪種例外要型別推論,超出語法層的規則。寫進天花板。
- w9 原始 API 只抓直接呼叫:當函式傳出去要追值,超出語法層;計劃定義就是呼叫。寫進天花板。
- w10 `or {}`、海象、別名:同樣要資料流;規則寧可漏報也不加推論。寫進天花板。
- w11 其他 Markdown 寫法:慣例只認段落開頭的 `機檢:`(手冊範例同),其他寫法不算是規格不是漏;寫進天花板。

## 歸因(修補因果)

- 修補造成(帶進 --regression-set):k1 b1 g1 w1(r3 的 AJ 組新加「只取 Python 檔」那步,路徑加了 `:(literal)`;席位兩版實跑,修補前照報)、k2 b3 g3 i3(r3 的 AM 組新加的說明句)、k3 w7(r3 的 AE 組「那段空就往後借」)、g2(r3 的 AL 組改了共用檢查;席位兩版實跑)、i1(r3 的 AF 組新加的斷言與翻紅宣稱)、k4 b4 i2 w12 w13(r3 改了程式、文件沒跟上)、s1(r3 新加的函式)、w2(r3 的 AH 組讓正規式跳過 `>`,修補前同一輸入不算;放行)。
- 席位寫「未判定」的 b2、w4 由編排者判定:b2 的分批是 r3 才新加的路,修補前不存在,算修補造成;w4 的 SARIF 欄位從 r1 起就是這樣,算原有漏查。
- 原有漏查:m1(修補前同一大檔更糟,6.46GB)、m2(修補前 22.19 秒)、w3 w5 w6 w8 w9 w10 w11 w14 i4 i5(兩版行為相同,席位實跑或讀碼佐證)。

## 機檢標記

- 機檢:git-range 正確性-sonnet56#F1,邊界-sonnet56#F1,通才-sonnet56#F1,世界-sonnet56#F1
- 機檢:test-gap 邊界-sonnet56#F2,整合-sonnet56#F1
- 機檢:path-boundary 通才-sonnet56#F2
- 機檢:msg-misleading 正確性-sonnet56#F2,邊界-sonnet56#F3,通才-sonnet56#F3,整合-sonnet56#F3,世界-sonnet56#F5
- 機檢:perf 資源-sonnet56#F1,資源-sonnet56#F2
- 機檢:dup-impl 架構對齊-sonnet56#F1

(git-range、msg-misleading、perf 在類別表是「要判斷」;這裡標它們是因為各自寫成了會紅的測試。)

## 先查世界

- PRIOR-ART:AP 組查 git 的路徑規格在子資料夾怎麼解讀。git 詞彙表寫路徑規格預設相對目前資料夾、`top` 魔術字才從工作樹根比,而 `--literal-pathspecs`(等同環境變數 GIT_LITERAL_PATHSPECS=1)會關掉所有魔術字(https://git-scm.com/docs/gitglossary#Documentation/gitglossary.txt-aiddefpathspecapathspec 、https://git-scm.com/docs/git#Documentation/git.txt---literal-pathspecs)。所以 `:(top,literal)` 在環境開了照字面時一樣失效。採用:在 repo 根跑、全域帶 `--literal-pathspecs`、路徑不加前綴,跟本檔回頭重讀 `_NOTE_REREAD_FP_GIT` 同一套(那裡另記了 macOS `core.precomposeunicode` 的坑)。排除:`:(top,literal)`(照字面環境下失效)。
- 方向:對 — AP 組(r3 的 AJ 組「只取 Python 檔」)連兩輪出現、這輪有 major;「只拿 Python 檔的路徑去取差異」這個形狀不用換,錯在路徑的解讀基準,上面兩個 git 文件與本檔既有做法都指向「在根跑、照字面、不加前綴」。
- PRIOR-ART:AR 組查「寫檔前怎麼確認落點不在外面」。CWE-59 的緩解是先把路徑解開(含捷徑)成實際位置、再確認在允許的根底下(https://cwe.mitre.org/data/definitions/59.html);OWASP 路徑穿越也建議比對正規化後的實際路徑(https://owasp.org/www-community/attacks/Path_Traversal);Python 的 `Path.resolve()` 解開捷徑、`is_relative_to` 判在不在底下(https://docs.python.org/3/library/pathlib.html)。採用:決策帳那一處判解開後的落點在不在 repo 裡。排除:「資料夾是捷徑就擋」(擋掉 docs 指向 repo 內的正常用法)。
- 方向:要換 — AR 組(r3 的 AL 組)連兩輪出現、這輪有 major;從「看名字是不是捷徑」換成「看解開之後的實際落點」,上面三個來源都是這個形狀。無人值守下由編排者代裁(見〈代裁〉)。
- PRIOR-ART:AS 組沿用 r3 的方向(超過上限整支略過,semgrep `--max-target-bytes`、SonarQube `sonar.filesize.limit`),這輪只修測試的填充;沒另上網查。
- 方向:對 — AS 組(r3 的 AF 組)連三輪出現、這輪的 major 是測試擋不住改回舊做法,不是方向錯;方向依據同 r3 的兩個來源(https://semgrep.dev/docs/cli-reference 、https://docs.sonarsource.com/sonarqube-server/9.9/analyzing-source-code/analysis-parameters)。
- PRIOR-ART:AV 組查到達定義在直線程式的行為:中間的重新指派會終止前一個定義,只有分支匯合處才取聯集(https://en.wikipedia.org/wiki/Reaching_definition 、https://groups.seas.harvard.edu/courses/cs252/2015fa/lectures/Lec02-Dataflow.pdf)。採用:同一串陳述裡的下一次讀取殺掉前一次。
- PRIOR-ART:AZ 組查 SARIF 怎麼回報「沒檢查」:`invocations` 的 `toolExecutionNotifications` 帶 level 的通知、`executionSuccessful` 表示工具有沒有跑成(https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html 、https://gitlab.com/gitlab-org/security-products/analyzers/report/-/merge_requests/52);GitHub 文件列 `fullDescription`、`help` 與 `partialFingerprints`,後者沒填時 upload-sarif 會補(https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning)。採用前兩者,指紋交給上傳端。
- PRIOR-ART:AT、AU、AW、AX、AY、BA、BB、BC、BD 組是補訊息、文件、改用既有共用函式、記結果與照流程重簽,沒另上網查。

## 代裁(無人值守,主人 2026-12-22 交代「要人選的照建議裁並記理由;同一審查迴圈超過三輪先上網找業界最佳解」)

- 換方向:AR 組照上面的世界查證,由「帳所在資料夾是捷徑就擋」換成「解開之後的實際落點要在 repo 裡」,而且只在決策帳那一處判,共用的逃逸帳檢查退回原樣。待複核。
- 放行 6 條原報 minor(w2 w6 w8 w9 w10 w11):都是語法層規則的已知天花板或不支援的寫法,改要型別或資料流推論,寫進計劃〈天花板〉。待複核。
- 這輪仍有 major,全部折入之後是否再開第五輪:照第四輪的做法再派全新席審這次的修補,另記一次人裁。待複核。
