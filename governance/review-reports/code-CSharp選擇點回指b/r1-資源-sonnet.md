severity: minor

我沒有讀到 manifest 檔本身。審查席的暫存處擋讀,所以我另跑 `lumos pitfalls --diff 46bc14c54..07e659930` 取同一份檔案 handle 提示。固定席筆記:`lumos impact --diff` 在 120 秒內算不完,我停掉了它,派工詞也寫「這次沒附固定席節點」,所以圖譜鏡頭沒有逐條答。

**finding 1:暖身、基準、壞法三次 `dotnet test` 之間沒有停止檢查**
- 情境:大方案冷建置,暖身要好幾分鐘。使用者在暖身中按第一次 Ctrl-C。choice-kill 路徑的 `st.defer = True`,所以第一個訊號只記下、不收程序。
- 走到哪裡:`_ChoiceCsRun.baseline` 的暖身(`self.run`)一結束,就直接跑基準那一次。之後 `cmd_guard_kill` 又套壞法再跑一次 `cr.run`。`should_stop` 只在配方之間由 `hk.between()` 叫。所以 C# 要等暖身加基準加壞法三次 dotnet(各自上限 600 秒以上),Kotlin 只要等兩次。
- 重現:我造了一個假的 `_kill_run`,讓 `hk.should_stop` 一開始就回真,再呼叫 `_ChoiceCsRun("csharp").baseline("x", ".", 600.0, hk)`。結果是 `dotnet runs after stop flag already true: 2 should_stop calls: 0`,表示暖身和基準都照跑,一次停止檢查都沒叫。
- 沒有吞後續訊號:第二個訊號在 `_on` 裡走 `_situation_rule_force_exit`,會收 `_KILL_RUN_LIVE` 的程序群組。這條沒問題。

severity: minor
blocking: 否
引句:「暖身或基準被期限壓小的上限截斷 → 記成沒跑(_choice_cs_halt)。」
file: `scripts/lumos:29823`

**finding 2:壞法逾時取暖身耗時,暖身含冷還原,會讓卡死的壞法吃掉大部分總時限**
- 情境:暖身是冷建置,耗時 540 秒,其中大半是套件還原。壞法把迴圈計數 `i++` 改成 `i--`,造成無窮迴圈,這種壞法很常見。
- 走到哪裡:`_choice_cs_mut_timeout` 算出 `max(基準×5, 下限, 暖身)`,每個卡死的壞法就等滿 540 秒,才記成 `timed_out_weak`。預設總時限是 1800 秒,3 個這樣的壞法就吃掉三分之二,其餘壞法被期限截斷、記成沒跑。
- 子程序有收乾淨:逾時走 `_kill_proc_group` 用 SIGKILL 殺整組,`finally` 刪結果資料夾。問題只在預算,不是殘留。
- 我沒能重現,只是照算式推出來,所以標 ⚠。

severity: minor
blocking: 否
引句:「壞法要重新編譯、基準不用」
file: `scripts/lumos:29773`

**三問其餘各條,走完路徑後判不成 finding**
- **子程序殘留(一)Razor 伺服器**:Razor 的建置伺服器預設跟 `UseSharedCompilation` 走。本機 SDK 的 `Sdk.Razor.CurrentVersion.targets:310` 寫 `UseRazorBuildServer = $(UseSharedCompilation)`,環境變數設 false 就一起關掉,所以正常結束後不會留常駐伺服器。
- **子程序殘留(二)Ctrl-C 與例外**:`_kill_run` 收了 `KeyboardInterrupt` 和逾時,`ChoiceCsRun.run` 的 `finally` 刪結果資料夾,這兩條都有蓋到。
- **子程序殘留(三)強制結束**:第二個訊號 `os._exit` 時,`lumos-trx-*` 留在隔離工作樹上層的 `lumos-kill-*` 暫存夾裡。choice-kill 帶 `recipes_override`,下次執行會把超過一天的殘骸清掉。
- **子程序殘留(四)ast-grep**:`_choice_sg_run` 每 0.2 秒查一次記憶體。逾時、超過 1GB、例外三條出口都收程序群組,`over` 的情況在 `proc.wait()` 之後才丟例外,不會重複殺。
- **記憶體(一)結果檔**:`_choice_trx_read` 對單檔 8MB、合計 64MB 設上限,DTD 當場拒收。我用 Python 3.14 試過十億笑聲的 DTD 會被拒,也試過 300 萬層巢狀,0.25 秒就被拒絕。
- **記憶體(二)輸出整份讀入**:`_kill_run` 把整份輸出讀進記憶體再截 256KB,這是原有行為,這次沒惡化。

**manifest 4 條「檔案 handle 有沒有 with/確定 close?」**

| 位置 | 判定 | 理由 |
|---|---|---|
| `scripts/lumos:28386` | 誤報 | 在 `_kill_src_read`,是 `with open(path, "rb") as fh` |
| `scripts/lumos:28397` | 誤報 | 在 `_kill_src_write`,是 `with open(path, "wb") as fh` |
| `scripts/lumos:31054` | 誤報 | 還原路徑裡的 `with open(t, "wb") as fh` |
| `scripts/lumos:83051` | 誤報 | `_choice_sg_rss` 的 `with open(f"/proc/{...}/statm") as f` |

**本案特定鏡頭**:中斷是兩段式,第二個訊號沒被吞。結果資料夾在正常、逾時、例外、中斷四條出口都刪;強制結束那條留給一天後的殘骸清理。我只讀了測試,沒跑。`scripts/test_lumos.py:165808` 往後那段的結果資料夾測試,是用假的 `_kill_run` 驗刪除。真實子程序的程序群組收掉,只有 `scripts/test_lumos.py:138000` 那組 `_kill_run` 測試蓋到。

我的臨時目錄已刪。

最高嚴重度：minor
