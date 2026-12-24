severity: major

**第一問:分層與依賴方向 — 部分不對齊**

- **對齊的部分**:
  - `_secgap_diff` 掛在 `_pitfall_diff_collect` 裡,兩個回傳點都帶 `security_gap`,寫法跟 `situation_segments` 一樣。
  - `code-loop check` 從 pitfalls 的 JSON 拿結果,沿用 `_codeloop_guard_verdict.last_*` 的慣例,印出走 `_cl_say_*`(file: `scripts/lumos:113440`)。
  - 規格閘把連結解析抽成 `_plan_linked_rels` 共用。
  - C# 規則放在 `rules-unwired/`,Kotlin 走既有的情境決策表,跟鄰居一樣。
- **不對齊的部分**:判「有沒有登記、哪些護欄生效」時,沒走既有的盤點入口,自己拼了下層零件(F1、F2)。

**第二問:命名與錯誤處理 — 對齊**

- `_secgap_*`、`_SECGAP_*`、`_cl_say_secgap` 的命名跟 `_secev_*`、`_cl_say_*` 同一套。
- 「提醒:」開頭、`[spec-gate]` 前綴跟鄰居一致(file: `scripts/lumos:19102`)。
- 檔名用 `_kill_esc` 跳脫,跟 `_pitfall_diff_mode` 一樣。
- 讀不到時不提醒,docstring 有講理由。
- C# 規則的檔頭、`message` 代號、`ignores`、`known-miss-` 與 `review-fp-` 樣本命名,都跟鄰居一致(file: `configs/ast-grep/csharp/rules-unwired/cs-auth-signature-validator-returns-token.yml:1`)。
- D-61 到 D-64 樣本格式跟其他 D-n 一樣(file: `configs/ast-grep/kotlin-android/samples/situation/D-6.kt.txt:1`)。

**第三問:第二種做法 — 不對齊**

- 讀登記多了兩條路(F1、F2),切節與認「已排除」多了一套(F3)。
- 測試檔判定沿用 `_scan_test_path` 與 `_cs_choice_test_name`,計劃側詞表沿用 `PITFALL_CLASSES` 與 `_REQUIREMENT_FACETS`,這些對齊。
- 改動側的 `_SECGAP_KINDS` 是新詞表,我在 `scripts/lumos` 沒搜到同功能的程式碼寫法比對,不列。
- 測試的 `_sgap_git`、`_sgap_put` 等是各測試族自帶前綴小工具,跟 `_lsp_git`、`_evx_git` 的既有習慣一樣,不列。
- ⚠ `_sgap_cap` 跟既有的 `run_inproc`(file: `scripts/test_lumos.py:274`)有部分重疊。但它直接呼叫內部函式,檔內也常見就地收 stdout,交編排者判。
- ⚠ `_SECGAP_EXTS` 是又一份副檔名清單,類似的有 `_NODEHOME_CODE_EXTS`(file: `scripts/lumos:65070`)。內容與用途不同,交編排者判。

## F1 提交版的登記讀取另寫一套,跳過篇章層的登記規則

severity: major
blocking: 是
依據: file: `scripts/lumos:9938`
引句:「blocks, errs = _secinv_blocks(p, note["text"])」

- **不一致在哪**:
  - `_secgap_active_files` 自己做 `git grep`、批次讀 blob、`_secinv_blocks`、`_secinv_parse_block`,前半段等於把 `_secev_grep_trace`(file: `scripts/lumos:13852`)抄一遍。
  - 它繞過了 `_secinv_note_block`,所以「登記只准放在 `Systems/`」和「每篇最多一塊」兩條在這裡不存在,也沒走 `_secinv_check_control`。
  - 證據閘讀提交版走的是 `_secev_vault_report`(file: `scripts/lumos:13221`),只看那一個知識圖譜;新碼掃整個 repo 的 `*.md`。
  - 結果是同一份提交,「哪些護欄算生效」有兩套答案。
- **建議**:改用 `_secev_vault_report` 加 `_secev_active_sec`;若為了省時間不建整份快照,至少共用 `_secinv_note_block`,並把範圍限在圖譜的資料夾。

## F2 工作目錄的登記痕跡另寫一套讀法

severity: major
blocking: 是
依據: file: `scripts/lumos:12375`
引句:「return _SECINV_MARK in text and any(_secinv_blocks(path.name, text))」

- **不一致在哪**:
  - 既有的 `_secev_worktree_trace` 就是回答「工作目錄有沒有資安登記痕跡」,走 `_secinv_select_vault`、`load_vault_safe`、`_secinv_build`。
  - 新碼改成 `vault.rglob` 加 `path.read_text`,沒有安全讀取的大小上限與特殊檔處理。
  - 找圖譜也自己寫了一段往上走 `_vault_in` 的迴圈,沒用 `find_vault`(file: `scripts/lumos:47613`)。
- **建議**:「整個專案有沒有登記」改叫 `_secev_worktree_trace`;連結節點沿用 `_spec_gate_security_line` 的 `env_text` 讀法。

## F3 不做那節與已排除行另寫一套認法

severity: major
blocking: 是
依據: file: `scripts/lumos:16289`
引句:「body = re.sub(r"(?ms)^## 不做.*?(?=^## |\Z)", "", "\n".join(split_frontmatter(text)[1].splitlines()))」

- **不一致在哪**:
  - 找二級節有現成的 `_h2_section_lines`,它認圍欄,docstring 明寫找節邏輯不准再長出一套。
  - 「已排除」行的唯一解析在 `_door_exclusions` 那一組(file: `scripts/lumos:16424`)。
  - 新碼用正則整段刪節,又把任何含「已排除」三個字的行整行丟掉。
- **建議**:用 `_h2_section_lines`(帶 `spans`)扣掉不做那節,已排除行改用 `_door_exclusions` 回的行號。

不對齊共 3 條,其中 major 3 條。

本席只讀檔,沒跑實驗、沒建臨時目錄,也沒有要清的東西。派工詞說這次沒附固定席節點,我也沒另外跑 `lumos impact`。
