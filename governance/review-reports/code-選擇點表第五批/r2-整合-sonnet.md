severity: minor

我逐項核對了修補後的計劃、程式、規則、樣本、型錄、測試和兩篇 Systems 筆記,沒有 major 以上的發現。內容與上一版相同,只重排 finding 的格式。

**已驗的事實**
- 我在 `/Users/enzo/harness/lumos-lab-followups` 實跑了六組測試,全綠:
  - `-k choice_points_batch5`:31 通過。
  - `-k choice_samples_batch5`:47 通過。
  - `-k choice_table_batch5`:8 通過。
  - `-k choice_samples_batch3`:44 通過。
  - `-k choice_points_batch3`:37 通過。
  - `-k choice_points_batch2`:8 通過。
- 第三批與第二批既有測試沒被弄紅。
- 型錄〈統計〉寫「選擇點表:71 列」,README 寫「共 71 列」,兩邊與 55 + 16 一致。
- 型錄有「第五批翻案:」那一行。`t_choice_table_batch5` 的 `_cb5_saveable_listed` 判法也是檢查這個開頭,而且該測試有合成的壞例和好例。
- 計劃〈預期值表〉新增的兩列 S1,各有測試在驗:
  - 「檔頭沒有任何 import → 不補」。
  - 「Flow 列只有 `kotlinx.coroutines.*` → 不補」。
  - 兩列都在 `t_choice_points_batch5_saveable`,條款 [S1] 的 `[test:]` 綁的也是這支。
- 計劃 S5 改固定列號(C-56 到 C-71,跟表取交集),與測試的 `_CB5_IDS` 和 `_cb5_ids` 一致。
- 計劃 S6「第五批翻案」與型錄、`t_choice_table_batch5` 一致。
- 兩條新 WHY 綁的測試都存在:
  - Systems/規格閘的別名 WHY 綁 `t_choice_points_batch5_also_edges`。
  - Systems/kotlin規則包的第五批 WHY 綁 `t_choice_samples_batch5`。
- 規則包 WHY 的實測數字我自己重算過,與筆記一致。用 `ast-grep scan --json=stream` 跑 `api.yml` 的真規則,C-60(inclusive 巢狀 200 層)是 192450 位元組,C-70(doWork 500 行)是 284476 位元組。
- 規格閘 WHY 的行為描述與程式一致。`_situation_rule_import_path` 抽成共用,別名會先剝掉再比。有無關萬用 import(`java.util.*`)時也會補,測試有釘。

**finding**

finding 1:文件措辭落後程式。
- file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:137`(同樣的話在計劃〈天花板〉第 6 條)寫「兄弟套件本身與它的上層套件不算」。
- 但 `scripts/lumos` 的 `_choice_also` 已刪掉 `p[:-2] != pkg`,兄弟套件本身的萬用 import 現在算進 `lower`。
- 程式註解自己寫「算進來也無妨,下一步判兄弟寫法已可用、不補」,所以輸出不變,只是文字沒同步。
- 歸因:有證據的原有漏查。這個 hunk 在修後版本才出現,但 WHY 與〈天花板〉兩處沒跟著改。
- 查證:`git diff 01f2a8179 4b45f2d9c -- scripts/lumos` 可見該行被刪。

severity: minor
blocking: 否
引句:「單獨 import 了別的套件的同名,或萬用 import(兄弟套件的上層套件不算——」

finding 2:測試 docstring 的計數過時。
- `t_choice_points_batch5_saveable` 寫「判準來源:計劃預期值表 S1 六列」。
- 計劃現在 S1 有 8 列(第 148–155 行)。
- 歸因:有證據的修復回歸。這次補兩列 S1,docstring 沒跟著改。

severity: minor
blocking: 否
引句:「判準來源:計劃預期值表 S1 六列與範圍 3」

finding 3:稱呼統一不完整。
- 計劃的 S5、S7–S10 條款和〈回退〉仍用「Android 批」(第 133、135–138、187 行)。
- S6 與型錄已改「第五批」,同一篇計劃兩種叫法並存。
- 沒有任何測試靠這個詞比對,只是用詞不一致。
- 歸因:有證據的修復回歸,批次稱呼統一時漏改。

severity: minor
blocking: 否
引句:「當 Android 批樣本檔跑過選擇點樣本核對,表裡還在的每條 Android 批規則」

**三問回答**
1. 原問題的修復效果
   - S1 兩個新邊角:實跑 `t_choice_points_batch5_saveable` 和 `t_choice_points_batch5_also_edges`,都綠。
   - S5 固定列號:`t_choice_samples_batch5` 47 條綠。
   - 這些測試通過只證明目前行為成立,不證明修前確實紅。我沒有對修前版本重跑,「修前紅」留未判定。
2. 修補處的正常、錯誤與相鄰呼叫路徑
   - 正常:rememberSaveable 單獨 import、萬用 import、已有 `runtime.*` 或 `runtime.remember`,補不補都符合表。
   - 錯誤:沒有任何 import、`kotlinx.coroutines.*` 上層萬用,都不補。
   - 相鄰:Flow 列逐一 import 照舊補,第三批與第二批測試綠。
   - 別名:`_situation_rule_has_import` 改用共用拆法後,行為與舊版等價,沒有可見回歸。
3. 新發現同一案例在修前與修後
   - 三條都是文件字面問題,沒有可執行重現,修前修後沒有行為差異。

**未驗範圍**
- 沒有跑不帶 `-k` 的全套測試。
- 沒有重算 Systems/kotlin規則包 WHY 裡「工具鏈外」的歷史數字(例如巢狀 300 層 remember 的 444MB)。
- 沒有核對兩個真實專案的實測門檻(Verification 筆記不在這次修補差異內)。

**固定席逐條**
- Systems/kotlin規則包:兩條 WHY 與型錄、樣本、規則對得上,不影響既有合約。
- guard-kill、bound-tests-gate、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read:這次修補只動 `_situation_rule_*` 與 `_choice_also` 及選擇點測試,沒有碰這些節點宣稱的 INVARIANT 路徑。不影響。
- pitfalls-code-loop、loop-convergence-recording:修補沒改 pitfalls 與迴圈收斂的程式,不影響。
- 「這次新增的殘留」:鏡頭沒算出來。我查了 `git diff --stat 1e565ed85 4b45f2d9c -- governance/residual-index.json`,沒有輸出,所以範圍內沒有殘留索引變動。`docs/.governance-log.jsonl` 只多了表態 0 題與 anchor-approve 兩列。問答沒有換編號或改字重問。

最嚴重 severity:minor;blocking 共 0 條
