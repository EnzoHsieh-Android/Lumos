severity: major

### F1 新工作區的第一次拍快照失敗時,仍然說「下一條指令會補看」,那次提交的檔之後不會推
severity: major
blocking: 是
依據: repro: 在複本的 `scripts/lumos_tests/test_command_notes.py` 臨時加一題,跑 `python3.14 scripts/test_lumos.py -k zzprobe_newws`。題目內容:`_cn({"src/f1.py": "x\n"})`、`c.note("src/f1.py")`、`c.run("ls")`、`c.fake_git('case "$*" in *"/wt "*ls-files*) exit 1;; esac')`,接著 `git worktree add -q -b side {wt}; echo 2 > {wt}/src/f1.py; GIT -C {wt} commit -qam x`,拿掉假 git 後跑兩次 `ls {wt}`。
```
PROBE1 …這條指令改了哪些檔沒看到(列檔的 git 失敗);下一條指令會補看。
PROBE2 …這條指令改了哪些檔沒看到(先前的紀錄不在、讀不了或對不上了),已經重新記下現在的樣子,下一條指令起恢復正常。目前沒有還沒提交的程式檔。
PROBE3 ''
```
引句:「dirty = self.shoot(root, tell=not new, old=st)」

- **路徑**:同一條指令新開工作區又提交。指令後 `first()` 走 `new` 分支,但 `shoot()` 在新加的 `try` 外面(`scripts/hooks/claude/command-notes-hook.py` 第 410 行)。
- **壞在哪**:失敗落到 `look()` 的一般處理,印出「下一條指令會補看」(第 401 行)。下一條指令發現沒有快照,只能重拍。`src/f1.py` 的提交從頭到尾沒有推過筆記,第一則訊息的承諾是假的。
- **跟上一輪的關係**:這是 h4 同一類問題。修補只接住了 `fresh_tree` 失敗,沒接 `shoot` 失敗。`r2-intake.md` 寫「三條失敗路都看過,只有新開的工作區這條是先存快照」,漏了「快照沒拍成」這一條。
- **最小改法**:`look()` 接住 `FindFail` 時,如果存檔裡還沒有快照(`not st["shot"]`),改說「這次沒看到,之後也補看不到」,不要承諾補看。或在 `first()` 裡把 `shoot` 一起接住。另補一題讓 `ls-files` 在新工作區失敗。

歸因:有證據的原有漏查。同一支探針在 f4ef6691 與 fab884ee 上各跑一次,三行輸出逐字相同。

### F2 一條資安發現(守衛考題缺口),細節在保密段
severity: major
blocking: 是
依據: file: `scripts/lumos_tests/test_git_entry_env.py:1042`
引句:「_GEE_LOADERS = {"import_module": (0, "name"), "__import__": (0, "name"), "run_module": (0, "mod_name"), "run_path": (0, "path_name"),」

有一條資安發現,細節在保密段。涉及的函式是 `_gee_uses_of`。

歸因:有證據的原有漏查(指令與結果在保密段)。

### F3 一條資安發現(守衛判法有漏認,也有誤擋),細節在保密段
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_git_entry_env.py:1067`
引句:「提到動態載入的函式(叫它、換名字匯入、放進變數、用字串取)也算用到,只有當場叫它、而且寫明載的是哪一支的不算:名字可以是拼出來的。」

有一條資安發現,細節在保密段。涉及的函式是 `_gee_uses_of` 與 `_gee_loads_other`。

歸因:未判定。舊版只讀了程式,沒有實跑。

## 三問

**1. 上一輪的重大問題修好了嗎?**

| 編號 | 結果 | 行為證據 |
|---|---|---|
| h1 | 修好 | 把 `flush` 改成清掉所有人的話,`t_cmdpush_killed_midway` 紅 1 條 |
| h2 | 修好 | `resay` 拿掉「對方過期或已死」的條件,同一題紅 3 條 |
| h3 | 修好 | `shoot` 改成一律用全新存檔,`t_cmdpush_broken_state` 紅 1 條 |
| i1/j1 | 主要寫法已改判法 | 考題仍有缺口(F2),另有邊角(F3) |

非重大的 h4 只修了一半(F1)。

**2. 有沒有弄壞別的行為?** 除了 F3 的誤擋可能是這次新增的,沒找到修補造成的回歸,也沒看到夾帶無關改動。

**3. 新函式跟同類做法一不一樣?** `_sizes`、`_too_big` 接 git 失敗的方式跟 `_contents` 一致。`trim` 讀存檔沒有像 `load` 那樣接 `RecursionError`;只有存檔壞成極深巢狀才會碰到,我沒有列成發現。

## 看過、判為沒問題的重點

- **`first()` 三條路**
  - 先前有快照:重拍、講明、存檔。
  - 新開的工作區:`sort_out` 後存檔。
  - 新開的但查提交失敗:`fresh_tree` 在 `sort_out` 之前就丟例外,不會留下半套狀態。
  - 拿掉 `st is None`:存過檔的工作區都會記進 `seen`,正常情況下走向不變。
- **`flush`**:`deliver` 算完文字後立刻呼叫,中間 `say` 沒有改動,印出去的跟 `mark_sent` 比對的是同一份(讀碼判定)。
- **`_contents` 逐行讀**:內容含換行時按長度讀;空內容讀 0 位元組後吃掉換行;缺物件只有兩欄,會跳過(讀碼判定)。
- **`_too_big`**:舊版太大只略過舊版,工作目錄的現況也算進總量。
- **`Book.trim`**:一天內待推的存檔總量超過上限時,會一直超量,而且其他沒有待推的存檔(含別的會談剛拍的)都會被刪。要超過 200MB 才會發生,我判不到發現的程度,沒有實測。
- **接主線**:`.lumos/lint-waivers.json` 主線 663 筆、分支 644 筆、合併後 667 筆。兩邊的條目逐筆內容都在,沒有多出來的。主線在這次合併沒有改那兩支考題檔,不會丟東西。
- **逐行改壞的「等價/不補」理由**:一天界線差一秒、多清一次 `owes`,兩類理由都站得住。結果檔中段列的其他存活條目,標頭沒提;我只抽驗了 `resay` 條件那一類,現在有考題擋住。
- **角色鏡頭**:前端卡不適用(沒有前端程式)。`be-api-compat`:只改訊息文字,存檔欄位與版本號沒變。`be-authz` 不適用。

## 固定席筆記

派工詞沒有附固定席。我在複本跑了 `lumos impact`,範圍含接主線的改動,所以清單很寬,只分組判,沒有逐篇讀全文:
- **指令改檔偵測**:F1 抵觸「查不到要照實講」這一條。
- **掛鉤存活事件**:事件帳的 note 改成串接多個原因,種類判法沒變,不影響。
- **回合結束寫法檢查、graph-sync-coverage、hook信任邊界、改檔前推播**:修補沒改它們描述的執行路徑,不影響。
- **hook逾時預算**:`merge-claude-settings.py` 只改認檔名的正規式,不影響。
- **其餘 CLI、守衛、審查迴圈類節點**:修補沒動 `scripts/lumos` 與 `pre-push`,是接主線帶進清單的,不影響。

## 沒驗的

- 沒有整組跑 `t_cmdpush`,也沒有重複跑看新考題會不會時紅時綠。
- 第一次探針沒有指定 `TMPDIR`,在系統暫存留了一份 `gctl-run-4f9tksl7`,已刪掉。
- 我的實驗資料夾(含複本)已刪。
- 原工作區在我做事期間多了一個 `docs/.ledger/canary/…jsonl`,我沒有下過寫它的指令。

**總結**:h1–h3 確實修好。還有兩個重大:新工作區拍快照失敗時仍假稱會補看(F1),以及守衛考題有一處缺口(F2)。
