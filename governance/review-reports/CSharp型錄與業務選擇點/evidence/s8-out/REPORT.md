# 範圍 8「前半合併後的開工核對」(條款 S14)結果

日期 2026-12-07。結論:S14 每一項都過,沒有不符。(執行代理寫檔被擋,本檔由編排者照它回覆的報告全文存下。)

## 跑法
- 引擎:分支 csharp-l2b-design 頭 `a710672c1`,在分離 HEAD 的獨立工作樹裡跑;跑完工作樹乾淨,已 `worktree remove --force` 拆掉。
- ast-grep:0.51.2 用 `/opt/homebrew/bin/ast-grep`;0.51.1 在 python3.14 venv 裡 `pip install ast-grep-cli==0.51.1`(跟 CI 同一個來源),跑時 venv 的 bin 放 PATH 最前面。.NET SDK 9.0.117。
- choice 指令都帶 `LUMOS_CHOICE_SINCE_CSHARP=2026-12-01`:引擎的 `_CHOICE_SINCE_CSHARP="2026-12-08"` 比當天晚,不覆寫就不看 C#。
- 探針從卷證 bundle clone,9 個 HEAD 都跟 INDEX.tsv 相同。`pts/` 是給挑法用的乾淨 clone,choice-points 帶 INDEX.tsv 原範圍;`ck/` 是給 choice-kill 用的 clone,先一次提交「nuget.config 換成 `<clear/>` 加 nuget.org,並清空治理帳」,提交後 status 0 行、帳 0 位元組,範圍帶 A..新 HEAD。dotnet 指令都帶 MSBUILDDISABLENODEREUSE=1、DOTNET_CLI_USE_MSBUILD_SERVER=0、UseSharedCompilation=false。
- 比對腳本照搬卷證 w69 的 `tools/*.py.txt`,只換路徑。

## 判準逐項
| # | 判準 | 結果 | 數字 | 輸出 |
|---|---|---|---|---|
| 1 | 230 行逐字相同 | 過 | 230/230;沒有壞法的 11 行也相同(241=230+11);其他不同 0、多出 0 | picks-compare-s8.txt;sg0512/ |
| 2 | 12 行列出去向 | 已列 | biz 5、demo 5、edge 2(見下) | 同上 |
| 3 | 自檢 69 列、問題 0 個 | 過 | 69 列、乾節點 3、問題 0,rc=0 | sg0512/selfcheck.txt |
| 4 | 四組子集 0 紅 | 過 | cs_choice 941/0、catalog 474/0、rulepack 525/0、choice_tables 21/0 | sg0512/subsets.txt |
| 5 | 62 行判定與殺手同 w44 | 過 | 62/62,多出 0;殺掉 49、存活 6(biz 3、cf 1、res 2)、編不過 7(cf) | rerun-compare-s8.txt;ck-*;ledger-* |
| 6 | 每趟印「已有有效處置 0 行」 | 過 | 6 趟都是 0 行;res3 沒有選擇點(同 w69) | ck-*.stdout.txt |
| 7 | 0.51.1 與 0.51.2 相同 | 過 | 自檢相同;points 只差版本號那一行;picks jsonl 0 行差異;0.51.1 對 w44 也是 241/12/0 | sg0511/、sg0511-vs-sg0512.txt、picks-compare-s8-sg0511.txt |

## 12 行去向(跟 w69 相同)
- biz `Model.cs` 第 42(CS-66)、45(CS-49)、47(CS-69)、49(CS-70)、51(CS-71)行:沒有選擇點。
- demo `Demo.cs` 第 79(CS-69)、102(CS-66)、173(CS-70)、174(CS-71)、175(CS-49)行:改挑 CS-15 刪整句。
- edge `Edge.cs` 第 72 行(CS-66):沒有選擇點。
- edge `Edge.cs` 第 82 行(CS-69):改挑 CS-15,刪同一行的 `Log();`。

## choice-kill 每趟
| 探針 | 行數 | 額外參數 | rc | 秒數 | 殺掉/存活/跑不出 |
|---|---|---|---|---|---|
| auth | 2 | — | 0 | 82 | 2/0/0 |
| biz | 34 | --max-mutants 40 --max-seconds 5400 | 1 | 1707 | 31/3/0 |
| biz2 | 2 | — | 0 | 108 | 2/0/0 |
| cf | 9 | — | 2 | 213 | 1/1/7 |
| res | 12 | — | 1 | 363 | 10/2/0 |
| res2 | 3 | — | 0 | 236 | 3/0/0 |

離開碼跟 w69 全部相同。

## 跟 w69(7b7b99b6d)比
- 9 支 points 與 9 支 picks 輸出跟卷證 w69-out 同名檔 0 行差異;62 行比對檔去掉統計行(只差秒數)後 0 行差異。rebase 前後挑法與判定都沒變。

## 不符
無。

## 附註
- 0.51.1 上沒重跑四組子集(S14 沒要求,w69 有多跑)。
