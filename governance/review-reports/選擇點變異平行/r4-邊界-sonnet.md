severity: major

## B1 只有停止檔、沒有訊號時,子程序不會記成 interrupted,照字面做會記成時限到
severity: major
blocking: 是

失敗場景:只對主程序送一個 SIGTERM(S35)。主程序建停止檔,子程序沒有收到訊號。

照字面只改 `stop(st)`,現行程式裡「中斷」的判斷全綁在訊號上,停止檔碰不到:
- `file: scripts/lumos:82106` 是 `self.interrupted = bool(st.got)`。子程序沒收過訊號,`st.got` 是空的,`kr.interrupted` 就是 False。
- `file: scripts/lumos:30899` 是 `_CHOICE_MERGE_HALT_SIGNAL if mg.interrupted else _CHOICE_MERGE_HALT_DEADLINE`。`mg.interrupted` 只由第一個訊號的回呼(`on_first`,`scripts/lumos:29745`)設成 True,所以被停止檔停下的合併快篩會記成「時限到」。
- `file: scripts/lumos:83142` 是 `if kr.interrupted:` 的訊息分支。這一支也走不到,印出來的會是「時限到」那套說法。

會踩到的後果:
- 〈範圍〉3 ② 和 S35、S36 要求「記一筆 interrupted 的 run」「各記一筆 interrupted 的 run」。照字面實作,run 那筆的 `interrupted` 是 False,結果檔的 `interrupted` 也是 False。
- 〈範圍〉8 淨秒數的合格條件是「`interrupted` 不是真」。被停止檔砍短、但 `ran ≥ 5` 的批次會被當成合格樣本,拉低「平行批每壞法淨秒數」,直接影響 RETIRE-IF 的判斷。
- 計劃只說「`stop(st)` 多判一件事」,沒有說要同步設 `kr.interrupted`、`mg.interrupted`、`prep.interrupted`。

建議改法:
- 寫明看到停止檔時另設一個旗標,`interrupted = bool(st.got) or 看過停止檔`。
- 另給合併快篩與準備物件一個「只標記、不收程序群組」的回呼,不能直接叫現行的 `on_first`,因為它會當場 kill 合併程序,跟〈天花板〉說的「不當場收」矛盾。
- S35、S36 加一條斷言:帳上 run 的 `interrupted` 是真,合併快篩的停止原因是「中斷」。

引句:「看到停止檔就跟收到第一個中斷訊號一樣:停在配方之間、判完的照記、收工作樹、記一筆 interrupted 的 run、寫結果檔、rc 2」

## B2 建停止檔失敗被訊號處理器吞掉,主程序會無期限空等
severity: major
blocking: 是

失敗場景:
- 主程序收到 SIGINT 或 SIGTERM 時,停止檔建不出來。
- 計劃自己列的實務隱患就有「跑到一半磁碟滿」。另外暫存資料夾被別的會談或使用者清掉(`rm -rf` 暫存、系統清暫存)、fd 用盡(EMFILE),都會讓 `os.open(…, O_CREAT)` 丟 OSError。

現行 `_situation_rule_signals` 的處理器是這樣寫的(`file: scripts/lumos:79050` 一帶):
- `st.on_first()` 包在 `try … except Exception: pass`(註解「回呼出錯不擋」)。
- 接著照常印提示「再按一次…強制結束」。

於是:
- 使用者看到「收到中斷」,實際上沒有任何東西讓子程序停。
- 〈範圍〉5 說主程序「不轉送任何訊號」,沒有第二條路。
- 〈範圍〉4 的收尾又是「不設期限等所有還活著的子程序結束」。
- 結果主程序等到各份把整疊壞法跑完,可能是數十分鐘到一小時以上。
- 使用者只能按第二次強制離開,子程序變孤兒,沒有停止檔也永遠不會停,直到跑完自己那疊。

出錯收尾(〈範圍〉4)裡的「建停止檔」同樣沒寫失敗怎麼辦。

建議改法:
- 把極性反過來:主程序在 `mkdtemp` 後、開任何一份之前,先建一個 `RUN` 標記。停止 = 刪掉它,`unlink` 不需要磁碟空間。
- 子程序判停的條件是 `RUN` 不在,這樣「資料夾被刪」也自然算停止。
- 或者在 `on_first` 裡建檔失敗時,退回對各份 `send_signal(SIGINT)`,並印一行原因,不要靜默。
- S36 補一案:停止檔建不出來(換成唯讀資料夾或已刪的資料夾)時,主程序要印原因,各份仍停得下來。

引句:「`on_first` 只做一件事:暫存資料夾已經建了就建停止檔(還沒建時只記在 `st.got`,之後開每份之前的檢查會看到)」

## B3 設定開平行、算出份數 1 時,前置檢查階段的第一個訊號不再立即生效
severity: minor
blocking: 否

失敗場景:
- 設定 `parallel: 2`,但這台只有 4 核,CPU 上限算出 0 後取 1,或壞法只有 1 個。
- 此時外層 `_situation_rule_signals` 已經提早進入並設 `st.defer = True`(計劃白話區:設定 ≥ 2 就提早進,份數是 1 時才把 `st` 交給 `run`)。
- 前置檢查(參數、掃描、守的測試、讀帳、挑行,〈範圍〉2)是在延後模式下跑的。
- 現行單份在這段是預設行為:SIGINT 立即變 KeyboardInterrupt,SIGTERM 直接結束。
- 改動後,第一個訊號只進 `st.got`,要等前置檢查整段做完才在 `run` 開頭停。
- S13 只守「沒寫或 1」的情況。「設定 ≥ 2 但算出 1」沒有條款,〈範圍〉5 說「單份照常跑」也沒承認這一段行為不同。

建議改法:
- 份數確定是 1 之前,延後模式只在「已經建了暫存資料夾」之後才開;或者份數算出 1 時,把 `st.defer` 還原成 False 再交給 `run`。
- 補一條 S13 的兄弟案:設定 2、CPU 只夠 1 份時,前置檢查期間收到第一個 SIGINT,行為跟改動前相同。

引句:「算出份數是 1 時,把這個 `st` 交給 `_ChoiceKillRun.run` 沿用(〈範圍〉3 ① 同一個參數),單份照常跑」

## 對照紀錄(不是發現)
這幾項我查過,沒有發現:
- 暫存資料夾放在 repo 裡:`_dirty_non_bookkeeping` 預設 `untracked=False`,不會讓子程序的乾淨檢查失敗(`file: scripts/lumos:24000`)。
- SIGINT 或 SIGHUP 被忽略(nohup 或背景):`_situation_rule_handlers_install` 對忽略的訊號照留忽略,跟單份一致。
- 子程序在每個配方前的停止檢查:基準和覆蓋量測都會經 `hk.between`,第一個配方之前的停止檢查有效(`file: scripts/lumos:29436`、`scripts/lumos:30659`)。
- 一天減一小時的上限:`_ISOLATED_WT_STALE_SEC` 是 86400(`file: scripts/lumos:45693`),`lumos-ckshard-` 的 mtime 在建立時就定了,23 小時內不會被別次呼叫清掉。
- 壞法數為 0、1,或少於份數:份數公式 `min(…, len(todo[:max_mutants]), …)` 至少 1,這幾種情況都退成單份,邊界正確。

我沒有建臨時目錄,不需要跑刪除指令。

最嚴重 severity:major;blocking 共 2 條
