severity: major

- **結論:找到 4 條 major**,其中 3 條是總表在沒真的查到東西時仍說「已生效」,1 條是補裝時把既有的測試設定蓋掉。
- **怎麼驗的:** 在臨時目錄用隔離的家目錄實際開專案、提交、推送;雲端檢查的幾個指令在乾淨複本上跑過第一次推送,離開碼都是 0。
- **沒驗的:** 壞內容會不會讓雲端檢查失敗、掃描工具的校驗碼對不對、真的 .NET 建置,都沒跑。全套測試沒跑,只跑了紀律區塊那支守衛測試(3 過 0 敗)。
- **臨時目錄沒刪掉:** 指定的那行刪除指令被權限保護擋下(它是本會談的工作目錄),我沒有繞過,請編排者刪這一層:
  `/tmp/lumos-seat-work/code-開新專案一次帶齊檢查/正確性-sonnet`

### 1 檢查後來被自動放行,總表仍顯示「已生效」
severity: major
blocking: 是
依據: repro: `LUMOS_PUSH_ATTEMPT=t1 lumos code-loop check`(正常),再讓 `detekt` 固定回離開碼 3,用 `t2` 跑下一個提交,然後 `lumos enforcement --json`
```
t2: 提醒:新增告警閘:沒能完整檢查(…自動放行並記帳(1 條命令跑不出可解析的結果…))
帳上: "gate": "lint-new", "kind": "fail-open", "attempt_id": "t2", "head_sha": "626a9c02…"
總表: Kotlin 規則包與 detekt active 最近一次 2026-12-25 16:32   ← 這是 t1 的時間
```
引句:「got = [e for e in self.events() if e.get("attempt_id") and match(e)]」

- **位置:** `scripts/new_project.py:220`。
- **原因:** 它只挑「查完放行」的紀錄取最後一筆,之後的出錯放行、跳過一律看不到。
- **後果:** 工具壞掉後每次推送都沒在查,只要設定檔沒改,表上會一直打勾。這違反「判不出要明講」的底線。
- **同型:** 其他靠推送紀錄的列共用這一支,例如秘密掃描之後改記「沒檢查」也一樣(這一型讀碼推得,沒另外跑)。
- **修法方向:** 同一道閘在那筆放行之後有 fail-open 或 skipped 紀錄時,不列「已生效」。這類紀錄有些寫在版控帳,現在只讀本機帳,讀不到。

### 2 C# 分析器一個套件都沒裝,總表仍能列「已生效」
severity: major
blocking: 是
依據: repro: 專案先有 `<Project/>` 內容的 `Directory.Build.props`,跑 `lumos init --new --stack csharp`,再餵一筆 `ran` 等於宣告命令的通過紀錄給 `rows()`
```
· Directory.Build.props 已經有了,沒動
✓ .lumos/lint-project.json
[('C# 分析器', 'active')]
Meziantou in props: False
```
引句:「_put(cx.core, cx.root, "Directory.Build.props", _tpl("csharp", "Directory.Build.props"), say)」

- **位置:** `scripts/new_project.py:118`,判定在 `scripts/new_project.py:273` 起的 `_lint_state`。
- **原因:** 既有的建置設定檔原封不動,分析器套件沒加進去;檢查命令照樣寫入。判狀態時只看「命令跑過」,不看分析器有沒有裝。
- **後果:** 表上宣稱抓本地時鐘、async void、浮點轉金額,實際一條分析器規則都沒有。`.editorconfig` 已存在時,嚴重度設定同樣沒寫入。
- **初始化沒警告:** 只印「已經有了,沒動」。雲端檢查檔缺建置步驟時有警告,這裡沒有。
- **同型(⚠ 讀碼推得,沒跑):** 既有 `lint.json` 的 `cs` 鍵放任意命令,「C# 規則包」也會照樣打勾。

### 3 補裝到既有專案,原本的測試平台被多平台設定蓋掉
severity: major
blocking: 是
依據: repro: `.lumos/config.json` 先放 `{"test_profile":"python-script","test":{"run_cmd":"python3 t.py -k {method}"}}`,跑 `lumos init --new --stack csharp,kotlin`,再用 `load_platforms` 讀
```
✓ .lumos/config.json(補上缺的,原本的值沒動)
platforms: {'csharp': ('dotnet test --filter …'), 'kotlin': ('./gradlew :app:testDebugUnitTest …')}
(python 平台與 python3 t.py 指令都不在了)
```
引句:「base = {"default_platform": cx.stacks[0], "symbol_profile": cx.stacks[0],」

- **位置:** `scripts/new_project.py:104`,合併在 `scripts/new_project.py:64`。
- **原因:** 只「補缺的鍵」,但 `platforms` 這個鍵一補上就優先於原本的單平台寫法,舊值字面沒動、實際失效。
- **後果:** 訊息說「原本的值沒動」。原本的 Python 合約測試之後會照新平台去找、去跑(⚠ 我只驗到平台清單,沒實跑合約測試)。
- **同型:** 帶 `symbol_profile` 之類新鍵的單棧情況也值得一起查:既有 Python 專案沒寫 `test.run_cmd` 時,會被填進 `dotnet test` 指令(讀碼推得)。

### 4 一支程式檔都沒看,「每支檔有家」照樣「已生效」
severity: major
blocking: 是
依據: repro: 空資料夾 `lumos init --stack csharp,kotlin`,提交後第一次 `git push`,再跑 `lumos enforcement`
```
✅ 已生效(真的查過東西,而且放行)
   每支檔有家 — 最近一次 2026-12-25 16:30
      抓:新程式檔沒有一篇管它的筆記。
(同一張表上 C#、Kotlin 兩列都寫:還沒有程式可查)
```
引句:「extra = {} if staged else {"checked": len(changes)}」

- **位置:** `scripts/lumos:67671`。
- **原因:** `checked` 記的是範圍內全部改動的檔數,包含設定檔、筆記和工具檔,不是這道檢查實際要看的程式檔數。
- **後果:** 條款 S4 要求「紀錄沒看過任何東西」時不列已生效,這裡被繞過;只改一篇文件的推送也會讓它打勾。
- **同型:** 「代碼審判定」的 `last_files` 也是全部改動檔數;它確實有分級,風險較低。

### 固定席筆記逐條判定
- **`lumos-cli-lifecycle`(紀律區塊以外內容要原樣保留):不影響。** 重刷區塊那幾條路徑條件不變,守衛測試通過。
- **`init-force-slug`:不影響。** 取圖譜名稱的邏輯原樣搬進 `_init_slug`。
- **`code-loop守衛main-direct盲區`:不影響。** 分支與主線的判定沒改。
- **`bound-tests-gate`:擋下邏輯不影響**,只在分級後多算檔數。第 3 條會間接改到它用的測試指令。
- **`lumos-cli-read`、`guard-kill`:不影響。** 搜尋濾網與殺傷力的回傳碼、JSON 輸出都沒動。
- **`pitfalls-code-loop`:不影響分級**,新增的只是放行後多記一筆本機帳。
- **`測試假綠形態`:不影響它的合約。** 但第 1、2、4 條的情境從條款與上述重現看,需要補會先紅的行為測試;我沒逐支讀新測試。
- **其餘只列名的節點:** 沒逐篇開。

### 證據包逐條
- **`Ec2651169a147`(資源)** 誤報: E c2651169a147 理由:新增的讀檔用 `with` 開,讀檔錯誤有接。
  - 誤報: Ec2651169a147 理由:同上。
- **`py-eventloop`、`py-parallel`:** 同意不適用,改動是同步命令列程式。
- **`py-external`、`py-memory`、`py-hotpath`:** 沒發現反例;git 呼叫帶 5 秒逾時,本機帳只讀尾端 4 MB。
- **秘密掃描來源:** 證據包標「沒檢查」,不能當成通過。

殘留段與角色卡這次都沒附,略過。實驗用的初始化沒有動到你真正的 Claude 設定檔(查過沒有臨時目錄的字樣)。

最高嚴重度:major
