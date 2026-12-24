severity: clean

資安鏡頭下，三類（提示注入、讀寫與執行越界、一步可繞的守衛）都沒有找到填得出攻擊路徑四件的洞，所以不列發現。結論只限下面「已驗」的範圍，不代表整體沒有回歸。

## 逐類結果

- **提示注入：已看，無。**
  - 驗簽與核可印出的檔名、錯誤原因經 `_kill_esc` 處理。
  - 取回檔案的指令用 `_sh_quote` 包路徑。
  - `suite_split.py` 回顯的內容來自自己的分支與主線。
- **讀寫與執行越界：已看，無。**
  - 簽章寫檔前會擋沒整理過或往上跳的檔名，並檢查解析後的位置仍在 `governance/anchors` 底下。
  - `governance/anchors` 本身或裡面有捷徑時，核可會擋下。
  - CI 新步驟的 `BEFORE` 走環境變數並加引號。
  - 分檔載入器與主程式都拒收捷徑與不認得的檔。
  - 新增行掃過信箱、常見密鑰形狀，沒有命中。
- **一步可繞的守衛：已看，無。**
  - 推送掛鉤在 `git status` 失敗時擋下。
  - 掛鉤名單改成「該簽的加簽過的」後，墓碑掛鉤與多出來的掛鉤仍會被擋（讀程式判定）。
  - `governance/anchors/` 加進簿記資料夾，與原本 `anchor-baseline.json` 屬簿記檔的待遇一致。
- **併發類檢核題：** 依派工詞判範圍外。

## 三問

**① 原問題的修復效果有何行為證據？**

做法是兩份 `git clone --shared`。修後版用 `2c4d90c8e`；修前版用 `646ff807d`，只把 `scripts/test_lumos.py` 換成修後版。指令是 `python3.14 scripts/test_lumos.py -k <名>`，一次一支，環境裡沒有 `LUMOS_SKIP_*`。

| 案例 | 修前 | 修後 |
|---|---|---|
| `t_tsplit_parts_force_split` | 4 過 1 紅（空殼分檔資料夾被當成有分檔） | 5 過 0 紅 |
| `t_tsplit_old_list_bad_names` | 代理字元引發例外，整支停下 | 7 過 0 紅 |
| `t_tsplit_known_hook_message` | 1 過 3 紅 | 4 過 0 紅 |
| `t_tsplit_prepush_unsaved_signature` | 5 過 2 紅（擋下後又記通過；git 警告被當成有改動） | 7 過 0 紅 |
| `t_tsplit_carry_old_branch` | 7 過 2 紅（`git merge --abort` 回 not uptodate） | 9 過 0 紅 |

`t_tsplit_old_list_bad_names` 修前停在例外，所以它後面各條斷言的修前結果未判定。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立？**

- `t_tsplit_tamper_each_blocked` 修後 35 過 0 紅（修前沒跑）。
- `t_reinject_preserves_outside` 修後 3 過 0 紅。
- 修後版 `python3.14 scripts/lumos anchor verify` 通過，17 支簽章一致。
- 上表五支修後全過，包含其中的對照斷言（例如消費專案的提交指令只提清單檔）。

**③ 新發現的同一案例修前、修後結果？**

本席沒有新發現，不適用。

## 未列為發現的觀察（沒有做實驗）

- `scripts/suite_split.py` 的 `_write` 用 `write_bytes`，會跟著工作目錄裡的捷徑寫。要走到這一步，主線得先進了一個分檔捷徑，而載入器與驗簽都會拒收它。照平常操作填不出路徑。
- `_anchor_name_unsafe(".")` 回 False（在臨時目錄直接呼叫確認）。要手改舊清單才碰得到，寫出的位置仍在簽章資料夾內。

## 未驗範圍

- 沒跑的測試：G2 的另外兩支、G5、G6 的案例，不帶 `-k` 的整套，以及線上 CI。
- 固定席綁定測試只跑了 `t_reinject_preserves_outside`。
- 程式檔（`ci.yml`、`pre-push`、`scripts/lumos`、`suite_split.py`、`merge_replay.py`）讀的是差異段落。
- `test_lumos.py` 的差異只讀了一部分，其餘用關鍵字掃命令與路徑操作。
- 圖譜筆記、帳本與界線表沒有逐行讀完，只做了密鑰與信箱掃描和抽看；技能文件的新增行讀過。
- 臨時目錄 `/tmp/lumos-seat-work/code-拆測試總檔/資安-sonnet` 已刪。

## 固定席

| 節點 | 回答 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 本次掛鉤改動只在簽章提交檢查與提示文字，看到的差異沒有動 code-loop 守衛判主線直推的路徑。 |
| `Systems/anchor-integrity` | 是本次主體。刪檔、刪簽章、加沒簽的分檔由 `t_tsplit_tamper_each_blocked` 在修後版驗過。掛鉤查不出簽章有沒有提交時改為擋下，上表有修前修後對照。 |
| `Systems/bound-tests-gate`（合約：code-loop check 對固定席綁定測試真跑，紅或懸空就擋） | 本次差異沒看到改這段判定；分檔資料夾目前不存在。綁定測試本席沒跑，未判定。 |
| `Systems/lumos-cli-lifecycle`（合約：re-inject 不動 sentinel 之外的內容） | `t_reinject_preserves_outside` 修後 3 過 0 紅。安裝流程改的是測試總檔改用單檔包寫入。 |
| `Systems/測試執行器` | 載入器只收 `test_*.py` 一般檔，拒收捷徑，同名就停。讀程式確認，相關測試本席沒跑。 |
| `Systems/guard-kill`（合約：離開碼優先序、`--json` 恰一行） | 本次差異沒看到改 guard kill；兩支綁定測試沒跑，未判定。 |
| `Systems/pitfalls-code-loop` | 簿記資料夾多了 `governance/anchors/`。這個資料夾在文件子集判定裡列為守衛檔（`_DOCS_ONLY_NEVER`），碰到就跑全套。 |
| `Systems/lumos-cli-read`（合約：search 預設排除 superseded、不排除 stale） | 本次差異沒看到改 search。 |
| 其餘只列名的節點 | 鏡頭只給名稱，本席沒有逐篇開讀，未判定。 |

**新增殘留：** 沒有。憑的是 `git diff <與本機 main 的分岔點 7788f796> 2c4d90c8e` 對 `governance/residual-index.json` 與 `docs/.governance-log.jsonl` 沒有任何改動，`docs/.ledger` 的差異裡也搜不到 `residual`。所以沒有可比對的換編號重問或第二代理。

**表態記錄：** 視為宣稱。本席只旁證到 `py-external na`：看到的新增呼叫是本機 git；CI 多了一次 `git fetch origin "$BEFORE"`，在 workflow 裡，不在 Python 程式裡。其餘各題屬別席鏡頭，未驗。
