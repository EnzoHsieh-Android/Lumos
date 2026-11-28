severity: major

## C1 skip_dirs 讀「可信版本」的兩處保護,測試抓不到被改壞
severity: major
blocking: 是——測試宣稱守的是計劃條款 S1 與第一條 WHY(分支不能靠自己寫的設定讓自己生效),卻守不住「增量推送」與「沒有主線」兩條路。
引句:「    ref, note = _trusted_decl_ref(root, base, no_mainline_reads_base=False, why_text=_TRUSTED_REF_WHY_SKIP)」

1. 現行程式行為正確,問題在測試。
   - 輸入:主線沒有 skip_dirs;分支第一個提交加了設定;第二個提交改 debug、debugger、main 各一支 .kt;範圍 `HEAD~1..HEAD`(起點在分支上,模擬第二次推送)。
   - 預期:全挑、略過 0 支。
   - 修後版實際:全挑,綠。
2. 翻紅重現,在實驗複本改壞,各跑一次:
   - 改壞一:把 `_trusted_decl_ref(...)` 換成 `ref, note = base, None`,也就是讀範圍起點(WHY 的「不選」明列的做法)。
     - `-k choice_points_skip_dirs`:24 passed,0 failed,照綠。
     - 另補一支增量案例(程式在 `_skd_repo` 上加第二個提交):紅,`debug/x/A.kt` 被略過。
     - 現有 `t_choice_skip_setting_silent_when_unused` 會紅,但那是別的原因(沒有共同祖先的提醒)。繞過本身沒有測試擋。
   - 改壞二:`no_mainline_reads_base=False` 改 `True`。`-k choice_points_skip_dirs`(24 passed)與 `-k choice_skip_setting`(3 passed)都綠。
3. 為什麼抓不到:
   - `_skd_repo(None, branch_cfg=…)` 把設定和改動放在同一個提交,範圍起點剛好是主線上的提交,讀起點與讀分叉點結果一樣。
   - 測試裡沒有「沒有 main/master」的案例。
   - 結果是整個可信版本機制可以被改回讀起點,測試全綠,而增量推送會讓分支設定生效、少挑選擇點、推送閘少擋。
4. 補法(只給測試寫法):
   - 增量案例:分支先提交設定,再提交改動,範圍取第二個提交,預期全挑。
   - 無主線案例:只有分支、沒有 main/master,且起點帶設定,預期全挑。
5. 歸因:有證據的原有漏查。
   - d409a4e 的 `_choice_skip_dirs_at` 也是同一行讀法(`git show d409a4e82:scripts/lumos`)。
   - d409a4e 的測試沒有增量或無主線案例(`git show d409a4e82:scripts/test_lumos.py | grep` 查不到),修補差異沒補。
   - 兩版我只做了讀碼比對,沒有在 d409a4e 上重跑翻紅。

## C2 形狀檢查有幾條邊界沒被測試釘住
severity: minor
blocking: 否——行為目前正確,只是現有測試抓不到被改壞。
引句:「    if _config_glob_error(d) or _path_special_chars(d) or any(ch in d for ch in "*?[]"):」

1. 改壞一:`"*?[]"` 改成 `"*"`。
   - `-k choice_points_skip_dirs` 照綠(24 passed)。
   - 現有案例只有 `app/src/*`,方括號與 `?` 沒案例。
   - 沒了這條擋,`app/src/de[bug]` 會被收下,拿去比對時方括號被當字元集合。
2. 改壞二:`len(segs) < 3` 改成 `< 2`。
   - 同一個測試照綠,因為案例裡沒有 `src/debug`。
   - 這是作者比計劃嚴的地方:根目錄單模組的 `src/debug` 不收。目前行為正確(我直接呼叫確認回 None)。
3. 歸因:有證據的原有漏查。這兩行檢查是 r2 新改,修前版用別的寫法,所以兩版不能同案對照,只能說修補沒把這些案例補進去。
4. 另外已直接呼叫確認,行為都對:
   - `app/src/debug/` 收。
   - `app/src/debug//`、帶換行、`./` 開頭、`/` 開頭、反斜線、`..` 都擋。
   - `Main` 結尾與 `main` 擋。
   - `Test` 結尾與 `test` 開頭擋。
   - `src/debug` 擋。
   - `a/src/debug/src` 擋。

## C3 主線不叫 main 或 master 時,skip_dirs 靜默永遠不生效
severity: minor
blocking: 否——安全方向(全挑),只是使用者看不到原因。
引句:「    if why == "no-mainline":」

1. 輸入:主幹叫 develop,沒有本機 main 或 master;主線版設了 skip_dirs;分支從它分出去;範圍 `HEAD~1..HEAD`。
2. 路徑:`_choice_skip_dirs_at` 走 `_trusted_decl_ref` 時,`_mainline_ref` 只認 `main`、`master`(及其 upstream),回 `no-mainline`。`no_mainline_reads_base=False` 讓它回 `(None, None)`,`_choice_skip_dirs_at` 再回 `([], [])`。
3. 重現:在複本把 `_skd_repo` 的分支 `main` 改名 `develop` 後呼叫 `_choice_changed`。三支都被挑、略過 0 支、標準錯誤空白,所以不知道設定為什麼沒生效。
4. 對照:推送範圍起點 `_push_range_start` 的 `_push_mainlines` 會認遠端 HEAD,同一專案的推送範圍算得出來,skip_dirs 卻判成沒有主線。
5. 歸因:有證據的原有漏查。d409a4e 同一行讀法,計劃也明寫「其餘不出聲」。這裡只是指出與 `_push_mainlines` 的主線集合不一致。我沒有在 d409a4e 上實際跑。

## 已讀,無 finding
- 設定讀法(`_choice_skip_dirs_at`、`_choice_skip_dirs_config`)的狀態分支:
  - 空樹與全零起點、`missing`、`unreadable` 加原文判斷、`git-failed`,都照計劃。
  - 沒有共同祖先的提醒只在工作目錄原文提到 skip_dirs 時才印。
  - 讀可信版本用 merge-base(起點, 主線),起點在分支上的情況也由它兜到分叉點。
  - 讀碼確認;這條路的測試缺口見 C1。
- glob 比對:直接呼叫 `_choice_skip_hit` 試了下列路徑,都正確。
  - 中文、空白、方括號在子路徑、大小寫不同、結尾斜線、`x/app/src/debug`、`debug2`、NFD 組字、換行在子路徑。
  - 效能:5000 檔乘 500 項約 1.5 秒,可接受。
- 三處同判法:choice-points、choice-kill、推送前都經 `_choice_changed`。
  - 唯一解構點 `_choice_changed_cached` 與 `_choice_requirement` 已改成三值。
  - 推送前那道有快取,略過那一行只印一次。
  - 全被略過時 `_choice_requirement` 回「改到的行沒有 Kotlin 正式碼」,不擋推送。
- `--only`:
  - 多值解析、去重、`_choice_kill_pick` 的集合比對、`_choice_only_problems` 的四種原因(含略過、算不出、乾節點、沒有壞法、候選用完)與排序,全部驗過。
  - `_choice_kill_precheck` 對已放行行逐行印、其餘照跑;`_choice_kill_add_todo` 截斷提示、與 `--reach-only` 互斥都對。
  - 擋下標題走 `_situation_rule_say`;`ck_only` 只有一處消費。
- 手冊 `commands/06` 提到的 `choice-layer --template --redo <檔>:<行>`:
  - `--redo` 存在(`scripts/lumos:85932`),`_choice_layer_want` 會納入指定行。

## 三問
1. 原問題修復效果:
   - ①glob 比對與 KMP 擋法(commonMain、androidMain、`*` 都擋):直接呼叫 `_choice_skip_dir_ok` 與 `_choice_skip_hit` 確認。
   - ②`--only` 不可跑的行列原因並 rc 2:`-k choice_kill_only` 13 passed。
   - ③沒用 skip_dirs 的專案不出聲:`-k choice_skip_setting` 3 passed。
   - ④`--only` 擋下標題走 `_situation_rule_say`、略過字樣用「有改動的檔」:在 `-k choice_points_skip_dirs`(24 passed,依賴程式本身)裡驗過。
   - 以上是修後版的行為證據,我沒有在 d409a4e 上逐項重跑,所以「修前紅、修後綠」未判定。
2. 相鄰路徑仍成立:
   - 單一 `--only`、已放行行不重跑、`--no-merge` 加 `--only`、`--max-mutants` 截斷。
   - 舊設定沒有 `choice` 鍵會當沒設。
   - 舊呼叫端解構兩值:repo 內只有 `scripts/lumos` 與 `scripts/test_lumos.py` 用,已一併改成三值。
   - 未驗:真實 `git push` 掛鉤整條路、Windows 大小寫路徑、SHA-256 repo。
3. 新發現的修前修後結果:
   - C1、C2、C3 的程式行為兩版相同(讀碼),差別只在測試覆蓋,所以沒有修補造成的回歸。
   - 沒有發現會做出錯行為的 bug,所有 finding 都是測試守不住或使用者看不到原因。

實驗複本與暫存已用字面絕對路徑刪除:複本目錄、我的 `gctl-run-*` 現場共三份(其中一份是我改壞程式後留下的紅測試現場)。

最嚴重:major
blocking 條數:1
