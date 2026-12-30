severity: major
**審查結果:max severity 為 major(E1)。** 另有 3 條 minor。

## 發現

### E1 CI 的預設分支不叫 main/master 時,整段歷史都被當成這次新增
severity: major
blocking: 是
引句:「start, said = (old, "") if a is None else _push_whole_branch_start(repo_root, a, tip, remote, pushed_ref, trunk)」
file: `scripts/lumos:74819`
file: `configs/new-project/ci/head.yml:46`
依據: repro: 臨時 repo,預設分支 `develop`,照 actions/checkout 的做法(init、remote add、fetch,不建 `origin/HEAD`),再照 `head.yml` 跑 `git branch --track develop origin/develop`。之後用 python 直接呼叫 `_push_is_trunk` 與 `_push_whole_branch_start`,沒有跑閘。
```
refs/heads/feat trunk= False ('4b825dc642cb6eb9a060e54bf8d69288fbee4904', '找不到主線(…),新分支首推:從空樹算(截到上線點)')
refs/heads/develop trunk= False ('4b825dc642cb6eb9a060e54bf8d69288fbee4904', '找不到主線(…),新分支首推:從空樹算(截到上線點)')
```
1. 新專案用附的雲端範本,預設分支是 `develop`。範本不補 `refs/remotes/origin/HEAD`,主線候選只認 HEAD、main、master,所以一個都找不到。
2. 推功能分支時,範本算好的分岔點 `FROM` 被丟掉(非主線固定傳全零),起點變成空樹。
3. 推 `develop` 本身時,它不被認成主線,同樣從空樹算。
4. 結果是歷史上每一支刪欄或改名的升級檔都要補放行說明,起點那一版也不建。雲端沒有單次略過,所以每次推送都紅。
5. 本 repo 的 `.github/workflows/ci.yml:334-348` 已經為同一個坑補了 `origin/HEAD`,給消費專案的範本沒有。
6. 本機用 `git init` 加 `git remote add`(沒有 `origin/HEAD`)的 repo 也走同一條路。

### E2 開了 `submodule.recurse` 且子模組裡有升級檔時,每次都以內部錯誤擋下
severity: minor
blocking: 否
引句:「return [os.fsdecode(x).split(":", 1)[1] for x in r.stdout.split(b"\0") if x]」
file: `scripts/lumos:74583`
file: `scripts/lumos:74587`
依據: repro: 父 repo 掛子模組 `libs`(內有 `class M : Migration`),設 `git config submodule.recurse true`,呼叫 `ef_guard.Version(_EfgHost(...), HEAD)`。
```
EXC KeyError 'libs/M.cs'
```
1. `git grep <版本>` 照這個使用者設定進了子模組。
2. 回傳的 `libs/M.cs` 不在父 repo 的 `_tree` 裡,`read` 丟出 `KeyError`。
3. 結果是「判不出:lumos 內部錯誤(KeyError)」並擋下,訊息看不出原因,重推也一樣。
4. 計劃寫的是子模組的升級檔由子模組那個 repo 查,這裡應該忽略它們(git grep 帶 `--no-recurse-submodules`)。

### E3 放行檔壞掉時,只改文件的推送也被擋
severity: minor
blocking: 否
引句:「_efg_projects(repo_root, mod, start, own=False), _efg_waivers(repo_root, mod, tip))」
file: `scripts/lumos:74804`
依據: rule:Projects/資料庫升級守衛_計劃#S8
1. 輸入:閘開著,被推那一版的 `.lumos/lint-waivers.json` 留著合併衝突記號,這次只改 README。
2. `_efg_check` 先呼叫 `_efg_waivers`,丟出 `Undecided`,下一行的 `check.needed()` 根本沒跑到。
3. 結果是擋下,而 S8 寫的是「沒改到相關檔……應放行」。
4. 把讀放行檔移到 `needed()` 之後即可。
5. 這條是逐行讀出來的,沒有實跑(未能重現)。

### E4 理由裡同時出現 `<` 和 `>` 就被當成沒填提示字
severity: minor
blocking: 否
引句:「bad = _ef_guard_module().reason_problem(key, note)」
file: `scripts/ef_guard.py:52`
file: `scripts/lumos:57066`
依據: repro: `reason_problem("efmig:loss:x", "搬:UPDATE t SET b = a WHERE a <> '' 之後才刪欄")`
```
'理由裡還留著尖括號的提示字,換成真的內容'
```
1. 說明資料怎麼搬時寫 SQL 的 `<>`,或寫型別 `List<string>`,都會被拒。
2. 推送檢查的 `waived` 走同一個判法,手改放行檔也不算數。
3. 訊息說「還留著提示字」,跟實際情況不符。只比對指令印出的那幾段佔位字串就不會誤傷。

## pitfalls manifest(2 條)
兩條都是誤報。

誤報: E19ab8421e987, E5fdddf0fa901 理由:`ef_guard.py:255` 的 `out.open` 與 `scripts/lumos` 中 `_tail` 的 `open` 都在 `with` 裡。

## 抽成共用後的行為與掛鉤離開碼(逐行讀,沒有跑測試)
- **秘密掃描與介面契約差異閘:** `_push_gate_args`、`_push_remote_known`、`_waive_ai_note`、`_push_shallow_why` 跟原本等價。唯一差別是 `--even-if-off` 的用法錯訊息現在排在其他參數檢查前面,離開碼仍是 2。
- **放行檔寫入:** `rewrite=False` 時寫出的內容跟原本相同。
- **證據大小上限:** 多了一個例外,主線推送而遠端舊值是空樹時,原本判「判不出」,現在從空樹量。這不算問題。
- **掛鉤離開碼:** 0 記放行;1、2 與其他非零都擋;3 記沒檢查;128 以上整支停下。沒看到把已知開著的閘的「判不出」變成放行的路。

附加資料沒有附固定席筆記,也沒有「這次新增的殘留」段,所以沒有逐條項目。

我的臨時目錄 `/tmp/lumos-seat-work/code-資料庫升級守衛/邊界-sonnet` 已照指令刪除,repo 內沒有改任何檔。

總結:最高等級 major
