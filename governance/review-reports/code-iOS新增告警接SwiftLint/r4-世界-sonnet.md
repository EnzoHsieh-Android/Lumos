severity: major

### W1 用網址寫的 parent_config：閘裡沒有快取，抓不到遠端時會安靜漏抓，文件只講本機檔

severity: major
blocking: 是，照文件接好、驗過之後，閘仍可能在沒有任何提醒的情況下少掉整份共用規則。
引句:「`parent_config`、`child_config` 指到的本機檔，要是這個 repo 自己提交的一般檔案。」
依據: repro: 在專案根放 `.swiftlint.yml`（內容 `parent_config: http://127.0.0.1:8765/p.yml`）。用 `python3.14 -m http.server` 提供 `p.yml`（`opt_in_rules: [force_unwrapping]`）。直接跑一次 `swiftlint`、提交，把 `A.swift` 改成 `_ = x!`。關掉伺服器前後各跑一次 `swiftlint lint --no-cache` 與 `lumos lint-new --diff "HEAD..$(git stash create)"`。

```
== online: gate   → blocked，2 條：force_unwrapping、identifier_name
== offline: direct
warning: Unable to load remote config from "http://127.0.0.1:8765/p.yml". Using cached version as a fallback.
... force_unwrapping、identifier_name（2 條）
== offline: gate  → blocked，1 條：只剩 identifier_name
```

來源: https://raw.githubusercontent.com/realm/SwiftLint/0.65.1/Source/SwiftLintFramework/Configuration/Configuration%2BRemote.swift ；https://raw.githubusercontent.com/realm/SwiftLint/0.65.1/README.md

**原因**
- SwiftLint 把遠端設定快取在工作目錄的 `.swiftlint/RemoteConfigCache`，而且會自動把這個路徑寫進 `.gitignore`（實測 `.gitignore` 被新建）。
- 閘取出來的樹因此永遠沒有快取，每次都要在預設 2 秒內重新抓到。
- 抓不到時，0.65.1 只印一行「Falling back to default configuration」並照常跑完。實測本機自己寫的規則仍有效，掉的只有遠端那一份。README 寫的是沒有快取時會失敗，跟實測不符。

**失敗場景**
- 團隊的共用設定放在內網或需要 VPN 的網址，或主機偶爾超過 2 秒。
- 接的時候在線上，照第 3 步驗會通過。
- 之後某次推送抓不到，共用設定打開的規則整批沒檢查。
- 這時直接跑 `swiftlint` 因為有快取，仍然會報。
- 這次重現裡閘還擋到另一條。如果新增的告警只屬於遠端那一份，結果就是乾淨。

**建議**
- 在〈SwiftLint 設定檔要注意〉加一句：`parent_config`、`child_config` 寫網址的，閘裡沒有快取可用，抓不到就用少了那一份的設定跑，而且不提醒。要讓閘可靠，把那份設定抓下來提交進 repo。
- 計劃〈不做〉與〈實務隱患〉同步補上網址這一型。

## 對照過、一致

**1. 引用設定找不到時的行為**
- 本機檔找不到時只略過、不失敗。原始碼 `processPossibleReferenceIgnoringFileAbsence` 只吞 `fileNotFound`，跟文件寫法一致。
- 在讀到的那段原始碼與 `swiftlint help lint` 裡，沒看到能讓它變成失敗的嚴格旗標；相關的只有整個忽略引用的 `ignoreParentAndChildConfigs`。
- `--config` 可串多份成父子階層，但用了它就不套巢狀設定（README 原文）。範本沒用 `--config`，沒有問題。
- 網址型不一致，見 W1。
- 來源：https://raw.githubusercontent.com/realm/SwiftLint/0.65.1/Source/SwiftLintFramework/Configuration/Configuration%2BFileGraph.swift 、https://raw.githubusercontent.com/realm/SwiftLint/main/README.md

**2. 檔名、`allow_zero_lintable_files`、旗標與結束碼**
- README 對 `allow_zero_lintable_files` 的定義一致。
- `--lenient`、`--no-cache`、`--output`、`--reporter`、`--quiet` 在 0.65.1 的 help 都在，語意一致。
- 範本搭配閘實跑能擋下 `try!`。
- README 沒有快取位置與結束碼的專節。
- `.yaml` 不讀這一點我沒有另外重測。

**3. `git stash create`**
- 官方說明：建立 stash 提交並印出編號，不存進任何 ref（https://git-scm.com/docs/git-stash）。
- 沒有改動、或只有未追蹤新檔時印空字串，範圍變成 `HEAD..`。實測閘回「這次沒有檢查」，結束碼 0，與文件「跑出來說這次沒有檢查就是沒驗到」一致。
- 在空的 HOME、沒有身分設定下實測仍成功。
- 放了 pre-commit 掛鉤，實測沒有被觸發。

**4. 測試檔位置**
- 文件講的 `Tests/`（Swift 套件）與 `MyAppTests/`（Xcode）跟一般慣例相符。
- 這一題我沒有另外上網查官方頁面。閘認得哪些資料夾，我也沒有自己重測。

**5. 同類工具**
- golangci-lint 有 `--new-from-rev`，另有 `config path` 與 `config verify` 讓人確認讀到哪份設定（https://golangci-lint.run/docs/configuration/cli/）。SwiftLint 的 README 與 help 裡我沒看到對應指令，所以文件用「跟直接跑比行為」是合理替代。
- reviewdog 用行層級過濾，除錯時可用 `-filter-mode=nofilter` 對照（https://raw.githubusercontent.com/reviewdog/reviewdog/master/README.md）。
- detekt 的基準檔要另外產生與維護（https://detekt.dev/docs/introduction/baseline/）。
- SwiftLint 有 `--baseline`、`--write-baseline`。計劃不用它的理由（兩版差集已做同一件事）站得住，沒看到更簡單又不增加維護的做法。
- golangci-lint 的 FAQ 網址回 404，沒讀到。「遠端設定被安靜略過」的既有議題，我搜了「SwiftLint remote parent_config cache CI offline Falling back to default configuration」與「parent_config was not found Ignoring this part」，沒找到。

**清理**：我自己那一層暫存目錄已刪，臨時起的本機 HTTP 伺服器已關。沒有改動 repo。
