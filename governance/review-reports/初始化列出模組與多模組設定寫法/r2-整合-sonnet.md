severity: minor

我 diff 了兩份快照,再逐一對照 `scripts/lumos`、`scripts/test_lumos.py`、手冊、圖譜筆記和相關計劃。

沒找到會讓照字面實作做錯、或漏掉合約的洞。以下幾項我實際看過,沒問題:

- **設定檔讀取端:** 底線開頭的 `_module_cmds_骨架` 不會弄壞任何讀取端。
  - `load_platforms`、`_apply_test_overrides`、`_platform_decl_cfg`、`_lint_stack_advice`、`_config_left_blank`、`_init_choice_preview` 都只取自己認得的鍵,不認得的略過。
  - 單平台改成多平台寫法的骨架,這幾處也都認 `platforms`。
- **鉤子與安裝腳本:** `scripts/hooks/claude/*.py` 和 `merge-claude-settings.py` 只讀 `ci` 區塊和 `.lumos/config.json` 是否存在,不受新鍵或新寫法影響。
- **健檢段號與位置:**
  - `S23` 沒被占用。
  - 插在 S22 之後、S8 之前,不在 `t_doctor_soft_sections_truncate_by_default` 切的 `[S]` 到 `[E1]` 窗口裡。
  - 測試索引裡沒有把健檢段號寫死、或按段數比對輸出全文的測試。
- **既有測試:** 會餵 `_init_config_skeleton` 的既有測試(`t_init_android_run_cmd`、`t_init_writes_config_skeleton`、`t_init_csharp_ambiguous_solution` 等)用的夾具都只有一個模組資料夾或沒有 Gradle 設定檔,計劃寫的「逐字相同」成立。
- **同步清單:** 各處現況都接得上。
  - `07-安裝維運.md` 的整專案命令確實只有 C# 寫法。
  - `lint-project.json` 的 `kt` 鍵過得了 `_lintproject_validate` 的格式檢查。
  - `lint-declaration-health` 那條 WHY 的原文與計劃引用一致。
  - 總路線根因七、第六批和子資料夾計劃「init 與選指令留給第六批」的說法,跟這份沒有衝突。
- **官方行為宣稱:** detekt 的 `ReportMergeTask`、Android Lint 的 `checkDependencies`、`testFixtures` 原始碼集這幾條,我沒有把握說錯,所以不報。
- **〈回退〉與〈實務隱患〉:** 跟〈做法〉對得上。

只有下面一條值得提。

### g1 單平台改成多平台寫法後,有幾處直接讀設定檔的程式看不到平台
severity: minor
blocking: 否
引句:「單平台寫法沒有地方寫平台根,所以骨架改用多平台寫法:`default_platform` 是那一個平台、`platforms` 只有它一段」
問題:Gradle 專案在子資料夾的單語言專案,骨架會從單平台寫法變成多平台寫法。`scripts/lumos` 裡有幾處不走 `load_platforms`、直接呼叫 `load_test_profile(root)` 或 `load_test_profile(root, cfg=...)`。這個函式只讀最上層的 `test_profile`,多平台設定下一律回 C# 預設(副檔名 `.cs`)。這幾處對新骨架出來的 Kotlin 專案會安靜失準:
- 修正關卡 `_fix_changed_tests`:判斷這輪有沒有改到測試檔,看不到 `.kt` 測試檔,少接「只改測試」那句提示。
- 設計審鏡頭備援(約 87112 行):用基準版設定找受影響測試,找成 C# 的。
這是多平台寫法本來就有的限制,不是這份計劃造成的。但這份計劃讓更多單語言專案進到這個寫法,而〈回退〉和〈實務隱患〉都沒提。
證據:我在臨時目錄放了一份 `{"default_platform":"kotlin","platforms":{"kotlin":{"profile":"kotlin-junit","root":"android",...}}}`,用 `python3.14` 載入 `scripts/lumos`:`load_test_profile(root).get("exts")` 回 `['.cs']`,`load_platforms(root)["platforms"]["kotlin"]["profile"]["exts"]` 回 `['.kt']`。`grep -n "load_test_profile(" scripts/lumos` 出現這兩處直接呼叫(`_fix_changed_tests` 與鏡頭備援那段);其餘呼叫端(`discover_test_methods`、`_detect_test_dir` 等)都由平台資料傳入 profile。
建議:〈實務隱患〉加一句「單平台改多平台後,`_fix_changed_tests` 與鏡頭備援仍讀最上層 `test_profile`」,附一條回頭條件。或實作時順手讓這兩處在有 `platforms` 時改走預設平台的 profile。

共 1 條,blocking 0 條。

臨時目錄 `/tmp/lumos-seat-work/初始化列出模組與多模組設定寫法/r2-整合` 已刪除。
