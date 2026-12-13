severity: minor

整份 diff 逐 hunk 讀過,`t_csharp_lab_fixes2_*` 與 `test_test_quality_scan.py` 都已跑,全綠。沒有找到擋或放行的判定被改動。以下兩條 minor 都是新增的提示文字或標示帶出來的副作用。

**1. `lumos new project` 骨架內含不存在的 `[[Systems/X]]`,每個新計劃都帶一個壞連結**
severity: minor
blocking: no
佐證行:file: `scripts/lumos:37336`(骨架常數 `_PROJECT_BODY_SKELETON`,在 diff 的 `## 範圍` 提示句裡)
場景:
- 輸入:任何 `lumos new project X_計劃`,骨架原樣留著。
- 路徑:提示句 `lumos append <本篇> lands_in "[[Systems/X]]"` 的 `[[Systems/X]]` 沒放在反引號裡,所以被當成真連結。
- 結果:`lumos doctor` 的 [2/4] 印「有 1 個連結連到不存在的筆記:[[Systems/X]]」。
- 順帶:這個假連結會留在圖譜連結表裡,直到作者把提示句刪掉。
- 範圍:doctor 退出碼 0,只是警告,不擋提交。
- 測試沒抓到:`t_csharp_lab_fixes2_new_project` 只跑 `lint`,沒跑 doctor 的連結檢查。
重現:在裝了 `.lumos/config.json` 的暫存 repo 跑 `lumos --vault docs/x-knowledge new project 骨架_計劃`,再跑 `lumos --vault docs/x-knowledge doctor`。輸出有 `• [[Systems/X]]`。
引句:「開頭欄位的 lands_in 列出落點筆記(lumos append <本篇> lands_in \"[[Systems/X]]\")。」

**2. `_REQUIREMENT_LABEL` 擴充也改了 `pitfalls` 的輸出,多一層括號,而且沒有測試覆蓋**
severity: minor
blocking: no
佐證行:file: `scripts/lumos:71745`(`_pitfall_tier_review_lines` 用同一張表);`scripts/test_lumos.py:114740` 只檢查「單reviewer」「架構對齊」字樣。
場景:
- 輸入:`pitfalls` 判 standard 或 light。
- 結果:「這級仍要代碼審」那行從 `單reviewer(required)` 變成 `單reviewer(必派(缺席只提醒、問閘不擋))`,括號套括號。
- 範圍:只是閱讀性,沒有程式去解析這行。
- 分類:「只改訊息」的說法成立,但這個第二個呼叫端的輸出變了,diff 和測試都沒提。
重現:在 `scripts/lumos` 對任一 standard 的分支跑 `pitfalls --diff` 即可看到那行。
引句:「_REQUIREMENT_LABEL = {"required-gated": "必派(問閘會擋)", "required": "必派(缺席只提醒、問閘不擋)",」

**本案特定鏡頭(第 4 點)**
- **spec-gate 紅綠與風險分級**:未變。
  - `_spec_gate_verdict` 只把常數抽成 `_SG_NO_COUNT_WHY`,回傳值不變。
  - C# 支數那段只在 `n is None`、`k is not None`、判定是 red 或 green、`why` 等於該常數時才改 `why`。weak 與非 C# 不受影響。
  - 全程式沒有其他地方比對那句字串。
  - `_bt_cs_ran_count` 的比法與 `_bound_cs_judge` 相同,同名多筆都算進去,NotExecuted 不算。
- **keeps 一次全列**:仍會擋。`return out, True` 保留,只多印一段提示。`late` 只在計劃沒進 git 的分支裡算。提示句「提交計劃之後一樣會擋」跟 `bad` 那條的語意一致(計劃提交前的樹找不到測試名)。
- **掃描器略過 `bin`、`obj`**:
  - 只剪「根目錄之下的子目錄」(`os.walk` 的 `dirs`),所以根目錄本身叫 `bin` 或祖先路徑含 `bin` 不受影響。
  - 放在 `bin/` 底下的 Python 測試會漏掃,但 `--help` 的排除清單由 `EXCLUDED` 自動帶出來,有明講。這個取捨可接受。
- **合併快篩**:`mg.plats[plat]` 的原因字串仍是「指令形狀不支援」。補充只接在 stderr 那行的 hint 後面,讀帳的程式不受影響。`(c.pentry or {})` 對 None 安全。
- **new project 骨架**:
  - 照抄不改的骨架判風險高,不會被誤判成風險低或條款已填;空依據表會被 S22 警告,但不擋;lint 0 error。
  - 唯一副作用是上面第 1 條的壞連結。
- 另外 `semgrep` 的 `FileNotFoundError` 分支涵蓋整個 `try`,包含 `path.open`。只有「檔案在探索到掃描之間被刪掉」這種賽跑情形會被誤報成找不到 Semgrep 執行檔。說不出現實輸入,不列 finding。

**固定席筆記**:這次沒有附固定席節點(鏡頭計算超時),不用逐條答。

總結:最高等級 minor
