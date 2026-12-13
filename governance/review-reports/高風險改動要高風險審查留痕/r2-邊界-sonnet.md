severity: minor

審查對象:r2 修訂稿 `r2-snapshot.md`,逐節讀完。內部交叉引用(`[[Issues/…]]`、`[[Projects/人工指定高風險路徑_計劃]]`、`[[Projects/留痕驗過審查_計劃]]`、`[[Systems/pitfalls-code-loop]]`、〈不做〉〈回退〉、S14 與第 2、3、4、5 點)的目標都存在。

我沒有跑任何實驗,證據都來自讀程式。圖譜節點(Issue 與 `Systems/pitfalls-code-loop`)我只讀了 Issue 和留痕驗過審查那篇計劃。

1. 〈做法〉第 1 點的函式屬性沒寫每次呼叫先清,S12、S13、S15 在同一個程序裡會互相殘留
spec 段落:〈做法〉第 1、3 點;S12、S13、S15。
引句:「屬性讀不到時當成沒有值」
問題:
- 它講的是屬性不存在,沒講屬性有前一次留下的值。
- 程式現況是每次呼叫 `_codeloop_guard_verdict` 開頭先把 `last_*` 全部清成 None。註解寫「每次呼叫先清,提早 fail-open 的分支不會拿到上一輪的殘留」。file: `scripts/lumos:92106-92107`。
- 新的「mech 算出的分級」與「`_codeloop_pass_verify` 算出的定錨分級」兩個屬性,spec 沒要求同樣的重置。
- 殘留會出在這幾條路徑。這些路徑都不算帳列、不讀 `v["tier"]`,屬性不會被覆寫:
  - `_codeloop_pass_mech` 的 `not_judged` 提早 `return True`。file: `scripts/lumos:80549-80553`。
  - `_codeloop_pass_verify` 開頭「沒有審查帳」的提早返回,這時沒讀帳列。file: `scripts/lumos:80526-80528`。
- 測試裡有直接呼叫 `_codeloop_pass_gate` 並把 `_codeloop_pass_mech` 換成回布林的 lambda 的先例。file: `scripts/test_lumos.py:158702-158711`。這種測試不會經過任何寫屬性的路徑。
- 具體失敗情境:同一個程序先跑一次 high 分級的 S12 輸入,再跑「分級 unknown」的另一組;或先跑 S15 第一種輸入(定錨 high),再跑第三種(沒審查帳)。
  - 第二次會讀到第一次的值,多拒絕一次記通過,或多寫一個 `anchor_tier`。
- 現有 `_clp_pass` 與 `run_lumos` 都是開子程序,所以用它們寫 S12、S13、S15 不會踩到。不過 spec 沒禁止在程序內呼叫。
- 影響:只有 in-process 測試會踩。正式的命令列每次都是新程序。
- 做法:spec 補寫「兩個屬性在入口先清,每條提早返回都要寫入或清掉」。
severity: minor
blocking: 否,只影響測試穩定度,正式單次程序不會殘留。

2. S14 的「兩行回頭條件」與實際檔案的行對不上,第二行整行收掉會連帶刪掉無關的問題
spec 段落:〈做法〉第 5 點、S14。
引句:「那一篇有兩行 2026-12-15 到期的回頭條件跟這份有關」
問題:
- 實際檔案 `Projects/留痕驗過審查_計劃.md` 有四行 2026-12-15 的 REVISIT:第 48、49、50、51 行。
- 第 49 行只問「`pass` 要不要驗帳上分級不低於算出分級」,對得上。
- 第 51 行的主問題是「放行事件綁的迴圈凍結 patch 跟分支改動檔零重疊的筆數,要不要收『迴圈跟分支沒綁定』這個天花板」。「順便判斷 `check` 要不要也讀 `nodes`」只是句尾附帶。
- S14 要求「那兩行回頭條件應收掉」。照字面收第 51 行,會把這份計劃沒回答的綁定天花板那題一起刪掉。
- 做法:spec 要寫明第 51 行只拆掉句尾那半,或把兩半拆成獨立兩行再收。
severity: minor
blocking: 否,文件精度。

3. 〈回退〉的「看原因句確認」在多數情況下看不出開關有沒有生效
spec 段落:〈回退〉第 1 條;S7。
引句:「設完跑一次 `code-loop check` 看原因句確認」
問題:
- 環境變數的讀法照 `_finding_seat_since_key`:strip 後若是純日期就補 `T00:00:00+08:00`,再交給 `_loop_ts_key`,讀不動就退回常數。file: `scripts/lumos:21223-21229`。
- 常數是過去的日期,所以讀不動等於新規則照常生效。
- 使用者常見的錯寫是 `2099-01-01T00:00:00`(不帶時區)。`_loop_ts_key` 對沒帶時區的回 None,會悄悄退回常數。file: `scripts/lumos:22719-22735`。
- 這時 `code-loop check` 要有一筆「分級不合」的紀錄,才會因為新規則擋下並印出分級原因句。
- 紀錄正常時,開關有效與退回常數都印同一句 `有效留痕(passed@…)`。〈做法〉第 2 點沒有規定原因句或掛鉤輸出要印目前生效日或「開關已生效」。
- 失敗情境:想停用的人手上剛好沒有錯配紀錄,照 spec 步驟做完,看到的輸出無法分辨開關是否生效。
- 做法:要嘛讓 `check` 在環境變數非空時印一行「生效日採用:…」,要嘛〈回退〉改成「用一筆定錨 light 的紀錄驗證會放行」。
severity: minor
blocking: 否,文件可執行性。

4. 欄位畸形的規則只涵蓋治理帳的 `nodes` 一側,本機紀錄的 `loop` 與時間欄位的其他形狀沒有預期值
spec 段落:〈做法〉第 2、4 點;S16。
引句:「nodes 不是清單、是空清單、第一項不是非空字串,都當成沒帶迴圈編號」
問題:
- 〈做法〉第 2 點規定 `_codeloop_record_tier_ok` 只吃「紀錄形狀」,即本機紀錄檔或經 `_codeloop_mark_from_event` 轉換後的事件。
- 因此本機紀錄檔的 `loop` 欄位若是空字串、數字、清單,規則沒有寫:
  - 驗證 `loop` 的位置在轉換函式還是在判定函式,沒講。
  - 本機路徑的 `loop` 沒有 `nodes` 那層檢查可借。
- S16 的輸入也只列了 `nodes` 三種、時間「數字」一種。
- 〈做法〉第 4 點明寫的 ts「空的、沒帶時區、讀不動」三種(空字串、純日期、`2026-12-12T00:00:00`、亂字)沒有任何條款或預期值。時間欄位缺席(沒有 `ts` 鍵)也沒有。
- `anchor_tier` 有、`loop` 沒有時,照第 2 點最後一種分支算「沒帶編號」放行,即使 `anchor_tier` 是 light,也沒有條款講這個結果。
- `nodes` 第一項是純空白字串(非空字串)會被當成迴圈編號。擋下訊息的指令會印出帶空白的編號。S16 沒有這一格。
- 要求測試「寫得出斷言」:這幾格現在寫不出預期值,都得測試作者自己決定。
severity: minor
blocking: 否,測試列舉完整性。

5. S13 的「與修改前相同」沒有預期值來源,而且和 S15 第二種輸入對「輸出」的口徑衝突
spec 段落:S13、S15、預期值表 S13。
引句:「當改動不是 high,推送閘與 `code-loop pass` 的輸出應與修改前相同」
問題:
- 修改前的工具不在測試裡,測試只能內嵌寫死的字串。表格的預期欄只寫「與修改前逐字相同」,沒給字串,也沒說是 stdout、stderr 還是檔案內容。
- S15 的第二種輸入是定錨 light 的輕量迴圈在非 high 改動上記通過。它要求本機紀錄檔與治理帳事件新增 `loop` 與 `anchor_tier`。
- 同樣是「非 high 的 `code-loop pass`」,S13 若含檔案內容就與 S15 矛盾。若只是 stdout,spec 要寫明。
- 做法:S13 改成列出被比對的具體字串(推送閘 `tier=standard(非 high)` 一行,`pass` 兩行 stdout),或明講只比 stdout/stderr。
severity: minor
blocking: 否,測試可寫性與口徑。

6. 沒帶迴圈編號紀錄的原因句會講出不成立的話,S5 又只釘住後半句
spec 段落:〈做法〉第 2 點第五項;S5;〈實務隱患〉倒數第六條(工具更新前後交界)。
引句:「沒帶迴圈編號:算數,原因句後面加一句」
問題:
- 加的那一句寫的是「專案沒有審查帳,沒有驗審查等級」。
- 〈實務隱患〉自己承認,有審查帳的專案也會出現無編號紀錄,例如舊版工具寫的本機紀錄。這時句子的前半「專案沒有審查帳」不成立,會誤導。
- S5 的條款與預期值只釘「沒有驗審查等級」。審查帳在不在各一次的測試,可能只對得上後半。
- 做法:拿掉「專案沒有審查帳」,只寫「這筆紀錄沒帶迴圈編號,沒有驗審查等級」。
severity: minor
blocking: 否,措辭精度。

7. 「一定是新編號」的絕對說法不成立,而且第二次被擋時印出的指令會是同一條
spec 段落:〈做法〉第 2 點第三項。
引句:「一定是新編號:迴圈的分級第一筆定下就不能換」
問題:
- 指令是原編號加 `-high`。若這個新編號已經存在且定錨不是 high(曾被錯開成 standard 或 light),`loop next <原編號>-high --tier high` 照樣會被「分級第一筆定下就不能換」拒絕。
- 這個拒絕訊息 r1 已重現。file: `scripts/lumos:41630-41634` 是 `_loop_anchor_tier`,`loop next` 用同一支判定。
- 同一個改動被擋第二次時,擋下訊息只比對紀錄上的迴圈編號,不查 `-high` 那個編號存不存在,所以印出同一條走不通的指令。
- 原編號已經以 `-high` 或 `-std` 結尾時,結果是 `code-x-std-high` 之類。這在語法上可行,但 spec 沒測。
- 空白、引號、中文編號:`_rf_qloop` 先 `shlex.quote` 再清控制字元,整個 `{loop}-high` 一起傳進去的話指令正確。file: `scripts/lumos:21150-21155`。
- 但 `_codeloop_pass_precheck` 要求編號以 `code-` 開頭、不含路徑字元。file: `scripts/lumos:80407-80414`。
  - 從治理帳 `nodes` 還原出來的編號不一定符合這個前綴(手寫事件),第 2 點沒講怎麼處理。
- 做法:S1 補一格預期值,涵蓋「新編號已存在且非 high」時改印不同編號或明示原因。
severity: minor
blocking: 否,邊界案例,用戶改編號可自行排除。

8. 做法寫了「環境變數跳過照舊生效」,條款與預期值都沒有對應
spec 段落:〈做法〉第 2 點第一項;〈不做〉最後一條。
引句:「既有的環境變數跳過照舊在那裡生效」
問題:
- `_codeloop_review_block` 的 `_codeloop_marker_skipped` 是在整側都沒認到之後才判。file: `scripts/lumos:92497-92504`。
- 這份設計新增了第二個擋下原因,但 S1 到 S16 沒有一條測「分級不合被擋、`LUMOS_SKIP_CODE_LOOP=1` 放行」。
- 我沒有執行任何帶 `LUMOS_SKIP_` 的指令,只讀程式確認這條路徑存在。
severity: minor
blocking: 否,〈做法〉有行為但沒有條款。

9. 定錨分級是空的、但迴圈有編號時,紀錄寫不寫 `loop` 欄位沒講清楚,本機與 CI 會判得不一樣
spec 段落:〈做法〉第 1 點。
引句:「沒有值的時候(專案沒有審查帳)兩個欄位都省略不寫」
問題:
- 括號只寫了沒審查帳這一種情況。另一種是帳在、迴圈帶輪次,但每列都沒有 tier 欄位:
  - `_codeloop_pass_shape` 在 `fmt != "none"` 時回 `(None, False)`,放行到驗判定那條。file: `scripts/lumos:80442-80452`。
  - `_loop_anchor_tier` 此時是 None。
- 這種情況治理帳照現有行為把編號寫進 `nodes`。「兩個欄位都省略」若也指本機的 `loop`,本機紀錄沒有編號,推送閘判「沒帶編號」放行。
- 而 CI 讀到的事件有 `nodes` 但沒有 `anchor_tier`,判「沒記審查等級」擋下。
- 這會讓本機放行、CI 擋下。條件是記通過當下分級不是 high 而推送時是 high(〈實務隱患〉第 5 條已承認範圍會不同)。
- S8 的輸入「帶迴圈編號、沒有定錨分級」寫的是紀錄形狀,沒有涵蓋 `pass` 寫入端在這個輸入下到底寫不寫 `loop`。
- 做法:第 1 點明寫「有編號、定錨是空」時 `loop` 照寫、`anchor_tier` 省略。
- ⚠ 觸發條件窄,我沒有重現。
severity: minor
blocking: 否,觸發條件窄且 CI 是後盾。

逐節結論:
- 白話:已讀,無 finding。
- 現況:已讀,無 finding。逐項核對,程式碼都對得上:
  - 本機紀錄不記編號:`_codeloop_write` 只寫四個鍵。file: `scripts/lumos:80324-80332`。
  - `_codeloop_mark_from_event` 不帶 nodes:file: `scripts/lumos:80247-80250`。
  - 事件的 nodes 只有 `[loop]`:file: `scripts/lumos:80335-80361`。
  - `_codeloop_pass_mech` 與 guard 同一支判定:file: `scripts/lumos:80545-80563`。
- 做法第 1 點:見 finding 1、9。治理帳事件新增欄位不影響既有位元組比對,這一點 r1 已確認。
- 做法第 2 點:見 finding 4、6、7、8。
  - 三個認紀錄的地方的呼叫端我只找到兩個:`_codeloop_read`(`scripts/lumos:92276`)與 `_codeloop_merge_side_pass`(`scripts/lumos:82655`)。
  - 另一個呼叫端 `scripts/lumos:92247` 是表態,不受影響。
  - 合併那一側 `_codeloop_merge_side_record` 本來就由新到舊逐筆試(`scripts/lumos:82605-82650`),spec 的「分級比對放進逐筆試」可行。
  - 追尾豁免與同版紀錄兩處落到 `_codeloop_review_block`,現有程式的原因句分支寫在 `scripts/lumos:92298-92303`,確實需要覆蓋,spec 已寫明。
- 做法第 3 點:除 finding 9 外已讀,無 finding。
  - 插入位置(`_codeloop_pass_verify` 讀完帳列之後、`_codeloop_pass_shape` 之前)與「分岔點等於 HEAD 回 standard」都對得上。file: `scripts/lumos:80452-80456`、`scripts/lumos:92150-92153`。
- 做法第 4 點:環境變數的各種輸入對照如下。
  - 空字串、純空白、純日期、帶時區、不帶時區、亂字、遠期:都符合「讀不動就用常數」。
  - 遠期日期(如 `9999-12-31`)可行;不帶時區的時間與亂字會退回常數。
  - 紀錄 `ts`:
    - 剛好等於生效日:`_loop_ts_key` 轉成 UTC 秒數,等於的判新規則,與 spec 一致。
    - 差一秒:判舊規則,一致。
    - 不同時區的同一瞬間:UTC 秒數相同,一致。
    - 空字串或沒有 `ts` 欄位:`_loop_ts_key` 回 None,spec 定為新規則。
    - 數字:`ts.replace` 會丟 AttributeError,spec 已寫「先判型別」。
  - 見 finding 3、4。
- 做法第 5 點:已讀。
  - 對留痕驗過審查那篇的引用:「code-loop check 讀判定」「只在 tier=high 要求」「審查帳預設不進版控」都能在原文找到。
  - 「兩行回頭條件」見 finding 2。
- 驗收條款與預期值表逐列對:
  - S1、S2、S3、S4、S6、S8、S9、S10、S11:條款與預期值一致,輸入輸出沒有一邊多一邊少。
  - S5:見 finding 6。
  - S7:預期值寫「照常數判」,但常數的值在實作時才填。測試要靠記錄時間落在常數前後才看得出擋或放,spec 沒給紀錄時間。這個與 finding 3 同根,不另開一條。
  - S12:條款與預期值一致,取排除情形列舉也核對得上。
  - S13:見 finding 5。
  - S14:見 finding 2。
  - S15:三種輸入造得出來。
    - 定錨 high 帶輪次已凍結:`_clp_repo` 加 `_make_high_tier_repo` 可造。file: `scripts/test_lumos.py:28621-28640`、`scripts/test_lumos.py:29208-29236`。
    - 輕量:`t_codeloop_pass_light_loop` 有先例。
    - 沒審查帳:`t_codeloop_pass_no_ledger_unchanged` 有先例。
  - S16:見 finding 4。
- 不做:已讀,無 finding。
- 實務隱患:已讀,無 finding。
- 回退:見 finding 3。
- 合約候選:已讀,無 finding。
- 依據來源:已讀,無 finding。
- 審計修正紀錄:已讀,無 finding。

實務隱患鏡頭:
- 守衛面(放行條件):有。判錯方向兩種,spec 已涵蓋;新增的隱患在 finding 3、9。
- 金流:無,spec 已寫不碰付款與點數。
- 對外送出:無,不寄信、不呼叫外部服務。
- 不可逆:無,多寫兩個欄位與一個生效日,revert 即回復。
- 併發:無新風險。紀錄檔與治理帳寫入沿用既有寫入函式。
- 資安:自抄的定錨分級不防偽造,spec 已在〈不做〉與〈實務隱患〉明講,符合工具鏈威脅模型,不標。

圖譜節點判定:
- `Issues/高風險改動用輕量審查通過也能推送`:這份設計不破壞它。它的修好條件是「判 high 的範圍拿 light 或 standard 定錨的通過紀錄會被擋並印出開 high 迴圈的指令」,S1、S2、S12 剛好滿足。唯一落差是無編號紀錄與舊版工具紀錄不在擋下範圍,spec 已在〈不做〉與〈實務隱患〉自陳。
- `Systems/pitfalls-code-loop`:我沒有讀它的合約行,只能確認它存在,所以不下「不影響」的結論。

最嚴重的是 minor(共 9 條,測試穩定度、文件精度、列舉完整性類),blocking 共 0 條。
