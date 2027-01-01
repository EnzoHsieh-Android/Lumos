severity: minor

### F1 多個情況同時卡住時,整組自測會先撞到外層 120 秒,看不到是哪一種情況,子程序與暫存夾也沒人收
severity: minor
blocking: 否
引句:「except subprocess.TimeoutExpired:  # 停不下來:收掉,讓呼叫端講是哪一種情況」
依據:file: `scripts/lumos_tests/test_route_benchmark.py:26`(`timeout=120`)、`governance/eval/route-benchmark/selftest.py:402-411`

失敗情境:
- 把 `panel` 的 `stacks.stop_live()` 拿掉之類的退步,會讓每一個「審查」情況都卡住,共 7 個(6 組訊號加別的執行緒那一個)。
- 每個卡住的情況要等 30 秒,`_left_over` 最多再看 5 秒,合計約 245 秒,超過整組的 120 秒。這個秒數是算出來的,沒有整套跑完。
- 外層到時只殺 `selftest.py`。`_rb_check` 直接丟 `TimeoutExpired`,新加的「30 秒還沒停」訊息印不出來。
- 改之前,第一個卡住的情況在 30 秒就丟錯中止,還在 120 秒之內。改成接住後繼續跑,才會累加到超過。

重現:在副本裡拿掉 `stop_live()`,用 `timeout -s KILL 15` 模擬外層強殺。之後留下:
```
shop-40k3mhsy
tmp9y0lqy95
85111 85065 85065 sleep 40   (同類共 6 支,各自成組)
```
假程序 40 秒後會自己結束,暫存夾不會消失。只有單一情況卡住時不受影響,約 42 秒就回報得出來。

建議:第一個情況出現「30 秒還沒停」就不再跑後面的,或縮短每個情況的等待,讓最壞總和低於 120 秒。

### F2 註解說有一場被中斷就馬上停掉其他的,實際上要等排在它前面的場次都跑完
severity: minor
blocking: 否
引句:「for k, j in jobs.items():  # 逐場等,不等全部:有一場被中斷就要馬上停掉其他的」
依據:file: `governance/eval/route-benchmark/reviewer.py:85`,加上下面的實跑

失敗情境:
- 迴圈照送出順序等。排在後面的場次丟出非 `StackError` 的例外時,主執行緒要等前面的場次結束才看得到,每場上限 900 秒。
- 這段期間,排隊中的付費審查照樣被線程池發出去。

重現:用假的 `ask`,第 2 場立刻丟 `RuntimeError`,其他場睡 3 秒,共 12 場。
```
{'boom': 0.0058, 'stop_live': 3.0086, 'started': 10}
```
例外在 0.006 秒就發生,3 秒後才停,期間又多發了 4 場。

這個行為和改之前一樣,不是這次弄壞的;觸發條件也少見。問題在於新的註解與圖譜 PITFALL 的「修法」把它寫成已經做到。

建議二選一:
- 改成 `cf.wait(jobs.values(), timeout=0.5, return_when=cf.FIRST_EXCEPTION)` 的迴圈。
- 或把註解與 PITFALL 那句改成實際行為。

### 查過、沒有列成發現的項目
- **現況自測**:`t_closing_the_terminal_stops_everything` 全過,實跑 6.7 秒。
- **新情況抓不抓得到原本的錯**:把等待迴圈改回舊的一行寫法後,只有「別的執行緒收到」那一項翻紅,結果是 `(6, True, '30 秒還沒停')`。
- **六個子程序與孫程序**:現行程式在該情況回 `(0, False, 128+SIGTERM)`,子孫程序和暫存夾都收掉了。
- **半秒輪詢成本**:主執行緒每秒只醒 2 次,可忽略。
- **收尾等線程池**:`stop_live()` 在的情況下,實跑沒有卡住。
- **訊號剛好打在 `cf.wait` 內部持鎖的瞬間**:理論上有很窄的時間窗,我沒有嘗試重現,所以不列。

實驗只在自己那一層臨時目錄做。留下的 6 支 `sleep` 我按記下的 pid 停掉了,`/tmp/lumos-seat-work/code-停止訊號收得到/資源-sonnet` 已刪除。工作目錄沒有改動。
