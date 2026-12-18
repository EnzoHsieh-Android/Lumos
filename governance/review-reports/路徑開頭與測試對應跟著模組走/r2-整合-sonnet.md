severity: minor

整份 spec 逐節讀完,照現行 `scripts/lumos` 與 `scripts/test_lumos.py` 對過。沒有會擋實作的問題:既有的合約行(★INVARIANT★)、RULE、決策沒有被它直接推翻,既有測試會被打紅的幾處它也都點到了。下面 7 條是它自己沒量到或沒列到的洞,都不會擋實作。

## 固定席逐條判斷

- **Systems/派工鏡頭:不破壞合約,但有一個缺口(見 g4)。**
  - 提交寫法的 WHY(第 72 行)和「5 支上限」的 PITFALL(第 90 行)仍然成立。
  - 哨兵守衛是端到端行為測試,spec 的 S3 補了新輸出點的哨兵,沒有破壞。
  - 缺口:新增的兩行放在 `extra` 組、排在節點內容之前,字數上限算錯時會擠掉節點內容。
- **Systems/lumos-cli-read:不影響。**
  - 唯一的 ★INVARIANT★ 是 search 排除 superseded,與接手視圖無關。
  - handoff 的兩條 KEY(第 53、54 行)寫「不造帳、不判做到哪」「--json 多 clauses 鍵」,多印一行認不得的路徑、JSON 多一欄,都不牴觸。
- **Systems/筆記內容審:不影響。**
  - 補測試檔只在 `_note_reread_item` 走 v1 對照指紋時發生。
  - v1 指紋由 `_note_reread_contrast_fp(about, oids)` 算,只看列管的檔和筆記,與補進來的測試檔無關。材料指紋含 diff 全文,會跟著變。spec 兩點都寫對了。
  - 該篇沒有任何講補測試檔的句子,spec 說要新增一段是對的。
- **Systems/test-profile-multiplatform:不影響。**
  - KEY 第 32 行「測試目錄偵測跟平台 root 走」仍成立。
  - 沒有合約講多候選取第一個。
- **Systems/gradle模組認法:不破壞行為,但有一處與既有決策的張力(見 g6)。**
  - 第 58 行「`_srcset_hit` 不直接給閘用」,spec 已列入同步清單。
  - 第 16 行有一條 WHY:歸屬判斷寫兩份會各自漂。

## 已讀、無 finding 的節

- 〈名詞〉〈為什麼〉〈需求原話〉〈現況〉:現況每一句都對得上程式。
  - 兩條正規式、`_HANDOFF_TICK_RE`、`_lens_spec_code_files` 收滿 5 支就停、`_arch_target_spec_bt_paths` 不限開頭、`_detect_test_dir` 排序取第一個,都核對過。
- 〈範圍〉第 5 項:完整接住上一批留下的兩件。
  - `governance/review-reports/code-原始碼集專案宣告/r2-intake.md:29` 與 `:30` 排進下一批的只有這兩件:名單補 `_nodehome_mark_note_content`、`t_srcset_decl_wiring` 綁條款。
  - 我用 AST 跑了一次:`cmd_home_check` 呼叫它時有傳 `route_srcset_decl`,所以「守衛沒有新的點名」成立。
- 總路線〈根因五〉與第三批四項、Issue〈什麼條件算修好〉前兩條與第四條:都有條款接。第三條見 g6。
- 〈同步清單〉共 13 個項目,S7 寫的「十三處」數對了。lands_in 的五篇對得上,補測試檔的主說明確實在 `Projects/守檔筆記對照改動_計劃`,現行 Systems 筆記沒有。
- `t_handoff_view`(`scripts/test_lumos.py:72870`)用 `_HANDOFF_TICK_PREFIXES`:spec 有點到要改。
- `t_android_layout_corpus`(`:22468`、`:22469`、`:22507`)的「已知答錯」是 4 條路徑乘 2 處共 8 格:數字對。
- 掛鉤與 JSON 讀者:`scripts/hooks/claude/dispatch-lens-hook.py` 只吃 `text`,`scripts/hooks/post-commit:188` 是自己的 `code_files` 欄位。沒有人讀新欄位,JSON 多兩欄安全。
- 舊否決:`lumos rejections` 唯讀列出後,用鏡頭、接手視圖、頂層資料夾、測試骨架、補測試、回頭重讀、多候選等詞對過,沒有撞到。
- 實務隱患的回滾路徑:整個 revert 同時退回程式與筆記,沒有留下的帳或檔。唯一的衍生資料是舊版指紋下的項目檔,spec 已寫要重產。
- 〈效能〉〈不做〉〈預期值表〉:已讀,除下列幾條外無 finding。

## findings

### g1 單模組且兩個候選的情況被誤擋
severity: minor
blocking: 否 — 被擋時叫人補 `--out`,不會寫錯地方;但這是「改之前能唯一決定」的常見版型,多打一個參數不必要。

引句:「零個模組(筆記沒有 `about_code`、或列的檔都切不出模組)或不只一個模組 → 擋。」

- 問題:〈測試骨架找目錄〉步驟 3 在「候選不只一個」時,只靠 `near` 算模組。
  - 單模組 Android 專案同時有 `src/test` 與 `src/androidTest`,且合約筆記沒有 `about_code`(或只寫到模組資料夾),會變成「零個模組 → 擋」。
  - 改之前行為類取 `androidTest`、純邏輯類只找 `test`,都沒有歧義。
  - 兩個候選其實在同一個模組。如果「候選本身切得出的模組都相同」就直接照名字順序回,就不用 `near`。
- 為什麼不是「已知取捨」:〈不變的幾處〉只保證「只有一個候選」不變。〈回退〉的退版條件寫的是「單模組……被擋」,這個情況沒有對應的預期值表列。
- file: `scripts/lumos:6797-6799` kotlin-junit 的 behavioral 是 `["androidTest","test"]`。
- file: `scripts/lumos:30910-30918` 現行只取第一個命中的名字。

### g2 5 支上限被新開頭擠掉固定六種的檔,與〈不變的幾處〉的說法不符
severity: minor
blocking: 否 — 被擠掉的會列在「超過上限」那一行,不是靜默;但〈不變的幾處〉的字面承諾不完全成立,且資料現在就量得到。

引句:「開頭在固定六種裡的候選,收不收跟改之前相同。」

- 問題:「收不收」確實相同,但誰佔前 5 個名額會變。
- 我模擬了本 repo 458 份 `Projects/*_計劃.md`:開頭換成「六種加實際頂層資料夾」(`assets`、`configs`、`docs`、`mods`、`slim`),候選順序照現行「裸路徑在前、反引號在後」。
  - 93 份的前 5 支組成改變。
  - 10 份原本在前 5 的六種開頭的檔被擠出前 5,例如 `收斂閘漏項敏感度v2_計劃.md` 的 `governance/autonomous_loop/difficulty.py` 被 `docs/.canary-log.jsonl` 取代。
  - 18 份存在的候選超過 5 支。
- 被擠進來的帳本檔還會各跑一次 `impact` 子程序,吃掉時間預算。
- 〈實務隱患〉把這件事放進 2027-03-31 的 REVISIT,資料現在就有。建議這批就規定:固定六種開頭或程式副檔名優先佔名額,或名額只算程式副檔名。
- file: `scripts/lumos:88466-88467` 收滿 `_LENS_SPEC_MAX_FILES` 就 break。
- file: `scripts/lumos:88527-88538` 每個 `code_files` 都 fork 一次 `impact`。

### g3 「認不得」那一行對萬用字元與子資料夾相對路徑會大量誤報
severity: minor
blocking: 否 — 只是派工詞多一行雜訊,不影響判斷;但會讓審查席把真漏掉的路徑看漏。

引句:「不是絕對路徑、任何一段都不是 `..`、不含 `://`、不是 `.md`。」

- 問題:`_spec_path_unknown` 的排除條件沒有萬用字元(`**`、`*`、`?`、`{`、`[`)。
  - `**/*.g.cs` 這種忽略樣式的第一段是 `**`,會被當成「寫法像檔案路徑但開頭認不得」。
  - 也沒有排除「相對於某個子資料夾的路徑」,例如 `rules/api.yml`、`gradle/libs.versions.toml`。
- 我用同一形狀(反引號內、無空白、有斜線、結尾點加英數字,排除 spec 列的條件)掃本 repo 計劃:458 份裡有 75 份會多印這一行,其中 13 份含萬用字元。
- 舉例:`docs/lumos-toolchain-knowledge/Projects/CSharp規則包地基與回合結束檢查_計劃.md:43`,以及 `CSharp資安靜態檢查_計劃.md` 的 `**/*.g.cs`。
- 這一行對每席派工詞都會重複,尤其 C# 與規則包計劃。
- 預期值表 S3 沒有一列釘萬用字元。建議排除含萬用字元的候選,並補一列。
- file: `scripts/lumos:88676` `_arch_target_spec_bt_paths` 的形狀判斷只看斜線與結尾,不看萬用字元。

### g4 兩行略過訊息的字數上限算錯,跳脫字元會讓節點內容被整批擠掉
severity: minor
blocking: 否 — 要靠計劃作者(通常就是使用者)寫進控制字元才觸發;但 spec 自己寫了一個不成立的保證,而且這正是 `Systems/派工鏡頭` 第 90 行 PITFALL 修過的同一類問題。

引句:「兩行合計最多約 5 千字,留得下節點內容。」

- 問題:名字出口 `_lens_author_name_show` 是先截 `s[:limit]`(120 字)再跳脫,所以輸出長度會膨脹到最多約 6 到 8 倍。
- 我實跑 `_lens_spec_names_line([ "a/"+ESC*118 ]*20, 120)`,一行就是 14,278 字,超過 `_LENS_SPEC_TEXT_MAX`(12000)。兩行更不用說。
- `_lens_spec_cap_lines` 遇到超長行時,只保留前面已放進去的行,後面的節點整批消失。新兩行又放在節點之前,所以是它們擠掉節點。
- S3 的哨兵只放 1 個 ESC,量不出這個膨脹。
- 建議:這兩行有自己的總字數上限(跳脫後計),或名字改成先跳脫再截。
- file: `scripts/lumos:87976-87990` `_lens_author_name_show`。
- file: `scripts/lumos:88310-88331` `_lens_spec_cap_lines`。

### g5 補測試檔的列管側把測試檔也當成配對來源
severity: minor
blocking: 否 — 只會多補一支同模組同套件的測試,方向是多看,不是少看。

引句:「切得出原始碼集(任何種類)、而且原始碼集名後面至少還有兩段(語言資料夾與檔名)的,記下三樣」

- 問題:`mine` 是「那篇 `about_code` 列了、這次改到的檔」,本來就含列管的測試檔。「任何種類」讓列管的 `app/src/test/java/com/x/FooTest.kt` 也產出一筆 (app, test, com/x)。
- 結果:沒有家的 `app/src/androidTest/java/com/x/BarTest.kt` 會因為只是同套件就被補進去。而 BarTest 與這篇筆記管的正式碼沒有對應關係。
- 這與〈不做〉「不比子套件、不比檔名……不把不相干的測試帶進材料」的取向相反。建議只用列管的「正式碼種類」來配,或補一列預期值表。
- file: `scripts/lumos:71821-71829` `_note_reread_given` 的 `mine` 含測試檔。其 docstring 寫「含測試檔、刪檔」。

### g6 另寫一套檔到模組的判斷,Issue 第三條沒有條款承接
severity: minor
blocking: 否 — spec 明寫了理由,也列了同步項目;但這與 Issue 條件與既有決策正面相反,卻只靠 S7 的 manual 條款帶過。

引句:「這裡用 `_srcset_hit` 切 `src` 的位置,不用認模組的共用查法 `_gradle_module_of`」

- Issue 條件:`docs/lumos-toolchain-knowledge/Issues/設計審鏡頭與接手視圖只認固定開頭的路徑.md` 〈什麼條件算修好〉第三條寫「共用『從路徑推出所屬模組』的判斷」。
  - `Issues/多模組專案只能設一條測試指令.md:57` 也寫「不要各寫一套」。
- 既有決策:`Systems/gradle模組認法.md:16` 的 WHY 寫「判斷寫兩份會各自漂」。
- 結果:專案裡「檔 → 模組」會有兩份判斷,一份看建置檔(`_gradle_module_of`),一份看 `src` 位置(新做的)。
  - spec 對差異寫得很誠實,理由我查證成立:`_gradle_dir_prefixes` 不含根、單模組答不出。
  - 但 Issue 的第三條被改寫成「寫明這份用 `_srcset_hit`」,沒有任何 `[SN]` 條款綁它。
- 建議:至少補一條帶 `[manual:]` 的條款,或讓 `_srcset_hit` 與 `_gradle_module_of` 在兩者答案相同的版型上有一支對拍測試。

### g7 程式註解與 docstring 的同步清單漏列幾處,改完會變成錯的
severity: minor
blocking: 否 — 只是註解與說明,不影響行為;但接手的人會讀到過期描述。

引句:「程式註解:`_detect_test_dir`、`_note_reread_given`、`_handoff_files` 的函式說明,以及原本 `_HANDOFF_TICK_PREFIXES` 上面那段講漂移守衛的註解(常數刪掉,註解改寫)。」

漏列的程式註解與說明:
- file: `scripts/lumos:88681` `_arch_target_spec_bt_paths` 的 docstring:「固定席只認 _LENS_SPEC_CODE_DIRS 底下」。改完固定席認專案頂層資料夾,這句不成立。
- file: `scripts/lumos:87946` `_LENS_SPEC_CODE_DIRS` 行尾註解:「兩條正規式與提交寫法的批次 ls-tree 共用這份」。改成由 `_spec_path_res` 算之後也要改。
- file: `scripts/lumos:88443-88446` `_lens_spec_code_files` 的 docstring:「最多 5 個……回 (code_files, only_in_commit, 有沒有算到一半)」。要改成四個回傳值。
- file: `scripts/lumos:88500-88506` `cmd_dispatch_lens_spec` 的 docstring:「①計劃提到的程式檔(存在的,最多 5 個)」。要補超過上限的說明。
- file: `scripts/lumos:105840` 接手視圖「(scripts/ governance/ src/ … 這幾種路徑一個都沒有……)」,spec 範圍 6 有列,不重複。
- 非程式註解但同樣過期:`skills/lumos-project-notes/commands/01-進場查脈絡.md:20` 的 handoff 列沒寫認不得那一行。這不是錯句,只是行為說明不完整,可併進「指令清單補一行」。

blocking 共 0 條。
