# r1 收貨紀錄(CSharp測試比對)

preflight-4: ran

這份計劃從總綱 [[Projects/CSharp測試守衛_計劃]] 拆出(拆分裁定:編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核;規格見 `governance/review-reports/CSharp測試守衛/split-spec.md`;總綱迴圈的 `loop rewrite` 紀錄 note 列了三份的順序)。照派工,先等 [[Projects/CSharp測試屬性共用清單_計劃]] 過閘(2026-12-07 r3 處置閘 PASS,編排者裁照閘收)再開這份。

## 開審前排乾與前掃(2026-12-07)

排乾:refcheck missing 2(`configs/ast-grep/csharp-choice/` 只在選擇點那批;`configs/ast-grep/csharp-test-guard/sgconfig.yml` 是計劃自己要新增的,已知);prose-lint 0;pitfalls --check 有節(命中類 payment、external-send、prod-irreversible,計劃逐類寫了已排除);spec-gate rc0。

前掃(sonnet 一席,只讀只報;四類清單,另加一題「比對那半取用測試屬性名規則的每一處」)命中 22 條。①②③ 類直接修真檔;④ 語意類修真檔並在下表留改前→改後;#8 碰到「測試屬性名規則的單一來源」這個跨計劃的核心裁定,升成指定題 O1 交席位判;#16 不改。修正由改稿代理照清單做、編排者讀 diff 核對。

| # | 類 | 命中 | 處置 | 改前 → 改後 |
|---|---|---|---|---|
| 1 | ③ | 含空字元的檔一邊歸 `cs-unreadable`(`encoding`),一邊 S38 歸 `tq/unparsable` + `cs-parse-error`;`_choice_decode` 只驗嚴格 UTF-8,NUL 合法 | 修真檔 | 範圍 1 第 2 步、範圍 8「或含 NUL → `cs-unreadable`」→ 拿掉,寫明含 NUL 照 S38 |
| 2 | ④ | 暫存前綴寫在 `_choice_scan` 不在 `_choice_pack_cfg`;`_lint_new_clean_stale` 只認 `lumos-lint-*.sarif` 一般檔與 `.lumos/lintbase-*`,不處理系統暫存區目錄 | 修真檔 | 「沿用既有殘骸清理認得的前綴…不另開」→「新開比對專用前綴由 `_choice_scan` 參數帶入,`_lint_new_clean_stale` 加系統暫存區目錄分支」;S40 同步 |
| 3 | ④ | `_ChoiceCsRun.run` 不登記 `_LINT_WT_REG`;`temps` 只刪檔;`_lint_wt_begin` 無條件 `signal.signal`,只能在主執行緒 | 修真檔 | 「結果夾與掃描暫存夾都登記…(跟 `_ChoiceCsRun` 一樣)」→「掃描暫存夾登記單槽 `work`(跟 `_choice_scan` 一樣;外層已在工作樹模式時不覆蓋,只靠 `finally`)」;S39「兩條執行緒」→「兩個子程序並行」 |
| 4 | ④ | 逐函式清單漏 `_choice_scan`、`_choice_scan_batch`,`_choice_sg_run` 的 `rss` 失敗是自由文字卻列在沿用 | 修真檔 | 清單補三個函式,`_choice_sg_run` 改帶種類(`_ChoiceUnverifiable.kind`) |
| 5 | ④③ | `_ChoiceCsRun.run` 是跑測試讀 TRX,屬綁定測試那份,拆分時殘留在這份 | 修真檔 | 範圍 2 那條與〈落地順序〉依賴項刪掉 |
| 6 | ④ | `_codeloop_lint_new_step` 現在沒有擋下事件,`blocked-cs-candidate` 是淨新增;不在 `_GOV_LOCAL_PAIRS` | 修真檔 | 「不再只經…記」→「新增:每筆擋下的 C# 候選記一筆,記版控治理帳」 |
| 7 | ④ | `_unseen_files` 只收副檔名集合,`cmd_test_guard` 那處沒有 `_lint_new_guard` 結果 | 修真檔 | 「改成只扣 `_lint_new_guard` 結果帶回的比過清單」→「呼叫端集合不含 `.cs`,另加 `seen_files`;兩處各用 `_tg_analyze_full`、`_lint_new_guard` 帶回的清單」 |
| 8 | ④ 核心 | 比對那半取用屬性名規則的處所:第 1 步 `git grep -E` 的前綴、`Attribute` 尾、邊界是 POSIX 另寫;跳過屬性、`[TestClass]`、資料列屬性名各自判 | **不改,升指定題 O1** | — |
| 9 | ② | 第 1 步取出的類別名若帶 `Attribute` 尾,交給額外名字參數後認不到 `[MyFact]` | 修真檔 | 第 1 步補「取出時去掉 `Attribute` 尾」,第 3 步點名選填參數、寫明 YAML 只切方法、名字判斷全在 Python;S42 加一列 |
| 10 | ② | 「規則代號一律 `tg-`」與語法錯誤規則 `syntax-error` 衝突 | 修真檔 | 改成「除語法錯誤規則(沿用 `syntax-error`)外一律 `tg-`」 |
| 11 | ③ | 〈回退〉第 9 步漏列兩條 REVISIT;〈落地順序〉那行只認 `done` | 修真檔 | 補列兩條;`when-status` 改 `done\|superseded` |
| 12 | ③ | `git grep` pathspec `'*.cs'` 大小寫敏感,與「副檔名大小寫不分」、S45 衝突 | 修真檔 | 改 `':(icase)*.cs'` |
| 13 | ③ | 宣告檔一處說進 `consumed`、S41/S49 說只有測試檔進 | 修真檔 | 宣告檔單獨計 `stats`、不進 `consumed` |
| 14 | ③ | S8 條款比範圍 4 清單窄 | 修真檔 | 補 `Skip.IfNot`、`Assert.SkipUnless` |
| 15 | ② | 〈用詞與出處〉引工作十、十三、十七,內文沒引 | 修真檔 | 加註內容已搬到讀結果檔那份 |
| 16 | ② | `[[Projects/CSharp選擇點回指_計劃]]`、`Systems/csharp規則包` 主線不存在 | 不改 | 計劃前提已寫明,那批合進主線後解析 |
| 17 | ② | 範圍 10 改的標準文件家是 `Systems/test-quality-cli`,`lands_in` 沒列 | 修真檔 | `lumos append` 補 `Systems/test-quality-cli`;改稿代理另補 `Systems/pitfalls-code-loop`(範圍 9 改的 `_codeloop_*`、`_cl_say_*` 歸它管),編排者核對 `Systems/pitfalls-lint-adapter` 的分工說明後採用 |
| 18 | ② | 範圍 1 轉述共用清單的規則少了 `global::` 與名字後邊界 | 修真檔 | 改成「照共用清單範圍 1,不在此重述」 |
| 19 | ① | 分級表沒名字、「資料列」沒名單、範圍 7 乙「排除測試檔」判法未說 | 修真檔 | 分級表 `_TG_CS_RULE_LEVELS`;範圍 6 列資料列屬性名單(不確定的不列並寫明);乙直接取第 2 步的「是否測試檔」 |
| 20 | ④ ⚠ | `metaVariables.multi` 是否含分隔符,唯讀判不了 | 修真檔 | 補「只取引數節點、濾掉分隔符,規則包樣本加一個 HIT 核對」 |
| 21 | ④ ⚠ | 「git grep -E 不認 `\b`、`\s`」只在部分平台成立 | 修真檔 | 改「在部分平台(macOS 系統正則)不認」,判法不變 |
| 22 | ④ | `_lint_new_clean_stale` 在沒宣告檢查工具的專案走不到 | 修真檔 | 清理呼叫放進 C# 掃描入口自己;S40 那列改成沒宣告工具的專案 |

前掃逐項驗過、對得上的現況宣稱(節錄):`_TG_SRC_EXTS` 與它的讀者、`_tg_kind`/`_tg_kinds`、`_tg_cand` 指紋、`_tg_analyze` 截止時間、`_lint_new_off` 與 `_lint_new_guard` 結果鍵、`_gate_event` 的 `extra`、讀檔上限常數、選擇點那批 `_choice_scan_parse`/`_choice_scan_one`/`_choice_scan_each`/`_choice_decode`/`_choice_binary_changed`、第 1 步 `git grep -E` 全文是常數的超集、〈要人裁〉與條款對照的引用。

指定題(交席位判,前掃不處理):
- O1:即上表第 8 條。編排者前提:比對那半只能透過 `_cs_test_attr_pattern()`(子一定案的單一函式)取用測試屬性名的正則,不准自己複製一份樣式。
