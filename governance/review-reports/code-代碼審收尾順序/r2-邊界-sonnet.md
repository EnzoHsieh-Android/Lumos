severity: minor

我只審了測試檔這一包,在「推送範圍起點改動讓推送閘變鬆」這個問題上,沒找到推送閘變鬆的證據,只有一條 minor 的測試缺口。

### F1 判不了起點的放行分支沒有測試守住
severity: minor
blocking: 否

file: `/Users/enzo/harness/lumos-finish-order/scripts/lumos:86693`(`_codeloop_default_range`,「判不了 → 起點 None」那一段)

引句:「        return None, None, why」(出自 `_codeloop_default_range`,不在這包測試的 diff 裡;我在本包找不到可錨定的對應引句)

⚠ 這條引句不在被審 diff 內,收貨端 quote-check 可能錨不到,請編排者自行取捨。

失敗場景與重現:
- 拿掉 `_codeloop_default_range` 裡 `if start == _PUSH_START_UNKNOWN: return None, None, why` 這一段後,我跑了 `-k codeloop_check_local_range`(15 支通過)和 `-k default_range`(4 支通過),全部照綠。
- 同一個函式在 `_push_range_start` 回「判不了」時:
  - 原版回 `(None, None, '測試:git 失敗')`。
  - 改壞後回 `('判不了', '判不了..HEAD', None)`,也就是把字面「判不了」當成 sha 寫進範圍。
- 新測試 ①–⑦ 只造「頂端已在主線」「空樹」「各種起點」,沒有一個造「git 查詢失敗」。
- 實際後果輕:我跑 `code-loop check --diff "判不了..HEAD"`,結果是 rc0 的 `tier=light` 放行,和 fail-open 同向,所以降為 minor。

歸因:有證據的原有漏查。這個分支是本分支新寫的,沒有修前版本可比。

### 逐形狀走一遍(推送閘會不會變鬆)

- **一般增量推送**:`t_prepush_incremental_range_unchanged` ① 釘住範圍是「遠端舊值..頂端」,不變鬆。
- **合過主線再推**:`t_prepush_merged_main_block_range` 釘住起點是合進來的主線頂端,分支自己加的高風險檔照擋(③)。
- **新分支首推**:沿用原行為。我讀 `_push_no_mainline` 與 `_push_pick_base` 的結果是只會更嚴,不會更鬆。
- **遠端舊值本機找不到**:`t_prepush_incremental_main_merge_start` ② 釘住「不問 push-range、照舊空樹」。
- **推標籤、刪除 ref**:掛鉤在 `pp_block_range_for` 與簽出提醒兩處都排除。簽出提醒有測試(S15 ③④);範圍函式的這兩個排除是舊行為,本包沒有新測試。
- **SHA-256**:`③b` 釘住空樹是該 repo 自己的空樹。
- **本機的遠端舊值**:分支名帶斜線或中文時,`@{push}` 的 `endswith("/"+分支)` 比對沒問題。
- **沒有專屬測試的形狀**:force-push 後遠端舊值本機找得到、一次推多個 ref、分離 HEAD 走掛鉤、只有 develop 的 repo 簽出分支時本機預設範圍。程式走起來都不鬆,但本包沒有測試鎖住它們。
  - force-push 找得到舊值的路徑:程式沿用舊行為(舊值..頂端),不是新退步。
  - 分離 HEAD:只有本機預設範圍一條(S7)有測試。
- **證據行號平移**:`_kt_sit_shift_evidence` 的邊界(材料第一行與最後一行、平移後落在新段端點、沒有 material、跨檔證據)在 S8 ④c 都有守住。

### 作者自報兩句的查證
- **「非 main 分支、沒有主線也沒有遠端時,本機 check 從空樹算」**:成立,而且在 `_codeloop_default_range` 的邏輯上是設計行為(已寫進 docstring)。
- **我實跑的一例**:建一個只有 `feat` 分支、沒有 main 也沒有遠端的小 repo,跑 `code-loop check`,結果是 tier=light 放行,因為內容只有一支 md。
- **對大型舊專案的影響**:未驗(沒造含舊告警的 repo)。我只在邏輯上推測,這種 repo 的本機 `code-loop pass` 機械兩道改為從空樹比,有可能要靠放行;這是設計取捨,不是測試缺陷。
- **「後備盲判票的合併放在 `_kt_bj_read`」**:成立。測試 ⑥ 守住「目標分支自己有票的段不被後備蓋掉、也不混進後備的仲裁票」。

### 圖譜鏡頭
`r2-impact.txt` 前 8 篇固定席的合約行我沒有逐條讀,所以不能就這八篇逐一答「不影響」。能說的只有:測試包本身沒有改動任何守衛的判準,只對齊新行為(S7 對照改到分離 HEAD、S⑤ 改簽出另一支頂端在本機 main 的分支)。

### 修補三問
1. **原問題修復效果**:新增的各測試(S1、S2、S3、S7–S15)在修後版本都過了我抽跑的子集。我沒跑修前版本,修前結果未判定。
2. **修補處的正常、錯誤與相鄰呼叫路徑**:本包可見的路徑都有測試;唯一缺口是 F1。force-push、多 ref、分離 HEAD 掛鉤這幾條相鄰路徑沒有專屬測試,未判定。
3. **新發現在修前、修後各是什麼結果**:F1 只能在修後版本驗,修前版本沒有這個函式分支,未判定。

未驗範圍:除 `-k codeloop_check_local_range` 與 `-k default_range` 兩個子集,其餘測試我沒跑;掛鉤的各形狀我是讀碼推走,沒有逐一用真實 git 重現。實驗目錄 `/tmp/lumos-seat-work/code-代碼審收尾順序/邊界-sonnet` 已照指令刪除。

總結:severity: minor
