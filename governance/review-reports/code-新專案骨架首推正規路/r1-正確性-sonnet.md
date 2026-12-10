severity: minor

我找不到會做出錯行為的 bug。有兩個 minor:印出的建置設定指令遇到路徑有空白會壞、遇到同名節點會被拒建。

### F1 建置腳本路徑含空白時,印出的 `lumos new system` 指令照抄會壞
severity: minor
blocking: 否
引句:「L.append(f"      lumos new system {_NODEHOME_BUILD_NODE} " + " ".join(f"--code {x}" for x in take)」
file: `scripts/lumos:53650`(`_nodehome_render_build` 最後一個 `L.append`)

失敗場景:提交含 `my app/build.gradle.kts` 和 `gradlew`。`_nodehome_render_build` 不加引號就拼進 `--code`,印出 `--code gradlew --code my app/build.gradle.kts --responsibility …`。

重現:在臨時 repo 暫存這兩支檔,跑 `lumos home check --staged`,照抄印出的那行。輸出是 `擋下:不認得這幾個參數:app/build.gradle.kts。` rc 2,節點沒建成,擋下訊息原樣重印。
- 原本的資料夾分組指令也沒加引號,不是這次新增的毛病。
- 這次的差別是「照抄就能跑」現在是計劃明寫的目標(S11)。
- 修法:用 repo 既有的 `_sh_quote`。

### F2 專案已有名為「建置設定」的節點,但它不是候選時,印出的指令被拒建
severity: minor
blocking: 否
引句:「L.append("    新開一篇(一條指令管全部建置腳本):")」
file: `scripts/lumos:53644`、`scripts/lumos:53650`(指令固定寫死節點名 `建置設定`)

失敗場景:
- 既有 `Systems/建置設定.md` 的 about_code 只剩已刪的 `old/build.gradle.kts`,新增 `gradlew`。候選只認還在樹上的建置腳本,所以沒有候選,訊息只剩一條 `lumos new system 建置設定 …`。
- 照抄執行回 `擋下:這個名字的筆記已經有了,沒重複建` rc 2,再檢查原樣重印同一條指令。
- 分兩批的情況(例如超過 10 支)也會遇到:第二輪候選是 `建置設定`,但「或新開一篇」那條還是同名,同樣被拒。這一輪有候選,所以還有 append 那條路可走。
- 計劃〈實務隱患〉已承認「訊息照現行由 new 自己講;不另判」,所以只標 minor。
- 上面沒有候選的那種情況沒有出路提示。

### 鏡頭 1 正確性(逐 hunk)
- 無規格那一支:空放行檔、放行檔指到範圍外的行,都沒有壞掉。全部放行時 n=0,印一行並回 `[]`。
- 放行檔讀不出來時,擋下與記錄的處理方式和 `_choice_push_read` 一致。
- `_choice_push_read_fail` 抽出前後行為相同:時限用完只提醒,其餘擋下。
- 這條路徑沒有新開子程序或暫存檔,時限由 `_choice_push_waivers` 自帶,提早 return 不留殘餘。
- 範圍 3 的 `set` 那行用 `len(note["about"])` 估算,真實判定用「還存在的檔、正規化後去重」。差距只會多印一行 `set`,不會少印,所以不影響救法。
- 超過 10 支時,資料夾分組整輪被擠掉,只印「還有 N 支沒列」,計劃有明寫。
- 已讀「改名」情況:舊路徑不在 `side.files`,不會算成候選,行為正確。

### 鏡頭 2 pitfalls
已讀,依派工詞不報 ruff 類。

### 鏡頭 3 圖譜
- lens.txt 沒附(鏡頭超時),我沒讀到。
- 我翻了 diff 的筆記改動(計劃、`Systems/kotlin規則包`、`Systems/每支檔有家`、`Systems/規格閘`):內容跟程式一致,沒找到互相矛盾的地方。
- 本次沒有新增 residual 列,我只在 diff 裡沒看到相關改動,沒另外核治理帳。

### 鏡頭 4 本案特定
- ① 放行檔扣行
  - 放行檔是 `{`:no-plan 路徑擋「放行檔讀不了」。
  - 放行檔寫壞的其他形狀(非 JSON、頂層是 list、缺 waivers 清單):`_lint_waivers_parse` 都回錯誤,同樣走擋。
  - 空檔:`json.loads("")` 丟例外,也走擋。
  - 條目缺欄位:`_lint_waivers_parse` 直接略過沒有字串 key 的條目,`_choice_waived_keys` 再略過格式不對的 key,效果等於沒放行。
  - 行的內容改了、指紋變了:舊放行對不上,照擋。
  - 放行檔只在工作目錄、沒提交:讀的是被推版本,視同沒有放行。
  - 放行檔指到範圍外的行:略過。
  - 範圍內同時有 mutant 與 not_unique:單元測試 `t_skelpush_no_plan_counts_unwaived_unit` 釘住了「mutant 放行、not_unique 沒放行」只算 1 行。
  - 我做了兩個改壞實驗(都在複本裡),沒有打穿。
    - 放行檔讀失敗當沒有放行:`t_skelpush_waiver_unreadable_before_no_plan` 翻紅。
    - 改成直接讀工作目錄的放行檔:單元測試因為替換了 `_choice_push_waivers` 而翻紅。
  - 測試缺口:沒有一支測試用「放行檔只在工作目錄、沒提交」的情境。整合測試 S1 兩邊內容相同,所以單靠它抓不到改成讀工作目錄,只能靠單元測試的替換。我講不出具體的壞行為,所以只記缺口,不標 finding。
- ② C-18 新排除(用 ast-grep 0.51.2 真跑了 28 個案例)
  - 該排除而排除:直接在覆寫函式本體的 `super.onX()`、`super<Base>.onDestroy()`、`override suspend fun`、表達式本體、`@Suppress private override`、泛型覆寫、匿名物件與 companion 裡的覆寫、覆寫 `onCreate` 的 `setContent {}`、`setContentView(a)`。
  - 該命中而命中:`x?.let { super.onStop() }` 外層的 `let` 呼叫、`if (x) { super.onPause() }`、`while` 裡的 `super.onTrim()`、`this.`/`activity.`/`super.` 前綴的 `setContent`、非 `onCreate` 的 `setContent`、`try` 裡的 `super.onCreate(b)`、`super.onlower()`、`super.on()`。
  - 單句條件式 `if (x) super.onBackPressed()` 沒命中。這是舊規則「父節點不是陳述清單就排除」就有的行為,不是這次新增。
  - 沒找到「該命中卻沒命中」或「該排除卻命中」的新誤判。
- ③ 建置腳本
  - 指令能否建成家:乾淨專案能建成,`home check --staged` rc 0(`t_skelpush_nodehome_printed_command_passes` 通過)。
  - 超過 10 支:指令只帶前 10 支,印「還有 3 支沒列」,第二輪候選家正確。
  - 已有同名節點、路徑含空白:見 F1、F2。
  - `g in side.files`:提交前讀暫存區、推送前讀被推提交,兩邊都是「這個檔在這份快照的檔案樹裡」,意思相同。已刪檔不算候選(用 `t_skelpush_nodehome_build_script_candidate_home` 的刪檔案例驗過)。
  - 第一個候選:同資料夾其他檔的家排在最前,有可能把建置腳本導向產品程式的節點。這是舊行為,不是這次新增。
- ④ 既有行為
  - 計劃算不出來、沒有可守的測試這兩條路徑沒有提早讀放行檔。
  - 一般程式檔的資料夾分組與上限:`build` 為空時,`shown` 從 0 開始,與舊版相同。
  - 跑過的測試子集全綠:`-k skelpush` 49 項、`-k choice_no_plan` 3 項、`-k t_nodehome_check_message` 5 項、`-k choice_points_batch2` 9 項。

### 角色卡
派工詞說會附,實際沒附,略過。

### 清理
- 我自己那一層臨時目錄已用字面指令刪除。
- 跑測試期間被我弄紅的 `gctl-run-*` 現場,有一個我已刪;第二輪改壞實驗那次紅留下的現場,我分不出是哪個,沒刪。
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 下現有很多 `gctl-run-*`,多數是其他會談的,我沒動。

最高嚴重度 minor,blocking 共 0 條。
