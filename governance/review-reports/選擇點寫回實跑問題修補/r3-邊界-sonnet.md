severity: major

整份已逐節讀完,也對照 `scripts/lumos` 與 `scripts/test_lumos.py` 查過。S7 的算術我手算過,四組結果都成立。S2 的三個分數我實跑 `_rank_tokenize` 重算,0.647、0.48、0 和 S6 與 S7 同分都吻合。範圍 1 的五項判法、範圍 4 的收手訊息和 (c) 的剩餘時限邊界,也都推演過。

## Findings

### 1
severity: major
blocking: 是。照字面實作 S5 ④ 會寫出一支必紅的測試,而範圍 1 第一條「治理帳讀不出來」這一半的修法也沒有任何入口可以驗到。

〈預期值表〉S5 ④ 要求「治理帳讀不出來 → 離開碼 2、標準錯誤含「算不出來」、不含「沒有可用的覆蓋回指」」。這條走不到。

- 寫回流程的前段會先讀治理帳,讀不出來就擋下。`_situation_rule_point_check` 在 `scripts/lumos:94725` 先呼叫 `_situation_rule_point_done`(`scripts/lumos:94523`),再進 `_situation_rule_point_pick`(`scripts/lumos:94708`)。
- `_situation_rule_point_done` 在 `scripts/lumos:94528` 印的是「治理帳讀不出來(…)——先修帳再重跑;計劃沒動」並回 2。這句是「讀不出來」,不含「算不出來」。
- 所以 `_situation_rule_point_seg`(`scripts/lumos:94542`)裡 `out["why"]="治理帳讀不出來"` 的那條分支,在正常流程走不到,`_situation_rule_cands_reach` 也不會因它回 `bad`。
- 範圍 1 第一條的前提是治理帳讀不出來時,現在會被當成沒有覆蓋回指。這個前提不成立。真正會發生「有 `info.why` 卻被判成 `none`」的只有守的測試算不出來:`ent` 先填好、`r` 是 `None`、`why` 後設,現行 `r is None` 排在 `info.why` 之前。
- 〈驗收條款〉沒有任何一條驗這個真正會發生的入口。

引句:「帳上沒有這一行的覆蓋回指:帳或守的測試算不出來(`info` 帶原因)時回 `bad`、照實講原因」
引句:「把治理帳換成讀不出來的內容(帶 `--gap`)」

建議把 S5 ④ 的夾具改成讓 `_choice_guard` 回失敗,且帳上沒有該行的 reach 事件。治理帳壞掉那一案改驗既有訊息「治理帳讀不出來」,並說明它在 `point_done` 就擋下。

### 2
severity: minor
blocking: 否。讀樹失敗或逾時時照「變了」處理,結果是安全的,只是文件宣稱與程式不符。

範圍 1 說兩個提交都用 `_choice_tree_oids` 讀、並帶時限。程式對不上這個說法,而且 `_situation_rule_cands_reach` 的簽名也沒有放時限的位置。

- `_choice_tree_oids`(`scripts/lumos:90485`)只有在 at_sha 不是完整提交編號時才用 `deadline`。完整提交編號走 `_drift_list`(`scripts/lumos:68337`),`_drift_list` 沒有 timeout 參數,最後落在 `_nodehome_list` 的預設 20 秒。
- ③ 的 head_sha 與現在的 HEAD 都是完整提交編號,所以 `deadline` 不起作用,最壞是 2 × 20 秒。
- 規格列的新增參數只有「repo 根、被讀的提交、這一行」三個,沒有 deadline。

引句:「兩個提交的物件編號都用覆蓋指紋讀端既有的 `_choice_tree_oids` 讀、帶時限(`deadline`,沿用這條路既有的 `_CHOICE_CLI_SCAN_TIMEOUT`)」

建議寫明實際上限是每棵樹 20 秒,或改走能帶時限的讀法。另外 head_sha 讀不到時,是「讀樹失敗就算變了」,規格要講清楚。

### 3
severity: minor
blocking: 否。只影響提示文字對不對,不影響寫回結果。

範圍 4 的收手訊息把「覆蓋資料檔數」當成「量到幾支」。這會在兩種輸入下印出錯的話。

- 已量但沒有覆蓋資料檔的測試,在 `_KillCovBase.after`/`red_rerun`(`scripts/lumos:32307` 一帶)裡不會進 `cb.got`。包括基準紅,以及「覆蓋資料沒產出」。這些測試已進 `measured` 與 `baselines`,而且不寫續跑快取,下次仍要重量。
- 前幾支剛好是這類測試時,A 會是 0。訊息就會說「時限連一支都量不完、調大 `--max-seconds`」,但真因是基準紅。
- 這類測試也算在「還差 C 支」裡,但它們永遠不會被補上。
- 覆蓋斷路後(`cb.tripped`)不再掛覆蓋,`got` 不再增加,訊息仍說「再跑一次會接著量」。
- 只要 `self.cache` 不是 `None`,`partial` 就會傳進去,但 `_cache_path` 是逐支測試判的:測試所在檔算不出來(`sig` 為不明)就回 `None`。例如 `blob_of` 整批是不明時,量到的全放在 scratch,不會進快取,訊息卻說已量的留在續跑快取 24 小時內有效。
- 「沒傳 `partial`」與「新量 0 支」兩條同時成立時,規格沒說以哪句為準。兩句都不含「接著量」,所以不會印出矛盾,這只是定義缺口。

引句:「支數從它自己手上的覆蓋資料數(這次要量的清單裡現在有覆蓋資料的、沒有的),不改 `_kill_measure_singles`」

建議 A 改用「這次新跑完、基準已記的支數」。C 排除已知不可能量成的(基準紅、名稱檢查沒過、快取路徑為 `None`)。覆蓋斷路時不印「接著量」。

### 4
severity: minor
blocking: 否。同一提交對不上時,規格已一律判成「變了」,方向是安全的,只是理由寫錯。

〈用詞〉第 ④ 項與〈依據來源〉第一列都說,同一個提交上指紋對不上「只可能是」工具腳本換版。這句不成立。

指紋第一項是守的測試雜湊。它由 `_choice_guard(rr, rng, head)` 依範圍 `rng` 算出測試集合。量測時的範圍與現在讀的範圍不同時(比如 `--diff` 給法不同,或遠端起點動了),同一個提交上守的測試集合也會不同,指紋照樣對不上。

引句:「同一個提交上指紋還對不上,只可能是工具自己的覆蓋初始化腳本換過版本,不是測試變動」

建議改成「同一個提交上對不上時,原因可能是腳本換版或範圍不同,一律照『變了』處理」。〈依據來源〉那一列同步改。

### 5
severity: minor
blocking: 否。多出的是一個出口寫錯,另一個出口 `--parent none` 仍可用。

範圍 3 的訊息固定在結尾教兩個出口。可列的頂層條款是 0 條時就不成立:計劃的頂層條款全是表格列,或驗收條款節是空的。

- 此時清單一條都不印,「一條都沒有時不印清單」已定義。
- 結尾卻仍教人用 `--parent S<n>`,而這個出口根本不存在。
- 同樣的缺口也出現在 ok 或 stale 的候選清單:那兩份沒有過父條款合格檢查,表格列條款可能被列出來,人照敲會被擋。「列出來的每一條帶 `--parent` 都插得進去」只對沒有來源的清單成立。

引句:「結尾教兩個出口:`--parent S<n>` 掛在某條底下、`--parent none` 明講寫成最後一條」

建議可列為 0 條時只教 `--parent none`,並加一句「這份計劃沒有可當父條款的頂層條款」。候選清單裡不合格的父條款要不要標記,明講取捨。

限量顯示逐點推演過,定義完整且和 S3 吻合:

| 候選條數 | 印出內容 |
|---|---|
| 0 | 不印清單 |
| 1 | 只有 1 行帶文字 |
| 5 | 5 行帶文字,沒有「其餘」行 |
| 6 | 「其餘 1 條」 |
| 35 | 30 個編號,沒有「…另 M 條」 |
| 36 | 30 個編號加「…另 1 條」 |
| 37 | 與 S3 的「其餘 32 條」、「…另 2 條」一致 |

### 6
severity: minor
blocking: 否。只有手改或損壞的帳才會碰到。

〈用詞〉③ 說 `head_sha` 要符合 `_FULL_SHA_RE`。帳上 reach 事件的型別表 `_CHOICE_REACH_TYPES`(`scripts/lumos:91154`)沒有驗 `head_sha` 的型別。

- `head_sha` 是 `null` 或數字時,對它做正則比對會丟 `TypeError`。
- 規格只寫「算排序出例外時退回照條款號」。算候選出例外時,只有 `--parent none` 那一路定義為記 `bad`,沒帶 `--parent` 那一路沒定義,可能直接崩潰。
- S1 ⑥ 只驗「拿掉 `head_sha`」,沒驗「型別不對」。

引句:「它的 `head_sha` 是完整提交編號(照既有的 `_FULL_SHA_RE`,40 或 64 位十六進位)而且那個提交讀得到」

建議 ③ 加上「是字串」;整個候選計算出例外時,兩條路都統一回 `bad`。

## 各項檢視

**(a)「程式那一半沒變」五項**
- 量測提交被回收:`ls-tree` 失敗,`_drift_list` 回 `None`,算「變了」。
- 檔案改過名:帳上以 (檔, 行指紋) 為鍵,改名後沒有舊 reach 事件,走「沒有覆蓋回指」。
- 量測提交就是現在的提交:算「變了」。
- 讀樹逾時:走 `None`,算「變了」。見 finding 2。
- 被讀版本不是 HEAD:`situation-rule` 的 `_situation_rule_point_target` 強制被讀版本等於 HEAD,所以這個組合走不到。
- `stale` 的三種情況:
  - 候選是空的:印既有的「都不在這份計劃」那句。
  - 候選只有一條:一律擋下,不自動帶。
  - 經過的條款都在別份計劃:印既有那句。
- 另有一個缺口:五項裡的 ⑤ 沒寫「兩邊都不是 `None`」。實務上被讀版本的檔不會缺,所以沒有實害。

**(c) `_choice_cov_partial`**
- 剩下時限 R 是 0 時,門檻是 0,之後 `remaining()` 為負,回假。
- R 是負數時,R/2 大於 R,`remaining()` 隨時間更負,恆為假。
- 剛好用掉一半時,嚴格大於,回假。
- 已讀,無 finding。

**(e) 夾具能不能做出來**
- S1 的夾具(提交測試檔註解、在正式檔檔尾加註、改帳上的 `new_sha` 或 `cov_sha`)在既有夾具上都做得到。`_sub_cov_sha` 與 `_sub_inproc` 的寫法已有先例。
- S5 ④ 做不出來,見 finding 1。
- S7 的假時鐘夾具能照 `t_choice_kill_merge_budget_edge` 做。
- S8 的夾具可行。`_measure` 後段的分析會用到 `cb.shape`、`variant`、`got`,假物件要補齊。S8 ④ 在 `_analyze` 的時間判斷就返回,不碰檔案。
- 範圍 6 列的三支舊測試與實際相符。`t_situation_rule_point_gap_kotlin` 已全帶 `--parent none`,不受影響。
- `t_situation_rule_point_parent_csharp` 恰好有兩個無來源案要改。
- 「覆蓋指紋對不上(過期)」那一案在任何提交之前執行,量測提交等於 HEAD,新規則仍判「變了」,舊測試期望可以保留。

**範圍 2、5 與其餘節**
- 範圍 2(排序):S2 實算吻合。
- 範圍 5(choice-points 提示):`_choice_range` 回的被讀版本與 HEAD 的比較沒有歧義。
- 回退、實務隱患、依據來源:已讀,無 finding。
- 〈審計修正紀錄〉r2 折入的段落:除上述各條外,沒有新增矛盾。

**實務隱患鏡頭**
- 守衛面:本次擋下變嚴。被擋後補 `--parent none` 的繞路,規格已誠實寫進隱患,並靠 `parent_cands` 留痕,不再追加。
- 時限與資源:partial 讓量基準佔掉約一半時限(finding 3、2)。多個平台與平行分片的重複量測,規格已承認。
- 輸入與解析:`head_sha` 型別見 finding 6。
- 金流、對外送出、不可逆:無。規格已寫排除理由,我讀完沒有異議。

**固定席節點**
- `Systems/guard-kill` 的 `★INVARIANT★` guard kill rc 優先序、與 `--json` 純度:不影響。這份只改 `_kill_measure_singles` 的量基準收手與 `_KillPrep._measure` 的提示,沒碰 `cmd_guard_kill` 的 rc 判定與 JSON 輸出。新增的訊息走標準錯誤,和 JSON 純度合約不衝突。
- `Systems/規格閘`:不影響。這份只改選擇點寫回的父條款判法,不改規格閘本身的判門條款。

最嚴重 severity:major。blocking 共 1 條(finding 1)。
