severity: clean

鎖檔 `d1b100e7…json.warming` 不存在(ls 與 cat 都回 No such file),沒有東西要處理。以下逐類結果。

## 三類逐項

**①提示注入:已看,無。**
- 新增的自由文字進輸出的三處都有跳脫或是常數:
  - 分支名 `carried_from` 與「沒有表態」那句:經 `_esc_clean` 跳脫,只印到 stderr。
  - 過期原因句的檔名:經 `_kill_esc` 跳脫。
  - `_finish_order_hint` 與 `_KT_SIT_SHIFT_NOTE`:純常數。
- 分支名沒有被拼進任何會被當指令執行的字串;git 呼叫全用參數陣列,沒有 shell 插值。
- 項目檔路徑在 `reread-prepare` 印出的「報告存到」是 `工作目錄 / reread-<指紋>-<編排者>-report.md`,由工具自己組成,不含外來自由文字。

**②讀寫與執行越界:已看,無。**
- `_note_reread_default_report` 只是把使用者給的 `--prepared` 路徑換副檔名,拿來讀、不寫。讀進來後仍走原本的 provenance 比對:報告開頭四行必須對上項目檔的編排者、模型、材料指紋,否則標 `provenance_ok: false`。
- 默認路徑沒有新的符號連結或跑出 repo 的寫入面;寫紀錄仍走 `_note_audit_write_verdict`,沒變。
- 掛鉤新增的簽出版本提醒只跑 `git rev-parse`,不執行 repo 內的檔。
- 全 patch 沒有新的下載網址、密鑰、信箱或 `shell=True`、`os.system`。計劃筆記裡的 URL 只是參考出處文字。
- `lint-waivers.json` 新增的六筆都只是 RUF001、RUF002、C901,不涉及資安守衛。
- 測試檔:`_fo_hook` 會暫時改環境變數,並在 `finally` 還原。`rmtree` 只刪測試自己建的暫存。

**③非刻意、一步繞過的守衛:已看,無。**

- **掛鉤範圍起點(攻擊路徑:使用者本人或照常操作的 AI,在推送時走過去)**
  - 遠端舊值本機找得到時,現在也問 `push-range`。
  - 我讀 `_push_range_start`、`_push_pick_base`、`_push_mainlines` 後,逐形狀對照修前(舊值..頂端)與修後:

| 形狀 | 修後範圍 | 對照修前 |
|---|---|---|
| 一般增量 | 回遠端舊值 | 相同 |
| 合過主線或 rebase | 回分岔點 | 只放掉主線帶進來的別人改動,不放掉分支自己的 |
| force-push 且舊值本機找不到 | 仍走空樹 | 沒變 |
| 只有 develop 的 repo,或推的就是主線那條 | 主線候選被跳過,回舊值或空樹 | 沒變窄 |
| 一次推多個 ref | 逐 ref 各算各的 | 沒變 |
| 頂端已在遠端主線上 | `頂端..頂端`(空範圍) | 範圍變空,但該提交已在遠端主線,不是放過新改動 |

  - 舊值本機找不到、或 `push-range` 失敗或輸出怪東西時,都退回修前的範圍,並印一句。
  - 「舊值..頂端」只看增量,修前就是這樣,不是這次改出來的。

- **`carried_from` 拿別分支的票(攻擊路徑:照常用 `--carry --branch` 的 AI,送一個帶 `carried_from` 的表態)**
  - 段身分是 sha256(檔名、材料原文、列集合、出現序號)。同一個段身分代表材料一字不差,後備票只審過同一份材料。
  - 後備只補「目標分支整段沒有任何票」的段,不混票、不遞迴追(一層)。
  - 寫入時要求來源分支在治理帳有表態紀錄。
  - 不存在的來源分支與「等於寫入分支自己」兩種形狀都有測試,我跑過:`t_blind_judge_follows_carried_branch` 9 passed。
  - 手填帳本欄位屬範圍外,不報。

- **非刻意環境**:`LUMOS_SKIP_*`、`PYTHONPATH` 的處理沒有這次的新變動。`$PY` 與 `$GRAPHCTL` 沿用原本。

- **簽出與被推版本不同**:只提醒不擋,是修前就有的限制(裁判簽名與全套測試讀工作目錄)。這次只加了提醒,沒有放寬。

## 修補鏡頭三問

1. **原問題修復效果**:r1-fix.json 四組修復中,G1(盲判樣板與檢查讀同一份票)、G3(恆假子句清理)與 `_codeloop_default_range` 有我跑過的行為證據。
   - 我在修後版本(8ba10650,`--shared` clone)跑 `t_prepush_merged_main_block_range`(3 passed)與 `t_blind_judge_follows_carried_branch`(9 passed)。
   - 恆假子句的靜態核對:`branch` 只在 `tip_sha == head` 時才非 None,所以被刪掉的 `(tip_ref != "HEAD" and tip_sha != head)` 在 `not branch or branch == "HEAD"` 之後確實恆假,行為不變。
   - 兩版對跑的命令與結果:修前的 d44baf45 我沒有另跑,這兩個測試沒有修前紅綠的對照。「修之前會紅」缺修前證據,未判定。
   - G2(訊息措辭)與 G4(測試缺口)我只讀了差異,沒跑。
2. **修補處的正常、錯誤與相鄰呼叫路徑**:`_codeloop_default_range` 的分離 HEAD、版本不是 HEAD 兩條路徑仍走 `_codeloop_default_base`。判不了時回 None(fail-open),頂端在主線上時放行,空樹時換成 repo 自己的空樹。這幾條我讀程式確認仍成立,沒另跑。
3. **新發現同一案例修前修後**:無新發現,不適用。

## 固定席合約行(讀了 8 篇的 ★INVARIANT★ 行)

- **bound-tests-gate**:不影響。這次只改預設範圍起點,沒碰「綁定測試逐支真跑、算不出範圍就不擋但記帳」的判定。
- **design-loop(處置閘第五步)**:不影響。這次沒動審材與條款綁定的判定。
- **guard-kill 兩條**:不影響。這次沒動 `guard kill`。
- **lumos-cli-lifecycle(re-inject sentinel)**:不影響。這次沒動 re-inject。
- **lumos-cli-read(search 排除 superseded)**:不影響。這次沒動 search 與 contracts。
- **測試假綠形態**:不影響,這次沒動它的判定。
- **code-loop守衛main-direct盲區、pitfalls-code-loop**:這兩篇沒有 `★INVARIANT★` 或「事故觸發」字樣行,只能用「範圍判定」這個主題對照。見下方未驗範圍。

## 未驗範圍

- `Issues/code-loop守衛main-direct盲區` 與 `Systems/pitfalls-code-loop` 兩篇我只用上述字樣搜尋,沒有逐段讀全文,所以沒有逐條答「這份 diff 會不會破壞它」。
- 全套測試沒跑,只跑上面兩個關鍵字子集。
- 卷證、帳本(約一萬行)只掃檔名與關鍵字:`.governance-log.jsonl` 與 `.canary-log.jsonl` 的新增行、r1 席報告、收貨紀錄。沒看到注入或越界內容。

## 看過的檔

- `r2-snapshot.patch`:
  - `scripts/hooks/pre-push`
  - `scripts/lumos`
  - `scripts/test_lumos.py`
  - `skills/lumos-code-loop/SKILL.md`
  - `skills/lumos-project-notes/commands/06-代碼審與推送.md`
  - `.lumos/lint-waivers.json`
  - `docs/.governance-log.jsonl`、`docs/.canary-log.jsonl`、`governance/replay/design-代碼審收尾順序/verdict.json`(關鍵字掃)
  - docs 底下 Issues、Projects、Systems、Verification 的筆記 diff(關鍵字掃)
- `r2-repair-review.patch`、`r2-repair-binding.json`、`r1-fix.json`
- repo 原始碼中的 `_push_range_start`、`_push_pick_base`、`_push_mainlines`、`_push_no_mainline`、`cmd_push_range`、`_kt_sit_file_segments`、`_kt_bj_read`、`_kt_bj_fold`、`cmd_note_audit_reread_record` 與 reread-prepare 的輸出段(`scripts/lumos`)
- 8 篇固定席節點中的合約行(`docs/lumos-toolchain-knowledge/` 底下)

暫存已用編排者給的字面指令刪除。

總結:整份最高等級 clean
