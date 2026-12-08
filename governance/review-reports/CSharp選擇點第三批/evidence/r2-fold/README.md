# 設計審第二輪折入的卷證(2026-12-08)

對應的收貨紀錄是上兩層的 `r2-intake.md`;結論與數字整理在計劃〈排除條件〉、〈開工前硬門〉與驗證筆記〈第二輪修補後的重驗〉。這裡的列號都是現在的號。

| 檔 | 內容 |
|---|---|
| `arms-result.tsv` | 最終狀態的排除條件逐個改壞:每一列是一個子條件(列號、規則檔、它在規則裡的路徑、釘住它的樣本行、測試結果、判定) |
| `arms-before.txt` | 補樣本之前的列舉:423 個子條件裡 261 個沒有樣本行釘住 |
| `redfirst-selfcheck.txt` | 先紅的證據:最終的樣本配修補前的規則跑自檢,問題 67 個 |
| `repro-build.txt` | 換出來的壞法在 .NET 9 編不編得過(一般設定與嚴格設定),定 `Math` 引數排除的界線用 |
| `hits-diff-r2.txt` | 818 支檔的語料上,舊規則包、第二輪修補前、修補後的搶行與命中比對 |
| `probe-pick-diff-r2.txt` | 第一輪的探針(主探針與 EF 組)上修補前後重挑一次的逐行差異 |
| `loop-before-ck.stdout.txt`、`loop-before-points.txt` | 用修補前的規則實跑七個迴圈形狀(一個跑到逾時上限、六個殺掉) |
| `probe-r2.tar.gz` | 第二輪的小探針原始碼(一支 `R2.cs` 25 個標記行、27 支測試) |
| `r2-probe-summary.txt`、`ck-r2g-after.stdout.txt`、`ck-r2s-after.stdout.txt`、`ledger-r2g-after.jsonl`、`ledger-r2s-after.jsonl` | 小探針用最終規則實跑(一般設定與嚴格變體)的逐行彙總、引擎輸出、治理帳 |
| `perf.txt` | 深層輸入的掃描成本重量、兩種沒修的平方成長、存活壞法的單價 |
| `scan-ledger.py.txt`、`scan-ledger-fake-run.txt` | 撤除判讀用的掃帳腳本與假資料試跑 |
| `tools/` | 這一輪用的腳本的文字副本(本機路徑已換成 `<實驗目錄>`、`<工作樹>` 這類佔位字) |

## 排除條件怎麼列舉、怎麼改壞

條款 S11(`t_cs_choice_b3_exclusion_arms`)紅了、或改了第三批任何一條規則之後,要重做這一段。

1. **列舉**:`tools/arms.py.txt list <規則包根>`。讀 `rules-choice/` 三支規則檔裡 `CS-76` 到 `CS-120` 的 `rule` 與 `constraints`,每個 `not`、`any` 與 `all` 清單的每一項、每個正則的每個選項(`(a|b)` 的每一邊、後面接 `?` 的群組、短字元集的每個字元;只管空白與換行寫法的不算)各算一個子條件;把它拿掉之後規則檔內容相同的併成一個。每個子條件用語法樹工具只跑那一條規則掃樣本 `choice-batch3.cs`,看哪些標記行翻面;沒有任何一行翻面的印「沒釘」。
2. **補樣本**:替每個沒釘的子條件在樣本加一行只靠它決定挑不挑的程式,標上 `HIT` 或 `MISS`,再列舉一次到沒有「沒釘」為止。拿掉之後行為完全不變的(多寫的條件)從規則刪掉,不是補樣本。
3. **逐個改壞**:`tools/arms.py.txt emit <規則包根> arms.json` 之後 `tools/mut_run.py.txt arms.json arms-result.tsv 6`。每個子條件在工作樹的副本上換成改壞版、跑 `python3.14 scripts/test_lumos.py -k cs_choice_b3`、還原;判定欄「紅」是指條款 S10、S11 以外有斷言紅(S11 一定紅,因為規則段雜湊變了;要看的是別的條款有沒有抓到)。全部要是「紅」。
4. **更新釘值**:`tools/gen_arms_table.py.txt` 重產測試檔裡的 `_CSC_ARMS` 與 `_CSC_ARMS_TOTAL`,把新的 `arms-result.tsv` 存回這裡。

腳本裡寫死了當時的實驗目錄與工作樹位置,拿來用之前先改成自己的路徑。
