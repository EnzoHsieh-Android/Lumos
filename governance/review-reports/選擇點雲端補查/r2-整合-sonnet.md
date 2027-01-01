severity: major

### F1 總表那一列不分專案都要求補查,沒宣告平台的專案會被說成缺一步
severity: major
blocking: 是
引句:「檢查總表的雲端步驟清單加一列「選擇點補查」。」
file: `scripts/new_project.py:497`

- **證據**:`_ci_state` 用 `want = {**_CI_STEPS, ...}`,對每個有流程檔的專案一律要求表上的步驟,不看平台宣告。我只在記憶體裡照稿子加一列後實跑 `_ci_state`(`stacks=[]`、沒宣告任何平台、流程檔含原本五步):
  - 加之前:`('never', '有 ci.yml;現有紀錄裡還沒有雲端結果…')`
  - 加之後:`('inactive', '有 ci.yml,但裡面沒有:選擇點補查')`
- **會怎樣**:Python、Node 之類的既有專案,「雲端檢查」那一列會從有接變成沒開。稿子 S11 又規定沒宣告平台時健檢不印步驟,所以使用者看到缺,卻沒有地方告訴他怎麼補。照範本硬補的話,還得先 `lumos update` 取得 `source`,換來一個永遠「不適用」的步驟。S10「缺這一步時應列出來」沒有條件,跟 S11 對不上。
- **最小修法**:這一項不要放進共用的 `_CI_STEPS`。在 `_ci_state` 裡,只有專案宣告了 Kotlin、C#、Swift 平台時才加進 `want`,跟健檢提示用同一個判斷。注意不能用 `cx.stacks`,它不含 Swift。S10 補上這個條件,加一題「沒宣告平台的專案不列」。

### F2 健檢要印「跟範本相同」的一步,但消費專案的主程式拿不到範本
severity: minor
blocking: 否
引句:「健檢印同一份內容給既有專案:條件是有流程檔、宣告了平台、沒有這一步。」
file: `scripts/lumos:90491`

- **證據**:實跑 `_VENDORED_ALL`(40 支),沒有任何 `configs/` 下的檔,也沒有 `new_project`。現成的同類提示(`_REVIEW_CI_STEP`、`_DRIFT_CI_STEP`)都是寫在 `scripts/lumos` 裡的字串。
- **會怎樣**:只有兩條做法。一是讀 `_kt_toolchain_root()` 底下的 `tail.yml`,沒裝工具庫的機器(例如雲端的 `doctor --ci`)就印不出來。二是在主程式抄一份,跟 `tail.yml` 分岔。[[Systems/專案檢查總表]] 的摘要正好記了「放檔與印表各寫一份清單會分岔」。
- **最小修法**:寫明用主程式裡的字串常數,另加一題逐字比對它和 `tail.yml` 那一段。

### F3 新指令與版本檔要登記的地方,稿子漏了幾處
severity: minor
blocking: 否
引句:「跟著改的說明:兩份 README、安裝維運與代碼審兩支子檔、C# 與 Swift 的選擇點說明」

以下各處照稿子做完都會漏。多數有現成測試會翻紅,所以列為 minor(只讀程式,沒實跑這幾支):

| 要改的檔 | 原因(grep 到的位置) |
|---|---|
| `ARCHITECTURE.md`(108、112、142 行寫「119 個頂層命令」與指令清單) | `test_082_room_mig.py:867`、`test_125_secret_scan.py:27`、`test_132_test_tools.py:1319` 拿它跟 `--help` 的總數比 |
| `skills/lumos-project-notes/reference.md:121`(總數與子命令全覽) | 同上三支的下一行 |
| `scripts/lumos:123347` 的 `EVIDENCE_FREE` | `t_evsp_registry_guard`(`test_evidence_sparse.py`)要求每支子指令都登記。沒登記時,瘦身的工作樹裡跑 `choice-ci` 會直接擋下(`scripts/lumos:123569`) |
| `scripts/lumos` 的 `HELP_WHEN` | 每支頂層指令要有一句「什麼時候用」 |
| `.github/actions/test-tools/action.yml:17` | 版本 `ast-grep-cli==0.51.1` 寫死在這裡,檔頭寫「升版只改這裡」。稿子只說「Lumos 自己線上裝工具也讀它」,沒點名這支檔和那句註解 |
| `skills/lumos-project-notes/commands/INDEX.md` | 同類指令的登記處(`test_082` 對它自己的指令有查) |

### F4 Lumos 自己的流程「只加一行指令」,加在現有步驟裡會撞指紋守衛
severity: minor
blocking: 否
引句:「Lumos 自己的後盾工作只加一行指令,參數用同一份算好的範圍。」
file: `scripts/lumos_tests/test_056_drift_code.py:1299`

- **證據**:`_DR_CI_GATE_STEP_FP` 對「code-loop gate」等步驟的 `run`、`env`、`if` 做指紋,要求逐字相同。最自然的「加一行」就是加進那一步。
- **會怎樣**:`t_ci_yml_matrix_and_gates_shape` 翻紅。
- **最小修法**:寫明另開一個步驟,帶和「審查留痕」那步一樣的範圍變數與條件。如果要併進既有步驟,就列出指紋要一起改。

### F5 改略過訊息會推翻前一份計劃的條款與釘字面的測試,稿子沒點到
severity: minor
blocking: 否
引句:「本機略過的訊息現在只能照實說「雲端這道還沒接上」。」
file: `scripts/lumos_tests/test_choice_checked.py:675`

- **證據**:
  - `test_choice_checked.py:675` 與 `:687` 逐字斷言「雲端這道還沒接上」,其中 687 行查的是常數 `_CHOICE_SKIP_HOW`。
  - 這支測試 `t_choice_single_skip` 綁在 [[Projects/選擇點沒查成就不放行_計劃]] 的 S15(243 行),預期值表 275 行也寫著同一句。
  - 同一份計劃 182 行有一條 `REVISIT:[when-status:Projects/選擇點雲端補查_計劃=doing|done]`,本稿已是 doing。
  - `_CHOICE_SKIP_HOW` 是固定字串(`scripts/lumos:112575`),`:20456` 與 `:118796` 一帶各印一次。S12 要依接線與否換說法,這兩處都要能拿到專案根。
- **會怎樣**:測試翻紅;前一份計劃的條款停在舊說法;回頭條件沒人收掉。
- **最小修法**:〈接線〉的「跟著改」清單加上這支測試、前一份計劃的 S15 與預期值列、182 行的 REVISIT,以及兩個印出點。

### F6 第一次更新不會寫出來源提交,照提示做一次仍然紅
severity: minor
blocking: 否
引句:「`lumos init` 與 `lumos update` 在 `.lumos/vendored.json` 多記一格 `source`:工具庫當時的提交編號。」
file: `scripts/lumos:47322`

- **證據**(只讀程式):`_vendor_toolchain` 先拉工具庫(47281 行一帶)、複製新檔,最後呼叫記憶體裡已載入的 `_vendored_manifest_write`。用專案內附的舊版 `scripts/lumos` 跑 update,或全域 `lumos` 在拉之前是舊版時,寫出來的紀錄沒有 `source`。
- **會怎樣**:雲端停在「先 `lumos update`」,使用者剛跑過。再跑一次才會好,不會卡死。同類情況在 `scripts/lumos` 的 `_evidence_gate_no_module` 訊息裡已寫「從舊版更新上來要跑兩次」。
- **最小修法**:停下的訊息與文件寫明「從舊版升上來要跑兩次,確認 `vendored.json` 裡有 `source`」。

## 看過沒問題的

- **只取 `configs` 與 `skills` 夠用**:我把這兩夾 `git archive` 到臨時目錄,旁邊放一個只有 `scripts/lumos` 的假專案,設 `LUMOS_HOME` 實跑。Kotlin、C#、Swift 三張表都讀得到,規則包設定也都在。
- **舊版讀者不受影響**:`_vendored_state` 與 `_toolkit_problems` 只讀 `files`,多一格 `source` 沒有影響。
- **解除安裝**:`vendored.json` 整支刪掉(`scripts/lumos:46569`),不用改。
- **漂移與工具檔完整**:`_sd_tool_files` 本來就把 `vendored.json` 當工具自己的檔;`update --dry-run` 那句「寫 .lumos/vendored.json」照舊成立。
- **寫入端**:只有 `_vendor_toolchain` 一處呼叫;`test_139_finding_rules.py`、`test_023_extract_span.py` 只看 `files`。寫入函式要多收工具庫路徑的話,給成選填就不影響它們。
- **代碼審沒接的提醒**:`_codeloop_ci_doctor_lines` 比對的是 `code-loop check … --diff`,獨立指令 `choice-ci` 不會讓它消失。
- **掛鉤名單與合併指令**:`EVIDENCE_PUSH_HOOK` 只收推送掛鉤叫的指令,`choice-ci` 不用進;`merge_pr.py` 支援 gates 步驟用到的那幾個 GitHub 變數。
- **範本既有測試**:`t_newproj_ci_order` 要求尾段每步都有 `if: always()`,新步驟照做即可。版本比對那支不受影響,因為版本號不寫在範本裡。
- **[[Systems/規格閘]]**(附帶節點,0 條合約):稿子已把它列進 `lands_in` 與要改的說明,不影響既有合約。
- **[[Systems/專案檢查總表]]**(附帶節點,0 條合約):「不說已生效」那條 WHY 不受影響;登記表單一來源那條見 F1、F2。

沒跑任何測試;repo 裡沒有改任何檔(`git status` 只有原本就在的三個未追蹤項)。臨時目錄 `/private/tmp/lumos-seat-work/選擇點雲端補查/r2-整合` 照派工留著,由編排者收。
