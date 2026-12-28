severity: major

### 1. 守衛第⑥項抓不到沒寫任何版本的 `git diff`

severity: major

blocking: 是

引句:「if len(ends) == 1 and ".." not in ends[0] and not any(k.arg == "env" and "_git_diff_env(" in ast.unparse(k.value) for k in n.keywords):」

依據: repro: 用 `ast` 從 `scripts/lumos_tests/test_git_entry_env.py` 取出守衛的 `bare_diffs`,用 `python3.14` 餵兩段原始碼字串
```
bare_diffs "subprocess.run(['git','-C',r,'diff','--name-only'])" -> []
bare_diffs "subprocess.run(['git','diff','--name-only', rng])" -> ['1 rng']
```

守衛只在版本參數恰好一個時要求帶 `_git_diff_env`。零個版本的 `git diff` 一定是跟工作目錄比,照平常寫法新增一處直接呼叫、不帶環境,守衛是綠的。入口關了 `diff.autoRefreshIndex`,那一處會把只動過時間的檔也列成改動,違反「自己專案結果跟改前一樣」。現有程式沒有這種漏接(見下面第 3 項),缺的是對新增呼叫的保護。修法是把條件改成 `len(ends) <= 1`,並豁免 `--cached`、`--staged`。

### 2. 掃原始碼的守衛還有幾種寫法看不到

severity: minor

blocking: 否

引句:「and n.func.value.id.strip("_") in ("subprocess", "sp", "wsp", "os")):」

依據: repro: 同上,餵守衛的各個函式
```
import subprocess as proc; proc.run(c, shell=True)            -> []
from subprocess import run; run(c, shell=True)                -> []
subprocess.getoutput(c)                                       -> []
def run_doctor: subprocess.run(c, shell=True)                 -> []
env=_git_user_env() 後又改成 dict(os.environ) 再傳入            -> []
unhooked: ['git','-C',w,'-c','a=b','checkout',…]              -> []
unhooked: subprocess.check_output(['git','checkout',…])       -> []
unhooked: _nodehome_git(r,'checkout',…)                       -> []
writers:  cmd=['git','read-tree','HEAD']; subprocess.run(cmd) -> set()
```

守衛的涵蓋範圍如下(位置 `scripts/lumos_tests/test_git_entry_env.py`):
- **掃哪些檔**:只掃 `scripts/lumos`。鉤子、`test_quality*.py`、`evidence_sparse.py` 等配套檔都不掃。
- **認哪些寫法**:只認 `subprocess`、`sp`、`wsp`、`os`(前後可帶底線)的屬性呼叫。別名、`from` 匯入、`getoutput`、`os.spawn*`、`asyncio` 都看不到。
- **①豁免**:
  - 第一個參數是字面 `["git", …]` 的呼叫。
  - `_GEE_TOOL_SPAWNS` 名單內的整支函式,含很大的 `run_doctor`,裡面新增使用者命令也放行。
  - `_lint_spawn` 的 `shell=False` 那處。
  - `_choice_shard_popen`。
  - 環境存進變數時,只要同一函式裡出現過 `X = _git_user_env(` 字樣就算。
- **③**:只抓字面字典、不含 `**`、呼叫文字前 60 字含 git 的情況。
- **④**:只看函式內字串常數、認得的動詞表。指令先存進變數就看不到,`add`、`rm`、`apply`、`restore`、`sparse-checkout` 不在表內。
- **⑤**:只看 `subprocess.run`、`sp.run`、`_lens_git`。`Popen`、`check_output`、其他包裝、帶 `-c` 的寫法都漏。

### 3. 「測試品質的執行」那條測試繞過了實際接線

severity: minor

blocking: 否

引句:「m._tq_user_env(a)\nq.run_capture_command(a.command, a.timeout, env=a.user_env)」

依據: file: `scripts/lumos_tests/test_git_entry_env.py:146`、`scripts/test_quality.py:361`

測試自己呼叫 `run_capture_command` 並傳 `env`,沒有經過 `capture()`。守衛又不掃 `test_quality.py`。搜尋其他 `test_*.py`,沒有別處提到 `user_env`。所以刪掉第 361 行的 `env=getattr(args, 'user_env', None)`,照靜態判讀測試仍會綠,而使用者的測試指令會拿到入口的環境。未能重現(本席不做改壞實驗),嚴重度自降一級。

### 4. 記憶清掃鉤子的抓遠端會讓專案掛鉤看到防護過的環境

severity: minor

blocking: 否

引句:「from _hookshared import _harden_git_env   # 自己叫的 git 不吃被打開那個資料夾會叫程式的設定」

依據: file: `scripts/hooks/claude/memory-sweep.py:228`

這支鉤子會跑 `git fetch`,而抓遠端會叫起專案的 `reference-transaction` 掛鉤。這次新增的 `_harden_git_env` 設在整個行程上,之後沒有任何地方還原。掛鉤裡的 git 會多出 `diff.autoRefreshIndex=`、`core.fsmonitor=`、`diff.external=` 與 `GIT_OPTIONAL_LOCKS=0`,不符合必守條件①。主程式對同類的抓取用的是 `hooks=True`。⚠ 掛鉤實際看到什麼沒查,需要實測。

### 5. `lint-new --worktree` 跑的是宣告的檢查命令,但沒有還原環境

severity: minor

blocking: 否

引句:「if fn in _GEE_TOOL_SPAWNS or (fn == "_lint_spawn" and "shell=False" in text):   # 參數清單版是 Lumos 挑的工具,照帶防護」

依據: file: `scripts/lumos:59939`

參數清單版的 `argv` 是 `_lint_wt_argv(cmd, …)` 從專案宣告的命令切出來的,不是 Lumos 自己挑的工具,所以這句註解不準。它拿到的是入口環境,這次比改前多了三項設定。收工鉤子那條路(`stop-lint-hook.py` 先 `_harden_git_env` 再叫 `lumos`)也一樣:內層會把鉤子設的值記成使用者原本的。⚠ 如果這是刻意的(工作樹模式不信任那個資料夾),應寫明是條件①的例外;檢查工具自己叫 git 時結果有沒有差,需要實測。

## 接線核對結果

**1. 叫 git 的地方**(只算直接開子程序的點,包裝函式的呼叫端不重複算)

| 範圍 | 總數 | 吃入口或防護環境 | 刻意還原(掛鉤環境) | 兩者都沒有 |
|---|---|---|---|---|
| `scripts/lumos` | 102 | 95 | 7 | 0 |
| `scripts/hooks/claude/` | 8 | 2 | 0 | 6 |

- **`scripts/lumos` 的 95 處**:78 處直接繼承,17 處走 `_git_diff_env` 或 `_lens_git`,底子仍是入口環境。
- **掛鉤環境的 7 處**:`scripts/lumos` 的 36259、39295、46162、46223、46232、48424、48430。另外 89799 透過 `_lens_git(hooks=True)` 還原。
- **入口設定之前就叫 git**:`scripts/lumos` 是 0。模組層的 `_py_floor_gate` 只找 Python。
- **鉤子有防護的 2 處**:`check-graph-sync.py:338`、`memory-sweep.py:195`。
- **鉤子沒防護的 6 處**:
  - `_hookevent.py:149`
  - `bypass-ask-hook.py:643`
  - `ci-status-hook.py:30`
  - `ci-status-hook.py:216`
  - `impact-hook.py:809`
  - `lumos-entry-hook.py:22`
- **這 6 處的性質**:用途是 `rev-parse`、讀設定、查遠端網址。`_hookevent.py:149` 在收工類鉤子裡也早於防護設定。
- **配套檔**:
  - `evidence_sparse.py` 的 git 由主程式注入的 `_lens_git` 執行,有入口環境,且掛鉤資料夾指到空。
  - `query_launch.py`、`shared_build.py`、`push_queue.py`、`test_quality*.py` 沒有直接叫 git。
  - `cloud_run.py`、`merge_pr.py`、`suite_split.py` 是本 repo 的開發工具,把主程式當模組載入或直接叫 git,不經入口設定。
- **沒查**:`scripts/hooks/` 底下的 shell 掛鉤(由 git 叫起,不在本次列的範圍)。

**2. 還原的呼叫叫的是什麼**(核對結果都對得上)
- **使用者的測試、建置、檢查命令**:`_kill_run`、`_lint_spawn` 的 shell 版、`_xcb_build`、`_xct_call`、`cmd_dotnet_sarif`、`test-quality capture`。
- **再叫一層 lumos**:48438、100348、101797、118995、119025、115647。
- **會叫起掛鉤的 git**:開工作樹、取出、拉、抓、複製。
- **叫了使用者命令卻沒還原**:見第 5 條;掛鉤方面見第 4 條。

**3. 跟工作目錄比的差異**:沒有發現漏接。
- 直接呼叫中範圍可能是單一版本的,都帶了 `_git_diff_env`。
- `_nodehome_git`、`_ns_git`、`_note_reread_git`、`_lens_git_dl`、`_fix_git_z` 最後都進 `_lens_git`,由它自動套用。
- 沒帶的幾處是 `--cached`、`--staged` 或兩個版本之間(8835、8836、90273、90579、106471),本來就不需要。

**4. 守衛範圍**:見第 1、2 條。

## 圖譜固定席與 pitfalls

- **固定席**:派工詞尾端沒有附筆記,無可判。
- **pitfalls 唯一一條風險型樣**(`scripts/lumos` 98810 附近開檔):`_git_diff_env` 用 `with open(..., "x")`,會確實關閉,不影響。其餘風格提醒本席沒看。
- **本席限制**:這是接線核對,沒做攻擊面實測,也沒跑任何測試。repo 沒有改動;自己在 `/private/tmp` 建的暫存腳本與清單已刪。
