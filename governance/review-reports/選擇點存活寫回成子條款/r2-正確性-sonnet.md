severity: major

審稿範圍:只讀凍結快照 `r2-snapshot.md`,並對照 `scripts/lumos` 與 `scripts/test_lumos.py` 查證。

先講沒問題的部分。我用隨機縮排排列各跑 20 萬組,驗了兩件事。第一,〈範圍〉1 的堆疊做法與〈用詞〉三條件等價,0 組不一致。第二,〈範圍〉2「插在內容區塊尾、縮排等於父條款內容欄」之後,既有條款的上層、新條款的上層都不變,0 組不一致,內容區塊尾與自驗不會互相打架。引用的既有函式、常數、測試名都存在:`_choice_guard`、`_choice_ledger_aux`、`_choice_seg_fill`、`_choice_layer_state`、`_choice_reach_valid`、`_CHOICE_PUSH_FIX` 四句、`t_gov_situation_field_types`、`t_situation_rule_point`、`_ck_repo` 等。S5 的 13 案、S6 的 8 案、S9 的統計數字都能照〈範圍〉推出。

## F1
severity: major

blocking: 是。不改的話,實作者照寫出的閘對 AI 呼叫端形同虛設,而這份稿子的存在理由就是這道閘。⚠ 是否接受這個取捨,交編排者。

〈範圍〉4 與〈實務隱患〉。〈範圍〉4 說「人裁定」,但程式沒有任何東西把 `--gap` 綁到人的原話上,而 AI 呼叫端用的 `--consent` 路徑沒有人在確認畫面前擋。

引句:「人裁定這其實是需求缺口時帶 --gap」
引句:「確認畫面印出父條款、來源與缺口種類,人點頭前看得到」

重現輸入:第 3 層存活,沒有終端,帶 `--consent "好"` 和 `--gap spec-missing`。
- 預期(稿子的意圖):第 3 層「需求已經有,只缺測試」不該長出新條款。
- 實際(照 S6 第 7 案的字面):照寫,事件 `gap_src` 是 flag、`gap_layer` 是 3。擋下訊息還直接教 AI 加 `--gap`,AI 只要把旗標補上就過。

查證:
- file: `scripts/lumos:47773`。`_waive_origin_tty` 沒有終端時直接回 `"ai"`,不問任何人。
- file: `scripts/lumos:91232`。`_situation_rule_point` 的 `origin == "ai"` 只檢查有帶 `--consent`,不看原話內容。
- 所以「人點頭前看得到掛在誰底下、缺口種類」只在有終端時成立。AI 代跑時,同意原話只涵蓋條款文字,父條款與缺口種類都沒有人同意過。

稿子〈範圍〉1 的「最小解為什麼不夠」,自己用「判成第 3、4 層的存活帶一句同意原話照樣寫得出條款」當理由。但帶 `--gap` 的路徑同樣只要一句同意原話,這個理由對它也成立。

## F2
severity: minor

blocking: 否。稿子裡一句理由文字與流程互相打架,實作照〈範圍〉4 與〈不做〉寫不會錯。⚠ 這句理由要不要改,交編排者。

〈為什麼〉的 WHY 說「不選:第 2 層一律再問一次人」(2026-11-24 已裁不問)。但〈範圍〉4 最後一條與〈不做〉都規定:第 1、2 層寫回仍要終端答 y 或 `--consent`,也就是每次都要問人。

引句:「第 2 層一律再問一次人(2026-11-24 已裁不問」

另外,WHY 轉述上游裁示的字句與上游原文不同:
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:57`。上游原文是「判成第 2、3 層的存活不問人,直接補子條款或測試」。
- 稿子寫成「判成第 2 層的存活照正文補子條款與邊界測試」。

## F3
severity: minor

blocking: 否。只影響帶 `--gap` 時守的測試算不出來的邊角,事件欄位值沒定義。

〈範圍〉4 只在「沒帶 `--gap`」的分支列了「判讀讀不出來(守的測試算不出來)→ 離開碼 2」。帶 `--gap` 時守的測試算不出來(`_choice_guard` 回 `(None, 原因)`),稿子沒講是擋下,還是照放行、`gap_layer` 記 null。〈範圍〉7 對 `gap_layer` 的 null 只定義了「未判讀或待複核」。

重現輸入:`--parent none --gap body-only`,而 `_choice_guard` 回 `(None, 原因)`。預期:稿子沒定義。

## F4
severity: minor

blocking: 否。三處都是被擋下或測試夾具層面的缺漏,不會寫壞計劃。

(a) 〈範圍〉2 的父條款拒絕清單漏了 `state == "shadowed"`。
- file: `scripts/lumos:16961`。`clause_bindings` 的 `shadowed`(合法定義過、又出現在像清單的認不得的行)是 `defined: True`,但不在 `_clause_parents` 吃的集合裡。
- 照稿子的字面,它既不是「不存在或重複定義」,也不是別的列出的原因。結果是插入後自驗的「上層就是 parent」才失敗,訊息對不上。

引句:「不存在或重複定義 →「計劃沒有 S<n> 這條定義行」」

(b) 〈範圍〉2 的檢查順序是:存在、節、清單項、有上層、半形空白。S3 的 tab 縮排案若緊接在頂層條款之後,縮排寬度 4 ≥ 內容欄 2,會先中「本身有上層」,拿不到預期值表寫的「不是半形空白」。夾具必須用頂格散文隔開,稿子沒寫。

引句:「用 tab 縮排的條款、用全形空白縮排的條款」

(c) 〈範圍〉7 的 `parent`,`existing` 路是「它的上層」(直接上層),寫成子條款路是頂層上層。手寫多層時兩者不一致,稿子沒說明。

## F5
severity: minor

blocking: 否。逾時最後仍是離開碼 2,安全,只是訊息會說錯原因。

〈實務隱患〉說「逾時就照『算不出來』擋下」,但程式不是這樣表現。
- file: `scripts/lumos:88789`。`_choice_seg_fill` 不丟例外。
- file: `scripts/lumos:88864`。`_choice_test_blobs` 逾時回的是 `_CHOICE_TESTS_UNKNOWN`,不是 `None`。
- 結果:覆蓋回指變成「過期」、判讀變成「待複核」,錯誤訊息講錯原因。
- 〈範圍〉5 寫的 `_choice_guard(rr, rng, head, langs=...)` 沒傳 `deadline`,所以建圖譜那一步沒有時限。

引句:「逾時就照「算不出來」擋下請人明講」

## F6
severity: minor

blocking: 否。新閘會讓既有測試紅,實作者一跑就發現,但〈範圍〉沒把它列成要改的項目。

- file: `scripts/test_lumos.py:158284`。`t_situation_rule_point` 的 `point(i)` 沒帶 `--gap` 也沒有判讀。新閘上線後第一個 `point(1)` 就離開碼 2,這個測試整支要補 `--gap`。稿子只在 S4 的新測試裡帶 `--gap`。
- `spec-trace --json` 加 `parent` 鍵,如果有既有測試釘死 `bindings` 的鍵集合,也要跟著改。〈範圍〉8 沒提。

引句:「既有測試 `t_gov_situation_field_types` 跟著補」

## F7
severity: minor

blocking: 否。批次寫回時 `gap_src` 的 layer 路徑大多走不到,撤除條件對最該量到的情況量不到。

〈實務隱患〉自己承認,寫回並提交後,同一份計劃其他存活的判讀(第 1、2、4 層的 `deps_sha` 含整份計劃的條款全文)全部變成待複核。
- file: `scripts/lumos:88628`。`_choice_layer_deps` 對第 1、2、4 層納入整份計劃的條款全文。
- 稿子對這種待複核的處理:只擋下、要求帶 `--gap`,`gap_layer` 記 null,第一項警告也不印。
- 後果:「跟判讀的層不同」的計數 g 只算 `gap_layer` 非 null 的筆數。待複核與未判讀的 flag 事件永遠進不了 g。撤除條件「flag 而且跟判讀的層不同超過一半」在判讀大量缺席或過期時恆為 0,量不到「判讀幫不上」。

引句:「判讀的依據含條款全文,同一件事也會讓下一行的判讀變成待複核」

## F8
severity: minor

blocking: 否。〈回退〉的補救步驟有條件才成立,寫成無條件。

〈回退〉說「刪掉那一行並提交;那一行的 choice-kill killed 會因為殺掉它的測試不再有條款綁而過期」。
- 「過期」的判法是「殺掉它的測試已沒有任何計劃的條款綁著」(`_CHOICE_PUSH_FIX` 的「過期」一句)。
- 如果那支測試同時被父條款或別的條款綁著(例如 S4 夾具裡 `alphaCase` 同時綁 S1),刪掉子條款後不會過期,推送前也不會再要求處置。

引句:「那一行的 choice-kill killed 會因為殺掉它的測試不再有條款綁而過期」

最嚴重 severity:major,blocking 共 1 條(F1)。
