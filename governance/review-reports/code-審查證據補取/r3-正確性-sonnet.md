severity: major

## F1 復原做不完時,實際的 repo 裡固定席節點還是附不上,不提證據的指令也被擋(be 卡兩題不適用)
severity: major
blocking: 是
引句:「當復原都做不完時派工,系統應在派工詞講明證據包沒附上,圖譜段與角色卡照附」
file: `scripts/lumos:51352`
依據: rule:Projects/審查證據不隨工作區取出_計劃#S29
歸因:有證據的原有漏查(修補有改善,但沒修完整)

1. **輸入**:瘦身工作樹,有一份半截證據加上「正在補」的記錄,`.git/index.lock` 還在。這就是 S27、S29 描述的狀態。
2. **走到哪**:派工鏡頭算圖譜段的呼叫鏈是 `_dispatch_lens_graph` → `cmd_impact_diff` → `cmd_impact` → `_impact_reverse_lookup` → `_refcheck_scan` → `_repo_top_dirs` → `_evidence_absent(repo_root, "governance")`。我用堆疊追蹤實際看到這一串。
3. `_repo_top_dirs` 不管 `governance/` 在不在磁碟上,都會問這一句。於是進 `hidden()`、做復原、失敗、整支擋下。這次修的 `mentioned()`「沒提到證據就不復原」在這條路上沒有作用。
4. **壞在哪(S29)**:掛鉤拿掉證據包重叫後,圖譜段仍然沒有,只有「鎖狀態未知」的說明,還叫人去檢查 `.warming` 鎖檔。真正的原因 `index.lock` 完全沒出現。
5. **壞在哪(S27「沒提到證據的指令不受影響」)**:`refcheck` 一份完全沒提證據的文件回 rc2。推送掛鉤會叫的 `impact --file scripts/evidence_sparse.py` 回 rc1。
6. **測試抓不到**:`t_evsp_hook_says_pack_missing` 用的小專案沒走到反查筆記這條路。它的圖譜段斷言又接受任何一句 `LUMOS-LENS:`,所以圖譜段整段不見也算過。`t_evsp_undo_failure_says_why` 只直接呼叫 `mentioned()`,沒跑任何指令。
7. **修法方向**:`_repo_top_dirs` 只在 `"governance" not in out` 時才問。改的時候要注意,`refcheck` 目前是靠這一次呼叫順便把半截檔復原的。拿掉之後,它引用到的半截檔要另外保證會復原。S29 的測試要改成用走得到反查筆記的情境,並斷言固定席段或一句明確的擋下說明。

重現(在我的瘦身複本裡,版本 377329d2):

```
f=<任一 *-intake.md 的證據路徑>; : > "$f"
記錄檔 .git/lumos-evidence.pending 寫 ["<f>"];  : > .git/index.lock
git update-ref refs/heads/main deb3f665…

$ 跑掛鉤(派工詞含 LUMOS-IMPACT / LUMOS-EVIDENCE / LUMOS-ROLE-CARDS: on)
[證據包] 證據包沒附上:它沒取出到工作目錄,也補不回來。照派工詞審查即可。
LUMOS-LENS:這次沒附固定席節點(範圍 ‹deb3…..3773…›);鎖狀態未知。
請檢查鎖 …/dispatch-lens/4384….json.warming。…
[角色鏡頭] …(圖譜段沒有)

$ python3.14 scripts/lumos refcheck noev.md --repo <複本>
擋下:[證據補取] 上一次補取證據沒做完:…git 索引改不了…index.lock': File exists.
rc=2
$ python3.14 scripts/lumos impact --file scripts/evidence_sparse.py
(同一段擋下訊息) rc=1
```

同一情境在修前(77e6006f):掛鉤 `(無輸出)`,`refcheck` 同樣 `rc=2`。

## 三問

**① 上一輪的重大問題修好了嗎?**

| 案例 | 結果 | 同一案例的兩版證據 |
|---|---|---|
| b1 記錄讀不懂 | **已修好** | 空記錄加一份只剩開頭 2 行的證據檔,跑 `refcheck`。修前 rc0,那份檔被移掉;修後 rc2,印出記錄位置,檔案原樣留著。另外 `-k evsp_b` 11 過 |
| b2 派工掛鉤講明證據包沒附上 | **講明這半修好;圖譜段那半沒修好(F1)** | 修前掛鉤無輸出;修後有「證據包沒附上」與角色卡,沒有圖譜段 |

次要兩條:

- **b4(關掉稀疏取出後寫完整)**:已修好。修前 `refcheck` 回 `line_out_of_range`、rc1,檔案停在 2 行;修後 rc0,檔案回到 20 行。我另外把入口那句 `tree.sparse or tree.pending` 改回 `tree.sparse`,`t_evsp_half_after_disable` 會紅。
- **b3(換行轉換)**:修後 `-k evsp_h` 16 過(含這支)。修前沒跑同一案例,對照未判定。

**② 修補有沒有弄壞別的行為?** 抽驗範圍內沒看到回歸。

- 拿掉 `index.lock` 後跑真的掛鉤,固定席節點照常附上。那次證據包顯示「檔不在」,是因為 `r3-evidence.json` 沒進版本庫,與修補無關。
- `-k evsp_unfetchable` 25 過,`-k evsp_entry` 2 過,`-k evsp_undo` 2 過。
- **沒驗(未判定)**:完整版與瘦身版逐字比對(`evsp_same`)、帳列與派工單跟隨那幾支、`-k dispatch_lens`、全套。

**③ 新發現在兩版各是什麼結果?** 見 F1。修前更嚴重(整段都沒有),所以不是這次修補弄出來的回歸,是沒修完整。

## 證據與固定席判讀

- **誤報:** Eec3c9d6a77db 理由:那是排隊鎖的輪詢,有 60 秒上限。
- **誤報:** Eaf7ca43ecd50 理由:單次執行的命令列工具,併發類題目依派工說明判範圍外。
- **棧別題** Efd5da2dd1c6e、Ef346573f6e5f、Eec3e726527a6、Ec13ee3166176:這次修補沒有新增非同步、並行、熱路徑或大量讀入記憶體的東西,同意「不適用」。
- **E876b46d7022a(外部呼叫)**:新增的 `checkout-index` 和 `cat-file --filters` 都是本機 git,不設時間上限,與既有的補取一致。
- **固定席節點**:
  - `lumos-cli-read`、`design-loop`、`lumos-cli-lifecycle`、`guard-kill` 的合約:這次修補沒碰搜尋濾網、處置閘、re-inject、kill 的離開碼與 JSON 輸出,不影響。
  - `pitfalls-code-loop`、`loop-convergence-recording`:沒動分級與記帳邏輯,不影響。
  - `slim-gen`、vendored 測試事故:沒改生成器,也沒改消費端測試套件,不影響。
- **角色卡**:be-api-compat、be-authz 這次沒有端點或對外資料欄位,不適用。擋下訊息多了固定開頭,唯一的機器讀者是掛鉤,兩邊已同步改。

實驗都在我自己那層目錄做,做完已用指定的整行指令刪掉。跑掛鉤和派工鏡頭時,lumos 可能在 `~/.cache/lumos/dispatch-lens/` 留下屬於那份複本的快取檔,我沒有去清。

最高等級:major。

結束
