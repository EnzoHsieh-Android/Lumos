# code-CSharp資安第三方掃描-std 第二輪收貨紀錄

這一輪專驗第一輪之後的修補。兩席:正確性、架構對齊。六條全折,沒有放行。

## 發現與去向

| 編號 | 席 | 等級 | 一句 | 去向 |
|---|---|---|---|---|
| h1 | 正確性 | major | 相依掃描區塊加了「先回 repo 根」之後,根目錄沒有專案檔的雙專案範例還原會以 MSB1003 失敗,後面照掃(修補引入) | 折:區塊改成子殼層、失敗即停、照鎖檔清單逐個專案資料夾還原 |
| h2 | 正確性 | major | 回根那一行只釘了說明文字、指令本身拿掉測試照綠 | 折:區塊每一道防呆各自釘在指令行上 |
| h3 | 正確性 | minor | 取不到 repo 根時 cd 空字串、靜默留在原地 | 折:先把根取進變數(失敗即停)再過去 |
| b1 | 架構對齊 | minor | 字樣表的註解標題被新項目隔開 | 折:挪回各自標題下 |
| b2 | 架構對齊 | minor | 連結檢查訊息還寫兩支,迴圈已掃四支 | 折:改訊息 |
| b3 | 架構對齊 | minor | 三句(沒裝工具算沒掃、輸出型別漏一層、錯誤回應是另一條路)刪了測試照綠 | 折:各補一條字樣檢查 |

## 機械重現

- h1:HIT。臨時 repo(Api、Worker 兩個專案、根目錄沒有專案檔)在根目錄跑 `dotnet restore --locked-mode` 得 MSB1003(席報告的重現,編排者另在自己的臨時 repo 走新區塊驗修法)。修後的區塊原文從文件抽出、與實跑的那份逐字相同;從 `Worker/` 底下用 zsh 與 bash 各貼一次:兩支鎖檔都還原、兩份報告落在 repo 根、兩道結束碼都印出 0、JSON 裡數得到 1 個套件。壞情境:鎖檔過期(專案檔加了套件沒還原)時 NU1004、整段結束碼 1、兩道掃描都沒跑(zsh、bash 各一次);不在 git repo 裡時結束碼 128、後面沒跑。
- h2、h3:HIT。修後對區塊逐道改壞(拿掉 set -eu、改回 cd 命令替換、拿掉 cd、還原改回根目錄一行、拿掉 set +e、兩道 echo 各拿掉、拿掉結尾括號),`-k dependency_scan_evidence` 每次都紅(1 到 3 條)。
- b1、b2:HIT(讀原檔即見)。
- b3:HIT。三句各刪一次,修後 `-k dependency_scan_evidence`、`-k privacy_section` 各 1 紅。
- 另外五句說明的粗體字樣各刪一次也都紅。還原後 `-k csharp_idioms` 874 過。
- 沒驗的一處:列舉鎖檔那一行放在關掉失敗即停之前或之後行為相同,沒有對它做改壞。

## 先查世界

- PRIOR-ART:(h1、h3)整段貼上的殼層腳本怎麼不在前一步失敗時往下跑——同一份文件另外兩個對照區塊在設計審第三輪已換成「子殼層、set -eu、先把 repo 根取進變數再 cd」這個形狀(取進變數是因為命令替換失敗時 cd 空字串不報錯:POSIX 規定 cd 沒有運算元或空字串的行為由實作決定,zsh 與 bash 都留在原地);這一塊上一輪只加了一行 cd、沒照同一形狀。採用:三個區塊同形。set -e 遇到管線裡 while 迴圈失敗時的行為兩種殼層不同(bash 在子殼層、zsh 在目前殼層),用實跑確認兩邊都會停。https://pubs.opengroup.org/onlinepubs/9699919799/utilities/cd.html 、https://www.gnu.org/software/bash/manual/html_node/The-Set-Builtin.html
- PRIOR-ART:(h1)根目錄沒有專案檔時怎麼還原——dotnet restore 官方文件:不給專案或方案檔時在目前資料夾找,找不到就報錯;可以給資料夾路徑。採用:照鎖檔清單逐個資料夾還原,不要求專案有方案檔。https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-restore
- 方向:對 — 相依掃描的有弱點結束碼是 1(OSV-Scanner 官方文件),不能整段都失敗即停;做法是還原階段失敗即停、掃描階段改成逐道印結束碼由人照表判,跟官方對結束碼的定義一致。https://google.github.io/osv-scanner/output/#return-codes 、https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-restore
- PRIOR-ART:(h2、b3)同第一輪:硬性規定釘在指令行或整句上,逐道改壞驗紅。這一輪把釘子從說明文字移到指令本身。
