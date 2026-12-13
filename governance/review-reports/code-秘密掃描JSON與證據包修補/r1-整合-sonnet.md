severity: major

通知那則是我自己停掉全部 `t_secret_scan` 子集(它跑得太久)留下的,不是測試紅。已刪除我自己的臨時目錄。`-k t_secret_scan_json`(42 筆)、`-k t_evidence_pack_secret`(22 筆)、`-k t_evidence_pack_out`(10 筆)、`-k t_evidence_too_long`(2 筆)、`-k t_lint_spawn_child_mask_clean` 都在乾淨 clone 上全綠。

## Findings

### 1. `_repo_walk_lstat` 把 ENAMETOOLONG 當成不存在,`--out` 路徑段過長時行為變差
severity: major
blocking: 是
引句:「★某一段超過檔名長度上限(ENAMETOOLONG)當成不存在★:那種名字在這個檔案系統上本來就建不出來」

- 位置:`scripts/lumos` 的 `_repo_walk_lstat`。`_spec_freeze_out_path` 與 `_evidence_pack_out_check` 也共用它。
- 工單第 5 項只打算修 `--evidence` 讀端與 spec-freeze 計劃路徑的原因句。改動同時讓 `--out` 的檢查把超長段放行,後面的呼叫端都沒有接住這種情況。
- 重現(臨時 clone,把本機 `main` 指到 HEAD):
  - 指令:`python3.14 scripts/lumos evidence-pack <HEAD~1>..<HEAD> --json --out governance/review-reports/<300 個 a>/r1-evidence.json`。
  - 修改後:離開碼 2,stderr 印「內部錯誤(OSError),沒寫證據包」,stdout 印 `{"pack_fail": "internal"}`。
  - 根因:`_evidence_pack_out_check` 的 `os.lstat(outp)` 只接 `FileNotFoundError`,ENAMETOOLONG 沒人接。
  - 修改前(`56bc14706` 的 `scripts/lumos`):印「路徑上不能有符號連結或 .git」並回 `out_outside_repo`,是上來就擋。
- 超長的是最後一段(`governance/review-reports/x/<300 個 a>.json`)時,檢查也會放行,要等整輪收集(掃描要跑一陣子)跑完,才在 `_evidence_pack_write` 回「寫不進去」。修改前這種路徑在收集之前就擋掉。
- spec-freeze 同樣的 `--out`:離開碼 2,訊息變成「已存在而且內容跟要凍的計劃不同」,但那個檔根本不存在,等於講錯原因。
- 計劃 S4 與範圍 2 要求 `--out` 不合規時在收集之前拒絕,`--json` 印 `out_outside_repo` 或 `out_conflict`。`t_evidence_pack_out_write_guards` 與 `t_evidence_too_long_segment_reason` 都沒測 `--out` 超長這條。

### 2. `skills/lumos-project-notes/commands/06-代碼審與推送.md` 第 7 行沒跟著更新
severity: minor
blocking: 否
引句:「整行照貼,開頭就是 `LUMOS-EVIDENCE: `,不要再多加一次」

- 這句是 `skills/lumos-design-loop/templates.md` 新寫的貼法,範本、命令速查、代碼審說明三處的貼法一致。
- 但 `06-代碼審與推送.md` 第 7 行(不在這份 diff 裡)仍寫「證據包收新增告警閘與 pitfalls 的結果(每筆只有來源、規則、檔、行、編號)」。這次已接上密鑰來源,那一格應補上 secret-scan,並提到密鑰命中另帶提交與指紋。照那格操作的人不知道要預期「逐條必答」與「資安沒掃到:off」。

### 3. 計劃 範圍 3 的第二來源說法與現況相反
severity: minor
blocking: 否
引句:「②密鑰掃描:呼叫 `secret-scan --json`(〈範圍〉6,另開分支接;第一個分支的證據包沒有這個來源)」

- 這句是歷史敘述,現在已不成立,但沒標「已接上」,讀的人會以為還沒接。
- 計劃的 `lands_in` 只列證據包、派工鏡頭、codex-harness,沒有 `Systems/secret-scan`,而這次 `Systems/secret-scan` 新增了兩條 WHY 與 `## --json 模式` 一節。

### 4. `Systems/證據包` 第 3 條對「開關要先合進主線」的說明不完整
severity: minor
blocking: 否
引句:「開關讀的是派工範圍起點(跟主線的分岔點)那一版,要先合進主線才生效;被審分支自己改不算。」

- 開關改成讀分岔點那一版後,主線設了 off 也不會影響分岔點早於那次合併的既有分支。
- 例如在主線設了 off,再審一條舊分支,證據包照附。文件只講「要先合進主線」,沒講還要分支把它帶進來。

### 5. `Systems/secret-scan` 的狀態對映缺一種 nothing
severity: minor
blocking: 否
引句:「只有合併提交算 nothing」

- 程式裡 `n == 0 or (n_content == 0 and not merges)`(沒有要掃的提交)也回 nothing。
- 對映句沒寫這一種,三個月後的人會以為沒提交時是別的狀態。

## 逐點答覆

**鏡頭 1,邊界、冪等、測試**
- `secret-scan --json` 各條路徑:
  - 用法錯(範圍格式錯、起點解不出)回 2、不印物件。
  - off 回 0 與 `{"status": "off", "hits": []}`。
  - 例外、取消時 `_SS_QUIET` 都用 `finally` 設回。
  - 寫帳與印字的出口(`_ss_say`、`_ss_say_head`、`_ss_record*`、`_ss_state_save`)我逐一 grep,都有擋。
- 推送前(不帶 `--json`)模式:`_SS_QUIET` 預設 False,`_ss_guarded` 傳入的 `ctx` 跟以前一樣,只多兩個鍵。只跑了 JSON 與證據包相關子集,完整 `t_secret_scan` 沒跑完,推送前模式沒被改到是靠讀程式判斷。
- 二分截斷:實測 100000 筆 lint 條目留 8694 筆、檔 1048540 位元組(≤ 1 MB),`omitted` 91306,筆數加 omitted 剛好等於 100000,耗時約 2 秒。60000 筆同樣留 8694 筆。工單〈什麼條件算修好〉第一條成立。
- 去重加指紋:同一行同規則、只差指紋的兩筆密鑰各得一筆,編號是 `Ebab7443a17ed` 與 `…-2`。
- 擋住的訊號遮罩:`_lint_spawn_preexec` 在子程序那側、exec 之前才解除遮罩,測試確實驗了子程序印出的遮罩。
- 工單〈什麼條件算修好〉的 8 條裡,除第 4 條(路徑段原因句,見 Finding 1)外,我逐條對過,都有對應測試且存在。

**鏡頭 2,pitfalls manifest**
- 第 1 條(`scripts/lumos` 第 61989 行,`global _SS_QUIET`,併發)判誤報。
  - 原因:單一程序、進出用 `try/finally` 還原,這個 repo 判併發類在範圍外。
  - 執行緒只有 `_ss_touched` 的計時器,它只呼叫 `_kill_proc_group`,不碰 `_SS_QUIET`。

**鏡頭 3,圖譜固定席**
- 這次沒附固定席節點,我沒自己補算。
- 我手動對過牽連到的三篇:
  - `Systems/證據包`:程式碼與它的 WHY、PITFALL 摘要一致(狀態名、`state`/`not_checked`、去重鍵、開關讀分岔點),除上面幾條措辭外沒有衝突。
  - `Systems/secret-scan`:八種狀態名、離開碼 0 加用法錯 2、hits 五欄都對得上。
  - 計劃預期值表 S17、S18、S19:都有綁測試,測試都存在。

**鏡頭 4,知識同步與接線**
- 標記行貼法三處(範本、06 命令速查、`skills/lumos-code-loop/SKILL.md`)都是「整行原樣貼」,同一種(見 Finding 2 對 06 的補充)。
- `cmd_secret_scan` 的兩個呼叫端各自拿到的東西正確:
  - 推送閘走原路徑,不經 `as_json`。
  - 證據包走 `as_json=True`,讀最後一行 JSON,任何例外或讀不出都記 `error`、沒檢查。
- 工單〈什麼條件算修好〉的 100000 筆條件成立,各項「修好了」除第 5 項外都屬實。第 5 項只修了 `--evidence` 與 spec-freeze 的原因句,卻在 `--out` 路徑上帶來 Finding 1。

整份最高嚴重度 major(Finding 1)。
