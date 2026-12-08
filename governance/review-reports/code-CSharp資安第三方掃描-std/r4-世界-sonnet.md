severity: clean

世界鏡頭這一席查完了,沒有「文件教的做法跟規格不符、照做會做錯事或以為掃過其實沒掃」的發現,所以沒有 finding。查到相符的項目列在下表。

有兩項官方文件沒講清楚,我沒法確認,所以沒當發現交:
- `scan source` 下的 `-L` 有沒有被棄用:官方頁面沒說棄用,但範例也沒有寫成 `scan source -L`,我沒查到能下結論的出處。這份文件是照 OSV-Scanner 2.5.1 實測寫的,而且測試有釘死這一行,所以只當未確認。
- `--output-file` 的官方說法:使用說明頁有這個旗標(範例是 `--output-file scan-results.txt`),輸出說明頁卻只示範用 shell 重導向。兩頁沒有互相矛盾,也沒標棄用。

## 查過相符

| 項目 | 官方說法 | 來源 |
|---|---|---|
| 1. 結束碼 | 0 是找到套件、沒有弱點;1 是有弱點;1-126 保留給「弱點結果相關的錯誤」;127 是一般錯誤;128 是沒找到任何套件;129-255 保留給「非結果相關的錯誤」。文件說的「只有 0 與 1 算掃完」目前沒有判錯。2-126 現在沒有實際用途,拿來當「沒掃完」是保守的做法,不會讓沒掃到的東西過關。文件寫的「鎖檔沒有套件時 128」也相符。 | https://google.github.io/osv-scanner/output/ |
| 2. `--format sarif` / `json` | 兩種格式都在支援清單裡,沒有標棄用。 | https://google.github.io/osv-scanner/output/ |
| 2. `--all-packages` | 官方說 JSON、SPDX、CycloneDX 輸出預設只列有弱點的套件,加了才列全部。這跟文件「乾淨專案預設 JSON 不列套件,要加旗標」一致。 | https://google.github.io/osv-scanner/usage/ |
| 2. `--output-file` | 使用說明頁有列(見上方未確認的第二項)。 | https://google.github.io/osv-scanner/usage/ |
| 2. NuGet 支援範圍 | 支援 `packages.lock.json`、`packages.config`、`deps.json`,不列 `.csproj`。這跟文件「不要把專案檔交給工具、要用鎖檔」一致。官方說盡量用已解析的鎖檔,因為從清單檔取版本只是盡力而為。官方頁面沒講中央套件管理,也沒講間接相依(只有 Maven 的 pom.xml 有間接相依一節),文件沒有宣稱相反的事。 | https://google.github.io/osv-scanner/supported-languages-and-lockfiles/ |
| 3. `dotnet restore` 給資料夾 | 引數「是專案檔的路徑,或含專案檔的資料夾路徑」。文件對每個鎖檔所在的資料夾還原,合規。 | https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-restore |
| 3. `--locked-mode` 與 `RestorePackagesWithLockFile` | 官方說:開了 `RestorePackagesWithLockFile` 才會產生鎖檔;鎖檔已存在時即使沒設這個屬性也會用;鎖定模式下,專案相依跟鎖檔對不上就失敗,不改寫鎖檔。 | https://learn.microsoft.com/en-us/nuget/consume-packages/package-references-in-project-files |
| 3. NU1004 | 官方頁面沒有逐字寫出 NU1004,只講「失敗」。文件寫「NU1004 失敗」是靠實測,我這邊沒法獨立驗證,但不矛盾。 | 同上 |
| 4. `git ls-files -z` | `-z` 用 NUL 結尾、檔名原樣輸出不加引號;沒有 `-z` 時不尋常的檔名會依 `core.quotePath` 被加引號。文件的寫法正確。 | https://git-scm.com/docs/git-ls-files |
| 4. 沒有 `-z` 的那一行 | 文件最後那行 `git -c core.quotepath=off ls-files '*packages.lock.json'` 只用來印出清單給人看,不進迴圈,所以不受影響。 | 同上 |
| 4. `read -r -d ''` | 這是 bash 與 zsh 的功能,不是 POSIX。文件的區塊標 bash,實測是在 macOS 的 bash 與 zsh 跑的,沒有硬宣稱 sh 可用,不矛盾。macOS 內建 bash 3.2 有 `-d`,這點我沒找到官方出處,只靠一般知識。 | 無 |

## 第 5 項業界做法

我沒有查到官方 GitHub Action 或可重用工作流程的內容,所以沒法拿它們的舊報告處理、結束碼、報告路徑做對照。第 5 項沒有結論,不當發現,也不列進相符表。

## 沒有報的疑慮

- NuGet 官方說同一個資料夾有多個專案時,鎖檔可能叫 `packages.<專案名>.lock.json`。文件的 `'*packages.lock.json'` 模式比對不到這種檔名。
- 我沒有具體的失敗場景。文件已要求「列舉支數要等於開了鎖檔的專案數」,漏掉時對不上會被看見,所以不報。

## 對照的檔案

- 被審材料:`/Users/enzo/harness/lumos-csharp-sec-tools/governance/review-reports/code-CSharp資安第三方掃描-std/r4-repair.patch`

我沒有建立任何臨時目錄,也沒有動唯讀 repo 裡的任何檔。
