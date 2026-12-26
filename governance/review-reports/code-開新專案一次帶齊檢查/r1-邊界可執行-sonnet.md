severity: major

- **有 4 條 major**：都跟「總表說有查、實際沒查」或「雲端綠燈但沒建置」有關。
- **另有 5 條 minor**。
- **既有測試全綠**：我跑了本次新增的 `t_newproj` 那組，100 過、0 失敗；下面這些情境它沒蓋到。

### F1 只改說明檔、或完全沒有程式碼的專案，「每支檔有家」也標成已生效
severity: major
blocking: 是
引句:「extra = {} if staged else {"checked": len(changes)}」

- **位置**：`scripts/lumos:67671`。`checked` 記的是這次改到的所有檔，不是這道檢查真的要看的程式檔。說明檔、刪除的檔、lumos 自己裝進去的工具檔都算。
- **後果**：一支程式都沒查，總表仍寫「已生效（真的查過東西）」，抓的是「新程式檔沒有一篇管它的筆記」。新專案沒有任何 `.cs`／`.kt` 時，首次推送後就是這樣（當時 `checked` 是 55）。
- **同類**：`scripts/lumos:115159` 的代碼審判定也是數所有改到的檔。存量漂移用 `code_files`，做法是對的。
- **測試缺口**：`t_newproj_gates_leave_own_record` 的「沒有新東西」只試了起終點相同，只改非程式檔的情況沒試。

依據: repro: `LUMOS_PUSH_ATTEMPT=Z1 python3.14 scripts/lumos home check --diff A..B --repo .`，其中 A..B 只新增 `README.md`，接著跑 `enforcement`
```
{"gate": "nodehome-check", "kind": "passed", ... "attempt_id": "Z1", ... "checked": 1}
README.md
   每支檔有家 — 最近一次 2026-12-25 16:42
      抓:新程式檔沒有一篇管它的筆記。抓不到:筆記寫得對不對
```

### F2 已有 `Directory.Build.props` 或 `.editorconfig` 時，C# 分析器其實沒裝上，初始化不提醒，總表照樣能標已生效
severity: major
blocking: 是
引句:「_put(cx.core, cx.root, "Directory.Build.props", _tpl("csharp", "Directory.Build.props"), say)」

- **位置**：`scripts/new_project.py:117-121` 只印「已經有了，沒動」。套件參照、`BannedSymbols.txt` 的掛接、規則嚴重度全都沒進去。雲端檢查檔遇到同樣情況有警告，這裡沒有。
- **具體輸入**：資料夾裡只有 `<Project/>` 的 `Directory.Build.props` 和只寫 `root = true` 的 `.editorconfig`，跑 `lumos init --stack csharp`。
- **後果**：`lint-project.json` 仍照寫。沒裝分析器自然沒告警，推送會通過並留下紀錄，總表就寫它抓本地時鐘、浮點轉金額、async void。
- **驗證範圍**：初始化不提醒是實跑的。通過紀錄是我手寫的，沒有真的跑 `dotnet` 建置。

依據: repro: `python3.14 scripts/lumos init --stack csharp --no-pull`，再寫入一筆 `lint-new passed` 紀錄後跑 `enforcement`
```
  · Directory.Build.props 已經有了,沒動
  · .editorconfig 已經有了,沒動
  ✓ .lumos/lint-project.json
✅ 已生效(真的查過東西,而且放行)
   C# 分析器 — 最近一次 2026-12-25 16:00
      抓:本地時鐘、浮點轉金額、同步等非同步、async void、沒帶文化的轉字串。…
```

### F3 敏感路徑清單是空的，總表仍標「敏感路徑」已生效
severity: major
blocking: 是
引句:「return _push_gate(_CODE_LOOP, files=(RISK_FILE,))(cx)」

- **位置**：`scripts/new_project.py:311`。判定只看清單讀不讀得懂、那一題答了沒，沒看清單有幾條。
- **具體輸入**：人回答「這些資料夾不對」，把清單改成 `{"paths": []}` 並把題目標已決。
- **後果**：任何一次代碼審判定通過，這一列就寫「已生效：改到登入、付款這些資料夾時，一定要走最高級的代碼審」。實際上沒有任何資料夾受保護。
- **驗證範圍**：通過紀錄是手寫的。

依據: repro: 清單改成 `{"paths": []}`、Q1 改已決、提交，寫入一筆 `code-loop-check passed` 紀錄後跑 `enforcement`
```
✅ 已生效(真的查過東西,而且放行)
   敏感路徑 — 最近一次 2026-12-25 16:10
      抓:改到登入、付款這些資料夾時,一定要走最高級的代碼審。…
```

### F4 Kotlin 專案放在子資料夾時，雲端檢查完全不建置、不測試，工作仍是綠的
severity: major
blocking: 是
引句:「if [ -z "$(git ls-files gradlew)" ]; then」

- **位置**：`configs/new-project/ci/kotlin.yml:8` 只找根目錄的 `gradlew`。C# 那支用 `*.csproj`，會找到子資料夾。
- **具體輸入**：兩個技術棧並列的專案，Android 放在 `android/`。
- **後果**：印出「還沒有 gradlew」（這句話是錯的）後離開碼 0。Kotlin 測試壞掉，雲端照樣綠。
- **推論部分**：依 `_ci_state` 的寫法，這筆綠燈會讓總表標雲端檢查已生效；這一段我是讀碼得出，沒有接真的 GitHub 跑。

依據: repro: 暫存 repo 放 `android/gradlew`（內容是必定失敗），把範本的 `run` 區塊丟給 `bash -e`
```
kotlin rc= 0 ::warning::還沒有 gradlew,這次沒有建置、沒有跑測試
```

### F5 `.github` 是斷掉的捷徑時，初始化整個崩潰，只寫了一半
severity: minor
blocking: 否
引句:「p.parent.mkdir(parents=True, exist_ok=True)」

- **位置**：`scripts/new_project.py:59`。指到專案內不存在位置的上層捷徑，通過了 `_leaves` 檢查，`mkdir` 丟例外。
- **後果**：已寫三支設定檔後直接吐 traceback，圖譜和掛鉤都沒建。重跑會一樣崩。

依據: repro: `git init && ln -s not-yet-there .github && lumos init --stack kotlin --no-pull`
```
rc=1
  ✓ .lumos/risk-paths.json
FileNotFoundError: [Errno 2] No such file or directory: '.../e3/.github/workflows'
```

### F6 雲端檢查檔用中文檔名時，有綠燈也永遠判不出
severity: minor
blocking: 否
引句:「then = {ln.split("\t", 1)[1]: ln.split()[2] for ln in tree.stdout.splitlines()}」

- **位置**：`scripts/new_project.py:211`。`git ls-tree` 沒帶 `-z`，非 ASCII 路徑會被加引號跳脫，跟本機檔名永遠對不上。
- **方向**：偏保守，不會假綠。

依據: repro: 加一支 `.github/workflows/部署.yml`、提交、寫入綠燈紀錄後跑 `enforcement`；改名成 `deploy.yml` 就變已生效
```
雲端檢查 — 有 ci.yml、部署.yml;雲端跑得怎樣這裡看不到,…
100644 blob 0e94…	".github/workflows/\351\203\250\347\275\262.yml"
--- ascii
雲端檢查 — ci.yml、deploy.yml;最近一次綠燈 2026-12-25T10:00
```

### F7 通過之後的推送都變成「跳過」，總表仍拿舊紀錄標已生效
severity: minor
blocking: 否
引句:「got = [e for e in self.events() if e.get("attempt_id") and match(e)]」

- **位置**：`scripts/new_project.py:220`。只挑通過的紀錄，後面較新的跳過或出錯放行完全不看。設定檔沒改就一直是綠的。
- **緩和**：畫面有附日期。

依據: repro: 寫入 12-01 的 `secret-scan passed` 和 12-25 的 `secret-scan skipped` 後跑 `enforcement`
```
   秘密掃描 — 最近一次 2026-12-01 00:00
```

### F8 找 Room 資料庫時 git 失敗，會被講成「用不到」
severity: minor
blocking: 否
引句:「return bool(tip and _rg_grep(root, tip, "@Database", "@Dao", "@androidx.room"))」

- **位置**：`scripts/lumos:48149`。`_rg_grep` 在 git 失敗時回 `None`，`bool(None)` 就成了「沒看到 Room 資料庫」。這跟「判不出要明講」衝突。
- **驗證範圍**：未能重現，只讀了碼。

依據: file: `scripts/lumos:70824`

### F9 C# 專案在子資料夾又沒有方案檔時，雲端檢查每次都紅
severity: minor
blocking: 否
引句:「if [ -z "$(git ls-files '*.sln' '*.slnx' '*.csproj')" ]; then」

- **位置**：`configs/new-project/ci/csharp.yml:8`。偵測看得到子資料夾的專案檔，但後面的 `dotnet test` 在根目錄跑不起來。

依據: repro: 暫存 repo 只放 `src/App/App.csproj`，執行範本的 `run` 區塊
```
csharp rc= 1
MSBUILD : error MSB1003: 指定專案或方案檔。目前工作目錄未包含專案或方案檔。
```

### 固定席筆記判定

| 筆記 | 判定與理由 |
|---|---|
| 主線直推盲區 | 不影響。代碼審的擋放邏輯沒改，只多留一筆本機通過紀錄。 |
| `init --force` 取名事故 | 不影響。取名順序原樣搬進 `_init_slug`。 |
| `lumos-cli-lifecycle` | 不影響。紀律區塊重新注入仍走 `_reinject_all`，區塊外內容的處理沒動。 |
| `lumos-cli-read` | 不影響。搜尋濾網沒改到。 |
| `pitfalls-code-loop` | 不影響分級。新增的是分級之後的檔數統計。 |
| `bound-tests-gate` | 不影響。合約測試的擋放與回傳碼沒改。 |
| `guard-kill` | 不影響。本次差異沒碰它的回傳碼與 JSON 輸出。 |
| 測試假綠形態 | 我只讀了部分新測試。看到的缺口是 F1；F2、F3 的情境我沒在測試清單裡看到對應的測試名。 |
| 只列名的其餘筆記 | 沒逐篇開。 |

- **殘留段**：這次派工尾端沒有「這次新增的殘留」，不用答。
- **證據 `Ec2651169a147`**：誤報: E`c2651169a147` 理由:那支本機帳的檔是用 `with` 開的，錯誤路徑也會關。
- **棧別表態**：我抽看的外呼有帶逾時，沒找到要反駁的地方。
- **推送起點改空樹**：沒有遠端時跑了筆記內容審、每支檔有家、筆記形狀，沒有因為起點是空樹而出錯。
- **雲端檢查首推**：在本機照步驟跑了健檢、秘密掃描、筆記形狀、存量漂移、代碼審判定，五步都回 0。

### 給編排者的兩件事

- **臨時目錄沒刪成**：你給的那行指令被權限保護擋下，因為它是本會談的工作目錄。我沒有繞過，請你代跑：

```
rm -rf /tmp/lumos-seat-work/code-開新專案一次帶齊檢查/邊界可執行-sonnet
```

- **第一個實驗沒隔開家目錄**：那次 `lumos init` 走到了同步全域掛鉤和外掛那一步。輸出寫「已是最新」，`~/.claude/settings.json` 和全域掛鉤的修改時間也沒變。之後的實驗我都改用臨時的家目錄。

最高嚴重度：major
