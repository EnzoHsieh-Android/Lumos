severity: major

以下 `file:` 的路徑都相對於 `/Users/enzo/orca/workspaces/lumos-toolchain/quiet-loosening`,對照提交 `614da2f0a`。

## F1
severity: major
blocking: 是。照做會讓多支既有測試轉紅,`doctor` 的一個公開出口也會失效,文件兩件都沒說怎麼處理。

1. 我在席位複本裡把 `_impact_knob` 改成一律回預設值,模擬「開關預設關」,只跑五支相關測試,五支全紅、共 11 條斷言:
   - `t_impact_query_junk_unit`:行程內呼叫,4 條紅。
   - `t_impact_fast_lookup_shapes`:行程內呼叫,開關 0 那組 4 條紅。
   - `t_impact_home_pool_counts_once`:行程內呼叫,1 條紅。
   - `t_impact_query_gate_e2e`:1 條紅。
   - `t_doctor_about_code_expiry`:實跑 `doctor` 並設 `LUMOS_IMPACT_ABOUT=0`,1 條紅。
2. `doctor` 不在打開開關的兩個入口裡。它的「總開關 `LUMOS_IMPACT_ABOUT=0`,過期檢查略過」那條分支從此走不到。
3. `LUMOS_IMPACT_HOME=0`、`LUMOS_IMPACT_HARD_PIN=0` 在筆記裡寫成回滾舊制的手段。之後 `impact --diff`、批次推筆記、派工鏡頭都不再認。
4. `lands_in` 沒有列寫著這些旋鈕行為的 `Systems/retrieval-ranking`。

引句:「旋鈕的讀法預設一律回內建值;只有離線評分走的兩個入口(`impact --file`、`search`)在指令分派那裡明確打開。」
file: `scripts/lumos_tests/test_001_about_code.py:1240` 的 `t_doctor_about_code_expiry`
file: `scripts/lumos_tests/test_046_impact_home.py:857` 的 `t_impact_home_pool_counts_once`
file: `scripts/lumos:3980` 是 `doctor` 讀 `LUMOS_IMPACT_ABOUT` 的地方

## F2
severity: major
blocking: 是。S4 在筆記同步掛鉤上照現有結構做不出來,實作者必須自己改判定順序。

1. 同一工作階段第二次收工:
   - 第一次印完提醒後,掛鉤把這批檔名存起來。
   - 第二次遇到同一批檔,在「同一批檔第二次就不再講」那裡直接 `return 0`。
   - 這個返回點在呼叫 `stop_block_decision` 之前,走不到「本來要擋」那一點,本機帳會記 `ok`。
   - S4 要求兩次都記 `off`,這裡做不到。
2. 沒有工作階段編號:
   - `stop_block_decision` 本來就回 False、永遠不擋,所以「本來要擋」不成立,一句都不會講。
   - S4 要求兩次都講。
3. 要算「本來要擋」,不能直接重用現有判定。它最後一步 `_stop_mark_write` 會實際佔掉擋停名額。
4. 收工寫法檢查同樣矛盾:沒有工作階段編號時它本來就不查(`sid is None` 直接返回),跟「原本會做的檢查因為開關沒做」對不上。
5. 收工寫法檢查在讀到開關的那一點,還不知道有沒有回合起點或改動。S4 輸入欄的「有東西該查」在這裡判不出來。

引句:「第一次講;第二次不講;本機帳兩次都記 `off`」
file: `scripts/hooks/claude/check-graph-sync.py:1111` 起是同批去重的提早返回,擋停判定要到 1150 行
file: `scripts/hooks/claude/check-graph-sync.py:998` 起,`stop_block_decision` 在開關、續做、沒編號三種情況都回 False
file: `scripts/hooks/claude/stop-lint-hook.py:428` 起,開關返回在前,`sid` 與回合起點的判斷在後

## F3
severity: major
blocking: 是。「先記帳、拿成敗、再決定要不要講」跟現有寫帳結構衝突,照做會記兩筆,其中一筆是 `ok`。

1. 本機帳由外層 `guard()` 在 `main()` 返回之後寫。`main()` 裡面拿不到寫入成敗。
2. `mark()` 只設定「等一下要記哪一種」,不回傳成敗。
3. 共用新函式如果自己呼叫 `record(..., "off")` 來拿成敗,`guard()` 之後照樣再寫一筆。沒有 `mark` 時寫的是 `ok`,文件要的「取代那一次的 `ok`」不成立。
4. 有 `mark("off")` 時會寫兩筆 `off`。
5. 文件沒寫 `guard()` 要改,也沒寫 `KINDS` 要加值(不加的話 `record` 直接回 False,每次都會被當成「帳寫不進去」)。

引句:「先記本機帳並拿到成不成功,再看」
file: `scripts/hooks/claude/_hookevent.py:176` 起的 `guard`,201 到 202 行是收尾寫帳
file: `scripts/hooks/claude/_hookevent.py:55` 是 `if kind not in KINDS: return False`

## F4
severity: major
blocking: 是。S5 舉的主要例子(單次略過合約測試)照這個做法查不到任何紀錄,總結仍寫「沒擋」。

1. 合約測試的略過紀錄由 `_bound_tests_log` 寫,它走 `_append_governance_log`,不是 `_gate_event`。
2. `_append_governance_log` 只補 `ts` 與 `commit`,不帶 `attempt_id`。
3. 本 repo 治理帳實測:`bound-tests` 有 1610 筆,帶 `attempt_id` 的 0 筆。
4. 推送總結用推送編號去找,找不到 `LUMOS_SKIP_BOUND_TESTS` 那筆。
5. 「對到所屬的閘」沒給對照表。帳上的閘名(`bound-tests`、`note-reread`、`lint-new`、`drift-check`)跟推送閘名(`code-loop`、`reread`、`drift`)不同名。

引句:「用這次推送的編號去治理帳找 `skipped-env` 的紀錄,對到所屬的閘」
file: `scripts/lumos:104841` 是 `_append_governance_log(vault, [_rec])`,`_rec` 沒有 `attempt_id`
file: `scripts/lumos:99255` 是 `_PUSH_GATES` 的閘名表

## F5
severity: major
blocking: 是。S1 的逐一測試對多數旋鈕恆綠,漏接的讀法抓不到。

1. `LUMOS_RANK_MOC_MULT`、`LUMOS_RANK_STATUS_MULT` 只影響搜尋排序,不影響「要跑哪些合約測試」。實作者忘了把這兩個直接讀環境的地方改掉,S1 照樣綠。
2. S2 只驗 `LUMOS_IMPACT_PIN_HOP`。16 個裡的其餘旋鈕,沒有任何條款要求測試現場能讓它產生差異。S1 可以是「現場本來就不受影響」的綠。
3. 以後有人新寫一行 `os.environ.get("LUMOS_IMPACT_X")` 直接讀:只要登記了,`t_env_names_registered` 放行字面讀法。雲端變數有靜態檢查(S7),旋鈕沒有。
4. 要補的是:靜態檢查「旋鈕名只准經由 `_impact_knob` 讀」,或要求每個旋鈕各有一個打開開關時會變、關掉時不變的現場。

引句:「16 個旋鈕逐一設成 0 與 99,算推送要跑的合約測試」
file: `scripts/lumos:7069` 與 `scripts/lumos:7075` 直接 `os.environ.get("LUMOS_RANK_…")`
file: `scripts/lumos_tests/test_choice_checked.py:127` 起的 `t_env_names_registered` 只擋測試用設定的直接讀

## F6
severity: major
blocking: 是。有一條單次略過的靜默路徑不在範圍 2,也不會被範圍 4 的「一個名字一個現場」抓到。

1. 環境裡長期留著 `LUMOS_SKIP_LINT_NEW=1`。
2. 收工寫法檢查跑 `lint-new --worktree`,回 `status=off`、離開碼 0。
3. 掛鉤只往標準錯誤印「新增告警閘關著」。離開碼 0 的標準錯誤只進除錯日誌,文件自己在做法一節也這麼寫。
4. 這條路不寫任何帳(`lint-new` 只有 `--record-stop-block` 記帳),本機帳記的是 `ok`。
5. 範圍 4 只要求每個名字配一個現場。`LUMOS_SKIP_LINT_NEW` 配推送那個現場就通過,這條路照舊靜默,S6 的「任何一個」不成立。

引句:「當任何一個單次略過讓一道本來會判的檢查沒判時,系統應講出來並記帳」
file: `scripts/hooks/claude/stop-lint-hook.py:521` 起的 `status == "off"` 分支
file: `scripts/lumos:56383` 是工作樹模式讀 `LUMOS_SKIP_LINT_NEW` 的地方

## F7
severity: minor
blocking: 否。實作時測試一跑就會發現,但文件給的數字是錯的。

1. 「名字帶 SKIP 或以 _OFF 結尾、不在單次略過那一類」的,除了文件列的 7 個,還有 `_ENV_NOT_SETTING` 裡的 `LUMOS_SKIP`、`LUMOS_SKIP_`、`LUMOS_SKIP_MARK`。
2. 照字面寫測試,這 3 個會紅。要嘛例外表列 10 個,要嘛規則寫明排除「不是設定」那一類。

引句:「現在是 7 個:開場提醒開關、收工兩個開關(由範圍 2 守)」
file: `scripts/lumos:3296` 起的 `_ENV_NOT_SETTING`

## F8
severity: minor
blocking: 否。結果只是多一句提醒,但跟已知限制寫的相反。

1. 掛鉤對每一個非刪除的 ref 都跑 `spec-gate --push-check`,標籤也跑。`refs/heads/*` 的分支判斷排在它後面。
2. 點名放在 `_spec_gate_push_check` 最前面,推標籤也會點名並記帳。
3. 要維持「只推標籤不點名」,得另外寫依 `--pushed-ref` 判斷的條件,文件沒寫。

引句:「旋鈕只在推分支時點名;只推標籤不點名。」
file: `scripts/hooks/pre-push:736` 起呼叫 `spec-gate --push-check`,沒有 ref 類型條件

## F9
severity: minor
blocking: 否。不影響擋不擋,但新資料在讀側看不到,或被講成相反的意思。

1. `gov --stats` 先 `setdefault` 再看種類。只有 `off` 事件的掛鉤會印「成功 0 / 逾時 0 / 失敗 0」,新舊版都一樣。
2. 開關長期開著超過 7 天,防護狀態只認 `ok`,會印「沒有成功跑完的紀錄(可能只是沒被觸發)」。實情是被關掉了。
3. 所以回退節的「舊程式讀本機帳時會跳過不認得的種類」只對一半。
4. `Systems/掛鉤存活事件` 寫的「只記活著沒(跑過、逾時、失敗)」與 `_hookevent.py` 檔頭會過期。文件沒要求這兩個讀法認 `off`。

引句:「健檢拿 `ok` 判掛鉤有沒有在跑,關掉還記 `ok` 就是假的正常」
file: `scripts/lumos:25583` 是 `_agg.setdefault(...)`
file: `scripts/lumos:46153` 起讀 `hook-events.jsonl`,只認 `kind == "ok"`

## F10
severity: minor
blocking: 否。實作者能自己定名,但兩個人會定出不同的帳。

1. 旋鈕與逾時的治理帳沒給閘名與種類。`_gate_event` 對不在 `_KNOWN_GATES` 的閘名只印警告、不寫入。
2. 沒說進版控帳還是本機帳。文件自己承認有些專案的測試要跑超過 180 秒,這些專案每推一個分支就在版控帳多一行,工作目錄每次推送後都是髒的。`_GOV_LOCAL_PAIRS` 的註解正是為了避開這件事才把幾種事件分到本機帳。

引句:「那裡現在只印不記,記帳是新加的,用既有的 `_gate_event_or_warn`。」
file: `scripts/lumos:24427` 是 `_KNOWN_GATES`
file: `scripts/lumos:2018` 起的 `_GOV_LOCAL_PAIRS`

## 逐節結果

- 需求原話、用自己的話重述、用詞:已讀,無 finding。「16 個(14 加 2)」與 `_ENV_USER` 相符。
- 為什麼:已讀,無 finding。`LUMOS_SKIP_CODE_LOOP` 那句警告被 `_cl_ok_forward_re` 濾掉,查證屬實。
- 範圍:見 F1、F2、F6、F7。S7 的現況是只有 `_in_ci` 在讀那兩個雲端變數,沒有違規。
- 不做:已讀,無 finding。
- 已知限制:見 F8。一次改多支檔走批次那條,查證屬實。
- 做法:見 F2、F3、F4、F10。
- 預期值表、驗收條款:見 F2、F5、F6。
- 依據來源:見 F9。
- 實務隱患、回退:見下段與 F9。

## 風險類逐類答

- 併發:「講過了」的標記沿用 `O_EXCL`,兩個掛鉤同時跑只有一個佔到。但佔不到的那個要靠「檔在不在」分辨原因,文件已寫。無另外的 finding。
- 效能:無。只多幾次環境讀取與單行寫帳。
- 資源:版控帳會隨推送增長,見 F10。`stop-switch` 目錄沿用 7 天清理。
- 回滾:還原提交即可,本機帳殘留的 `off` 影響見 F9。乙依賴另一個分支先進主線,甲可單獨回退。
- 守衛面:有,文件自己已列。F1、F5 是這一類。
- 相容(舊掛鉤配新版主程式):掛鉤整批一起複製,沒找到具體失敗情境。
- 金流、對外送出、不可逆:無,只動本機檢查與本機或版控帳。

## 附帶的合約節點

- `lumos-cli-lifecycle` 的 re-inject 合約:不影響,這份設計不碰 `CLAUDE.md` 的注入。
- `lumos-cli-read` 的「search 預設排除 superseded」合約:不影響,旋鈕開關只改排序乘數,不碰那道濾網。
- `pitfalls-code-loop`:有影響,見 F1、F4、F5。

F2、F3、F4、F8 是讀程式碼得出的,沒有實跑掛鉤或推送;F1 是實跑,F4 另有治理帳計數。席位自己的暫存目錄已刪除,工作目錄只剩開工前就有的兩個未追蹤檔。

result: 最嚴重等級 major,blocking 共 6 條(F1 到 F6),另有 minor 4 條(F7 到 F10)。
