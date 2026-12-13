severity: major

**逐節結果**
- 白話、為什麼、WHY 四條、PRIOR-ART、RETIRE-IF、實測、用詞、不做、回退:已讀,除下列 finding 外無問題。
- 範圍 1 到 6:引用的函式、常數和欄位都存在,行為也與程式相符。涵蓋 `_situation_rule_cands_reach`、`_kill_measure_singles` 的兩道收手、`_choice_cov_dir` 與 `_choice_cov_prune`、`_GOV_FIELD_TYPES`。
- 依據來源:PIT 與 Stryker 兩個網址我實際讀過。PIT 頁面確實寫了「存活、沒有新測試覆蓋、覆蓋它的測試沒變就沿用」,也寫了該假設未證實。Stryker 頁面確實寫了「測試檔與被變異檔以外的變動偵測不到」。兩列依據都成立,無 finding。

**Findings**

1. 既有測試釘死的舊行為沒被列進要改的清單,而且其中一個「過期」案例會直接翻成相反結果。
   - spec 段落:〈範圍〉1、〈範圍〉3、〈範圍〉7。
   - 引句:「新寫回不再產生 `parent_via` 是 `no-reach`、`no-scope` 的事件;舊事件照舊讀、統計照舊印。」
   - 引句:「說明跟著改:`situation-rule --help`、手冊〈代碼審與推送〉選擇點那幾列、`choice-kill --help` 的時限說明;」
   - file: `scripts/test_lumos.py:159330` 的案例「覆蓋指紋對不上(過期)」,只把 `cov_sha` 改成 `"0"*16`,其餘欄位照抄真事件。事件的 `head_sha`、`new_sha` 和那支檔的內容都沒變。它現在斷言離開碼 2 且訊息含 `--reach-only`。
   - 照〈範圍〉1 的「程式那一半沒變」,這個案例會被判成沿用並寫成功,測試必紅。
   - file: `scripts/test_lumos.py:159352-159353`、`159385-159386` 斷言沒有覆蓋回指時寫成頂層、`parent_via` 是 `no-reach`。
   - file: `scripts/test_lumos.py:159477-159478`、`159506` 斷言沒有範圍候選時寫成頂層、`parent_via` 是 `no-scope`。
   - 這些案例屬於 `t_situation_rule_point_parent_from_reach`、`t_situation_rule_point_parent_csharp`。它們同時是舊計劃 S5、S7 的綁定測試。
   - file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活寫回成子條款_計劃.md:155` 與 `:157`,條款文字仍寫「覆蓋回指過期時…應 離開碼 2」和「應 寫成最後一條頂層條款、印『沒有可用的覆蓋回指』」。
   - 這份 spec 只說舊計劃「開頭加一段指到這份」。它沒說要改這些測試與舊條款,新舊計劃的綁定條款會互相矛盾。
   - file: `scripts/test_lumos.py:159634-159640` 的統計測試只讀舊事件,不受影響。
severity: major
   - blocking: 是,不改的話實作者按字面做完,綁定測試全紅,舊計劃條款與新行為互斥,誰是準則不明。

2. 還在講舊行為的說明文字和筆記沒被列入。
   - spec 段落:〈範圍〉7。
   - file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:186`,WHY 寫「沒有候選來源才寫頂層」,而規格閘正是 `lands_in`。
   - file: `skills/csharp-idioms/SKILL.md:619`,寫「範圍項沒有連到這支檔的家節點時沒有候選、寫成最後一條頂層條款」。
   - file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活寫回成子條款_計劃.md:32`、`:99`、`:108`、`:224` 的「照舊寫頂層」。
   - file: `scripts/lumos:93965`、`:93967`(`_CHOICE_PUSH_FIX`)與 `:92909`(choice-kill 收尾句)寫「父條款由工具自動帶…多條時用 --parent S<n> 指定」。沒有來源時不再自動帶,這句沒說要 `--parent none`。
   - file: `scripts/lumos:94658` 與 `:94681` 的 docstring 寫「沒有候選來源才寫頂層」。
   - file: `scripts/lumos:98218`、`:98225` 的 `--parent` 與 `--gap` help 只說「解不出唯一就擋下」與「要照舊寫成最後一條帶 --parent none」,與新行為不衝突。所以真正過期的是上面這幾處,不是 help。
severity: minor
   - blocking: 否,過期的是文字,不影響行為。

3. 〈範圍〉3 把現有的補救提示拿掉了,而那些提示被測試釘住。
   - 引句:「結尾教兩個出口:`--parent S<n>` 掛在某條底下、`--parent none` 明講寫成最後一條。」
   - file: `scripts/lumos:94687-94690` 現有訊息會教人「在計劃的範圍項補上這支檔的家節點連結」或「在條款定義行補上 [scope:N]」。
   - file: `scripts/test_lumos.py:159478` 與 `:159506` 釘住這兩句。
   - spec 只留兩個出口,按字面做會丟掉這個真正修根因的指引,並讓上述測試紅。
severity: minor
   - blocking: 否,實作者最多是少了一個提示,測試能抓到。

4. 兩個新帳欄位幾乎沒有讀者,RETIRE-IF 的第一條也無法從帳上算出來。
   - 引句:「回頭對照當時的候選清單,人選的那一條排在前 5 名以外的超過一半」
   - file: `scripts/lumos:87825-87838`(`_situation_rule_event_sub`)只記 `parent_listed` 布林,不記候選清單或名次。帳上不存在「當時的候選清單」。
   - file: `scripts/lumos:20222` 與 `:20229` 的 `gov --stats` 投影清單沒有 `parent_reach_stale` 與 `cov_seeded`,統計行不會顯示它們。
   - 另外 RETIRE-IF 拿 `cov_seeded > 0` 當「用了沿用」。但 `cov_seeded` 只數複製了幾份,包含改到那支測試檔的舊檔,那些舊檔永遠不會被取用,所以大於 0 不等於有沿用。
   - 〈範圍〉1 說 `parent_reach_stale` 只在「沒帶 `--parent` 自動帶成」時才記。帶了 `--parent` 時,`parent_listed` 與「不含」警告改用測試變動之前的回指算,卻沒有任何標記。
severity: minor
   - blocking: 否,撤除條件到時要靠人讀,不會做出壞系統。

5. 驗收條款 S12 照字面無法成立。
   - 引句:「當在實驗專案批 4b 的隔離複本把新測試加進既有的同步測試檔並提交、不帶 `--parent` 寫回 409 那一行時」
   - 引句:「當 Kotlin 複本提交那支測試後重跑 choice-kill 時 run 那筆 `cov_seeded` 應大於 0 而且 `cov_secs` 比整份重量的 3187 秒少一半以上」
   - 〈範圍〉5 的沿用只在舊資料夾有新版寫的 `lumos-cov-main` 標記檔時才成立,這也是 S9 自己列的案例。複本裡既有的快取是舊碼建的,沒有標記。步驟沒有要求「先用新碼跑一次 choice-kill 再加測試」,所以 `cov_seeded` 會是 0。
   - 〈範圍〉4 之後,新碼第一次跑最多只用一半時限(約 900 秒)量基準,`cov_secs` 本來就小於 1594。拿它跟 3187 秒比不出沿用的效益。
severity: minor
   - blocking: 否,驗收步驟的前置沒寫清楚,不影響實作本身。

**實務隱患**
- spec 自己列的幾類,我逐類核對過:
  - 守衛面、既有用法換行為、沿用快取的假設,都已寫明且與程式一致。
  - 符號連結與路徑:`_choice_cov_dir` 已走 `_note_audit_safe_dir`,spec 要求複製時不跟符號連結、檔名只收 24 位十六進位,足夠。
  - 金流、對外送出、不可逆:同意「已排除」。
- 並行風險:`choice-kill` 平行分片是各自子程序,都會呼叫 `_choice_cov_dir`,而且共用同一個資料夾。spec 只要求標記檔原子寫入,沒要求複製過程原子,也沒處理兩份同時複製。實際後果有限:`_KillCovBase.cached` 讀不出的檔會被刪掉重量,不會讀到壞資料。這條不列為 finding。

最嚴重 severity:major;blocking 共 1 條。
