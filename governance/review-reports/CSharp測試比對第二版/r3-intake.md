preflight-4: ran(首輪前掃在 r1 做過;本輪是上限輪,只審 r2 修正差異 r3-delta.patch,全貌對照 r3-snapshot.md)

# r3 收貨紀錄(2026-12-21,4 席,上限輪)

發現編號:架構對齊 A1–A4、整合 I1–I6、邊界 B1–B8、正確性 C1–C8,照各席報告的條目順序(id 在帳上加前綴 r3,例 r3A1)。機械三道:report-normalize(邊界席搬了 8 處等級行的縮排)、quote-check(四席全錨;整合席第一版引句沒用「」包,請它只補引號、其他一字不改後重交)、refcheck(全 ok)。seat-check 四席都標「沒提到 r2-intake.md」,只觀測;四席報告末尾都有逐組驗收,實際有對照第二輪處置。席位沒動 repo(收貨時 git status 只有凍結快照寫的那筆帳)。

## 重現表

| id | 指令 | 輸出 | 判定 |
|---|---|---|---|
| r3I1、r3B1、r3C1 | `re.search(_cs_test_attr_pattern(), n + "]")` 與 `re.match(…)`,n 取 `SlowTest`、`IntegrationTest`、`MyTestCase`、`Fact`、`Xunit.Fact`、`a.b.c.d.e.f.g.h.i.Fact` | search 全 True;match 只有 `Fact`、`Xunit.Fact`、`Skip.Fact`、`TestCase` 類為 True,`SlowTest` 等與 9 段命名空間為 False | HIT |
| r3B2、r3C2 | 讀 r3-snapshot.md〈用詞〉測試方法的接續規則:失敗時「從那個屬性區段之後繼續找」,成功時才「已收進的不再當起點」 | 失敗路徑每個區段各當一次起點,各收一遍整串;邊界席簡化模擬 n=2000/4000/8000 耗時 0.24/0.96/3.86 秒 | 重現(推演+席位模擬) |
| r3B8 | 讀 `scripts/lumos` 的 `_tg_kind` image 分支:要求 `_rg_is_test_path(p) or _TG_IMG_DIR.search(p)`;計劃原文 `.verified.` 只看檔名 | `app/src/main/resources/seed/user.verified.json` 現況 `_tg_kind` 回 None;照計劃會成 image | HIT |
| r3I2、r3C3 | `scripts/lumos` 的 `_tg_line_of` 是 `f["decl"] + bisect(nls, pos)`;`_TG_EXPECTED_ANN` 用在三處(有沒有斷言、斷言列表、新加 expected=) | 計劃寫 `mbody` 只含本體卻沒定義 `raw`、`decl`;三處用法沒進語言表 | HIT |
| r3B3 | 讀〈用詞〉主詞的可收字元:沒有 `>` 與引號 | `"x".Should()` 主詞為空、`GetService<IFoo>()` 主詞停在 `>` | 重現(推演) |

其餘 minor 為文件位置、範圍起點、截止時間、欄位格式類,讀程式碼對照成立,不另列指令。

## 依根因分組與處置(25 條折入、1 條放行、0 不採信)

- **組一 屬性名比對沒錨在開頭(r3I1、r3B1、r3C1):** 改 `re.match`;預期值表補 `[IntegrationTest]`、`[SlowTest]` 不算。
- **組二 掃描器失敗路徑平方級(r3B2、r3C2):** 對不上時從整串相鄰屬性區段的最後一個之後繼續;S20 條款與預期值表補「2 萬個 `[TestCase]` 後接欄位」。
- **組三 主詞往回收(r3B3):** 認 `>` 配回 `<`、字串與字元常值整段收;預期值表補 `"x".Should()` 一列。
- **組四 `.verified.` 不限路徑(r3B8):** 限測試路徑(既有判法或某層目錄以 `Tests`、`Test` 結尾);預期值表補 Kotlin 資源檔不算;天花板加第 12 條。
- **組五 欄位對齊與共用函式裡寫死 Kotlin 的幾處(r3I2、r3C3、r3I3、r3A2、r3C4、r3C6、r3A1):** `mbody` 與 `raw` 同起點等長、`decl` 是方法名那一行、本體另記 `body_s`;`sig`、`isig` 照 Kotlin 語意;`annot` 一個屬性項一行;`_TG_EXPECTED_ANN`、保留字串版判讀文字、早退條件進語言表;語言表只收同簽名的格,拆呼叫不進表;語言鍵用 `_CHOICE_LANGS` 的 `kotlin`、`csharp`,`.cs` 由 `_choice_lang_exts` 取。
- **組六 類別層變動(r3C5、r3B4):** 只有 `ifs`、`cls` 變時 `tq/not-run` 只報新成立的;跳過類走整檔次數比對不受限。
- **組七 誠實層(r3I5、r3C7、r3B6、r3I6、r3B5、r3C8、r3A4):** 主讀取濾掉 `cs` 列;C# 讀取先排像測試的;`_tg_cs_compared` 起點先經 `_tg_start`、共用 `memo["prep"]`、逐檔看截止時間、失敗原因寫進 memo 並在清單尾講明。
- **組八 `#if` 條件文字(r3B7):** 去頭尾空白含 CR、檔首 BOM 先去。
- **組九 文件位置(r3I4):** 「任何 Kotlin/Java 專案都會跑」那句在測試品質標準〈升級說明〉,補進第 7 項;06 那格改時保留測試要求的子字串。
- **放行 r3A3(⚠ C# 切方法成為第三套):** 判不準交編排者;不在這次改細節出處檢查,沿用代裁 5 與 REVISIT 2027-06-30,丟引數缺陷實作時另開 Issue;記進代簽代裁第 8 條。

另:編排者 2026-12-21 來信裁定 `tq/presence-only` 改成只報不擋、走 Kotlin/Java 那份的同一條提醒通道,不是席位發現,同次折入(代簽代裁第 9 條)。

## 先查世界

- PRIOR-ART: Python `re` 文件「match 錨在開頭、search 掃全字串」——要判「整個名字是測試屬性名」而樣式尾端是前瞻時用 match。採用。來源 https://docs.python.org/2.3/lib/matching-searching.html 、https://discuss.python.org/t/rationale-for-re-search-re-match-and-re-fullmatch/33839
- PRIOR-ART: PMD CPD 的 C# 支援只用詞法器(`CsTokenizer` 繼承 `AntlrTokenizer`),不建語法樹;PMD 7 是共用核心加每語言一支 `CpdLexer`。對照我們的掃描器(只切詞配括號)與語言表(共用規則引擎、每語言插判讀函式)。來源 https://javadoc.io/static/net.sourceforge.pmd/pmd-cs/7.0.0-rc2/net/sourceforge/pmd/cpd/CsTokenizer.html 、https://docs.pmd-code.org/apidocs/pmd-core/7.17.0/net/sourceforge/pmd/cpd/CpdLexer.html
- 方向:對 — 掃描器(組二)與引擎掛語言(組五)在 r2、r3 連兩輪有 major;同類工具對 C# 也是「只做詞法、不做完整語法分析」,也是「共用核心、每語言插一支」,這兩輪的洞都是字面定義沒寫齊(失敗路徑、欄位對齊),不是方向錯。來源同上兩個 PMD 網址。
- PRIOR-ART: Verify 預設把 `.verified.` 檔放在測試原始檔旁邊,命名 `{類別}.{方法}.verified.{副檔名}`;可設定集中到專用資料夾,沒有官方的「測試專案目錄」慣例。採用「路徑像測試」限制,集中到不像測試的資料夾那種進天花板。來源 https://github.com/VerifyTests/Verify 、https://blog.jetbrains.com/dotnet/2024/07/11/snapshot-testing-in-net-with-verify/
