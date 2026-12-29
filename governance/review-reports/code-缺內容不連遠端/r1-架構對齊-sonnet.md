severity: major

### 1. 網址去帳密另寫一套正則,沒用既有的 `_ss_url_norm`,`@` 出現在主機之後時會印錯網址

severity: major

blocking: 是

引句:「url = _out_clean(re.sub(r"[?#].*", "", re.sub(r"^((?:[^:/]+:+)*//)?.*@", r"\1", r.stdout.strip(), flags=re.S)), 200) if r is not None and r.returncode == 0 else "看不出來"」

依據: repro: 把該行的兩個 `re.sub` 原樣抄出來跑(純字串,不碰任何 repo)
```
$ python3.14 -I -c '...show(u) = 該行兩個 re.sub...'
'https://h.invalid/team@x/a.git' -> 'https://x/a.git'
'/srv/repos@2/a' -> '2/a'
'git@h.invalid:t/a@b' -> 'b'
```

- 專案已有 `scripts/lumos:73490` 的 `_ss_url_norm`,文件寫明「化完的樣子不含帳號密碼(會印出來)」,秘密掃描就用它印遠端網址。它只在主機那一段切 `@`(`auth.rsplit("@", 1)`)。
- 新碼的 `.*@` 是貪婪比對,會一路吃到整串最後一個 `@`,主機名跟著被吃掉。
- 這行印出來的網址,是要使用者「確認是認得的」才執行補抓指令用的。印錯主機,必守條件②就落空。
- `_ss_url_norm` 會拿掉協定和 `.git`、把主機轉小寫,也不去查詢字串,所以不能直接套上。應抽出或沿用它「先切出主機段再去帳密」的做法。
- `t_git_missing_report_safe_to_print` 沒有「`@` 在路徑裡」這一題,應補上。

### 2. 同一個「缺物件」開頭字串,鉤子裡有兩種寫法

severity: minor

blocking: 否

引句:「if r.returncode != 0 and any(ln.startswith("沒查成:[缺物件]") for ln in (r.stderr or "").splitlines()):」

依據: file: `scripts/hooks/claude/check-graph-sync.py:962`

- 既有的「審查證據補不回來」寫法是模組常數:`dispatch-lens-hook.py:41` 和 `stop-lint-hook.py:32` 的 `EVIDENCE_BLOCKED`。
- 本次的 `impact-hook.py:826`、stop-lint、dispatch-lens 照這個寫法設了 `MISSING_OBJECTS`。
- `check-graph-sync.py` 和 `lumos-entry-hook.py:279` 則直接寫字面字串。
- 考題對前三支比對常數值,對後兩支只查原始碼裡有沒有這串字。

### 3. 事件記錄檔的清掃掛在索引複本那支函式裡,也沒登記進中止時的清理表

severity: minor

blocking: 否

引句:「for d in (*tmp.glob(_GIT_DIFF_IDX_PREFIX + "*"), *tmp.glob(_GIT_TRACE_PREFIX + "*")):」

依據: file: `scripts/lumos:99703`

- 鄰居各掃自己的前綴:`_git_diff_idx_box` 掃索引複本,`_lint_new_clean_stale` 掃 `lumos-lint-*.sarif`。現在事件記錄檔要靠「有指令需要開索引複本」才會被掃到。
- 暫存檔在工作樹模式下的既有做法,是登記進 `_LINT_WT_REG["temps"]`(`scripts/lumos:60884`,由 `_lint_wt_reap` 在 SIGTERM 時刪)。`_git_trace_file` 只掛了 `atexit`。
- 它比登記表更早建立,要接的話得在 `_lint_wt_begin` 補登記。
- 作者已知「被強制停掉會留下、一天後掃」。收工寫法檢查逾時送的正是 SIGTERM,這條是可以接上既有清理的。

### 4. `_evidence_blocked` 現在也認缺物件,名字跟實際判的東西不符

severity: minor

blocking: 否

引句:「def _evidence_blocked(r, mark=(EVIDENCE_BLOCKED, MISSING_OBJECTS)) -> bool:」

依據: file: `scripts/hooks/claude/dispatch-lens-hook.py:403`

函式名和呼叫端(415、552、643、655 行)讀起來都是「證據被擋」,預設值卻包含缺物件。其中 643 行的 `lost = ev_at is not None and _evidence_blocked(r)` 是在判證據包有沒有丟,現在缺舊版內容也會讓它成立。⚠ 那一行的行為後果我沒驗,交編排者。

### 5. 缺物件的離開碼沿用 `_EVIDENCE_*` 這組名字

severity: minor

blocking: 否

引句:「return rc if _EVIDENCE_CMD in EVIDENCE_NEVER_BLOCK else _EVIDENCE_RC」

依據: file: `scripts/lumos:122284`

沿用同一組擋法本身跟鄰居一致。但 `EVIDENCE_NEVER_BLOCK`、`EVIDENCE_PUSH_HOOK`、`_EVIDENCE_RC` 和新加的 `_EVIDENCE_CMD` 現在管兩件事,名字只說證據。之後有人為了證據補取改這兩張清單,會連帶改到缺物件的擋法。至少在清單旁註明兩邊共用。

### 6. ⚠ 考題直接往線上摘要頁寫提醒,專案裡沒有先例

severity: minor

blocking: 否

引句:「if os.environ.get("GITHUB_STEP_SUMMARY"):」

依據: file: `scripts/lumos_tests/test_git_config_names.py:145`

我 grep `scripts/lumos_tests/`,只有這一支考題自己寫 `GITHUB_STEP_SUMMARY`;`test_merge_pr.py:488` 只是餵給受測腳本的字串。⚠ 這算不算「引入第二種做法」交編排者裁;我認為專案原本就沒有考題提醒的管道,所以只列 minor。

## 三問

**1. 分層與依賴方向:大致一致。**
- 環境設定放在 `_git_entry_env`、`_git_user_env`、`_git_hook_env`(`scripts/lumos:122612`、`122634`、`122648`)和 `_hookshared._harden_git_env`,跟鄰居同層。
- 鉤子沒有匯入主程式,只靠 stderr 開頭字串辨認,跟 `_EVIDENCE_BLOCK` 的做法一樣。
- 寫入口改成輪詢旗標 `_git_missing_seen()`,跟 `_EvidenceBlocked` 丟例外不同。git 事件是事後才讀得到的,用輪詢有理由;判定仍收在 `_cli`(`scripts/lumos:125287`),我不列為不對齊。
- `evidence_sparse.py` 用既有的 `step(..., env=)` 傳到 `_lens_git`,沒有跨層直呼。
- 清掃的歸屬見第 3 條。

**2. 命名與錯誤處理:大致一致。**
- `沒查成:[缺物件]` 仿 `擋下:[證據補取]`。
- 各寫入口回「原因字串、None 或 2」,沿用各自原本的回傳方式。`_LedgerBook.target` 用既有的 `self._bad`(`scripts/lumos:2246`)。
- 不一致處見第 2、4、5 條。

**3. 第二種做法:有。**
- 網址去帳密(第 1 條)。
- 考題寫摘要頁(第 6 條,⚠)。
- 暫存檔清理沿用 `_git_diff_idx_box` 的 `atexit` 加 pid 寫法,是一致的。

不對齊共 6 條,其中 major 1 條。

## 圖譜固定席與 pitfalls 逐條判定

我只從架構對齊的角度看,沒有跑測試。固定席只讀了派工附的清單和合約行,沒有逐篇打開筆記全文。

- **lumos-cli-lifecycle(re-inject 合約)**:不影響,diff 沒碰 CLAUDE.md 注入段。
- **guard-kill(離開碼優先序、`--json` 單行輸出)**:不缺物件時 `_git_missing_judge` 原樣回傳,說明走 stderr,stdout 合約不變。缺物件時離開碼會被蓋成擋下碼,屬刻意設計。
- **lumos-cli-read(search 濾網)**:不影響,沒改搜尋邏輯。
- **審查證據補取**:開複本那步改了放行方式,指紋 `_EVIDENCE_DIGEST` 有同步更新。離開碼清單共用,見第 5 條。
- **graph-sync-coverage、改檔前推播、回合結束寫法檢查**:鉤子只新增提醒分支,不新增擋下。字串寫法見第 2 條。
- **測試執行器**:`_LUMOS_ENTRY_ENV` 已加兩個新變數,程序內呼叫也有重置旗標,看起來跟既有隔離做法一致。
- **pitfalls-code-loop 與其餘只列名的節點**:沒有看到相關的架構偏離;只列名的那些我沒有逐篇讀。
- **pitfalls 清單**:派工單寫新增告警與 finding-rules 狀態乾淨。清單裡的併發、資源類提問屬找錯範圍,本席不判;資源清理的對齊問題見第 3 條。

我沒有建臨時目錄,也沒有改被審 repo 的任何檔。唯一的實驗是第 1 條那段純字串運算。
