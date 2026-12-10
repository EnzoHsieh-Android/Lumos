---

## 要人裁(每項附建議)

1. **假合格要不要抽成獨立計劃。** 建議:抽,理由與代價見影響面第五節。
2. **範圍 5 的登記範例要不要等獨立計劃落地才上。** 建議:先上,但帶明文限制與人工核對。不上的話沒人會登記,也就沒人會發現版本要抄全字串這類坑;上了至少情境 1–7、9 有測試釘住。若你認為「已知會假合格的範例不該發」,就把範圍 5 整條延後,其他範圍不受影響。
3. **範圍 6(改新增告警閘)留在這份,還是拆到第 1 層的後續計劃。** 建議:留在這份,但實作前先補原型(四條分支各跑一次,加兩種沒測的報告長相)。它是「機制 1 真的會擋」這句話成立的前提。拆出去的好處是這份變回純文件加規則包,可以走輕量審。
4. **規則變弱時擋還是只提醒。** 建議:擋、可放行。同一份工具對 `#pragma` 是只提醒,兩者不一致要有說法:`#pragma` 只關一行、差異裡看得到;NoWarn 關整個專案、容易被當成雜務改動帶過。
5. **範圍 6 跟「不防 AI 刻意偽造」的威脅模型怎麼擺。** 建議:當成防不小心(為了讓建置安靜順手關掉),不加任何防偽,放行照既有機制留帳即可。
6. **「關簽章驗證」要不要補自寫規則。** 建議:把 `RequireSignedTokens`、`ValidateIssuerSigningKey` 加進 `auth-config-flag-false` 的樣式,仍放停放級、補壞例。這會動到 S2 的命中數,要重跑;在重跑之前,這份先照「沒檢查」寫。
7. **範圍 6 的連帶觸發表寫死在程式裡,還是開放給 `lint-project.json` 宣告。** 建議:先寫死 `cs` 一列。開放宣告要改檔案格式與驗證,等有第二個棧用整專案命令再說。
8. **圖譜沒查的三件事誰補**:舊否決與決策紀錄、管整專案命令那幾支函式的節點、`Systems/資安威脅類別表` 對 C# 要不要補列。建議:進設計審前由能在工具鏈目錄跑指令的會談補查一次。

---

## 短報告

**相對原草稿改了什麼(對應工作二十七報告的發現)**

| 改動 | 對應 |
|---|---|
| 範本從一支檢查變四支,加三個使用前提 | 〈草稿不成立〉1、7、8、9;範本實跑表 |
| 原 S8 輸入改成關有效期驗證;「關簽章驗證」進〈沒檢查的〉並釘住「沒告警」 | 〈草稿不成立〉2;b03 四行對照 |
| 登記版本寫 `driver.version` 全字串;套件名過不了 | 〈草稿不成立〉3;情境 1–4 |
| 涵蓋證明的條件、假合格的明文限制與人工核對 | 〈草稿不成立〉4;情境 8、9 |
| 首次開分析器兩種情況與分提交 | 〈草稿不成立〉5;b09、b10 |
| 「真正會擋」改口;漏報段補五項;新增範圍 6 | 〈草稿不成立〉6;b07、b08;「要改 lumos」第 4、5 項 |
| 〈範圍〉重寫,「程式不改」拿掉 | 「要改 lumos」七項:4、5 進範圍 6;3、6、7 進範圍 1 與 5(文件);1、2 與 6 的基準選項進〈不做〉 |
| 條款 10 條變 19 條,預期值表逐列引 `w27/out/` | 格式要求 |
| 原「拿不準」的「dotnet-sarif 沒進主線」刪掉 | 讀主線複本確認已在 |

**讀碼核對**

- 確認存在且行為如報告所述:`_secev_judge_sarif`、`_secev_sarif_calibration`、`_secev_cov_sarif`、`_SECEV_COVERAGE_READERS`、`_secev_sarif_run`、`_lint_new_project_targets`、`_DOTNET_SARIF_TARGETS`。
- 函式存在但位置或成因對不上:
  - `_lint_project_settle` 不是比兩版的地方(是 `_lint_new_project_merge` 與 `_lint_new_diff_claims`);規則清單在更早的 `_lint_project_run_one` 就丟了。
  - `_lint_project_keep` 只是過濾器,存量被算新增的成因是改動前那版沒開分析器。
- 報告內容對不上的兩處:
  - 報告建議「宣告規則不在 `driver.rules` 就判不合格」。實跑顯示完全沒開分析器的報告也列著 CA5404(標成沒啟用),這個判法對 Roslyn 的內建規則無效。
  - 報告說關簽章驗證可留給 `auth-config-flag-false`。那條規則的樣式只認三個別的旗標。
- 只確認一半:位置雜湊用到絕對路徑是讀碼確認,換機器對不上沒實跑。

**影響面一節的依據分類**

- 實跑:semgrep 形狀與通用形狀共八個情境的重現(手寫 SARIF、假上下文);Roslyn 五份真報告的規則清單與覆寫比對。
- 讀碼:洞的形狀、不分棧、「目前碰不到」的推論、k6 有正向檢查、檔案命令取現在版設定、技能文件沒有各棧登記範例。
- 查文件(都經抓取工具摘要,沒逐行對原檔):CodeQL 官方頁;Semgrep、ESLint 格式器、Bandit、SpotBugs、Trivy、detekt、gitleaks 的原始碼。
- 不知道:Semgrep 的規則表是不是全部跑過的規則;CodeQL 查詢包的規則放哪;detekt 含不含沒啟用的規則與 1.23 系列;OSV-Scanner、ZAP、Checkov、hadolint;JUnit 與收據判定有沒有類似缺口;有沒有消費專案已登記掃描類證據。

**REVISIT 行自查**:草稿內共 7 行,7 行都頂格在行首(集中在〈不做〉末尾)。其餘地方只在句中提到這個詞,沒有另起行。

**留下的暫存檔**(都在 `/private/tmp/claude-501/s/634972713162/scratchpad/w30/work/`)

- `/private/tmp/claude-501/s/634972713162/scratchpad/w30/work/repro_semgrep_shape.py` 與 `/private/tmp/claude-501/s/634972713162/scratchpad/w30/work/repro_semgrep_shape.out`:非 C# 重現。
- `/private/tmp/claude-501/s/634972713162/scratchpad/w30/work/sarif_diff.py` 與 `/private/tmp/claude-501/s/634972713162/scratchpad/w30/work/sarif_diff.out`:四份報告的規則清單與覆寫對照。
- `/private/tmp/claude-501/s/634972713162/scratchpad/w30/work/rule_effective_diff.py` 與 `/private/tmp/claude-501/s/634972713162/scratchpad/w30/work/rule_effective_diff.out`:規則生效集試算。
- `/private/tmp/claude-501/s/634972713162/scratchpad/w30/work/sarif-nowarn/`:NoWarn 分支的真報告、涵蓋清單、注入檔、建置錯誤紀錄。

已刪(字面絕對路徑,刪前 `lsof +D` 為 0):secrepo 的 NoWarn 分支複本 `w30/work/secrepo-nowarn` 與 dotnet 暫存 `w30/work/t`。主線複本與工作二十七的 secrepo 的 `git status` 都乾淨,沒有留下 `__pycache__`。沒有在 `/Users/enzo/harness` 或 `/Users/enzo/backend` 底下跑任何指令,沒跑任何 `test_lumos.py`。
