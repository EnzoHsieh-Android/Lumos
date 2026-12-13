severity: minor

整體:範圍 3 的同步清單大致做得到,既有釘字樣的測試不會因為這份設計翻紅。已逐項查證:
- `t_cs_skill_points_to_catalog` 只要求 SKILL.md 開頭有「審查」與「不接閘」,補一句不會動到。
- `t_cs_situations_content_only` 只釘〈情境決策表〉的列內容(觸發字「(無)」、證據樣式「主:(無);例外:(無)」),不釘開頭說明文字。
- 〈審查鏡頭〉那一節的雜湊釘值(`_CSB_LENS_PIN`)在開頭指路句之外,不受影響。
- `[被取代:[[…]]]` 的寫法與 repo 既有先例相同(`Systems/hook信任邊界` 等),`lumos lint` 對這份計劃回報 0 問題。
- noclause 的理由文字不含方括號,符合 `_NOCLAUSE_TAG_RE`。
- `[when-status:…=done][by:…]` 的 REVISIT 有同形先例。
- 棧別提問表態閘 RULE 的 `[retire:人裁]` 搭 `[until:]`,符合 CLAUDE.md。
- 每輪修補差異派工的 `about_code` 已含 SKILL.md、06 號指令檔與 reference.md。
- 各棧題數:kt 實際 11、cs 實際 6,計劃寫的「cs 改 10、kt 訂正 11」成立。

## 逐節

- 摘要、為什麼、用詞、四題原文、範圍 1、範圍 2、不做、實務隱患、驗收條款、預期值表、回退、要人裁、審計修正紀錄、舊否決比對:已讀,無整合與同步面的 finding。
- 範圍 3、依據來源、REVISIT:見下列 finding。

## Findings

### F1 範圍 3 同步清單漏掉 `Systems/補新語言SOP` 的各棧題數行

spec 段落:範圍 3 的同步清單,以及 REVISIT 第二條的 grep 清單。

`Systems/補新語言SOP.md` 第 86 行寫著「題數參考：kt=7、cs=5、…」。它跟〈效能檢核目錄〉那串題數是同一類(不含外部回應碼題),加四題後 cs 會變成 9,kt 本來就已落後。清單沒列這個節點,REVISIT 要 grep 的 `cs=6` 也抓不到這行,因為它寫的是 `cs=5`。

這行自己註明「現行數字以 `_STACK_QUESTION_SPECS` 為準」,所以危害有限,但「文件句子都同步了」這個說法會漏掉它。

引句:「〈①動手改代碼前〉那一列的全表題數整串照 `_STACK_QUESTION_SPECS` 實際題數重寫(cs 改 10,kt 現有 11 也一起訂正)」

查證:`docs/lumos-toolchain-knowledge/Systems/補新語言SOP.md:86`;`docs/lumos-toolchain-knowledge/Systems/效能檢核目錄.md:216`。

severity: minor
blocking: 否 該行自帶「以程式為準」,只是文件漂移。

### F2 既有「不出題、不擋」句子與新四題矛盾,spec 只說「補一句」

spec 段落:範圍 3 的型錄與 SKILL.md 那一條。

spec 要求在 `checks-catalog.md`〈情境決策表〉開頭說明、`skills/csharp-idioms/SKILL.md` 開頭指路句、`Systems/csharp規則包` 型錄說明各補一句。現有文字寫得更絕對,補一句會跟原句並存而互相打架:
- `checks-catalog.md:5` 與 `:11` 寫「這張表不出題、不擋推送」「`scripts/lumos` 的情境題閘只讀 Kotlin 型錄」。
- `skills/csharp-idioms/SKILL.md:8` 寫「推送前不出題、不擋」。
- `Systems/csharp規則包.md:166` 寫「給審查參考、不接閘的〈情境決策表〉」。

D-3、D-11、D-14 在推送前會被問(四題擋表態),所以「推送前不出題、不擋」對這三列已不成立。spec 沒要求把這些原句限縮為「表本身」,也沒要求改成「除 D-3/D-11/D-14 另由檢核題問」。

REVISIT 的 grep 目標「不接閘」雖然會命中這些行,但在這幾個檔裡命中很多無關行(資安規則的「不接閘」等),不易判斷哪些要改。
- 釘字樣測試只要求「審查」與「不接閘」同時存在,所以保留原句測試不會紅。
- 風險在讀的人看到矛盾的兩句。

引句:「表本身仍不接閘、不出題、觸發字仍是無;D-3、D-11、D-14 的情境另由這四題在推送前問」

查證:`skills/csharp-idioms/SKILL.md:8`;`skills/csharp-idioms/checks-catalog.md:5`、`:11`;`scripts/test_lumos.py:179660`。

severity: minor
blocking: 否 只是文件矛盾,不影響行為或測試,實作時可順手限縮原句。

### F3 依據來源的三個網址對不上宣稱或已失效

spec 段落:〈依據來源〉第 4、5、7 列。

- 第 7 列的 `https://masstransit-project.com/usage/exceptions` 實測回 404。跟隨轉址會到 `masstransit.massient.com/usage/exceptions`。宣稱「訊息重試會重跑處理器」的內容在 `https://masstransit.io/documentation/concepts/exceptions`(200,有 Message Retry 節)。出處欄應改用能開的網址。
- 第 4 列的 `https://masstransit-project.com/usage/sagas/guidance` 會被轉到 `masstransit.massient.com/concepts/saga-state-machines#saga-persistence`。頁面內容支持「同一實例同時收到多個事件是併發問題」(內文有 coming roughly at the same time、concurrency),但「最常見」是否原文、「guidance」這個頁名,都不是這個網址現在的內容。網址也不穩。
- 第 5 列的 EF Core InMemory 網址 `https://learn.microsoft.com/ef/core/providers/in-memory/` 目前只是一個標題為「Testing with in-memory (not recommended)」的短頁。我在頁面抓不到「不執行唯一索引與交易」的字樣,這句宣稱我沒能用該網址證實。
- `https://dzone.com/articles/idempotency-under-concurrency` 對自動抓取回 403,我無法核對。同列另一個網址(milanjovanovic.tech)回 200。

其餘網址(microservices.io、learn.microsoft.com 的 Service Bus、補償交易、HTTP 韌性、連線韌性、pollydocs、particular outbox 與 saga concurrency、kubernetes、nuget)皆回 200。

引句:「https://masstransit-project.com/usage/exceptions」

查證:上述網址實測的 HTTP 狀態與轉址結果。

severity: minor
blocking: 否 只影響依據欄的可追溯性。

### F4 REVISIT 的 grep 目標太粗,抓不到全部同步點

spec 段落:REVISIT 第二條。

這條只 grep 三個字串:「path:line 或 test:」「不接閘」「cs=6」。
- 範圍 3 還要改的句子不一定含這幾個字串。例如 `scripts/lumos:97212` 的規則行寫「satisfied 附 evidence(path:line 或 test:<名>)」,中間少了「 或 」前後的空白格式,字面不同。
- 同一行在 `scripts/lumos:86377` 寫成「path:line 或 test:」,結尾少「<名>」。
- 〈效能檢核目錄〉第 218 行寫「證據 path:line/test:名…」,又是另一種形狀。

REVISIT 同時寫的「同類漏第二次就另開機械守衛」是合理的後備。

查證:`scripts/lumos:86377`、`:97212`;`docs/lumos-toolchain-knowledge/Systems/效能檢核目錄.md:218`。

引句:「照範圍 3 清單 grep「path:line 或 test:」「不接閘」「cs=6」確認文件句子都同步了」

severity: minor
blocking: 否 REVISIT 是事後提醒,grep 詞可在實作時補齊。

## 實務隱患(整合與知識同步面)

- 測試翻紅風險:無。上面三支釘字樣的測試只讀型錄列內容與 SKILL.md 開頭的關鍵詞,spec 的補句方式不觸及。
- 把既有決策標被取代的寫法:符合 repo 規矩。被取代的指向是計劃節點,doctor 的 S17 只看一跳、節點存在即過。
- 新 WHY 與舊行共用 `[test:t_cs_situations_content_only]`:無風險。
- REVISIT 與 noclause 寫法:合規,`lumos lint` 0 問題。
- 其餘風險類(資安、資料遷移、不可逆操作):這個鏡頭下無,spec 只改題目表與表態形狀驗證。

blocking 共 0 條。

最高等級:minor
