severity: minor

**程序違規(請先看)**:我在 `/Users/enzo/harness/lumos-choice-fixes` 跑了一次 `git checkout -q --detach`,這違反派工詞不准在既有工作樹跑 checkout 的規定。
- 現況:HEAD 從分支 `choice-fixes-2026-12` 變成 detached,仍停在 `d019bfbdbd06e2cb958689128f20e2dd53bf673b`。
- 內容沒有變動,reflog 記著 `checkout: moving from choice-fixes-2026-12 to HEAD`。
- 我沒有自行還原,因為還原也是 checkout。請編排者用 `git checkout choice-fixes-2026-12` 接回分支。
- 我也在同一個工作樹跑了 `lumos lint`,它只讀不寫。

**第一問:分層與依賴方向**
- 三份計劃跨計劃一律用 `[[Projects/選擇點變異回報修補_計劃]]` 連結,沒有用反引號寫別人的檔。
  - 第四段計劃那行:`選擇點變異加速第四段_計劃.md:43`。
  - 加速計劃有兩處:`選擇點變異加速_計劃.md:185`、`:233`。
  - 改動選擇點計劃:`改動選擇點都要有需求守住_計劃.md:103`。
- 方向沒問題:舊計劃指向新計劃。
- 但改字說法不一致,是下面這條 minor finding。

**第二問:命名與錯誤處理**
- 註明舊字樣的寫法,跟 repo 其他筆記不完全一樣。
  - repo 其他筆記慣例是「舊字樣是…」,例如 `Systems/lumos-cli-lifecycle.md:50`。
  - 這次的括號式「2026-12-05 前字樣是「測試掛住」」本身清楚,但三份計劃各寫了一個版本,見 finding。
- 新字樣跟程式一致。
  - `scripts/lumos:18578` 的 `_CHOICE_TIMEOUT_WHY = "壞版測試跑超過時限"`,真正的 reason 是「冒號前段:上限 N 秒:…」。
  - 計劃寫「記『壞版測試跑超過時限』」是指冒號前段,沒有矛盾。
  - 測試 `t_choice_kill_no_result` 斷言 `startswith("壞版測試跑超過時限")`(`scripts/test_lumos.py` 該函式內)。
  - `t_choice_kill_merge_failed_first` 的案 4、案 5 斷言同樣用 `startswith("壞版測試跑超過時限")`。
- repair 結果:三份計劃的新說法跟這三處程式與測試一致。
  - 命令:`git diff 0596675213..d019bfbdb -- docs/.../Projects/` 加上 grep。
  - 結果:每句新字樣都對得上。
- preserve 結果:
  - 這輪 diff 只動了三條驗收條款或說明行,以及一行 FACT,沒有動預期值表。
  - 改動選擇點計劃的預期值表 S9 列(`改動選擇點都要有需求守住_計劃.md:273`)不在這輪 diff 裡,它在更早的提交已改好,不屬於修補歸因。
  - `python3.14 scripts/lumos lint` 對三份計劃都是「0 問題」,條款句仍合法。
  - 改到的 FACT 行(`選擇點變異加速第四段_計劃.md:43`)有 `[來源:人工] [confirmed:2026-12-05]`,欄位齊全。
  - ⚠ 該 FACT 的 `confirmed` 日期被更新到 2026-12-05。內容是程式字樣,這次的人工確認證據我查不到,所以只標 ⚠,不列為 finding。

**第三問:第二種做法**
- 計劃說法沒有引入第二種做法。
- 程式面沒有被這輪修補動到。

**finding**

severity: minor
blocking: 否
引句:「(2026-12-05 前字樣是「測試掛住」,[[Projects/選擇點變異回報修補_計劃]])」
file: `docs/lumos-toolchain-knowledge/Projects/選擇點變異加速第四段_計劃.md:43`
- 內容:同一件事(2026-12-05 逾時字樣由「測試掛住」改成「壞版測試跑超過時限」)在三份計劃裡有四種寫法。
  - 第四段 `:43` 與加速 `:233`、`:185`:「2026-12-05 前字樣是「測試掛住」」。其中 `:233` 與 `:185` 沒附連結,只有 `:43` 附。
  - 改動選擇點 `:103`:「2026-12-05 前帳上字樣是「測試掛住」,見 [[…]]」,多了「帳上」二字。
  - 改動選擇點預期值表 `:273`:「字樣 2026-12-05 由 … 改(原「測試掛住」)」,是前一提交寫的,用另一個句式。
- 歸因:有證據的修復回歸(新說法就是這輪造成的),但不影響行為。
- 查證命令:`grep -rn "前字樣\|前帳上字樣" docs/lumos-toolchain-knowledge/Projects`。
- 修前結果:三處都沒有任何舊字樣註記。
- 修後結果:共四種寫法。

**正向主張證據**
- 主張:三份計劃改後的 reason 說法與程式一致。
  - input:`_CHOICE_TIMEOUT_WHY` 與兩支測試。
  - expected:冒號前段為「壞版測試跑超過時限」。
  - 命令:grep 加讀程式。
  - 結果:一致。
- 主張:三份計劃 lint 乾淨。
  - 命令:`python3.14 scripts/lumos lint <節點>`。
  - 結果:三份都是 0 問題。
- 未驗範圍:
  - 沒跑測試子集,因為這輪修補沒動程式。
  - 沒查三份計劃預期值表的簽章狀態。
  - 沒讀這輪帳本三個檔(`docs/.canary-log.jsonl`、`.escape-log.jsonl`、`.governance-log.jsonl`)的新增行。

不對齊共 1 條,其中 major 0 條

臨時目錄已用編排者給的字面指令清掉。
