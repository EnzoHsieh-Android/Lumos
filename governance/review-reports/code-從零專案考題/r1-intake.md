# r1 收貨紀錄(code-從零專案考題)

七席收齊後才存檔。引句全部錨得到;邊界席有兩處等級宣告帶括號說明,用 report-normalize --write 搬成標準寫法,沒改等級。

## 重現表

重現依據是各席附的指令與輸出(見各席報告),編排者逐條讀原碼核對;修後的抓錯能力另外逐一拿掉守衛驗證,輸出在 `r1-repro.txt`。

| id | 席 | 報告編號 | 原報 | 重現 | 發現 | 去向 |
|---|---|---|---|---|---|---|
| C1 | 正確性 | F1 | major | HIT | 推送比較範圍不同 | 折:每個版本都先推骨架再推功能;`t_measure_compares_like_with_like` |
| C2 | 正確性 | F2 | major | HIT | 一次沒回寫成少抓 N 題 | 折:有題目沒審成就寫判不出;`t_small_gaps_are_called_a_tie` |
| C3 | 正確性 | F3 | major | HIT | 材料產不出來照樣比 | 折:鏡頭指令失敗、空白、提問沒跑成都停下;材料存進結果檔;`t_measure_compares_like_with_like` |
| C4 | 正確性 | F4 | major | HIT | 測試作弊比對讀錯欄位 | 折:讀 rule 與 message;補真實形狀的非空案例;`t_segment_readers` |
| C5 | 正確性 | F5 | major | HIT | 保留題加 --prove 外流 | 折:沒有 --seal 時拒絕;`t_holdout_run_leaks_nothing_and_leaves_a_record` |
| C6 | 正確性 | F6 | minor | HIT | 只問到沒扣正確版的同一句 | 折:相同的句子扣掉;`t_only_asked_is_not_caught` |
| C7 | 正確性 | F7 | minor | HIT | 選擇點失敗仍算跑了 | 折:看離開碼;報告另寫幾題這一段沒跑成;`t_segment_readers`、`t_totals_always_carry_the_count` |
| C8 | 正確性 | F8 | minor | HIT | 回覆前有方括號就讀不出 | 折:找第一個物件清單;回到一半斷掉仍判不出;`t_reviewer_never_counts_a_broken_answer_as_silence` |
| C9 | 正確性 | F9 | minor | HIT | 等機器沒有上限 | 折:最多兩小時;`t_nothing_waits_forever` |
| B1 | 邊界 | F1 | major | HIT | 三題字句漏認 | 折:補字句,句子收進判讀清單;`t_judged_sentences_stay_judged` |
| B2 | 邊界 | F2 | major | HIT | 「條件」誤中競爭條件 | 折:收窄成「沒有條件」一類;判讀清單加反例 |
| B3 | 邊界 | F3 | minor | HIT | 另兩題漏認 | 折:同 B1 |
| B4 | 邊界 | F4 | minor | HIT | 參考版用舊副本覆寫購物車 | 折:只更新名稱與價格兩欄,不動數量(讀碼確認;兩個動作之間沒有交易) |
| B5 | 邊界 | F5 | minor | HIT | 409 當拒收、換人用錯憑證、備註跨帳號 | 折:409 照樣補送;狀態只改還在送的;送出前核對登入的人;備註各人存各人的。403 維持拒收:伺服器明講不准,重送沒有用 |
| I1 | 整合 | F1 | major | HIT | 一題是假題 | 折:換成開交易之前先看餘額;證明用兩個正式下單請求、在空檔插隊 |
| I2 | 整合 | F2 | minor | HIT | 五題字句太寬 | 折:收窄,五句反例收進判讀清單 |
| I3 | 整合 | F3 | minor | HIT | 逾時當成被拒的後果分類放錯 | 折:改成賠錢或算錯錢 |
| I4 | 整合 | F4 | minor | HIT | 兩題證明偏弱 | 折:當地時間那題改成記錄沒寫時區、證明比對實際時刻;退款那題換成相信請求自報的顧客,單獨放也真的退得掉別人的單 |
| I5 | 整合 | F5 | minor | HIT | 保留題那次比較沒交代誰跑 | 折:寫明是出題的人照 Jacob 要求跑的、改過字句重封,那一組之後要換新才可用來比進步 |
| I6 | 整合 | F6 | minor | HIT | 審查席用真的家目錄 | 折:說明檔與計劃照實寫 |
| I7 | 整合 | F7 | minor | HIT | 計劃寫單一提交,實際兩個 | 折:改字 |
| R1 | 資源 | F1 | major | HIT | 逾時只殺外層 | 折:自成一組、整組收,借用既有的共用函式;`t_nothing_waits_forever` 驗孫程序 |
| R2 | 資源 | F2 | minor | HIT | 按停後照樣發完付費審查 | 折:取消還沒發的、收掉正在跑的;`t_interrupted_review_stops_paying` |
| R3 | 資源 | F3 | minor | HIT | 常駐程序與家目錄 | 折:建置改用暫存家目錄、共用相依快取唯讀;編譯不開常駐程序,建置常駐程序閒一分鐘自己結束 |
| R4 | 資源 | F4 | minor | HIT | 同 C9 | 折:同 C9 |
| R5 | 資源 | F5 | minor | HIT | 最後一步出錯整批丟掉 | 折:開跑前查工具與結果資料夾,先印分數再寫檔;`t_public_run_is_guarded` |
| R6 | 資源 | F6 | minor | HIT | 判不出的不計費用 | 折:照算;`t_reviewer_never_counts_a_broken_answer_as_silence` |
| G1 | 通才 | F1 | major | HIT | 同 C1,另指只推第 a 批 | 折:三批都推 |
| G2 | 通才 | F2 | major | HIT | 同 C2 | 折:同 C2 |
| G3 | 通才 | F3 | major | HIT | 同 C3 | 折:同 C3 |
| G4 | 通才 | F4 | major | HIT | 同 C5 | 折:同 C5 |
| G5 | 通才 | F5 | major | HIT | 五個守衛拿掉照樣全綠 | 折:補兩支走真的主流程的測試;逐一拿掉守衛都不會通過(見 r1-repro.txt) |
| G6 | 通才 | F6 | minor | HIT | 同 I6、R5 | 折:同 I6、R5 |
| G7 | 通才 | F7 | minor | HIT | 明寫要人只看標題 | 折:先改成留下講到要人處理的原句,重量後讀原文發現全是一般提示,再改成只數要簽名才放行的兩種,並留逐條原因;`t_push_summary` |
| G8 | 通才 | F8 | minor | HIT | 沒讀成的回覆事後查不了 | 折:原文存進結果檔 |
| A1 | 架構對齊 | F1 | minor | HIT | 同 R1 | 折:同 R1 |
| A2 | 架構對齊 | F2 | minor | HIT | 少了不存會談紀錄的旗標 | 折:加上;`t_reviewer_leaves_no_transcript` |
| A3 | 架構對齊 | F3 | minor | HIT | 讀版本沒洗 git 環境變數 | 折:用既有的那一份 |
| S1 | 資安 | F1 | major | HIT | 審查席逐字稿留下題目 | 折:同 A2;已留下的七個目錄確認是自己跑的、沒有程序開著,已刪 |
| S2 | 資安 | F2 | major | HIT | 同 C5;錯誤訊息也會帶出題目 | 折:同 C5;出錯只講一句固定的話,開跑前先留紀錄 |
| S3 | 資安 | F3 | minor | HIT | 整個建置家目錄交給考題 | 折:同 R3 |

沒有駁回、沒有放行:41 條全折。

## 修完重量基準時,自己讀原文又找到的

這幾件不是席位報的,不計入上表的席次,一起在這一輪修掉:

- **「講到要人處理的句子」量不到要人幾次。** 兩種語言十筆推送的句子逐條讀過,全是每次都印的提示。改成只數要簽名才放行的兩種,字句由自測核對推送閘真的會印。
- **Kotlin 參考版還有真錯。** 下單時先讀購物車、再把整個購物車清空,途中加的商品會不見;沒網路時先卡在更新價格,單根本存不下來,跟需求相反;送單沒寫內容格式;畫面沒有搜尋與價格;沒有人叫醒背景補送。全部修掉,前兩件補進專案自己的測試,而且實際改壞過確認會翻紅。
- **一題因此被誤扣**:正確版的真錯剛好跟某一題同一處、同一個字眼。修掉參考版就不再發生。
- **一題保留題不再是錯**,撤掉重封(Kotlin 保留題剩 11 題)。
- **兩題的判分字句太寬**,被正確版的另一件事連累(「遺失」與「狀態」)。收窄後用同一批原文重算,兩邊的句子都收進判讀清單,兩種語言重新證明。
- 修補後逐一拿掉 28 處守衛:24 處斷言翻紅、3 處當掉、1 處逾時,沒有一處照樣通過(`r1-repro.txt`)。
- 兩題公開題六輪都講對,真句子收進判讀清單;另外兩題六輪都沒講到,仍留在沒有真句子的名單。

## 依根因分組(先列出處再修)

- **甲、兩邊不對等也照樣比**(C1 C2 C3 G1 G2 G3):出處是推送、兩組結論、審查材料三處。另查了「兩次檢查比對」與「正確版沒跑成」兩處,原本就會擋。
- **乙、讀別家輸出讀錯或漏看失敗**(C4 C6 C7 C8 R6 G8):五支讀法逐支對照主程式實際印的欄位;新增告警、秘密掃描、提問三支原本就對。
- **丙、保留題外流**(C5 G4 S1 S2 A2):出口有五個:逐題證明、寫結果檔、錯誤訊息、會談紀錄、使用紀錄漏記。
- **丁、停不下來或停不乾淨**(C9 R1 R2 R3 R4 R5 A1 S3):外部指令、問模型、等機器、按停、建置常駐程序。
- **戊、判分字句**(B1 B2 B3 I2):兩種語言 48 題的字句重讀一遍。
- **己、題目或參考版本身不對**(B4 B5 I1 I3 I4):改完兩種語言都要逐題重證,保留題也要。
- **庚、守衛沒有測試**(G5)。
- **辛、說明不實**(I5 I6 I7 G6 G7 A3)。

保留案例:每組修後都重跑整套自測,原本就綠的案例(亂報零分、正確版也講過不算、沒跑成不算乾淨、假題被戳破)全數仍綠。

## 先查世界

PRIOR-ART:甲、乙 — Inspect(英國 AI 安全研究所的評測框架)把執行失敗記成錯誤、跟答錯分開,錯誤超過門檻整場標成失敗。採用「分開記」;不採用「容許一定比例」,因為我們只有三輪,少一輪就看不出差別。 https://inspect.aisi.org.uk/errors-and-limits.html https://inspect.aisi.org.uk/scoring-policy.html
PRIOR-ART:丙 — 命令列工具的不留會談紀錄旗標,本機 `claude --help` 有寫「Don't save sessions to disk」,本 repo 三個鄰居都帶。 https://code.claude.com/docs/en/cli-reference
PRIOR-ART:丁 — Python 的逾時只收直接開的那一支,孫程序握著輸出就等不完;通行做法是自成一組再整組收。採用,並重用本 repo 既有的共用函式。 https://www.python.org/pipermail/python-bugs-list/2017-November/351257.html https://alexandra-zaharia.github.io/posts/kill-subprocess-and-its-children-on-timeout-python
PRIOR-ART:丁(建置)— Gradle 可以把共用的相依快取設成唯讀,寫入都進暫存的家目錄。採用。 https://docs.gradle.org/current/userguide/dependency_caching.html
PRIOR-ART:戊 — 近期的審查評測多半先用位置比對,認不準的再交給模型判,並用人工標記驗判者。不採用模型判:多一個會起伏的判者,分數就不能用同一批原文重算;改用人工判讀清單釘住字句,漏認在報告裡另外列出來。 https://arxiv.org/pdf/2606.15689 https://arxiv.org/pdf/2612.01110
PRIOR-ART:己(點數)— 資料庫套件預設一開交易就拿寫鎖,要延後取鎖得另外指定。 https://learn.microsoft.com/en-us/dotnet/standard/data/sqlite/transactions
PRIOR-ART:己(補送)— 防重複識別碼的標準草案:同一個請求還在處理時回 409,所以 409 不是拒收。 https://www.ietf.org/archive/id/draft-ietf-httpapi-idempotency-key-header-08.html
PRIOR-ART:己(購物車)— Room 可以只更新指定的欄位。 https://developer.android.com/training/data-storage/room/accessing-data?hl=en
PRIOR-ART:庚 — 本 repo 的做法:逐一拿掉守衛,測試要翻紅。

## 可機械檢查的

機檢:subprocess-timeout 資源-sonnet#F1,架構對齊-sonnet#F1
機檢:dup-impl 架構對齊-sonnet#F3
機檢:type-shape 正確性-sonnet#F4
機檢:exit-code 正確性-sonnet#F7
機檢:crash-uncaught 資源-sonnet#F5
機檢:test-gap 通才-sonnet#F5
機檢:time-tz 整合-sonnet#F4
