severity: minor

總體:我沒找到會讓閘「綁的那支沒跑卻判綠」的洞。判定表七列、`_choice_cs_bound_hit` 與 `_choice_cs_no_result` 的實際語意、w17 的 .trx 樣本三者對得上。找到的都是規格內部的缺口與可行動性問題,逐條如下。

1. 判定表第 7 列的條件文字和括號內的情形互相矛盾,表尾也沒有兜底列
severity: minor
blocking: 否 — 括號已點名同名跨類別的混合情形,照括號做不會做出壞系統,但只看條件文字會漏掉這一格。
引句:「綁的那支有筆、全部是 NotExecuted(含同名跨類別有被跳過的)→ 沒證據,原因碼 `not-executed`。」
- 重現:只綁方法名 `M5`,結果檔 `ATests.M5` 是 Passed、`BTests.M5` 是 NotExecuted。
- 前面幾列都不中:
  - 第 2 列沒有失敗的筆。
  - 第 3 列不綠,因為 `_choice_cs_no_result` 回 `_CHOICE_CS_AMBIG`(有跑也有被跳過)。
  - 第 4、5、6 列的條件都不成立。
- 第 7 列字面上要求「全部是 NotExecuted」,這個情形裡有 Passed,只靠括號才歸進來。S1 條款與預期值表寫了「沒證據」,沒指定原因碼。
- 驗證:`_choice_cs_no_result` 在 `ncls>=2` 且有跑也有跳過時回 `_CHOICE_CS_AMBIG`。
- 修法是把第 7 列條件改成「命中的筆有 NotExecuted 且不構成綠」,或加一列兜底。

2. `over-limit` 的修法「收窄篩選」對整套跑沒有可做的動作,而整套跑最容易超過單檔 8MB
severity: minor
blocking: 否 — 只影響說明文字與可用出口,判定本身是對的。
引句:「指令沒有 `{method}` 時也走同一張表:綁的那支要有命中且通過才綠,沒命中照 `no-match`」
- 整套跑的 `.trx` 含全部測試定義與 StdOut,是最容易超過 `_CHOICE_MERGE_FILE_MAX`(8MB)的形狀。
- 超過時走第 4 列 `over-limit`,S4 要求說明「教人收窄篩選」。整套跑的指令沒有 `{method}`,沒有篩選可收窄。
- 這份改動前,整套跑只看 `Passed:\s*[1-9]`,不受檔案大小影響。改後這類設定在大套件上永久擋推送,唯一出口是 `--skip --note` 或改 `run_cmd` 加 `{method}`。
- 〈到期重看〉只排了量單檔大小,沒有為整套跑另寫修法文字。
- 修法是 `over-limit` 的說明對沒有 `{method}` 的指令改教「在 `run_cmd` 加 `{method}` 或拆測試專案」。

3. 修正關卡把原因說明截成 200 字,原因碼專屬的修法在最後,被截掉
severity: minor
blocking: 否 — 判定與擋下不受影響,只影響人看到的指引。
引句:「C# 列改印判定表給的說明(含原因碼對應的修法),其餘語言照舊」
- 驗證:`cmd_loop_fix_check` 對 `_bound_tests_check` 的原因做 `str(bt.get('reason') or '')[:200]`(`scripts/lumos:24851`)。
- 估算:`no-trx` 的說明由 `_choice_cs_no_result` 的原文(約 148 字)、前綴「unfilterable:無法確認測試真的跑過:」和修法句組成,合計約 228 字,「容器或遠端」那句與 `--results-directory` 的修法在第 200 字後被截掉。
- S10 的預期值只驗規格閘和 `lumos bound-tests`,沒驗修正關卡這條。
- 修法是範圍 1 明寫修正關卡不截斷 C# 的說明,或把修法放在說明最前面。

4. S10 要求「通用那句只在有 `no-trx` 或非 C# 證不出時印」,但 `_bound_tests_check` 的回傳字典沒定義讓呼叫端知道原因碼的欄位
severity: minor
blocking: 否 — 實作者要自己補欄位,補法不唯一,但不會做出壞系統。
引句:「`cmd_bound_tests` 與 `code-loop check`(`_cl_say_bound`)在 `unfilterable` 時另印的通用那句」
- 文中對回傳字典只加了 `hints`。`cs_reasons` 只寫進治理帳,原因碼只存在 `reasons` 旁路字典(`_bound_tests_check` 內部)。
- `cmd_bound_tests` 與 `_cl_say_bound` 判斷「有沒有 `no-trx`、有沒有非 C# 證不出」所需的資料,規格沒給。
- 另有三處名稱只在預期值表出現:S7 第三列用 `_ran_evidence_check(..., method="M5", parsed=None)`,但範圍 1 沒寫新參數名;`hints` 在 `_bound_tests_check` 各條早退路徑是否存在也沒說。
- 修法是寫明回傳字典新增的欄位(例如 `cs_reason_codes` 與 `has_non_cs_unproven`)和 `_ran_evidence_check` 的兩個參數名。

5. `_ran_evidence_check` 的 C# 分支和 results 迴圈直接叫判定表是兩條重複的路,前者不可達也丟失「紅」
severity: minor
blocking: 否 — 真實呼叫路徑只有 results 迴圈,不會判錯,但留下一條不可達又可能漂移的判法。
引句:「帶 `read_results` 的列一律交給判定表、不讀主控台文字,回 `(判定是不是綠, 說明)`」
- 同一節寫 results 迴圈對 C# 那列「直接叫判定表」,其餘語言才經 `_ran_evidence_check`。
- 於是 C# 帶 `read_results` 的分支沒有生產呼叫端,只剩 S7 第三列直接呼叫它。
- 二元回傳 `(是不是綠, 說明)` 表達不了判定表的三種結果(綠、紅、沒證據),紅會被併成「不是綠」。
- 要嘛刪掉這條分支與 S7 第三列,要嘛規定它回判定表的完整結果。

6. 修正關卡路徑的 `unfilterable` 事件落在隨工作樹刪除的帳,RETIRE-IF 與到期重看量不到
severity: minor
blocking: 否 — 只影響回頭抽樣的樣本涵蓋範圍。
引句:「事件在接上的 C# 消費專案各自的治理帳(`docs/.governance-log.jsonl`),工具鏈沒有跨專案彙整的指令,到期時人逐個專案數」
- 範圍 1 列了修正關卡 `cmd_loop_fix_check` 是 `_bound_tests_check` 的呼叫端之一,暗示它的 `unfilterable` 事件會進帳。
- file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:25` 寫明修正關卡在隔離工作樹裡呼叫 `_bound_tests_check`,「帳與測試快取落在樹裡、跟著刪」。
- 加上 `_bound_tests_log` 經 `_vault_in(repo_root)` 寫帳,修正關卡的 `cs_reasons` 隨樹消失。
- 這也是〈實務隱患〉說最容易撞逾時、冷建置最慢的那條路,樣本恰好缺它。
- 修法是在〈到期重看〉量法註明修正關卡來源量不到,或讓修正關卡的事件寫回主工作目錄的帳。

7. ⚠ `no-match` 和 `no-trx` 的分界只在多專案方案實測過,單一測試專案篩選對不到沒有樣本(交編排者)
severity: minor
blocking: 否 — 不影響擋與不擋,只影響到期重看把 `no-trx` 當新測試平台訊號的計數是否乾淨。
引句:「有可解析的結果檔,但綁的那支一筆都沒有(含整份零筆:篩選打錯、`#if` 排除、混合方案裡綁在新測試平台專案的那支都落這裡)」
- file: `governance/review-reports/CSharp測試守衛/evidence/w17/files/lib/04-filter-nomatch/`:兩個測試專案、篩選對不到,兩份 `.trx` 各 0 筆,所以第 6 列成立。
- file: `.../16-single-csproj-filter/`:單專案只有篩選對得到的樣本,沒有單專案篩選對不到的樣本。
- 若單專案、篩選對不到時 VSTest 不寫零筆 `.trx`,會落 `no-trx`,混進「新測試平台」計數,觸發〈到期重看〉第一行(達 2 個「專案+平台根」就開計劃)的誤報。
- 我無法在本輪不跑 dotnet 的條件下判斷這點,請實作前補一份單專案篩選對不到的樣本。

8. NUnit、MSTest 的參數化測試若 `TestMethod` 的 `name` 帶參數,綁定會永久落 `no-match`,而「核對綁定名」的修法無效
severity: minor
blocking: 否 — 規格已承認這個限制並排了手動驗證 S3,但沒說對不上時使用者怎麼辦。
引句:「名字帶參數會一律判沒證據,略過記成 Passed、NotExecuted 以外的值會判紅」
- 情境:NUnit `[TestCase(1)]` 的 `name` 若是 `M5(1)`,`_choice_cs_bound_hit` 的 `name == meth` 對不上。
- 存在性檢查(共用清單)認得這支測試,篩選 `~M5` 也選得到,結果檔裡 `M5(1)` 這幾筆都不是命中,判 `no-match`。
- `no-match` 的修法只教「核對綁定名」,改綁 `類別.方法` 也無效。
- 規格只說「對不上就照實寫成限制」,沒給出口(除了 `--skip` 或拿掉那個平台的 `run_cmd`)。
- 修法是 S3 要求這兩格在落地前實測,不通過就不開那個框架的讀結果檔,而不是上線後再寫成限制。

9. `Systems/guard-kill` 那一句的目標字串與現況不符,而且那一行的〔因〕與〔不選〕會跟新做法自相矛盾
severity: minor
blocking: 否 — 是圖譜文字同步問題,不影響程式行為。
引句:「(合約測試閘從此也帶 `run_env`)」
- file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:95`(選擇點那批,`cdd0f361d`):原文是「一般的破壞測試指令、合約測試閘與 Kotlin 平台逐字不變」,字面上沒有「合約測試閘逐字不變」這個子句,只能改整句。
- 同一行的〔因〕說「沒宣告測試平台的專案預設就被當成 C# 平台,寫成『對 C# 平台』會改到不相干的專案」,〔不選〕是「依平台名一律套用」。
- 本篇的 C# 判定正是靠 profile 名、含舊式預設(見〈落地順序〉依賴項最後一項),等於走了那條被否決的做法。
- 範圍 2 只寫改「逐字不變」那句,沒說要同時改〔因〕與〔不選〕或記一筆決策,改完那一行會自相矛盾。

圖譜鏡頭(逐條判):
- `Systems/bound-tests-gate` 的 ★INVARIANT★(紅、懸空、偽證據、方法名不合法、證不出跑過都要擋;沒 `run_cmd`、算不出、無固定席、沒綁不擋但寫帳):不破壞。新增的紅(rc 0 但結果檔記失敗)與 `no-reader` 等都落在既有的紅或 `unfilterable`,仍擋。
- 同節點 KEY「這一層不驗跑的是不是正確那一支」:對 C# 不再成立,範圍 2 已列要改。
- `pre-push` 的 grep 字串:程式 `scripts/hooks/pre-push:36` 的 `_cl_ok_forward_re` 和 `:174` 的 `受波及合約的測試沒過(或證不出跑過)` 都不受新增說明影響,提醒行以「提醒:」開頭能被轉印。
- `Systems/guard-kill` 的兩條 INVARIANT(rc 優先序、`--json` 純淨):不影響,因為本篇不改 `guard kill`。拿掉尾巴後,篩選選不到時基準那次回 0、判成存活(rc1),把「沒跑到」錯分成「殺不死」,規格已在〈不做〉承認。

逐類隱患:
- 金流、對外送出:無。只讀本機結果檔、寫本機暫存夾。
- 不可逆:殘骸清理(`_isolated_worktree_sweep`)只刪暫存區同前綴、超過一天、無保留標記的夾,範圍限於自己的前綴。排除理由對,前提是前綴值不與既有前綴互為開頭。兄弟計劃的前綴範例 `lumos-tg-` 與既有前綴都不互為開頭,沒有衝突。
- 併發:每個工作一個 `mkdtemp` 結果夾,`started=procs` 照舊登記,清理只刪超過一天的夾。讀得通。
- 偽造結果檔:測試程序可自行往結果夾寫 `.trx` 偽稱通過,但測試本身已經能寫空殼測試,威脅模型沒有升級。
- 資源與效能:`run_env` 關編譯器伺服器讓建置變慢,逾時照紅;`_SECEV_FACTS_MAX` 為 100000 筆,對判定不構成限制,單檔 8MB 才是整套跑的實際上限(見第 2 條)。

最嚴重:minor,blocking 共 0 條。
