severity: clean

這輪我沒找到會做出錯行為的 finding。下面是三問的答覆、已驗主張的證據、固定席必答與未驗範圍。

## 三問

**① 原問題(建置其實失敗、閘卻判乾淨)的修復有行為證據嗎?有。**
- claim:編譯前失敗的建置錯誤會被合成進報告,新增的那一條會擋下。
- input:真 dotnet 9.0.117。專案同時目標 net9.0 與 net8.0,`BeforeTargets="CoreCompile"` 的 Exec 以 exit 3 失敗。
- expected:紀錄檔有那一條,合成報告有一條 MSB3073,指向 csproj 第 2 行,訊息去掉專案檔後綴。
- case_source:我自己做的真建置(不是作者的假 dotnet)。
- before:修前版(`7c46de2ee`)沒有 `-flp9` 與合成,我沒有另外跑它。
- after:實際輸出與 expected 一致。兩個目標框架的重複行被收成一條。因為一份編譯器報告都沒有,合成檔旁多了空的 `.covered`,離開碼回 2。
- comparison:修前缺修前實跑,留未判定。程式碼上修前沒有任何紀錄檔機制,所以這個症狀在修前必然存在。
- attribution:有證據的修復有效。

**② 正常、錯誤與相鄰呼叫路徑仍成立嗎?在我跑過的範圍內成立。**

| 路徑 | 輸入 | 結果 |
|---|---|---|
| 建置成功 | 單專案 net9.0 | 回 0。紀錄檔是空的(`ErrorsOnly` 沒有輸出 `0 Error(s)` 摘要),不寫合成檔,不會誤擋 |
| NuGet 失敗 | `PackageReference` 指向不存在的套件,輸出資料夾路徑含空白 | 紀錄檔行首的 `     1>` 節點前綴、`: error NU1101:`、有位置的合成都解析正確 |
| 閘端到端:新增編譯錯誤 | 現在版新增 `int x = ;`,雙目標框架 | `blocked`(兩份報告各報一條,條數重複只是外觀) |
| 閘端到端:兩邊相同的建置前錯誤 | Exec 命令字串含取出樹的絕對路徑 | 新增 0 條,`not-checked`,Foo.cs 列為沒涵蓋。路徑有被去掉,沒有誤擋 |
| 閘端到端:舊有編譯錯誤 | 起點就有 `Bad.cs` 編譯錯誤 | 兩邊相同時新增 0、`clean`。把它的行號下移,或另改別的檔,結果相同 |
| 紀錄行解析 | 15 種行(節點前綴、多目標框架後綴、`fatal error`、SDK 路徑在樹外、`CSC :`、`MSBUILD :`、含空白或冒號的路徑、`1 Error(s)`) | 都得到預期的位置或無位置。去重鍵 `(代號, 相對路徑, 行)` 與編譯器報告一致 |

另外,`python3.14 scripts/test_lumos.py -k t_cs_gate_` 跑完 264 項通過、0 失敗。

**③ 同一案例在修前、修後各是什麼結果?** 本輪沒有新 finding,所以沒有要比較的案例。

## 固定席必答

- **guard-kill、lumos-cli-read、bound-tests-gate、lumos-cli-lifecycle、design-loop 的 INVARIANT:** 不影響。本輪改的是 `cmd_dotnet_sarif` 與 `_dotnet_*` 一族、推送提醒行與 `_lint_project_*`,沒有碰這些合約的程式路徑。我只抽查,沒有逐條讀合約綁的測試。
- **pitfalls-code-loop、reversibility-governance-ledger、loop-convergence-recording 三個 RISK 節點:** 沒有可指向的新破壞,不影響。
- **殘留合約:** 圖譜鏡頭檔寫「殘留算不出來(時間預算用完)」。我沒有翻 `residual-index.json` 與 `docs/.governance-log.jsonl`,這項未判定。

## 已知而放行、我實測確認存在的行為(不新報)

- 兩邊相同的建置前失敗(例如機器沒網路)只會讓改到的檔被列為「沒檢查到」。閘沒有擋下,也沒有判乾淨,計劃已寫明。
- 只改 `.csproj`、沒有 `.cs` 時不會建置,狀態是 `no-files`。計劃已寫明。

## 未驗範圍

- 我沒有實跑方案篩選檔(.slnf)、使用者在額外參數裡覆寫 `-flp9`、建置被逾時砍到一半寫出的紀錄檔。
- 我沒有實跑多專案方案、其中一個專案在編譯前失敗而別的專案有報告的情況。這個症狀只由作者的假 dotnet 測試涵蓋,我沒有獨立重現。
- 我沒有跑警告當錯誤時 Roslyn 報告裡的 level 值。若它寫 `warning`,只會多合成一條,偏向多擋,不會漏擋。
- 沒有為「這次的報告比較」做修前版的行為實跑。

這是未判定,不是整體無回歸保證。我的臨時目錄已用字面指令刪除。
