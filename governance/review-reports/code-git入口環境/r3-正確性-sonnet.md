severity: major

### 1. 提交前檢查改在空 git 資料夾算暫存區快照,丟掉 `core.sharedRepository`,共用 repo 的物件目錄會變成別人寫不進去

severity: major

blocking: 是

引句:「Path(box, "config").write_text("[core]\n\trepositoryformatversion = 1\n[extensions]\n\tobjectformat = sha256\n" if at[0] == "sha256" else "", encoding="utf-8")」

依據: repro: 在 `git init --shared=group` 的 repo 暫存一個改動(umask 022),複製成兩份。一份呼叫 `_nodehome_index_tree`,一份跑修前用的 `git write-tree`,再比新建的物件目錄權限。
```
new: b'09d9abfdb82c5d74d027497c722ae00ae1783e63\n'
old: 09d9abfdb82c5d74d027497c722ae00ae1783e63
drwxr-xr-x@ ... sh/.git/objects/09      ← 修後:沒有群組寫入
drwxrwxr-x@ ... sh2/.git/objects/09     ← 修前:有群組寫入
```

`scripts/lumos` 的 `_nodehome_index_tree` 把 `GIT_OBJECT_DIRECTORY` 指回使用者的物件庫,設定檔卻是空的(sha256 時只寫物件格式)。所以寫進使用者物件庫的樹物件不再照專案的 `core.sharedRepository` 給權限。

- **觸發點**:`lumos home check --staged`,也就是提交前掛鉤。
- **結果**:樹物件還不存在、它的兩字元分桶目錄也還沒有時,會建出 755 的目錄。之後 `git commit` 看到物件已在就不重寫,這個權限會一直留著。
- **影響**:同群組的其他人之後要寫進這個分桶時會寫不進去。我只驗到目錄權限,沒有用第二個帳號實際寫。
- **違反的條件**:必守條件③「自己專案的結果要跟改前一樣」。
- **修法方向**:把原專案的 `core.sharedRepository` 讀出來,寫進暫存 config。
- **測試缺口**:`t_git_entry_env_index_tree_same_as_git` 只比樹編號和索引位元組,不看物件權限,現在照綠。

歸因:有證據的修復回歸。修前 `6ee44bb14:scripts/lumos` 第 68705 行是在原 repo 跑 `_nodehome_git(root, "write-tree")`(`git show 6ee44bb14:scripts/lumos | grep -n 'index_before = '`),等同上面的 `old` 那一份;`new` 是 `e90e8d661` 的函式。

### 2. 部分複製加稀疏取出時,新的快照算法回 None,修前算得出來

severity: minor

blocking: 否

引句:「return _nodehome_git(box, "write-tree", env={"GIT_DIR": box, "GIT_INDEX_FILE": os.path.join(box, "index"), "GIT_OBJECT_DIRECTORY": objects},」

依據: repro: `git clone --filter=blob:none` 之後 `sparse-checkout set --no-cone '/in/a'`(同目錄的 `in/big` 不取出、本機沒有它的內容),改 `in/a` 並 `git add`,分別呼叫函式與 `git write-tree`。
```
H in/a
S in/big
--- new
new: None
--- old
de17479a36e3b34d436d5f492a4a328d831b7c51
```

暫存 config 沒帶「這是部分複製」的設定。git 要重算某一層目錄、裡面又有略過取出且本機缺內容的檔時,在原 repo 會放行,在暫存資料夾裡則報缺物件。

- **結果**:`cmd_home_check` 拿到 `index_tree = None`,整段「額外測試寫回證據」不跑,而且沒有任何提示。這種專案的提交可能因此比修前多被擋。端到端的誤擋我沒有重現,只驗到函式回值。
- **範圍**:該層目錄的快取仍有效時不會觸發。我試過 cone 模式下只排除整個資料夾的情形,結果與修前相同。
- **修法方向**:暫存資料夾裡的那次改用 `write-tree --missing-ok`,樹編號不受影響;或把部分複製的設定帶進去。
- **測試缺口**:現有的形狀清單沒有部分複製。

歸因:有證據的修復回歸。兩版對照同第 1 條。

### 三個修訂輪問題
1. **原問題的修復有什麼行為證據**:我跑了 `-k t_git_entry_env_index`(47 passed)與 `-k t_git_entry_env_home_check`(3 passed)。另外自己對 sha256、split index、連結工作樹、空索引、意圖加入比過函式與 `git write-tree`,樹編號都一致。
2. **修補處的正常、錯誤與相鄰路徑**:上述一般形狀成立;共用 repo 權限(第 1 條)與部分複製(第 2 條)不成立。合併提交比法、複本時限、清掃提示、體檢文字這幾處我只讀程式,沒看到問題,也沒有另外實跑,視為未判定。
3. **同一案例修前與修後**:見兩條各自的輸出。

### 圖譜固定席與 pitfalls(分組判定)
- **bound-tests-gate、guard-kill、lumos-cli-read、lumos-cli-lifecycle、測試假綠形態**:合約講的是回傳碼、JSON 單行、search 預設、re-inject 保留使用者內容、還原翻紅釘。這次相關的改動是子程序環境與 git 呼叫方式,讀 diff 沒看到動到這些合約;我沒有逐支跑它們綁的測試。
- **pitfalls-code-loop、code-loop 守衛盲區事故、記憶過期清掃**:判定邏輯沒改。清掃在防護設不上時多印一句並記成 error,`error` 在 `_hookevent.KINDS` 裡,不影響。
- **pitfalls 風險型樣(開檔有沒有關)**:它指的行號附近我沒有單獨核對,視為未判定。新增的 `_nodehome_index_tree` 用的是 `TemporaryDirectory`、`write_text` 與 `copy2`,沒有留著沒關的檔。其餘是風格告警。

臨時目錄裡我建的 `r`(含實驗資料夾)已刪。被審的 repo 我沒有改任何檔。
