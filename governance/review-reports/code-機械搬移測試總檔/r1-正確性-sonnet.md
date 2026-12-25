severity: major

## F1 改分檔裡的測試,圖譜的家與合約固定席全部消失
severity: major
blocking: 是
依據: repro: `python3.14 scripts/lumos impact --diff HEAD~1..HEAD`(在兩份臨時複本各改弱同一支 `t_deinit_vendored_unlink_failure_does_not_abort` 後提交)
```
== exp-old impact(939efa148,改 scripts/test_lumos.py)
受影響功能面(HEAD~1..HEAD;1 檔;固定席 24+top 8——審計鏡頭,人判):
   0.30 ★家★ 直接 Systems/授權與歸屬.md ★INVARIANT★ [固定]  ←scripts/test_lumos.py
   0.30 ★家★ 直接 Systems/測試假綠形態.md ★INVARIANT★ [固定]  ←scripts/test_lumos.py
   (其餘略)
== exp-repo impact(decbab8fe,改 scripts/lumos_tests/test_009_deinit_remove.py)
受影響功能面(HEAD~1..HEAD;1 檔;固定席 0+top 0——審計鏡頭,人判):
  (無節點引用這些檔——圖譜對此 diff 無覆蓋)
```
引句:「第二個提交把 scripts/test_lumos.py 的測試搬進 scripts/lumos_tests/ 142 個分檔並各簽一份 governance/anchors/」

**哪個輸入會出錯:** 搬移後任何一個只改分檔測試的改動。

**走到哪裡出錯:**
- `scripts/test_lumos.py` 原本有 5 個家節點,其中 2 個帶硬合約;另外還有一批正文引用它的節點。
- 這些關係都釘在入口的路徑上,沒有跟著測試搬到分檔。
- `impact --file scripts/lumos_tests/test_009_deinit_remove.py` 印出「直接關聯 (0)」,沒有家那一段,只剩靠內容觸發的事故筆記。
- 改檔前推筆記、審查派工的固定席,因此都拿不到這些合約。
- `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:26` 的合約寫明「無固定席 → 不擋」。所以只改弱分檔裡的合約測試時,推送前不會再因固定席去跑合約測試,也不會提示審查者。這一點是照合約文字推得,我沒有實跑 `code-loop check`。

**計劃只考慮了一半:** `docs/lumos-toolchain-knowledge/Projects/拆測試總檔_計劃.md:131` 只處理了「每支檔有家」的豁免,沒處理影響面。

**建議修法:** 讓 `impact` 把分檔路徑當成 `scripts/test_lumos.py` 來查節點(挑測試那邊已有同樣的對應),並補一支「改分檔 → 固定席含入口的家」的測試。

## 比對器與本案重點的結果

**① 內容比對:除了下述一支,沒找到任何丟失或改動。**

做法是自己寫的,沒有讀也沒有用 `suite_split.py`:
- 用一個正規式掃描器跳過字串與註解、數括號深度,切出頂層邏輯行。
- 裝飾器與 `else`/`except` 併回前一個單位。
- 比三件事:單位原文的多重集合、測試名的先後、全部行(含空行與註解)的多重集合。
- 另用 `ast.parse` 逐分檔核對頂層定義數,一次約 15 到 25 秒。

| 項目 | 對 c87f98156 | 對 939efa148(搬移提交的父提交) |
|---|---|---|
| 頂層單位:搬前 / 入口 + 分檔 | 8,418 / 103 + 8,315 | 同左 |
| 少掉 / 多出的單位 | 1 / 1 | 0 / 0 |
| 少掉的行 | 0 | 0 |
| 多出的行 | 145 | 142 |

- 唯一不同的單位是 `t_tsplit_split_and_verify`,多了 3 行檔頭檢查,來自第一個提交。
- 多出的 142 行都是每個分檔結尾切行產生的空字串。
- 測試 5,265 支,名單與先後完全相同,入口 0 支。
- 搬前搬後都沒有同名的頂層函式或類別。
- 分檔的定義數 7,311、入口 53,兩種切法一致。
- 142 個分檔本文中,141 個是舊檔的連續子字串。例外是 `test_032`,原因是執行器那段原本夾在它中間、現在留在入口。

**② 入口:沒有殘留測試,共用函式沒有少。**

**③ 載入先後:沒找到會改變狀態的地方。**
- 入口有 45 個單位原本夾在測試中間,現在先執行。它們是匯入、常數、類別與函式定義。
- 沒有任何模組層名字同時被入口與分檔綁定。
- 跨分檔重複綁定的只有迴圈變數 `i`、`n`、`_n`、`_rid`、`_k`,彼此先後沒變。

**④ 讀原文與 `__file__` 的地方:抽查沒找到安靜只看入口的。**
- 分檔裡的 `__file__` 仍是入口路徑;掃整套原文的守衛改用 `_suite_text()`。
- 我挑了 51 支讀原文、`__file__` 或 `globals()` 的測試,搬前(939efa148)與搬後各逐支跑一次,全部 rc=0。
- 49 支的斷言數相同。`t_tsplit_bundle_compiles` 與 `t_tsplit_growth_reminders` 由 3 變 4,是有分檔後才執行的那條。
- CI 的編譯與 SyntaxWarning 閘已含分檔。
- `pre-commit`、`post-commit` 的清單只列入口。來源 repo 本來就不豁免,消費專案沒有分檔,所以行為不變。

**⑤ 挑測試與清單:搬前搬後輸出完全相同。**
- 比過 `--list`、`--shard 1/4`、`4/4`、`7/16`、`-k spec_gate`、`-k t_tsplit`、`--suite docs`、`--suite keys`。
- 耗時表照名字分片,名字沒變。

**簽章:** 159 份與檔案雜湊一致,`anchor verify` 通過,142 個分檔都有簽章。簽章附註寫的是依 2026-12-22 的授權代簽,那次授權是否涵蓋這次搬移,我沒辦法從 repo 查證,請編排者確認。

**派工資料的缺口:** 派工附的影響範圍終點是 939efa148,不含搬移提交。

**pitfalls 檢核題:** 派工詞尾端沒有附作者的表態。這份 diff 沒有新增產品程式的並行、外呼或熱路徑寫法。

**角色卡:**
- be-api-compat:消費專案拿到的仍是單一 `test_lumos.py`。我組出單檔包,編譯通過,F821 檢查通過。包裡帶 142 行 `# ruff: noqa: F821`,等於整檔關掉這一種告警,我沒找到具體失敗情境。
- be-authz:沒有端點或資料權限的改動,不適用。

## 固定席

證據包沒有列出項目(四個來源裡 secret-scan 未檢查,其餘無命中),沒有 E 編號可逐條判。

- **測試分檔工具**:不破壞。檔頭加一行、對應測試 13 條全過,逐段搬移的宣稱與我的比對結果一致。
- **測試假綠形態(★INVARIANT★)**:測試內容沒變,抽跑的綁定測試通過。但改這些測試時不會再帶出這個節點,見 F1。
- **授權與歸屬(★INVARIANT★)**:白名單沒有改,單檔包仍以入口的 SPDX 檔頭開頭。同樣受 F1 影響。
- **測試執行器、arch-alignment-lens、test-quality-handbook**:挑測試與清單行為不變;與入口的關聯只對入口有效,見 F1。
- **bound-tests-gate(★INVARIANT★)**:`t_bound_tests_gate` 16 條全過,閘的程式沒改。它取得固定席的輸入變空,見 F1。
- **canary-audit(★INVARIANT★)**:`t_canary_record_persist` 與 `t_canary_second` 全過,不影響記帳行為。
- **check-y-symbol-existence**:計數標記改指 `test_010`,實際正好 10 支,`t_checky_` 通過。
- **只列名的其餘節點**(guard-kill、lumos-cli-lifecycle、slim 三篇、lumos-cli-read、design-loop、節點範圍與索引守衛、cochange-guard、check-r-guard 與各計劃):產品行為不受影響,因為 `scripts/lumos` 在這兩個提交沒有改。它們與測試的關聯同樣受 F1 影響。

臨時目錄已照指定指令刪除。我沒有改 repo 任何檔案,`git status` 只剩派工前就有的審查卷證資料夾。
