severity: major

七條修補裡我逐條驗過的都有修到(連結檢查和遮罩段都已核對)。但修補自己引入了一個 major:指令區塊第一行改成回 repo 根,在文件自己的 Api/Worker 範例裡會讓還原步驟失敗。這一行也沒有測試守住。

## g1 回 repo 根後,`dotnet restore --locked-mode` 在多專案範例裡直接失敗(修補引入)
severity: major
blocking: 是
引句:「第一行先回 repo 根:從子目錄下指令時,列舉只會列到那個子目錄底下的鎖檔,報告也會落在子目錄。」
file: `skills/csharp-idioms/security-scans.md:175`、`skills/csharp-idioms/security-scans.md:182`

- **失敗情境**:文件的範例是 `Api/`、`Worker/` 兩個專案,repo 根沒有專案檔或方案檔。照貼第一行 `cd "$(git rev-parse --show-toplevel)"` 之後,第二行 `dotnet restore --locked-mode` 在根目錄跑。
- **結果**:還原報 MSB1003,說根目錄沒有專案或方案檔,結果等於沒還原。
- **和同段文字矛盾**:同一段緊接著寫「`dotnet restore --locked-mode` 這裡是逐個專案資料夾跑的;對方案檔一次跑完沒試」。修補前指令在專案資料夾跑,還原是有效的。修補把指令搬到根目錄,卻沒把還原改成逐專案跑。
- **連帶問題**:區塊沒有 `&&` 或 `set -e`。還原失敗後,下面兩道 `osv-scanner` 照跑,照樣產出報告。這等於把「掃之前還原失敗就算沒檢查」那條硬規則交給人眼去擋,而文件沒有提醒要看還原的結果。這一點修補前就有,修補後更容易踩到。
- **重現**:
  ```
  git init; mkdir Api Worker; (cd Api && dotnet new console -n Api -o .); (cd Worker && dotnet new console -n Worker -o .)
  cd "$(git rev-parse --show-toplevel)"; dotnet restore --locked-mode
  ```
  輸出:`MSBUILD : error MSB1003: Specify a project or solution file. The current working directory does not contain a project or solution file.`
  這是我在臨時目錄實跑的(.NET 9 SDK)。

## g2 區塊裡的 `cd` 那一行拿掉,測試照綠(修補新增的行為沒被守住)
severity: major
blocking: 是
引句:「("講掃描指令先回 repo 根", "第一行先回 repo 根"),」
file: `scripts/test_lumos.py:147055`

- **失敗情境**:`_CSSECDOC_DEPS` 的新增項只檢查說明文字有「第一行先回 repo 根」。區塊裡真正的指令 `cd "$(git rev-parse --show-toplevel)"` 沒有任何斷言守著,測試裡 `show-toplevel` 的相關出現處都不是在檢查這支技能檔。
- **後果**:這一行是防「從子目錄跑,鎖檔列不全、報告落在子目錄」的唯一動作。刪掉它,說明還在,測試照綠。
- **重現**:把 `skills/csharp-idioms/` 與 `scripts/` 複製到臨時目錄,用 `sed` 刪掉那一行,再跑 `python3.14 scripts/test_lumos.py -k csharp_idioms_dependency_scan_evidence`。輸出 `98 passed, 0 failed`。`-k csharp_idioms_scan_reference_split` 也沒有紅。

## g3 `cd "$(git rev-parse …)"` 在 git 失敗時靜默留在原地
severity: minor
blocking: 否
引句:「第一行先回 repo 根:從子目錄下指令時」
file: `skills/csharp-idioms/security-scans.md:175`

- **失敗情境**:不在 git repo 裡,或 `git` 不在 PATH。命令替換得到空字串,`cd ""` 不報錯、不動目錄,後面照常跑。
- **結果**:報告落在當前目錄,鎖檔列舉為空或不全。它和 g1 同源,同樣沒有「失敗就停」的守衛,所以只給 minor。

## 其他驗過的項目(沒有新洞)
- 登記欄位對照:`path` 填 SARIF、`coverage_path` 填 JSON、`calibration_path` 填校準樣本的 SARIF,和 `scripts/lumos:9134`、`scripts/lumos:9737`、`scripts/lumos:9765` 一致。「把 SARIF 填進 `coverage_path` 會判覆蓋沒證明」的說法與 `osv_packages` 數套件筆數的判法一致。
- 遮罩段改寫:`SetHmacRedactor` 的 `Key` 與 `KeyId` 必填,是官方 `Microsoft.Extensions.Compliance.Redaction` 的 API,和我的記憶相符;網路查證沒做,文中已自標「這裡沒實跑」。「不帶鑰匙的雜湊對範圍小的值可還原」成立。
- 本體三節硬規則的整行相等檢查:行內改字或少一句都會紅。我只審修補與讀過文字,沒對這三行逐條做改壞實驗。
- 本體三節以外「刪掉測試照綠、而且防以為掃過或防個資外洩」的句子:除上面的 `cd` 行以外,我實際改壞跑過的沒有第二處,所以不另報。

## 讀過的檔
- `governance/review-reports/code-CSharp資安第三方掃描-std/r2-repair.patch`(全文)
- 同資料夾 `r2-pkgA-skills.patch`、`r2-pkgB-tests.patch`(用 grep 與對照,沒有逐行全讀)
- `skills/csharp-idioms/security-scans.md`(約 149–200 行與 195–260 行的預覽)
- `skills/csharp-idioms/SKILL.md`(約 225–239 行硬規則、567 行遮罩段)
- `scripts/lumos`(9120–9160、9730–9800 行,資安證據閘)
- `scripts/test_lumos.py`(相關測試段)

以上審查報告只出現在這份回答裡。臨時目錄已用字面路徑刪除。
