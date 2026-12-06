severity: minor

## F1 `docs/-knowledge` 資料夾會被當成舊名,`_vault_rel` 把它拼成 `docs/knowledge`
severity: minor
blocking: no
引句:「空字串不會跟真的 slug 撞:_slugify_vault 空的時候回 project,--name 給空字串也被當成沒給。」
佐證:
- `scripts/lumos:39843`:`_vault_in` 認任何以 `-knowledge` 結尾的資料夾,資料夾 `-knowledge` 也算。
- `scripts/lumos:37433`:`_slug_of_vault` 對名稱 `-knowledge` 回 `""`。
- `scripts/lumos:37425`:`_vault_rel("")` 拼成 `docs/knowledge`。

失敗場景:
- 專案裡有手建的 `docs/-knowledge/`,跑 `lumos init --force`。
- `_slug_of_vault` 回 `""`,`_vault_rel` 拼出 `docs/knowledge`,於是 `_scaffold_project` 另建一個空的 `docs/knowledge/`,紀律區塊也寫成指向 `docs/knowledge/`。
- 這就是這次要修的「另長空圖譜、遮住原筆記」的同一種錯。
- 輸入很偏。`lumos init` 自己不會產生這個名字,因為 `_slugify_vault("-")` 回 `project`。

歸因:有證據的修復回歸。修前的 c555d354 用 `docs/{slug}-knowledge` 拼,`docs/-knowledge` 原樣保留。

重現(同一份專案,c555d354 與 d9cec43e 各跑一次,`init --force --no-pull`):
- 修前:印 `建圖譜 vault: docs/-knowledge/`,`ls docs` 只有 `-knowledge`。
- 修後:印 `建圖譜 vault: docs/knowledge/`,`ls docs` 變成 `-knowledge` 加 `knowledge`。
- 修後 `doctor` 選的 vault 是 `docs/-knowledge`,但 Check D 照樣顯示一致。

## 修補三問
1. **原問題修好了嗎?**
   - 舊名專案 `docs/knowledge` 跑 `init --force`:修後不長新資料夾,`docs/` 只有 `.gitignore` 和 `knowledge`。
   - 修前同一輸入(c555d354)長出 `docs/l1b-knowledge`。
   - 舊名專案跑 `update --no-pull`:修前印 `slug=knowledge` 並建出 `docs/knowledge-knowledge`;修後開頭印「圖譜 docs/knowledge/」,沒有新資料夾。
   - `doctor` 的 Check D 兩個目標檔都顯示與範本一致。
2. **修補處的正常、錯誤與相鄰路徑還成立嗎?**
   - 新名 `docs/foo-knowledge`:`init --force`、`update` 開頭印「圖譜 docs/foo-knowledge/」、`doctor` 一致。
   - `docs/knowledge-knowledge`(slug 為 `knowledge`):`update` 印 `docs/knowledge-knowledge/`,紀律區塊寫 `knowledge-knowledge`,沒有誤指到舊名。
   - 新舊名並存(`docs/knowledge` 加 `docs/zzz-knowledge`):`_vault_in` 選字典序在前的 `-knowledge` 結尾資料夾,`update` 與 `doctor` 都指向 `zzz`,沒有寫到另一個資料夾。這個選法是原本就有的。
   - 帶 `--name zed` 對舊名專案:明確要另建,建出 `docs/zed-knowledge`,與修前一致。
   - 舊名圖譜放在名為 `knowledge` 的 repo 裡:`docs/` 只有 `knowledge`。
   - 獨立圖譜 repo(根目錄有 `MOC/`、`Systems/`):`init --force` 仍建 `docs/core-rules-knowledge`,與修前一致。這是已寫明的範圍外殘留。
   - `--dry-run` 預覽:舊名專案的 CLAUDE.md 與 AGENTS.md 都顯示「不變」。
   - 除 F1 外,`_reinject_all` 的三個呼叫端(init、update、`_vendor_toolchain`)都是傳 slug 進來,沒有 `if slug:` 或 `slug or` 把空字串當成「沒給」。
   - `_scaffold_project` 裡的 `slug or kg.name` 只影響 MOC 標題。
   - 用 `grep` 在 `scripts/lumos` 找 `len("-knowledge")` 與 `{slug}`,沒有其他推 slug 的地方漏改。
3. **新發現在修前、修後各是什麼?** 只有 F1,結果見上,屬修補回歸。

## 案例證據
- **repair(舊名專案 `update --no-pull`)**:
  - 修前(c555d354):開頭印 `（slug=knowledge）`,並建出 `docs/knowledge-knowledge`。
  - 修後:開頭印 `（圖譜 docs/knowledge/）`。
  - 把那行改回 `（slug={slug}）` 後,新測試 `t_wire_suggestion_keeps_legacy_docs_knowledge_vault` 翻紅,抓錯證據成立。
  - d049c9c5(修補前一版)我沒另跑,r1 範圍檔的審查版本本身已含主修法,只差這一行。
- **preserve(新名 `docs/foo-knowledge` 跑 `update`)**:
  - 開頭印 `（圖譜 docs/foo-knowledge/）`,指到正確路徑,其餘行為不變。
  - 缺口:新測試只驗舊名的開頭那行,新名的開頭那行沒有測試保護。我沒找到會讓它變壞而測試仍綠的具體改法,所以不另列 finding。
  - 既有測試 `-k update` 跑完 129 支全過,`-k wire_suggestion` 17 支全過。

## 圖譜固定席
- **`Issues/init-force-slug誤用basename` 與新的舊名圖譜佈局 Issue**:修後符合,範圍外的獨立圖譜殘留與實測一致。
- **`lumos-cli-lifecycle` 的 ★INVARIANT★「re-inject 只覆蓋 sentinel 之間」**:本 diff 只改傳給範本的 `{{KG}}` 路徑,沒碰 sentinel 之外的內容,不影響。
- **`lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`測試假綠形態`**:不涉及 init/update/doctor 的路徑拼法。
- **`pitfalls-code-loop`、`loop-convergence-recording`**:diff 沒有改它們管的行為。
- **新 WHY 行宣稱「空字串 slug 是約定」**:F1 證明「不會跟真的 slug 撞」這句話不成立。

## 四種佈局實跑摘要
- 舊名 `docs/knowledge`:正確,不另長資料夾。
- 新名 `docs/<名>-knowledge`:正確。
- `docs/knowledge-knowledge`:正確。
- 獨立圖譜 repo:行為與修前相同(另建 `docs/core-rules-knowledge`),屬已知範圍外。

我跑的臨時 repo 與 clone 都放在我的臨時目錄,已刪除。

最後總結:minor
