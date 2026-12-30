severity: major

a–d 四個症狀在原本的情境下都修好了。但修補帶進兩條新的「比較新的沒過被放掉」,兩條在修前版本都擋得住。

### F1 補判舊的通過,會蓋掉時鐘快的機器記下的較新沒過

severity: major
blocking: 是
依據: repro: 用 python3.14 分別載入兩版的 `scripts/lumos`。紀錄裡放一筆時間在一小時後的 fail(時鐘快的機器寫的),再對一次一小時前的舊通過呼叫 `_e2e_full_record`(修前多傳 live 參數 False 或 True)。
```
--- history=False
before F1a runs= fast fail            (舊通過被擋下)
before F1b feature fail still overrides full pass: True
after  F1a runs= old pass             (沒過被蓋掉)
after  F1b feature fail still overrides full pass: False
--- history=True
before F1a runs= old pass             (這格就是症狀 d)
before F1b feature fail still overrides full pass: True
after  F1a runs= old pass
after  F1b feature fail still overrides full pass: False
```
引句:「return bool(t_old and t_new and t_new < t_old <= _dt.datetime.now().astimezone())」

- **位置**:`scripts/lumos` 的 `_e2e_later`(約 64835 行),`_e2e_keep_old` 與 `_e2e_add_history` 都用它。
- **情境一(整套對整套)**:提交紀錄裡有一筆時鐘快的機器寫的 fail。有人對同一版較早的通過手動跑 `judge`。那筆 fail 的時間在未來,所以被當成「比較早」,`runs` 直接換成舊通過,推送放行。
- **情境二(按功能的 fail、整套補判)**:fail 留在 `feature_runs`,但舊通過被插到歷史裡它的後面。`_e2e_not_before` 因此認定整套比較新,fail 推翻不了它。
- **與要維持的行為衝突**:違反「重判舊的 run 不蓋掉比較晚結束的結果」。
- **超出已接受的限制**:已寫明接受的是「別台機器時鐘慢」,這裡是時鐘快。
- **可能方向**:「未來時間不採信」只用在這次是紅的時候(解症狀 c)。這次是通過、先前是紅時,仍把未來時間當比較晚。剛跑完的通過要另外能分辨出來,例如看歷史裡有沒有這個 run-id,或看 `ended` 離現在多久。

歸因:有證據的修復回歸。修前不帶 `--history` 時留住 fail,F1b 兩種呼叫都擋;修後四格全部放掉。

### F2 紀錄分岔時照樣採信未來時間,本機剛跑的沒過被忽略

severity: major
blocking: 是
依據: repro: 兩版分別呼叫 `_e2e_gate_worktree_newer(root, fp, 提交的紀錄)`。工作目錄是「共同一筆 + 本機剛跑的 fail」,提交是「共同一筆 + 另一筆 pass」。
```
before F2 pushed-fast worktree fail considered: True None
before F2 common-fast worktree fail considered: True None
after  F2 pushed-fast worktree fail considered: False None
after  F2 common-fast worktree fail considered: False None
```
引句:「return (None if apart and not (a and (b is None or a > b)) else wt), None」

- **位置**:`scripts/lumos` 的 `_e2e_gate_worktree_newer`(約 66093–66098 行)。
- **pushed-fast**:提交那筆獨有的 pass 來自時鐘快的機器(時間在未來)。本機現在跑紅、沒提交,`a < b`,所以回 None,推送照放。這是症狀 a 的形狀,搬到分岔這條路上。
- **common-fast**:未來時間在兩邊**共有**的那一筆(例如別的情境)。`last()` 取全部結果的最大值,兩邊相等,本機的 fail 一樣被丟掉。
- **筆記與程式不符**:這次新寫的 `WHY:` 行說「事後補判舊的一次、與兩份紀錄分岔時才看時間,而且落在未來的時間不採信」。分岔這條路的 `last()` 沒有排除未來時間。
- **測試反而固定了相反的行為**:`分岔、比較新的沒過` 用 2098 年的時間,要求它被採信。
- **可能方向**:只比兩邊各自獨有的驗收,並排除未來時間;或分岔時只要工作目錄獨有的驗收有紅,就照它判。

歸因:有證據的修復回歸。修前只要工作目錄多出驗收就照它判(會擋),修後這兩格放行。這是修症狀 b 時帶進來的。

總結:最高等級是 major。

## a–d 逐條(兩版跑同一個案例)

| 症狀 | 修前 | 修後 | 判定 |
|---|---|---|---|
| a(整套 pass 來自快時鐘、本機按功能 fail) | 漏掉 | 看得到 | 修好了 |
| a(反方向:按功能 pass 來自快時鐘、本機整套 fail) | 漏掉 | 看得到 | 修好了;分岔那條路見 F2 |
| b(分岔且工作目錄較舊) | 當成較新(讀碼判定) | 回 None | 修好了,但帶進 F2。這條我沒有跑兩版對照,只讀了程式與新測試 |
| c(補判的 fail 被快時鐘的 pass 擋住) | `runs P pass` | `runs L fail` | 修好了 |
| d(帶 `--history` 補判舊通過) | `runs L pass` | `runs N fail` | 修好了,限較新的 fail 時間不在未來;在未來見 F1 |

## 要維持的既有行為(除註明者外為讀碼判定)

- **完整結果不被不完整通過蓋掉**:這段邏輯沒改,成立。
- **重判舊 run 不蓋掉較晚結果**:較晚時間在過去時成立,在未來時不成立(F1)。
- **剛跑完的沒過一律蓋掉,含先前時間在未來**:成立(症狀 c 那次實跑同一條路)。「先前時間在過去但晚於這次」只剩幾秒的窗口,可忽略。
- **剛跑完的完整通過能蓋掉先前的沒過**:成立。
- **看到紅先記的那筆由同次結果取代、一次驗收一筆**:成立。插入改成按時間找位置,但剛記的那筆實際上仍在最後,pop 照常運作。
- **還沒看到紅就中斷時保留先前結果**:沒改,成立。
- **讀不懂紀錄就擋**:沒改,成立。
- **工作目錄多出驗收(沒分岔)算較新**:成立。提交的是先記的那筆、同一秒結束時,靠略過 `unfinished` 和比對 `result`,新測試有蓋到。

## 特別追的幾條

- **找先後的鍵**:同一 run 重判會有重複鍵,`setdefault` 取第一次出現的位置,沒看到錯的結果。`runs` 或 `feature_runs` 被留著沒換時,它原本的歷史筆數還在。
- **舊版紀錄與截斷**:基底版本寫的歷史已有 `run_id` 和 `ended`。找不到時退回比時間,會重新受時鐘影響,只在手改或清過歷史時發生。
- **其他直接比時間的地方**:判先後的只剩 `_e2e_not_before` 的退路、`_e2e_later` 和 `last()`。
- **新測試改壞會不會紅**(讀碼推論,沒實際改壞):拿掉分岔判定、拿掉 `unfinished` 略過、拿掉鍵裡的 `result`、把整套與按功能任一處改回比時間,都有對應案例會紅。
- **`test_017` 改掉的那格**:原本守「剛跑完的沒過蓋掉時間較晚的先前結果」,現在只守「先前時間在未來」。過去但較晚的情況改為保留,是這次的設計。

## 固定席筆記

- **guard-kill、bound-tests-gate、pitfalls-code-loop、lumos-cli-read、lumos-cli-lifecycle、loop-convergence-recording**:不影響。修補只動 Android/iOS 驗收的函式,沒碰這些合約綁的路徑。
- **測試執行器**:不影響。只新增和修改測試函式。
- **測試假綠形態**:不影響。改到的端到端案例仍有「前置」斷言。
- **只列名的其餘節點**:不影響,理由同第一組;我沒有逐篇打開。
- **`android-e2e-acceptance`(這次改到的家)**:新 `WHY:` 行與分岔那條路不符,見 F2。

## 沒驗的範圍

- 沒跑測試總檔、驗收腳本、建置或模擬器。
- `fix-check`、簽章與帳本檔沒有核對。
- iOS 只靠共用函式推得,沒有單獨跑。

我的臨時目錄已刪,沒有留下背景程序。
