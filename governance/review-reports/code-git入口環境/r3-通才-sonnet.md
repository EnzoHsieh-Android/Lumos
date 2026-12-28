severity: minor

### 1. 提交前算暫存區快照時,沒帶專案的 `core.sharedRepository`,共用 repo 的物件資料夾權限會變窄

severity: minor

blocking: 否

引句:「Path(box, "config").write_text("[core]\n\trepositoryformatversion = 1\n[extensions]\n\tobjectformat = sha256\n" if at[0] == "sha256" else "", encoding="utf-8")」

依據: repro: `python3.14 t.py <被審版本>/scripts/lumos <repo>`(t.py 載入主程式,呼叫 `_git_entry_env()` 再呼叫 `_nodehome_index_tree(<repo>)`)
```
# 前置:umask 022;git init --shared=group sh;提交一支 f;再 git add d/g
new: b'ac1fd7c2826dddd677a41c7b21e3bdabd0b59c2a\n'
drwxr-xr-x  .git/objects/ac          <- _nodehome_index_tree 建的
# 對照:同一個 repo 再 git add d/h 後跑原生 git write-tree
drwxrwxr-x  .git/objects/44
```

`_nodehome_index_tree` 在空的 git 資料夾裡跑 `write-tree`,物件寫進專案原本的物件庫,但專案自己的 `core.sharedRepository` 讀不到。用群組共用的 repo,`lumos home check --staged` 之後,新建的 `objects/xx` 子資料夾對群組唯讀。同群組另一個人之後要往那個子資料夾寫物件,就會被檔案權限擋下。第二個人寫入失敗這一步我沒有實跑,上面只實測到權限位元。改法:建空資料夾的設定檔時,把專案的 `core.sharedRepository` 照抄進去。

歸因:有證據的修復回歸。修前 `6ee44bb14` 是 `_nodehome_git(root, "write-tree")`(`git show 6ee44bb14:scripts/lumos | grep -n '"write-tree"'` 得 68705、68781),在原 repo 裡跑,權限同上面的對照組。修後 `e90e8d661` 如上。

### 2. 只抓部分內容(partial clone)加稀疏簽出的專案,暫存區快照算不出來,而且不出聲

severity: minor

blocking: 否

引句:「算法還是 git 自己的(意圖加入、子模組、稀疏索引都照它的規矩),專案的索引、設定與掛鉤都不參與。」

依據: repro: 同上的 t.py,對下面這個 repo 跑
```
# src 開 uploadpack.allowFilter;git clone --no-checkout --filter=blob:none file://src pc
# sparse-checkout set in;checkout main(out/b 是 skip-worktree,內容沒抓下來)
# git update-index --add --cacheinfo 100644,<in/a 的編號>,out/c ; git update-index --skip-worktree out/c
new: None
plain write-tree:
316b0d039305a9c7b3f9cb6a27cbf926774542ef
rc=0
```

原生 `write-tree` 知道這是 partial clone,允許稀疏範圍外的內容不在本機。空資料夾的設定沒有遠端的 promisor 資訊,同一份索引就算失敗。`cmd_home_check` 拿到 `None` 之後,直接略過 `_nodehome_staged_route_tests`,不印任何訊息。原本能採信的「測試檔寫回」額外證據因此消失。我只實測到回傳 `None`,沒有實測到因此誤擋一次提交。

觸發條件偏窄:要稀疏範圍外那層目錄的索引快取失效。同一個 repo 剛簽出、快取還有效時,兩邊算出的結果相同(實測過)。我的重現是用 `update-index` 直接讓它失效。

歸因:有證據的修復回歸。修前在原 repo 跑 `write-tree`,等同上面的 `plain write-tree`,rc=0。修後回 `None`。

## 修訂輪三問

1. **原問題的修復有沒有行為證據**
   - `python3.14 scripts/test_lumos.py -k t_git_entry_env_index_tree`:23 passed, 0 failed。
   - `-k t_git_entry_env`:225 passed, 2 failed。兩支紅的是 `t_git_entry_env_exceptions_are_fixed` 與 `t_git_entry_env_source_guard`,原因是我的副本只做了稀疏簽出、缺 `docs/指令參考.md` 這類檔。
   - 解除稀疏簽出後單跑這兩支:27 passed, 0 failed 與 49 passed, 0 failed。
2. **正常、錯誤與相鄰路徑是否成立**
   - 一般 repo、分開存的索引、sha256、有衝突、非 git 資料夾,由上面的測試涵蓋,成立。
   - 共用 repo 與 partial clone 加稀疏簽出這兩種版面不成立,即發現 1、2。測試檔裡沒有這兩題。
   - `_lens_git` 與 `_sc_numstat` 的時間扣除、記憶清掃缺 `_hookshared.py` 的訊息路徑,我只讀過程式,沒看出問題。
3. **新發現在修前、修後的結果**:見各條的歸因。

我另外查過:直接開子行程跑 `git diff`、沒走 `_git_diff_env` 的呼叫點,讀到的都是兩個版本之間或只看暫存區,沒看到漏接。收工鉤子那條路不還原環境,是 `hook信任邊界` 筆記明寫的取捨,不列。

## 圖譜固定席與 pitfalls 判定
- **`bound-tests-gate`、`guard-kill`**:使用者的測試指令經 `_git_user_env` 還原,相關「跟不經過 Lumos 完全一樣」的測試綠;回傳碼與 `--json` 輸出的邏輯這份 diff 沒改。
- **`lumos-cli-read`、`lumos-cli-lifecycle`**:搜尋的預設排除與 CLAUDE.md 區塊覆寫邏輯沒被碰。
- **`pitfalls-code-loop`、`code-loop守衛main-direct盲區`**:改的是 git 呼叫的環境與一句訊息,放行判定沒改。
- **`測試假綠形態`**:新增的考題有前置斷言(例如分開存索引那題先確認真的分開存),沒看到違反。
- **`記憶過期清掃`**:防護設不上時不清掃並講出來,看門與事件紀錄照舊。
- **其餘只列名的節點**:沒逐篇讀,未判定。
- **pitfalls 的開檔項**:`index.lock` 用 `with` 開,有確定關。其餘是工具的風格提醒,不影響行為。

臨時目錄裡我建的程式副本與實驗資料夾已刪,我那次紅掉的測試留下的 `gctl-run-9_ld14pz` 也刪了。repo 本身沒有改動。
