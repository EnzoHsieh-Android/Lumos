severity: major

我只讀了材料與 `scripts/lumos`,沒改檔、沒跑測試、沒建臨時目錄(所以沒有東西要刪)。

## 1. 分層與依賴方向

大部分對齊,有兩處沒指名要重用誰。

對齊的部分:
- 候選那一帶加參數、加排序,維持 `_situation_rule_point_parent` → `_situation_rule_cands_reach` / `_situation_rule_cands_scope` → `_situation_rule_parent_auto` 這條鏈。file: `scripts/lumos:94597-94705`。
- 事件欄位延續既有做法:`_situation_rule_event_parts` 加欄位,型別登記進 `_GOV_FIELD_TYPES`。file: `scripts/lumos:87840`、`scripts/lumos:20070`。
- 限制印出的條款文字長度,60 字就是既有的 `_SR_PARENT_SHOW`,走 `_scope_show`。file: `scripts/lumos:87494`、`scripts/lumos:16112`。
- `_kill_measure_singles` 多一個可選的函式參數 `partial`,跟既有的 `wrap`、`after` 同一種形狀,不給時行為不變。file: `scripts/lumos:32746`。
- 標記檔要原子寫入,既有的 `_write_bytes_atomic` 可用。file: `scripts/lumos:35531`。複製且保留修改時間的 `shutil.copy2` 專案裡也有。file: `scripts/lumos:39640`。
- 快取資料夾沿用 `_note_audit_safe_dir`,不跟符號連結。file: `scripts/lumos:64980`。

不對齊 1:文字相似度的切詞另寫一份,專案裡已有同功能的切詞。
- `_sr_grams` 做的是 NFKC、小寫,再切 ASCII 整段詞和漢字相鄰兩字(單字就單獨一個)。這跟 `_rank_tokenize` 幾乎一模一樣。file: `scripts/lumos:5670-5686`。
- `_rank_tokenize` 的做法是 NFC、小寫,漢字切相鄰兩字(單字就單獨一個),ASCII 取整段詞。
- 以計劃 S2 的範例「回 409 版本已變」來算,它切出來的集合和 `_sr_grams` 一樣。
- 同檔的 `_cjk_bigrams` 註解寫明:「單一真相,不要各自再切一份」,還記著兩次「同一個問題長出第二份獨立實作」的事故。file: `scripts/lumos:6034-6050`。
- 計劃的 PRIOR-ART 只查了世界上的做法,沒查本 repo 既有的切詞,也沒解釋為什麼不用。
- 若有不同(NFKC 對全形、ASCII 切法),也只需要包一層:先 NFKC,再呼叫 `_rank_tokenize`,取成集合。
- 算 Dice 本身沒有現成函式可重用,這部分自寫沒問題。`_tautology_warn` 內有一段區域的 Jaccard,不通用。file: `scripts/lumos:27338`。

不對齊 2:讀「某提交裡一支檔的物件編號」與算主體指紋時,計劃沒指名要重用誰。
- 專案已有 `_choice_tree_oids`,它內部走 `_drift_list` / `_drift_oids` 的記憶。file: `scripts/lumos:90485`。寫端與讀端共用的 `_choice_cov_sha_fn` 就是拿它取物件編號。file: `scripts/lumos:91005`。
- 另有單一路徑的 `ls-tree`(file: `scripts/lumos:54387`),以及 `_residual_blob_at` 讀位元組(file: `scripts/lumos:74719`)。專案歷史上出過「一支用 `git show`、一支用 `cat-file`」被審查點名的事。
- 計劃只寫「那支檔在 head_sha 那個提交的內容(git 物件編號)」,沒說用哪一支。
- `_choice_cov_main_key(rr, at_sha)` 要做的是列樹、扣掉排除路徑、再扣掉測試原始檔、照同格式雜湊。`_choice_cov_key` 本體做了前三步裡的兩步。file: `scripts/lumos:91062-91076`。
- `_ls_tree_items` 的註解寫「不另寫 ls-tree 解析」,`_tree_items_hash` 也是共用格式。file: `scripts/lumos:53337`、`scripts/lumos:53358`。
- 計劃沒說是抽共用核心,還是複製一份。同一次 `_choice_cov_dir` 呼叫還會列兩次樹(一次算主體指紋、一次算內容指紋)。
- 判測試原始檔要呼叫 `_choice_is_test(rel, layout, extra)`,需要 `layout`。file: `scripts/lumos:88465`。計劃的函式簽名 `(rr, at_sha)` 沒說 layout 從哪來。
- 這一條看不出是第二種做法還是只是沒寫,所以降成 minor。

## 2. 命名與錯誤處理

大致對齊,有兩個小地方不一致。

對齊的部分:
- 擋下用 `_situation_rule_say` 印 `擋下:` 到 stderr、回 2。file: `scripts/lumos:87442`。沿用同一函式,印法也一致。
- 失敗時「當成沒有可沿用的、照舊整份重量、不讓這次跑失敗」,跟 `_choice_cov_dir` 的「拿不到就印一行 ⚠ 到 stderr、回 None」同一風格。file: `scripts/lumos:91079-91097`。
- `cov_seeded` 與 `cov_cached` 都是整數欄,`parent_reach_stale` 仿 `voluntary` 的布林欄。命名鄰居一致。

不對齊 3(minor):`lumos choice-points` 的提示行沒指定輸出到哪個串流。
- 同一函式裡既有的「提醒:」一律印到 stderr。file: `scripts/lumos:89765`,另有 `scripts/lumos:90656`、`scripts/lumos:92148` 同樣是 stderr。
- 標題行 `改動選擇點(範圍…)` 印在 stdout。file: `scripts/lumos:89774`。
- 計劃寫「在清單標題行之後印一行」,S11 只說「輸出 應 含」。
- 若照字面插在標題行之後,應該是 stdout;這會讓同函式裡「提醒:」有兩種去向。
- 需要定下來:跟鄰居一樣走 stderr,或明講為什麼這條走 stdout。

不對齊 4(minor):新欄位 `cov_seeded` 只說登記進 `_GOV_FIELD_TYPES`。
- `cov_cached` 在 `gov --stats` 的選擇點段還有第二份欄位清單。file: `scripts/lumos:20229`。
- `parent_via` 在 stats 另有一份,`parent_reach_stale` 沒提到要不要進去。file: `scripts/lumos:20222`。
- 這不是結構問題。計劃沒說要不要進這兩份清單,屬於漏寫。

## 3. 第二種做法

- 不對齊 1 就是第二種做法:切詞。
- 排序顯示量(前 5 條、30 個編號)的做法跟既有的 `_SCOPE_HINT_MAX` 加「…另 N 行」同一型態。file: `scripts/lumos:16010`、`scripts/lumos:16117-16121`。它只是新的常數,不算第二種做法。建議命名成常數,別寫死在函式內。
- 其餘(複製快取、標記檔、續跑)沒有發現鄰居已有同功能卻另寫的。

## 4. 落點

合理,不用另開。
- `Systems/規格閘` 負責 `situation-rule --point` 與 `choice-points`,節點裡已寫「選擇點判讀」「situation-rule --point」。第 1、2、3、6 條落這裡。
- `Systems/guard-kill` 的負責範圍已明寫「choice-kill 準備物件…與合併快篩共用的量齊單支基準(`_kill_measure_singles`)」,而且節點內已有 5 處提到 `_choice_cov_key` / `_choice_cov_dir` 與 `_kill_measure_singles`。規格閘節點對 `_choice_cov_*` 是 0 處。所以第 4、5 條落 guard-kill 對。
- 兩篇各管 1 支檔(同一支 `scripts/lumos`),大小 324 行、213 行,可以承接。
- 唯一要注意:第 5 條的 `cov_seeded` 欄位與標記檔要寫進 guard-kill,不要寫進規格閘。計劃現有的歸屬就是這樣。

## 不對齊清單

1. 不對齊 1(切詞另寫一份)
severity: major
blocking: 是
引句:「算法自寫(零依賴:字元二元組加 Dice 係數,幾十行)」

2. 不對齊 2(物件編號與主體指紋沒指名重用)
severity: minor
blocking: 否
引句:「新函式 `_choice_cov_main_key(rr, at_sha)` 算主體指紋」

3. 不對齊 3(choice-points 提示行的輸出串流)
severity: minor
blocking: 否
引句:「在清單標題行之後印一行「提醒:被讀版本不是目前簽出的提交」

4. 不對齊 4(新欄位沒提 stats 那兩份清單)
severity: minor
blocking: 否
引句:「登記進 `_GOV_FIELD_TYPES` 的整數欄那一組」

不對齊共 4 條,其中 major 1 條

⚠ 交編排者:不對齊 1 的 major 判定,取決於編排者認不認定「漢字相鄰兩字加 ASCII 整段」這個切法,就是 `_rank_tokenize` 已有的做法。我讀到的輸出在計劃的 S2 範例上相同。差別只在 NFKC 對全形、ASCII 的連字號與數字字母邊界拆分、非漢字的「其他連續文字」(計劃沒寫清楚是否含假名、諺文)。若編排者認定這些差異是刻意的,可降成 minor。
