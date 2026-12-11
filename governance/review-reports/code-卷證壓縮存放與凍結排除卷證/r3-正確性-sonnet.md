severity: clean

# 代碼審 r3 正確性席(sonnet)報告

審查範圍是修補差異 `r3-repair-程式.patch`(`scripts/lumos`,修前 3eb2f654d 到修後 e2d248934)。零 finding。

## 已驗主張

### 1. 回放判 blob 是否為 xz:`_replay_blob_is_xz`

我在自己的臨時 repo 裡,用真的 `git cat-file` 載入 `scripts/lumos` 模組,逐一餵輸入:

| 輸入 | 結果 |
|---|---|
| xz blob | True(約 0.02 秒) |
| 純文字 blob | False |
| 空 blob | False |
| 只有 3 位元組 `\xfd7z` | False |
| blob 不是 40 到 64 位十六進位字串 | False |
| blob 是 None | False |
| 不存在的 40 位全零 hash | False |

另外用假的 `git` 腳本放在 PATH 前面,模擬 git 卡住。我把 `_KILL_GIT_TIMEOUT` 暫設為 1:

- **完全不吐資料:** 1.01 秒回 False。
- **只吐一個位元組(`\xfd`)後卡住:** 1.01 秒回 False,沒有拖到 30 秒。

從程式讀出的路徑:

- **回傳位置:** 逾時的 `return False` 在內層 `try` 裡,所以 `finally` 的 `kill()` 和 `wait()` 都會執行。
- **`os.read` 例外:** 丟 `OSError` 時同樣會經過 `finally`,再被外層 `except (OSError, ValueError)` 接住。
- **讀到 EOF:** `break` 後只比對已讀到的位元組,不足六位元組就是 False。
- **常數順序:** `_EVIDENCE_XZ_MAGIC` 定義在 41700 行以後,但函式在執行時才取用,載入順序沒問題。
- **逾時常數:** `_KILL_GIT_TIMEOUT` 在 28625 行定義,`time` 在檔頭已匯入。
- **殘留程序:** 假 git 的子程序 `sleep 30` 在殺掉 sh 後還活著,這是我的 sh 假腳本造成的,不是被審程式的問題。真 git 的 `cat-file` 沒有子程序。

### 2. `cmd_loop_next` 對「原檔不在、旁邊有 .xz」改成解開並比帳上指紋

逐個狀態走過:

- **旁邊沒有 xz:** `_sp_xz` 為 None,輸出跟舊版一樣,不多印 `xz` 欄位。
- **0 位元組 xz:** `_evidence_xz_stream` 在 `needs_input` 且讀不到資料時回 False,結果是 unreadable。
- **同名是資料夾:** `open()` 丟 `IsADirectoryError`,被 `except Exception` 接住,結果是 unreadable。
- **內容被改過但解得開:** 結果是 mismatch,`exists` 為 False,文字同時印「不在了」和「指紋不符」。
- **同一路徑在帳上有兩種指紋:** `_want` 的集合大小不是 1,結果是 unverified,保守判斷,不挑一個去比。
- **帳上沒記這份的指紋:** 結果是 unverified。
- **指紋相符:** 結果是 ok,只印「已壓縮存放」。
- **新舊互讀:** 舊帳缺 `snapshot_path` 或 `snapshot_sha256` 欄位時,`r.get` 回 None,不會丟例外,整段另有 `except Exception` 兜底。

實跑了 `-k evidence_xz_loop_next`(13 通過、0 失敗)和 `-k blob_is_xz`(4 通過、0 失敗)。前者包含 `t_evidence_xz_loop_next_broken_xz_not_compressed`,涵蓋 ① 到 ⑦ 的情境。讀測試內容,它的 ①②③④⑥⑦ 各自綁一種改壞:只看 .xz 在不在、不比指紋、混入別輪的指紋、同路徑多指紋隨便挑一個。

## 三問

- **原問題的修復效果:** 有行為證據。0 位元組 xz、資料夾、內容不符三種情形,在文字和 `--json` 都不再被講成「已壓縮存放」。回放判斷改成有期限,並確實殺掉子程序,實測 1 秒內回 False。
- **修補處的正常、錯誤與相鄰路徑:** 都成立。原檔在時不進 xz 驗證;xz 正確時行為不變;壞檔、逾時、`ValueError`、`OSError` 都收斂成「讀不出來」或「不是 xz」,只影響訊息措辭,不影響判紅。
- **新發現在修前、修後的結果:** 沒有新發現,所以沒有可比較的案例。

## 未驗範圍

- **FIFO:** 同名 `.xz` 若是沒有寫入端的 FIFO,`open` 會卡住。這是刻意構造的輸入,單人情境的威脅模型下不算實際風險,我沒有實跑,因為會卡住流程。
- **沒做的鏡頭:** 沒有逐條走完 [S1] 到 [S19],沒做 pitfalls 逐條判讀,沒做圖譜固定席的逐條判斷。
- **臨時目錄:** `/tmp/lumos-seat-work/code-卷證壓縮存放與凍結排除卷證/正確性-sonnet` 還在,等編排者用字面指令刪。

被審 repo 的 `git status` 顯示 `docs/.governance-log.jsonl` 有修改,我沒有動它,應該是編排者派工時寫入的。

最高等級:clean
