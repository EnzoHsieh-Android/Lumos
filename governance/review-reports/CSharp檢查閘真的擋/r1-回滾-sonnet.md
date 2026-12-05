severity: major

## 入口與出口清點(同一族一次掃完)

下表每列是會改判定結果的入口。表中「退版」指把這次提交還原,或本機與 CI 的工具版本不一致。

| 入口 | 非綠結果 | 使用者現在的出口 | 退版後出口還在嗎 |
|---|---|---|---|
| 整專案命令的宣告檢查(`_lintcheck_validate` 放寬成二選一) | 舊版報「缺 `{LINT_SARIF_OUT}`」 | 改回宣告 | 出口在,但推送前掛鉤的 `doctor --ci` 會因此變紅(見 F1) |
| 新增告警閘,新增告警 | `blocked` | `lint-waive <指紋>` | 還在,但舊版根本不跑整專案命令,放行紀錄成了孤兒 |
| 新增告警閘,`budget`(擋) | `blocked` | 調 `lint_new.budget_sec`、`LUMOS_SKIP_LINT_NEW=1`、閘模式降 warn | 都在,與版本無關 |
| 新增告警閘,`env` | 自動放行並記帳 | 不需要出口 | 舊版退成 `not-checked`(提醒、放行) |
| 涵蓋核對,`uncovered` | `not-checked`(放行) | 不需要出口 | 舊版沒有這個欄位 |
| 共用解析略過已抑制的告警 | 少報 | 沒有開關 | 只能還原整個提交(見 F3) |
| 測試路徑樣式(`_PITFALL_DIFF_TEST_PAT`)與 `_nodehome_in_stack_test_dir` | 檔案被略過、免家 | `lint_new.include_test_paths: ["cs"]`、`node_home.ignore` | 在,但管不到全部消費者(見 F4) |
| 併發樣式 `threading.` | 少一題 | 無 | 還原即可,無害 |
| `lint-check --smoke` | 不跑整專案命令 | 用 `lint-new --diff` 驗 | 舊版會報「跑不動」 |

waiver 與治理帳的相容性已查:本 spec 沒有新增 waiver 欄位,也沒有新增帳的種類。指紋由規則代號、檔名、程式片段決定,新舊版算法相同,所以放行紀錄與帳在退版後讀得懂。`uncovered` 只存在於判定結果的 dict 裡,不寫進任何持久檔。已讀,此項無 finding。

## Findings

### F1 回退節「舊版推送前閘不跑它」只對了一半,退版後 `doctor --ci` 會擋住每次推送
severity: major
blocking: 是。照〈回退〉與〈相容〉字面實作,退版或版本不齊的專案會被整個擋住,而 spec 宣稱「回到這一層之前的狀態」。

- spec 段落:〈回退〉與實務隱患〈相容〉。
引句:「會被舊版判成格式問題(缺 `{LINT_SARIF_OUT}`),推送前閘不跑它,回到這一層之前的狀態」
- 新增告警閘確實不呼叫 `_lintcheck_validate`。file: `scripts/lumos:44636`、`scripts/lumos:623`(誤植則以 grep 為準)。實際查到的呼叫點只有兩處:`lint-check` 與 doctor Check F(`scripts/lumos:4193`)。
- 但 `scripts/hooks/pre-push:458-477` 在推送前同步跑 `doctor --ci`,CI 也在 `.github/workflows/ci.yml:306-307` 跑同一條。
- doctor Check F 對「宣告問題」的處理是 `warn(_fl, ...)`,`_fl` 非空,`issues` 會加上條數。file: `scripts/lumos:4220-4224`,`warn` 的計數在 `scripts/lumos:2111-2133`。`issues` 不為 0 時,`strict` 為真就回傳 1(`scripts/lumos:4321-4325`)。
- `scripts/lumos:4174` 的註解也寫明「doctor --ci 是推送前的硬擋」。
- 具體後果:消費專案的 `.lumos/lint.json` 已改成 C# 範本命令(不含 `{LINT_SARIF_OUT}`)之後,只要工具退版、或本機新版而 CI 與內附工具是舊版,舊版 `doctor --ci` 就回 1,本機推送與 CI 同時被擋。出口只剩手改 `lint.json`,或 `--no-verify`(全域規則不准)。
- 〈回退〉的步驟沒有這一步:退版前先把消費專案的宣告改回去,或明講退版期間消費專案要同步回改。〈不做〉裡「要更新工具並把宣告改成 C# 範本命令,這道閘才會在那裡生效」的順序沒有機械守衛,先改宣告、後更新工具就會踩到。

### F2 新舊版混用:新閘會擋、舊閘靜默放行,兩個方向都沒有訊號
severity: major
blocking: 是。spec 沒有寫版本不齊時的行為,實作者不知道要不要在宣告上加版本標記,也不知道本機與 CI 判定分歧時使用者看到什麼。

- 本機新版、CI 或內附工具舊版:舊版 `_lint_new_run_cmds` 對沒有檔案佔位的命令走降級,記進 `report_only`(`scripts/lumos:47306-47309`)。`_lint_new_classify` 在全是 `report_only` 時判 `not-checked`(`scripts/lumos:47053-47058`)。`_codeloop_lint_new_step` 只在 `blocked` 時擋(`scripts/lumos:86892`),所以只多一行「提醒」就放行。作者在本機用新版驗過 `lint-new --diff`,以為這道閘在保護專案,CI 其實一條都沒跑。
- 本機舊版、CI 新版:本機推送放行,CI 才擋,而這時提交已經在遠端。
- spec 的 S1、S2、S3 與預期值表沒有任何「舊版遇到新佔位」的案例,只有〈相容〉一句話,還被 F1 證偽。

### F3 共用解析的「略過已抑制」沒有開關,與其他三項全域變更綁在同一個提交,回退只能整個還原
severity: major
blocking: 是。〈回退〉只講整專案命令,漏掉另外三項不需宣告就對所有消費專案生效的變更,而且它們的回退後果沒寫。

- spec 段落:〈範圍〉5、6 與〈實務隱患〉。
引句:「原本算進去的已抑制告警不再出現在風險掃描與新增告警裡——方向是少報,不會多擋」
- 〈範圍〉5(`_lint_sarif_claims` 略過已抑制)、〈範圍〉6 的測試路徑樣式、`_nodehome_in_stack_test_dir`、併發樣式,全都是工具更新當下就對所有消費專案生效。它們不像整專案命令要靠宣告 opt-in,也沒有設定鍵可關。
- 出了事(例如某個專案的 SARIF 把應報的結果標了 `suppressions`)唯一出口是還原整個提交,連帶拆掉整專案命令。
- 「少報」不等於不會多擋:同一次推送裡加一行 `#pragma warning disable`,新告警就從差集消失,既沒有放行紀錄也沒有帳。〈不做〉把「偵測新增抑制註記」推給第 3、4 層,所以第 1 層上線到第 3 層完成之間,這是一條無痕的繞過路徑。
- 還原的實作面:被還原的提交要動 `scripts/lumos`、`scripts/test_lumos.py`,以及 `governance/anchor-baseline.json`(`scripts/lumos:39682` 的 `_ANCHOR_BASELINE_REL`)。〈回退〉寫「還原時 baseline 一併還原」。但總路線第 1–5 層同一天無人值守做完,後面各層(例如〈不做〉提到的第 3、4 層)會改到同樣幾支檔與 `_lint_sarif_claims`。屆時單獨 `git revert` 第 1 層會衝突或讓後續層找不到被依賴的函式,每次還要重簽 `anchor approve`。〈回退〉沒有寫還原順序,也沒有寫衝突時怎麼辦。

### F4 守衛面:測試路徑多認一種,原本被檢查的 `.cs` 無通知地不再檢查,而逃生門只救新增告警閘
severity: major
blocking: 是。守衛面變窄卻沒有任何事件、提醒或帳,實作者會以為「設 `include_test_paths` 就能恢復」,實際只恢復一個消費者。

- spec 段落:〈範圍〉6 與實務隱患〈守衛面〉。
引句:要照樣檢查測試檔的專案設 `lint_new.include_test_paths: ["cs"]`
- `_PITFALL_DIFF_TEST_PAT` 共 15 處引用,見 `scripts/lumos:6739, 43145, 43157, 43315, 43729, 44013, 68195, 68769, 68880, 69529, 69539, 69546, 72418`。
- 只有新增告警閘那一處經 `_stack_changed_ok` 帶 `keep_test_ext`(`scripts/lumos:47246`)。風險分級的型樣掃描(`scripts/lumos:69499-69515`,`_stack_changed_ok` 不帶 `keep_test_ext`)、角色鏡頭(`scripts/lumos:43315`)、情境段(`scripts/lumos:43729`)、事故掃描(`scripts/lumos:72418`)都沒有 `include_test_paths` 的逃生門。
- 具體後果:`Foo.Tests/` 底下的 `.cs` 在這些路徑上永遠略過。設 `include_test_paths: ["cs"]` 只能把檔案帶回新增告警閘一處。
- `_nodehome_in_stack_test_dir` 放寬後,`X.Tests/` 底下的 `.cs` 免「每支檔有家」。這是提交前會擋的閘,同樣沒有通知。
- 退版後方向相反:原本免家、被略過的測試檔突然要家、要被掃。那是消費專案沒看過的新擋點,〈回退〉沒有警告。
- 補一條實作細節:`_PITFALL_DIFF_TEST_PAT` 帶全域 `re.I`(`scripts/lumos:44013`)。spec 要求「T 大寫」,新分支必須用 `(?-i:...)` 局部關閉大小寫,否則 S6 的反例 `Foo.tests/a.cs` 會中。這句沒有寫進〈範圍〉6。

### F5 退場條件與回頭查詢的資料量不到
severity: minor
blocking: 否。不影響閘本身的行為,但 RETIRE-IF 與兩條 REVISIT 照現狀無法執行。

- spec 段落:RETIRE-IF 與 REVISIT:2027-01-15。
引句:「治理帳裡 C# 專案的整專案命令連續兩個月都以環境不可用自動放行」
- 帳只在 `_codeloop_lint_new_step` 寫一筆 `fail-open`,內容是 `autopass_reason`,形如「N 條命令跑不出可解析的結果」(`scripts/lumos:47035-47037`),不含命令、副檔名、模式。
- 計數函式 `_lint_new_kind_counts` 只數六種,而且是按閘計,不是按命令或專案:`_LINT_NEW_COUNTED_KINDS = ("fail-open", "skipped", "skipped-env", "warned", "relax-deferred", "no-baseline")`(`scripts/lumos:47388`)。
- REVISIT 要的「乾淨、擋下、自動放行各幾次」,乾淨不在這六種裡。⚠ 擋下是否另由 `pp_record_block` 記帳,我只查了 pre-push 的 doctor 那一支,未逐一確認。
- 整專案命令的環境不可用與檔案命令的環境不可用在帳裡分不開,「連續兩個月」無從統計。

### F6 〈範圍〉2 沒說整專案命令跑成功後要不要記進 `out["ran"]`,可能誤判成「宣告都沒有檔案佔位」
severity: minor
blocking: 否。只影響混合宣告的專案,判定文字會錯,不會誤擋;仍需在實作時決定。

- `_lint_new_classify` 在 `not out["ran"] and out["report_only"]` 時判 `not-checked`,並寫理由「宣告的 N 條檢查命令都沒有檔案佔位……一條都沒跑」(`scripts/lumos:47053-47058`)。
- 若專案同時宣告一條沒佔位的舊命令(進 `report_only`)和一條跑成功的整專案命令,而新函式 `_lint_new_run_project` 沒把命令加進 `ran`,結果會是整道閘被判成「一條都沒跑」,與實際不符。這條件在〈範圍〉2 與條款 S2、S3 都沒有案例。

## 逐節
- 白話、為什麼、實測、用詞:已讀,無 finding。
- 範圍 1、4:見 F1 與 F2。
- 範圍 2、3:見 F6;時間預算與 `budget` 的出口(調 `budget_sec`、`LUMOS_SKIP_LINT_NEW`)已確認存在且與版本無關。
- 範圍 5、6:見 F3、F4。
- 範圍 7(文件同步):已讀,無 finding。
- 實務隱患:守衛面的回答不足(見 F4);併發、資源、錯誤處理已讀,無 finding。
- 回退:見 F1、F3。
- 驗收條款與預期值表:沒有任何退版、舊版遇新宣告、版本分歧的案例(見 F1、F2)。

最嚴重 severity 是 major,blocking 共 4 條(F1、F2、F3、F4)。
