severity: minor

我讀完整份 spec,對照了 scripts/lumos、測試總檔、範本腳本、README、skill 與圖譜筆記。沒有 blocker 或 major。下面 7 條都是 minor:照 spec 字面實作不會做出壞系統,但會漏同步、印出誤導的字,或留下量不到的撤除條件。

## 各節
- 〈白話〉〈名詞〉:已讀,無 finding。名詞用到的函式都存在,語意相符。
  - `_e2e_gate_body`、`_e2e_gate_mainline`、`_lint_new_verdict`、`_lint_new_wt_verdict`、`_e2e_scope_hit`、`_e2e_default_excluded` 都在。
  - `_e2e_scope_hit` 確實用「有沒有 exclude 這個鍵」決定要不要套預設的單元測試排除。
  - `_cl_ok_forward_re` 在 pre-push 第 36 行,內容是「提醒|受波及合約測試|表態閘|安全證據」。
- 〈問題與最小解〉〈依據來源〉:已讀,無 finding。
  - `_gradle_module_candidate` 只有一個呼叫端,在 `_situation_rule_android_cmd_problem`。測試只透過「模組候選:」輸出間接覆蓋。
  - 範本腳本只認冒號開頭的模組名,spec 說的對。
- 〈範圍 1〉共用認法:已讀,無 finding。
  - `_ls_tree_items(root, rev, spec, timeout)` 的簽名吻合。
  - spec 說 `_gradle_module_candidate` 的天花板是平台根、從檔所在資料夾起算、名字不合就回 None。程式一致,`_gradle_module_of` 從 rel 的上一層起算也等價。
- 〈範圍 2〜4〉指紋與 `non_app_dirs`:見 c4、c5、c6。
  - `_e2e_canon` 與 `_e2e_fingerprint` 接雜湊的那行,都還有 `_e2e_cfg_core` 要改的地方。
  - `_e2e_fingerprint` 的其他呼叫端(`_e2e_judge_target`、`_e2e_head_fp`、`_e2e_feature_record`、`_e2e_accept_gate` 路徑)全走同一個函式,所以統一在函式內拿掉鍵是一致的。
  - `_e2e_feature_record` 裡 `e2e_h != e2e` 那處的位置正確。
  - 現有 e2e 測試夾具(`_e2e_proj`、`_e2eg_proj`)沒有任何 build.gradle,所以既有閘測試不會被新的模組檢查擋到。
- 〈範圍 5〉規則檢查:見 c1、c7。
- 〈範圍 6〉範本腳本:已讀,無 finding。
  - `gradle_modules()` 在第 261 行。
  - 要刪的四行是第 363 行的 `apps=`,加第 364 到 366 行的 `loose`、`if loose`、`say`。
  - 腳本其餘部分不含 `settings.gradle` 字樣,S6 可成立。
- 〈範圍 7〉同步:見 c4。
- 〈回退〉〈實務隱患〉:已讀,無 finding。
  - 回退的描述(舊版把整個 e2e 段算進指紋、`_e2e_cfg_err` 不查陌生鍵)與程式一致。
  - 「已排除」三項成立:新增的判定都只讀 git 樹與設定。

## 逐條發現

### c1 `_cl_say_lint_guard_notes` 只在放行路徑被呼叫,spec 的描述跟現況不符
severity: minor
blocking: 否
判準:實作者會被點到要自己補呼叫點,不會做出壞系統。
引句:「`_cl_say_lint_guard_notes`(已經負責印這道閘「只報不擋」的提醒行」
- spec 段落:〈規則檢查〉第 99 行的「`_cl_say_lint_guard_notes`(已經負責印這道閘『只報不擋』的提醒行)…結論是擋下、只報告、沒檢查到、乾淨時都印」。預期值表 S5 第 3 列也要求 blocked 時提醒行照印。
- file: `scripts/lumos:98690`:這支函式全檔只有一個呼叫端,在 `_cl_say_ok_extras`,而這個函式只在放行的分支(`scripts/lumos:98430`)被呼叫。
- file: `scripts/lumos:98455`:擋下路徑走 `_cl_say_lint_block`,不經過它。
- 所以「已經負責印」只在放行路徑成立。spec 把「補呼叫點」交給實作時核對,沒寫補在哪。blocked 與 warn 路徑要新增呼叫點,而且要避免擋下訊息重複印。
- 另一個銜接點:`not-checked` 時,`_cl_say_lint_ok` 已印「提醒:新增告警閘:★這次改動沒有被檢查★(N 條命令沒有檔案清單佔位…)」。新那行會在同一次輸出裡講同一件事兩次。spec 只說括號內既有那小項不動,沒說這個重疊。

### c2 擋下訊息的「在意的原因」會印錯話,spec 沒列要改 `_cl_say_e2e_block` 與 `_cl_say_e2e_next`
severity: minor
blocking: 否
判準:會誤導讀訊息的 AI 或人,但不影響判定。
引句:「並帶 `uncovered_modules=<模組清單>`、`commit=<被推送提交>`」
- spec 段落:〈做法/實機驗收〉第 90 行,新的擋下只帶 `uncovered_modules` 與 `commit`。
- file: `scripts/lumos:98466`:`_cl_say_e2e_block` 在沒有 `removed` 也沒有 `accept_items` 時,固定印「這一版的 App 程式或驗收素材跟主線分岔點不一樣,推上去之前要有一份通過…的實機驗收紀錄」。這句對「模組沒被設定涵蓋」是錯的,改到的檔根本不在指紋範圍。
- file: `scripts/lumos:98482`:`_cl_say_e2e_next` 對沒有 `fp` 的擋下什麼都不印。這點剛好符合 spec 的「放行放不掉」,但「在意的原因」那句需要分支。
- 筆記與說明缺同步:`skills/lumos-android-evidence/SKILL.md:57` 的「推送前被擋下:照訊息跑它印的那一行…確定是誤擋才用 waive」。新的擋下既沒有那一行,waive 也解不開。spec 〈範圍 7〉沒列這份 skill。

### c3 治理帳量不到 RETIRE-IF 與 REVISIT 要的數字
severity: minor
blocking: 否
判準:不影響行為,但〈RETIRE-IF〉與 2027-03-14 的回頭條件寫了無法照字面執行。
引句:「連續 12 週治理帳裡這個擋下原因零觸發」
- spec 段落:第 47 行 RETIRE-IF、第 196 行 REVISIT。兩處都要數「治理帳裡因『驗收設定沒涵蓋』擋下的次數」,以及「被 `LUMOS_SKIP_ANDROID_E2E=1` 略過的次數多過照訊息補設定的次數」。
- file: `scripts/lumos:97819`:`_codeloop_e2e_step` 寫帳的 extra 只有 `fingerprint`、`commit`、`cases`、`gate_code`、`accept_classes`。`uncovered_modules` 不會進帳。
- spec 的擋下沒有設 `gate_code`,所以只能靠 `note = reason[:200]` 做文字比對。
- 「補設定」沒有任何事件記錄,第二個撤除條件無從計算。
- 要讓兩個條件量得到,擋下時要帶專屬 `gate_code`,並讓 `non_app_dirs` 變動有可查的來源(例如 git log 掃 macrobench.json)。

### c4 〈範圍 7〉的同步清單點名的位置與現況不符,而且漏了兩處會變錯的既有句子
severity: minor
blocking: 否
判準:S7 是人工逐處核對,漏的會讓筆記留下變錯的現況描述。
引句:「指紋定義兩處(〈資料怎麼流〉與 S2 條款旁)」
- spec 段落:第 70 行與第 110 行「指紋定義兩處(〈資料怎麼流〉與 S2 條款旁)」。
- file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:84-117`:〈資料怎麼流〉整節沒有指紋定義,只有第 96 行的「用 HEAD 提交自己的 e2e 段算指紋」。
- 真正講「指紋含 e2e 段雜湊」的位置有:
  - 第 64 行(〈設定〉的驗收素材句,「這一段設定本身都算進指紋」)
  - 第 122 行(〈查證紀錄長怎樣〉的 `fingerprint` 欄,接 e2e 段 sha256)
  - 第 129 行(「改了 `app_dirs`、`exclude`…或 `e2e` 段本身,指紋就全變」,對 `non_app_dirs` 會變成假的)
  - 第 261 行(〈推送前怎麼按功能判〉的「兩端的設定不一樣:e2e 段的正規化雜湊不同」,正是 `_e2e_gate_need` 的 `_e2e_canon` 比較)
  - 第 282 行(S2)
- 〈設定〉的鍵清單在第 57 行附近,spec 說的位置對。
- 另有一處既有句子會變假:`docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:17` 的 WHY「指紋…接 e2e 段的正規化雜湊」,綁著 `[test:t_android_e2e_fingerprint]`。spec 只說「加一條 WHY」,沒說要改這一條,也沒說要核對該測試的斷言。

### c5 新的模組檢查排在主線設定比對之前,過期分支會拿到錯的補救建議
severity: minor
blocking: 否
判準:會誤導補救方向,擋下本身正確。
引句:「被推送提交的 e2e 段過了合格檢查(`_e2e_cfg_err`)之後、算兩端指紋之前」
- spec 段落:第 86 行,`_e2e_gate_modules` 放在 `_e2e_gate_fps` 的算指紋之前。
- 它只讀被推送提交自己的 e2e 段。
- file: `scripts/lumos:55354-55359`:現有程式處理「分岔後主線把 `app_dirs` 擴大」這種情況,擋下並叫人「先把主線合進來」。
- 舊分支改到主線已擴進 `app_dirs` 的模組時,新檢查會先擋,並叫人在分支的設定裡加 `app_dirs` 或 `non_app_dirs`。這會跟主線的設定打架,應該是合併主線。
- spec 沒說這個順序問題,也沒說要不要在 `ml[1]` 已涵蓋時改提示。

### c6 逐檔過濾迴圈沒說怎麼正規化 `non_app_dirs`,也沒給資源寫法
severity: minor
blocking: 否
判準:不會做出錯的判定,但容易重蹈資源席已修過的平方成本。
引句:「被 `non_app_dirs` 的任一項包住的不看」
- spec 段落:〈範圍 2〉第 65 行、〈做法〉第 88 行的步驟 2。
- file: `scripts/lumos:53956`:`_e2e_scope_dirs` 只正規化 `app_dirs` 與 `exclude`,沒有 `non_app_dirs`。
- 步驟 2 對每支改到的檔,逐項比 `app_dirs`(上限 200)與 `non_app_dirs`(同 exclude 的上限 200),再加 `_e2e_scope_hit` 與 `_e2e_default_excluded`。
- file: `scripts/lumos:53966`:現有程式遇到這類成本,已經在 `_e2e_gate_owners` 改用前綴查表。註解寫到十萬支檔對上萬條路徑時逐條比要一分多鐘,是資源席的發現。
- 步驟 2 沒有同樣處理。
- 限定 200 項時,十萬支檔約 4 千萬次比對,在 60 秒的整道預算內但會吃掉一大塊。
- 實作者需要自己想到對 `non_app_dirs` 用 `_e2e_norm` 並做前綴查表。

### c7 提醒行的「N 條命令」計法與 `report_only_files` 去重的不一致
severity: minor
blocking: 否
判準:只影響印出的數字,不影響判定。
引句:「另把它的 `want_files` 併進 `out["report_only_files"]`(去重、保持順序的清單)」
- spec 段落:第 96、99 行,「N 條檢查命令沒有檔案清單佔位」用 `len(report_only)`,檔案清單則去重。
- file: `scripts/lumos:50519`:`_lint_new_cmd_targets` 對每個副檔名各產一筆 `(cmd, files)`。同一條命令寫在 `.kt` 與 `.kts` 兩個副檔名下,就會在 `report_only` 出現兩次。
- file: `scripts/lumos:51505`:`out["report_only"].append(cmd)` 沒去重。
- 所以「N 條命令」可能把同一條命令算兩次,跟檔數的去重口徑不同。spec 的 S5 預期值只測了一條命令一個副檔名的情況。

## 附加節點判定
- `Systems/android-e2e-acceptance`:不破壞既有合約。唯一的衝突是第 17 行那條既有 WHY(c4)。管的三支檔含範本腳本,範圍 6 的改動落在它的家裡。
- `Systems/pitfalls-lint-adapter`:不影響。它只管 `scripts/lumos`,新增的只報不擋提醒行不改變 SARIF 解析、指紋與差集的行為。
- `Issues/多模組專案設定只列一個模組時別的模組安靜漏掉`:計劃就是要改它。我核對了現況描述,症狀、根因和「現在怎麼繞」都與程式一致。
- `Issues/多模組專案只能設一條測試指令`:不影響,spec 只抽共用認法,沒動它的行為。

最嚴重 severity 是 minor,blocking 共 0 條。
