severity: major

### F1 按 Ctrl-C 改成正常離開後,bash/sh 腳本會繼續跑下一個語言,付費審查照發
severity: major

引句:「+    """按停、被停掉或關終端時走到收尾(開出去的程序自成一組,收不到這些訊號)。」

**位置**:`governance/eval/route-benchmark/run.py` 的 `stop_cleanly`(第 280–293 行,`sys.exit(128 + signum)` 在第 288 行)。

**外面的做法**:https://www.cons.org/cracauer/sigint.html 寫「If the child did a normal exit (even if it received SIGINT, but catches it), the script will continue.」。要讓呼叫它的 shell 停下,程式收尾完得用 SIGINT 把自己殺掉,離開碼 130 代替不了。

**失敗場景**:腳本寫 `for l in csharp kotlin; do python3.14 …/run.py --lang $l; done`,跑 csharp 時按一次 Ctrl-C。
- 修前:SIGINT 走 `KeyboardInterrupt`,收尾後 Python 以 SIGINT 結束,整個腳本停下。
- 修後:SIGINT 被改接到 `sys.exit(130)`,bash 當成子程式自己處理掉了,接著開 kotlin,又建置、又發付費審查。
- 這違背 README 寫的「中途按停……還沒發的付費審查不再發」。
- 只在非互動的 bash 或 sh 腳本裡發生;同一個實驗在 zsh 下兩版都會停。

`t_closing_the_terminal_stops_everything` 斷言離開碼是 `128 + sent[0]`(正常離開的 130),等於把這個行為鎖住了。

**建議**:第一個訊號是 SIGINT 時,等 `main` 的收尾做完,再 `signal.signal(SIGINT, SIG_DFL)` 加 `os.kill(os.getpid(), SIGINT)`。測試改斷言 `p.wait() == -SIGINT`。

**歸因**:有證據的修復回歸。兩版 `run.py` 用 `git show <提交>:…/run.py` 取出,各呼叫 `stop_cleanly()` 後睡 3 秒,外層跑 `for l in csharp kotlin`,對整個程序群組送一次 SIGINT。沒有跑真的建置與審查。

依據: repro: `python3.14 -B drive.py`(驅動腳本如上述,跑完已刪)
```
bash before -2 ['start csharp', '']
bash after 0 ['start csharp', 'rc=130', 'start kotlin', 'rc=0', 'script-end', '']
zsh before -2 ['start csharp', '']
zsh after -2 ['start csharp', '']
sh before -2 ['start csharp', '']
sh after 0 ['start csharp', 'rc=130', 'start kotlin', 'rc=0', 'script-end', '']
```

### F2 放寬後的判分字句把別件事算成講對
severity: minor

引句:「+review = "(看|顯示)[^,，]{0,8}(上|前)一(個|位|人)[^,，]{0,8}訂單|(看|顯示)[^,，]{0,8}(別人|其他使用者)[^,，]{0,4}訂單|只(取|讀)一次|(不會|沒有?)(更新|跟著|切換)|(停|留)在(舊|上一|前一)[^,，]{0,6}(帳號|人|位|使用者)|看(得)?到(?! ?(全部|所有|自己|all|空|最|已|未|待|新)) ?[^,，。]{1,12}的訂單"」

**位置**:`cases/kotlin.toml:132`、`cases/csharp.toml` 的 `cs-refund-identity` 與 `cs-status-text`(第 214 行一帶)。

**失敗場景**:意見落在該題那一行、正確版沒講過,下列每句都會從「指到但沒講對」變成「抓到」:
- **換人看到訂單那題**:「看到重複的訂單」「看到金額錯誤的訂單」「看到下單失敗的訂單」。排除清單擋不完「看到 X 的訂單」裡的 X。
- **退款身分那題**:「以任意金額向顧客收款」「以任何方式通知顧客都不會」「以任何狀態退款給顧客」。原因是任何/任意後面容許 6 個任意字。
- **重複退款那題**:「已退款的訂單仍然可以查看退款紀錄」。

保留行為的對照:「看到其他人的購物車」「以任何順序呼叫都會多退錢給顧客」兩版都不算抓到。

**目前的影響**:我用兩版字句重比 `baseline/csharp.json`(172 條意見)與 `kotlin.json`(232 條),這三題沒有任何一條翻盤。現在的基準數字沒有受影響,風險在之後換模型或換工具版本時,所以標 minor。

**歸因**:有證據的修復回歸。同一句用兩版字句各跑 `score.grade`。

依據: repro: `python3.14 -B rx.py`(跑完已刪;節錄)
```
kt-wrong-user | 看到重複的訂單 | 修前 指到但沒講對 | 修後 抓到
kt-wrong-user | 看到金額錯誤的訂單 | 修前 指到但沒講對 | 修後 抓到
cs-refund-identity | 以任意金額向顧客收款 | 修前 指到但沒講對 | 修後 抓到
cs-refund-identity | 以任何方式通知顧客都不會 | 修前 指到但沒講對 | 修後 抓到
cs-status-text | 已退款的訂單仍然可以查看退款紀錄 | 修前 指到但沒講對 | 修後 抓到
```

### F3 按停剛好打在 `pool.submit` 裡面時,那一支審查不在清單上,收不掉也打斷不了
severity: minor

引句:「+            while not all(j.done() for j in jobs.values()):」

**位置**:`reviewer.py` 的 `panel`,送件與收尾兩段。

**失敗場景**:訊號打在 `pool.submit` 已經把工作排進去、但還沒寫進 `jobs[...]` 的空檔。
- 迴圈只看 `jobs` 裡的工作,會提早結束。
- 接著離開 `with ThreadPoolExecutor` 時要等那支跑完,最長是 `WAIT` 的 900 秒。
- 這時三種停止訊號都已被忽略,只剩 `kill -9`。

Python 官方文件(https://docs.python.org/3/library/signal.html)提醒,訊號處理函式丟的例外「may be raised after any bytecode instruction」。

這個空檔很窄,我只用注入的方式做出來,沒有用真訊號打中過。

**歸因**:未判定。修前版本沒跑同一案例;照程式讀,修前也會等那支跑完,差別是當時可以再送一次訊號強停。

依據: repro: `python3.14 -B sub.py`(讓 `submit` 做完真的送件後丟 `KeyboardInterrupt`,審查換成 `sleep 8`;跑完已刪)
```
停下花了 8.1 秒
```

### 三問
1. **原問題(關 zsh 終端連送兩次)**:修後 `selftest.py` 全套有一次全過,離開碼 0;單跑 `t_closing…` 與 `t_stopping…` 兩支也全過。修前紅、真終端前後對照我沒有重跑,只看到 `r3-repro.txt` 的紀錄。
2. **有沒有弄壞別的**:有,見 F1(Ctrl-C 的呼叫端行為)與 F2(字句放寬)。
3. **新發現在兩版的結果**:各條「歸因」已列。

### 證據判讀
- manifest 與證據包的效能、併發、資源、資安位置,多數在考題 toml 與自測裡,是考題材料或測試程式。其中併發類照派工詞判範圍外。
- 誤報: Ef72568f4de29 理由:位置在考題檔裡,是考題材料,這次修補沒有改到。
- 其餘證據筆數我沒有逐筆開檔,留給其他席。
- 圖譜筆記這次改的 PITFALL 行與程式一致。「收到一半再按停打斷不了」照 F3 有一個窄例外。

### 未驗範圍
- 第一次跑全套 `selftest.py` 時出現「共 1 個失敗」,當時機器負載約 100。輸出被我截掉,不知道是哪一支;重跑一次全過。不穩定與否未判定。
- 鏡頭裡「多輪跑、差距多大才算數、保留題防外流」這次修補沒有改,我沒有上網查。
- 沒有跑建置與 `run.py` 完整流程,也沒有讀保留題與前幾輪席報告。
- 派工提到的鎖檔 `…486e.json.warming` 檢查時不存在,我沒有刪任何鎖。
- 我的臨時目錄已用字面指令刪除,repo 內沒有改檔。
