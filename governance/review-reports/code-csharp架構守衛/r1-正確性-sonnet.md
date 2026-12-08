severity: minor

我逐 hunk 讀完 C、T、S 三包，D 包只在核對時查。我在臨時目錄裡用 dotnet 實跑了產出的 C#，也做了改壞實驗。全程沒有改被審的工作樹，也沒有跑任何 git 寫入指令。臨時目錄已用規定的字面指令刪掉。

## c1 G05 看不到「抽象實體基底」持有別的聚合根

severity: minor
blocking: 否
引句:「            .Where(t => Anchors.IsA(Anchors.Entity, t) && !t.IsAbstract)」
file: `scripts/templates/csharp-arch-target.md`（G05 那塊，即 C 包第 1428 行）

- **失敗場景：** 領域層有 `public abstract class AbsHolder : Entity { private readonly Payment _p = null!; }`，再加一個 `public sealed class ConcreteHolder : AbsHolder { }`。G05 的主詞篩了 `!t.IsAbstract`，抽象基底整個被略過。具體子類用 `DeclaredOnly` 只看自己宣告的欄位，看不到繼承來的 `_p`。結果是違反「聚合之間只用識別碼參照」，G05 卻照綠。
- **重現：** 在夾具上產出 new-only、full、outbox 的測試專案後，加上面兩個類別，跑 `dotnet test tests/Shop.Architecture.Tests`，G05 不紅（只有 `ConcreteHolder` 公開建構子讓 G01 紅）。
  - 對照組：把同樣的欄位直接放進具體類別 `ConcreteHolder : Entity`，G05 就紅，所以是被 `!t.IsAbstract` 漏掉。
- **為何只標 minor：** 抽象實體基底持有別的聚合根算少見，所以我把這條降一級。

## c2 常規測試對 C# 規則的「正反」抓不住，只有 dotnet 實跑才抓得到

severity: minor
blocking: 否
引句:「            skip = "LegacyList.Files.Contains(ProjectFile(project))" in b」
file: `scripts/test_lumos.py`（T 包第 707 行）

- **失敗場景：** 常規測試用子字串比對確認「專案檔在舊檔清單上就跳過」。我在 `LEGACY_PROJECT` 的 new-only 塊裡加了一個 `!`，讓 P01–P03 變成「不在清單上才跳過」，剛好相反。子字串仍在，所以 `-k t_arch_template_c` 結果是 712 passed、0 failed。
  - 只有設了 `LUMOS_ARCH_DOTNET` 的實跑情境 `s40_listed_project_file` 和 `s40_unlisted_project_file` 會紅，CI 不跑它們。
- **同一類的另外兩個改壞（`-k t_arch_template_c` 也都照綠）：**
  - 拿掉 lite 的 N04 條件 `.And().AreNotRecord()`。
  - 拿掉 G05 的 `inner != x.Owner`。
- **為何只標 minor：** 計劃明說常規測試只守原文形狀，這一點我視為已知。我降到 minor 的理由是，P 組這一支的斷言字面上宣稱驗了「專案檔在清單上就跳過」，卻驗不到方向。要補的話，可把斷言改成連 `if (` 與 `{ return; }` 的整句一起比對。

## 已驗證沒問題的部分

- **參數與錯誤訊息：**
  - 離開碼都是 2，沒有噴 traceback。
  - 驗過的輸入有：`--root` 是保留字、結尾有點號、含換行、大小寫不符；`--scope` 一段、少一層、重複；csharp 給 `--interfaces`、`--usecase`；`--modules single`；`--node none/NONE`；缺 `--events`；`--legacy all --print legacy`；`--print bogus`；android 給 `--events`。
  - android 拿 C# 範圍的硬套防呆會擋，也會建議改用 csharp。
- **新舊互讀：**
  - 我沒有對 Android 另外做逐段 diff。
  - Android 輸出變動只有計劃已揭露的幾處：new-only 預覽的舊檔清單那一行多半句、`--node none` 擋下、錯誤訊息改查表。
- **產出的 C# 實跑：**
  - all/full/outbox（27 個）、new-only/full/outbox（28 個，含舊檔掃描探針）、泛型基底的聚合都編得過、全綠。
  - 泛型基底 `Entity<Guid>` 加違規樣本時，G01、G02 照樣會紅。
  - 編譯器產生的型別（lambda 閉包、`switch` 加大陣列的私有型別）不會讓 N03、N04 誤紅。
- **舊檔清單的型別名掃描**（NamesIn 正規式）：
  - 逐字識別字（`@class`）、記錄型別、巢狀泛型、檔案範圍命名空間、字串與註解裡的 `class` 字樣、原始字串，都正確。
  - 只確認到會多收偽名（`foreach (var record in …)` 產生 `in`、`where` 產生 `where`），不影響真型別，屬計劃已寫的「偏嚴」。
- **改壞實驗：**
  - 這些改壞都會讓常規測試紅：拿掉重複專案檔偵測、拿掉 U+2028/2029 跳脫、`root_max` 改 400。
  - 這兩項我讀了但沒另外改壞驗證：`-k arch_template_c` 全過（712 passed）、`_arch_tpl_root_error` 的行為。
- **文件：** 開關表、規則數 25/22/18/16、三題、步驟、`_VENDORED_TREE_FILES` 登記，都和產生器實際行為對得上。
- **資源：**
  - 產生器是線性掃描，沒有平方級的事。
  - 測試的夾具暫存目錄在 `finally` 裡清掉，前置失敗的情境另有測試守。
  - C# 走訪用迭代堆疊，不跟連結目錄。

未驗範圍：`LUMOS_ARCH_DOTNET=viol` 的 25 個故意違反樣本、非 ASCII 或 NFD 檔名的實跑、圖譜鏡頭裡列的固定席節點逐條。固定席節點只從 diff 判斷：我沒動 guard-kill、bound-tests、lifecycle 那幾條合約。
