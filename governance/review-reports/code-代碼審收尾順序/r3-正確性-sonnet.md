severity: minor

我逐 hunk 讀完整包,並用臨時 repo 與五支相關測試做了實驗。推送閘看的範圍沒有變鬆,只找到兩條 minor。

先給白話結論:這次改動像是把「這次推送要檢查哪一段」的起點算準。一般推送、合過主線再推都沒有少看這條分支自己的改動;唯一的洞在情境題盲判換分支帶票時,樣板與寫入路徑看的資料不一致。

### F1 盲判仲裁:樣板看得到來源分支的票,寫入卻只認目標分支
severity: minor
blocking: 否
file: `scripts/lumos:79878`(`_cmd_codeloop_blind_judge` 讀 `cells = _kt_bj_read(repo_root, branch)`;`_kt_bj_validate` 約 79759)
引句:「cells = _kt_bj_read(repo_root, branch, fallback=_cf)」

- **失敗場景**:
  - 分支 A 對某段有第一盲判,且與作者答案不合、尚無仲裁。
  - 分支 B 用 `--carry --branch A` 帶表態,`carried_from=A`。
  - check 與 `--template --disagreements` 都看得到 A 的第一盲判,於是叫人補仲裁。
  - 仲裁票寫到 B 時,驗證只看 B 自己的票,回「這一格還沒有第一盲判,仲裁沒有對象」。
  - 另外,B 補寫同段別的列之後,這段改成只看 B 的票,A 的其他列票整段失效,要多判一輪。
- **重現**(`_kt_bj_read` 與 `_kt_bj_validate` 直接餵帳):
  - 含後備票:`{"SEG1":{"D-1":{"first":...},"D-2":{"first":...}}}`
  - 只看 B:`{}`
  - 仲裁寫入 B:`['段 SEG1 的 D-1:這一格還沒有第一盲判,仲裁沒有對象(先寫第一盲判,不帶 --arbiter)']`
  - B 補寫 D-2 後 check 看到:`{"SEG1":{"D-2":...}}`
- 能自癒:在 B 重判第一盲判即可,所以只到 minor。
- 歸因:有證據的原有漏查。r3 修補(`8ba1065`→`f346504`)的 hunk 清單沒有碰這一帶;我沒有在 `8ba1065` 版另跑同一腳本。

### F2 沒有遠端也沒有主線時,本機 check 範圍從空樹算
severity: minor
blocking: 否
file: `scripts/lumos:86717`(`_codeloop_default_range` 的 `_push_range_start` 呼叫)
引句:「start = _drift_empty_tree(repo_root)」

- **場景**:repo 沒有遠端、只有 `main`,人在 `main`(或在只有 `develop`、沒有 main/master 的分支)上。
- **修前**:本機 `code-loop check` 回 `(HEAD, None)`,即「merge-base == HEAD」放行。
- **修後**:回 `4b825dc…..HEAD`,整個 repo 歷史當新改動。
- **重現**(同一臨時 repo,對 `430c319` 與 `f346504` 各跑一次 `_codeloop_default_range`):
  - 修前 `('8a96b4e…', None)`
  - 修後 `('4b825dc…', '4b825dc…..HEAD', None)`
- **評估**:作者自報有這個行為變化,我查證屬實。它只會更嚴,不會更鬆,與推送閘對新分支首推的做法一致,所以只標 minor。SHA-256 repo 也算得對(回 sha256 空樹)。
- 歸因:有證據的原有改動(計劃外的行為變化,非 r3 修補造成)。

### 「推送範圍會不會變鬆」逐形狀走查
我用臨時 repo 實跑 `push-range`、`_codeloop_default_range`,並跑了 `-k` 五支測試:`prepush_merged_main_block_range`、`prepush_incremental_range_unchanged`、`codeloop_check_push_old_merge_side`、`prepush_incremental_main_merge_start`、`codeloop_check_local_range_matches_push`,全數通過。

| 形狀 | 結果 |
|---|---|
| 一般增量(遠端舊值找得到) | 範圍仍是舊值..頂端,與修前相同 |
| 合過主線再推 | 範圍變成主線頂端..頂端:去掉主線帶進來的別人改動,保留分支自己的所有提交,沒有少看分支自己的 |
| force-push、舊值本機找不到 | `pp_block_range_for` 提早 return,照舊從空樹算;實跑 `push-range` 對不存在的舊值會退成主線分岔點,所以這個提早 return 是必要的 |
| force-push、舊值本機找得到 | 舊值..頂端,與修前相同 |
| 新分支首推 | 不變 |
| 推標籤 | 提早 return,不變 |
| 分離 HEAD | 本機路徑走舊 `_codeloop_default_base` |
| 一次推多個 ref | 逐 ref 重算,`_PP_BR` 每次重設 |
| repo 只有 develop | 沒有主線候選時,有舊值就回舊值,全零就空樹,與修前相同 |
| SHA-256 | 全零與空樹都對 |

- **合併側**:新增的 `--push-old` 讓合併提交仍拿遠端舊值比第一個母,行為回到修前一般增量的語意。
- **盲判後備票**:`carried_from` 只在目標分支整段沒票時才用,而且比對的是同一段身分。這個身分綁檔案、材料原文、列集合與出現序號,所以不會拿「不同材料」的票過關。細節上 hit_lines 與 range 不進身分,兩分支碰同一份材料的不同行時票可互通,我給不出具體失敗場景,不立 finding。

### 圖譜鏡頭
這次掛鉤沒附固定席,我自己讀了清單前 8 篇的合約行與事故。

- **`Issues/code-loop守衛main-direct盲區`**:本機 main 上有領先遠端的提交時,範圍現在是遠端舊值..頂端,不再因 merge-base==HEAD 空轉,方向是補強。
- **`Systems/bound-tests-gate`**:合約測試真跑與「證不出跑過就擋」的行為沒被碰到,只是範圍起點換了,不影響。
- **`Systems/pitfalls-code-loop`**:
  - 「全零或找不到起點換真起點」的 PITFALL 路徑保留。
  - 壓提交與 rebase 的 PITFALL,原因句改成更具體的點名,仍有 `t_codeloop_record_invalid_after_squash_says_why` 覆蓋。
  - 合併側 WHY 已同步補上 `--push-old`。
- **`Systems/design-loop`**、**`Systems/guard-kill`**、**`Systems/lumos-cli-lifecycle`**、**`Systems/lumos-cli-read`**:本包的程式沒碰設計審處置閘、guard kill 的 rc 優先序與 JSON 純度、re-inject、search 預設排除 superseded,不影響。
- **`Systems/測試假綠形態`**:新測試帶了翻紅釘,且釘的是行為。`t_prepush_incremental_main_merge_start` 的 ② 檢查舊值找不到時不問 push-range,這正是不變鬆的守衛。

### 角色卡
沒有附前端或後端卡,略過。

### 修補三問(`8ba1065`→`f346504`)
1. **原問題修復效果**:r2 F1(合併提交認合進來那一側)有行為證據。`t_codeloop_check_push_old_merge_side` 通過,且對照組不帶 `--push-old` 仍會講「不是推送範圍起點」。
2. **修補處的相鄰路徑**:
   - 舊值全零、本機找不到時不傳 `--push-old`,與 `_codeloop_merge_range` 的 `rg is None or old is None` 退回照舊,一致。
   - `_CL_PO` 用 `dest="cl_push_old"` 探測舊版 lumos,探測字串確實存在於 lumos。
   - 安全證據與 e2e 兩道仍用 `raw_range`,沒被改到,這點我沒做行為實驗。
3. **新發現的修前修後對照**:F1 兩版都存在(修補沒碰那段);F2 的修前修後見上表。

未驗範圍:沒有在真實 push 流程跑完整 pre-push 掛鉤;e2e 與安全證據兩道在合過主線後看範圍起點的行為,只讀程式、沒實驗。

總結:整份最高等級 severity: minor
