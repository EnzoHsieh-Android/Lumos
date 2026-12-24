severity: major

## F1 — 拆包審有一包讀不到時照樣擋下,還叫人改填少算的行數

severity: major
blocking: 是
引句:「known = [c for c in pack.values() if c is not None]」
依據: repro: 在臨時目錄放 `r1-snapshot.patch`(2000 行)和 `r1-pack-a.patch`(1000 行),派工單那一席列 `["r1-pack-a.patch", "<不存在的目錄>/r1-pack-b.patch"]`,再呼叫 `_scope_lines_dispatch_block(root, "code-x", "r1", "s", 2000)`
```
擋下:--scope-lines 填 2000 是整份審查材料的行數,但派工單只給 s 這一席下面這幾份(帳寫了改不掉,所以寫之前先擋):
    r1-pack-a.patch:1000 行
    /tmp/…/gone/r1-pack-b.patch:讀不到
  這一席只看了這幾份 → --scope-lines 改填 1000;--snapshot 照舊(好幾份,改成其中一份會讓引句錨不到)
  真的把整份給了這一席 → 先在 r1 的派工單把整份快照補進它的 materials,再記一次
```
file: `scripts/lumos:28839`

- **輸入**:整份 2000 行,拆成兩包、每包 1000 行,兩包都給同一席。記帳時第二包已經讀不到,例如放在審查席臨時目錄、收完就刪了,或相對路徑對不上。行數填的是正確的 2000。
- **走到哪**:`counts[b]` 是 `None`,`known` 只剩 `[1000]`。`2000 != 1000` 而且不在 `counts.values()` 裡,所以函式回傳擋下訊息,`cmd_canary` 回 rc2。
- **結果**:
  - 合法的記帳被擋。
  - 訊息叫人「改填 1000」。照做的話,1000 不等於整份行數,會放行,少算一半的數字就寫進只能追加的帳。
- **跟規格衝突**:函式說明寫「判不出來一律放行」。少一份讀不到時,各份加總根本算不出來,S1 的「不等於各份加起來的行數」這個前提無法成立。
- **測試缺口**:`t_canary_scope_lines_dispatch_pass` 沒有「部分材料讀不到」的案例。S1、S2 兩支測試我只讀過,沒有跑。
- **唯一一包讀不到時**:同樣會擋。這比較像計劃刻意的做法(「找不到的材料只列檔名」),但那一包本身可能就是 2000 行,也值得一併決定。
- **建議**:`pack` 裡有任何一份是 `None` 就放行。

## F2 — 部分複製且抓不到物件時,風險高計劃被誤判成新測試,還叫人拿掉 keeps

severity: minor
blocking: 否
引句:「bad = _keeps_missing(clauses, ids, names, (lambda nm: _test_name_in_rev(rr, "HEAD", nm)) if first is None」
依據: repro: 用 `git clone --filter=blob:none` 複製,把 origin 改指到不存在的路徑,再呼叫 `_test_exists_before(rr, first, "t_old")`(`t_old` 在計劃建立前就存在)
```
first 9777b655 head/shallow False
exists_before False
128 fatal: '…/gone-nowhere' does not appear to be a git repository
fatal: Could not read from remote repository.
```
file: `scripts/lumos:16827`

- **原因**:`_test_name_in_rev` 把 `git grep` 的 rc128(執行失敗)和 rc1(找不到)都當成「不存在」。
- **結果**:離線或遠端連不上的部分複製裡,早就有的測試會被擋,訊息叫人把 `[keeps]` 拿掉、補預期值。這跟淺複製那條想避開的誤導是同一型。
- **範圍**:這支 helper 是舊的,風險低本來就走它。這次讓風險高也走到了。
- **連帶**:連得上遠端時,`git grep` 舊樹可能要逐一向遠端補抓檔案,每條款、每支測試各查一次,而且沒有逾時。這一點我沒有量。
- **建議**:rc 不是 0 或 1 時講「查不了」。部分複製的偵測已有現成的 `_git_partial_clone`。

## F3 — 同一包在最外層和席上寫法不同時被算兩次,建議的行數翻倍

severity: minor
blocking: 否
引句:「mats.setdefault(mp, f)」
依據: repro: 整份 2000 行,那一包 300 行。席上寫 `r1-pack-a.patch`,最外層寫同一檔的絕對路徑,行數填 2000
```
    r1-pack-a.patch:300 行
    /tmp/…/code-x/r1-pack-a.patch:300 行
  這一席只看了這幾份 → --scope-lines 改填 600;--snapshot 照舊(好幾份,改成其中一份會讓引句錨不到)
```
file: `scripts/lumos:28829`

- **原因**:去重只比字串,沒有比解析後的實際檔案。
- **結果**:擋下本身是對的,但叫人改填的 600 是錯的,照做就寫進帳。反過來,如果那一包剛好是整份的一半,加總會等於整份,本來該擋的就放行了。
- **限制**:我沒有確認現有派工單有沒有這種混寫。

## 資源與時間預算查核(沒有另立發現)

- **子程序**:新增的 git 呼叫都走 `subprocess.run`,例外或 Ctrl-C 時子程序會被收掉,沒有新的執行緒或背景程序。`_plan_first_commit` 與 `git grep` 沒有逾時,沿用舊 helper。
- **風險高多跑的 git**:`_plan_head` 1 次、`git log` 1 次,每條款每支測試再跑 `rev-parse` 加 `grep` 共 2 次,同名測試不去重。只在手動的 `spec-gate` 上跑,我沒有量耗時,列不出會擋下正常操作的具體輸入。
- **記憶體**:`_newline_count` 分塊讀,管線和裝置檔會被 `is_file` 擋掉。派工單 JSON 整份讀入,深層巢狀的 `RecursionError` 有接住。
- **其他三塊**:`_drift_ack_live`、治理統計多一格、型錄自檢併清單(多讀一次型錄),沒看到資源問題。

## 證據包與固定席

誤報: Eb3dd44e0245c 理由:指向新增的讀檔,`_newline_count` 用 `with open(...)`,所有返回與例外路徑都會關檔。

固定席筆記只有附檔裡的摘要,我沒有逐篇開全文。

| 節點 | 判定 |
|---|---|
| `design-loop` | 不影響:處置閘沒改,新擋點只在 `canary record` 寫帳前 |
| `loop-convergence-recording` | 收斂判定沒改;寫側多一道擋,受 F1、F3 影響 |
| `lumos-cli-read` | 不影響:`search` 沒動 |
| `guard-kill` | 不影響:rc 順序與 `--json` 輸出沒動 |
| `bound-tests-gate` | 不影響:`code-loop check` 的跑測試邏輯沒動 |
| `lumos-cli-lifecycle` | 不影響:re-inject 沒動 |
| `kotlin規則包` | 型錄沒查證改成回失敗,跟本次宣告的行為一致 |
| `pitfalls-code-loop` | 不影響:分級與表態沒動 |
| 只列名的其餘節點 | 沒逐篇讀,不下個別結論 |

**新增殘留**:附檔說殘留算不出來。我查了這個範圍內 `governance/residual-index.json` 與 `docs/.governance-log.jsonl` 的差異,沒有任何含 residual 的行,所以沒有要逐條回答的殘留問答,也就沒有換編號、改字重問或第二代理是否不同可查。

實驗用的臨時目錄 `/tmp/lumos-seat-work/code-小缺口第二批/資源-sonnet` 已刪除,被審工作目錄沒有寫入。

最高等級:major
