# 代碼審第一輪折入的卷證(2026-12-09)

對應的收貨紀錄是上兩層的 `r1-intake.md`;結論與數字整理在計劃〈排除條件〉「代碼審第一輪改的排除」、〈實務隱患〉與驗證筆記〈代碼審第一輪修補後的重驗〉。列舉與逐個改壞的做法同設計審第二輪,步驟寫在 `governance/review-reports/CSharp選擇點第三批/evidence/r2-fold/README.md`。

| 檔 | 內容 |
|---|---|
| `arms-result.tsv` | 最終狀態的排除條件逐個改壞(543 個):列號、規則檔、它在規則裡的路徑、釘住它的樣本行、測試結果、判定。現在的規則對這一份 |
| `redfirst-selfcheck.txt` | 先紅的證據:加了新樣本行、規則還沒改的時候跑自檢,問題 77 個 |
| `math-build.txt` | `Math` 引數裡換成整數兄弟之後編不編得過(.NET 9,50 個形狀),定排除的界線用;檔尾是 `CS-84` 到 `CS-87` 的壞法在沒有 `using System;` 的檔編不過的那一次 |
| `indexof-run.txt` | `IndexOf` 與 `LastIndexOf` 在存在性檢查上等不等價(.NET 9 實跑 62 組) |
| `probe-hits-before-after.txt` | 樣本檔逐行:修補前與修補後的規則各掃一次的命中對照(既有的 729 行相同;新加的行逐行列);檔尾附樣本外另掃的七行 |
| `corpus-cmp.txt` | 兩個公開專案(801 支檔)上修補前後的規則層命中與引擎每行挑的列比對 |
| `perf.txt` | 三段:重現兩種平方成長、逐一拿掉條件找成因、改到的規則各一個最壞輸入修補前後 |
| `probe-c1.tar.gz` | 這一輪的小探針原始碼(一支 `C1.cs` 14 個標記行、14 支測試) |
| `c1-probe-summary.txt`、`points-c1g-after.txt`、`ck-c1g-after.stdout.txt`、`ck-c1s-after.stdout.txt`、`ledger-c1g-after.jsonl`、`ledger-c1s-after.jsonl` | 小探針用最終規則實跑(`c1g` 一般設定、`c1s` 嚴格變體)的逐行彙總、引擎挑的列、引擎輸出、治理帳 |
| `tools/` | 這一輪用的腳本的文字副本(本機路徑已換成 `<實驗目錄>`、`<工作樹>` 這類佔位字)。`patch_rules.py.txt`、`add_samples.py.txt` 是套規則改動與產生樣本行用的一次性腳本,留著對照改了什麼;其餘同設計審第二輪的同名腳本(路徑與這一輪的輸入不同) |

`perf.txt` 第二段「逐一拿掉條件」是把 `CS-82` 的規則抽成單一規則檔、刪掉 `all` 清單的某幾項再用語法樹工具單跑,沒有另存腳本。
