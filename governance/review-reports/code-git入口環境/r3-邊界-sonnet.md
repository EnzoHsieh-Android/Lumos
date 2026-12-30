severity: major

### 1. 被審版本本身就有一支考題是紅的:分頁器變數沒加進執行器的存回清單

severity: major

blocking: 是

引句:「check("執行器存回的清單等於入口改的變數", touched and set(_LUMOS_ENTRY_ENV) == touched, f"{sorted(touched)} vs {_LUMOS_ENTRY_ENV}")」

依據: repro: `python3.14 scripts/test_lumos.py -k t_lumos_inproc_main_keeps_git_entry_env`(在 e90e8d661 的乾淨副本跑)
```
✗ 執行器存回的清單等於入口改的變數  ['GIT_CONFIG_PARAMETERS', 'GIT_DIFF_OPTS', 'GIT_EXTERNAL_DIFF', 'GIT_GRAFT_FILE', 'GIT_NO_REPLACE_OBJECTS', 'GIT_OPTIONAL_LOCKS', 'GIT_PAGER'] vs ('GIT_NO_REPLACE_OBJECTS', 'GIT_GRAFT_FILE', 'GIT_DIFF_OPTS', 'GIT_EXTERNAL_DIFF', 'GIT_OPTIONAL_LOCKS', 'GIT_CONFIG_PARAMETERS')
2 passed, 1 failed
```

- 入口的 `_GIT_ENTRY_ENV`(`scripts/lumos:121684`)會設 `GIT_PAGER=cat`。
- `scripts/test_lumos.py:602` 的 `_LUMOS_ENTRY_ENV` 沒有 `GIT_PAGER`。
- 這個結果跟外層環境無關:考題先濾掉所有 `GIT_` 變數再開子行程,所以每次都紅,PR 的全套過不了。
- 另一個後果:行程內呼叫 `main()` 的考題會把 `GIT_PAGER=cat` 留給後面的考題。
- 修法:清單補上 `GIT_PAGER`。

歸因:有證據的原有漏查。同一指令在 6ee44bb14(修前)與 e90e8d661(修後)各跑一次,都是 1 條斷言紅,訊息相同。

### 2. 守衛放過「還原完又被蓋回去」的寫法,dotnet 那條改壞了照綠

severity: major

blocking: 是

引句:「good = lambda x: "_git_user_env(" in x or "_choice_shard_child_env(" in x     # 份程序的環境由 _choice_shard_child_env 組,裡面有還原」

依據: repro: 在副本把 `cmd_dotnet_sarif` 的環境改成 `_dotnet_env_apply({**os.environ, **_git_user_env()}, dn_tmp)`,`_xct_call` 改成 `{**os.environ, **_git_user_env(_git_foreign_env())}`,再跑兩支守衛
```
-k t_git_entry_env_source_guard          → 49 passed, 0 failed
-k t_git_entry_env_exceptions_are_fixed  → 27 passed, 0 failed
```

- 使用者原本沒有的變數,還原函式是用「拿掉」處理的。再跟 `os.environ` 合併,`GIT_OPTIONAL_LOCKS`、`GIT_CONFIG_PARAMETERS`、`GIT_PAGER` 這些入口設的值會全部回到使用者的建置裡,違反必守條件①。
- 守衛只看字串裡有沒有 `_git_user_env(`,所以看不出來。
- 存進變數之後再 `e.update(os.environ)` 也放行,因為它只追指定敘述。我用守衛的 `_gee_spawn_problems` 餵這兩種合成寫法,回的都是空清單。
- `dotnet-sarif` 這條沒有行為考題:考題檔裡找不到它比對 `GIT_` 變數的斷言,所以守衛是唯一把關。`_xct_call` 那一改我只跑了兩支守衛,沒跑 xcodebuild 的考題。
- 修法:
  - `good` 改成只收「整個運算式就是還原函式的呼叫」,或外面包 `_dotnet_env_apply` 這類列名的包裝。
  - 同一函式裡對該變數做 `update` 或 `|=` 就算紅。
  - 或者替 `dotnet-sarif` 補一支用假 `dotnet` 記下環境的考題。

歸因:有證據的原有漏查。把 6ee44bb14 版的守衛函式抽出來餵同樣兩段合成程式,也回空清單;修後版結果相同。dotnet 的實際改壞只在修後版跑過。

### 3. 暫存區快照改在空資料夾算之後,「部分複製+非 cone 稀疏取出」的專案算不出來,而且不出聲

severity: minor

blocking: 否

引句:「形狀:一般、意圖加入、子模組、稀疏索引、分開存的索引、還沒有任何提交、新式物件格式、連結工作樹、使用者指的別的索引檔;有衝突沒解時回 None。」

依據: repro: 本機來源庫開 `uploadpack.allowFilter`,`clone --filter=blob:none --sparse`,再 `sparse-checkout set --no-cone /a/f`(同資料夾的 `a/h` 沒取出),改 `a/f` 後 `add`
```
ls-files -t: H a/f, S a/h, S b/g
lumos tree: None
git write-tree: 0 995e675a339bb9011fd9c967f4f1900b5844501c
```

- `_nodehome_index_tree` 的空 git 資料夾沒有遠端承諾(promisor)設定,缺的內容被當成壞物件,所以回 None。
- `home check --staged` 收到 None 就不取「暫存考題寫回」那份額外證據,也不印任何訊息(`scripts/lumos` 的 `index_before` 那段)。結果可能比改前嚴。
- 這一步是我讀碼推得,沒有造出實際誤擋的案例。
- cone 模式的同類現場我跑過,算得出來。
- 修法:把原庫的部分複製設定帶進空資料夾的 config;或回 None 時講一句。

歸因:有證據的修復回歸。6ee44bb14 是直接在原庫跑 `write-tree`(`git show` 看到 `_nodehome_git(root, "write-tree")`),上面的現場 git 本身回 0;e90e8d661 回 None。修前版我沒有另外用 lumos 函式實跑。

### 4. 同一個改法讓 core.sharedRepository 的專案多出別人寫不進去的物件資料夾

severity: minor

blocking: 否

引句:「same("新式物件格式", made("二五六", "--object-format=sha256"))」

依據: repro: `git init --shared=group`、umask 022、暫存一支檔,分別用 `_nodehome_index_tree` 與 `git write-tree`,看新建的 `objects/xx`
```
lumos 95 0o755   lumos dd 0o755
git   95 0o775   git   dd 0o775
```

- 空資料夾的 config 沒帶 `core.sharedRepository`,但物件寫進原本的物件庫。
- 這次新建的兩位數子資料夾沒有群組寫入權,同群組的其他人之後要在裡面寫物件會被拒。
- 只影響共用庫,而且要剛好那個子資料夾原本不存在。
- 修法:讀原庫的這項設定,寫進空資料夾的 config。

歸因:有證據的修復回歸。修前是在原庫跑 `write-tree`,等同上面 `git` 那一列;修後是 `lumos` 那一列。

### 5. 守衛⑥看不到經 `_sp_run_text` 開的工作目錄差異

severity: minor

blocking: 否

引句:「if verb != "diff" or not (call is None or is_spawn(call)):」

依據: repro: 把 `_sp_run_text(['git','-C',r,'diff','--name-only'])` 這段合成程式餵給 `_gee_bare_diffs`
```
[]
```

- `_sp_run_text` 在主程式裡就是「只給字面 git 用」的包裝,名字不含 `git`,也不是 `subprocess` 呼叫,所以①與⑥都不看它。
- 以後有人用它比工作目錄,只動過時間的檔會被列成改動,守衛照綠。
- 修法:⑥把 `_sp_run_text` 當成直接開 git。

歸因:有證據的原有漏查。兩版守衛函式對這段都回空清單。

### 圖譜固定席與 pitfalls 判定

我沒有逐篇打開固定席筆記,以下依派工詞附的合約句和這份差異判斷。

- **guard-kill**(kill 回傳碼優先序、`--json` 一行):不影響。這包改到的是執行環境與 git 呼叫,沒碰回傳碼和 stdout。
- **lumos-cli-read**(search 排除 superseded)、**lumos-cli-lifecycle**(re-inject 保留區塊外內容):不影響,這包沒碰那兩條路。
- **測試假綠形態**:跟第 2 條有關,守衛有合成反例,但漏了「合併蓋回」這一型。
- **bound-tests-gate**(合約測試逐支真跑):不影響判定邏輯,跑測試的環境改成使用者自己的。
- **code-loop 守衛盲區、pitfalls-code-loop、記憶過期清掃與其餘只列名的節點**:判不影響或未逐篇查。
- **pitfalls 的開檔未確定關**:我沒有另外查 `scripts/lumos` 98879 附近;索引複本那段的鎖檔是用 `with` 開的。

### 三問回答

1. **原問題修復的行為證據**:在 e90e8d661 跑了 `-k` 這幾組,全綠:
   - `t_git_entry_env_user`(10)
   - `t_git_entry_env_diff`(22)
   - `t_git_entry_env_custom`(3)
   - `t_git_entry_env_home`(3)
   - `t_git_entry_env_index`(47)
   - `t_git_entry_env_merge`(2)
   - `t_git_entry_env_memory`(7)
   - `t_git_entry_env_small`(16)
2. **修補處的正常、錯誤與相鄰路徑**:上述考題涵蓋的路徑成立。暫存區快照在第 3、4 條的兩種專案形狀不成立。`t_git_entry_env` 整組一次跑在 100 秒內沒跑完,沒有整組結果;其餘沒列到的考題未判定。
3. **新發現在修前、修後的結果**:見各條的歸因行。第 1、2、5 條兩版相同,第 3、4 條是修後才出現。

### 清理
我的程式副本和兩個自己印出路徑的 `gctl-run-*` 紅燈現場已刪。另外幾次紅燈跑(守衛缺 `configs/` 那次,以及考題紅的另外兩次)的 `gctl-run-*` 路徑我沒記下,分不出是不是別席的,所以沒刪。

相關檔案(都在 `/Users/enzo/orca/workspaces/lumos-toolchain/git-entry-env/` 底下):
- `scripts/lumos`
- `scripts/test_lumos.py`
- `scripts/lumos_tests/test_git_entry_env.py`
- `scripts/lumos_tests/test_039_dispatch_lens.py`
