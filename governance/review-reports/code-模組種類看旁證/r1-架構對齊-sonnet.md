severity: minor

我拿 diff 對照 `/Users/enzo/harness/lumos-toolchain-modkind` 的 `scripts/lumos` 與 `scripts/test_lumos.py` 看過。沒有第二種做法,也沒有跨層直呼。有兩條小不一致,另有一處判不準,標 ⚠ 交編排者。

## 問 1 分層與依賴方向:對齊(含一個 ⚠)

- 殺傷力那一帶:`_kill_gradle_tests_hint` 與 `_kill_base_red_hint` 放在 `_kill_fail_excerpt` 與 `_kill_res_excerpts` 之間,同屬摘錄與說明那一帶,依賴方向跟鄰居一致。
  - 呼叫端有兩處,都是原本就在組基準不綠結果列的地方:`cmd_guard_kill` 逐支跑與 `_kill_merge_emit`。
  - 合併那一行的新補充句掛在 `_kill_merge_ready` 既有的 `note=` 組句上,走的是 `_kill_merge_off` 既有的介面。
  - `_kill_merge_ready` 呼叫 `_gradle_task_list` 並不跨層:`_choice_merge_shape` 已經這樣用了,file: `scripts/lumos:35446` 一帶。
- Gradle 模組那一帶:
  - `_gradle_android_evidence` 與 `_gradle_module_android` 放在 `_gradle_blocked_tasks` 之前,屬 `_gradle_*` 家族。
  - 它們只呼叫同族的 `_android_build_texts`、`_srcset_name_kind`、`_SRCSET_DEVICE`,方向順。
  - `_gradle_blocked_tasks` 多一個 `basis` 輸出字典參數,跟既有的 `_gradle_args_tasks(..., values=vals)` 是同一種做法,file: `scripts/lumos:95582`(`_gradle_task_list` 內)。
  - 呼叫端 `_situation_rule_android_cmd_problem` 沒變層。
- ⚠ 殺傷力區段(`scripts/lumos:33194`)用的是 `_SS_ANSI_RE`,它定義在秘密掃描區段(`_SS_` 前綴,file: `scripts/lumos:66215`)。
  - 鄰居 `_kill_fail_excerpt`(file: `scripts/lumos:33162`)完全不剝控制序列。
  - 專案裡另有只剝 SGR(`m` 結尾)的 `_ANSI_RE`(file: `scripts/lumos:91269`)。
  - 專案本來就有兩套剝法,新碼選了較寬的那套,沒有自創第三套,所以不算第二種做法。
  - 但殺傷力區段去用別的功能的私有前綴常數,是新的跨區段引用,見 a1。

## 問 2 命名與錯誤處理:大致對齊,有兩條小差異

- 命名:
  - 新函式 `_kill_*`、`_gradle_*`、常數 `_KILL_GRADLE_TESTS_L1/L2`、`_KILL_MERGE_GRADLE_NOTE` 都沿用所在區段的前綴。
  - 測試名 `t_gradle_android_evidence`、`t_kill_gradle_tests_hint`、`t_kill_merge_gradle_note` 跟鄰居的 `t_*` 一致。
- 錯誤處理:
  - `_gradle_android_evidence` 用 `except OSError` 整類回 None。鄰居 `_gradle_module_candidate` 與 `_gradle_has_build`(file: `scripts/lumos:95831`)也是判不出就回 None,沒有丟例外。
  - `_kill_gradle_tests_hint` 沒命中回空字串,跟 `_kill_fail_excerpt` 回字串一致。
  - 輸出裡的外來文字都過 `_kill_esc` 再截 60 字,跟 `_situation_rule_android_cmd_problem` 既有的 `_kill_esc(t)[:60]` 同寫法。
- 日誌:沒有新增日誌方式,只多一句 stderr,走 `_kill_merge_off` 既有的 `print(..., file=sys.stderr)`。
- 讀檔:`_gradle_android_evidence` 用 `Path` 加 `try`,鄰居 `_gradle_has_build` 用 `os.path.isfile`。同一帶的 `_gradle_blocked_tasks` 原本就用 `Path`,兩種寫法並存,不算新做法。
- 判不準:`_kill_merge_ready` 裡 C# 那句註解仍是行內字面,Gradle 那句抽成常數。同一個運算式裡一句行內、一句常數,只是風格差,不列。

### a1 殺傷力說明函式借用秘密掃描區段的私有 ANSI 樣式
severity: minor
blocking: 否
引句:「for ln in _SS_ANSI_RE.sub("", out or "").split("\n"):」
依據: file: `scripts/lumos:66215`(`_SS_ANSI_RE` 在秘密掃描常數區);同層鄰居 `_kill_fail_excerpt` file: `scripts/lumos:33162` 不剝控制序列,另一個剝法是 file: `scripts/lumos:91269` 的 `_ANSI_RE`
- 結構是對的,沒有自創新樣式,所以只列 minor。
- 之後接手的人要在 `_SS_`(秘密掃描)、`_ANSI_RE`(ran-evidence)兩個私有常數之間猜哪個才是剝色碼的標準。
- 同一份輸出,`_kill_fail_excerpt` 的摘錄留著色碼,`_kill_gradle_tests_hint` 剝掉。這是刻意的,但跟鄰居的做法不同。

## 問 3 第二種做法:沒有,大致都重用既有函式

- 判 Gradle 任務:
  - 用 `_gradle_task_list`(`_kill_merge_ready` 呼叫),跟 `_choice_merge_shape` 同一支。
  - `_kill_gradle_tests_hint` 內自寫的 `task.rsplit(":", 1)[-1] == "test"` 沒有現成函式可換。
  - `_gradle_unit_test_task` 會把 `testXxxUnitTest` 也算進來,而這裡正要把它排除。`_gradle_test_module` 又不收頂層 `test`。
- 判原始碼集:用 `_srcset_name_kind` 加 `_SRCSET_DEVICE`,沒有另寫名單。
- 讀建置檔字樣:用 `_android_build_texts(..., max_depth=0)` 加 `_KT_BUILD_ANDROID`,沒有另寫掃描。
- 跳脫與截斷:用 `_kill_esc` 加 `[:60]`;摘錄截斷用既有 `_KILL_EXCERPT_MAX`。
- 兩處基準不綠結果列共用 `_kill_base_red_hint`,沒有複製兩份。
- 測試:新增的 `_mk_tree` 與 `_spd_root`、`_mc_tree` 並存。測試總檔本來就是每組測試各一支小建樹函式,沿用既有慣例,不列。`_ckm_time`、`_ckm_ready_ctx`、`_mk_kill_env`、`_load_lumos_inproc` 都是沿用鄰居。

## 圖譜筆記與 skill 手冊的位置與欄位

- 寫進哪一篇:位置都對。
  - 模組旁證的函式寫進 `Systems/gradle模組認法`,責任欄與函式清單同步更新,並註明「擋 Android 的 test 任務在 Systems/棧別提問表態閘」。
  - 事後翻譯與合併補充寫進 `Systems/guard-kill`。
  - 人裁事前檢查寫進 `Systems/棧別提問表態閘`,並擴充責任欄。
  - 這幾篇都只用 `[[連結]]` 指別人的檔,沒有用反引號寫別人的檔。
  - 函式名用反引號是引用符號,不是別人的檔路徑,合慣例。
  - 兩份 skill 手冊(`skills/lumos-code-loop/SKILL.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md`)是在既有的情境題人裁那一條補句,位置對。
- Verification:欄位 `type`、`status`、`date`、`valid_under`、`revalidate_when`、`plan_refs`、`scope/guards-gates` 跟 `Verification/選擇點與人裁依模組換指令實驗專案實跑` 完全一致。檔名日期前綴有鄰居 `2026-12-17_…_實跑` 可比。

### a2 新 Issue 少了同系列鄰居都有的 `FLAG:TECHNICAL` 摘要首行
severity: minor
blocking: 否
引句:「PITFALL:Android 模組的測試指令寫成」
依據: file: `docs/lumos-toolchain-knowledge/Issues/多模組專案只能設一條測試指令.md:12`(summary 第一行是 `FLAG:TECHNICAL`)
- 同一個多模組系列的 Issue(`設計審鏡頭與接手視圖只認固定開頭的路徑`、`多模組專案設定只列一個模組時別的模組安靜漏掉`、`模組指令表罕見檔案系統狀態的訊息與索引缺口`)都有這一行。
- 256 篇 Issue 裡 159 篇有,48 篇沒有任何 `FLAG:`,所以專案本身不完全一致。
- 近期同系列都有,這篇建議補上。

不對齊共 2 條
