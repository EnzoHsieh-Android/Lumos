severity: major

**圖譜節點判斷**
- `Systems/pitfalls-lint-adapter`、`Systems/pitfalls-code-loop`、`Systems/lint-declaration-health`、`Systems/linter精選目錄`:都是這份計劃要補寫的落點。這四篇我沒讀,也沒有實驗涉及它們,所以我沒有判斷它們宣稱的合約會不會被破壞。

## Finding 1:報告檔名含專案名,專案名有逗號就編不過,但只防了資料夾路徑的逗號
severity: major
blocking: 是,照字面實作,名字含逗號的專案會整個建不起來,而且閘看起來像「沒東西可查」。

- spec 段落:〈用詞〉的「注入檔」、範圍 6、實務隱患的「安全」。
- 引句:「把每個專案的 `ErrorLog` 設成 `<資料夾>/<專案名>__<目標框架>__<專案檔完整路徑的 StableStringHash>.sarif,version=2.1`」
- 引句:「`--out-dir` 的絕對路徑含逗號或分號 → 不跑,標準錯誤印原因,回 2」
- 問題:逗號與分號只擋了 `--out-dir`。`<專案名>` 是每個專案自己的名字,不受任何檢查。
- 實測輸入:專案檔 `A,B 專案.csproj`,照〈用詞〉的注入檔內容建置。
- 實測結果:編譯器直接報 `CS2046 ... is not a valid value for the '/errorlog:' option`,建置失敗,沒有報告。
- 連帶影響:
  - 該專案本身建不起來,下游專案也沒有報告。
  - 它改到的檔因為沒有報告,被判成沒檢查到。
  - 如果整個方案都是這種名字,現在那一邊沒有任何 `*.sarif`,記成 `env` 並自動放行。
- 相關缺口:S7 與預期值表只測了 `--out-dir` 含 `;`,沒測專案名。
- 建議:檔名裡的專案名要消毒(逗號、分號、空白等換成底線,或乾脆只用雜湊),並補一條專案名含逗號的案例。
- 佐證:file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:46251` 起的共用解析入口完全不涉及命名,所以沒有第二道防線。

## Finding 2:路徑大小寫與檔案真實大小寫不同時,涵蓋核對永遠對不上
severity: minor
blocking: 否,結果只是退化成「沒檢查到」並顯示提醒,不會擋錯也不會誤放行。

- spec 段落:範圍 3 涵蓋核對。
- 引句:「絕對路徑以那棵樹的根換成專案相對路徑(符號連結照 `_lint_sarif_claims` 既有的真實路徑退回處理)」
- 問題:spec 只講符號連結,沒講大小寫。
- 實測:專案檔用 `<Compile Include="src/FOO.cs">`,磁碟與 git 裡是 `Src/Foo.cs`(macOS 預設不分大小寫,能編過)。
  - `.covered` 與報告 `uri` 都照專案檔寫的大小寫:`.../cs1/src/FOO.cs`。
  - git 的路徑是 `Src/Foo.cs`,字串比對對不上。
- 結果:該檔每次推送都是 `uncovered`,它的告警也被丟掉,而且沒有任何繞法。
- 建議:在 spec 補一句比對規則(例如比對時不分大小寫,或明講這種專案落到沒檢查到)。

## Finding 3:檔名含 `%XX` 會被 MSBuild 解跳脫,報告與涵蓋清單裡的路徑指向不存在的檔
severity: minor
blocking: 否,只影響檔名含 `%` 加兩位十六進位的少見情況,退化成沒檢查到。

- spec 段落:〈用詞〉涵蓋清單、範圍 2「對檔」。
- 引句:「每一行一個那份報告看過的檔的絕對路徑(UTF-8,檔頭 BOM 可有可無)」
- 實測:實際檔名是 `中 文#1%41.cs`,報告 `uri` 解碼後是 `中 文#1A.cs`,磁碟上沒有這個檔。
- 結果:報告的告警對不到任何要掃的檔,被靜默丟掉。
- 相關:中文、空白、`#` 在 URI 解碼後都正確,沒問題。
- 建議:至少在〈不做〉列一行此限制。

## Finding 4:資料夾裡有兩支方案或專案檔又沒給 `--project`,會永遠落到自動放行
severity: minor
blocking: 否,是設計內的 `env` 路徑,但使用者看不出為什麼。

- spec 段落:〈用詞〉轉接指令。
- 引句:「`lumos dotnet-sarif --out-dir <資料夾> [--project <方案檔或專案檔>] [-- <額外的 dotnet build 參數>]`」
- 實測:一個資料夾放 `a.csproj` 加 `b.csproj`,不給 `--project` 就報 `MSB1011`,沒有任何報告。
- 結果:現在那一邊沒有 `*.sarif`,記 `env` 並自動放行,每次都這樣。
- 問題:`--project` 標成選配,`_lintproject_validate` 也不檢查,spec 沒有要求轉接指令在這種情況下印明確原因。
- 建議:轉接指令在這種情況改成印「資料夾有多個方案或專案檔,請用 --project」,或把 `--project` 設為必填。

## 已讀、無 finding 的邊界
- **空資料夾或只有一個專案**:spec 已經寫清楚。
- **同名不同資料夾**:靠專案檔完整路徑的 `StableStringHash` 區分。
- **起點是空樹**:spec 已定義(不跑改動前那一邊)。
- **報告資料夾的路徑含空白、中文、`#`、`$`**:實測 `ErrorLog` 帶空白路徑能正常寫出報告,URI 解碼也正確。
- **符號連結**:spec 已引用既有真實路徑退回處理。

最嚴重 severity 是 major,blocking 共 1 條。
