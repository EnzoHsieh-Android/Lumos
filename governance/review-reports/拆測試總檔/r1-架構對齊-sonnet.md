severity: minor

## 四問逐答

**1. 分層與依賴方向:大致跟鄰居一樣。**
- 入口呼叫主程式函式是既有做法,測試總檔已經用 `_load_lumos_inproc()` 讀主程式的函式與常數(`scripts/test_lumos.py:104`、`:166`、`:179`、`:390`)。`_suite_text()` 呼叫 lumos 組單檔包不算新的跨層。
- 主程式認得測試檔路徑也有先例:`ANCHOR_FILES` 和 `_VENDORED_TOOLKIT` 本來就寫死 `scripts/test_lumos.py`(`scripts/lumos:47715`、`:45109`)。
- 唯一要補的是分檔清單由誰定義,見 F1。

**2. 命名、錯誤處理、離開碼:大致一致。**
- 驗簽不符回 1、參數錯或讀不到回 2,是 `cmd_anchor_verify` 既有慣例(`scripts/lumos:50231` 起),S7 回 1 一致。
- 治理帳照舊走 `anchor-approve` 事件(`scripts/lumos:50330` 起),計劃沒有改它。
- 偏離處見 F2、F3、F4。

**3. 第二種做法:沒有到引入第二種做法的程度。**
- 指路檔讓舊版判不符,對應分段帳的舊版說明行(`scripts/lumos:2030-2035`)。
- 讀簽章收成一支函式,對應分段帳的讀寫收斂(`scripts/lumos:2019-2022`)。
- 啟用方式與分段帳的差異見 F2。

**4. 落點:`lands_in` 兩篇不夠,見 F5。**

## 發現

### F1 哪些檔算分檔,計劃沒指定單一定義處
severity: minor
blocking: 否
1. 依計劃,列分檔資料夾的地方有三處:入口的載入器(範圍 1)、lumos 的單檔包組裝(範圍 2)、驗簽的該簽清單(範圍 4)。
2. 只有載入器寫了拒收規則(捷徑、子資料夾、別種檔名)。
3. 照字面各寫一份時,組包那份若用 `glob("test_*.py")`,遇到捷徑或子資料夾會照收或略過,安裝出去的單檔包就跟本 repo 實際跑的不是同一組。
4. 本專案的慣例是同一判法只留一份,例如整字比對只定義在 lumos、測試檔借用。建議寫明列檔與拒收只有一支函式。⚠ 入口能不能在載入期依賴 lumos,由作者裁。

引句:「`scripts/lumos` 加一支函式組出單檔包;入口的」
file: `scripts/test_lumos.py:104`

### F2 換簽章格式沒沿用分段帳的啟用前檢查
severity: minor
blocking: 否
1. 同類的格式切換是 `lumos ledger enable`。它先用 `_ledger_tool_too_old` 確認專案內附的 `scripts/lumos` 認得新格式,認不得就擋,一個檔都不動。理由是推送掛鉤和線上檢查跑的是內附那份。
2. 計劃的 `approve --per-file` 沒有這一步,也沒限定只有工具鏈 repo 能用。
3. 場景:消費專案的內附 lumos 還是舊版,代理用新版下 `--per-file`,換格式成功,之後每次推送都被舊版驗簽擋下。舊版還會因指路檔沒列掛鉤,叫人去改 `ANCHOR_FILES`(`scripts/lumos:50300-50312`)。
4. 這不會安靜放行,所以只列為一致性問題。

引句:「只由人或代理明確下;沒換過的專案照舊單檔、行為不變。」
file: `scripts/lumos:2718`

### F3 讀舊版本與寫簽章沒點名沿用既有函式
severity: minor
blocking: 否
1. 「簽章消失」要在三個版本讀一百多份簽章。既有的批次讀法是 `_nodehome_cat_blobs`(`scripts/lumos:65915`),它的說明明寫不要逐支 `git show`。照字面逐支讀,會多開三百多個 git 行程,而且推送與線上每次驗簽都付這筆。
2. 分岔點已有 `_lens_fork_point` 與 `_lens_default_base`(`scripts/lumos:73614`)。前者在沒有遠端主線時退回本機主線,計劃寫的是只比遠端主線。要講清楚用哪一支,不然容易另寫一份 `git merge-base`。
3. 簽章一檔一份後有一百多次寫入。既有原子寫是 `_write_bytes_atomic`(`scripts/lumos:41507`),而現行 `approve` 用的是 `write_text`,照抄鄰近程式會留下半份 JSON。

引句:「它跟遠端主線的分岔點三個版本來比,那時有指紋、現在整份簽章不在。」
file: `scripts/lumos:65915`

### F4 切檔界線表放進評測資料夾
severity: minor
blocking: 否
1. `governance/eval/` 放的是評測與量測程式、語料和結果。`merge_replay.py` 放那裡合理。
2. `suite_split_plan.json` 是 `scripts/` 工具的輸入設定。同類資料直接放 `governance/` 下,例如 `governance/test-durations.json` 與 `governance/anchor-baseline.json`。
3. 照字面做,改界線的人要到評測資料夾找工具設定。

引句:「照界線表 `governance/eval/suite_split_plan.json`(新增)」
file: `scripts/lumos:52354`

### F5 新程式檔沒有家,lands_in 兩篇收不下
severity: minor
blocking: 否
1. 範圍 7 與 11 新增 `scripts/suite_split.py` 和 `governance/eval/merge_replay.py`。兩支都是 `.py`,不在每支檔有家的排除清單(`scripts/lumos:65162`),提交前會被要求有家。
2. `Systems/測試執行器` 的負責範圍限定在 `scripts/test_lumos.py` 的執行入口。`Systems/anchor-integrity` 管的是驗簽。兩篇都不適合收切檔與接舊分支的工具。
3. 建議另開一篇(例如測試分檔工具)放 `suite_split.py`,`merge_replay.py` 一併指定家,並寫進 `lands_in`。
4. 消費端安裝改成單檔包,屬 `Systems/lumos-cli-lifecycle` 的範圍;推送前挑測試屬 `Systems/bound-tests-gate`。這兩處行為改了,寫回時也要落到對應篇。

引句:「切檔程式 `scripts/suite_split.py`(新增),四個子指令」
file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:6`

## 其他

我只審架構對齊,沒有做實驗,也沒有建暫存目錄,所以沒有東西要刪。repo 沒有改動。

總結:最高等級 minor,blocking 0 條。
