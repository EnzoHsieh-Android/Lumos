# r2 收貨紀錄

- 派七席,一律 Sonnet 5.6(主人 2026-12-22 原話「subagent統一使用sonnet 5.6」):正確性、邊界、整合、資源、通才(八角度)、架構對齊、資安。高風險級,外家條件席不派(單家族視角下未發現)。
- 審的是修補後的固定提交 800b65d5355f9acf9bf17c45de087521eb3faa56;修補鏡頭照共用範本 §3.1 附 r2-repair.patch(修補前 25a9945b65f27a5f8efc3cc3508c754dafcb1d7d → 修補後 800b65d5…)與 r2-repair-binding.json,每席每條寫「歸因」。
- 派法同 r1:外層子代理用命令列 `claude -p --model claude-sonnet-5-6` 派真正的審查席,外層在報告前加的一行轉交說明存卷證時去掉。架構對齊席那份交回時每行多了兩格縮排(外層轉交造成,報告本身是頂格寫的),存檔時整份去掉這兩格;其他字一字未動。
- 派工鏡頭由編排者手跑 `dispatch-lens` 貼進派工詞(掛鉤在高負載下逾時,同 r1)。
- 七份報告都過 `report-normalize`、`quote-check`(全部錨定)、`seat-check`;39 條發現,major 10、minor 29,沒有 blocker。
- 處置:39 條全折,沒有放行、沒有駁回。

## 編號對照(帳上編號 = 席位字母 + 報告編號)

| 帳上 | 席 | 報告 | 等級 | 一句 | 根因組 | 歸因(編排者判) |
|---|---|---|---|---|---|---|
| k1 | 正確性-sonnet56 | F1 | major | --diff 起點是空樹被擋 | Q | 修復回歸 |
| k2 | 正確性-sonnet56 | F2 | major | 反引號包住的標記被丟 | P | 修復回歸 |
| k3 | 正確性-sonnet56 | F3 | minor | 類別表換行印成 \u000a | R | 修復回歸 |
| k4 | 正確性-sonnet56 | F4 | minor | 同名反覆指派仍平方 | S | 原有漏查 |
| k5 | 正確性-sonnet56 | F5 | minor | 沒抽到把段內第二行也算進去 | W | 修復回歸 |
| b1 | 邊界-sonnet56 | F1 | major | 10MB 上限讓測試總檔永遠不檢查 | T | 修復回歸 |
| b2 | 邊界-sonnet56 | F2 | major | 反引號包住的席位編號被丟 | P | 修復回歸 |
| b3 | 邊界-sonnet56 | F3 | major | 同名重複仍二次方 | S | 原有漏查 |
| b4 | 邊界-sonnet56 | F4 | minor | 空樹起點被擋 | Q | 修復回歸 |
| b5 | 邊界-sonnet56 | F5 | minor | 類別表換行印成 \u000a | R | 修復回歸 |
| b6 | 邊界-sonnet56 | F6 | minor | 二進位 .py 不檢查也不列 | U | 原有漏查 |
| b7 | 邊界-sonnet56 | F7 | minor | 帶 BOM 的檔報語法錯 | V | 原有漏查 |
| i1 | 整合-sonnet56 | F1 | major | 反引號包住的標記被丟 | P | 修復回歸 |
| i2 | 整合-sonnet56 | F2 | major | 標題與標記的消毒沒測試 | Y | 不是回歸(修補新增的防護缺測試) |
| i3 | 整合-sonnet56 | F3 | minor | 指令速查寫 rc 恆 0 | AD | 原有漏查 |
| i4 | 整合-sonnet56 | F4 | minor | 計劃 1,293/508 與表對不上 | AD | 修復回歸(文件) |
| i5 | 整合-sonnet56 | F5 | minor | C# 說形狀不對會丟例外、null 不會 | AD | 原有漏查 |
| i6 | 整合-sonnet56 | F6 | minor | 計劃指到不存在的小節 | AD | 原有漏查 |
| i7 | 整合-sonnet56 | F7 | minor | 指令總目錄沒列 finding-rules | AD | 原有漏查 |
| i8 | 整合-sonnet56 | F8 | minor | 新測試標的條款號不對 | AD | 修復回歸(r1 新增的測試) |
| i9 | 整合-sonnet56 | F9 | minor | 踩坑綁的測試碰不到審查帳 | AD | 原有漏查(25a9945b 已綁同一支) |
| i10 | 整合-sonnet56 | F10 | minor | 拒絕不可機械類別後 --all 看不到 | AD | 原有漏查(25a9945b 同一行判斷已在) |
| m1 | 資源-sonnet56 | F1 | major | 同名 json.loads 二次方 | S | 原有漏查 |
| m2 | 資源-sonnet56 | F2 | minor | 同名重複時 startswith 那條變慢 | S | 修復回歸 |
| m3 | 資源-sonnet56 | F3 | minor | 10MB 擋不住密集檔的記憶體 | T | 原有漏查(修前 20MB 更寬) |
| m4 | 資源-sonnet56 | F4 | minor | 測試總檔永遠不檢查 | T | 修復回歸 |
| m5 | 資源-sonnet56 | F5 | minor | 空樹起點被擋 | Q | 修復回歸 |
| g1 | 通才-sonnet56 | F1 | major | 反引號包住的標記被丟 | P | 修復回歸 |
| g2 | 通才-sonnet56 | F2 | minor | 同名重複指派仍平方 | S | 修復回歸(startswith 那條) |
| g3 | 通才-sonnet56 | F3 | minor | 類別表換行印成 \u000a | R | 修復回歸 |
| g4 | 通才-sonnet56 | F4 | minor | 空樹起點被擋 | Q | 修復回歸 |
| g5 | 通才-sonnet56 | F5 | minor | regexp、surrogateescape 不再被分類 | X | 修復回歸 |
| g6 | 通才-sonnet56 | F6 | minor | 測試總檔永遠不檢查 | T | 修復回歸 |
| s1 | 架構對齊-sonnet56 | F1 | major | 讀檔沒走共用批次讀取 | AA | 修復回歸 |
| s2 | 架構對齊-sonnet56 | F2 | minor | Python 檔判斷寫了第二份 | AB | 原有漏查 |
| s3 | 架構對齊-sonnet56 | F3 | minor | 標題說用 ast.walk | AC | 原有漏查 |
| s4 | 架構對齊-sonnet56 | F4 | minor | 擋下訊息外來路徑沒消毒 | Y | 原有漏查 |
| x1 | 資安-sonnet56 | F1 | minor | 讀不到的路徑訊息沒消毒 | Y | 原有漏查 |
| x2 | 資安-sonnet56 | F2 | minor | 決策帳跟著符號連結寫到 repo 外 | Z | 原有漏查 |

歸因的判法:各席已附修補前後對照的照它判;席位寫「未判定」的六條(i2、i8、i9、i10、k5、m3)由編排者自己查:i9、i10 在 25a9945b 的檔裡同一行已在(`git show 25a9945b:…` 查得到),判原有漏查;i8 的測試是 r1 修補新增的、k5 的計數是 r1 新增的,判修復回歸;m3 修前上限 20MB、照樣擋不住密集檔,判原有漏查;i2 是 r1 新增的消毒本身運作正常、只是沒測試守著,不是行為回歸。修復回歸 21 條、原有漏查與非回歸 18 條,沒有未判定。

## 重現表(修補前那一版 = 提交 800b65d5355f9acf9bf17c45de087521eb3faa56 的 scripts/lumos,配新測試檔)

命令一律 `python3.14 scripts/test_lumos.py -k <測試>`,在只放修補前 scripts/lumos 與新測試檔的臨時目錄跑(輸出摘錄在 r2-repro.txt)。

| 帳上 | 重現 | 怎麼重現 |
|---|---|---|
| k1 b4 m5 g4 | HIT | t_finding_rules_diff_from_empty_tree 在修補前 rc 2「git 認不得範圍 '4b825dc…'」 |
| k2 b2 i1 g1 | HIT | t_finding_rules_tag_at_line_start 在修補前「行首整行包反引號的標記照算」紅 |
| k3 b5 g3 | HIT | t_finding_rules_text_layout_and_sanitize 在修補前「類別表的既有覆蓋自成一行」紅 |
| k4 b3 m1 | HIT | t_finding_rules_dup_assign_linear 在修補前 8000 組 76.8 秒(門檻 10 秒) |
| m2 g2 | HIT | 同一支的路徑前綴那半:修補前 8000 組 16.4 秒 |
| k5 | HIT | t_finding_rules_binary_bom_missed 在修補前「沒抽到只算發現段外的宣告」紅(得 2) |
| b1 m4 g6 | HIT | 修補前對 scripts/test_lumos.py 跑 check 印「超過 10MB」;t_finding_rules_token_cap 在修補前沒有上限常數、整支例外 |
| m3 | HIT | 同上:修補前只看位元組數,token_cap 那支在修補前例外 |
| b6 | HIT | t_finding_rules_binary_bom_missed 在修補前「二進位的 .py 列進沒檢查」紅 |
| b7 | HIT | 同一支兩條 BOM 在修補前紅(報「語法錯誤(第 1 行)」) |
| g5 | HIT | t_finding_rules_classes 在修補前「--get-regexp」「surrogateescape」兩條紅 |
| x1 s4 | HIT | t_finding_rules_text_layout_and_sanitize 在修補前「擋下訊息(stderr)裡的路徑不原樣印 ESC」紅 |
| x2 | HIT | t_finding_rules_decide_guard_and_all 在修補前「決策帳是符號連結」兩條紅(寫進連結指的檔) |
| i10 | HIT | 同一支在修補前「拒絕不可機械、沒出現過的類別,--all 照列」紅 |
| s1 | HIT | t_finding_rules_check_diff_reads_only_needed 在修補前「要讀的檔一次批次讀完」紅(逐檔 git show) |
| i2 | HIT | 修補前的測試檔搜不到任何斷言看標題或標記的 ESC;新補的兩條在修補前是綠的(消毒本身在 r1 已做好),用改壞驗證它們守得住(r2-mutation.txt「消毒:stdout 不消毒」) |
| s2 | HIT | 修補前 scripts/lumos 有 `_fr_is_python`,與既有 `_drift_probe_is_py` 判同一件事 |
| s3 | HIT | 修補前段落標題寫「只用 ast.walk」,實作是自己排佇列 |
| i3 i4 i5 i6 i7 i8 i9 | HIT | 照各席引句 grep 修補前的文件,句子都在(i4 加總表格得 1,363/551 對內文 1,293/508) |

## 根因分組與修法

- **P 標記抽取**(k2 b2 i1 g1):標記改成要在行首(可帶 `-`、`*`、`+` 或 `1.` 清單記號),整行或類別、出處各自包反引號都照算(反引號只是格式,拿掉再比);句子中間引述的寫法不算。r1 的修法是「去掉反引號裡的內容」,把整行包住的真標記一起丟了。
- **Q 範圍兩端**(k1 b4 m5 g4):兩端改用 `rev-parse --verify --quiet <端>^{tree}` 驗,提交與樹都收(空樹 `4b825dc…` 是看整個分支的慣用起點);以 `-` 開頭的端點照擋。
- **R 一次印一行**(k3 b5 g3):`_fr_out`/`_fr_err` 規定一次只印一行、整串過 `_kill_esc`(外來換行一律跳脫);類別表的「既有覆蓋」改成另一次呼叫。
- **S 同名重複指派**(k4 b3 m1 m2 g2):作用域索引裡每個名字的指派與讀取照位置排好;到達定義用二分搜尋;JSON 那條每次 json 指派只看到同名下一次 json 指派為止的讀取(中間改設成別的值不算停點,`except` 裡 `cfg = {}` 之後的取值照報),用索引走訪、不切片。兩條都從平方變成近線性。第一版停在任何同名指派,自檢 scripts/lumos 少報 3 處真命中,已改並補測試(r2-mutation.txt 追加段)。
- **T 上限**(b1 m3 m4 g6):位元組上限放寬到 32MB(只擋讀檔與斷詞),記憶體改用語法單元數卡(150 萬個,解析加索引約每個 1KB);超過時 `--diff` 只解析碰到改到的行的頂層陳述(裝飾器、`else`/`except`/`finally` 子句併進同一段,頂層 import 與常數指派留著供名字解析,其他行換空行保留行號),挑出來的仍超過才不檢查;給路徑時超過就列進「沒檢查」並寫語法單元數。實測:測試總檔 282 萬個語法單元,`--diff` 改到三處時 1.7 秒、605MB 解析完。
- **U 二進位**(b6):差異裡 `Binary files … and b/<路徑> differ` 的 Python 檔列進「沒檢查」。
- **V BOM**(b7):讀出的位元組用 `utf-8-sig` 解碼(路徑與 `--diff` 共用 `_fr_decode`)。
- **W 沒抽到**(k5):掛在編號標題底下、到下一個同級或更高級標題為止的宣告都算抽到(含佐證小節);下一個同級標題用單調堆疊一次算完,不平方。
- **X 詞界**(g5):英文詞後面的詞界只加在 4 個字母以內的短詞(sha、race、bom 這種才會被長詞開頭誤中);長詞後面接字母是同一個詞的變形(regexp、surrogateescape),照算。
- **Y 消毒與它的測試**(i2 s4 x1):stderr 也走 `_fr_err`(整行 `_kill_esc`);補測試守住候選出處的標題、對不到的標記、擋下訊息裡的路徑三處。
- **Z 決策帳連結**(x2):寫帳前呼叫既有 `_escape_log_guard`(加 `label` 參數,訊息寫「決策帳」;訊息裡的路徑也過 `_kill_esc`)。
- **AA 批次讀取**(s1):改用既有 `_nodehome_cat_sizes` 與 `_nodehome_cat_blobs_capped`,一批檔一個行程問大小、一個行程讀內容。
- **AB Python 檔判斷**(s2):刪 `_fr_is_python`、`_fr_has_other_ext`;路徑模式用既有 `_drift_probe_is_py`,`--diff` 先用 `_nodehome_code_kind` 的副檔名判斷決定要不要讀、讀了再用 `_drift_probe_is_py`。
- **AC 標題**(s3):段落標題改成「自己用佇列走廣度優先,跟 ast.walk 同形」。
- **AD 文件**(i3–i10):指令速查改寫 rc 的說法;計劃 1,293/508 改成重算後的 1,388/560 並更新整張表;C# 那句補「內容是 null 時回 null、不丟例外」;計劃改指到 reference.md 實際那兩節;總目錄加 finding-rules(總目錄有 4.5k 字元上限,同時縮短同列幾個括號說明);新增條款 S16–S19 收 r1 新增的行為並把 r1、r2 新測試綁到條款、改測試標的條款號;踩坑那條改成 `[防回歸:]`(程式根本不讀 finding_seats);已拒列表不看可機械與門檻(i10 改在程式)。

## 機檢標記

- 機檢:test-gap 整合-sonnet56#F2,整合-sonnet56#F8
- 機檢:perf 正確性-sonnet56#F4,邊界-sonnet56#F3,資源-sonnet56#F1,資源-sonnet56#F2,通才-sonnet56#F2
- 機檢:control-char 正確性-sonnet56#F3,邊界-sonnet56#F5,通才-sonnet56#F3,架構對齊-sonnet56#F4,資安-sonnet56#F1
- 機檢:git-range 正確性-sonnet56#F1,邊界-sonnet56#F4,資源-sonnet56#F5,通才-sonnet56#F4
- 機檢:crlf-bom 邊界-sonnet56#F7
- 機檢:dup-impl 架構對齊-sonnet56#F1,架構對齊-sonnet56#F2
- 機檢:stale-text 整合-sonnet56#F3,整合-sonnet56#F4,整合-sonnet56#F6,整合-sonnet56#F7
- 機檢:regex-anchor 通才-sonnet56#F5

(perf 與 git-range、stale-text、regex-anchor 在類別表是「要判斷」;這裡標它們是因為這幾條各自寫成了會紅的測試(限時、空樹起點、總目錄列子指令、類別樣式正反例)。寫錯類別 id 的標記 stats 會逐筆列出。)

## 先查世界

- PRIOR-ART:T 組查靜態檢查工具怎麼處理大檔。Semgrep 預設 `--max-target-bytes` 1MB、超過就跳過並在詳細輸出列出(https://semgrep.dev/docs/cli-reference 、https://semgrep.dev/docs/kb/rules/rule-file-perf-principles);CPython 的問題單記錄 AST 每個節點約 3KB、35MB 的檔在 2GB 機器上吃光記憶體(https://bugs.python.org/issue26415);`tokenize` 從 readline 逐行產生語法單元、是串流的(https://docs.python.org/3/library/tokenize.html)。採用:上限照記憶體真正的成本(語法單元數)卡,不照位元組數;超過時只解析改到的頂層陳述——同一份問題單的討論也指出要分段解析才能避開整份 AST。不採 Semgrep 的「超過就跳過」當唯一做法:本 repo 的兩支大檔正是最常被改的,整支跳過等於這條檢查對它們永遠不存在(b1、g6)。
- 方向:對 — 同一組在 r1(F 組效能與記憶體)與 r2 都出現、這輪有 major;上限照實際成本卡、超過時縮小解析範圍而不是整支放棄,跟上面兩個來源(Semgrep 有上限且明列跳過的檔、CPython 問題單指出 AST 記憶體才是成本)同方向;不用換形狀。
- PRIOR-ART:S 組查「名字在使用點是哪一次指派」怎麼做到不平方。到達定義分析的標準做法是每個名字一份按位置排好的定義清單、查詢用二分搜尋(https://en.wikipedia.org/wiki/Reaching_definition);Python 標準函式庫 `bisect` 就是這個用途(https://docs.python.org/3/library/bisect.html)。採用。
- 方向:對 — S 組也連兩輪出現(r1 的 F 組)且這輪有 major;改用排序清單加二分搜尋是到達定義的標準做法(上兩個來源),不用換形狀。
- PRIOR-ART:P 組查行內程式碼與標記。CommonMark 的行內程式碼(https://spec.commonmark.org/0.31.2/#code-spans)只是格式,裡面的字照樣是那段文字;r1 去掉整段反引號內容是錯的。採用:標記要在行首,反引號拿掉再比;句中引述靠「要在行首」排除,不靠反引號。
- PRIOR-ART:Q 組查 git 空樹。空樹物件 `4b825dc…` 不必存在於 repo 也能被 git 認得,是對根提交取差異的慣用起點(https://lore.kernel.org/git/20180502002610.915892-41-sandals@crustytoothpaste.net/)。採用:兩端驗 `^{tree}`。
- PRIOR-ART:R、Y 組查外來文字寫出前的中和。CWE-117 把換行當紀錄分隔字元、要求寫出前中和(https://cwe.mitre.org/data/definitions/117.html);一次印一行讓「哪些換行是程式自己的」由呼叫次數決定,不靠猜。採用;沿用專案既有 `_kill_esc`。
- PRIOR-ART:V 組:Python 的 `utf-8-sig` 編碼解碼時去掉開頭 BOM(https://docs.python.org/3/library/codecs.html#module-encodings.utf_8_sig),直譯器本身也接受帶 BOM 的原始碼。採用。
- PRIOR-ART:U 組:git 對判成二進位的檔只印 `Binary files … differ`、沒有逐行差異(https://git-scm.com/docs/gitattributes#_marking_files_as_binary)。採用:看到這行就列進「沒檢查」。
- PRIOR-ART:W 組:CommonMark 的 ATX 標題以 `#` 個數定級(https://spec.commonmark.org/0.31.2/#atx-headings),小節到下一個同級或更高級標題為止。採用。
- PRIOR-ART:X 組:Python `re` 的 `\b` 把中文也當字元(https://docs.python.org/3/library/re.html),所以 r1 改成自己寫前後看;這輪只把後界限縮到短詞。沿用 r1 引的 Discourse 做法。
- PRIOR-ART:Z 組:CWE-59 跟著連結寫檔(https://cwe.mitre.org/data/definitions/59.html);專案已有 `_escape_log_guard` 擋同一件事,重用不另寫。
- PRIOR-ART:AA、AB、AC、AD 組是改用專案既有函式與改文件,不是新做法,沒另上網查(`git cat-file --batch` 的批次讀取已是專案慣例)。

## 修補後自己改壞一遍

修補動到的判斷逐條在複本上改壞(30 種,另有 3 種補案例後重跑),跑 `-k finding_rules`;三種存活:兩種補大案例後轉紅、一種是碰不到的分支已刪;細節見 r2-mutation.txt。
