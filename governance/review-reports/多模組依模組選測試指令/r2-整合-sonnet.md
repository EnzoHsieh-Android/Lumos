severity: major

F1 表有錯時,規格閘會把「沒跑」當成「測試紅」,風險低計劃的新行為條款反而過關
severity: major
blocking: 是——照 spec 字面實作,規格閘會放行一個根本沒跑測試的條款,而且還會記下假的紅燈版素材。
- spec 段落:範圍 3、〈合約測試閘〉第二條、S3、S4。
引句:「平台的表有錯時那個平台的綁定測試判紅」
引句:「都是一支測試一格:多項時填最差那一項的」
- 問題與重現:
  1. spec 要求表有錯時 `_run_bound_tests` 回「紅」,而且不跑任何指令,所以 `tails` 與 `noresult` 旁路都沒有這一格。
  2. 規格閘經 `_spec_gate_judge_items` 取這個結果。`tails.get` 取到空字串,`_ran_count` 回 `(None, False)`,`_spec_gate_verdict` 回 `("red", "這棧還讀不出支數…")`。這一支被當成一般的紅,不是「指令沒跑起來」的弱證據。
  3. 風險低的放行條件 `_spec_gate_twoway_run_verdict` 要求「沒標 keeps 的每一條各自紅」。寫了表錯的平台上,新行為條款只要綁了測試,就自動得到紅,規格閘 PASS。
  4. `_redbase_collect` 對判紅的 Kotlin/Java 測試收「紅燈版素材」,等於替從沒跑過的測試存下假的紅燈快照。
  5. 同一類問題已有前科:`Issues/測試指令跑不起來被規格閘當成紅` 靠 `noresult` 旁路改判弱證據。新的紅沒掛進這個旁路。
  6. S3 與 S4 只驗合約測試閘判紅、規格閘「開跑前不略過」,沒有一列驗規格閘整體在表有錯時的結果。預期值表漏了這個入口。
- 佐證:
  - file: `scripts/lumos:17218-17235` `_spec_gate_verdict` 的 `n is None` 分支回 red
  - file: `scripts/lumos:17206-17216` `_spec_gate_judge_items` 只有 `nores` 命中才改判 weak
  - file: `scripts/lumos:16376-16394` `_spec_gate_twoway_run_verdict`
  - file: `scripts/lumos:16442` `_redbase_collect`
  - file: `scripts/lumos:87740` `_run_bound_tests` 現況的「紅且不跑」只有 dangling、fake、bad-name,規格閘的 items 永遠是 real,所以現況沒有這種紅進得了規格閘

F2 空窗期提示放的四處只在「設定本身壞掉」才印,選擇點「基準不綠」的實際訊息不經過它們
severity: major
blocking: 是——提示是 r1 整合、回滾兩席要的防護,按 spec 做,使用者實際看到的失敗訊息裡一個字都不會出現。
- spec 段落:〈設定鍵的印法與空窗期提示〉、S6 倒數第二列。
引句:「選擇點與人裁路徑裡印設定鍵的四處」
- 問題與重現:
  1. 這幾處印設定鍵,都在 run_cmd 缺、不是字串、沒有 `{method}`、或 Android 任務擋下時才走。
     - `_situation_rule_platform_for` 在 `scripts/lumos:90831-90836`。
     - `_situation_rule_android_cmd_problem` 在 `scripts/lumos:91493-91518`。
     - `cmd_guard_kill` 的「沒設定」在 `scripts/lumos:31727-31731`。
  2. 重現情境:表專案的 `run_cmd` 是合法的 `./gradlew :app:testDemoDebugUnitTest --tests '*{method}'`,選擇點守的測試 `moneyOnly` 在 core/money。四處的前置檢查全部通過,基準用 app 的指令跑,Gradle 回 No tests found。
  3. 使用者看到的是 `cmd_guard_kill` 的 `baseline 非綠(rc=…)` 這個 detail,加上選擇點的「基準不綠沒跑:moneyOnly」,人裁則是「殺傷力判定是 基準不綠——…」。這三條都不在四處之內,也沒有空窗期提示。
  4. S6 那一列只驗 `_choice_guard` 的訊息含提示。要驗的路徑是壞設定路徑,不是上面的真實失敗路徑。
  5. 名稱對不上:`_choice_guard`(`scripts/lumos:93631`)根本不印設定鍵。印鍵的是 `_choice_kill_guard`(`scripts/lumos:93991`,鍵在 `:94016`)。照 spec 字面找 `_choice_guard` 會找不到要改的地方。
  6. 四處之外還有叫人改 run_cmd 的訊息:`scripts/lumos:32494` 的「這次接不起逐測試覆蓋(run_cmd 要是帶模組的 test<變體>UnitTest 任務)」。
  7. 「平台有表」沒定義。表有錯的平台資料沒有 `module_cmds` 鍵、只有 `module_cmds_error`,實作可能判成沒表而不印提示,預期值表沒有這一列。
- 佐證:
  - file: `scripts/lumos:31805-31815` 基準非綠的 abort 列
  - file: `scripts/lumos:91032-91036` 人裁印「基準不綠」
  - file: `scripts/lumos:94781` 選擇點印「基準不綠沒跑」

F3 〈筆記與說明同步清單〉的規格閘那一項指向不存在的段落
severity: minor
blocking: 否——只是漏列與指錯,實作時改一下清單即可,不影響行為。
- spec 段落:範圍 7、〈筆記與說明同步清單〉。
引句:「講 `run_cmd` 的段落補」
- 問題:`Systems/規格閘.md` 全檔只有兩處提到 run_cmd,都在 choice-kill 合批編譯與逾時的 WHY 行(第 116、165 行)。
  - 沒有任何一句講「規格閘開跑前看平台指令有沒有 `{method}`」(`_spec_gate_runnable`)。
  - 實作者會找不到要補的那一句。要嘛改成「新增一行 WHY」,要嘛改指到真正描述這段行為的節點。
  - 規格閘開跑前的略過條件與修正關卡的判斷,也沒有一篇 Systems 筆記寫過。
- 佐證:
  - file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:116`
  - file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:165`
  - file: `docs/lumos-toolchain-knowledge/Systems/代碼審修正關卡.md` 全檔沒有 run_cmd 或 `{method}`

其餘查項(沒有發現,不列 finding):
- 入口盤點:`run_cmd` 全檔 215 處、`load_platforms(` 約 40 處。
  - 會拿平台指令跑測試或下判斷的入口,spec 都已點名。
  - 其餘 `run_cmd` 讀取點屬於選擇點、人裁、C# 預檢、初始化骨架與提示文字,在 spec 明說的不看表範圍內。
  - 覆蓋率、doctor、testmap 沒有跑 `run_cmd` 的路徑。
- 回傳形狀:沒有地方把平台資料逐鍵走訪、序列化或比對。`dict(pdata, default_platform=plat)`(`scripts/lumos:90857`、`:97471`)是淺複製,新鍵無影響。
- 鍵名碰撞:`module`、`derived`、`base_platform`、`module_cmds`、`module_cmds_error` 與平台資料(profile、root、profile_name、run_cmd、coverage、compile_check)及殺傷力結果列、帳本列的既有鍵沒有撞名。
- 相鄰計劃:
  - 「多模組設定漏列模組要講」處理的是 e2e 的 `app_dirs` 與新增告警閘,跟本表不重複、不互相打架。
  - `_gradle_build_dirs_fs` 抽出與該計劃已落地的 `_gradle_module_of` 一致。
  - `Android多模組支援總路線_計劃` 第 91 行仍寫「有自己名字的衍生平台」。這條已被 r1 拿掉合成名字的決定推翻,範圍 7 的「第一批改寫成前後兩半」可涵蓋,清單最好明點這句。
- 表有錯但測試落在沒列的模組也判紅:〈實務隱患〉明寫這是刻意取捨。「沒列到的照舊」指的是選指令的規則,不是判紅的豁免。兩者沒有矛盾。
- 沒有附加段的固定席問題:附加段列的固定席(bound-tests-gate、guard-kill)合約,本份設計沒有破壞。

最嚴重等級 major,blocking 共 2 條(F1、F2)。
