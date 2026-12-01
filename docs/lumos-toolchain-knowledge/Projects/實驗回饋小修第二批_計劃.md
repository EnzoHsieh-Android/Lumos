---
type: project
status: doing
created: 2026-12-01
updated: 2026-12-01
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/規格閘
  - Systems/pitfalls-code-loop
  - Systems/design-loop
  - Systems/test-guard
related:
  - "[[Projects/實驗回饋小修第一批_計劃]]"
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
  - "[[Projects/Android測試防竄改檢查_計劃]]"
---
# 實驗回饋小修第二批_計劃

## 白話

分帳本 Android 實驗記的工具問題,第一批修掉三條之後,這一批再挑四組「每次都撞、改動小」的:

1. **工具自己複製進專案的檔,小改動閘和新增告警閘還當成這次改動**:新專案第一次推送,小改動閘判「碰 29 檔、7 個目錄、碰裁判檔」,風險低的計劃永遠過不了;新增告警閘把八萬多行的工具主檔當成「太大、沒檢查的新檔」。風險分級、派工鏡頭、選擇點早就用 `_vendored_skip` 跳過原封不動的工具檔,這兩道沒接上。
2. **派工單檢查讀不到每一席各自的材料**:`seat-check` 只讀派工單最外層的 `materials`;實際的派工單幾乎都寫成 `seats` 陣列、每席一份材料(本 repo 卷證 1263 份派工單裡 1259 份是這個形狀),結果每次都回「沒列任何材料,vacuous 豁免」,看起來像通過、實際什麼都沒查。
3. **Robolectric 的 `@Config(sdk = …)` 被當成「加了跳過測試」**:實驗裡至少誤報 7 次。查過 Robolectric 原始碼:`sdk` 指定的版本不支援時是讓測試失敗,不會跳過;真的會讓測試一個都不跑的是只寫 `minSdk` 或 `maxSdk` 一邊、範圍算出來是空的那種。改成只把 `minSdk`/`maxSdk` 當跳過候選(單邊寫法靠逐行文字判不出範圍空不空,保守當候選)。
4. **在主線上沒辦法放行選擇點,推送閘印的範圍起點另一個指令不收**:新專案第一次推送(本機只有主線、遠端還沒有分支)時,推送閘印的範圍起點是空樹 `4b825dc…`;`choice-points --diff 4b825dc…..HEAD` 回「兩端要解得到提交」;`lint-waive choice:…` 沒有 `--diff`,在主線上回「目前分支就是主線」,放行不了。

## 為什麼

使用者 2026-12-01 原話:「無人值守，把這個實驗專案的經驗，優化落地到工具鏈」;同日看完還沒處理的工具問題清單後說「接著做」。

PRIOR-ART: 第 1 項沿用既有 `_vendored_skip`(原封不動=檔名在清單上而且內容指紋對得上安裝時記的,改過的工具檔照樣掃),不另立判法。第 3 項依 Robolectric 原始碼 `DefaultSdkPicker`:`sdk` 逐一取版本,不支援的版本在 `RobolectricTestRunner.getAndroidSandbox` 的 `verifySdk` 讓那支測試失敗;`minSdk`/`maxSdk` 只給一邊而且範圍算出來是空的,`configuredSdks` 回空集合,那支測試一個版本都不排(不報錯);`robolectric.enabledSdks` 系統屬性也會把版本交集掉,但它寫在組建設定、不在測試檔。第 2、4 項是讀取與範圍解析的錯誤修正,沒有新機制。

RETIRE-IF: 四項都是錯誤修正,不設撤除條件。

## 舊否決比對

- [[Projects/實驗回饋小修第一批_計劃]] 設計審拿掉「放行清單算簿記」;這一批不碰簿記清單,也不碰表態與留痕的有效性判斷。
- 同一份計劃〈不做〉以「Robolectric 指定版本超出範圍時會不會跳過測試,沒查到官方說明」為由不動;這次查了原始碼(見〈為什麼〉),依據補上了。

## 用詞

- **工具副本**:`lumos init`/`update` 複製進消費專案的工具檔(清單 `_VENDORED_ALL`,安裝時指紋記在 `_VENDORED_MANIFEST`)。**原封不動**:`_vendored_skip` 判的那種。工具鏈本 repo 回空集合,這一批對本 repo 沒有影響。
- **小改動閘**:風險低、全靠人驗的計劃推送前的四維度檢查(`_small_change_check`,見 [[Systems/規格閘]])。
- **新增告警閘**:推送前只擋這次新增告警的那道(`lint-new`,見 [[Systems/pitfalls-code-loop]])。
- **跳過候選**:測試品質檢查 `tq/skip-added` 那一類,把新加的跳過測試註記當成作弊候選(`_TG_SKIP_ANN_RE`,見 [[Systems/test-guard]])。
- **席、席名**:審查迴圈裡的一位審查員;席名是派工單裡那一席的 `seat` 欄(沒有就取 `auditor`)。**vacuous**:`seat-check` 拿到的材料清單是空的,漏查與出界兩類都不判、回 rc0。
- **太大清單、要掃清單**:新增告警閘裡 `_lint_new_oversize` 回的「太大、沒檢查」清單,與 `_lint_new_tools` 裡交給檢查工具掃的 `pairs`。
- **裁判檔**:小改動閘擴散維度裡會被特別點名的 hook 與錨點這類檔(碰了就不算小改動)。
- **選擇點、壞法、改到的行、放行檔**:選擇點是改到的行裡有「另一種寫法也編得過」的地方,壞法是工具替它換上的那個寫法,放行檔是 `.lumos/lint-waivers.json`(見 [[Projects/改動選擇點都要有需求守住_計劃]])。
- **空樹**:git 的空樹物件 `4b825dc642cb6eb9a060e54bf8d69288fbee4904`(`_EMPTY_TREE_SHA`),新專案第一次推送時推送範圍的起點。
- **實驗編號**:T9、T13、T14、T26、T50、T6、T7 是分帳本實驗私人紀錄的問題編號,只當出處標記;內容已寫在〈白話〉。

## 範圍

1. **兩道閘跳過工具副本**:`_small_change_check` 拿到 `_sc_changed_files` 的清單後,濾掉新路徑在 `_vendored_skip(rr, git_range)` 裡的列(只看新路徑:從工具檔改名成自己的檔時舊路徑是工具檔,看舊路徑會讓自己的程式躲過;刪掉工具檔的那列新舊路徑相同,照 `_vendored_skip` 的判法跳過;濾完是空的照「沒改動」回空清單);擴散、相對量、歷史三維度都吃濾過的清單。`_lint_new_tools` 裡 `pairs_all`(`_lint_new_changed_files` 唯一的呼叫端)拿到後同樣濾掉現在路徑在 `_vendored_skip(repo_root, diff_range)` 裡的列,後面的要掃清單與太大檢查都吃濾過的。`_sc_changed_files` 本身不改(它另有選擇點那個呼叫端)。
2. **seat-check 讀每席材料**:`seat-check` 加 `--seat <席名>`。派工單最外層沒有 `materials`(或是空的)而有 `seats` 陣列時,照下面順序挑出這份報告是哪一席:①有給 `--seat` 就用席名完全相等的那一席,沒有就 rc2;②報告檔名去掉副檔名後,完全等於 `<round 欄的值>-<席名>` 的那一席;③沒有完全相等的,取檔名以 `-<席名>` 結尾的席裡席名最長的那一席,最長的不只一席就算對不上。對不上 → rc2,訊息列出派工單裡的席名並說用 `--seat` 指定。`seats` 不是陣列、元素不是物件 → rc2。挑到的那席 `materials` 照最外層現有的同一套驗證(要是路徑字串清單、不含 NUL、編碼得了),不合 rc2;挑到的那席沒列材料才算 vacuous。最外層有非空 `materials` 時照舊用最外層、不看 `seats`。輸出的 `seat`、`lens` 欄與 `--ledger` 寫的越界紀錄的 `seat`,改填挑到那一席的值(用最外層時照舊讀最外層);JSON 輸出多一欄 `seat_used`(挑到的席名;用最外層時是 null)。
3. **`@Config(sdk=…)` 不算跳過候選**:`_TG_SKIP_ANN_RE` 拿掉 `Config\s*\(\s*sdk` 那一支,改成 `@Config(` 括號裡(同一行)出現 `minSdk` 或 `maxSdk` 參數才算。其他跳過註記(`Ignore`、`Disabled…`、`SdkSuppress` 等)不動。
4. **空樹起點與放行帶範圍**:`_choice_range` 給了 `--diff` 時,起點是空樹(完整 40 碼,或推送閘印的那種至少 7 碼的前綴、而且是空樹的前綴)就直接收成空樹,不要求是提交;終點仍要是提交。`lint-waive` 加 `--diff <A..B>`(只對 `choice:` 定位有意義:其他定位帶了、或跟 `--list`/`--ack` 一起用 → rc2 說明只給選擇點放行用),經 `cmd_lint_waive` → `_lint_waive_prep` → `_choice_waive_target` 傳給 `_choice_range`;沒帶照舊。`_choice_range` 多一個選填參數指定提示裡要叫人重跑的指令(預設照舊是 choice-points 的寫法「帶 --diff <A..B>」);`_choice_waive_target` 傳 lint-waive 的寫法,在主線上沒帶 `--diff` 時提示點名 `lumos lint-waive choice:<檔>:<行> --diff <A..B> --note …`。choice-points 的提示一字不改。
5. **文件**:Systems/規格閘 補一條 WHY(第 1、4 項);Systems/pitfalls-code-loop 補一條 WHY(第 1 項的新增告警閘);Systems/design-loop 補一條 WHY(第 2 項);Systems/test-guard 補一條 WHY(第 3 項,附 Robolectric 原始碼出處)。skills/lumos-project-notes/commands/ 裡講 `seat-check` 與 `lint-waive choice:` 的地方,補 `--seat` 與 `--diff` 的用法。

## 不做

- 放行清單、工具副本更新、純筆記提交讓表態過期:第一批設計審否決的方向,這一批不碰。
- 斷言搬進輔助函式被判「沒有斷言」(同一個實驗問題的後半):要追同檔私有函式,判法變大,另案。
- 新增告警閘的 `--worktree` 模式(`_lint_new_wt_verdict` 走 `_lint_wt_pairs`,不經 `_lint_new_changed_files`)與作弊比對(`_lint_new_guard` 走 `_tg_analyze`):實驗裡沒撞過工具副本被這兩條路算進去,不動。
- 推送前選測試子集的 `_test_suite_for_range`:只決定跑哪些測試,不決定小改動閘過不過,不動。
- 跨多行的 `@Config(` 註記:跳過候選本來就逐行比,不改成跨行解析。
- 其他還在的工具問題(清單在使用者私人實驗資料夾 tool-issues-status-2026-12-01.md)。

## 實務隱患

- 守衛面:不排除——第 1 項讓兩道推送閘少看一些檔。少看的只限 `_vendored_skip` 判原封不動的(內容指紋對得上安裝時記的);專案改過工具檔、或把自己的程式放成工具的檔名,指紋對不上,照樣進兩道閘。
- 守衛面:不排除——第 3 項讓 `sdk` 註記不再是跳過候選;依據是 Robolectric 不支援的版本會讓測試失敗而不是跳過。`minSdk`/`maxSdk` 照樣是候選。
- 守衛面:不排除——第 4 項讓放行可以帶任意範圍;放行的那一行仍要是那段範圍裡有壞法(或壞法不唯一)的改到的行,理由格式照舊,放行事件照舊記帳。
- 第 2 項把原本 vacuous 的派工單變成真的去查;`seat-check` 恆 rc0(壞輸入 rc2),變多的是 `unreported`/`out_of_scope` 觀測,帶 `--ledger` 時越界紀錄會多。
- 併發與交易:已排除:單人單機依序操作,沿用既有。
- 已排除:金流:只改工具的判斷與訊息,不碰付款或金額計算
- 已排除:對外送出:都在本機判,不對外送任何資料
- 已排除:不可逆:治理帳照舊逐筆追加,改回只要還原這次提交

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 原封不動的工具檔不算改動 | 既有 `_vendored_skip`(風險分級、派工鏡頭、選擇點已用) | [[Systems/arch-alignment-lens]] |
| `sdk` 不支援版本是失敗不是跳過;`minSdk`/`maxSdk` 單邊空範圍不排任何版本 | Robolectric 原始碼 `DefaultSdkPicker.configuredSdks`、`selectSdks`;`RobolectricTestRunner.getChildren`、`getAndroidSandbox` 的 `verifySdk` | https://github.com/robolectric/robolectric/blob/master/robolectric/src/main/java/org/robolectric/plugins/DefaultSdkPicker.java 、 https://github.com/robolectric/robolectric/blob/master/robolectric/src/main/java/org/robolectric/RobolectricTestRunner.java (2026-12-01 讀) |
| 派工單幾乎都寫成 seats 陣列 | 本 repo 卷證實測 | 實測 2026-12-01:governance/review-reports 底下 1263 份派工單,1259 份有 `seats` |
| 四組都是實際卡過的問題 | 分帳本實驗 | 實測 2026-12-01:對主線逐條查實驗紀錄 T9、T13/T50、T14/T26、T6/T7,四組都還在(私人資料夾 tool-issues-status-2026-12-01.md) |
| 改這批 | 使用者方向 | 使用者 2026-12-01:「無人值守，把這個實驗專案的經驗，優化落地到工具鏈」「接著做」 |

## 驗收條款

- [S1] 當消費專案的推送範圍只改了原封不動的工具副本與一支自己的程式檔,小改動閘的擴散維度 應 只算那支自己的檔 [test:t_small_change_skips_vendored]
- [S2] 當工具副本被專案改過(指紋對不上)、或被改名成專案自己的檔,小改動閘 應 照樣算改過或改名後的那支 [test:t_small_change_skips_vendored]
- [S3] 當消費專案的推送範圍新增了原封不動的工具主檔,新增告警閘 應 不把它列成太大沒檢查的檔,也不拿去掃 [test:t_lint_new_skips_vendored]
- [S4] 當派工單只有 `seats` 陣列、報告檔名是 `r2-正確性-sonnet.md`,seat-check 應 用 `正確性-sonnet` 那席的材料判,不回 vacuous;席名 `sonnet` 與 `正確性-sonnet` 並存時 應 挑完全相等的 `正確性-sonnet` [test:t_seat_check_reads_seats_array]
- [S5] 當派工單只有 `seats` 陣列、報告檔名對不上任何一席也沒給 `--seat`,seat-check 應 回 rc2 並列出席名 [test:t_seat_check_seats_unmatched_rc2]
- [S6] 當測試新增 `@Config(sdk = [34])`,跳過候選 應 不報;新增 `@Config(minSdk = 30)` 應 報 [test:t_tq_config_sdk_not_skip]
- [S7] 當 `choice-points --diff` 的起點是空樹(完整或 7 碼前綴),應 照空樹到終點那段算,不回「兩端要解得到提交」 [test:t_choice_range_accepts_empty_tree]
- [S8] 當在主線上 `lint-waive choice:<檔>:<行> --diff <空樹>..HEAD` 放行一行有壞法的改到的行,應 寫進放行檔;不帶 `--diff` 應 照舊擋並提示帶 `--diff` [test:t_lint_waive_choice_with_diff_on_main]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 消費專案、範圍改了 `scripts/lumos`(指紋對得上)與 `app/Foo.kt` | 擴散維度只看到 `app/Foo.kt` | 範圍 1;實驗 T9 |
| S2 | 消費專案、把原封不動的 `scripts/lumos` 改名成 `app/Bar.kt` | 擴散維度看到 `app/Bar.kt` | 範圍 1 只看新路徑 |
| S2 | 同上,但 `scripts/lumos` 多改一行(指紋對不上) | 擴散維度看到兩支檔 | 範圍 1 改過的照算 |
| S3 | 消費專案、範圍新增原封不動的 `scripts/lumos`、宣告了檢查工具 | 太大清單沒有 `scripts/lumos`,要掃清單也沒有 | 範圍 1;實驗 T9 |
| S4 | 派工單 `{"round":"r2","seats":[{"seat":"正確性-sonnet","materials":["a.patch"]},{"seat":"資安-sonnet","materials":["b.patch"]}]}`、報告 `r2-正確性-sonnet.md` 提到 `a.patch` | 用 `a.patch` 判、`vacuous` 是 false、`seat_used` 是 `正確性-sonnet` | 範圍 2;實驗 T13/T50 |
| S4 | 同上派工單、報告檔名 `r2-x.md`、帶 `--seat 資安-sonnet` | 用 `b.patch` 判 | 範圍 2 `--seat` 優先 |
| S4 | 派工單最外層 `materials: ["c.patch"]`、另有 `seats` | 照舊用 `c.patch`、`seat_used` 是 null | 範圍 2 最外層優先 |
| S4 | `seats` 有 `sonnet` 與 `正確性-sonnet` 兩席、報告 `r2-正確性-sonnet.md` | 挑 `正確性-sonnet` | 範圍 2 完全相等優先 |
| S4 | 同 S4 第一列、帶 `--ledger`、報告有一句錨不進材料的引句 | 越界紀錄的 `seat` 是 `正確性-sonnet` | 範圍 2 越界帳填挑到的席 |
| S5 | 同 S4 派工單、報告 `r2-x.md`、沒給 `--seat` | rc2,訊息含 `正確性-sonnet` 與 `資安-sonnet` | 範圍 2 對不上 |
| S6 | 新增一行 `@Config(sdk = [34])` | 沒有 `tq/skip-added` | 範圍 3;實驗 T14/T26;Robolectric 原始碼 |
| S6 | 新增一行 `@Config(minSdk = 30)` | 有 `tq/skip-added` | 範圍 3 單邊範圍 |
| S6 | 新增一行 `@Ignore` | 有 `tq/skip-added` | 範圍 3 其他註記不動 |
| S7 | `--diff 4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD`,HEAD 新增一行有選擇點的程式 | 列出那一行 | 範圍 4;實驗 T7 |
| S7 | `--diff 4b825dc..HEAD` | 同上 | 範圍 4 前綴 |
| S7 | `--diff 1234567..HEAD`(不存在) | 照舊「兩端要解得到提交」 | 範圍 4 只放寬空樹 |
| S8 | 主線、`lint-waive choice:app/Foo.kt:3 --diff 4b825dc..HEAD --note "等價:…"` | rc0、放行檔多一筆 | 範圍 4;實驗 T6 |
| S8 | 主線、同上不帶 `--diff` | rc2、訊息含 `--diff` | 範圍 4 原行為 |
| S8 | `lint-waive tq/skip-added:… --diff a..b` | rc2、說明 `--diff` 只給選擇點用 | 範圍 4 只限選擇點定位 |

## 回退

還原這次提交即可:四項都只改判斷、讀取與訊息;放行檔裡用 `--diff` 寫進去的放行跟沒帶 `--diff` 寫的是同一種格式,還原後照樣被讀。

## 天花板

1. 只修四組;實驗記的其他問題照樣在。
2. 第 1 項只認原封不動的工具副本;沒有安裝指紋清單的舊安裝一支都不跳(沿用 `_vendored_skip` 的保守做法)。
3. 第 3 項逐行比對,`@Config(` 跨行寫、`minSdk` 寫在下一行的漏報。
