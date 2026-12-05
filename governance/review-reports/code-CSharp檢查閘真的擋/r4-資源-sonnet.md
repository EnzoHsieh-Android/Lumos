severity: minor

**審查範圍**:我主審 r4-pkgA-lumos.patch,對象是資源與生命週期鏡頭。固定版本是 `de7bdb399b7222451adb3b739f5330ec1dec5edb`。pitfalls manifest(r4-manifest.json)是 0 行空檔,沒有條目可判。我只找到一條 minor,沒有 major。

## 發現

### r1 「這次寫出的報告」判法沒有被「同名舊報告被重寫」那個方向釘住
severity: minor
blocking: 否
歸因:未判定。這是修補新增的判法,但缺的是測試,不是行為壞掉。修前版本沒有 `_dotnet_sarif_listing`,無從比較。

引句:「+    fresh = sorted(name for name, sig in _dotnet_sarif_listing(out_abs).items() if before.get(name) != sig)」

file: `scripts/lumos`(`cmd_dotnet_sarif`,補丁第 1771 行)

- **失敗場景**:報告資料夾被重用。第二次跑 `lumos dotnet-sarif` 時,編譯器照原檔名重寫 `A__net9.0__<雜湊>.sarif`。真實碼靠修改時間與大小的簽章把它算成「這次的」。
- **改壞一次的證據**:我把這行改成只看名字(`if name not in before`),照單跑 `-k t_cs_gate_dotnet`,47 個全過。改壞後,重寫的舊檔名會被當成舊報告。`fresh` 變空,指令回 2,還會補寫一份空的涵蓋清單。
- **現有測試為何抓不到**:
  - t_cs_gate_dotnet_build_errors 的「舊報告」案例預放的檔名是 `Old__net9.0__7.sarif`。假 dotnet 寫的是 `P__net9.0__1.sarif`,兩個名字不同。
  - 所以只釘住「舊報告不算數」這個方向,沒釘「同名被重寫的算這次的」。
  - 閘本身每次都開全新的報告資料夾,所以只有手動重跑會受影響。
- **真碼實測**:我在同一個資料夾連跑兩次真的 dotnet 9,兩次都回 0,真碼沒壞。
- **建議**:加一個案例,預放跟假 dotnet 同名、內容不同的 `.sarif`,斷言它被算成這次的。

## 三問

**1. 原問題(建置失敗卻判乾淨)的修復效果,有沒有行為證據?** 有,用真 dotnet 9.0.117 實跑。

| 輸入 | 修前 | 修後 |
|---|---|---|
| head 加不存在的套件,離線還原失敗 | 未跑,無修前證據 | `lint-new` 判 blocked,有 NU1101 的新增告警,另列 `src/S.cs` 沒被檢查 |
| base 與 head 兩邊都還原失敗 | 未跑 | 新增 0 條,狀態 not-checked、rc3,不說乾淨 |
| 方案裡 B 專案在編譯前就丟 `<Error>`、A 專案有編譯器報告 | 未跑 | 合成報告有一條 `MSBUILD`,位置在 `B.csproj` 第 2 行,未漏掉 |
| Razor `.cshtml` 錯誤 | 未跑 | 編譯器報告與紀錄檔是同一條,去重生效,沒有重複合成 |
| 帶空白、括號、單引號的 TMPDIR 下跑整專案命令 | 未跑 | 正常擋下 `CS0029`,沒有誤擋 |

- **對照基準不足**:修前版本(7c46de2)我沒有在同一份輸入上對照跑,所以上表「修前」欄標未跑。
- **逐行比對**:這次只比了上面這幾種真實輸出,沒有逐行把所有種類的錯誤行對一遍正則。

**2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 資源與生命週期這一面,以下都成立:

- **一般建置**:新增 `CS0029` 時正確擋下,整次約 9.6 秒。
- **第一個 SIGTERM**
  - 在 head 建置中途送出,離開碼 130,畫面只有兩行說明,沒有 Python 錯誤堆疊。
  - 假建置工具的 `sleep 40`、`git worktree list`、暫存資料夾、`.lumos/lintbase-*` 全部乾淨。
- **兩個訊號 0.5 秒內連送**:算同一個,結果同上。
- **逾時與預算**:`--budget 32` 時,head 剩餘 24 秒不足保底 30 秒,記成 budget 並擋下。這是計劃寫明的行為,收尾乾淨,沒有殘程序。
- **建樹被打斷的 `-f -f` 清理**:t_cs_gate_project_interrupt_cleanup 有案例釘住。
- **相鄰呼叫端**:`_lint_new_verdict(` 的呼叫端裡,文字指令與推送判定都改走 `_lint_new_verdict_or_exit`。工作樹模式帶 `worktree=True`,不跑整專案命令,不受影響。
- **未驗範圍**
  - 沒有真的跑「第二個訊號隔超過兩秒的強制結束」,只信測試的 hang 案例。
  - 沒有跑 SIGKILL 後的一天清掃。
  - 沒有跑多目標框架與方案篩選檔。
  - 沒有跑超大報告的記憶體。

**3. 新發現的同一案例在修前、修後各是什麼結果?** 只有 r1,它在修前版本沒有對應程式碼,所以修前結果是未判定。修後的改壞實驗結果見 r1。

## 圖譜鏡頭(固定席節點)
- **guard-kill、bound-tests-gate**:這份 diff 沒碰 guard kill 的離開碼優先序、`--json` 純度與合約測試閘的邏輯,不影響。
- **lumos-cli-read(search 預設排除 superseded)**:沒碰搜尋路徑,不影響。
- **lumos-cli-lifecycle(re-inject 只覆蓋 sentinel 之間)**:沒碰 re-inject,不影響。
- **design-loop(處置閘第五步)**:沒碰處置閘,不影響。
- **pitfalls-code-loop、reversibility-governance-ledger、loop-convergence-recording**(`★RISK★`):動到 `_pitfall_diff_print_claims` 與擋下訊息的消毒。這些沒改輸出的語意。
- **殘留那一條**:派工鏡頭的殘留清單算不出來,我沒有對照 `residual-index.json`。這份 patch 沒有改問答編號或殘留決策,所以答「沒有換編號或改字重問」。我是從 patch 內容推論的,不是對過帳。

## 正向主張證據(摘要)
- **中斷收乾淨**
  - claim:首個 SIGTERM 下整專案檢查收得乾淨。
  - input:慢建置分支(`Exec sleep 40`)送 `kill -TERM`。
  - expected:130、無殘留。
  - case_source:我自建的臨時 repo。
  - after:130,工作樹、暫存、`sleep` 程序都為 0。
  - before:未跑。
  - attribution:未判定。
- **失敗歸成擋下**
  - claim:離線還原失敗被歸成擋下,不是乾淨。
  - after:blocked,另列 uncovered。
  - before:未跑。
  - attribution:未判定。

## 沒有發現的項目
- 沒有找到新的資源洩漏。
- 沒有找到時間預算用必然逾時的值去跑的新情況。
- 路徑含逗號、分號、百分號的守衛有被測試覆蓋,我沒有另外攻它。
- 紀錄檔正則對「冒號後接數萬個空白」的行會變慢,實測 4 萬個空白約 3.4 秒。真實 MSBuild 輸出不會出現這種行,我沒有把它當 finding。

我的臨時目錄 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/資源-sonnet` 已刪除。
