severity: major

## H1 只刪工具 hook 的範圍會被「濾完為空」的早退放行,繞過裁判檔判斷
severity: major
blocking: 是(照字面實作,刪掉推送閘本身的 hook 會悄悄過小改動閘,屬於放行繞過已審的判定)
引句:「刪掉工具檔的那列新舊路徑相同,照 `_vendored_skip` 的判法跳過」

1. 計劃一邊說濾完是空的就回「沒改動」放行,一邊說歷史維度的裁判檔判斷「另算、吃沒濾過的清單」。兩者的先後沒寫。
2. 照字面,`_small_change_check` 的 `if not files: return []` 會先跑。接著才呼叫 `_sc_history`,而裁判檔判斷在 `_sc_history` 裡面。
3. 輸入:消費專案範圍只有 `git rm scripts/hooks/pre-push`,`.lumos/vendored.json` 沒動。
4. `_vendored_skip` 的 `_intact_start - _present_end` 會把這支刪除的 hook 當工具檔跳過,所以濾完是空的。
5. 預期:算「碰到裁判檔」。現況 `scripts/lumos:16707`(`_sc_history`)的 `judge` 會點名它。照計劃實作會得到:空清單、放行。這是新漏報,等於可以只靠刪掉 pre-push 就過小改動閘。
6. 預期值表的「範圍只刪掉一支原封不動的工具檔」列只用一般工具檔。測試很可能選非 hook 的檔,擋不到這條。
7. 要補的規則:裁判檔判斷必須在早退之前,吃未濾清單。另外「刪除的 hook」也要有明確結論,是照點名還是豁免。

## H2 「起點沒有清單」把舊安裝第一次 `lumos update` 換掉 hook 也算第一次裝工具,不點名
severity: major
blocking: 是(裁判檔豁免多放一條已審判定不該放的路徑)
引句:「起點沒有 `.lumos/vendored.json`(第一次裝工具)或起點清單記的是同一個指紋」

1. 豁免條件只看起點有沒有清單,沒看起點有沒有那支 hook。
2. `scripts/lumos:36404`(`_vendored_state` 的 docstring)說「舊版安裝的專案更新後就有清單」。也就是舊安裝(hook 早已在 repo、沒有清單)第一次跑 `lumos update` 時,hook 被換成新版,同時新增清單。
3. 這一次起點沒有清單,終點指紋對得上,所以照計劃不點名。這正是計劃自己說「換掉 hook 要點名」的情況。
4. 預期值表只涵蓋兩列:起點是空樹的第一次推送,和起點終點兩邊都有清單且指紋不同。「起點是真提交、有 hook、沒清單」這一格沒有測試。
5. 修法:豁免要求「起點該 hook 不存在」,或起點該 hook 內容等於終點記的指紋。
6. 另外,起點清單壞掉無法解析時,`_json_at_ref` 回 None,會跟「沒清單」混在一起而被豁免。

## H3 錨點清單含工具副本 `scripts/test_lumos.py`,但豁免只涵蓋 hook,T9 對有錨點基準線的專案沒解掉
severity: major
blocking: 是(計劃宣稱修的第一次推送被誤擋,對這類專案仍會擋)
引句:「新專案第一次推送帶進來的 hook 不點名」

1. `scripts/lumos:38386`(`ANCHOR_FILES`)的預設錨點包含 `scripts/test_lumos.py`,它同時在 `_VENDORED_TOOLKIT`。
2. 消費專案只要有 `governance/anchor-baseline.json`(做過 `anchor approve`),`_sc_history` 的 `judge` 就會把它列為裁判檔。
3. 計劃改成讓 `judge` 吃未濾清單,但豁免只給「`scripts/hooks/` 底下的工具 hook」。
4. 輸入:新專案第一次推送,帶原封不動的 `scripts/test_lumos.py` 和 `app/Foo.kt`,專案有錨點基準線。預期:不點名。照計劃得到:「碰到裁判檔:scripts/test_lumos.py」,風險低計劃依然過不了。
5. 預期值表第一次推送那一列只有 hook,測試不會發現。
6. 修法:豁免對象改成「原封不動的工具副本」,不限 hook 路徑;或明講這是刻意留的。

## H4 共用派工單形狀判法會把真實卷證裡兩種派工單的席全看丟
severity: major
blocking: 是(`--seat` 與檔名挑席對這些派工單永遠挑不到;`seat_used`/`seat` 輸出錯)
引句:「頂層物件帶 `auditor` 的扁平派工單整份算一席,席名照同一套取法」

1. 我實測本 repo 卷證派工單,不含本批:
   - 23 份同時有頂層 `auditor` 和 `seats` 陣列,例如 `governance/review-reports/安全主張驗收閘/r2-dispatch.json`。
   - 13 份是頂層物件帶 `seat`、`materials`,沒有 `auditor`,例如 `code-carrier-quote-preflight/r1-dispatch-correctness.json`。
2. `_roster_dispatch_entries`(`scripts/lumos:22979`)先判 `"auditor" in obj`,第一種形狀整份當一席,`seats` 不看。照計劃抽成共用函式,seat-check 繼承同一個優先序。
3. 第一種:`--seat 某個seats裡的席` 得到零席,rc2。
4. 第二種:既不是 `auditor` 物件、也沒有 `seats`,共用函式不認得。計劃沒說這種形狀 seat-check 怎麼處理:照 roster 當「壞掉跳過」就變 rc2,但它原本能用。
5. 要補的規則:`seats` 是陣列時優先於頂層 `auditor`(只在 seat-check 這一側,不改 roster 行為);頂層物件沒有 `auditor`、`seats` 時,要用 `seat`、`auditor`、`id` 判扁平席,並明寫不是壞形狀。

## H5 計劃改動會讓既有 seat-check 測試翻紅,而且沒列入改測試清單
severity: major
blocking: 是(照字面實作後 `t_s1_seat_check_bad_dispatch`、`t_s1_seat_check_preflight_order` 會翻紅或崩潰,計劃只列了 `t_tq_guard_skip_added` 要改)
引句:「`seat-check` 原本只收頂層物件,頂層陣列改成跟 roster 一樣認得」

1. `scripts/test_lumos.py:50663`(`t_s1_seat_check_bad_dispatch`)的壞形態清單含 `[]`,斷言 rc2 且 stderr 含 `dispatch`。計劃改成頂層陣列可用,空陣列變成沒有任何席列材料,vacuous rc0,這一案例翻紅。計劃沒說這條測試要改,也沒給新預期。
2. 同一測試的 `{"materials": False}`、`0`、`""`、`{}` 原本都 rc2。計劃寫「最外層有非空 `materials` → 照舊」,若實作先用真值判斷再驗證,這四案例會掉進挑席路徑,變成 vacuous rc0。要明寫:最外層 `materials` 先驗型別再判空。
3. `scripts/test_lumos.py:50768`(`t_s1_seat_check_preflight_order`)用 AST 單獨抽出 `cmd_seat_check`,在只有 `Path, sys, os, _quote_norm, _quote_rows, _QUOTE_WRITE_RULE` 的環境裡執行。
4. 計劃把形狀判斷、挑席、路徑解析、消毒抽成輔助函式,`cmd_seat_check` 呼叫它們時會得到 `NameError`。該測試只接 `TypeError`、`AttributeError`、`UnicodeEncodeError`,會整支崩潰。
5. 另外,計劃說改 `scripts/test_lumos.py` 要先簽章,但只在第 3 項那段提了簽章;這裡的改動同樣要簽,應併入。

## H6 「卷證派工單多半相對派工單目錄」與實測相反,材料路徑兩層解的優先序跟著不合理
severity: minor
blocking: 否(不會算錯,多半退回目前目錄能讀到,但依據句子是錯的,而且優先序可能讓同名檔搶先)
引句:「卷證派工單多半寫成相對派工單目錄的檔名」

1. 我對卷證所有派工單的相對材料路徑逐個試:從 repo 根解得到的有 9107 個,從派工單目錄解得到的只有 519 個,兩邊都解不到的有 63 個,例如 `repo:.` 這種非檔案字串。
2. 實際主流是相對 repo 根。照計劃的「先派工單目錄、再目前目錄」,若派工單目錄剛好有同名檔,例如 `README.md`,會讀到錯的檔。機率低但方向不對。
3. 建議把依據句子改成實測數字,並考慮反過來先解目前目錄,或明講為什麼是現在這個順序。

## H7 要改的舊計劃條款可能讓它的規格閘留痕過期,計劃沒寫對策
severity: minor
blocking: 否(只是推送時可能多一次擋,有訊息指路;我沒有跑推送閘確認,只依帳面推測)
引句:「[[Projects/Android測試防竄改檢查_計劃]] 的 [S1] 與它表格裡 `@Config(sdk` 那一列」

1. 這份舊計劃狀態是 `doing`,`docs/.governance-log.jsonl` 裡有帶 `clause_sha`、`plan_risk: high` 的規格閘留痕。
2. 範圍 3 改它的 [S1] 條款文字會讓條款指紋變。若推送前閘用 `_spec_gate_push_stale` 重驗,可能報「留痕過期」或要求重跑。
3. 計劃只寫了改文字,沒寫要不要重跑 spec-gate、是否算設計審範圍。建議補一句處置。

## H8 巢狀括號後的 `minSdk =` 與 `@Config(sdk=…, minSdk=…)` 並列,依據只涵蓋「單邊範圍」
severity: minor
blocking: 否(措辭精度,不致錯)
引句:「`sdk = intArrayOf(33), minSdk = 33` 這種寫在巢狀括號後面的也抓得到」

1. 我讀了 `DefaultSdkPicker`:`minSdk`/`maxSdk` 只要有一個設了,就走範圍分支並忽略 `sdk`,不丟錯。所以這列報警是對的,結論沒錯。
2. 但〈為什麼〉與〈依據來源〉只講「單邊範圍會空」。實際上單邊 `minSdk = 30` 通常是正常的範圍(30 到最高),不會空。
3. 兩邊都設且顛倒是丟例外(測試失敗),也不是跳過。計劃把整類都當候選,這是保守選擇。
4. 建議在〈天花板〉補一句:`@Config(minSdk = 30)` 這種最常見的正常寫法仍會被報,誤報率沒有降到零。

已讀,無 finding:範圍 3 的 `_TG_SKIP_ANN_RE` 改法。只有一個使用點(`scripts/lumos:55766`),兩處舊測試斷言位置都寫到了。
已讀,無 finding:範圍 4 的 `_choice_range` 空樹收成與 S7。`_vendored_skip`、`_diff_range_ends`、`_choice_changed` 對空樹起點都走「讀不到就當不存在」,不會壞。
已讀,無 finding:S3 新增告警閘傳 `skip`。`_stack_changed_ok` 的 `skip` 本來就是給這用途,依賴宣告檔路徑不經它。
