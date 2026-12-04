severity: major
以下 findings 都是照字面實作後會壞的輸入;對每個引用的函式我都開了檔、並實際執行過。

## Findings

1. **選擇點那一格在「合併過主線再推」時會多算別人的檔**
severity: major
   blocking: 是——印出的支數與 spec 自稱的「實際比對的範圍」對不上,屬於印錯。
   - spec 位置:〈用詞〉沒看的檔・選擇點、〈範圍〉4。
   - 問題:spec 規定選擇點那格在推送判定用「它拿到的推送範圍」,也就是 hook 傳進來的 `remote_sha..local_sha`。選擇點推送前那道真正比對的範圍不是這個。它帶 `push=(遠端, ref)` 時走 `_push_range_start`,起點是跟主線的分岔點。`_codeloop_guard_verdict` 手上只有 `marker_branch` 與 `at_sha`,沒有遠端名,重現不了那個範圍。
   - 重現:C# 專案已推過分支。再把 main 併進來(帶進別人 40 支 `.cs`)後推送,範圍是 `remote_sha..local_sha`。`git diff` 兩點範圍是樹差,會把主線帶進來的 `.cs` 全算進「選擇點 N 支 .cs」。作弊比對那格走 `_tg_start` 的分岔點,不會算進去,所以同一次推送三格口徑不一。
   - 同檔的 `_codeloop_disp_range` 就是為了避開這件事而寫的,spec 沒用它。
   - 引句:「選擇點那道實際比對的範圍(指令是 `_choice_range` 算出的範圍,推送判定是它拿到的推送範圍)」
   - file: `scripts/lumos:85418`(`_choice_push_range`)
   - file: `scripts/lumos:18037`(`_choice_push_round` 帶 push 呼叫)
   - file: `scripts/lumos:86596`(verdict 內用 `_codeloop_disp_range` 避開主線)

2. **`last_unseen` 的填入時機沒定,有放行早退路徑會漏印**
severity: major
   blocking: 是——漏印正是這份計劃要消滅的靜默。
   - spec 位置:〈範圍〉4 第一條。
   - 問題:只說「判定那一步」填、開頭清空,沒說填在哪。`_codeloop_guard_verdict` 有多條不經過 3.6 的「放行」早退,例如:
     - `not marker_sha`
     - `mb == head`
     - 算不出 merge-base
     - `_lens_push_base` 回 None
     - `_codeloop_pitfalls_tier` 失敗,回 `_fin(pf_fail)`(`blocked: False`)
   - 重現:C# 專案推送時 pitfalls 子程序回非零,走到 `return _fin(pf_fail)`,rc 0 放行。若 unseen 填在 3.6 附近,`last_unseen` 仍是 None,`_cl_say_ok_extras` 什麼都不印。
   - 另一個矛盾:第三格「閘是 off 時不算」。off 有三個來源:`cfg["mode"]`、環境變數 `LUMOS_SKIP_LINT_NEW=1`、`_lint_new_relax` 放寬。唯一涵蓋全部的是 3.6 之後的 `last_lint_new["status"] == "off"`。但這個值要等 3.6 才有。填在 3.6 之前就只能讀 `cfg["mode"]`。
   - 重現:`LUMOS_SKIP_LINT_NEW=1 git push`(spec 自己列的逃生口)時,第三格仍印「新增告警閘 N 支 .cs」。
   - 引句:「結果存在 `_codeloop_guard_verdict.last_unseen`(開頭跟其他 `last_*` 一起清空)」
   - file: `scripts/lumos:86573`(pf_fail 早退)
   - file: `scripts/lumos:86639`(3.6)
   - file: `scripts/lumos:46955`(`skip_env`)

3. **「每行不超過一百字」做不到,S4 的斷言在真實輸入下會紅**
severity: major
   blocking: 是——spec 自己的驗收條款與現有輸出矛盾。
   - spec 位置:〈用詞〉沒看提醒行、〈範圍〉5、S4。
   - 重現一,算不出來那行:原因是 `_sc_changed_files` 的 `f"範圍 {git_range} 算不出來"`。範圍是兩個完整 40 碼 sha,整行 `提醒:沒看的檔算不出來(範圍 <40>..<40> 算不出來)` 共 103 字。逾時的原因更長,`TimeoutExpired` 的字串帶整條 git 命令。
   - 重現二,自動放行那行:`_cl_say_lint_ok` 的 `_bits` 嵌入無上限的 `autopass_reason`,例如 `_lint_new_changed_files` 的「git 算不出 {range} 這段差異:{stderr[:120]}」。照 spec 改成「提醒:」開頭後,實測長度 142。
   - 重現三,not-checked 那行:`_bits` 全開時約 118 字。
   - 重現四,多副檔名:test-guard 那行把「測試檔/正式碼」乘上副檔名,三種副檔名就超過一百字。
   - spec 只對副檔名那一段寫了「超過三種」的收斂規則,對原因與既有 `_bits` 沒有截斷規則。
   - 引句:「整行不超過一百字」
   - file: `scripts/lumos:17155`(`_sc_changed_files` 的原因字串)
   - file: `scripts/lumos:87514`(`_cl_say_lint_ok`)

4. **〈用詞〉對 `load_platforms` 的描述不實,空 `platforms` 加有效 `test_profile` 會被靜默跳過**
severity: minor
   blocking: 否——輸入偏冷門,判準是只造成漏提醒、不改 rc。
   - spec 位置:〈用詞〉測試平台宣告末句、S5。
   - 問題:spec 說「`platforms` 是空物件時它都回 csharp-xunit 預設」。實測 `load_platforms(cfg={"platforms":{}, "test_profile":"kotlin-junit"})` 回 kotlin-junit(`platforms: None` 同樣),因為空 `platforms` 走 legacy 分支沿用 `test_profile`。
   - 重現:設定檔是 `{"platforms": {}, "test_profile": "csharp-xunit"}`。工具鏈其他地方都把它當 csharp-xunit,新規則判成「沒宣告」、整道不唸。S5 還把空物件釘成「不印」。
   - 引句:「因為沒設定、打錯 profile 名、`platforms` 是空物件時它都回 csharp-xunit 預設」
   - file: `scripts/lumos:6522`(`load_platforms` legacy 分支)

5. **S3「改名與刪檔只算進作弊比對」對「改名且有改內容」不成立**
severity: minor
   blocking: 否——只影響測試造的輸入能不能對上,不影響 rc。
   - spec 位置:S3、〈用詞〉沒看的檔。
   - 問題:選擇點與新增告警閘的口徑是「新增行數大於 0」。改名加改了內容的檔,numstat 的新增欄大於 0,三格都會算到。只有純改名(0/0)才符合 S3 的字句。
   - 另一個落差:`_sc_changed_files` 沒帶 `-M`,改名偵測看使用者的 `diff.renames`。`_tg_changes` 明寫 `-M`。`diff.renames=false` 時同一個改名在 unseen 計成兩支(刪加增),作弊比對那邊計成一支。
   - 引句:「改名與刪檔只算進作弊比對那一格」
   - file: `scripts/lumos:17157`(numstat 不帶 `-M`)
   - file: `scripts/lumos:57227`(`_tg_changes` 帶 `-M`)

6. **〈不做〉對既有測試檔判法的敘述不精確,被刪的測試檔會用終點版面判錯**
severity: minor
   blocking: 否——只影響 test/main 分計,不影響有沒有提醒。
   - spec 位置:〈不做〉第 5 條、〈用詞〉測試檔判法。
   - 問題一:`_nodehome_is_test('X.Tests/Helpers/Util.cs', layout)` 在旁邊有 `X/*.cs` 時回 True,不是「既有判法不認」。只有 `src/X.Tests/…` 這種版面才回 False。
   - 問題二:版面取「被讀版本」(終點)。整個測試專案連同 `X/` 一起刪除時,被刪的 `X.Tests/Helpers/Util.cs` 在終點版面找不到 `X`,實測回 False,被計成正式碼。`FooTests.cs` 靠檔名不受影響。
   - 另外 `Svc/FooTest.cs`(單數)實測回 False,spec 沒提。
   - 引句:「既有測試檔判法不認,這一層照它算成正式碼」
   - file: `scripts/lumos:51655`(`_nodehome_is_test`)
   - file: `scripts/lumos:51604`(`_nodehome_layout`)

7. **文字輸出列檔名時沒說要跳脫,S2 還要求「照原樣」**
severity: minor
   blocking: 否——只影響終端文字輸出,`--json` 不受影響。
   - spec 位置:〈範圍〉3、S2、〈用詞〉沒看提醒行。
   - 問題:spec 只要求副檔名過 `_kill_esc`。`choice-points` 與 `test-guard` 的文字輸出要「列出檔名」,現有程式列檔名一律 `_kill_esc(rel)`。照 S2「照原樣」實作的話,含換行或 ESC 的檔名(`_sc_changed_files` 明確支援換行檔名)會把輸出拆行或帶控制碼。
   - 引句:「檔名含中文與空白時 應 照原樣列出」
   - file: `scripts/lumos:81794`(現有輸出對檔名的 `_kill_esc` 慣例)

8. **S1 第二列預期 rc 3 少了必要條件**
severity: minor
   blocking: 否——測試設計缺口,實作不會因此出錯。
   - spec 位置:預期值表 S1 第二列。
   - 問題:`_choice_compute` 在沒有「`.kt` 增行命中選擇點樣式」時直接回,不跑 ast-grep,rc 0。只寫「改 `A.kt`」不夠。
   - 重現:`A.kt` 只改註解或不含候選樣式的一行,PATH 沒有 ast-grep 時回 rc 0,與預期的 rc 3 矛盾。
   - 引句:「範圍改 `A.kt` 與 `Svc/Foo.cs`,PATH 沒有 ast-grep」
   - file: `scripts/lumos:81570`(`_choice_compute` 的 `if not changed: return res`)

9. **新程式呼叫 `load_platforms` 會自己印 ⚠ 警告,跟「這裡不重複印」矛盾**
severity: minor
   blocking: 否——只是多印 stderr 行,rc 不變。
   - spec 位置:〈用詞〉測試平台宣告。
   - 重現:實測 `test.exts: 5` 印「⚠ test.exts 應為陣列,忽略」。`platforms.a.root` 指向不存在目錄時,印「⚠ 平台 'a' 的 root 不存在」(同程序只印一次)。
   - 兩者都來自 `load_platforms` 內部,新判斷在 `choice-points` 開頭先叫它,就會比原本流程多印一遍。
   - 引句:「設定壞掉的提醒照舊由原本讀設定的地方印,這裡不重複印」
   - file: `scripts/lumos:6451`(`_apply_test_overrides` 的警告)
   - file: `scripts/lumos:6557`(root 不存在的警告)

10. **「自動放行」不是獨立的一種,「看過改動」限定句在算不出來時不套**
severity: minor
    blocking: 否——只影響輸出字面,三種各自都已蓋到。
    - spec 位置:〈範圍〉4 第三條。
    - 問題一:在 `_cl_say_lint_ok` 裡,自動放行是 `_lv["autopass"]` 旗標,只是 `_bits` 的一段。那一行的開頭由 `status` 決定,實際是 env-unavailable 或 warn。spec 列成與 not-checked、env-unavailable 並列的「三種」,實作時沒有第三個分支可改。
    - 問題二:「作弊比對看過改動」改寫的條件寫成「作弊比對有沒看的檔時」。共用判斷回「算不出來」或宣告不成立時,這句仍是無限定的舊字面,沒有說明要不要限定。
    - 引句:「not-checked、env-unavailable、自動放行三種改成「提醒:」開頭」
    - file: `scripts/lumos:87531`

11. **「同一種錯誤處理」可能夾帶寫帳,與「不寫檔、不改帳」衝突**
severity: minor
    blocking: 否——歧義,不是確定的錯。
    - spec 位置:〈範圍〉4 第一條、〈實務隱患〉已排除:不可逆。
    - 問題:既有判定式的例外處理(表態核對、新增告警)都會呼叫 `_gate_failopen`,那會寫治理帳。若照字面套用,unseen 例外會多記一筆帳。
    - 引句:「整段包在既有判定式的同一種錯誤處理裡」
    - file: `scripts/lumos:86631`(表態核對例外處理)
    - file: `scripts/lumos:86417`(新增告警的 `_gate_failopen`)

## 逐類答覆

- **`_cl_ok_forward_re` 與掛鉤過濾**:已讀,無 finding。
  - 掛鉤現行樣式是 `grep -E '提醒|受波及合約測試|表態閘|安全證據'`,抽成變數後行為等價。
  - python `re.search` 對這組純文字交替與 grep 一致。
- **宣告三條件**:除第 4、9 條外已讀,無 finding。
  - 非物件、`test_profile` 打錯、`exts` 含非字串(`e.startswith` 會丟 AttributeError)、unhashable 名稱(`in TEST_PROFILES` 會丟 TypeError)都會被「任何例外」接住。
  - `platforms` 內 spec 為字串時 `spec.get` 也會丟例外並被接住。
- **三格口徑**:已讀。
  - 選擇點「新增行數大於 0 或二進位」與 `_kt_sit_hunks` 的 adds 一致。
  - 刪檔 la=0 不算,與「整檔刪除不收」一致。
  - 作弊比對只認 `.kt`/`.java` 正確(`_tg_kind`)。
  - `_vendored_skip` 對 `.cs` 不會誤跳。
  - 新增告警閘第三格用 `_lint_new_cmd_targets`:以「檔不在任何命令的檔清單裡」反推,可行。
- **其他**:〈回退〉、〈依據來源〉、REVISIT 已讀,無 finding。

最嚴重 severity: major;blocking 共 3 條(第 1、2、3 條)。
