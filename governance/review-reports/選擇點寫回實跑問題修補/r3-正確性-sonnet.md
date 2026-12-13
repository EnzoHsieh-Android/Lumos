severity: major

整份設計已逐節讀完,也對照了現有程式。S2、S7 的預期值和我實算的一致,C# 的候選判斷和既有程式接得上。只有一處照字面做會寫出必紅的測試(發現 1),其餘是規格交代不夠(發現 2 到 7)。

**固定席節點**
- 〈Systems/規格閘〉:不影響。設計只改父條款候選的判法、排序和擋下,寫回後的殺傷力驗證、同意紀錄、需求缺口那一道都沒動。
- 〈Systems/guard-kill〉兩條合約:不影響。
  - 它們管 guard kill 的離開碼優先序和 `--json` 輸出。
  - 設計只在 `_kill_measure_singles` 多一個選用參數 `partial`,不給時行為一字不改。
  - 它也沒碰 guard kill 的離開碼或 JSON 輸出。

**各節狀態**
- 〈白話〉〈為什麼〉〈實測〉〈用詞〉:已讀,除下列發現外無 finding。
- 〈範圍〉2、3、5、6:已讀,除發現 3、5 外無 finding。
- 〈不做〉:發現 6。
- 〈回退〉〈實務隱患〉〈依據來源〉〈審計修正紀錄〉:已讀,無 finding。
- 〈預期值表〉S1、S3、S4、S6、S7、S11:已讀,除發現 1(對 S5)和發現 4(對 S1 ④)外無 finding。S1 十案的判斷順序與兩支候選函式現況接得上,九個案之間也沒有打架。

**實務隱患鏡頭**
- 資安與個資:無。只改計劃筆記的寫回判法與本機快取,不碰登入、權限、付款、個資、上傳或對外呼叫。
- 並發與資源:無新增。快取沿用既有的原子寫入;「一支測試掛住會超過一半時限」設計已寫進〈實務隱患〉。
- 回滾與相容:無新增。`parent_cands` 是追加欄位,型別表只驗認得的欄位,舊版不讀也不擋。
- 無人看顧流程:有。`--parent none` 是被擋下後最省事的出路。設計已寫進〈實務隱患〉並靠帳上欄位事後抽查,我沒有更多要補。

1. 
severity: major
blocking: 是。S5 ④ 照字面做會寫出一支必紅的測試,而且〈範圍〉1 第一條「帳讀不出來」的新判斷順序在命令路徑上測不到。
- 位置:〈預期值表〉S5 ④,連帶〈範圍〉1 第一條。
- 引句:「④把治理帳換成讀不出來的內容(帶 `--gap`)」
- 問題:
  - 預期值要求標準錯誤含「算不出來」。
  - 實際上 `situation-rule --point` 的檢查順序是:定位 → 計劃 → 旗標 → 冪等(`_situation_rule_point_done`)→ 工作目錄乾淨 → 才輪到 `_situation_rule_point_pick`。
  - 帳讀不出來(符號連結、路徑不合)在冪等那一步就擋下,印的是「治理帳讀不出來(…)——先修帳再重跑;計劃沒動」,不含「算不出來」。
- 我實跑確認:把 `docs/.governance-log.jsonl` 做成符號連結後呼叫 `_situation_rule_point_done`,回 rc 2,訊息就是「治理帳讀不出來(…)」。
- 還有一個內容不是壞掉的情況:`_gov_vc_gate_events` 會跳過壞行、回空清單,不報錯。所以「換成讀不出來的內容」只有符號連結這類路徑問題才擋得下。
- 後果:
  - 〈範圍〉1 說「現在這種情況會被當成『沒有覆蓋回指』」,在命令層不會發生。
  - `info["why"]` 在 `r` 是 None 時,實際只有「守的測試算不出來」(`_choice_guard` 失敗)走得到。
  - 預期值要改成「治理帳讀不出來」。想驗新順序,得改成直接呼叫候選函式的單元案,或造出守的測試算不出來的夾具。
- file: `scripts/lumos:94452` 的 `_situation_rule_point_check`(`_situation_rule_point_done` 在 `_situation_rule_point_pick` 之前);`scripts/lumos:94562`(`_situation_rule_point_seg` 那條「治理帳讀不出來」只在兩次讀帳之間帳才壞掉時走得到)。

2. 
severity: minor
blocking: 否。實作者看得出要補參數,不會做出錯誤行為。
- 位置:〈範圍〉1 與〈範圍〉2。
- 引句:「`_situation_rule_point_parent` 多收 repo 根與被讀的提交、由 `_situation_rule_point_pick` 傳進來」
- 問題:
  - 排序和「可列頂層條款」都要新條款的文字,也就是 `_situation_rule_rank(text, cands, clause)` 的 `clause`。
  - 但 `_situation_rule_point_pick(env, rr, head, x, prel, text, opts, existing)`、`_situation_rule_point_parent` 和 `_situation_rule_parent_auto` 都沒有這個參數。
  - `opts` 只有 `parent`、`gap`、`branch`、`diff`,`clause` 只在 `_situation_rule_point_check` 手上。
  - 〈範圍〉1 只列了 repo 根和被讀的提交,沒說要把 `clause` 一路傳下去。
- file: `scripts/lumos:94708` 的 `_situation_rule_point_pick`、`scripts/lumos:94654` 的 `_situation_rule_point_parent`。

3. 
severity: minor
blocking: 否。只影響 Kotlin 沒候選來源時印哪一句補救。
- 位置:〈範圍〉3。
- 引句:「覆蓋回指是「沒有條款經過」時不印這句:量過了,結果就是沒有」
- 問題:
  - Kotlin 這兩種情況的候選狀態都是 `none`(`parent_cands` 也都記 `none`)。
  - 要不要印「先跑 `--reach-only`」那句,得靠第三個東西區分。
  - 〈用詞〉的候選狀態沒有 `no-reach` 之類的分法,`_situation_rule_parent_auto(st, pairs, extra, scope, show)` 現在只拿到原因字串 `extra`。
  - 規格沒說靠什麼分,實作者要自己選(比對字串或加狀態)。選錯會讓 S5 ①②、S1 ② 一案多一句、一案少一句。
- file: `scripts/lumos:94597` 的 `_situation_rule_cands_reach`(兩個 `none` 的原因字串不同,狀態相同)。

4. 
severity: minor
blocking: 否。是夾具怎麼造沒寫清楚。
- 位置:〈預期值表〉S1 ④。
- 引句:「④同①之後再提交一次、在那支正式檔檔尾加一行註解」
- 問題:既有夾具用假 ast-grep,按「檔內容的雜湊」查命中。檔尾加一行註解後雜湊變了,假 ast-grep 認不得,`situation-rule --point` 會先擋在「不是這次範圍裡有選擇點的改到的行」,訊息不含 `--reach-only`。要用既有的 `_ckcc_more_src(fake, src2)` 把新內容登記進假 ast-grep,預期值表沒提。
- file: `scripts/test_lumos.py:167343` 的 `_ckcc_more_src`。

5. 
severity: minor
blocking: 否。只影響次要的時限描述和量不完時的訊息。
- 位置:〈範圍〉1 第一條與〈範圍〉4 第四條。
- 引句:「兩個提交的物件編號都用覆蓋指紋讀端既有的 `_choice_tree_oids` 讀、帶時限(`deadline`,沿用這條路既有的 `_CHOICE_CLI_SCAN_TIMEOUT`)」
- 問題 A(時限):
  - `_choice_tree_oids` 遇到完整提交編號,走 `_drift_list`,那一支不收 `deadline`,用 `_nodehome_list` 預設逾時。
  - 帶時限的只有非完整編號那條支路。這份新增判斷讀的恰好是完整編號,所以「帶時限」不成立。
- 問題 B(量不完的訊息):
  - 〈範圍〉4 第四條的「還差 C 支」等於這次要量的清單減去 `cb.got` 有資料的支數。
  - 跑完但紅、覆蓋資料沒產出、被斷路的測試不會進 `got`,下次重跑也永遠補不進去,卻被算進「還差」、被說成「再跑一次會接著量」。
  - 同樣,第一支跑完但沒產出覆蓋資料、第二支被 `partial` 擋下時,「連一支都量不完(第一支含編譯)」的原因就講錯了。
- file: `scripts/lumos:90485` 的 `_choice_tree_oids`、`scripts/lumos:32308` 附近 `_KillCovBase` 的 `take`(沒產出時不進 `got`)與 `settle`。

6. 
severity: minor
blocking: 否。文件交叉引用不實。
- 位置:〈不做〉第三條。
- 引句:「多一種訊號多一個要調的權重。回頭條件併在上面的 REVISIT。」
- 問題:上面兩條 REVISIT 一條講量基準那三個數字,一條講沿用快取。RETIRE-IF 的排序那條只看「正解排前 5 名以外是否過半」,也沒有「何時加入子條款文字或測試名訊號」的回頭條件。所謂併在 REVISIT 的條件實際不存在。

7. 
severity: minor
blocking: 否。措辭不精確,實作者依〈範圍〉3 的規則就不會做錯。
- 位置:〈範圍〉1 最後一條。
- 引句:「算候選出例外時記 `bad`、照樣寫成最後一條」
- 問題:「照樣寫成最後一條」只在帶 `--parent none` 時成立。帶 `--parent S<n>` 時寫成那條底下的子條款,沒帶 `--parent` 時 `bad` 會擋下。另外 `_situation_rule_cands_reach` 現在沒有 try/except,這句只有加上才成立。

最嚴重 severity:major,blocking 共 1 條。
