severity: minor

整體結構對齊:新碼都接在既有函式上,沒有引入平行的判平台或取 repo 根的函式。下面兩條是細節不一致,另有一條 ⚠ 交編排者。

## 問 1:分層與依賴方向 — 對齊
- `_macrobench_inputs` 抽出來,沿用實機驗收六個子指令的做法:開頭先問 `_e2e_wrong_root_blocked`,被擋就回 rc 2。對照 ``scripts/lumos: `59561`、`59893`、`60931` ``。它只是把 `_macrobench_mode` 原有的讀設定、門檻檔、穩定性檔、端到端參數那段搬出去,沒有新的跨層呼叫。
- `_e2e_wrong_root_blocked` 加了 `what` 參數,預設值保留原句,六個舊呼叫端不變。這是改既有函式,沒另寫一支。
- `cmd_code_loop` 的子資料夾檢查用既有的 `_git_toplevel`,呼叫方式跟 lint-new、影響分析一樣(``scripts/lumos: `51630`、`85904` ``)。回傳值比對沿用它的說明:已是根時回原路徑,問不出來回 None 就放行。
- `_fix_changed_tests` 改走 `load_platforms` 加 `_walk_test_files`,沒有另開走檔路徑。這跟殘留索引、涵蓋報告的做法一致(``scripts/lumos: `37975` ``,`_walk_test_files` 的說明寫「走檔只有這一份」)。
- 派工鏡頭備援改走 `load_platforms(cfg=…)`,再用 `_choice_plat_prefix`。`_choice_plat_prefix` 是選擇點那端現成的前綴函式(``scripts/lumos: `99021` ``),這裡直接重用。

## 問 2:命名與錯誤處理 — 大致對齊,有一條 minor
- 新函式名 `_lens_plat_index`、`_lens_test_method_re`、`_macrobench_inputs` 都照鄰居的 `_模組_動詞/名詞` 格式。
- 擋下訊息用 `_say_block`,是專案的單一出口(``scripts/lumos: `27365` ``)。
- 回傳約定「錯了印擋下、回 None 或 2」跟鄰居一致。

### 1. `cmd_code_loop` 新增的擋下用 `_say_block`,同函式相鄰的擋下用裸 `print(..., file=sys.stderr)`
severity: minor
blocking: 否
引句:「_say_block(f"--repo 指的({_nodehome_show(str(repo))})是 git 工作樹裡的子資料夾,不是最上層;最上層在」
- 同一個 `if repo is not None:` 區塊前一行是 `print(f"擋下:--repo 指的不是目錄: {repo}", file=sys.stderr)`,函式內另一處是 `print("擋下:找不到 git 專案根目錄,用 --repo 指定", file=sys.stderr)`。新碼用 `_say_block`,這跟專案其他地方一致,所以是同函式內部的新舊混用。
- 這條偏向舊行不夠新,只做記錄。

## 問 3:第二種做法 — 無 major,一條 minor 加一條 ⚠
### 2. 「測試檔屬於哪個平台」新增單歸屬寫法,判法跟 `_choice_test_blobs` 細節不同
severity: minor
blocking: 否
引句:「if path.startswith(pre) and ext in {str(e).lower() for e in (prof.get("exts") or ())}:」
- `_choice_test_blobs` 是逐平台各自過濾:`f.startswith(pfx)` 且 `f.endswith(own)`,同一支檔可被多個平台認領(``scripts/lumos: `99062` 附近``)。
- 新的 `_lens_test_method_re` 取「最長前綴」的唯一平台,副檔名用 `_testmap_ext` 轉小寫後比對。
- 前綴計算有重用 `_choice_plat_prefix`,所以不算第二套取前綴的寫法。單歸屬語意在 docstring 說明過,也有理由(每支檔只抽一次方法)。
- 差異是大小寫:`endswith` 區分大小寫,新碼不區分。專案裡沒有現成的「檔到平台」映射函式可重用。我查了 `_platform_test_index`(依平台名取方法集)和 `_situation_rule_test_platform`(依測試名取平台),都不是依檔案路徑。所以我不判 major。

### ⚠ 3. 「讀別版設定時收起 stderr 並還原 `_PLATFORM_ROOT_WARNED`」又多一份行內複製
- 新增 `_lens_plat_index` 又把這段手寫一次。鄰居已有:`_unseen_decl`(``scripts/lumos: `105214` ``)和 `_choice_gkeys`(``scripts/lumos: `98918` ``)是同一套行內寫法。`_kill_cfg_load`(``scripts/lumos: `32731` ``)只收起 stderr、不還原記號,但它另外解析 JSON。
- 專案裡沒有這段的共用輔助函式,鄰居本來就是各處手寫,所以新碼跟鄰居做法一致。
- 但這已是第三處手寫還原記號,漏寫一處會造成行為差異。是否抽成共用函式,鄰居本身就不一致,我判不準,交編排者。

## 結論
不對齊共 2 條(另有 1 條 ⚠ 交編排者),其中 major 0 條。

審的是 `/Users/enzo/harness/lumos-toolchain-mmfix/governance/review-reports/code-多平台寫法讀設定與站錯資料夾小修/r1-snapshot.patch`,沒有改 repo 裡任何檔,也沒建臨時資料夾。
