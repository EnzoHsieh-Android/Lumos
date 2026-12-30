severity: major

### 1. 比工作目錄差異時丟掉入口接上的防護設定,考題照樣全綠

severity: major

blocking: 是

引句:「本尊與複本都不改寫;兩個版本之間的比對不多做複本;用完複本會清掉。」

依據: repro: 在程式副本改 `scripts/lumos` 的 `_git_diff_env` 最後一行,讓回傳的 `GIT_CONFIG_PARAMETERS` 只剩 `'diff.autoRefreshIndex=true'`,不再接 `base` 原有的值,然後跑 `python3.14 scripts/test_lumos.py -k t_git_entry_env`
```
t_git_entry_env ['166 passed, 0 failed']
```

- **壞在哪**:`scripts/lumos:98843` 是唯一一處重組 `GIT_CONFIG_PARAMETERS` 的地方。改壞後,所有「跟工作目錄比」的 git diff 都拿不到入口那一整組防護,使用者自己用同一個變數帶的設定也一起不見。這違反必守條件 ② 和這次改動的主要目的。
- **現行程式**:這一行目前是對的,缺的是考題。
- **建議補的一題**:走 `_git_diff_env` 拿到環境後,斷言使用者原有的項目還在,而且 `_GIT_ENTRY_CONFIG` 每一項仍排在使用者的後面,只多一項 `diff.autoRefreshIndex=true`。最好再實際用那份環境問一次 `git config --get`。

歸因:未判定。修前 5458bd4d 的同一行一模一樣(`git show 5458bd4d:scripts/lumos | grep -nF '"GIT_CONFIG_PARAMETERS": f"{base.get'` 得到第 98815 行),但我沒在修前版跑這個改壞。

### 2. 「複本被清掉就重做」那個判斷拿掉,考題照綠

severity: minor

blocking: 否

引句:「②同一個行程裡索引變了,下一次比差異就看到新的;③fork 出去的子程序正常結束」

依據: repro: 把 `if not os.path.isfile(_GIT_DIFF_IDX.get(key, "")):` 改成 `if key not in _GIT_DIFF_IDX:`,跑下面兩組考題
```
t_git_entry_env_index_copy ['8 passed, 0 failed']
t_git_entry_env_diff ['20 passed, 0 failed']
```

- **壞在哪**:程式註解寫明要處理「被別的收尾清掉了(工作樹模式結束時)」,但沒有考題先刪掉複本、再比一次差異。
- **改壞的後果**:`GIT_INDEX_FILE` 會指到不存在的檔,git 當成空索引,名單就是錯的。
- **建議補的一題**:同一個行程裡刪掉複本資料夾後再問一次,名單要不變。

歸因:有證據的修復回歸(僅指考題缺口)。`grep -nF 'os.path.isfile(_GIT_DIFF_IDX.get'` 在修前版找不到,修後版在第 98835 行。

### 3. 守衛③接受「把 GIT_ 變數全濾掉」的環境

severity: minor

blocking: 否

引句:「ok = lambda x: "environ" in x or "_env(" in x」

依據: repro: 把守衛函式單獨載入,餵一段 `env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}` 的 git 呼叫
```
env []
```

- **壞在哪**:只要寫法裡出現 `environ` 就放行。上面這種寫法會把入口設的每一項都拿掉,守衛卻不紅。
- **範圍**:`_git_foreign_env()` 這類名字含 `_env(` 的也會過。
- **現況**:我沒有找到主程式裡已經這樣寫的 git 呼叫。

歸因:未判定(沒在修前版跑)。

### 4. 守衛⑥遇到展開的選項清單就不檢查

severity: minor

blocking: 否

引句:「ends = [x for x in el if not x.startswith("'-")]」

依據: repro: 餵 `sp.run(['git','diff',*o,'HEAD'])` 給 `_gee_bare_diffs`
```
star []
```

- **壞在哪**:`*o` 被算成一個版本,加上 `HEAD` 就成了兩端,於是當作「兩個版本之間」放過。這種寫法其實是跟工作目錄比。
- **建議**:`*` 開頭的元素不要算進 `ends`。

歸因:未判定(沒在修前版跑)。

### 5. 守衛⑨只看有沒有呼叫,不看結果有沒有用

severity: minor

blocking: 否

引句:「asked = {own[n] for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func) == "_git_custom_merge"}」

依據: repro: 餵一段「呼叫 `_git_custom_merge(r)` 但丟掉回傳值,接著照樣重演合併」的函式給 `_gee_remerge`
```
remerge []
```

- **壞在哪**:行為考題只看到一處設了自訂合併程式(`test_047_nodehome_optional.py:1431`,走 `_nodehome_merge_own_changes`)。對 `scripts/lumos_tests` 與 `test_lumos.py` grep `.driver`,沒看到第二處。
- **缺口**:另一個呼叫端 `_codeloop_own_changes`(`scripts/lumos:106339`)看起來只靠這條靜態守衛。我沒有實際改壞它跑行為考題,**未能重現**,所以列 minor。
- **建議**:給這個呼叫端補一題行為考題。

歸因:未判定。

## 三個核對問題

1. **原問題的修復有什麼行為證據?** 部分有。
   - 未改動的被審版本上,`-k t_git_entry_env` 第一次是 163 過 2 紅。兩紅來自我的稀疏取出少了 `configs/` 與部分 `docs/`。
   - 補齊後單跑那兩支:`_exceptions` 27 過 0 紅,`_source` 45 過 0 紅。
   - 上一輪各項發現的原始案例我沒看,也沒逐一對照。
2. **正常、錯誤與相鄰路徑還成立嗎?** 抽查的這幾種成立。用臨時專案走入口後的 `_lens_git(..., 'diff', '--name-only', 'HEAD')`,只動過時間的檔都沒被列入:
   - split index,`.git` 裡的索引檔清單前後不變。
   - `GIT_INDEX_FILE` 給相對路徑,從根目錄與子目錄各問一次。
   - 路徑含空白、單引號、換行、中文。
3. **同一案例修前、修後各是什麼結果?** 未判定。我沒在修前版跑任何考題。

## 沒驗

- **自訂合併程式判斷的兩個改壞**:
  - 「判不了當作沒有」那版,守衛考題照綠(45 過),但 `-k t_nodehome` 超過 300 秒沒跑完。
  - 「名稱正則收窄」那版跑到一半,我中止了。
- **`_git_diff_env` 的 `unset` 參數**:拿掉後 `index_copy`、`diff`、`own` 三組照綠。我沒找到會受影響的實際呼叫端,所以不列發現。
- **其他沒試的**:`GIT_CONFIG_COUNT` 給 0、負數、非數字或少一組鍵值;非 UTF-8 路徑;舊版 git;自動鉤子與四支改斷言舊考題的改壞。

## 固定席與 pitfalls

- **固定席**:這次沒附節點(鏡頭計算超時),沒有可判的。
- **pitfalls 開檔有沒有關**:`_git_diff_env` 建 `index.lock` 用的是 `with open(..., "x")`,會確定關閉。

## 清理

- 已刪我的程式副本 `/tmp/lumos-seat-work/code-git入口環境/邊界-sonnet/r`,以及兩個確認是我跑出來的紅燈現場(`gctl-run-y3yweoy8`、`gctl-run-g8qeap7u`)。
- 被中止的 `t_nodehome` 可能另外留了一個 `gctl-run-*`。系統暫存區裡這類資料夾很多,分不出哪個是我的,所以沒動。
