severity: major

## 四問

**1. 分層與依賴方向:大致對齊,有一處計劃沒寫死。**
- 證據包指令讀的是既有工具的結果:新增告警閘、風險分級、圖譜鏡頭、選擇點和安全證據閘的 SARIF 讀法。這跟 `scripts/lumos:81101` 派工鏡頭用子程序呼叫 `impact --json` 是同一方向,沒看到跨層直呼。
- 派工掛鉤目前一律呼叫 lumos 腳本,不自己讀 lumos 的私有快取。計劃 S5 說「掛鉤只讀存檔」,沒說是掛鉤自己開 `~/.cache/lumos/…` 的檔,還是呼叫 lumos 加旗標讓 lumos 去讀。若是前者,掛鉤就直讀 lumos 的私有快取,跨層(見 F5)。

**2. 命名與錯誤處理:大體沿用,有三處不一致。**
- 閘門值:既有同族閘 `lint_new.gate` 和 `secret_scan.gate` 用 block/warn/off。計劃的 `evidence_pack.gate` 和 `review_basis.gate` 用 on/warn/off。on/warn/off 在別處也有(`scripts/lumos:13222` 的 `note_lint`、`:53980` 的 `node_home`),所以既有本身不一致(F4)。
- 新帳欄和閘名:`依據:`、`誤報:`、`複核:`、證據包事件的帳欄與閘名,計劃都沒命名。既有登記點有 `_KNOWN_GATES`(`:18745`)、`_GOV_FIELD_TYPES`(`:19656`)和 canary 到治理帳的轉換器(`:19867`)。這個轉換器現在不帶 `tokens`,S13 要它帶,計劃沒提(F4)。
- 逐條發現怎麼進帳:既有慣例是用旗標 `--finding-source id=<報告>#<序號>` 帶 id 和序號,讀報告時圍欄內的行不算(F3)。

**3. 第二種做法:有兩處(F1、F2)。**
- 宣告命令、執行它、讀 SARIF、記環境類這一整套,既有的新增告警閘已經有。
- 重現不到的原報 major 怎麼處置,既有的 `--refuted-set` 已經有。

**4. 落點:不合理(F6)。**
- `Systems/pitfalls-code-loop` 已有 373 行、20 行 KEY,沒寫負責範圍,不該再塞。
- `Systems/派工鏡頭` 的負責範圍是「附在派工詞尾端的參考資料」,只適合注入這一半。

## 發現

**F1 資安掃描命令另開宣告與執行路徑**
severity: major
blocking: 是
佐證行 file: `scripts/lumos:47718`(對照另見 `scripts/lumos:45407`、`scripts/lumos:48057`)
引句:「lumos 只跑宣告的命令、讀它的 SARIF 位置與規則代號」
- 計劃新增 `evidence_pack.security_scan.cmd`,由證據包自己執行並讀 SARIF。這跟既有做法重複:
  - 命令宣告在 `.lumos/lint.json`(`:45407` 讀取),整專案命令宣告在 `lint-project.json`(`:38748`)。
  - `_lint_new_verdict` 負責執行,`_lint_sarif_claims`(`:47718`)負責解析 SARIF。
  - 沒裝、逾時、解析不了都記成環境類(`:48057`、`:48134`),也就是計劃 S3 要的「沒檢查」。
- 計劃自己已把「新增告警閘的 SARIF 結果」列為證據來源,又另開一套宣告和執行。
- 計劃說安全證據閘「只讀報告、不跑命令」,這句沒錯,但它漏看了新增告警閘本來就會跑命令。
- 對齊做法:Semgrep 基準線命令宣告進 `lint-project.json`,證據包讀新增告警閘的判定。若覺得 message 要排除,就在讀取端過濾,不要另寫一套執行器。
- 判斷有保留:`.lumos/config.json` 裡本來就有 `test.run_cmd` 這種命令欄位。我判成第二種做法,依據是「執行、解析、環境類分類」整套重複,不是命令放在哪個檔。

**F2 重現不到的原報 major 多出第二條處置路**
severity: major
blocking: 是
佐證行 file: `scripts/lumos:21128`(對照另見 `scripts/lumos:21153`、`scripts/lumos:41626`)
引句:「重現不到才依 d1 降成建議。minor 沒依據照 d1 直接降」
- S17 和 d5 規定:重現表寫 MISS 的原報 major 「當 minor 判、附理由放行可過」。
- 既有機制 `--refuted-set` 已經處理「編排者機械重現不到」:
  - 載體必帶這份清單,id 要對上 intake 重現表的 HIT/MISS 列(`:21128-21164`)。
  - 這類發現不在 findings-set、不用折也不用放行(`:19337`)。
- 「代碼審minor解綁」(`:41626`)也規定放行只准指回原報 minor,原報 major 只能折。
- 計劃讓同一種情況(重現不到)有兩個去處:被 refuted 排除,或被降成 minor 後放行。它還重開了 minor解綁否決過的「降級放行原報 major」。
- 對齊做法:沒依據的 major 重現得出照 major 折,重現不到就走既有的 `--refuted-set`,不另設降級路。

**F3 依據、誤報的逐條歸屬沒接既有的逐條機制**
severity: minor
blocking: 否
佐證行 file: `scripts/lumos:20109`(對照另見 `scripts/lumos:41477`、`scripts/lumos:93637`)
引句:「席報告每條發現多一欄依據,四選一」
- 計劃寫「記帳時 lumos 從報告讀出」,沒說每行 `依據:` 怎麼對應到發現 id。既有做法是 `--finding-source id=<報告>#<序號>`,序號由 `report-normalize --items` 列出,讀報告走 `_report_reader`(帶 sha 驗證)。
- `repro:` 的輸出放在圍欄內,但既有的報告解析 `_visible_lines(keep_fenced=False)` 會把圍欄內的行當不存在(`:20109` 註解)。S9 的「附輸出圍欄」得另外讀圍欄,跟既有口徑要對一下。
- ⚠ 這點既有也有兩種口徑(嚴重度從報告讀、來源靠旗標),交編排者裁要走哪一種。

**F4 設定開關值與新帳欄的登記沒對齊**
severity: minor
blocking: 否
佐證行 file: `scripts/lumos:47888`(對照另見 `scripts/lumos:13222`、`scripts/lumos:19656`)
引句:「證據包與依據判讀各有一個開關(`.lumos/config.json` 的 `evidence_pack.gate`、`review_basis.gate`,值 on/warn/off)」
- 同類的 `lint_new`、`secret_scan`、`security_evidence` 用 block/warn/off,`note_lint`、`node_home` 用 on/warn/off。
- 這兩個開關決定「擋不擋」,比較像前一族。⚠ 既有兩族並存,交編排者裁。
- 既有設定讀法會附警告、單欄壞掉用預設(`_lint_new_config` `:48220`)。還有一條:會被執行的宣告,規則類的設定讀分叉點那一版,不讀被審的那一版(`_trusted_decl_ref` `:78235`)。計劃沒說證據包的命令宣告讀哪一版。
- 新閘名、新帳欄、`tokens` 進治理帳的登記,計劃都沒列出。

**F5 證據包的附加位置、快取、掛鉤讀法與既有的附加段做法不同**
severity: minor
blocking: 否
佐證行 file: `scripts/lumos:78190`(對照另見 `scripts/lumos:76669`、`scripts/lumos:76686`)
引句:「證據包存在自己的快取,鍵只含 repo、base、head 與證據包格式版本」
- 既有的附加段(角色卡、目標架構)做法:
  - 派工詞有標記行才傳旗標,由 lumos 算。
  - 用 `_lens_emit_with_extra`(`:78190`)接在圖譜文字之後,各有自己的 JSON 欄位。
- 計劃要證據包排最前、不靠標記、由掛鉤自動附。排最前會讓既有的從尾端截斷(`_lens_text_cap` `:77403`)先吃掉圖譜段。計劃用「證據包先截一半」來補,這是另一種截法。
- 快取要用既有的 `_home_cache_read` / `_home_cache_write`(支援子目錄、`:76669` 和 `:76686`),不要自己寫一套。TTL 傳一個很大的值,不要為了「不過期」另寫。
- ⚠ 計劃沒寫死,是對齊還是另寫,交編排者在實作前要求寫明。

**F6 落點:證據包產生和記帳判讀不該塞進這兩篇**
severity: minor
blocking: 否
佐證行 file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:192`(對照另見 `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md:3`、`docs/lumos-toolchain-knowledge/Projects/代碼審minor解綁_計劃.md:10`)
引句:「處置閘只加三處:d1 與 d5 的降級判法(S7、S17)、資安來源判誤報要第二席複核(S11)」
- `pitfalls-code-loop`:373 行、20 行 KEY、沒寫負責範圍、掛 0 份計劃。計劃要往裡塞的記帳欄位、處置閘判法和 gov 統計都不是它的事。
- 先例:同樣改記帳旗標和處置閘的「代碼審minor解綁_計劃」,`lands_in` 是 `design-loop`、`convergence-evidence-gate`、`loop-convergence-recording`。
- `派工鏡頭`:負責「附在派工詞尾端的參考資料」。注入、截斷、消毒(S4-S6、S19)可以寫進去。證據包的產生、編號和來源狀態(S1-S3、S14-S16)不是它的範圍。
- 建議:另開一篇(例如 `Systems/證據包`)管產生、編號、快取和來源狀態;`派工鏡頭` 只寫注入;依據判讀、處置閘和 gov 統計寫進 `loop-convergence-recording` 與 `convergence-evidence-gate`;`pitfalls-code-loop` 不要放。

不對齊共 6 條,其中 major 2 條
