---
type: project
status: doing
created: 2026-12-20
updated: 2026-12-20
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/bound-tests-gate
  - Systems/pitfalls-code-loop
---
# 拆掉推送掛鉤配舊版lumos的相容_計劃

白話:推送前掛鉤(`scripts/hooks/pre-push`)為了配「這台機器的 lumos 比掛鉤舊」的情形,自己存了一份代碼審擋下原因的句子表、一份簡版彙總,還在叫 lumos 之前先讀 lumos 原始碼找旗標字樣、找不到就不帶。使用者裁不再配舊版、一起拆掉。拆完之後:句子與彙總只有 lumos 那一份;彙總改成列出全套測試之前的每一道閘(擋了、沒擋、這次沒檢查),不只列擋下的;掛鉤一律帶新旗標;推送一開始先問一次 lumos「你支援的掛鉤介面是第幾版」,不夠新就整次推送擋下、講「這個工作樹的 lumos 跟掛鉤版本對不上」,不靜悄悄放行、也不降級跑。測試執行器的三個探針(`--shard`、`--suite`、`--graph`)照留。

用詞:
- **便宜的閘**:全套測試之前那 12 道閘。短名是掛鉤記擋下時用的名字,中文名是彙總顯示的名字:`anchor` 裁判簽名、`anchor-baseline` 簽名檔沒提交、`doctor` 圖譜健檢、`home` 每支檔有家、`note-shape` 筆記形狀、`spec-gate` 規格閘、`code-loop` 代碼審判定、`drift` 存量漂移、`room-guard` Room 守衛、`secret-scan` 秘密掃描、`contract-diff` 介面契約差異、`reread` 回頭重讀。
- **裁判檔**:測試程式與掛鉤這些要簽名的檔(`anchor` 那道驗它們的簽名)。
- **判斷點**:掛鉤跑完 12 道閘、進全套測試之前,統一決定擋不擋的那一段。
- **兩個純量**:掛鉤記在記憶體裡的 `_PP_BLOCKED`(有沒有擋下)與 `_PP_NBLK`(幾筆擋下);擋不擋只看它們。
- **掛鉤介面版本**:一個整數,lumos 用新子指令 `lumos hook-api` 印出(一行 `LUMOS-HOOK-API: <整數>`);掛鉤寫死它需要的最低版本。掛鉤要求 lumos 多認得一個旗標、多一支子指令、或擋下檔格式變了,就把這個數加一。
- **沒擋**:那一道跑完回 0。包括專案沒開這道閘、工具自己安靜回 0 的情形(秘密掃描、介面契約差異、Room 守衛沒開時都回 0,掛鉤分不出來),所以彙總寫「沒擋」不寫「通過」。
- **擋下檔**:這次推送暫存資料夾裡的 `blocks`,掛鉤每記一筆寫一行,`lumos push-summary` 讀它印彙總。
- **擋下種類**:`lumos code-loop check --keep-going` 最後一行 `LUMOS-BLOCKS:` 列的種類(`bound_tests`、`dispositions`、`lint_new`、`review`、`security_evidence`、`android_e2e`;擋下 dict 缺種類時 lumos 補成 `?`)。
- **探針**:掛鉤在呼叫對方之前讀對方的原始碼找某個字樣,找不到就換做法;不執行對方。

## 為什麼

- 2026-12-19 做「測試沒跑或跑壞時輸出講原因」時,推送彙總想列全部道,卡在掛鉤要自備一份簡版彙總與句子表、兩邊要同步(那份計劃〈不做〉第 72、73 行);使用者回「不用顧到舊版」「一起拆掉」,拆相容另開這一份。
- 句子表的兩份同步靠一支漂移守衛測試(`t_prepush_cl_reason_table_matches_lumos`)維持;探針有八處,每加一個新旗標就多一處,掛鉤與 lumos 的版本差異到處散落。
- 混用今天確實會發生:本 repo 的 `core.hooksPath` 指到主目錄的 `scripts/hooks`,每個工作樹共用同一份掛鉤,但 `GRAPHCTL` 是各工作樹自己的 `scripts/lumos`;推一條停在舊主線的分支,就是新掛鉤配舊 lumos(2026-12-20 用 `git config core.hooksPath` 實查)。所以拆探針不能把混用變成放行。
- 反方向也常見:主目錄的 checkout 常落後主線(2026-12-20 主目錄停在比遠端主線舊的提交),共用的掛鉤就是舊的,工作樹裡的 lumos 卻是新的——舊掛鉤配新 lumos。所以新 lumos 要繼續認舊掛鉤帶的旗標與三欄擋下檔(lumos 只增旗標不刪,本來就認)。

- 舊否決比對(2026-12-20 `lumos rejections`):[[Systems/bound-tests-gate]] 否決過「`scripts/lumos` 也存一份句子表」——當時的決定是句子只在掛鉤,前提是掛鉤要配舊版 lumos;使用者裁不配舊版後前提不在,而且這份是把句子搬走、掛鉤不留,不是兩邊各存。[[Projects/穩定性錄製補叫醒時脈與防截斷_計劃]] 否決過「看錯誤訊息字樣判是不是不認得欄位」,理由是外部工具各版措辭不同;第一輪設計審四席指出同一件事(措辭會變、合併輸出會誤觸、只認五種錯誤裡的兩種),所以改成〈範圍〉5 的介面版本握手,不比錯誤字樣。[[Systems/secret-scan]] 的 WHY 否決過「無條件叫、只靠離開碼」(舊 lumos 每次多一行看不懂的用法錯、開了閘也沒人發現),[[Systems/contract-diff]] 的 WHY 否決過「照叫不先找註冊字樣」:兩條的前提都是要配舊 lumos;握手之後舊 lumos 整次擋下、講清楚原因,前提不在,兩條標作廢(〈範圍〉8)。
PRIOR-ART:pre-commit 框架每個掛鉤印一行結論(Passed/Failed/Skipped),全部跑完才回總結果(https://sources.debian.org/src/pre-commit/4.5.1-1/pre_commit/commands/run.py)。本 repo 推送前已照它一次列出全部擋下([[Projects/推送前一次列出全部擋下原因_計劃]]),這份把「沒擋」「沒檢查」也收進同一張表。
PRIOR-ART:版本對不上時直接失敗、講要升級,而不是降級跑:pre-commit 設定檔的 `minimum_pre_commit_version` 不夠就直接報錯要人升級,不嘗試用舊版跑(https://pre-commit.com/#pre-commit-configyaml---top-level);Git 自己的掛鉤沒有版本協商,掛鉤與工具同一份安裝。lefthook 的 `min_version` 與 just 的 `set required-version` 同一個形狀:設定或腳本寫最低版本,執行檔不夠新就停下、講要升級(https://lefthook.dev/configuration/min_version ;https://just.systems/man/en/requiring-a-minimum-just-version.html)。本 repo 採「推送一開始握手一次、不夠新就擋」,不採探針降級,也不逐道比錯誤字樣。
RETIRE-IF:掛鉤與 lumos 改成同一個執行檔(掛鉤只剩一行 `exec lumos pre-push "$@"`)時,介面版本握手與擋下檔格式可以一起撤掉;或上線 8 週內治理帳的 `prepush-summary` 事件 `skipped` 欄全部是空的(擋下時從沒有閘這次沒檢查),「其他閘」那一段撤回只列擋下。

## 需求原話

- 2026-12-19 使用者對推送彙總那件回:「不用顧到舊版」;對「舊版相容那套要不要一起拆」回:「一起拆掉」;對「拆相容要不要跟這份分開」選「拆成兩份 (Recommended)」;對「測試執行器探針」選「留著 (Recommended)」。
- 2026-12-19 使用者對四堆遺留問題單回:「照這個順序」;這份排在第二堆之後。

## 範圍

1. **掛鉤每道閘都記結果,擋下檔改四欄**:擋下檔每行改成 `狀態<tab>閘名<tab>ref<tab>一句`,狀態只有三種,用治理帳既有的詞:`blocked`(擋)、`passed`(沒擋)、`skipped`(這次沒檢查)。
   - 既有 `pp_record_block` 照舊先設 `_PP_BLOCKED`、`_PP_NBLK` 兩個純量、再追加一行(狀態寫 `blocked`);擋不擋照舊只看這兩個純量,寫檔失敗不影響。
   - 新增 `pp_record_gate <閘名> <ref> <狀態> <一句>`(前兩個參數跟 `pp_record_block` 同順序),只寫檔、不動兩個純量,只收 `passed`、`skipped`(其他值不寫)。
   - 每道閘跑完都記一筆:回 0 記 `passed`;今天「其他非零 → 放行」的出口記 `skipped`,一句寫 `離開碼 N`。今天有印「這次沒檢查」「沒能跑完」的五道(存量漂移、Room 守衛、秘密掃描、介面契約差異、回頭重讀)照舊印;今天靜默放行的四道(每支檔有家、筆記形狀、規格閘、代碼審判定的分支路徑)補印一行「<中文名>這次沒檢查(離開碼 N),放行。」。裁判簽名、圖譜健檢今天任何非零都擋,沒有 `skipped` 出口。
   - 沒跑的閘也記 `skipped`,一句寫為什麼沒跑:
     - 圖譜健檢與規格閘在沒有知識庫時不跑(一句「沒有知識庫」;「有沒有知識庫」的判法跟 lumos 找知識庫(`_vault_in`)同一套:`docs/*-knowledge`、`docs/knowledge`、根目錄本身是知識庫(有 `MOC/` 加 `Systems/` 或 `Verification/`);掛鉤自己寫一份、不為了共用多開一次 python,分岔由實跑掛鉤的測試抓;規格閘今天沒有知識庫會回 2,改成跟圖譜健檢同一個判法、先判再叫,不叫就不會印成工具錯誤)。
     - 每支檔有家與筆記形狀在範圍算不出來時不跑(一句「範圍是空的」)。
     - 簽名檔沒提交那道在沒有簽名檔時不判(一句「沒有簽名檔」;有簽名檔而且沒改記 `passed`)。
     - 逐 ref 的閘是九道(每支檔有家、筆記形狀、規格閘、代碼審判定、存量漂移、Room 守衛、秘密掃描、介面契約差異、回頭重讀;12 道扣掉迴圈外的裁判簽名、簽名檔沒提交、圖譜健檢)。空樹編號算不出來(`_EMPTY_TREE` 是空的)時,這個 ref 的九道各記一筆(一句「算不出空樹」)。
     - 刪除遠端分支的推送行照舊跳過、不記(那不是一次檢查);整次推送沒有任何非刪除的推送行(只推刪除、或手動跑掛鉤沒有標準輸入)時,九道各記一筆,ref 寫 `-`、一句「沒有要檢查的推送行」——不然彙總會把九道標成「沒留下結果」。
   - 逐 ref 跑的閘每個 ref 各記一筆。
   - 欄內的 tab、換行照 `pp_record_block` 既有寫法換成空白,空 ref 寫 `-`;`pp_record_gate` 的寫檔照 `pp_record_block` 包成一組重導向,暫存資料夾消失時不印開檔雜訊。
   - 第四欄「一句」的意思寫進掛鉤註解:寫死的一句人話;唯一例外是閘名 `code-loop` 的 `blocked` 行寫擋下種類(〈範圍〉3),由 lumos 翻成句子。
2. **彙總由 lumos 組、列每一道閘**:`lumos push-summary` 讀四欄格式;三欄的行(舊掛鉤寫的,見〈為什麼〉反方向那一點)當成 `blocked` 照收、第三欄的句子原樣印(舊掛鉤寫的已經是翻好的句子,代碼審那道也一樣,不查種類表)。擋下檔裡一行四欄都沒有(全是舊掛鉤寫的)時不印「其他閘」一段——舊掛鉤不記沒擋的閘,印出來全是假的「沒留下結果」。閘的顯示名與順序只放在 lumos 一張表 `_PUSH_GATES`(短名 → 中文名,上面 12 道)。掛鉤裡還有兩處印閘的中文名:「中斷就停」清單、各道「<中文名>這次沒檢查」那句;這兩處的中文名改成跟表上一字不差(今天中斷清單寫「裁判簽名檢查(anchor verify)」這類長名,改成表上的短中文名)。守衛測試雙向核對:掛鉤 `pp_record_block`、`pp_record_gate` 用到的閘名集合跟表的鍵一樣;中斷清單裡短名在表上的那幾筆,中文名跟表一樣;每句「這次沒檢查」開頭的中文名在表上。漂了就紅。
   - **有擋下時**(掛鉤帶 `--count` 大於 0):照今天印「這次推送共有 N 筆擋下(M 道閘)」與逐筆一行;N、M、「有幾筆沒寫進暫存檔」與治理帳的閘名清單、筆數都只算狀態是 `blocked` 的行(今天的算法是 `--count` 與檔案行數取大、行數差當遺失筆數,四欄檔多了 `passed`、`skipped` 的行之後要改成只數 `blocked`);下面接「其他閘」一段,每道一行:沒擋寫「✓ <中文名>:沒擋」、這次沒檢查寫「– <中文名>:這次沒檢查(<一句>)」、表上有但擋下檔沒有任何一筆的寫「? <中文名>:沒留下結果」。同一道閘在多個 ref 上結果不同時取最重的(擋 > 沒檢查 > 沒擋)。版控的治理帳 `prepush-summary` 照舊只在有擋下時記(沒擋下時只進本機帳,見下一點),`extra` 多 `skipped`(這次沒檢查的閘名清單)。
   - **沒有擋下時**:只印一行「全套測試之前 K 道閘沒有擋下(沒擋 X、這次沒檢查 Y:<中文名、…>)」,Y 是 0 時括號裡只寫沒擋幾道;有「沒留下結果」的另接「、沒留下結果 Z:<中文名>」。不寫版控的治理帳,只在本機帳記一筆各道閘的結果。(原裁定是兩本都不記;2026-12-25 [[Projects/開新專案一次帶齊檢查_計劃]] 改,AI 代裁、待主人複核:專案總表要靠這一筆才看得到檢查自己當掉;要退回就拿掉那一筆與總表讀它的那一段。)
   - 掛鉤在判斷點:有擋下一律叫 `push-summary`(推送行全是刪除也叫,今天就是這樣);沒有擋下時,非刪除的推送行數大於 0 才叫(帶 `--count 0`)。裁判檔沒簽名那句提示照舊,判法改成只看狀態是 `blocked` 的行裡有沒有 `anchor`(`passed` 的 `anchor` 不算)。
   - 擋下檔裡出現表上沒有的閘名:照收、排在表上的閘之後、用短名顯示(新加一道閘忘了登記也看得到)。
3. **代碼審擋下原因的句子搬進 lumos**:拿掉掛鉤的 `pp_cl_reason`;代碼審那一道記擋下時,一句那欄寫擋下種類本身(例:`bound_tests`),`LUMOS-BLOCKS:` 行沒有或解析不出種類時寫空字串;推標籤那條路的安全證據擋下寫 `security_evidence`。`push-summary` 對閘名是 `code-loop` 的四欄擋下行,一句若是 `_CL_KIND_SAY` 表上的種類就換成表上的句子,空字串、`?` 或表上沒有的種類換成「代碼審判定擋下(細節在上面)」。`_CL_KIND_SAY` 放在 lumos 產生 `reason_kind` 那一帶,句子沿用掛鉤今天那六句。漂移守衛 `t_prepush_cl_reason_table_matches_lumos` 刪掉,改成同一支檔內的守衛 `t_cl_kind_say_covers_reason_kinds`:lumos 產生的每個 `reason_kind` 字面值都在 `_CL_KIND_SAY` 裡、表上每個種類都有程式會產生(補位用的 `?` 不算種類)。`scripts/lumos` 裡「句子只有掛鉤 `pp_cl_reason` 那一份」那段說明改寫成「句子只在 `_CL_KIND_SAY`」。
4. **拆掉探 lumos 的八處探針,一律帶新旗標**:`doctor --capped`、`code-loop check --keep-going`、`pitfalls --pushed-ref`、`spec-gate --push-check` 的 `--push-remote`/`--pushed-ref`、`code-loop check --push-old`、推標籤時的 `code-loop check --security-only`、`secret-scan`、`contract-diff`。
   - 對應的旗標變數(`_CL_KG`、`_PF_PR`、`_SG_PR`、`_CL_PO`)與「沒有就不帶」的分支一起拿掉;代碼審那一道不帶 `--keep-going` 的舊路(rc1 只記一筆)拿掉。
   - 秘密掃描、介面契約差異閘「lumos 沒有這支指令時讀設定檔提醒一句」的 `elif` 分支拿掉;推標籤「lumos 太舊沒有 --security-only」那句提醒拿掉。
   - 測試執行器的三個探針(`--shard`、`--suite`、`--graph`)不動。
5. **推送一開始握手一次,lumos 不夠新就整次擋下**:新增子指令 `lumos hook-api`,不讀設定、不碰 git,只印一行 `LUMOS-HOOK-API: <整數>`、回 0;這次上線的值是 1。掛鉤在找到 Python 3.14 之後、第一道閘(裁判簽名)之前叫它一次:
   - 標準輸出先去掉 `\r`(跟掛鉤讀 `python-path` 同一個寫法 `tr -d '\r'`;Windows 的 Python 印出的是 `\r\n`),只看第一行。
   - 回 0 而且第一行是 `LUMOS-HOOK-API: <整數>`、整數 ≥ 掛鉤寫死的最低版本(`_PP_HOOK_API_MIN=1`)→ 往下跑。
   - 128 以上 → 照 `pp_stop_if_signaled` 停(加進「中斷就停」清單)。
   - 版本對不上(回 2——舊 lumos 對不認得的子指令就是回 2;或回 0 但第一行不是那個格式;或數字比最低版本小)→ 掛鉤自己印兩行就 `exit 1`,不跑任何閘、不叫 `push-summary`、不記治理帳(舊 lumos 的帳寫法不可信):第一行「擋下:這個工作樹的 lumos 跟推送掛鉤版本對不上(掛鉤要掛鉤介面第 1 版以上;lumos hook-api 離開碼 <rc>,輸出:<第一行,截 120 字、去控制字元;空的寫「沒有輸出」>)。」;第二行「工具鏈本 repo 的工作樹:scripts/lumos 是分支上的那一份,先把這個分支合上最新主線再推;消費專案:跑 lumos update 讓 scripts/lumos 跟掛鉤一起更新。確定要先推,用 git push --no-verify(要先問人,本機不留痕、CI 會標紅)。」。
   - 其他非零(1 到 127、不是 2:lumos 自己跑壞,例如分支上的 scripts/lumos 有語法錯)→ 一樣 `exit 1`、不跑任何閘,但講成「擋下:lumos 跑不起來(lumos hook-api 離開碼 <rc>);先單獨跑 python3 scripts/lumos hook-api 看錯誤。」——不說成版本對不上,免得人去合主線或跳過檢查。
   - 標準錯誤丟掉(`2>/dev/null`),判法只看回傳碼與標準輸出第一行,不比錯誤字樣;舊 lumos 的「沒有這個指令」印在標準錯誤,所以那種情形輸出欄寫「沒有輸出」、靠離開碼 2 判。
   - 只推刪除遠端分支也照樣先握手(握手在讀推送行之前);停在舊主線的工作樹要刪遠端分支,改用代管平台的介面刪,或先合主線。
   - 版本號漏加的守衛 `t_prepush_hook_api_flags_pinned`:測試從掛鉤原文抽出叫 lumos 的每個子指令與旗標,排序後算指紋,跟測試裡釘的「(介面版本, 指紋)」比;掛鉤多帶或少帶一個旗標、介面版本卻沒加一,就紅(要同一個提交改版本號與釘的指紋)。不加它的最小解為什麼不夠:只比兩個版本數字相等,抓不到「兩邊都忘了加」,而那正是會讓擋下變放行的唯一剩下路徑。
   - 握手過了之後,各閘「其他非零 → 這次沒檢查、放行」的既有判法不改(那時參數一定認得,非零就是工具錯誤或逾時)。
   - 舊掛鉤不叫 `hook-api`,新 lumos 照舊認它帶的旗標:這個方向不握手,由〈範圍〉2 的三欄相容收。
6. **拿掉簡版彙總**:刪掉 `pp_plain_summary`;`push-summary` 回非零時掛鉤印一行:有擋下印「推送彙總沒印出來(lumos push-summary 回 <rc>);擋下原因看上面各段」、照舊 exit 1;沒擋下印「推送彙總沒印出來(lumos push-summary 回 <rc>);沒有閘擋下,照常往下跑」、照舊往下跑全套。被訊號殺掉(128 以上)照 `pp_stop_if_signaled` 停——這不是彙總決定擋不擋,是跟掛鉤裡每一支會影響往下走的呼叫同一條中斷規則:今天 `push-summary` 列在「中斷不停」(理由是它之後一律 exit 1),改成不擋時也會往下跑全套之後,要移到「中斷就停」清單,`t_prepush_interrupt_stops_every_gate` 照清單驗。
7. **註解與訊息不再講舊版**:掛鉤裡講「舊版 lumos」「舊版工具不認得」的註解與印給人的句子改寫成實際原因(工具錯誤、逾時、版本對不上);推送範圍起點失敗那句提示改講「推送範圍的起點沒算出來」不提更新 lumos。`push-range` 失敗退回舊範圍的判法不改(握手過了之後它失敗只會是工具錯誤或逾時)。`push-summary` 說明字串、`--keep-going` 說明裡「掛鉤唯一的機讀通道」照留。
8. **筆記與問題單**:[[Systems/bound-tests-gate]] 改寫推送前彙總與混用那幾段(混用改成「推送一開始握手、不夠新就擋」,探針只剩測試執行器三個),並寫新的 WHY「擋下句子只在 lumos 的 `_CL_KIND_SAY`」;同篇講 `pp_cl_reason` 加種類、簡版彙總、句子表、「句子只在掛鉤」、簡版彙總錨點句的那幾行標 `[status:superseded]`、`[被取代:]` 指那條新 WHY;[[Systems/pitfalls-code-loop]] 只留 `LUMOS-BLOCKS:` 的輸出契約,不另寫句子的來源;[[Issues/多模組實跑看到的手冊缺口與推送輸出]] 第 10 點改已修;[[Projects/推送前一次列出全部擋下原因_計劃]]〈做法〉6 加一行 `[status:superseded]` 指向這份。另外:
   - [[Systems/bound-tests-gate]] 講 `doctor --capped`、秘密掃描「讀檔找旗標字樣才帶」的兩段改寫。
   - [[Systems/secret-scan]]、[[Systems/contract-diff]] 那兩條 WHY 標 `[status:superseded]`、`[被取代:]` 指這份。
   - 已完成計劃綁到要刪或改語意的測試,分兩種處理:
     - 條款文字還成立、只是句子搬家的,改綁新測試並在條款旁註一句:[[Projects/秘密掃描與套件弱點接進推送前_計劃]] 的 S43 改綁 `t_push_summary_cl_kind_sentence`。
     - 條款文字講的是配舊 lumos 的行為、改完就不成立的,不改綁、標 `[status:superseded]` 與 `[被取代:]` 指這份:[[Projects/留痕驗過審查_計劃]] 的 S11(原因句子與 lumos 的種類比對、`pp_cl_reason` 不變:掛鉤那份原因句子表拆掉了,原綁的測試也刪了,不是句子搬家)、[[Projects/秘密掃描與套件弱點接進推送前_計劃]] 的 S42(舊 lumos 不叫)、[[Projects/推送只跑受影響測試_計劃]] 的 S8(舊版不帶 `--pushed-ref`)、[[Projects/推送前一次列出全部擋下原因_計劃]] 的 S7(混用時印簡版彙總)與〈做法〉5「對照表的正本在這裡」那句。
   - 進行中計劃裡指向要刪的測試或句子表的散文指示改寫成指 `_CL_KIND_SAY` 與 `t_cl_kind_say_covers_reason_kinds`:[[Projects/安全主張驗收閘_計劃]] 兩處、[[Projects/代碼審通過前自動跑選擇點_計劃]] 一處(用 `lumos search` 找「pp_cl_reason」「cl_reason」再對一次)。
   - 新子指令 `hook-api` 的登記:`HELP_WHEN` 補一句什麼時候用、指令手冊子檔提到 `lumos hook-api`、文件裡寫頂層指令總數的地方加一(三處各有既有測試會抓)。
   - 手冊 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 講推送前彙總那一行改寫(不擋也印一行、沒有簡版、12 道含秘密掃描與介面契約差異、握手)。
9. **測試的增刪改(動測試總檔,要先在對話說明、等使用者回「簽」才簽名)**:
   - 舊掛鉤靠讀 lumos 原始碼的字樣決定帶不帶旗標(`"--capped"`、`"--keep-going"`、`dest="pf_pushed_ref"`、`dest="sg_push_remote"`、`dest="sg_pushed_ref"`、`dest="cl_push_old"`、`"--security-only"`、`add_parser("secret-scan"`、`add_parser("contract-diff"`),主目錄落後時這條路常走。新增守衛 `t_lumos_keeps_old_hook_probe_strings`:真的 `scripts/lumos` 原文裡這九串都在,改名或重構掉一串就紅(不然舊掛鉤會靜默少帶旗標、甚至整道不叫)。
   - 刪:`t_prepush_cl_reason_table_matches_lumos`(由 S3 的新守衛取代)、`t_prepush_cl_reason_sentences_match_plan`(只讀舊計劃、拆掉句子表後不守任何東西;句子改由 `t_push_summary_cl_kind_sentence` 對預期值表 S3 寫死的句子斷言,不讀 `_CL_KIND_SAY` 當預期值——拿被測的表比它自己永遠綠)、`t_prepush_plain_summary_anchor_note`(簡版彙總沒了)、`t_prepush_secret_scan_old_lumos`、`t_prepush_feature_branch_old_lumos`(探針沒了,由握手測試取代)。
   - 改:`t_prepush_mixed_versions`(新掛鉤配舊 lumos 改斷言握手擋下、舊掛鉤配新 lumos 斷言三欄照列)、`t_prepush_summary_records_event` 與 `t_prepush_next_step_is_the_call_the_gate_ran`(拿掉「簡版彙總」斷言,改斷言一行「推送彙總沒印出來」)、`t_push_summary_anchor_note_and_separators` 與 `t_push_summary_repo_root_like_push_range`(三欄照收,加四欄案例)、`t_spec_gate_push_choice_range`、`t_doctor_ci_capped_for_prepush`、`t_prepush_contract_diff_mapping`(拿掉「沒有就不帶」的分支)、`t_prepush_contract_diff_off_unchanged`(新舊掛鉤比對時排除不擋時那一行彙總)、`t_prepush_interrupt_stops_every_gate`(清單多 `hook-api` 與 `push-summary`,中文名改成跟表一樣)、`t_secev_r1_hook_tags_same_commit_once`(拿掉「舊版 lumos 略過 tag 判定印一行提醒」那段)、`t_prepush_computes_impact_once`、`t_prepush_runs_home_check`、`t_codeloop_guard_prepush`(行內假 lumos 接上共用回應)。
   - 假 lumos 一律接同一段共用回應:測試總檔新增一段共用的假 lumos 片段(認 `hook-api`,預設印第 1 版,環境變數讓它扮舊版或扮跑壞),所有會被掛鉤叫到的假 lumos 都接它——`_PPC_FAKE`、`_dr_hook_fakes`,以及各測試行內自寫的;`_PPC_FAKE` 另拿掉 `FAKE_NEW` 分支與 `_ppc_set_new` 的字樣注入。不逐支列舉:新增守衛 `t_hook_fakes_answer_hook_api` 掃測試總檔裡每段會回 `python-path` 的假 lumos(會回它就代表會被掛鉤叫),沒接共用片段就紅——以後新寫的假 lumos 也抓得到。
   - 新增:`t_prepush_summary_lists_every_gate`、`t_prepush_summary_no_block_one_line`、`t_push_summary_cl_kind_sentence`、`t_prepush_no_lumos_probes`、`t_prepush_hook_api_mismatch_blocks`、`t_prepush_summary_failure_one_line`、`t_push_gates_table_matches_hook`、`t_cl_kind_say_covers_reason_kinds`、`t_prepush_hook_api_flags_pinned`、`t_hook_fakes_answer_hook_api`、`t_lumos_keeps_old_hook_probe_strings`。
   - 實作之後(不是之前:實作前全綠,紅清單要改完才看得到)跑子集 `-k prepush`、`push_summary`、`contract_diff`、`secret_scan`、`drift`、`reread`、`secev`、`command_index`、`every_subcommand`、`docs_command_count`、`impact_once`、`home_check`、`codeloop_guard`、`r6sh`,把紅的跟上面清單對一次,多出來的補進實作紀錄;全套交給功能分支 PR 的 CI。

## 不做

- 不動測試執行器的三個探針(使用者裁留著):掛鉤來自主目錄、執行器是推送那個工作樹自己的,兩者一樣會版本錯開——探針留著正是為了這個;而且它保護的是「舊執行器會把不認得的參數吞掉、靜默跑滿全套」,錯開時降級跑全套不會放行,跟 lumos 錯開時會漏擋不同。
- 不動 `_PP_BLOCKED`、`_PP_NBLK`:擋不擋照舊只看記憶體裡的兩個純量,擋下檔只拿來印。
- 不改各閘「工具錯誤、逾時 → 這次沒檢查、放行」的既有判法;參數不認得由一開始的握手擋掉,不逐道判。
- 不改只提醒的呼叫:風險分級(`pitfalls`)、波及計算(`impact`)、該補哪層測試(`test-layers`)今天把標準錯誤丟掉、失敗照舊靜默;握手過了之後它們的旗標一定認得。
- 不讓 `push-summary` 的結果決定擋不擋:它回 0 或一般非零,掛鉤都照原本的純量決定;被訊號中斷照〈範圍〉6 停下。
- 不改 pre-commit、post-commit 掛鉤:它們沒有探 lumos 的分支。
- 不改 CI:CI 用同一次提交的 lumos 與掛鉤,不會混用。
- 不讓舊掛鉤也握手:舊掛鉤已經裝在主目錄,改不到;新 lumos 照舊認它的旗標與三欄擋下檔。
- 不比對 lumos 錯誤訊息的字樣判版本(第一輪設計審否決:措辭會變、合併輸出會誤觸、錯誤有五種開頭)。

## 驗收條款

- [S1] 系統應在推送前全套測試之前的閘有擋下時,彙總在逐筆擋下之後,對表上每一道沒擋下的閘各印一行,標出沒擋、這次沒檢查(帶原因)或沒留下結果;根目錄就是知識庫的專案,圖譜健檢與規格閘照叫 [scope:1] [scope:2] [test:t_prepush_summary_lists_every_gate] [test:t_prepush_each_gate_skipped_line] [test:t_prepush_standalone_vault_runs_gates] [test:t_push_summary_mixed_rows_literal]
- [S2] 系統應在推送前全套測試之前的閘都沒擋下時,印一行講幾道沒擋、哪幾道這次沒檢查,不寫版控的治理帳(只在本機帳記一筆),照常往下跑;擋下檔讀不到或沒有任何四欄行時,改印一句沒有閘留下結果、不講成沒擋下 [scope:2] [test:t_prepush_summary_no_block_one_line] [test:t_push_summary_no_rows_says_no_result]
- [S3] 系統應在代碼審那一道擋下時,彙總那一筆的句子取自 lumos 的種類句子表,種類空白或不在表上時印通用句;掛鉤裡不再有句子表 [scope:3] [test:t_push_summary_cl_kind_sentence]
- [S4] 系統應讓推送前掛鉤叫 lumos 時一律帶新旗標,原始碼裡沒有讀 lumos 原始碼找字樣的探針,測試執行器的三個探針還在 [scope:4] [scope:7] [test:t_prepush_no_lumos_probes]
- [S5] 系統應在推送一開始問 lumos 的掛鉤介面版本,lumos 不認得這支子指令、印的格式不對或版本比掛鉤要的小時,不跑任何閘就擋下,講這個工作樹的 lumos 跟掛鉤版本對不上與怎麼修;版本夠時照常跑 [scope:5] [test:t_prepush_hook_api_mismatch_blocks]
- [S6] 系統應在 push-summary 回非零時,掛鉤只印一行講彙總沒印出來,有擋下照舊擋、沒擋下照舊往下跑 [scope:6] [test:t_prepush_summary_failure_one_line]
- [S7] 系統應讓家筆記、兩篇被推翻決策的筆記、三份改綁測試的已完成計劃、手冊、手冊缺口問題單與舊計劃的混用段跟這次結果一致 [scope:8] [manual:lumos lint 這些篇 0 錯誤;改綁的條款 spec-trace 不懸空;手冊缺口問題單第 10 點標已修;兩條 WHY 與舊計劃做法第 6 點有作廢標記指向這份]
- [S8] 系統應讓掛鉤記擋下與記結果用到的閘名集合、中斷清單與「這次沒檢查」那句的中文名跟 lumos 的閘名表一致,任一邊多一個、少一個或中文名不同都會被測試抓到 [scope:2] [scope:9] [test:t_push_gates_table_matches_hook]
- [S9] 系統應讓 lumos 產生的每個代碼審擋下種類都在種類句子表上、表上每個種類都有程式會產生 [scope:3] [test:t_cl_kind_say_covers_reason_kinds]
- [S10] 系統應在掛鉤叫 lumos 時帶的子指令與旗標有增減、而掛鉤介面版本沒加一時讓測試紅 [scope:5] [test:t_prepush_hook_api_flags_pinned]
- [S11] 系統應讓測試總檔裡每個會被掛鉤叫到的假 lumos 都回答掛鉤介面版本 [scope:9] [test:t_hook_fakes_answer_hook_api]
- [S12] 系統應讓 lumos 原文保留舊掛鉤探測用的九串字樣,少一串就讓測試紅 [scope:2] [scope:9] [test:t_lumos_keeps_old_hook_probe_strings]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 推一個分支,假 lumos 讓代碼審判定回 1、`LUMOS-BLOCKS: review`,其他閘都回 0,秘密掃描回 3 | 彙總有「1 筆擋下」,逐筆那行含「高風險改動沒有有效的代碼審留痕」;下面每道其他閘一行:秘密掃描那行含「這次沒檢查」與「離開碼 3」,每支檔有家那行是沒擋 | 這份計劃〈範圍〉1、2;使用者「彙總改由 lumos 組,列全部道」 |
| S1 | 同上,但擋下檔裡沒有存量漂移那道的任何一筆 | 存量漂移那行標「沒留下結果」 | 這份計劃〈範圍〉2 |
| S1 | 推兩個分支,每支檔有家那道第一個 ref 沒擋、第二個 ref 這次沒檢查;另一道擋下 | 每支檔有家那行標這次沒檢查(取最重) | 這份計劃〈範圍〉2「取最重」 |
| S1 | 擋下檔有一行閘名 `brand-new-gate`、狀態 block | 那一筆照列,排在表上的閘之後,顯示短名 | 這份計劃〈範圍〉2「表上沒有的閘名照收」 |
| S1 | 根目錄有 `MOC/` 與 `Systems/`、沒有 `docs/*-knowledge` 的專案推一個分支 | 規格閘與圖譜健檢都有叫,其他閘沒有「沒有知識庫」 | 這份計劃〈範圍〉1 |
| S1 | 根目錄只有 `Systems/`(或只有 `Verification/`)、沒有 `MOC/`,也沒有 `docs/*-knowledge` 的專案推一個分支 | 規格閘與圖譜健檢都沒叫,兩道標這次沒檢查(沒有知識庫) | 這份計劃〈範圍〉1 判法同 lumos |
| S2 | 擋下檔是空的(或讀不到、只有雜訊行),`--count 0` | 印一句「全套測試之前沒有閘留下結果」、回 0、不寫版控的帳;不印「12 道閘沒有擋下」 | 這份計劃〈範圍〉2(沒結果不能講成沒擋) |
| S2 | 擋下檔只有兩行四欄:每支檔有家 `passed`、秘密掃描 `skipped`,`--count 0` | 那一行是「沒擋 1、這次沒檢查 1:秘密掃描、沒留下結果 10:」加其他十道的中文名;沒留下結果的不算進沒擋 | 這份計劃〈範圍〉2(沒結果不能講成沒擋) |
| S2 | 擋下檔最後一行是寫到一半的四欄行 `passed<tab>doctor<tab>-`(只剩三欄),`--count 0` | 不印「筆擋下」、不寫版控的帳;圖譜健檢算沒留下結果 | 這份計劃〈範圍〉2;欄數不對的紀錄不採信(https://www.iana.org/assignments/media-types/text/tab-separated-values ) |
| S1 | 裁判簽名那道沒擋(擋下檔有 `passed anchor`),另一道擋下 | 彙總沒有「裁判檔沒簽名」那句提示;閘數 M 是 1 | 這份計劃〈範圍〉2「只看 block 的行」 |
| S1 | 推一個分支,每支檔有家那道假 lumos 回 2、標準錯誤是一般錯誤(握手已過),另一道擋下 | 標準錯誤有「每支檔有家這次沒檢查(離開碼 2),放行。」;彙總裡每支檔有家標這次沒檢查 | 這份計劃〈範圍〉1 靜默放行的四道補印一行 |
| S2 | 推一個分支,所有閘回 0 | 標準錯誤有一行「全套測試之前 12 道閘沒有擋下(沒擋 12)」;版控的治理帳沒有新的 prepush-summary 事件(本機帳有一筆);掛鉤繼續跑測試 | 這份計劃〈範圍〉2 沒有擋下時 |
| S2 | 推一個分支,所有閘回 0,但秘密掃描與介面契約差異閘回 3 | 那一行含「這次沒檢查 2」與兩道的中文名 | 這份計劃〈範圍〉2;pre-commit 沒檢查也印 Skipped 的先例 |
| S3 | 擋下檔一行 `code-loop refs/heads/x blocked bound_tests`(四欄) | 彙總那筆的句子是「受波及合約的測試沒過(或證不出跑過)」 | 這份計劃〈範圍〉3;掛鉤今天的句子表 |
| S3 | 擋下檔一行 `code-loop refs/heads/x blocked `(四欄,一句是空的) | 彙總那筆的句子是「代碼審判定擋下(細節在上面)」 | 這份計劃〈範圍〉3 |
| S3 | 擋下檔一行 `code-loop refs/heads/x blocked weird_kind`(四欄) | 彙總那筆的句子是「代碼審判定擋下(細節在上面)」 | 這份計劃〈範圍〉3 |
| S3 | 讀推送前掛鉤原始碼 | 沒有 `pp_cl_reason` 這個名字 | 這份計劃〈範圍〉3 |
| S4 | 讀推送前掛鉤原始碼 | 沒有任何以 `grep` 讀 `$GRAPHCTL` 的行;有 `"--shard"`、`"--suite"`、`"--graph"` 三個探針 | 這份計劃〈範圍〉4;使用者「留著 (Recommended)」 |
| S4 | 推一個分支,假 lumos 記下每次被叫的參數 | `code-loop check` 那次帶 `--keep-going` 與 `--push-old`;`doctor` 那次帶 `--capped`;`spec-gate --push-check` 那次帶 `--push-remote` 與 `--pushed-ref` | 這份計劃〈範圍〉4 |
| S4 | 推一個標籤,假 lumos 記參數 | `code-loop check` 那次帶 `--security-only`,標準錯誤沒有「lumos 太舊」 | 這份計劃〈範圍〉4 |
| S5 | 推一個分支,假 lumos 的 `hook-api` 照真的舊 lumos:標準輸出空、標準錯誤印「擋下:沒有「hook-api」這個指令。」、回 2 | 掛鉤結束碼 1;標準錯誤含「版本對不上」「離開碼 2」「沒有輸出」「合上最新主線」「lumos update」;假 lumos 的叫用紀錄裡沒有任何閘(anchor、doctor、code-loop…)被叫;沒有叫 push-summary | 這份計劃〈範圍〉5;〈為什麼〉混用情形 |
| S5 | 推一個分支,假 lumos 的 `hook-api` 印 `LUMOS-HOOK-API: 0` | 同上一列,標準錯誤含「輸出:LUMOS-HOOK-API: 0」 | 這份計劃〈範圍〉5 數字比最低版本小 |
| S5 | 推一個分支,假 lumos 的 `hook-api` 印 `hello` 並回 0 | 同上一列(格式不對也擋) | 這份計劃〈範圍〉5 |
| S5 | 推一個分支,假 lumos 的 `hook-api` 印 `LUMOS-HOOK-API: 2` | 照常往下跑各道閘 | 這份計劃〈範圍〉5「≥ 最低版本」 |
| S5 | 推一個分支,假 lumos 的 `hook-api` 被訊號殺掉(回 130) | 掛鉤以 130 停下,標準錯誤含「被中斷」 | 這份計劃〈範圍〉5 中斷就停 |
| S5 | 推一個分支,假 lumos 的 `hook-api` 印 `LUMOS-HOOK-API: 1\r` 並回 0(Windows 換行) | 照常往下跑各道閘 | 這份計劃〈範圍〉5 去掉 `\r` |
| S5 | 推一個分支,假 lumos 的 `hook-api` 回 1、標準輸出空(lumos 跑壞) | 掛鉤結束碼 1;標準錯誤含「lumos 跑不起來」「離開碼 1」;不含「版本對不上」;沒有任何閘被叫 | 這份計劃〈範圍〉5 其他非零 |
| S5 | 推一個分支,假 lumos 的 `hook-api` 印 `LUMOS-HOOK-API: 1` 後面多一行 | 照常往下跑各道閘(只看第一行) | 這份計劃〈範圍〉5 |
| S5 | 推一個分支,假 lumos 的 `hook-api` 印帶控制字元、200 多字的一行 | 擋下;印出來的輸出去掉控制字元、截到 120 字 | 這份計劃〈範圍〉5 |
| S5 | 推一個分支,假 lumos 的 `hook-api` 印十位數的版本號 | 當成格式不對,擋下 | 這份計劃〈範圍〉5 |
| S5 | 實跑 `lumos hook-api` | 標準輸出恰好一行 `LUMOS-HOOK-API: 1`,回 0 | 這份計劃〈範圍〉5 |
| S5 | 推一個分支,假 lumos 握手過、`secret-scan` 回 3、標準錯誤是「gitleaks 沒裝」 | 不擋;秘密掃描標這次沒檢查 | 這份計劃〈範圍〉5「握手過了之後既有判法不改」 |
| S2 | 只推刪除遠端分支,沒有閘擋下(握手已過) | 不叫 push-summary,沒有「全套測試之前」那一行 | 這份計劃〈範圍〉2 |
| S1 | 只推刪除遠端分支,裁判簽名那道擋下 | 照樣印彙總,含「裁判檔沒簽名」那句提示;逐 ref 的九道各標「這次沒檢查(沒有要檢查的推送行)」,沒有「沒留下結果」 | 這份計劃〈範圍〉2「有擋下一律叫」 |
| S1 | 擋下檔一行三欄 `secret-scan<tab>refs/heads/x<tab>有秘密`(舊掛鉤寫的),沒有任何四欄行 | 那一筆照列成擋下,句子是「有秘密」;沒有「其他閘」一段、沒有「沒留下結果」 | 這份計劃〈範圍〉2 三欄相容 |
| S1 | 擋下檔一行三欄 `code-loop<tab>refs/heads/x<tab>受波及合約的測試沒過(或證不出跑過)`(舊掛鉤寫的) | 那一筆的句子原樣印,不換成「代碼審判定擋下(細節在上面)」 | 這份計劃〈範圍〉2「三欄的句子原樣印」 |
| S1 | 擋下檔有 1 行 `blocked`、11 行 `passed` | 「共有 1 筆擋下(1 道閘)」;沒有「沒寫進暫存檔」那句 | 這份計劃〈範圍〉2 只數 `blocked` |
| S1 | 空樹編號算不出來,另一道擋下 | 逐 ref 的九道各標這次沒檢查(算不出空樹) | 這份計劃〈範圍〉1 九道 |
| S1 | 沒有知識庫的專案推一個分支,另一道擋下 | 規格閘標這次沒檢查(沒有知識庫);標準錯誤沒有「規格閘這次沒檢查(離開碼 2)」 | 這份計劃〈範圍〉1 |
| S1 | 沒有簽名檔的專案,另一道擋下 | 簽名檔沒提交那行標這次沒檢查(沒有簽名檔),不是沒留下結果 | 這份計劃〈範圍〉1 |
| S6 | 有一道閘擋下,`push-summary` 回 2 | 標準錯誤有一行「推送彙總沒印出來」含「2」;掛鉤結束碼 1;沒有「簡版彙總」字樣 | 這份計劃〈範圍〉6 |
| S6 | 沒有閘擋下,`push-summary` 回 2 | 一行「推送彙總沒印出來」含「沒有閘擋下」,不含「擋下原因看上面」;掛鉤繼續跑測試 | 這份計劃〈範圍〉6 |
| S6 | 沒有閘擋下,`push-summary` 被訊號殺掉(回 130) | 掛鉤以 130 停下,不跑全套測試 | 這份計劃〈範圍〉6 中斷就停 |
| S7 | 對〈範圍〉8 列的筆記與計劃跑 lumos lint、對三份改綁的計劃跑 spec-trace | 0 錯誤;改綁的條款不懸空;問題單第 10 點標已修 | 這份計劃〈範圍〉8 |
| S8 | 掛鉤多記一道 `pp_record_gate brand-new-gate "$ref" passed ok`(表上沒有) | 守衛測試紅 | 這份計劃〈範圍〉2 |
| S8 | 中斷就停清單把每支檔有家的中文名改成「每支檔有家檢查」 | 守衛測試紅 | 這份計劃〈範圍〉2 |
| S9 | lumos 多產生一個種類 `new_kind` 而表上沒有 | 守衛測試紅 | 這份計劃〈範圍〉3 |
| S10 | 掛鉤叫 `drift check` 多帶一個 `--new-flag`,介面版本沒改 | 守衛測試紅 | 這份計劃〈範圍〉5 |
| S10 | 同上,介面版本與釘的指紋一起改 | 守衛測試綠 | 這份計劃〈範圍〉5 |
| S10 | lumos 那邊把 `doctor` 的 `--capped` 改名,掛鉤沒改、介面版本沒改 | 守衛測試紅(掛鉤帶的旗標真 lumos 不認得) | 這份計劃〈範圍〉5,代碼審 r2 資安席 |
| S11 | 測試總檔新加一段會回 `python-path` 的假 lumos,沒接共用片段 | 守衛測試紅 | 這份計劃〈範圍〉9 |
| S12 | 把 lumos 原文的 `dest="cl_push_old"` 改名 | 守衛測試紅 | 這份計劃〈範圍〉9 |
| S8 | 從 `_PUSH_GATES` 拿掉 `reread` | 守衛測試紅 | 這份計劃〈範圍〉2 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 每道閘一行結論、含沒檢查 | pre-commit 每個掛鉤一行 Passed/Failed/Skipped | https://sources.debian.org/src/pre-commit/4.5.1-1/pre_commit/commands/run.py |
| 版本對不上直接失敗、講升級,不降級跑 | pre-commit 的 `minimum_pre_commit_version` 不夠就報錯要升級 | https://pre-commit.com/#pre-commit-configyaml---top-level |
| 混用真的會發生 | 本 repo `core.hooksPath` 指到主目錄的掛鉤資料夾,各工作樹的 `scripts/lumos` 各自一份 | 實測 2026-12-20:`git config core.hooksPath` 回主目錄的掛鉤資料夾;[[Projects/推送前一次列出全部擋下原因_計劃]]〈做法〉6 |
| 推送一開始握手一次、版本不夠就擋 | lefthook 的 `min_version`、just 的 `set required-version`:寫最低版本,執行檔不夠新就停下 | https://lefthook.dev/configuration/min_version ;https://just.systems/man/en/requiring-a-minimum-just-version.html |
| 舊 lumos 一定認不得 `hook-api` | lumos 對不存在的子指令印「擋下:沒有「X」這個指令」並回 2 | 實測 2026-12-20:實跑 `lumos nosuchcmd` 回 2 |
| 新 lumos 要認舊掛鉤的三欄擋下檔 | 主目錄 checkout 落後主線時,共用掛鉤是舊的 | 實測 2026-12-20:主目錄停在比遠端主線舊的提交,`core.hooksPath` 指主目錄 |
| 握手讀輸出先去掉 `\r` | 命令替換只去掉結尾換行、不去 CR;掛鉤讀 `python-path` 已經是這個寫法 | https://cygwin.com/pipermail/cygwin/2017-September/234367.html |
| 所有假 lumos 接同一段共用回應、守衛掃描 | 共用的假實作放一處、大家引用,避免各自漂移 | https://martinfowler.com/bliki/ContractTest.html |
| 掛鉤帶的旗標真 lumos 要認得(反方向) | 消費端驅動的合約測試:提供端每次建置都拿消費端實際用到的東西驗,提供端拿掉消費端在用的欄位就失敗 | https://docs.pact.io/implementation_guides/javascript/docs/provider ;https://playbook.microsoft.com/code-with-engineering/automated-testing/cdc-testing/ |
| 四欄行寫到一半只剩三欄時丟掉、不當成舊掛鉤的行 | 每筆紀錄欄數要一致;當機留下的半行丟掉、前面完整的照收 | https://www.iana.org/assignments/media-types/text/tab-separated-values ;https://docs.rs/crate/grex-core/1.2.5/source/src/manifest/append.rs |
| 回退逐檔換回舊版、不用 `git revert` | `git revert` 以提交為單位,拆不成兩步;從指定提交取回指定檔用 `git restore --source` | https://git-scm.com/docs/git-revert ;https://git-scm.com/docs/git-restore |
| 擋不擋只看記憶體純量、擋下檔只拿來印 | 沿用既有設計,寫檔失敗不能讓擋下消失 | [[Projects/推送前一次列出全部擋下原因_計劃]]〈做法〉1 |

## 實務隱患

- 混用:握手、拆探針、`hook-api` 子指令必須在同一個提交上線,不能先拆探針(先拆會讓代碼審那一道對舊 lumos 的參數錯走「其他非零 → 放行」)。
- 合進主線、主目錄更新之後,其他工作樹停在舊主線的分支(lumos 沒有 `hook-api`)每次推送都被擋:要先合主線。合併後通知同 repo 的其他會談。維護舊版的分支沒有主線可合,只剩 `--no-verify`(要先問人)。
- 握手版本號要跟著改:掛鉤要求 lumos 多認得什麼(新旗標、新子指令、擋下檔新欄位)時,同一個提交把 `hook-api` 的值與 `_PP_HOOK_API_MIN` 一起加一;漏加會讓「新掛鉤配差一版的 lumos」走回參數錯 → 放行。守衛:`t_prepush_hook_api_mismatch_blocks` 斷言兩個數相等,改了一邊沒改另一邊就紅;兩邊都沒加由 `t_prepush_hook_api_flags_pinned` 抓(掛鉤帶的旗標變了、版本沒變就紅)。擋下檔新欄位不在旗標裡,那種改動照樣要人記得加——寫進 [[Systems/bound-tests-gate]]。
- 舊掛鉤配新 lumos(主目錄落後時常見):舊掛鉤寫三欄、新 lumos 照收成擋下、句子原樣印,裁判檔沒簽名的提示照判,不印「其他閘」;不擋時舊掛鉤不叫 `push-summary`,沒有「全套測試之前」那一行。舊掛鉤靠讀 lumos 原文字樣帶旗標,由 `t_lumos_keeps_old_hook_probe_strings` 釘住。
- 新掛鉤配這次改動之前的 lumos:沒有 `hook-api`,握手擋下,不會走到舊 `push-summary`(第一輪設計審:舊版在 `--count 0` 時會印「0 筆擋下」並記一筆假的擋下帳)。
- 每次推送多啟動兩次 python:握手一次、不擋時彙總一次,實測 `push-summary` 一次約 1.2 秒(lumos 是 7MB 單檔);相對全套測試的幾分鐘可接受。測試總檔裡真跑掛鉤的測試每支也多這兩次;推上去後 CI 分片撞到時間上限就照既有做法刷新耗時表。
REVISIT:2027-06-30 主目錄的掛鉤都換成握手版超過半年、治理帳沒有三欄擋下檔的推送時,撤掉 `t_lumos_keeps_old_hook_probe_strings` 與 `push-summary` 的三欄相容
- 守衛面(碰到,不排除):推送前掛鉤是守衛,改動照走高風險設計審與代碼審;改掛鉤要重新簽名(anchor approve,要使用者回「簽」)。
- 讀原文的測試:掛鉤字面改了,讀掛鉤原文的測試(中斷就停清單、轉印樣式、上線標記)要跑一遍子集;要改的既有測試清單在〈範圍〉9。
- 已排除:金流:不碰付款或點數。
- 已排除:對外送出:只改印出與帳上的字;治理帳多一欄閘名清單,不含外來文字。
- 已排除:不可逆:只改掛鉤與 lumos 的程式、帳上多一欄;revert 即回復,不刪檔、不改既有帳。

## 合約候選

設計審過了之後列的「改了就壞」級行為;候選不等於已標,要蓋章照 `guard scaffold → bind → audit` 走,不確定不標。
- 擋不擋只看 `_PP_BLOCKED`,`push-summary` 回什麼都不改變擋不擋。
- 握手沒過就不跑任何閘、一定擋;`hook-api` 印的值等於掛鉤的最低版本。
- 擋下種類的句子只在 lumos 一處。

## 回退

程式都在 `scripts/hooks/pre-push`、`scripts/lumos` 與測試總檔,而且跟筆記同在一個功能提交裡,`git revert` 拆不成兩步;照下面兩步,各從改動前的主線提交逐檔取回(`git restore --source=<合併這次改動之前的主線提交> --staged --worktree -- <檔…>`;那之後別人也改過同一支檔時,整檔取回會把別人的改動一起退掉,要改用反向套用這次提交對那支檔的差異);退掛鉤與測試總檔的那一步要重新簽名(簽名清單有這兩支、沒有 `scripts/lumos`);帳上 `prepush-summary` 多的 `skipped` 欄是附加的,舊讀者不讀,不用救資料。
- 一次全退推不出去:退回的分支裡 lumos 已經沒有 `hook-api`,而主目錄的掛鉤還是新的,推那個分支就被握手擋下(第二輪設計審實查 `core.hooksPath` 指主目錄)。
- 所以分兩步退,靠「舊掛鉤配新 lumos」這個方向本來就支援:
  - 第一步退「掛鉤與測試總檔」這一組(`scripts/hooks/pre-push` 與 `scripts/test_lumos.py` 一起回到改動前,lumos 不動):推這個分支時主目錄的新掛鉤握手,工作樹的 lumos 還是新的,過得去;合進主線後更新主目錄,主目錄掛鉤變回舊的。測試總檔要跟掛鉤一起退,因為新測試斷言的是新掛鉤的輸出,只退掛鉤、測試不動會紅。[[Systems/bound-tests-gate]]、[[Systems/secret-scan]]、[[Systems/contract-diff]]、[[Systems/pitfalls-code-loop]] 與手冊(`skills/lumos-project-notes/commands/06-代碼審與推送.md`、`skills/lumos-project-notes/commands/08-自動跑的.md`、`skills/lumos-code-loop/SKILL.md`)講握手與四欄擋下檔的句子也在這一步一起取回,不然筆記會指到已經退掉的測試(代碼審第四輪實跑:只退兩支檔時 `lumos doctor --ci` 列出 19 條指不到測試的 `[test:]`,回 0、不擋)。這一步退完就要重新簽名(`lumos anchor approve`,由使用者簽),把 `governance/anchor-baseline.json` 併進同一個提交,不然這一步的推送會被裁判簽名擋下(代碼審第三輪實跑:只換回這兩支檔,`lumos anchor verify` 回 1)。實驗結果(2026-12-21):暫時工作樹把掛鉤與測試總檔換回 3e2c24da3、lumos 留新版,跑 `-k push_summary` 11 passed、`-k cl_reason` 5 passed、`-k prepush` 698 passed,全部 0 failed。
  - 第二步退 lumos:這時主目錄是舊掛鉤,不握手,推得出去;`scripts/lumos` 不在簽名清單,這一步不用重簽。
  - 消費專案:兩步都合進工具鏈主線之後,各專案跑 `lumos update`(掛鉤與 lumos 一起換回),再 `lumos anchor approve --note "<為什麼>"` 並提交簽名檔,不然下一次推送會被裁判簽名擋下。
- 每一步合進主線後都通知同 repo 的其他會談合主線。

## 審計修正紀錄

- r1(2026-12-20,6 席:正確性、邊界、整合、資源併發、回滾、架構對齊):42 條/blocking 13/最大一組是〈範圍〉5 逐道比錯誤字樣判版本(暫存目錄消失會誤擋、措辭會變、新掛鉤配改動前的 lumos 根本偵測不到)——換形狀成推送一開始握手一次;其餘折進範圍 1、2、3、6、7、8、9、回退與預期值表,少數 minor 附理由放行(見收貨紀錄)。
- 席報告與收貨紀錄:`governance/review-reports/拆掉推送掛鉤配舊版lumos的相容/`(r1-*.md、r1-intake.md)。行為例:新掛鉤配沒有 `hook-api` 的 lumos 推一個分支 → 不跑任何閘、擋下、講版本對不上與合主線。
- r2(2026-12-20,6 席同上):51 條/blocking 8/握手本身沒被打穿;最大一組是測試清單再次列不全(第二次)——改成所有假 lumos 接同一段共用回應、加掃描守衛,不再逐支列舉;另折:彙總只數 `blocked`、三欄舊檔句子原樣印且不印其他閘、逐 ref 九道與只推刪除記 `skipped`、握手去 `\r` 與分「版本對不上/lumos 跑壞」、回退改兩步、版本號漏加與舊掛鉤字樣各加守衛、筆記同步改點名、狀態詞改用治理帳的詞。
- 席報告與收貨紀錄:同目錄 r2-*.md、r2-intake.md。行為例:只推刪除遠端分支、裁判簽名擋下 → 彙總裡逐 ref 九道標「這次沒檢查(沒有要檢查的推送行)」,沒有「沒留下結果」。
- code r1(2026-12-21,7 席):22 條/blocking 5/知識庫判法兩份、回退順序、各道沒檢查沒測試守、第二套探針沒交代,全折;6 條 minor 附理由放行(見收貨紀錄)。
- 席報告與收貨紀錄:`governance/review-reports/code-拆掉推送掛鉤配舊版lumos的相容/`。行為例:根目錄型知識庫的專案推一個分支 → 規格閘與圖譜健檢照叫。
- code r2(2026-12-21,7 席,看第一輪修補):9 條/blocking 1/根目錄判法「要有 MOC/」那半沒測試守(拿掉照綠)——補只有 Systems/、只有 Verification/、舊命名 docs/knowledge 三格;另折:握手格式對但離開碼非零、lumos 拿掉掛鉤在用的旗標(反方向)各加一格,判法說明句、舊計劃與 Issue 殘留句;3 條 minor 附理由放行(見收貨紀錄)。
- 席報告與收貨紀錄:同目錄 r2-*.md、r2-intake.md。行為例:根目錄只有一般的 `Systems/` 資料夾、沒有 `MOC/` 的專案推一個分支 → 圖譜健檢與規格閘都不叫、標這次沒檢查(沒有知識庫)。
- code r3(2026-12-22,7 席,看第二輪修補與派審前的拆函式):7 條/blocking 2/反方向旗標檢查另起一套讀 `--help` 的取法(測試總檔規定只准用解析結構那一份)、〈回退〉第一步漏了重新簽名——前者改接既有那份並補兩格證明檢查器會報,後者把簽名移到第一步、補消費專案退法;另折舊計劃與 Issue 的殘留句;2 條 minor 附理由放行(見收貨紀錄)。到高風險上限,使用者裁加開第四輪。
- 席報告與收貨紀錄:同目錄 r3-*.md、r3-intake.md。行為例:lumos 的 `doctor` 拿掉 `--capped`、只剩 `--ci` 的說明文字提到它 → 旗標守衛紅,點名 `doctor: --capped`。
- code r4(2026-12-22,8 席含世界鏡頭,看合主線後整條分支):8 條/blocking 1/「沒擋下」那一行把沒留下結果算成沒擋,測試照綠——補只有部分結果的一格;另折:寫到一半的四欄行被當成舊掛鉤的擋下行、握手三個處理沒測試、〈回退〉用 revert 拆不成兩步、手冊與舊計劃的殘留句;全折,沒有放行。
- 席報告與收貨紀錄:同目錄 r4-*.md、r4-intake.md。行為例:擋下檔只有一行 `passed home` → 印「沒擋 1、沒留下結果 11:…」,不是「沒擋 12」。

## 實作紀錄

2026-12-20 實作(分支 drop-legacy-compat):
- 跟規格字面的小差異:推標籤那支安全證據呼叫在「中斷就停」清單的中文名寫「代碼審判定」(跟一般代碼審判定同名,S8 才對得上);存量漂移、Room 守衛、介面契約差異、回頭重讀的「這次沒檢查」與「被中斷」句子開頭改成表上的中文名(Room 守衛原本寫「rc=」,改成「離開碼」);沒擋那一筆的一句寫「離開碼 0」(規格沒指定);`HELP_WHEN` 裡 push-summary 那句原本照〈範圍〉7 留著;code r1(2026-12-21)改寫成完整條件:在全套測試之前叫(有擋下,或沒擋下而且有非刪除的推送行時),並補一句擋下檔讀不到或沒有四欄行時印「沒有閘留下結果」。
- 「舊掛鉤配新 lumos」用直接餵三欄擋下檔給 push-summary 驗,沒有真的跑舊掛鉤(CI 的淺 clone 取不到舊版掛鉤)。
- code r3 派審前(2026-12-22):新增告警那道報彙總函式 `cmd_push_summary` 的複雜度 11 超過上限 10(第二輪折入加了分支),把「有擋下時開頭那一段」(標題、裁判簽名提示、逐筆擋下、沒寫進暫存檔那句)抽成 `_push_summary_blocked_lines`,行為不變;第三輪審材含這次拆分。行為例:代碼審那道擋下、種類是 `review` → 彙總那筆照舊印「高風險改動沒有有效的代碼審留痕」。
- 作廢的條款(S42、S8、舊計劃 S7、留痕驗過審查 S11)綁定改寫成 `[manual:已撤除,…]`、作廢摘要行與正文行指到已刪測試的改成 `[test-gone:]`:推送時碰到的筆記,`[test:]` 指不到真測試會被筆記形狀那道點名。
