severity: minor

整份讀完,我沒找到會讓某一類專案卡死、或照字面實作會放錯行為的問題。以下 9 條都是文件精度、訊息指引或回退寫法,逐條標明不擋。

1. 〈做法〉第 3 點 S18 的訊息,以及〈不做〉後面那行回頭條件,把「開 high 迴圈」當成所有專案都走得通的出口。其實沒有知識庫的專案(沒有 `docs/*-knowledge`)開不了迴圈。
引句:「訊息叫人開 high 迴圈審過再記,不審走 skip」
引句:「沒在用審查帳的專案遇到 high 的改動現在只能開迴圈或帶理由跳過」
file: `scripts/lumos:95686` `loop next`、`canary record`、`loop replay --freeze` 都要先 `find_vault`。找不到知識庫時印「找不到知識圖譜」並回 rc2(`scripts/lumos:95688`)。這類專案照訊息開迴圈會直接失敗,唯一出口是 skip。
file: `scripts/lumos:2221`、`scripts/lumos:80342` `_gate_event` 與 `_codeloop_gov_log` 在沒有 `docs/` 時什麼都不寫。這類專案的 `pass-refused:high-needs-loop` 與後續 skip 都不會進治理帳。2027-03-01 那條回頭條件要數這兩種事件,對這類專案數不到。
file: `scripts/lumos:80192` CI 的乾淨 checkout 讀不到本機紀錄檔,治理帳又沒事件,所以 skip 在 CI 看不見。這是舊有狀況,不是新規則造成的,但訊息與回頭條件都沒講。
severity: minor
blocking: 否。skip 在本機仍走得通,CI 看不見 skip 是新規則之前就有的問題。

2. 〈做法〉第 2 點「紀錄沒有迴圈編號」那種情況,給的補救對舊版工具寫的本機紀錄是錯的。那位使用者其實已經用 high 迴圈審過,只需要更新工具後重跑 `pass --loop`。
引句:「補救是開 high 迴圈審過再記通過,不審就走 skip 帶理由」
引句:「最常見的是 CI 已是新版、本機安裝版還是舊版:補救是更新工具後重新記通過」
file: `scripts/lumos:80190` 本機紀錄檔存在時優先於治理帳。舊版工具寫的紀錄檔沒有 `loop` 欄位,會落進「沒帶審查迴圈」這句,即使治理帳事件的 nodes 其實有迴圈編號。〈實務隱患〉寫對了補救,但實際印出的訊息會叫人重審一次。
severity: minor
blocking: 否。重跑 `pass` 這條路仍通,只是訊息指引錯。

3. 在甲工作目錄審查、到乙工作目錄記通過,對消費專案是走不通的。S18 的兩條出口(重開迴圈或 skip)都沒提到「回有審查帳的那個目錄記通過」或「把帳複製過去」。
引句:「審查帳在消費專案預設不進版控,新開的工作目錄或新 clone 就是沒有帳」
file: `scripts/lumos:80527` 沒有 `docs/.canary-log.jsonl` 時,新規則在 high 上一律拒絕。在乙目錄只能重開迴圈重審或 skip。
severity: minor
blocking: 否。設計明講接受這個代價,只是訊息少一條現成的出口。

4. S14 只列了另一篇計劃的相容段與兩行回頭條件,漏了三處在 high 上變成不實的說法:S2 條款、〈不做〉第一條、不選理由那一句。〈做法〉第 5 點也把決策紀錄與 WHY 行的出處混在一起講。
引句:「這份在 high 的改動上把它改成擋,是對那一段的修正,實作完成時在那一篇補一行說明並連回這裡」
file: `docs/lumos-toolchain-knowledge/Projects/留痕驗過審查_計劃.md:91` S2 寫「沒有審查帳時帶不帶 `--loop` 都應成功」,綁測試 `t_codeloop_pass_no_ledger_unchanged`。新規則在 high 上推翻它。該測試的夾具不是 high,所以仍會綠,條款卻已不實。
file: `docs/lumos-toolchain-knowledge/Projects/留痕驗過審查_計劃.md:105` 〈不做〉寫「不改 `code-loop check` 與 CI 的判定」,新設計正是要改。
file: `docs/lumos-toolchain-knowledge/Projects/留痕驗過審查_計劃.md:44` 「pass 不算 tier」這個不選理由在新設計下不再成立。「只在 high 要求」這個選項在原本豁免的沒帳專案上其實被採用了。d1 的 `valid: true` 沒被翻,但三處都該在 S14 列入同步。
severity: minor
blocking: 否。

5. 〈回退〉的「完整:revert 實作提交」沒提另一篇計劃踩過的帳檔衝突。
引句:「完整:revert 實作提交。紀錄多出的兩個欄位與兩種拒絕事件留在帳裡無害」
file: `docs/lumos-toolchain-knowledge/Projects/留痕驗過審查_計劃.md:127` 同類改動的回退節寫明不要 `git revert` 功能提交。原因是功能提交含只追加的審查帳,後面又有帳本提交,revert 會在帳檔衝突。
file: `git log -- docs/.canary-log.jsonl` 功能提交通常會碰到 `docs/.canary-log.jsonl`,這份計劃的實作提交會一樣。本機用環境變數那條路沒問題,這句只是在回退不乾淨處過度承諾。〈已排除:不可逆〉那句「revert 即回到修改前」同理。
severity: minor
blocking: 否。

6. 〈審計修正紀錄〉裡 r1 的兩條舊說法與現在的正文矛盾,沒有標「已被 r2 取代」。這兩條的實際取代說明散在 r2 條目裡。
引句:「改成無編號紀錄一律照舊算數並印沒驗,推送閘完全不碰審查帳」
引句:「帶值改用既有的函式屬性方式,不動三支函式的回傳形狀,既有測試的替身不用改」
file: `governance/review-reports/高風險改動要高風險審查留痕/r2-intake.md:18` r2 已確認這兩點被推翻。正文已改對,r2 紀錄寫了「改成」,所以接手的人讀得出來,但 r1 條目本身仍是現行語氣。
r2 逐條「已改」我都回正文核對過:統一規則、S18、S5、帶值回傳與參數、環境變數提醒與事件、S13、S16、S17、S12 輸入、起點說法、CI 用哪份工具,全部到位。
severity: minor
blocking: 否。

7. 統一規則的字面與〈做法〉第 2 點的欄位處理不一致:規則只看定錨分級,細則卻要求同時有迴圈編號。
引句:「狀態是通過,而且紀錄上的定錨分級剛好是 high」
引句:「有定錨分級卻沒有迴圈編號,照沒有迴圈編號判」
一筆手寫的「通過加 `anchor_tier: high`」無迴圈編號,照統一規則放行,照細則擋下。S16 的測試以細則為準,所以實作會是擋,但統一規則那句該補「且帶迴圈編號」。
severity: minor
blocking: 否。

8. 〈做法〉第 1 點對既有測試與 PRIOR-ART 的說法有兩處與現況不符。
引句:「用三項解包 `_codeloop_pass_verify` 的地方都要跟著改」
引句:「最小解在既有層:紀錄多帶一個迴圈編號,比對用現成的定錨分級算法,不新增機制」
file: `scripts/test_lumos.py:158702` 到 `scripts/test_lumos.py:158711` 測試總檔裡沒有任何地方直接呼叫 `_codeloop_pass_verify`(`grep -c pass_verify` 得 0)。實際要改的只有 mech 的布林替身(158704、158709)與 gate 的兩項解包(158706、158711)。正文有「實作時先搜出全部再改」的保險。
PRIOR-ART 還停在「多帶一個迴圈編號」,其實現在多兩個欄位,另有兩種新拒絕。
severity: minor
blocking: 否。

9. 〈做法〉第 2 點要把「留痕狀態無效」「留痕過時」兩句換成新原因句,但沒規定新原因句要不要保留「tier=high 且」開頭。
引句:「推送前掛鉤的總結句與 CI 那一步的錯誤訊息不改」
file: `scripts/hooks/pre-push:683` 掛鉤只在輸出含「tier=high 且」時才自動記 `push-gate-unreviewed` 逃逸帳。
file: `scripts/lumos:92304` 現有兩句都帶這個開頭。新句若不帶,tier 錯配的擋下就不會進逃逸帳,而且沒有任何 S 條款或測試會發現。S14 該補一句,新原因句保留或刻意放棄這個開頭。
severity: minor
blocking: 否。

**附帶判斷**

- 附帶的 Issue〈高風險改動用輕量審查通過也能推送〉:修好條件是「拿定錨 light 或 standard 的迴圈通過紀錄推送會被擋,並印出要開 high 迴圈的指令」。這份設計(S1、S2、S12)吻合。
- `Systems/pitfalls-code-loop` 沒有掛合約。這份設計不破壞它宣稱的行為。

**實務隱患逐類**

- 守衛面:判錯方向有兩種,已有 S3 與 S13 各蓋一邊,我沒找到第三種。
- 取得時間與時區:`%cI` 帶時區,`_loop_ts_key` 對不帶時區或讀不動的回 None,與「往擋的方向判」一致。
- 併發與多工作目錄:見第 3 條。
- 金流、對外送出:無,理由同設計所列。
- 不可逆:新欄位與事件只追加,對舊版工具無害。revert 的實務衝突見第 5 條。
- 這個 repo 自己(審查帳進版控):走完一輪 high 迴圈、記通過、提交帳本、推送、合併、主線 CI,每步在新規則下紀錄形狀與判定都對得上。S9 的追尾豁免與 S11 的合併那一側也接得上。
- 手冊 `skills/lumos-code-loop/SKILL.md` 第 63 行教人「`loop next --tier` 照 `pitfalls --diff` 算出的分級給」,與新規則一致,我沒找到會撞新規則的句子。
- 誰會寫或讀「通過」紀錄:寫入只有 `cmd_code_loop` 的 pass(`scripts/lumos:92870`)。讀取是 `_codeloop_read`、`_codeloop_read_from_ledger`、合併那一側,以及只看 nodes 的 `_loop_close_stamps`。每個在新規則下都對,`_fix_check_status` 只用版本有效性、不看分級。
- 工具自裝檔不用代碼審:這是分級階段就跳過的檔,不是通過紀錄,新規則碰不到。
- 規格閘的輕量設計審是設計審,不是代碼審紀錄,也碰不到。

最嚴重等級:不擋;blocking 共 0 條。
