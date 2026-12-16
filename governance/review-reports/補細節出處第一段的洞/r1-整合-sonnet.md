severity: major

我用臨時 repo 實跑現況與 HEAD 舊版對照。臨時目錄已刪,repo 沒被改動。

## 逐節

- 白話、需求原話、為什麼、用詞:已讀,無 finding。
- 範圍 1(末輪八條)、範圍 2(AI 提案、人同意):已讀,無 finding。
  - 我用臨時計劃跑 `spec-origin`:`同意 P1` 加 `AI 提案、人同意` 那列,判成 `agreed`,印出 `P1「最多問 5 題」、Q1「好」`。
  - 在 HEAD 舊版跑同一份,標頭被判「格式看不懂」。回退段這部分說對了。
- 範圍 3 是 finding 4、5;範圍 4 是 finding 1、2、3;不做是 finding 1;回退是 finding 6。
- 範圍 5、驗收條款、預期值表、依據來源:已讀,無 finding。

## Finding

1. 「不改任何一道檢查擋不擋」不成立,擋下與放行會因 Kotlin 規則改變
severity: major
   blocking: 是(這句不改,實作者與三個月後的接手者會誤信沒有任何閘的結果變動,審查也不會去查這些消費端)
   引句:「不改任何一道檢查擋不擋;條款行的格式與指紋不變。」
   - 改的是 Kotlin profile 的方法正規式 `KOTLIN_TEST_RE`。它是 `discover_test_methods` 的共用輸入,所有認 Kotlin 測試名的地方都看得到新名字。
   - 消費端逐個查:
     - **規格閘,風險低加嚴**:`_clause_check_twoway` 對懸空、設定認不到、只被提到、壞名的條款印 ✗ 並擋下。
       - 實測:條款綁 `[test:超過上限要擋]`、測試是 `@Test fun 超過上限要擋()` 且沒有反引號。舊版 `spec-trace` 判「懸空(只被提到)」,新版判「綁了」。
       - 也就是風險低計劃原本被擋,現在放行。
     - **健檢 Check S5**:同一組狀態,警告會消失。
     - **推送前合約測試閘**(`★INVARIANT★` 綁的測試):原本回「懸空」或「偽證據」直接紅,現在走 `real` 並真的去跑。結果可能綠也可能紅,擋不擋跟著變。
     - **殘留索引**(`_residual_test_files`):`test_files` 現在多收這些檔。
       - `pitfalls` 的守備檔集合變大,風險分級可能因此升高。
       - 健檢的索引比對會把舊索引判成與圖譜不一致,要求 `--reindex`。
     - **紅燈版素材**(`_redbase_find_one`):原因從「找不到測試檔」變成「切不出這支函式」。
       - 因為 `_tg_functions` 不認中文函式名,這是第二套規則跟新規則分岔。
   - spec 只在〈實務隱患〉提一句「多跑到的測試若是紅的會被看見」,沒講規格閘會放行、索引會失效,也沒列這些消費端。
   - 建議:把「不改任何一道檢查擋不擋」改成「只改 Kotlin 測試名的辨識;下列消費端的結果會跟著變」,並列出上面清單。
   - 引句佐證:`scripts/lumos:15230`(`_clause_check_twoway`)、`scripts/lumos:7785`(`discover_test_methods`)、`scripts/lumos:36196`(`_residual_test_files`)、`scripts/lumos:36405`(索引比對)、`scripts/lumos:89606`(合約測試閘 dangling/fake 判紅)。

2. 範圍 4 把改動點寫錯了位置
severity: minor
   blocking: 否(實作已寫對,只是文件會誤導)
   引句:「測試名的共用規則改成首字可以是中文(Java 那條本來就這樣),綁定、規格閘與選擇點都找得到。」
   - 共用的名稱規則 `_test_name_ok` 本來就收中文,首字沒有限制。
   - 實際改的是 `KOTLIN_TEST_RE`,是 Kotlin profile 自己的方法正規式。
   - 三個月後的人照字面去改 `_test_name_ok` 會找錯地方。
   - file: `scripts/lumos:6611`、`docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:82`

3. 新綁得到的中文名 Kotlin 測試,在測試防竄改比對裡仍是看不到的
severity: minor
   blocking: 否
   引句:「所以中文開頭、沒加反引號的 Kotlin 測試在那裡照舊看不到。」
   - spec 把它當成「不動」。後果沒講:這些測試現在被當成合約的真證據去跑,卻不受防竄改比對保護。
   - 弱化它的斷言,新增告警閘照樣看不見。
   - 建議寫進〈它抓不到什麼〉,附回頭看的條件。
   - file: `scripts/lumos:66659`(`_TG_NAME_RE` 只收 ASCII 開頭)

4. 選擇點「人確認過」的流向:沒有拿它決定擋不擋,這點 spec 說對了;另有一個細節沒講
severity: minor
   blocking: 否
   引句:「這只影響提醒文字與放行紀錄上的標記,不影響擋不擋。」
   - 已驗證:`_ChoiceClauseOk.ok()` 只用在三處,三處都只管提示行與放行紀錄欄位。
     - 人讀版的 `_CHOICE_CLAUSE_NO_OK` 提示行(`scripts/lumos:100438`、`100640`)。
     - 整條放行寫入的 `clause_confirmed` 欄位(`scripts/lumos:100682`、`100719`)。
     - 健檢只數 `clause_confirmed is False` 那幾筆(`scripts/lumos:52122`)。
   - `bad.append` 與擋下與否都不看它。
   - 沒講的是:`clause_confirmed` 是布林值,「人說的」與「AI 提案、人同意」(spec 自己稱較弱)都寫成 true。
   - 之後從放行紀錄看不出哪些其實只是同意提案。
   - 這些條款會從健檢「找不到人確認過」的清單裡消失。
   - 建議在說明裡明寫這個混同。
   - file: `scripts/lumos:20094`(`_so_confirmed_clauses` 把 `human` 與 `agreed` 併成一類)

5. 手冊與用詞沒給「什麼算同意」的字樣,也沒講先後的比法
severity: minor
   blocking: 否
   引句:「什麼算同意照字面判,三關都要過:沒有概括授權的字樣、沒有否定或反問或只要一部分的字樣、有同意的字樣。」
   - 三組字樣只存在 `_SO_DELEGATE_PAT`、`_SO_REFUSE_PAT`、`_SO_CONSENT_PAT`(`scripts/lumos:19054` 一帶),spec 與手冊都沒列。
   - 沒有脈絡的人寫「好,不用再問了」會被擋,因為「不用」在否定組;寫「對了,另外加…」會被當同意,因為「對了」在同意組。
   - 手冊範例只給提案與舉證列,沒給回覆那一行的完整寫法(誰、日期、`同意 P1`)。
   - 「後來」「之後」是以檔案裡的先後為準(`_so_agreed_source` 逐筆走 `quotes`),不是日期。spec 沒講。
   - 建議手冊補一行回覆範例和字樣原則;預期值表裡的「以後面那筆為準」註明是檔案順序。

6. 回退段的後果不完整
severity: minor
   blocking: 否
   引句:「還原後標頭帶「同意 P1」的那幾筆會列成格式看不懂、不算原話,把那幾個字刪掉就恢復。」
   - 標頭那段屬實(已用舊版驗證)。但只刪標頭字樣不夠:
     - 舉證表裡 `AI 提案、人同意` 那幾列,舊版會報「誰說的要寫人說的或原本就這樣」並不計入,也要改。
     - 還原後,綁中文名 Kotlin 測試的條款與合約又變回懸空,規格閘與推送前合約測試閘會再擋(見 finding 1)。
     - 已寫進索引或放行紀錄的 `test_files` 與 `clause_confirmed: true` 不會自己退回。
   - 「治理帳與放行紀錄的格式沒變」這句仍然正確。
   - 建議補上這兩項,並說明還原後要跑 `guard residual --reindex`。

7. JSON 輸出新增欄位與新狀態,spec 完全沒提
severity: minor
   blocking: 否
   引句:「條款小計與 `spec-trace` 分開標;綁的條款屬於這一類的測試不因此標暫定。」
   - 實跑結果:
     - `spec-origin --json`:`claims.*.state` 出現新值 `agreed`,`quotes[]` 多一個 `agree`,頂層多 `from_agreed`。
     - `spec-trace --json`:`origin.S1.state` 出現 `agreed`。
   - 用 `grep` 查過 `skills`、`hooks`、`scripts`,沒有任何程式或手冊靠 `human|before|ai` 的列舉判斷,目前沒有現成的消費端壞掉。
   - 風險只在外部腳本若硬編三種狀態。
   - 建議一句話寫進〈範圍〉2,說明是新增值而非改格式。
   - file: `scripts/lumos:20320`(`_so_jsonable`)、`scripts/lumos:20472`(`_so_trace_origin`)

8. 風險分類:這份計劃自己沒做「守衛面」判定
severity: minor
   blocking: 否
   引句:「已排除:不可逆:唯一的寫入是計劃筆記,在版控裡」
   - 〈實務隱患〉只列了金流、對外送出、不可逆三類已排除。我在臨時計劃跑 `spec-gate`,它會要求四類:金流、對外送出、不可逆、守衛面。
   - 這份計劃改了「閘看到什麼」(finding 1),守衛面不能排除,風險應判高。
   - 它本來就在走設計審,結論不變,但該寫成「守衛面:有,原因…」,而不是漏掉。

## 風險類逐類

- 金流:無。只讀計劃與測試檔,不碰交易。
- 對外送出:無。不連網、不寄送。
- 不可逆:無。唯一的寫入在版控裡。放行紀錄的 `clause_confirmed: true` 一旦寫入,還原提交不會自己退回,但格式沒變、不影響閘(見 finding 6)。
- 守衛面:有。見 finding 1(規格閘低風險加嚴、合約測試閘、殘留索引與 `pitfalls` 分級)與 finding 8。

最嚴重等級為 major,blocking 共 1 條(finding 1)。
