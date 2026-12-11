preflight-4: ran

# 設計審首輪前掃紀錄(秘密掃描與套件弱點接進推送前_計劃)

被掃:`docs/lumos-toolchain-knowledge/Projects/秘密掃描與套件弱點接進推送前_計劃.md`(掃前 518 行)。對照的主線:本工作樹的 `scripts/lumos`、`scripts/hooks/pre-push`、`scripts/hooks/claude/stop-lint-hook.py`、`scripts/merge-claude-settings.py`、`.github/workflows/ci.yml`、`scripts/test_lumos.py`、`skills/csharp-idioms/`。

四類命中數:① 10 處、② 1 處、③ 2 處、④ 5 處(其中 4 處是語意類)。升級項 5 項(下面,都沒動計劃)。

## ① 未定義的詞(10 處,全改在計劃真檔)

| # | 改前 | 改後 |
|---|---|---|
| 1 | 〈用詞〉依賴層:「宣告在專案的依賴層宣告檔」,檔名全篇沒出現 | 補 `.lumos/lint-deps.json`、形狀 `{"cmds": [...]}`、兩個佔位 `{LINT_SARIF_OUT}` `{LINT_FILES}` |
| 2 | 範圍 4 用了「整專案命令」沒解釋 | 〈用詞〉新增:`.lumos/lint-project.json`,C# 的 `dotnet-sarif` 走這條 |
| 3 | 〈用詞〉總模式:「值是擋、只報、關三種」,而條款與預期值表寫 `warn`、`block` | 改成 `block`(擋)、`warn`(只報)、`off`(關),並註明 `secret_scan.gate`、`lint_new.deps_gate` 同形 |
| 4 | 「治理帳」全篇用、沒解釋 | 〈用詞〉新增:寫入器 `_gate_event`,閘名要先登記 `_KNOWN_GATES` |
| 5 | 「放行檔」沒解釋 | 〈用詞〉新增:`.lumos/lint-waivers.json`,`lumos lint-waive` 寫它 |
| 6 | SARIF、OSV-Scanner、OSV 沒解釋 | 〈用詞〉各補一句 |
| 7 | 「卷證」沒解釋 | 〈用詞〉新增:指 `governance/review-reports/秘密掃描與套件弱點接進推送前/` |
| 8 | 範圍 3「每一道都判完再擋」「給掛鉤讀的那一行」沒給旗標與標記 | 補 `code-loop check --keep-going` 與輸出裡 `LUMOS-BLOCKS:` 開頭那一行 |
| 9 | 範圍 2 預篩寫「專案的檢查宣告檔」「專案設定檔」沒給檔名 | 補 `.lumos/lint.json`、`.lumos/config.json` |
| 10 | 「既有的消毒函式」沒給名字(範圍 1 輸出不印秘密本體) | 補 `_out_clean`(主線 `lint-waive --list` 與擋下訊息用的那支) |

## ② 壞引用(1 處)

- 範圍 6 與條款 S34 的〈秘密掃描〉:`skills/csharp-idioms/security-scans.md` 裡沒有這個標題,實際標題是〈秘密掃描:專案自己跑,目前不能登記成證據〉。範圍 6 改成寫全名並註明「下面與條款簡稱〈秘密掃描〉」。條款行 S34 沒動字。
- 其餘引用都對得上:全部 `[[…]]` 連結(含 frontmatter)的檔都存在;`refcheck` 8 筆 ok、0 缺;〈相依套件弱點掃描當資安證據〉與〈檢查閘接法〉(`skills/csharp-idioms/SKILL.md`)標題存在;`t_lint_deps_layer`、`t_lint_cmd_targets` 在 `scripts/test_lumos.py`;`_lint_wt_resolve_tool`、`_git_is_shallow`、`_lint_wt_changed`、`_lint_wt_pairs`、`_lint_new_key`、`_is_dep_manifest`、`_DEP_MANIFESTS`、`_DEP_MANIFEST_SUFFIXES`、`_stack_changed_ok`、`_codeloop_guard_verdict`、`_gate_event`、`_render_gov_stats`、`_lint_new_tools`、`_lint_new_extract`、`LUMOS_SKIP_LINT_NEW`、`dotnet-sarif` 都在 `scripts/lumos`;`_inner_budget` 在 `stop-lint-hook.py`(不在主程式,計劃是照掛鉤講的,沒錯);主線提交 51cf78eca 存在;`lumos rejections`、`lint-new`、`anchor` 子指令存在。
- 「既有四支轉接」實數:`sqlfluff-sarif`、`stylelint-sarif`、`dart-sarif`、`dotnet-sarif`,四支,對。
- 「待開」的 Issue(資安證據閘覆蓋證明沒綁工具)計劃本來就說待開,不算壞引用。

## ③ 範圍自相矛盾(2 處,改在計劃真檔)

1. 範圍 4 只寫了 `lint_new.deps_gate` 設成只報、關時怎麼做,沒寫設成擋;但條款 S14 與預期值表 S14 要求「`deps_gate=block`、總模式 `warn` 時擋」。改前:無此句。改後:範圍 4 補一條「設成擋時,依賴層比出來的新增弱點照擋,不看總模式是不是擋(S14)」。
2. 範圍 6「四個家節點」與 frontmatter `lands_in` 列了五篇。改前:「四個家節點補 WHY 與 PITFALL」。改後:寫明四篇是管程式碼與掛鉤的 pitfalls-lint-adapter、pitfalls-code-loop、回合結束寫法檢查、bound-tests-gate,`csharp規則包` 管技能檔、文件說明寫在它那裡。依據:各節點 `about_code`(adapter 與 code-loop 只列 `scripts/lumos`,回合結束列掛鉤檔,bound-tests-gate 列 `ci.yml`、`pre-push`、`scripts/lumos`,csharp規則包列 `skills/csharp-idioms/*`)。
- 逐項核過沒有矛盾的:離開碼(範圍 1:0/1/2/3)對 S3、S6、S7、S17、S22 的預期值一致;`budget_sec` 預設 60 對〈要人裁〉13 一致;回合結束 5 秒對〈要人裁〉7 一致;〈回退〉殺傷力清單列的條款全都存在;〈實務隱患〉說 S11、S20 釘住無改動專案,兩條都在;〈不做〉與範圍沒有一項既做又不做。

## ④ 機械宣稱驗語意(5 處;1 處只是補名字,4 處語意類)

語意類逐條:

1. 修改前原句:「用參數清單直接開程序、不經殼層;開程序與逾時收尾用既有的 `_kill_run`。」
   修改後:改成逾時收尾用既有的 `_kill_proc_group`,並明寫「開程序要新寫一支小函式」:`_kill_run` 把命令字串交給殼層(`shell=True`)且環境只能加不能刪,`_lint_spawn` 給參數清單時雖不經殼層卻把工具的錯誤輸出丟掉、環境只洗掉選擇點的協調變數,而計劃要讀筆數與錯誤行、要拿掉 `GITLEAKS_CONFIG` 與 `GITLEAKS_CONFIG_TOML`;新函式沿用 `_lint_spawn` 的 `shell=False`、`start_new_session=True`。
   依據:`scripts/lumos` 的 `_kill_run`(`subprocess.Popen(cmd, shell=True, ...)`、`run_env.update(extra_env)`)、`_lint_spawn`(`stderr=subprocess.DEVNULL`、`env=_choice_shard_scrub_env()`)。
2. 修改前原句:「工作目錄裡沒提交的設定檔改動不採用(同回合結束檢查既有的規矩:只自動採用已提交的宣告)。」
   修改後:寫明精神相同、做法不同:既有的是宣告檔有未提交改動時整次不查,這裡是取已提交那一版照跑。
   依據:`_lint_wt_unready`(宣告檔不乾淨回「刻意不查」);`Systems/回合結束寫法檢查` 的 RULE「宣告檔要已提交且乾淨」。
3. 修改前:範圍 3 只說秘密掃描「輸出一行沒檢查與原因」,沒講不擋放行時這行會不會被印出來。
   修改後:新增一條「不擋時那一行怎麼被看到」:推送前掛鉤在代碼審檢查離開碼 0 時只轉印符合 `_cl_ok_forward_re`(`提醒|受波及合約測試|表態閘|安全證據`)的行,秘密掃描的不擋行要以「提醒:」開頭或把「秘密掃描」加進樣式,不然 S27 要驗的輸出會被濾掉。
   依據:`scripts/hooks/pre-push` 的 `_cl_ok_forward_re` 與 `[ -n "$_cl_out" ] && { ... grep -E "$_cl_ok_forward_re" ...}`。
4. 修改前:〈範圍 1〉治理帳寫「新閘名 secret-scan」,RETIRE-IF 與 REVISIT 卻要從「治理帳裡秘密掃描的放行事件」量。
   修改後:註明放行事件照既有行為記在新增告警閘名 `lint-new`、種類 waived,不在 `secret-scan` 下;RETIRE-IF 量法與 2027-01-31 的 REVISIT 改成「閘名 `secret-scan` 的擋下事件數 + 放行檔裡 `secret:` 開頭的條目數」;並補閘名清單的真名 `_KNOWN_GATES`。
   依據:`cmd_lint_waive` 呼叫 `_gate_event_or_warn(repo_root, _LINT_NEW_GATE_NAME, "waived", ...)`、`_LINT_NEW_GATE_NAME = "lint-new"`、`_LINT_NEW_WAIVERS_REL = ".lumos/lint-waivers.json"`、`_gate_event` 對 `_KNOWN_GATES` 的檢查。
5. (補範圍,語意) 工作目錄模式沿用 `_lint_wt_pairs` 取清單,而它把 `.lumos/` 底下的檔排除。改後在範圍 1 該步補一句括號:這裡沿用、那一層留給推送前掃。依據:`_lint_wt_pairs` 的 `ents = [e for e in ents if not e[2].startswith(".lumos/")]`。

核對過、與計劃一致、沒改的宣稱(讀了程式的語意,不只名字):
- 回合結束掛鉤:預篩只看 `.lumos/lint.json` 有 `ast-grep` 字樣;擋下要「離開碼 1、最後一行是結果 JSON、status 為 blocked 且 new 非空」三件都成立;同回合同批只擋一次、最多三批(`MAX_BATCHES = 3`、`_claim`);吞掉的逾時記掛鉤事件(`_mark_event`);天花板 30 秒(`merge-claude-settings.py` 的 `HOOK_BUDGET`)、內層「剩多少給多少」(`_inner_budget`);不擋的情形在錯誤輸出各印一行。
- 推送前:`_codeloop_guard_verdict` 的 docstring 寫六道(安全證據、Android 端到端、合約測試、表態、新增告警、代碼審留痕),安全證據排在所有放行早退之前(1.5 步),計劃說的第七道插法站得住;推 tag 時掛鉤只叫 `code-loop check --security-only`;掛鉤只對 `code-loop check` 傳 `--push-old`、用 `grep dest=` 探測新旗標(計劃說「新增遠端名參數、照既有版本探測」成立);`_PP_REMOTE` 與 `git rev-list ... --not --remotes` 的用法在「每支檔有家」那一步已存在;CI 的代碼審檢查帶 `$BEFORE..$SHA`。
- 新增告警閘:`lint_new.gate` 值為 `block/warn/off`;依賴層命令「時間預算沒跑到」(kind budget)、「參數太長」(kind too-long)算擋、「工具沒裝、跑不出報告」(kind env)自動放行並記帳(`_lint_new_classify`);回合結束路徑呼叫 `_lint_new_cmd_targets` 時依賴層傳空,所以不跑依賴層;依賴層宣告在 `.lumos/lint-deps.json`;`_DEP_MANIFESTS` 與後綴名單確實沒有 `Directory.Packages.props`;`t_lint_deps_layer` 驗的是未設任何依賴層設定時改套件清單會被擋(預設 block);`LUMOS_SKIP_LINT_NEW` 只認 `1`;`lint-new` 離開碼(1 擋、0 乾淨或只報或關、3 沒檢查、2 用法錯)與計劃的 `secret-scan` 離開碼同形。
- `lint-waive`:理由去空白後至少 10 個字;放行前在終端問一句、分人或 AI(`_waive_origin_tty`);指紋可帶前綴(`kt-situation:` 原樣放行、`choice:` 另有處理),計劃只引 `choice:`,不算錯。
- 技能檔:〈檢查閘接法〉在 `SKILL.md`;security-scans.md 的相依段已有每支鎖檔一個 `-L`、127 照樣寫報告、報告含絕對路徑的說法,與計劃引述一致。

## 升級項(不動計劃,交審查席)

1. **預設連線的 osv-sarif 對上 d1 的「安全」解讀。** 總路線決策 d1 記的編排者解讀含「不把程式或資料送到外部服務」(待使用者確認)。〈要人裁〉第 8 項建議預設連線,會把私有套件的名稱與版本送到 OSV 公開服務。計劃已誠實講送出什麼,但沒有拿它跟 d1 的這一句對照。這是核心取捨(預設連線或離線),我沒改。
2. **秘密掃描設定放寬的時機沒處理。** 主線 `_lint_new_relax` 讓「同一次推送把 `lint_new.gate` 從 block 放寬成 warn/off」照放寬前的值判。計劃的 `secret_scan.gate` 沒有對等規則:同一筆推送改成 off 立刻生效。另外,掛鉤與推送前讀 `secret_scan` 設定時讀工作目錄還是已提交的版本,計劃沒寫(回合結束的既有精神是只採已提交)。
3. **「沒掃擋、沒檢查不擋」的取捨與預設關**(〈要人裁〉2、3、4)屬使用者要裁的項,前掃不動。這裡只記:對照 `_lint_new_classify` 的既有做法(環境不可用自動放行、其餘擋),計劃的分法與主線同方向,沒有衝突。
4. **名字撞用。** 主線已有 `secret_scan` 這個字:安全證據閘的證據種類(`_SECINV_KINDS_V2`)與工具分類表(`_SECTT_TOOL_CATS`)。計劃的設定區塊 `secret_scan` 與回合結束預篩「檔案裡有 `secret_scan` 字樣」跟它不同命名空間,但字面相同,實作與測試要留意;名稱屬〈要人裁〉12 的暫定項,沒改。
5. **放行時終端確認的提示文字。** `_lint_waive_origin` 對非選擇點、非情境段的指紋印「放行這條新增告警」,`secret:` 指紋會套到這句。這是實作時的小事,且屬文案,列給審查席判斷是否要在計劃寫一句。

## 我實際讀了哪些函式與段落

`scripts/lumos`:`_lint_wt_resolve_tool`、`_kill_run`、`_lint_spawn`、`_lint_wt_changed`、`_lint_wt_pairs`、`_lint_wt_unready`、`_lint_new_wt_verdict`、`_lint_new_config`、`_LINT_NEW_GATE_MODES` 與 `_LINT_NEW_DEFAULTS`、`_lint_new_verdict`、`_lint_new_relax`、`_lint_new_tools`、`_lint_new_classify`、`_lint_new_declared`、`_lint_project_fail`、`_is_dep_manifest` 與 `_DEP_MANIFESTS`、`_git_is_shallow`、`_lint_new_key`、`cmd_lint_waive`、`_lint_waive_prep`、`_lint_waive_origin`、`_waive_origin_tty`、`_lint_waive_show`、`_gate_event`、`_KNOWN_GATES`、`_codeloop_guard_verdict`(docstring 與步驟標號)、`lint-new` 的 `--help`;`scripts/hooks/claude/stop-lint-hook.py` 全檔;`scripts/hooks/pre-push` 的範圍推導、`code-loop check` 呼叫、tag 分支與轉印樣式段;`scripts/merge-claude-settings.py` 的 `HOOK_BUDGET`;`.github/workflows/ci.yml` 的 `code-loop check` 呼叫;`scripts/test_lumos.py` 的 `t_lint_deps_layer`、`t_lint_cmd_targets`;`skills/csharp-idioms/security-scans.md` 的標題與秘密掃描、相依掃描兩段;`skills/csharp-idioms/SKILL.md` 的〈檢查閘接法〉;Systems 的四篇家節點 `about_code`、`Systems/回合結束寫法檢查` 的 RULE 行;`Projects/CSharp後端平移總路線_計劃` 的決策 d1;`Verification/2026-12-08_CSharp掃描工具實跑與實餵資安證據閘` 的標題。

## 機械檢查結果(改完後)

- `refcheck --json`:8 筆 ok、0 缺、0 越界。
- `prose-lint`:沒掃到模糊措辭。
- `pitfalls <計劃> --check`:有節。
- `lint Projects/秘密掃描與套件弱點接進推送前_計劃`:0 問題。
- `fold-check`:離開碼 1,是提示性的「鏡像段」與 reverse-omission 清單,改前同樣離開碼 1(37 行);改後多 5 行,都是我補進〈用詞〉的檔名與旗標(`--keep-going`、`.lumos/lint-deps.json`、`lint-project.json`、`lint-waivers.json`、`lint.json`)在摘要沒出現的提示。這份提示清單原本就有二十多條(`--diff`、`--exit-code`、測試檔路徑等),不是 0,沒有修到乾淨;要不要為了它在摘要再列一遍檔名,留給審查席判斷。
- `grep -c '^---$'`:2。
