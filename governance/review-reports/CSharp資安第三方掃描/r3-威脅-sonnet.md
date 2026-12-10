severity: major

整體判斷:各節都讀過。已查證成立 2 條 major,另有 1 條 major(F3)、3 條 minor(F4、F5、F6)。我另外實跑了 CodeQL,想看 `.cshtml` 和 PageModel 的覆蓋範圍,但只拿到環境不足的雜訊,沒有結論,所以不列。所有實驗都在我自己的臨時目錄做,已用字面指令刪除。

### F1 gitleaks 與 NuGet 的「正向對照」腳本,遇到殘留目錄時會把假權杖提交進使用者的真 repo
severity: major
blocking: 是。照字面做,一次中斷後的重跑會往真 repo 寫入並提交東西,還會讓對照假通過。

- 位置:技能檔〈秘密掃描〉的正向對照那段,以及〈套件弱點稽核〉對照步驟 1 的 `git worktree add --detach ../audit-control`。
- 問題:對照腳本是分行寫的,沒有 `set -e`,也沒有「目錄已存在就停」的檢查。
  - 第一行 `git clone -q . ../leak-control && cd ../leak-control` 在 `../leak-control` 已存在且非空時會失敗。這種殘留很容易出現,因為清理那行 `rm -rf` 只有在前面全部成功才會跑,上一次被打斷就會留下目錄。
  - clone 失敗後,後面的 `printf … > leak-control-sample.txt`、`git add`、`git commit -qm control` 全都在使用者的真 repo 裡執行。
  - 接著 gitleaks 掃的是真 repo 的 HEAD,它「中了」,於是對照假通過。
  - 最後 `cd .. && rm -rf leak-control` 把工作目錄移出 repo。
- 實跑佐證:我照文件原樣建了一個預先存在 `../leak-control` 的 repo 來跑。結果真 repo 的 `git log` 多出一筆 `control` 提交,裡面是 `ghp_…` 假權杖;gitleaks 輸出 `leaks found: 1`,看起來像對照成功。之後每次整段歷史掃描都會永久報這一筆。文件又規定命中要「當成已外洩、換鑰匙」,專案會被這個假命中誤導。
- NuGet 那段是同一類:`git worktree add --detach ../audit-control` 在目錄已存在時回 `fatal: already exists`(rc=128),`git worktree remove --force` 也回 `not a working tree`。
  - 這時後面「加樣本套件、不帶 `--locked-mode` 還原」都會作用在真工作樹。
  - 這會改寫真的 `packages.lock.json`,並留下 `Azure.Identity` 1.10.4 的樣本行。
  - 這一半我只實跑了 worktree 失敗的兩步,「改寫真鎖檔」是從文件步驟推出來的,沒實跑。
- 建議:腳本開頭加 `set -e`,或先 `test ! -e ../leak-control`、改用 `mktemp -d` 產唯一目錄,並且在 `cd` 成功後才寫檔。
- file: `skills/csharp-idioms/SKILL.md:373-384`(秘密掃描對照),`skills/csharp-idioms/SKILL.md:205-210`(NuGet 對照步驟)。

### F2 「之後只掃新進來的提交」那道,看不到沒併進終點的分支,曾經推上遠端的密鑰永遠不會被報
severity: major
blocking: 是。專案照做每項打勾後,仍有一條密鑰外洩路沒人顧,文件沒講。

- 位置:技能檔〈秘密掃描〉第二道指令 `--log-opts="-m <上次掃到的提交>..<終點提交>"`。
- 問題:`A..B` 只含 B 的祖先提交。以下三種情況,密鑰在遠端是公開可讀的,但增量掃描都看不到:
  - 功能分支或 PR 分支推上遠端但從沒合併。
  - 分支上先提交密鑰、再提交刪除,然後 squash 合併。
  - 分支合併後被刪除,但遠端 PR 的 ref 還在。
- 文件只教「第一次用 `--all`」,之後都走範圍;〈實測過的專案形狀〉只有「單一分支的小 repo」。文件沒講「增量掃描不涵蓋其他分支」,也沒教定期補一次 `--all`。
- 實跑佐證:`main` 加一個含 `ghp_` 的 `feat` 分支,該分支先提交後刪除密鑰,再 squash 到 `main`。
  - 帶 `-m <c1>..main` 的掃描:`1 commits scanned … no leaks found`,結束碼 0。
  - 同一個 repo 用 `--all -m`:`3 commits scanned`、`leaks found: 1`,指紋是 `37d3d40…:s.txt:github-pat:2`。
- 建議:增量那道改成每個遠端分支各掃(或用 `--all` 加排除已掃過的 `^<上次>`),並註明未合併分支與 PR ref 是缺口。

### F3 提交進 repo 的 CodeQL SARIF 會公開閘不看的、未修的真實命中
severity: major
blocking: 是。⚠ 公開的機制是我讀程式與文件推出來的,我沒有在含未宣告規則命中的樣本上實跑 CodeQL。

- 位置:〈污點分析(CodeQL)當資安證據〉的〈登記怎麼填〉與〈這份證據沒涵蓋什麼〉。
- 問題:文件承認「沒宣告的規則命中只在 SARIF 裡、閘不看、沒人要簽」。但閘只讀已提交進樹上的檔案(`if path not in self.files: return None, "missing"`),所以要登記就必須把整份 SARIF 提交。
- CodeQL 的授權只開給開源專案,而開源專案通常是公開 repo。結果是專案照做就會把命令注入、XSS、反序列化這些尚未修的命中位置,和校準樣本一起公開。
- 文件沒有叫人先讀過再提交,也沒有叫人過濾。
- file: `scripts/lumos:10359-10361`。

### F4 OSV 報告含本機絕對路徑,文件又要求每 14 天提交一次
severity: minor
blocking: 否。內容是路徑與使用者名稱,不是密鑰。

- 位置:〈相依套件弱點掃描當資安證據〉的「掃兩份輸出」與「每 14 天重掃並提交」。
- 實跑佐證:OSV-Scanner 2.5.1 的 SARIF 含 `"uri": "file:///tmp/.../packages.lock.json"`,JSON 含 `"path": "/tmp/.../packages.lock.json"`。在開發者本機跑就會把家目錄與使用者名稱帶進版控。
- 文件只對破壞測試的收據寫了這個警告(「收據…有這台機器的絕對路徑」),OSV 這邊沒寫。
- 順帶:「放行用指紋」那條叫人用 `-v` 取指紋,沒有再提醒帶 `--redact`。我實測 `-v` 不帶 `--redact` 會把 `Secret: ghp_…` 原文印到終端或 CI 記錄。這跟前面「一律帶 `--redact`」那條矛盾。

### F5 NuGet 對照用 `git worktree add` 取 HEAD,測的不是剛改的未提交設定
severity: minor
blocking: 否。結果是誤判成沒看,或用 HEAD 的舊設定假通過,不會直接外洩。

- 位置:〈套件弱點稽核〉對照步驟 1。
- 問題:文件的順序是「先改 `Directory.Build.props`、再用對照確認」。但 `git worktree add --detach` 檢出的是 HEAD,不帶尚未提交的改動。
- 秘密掃描那段已經寫了「設定檔還沒提交時,自己複製一份進複本」,NuGet 這段沒有。

### F6 〈個資與外洩〉七條路的表漏了「個資本身被放進版控」
severity: minor
blocking: 否。文件沒有宣稱涵蓋這條路,但那張表是以「每條路現在誰在顧」自居。

- 位置:〈個資與外洩〉開頭的對照表,與〈秘密掃描〉的「抓得到什麼」。
- 問題:種子資料、測試固定資料、匯出檔、資料庫傾印裡的真實信箱與身分證字號,gitleaks 的規則(權杖、金鑰)不看,OSV、CodeQL 與 T2 也都不看。
- 這是公開 repo 上常見的外洩路,表裡沒列,也沒寫「沒人顧」。

### 逐項查證的小結

| 項目 | 結果 |
|---|---|
| 「專案自己核可工具」AI 能不能替專案寫成已核可 | 文件已誠實寫「這一步沒有機器擋」,閘只驗決策存在、沒被作廢。不新增 finding。 |
| 〈記錄檔遮罩〉在什麼寫法下不生效 | 一般寫法、`[LogProperties]` 攤開、框架自己寫的請求記錄、例外訊息都已誠實寫明。無新增。 |
| 回應不多給欄位 | 輸出型別的 `From()` 明列欄位,能擋住實體新加欄位;巢狀一層漏掉已列在〈常見的坑〉。無新增。 |
| T2 的寫入、刪除、列表、夾帶 | OWN02、OWN03、OWN04、OWN05 都有。匯出、搜尋、批次、PATCH 在文件的「沒試過的」裡誠實列出。無新增。 |
| 破壞測試的三階段會改壞正式碼 | 文件已寫備份與接手還原,屬誠實的人工防護,不列。 |
| CodeQL 的 `.cshtml`、產生碼、`--build-mode=none` 盲區 | 我實跑時環境缺 SDK,0 筆結果加上幾百筆通知,無法判定。這是我的環境問題,不是證據,所以不列。 |

最嚴重 severity 是 major,blocking 共 3 條(F1、F2、F3)。

主要相關檔案:
- `/Users/enzo/harness/lumos-csharp-sec-tools/skills/csharp-idioms/SKILL.md`
- `/Users/enzo/harness/lumos-csharp-sec-tools/skills/csharp-idioms/test-templates.md`
- `/Users/enzo/harness/lumos-csharp-sec-tools/scripts/lumos`
