severity: minor

整份只找到一條值得報的問題,而且不是推送閘變鬆。我逐形狀走了推送範圍,沒有找到變鬆的路徑。下面三問與圖譜鏡頭的答案要看後面兩節。

### F1 本機預設範圍在沒有遠端、沒有其他主線時,從空樹算整個 repo
severity: minor
blocking: 否

file: `scripts/lumos:86722`(`_codeloop_default_range` 呼叫 `_push_range_start`)
引句:「頂端已在主線上 → 起點當成版本本身(放行);判不了 → 起點 None(fail-open);空樹 → 這個 repo 的空樹(SHA-256 也對)」

**失敗場景:**
- 輸入:repo 沒有任何遠端。簽出的分支是 `main`(或 `develop`,沒有別的 main/master),有 3 個含 `open(` 的新 py 檔。
- 路徑:`_codeloop_default_range` 因為版本等於 HEAD、分支有名字,走 `_codeloop_local_push_old`,回全零,遠端為 None。
- `_local_mainline_extras` 把目前分支自己排除,`_push_mainlines` 也沒有候選。
- `_push_range_start` 走 `_push_no_mainline` 回 `_EMPTY_TREE_SHA`,範圍變成空樹到 HEAD。
- 結果:整段歷史被當成這次的改動。

**作者的說法有出入:** 作者只講「非 main 分支」從空樹算。實測 `main` 本身在沒有遠端時也一樣,不限非 main 分支。

**重現(修前 `430c319` 對修後 `f3465047`):**
```
git init -b main t1 && 兩個提交 && 再加三個含 open( 的 py 檔提交
python3.14 <修前 lumos> code-loop check --repo .
  → ✅ OK——merge-base == HEAD(無 branch diff)
python3.14 <修後 lumos> code-loop check --repo .
  → 擋下:分支 'main' 還沒有表態記錄……適用題算在 4b825dc6…..HEAD
```
`develop` 分支與 `code-loop pass` 的機械兩道(`_codeloop_pass_mech`)走同一條路,也會從空樹算。

**影響:** 只有本機單人、沒遠端的 repo 受影響,推送前掛鉤不受影響。放行變擋下,方向偏嚴,所以只標 minor。

**歸因:** 未判定。這條來自範圍 1 的原始實作,不是 r3 修補造成。我沒跑 `8ba106506d` 那一版對照。

### 三問
1. **原問題的修復效果:** 我只實測了推送範圍起點,沒有逐條跑 r2 的案例。
   - 遠端舊值本機找得到、強推重定基底到主線:起點是遠端舊值,範圍是 `舊值..新頂端`。
   - 頂端已在主線上:回 `頂端..頂端`。
   - 這兩個結果與計劃一致。
2. **修補處的正常、錯誤與相鄰路徑:**
   - 逐 hunk 走過、沒有找到壞處的地方:
     - `_codeloop_bookkeeping_code_files` 的清單版與布林包裝,語意一致。
     - `_codeloop_default_range` 改成三元組後,所有呼叫端都已更新。
     - `_kt_sit_shift_evidence` 的越界處理是清空並提示重填。
     - `--report` 改選填時,預設路徑不存在會擋下。
   - 我沒有實際執行這幾段。
   - 未驗:tag 推送、一次推多個 ref、分離 HEAD 下掛鉤實跑,以及掛鉤的 bash 分支。這幾項只讀碼,結論是未判定。
3. **新發現的同一案例修前修後:** 只有 F1,修前放行、修後擋下,見上方重現。

### 圖譜鏡頭
這輪沒附固定席,我也沒讀 `r2-impact.txt` 前 8 篇的合約行。

不能宣稱「這份 diff 不破壞那 8 篇合約」,這部分未判定。

總結:整份最高等級 minor
