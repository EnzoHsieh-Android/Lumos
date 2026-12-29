severity: minor

### F1 規格閘走 fail-open 那條路時,治理帳那一行會超過 4096 位元組
severity: minor
blocking: 否
file: `scripts/lumos:20474`
引句:「_gate_event_fit(rr, "spec-gate", "fail-open", why, more, "choice_files")」
依據: repro: 在臨時 repo(有 `docs/`)載入主程式,依序呼叫上面這句與 `_gate_failopen(rr,'spec-gate',why,extra=more)`。`choice_files` 取 20–59 筆、每筆路徑長度取三種,量寫出的那一行
```
truncated cases 61 over 4096 26 max bytes 4120
```
- **走法**:範圍算不出,或圖譜不在 repo 底下時,走 `_spec_gate_push_failopen`。
- **原因**:量長度時沒傳 `head_sha`。寫帳時 `_gate_event` 才自己補上 HEAD,所以實際寫出的行比量到的多出 `commit` 與 `head_sha`。
- **結果**:檔清單長到需要截斷時,61 個案例有 26 個超過 4096 位元組,違反 S19「不超過 4096 位元組」。`_gate_event_fit` 的說明寫明這個形狀是之前出過的錯。
- **同族**:第 20457 行(`not scanned` 分支)量的時候 note 給空字串,寫的時候是一整句原因,量的跟寫的也不是同一行。

### F2 沒有圖譜或規格閘沒跑完時,單獨詢問那支不印「這個設定已無效」
severity: minor
blocking: 否
file: `scripts/lumos:121217`
引句:「跟規格閘裡是同一支判定(_choice_push_round 帶 broken):宣告了平台而且改到那個語言的正式碼才擋」
依據: rule:Projects/選擇點沒查成就不放行_計劃#S16
- **輸入**:沒有圖譜的專案,環境裡還設著 `LUMOS_CHOICE_SINCE=9999-01-01`,推一個改到 Kotlin 的提交。
- **走法**:掛鉤不叫 `spec-gate`,改叫 `code-loop check --choice-only`。`cmd_codeloop_choice_only` 沒有呼叫 `_env_test_only_notice`,只有 `_spec_gate_push_check` 有呼叫。
- **結果**:推送被擋,畫面沒有講這個設定已無效、也沒講新的出路。S16 要求推送時印出來。

### F3 單獨詢問那支寫「改到正式碼才擋」,實際只改測試檔也擋
severity: minor
blocking: 否
file: `scripts/lumos:121219`
引句:「宣告了平台而且改到那個語言的正式碼才擋;單次略過與寫帳也在那裡。0=放行、1=擋下。」
依據: repro: 臨時 repo 宣告 `kotlin-junit`,只新增 `app/src/test/kotlin/FooTest.kt`,分別以帶 `broken` 與不帶 `broken` 呼叫 `_choice_push_round`
```
BROKEN:
[spec-gate 推送前] 選擇點對帳:改到 1 支——沒查成 1
NORMAL:
[spec-gate 推送前] 選擇點:這次不用處置(Kotlin:改到的行沒有 Kotlin 正式碼)
```
- **原因**:`account()` 在 `if langs and self.broken` 就回「沒查成」,這一步在 `required()` 濾掉測試檔、產生檔、排除目錄之前。
- **影響**:沒有圖譜的專案只改測試檔也推不出去,而且沒有地方記帳,不能單次略過。
- **判定**:計劃〈沒查成就擋〉與 S11 寫的是「改到那個語言」,行為本身符合計劃。錯的是這段說明裡的「正式碼」三個字。

### 其他追過、沒找到錯的地方
- **測試執行器判定**:`_kt_under_test_runner` 要 TMPDIR 叫 `gctl-run-*`,而且 HOME 在它底下。正式推送不會誤判成是,分片子程序各自重新隔離。
- **改用 `_env_test_only` 的讀取點**:預設值與型別跟原本一致,用到的名字都在登記表裡。
- **掛鉤**:`_ck_why`、`ck_rc`、`_ck_files` 在 `set -u` 下都先賦值。離開碼 128 以上由 `pp_stop_if_signaled` 停下。刪除的 ref 在更前面就跳過。註記型標籤會剝到提交。介面版本兩邊都是 3。
- **拆小的函式**:`_walk_test_files`、`discover_test_methods`、`_platform_declares` 對照原寫法,行為沒有走樣。
- **放行清單**:`_lint_waivers_split` 多回一份放在最後,既有用 `[3]`、`[4]` 取值的地方照舊對。
- **範圍起點**:`_push_range_start` 不帶 `strict` 時 `must=None`,原呼叫端行為不變。

### 證據包
- **Ecb762a4d1c3a**(`scripts/lumos:49069`,資源,`_confirm_tty_open` 的 `os.open`):這次只把讀環境變數改成 `_env_test_only`,開檔旗標與回傳 fd 的方式沒動,沒有新增資源問題。

### 圖譜固定席
- **bound-tests-gate**(合約:波及到的合約測試紅就擋):這包沒動 `code-loop check` 的判定。新增的 `--choice-only` 在分派時提早返回,掛鉤裡原本那支 `code-loop check` 照舊呼叫。不影響。
- **guard-kill**(rc 優先序、`--json` 純度):這包沒動 `guard kill`。不影響。
- **lumos-cli-lifecycle**(re-inject 保留 sentinel 外內容):沒動注入。`_init_choice_preview` 只改說明文字。不影響。
- **lumos-cli-read**(search 預設排除 superseded):沒動查詢。不影響。
- **測試假綠形態**(還原翻紅釘要配前置斷言):這是測試寫法的合約,這一包沒有測試檔,沒有可破壞的地方。
- **code-loop 守衛 main-direct 盲區(事故)**:`code-loop` 留痕判定與推送範圍的預設行為沒變,`strict` 只有選擇點那一道會傳。不影響。
- **測試執行器**:`_kt_under_test_runner` 多要求 HOME 在暫存根底下,與 `_isolate_environment` 的做法一致。
- **pitfalls-code-loop**:`LUMOS_CODELOOP_TIER_MATCH_SINCE` 仍是使用者可設的例外,讀法沒動。
- **其餘只列名的節點**:這包改的是選擇點推送檢查、環境變數讀法、掛鉤一段與總表兩列,沒看到會推翻它們宣稱行為的改動。這些節點我只憑清單判斷,沒有逐篇打開。

### 新增殘留
沒有新增。`git diff f56fbe08d..HEAD` 對 `governance/residual-index.json` 與 `docs/.governance-log.jsonl` 都沒有任何改動,所以沒有換編號或改字重問的對象,也沒有第二個代理可比。

最高等級:minor
