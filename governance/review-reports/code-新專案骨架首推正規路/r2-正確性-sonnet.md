severity: minor

這輪只審修補範圍(`_sh_quote` 套到三處印出的指令)。第 4 鏡頭的放行檔扣行和 C-18 兩項這輪沒有重審,也沒有重驗圖譜鏡頭。含空白、中文、單引號、`$` 與反引號的路徑,修後照抄都能建成家;開頭是 `-` 的路徑與含換行的路徑,修前修後都照抄不了。

### F1 開頭是 `-` 的檔名,印出的 `--code <檔>` 照抄仍被 argparse 拒絕
severity: minor
blocking: 否
引句:「L.extend(f"      lumos append {first} about_code {_sh_quote(x)}" for x in take)」
審材外查證:``file: `scripts/lumos:468` ``(`_sh_quote` 只是 `shlex.quote`,開頭 `-` 的字串不會被加引號)
失敗場景:根目錄檔 `-x.kt` 或資料夾 `-d/x.kt`。印出 `--code -x.kt`,照抄後 `lumos new system` 回 rc2「argument --code: expected one argument」。
重現:`-x.kt`、`-d/x.kt`、`-b/build.gradle.kts` 三例,修前與修後都是同一個 rc2,引號對它沒有作用。
歸因:有證據的原有漏查。修前修後結果相同,不是修補造成的回歸。
補充:修法是改印 `--code=<檔>`,`append` 那條要先確認 argparse 接不接。這一條可以放行。

### F2 檔名含換行時,指令被切成兩行
severity: minor
blocking: 否
引句:「L.append("      lumos new system <名> " + " ".join(f"--code {_sh_quote(x)}" for x in take)」
審材外查證:``file: `scripts/lumos:53718` ``
失敗場景:檔名 `a/b\nc.kt`,`shlex.quote` 在引號內帶著真換行,印出的指令跨兩行,照抄是殘缺引號。
重現:修前 `--code a/b` 的 rc2 是「找不到檔」,修後 shell 回 `unexpected EOF`,兩邊都不能用。
歸因:有證據的原有漏查。這個輸入在實務上近乎不存在,可放行。

### 三問回答
1. **原問題修好了嗎?**
   - repair 案例(含空白路徑)。
     - claim:印出的建置設定指令、資料夾分組的 new 指令、append 指令,檔路徑都是單一 shell 參數。
     - input:`gradlew`、`my app/build.gradle.kts`、`my app/src/M N.kt`。
     - expected:照抄執行後建成家。
     - 修前:`lumos new system 建置設定 --code my app/build.gradle.kts` 回 rc2「不認得這幾個參數:app/build.gradle.kts」。
     - 修後:`--code 'my app/build.gradle.kts'` 與 `--code 'my app/src/M N.kt'` 兩條都 rc0 建出節點。
     - 命令:`python3.14 scripts/test_lumos.py -k skelpush_nodehome` 24 項全過,含 `t_skelpush_nodehome_paths_with_spaces_quoted` 的 7 項斷言。
     - 歸因:我自己在臨時 repo 用修前版與修後版各跑一次,用 `sh -c` 執行印出的行,結果與測試一致。這是修補造成的修復。
   - 我另外補的案例,修前與修後的對照:
     | 輸入 | 修前 | 修後 |
     |---|---|---|
     | 中文路徑 `應用/主畫面.kt` | rc0 | rc0 |
     | 單引號 `it's/a b.kt` | `sh` 回 unexpected EOF | rc0 |
     | `a/$HOME` 加反引號 `x` | `$HOME` 被展開,回 rc2 找不到檔 | rc0 |
     | 反斜線 `a/b\c.kt` | rc2 | 仍 rc2 |
     - 反斜線一例,修後引號是對的,但 `--code` 自己把 `\` 當成 `/`(回「a/b/c.kt 不是這個 repo 裡的檔案」)。這是 `--code` 的路徑正規化,不是這次修補引入的。
   - 候選家的 append 路徑(commit 後新增 `my app/build.gradle.kts`)。
     - 修後印出 `lumos append Systems/建置設定 about_code 'my app/build.gradle.kts'`,照抄後 `home check --staged` rc0。
     - 修前我用同一支檔手動下沒加引號的版本,回 rc2,recheck rc1。
2. **修補處的正常、錯誤與相鄰路徑仍成立嗎?**
   - ASCII 路徑照原樣印:`shlex.quote` 對 `[\w@%+=:,./-]` 這類字元不加引號,`gradlew app/build.gradle.kts settings.gradle.kts app/src/Main.kt` 的輸出在修前修後一致,兩條指令都 rc0。
   - preserve 測試:`t_skelpush_nodehome_build_scripts_one_command`、`t_skelpush_nodehome_printed_command_passes`、`t_skelpush_nodehome_build_script_candidate_home`、`t_skelpush_nodehome_build_candidate_edges` 全過。`t_nodehome_check_message_groups_and_truncates` 另外單獨跑,也過。
   - 錯誤路徑:判定(哪些檔要家、擋不擋)沒動。有一個我沒調查的疑點:`home check` 提示行「出現 `lumos new system <名> ...`」這一條的錨點是否依賴 `<名>` 字面,我沒有確認。
   - 不會讓原本能跑的變不能跑:引號只會讓字串變安全,我試過的所有特殊字元,沒有一個是修前能建、修後不能建的。
3. **新發現在修前修後各是什麼結果?**
   - F1:修前 rc2,修後 rc2,結果相同。
   - F2:修前 rc2(找不到檔),修後 shell 語法錯,結果同樣是不能用。
   - 兩條都不是修補造成的。

### 未驗範圍
- 放行檔扣行與 `_choice_*`。
- C-18 的 ast-grep 排除規則。
- 圖譜鏡頭(固定席節點沒附,這次沒有重驗)。
- 測試品質:新測試用 `shlex.split` 檢查參數邊界,再真的執行指令並重跑 home check,獨立判準足夠,但只覆蓋空白路徑,沒覆蓋單引號與 `$`,這部分我是自己補跑的。

臨時目錄 `/tmp/lumos-seat-work/code-新專案骨架首推正規路/正確性-sonnet` 已照指令刪除。

severity 最高 minor,blocking 共 0 條。
