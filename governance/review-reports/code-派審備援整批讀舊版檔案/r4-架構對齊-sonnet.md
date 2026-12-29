severity: minor

### F1 照大小湊批後呼叫沒有上限的批次讀取,跟另外兩個照大小湊批的讀法不同 ⚠

severity: minor
blocking: 否

依據: file: `scripts/lumos:21539`

引句:「        blobs = _nodehome_cat_blobs(root, specs[i:j], timeout=left()) if asked else None」

專案裡另外兩處「先問大小、照大小湊批」的讀法是 `_so_old_blobs`(file: `scripts/lumos:21528`)和 `_read_batched`(file: `scripts/lumos:12579`)。兩者都把查好的 `sizes=` 交給 `_nodehome_cat_blobs_capped`,上限留在讀取那一層。該函式的說明寫著「上限放在批次讀取這一層,不另起查法」(file: `scripts/lumos:68740`)。新的 `_lens_base_texts` 自己湊批,再呼叫沒有上限的 `_nodehome_cat_blobs`。

標 ⚠ 的理由:

- 這裡刻意不設單檔上限,超過一批上限的檔也要照讀,才能和逐支讀的輸出一致。`_capped` 的「超過就回 None」在這裡用不上。
- 專案裡直接呼叫 `_nodehome_cat_blobs` 的地方很多,例如照支數分批的 file: `scripts/lumos:87589`。
- 湊批迴圈本來就沒有共用函式,各呼叫端自己寫。

所以我判為寫法不一致,不算引入第二種做法。要對齊的話,可以改呼叫 `_capped`,上限給這一批的最大值,並帶 `sizes=sizes[i:j]`。維持現狀也說得通。

## 三問

**1. 分層與依賴方向跟鄰居一樣嗎?**

一樣。
- 備援仍走既有的主程式讀取層:`_nodehome_cat_sizes`(file: `scripts/lumos:68715`)、`_nodehome_cat_blobs`(file: `scripts/lumos:68772`),退回時走 `_lens_git_dl`(file: `scripts/lumos:99100`)。
- 缺物件沒有另寫判斷,靠指令唯一出口的 `_git_missing_judge`(file: `scripts/lumos:123997`)。`_git_missing_seen` 的用法沒有新增。

引句:「                sh = _lens_git_dl(root, "show", f"{base_sha}:{p}", deadline=deadline, quote=True)」

**2. 命名、錯誤處理、逾時處理跟鄰居一樣嗎?**

一樣。
- 挑測試檔新增的 100644/100755 條件,和同一支函式裡挑程式檔那行寫法相同(file: `scripts/lumos:100893`)。
- 逾時用 `_git_timeout(deadline, cap=…)`(file: `scripts/lumos:99092`),時間到丟 `TimeoutError`,由備援各格照原本的方式講明沒查完。
- `_LENS_BASE_BATCH` 的命名和數值對得上 `_SO_OLD_BATCH`(file: `scripts/lumos:20559`)。

引句:「        test_files = [(p, re_) for p in base_tree if _testmap_is_test(p) and base_modes.get(p) in ("100644", "100755")」

**3. 有沒有引入原本沒有的做法,或自創而鄰居已有同功能的工具函式?**

除 F1 外沒有。
- 部分複製的測試沿用 `_gee_repo`、`_gee_lumos`、`_gmo_cut`、`_GEE_CLEAN`、`_GMO_MARK`。
- 本機裸庫當遠端的造法,和 file: `scripts/lumos_tests/test_git_entry_env.py:1095` 相同。
- `_GIT_TRACE` 與環境變數的手寫存回,和 `test_git_missing_objects.py` 的既有寫法相同(file: `scripts/lumos_tests/test_git_missing_objects.py:273`)。`test_039_dispatch_lens.py` 註明執行器的 `_keep_lumos_entry_env` 已經會存回環境變數,但直接鄰居仍是手寫,所以不列為發現。
- `Systems/派工鏡頭.md` 新增的 WHY 行,欄位寫法和同篇其他行一致。

引句:「    _gmo_cut(root, g)                        # 標成部分複製,一份都沒少」

不對齊共 1 條,其中 major 0 條。

(我沒有跑測試,也沒有建立任何暫存目錄,所以沒有東西要刪;repo 只讀未改。)
