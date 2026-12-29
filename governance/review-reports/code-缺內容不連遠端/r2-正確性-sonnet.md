severity: minor

第 2 輪修補沒找到重大問題,找到 3 條 minor。跑過的考題全綠;上一輪 10 個症狀裡只有 1 和 10 做了修前、修後同案例對照,其餘的修前版本沒跑。

### 1. 子模組剔除只認 git show,批次讀取讀到子模組那一格仍算缺內容

severity: minor

blocking: 否

引句:「rev, colon, rel = (a[-1] if len(a) > 1 and a[-2] == "show" else "").partition(":")」

依據: repro: 臨時專案裡放一格子模組(mode 160000),路徑 `lib/A.kt`,換一次版本,標成部分複製但一份內容都沒少,再跑下面這句

```
$ python3.14 scripts/lumos choice-points --diff HEAD~1..HEAD
before rc=2 miss=1
after  rc=2 miss=1
# GIT_TRACE(after):
git cat-file --batch-check
run_command: git -c fetch.negotiationAlgorithm=noop fetch origin ... --filter=blob:none --stdin
```

同一個專案在修後版本跑 `code-loop check` 回 rc=1、`lint-new` 回 rc=2,兩支都印缺物件。

`_git_missing_drop_submodules` 只剔除最後一個參數前面緊接 `show` 的那種呼叫。批次讀取(`cat-file --batch-check`)讀到子模組那一格時不會被剔除。所有內容都在本機,指令仍被擋,照說明補齊也不會消失。

實際觸發條件窄:子模組路徑要叫 `*.kt` 這類會被當程式讀的名字。`sub`、`three.js`、`tests/test_x.py`、`.md` 路徑都沒觸發。症狀 10 的常見情形(`pitfalls` 遇到一般子模組名)已修好:修前 rc=1、缺 1 次,修後 rc=0。

歸因:有證據的原有漏查(修前修後結果相同,命令如上)。

### 2. IPv6 的 scp 寫法被說成「由外部程式處理」,不附補法

severity: minor

blocking: 否

引句:「if re.match(r"[^/:]*::", url):」

依據: repro: 把遠端網址設成 `git@[::1]:repo`,呼叫 `_git_missing_report({"s": "up"})`

```
before 'git@[::1]:repo' -> [::1]:repo | fix
after  'git@[::1]:repo' -> 不是一般網址,由外部程式處理,所以不附補齊的指令 | nofix
```

`git@[` 符合 `[^/:]*::`。git 認外部程式的前綴只收協定名字元,不含 `@` 和 `[`(這一點憑我對 git `transport.c` 的認識,⚠ 這次沒查原始碼)。這是一般 SSH 遠端,說明卻講成外部程式處理,也拿掉了補齊指令。偏向保守,使用者仍可照最後一行重新複製。

歸因:有證據的修復回歸(「不附補法」這個分支是本次修補加的)。修前印的網址少了 `git@`。

### 3. 帳密裡有沒編碼的 `?`、`#`、`/` 時,印出的網址帶出部分密碼

severity: minor

blocking: 否

引句:「cut = re.search(r"[?#]", host + rest) if scheme.lower() in ("http", "https") else None      # 網頁網址的參數可能帶權杖」

依據: repro: 同上,換網址

```
before 'https://u:pa?ss@h.invalid/x' -> https://h.invalid/x
after  'https://u:pa?ss@h.invalid/x' -> https://u:pa(後面還有參數,沒印)
after  'https://u:pa#ss@h.invalid/x' -> https://u:pa(後面還有參數,沒印)
after  'https://u:pa/ss@h.invalid/x' -> https://u:pa/ss@h.invalid/x
before 'https://u:pa/ss@h.invalid/x' -> https://h.invalid/x
```

必守條件②要求去掉帳密。這類網址沒有百分號編碼,按網址規格主機段在第一個 `/?#` 就結束,所以我判斷它本來就連不上(⚠ 沒實連),實害很小。可以在主機段含 `:`、後面又出現 `@` 時整段不印。

歸因:有證據的修復回歸(修前不帶密碼,修後帶)。

## 三問

**① 原問題的修復有什麼行為證據**

修後版本載入方式:`git clone --shared` 後 checkout `bf9002a0…`,在該副本跑 `python3.14 scripts/test_lumos.py -k <名>`,一次一支。修前版本是同法 checkout 的 `a58b7a83…`。

| 症狀 | 修後證據 | 修前對照 |
|---|---|---|
| 1 網址印錯、外部程式位址 | `t_git_missing_report_safe_to_print` 30/0;直接呼叫對照 | 已比:`x@github.com` 修前印成 `github.com`,`t/a@b` 印成 `b`,`ext::` 附了補法;修後三者正確。殘留見 2、3 |
| 2 使用者環境讓偵測失效 | `t_git_missing_user_env_cannot_blind` 6/0 | 沒跑、未判定 |
| 3 教人拿掉記號 | 讀 `_git_missing_report`,`--unset` 那句已不在;同上考題含此檢查 | 只從差異看到原句,修前沒跑 |
| 4 再叫一層看不到 | `t_git_missing_seen_through_second_layer` 10/0 | 沒跑、未判定 |
| 5 印可以推卻擋下 | 同上考題含此案例 | 沒跑、未判定 |
| 6 完整專案被說成部分複製 | `t_git_missing_stop_sync_says_so` 7/0(含三處與子模組) | 沒跑、未判定 |
| 7 守衛看不到變數寫法 | `t_git_missing_other_files_network` 10/0 | 沒跑、未判定 |
| 8 掛鉤指令本來回 2 | `t_git_missing_every_command_judged` 15/0 | 沒跑、未判定 |
| 9 停掉時不刪記錄檔 | `-k t_git_missing_trace_file` 5/0 | 沒跑、未判定 |
| 10 審查複本、子模組 | `t_git_missing_submodule_is_not_missing` 4/0;一般子模組名對照 | 子模組已比(rc 1→0),殘留見 1。審查複本的考題沒跑、未判定 |

**② 修補處的正常、錯誤與相鄰路徑是否仍成立**

- **子模組專案沒被誤擋(修後)**:一格叫 `sub` 或 `three.js` 的子模組,跑了 `pitfalls`、`impact`、`home check`、`note-shape`、`note-audit reread-check`、`test-guard`、`choice-points`、`code-loop check`、`secret-scan`、`doctor`、`contract-diff`、`test-layers`、`bound-tests`、`lint-new`,都沒有缺物件訊息。`drift check` 與 `evidence check` 回 rc=2 但不是缺物件,原因沒查。這組只跑修後。
- **子模組與真缺檔順序**:`t_git_missing_submodule_is_not_missing` 用「子模組、真缺、子模組」的順序,真缺的照樣算。讀程式看,遇到第一個非子模組就停,偏向多報,不會把真缺吃掉。
- **推送前掛鉤那段**:`t_git_missing_pre_push_tier` 6/0,涵蓋暫存資料夾開不了與別種錯誤照舊不印。讀程式確認 `pp_record_block` 會設 `_PP_BLOCKED=1`。整支掛鉤沒實跑。
- **殘留檔清掃**:只讀程式。只刪本人的、非捷徑、超過時限的兩種前綴,每支指令多列一次暫存目錄。耗時沒量。
- **再叫一層**:讀 `_lumos_again` 與 `_choice_shard_emit`,只認行首的固定開頭。`bootstrap` 裡另有一處用別的路徑叫 `install`,不收輸出,訊息直接到終端,不影響判定。

**③ 新發現在修前、修後的結果**:各條的 before/after 已列在上面。

**沒跑、未判定**
- 依協調者要求,考題的改壞驗證一組都沒做,計時也沒做。「改壞了會不會紅」對所有新考題都未判定。
- 沒跑的考題:`t_git_missing_never_success`、`t_git_missing_checkout_stays_local`、`t_git_missing_hooks_only_remind`、`t_git_missing_network_only_where_meant`、守衛 `t_git_entry_env_*`、`t_evsp_block_mark_shared`、`t_evslim_ci_shards_fetch`。
- 真的用 `git clone --filter` 做出的部分複製沒測,實驗都是手動標記號的專案。CI 那段訊息只讀過。

## 圖譜固定席與 pitfalls

- **bound-tests-gate、code-loop 守衛事故**:`code-loop check` 只多一個「沒查成、不印可以推」分支,不影響綁定測試的擋法。
- **審查證據補取**:派工掛鉤改成只有「證據補不到」才拿掉證據包重叫,缺舊版內容不重叫,與該篇行為不衝突;它的考題我沒跑。
- **lumos-cli-read(search 排除 superseded)、guard-kill(離開碼優先序、JSON 純度)**:修補沒碰這兩段邏輯。缺物件時離開碼由唯一出口改寫,是上一版就有的行為,與這次修補無關。
- **測試執行器**:`_LUMOS_ENTRY_ENV` 清單加了兩項,跟入口一致;比對它的考題沒跑。
- **pitfalls-code-loop、graph-sync-coverage**:收工檢查多了「確實是部分複製」的條件,考題通過。
- **其餘只列名的節點**:沒逐篇讀。
- **pitfalls 清單**:記錄檔讀取用 `with`;新增的 `start` 事件解析有接住形狀例外。清單裡的併發題對這次修補沒有新增的共享寫入路徑(`below` 由轉印端在印字鎖外指定,只做第一次寫入,無實害)。
- **後端卡 be-api-compat、be-authz**:這次沒有對外端點,不適用。

臨時目錄裡的程式副本與實驗資料夾 `/tmp/lumos-seat-work/code-缺內容不連遠端/正確性-sonnet/r` 已刪。考題自己在系統暫存區建的 `gctl-*` 目錄我沒逐一清。被審 repo 沒改。
