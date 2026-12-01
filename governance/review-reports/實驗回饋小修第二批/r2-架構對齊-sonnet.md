severity: major

## B1 共用的派工單形狀判法先認 `auditor` 再認 `seats`,23 份真實派工單的 `seats` 會整個被忽略
severity: major
blocking: 是(照字面實作,`--seat` 對這類派工單會判錯席或回 rc2,屬於派工單檢查判錯席)
引句:「把 `_roster_dispatch_entries` 判三種真實形狀的那段(頂層物件帶 `auditor`、物件帶 `seats` 陣列、頂層陣列)抽成共用函式」

1. `_roster_dispatch_entries` 的判法是 `"auditor" in obj` 先成立就整份算一席,再才看 `seats` 陣列(`scripts/lumos:22976-22980`)。roster 只數 `auditor` 家族,這樣判沒事。
2. 我掃了本 repo 卷證,有 23 份派工單最外層同時有 `auditor` 和 `seats`,並且外層有 `materials`。例子:`code-batch20/r1-dispatch.json` 的 `seats` 有 3 席,`安全主張驗收閘/r1-dispatch.json` 有 7 席,`code-原生配置排行/r2-dispatch.json` 有 5 席。
3. 計劃要 seat-check 與 roster 共用同一個形狀函式,而且「頂層物件帶 `auditor` 的扁平派工單整份算一席」。照字面,這 23 份在 seat-check 會被當成一席,席名取 `seat`、再取 `auditor`,結果是 `"sonnet"` 這種模型家族名。
4. 實際輸入與結果:`seat-check r1-資安-sonnet.md --dispatch code-batch20/r1-dispatch.json --seat 資安-sonnet`,預期挑到 `seats` 裡的那席。照計劃,席名對上零席,回 rc2,各席自己的 `materials` 也讀不到。
5. 一份派工單會有兩種席數:roster 數 1 席,seat-check 的 `seats` 在 `--seat` 下被忽略。這是第二種判法掛在同一個共用函式上。
6. 計劃沒寫共用函式在兩種形狀並存時誰優先。seat-check 要的是 `seats` 陣列優先,roster 現在是 `auditor` 優先,抽成一支後兩邊的優先序會打架。

## B2 空樹起點的辨認規則只放在 `_choice_range`,跟其他指令的辨認規則是第二種
severity: major
blocking: 是(引入第二種範圍解析做法,同一個起點字串在不同指令得到不同結果)
引句:「起點先照原本解成提交;解不到、而且起點(轉小寫後)是空樹的完整 40 碼或至少 7 碼的前綴,才收成完整的空樹」

1. 專案裡認空樹起點的地方一律只比完整 40 碼相等,有這些:
   - `a == _EMPTY_TREE_SHA`:`scripts/lumos:56586`(test-guard 的 `--diff`)、`71263`(`_lens_push_base`)、`83763`
   - `base_ref == _EMPTY_TREE_SHA`:`45697`(lint-new 起點)
2. 計劃把「小寫轉換加 7 碼前綴加先試提交」只做進 `_choice_range`,沒有抽成共用 helper,其他指令也沒跟著改。
3. 實際輸入:把推送閘印的 `4b825dc..HEAD` 貼給 `lumos test-guard --diff`,結果還是回「範圍有一端在本機找不到」(`scripts/lumos:56589`)。貼給 `choice-points --diff` 卻會過。
4. 同一個「推送閘印出來的範圍」要在不同指令各自試,這就是「第二種做法」。至少該把辨認寫成共用函式,讓 test-guard、lint-new、`_lens_push_base` 能一起用。要不然就在計劃裡明講為什麼只放寬 choice 這一支。

## B3 席名取法跟 roster 的取法不同,扁平派工單的慣例也被改掉
severity: minor
blocking: 否(對舊派工單不新增擋人,只是慣例分叉)
引句:「每席依序取 `seat`、`auditor`、`id` 欄第一個是非空字串的;都沒有的席沒有席名、挑不到。」

1. roster 與 `_nogo_has_named_seat` 都只讀 `auditor`。卷證裡 3585 席同時有 `seat` 與 `auditor`,其中 1640 席兩者不同,例如 `{"seat":"通才-sonnet","auditor":"claude-sonnet"}`。專案裡 `auditor` 是模型家族,`seat` 才是席名。
2. 計劃讓 seat-check 單獨走 `seat` 優先,不是壞事,但 roster 的 `auditor` 取法沒有改。同一份共用函式出來的元素,兩個消費者各取各的欄位。計劃應該寫明「共用函式只負責切元素、不負責取名」,並說清楚兩種取法為什麼並存。
3. 另一個小分叉:seat-check 原本的扁平慣例是頂層 `seat`、`lens`、`materials`(`scripts/lumos:39833-39834`)。有 13 份真實扁平派工單有 `seat` 但沒有 `auditor`。共用判法把「扁平」綁在 `auditor` 上,這 13 份帶 `--seat <它的 seat>` 會回 rc2。表格只列了「扁平派工單 `{"auditor":"x",…}`」一種。

## B4 歷史維度的裁判檔豁免要比對起點和終點的指紋,計劃沒說用哪支現成函式讀
severity: minor
blocking: 否(計劃沒指定做法,風險在實作時自己另寫一套)
引句:「吃沒濾過的清單,只豁免」

1. `_vendored_state(root, ref)` 只回「對得上的檔集合」,不回指紋值(`scripts/lumos:36408-36447`)。裁判檔判斷要比「起點清單記的指紋 == 終點清單記的指紋」,需要的是指紋值。
2. 照字面實作很可能在 `_sc_history` 旁自己再讀一次 `.lumos/vendored.json` 的兩個版本,等於在 `_vendored_state` 之外多一條讀指紋清單的路。計劃沒說要擴充 `_vendored_state` 或只呼叫它。
3. 現成的 `_json_at_ref(root, ref, rel)` 對「沒有這個檔」與「檔壞掉」都回 None(`scripts/lumos:72366-72376`)。計劃要分開「起點沒有清單」(第一次裝工具,豁免)與「起點清單是同一個指紋」。若直接拿 None 判「沒有清單」,起點清單壞掉會被當成第一次裝工具,hook 被換掉卻不點名。計劃沒寫怎麼分開這兩種情況。
4. `_sc_history(env, rr, files, links)` 目前沒有 `git_range`,要判起點與終點得補參數。這也是介面上要明講的地方。

## 已讀,無 finding
- `_lint_new_tools` 傳 `skip=_vendored_skip(...)` 給 `_stack_changed_ok`:其他呼叫端(`scripts/lumos:67704` 等)都是這個用法,沒有分叉。
- 小改動閘只看新路徑與 `_lint_new_changed_files` 回傳的 `(現在路徑, 基準路徑)` 同向,一致。
- `--seat` 這個參數名、JSON 欄位 `unreadable`、`out_of_scope_skipped`、`seat_used` 命名都符合 snake_case 慣例。`lint-waive --diff` 與 choice-points 的 `--diff` 同名同義。
- `_TG_SKIP_ANN_RE` 的改法沿用同一支正則的寫法。專案裡別處沒有第二份 `@Config(sdk` 偵測。
