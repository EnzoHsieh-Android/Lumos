severity: major

## 範圍與做法
我讀了三包 patch、修補差異、`security-scans.md`、SKILL.md〈個資與外洩〉、`test-templates.md` T2,並對照 `scripts/lumos` 裡資安證據閘的實作(`_SECEV_*`)。
唯一實跑的是 g1 的改壞實驗:在臨時複本改壞,只帶 `-k` 跑測試。臨時目錄已用字面路徑刪掉,`/Users/enzo/harness/lumos-csharp-sec-tools` 沒動。
固定席筆記這次是「圖譜沒有釘到節點」的備援段,所以不逐條答。

## g1 本體硬規則還有三條,刪掉測試照綠

severity: major
blocking: 是
引句:「對照只准照參考檔那一段在臨時複本裡做,假權杖不進真的 repo;指令一律帶 `--redact`;不要把 gitleaks 列進專案的工具清單;命中了先當成已經外洩、換鑰匙。」
file: `skills/csharp-idioms/SKILL.md:233`(同節硬規則另見 `:225`、`:239`)

- **情境:** 修補補了本體硬規則的三條字樣檢查,但只釘了「沒跑對照算沒檢查」「假權杖不進真的 repo」「指令一律帶 `--redact`」「命中先當外洩」這幾句。三條硬規則沒被釘到。
  - 秘密掃描:「不要把 gitleaks 列進專案的工具清單」。
  - CodeQL:「AI 不替專案判斷授權、不自己加」。
  - 相依掃描:「工具要使用者核可,AI 不自己安裝」。
- **後果:** 只開本體的人少讀到這幾條。「列了 gitleaks,護欄判 `insufficient_required_evidence`、例外蓋不掉」是閘層的硬後果。這個範圍的鎖定測試 `t_csharp_idioms_scan_reference_split` 設計目標就是釘死本體硬規則,所以算漏釘的必要行為。
- **重現:** 在複本(HEAD e4ff76ec3)用 python 從 SKILL.md 刪掉上述三句,各跑一次 `-k`。
  - `-k csharp_idioms_scan_reference_split`:45 passed, 0 failed。
  - `-k csharp_idioms_secret`:122 passed, 0 failed。
  - `-k csharp_idioms_codeql`:75 passed, 0 failed。
  - `-k csharp_idioms_dependency`:96 passed, 0 failed。
  - `-k csharp_idioms`:854 passed, 0 failed。
  - `-k cs_choice_r1fix`:66 passed, 0 failed。
- 這是上一輪「本體硬規則漏釘」同一根因,只補了點名的三條,沒把本體三節的硬規則逐句掃完。

## g2 遮罩排查段建議「雜湊類的」遮罩器,沒說要加鑰匙,個資可被暴力還原

severity: major
blocking: 是
引句:「要看得出來就自己指定遮罩器(固定記號,或要能對帳時用雜湊類的)。」
file: `skills/csharp-idioms/SKILL.md:567`

- **情境:** 照做的人為了「對帳」,把手機、身分證字號、信箱用沒有鑰匙的雜湊(例如 SHA-256)當遮罩器。這些值的空間很小,雜湊等於沒遮。
- **重現:** 台灣手機號碼 `09xxxxxxxx` 約 10^8 種。我跑 python `hashlib.sha256`,3M 筆耗 4.04 秒,推算全空間單核約 2 分鐘。
- **補法:** 這一節自己的 `StarRedactor` 是固定三顆星,不可還原,沒有這個問題。要對帳只該講「帶鑰匙的雜湊」(HMAC,鑰匙放秘密管理),並講明不帶鑰匙的雜湊對低亂度個資等於可還原。
- 已知限制:雜湊遮罩器在 .NET 套件裡的確切 API(`HmacRedactor` 等)我未能查證,只審這句話的建議本身。

## g3 OSV 登記段沒講兩份報告各填哪個欄位,覆蓋證明那份容易填錯

severity: minor
blocking: 否
引句:「掃兩份輸出**:一份 SARIF 當報告,一份 JSON 當「真的有掃到套件」的證明。」
file: `scripts/lumos:9134`(`if fmt == "sarif" and not _secinv_is_text(it.get("coverage_path")):`);覆蓋證明讀法在 `scripts/lumos:9710`(`osv_packages` 讀 `results[].packages`)

- **情境:** 閘要求 `format: sarif` 的證據必填 `coverage_path`。`osv_packages` 數的是 `deps.json` 裡 `results[].packages` 的筆數。
  - CodeQL 那節明寫了「`coverage_path` 填報告自己的路徑」,OSV 這節沒寫哪一個檔填 `coverage_path`、校準樣本填 `calibration_path`。
  - 手冊 `10-資安護欄.md` 也沒列這兩個欄位。
- **後果:** 照文件做的人可能把 SARIF 同時填給 `coverage_path`。那份沒有 `results[].packages`,判覆蓋沒證明。
- **為什麼只算輕微:** 閘會明講錯在哪(失敗是明著的,不會假通過),所以只算 minor。

## g4 OSV 指令區塊沒要求先回 repo 根,從子目錄貼會少列鎖檔、報告落在子目錄

severity: minor
blocking: 否
引句:「osv-scanner scan source --format sarif --output-file deps.sarif -L Api/packages.lock.json -L Worker/packages.lock.json」
file: `skills/csharp-idioms/security-scans.md:174-179`

- **情境:** gitleaks 與 NuGet 對照兩個區塊都先 `cd "$root"`,這一塊沒有。
  - 從 `src/` 貼,`git ls-files '*packages.lock.json'` 只列出 `src/` 底下的鎖檔,`-L` 的路徑也是相對 cwd。
  - `deps.sarif`、`deps.json` 落在子目錄,而登記要 repo 相對路徑。
- **後果:** 文件有「支數要等於開了鎖檔的專案數」的人工計數可補,所以不會假通過,只是容易少列。
- **補法:** 區塊最前面加 `cd "$(git rev-parse --show-toplevel)"`。

## 其餘鏡頭,查過沒找到可報的洞
- **對照區塊:** NuGet 與 gitleaks 兩個區塊的 `set -eu`、`mktemp -d`、trap、`sed -i.bak`、`pwd -P` 在 macOS 與 Linux 的寫法都相容。以下情境我只做靜態推演,沒實跑,所以限定成這個範圍的結論:
  - 失敗即停。
  - `openssl` 缺失:最後印 0,文件規定印 0 就算沒檢查,是安全方向。
  - restore 整個失敗:印「對照沒中」。
- **jq 過濾:** 我實跑過,過濾式只留宣告規則,且 `index` 回 0 時 `select` 仍為真,結果正確。
- **文件裡的秘密與外送:** 沒有可用的真金鑰。範例值都是造的(`control@example.invalid`、`ming@example.com`、`Xk#9v@Lq!27`),假權杖用 `openssl rand` 當場產生。連線外送(OSV 送套件名與版本、CodeQL 下載查詢包)都已講明。
- **T2 範本與 C# 範例:** 邏輯與型別宣告我沒有編譯,只看過:OWN00 到 OWN05、`TestAuthHandler`、`Rejected` 清單、遮罩的好壞例。
  - 閘認得的斷言名單與實測九個的說法,跟 `scripts/lumos` 對得上。
  - `Microsoft.Extensions.Compliance.Redaction` 的 `SetRedactor` 簽章沒網路查證,標「未能查證」。
- **修補本身沒有引入新問題:** README 中英兩份、參考檔外送句、連結檢查改用既有的 `_strip_fences_text`,都跟閘的實際判法一致。

## 讀過的檔
- 審查材料:`governance/review-reports/code-CSharp資安第三方掃描-std/` 底下的 `r1-pkgA-skills.patch`、`r1-pkgB-tests.patch`、`r1-pkgC-notes.patch`(只掃過)、`r1-repair.patch`。
- 技能檔:`skills/csharp-idioms/SKILL.md`(195–245、330–427、428–648)、`skills/csharp-idioms/security-scans.md`(全文)、`skills/csharp-idioms/test-templates.md`(149–350)。
- 程式與手冊:`scripts/lumos`(約 9004–9170、9640–9715、10917–10937)、`skills/lumos-project-notes/commands/10-資安護欄.md`(grep)。
- 實驗複本:臨時 clone(已刪)。

severity: major
(檔級,由 g1、g2 決定)
