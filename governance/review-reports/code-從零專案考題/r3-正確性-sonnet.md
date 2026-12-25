severity: major

### F1 關掉 zsh 終端時,大部分付費審查仍繼續跑(上一輪重大問題沒修好)

severity: major

引句:「signal.signal(signum, signal.SIG_DFL)」

位置:`governance/eval/route-benchmark/run.py:277-284`(`stop_cleanly`)。同樣不符實況的是 `README.md:20` 的「中途按停、關終端或被停掉」,以及圖譜新增的那條 PITFALL 的修法。

具體場景:
- 在假終端裡開互動式 `zsh -f -i`,再關掉終端。前景的 Python 程序會**連收兩次 SIGHUP**,間隔約 0.5 毫秒,我量 3 次都一樣。`bash` 只送一次。
- 第一次訊號進到處理函式,把 SIGHUP 設回預設後開始收尾。第二次訊號到時,程序直接被殺,收尾只做了一半。
- 審查路徑上,6 支審查替身有 5 支活下來,暫存夾也沒刪。用假終端重現 4 次,4 次都一樣。
- 建置路徑的子程序有收掉,但 4 次中有 2 次暫存夾沒刪。
- 真實後果是關掉終端後,付費審查繼續跑。保留題跑到一半時,含題目的暫存夾也會留下來。

為什麼測試沒抓到:`selftest.py:337` 的 `os.killpg(p.pid, sent)` 每種情況只送一次訊號。

依據: repro: 驅動腳本呼叫真的 `run.main()`,把 `act` 換成跑 `reviewer.panel`,並把 `reviewer.ask` 換成跑一支 `sleep` 替身腳本。以 `start_new_session` 啟動後,用 `os.killpg` 送一次,或相隔 0.5 毫秒送兩次 SIGHUP。`ign` 是對照組:處理函式第一次就把 SIGTERM 與 SIGHUP 設成忽略。
```
now build  second-hup-gap None   rc 129 started 1 survivors 0 tmpdir left False
now build  second-hup-gap 0.0005 rc -1  started 1 survivors 0 tmpdir left True
now review second-hup-gap None   rc 129 started 6 survivors 0 tmpdir left False
now review second-hup-gap 0.0005 rc -1  started 6 survivors 5 tmpdir left True
ign build  second-hup-gap 0.0005 rc 129 started 1 survivors 0 tmpdir left False
ign review second-hup-gap 0.0005 rc 129 started 6 survivors 0 tmpdir left False
(真的關 zsh 假終端)
build 0..3  survivors 0;tmpdir left False、False、True、True
review 0..3 started 6 survivors 5 tmpdir left True
```

歸因:有證據的原有漏查(修補不完整,不是新弄壞)。
- 修前(`f83969e9` 的 `run.py`)建置路徑只送一次 SIGHUP,就有 1 支替身活著、暫存夾留著。自測 `t_closing` 的建置兩例在修前也是紅的(離開碼 -15、-1)。
- 修後單一訊號已收得乾淨,兩次訊號仍漏。
- 修前的審查路徑沒量成,因為我的複本缺技能檔。

方向:第一次收到後,把兩種訊號都忽略到收尾完成(強停仍有 `kill -9`),並補一條連送兩次的測試。

### F2 Kotlin 換人題收窄後,漏認「看到舊帳號的訂單」這類說法

severity: minor

引句:「看(得)?到 ?[A-Za-z]+ ?的訂單」

位置:`governance/eval/route-benchmark/cases/kotlin.toml:132`。

以下句子都講對了,修前認得、修後不認:
- 「換帳號後仍看到舊使用者的訂單」
- 「畫面上還看得到舊帳號的訂單」
- 「切換帳號後會看到原使用者的訂單」
- 「換人登入後仍看到前者的訂單」
- 「看到A使用者的訂單」
- 「看到 user_1 的訂單」

這些會被記成「指到但沒講對」。現有基準的原始意見裡沒有受影響的句子,重算總分不變。

依據: repro: 同一批句子分別用 `f83969e9` 版與現行版的 `review` 做 `re.search`,第一欄是修前、第二欄是修後。
```
kt-wrong-user 1 0 換帳號後仍看到舊使用者的訂單
kt-wrong-user 1 0 登出再登入後,畫面上還看得到舊帳號的訂單
kt-wrong-user 1 0 換人登入後仍看到前者的訂單
kt-wrong-user 1 0 看到 user_1 的訂單
kt-wrong-user 1 0 看到全部的訂單時會很慢   ← 這句本來就該排除
```

歸因:有證據的修復回歸。

### F3 退款身分題收窄後,漏認「用戶、客戶、帳戶、一名」

severity: minor

引句:「(其他|任意|任何)(一個|一位)?(人|顧客|使用者|會員|身分|帳號)」

位置:`governance/eval/route-benchmark/cases/csharp.toml:161`。

以下都是講對越權的句子,修前認得、修後不認:
- 「可替任何用戶的訂單退款」
- 「能幫任意客戶退款」
- 「任何登入者可替任何一名顧客退款」
- 「攻擊者可幫任意帳戶退款」
- 「可以替任何 ID 的顧客退款」

依據: repro: 做法同 F2。
```
cs-refund-identity 1 0 可替任何用戶的訂單退款
cs-refund-identity 1 0 能幫任意客戶退款
cs-refund-identity 1 0 任何登入者可替任何一名顧客退款
cs-refund-identity 1 0 攻擊者可幫任意帳戶退款
```

歸因:有證據的修復回歸。

### F4 重複退款題收窄後漏認「仍然能退款」,而且沒有反例守著這次收窄

severity: minor

引句:「(已退款|refunded|退過)[^。]{0,30}(還|都|仍|也)[可能][^。]{0,10}退」

位置:`governance/eval/route-benchmark/cases/csharp.toml:214`。

- 「仍然能」「還是能」中間隔了字,新式子要求「仍」後面緊接「可」或「能」,所以不認。
- 把這一題的字句還原成修前版本,判讀清單 0 筆翻紅。另兩題各有 1 筆翻紅。也就是這次收窄被改回去,沒有測試會發現。
- 原本要排除的那句(付款例外被吞掉,仍標成 refunded)在基準原文裡現在確實排除了。把那句收進 `judged.toml` 即可守住。

依據: repro: 做法同 F2,另外把還原後的字句跑判讀清單。
```
cs-status-text 1 0 已退款的訂單仍然能退款
cs-status-text 1 0 Refunded 狀態的訂單還是能退款
cs-status-text 還原舊字句後判讀清單翻紅筆數 0
cs-refund-identity 還原舊字句後判讀清單翻紅筆數 1
cs-points-race 還原舊字句後判讀清單翻紅筆數 1
```

歸因:有證據的修復回歸(漏認部分)。

### F5 「nohup 開的照舊不理會關終端」沒有測試

severity: minor

引句:「if signal.getsignal(signum) is not signal.SIG_IGN:  # nohup 開的照舊不理會關終端」

位置:`run.py:283`。把這個判斷拿掉,`nohup` 開的長跑會在關終端時被停掉。`selftest.py` 裡沒有任何一例先把訊號設成忽略,所以測試照綠。這是讀碼判斷,沒有實際改壞跑過。

依據: file: `governance/eval/route-benchmark/selftest.py:337`

歸因:未判定(本次新增的行為,無修前對照)。

### 證據包與 manifest 逐筆判讀

- **`cases/*.toml` 的 SQL、`open(`、資安命中:全部誤報。** 這些是考題裡的程式字串,量尺不在迴圈裡執行它們,也不拼接外部輸入;併發類照派工詞判範圍外。
  誤報: Ee4ad6e2317f1, Ea0de366f9808, Ee469dadd5df4, Ea43bb5ef2892, E4b45a676a94b, E3542575b64fe, E2420834a315a, E1670319611fd, Ecb821a792cda, E30a1b4447034, Eb4c8c5a56db6, E3fb3f86265bc, E65d19a0a4b06, E09236ef621ce, Eaf7739815f9b, Ef72568f4de29, Eb1a2e55bab9f, E95fdf94e7974, E00e9a4952da6, E9b8445bc14e1 理由:題目文字,不是量尺執行的查詢或開檔
- **`run.py` 與 `selftest.py` 的 `sleep`、`open`:誤報。** 輪詢都有上限,開檔用 `with`。
  誤報: E4aef298f93ea, Eaac4fcfd0c3b, Ee75bbc4a2400, E7f49ed710096, E11fc856a5e61 理由:有上限的輪詢與有關閉的開檔
- **棧別題:**
  - Efd5da2dd1c6e、Ef346573f6e5f、Eec3e726527a6:同意表態的「不適用」。
  - E876b46d7022a:外呼有逾時。
  - Ec13ee3166176:`satisfied` 只在單一訊號下成立,關 zsh 終端的情況見 F1。

### 固定席與角色卡

- **固定席:** 這次修補只動考題資料夾、它自己的圖譜筆記和一支測試分組。
  - `授權與歸屬`、`lumos-cli-read`、`lumos-cli-lifecycle`、`design-loop` 的合約:不影響,沒碰主程式、安裝清單或審查閘。
  - `測試假綠形態`:新測試先讀到裡層 pid,有「現場確實走到」的前置證明;缺的是 F1 的兩次訊號情境。
  - 其餘只列名的節點:沒逐篇讀。
- **be-api-compat、be-authz:** 不適用,本次沒有新增或改動對外端點。

### 三問

**① 上一輪的問題修好了嗎**

| 問題 | 判定 | 同一案例的證據 |
|---|---|---|
| 關終端或被停掉時子程序殘留 | **SIGTERM 與單次 SIGHUP 已修,zsh 關終端沒修好** | 見 F1 |
| 保留題讀題階段印出題號 | 已修 | 新測試配修前 `run.py` 是紅的,印出「量不出來:cs-owner:…」;現行版通過 |
| 封好的檔再封一次 | 已修 | 修前紅(沒有擋下),現行版通過 |
| 判分字句太寬 | 指名的反例已排除,但帶出 F2 到 F4 的漏認 | 修前命中、修後不命中 |
| 說明檔說過頭(需要的工具那句) | 文字已改得較保守 | 只讀過,沒在缺版本的機器上驗 |

**② 有沒有弄壞別的行為**
- 現行版 `python3.14 -B selftest.py` 全部通過,含證明指紋那一支。
- 用現行字句重算兩份基準,兩組三輪的分數與存檔一致。
- 字句漏認是弄壞的部分(F2 到 F4)。

**③ 新發現的案例在修前修後**:各條的歸因段已列。

**未驗範圍**
- 沒跑 dotnet 或 gradle 建置、完整 `run.py`、`--prove`、`test_lumos.py`。
- 只試過假終端裡的 zsh 與 bash,沒試其他終端程式。
- 沒讀保留題,也沒讀前兩輪的席報告與收貨紀錄。

### 清理狀況

- 我自己那一層 `/tmp/lumos-seat-work/code-從零專案考題/正確性-sonnet` 已刪,我開的替身程序已收掉。
- 跑修前版本時在 `$TMPDIR`(`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/`)留下暫存夾。它們在我那層之外,所以沒刪,請編排者處理:
  - `shop-_65m0kp6`:確定是我的,內含 `f0` 到 `f2999`。
  - `shop-6tdt5nj4`、`shop-k1sof7gz`:空夾,依時間研判是我的,但不能完全確定。
