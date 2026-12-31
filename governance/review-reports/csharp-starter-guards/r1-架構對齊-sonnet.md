severity: major

依據是讀碼對照,沒有實跑任何指令,也沒建臨時目錄,所以沒有東西要刪。

## 第一問:分層與依賴方向

大致一致:

- `vuln-scan` 走「獨立指令、掛鉤直接叫、設定三版取最嚴、隔離工作樹」,跟 secret-scan、contract-diff 同一個形狀。`_ss_settings` 本來就收 `key`/`name`,重用合理(file: `scripts/lumos:73826`)。
- 守門測試與必中的壞程式掛在 `dotnet-sarif` 轉接,再交給新增告警閘,方向沒有反。
- 守門測試自己讀放行檔,等於在 lumos 之外多一個放行檔讀者;既有寫法是一律交給 `_lint_waivers_parse` 解(file: `scripts/lumos:61946`)。⚠ 雲端那一步直接跑 `dotnet test`,不經 lumos,我查範本後認為理由成立,不列。

## 第二問:命名與錯誤處理

### 整次沒查到時回 0,跟兩道鄰居閘的「沒檢查」離開碼不同
severity: major
blocking: 是 — 引入另一條「沒檢查」通道,推送彙總與總表會把沒查讀成通過

引句:「沒有漏洞而有沒查到的 → 本機 0 並明講、帳上寫幾項沒查到;帶 `--ci` → 1。」

- 鄰居在沒裝工具這類整次沒查時回 3,記 `skipped` 進本機帳(file: `scripts/lumos:75265`、`scripts/lumos:76152`)。
- 掛鉤把非 0、非 1 對映成「沒檢查、放行」,把 0 記成 `passed`(file: `scripts/hooks/pre-push:981`、`scripts/hooks/pre-push:1003`)。
- 設計要求掛鉤「寫法照抄」,但沒有 dotnet、逾時、樣本沒中時回 0,就會記成通過。
- 回 3 一樣滿足「本機放行並講沒查到」,設計沒寫為什麼不用。
- 部分專案沒查到時回 0 加 `undecided` 可以保留;整次沒查到應回 3。

### `--probe-skip` 是另一種放行
severity: major
blocking: 是 — 引入第二種豁免做法,沒有理由、到期或帳

引句:「專案真的不要某一處時,寫 `--probe-skip <名字>`,每次都印出來。」

- 既有放行走 `lint-waive`:理由至少 10 個字、問是不是人放的、記治理帳、AI 放的要人看過(file: `scripts/lumos:58377`、`scripts/lumos:58240`)。
- 既有開關走 `.lumos/config.json`,三版取最嚴。
- 這個旗標寫在 `lint-project.json` 的指令字串裡,分支上加一個字就把某條探針關掉。
- 設計沒說明為什麼 `lint-waive` 或設定段不夠用。

### `vuln:`、`guard:` 兩類新指紋沒講怎麼併進放行分類
severity: minor
blocking: 否 — 結構沿用同一支放行檔,缺的是既有分類慣例

引句:「舊版工具讀到新前綴會當成一般告警放行,只影響計數。」

- 每加一類前綴,鄰居都同步做四件事:`_lint_waivers_split` 分一份、確認提示文字、治理事件帶 `scope`、決定 `--ack --all` 含不含(file: `scripts/lumos:58277`、`scripts/lumos:58240`)。
- 設計只講舊版工具,新版照現文實作會把漏洞放行算進「新增告警」,一句 `--ack --all` 就整批標成看過。漏洞放行比照秘密與介面契約逐筆確認較一致。

### 「guard」撞到既有名稱
severity: minor
blocking: 否 — 只是命名

引句:「`lumos dotnet-sarif` 加旗標 `--guard-tests`,建置成功後只跑這幾支。」

新增告警閘裡的 `guard` 已經指測試防竄改比對,例如 `_lint_new_guard` 和 `undone` 的 `kind == "guard"`(file: `scripts/lumos:62197` 一帶)。另外還有 `guard kill`。`guard:` 指紋和 `api-guard` 容易被讀成同一件事。

### 探針沒中要歸哪一類「沒檢查」沒寫
severity: minor
blocking: 否 — 結構對,分類缺一格

引句:「新增告警閘讀到現在那一版的說明,就把這次改到的檔都列成沒檢查到、附上原因」

既有分兩類:沒能檢查(`_LINT_WT_FAILED`)與照設計不查(`_LINT_WT_DELIBERATE`)。`uncovered` 沒帶 `build_failed` 會落到後者(file: `scripts/lumos:62107`)。探針沒中應明寫歸前者。

### 漏洞閘的時間上限寫死,跟借來的設定讀法不合
severity: minor
blocking: 否 — 設定鍵行為不一致

引句:「**沒查到**的情況:沒有 dotnet;還原逾時(120 秒);樣本套件沒被報出來;」

`_ss_cfg_parse` 會讀並驗 `<段>.budget_sec`(file: `scripts/lumos:73782`)。照設計寫法,專案寫了這個鍵會通過驗證,卻沒有作用。要嘛讀它、用 120 當預設,要嘛寫明不支援。

放行的到期判法(UTC、當日有效)跟資安例外一致(file: `scripts/lumos:9848`),沒有問題。

## 第三問:第二種做法

除了上面兩條 major,還有一條:

### 集中管理套件版本改用覆寫版本,跟既有配方的寫法不同
severity: major
blocking: 是 — 同一件事出現第二種做法,工具寫的跟手冊教的對不上

引句:「範本的套件參照改成不帶版本,再依專案有沒有集中管理,補版本或補覆寫版本。」

- 配方已經定了集中管理的寫法:四個套件改寫進 `Directory.Packages.props`,用 `GlobalPackageReference` 帶版本(file: `skills/csharp-idioms/analyzer-recipe.md:24`,第 41–44 行)。該寫法實跑驗過(第 12 行)。
- 設計改成在 `Directory.Build.props` 補覆寫版本,沒提這份配方,也沒說它為什麼不夠用。
- 配方另外要人「整支照抄」範本檔(第 20 行之後)。範本改成不帶版本後,手抄的人會拿到沒有版本的套件參照。
- 範圍第 8 項只列了改 Sonar 措辭,沒列改這段。
- `new_project.py` 現在只有「整支新檔」與「併進 JSON」兩種寫法(file: `scripts/new_project.py:60`),這裡還多了一種「依專案狀態改寫範本」。

必中的壞程式本身沿用配方〈接完自己驗一次〉的探針概念,一致。

## 第四問:落點

- `Systems/專案檢查總表`:合適。它管 `new_project.py`,起始檔與總表兩列寫這裡。
- `Systems/套件漏洞閘`(新開):合適。secret-scan、contract-diff 都是一道閘一篇。
- `Systems/linter精選目錄`:合適,改 Sonar 結論。
- `Systems/csharp規則包`:禁用清單、型錄、配方寫這裡合適。

### `lands_in` 漏了轉接與放行檔的家
severity: minor
blocking: 否 — 落點缺一篇,不影響結構

引句:「`lumos dotnet-sarif` 加旗標 `--probe`:在專案根的臨時資料夾放一個小專案」

`dotnet-sarif`、新增告警閘讀報告資料夾、`lint-waive` 的 `--until`,家都是 `Systems/pitfalls-lint-adapter`(file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:7`)。應加進 `lands_in`,不要寫進 csharp規則包。掛鉤新增一段若要記閘順序,另有 `Systems/bound-tests-gate`。

不對齊共 8 條,其中 major 3 條。
