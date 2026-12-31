severity: blocker

## 1. 集中管理版本或來源對應的專案,樣本小專案自己就還原失敗,漏洞閘永遠查不成
severity: blocker
blocking: 是 — 常見的正常專案在雲端永遠紅,而且沒有放行可用

段落:〈做法 1. 套件漏洞閘〉「怎麼查」第 2 步。
引句:「在裡面產一份臨時方案檔,列進全部 `.csproj` 加一個引用」

樣本小專案放在被推那一版的工作樹裡,會繼承專案的 `Directory.Packages.props`、`nuget.config`、`Directory.Build.props`。實跑指令是 `dotnet restore zz-all.slnx --force`,帶 spec 列的蓋寫參數和一支注入檔:

- **集中管理版本**(樣本寫了版本號):`canary.csproj : error NU1008: The following PackageReference items cannot define a value for Version`。樣本的公告 NU1904 沒有出現,同次專案 A 的 NU1903 有出現。
- **`packageSourceMapping` 只列專案自己的套件**(乾淨的套件快取,等同雲端):`canary.csproj : error NU1100: Unable to resolve 'System.Text.Encodings.Web (>= 4.5.0)' ... PackageSourceMapping is enabled`。本機有快取時同一組設定照樣通過,所以本機與雲端結果不同。

照字面這是整次沒查到:本機放行,帶 `--ci` 時每次都紅。S13 只替分析器範本處理了集中管理版本,樣本專案沒有處理。必中的壞程式要引用資料存取套件才打得到禁用清單,同樣有這個風險;這一點是推論,沒有實跑。

另外兩句需要寫死:整次沒查到時,同一次已看到的漏洞仍要擋(S4 與「前三種是整次沒查到」可以讀成把結果整批丟掉)。

建議:樣本專案隔離在自己的資料夾,自帶空的 `Directory.Build.props`、`Directory.Build.targets`、`Directory.Packages.props`,並單獨還原、使用自己的來源設定。要保留的是「專案的漏洞資料來源查得到東西」這件事。驗收條款要加集中管理版本與來源對應兩種情境。

## 2. 一個專案評估失敗,整份方案一個結果都沒有
severity: major
blocking: 是 — 一般產品 repo 會漏查已知漏洞,雲端永遠紅

段落:〈依據來源〉臨時方案檔那一列。
引句:「一個專案還原失敗不影響其他專案的結果,而且看得出是哪一個」

這句只量過「套件不存在」這一種失敗。以下兩組都是正常專案 A(有已知漏洞套件)加另一個專案:

| 另一個專案 | 結果 |
|---|---|
| `net10.0-android`(沒裝 workload) | `rc=1`,`error NETSDK1147`,沒有任何 `project.assets.json`,A 的漏洞沒出現 |
| `net10.0-windows` 加 WPF(在非 Windows 機器) | `rc=1`,`error NETSDK1100`,同樣一個結果都沒有 |

帶 WPF 或手機端的產品 repo,雲端跑在 Linux,這道閘永遠查不成。加上環境變數 `EnableWindowsTargeting=true` 重跑 Windows 那組,兩個專案都正常列出漏洞。

建議:蓋寫參數加 `EnableWindowsTargeting`;整批還原沒有產出時退回逐專案還原;workload 缺少要列成「那個專案沒查到」。

## 3. 兩個同名專案檔,臨時方案檔載不進去
severity: major
blocking: 是 — 合法的專案配置下,整道閘查不成

段落:同第 1 條的第 2 步。
引句:「在裡面產一份臨時方案檔,列進全部 `.csproj` 加一個引用」

放 `x/App.csproj` 與 `y/App.csproj`,平鋪列進 `.slnx`:`error MSB4025: ... Project name 'App' already exists in the 'Root' solution folder`,一個專案都沒還原。

建議:方案檔依資料夾分 solution folder,或逐專案還原。

## 4. 依賴寫在子模組或沒提交的匯入檔裡,漏洞閘說乾淨
severity: major
blocking: 是 — 漏報卻說乾淨

段落:「怎麼查」第 1、4 步與「沒查到」清單。
引句:「讀每個專案還原後的 `project.assets.json`,用裡面記的專案路徑對回是哪一個。」

隔離工作樹不會取出子模組,也沒有被忽略的檔。實跑 `B.csproj` 匯入不存在的 `../shared/Deps.props`:`rc=0`、沒有任何警告,`B/obj/project.assets.json` 的 `logs` 是 `[]`。還原時缺匯入檔會被略過,那支檔裡宣告的套件完全不會被查,而 spec 的「沒查到」條件一條都不中。

建議:還原前或後檢查每個專案的無條件匯入是否存在(或對每個專案再做一次屬性評估),缺了就列成沒查到。有 `.gitmodules` 時要講明沒取出。

## 5. 已經有 `.gitignore` 就整包不寫起始檔;有自己方案檔的情況,規則與預期值表對不上
severity: major
blocking: 是 — 主要使用情境會拿不到起點,且兩段互相矛盾

段落:〈做法 2. 起始檔〉。
引句:「只要有一支已經在,整包不寫並講明(半套起點編不過)。」

- `.gitignore` 列在起始檔內容裡。遠端建庫時勾選 .gitignore、或先跑過 `dotnet new gitignore`,是很普通的開場;照字面整包不寫。缺 `.gitignore` 並不會讓起點編不過,理由不適用於它。`lumos init` 本身只寫 `docs/` 與 `governance/` 底下的忽略檔,所以根目錄那支只會是使用者的。
- 預期值表寫「專案已經有自己的方案檔,一支程式檔都沒有」應寫 0 支。但規則只看「要寫的每一支都不存在」與有沒有程式檔。使用者的 `MyApp.sln` 兩個條件都不碰,會照寫,之後根目錄有兩個方案檔。

建議:`.gitignore` 改成已存在就跳過或併行,不列入整包條件。另外明寫「根目錄已有任何 `.sln`、`.slnx`、`.csproj` 就不寫」。

## 6. 守門測試一支都沒跑到,照樣算通過
severity: major
blocking: 是 — 檢查沒跑卻是綠的,正是本案要解的問題

段落:〈做法 3. 守門測試〉「推送前也跑」。
引句:「`lumos dotnet-sarif` 加旗標 `--guard-tests`,建置成功後只跑這幾支。」

用原型起始檔實跑 `dotnet test App.slnx --no-build --filter FullyQualifiedName~ApiGuardTestz`,印出 `No test matches the given testcase filter`,`rc=0`。

測試類別被改名、守門測試檔被刪、測試專案沒列進方案檔,推送前都會安靜通過,雲端的 `dotnet test` 也一樣。spec 的「不准安靜通過」只管 0 個端點與 0 張表,不管 0 支測試。

建議:從結果檔核對四支測試各跑到一次,少一支就列沒查到,雲端紅;驗收條款加這一格。

## 7. 放行一條守門檢查,同一端點的其他檢查一起被放掉
severity: major
blocking: 是 — 放行範圍大於理由,之後的資料外洩不會擋

段落:〈做法 3〉「放行」。
引句:「`lumos lint-waive "guard:<名字>" --rule api-guard --note "<理由>"`,測試自己讀放行檔。」

放行的鑰匙只有名字,不含是哪一條檢查。原型裡前三條的名字都是端點的 `方法 /路由`,`Check()` 一律用 `Waived().Contains(x.Name)` 過濾(這點是讀碼判定)。

file: `/Users/enzo/.orca/bots/jacob/memory/reports/future-cards/research-20-lab/starter/tests/App.Tests/ApiGuardTests.cs:145`

例:以「公開目錄,本來就不用登入」放行 `GET /items`,之後這個端點改成直接回傳資料表,也不會紅。

建議:鑰匙改成「檢查名加端點名」,S10 加「放行一條,同端點另一條仍紅」。

## 8. 舊式 packages.config 專案永遠是沒查到,沒有出路
severity: minor
blocking: 否 — 只影響舊專案,這道閘對既有專案預設關

引句:「某個專案沒有還原結果,或結果裡有連不上來源、來源沒有漏洞資料、還原錯誤。」

舊式專案加 `packages.config`(Newtonsoft.Json 12.0.1)實跑:`rc=0`,該專案沒有 `project.assets.json`,也沒有任何警告。照字面是沒查到,方向正確(不會說乾淨)。但手動把閘打開的既有專案,雲端會一直紅,放行只收公告編號,只能整道關掉。

建議:認出 `packages.config` 後印明「這類不支援」,並給能按專案排除、要理由與到期日的寫法。

## 9. 原型的欄位去重只用類別短名
severity: minor
blocking: 否 — 要兩個不同命名空間的同名類別才會發生

引句:「一支測試檔,四條:端點沒登入也打得到」

原型的 `Fields()` 最後做 `DistinctBy(Name)`,`Name` 是「類別短名.屬性名」。`Admin.Order.Total` 用 decimal、`Shop.Order.Total` 用 double 時,可能只留前者而漏掉浮點。放行鑰匙也會撞名。另外金額的比對式 `tax(?!on)` 會中 `Syntax`。

file: `/Users/enzo/.orca/bots/jacob/memory/reports/future-cards/research-20-lab/starter/tests/App.Tests/ApiGuardTests.cs:131`

建議:用完整型別名去重。

## 實跑過、沒出問題的情境(都是用自寫注入檔的原型,不是正式實作)
- 路徑含空白與中文
- 鎖定模式下,樣本專案沒有鎖檔
- 多目標框架(含壓制清單)
- 自訂的 artifacts 輸出位置
- 指向沒裝的 SDK 的 `global.json`:`rc=155`,會落在沒查到
- 兩個專案共用同一個 obj 資料夾:會缺結果、落在沒查到,不會說乾淨
- 原型起始檔加現有分析器範本:建置 0 警告、4 支守門測試全過、漏洞查詢沒有命中

## 逐節
白話、需求原話、重述、為什麼、範圍、不做、預期值表(S7 那列除外)、回退:已讀,無 finding。
做法 4、5:除第 1 條提到的樣本與探針套件問題外,無 finding。

## 實務隱患逐類
- **併發**:各自隔離工作樹,套件快取共用是工具本身支援的,無 finding。
- **效能**:多一次還原加兩次建置,量級可接受。若照第 2 條改成逐專案退回,要算進 120 秒上限。
- **資源釋放**:工作樹收尾沿用既有;沒有新問題。
- **回滾**:spec 已寫宣告旗標與雲端兩步要一起拿掉,無 finding。
- **相容**:既有專案沒寫設定就不跑,無 finding;手動開啟的舊專案見第 8 條。
- **外部呼叫失敗**:有處理;漏掉的分支見第 1、4 條。
- **安全**:還原會執行被推版本的建置邏輯,跟既有靜態檢查同一信任程度,無 finding。
- **金流、個資、不可逆**:同意排除。

## 固定席逐條
- `Systems/linter精選目錄`:不破壞。改 Sonar 只動選用建議;該篇推薦組合那一行也要一起改。
- `Systems/secret-scan`:不影響。只借設定「取最嚴」的讀法,不改它的行為。
- `Systems/contract-diff`:不影響。漏洞閘接在它後面,它的判定不變。
- `Systems/pitfalls-lint-adapter`:不影響。沒有 `.lumos/lint.json` 時的行為與 SARIF 解析不變;合成錯誤走既有的訊息身分。
- `Systems/csharp規則包`:ast-grep 的升降級 `RULE` 不受影響。「套件公告只提醒」被推翻,回退節已列。版本釘死的要求 S13 有維持。

最嚴重等級:blocker;blocking 7 條(第 1–7 條)。我自己的臨時目錄已刪。
