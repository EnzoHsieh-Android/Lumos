severity: major

F1
severity: major
blocking: 是
引句:「有一份 manifest 讀不了回 None:判不出誰被指著。」
file:line: `scripts/templates/android-stability-collect.sh` 的 `receipt_refs`(diff 第 59-75 行;`os.path.isfile(m)` 與 `os.listdir(base)`)
失敗場景:
- `.lumos/receipts/r1/` 目錄沒有進入權限(例如 root 或 docker 建的目錄、chmod 000),它的 manifest.json 指著 `.lumos/artifacts/android/old/cycle.pftrace`。
- `os.path.isfile(m)` 在權限被拒時回 False,所以 `receipt_refs` 當成「沒有 manifest」直接 `continue`。
- 結果是 `refs` 是空集合、不是 None,超過 7 天的 `cycle.pftrace` 被 `os.unlink`。收據重跑要用的追蹤檔就這樣被刪掉。
- 這違反修補自己宣稱的合約「判不出誰被指著就這次不刪」。
- 測試只涵蓋 manifest.json 這支檔本身 chmod 0,沒涵蓋收據目錄不可進入。
歸因:有證據的修復回歸。
- 修前 1a25843f 的 `prune_old_snapshots` 只刪 `heap-*.pftrace`,不會刪 `cycle.pftrace`。
- 修後 ac08423b 的重現輸出是 `locked_dir: exists after: False`。
- 重現方式:把 ac08423b 的 `receipt_refs` 與 `prune_old_artifacts` 用 `git show` 取出後 `exec`,造 9 天前的 `cycle.pftrace` 加 chmod 0 的收據目錄,再呼叫 `prune_old_artifacts()`。
- 修前版本在同一個輸入下檔案留著。
- 這一點是我讀碼加重現得出,沒另外跑修前版本的 `prune_old_snapshots`。

F2
severity: minor
blocking: 否
引句:「except (OSError, ValueError, LookupError, TypeError):」
file:line: `scripts/templates/android-stability-collect.sh` 的 `receipt_refs`(diff 第 65、69-74 行)
失敗場景:
- 例外只包了「開檔與解析單一 manifest」那一段。
- `.lumos/receipts` 目錄本身不可讀時,`os.listdir(base)` 丟出 PermissionError,實測 `locked_base: raised PermissionError`。
- manifest 是深層巢狀 JSON 時(`"["*200000`),`json.load` 丟 RecursionError,不在 except 清單裡,實測 `deep: raised RecursionError`。
- 兩者都從 `main()` 的 `prune_old_artifacts()` 以 traceback 直接崩出,時間點在量測開跑前,沒有「擋下:」訊息、回傳碼不是文件宣稱的 2。
歸因:有證據的修復回歸。修前沒有讀收據,這兩個輸入不會崩;修後崩潰已重現。

manifest 命中逐條判定:
- ruff C901(兩條,測試函式過複雜):誤報。diff 已把函式拆小。
- ruff B023(兩條,迴圈變數沒綁定):誤報。修補已用預設參數綁定(`shells=shells`、`cmds=cmds`、`exc=exc`)。
- collect.sh 第 159、374 行 `open(`:誤報。159 行在 `receipt_refs` 是 `with open`;374 行不是這次新增、是舊程式讀 JSON 的既有寫法。
- SQL 三條 N+1(`android-stability-cycle.sql` 55、57 行與 `android-stability-native.sql` 94 行):誤報。這是 SQL 聚合,不在迴圈裡。

三問:
1. 原問題的修復效果:
   - 原問題是 `cycle.pftrace` 永遠不被刪、拉檔被中斷時留下半截檔。
   - 讀碼並跑自寫的 `exec` 測試,正常路徑成立:收據相對、絕對路徑或指到 run 目錄都能保護檔案,捷徑與同名目錄不刪,6 天內的不刪。
   - 中斷路徑的 try/finally 讀碼成立,斷言在測試裡(`t_android_memstab_trace_pull_long_timeout`)。
   - 我沒有自己跑這支測試,也沒有重跑修前版本。
2. 修補處的正常、錯誤與相鄰呼叫路徑:
   - 收據 manifest 壞掉(壞 JSON、缺欄位、型別錯、非 UTF-8)時回 None 並不刪,這點成立。
   - 收據目錄不可進入、收據根目錄不可讀、深層 JSON 三條不成立,見 F1、F2。
   - 收據重跑腳本 `scripts/templates/android-receipt-rerun.sh` 用 `os.path.join(root, a['path'])` 取檔,與 `receipt_refs` 的取路徑方式一致,相容。
3. 新發現的同一案例在修前與修後各是什麼結果:
   - F1:修前檔案保留(因為根本不刪 `cycle.pftrace`),修後被刪。
   - F2:修前不讀收據、不崩,修後崩。
   - 兩條的 case_source 都是我自造的重現(`h.py`,已隨暫存目錄刪除)。

圖譜鏡頭:LUMOS-LENS 沒附固定席節點,範本 5 的「記憶體與穩定性驗收」類筆記無從逐條對照。這份修補差異宣稱的「判不出就不刪」合約被 F1 破壞,其餘我沒讀到的節點未判定。

未驗範圍:
- SQL 的 stat 列格式、`cycle_numbers` 的 CSV 切欄。這輪修補差異沒動它們,我沒重審。
- macOS 大小寫不敏感檔案系統下 `realpath` 比對收據路徑的行為。
- 全套測試。

我的臨時目錄已用字面指令刪掉。
