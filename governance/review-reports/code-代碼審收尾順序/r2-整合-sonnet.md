severity: minor

整份只有一條 minor。手冊與筆記對照程式的真實行為,沒有找到照做會做錯或被擋的地方。推送範圍的改動也沒有讓推送閘變鬆。

### F1 〈收尾順序〉寫「折入改了非簿記檔就回第 3 步」,漏了回頭重讀(第 2 步)
severity: minor
blocking: 否
file: `/Users/enzo/harness/lumos-finish-order/scripts/lumos:43979`(`_finish_order_hint` 的字串),手冊 `skills/lumos-code-loop/SKILL.md` 與 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 的〈收尾順序〉第 5 步
引句:「5. 審查迴圈與折入——折入改了非簿記檔、或要再壓提交,回第 3 步」
場景:
- 審查折入改到某支被守檔筆記管的程式檔,而手冊只叫人回第 3 步(壓提交)再做第 4 到 6 步,沒提第 2 步。
- 回頭重讀的指紋(`_note_reread_fp_info` 一帶)綁的是 about_code 那幾支檔的物件編號,檔變了指紋就不同。
- 所以第 8 步推送時回頭重讀那道會擋,等於做完才發現要重來,正是這份計劃想避免的事。
- 這句照抄計劃第 66 行,計劃已過設計審,所以只當疑慮提出。
重現:未能重現,因此自降一級。我只讀程式,沒有實跑「折入改檔再推」。
歸因:未判定。這是計劃寫法本身的問題,不是修補造成。兩版文字相同:修前 `d44baf45` 與修後 `8ba10650` 的 `_FINISH_ORDER` 一致,我沒有逐版跑命令。

### 逐形狀走過推送範圍(`pp_block_range_for` 加 `_push_range_start`),都沒有變鬆
- **新分支首推**:行為不變。
- **一般增量,遠端舊值找得到**:所有分岔點都是舊值的祖先時用舊值,與原本相同。合過主線時改取不是舊值祖先的最近分岔點,範圍變寬(更嚴)。
- **force-push,遠端舊值找得到**:同上。
- **force-push,遠端舊值找不到**:掛鉤在 bash 裡 `git cat-file -e` 失敗就 `return 0`,維持 `pp_range_for` 的空樹範圍,沒有退成只查最後一個提交。這正是計劃否決過的鬆法。
- **頂端已在主線上**:回 `頂端..頂端`,範圍是空的。這只會在改動已經在主線上時發生,不是新繞法。
- **推 main 本身**:`_push_mainlines` 會跳過目標自己,所以不把自己當主線。
- **推標籤**:不問 push-range。
- **一次推多個 ref**:逐 ref 各算。
- **分離 HEAD**:掛鉤不依賴 HEAD。本機 `_codeloop_default_range` 對分離 HEAD 或版本不是 HEAD 的情形仍照舊走 `_codeloop_default_base`。
- **只有 develop、沒有 main/master**:沒有主線候選,走 `_push_no_mainline`;舊值找不到或全零就從空樹算,偏嚴。
- **作者自報的行為變化屬實**:非 main 分支、沒有主線也沒有遠端時,本機 check 從空樹算,範圍偏嚴,手冊最後一句有寫。
- 後備盲判票的合併放在 `_kt_bj_read`,與手冊和 Verification 筆記的描述一致。

### 手冊與筆記對照程式,都對得上
- **八步順序**:兩份手冊的〈收尾順序〉與 `_FINISH_ORDER` 同順序,`t_finish_order_docs_match` 在副本上綠。我另跑了 `-k finish_order`,11 個全過。
- **印收尾順序的五處**:程式印它的五處是 `lint-waive`、`reread-prepare`、`reread-check`、表態過期(第 4 步)、`code-loop pass`(第 6 步)。手冊與 Systems 筆記寫的一致,放行都傳第 1 步。
- **`reread-record`**:`--report` 在程式裡確實是選填,預設路徑是 `_note_reread_default_report`(項目檔 `.md` 換成 `-report.md`),不在就擋下印路徑,與手冊一致。
- **`--carry --branch`**:`pitfalls` 的 `--branch` 說明確實是「配 --carry、從哪個分支帶」。情境題的 `carried_from` 欄在程式裡存在。
- **`test-gap` 類別與提示字串**:程式裡有。
- **掛鉤的簽出版本提醒**:對標籤與刪除 ref 都跳過,與筆記一致。
- **放行檔不在 `_BOOKKEEPING_FILES`**:所以「要在表態之前提交」成立。
- **測試名與簿記**:筆記與 Issue 引用的 18 支測試名,在 `scripts/test_lumos.py` 都存在。Issue 結案寫的修法在程式裡都有對應。
- **筆記寫法**:新增的 WHY 行都帶 `[出處:]` 與 `[因:]`,回頭條件寫成 `REVISIT:` 行,沒有引用行號,沒有違反 CLAUDE.md 筆記寫法。

### 圖譜鏡頭(固定席 8 篇)
這份 diff 都不破壞它們的合約:
- **`Issues/code-loop守衛main-direct盲區`**:本機 check 在 main 上改問同一支起點,不再印「merge-base == HEAD」放行,是在補這個盲區。
- **`bound-tests-gate`、`design-loop`、`guard-kill`、`lumos-cli-lifecycle`、`lumos-cli-read`、`測試假綠形態`、`pitfalls-code-loop`**:
  - 過期規則本身沒放寬,放行檔仍不是簿記檔。
  - 掛鉤只新增提醒,不新增放行路徑。
  - 修正關卡只加類別與提示,沒改判定。
  - 本批沒有走進這幾篇宣稱的壞法。
  - 我沒有逐條核對這幾篇的完整合約行,只確認 diff 與它們的主旨不衝突。

### 修補三問
- **①原問題修好了嗎**:
  - 手冊現在與程式一致:本機範圍的起點差異、`push-range` 不一定重現本機範圍、沒有主線也沒有遠端時從空樹算,都有寫。
  - 盲判樣板與 check 讀同一份票,程式裡有對應(`_kt_bj_read(... fallback=_cf)`)。
  - 行為證據:`-k finish_order` 11 個全過。
  - `-k prepush_incremental` 我在副本上啟動後約 180 秒時被移到背景,沒有等到結果就停掉,**未判定**。
- **②相鄰路徑是否仍成立**:
  - 分離 HEAD、版本不是 HEAD、`@{push}` 解到別的分支、舊值找不到,上面逐形狀走過,都成立。
  - 沒有實跑這些形狀,只有讀程式。
- **③新發現的案例修前修後各是什麼**:只有 F1,兩版相同,未判定歸因。

我只跑了兩組 `-k` 子集,沒跑全套。

總結:整份最高等級 severity: minor
