severity: major

### F1 設定檔排除項目寫成「*/資料夾」這類帶萬用字元的樣式時,閘會把該檢查的檔安靜地排除,而且沒有任何提醒
severity: major
blocking: 是,使用者照計劃〈實測〉的建議「改寫成萬用字元樣式」後,閘多排除了 SwiftLint 本身會檢查的檔,該擋的沒擋,也沒有提醒
引句:「而且閘交給它的是專案底下快照資料夾裡的路徑,設定檔裡不帶萬用字元的排除項目(例如 Pods)對不上」

計劃只處理了「設定檔排除項目在閘裡漏排除」這個方向(排除項目因路徑多一段快照前綴而對不上)。相反方向沒有看:快照前綴讓 `*/X` 這類排除項目多排除了檔。這是新增告警閘「安靜地當成乾淨」的路徑。

重現:
- 專案根放 `.swiftlint.yml`,內容 `excluded: ["*/Generated"]`。
- 宣告用範本命令。
- 基準提交有 `Generated/X.swift`、`App/Generated/Y.swift`、`AppTests/T.swift`,後一個提交在三支檔各加一個 `try!`。

結果:
- 直接在專案根執行 `swiftlint lint --force-exclude Generated/X.swift App/Generated/Y.swift AppTests/T.swift`,輸出的是 `AppTests/T.swift` 與 `Generated/X.swift`。這符合 `*/Generated` 只排除第二層的意思。
- 同一個提交跑 `lumos lint-new --diff HEAD~1..HEAD`,只擋 `AppTests/T.swift:3`,狀態 blocked。頂層的 `Generated/X.swift` 被安靜排除。
- `"*/Generated/*.swift"` 結果相同。
- 同樣的現象在 `*/Pods` 上也重現:直接跑會檢查 `Pods/Vendor/B.swift`,閘卻排除它。

後果:
- 若這個提交裡還有任何一支沒被排除的檔,結果就是 blocked(只列那一支)或 clean,被誤排除的檔完全不出現。
- 只有「所有檔都被排除」才會落到 env-unavailable。計劃〈實務隱患〉只講了這一種。

建議:
- 文件與健檢建議文字要把規則講精確。只有開頭是 `**/` 的樣式在閘裡等價於專案根直接跑,其他帶萬用字元的樣式(`*/X`、`X/*`)行為不同。
- 或在閘端處理:在專案根而不是快照裡解析排除項目。
- 至少把 `*/X` 寫進已知的洞,並在 S7 加一個這種樣式的案例。

### F2 「寫成萬用字元就生效」的說法過寬:最常見的 `Pods/**` 與具體檔路徑在閘裡一樣不生效
severity: minor
blocking: 否,計劃〈範圍〉4 與健檢建議文字給的是 `"**/資料夾名"` 這個具體寫法,只有實測表與依據表的措辭過寬
引句:「設定檔寫排除 Pods(不帶萬用字元),同一個提交在 Pods 與一般資料夾各新加一個強制 try;宣告分別用不帶與帶 --force-exclude 的命令」

〈實測〉表與〈依據來源〉把差異分成「帶不帶萬用字元」。實跑 12 種排除寫法,全部在 `Pods/Vendor/B.swift` 與 `Sources/A.swift` 各加 `try!`,結果如下:
- 閘裡漏排除、Pods 被擋(與直接跑不一致):`Pods`、`Pods/**`、`/Pods`、`./Pods`、`Pods/Vendor`、`Pods/Vendor/B.swift`。
- 閘裡生效:`**/Pods`、`**/Pods/**`、`**/Pods/*`、`**/Vendor`、`**/B.swift`。

CocoaPods 的慣例寫法 `Pods/**` 屬於「帶萬用字元」卻不生效,使用者會被擋而且不知道為什麼。

建議:實測表與文件改成「開頭要是 `**/`」,不要寫「帶萬用字元」。

### F3 swift 鍵是空清單時,lint-new 靜默回「沒有要檢查的檔」、結束碼 0,只有健檢會提醒
severity: minor
blocking: 否,這是閘既有行為,健檢的「命令列表為空」已經抓得到,計劃對 S3 的判定也只看有沒有鍵
引句:「這個 repo 有 .swift 檔、而且 `.lumos/lint.json` 與 `.lumos/lint-project.json` 兩支宣告檔都沒有 swift 鍵時算沒接」

實跑:
- `{"swift":[]}` 加一支 .swift,提交裡新增 `try!`。
- `lint-new` 印「沒有對應的檢查工具宣告(狀態 no-files)」,結束碼 0。
- `doctor` 印的是「[swift] 命令列表為空」,不是 Swift 沒接的那一則。

行為與計劃一致,但計劃沒寫這種中間狀態。「有鍵但為空」不算沒接,所以計劃的提醒不會出現,使用者靠既有的宣告問題那一則才會知道。建議在文件的已知的洞補一句。

## 驗過成立
- 專案根 `excluded: ["**/Pods"]`,`Pods/`、`Sources/Pods/` 各加 `try!`。`Sources/App/` 與 `Sources/中文 資料夾/`(含空白與中文)被擋,兩個 Pods 被排除。檔名含空白與中文在 `{LINT_FILES}` 裡沒有問題。
- 專案放在 `.../Pods/proj` 底下,排除 `**/Pods`:專案內的 `Sources/A.swift` 照常被擋,沒有被上層資料夾名誤排除。
- 排除項目寫 `Pods`(不帶萬用字元):閘擋下 Pods 裡的檔,與〈實測〉表「兩種都擋 2 條」一致。
- 設定檔只寫 `included: [Sources]`,帶強制排除:`Sources/` 與 `Other/` 都被擋,與表上「只納入對點名的檔不生效」一致。
- 排除 `.lumos` 或 `**/.lumos`:env-unavailable(結束碼 3)。
- 提交只改到被排除的 `Pods/`:env-unavailable。
- 排除 `**/*.swift`:env-unavailable。
- 三個資料夾全被排除:env-unavailable。
- 全被排除時不是 clean,與計劃一致。
- 排除多個項目,只剩一個資料夾沒被排除:只擋沒被排除的那個。
- 巢狀 `Mod/.swiftlint.yml` 停用 `force_try`:閘與直接跑一致,`Mod/` 的 `try!` 不報,`App/` 的照報,巢狀設定檔確實跟進快照。
- 提交同時含新增、刪除、改名、只改註解:
  - 純改名與只加註解視為 clean。
  - 刪檔的提交單獨是 no-files。
  - 改名加編輯時,新加的 `try!` 會被擋。
  - 刪除 A 又新增內容相同的 B 時被 git 判成改名,所以 clean。
  - 首次新增 swift 檔(基準沒有)正確被擋。
  - 改名後路徑含空白與中文時正確。
- `doctor` 對只有 `Package.swift` 的 repo、Swift 只在 `Tests/`、宣告檔 `{}`:都印 Swift 沒接的提醒與範本,與計劃宣稱的「也會被提醒」一致。
- `doctor` 對 `swift` 鍵值為空字串或空清單:不印沒接提醒,改印「[swift] 命令列表為空」的宣告問題,符合 S3「有鍵就不印」。
- `doctor` 對只有 `kotlin` 鍵的 `lint-project.json` 加一支 .swift 檔:印提醒。
- `init --no-hooks` 在 Package.swift 的 repo 收尾有 Swift 提醒,沒有建立 `.lumos/lint.json`。
- 範本命令寫進宣告檔後,`lint-new` 擋下新增的 `force_try`,列出檔名、行號與規則名。

總結:最高等級 major,blocking 共 1 條
