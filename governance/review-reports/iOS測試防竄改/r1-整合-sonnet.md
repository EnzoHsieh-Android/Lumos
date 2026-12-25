severity: major

## F1 加 `__Snapshots__` 資料夾名會把 Jest、syrupy 的文字快照一起收進來擋推送
severity: major
blocking: 是(照字面做會讓非 iOS 專案的推送行為改變)
引句:「要加這兩個名字、連文字快照一起收」

- **現況**:`_TG_IMG_DIR` 帶 `re.I`(file: `scripts/lumos:73309`)。現在 `_tg_kind` 對 `web/__snapshots__/App.test.tsx.snap`、`tests/__snapshots__/test_x.ambr` 都回 `None`,我實跑過。
- **壞在哪**:
  - 照計劃把 `__Snapshots__` 加進既有的資料夾名單,大小寫不分,就會吃到小寫的 `__snapshots__`。我用加了兩個名字的同一條正規式驗過,兩個路徑都命中。
  - 「連文字快照一起收」又拿掉了副檔名限制。結果是任何 Node、React、Vue 專案跑一次 `jest -u`,或 Python 專案更新 syrupy 快照,推送時都會多出 `tq/snapshot-changed`,並被新增告警閘擋下。
- **沒人守**:範圍節只講 Swift;S14 只守 Kotlin 與 C#;S7 的測試沒有「小寫 `__snapshots__/*.snap` 不列」這種反例,錯的實作照樣全綠。
- **建議**:
  - 兩個名字另開一條分大小寫的比對,不併進 `_TG_IMG_DIR`。
  - 文字快照限定收的條件,例如同一層或上層是含 `.swift` 測試的目錄,或排除 `.snap`、`.ambr`。
  - S7 補反例:`web/__snapshots__/a.test.js.snap` 改了,候選 0 筆。
  - `ReferenceImages_64` 這種帶尾碼的寫法也要在文字裡講明。

## F2 測試計劃檔候選的指紋沒定義,照「每個目標一條」做,放行一次等於永久放行該目標
severity: major
blocking: 是(會漏掉之後新增的略過)
引句:「每個目標一條 `tq/skip-added`。整份檔被刪也列一條。」

- **現況**:指紋是 `規則、檔案、ident、第幾個` 四項的雜湊(file: `scripts/lumos:74073` 起的 `_tg_cand`),放行檔只認這個指紋。
- **情境**:
  1. 第一次推送,`Shop.xctestplan` 的 `ShopTests` 新增略過 `CartTests/testPay()`,人附理由放行。
  2. 幾週後又新增略過 `PaymentTests/testCharge()`。
  3. 一個目標一條時,自然的 `ident` 就是目標名。兩次指紋相同,第二次被舊放行吃掉,推送直接過。
- **對照**:現有的截圖基準候選,指紋綁了檔案的物件編號(`_tg_image_cands`),資料列候選綁了不見的那幾列,都不會這樣。
- **沒人守**:S11 與 S12 都沒測「放行後再加一支略過」。
- **建議**:
  - 計劃寫明 `ident` 要含目標名,加上這次新增或少掉的項目(排序後)與種類(略過、停用、拿掉目標、只跑清單)。
  - S11 補一組:放行後再加一支略過,仍要列。

## F3 代碼審檢查的放行小結還寫死「Kotlin/Java 與 C#」,計劃沒列
severity: minor
blocking: 否(只是輸出措辭,不影響擋放)
引句:「誠實層的結尾改成「作弊比對只看」

- **位置**:`_cl_say_lint_ok` 印「作弊比對看過 Kotlin/Java 與有測試屬性的 C# 測試檔的改動(從 … 起算)」(file: `scripts/lumos:115874`)。這是另一句,不在誠實層。
- **壞在哪**:只改 Swift 測試的推送,`code-loop check` 放行時仍說只看了 Kotlin/Java 與 C#,跟同一次誠實層的說法對不上。沒有任何測試比對這句。
- **同一類**:誠實層的錯誤行「C# 測試檔判讀沒做完(…),.cs 全部照列」(file: `scripts/lumos:114450`)也寫死 C#。兩種語言走同一張表後,Swift 判讀失敗會印出講 C# 的訊息。
- **建議**:兩句一起列進〈訊息與文件〉,語言字樣由那張小表產生。

## F4 測試計劃檔「新增」與「改名成別的副檔名」兩種情況沒寫怎麼比
severity: minor
blocking: 否(邊角情況,補一句就清楚)
引句:「`.xctestplan` 兩版都當 JSON 讀,照測試目標的名字比」

- **新增**:新增一份 `.xctestplan` 時沒有舊版。現有迴圈對缺的那一版給空字串(file: `scripts/lumos:74162` 起的 `_tg_analyze`)。照字面「兩版都當 JSON 讀」,空字串不是 JSON 物件,每份新測試計劃檔都會被列 `tq/unparsable`。S11 沒有新增檔的案例。
- **改名**:`Shop.xctestplan` 改成 `Shop.xctestplan.bak`,`_tg_kinds` 仍照舊路徑歸成測試計劃檔,兩版內容一樣,0 筆,實際上等於整份被刪。C# 有 `_tg_cs_side` 處理這件事,這裡沒寫要比照。
- **建議**:寫明「缺的一版當沒有目標」和「路徑不是 `.xctestplan` 的那一版當不存在」,S11 各補一組。

## 其他查過的
- **呼叫端**:
  - `_tg_analyze` 的兩個呼叫端(`cmd_test_guard`、`_lint_new_guard`)走同一條路,`.swift` 在新增告警閘、代碼審檢查、CI 上結果一致。
  - 回合結束檢查的工作樹模式本來就不跑作弊比對,所有語言相同。
  - 紅燈版只收 `_TG_SRC_EXTS`,不受影響。
- **提醒通道與放行**:`.swift` 加進 `_TG_HINT_EXTS` 就接齊;跳過與門檻候選不帶語言這個假設屬實(`_tg_hit_cands`)。
- **固定席節點**:
  - `Issues/停用的Swift測試會被當成跑過`:不受影響,合約閘另開計劃。它的回頭條件寫「第 3 層計劃動工時一起處理」,實作時宜在那篇註明已拆成第二塊。
  - `Systems/test-guard`:分岔點起算、出錯擋下、關閘留帳、C# 另用讀取額度、提醒通道都不破壞。指紋那條在 F2 的新候選上需要補定義。
  - `Systems/test-quality-cli`:抓不到清單逐字同步有列;新增「Swift:」開頭要改的斷言也有列。
  - `Systems/pitfalls-lint-adapter`:兩種指紋算法與 off 行為不變。F1 會讓這道閘多擋非 iOS 專案。

臨時目錄 `/tmp/lumos-seat-work/iOS測試防竄改/整合-sonnet` 已刪除。被審材料在 `/Users/enzo/harness/lumos-ios-testguard/governance/review-reports/iOS測試防竄改/r1-snapshot.md`。

最嚴重等級 major;blocking 2 條(F1、F2)。
