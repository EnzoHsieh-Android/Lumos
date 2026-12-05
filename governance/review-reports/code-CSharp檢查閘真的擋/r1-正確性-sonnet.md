severity: major

審查範圍:`r1-pkgA-lumos.patch` 逐 hunk 讀完,pkgB 測試只當上下文。我在本機用 `python3.14 scripts/test_lumos.py -k t_cs_gate` 跑了一次,145 項全過。另外用本機真的 dotnet 9.0.117 跑了 `lumos dotnet-sarif`。臨時目錄已用派工詞指定的字面指令刪掉。

## c1 沒有位置的編譯錯誤被 `_lint_sarif_claims` 靜默丟掉,閘判乾淨

severity: major
blocking: 是
引句:「                    loc = r["locations"][0]["physicalLocation"]」
file: `scripts/lumos:46440-46470`(patch 第 552 行起的 v2.1 分支與第 577 行的 `except (KeyError, IndexError): continue`)

失敗場景:
- 輸入是現在那一版:一個 `OutputType=Exe` 的專案,改動刪掉了 `Main`。
- Roslyn 對這種錯誤(CS5001)產生的報告結果沒有 `locations` 欄位。
- `_lint_sarif_claims` 走到 `r["locations"][0]` 丟 `KeyError`,被 `continue` 吞掉。這條結果既不進 `claims`,也不進連帶編譯錯誤(`cross`)。
- 該專案有報告,`n_sarif` 為 1,所以 `_lint_project_settle_ran` 把這條命令記成「跑過」。
- 結果:`new=[]`、`uncovered=[]`,狀態是 clean。編不過的提交被判沒有新增告警,與「連帶編譯錯誤照擋」的設計相反。
- 這條路徑是新增整專案命令才多出來的。檔案命令原本就有同樣的丟棄,但整專案閘的目的就是抓編譯錯誤。
- 我把這份報告餵給 `_lint_sarif_claims(d, root, skip_levels=("note","none"), split_suppressed=True)`,回傳 `[]`。

重現(真實 dotnet,可當場翻紅):
```
cd <空目錄> && cat > A.csproj   # Exe, net9.0
echo 'class Foo { }' > Foo.cs    # 沒有 Main
python3.14 /Users/enzo/harness/lumos-csharp-port/scripts/lumos dotnet-sarif --project A.csproj --out-dir <abs>/out1
```
- dotnet 自己印出 `error CS5001: Program does not contain a static 'Main' method...`,命令也是用 `--out-dir` 的報告資料夾收尾。
- `out1/A__net9.0__….sarif` 的 results 只有一筆:`{"ruleId":"CS5001","level":"error","message":{...}}`,沒有 `locations`。
- 把這份 sarif 餵給 `_lint_sarif_claims`,得到 `[]`。

建議:整專案路徑裡 `level=error` 且缺 `locations` 的結果不要丟。可以收成「專案層級錯誤」,用規則加訊息當身分,檔名記成報告所屬專案;或者至少記成環境類,讓閘不報乾淨。

測試為何抓不到:`t_cs_gate_*` 的假建置工具每條結果都帶 location,沒有「error 但沒位置」的案例。這個改壞(目前行為本身就是這個洞)不會讓任何測試變紅。

## 其餘逐項結論(判不成立或未能重現的,不列為 finding)

- **作者自報的等價改壞(`_lint_project_keep` 裡連帶錯誤的 `file=now` 換成 `file=rel`):成立。**
  - 走一遍:連帶錯誤分支的條件是「不在 `job["scan"]`、副檔名相同」。
  - `old2now` 只收 `pairs`(會掃的檔)。副檔名相同的 `pairs` 檔都在 `code_pairs`,也就都在 `scan`(`head_files` 取不到時除外,那種情況取不出來)。
  - 所以「不在 scan 卻在 `old2now`」實務上走不到。
- **作者自報 (a)、(b):**
  - (a) 宣告檔有格式問題就整支不跑。這會讓任何語言的推送都多一筆環境類而變成 `env-unavailable`,但只是自動放行、不擋,沒有資料損壞。
  - (b) 連帶編譯錯誤涵蓋沒掃的測試檔。我確認程式行為與自報一致。
- **`_lint_new_changed_files` 重構:** 我逐一核對 R/C、A、M、D 四種的位移與長度判斷,與原版等價,`deleted` 只多收舊路徑。
- **資源與中斷路徑:**
  - `_isolated_worktree` 例外路徑多的兩個 git 呼叫,`OSError` 已接。
  - `_lint_project_side` 的 `with _isolated_worktree` 在失敗與提早 return 時都由 `finally` 收掉。
  - `_lint_project_settle_ran` 的 `j["sides"]["head"]` 對活著的命令不會 `KeyError`:head 回 `None` 的路徑都先 `dead`。
- **實機驗證 `dotnet-sarif`:**
  - 兩個專案的方案各出一份報告與 `.covered`。涵蓋清單檔頭 BOM 由 `utf-8-sig` 處理。
  - 多目標框架專案只在被參考到的框架出報告,正常。
  - `#pragma warning disable` 的結果帶 `suppressions[{"kind":"inSource"}]`,被認成已抑制。
- **風險掃描新正則:**
  - `System.Threading.Tasks` 不再中。
  - `global using` 不中,`global using_count` 仍中。
  - `lock (` 仍中。
  - 沒找到會讓 Python 原本命中的案例變成漏判。

## pitfalls manifest(4 條,全為資源類 `open(`)

這 4 條都判誤報,因為每一處都是 `with open(...)`:
- `_lint_project_read`(行 46827)
- `_lint_project_covered`(行 47660)
- `_lint_project_run_one`(行 47708)
- `cmd_dotnet_sarif`(行 70533)

## 圖譜鏡頭

hook 這次沒附固定席筆記,派工詞也寫了鏡頭計算超時,所以沒有節點可逐條答。我沒有自己補算,只對照了設計計劃的方向。

## 角色卡

沒有附前端卡或後端卡,略過。
