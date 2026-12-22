severity: major

這份計劃的方向站得住腳:混用確實會發生,`core.hooksPath` 實查指到主目錄的 `scripts/hooks`,九道閘的「其他非零 → 放行」出口也與程式現況相符。我找到 6 個會壞的地方(major 4 條、minor 3 條),另有一條被計劃漏看的舊決策與兩篇受牽連的筆記。

**Finding 1:範圍 5 把標準錯誤導到 `$_PP_TMP` 的檔,暫存目錄被刪時那一道閘根本不會執行**
severity: major
blocking: 是。暫存目錄消失時,七道閘會以 rc=1 假擋下,而且沒有任何閘輸出。
- spec 段落:〈範圍〉5「拿錯誤輸出」,以及〈實務隱患〉「標準錯誤改寫進暫存檔」。
- 問題:bash 的 `cmd 2>"$f"` 開檔失敗時不會執行 `cmd`,並回 rc=1。
  - 我用 `/bin/bash -c` 驗過:目錄不存在時 rc=1,指令沒跑。
  - 對 `home`、`note-shape`、`drift`、`room-guard`、`secret-scan`、`contract-diff`、`reread` 這些 rc1 就是擋的閘,這會變成沒有任何閘輸出的假擋下。
  - 對 `push-range`,每個 ref 都會多印一行開檔錯誤。
  - 計劃只說「EXIT 陷阱會清」,沒寫暫存目錄中途消失怎麼辦。
  - 現有掛鉤為這件事特別設計過:`pp_record_block` 與 `pp_touched_file` 把重導向包成一組。
- 會壞的測試(計劃沒列)。
  - `t_prepush_block_survives_lost_record`:用 `FAKE_RM_TMP_CMD="home"` 在 home 閘執行中刪暫存目錄,斷言輸出沒有「No such file or directory」。
  - `t_prepush_touched_file_write_fails_quietly`:第二個斷言,第二次 `push-range`(逐 ref 迴圈那次)會因為目標檔開不了而印出開檔雜訊。
引句:「其他七道今天把標準錯誤直接印到終端,改成執行時寫進這次推送暫存資料夾」
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/hooks/pre-push:127-134` 既有的 `pp_record_block` 就是為暫存目錄消失設計的寫法。
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/test_lumos.py:98123` `t_prepush_block_survives_lost_record`,內含 `FAKE_RM_TMP_CMD="home"` 那段斷言。
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/test_lumos.py:98152` `t_prepush_touched_file_write_fails_quietly`,斷言 ② 會紅。

**Finding 2:新掛鉤配舊 lumos 時,「版本對不上」那句話根本到不了使用者眼前**
severity: major
blocking: 是。計劃自己說最常見的混用情形,最關鍵的那句提示會被吞掉。
- spec 段落:〈為什麼〉第三點、〈範圍〉5、〈範圍〉6、〈實務隱患〉「擋下檔格式改了」。
- 問題:計劃只考慮「舊掛鉤配新 lumos」,沒考慮反方向,也就是計劃自己說最常發生的「新掛鉤配舊 lumos」。
  - 舊 lumos 的 `cmd_push_summary` 只收三欄,`len(parts) != 3` 的行直接丟掉。
  - 我用現行的 `lumos push-summary` 餵一行四欄,印出「共有 1 筆擋下(0 道閘)」與「其中有 1 筆的原因沒寫進暫存檔,細節看上面各段」,rc=0。
  - 掛鉤的代碼審判定路徑,`cl_rc` 不是 0 或 1 時不印 `_cl_out`(`else` 分支只轉印符合 `_cl_ok_forward_re` 的行)。
  - 範圍 5 只寫「記一筆擋下」,沒寫掛鉤要把那一句直接印到標準錯誤。
  - 所以「版本對不上」只存在四欄的 `block` 那一行,而那一行正是舊 lumos 會丟掉的。
  - 結果:推送被擋,畫面上寫「細節看上面各段」,上面卻什麼都沒有。
  - 舊 lumos 連 `push-summary` 都沒有時也一樣:範圍 6 那行字同樣指向不存在的內容。
- 預期值表 S5 與 S1 的假 lumos 都用 `FAKE_NEW=1`,實際轉給當前的 `push-summary`,這個路徑從來沒被測到。
引句:「判到參數錯誤時只設一個變數」
引句:「擋下原因看上面各段」
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/lumos:87014-87020` 三欄過濾 `if len(parts) != 3: continue`。
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/hooks/pre-push:716-720` rc≠1 時的 `else` 只轉印符合條件的行。

**Finding 3:至少 9 支既有測試會紅或矛盾,計劃只列了 3 支新測試與一句「跑一遍子集」**
severity: major
blocking: 是。計劃沒盤點哪些測試要刪、改、重寫,實作者會在推送閘(`anchor approve` 簽名那一關)才發現。
- spec 段落:〈驗收條款〉S3~S7、〈實務隱患〉「讀原文的測試」。
- 具體會壞的測試:
  - `t_prepush_mixed_versions`(行 98304):專測「舊 lumos 不帶 `--keep-going`」與簡版彙總。
  - `t_prepush_plain_summary_anchor_note`(行 98381):斷言「簡版彙總」字樣。
  - `t_prepush_summary_records_event`(行 98714)③:斷言 push-summary 失敗時印「簡版彙總」。
  - `t_prepush_next_step_is_the_call_the_gate_ran`(行 98563)⑥:斷言「簡版彙總」。
  - `t_push_summary_anchor_note_and_separators`(行 98401)與 `t_push_summary_repo_root_like_push_range`(行 98438):餵三欄的 blocks 檔,計劃改成不收三欄後兩支全紅。
  - `t_prepush_feature_branch_old_lumos`(行 146182)、`t_spec_gate_push_choice_range`(行 168853)、`t_doctor_ci_capped_for_prepush`(行 216007):都是靠「舊版沒有某字樣就不帶旗標」的假設寫成的。
  - `t_prepush_secret_scan_old_lumos`(行 200835)與 `t_prepush_contract_diff_mapping`(行 208740):專測探針與「沒有這支指令的提醒」,計劃要拆掉的就是它們。
  - `t_prepush_contract_diff_off_unchanged`(行 208841):把「掛鉤原文拿掉那一段」當舊掛鉤,比對兩者輸出逐字相同。計劃在不擋時多印「12 道閘…」一行後,新舊掛鉤印的道數是 12 對 11,必紅。
  - `t_prepush_cl_reason_sentences_match_plan`(行 99292):只讀舊計劃,仍會綠,但計劃沒說 `_PPC_KIND_SENTENCES` 與它的去留。`_CL_KIND_SAY` 的句子沒有任何東西綁住它。
- 假 lumos 本身(`_PPC_FAKE`,行 97856)也要改:非 `FAKE_NEW` 路徑印英文 `unrecognized arguments`,這在新判法裡就是「沒擋」。
- 其餘約 60 處 `FAKE_NEW="1"` 與 `_ppc_set_new` 的字樣注入,在探針拆掉後變成死碼,也要一併清。
引句:「讀原廣的測試」
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/test_lumos.py:97856-97895` `_PPC_FAKE` 的 `FAKE_NEW` 分支。
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/test_lumos.py:208841-208871` 以「拿掉那一段的掛鉤」做逐字輸出比對。
(引句更正:上一行寫錯,請以此行為準。)
引句:「讀掛鉤原文的測試(中斷就停清單、轉印樣式、上線標記)要跑一遍子集。」

**Finding 4:其他計劃、筆記綁的測試會懸空或與新行為矛盾,計劃的〈範圍〉8 沒涵蓋**
severity: major
blocking: 是。`[test:]` 綁定的測試被刪或語意相反,會讓舊計劃的驗收條款懸空。
- spec 段落:〈範圍〉3「漂移守衛 `t_prepush_cl_reason_table_matches_lumos` 刪掉」、〈範圍〉8、〈驗收條款〉S7。
- 被刪的測試仍被其他計劃綁定:
  - `Projects/秘密掃描與套件弱點接進推送前_計劃.md:812` 的 [S43] 綁 `t_prepush_cl_reason_table_matches_lumos`(該計劃 status: done)。
  - `Projects/留痕驗過審查_計劃.md:104` 的 [S11] 綁同一支(status: done)。
- 要改的舊行為仍被當作承重條款:
  - `Projects/秘密掃描與套件弱點接進推送前_計劃.md:810` 的 [S42]:「舊 lumos 沒有這支指令時,掛鉤 應 不呼叫它」,綁 `t_prepush_secret_scan_old_lumos`。
  - `Projects/推送只跑受影響測試_計劃.md:77` 的 [S8]:「舊版時掛鉤 應 不帶 `--pushed-ref`」,綁 `t_prepush_feature_branch_old_lumos`。
- S7 只驗「兩篇家筆記、手冊缺口問題單、舊計劃(〈做法〉6)」,這四條都沒列入。
引句:「系統應讓兩篇家筆記、手冊缺口問題單與舊計劃的混用段跟這次結果一致」
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/docs/lumos-toolchain-knowledge/Projects/秘密掃描與套件弱點接進推送前_計劃.md:810-812`
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/docs/lumos-toolchain-knowledge/Projects/留痕驗過審查_計劃.md:104`
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/docs/lumos-toolchain-knowledge/Projects/推送只跑受影響測試_計劃.md:77`

**Finding 5:舊否決比對漏掉兩條同樣被這份計劃推翻的決策,三篇說明筆記沒進〈範圍〉8**
severity: major
blocking: 是。計劃的〈為什麼〉自稱做過「舊否決比對」,但漏看,留下互相矛盾的筆記。
- spec 段落:〈為什麼〉最後一條「舊否決比對」、〈範圍〉8。
- `Systems/secret-scan.md:35` 的 WHY 寫「[不選:比照鄰居無條件叫、只靠離開碼(舊 lumos 每次推送多一行看不懂的用法錯,開了閘也不會有人發現)]」,並綁 `[test:t_prepush_secret_scan_old_lumos]`。
- `Systems/contract-diff.md:20` 的 WHY 寫「[不選:2 也擋;照叫不先找註冊字樣]」。
- 這份計劃做的正是這兩件事:無條件叫、rc2 加參數錯誤開頭也擋。
  - 它的理由(開了閘的專案會無聲不掃)被範圍 5 的擋下取代,但這兩條沒被引用或標 superseded。
  - 這兩篇的 `Systems/secret-scan.md` 與 `Systems/contract-diff.md` 沒列進〈範圍〉8。
  - 同樣漏列的還有 `Systems/bound-tests-gate.md:82` 與 `:86`(`doctor --capped`、掃秘密仍寫「讀檔找旗標字樣才帶」),計劃只寫「改寫推送前彙總與混用那幾段」。
- 附帶的程式碼註解矛盾:`scripts/lumos:105969` 寫「每種擋下的一句話原因只有推送前掛鉤 pp_cl_reason 那一份(掛鉤要能配舊版 lumos 跑,不向這裡要)」,這與範圍 3 相反,〈範圍〉7 只管掛鉤註解。
引句:「舊否決比對(2026-12-20 `lumos rejections`)」
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/docs/lumos-toolchain-knowledge/Systems/secret-scan.md:35`
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/docs/lumos-toolchain-knowledge/Systems/contract-diff.md:20`
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/lumos:105969`

**Finding 6:`skills/lumos-project-notes/commands/06-代碼審與推送.md` 第 60 行的使用手冊會變成說謊,計劃沒列**
severity: minor
blocking: 否。只是手冊字面不符,但這份手冊會被安裝進消費專案。
- spec 段落:〈範圍〉2、〈範圍〉6、〈範圍〉8、〈驗收條款〉S7。
- 手冊那行現在寫「有擋下就在最後叫 `lumos push-summary` 印彙總」,以及「舊版 lumos 沒有這個指令時掛鉤自己印簡版」。
- 計劃後兩句都不成立:不擋也會叫、簡版已刪。
- 同一行列的閘也只有 10 道(漏 `secret-scan`、`contract-diff`)。
引句:「掛鉤在判斷點不論擋不擋都叫 `push-summary`(不擋時帶 `--count 0`)」
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/skills/lumos-project-notes/commands/06-代碼審與推送.md:60`

**Finding 7:「沒跑的閘記 `skip`」的清單不全,消費專案推送被擋時會滿屏「沒留下結果」**
severity: minor
blocking: 否。只影響彙總的準確度,不改擋不擋。
- spec 段落:〈範圍〉1「沒跑的閘也記 `skip`」、〈範圍〉2「`?` 沒留下結果」。
- 計劃只列了圖譜健檢(沒有知識庫)、每支檔有家與筆記形狀(範圍是空的)。
- 但 `anchor-baseline` 只在 `governance/anchor-baseline.json` 存在時才跑,沒有該檔的消費專案這一道既不是 `pass` 也不是 `skip`。
- 另外 `_EMPTY_TREE` 算不出來時,逐 ref 迴圈直接 `continue`,所有逐 ref 的閘都不留結果。
- 被擋時彙總就會出現「? 裁判檔簽名檔沒提交:沒留下結果」這類誤導行。
- 這與「沒留下結果」被當成異常訊號(「表上有但擋下檔沒有任何一筆」)的語意衝突。
引句:「圖譜健檢在沒有知識庫時不跑(一句「沒有知識庫」)」
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/hooks/pre-push:441` `anchor-baseline` 的條件判斷。
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/hooks/pre-push:541` `[[ -z "$_EMPTY_TREE" ]] && continue`。

**Finding 8:`doctor`、推標籤的 `--security-only` 兩處碰到版本對不上時,訊息講錯原因**
severity: minor
blocking: 否。兩處本來就會擋,只是原因說得不對,與計劃「版本對不上要講版本對不上」的目標相反。
- spec 段落:〈範圍〉5「裁判簽名、圖譜健檢今天任何非零都擋,不加這個判法」。
- 掛鉤一律帶 `--capped` 後,舊 lumos 的 `doctor` 會回 2,掛鉤印的是「擋下:知識庫健康檢查發現問題(細節在上面)」。
- 推標籤的 `--security-only` 同樣是任何非零都記成 `pp_cl_reason security_evidence`,也就是「資安護欄的證據不合格」。
- 範圍 5 的九道閘表沒包含這兩處,也沒說這個故意不處理的理由。
- 另外範圍 3 只說「代碼審那一道記擋下時一句那欄寫擋下種類本身」,沒說 `--security-only` 那條路(行 744 的 `pp_cl_reason security_evidence`)要怎麼寫。
引句:「裁判簽名、圖譜健檢今天任何非零都擋,沒有 `skip` 出口。」
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/hooks/pre-push:493`
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/hooks/pre-push:744`

**Finding 9:〈不做〉第 6 條描述的 `push-preview` / `# lumos-hook-cap: push-preview` 在現行程式裡不存在**
severity: minor
blocking: 否。只是一條不做項目指向一個不存在的機制。
- spec 段落:〈不做〉「不改 `push-preview` 探掛鉤能力標記」。
- `git log --all -S'lumos-hook-cap'` 在 `scripts/` 底下零筆,`scripts/lumos`、`scripts/hooks/pre-push`、`skills`、`.github` 都沒有 `push-preview`。
- 它只存在於舊計劃《推送前一次列出全部擋下原因》〈做法〉7 的文字裡,沒有實作。
- 這是現況宣稱與程式不符,也讓〈範圍〉6「被訊號殺掉的清單」之外多了一條讀者找不到的相依。
引句:「不改 `push-preview` 探掛鉤能力標記(`# lumos-hook-cap: push-preview`)」
file: `/Users/enzo/harness/lumos-toolchain-legacycompat/scripts/hooks/pre-push` 全檔 grep `preview`、`hook-cap` 無結果。

**實務隱患逐類**
- 守衛面:有,而且範圍最大。三個檔都是裁判檔,且改動後要重新 `anchor approve`;見 Finding 1~3。
- 併發與部署次序:有。`core.hooksPath` 指到主目錄,所以計劃合併進主線的那一刻,所有其他工作樹(含並行會談正在做的分支)的推送立刻改用新掛鉤。
  - 這些工作樹的 `scripts/lumos` 沒有 `secret-scan`、`contract-diff`、`room-guard` 或新旗標時,每次推送都會被擋,而且搭配 Finding 2 會看不到原因。
  - 計劃〈實務隱患〉只寫「必須跟探針同一個提交上線」,沒寫這個合併當下的影響面,也沒寫通知其他會談。
- 效能:`push-summary` 多啟動一次 python,計劃有寫;但每道閘改成先寫檔再整段印出,長時間閘的進度訊息延後,且被 Ctrl-C 時暫存檔裡的內容隨 `EXIT` 陷阱一起清掉,使用者拿不到輸出。計劃只寫了先後順序可能變,沒寫中斷會掉輸出。
- 金流、對外送出、不可逆:計劃寫「已排除」,我同意。治理帳只多一個 `skipped` 欄;改動可以 revert。
- 個資:無,計劃的帳上只多閘名清單。

最嚴重 severity 是 major,blocking 共 5 條(Finding 1、2、3、4、5)。
