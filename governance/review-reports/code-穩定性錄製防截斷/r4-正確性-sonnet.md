severity: clean

這一輪沒有 finding。我走了修補處的每條路徑,沒找到會壞的輸入。
本報告與上一版內容和 severity 相同,只補了引句行。

**已驗正向主張(同一案例,兩版對照)**

我沒有另跑修前版本。「修前」欄直接取自 `r4-behavior-cases.json` 的作者記錄,我沒有獨立驗證。修後欄是我在修後工作樹 ac08423b 自己跑的。

- **C1 清理舊錄製檔(對應 G1 repair)**
  - claim:開跑時只刪超過 7 天、且沒有收據指著的 `cycle.pftrace`。
  - input:`_ms_prune_cases_age_and_refs` 等三組造的 run 目錄。
  - expected:出處是計劃條款 S9;同函式其餘斷言就是預期值。
  - 修前:作者記錄為紅,因為 `prune_old_artifacts` 不存在。
  - 修後:我跑 `python3.14 scripts/test_lumos.py -k android_memstab_cycle_trace_prune`,40 條全過。
  - 我追了程式的路徑,都符合預期:
    - 收據的 `path` 是相對路徑,用 `os.path.join(root, ...)` 接,跟 `android-receipt-rerun.sh` 的讀法一致。
    - 空字串的 `path` 會讓整個 root 都算被指著,只會少刪,不會多刪。
    - 兩邊都先 `realpath` 再比,所以 macOS 的 `/tmp` 與 `/private/tmp` 不會比錯。
    - 比對用 `r + os.sep` 開頭判斷,`run` 不會誤保護 `run2`。
    - manifest 的 `artifacts` 項目不是字典、`path` 型別錯、檔頭帶 BOM,各由 `TypeError`、`LookupError`、`utf-8-sig` 接住,結果是回 None,這次不刪。
  - attribution:有證據的修復效果。
  - file: `scripts/templates/android-stability-collect.sh:149`
  引句:「if refs is not None and not any(real == r or real.startswith(r + os.sep) for r in refs):」
  引句:「收據 manifest 的 artifacts 指著的路徑(實際路徑,收據靠它重跑)。有一份 manifest 讀不了回 None:判不出誰被指著。」

- **C2 拉檔被中斷(對應 G3 repair)**
  - claim:拉檔途中 `KeyboardInterrupt` 或 `Terminated` 時,例外照樣往上丟,本機半截檔刪掉,裝置端設定與錄製檔照刪,本機那個名字是捷徑時不刪。
  - input:`adb` 假實作在 pull 時寫入 "half" 後丟出中斷例外。
  - expected:出處是計劃條款 S4。
  - 修前:作者記錄為紅,兩種中斷都留下半截檔。
  - 修後:我跑 `-k android_memstab_trace_pull`,15 條全過。
  - 程式碼確認:內層 `finally` 在 `ok` 為假時刪本機檔,外層 `finally` 刪裝置端,捷徑被 `islink` 擋掉。
  - attribution:有證據的修復效果。
  - file: `scripts/templates/android-stability-collect.sh:400`
  引句:「if not ok and os.path.isfile(local) and not os.path.islink(local):」
  引句:「拉到一半逾時、斷線或被中斷(Ctrl-C、SIGTERM 照樣往上丟):半截檔不留(量測那段可能近 GB)」

- **C3 提早結束的原因提裝置空間(對應 G2 repair)**
  - claim:量測那段的原因另提儲存空間不夠,heapprofd 那段不提。
  - input:`file_cap` 為真與為假各一次。
  - expected:出處是計劃條款 S3、S8。
  - 修前:作者記錄為紅 1 條。
  - 修後:我跑 `-k android_memstab_collect_record_alive`,11 條全過。
  - 程式碼的分支與測試字串吻合。
  - attribution:有證據的修復效果。
  - file: `scripts/templates/android-stability-collect.sh:393`
  引句:「或裝置儲存空間不夠寫錄製檔(邊錄邊寫檔,先看 adb shell df /data)」

- **preserve**
  - 超過 7 天的 `heap-*.pftrace` 照刪,捷徑與目錄不刪。
  - 程式只是把四個條件前移並用 `continue`,行為相同。
  - 測試 `t_android_memstab_collect_test_data_gate` 作者記錄為前綠後綠。
  - 我沒重跑這支,也沒跑信號類的 `collect_signals`、`collect_interrupt_windows`,作者記錄是前後各 27、10 條全綠。
  - 結論:未獨立驗證,只看程式未發現矛盾。
  - file: `scripts/templates/android-stability-collect.sh:176`
  引句:「if os.path.islink(fp) or not os.path.isfile(fp) or os.path.getmtime(fp) >= cutoff:」

**三問回答**

1. 原問題的修復效果:上面 C1 到 C3 有行為證據(新測試全過)。修前的紅是作者記錄,我沒自己重跑。
2. 修補處的正常、錯誤與相鄰路徑:
   - 拉檔成功時回傳的檔留著。
   - 逾時或 rc 非 0 時刪半截檔並回「拉不回」,`finally` 照收裝置端。
   - 相鄰的 `pull_timeout`、`file_cap` 參數沒被改動。
   - `prune_old_artifacts` 在 `main()` 只呼叫一次,修前的 `prune_old_snapshots` 已無殘留呼叫(grep 確認)。
3. 新發現:無。同一案例在修前修後的差異無須比對。

**manifest 9 條**
我只看修補差異部分。這部分沒有真隱患。併發類題目依指示判誤報。

**圖譜鏡頭**
LUMOS-LENS 沒附固定席節點,無須逐條答。

**角色鏡頭(只改收集腳本與測試,沒有端點、沒有對外 API 欄位)**
- be-api-compat:舊收據的 manifest 讀不了時,結果只是這次不刪錄製檔,沒有舊讀者讀不懂的新欄位。
  引句:「判不出誰被指著就這次不刪」
- be-authz:沒有新增或改動端點。`receipt_refs` 與清理函式只動本機專案目錄底下的檔案。
  引句:「有一份 manifest 讀不了回 None」

**未驗範圍(判不出,不寫成無回歸)**
- 我沒有自己建修前 worktree 重跑修前紅。
- 我沒有跑全套測試,也沒有真機或 Perfetto 的行為。
- 本輪沒審 stat 列與 cycle 列的排序、`loss_reason` 切欄、`write_into_file` 的語意。這些在修補差異外,也沒有被這次修補碰到。

**觀察(不算 finding)**
- 超過 7 天、沒收據、`frozen` 沒過而仍待 triage 的 run,其 `cycle.pftrace` 會被刪。
- 這是計劃條款 S9 與 r3 席已定的取捨,reference.md 已寫明,所以不算違反。

我另外用 3.14 對 10 萬層巢狀的 manifest 做了 `json.load`,沒有丟出例外。`receipt_refs` 沒接 `RecursionError`,但這在該版本下沒有實際發生。

臨時目錄 `/tmp/lumos-seat-work/code-穩定性錄製防截斷/正確性-sonnet` 已刪。
