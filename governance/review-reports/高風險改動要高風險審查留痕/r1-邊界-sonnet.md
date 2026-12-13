severity: major

我讀完了整份 spec、r1-intake 和各個重點函式。S1 到 S14 的條款編號、各節交叉引用、〈不做〉、預期值表都核對過,目標都存在。r1-intake 的 P1 到 P7 我覆核後都成立,沒推翻。

**逐節結果**
- 白話、現況、〈不做〉、回退、合約候選:現況六點與程式一致,已讀,無 finding。回退一節有 finding 1 和 2。
- 做法 1 到 5 和驗收條款:finding 1 到 8。
- 依據來源與 PRIOR-ART:已讀,無 finding。

1. 生效日環境變數的格式與壞值行為沒定義,而回退一節的「最快回退」靠它。
   - spec 位置:做法第 4 點、回退節。
   - 問題:spec 要求「寫法照 `_SECURITY_SEAT_SINCE`」,但那個常數沒有環境變數覆寫。
   - 實際先例是 `_FINDING_SEAT_SINCE`,它的 `_finding_seat_since_key` 先用 `_DAY_RE` 把純日期補成 `T00:00:00+08:00`,壞值退回常數。
   - 照 spec 字面實作,操作員照回退節設 `LUMOS_CODELOOP_TIER_MATCH_SINCE=2099-01-01`:
     - `_loop_ts_key("2099-01-01")` 回 None,我用 python3.14 驗過,純日期沒有時區。
     - 做法第 4 點只定義了「紀錄的 `ts` 讀不動」往擋的方向判,沒定義環境變數壞掉怎麼辦。
     - 實作者若把同一句套到環境變數,規則照樣生效,回退無聲失敗。若沒處理,比較時 None 會當場 TypeError。
   - spec 沒寫「空字串、純日期、壞值」三種輸入的行為,也沒有條款測它們。
   - 引句:「把生效日的環境變數設成遠期日期,新規則立刻不生效,不用改程式」
   - file: `scripts/lumos:21223`(`_finding_seat_since_key`)與 `scripts/lumos:22719`(`_loop_ts_key`,沒時區就回 None)。
severity: major
   - blocking: 是。不改的話,實作者會做出一個在事故中關不掉的規則。

2. 做法第 3 點「記通過當下就擋」不受生效日也不受環境變數控制,與回退節「立刻不生效」矛盾。
   - spec 位置:做法第 3 點、S12、回退節。
   - 問題:第 4 點的日期閘比的是「紀錄的 `ts`」,第 3 點拒絕記通過時還沒有紀錄,spec 也沒說拿什麼時間去比。
   - 照字面實作,把環境變數設到遠期後,推送閘放行了,`code-loop pass` 仍會拒絕「high 改動配 light 或 standard 迴圈」。
   - 這等於回退只回了一半。S12 的測試也無從寫起:總開關預設遠期,S12 要不要先調回日期,spec 沒說。
   - 引句:「就拒絕記通過,印同一段指令。」
   - file: `scripts/lumos:92863`(`pass` 分支)。
severity: major
   - blocking: 是。實作者必須決定第 3 點是否受日期閘控制,不改會做出回退失效的系統。

3. 擋下訊息要印的「開 high 迴圈的指令」沒說迴圈編號用舊的還是新的。
   - spec 位置:做法第 2 點第三個子項、S1。
   - 問題:spec 要求照 `_codeloop_pass_rows` 找不到帳列時印的那一條寫。那一條是 `lumos loop next {原編號} --tier <分級> --orchestrator <claude|codex>`,用的是原編號。
   - 但定錨是「帳上第一筆帶 tier 的值」(`_loop_anchor_tier`)。對原編號再記 high 的列,定錨仍是 light 或 standard,使用者照做會再被擋同一次。
   - 參照物是 `_codeloop_pass_shape` 的 light-ratchet,它另外印 `{loop}-std` 新編號。spec 沒說 high 要不要比照用新編號。
   - 輸入「帶輪次但全沒記分級的迴圈」(S8)定錨是 None,「第一筆帶 tier」的規則下結果不同,也沒講。
   - 引句:「內容含迴圈編號、它的定錨分級,以及開 high 迴圈的指令」
   - file: `scripts/lumos:80437`、`scripts/lumos:80452`、`scripts/lumos:41630`。
severity: major
   - blocking: 是。不改的話,擋下訊息給出走不通的修法,等於引導使用者進死路。

4. 三個認紀錄的地方,「原因句」怎麼帶出去沒有指定,S9 與 S11 的斷言寫不具體。
   - spec 位置:做法第 2 點,S9、S11。
   - 問題:同版本那一支,判不算數後落到「留痕狀態無效('passed')」這句,原因是錯的。
   - 追尾豁免那一支更糟:`_vok` 為真,`_vwhy` 是豁免成功的描述,落到 `rec_sha != marker_sha` 分支。結果擋下訊息變成「tier=high 且留痕過時:祖先…簿記豁免」,完全不提定錨分級。
   - 合併那一側 `_codeloop_merge_side_pass` 回 `(None, why)`,spec 沒說 tier 原因要放進 `why`。
   - S11 預期只寫「那一側的紀錄不算數」,與「合併側根本沒認到」無法區分。S9 也沒要求訊息內容。
   - 引句:「前兩處判成不算數時不是當場擋下,而是照現有流程落到」
   - file: `scripts/lumos:92298-92304`、`scripts/lumos:82653-82660`。
severity: minor
   - blocking: 否。這是精度與測試列舉問題,不是合約層級。

5. 合併那一側取「最後一筆有效」的事件,比對放在外面會讓晚到的壞紀錄遮住早先的好紀錄。
   - spec 位置:做法第 2 點,S11。
   - 問題:`_codeloop_merge_side_record` 從候選事件由後往前找,第一筆「對 p2 有效」就回傳,不看分級。
   - 若 p2 那側同一個窗口內有兩筆事件,後一筆 light 定錨、前一筆 high 定錨:
     - 照 spec 把 `_codeloop_record_tier_ok` 套在回傳的那一筆上,只看到 light,擋下。
     - 前一筆合格的紀錄永遠輪不到。
   - 比對要不要進候選迴圈內部,spec 沒說。
   - 引句:「合併提交認合進來那一側的紀錄」
   - file: `scripts/lumos:82617-82631`。
severity: minor
   - blocking: 否。需要先發生「同側兩種定錨的通過紀錄」,在不防偽造的威脅模型下屬少見。

6. 紀錄欄位畸形時的行為完全沒定義,條款也沒有。
   - spec 位置:做法第 1、2 點,S5、S8。
   - 問題:spec 只定義了「帶迴圈編號」和「定錨分級不是 high」。以下輸入沒定義:
     - `nodes` 是 `[]`、`[""]`、兩項、字串、dict、`[5]`。
     - `anchor_tier` 是 `"High"`、`" high"`、`["high"]`。
     - `ts` 是 `12345` 之類非字串。
   - `_loop_ts_key(ts)` 對非字串的真值會 `ts.replace` 丟 AttributeError,不是回 None。
   - `_codeloop_ledger_events` 只驗 `head_sha`,不驗 `nodes` 和 `ts` 型別。
   - spec 說「讀不動時當成生效日之後」,沒說這包含型別錯,也沒有條款測 `ts` 為空、無時區、剛好等於生效日、非字串這幾種。
   - 剛好等於生效日按「早於才舊規則」會走新規則,但沒有任何條款釘它。
   - 引句:「是空的或讀不動時當成生效日之後(往擋的方向判,跟資安席那條一致)」
   - file: `scripts/lumos:22727-22730`、`scripts/lumos:80242-80244`。
severity: minor
   - blocking: 否。條款列舉不全,不是合約級,多數輸入落在手寫紀錄。

7. S7 與現況矛盾,而且「那一句」沒有字面可斷言。
   - spec 位置:做法第 2 點最後一個子項、S7。
   - 問題:spec 寫「維持現狀放行並印一句沒有驗」。但推送閘現況放行時印的是「有效留痕(passed@…,來源 …)」,不含沒有驗的字樣。
   - 「這個專案沒有審查帳,沒有驗」只出現在 `_codeloop_pass_verify`(記通過時),不在推送閘。所以這是新增輸出,不是「現狀」,而且與 S13「輸出與修改前逐字相同」的精神衝突。
   - S7 沒給字面,測試只能寫「含沒有驗」,實作者可以任選措辭。
   - 引句:「維持現狀放行並印一句沒有驗」
   - file: `scripts/lumos:80528`、`scripts/lumos:92282`。
severity: minor
   - blocking: 否。措辭與測試精度問題。

8. 沒有端到端條款釘住「寫入端」,簽名檔與簽核需求也沒列。
   - spec 位置:做法第 1 點、S1 到 S13、合約候選。
   - 問題:S1 到 S11 幾乎都是直接造紀錄再查推送閘。沒有條款要求 `code-loop pass --loop` 真的把 `loop` 與 `anchor_tier` 寫進本機紀錄檔與治理帳事件(含 light 提早放行那條路徑)。
   - 這個 repo 有前例:`scripts/test_lumos.py:70794` 記過「測試綠、功能死」,原因就是寫入端漏寫。
   - 全域開關預設遠期時,既有的 `t_codeloop_pass_then_check_passes` 也驗不到新語意。
   - 以下既有測試會被簽名變更碰到,spec 沒列要更新:
     - `scripts/test_lumos.py:158706` 與 `158711` 把 `_codeloop_pass_gate` 當兩元組解包,而做法第 1 點要求它多回一個值。
     - `scripts/test_lumos.py:170962` 對 `_codeloop_gov_log` 的輸出做逐位元組比對。spec 沒說 `anchor_tier` 為空時要省略還是寫 null。
   - S6 把「缺編號」與「缺定錨」兩種輸入塞同一個測試名。
   - S12 還漏了「`--loop` 定錨為 None」這個輸入,它與 S8 在記通過時的對應沒寫。
   - 引句:「的回傳要多帶定錨分級。」
   - file: `scripts/test_lumos.py:158706`、`scripts/test_lumos.py:170962`。
severity: minor
   - blocking: 否。測試列舉完整性,按規則是 minor。

9. 「專案有沒有審查帳」是用工作樹判,與推送閘綁被推送的 sha 與分支不同座標。
   - spec 位置:做法第 2 點最後一個子項。
   - 問題:`_codeloop_guard_verdict` 的紀錄以 `at_sha` 與 `branch` 綁被推送的 ref,而 `os.path.lexists` 看的是目前簽出那棵樹。
   - 簽出 Y 分支(那裡沒有 `docs/.canary-log.jsonl`)、推 X 分支時,「沒帶編號的 X 紀錄」會被當成「沒有審查帳」而放行。
   - 同檔的 `_codeloop_security_step` 用 `marker_sha` 與 `marker_branch` 判,有對座標的先例。spec 沒說要用哪一個。
   - file: `scripts/lumos:92113-92114`、`scripts/lumos:80526`。
severity: minor
   - blocking: 否。要先有生效日後沒帶編號的紀錄加上跨分支推送,現實發生率低。

**實務隱患鏡頭**
- 守衛面(放行條件):finding 1 到 3、5。
- 不可逆:無。多寫欄位加生效日,revert 即可;但 finding 1、2 會讓這個「可逆」在回退節的宣稱失效。
- 金流、對外送出、個資、權限:無。這個改動不碰這些。
- 效能與大檔案讀取:無新增。推送閘多做的是 `lexists` 一次和比對兩個欄位,不讀審查帳內容。
- 治理帳讀取:`_codeloop_read_from_ledger` 與 `_merge_side_ledger` 原本就整本讀約 20 MB,spec 沒加讀取。
- 治理帳欄位白名單與漂移守衛:grep 不到治理帳事件的欄位白名單。r1-intake 留給席位查的那一題,答案是目前沒有擋,多一個 `anchor_tier` 欄位不會被擋。

**逐條覆核結論**
- S2:與 S1 同路徑不同輸入,是變體,不算重複。
- S5 與 S8:兩條路徑都不同,各自有價值。
- S10 與 S3:S10 驗讀取端,S3 驗比對本身,不重複。
- 條款沒覆蓋的路徑:寫入端、`ts` 邊界、畸形欄位。

最嚴重的是 major:生效日環境變數行為沒定義(finding 1)、記通過那一步不受回退控制(finding 2)、擋下訊息的修法會走進死路(finding 3)。blocking 共 3 條,其餘 6 條是 minor、不 blocking。
