severity: major

我逐節讀完整份 spec,也把既有函式載進來實測了(`_ns_indent`、`_NOGO_ITEM_RE`、`clause_bindings`、`_scope_marks_read`、`_situation_rule_insert`),並照 spec 的文字抄了一份 `_list_item_col`、`_clause_parents` 和帶 `parent` 的插入原型來跑邊界輸入。臨時目錄已照指定的字面指令刪除。

## F1
severity: major
blocking: 是——不改的話,實作者照〈範圍〉2 做出的插入會把父條款的縮排不足續行改掛到子條款底下,而且自驗抓不到。

位置:〈用詞〉內容區塊、〈範圍〉1 的堆疊法、〈範圍〉2「插在父條款的內容區塊尾之後」。

引句:「到「第一個不是空行而且縮排寬度小於父條款內容欄的行」之前」

問題:內容區塊用「縮排寬度 ≥ 內容欄」圈續行,縮排不夠的續行(CommonMark 的 lazy continuation)被圈到區塊外。既有路徑刻意把「緊接的任何縮排行」當續行,見 file: `scripts/lumos:84038`(代碼審 r1 邊界 b4)。〈範圍〉2 寫了不帶 `parent` 的路不動,所以兩條路對續行的認法分歧。

重現輸入(我照 spec 的規則實作原型跑出來的):
```
## 驗收條款

1. [S1] 當 甲,乙 應 丙 [test:a]
  續行(2格)
2. [S2] 當 甲,乙 應 丙 [test:b]
```
- 父條款是 S1,內容欄 3,續行縮 2。
- 預期:子條款插在「續行(2格)」之後,跟既有路徑對同一份輸入的做法一致。
- 實際(照 spec 規則算出來的位置):`   - [S3] …` 插在 S1 那行與「續行(2格)」之間。
- 結果:續行文字在渲染上改成接在 S3 的段落後面。
- 自驗全過:新條款 S3 的上層是 S1,既有條款的指紋、綁定、上層都沒變,所以〈範圍〉2 的自驗抓不到。

同一個洞也在讀端:S1 與子項之間隔著一行縮 2 的 lazy 續行時,`_clause_parents` 把 S1 關掉。CommonMark 裡該子項仍屬 S1。〈依據來源〉第 184 列宣稱「照 CommonMark」,這一點不成立。

## F2
severity: minor
blocking: 否——預期值表那一列照字面寫不出對應的斷言,但實作者一寫測試就會發現。

位置:預期值表 S8 列。

引句:「`_clause_rows_noindex` 有 S3、refs 是 [alphaCase]、綁定狀態是綁了」

問題:`_clause_rows_noindex` 用空測試索引。我實測 `[test:a]` 的 state 是 `dangling`,不會是「綁了」(`bound`)。「綁了」要靠帶真索引的 `clause_bindings`。一列把三個斷言算在同一個函式上,其中一個做不到。

## F3
severity: minor
blocking: 否——〈範圍〉3 的 S3 預期值表那一列要靠它,測試會紅,實作者回頭修就能發現。

位置:〈用詞〉清單項與內容欄、〈範圍〉2 的拒絕原因、預期值表 S3 列。

引句:「那一行的行首空白有半形空白以外的字元(tab、全形空白、不換行空白)」

問題一:預期值表要求全形空白縮排的父條款回「不是半形空白」,所以 `_list_item_col` 必須把 U+3000 前綴當成清單項。但〈用詞〉說它的記號集合跟 `_NOGO_ITEM_RE` 相同。實測 `_NOGO_ITEM_RE.match("\u3000- x")` 是 False,它只收 ASCII 空格。實作者照「同一套」寫出 ASCII 版,該案會回「不是清單項」,跟預期值表不合。

問題二:〈範圍〉2 沒定拒絕原因的優先序。例如全形或 tab 縮排的條款通常也是子條款,會同時中「S<m> 的子條款」和「不是半形空白」。

## F4
severity: minor
blocking: 否——S4 第二案(重用既有條款、沒帶 `--gap`)會抓到錯放的位置。

位置:〈範圍〉4「在冪等檢查之後、決定父條款之前」。

問題:「冪等檢查之後」有兩個放法,只有一個對。
- 現況順序見 file: `scripts/lumos:91160`:`_situation_rule_point_done`,接著 `_situation_rule_dirty` 與平台檢查,最後才在 file: `scripts/lumos:91163` 算出 `existing`。
- 〈範圍〉4 又要求重用既有條款時不過這一道,所以閘必須放在 `existing` 算出來之後。
- 照字面放在 `_situation_rule_point_done` 後面,`existing` 還不知道,重用的情形會被擋。

## F5
severity: minor
blocking: 否——只是過期的描述。

位置:REVISIT 行。

引句:「那一行的五個數與需求缺口來源」

問題:r2 把統計行擴成 T、a、a1、a2、b、b1、b2、c、d、e、f、g,共 12 個數,「五個數」是 r1 的殘留。

## F6
severity: minor
blocking: 否——⚠ 這是決策層的張力,交編排者裁;spec 自己有明講,不影響實作。

位置:〈為什麼〉WHY(第 2 層)與〈不做〉。

引句:「不讓 AI 的判讀單獨放行寫回:判讀是第 1、2 層只是免帶 `--gap`,人的同意紀錄照舊必要。」

問題:WHY 引用的使用者裁示是 file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:57`「判成第 2、3 層的存活不問人」。〈範圍〉9 沒動第 2 層處置句的「不用問人」(file: `scripts/lumos:90565`),但 `situation-rule --point` 沒有終端就必須帶使用者原話。無人看顧的流程照第 2 層那句「不用問人」做,仍然寫不進去。spec 沒講「不問人」只指不問業務題、不指免同意。

## F7
severity: minor
blocking: 否——只是撤除條件量不到,不會做出壞系統。

位置:〈範圍〉7 的 `gap_layer` 與 RETIRE-IF 第二句。

問題:層 1、2 的判讀依據含整份計劃的條款全文。我確認過 file: `scripts/lumos:88620`(`_choice_layer_deps`)。所以同一批存活寫第一條之後,其餘的判讀全變「待複核」,只能靠 `--gap` 往下寫,事件記的是 `gap_src` 為 flag、`gap_layer` 為 null。撤除條件只數「flag 而且 `gap_layer` 非 null 又不同層」,這批寫回量不到。「判讀幫不上」這個主要失效模式量不出來。

## F8
severity: minor
blocking: 否——只是誤拒,計劃沒被寫壞。

位置:〈範圍〉2 的自驗訊息。

引句:「插入點落在圍欄程式碼區塊或註解裡(S<n> 底下最後一段內容沒有收尾?)」

問題:圍欄有收尾,但裡面有一行頂格內容時,內容區塊會在那一行之前結束,插入點落進圍欄,於是被拒。訊息說「沒有收尾?」會誤導,使用者只能把程式碼區塊重新縮排。

輸入:
```
- [S1] …
  ```
code
  ```
```

## 各節狀態
- 〈白話〉〈用詞〉〈範圍〉1、〈範圍〉3、〈範圍〉6~11、〈不做〉〈回退〉〈依據來源〉:已讀,除上列外無 finding。
- 引用的既有符號都存在:`_ns_indent`、`_NOGO_ITEM_RE`、`_nogo_skip_lines`、`_choice_seg_fill`、`_choice_layer_state`、`_choice_reach_valid`、`_gate_event_fit_drop`、`_GOV_FIELD_TYPES`、`_CHOICE_PUSH_FIX`、`t_situation_rule_point`、`_ck_repo`。
- 既有檔案與連結:引用的 8 篇 Projects 計劃都在。
- 既有行為屬實:
  - C# 的 `coverage` 確實是 `False`。
  - `--reach-only` 與 `lint-waive choice:` 的指令寫法存在。
  - 縮排不進指紋、`[scope:]` 不進指紋都屬實。
  - 本 repo 圖譜手寫縮排條款 0 份屬實。
- 治理帳新欄位 `parent`、`gap` 等:我查過 repo 所有 `docs/.*.jsonl`,沒有同名欄位,不會在 `_GOV_FIELD_TYPES` 這張全域平表上撞型別。

## 實務隱患鏡頭
- 資料損壞:有,見 F1。
- 守衛與同意:無新洞,同意與殺傷力沿用既有路徑;唯一的張力是 F6。
- 並行:無。鎖內重讀計劃已涵蓋;只驗父條款編號還在、不驗內容沒變,屬編號重用那條已知隱患。
- 效能與記憶體:無。堆疊法線性,我實測全圖譜 2 秒掃完。
- 相容:無。舊事件缺欄位照舊讀。
- 統計失真:見 F7。
- 外部呼叫與金流:無,因為只動計劃筆記與治理帳。

最嚴重 severity:major,blocking 共 1 條。
