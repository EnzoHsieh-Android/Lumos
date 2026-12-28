severity: major

第 1、2 條都在掃原始碼的守衛。上一輪 A–E 五個症狀本身,我查到的部分都已處理;B 那一類在 `show` 上還有洞。

### 1. 守衛把任何含冒號的字串當成「版:檔」,`show` 帶格式參數又沒關文字轉換也照綠(be-api-compat、be-authz 不適用)

severity: major

blocking: 是

引句:「blob = verb == "show" and any(isinstance(x, ast.JoinedStr) and ":" in ast.unparse(x) or isinstance(x, ast.Constant) and ":" in str(x.value) for x in rest)」

依據: repro: 在被審版本副本裡,直接把寫法餵給守衛函式 `_gee_content_search`(回傳值是抓到的條數)

```
1 _lens_git(r, 'show', sha)
0 _lens_git(r, 'show', '--format=%H:%s', sha)
0 _lens_git(r, 'show', '--pretty=format:%H', sha)
0 _lens_git(r, 'show', '--date=format:%H:%M', sha)
0 _lens_git(r, 'show', sha, '--', ':(literal)a.py')
1 _lens_git(r,'log','-p','--since=2.weeks',sha)
```

- **壞在哪**:`rest` 裡任何一個含 `:` 的常數或 f-string,都會讓 `show` 被判成讀單一檔案。`--pretty=format:` 是「只要差異、不要提交頭」的常見寫法,正好落在這裡。
- **後果**:我在臨時 repo 確認過,`git show` 帶 `--format=…:…` 照樣輸出差異並跑文字轉換。這個守衛是 `log`、`show` 唯一的檢查(另一支 052 只盯 `diff`),所以新增一處漏帶時測試照綠。
- **現在的主程式**:沒有查到靠這個洞漏接的呼叫,問題在守衛。
- **建議改法**:「版:檔」只認 `--` 之前、不以 `-` 開頭的位置參數,並補上面這幾種寫法當「會紅」樣本。
- **歸因**:有證據的原有漏查。我抽出 e90e8d66 版的 `_gee_content_search`,餵 `'--pretty=format:'` 與 `'--format=%H:%s'` 都回 0。修前這支守衛根本不查一般的 `show`,這次補查沒補完。

### 2. 還原環境之後用下標逐項寫回,守衛看不到

severity: minor

blocking: 否

引句:「指定之後又被整份蓋過(update 一份別的字典、|=)的變數。」

依據: repro: 在 `e = _git_user_env()` 與 `subprocess.run(c, env=e)` 中間插入下列各行,餵 `_gee_spawn_problems`

```
0 e['GIT_CONFIG_PARAMETERS'] = os.environ['GIT_CONFIG_PARAMETERS']
0 for k in os.environ: e[k] = os.environ[k]
0 e.setdefault('GIT_PAGER', 'cat')
0 e.update(extra_env)
1 e.update(os.environ)
```

- **下標與迴圈**:同一支守衛拒絕 `dict(_git_user_env(), GIT_PAGER='cat')`,下標寫法卻放行。迴圈那種等於整份蓋回去,跟上一輪 E 是同一件事。
- **`extra_env` 例外**:註解說只給 `_kill_run`,程式是任何函式裡叫這個名字的都放行。
- **歸因**:有證據的原有漏查。e90e8d66 版的 `_gee_spawn_problems` 餵前兩種寫法也回 0。

### 圖譜固定席與 pitfalls 清單

- **固定席**:這次派工沒附(鏡頭計算超時),沒有逐條可判。
- **pitfalls**:我沒讀 `/private/tmp/scp-pit.json`,只知道派工說明的摘要。唯一的風險型樣(`scripts/lumos` 98879 附近開檔有沒有關)不在這次修補的重點範圍,我沒有判。
- **角色卡**:這次修補沒有新增端點或欄位,兩題都不適用。

### 三問

**一、A–E 的修復各有什麼行為證據**

| 項 | 判定 | 證據 |
|---|---|---|
| A 取差異少關一項 | 靜態已修 | 用新版 `_content_diff_unguarded` 掃 e90e8d66 的主程式抓到 50 處,掃 077f02c7 是 0 處。`-k t_lumos_content_diffs_all_disable_external_drivers` 為 92 passed。原漏洞的行為攻擊題我沒有跑。 |
| B 守衛看不到漏帶 | `diff` 已修,`show` 有洞 | 同上,外加第 1 條。 |
| C 群組共用的物件資料夾 | 已修 | 我自寫腳本比對 `git write-tree`:舊版在群組、不寫值、0660、重複設定、include 五種情況,新開資料夾是 `0o40755`,跟 git 不一致;新版全部一致。把 `*keep` 拿掉,`-k t_git_entry_env_index_tree` 紅 2 條。 |
| D 清單漏一個環境變數 | 修後綠 | `-k t_lumos_inproc_main_keeps_git_entry_env` 為 3 passed。修前是否紅我沒有跑。 |
| E 還原後整份蓋回去 | 點名的寫法已擋 | `-k t_git_entry_env_source_guard` 為 77 passed,含整份展開、`update`、`\|=` 的會紅樣本。逐項寫回見第 2 條。 |

**二、修補處的正常、錯誤與相鄰路徑**

暫存區快照跟 `git write-tree` 比,樹編號全部一致,索引沒被改寫。試過的情況:
- 意圖加入、連結工作樹(含帶 `GIT_DIR`)、子模組內外、分開存的索引(含連結工作樹)、稀疏索引
- 合併衝突(兩邊都算不出)、`GIT_INDEX_FILE` 絕對與相對、sha256、空專案
- 資料夾名有換行、只下載部分內容、壓縮與落盤設定、空值設定

把 `--missing-ok` 拿掉,部分內容那題會紅。有一個測試缺口:把讀設定改成只讀 `--local --no-includes`,`t_git_entry_env_index_tree` 仍 38 passed,include 帶進來的設定沒有題目守。

多帶的旗標:`diff`、`log`、`show`、`diff-tree` 都收,跑過的測試沒有紅。有設文字轉換的專案,原本走轉換後內容的差異現在會是原始內容或「二進位檔不同」。這是關掉執行對方指令的必要代價,但我只搜了 `Systems/`,看到的舊句寫「正常情況下輸出一樣」(`Systems/lumos-cli-read.md:232`),建議補一句講明。

另外跑過、全綠的 `-k`:
- `t_git_entry_env_home_check`、`t_nodehome_optional_test_tree_capture_failure`、`t_git_entry_env_own_project`
- `t_git_entry_env_other_files`、`t_newproj_table_spawns_only_listed`、`t_git_entry_env_memory_sweep`
- `t_git_entry_env_` 開頭的 `index_copy`、`diff`、`user`、`project`、`appends`、`small`、`doctor`、`hooks`、`exceptions`

`source_guard` 與 `exceptions` 一開始各紅一次,原因是我的稀疏簽出少了 `configs/`、`docs/`,補上後全綠。`t_git_entry_env_` 整組沒有全部跑到。

**三、新發現在修前、修後的結果**

兩條都是修前、修後同樣放行,見各條的歸因。

### 清理

- 臨時目錄裡的程式副本 `r` 已刪。
- 我確認是自己留下的兩個紅測試現場(`gctl-run-g59mq7lo`、`gctl-run-7lxcf67_`)已刪。
- 另有幾個紅測試現場(改壞測試兩次、`exceptions` 一次)的路徑被我的輸出過濾掉了,認不出是哪幾個,所以沒刪,仍在系統暫存區的 `gctl-run-*`。
- 被審的 repo 我只讀過。那裡未追蹤的 `r4-*` 與帳本檔不是我建的。
