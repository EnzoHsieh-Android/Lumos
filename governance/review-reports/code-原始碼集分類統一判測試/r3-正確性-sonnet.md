severity: major

## 發現

### z1 每支檔有家的測試判定用了「以 Test 結尾也算」的寬名字規則,產品風味 abTest 的正式碼會免家
severity: major
blocking: 是
引句:「_srcset_name_kind(parts[i]) in _SRCSET_TEST_KINDS」
位置:`scripts/lumos` 的 `_nodehome_in_stack_test_dir`(patch 第 365 行)。file: `scripts/lumos:60766`(`_nodehome_is_test`)、file: `scripts/lumos:61068`(`_nodehome_required` 用它剔除測試檔)。

失敗場景:
- 輸入:模組 `app` 有 `app/src/main/kotlin/a/A.kt`,另有產品風味 abTest 的正式碼 `app/src/abTest/kotlin/a/Pay.kt`。
- 路徑:`_nodehome_layout` 把 `app/src` 的 `.kt` 記成「有正式碼」。`_nodehome_in_stack_test_dir` 走到 `parts[i]=="abTest"`,`_srcset_name_kind` 回「本機測試」。`_nodehome_is_test` 回 True,`_nodehome_required` 就不要求 Pay.kt 有家。
- 後果:每支檔有家是提交前會擋的閘(鐵則 5),這支正式碼卻悄悄逃過。
- 超出已知代價:變更主題寫的已知代價只到「出題類少提問、風險型樣與分級照掃」。免家是放掉擋人的判定。`_scan_test_path` 自己的準則寫著「認錯會放掉擋人的判定的,只問 `_srcset_sure_test`」。實機驗收預設排除照這條改成只認有保證的前綴,每支檔有家卻用整條名字規則,兩邊自相矛盾。
- 測試缺口:`t_srcset_callers` 的每支檔有家各列、`t_srcset_only_widens` 都沒有 abTest 這一列。把 `_srcset_name_kind` 換成 `_srcset_sure_test` 的語意,或維持現狀,測試都照綠,所以抓不到這個行為。

重現(三版各自的結果):

| 版本 | 命令 | 結果 |
|---|---|---|
| 修後(頭 fd39e07f9) | 載入 `scripts/lumos`,跑 `_nodehome_is_test("app/src/abTest/kotlin/a/Pay.kt", _nodehome_layout(["app/src/main/kotlin/a/A.kt","app/src/abTest/kotlin/a/Pay.kt"]))` | `True`(不帶版面為 `False`) |
| 修前(b970ff0ba) | 同上 | `True` |
| 基底(19c545887) | 同上 | `False` |

歸因:有證據的原有漏查。修補範圍(`r3-repair-code.patch`)沒碰 `_nodehome_in_stack_test_dir`,修前提交已經是 True,基底才是 False。這個洞來自本次整份改動,不是這輪修補造成的。

## 已驗主張

三問的回答:
- ①原問題的修復效果:修補只動 `_srcset_hit`、`_srcset_sure_test` 的文字與測試共用函式,函式本體行為沒變。我另對 `_srcset_name_kind`、`_srcset_hit`、`_scan_test_path`、`_srcset_sure_test`、`_e2e_default_excluded` 帶入 17 個邊界輸入,無例外、結果合理。輸入包括空字串、`src`、`src/test`、`src/src/test/java/X.kt`、`Test`、`test1`、`testing`、`latestTest`、`SRC`、`testMain`、`src/main/test/...`。
- ②相鄰路徑:`-k t_srcset_`(135 案例)與 `-k t_android_layout_corpus`(3 案例)修後頭提交全過。這只能證明現有測試通過,不能證明上述缺口不存在。
- ③新發現(z1):三版各自的結果見上表。

其餘核對過的主張:
- 實機驗收預設排除只認有保證的前綴,並保留舊的任一位置 `src/test`、`src/androidTest` 比對。正常路徑不退化,`app/src/abTest/...` 仍在範圍內(`t_srcset_callers` 有釘)。
  引句:「or _srcset_sure_test(p))」
- 提問類呼叫點改問 `_scan_test_path`。逐行掃風險型樣、`_stack_changed_ok`、`_arch_code_file`、`_arch_alignment_hints` 維持字面樣式。`t_srcset_callers` 的 commonTest、testDebug、abTest 風險型樣命中且 tier 為 high,正式碼對照組 commonMain 相反,所以不是空過。
  引句:「return not _scan_test_path(rel) and _stack_changed_ok(rel, skip)」
- `_srcset_is_test_code` 要求語言資料夾與 `.kt`/`.java` 副檔名。`app/src/androidTest/kotlin/a/helper.py`、`src/loadTest/Runner.java` 在兩版都不算測試碼,`t_srcset_kind` 有釘。
  引句:「return kind in _SRCSET_TEST_KINDS and rel.endswith((".kt", ".java")) and parts[i + 1] in _SRCSET_LANG_DIRS」
- `_nodehome_layout` 拿掉 `break` 後,版面鍵一定以 `src` 結尾,所以 `_nodehome_in_stack_test_dir` 省掉 `parts[i-1]=="src"` 檢查是安全的。
  引句:「if parts[k] == "src" and _srcset_name_kind(parts[k + 1]) == _SRCSET_MAIN:」
- 測試輔助函式 `_srcset_pair_results` 暫時改 `spec["min_lines"]`、`_KT_DT_ROWS`、`_KT_DT_ERR`,都在 `finally` 還原。

## 圖譜鏡頭

派工時沒附固定席節點,範圍計算逾時,所以沒有逐條節點可答。依程式面看:這份 diff 沒改動既有 `_PITFALL_DIFF_TEST_PAT` 的樣式本身,也沒動 `_testmap_is_test`、`_stack_changed_ok`。z1 牽涉的「每支檔有家」守檔筆記(Systems/gradle模組認法)若宣稱「正式碼一律要有家」,會被 z1 的行為破壞,但我沒有該節點內容可核對。

## 角色卡

派工時沒附角色卡,略過。

相關檔案:
- `/Users/enzo/harness/lumos-toolchain-srcset/scripts/lumos`
- `/Users/enzo/harness/lumos-toolchain-srcset/scripts/test_lumos.py`

我的臨時目錄 `/tmp/lumos-seat-work/code-原始碼集分類統一判測試/正確性-sonnet` 還在,內有實驗腳本與三版 lumos 複本,依規定未刪。
