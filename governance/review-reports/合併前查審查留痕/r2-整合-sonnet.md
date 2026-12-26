severity: major

## Finding

### F1 健檢範本在預設分支不叫 main/master 的專案,新功能分支第一次推會從空樹算而紅
severity: major
blocking: 是 — 照字面實作,貼了範本的專案連只改文件的分支第一次推都會紅
引句:「裡面含補本機主線那行,分支名用預設分支。」

敘述與佐證:
- 範本在推任何分支時都跑。算範圍的表格要求推送時 `before` 原樣交出,新分支就是 40 個 0。
- `code-loop check` 拿到全零起點後走 `_lens_push_base`(file: `scripts/lumos:96164`),它只靠 `_mainline_ref` 找主線。
- `_mainline_ref`(file: `scripts/lumos:96866`)只認 `main`/`master` 與它們的 upstream。所以「補本機 develop」或「補本機 trunk」完全沒作用,起點會落到空樹。
- 漂移範本不受影響,它走的是 `_push_range_start`。
- 實跑重現(用現有程式;`--strict` 還不存在,這條路跟它無關):
  - 專案預設分支 `develop`,底下已有一支呼叫 `requests.post` 的 `app.py`。
  - 功能分支只加 `README.md`,照範本補本機 `develop` 與 `origin/HEAD`。
  - 跑 `code-loop check --diff 000…0..<頂端> --branch feat/x`,離開碼 1。
  - 輸出是「有 2 題效能檢核適用」,範圍是 `4b825dc6..`(空樹),要求替整個專案的舊碼表態。
- S7 寫的「兩種事件都跑得動」因此不成立。
- 修法要在計劃裡寫死一種:`ci-range` 在推送且全零或舊頂端找不到時,用 `_push_range_start` 算起點;或範本的推送條件只留預設分支。

### F2 用「命令開頭那支程式找不找得到」判工具沒裝,會把逾時與建置失敗判成沒裝而放行,或反過來
severity: major
blocking: 是 — 嚴格旗標要堵的「判不出就放行」在這裡會照樣放行
引句:「檢查命令開頭那支程式在這台機器上找不到(工具沒裝,那道檢查的既有規則)」

敘述與佐證:
- 現成的判法是 `_lint_new_cli_missing`(file: `scripts/lumos:54214`),照抄計劃字面就會沿用它。它取第一個不含 `=` 的詞去 `shutil.which`。
- **整專案命令**的標準寫法是 `{LUMOS} dotnet-sarif …`、`{LUMOS} xcodebuild-sarif …`(file: `scripts/lumos:59802`,手冊也這樣教)。
  - 本機實測 `shutil.which("{LUMOS}")` 回 `None`。
  - 所以這類命令逾時、建置失敗、沒產出報告,全會被記成工具沒裝,嚴格旗標下放行。
  - 現有印訊息的地方刻意用 `None if u.get("project")` 排除它們(file: `scripts/lumos:54235`),計劃沒有提。
- 如果改成先把 `{LUMOS}` 換掉再找,第一個詞永遠找得到。這時 ubuntu 機器上沒有 xcodebuild 或 dotnet 會變成「判不清」而紅,違反同一段的「工具沒裝不算」。
- **檔案命令**寫成 `cd web && npx eslint …` 時,第一個詞是 `cd`。本機(macOS)找得到 `/usr/bin/cd`。⚠ 一般 Ubuntu 沒有這支執行檔,我沒在 Linux 上實測。若是如此,線上的逾時會被當沒裝而放行,本機測試卻是綠的。
- 另外,`undone` 裡的 `cmd` 被截成 80 字(file: `scripts/lumos:61023`),判定要在截斷前做。
- 計劃需要寫明:整專案命令怎麼算沒裝(例如一律判不清,或由轉接指令回報缺哪支工具);檔案命令遇到殼層內建詞或括號時算判不清。

### F3 新指令與新擋下種類要登記的地方沒列全
severity: minor
blocking: 否 — 既有測試會抓到
引句:「`code-loop check` 那一列加嚴格旗標、新指令 `ci-range`。」

敘述與佐證,要補的地方:
- `HELP_WHEN`(file: `scripts/lumos:118378`)。
- `EVIDENCE_FREE` 的最上層那一組(file: `scripts/lumos:118636` 附近)。
- 頂層指令總數 116 要改成 117:`skills/lumos-project-notes/reference.md:121` 與 `ARCHITECTURE.md`。守衛在 `scripts/lumos_tests/test_082_room_mig.py:867`。
- `_CL_KIND_SAY` 要加 `not_judged`(file: `scripts/lumos:116158` 附近;守衛是 `t_cl_kind_say_covers_reason_kinds`)。

精簡版產生器 `slim-gen.py` 的保留清單不用加。`push-summary` 只讀推送前掛鉤的種類,掛鉤不帶 `--strict`,不受影響。

### F4 專案用壓縮合併或變基合併時,合併請求綠、合進主線紅,範本沒講
severity: minor
blocking: 否 — 主線那道的判法不是這次改的,缺的是範本說明
引句:「兩邊用的是同一段程式、同一組輸入。」

敘述與佐證:
- 認分支那側留痕的 `_codeloop_merge_side` 要求被查版本剛好兩個母(file: `scripts/lumos:103883`)。
- 壓縮合併後主線上是單母提交,分支名下的紀錄認不到。高風險或有題要表態的改動,會在合併請求綠、主線紅。
- 範本是給消費專案貼的,而「合併提交就是主線會長的樣子」只在一般合併成立。範本註解與〈實務隱患〉要寫明這個前提。

### F5 範本註解漏了 Python 3.14
severity: minor
blocking: 否 — 紅的時候 lumos 會自己說明原因
引句:「說明寫成註解:要抓完整歷史、專案裡的 lumos 太舊會因為不認得指令而紅,先更新。」

敘述與佐證:
- 既有的漂移範本在註解裡寫明要用 `actions/setup-python` 設 3.14,舊版回 2(file: `scripts/lumos:87711` 起的 `_DRIFT_CI_STEP`)。
- 新範本只是一個步驟,貼到沒設 Python 版本的工作裡會直接紅。

### F6 回退沒算到已經貼了範本的專案
severity: minor
blocking: 否 — 只影響回退那一次
引句:「還原這次提交即可。檢查全綠的名稱沒變,主線保護設定不用動。」

敘述與佐證:
- 消費專案照健檢貼了 `ci-range` 與 `--strict` 之後,本 repo 還原提交,它們一跑 `lumos update` 就拿到沒有 `ci-range` 的版本,線上一直紅。
- 〈回退〉要加一句:貼過的專案要同時拿掉那一步。

## 各節
- **為什麼、需求原話、重述、工作單、裁定修改、範圍**:已讀,無 finding。
- **算範圍的指令**:本專案只推主線,已讀無 finding;消費專案的推送形狀見 F1。
- **流程檔**:已讀,無 finding。會讀流程檔原文的既有測試(指紋、`if: github.event_name == 'push'` 那句)計劃已點名。
- **嚴格旗標**:見 F2、F3。`_CodeloopKg` 接得上。提醒實作者:線上不帶 `--keep-going`,`hit()` 不會替你補 `reason_kind`,擋下的 dict 要自己帶字面的 `not_judged`。
- **紅燈訊息**:`_merge_side_caught_up` 確實只有一個呼叫端(`scripts/lumos:103893`),沒有測試直接呼叫它,改回三個值可行。`git log --remerge-diff --name-only -z` 在 git 2.54 臨時 repo 實跑,中文檔名、只改權限、帳本衝突都照計劃描述列出。
- **健檢**:見 F1、F4、F5。
- **要一起改的說明**:見 F3。
- **不做、預期值表、驗收條款、依據來源**:已讀,無另外的 finding(S7 受 F1、S5 受 F2 影響)。重放腳本改走新指令可行。
- **審計修正紀錄**:已讀,無 finding。

## 實務隱患逐類
- **併發**:無。新指令唯讀;同一合併請求有新推送會取消舊的那趟;線上帳寫在用完即丟的機器上。
- **效能**:無新風險。分類只在擋下時跑,候選受 20 個提交的視窗限制。
- **資源**:無。`--remerge-diff` 只在擋下時對少量提交寫暫時物件。
- **回滾**:見 F6。
- **相容(消費專案)**:見 F1、F4、F5。
- **相容(舊版 lumos)**:推送前掛鉤不呼叫新指令與新旗標,無影響;線上範本遇舊版會紅,計劃已寫明。

## 圖譜固定席
- **Issues/合併請求時不查審查留痕…**:不破壞,這份就是在解它。
- **Systems/檢查全綠總結**:不破壞。工作名、`needs`、`EXPECTED` 都不動,只是 `gates` 在合併請求會多幾步能紅。
- **Systems/存量漂移守衛**:不破壞。漂移那步的參數不變,起點仍由主程式算;「push 事件」那句要改,計劃已列。
- **Systems/bound-tests-gate**:不破壞它的合約行。線上照舊設 `LUMOS_SKIP_BOUND_TESTS`,合約測試不重跑。
- **Systems/pitfalls-code-loop**:本專案不破壞。推送前掛鉤與 `--push-old` 不動,不帶 `--strict` 時行為不變。
- **Systems/筆記內容閘**:不破壞。筆記形狀那步只換起點來源。
- **Systems/筆記內容審**(回頭重讀的家,不在固定席):不破壞。線上不帶 `--gate`,仍只提醒。

實驗只在 `/tmp/lumos-seat-work/合併前查審查留痕/整合-sonnet` 做,做完已刪;repo 沒有改動,測試總檔沒跑。

最嚴重等級:major;blocking 共 2 條(F1、F2)。
