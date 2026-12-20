# code-測試訊號三條補強 r1 收貨紀錄

- 分級:standard(pitfalls --diff 判定,有程式檔改動、沒命中風險型樣)。
- 凍結材料:`r1-snapshot.patch`(2432 行,sha256 626141f9a0dc1973749decc07dae4baa2b8f71ec7a746ecfca55ef06bdc8b6d6),排除卷證資料夾與兩本自動帳本。超過 1800 行,拆成兩包各派一席:`r1-pack-code.patch`(scripts/,1130 行)給正確性席、`r1-pack-docs.patch`(skills/ 與 docs/lumos-toolchain-knowledge/,1249 行)給文件席;架構對齊席看整份(帳上會標範圍過大)。
- 三席:正確性-sonnet(檔級 major)、文件-sonnet(檔級 minor)、架構對齊-sonnet(檔級 major)。外家席沒派(預設不派);收斂結論是「單家族視角下」。
- 收貨:三席全交回後才一次寫進卷證;報告從子代理原始輸出存(完成通知會轉義角括號)。正確性席跑過一次 `report-normalize --write`(只把總結行的等級拆成獨立一行)。文件席原報告兩行格式不合(總結句提到 major 字樣、`max severity:` 行),退回該席只改那兩行、重交整份,存的是重交版。
- 機械查:三份 quote-check 全錨(正確性 4 句對程式包、文件 6 句對文件包、架構 6 句對整份);refcheck 三份全對得上(2/5/13)。
- 證據包 0 筆;派工鏡頭的固定席在時間預算內沒算出來(席位回報沒附節點),由編排者對照改到的四篇系統筆記。

## 先查世界

- PRIOR-ART:G1 條件區塊判法(c1–c3):測試壞味道型錄把 Conditional Test Logic 定義成「測試裡有條路徑碰不到斷言」,Dart 型錄以 if/else、switch、迴圈結構為訊號,slobac 以圈複雜度 > 1 判「有一條路徑沒碰到斷言」。我們的規則比它們窄(只在「斷言全在條件裡」時列),判法照「每個斷言起點都落在某個條件區塊」——c1 要的「區塊先合併再查」就是區間合併的標準做法,保留;c2 的成對判定改成看右大括號之後緊接的那一個呼叫,不看清單相鄰。來源:https://test-smell-catalog.readthedocs.io/en/latest/Test%20semantic-logic/Other%20test%20logic%20related/Conditional%20Test%20Logic.html 、https://test-smell-catalog-for-dart.readthedocs.io/en/latest/conditional-test-logic/ 、https://texarkanine.github.io/slobac/taxonomy/conditional-logic/ 。採用:定義與方向一致;不採:整支有分支就列(誤報太多,計劃〈不選〉已寫)。
- PRIOR-ART:G2 C# 起跑閘(d2):微軟非同步協調原語文件說同步原語(Barrier、CountdownEvent)會佔住呼叫執行緒,非同步要用 TaskCompletionSource 當一次性閘;要「全部到齊才放行」得另數到達數(Stephen Toub 的 AsyncBarrier 用 TaskCompletionSource 加參與者計數)。來源:https://learn.microsoft.com/en-us/dotnet/standard/asynchronous-programming-patterns/async-coordination-primitives 、https://devblogs.microsoft.com/dotnet/building-async-coordination-primitives-part-4-asyncbarrier/ 。採用:範本說法改成「只保證放行前沒人進受測程式、不保證全部到齊,交錯靠暫停點」,並寫明要全到齊時的做法;不改程式(席位與編排者都實測過紅綠不受影響)。
- G3–G5(範本形狀、測試切段、文件數字):照專案既有做法,不另查外部。

## 處置

| id | 席 | 原報 | 去向 | 做了什麼 |
|---|---|---|---|---|
| c1 | 正確性 | major(#1、#5) | 折 | 判法本來就先合併(重現:原版 y19、y20 都列),缺的是測試。補 y19(if 包 if,內層後還有斷言)、y20(?.let 包 ?.let);把合併那句改成 `if False:` 後兩條都紅 |
| c2 | 正確性 | minor | 折 | 成對判定改成照 onSuccess/onFailure 右大括號之後緊接的 `.onFailure {`/`.onSuccess {` 找搭檔(新常數 `_TG_COND_PAIR`),不看清單相鄰;補 n7b(區塊裡夾 `?.also`)先紅後綠 |
| c3 | 正確性 | minor | 折 | 補 y21(兩個不同 Result 各一句)、y22(同名連兩個)、y24(成對但 onFailure 沒斷言);緊接、比名字、看兩邊有斷言三道各自改壞都紅 |
| c4 | 正確性 | minor | 折 | `_TG_COND_CB` 的 ifPresent 認小括號與尾隨大括號;補 y23 先紅後綠;「抓不到」清單與標準同步改成「小括號或尾隨大括號都認」並加「ifPresentOrElse 不判」 |
| d1 | 文件 | minor | 折 | C# 範本 T5 與 reference.md 兩處引用改成〈測試:並行請求每筆回應都要歸類〉;文件接線測試加這兩處的檢查,先紅後綠 |
| d2 | 文件 | minor | 折 | C# 範本使用前提與程式註解、reference.md 改說法(見〈先查世界〉G2);編排者在 net9.0 重現三次,放行時 20 個請求只有 0、0、1 個走到閘前,範本寫實測數字 |
| d3 | 文件 | minor | 折 | 計劃預期值表 S11 列改成範本實際那一句 |
| d4 | 文件 | minor | 折 | 計劃〈用詞〉C02 補範本實跑三次的區間 969–1642 |
| d5 | 文件 | minor | 折 | 標準的 Kotest 範例改成 `assertEquals(model(ops), system(ops))`,並寫明哪些名字要換、性質要有獨立判準;照抄後在 Kotest 6.3.0 與 5.9.1 重跑,正常綠、不產沖正紅(寫進 Kotlin 驗證紀錄) |
| d6 | 文件 | minor | 折 | `lumos set` 把 csharp規則包 的負責範圍補上 T5 |
| a1 | 架構對齊 | major | 折 | 文件接線測試取 Kotlin 範本 T4 小節改走既有的 `_kt_template_sections`(圍欄裡的標題不算);加「只在 T4 圍欄裡出現」要報的改壞案例。標準與參考文件的條目沒有標題,照舊用段落切法 |
| a2 | 架構對齊 | major | 折 | Kotlin 範本拿掉〈測試:並行請求只看最終狀態(反例)〉與它的三列矩陣,改在〈測試:並行請求每筆回應都要歸類〉說明裡講只斷言庫存會漏什麼、指到驗證紀錄的實跑;計劃第 7 項同步 |
| a3 | 架構對齊 | minor | 放行 | 理由:條件斷言的中綴起點要求前面是空白或點、後面是空白或括號,既有 `_TG_INFIX_RE` 會把條件括號裡的 `shouldSkip` 也算成起點(落在區塊外而漏報);失敗字樣也刻意比 `_TG_FAIL_CALL` 寬(error、TODO、throw)。兩條語意不同,共用反而要加參數;不修 |
| a4 | 架構對齊 | minor | 放行 | 理由:元組裡的 `kt` 是「這支檔是 Kotlin」的語言旗標,沿用要改 `_tg_fn_findings` 的簽名與所有呼叫端;超長行旗標跟 `f["annot"]` 一樣是讀單支函式時用的資料,放函式 dict 影響面最小;不修 |
| a5 | 架構對齊 | minor | 折 | `_tg_fn_findings` 的說明補條件斷言的身分(函式鍵 + \x00conditional、行號是測試開頭) |
| a6 | 架構對齊 | minor | 折 | Kotlin 範本歸類小節開頭寫明這組在型錄沒有對應列,所以三節被測程式不帶列編號 |

## 重現表

| id | 重現 |
|---|---|
| c1 | HIT(以改壞重現:把合併那句改成 `if False:`,y19、y20 紅;原版判對) |
| c2 | HIT(n7b 修前列出) |
| c3 | HIT(緊接、比名字兩道改壞,修前測試全綠) |
| c4 | HIT(y23 修前不列) |
| d1 | HIT(grep 只剩兩處舊名;文件測試修前紅) |
| d2 | HIT(net9.0 三次 0、0、1/20) |
| d3–d6、a1–a6 | HIT(開檔對照) |

## 迴歸與修補後的改壞

- 修補後逐道改壞(條件斷言判讀):不合併、成對不比名字、成對不要求緊接、ifPresent 只認小括號、成對不看兩邊有斷言,五道各自讓 `-k t_tq_guard_conditional_assert` 紅(第五道原本沒紅,補 y24 後紅)。
- 子集:`-k t_tq_` 633、`-k t_test_signal` 31、`-k t_kotlin_` 926、`-k t_csharp_t4` 39、`-k t_csharp_t5` 14、`-k t_kt_catalog` 320,全綠。
