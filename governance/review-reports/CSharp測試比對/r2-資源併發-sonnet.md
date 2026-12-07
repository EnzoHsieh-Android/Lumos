severity: major

審查範圍:凍結快照全文(含修正差異)。我拿 corpus-cs 的真實測試檔和自造樣本,用系統的 `sg`(ast-grep 0.51.2)和 python3.14 實量,實驗目錄已刪。

**圖譜節點判讀(固定席)**
- `Systems/test-guard`:不影響已宣稱的行為。C# 另走一條比對入口,Kotlin/Java 路徑照舊,S30 也釘住這點。
- `Systems/pitfalls-lint-adapter`:不影響。`_LINT_WT_REG` 的收尾和 `_lint_new_clean_stale` 只是加分支、加元素。但「SIGTERM 都刪」只對自己開工作樹模式成立,見第 7 條。
- `Systems/規格閘`:不影響。新增的都是選填參數,選擇點呼叫端不動。
- `Systems/pitfalls-code-loop`:不影響。放行路徑只轉印以「提醒」開頭的行,而計劃要求 C# 提醒都用這個開頭。

**1. 新舊兩版同進一次掃描,掃不完時只有一邊有結果,計劃沒說這種檔怎麼歸**
severity: major
blocking: 是 — 不改,實作者可能把「舊版沒掃到」當成新增檔來判,在逾時、輸出超限這類資源事件上出現計劃承諾不會有的誤擋。
引句:「另外,這份把新舊兩版一起餵進同一次 `_choice_scan`,`texts` 的鍵要分版(例如鍵帶 `old/`、`new/` 前綴),結果與 `bad`、`kinds` 照鍵拆回兩版。」
- 重現:`_choice_scan` 依鍵排序給檔編號(`enumerate(sorted(texts.items()))`),逐檔回退時 `_choice_scan_each` 照編號走。`new/…` 排在 `old/…` 前面,所以掃描時限到了,先被丟掉的一定是所有 `old/` 那一半。
- 結果:剛好缺舊版的檔,在範圍 3–6 的「新增檔」分支會被當成新測試,出現新增檔專有的擋下候選(`tq/skip-added` 的「新測試一出生就跳過」、`tq/not-run` 的五個理由)。
- 一邊逾時、另一邊掃成功的其他情況同理:單檔 `rss`、`output`、`signal`,或舊版是被縮小前的大檔。
- S24 與範圍 8 只寫「檔」層級,沒寫「只要任一邊 `bad` 就整檔 `unseen` 且不進 candidates」。
- 修法方向:規則寫成「兩版都有結果才分析,否則整檔歸原因代碼」,鍵順序改成新舊交錯,不用 `old/`、`new/` 前綴的字典序。
- file: `git -C /Users/enzo/harness/lumos-csharp-l2b show cdd0f361d:scripts/lumos`,第 83140 行(sorted 編號)與第 83184 行(逐檔走法)。

**2. 彙總事件缺「分支」欄位,RETIRE-IF 的「修掉」判定量不出來**
severity: major
blocking: 是 — 事件格式寫進只增不刪的版控帳後無法補欄位,照計劃實作會讓「放行比例」永遠算不出。
引句:「之後有同分支的彙總事件)、而那些事件的 `fp` 清單不再出現同指紋」
- 範圍 9 規定的 `extra` 只有 `scope`、`range_start`、`range_end`、筆數、`rule`+`fp` 清單,另有 `head_sha`,沒有分支或 ref。
- `_gate_event_build` 只有呼叫端傳 `ref=` 才寫 `ref`,且程式內的註解刻意「分支識別不對齊」(不寫 `branch`),避免 blocked 事件被當成留痕讀走。
- 「同分支」只能靠量測當天用 `range_end` 在消費專案的 git 做祖先判斷,而計劃寫的是「量法讀事件、不重跑」。
- 計劃要明講兩條路之一:事件帶 `ref`,或「同分支」改成祖先判斷。
- file: `scripts/lumos:1595-1624`。

**3. 事件裡的 fp 清單沒用既有的 4096 位元組上限工具,被截斷時會把「修掉」算偏**
severity: minor
blocking: 否 — 現有的 `_gate_event_fit` 就能解,漏了只是量測失準,不是系統壞掉。
引句:「候選與提醒的 `rule`+`fp` 清單(`fp` 是 `_tg_cand` 的 `key`;兩份清單各設上限,例如 `_TG_CS_EVENT_FP_MAX`,超過的記截斷數)」
- 同類的帶清單事件(`note-reread`、`drift-check`、`android-e2e`)都走 `_gate_event_fit`,整行不超過 4096 位元組,從尾端二分截斷。計劃沒提它,上限常數也沒值。
- 4096 位元組大約只裝得下 70–80 筆 `rule`+`fp`。一次推送有幾百筆提醒時,後面的事件裡舊候選會被截掉。
- RETIRE-IF 把「後面的事件裡找不到同指紋」判成「修掉」。截斷造成的缺席會被誤算成修掉,放行比例被壓低,往「不撤」偏。計劃只處理了本事件自己被截斷時那幾筆不進比例,沒處理「後面事件被截」。
- 計劃要寫:走 `_gate_event_fit`,事件帶 `*_truncated` 時,不拿它判「修掉」。
- file: `scripts/lumos:1935-1952`、`scripts/lumos:1850-1890`。

**4. 預篩用 `git grep -E` 長正則,比等價的固定字串慢 17 到 30 倍**
severity: minor
blocking: 否 — 不改也在時限內,只是大 repo 上白花時間,逼近總截止時會拖成 `cs-scan-timeout`。
引句:「這個全文是基底名的超集:前面的 `[[:alnum:]_]*` 吃掉 `Fact`、`Theory` 結尾的名字」
- 開頭的 `[[:alnum:]_]*` 加交替讓 POSIX 正則逐位置試。Sonarr(HEAD,3013 個 `.cs`)CPU 1.73 秒,單執行緒舊版(2217 個)1.05 秒。
- 同樣的超集改成 `git grep -z -l -F -e FactAttribute -e TheoryAttribute -e TestAttribute -e TestCaseAttribute -e TestCaseSourceAttribute -e TestMethodAttribute -e TestClassAttribute`,CPU 0.06–0.08 秒。
- 在 Sonarr、msal-dotnet、stryker-net、CommunityToolkit 四個裸倉庫,兩種寫法命中的檔清單逐一相同。
- 每次推送只要改到任何 `.cs`(連一支正式碼),起訖各跑一輪,自訂屬性有發現時再追加幾輪。以約 1.4 毫秒每檔每版推算,6 萬檔的 repo 光第一輪就約 84 秒 CPU。
- 第二輪起的樣式長度天花板(低於 60000 字元)也會因改用 `-e` 分開傳而消失。
- 這是靠推算的結論:我沒量過 6 萬檔的 repo。
- 子一範圍:`_cs_test_attr_pattern(extra)` 帶名字清單時,我用假資料量過:4.3MB 的高屬性密度檔 K=3000 個名字約 0.58 秒,不構成問題,供編排者參考。

**5. 增刪行取得方式沒有大小上限,記憶體尖峰用錯估算基準**
severity: minor
blocking: 否 — 只在整批 `.cs` 重排版的推送上出現,放大後是約 1GB 的暫時尖峰;出錯時 `_lint_new_guard` 會記成沒跑完。
引句:「增刪行一律用 `_notelines_parse_hunks`(它帶舊版行號,範圍 8 的 (a)(b) 要用)解析 `git diff -U0 <起>..<訖> -- ':(icase)*.cs'` 的輸出」
- pathspec 是整個範圍的所有 `.cs`(連正式碼),不是已判成測試檔的那幾支。範圍 8 的 (a)(b) 只用得到測試檔。
- 自造 3000 檔、每檔 300 行全改(模擬換行字元統一),diff 約 103MB:`_notelines_parse_hunks` 耗時 2.7 秒、追蹤到的記憶體尖峰 380MB(約 3.7 倍)、解析完仍留 189MB(約 1.8 倍)。以 10000 檔的規模推算會超過 1GB。這個倍率是我用 tracemalloc 量的,尖峰時間含追蹤開銷。
- 實務隱患的「記憶體尖峰上限 `_TG_MAX_TOTAL`」沒把這一塊算進去。
- 現有的取差異共用函式 `_ns_diff` 釘住 `--inter-hunk-context=0`、`--diff-algorithm=myers`、`--no-textconv`、`--no-ext-diff`(`_DIFF_PIN_HUNK_ARGS`),計劃寫的裸 `git diff -U0` 沒帶。本機 `diff.interHunkContext` 或 `diff.algorithm` 設定會讓行號分段與 CI 不同。
- 計劃要寫:pathspec 改成只含判成測試檔的路徑,沿用 `_ns_diff`。
- file: `scripts/lumos:54175-54188`、`scripts/lumos:54256-54259`。

**6. 「記憶體尖峰上限 `_TG_MAX_TOTAL`」低估了分類讀取**
severity: minor
blocking: 否 — 寫的是量測依據,實測數字高了 2 到 3 倍,不致壞系統。
引句:「這樣**記憶體尖峰是一批加已保留的測試檔內容,上限 `_TG_MAX_TOTAL`**」
- `_nodehome_cat_blobs` 一次把整批 `r.stdout` 收進記憶體,再用 `out[pos:pos+size]` 切出每個檔的副本,同一時間存兩份。
- `_TG_CS_READ_BATCH` 限的是支數不是位元組;每批位元組上限是 `_TG_MAX_TOTAL - consumed`,最多 200MB。一批 200MB 時,`r.stdout` 加副本約 400MB,再加已保留的測試檔內容最多 200MB,尚未算寬鬆解碼那一份字串。
- 常見觸發:一次改很多 Designer 或 EF 快照這類 5MB 級的 `.cs` 正式碼。
- 另外 `_nodehome_cat_blobs_capped` 有 `deadline` 參數,計劃沒要求傳 C# 截止時間。每次 git 呼叫上限是預設的 60 秒,C# 總截止可被 2×60 秒超過。
- 計劃要寫:批次改成限位元組(例如 32MB),寫明傳 `deadline`,並把峰值寫成「約 2 倍批量加已保留」。
- file: `scripts/lumos:53195-53226`、`scripts/lumos:53229-53262`。

**7. 暫存夾「收到 SIGTERM 也刪」的敘述在外層已是工作樹模式時不成立**
severity: minor
blocking: 否 — 現在 test-guard 不會在外層工作樹模式下跑,不是現成失敗場景;但計劃敘述與程式碼矛盾。
引句:「外層已在工作樹模式時那個槽是外層的,不覆蓋,那種情況掃描暫存夾只靠 `with` 區塊的 `finally` 收」
- `_lint_wt_on_term` 收尾只動登記的槽,最後呼叫 `os._exit(3)`,不跑任何 `finally`。
- 所以外層在工作樹模式時,掃描暫存夾遇 SIGTERM 會留下,要等 `_lint_new_clean_stale` 一天後收。
- `lint-new --worktree` 本身不跑作弊比對,choice-kill 子程序模式也不跑。
- 計劃要寫:「只有自己開工作樹模式時才保證 SIGTERM 刪」,或自己維護獨立的清單。
- file: `scripts/lumos:45691-45703`。

**8. `deadline=None` 時 C# 時限沒定義**
severity: minor
blocking: 否 — 只有程式化呼叫端與測試會走到。
引句:「推送路徑的剩餘時間從新增告警閘的截止時間(`budget_sec` 算出的那個)算」
- `_lint_new_verdict(repo_root, diff_range, deadline=None)` 與 `_lint_new_guard(..., deadline=None)` 的預設就是 None。
- `scripts/test_lumos.py` 有 46 處不帶截止時間呼叫 `_lint_new_verdict`。
- 計劃只寫了「有 deadline」與「CLI 單跑」兩種,沒寫 None 時怎麼辦。
- 實作者可能寫成對 None 做減法而丟 `TypeError`,或當作不限時。
- 計劃要寫:None 時走 `_TG_CS_CLI_TIMEOUT`。

**9. 輸出倍率的估算偏低,實際有效上限由輸入結構決定**
severity: minor
blocking: 否 — 現有的輸出上限和記憶體看門已涵蓋,只是 S28 的 1GB 在這類輸入上不成立。
引句:「ast-grep 輸出約為原始碼的數十倍(設計審 r2 資源席用假規則量到約 28 倍)」
- 用計劃的八條規則(只取節點種類,不含 `metaVariables`,是下限)量:
  - corpus 真實測試檔輸出倍率是 8 到 43 倍(npgsql `ConnectionTests.cs` 90KB 產出 3.86MB)。
  - 自造 1000 檔、每檔 3.8KB,輸出 85.7MB,是 22 倍,已超過 64MiB。
  - 3.1MB 的平鋪檔輸出 83MB,有效單檔上限約 2.4MB 以下。
- `tg-call` 對每個 `invocation_expression` 都命中、不限斷言,所以輸出對呼叫串長度是平方。自造的流暢串:
  - 21KB 檔 → 33.7MB 輸出;
  - 63KB → 299MB;
  - 126KB → 1.19GB,RSS 約 1.2GB;
  - 把 10 份 63KB 的串放進同一批 → 約 3GB RSS,耗時 1.1 秒。
- `_choice_sg_rss` 每 0.2 秒才看一次,而 ast-grep 多執行緒並行;一批多個這種檔會先衝過 1GB 才被收。計劃的 S28 上限「Python 加 ast-grep ≤ 1GB」只對一般輸入成立,沒涵蓋這種。
- 真實的 corpus 檔都不會觸發,主要是生成程式或建構器串過長的測試檔。
- 計劃要寫:`tg-call` 用呼叫頭的條件過濾(只切斷言與跳過的呼叫頭),或在 S24 補一個巢狀呼叫串的觸發例。

**各節確認**
- 暫存前綴與 `_lint_new_clean_stale`:已讀,無 finding。前綴 `lumos-tg-` 與其他前綴互不相干;新分支放在「專案底下沒有 `.lumos` 就 return」之前,我核對過現行函式的結構,位置正確。
- 兩次推送同時:已讀,無 finding。暫存夾隨機、檔名用序號,模組層 `_LINT_WT_REG` 本來就是單程序,事件寫帳走 `_ledger_write_once` 加 `O_APPEND` 一次 `os.write`。
- 時限分配(`_TG_CS_SHARE`、`_TG_CS_FILE_TIMEOUT`、`_TG_CS_CLI_TIMEOUT`):已讀,除第 1、6、8 條外無問題。
- `.cs` 分類讀取的剝註解速度:`_cs_strip_spans` 在 5MB 字串、註解、逐字字串的 corpus 風格輸入上每檔 0.16–0.38 秒,線性,不構成瓶頸。
- 檔名含非 UTF-8、含換行:已讀,無 finding。
- 跨檔交叉引用:S1–S49、範圍 1–11 的引用、〈要人裁〉第 N 項與兩份兄弟計劃的範圍都核對過,目標都存在。`_choice_seen_exts`、`_CHOICE_SYNTAX_RULE`、`_ChoiceUnverifiable`、`_choice_decode`、`_choice_binary_changed` 只在選擇點那批有,與計劃標示一致;`_cl_ok_forward_re` 在 `scripts/hooks/pre-push:36`,值是 `提醒|受波及合約測試|表態閘|安全證據`,符合 S35。

**風險類逐類答**
- 金流、對外送出、不可逆:已排除理由正確。只讀 git 物件,唯一永久寫入是治理帳的彙總事件(只增不刪,見第 3 條補單事件長度)。
- 守衛面(推送前的閘):成立,細節見第 1、2、3 條。
- 殘骸與中斷:已涵蓋 SIGTERM、例外、SIGKILL、休眠。SIGHUP 屬於「強殺同類」,由一天的殘骸清理收,計劃沒逐項列但行為正確。僅第 7 條的矛盾。
- 效能與記憶體:見第 4、5、6、9 條。S28 的 500 檔、各約 4KB 情境經我實量成立:逐檔回退 1000 次 ast-grep 約 11 秒,RSS 約 55MB。
- 併發:無+上述理由。

最嚴重 severity 是 major,blocking 共 2 條(第 1、2 條)。
