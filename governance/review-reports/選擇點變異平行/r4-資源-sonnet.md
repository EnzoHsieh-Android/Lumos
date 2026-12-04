severity: major

## R1 停止檔只在「配方之間」被看到,準備階段的合批編譯與覆蓋分析不看停止檔,「只對主程序喊停」的最壞等待比表上寫的長很多
severity: major
blocking: 是

照字面實作時,子程序的停止檔判斷只接在 `_ChoiceKillRun.stop` 上。它在 `hk.between` 和 `_kill_measure_singles` 每支基準之前被呼叫。準備物件(合批編譯、覆蓋基準、覆蓋分析)和合併快篩不同,它們的程序只靠第一個訊號的回呼 `_KillPrep.on_signal` 設起 `prep.interrupted` 才會被當場收。停止檔只會讓 `stop()` 回真,碰不到 `prep.interrupted` 和 `mg.interrupted`。

實查程式碼:
- file: `scripts/lumos:30041-30048` `_KillCompile.compile` 只看 `self.prep.interrupted`。
- file: `scripts/lumos:30093-30100` 合批編譯在 `_CHOICE_COMPILE_BATCHES` 批之間不看 `should_stop`。
- file: `scripts/lumos:29905` 覆蓋分析的 `_kill_run(acmd, ..., merge=self)` 也只靠 `interrupted`。
- file: `scripts/lumos:80686`、`scripts/lumos:29917` 預設總時限 1800 秒,編譯預算是它的 0.25,也就是 450 秒。
- file: `scripts/lumos:81512` 冷分析上限 = `max(60, n×0.5)` 再加 `max(600, floor)`,最多約 11 分鐘以上。

失敗場景:
- 兩份剛開出來,第一次檢查(進 `cmd_guard_kill` 之前)已通過,開始做合批編譯與覆蓋分析。
- 這時只對主程序送一次 SIGTERM(對話工具逾時),或主程序出錯,主程序建了停止檔。
- 單份遇到同樣情況,第一個訊號會當場收掉這些呼叫。
- 平行時,這些呼叫沒人收,要等整個準備階段做完(編譯最多約 450 秒不被打斷,加冷分析約 11 分鐘),到第一個配方之間才看到停止檔。
- 兩份剛開出來時,正好都在這個階段。

這違反了計劃自己的承諾:
- S35 寫「在下一個配方之間看到停止檔而停」。
- S10 寫「已開的各份 應 沒收到任何訊號而在下一個配方之間停下」。
- 最壞等待表只算「那條配方或那次合併快篩」,漏掉準備階段。主程序出錯收尾又是「不設期限等」,所以這段等待會直接拖長出錯收尾。

建議改法:
- 子程序模式下,開一條 daemon 監看執行緒,每約 1 秒看一次停止檔。
- 看到就走跟第一個訊號回呼同一支 `self._on_first()`,也就是 `merge.on_signal` 加 `prep.on_signal`,再設 `st.got` 等價的旗標。
- 這樣停止檔路徑和訊號路徑收尾一致,合併快篩也能當場收。
- 〈代價〉裡「合併快篩不會當場收」和「兩種等待多一次合併快篩」可以一併撤掉。
- 若不做,就把準備階段(編譯預算與冷分析上限)寫進最壞等待表,並把 S35、S10 的「配方之間」改成實際的停點。

引句:「最慢那份正在跑的那條配方或那次合併快篩跑完」

## R2 子程序被 SIGKILL 後,測試程序「跑到 `_kill_run` 的逾時才結束」不成立,逾時機制跟著子程序一起死了
severity: major
blocking: 是

〈不做〉、〈天花板〉、〈範圍〉6 都把子程序被 SIGKILL 的殘留說成有上界:測試程序最慢到 `_kill_run` 的逾時,所以「跟單份一樣」可以接受。這個上界不存在。
- file: `scripts/lumos:28900-28945` `_kill_run` 的逾時是 `proc.communicate(timeout=timeout)`,由子程序自己在等,逾時才砍群組。
- 子程序一死,沒人計時,測試程序(自己的 session)會一直跑到自然結束。

實驗(臨時目錄,已清):
- 用 importlib 載入 `scripts/lumos`,子程序呼叫 `_kill_run("sleep 22.7", cwd, 3.0)`。
- 父程序用 `Popen.kill()` 送 SIGKILL 給那個子程序。
- 結果:`sleep 22.7` 變成 ppid=1 的孤兒,在逾時 3 秒後仍活著,存活了 10 秒以上,到自己跑完才結束。
- 真正的 Gradle 測試掛住(死鎖、等外部資源)就永遠不會結束。

這在平行下比單份更容易發生:
- `reap()` 最後的退路是 `_kill_proc_group(proc)`。子程序 `start_new_session=False`,`killpg` 找不到群組就退回 `proc.kill()`,也就是直接 SIGKILL 整份。
- 同一路徑還包括「某份被 SIGKILL」,例如記憶體吃緊時被 OOM。
- 每份各留 1 個以上的 Gradle 測試程序群組,殘留是 N 倍,而且無上界,不是計劃宣稱的「到逾時為止」。
- 工作樹要等一天後的清殘骸。

建議改法(擇一):
- `_kill_run` 開的命令前面加獨立的看門狗,例如用 `timeout -k` 包住 run_cmd,或讓測試程序旁邊多一個 `sleep T; kill -9 -$$` 的 shell 側車,讓逾時不依賴父程序活著。
- 或把〈不做〉、〈天花板〉改成誠實的說法:孤兒測試程序無上界。再讓 `reap` 先建停止檔、等一個期限,最後才 SIGKILL。

引句:「子程序被 SIGKILL 或當掉時,測試程序跑到 `_kill_run` 的逾時才結束、工作樹等一天後的清殘骸」

## R3 主程序被 SIGKILL 時沒有人建停止檔,「看到停止檔」那半句不成立,子程序只靠下一次印字時的管線斷裂才停
severity: minor
blocking: 否

停止檔只由主程序的第一個訊號回呼建立。SIGKILL 不會觸發回呼,所以〈實務隱患〉裡「暫存資料夾沒被刪」描述的是一個從沒建出來的檔。實際停止靠的是子程序下次印字時管線斷掉。
- file: `scripts/lumos:82040-82052`、`scripts/lumos:81894` `finish` 只在每個壞法判完才 `print(..., file=self.out)`。
- 在合批編譯、覆蓋分析或一次合併快篩(約 2.5–5 分鐘)進行中,子程序不印字,所以不會停。
- 加上 R1 的準備階段,可能多跑到十幾分鐘。

建議改法:
- 把這句改成「SIGKILL 時沒有停止檔,子程序靠 BrokenPipe 在下一個判完的壞法才停」。
- 配合 R1 的監看執行緒,也可順便檢查 `os.getppid()` 是否變成 1,主程序死了就走停止收尾。

引句:「子程序照樣在下一個配方之間看到停止檔(暫存資料夾沒被刪)或照自己收到的訊號停」

最嚴重 severity:major;blocking 共 2 條
