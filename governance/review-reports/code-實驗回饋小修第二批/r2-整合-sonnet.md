severity: minor

整合與知識同步鏡頭:查到 4 條都是措辭或殘留不一致,沒有照文件做會做錯的 major。我沒有跑測試,只靠讀程式與文件對照。

**逐項判定**
- **roster 照舊跳過**:程式與計劃、條款 S10 一致,`_roster_dispatch_entries` 對扁平而沒有 `auditor` 的派工單照舊跳過。
- **工具副本狀態只算一次**:程式與計劃一致,S11 與 `_vendored_range_states` 對得上。
- **孤立代理字元**:`_seat_check_materials` 仍用 `os.fsencode` 驗路徑,只在 `_seat_check_say` 處理印出,沒有推翻異常派工單計劃的決定。
- **lint-new 起點**:`_lint_new_verdict` 改走 `_range_start_sha`,與計劃範圍 4、天花板 7 一致。
- **用語**:兩份 skills reference.md、seat-check 與 lint-waive 的 `--help`、`05-設計審查迴圈.md`、`06-代碼審與推送.md`、`test-quality-standard.md`、Android 計劃的 [S1] 與表格列,都已同步成新行為。
- **測試**:13 支條款綁定的測試名在 `scripts/test_lumos.py` 都存在。
- **殘留**:`governance/residual-index.json` 在這段範圍沒有改動,治理帳也沒有 residual 列。這次新增的殘留問答沒有換編號或改字重問。
- **修補殘句**:沒找到「加了又撤、撤不乾淨」的殘句。
- **圖譜鏡頭固定席**:`design-loop`、`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read` 的合約不受影響,因為這份 diff 沒有動它們守的程式路徑。`design-loop` 的處置閘合約只管審材格式,seat-check 改動不碰。`pitfalls-code-loop` 與 `loop-convergence-recording` 的 RISK 節點同理。`loop-convergence-recording.md:218` 的 REVISIT 說 roster 還沒回每席材料,仍然成立,因為 roster 這次沒改成回材料。

**發現**

I1
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:139`,另 file: `scripts/lumos:16757` 附近的註解
計劃〈範圍〉1 已改正為:歷史維度的落點與逃逸帳看的是計劃連的落點、不看改到的檔,不受影響。規格閘新 WHY 與 `_small_change_check` 的註解仍寫「歷史的落點兩項」吃濾過的清單。
實際上 `_sc_history` 只用 `all_files` 做裁判檔判斷,`own` 傳進去後沒有用,落點與逃逸帳看的是 `links`。
同一節點第 35 行的 KEY 寫「歷史(裁判檔=錨點清單+scripts/hooks/」,沒有提新增副本的豁免,也沒更新。
引句:「小改動閘的擴散、相對量與歷史的落點兩項不算原封不動的工具副本」

I2
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Systems/design-loop.md:63`,另 file: `scripts/lumos:39921` 附近 `cmd_seat_check` docstring
`design-loop.md` 同一節點有兩句互相矛盾:第 63 行的舊 KEY 寫「空 materials vacuous 豁免/恆 rc0 觀測」,新 WHY(第 91 行)寫「挑不到而有席列了材料 rc2」。
`2026-08-06_驗證層自證三件S1S3落地.md:17` 也寫「恆 rc0」。
`cmd_seat_check` 的 docstring 自己寫「恆 rc0……;輸入壞損與挑不到席 rc2」。
照舊 KEY 做,收貨流程會以為 seat-check 不會擋。
引句:「恆 rc0(觀測不擋,升閘須另過 loop);輸入壞損與挑不到席 rc2 fail loud」

I3
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/異常派工單回報輸入錯誤_計劃.md:35`
[S1] 已改成頂層陣列合法,但同一份計劃的〈做法〉1 仍寫「驗 JSON 頂層必須是 dict」。
對應的 Verification `Verification/2026-10-06_異常派工單輸入驗證.md:25` 仍寫「真實JSON非物件、錯形態清單……回rc2」。
頂層陣列現在不回 rc2,計劃內文與條款自相矛盾。
引句:「當派工單解析成既不是物件也不是陣列(頂層陣列每個元素一席,空陣列照 vacuous」

I4
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/實驗回饋小修第二批_計劃.md:56`
計劃〈用詞〉把裁判檔定義在 `_sc_history`,〈範圍〉1 說「`_sc_history` 為此多收範圍參數」。
裁判檔判斷實際搬進新抽的 `_sc_judge`,`_small_change_check` 濾完為空時直接 `return _sc_judge(...)`。
計劃全文沒出現 `_sc_judge`,讀計劃找不到判斷落在哪個函式。
引句:「def _sc_judge(rr, files, git_range=None, states=None):」

臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r2-整合-sonnet` 已刪除。

最嚴重 severity:minor;blocking 共 0 條
