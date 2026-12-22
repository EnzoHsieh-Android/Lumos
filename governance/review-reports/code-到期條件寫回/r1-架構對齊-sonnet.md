severity: minor

整體結論:分層和主要寫法都跟既有做法一樣,沒有發明新記法。不對齊的是四處收尾沒跟齊,都屬 minor。

**三問**

1. **分層:對齊。**
   - 現況回寫在 Systems,新工作清單和優先序放 Projects,重現與試跑放 Verification,新問題放 Issues。
   - 兩篇新 Verification 的開頭欄位跟鄰居一樣。
   - file: `docs/lumos-toolchain-knowledge/Verification/2026-11-02_Android測試防竄改檢查實跑.md:1` 有同一組 `valid_under`、`revalidate_when`、`plan_refs`。
   - 工作清單計劃有先例:`docs/lumos-toolchain-knowledge/Projects/逾期回頭條件立案清單2026-10_計劃.md`。
2. **寫法:大致對齊,有下列四條。**
   - `[closed:日期 理由]`、延期改日期後在行尾附原因,都是既有寫法。
   - 三篇新 Issue 的 PITFALL 必有欄位齊全,新增的 WHY、RULE 類欄位沒缺。
   - `d1` 只有 `context` 和 `why_chosen`,跟鄰居決策一樣。
   - 改動的筆記逐篇跑 `lumos lint`,沒有 error。
3. **第二種做法:沒有。** 「優先序調整」另立一節是沿用同篇 2026-11-26 的做法。

**不對齊**

1. Gradle 那篇問題單結案後,同篇與相鄰計劃的舊句沒跟著改。

severity: minor

blocking: 否

引句:「2026-12-22 三條都做完:第一條重現 8 次、每次都沒重編;第三條的 Android library 與 app 模組都沒有同樣的誤判。結案。」

file: `docs/lumos-toolchain-knowledge/Issues/選擇點在Gradle檔案監看開著時把該殺的壞法判成存活.md` 的〈什麼條件算修好〉仍有兩處寫「回頭條件見摘要的 REVISIT」,但摘要那行 REVISIT 這次刪掉了。

file: `docs/lumos-toolchain-knowledge/Projects/殺傷力驗證Gradle沿用舊編譯_計劃.md:114` 仍掛著開放的 REVISIT,要求補的正是這次宣告做完的第三條。

file: `docs/lumos-toolchain-knowledge/Projects/殺傷力驗證Gradle沿用舊編譯_計劃.md:21` 仍寫「根因沒查明」,同篇第 33、60 行寫 Issue 保持 open。同一批其他到期條目都是在原行加 `[closed:]`。

2. 改了回頭條件的日期,指向舊日期的句子沒跟著改。

severity: minor

blocking: 否

引句:「REVISIT:2027-01-15 看開擋步開擋了沒(另:」

file: `docs/lumos-toolchain-knowledge/Projects/舊行尾追加不算新寫_計劃.md:102` 仍指向「REVISIT:2026-12-15」。`lumos doctor` 的 S21 在基準版是全綠,在這版會列出這一處。

file: `docs/lumos-toolchain-knowledge/Projects/規格閘紅燈測試快照_計劃.md:141` 也仍引用 `REVISIT:2026-12-15`,那條在 test-guard 已改成 2027-02-28。這處包在反引號裡,S21 抓不到。

3. 新開的後續清單計劃沒有〈依據來源〉節。

severity: minor

blocking: 否

引句:「這篇是工作清單,還不是可以動手的設計:每一段開工前各自補範圍、驗收條款與依據來源,再過規格閘。」

file: `CLAUDE.md` 的〈設計與排查〉要求新計劃寫〈依據來源〉表,並寫明規格閘與推送前會擋。`lumos doctor` 的 S22 在基準版全綠,在這版點名 `Projects/到期回頭條件清理後續_計劃`。

⚠ 清單型計劃是否該豁免我判不準。舊的立案清單也沒有這一節,但我沒確認它是否早於生效日。這條會不會真的擋推送,我沒實跑,推之前建議先確認。

4. Android Lint 的實測併在主題是「選擇點」的驗證紀錄裡,指過去用的是純文字篇名,不是雙中括號連結。

severity: minor

blocking: 否

引句:「REVISIT:2027-01-31 把 B 段(androidx 隨附的檢查)接進新增告警閘實跑一次,過了才併進寫法檢查標準;實測在」

file: `docs/lumos-toolchain-knowledge/Verification/選擇點在收款金額段的真專案試跑.md` 的 `plan_refs` 只連第四批計劃,沒連 `Android協程與API協同機械審_調研`。從那篇調研順著連結找不到這份實測。其他引用驗證紀錄的地方(例如 Gradle 那篇)都用 `[[Verification/…]]`。

**備註(不計入條數)**

- ⚠ `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:83` 有一條 RULE 的 `[until:2026-12-15]` 同一天到期,`Systems/筆記內容審` 也有一條 `[until:2026-12-04]`。兩條都不是 REVISIT 行,也不是這次引入的,但 `lumos lint` 會提醒。
- ⚠ 第四批計劃的兩條 REVISIT 還寫「先照 2026-12-15 上線估」。這次把它排到五段之後,這個估計已不成立。
- 驗證是在 `/tmp` 的臨時 clone 裡跑 `lint` 和 `doctor`,跑完已刪掉自己那一層,對照 repo 沒動。

不對齊共 4 條,其中 major 0 條
