severity: minor

資料夾名稱含中文時,新的逐個還原迴圈會停在 `MSB1009`,這一條是這次修補帶進來的(a1)。另一條是同節的結束碼收集有兩種寫法(a2)。三問的對齊結果在後面。

派工單要我查的鎖 `.warming` 檔不存在(`cat` 回 No such file),所以沒有鎖要處理,也沒刪任何東西。

## 實跑結果(涵蓋 (a))
我把區塊原文從 `security-scans.md` 抽出,在臨時 repo 實跑,用 .NET 9 和 osv-scanner。

| 情境 | 結果 |
|---|---|
| 雙專案(Api、Worker)從 `Worker/` 貼,bash 與 zsh | 兩份報告落在 repo 根,結束碼各印一次(有弱點為 1) |
| 鎖檔過期(只改 Api 或只改 Worker) | NU1004,整段結束碼 1,掃描沒跑(兩個專案各試一次,所以迴圈沒有吃掉後面的項目) |
| 不在 git repo 裡 | 結束碼 128 |
| 單一專案、鎖檔在根目錄 | 正常 |
| 資料夾名稱含空白(ASCII) | 正常 |
| 資料夾名稱含中文 | 還原失敗(見 a1) |
| 完全沒有鎖檔 | 迴圈空轉,掃描指令對不存在的 `-L` 檔印出 127,沒有產生報告;不會被當成掃過 |

作者自報的三個結束碼(不在 repo 裡是 128、鎖檔過期是 1、正常路徑是 0)我都重現了,說明文字跟區塊實際行為對得上。

## 三問

1. **分層與放置:對齊。** 區塊與說明留在 C# 技能的參考檔 `skills/csharp-idioms/security-scans.md`,沒有搬進共用手冊,跟 kotlin 的 `SKILL.md` 加 `checks-catalog.md` 加 `test-templates.md` 拆法一樣。
2. **命名與寫法:有兩處不對齊(a1 不算,它是行為問題),都是 minor。** 見 a2、a3。
3. **第二種做法:有一處。** 同節的 gitleaks 區塊(`security-scans.md` 約 261 到 286 行)收結束碼用 `rc=0; … || rc=$?`,新區塊改用 `set +e` 加 `echo $?`,是第二種寫法(a2)。測試端沒有自寫既有輔助函式已有的功能,切節和抽區塊都用既有的 `_csperf_fences`。

## 發現

### a1 資料夾名稱含中文時,逐個還原的迴圈失敗(修補引入,fail-safe)
severity: minor
blocking: 否
引句:「git ls-files '*packages.lock.json' | while IFS= read -r lock; do」
file: `skills/csharp-idioms/security-scans.md:177`
- 場景:專案資料夾叫「我的 專案」。`git ls-files` 預設的 `core.quotePath` 會把非 ASCII 路徑印成帶雙引號的八進位跳脫(`"\346\210\221..."`)。`dirname` 因此得到亂字串,`dotnet restore` 報 `MSBUILD : error MSB1009: Project file does not exist`,整段在 `set -e` 下停住。
- 同樣的專案換成 ASCII 加空白的資料夾名稱(`my proj`)就正常。
- 結果是停下、沒掃,不會被誤當成掃過,所以不是 major。但中文資料夾名稱的使用者沒有任何提示,區塊完全不能用。
- 這支迴圈是上一輪的修補新加的,所以算修補引入。原本就有的只有下面那行單獨列舉,中文路徑只會被印成跳脫字樣,不會失敗。
- 修法方向:列舉改成 `git -c core.quotePath=false ls-files`,或用 `-z` 搭配 `read -d ''`。

### a2 同一節有兩種收結束碼的寫法
severity: minor
blocking: 否
引句:「echo "出 SARIF 那一道的結束碼:$?"」
file: `skills/csharp-idioms/security-scans.md:285`(gitleaks 區塊的 `rc=0` 與 `|| rc=$?`);對應測試 `scripts/test_lumos.py:147294`
- gitleaks 區塊是 `rc=0` 加 `|| rc=$?`,新區塊是 `set +e` 加 `echo $?`。
- 後果:新區塊整段本身的結束碼永遠是 0,最後一句是 `echo`。osv-scanner 回 127 或 128 時,整段貼進 CI 的步驟照樣綠。`security-scans.md:215` 要求「CI 裡結束碼不是 0 或 1 就讓那一步失敗」,但區塊自己做不到,得靠人讀印出來的數字。
- 實證:不在 repo 裡執行區塊,結束碼 128,屬於 `set -e` 擋下的路徑。但雙專案正常路徑,即使 osv-scanner 回 1,整段結束碼是 0。
- 修補引入。

### a3 區塊縮排跟鄰居不一致,測試只能靠 `.strip()` 繞過
severity: minor
blocking: 否
引句:「while IFS= read -r lock; do」
file: `skills/csharp-idioms/security-scans.md:174-189`(新區塊,不縮排);對照 `security-scans.md:28-40`(鄰居用 2 格縮排)
- 另外兩個子殼層區塊的內容都縮 2 格,新區塊不縮,連 `while` 迴圈本體也不縮。
- 純格式,測試用 `.strip()` 所以不會紅。

### a4 測試沒有釘住迴圈後面那一行「列舉鎖檔」
severity: minor
blocking: 否
引句:「git ls-files '*packages.lock.json'」
file: `scripts/test_lumos.py:147119-147130`
- 改壞實驗:我把 `done` 後面、`set +e` 前面那一行列舉整行刪掉,測試 `csharp_idioms_dependency_scan_evidence` 仍然 109 條全綠。
- 這一行是人拿來核對「鎖檔支數等於 `-L` 給的支數」的唯一輸出,上一輪說「每一道防呆各自釘」,這一行漏了。
- 影響:刪掉不會改變掃描行為,只是少了核對用的輸出,所以只算 minor。
- 作者自報沒驗的「列舉放在 `set +e` 前或後」,我也試了,放後面測試照綠。兩種位置的行為沒有差別,不用管。

## 改壞實驗(涵蓋 (c))
我複製 `skills/`、`scripts/`、`docs/`、`configs/` 到臨時目錄,各改壞一次後跑 `-k csharp_idioms_dependency_scan_evidence`。

- **紅(抓得到)**:
  - 迴圈尾巴加 `|| true`
  - 拿掉 `--locked-mode`
  - `set -eu` 改成 `set -u`
  - `cd "$root"` 後加 `|| true`
  - 拿掉 SARIF 後面的 echo
  - osv-scanner 行加 `|| true`
  - JSON 那道的 echo 改成印固定的 0
  - `while read` 改成 `for lock in $(...)`
  - 說明文字「失敗就停」改成「照掃」
  - 拿掉列舉支數那句
- **綠(沒抓到)**:
  - 刪列舉那一行(a4)
  - 說明文字裡「結束碼 128」「不在 repo 裡第三行就失敗」「zsh 與 bash 都是結束碼 1」「NU1004 失敗、結束碼 1」這幾個實測數字被改錯。這些是實測紀錄,不是守衛行為,我不列 finding。

## 同節其他句子
「第一行先回 repo 根」那句已經被改寫並對得上。我另外搜了 `skills`、README 和圖譜筆記,沒有留下舊說法。其餘條文沒有因為區塊改了而變成不對。

不對齊共 4 條,其中 major 0 條。

審查用的臨時目錄 `/tmp/lumos-seat-work/code-CSharp資安第三方掃描-std/架構對齊-sonnet` 已照字面指令刪除,我留下的 `gctl-run-*` 測試現場也刪了。
