severity: major

## C1 改掉 `@Config(sdk` 的判法,但現有測試與驗收條款還釘著舊行為,計劃沒列要改
severity: major
blocking: 是(照計劃字面實作,現有測試翻紅,並留下一條自相矛盾的驗收條款;已綁定的測試又得走簽名流程)
引句:「Systems/test-guard 補一條 WHY(第 3 項,附 Robolectric 原始碼出處)」
1. `scripts/test_lumos.py:123880` 的 `t_tq_guard_skip_added` 逐項斷言 `@Config(sdk = [28])` 要列 `tq/skip-added`。
2. 同一支測試的 `scripts/test_lumos.py:123911` 又斷言 `@org.robolectric.annotation.Config(sdk = [28])` 要列。照計劃拿掉 `Config\s*\(\s*sdk` 後,這兩處都會翻紅。
3. `Projects/Android測試防竄改檢查_計劃` 的 [S1] 驗收條款(綁 `[test:t_tq_guard_skip_added]`)寫明 `@Config(sdk` 要列 `tq/skip-added`。同一份計劃的表格列(第 118 行)也列了它。
4. `skills/lumos-project-notes/commands/test-quality-standard.md:38` 把 `@Config(sdk` 列在「抓什麼」。
5. 計劃〈範圍〉5 只列四篇 WHY 與 seat-check、lint-waive 的用法,沒提到改這支既有測試、改舊計劃的條款與表格、改 test-quality-standard.md。結果有三種:
   - 推送閘跑到這支測試會紅。
   - 舊計劃的 [S1] 與新計劃的 [S6] 互相矛盾,doctor 的合約綁定無法同時成立。
   - 標準文件繼續教人「`@Config(sdk` 會被抓」。
6. 改 `test_lumos.py` 還要先簽名(`anchor approve`)。計劃沒把這步排進去。

## C2 工具檔跟指紋清單在同一次推送一起改,就能躲過小改動閘的「裁判檔」維度
severity: major
blocking: 是(放行能繞過已審的判定)
引句:「`_small_change_check` 拿到 `_sc_changed_files` 的清單後,濾掉新路徑在 `_vendored_skip(rr, git_range)` 裡的列」
1. `_vendored_state` 讀的是範圍終點那一版的 `.lumos/vendored.json`(`scripts/lumos:36408` 起,`ref=_end`)。這份清單就在被審的差異裡。
2. 輸入:範圍同時改了 `scripts/hooks/pre-push`(弱化掉)和 `.lumos/vendored.json` 裡它的 sha256(改成新內容的指紋)。
3. 預期:`_sc_history` 的 `scripts/hooks/` 判斷(`scripts/lumos:16707` 起)點名「碰到裁判檔」,小改動閘不過。
4. 照計劃會得到:`pre-push` 在終點上「內容對得上指紋」,整列被濾掉。剩下只有 `.lumos/vendored.json`,它不是程式檔,也不在 `_BOOKKEEPING_FILES`,只算一點相對量。裁判檔維度看不到 hook,閘通過。
5. `scripts/test_lumos.py` 與 `scripts/hooks/*` 同樣在 `_VENDORED_ALL`,一樣能這樣躲。
6. 計劃〈實務隱患〉只講「指紋對不上才照掃」,沒想到指紋清單本身在差異裡。
7. 這裡有取捨:S1 的合法情境(新專案第一次推送、`lumos update`)會同時新增或更新工具檔與清單,不能一律拿起點的清單來比。
   - 合理折衷:`_sc_history` 的裁判檔判斷用沒濾過的清單,只豁免「指紋同時等於起點清單與終點清單」的檔;起點沒有清單時(第一次推送)才全看終點清單。
   - 計劃至少要寫明這條界線,並補一支「工具檔加清單一起改」的反向測試。

## C3 `seat-check` 第③步「結尾比對」會在席名對不上時悄悄挑錯席
severity: major
blocking: 是(派工單檢查判錯席,unreported、out_of_scope 與越界帳都錯)
引句:「③沒有完全相等的,取檔名以 `-<席名>` 結尾的席裡席名最長的那一席,最長的不只一席就算對不上。」
1. 卷證裡有真實的例子(靠 `round` 欄推出檔名前綴,再看 `r1-*.md` 與 `seats` 席名比對):派工單 `r1-dispatch.json` 的席名是 `s1-correctness`、`s2-boundary`、`s3-contract`、`s4-resource`、`arch`、`ext-finder`、`ext-veto`。
2. 報告 `r1-s4-resource-arch.md`(不是任何一席的名字)沒有完全相等的席。
3. 預期:rc2,列出席名,請用 `--seat` 指定。
4. 照計劃:`-arch` 剛好是檔名結尾,挑中 `arch` 席,用它的材料判。報告其實是 `s4-resource` 那邊的,於是 `unreported` 與 `out_of_scope` 全是誤報,帶 `--ledger` 還會把錯的席名寫進越界帳。計劃的 S5 只測了「沒有任何席是檔名結尾」。
5. 同類的還有 `r1-收斂後複審-整合-sonnet` 這種複審報告。它會被當成原席的報告,用第一輪材料判,不報錯。
6. 建議:③ 的結尾比對要求檔名在 `-<席名>` 前面剛好是 `<round>-`(或已知前綴),否則 rc2。
7. 另外,第②步與第③步並存是多餘的:②的完全相等情形被③涵蓋。計劃的 S4 第四列(`sonnet` 與 `正確性-sonnet` 並存)能不能區分「最長」和「第一個結尾符合」,要看派工單裡席的排列順序。計劃沒規定順序,測試要把短名排前面才有效。

## C4 `seats` 是空陣列或元素是字串時,從恆 rc0 變成 rc2
severity: minor
blocking: 否
引句:「`seats` 不是陣列、元素不是物件 → rc2。」
1. 現行對沒有 `materials` 的派工單一律 vacuous、rc0。
2. 卷證裡有 23 個 `seats` 元素是字串的(例:`code-gov-stats-root/r1-dispatch.json` 的 `"單reviewer-sonnet"`)。計劃的做法會把這些原本 rc0 的舊派工單變成 rc2 擋下。
3. `seats: []` 在計劃裡也沒交代:「有 `seats` 陣列」成立,但挑不出席,同樣變 rc2。
4. 建議:字串元素與空陣列照舊 vacuous,rc2 只留給 `seats` 不是 list。要擋就在計劃裡明寫,並說明這些舊檔不再讀。

## C5 席名重複與只有 `auditor` 的席,計劃沒說怎麼挑、輸出填什麼
severity: minor
blocking: 否
引句:「輸出的 `seat`、`lens` 欄與 `--ledger` 寫的越界紀錄的 `seat`,改填挑到那一席的值」
1. 卷證裡 1575 個 seats 元素沒有 `seat` 鍵、只有 `auditor`。這些要取 `auditor` 當席名(〈用詞〉有寫)。
2. 輸出的 `seat` 欄卻寫「挑到那一席的值」。若實作直接取 `seat` 鍵,越界帳與 JSON 的 `seat` 會是 null,`seat_used` 也可能是 null,跟「用最外層時是 null」分不出來。
3. 派工單裡席名重複(用 `auditor` 備援後仍有 10 份重複)時,②「完全相等的那一席」挑哪一個沒定義。
4. 建議:`seat`、`seat_used`、越界帳都填「席名(seat 或 auditor)」,席名重複一律視為對不上、rc2。

## C6 `@Config(` 括號裡找 `minSdk`、`maxSdk` 的寫法沒定,naive 實作漏報,測試也不守這個
severity: minor
blocking: 否
引句:「改成 `@Config(` 括號裡(同一行)出現 `minSdk` 或 `maxSdk` 參數才算。」
1. 用 `[^)]*` 找到第一個 `)` 為止的寫法,會漏掉 `@Config(sdk = intArrayOf(33), minSdk = 33)` 這種 `minSdk` 在 `intArrayOf(…)` 之後的寫法。
2. 依據查到的 Robolectric 原始碼(`DefaultSdkPicker.configuredSdks`),`minSdk` 或 `maxSdk` 有值時完全不看 `sdk`。所以 `sdk` 加 `minSdk` 並存,實際行為由 `minSdk` 決定,漏判是真漏。
3. 用貪婪 `.*` 的寫法則相反。它不會把行尾註解當成命中,因為 `kept` 已經剝掉註解;但字串常值留著,`qualifiers = "…minSdk…"` 會誤報。
4. 計劃的 S6 只測 `[34]` 與單獨 `minSdk = 30`。`qualifiers` 先寫、`sdk = intArrayOf(…)` 先寫都沒測。
5. 順便:同一份原始碼顯示「單邊寫了、範圍落在支援版本內」(例如只寫 `minSdk = 30`)是跑得起來的收窄,不是空範圍。這類候選仍屬保守誤報,計劃已承認。兩邊都寫而範圍反了或落空,是丟例外讓測試失敗,不是跳過。
6. 〈天花板〉第 3 點只講跨行,沒提 `intArrayOf(` 這類同一行的括號巢狀。

## C7 空樹前綴放行的細節:跟真提交前綴撞到,與大寫
severity: minor
blocking: 否
引句:「起點是空樹(完整 40 碼,或推送閘印的那種至少 7 碼的前綴、而且是空樹的前綴)就直接收成空樹,不要求是提交;終點仍要是提交。」
1. 計劃是先判空樹前綴、直接收成空樹,不先試著解成提交。真有某個提交的 sha 以 `4b825dc` 開頭時(機率極小),會被當成「從空樹算」而非「從那個提交算」。
2. 先試解成提交、解不出才判空樹前綴更穩,成本是多一次 `rev-parse`。
3. 大寫 `4B825DC` 在 git 裡認得,計劃的判法會落到「兩端要解得到提交」。這是大聲失敗,可接受,只是計劃沒講。
4. 已讀,其餘邊界無 finding:`_lens_trusted_ref` 已處理起點等於空樹;`_choice_skip_dirs_at`、`_kt_sit_hunks`、`_vendored_state` 對完整 40 碼空樹起點都能運作(`git show <空樹>:<檔>` 失敗,當成沒有)。

## C8 `--seat` 在最外層有材料時被靜默忽略,席名印進訊息沒消毒
severity: minor
blocking: 否
引句:「最外層有非空 `materials` 時照舊用最外層、不看 `seats`。」
1. 卷證有 487 份派工單同時有最外層 `materials` 與 `seats`。使用者明明帶了 `--seat 資安-sonnet`,結果仍用最外層那份,輸出的 `seat_used` 是 null,沒有任何提示。
2. 建議:帶 `--seat` 又用了最外層時,印一行提醒(或 rc2)。
3. rc2 訊息要「列出派工單裡的席名」。席名來自派工單 JSON,可能含控制字元、跳脫序列或換行。程式其他輸出路徑都用 `_kill_esc`、`_esc_clean`,計劃沒要求這裡照辦。

## 已讀,無 finding
- 第 1 項的「只看新路徑」與刪除列的處理:刪除列新舊路徑相同,`_vendored_skip` 已含「起點原封不動、終點已刪」。改名成自己的檔會被保留,算得對。
- 第 1 項的 `_lint_new_tools`:`pairs_all` 確實只有 `scripts/lumos:45825` 一個呼叫端,濾完為空時走既有的 `no-files` 出口。
- 第 4 項放行檔格式:`--diff` 寫進去的放行跟沒帶 `--diff` 的同格式(鍵是 `choice:<檔>:<行指紋>`),新舊程式互讀沒問題。
- 第 4 項越界帳與放行檔的新舊互讀:舊越界帳讀端沒有讀取者,`seat` 值的改變不影響別處。
- 第 3 項引用的 Robolectric `DefaultSdkPicker.java`:`sdk` 不支援的版本確實不在此處丟例外(留給後面驗證),空集合只在單邊且範圍反了時回傳,與計劃的說法一致。

臨時目錄 `/tmp/lumos-seat-work/fx2/正確性-sonnet` 已用字面絕對路徑刪除。
