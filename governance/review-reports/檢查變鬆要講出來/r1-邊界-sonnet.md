severity: major

## F1
severity: major
blocking: 是。照 spec 寫出來,筆記同步檢查從第二次收工起完全安靜,S4 做不到。
引句:「筆記同步檢查沒有提早返回,它在」
file: `scripts/hooks/claude/check-graph-sync.py:1040` 的 `main`:`if prev is not None and prev == set(printed_key): return 0` 排在 `stop_block_decision` 之前。
1. 輸入是設了 `LUMOS_STOP_BLOCK_OFF=1`、有一支程式檔改了沒提交、同一工作階段收工兩次。
2. 第一次走到擋停判定,因開關不擋,印 stderr 提醒,再 `_save_printed`。
3. 第二次在去重那行就返回,走不到「本來要擋」的地方。spec 說沒有提早返回,與現況相反。
4. 我在臨時 repo 實跑:第一次印提醒,第二次沒有任何輸出,本機帳兩筆都是 `ok`。
5. 結果是本機帳第二次記 `ok`,不是 `off`。帳寫不進去、標記寫不進去這兩種情況,第二次也不講,與預期值表相反。

## F2
severity: major
blocking: 是。實作者照字面寫,關掉的檢查仍會記成跑成功。
引句:「本機帳加一種結果 `off`(檢查被關掉),取代那一次的 `ok`」
file: `scripts/hooks/claude/_hookevent.py:179` 的 `guard`:`main()` 回來後一律再記一筆,`_k = _MARKED["kind"] or "ok"`。
1. 共用函式要「先記帳並拿到成不成功」,只能直接呼叫 `record`。
2. 之後 `guard` 仍追加一筆 `ok`。健檢只認 `ok`,照樣顯示掛鉤正常,正是 spec 要避免的假正常。
3. 另一條路是 `mark("off")`,但它沒有回傳值,「帳寫不進去每次講」就做不到。
4. spec 沒寫怎麼壓掉 `guard` 那一筆。「本機帳兩次都記 `off`」的測試在多一筆 `ok` 時照樣綠。
5. `KINDS` 只有 `ok`、`timeout`、`error`,`record` 與 `mark` 遇到 `off` 直接丟掉,要一起加。
6. 開關長期開著時,健檢會顯示「近 7 天沒有成功跑完(可能只是沒被觸發)」,原因講錯,spec 沒交代要改。

## F3
severity: major
blocking: 是。「在哪裡講」的做法與預期值互相矛盾。
引句:「帳寫不進去、沒有編號、標記寫不進去,都照講。」
file: `scripts/hooks/claude/check-graph-sync.py:995` 的 `stop_block_decision`:`if not session_id: return False`。
file: `scripts/hooks/claude/stop-lint-hook.py:428` 讀開關時,工作階段編號、回合起點、lumos 位置、有沒有改動都還沒查。
1. 沒有工作階段編號時,筆記同步檢查本來就不擋。照「本來要擋才講」就永遠不講,但 S4 要兩次都講。
2. `stop_hook_active` 為真時本來也不擋,開關開著要不要講、記 `off` 還是 `ok`,沒有定義。
3. 收工寫法檢查在讀開關處就講。沒記到回合起點、這回合沒改任何檔時,本來就不會檢查,仍會說因開關沒做並記 `off`,違反範圍 2 的「原本會做的檢查」與 S4 的「有東西該查」。
4. 該處目前先讀開關、後算 `sid`,`sid is None` 又直接返回,順序要怎麼改沒寫。

## F4
severity: major
blocking: 是。最自然的實作會讓 0.5 變成不限時而且不記帳,另一些值會讓執行器當掉。
引句:「合約測試與測試執行器照同一套規則讀。0 或大於 180 時講出來」
file: `scripts/test_lumos.py:478` 是 `int(...)`。`scripts/test_lumos.py:631` 是 `seconds <= 0` 就不設限。`scripts/lumos:105902` 是 `float(...)`。
1. `0.5`、`180.5`、`1e3`、`1e300` 現在讓執行器在載入時 `ValueError`。我實跑 `1e3`,整支當掉。主程式則照收。
2. 若實作者改成 `int(float(v))`:`0.5` 變 `0`,`alarm` 不設,單支不限時。spec 把 `0.5` 歸在「大於 0、小於 180 只講一句、不記帳」,等於悄悄放寬。
3. `int` 截斷讓 `180.5` 在執行器是 180、在合約測試是 180.5,要不要記帳也不一致。取整規則沒定。
4. `10000000000` 是有限且大於 180,照 spec「照跑」。執行器的 `signal.alarm` 丟 `OverflowError`(我實跑 `alarm` 驗過),每支測試變成 EXCEPTION。spec 沒定上限。
5. S9 的預期值沒有小數、科學記號、`180` 整、極大值任何一列。

## F5
severity: major
blocking: 是。spec 指定的做法找不到它自己舉的那個例子。
引句:「推送總結(乙)用這次推送的編號去治理帳找 `skipped-env` 的紀錄」
file: `scripts/lumos:104801` 的 `_bound_tests_log` 走 `_append_governance_log`(`scripts/lumos:3337`),不經 `_gate_event_build`。
1. 輸入是推送時設 `LUMOS_SKIP_BOUND_TESTS=1`,也就是 S5 預期值表的例子。
2. 我在複本帶 `LUMOS_PUSH_ATTEMPT` 呼叫它,寫出的事件只有 `ts, commit, gate, kind, hard, nodes, note`,沒有 `attempt_id`,也沒有 `head_sha`。
3. 按推送編號查不到,總結仍寫「沒擋」。
4. 這筆的閘名是 `bound-tests`,要對到「代碼審判定」。spec 沒列閘名對照表,也沒列哪些寫帳路徑要補編號。

## F6
severity: major
blocking: 是。帳寫不進去時總結仍說沒擋,拒絕略過時總結反而說略過了。
引句:「當推送前有檢查被單次略過時,推送總結應把它列成」
file: `scripts/lumos:121668` 在拒絕接受 `LUMOS_SKIP_CODE_LOOP` 時,記的 kind 也是 `skipped-env`。
file: `scripts/lumos:3230` 的 `_gate_event_or_warn`:沒有 `docs/` 回 None,寫不進去回 False。
1. 專案沒有治理帳,或帳檔唯讀、磁碟滿:略過照樣生效,帳裡沒有紀錄,總結寫「沒擋」。範圍 2 有處理寫不進去,範圍 3 沒有。已知限制那條只講旋鈕。
2. 同時帶 `--skip-bound-tests` 與 `LUMOS_SKIP_CODE_LOOP=1`:略過被拒,但帳上有 `skipped-env`,總結會寫代碼審留痕被略過。
3. 那道閘同時有擋下又有略過時,總結怎麼列也沒定義。

## F7
severity: major
blocking: 是。S1 的主測試在功能沒做時可以是綠的。
引句:「當推送用的檢查計算要跑哪些測試或有沒有違規時,系統應一律用旋鈕的內建值」
1. 預期值表要「逐一設成 0 與 99,跟沒設時完全相同」。
2. 臨時小專案裡多數旋鈕(名額、門檻係數、TRIG_WIN、兩個 RANK)本來就改不動選出的測試,功能沒做也相同。
3. 只有 spec 在本 repo 實跑到的 `PIN_HOP` 那類現場才分得出來。
4. 表裡沒要求對照:同一現場走離線入口時至少指定的旋鈕(`PIN_HOP`、`BASENAME_MATCH`)要讓結果改變。S2 是另一條測試,沒綁同一份現場。
5. S8 同形:「很晚的日期」若現場沒有落在日期兩側的迴圈紀錄,在執行器內設了也不變,改壞讀法不會紅。協調者條件 6 要的翻紅證據沒有寫成現場要求。

## F8
severity: minor
blocking: 否。實作時測試會紅,看得出來。
引句:「現在是 7 個:開場提醒開關、收工兩個開關」
file: `scripts/lumos:3295` 的 `_ENV_NOT_SETTING` 含 `LUMOS_SKIP`、`LUMOS_SKIP_`、`LUMOS_SKIP_MARK`。
1. 我載入登記表列舉,名字帶 SKIP 或以 _OFF 結尾、不在單次略過類的是 10 個,不是 7 個。
2. 實作者若為湊 7 個只掃「使用者可以設」那一類,把略過設定登記成內部傳值或不是設定就能漏過。要寫明掃哪幾類。

## F9
severity: minor
blocking: 否。跑測試會紅。
引句:「旋鈕開關是主程式的模組變數,預設關。」
file: `scripts/lumos:3980`,健檢把 `LUMOS_IMPACT_ABOUT=0` 當 S2 那段的總開關。
file: `scripts/lumos_tests/test_001_about_code.py:1272` 用它跑 `doctor`。`test_029_impact_query.py`、`test_046_impact_home.py:872`、`test_impact_batch.py:71` 在程序內設旋鈕後直接呼叫函式。
1. 改完後健檢那個開關失效,上述測試會紅。
2. spec 說旋鈕原本只給離線評分用,沒提健檢這個用法,也沒講測試怎麼打開開關。要寫明用 `with`,免得有人改回認環境。

## F10
severity: minor
blocking: 否。觸發面窄。
引句:「先記本機帳並拿到成不成功,再看」
file: `scripts/hooks/claude/_hookshared.py:146` 的 `_claim_mark`。
1. 標記先佔、話後印。stdout 寫失敗,或掛鉤在兩步之間被逾時砍掉,這個工作階段之後永遠不講。既有擋停在寫失敗時會刪標記,spec 沒要求照做。
2. 「另外查那個檔在不在」:標記目錄不可信(別人可寫)但舊檔還在,或同名位置是個資料夾,都會判成已講過而安靜。要限定為目錄可信而且是一般檔。
3. 兩個收工事件同時來:只有一個佔到,另一個看到檔在就不講,這個行為正確。

## F11
severity: minor
blocking: 否。實作者要自己取名,有走偏的空間。
引句:「那裡現在只印不記,記帳是新加的,用既有的 `_gate_event_or_warn`」
file: `scripts/lumos:3102` 的 `_gate_event`:閘名不在 `_KNOWN_GATES` 就不寫。
1. 旋鈕與逾時那兩筆的閘名、kind 都沒指定。
2. kind 若用 `skipped-env`,乙的總結會把它當成略過了一道檢查。
3. 規格閘離開碼不是 0 或 1 時,規格閘與 `--choice-only` 兩邊都會走到,同一次推送點名與記帳各兩次。已知限制只講多分支。

## 各節與交叉引用
- 需求原話、用自己的話重述、用詞、不做、回退:已讀,無 finding。
- 為什麼:逾時那列已併入 F4,其餘無 finding。
- 已知限制、依據來源:除 F6、F9、F11 提到的缺口外,無 finding。
- 引用目標:抽查的函式、測試名、`governance/eval/` 路徑與 `gate-table` 分支都存在。`lands_in` 五篇依附帶資料為已存在。
- 旋鈕數量 16(14 加 2)、單次略過 13 個,與登記表相符。
- 雲端變數目前只有 `scripts/lumos:233` 一處讀,S7 前提成立。
- 官方文件連結與 Codex 是否顯示 `systemMessage`,我沒有查證。⚠ spec 只引了 Claude 的文件,而這兩支掛鉤 Codex 也在用。

## 實務隱患
- **併發:** 兩個收工事件搶同一標記沒問題,缺口見 F10。一次推送重複點名見 F11。
- **效能:** 無。每次收工多一次寫本機帳,推送多查一次帳。
- **資源:** 無新增長期資源。`stop-switch` 標記沿用 7 天清理,超過 7 天的工作階段會再講一次,屬偏嚴。
- **回滾:** 舊讀帳程式只認 `ok`、`timeout`、`error`,會跳過 `off`,與 spec 相符。安裝版掛鉤新舊混裝時,舊 `record` 不收 `off` 而回失敗,結果是每次都講,偏嚴。
- **守衛面:** 有,見 F4、F5、F6、F7。
- **金流、對外送出、不可逆:** 無,只動本機檢查與本機紀錄。

## 附帶的合約與事故節點
- `lumos-cli-lifecycle`(重新注入保留使用者內容):不影響,這份設計不碰注入。
- `測試假綠形態`(翻紅釘要有現場成立的前置斷言):F7 指出 S1、S8 目前沒有要求這個前置,照字面實作會不合這條。
- 其餘只列名的節點我沒有逐篇讀,不下判斷。

實驗只在我自己的臨時目錄做,做完已刪掉那一層,原 repo 的 `git status` 仍只有開工前那兩個未追蹤檔。

result: 審稿完成,最嚴重等級 major,blocking 共 7 條(F1 到 F7),另有 minor 4 條(F8 到 F11)。
