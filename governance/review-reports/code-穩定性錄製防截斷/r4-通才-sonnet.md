severity: minor

本報告只審第 4 輪修補在收集腳本上的部分,沒有審整份 r4 差異。未審範圍見最後。

## Findings

### F1
severity: minor
blocking: 否
引句:「        except (OSError, ValueError, LookupError, TypeError):」
file: `/Users/enzo/harness/lumos-android-cli/scripts/templates/android-stability-collect.sh:159`(`receipt_refs` 的 `json.load` 與其 except)

失敗場景:
- 收據 manifest 是極深巢狀的 JSON(約 20 萬層)時,`json.load` 丟出 `RecursionError`。它不屬於 `OSError`、`ValueError`、`LookupError`、`TypeError`,所以沒被接住。
- 例外一路飛出 `main()` 的 `prune_old_artifacts()`。這行在 `try` 之前,收集腳本整支以 traceback 結束,沒有印「擋下:」也沒有回碼 2。
- 計劃 S9 與腳本標頭的合約是「manifest 讀不了就這次不刪」,這裡卻變成整支收集腳本跑不起來,直到有人手動刪掉那份 manifest。
- 全域規則「修完對深層巢狀輸入跑一次檢查」(`/Users/enzo/.claude/CLAUDE.md` 的〈修審查發現〉)在這裡沒做到。壞 JSON、缺欄位、非 UTF-8 等形狀都測了,深巢狀沒測。
- 發生機率很低:收據是工具自己寫的,不會有這種深度。

最小重現(兩版同一案例):
1. 用 `git show <版本>:scripts/templates/android-stability-collect.sh` 取出內嵌 Python,exec 後呼叫 prune 函式。
2. 專案根放一個 8 天前的 `.lumos/artifacts/android/old/cycle.pftrace`。
3. 放一份 `.lumos/receipts/bad/manifest.json`,內容是 200000 個 `[` 加 200000 個 `]`。

結果:
- 修前 1a25843f(`prune_old_snapshots`):`ok; cycle exists: True`。
- 修後 ac08423b(`prune_old_artifacts`):`RAISED RecursionError`。

歸因:有證據的修復回歸。修前根本不讀 manifest,修後才有這條路徑。

### F2
severity: minor
blocking: 否
引句:「與超過 7 天、沒有任何收據 `manifest.json` 的 `artifacts` 路徑指著的 `cycle.pftrace`」
file: `skills/lumos-android-evidence/reference.md:121`(更新後的保留規則,在凍結快照內)
file: `skills/lumos-android-evidence/SKILL.md:145`(佐證:這行沒被這次改動碰到)

失敗場景:
- reference.md 更新後的保留規則是:開跑時除了超過 7 天的 `heap-*.pftrace`,也會刪沒收據指著的 `cycle.pftrace`。
- SKILL.md 第 145 行同時還寫著「7 天自動刪只認 heap-*.pftrace,這個目錄要自己刪」。「只認」暗示 `cycle.pftrace` 不被自動刪,跟 reference 內部不一致。
- 該句的語境是 `heap-profile-<名>/` 目錄,那個目錄確實不被自動刪,所以照做不會出錯,只是措辭過期。

歸因:有證據的修復回歸。修前這句為真,修後 reference 與別處都改了,只漏了這一句。我沒另跑兩版命令比對。

## pitfalls manifest 9 條

- **C901 `t_android_memstab_trace_pull_long_timeout`、C901 `t_android_memstab_cycle_trace_prune`:誤報。** 這兩支在 ac08423b 已拆成小函式。
  - 命令:`ruff check --select C901,B023 --config 'lint.mccabe.max-complexity=10' --output-format concise scripts/test_lumos.py`,只看 19000 到 19700 行。
  - 結果:該區間 0 筆。
- **B023(`shells`、`cmds` 兩條):誤報。** 現碼已用預設參數綁定(`exc=exc`、`shells=shells`、`cmds=cmds`),同一命令 0 筆。
- **`open(` 兩條(`collect.sh:159`、`:374`):誤報。**
  - 159 行是 `with open(...)`。
  - 374 行是 `open(local, "w").write(c)`。在 CPython(這支腳本只跑 python3)下用完立即關檔,之後才 `adb push`。
  - 這行修前修後都存在,不是這次引入。
- **SQL 三條(`cycle.sql` 的 55 與 57 行、`native.sql` 的 94 行):誤報。** 都是 `UNION ALL` 裡對 `stats` 的單次聚合,不在迴圈內,沒有 N+1。另外驗過 `ftrace_cpu_overrun_delta`、`traced_buf_chunks_overwritten`、`traced_buf_chunks_discarded` 三個 stats 名字在 perfetto v58 的 trace_processor 二進位裡都存在。

## 修補三問

1. **原問題的修復效果:**
   - claim:舊錄製檔會被清理,且被收據指著的不刪。
   - 案例來源:r4-behavior-cases.json G1(只當待驗範圍,我自己重跑)。
   - 命令:`python3.14 scripts/test_lumos.py -k android_memstab_cycle_trace_prune`,結果 40 passed、0 failed(ac08423b)。
   - 修前版本沒有 `prune_old_artifacts`,我用同一個驅動腳本跑 1a25843f 的 `prune_old_snapshots`:8 天前、沒收據的 `cycle.pftrace` 不會被刪(`cycle exists: True`)。
   - comparison:修前不刪、修後在測試涵蓋的形狀下會刪,方向符合 S9。
   - 同樣用既有測試驗過:
     - 拉檔中斷(KeyboardInterrupt 與 Terminated)後,例外往上丟、半截檔刪、裝置端 `rm -f` 照跑、捷徑不動。命令 `-k android_memstab_trace_pull`,15 passed。
     - 原生那段不提「空間」。命令 `-k android_native_stop_short`,5 passed。
   - 另外讀過程式:`stop_record` 在 `stop_listening` 已把訊號設為忽略的狀態下才進 `finally`,所以不會被第二個訊號打斷。
2. **修補處的正常、錯誤與相鄰呼叫路徑:**
   - 讀過 `receipt_refs` 與 `android-receipt-rerun.sh`:兩邊都用 `man['artifacts'][*]['path']` 並以專案根為底拼路徑,格式一致。
   - 路徑比較的邊界(`real == r` 或 `startswith(r + os.sep)`)能分開 `run` 與 `run2`,並由測試涵蓋。
   - 原生那段 `heap-native.pftrace` 本來就落在 `heap-*.pftrace` 規則,沒被新分支影響。
   - 僅有 F1 一個缺口。
3. **新發現的同一案例修前修後:** F1 已列,修前 ok、修後 RecursionError。F2 是文字不一致,沒有執行行為差異。

## 圖譜鏡頭

- 這次派工的 hook 沒附固定席節點(`LUMOS-LENS: 這次沒附固定席節點`),也沒有「帶殘留」徽章或新增殘留段。所以沒有可逐條判的圖譜節點,也沒有殘留問答需要確認有沒有重問。
- 派工尾端要我檢查的 `.warming` 鎖檔,在 `/Users/enzo/.cache/lumos/dispatch-lens/e54fd1244ee3…json.warming` 讀取時已不存在,我沒動任何東西。

## 未驗範圍

- 我沒跑全套測試,只跑了上述三個關鍵字子集。
- 我沒對 `stability.json` 與 `cycle.sql` 的其他呼叫端(收據重跑腳本對 cycle.sql 的使用、macrobench 判定)做修前修後比對。
- 筆記部分(docs patch)只用 grep 查了 `prune_old_snapshots` 殘留與「只認 heap」字樣,沒逐篇讀。
- 沒做突變測試。從讀測試看,把 manifest 的 `utf-8-sig` 改成 `utf-8` 可能沒有測試翻紅(BOM manifest 沒被測)。方向是保守的,只會變成永遠不刪,所以不列為 finding。
- 我的臨時目錄已用編排者給的字面指令刪除。
