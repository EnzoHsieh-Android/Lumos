severity: minor

整體白話:這次新增的內容結構大致對齊鄰居(參考檔分檔、章節標題、測試輔助函式都沿用既有的)。我只找到三處小分岔,沒有「第二種做法」會讓兩處說法吵架的情形。

## 問 1:分層與放置

**大致對齊,有一處說法可能分岔。**
- 本體只留規則與指路,長做法放同資料夾參考檔。這跟 Kotlin 的分法一樣:`skills/kotlin-idioms/SKILL.md:8` 指到 `checks-catalog.md` 與 `test-templates.md`。C# 本體開頭的對應寫法在 `skills/csharp-idioms/SKILL.md:10`。
- 本體三節都留「什麼時候讀、硬規則」加同名節指路(`SKILL.md:222`、`229`、`236`),測試 S30 逐節釘住。
- 範本新增 T1、T2 的節標題格式 `## T<n> <名>`,跟 `skills/kotlin-idioms/test-templates.md:922` 的 `## T1 虛擬時間` 一致。
- 工具清單怎麼填的欄位規則寫在單一棧的參考檔,見下面 a3。

### a1 連結檢查沒掃新參考檔
severity: minor
blocking: 否
引句:「for fn in ("SKILL.md", "checks-catalog.md"):」
file: `scripts/test_lumos.py:170970`(`t_cs_choice_r1fix_skill_docs`)。新增的參考檔和範本檔在 `skills/csharp-idioms/security-scans.md:18`、`:184`、`:198`,`skills/csharp-idioms/test-templates.md:3`。

具體情形:
- 這條測試的說明寫「兩支說明檔的 [[連結]] 都指到存在的筆記」。現在 `skills/csharp-idioms/` 有四支 md,新參考檔 `security-scans.md` 帶三條筆記連結,卻沒進掃描清單。
- 修補輪新加的註解說「設定檔範例會出現同樣的雙中括號(TOML 的表格陣列標頭)」,而那個 `[[rules]]` 恰好只在 `security-scans.md:300`。
- 結果:剝圍欄的修補保護的是一個掃描從來看不到的檔。
- 那三條連結目前都指得到(我逐條確認過,只有圍欄裡的 `[[rules]]` 是假的)。
- 以後 Issue 或計劃筆記改名,這支檔的連結壞了,連結測試仍是綠的。

我沒有實際改壞去跑,所以「照綠」這點未能重現。

### a2 讀同資料夾兄弟檔有兩套寫法
severity: minor
blocking: 否
引句:「_CSSCAN_NAME = "security-scans.md"   # 設計審 r3(架構對齊 1):四段資安掃描的完整做法搬到這支參考檔,本體只留指路」
file: 同檔既有的做法是 `scripts/test_lumos.py:145017`(`_CSTPL_REL = Path("skills") / "csharp-idioms" / "test-templates.md"`)。它的使用處在 `:147482`、`:147587`,都是 `(_cspack_repo() / _CSTPL_REL).read_text(...)`。Kotlin 對應的是 `:131946`(`_KTTPL_REL`)。

具體情形:
- 範本檔用「完整相對路徑常數,外面自己 `read_text`」。
- 參考檔改成「只給檔名,走 `_csperf_skill_text(name)` 在技能檔旁邊找」。
- 同一支測試檔裡讀兄弟檔有兩種寫法,新增第三個兄弟檔時要選一種。
- 只是找路徑的方式不同,沒有行為差別。

## 問 2:命名與寫法

**對齊。**
- 測試名 `t_csharp_idioms_*`、輔助函式前綴 `_cssec*`/`_CSSECDOC_*`、檢查字串「S<n> …」都沿用既有慣例。
- 取一節用既有的 `_cssec_md_section`,抽圍欄用既有的 `_kt_fence_blocks`,沒有重寫。
- 修補輪把自寫成對正則換成 `scripts/lumos:5527` 的 `_strip_fences_text`,方向正確,這條已解。
- 型錄新列的欄位(壞寫法、機檢、接線、出處、實測備註)跟 `skills/csharp-idioms/checks-catalog.md` 既有列一致。
- `skills/lumos-design-loop/templates.md` 的資安席派工範本那一行,對 C# 寫的是章節名,不是 `R<n>` 編號。這是因為 C# 的 R1 到 R12 本來就不是資安條款,不算分岔。

## 問 3:第二種做法

**測試端沒有。** 沒有自寫讀檔、切節、抽圍欄的重複實作。文件端有一處看起來像第二個來源。

### a3 工具清單欄位寫在 C# 參考檔,手冊的列法不同
severity: minor
blocking: 否
引句:「共用手冊〈四〉列的欄位少了 `verify` 與 `decision_ref`」
file: `skills/csharp-idioms/security-scans.md:184`。共用手冊在 `skills/lumos-project-notes/commands/10-資安護欄.md:94`,那句只列「名稱、類別、釘死的版本、安裝來源、預算、准打目標」。`scripts/lumos:9247` 的 `_SECEV_TOOL_NEED` 才是必填八個鍵的實際來源。

具體情形:
- 工具清單怎麼填跟技術棧無關,所有棧共用,現在最完整的版本卻在 C# 專屬參考檔裡。
- 手冊那句缺了兩個必填鍵。
- 照手冊填的人會缺鍵,清單整份讀不進來。
- 這個落差已立成 Issue `[[Issues/資安護欄手冊的工具清單欄位漏列兩個必填鍵]]`,所以不是隱藏的分岔。
- 測試 S3 拿 `_SECEV_TOOL_NEED` 比對範例,能保證 C# 這份不跟工具漂移。
- 手冊那份沒人守。
- 因為已有 Issue 且有測試守住 C# 這邊,判 minor,沒有標 ⚠。

不對齊共 3 條,其中 major 0 條
