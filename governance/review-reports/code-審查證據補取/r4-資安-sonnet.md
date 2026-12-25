severity: major

## F1 補取復原改成每支指令都先做後,原本完全不碰證據的指令也會執行打開目錄自帶的內容過濾器

severity: major
blocking: 是
引句:「上一次補取沒做完(記錄還在)就先復原;做不完丟 Unavailable。每支指令一開始都要叫」
file: `scripts/evidence_sparse.py:193`(另見 `scripts/evidence_sparse.py:171`、`:197`;入口在 `scripts/lumos` 的 `_evidence_gate`,呼叫 `tree.recover()`)
依據: 兩版實跑對照,加上沒有記錄的對照組;`Systems/hook信任邊界`(打開別人給的整個目錄,不得執行它自帶的過濾器)。屬第②類。
歸因:有證據的修復回歸。

1. **誰、從哪裡**:做目錄給人的攻擊者。交付的是含 `.git` 的整包(壓縮檔之類);單純 `git clone` 帶不進 `.git/config`。受害者或 AI 在裡面跑任何一支 lumos 指令。
2. **送什麼**:
   - `.git/config` 設 `filter.evil.clean` 與 `smudge`。
   - `.gitattributes` 把 `governance/**` 指到這個過濾器。
   - `.git/lumos-evidence.pending` 寫一個版本庫裡有的證據檔名。
   - 工作樹上那個檔的內容改短。
   - 不需要開稀疏取出。
3. **走到哪**:`_evidence_gate` 呼叫 `tree.recover()`,再到 `_undo_half`、`_half_written`。其中 `hash-object --stdin-paths`(沒帶 `--no-filters`)會跑 clean,`cat-file --filters` 會跑 smudge。這些 git 呼叫走 `_lens_git`,沒有帶主程式給不信任目錄用的 `-c` 參數。
4. **拿到什麼**:以受害者身分執行任意指令。修前,`search`、`stats`、`lint`、`prose-lint` 這類指令在同一個目錄什麼都不跑;修後四支全部執行。

重現:目錄照上面四項佈置,在裡面跑 `python3.14 <受信任複本>/scripts/lumos <指令>`,記號檔由過濾器 `touch` 出來。

```
377329 [search 甲]            rc=0  (沒有記號檔)
377329 [stats]                rc=0  (沒有記號檔)
377329 [lint Systems/甲]      rc=1  (沒有記號檔)
377329 [prose-lint src/a.py]  rc=0  (沒有記號檔)
e0f404 [search 甲]            rc=0  Y-e0f404-1-clean、Y-e0f404-1-smudge
e0f404 [stats]                rc=0  Y-e0f404-2-clean、Y-e0f404-2-smudge
e0f404 [lint Systems/甲]      rc=1  Y-e0f404-3-clean、Y-e0f404-3-smudge
e0f404 [prose-lint src/a.py]  rc=0  Y-e0f404-4-clean、Y-e0f404-4-smudge
```

降級考量(交編排者判):能交付 `.git` 的人,本來就能用 `core.fsmonitor` 讓受害者自己的 `git status` 執行指令。不過我實測 `lumos search` 在三版(`deb3f66`、`377329`、`e0f404`)都不會觸發 fsmonitor,所以對這類指令,這是修補新開出來的執行路。

建議方向(未實作、未驗):復原用的三個 git 呼叫要照不信任目錄的方式跑,把過濾器關掉;比對改用 `--no-filters`,換行轉換在程式裡自己處理,S26 的 CRLF 案例要保住。只改回「稀疏才復原」擋不住,因為攻擊者可以自己放規則檔。

## F2 收工點名用的 impact 指令,遇到補取記錄同樣會執行內容過濾器

severity: minor
blocking: 否
引句:「got = self._must(self._run("hash-object", "--stdin-paths"」
file: `scripts/evidence_sparse.py:193`
依據: 兩版實跑;指令列照抄 `check-graph-sync.py` 的 `_impact_missing`。
歸因:有證據的原有漏查(修前就會,不是這次修補造成)。

1. **誰、從哪裡**:同 F1 的攻擊者。入口是收工掛鉤自動叫的 `lumos impact --diff HEAD --sync-check --worktree-nofilter --json --repo <打開的目錄>`。
2. **送什麼**:同 F1 的四項。
3. **壞在哪**:`--worktree-nofilter` 的用意是不經打開目錄自帶的過濾器,補取復原這一段繞過了它。
4. **拿到什麼**:執行任意指令。

```
377329 impact --worktree-nofilter  rc=0  MARK-377329-1-clean、-smudge
e0f404 impact --worktree-nofilter  rc=0  MARK-e0f404-1-clean、-smudge
e0f404 同指令、沒有 pending 記錄(對照) rc=0  (沒有記號檔)
```

標 minor 的原因:同一條指令在主線基準 `deb3f66` 就會執行 `core.fsmonitor`(實測有跑),這一段沒有多給攻擊者能力。修 F1 時一併蓋到即可。我只跑了掛鉤用的那條指令列,沒有端到端跑掛鉤腳本。

## 複看三問與其他三類

**① 上一輪的修復效果**(上一輪內容我只從計劃筆記的 r3 紀錄推得,沒讀席報告):
- 稀疏工作樹、半截檔、`.git/index.lock` 殘留時跑 `prose-lint`:修前 `377329` rc=0 照跑;修後 `e0f404` rc=2,印出 `擋下:[證據補取] …git 索引改不了` 並附 git 原話。
- 修後版的既有測試:`-k evsp_undo_failure` 4 過、`-k evsp_hook_says` 5 過、`-k evsp_half` 12 過,都是 0 失敗。新測試沒有拿到修前版本上跑。

**② 正常與相鄰路徑**:
- 沒有 pending 記錄時,修前修後都不跑過濾器(F1、F2 的對照組)。
- 索引鎖拿掉後指令照跑、半截檔收掉,這是 `t_evsp_undo_failure_says_why` 在修後版的結果。
- 提交前掛鉤會擋的兩道(`home check`、`note-shape`)在推送掛鉤清單裡,復原失敗回 1,仍然擋下。這是讀碼結論,沒有實跑。
- 推送前掛鉤各閘在復原失敗下的整體行為沒有實跑。

**③ 新發現在兩版的結果**:見 F1、F2 的對照。

**三類逐一看過**:
- **提示注入**:已看,無。掛鉤新增的 `LENS_BLOCKED_NOTE` 是寫死的字串,不帶外來文字。
- **越界讀寫**:除 F1、F2 外,沒看到新的寫出路徑;復原只處理索引裡證據資料夾底下的名字。
- **非刻意繞過守衛**:已看,無。修補把原本放行的情形改成擋下。

**證據包**:`E60a0cddd137f`(效能)不屬本席;`Eaf7ca43ecd50`(併發)照範圍判誤報;棧別題沒有資安發現。祕密掃描這次是「沒檢查」。

**殘留清單**:固定席筆記說算不出來。我查 `r4-snapshot.patch`,沒有 `governance/residual-index.json` 或 `docs/.governance-log.jsonl` 的改動,所以這份差異裡沒有可逐條回答的新增殘留。

本席的臨時目錄已照指定指令刪除,repo 沒有改動。

結束
