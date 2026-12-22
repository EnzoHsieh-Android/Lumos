severity: major

整體判斷:握手本身沒有把「擋下」變成「放行」的路徑,握手不過一律 `exit 1`,128 以上照中斷停。兩條 blocking 都在上線之外:回退順序走不通,和測試清單漏了一批會在 CI 才紅的測試。

## 已讀,無 finding 的節
〈為什麼〉、〈用詞〉、〈範圍〉3(除 F3)、〈範圍〉4、〈範圍〉5(握手判法本身)、〈範圍〉6、〈範圍〉7、〈不做〉、〈依據來源〉、〈合約候選〉都已讀。

交叉引用逐一核對過。〈範圍〉8 與〈為什麼〉點名的三篇 Projects 計劃(推送前一次列出全部擋下原因、秘密掃描與套件弱點接進推送前、留痕驗過審查)都在。「推送只跑受影響測試」計劃與手冊缺口問題單也在。問題單第 10 點(`Issues/多模組實跑看到的手冊缺口與推送輸出.md`)現況是「仍開著」。〈範圍〉9 點名的 15 支測試名全部存在。

## 逐條 finding

### F1 回退順序走不通:退回的那一次推送,會先被新掛鉤的握手擋住
severity: major
blocking: 是(照〈回退〉寫的順序做,退回本身推不出去,只剩 `--no-verify`)

spec 段落:〈回退〉第三條、〈回退〉第二條。

引句:「順序:先合退回的提交進主線、再更新主目錄的 checkout、再通知其他會談合主線。」

情境與走到哪一段會壞:
1. 要回退時,主目錄通常已更新到新掛鉤。本機 `core.hooksPath` 是主目錄絕對路徑,每個工作樹共用那份掛鉤。
2. 退回分支在某個工作樹裡做,`scripts/lumos` 被 revert 成沒有 `hook-api` 的版本。
3. 推這個退回分支時,共用的新掛鉤先握手。退回後的 lumos 對 `hook-api` 回 2,掛鉤印「版本對不上」並 `exit 1`。
4. 〈回退〉第二條只講「中間狀態會被擋」,卻把「先合進主線」放在「更新主目錄」之前。但退回的合併要走 PR,PR 要先推分支,推分支就是上一步被擋的那次推送。
5. 能走通的只有兩條:先在主目錄本機把掛鉤還原到舊版,再從別處推;或 `--no-verify`(要先問人)。spec 沒寫第一條。

file: `scripts/hooks/pre-push:217` `GRAPHCTL="$REPO_ROOT/scripts/lumos"`,每個工作樹用自己分支上的 lumos。
file: `scripts/lumos:108474` 實跑 `python3.14 scripts/lumos hook-api` 現況回 2,印「擋下:沒有「hook-api」這個指令。」。
file: 實查 `git config core.hooksPath` 在 legacycompat 工作樹回 `/Users/enzo/harness/lumos-toolchain/scripts/hooks`。

### F2 測試清單漏了一批用另一種假 lumos 的測試,spec 的發現手段也抓不到它們
severity: major
blocking: 是(實作完會有一批測試在 CI 才紅;這件事在 2026-12 已發生過三次)

spec 段落:〈範圍〉9「改」清單、〈範圍〉9 最後一條。

引句:「實作前先跑一次 `-k prepush`、`-k push_summary`、`-k contract_diff`、`-k secret_scan` 子集」

情境與走到哪一段會壞:
- 〈範圍〉9 只列了 `_PPC_FAKE`。另有 `_dr_hook_fakes`(`scripts/test_lumos.py:97695`)是另一份假 lumos,只認 `python-path`、`drift`、`impact`、`pitfalls`,其餘子指令一律安靜回 0。
- 握手叫 `hook-api` 會拿到「回 0、標準輸出空」。〈範圍〉5 規定格式不對就整次擋下,所以用它的測試全部在握手就 `exit 1`,後面的斷言不成立。
- 用它的測試名,四個子集都選不中:`t_reread_block_hook_and_ci_wiring`(③要求 rc==0 且跑到 SUITE,必紅)、`t_note_audit_reread_check_wired`、`t_drift_check_default_gate_blocks`、`t_doctor_drift_ci_template_start_fallback`。
- 我用 `--list -k` 把四個關鍵字各列一次,這四支都不在選出的 296 支裡。
- 另外 `t_secev_r1_hook_tags_same_commit_once` 最後一段「舊版 lumos 略過 tag 判定 → 印一行提醒」(`安全證據那一道沒判`)直接依賴被拆掉的 `--security-only` 探針與 tag 路徑的提醒。名字也不在子集,清單也沒列。
- 〈範圍〉9 的「多出來補進實作紀錄」只對子集內成立,這批會漏到 CI。

file: `scripts/test_lumos.py:97709` `_dr_hook_fakes` 假 lumos 只處理 `python-path`,其餘 `sys.exit(0)`。
file: `scripts/test_lumos.py:107721` `t_reread_block_hook_and_ci_wiring` 用 `_dr_hook_fakes` 與 `_dr_hook_run`,③斷言 rc==0。
file: `scripts/test_lumos.py:135922` `t_secev_r1_hook_tags_same_commit_once` 含舊版略過的提醒斷言。

### F3 〈範圍〉2 與〈範圍〉3 互相衝突:舊掛鉤寫的代碼審三欄行,句子不會「照印」
severity: minor
blocking: 否(只是彙總那一句退成通用句,擋不擋不變)

spec 段落:〈範圍〉2、〈範圍〉3、預期值表 S1「三欄」列。

引句:「三欄的行(舊掛鉤寫的,見〈為什麼〉反方向那一點)當成 `block` 照收、句子照印。」

引句:「一句若是 `_CL_KIND_SAY` 表上的種類就換成表上的句子」

情境與走到哪一段會壞:
- 舊掛鉤配新 lumos 時,舊掛鉤把 `pp_cl_reason` 翻好的中文句寫在第三欄,例如 `code-loop<tab>refs/heads/x<tab>受波及合約的測試沒過…`。
- 新 lumos 把它當 `block` 收進來,但閘名是 `code-loop`,「表上沒有的種類」一律換成「代碼審判定擋下(細節在上面)」。舊掛鉤原本講清楚的那一句被洗掉。
- 預期值表只拿 `secret-scan` 當三欄例子,沒覆蓋最常見的 `code-loop`,所以兩節矛盾不會被測出來。

### F4 只推刪除遠端分支又被擋時,彙總會把 9 道逐 ref 的閘全標「沒留下結果」
severity: minor
blocking: 否

spec 段落:〈範圍〉1 第四條、〈範圍〉2 有擋下時、預期值表 S1「只推刪除遠端分支,裁判簽名那道擋下」。

引句:「逐 ref 的閘遇到刪除遠端分支的推送行照舊跳過、不記(那不是一次檢查)」

情境與走到哪一段會壞:
- 全部推送行都是刪除時,逐 ref 迴圈第一行就 `continue`,九道逐 ref 的閘都不記。
- 同時 `anchor` 擋下,所以會叫 `push-summary`,「其他閘」一段就會對九道逐 ref 的閘各印一行「? <中文名>:沒留下結果」。
- 這個標記在〈範圍〉2 的定義是「記錄漏了」。這裡其實是「這次沒適用」,會被當成記帳壞掉。
- 預期值表那一列只驗了有「裁判檔沒簽名」那句提示,沒驗其他閘的樣子。

file: `scripts/hooks/pre-push:538` 刪除 ref 在迴圈開頭 `[[ "$_lsha" == "$_ZERO" ]] && continue`。

### F5 〈範圍〉1 寫「逐 ref 的八道」,程式裡逐 ref 的閘是九道
severity: minor
blocking: 否

spec 段落:〈範圍〉1 第四條,對照〈用詞〉的 12 道。

引句:「空樹編號算不出來(`_EMPTY_TREE` 是空的)時逐 ref 的八道各記一筆」

情境與走到哪一段會壞:
- 〈用詞〉的 12 道扣掉迴圈外的三道(`anchor`、`anchor-baseline`、`doctor`),逐 ref 的是九道:`home`、`note-shape`、`spec-gate`、`code-loop`、`drift`、`room-guard`、`secret-scan`、`contract-diff`、`reread`。
- 照「八道」實作會漏掉一道。該情形下彙總會出現一道「沒留下結果」,和〈範圍〉1 要消除的靜默同形。
- 預期值表沒有「空樹算不出」的案例,測不到。

file: `scripts/hooks/pre-push:542` `[[ -z "$_EMPTY_TREE" ]] && continue`,在 `home`、`note-shape` 之前。

### F6 舊掛鉤配新 lumos 的方向,靠的是「lumos 原始碼字樣還在」,這份 spec 拆完後沒有任何東西守它
severity: minor
blocking: 否

spec 段落:〈為什麼〉反方向那一點、〈不做〉「不讓舊掛鉤也握手」。

引句:「舊掛鉤已經裝在主目錄,改不到;新 lumos 照舊認它的旗標與三欄擋下檔。」

情境與走到哪一段會壞:
- 舊掛鉤是用 `grep` 讀 lumos 原始碼的字樣來決定帶不帶旗標、叫不叫指令:`add_parser("secret-scan"`、`add_parser("contract-diff"`、`dest="sg_push_remote"`、`dest="cl_push_old"`、`dest="pf_pushed_ref"`、`"--keep-going"`、`"--security-only"`、`"--capped"`。
- 主目錄常落後(〈為什麼〉自己承認),所以這條路會常發生。
- 之後只要有人把 `add_parser("secret-scan"` 這種註冊改成迴圈或換 dest 名,舊掛鉤就判成「沒有」,整道秘密掃描或介面契約差異閘不叫,只在被推的設定檔有該鍵時印一句提醒。這是擋下變放行。
- 目前守這些字樣的是會被刪掉的探針測試。拆完後沒有任何測試核對真 lumos 仍含這些字樣。「只增不刪」只是口頭慣例。

file: `scripts/hooks/pre-push:815` `grep -q -- 'add_parser("secret-scan"' "$GRAPHCTL"`;`scripts/lumos:109709` 現況字樣存在。

### F7 握手版本號漏加是唯一剩下的「擋下變放行」路徑,spec 承認了卻沒有機械守衛,也沒有回頭條件
severity: minor
blocking: 否

spec 段落:〈實務隱患〉第三條、〈範圍〉5 最後兩條。

引句:「漏了兩邊都沒加,只能靠代碼審看(寫進 [[Systems/bound-tests-gate]])。」

情境與走到哪一段會壞:
- 日後某個提交讓掛鉤對 `drift check` 多帶一個新旗標,卻忘了把 `hook-api` 與 `_PP_HOOK_API_MIN` 加一。
- 某工作樹的 lumos 仍是第 1 版,握手通過(1 ≥ 1)。`drift check` 對新旗標回 argparse 的 2。
- 〈範圍〉5 規定「其他非零 → 這次沒檢查、放行」,於是 `drift`、`room-guard`、`secret-scan`、`contract-diff`、`reread` 五道靜默變成「這次沒檢查」,不擋。
- `t_prepush_hook_api_mismatch_blocks` 只比兩個數字相等,看不出旗標清單變了。
- 專案規則要求承認會過期的風險要附 `REVISIT:` 回頭條件,這句只寫「靠代碼審看」。

### F8 S3 的句子測試改成「對 `_CL_KIND_SAY` 斷言」,等於拿被測表比它自己
severity: minor
blocking: 否

spec 段落:〈範圍〉9「刪」第二條、S3。

引句:「句子改由 `t_push_summary_cl_kind_sentence` 對 `_CL_KIND_SAY` 斷言」

情境與走到哪一段會壞:
- 被刪的 `t_prepush_cl_reason_sentences_match_plan` 是唯一把句子拿去跟獨立來源(舊計劃那行)比的測試。
- 新測試如果讀 `_CL_KIND_SAY` 當預期值,有人改了某句,表和預期同步變,測試照綠。
- 預期值表 S3 已經有字面句子,沒有理由繞回表本身。

file: `scripts/test_lumos.py` 的 `t_prepush_cl_reason_sentences_match_plan` 現況會讀計劃裡「對照表四句的正本」那一行比對。

### F9 〈範圍〉8 的改綁清單漏了兩篇還在進行中的計劃,它們的文字指著即將被刪的測試
severity: minor
blocking: 否

spec 段落:〈範圍〉8 第三條、S7。

引句:「已完成計劃綁到要刪或改語意的測試,改綁新測試並在條款旁註一句」

情境與走到哪一段會壞:
- 〈範圍〉8 只處理「已完成計劃」的 `[test:]` 條款。
- 但 `Projects/安全主張驗收閘_計劃.md`(`status: doing`)有 2 處、`Projects/代碼審通過前自動跑選擇點_計劃.md`(`status: doing`)有 1 處,以散文指示實作者「先改計劃那一行與 `_PPC_KIND_SENTENCES`,否則這支(`t_prepush_cl_reason_sentences_match_plan`)必紅」或「照 `t_prepush_cl_reason_table_matches_lumos` 補」。
- 這兩支測試被刪後,上述指示變成指向不存在的守衛。下一個照做的人會去改一張已經沒有人讀的表。
- S7 的驗收只跑 lumos lint 與三份計劃的 spec-trace,抓不到這種散文引用。

file: `docs/lumos-toolchain-knowledge/Projects/安全主張驗收閘_計劃.md:599` 與 `:955`。
file: `docs/lumos-toolchain-knowledge/Projects/代碼審通過前自動跑選擇點_計劃.md:48`。

## 固定席節點判定
- `Systems/bound-tests-gate` 的 ★INVARIANT★(`code-loop check` 對合約綁的測試逐支真跑,任一紅、懸空或證不出跑過就 `blocked=True rc1`):不影響。這份 spec 不動 `code-loop check` 的判定與離開碼,只動掛鉤怎麼記、怎麼印。掛鉤一律帶 `--keep-going` 之後,rc1 仍然擋。
- `Systems/bound-tests-gate` 第 192 行 WHY(句子只在掛鉤、不選「lumos 也存一份」):〈為什麼〉的舊否決比對已處理,spec 的做法是改寫該 WHY。
- `Systems/secret-scan`、`Systems/contract-diff` 兩條 WHY(先讀原始碼字樣再叫):spec 標作廢。離開碼 1 擋、128 以上停、其他非零沒檢查的對映保留,行為合約不變。
- `Systems/pitfalls-code-loop`:沒有被這份 spec 破壞的合約。

## 實務隱患逐類
- **擋下變放行的路徑,同類一次掃完:**
  1. 握手本身:任何非預期(回 2、格式錯、數字太小、`2>/dev/null` 後空輸出)都 `exit 1`。回 128 以上停。不會放行。
  2. 握手過後各閘「其他非零 → 沒檢查、放行」:設計內。唯一的缺口是 F7 版本號漏加。
  3. 舊掛鉤配新 lumos 的字樣探針:F6。
  4. 沒有 `scripts/lumos` 時 `exit 0` 放行:既有行為,這份沒動。
  5. `LUMOS_SKIP_*` 讓 lumos 自己回 0:掛鉤會記 `pass`。〈用詞〉故意寫「沒擋」不寫「通過」,算處理過。
  6. `push-summary` 回非零:〈範圍〉6 規定擋不擋照純量,不放行。
- **回退與部分上線:** F1(回退推不出去)。其餘,「新掛鉤配舊 lumos」會被擋並有說明,「舊掛鉤配新 lumos」靠 F6 提到的守衛。
- **舊帳與舊格式讀不讀得回來:** 擋下檔是每次推送的暫存檔,不跨版本。同一次推送裡,新掛鉤配舊 lumos 被握手擋掉,舊掛鉤配新 lumos 走三欄分支,所以 4 欄行不會被舊 `push-summary` 讀到。治理帳 `prepush-summary` 多的 `skipped` 欄是附加的,沒有其他讀者(只有 `scripts/lumos:87035` 寫、`scripts/lumos:22292` 登記),退回後沒有東西會讀錯。
- **併發:** 主目錄更新後,其他工作樹停在舊主線的分支每次推送都被擋(spec 已寫)。目前有十多個工作樹,所以「合併後通知其他會談」是承重步驟。握手失敗訊息建議的 `--no-verify` 照全域規定要先問人,無人值守會停在這。
- **資源:** 每次推送多兩次啟動 lumos(各約 1.2 秒),相對全套測試可接受,無問題。
- **守衛面:** 有。要簽名,也受 F2 影響,簽名前要先把測試清單補齊。
- **金流、對外送出、不可逆:** 無。不碰付款,不送出外部內容,只改印出與帳上附加欄位。不可逆這項只受 F1 影響。

最嚴重 severity 是 major;blocking 共 2 條(F1、F2)。
