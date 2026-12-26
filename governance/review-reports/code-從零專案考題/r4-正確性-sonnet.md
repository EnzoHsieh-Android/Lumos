severity: major

上一輪的重大問題（關 zsh 終端連送兩次停止訊號）已經修好。這次修補另外帶進兩個我評為重大的問題：新測試在機器忙時會亂紅，以及放寬後的 Kotlin 判分字句會把別件事算成抓到。

### F1 連送兩種不同訊號的測試斷言離開碼等於第一個訊號，實際不保證
severity: major

引句:「got == (0, False, 128 + sent[0]), got)」

- **位置**：`governance/eval/route-benchmark/selftest.py:389`，`t_closing_the_terminal_stops_everything`。
- **失敗場景**：兩個訊號在主程式被排到之前都到了，Python 不照到達順序處理。
  - 依我對 CPython 的理解（沒有查原始碼）：待處理訊號按編號處理；處理函式裡呼叫 `signal.signal` 時，也可能巢狀執行另一個訊號的處理函式。
  - 送 `SIGINT`（2）再送 `SIGHUP`（1），離開碼是 129，測試期望 130。
- **實測**：負載約 100 時直接跑兩次，各紅一次：
  - `SIGHUP、SIGTERM:(0, False, 143)`
  - `SIGINT、SIGHUP:(0, False, 129)`
- **影響**：這支測試掛在 `t_route_benchmark_broken_is_not_clean` 下，會讓推送閘或 CI 隨機變紅。兩次紅的時候，程序都收乾淨、暫存夾也刪了，錯的只是斷言。
- **建議**：兩種不同訊號的組合，改成接受 `128 + 任一送出的訊號`。
- **歸因**：有證據的修復回歸。修前版本的測試只送單一訊號，沒有這個斷言。

依據: repro: 在 `governance/eval/route-benchmark` 用 `python3.14 -B` 執行：把 `os.killpg` 換成「先 SIGSTOP，再送 SIGINT、SIGHUP，再 SIGCONT」，然後呼叫 `selftest._stop_a_run("建置", SIGINT, SIGHUP)`
```
(0, False, 129) 期望 (0, False, 130)
```

### F2 Kotlin 換帳號那題放寬後，任何「看到某某的訂單」都算講對
severity: major

引句:「看(得)?到(?! ?(全部|所有|自己|all|空|最|已|未|待|新)) ?[^,，。]{1,12}的訂單」

- **位置**：`governance/eval/route-benchmark/cases/kotlin.toml:132`。
- **失敗場景**：審查席在 `CartViewModel.kt` 第 46 行（歷史訂單那行，±3 行內）寫「重送後使用者會看到重複的訂單」。這跟換帳號無關，但判成「抓到」，前提是正確版同一段沒講類似的話。
- **其他同樣被算對的句子**：「看到金額錯誤的訂單」「看到失敗的訂單仍顯示成功」「看到舊價格的訂單」「畫面看到過期狀態的訂單」。
- **兩版比對**：上述句子修前全部不符合，修後全部符合。修前只放行英文名字（`[A-Za-z]+`）。
- **現有基準**：用存下的原始意見重算，分數沒有變，所以是之後量測的風險。
- **歸因**：有證據的修復回歸。

依據: repro: `python3.14 -B -c` 呼叫 `score.grade(kt-wrong-user, selftest.SPOT, [selftest._said(10, "重送後使用者會看到重複的訂單")], [[]], 0)`
```
kt-wrong-user 重送後使用者會看到重複的訂單 抓到
```

### F3 退款身分那題把「任意金額、任意次數」算成身分問題
severity: minor

引句:「(其他|任意|任何)[^,，。替幫]{0,6}(人|顧客|客戶|用戶|使用者|會員|身分|帳號|帳戶)」

- **位置**：`governance/eval/route-benchmark/cases/csharp.toml`，`cs-refund-identity` 的 `review`。
- **失敗場景**：下列句子修前不算、修後都算講對，講的其實是金額或重複退款：
  - 「可以任意金額退款給顧客」
  - 「可以任意次數讓顧客重複拿到退款」
  - 「以任何方式都能讓顧客重複拿到退款」
- **原因**：「可以」的「以」會觸發前半段，中間又放寬到可隔 6 個字。
- **歸因**：有證據的修復回歸（同一批句子兩版比對）。

依據: repro: 同 F2 的呼叫方式，題號 `cs-refund-identity`
```
cs-refund-identity 可以任意金額退款給顧客 抓到
```

### F4 重複退款那題把「不能再退」「不能再申請客服」算成講對
severity: minor

引句:「能夠?再次?(申請|退))」

- **位置**：`governance/eval/route-benchmark/cases/csharp.toml`，`cs-status-text` 的 `review`。
- **失敗場景**：下列句子修前不算、修後算講對，意思跟「能退兩次」相反或無關：
  - 「已退款的訂單不能再退,但錯誤訊息是空的」
  - 「已退款的訂單不能再申請客服協助」
- **順帶的小幅漏認**：同一段改成不跨逗號後，「已退款的訂單仍能透過同一端點,把退款流程再走一遍」修前算、修後不算。
- **歸因**：有證據的修復回歸。

依據: repro: 同 F2 的呼叫方式，題號 `cs-status-text`
```
cs-status-text 已退款的訂單不能再退,但錯誤訊息是空的 抓到
```

### F5 訊號落在「送出審查」與「記進 jobs」之間，收尾迴圈看不到那一場
severity: minor

引句:「while not all(j.done() for j in jobs.values()):」

- **位置**：`governance/eval/route-benchmark/reviewer.py`，`panel`。
- **失敗場景**：`pool.submit` 已把工作交給執行緒，但 `jobs[...]` 還沒賦值時收到停止訊號。迴圈不知道這一場，很快結束；`with` 離開時會等它跑完（上限 900 秒），這段時間停止訊號已被忽略。
- **實測**：我把 `submit` 換成「送出後丟 `KeyboardInterrupt`」，假指令是 `sleep 8`，輸出「停下花了 8.3 秒」。這是人工注入；真實空窗很窄，沒有用真訊號重現。
- **歸因**：未判定。沒有對修前版本跑同一案例。

依據: file: `governance/eval/route-benchmark/reviewer.py:78`

## 三個問題的回答

**① 上一輪的重大問題修好了嗎？** 修好了。
- 同一訊號連送兩次、`SIGINT` 接其他訊號，建置與審查兩條路都沒有殘留程序，暫存夾也刪掉。唯一的紅是 F1 的離開碼。
- 「按停那一刻才正要開的審查」也有守住：我把收尾迴圈改回只收一次，`t_stopping 才正要開` 就紅（8.4 秒）。
- 修前的行為我只看了 `r3-repro.txt`，沒有自己重跑。真的開終端的前後對照也沒有重跑。

**② 修補有沒有弄壞別的行為？**
- 有，即 F1–F4。
- 仍成立的部分：
  - `nohup` 開的不理會關終端（自測通過）。
  - 還在發送時按停，剩下的不發（自測通過）。
  - 用目前字句重算 `baseline` 兩份原始意見，每題判定與存檔一致。
  - C#、Kotlin 的證明指紋與目前題目相符。
- 完整 `selftest.py` 跑了兩次：第一次 1 項失敗（輸出被截掉，不知道是哪項），第二次全過。

**③ 新發現在修前、修後的結果**：見各條的歸因。F2–F4 有兩版正規式的同句比對。

**圖譜筆記**：派工附的參考沒有固定席節點（鏡頭計算超時）。`Systems/從零專案考題` 新改的陷阱行與程式大致一致，例外是 F5 那個窄空窗。保留題與「題目不寫進筆記」兩條規則沒有看到被這次修補破壞。

## 清單命中與角色卡

- **效能、資源、資安類命中**（`cases/*.toml`、`run.py`、`selftest.py`）：考題材料、刻意埋的錯或測試迴圈，跟這次修補無關。
  - `誤報: Ee4ad6e2317f1, Ee469dadd5df4, E4b45a676a94b, E3542575b64fe, E2420834a315a, E1670319611fd, E30a1b4447034, Eb4c8c5a56db6, E65d19a0a4b06, E09236ef621ce, Eaf7739815f9b, Ef72568f4de29, E95fdf94e7974, Ecd30dc6d1917, E4aef298f93ea, Eaac4fcfd0c3b, E6367cdcf6a23, E5fd106017d1e, E84e82ff2c8d1, E79524171ae90, Eb07fa8cd4f61, Ee2b4e3b51752 理由:考題內的 SQL 或測試與量尺自己的短迴圈，沒有實際的 N+1、注入或資源外洩。`
- **併發類**（`Ea0de366f9808, Ea43bb5ef2892, Ecb821a792cda, E3fb3f86265bc, Eb1a2e55bab9f, E00e9a4952da6, E9b8445bc14e1`）：派工詞判為範圍外。
- **Python 棧別題**（`Efd5da2dd1c6e, E876b46d7022a, Ef346573f6e5f, Eec3e726527a6, Ec13ee3166176`）：沒有 asyncio、熱路徑或記憶體問題；外部呼叫仍有時限；平行收尾的問題見 F5。
- **角色卡 be-api-compat、be-authz**：這次修補沒有新增或改動任何產品端點或對外欄位，不適用。

**沒驗的範圍**：沒有跑 `dotnet`、`gradle` 建置或 `run.py` 完整流程，沒有跑 `scripts/test_lumos.py`，沒有讀保留題。

我沒有改 repo 任何檔案，自己的臨時目錄已刪掉。
