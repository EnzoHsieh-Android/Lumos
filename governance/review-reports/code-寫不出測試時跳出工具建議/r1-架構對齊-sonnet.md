severity: major

說明:鎖檔 `669b017f…json.warming` 不在目錄裡,我沒動任何鎖。下面的 file 路徑行號以改動後的 `scripts/lumos`(d9830836b)為準。

## 問 1 分層與依賴方向

對齊的部分:
- git 呼叫走 `_lens_git`(`scripts/lumos:81612`),沒有自己開 subprocess。`_test_tools_names` 用 `ls-tree -r -z`,寫法同 `scripts/lumos:60503`。
- 專案根用 `_lens_repo_root`(`scripts/lumos:82556`)和 `_repo_root_from_env`(`scripts/lumos:27175`),跟鄰居一樣。
- 兩個自動時點都走單一的 `_test_tools_hint_print`,並吞掉例外。這跟 `_cap_hint_print`(`scripts/lumos:20878`)同一種寫法。
- 建議表登記進 `_VENDORED_TREE_FILES`,做法同 android-arch-target.md、csharp-arch-target.md。

不對齊:F1 和 F2,見下。

## 問 2 命名與錯誤處理

對齊的部分:
- `cmd_test_tools` 的 `fail()` 印「擋下:」到 stderr 並回 2,跟 `cmd_arch_template`(`scripts/lumos:76494`)逐字同形。
- argparse 子指令、`HELP_WHEN`、`main()` 分派的寫法都跟鄰居同款。
- 資料檔檔頭(SPDX 兩行加 `<!-- -->` 說明註解)、`=== 種類 …` 塊頭,都跟 `scripts/templates/android-arch-target.md` 一致。
- 常數用 `_TEST_TOOLS_*` 前綴,跟 `_ARCH_TPL_*`、`_SS_SKIP_ENV` 的命名風格一致。
- 測試用 `t_*`、`check()`、臨時 repo、`shutil.rmtree` 清理,跟 `t_choice_kill_*` 同形。我沒看到另一種夾具寫法。

不對齊:F3,見下。

## 問 3 第二種做法

- 兩處讀取都有既有函式可用,見 F1、F2。
- 塊狀解析 `_test_tools_blocks` 和 `_arch_tpl_blocks`(`scripts/lumos:76005`)是兩支各自的解析器。我判不是第二種做法:arch 那支是「條件塊加原文內文」,用 regex 比對塊頭;新的這支是嚴格的「鍵: 值」加必有鍵檢查,吃的語法不同,沒辦法直接重用。兩邊只共用 `===` 前綴這個約定。
- 消毒和加引號用的是既有的 `_kill_esc` 與 `_sh_quote`,沒有另寫。
- ⚠ 輸出消毒前後不一致,屬這份 diff 內部的問題。短建議(`_test_tools_brief_rows`)用 `_kill_esc` 包資料欄位,完整說明(`_test_tools_full_lines`)直接印 `x['name']`、`x['solves']`、`x['doc']`。`cmd_arch_template` 印資料檔內容也沒消毒,所以跟鄰居比不算錯。資料檔是隨工具附的,我沒有判,請編排者決定。

## 不對齊清單

### F1 資料檔載入另寫一套,沒用 `_note_template_fill`
severity: major
blocking: 是
引句:「p = Path(path) if path is not None else Path(__file__).resolve().parent / "templates" / Path(_TEST_TOOLS_DATA).name」
file: `scripts/lumos:66379`(`_note_template_fill`);`scripts/lumos:76449`(`_arch_tpl_render` 的呼叫)

- 既有做法:隨工具複製的 `scripts/templates/*.md` 資料檔,統一由 `_note_template_fill(root, rel, table)` 載入。它先找專案自己的檔,再退回工具安裝樹,剝掉 SPDX 行和開頭的 `<!-- -->` 註解,找不到回 None。`_arch_tpl_render` 讀 android-arch-target.md 就是 `_note_template_fill(root, row["data"], {})`。
- 差在哪:`_test_tools_load` 自己用 `__file__` 組路徑、自己 `open`,另外處理大小上限和 UTF-8 錯誤。它的 `path=None` 預設路徑(被測試與 `cmd_test_tools` 呼叫)只讀工具旁的 templates,不看專案。
- 為什麼判 major:兩個時點都有 `rr`(專案根),可以直接 `_note_template_fill(rr, _TEST_TOOLS_DATA, {})`。能抽出來的差異只有 512 KiB 上限,可以在呼叫端補。
- 邊界:`scripts/lumos:4218` 和 `scripts/lumos:38903` 也直接組 `scripts/templates/graph-discipline.md` 的路徑,鄰居本身也有兩種寫法。若編排者認為鄰居已經不一致,可降為 minor。

### F2 手寫 `cat-file --batch` 輸出解析,沒用既有的批次讀取
severity: major
blocking: 是
引句:「r = _lens_git(rr, "cat-file", "--batch", binary=True, timeout=30, data="".join(f"HEAD:{x}\n" for x in ask).encode("utf-8"))」
file: `scripts/lumos:57045`(`_nodehome_cat_blobs_capped`)、`scripts/lumos:57079`(`_nodehome_cat_blobs`)

- 既有做法:`_nodehome_cat_blobs(repo_root, specs, ...)` 吃 `"版本:路徑"` 清單,一個行程批次讀完,回同順序的 `bytes|None`。路徑含換行就整批當判不了,非 blob 當 None。`_nodehome_cat_blobs_capped` 另加大小上限,docstring 明講「上限放在批次讀取這一層,不另起查法」。
- 差在哪:`_test_tools_blobs` 把這段 header 解析、逐筆切片、跳過非 blob 的邏輯又寫了一遍。
- 為什麼判 major:specs 本來就是 `HEAD:路徑`,直接相容。唯一的涵蓋面差異是新碼對超過上限的檔讀前綴,而 `_nodehome_cat_blobs_capped` 對超過上限的檔回 None。這是可以用呼叫端政策吸收的小差異,不足以另寫解析器。
- 額外:新碼是先把整個 blob 讀進記憶體再截斷。既有的 capped 版本是先問大小、超過就不讀,所以新碼在記憶體行為上比既有做法差。這是我順帶看到的,不是主要論點。

### F3 關閉環境變數的判法和 `LUMOS_SKIP_*` 系列不同
severity: minor
blocking: 否
引句:「if os.environ.get(_TEST_TOOLS_ENV) == "0":」
file: `scripts/lumos:25371`(`LUMOS_SKIP_FIX_CHECK`,只認 `== "1"`)、`scripts/lumos:2981`(`LUMOS_IMPACT_ABOUT`,數字旋鈕,0 是關)

- 既有做法:關閘用 `LUMOS_SKIP_*` 恰為 `"1"`,另有少數 `*_OFF` 和數字旋鈕。
- 差在哪:新開關是 `LUMOS_TEST_TOOLS_HINT`,以 `"0"` 關閉,反向判法。
- 為什麼只判 minor:`LUMOS_IMPACT_ABOUT=0` 有先例,結構本身沒問題。⚠ 鄰居本身就不一致,命名建議改成 `LUMOS_SKIP_TEST_TOOLS_HINT=1` 與多數對齊,但不阻擋。

不對齊共 3 條,其中 major 2 條

臨時目錄 `/tmp/lumos-seat-work/code-寫不出測試時跳出工具建議/架構對齊-sonnet` 我已刪掉,只動了自己那一層。
