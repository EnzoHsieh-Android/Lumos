severity: major

### F1 推送對象的 GitHub 專案名另寫了一套遠端網址解析
severity: major
blocking: 是
引句:「_DC_GITHUB_RE = re.compile(r"(?:https?://(?:[^@/]+@)?|ssh://git@|git@)github\.com」
file: `scripts/lumos:77110`
依據: repro: 用 `ast` 從 `scripts/lumos` 取出 `_DC_GITHUB_RE` 與 `_ss_url_norm`,餵同一批網址
```
https://github.com/o/r.git o/r ('remote', 'github.com/o/r')
git@github.com:o/r o/r ('remote', 'github.com/o/r')
ssh://git@github.com/o/r/ o/r ('remote', 'github.com/o/r')
https://x:t@github.com/o/r o/r ('remote', 'github.com/o/r')
https://gitlab.com/o/r None ('remote', 'gitlab.com/o/r')
git@GitHub.com:o/r.git o/r ('remote', 'github.com/o/r')
```
1. 既有的 `_ss_url_norm`(`scripts/lumos:74182`)已經把各種遠端網址化成「主機/路徑」:去帳密、主機名轉小寫、去 `.git` 與斜線。
2. `_dc_github_repo` 另用一條正規式做同一件事。上面這批網址,兩者取得的專案名一致。
3. 之後遇到新的網址寫法(例如帶連接埠),接手的人要猜該改哪一套,而且改一邊另一邊不會跟著變。
4. 對齊做法:呼叫 `_ss_url_norm`,再看開頭是不是 `github.com/`。

### F2 連線探測另寫了一份「背景執行緒加整段時間上限」的對外請求 ⚠ 交編排者
severity: minor
blocking: 否
引句:「放在背景執行緒:查網址那一步不受連線的時間上限管,會自己等很久。」
file: `scripts/lumos:76637`
依據: file: `scripts/lumos:57352`
1. `_dv_http_get` 的說明自稱「共用讀取函式」,做法同樣是背景執行緒加整段時間上限,理由也相同。
2. `_dn_reachable` 用 `threading.Thread` 加 `join` 重寫了一次。
3. 沒判 major 的原因:既有那支只做 GET、沒有 HEAD,直接拿來探大型資料庫壓縮檔並不合用。另外 `scripts/lumos` 裡本來就還有直接呼叫 `urlopen` 的寫法,鄰居本身不一致。
4. 要併的話,是替 `_dv_http_get` 加一個請求方法的參數。

### F3 Gradle 設定檔名在主程式裡出現第二份
severity: minor
blocking: 否
引句:「_GL_SETTINGS = frozenset(("settings.gradle", "settings.gradle.kts"))」
file: `scripts/lumos:76813`
依據: file: `scripts/lumos:53976`
1. 既有 `_GRADLE_SETTINGS_NAMES` 的註解寫明「Gradle 設定檔名只寫在這裡」。
2. 新增的 `_GL_SETTINGS` 是同一組值的第二份。
3. `scripts/new_project.py:197` 另有 `_GRADLE_SETTINGS`。它在另一支模組,但「哪裡是建置根」因此有兩套認法:`_gradle_roots` 與 `_gl_roots` 略過的資料夾不同,前者不排除 `buildSrc`、`build-logic`。
4. 對齊做法:主程式直接用 `_GRADLE_SETTINGS_NAMES`,初始化那邊經 `core` 取用。

### F4 主程式指紋沒用既有的檔案雜湊函式
severity: minor
blocking: 否
引句:「return hashlib.sha256(Path(__file__).resolve().read_bytes()).hexdigest()[:16]」
file: `scripts/lumos:77119`
依據: file: `scripts/lumos:26936`
1. 既有 `_sha256_file(path)` 做的就是這件事。
2. 寫成 `_sha256_file(Path(__file__).resolve())[:16]` 即可。

### F5 提示帳超長時自己估 3000 位元組分筆 ⚠ 交編排者
severity: minor
blocking: 否
引句:「if nxt is None or size + nxt > 3000:」
file: `scripts/lumos:62213`
依據: file: `scripts/lumos:3211`
1. 既有處理治理帳單行 4096 上限的做法是 `_gate_event_fit`:量實際組出的整行,超過就從尾端丟,並記截斷旗標。
2. `_lint_hint_record` 改成分成多筆,大小只算清單項目,用固定的 3000 當餘裕,沒有量整行。
3. 這裡的需求是一筆都不能丟,既有函式做不到,所以判命名與做法層級的不一致。要不要把「分筆」收進共用寫法,交編排者決定。

### 三問

**1. 分層與依賴方向:對齊。**
- 漏洞查詢的 Gradle 那一半掛在既有的 `_vs_work` 與 `_DN_GATES` 骨架上,外部工具走 `_lint_wt_resolve_tool` 與 `_kill_run`。
- 雲端檔判讀沿用 `_ci_config_paths`、`_ci_workflow_texts`、`_ci_split_jobs`;問 GitHub 沿用 `_ci_gh`;跑 git 沿用 `_lens_git`。
- `scripts/new_project.py` 仍只經 `core` 碰主程式,新的一列照 `_tool_gate` 與 `ITEMS` 登記。
- 回合結束掛鉤沿用 `_claim_mark`、`_cache_dir_under_home` 與 `systemMessage`,跟 `_hookshared.py` 一致。
- 沒看到跨層直呼。

**2. 命名與錯誤處理:大致對齊。**
- `_gl_`、`_dc_`、`_vs_`、`_dn_` 前綴照舊。
- 沒查到一律進 `run.unknown`,記帳走 `_dn_record` 與 `_gate_event_or_warn`,新種類有登記 `_GOV_LOCAL_PAIRS`。
- `configs/new-project/ci/kotlin.yml` 下載並核對 osv-scanner 的寫法,跟 `head.yml` 的 gitleaks 那步一致。
- 不一致處見 F5。

**3. 第二種做法:不對齊。** 見 F1(major),以及 F2、F3、F4。

表態記錄是 0 題,沒有 tension 要對照。

### 證據包逐筆
- 誤報: E849b47a95498 理由:`kotlin-hints.yml` 內嵌腳本讀報告檔用的是 `with open(...)`,會關檔。
- 誤報: E1f3e55bb0047 理由:`_dn_reachable` 的 `urlopen` 包在 `with` 裡。
- 誤報: Ee998e51ef311 理由:`open(conf, "w").close()` 開完立刻關。
- Eef62e1761833:位置是 `_dn_reachable` 的 daemon 執行緒,只往清單加一個值。我沒看出併發缺陷,做法一致性的問題見 F2。

### 固定席節點
本席只看做法一不一致,沒有逐條驗合約行為,也沒跑任何測試。
- `bound-tests-gate`、`guard-kill`、`lumos-cli-read` 的合約(綁定測試、guard kill、search):這份 diff 的新增邏輯不在那幾條路徑上,我沒看出做法上的牽動。
- `kotlin規則包`、`回合結束寫法檢查`、`套件漏洞閘`、`pitfalls-code-loop`:diff 有改到,掛接方式沿用既有骨架,見上面第 1 問。
- `code-loop守衛main-direct盲區`:`pre-push` 只多了離開碼 4 的分支與註解,沒動分支判斷。
- 其餘只列名的節點:沒逐一開讀。

不對齊共 5 條,其中 major 1 條。

最高等級:major
