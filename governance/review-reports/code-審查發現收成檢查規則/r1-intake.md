# r1 收貨紀錄

- 派七席,一律 Sonnet 5.6(主人 2026-12-22 原話「subagent統一使用sonnet 5.6」):正確性、邊界、整合、資源(工具鏈本 repo 的資源鏡頭)、通才(八角度)、架構對齊、資安。高風險級,外家條件席不派(單家族視角下未發現)。
- 派法:Agent 工具的 model 選項沒有 5.6,改由外層子代理用命令列 `claude -p --model claude-sonnet-5-6` 派真正的審查席;外層在報告前加了一行轉交說明,存卷證時去掉那一行,報告本文一字未動。資源席第一次被外層放到背景、沒交回,外層指令改成前景後重派,卷證是重派那份。
- 派工鏡頭的掛鉤在機器高負載下必逾時(「這次新增的殘留」那段逾時時不寫快取),改由編排者手跑 `dispatch-lens` 把全文貼進派工詞。架構對齊席的派工詞漏貼 `LUMOS-EVIDENCE:` 那一行,該席回報沒拿到證據包路徑;它審的是同一份快照,發現照收。
- 七份報告都過 `report-normalize`、`quote-check`(全部錨定)、`seat-check`;38 條發現,major 17、minor 21,沒有 blocker。
- 處置:38 條全折,沒有放行、沒有駁回。
- preflight:這是代碼審,不適用設計審的首輪前掃。

## 編號對照(帳上編號 = 席位字母 + 報告編號)

| 帳上 | 席 | 報告 | 等級 | 一句 | 根因組 |
|---|---|---|---|---|---|
| k1 | 正確性-sonnet56 | F1 | major | 檔名含空白時 --diff 整支漏掉 | A |
| k2 | 正確性-sonnet56 | F2 | major | diff.noprefix 時 --diff 永遠沒命中 | A |
| k3 | 正確性-sonnet56 | F3 | major | 分類正規式沒有詞界 | B |
| k4 | 正確性-sonnet56 | F4 | major | 門檻改成條數測試照綠 | C |
| k5 | 正確性-sonnet56 | F5 | minor | --diff 空字串或什麼都不給印沒命中 | D |
| k6 | 正確性-sonnet56 | F6 | minor | 前綴變數分兩步補分隔符誤報 | E |
| b1 | 邊界-sonnet56 | F1 | major | 空白或引號檔名整支不見 | A |
| b2 | 邊界-sonnet56 | F2 | major | diff.noprefix 一支都沒看 | A |
| b3 | 邊界-sonnet56 | F3 | major | 命令列接線與 --sarif 沒測試 | C |
| b4 | 邊界-sonnet56 | F4 | minor | --sarif . 噴 traceback | H |
| b5 | 邊界-sonnet56 | F5 | minor | 沒給目標印沒命中 | D |
| b6 | 邊界-sonnet56 | F6 | minor | 抽不到的標題寫法沒提示 | G |
| b7 | 邊界-sonnet56 | F7 | minor | 大檔慢、某些寫法平方級 | F |
| i1 | 整合-sonnet56 | F1 | major | 設計審標記說會進候選、實際不會 | K |
| i2 | 整合-sonnet56 | F2 | major | 不帶路徑也不帶 --diff 回報沒命中 | D |
| i3 | 整合-sonnet56 | F3 | minor | 計劃說 stats 印整張類別表 | K |
| i4 | 整合-sonnet56 | F4 | minor | 插入 fr/ 例外後連結指錯 | K |
| i5 | 整合-sonnet56 | F5 | minor | 驗證紀錄數字對不上 | K |
| m1 | 資源-sonnet56 | F1 | major | 空白檔名沒檢查還回報沒命中 | A |
| m2 | 資源-sonnet56 | F2 | minor | 非 Python 大檔整份讀進記憶體 | F |
| m3 | 資源-sonnet56 | F3 | minor | 同作用域二次方掃描 | F |
| m4 | 資源-sonnet56 | F4 | minor | 改到測試總檔吃約 2.7GB | F |
| g1 | 通才-sonnet56 | F1 | major | --diff 漏掉改到的檔 | A |
| g2 | 通才-sonnet56 | F2 | major | 類別正規式沒詞界 | B |
| g3 | 通才-sonnet56 | F3 | minor | 沒給目標回報乾淨 | D |
| g4 | 通才-sonnet56 | F4 | minor | 只看第一個指派 | E |
| g5 | 通才-sonnet56 | F5 | minor | 一半以上宣告沒抽成發現、stats 沒講 | G |
| g6 | 通才-sonnet56 | F6 | minor | SARIF uri 沒編碼 | H |
| g7 | 通才-sonnet56 | F7 | minor | 行內程式碼裡的範例也收成標記 | J |
| s1 | 架構對齊-sonnet56 | F1 | major | 取差異少 --no-textconv | A |
| s2 | 架構對齊-sonnet56 | F2 | minor | 另寫 git 包裝 _fr_git | L |
| s3 | 架構對齊-sonnet56 | F3 | minor | shebang 判斷又寫一份 | L |
| s4 | 架構對齊-sonnet56 | F4 | minor | 自寫中位數 | L |
| s5 | 架構對齊-sonnet56 | F5 | minor | 範圍右端自己拆 | L |
| s6 | 架構對齊-sonnet56 | F6 | minor | 修補紀錄自己讀 | L |
| x1 | 資安-sonnet56 | F1 | major | 沒帶 --no-textconv 會執行外部指令 | A |
| x2 | 資安-sonnet56 | F2 | minor | 空白檔名或 noprefix 整支漏掉 | A |
| x3 | 資安-sonnet56 | F3 | minor | 外來自由文字原樣印出 | I |

## 重現表(修補前那一版 = 提交 25a9945b65f27a5f8efc3cc3508c754dafcb1d7d 的 scripts/lumos,配新測試檔)

命令一律 `python3.14 scripts/test_lumos.py -k <測試>`,在只放修補前 scripts/lumos 與新測試檔的臨時目錄跑。

| 帳上 | 重現 | 怎麼重現 |
|---|---|---|
| k1 b1 m1 g1 x2 | HIT | t_finding_rules_check_diff_git_quirks 在修補前紅:檔名 `a b.py` 改到的行沒報 |
| k2 b2 x2 | HIT | 同一支:設 diff.noprefix=true 後沒報 |
| s1 x1 | HIT | 同一支:屬性檔 `*.py diff=x` 加 diff.x.textconv 建記號檔,修補前記號檔被建出來 |
| k3 g2 | HIT | t_finding_rules_classes 在修補前紅(Traceback 算進 lock-race、CSharp 算進 ledger-binding) |
| k4 | HIT | t_finding_rules_candidates_count_loops 在修補前綠(舊行為本來就對,這支是補缺口);另把門檻改成數條數,這支紅——證明席位說的「改壞照綠」成立、現在會抓 |
| b3 | HIT | t_finding_rules_cli_wiring 在修補前紅 4 條(SARIF 空白檔名、--sarif .、沒目標、--diff 空字串) |
| k5 b5 i2 g3 | HIT | 同一支:沒目標、--diff 空字串在修補前 rc 0 印沒命中 |
| b4 | HIT | 同一支:--sarif . 修補前丟 ValueError、噴 traceback |
| g6 | HIT | 同一支:SARIF 的 uri 帶空白沒編碼 |
| k6 g4 | HIT | t_finding_rules_path_prefix_assignments 在修補前紅 4 條(兩步補分隔符、+=、標註指派、使用點之後的指派) |
| b7 m3 | HIT | t_finding_rules_check_large_source 在修補前 175.5 秒(上限 20 秒)紅 |
| m2 | HIT | 讀碼確認:修補前 `_fr_check_diff` 對每支改到的檔先 git show 整份、讀完才判副檔名;修補後別副檔名不讀、先 cat-file -s 查大小 |
| m4 | HIT | 席位附的實測命令重跑:測試總檔約 16.3MB;上限改 10MB 後這支列進「沒檢查」,不再整支解析 |
| b6 g5 | HIT | `lumos finding-rules stats` 修補後印「另有 14243 行等級宣告沒掛在編號標題底下」;新測試 t_finding_rules_missed_and_inline_code_tags 拿掉累加會紅 |
| g7 | HIT | 同一支:反引號裡的 `機檢:` 範例,修補前被算成對不到的標記 |
| x3 | HIT | t_finding_rules_output_sanitized 在修補前紅 3 條(標題帶控制碼原樣印出) |
| i1 | HIT | 讀碼:`_fr_build_cands` 只吃代碼審迴圈;三份設計審文件寫「會進規則候選」 |
| i3 | HIT | 讀碼:stats 只印前 20 類,整張表要 --classes |
| i4 | HIT | 讀筆記:句子順序讓「規則與判法在 test-guard」落在 fr/ 後面 |
| i5 | HIT | 實跑 check scripts/lumos 得 72(34、35、3);-k finding_rules 當時 148 條 |
| s2 s3 s4 s5 s6 | HIT | 讀碼:專案已有 `_lens_git`、`_shebang_line_is_python`、`statistics.median`、`_diff_range_ends`、`_fix_load_record` |

## 根因分組與修法

- **A 取差異與 git 呼叫**(k1 k2 b1 b2 m1 g1 s1 x1 x2):改走筆記閘共用的 `_ns_diff`(帶 --no-ext-diff --no-textconv、固定 a/ b/ 前綴)與 `_notelines_parse_hunks`(去檔名尾端 TAB、被 git 加引號的給 None,計數列進「沒檢查」);讀檔改 `_lens_git`。
- **B 分類詞界**(k3 g2):新 `_fr_bound`,頂層選項是英文字母開頭的前面不准接英文字母、結尾的後面只准接 s／es 再不接字母;類別表版本升 fr-tax-2。
- **C 測試缺口**(k4 b3):補命令列接線、SARIF、門檻數迴圈的測試。
- **D 沒給目標**(k5 b5 i2 g3):沒給範圍也沒給路徑、--diff 空字串、兩者同給都 rc 2,不印「沒命中」。
- **E 指派**(k6 g4):同作用域取使用點前最後一次指派、外層取最後一次;+= 與標註指派也收;`pre += os.sep` 加上去那段整段是分隔符名字也算補了。
- **F 效能與記憶體**(b7 m2 m3 m4):每作用域建一次索引(指派、isinstance、讀取),不再每個使用點重掃;別副檔名不讀;先問大小;單檔上限 20MB 改 10MB(解析吃的記憶體約檔案大小 170 倍)。
- **G 抽取覆蓋**(b6 g5):stats 印沒抽到的宣告行數、JSON 加 missed_decls。
- **H SARIF**(b4 g6):uri 百分比編碼;寫檔接 OSError 與 ValueError,寫不進列進警告、命中照印。
- **I 輸出消毒**(x3):文字輸出一律 `_fr_out`(整行 `_kill_esc(hidden=True, wide=True)`),JSON 一律 `_json_text_escaped`。
- **J 標記抽取**(g7):比對前去掉反引號包住的行內程式碼。
- **K 文件**(i1 i3 i4 i5):設計審三份文件改成「只算進 stats、候選只看代碼審」;計劃第 5 項改寫 stats 印什麼;pitfalls-lint-adapter 那句調順序;驗證紀錄數字改 72、148,補一段 r1 重驗。
- **L 第二種做法**(s2–s6):刪 `_fr_git`、shebang、中位數、範圍拆解、修補紀錄讀法,全改用既有函式。
- 範圍外既有缺口:全檔其他取內容的差異呼叫也沒全帶 --no-textconv,開 [[Issues/取內容的差異呼叫沒全帶不執行textconv]] 記下(附實跑重現與 REVISIT),這次不修。

## 機檢標記

- 機檢:shell-quote 正確性-sonnet56#F1,邊界-sonnet56#F1,資源-sonnet56#F1,通才-sonnet56#F1,資安-sonnet56#F2
- 機檢:git-range 正確性-sonnet56#F2,邊界-sonnet56#F2,架構對齊-sonnet56#F1,資安-sonnet56#F1
- 機檢:test-gap 正確性-sonnet56#F4,邊界-sonnet56#F3
- 機檢:exit-code 正確性-sonnet56#F5,邊界-sonnet56#F5,整合-sonnet56#F2,通才-sonnet56#F3
- 機檢:path-boundary 正確性-sonnet56#F6,通才-sonnet56#F4
- 機檢:crash-uncaught 邊界-sonnet56#F4
- 機檢:dup-impl 架構對齊-sonnet56#F2,架構對齊-sonnet56#F3,架構對齊-sonnet56#F4,架構對齊-sonnet56#F5,架構對齊-sonnet56#F6
- 機檢:control-char 資安-sonnet56#F3
- 機檢:substring-match 正確性-sonnet56#F3,通才-sonnet56#F2

(git-range 在類別表是「要判斷」,這裡標它是因為 --no-textconv 與 noprefix 都能寫成「取差異一律走 _ns_diff」的機械規則;寫錯類別 id 的標記 stats 會逐筆列出。)

## 先查世界

- PRIOR-ART:A 組查 git 對不信任 repo 的安全邊界。git 官方文件把 textconv、外部比對程式列為會執行設定指令的路徑(https://man7.org/linux/man-pages/man7/gitsecurityboundary.7.html),維護者 Jeff King 的郵件也講取差異要自己關掉(https://public-inbox.org/git/Y1RY38RULkqd9pBN@coredump.intra.peff.net/)。採用:取差異帶 --no-textconv,而且改用專案既有的 `_ns_diff`,不再自己列旗標。
- PRIOR-ART:B 組查關鍵字比對遇到中英混排的詞界。MDN 定義 \b 只看 ASCII 字元類(https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Regular_expressions/Word_boundary_assertion),Discourse 監看字詞因此對中日韓字改用前後看字母的寫法(https://meta.discourse.org/t/hope-watched-words-adds-support-for-non-english-characters/396109)。採用:只在英文字母那一側設邊界,中文旁照中。排除:直接用 \b(中英相鄰時會判錯)。
- PRIOR-ART:E 組查「這個名字在使用點是哪一次指派」。教科書做法是到達定義分析(https://en.wikipedia.org/wiki/Reaching_definition),Python 靜態分析工具 PyT 與 DENE(https://kui-liu.github.io/papers/2024-wang-detecting.pdf)都走這條。採用簡化版:同作用域取使用點前最後一次、不分分支;這條只報不擋,分支裡的漏判可接受。排除:完整資料流分析(要建控制流程圖,超出只報不擋的需要)。
- PRIOR-ART:H 組查 SARIF 的 uri 欄。官方綱要定成 uri-reference(https://www.schemastore.org/sarif-2.1.0.json),勘誤建議相對路徑用不帶開頭斜線的形式(https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/sarif-v2.1.0-errata01.html);GitHub 程式碼掃描把相對路徑當成相對 repo 根(https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support)。採用:相對路徑整段百分比編碼。
- PRIOR-ART:I 組查外來文字印進輸出的消毒。OWASP 與 CWE-117 要求寫出前把換行與控制字元中和、集中在寫出那一層處理(https://owasp.org/www-community/vulnerabilities/CRLF_Injection、https://cwe.mitre.org/data/definitions/117.html、https://best.openssf.org/Secure-Coding-Guide-for-Python/06_logging/pyscg-0022/)。採用:專案既有的 `_kill_esc` 與 `_json_text_escaped`,在 print 那一刻整行過,不逐欄位補。
- PRIOR-ART:D 組查檢查工具沒給檔案時怎麼辦。ruff 現在沒給路徑時預設檢查目前資料夾(https://docs.astral.sh/ruff/linter/)。不採「預設檢查目前資料夾」:這條用在派審前,沒給目標多半是 shell 變數沒展開,掃整個 repo 會印幾十條存量、看起來像這次改動的命中;改成 rc 2 擋下講清楚。
- PRIOR-ART:F 組沒另外上網查:Python 官方文件已寫明 ast 解析大或深的輸入會吃記憶體、可能讓直譯器當掉(https://docs.python.org/3/library/ast.html),上限照實測(約 170 倍)定。
- PRIOR-ART:C、G、J、K、L 組不是新做法:C 是補測試;G 是把漏掉的量印出來;J 照 CommonMark 行內程式碼的定義(https://spec.commonmark.org/0.31.2/#code-spans)只去掉成對反引號;K 是文件;L 是改用專案既有函式。沒另上網查。
- 方向:這是第一輪,沒有連兩輪出現的組,不用判方向。

## 修補後自己改壞一遍

修補動到的判斷逐條在複本上改壞(24 種),跑對應測試;結果與存活處理見 r1-mutation.txt。
