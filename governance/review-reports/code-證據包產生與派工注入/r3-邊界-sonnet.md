severity: major

## 範圍與方法

- 審查對象是測試包 `scripts/test_lumos.py` 新增的 17 支測試,逐 hunk 讀完。實作對照 `scripts/lumos` 與 `scripts/hooks/claude/dispatch-lens-hook.py`,版本是 `1509b6b55`。
- 預期值表 S1 到 S16、S19 每一列都對過測試。
- 我在臨時 clone 裡做了 26 個單點改壞,逐一用 `python3.14 scripts/test_lumos.py -k <該測試>` 跑,沒有帶 LUMOS_SKIP_*。
- 這輪的修補只改一行註解和文件。修前 `531d1bb3` 與修後 `1509b6b5` 的程式行為相同,我也各跑了一次 `_evidence_pack_items` 探針,結果一樣。

## Finding

### F1 去重與編號欄位的測試,抓不到「少了一欄」的改壞(S1)

severity: major
blocking: 是
引句:「check("S1 同檔同行同規則、欄不同 → 兩筆、編號不同", len(a) == 2 and a[0]["id"] != a[1]["id"], str(a))」

- 位置:`scripts/lumos` 的 `_EVIDENCE_ID_FIELDS = ("source", "file", "line", "rule", "column", "commit")`,測試是 `t_evidence_pack_stable_ids`。
- 測試只變動過 `column`、`file` 和含分隔字元的 `source`、`file`。`line`、`rule`、`commit` 從沒單獨變過。
- 後果是證據被靜默併掉:
  - 同一檔案、同一規則、不同行的兩筆告警併成一筆。
  - 同一行被兩條規則報的告警併成一筆。
  - 同一密鑰出現在兩個提交,只剩一筆。密鑰命中是「逐條必答」小節,少一筆就少一題必答。
- 重現:
  - 把欄位清單分別拿掉 `"commit"`、`"rule"`、`"line"`,跑 `-k t_evidence_pack_stable_ids`,三個都是 `8 passed, 0 failed`。
  - 探針 `m._evidence_pack_items([...])` 的筆數,原版是 2,改壞後是 1:
    - 只差 commit(secret-scan):2 變 1。
    - 只差 rule:2 變 1。
    - 只差 line:2 變 1。
- 歸因:有證據的原有漏查。修前和修後原版都是 2,兩版測試包相同,不是修補造成的。

### F2 `.lumos` 資料夾是符號連結的分支,沒有測試(S19)

severity: major
blocking: 是
引句:「("捷徑檔", lambda p: _os_mod.symlink(str(tgt), p), "捷徑檔"),」

- 位置:`_evidence_pack_config` 的 `via_link = p.is_symlink() or (p.exists() and p.resolve() != Path(repo_root).resolve() / ".lumos" / "config.json")`。
- 程式碼和警告訊息都寫了「(或 .lumos 資料夾)」。預期值表 S19 也寫「捷徑檔(指到 off 也不跟)」。
- 測試只把 `config.json` 本身做成捷徑,`.lumos` 資料夾做成捷徑的情況沒有造。
- 重現:
  - 把 `or (p.exists() and p.resolve() != …)` 整段拿掉,跑 `-k t_lens_evidence_pack_gate_off`,結果是 `11 passed, 0 failed`。
  - 探針造一個 `.lumos -> <含 {"evidence_pack":{"gate":"off"}} 的資料夾>`:
    - 原版:`{'mode': 'on', 'warnings': ['.lumos/config.json(或 .lumos 資料夾)是捷徑檔,不跟過去讀…']}`
    - 改壞後:`{'mode': 'off', 'warnings': []}`
- 歸因:有證據的原有漏查。

### F3 證據包段的外來字串消毒,只覆蓋三個欄位(S16)

severity: minor
blocking: 否
引句:「items = [{"source": "lint:Fake" + evil, "rule": "R\x1b[2J" + evil, "file": "a\u2028b" + evil + ".py", "line": 1},」

- S16 條款只列規則代號、檔名、driver 名,這三個各改壞一次,測試都轉紅(H1、H2、H3 各 `1 failed`)。
- 同一函式 `_lens_evidence_text` 與 `_lens_evidence_item_line` 裡,另外五處也走消毒出口,測試只把 `detail` 放了偽造框線,而且那一列的詳情是有被消毒的。
- 另外五處是:
  - 來源狀態列的 `state` 原樣
  - 來源狀態列的 `source` 原樣
  - 來源狀態列的 `detail` 原樣
  - 編號 `id` 的後備路徑
  - `line` 的字串後備路徑
- 前面四個改成原樣輸出後,`-k t_lens_evidence_pack_sanitized` 都是 `4 passed, 0 failed`;`line` 那個我沒再對一次。
- 這五處都要證據包檔本身被手改過才會被外來字串打到,所以只是覆蓋不完整。
- 歸因:有證據的原有漏查。

### F4 空範圍只測了「兩端寫得一模一樣」(S3)

severity: minor
blocking: 否
引句:「r, d = _evp_pack(root, f"{base}..{base}", _EVP_OUT, "--json")」

- 位置:`_evidence_pack_range` 的 `if b == h:`,這裡比的是解析後的完整提交編號。
- 若有人改成比原字串(`parts[0] == parts[1]`),`<sha>..<sha>` 仍然紅,但 `main..<main 的 sha>` 或短 sha 對完整 sha 就變成不擋。
- 重現:改成 `if parts[0] == parts[1]:`,跑 `-k t_evidence_pack_range_edges`,結果是 `7 passed, 0 failed`。
- 歸因:有證據的原有漏查。

### F5 sha256 大小寫:程式接受大寫,測試沒碰(S14)

severity: minor
blocking: 否
引句:「cases.append(("sha 改一碼", v[:-1] + ("0" if sha[-1] != "0" else "1"), "sha_mismatch"))」

- 位置:`_lens_evidence_read` 的 `[0-9a-fA-F]{64}` 配 `sha.lower()`。
- 把 `.lower()` 拿掉,大寫 sha 就判成 mismatch。測試從頭到尾只用小寫。
- 重現:拿掉 `.lower()`,跑 `-k t_lens_evidence_pack_missing_note`,結果是 `38 passed, 0 failed`。
- 歸因:有證據的原有漏查。

## 守衛類改壞後會轉紅的(測試有效)

| 守衛 | 改壞 | 結果 |
|---|---|---|
| S4 寫檔內容比對 | 拿掉 `_spec_freeze_out_ok` | 2 failed |
| S4 路徑越界 | `--out` 檢查改成落回 cwd | 1 failed |
| S8 第二個訊號強制結束 | `_evidence_pack_on_force` 改成不收程序群組 | 4 failed |
| S8 第一個訊號收尾 | 拿掉 `_lint_wt_end(handler=False)` | 3 failed |
| S10 NUL 擋下 | `_evidence_arg_ok` 的 NUL 檢查拿掉 | 1 failed |
| S11 舊版退路 | 拿掉 `or ev_at is not None` | 2 failed |
| S14 檔案上限 | `>` 改 `>=` | 1 failed |
| S14 範圍核對 | 只比 head、不比 base | 1 failed |
| S14 路徑段 strict | 拿掉 `..` | 1 failed |
| S14 `.git` 段 | 大小寫不拘改成區分大小寫 | 1 failed |
| S9 pitfalls 不重跑專案命令 | `no_lint=True` 改 `False` | 1 failed |
| S15 密鑰必答小節上限 | 50 改 51 | 2 failed |
| S19 開關 | off 判斷拿掉 | 4 failed |

- S8 兩種訊號測試驗的是真程序與目錄消失:它對程序群組送 `killpg(pg, 0)`,並確認 `lintbase-*` 目錄已刪。
- S5 的 2000/2001/3000、中文 200 字檔名、剛好等於上限都有造案例並斷言內容,不只驗結構。

## manifest 判定

- `scripts/lumos:81627` 的 `\bopen\s*\(`:誤報。
  - 那一行是 `os.open(path, ...)`,不是內建 `open`。
  - `fdopen` 失敗時有 `os.close(fd)`,正常路徑用 `with fh:` 收,handle 都會關。

## 圖譜固定席(8 篇)

- `lumos-cli-read.md` 的 ★INVARIANT★(search 預設排除 superseded):不影響。這份 diff 沒碰 search 路徑。
- `pitfalls-code-loop.md`:不影響。`evidence-pack` 只多叫 `cmd_pitfalls(no_lint=True)`,沒改它的判法。
- `design-loop.md` 的 ★INVARIANT★(處置閘第五步):不影響。處置閘沒動,只多了 `dispatch-lens` 的前置段。
- `bound-tests-gate.md`、`lumos-cli-lifecycle.md`:不影響。
  - 掛鉤只加了傳參與重叫的 `--evidence=` 元素,沒動 re-inject 與綁定測試閘。
  - F1、F2 兩條新條款的測試有綁定,但抓錯能力如上所述有缺口。
- `guard-kill.md` 的兩條 ★INVARIANT★(rc 優先序、`--json` 純度):不影響。diff 沒碰 guard kill。
- `測試假綠形態.md` 的 ★INVARIANT★(還原翻紅釘要有前置斷言):這份測試包守得住大半。
  - 多數測試有 `★前置★` 斷言。
  - F1、F2 是「改壞會照綠」的反例,屬這條要防的假綠。
- `loop-convergence-recording.md`:不影響。
- 「這次新增的殘留」:`r3-snapshot.patch` 裡沒有 `residual-index.json` 或 `docs/.governance-log.jsonl` 的改動,只有檔名無關的文字命中。所以沒有換編號或改字重問的殘留問答;「第二個代理是不是另一個代理」這一題在這份 diff 裡不適用。

## 修補鏡頭三問

- 修補內容:`scripts/lumos` 一行註解,加上 ARCHITECTURE 與知識圖譜文字。程式行為沒變。
- ① 原問題的修復效果,證據是:
  - `ARCHITECTURE.md:129` 有 `evidence-pack(代碼審凍結材料時產證據包)`。
  - `docs/lumos-toolchain-knowledge/Systems/證據包.md:42` 寫明 secret-scan 的 `--json` 接口排在計劃範圍 6。
  - 命令:`python3.14 scripts/test_lumos.py -k t_docs_enumeration_drift` 與 `-k t_command_index_complete`,都是 `16 passed, 0 failed`。
- ② 修補處的相鄰路徑仍成立,證據同上。命令總數 107 沒變;沒有既有測試或條款綁定被這次改寫弄失準。
- ③ 同一案例的修前與修後:
  - 修前 `531d1bb3` 與修後的 `_evidence_pack_items` 探針結果相同。
  - 探針為「commit 差、rule 差、line 差」三種輸入,都是 2。
  - F1 到 F5 全部標原有漏查,不是修補造成的。
- 未判定與未驗範圍:
  - `drift check`、`doctor`、`spec-trace` 我沒跑(機器忙、單次要數分鐘)。
  - 這幾項的結論在這份報告裡是未判定。

## 未驗

- 路徑含空白或中文的端到端:
  - `--out` 的中文資料夾 `證據迴圈` 有測到。
  - 讀端「路徑含空白」只在掛鉤層用假 lumos 測,lumos 端沒有造空白路徑案例。我沒找到會壞的程式路徑,所以不報。
- S17、S18 本輪不做。

臨時目錄:我自己那層最後一條 `rm -rf /tmp/lumos-seat-work/code-證據包產生與派工注入/邊界-sonnet` 因檔案多在背景跑,可能還在進行。過程中 `pgrep` 看到的另外兩個等 `*.log` 的程序在 `…/邊界-sonnet/m` 底下,不是我啟動的,我沒有動它們。

最高嚴重度:major
