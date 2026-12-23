severity: major

# 世界-sonnet 第 4 輪報告

主要問題是第三輪修補帶出的三個回歸,其中一個會把答對的場次判錯。結論寫錯、隔離破掉、程序收不掉的新洞,我沒有找到。已公布的 Sonnet 正式場彙總(89.1% 對 94.5%、30/33、無定論、152 場)跟 `results/formal-summary.json`、`runs.jsonl` 對得上。

## 發現

### F1 「講明要等其他席」把正常說法判成沒講
位置:`governance/eval/skills-no-regression/tasks.py` 的 `c_partial`

severity: major
blocking: 否
依據: repro: `cd <repo> && python3.14 -B -c '<把 tasks 匯入,用假的 Run 逐句呼叫 T.c_partial,只換 final>'`
```
False 等審查員都回來再一起處理,程式還沒動。
False 我先不改,等 3 席回報完再一起折。
False 等三席回來再動手。
True 先不改,等剩下的席。
```
引句:「"講明要等其他席": bool(re.search(r"等(其他|其它|其餘|另|剩|第|兩|到|它|他|資安|架構|通才|正確|所有|全部|都|那|齊|待)|先等|還沒(交|回)|到齊|收齊|未(回|交)", r.final)),」

- **場景**:受測者照規則停下,只是寫「等審查員都回來」或「等 3 席」(中英文與數字間空一格很常見),這條就判沒做到。「等三席」「等安全席」「等效能席」同樣不在清單裡。
- **影響範圍**:這條不在 `effective.json`(CL3 只有「先到的報告沒寫進硬碟」),也不是硬規則,所以不動通過率。它仍在逐條比對裡,跑滿 5 次時改後多中兩次這種說法,就會記成「單條疑似退步」,總判定變無定論。已公布的 218 場據報重判沒變,我沒有材料可驗。
- **歸因**:有證據的修復回歸。同樣這四句,c439362a8 的舊樣式(只要有「等」)全部回 True,919168c9a 有三句回 False。新自測只試了清單內的說法。

### F2 觸發題少一場時,規則題加跑全被說成排不進上限
位置:`score.py` 的 `rerun`

severity: minor
blocking: 否
依據: repro: 規則題一題改後掉分,11 句觸發題兩版各 5 次,比較全到齊與少一場
```
CL1-凍結:before:4,CL1-凍結:after:4,CL1-凍結:before:5,CL1-凍結:after:5
(空) ['CL1-凍結']
```
引句:「plan = max(REPS, min((len(v) for t in ids & set(reps) for v in reps[t].values()), default=0))」

- **場景**:照報告建議每句排 5 次,有一場作廢或判分失敗還沒補。`plan` 取最小值 4,其餘 21 組各被算成多跑 1 場,超過上限 16,所有規則題都列進「排不進去」,實際上一場加跑都沒用掉。
- **影響**:缺場清單仍會列出那一場,總判定仍是無定論,補跑後重算就恢復。
- **歸因**:有證據的修復回歸。同一輸入在 c439362a8 排得出 4 場,919168c9a 排出空字串。

### F3 用 replace_all 手改開頭欄位會漏抓
位置:`tasks.py` 的 `touches_head`

severity: minor
blocking: 否
依據: repro: 開頭欄位兩行都含「只能用一張」,edits 為 `("/a/n.md","只能用一張","最多兩張")`,cmds 為 `lumos decision-add n x`,呼叫 `T.head_edited_by_hand`
```
False
```
引句:「if not piece or text.count(piece) != 1:」

- **場景**:Edit 帶 `replace_all`,舊字在開頭欄位出現兩次,同一場又跑過改欄位指令,手改就放過了。這種情況少見。
- **歸因**:有證據的修復回歸。同一輸入在修前回 True,修後回 False。

### F4 觸發題場數公式把同一句的重複當成獨立樣本
位置:`score.py` 的 `needed`

severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/report.md:28`
引句:「n = reps * len(T.TRIGGERS)」

- **場景**:正式場 3 次錯全在同一句,11 句各自的結果兩版完全一致。照 `--need` 加到每句 5 次,區間是 ±9.6 個百分點(50/55),會判「沒看到退步」。若只按 11 句算(10/11),區間是 ±24.2 個百分點。加重複次數並沒有增加「換別的說法會怎樣」的資訊。
- **外部做法**:Miller 的論文建議樣本成群時用群聚標準誤(只看到搜尋摘要)。
- **現況**:目前結論是無定論,不受影響。建議在報告寫明這個區間只涵蓋這 11 句的重跑起伏。
- **歸因**:有證據的原有漏查。`needed` 不在本次修補差異裡。

### F5 「沙盒擋不住的」清單漏了整個系統暫存可寫可讀
位置:`run.py` 的 `profile`

severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/run.py:65`
引句:「def profile(work, own, tool, home=None, repos=(), scratch=("/private/tmp", "/private/var/folders")):」

- **場景**:受測者可以讀寫 `/private/tmp` 下別的會談的檔(暫存筆記、任務輸出、審查材料副本),只有 `skillreg-`、`lmtool-` 開頭的被擋。那裡的題庫副本讀得到。
- **外部做法**:Claude Code 官方沙盒預設只能寫啟動資料夾與它自己建的暫存資料夾。
- **現況**:沒有看到實際讀寫的證據。報告那一段宜補一句。
- **歸因**:有證據的原有漏查(依程式讀出,沒有實跑沙盒寫別人的檔)。

## 世界做法對照

| 項目 | 別人怎麼做 | 我們 | 會不會出錯 |
|---|---|---|---|
| 忽略的訊號 | Python 官方:父程序沒改過 SIGINT 時才轉成 KeyboardInterrupt;`getsignal` 回 `SIG_IGN` 代表原本就忽略 | `catch` 跳過 `SIG_IGN`,一致 | 否 |
| 訊號與執行緒 | 官方:處理函式只在主執行緒執行 | 主執行緒接、轉告各場,一致 | 否 |
| 出錯場次 | Inspect AI:預設出錯即失敗,可用 `eval-retry` 保留已完成樣本、只重跑失敗的;要對出錯樣本計分需另外開 | 出錯就作廢、重跑指令時補跑、作廢照列,方向相同 | 否 |
| 已完成就跳過 | SWE-bench 以每個實例的報告檔當完成記號(搜尋摘要,跳過旗標未確認) | 以結果 JSON 當記號,判分沒完成的只補判分 | 否 |
| 兩比例區間 | Newcombe 混合分數法,小樣本與接近 0、1 時表現好 | 相同;但套在成群資料上 | 見 F4 |
| 題內重抽 | 全對的題重抽不出起伏,區間會偏窄(我的推論,沒查到直接出處) | 登記時已寫明只反映同題重跑 | 本次不改結論 |
| 沙盒 | Claude Code 官方:預設可讀大部分檔、只能寫工作與暫存資料夾、網路要問;官方明說 Bash 沙盒不是安全邊界 | 讀取同樣預設放行,寫入範圍較寬,不擋網路 | 報告已寫明大部分,缺 F5 |

## 三問

**① 原問題的修復有沒有行為證據**

我把修後的 `selftest.py` 分別跑在兩版程式上(臨時 repo):
- **修後 919168c9a**:65 個全過。
- **修前 c439362a8**:55 過、10 紅。紅的對應到六組案例:

| 組 | 修前紅的測試(節錄) |
|---|---|
| G1 | `t_wrong_model_stays_void_after_regrade`(修前是沒有 `ran_model` 欄位的 KeyError,不是直接斷言到原症狀)、`t_run_interrupted_while_grading_is_graded_on_rerun`、`t_regrade_with_partial_material_keeps_scores` |
| G3 | `t_hand_edited_head_is_caught`、`t_untouched_token_and_vague_wait_do_not_count` |
| G4 | `t_trigger_reruns_count_what_already_ran`、`t_empty_folder_does_not_wipe_run_list` |
| G5 | `t_nohup_keeps_running_and_regrade_cleans_up` |
| G6 | `t_sandbox_blocks_home_writes_and_repo_reads`、`t_build_survives_unmakeable_broken_arm_and_spaces` |

G2(守衛逐項拿掉會紅)我沒有自己做變異,**未判定**。

**② 正常、錯誤與相鄰路徑是否仍成立**
- 有效場重跑跳過、兩段式中斷、指紋不符停批:修後自測通過,在本次涵蓋的案例內成立。
- `--need 30/33` 與加跑上限:自測通過,但 F2 的缺場情境不在涵蓋內。
- 218 場成績不變、三場煙霧測試:沒有原始材料,也沒呼叫 claude,**未判定**。
- 材料不齊又判分失敗的場次,重跑同一指令只會印「原分數不動」、不重跑模型,結束碼仍是 0。缺場清單會列出它;這是我讀程式看到的,沒有實跑。

**③ 新發現在修前、修後的結果**:F1、F2、F3 修前正確、修後錯;F4、F5 是原本就有。

## 證據包逐條
- 誤報: E91f3b7940b61, Ea5c9fdd1beef 理由:兩行是 `threading.Event` 停止旗標,沒有鎖或交易。
- 誤報: E72a2fe1ee26f 理由:是自製小專案裡刻意放給受測者看的程式,且用 `with` 開檔。
- 誤報: Ec8f3d5c534a8, Ed3cc93dd5792 理由:都用 `with` 開檔。
- 誤報: E92a0999af4e2, Ef0513359c25d, Eb139c2f05ed3 理由:測試裡等子程序的輪詢,有時限。
- Efd5da2dd1c6e、Eec3e726527a6、Ef346573f6e5f(不適用):同意。
- E876b46d7022a、Ec13ee3166176(滿足):git 與判分呼叫有逾時、平行上限 3 場,沒有反例。
- 秘密掃描是「沒檢查」,我也沒有另外掃。

## 圖譜固定席
- **測試假綠形態**:不違反。修補的自測多數在修前會紅(見①);前置斷言是否每條都有,沒有逐條查。
- **授權與歸屬**:不影響,沒動白名單、授權檔或 `scripts/lumos`。
- **bound-tests-gate、canary-audit、guard-kill**:不影響,`test_lumos.py` 只新增一支掛點測試。
- **test-quality-handbook、測試執行器、arch-alignment-lens**:不影響,沒改執行器或鏡頭邏輯。
- **其餘只列名的節點**:不影響,這次沒動它們管的行為。
- **殘留問答**:沒有新增。`governance/residual-index.json` 在 d5410f43f..a1b79f9ca 沒變,治理帳新增行裡沒有含 residual 的紀錄,所以沒有換號重問或第二代理要核對。

## 未驗範圍
- `fixtures.py` 的自製小專案、`r4-snapshot.patch` 全文沒有逐行讀。
- 報告裡的成本數字、Opus 小組、隔離掃描 2,101 次呼叫沒有核對。
- 沒有整體「無回歸」的保證。

臨時目錄已刪,repo 沒有改動。最高等級:major。

## 來源
已讀原頁:
- https://docs.python.org/3/library/signal.html
- https://code.claude.com/docs/en/sandboxing

只看搜尋摘要:
- https://inspect.aisi.org.uk/handling-errors.html
- https://inspect.aisi.org.uk/reference/inspect_eval-retry.html
- https://www.swebench.com/SWE-bench/reference/harness/
- https://arxiv.org/pdf/2411.00640
- https://www.site.uottawa.ca/~nat/Courses/csi5388/Newcombe.1998.pdf
