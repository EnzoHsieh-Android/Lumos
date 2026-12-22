preflight-4: ran

# r1 收貨紀錄(審查發現收成檢查規則)

## 前掃(派工前,haiku 一席,只讀)

前掃 16 處命中。①未定義的詞、②壞引用、③範圍矛盾的命中直接修真檔,不算發現;④語意類逐條記在下面(修改前 → 後)。沒有動到核心裁定的,不升級成正式發現。

1. 自寫規則索引格式:前「`.lumos/rules/index.json`(新增)的 `cmd` 寫 …」→ 後 寫成 `{"cmd": …, "rules": {"<規則 id>": "samples/<樣本>"}}`(`_rules_load` 要求 `rules` 欄,`scripts/lumos` 的 `_rules_load`)。
2. 規則宣告鍵:前「宣告三條規則的 id 與訊息」→ 後 寫明同一層要有 `id` 與 `message`(`_rules_ids_from_json` 的認法)。
3. 席報告標題層級:前「每條發現一個 `## <編號> <標題>` 段」→ 後 認 `##` 到 `####`(卷證裡約三分之一用 `###`);S1 加 `###` 案例。
4. 席報告檔名:前 `rN-<席>-<模型>.md` 沒寫排除 → 後 寫明排除 intake、snapshot 等,舊式一段或三段命名不收;432 的口徑寫明是「至少抽得出一條發現的迴圈」。
5. `finding_seats` 形狀:前「把 `c1` 對到那一席」→ 後 值是 `{編號: [席名…]}`,帳上只有 349 筆有這欄,接不回的標「沒接上」。
6. 決策帳驗證鍵:前「走既有 `_jsonl_append_verified`」(未定鍵)→ 後 用每筆新產生的 `token`,不用類別(`_jsonl_append_verified` 讀回找同鍵那一行,類別當鍵時舊紀錄會讓寫入失敗也驗過)。
7. JSON 反例出處:前 指到正確性席報告 → 後 指到邊界輸入席(引句只在那一份)。
8. 共用函式反例嚴重度:前 只列一條、沒標嚴重度 → 後 列兩個不同迴圈的兩條、標明都是 minor。

其餘修正(非語意):「6 個」改「5 個」;`decision-add` 寫明實際參數(`--decided`、`--context`、`--why`);〈用詞〉補主人、Jacob、編排者、迴圈、席、卷證、代簽、`lands_in`。

## 收貨(四席收齊後)

- 四份席報告都過 quote-check(引句全錨定快照)、seat-check;refcheck 只有邊界席一處 `docs/.canary-log.jsonl:` 不帶行號的寫法被列 missing,檔案存在,不影響採信。
- 編號對照:正確性 F1–F9 → c1–c9,邊界 F1–F10 → b1–b10,整合 F1–F8 → i1–i8,架構對齊 A1–A6 → a1–a6;共 33 條,major 14 條(c1 c2 c3、b1 b2 b3 b4 b5 b7、i1 i2、a1 a2 a3),其餘 minor。
- 全部是被審文件的缺陷(finding-kind 一律 spec)。全折,沒有放行、沒有駁回。

## 分組(依根因)

1. 處置接回編號(c1、b1,兩席獨立一致,major):帳上 `finding_seats` 的鍵是編排者合併後的組編號,不是席報告裡的編號。→ 不逐條接處置,處置只整輪算;量測(a) 改寫。
2. 明確標記沒帶席名(c2、b2,兩席獨立一致,major):→ 標記改成 `機檢:<類別> <席名>#<報告編號>`。
3. 設計審與代碼審混算(c3,major):→ 候選門檻只算 `code-` 迴圈,設計審次數只列參考。
4. `--diff` 與壞檔(b3、b4、c8、a1;major 三條):→ 共用既有 `_diff_added_lines`、`-c core.quotePath=false`、讀範圍右端 `git show B:<路徑>`;語法錯、過深、20MB 以上跳過列「沒檢查」,不丟例外。
5. 規則細節(b5、c6、c7、b6、c5、b7、c4、b10;major b5、b7):→ 拿掉 `os.replace` 對照;別名作用域解析;路徑前綴認 `os.sep`/`os.path.sep`/f-string/`os.path.join(X,"")`/一層指派;設定檔型別錯一律提醒不丟例外;`return` 不豁免;模組層與巢狀函式各自成作用域。
6. 新帳與出口(i1、i2、i7、i8、a4;major i1、i2):→ 決策帳登記進 `_BOOKKEEPING_FILES` 與 `_COCHANGE_DEFAULT_EXCLUDE`;不註冊進 `.lumos/rules/`(照 tq/ 前例),避免 `rule-gap` 誤報已覆蓋;寫明為什麼另開帳、跟 pitfalls-lint-adapter 的分工。
7. 文件同步(i3、i4、i5、i6、a6):→ 範圍第 10、11、12 項列出指令數文件、HELP_WHEN、06-代碼審與推送.md、idioms 落點與 lands_in 補 pitfalls-lint-adapter。
8. 讀席報告(a2、b9、c9、a3、a5、b8;major a2、a3):→ 只收首行是 `severity:` 的 `r<數字>-<席>-<模型>.md`、`_visible_lines` 去圍欄、段內要有 `_SEV_DECL_LINE_RE` 宣告;類別表加對照 `_FIX_CHECK_CATEGORIES` 欄;四個子指令都有 `--repo`;決策帳讀法寫明。

## 先查世界

- PRIOR-ART:第 4 組(只看改到的行)——reviewdog 的 filter-mode `added` 只報 diff 新增的行、`diff_context` 報新增行附近(https://pkg.go.dev/github.com/reviewdog/reviewdog/filter )。採用「只報新增行」的語意,但不引進 reviewdog(零依賴家規),行集合用 lumos 既有的 `_diff_added_lines`。
- PRIOR-ART:第 4 組(壞檔與深巢狀)——Python 的 `ast.parse` 對很深的巢狀會丟 RecursionError,舊版甚至會讓直譯器崩潰(https://bugs.python.org/issue32758 ;https://github.com/python/cpython/issues/95185 )。採用:接 SyntaxError、RecursionError、ValueError、MemoryError 一律跳過列「沒檢查」,走訪只用迭代的 `ast.walk`,不寫遞迴的 NodeVisitor。
- PRIOR-ART:第 5 組(禁用原始呼叫、指向共用函式)——ruff TID251 banned-api(https://docs.astral.sh/ruff/rules/banned-api/ )、detekt ForbiddenMethodCall(https://detekt.dev/docs/rules/style/#forbiddenmethodcall )、.NET BannedApiAnalyzers RS0030(https://github.com/dotnet/roslyn-analyzers/blob/main/src/Microsoft.CodeAnalysis.BannedApiAnalyzers/BannedApiAnalyzers.Help.md )。照抄宣告形狀(原始呼叫→建議);不直接接 ruff,因為接進 `.lumos/lint.json` 就進新增告警閘、會擋,違反只報不擋。
- PRIOR-ART:第 5 組(路徑前綴)——CodeQL java/partial-path-traversal 正是「`startsWith` 沒補分隔符」(https://codeql.github.com/codeql-query-help/java/java-partial-path-traversal/ )。採用它的判法:補了分隔符(含 `os.sep`)的不報。
- 第 1、2、3、6、7、8 組是本 repo 內部帳格式與文件同步的問題,世界上沒有對應做法可查;查了「review finding id mapping merged groups」沒有相關結果,照程式現況改。

## 鏡像核對(折入後,haiku 一席,只讀)

找到 8 處段落沒跟上與 4 條只折一半,全部修進計劃:〈用詞〉的標記例子與候選定義、TID251 豁免說法統一、效能條款編號 S11→S12、天花板補 `ast.parse` 當掉、路徑前綴反例標明是照重現步驟寫的、`lands_in` 兩篇為何列入、代簽字樣統一;樣本只放測試臨時目錄(i7)、pitfalls-lint-adapter 的舊決策不作廢並補 SEE 界線(i8)、兩份 `reference.md` 鏡像段列進範圍與 S13(i4)、嚴重度改用既有 `_report_severity_lines`(a2)。`lumos init` 的 `.gitignore` 不加決策帳:決策帳要進版控。
