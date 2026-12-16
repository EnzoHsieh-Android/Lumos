severity: minor

整體判斷:這份設計沒有引入第二種做法,也沒有跨層直呼。分層、命名、錯誤回傳、印字都跟鄰居一致。有兩條 minor,另有一個 ⚠ 交編排者。

## 逐問回答

**1. 分層與依賴方向:基本一致。**
- 選擇點那類呼叫的是細節出處那組函式的出口 `_so_confirmed_clauses`,沒有碰內部。呼叫在 `_ChoiceClauseOk._plan` 裡,每份計劃讀一次。file: `scripts/lumos:100330`
- 鄰居 `_choice_user_said` 也是這樣,把計劃那一側的 `_plan_src_user_said` 包一層再用。file: `scripts/lumos:100219`、`scripts/lumos:15849`
- 函式在檔案裡定義於呼叫之前(`scripts/lumos:20094` 對 `scripts/lumos:100314`),沒有循環。
- 出口自己吞例外、回空集合,跟 `_choice_clause_ok_here` 的「帳讀不了當沒有」同一套。file: `scripts/lumos:20094`、`scripts/lumos:100347`
- 唯一新鮮的是方向:以前只有規格閘和 spec-trace 呼叫 `_so_` 那組並拿來印字(`scripts/lumos:17481`、`scripts/lumos:20503`)。現在選擇點拿它的判定值。這是單向、沒有循環的依賴,記在 finding 1。

**2. 命名與錯誤處理:一致。**
- 新增的 `_SO_PHEAD_PAT`、`_SO_PROP_H2_RE`、`_so_no_consent`、`_so_agreed_source` 都沿用 `_SO_` 前綴,結構也跟 `_SO_QHEAD_PAT`、`_so_human_source` 成對。file: `scripts/lumos:18986`、`scripts/lumos:19102`
- 含 `*+` 這種 3.11 語法的長 pattern 照規矩走 `_lazy_re`,沒有在模組層直接 `re.compile`。file: `scripts/lumos:19088`、`scripts/lumos:7454`
- 不算數的原因用 `{id, line, why}` 回傳,不丟例外,跟第一段一樣。file: `scripts/lumos:19026`
- 印字走 `_so_print` 和 `_so_show`,「不算提案:」「只在人同意過的 AI 提案找到」這些句子跟既有格式同型。file: `scripts/lumos:20247`
- SIGALRM 收尾先設成忽略再還原。全檔只有 `_so_hard_limit` 一處用 SIGALRM,所以沒有第二套訊號處理。file: `scripts/lumos:20130`

**3. 第二種做法:沒有。**
- 判「同意」「概括授權」「否定」的三組字面 pattern 是新增。全檔 grep 沒找到既有的同意或授權字樣判斷。跟「人裁」有關的只有治理帳 `situation-rule` 事件,那是結構化帳本,不是字面判斷,兩者不重複。file: `scripts/lumos:19055`、`scripts/lumos:92288`
- 「使用者 日期:原話」的 `_plan_src_user_said` 沒有被另寫一套,選擇點仍沿用它。file: `scripts/lumos:15849`
- 小節讀法沿用 `_h2_section_lines` 和 `_note_lines`,沒有長出新的讀法。file: `scripts/lumos:14829`、`scripts/lumos:19026`
- 中文開頭的 Kotlin 測試名只改了共用的 `KOTLIN_TEST_RE`,跟 `JAVA_TEST_RE` 的 `[^\W\d]` 對齊。file: `scripts/lumos:6612`、`scripts/lumos:6628`

**4. 落點:大致合理,有一處文字要補。** 見 finding 1。
- 取值與提案核對放《細節出處檢查》,合適。
- 選擇點那句放《規格閘》,合適:它的負責範圍寫了選擇點掃描。
- Kotlin 測試名規則放 `test-profile-multiplatform`,合適。

## Findings

### 1.
severity: minor
blocking: 否
引句:「核對時出錯當沒有。這只影響提醒文字與放行紀錄上的標記,不影響擋不擋。」
- 《細節出處檢查》的負責範圍寫著「不管規格閘與 spec-trace 自己的判定(那兩處只呼叫這裡印字),也不管選擇點」。
- 範圍 3 讓選擇點呼叫細節出處的判定值,這跟那句話對不上。
- lands_in 只在三篇各加了 WHY 或 PITFALL,沒有改《細節出處檢查》的負責範圍那一行,也沒有在《規格閘》補一個指向《細節出處檢查》的連結。
- 後面的人會以為選擇點跟這組函式無關。
- file: `docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:5`(responsibility 行)
- file: `scripts/lumos:100330`
- file: `scripts/lumos:20094`

### 2.
severity: minor
blocking: 否
引句:「推送時讀被推的那一版計劃。核對時出錯當沒有。」
- `_so_confirmed_clauses` 把「`nfc` → `_so_quotes` → `_so_claims`」這串又手寫了一遍。
- 同一組函式裡,spec-trace 用的 `_so_claims_report` 已經做同一件事,只多了「文字裡有『原本就這樣』時才去讀 git 取基準」。
- 選擇點不想碰 git,所以改傳一個固定回傳值的 `read_old`,理由站得住。
- 但現在是兩條入口各自拼同一串,日後 `_so_claims` 簽名一動要改兩處。建議讓 `_so_claims_report` 接一個「不讀舊檔」的參數,或在註解裡寫明為什麼不重用。
- file: `scripts/lumos:20084`
- file: `scripts/lumos:20094`

## ⚠ 交編排者(判不準,不算 finding)

中文開頭的 Kotlin 函式名現在有三種處理並存:
- `KOTLIN_TEST_RE` 收中文。file: `scripts/lumos:6612`
- `_SO_KT_NAME_RE` 先換成英文代名再切。file: `scripts/lumos:19366`
- `_TG_NAME_RE` 仍然只收英文。file: `scripts/lumos:66659`

計劃〈不做〉第二條已經講明故意不動 `_TG_NAME_RE`,因為它會擋推送。我判這是已聲明的取捨,不是新引入的做法。但你要決定這種共存算不算「同一規則多套」,所以交給你裁。

不對齊共 2 條,其中重大 0 條
