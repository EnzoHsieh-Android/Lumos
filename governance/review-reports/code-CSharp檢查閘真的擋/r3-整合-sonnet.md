severity: minor

我主審文件與筆記那一包(r3-pkgC-docs.patch)。文件裡有 3 處跟程式對不上,都是措辭或筆記層級,照文件做不會做出錯的操作。csharp-idioms〈檢查閘接法〉、04、06、07、reference、指令參考與 command-reference 的說法,我逐條對過真代碼,都對得上。本包沒有 major 以上的發現。

## i1 計劃〈不做〉的一行與 S14 和範圍 2 互相矛盾
severity: minor
blocking: 否
引句:「沒有位置的結果(整個專案層級的診斷)照舊不收。」
file: `docs/lumos-toolchain-knowledge/Projects/CSharp檢查閘真的擋_計劃.md`(patch 內〈不做〉倒數第九條)
- 範圍 2 第 3 點與 S14 都寫「沒有位置的 `error` 級結果要收」。程式也這樣做,測試 `t_cs_gate_project_locless_errors` 綠。
- 只有「沒有位置的 `warning`」才是不收。
- 讀〈不做〉的人會以為 CS5001、CS2001 這類沒位置的錯誤不收。
- 範圍 2 另有一句「過濾後留兩種」,後面其實列了三種(①②③),也是措辭殘留。
- 歸因:未判定。兩處都不是 r3 修補才寫的,我沒有拿修前版本逐行比對。
- 驗證:純文字比對,不用跑指令。

## i2 筆記說「宣告檔讀不了也算」,程式是不算
severity: minor
blocking: 否
引句:「誠實層「這次改動有哪些檔沒被看」那一格把整專案宣告算成有宣告(宣告檔讀不了也算)」
file: `scripts/lumos:87621`、`docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md`(patch 內新增的 WHY 行)
- 程式的行內註解寫「讀不了時回空=照實算沒看」,筆記寫的剛好相反。
- 我跑了 `_unseen_lint_seen(rr, {".cs"})`,三種宣告檔內容的結果如下:

| 宣告檔內容 | 結果 |
|---|---|
| `{"cs":["x {LINT_SARIF_DIR}"]}`(合法) | `{'.cs'}` |
| `{"cs":["build"]}`(缺佔位) | `set()` |
| `{oops`(壞 JSON) | `set()` |

- 程式的行為合理:宣告壞了就老實說沒看。錯的是筆記。
- 下一個 session 的 AI 照筆記會以為壞宣告也能讓 `.cs` 不被算成沒看。
- 歸因:有證據的原有漏查。這行筆記在原始功能提交 `af9cbdebe` 就已經寫進去,不是 r3 修補造成的。
- 修法:刪掉括號那句,或改成「讀不了時不算」。

## i3 筆記說「宣告裡不准自己寫 -p:ErrorLog」,驗證並沒有擋
severity: minor
blocking: 否
引句:「宣告裡不准自己寫 -p:ErrorLog」
file: `scripts/lumos:46830`(`_lintproject_validate` 與 `_lintproject_cmd_issues`)、`docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md`(patch 內新增的 WHY 行,綁 `t_cs_gate_dotnet_sarif_bridge`)
- `_lintproject_cmd_issues` 只檢查四件事:缺 `{LINT_SARIF_DIR}`、帶檔案佔位、帶 `{LINT_SARIF_OUT}`、佔位被單獨包在引號裡。沒有任何一處看 `ErrorLog`。
- 我跑了 `_lintproject_validate({"cs":["dotnet build App.sln -p:ErrorLog={LINT_SARIF_DIR}/x.sarif"]})`,回傳 `[]`,沒有任何問題。
- 這條筆記講的是計劃的設計意圖。程式實際只靠 `lint-check` 的 N2 提醒與 csharp-idioms 的文字引導,沒有硬擋。
- 歸因:有證據的原有漏查。這行筆記同樣不是 r3 才寫的。
- 修法:把「不准」改成「不建議」,或在 `_lintproject_cmd_issues` 補一條檢查。

## 三問與證據

**1. 原問題的修復效果有何行為證據?**
- 我沒有重做程式本體(pkgA)的逐 hunk 審查,那是別席主審。
- 我只在文件包可驗證的範圍內跑了測試:`python3.14 scripts/test_lumos.py -k t_cs_gate`,212 項通過、0 失敗。其中 `t_cs_gate_project_error_unified`、`t_cs_gate_project_locless_errors`、`t_cs_gate_project_cross_file_errors` 都綠。
- `-k command_index_complete` 也過(104 個頂層命令的索引),ARCHITECTURE.md、reference.md、INDEX.md 的 103 改 104 因此有機械守衛。
- 修前版本沒有回跑,「翻紅」的對照未判定。測試只能證明修後通過,不能證明修前會紅。

**2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 正向主張一:csharp-idioms 的範本與 `--` 轉參。
  - input:`{LUMOS} dotnet-sarif --project App.sln --out-dir {LINT_SARIF_DIR} -- -c Release`。
  - expected:`-c Release` 原樣交給 `dotnet build`。
  - case_source:`scripts/lumos:90725`(argparse 的 `REMAINDER`)與 `scripts/lumos:91198`(去掉開頭的 `--`)。
  - before/after:靜態讀碼,沒有真跑 dotnet,修前未判定。
  - comparison:讀碼成立。
  - attribution:未判定。
- 正向主張二:文件說「有 `{LINT_SARIF_DIR}` 檢查、不准檔案佔位」。
  - 我用 `_lintproject_validate` 實測了缺佔位、帶檔案佔位等案例,與文件一致。
  - 文件沒有交代的一件事:整專案宣告檔只要一條命令有格式問題,整支都當讀不了、一條都不跑,並記成環境類自動放行。
  - 程式碼註解和計劃條款 `(a)` 都寫了這點,但 csharp-idioms 沒寫,屬文件缺口。
  - 緩解:`lint-check` 與推送前健檢會點名哪一條有問題,所以不算靜默失敗。我沒有為它另立 finding。
- 正向主張三:06 與 04 手冊說「沒被報告涵蓋」也是 rc3。
  - 程式:`uncovered` 讓狀態變成 `not-checked`,`not-checked` 對應 rc3(`scripts/lumos:44757`、`scripts/lumos:47409`)。
  - 文件與程式一致。
  - 修前版本沒有 `uncovered`,所以修前未判定。
- 正向主張四:csharp-idioms 的預設預算與設定寫法。
  - 預算:預設 300 秒(`scripts/lumos:46654`)。
  - 設定:`lint_new.include_test_paths` 的寫法與程式解析一致(`scripts/lumos:47018`)。
  - 測試路徑的樣式:與 `_PITFALL_DIFF_TEST_PAT` 相符。
- 實機驗收紀錄的 `valid_under` 寫 sha256 開頭 `236bf0d8f639c3ab`。這剛好等於 HEAD 的 `scripts/lumos`,所以紀錄標的版本沒有過期。

**3. 新發現的同一案例,修前、修後各是什麼結果?**
- i2、i3 兩條都已上述實測。修後是 `set()` 與 `[]`。
- 修前版本的筆記在 `af9cbdebe` 就已經是同一句,所以修前修後行為相同,不是修補回歸。

## 未驗範圍
- 驗證紀錄表中真 dotnet 的數字(41 條基準告警、9 條 CS0117 等)。沒有 LandmarkMember 複本與 dotnet,無法重跑。紀錄自己也承認「四次輸出摘要沒有進卷證」。
- 本包文件裡提到的 r3 修補細節:消毒、`_lint_sarif_text`、`_lint_project_keep`。屬 pkgA 範圍,我沒有逐 hunk 審。
- 固定席筆記的必答。
  - `guard-kill` 的 INVARIANT(rc 優先序、`--json` 純度):本包只動這篇筆記的 `updated:` 日期與一段 `_isolated_worktree` 補強說明,不影響這兩條合約的文字,也沒有跑它們的綁定測試。
  - 其他固定席節點(`lumos-cli-read`、`bound-tests-gate`、`lumos-cli-lifecycle`、`design-loop` 等):文件包不碰它們的行為宣稱,判不影響。
  - 殘留合約:派工鏡頭自己標示「這次新增的殘留算不出來(時間預算用完)」,我沒有查殘留索引,留作未判定。

暫存目錄已刪:`/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/整合-sonnet`。
