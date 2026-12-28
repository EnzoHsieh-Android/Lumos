severity: major

### 1. 用 `+` 接上一串參數的 `git log`/`diff-tree` 沒帶 `--no-textconv`,守衛照綠

severity: major

blocking: 是

引句:「if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and not any(isinstance(x, (ast.Constant, ast.JoinedStr)) for x in (n.left, n.right)):」

依據: repro:在臨時副本的 `scripts/lumos` 新增一支函式,內容是 `subprocess.run(["git", "-C", root, "log"] + extra, capture_output=True)`,再跑 `python3.14 scripts/test_lumos.py -k t_git_entry_env_source_guard`
```
    21.8s  t_git_entry_env_source_guard  (餘裕 8x)
113 passed, 0 failed
```
(同一個副本同時套了發現 2 的改動。)把樣本直接餵給 `_gee_content_search`:
```
"_lens_git(r, 'log', *o, sha)" flag
"sp.run(['git','-C',r,'log'] + o)" PASS(not flagged)
"sp.run(['git','-C',r,'log', sha] + o)" PASS(not flagged)
"_lens_git(r,'log', flag, sha)" PASS(not flagged)
```

- **壞在哪:** `_gee_flat` 把 `清單 + 變數` 攤成一個普通的名字元素。`_gee_content_search` 只把 `ast.Starred` 當成「展開的參數」,所以 `+ extra` 被當成不含任何選項,`log` 與 `diff-tree` 免帶旗標。
- **跟註解不合:** 函式註解寫「展開的參數」一律要帶,`hook信任邊界` 新增那行寫「其餘一律算沒做」,兩句對 `+` 寫法都不成立。選項放在單一變數裡(`log, flag`)也一樣放行。
- **為什麼算平常寫法:** 主程式已經用清單相加組 git 指令,例如 `checkout -- ] + paths` 與 `worktree add … + ([commit] …)`。
- **改哪裡:** 在 `_gee_flat`,或在 `_gee_content_search` 裡,把非清單字面值的相加運算元當成展開參數,並補 `["git", "log"] + o` 這類樣本。
- **歸因:** 有證據的原有漏查。同一支探針跑 `077f02c7a` 版的守衛,三個 PASS 樣本同樣沒被抓。

### 2. 兩處列名放行太寬:倉庫環境事後被改壞,或別支叫 `git` 的函式用 `self.env`,守衛都不紅

severity: minor

blocking: 否

引句:「_GEE_OWN_BOX = {("_ss_touched", "box.env"), ("git", "self.env")}」

依據: repro:在臨時副本的 `_SsBox.__init__` 組完 `self.env` 後加一行 `self.env.update(os.environ)`
```
t_git_entry_env_source_guard   113 passed, 0 failed
t_secret_scan_probe_isolated   3 passed, 0 failed
```
把樣本餵給守衛的函式:
```
'self.env.update(os.environ)' from_scratch: [] boxes unchanged: True
'self.env |= os.environ'      from_scratch: [] boxes unchanged: True
# class X 的 def git 用 env=self.env,self.env = {'A':'1'}
新版: []
077f02c 版: ['5 git env=self.env']
```

- **核對段只看指定句:** ③ 的「那份環境只由 box_env 組」只收 `ast.Assign`。`.update`、`|=`、逐項寫入都看不到。
- **放行鍵只有函式名:** 主程式裡叫 `git` 的函式不只 `_SsBox.git` 一支,任何一支用 `env=self.env` 都被放行。
- **標成小問題的理由:** 要出事得有人刻意去改那份環境,或另寫一個同形狀的類別,所以標 minor。我沒跑整組秘密掃描測試,別支行為測試會不會紅未判定。
- **改哪裡:** 放行鍵帶上類別名,核對段改成「`self.env` 除了那一句指定之外沒有任何其他用法會改它」。
- **歸因:** 有證據的修復回歸。這個放寬是本次修補新加的,查證命令與結果見上面兩版對照。

### 3. 正當的讀法現在會紅,訊息看不出是哪一行、該怎麼改

severity: minor

blocking: 否

引句:「return isinstance(p, ast.Compare) or isinstance(p, ast.keyword) and p.arg == "env"」

依據: repro:`e = _git_user_env()` 之後接下列任一句,再以 `env=e` 開子程序,餵給 `_gee_spawn_problems`
```
'    print(len(e))'          ['5 f: env=e']
'    if e: pass'             ['5 f: env=e']
'    for k in e:\n  pass'    ['6 f: env=e']
(077f02c 版三者皆 [])
```

- **壞在哪:** 只讀不改的用法也算弄髒。訊息只有 `行 函式: env=e`,指的是開子程序那行,沒講是哪個用法被判定、允許哪幾種。開發者容易誤以為是還原方式寫錯。
- **改哪裡:** 訊息帶上弄髒那一行的行號與認得的寫法清單。
- **歸因:** 有證據的修復回歸,兩版結果如上。

### 上一輪三問
**① A–C 各有什麼行為證據**

同一支探針分別跑新版與 `077f02c` 版:

| 項目 | 樣本 | 修後 | 修前 |
|---|---|---|---|
| A | `show '--format=%H:%s'`、`--pretty=format:%H` | 紅 | 綠 |
| B | 逐項寫回、換名字再 update | 紅 | 綠 |
| C | 設了防護的鉤子裡放 `log -p` | 紅 | 修前沒有這道檢查(讀碼) |

- A、B、C 點名的寫法都已修好。
- A 那一族還留著發現 1 的洞。
- C 有一個限制:鉤子裡經 `run(...)` 這類名字不含 git 的包裝下的 `log -p` 仍不紅(實跑得 0)。這是既有註解已承認的看不到的寫法。
- 鉤子的兩道檢查只掃 `.py`,四支 shell 掛鉤不在內。

**② 正常路徑是否仍成立**
- 在 `44bd5146a` 上 `t_git_entry_env_other_files_guard` 是 8 passed。
- `t_git_entry_env_source_guard` 在套了發現 1、2 兩處改動的副本上是 113 passed。未改動副本的完整綠燈我沒有拿到:第一次跑時副本沒取出 `configs/`,紅了 1 條。
- `t_git_entry_env_exceptions_are_fixed` 排隊太久,我停掉了,未判定。
- 本次新增的 include 權限那一題沒跑,未判定。
- 列名放行兩處見發現 2。

**③ 新發現的案例在修前、修後**
- 發現 1:前後都綠。
- 發現 2 的同名函式案例:修前紅、修後綠。
- 發現 3:修前綠、修後紅。

**不標嚴重度的兩個刻意寫法**
- 區域變數遮住同名模組常數,或迴圈裡改掉迴圈變數後再當鍵,`named` 會放行。
- `helper(c, env=e)` 把環境交給別支函式,也放行。

### 圖譜固定席與 pitfalls 清單
- **有合約的幾篇**(`guard-kill`、`lumos-cli-read`、`lumos-cli-lifecycle`、`bound-tests-gate`、`測試假綠形態`):這次修補只動守衛測試與兩篇筆記,主程式沒改,所以不影響它們宣稱的行為。
- **兩篇筆記改動:**
  - `lumos-cli-read` 改的「有設文字轉換的專案看到原始內容或二進位檔不同」跟旗標行為一致(讀碼判斷)。
  - `hook信任邊界` 新增那行的「其餘一律算沒做」不成立,見發現 1。
- **其餘固定席**(`code-loop守衛main-direct盲區`、`pitfalls-code-loop`、`記憶過期清掃`,以及只列名的各篇):這次修補沒碰它們描述的程式,不影響。
- **pitfalls 清單:** 唯一的風險型樣(開檔有沒有關)在主程式,不在這次修補裡。
- **殘留索引:** 修補差異沒有動 `governance/residual-index.json`。整個推送範圍有沒有新增殘留我沒查,未判定。

### 環境紀律
- 中途我有一段時間同時跑了兩個自己的測試程序,違反「一次一個」,發現後已停掉後開的那個。
- 臨時副本、探針腳本,以及那次紅燈留下的 `gctl-run-rnpzqa4t` 已刪。被我停掉的那幾次如果另外留了 `gctl-run-*`,我認不出來,沒有動。
- 被審的 repo 沒有改任何檔。
