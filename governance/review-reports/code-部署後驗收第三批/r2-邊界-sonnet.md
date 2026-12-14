severity: clean

我只讀了差異並照程式字面走極端輸入。審材內沒有新的 finding,下面是已驗的主張與沒驗到的範圍。我另外跑了 `-k t_deploy_cluster`(98 項過)和 `-k t_deploy_spawn`(1 項過)。測試通過只代表案例照綠,不當作問題已解決的證據。

## 已驗主張(都是讀修後版本當場實跑)

**主張 1:`_fb_carry` 的時間邊界照計劃**
- case_source:計劃〈做法〉第 99 行(名單外 repo 的舊基準只搬時刻不到 7 天、又不比這次開始晚的目標)。
- input:基準 ts 分別是 start、start+1µs、start−7d、start−7d+1µs、start+5s,另加「repo 在名單內」。
- expected:ts==start 搬;晚 1µs 不搬;剛好 7 天不搬;7 天少 1µs 搬;未來不搬;名單內不經這條。
- after:實跑結果完全一致。
- before:舊版沒有 `_fb_carry`,名單外 repo 整個被修剪。
- 歸因:未判定。

**主張 2:`_fb_record` 把 `prev["ts"] > start` 視為基準失效**
- 判斷是 `prev["ts"] > start`,所以 ts==start 仍會比,補記 ts 是 prev 的 ts。
- 時鐘倒退或被改的檔,不會再產生落在未來的補記。
- 歸因:未判定。這條沒有跑修前版本,只讀了差異。

**主張 3:`_fb_keep` 在怪型別輸入下不丟例外**
- input:context/namespace 組合 `("c","n")`、`(None,"n")`、`(1,2)`、`(list,dict)`,乘上 deployments 的 None、[]、[1,2]、["a","a"]、["a",1,"z"]、["z"]、"abc"、{"a":1},共 32 種。
- 全部沒有例外。
- 型別不是字串時整筆照留。
- ("c","n") 搭 ["a",1,"z"] 只留 ["a"]。
- ("c","n") 搭 ["z"] 而 z 已被刪時整筆不算。
- ⚠ 輕微行為變化:deployments 是空 list 時,修前會被當「都被刪了」而丟掉,修後整筆照留。
  - 實際產生補記的 `_fb_lines` 不會產出空名單,只有檔案被改壞才會碰到。
  - 修後走 `_whole`,要求整區收據,方向是更保守。
  - 講不出具體失敗場景,不算 finding。
- 歸因:未判定。

**主張 4:開程序期間收到訊號的處理**
- input:用假的 Popen 注入下列情形。
  - 連收 SIGTERM 加 SIGINT,Popen 真的開出一支 `sleep 30`。
  - SIGTERM 加 `FileNotFoundError`。
  - SIGHUP 加 `OSError`。
  - 沒收到訊號但丟 `FileNotFoundError`。
- after:
  - 前三種都是 `SystemExit(0)`;第一種的 `into` 裡有那支程序,且已被收掉(returncode −9)。
  - 第四種回 `(None, True)`,維持原本行為。
- 沒有殘留的 `sleep 30`。
- 修前的 `_fb_read` 是開完才 `live.append`,窗口裡收到訊號會漏收。修後 `into` 在 `_SPAWNING` 仍為 True 的區段內登記。
- 歸因:修復效果有行為證據,但修前未實跑,所以歸因寫未判定。

**主張 5:`_close_stdout` 收到 stdout 已關的程序時略過**
- 已關的程序實跑沒問題。
- stdout 是 `None` 會丟 `AttributeError`,因為只接 `OSError`。
- `Popen(stdout=PIPE)` 不會讓 stdout 是 None,講不出具體失敗場景,不標 finding。

**主張 6:叢集補記的 `kubeconfig_env` 改為 `None`**
- `kubeconfig_env` 只在 `_verify_cmds` 讀,而且只取非叢集補記的那幾筆。
- `_verify_cmds` 內的 `cmd_recs` 已排除 `via==cluster`,所以改成 `None` 不影響驗收指令。
- 這同時消除 KUBECONFIG 極長時整行放不下、補記寫不出來的問題。
- KUBECONFIG 未設或空字串,修後都不再進補記。

## 三問
1. **原問題的修復效果**:主張 1 到 4、6 有修後行為證據,修前證據不足,各條歸因都寫未判定。
2. **相鄰呼叫路徑**:`_Recorder._kubectl` 的 `got` 清單在 `_spawn` 回 None、逾時、`BaseException` 三條路都能收到;`_spawn` 簽章多了 `into=None`,全檔只有一處呼叫端,相容。`_fb_read` 在 kubectl 找不到時照舊。`_SPAWNING["sig"]` 設了就不復位,但這時一定會 `SystemExit`,沒有後續路徑受影響。
3. **新發現的修前修後**:沒有新 finding,所以沒有要比的案例。

## 未驗範圍
- 沒做修前版本的實跑對照(沒另開 clone)。
- 沒測 KUBECONFIG 超長與連續兩次完整收工的端對端。
- 沒測多個會談併發寫同一份叢集基準檔。併發時舊基準 ts 可能比自己的開始晚而被當失效,這是計劃〈併發〉已接受的行為。
- 圖譜鏡頭:鏡頭沒附固定席筆記,我沒另外判。
- 我沒有建臨時目錄,也沒有要刪的暫存。實驗檔放在 scratchpad,沒有程序留著。

總結:最高等級 clean,會擋下的 0 條
