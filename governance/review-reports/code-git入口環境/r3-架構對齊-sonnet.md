severity: major

### 1. 入口多改了 GIT_PAGER,測試執行器那份對照清單沒有跟著加,被審版本有一支測試是紅的

severity: major

blocking: 是

引句:「_LUMOS_ENTRY_ENV = ("GIT_NO_REPLACE_OBJECTS", "GIT_GRAFT_FILE", "GIT_DIFF_OPTS", "GIT_EXTERNAL_DIFF", "GIT_OPTIONAL_LOCKS", "GIT_CONFIG_PARAMETERS")」

依據: repro: `python3.14 scripts/test_lumos.py -k t_lumos_inproc_main_keeps_git_entry_env`(在 e90e8d661 的乾淨複本跑)

```
✗ 執行器存回的清單等於入口改的變數  ['GIT_CONFIG_PARAMETERS', 'GIT_DIFF_OPTS', 'GIT_EXTERNAL_DIFF', 'GIT_GRAFT_FILE', 'GIT_NO_REPLACE_OBJECTS', 'GIT_OPTIONAL_LOCKS', 'GIT_PAGER'] vs ('GIT_NO_REPLACE_OBJECTS', 'GIT_GRAFT_FILE', 'GIT_DIFF_OPTS', 'GIT_EXTERNAL_DIFF', 'GIT_OPTIONAL_LOCKS', 'GIT_CONFIG_PARAMETERS')
2 passed, 1 failed
```

專案的做法是:`scripts/test_lumos.py:602` 這份清單要跟 lumos 入口實際改的變數一致,有測試比對。`scripts/lumos:121685` 的 `_GIT_ENTRY_ENV` 有 `GIT_PAGER`,清單裡沒有。結果有兩個:
- 這支測試紅,雲端跑全套時過不了。
- 測試行程內呼叫 `main()` 之後,`GIT_PAGER=cat` 會留給後面的測試。

歸因:有證據的原有漏查(本分支較早就帶進來,不是這一輪修補造成的)。同一條指令在修前 6ee44bb 與修後 e90e8d661 都是 2 passed、1 failed,輸出相同。

### 2. ⚠ 索引複本的收尾用了主程式別處沒有的 atexit 登記

severity: minor

blocking: 否

引句:「atexit.register(lambda: os.getpid() == me and shutil.rmtree(box, ignore_errors=True))」

依據: file: `scripts/lumos:98842`

鄰居的暫存資料夾用 `with tempfile.TemporaryDirectory`(例如同一份 diff 的 `_nodehome_index_tree`),或 `mkdtemp` 配 `finally`(`_dotnet_child_tmp` / `_dotnet_child_tmp_drop`)。主程式只有這一處 `atexit.register`。

照嚴重度錨,「第二種做法」該算 major。但函式說明寫了理由(一份複本整個行程共用、提交檢查會 fork),也沿用了既有的 `borrowed_dirs` 登記與 `_LINT_NEW_STALE_SEC` 時限。我判不準,標 ⚠ 交編排者決定要不要收。

歸因:有證據的原有漏查。用 `git show <版本>:scripts/lumos | grep -c` 查這一行,修前 6ee44bb 與修後都是 1。

### 3. 「兩份不信任清單差在哪」的註解漏了一項

severity: minor

blocking: 否

引句:「它那份經環境變數 GIT_CONFIG_PARAMETERS 涵蓋鉤子開的所有子程序,值給空字串;這裡由呼叫端放在 git 命令列。差異只有三處:」

依據: file: `scripts/lumos:54943`

註解列的三處是 `core.hooksPath`、`core.fsmonitor`、`log.diffMerges`。這份 diff 把 `log.showSignature` 加進鉤子清單,給空值;主程式 `_GIT_UNTRUSTED_FIXED` 寫的是 `log.showSignature=false`。這個寫值差異沒列在裡面。git 對兩者都當成關掉,行為沒有差,只是註解說「只有三處」不準。

歸因:有證據的原有漏查。`git show` 比對:兩版鉤子清單都含 `"log.showSignature"`;修前註解寫「差異只有兩處」,修後寫「三處」,兩版都沒列這一項。

## 三問

**1. 分層與依賴方向:跟鄰居一致。**
- 鉤子不匯入主程式,各自用 `_hookshared._harden_git_env`(`scripts/hooks/claude/_hookshared.py:197`、`memory-sweep.py:1104`),跟 `check-graph-sync.py`、`stop-lint-hook.py` 相同。
- `_git_diff_env`(`scripts/lumos:98848`)查索引走既有的 `_lens_git`(`:98891`)。
- `_nodehome_index_tree`(`:67448`)走 `_nodehome_git`(`:67440`)。
- 配套模組 `test_quality.py` 沒有反向匯入主程式,由入口把還原過的環境交給它。
- 沒看到跨層直呼。

**2. 命名與錯誤處理:大致一致。**
- `RUNS_PROJECT` 放在 `HELP_WHEN`(`:121046`)旁,鍵用完整指令路徑,同 `EVIDENCE_NEEDS`。
- 失敗回 `None`、用「提醒:」開頭講一句,跟鄰居相同。
- 新測試分檔 `test_git_entry_env.py` 照「不帶編號」的檔頭規定。
- 不一致的地方是第 1 條(對照清單)與第 3 條(註解)。

**3. 第二種做法:只有第 2 條標 ⚠。**
- `_git_custom_merge`(`:67854`)是把原本寫在裡面的檢查抽出來共用。
- `_lens_git` 的 `hooks=True` 是在既有包裝上加參數。

不對齊共 3 條,其中 major 1 條。

## 修訂輪三問

**① 原問題的修復有什麼行為證據?** 本席只跑了這幾支,每支單獨以 `-k` 跑:

| 測試 | 結果 |
|---|---|
| `t_git_entry_env_index_tree_same_as_git` | 23 passed |
| `t_git_entry_env_hooks_same_items` | 2 passed |
| `t_git_entry_env_merge_diff_format_fixed` | 2 passed |
| `t_git_entry_env_home_check_index_untouched` | 3 passed |

這些涵蓋暫存區快照、鉤子同一組項目、合併提交比法。其餘修補點(複本時間計入上限、開場清掃講出來、掃原始碼守衛的四種寫法、體檢措辭)我沒跑,未判定。

**② 正常、錯誤與相鄰呼叫路徑還成立嗎?** 未判定。第 1 條是一支紅的測試,其他路徑我沒有逐條跑。

**③ 新發現在修前、修後各是什麼結果?** 三條在兩版都存在,證據寫在各條的歸因行。

## 固定席與 pitfalls(只從架構角度判)

- `guard-kill`、`lumos-cli-read`、`lumos-cli-lifecycle`、`bound-tests-gate`、`測試假綠形態`:本席沒看到分層或做法上牴觸它們宣稱的合約。合約綁定的測試我沒跑,行為面未判定。
- `pitfalls-code-loop`、`記憶過期清掃`:改動沿用既有包裝與鉤子寫法,沒有另開一套。
- 事故 `code-loop守衛main-direct盲區`:這份 diff 在本鏡頭下沒有碰到它的判定方式。
- 超出上限只列名的節點:未逐篇讀。
- pitfalls 開檔那條:`_git_diff_env` 的鎖檔用 `with open(..., "x"): pass`,有確定關閉。

我的臨時複本 `r` 與兩次跑紅留下的 `gctl-run-*` 現場都已刪除,沒有改動被審的 repo。
