severity: minor

整份改動看下來，結構跟既有做法一致，只有一處說明文字沒跟上。

**1. 分層與依賴方向：對齊**
- `_lens_plat_index` 和 `_lens_test_method_re` 放在 `_lens_fallback` 正上方，同一段派工鏡頭區。它們呼叫的是既有的 `load_platforms`、`_choice_plat_prefix`、`_testmap_ext`，沒有新增跨層呼叫。
- 前綴判法直接用 ``scripts/lumos: `99021` `` 的 `_choice_plat_prefix`，沒有另寫一套。
- `_fix_changed_tests` 一樣走 `load_platforms`，再逐平台呼叫既有的 `_walk_test_files`（``scripts/lumos: `7827` ``）。副檔名過濾 `ext in {…}` 和它是同一個判準。
- `code-loop` 的入口擋下用既有的 `_git_toplevel`（``scripts/lumos: `51979` ``）。「回 None 就放行」的語意和 ``scripts/lumos: `51630` `` 的 `_git_toplevel(repo_root) or repo_root` 一致。
- `macrobench` 的擋下沿用 `_e2e_wrong_root_blocked`，只多一個 `what` 參數，沒有另寫判法。計劃的「不做」一節也寫明了這個選擇。
- `_macrobench_inputs` 抽出來後，仍和 `_macrobench_mode` 一樣用 `_say_block` 報錯並回 `None`。

**2. 命名與錯誤處理：大致對齊，有一處說明沒跟上**
- 新函式用 `_lens_`、`_macrobench_` 前綴，和同檔的 `_lens_fallback`、`_macrobench_*` 一致。
- `_lens_plat_index` 收起 stderr 並還原 `_PLATFORM_ROOT_WARNED`，寫法和 ``scripts/lumos: `105214` `` 的 `_unseen_decl` 逐步相同：先 `warned = set(...)`，再 `redirect_stderr`，最後 `finally` 裡 clear 加 update。`_kill_cfg_load` 也是這種就地寫法，所以不算新做法。
- 例外處理也一致。`_lens_plat_index` 讓 `load_platforms` 的例外往外丟，由 `_lens_fallback` 現有的外層 `try` 印「略(算不出)」。`_fix_changed_tests` 沿用原本的 `except Exception` 算不出就當沒有，只多了逐平台的 `ValueError` 略過。
- 站錯擋下的訊息用 `_say_block`，和 `_e2e_wrong_root_blocked` 一樣。`--repo` 是外來文字，所以走 `_say_block`。它上面那行 `print(f"擋下:--repo 指的不是目錄: {repo}")` 是舊碼，沒被這份改動動到。
- 不對齊的一處是下面的 1 號發現。

**3. 第二種做法：沒有**
- 沒有新依賴，沒有第二支取 repo 根的函式，也沒有第二套平台歸屬或副檔名判法。
- 測試新增 `t_lens_fallback_multiplatform` 的 ⑥，補了例外路徑下記號還原的斷言，結構和既有的 ⑤ 相同。

### 1. `_git_toplevel` 說明裡的呼叫端清單沒補新呼叫端
severity: minor
blocking: 否
引句:「if top is not None and top != repo_root:」

`_git_toplevel` 的 docstring（``scripts/lumos: `51982` ``）逐一列出它的呼叫端，並說明哪些呼叫端問不出來要怎麼處理。這份改動在 `cmd_code_loop` 新增一個呼叫端，意義是「問不出來就放行、子資料夾就擋下」，但 docstring 沒補。計劃筆記說明確實把這個呼叫端寫進了 `pitfalls-code-loop`，所以只是程式裡的說明和筆記不同步。結構沒問題，所以只列 minor。

不對齊共 1 條，其中 major 0 條
