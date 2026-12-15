severity: clean

我沒有找到資源面的問題。量測的臨時目錄已用指定的字面指令刪除。

**大輸入實測**

我造了一個 git 專案:1 萬支 `.kt` 檔,各藏在 7 層深的目錄裡;300 支 `build.gradle.kts`;一支 50MB 的 `big/build.gradle.kts`;一支 200 字元檔名、路徑 400 多字元的檔。專案約 100MB。

| 指令 | 時間 | 最大記憶體 |
|---|---|---|
| `lumos test-tools --repo <專案>`(不帶參數) | 2.57 秒 | 468MB |
| 同一個指令,對只有一個空提交的 repo | 2.64 秒 | 461MB |
| `--stack kotlin` | 2.55 秒 | 473MB |
| `--file big/build.gradle.kts` | 2.22 秒 | 465MB |

- **空 repo 對照組:** 時間與記憶體跟空 repo 幾乎一樣,所以 2.5 秒與 460MB 是載入那支 8 萬多行的 `scripts/lumos` 本身造成的,1 萬支檔、300 支建置檔、50MB 檔都沒有額外成本。
- **50MB 建置檔:** 沒有被讀進記憶體。完整說明正確多出「建置檔沒讀全」提醒,`--file` 指到它時會擋下並講出 512 KiB 上限。
- **大量存活行:** 對 `_test_tools_brief` 餵 10 萬筆存活行(涵蓋 1 萬支檔),耗時 0.91 秒,最大記憶體 83MB。
- **git 子程序:** 兩個批次讀取函式 `_nodehome_cat_sizes`、`_nodehome_cat_blobs` 用 `subprocess.run(..., timeout=...)`,逾時或 Ctrl-C 時 Python 會殺掉子程序。整批共用 30 秒期限,`ls-tree` 另有 20 秒。輸入走 stdin、輸出收進記憶體,沒有管線互卡的路徑。
- **記憶體上限:** `_nodehome_cat_blobs_capped` 先用 `--batch-check` 問大小,超過 512 KiB 或累計超過 8 MiB 的不送進第二趟,所以不是讀完才截。
- **逐支開 git:** 新程式碼裡沒有。被點名的檔一批讀,建置檔另一批讀,各兩趟,共 4 個 git 程序加 1 個 `ls-tree`。
- **掃描量:** 大小約為 10 萬筆存活行 × 少量情境字樣,沒有二次方的工作。
- **檔案 handle:** `_test_tools_load` 的 `open(...)` 已換成 `stat` 加既有的 `_note_template_fill`,新程式碼沒有留著不關的 handle。

**上限的測試能不能抓到(複製 scripts/ 到臨時目錄、逐項改壞、跑 `-k t_test_tools`)**

我先跑一次未改壞的版本當基準,只看改壞後多出來的紅。基準版 `-k t_test_tools` 本來就有一批 S4 相關失敗(複製到臨時目錄的環境所致),我已排除;下表只列各項改壞後新增的紅。

| 改壞的地方 | 結果 |
|---|---|
| 單支上限改成幾乎無限,讀完再截 | 紅:`t_test_tools_bounds` 的「情境字樣在 512 KiB 之後」、`t_test_tools_read_limits` 的「超過 512 KiB 的檔整支不讀」、「十二支批次」、「太大的建置檔提醒」 |
| 拿掉整批 8 MiB 上限 | 紅:「整批超過總量上限」與「每批都帶單支與整批上限」 |
| 拿掉被點名檔的 200 支上限 | 紅:「被點名的檔超過支數上限」 |
| 拿掉建置檔 200 支上限 | 紅:`t_test_tools_bounds` 的「建置檔 201 支」與 `t_test_tools_project_scan` 的「沒讀全提醒」 |
| 建置檔排序拿掉深度 | 紅:「兩百支深層模組加 gradle/ 版本目錄檔」 |
| 拿掉 `deadline=` | 無新紅:這個改動本身沒有行為差異(沒給 deadline 時預設逾時也是 30 秒),不算漏守 |

- **沒能改壞的一項:** `_test_tools_picks` 裡 `files[:_TEST_TOOLS_MAX_LOC_FILES]` 的上限,我的改壞字串沒對上,所以沒有單獨改壞。測試裡有「`--file` 給的檔超過支數上限 → 擋下、講上限」這條,但我沒實際驗它會紅,**未驗**。
- **新測試的暫存:** `t_test_tools_read_limits` 單支約 18.6 秒,跑完沒留下程序。我檢查 `/tmp` 與 `$TMPDIR` 時沒看到名稱對得上本席造出的 `gctl-tih-*`;但 `gctl-run-tc0q7b8w` 與 `gctl-cd-remote-*` 的來源我沒有確認,不能算是這輪測試留下的。

**圖譜鏡頭(沒附固定席節點,翻 diff 自己判)**

- 範圍:四篇圖譜筆記(調研、計劃、`Systems/test-tool-hints`、驗證)與 `skills/lumos-project-notes/reference.md` 一行。
- 我只讀了筆記的 diff 與 patch 裡的程式。這份 diff 沒有破壞 choice-kill 與 situation-rule 的回傳碼:`_test_tools_hint_print` 仍包在 `except Exception`。
- 沒有看到新增的未記帳殘留決策。

**三問**

1. **原問題的修復效果:** 超過上限的檔「不讀」而不是「讀完再截」,這點有實測與改壞測試為證。
2. **相鄰呼叫路徑:** 不帶參數、`--stack`、`--file`、短建議四條都實跑過,都在 3 秒內完成。
3. **修前修後同案例:** 我沒有取修前版本逐一對照,**未判定**。修前的 `_test_tools_blobs` 本來就用 `buf[pos:pos+min(size,MAX)]` 截內容,但它是把整支 `cat-file` 輸出先讀進記憶體再截,所以修前很可能在大檔上更差。這是讀程式推的,沒有量測。

**未驗範圍:** 沒有模擬 git 卡住(例如等鎖)的實際場景,只依 `subprocess.run(timeout)` 的語意判斷會被殺掉。也沒有跑不帶 `-k` 的全套測試。
