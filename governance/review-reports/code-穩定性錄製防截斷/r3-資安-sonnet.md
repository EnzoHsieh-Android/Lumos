severity: clean

我先回報鎖的狀態:你要我檢查的 `.warming` 鎖在 `/Users/enzo/.cache/lumos/dispatch-lens/` 下已不存在(ls 與 cat 都回 No such file),所以沒有刪任何東西。這輪我沒開臨時目錄或 worktree,也就沒有東西要刪。

審的是 `r3-snapshot.patch`,範圍含 collect.sh、兩支 SQL、record.pbtxt、test_lumos.py、筆記與 skill 文件;`r3-repair.patch` 的修補處也一併看過。

**逐類結論**

1. 提示注入:已看,無。trace_processor 的統計名在 `loss_reason` 裡被 hex 解碼,截成 300 字後只進 stability.json 的失敗原因和 stderr。它不進任何派工詞、hook 附加段或給 AI 的指令。
   引句:「lost = [f"{bytes.fromhex(c[1]).decode('utf-8', 'replace')}={int(c[width - 1])}" for c in rows if c[0] == "stat" and len(c) == width]」

2. 讀寫與執行越界:已看,無。
   - 新插進 pbtxt 的 `__MAX_FILE_BYTES__` 只由 `record_file_cap` 回傳的整數換入,不含外來字串。
   - 遠端路徑只由 `prefix` 和 `run_id` 組成,`run_id` 有 `[A-Za-z0-9._-]+` 把關。
   - 拿掉新欄位重開時,只過濾設定檔文字、不碰 shell。
   - 拉檔失敗後只刪 `run_dir` 底下 `local` 這份半截檔,且先確認它不是捷徑(`not os.path.islink(local)`)。
   - 新增內容沒有密鑰、信箱,也沒有可被環境變數覆蓋的下載網址;文件裡的外部網址都是官方文件連結,沒有被執行。
   引句:「if os.path.isfile(local) and not os.path.islink(local):   # 拉到一半逾時或斷線:半截檔不留(量測那段可能近 GB)」

3. 非刻意、一步就能繞過的守衛:已看,無。
   - `loss_reason` 遇到壞掉的 hex 或數字會丟 `ValueError`,兩支查詢都接住並改判 failed。壞資料不會讓判定被默默放過,收集腳本也不會崩潰。
   - `start_record` 回傳碼為 None(逾時)時直接 break,不再重開;這是失敗時回報,不是放行。
   - `stop_record` 在 `alive is None` 或錄製提早結束時回 None,追蹤檔不被採用。
   引句:「        return None, "量測查詢的輸出看不懂(hex 或數字格式不對)"」

**三問(只就資安面)**
- 原問題的修復效果:未判定。我沒有跑兩版比對,這輪只做了靜態讀碼,資安面沒有可利用的新路徑。
- 修補處的正常、錯誤與相鄰路徑:靜態讀碼下仍成立。逾時、非 0、成功三條路徑各自回傳明確,沒有走到未驗證的 shell 插值。
- 同一案例在修前、修後的結果:無新發現,所以沒有可比對的案例。

**未驗範圍**
- 沒有執行 `r3-behavior-cases.json` 的案例,也沒跑修前版本。
- `pkg`(套件名)進 shell 與 pbtxt 的驗證在 `lumos macrobench --check-config`,不在本 diff 內,我沒有逐行核對。
