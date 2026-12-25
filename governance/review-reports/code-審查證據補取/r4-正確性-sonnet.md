severity: minor

上一輪那條重大問題已修好：派工詞現在講得出「三樣都沒附」，同一支新測試修前紅、修後綠。沒找到 blocker 或 major；有 4 條 minor，其中 3 條是「每支指令一開始就復原」擴大影響面帶出來的。

以下「擋下狀態」指三件事同時存在：有半截證據檔、有「正在補」的記錄、git 的索引鎖 `.git/index.lock` 沒清掉。實驗都在我自己的稀疏複本裡做，做完已刪。

## F1 復原時檔案系統出錯，現在每支指令都直接噴 traceback

severity: minor
blocking: 否
引句:「每支指令一開始都要叫:半截檔在磁碟上,之後哪一段讀到都不會自己發現」
file: `scripts/evidence_sparse.py:179`
依據: repro: 稀疏複本放半截檔與記錄，把該證據資料夾 `chmod 555`，跑 `python3.14 scripts/lumos prose-lint README.md`

```
修後 e0f404ed:
prose rc=1   PermissionError: [Errno 13] Permission denied: '.../Android單元測試標準實機演練-std/r1-intake.md'
claim rc=1   (同一個 traceback,指令是 dispatch-lens --claim)
secret rc=1  (同一個 traceback,指令是 secret-scan --diff HEAD..HEAD)
修前 377329d2(同一狀態):
prose rc=0
secret rc=0
```

1. 輸入：半截檔刪不掉（資料夾唯讀；Windows 上檔案被別的程式開著應該同類，未實測）。
2. 路徑：`_evidence_gate` → `tree.recover()` → `_undo_half` → `unlink()`。`OSError` 沒被接住，也就沒有 `擋下:[證據補取]` 標記；`read_bytes()`（198 行）和 `note.unlink()` 也是同樣寫法。
3. 壞在哪：不用證據的指令以前照跑，現在全部崩掉。依掛鉤程式推斷（沒實跑），派工掛鉤收到 rc1、沒有標記，會什麼都不附、也不講。
4. 降級理由：觸發條件很窄，而且是往「擋下」的方向壞。
5. 歸因：有證據的修復回歸（影響面擴大）。`unlink` 沒接例外是原本就有的。

## F2 收工寫法檢查把「補取擋下」說成 lumos 版本太舊

severity: minor
blocking: 否
引句:「改成每支指令一開始就復原,復原不了全部擋下、講明原因」
file: `scripts/hooks/claude/stop-lint-hook.py:480`
依據: repro: 擋下狀態下跑 `python3.14 scripts/lumos lint-new --worktree --since 0 --json --repo <複本> --budget 30`

```
修前 377329d2: lint-new rc=0  {"status": "no-files", "rc_class": "pass", ...
修後 e0f404ed: lint-new rc=2
擋下:[證據補取] 上一次補取證據沒做完:... 有 1 份只寫了一半,git 索引改不了,沒辦法重補。
```

1. 輸入：擋下狀態下回合結束，收工掛鉤叫 `lint-new`。
2. 路徑：`lint-new` 登記為不用證據，以前不受影響；現在入口回 2。
3. 壞在哪：掛鉤第 480 行把 rc2 一律當成舊版，會印「這支 lumos 不認得 lint-new 的工作樹旗標，重跑安裝(lumos install)」。真正原因（`index.lock`）被吞掉，照做也修不好。掛鉤那句是讀程式得出的，掛鉤本身沒實跑。
4. 這跟上一輪那條重大問題是同一型（rc2 被當成別的原因），修補只處理了派工掛鉤。`deploy-verify-hook.py:1967` 也有同樣的 rc2 判法。
5. 歸因：有證據的修復回歸。

## F3 Codex 領席那條路在擋下狀態會安靜拿不到東西

severity: minor
blocking: 否
引句:「當復原都做不完時派工,系統應在派工詞講明證據包、固定席節點、角色卡都沒附」
file: `scripts/hooks/claude/dispatch-lens-hook.py:537`
依據: repro: 擋下狀態下跑 `python3.14 scripts/lumos dispatch-lens --claim --repo <複本> --json`

```
修前 377329d2: {"text": null, "reason": "not-armed", ...}  rc=0
修後 e0f404ed: 擋下:[證據補取] 上一次補取證據沒做完:...  rc=2
```

1. 輸入：Codex 的 SubagentStart 事件，工作樹在擋下狀態。
2. 路徑：`_claim_codex_seat` 看到 rc 不是 0，只寫除錯訊息就 `return 0`，不附任何說明。
3. 壞在哪：修前領席不受影響；修後有席也領不到（我沒有實際佈席，這句是推斷），子代理和編排者都看不到原因。S29 的新行為只接在 Claude 那條路。
4. 降級理由：佈席那一步（`--arm`）同樣會被擋並講出原因，只有在佈席之後才壞掉才會安靜。
5. 歸因：有證據的修復回歸。

## F4 條款與筆記說「所有指令」，實際有一組指令不擋也不復原

severity: minor
blocking: 否
引句:「系統應擋下所有指令並附 git 的原話」
file: `scripts/lumos:117007`
依據: file: `scripts/lumos:117007`

1. `EVIDENCE_NEVER_BLOCK` 裡的 `python-path`、`hook-api`、`update`、`install`、`init`、`deinit` 等，在 `_evidence_gate` 裡於 `recover()` 之前就返回。
2. S27 寫「擋下所有指令」「排除原因後任何一支指令都先復原」，`Systems/審查證據補取` 寫「下一支指令(不管用不用證據)」，都沒提這個例外。
3. 行為本身合理（要留路修安裝），只是字面不一致。
4. 歸因：有證據的修復回歸（這幾句是這次修補新增的）。

## 三問

**① 上一輪那條重大問題修好了嗎？修好了（限 Claude 派工這條路）。**
- 把新版測試檔套到修前 377329d2 跑 `-k evsp_hook_says_all`：0 過 2 紅。派工詞結尾只有舊句子，缺「lumos doctor」等內容。
- 修後 e0f404ed 跑 `-k evsp_hook_says`：5 過 0 紅。
- `-k evsp_undo`（4 過）確認：沒提到證據的 `prose-lint`、`secret-scan` 也擋下，鎖拿掉後半截檔收掉。

**② 修補有沒有弄壞別的？** 有，即 F1 到 F3，都只在復原做不完時出現。

修後通過的保留項：

| 測試 | 結果 |
|---|---|
| `-k evsp_hook_says`（含只缺證據包那支） | 5 過 |
| `-k evsp_half`（含 CRLF、關掉稀疏取出、自己改過的不動） | 12 過 |
| `-k evsp_entry`（完整工作樹不多開 git） | 2 過 |
| `-k evsp_broken`（記錄讀不懂就擋） | 6 過 |

這幾組除了 ① 那支以外沒有重跑修前版本。`t_evsp_same_result_full_and_sparse`、`t_evsp_unfetchable_blocks` 沒跑（機器負載高），這兩項未判定。

**③ 新發現在修前、修後的結果：** F1、F2、F3 修前都是 rc0，修後是 rc1 或 rc2，輸出見各條。F4 是文字問題，沒有執行比對。

## 其他逐項判定

- **E60a0cddd137f（效能）：** 誤報。指的是等鎖時每 0.1 秒試一次，有 60 秒上限。
  - 誤報: E60a0cddd137f 理由:有上限的鎖輪詢
- **Eaf7ca43ecd50（併發）：** 誤報。單一程序的模組層變數，併發本來就在範圍外。
  - 誤報: Eaf7ca43ecd50 理由:單程序狀態
- **py-eventloop、py-external、py-hotpath、py-memory、py-parallel：** 誤報或不適用。這次修補沒加網路、並行或大量讀取；入口多出的 `recover()` 在沒有記錄時只多一次檔案存在檢查。
  - 誤報: Efd5da2dd1c6e, E876b46d7022a, Ef346573f6e5f, Eec3e726527a6, Ec13ee3166176 理由:本次改動不涉及這幾類
- **be-api-compat：** 指令旗標和輸出欄位沒改。行為改變是擋下狀態下的離開碼，影響見 F2、F3。
- **be-authz：** 沒有端點或授權面，不適用。
- **固定席筆記：**
  - 修補沒動 search 過濾、re-inject、guard kill 的離開碼與 JSON、處置閘的程式，不影響它們的合約行。
  - 唯一的共同影響是擋下狀態下這些指令都回 2 或 1、標準輸出空。
  - 鏡頭超時沒展開的其餘節點未逐篇讀。
- **新增殘留：** `governance/residual-index.json` 不存在，範圍內帳本也沒有 `residual-ask` 列，沒有要逐條答的。

結束
