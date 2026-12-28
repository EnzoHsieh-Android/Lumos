severity: major

### 1. 測試品質執行那條路的接線沒有考題守,拿掉任一處照綠,使用者的測試會拿到 Lumos 的 git 環境

severity: major

blocking: 是

引句:「f"a = N(command={argv!r}, timeout=60)\nm._tq_user_env(a)\nq.run_capture_command(a.command, a.timeout, env=a.user_env)\n")」

依據: repro: 在程式副本做兩種改壞,各跑 `python3.14 scripts/test_lumos.py -k t_git_entry_env_user_commands`,再走一次真的 CLI
```
改壞 A:scripts/lumos main() 的 `_tq_user_env(args)` 換成 `pass`
  → 5 passed, 0 failed
改壞 B:scripts/test_quality.py capture() 的 env=getattr(args,'user_env',None) 改成 env=None
        (同步更新 _TEST_QUALITY_BUNDLE_DIGESTS;不更新的話紅的是完整性檢查,不是這支考題)
  → ✓ 測試品質的執行:跟不經過 Lumos 完全一樣;5 passed, 0 failed

真的跑 `lumos test-quality capture … -- python3.14 run.py`,run.py 記下自己看到的 GIT_* 變數:
  原版:  {'GIT_EXTERNAL_DIFF': '/x/ext'}
  改壞 A:{'GIT_NO_REPLACE_OBJECTS': '1', 'GIT_GRAFT_FILE': '/dev/null/lumos-no-grafts',
           'GIT_OPTIONAL_LOCKS': '0', 'GIT_CONFIG_PARAMETERS': "'core.fsmonitor=' 'diff.external=' 'diff.autoRefreshIndex='"}
```

考題自己組 `args`、自己呼叫 `_tq_user_env`,再直接呼叫 `run_capture_command`。`main()`(`scripts/lumos` 約 123249 行)和 `test_quality.capture` 這兩段真正的接線都沒跑到。掃原始碼的守衛也管不到,因為開程序的地方在 `test_quality.py`。同一支裡那行 `test-quality capture --help` 的結果 `r` 完全沒被使用。

這破壞的是必守條件①。修法是讓考題真的跑 CLI 的 `test-quality capture`。

### 2. 「改索引的指令只准在列好的地方」漏掉 `git add` 這類最常見的寫入,前面多帶 `-c` 也抓不到

severity: major

blocking: 是

引句:「verbs = {"read-tree", "update-index", "write-tree", "update-ref", "checkout", "switch", "reset", "stash", "commit", "merge", "rebase", "fetch", "pull", "worktree"}」

依據: repro: 在 `scripts/lumos` 加一支新函式後跑 `-k t_git_entry_env_source_guard`
```
def _m_new1(root):
    _lens_git(root, "add", "-A")
    subprocess.run(["git", "-c", "a.b=c", "-C", root, "update-index", "--refresh"])
→ 12 passed, 0 failed
```

有兩個漏洞:
- 動詞清單沒有 `add`、`rm`、`mv`、`restore`、`apply`。
- `ws[:4]` 只看前四個字串常數。`["git","-c",k,"-C",root,"update-index"]` 的前四個是 `git`、`-c`、`a.b=c`、`-C`,動詞落在外面。

考題說明寫的是「會改索引或參照的 git 指令只准出現在列好的地方」,新增一處最典型的 `git add` 卻照綠。應該用 `_git_verb_at` 那套跳過全域選項的方式找子命令,並補齊動詞。

### 3. 「開使用者指令沒還原就紅」的守衛,換個匯入別名或放進白名單同名函式就漏

severity: major

blocking: 是

引句:「and n.func.value.id.strip("_") in ("subprocess", "sp", "wsp", "os")):」

依據: repro: 在 `scripts/lumos` 加兩支函式後跑 `-k t_git_entry_env_source_guard`
```
def _m_new2(cmd):
    import subprocess as subproc
    subproc.run(cmd, shell=True)

def spawn(cmd):
    subprocess.run(cmd, shell=True)
→ 12 passed, 0 failed
```

- 只認四個接收者名字。其他別名、`from subprocess import run`、`os.spawn*` 都看不到。
- 白名單用裸函式名比對,`spawn`、`forward`、`run_doctor`、`enforcement_status` 這些函式裡以後新增任何使用者指令都直接放行。`run_doctor` 很大,這個洞是實在的。

多個還原點(xcodebuild、dotnet、bootstrap 轉呼叫等)只有這支守衛在看。修法:
- 從 AST 的 import 節點收集 `subprocess` 的所有別名。
- 白名單改成「函式名加第一個參數的寫法」,或加上每支函式預期的呼叫數。

### 4. 索引複本必須保留原檔時間,改成不保留時間照綠,結果是漏掉沒提交的改動

severity: major

blocking: 是

引句:「check("複本也沒被改寫", out[3] == was[0], (out[3], was[0]))」

依據: repro: 把 `_git_diff_env` 的 `shutil.copy2` 改成 `shutil.copyfile`,跑 `-k t_git_entry_env`;再在同一秒內「改檔、add、提交、同大小再改一次」,用 `_lens_git` 跑 `diff --name-only HEAD`
```
改壞後考題:73 passed, 0 failed
原版:    racy diff: ['f']
改壞後:  racy diff: []        ← 真的有改動,Lumos 說沒有
```

考題只驗複本的內容雜湊,沒驗時間。它的現場先 `sleep(1.1)` 再 touch,所以碰不到 git 的「剛寫過的檔要重看」這條路。被測程式的說明文字寫明這件事是靠 copy2 保住的(必守條件③),需要一支同秒同大小改寫的考題。

### 5. 索引複本的快取鍵拿掉時間、大小、檔號照綠,同一個行程裡索引變了還在用舊複本

severity: major

blocking: 是

引句:「本尊與複本都不改寫;兩個版本之間的比對不多做複本;用完複本會清掉。」

依據: repro: 把 `key = (src, st.st_mtime_ns, st.st_size, st.st_ino)` 改成 `key = (src,)`,跑 `-k t_git_entry_env`;再在同一行程裡做「diff HEAD → git add 新檔 → diff HEAD」
```
改壞後考題:73 passed, 0 failed
原版:    first: []   after git add: ['new']
改壞後:  first: []   after git add: []
```

沒有任何考題在兩次差異之間改過索引。長時間的指令(跑測試、別的會談同時 add)會讀到過期的名單。補一條「add 之後再比一次」即可。

### 6. 凍結計劃那條「路徑中間是一般檔」的考題是空的

severity: minor

blocking: 否

引句:「check("路徑中間是一般檔:做不到就回 None", m._spec_freeze_build(root, head, "docs/擋路/x.md", "100644") is None, "")」

依據: repro: 把 `if old and (kind == b"tree") == last:` 改成 `if False:`,跑 `-k t_git_entry_env_spec_freeze`
```
10 passed, 0 failed
```

磁碟上沒有 `docs/擋路/x.md`(`擋路` 是一般檔),所以第一步 `hash-object` 就失敗回 None,走不到逐層比對。這正是 `Systems/測試假綠形態` 說的「現場走不到被測分支」。

中間層是檔案的情形,拿掉判斷後還有 `ls-tree` 失敗兜底。沒有兜底的是「放檔案的地方在 HEAD 是目錄」:它會把整個子目錄換成一個檔,這一支沒有考題。要造它,得讓 HEAD 裡是目錄、工作樹上是檔案。

### 7. 使用者設成空字串的變數沒有考題,「空字串」與「沒設」混掉照綠

severity: minor

blocking: 否

引句:「使用者原本沒設的變數還原後不存在;入口跑兩次不會把自己設的值當成使用者的」

依據: repro: 把 `_git_user_env` 的 `if user is None:` 改成 `if not user:`,跑 `-k t_git_entry_env_user`
```
9 passed, 0 failed
```

使用者帶 `GIT_OPTIONAL_LOCKS=""` 或 `GIT_EXTERNAL_DIFF=""` 時,改壞後他的測試裡這些變數會整個消失,跟「不經過 Lumos 完全一樣」不符。現行程式是對的,只缺一條空字串案例。實際影響小,所以列 minor。

---

### 我看了什麼
- 745 行考題包全部讀完,並讀了 `scripts/lumos` 裡入口環境、`_git_diff_env`、`_lens_git`、`_spec_freeze_build` 等段落。
- 現行版本跑 `-k t_git_entry_env`(73 過)、`t_lumos_entry_git`(11 過)、`t_lumos_inproc_main_keeps`(3 過)、`t_pitfalls_ignores_git_external`(7 過)。`t_reread_fp_children` 只看到排隊訊息,沒看到結果,不算驗過。
- 被改斷言的四支舊考題沒有發現實質變弱:
  - `t_lumos_entry_git_external_diff_ignored` 的第①條帶了兩個旗標後不再能單獨抓到漏拿掉變數,但第②條補上了。
  - 另外三支改成斷言使用者看得到自己的值,跟必守條件①一致。
- 在鏡頭範圍內沒有發現需要寫私下細節的「仍會執行對方指令」路徑,所以沒有產生該檔。我沒有另做完整的攻擊面盤點。
- 我的程式副本(含實驗資料夾)已刪除。測試套件自己在系統暫存區留下的目錄我沒有清。

### 圖譜固定席與 pitfalls 清單判定
- `lumos-cli-lifecycle`(重新注入只覆蓋標記之間):這份 diff 不碰注入邏輯,不影響。入口環境的翻案說明由考題引到該篇,筆記內容我沒有核對。
- `lumos-cli-read`(search 預設排除 superseded):不碰搜尋,不影響。
- `guard-kill`(結束碼優先序、`--json` 純淨):只換了跑測試時的環境,讀程式看不影響;我沒有跑它綁的考題。
- `bound-tests-gate`(紅或懸空就擋):只換執行器的環境;改過的兩支 bound-tests 考題中,`t_pitfalls_…` 跑過是綠的。
- `測試假綠形態`(翻紅釘要配前置斷言):第 6 條就是一例違反。
- `測試執行器`:存回清單擴成六個變數,`t_lumos_inproc_main_keeps` 綠,不影響。
- `code-loop守衛main-direct盲區` 與其餘只列名的節點:這份考題包只改斷言與新增考題,沒有動它們描述的行為。
- pitfalls:
  - ruff 那批是風格提醒,不列發現。
  - 風險型樣那條(開檔有沒有確定關):`index.lock` 用 `with open(..., "x")`,有關閉。
