severity: major

### F1 手冊速查表新增的那一列有裸豎線,把表格撐成 6 格,`t_commands_table_shape` 會紅、推送閘與 CI 會擋
severity: major
blocking: 是
引句:「`[--parent S<n>|none] [--gap spec-missing|body-only] --consent "<使用者原話>"`」
file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:22`(diff 的 `+| 「選擇點存活:規格沒寫」 |` 那一列)

- **輸入與路徑**:這一列的指令欄裡 `S<n>|none` 與 `spec-missing|body-only` 兩處豎線沒有跳脫。同一個檔的其他列都寫成 `\|`,例如 `<等價\|不是需求\|不適用>`。
- **渲染結果**:Markdown 會把它切成 6 格,表頭是 4 格,多出的格子被丟掉。渲染出來的指令在 `[--parent S<n>` 就斷了,後面的「做了什麼」「踩過的坑」兩欄錯位。
- **測試結果**:repo 有守衛 `t_commands_table_shape`,專門比每一列的格數跟表頭是否一致。
- **重現**:在 repo 根跑 `python3.14 scripts/test_lumos.py -k t_commands_table_shape`,輸出:
  `✗ ★表格每一列的格數都跟表頭一樣★  共 1 筆:['skills/lumos-project-notes/commands/06-代碼審與推送.md:22 這列 6 格,表頭(第 3 行)4 格']`,最後 `1 passed, 1 failed`。
- **修法**:把兩處改成 `\|`。
- **附帶**:code-loop SKILL.md 裡同樣寫 `[--parent S<n>|none]`,但那裡是條列、不是表格,所以沒問題。

### F2 C# 範圍候選是空的時,擋下訊息教錯救法
severity: minor
blocking: 否
引句:「要掛在某條底下帶 --parent S<n>,或在計劃的範圍項補上這支檔的家節點連結」
file: `scripts/lumos` 的 `_situation_rule_parent_auto`(diff 內)、`_situation_rule_cands_scope`;`skills/lumos-project-notes/commands/06-代碼審與推送.md:22`

- **輸入**:C# 計劃的範圍項已經連到這支檔的家節點,但底下的條款沒有帶 `[scope:N]`。
- **路徑**:`_situation_rule_cands_scope` 回 `("ok", [], "對到的範圍項底下還沒有條款")`,`_situation_rule_parent_auto` 走 `st=="none"` 分支。
- **失敗場景**:
  - 我實跑 `_situation_rule_parent_auto("none", [], "對到的範圍項底下還沒有條款", …)`,訊息是「沒有可用的範圍候選(對到的範圍項底下還沒有條款)……或在計劃的範圍項補上這支檔的家節點連結」。連結其實已經在了,該補的是條款的 `[scope:N]`。
  - 手冊那一列只提「範圍項要有 `[[Systems/<家>]]` 連結才有候選」,沒講條款要帶 `[scope:N]`。只有 csharp-idioms 那段講了。
  - 照訊息或手冊做,候選仍是空的,新條款會靜默寫成頂層。

### F3 候選條款的排序跟計劃〈用詞〉不一致
severity: minor
blocking: 否
引句:「各自換成頂層上層,去重後照條款號排序。」
file: `scripts/lumos` 的 `_situation_rule_cands_reach`、`_situation_rule_cands_scope`

- **規格**:計劃〈用詞〉的父條款候選寫「去重後照條款號排序」。
- **程式**:兩支函式都沒排序,Kotlin 照帳上順序、C# 照檔內順序。
- **重現**:Kotlin 計劃 `S3`、`S9`(底下有 `S2`),經過的條款是 `[S2, S3]`,實跑 `_situation_rule_cands_reach` 回 `['S9','S3']`。
- **影響**:只影響多條候選的列出順序,不影響寫入行為,所以給 minor。

### 其他我實際走過、沒找到問題的部分(未列為發現)
- **`_clause_parents`、`_list_item_col`、`_situation_rule_insert_sub`**:
  - 我造了十幾種輸入跑過,結果都合預期,也沒有誤動既有條款。輸入包括:
    - 父條款後接空行、接懶續行、接圍欄、接巢狀非條款清單項;
    - `1.`、`10.`、`- [ ]` 開頭的父條款,tab 與全形縮排的子項;
    - 檔尾沒有換行、結尾多個空行,以及兩個〈驗收條款〉節。
  - 寫端與讀端對懶續行、空行的認法一致,自驗(上層與指紋)也有效。
- **需求缺口那一道(特定鏡頭③)**:
  - 我逐一走過 layer 1、2、3、4、None 配 `--gap` 的組合,行為都對。
  - 第 3、4 層與未判讀的擋下訊息都不含 `--gap`。
  - 沒帶 `--gap` 又沒判讀時,擋不了的路只有「重用既有條款」,而那是設計上需求已在計劃裡。
  - AI 代跑自補 `--gap` 屬於計劃已明講的信任原則,不另報。
- **新舊互讀**:
  - `_GOV_FIELD_TYPES` 新增欄位名(`parent`、`gap` 等)在全 repo 沒有跟別的事件欄位撞名。
  - `_choice_reach_clause_split` 取代三處行內拆法,結果相同。
  - 舊事件缺新欄位時,統計把它歸進「沒有來源欄的舊事件」。
- **`--help`**:實跑可顯示,epilog 的〈需求缺口〉段與程式行為一致。
- **測試覆蓋(minor 以下,不報)**:`_situation_rule_point_seg` 裡「自己比時鐘判逾時」那段,在子條款相關測試裡沒有案例。拿掉它的後果只是訊息變成「過期」而不是「逾時」,講不出會讓寫入出錯的改壞。
- **圖譜鏡頭**:這次派工沒附固定席節點,不逐條答。我只讀了計劃筆記與 `Systems/規格閘` 新增的三條 WHY。它們的 `[test:]` 名稱都存在,連結全部解得開。

總結:最高 major(F1;repo 根重現:`python3.14 scripts/test_lumos.py -k t_commands_table_shape`)
