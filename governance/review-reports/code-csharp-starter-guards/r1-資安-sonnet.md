severity: minor

### F1 必中壞程式的資料夾與檔案會跟著捷徑走,能覆寫專案外的檔
severity: minor
blocking: 否
引句:「d = os.path.join(run.root, os.path.dirname(rel), ".lumos-probe")」
file: `scripts/lumos:76597`
依據: repro: 假的 `dotnet`(只回版本與屬性,不執行任何專案程式)+ 臨時 repo,提交一個捷徑 `a/Api/.lumos-probe/Probe.cs` 指到 repo 外的 `victim/notes.txt`(原內容 `ORIGINAL user file`),跑 `lumos dotnet-checks --diff <空樹>..HEAD --repo <臨時 repo>`,再看 victim
```
rc=3
---
// lumos 放的必中壞程式:每一行都該被抓到,用完就刪
using System;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
```

1. 誰:repo 的作者或貢獻者。
2. 入口:提交進版本庫的捷徑,檔案本身或整個 `.lumos-probe` 資料夾指向別處。
3. 送什麼:指到使用者某支檔的捷徑。`_dc_probe` 用 `makedirs(exist_ok=True)` 加 `open(..., "w")`,兩步都跟著捷徑走,也沒有先看那裡是不是已經有東西。
4. 拿到什麼:那支檔被整支換成固定的 C# 內容(上面的重現已確認)。同名的 `Probe.csproj` 同理。
5. 列為這個等級的理由:同一次檢查本來就會用 `dotnet restore` 與 `build` 執行這份 repo 的程式,攻擊者沒有多拿到能力,這裡只是少一層保護。
6. 修法方向:`.lumos-probe` 已經存在(含捷徑)就記成沒查到,或改用工作樹裡新開的隨機名資料夾。

### F2 守門測試的放行鑰匙不分專案,放行一個會連同名的另一個一起放掉
severity: minor
blocking: 否
引句:「key = "api:涵蓋:" + os.path.splitext(os.path.basename(rel))[0]」
file: `scripts/lumos:76674`
依據: repro: 同一個臨時 repo,放 `a/Api/Api.csproj` 與 `b/Api/Api.csproj` 兩個網站專案、都沒有守門測試;放行檔只有一筆 `api:涵蓋:Api`,理由寫明只給 a
```
沒查到(10 項;不是「沒有問題」):
  (10 項全是 a、b 的必中壞程式;兩個專案都沒有出現「沒有自己的一份守門測試」)
放行中(1 筆):
  - api:涵蓋:Api:only meant for project a here
```

1. 誰:使用者本人或照常操作的 AI。
2. 入口:照擋下訊息貼放行指令。
3. 送什麼:替其中一個專案放行 `api:涵蓋:Api`。
4. 拿到什麼:另一個同名的網站專案(含之後才新增的)沒有守門測試也不再被點名。它的端點有沒有要登入、有沒有把資料表整列送出去,都沒人查。
5. 同族:`api:公開:<方法 路徑>` 等鑰匙也不含專案名,見 `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:147`。多網站專案的 repo 裡,A 放行 `POST /login` 公開,B 的同名端點會一起放行。這一半只讀過程式,沒有實跑(不准跑 `dotnet`)。
6. 緩解:放行清單每次推送都會印出來,但看不出它蓋到幾個專案。
7. 修法方向:鑰匙帶專案的相對路徑。

## 逐類結果

- **① 提示注入**:已看,沒有另立發現。
  - 外來文字(路由、套件名、建置錯誤行、放行理由)印出前都過 `_out_clean` 收成一行。
  - 放行指令每一段都過 `_lint_waive_part` 再 `shlex.quote`。
  - 公告查詢固定走官方來源。
  - 建置與測試訊息仍是專案可控的一行文字,能寫這行的人本來就能執行程式。
- **② 讀寫與執行越界**:除 F1 外沒有發現。
  - 掛鉤兩段呼叫的變數都有引號。
  - `dotnet` 的路徑拒收解到 repo 裡的。
  - 專案檔路徑進 shell 前都加引號。
  - 起始檔寫入沿用 `_put`,擋指到專案外的捷徑。
  - 雲端片段沒有新增外部動作,也沒有改權限(範本維持 `contents: read`)。
  - 起始檔裡沒有密鑰或信箱。
  - `.gitignore` 範本只列建置產物,沒看到會讓照做的人直接公開東西的路徑。
  - 兩道檢查會執行被推那一版的專案程式,已列進 `RUNS_PROJECT`,說明末尾會提醒。
- **③ 一步意外走過的守衛**:除 F2 外沒有發現。
  - 中斷訊號回 128 以上,掛鉤整支停下。
  - `--ci` 不認略過環境變數。
  - 設定取三版裡最嚴的。
  - 本機「沒查到就放行、雲端才擋」是計劃明寫的行為,不報。

## 固定席節點

- **`bound-tests-gate`、`guard-kill`**:合約講的是合約測試閘與 `guard kill` 的離開碼和輸出,這次只在掛鉤裡多插兩道閘,沒有改到那兩條路。不影響。
- **`lumos-cli-lifecycle`**:這次沒有改 CLAUDE.md 注入區的覆蓋邏輯(讀改動範圍判的,沒有跑測試)。不影響。
- **`lumos-cli-read`、`測試假綠形態`**:沒有改 `search` 的過濾;測試品質歸別席。不影響我這一面。
- **`code-loop守衛main-direct盲區`、`測試執行器`、`pitfalls-code-loop`,以及其餘只列名的節點**:資安面沒有看到受影響之處。只列名的那些我沒有逐篇打開。

## 證據包

誤報: Ebcfc45369866, E29f3b3239ff3 理由:兩處的 `open` 都包在 `with` 裡,離開區塊就關檔(`_dn_read` 與 `_dc_probe`)。第二處另有捷徑問題,見 F1,跟資源釋放無關。

秘密掃描有 1 支檔因太大或讀不到沒看,證據包沒寫是哪一支,我沒有另外查。

我只動了自己的臨時目錄,做完已刪;版本庫的 `git status` 跟開始時一樣。最高等級見第一行。
