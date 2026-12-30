severity: major

### F1 清殘骸時跨 repo 問 git,沒走專案既有的「先清掉 GIT_DIR」做法
severity: major
blocking: 是
引句:「owner = _isolated_worktree_common(wt) if os.path.isdir(wt) else None」
依據: repro: `python3.14 r.py`(腳本做法:建 A、B 兩個臨時 repo;B 在暫存區 `lumos-kill-1/wt` 開工作樹並 `worktree lock --reason "keep me"`;資料夾時間改成 3 天前;載入 scripts/lumos 跑 `_isolated_worktree_sweep(A, "lumos-kill-")`,分別在沒設與設了 `GIT_DIR=A/.git` 下跑)
```
no GIT_DIR | user-locked tree folder exists: True
GIT_DIR set | user-locked tree folder exists: False
```
- **專案既有做法**:要在別的 repo 跑 git 時,子程序環境用 `_git_foreign_env()`(`scripts/lumos:94058`;使用點在 2099、94079、94166)。
- **新碼**:清殘骸時要「從樹自己問出它屬於哪個 repo」,但 `_isolated_worktree_common` 沿用呼叫端的環境。
- **壞在哪**:帶著 `GIT_DIR` 時,`git -C <樹>` 回的是目前這個 repo。查不到鎖,`lock` 變成 None,保護使用者鎖的那行被跳過,別的 repo 裡使用者自己鎖住要留的樹,連資料夾裡的檔案一起被刪。
- **何時會帶 `GIT_DIR`**:`scripts/lumos:94072` 的註解寫明,在附加工作樹裡推送時掛鉤帶著它。我沒有實跑掛鉤驗證這一點,做實驗的指令被席位防護擋下。
- **修法方向**:`_isolated_worktree_common` 與 `drop` 那條路的 git 呼叫帶 `env=_git_foreign_env()`。

### F2 問共用 git 資料夾時自己開 subprocess,沒用既有的 git 包裝
severity: minor
blocking: 否
引句:「r = subprocess.run(["git", "-C", str(where), "rev-parse", "--git-common-dir"], capture_output=True)」
依據: file: `scripts/lumos:58393`
- 同一個查詢在 58393 與 50935 都走 `_lens_git`。它有逾時、接 `ValueError`,`binary=True` 也能保住原始位元組。
- 新函式沒有逾時,只接 `OSError`。
- 同一區塊的 `_isolated_worktree_git_quiet` 本來就直接用 `subprocess.run`,所以只算 minor。

### F3 新筆記宣稱管暫存工作樹的開與收,卻沒把 scripts/lumos 列成自家檔
severity: minor
blocking: 否
引句:「responsibility: 暫存工作樹怎麼開、怎麼收、怎麼認出是自己的」
依據: repro: `python3.14 scripts/lumos impact --file scripts/lumos`
```
501:  hop1  Systems/暫存工作樹收尾.md  outlink ← via body-wikilink ← Projects/CSharp檢查閘真的擋_計劃.md
```
(行首 501 是 `grep -n` 加的。)
- `Systems/暫存工作樹收尾` 的 `about_code` 只有測試檔,但它的 RULE 與 WHY 講的是 `scripts/lumos` 裡 `_isolated_worktree*` 的行為。
- 專案裡有 69 篇 Systems 節點把 `scripts/lumos` 列進 `about_code`。
- 結果是改這幾支函式時,這篇不會以「家」的身分推出來,只靠別篇的連結間接掛到。

### F4 這次帶了新機制,但沒有計劃筆記,驗證紀錄也沒掛計劃與系統 ⚠
severity: minor
blocking: 否
引句:「valid_under: macOS、git 2.54;舊 git 用包一層的假 git 模擬」
依據: file: `CLAUDE.md`(鐵則 1「設計、spec、計劃一律寫成 `Projects/<主題>_計劃` 筆記」)
- 這次新增了上鎖認主與原文守衛兩個機制,設計理由直接寫在 Systems 節點,沒有 `_計劃` 筆記,所以沒有 `PRIOR-ART:` 與 `RETIRE-IF:`。
- `Verification/收暫存工作樹只動自己的` 沒有 `plan_refs` 和 `system_refs`。既有 425 篇裡,384 篇有 `plan_refs`,59 篇有 `system_refs`。
- ⚠ 修 bug 要不要先立計劃,交編排者裁。

### 三問
1. **分層與依賴方向:對齊。**
   - 新函式放在 `_isolated_worktree` 旁,呼叫端仍只走共用入口。
   - 解析登記資料夾抽成 `_git_linked_dotgits`,原本的 `_events_main_trusted`(`scripts/lumos:51092`)改用同一支,沒有留兩份。
   - 沒有跨層直呼。
2. **命名與錯誤處理:大致對齊。**
   - `_isolated_worktree_*` 前綴、`_ISOLATED_WT_*` 常數、收尾失敗吞掉 `OSError`,都跟鄰居一樣。
   - 取 git 路徑有走 `_git_line`(`scripts/lumos:44933`)。
   - 例外是 F2。
   - 測試檔的 `_wtc_` 前綴、借用別的分檔匯入的 `_ksp_sh`、用語法樹掃原文當守衛,既有分檔都有同樣寫法。
3. **第二種做法:不對齊,見 F1 與 F2。** 筆記歸屬與寫法的問題見 F3、F4。`lumos lint 暫存工作樹收尾` 是 0 問題。

### 證據包判讀
誤報: Ecf8ba2b6cebf 理由:36239 那一帶講的是 `git worktree lock` 開樹上鎖,不是程序內共享狀態缺鎖;brief 也已判併發類在本 repo 範圍外。

我沒有跑任何 `test_lumos.py` 測試。自己的臨時目錄已刪除。

不對齊共 4 條,其中 major 1 條。
