severity: major

## Findings

1. 綁定測試 `t_honest_test_guard_names_unseen_cs` 在這份變更上本身就是紅的
severity: major
blocking: 是(合約綁定測試紅、推送閘會擋;被保護的是驗收條款 S2)
- 輸入:`python3.14 scripts/test_lumos.py -k t_honest`,跑兩次都是 59 過 1 敗,敗的是 S2 那條「`_TG_SRC_EXTS` 換成含 `.cs` → 不再出現沒看提醒行」。
- 原因:該條斷言 `"沒比過" not in out1`。但這份變更把 `_TG_LIMITS` 第一條改成「…測試平台宣告的其他語言(例如 .cs)的檔會在提醒裡講沒比過」。`test-guard` 文字輸出每次都會印整份天花板清單,所以「沒比過」永遠在輸出裡,與有沒有沒看的檔無關。
- 實跑:一個只有 .kt 的 kotlin-junit 專案跑 `test-guard --diff HEAD~1..HEAD`,輸出第 3 行就是:`  - 只認 Kotlin 與 Java 的 @Test 這類註記標的測試(Kotest 字串式、Spek、JUnit 3 不認);測試平台宣告的其他語言(例如 .cs)的檔會在提醒裡講沒比過`。
- 這個斷言不是在抓「不再提醒」,而是在抓一段天花板文字。提醒行是否真的消失,只剩 `"作弊比對只看" not in out1` 那半句在把關。
引句:「check("S2 _TG_SRC_EXTS 換成含 .cs → 不再出現沒看提醒行", "作弊比對只看" not in out1 and "沒比過" not in out1, out1[-400:])」
file: `scripts/test_lumos.py:160472`
file: `scripts/lumos:56485`(`_TG_LIMITS` 第一條,以 grep 為準)

2. `_TG_LIMITS` 第一條改了字,但跟它逐字對照的「測試品質標準」那條沒同步,`t_tq_guard_cli_contract` 紅
severity: major
blocking: 是(既有合約測試被這次變更弄紅)
- 輸入:`python3.14 scripts/test_lumos.py -k t_tq_guard_cli_contract`,98 過 1 敗。
- 輸出:`✗ S11 r2 工具的抓不到清單跟測試品質標準那條逐字相同(少一句、多一句都紅)`。比對的兩邊,一邊是已含「…測試平台宣告的其他語言(例如 .cs)的檔會在提醒裡講沒比過;實作裡寫死…」的程式清單,另一邊是沒有這句的筆記。
- 現有的 `t_honest_*` 抓不到這個漂移。計劃〈範圍〉6 的文件同步只列了手冊與 lands_in 四篇,沒列這份被逐字對照的筆記。
- 這份 diff 的範圍裡找不到對應的筆記改動,所以我認定是漏改。
引句:「_TG_LIMITS = ("只認 Kotlin 與 Java 的 @Test 這類註記標的測試(Kotest 字串式、Spek、JUnit 3 不認);測試平台宣告的其他語言(例如 .cs)的檔會在提醒裡講沒比過",」
file: `scripts/lumos:56485`(`_TG_LIMITS` 第一條,以 grep 為準)

3. 沒帶 `--diff` 手動跑 `code-loop check`,在主線上走「merge-base 等於 HEAD」放行早退時,會印一行錯的「算不出來」
severity: major
(措辭以外的多印;範圍窄,見下)
blocking: 是(不該印卻印)
- 輸入:clone 出來的專案宣告 csharp-xunit,在 `main` 上 HEAD 就是 `origin/main`,執行 `code-loop check --at-sha <HEAD> --branch main --repo .`。
- 輸出:
  ```
  ✅ code-loop check: OK——可以推(分支 main,版本 48cfbcad,tier=standard):merge-base == HEAD(無 branch diff)
    提醒:沒看的檔算不出來(git 讀不到)
  ```
- 本地 main 領先 1 個含 .cs 的提交時,輸出同樣是這句。該印「選擇點 1 支 .cs…」,實際印了「算不出來(git 讀不到)」,這句是假話。
- 路徑:`diff_range` 是 None 的早退,走到收尾掛勾時 `lambda: diff_range` 仍是 None。`_codeloop_disp_range` 只在「分支不是主線」時換算範圍,主線分支原樣回傳 None,於是 `rng` 為 None,`_codeloop_unseen_step` 回「git 讀不到」。
- 範圍:推送前掛鉤一律帶 `--diff`,不會走到這條;只有手動跑會中。對照組:非主線分支(`feat2`)、detached HEAD 走同一早退時都不印(正確)。
- 計劃〈範圍〉4 寫「merge-base 等於 HEAD…這幾條放行早退都照樣會算」,但主線分支這一格沒有對應測試。
引句:「kg.arm_unseen(mech_only, repo_root, marker_branch, marker_sha, lambda: diff_range)」
file: `scripts/lumos:86792`
file: `scripts/lumos:86815`

4. `test-guard` 逐行列出全部沒比過的檔,沒有上限
severity: minor
blocking: 否(計劃明寫「逐行列檔名」,屬設計取捨;沒有失敗場景,只是輸出會很長)
- 輸入:一次提交加 10000 支 `.cs` 正式碼加 2000 支測試檔。
- 輸出:提醒行「提醒:這次改到 2000 支 .cs 測試檔、10000 支 .cs 正式碼,…」之後接 12000 行檔名,才到「作弊候選 N 條」。
- 真正的作弊候選被擠在 12000 行後面。`--json` 的 `unseen.files` 同樣沒有上限。
- 耗時:3.3 秒,不是問題。
引句:「return [head] + [f"  {_kill_esc(f[0])}({'測試檔' if f[2] == 'test' else '正式碼'})" for f in res["files"]]」
file: `scripts/lumos:56525`(`_unseen_guard_lines` 的回傳行,以 grep 為準)

## 邊界清單逐項結論(全部實跑,無 finding 的也寫一句)

設定檔:
- **不存在 / 空檔 / 最外層是陣列 / profile 是 list**:都不唸、rc 0、無 traceback。
- **`platforms: {}` 加 `test_profile: csharp-xunit`**:照常唸。
- **`platforms` 裡有一項 profile 打錯**:整份不唸。
- **`default_platform` 指向不存在的平台**:`load_platforms` 丟 ValueError,被吞掉,整個專案靜默不唸。這符合〈用詞〉「丟例外就不判」,但它等於重現「沒檢查卻不講」,是計劃已承認的天花板。
- **`exts` 是字串、`["cs"]`、`[".CS"]`**:都唸得出 .cs。
- **`exts: [1,2]`、`[]`**:不唸,符合規格。
- **node-vitest 別名**:唸 `.ts`。
- **csharp-xunit 加 playwright**:只算 .cs,.ts 因 `test_tool` 被扣掉。
- **`exts` 有超過三種**:寫成「.aa 等 6 種」。第一個是字母序最前,不是主要語言,是外觀問題。

檔名:
- **`Foo.CS`**:算 .cs。
- **`.cs` 沒主檔名、沒副檔名**:排除。
- **中文加空白檔名**:原樣列出。
- **含換行**:`Svc/nl\u000ax.cs`。
- **含 ESC**:`Svc/a\u001b[31mb.cs`。
- **`--json` 的 path**:是原字串。
- **超長路徑**:沒另測。

改動形狀:
- **只刪檔**:選擇點不算、作弊比對算。
- **純改名(0/0)**:只進作弊比對。
- **改名又改內容**:選擇點也算。
- **被標成二進位的 .cs 被刪**:選擇點不算。
- **新增空檔**:選擇點不算、作弊比對算。
- **上萬支 .cs**:選擇點 5.5 秒、作弊比對 3.3 秒,見 finding 4。
- **`diff.renames=false`**:沒另測。
- **NFD 檔名**:用 `git mktree` 造出 NFD 檔名,計數正確,沒有「被當成已刪」的漏看。

範圍:
- **新分支首推(起點 40 個 0)**:走 `_lens_push_base`,小結正常。
- **範圍起點是空樹**:`choice-points`、`test-guard` 都唸。
- **`choice-points --diff 000…0..HEAD`**:印「兩端要解得到提交」,不出 traceback。
- **`test-guard --diff 000…0..HEAD`**:印「擋下:範圍…有一端在本機找不到」,與原行為相同。
- **空範圍 `HEAD..HEAD`、三個點、壞範圍**:都正常回報。
- **merge-base 等於 HEAD**:非主線分支、detached HEAD 都不印;主線分支見 finding 3。
- **頂端已在主線**:不印。

時間:
- **截止時間 0 或負數**:由 `t_honest_code_loop_ok_names_unseen` 的直接呼叫覆蓋,該測試綠。
- **逾時分支**:`_sc_numstat` 的剩餘秒數 ≤0 不呼叫 git;我沒另造極小正值逾時。

輸出:
- **新加兩種行的字數**:兩支新行測試都綠;沒另造超長輸入。
- **ESC 副檔名**:截到 12 字後仍經跳脫。
- **`--json` 的 `unseen` 三種情況**:
  - 沒宣告:`null`。
  - 宣告但沒看的檔是空清單:`{"files": [], "error": null}`。
  - git 讀不到:`{"files": [], "error": "git 讀不到"}`。

## pitfalls manifest 與圖譜逐條判定

- **pitfalls manifest(`scripts/lumos:86594` 鎖保護)**:屬併發類,依指示判範圍外,標誤報。
- **Issues/code-loop守衛main-direct盲區(牽連 `scripts/hooks/pre-push`)**:掛鉤只把樣式抽成 `_cl_ok_forward_re`,內容未動,定義在 path-clean 之後、任何分支之前,`set -u` 安全;放行轉印那處用 `grep -E "$_cl_ok_forward_re"`。盲區本身未改。
- **Systems/bound-tests-gate**:★INVARIANT★ 要求固定席合約測試紅就擋。finding 1、2 兩支測試在這份變更上是紅的,會被擋(破壞合約)。
- **Systems/pitfalls-code-loop**:判定函式單一出口 `fin` 加收尾掛勾的設計成立。擋下不算、keep_going 只算一次,`mech_only` 不設,未改 rc、未寫帳。finding 3 是主線分支早退的漏洞,不是設計問題。
- **Systems/guard-kill**:rc 優先序未動。`code-loop check --json` 的 OK 路徑只印一行 JSON,`unseen` 不進該 JSON,不破壞「成功時 stdout 恰一行」。
- **Systems/design-loop、lumos-cli-lifecycle、lumos-cli-read、測試假綠形態**:diff 沒碰其合約面,不受影響。測試假綠形態要求的「前置斷言」在 `t_honest_*` 各處都有 `★前置★` 行,但 finding 1 的 `"沒比過"` 斷言是反向的假綠(永遠不可能為真)。

清理:我在 `/tmp/lumos-seat-work/code-CSharp誠實層/邊界-sonnet` 的臨時目錄已用字面指令刪除。跑 `-k t_honest` 與 `-k t_tq_guard_cli_contract` 時留下的 `gctl-run-*` 現場,我只刪得確定是我跑出來的兩處,其餘幾處分不出是不是我的,沒動,請編排者確認。

3 條 blocking(finding 1、2、3),最高等級 major。
