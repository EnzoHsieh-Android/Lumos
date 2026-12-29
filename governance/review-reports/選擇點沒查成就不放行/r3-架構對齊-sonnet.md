severity: major

## F1 標籤起點沒說沿用哪一支,專案裡已有「哪些提交是第一次上這個遠端」的現成做法
severity: major
blocking: 是 — 照字面實作會長出第三套推送範圍算法;⚠ 快照沒明寫要自己寫,是否算「第二種做法」交編排者

引句:「推標籤:從「遠端已經有的最近提交」算起;標籤指的提交遠端已經有,就不適用。」

對照:
- file: `scripts/lumos:72863`:`_ss_scope` 已經回答「遠端還沒有哪些提交」,用 `--not --remotes=<遠端>`。它另外處理追蹤分支過期、遠端名不是設定過的遠端、淺層邊界。註解寫明這是「提交集合」,不是「起點到頂端」。
- file: `scripts/lumos:97928`:`_push_range_start` 註明「起點只在這裡算一處」。它對新標籤取的是跟主線的分岔點,不是「遠端已經有的最近提交」,所以直接沿用做不到 S23。
- file: `scripts/lumos:116283`:`_choice_push_range` 是這一道現在的入口。
- file: `scripts/hooks/pre-push:630`:掛鉤給標籤的範圍另外算。

問題:
- 快照沒說這條規則是改共用的那支(會動到其他閘,跟「只動這一道」衝突),還是在選擇點裡另寫一支。
- 合併過的歷史沒有單一的「最近提交」。
- 天真地信本機追蹤分支,過期時會把沒上過遠端的提交排掉,判成「不適用」而放行。鄰居正是為此才有 `_ss_remote_trust`。

建議:〈從哪裡算起〉補一句,標籤用秘密掃描那套「第一次上這個遠端」的集合判定與信任判定(抽成共用),不另寫。集合接不上這一道要的 `A..B` 時,也在這裡寫明怎麼換算。

## F2 子模組與符號連結退回讀工作目錄,沒接鄰居的偵測與「工作目錄跟被推版本一不一致」檢查
severity: minor
blocking: 否 — 快照有寫明理由範圍並印一行,結構沒跨層

引句:「被推版本的樹裡讀不到內容的地方:平台的根在 repo 以外、根底下的子模組、符號連結。」

對照:
- file: `scripts/lumos:71461`、file: `scripts/lumos:71470`:子模組偵測是 `_tree_gitlinks` 加 `_root_on_gitlink`,筆記測試綁定與規格閘共用。
- file: `scripts/lumos:18084`:`_keeps_uncheckable` 遇到同樣情況判成「驗不了」並講原因。
- 同一支附近的 `_ns_tr_guard` 要讀工作目錄前,先查工作目錄跟被推版本對不對得上。

建議:指名用 `_tree_gitlinks`、`_root_on_gitlink` 偵測,不另寫。另外寫明退回讀工作目錄時,帳上怎麼記;現在只說「印一行」。子模組簽出的版本跟被推樹裡登記的不同時怎麼判,也寫一句。

## F3 「搜尋沿用算雜湊那支」可能連它的測試檔篩法一起帶進來
severity: minor
blocking: 否 — 沿用既有做法的方向對,只是沒講沿用到哪一層 ⚠

引句:「先用名字在被推版本裡搜出候選檔,再只讀那幾支交原本認測試的程式。」

對照:
- file: `scripts/lumos:112089`:`_choice_test_blobs` 搜完還用 `_choice_is_test` 按路徑篩。
- file: `scripts/lumos:8970`:認測試的程式 `_walk_test_files` 用的是另一套篩法(`file_name_match`、`file_must_match`、`file_or_path_test`、`CODE_SKIP_DIRS`),Kotlin 沒有路徑規則。

兩套混用時,放在少見目錄的測試,原本認得,現在可能被判「找不到」而擋。

建議:寫明只沿用 git 搜尋那一步,「算不算測試檔」照 `_walk_test_files` 的篩法。

## A. 第二輪修補驗收(架構對齊那一組)
- **帳上新欄位怎麼接總表(r2 arch-F1):修好了。** 〈帳〉寫明沒查成與略過照舊計進「沒判完」數字,總表沿用現有判法,新欄位只講語言與原因。實作時注意,規格閘那一列目前沒有 `wider`(file: `scripts/new_project.py:615`),照快照「併進規格閘那一列」要補上。
- **r2 給實作者的提醒(不要另寫批次讀取):有接住。** 快照寫「讀檔沿用既有的批次讀取,不另寫」。

## 四問

**1. 分層與依賴方向:對齊**
- 掛鉤不自己判,改叫主程式的同一支判定,掛鉤介面版本加一。file: `scripts/lumos:97988`、file: `scripts/hooks/pre-push:409`
- 放行指令與推送閘用同一套判準。file: `scripts/lumos:116770`
- 「範圍查不出就擋」跟起點函式「查不到就照要處理算」的約定一致。file: `scripts/lumos:97944`
- 可信版本沿用 `_trusted_decl_ref` 的定義。file: `scripts/lumos:90728`

**2. 命名與錯誤處理:對齊**
- `LUMOS_SKIP_CHOICE` 只認 1,事件用 `skipped-env`。file: `scripts/lumos:81690`
- `choice-file:` 跟 `secret:` 同形狀,分類各加一種。file: `scripts/lumos:57180`
- 帳寫不進去就照擋,比鄰居嚴,理由已寫明。file: `scripts/lumos:3243`
- 單筆 4096 位元組截清單,實作時用 `_gate_event_fit`。file: `scripts/lumos:3181`

**3. 有沒有第二種做法:大致對齊,例外見 F1**
- 只有執行器認測試用設定,沿用 `_kt_under_test_runner`。file: `scripts/lumos:52577`
- 逐檔放行走既有的 `lint-waive`。file: `scripts/lumos:57290`
- 放行過的慢檔另外計時、逐語言判守的測試,在我查過的範圍沒看到同功能的鄰居。
- F2、F3 是沿用的接點沒寫清楚。

**4. 落點:合理,六篇都寫進既有那篇,不必另開**
- 規格閘:主判定與逐檔放行。
- bound-tests-gate:掛鉤行為。
- pitfalls-code-loop:審查等級的例外與記通過前的預判。
- loop-convergence-recording:它管的生效日設定改成只有執行器認。
- 專案檢查總表:管 `scripts/new_project.py`。
- 測試執行器:只寫「主程式靠什麼認出執行器」這個約定。

不對齊共 3 條,其中 major 1 條。

這次只讀了 repo,沒有建暫存檔、沒有開程序,所以沒有執行刪除指令。
