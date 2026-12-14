severity: major

我量了兩個有上限宣稱的資源點。一個是記憶體,一個是時間。圖譜鏡頭沒附節點,所以第 3 項不逐條答。

## F1 建置檔「每支截 512KiB」是讀完才截,記憶體跟輸入大小成正比
severity: major
blocking: 是
引句:「buf, pos = r.stdout, 0」
file: `scripts/lumos:75800`(`_test_tools_blobs`,`_lens_git` 的 `capture_output=True` 路徑在 `scripts/lumos:81612` 起)

- 輸入:8 支 50MB 的 `build.gradle.kts`(共 400MB,在 git 裡壓縮後只有 392K),加一支 `app/Setting.kt`,走 `_test_tools_brief(root, [("app/Setting.kt", 3)])`。
- 走到的行:`cat-file --batch` 的整份輸出由 `subprocess.run(capture_output=True)` 先收進 `r.stdout`,之後才用 `buf[pos:pos+min(size, 512KiB)]` 截。`pos += size + 1` 只是跳過已經讀進來的內容。
- 量到:耗時 1.63 秒,父程序 maxrss 1363 MB。這是 400MB 輸入,放大約 3.4 倍,因為 bytes 之外又多了 decode 與 join。
- 建置檔最多收 200 支,所以上限只擋了「支數」。檔案大小沒有擋,每支多大就吃多大。
- 單支 git 取不到時最壞也是 30 秒逾時,逾時後悄悄回 None,使用者看不到原因。
- 上限數字(200 支、512KiB)被寫成「讀的上限」,實際只是「用的上限」。

重現:

1. 在臨時目錄造 `m0` 到 `m7` 的 `build.gradle.kts`(各 `b'// x\n'*10*1024*1024`)與 `app/Setting.kt`(內容含 `SettingsScreen`),提交。
2. 在 python3.14 裡用 `importlib.machinery.SourceFileLoader` 載入 `scripts/lumos`,呼叫 `_test_tools_brief`,同時讀 `resource.getrusage(RUSAGE_SELF).ru_maxrss`。

## F2 對情境判定,每支被點名的檔各開一次 git,沒有檔數上限也沒有總時限
severity: major
blocking: 是
引句:「texts[rel] = _test_tools_blob(rr, rel)」
file: `scripts/lumos:75842`(`_test_tools_hits`,`_test_tools_blob` 在 `scripts/lumos:75818`)

- 輸入:一個 10000 支 `.kt` 加 300 支建置檔的專案,`locs` 是 N 個不同檔(對應 choice-kill 存活行分佈在 N 支檔)。
- 量到:N=1 為 0.16 秒,N=200 為 5.41 秒,N=1000 為 34.32 秒,接近線性,每支約 34 毫秒。
- 這一段掛在 choice-kill 結尾與 situation-rule 被擋下之後,所以那兩個指令會多等這麼久,而且沒有 deadline。
- `_test_tools_blobs` 的 docstring 自己說「兩百支建置檔逐支開程序要幾十秒」,所以建置檔批次讀了。同一個迴圈卻漏了批次讀 locs 的原始檔。
- 同一個專案、不帶參數的 `lumos test-tools` 只要 1.94 秒,`ls-tree` 與 300 支建置檔那一段沒問題。
- 其餘情況沒問題:`ls-tree` 在一萬支檔、深層目錄下很快;`subprocess.run` 逾時會殺掉子程序,所以沒有孤兒;`cat-file` 的 stdin 用 `input=` 一次送完,不會管線互卡;檔案 handle 都有關。

重現:用上面專案跑 `python3.14 /Users/enzo/orca/workspaces/lumos-toolchain/nautilus/scripts/lumos`,載入後呼叫 `_test_tools_brief(root, [(f"a/b/c/d/e/f{i%100}/F{i}.kt",1) for i in range(1000)])`。

## F3 新測試守不住「讀的上限」
severity: major
blocking: 是
引句:「整檔讀進來 → 512 KiB 那條紅」
file: `scripts/test_lumos.py`(新函式 `t_test_tools_bounds`,diff 中該測試的 docstring)

- 這條測試只比對輸出:字樣在 512KiB 之後時認不到。
- 實作是「整檔讀進記憶體,再截 512KiB」,這個輸出與「邊讀邊截」完全相同,所以測試綠,F1 的 1.36GB 照樣過得去。
- 這是從實作與輸出關係推出來的判斷。我沒有另外跑 `-k t_test_tools_bounds` 改壞後的版本。

## 判為沒問題的項目
- 第 2 項 manifest claim:`scripts/lumos:75751` 是 `_test_tools_load` 裡的 `with open(p, "rb") as fh`,確定關閉,而且只讀 `_TEST_TOOLS_MAX_BYTES + 1`。判為誤報。
- 殺子程序:`_lens_git` 用 `subprocess.run(timeout=...)`,逾時會殺掉子程序,新增的兩個 git 呼叫(`cat-file` 30 秒、`ls-tree` 20 秒)都有上限。沒有孤兒問題。
- 圖譜鏡頭:不影響 choice-kill 與 situation-rule 的回傳碼,因為 `_test_tools_hint_print` 只吞 `Exception`。但 F2 的慢度會讓這兩個指令變慢,這點用 F2 的數字評。

臨時目錄已用整行字面指令刪除。

severity: major
