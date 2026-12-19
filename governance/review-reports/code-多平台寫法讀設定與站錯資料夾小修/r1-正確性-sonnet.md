severity: minor

我逐 hunk 讀完 diff,並在 repo 跑了五支相關測試:`t_kill_log_fail_excerpt`、`t_lens_fallback_multiplatform`、`t_code_loop_repo_not_toplevel`、`t_macrobench_wrong_root`、`t_fix_changed_tests_multiplatform`,TMPDIR 設在 `/tmp` 底下,全綠。沒找到 blocker 或 major。

**1. 單平台寫法下,鏡頭備援的結果並非「與改之前完全相同」**
severity: minor
blocking: 否 —— 只影響備援段的一格參考資訊,不放寬任何擋,也不會讓流程出錯。
引句:「if path.startswith(pre) and ext in {str(e).lower() for e in (prof.get("exts") or ())}:」
- 改之前,`_lens_fallback` 用 `load_test_profile` 的 `method_re` 抽每一支通過 `_testmap_is_test` 的測試檔,不管副檔名。
- 改之後,副檔名不在該 profile 的 `exts` 裡就整支不抽。
- 具體輸入:單平台 `test_profile: node-jest`,測試檔 `src/Foo.spec.vue` 內有 `it("clamps", ...)`。
  - `_TESTMAP_EXTS` 含 `vue`,所以 `_testmap_is_test` 為真。
  - 改之前 `JEST_TEST_RE` 抽得到 `clamps`。
  - 改之後 `.vue` 不在 node-jest 的 `exts`(`.ts`、`.tsx`、`.js`、`.jsx`、`.mjs`、`.cjs`、`.mts`、`.cts`),回 `None`,不抽。
- 預設 C# 專案裡的 `.py`、`.kt` 檔也是同樣:原本用 C# 寫法抽(幾乎抽不到),現在直接略過。
- 計劃只把「前綴最長、副檔名也屬於它」寫成多平台規則,沒有承認單平台寫法也有這個差異。這個方向合理(與 `_walk_test_files` 的 `exts` 判法一致),但〈範圍〉與派工鏡頭筆記應該寫明這個行為變化。
- 依據: file: `scripts/lumos:87498`(`_lens_test_method_re`)

**2. `_lens_plat_index` 例外路徑還原記號沒有測試守住**
severity: minor
blocking: 否 —— 守衛行為本身正確,只是少了一條測試。
引句:「_PLATFORM_ROOT_WARNED.clear()」
- 程式把還原放在 `finally`,走查例外路徑也對:`load_platforms` 丟 `ValueError` 時,`finally` 仍還原記號,呼叫端 `except Exception` 再印「略(算不出)」。
- 測試只驗成功路徑:`t_lens_fallback_multiplatform` 的 ⑤ 呼叫 `m._lens_plat_index(d, two)` 後比對記號集合。
- 沒有測試餵未知 profile 或兩個平台都沒寫預設,所以把 `finally` 區塊改成只在成功時還原,測試仍綠。
- 若真的改壞,後果是之後真正讀設定的地方不再警告平台根不存在,影響很小,所以只標 minor。
- 依據: file: `scripts/lumos:87470`(`_lens_plat_index` 的 `try/finally`)

**我走過、沒問題的項目**
- (a) 例外路徑:`warned = set(...)` 在 `try` 之前複製,`finally` 先 `clear` 再 `update`,和 `redirect_stderr` 的 `with` 一樣,例外時都會還原。
- (b) 單平台下的平台根與前綴:legacy 條目 `root=repo_root`,`_choice_plat_prefix` 回 `""`,`startswith("")` 恆真,歸屬和之前一致。`cfg_json` 為 `{}` 時 `_given` 是 dict,不會退回讀工作樹。差異只有第 1 條講的副檔名。
- (c) `--repo` 擋下與現有呼叫端:
  - `_git_toplevel` 在 `--show-prefix` 為空時回原 `Path(repo_root)`,所以 `--repo .`、符號連結寫法的根、掛鉤裡的 `--repo "$REPO_ROOT"`(`scripts/hooks/pre-push:732`,`REPO_ROOT` 取自 `show-toplevel`)都不會被擋。
  - CI 的 `--repo .`(`.github/workflows/ci.yml:42`、`ci.yml:426`)同理。
  - 子資料夾回 git 根的絕對路徑,與 `repo_root` 不等,正確擋下。
  - git 問不出來(`None`)放行,與計劃一致。
- (d) `_macrobench_inputs`:
  - 預設 `what` 與原句逐字相同,回傳碼仍是 2。
  - 新測試用實機驗收路徑斷言訊息仍含「實機驗收」與 `.maestro`。
  - `--repo` 預設是 `"."`,不會有 `Path(None)` 例外。
  - `lumos macrobench --repo <root> --check-config` 由範本腳本以 git 根呼叫(`scripts/templates/android-e2e-run.sh:168`),不受影響。
- (e) Linux CI 上 `t_kill_log_fail_excerpt`:`tempfile.gettempdir()` 與 `realpath` 相同,三行 `e:` 變成同一個路徑,斷言仍成立。子程序繼承 TMPDIR,我在自訂 TMPDIR 下確認過。
- `_fix_changed_tests` 逐平台判:
  - 平台根在樹外時 `relative_to` 丟 `ValueError`,只略過該平台。
  - `load_platforms` 丟的例外落到外層 `except Exception`,最後得到空集合,與註解一致。
  - `t_fix_changed_tests_multiplatform` 的 ③ 能釘住「整段一個 try」這種改壞。

**固定席與角色卡**
- 派工詞寫的是鏡頭計算超時、沒附固定席節點,所以沒有逐條要答的筆記。
- 角色卡標了 on,但實際沒附前端或後端卡,略過。
- 這份 diff 動到的 `scripts/lumos` 與 `scripts/test_lumos.py` 之外的筆記(`Systems/pitfalls-code-loop`、`代碼審修正關卡`、`派工鏡頭`、`macrobenchmark-adapter`、`android-e2e-acceptance`),新增的 WHY 行與程式行為一致:擋在共用入口、`_git_toplevel` 呼叫端清單多一項、逐平台判。沒有發現衝突。

最高 severity:minor;blocking 條數:0。

我已刪除自己的臨時目錄 `/tmp/lumos-seat-work/code-多平台寫法讀設定與站錯資料夾小修/正確性-sonnet`。
