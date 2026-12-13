severity: major

整份設計跟既有流程大致接得上。機械檢查的函式、旗標、常數我都開檔核過:`_codeloop_guard_verdict`、`_codeloop_review_block`、`_codeloop_merge_side_record`、`_PREPUSH_ESCAPE_MARKERS`(第二項確為「tier=high 且」)、`_finding_seat_since_key`、`_DAY_RE`、`_rf_qloop`、`loop next --tier --orchestrator`、`_vault_in`。測試總檔的兩處替身(`t_codeloop_pass_choice_skips`)與無人直接呼叫 `_codeloop_pass_verify` 也查證屬實。〈回退〉的完整路徑照做走不通,另有五處較小的問題。本次重交只補每條 finding 的引句行,內容與等級判定不變。

## Findings

**1. 〈回退〉「完整」路徑照做會讓 S7 第二組測試翻紅,而回退提交推不出去**
severity: major
blocking: 是(回退是這份設計自己要求的安全網,照字面做出來的回退推不過本機閘,不改的話三個月後急用時會卡住。)
- spec 位置:〈回退〉第二、三點,以及預期值表 S7 第二組。
- 問題:〈回退〉叫人另開提交把常數改到遠期,說「推上去那一刻就生效」。但 S7 第二組的測試把環境變數設成空值、不帶時區的時間、亂字,斷言「照常數判,擋下」,紀錄時間寫死 2090 年。常數一旦改成 2090 年之後的日期(S7 第一組用 2099),2090 年的紀錄早於生效日,就照舊規則放行,這支測試會翻紅。
- 後果:工具鏈推主線會在本機跑全套,CI 也跑全套,所以這個回退提交推不出去。要推就得同時改測試總檔,而那個檔在簽章基準裡,要使用者簽核。〈回退〉沒提這件事。消費專案的 CI 只能靠環境變數,這點有寫,但工具鏈自己的 CI 沒有出路。
引句:「完整:另開一個提交把常數改到遠期」
引句:「工具鏈自己的 CI 跑的是被推上去那個提交裡的工具,所以推一個把常數改到遠期的提交,推上去那一刻就生效」
引句:「第二組:環境變數設成空值、2099-01-01T00:00:00(不帶時區)、亂字各一次」
- file: `scripts/test_lumos.py:163` 現行的總開關是 `setdefault` 把各個 *_SINCE 預設到 9999-12-31,測試只在子程序裡設環境變數,沒有任何機制讓「常數」被測試蓋掉。
- file: `.github/workflows/ci.yml:322` CI 的 code-loop 步驟用被推上去那個提交裡的 `scripts/lumos`,所以常數確實會跟著提交走。
- 建議:S7 第二組別依賴常數的實際值(讓紀錄時間取比常數大的值),或〈回退〉明寫回退提交要連同這支測試一起改並請使用者簽核。

**2. 「合併那一側的補足規則」的觸發條件沒講清楚沒編號、沒定錨分級的有效紀錄算不算**
severity: minor
blocking: 否(S19 只測定錨 light 這一種,其他兩種怎麼處理由實作者臆測,兩種猜法都不會讓閘整個壞掉。)
- spec 位置:〈做法〉第 2 點的補足規則,S19。
- 問題:補足規則的觸發寫成「其中有過了現有有效判定、只是定錨不是 high 的通過紀錄」。上一段把「不算數」分成三種:定錨非 high、有編號沒定錨、沒編號。補足規則只說「定錨不是 high」。那一側最新有效的紀錄若是舊版工具寫的(有編號沒定錨分級,或沒編號),補足規則該不該觸發?S19 三組都沒涵蓋。
- 具體場景:分兩次推的分支,第二次在舊版安裝工具上記通過,合併後 CI 是新版。
引句:「逐筆試完沒有一筆算數,但其中有過了現有有效判定、只是定錨不是 high 的通過紀錄時,再看那一側自己的提交上有沒有一筆較早的 high 審查」
- file: `scripts/lumos:82613-82632` 現有候選逐筆試,只有找到或沒找到兩種結果。
- 建議:明寫補足規則對三種不算數情況都觸發,或只對第一種觸發。

**3. 補足規則受 `_MERGE_SIDE_WINDOW = 20` 限制,spec 沒提**
severity: minor
blocking: 否(窗口是既有設計,但「照規矩分兩次推的分支不會在合併後才被擋」這句承諾在長分支上不成立。)
- spec 位置:〈做法〉第 2 點補足規則、〈實務隱患〉分兩次推那條。
- 問題:候選事件只取「第二個母往回走第一母鏈 20 個提交內」的紀錄。分支上較早那次 high 審查如果在第 21 個提交之前,補足規則看不到它。
引句:「候選事件由新到舊逐筆試」
引句:「候選事件裡狀態是通過、帶迴圈編號、定錨剛好是 high,而且紀錄的提交不在主線上」
- file: `scripts/lumos:82482` 的 `_MERGE_SIDE_WINDOW = 20`,以及 `scripts/lumos:82617` 的 `cands = [... if ev["head_sha"] in window]`。
- 建議:S19 或〈實務隱患〉明寫「較早那次 high 審查要在合進來那一側往回 20 個提交內」。

**4. 推遲提醒那一行沒指定要含「提醒」,pre-push 在 rc=0 時會把它濾掉**
severity: minor
blocking: 否(事件照記,但使用者在推送畫面看不到,「看不到提醒就是沒生效」的回退判斷訊號會失真。)
- spec 位置:〈做法〉第 4 點「提醒與事件怎麼發」、〈回退〉第一點。
- 問題:pre-push 在 check 回傳 0 時只轉發符合 `提醒|受波及合約測試|表態閘|安全證據` 的行。spec 只規定提醒不含「tier=high 且」,沒規定一定含「提醒」二字。實作者換個措辭,推送畫面就吞掉它。
引句:「由印字那一層印一行到標準錯誤(帶 `--json` 時標準輸出仍是一份完整的 JSON)」
引句:「只有最後被認的那筆紀錄是靠推遲才算數時才發,試過但沒被認的候選不發,所以一次檢查最多一行一筆」
- file: `scripts/hooks/pre-push:36` 的 `_cl_ok_forward_re`,以及 `scripts/hooks/pre-push:709` 的 grep 轉發。先例 `scripts/lumos:21266` 的提醒以「提醒:」開頭。
- 建議:寫明提醒行以「提醒:」開頭,並讓 S7 在 pre-push 路徑上也驗一次。

**5. 沒有審查帳時的第一條出口「回那個目錄記通過」只在審查目錄就是推送目錄時走得通**
severity: minor
blocking: 否(出口三條有兩條走得通,但排第一的那條會誤導。)
- spec 位置:〈做法〉第 3 點第一小點、〈實務隱患〉倒數第三條。
- 問題:通過紀錄綁的是記通過那個目錄的 HEAD 與分支。審查帳在甲目錄、程式在乙目錄(使用者自己的全域規則就要求每個任務開獨立 worktree)時,回甲記通過寫的是甲的 marker 與甲的治理帳,乙的推送閘看不到。除非改從甲推送,這條出口不通。
引句:「審查是在別的工作目錄做的,就回那個目錄記通過」
引句:「出口是回甲目錄記,拒絕訊息把這一條排在第一」
- file: `scripts/lumos:80324-80333` `_codeloop_write` 寫的是 `repo_root/governance/code-loop/<branch>.json`;`scripts/lumos:92868-92871` 記通過綁 `head_sha`、`branch` 取自當前目錄。
- 建議:訊息補一句「記完要從那個目錄推送」,或把這條降到第二位。

**6. S14 的同步清單漏了會變不實的幾處**
severity: minor
blocking: 否(pre-commit 會擋「改 code 沒動圖譜」,漏的只會在實作時被補,但清單本身不完整。)
- spec 位置:〈驗收條款〉S14。
- 漏列一:`Systems/pitfalls-code-loop` 講合併提交認合進來那一側的段落與 WHY。補足規則加進去之後,「條件全部成立才認」(紀錄要包含第一個母)就不再逐字成立。S14 只點名「講記通過前驗證的段落」。
- 漏列二:同一篇有一筆決策寫「放行/封鎖規則不變(同 sha 或純簿記增量才放行)」,對 tier=high 增加定錨分級條件後不再成立。
- 漏列三:`Projects/合併進主線認合進來那側的留痕_計劃` 是合併那一側規則的原始計劃,S14 沒列。
- 漏列四:`skills/lumos-code-loop/reference.md` 有兩處與 SKILL.md 重複(第 603 行判定描述、第 621 行記通過步驟)。S14 只列了該技能的「入口頁」。前一份計劃(留痕驗過審查)當時是把 reference.md 列進同步清單的。
- 另有小處:S14 說拆出「順便判斷推送檢查要不要也讀 nodes」,那篇計劃原文寫的是「順便判斷 `check` 要不要也讀 `nodes`」,措辭對不上。
引句:「[[Systems/pitfalls-code-loop]] 講記通過前驗證的段落同步」
引句:「lumos-code-loop 技能入口頁裡講通過紀錄與開迴圈分級的段落」
引句:「把句尾「順便判斷推送檢查要不要也讀 nodes」拆成獨立一行再關閉」
- file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:39`、`docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:237`(合併那一側段落)與 `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:146`(決策)。
- file: `skills/lumos-code-loop/reference.md:603` 與 `skills/lumos-code-loop/reference.md:621`。
- file: `docs/lumos-toolchain-knowledge/Projects/留痕驗過審查_計劃.md` 的第四行 REVISIT(原文寫的是 `check`)。

## 固定席節點逐條判

- **`Issues/高風險改動用輕量審查通過也能推送`**:這份設計就是它的修法。症狀與根因由 S1、S2、S12 對得上它的「修好條件」。不破壞,收尾改狀態。
- **`Systems/reversibility-governance-ledger`**:第 51 行(nodes 只在驗過或輕量放行時帶編號)這份設計不動它的語意。第 52 行(`pass-refused:` 併進「硬擋 code-loop」計數)會多兩個代碼,S14 已列。不影響其合約。
- **`Systems/loop-convergence-recording`**:`LOOP_CLOSE_EVENTS_BY_DETAIL` 與 `_loop_close_stamps` 讀 nodes 蓋戳,新增 `anchor_tier` 不影響。新事件若種類寫成 `warned`,`LOOP_NOT_CLOSE_EVENTS` 已有 `("code-loop","warned")`(`scripts/lumos:22693`),不會讓 `t_loop_close_kinds_classified` 翻紅。spec 只寫「種類是提醒」沒點名,實作時要照這個名字。不影響。
- **`Systems/pitfalls-code-loop`**(落點):沒有 INVARIANT 合約,但有三處敘述會變不實,見 finding 6。

## 實務隱患鏡頭

- **守衛面(放行條件)**:spec 已列兩個判錯方向、S3/S13 的測試,以及生效日、環境變數停用開關。主要缺口是 finding 1 與 finding 4。
- **金流、對外送出**:無,不碰付款與外送。
- **不可逆**:欄位與事件只增不減,舊版工具不讀它們;`_codeloop_mark_from_event` 只取固定欄位,屬實。
- **版本交界**:舊版寫的紀錄、新舊工具混用,spec 已涵蓋。
- **效能**:補足規則最多對 20 個候選各問一次 git,有 `_DISP_BUDGET` 時限,無新增隱患。

總結:最嚴重等級是 major,blocking 共 1 條(finding 1)。
