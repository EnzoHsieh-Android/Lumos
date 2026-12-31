severity: major

### F1 既有專案照文件把兩道閘打開後,雲端不會跑它們,手冊也沒教要加哪兩步
severity: major
blocking: 是
引句:「Limits: if something could not be checked, the local push says so and continues, while CI fails.」
file: `skills/lumos-project-notes/commands/07-安裝維運.md:8`
依據: repro: `grep -rn 'csharp-starter' skills docs/指令參考.md README.md; grep -n '依序接' skills/lumos-project-notes/commands/07-安裝維運.md`
```
第一條:0 筆
第二條:只有第 8 行,寫「依序接 head.yml、技術棧那段(csharp.yml、kotlin.yml)、tail.yml」
```
1. 有一個既有的 C# 專案。照 README 或 security.md,在 `.lumos/config.json` 把 `vuln_scan.gate`、`dotnet_checks.gate` 設成 block。
2. 它的 `ci.yml` 歸專案,lumos 不會再改。`init --new` 只有在這次真的寫了起始檔時,才會點名缺的兩步(`new_project.py` 的 `_write_ci`,`more = "" if cx.no_starter`)。
3. 要自己併的話,手冊那一列沒有列 `csharp-starter.yml`。06 手冊只說「雲端帶 `--ci` 會紅」,沒說要自己把這兩步加進去。
4. 本機沒查到時回 3 並放行,雲端又沒有這兩步,等於兩邊都放過。這正是計劃 Q3、Q7 要擋的情況。
5. 總表的「雲端檢查」那一列也不看這兩步(`_CI_STEPS` 沒有它們),所以不會提醒。

### F2 起始檔已經寫好後重跑一次,訊息說兩道檢查沒開,實際上是開的
severity: minor
blocking: 否
引句:「C# 起始檔一支都沒寫,套件漏洞與守門測試兩道檢查也沒開」
file: `scripts/new_project.py:154`
依據: repro: 空資料夾先跑 `init --stack csharp --no-hooks`,再跑 `init --new --stack csharp --no-hooks`,然後看 config
```
· .lumos/config.json 已經齊了,沒動
· C# 起始檔一支都沒寫,套件漏洞與守門測試兩道檢查也沒開:專案已經有程式檔。…
"vuln_scan": { "gate": "block" },
"dotnet_checks": { "gate": "block" }
```
1. 使用者照其他訊息的「修好再跑一次」重跑。
2. `_no_starter` 因為已經有程式檔而回原因,`_write_starter` 就斷言兩道閘沒開,沒有去讀現有設定。
3. 使用者以為沒開,推送時卻被擋;或照訊息再手動抄一次起始檔。

### F3 `.gitignore` 用常見的 `[Bb]in/` 寫法時,會誤報建置產物會被提交
severity: minor
blocking: 否
引句:「lack = [x for x in ("bin/", "obj/") if x not in cx.read(".gitignore")]」
file: `scripts/new_project.py:158`
依據: repro: `python3.14 -c "print([x for x in ('bin/','obj/') if x not in '[Bb]in/\n[Oo]bj/\n'])"`
```
['bin/', 'obj/']
```
1. 開遠端專案時勾了 Visual Studio 的 `.gitignore`。該範本寫的是 `[Bb]in/`、`[Oo]bj/`(這是我對該範本的認知,這次沒上網核對)。
2. 這支檔是字串包含比對,所以會印「.gitignore 裡沒有 bin/、obj/」。
3. 實際上兩個資料夾都有被忽略。

### F4 README 叫人去指令參考查設定,那份沒有這兩道閘的設定
severity: minor
blocking: 否
引句:「前後兩項要專案自己開；C# 那一項從空專案開始就是開的，既有專案要自己開。」
file: `README.md:234`
依據: file: `docs/指令參考.md:175`
1. 中文讀者有一個既有專案,照「設定見 指令參考」去查。
2. 指令參考裡只在「會執行專案程式碼」的兩行提到 `dotnet-checks`、`vuln-scan`,沒有 `vuln_scan.gate`、`dotnet_checks.gate`,也沒有守門測試要放哪裡。
3. 中文 README 這段也沒寫設定名;英文 README 有寫。

### F5 README 說起始專案第一次推送會過,沒裝 ast-grep 的機器會被擋
severity: minor
blocking: 否
引句:「writes a small web app and test project that build and pass their first push」
file: `docs/lumos-toolchain-knowledge/Verification/2026-12-30_CSharp新專案起點實跑.md:33`
依據: file: `docs/lumos-toolchain-knowledge/Verification/2026-12-30_CSharp新專案起點實跑.md:33`
1. 新機器照 README 在空資料夾跑 `lumos init --stack csharp`,然後提交、推送。
2. 同一批變更的驗證筆記寫明:沒裝 ast-grep 時,第一次推送會被規格閘擋下。
3. README 中英兩版與條款 S6 都沒帶「工具要先裝齊」這個前提。
4. ⚠ 這條我沒有自己重跑,依據是作者的驗證筆記。擋下訊息會印安裝指令。

### 證據包逐筆
誤報: Ebcfc45369866, E29f3b3239ff3 理由:兩處(`_dn_read`、`_dc_probe` 的 `open`)都在 `with` 裡,會自動關檔。

`secret-scan` 那筆「太大或讀不到的檔 1 支」我沒有查是哪一支。

### 圖譜固定席
- **bound-tests-gate**(合約綁的測試紅就擋):不影響。掛鉤只多兩段呼叫和閘數文字,沒有動 code-loop check 那條路。
- **guard-kill**(回傳碼優先序、JSON 輸出):不影響,這次沒碰那支指令。
- **lumos-cli-lifecycle**(重新注入只換標記之間的內容):不影響。`init` 多了寫起始檔與家筆記,沒有動重新注入。
- **lumos-cli-read**(搜尋排除作廢節點):不影響,沒有動搜尋。
- **pitfalls-code-loop**:不影響分級邏輯。
- **code-loop守衛main-direct盲區**(事故):不影響。新兩道閘照介面契約的寫法接,沒有改分支判斷。
- **測試假綠形態**、**測試執行器**:牽連的是測試檔,不在我這一包,沒有審。
- 只列名、超出上限的節點:沒有逐篇打開。

### 查過、對得上的
- 掛鉤的閘數(15 道,逐 ref 12 道)跟 `_PP_REF_GATES` 一致。
- 時間上限 120 秒與 300 秒、兩個略過用的環境變數、`--until`、`--ci`,手冊跟程式一致。
- 閘沒開的既有專案,推送時兩道安靜放行。
- 技能檔的 Sonar 建議已改成不要用。
- 空資料夾 `init` 寫出的檔、設定與家筆記,跟 S6 的描述一致。

### 沒做的
- 沒跑 `dotnet`,也沒跑任何測試。
- 雲端流程能不能在全新公開儲存庫跑完,只讀過範本的接法,看起來接得起來,沒有實跑。
- 我的臨時目錄已刪掉。

總結:五條裡只有 F1 需要擋。
