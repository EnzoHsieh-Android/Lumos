severity: major
1. 新增告警閘「沒看」的判定漏掉混合副檔名與 off 狀態
severity: major
blocking: 是——這會讓提醒在該印的輸入下漏印,正是這份 spec 要補的洞。
- 段落:〈用詞〉「沒看的檔」的新增告警閘口徑,以及〈範圍〉4。
- 重現:C# 專案的 `.lumos/lint.json` 只宣告了 `.kt` 或 `.ts` 的工具。這次推送同時改 `.ts` 與 `.cs`。
  - `_lint_new_tools` 的 `cmd_targets` 只含 `.ts`,不是空的。
  - 所以不會走到 no-files。status 會是 clean、blocked 或 warn。
  - 依 spec 的口徑,新增告警閘不算「沒看」,`.cs` 沒被 lint 看過的事實不會被唸。
- 另一個漏洞:status 為 `off`(閘被關掉)時,`_lint_new_verdict` 早退,`.cs` 同樣沒被看,但四種狀態沒有 off。
- file: `scripts/lumos:47081` 到 `47140`,`_lint_new_tools` 只在 `not pairs` 或 `not cmd_targets` 時才設 no-files;`scripts/lumos:46933` 起的 `_lint_new_verdict` 另有 off 與 not-checked 等狀態。
引句:「新增告警閘:狀態是 no-config 或 no-files,而推送判定的範圍裡有增行、副檔名屬於宣告的程式語言的檔。」

2. 合併一行把三道不同範圍、不同口徑的計數併成一個數字
severity: major
blocking: 是——放行小結會印出錯誤的支數,還會謊稱三道都沒看。
- 段落:〈效能〉與〈範圍〉4 的合併小結。
- 問題一,範圍不同:三道看的範圍不一樣。
  - 選擇點是 `_choice_range` 的 `A..tip`,只收有增行的檔。
  - 作弊比對是 `_tg_start` 的主線分岔點起算,收任何改動(含刪除、改名)。
  - 新增告警閘是 `_lint_new_changed_files`,不收刪除。
  - 合過主線的推送,`A..tip` 與分岔點範圍會差好幾支檔。
  - 「同一範圍只算一次」做不到,「5 支」這個數字對三道都不成立。
- 問題二,與實況矛盾:例句寫「沒被選擇點、作弊比對、新增告警閘看過」。但 `.lumos/lint.json` 宣告了 `.cs` 時,新增告警閘是看過的。S3 第二列自己也承認這種情形。
- 問題三,在非 C# 專案誤印:例句寫死「工具還不支援 C#」。宣告的程式語言還含 dart、python、swift、node、java。純 Java 專案每次推送也會被唸「選擇點沒看 .java」,卻被標成 C#。
- file: `scripts/lumos:46533` 起 `_lint_new_changed_files` 跳過 `D`,`scripts/lumos:57294` 起 `_tg_start` 的起點與 `_choice_range` 的起點(`scripts/lumos:81669`)是兩套。
引句:「推送判定合併三道時同一範圍只算一次。」

3. 選擇點的「測試檔/正式碼」口徑與實作不符,C# 測試檔會被算成正式碼
severity: major
blocking: 是——每次改到 `.cs` 測試都會多印不實的「正式碼」。
- 段落:〈用詞〉選擇點的「沒看的檔」,以及〈範圍〉2 的「N 支 .cs 正式碼」。
- 問題一:spec 以 `_choice_is_test` 排除測試。
  - 它只認 `src/<…Test>/`、`testing`、`test-utils` 這類 Android 版面。
  - 底層的 `_nodehome_is_test` 與 `_PITFALL_DIFF_TEST_PAT` 只認 `test_`、`_test.`、`tests?/` 資料夾,不認 `X.Tests/` 或 `FooTests.cs`。
  - `X.Tests/FooTests.cs`(S2 自己的輸入)在選擇點會被算成「.cs 正式碼」。
  - 作弊比對則因為多加了 `*Tests.cs`,把同一支檔判成 test。同一檔兩道判法打架。
- 問題二:真實的 `_choice_changed` 還套了 `_kt_sit_path_ok`,內含 `_stack_changed_ok`(排除簿記檔、`governance/review-reports/`、被跳過的副檔名)。spec 的口徑沒提這層,與實際被略過的集合不一致。
- file: `scripts/lumos:80860` 起 `_choice_changed` 的 `todo` 同時要求 `_kt_sit_path_ok(rel, vend)` 與 `not _choice_is_test`;`scripts/lumos:43875` 的 `_PITFALL_DIFF_TEST_PAT`。
引句:「不是測試檔(`_choice_is_test`)、不在 `choice.skip_dirs` 的檔。」

4. 測試平台宣告的判法被 `load_platforms` 的回退行為打穿
severity: minor
blocking: 否——只在設定檔有誤的輸入下才誤報,且不擋推送。
- 段落:〈用詞〉測試平台宣告。
- 問題:spec 預期「JSON 壞掉/丟錯」就不判,但 `load_platforms` 讀 JSON 失敗時自己吞掉例外,印提醒到 stderr,然後回 csharp-xunit 預設,不丟例外。
- 重現一:`test_profile` 寫成不存在的名字(打錯字)。`name not in TEST_PROFILES` 時被靜默改成 csharp-xunit。`config.json` 明寫了 `test_profile`,spec 判為已宣告,於是對任何 `.cs` 唸「沒看」。
- 重現二:`platforms` 寫成 `{}`。`not plats` 走 legacy 分支,同樣回 csharp-xunit。
- 重現三:若實作先自己判存在與寫了鍵,再呼叫 `load_platforms(root)`(cfg=None),壞 JSON 會多印一行 stderr 提醒,違反「不唸」。
- file: `scripts/lumos:6503` 到 `6540`,`load_platforms` 的 `except Exception`、`if not isinstance(plats, dict) or not plats`、`if name not in TEST_PROFILES` 三處。
引句:「設定檔不存在、存在但兩者都沒寫、或讀設定丟錯(`ValueError`、JSON 壞掉)→ 一律不判、不唸、不讓指令出錯。」

5. 放行小結兩支函式的參數拿不到範圍,spec 沒交代怎麼取
severity: minor
blocking: 否——是可執行性缺口,實作者補簽名即可,但 spec 沒寫會導致各自發揮。
- 段落:〈範圍〉4。
- 問題:算「沒看」需要 repo 根、`--diff` 範圍、`at_sha` 與作弊比對的起點。但 `_cl_say_ok_extras(dv)` 只收 `dv`,`_cl_say_lint_ok(_lv)` 只收 `_lv`。唯一呼叫點在 `scripts/lumos:87273`,那裡的 `repo_root`、`diff_range`、`at_sha` 沒有往下傳。
- 「作弊比對看過改動」那行要改字,卻拿不到 `.cs` 計數。`_lv["guard"]` 只有 `start` 與 `cands`。
- file: `scripts/lumos:87494`、`scripts/lumos:87514`、`scripts/lumos:87273`。
引句:「在 `_cl_say_ok_extras` 裡另起一段、不依賴新增告警閘有沒有跑」

6. 「作弊比對看過改動」改字後仍在被轉印過濾吞掉的那一行裡
severity: minor
blocking: 否——另有獨立「提醒:」行補位,只是這個限定字樣在非 warn 狀態看不到,與條款 S3 的措辭不對稱。
- 段落:〈範圍〉4 第一點,與 S3、S4。
- 問題:那段字串位於「新增告警閘:沒有新增的告警(…)」這一行。該行不含「提醒」,放行路徑的 `grep -E '提醒|受波及合約測試|表態閘|安全證據'` 照樣濾掉。
- 只有 `warn`、not-checked、env-unavailable 時才會因開頭改成「提醒:」而穿過。clean 時 S3 條款裡的「不出現不帶限定的舊字面」只是在被濾掉的字串上做斷言,使用者看不到。
- file: `scripts/lumos:87514` 到 `87550` 的 `_cl_say_lint_ok`;`scripts/hooks/pre-push:687`。
引句:「不再出現不帶限定的舊字面;」

總結:最嚴重 severity 為 major,blocking 共 3 條(第 1、2、3 條)。
