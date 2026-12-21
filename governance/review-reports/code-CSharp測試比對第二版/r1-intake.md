# code-CSharp測試比對第二版 r1 收貨紀錄

- 迴圈:code-CSharp測試比對第二版,tier standard,第 1 輪。
- 席位(4 席,全部收齊才落地):正確性-sonnet(甲包)、邊界-sonnet(乙包)、整合-sonnet(丙包)、架構對齊-sonnet(甲+乙包)。
- 凍結快照:r1-snapshot.patch,sha256 5d1879f82f755ef86cf2f2c898545486cb1ab11be62688661543a7a31e2c8cc4;base_commit beb37b7763c358d7b1c83cd1d4b873ad091986b5。
- 機械收貨:四份 quote-check 全數錨定、refcheck 全 ok、seat-check 只有 unreported 觀測(不擋)。審查席沒有動 repo(reflog 只有編排者自己的提交)。
- 邊界席自述用過一次 `pkill -f t3.py`,只殺了它自己臨時目錄裡的腳本;編排者核對當時沒有別的會談在跑同名腳本。之後派工詞照舊寫明不准用 pkill -f 這類按名字殺程序的指令。

## 發現編號

席報告各自從 F1 編號;帳上與本紀錄改用席別前綴,避免撞號:

| 帳上編號 | 席 | 原編號 | 一句 |
|---|---|---|---|
| C1 | 正確性-sonnet | F1 | 太大或讀不出的 .cs 被誠實層算成比過 |
| A1 | 架構對齊-sonnet | F1 | 字串外空白整理寫了三支 |
| A2 | 架構對齊-sonnet | F2 | `_tg_cs_split` 跟 `_rg_split_args` 同功能 |
| A3 | 架構對齊-sonnet | F3 | 語言表 pair_key 的 Kotlin 格填 None,引擎寫死 kotlin |
| A4 | 架構對齊-sonnet | F4 | `_unseen_files` 寫死 .cs、三個呼叫端各抄一份 |
| A5 | 架構對齊-sonnet | F5 | `_tg_cs_rows_cands` 複製候選組法 |
| A6 | 架構對齊-sonnet | F6 | `_tg_kind` 說明沒寫 "cs" |
| B1 | 邊界-sonnet | F1 | 抽象或 partial 類別沒有 [TestClass] 被誤列不會執行 |
| B2 | 邊界-sonnet | F2 | 預期字串只改空白抓不到 |
| B3 | 邊界-sonnet | F3 | 既有跳過或早退只改空白、理由、條件變數名就誤報 |
| B4 | 邊界-sonnet | F4 | 帶訊息的 Assert.True(true, "訊息") 逃過自比 |
| B5 | 邊界-sonnet | F5 | 本體裡把斷言包進 #if DEBUG 沒有候選 |
| B6 | 邊界-sonnet | F6 | 改壞 5 處測試照綠 |
| B7 | 邊界-sonnet | F7 | 空 catch 之後有斷言仍被列 catch-no-fail |
| B8 | 邊界-sonnet | F8 | `a<b` 被當泛型,預期值改動漏報 |
| I1 | 整合-sonnet | F1 | 改名成 .cs.disabled 沒有候選 |
| I2 | 整合-sonnet | F2 | 同 B1 |
| I3 | 整合-sonnet | F3 | S18 的 lint-new 與代碼審 guard 格沒有測試 |
| I4 | 整合-sonnet | F4 | S21 放行後不再擋沒有測試 |
| I5 | 整合-sonnet | F5 | S12 負向、NUnit 非 public、#if 只報新成立的沒有測試 |
| I6 | 整合-sonnet | F6 | DataRow 與各清單名單沒有案例 |
| I7 | 整合-sonnet | F7 | presence 判讀函式沒有直接測試 |
| I8 | 整合-sonnet | F8 | 效能測試下限太寬、兩種輸入沒跑 |
| I9 | 整合-sonnet | F9 | 舊計劃留著過期說法 |
| I10 | 整合-sonnet | F10 | 第一版 3/3 誤報證據沒帶進第二版 |

## 重現表

編排者在修補前的程式(beb37b77 那一版)上用自己的重現腳本跑,再在修補後跑一次。

| 編號 | 重現輸入 | 修補前 | 修補後 | 判定 |
|---|---|---|---|---|
| C1 | 新版超過行數上限的 src/Foo.cs(有 [Fact]),`_tg_cs_compared` | 算比過 | 不算比過 | HIT |
| B1 | MSTest `public abstract class BaseTests` 沒有 [TestClass]、改期望值 | 列 not-run+expected-changed | 只列 expected-changed | HIT |
| B2 | `Assert.Equal("Total: 5 items", …)` 改成 `"Total:5 items"` | 沒有候選 | expected-changed | HIT |
| B3 | 既有 `Assert.Inconclusive("x")` 加空白、`Skip.If` 只改理由 | 列 skip-added | 0 | HIT |
| B3(條件改名) | `if (!ready) return;` 改成 `if (true) return;` | 列 | 列(刻意保留) | HIT,見分組三 |
| B4 | 新測試 `Assert.True(true, "TODO")` | 沒有候選 | self-compare | HIT |
| B5 | 既有測試本體 `#if DEBUG` 包住斷言 | 沒有候選 | not-run | HIT |
| B6 | M5、M2、M6、M11、M1 五處改壞 | 測試照綠 | 補測試後各自紅(見改壞統計) | HIT |
| B7 | `try { v = Parse(); } catch (FormatException) { }` 之後 `Assert.Equal(0, v)` | 列 catch-no-fail | 照列(刻意保留) | HIT,見分組五 |
| B8 | `Assert.Equal(a<b ? 1 : 2, …)` 改 3 | 沒有候選 | 沒有候選(寫進限制) | HIT,見分組五 |
| I1 | git mv CalcTests.cs → CalcTests.cs.disabled | 沒有候選 | test-removed | HIT |
| I3–I8 | 測試缺口:拿掉或改壞對應程式,原測試照綠 | 照綠 | 補測試後各自紅 | HIT |
| A1–A6、I9、I10 | 讀程式與文件核對 | 屬實 | 已改 | HIT |

## 先查世界

- PRIOR-ART: 抽象基底類別不標 [TestClass](B1)——MSTest 官方分析器 MSTEST0030 寫明有測試方法的類別要標 [TestClass],但給子類別繼承的基底類別官方建議標 abstract,抽象類別不在這條規則內;採用:abstract 或 partial 的類別不報「類別沒有 [TestClass]」。https://learn.microsoft.com/dotnet/core/testing/mstest-analyzers/mstest0030
- PRIOR-ART: 斷言放字面布林值(B4)——xUnit 分析器 xUnit2020 與 Sonar RSPEC-2701 都把 `Assert.True(true)` 類寫法當問題,兩者都不分有沒有訊息引數;採用:第一個引數是常數、其餘只有字串時照判自比。https://xunit.net/xunit.analyzers/rules/xUnit2020 、https://rules.sonarsource.com/csharp/type/Code%20Smell/RSPEC-2701
- PRIOR-ART: 預期字串的空白(B2)——Kotlin 這邊的保留字串版判讀本來就把字串內容當期望值的一部分,字串裡的空白是內容;採用同一條,不另找外部依據。
- PRIOR-ART: 跳過身分(B3)——Kotlin 的跳過判讀身分取判讀文字(字串已抹掉)加去空白,理由字串與排版不影響;C# 照同一形狀。條件本身改了算新增跳過照 Kotlin(條件改成永遠成立就是新的跳過),刻意保留。
- PRIOR-ART: 改名成不會編譯的副檔名(I1)——Kotlin 那邊 `.kt.disabled` 不在 `_TG_SRC_EXTS`,改名後只剩舊路徑那一版、列成刪除;C# 照同一結果,用路徑副檔名判那一版算不算 C# 內容。
- PRIOR-ART: 本體 #if(B5)——跟計劃範圍 5 已有的「方法外 #if 只報新成立的」同一套判法,延伸到本體;依據同 S12 原有來源(.NET 條件編譯符號文件),不另立。https://learn.microsoft.com/dotnet/csharp/language-reference/preprocessor-directives
- PRIOR-ART: 空 catch 之後有斷言(B7)——Kotlin 的 catch-no-fail 甲定義(空 catch 就列)沒有看之後的斷言,兩語言一致優先;不改,寫進抓不到清單。
- PRIOR-ART: `a<b` 當泛型(B8)——不靠語法分析就分不出 `a<b` 是比較還是泛型(C# 語言規格〈語法歧義〉§6.2.5 靠結尾 `>` 之後的那個符號判,要先切出完整語彙;Roslyn 補括號功能也先看前一個語彙);這次只寫進限制。https://learn.microsoft.com/dotnet/csharp/language-reference/language-specification/lexical-structure
- 方向:這一輪沒有「同一組根因連兩輪」的情形(第 1 輪),不查方向。

## 分組

1. **誤報(B1、I2、B3)**:抽象與 partial 類別放行;跳過身分改用判讀文字去空白,早退 return 用不壓縮的保留字串版。
2. **漏報(B2、B4、B5、I1、C1)**:期望值正規化不再抹字串內空白;自比放寬到「其餘引數都是字串」;本體 #if 進不會執行判讀;路徑不是 .cs 結尾那一版當空內容;太大或讀不出的那一版不算比過。
3. **刻意保留(B3 條件改名)**:照 Kotlin「條件改了算新增」,補測試釘住「條件改了照列」。
4. **架構(A1–A6)**:A1 收成一支 `_tg_cs_squash` 加 `_tg_cs_string_mask`;A4 收成 `_unseen_guard_files` 一支、`_unseen_files` 不再寫死 .cs;A3、A5、A6 照席位建議改;A2 不併,理由寫進計劃(要偏移量、`<` 緊接識別字才算角括號,`_rg_split_args` 的兩種 angle 模式都不合)。
5. **寫進限制(B7、B8)**:`_TG_LIMITS` 與測試品質標準同步加句。
6. **測試缺口(B6、I3–I8)**:補 8 支測試,每組改壞驗證會紅(統計見下)。
7. **文件(I9、I10)**:舊計劃過期說法改掉;第一版 3/3 誤報證據寫成第二版的回頭條件。

## 改壞統計

(補測試後逐處改壞跑對應測試;數字照最後一次程式改動之後那次)

見本檔最後〈改壞結果〉。

## 改壞結果

在修補後的程式上逐處改壞、跑對應測試子集(`-k tq_guard_cs2_r1_*`),跑完逐次比對還原。數字是「通過/失敗」的檢查數,失敗大於 0 = 測試抓得到。

先整批換回修補前的程式:新測試 74 個檢查裡 16 個紅(C1、B1、B3、B2、B4、B5、I1 各組都有紅)。

| 改壞哪裡 | 結果 | 抓到 |
|---|---|---|
| lint-new 改回不扣比過的 C# 檔 | 2/1 | ✓ |
| 代碼審 guard 格改回不扣 | 2/1 | ✓ |
| M5 類別修飾字改了不觸發重判 | 7/1 | ✓ |
| M11 DiscoverInternals 的 internal 方法放行拿掉 | 7/1 | ✓ |
| M2 `return default;` 不算早退 | 7/1 | ✓ |
| M6 匿名委派 delegate 不算邊界 | 7/1 | ✓ |
| M1 配不平時不改用第一個分支 | 7/1 | ✓ |
| 資料列清單拿掉 DataRow | 23/1 | ✓ |
| 跳過屬性拿掉 Explicit | 第一次 24/0;補 `[Explicit]` 案例後 25/1 | ✓(補案例) |
| 跳過屬性拿掉 Platform、OSCondition、IgnoreIf(各一次) | 23/1 ×3 | ✓ |
| 跳過引數拿掉 SkipUnless、SkipWhen、IgnoreReason、Explicit(各一次) | 23/1 ×4 | ✓ |
| 跳過呼叫拿掉 SkipWhen、SkipUnless(各一次) | 23/1 ×2 | ✓ |
| 方向互換拿掉 Null、Empty、Same、Contains(各一次) | 23/1 ×4 | ✓ |
| 例外類拿掉 ThrowsExactly | 23/1 | ✓ |
| 強斷言鏈拿掉 Be | 第一次 24/0;補 `.Should().Be(5)` 案例後 25/1 | ✓(補案例) |
| 強斷言鏈拿掉 BeSameAs、Equal+IsEqualTo、IsEqualTo、ShouldBe(各一次) | 23/1、22/2、23/1、23/1 | ✓ |
| catch 框架型別三個條件各拿掉一個 | 23/1 ×3 | ✓ |
| 有值判讀函式開頭直接回真 | 3/4 | ✓ |
| 自比的 Assert.Fail 放行拿掉 | 25/1 | ✓ |
| 自比拿掉 Assert.That | 25/1 | ✓ |
| .cs 候選指紋每次亂數 | 第一次只改帶語言標記的候選 4/0(跳過候選建立時不帶語言,沒改到);改成按檔名 .cs 改壞後 3/1 | ✓ |

存活 0 處(兩處第一次存活都是案例沒寫到,補案例後抓到)。
