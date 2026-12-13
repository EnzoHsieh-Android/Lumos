severity: major

我逐節讀完 r3-snapshot.md,並對照 `scripts/lumos`、`scripts/test_lumos.py`、`skills/` 與 `Systems/`。範圍 6 的清單大致齊,但有一支既有測試會翻紅卻沒列,S5 的第④案也無法照字面成立。

**固定席節點**
- `Systems/規格閘`:沒有合約行,這份設計不破壞它宣稱的行為。父條款候選那條 WHY 在 `Systems/規格閘.md:186`,範圍 6 已列要改。
- `Systems/guard-kill` 的 `★INVARIANT★` rc 優先序:不影響。改動只動 `_kill_measure_singles` 的收手判斷與 `_KillPrep._measure` 多印的標準錯誤行,沒碰 guard kill 的 rc 判定。
- `Systems/guard-kill` 的 `★INVARIANT★` --json 純度:不影響。新增的提示都走標準錯誤,不進標準輸出。

1.
severity: major
blocking: 是。照字面寫 S5 第④案,測試不是紅就是驗不到新碼,實作者會被卡住或做出空殼測試。
- S5 條款與預期值表 S5 列的第④案是「把治理帳換成讀不出來的內容(帶 `--gap`)」,預期離開碼 2 且訊息含「算不出來」。範圍 1 第一條也寫「帳或守的測試算不出來時回 `bad`」。兩處在 CLI 路徑上都做不出來。
- 帳壞時,`_situation_rule_point_check` 在決定父條款之前會先呼叫 `_situation_rule_point_done`,它讀帳失敗就直接印「治理帳讀不出來(…)——先修帳再重跑」並回 2。這句不含「算不出來」。
  - file: `scripts/lumos:94742` 呼叫處。
  - file: `scripts/lumos:94523` 定義。
  - file: `scripts/lumos:94470` 回報帳壞。
- 「換成讀不出來的內容」(例如亂碼行)在 `_gov_vc_gate_events` 只會被當壞行跳過,不算帳壞。它只在路徑是符號連結、檔不可讀這類情況回錯。
  - file: `scripts/lumos:25717`。
- 結果:亂碼內容走到的是 `none`(「帳上沒有這一行的覆蓋回指」),會被擋成「沒有可用的覆蓋回指」,正好違反④的預期。符號連結內容則被 `_situation_rule_point_done` 先攔下,範圍 1 新加的「帳讀不出來回 `bad`」那一支在 CLI 上是死碼。
- 引句:「當治理帳讀不出來時 應 離開碼 2 而且訊息講的是算不出來的原因、不是「沒有可用的覆蓋回指」」這句的字面是 S5 條款。逐字引句改用另一段(原文有「」)。
引句:`④把治理帳換成讀不出來的內容(帶 `--gap`)`
- 該改的地方:S5 與預期值表的第④案要改成單元層直接呼叫 `_situation_rule_point_parent`(餵 `info["why"]`),或改寫預期字樣為「治理帳讀不出來」。

2.
severity: major
blocking: 是。改完排序後,既有測試 `t_situation_rule_point_parent_csharp` 會在 CI 翻紅,範圍 6 只列了它的兩個沒有範圍候選案。
- 範圍 6 的「既有測試改期望(三支)」只提到該測試的兩個沒有範圍候選案。
- 它還有一案斷言候選照條款號排序:兩條候選 S2、S5,要求「S2 在前」。
  - file: `scripts/test_lumos.py:159499` 到 `159500`:`err.index("S2(範圍第 1 項)") < err.index("S5(範圍第 1 項)")`。
- 這個斷言和範圍 2 的「照文字相似度排、同分才照條款號」互斥。
- 我用 `_rank_tokenize` 加 NFKC 離線算:條款文字 `_SUB_C`「當使用者連續輸入,搜尋結果 應 只顯示最後一次查詢的結果」對 S5「當使用者開啟頁面,系統 應 顯示標題」的 Dice 是 0.303,對 S2「當沒有結果,系統 應 顯示空狀態」是 0.194。S5 排第 1,該斷言必紅。
- 引句:「`t_situation_rule_point_parent_csharp` 的兩個沒有範圍候選案改成離開碼 2,補救提示的字樣斷言從標準輸出改到標準錯誤。」
- 該改的地方:補上第三處期望,把該案的順序斷言改成 S5 在 S2 前。

3.
severity: minor
blocking: 否。只缺一道型別守衛測試,不會做出錯的行為。
- 範圍 1 要把新帳欄 `parent_cands` 登記進 `_GOV_FIELD_TYPES`,但範圍 6 說「`gov --stats` 那支測試不動」,沒有任何測試守「`parent_cands` 型別不對時整行被讀帳跳過」。
- 這個型別表現有的做法是每個欄位各一個壞型別案例。
  - file: `scripts/test_lumos.py:141697` 的 `t_gov_situation_field_types`,現有 `parent_via`、`parent_listed`、`gap_pending` 各一案。
- 新欄位沒有同款案例,型別表那一行拿掉也沒有測試會紅。
- 其餘接線(讀寫兩端)都列齊,且 `parent_cands` 靠 `**pick` 展開自動進 meta,不需另列。
  - file: `scripts/lumos:20131` 型別表字串組。
  - file: `scripts/lumos:20222` `gov --stats` 帶出欄位。
  - file: `scripts/lumos:87824` 事件寫入。
  - file: `scripts/lumos:94853` pick 展開。

4.
severity: minor
blocking: 否。只影響提示字樣是否準確。
- 〈用詞〉「程式那一半沒變」五項都不涉及「現在的指紋算得出來嗎」。
- 但 `_choice_reach_valid` 在現在的指紋是 `None`(測試所在檔查不到、被標未知)時也判無效。
  - file: `scripts/lumos` 的 `_choice_reach_valid`。
- 這種情況五項照樣可能全成立,於是走 `stale`,訊息卻宣稱「守的測試變動之前量的」。這句話在此不成立。⚠ 我沒有造出具體案例實跑,是讀 `_choice_reach_valid` 與 `_choice_seg_fill` 推出來的。
- 引句:「現在算出的值跟帳上不同就是**過期**。」

5.
severity: minor
blocking: 否。只是文件與撤除條件的精度。
- 範圍 6 列了測試期望,沒列測試的說明字串與註解。改完後下列文字會講舊行為。
  - file: `scripts/test_lumos.py:159429` 起 `t_situation_rule_point_parent_csharp` 的 docstring:「沒有範圍項連到家就寫頂層」。
  - file: `scripts/test_lumos.py:159297` 起 `t_situation_rule_point_parent_from_reach` 的 docstring:「沒有覆蓋回指或沒有條款經過寫頂層」。
  - file: `scripts/test_lumos.py:158926` 起 `t_situation_rule_point` 的 `point()` 註解:「沒開覆蓋 → 照舊寫成最後一條頂層」。
- RETIRE-IF 把「量不完繼續量」的觀察點寫成「`cov_secs` 接近總時限的一半」,但門檻是「進入量基準當下剩下的時限」的一半。進入前已經花了合批編譯預算(上限 `--max-seconds` 的 25%),所以 `cov_secs` 與總時限的比例不是一半,觀察條件對不上。
  - file: `scripts/lumos:91819`。
- 引句:「看法:run 那筆 `cov_secs` 接近總時限的一半,同時 `cov_cached` 少於守的測試數」。

6.
severity: minor
blocking: 否。只影響 S12 驗證時要不要去猜路徑。
- S12 要人數「續跑快取的覆蓋資料檔」,但全文沒寫目錄在哪、數什麼副檔名。
- 實際是 `<repo>/.lumos/note-audit/choice-cov/<程式內容指紋>/*.exec`。
  - file: `scripts/lumos:91088`。
  - file: `scripts/lumos:31523`。
- 預期值表寫了 `.exec`,條款本文只寫「覆蓋資料檔」。
- 引句:「續跑快取的覆蓋資料檔多於 2 支」。

**你要我特別查的幾項**

(a) 清單齊不齊
- 講舊行為的字,除上面第 2、5 條,範圍 6 都有列到:`scripts/lumos:94683` 到 `94690`、`98217`、`98225`、`97416`、`92909`、`93965`、`93967`、`94599`、`94657`、`71`(guard-kill)、`Systems/規格閘.md:186`,以及 06 手冊的 24、26 列、`lumos-code-loop` 與 `csharp-idioms:619`。
- `no-reach`、`no-scope` 在程式裡只在 `scripts/lumos:19602` 的統計(舊事件照讀)與 `94686`、`94689`(要改)出現。
- 測試裡寫 `no-reach`、`no-scope` 的是 `159352`、`159385`、`159478`、`159506`、`159637`、`159639`。前四處是要改的期望,後兩處是統計夾具,不動。
- `_kill_measure_singles` 的簽名在測試裡沒有被替換或直呼的地方,多一個預設參數不會翻紅既有測試。
- `choice-points` 的既有測試的 `--diff` 右端都是 HEAD(例如 `157719`、`158826`),新提示不會讓它們翻紅。

(b) `parent_cands` 接線
- 寫入、型別表、統計帶出清單、事件讀取端都列齊。只缺第 3 條的型別守衛測試。

(c) 舊計劃的條款綁定
- 舊計劃只加指路段,條款定義行與預期值表不改,所以條款指紋與簽核不過期。
- 新測試期望(離開碼 2)和舊計劃 S5、S7 條款本文的字面(寫成最後一條頂層)從此相反,而 `spec-trace` 只看綁定存在,不會報。
- 這是範圍 6 明講的取代,只靠一段指路文字記錄,機械上沒有任何訊號。這屬於已知取捨,不列為 finding。

(d) S12 三步
- 三步都跑得起來,但第 1 條的第④案(S5)與第 6 條(路徑未寫)除外。
- `--reach-only` 與 `--max-seconds` 旗標都存在。
  - file: `scripts/lumos:98235`。
  - file: `scripts/lumos:98240`。

**其他驗算**
- S7 預期值表五種輸入我用假時鐘逐步推演,結果與表一致。
- S2 預期值表的 Dice 係數(0.647、0.48、0)與全形 `４０９` 經 NFKC 後與半形同分(1.0)都重算過。

**實務隱患鏡頭**
- 守衛變嚴後 AI 補 `--parent none`:計劃已寫並由 `parent_cands` 留痕,無新增。
- 資源與時間:一支測試掛住可超過「一半」門檻,計劃已寫。
- 資安與對外呼叫:沒有新輸入面。候選清單印的條款文字沿用既有的 `_scope_show` 路徑。無。
- 併發:不動帳的寫入方式。無。
- 回退相容:`_GOV_FIELD_TYPES` 只驗認得的欄位(`scripts/lumos:20140`),舊版讀得動新欄位,計劃的說法成立。

最嚴重 severity:major,blocking 共 2 條(第 1、2 條)。
