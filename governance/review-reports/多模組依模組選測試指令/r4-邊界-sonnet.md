severity: major

沒有附加段以外的漏項:附加段列了 6 個固定席節點,逐條判在最後。(5) 與 (4) 查完沒有 finding,理由寫在文末。

## F1 鍵的大小寫檢查要列上一層資料夾,列不出來時沒有規定,會讓 `load_platforms` 丟 `OSError`
severity: major
blocking: 是——照字面實作,會做出 spec 自己要防的「載入丟例外讓閘放行或崩潰」。

- spec 位置:〈設定與載入〉大小寫那一條,以及 S1 的「不應丟例外」。
引句:「鍵的每一段要跟磁碟上那一層資料夾的實際名字逐字相同(列出上一層資料夾的內容來比)」
- 問題:這一條只講「列出來比」,沒講列不出來(權限、列到一半資料夾被刪)怎麼辦。
  - 建置檔檢查用 `isfile`,資料夾只有執行權限(0o111)時照樣回 True。
  - 緊接著的 `os.listdir` 會丟 `PermissionError`。
  - 照字面實作就是 `load_platforms` 丟 `OSError`,不是記 `module_cmds_error`。
- 實跑:建 `locked/mod/build.gradle`,`chmod 111 locked`。輸出:`isfile via x-only dir: True`,`os.listdir(locked)` 丟 `PermissionError`。
- 例外在全檔的下場:
  - file: `scripts/lumos:87686-87689` `_run_bound_tests` 只接 `ValueError`,`OSError` 直接穿出合約測試閘。
  - file: `scripts/lumos:18574-18579` `_spec_gate_push_scan` 接 `(ValueError, OSError)`,印「平台設定讀不動,留痕裡的測試這次不跑、放行」,推送前規格閘整段放行。
  - file: `scripts/lumos:97862-97867` `_choice_push_has_kotlin` 把 `OSError` 當成沒有 Kotlin 平台。
- 這正是 r1 要擋的「寫壞就把閘關掉」,只是觸發從打錯鍵變成檔案系統狀態。
- 要補的一句:列目錄失敗一律記進 `module_cmds_error`,不往外丟。

## F2 大小寫與 Unicode 同時不同時,找「磁碟上的寫法」的比對沒有規定;符號連結的鍵會通過載入檢查卻永遠對不到
severity: minor
blocking: 否——前者只是訊息缺失,後者落回 `run_cmd` 時多半看得見紅。

- spec 位置:〈設定與載入〉Unicode 那一句。
引句:「判法:兩邊各自轉成同一種正規化形式後相同」
- 同時有大小寫與 Unicode 差異:
  - 例:鍵 `CAFÉ`(合成),磁碟是 `café`(分解)。
  - 實跑:`NFC(a)==NFC(b)` 為 False;`lower()` 相等為 False,`casefold()` 相等也為 False。只有「先 NFC 再 casefold」才相等。
  - spec 只寫了判 Unicode 差異的正規化,沒寫怎麼在列表裡找到對應的磁碟名。
  - 照字面實作,這個鍵會走到「找不到對應項」的分支,而這個分支沒有訊息可給。
- 符號連結:
  - 實跑:`core/money` 是指向 `../libs/real` 的符號連結,`isfile(core/money/build.gradle)` 為 True,列 `core` 也有 `money`,兩道檢查都過。
  - 測試索引走 `os.walk`,不進符號連結資料夾。測試檔只會以 `libs/real` 出現,對不到鍵 `core/money`。
  - 結果是安靜落回 `run_cmd`,跟「鍵對不到模組不能安靜落回」同一類。
  - 要補:鍵的每一段不准是符號連結,或用 `realpath` 比。

## F3 還原警告集合的收聲點不只兩處;兩處還原也沒要求用 `finally`
severity: major
blocking: 是——S1 那兩列驗收要守的合約,在另外兩條路上照樣破功。

- spec 位置:〈設定與載入〉載入警告那一條。
引句:「既有兩處會把載入時的標準錯誤收起來的地方都要還原這個新集合」
- grep `redirect_stderr` 得到五處,不是兩處:`scripts/lumos:18310`、`27994`、`29492`、`87106`、`99160`。
- 另外兩個會呼叫 `load_platforms` 的收聲點:
  - file: `scripts/lumos:18309-18311` `_nogo_full_review_gate` 在 `redirect_stderr(buf)` 底下叫 `_disposal_judge`。
  - file: `scripts/lumos:27994-27995` `cmd_loop_next` 同樣在收聲底下叫 `_disposal_judge`。
  - 呼叫鏈:`_disposal_judge` → `_loop_status_disposal` → `_disposal_clause_step`(`scripts/lumos:43367`)→ `_clause_bindings_for`(`scripts/lumos:17072`)→ `_platform_test_index`(`scripts/lumos:28048`)→ `load_platforms`。
- 後果:
  - 表有錯時,警告在這兩條路被收進緩衝區,新集合卻已記成「講過」。
  - 同一程序之後沒有任何一次載入會真的印。
  - 跟 S1 的「先經 `_unseen_decl` 載入再直接載入」是同一個漏洞,只是換了呼叫者。
  - 逐處補還原是補丁式修法;統一規則應該是收聲時不記入集合。
- 兩個附帶問題:
  - `_kill_cfg_load` 現在是 `try: with redirect: return load_platforms(...)` 加 `except Exception`,spec 沒要求還原寫在 `finally`。丟例外那條路不還原。
  - 集合記號要求「平台根的絕對路徑」。單平台寫法的 `root` 是 `repo_root` 原樣(`scripts/lumos:7060`,沒有 `.resolve()`)。呼叫端傳相對路徑時,兩個專案會共用記號 `.`,S1 第 248 列失效。要寫明用 `abspath`。

## F4 錯誤訊息「有長度上限、不帶控制字元」的說法不成立,兩個鍵前 80 字相同時認不出是哪一個
severity: minor
blocking: 否——只影響訊息品質與一句不實的保證。

- spec 位置:〈設定與載入〉訊息那一條。
引句:「整句訊息因此有長度上限,也不會把控制字元帶到終端或帳上」
- 訊息開頭沿用「設定檔 platforms['<平台>'].module_cmds…」,平台名沒有截短也沒過消毒。
  - 平台名是使用者設定檔的鍵,長度不限,可含控制字元。
  - 大小寫那句要給的「磁碟上的寫法」也沒有說要消毒或截短。目錄名可含 ESC 或換行。
  - 這句訊息會原樣印進「⚠ 」警告,也會進合約測試閘的說明與治理帳。
  - 所以 S1 第 243 列的「不超過 300 字」只在平台名很短時成立,上限算不出來。
- 鍵截成 80 字、而且沒寫是否加省略記號:
  - 鍵是 200 個 `a` 加 `:x` 時,訊息只剩 80 個 `a`,看不到冒號在哪。
  - 兩個鍵前 80 字相同、第 81 字之後才不同,或重複檢查時一個有結尾斜線一個沒有,訊息分不出是哪一個。
  - spec 也沒說重複那句報的是原文還是正規化後的鍵、報第一個還是第二個,兩個人會寫出不同的訊息。
- 實跑 `_out_clean(x[:80])`:控制字元會換成空白,長度仍是 80,所以鍵那一段是有界的。問題只在平台名與磁碟名。

## F5 `_GRADLE_SETTINGS_NAMES` 的擺放位置寫法會讓載入時出 `NameError`
severity: minor
blocking: 否——一跑就紅,不是安靜出錯。

- spec 位置:〈共用查法〉第 8 步。
引句:「新常數 `_GRADLE_SETTINGS_NAMES`,兩個檔名;定義放在建置檔名常數旁邊」
- spec 在別處把建置檔名常數寫成 `_GRADLE_BUILD_NAMES`,它定義在 `scripts/lumos:91428`。
- 而要改成「從它組出來」的 `_ANDROID_SCAN_NAMES` 定義在 `scripts/lumos:47388`,模組載入時更早執行。
- 把新常數放在 `_GRADLE_BUILD_NAMES` 旁邊,`_ANDROID_SCAN_NAMES` 就會在載入時 `NameError`。
- 能放的位置是 `_KT_BUILD_FILES`(`scripts/lumos:46009`)旁邊,spec 沒有指明。

## (1)(4)(5) 與其他怪輸入:查過沒有 finding

- 〈共用查法〉第 8 步:
  - 在它底下的比法:全檔已有 `_e2e_under` 做整段比對,`core/money2` 不算在 `core/money` 底下。spec 沒點名它,但沒有失敗場景。
  - 邊界在很深處:`_gradle_dir_prefixes` 只取離根最近 64 層。邊界深過 64 層且檔更深才會漏,實跑確認。這種樹不實際,不列。
  - `buildSrc` 大小寫不同、表的鍵在 `buildSrc` 底下、邊界等於鍵、測試檔就在邊界那一層、平台根之上有設定檔、建置巢套在無表建置裡:照第 7、8 步推,結果都在「多跑一條看得見的紅」那一側,沒有安靜少跑。
  - 設定檔是資料夾或符號連結:判法沿用 `isfile`,和既有 `_gradle_module_candidate` 一致。
  - 全部丟光且 `run_cmd` 沒有 `{method}`:落回整套跑,Kotlin 只證得出「有測試跑過」。這個假綠在上線前就有,spec 回退節也承認,不是新增。
- (4) 原因碼與哨兵:
  - `module-cmds` 不在 `_BOUND_CS_UNPROVEN_CODES`,也不撞其他字串。
  - `cs_why` 的讀者只有 `_bound_tests_check` 自己(`scripts/lumos:88137`、`88166`、`88354`);spec 要求先把 `module-cmds` 分走再用,照做不會混進 C# 帳欄。
  - `cmd_guard_kill` 的 `groups` 只被 `for … in groups.items()` 走訪(`scripts/lumos:31714-31720`),沒有排序、字串化或寫成 JSON 鍵。哨兵當第二格沒問題。
  - 哨兵組的 `marks` 模組欄記 None,所以結果列不帶物件進 `--json`。
- (5) `_kill_method_name(test, pdata)` 收 `(測試字串, load_platforms 的結果)`,回名稱字串。
  - 平台前綴與配方平台欄不同:已定義的前綴一律剝掉,再拿名稱查配方平台的索引,和 `scripts/lumos:31792` 同寫法。
  - 帶類別名:整串比,查不到,落回 `(平台, None)` 一組。
  - 前綴冒號後有空白:已定義的前綴照剝,沒定義的整串保留。
  - 都不崩潰,也沒有安靜分錯組。
- 壓力測試:
  - 400 列表 × 5 段的載入檢查約 32 ms。`load_platforms` 在迴圈裡只有兩處,一處是 `_spec_gate_push_scan`(已快取成一次),一處是 `_choice_push_has_kotlin`(單次)。成本不是問題。
  - 值含引號、殼層特殊字元、10 萬字、NUL、未成對引號:`_platform_compile_flag` 都不丟例外。
  - 測試總檔既有案例沒有出現 `module_cmds`,不會因多一行標準錯誤而紅。

## 附加段固定席節點逐條判

- `Systems/lumos-cli-lifecycle`(INVARIANT:re-inject 只覆蓋 sentinel 之間):不影響。設計只動測試指令選擇與載入警告,不碰 CLAUDE.md 注入。
- `Systems/bound-tests-gate`(INVARIANT:證不出或紅就擋;沒指令、沒綁不擋):不破壞。
  - 表有錯的 `module-cmds` 證不出走既有的「證不出跑過」,高風險推送擋、低風險推送提醒並記帳,和 INVARIANT 的擋法一致。
  - 前提是 F1 修好;現在載入丟 `OSError` 會穿出 `_run_bound_tests`。
- `Systems/guard-kill`(INVARIANT:rc 優先序、`--json` 成功跑完時 stdout 恰一行):不影響。
  - 新增的錯誤列走 `error`,rc 優先序不變。
  - 新警告只走 stderr。
  - 哨兵不進 JSON。
- 其餘計劃連結節點(`Systems/gradle模組認法`、`test-profile-multiplatform`、`規格閘`、`代碼審修正關卡`)沒有 INVARIANT。F5 的常數擺放與 `gradle模組認法` 要新增的 `_gradle_build_dirs_fs` 說明有關,不改它的合約。

最嚴重等級 major,blocking 共 2 條(F1、F3)。
