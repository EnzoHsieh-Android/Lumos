severity: major

## F1 「suite 空就紅」跟「推標籤要過」互相打架
severity: major
blocking: 是。照字面實作會把推標籤判紅,屬於做出錯的行為。
引句:「空的或其他值算紅。推送事件只有推主線與推標籤會觸發這份流程。」
1. 輸入:推標籤。`prep` 被 `if:` 略過,`suite` 是空字串。
2. 照字面寫,「空的算紅」會讓推標籤永遠紅,違反 S2 與預期值表「推標籤,安全判定過、其他三個略過:過」。
3. 反過來改成「推標籤不看 `suite`」也不對。紅測試要求推標籤只有 `suite` 為空才過:`want` 只收 `("push","tag","",…)`,標籤配 `full` 或 `docs` 必須紅,否則真值表多判過。
4. 正確規則是「推標籤時 `suite` 必須為空;推主線與合併請求時必須是 `full` 或 `docs`」。spec 沒寫,只能從測試反推。
- file: `scripts/lumos_tests/test_ci_all_green.py:43`

## F2 新測試會隨工具包裝進消費專案,在那裡直接翻紅
severity: major
blocking: 是。照字面實作(測試已寫好)會讓有 `ci.yml` 的消費專案跑全套時紅。
引句:「當讀真的流程檔時,總結工作 應 叫 all-green、永遠執行、接了每個工作」
1. `lumos update` 把所有測試分檔併成單檔 `scripts/test_lumos.py` 裝進消費專案。
   - file: `scripts/lumos:45710`(`_suite_bundle`)
2. `scripts/ci_all_green.py` 不在 `_VENDORED_TOOLKIT`,不會裝過去。
   - file: `scripts/lumos:45297`
3. 唯一的守門是 `_need_src(".github/workflows/ci.yml")`。消費專案很常有同名的自家流程檔,守門放行,讀到的是別人的流程檔。
   - file: `scripts/lumos_tests/test_ci_all_green.py:13`
4. 我實測過:在臨時目錄照安裝清單組出消費專案,放一份只有 `build` 工作的 `ci.yml`,跑 `-k ci_all_green`,結果是 1 passed、22 failed。紅因包括 `can't open file '…/consumer/scripts/ci_all_green.py'` 與「★前置★ 有 all-green 工作」。
5. 該做的是讓守門也要求 `scripts/ci_all_green.py`,比照既有的 `_need_src("scripts/push_queue.py")`。`_cag_load` 與 `_cag_run` 兩條路都要涵蓋。spec 的範圍與實務隱患都沒提到工具散佈這條路。

## F3 紅燈時 `ci-wait` 的日誌尾段可能被總結工作自己的輸出佔掉
severity: minor
blocking: 否。失敗步驟名稱仍列得出來,受損的是診斷內容。
引句:「總結工作本身要一台機器,排在最後,不會讓同時佔用的台數變多」
1. 任一工作紅時,`all-green` 一定跟著紅,多一份失敗日誌。
2. `_ci_fail_log` 只取 `--log-failed` 合併輸出的最後 40 行。
   - file: `scripts/lumos:92006`
3. ⚠ 如果總結工作的日誌排在最後(它最後才建立;排序我沒能在線上驗),尾段會是它的內容。那一步的日誌開頭會展開多行的 `NEEDS` JSON,再加判定輸出,接近 40 行,真正的測試斷言就看不到了。
4. spec 沒要求壓短輸出,也沒要求調整取尾段的方式。`failed_step` 也會固定多一段 `all-green/…`。

## F4 開保護的上線順序沒寫
severity: minor
blocking: 否。保護設定由使用者開,不影響這次實作的正確性。
引句:「改 repo 的保護設定:由使用者那邊開。」
1. ⚠ GitHub 的必要檢查也會作用在直接推主線:新提交還沒有 `all-green`,而這份流程要推上 main 之後才會跑。指名之後,直接推主線會被拒,除非保護設定允許繞過。S2 與 S6 的「推主線只改文件」正是直接推主線的情境。
2. 指名時已開著的合併請求,舊執行裡沒有 `all-green`。重跑用的是舊流程檔,要有新的推送或關掉重開才會出現。
3. 正確順序是:先合進主線、S6 三次都看到、再指名;並寫明指名後主線只能走合併請求。spec 只寫了回退順序。

## F5 「只跑一個工作」「三個工作」的說明會過期
severity: minor
blocking: 否。只是文件精度。
引句:「改既有四個工作的內容。」
1. 加了 `if: always()` 的工作後,推標籤會跑兩個工作。
2. 以下幾處會變成假話:
   - file: `.github/workflows/ci.yml:8`,`on:` 裡的「tag 只跑 security_tag 那一個工作」。
   - 同檔 `security_tag` 上方的「tag 推送只跑這一個工作」。
   - 同檔開頭的「拆成三個工作」。
   - file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:22`,摘要的「拆成三個工作(推 tag 另有一個只跑安全證據判定的工作)」。
3. `lands_in` 有列 `bound-tests-gate`,但 spec 沒寫要改哪句。「不做:改既有四個工作」容易讓實作者連 `security_tag` 上方的註解也不敢動。

## F6 新的必要檢查腳本沒進錨點清單,也沒說為什麼不進
severity: minor
blocking: 否。仍有代碼審把關。
引句:「改這支腳本或流程檔的合併請求,可以把判定改鬆:跟改任何檢查一樣,靠代碼審。」
1. `ANCHOR_FILES` 收的是會自動跑的守衛與驗證器,例如 `scripts/test_autonomous_loop.py`、`scripts/push_queue.py`。改它們要經 `anchor approve`。
   - file: `scripts/lumos:47990`
2. `scripts/ci_all_green.py` 會成為主線保護指名的檢查,把它改成恆回 0 不需要任何簽章。「跟改任何檢查一樣」與現況不符:多數守衛在代碼審之外還有錨點。
3. 紅測試 `test_ci_all_green.py` 是分檔,會被簽章蓋到,所以有一層間接保護。被守的腳本本身沒有。

## F7 總結工作自己需要什麼步驟沒寫
severity: minor
blocking: 否。漏了多半會在第一次線上執行就紅,不會靜默放行。
引句:「腳本自己讀流程檔的工作清單」
1. 要讀流程檔與腳本就得有 `actions/checkout`。spec 沒寫,`t_ci_all_green_wiring` 也沒驗;漏掉的話本機全綠、線上才紅。
2. Python 版本沒指定。其他工作都釘 3.14,不裝的話拿到的是執行機內建版本。
3. `timeout-minutes` 沒寫。既有三個工作由 `t_ci_yml_matrix_and_gates_shape` 要求必須有,新工作漏掉就是預設 360 分鐘。

## 固定席與落點節點
- **`Systems/bound-tests-gate`**:合約是 code-loop check 對固定席綁定測試逐支真跑。這次不動 `gates` 的步驟,也不動 `scripts/lumos`,合約**不受影響**。它摘要裡的工作數量描述會過期,見 F5。既有讀 `ci.yml` 的測試(三個工作形狀、工具同步、下載認證、`concurrency`、drift 與 reread 步驟)在流程檔尾端加工作時,照它們的切法判讀不會翻紅。這是讀碼判斷,我沒有跑那些測試。
- **`Systems/檢查全綠總結`**:唯一的 `RULE:` 是名稱固定 `all-green`,設計照做,**不影響**。

## 實務隱患逐類
- **併發**:合併請求有新推送時舊執行被取消,`always()` 的總結仍會跑並判紅,只影響舊提交。同一個頭提交關掉重開時,舊執行的結果會留在該提交上。⚠ 這會不會讓 `ci-wait` 判紅,取決於 GitHub 給整趟的結論,我沒能驗,不列為 finding。
- **效能與資源**:多一台短時間的機器,無 finding;逾時上限見 F7。
- **回滾**:spec 寫的「先拿掉保護再還原」正確。
- **上線順序**:見 F4。
- **守衛面**:見 F6。
- **工具散佈**:見 F2。
- **金流、對外送出、不可逆**:不碰。

## 其他各節
「為什麼」、需求原話、重述、工作單、範圍、依據來源:已讀,無 finding。`[skip ci]` 那條隱患也沒有問題。

我在 repo 裡只跑了 `-k ci_all_green`(紅,屬預期),沒改任何檔。那次測試紅了,留下一個暫存現場 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-lumn86up`。它在我被允許刪的那一層之外,所以沒刪,請編排者處理。我自己的 `/tmp/lumos-seat-work/檢查全綠總結/整合-sonnet` 已刪。

總結:最嚴重等級 major,blocking 共 2 條(F1、F2)。
