severity: minor

審完 diff 全部 hunk,加上 `scripts/lumos` 裡被牽連的呼叫端(`_so_report`、`_sd_points`、`_sd_push_remind`、`_so_human_source`)。只找到一條問題,其餘逐項走過沒有出錯。

## 發現

severity: minor
blocking: 否,影響限於「人改口」這一種情況,而且只會讓提示多問或少問,不會擋推送、不會壞資料。
依據: repro: 在 `scripts/lumos` 載入 `_so_quote_rows`,餵兩筆對同一題的回答,看第二筆記下了什麼值。
```
Q1 {'item': 'v-aaaaaaaa', 'as_is': False, 'values': ['777']} None
Q2 {'item': 'v-aaaaaaaa', 'as_is': True, 'values': []} 每頁幾筆 → 現在:777
```

引句:「qid, hit, asked = g["id"], [{"values": []}], [_sd_asked_line(g)]」

**問題**:沒講定的決定(下稱「決定」)用 `same_as` 指到一題已答過的寫死值,而人先前答過「另有說法」。之後人改口、再記一次「照這樣」,新那筆的值是空的。

**路徑**:
- `_sd_find_group` 找到這一組,組的題號是 `same_as` 指到的 `v-...`。
- 原本的程式會把組內寫死的值一起記進回答,新程式改成寫死 `[]`。
- `_so_human_source` 只認回答裡的值(`_so_answer_atoms`)。第一筆「另有說法」已經把 777 登記成被拒絕,第二筆沒帶任何值,所以 777 仍是被拒絕。

**後果**:
- `_sd_view` 的 `said` 以後面那筆為準,這一組被當成「去掉」,印「人已經回答過照這樣」。
- 同一個寫死的值又因為 `x["id"] not in by` 不會再被問。
- 值的出處判定仍停在「人說不要」。人改口的意思只在決定那一層生效,寫死的值那一層沒跟上。
- 計劃 S8 表列的「寫死的值答了不要,新列的決定指到它」,加上 `_sd_print` 印的「那個人改變主意就再記一次回答」,正好走這條路。

**降級**:只重現到 `_so_quote_rows` 這一層。完整的 `spec-origin --answer` 端到端沒有跑,所以降到 minor。

## 逐項檢查(沒有發現問題)

**邊界**
- 空清單:`docs.get("after")` 是非空的 dict,所以空清單仍算「收過」,印 0 個,與計劃第 10 點一致。
- 5 題界線:`_CHOICE_ASK_TOP` 沿用,`open_[:5]` 與 `[5:]` 沒有重疊。
- 200 筆與 600 字:`_sd_shape` 檢查,且是整份不收。
- 12 萬字分份:`_sd_pack` 沒動。
- 分兩份的合併:`keep` 只在同一個清單編號且材料多於一份時保留,以 `n` 穩定排序。同順位先交的在前,與計劃第 8 點一致。

**None 與例外**
- `_sd_shape` 先確認是字串才呼叫 `_real_chars`。
- `_sd_row` 的 `it.get(k) or ""` 處理缺欄位。
- 前:`quote` 為空時 `found` 是 False,印「沒有引句」。

**冪等與新舊互讀**
- 單份材料重交整份換掉,內容相同的兩次結果一樣。
- 舊格式清單檔缺 `alt`、`n`、`found`,`_sd_row_ok` 判不合格,印「讀不懂(舊格式…)」,當成沒列過。
- 舊計劃裡的「(問的是:」行格式沒變,`_SD_ASKED` 與 `_sd_asked_line` 用同一個常數,舊回答讀得出來。
- 舊版出的材料清單(`files` 是 `{old,new}` 的 dict)被新程式收件時,`found` 恆為 False,只會多標「不在材料裡」,不會丟例外。計劃自己說功能不到一天,可忽略。

**拆函式沒改到行為**
- `_so_quote_rows` 拆出 `_so_quote_head`:前後的邏輯(`gap`、`lost`、`bad` 與 `got` 的併入)逐行對過,一致。新增的 `_SD_ASKED` 分支只在已答過的 Q 底下觸發,其餘原本走 else 的情況都不變。
- `_so_print_degraded` 抽出:在 `_so_print_items` 裡的位置與條件不變。`_sd_print` 現在印全部 `rep["degraded"]`,因為不再跟決定併題,所以舊的 `taken` 過濾拿掉是合理的。
- `_ask_rank` 併回 `_choice_ask_groups`:元組逐項相同,`(weak, not risk, -n, -nfiles)`,後面接檔名與行號。推送閘的排序與輸出沒變(S10)。

**呼叫端有沒有殘留舊欄位**
- 已搜過 `_sd_known`、`_sd_group(`、`_sd_print_top`、`_sd_why`、`_ask_rank`、`_SD_LIST_MAX`、`_SD_CODE_MIN`、`_sd_where`、`_sd_origin`、`_sd_check`、`_sd_join`、`_sd_sides` 與 `["vals"]`、`["ids"]`、`["settled"]`、組上的 `["tail"]`。全檔都沒有殘留引用。
- `_SO_CLAIM_KINDS` 還在被別處使用,保留是對的。

**合併排序**
- `_sd_merge_asks` 的 `(rank, idx)`:未答決定為 0,只有存活為 1,只有寫死值為 2,已答過為 3。兩種元素都是整數,可以比較。
- 由位置串起來的一組不會同時含「只有寫死值」與決定,因為寫死值組的 cover 是空的。

**沒收過清單的計劃**:`rep["decisions"]` 為 None,走原本 `_so_print_items`,輸出與之前相同(S11)。

## 文件對照
- 計劃 S1 到 S11、〈AI 自己補的決定〉第 1 到 10 點、05 手冊與 SKILL.md 的描述,與程式一致:離開碼 0 或 2、整份不收、輪流排、已問過的題才附尾節。
- 細節出處檢查與規格閘的 WHY 行,與新做法沒有衝突。
- 舊計劃的 S1 括號與 S16 括號已標明改動,其餘已取代的條款改成 `[manual:…]`。照著做不會做錯。

## 圖譜鏡頭
- 本次沒附固定席節點。
- 被牽連的 `Systems/細節出處檢查` 與 `Systems/規格閘`:程式碼層的行為對得上,沒有破壞它們宣稱的合約。
- 推送閘那條 WHY 被改寫,而 `t_spec_decisions_push_unchanged` 所守的輸出一字不變,所以不受影響。

## 角色卡
沒附,略過。

臨時目錄 `/tmp/lumos-seat-work/code-沒講定的決定改成直接列/正確性-sonnet` 已刪。
