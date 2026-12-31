---
type: project
status: done
created: 2026-12-04
updated: 2026-12-04
tags:
  - type/project
  - status/done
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
decisions:
  - content: 沒有測試平台宣告時,列出選擇點改成講幾支沒查;判定小結與作弊比對照舊不唸。詳見 [[Projects/CSharp選擇點回指_計劃]] 2027-01-01 那筆決策
    id: d1
    context: 原裁定:沒有測試平台宣告的專案一律不判、不唸(〈用詞〉測試平台宣告、S5、〈天花板〉);找不到主人裁過這一點的紀錄,是當時寫計劃的 AI 定的
    why_chosen: 主人的完成條件是「工具沒查就說沒查」;怎麼退回寫在那筆決策。Oreo 代裁,待主人複核
    decided: 2027-01-01
    valid: true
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
- **新增告警閘**:`lint-new`,推送前只擋這次新增告警的那道。跟「沒看」有關的狀態:not-checked(宣告的檢查一條都沒跑到)、env-unavailable(工具跑不動;「自動放行並記帳」是這個狀態那一行裡的一段,不是另一種狀態)、no-config(專案沒宣告任何檢查工具)、no-files(這次改到的副檔名沒有對應的檢查工具);off 是使用者刻意關掉(設定、`LUMOS_SKIP_LINT_NEW=1` 或放寬),不算。
- **只認特定語言的檢查**:這一批三道,各自認得的副檔名都從具名常數讀(範圍 1 抽出):選擇點讀 `_KT_SIT_EXTS`(現在 `.kt`)、作弊比對讀 `_TG_SRC_EXTS`(現在 `.kt`、`.java`)、新增告警閘看 `.lumos/lint.json` 宣告過檢查工具的副檔名(對應沿用 `_lint_new_cmd_targets`)。
- **測試平台宣告**:新判斷自己讀 `.lumos/config.json` 一次,下面兩件事都成立才算有宣告:JSON 最外層是物件;`platforms` 是非空物件時每個平台的 profile 名都在 `TEST_PROFILES` 裡,`platforms` 沒有或是空物件時 `test_profile` 是 `TEST_PROFILES` 裡的名字(空物件時工具其他地方照 `test_profile` 走,這裡跟它一致)。成立後把這份物件交給 `load_platforms(root, cfg=那份物件)` 取每個平台 profile 的 `exts`(含設定檔的 `exts` 覆蓋);呼叫當下把它印到 stderr 的提醒收起來丟掉(`contextlib.redirect_stderr`),那些提醒照舊由原本讀設定的地方印。任何一步不成立或丟任何例外 → 不判、不唸、不讓指令出錯。不直接看 `load_platforms` 的回傳判「有沒有宣告」,因為沒設定、打錯 profile 名時它回 csharp-xunit 預設。
- **宣告的程式語言**:測試平台宣告裡 profile 的 `exts`,扣掉 profile 帶 `test_tool: True` 屬性的(範圍 1 替 maestro、playwright 加上;別名照它指向的那份)。副檔名取最後一個點之後、轉小寫再補點號,同 `_testmap_ext` 的取法(`Foo.CS` 算 `.cs`)。
- **改動清單**:沿用小改動閘的 `_sc_changed_files`(`--numstat -z`、`core.quotePath=false`,中文、空白、換行檔名照原樣,改名有新舊兩個路徑,二進位檔有標記),加一個關鍵字參數 `deadline=None`(預設不設時限,既有兩個呼叫端不變);有截止時間時 git 只拿剩下的秒數,剩下 ≤0 就不呼叫、直接回 `(None, "逾時")`,`subprocess.TimeoutExpired` 在函式裡接住、同樣回 `(None, "逾時")`。改名偵測跟使用者的 git `diff.renames` 設定走(函式不帶 `-M`,不改它),關掉時同一個改名算成一刪一加。簿記檔照它原本的過濾不算。
- **終點檔案清單**:範圍終點的檔案清單(走既有的 `_nodehome_list`,即 `git ls-tree -r -z --full-tree`),跟改動清單共用同一個截止時間。用途兩個:路徑不在清單裡就是被刪(二進位檔被刪也靠這個認);測試檔判法的版面取「終點清單加上改動清單裡的所有路徑」(被刪的測試專案也找得到它的資料夾)。
- **測試檔判法**:沿用選擇點那道的 `_choice_is_test`(它包含 `_nodehome_is_test` 再多認幾種測試資料夾),版面照上一條;兩道用同一套,不另加檔名規則。
- **沒看的檔**(都排除原封不動的工具副本:`_vendored_skip(root, 範圍, paths=改動清單的路徑)`,只在改動含工具檔名時才讀工具檔;副檔名屬於宣告的程式語言、但不在那道認得的副檔名裡;改名一律看新路徑):
  - 選擇點:終點還在、**有增行**(新增行數大於 0,或二進位)、不是測試檔、不在 `choice.skip_dirs` 的檔。
  - 作弊比對:**有任何改動**(新增、修改、刪除、改名)的檔;指令輸出把測試檔與正式碼分開計數。
  - 新增告警閘:終點還在、有增行、而且 `.lumos/lint.json` 沒有任何檢查工具對應那個副檔名的檔;那道沒跑或是 off 時不算。
  - 只改名不改內容(0/0)只算進作弊比對;改名又改內容三格都算。
- **沒看提醒行**:一行「提醒:」開頭的字串;副檔名先經 `_kill_esc` 跳脫,超過三種副檔名寫成「.cs 等 4 種」;不列檔名。**算不出來那行**:「提醒:沒看的檔算不出來(原因)」,原因只用共用判斷自己產生的短字(「git 讀不到」「逾時」「例外 <例外類名>」,類名截到 30 字),不轉印 git 範圍或 stderr。這兩種行是本計劃新加的,每行不超過一百字;新增告警閘既有的行只改開頭,不套這個上限。

## 範圍

1. **共用判斷與常數**:
   - 新函式 `_unseen_files(rr, rng, seen_exts, mode, deadline, memo=None)`(`mode` 是 `"adds"` 或 `"any"`,依〈用詞〉沒看的檔的口徑;`memo` 是推送判定三格共用的 dict,宣告與共用材料只算一次)回 `None`(宣告不成立)或 `{"files": [(路徑, 副檔名, "test"|"main")], "error": None|原因, "skip_dirs": 選擇點那格要排除的資料夾}`;讀宣告、取改動清單、終點檔案清單、判測試檔都照〈用詞〉。截止時間進門就已過 → 不呼叫 git,回 error「逾時」;任何例外 → 回 error「例外 <類名>」,不往外丟。這支函式的家是 [[Systems/pitfalls-code-loop]]。
   - 把字面值抽成常數、行為不變:`_kt_sit_hunks` 的 `"*.kt"` 路徑篩選改由 `_KT_SIT_EXTS = (".kt",)` 產生;`_tg_kind` 的 `(".kt", ".java")` 改讀 `_TG_SRC_EXTS`。誠實層只讀這兩個常數,不另抄;test-guard 內嵌測試路徑的副檔名檢查也改讀 `_TG_SRC_EXTS`。常數是那道「已認得」的宣告,不是開關:作弊比對的差異取法、切函式與斷言判讀,選擇點的 ast-grep 規則都只認原本的語言,只改常數會讓提醒消失、卻沒有真的比(代碼審 r1 通才席)。要讓某道認得 `.cs`,先替那道做出 C# 的比對,最後才改常數,提醒這時才該消失。
   - `TEST_PROFILES` 的 maestro、playwright 加 `test_tool: True`。
2. **選擇點指令**:`choice-points` 解出範圍(`_choice_range`)後、在型錄與 ast-grep 檢查之前,先呼叫共用判斷(`seen_exts=_KT_SIT_EXTS`、`mode="adds"`、截止時間 `_UNSEEN_BUDGET` 秒);有沒看的檔就印沒看提醒行(例:「提醒:這次改到 2 支 .cs 正式碼,選擇點只看 Kotlin,沒看過它們」),算不出來就印算不出來那行。rc 一律不變;範圍解不出來時照舊 rc 2,不印。
3. **作弊比對指令**:`test-guard` 用它自己的範圍(`_tg_start` 起點到終點)呼叫共用判斷(`seen_exts=_TG_SRC_EXTS`、`mode="any"`);文字輸出在候選清單前印沒看提醒行(例:「提醒:這次改到 1 支 .cs 測試檔、2 支 .cs 正式碼,作弊比對只看 Kotlin/Java,沒比過它們」),再逐行列檔名(經 `_kill_esc`;最多 `_UNSEEN_LIST_MAX = 20` 支,其餘一行「另 N 支」,提醒行的支數照算全部);`--json` 多一個欄位 `unseen`(`{"files": [{"path", "kind": "test"|"main"}], "error": 原因或 null}`,`path` 是原字串、不跳脫);rc 不變。
4. **推送判定**:
   - `_codeloop_guard_verdict` 開頭跟其他 `last_*` 一起把 `last_unseen` 清成 None。`mech_only`(代碼審通過前只跑兩道)不算、不印。
   - **算在單一出口**:判定函式所有 return 都經過 `_CodeloopKg.fin`;`_CodeloopKg` 多一個收尾掛勾,判定函式建好它之後設上;`fin` 得出的結果是放行(`blocked` 為假)時呼叫一次,擋下時不算。這樣取不到 HEAD、算不出 merge-base、新分支首推換不到起點、pitfalls 失敗這幾條放行早退都照樣會算;沒有本分支自己的改動的兩條(不帶範圍而 merge-base 等於 HEAD、分支頂端已在主線上)不算、不印,因為沒有檔要講沒看(代碼審 r1 邊界席、r2 正確性席)。
   - **三格共用一個範圍**:範圍用表態與盲判共用的 `_codeloop_disp_range(repo_root, marker_branch, marker_sha, diff_range)`(本分支自己的改動;`diff_range` 取收尾當下的值,新分支首推已換成真起點時就用換過的);它回「頂端已在主線」→ 沒有改動、不印;取不到 HEAD → 算不出來(「取不到 HEAD」);範圍起點還是 40 個 0 → 算不出來(「git 讀不到」)。宣告、改動清單、終點檔案清單(走既有的 `_nodehome_list`)、原封不動的工具副本只算一次(三格傳同一個 memo 給共用判斷,不用程序層的全域快取),三格從同一份材料照各自的副檔名與口徑篩;推主線本身、merge-base 就是 HEAD 那條放行早退沒有本分支自己的改動,不算、不印(代碼審 r1 邊界席);整段共用一個截止時間 `_UNSEEN_BUDGET = 20.0` 秒(同 `_DISP_BUDGET` 的寫法)。這個範圍跟選擇點推送那道(分岔點起)、作弊比對(分岔點起)是同一類起點、算法不同,所以提醒寫「這個分支改到的」,不宣稱是哪一道的精確範圍。
   - **新增告警閘那格**讀收尾當下的 `last_lint_new`:是 None(那道沒跑)或狀態 off → 那格不算。
   - **錯誤處理照 `last_arch`**:任何例外只記成算不出來的文字,不呼叫 `_gate_failopen`、不寫治理帳、不改 rc。
   - 放行小結(`_cl_say_ok_extras`)只讀 `last_unseen`,印一行沒看提醒行,三格各寫各的數、不分測試與正式碼(例:「提醒:這個分支改到、沒被看過的檔——選擇點 2 支 .cs、作弊比對 3 支 .cs、新增告警閘 2 支 .cs」;某格是 0 就不寫那格);算不出來印算不出來那行。
   - 新增告警閘那行:not-checked、env-unavailable 兩種改成「提醒:」開頭(自動放行併在 env-unavailable 那行裡,一起轉印);「作弊比對看過改動」一律改成「作弊比對看過 Kotlin/Java 的改動」(它本來就只看這兩種,這句永遠成立;clean 時這一行照舊被轉印過濾濾掉)。
5. **轉印守衛**:推送前掛鉤放行路徑的過濾樣式抽成一個具名變數 `_cl_ok_forward_re`(內容一字不改),定義在檔頭 path-clean 那段之後、任何條件分支之前(掛鉤開了 `set -u`,每條路徑都要有值);放行轉印那一處改用這個變數。一支測試從掛鉤檔讀這個變數,把放行小結的沒看提醒行、算不出來那行(用最長的原因)、新增告警閘 not-checked 與 env-unavailable(含自動放行那段)兩種行丟進去,斷言都穿得過;新加的兩種行另外斷言不超過一百字。
6. **文件同步**:
   - 代碼審與推送手冊(`skills/lumos-project-notes/commands/06-代碼審與推送.md`):`choice-points` 那列補「宣告的程式語言裡選擇點看不懂的檔會印沒看提醒」;提到 `test-guard --json` 的那列補 `unseen` 欄位。
   - 代碼審迴圈手冊(`skills/lumos-code-loop/SKILL.md`)提到「改動選擇點(Kotlin 專案……)」那句,補「其他語言印沒看提醒」。
   - `_TG_LIMITS` 第一條補「其他語言的檔會在提醒裡講沒比過」。
   - lands_in 四篇各一行:[[Systems/pitfalls-code-loop]] 寫共用判斷與 `last_unseen` 為什麼算在單一出口、用單一範圍;[[Systems/test-guard]] 寫 `unseen` 欄位;[[Systems/規格閘]] 寫 `choice-points` 的提醒與 `_KT_SIT_EXTS`;[[Systems/bound-tests-gate]] 寫 `_cl_ok_forward_re` 為什麼抽成變數、由哪支測試守。

## 不做

- 不擋推送(使用者裁定只提醒)。
- 推送前選擇點那一道(`_choice_push_round`,由規格閘推送前檢查呼叫)對沒有 kotlin-junit 平台的專案本來就不跑、不印;提醒統一由推送判定的放行小結給,不在那道另印,免得同一件事印兩次。
- 回合結束寫法檢查([[Systems/回合結束寫法檢查]])對 C# 一聲不吭:它不宣稱通過,留到總路線第 4 層補 C# 規則包時處理。
- 測試品質掃描、架構範本:已明說不支援(rc 2 或印出只收 android),不屬於靜默略過。
- 新增告警閘的檢查工具宣告(`.lumos/lint.json`)只涵蓋方案裡單一專案、缺檔案佔位:屬總路線第 1 層。
- 認得 C# 測試命名的其他寫法(單數 `FooTest.cs`、`X.Tests/` 底下不帶 Tests 字尾又找不到對應資料夾的輔助檔):既有測試檔判法不認,這一層照它算成正式碼;補認法屬總路線第 1 層(風險分級認 C# 測試路徑那一項),一併改。
- 不改推送前掛鉤的轉印關鍵字(只把樣式抽成具名變數):新主檔配舊掛鉤、舊主檔配新掛鉤都照樣轉印「提醒」。tag 路徑那道另有一條含「沿用結果」的過濾,跟放行小結無關,不動。
- 宣告讀工作目錄的設定檔,不讀被推送版本:跟 `load_platforms` 與合約測試閘一致;選擇點讀範圍起點那一版是為了防被推送的提交自己改設定繞過擋下,這裡只提醒、沒有繞過的動機。

## 實務隱患

- 噪音:工具鏈本 repo 宣告 python、Android 專案宣告 kotlin-junit 加 java-junit 時,改到 `.py` 或 `.java` 舊碼的推送都會多一行沒看提醒——是事實,照印;一次推送最多一行。
- 沒有 `.lumos/lint.json` 的專案,新增告警閘那一格每次都會有數;同上,併在同一行。
- 推送判定的輸出很長:新加的兩種行照〈用詞〉不超過一百字;檔名只在 `choice-points`、`test-guard` 指令輸出列,推送小結只給計數。
- 錯誤處理:新判斷在指令與推送判定裡都不准讓 rc 變;git 讀失敗不回空(回空就是重現這份計劃要消滅的靜默),印算不出來那行。
- 效能:推送判定放行時多三支 git(merge-base 一支在 `_codeloop_disp_range` 裡、`--numstat -z` 一支、`ls-tree` 一支),共用 20 秒截止時間;擋下時不算。`_vendored_skip` 帶 `paths`,改動不含工具檔名就不讀工具檔。
- 守衛面:動到推送判定的放行小結與推送前掛鉤的轉印;判定結果與 rc 不變,改壞的後果是多印或少印提醒行,由條款 S3、S4 的兩支測試釘住。推送前掛鉤與測試總檔都是錨點檔,實作時要 `lumos anchor approve`(見〈回退〉)。
- 已排除:金流:只改檢查工具的輸出文字,不碰任何付款或金額
- 已排除:對外送出:不呼叫外部服務,輸出只到本機終端
- 已排除:不可逆:執行時不寫檔、不改帳;實作時唯一的寫帳是錨點簽章,跟功能同一個提交,還原步驟見〈回退〉

REVISIT:2027-01-15 用 Android 實驗專案、LandmarkMember 與工具鏈本 repo 各推一次,量沒看提醒的行數與內容,太吵就收窄宣告的程式語言或口徑。

REVISIT:2027-01-15 查 LandmarkMember 與 Android 實驗專案的 `.lumos/config.json` 有沒有測試平台宣告;沒有的專案這一層整個不起作用,要改成從檔案副檔名或 `.lumos/lint.json` 推斷宣告的程式語言。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 沒檢查與通過分開回報 | pytest 退出碼 5「沒收集到測試」 | https://docs.pytest.org/en/stable/reference/exit-codes.html |
| 只提醒不擋 | 使用者裁定 | 使用者 2026-12-04:「只提醒，然後倉庫我沒權限了，你用本地的就好」 |
| 「提醒」字樣轉印 | 既有推送前掛鉤放行路徑的過濾 | `scripts/hooks/pre-push` |
| 盤點出的靜默略過 | 2026-12-04 LandmarkMember 複本實測 | [[Projects/CSharp後端平移總路線_計劃]] 〈實測盤點〉 |
| 宣告讀法要先看設定檔在不在 | `load_platforms` 沒設定時回 csharp-xunit 預設;空 `platforms` 加 `test_profile` 回 test_profile | 實測 2026-12-04:`load_platforms(root, cfg={"platforms":{}, "test_profile":"kotlin-junit"})` 回 kotlin-junit |
| 檔名一律用 `-z` 讀 | git 對非 ASCII 檔名預設加引號與八進位跳脫,腳本要用 `-z` 或關 quotePath | https://lore.kernel.org/git/xmqq35u9ax5j.fsf@gitster.g/t/ |
| 不認得的語言要講出來,不靜默略過 | SonarQube 不認得的副檔名預設忽略、記錄裡不一定寫,社群一再回報找不到原因 | https://community.sonarsource.com/t/ts-files-are-ignored/64369 |
| `X.Tests` 資料夾認法延後 | .NET 測試專案命名只是慣例,微軟文件說名稱任意 | https://learn.microsoft.com/dotnet/core/testing/unit-testing-best-practices |
| 一個截止時間、每次給剩餘秒數 | CPython subprocess 用絕對截止時間算剩餘時間;剩餘恰為 0 要當逾時 | https://github.com/python/cpython/issues/142195 |
| 截止時間傳到讀設定與讀工具副本的每一層 git(算範圍那步沿用表態與盲判共用的既有上限,見審計修正紀錄 r4) | Go context 的衍生期限只會縮短、gRPC 把截止時間換算成剩餘秒數傳給下游,不重新起算 | https://go.dev/src/context/context.go 、https://grpc.io/docs/guides/deadlines/ |
| 人看的清單設上限、機器格式全列 | 同類 CLI 固定上限加一行「and N more」,完整清單走機器格式 | https://docs.rs/crate/fallow-cli/2.27.5/source/src/report/human/check.rs 、https://rolfedh.github.io/aditi/blog/2025/08/29/1425-improved-file-list-handling |
| 算在單一出口、不寫帳 | 判定函式既有的單一收尾 `_fin` 與 `last_arch` 只記文字不寫帳 | `scripts/lumos` 的 `_codeloop_guard_verdict` |

## 驗收條款

- [S1] [scope:1,2] 當測試平台宣告 csharp-xunit、範圍改到 `.cs` 正式碼,`choice-points` 應 印沒看提醒行(含 `.cs` 與支數),rc 照舊;範圍同時改 `.kt`(加一行含選擇點樣式的 `if (a >= b)`)與 `.cs` 而 ast-grep 不在時 應 先印這行再回 rc 3;git 讀不到時 應 印算不出來那行、不出 traceback;只改 `.kt` 的 kotlin-junit 專案 應 不印 [test:t_honest_choice_points_names_unseen_cs]
- [S2] [scope:1,3] 當測試平台宣告 csharp-xunit、範圍對 `.cs` 測試檔只刪一行斷言,`test-guard` 文字輸出 應 印沒看提醒行、`--json` 的 `unseen.files` 應 列出那支檔且標 test,rc 照舊;檔名含中文與空白時文字輸出 應 照原樣列出、含控制字元時 應 經跳脫;測試把 `_TG_SRC_EXTS` 換成含 `.cs` 時 應 不再唸那支檔;沒看的檔超過上限時文字輸出 應 只逐行列到上限再一行「另 N 支」、`--json` 應 照列全部 [test:t_honest_test_guard_names_unseen_cs,t_honest_test_guard_unseen_list_capped](2026-12-21 起 C# 改由逐檔判法、常數不動:有測試屬性的 .cs 不再列,見 [[Projects/CSharp測試比對第二版_計劃]])
- [S3] [scope:4] 當 C# 專案推送判定放行(含 `.lumos/lint.json` 不存在、pitfalls 失敗走放行早退),放行小結 應 有一行沒看提醒行;純改名的 `.cs` 只算進作弊比對那一格;被刪的二進位 `.cs` 應 不算進選擇點與新增告警閘;共用判斷丟例外時 應 印算不出來那行、rc 仍是 0、治理帳不多一筆;截止時間已過時 應 印算不出來(逾時)且不呼叫 git;推主線本身、merge-base 就是 HEAD 時 應 不印沒看提醒行也不印算不出來;新增告警閘狀態 off 時 應 不算那一格;只跑兩道時 應 不算 [test:t_honest_code_loop_ok_names_unseen,t_honest_unseen_step_edges](2026-12-21 起 C# 改由逐檔判法、常數不動:有測試屬性的 .cs 不再列,見 [[Projects/CSharp測試比對第二版_計劃]])
- [S4] [scope:4,5] 當推送判定放行,沒看提醒行、算不出來那行(原因取最長的)、新增告警閘 not-checked 與 env-unavailable(含自動放行那段)那兩種行,每一行 應 穿得過推送前掛鉤 `_cl_ok_forward_re` 的樣式(從掛鉤檔讀);新加的兩種行 應 不超過一百字 [test:t_honest_prepush_filter_passes_unchecked]
- [S5] [scope:1] 當設定檔不存在、最外層不是物件、`platforms` 非空而 profile 名打錯、`test_profile` 是打錯的名字、`exts` 含非字串、或 JSON 壞掉,應 不印沒看提醒行且指令不出錯;`platforms` 是空物件而 `test_profile` 是 csharp-xunit 時 應 照常唸;某平台 `root` 指向不存在的目錄時 應 不多印 ⚠ 行;宣告 kotlin-junit 加 maestro 的專案改 `.yaml` 應 不唸;原封不動的工具副本(測試裡造一個假清單項)應 不算沒看 [test:t_honest_unseen_needs_declaration]
- [S6] [scope:6] 當這次提交合併,代碼審與推送手冊、代碼審迴圈手冊與 `_TG_LIMITS` 應 提到沒看提醒 [manual:推送前跑三個 grep:代碼審與推送手冊含 unseen、代碼審迴圈手冊含 沒看提醒、scripts/lumos 的 _TG_LIMITS 那段含 沒比過;改動前三者都是 0 筆]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 宣告 csharp-xunit;範圍改一支 `Svc/Foo.cs`(加一行 `if (a >= b)`) | 輸出含「提醒:」「1 支 .cs」「選擇點只看 Kotlin」;rc 0 | 實測 2026-12-04:複本上同樣改動回「改到的行 0」、rc 0 |
| S1 | 宣告 kotlin-junit 加 csharp-xunit;範圍給 `A.kt` 加一行 `if (a >= b)`、改 `Svc/Foo.cs`,PATH 沒有 ast-grep | 先有沒看提醒行,再回 rc 3 | 審查 r1 邊界席與 r2 正確性席:`.kt` 增行要命中選擇點樣式才走到 ast-grep |
| S1 | 宣告 kotlin-junit;範圍只改 `.kt` | 不出現「沒看過」字樣 | 本計劃〈用詞〉宣告的程式語言 |
| S2 | 宣告 csharp-xunit;範圍對 `X.Tests/FooTests.cs` 刪一行 `Assert.Equal` | 文字輸出含「提醒:」「1 支 .cs 測試檔」;`--json` 的 `unseen.files` 含該檔、標 test;rc 0 | 實測 2026-12-04:複本上刪斷言回 0 條、rc 0 |
| S2 | 同上,但測試把 `_TG_SRC_EXTS` 換成 `(".kt", ".java", ".cs")` | 不出現沒看提醒行 | 審查 r2 架構對齊席:副檔名要單一來源 |
| S3 | C# 專案、沒有 `.lumos/lint.json`、範圍改 `.cs`,推送判定放行 | 有「提醒:」開頭、含「.cs」與「選擇點」的一行 | 審查 r1 前掃:no-config 時放行小結整段不印 |
| S3 | 同上,但 pitfalls 子程序回非零(走放行早退) | 照樣有那一行;rc 0 | 審查 r2 正確性、邊界、整合三席:早退路徑漏印 |
| S3 | 範圍把 `Svc/A.cs` 純改名成 `Svc/B.cs`,另刪一支被標成二進位的 `Gen/Blob.cs` | 作弊比對那格 2 支;選擇點與新增告警閘那格不出現 | 審查 r2 邊界席:二進位被刪看不出刪除 |
| S3 | 共用判斷被換成會丟例外的替身 | 有「提醒:沒看的檔算不出來」一行;rc 0;治理帳行數不變 | 審查 r1 資源席、r2 整合席:不能翻成擋下、不能寫帳 |
| S2 | 範圍對 25 支 `.cs` 測試檔各刪一行斷言 | 提醒行「25 支 .cs 測試檔」;文字輸出逐行列 20 支、再一行「另 5 支」;`--json` 的 `unseen.files` 25 筆 | 代碼審 r1 資源席、邊界席:清單沒有上限 |
| S3 | 截止時間給已過的時間點 | 算不出來那行含「逾時」;測試替身記錄的 git 呼叫次數為 0 | 審查 r2 資源席:逾時路徑沒有測試 |
| S3 | 在主線上推主線本身、不帶範圍,merge-base 就是 HEAD | 不出現沒看提醒行,也不出現「算不出來」 | 代碼審 r1 邊界席:原本印「算不出來(git 讀不到)」 |
| S3 | 新增告警閘狀態 off / clean,範圍改一支 `.cs` | off 時三格沒有新增告警閘;clean 時那格列出那支檔 | 代碼審 r1 通才席:拿掉 off 判斷沒有測試會紅 |
| S3 | 分支頂端已在主線(主線快轉到分支頂端),帶明確範圍 | 不出現沒看提醒行,也不出現「算不出來」 | 代碼審 r2 正確性席:原本印「算不出來(git 讀不到)」 |
| S3 | 起點版本設定有 `choice.skip_dirs: app/src/gen`;範圍改 `app/src/gen/A.cs`、`app/src/main/B.cs` | 選擇點那格只有 B.cs;作弊比對那格兩支都有 | 代碼審 r2 整合席:skip_dirs 沒有案例 |
| S3 | 起點版本設定沒有 skip_dirs,分支自己在設定加 `app/src/gen`;範圍改同上兩支 | 選擇點那格兩支都有(跟選擇點一樣讀可信版本) | 代碼審 r3 架構對齊席:原本讀工作目錄,支數跟選擇點實際略過的對不上 |
| S3 | 消費專案改 `scripts/lumos` 與一支 `.cs`;讀工具副本的每支 git 被替身拖慢 0.3 秒,預算 1.5 秒 | 每支 git 單次上限不超過 1.5 秒、讀到預算用完就停、整段回「逾時」 | 代碼審 r3 資源席:實測慢 git 跑 75.8 秒才回 |
| S3 | 從 git 版本讀 JSON 設定,呼叫端沒給截止時間 | 單次上限照舊用 git 包裝的預設(20 秒),不被 timeout 參數縮短;有給截止時間才取剩餘秒數與 timeout 的較小者 | 代碼審 r4 正確性、邊界、整合、通才、架構對齊五席:r3 修補把沒給截止時間的上限從 20 秒縮成 10 秒 |
| S3 | 新分支第一次推(範圍起點全零),找不到主線分支;範圍改 `Svc/Foo.cs` | 放行;沒看提醒照判定函式換過起點的範圍算,選擇點那格列出 Foo.cs,不印算不出來 | 推送前全套 t_slim_gen 紅後,修掛勾寫法時變異發現換起點前後的範圍沒有案例 |
| S2 | 範圍對剛好 20 支 `.cs` 測試檔各刪一行斷言 | 逐行列 20 支、不出現「另 N 支」 | 代碼審 r2 邊界席:剛好上限沒有案例 |
| S4 | 放行小結含新增告警閘 not-checked 那一行 | 那一行經掛鉤樣式過濾後仍在 | 實測 2026-12-04:該行被過濾吞掉 |
| S4 | 算不出來那行,原因是 30 字的例外類名 | 穿得過樣式;整行不超過一百字 | 審查 r2 正確性、邊界席:原因帶兩個完整 sha 會超過 |
| S5 | 沒有 `.lumos/config.json`;範圍改 `.cs` | 不出現「沒看過」字樣、rc 照舊 | 本計劃〈用詞〉測試平台宣告 |
| S5 | `test_profile` 寫成 `csharp-xunitt`;範圍改 `.cs` | 不出現「沒看過」字樣 | 審查 r1 正確性席:打錯名字會被 `load_platforms` 靜默改成 csharp-xunit |
| S5 | `{"platforms": {}, "test_profile": "csharp-xunit"}`;範圍改 `.cs` | 出現沒看提醒行 | 審查 r2 正確性席:實測空 `platforms` 時工具照 `test_profile` 走 |
| S5 | 宣告 kotlin-junit 與 maestro;範圍改 `flows/a.yaml` | 不出現「沒看過」字樣 | 本計劃〈用詞〉宣告的程式語言 |
| S6 | 合併後跑三個 grep | 三者各至少 1 筆 | 審查 r2 邊界席:原寫法改動前就命中「沒看過表態」 |

## 回退

計劃筆記、lands_in 四篇、兩份手冊、`scripts/lumos`、推送前掛鉤、測試總檔與錨點基準(`governance/anchor-baseline.json`)照提交規範壓成同一個功能提交(設計審期間的本機提交推之前併進去)。要撤回就還原整個功能提交:錨點基準跟兩支錨點檔一起回到舊值,不用重簽;計劃筆記一起消失,不留指向不存在測試的 `[test:]`。還原提交改到 `scripts/lumos` 與推送前掛鉤,推送前判 tier high 要重跑一次代碼審留痕。不支援只還原一部分;真要只拿掉推送判定那段,改用新提交把 `_cl_say_ok_extras` 讀 `last_unseen` 那幾行刪掉,計劃與條款照舊。程式行為上還原只是少印提醒行、`test-guard --json` 少一個欄位(沒有任何程式讀這個欄位);執行時不寫檔或寫帳。消費專案已複製的新版掛鉤留著無害:關鍵字沒變,新舊主檔都照樣轉印。

## 天花板

- 只看副檔名,不看檔案內容;宣告錯語言時照錯的宣告唸。
- 沒有測試平台宣告的專案不唸(見上面第二條 REVISIT)。(2027-01-01 起:列出選擇點會講幾支沒查,判定小結照舊不唸;原因與怎麼退回看同一天那筆決策)
- 推送前選擇點那一道本身仍不印(見〈不做〉),靠推送判定的放行小結補。
- 推送小結的範圍是「這個分支自己的改動」,跟選擇點、作弊比對各自的精確範圍可能差在分岔點的算法,計數可能差幾支。
- 單數 `FooTest.cs` 與找不到對應資料夾的測試輔助檔算成正式碼,計數會偏(見〈不做〉)。

## 合約候選

候選不等於已標;實作後照 `guard scaffold → bind → audit` 決定要不要蓋章,不確定就不標。

- 推送判定放行時,宣告的程式語言裡有檔沒被只認特定語言的檢查看過,放行小結一定有一行穿得過推送前掛鉤轉印樣式的「提醒:」行(含所有放行早退路徑;沒有本分支自己的改動時沒有檔要講,不印);改壞的後果就是回到靜默放行。
- 新判斷不改任何指令與推送判定的 rc,也不寫治理帳。
- 誠實層認得的副檔名跟各道自己的判斷讀同一個常數(`_KT_SIT_EXTS`、`_TG_SRC_EXTS`),不另抄;常數只在那道真的做出新語言的比對之後才改。C# 例外:作弊比對改由逐檔判法(有測試屬性的 .cs 才比,[[Projects/CSharp測試比對第二版_計劃]]),`_TG_SRC_EXTS` 不動,誠實層另用 `_tg_text_compared` 扣掉比過的。

## 審計修正紀錄

- 前掃(2026-12-04):第 4 類語意命中 9 條、第 3 類 3 條、第 1 類 6 條全部修進真檔,逐條修改前→後在卷證 `governance/review-reports/CSharp誠實層-沒檢查要講/r1-intake.md`。
- r1(2026-12-04,6 席含架構對齊):36 條報告去重成 10 組/blocking 16 條(各席總結句加總)/全部折入或附理由放行,詳見 `governance/review-reports/CSharp誠實層-沒檢查要講/r1-intake.md`。
- r2(2026-12-04,6 席含架構對齊,只審 r1 折入差異):41 條/blocking 11/計算位置改到單一出口、三格共用一個範圍與截止時間、副檔名抽單一常數、行長只管新行、S6 改精確比對、回退寫明錨點同提交;35 條折入、6 條附理由放行,詳見 `governance/review-reports/CSharp誠實層-沒檢查要講/r2-intake.md`。
- 代碼審 r1(2026-12-04,8 席含架構對齊與資安):19 條/blocking 8/測試與文件同步、沒有本分支改動時不算、常數改說成「已認得」的宣告、樹清單改走既有函式並只算一次、清單設上限、補 off 與只跑兩道的測試;17 條折入、2 條附理由放行,詳見 `governance/review-reports/code-CSharp誠實層/r1-intake.md`。
- 代碼審 r2(2026-12-04,7 席含架構對齊與資安,五席看修補差異):15 條/blocking 3/補頂端在主線、skip_dirs、剛好上限、內嵌路徑四個案例,計劃簽名與早退說法同步,截止時間改用既有 `_git_timeout`;12 條折入、3 條附理由放行,詳見 `governance/review-reports/code-CSharp誠實層/r2-intake.md`。
- 代碼審 r3(2026-12-04,7 席含架構對齊與資安,五席看修補差異):9 條/blocking 2/工具副本與 skip_dirs 讀可信版本那兩條鏈改吃共用截止時間(每支 git 給剩餘秒數),選擇點那格的 skip_dirs 改讀可信版本,內嵌路徑錯誤訊息跟常數走,預期值表補五列;到上限,人裁(無人值守代裁)加開一輪看修補差異,詳見 `governance/review-reports/code-CSharp誠實層/r3-intake.md`。
- 代碼審 r4(2026-12-04,7 席含架構對齊與資安,五席看修補差異):9 條/blocking 0/讀 JSON 設定在沒給截止時間時恢復原本的 20 秒上限(r3 修補誤縮成 10 秒),依據表「一路傳到每一層」收窄成實際涵蓋的兩條鏈;算範圍那步沒吃截止時間與另兩條寫法取捨附理由放行,詳見 `governance/review-reports/code-CSharp誠實層/r4-intake.md`。
- 代碼審 r4 修補差異補看(2026-12-04,1 席通才,不記帳):1 條/blocking 0/`_json_at_ref` 說明補寫 timeout 只在給了截止時間時才當上限;詳見 `governance/review-reports/code-CSharp誠實層/r4-delta-intake.md`。
- 推送前全套(2026-12-04):公開精簡版測試 t_slim_gen 紅——放行掛勾寫在常駐類別裡,把推送判定整串拉進精簡版;改成判定函式組好掛勾再傳給類別,補「起點全零、找不到主線」案例,詳見 `governance/review-reports/code-CSharp誠實層/r4-delta2-intake.md`。
- PR CI 全套(2026-12-05):`t_android_e2e_gate_wiring` 紅——它用舊字面從推送前掛鉤抽轉印樣式,本分支把樣式抽成具名變數 `_cl_ok_forward_re` 後抽不到;改成讀那個變數並核對轉印處用它,掛鉤兩道變異(轉印不用變數、樣式拿掉提醒)都翻紅。只改測試兩行、變異已驗,不另派審查席。
- 收斂(2026-12-04):r2 處置閘通過;工具提示 r2 折入沒比 r1 少、再開一輪多半換不到東西。不開 r3:r2 已把設計定到函式名、呼叫位置與截止時間,剩下的風險在實作是否照寫,由實作後的代碼審(風險高必過)用新席看真程式;r3 若再出重大問題就到上限,無人值守會卡住。判定已凍結在 `governance/replay/CSharp誠實層-沒檢查要講/verdict.json`。
