severity: major

(a.txt 與 x.sh 不是我建的,沒動。)

## g1 逐個資料夾還原遇到中文資料夾名就整段停掉
severity: major
blocking: 是
引句:「git ls-files '*packages.lock.json' | while IFS= read -r lock; do」
file: `skills/csharp-idioms/security-scans.md:179`
- 場景:專案資料夾叫「工作」,鎖檔是 `工作/packages.lock.json`。git 預設把非 ASCII 路徑印成帶引號的八進位跳脫字串,`$lock` 變成 `"\345\267\245..."`。
- 結果:`dirname` 算出的資料夾名是錯的,`dotnet restore` 報 `MSB1009: Project file does not exist.`。因為有 `set -eu`,整段停在還原那一步,兩道掃描都沒跑。
- 性質:修補引入的。舊版是在根目錄直接 `dotnet restore`,沒有這個迴圈。它是「停下來」而不是「以為掃過」,所以不危險,但這個區塊對中文資料夾名用不了。
- 對比:同檔第 41 行的 gitleaks 區塊已經寫 `git -c core.quotepath=off ls-files`,專案內有現成慣例沒套用。
- 路徑含空白(`Work er`)我實跑過,可以正常還原。
- 重現:在 git repo 裡建 `Api/`、`工作/` 兩個開了鎖檔的 classlib 並提交,從 `Api/` 用 zsh 或 bash 執行區塊,輸出結尾是:
  ```
  MSBUILD : error MSB1009: Project file does not exist.
  Switch: /345/267/245/344/275/234
  ```
- 建議改法:`git -c core.quotepath=off ls-files -z '*packages.lock.json' | while IFS= read -r -d '' lock`。zsh 與 bash 都認 `read -d ''`。

## g2 掃描失敗時舊報告還留在 repo 根,而且整段結束碼永遠是 0
severity: major
blocking: 是
引句:「echo "出 JSON 那一道的結束碼:$?"」
file: `skills/csharp-idioms/security-scans.md:215`
- 場景一(舊報告):先成功跑一次,`deps.sarif` 與 `deps.json` 落在 repo 根。之後鎖檔路徑改了、osv-scanner 沒裝、或連不上資料庫,掃描回 127,不產生新報告。區塊開頭沒有先刪舊報告,舊檔原樣留著。人一眼掃過就可能把舊報告當這一輪的證據登記。
- 場景二(整段結束碼):`set +e` 之後最後一句是 `echo`,所以整段的結束碼永遠是 0。第 215 行叫人「在 CI 裡,結束碼不是 0 或 1 就讓那一步失敗、把報告檔刪掉」,但照貼的區塊做不到。貼進 CI,127 也是綠燈。
- 與閘的關係:閘對 SARIF 內容沒有時間戳可驗。`_secev_item_dates` 只看證據檔裡人手填的 `vulndb_fetched_at`,看不出報告是不是舊的。
- 性質:原本就在,修補沒補上。但這是區塊最後一輪還留著的「以為掃過」缺口。
- 重現:對已成功的 repo 把 `-L` 改成不存在的路徑再跑一次區塊,輸出 `出 SARIF 那一道的結束碼:127`、`出 JSON 那一道的結束碼:127`,`ls -la deps.*` 仍是上一輪的兩個檔,區塊本身結束碼 `$?` 是 0。
- 建議:在 `set +e` 之前加 `rm -f deps.sarif deps.json`,最後讓區塊回傳 `$?` 的判定,或明寫「CI 要自己包一層判結束碼」。

## g3 掃描區塊裡單獨列出鎖檔的那一行被刪掉,測試照綠
severity: minor
blocking: 否
引句:「git ls-files '*packages.lock.json'」
file: `scripts/test_lumos.py:147126`
- 改壞:把 `done` 後面、`set +e` 前面那一行單獨的 `git ls-files '*packages.lock.json'` 整行刪掉,`-k csharp_idioms_dependency_scan_evidence` 是 109 passed, 0 failed。
- 原因:`bl[4:7]` 只釘迴圈三行。`set +e` 的位置只要求大於 6,那一行不在斷言裡。
- 影響:文件第 170 行叫人用這行列舉鎖檔、對照 `-L` 的支數;沒有這一行,人看不到列舉結果。
- 為什麼只算輕微:列舉結果還有還原訊息可以間接對照,所以只算 minor。

## g4 說明段第一點的「取不到就停」沒講實際結束碼的來源
severity: minor
blocking: 否
引句:「不在 git repo 裡時第三行就失敗、整段停下(實測:結束碼 128,後面沒跑)」
file: `skills/csharp-idioms/security-scans.md:192`
- 實測:zsh 與 bash 都確實是 128,這句屬實。
- 但整段停下後結束碼是 128,「整段結束碼永遠 0」只發生在跑完掃描的路徑。同一段文字沒分清這兩條路,容易讓人以為整段結束碼是可靠訊號(見 g2)。純措辭,建議在 g2 修好時一併寫清楚。

## 已驗證為正確的部分
- **正常情形**:`Api`、`Worker` 兩個專案,從 `Worker/` 底下用 zsh 與 bash 各跑一次,報告都落在 repo 根,兩道結束碼都印出 1。
- **三個專案的鎖檔互相參考**(Lib、App、App.Tests):逐個資料夾還原沒有出事,三支鎖檔都掃到。
- **鎖檔過期**:NU1004 讓整段結束碼 1 停下,掃描沒跑。
- **不在 git repo 裡**:結束碼 128。
- **沒有任何鎖檔**:迴圈什麼都不做,掃描對寫死的 `-L` 路徑印出 127,不會被誤認為掃過。
- **單一專案、鎖檔在根目錄**:在 `-L packages.lock.json` 下結束碼 128(零套件),與文件第 215 行一致。
- **路徑含空白**:正常。
- **罕見情形**:同一資料夾放兩個專案檔時,還原報 `MSB1050`,是停下不是漏掃,不報。
- **測試改壞實驗**:我把 `skills/` 與 `scripts/` 複製到臨時目錄改壞,逐項驗證。
  - 紅燈:拿掉 `"$(dirname "$lock")"` 的引號、把 `read -r` 的 `-r` 拿掉、拿掉 JSON 那道的 `--all-packages`、把 `set +e` 移走、把 echo 的 `$?` 改成 0、把 `git rev-parse` 後加 `|| true`。
  - 綠燈:只有 g3 那一條。
  - 刪掉「只有一個專案、鎖檔在 repo 根時…」那句說明,整個 `csharp_idioms` 子集 872 個全過,屬純覆蓋缺口。

## 沒有發現
- 區塊下方的說明與區塊實際行為對得上,只有 g2、g4 的小落差。
- 同節其他條文沒有因區塊改了而變錯的句子。
- 範例裡沒有看起來能用的金鑰或網址,也沒有未講明的外送。
- 未能實跑:gitleaks、CodeQL 與 C# 範例編譯。我沒有往這幾段審,不評。
- 我沒有重新逐段讀 SKILL.md 的 C# 範例。這一輪火力放在區塊與測試。

## 讀過的檔
- 派工詞
- `governance/review-reports/code-CSharp資安第三方掃描-std/r3-repair.patch`
- `skills/csharp-idioms/security-scans.md`(約第 20 到 330 行)
- `scripts/lumos`(`_secev_item_dates` 一帶)
- `scripts/test_lumos.py`(`t_csharp_idioms_dependency_scan_evidence` 與相關測試)

我沒有完整讀 `r3-pkgA-skills.patch`、`r3-pkgB-tests.patch`、`r3-pkgC-notes.patch`,只讀了修補差異與被它碰到的檔案本體。

暫存已清掉:`/tmp/lumos-seat-work/code-CSharp資安第三方掃描-std/正確性-sonnet` 已刪,測試紅時留下的 `gctl-run-6reswpj4` 現場也已刪。派工詞指的鎖檔 `…json.warming` 不存在,沒有要處理的鎖。
