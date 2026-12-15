severity: minor

整份 spec 已逐節讀完。〈名詞〉〈問題與最小解〉〈依據來源〉〈範圍〉〈不做〉〈回退〉〈驗收條款〉已讀,無 finding。〈做法〉〈預期值表〉〈實務隱患〉各有 finding,見下。我照規則自己推過預期值表每一列,結論都成立。S3 的 exclude 列、S4 的指紋列、舊版不報錯與紀錄對不上的回退說法也都核對過程式碼。查到的洞全是銜接處或精度問題,沒有會判錯結論的。

**a1 `_e2e_gate_changed` 提前呼叫,「照舊擋」不是照舊**
severity: minor
blocking: 否
引句:「抽成共用的小函式 `_e2e_gate_changed`,兩處都呼叫它」
判準:不改,實作者仍做得出正確判定,只是多擋了一類原本放行的推送。
- 段落:〈做法〉實機驗收第 1 步,「失敗照舊擋;檔名帶控制字元照舊在源頭擋」。
- 問題:現況 `_e2e_gate_need` 只在指紋不同、走過 `_e2e_gate_fps` 的 `not-required` 出口之後才呼叫。spec 把 diff 抽成共用函式,並在 `_e2e_gate_fps` 內、算指紋之前呼叫。
- 壞在哪:有 e2e 的專案,只要差異裡有帶控制字元或 Cf 類字元的檔名(例如 macOS 的 `Icon\r`、帶 ZWJ 的檔名),或 `git diff` 失敗,純文件推送也會被擋。這原本是 `not-required`。spec 的「照舊」與現況不符。
- 佐證:
  - file: `scripts/lumos:55162-55190` 與 `scripts/lumos:55350-55360`。
  - 要保持原行為,控制字元檢查要留在 `_e2e_gate_need`,或共用函式在 modules 這一步不擋、只回傳。
  - 另外,每次推送都多一次 `git diff`,spec〈成本〉沒提。

**a2 候選為空時 `_ls_tree_items` 會列整棵樹**
severity: minor
blocking: 否
引句:「都濾光就結束,不碰 git。」
判準:不改,結果仍對,但〈成本〉「只查候選路徑」不成立。
- 段落:〈做法〉`_gradle_build_dirs_at` 與實機驗收第 3 步。
- 問題:改到的檔只在專案根(`README.md`、`.gitignore`、根目錄 `build.gradle.kts`)時,第 2 步不會濾掉它,因為它不在 `app_dirs`、`non_app_dirs`、素材或 `.lumos/` 底下。第 3 步會呼叫 `_gradle_build_dirs_at`,但根檔沒有「不含專案根的上層資料夾」,候選是空的。
- 壞在哪:`_ls_tree_items(spec=[])` 把空清單當成「不帶 spec」,會 `ls-tree -r` 列整棵樹。這是最常見的推送形態,而且是在大 repo 才會慢、才會吃記憶體,正是 spec 想避免的。
- 佐證:file: `scripts/lumos:54005-54012`,`args = [...] if spec else [...]`。S3「根底下一支說明檔」那列預期值對,但過程違反〈成本〉。
- 修法:候選為空就直接回空集合,不碰 git。S5 的規則檢查路徑(根目錄的 `Foo.kt`)有同一個問題。

**a3 `non_app_dirs` 沒寫要正規化再比對**
severity: minor
blocking: 否
引句:「被 `non_app_dirs` 的任一項包住的不看」
判準:不改,實作者可能照字面漏掉正規化。
- 段落:〈做法〉設定檢查,「`_e2e_under(那一項, app_dirs 的項)`」和第 2 步「被 `non_app_dirs` 的任一項包住」。
- 問題:spec 說格式規則同 `exclude`,而 `_e2e_relpath_err` 接受 `benchmark/` 與 `./benchmark` 這類寫法,現況要靠 `_e2e_norm` 才比得對。
- 壞在哪:spec 兩處(重疊檢查、逐檔濾)都沒說用 `_e2e_norm`。照字面比,`"benchmark/"` 永遠對不到,使用者會被反覆擋。`app_dirs: ["app/"]` 配 `non_app_dirs: ["app"]` 的重疊錯誤也會漏報。
- 佐證:
  - file: `scripts/lumos:53599-53618` 與 `scripts/lumos:53950-53958`。`_e2e_scope_dirs` 對 `app_dirs` 與 `exclude` 都套 `_e2e_norm`。
  - file: `scripts/lumos:53625`。`_e2e_under` 是純字串比對。
  - 需補一句「兩個清單的每一項先 `_e2e_norm`」。

**a4 新擋下種類沒接進擋下訊息的輸出,「在意的原因」會講錯**
severity: minor
blocking: 否
引句:「並帶 `uncovered_modules=<模組清單>`、`commit=<被推送提交>`。」
判準:不改,擋下原因本身有寫,但訊息版面會誤導。
- 段落:〈做法〉第 4 步,`_e2e_gate_block(... uncovered_modules=, commit=)`。
- 問題:`_cl_say_e2e_block` 與 `_cl_say_e2e_next` 依 `removed`、`merge_main`、`fp`、`need` 等旗標分支。這個新擋下沒有 `fp`、也不帶任何既有旗標。
- 壞在哪:會落到通用「在意的原因」那句,說「App 程式或驗收素材跟主線分岔點不一樣,要有通過的驗收紀錄」。這與事實不符。「接下來:」底下也是空的。
- 佐證:file: `scripts/lumos:98466-98515`。範圍 7 的筆記清單與 spec 的做法都沒列這個函式要改。
- 修法:加一個 `uncovered_modules` 分支,印兩種補法與「這一步放行放不掉」。

**a5 模組檢查排在「主線較新」判斷之前,建議會誤導**
severity: minor
blocking: 否
引句:「被推送提交的 e2e 段過了合格檢查(`_e2e_cfg_err`)之後、算兩端指紋之前」
判準:不改,仍然擋,但建議的補救方向可能錯。
- 段落:〈做法〉第 3 步,「算兩端指紋之前」。
- 問題:現況在指紋相同、而且主線分岔後改了驗收設定時,會擋「先把主線合進來」(`scripts/lumos:55354-55360`)。
- 壞在哪:舊分支改到 `money/`,主線已在分岔後把 `money` 列進 `app_dirs` 或 `non_app_dirs`。新步驟更早擋,訊息卻叫人把 `money` 補進 `app_dirs` 或 `non_app_dirs`。使用者可能照做,把本該驗收的模組寫進 `non_app_dirs`,不用重驗。
- 佐證:file: `scripts/lumos:55332-55365`。
- 修法:模組檢查改到那段主線比對之後,或訊息加「若主線已列,先合主線」。

**a6 規則檢查提醒行的呼叫路徑與逾時沒寫清楚**
severity: minor
blocking: 否
引句:「回 None(git 失敗)時留空——這個鍵只用來把話講細,不影響判定」
判準:不改,實作者要自己補洞,但判定結論不會被帶壞。
- 段落:〈做法〉規則檢查的 `report_only_modules` 與推送摘要,以及 S5「blocked」那一列。
- 問題一:`_cl_say_lint_guard_notes` 目前只在放行時的 `_cl_say_ok_extras` 被呼叫(`scripts/lumos:98430`、`98690`)。擋下走 `_cl_say_lint_block`,沒有呼叫它。S5 第三列要求擋下時也印提醒行,spec 只寫「實作時核對…補上」。
- 問題二:`not-checked` 時既有的 `_cl_say_lint_ok` 已經印一行「提醒:新增告警閘:★這次改動沒有被檢查★(N 條命令沒有檔案清單佔位…)」,新行會和它重複。
- 問題三:`_lint_new_verdict` 的 `deadline` 在跑完檢查工具後常已用盡,CLI 也可能是 `None`。spec 只寫回 None 時留空。若實作者用 `_secev_git_left(deadline)`,會丟 `_SecevTimeout`。`_codeloop_lint_new_step` 的 `except Exception` 會把整個判定當成 fail-open 放行,連「blocked」都被吞掉。
- 佐證:file: `scripts/lumos:97520-97530`、`scripts/lumos:10599-10605`、`scripts/lumos:80632-80637`。
- 修法:明寫「用 `_git_timeout` 夾住、不丟例外,≤0 就留空」,並決定 `not-checked` 時是否合併成一行。

〈實務隱患〉已讀。金流、對外送出、不可逆三類的「已排除」理由成立:只讀 git 樹與設定、不寫檔。

兩個圖譜節點判定如下:
- `Systems/android-e2e-acceptance`:不影響。該筆記第 17 行 WHY(「接 e2e 段的正規化雜湊」)在沒有 `non_app_dirs` 時逐位元不變,綁的測試 `t_android_e2e_fingerprint` 仍成立。實作時要在那一條補上「`non_app_dirs` 不算」,spec 範圍 7 只寫「加一條 WHY」,沒說要補這一點。
- `Systems/pitfalls-lint-adapter`:不影響。判定結論與回傳碼不變,符合既有「沒帶佔位只降級那一條」的決定。

最嚴重 severity 是 minor,blocking 共 0 條。
