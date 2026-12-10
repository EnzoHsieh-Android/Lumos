severity: minor

整體結構對得上。新碼放的位置和呼叫方向都跟鄰居一樣,沒有發現 major。有兩處值得編排者判一下(標 ⚠),另有兩條 minor。

**問 1:分層與依賴方向**

對齊的地方:
- `_pa_not_checked` 與 `_pa_engine_note` 放在 `_pa_*` 一組裡,結束碼 3 由 `_pa_need` 與 `_pa_check_cmd` 統一回傳,沒有另開出口。`note` 層級也有既有函式 `_pa_note` 在用。
  - 對照:``file: `scripts/lumos:51085` ``
- lint-new 乾淨通過的帳,走的是既有的 `_gate_event_or_warn`。判定函式只回傳、帳由 `_codeloop_lint_new_step` 這一層寫,跟上方迴圈同一個做法。`("lint-new", "passed")` 也補進了 `_GOV_LOCAL_PAIRS`。
  - 對照:``file: `scripts/lumos:91379` ``
- `_is_toolchain_repo` 沿用既有函式,沒有自己判。
  - 對照:``file: `scripts/lumos:38786` ``
- `_init_choice_preview` 讀 `_CHOICE_LANGS` 的 `profile`、`label`、`scan_ext`,沒有另列一份語言表。
  - 對照:``file: `scripts/lumos:85809` ``

不完全對齊的地方(finding 1、2、3)見下方列表。

**問 2:命名與錯誤處理**

多數對齊:
- `_pa_validate` 的 `add("note", …)` 與既有 `add("error"|"remind", …)` 同一套 `level` 寫法。
- `_init_choice_preview` 用 stdout 加 `⚠` 前綴,跟 `_init_cs_warn` 一樣。
  - 對照:``file: `scripts/lumos:39869` ``
- lint-new 的 `passed` 用 `hard=False`,跟旁邊的寫法一致。

不一致的地方是 finding 3(日期寫法)。

**問 3:第二種做法**

- `_lint_stack_advice` 自己讀 `.lumos/config.json` 並解析 `test_profile` 與 `platforms`,沒走 `load_platforms` 或 `load_test_profile`。見 finding 1。
- `_dotnet_output_dir` 是在 `_stack_scan_skip` 之外另加的一個略過判斷。見 finding 2。
- 其餘的 `_delguard_code_part`、`_rule_when_symbol_non_py`、`_pa_engine_note`、`_pa_not_checked` 在 `scripts/lumos` 裡找不到同功能的既有函式,不算第二種做法。

**不對齊清單**

1. ⚠ `_lint_stack_advice` 繞過讀設定的既有入口。
   - 它自己 `json.loads` 設定檔,再重做 `platforms` 與 `test_profile` 的分支。既有的 `load_platforms`(`scripts/lumos:6684`)與 `load_test_profile`(`scripts/lumos:6547`)已經做同一件事,而且 `load_platforms` 接受 `cfg` 參數。
   - 作者的理由寫在註解:沒設定檔時 `load_platforms` 會預設成 C#,那是相容用的預設,不是專案說的。這個理由成立,所以 `load_platforms` 不能直接拿來用。
   - 另一邊,`scripts/lumos` 裡直接讀 `.lumos/config.json` 的地方不少(例如 `:4573`、`:6384`、`:13234`、`:24507`、`:39779`、`:39920`),這支檔本身就兩種做法並存。鄰居不一致,我不硬判 major。
   - 建議:至少讓它跟 `load_platforms` 共用 profile 名抽取,或在註解指向 `load_platforms` 為何不能用。
severity: minor
   - blocking: no
   - 引句:「cfg_path = Path(repo_root) / ".lumos" / "config.json"」
   - ``file: `scripts/lumos:6694` ``

2. ⚠ `_dotnet_output_dir` 是在 `_stack_scan_skip`(`scripts/lumos:39651`)之外另加的 obj/bin 略過判斷,而且只掛在一個呼叫點(`:39684`)。
   - 另一個走 `_stack_scan_skip` 的掃描(`_android_build_texts`,`:45678`)不套這條規則。那個掃描找的是 Android 建置檔,不是 .cs,所以分開有道理。
   - 作者也寫明「別的技術棧的 bin/ 可能是原始碼」,所以不放進共用清單。
   - 兩個條件函式並列(`_stack_scan_skip(d)` 與 `_dotnet_output_dir(d, filenames)`)可以接受,但之後如果別處也要掃 .cs,要記得套第二條。
severity: minor
   - blocking: no
   - 引句:「dirnames[:] = [d for d in dirnames if not _stack_scan_skip(d) and not _dotnet_output_dir(d, filenames)]」

3. `_pa_need` 取今天日期的寫法跟鄰居不同。
   - 新碼用 `_dt.datetime.now().astimezone().date()`。同檔其他處多用 `_dt.datetime.now(_dt.timezone.utc).astimezone().date()`(`:4510`、`:4918`、`:5241`)。`_pa_validate` 的另一處仍留著 `date.today()` 的形式。
   - 結果同值,只是第三種寫法。
severity: minor
   - blocking: no
   - 引句:「F = _pa_validate(v, _dt.datetime.now().astimezone().date())」

4. `_INIT_ONBOARD_HINT` 是以 profile 為鍵的另一張小表,跟 `_CHOICE_LANGS`(也以 profile 為鍵)平行。
   - 擴充別的語言時要記得兩邊都改,但這張表只放指路字串,放進 `_CHOICE_LANGS` 會污染選擇點的設定,所以只算輕微的散落。
   - `_LINT_STACK_ADVICE` 也是同樣的以 profile 為鍵的表,用途不同。
severity: minor
   - blocking: no
   - 引句:「_INIT_ONBOARD_HINT = {"csharp-xunit": ";接入步驟看 csharp-idioms 技能的〈接入清單〉一節"}」

不對齊共 4 條,其中 major 0 條。

我沒有審技術正確性,也沒有跑測試。
