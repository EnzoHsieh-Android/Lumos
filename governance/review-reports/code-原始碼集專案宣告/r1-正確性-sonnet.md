severity: major

**未回報的限制:** 全部在複本裡改壞測。`t_srcset_decl_trusted` 等五支測試的案例我只看了通過、失敗數。清理指令 `rm -rf /tmp/lumos-seat-work/code-原始碼集專案宣告/正確性-sonnet` 已下,但執行超過 120 秒轉到背景,我沒等它收尾,目錄是否刪光未確認。

**固定席節點:** 沒有附加段。

我在可信版本的 git 讀法、比對、設定值型別、三支判斷、接線上找不到會答錯的輸入。測試品質上有三處「改壞測試照綠」。

## F1 每支檔有家:舊側 `_nodehome_required` 不帶宣告,五支測試全綠
severity: major
blocking: 是——測試抓不住一個我實際造出來的錯誤擋下(改壞、測試照綠)。
- 位置:`scripts/lumos` 的 `_nodehome_evaluate`。
- 改壞:把舊側那行 `reqB, _ = _nodehome_required(repo_root, B, cfg, vendored_skip, srcset_decl=srcset_decl)` 的 `srcset_decl` 拿掉。
- 結果:五支 `t_srcset_decl_*` 全綠。
- 重現:
  1. 主線宣告 `bench` 為 test,並有一支 `bench/src/main/kotlin/a/B.kt` 與管它的節點。
  2. 分支同一個提交刪掉那支檔,再順手改另一篇節點。
  3. 原版 `cmd_home_check --diff` 回 rc 0。
  4. 改壞版回 rc 1,擋下「Systems/A 不是任何一支改動檔的家(這次改的檔:bench/.../B.kt)」。
- 原因:舊側 `reqB` 含了宣告成測試的檔,`code_deleted` 與提交分組的 `g_code` 都吃 `reqB`,宣告成 test 的檔被當成「被刪的程式檔」。
- 現有測試缺的:沒有「刪掉或改名宣告成 test 的檔」的案例。
- 引句:「+    reqB, _ = _nodehome_required(repo_root, B, cfg, vendored_skip, srcset_decl=srcset_decl)」

## F2 提交前路由證據:舊側呼叫不帶宣告,五支測試全綠
severity: major
blocking: 是——同上,測試抓不住我實際造出來的錯誤擋下。
- 位置:`_nodehome_staged_route_tests` 裡第二次 `_nodehome_route_tests(... B.files, B.all_paths ...)`。
- 改壞:拿掉那一處的 `srcset_decl=srcset_decl`。
- 結果:五支測試全綠。
- 重現:
  1. 主線宣告 `bench` 為 test,並有管它的節點 N。
  2. 暫存區刪掉 `bench/.../B.kt`,同時改 N 的內容與 `src/a.py` 及其節點 A。
  3. 原版 `--staged` 回 rc 0。
  4. 改壞版回 rc 1,擋下「Systems/N 不是任何一支改動檔的家」。
- 原因:被刪的檔只在舊側清單裡。舊側不帶宣告,它不算測試,就拿不到「寫回證據」。
- 引句:「+                                           reader=old_read, srcset_decl=srcset_decl))」

## F3 `_pitfall_diff_collect` 第三處(`_added_by_stack`)不帶宣告,五支測試全綠
severity: major
blocking: 是——測試抓不住具體的錯(改壞、測試照綠)。
- 位置:`_pitfall_diff_collect` 裡建 `_added_by_stack` 的那個迴圈。
- 改壞:`_scan_test_path(f, srcset_decl)` 改成 `_scan_test_path(f)`。
- 結果:五支測試全綠。同一函式的前兩處(`_stack_excl` 與 `_by_stack`)改壞,CLI 測試會紅。
- 後果:`_stack_applicability` 的 `min_lines` 只數 `added_by_stack` 的增行。宣告成 test 的檔的增行會被算進去,可能讓只靠它湊滿行數的棧別題變成適用。
- 這一處我沒造出端到端的錯誤輸出,是從 `_stack_applicability` 的原始碼推出來的。
- 引句:「+        if _scan_test_path(f, srcset_decl):」(三處相同,要在建 `_added_by_stack` 的迴圈那一處釘住)

## F4 `_choice_is_test`:宣告 main 把字面樣式的測試名也變成正式碼
severity: minor
blocking: 否——方向是多挑選擇點(多查),且計劃〈不做〉已承認 main 寫在上層會多擋;只是跟「字面樣式不變」的文字不符。
- 位置:`_choice_is_test` 在宣告 main 時整圈跳過 `src` 下一段的判斷。
- 實測:宣告 `app`=main,下列路徑原本都判測試,現在都變正式碼。
  - `app/src/sharedTest/kotlin/X.kt`
  - `app/src/testdata/kotlin/X.kt`
  - `app/src/SharedTest/kotlin/X.kt`
  - `app/src/testshared/kotlin/X.kt`
- 其中 `testdata`、`SharedTest`、`testshared` 不是名字規則認的,是迴圈裡的字面條件(`ss.startswith("test")`、`ss.endswith("Test")`)。
- `testing` 因為另有路徑段判斷,仍是測試。
- 引句:「+    for i in range(0 if declared_main else len(parts) - 2):」

## 查過、沒問題
- **讀哪一版:**
  - 在臨時 git repo 逐一推:main 本身、分支自改設定、起點是分支提交、`A..B`、`A...B`、單一版本、`..B`、`B..`、空字串、`--cached`、沒有主線、分離的 HEAD。
  - 都讀主線分叉點那一版,沒有讀到分支自己那一版。
  - `--cached` 走到 git 失敗只出警告。
- **比對與設定值:**
  - 巢狀 main/test、前綴碰撞(`app` 對 `application`)、NFC/NFD、結尾斜線、控制字元、型別怪異(布林、數字、巢狀物件、非字串)、5000 層的 dir、重複項、全標點的理由,都沒崩潰。
  - 都給出固定文字的警告,沒有回填專案寫的值。
  - 50 項宣告對 10 萬條路徑約 3 秒,可接受。
- **接線:**
  - 該帶宣告的呼叫點都有帶,新舊兩側用同一份。
  - 設計說不接的那幾處(`_is_code_file`、`_scan_diff_for_irreversible_hints`、`cmd_impact`、`_unseen_prep`、`_nodehome_ledger`、`_lens_changed_lines`、實機驗收、`_arch_target_changed_files`)確實沒被接到,風險分級不受影響。
- **快取與警告:**
  - 情境段快取鍵有宣告才多一格,沒宣告時鍵不變。
  - `_srcset_decl_warn_once` 的去重與只在工作目錄提到 `source_sets` 才出聲都有測試守住(改壞會紅)。
- **其他改壞:** 試了下列改壞,至少一支測試會紅。
  - `_scan_test_path` 宣告 main 時丟掉字面樣式
  - 快取鍵不帶宣告
  - `cmd_home_check` 的 `route_srcset_decl`
  - `_choice_is_test` 不跳過
  - `_stack_platform_excluded` 不帶宣告
  - `_review_roles` 不帶宣告
  - 排序改成短的先
  - main 項不跳過保證測試
  - 讀不到可信版本的警告不看工作目錄
  - 每支檔有家 main 不跳過各棧測試資料夾
  - `_kt_sit_path_ok` 情境段不帶宣告

最嚴重 major,blocking 共 3 條。
