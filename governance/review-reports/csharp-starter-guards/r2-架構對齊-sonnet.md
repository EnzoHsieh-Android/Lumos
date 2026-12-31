severity: major

對照的行號都是本工作樹現檔。我只讀碼和筆記,沒跑任何測試。

## 第 1 問:分層與依賴方向

大部分跟鄰居一樣:
- `vuln-scan` 是獨立指令,接推送掛鉤和雲端,設定用秘密掃描的三版取最嚴。對照 `scripts/lumos:73826`,`_ss_settings` 本來就收 `key`、`name`。
- 掛鉤段照抄介面契約那段,對照 `scripts/hooks/pre-push:987`。
- 起始檔放在 `scripts/new_project.py`,對照 `:121`、`:199`、`:595`。

不一樣的是下面兩條。

### 1-1 轉接指令 `dotnet-sarif` 變成了一道閘:自己套放行、自己判過不過
severity: major
blocking: 是 — 放行與判定多出第二個地方,轉接層做了閘的事
引句:「`lumos dotnet-sarif` 加旗標 `--probe`:在**每個不是測試的專案旁邊**放一個臨時小專案」
引句:「專案真的不要某一處時照放行走:`lumos lint-waive」
引句:「**雲端**多一步:同一支指令同兩個旗標加 `--ci`,只要有一處沒查到」

- **既有做法**:轉接指令只產報告,判定和放行在閘那邊。
  - file: `scripts/lumos:95971`:`cmd_dotnet_sarif` 的說明寫明閘不看它的離開碼、只讀資料夾,失敗一律回 2。
  - file: `scripts/lumos:62245`:放行是在閘裡用 `c["key"] not in waivers` 扣掉的。
  - 秘密掃描、介面契約的判定與放行,也都在各自的閘指令裡。
- **設計改成**:
  - `--probe` 那一處有放行就不算少中,等於轉接指令自己讀放行檔。
  - `--ci` 讓它的離開碼變成雲端的過不過。
- **理由夠不夠**:設計說明了推送端走新增告警閘是為了不加掛鉤。但沒說雲端那一步和放行判定為什麼要塞進轉接指令,而不是另開一個閘指令。
- **建議**:`dotnet-sarif` 只負責跑和交出原始結果(少中哪幾處、哪幾支測試跑到)。放行與 `--ci` 判定放到一支閘指令。若堅持合在一起,要在設計寫明理由,並改 `Systems/pitfalls-lint-adapter` 裡轉接指令的定位。

## 第 2 問:命名與錯誤處理

多數一致:
- 指令、設定鍵、略過變數的命名(`vuln-scan`、`vuln_scan.gate`、`LUMOS_SKIP_VULN_SCAN`)跟鄰居同形。
- `vuln:`、`api:`、`probe:` 前綴跟 `secret:`、`contract:` 同形。
- 離開碼 3 代表沒檢查,也一致。
- 查不到時本機放行,跟秘密掃描、介面契約在 block 模式下回 1 不同。這是〈需求原話〉Q3 明定的,不列。

### 2-1 新增告警閘裡寫死 `api-check` 這個 C# 規則名
severity: minor
blocking: 否 — 結構仍走既有閘,但閘多了語言專屬分支
引句:「api-check 這條規則要排除在外」
引句:「所以 api-check 這條規則要改印 `api:` 的寫法」

- file: `scripts/lumos:61497` 寫明閘本身不認識任何語言,語言專屬的接法放轉接指令。
- 建議由轉接指令在報告結果上帶通用欄位,例如「這條不是建置錯誤」和「放行鑰匙是什麼」。閘只認欄位,不認規則名。

### 2-2 合成規則名不照既有前綴
severity: minor
blocking: 否 — 只是命名
引句:「每一處失敗合成一條沒有位置的錯誤(規則名 api-check)」

- file: `scripts/lumos:95939`:lumos 自己合成的規則叫 `LUMOS-BUILD-FAILED`,另有 `LUMOS-BUILD-ERROR`,一看就知道不是分析器的代號。
- 建議改成 `LUMOS-API-CHECK` 這一類。

### 2-3 ⚠ `api:`、`probe:` 兩類放行能不能整批標「看過」沒寫
severity: minor
blocking: 否 — 漏寫一項,分類結構是對的
引句:「放行檔的分類多兩份(漏洞;守門測試與必中的壞程式),確認時的提示、治理帳的範圍、條數統計跟著分開」

- file: `scripts/lumos:58336`:`one_by_one` 明列秘密掃描和介面契約不被 `--ack --all` 帶過。
- 設計只寫了 `vuln:` 要逐筆。`api:` 裡有「公開端點」這種權限類的放行,要寫明是逐筆還是整批。

## 第 3 問:第二種做法

真正的第二種做法是 1-1,不重複計。下面幾項我查過,不列:

- **「沒查到」說明檔**:這是閘和轉接指令之間的新通道(既有的是 `.sarif` 加 `.covered`)。設計寫了為什麼不沿用涵蓋清單,我查了理由成立:`scripts/lumos:62590` 起的 `_lint_project_uncovered` 和後面的收集段,會把沒被涵蓋檔上的警告整批丟掉。
- **守門測試自己讀放行檔**:等於在 C# 裡多一個放行檔讀取端,而 `scripts/lumos:61946` 那支解析原本主張不另寫一套。但雲端的 `dotnet test` 步驟確實會直接跑到這些測試(`configs/new-project/ci/csharp.yml`),理由成立。建議在 `Systems/pitfalls-lint-adapter` 記一筆:放行檔格式從此有 lumos 以外的讀者,而且是專案自己的碼,`lumos update` 更新不到。
- **必中的壞程式**:既有的 `rule-check`(`scripts/lumos:58570`)也是「樣本一定要翻紅」,但它跑不了整專案建置,不算重複造輪子。

## 第 4 問:落點

`Systems/套件漏洞閘` 另開是對的,跟 `secret-scan`、`contract-diff` 各自一篇一致。轉接旗標進 `pitfalls-lint-adapter`、總表兩列進 `專案檢查總表`、Sonar 進 `linter精選目錄` 與 `csharp規則包`,也都合理。

### 4-1 起始檔和守門測試沒有合適的家
severity: minor
blocking: 否 — 落點選擇,不影響分層
引句:「空的 C# 專案初始化時寫起始檔:能建置、能測試」

- **`csharp規則包`**:負責範圍是 ast-grep 規則包和技能文件,已經管 46 支檔,不含初始化產的程式與守門測試。
- **`專案檢查總表`**:`responsibility` 寫明不負責各道檢查怎麼判。
- **`configs/new-project/`**:我在 `Systems/` 各篇的 `about_code` 找不到它。
- **建議**:比照套件漏洞閘另開一篇(例如 `Systems/CSharp起始檔與守門測試`),列進 `lands_in`,新的範本程式檔掛在它底下。

不對齊共 5 條,其中 major 1 條。

我自己的臨時目錄 `/tmp/lumos-seat-work/csharp-starter-guards/架構對齊-sonnet/` 從頭到尾沒建立,所以沒有東西要刪;旁邊別席的目錄沒動。
