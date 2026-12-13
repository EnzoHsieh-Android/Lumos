severity: minor

先講結論:這份設計大體順著既有做法走,沒有發現第二套切詞、第二套時間預算或跨層直呼。不一致的有四處,都是 minor。

## 1. 分層與依賴方向:對齊
- `_situation_rule_rank` 放在人裁寫回那一塊,命名跟 `_situation_rule_cands_reach`、`_situation_rule_cands_scope`(`scripts/lumos:94597`、`scripts/lumos:94625`)同一組。它被 `_situation_rule_parent_auto`(`scripts/lumos:94680`)用,方向跟鄰居一樣。
- 人裁寫回呼叫別塊的函式有先例。`_situation_rule_point_seg`(`scripts/lumos:94542`)就直接呼叫選擇點那一塊的 `_choice_ledger_aux`、`_choice_guard`、`_choice_seg_fill`。
- 人裁寫回那一塊去呼叫 `_rank_tokenize`(`scripts/lumos:5670`)也有先例。`_el_query_tokens`(`scripts/lumos:24723`,註解寫「禁第二份切詞實作」)和 `scripts/lumos:33928` 都在檢索那一塊之外直接呼叫它。
- `_choice_tree_oids`(`scripts/lumos:90485`)現有四個呼叫點,都在選擇點那一塊:`scripts/lumos:90519`、`91009`、`91239`、`91383`。人裁寫回那一塊直接叫它,是第一次;不過這塊本來就會直呼 `_choice_*`,算同一種跨塊。
- `_choice_cov_partial` 取 `_choice_cov_*` 前綴(例如 `_choice_cov_sha_fn`,`scripts/lumos:91006`),從 `_KillPrep._measure`(`scripts/lumos:31525`)呼叫,方向跟 `_KillCovBase` 一致。

## 2. 命名與錯誤處理:大部分對齊,有兩處不一致
- 輸出方式對齊:
  - 擋下走 `_situation_rule_say`(`scripts/lumos:87442`),印「擋下:」到標準錯誤、回 2。
  - `choice-points` 的「提醒:」走標準錯誤,`cmd_choice_points`(`scripts/lumos:89738`)裡的 `提醒:{why},這次不檢查選擇點` 就是這樣。
  - 量不完那行用「⚠」開頭印標準錯誤,跟 `_KillPrep._measure` 在 `scripts/lumos:31535` 的 `print(f"⚠ …", file=sys.stderr)` 一樣。
- 不一致 1,見下方清單第 1 條:新狀態名「測試變動前」是中文,現有狀態全是英文短字串。
- 不一致 2,見下方清單第 2 條:`_situation_rule_rank` 算不出來時的處理方式。

## 3. 第二種做法:四項裡有三項沒有新做法,一項是新的分層顯示
- **切詞:沒有第二套。** 借 `_rank_tokenize`,前面多做 NFKC。專案裡 NFKC 後再比對有先例(`scripts/lumos:18335`)。
- **相似度:有三份各自寫的集合相似度,但沒有共用的相似度函式可以借。**
  - `_tautology_warn`(`scripts/lumos:27338`)在函式裡自己寫字元三連袋的 Jaccard。
  - 相關節點推薦在 `scripts/lumos:33854` 用鄰域 Jaccard。
  - 計劃用的是 Dice,算在 `_rank_tokenize` 切出的片段上。
  - 三者用途與切法都不同,所以不判 major。只是計劃的依據表沒提 `_tautology_warn`,見下方清單第 3 條。
- **限量顯示:是另一個形狀。** 既有慣例是單層:前 N 條,後面接一行「…另 N 行」。`_SCOPE_HINT_MAX` 是 5(`scripts/lumos:16010`),`_scope_cap` 在 `scripts/lumos:16117`,另有 `_CHOICE_SCOPE_SHOW`(`scripts/lumos:92195`)。計劃是兩層:前 5 條完整、其餘列編號最多 30 個、再接「…另 M 條」。「列名單、超過就接『…另有 N 支』」有先例(`scripts/lumos:73886`),所以不是全新的概念,但這個形狀和 30 沒有具名常數,見下方清單第 4 條。
- **時間預算:不是第二套。** 兩道「估出來量不完」的判法沒動,只在外面多一個 `partial` 回呼。`partial` 是第三個選用回呼,跟 `wrap`、`after` 同一種擴充法(`scripts/lumos:32746` 的簽名)。「一半」這個數沒有常數,放在 `_CHOICE_MERGE_BUDGET_K`(`scripts/lumos:31144`)旁邊命名會比較一致,但這是風格,我不列。

## 4. 落點:合理
- `Systems/規格閘` 有 324 行,`Systems/guard-kill` 有 213 行,兩篇都只管 `scripts/lumos` 一支檔。
- 規格閘已經有父條款候選的 WHY(`docs/lumos-toolchain-knowledge/Systems/規格閘.md:186`),也有 situation-rule --point 的 WHY(第 74 行)。計劃改的就是這些,屬於同一篇。
- guard-kill 已經有 `_kill_measure_singles` 的 WHY(`docs/lumos-toolchain-knowledge/Systems/guard-kill.md:71`),它的 responsibility 也明寫涵蓋這支函式。
- 範圍 5 的 `choice-points` 提示寫進規格閘,對得上 guard-kill 的 responsibility 寫的「挑哪些行產生壞法歸規格閘的選擇點那段」。
- 不需要另開一篇。⚠ 規格閘的 responsibility 句沒有點名 situation-rule 或父條款,但正文已經承載,這是原本就有的缺口,不算這份設計的問題。

## 不對齊清單

1. 新候選狀態名用中文,現有狀態是英文短字串
severity: minor
blocking: 否
引句:「回新的狀態「測試變動前」(帶候選)」
既有狀態:`"ok"`、`"none"`、`"truncated"`、`"bad"`、`"no-clause"`,見 `scripts/lumos:94597` 與 `scripts/lumos:94625` 的說明字串。`_situation_rule_parent_auto`(`scripts/lumos:94680`)也是用這些英文碼做判斷。
說明:計劃自己在別處(`parent_via` 取值 `none-flag`、`no-reach`)也用英文短碼,這一個破例。

2. 算排序出例外時的處理跟鄰居不同
severity: minor
blocking: 否
引句:「算排序出例外時退回照條款號列,不讓寫回整個失敗。」
既有做法:`_situation_rule_cands_scope`(`scripts/lumos:94625`)遇到例外回 `"bad"` 並照實講原因,請人指定;理由是「候選只是幫人少找一步:算不出來照實講」。計劃是靜默退回,人看不出排序沒生效。
說明:兩邊的目的都是「不讓寫回整個崩」,但新的那條沒有告知人排序沒生效。

3. 依據表沒提專案裡已有的相似度計算
severity: minor
blocking: 否
引句:「相似度用 Dice 係數的依據只有〈實測〉。」
既有做法:`_tautology_warn`(`scripts/lumos:27338`)已有集合型相似度(Jaccard),`scripts/lumos:33854` 另有一份。計劃的〈實測〉說三種算法(查詢涵蓋率、Dice、Jaccard)名次相同,但沒解釋為什麼不沿用專案裡已經在用的 Jaccard,或這三份要不要共用。⚠ 這一條是「鄰居本身沒有共用函式」的情況,我判不準算不算第二種做法,交編排者定,我先標 minor。

4. 限量顯示的形狀跟既有單層限量不同,而且沒有具名常數
severity: minor
blocking: 否
引句:「第 6 條起只列編號、最多 30 個,排在同一行「其餘 N 條(只列編號):…」」
既有做法:單層限量加「…另 N 行」,常數都具名,例如 `_SCOPE_HINT_MAX`(`scripts/lumos:16010`)、`_SR_PARENT_SHOW`(`scripts/lumos:87494`)、`_CHOICE_SCOPE_SHOW`(`scripts/lumos:92195`)。
說明:尾巴文字「…另 M 條」也和 `_scope_cap` 的「…另 N 行」不同詞,但鄰居彼此也不一致(「…另」和「…另有」都有),所以只列形狀與常數這一點。

不對齊共 4 條,其中 major 0 條
