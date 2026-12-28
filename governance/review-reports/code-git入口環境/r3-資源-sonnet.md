severity: major

### 1. 提交前查「每支檔有家」在群組共用的專案裡,建出的物件子目錄少了群組寫入權

severity: major

blocking: 是

引句:「Path(box, "config").write_text("[core]\n\trepositoryformatversion = 1\n[extensions]\n\tobjectformat = sha256\n" if at[0] == "sha256" else "", encoding="utf-8")」

依據: repro: `bash cli.sh <空目錄> <版本的 scripts/lumos>`
```
# cli.sh 做的事(HOME 與 GIT_CONFIG_GLOBAL 指到臨時目錄):
#   git init --shared=group p → 提交 src/a.py → 暫存新檔 src/b.py
#   python3.14 <lumos> home check --staged --repo p
#   find p/.git/objects -type d -name '??' ! -perm -g+w
== 修前 6ee44bb14
每支檔有家:這個專案沒有圖譜,跳過
count-not-group-writable:        0
== 修後 e90e8d661
每支檔有家:這個專案沒有圖譜,跳過
drwxr-xr-x  .../p/.git/objects/d3
drwxr-xr-x  .../p/.git/objects/d2
count-not-group-writable:        2
```

- **壞在哪**:`_nodehome_index_tree`(`scripts/lumos`)在空的 git 資料夾裡跑 `write-tree`,物件寫進專案真正的物件庫。那個資料夾的設定是自己寫的,專案本機的 `core.sharedRepository` 沒帶過去。
- **後果**:新開的 `objects/xx` 只有建立者能寫。樹物件此時已經存在,接著的 `git commit` 不會重寫,目錄權限就一直留著。同一個物件庫的其他群組成員之後要在那個子目錄寫物件,會因沒有權限而失敗。「別人寫入失敗」這一步我沒有用第二個帳號實跑,上面實測到的是目錄權限。
- **影響範圍**:沒有圖譜的專案也會中,因為快照在查圖譜之前就算了。修前直接用專案自己的 `git write-tree`,沒有這個問題。這違反必守條件③。
- **修法**:讀出專案的 `core.sharedRepository`(它只是權限值,不是程式),寫進臨時資料夾的 `config`。
- **測試缺口**:`scripts/lumos_tests/` 裡搜 `sharedRepository`、`shared=group` 沒有任何命中。現有的「編號跟 git 一樣」那支不看檔案權限。

歸因:有證據的修復回歸。查證命令有兩條:
- 上面的 `cli.sh`,兩版各跑一次,結果是 0 對 2。
- `git show 6ee44bb14…:scripts/lumos | grep -n write-tree`,修前是 `index_before = _nodehome_git(root, "write-tree")`。

### 三問

**① 原問題的修復有什麼行為證據?**
在被審版本的稀疏副本上跑 `python3.14 scripts/test_lumos.py -k <名>`:

| 測試 | 結果 |
|---|---|
| `t_git_entry_env_home_check_index_untouched` | 3 passed |
| `t_git_entry_env_index_tree_same_as_git` | 23 passed |
| `t_git_entry_env_diff` | 22 passed |
| `t_git_entry_env_index_copy` | 14 passed |

索引不被改寫、快照編號與 git 一致這兩點成立。第二支第一次跑時 `TMPDIR` 指在中文路徑底下,出現 22 passed、1 failed;改用預設暫存區重跑是 23 passed,第一次紅的原因我沒有追。

**② 修補處的正常、錯誤與相鄰呼叫路徑還成立嗎?**
- 正常路徑除上面那條權限問題外,上表的測試都過。
- `t_git_entry_env_source_guard` 是 48 passed、1 個 EXCEPTION。我推測是稀疏副本沒取出 `configs/`,而 `_gee_only_whitelisted` 要讀它;我沒有驗證,這一支算未判定。
- blob:none 加稀疏簽出的小專案上,`_nodehome_index_tree` 與 `git write-tree` 編號相同。那個案例裡沒有缺物件,所以缺物件的情形未判定。

**③ 同一案例修前、修後的結果?**
修前 0 個非群組可寫目錄,修後 2 個。

### 資源面其他觀察(不列發現)

- **分開存的索引**:每次呼叫會把所有 `sharedindex.*` 整批複製,提交前跑兩次。造出 16 份、共 28 MB 時,`_nodehome_index_tree` 耗時 0.07 秒,`git write-tree` 是 0.25 秒,沒有可指認的失敗。
- **索引複本清理**:讀程式看,正常結束、例外、Ctrl-C 走 `atexit` 或 `with`。被強制停掉的殘留,靠下一次比工作目錄差異時掃掉超過一天的。只看暫存區的流程不會觸發這個掃描,但殘留只在被強殺時產生、大小約等於一份索引。
- **檔案時間全變時**:每個比工作目錄的差異都會重讀內容。函式說明已把它寫成接受的代價;逐檔的差異帶路徑限定,只重看那一支。
- **時間預算**:`_lens_git` 與 `_sc_numstat` 有把準備複本的時間扣掉。其他直接呼叫 `subprocess.run` 的地方沒扣,但多半傳兩個版本的範圍,會在開子程序前就返回。

### 固定席與 pitfalls 逐條判定

- **`Systems/guard-kill`**:rc 優先序與 `--json` 純淨兩條合約,讀 diff 看只改了子程序拿到的環境與還原用的 `git checkout` 環境,不影響。
- **`Systems/lumos-cli-read`**(搜尋排除作廢節點)、**`Systems/lumos-cli-lifecycle`**(重新注入保留區塊外內容):diff 沒動這兩段,不影響。
- **`Systems/bound-tests-gate`**:綁定測試照跑,只是跑測試時拿回使用者的 git 環境,不影響。
- **`Systems/測試假綠形態`**:本席沒有逐支做還原翻紅,未判定。
- **`Systems/pitfalls-code-loop`**:差異呼叫改帶索引複本環境,範圍與旗標沒變,不影響。
- **`Systems/記憶過期清掃`**:多了設防護與失敗時講一句,子行程拿使用者環境後自己再設一次,資源面不影響。
- **事故篇 `code-loop守衛main-direct盲區`**:這份 diff 沒動主線直推的判定,不影響。
- **只列名的其餘節點**:沒有逐篇讀,未判定。
- **pitfalls 風險型樣(開檔有沒有確定關)**:`index.lock` 用 `with open(..., "x"): pass`,有關閉。

我建的程式副本與實驗資料夾(`/tmp/lumos-seat-work/code-git入口環境/資源-sonnet/r`)已刪。
