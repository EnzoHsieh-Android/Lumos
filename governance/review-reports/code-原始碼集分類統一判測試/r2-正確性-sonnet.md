severity: clean

本席沒有 finding。以下是已驗的主張與未驗的範圍。

## 已驗主張(附證據)

指令都在 `/Users/enzo/harness/lumos-toolchain-srcset` 的 b970ff0b 上跑。修前版(7d982dd6)沒有逐項重跑,所以兩版對比欄只能填「未判定」。

1. **名字規則的邊界穩。** 我用 Python 直接載入 `scripts/lumos`,餵 27 條路徑給 `_srcset_kind`、`_srcset_sure_test`、`_srcset_is_test_code`、`_scan_test_path`、`_e2e_default_excluded`。
   - 空字串、`src`、`a/src`、`src/test`(後面沒有第二段)都回 None 或 False,沒丟例外。
   - `src/src/test/kotlin/X.kt` 判成本機測試。
   - `src/test1`、`src/testing`、`src/maintest`、`src/testkotlin` 都不認。
   - `src/latestTest/kotlin/X.kt` 與 `src/abTest/kotlin/X.kt` 認成測試碼,但 `_srcset_sure_test` 與 `_e2e_default_excluded` 回 False,和設計一致。
   - `src/test/kotlin/X.KT` 不算測試碼,和程式碼註解一致。
   - `src/test/java/sub/X.java` 與 `src/testA/kotlin/a.kt` 算測試碼。
   - 反斜線路徑不認,但 git 路徑只用 `/`,不影響。
   - 兩版對比:修前沒有這些函式,未判定。
2. **每支檔有家的旁證邏輯沒變。** 我用 `_nodehome_layout` 搭配 `_nodehome_in_stack_test_dir` 跑了 6 條路徑。
   - `app/src/testDebug/kotlin/T.kt`(同模組有 `src/main` 的 `.kt`)判成測試。
   - 同一個模組只有 `.java` 的測試路徑、`.kts`、`.groovy`、`.py` 都沒被誤放。
   - `_nodehome_stack_test_dirs()` 的「src/ 底下」那格是 `.java`、`.kt` 兩種副檔名,和新 docstring 一致。
3. **指令與結果。**
   - `t_srcset_kind`:31 passed。
   - `t_srcset_only`:13 passed。
   - `t_srcset_single`:10 passed。
   - 在複本上跑 `t_srcset_callers`:67 passed。
4. **測試看得到九處呼叫點。**
   - 我逐一檢視了 `t_srcset_callers` 的 pair 案例,它對正式碼與測試各放一支檔做對照。
   - 不可逆提示、角色鏡頭、增行門檻(`_added_by_stack`)、平台排除、決策列、影響查詢,各處把 `_scan_test_path` 退回字面樣式,應該都會讓對應檢查翻紅。這幾處我沒有逐處改壞實跑,只是從測試內容推斷。
   - `t_srcset_single_source` 用語法樹釘住「直接用字面樣式的只有 4 支函式」。我核對過 `scripts/lumos` 的 `_PITFALL_DIFF_TEST_PAT` 讀取位置,正好是 `_scan_test_path`、`_stack_changed_ok`、`_arch_code_file`、`_arch_alignment_hints`。
5. **修補(實機驗收預設排除收窄到 `_srcset_sure_test`)的效果。**
   - `_e2e_default_excluded` 對 `src/commonTest`、`src/abTest`、`src/androidUnitTest` 回 False,對 `src/testFixtures`、`src/androidTestDemo/res/...` 回 True。
   - 舊的「任一位置 `src/test`」比對仍在,例如 `app/src/main/.../src/test/X.kt` 回 True。
   - 測試 `S3 實機驗收…照舊在範圍` 把這個行為固定住了。
   - 修前版(`_srcset_kind in _SRCSET_TEST_KINDS`)會把 `abTest` 排除,這是從 repair patch 讀到的,沒有實跑。兩版對比:未判定。
6. **衍生資料(指紋)。**
   - `_e2e_fingerprint` 經 `_e2e_scope_hit` 用到 `_e2e_default_excluded`,所以範圍裡有 `src/testDebug`、`src/testFixtures`、`src/androidTestDemo` 的專案,升級後通過紀錄會對不上一次。
   - 計劃筆記 `Projects/原始碼集分類統一判測試_計劃.md` 第 286、301 行已明寫這件事,所以不算 finding。
   - 筆記說要補寫進 `Systems/android-e2e-acceptance`,那是筆記席的範圍,我沒查。
7. **效能。** `_srcset_hit` 與 `_nodehome_layout` 都是路徑段數的線性掃描;正規式是 fullmatch,沒有災難性回溯。路徑受 git 長度限制,`_nodehome_layout` 去掉 `break` 後的 `"/".join` 成本可忽略。

## 改壞實驗

在複本上,把 `_nodehome_layout` 裡「記錄 `src` 加正式碼名」之後補回 `break`(還原成只記第一個),`t_srcset_callers` 仍然 67 passed。

- 這個改壞只影響「`src/main` 底下又巢狀一層 `src/main`」這種版面。
- 我想不出實務上會出現的輸入,也沒有具體失敗場景,所以依抑噪紀律不列 finding。
- 這屬於「`break` 的移除沒有測試釘住」的 minor 覆蓋缺口。

## 圖譜鏡頭與角色卡

- 派工附的 LUMOS-LENS 寫「這次沒附固定席節點」。依指示照實說,不逐條答圖譜節點。
- 派工附的角色卡沒有實質內容(只有 `LUMOS-ROLE-CARDS: on`),所以沒有角色卡可走。

## 未驗範圍

- 筆記與文件部分(另一席審)。
- `t_android_layout_corpus` 與其他全套測試。我只跑了上面列的 `t_srcset_*` 子集,另外在複本上跑過 `t_srcset_callers`。
- 前述「逐處退回字面樣式」的改壞沒有實跑。
- 修前版(7d982dd6)沒有實跑,所有「兩版對比」欄是未判定。

我已經刪掉自己的暫存目錄 `/tmp/lumos-seat-work/code-原始碼集分類統一判測試/正確性-sonnet`。
