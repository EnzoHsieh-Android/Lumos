severity: minor

**1. 分層與依賴方向:對齊。**
- `_test_name_in_rev` 是從 `_test_exists_before` 抽出來的共用小工具,放在原函式正下方。`_test_exists_before` 變成薄包裝(`scripts/lumos:16001`,patch 275 行)。git 查詢的寫法沒變,仍是 `subprocess.run(["git","-C",...])` 加 `errors="replace"`,跟檔裡其他 git 呼叫一樣。
- `_design_loop_cmd` 由 `_nogo_light_cmd`(`scripts/lumos:16503`)呼叫,spec-gate 風險高的那行也呼叫它。兩處共用同一套引號與 `--spec` 組法,沒有重寫字串。
- `_bound_cs_name` 由 `_bound_cs_judge`(`scripts/lumos:80290`)和 `_bt_cs_ran_count`(`scripts/lumos:80718`)共用。比對沿用 `_choice_cs_bound_hit`,被跳過的判法沿用 `NotExecuted` 這個字面(`scripts/lumos:29804`、`29965`),沒有另立判斷。
- `_kill_merge_ready` 判「算不算 C#」呼叫既有的 `_bound_is_cs`(`scripts/lumos:80269`),沒有比對字面。
- `tails.cs_ran` 掛在 `_BtTails` 上,取法是 `getattr(tails, "cs_ran", None)`,跟 `noresult` 的旁路寫法一致(`scripts/lumos:80737`)。
- 沒有跨層直呼。

**2. 命名與錯誤處理:對齊。**
- 新常數和函式都是底線開頭加小寫(`_SG_NO_COUNT_WHY`、`_LENS_SLOT_TOPICS`、`_PROJECT_BODY_SKELETON`),跟 `_ISSUE_BODY_SKELETON`(`scripts/lumos:37352`)同形。
- `_REQUIREMENT_LABEL` 擴充後仍是同一張表,`.get(原值, 原值)` 的後備沒動。
- `_kill_merge_off` 新增的 `note` 只接在 stderr 那行後面,`mg.plats` 的原因字串不動。印法與 `_kill_esc` 的既有做法一致。
- 測試的 `m._BOUND_CS_PROFILES = ...` 用 try/finally 還原,跟同檔其他測試對 `m._run_bound_tests` 的改法一致。
- 掃描器的 `FileNotFoundError` 分支寫在通用 `OSError` 之前,沿用同一個 `entry.update(status='unavailable', reason=...)` 形狀。純文字輸出多印 reason,沿用既有的 `item.get(...)` 寫法。

**3. 第二種做法:有一處。** 掃描器的 `.NET` 建置產物判斷,`scripts/lumos` 裡已有同功能的實作。
- 既有的是 `_DOTNET_PROJ_EXTS`(`scripts/lumos:39720`)加 `_dotnet_output_dir`(`scripts/lumos:39722`)。它的規則是名字是 obj 或 bin,且同層檔名(轉小寫後)以專案檔副檔名結尾。`_stack_ext_counts` 在 `scripts/lumos:39749` 用它。
- diff 在 `scripts/test_quality_scan.py` 又寫了一份:`DOTNET_OUTPUT_DIRS`、`DOTNET_PROJECT_EXTS`,以及 `any(n.endswith(...) for n in names)`。
- 這份重寫有行為差異:它區分大小寫,既有那份不區分,所以 `Foo.CSPROJ` 在兩邊判法不同。
- 我判 minor 而不是 major。掃描器是獨立打包、有 digest 校驗、零依賴的檔,不能 import `scripts/lumos`,所以結構上只能複製。副檔名元組還有第三份(`_DEP_MANIFEST_SUFFIXES`,`scripts/lumos:48081`),屬於既有的重複,不是這份 diff 引入的。
- ⚠ 交編排者:複製本身可以接受。需要裁的只有大小寫差異,要不要補 `.lower()` 讓兩邊一致。

**1. 掃描器重寫了一份 .NET 輸出目錄判斷,且大小寫處理跟既有那份不同**
severity: minor
blocking: no
佐證行:既有做法 `scripts/lumos:39727`(`_dotnet_output_dir`);新寫的 `scripts/test_quality_scan.py:220`
引句:「dotnet = any(n.endswith(DOTNET_PROJECT_EXTS) for n in names)」

不對齊共 1 條,其中 major 0 條
