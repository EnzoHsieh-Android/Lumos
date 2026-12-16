# r4 收貨紀錄(2026-12-15,加開的驗收輪,7 席)

快照:`r4-snapshot.md`(sha256 `c75c19343f2bed5b9507defd45198d60f9c2ac8e20340d9eb8a4549da6010e6b`,409 行)。派工單:`r4-dispatch.json`。

## 機械收貨

- 七份席報告都從各席逐字稿的最後一則訊息原樣存檔,沒有改一個字。
- `report-normalize`:七份都已是正規化格式。
- `quote-check --spec r4-snapshot.md`:七份全數錨定。
- `refcheck --repo .`:七份 missing 0、out_of_range 0。
- `seat-check --dispatch r4-dispatch.json`:只有觀測項(六席沒寫出快照檔名;世界席沒引主程式),不擋。

## 發現編號

| id | 席 | 原報編號 | 等級 | 一句話 |
|---|---|---|---|---|
| c1 | 正確性 | F1 | major | 空窗期記號到不了人裁(人裁讀的結果列是逐欄手寫的) |
| c2 | 正確性 | F2 | major | 同名測試一半表內一半表外時的假紅會被規格閘當成條款的紅、推送前重跑還自動記漏網 |
| c3 | 正確性 | F3 | major | 主建置在子資料夾、表只列另一個建置的模組時,主建置的同名測試被安靜丟掉 |
| c4 | 正確性 | F4 | minor | 平台指令整套跑時,空窗期提示講「找不到它」不成立 |
| c5 | 正確性 | F5 | minor | 幾個分支沒有預期值列 |
| b1 | 邊界 | F1 | major | 大小寫檢查列不出上一層資料夾時沒有規定,會讓載入丟 OSError |
| b2 | 邊界 | F2 | minor | 大小寫與 Unicode 同時不同時找不到對應的磁碟名;符號連結的鍵過得了檢查卻永遠對不到 |
| b3 | 邊界 | F3 | major | 收聲點不只兩處;還原沒要求 finally;記號的根沒要求絕對路徑 |
| b4 | 邊界 | F4 | minor | 訊息裡的平台名與磁碟名沒截短消毒;截到 80 字認不出是哪個鍵 |
| b5 | 邊界 | F5 | minor | 新常數的擺放位置照字面會在載入時 NameError |
| i1 | 整合 | F1 | major | 同 c1,另指出預期值表那幾列測不到管線 |
| i2 | 整合 | F2 | minor | 基準不綠的列有兩個產生處,設計只點了一個 |
| i3 | 整合 | F3 | minor | 兩行回頭條件沒寫做完怎麼結案、漏一種情形 |
| i4 | 整合 | F4 | minor | 同步清單漏了總路線〈依據來源〉的兩列 |
| r1 | 資源併發 | F1 | minor | 同名測試加大表時指令與探針數沒有上限 |
| r2 | 資源併發 | F2 | minor | `_kill_cfg_load` 的還原沒寫例外與中斷路徑 |
| r3 | 資源併發 | F3 | minor | 空窗期成本那條的呼叫次數描述與程式不符 |
| r4 | 資源併發 | F4 | minor | 兩處外面呼叫端的快取由誰建沒交代 |
| r5 | 資源併發 | F5 | minor | `--keep-worktree` 留下的樹沒有人清 |
| r6 | 資源併發 | F6 | minor | 每組成本的依據是五模組的小專案 |
| r7 | 資源併發 | F7 | minor | 載入檢查「毫秒級」低估 |
| k1 | 回滾 | F1 | major | 〈回退〉寫「假綠只在高風險推送出現」,低風險計劃推送前重跑留痕也會出現 |
| k2 | 回滾 | F2 | minor | 同 b5 |
| k3 | 回滾 | F3 | minor | 後半被否決時要改的句子與清單不一致、漏項 |
| k4 | 回滾 | F4 | minor | 第一行回頭條件沒寫問誰、沒人答怎麼辦 |
| k5 | 回滾 | F5 | minor | 放行出口沒寫清用哪個鍵與說明格式 |
| a1 | 架構對齊 | F1 | minor | 原因旁路混進非 C# 的碼,說明與命名還寫 C# |
| a2 | 架構對齊 | F2 | minor | `module_gap` 的露出方式跟鄰居不一致、沒寫要不要抄進人裁讀的那份 |
| a3 | 架構對齊 | F3 | minor | 快取字典混放兩種鍵;「同一份索引」說法不精確;索引掃描丟例外沒寫 |
| a4 | 架構對齊 | F4 | minor | 人裁那兩句沒有落點節點 |
| w1 | 世界 | F1 | minor | Unicode 訊息叫人「複製貼上」,換一台機器可能又對不上 |
| w2 | 世界 | F2 | minor | 依據來源把「兩句不能互相矛盾」寫得像是外部頁面的原文 |
| w3 | 世界 | F3 | minor | 邊界裡沒有表內模組時同名測試安靜少跑(世界做法是明確報錯) |

共 33 條。會擋的(席位宣告 blocking:是)7 條,去重後 6 件:c1 與 i1 是同一件。

## 編排者重現

| id | 怎麼查 | 結果 |
|---|---|---|
| c1、i1 | 讀 `cmd_guard_kill` 組 `result_out["rows"]` 的那一段與 `_situation_rule_kill` 取 `out.get("rows")` 的那一段 | HIT:那份列是逐鍵手寫的字典,沒有的鍵不會跟過去;人裁只讀這一份。兩席獨立一致 |
| c2 | 讀 `_spec_gate_push_one`:沒過的原因不在 `_ENV_MISSING_WHYS` 就算真的、叫 `_auto_escape` | HIT:紅的原因字串是「紅」,不在排除名單,會自動記漏網 |
| c3 | 照快照〈共用查法〉第 8 步的字面推席位給的版型(平台根 `.`、主建置在 `android/`、表只列 `tools/gen/lib`) | HIT:`android/app` 的最近邊界是 `android`,底下沒有表的鍵,那一份被丟;沒有任何紅燈 |
| c4 | 讀 `cmd_guard_kill` 組弱證據原因的那一段與人裁印訊息那一行 | HIT:整套跑的弱證據原因與「不要改 run_cmd」會印在同一句 |
| c5 | 對預期值表 | HIT:席位列的分支確實沒有列(這一輪的處置讓其中三個分支不再存在) |
| b1 | 讀 `_run_bound_tests` 開頭:只接 `ValueError`;讀 `_spec_gate_push_scan`:接 `(ValueError, OSError)` 後放行 | HIT:快照沒寫列目錄失敗怎麼辦 |
| b2 | 採信席位的實跑(大小寫與 Unicode 同時不同只有先正規化再去大小寫才相等;走測試檔不進符號連結資料夾) | 採信:席位附了實跑輸出,推演與 `os.walk` 預設不跟符號連結一致 |
| b3 | `grep -n redirect_stderr scripts/lumos` | HIT:五處(約 18310、27994、29492、87106、99160 行),不是兩處 |
| b4 | 對快照〈設定與載入〉講訊息那一條 | HIT:平台名與磁碟名沒寫要截短消毒 |
| b5、k2 | 讀兩個常數的位置 | HIT:`_ANDROID_SCAN_NAMES` 在約 47388 行、`_GRADLE_BUILD_NAMES` 在約 91428 行,前者在載入時先求值 |
| i2 | 採信(席位給了兩處的行號;這一輪的處置讓結果列不再帶記號,這條不再適用) | 採信 |
| i3、k4 | 對快照文末兩行 REVISIT | HIT:沒寫結案寫法、沒寫問誰 |
| i4 | 採信席位引的總路線兩列 | 採信 |
| r1 | 對快照「不另設條數或整體時間上限」 | HIT(快照自己明寫的取捨) |
| r2 | 讀 `_kill_cfg_load`:`with redirect_stderr: return …` 外包 `except Exception` | HIT |
| r3 | 採信(這一輪的處置讓 `cmd_guard_kill` 不再為提示建索引,這條不再適用) | 採信 |
| r4 | 讀 `_spec_gate_runnable` 的簽名(只收 items、plats、clauses) | HIT |
| r5、r6、r7 | 對快照的三句 | HIT(說法精度) |
| k1 | 讀 `_spec_gate_push_one`:直接叫 `_spec_gate_judge_items`,前面沒有 `_spec_gate_runnable` 那道 `{method}` 檢查;`_spec_gate_runnable(` 全檔只在規格閘本體叫一次 | HIT |
| k3 | 對快照〈回退〉最後一條與文末第二行 REVISIT | HIT:一處寫「那句」、一處寫「那兩句」 |
| k5 | 採信席位引的 `_choice_waive_target` 說明格式與 `cmd_lint_waive` 兩種鍵 | 採信 |
| a1、a2、a3、a4 | 對快照與席位引的鄰居寫法 | 採信(a2 這一輪的處置讓欄位不再存在) |
| w1、w2、w3 | 對快照的三句;w3 與 c3 同一個根因 | HIT |

重現不到的:0 條。

## 根因分組

- 甲、建置邊界推斷(c2、c3、c5 的一部分、b5、k2、w3、r1 的一部分):同名測試一半在表內、一半在表外時,靠「看資料夾結構」猜表外那一份算不算。**連續三輪有 major**(r2 錨在平台根、r3 最近邊界、r4 主建置在子資料夾而表只列別的建置)。
- 乙、空窗期提示的載體(c1、i1、i2、c4、a2、r3、k3、k5、a4、w2):提示要從殺傷力驗證的結果列一路帶到人裁。**連續三輪有 major**(r2 放的位置看不到、r3 接在說明尾端被下一句推翻、r4 帶不過那份手寫的結果列)。
- 丙、載入警告只講一次(b3、r2):靠逐處還原集合。**連續兩輪**(r3 四席、r4 兩席),這一輪有 major。
- 丁、鍵的檢查遇到檔案系統怪狀態(b1、b2、b4、w1、r7)。
- 戊、回退與回頭條件的說法(k1、k4、i3)。
- 己、同步清單與說法精度(i4、a1、a3、r4、r5、r6)。

## 先查世界

PRIOR-ART:甲組——查「同一個名字對得上不只一個候選時,工具怎麼辦」。Go 的模組參考寫明:build list 裡恰好一個模組提供那個套件才用它,一個都沒有或兩個以上就報錯("If no modules provide the package or if two or more modules provide the package, the `go` command reports an error.",https://go.dev/ref/mod ,2026-12-15 打開核對原文)。Python 的設計準則同一個意思("In the face of ambiguity, refuse the temptation to guess.",https://peps.python.org/pep-0020/ ,同日核對)。Gradle 命令列對縮寫只寫「要能唯一認出任務」("You can provide enough of the task name to identify the task uniquely.",https://docs.gradle.org/current/userguide/command_line_interface.html ,同日核對;對得上多個時怎麼處理這頁沒寫)。Cargo 的工作區文件只寫 `exclude` 用來把路徑排除在工作區外,沒寫「在工作區底下卻不是成員」會報錯(世界席說那是它的既有認識,核對後這頁確實沒有,不拿來當依據)。採用:不猜,回明確的錯。排除:r2、r3 那種看資料夾結構推「是不是工具在管的建置」的做法——三輪各被一種版型打穿,而且錯的方向是安靜少跑。
方向:要換 — 不再推斷表外那一份歸誰;同名測試同時在表內模組與表外時,這支測試判證不出並列出兩邊的路徑,由使用者把模組列進表或改名(https://go.dev/ref/mod ;https://peps.python.org/pep-0020/ )。依使用者 2026-12-15「無人值守，我授權你全權決定，直到這個議題搞定為止」由編排者代裁。代價:專案資料夾裡放著整份副本(沒被略過的資料夾名)時,表內模組的測試會判證不出而不是被安靜濾掉;看得見,訊息列路徑,出口是把副本移出平台根、列進表或改名。

PRIOR-ART:乙組——查「一段只給某一個讀者看的提示,該由誰算」。Google 的錯誤訊息指引只講在出錯的訊息裡說明原因、給出修法(https://developers.google.com/tech-writing/error-messages/identify-the-cause ;https://developers.google.com/tech-writing/error-messages/show-fix ,世界席這一輪打開核對:兩頁沒有「兩句不能互相矛盾」這句話,那是本計劃自己的推論)。clig.dev 講機器讀的輸出與給人看的訊息分開(https://clig.dev/ ,世界席取得,編排者沒有另外打開)。本工具既有的先例是 `_kill_timeout_field` 的註解:一個欄位要同時進三處才帶得到。採用:提示只有人裁一個讀者,就由人裁自己算,不經過殺傷力驗證的結果列。
方向:要換 — 不再讓殺傷力驗證替人裁帶記號;人裁拿到基準不綠之後自己查那支測試是不是在表內模組(https://developers.google.com/tech-writing/error-messages/show-fix ;https://clig.dev/ )。同樣由編排者依授權代裁。好處是殺傷力驗證、結果列、`--json`、帳本、選擇點一個字都不用動。

PRIOR-ART:丙組——查「只講一次的警告碰到輸出被收走」。Python 的 `warnings` 模組同樣用登錄表記「講過了」,文件在講測試的那一節寫明這個坑:已經因為 once 或 default 規則出現過的警告,不管過濾器怎麼設都不會再出現,除非清掉對應的登錄表("if a warning has already been raised because of a `once`/`default` rule, then no matter what filters are set the warning will not be seen again unless the warnings registry related to the warning has been cleared.",https://docs.python.org/3/library/warnings.html ,2026-12-15 打開核對原文)。`redirect_stderr` 的文件寫明它換掉的是全域的 `sys.stderr`("Similar to redirect_stdout() but redirecting the global sys.stderr to another file object.",https://docs.python.org/3/library/contextlib.html ,同日核對),所以「現在的標準錯誤是不是程序原本那一個」在印的那一刻判得出來。本工具既有的做法是 `_unseen_decl` 備份還原集合。採用一條統一規則取代逐處還原:標準錯誤不是程序原本那一個時照印、不記進集合。
方向:對 — 警告本身與「同一次執行只講一次」的形狀不變,只把「哪一次算講過」的判斷從逐個收聲點搬到記的那一刻(https://docs.python.org/3/library/warnings.html ;https://docs.python.org/3/library/contextlib.html )。沒有找到專講「輸出被重導時要不要算講過」的文件,這條規則本身是本計劃自己的判斷。

PRIOR-ART:丁組——沒有另外上網查;列目錄失敗與符號連結是檔案系統的一般狀態,處理原則沿用這份計劃 r1 就定的「表的任何檢查出狀況都記成表有錯,不丟例外」。Unicode 訊息依世界席引的 Apple 檔案系統說明與 git 的檔名轉換(世界席取得,編排者沒有另外打開):同一個資料夾在不同機器上的寫法可能不同,所以訊息不叫人複製本機的寫法。

戊、己兩組是說法修正,不用查。

## 處置

- 折入 32 條:c1、c2、c3、c4、c5、b1、b2、b3、b4、b5、i1、i2、i3、i4、r2、r3、r4、r5、r6、r7、k1、k2、k3、k4、k5、a1、a2、a3、a4、w1、w2、w3。
- 附理由接受 1 條:r1(同名測試加大表時指令數沒有上限)。理由:甲組換形狀之後,一支測試的指令數上限是「表內有這個名字的模組數」,每一條都是使用者自己列進表的模組的指令,少跑一條就是有一份沒人守;量只隨使用者自己寫的表線性成長,這是快照就明寫的取捨。
- 重現不到:0 條。
- 席位判準沒有照收的:w1 建議「認模組那一處兩邊同時正規化」,不採——認模組是全檔共用的字串比對,改它會動到這份計劃以外的讀者;改成訊息不叫人複製本機寫法、建議資料夾改用英數字。
- 這一輪拿掉的機制:建置邊界的推斷(連同 `_GRADLE_SETTINGS_NAMES`、`buildSrc` 的特判、`_gradle_build_dirs_fs` 換檔名清單的參數);結果列的 `module_gap` 欄位;逐個收聲點還原警告集合。
- 這一輪新增的機制:共用查法的第二種錯誤(同名測試一半表內一半表外);人裁自己查的小函式 `_situation_rule_module_gap`;判斷「標準錯誤是不是程序原本那一個」的小函式。各自「不加它的最小解為什麼不夠」寫在計劃〈審計修正紀錄〉。
- 鏡像核對:折入後另派一個沒看過這份計劃的代理,只看折入前後的差異,對照席報告目錄核對同一件事在各節的說法有沒有跟上;結果補記在計劃〈審計修正紀錄〉的 r4 那幾行(記帳之後這份收貨紀錄不再改)。

## 接下來要不要再開一輪(編排者依授權代裁)

- 不再開第五輪設計審,折完過處置閘就進實作。
- 理由:四輪會擋的件數是 10、5、3、6,沒有收斂;回顧已經指出主因是「每輪換形狀,新寫的段落又成為新的審查面」。這一輪的處置是把兩個連輪被打穿的機制整個拿掉、換成更少的東西,不是再加一層;剩下的風險是程式層的,交給測試先行與高風險代碼審(含資安席與世界席)去抓。世界席這一輪也判斷可以進實作。
- 使用者原話(2026-12-15):「無人值守，我授權你全權決定，直到這個議題搞定為止」。
