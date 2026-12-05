severity: minor

這輪改動(prune_old_artifacts、receipt_refs、stop_record 的 try/finally)的主路徑我走過、都成立。只找到一條 minor。

**F1**
severity: minor
blocking: 否
引句:「except (OSError, ValueError, LookupError, TypeError):」
file: `scripts/templates/android-stability-collect.sh:162`(receipt_refs 的 except),呼叫點 `scripts/templates/android-stability-collect.sh:744`(prune_old_artifacts()在 try 之外)
失敗場景:某份收據 manifest.json 是超深巢狀 JSON,例如 20 萬個 `[`,而且舊 run 有超過 7 天的 cycle.pftrace。
- `json.load` 丟出 RecursionError,它是 RuntimeError,不在上面的 except 元組裡,所以 receipt_refs 回不了 None。
- 例外一路飛出 prune_old_artifacts。它在 main 的 try 之外,所以整支收集腳本在開跑前帶 traceback 崩掉。
- 設計說的是「manifest 讀不了就這次不刪錄製檔」,這裡卻變成整支腳本崩掉。
- 崩在 prune 時還沒開任何錄製,所以沒有裝置端殘留。
- 修前版本沒有讀 manifest,同一份 manifest 不會讓收集腳本崩。
- 現有測試涵蓋 `{`、`[1]`、不是 UTF-8、`chmod 0` 這幾種壞法,沒有超深巢狀。

最小重現:
- 在臨時專案放 `.lumos/receipts/bad/manifest.json`,內容是 `"["*200000`。
- 再放一份 9 天前的 `.lumos/artifacts/android/old/cycle.pftrace`。
- 載入收集腳本命名空間後呼叫 `prune_old_artifacts()`。

輸出:`RAISED RecursionError`。

歸因:有證據的修復回歸。修後版本實測會崩;修前版本 prune 不讀 manifest,從程式碼看沒有這個路徑。我沒有另外跑修前版本,所以這條不是兩版對跑。

## 已驗的正向主張(同一案例證據)

**主張 A:拉檔被 Ctrl-C 或 SIGTERM 打斷時,本機半截檔會刪**
- 輸入:`adb pull` 途中被中斷。
- 預期:`run()` 的 `except BaseException` 先整組殺掉 adb 子程序,再往上丟;`stop_record` 的 finally 刪半截檔;外層 finally 的 `rm -f` 刪裝置端檔;main 的 cleanup 再呼叫 `abort_record`,重複刪不會壞(冪等)。
- 查證:我讀了 `scripts/templates/android-stability-collect.sh:399-427` 與 `run()` 的程式碼。也讀了測試 `_ms_pull_interrupted_cases`:它對 `KeyboardInterrupt` 和 `Terminated` 各斷言例外往上丟、半截檔被刪、裝置端 rm 有跑、捷徑不刪。
- 修前:拉檔只在 rc 不為 0 時才刪半截檔,中斷時不會刪。我只讀了差異裡被移除的行,沒有在修前 worktree 跑。
- 結果:成立,修前是否紅未實跑,標未判定。

**主張 B:收據被指著的 cycle.pftrace 不刪**
- 輸入:收據用相對路徑、絕對路徑、指到 run 目錄、結尾帶斜線、指到檔,各一份。
- 預期:收據路徑的解析方式跟 `scripts/templates/android-receipt-rerun.sh:14-16` 一樣(`PROJECT_ROOT` 加 `a['path']`),所以被重跑指著的檔等於被 prune 保護的檔。
- 查證:我讀了 receipt_refs、prune 的 `real == r or real.startswith(r + os.sep)`,以及測試 `_ms_prune_cases_age_and_refs`。測試涵蓋名字開頭相同的 run2 不受保護。
- 結果:成立(讀程式與測試,沒跑完整測試)。

**主張 C:捷徑與目錄同名不被誤刪**
- 輸入:cycle.pftrace 是捷徑,或同名的是目錄。
- 預期:`os.path.islink`、`not isfile` 先 continue,不刪。
- 結果:程式讀過成立。

## 三問

1. **原問題修復效果**
   - 修好的部分:cycle.pftrace 以前永遠不刪、一份可達 GB,現在超過 7 天且沒有收據指著就刪;拉檔被中斷也會刪半截檔;空間不足的原因會提到。
   - 這是讀碼加讀測試的結論,我沒有對修前 worktree 跑配對案例,也沒有讀 `r4-behavior-cases.json` 的內容,所以 repair 與 preserve 兩種結果都標未判定。

2. **修補處的正常、錯誤與相鄰路徑**
   - 成功拉檔:`ok` 為真時 finally 不刪。
   - rc 為 None 或非 0:會刪,回 `(None, "拉不回追蹤檔")`。
   - 原生那段傳 `file_cap=False`:原因字串不提檔案上限與空間。
   - 例外相鄰路徑:只有 F1 一條。manifest 欄位型別壞掉、null byte、不是 UTF-8、無權限這幾種,except 元組都接得住。

3. **新發現的同一案例在修前、修後**
   - F1:修後 RecursionError;修前沒有讀 manifest 的路徑,未實跑。

## 其他鏡頭

- 子程序與裝置錄製:拉檔中斷、逾時、例外,裝置端都由 `stop_record` 的外層 finally 加 main 的 cleanup 雙層收掉,沒找到殘留。
- STOP_WAIT 30 秒、1GiB 大檔最後一次寫出的時間、裝置儲存空間不足時 perfetto 的行為、無線 adb 拉 1GiB 的實際耗時,這些我都沒有實測,標未判定。
- 拉檔預算 T_LONG 1800 秒的壞情況:拉不動時是 `adb` 逾時、整組被殺,最長卡 1800 秒。這是設計值,不是新引入。
- 主機大檔:prune 只清超過 7 天、沒有收據指著的 cycle.pftrace。有收據指著的檔永遠保留,是設計。
- 測試品質:拿掉 finally、拿掉 `os.sep`、拿掉「manifest 壞就不刪」這幾種改壞,對應斷言都會紅,不算漏。F1 的超深巢狀 JSON 是唯一我找到的缺口。

## pitfalls manifest 判定(9 條)

- ruff C901/B023 四條(`scripts/test_lumos.py` 19149、19215、19232、19424):誤報。差異已把過長的測試拆開、補了 `cmds=cmds` 這類預設參數綁定,我用 ruff 對該行號範圍重查沒有再命中。ruff 另有整份檔 113 條 B023/C901 是別處的既有問題,與本差異無關,本機跑法與專案設定可能不同。
- `open(` 159:誤報,它是 `with open(...)`。
- `open(` 374:誤報,`open(local, "w").write(c)` 沒用 with,CPython 會立即關。非必要行為,不算隱患。
- SQL N+1 三條(cycle.sql 55、57,native.sql 94):誤報,SQL 不在迴圈裡。

## 圖譜鏡頭

固定席節點備援段沒有附(鏡頭計算超時),沒有可逐條答的合約。我看這份 diff 沒有改動任何對外合約:回傳碼約定、錄製檔命名、`stability.json` 欄位都沒動。

## 臨時目錄

已跑 `rm -rf /tmp/lumos-seat-work/code-穩定性錄製防截斷/資源-sonnet`。
