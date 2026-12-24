# r1 收貨紀錄

preflight-4: ran

## 首輪前掃(sonnet 一席,送審前)與「沒講定的決定」17 筆

全部在凍結前修進計劃真檔,語意類逐條對照:

| 前掃指出 | 修改前 | 修改後 |
|---|---|---|
| 推送前掛鉤只轉印含特定字樣的行,第二行會被吃掉 | 第一行才有「提醒:」 | 兩行都以「提醒:」開頭 |
| `_scan_test_path` 認不得 C# 的測試專案 | 只用那一支 | 另加 Test、Tests 結尾的判法 |
| `changed_lines` 沒有從收集函式傳出來 | 「沿用已收好的資料」 | 在那支函式裡算完、放新鍵 |
| C# 文件測試釘了「沒有任何機檢」與條數 | 沒提 | 範圍 3 寫明一起改 |
| 加決策列要一起改的東西沒寫 | 沒提 | 範圍 2 列出樣本、統計、叫不出清單、測試 |
| 混合登記、壞區塊、候選怎麼算 | 沒寫 | 寫明三種說法與登記判定 |
| 回頭條件量不到 | 「連續兩個月沒人登記」 | 改成到期那天在同一批專案重量 |
| XML、Java 問不到 | 沒寫 | 寫進〈不做〉 |
| 門檻沒數字、JSON 形狀沒定、多組怎麼列 | 沒寫 | 補量測數字、形狀、全部列出 |

## 席報告收貨

四席報告從逐字稿原樣存;引句全數錨定,引用位置都存在(邊界席舉例的 `docs/specs/x.md` 是假設路徑)。

## 機械重現(編排者自己跑)

| 編號 | 誰報的 | 現象 | 重現 | 結果 |
|---|---|---|---|---|
| c1 | 正確性 F1 | C# 的登入、改密碼與合併屬性列靜默 | 舊樣式對十種寫法比對,PasswordSignInAsync 等不中;補完十種全中 | HIT |
| c2 b1 | 正確性 F2、邊界 F1 | 只有候選也算有登記 | 讀 `_secev_active_sec`:只收 active 且含 security | HIT |
| c3 | 正確性 F3 | 解密金鑰那條排除放過真漏洞 | .NET 8.3.1 實跑:RequireSignedTokens=false 加 TokenDecryptionKey,沒簽章沒加密的權杖通過;true 時擋 | HIT |
| c4 i1 b3 i3 | 正確性 F4、整合 F1 F3、邊界 F3 | 觸發字叫不出典型壞寫法 | 規則包自檢:ARCH-91 片段叫不出 D-61 | HIT |
| c5 | 正確性 F5 | 證據樣式分不出開與關 | clearFlags 那行含 FLAG_SECURE | HIT |
| c6 | 正確性 F6 | 寫法清單有開放列 | 開檔確認 | HIT |
| c7 | 正確性 F7 | 分支刪登記時說沒登記 | 終點 git grep 為空就會說 | HIT |
| c8 | 正確性 F8 | 決策列不能直接還原 | 型錄寫明列編號只准往後加 | HIT |
| c9 i4 | 正確性 F9、整合 F4 | 「沒登記就一字不變」多處變假話 | 全文搜到計劃 S1、手冊 06、節點、三處註解 | HIT |
| b2 i2 | 邊界 F2、整合 F2 | 只刪掉防護問不到 | `_kt_sit_hits` 只走增行 | HIT |
| b4 | 邊界 F4 | 換行寫法對不上 | 第一條樣式要落在證據那一行 | HIT |
| b5 | 邊界 F5 | 合併屬性、razor 漏 | 同 c1 | HIT |
| b6 | 邊界 F6 | 長行平方時間 | 三萬字的行跑兩分鐘沒完 | HIT |
| b7 b8 b9 | 邊界 F7 F8 F9 | 推標籤、沒筆記庫、擋下時的說法 | 開檔確認掛鉤與先例 Issue | HIT |
| i5 i6 | 整合 F5 F6 | 測試釘死多個數;段身分會變 | 開檔確認 | HIT |
| a1 | 架構對齊 F1 | C# 測試檔已有現成判法 | `_cs_choice_test_name` 存在 | HIT |
| a2 | 架構對齊 F2 | 付款與通知另立詞表 | 既有詞表三次門檻 49 篇、自訂 47 篇 | HIT |
| a3 a4 | 架構對齊 F3 F4 | 登記判定與落點 | 開檔確認 | HIT |

根因分組:寫法樣式太窄或沒寫死(c1 c4 c5 c6 b3 b4 b5 b6 i1 i3)、沒判卻說成有(c2 b1 c7)、排除條件放過真漏洞(c3)、涵蓋講得比實際大(b2 i2)、另寫一套(a1 a2 a3)、舊說法與配套沒列(c8 c9 i4 i5 i6 b7 b8 b9 a4)。

機檢:dup-impl 架構對齊-sonnet#F1,架構對齊-sonnet#F2
機檢:perf 邊界-sonnet#F6

## 先查世界

- 寫法樣式 PRIOR-ART: SonarSource RSPEC-6293 與 OWASP MASTG-DEMO-0090、0091 都以「authenticate 少了加密物件」當判準(https://rules.sonarsource.com/java/tag/android/RSPEC-6293 、https://mas.owasp.org/MASTG/demos/android/MASVS-AUTH/MASTG-DEMO-0090/MASTG-DEMO-0090/ )。採用:觸發點放在 authenticate 呼叫,不放在型別名。CodeQL 看成功回呼有沒有用到加密物件(https://codeql.github.com/codeql-query-help/java/java-android-insecure-local-authentication ),要資料流,這裡做不到。
- 沒判卻說成有 PRIOR-ART: GitHub 規則集把「必要的掃描工具沒設定好」當成單獨一種狀態,不當成通過(https://docs.github.com/en/enterprise-server@3.17/code-security/concepts/code-scanning/about-code-scanning-alerts )。採用:沒登記、登記了沒生效、檔沒蓋到分開講;不採用它的擋下,派工寫明先只提示。
- 排除條件 PRIOR-ART: RFC 8725 要求確認收到的是簽過的權杖、不要把加密當成簽章(https://datatracker.ietf.org/doc/html/rfc8725 )。搜 RequireSignedTokens 加 TokenDecryptionKey 沒找到官方說明,以實跑為準。採用:拿掉那條排除。
- 涵蓋講太大、另寫一套、配套沒列:專案內部事,沒有外部做法可查;做法是搜全部使用處。
