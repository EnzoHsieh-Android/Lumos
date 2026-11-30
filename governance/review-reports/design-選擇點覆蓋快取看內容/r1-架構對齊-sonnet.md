severity: major

## A1 排除路徑名義上「沿用簿記清單」,實際另開一份第三種判準
severity: major
blocking: 是(專案已有兩份排除判準,這份再開第三份、又沒有單一源與防漂移守衛,屬引入第二種做法)
引句:「| 排除路徑沿用簿記清單 | 簿記檔與卷證資料夾本來就判成「紀錄不是碼」 | `scripts/lumos`(`_BOOKKEEPING_FILES`、`_BOOKKEEPING_DIRS`) |」

1. 專案裡「哪些路徑不算程式」已有兩份既有做法:
   - `_BOOKKEEPING_FILES` / `_BOOKKEEPING_DIRS`(`scripts/lumos:42560`、`scripts/lumos:42581`)。
   - `_NODEHOME_EXCLUDE_GLOBS`(`scripts/lumos:50143`)。它的註解寫「跟提交前掛鉤 should_exclude 的目錄排除同一份」,並有 `t_nodehome_required_files_definition` 逐字比對守著。
   - 其他消費者也都直接引用同一組常數,例如 `scripts/lumos:70678` 的 `_IMPACT_RECORD_DIRS = (*_BOOKKEEPING_DIRS, ...)`,以及 `scripts/lumos:14115` 的註解「代碼審 r1 架構席:自開正則=第二套判準會漂」。
2. 計劃的〈用詞〉排除路徑是:簿記兩表,加上「`docs/` 與 `governance/` 開頭」、「`.lumos/` 底下除 `.lumos/config.json`」。
   - 後兩項不在任何既有清單裡。
   - 它們一旦成立,簿記兩表就是它們的子集:`_BOOKKEEPING_*` 的每一項都落在 `docs/`、`governance/`、`.lumos/` 底下,所以「列簿記」其實是空轉。
   - 依據來源表把整套說成「沿用」,這不實。實際是第三份、只在 choice-cov 用的判準,PRIOR-ART 也寫「不新增設定鍵」,沒講這件事。
3. 失敗情境:有人往 `_BOOKKEEPING_FILES` 加一筆新檔。
   - 新檔路徑若在 `docs/`、`governance/`、`.lumos/` 之外,指紋會把它算進去,每次工具寫帳,快取就失效一次。
   - 反方向:有人在 `governance/` 底下放建置會讀的檔,例如 `governance/eval/` 或 `choice-layers`。
   - 計劃的〈實務隱患〉只防 `docs/` 資源,沒提 `governance/` 前綴是整個吞掉。這會用到過期覆蓋,正是計劃最怕的方向。
4. 建議:
   - 把「覆蓋指紋排除判準」寫成一個具名函式或常數,由 `_BOOKKEEPING_*`、`_NODEHOME_EXCLUDE_GLOBS` 組出來。
   - 多出的 `governance/`、`.lumos/` 前綴要逐項說明理由。
   - 加一支像 `t_nodehome_required_files_definition` 那樣的對照測試,讓簿記清單長出新項目時它會紅。
   - 現在驗收條款 S1、S2 只測固定幾個路徑,守不住「跟簿記清單同步」這件事。

## A2 程式內容指紋的雜湊迴圈與 `_e2e_fingerprint` 同形,卻另寫一份,還少了 mode
severity: minor
blocking: 否(兩邊範圍語意不同,不能整支共用;只缺說明為何不抽共用的雜湊步驟,也沒有 mode,不致產生錯誤快取)
引句:「- **程式內容指紋**:被讀版本那棵樹裡,扣掉排除路徑之後所有檔案的 (路徑, 物件編號) 照路徑排序串起來算的雜湊,再接上 `_CHOICE_COV_INIT_VER`。」

1. 專案已有「列樹 → (mode, oid, 路徑) 依路徑排序、NUL 分隔 → sha256」的樹指紋:`scripts/lumos:47873`(`_e2e_fingerprint`),迴圈在 `scripts/lumos:47915` 前後。
   - 它是用 pathspec 包含式限定範圍,計劃是排除式,所以不能直接呼叫。
   - 但雜湊那段是同一件事,計劃卻既沒說明為何另寫,也沒說要不要抽出共用小函式。
2. 計劃的輸入只取 (路徑, 物件編號)。
   - `_choice_tree_oids` 回傳的 oids 不帶 mode,`_e2e_fingerprint` 則把 mode 一起算進去。
   - 若某檔只有執行權限位變了(例如 `gradlew` 從 644 變 755)而內容不變,指紋相同。
   - 這不太會影響 JaCoCo 覆蓋,所以不是 major。計劃應寫明「刻意不含 mode」,別留成與既有樹指紋不一致的隱性差異。
3. 取的不是 git 樹物件編號(`rev-parse <commit>^{tree}`)是合理的,因為要排除路徑。這部分已讀,無 finding。

## 已讀,無 finding
- 列樹:沿用 `_choice_tree_oids`(`scripts/lumos:80174`)與 `_drift_list` 記憶(`scripts/lumos:60997`),沒另開 git 呼叫。
- 快取資料夾:沿用 `_note_audit_safe_dir` / `_note_audit_work_dir`(`scripts/lumos:57655`、`scripts/lumos:57695`)與 `choice-cov/` 底下的修改時間輪替。`_choice_cov_prune`(`scripts/lumos:80722`)的清理寫法沒有換第二種。
- 雜湊截斷沿用 `_choice_sha`(`scripts/lumos:80460`)。24 碼只是參數不同,不算另一套。
- `cov_sha`(`_choice_cov_sha_fn`,`scripts/lumos:80669`)不動,與續跑快取分層清楚,沒有跨層直呼。
- 做法 4 保留 `_KillPrep._cache_path` 檔名算法,沒有雙重鍵。

最嚴重:major
blocking 條數:1
