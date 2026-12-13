severity: minor

## 四問

**1. 分層與依賴方向:大致對齊。**
- 跨塊呼叫有先例。
  - 人裁寫回那一塊已經在呼叫選擇點量測那一塊的函式。`_situation_rule_point_seg` 在 `scripts/lumos:94536` 以後直接呼叫 `_choice_ledger_aux`、`_choice_range`、`_choice_guard`、`_choice_seg_fill`。所以新增 `_choice_tree_oids` 呼叫(定義在 `scripts/lumos:90485`)不算新的跨層。
  - 切詞也有先例。`_rank_tokenize` 在檢索層以外已被 `scripts/lumos:24727`(A 的切詞清洗)和 `scripts/lumos:33928` 重用。
- `_situation_rule_rank` 放在人裁寫回那一塊,被 `_situation_rule_parent_auto` 呼叫,方向跟 `_situation_rule_point_parent` 呼叫 `_situation_rule_parent_auto`(`scripts/lumos:94654`、`94680`)一致。
- `partial` 傳進 `_kill_measure_singles` 的接法對齊。`_KillPrep._measure` 本來就是帶著 `wrap`、`after` 呼叫它(`scripts/lumos:31535`)。
- 有一處不對齊,見條目 1:新判法的 git 讀取放進了本來不做 I/O 的候選函式。

**2. 命名與錯誤處理:對齊。**
- 命名跟鄰居同一個詞根。
  - `_SR_CAND_FULL`、`_SR_CAND_IDS` 跟 `_SR_CAND_LABELS`、`_SR_PARENT_SHOW`(`scripts/lumos:87493`、`87494`)同一組。
  - `_choice_cov_partial`、`_CHOICE_COV_PARTIAL_FRAC` 跟 `_CHOICE_COV_INIT_VER`(`scripts/lumos:90801`)、`_choice_cov_sha_fn` 同一組。
  - `parent_cands` 跟 `parent_via`、`parent_listed` 同一組。登記處 `_GOV_FIELD_TYPES`(`scripts/lumos:20131`)就是 `parent_via` 那一行。
- 狀態字串 `stale` 跟現有的 `ok`、`none`、`no-clause`、`truncated`、`bad`(`scripts/lumos:94597` 一帶)是同一種英文短字串。
- 沒有來源時擋下,走 `_situation_rule_say`:標準錯誤、開頭「擋下:」、回 2(`scripts/lumos:87442`)。
- `_measure` 的「⚠」走標準錯誤,跟 `scripts/lumos:31533` 同款。
- `choice-points` 的「提醒:」走標準錯誤,跟 `scripts/lumos:89765` 同款。

**3. 第二種做法:大致沒有。**
- 切詞借 `_rank_tokenize`,NFKC 只加在呼叫前。NFKC 在 repo 裡已有先例(`scripts/lumos:13971`、`15087`、`33158`)。
- Dice 是新算法,但 repo 裡沒有共用的相似度函式可借。Jaccard 兩處都內嵌在函式裡(`scripts/lumos:27338`、`33854`)。計劃〈範圍〉2 已交代,不算第二套。
- `partial` 回呼和 `wrap`、`after` 是同一種擴充法。預設 `None` 時行為不變,跟 `wrap`、`after` 的「都不給時行為同原本」一樣。
- 限量顯示是分兩層,跟既有的單層上限做法不完全同形,見條目 3。

**4. 落點:大致合理。**
- `Systems/規格閘.md` 324 行,責任欄已列人裁寫回、choice-points、choice-kill 準備物件和 reach 記帳。`Systems/guard-kill.md` 213 行,第 71 行已有 `_kill_measure_singles` 的那一條 WHY。兩篇都管 `scripts/lumos` 一支檔。
- 不需要另開一篇。這份計劃新增的東西大多落在這兩篇已寫進責任欄的範圍。
- 有一處歸屬要拆開,見條目 2。

## 不對齊清單

1.
severity: minor
blocking: 否
引句:「`_situation_rule_cands_reach` 多收三個選用的具名參數(repo 根、被讀的提交、這一行;都不給時行為跟現在一樣」
說明:兩支候選函式現在都不讀 git。`_situation_rule_cands_reach(info, prel, text)` 只看帳與計劃文字(`scripts/lumos:94597`)。`_situation_rule_cands_scope` 也不讀 git。
- 鄰居的做法是 git 與帳的 I/O 全做在 `_situation_rule_point_seg`,算好放進 `info`(`scripts/lumos:94536`),候選函式與需求缺口那一道(`_situation_rule_point_gap`,`scripts/lumos:94569`)都只讀 `info`。
- 計劃把兩次 `_choice_tree_oids` 的 git 讀取放進候選函式,還得把 repo 根與提交一路從 `_situation_rule_point_pick` 傳進 `_situation_rule_point_parent`。
- 計劃另說「帶時限,沿用 `_CHOICE_CLI_SCAN_TIMEOUT`」。`_situation_rule_point_seg` 在 `scripts/lumos:94547` 自己開了一個 `deadline = time.monotonic() + _CHOICE_CLI_SCAN_TIMEOUT`,新增的讀取會另開第二個時限。
- 結構沒錯、也不是第二套做法。靠攏鄰居的做法是在 `_situation_rule_point_seg` 裡多算一個「程式那一半沒變」放進 `info`,候選函式維持純函式。
對照既有做法:`scripts/lumos:94536`、`scripts/lumos:94547`、`scripts/lumos:94597`

2.
severity: minor
blocking: 否
引句:「新常數 `_CHOICE_COV_PARTIAL_FRAC = 0.5` 與小函式 `_choice_cov_partial(remaining)`」
說明:計劃把整個第 4 項(含 `_KillPrep._measure` 傳 `partial`、新的「⚠」訊息、`_choice_cov_partial`)都歸 `[[Systems/guard-kill]]`。
- `Systems/guard-kill.md` 責任欄只收「choice-kill 準備物件在每個平台組建樹後、跑配方前的呼叫點」,`_kill_measure_singles` 的 WHY 在它第 71 行。
- 逐測試覆蓋的準備物件(`_KillPrep._measure`、`_KillCovBase`)在 `Systems/規格閘.md` 責任欄的「choice-kill 的準備物件(逐測試覆蓋…)」。
- 所以 `_kill_measure_singles` 加 `partial` 寫進 guard-kill,`_KillPrep._measure`、`_choice_cov_partial` 與新訊息應寫進規格閘。
- 計劃〈範圍〉6 的筆記清單其實只列 guard-kill 講 `_kill_measure_singles` 的那一條 WHY 與規格閘父條款候選那一條 WHY。`_measure` 那半段沒有落腳篇。
對照既有做法:`scripts/lumos:31525`、`docs/lumos-toolchain-knowledge/Systems/guard-kill.md:71`

3.
severity: minor
blocking: 否
引句:「第 6 條起只列編號、最多 30 個(`_SR_CAND_IDS`)」
說明:專案裡「列幾行、超過印…另 N 行」的既有做法是一個常數加一個小函式。
- `_SCOPE_HINT_MAX = 5` 與 `_scope_cap`(超過接「…另 N 行」,`scripts/lumos:16010`、`16107` 一帶)。
- 計劃新增 `_SR_CAND_FULL = 5` 與 `_SR_CAND_IDS = 30`,是兩層限量,收尾字樣是「…另 M 條」,沒有說明為何不重用或擴充 `_scope_cap`。
- 候選清單現在一律全列(`scripts/lumos:94698`),另有一處 `extra[:8]` 是寫死的上限。
- 這算是第二個「限量顯示」寫法,但兩層結構確實跟 `_scope_cap` 不同,不到 major。最小動作是在〈範圍〉2 補一句為何不用 `_scope_cap`,或讓 `_SR_CAND_FULL` 直接引用 `_SCOPE_HINT_MAX`。
對照既有做法:`scripts/lumos:16010`、`scripts/lumos:16107`、`scripts/lumos:94698`

不對齊共 3 條,其中 major 0 條
