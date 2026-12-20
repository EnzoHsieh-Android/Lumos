severity: major

我讀完整份 spec,逐節核對了程式碼。交叉引用(四篇 Issues、Verification、Projects 計劃、`_kill_gkey_label`、`_bt_multi_detail`、`_BtTails` 等)都存在。幾個極端輸入我實際跑過 `_kill_fail_excerpt`(跑完已刪除暫存目錄)。

## 逐項

1. 位置:〈範圍〉4、預期值表 S4 第一列。
severity: major
blocking: 是(S4 的要求在真實輸出長度下做不到,實作者會照字面做出只講第一組的版本)
   - 問題:要「每組都講」,卻只說受 `_CHOICE_REASON_MAX`(300 字)管,沒定每組分多少。`_kill_fail_excerpt` 每段可到 800 字,Gradle 的 `* What went wrong:` 區塊加改法一句就超過 300 字。照字面「接成一串再截 300」,第二組以後都被截掉。預期值表的測資用短摘錄才會過。組數多時(8 個模組)平均每組不到 40 字,連改法那一句都放不下。
   - 引句:「原因開頭「基準不綠沒跑」,兩組的摘錄都在原因裡,總長不超過原因上限」
   - file: `scripts/lumos:99998` 是 `_choice_kill_judge` 的呼叫處。file: `scripts/lumos:100029` 在 `[:_CHOICE_REASON_MAX]` 又截一次,而且前面還有「跑不出結果:」前綴要吃字數。
   - 缺的是每組預算的算法,以及組數超過預算時怎麼表示(例如「另有 N 組」)。

2. 位置:〈範圍〉1 與〈實務隱患〉(只提長度上限,沒提換行)。
severity: major
blocking: 是(低風險推送最常走的放行路徑看不到新原因)
   - 問題:`_kill_fail_excerpt` 用 `\n` 接多行。新的說明欄放進 `受波及合約測試:…` 那一句後,第二行起以後的摘錄不會被掛鉤轉印。
   - 佐證:file: `scripts/hooks/pre-push:714` 在 rc=0 路徑是 `grep -E "$_cl_ok_forward_re"`,逐行比對。file: `scripts/hooks/pre-push:36` 的樣式只認 `提醒|受波及合約測試|表態閘|安全證據`。
   - 後果:低風險、只提醒的紅,輸出只剩 `rc=1 ` 和摘錄第一行。Gradle 篩選對不到的原因在 `* What went wrong:` 區塊的後面幾行,正是被丟掉的部分。
   - 對照:選擇點端用 `" ".join(excerpt.split())` 壓成單行(file: `scripts/lumos:98922` 附近的 `_choice_kill_reason`)。spec 沒說合約閘的說明欄要不要壓單行。

3. 位置:〈範圍〉6。
severity: major
blocking: 是(這次改動要講「真話」,這句在部分情況是假話)
   - 問題:固定句「這個平台的綁定測試一支都沒跑」,同時要求「全部或部分是表有錯」都用它。實際上有些表錯是逐支的,不是整個平台的。
   - 佐證:file: `scripts/lumos:92147` 的 `_module_cmd_items`。「一半表內一半表外」、「資料夾列不出來、索引不完整」、「平台根取不到絕對路徑」都只讓單一支測試證不出。只有 `module_cmds_error` 才是「這個平台的綁定測試都判證不出」。
   - 後果:同平台其他測試照常跑過,卻被說成一支都沒跑,跟「點名數量照實」互相矛盾。
   - 還有一個缺口:兩個平台都有表錯時,「這個平台」指哪個也沒定義。
   - 引句:「開頭換成自己的一句「模組指令表有錯,這個平台的綁定測試一支都沒跑」,點名數量照實(幾支受影響)」

4. 位置:〈範圍〉1,把 `_kill_fail_excerpt` 套到「所有」跑測試的閘。
severity: major
blocking: 是(統一規則會讓非 Gradle 平台的原因比現在更差)
   - 問題:這支函式的挑行規則是為 Gradle 與 pytest 寫的。只要挑到任何一行,就不會退回結尾。
   - 實測一:Go 風格輸出 `error: retry connecting` 加 `--- FAIL: TestA` 加 `FAIL pkg`,摘錄只剩 `'error: retry connecting'`。真正的失敗被丟掉,比現在的 `tail[-120:]` 還差。
   - 實測二:輸出前面有 200 行 `e: …`,後面才有 `* What went wrong:` 加 `No tests found for given includes`,800 字上限擠掉了那句,結果 `"No tests found" in ex` 是 `False`。
   - 實測三:色碼夾住 `\x1b[1m* What went wrong:\x1b[22m` 時沒有一行被挑到,退回結尾 800 字,而且原樣帶著 ESC。這個函式不剝色碼,只有 `_kill_gradle_tests_hint` 會剝。
   - 實測四:空輸出得到 `''`,說明欄只剩 `rc=1 `。`_run_no_result_why` 還會寫「(沒有輸出)」,新函式沒有。
   - 對照:預期值表 S1 第三列只測 Gradle 一般斷言失敗,沒有一列是非 Gradle、被雜訊行吸走、色碼、空輸出。
   - 缺的是:挑不到「失敗行」(不是任何一行)時要退回結尾,以及結尾要補在摘錄後面,不是二選一。

5. 位置:〈範圍〉2,「新判斷放在 C# 與 Python 兩個分支之前」,對「任何測試平台」。
severity: major
blocking: 是(判定放行位置寫錯會改掉既有保護)
   - 問題一:Python 分支有一條明文例外,AssertionError 的 traceback 是真的紅(file: `scripts/lumos:91773` 的 `_run_no_result` 說明)。放在前面,只要輸出裡出現「No tests found for given includes」這句字面,就先回真。
   - 具體情境:這個 repo 自己的 `test_lumos.py` 失敗時,斷言訊息會印出這句。這份計劃的 S2 新測試就在紅燈階段,會被判成弱證據。
   - 問題二:spec 對這句寫的是「有那一行」,沒說是整行相等還是子字串。對照 `_kill_gradle_tests_hint` 是整行比對,而且先剝色碼。
   - 問題三:Gradle 帶 `--continue`,或平行執行時已經在跑的任務,A 模組真的執行並斷言失敗、B 模組「No tests found」會同時出現。這時規格閘把真紅判成弱證據,與 spec 宣稱的「一支都沒跑」不符。要加上「輸出裡沒有任何逐支測試結果行(` FAILED` 或 ` PASSED`)」才成立。
   - 缺的是:限定 Gradle 平台才判,或至少放在 Python 與 C# 分支之後。

6. 位置:〈範圍〉7 第一點,列出五種加兩種。
severity: major
blocking: 是(S7 要補的是「安靜放行」,這一條被漏掉)
   - 問題:`_cl_say_bound` 只處理 `unfilterable`、`green`、`red`、`no-config`。`whole-suite-deferred`(低風險推送、測試指令沒有 `{method}`,低風險這次整批不跑)沒有分支。
   - 佐證:file: `scripts/lumos:106849` 的 `_cl_say_bound`。file: `scripts/lumos:92697` 附近該狀態只寫帳、回傳字典,不印。
   - 後果:這是推送時「合約測試完全沒跑」且一個字都不印的路,而且是 Gradle 專案低風險推送的常態。spec 的新表沒有它,又沒寫在〈不做〉裡。

7. 位置:〈範圍〉5,旁路字典 (節點, 平台, 方法) → (模組, 實際指令)。
severity: minor
blocking: 否(輸出少一點資訊,不會做出錯誤系統)
   - 問題:同名測試在多個表內模組時,每條指令都跑,旁路只填「最差那一條」。這是現有契約:file: `scripts/lumos:92221` 的 `_run_bound_tests` 說明寫「旁路都是一支測試一格,多條時填最差那一條的」。
   - 後果:「講每支測試用哪個模組、哪條指令」在多模組同名測試上只講一個。兩條都綠時,排序在前的那條蓋掉另一條,看不出跑錯模組。spec 沒處理。
   - 另有:JSON 每支的欄位名與形狀沒定。綠的時候 `_bound_tests_check` 回傳只有 `ran` 計數,沒有逐支清單,「截短」到幾個字也沒定,測試數多時 JSON 會長大。

8. 位置:〈範圍〉1,宣稱規格閘的相依回歸也一次拿到。
severity: minor
blocking: 否(原因在 80 字外被截,不影響判定)
   - 佐證:file: `scripts/lumos:17843` 相依回歸的紅寫成 `紅({str(detail)[:80]})`。說明欄以 `rc=1 ` 加摘錄的前導行(`* What went wrong:`、`Execution failed for task …`)開頭,80 字內到不了原因行。
   - 補充:spec 沒提這處截 80 字。

9. 位置:〈範圍〉1 與〈範圍〉7(跳過句帶使用者留痕說明)。
severity: minor
blocking: 否(單人信賴模型下是紙面風險,但寫成規則時該講)
   - 問題:新增的外來文字(測試輸出摘錄、`--note`)沒說要消毒、也沒說上限。`_kill_fail_excerpt` 不剝 ESC 或控制字元。`_cl_say_bound` 現有的 print 是直接印 `bt.get('reason')`。
   - 佐證:file: `scripts/hooks/pre-push:683`、`:688` 的 `grep -q "受波及合約的測試沒過"` 與 `"tier=high 且"` 吃整份輸出。〈實務隱患〉只擋固定句撞字串,沒擋「摘錄或 note 裡剛好有這兩串」造成的假逃逸帳。
   - 補充:`--note` 在 skipped 路徑原樣印出,可以是多行、很長。

10. 位置:〈範圍〉3。
severity: minor
blocking: 否
    - 問題一:摘錄只用 `_kill_excerpt_show`(最多 12 行)。同一個壞基準會對每個「配方 × 測試」各產一列 abort,每列都帶同一份摘錄(file: `scripts/lumos:35349` 逐列放 `fail_excerpt`)。人手跑 `lumos guard kill` 有 N 條配方時會重複印 N 次,spec 沒要求去重。
    - 問題二:`--json` 時 stdout 要維持一行 JSON(`guard-kill` 的 INVARIANT)。spec 沒寫摘錄只在非 `--json` 的那個分支印。abort 是 rc2、屬 INVARIANT 的範圍外,但這是實作時會踩的地方。

11. 位置:〈實務隱患〉第二條,「不然長摘錄會讓整筆寫不進去」。
severity: minor
blocking: 否
    - 佐證:file: `scripts/lumos:2297` 的 `_gate_event_fit` 說明寫「再超過照寫(帳的寫入端沒有硬上限,4096 是讓帳長得慢的政策值)」。不會「寫不進去」。
    - 另有:縮減只對清單(`list_key`)有效。新增的原因串是純字串,「納進縮減規則」無從縮,要靠自己的字數上限。spec 對這串只說「同一串」,沒給上限。

12. 位置:〈範圍〉6。
severity: minor
blocking: 否
    - 問題:`_bound_tests_check` 紅燈時只列紅的(`red[:6]`),證不出的(含表有錯)不講。表寫錯加另一支紅同時發生時,表的問題要等紅修好、下一次推送才看到。`unfilterable` 的原因只取 `_bad[0]`(file: `scripts/lumos:92776`),多種原因混在一起時只講第一種。spec 只處理單一路徑。

13. 位置:〈實務隱患〉,「已排除:對外送出:…只改印出與帳上的字」。
severity: minor
blocking: 否
    - 問題:合約閘與選擇點的治理帳都是版控帳(`_GOV_LOCAL_PAIRS` 沒有 `bound-tests`、`choice-kill`),會被提交推上遠端。S4 在帳上多一欄失敗摘錄,`_kill_mask_paths` 只遮路徑與家目錄,測試輸出裡的字面秘密不會被遮。
    - 判斷:這個專案的信賴原則偏寬,排除理由實務上成立,但字面上漏了「帳是推上遠端的」這層。

## 實務隱患逐類

- 併發:無。旁路字典在 `_judge` 裡由主執行緒組,工作者只回 `(rc, 輸出, …)`,見 file: `scripts/lumos:92221` 的 `_one` 與 `_judge`。
- 效能:無。每條指令的輸出上限 256KB(`_KILL_OUT_CAP`),摘錄與 Gradle 判讀都是逐行線性。同一條整套指令對 N 支綁定各算一次摘錄,N 到數百也只是秒級。
- 資源:有,見第 1、11 點(原因串與帳欄長度)。
- 回退:無。新欄位附加,舊讀者不讀。
- 金流、不可逆:排除理由成立。對外送出:見第 13 點。

## 固定席

- `Systems/bound-tests-gate`(INVARIANT:「證不出跑過」擋推送、rc1):不影響擋與不擋的判定。S6 只換說明文字與帳上硬擋欄的記法,rc 與 `blocked` 不動。
- `Systems/guard-kill`(rc 優先序、`--json` 純淨):不影響優先序。S3 只在 abort 後多印摘錄。`--json` 的純淨要求見第 10 點。
- `Systems/規格閘`、`Systems/pitfalls-code-loop`:沒有 ★INVARIANT★ 條目,不影響。

總結:最高等級 major,blocking 6 條。
