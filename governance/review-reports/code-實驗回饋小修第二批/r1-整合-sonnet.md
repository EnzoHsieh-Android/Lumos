severity: minor

整合與知識同步鏡頭這輪沒有 blocker 或 major,共 3 條 minor(都不擋推送),另有 2 條不判成缺陷的補充。

**實跑:** `-k t_seat_check_` 32 項全過,`-k t_choice_range_accepts_empty_tree` 14 項全過。四篇 Systems 節點 `lumos lint` 都是 0 問題。8 支綁定測試名全部存在,每個 WHY 的綁定也對得上對應程式行為。

**I1**
severity: minor
blocking: 否
`docs/lumos-toolchain-knowledge/Projects/異常派工單回報輸入錯誤_計劃.md` [S1] 寫「派工單解析成非物件…應回 rc2」。這次起頂層陣列是合法形狀,`[]` 回 rc0 並判 vacuous,條款字面已經不成立。
- 該計劃及其 Verification 沒有同步,也沒標被取代。
- 新計劃的審計修正紀錄和既有測試 `t_s1_seat_check_bad_dispatch` 有交代這件事,但舊計劃條款沒有。
- 綁定測試仍綠,是因為這次把 `[]` 拿出了壞形態清單。

引句:「頂層空陣列 [] 現在認得(頂層陣列每個元素一席),改成 vacuous rc0」

**I2**
severity: minor
blocking: 否
`seat-check` 現在有新的 rc2 路徑(挑不到席、`--seat` 對上零席或多席),但多處仍寫「觀測恆 rc0」或「materials 空=vacuous 豁免」。
- `skills/lumos-code-loop/reference.md:95` 寫「觀測恆 rc0」。
- `skills/lumos-design-loop/reference.md:95` 寫「materials 空=seat-check vacuous 豁免」,沒提「頂層空但有席列材料、挑不到席」會 rc2。
- `scripts/lumos:86727` 的子命令 help 寫「觀測恆 rc0/輸入壞損 rc2」,漏了挑不到席 rc2。
- 這些地方原本就已漏寫輸入壞損 rc2,所以只是沒跟上,不是新矛盾。
- 05 手冊與 `--seat` 的 help 倒是有寫清楚。

引句:「恆 rc0(觀測不擋,升閘須另過 loop);輸入壞損與挑不到席 rc2 fail loud。」

**I3**
severity: minor
blocking: 否
`Android測試防竄改檢查_計劃` [S1] 綁的是 `t_tq_guard_skip_added`,新增的 `@Config(minSdk/maxSdk…)` 與 `@Config(sdk = …)` 不算這兩句,在該測試只驗了 `minSdk` 和 `sdk`。
- `maxSdk`、整字比對(`minSdkCheck`)、線性時間只在 `t_tq_config_sdk_not_skip` 驗,而它綁在 Systems/test-guard 的 WHY 與新計劃 [S6],沒綁 [S1]。
- 守得住,只是 [S1] 條款字面比綁定測試寬。

引句:「@Config(minSdk/maxSdk…)(`@Config(sdk = …)` 不算,見 [[Projects/實驗回饋小修第二批_計劃]])」

**逐項核對結果(都判一致)**
- **新舊行為殘留:** grep 全 repo(skills、手冊、help、README、ARCHITECTURE、其他 Systems 與 Projects)沒有再寫「`@Config(sdk` 算跳過」或「`lint-waive` 沒有 `--diff`」的。
  - `實驗回饋小修第一批_計劃.md:60` 是歷史紀錄,不算。
  - `skills/lumos-project-notes/commands/test-quality-standard.md`、`05` 與 `06` 手冊、Android 計劃的表格、[S1] 和第 138 行都已改成新說法。
- **seat-check 的 WHY:** 與 `cmd_seat_check`、`_seat_check_pick`、`_seat_check_materials`、`_dispatch_seat_elems` 一致。
  - 手冊說的檔名完全相等、三欄各算一次、不做後綴比對、先目前目錄再派工單目錄、讀不到就不判出界,程式都這樣做。
- **空樹縮寫:** 規格閘與 test-guard 的 WHY 與 `_range_start_sha` 一致,先試提交,解不到才認 7 到 40 碼前綴;`cmd_test_guard` 與 `lint-waive` 都有走共用函式。
  - SHA-256 的 repo 仍寫死 SHA-1 空樹,但原碼已有「另開 Issue」的既有說明,不算本批新增。
- **WHY 數字:** test-guard 的「8000 個重複 `@Config(` 要 1.8 秒」我自己重跑是 1.86 秒,相符。
- **讀派工單的其他地方:** 只有兩處,都不受影響。
  - `scripts/lumos:23074` 只用檔名分輪。
  - `scripts/lumos:23445` 的 `base_commit` 只讀頂層物件,對陣列形狀照舊略過,行為不變。
- **「改動裡完全沒有工具副本檔名就不算清單」這個捷徑:** 已寫進計劃第 61 行與審計修正紀錄,小改動閘和新增告警閘的程式註解也有,四篇節點的 WHY 沒寫,不影響行為。

**固定席合約逐條**
- **design-loop 的處置閘第五步(INVARIANT):** 不影響。這次只加了 seat-check 的一條 WHY 並改 `updated` 日期,處置閘邏輯與審材必須是 `.md` 計劃的判法沒動。
- **bound-tests-gate、guard-kill 兩條、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read:** 不影響。diff 沒動它們綁的測試與函式。
  - 被改的既有測試只有 `t_s1_seat_check_bad_dispatch`、`t_s1_seat_check_preflight_order`、`t_tq_guard_skip_added`,都不在這些合約綁定清單裡。
- **pitfalls-code-loop(RISK)與 loop-convergence-recording(RISK):** 不影響。新增的 WHY 只描述新增告警閘跳過工具副本,沒有碰收斂記帳。
- **殘留段:** 固定席檔裡這段是「算不出來」,我沒有自己補算,殘留問答合約這輪沒答。

沒有建任何暫存目錄,不需要刪除。
