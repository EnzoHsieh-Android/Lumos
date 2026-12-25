severity: minor

## F1 舊制加分那條比對的兩邊用了不同的路徑正規化
severity: minor
blocking: 否
依據: 命名/錯誤處理/日誌跟鄰居不一致,結構對
引句:「targets = set(_suite_home_keys(rel_file))」

`_impact_mark_about` 修前兩邊都用 `_posix_norm`。修後目標這邊改走 `_suite_home_keys`,它底下是 `_nodehome_key`,會多做 NFC 與去引號。筆記裡的值仍只用 `_posix_norm`(``file: `scripts/lumos:93113` ``)。大檔計數 `_impact_about_counts` 的鍵也只用 `_posix_norm`(``file: `scripts/lumos:92913` `` 起那一段的前一支函式)。函式裡「跟寫入側同一個路徑正規化」那句註解因此不再成立。

失敗場景:`about_code` 手寫成 NFD(例如 `src/café.py`),拿同一個路徑去問。修前有加分標記,修後沒有。只有 `LUMOS_IMPACT_HOME=0` 的舊制會走到這支函式。用指令寫入的值是否一律是 NFC,我沒有查。

歸因：有證據的修復回歸。兩版用同一支探針直接呼叫 `_impact_mark_about`,`about_code_expired` 換成固定回「未過期」:
- 修前 939efa148:`about_hit NFD True`
- 修後 e16a76a67:`about_hit NFD None`

同一支函式要修的那一面有效:問分檔路徑,修前是 `None`,修後是 `True`。`r1-fix.json` 的路徑清單沒列這支函式,`t_suite_part_homes_follow_entry` 也沒蓋到它。

## F2 新的行程內快取欄位命名跟同類快取不一樣
severity: minor
blocking: 否
依據: 命名/錯誤處理/日誌跟鄰居不一致,結構對
引句:「self.code_refs = {}     # repo 根 → {筆記: 它提到的檔}」

掛在 `Env` 上的快取,既有寫法都是底線開頭:
- `_edges`、`_texts`(``file: `scripts/lumos:987` ``)
- `_home_map_memo`(``file: `scripts/lumos:92930` ``)
- `_choice_sys_texts`(``file: `scripts/lumos:109887` ``)

新的 `code_refs` 沒有底線,讀起來像 `notes`、`by_stem` 那種對外資料。放在 `__init__` 與 `from_texts` 兩處初始化,跟 `_edges` 的做法一致。

歸因：未判定。這是命名問題,沒有行為差可比。欄位是修補差異新增的(`r2-repair.patch` 的 `Env.__init__` 段)。

## 三問

**1. 分層與依賴方向:對齊。**
- `_suite_home_keys` 放在測試分檔那一段,跟 `_suite_part_rels`、`_suite_has_parts` 放在一起。
- 它只往下呼叫 `_nodehome_key`(``file: `scripts/lumos:66225` ``),沒有另寫一套家對照表。
- 各呼叫處仍走 `_impact_home_map`(``file: `scripts/lumos:92924` ``),沒有跨層直呼。

**2. 命名與錯誤處理:兩處不對齊(F1、F2)。**
- 反向查詢讀檔失敗仍是跳過那一篇,跟修前一樣,而且失敗的結果不記進快取。
- 新測試沿用 `_load_lumos_inproc`、`_nh_repo`、`make_fixture_vault` 這些既有輔助。

**3. 第二種做法:沒有。**
- 快取掛在 `Env` 上,`_edges`、`_home_map_memo` 已有先例。
- 計分改用集合只是換資料結構。
- 仍有幾處查家節點沒走 `_suite_home_keys`:`_home_systems`(``file: `scripts/lumos:107453` ``)、`_choice_layer_src_homes`(``file: `scripts/lumos:109874` ``)、`_sc_diffusion`(``file: `scripts/lumos:19394` ``)。
  - 前兩處問分檔路徑,修前修後都回空。
  - `_sc_diffusion` 用 `_is_code_file` 濾掉測試檔,分檔實際走不到。
  - 另外兩處服務選擇點功能,分檔這種 Python 測試檔會不會進去,我只靠推讀,沒有實跑整條指令。所以不列發現。
- ⚠ 交編排者:`bound-tests-gate` 新增的 PITFALL 寫「查誰管這支檔一律走 _suite_home_keys」,字面比程式實際做到的寬。

**不對齊共 2 條,其中 major 0 條。**

## 修復效果與相鄰路徑的證據

做法:在自己的臨時目錄開兩份 `git clone --shared`。修前那份放入修後的 `scripts/test_lumos.py`,每次只跑一支。

| 案例 | 修前 939efa148 | 修後 e16a76a67 |
|---|---|---|
| `-k t_suite_part_homes_follow_entry` | 2 過 5 紅 | 7 過 0 紅 |
| `-k t_impact_reverse_lookup_scans_notes_once` | 1 過 2 紅(掃了 9 次) | 3 過 0 紅 |
| `-k t_rank_score_many_query_words` | 1 過 1 紅(8.0 秒) | 2 過 0 紅 |

- **已修復(限上表案例)**:分檔查得到家節點,每篇筆記只掃一次,大查詢計分在時限內。
- **保留行為仍成立(限上表案例)**:名字相近的資料夾不算分檔;完整路徑、裸檔名、沒人提到三種答案不變;換 repo 根會重掃。

**未驗範圍:**
- 「49 秒降到 14 秒、輸出一字不差」沒有重跑。
- 搬移提交 67e00320c 與 142 個分檔的內容沒有查。
- 沒有跑整套測試,沒有跑 `guard kill`。
- 不寫整體無回歸保證。

**清理:** 我的臨時目錄已照指定指令刪掉。修前那三次紅燈,測試執行器在系統暫存區另外留了現場。派工詞限定只准刪自己那一層,所以我沒有刪,請編排者處理。三個目錄都在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下:
- `gctl-run-l6da277k`
- `gctl-run-eg7hg4ly`
- `gctl-run-omx62p0p`

## 固定席

- **lumos-cli-read(search 預設排除 superseded)**:修補沒改 search 的濾網。`_rank_score_candidates` 只把「詞在不在查詢裡」改成查集合,判斷結果相同。沒有另跑它綁的測試。
- **測試分檔工具**:`scripts/suite_split.py` 不在修補差異裡。
- **bound-tests-gate(綁定測試逐支真跑)**:修補沒改判紅條件,改的是分檔也能找到固定席。新增 PITFALL 的字面範圍見上面第 3 問的 ⚠。
- **pitfalls-code-loop**:修補差異沒改分級邏輯。
- **guard-kill(rc 順序、json 單行)**:修補沒改這兩處。`_guard_touched_hits` 只擴大比對鍵,名稱相近但不是 `guard kill`。
- **lumos-cli-lifecycle(re-inject 保留區外內容)**:修補沒碰。
- **loop-convergence-recording**:修補沒碰。
- **測試假綠形態(翻紅釘要有現場前置)**:三支新測試在修前都有紅,見上表。
- **其餘只列名的節點**(測試執行器、design-loop、reversibility-governance-ledger、lumos-refcheck、arch-alignment-lens、test-quality-handbook 等):只看了 `test-quality-handbook` 在修補差異裡的那一行改寫,它只是把測試本體的位置寫清楚。其他沒有開讀,判不準 ⚠,留給編排者。
