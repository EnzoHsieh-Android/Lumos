severity: major

**F1** 啟用事件用固定時刻,過 90 天舊版就看不到,S13 的測試也會自己變紅
severity: major
blocking: 是。不改的話,照寫會做出達不到 S13、而且到期變紅的系統。
引句:「治理帳放一筆合法的事件(固定時刻、固定內容、`hard` 為真)」
引句:「啟用後 90 天內會列出說明事件(舊版統計預設只看 90 天)」
1. 舊版 `gov` 按事件自己的 `ts` 篩:`cutoff = today - since_days`,預設 90。file: `scripts/lumos:23389`、`scripts/lumos:114300`
2. 時刻寫死在程式裡,所以可見期是「寫死的那一天起 90 天」,跟哪天啟用無關。
3. 消費專案在發版四個月後啟用,舊版治理統計一次都不會列出這筆。
4. `t_lsplit_old_reader_told` 照 S13 斷言舊版列得出來,跑測日超過固定時刻加 90 天就紅。
5. 固定時刻和「啟用後 90 天」不能同時成立。改用啟用當下的時刻,又會破壞「兩條分支各自啟用得到一模一樣的檔」。

**F2** 叫人手動改舊帳、看舊帳尾端、比對舊帳的指示沒有列進範圍
severity: major
blocking: 是。實作者只改「提交」字樣,啟用後照其他指示做會寫錯地方或找不到紀錄。
引句:「叫人提交治理帳的地方,啟用時改印 `docs/.ledger`(新增)」
1. 規格閘與選擇點寫帳失敗時,印「把下面這一行原樣加到 `GOV_LOG_REL` 尾端」。file: `scripts/lumos:101046`、`scripts/lumos:101745`、`scripts/lumos:101752`
   - 啟用後照做,行會加進舊帳,排在所有分段前面,留痕檢查再列一條「舊帳又長了」。
2. 同一批訊息叫人「先看尾端有沒有這一筆,沒有才加」。紀錄其實在分段裡,尾端看不到,於是重複補記。file: `scripts/lumos:101748`
3. 審查帳壞列叫人打開 `.canary-log.jsonl` 改那一筆。紀錄在分段裡時找不到;找到分段去改已封口的檔,又被範圍 7 列為竄改。file: `scripts/lumos:28052`、`scripts/lumos:30683`、`scripts/lumos:30713`
4. 修帳指令 `git diff HEAD -- docs/.canary-log.jsonl`(治理帳同型)看不到未追蹤的分段,已提交的分段壞掉也比不到舊帳路徑。file: `scripts/lumos:30309`、`scripts/lumos:47493`、`scripts/lumos:30156`
5. 紅燈版孤兒叫人用 `git log -p -- GOV_LOG_REL` 找回遺失那行,分段裡的行找不到。file: `scripts/lumos:74715`
6. 範圍 3 把各檔接成一串,所以 S13 與既有訊息裡的「第 N 行」在啟用後指不到任何實體檔的那一行。spec 沒規定訊息要換算成檔名加行號。
7. S9 的掃描測試允許「印字樣」函式列名豁免,這些地方不會讓它變紅。

**F3** 在已有圖譜的專案跑 `init` 會啟用,但不更新內附工具
severity: major
blocking: 是。照字面接線會做出推送永遠被擋的狀態。
引句:「`lumos init` 與 `lumos update` 會順手做;沒做過的專案新版照舊寫舊帳」
1. 輸入:消費專案已有圖譜、內附 `scripts/lumos` 是舊版、全機 `lumos` 是新版,跑 `lumos init`。
2. 已有 vault 且沒帶 `--force` 時,`init` 只刷紀律區塊、跑只加不覆寫的設定,不 vendor。`--no-hooks` 也一樣。file: `scripts/lumos:46256`
3. 照 spec,這一步順手啟用。
4. 之後全機新版 `code-loop pass` 寫進分段。
5. 推送掛鉤與 CI 跑的是專案內的舊 `scripts/lumos`,只讀舊帳,判成沒有留痕而擋下。file: `scripts/hooks/pre-push:199`、`.github/workflows/ci.yml:429`
6. 單獨跑 `lumos ledger enable` 同樣沒有任何內附版本檢查。
7. 〈實務隱患〉寫「啟用跟著專案內附工具的更新走」,範圍 6 沒有任何機制保證這件事。

**F4** 「`update` 順手做」在本 repo 走不到,升級第一次在消費專案也走不到
severity: major
blocking: 是。本案要解的就是本 repo 的衝突,照寫完成後本 repo 可能從頭沒啟用。
引句:「`lumos init` 與 `lumos update` 會順手做」
1. 本 repo 跑 `lumos update`:`root == src` 只做 reinject 就 return,不進 `_vendor_toolchain`。file: `scripts/lumos:44312`
2. 本 repo 跑 `lumos init`:走「當前就是 Lumos 來源本身」分支。spec 沒寫這條要不要啟用。
3. 九條範圍沒有一條寫「在本 repo 跑 `ledger enable` 並提交」。REVISIT 卻要求屆時衝突次數是 0。
4. 消費專案第一次升級:`update` 在同一個行程裡先 `git pull` 來源、再 copy 檔。執行中的仍是舊程式碼,裡面沒有啟用這一步,要到第二次 `update` 才啟用。file: `scripts/lumos:44263`

**F5** 停用不留痕,下一次 `update` 又啟用
severity: major
blocking: 是。實作者照寫,停用指令等於沒有持久效果。
引句:「`lumos ledger disable`(新增)是唯一的停用方法」
1. 消費專案跑 `lumos ledger disable`,分段與 `FORMAT` 整個刪掉,提交。
2. 之後為了拿別的修正跑 `lumos update`。
3. 範圍 6 說 `update` 順手啟用,判斷依據只有 `FORMAT` 在不在,所以分段帳又開起來。
4. 使用者沒有任何方式表達「這個專案不要啟用」。〈回退〉只處理連程式一起還原的情況,沒處理只停用。

**F6** 更新來源只髒帳本時,把分段列進聯集合併會讓整個還原指令失敗
severity: minor
blocking: 否。失敗方向是照舊擋下,不丟資料。
引句:「的判斷把分段資料夾裡的新增、修改都算帳本;有刪除就照舊擋」
1. `_pull_source_or_abort` 用不帶 `-uall` 的 `status`,未追蹤分段顯示成 `?? docs/.ledger/`。可併的路徑之後整批丟給 `git checkout -- paths`。file: `scripts/lumos:43984`
2. 我在臨時 repo 實測:清單裡混入未追蹤的 `docs/.ledger/`,`checkout` 回 1,報 pathspec 不匹配,舊帳也沒被還原。
3. 接著 `read_text` 讀資料夾,或第二次 `pull` 失敗,結果是照舊擋下。
4. spec 要寫明未追蹤分段不進 `checkout` 清單,原地留著即可。

**盤點對照(讀寫這四本帳的其他地方)**
- `governance/autonomous_loop/cross_audit.py` 與 `confidence_report.py` 也讀審查帳,範圍 5 沒列。它們拿到的是 `/tmp` 草稿區路徑,那裡不會啟用,不出錯。
- `orchestrator-prompt.md` 寫死的草稿區帳路徑同理。
- git 掛鉤(pre-commit、pre-push、post-commit)、Claude 掛鉤與 CI yaml 不直接開這四本帳,都經 `scripts/lumos`。
- `slim/` 已凍結,不列。
- 「照現有的」部分核過:簿記名單、共改排除、合併側讀帳、被忽略判定、度量暖機。暖機取第二早的時間,一筆固定時刻事件不會讓它失效,無 finding。

**固定席節點影響**
- `Issues/治理帳多個寫入者都沒上鎖`:spec 不改寫入方式,缺口照舊,未惡化。它的 `[repro:]` 看舊帳壞行,啟用後看不到新紀錄,結案或改版時要一併改。
- `Issues/治理帳與審查帳其他讀寫函式的硬化缺口`:讀寫收成一支會碰到它列的那幾支函式。行號語意改變併入 F2 第 6 點。
- `Systems/reversibility-governance-ledger`:它的 `count=7` 標記比對 `load(".` 與 `load(GOV_LOG_NAME` 的字面。S9 要求改掉這些字面,標記會跟著漂,要在同一次改動更新。範圍 9 只寫改到指過去。

**各節**
- 白話、需求、重述、為什麼、名詞、實測:已讀,無 finding。
- 範圍 1–4、7、8:本席立場內無 finding。範圍 5、6 見 F1–F6。
- 驗收條款與預期值表:S13 見 F1,其餘無 finding。
- 不做、天花板、依據來源:天花板的 90 天那句見 F1。
- 實務隱患見 F3,回退見 F5。

**實務隱患逐類**
- 守衛面:F2、F3。
- 相容:F1、F3、F4。
- 回滾:F5、F6。
- 併發:本席未另找到。
- 效能:本席沒有量測。
- 資源釋放:無,本設計沒有新的常駐程序或鎖。

我的臨時目錄 `/tmp/lumos-seat-work/帳本拆成分段檔/整合-sonnet` 已刪除,repo 內沒有寫入任何檔案。

最嚴重為 major;blocking 共 5 條(F1–F5),minor 1 條(F6)。
