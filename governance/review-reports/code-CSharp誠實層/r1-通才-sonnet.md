severity: major

## Findings

1. 「單一常數」的維護說法不成立:把 `.cs` 加進常數,提醒消失但檢查還是沒做
severity: major
blocking: 是(違反計劃〈合約候選〉第 3 條:提醒與各道判斷讀同一個常數;改壞時測試照綠)
計劃、`_TG_LIMITS` 與程式註解都寫「以後某道認得 `.cs`,改 `_TG_SRC_EXTS` / `_KT_SIT_EXTS`,提醒同時消失」。但這兩個常數只管分類(`_tg_kind`)與選擇點 diff 的路徑篩選。真正的比對還有別的寫死處:函式切法與斷言判讀只認 Kotlin/Java,`_rg_hunks` 的 `git diff` 寫死 `"*.kt", "*.java"`,選擇點用的是 Kotlin 型錄與 `.kt` tempfile。

最小重現:
- 建 C# 專案,`X.Tests/FooTests.cs` 把 `[Fact]` 改成 `[Fact(Skip="x")]` 並刪掉斷言。
- 在同一個程序裡設 `m._TG_SRC_EXTS=(".kt",".java",".cs")`,再呼叫 `m.cmd_test_guard(repo=".", diff_range="HEAD~1..HEAD")`。
- 輸出:沒有任何「提醒:」,且「作弊候選 0 條」,rc 0。這正是計劃要消滅的「看起來通過、其實沒比」。

驗收測試 S2 的「_TG_SRC_EXTS 換成含 .cs → 不再出現沒看提醒行」把這個陷阱釘成了預期行為,所以不會紅。總路線第 3 層(test-guard 認 `[Fact]`)按文件配方先改常數,就會落入這個陷阱。建議:新增的提醒要另外驗證那一道真的認得該副檔名(例如測試要求換常數後 `.cs` 真能列出候選),或把配方改寫成「常數只是宣告,認得還要改 X、Y」。
引句:「改這個常數,提醒同時消失」
file: `scripts/lumos:56232`(`_rg_hunks` 寫死 `"*.kt", "*.java"`)
file: `scripts/lumos:56506`(`_TG_SRC_EXTS` 只被 `_tg_kind` 讀)

2. 沒有可比對的範圍時,放行小結印出誤導的「沒看的檔算不出來(git 讀不到)」
severity: minor
blocking: 否(只多一行誤導提醒,rc 不變)
`_codeloop_disp_range` 在「分支是主線」時原樣回 `diff_range`,而這個值可能是 None(merge-base 等於 HEAD),新專案首推主線時也可能是全零起點。`_codeloop_unseen_step` 的 `ends = _lens_range_ok(rng) if rng else None` 就會回 `{"error": "git 讀不到"}`。計劃寫的是「沒有改動、不印」,實際卻印出每次主線推送都會看到的誤導行。

重現:C# 專案(`.lumos/config.json` 為 `{"test_profile":"csharp-xunit"}`),在 main 上、沒有遠端時跑 `lumos code-loop check`,輸出為
`✅ ... merge-base == HEAD(無 branch diff)` 加上 `  提醒:沒看的檔算不出來(git 讀不到)`。
git 其實讀得到,只是沒東西可比。這一行會在每次無範圍的主線推送出現,久了使用者會學會無視「提醒:」。
引句:「ends = _lens_range_ok(rng) if rng else None」
file: `scripts/lumos:86585`(`_codeloop_unseen_step` 取 `ends` 那段)

3. 關鍵分支的測試缺口:`mech_only` 不算、新增告警閘「off 或沒跑就不算」、`keep_going`
severity: minor
blocking: 否(這幾條有具體測試可補,但目前沒有被改壞的實際證據)
`arm_unseen` 的 `if not mech_only`、`if lv is not None and lv.get("status") != "off"` 這兩個守衛,在 diff 新增的測試(S1–S5)裡找不到任何一條會因拿掉它們而翻紅。具體改壞:
- 拿掉 `status != "off"` 條件,使用者用 `LUMOS_SKIP_LINT_NEW=1` 刻意關閘後,小結仍印「新增告警閘 N 支」。
- 拿掉 `mech_only` 判斷,代碼審通過前的兩道檢查會多跑 3 支 git 並寫 `last_unseen`。

這是計劃 S3 沒列的路徑。建議各補一條先紅的測試。
引句:「if lv is not None and lv.get("status") != "off":」
file: `scripts/lumos:86612`

4. 同一份 `.lumos/config.json` 在一次判定中被解析三次,`_unseen_choice_cell` 還跟既有的 skip_dirs 讀法分岔
severity: minor
blocking: 否(沒有錯誤輸出,只有重複工作與兩套讀法)
`_unseen_decl_cfg` 讀一次設定、`_unseen_decl_exts` 對三格各叫一次,再加 `_unseen_choice_cell` 自己 `json.loads` 一次。既有的 `_choice_skip_dirs_at` 讀的是可信版本(範圍起點與主線的分叉點),新程式讀工作目錄版本。計劃已明講只提醒、沒有繞過動機,所以不算洞。但同一個選擇點口徑現在有兩套 skip_dirs 讀法,日後只改一邊會漂移。
引句:「cfg = json.loads((Path(rr) / ".lumos" / "config.json").read_text(encoding="utf-8"))」
file: `scripts/lumos:80811`(既有 `_choice_skip_dirs_config` 與 `_choice_skip_dirs_at`)

## 逐角度沒找到具體失敗情境的項目(不列為 finding)
- 刪掉的行為:`_tg_kind` 的字面 `(".kt", ".java")` 與 `_kt_sit_hunks` 的 `"*.kt"` 改讀常數後值相同,行為不變。`_sc_changed_files` 抽出 `_sc_numstat` 後,既有兩個呼叫端因 `deadline=None` 時 `timeout=None` 而行為不變。
- 跨檔追蹤:`_codeloop_guard_verdict` 只有兩個呼叫者,其中 `mech_only=True` 那個不設掛勾。`fin` 在擋下時不呼叫掛勾,放行早退經過 `fin`(實測 pitfalls 失敗與 tier 非 high 兩種放行都有印)。
- 效率:對本 repo 約 2.2 萬檔的樹,`_nodehome_layout` 算一次約 0.06 秒,三格各算一次可忽略。
- NFD 檔名:在 `core.precomposeunicode=false` 下用 NFD 的 `é.cs` 實測,選擇點與作弊比對兩種模式都正確列出,沒有問題。
- 慣例:`~/.claude/CLAUDE.md` 與專案 `CLAUDE.md` 找不到可逐字引出且被這份 diff 違反的一條。

## pitfalls manifest
1 條(`scripts/lumos:86594` 鎖保護)屬併發類,範圍外,判誤報,不處理。

## 圖譜鏡頭逐條
- Issues/code-loop守衛main-direct盲區:會牽連 `scripts/hooks/pre-push`。本次只把放行轉印樣式抽成 `_cl_ok_forward_re`,字串一字不改,放行路徑照舊。但 finding 2 顯示主線推送、無範圍時會多一行誤導提醒,不破壞合約。
- bound-tests-gate ★INVARIANT★:沒動合約測試的跑法與擋下語意。hook 只換變數,沒影響。
- pitfalls-code-loop ★RISK★:`_CodeloopKg.fin` 多了放行時掛勾,擋下時不叫。擋下與放行判定、rc 不變,風險面集中在 finding 3 的缺測。
- guard-kill、design-loop、lumos-cli-lifecycle、lumos-cli-read、測試假綠形態:本次 diff 沒有碰到這些節點的合約點(`--json` 單行輸出、處置閘第五步、sentinel、search superseded)。`test-guard --json` 多了 `unseen` 鍵,但那是 test-guard 而非 guard-kill 的 JSON,沒有違反。
- 殘留段:diff 沒改 `governance/residual-index.json`,不用答。

最高 severity:major,blocking 條數 1(finding 1)。
