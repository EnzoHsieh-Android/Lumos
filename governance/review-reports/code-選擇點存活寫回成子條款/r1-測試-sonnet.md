severity: major

我在複本上實際改壞主程式跑過一輪。多數改壞都被抓到:父條款判定、懶續行、縮排比較、型別表登記、第 3、4 層擋下等。下面三條是改壞後測試照綠的。圖譜鏡頭這次沒附固定席節點,我沒逐條答。

### F1 C# 範圍候選的「頂層上層去重」沒有任何測試守,第二次寫回會被擋
severity: major
blocking: 是
引句:「root, fake = _sub_cs_repo()」
file: `scripts/lumos:_situation_rule_cands_scope`(第一包 diff 內 `if n is not None and top not in [c for c, _n in cands]:`)

- **場景**:C# 寫回成子條款時,新子條款會抄父條款的 `[scope:N]`。同一範圍項第二次寫回時,S1 和它的子條款 S4 都帶 `[scope:1]`。去重一拿掉,候選變成兩條 S1、S1,工具回「解不出唯一的父條款」並離開碼 2。「唯一就自動帶」在第二次寫回就失效。
- **測試缺口**:`t_situation_rule_point_parent_csharp` 每個案例都是新夾具、只寫一次。`t_situation_rule_point_gap_csharp` 也一樣。S7 沒有同一份計劃連寫兩次的案例。Kotlin 那邊有「S1 加 S3」案例,C# 沒有對應的。
- **改壞**:把該行改成 `if n is not None:`。
- **照綠**:`t_situation_rule_point_parent_csharp` 7 passed,`t_situation_rule_point_gap_csharp` 4 passed,兩支全綠。
- **重現**:我在複本加了一支測試。夾具用 `_csr_repo(2, clauses=S1+S2+範圍節)`,先對 `Vm.cs:7` 帶 `--parent S1` 寫回並提交,再對 `Vm.cs:8` 不帶 `--parent` 寫回,斷言 rc 0 且 S4 的上層是 S1。原版 2 passed。改壞後輸出 `✗ zz second auto parent ok  rc=2`,1 failed。同一條路徑裡把 `_clause_top_parent(parents, x["id"])` 換成 `x["id"]` 也一樣會被擋,我沒另外實跑。

### F2 gov 統計與確認畫面的「跟判讀的層不同」判斷,測試資料剛好讓壞掉的版本印出同一句
severity: major
blocking: 是
引句:「選擇點人裁寫回 8 筆:子條款 3(覆蓋回指自動帶 1、範圍自動帶 1、人指定 1)」
file: `scripts/lumos:_render_gov_choice_ruled`(`off = sum(...)`);`scripts/lumos:_situation_rule_point_gap`(`off = layer is not None and _SR_GAPS[gap] != layer`)

- **gov --stats 那處**:S9 的八筆資料裡,②是 flag、spec-missing(對應 1)、layer 3,算「不同」。⑥是 flag、body-only(對應 2)、layer 2,算「相同」。比較式 `!=` 改成 `==` 後兩筆角色對調,總數仍是 1,整句字串逐字相同。
  - 改壞:`_SR_GAPS.get(r.get("gap")) != r.get("gap_layer")` 改成 `==`。
  - 結果:`t_gov_stats_choice_sub_clause` 4 passed,照綠。
  - 影響:這個數字是撤除條件(RETIRE-IF)讀的統計,現在沒有任何斷言能分辨它算對算錯。
- **確認畫面那處**:Kotlin 只測了「--gap 與判讀不同」(第 3 層帶 spec-missing)和「未判讀帶 --gap」,沒有「--gap 與判讀一致」的案例。
  - 改壞:`off = layer is not None`,也就是一致時也印「⚠ 帳上的判讀是第 N 層…這次由人裁定為需求缺口」。
  - 結果:`t_situation_rule_point_gap_kotlin` 10 passed、`t_situation_rule_point_parent_flag` 18 passed、`t_situation_rule_point_gap_csharp` 4 passed,全綠。
  - 對照:改成 `==` 時,Kotlin 那支會紅,因為第 3 層案例輸出不到那句。

### F3 計劃的「插完自驗」兩道檢查沒有任何測試走到
severity: minor
blocking: 否
引句:「check("S2 既有條款的上層跟插入前相同、新條款的上層是 S1", new is not None」
file: `scripts/lumos:_situation_rule_insert_sub`(`nparents.get(cid) != parent` 與 `bad = next(...)` 兩段)

- 計劃〈範圍〉2 寫了這兩道自驗:新條款上層不對、既有條款結構被改到就不寫。
- 把兩段各自換成不會觸發,`t_situation_rule_insert_sub_clause` 與 `t_clause_parents_structure` 都 18 passed、9 passed 照綠。
- 另外,我用隨機清單結構模糊測試跑了 3 萬筆,這兩道一次都沒被觸發,也沒有誤收。它們看起來是無法到達的防線,所以只標 minor。這兩條在預期值表 S2、S3 也沒有對應的列。

### F4 C# 沒有範圍候選時自己帶 `--parent`,`parent_listed` 該是 false 的分支沒有測試
severity: minor
blocking: 否
引句:「check("S7 自己帶的 --parent S2 不在範圍對到的條款裡 → 照寫成 S2 的子條款、印「不含 S2」、parent_listed false」
file: `scripts/lumos:_situation_rule_point_parent`(`or (label.startswith("計劃範圍") and st == "none")`)

- 這個 `or` 條件管的是「計劃沒有範圍項連到這支檔的家節點,人又自己帶 `--parent`」。現行行為是 `parent_listed=false` 並印「不含」。
- 拿掉整個 `or` 條件後,`t_situation_rule_point_parent_csharp` 7 passed、`t_situation_rule_point_parent_flag` 18 passed、`t_situation_rule_point_parent_from_reach` 14 passed,全綠。
- S7 的案例要嘛候選非空,要嘛沒帶 `--parent`,這個組合沒走到。拿掉後會變成 `parent_listed=null` 且不印警告。

### 其他確認
- **S1 至 S11 對應**:預期值表每列都有對到的測試。除上面幾處外,斷言驗的是結果,例如計劃行位置、事件欄位、gov 整句、離開碼加計劃與帳位元組不變,不只是「有印字」。
- **Kotlin 與 C# 分支**:兩邊各自走到自己的候選函式。C# 案例用假執行核心回 killed,形狀對得上既有 C# 測試的做法。
- **測試之間的狀態**:每支都用 `_ck_cleanup` 清自己的暫存,沒有共用狀態或順序依賴。
- **工具寫的帳**:`docs/.canary-log.jsonl` 和 `docs/.governance-log.jsonl` 新增列都是合法 JSON,沒有機密或不該進版控的內容。`verdict.json` 引用的 r2 報告檔都在版控裡。
  - 治理帳裡留著一筆 `spec-gate sources-missing hard:true` 的歷史擋下事件,之後已被通過的規格閘事件取代,無害。
  - 21:33 有兩筆內容近乎相同的 design-loop converged,也無害。
- **清理**:臨時目錄 `/tmp/lumos-seat-work/code-選擇點存活寫回成子條款/測試-sonnet` 已照整行指令刪除。我另外刪了自己兩次紅燈留下的 `gctl-run-d1qc06ry` 與 `gctl-run-5jyj9nxe`(`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下,無程序開著)。改壞實驗時還有幾次紅燈留下的 `gctl-run-*` 現場我沒記下目錄名,且同一資料夾有別的會談的幾百份,我沒法安全辨認、沒有用萬用字元刪,請編排者另行處理。

總結:最高 major
