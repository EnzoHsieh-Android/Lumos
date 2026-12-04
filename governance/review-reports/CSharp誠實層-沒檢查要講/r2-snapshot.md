---
type: project
status: doing
created: 2026-12-04
updated: 2026-12-04
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/pitfalls-code-loop
  - Systems/test-guard
  - Systems/規格閘
  - Systems/bound-tests-gate
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
  - "[[Projects/Android測試防竄改檢查_計劃]]"
---
# CSharp誠實層_沒檢查要講_計劃

## 白話

選擇點與作弊比對目前只認 Kotlin/Java,新增告警閘只看專案宣告過檢查工具的副檔名。C# 專案推送時:

- 選擇點把 `.cs` 檔靜靜濾掉,回「改到的行 0」;
- 作弊比對對 `.cs` 測試的加跳過、刪斷言回「作弊候選 0 條」;
- 推送判定放行時,新增告警閘那一行(含「★這次改動沒有被檢查★」或「作弊比對看過改動」)整行被推送前掛鉤的轉印過濾吞掉,使用者什麼都看不到;沒宣告會看 `.cs` 的檢查工具時,那一行根本不印。

使用者因此以為檢查過了。這一層只做一件事:**只認特定語言的檢查,碰到專案宣告的程式語言卻沒看的檔,要用「提醒:」開頭講「這幾支沒看」**;只提醒、不擋。真正的 C# 檢查在總路線第 1~3 層做。

## 為什麼

使用者 2026-12-04 選定總路線([[Projects/CSharp後端平移總路線_計劃]]),盤點找出上述靜默略過;裁定只提醒(原話:「只提醒，然後倉庫我沒權限了，你用本地的就好」)——擋下會讓第 2、3 層做完前每次推 C# 都要寫放行。

PRIOR-ART: 「沒檢查」跟「通過」要分開回報是測試工具的通例:pytest 沒收集到任何測試時回退出碼 5,不回 0;本工具的新增告警閘早就把沒檢查到跟乾淨分開(rc 3)。這一層沿用同一個分法,不另立狀態;轉印走推送前掛鉤既有的「提醒」字樣慣例,不加新關鍵字。

RETIRE-IF: 某語言被某道檢查認得之後,那一格提醒自然消失(C# 靠總路線第 2、3 層);若所有宣告的程式語言都被每道檢查認得、連續兩個月零觸發,把共用判斷留著當守衛即可,不再擴充。

## 用詞

- **推送判定**:`lumos code-loop check`,推送前掛鉤呼叫的那一道。**放行小結**:它判可以推(rc 0)時印的那幾行;推送前掛鉤只轉印其中符合放行轉印樣式(現在是「提醒|受波及合約測試|表態閘|安全證據」)的行(stdout 與 stderr 合併後過濾)。
- **新增告警閘**:`lint-new`,推送前只擋這次新增告警的那道。跟「沒看」有關的狀態:not-checked(宣告的檢查一條都沒跑到)、env-unavailable(工具跑不動)、no-config(專案沒宣告任何檢查工具)、no-files(這次改到的副檔名沒有對應的檢查工具)、自動放行(放行檔讀不了、版本代號解析不出);off 是使用者刻意關掉,不算。
- **只認特定語言的檢查**:這一批三道——選擇點(`choice-points`,只看 `.kt`)、作弊比對(`test-guard` 與新增告警閘裡呼叫它的那段,只看 `.kt`、`.java`)、新增告警閘(只看 `.lumos/lint.json` 宣告過檢查工具的副檔名,對應沿用 `_lint_new_cmd_targets`)。
- **測試平台宣告**:新判斷自己讀 `.lumos/config.json` 一次,只在三件事都成立時算有宣告:JSON 最外層是物件;`platforms` 是非空物件、每個平台的 profile 名都在 `TEST_PROFILES` 裡,或沒有 `platforms` 而 `test_profile` 是 `TEST_PROFILES` 裡的名字;再把這份物件交給 `load_platforms(root, cfg=那份物件)` 取每個平台 profile 的 `exts`(含設定檔的 `exts` 覆蓋)。任何一步不成立或丟任何例外 → 不判、不唸、不讓指令出錯;設定壞掉的提醒照舊由原本讀設定的地方印,這裡不重複印。不直接看 `load_platforms` 的回傳判「有沒有宣告」,因為沒設定、打錯 profile 名、`platforms` 是空物件時它都回 csharp-xunit 預設。
- **宣告的程式語言**:測試平台宣告裡的 profile,扣掉測試工具型的 maestro(`.yaml`)、playwright;排除清單寫成 `TEST_PROFILES` 旁邊一個常數,新增 profile 時同一處看得到(node-vitest 這類別名照算程式語言)。
- **改動清單**:沿用小改動閘的 `_sc_changed_files`(`--numstat -z`、`core.quotePath=false`,中文、空白、換行檔名照原樣,改名有新舊兩個路徑,二進位檔有標記),加一個逾時參數(推送判定給 20 秒上限);簿記檔照它原本的過濾不算。
- **測試檔判法**:沿用 `_nodehome_is_test`,版面取被讀版本的檔案清單(同 `_choice_is_test` 的來源);兩道檢查用同一套,不另加檔名規則。
- **沒看的檔**(都排除原封不動的工具副本 `_vendored_skip`;副檔名屬於宣告的程式語言、但不在那道認得的副檔名裡):
  - 選擇點:選擇點那道實際比對的範圍(指令是 `_choice_range` 算出的範圍,推送判定是它拿到的推送範圍)裡**有增行**(新增行數大於 0,或二進位)、不是測試檔、不在 `choice.skip_dirs` 的檔。
  - 作弊比對:作弊比對實際比對的範圍(`_tg_start` 算出的起點到終點)裡**有任何改動**(新增、修改、刪除、改名)的檔;測試檔與正式碼分開計數。
  - 新增告警閘:推送範圍裡有增行、而且 `.lumos/lint.json` 沒有任何檢查工具對應那個副檔名的檔;閘是 off 時不算。
- **沒看提醒行**:一行「提醒:」開頭的字串;副檔名先經 `_kill_esc` 跳脫,超過三種副檔名寫成「.cs 等 4 種」,整行不超過一百字。

## 範圍

1. **共用判斷**:一支函式吃「那道檢查實際比對的範圍、那道認得的副檔名(引用各道既有的常數或對應,不另抄一份)、口徑(有增行或任何改動、要不要排除測試)」,回沒看的檔(依副檔名、測試與正式碼分組計數)。讀宣告、取改動清單、判測試檔都照〈用詞〉沿用既有函式。宣告不成立回空;宣告成立而 git 讀不到、逾時或任何例外,回「算不出來」與原因,不丟例外。這支函式的家是 [[Systems/pitfalls-code-loop]]。
2. **選擇點指令**:`choice-points` 解出範圍後、在型錄與 ast-grep 檢查之前,先呼叫共用判斷;有沒看的檔就印沒看提醒行(例:「提醒:這次改到 2 支 .cs 正式碼,選擇點只看 Kotlin,沒看過它們」),算不出來就印「提醒:沒看的檔算不出來(原因)」。rc 一律不變;範圍解不出來時照舊 rc 2,不印。
3. **作弊比對指令**:`test-guard` 文字輸出在候選清單前印沒看提醒行(例:「提醒:這次改到 1 支 .cs 測試檔、2 支 .cs 正式碼,作弊比對只看 Kotlin/Java,沒比過它們」)並列出檔名;`--json` 多一個欄位 `unseen`(`{"files": [{"path", "kind": "test"|"main"}], "error": 原因或 null}`);rc 不變。
4. **推送判定**:
   - 判定那一步(`_codeloop_guard_verdict`,手上有專案根與範圍)呼叫共用判斷,三道各用自己的範圍與口徑各算一次,結果存在 `_codeloop_guard_verdict.last_unseen`(開頭跟其他 `last_*` 一起清空);整段包在既有判定式的同一種錯誤處理裡,任何例外只記成「算不出來」,不改 rc。
   - 放行小結(`_cl_say_ok_extras`)只讀 `last_unseen`,印一行沒看提醒行,三道各寫各的數(例:「提醒:沒看過的檔——選擇點 2 支 .cs、作弊比對 3 支 .cs、新增告警閘 2 支 .cs」;某道是 0 就不寫那道);算不出來印「提醒:沒看的檔算不出來(原因)」。
   - 新增告警閘那行:not-checked、env-unavailable、自動放行三種改成「提醒:」開頭;作弊比對有沒看的檔時,「作弊比對看過改動」改成「作弊比對看過 Kotlin/Java 的改動」(這一行在 clean 時仍會被轉印過濾濾掉,只給手跑與 CI 看完整輸出的人,使用者在推送時看到的是上面那行)。
5. **轉印守衛**:推送前掛鉤放行路徑的過濾樣式抽成一個具名變數(`_cl_ok_forward_re`,內容一字不改);一支測試從掛鉤檔讀這個變數,把放行小結的每一種沒看輸出(沒看提醒行、算不出來那行、新增告警閘 not-checked、env-unavailable、自動放行三種)丟進去,斷言都穿得過、每行不超過一百字。
6. **文件同步**:更新代碼審與推送手冊(`skills/lumos-project-notes/commands/06-代碼審與推送.md`)的 `choice-points`、`test-guard --json` 兩列,`_TG_LIMITS` 第一條補「其他語言的檔會在提醒裡講沒比過」;lands_in 各篇補一行對應。

## 不做

- 不擋推送(使用者裁定只提醒)。
- 推送前選擇點那一道(`_choice_push_round`,由規格閘推送前檢查呼叫)對沒有 kotlin-junit 平台的專案本來就不跑、不印;提醒統一由推送判定的放行小結給,不在那道另印,免得同一件事印兩次。
- 回合結束寫法檢查([[Systems/回合結束寫法檢查]])對 C# 一聲不吭:它不宣稱通過,留到總路線第 4 層補 C# 規則包時處理。
- 測試品質掃描、架構範本:已明說不支援(rc 2 或印出只收 android),不屬於靜默略過。
- 新增告警閘的檢查工具宣告(`.lumos/lint.json`)只涵蓋方案裡單一專案、缺檔案佔位:屬總路線第 1 層。
- 認得 C# 測試專案資料夾(`X.Tests/` 底下不帶 Tests 字尾的輔助檔):既有測試檔判法不認,這一層照它算成正式碼;補認法屬總路線第 1 層(風險分級認 C# 測試路徑那一項),一併改。
- 不改推送前掛鉤的轉印關鍵字(只把樣式抽成具名變數):新主檔配舊掛鉤、舊主檔配新掛鉤都照樣轉印「提醒」。

## 實務隱患

- 噪音:工具鏈本 repo 宣告 python、Android 專案宣告 kotlin-junit 加 java-junit 時,改到 `.py` 或 `.java` 舊碼的推送都會多一行沒看提醒——是事實,照印;一次推送最多一行。
- 沒有 `.lumos/lint.json` 的專案,新增告警閘那一格每次都會有數;同上,併在同一行。
- 推送判定的輸出很長,沒看提醒行照〈用詞〉不超過一百字;檔名只在 `choice-points`、`test-guard` 指令輸出列,推送小結只給計數。
- 錯誤處理:新判斷在指令與推送判定裡都不准讓 rc 變;git 讀失敗不回空(回空就是重現這份計劃要消滅的靜默),印「算不出來」。
- 效能:推送判定多三次 `git diff --numstat -z`(三道範圍不同,不共用),每次上限 20 秒;只讀檔名與行數,不讀內容。`_vendored_skip` 在改動含工具檔名時會讀那幾支檔的內容比指紋,這是既有行為。
- 守衛面:動到推送判定的放行小結與推送前掛鉤的轉印;判定結果與 rc 不變,改壞的後果是多印或少印提醒行,由條款 S3、S4 的兩支測試釘住。
- 已排除:金流:只改檢查工具的輸出文字,不碰任何付款或金額
- 已排除:對外送出:不呼叫外部服務,輸出只到本機終端
- 已排除:不可逆:不寫檔、不改帳;還原步驟見〈回退〉

REVISIT:2027-01-15 用 Android 實驗專案、LandmarkMember 與工具鏈本 repo 各推一次,量沒看提醒的行數與內容,太吵就收窄宣告的程式語言或口徑。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 沒檢查與通過分開回報 | pytest 退出碼 5「沒收集到測試」 | https://docs.pytest.org/en/stable/reference/exit-codes.html |
| 只提醒不擋 | 使用者裁定 | 使用者 2026-12-04:「只提醒，然後倉庫我沒權限了，你用本地的就好」 |
| 「提醒」字樣轉印 | 既有推送前掛鉤放行路徑的過濾 | `scripts/hooks/pre-push` |
| 盤點出的靜默略過 | 2026-12-04 LandmarkMember 複本實測 | [[Projects/CSharp後端平移總路線_計劃]] 〈實測盤點〉 |
| 宣告讀法要先看設定檔在不在 | `load_platforms` 沒設定時回 csharp-xunit 預設 | 實測 2026-12-04:讀 `load_platforms` 的無設定分支,回單一 csharp-xunit 條目 |
| 檔名一律用 `-z` 讀 | git 對非 ASCII 檔名預設加引號與八進位跳脫,腳本要用 `-z` 或關 quotePath | https://lore.kernel.org/git/xmqq35u9ax5j.fsf@gitster.g/t/ |
| 不認得的語言要講出來,不靜默略過 | SonarQube 不認得的副檔名預設忽略、記錄裡不一定寫,社群一再回報找不到原因 | https://community.sonarsource.com/t/ts-files-are-ignored/64369 |
| `X.Tests` 資料夾認法延後 | .NET 測試專案命名只是慣例,微軟文件說名稱任意 | https://learn.microsoft.com/dotnet/core/testing/unit-testing-best-practices |

## 驗收條款

- [S1] [scope:1,2] 當測試平台宣告 csharp-xunit、範圍改到 `.cs` 正式碼,`choice-points` 應 印沒看提醒行(含 `.cs` 與支數),rc 照舊;範圍同時改 `.kt` 與 `.cs` 而 ast-grep 不在時 應 先印這行再回 rc 3;git 讀不到時 應 印算不出來那行、不出 traceback;只改 `.kt` 的 kotlin-junit 專案 應 不印 [test:t_honest_choice_points_names_unseen_cs]
- [S2] [scope:1,3] 當測試平台宣告 csharp-xunit、範圍對 `.cs` 測試檔只刪一行斷言,`test-guard` 文字輸出 應 印沒看提醒行、`--json` 的 `unseen.files` 應 列出那支檔且標 test,rc 照舊;檔名含中文與空白時 應 照原樣列出 [test:t_honest_test_guard_names_unseen_cs]
- [S3] [scope:4] 當 C# 專案推送判定放行(含 `.lumos/lint.json` 不存在),放行小結 應 有一行沒看提醒行、三道各自的數與各自範圍算出的一致;改名與刪檔只算進作弊比對那一格;判定途中共用判斷丟例外時 應 印算不出來那行且 rc 仍是 0 [test:t_honest_code_loop_ok_names_unseen]
- [S4] [scope:4,5] 當推送判定放行,沒看提醒行、算不出來那行、新增告警閘 not-checked、env-unavailable、自動放行那行,每一行 應 穿得過推送前掛鉤 `_cl_ok_forward_re` 的樣式(從掛鉤檔讀)且不超過一百字 [test:t_honest_prepush_filter_passes_unchecked]
- [S5] [scope:1] 當設定檔不存在、最外層不是物件、`platforms` 是空物件、`test_profile` 是打錯的名字、`exts` 含非字串、或 JSON 壞掉,應 不印沒看提醒行且指令不出錯;宣告 kotlin-junit 加 maestro 的專案改 `.yaml` 應 不唸;原封不動的工具副本(測試裡造一個假清單項)應 不算沒看 [test:t_honest_unseen_needs_declaration]
- [S6] [scope:6] 當這次提交合併,代碼審與推送手冊的 `choice-points`、`test-guard --json` 兩列與 `_TG_LIMITS` 第一條 應 提到沒看提醒 [manual:推送前 grep 手冊與 _TG_LIMITS 有「沒看」或「沒比過」字樣]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 宣告 csharp-xunit;範圍改一支 `Svc/Foo.cs`(加一行 `if (a >= b)`) | 輸出含「提醒:」「1 支 .cs」「選擇點只看 Kotlin」;rc 0 | 實測 2026-12-04:複本上同樣改動回「改到的行 0」、rc 0 |
| S1 | 宣告 kotlin-junit 加 csharp-xunit;範圍改 `A.kt` 與 `Svc/Foo.cs`,PATH 沒有 ast-grep | 先有沒看提醒行,再回 rc 3 | 審查 r1 邊界席:只改 `.cs` 時不跑 ast-grep,要同時改 `.kt` 才走得到 rc 3 |
| S1 | 宣告 kotlin-junit;範圍只改 `.kt` | 不出現「沒看過」字樣 | 本計劃〈用詞〉宣告的程式語言 |
| S2 | 宣告 csharp-xunit;範圍對 `X.Tests/FooTests.cs` 刪一行 `Assert.Equal` | 文字輸出含「提醒:」「1 支 .cs 測試檔」;`--json` 的 `unseen.files` 含該檔、標 test;rc 0 | 實測 2026-12-04:複本上刪斷言回 0 條、rc 0 |
| S3 | C# 專案、沒有 `.lumos/lint.json`、範圍改 `.cs`,推送判定放行 | 有「提醒:沒看過的檔」開頭且含「.cs」的一行 | 審查 r1 前掃:no-config 時放行小結整段不印 |
| S3 | 同上,共用判斷被換成會丟例外的替身 | 有「提醒:沒看的檔算不出來」一行;rc 0 | 審查 r1 資源席:新段沒有錯誤處理會把放行翻成擋下 |
| S4 | 放行小結含新增告警閘 not-checked 那一行 | 那一行經掛鉤樣式過濾後仍在 | 實測 2026-12-04:該行被過濾吞掉 |
| S5 | 沒有 `.lumos/config.json`;範圍改 `.cs` | 不出現「沒看過」字樣、rc 照舊 | 本計劃〈用詞〉測試平台宣告 |
| S5 | `test_profile` 寫成 `csharp-xunitt`;範圍改 `.cs` | 不出現「沒看過」字樣 | 審查 r1 正確性席:打錯名字會被 `load_platforms` 靜默改成 csharp-xunit |
| S5 | 宣告 kotlin-junit 與 maestro;範圍改 `flows/a.yaml` | 不出現「沒看過」字樣 | 本計劃〈用詞〉宣告的程式語言 |
| S6 | 合併後 grep 代碼審與推送手冊和 `_TG_LIMITS` | 兩處都有「沒看」或「沒比過」字樣 | 審查 r1 整合席:手冊與限制清單沒跟上會讓接手的人讀到過時宣稱 |

## 回退

還原功能提交,再照順序做兩件事:改過測試總檔,所以要重簽測試檔錨點(`lumos anchor approve`,要使用者在對話裡核可);還原提交改到 `scripts/lumos`,推送前若判 tier high 要重跑一次代碼審留痕。程式行為只是少印提醒行、`test-guard --json` 少一個欄位(沒有任何程式讀這個欄位);沒有寫檔或寫帳,不留其他殘局。推送前掛鉤只抽了具名變數、關鍵字沒變,新舊版本混用都照樣轉印。

## 天花板

- 只看副檔名,不看檔案內容;宣告錯語言時照錯的宣告唸。
- 沒有測試平台宣告的專案不唸(維持現狀的靜默)。
- 推送前選擇點那一道本身仍不印(見〈不做〉),靠推送判定的放行小結補。
- `X.Tests/` 底下不帶 Tests 字尾的輔助檔算成正式碼,計數會偏(見〈不做〉)。

## 審計修正紀錄

- 前掃(2026-12-04):第 4 類語意命中 9 條、第 3 類 3 條、第 1 類 6 條全部修進真檔,逐條修改前→後在卷證 `governance/review-reports/CSharp誠實層-沒檢查要講/r1-intake.md`。
- r1(2026-12-04,6 席含架構對齊):36 條報告去重成 10 組/blocking 16 條(各席總結句加總)/全部折入或附理由放行,詳見 `governance/review-reports/CSharp誠實層-沒檢查要講/r1-intake.md`。
