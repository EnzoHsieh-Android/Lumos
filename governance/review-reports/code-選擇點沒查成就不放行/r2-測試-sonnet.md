severity: major

### F1 C# 選擇點手冊仍寫「不是 UTF-8 的檔不擋」,實際會擋下推送
severity: major
blocking: 是
file: `skills/csharp-idioms/choice-points.md:82`
引句:「編碼不是 UTF-8(C#、Swift;Kotlin 照舊用替代字元讀,判斷行不受影響)」
依據: `repro: TMPDIR=<gctl-run-* 目錄> HOME=<它底下的 home> python3.14 -c "import sys; sys.path.insert(0,'scripts'); import test_lumos as T; s,h=T._ckd_src(1,'k'); fake=T._cs_fake_sg({s:h}); root=T._ckd_repo({'src/App/A.cs':T._ckd_big5()}); got,_=T._ckd_push(root,fake); print(len(got), got[0].splitlines()[0]); print(got[0].splitlines()[-1].strip()); T._ck_cleanup(root,fake)"; grep -c "推送前只提醒、記帳、不擋" skills/csharp-idioms/choice-points.md`
```
1 [選擇點] 沒查成·單一檔:1 支檔查不了(1 支檔)
src/App/A.cs(編碼不是 UTF-8,沒檢查)
1
```
- **壞在哪:**手冊第 82 行寫這種檔「算進沒檢查到:推送前只提醒、記帳、不擋」。主程式、計劃的單一檔列和 S10 都是擋。
- **同一份手冊自相矛盾:**第 76 行寫的是要修檔或逐檔放行。照第 82 行做的人會以為能推,結果被擋。
- **同一行另一句也過時:**它寫 UTF-16 的檔「git 當成二進位檔、沒有逐行差異」,但推送這一道取差異時已帶 `--text`(這半句是讀碼判斷,沒另外實跑)。
- **為什麼考題沒抓到:**`t_choice_docs_no_since_advice` 只比對同時含「選擇點」與「推送」、而且是「沒裝/不在/裝不起來/算不出來 … 只提醒」的行,這一行不符合。

歸因:有證據的原有漏查(這次修補沒碰這一行)。`git show 74c41332:skills/csharp-idioms/choice-points.md` 第 82 行同樣有這句;用修前主程式跑 big5 案例也是擋下。主線 `f56fbe08` 第 81 行原本就有這句,是這次變更改了行為、手冊沒跟著改。

### F2 「不說挑不出壞法」那條斷言比錯字串,錯誤訊息回來了也照綠
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_checked.py:1068`
引句:「掃描中途才發現表壞 → 擋、講選擇點表、不說挑不出壞法、不准降 light」
依據: file: `scripts/lumos:118335`
- **哪裡錯:**斷言寫的是 `"挑不出壞法" not in out`,主程式印的卻是「改到的行沒有**挑得出**壞法的」,所以這個條件永遠成立。
- **實測改壞:**把 `lines()` 裡的 `and not self.bad` 拿掉後,三次推送都印出「選擇點:改到的行沒有挑得出壞法的(例如只改了 log、import),這次不用處置」,這支仍是 pass=4 fail=0。
- **範圍:**擋不擋與帳上去向由同一支的其他斷言守著,漏掉的只是這句誤導訊息。
- **考題說明也不實:**docstring 寫「只看有沒有命中、不看那支檔有沒有真的算完 → 三條都紅」。實際拿掉 `r in self.done` 只紅 1 條(第三段「算法沒說那支算完了」),因為表壞那兩段的檔早已先記成沒查成。

歸因:有證據的修復回歸(新考題本身的缺口)。修前主程式沒有這支考題。

### F3 「掃描語言變少時重讀改動」單獨改壞,考題不會紅
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_checked.py:1086`
引句:「翻紅釘:取差異收子模組、檔名只認引號、掃描語言變少時重讀改動 → 各自那條紅。」
依據: file: `scripts/lumos:118243`
- **實測改壞:**只拿掉 `_choice_changed_subset(...)` 那一行 → pass=3 fail=0。只拿掉 `_choice_compute` 傳的 `bad_names_ok` → pass=3 fail=0。兩個一起拿掉才紅(引號檔名那條)。
- **意思:**兩道互相兜底,現在的行為沒壞,但 docstring 宣稱的第三個翻紅釘不成立。
- **另外兩個釘成立:**子模組、非 UTF-8 檔名各自改壞都會紅。

歸因:有證據的修復回歸(新考題的宣稱)。修前沒有這支考題。

### F4 掛鉤備用判斷的「合併提交」與「列不出檔名就擋」沒有考題
severity: minor
blocking: 否
file: `scripts/hooks/pre-push:774`
引句:「for what, ch, want in (("改到 C#", {"src/App/A.cs": s1}, False), ("只改文件", {"README.md": "改\n"}, True)):」
依據: file: `scripts/lumos_tests/test_choice_checked.py:1032`
- **缺什麼:**新增的兩個情境都是只有一般提交的新分支首推。
- **照綠的改壞一:**把 `log -c` 的 `-c` 拿掉,合併提交裡解衝突改到的 `.cs` 就列不出來,而兩個情境沒有合併提交,結果不變。
- **照綠的改壞二:**把 `|| _ck_files="(列不出這次改了哪些檔)"` 換成空字串,兩個情境的 git 都不會失敗,結果也不變。待驗範圍 G7 把「列不出檔名時照擋」列為要保住的行為。
- **驗證方式:**這條是讀考題推演的,沒有實跑掛鉤考題。

歸因:未判定(修前沒有考這個分支的情境,沒跑兩版對照)。

## 三問
1. **原問題修好了嗎**
   - G1 已修好。同一輸入(假工具回型錄沒有的列號 ZZ-1):
     - 修前:PASS,印「改到的行沒有挑得出壞法的」,對帳寫「不用查 1」。
     - 修後:BLOCKED,對帳寫「沒查成 1」。
   - G2 到 G6 對應的新考題在修後全部通過。我只在修後跑,沒逐一做修前對照。
   - G7(掛鉤)未判定,沒跑。
2. **有沒有弄壞別的行為**
   - 修後實跑通過的考題:
     - `scan_time_table_broken`、`submodule_and_odd_names`、`guard_outside_repo_bounded`、`each_total_shared`
     - `failopen_rows_fit`、`messages_say_why`、`declared_reads_fail`、`light_not_printed`
     - `samples_hit`、`docs_match`、`ledger_per_language`
   - 沒跑、未判定:`test_090`、`test_104`、`test_114`、`test_122` 的改動,`t_env_names_registered`,掛鉤那支。
   - 時綠時紅:`each_total` 的秒數門檻有餘裕,沒看到問題。`samples_hit` 在沒有 ast-grep 的機器會走 `_SrcOnly` 跳過,不會假綠。
3. **同一案例修前修後**:見上面第 1 點與各條歸因。

**改壞後確實會紅的(考題有效)**
- 子模組與非 UTF-8 檔名:取差異收子模組、拿掉檔名判斷、拿掉 `file_bad` 的 `but`。
- 版本庫外的測試:跟進外面資料夾、讀磁碟不看時限、不記 `outside`、拿掉「太大」分支。
- 合計時限與帳的大小:每語言各一份合計、`fail-open` 不縮清單、量長度時少帶提交編號或原因、擋下事件不縮清單。
- 訊息:只改名沒理由、舊標題、單獨詢問不講設定無效、推送參數只給一個、警告不跳脫。
- 宣告讀取的四個條件。
- 兩個「不准降 light」。
- 表壞時不呼叫 `table_down`、重驗時不跳過已記的檔。

## 固定席與證據包
- **`code-loop守衛main-direct盲區`、`bound-tests-gate`、`guard-kill`**:修補動到掛鉤的只有備用判斷的檔名列法與重跑指令字串,沒碰 bound-tests、殺傷力的離開碼或 `--json` 輸出,判不影響。
- **`lumos-cli-lifecycle`、`lumos-cli-read`**:沒碰 re-inject 與 search,不影響。
- **`測試假綠形態`**:多數新考題有前置或對照斷言。F2 是「條件永遠成立」的斷言,屬這一類的缺口。
- **`測試執行器`**:`test_090` 改成家目錄要在暫存根底下才算執行器,跟主程式現行判法的考題一致。該支沒跑。
- **`pitfalls-code-loop` 與其餘只列名的節點**:修補沒改它們描述的分級或審查流程。只列名的節點我沒逐篇讀。
- **新增殘留**:我這包與修補程式包搜 `residual` 都是 0 筆,新增的帳只有 canary、escape、fix-check 類,沒有新增問答列。
- **證據 `Ea97204f59877`(資源,`scripts/lumos:49074`)**:是 `_confirm_tty_open` 開控制終端回傳 fd,修補沒改這段,與這次修補無關。呼叫端有沒有關 fd 我沒查。

實驗目錄 `/tmp/lumos-seat-work/code-選擇點沒查成就不放行/r2-測試-sonnet` 已刪,repo 內沒有改任何檔。

最高等級:major(只有 F1,其餘三條 minor)
