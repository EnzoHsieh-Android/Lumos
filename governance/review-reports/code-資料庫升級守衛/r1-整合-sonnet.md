severity: minor
**整合審查結果(整合-sonnet)**:沒有找到 blocker 或 major,有 6 條 minor。推送前掛鉤、雲端範本、新專案登記、安裝與簽章清單這條鏈,照程式讀下來接得通。這是唯讀判讀,我沒跑測試、dotnet 或 lumos 的閘。

## 發現

**K1. 「忘了產升級檔」印出的指令,照跑可能撞牆**
severity: minor
blocking: 否
引句:「跑它印的 `dotnet ef migrations add <名字> --context <DbContext>`,看過內容再提交。」
file: `scripts/ef_guard.py:498`
依據: repro: 用 `python3.14 -B -I` 載入 `ef_guard.py`,讓啟動專案項目帶 `args=('--provider','Postgres')` 且欠一欄,直接呼叫 `Check._judge_owing(now, None)`
```
App.ShopDb 改了資料表,卻沒有產升級檔。還差:
      AddColumn Customer.Note
dotnet ef migrations add <名字> --context ShopDb
```
指令沒帶 `--project`、`--startup-project`,也沒帶 `-- --provider …`。
- **多專案版面**(升級檔在類別庫,啟動專案在別處):在 repo 根照貼,官方工具會找不到或分不出是哪個專案。
- **兩種資料庫**(S24 支援的設定):欠的是 Postgres,照貼卻會替預設那一種產一支空的升級檔,再推還是被擋。
- `owing()` 只按資料庫物件名彙總,丟掉了是哪個啟動專案項目欠的。
- 官方工具在這兩種情況的實際反應未能重現(本機不准跑 dotnet)。

**K2. README 把設定指到指令參考,那裡沒有這道**
severity: minor
blocking: 否
引句:「新開的 C# 專案預設開著資料庫升級那一項，其他要自己開。設定見 [指令參考](docs/指令參考.md)。」
file: `README.md:234`
依據: file: `docs/指令參考.md:173`
〈專案開關〉自稱「預設與值以這裡為準」,但整份檔查不到 `ef_guard`,`gate`、`budget_sec`、`projects` 都沒有。想開或想關的人照連結走過去找不到。同一段的 `contract_diff` 原本就沒列,這次又多一道。

**K3. 說明書對「什麼時候擋啟動專案」寫錯**
severity: minor
blocking: 否
引句:「有不只一個啟動專案、或啟動專案沒有用服務主機時,它會擋下、印出要貼的那一行 `projects`。」
file: `skills/csharp-idioms/ef-guard.md:9`
依據: file: `scripts/ef_guard.py:235`
- 程式只在 `hosted and not builds_host` 時擋:專案**有**主機套件,但程式裡找不到建立主機的呼叫。
- 完全沒用服務主機的主控台專案不會被這一條擋。
- 說明書也沒講,把那行 `projects` 貼進去,等於同意每次推送執行整支程式(只有擋下訊息有講)。讀說明書的人會以為貼上只是「指定專案」。

**K4. 計劃寫了要把建置秒數寫進家筆記,家筆記沒有**
severity: minor
blocking: 否
引句:「另量一個大型公開專案的冷建置秒數,寫進家筆記與說明頁。」
file: `docs/lumos-toolchain-knowledge/Projects/資料庫升級守衛_計劃.md:118`
依據: rule:Projects/資料庫升級守衛_計劃 〈範圍〉14
71 秒、65 秒只在 `skills/csharp-idioms/ef-guard.md`。`Systems/ef-guard.md` 搜「秒」是零筆。

**K5. S6 說「每一種判不出都擋」,有兩種沒有測試**
severity: minor
(依規則應屬 major;翻紅未能重現,降一級)
blocking: 否
引句:「當判不出(範圍 9 列的每一種),系統應擋下並講原因,不當成通過」
file: `scripts/lumos_tests/test_ef_guard.py:453`
依據: rule:Projects/資料庫升級守衛_計劃#S6
- 範圍 9 列了「git 查不到」和「工作樹開不起來」,`t_efg_undecided_blocks` 兩種都沒注入,整支測試檔也搜不到相關注入。淺複本那條分支(雲端少抓歷史)同樣沒有。
- 具體改壞方式:把 `_EfgHost.grep` 失敗時的 `raise` 改成 `return []`。推論是測試照綠,而真的遇到 git 失敗時會回「沒有要查的」放行。
- 我不准跑測試,這一步未能重現。

**K6. S14 有一句斷言永遠為真**
severity: minor
blocking: 否
引句:「當開新的 C# 專案,系統應寫好設定、總表有這一列」
file: `scripts/lumos_tests/test_ef_guard.py:880`
依據: file: `scripts/new_project.py:38`
斷言寫的是 `r["state"] != "開著"`,但狀態值是 `ran`、`never`、`inactive` 這類英文鍵,永遠不會等於「開著」。它標的「還沒推過所以不說查過了」沒有被驗到;總表若誤報成 `ran`,這支照過。該列存在與否另有 `name` 比對守著。

## 三個鏡頭的其餘結果
- **掛鉤與雲端**:掛鉤只放行離開碼 3。雲端範本的 `FROM`、完整 `GITHUB_REF`、完整歷史、.NET SDK 都齊。手冊給既有專案照貼的那段,首推與一般推送走得通。
- **安裝清單**:模組和讀取器都在安裝、移除、簽章清單與掛鉤豁免裡。掛鉤介面版本兩邊都是 3。
- **簽章基準**:`governance/anchor-baseline.json` 不在這份 diff 裡,也查不到新的兩支檔。推之前要走簽章,否則裁判簽名那道會擋(推論,我沒跑 `anchor verify`)。
- **既有測試調整**:沒有發現弄弱。`test_127` 拿掉的份數斷言,由 `test_124` 的「六份」接住。
- **條款對應**:計劃列出的每一條(S1–S24)都找得到同名的 `t_efg_*` 函式。覆蓋缺口見 K5、K6。S15 在本機沒有 .NET 9 時會直接返回,雲端上才強制。
- **固定席筆記**:這次派工沒有附任何節點,沒有要逐條判的。

## 證據包判讀
- 誤報: E19ab8421e987, E5fdddf0fa901 理由:兩處的檔案都用 `with` 開,讀取量有上限。
- 棧別五題(`py-*`):看到的部分是外部程序有截止時刻與收程序群組、讀取有上限,沒有新增並行或事件迴圈寫法,沒有另立發現。

總結:最高等級 minor

臨時目錄 `/tmp/lumos-seat-work/code-資料庫升級守衛/整合-sonnet` 已刪。repo 沒有改動;`git status` 只有原本就未追蹤的審查卷證資料夾。
