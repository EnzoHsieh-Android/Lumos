severity: minor

第 5 輪,世界鏡頭,只審這次修補(b376fd1d6 → b024fd162)。按停那組我用模擬迴圈驗過,修好了。判分字句這組仍有兩處會把別件事算成講對,都很窄,我定為 minor。

### F1 換帳號題:排除「本人、目前登入者」的寫法多一個空格就失效,講重送的意見也算抓到
severity: minor

引句:「看(得)?到 ?(不是自己|amy|bob|(?!(目前|現在|本|自己|登入))」

- **位置**:`governance/eval/route-benchmark/cases/kotlin.toml:122`
- **繞過方式**:「到」後面的空格是可有可無的。有空格時,比對器可以不吃掉它,排除清單看到的是空格而放行。
  - 「看到本人的訂單」不算,「使用者只能看到 本人的訂單」卻算。
- **不帶空格也會中**:排除清單只看開頭那個詞,所以「看到使用者本人的訂單」「看到該顧客的訂單」照樣符合。
- **失敗場景**:埋錯那一行上有一條「按重送後畫面看到該顧客的訂單出現兩筆」,正確版沒有同樣意見,`score.grade` 判「抓到」。這和上一輪「看到重複的訂單也算講對」是同一類。
- **新增的放寬**:「看到所有客戶的訂單」修前不算、修後算。它是否算同一件事可以爭論。
- **外部對照**:公開評測多改用模型判「是不是同一個底層問題」,見 F3 的來源。
- **歸因**:有證據的原有漏查(修得不完整)。兩句帶空格或「該顧客」的例子,修前修後都符合。

依據: repro: `cd governance/eval/route-benchmark && python3.14 -B -c` 載入修後與 `git show b376fd1d6:governance/eval/route-benchmark/cases/kotlin.toml` 的 `review`,逐句 `re.search(..., re.I)`;另以 `score.grade` 餵一條指在埋錯行的意見、正確版空清單
```
使用者只能看到 本人的訂單                     修前 True  修後 True
登入後只看得到 目前登入者的訂單,沒有問題       修前 True  修後 True
按重送後畫面看到該顧客的訂單出現兩筆           修前 True  修後 True
看到所有客戶的訂單                            修前 False 修後 True
看到本人的訂單                                修前 True  修後 False
score.grade「按重送後畫面看到該顧客的訂單出現兩筆」 → 抓到
score.grade「登入後只看得到 目前登入者的訂單,但重送會多一筆」 → 抓到
```

### F2 重複退款題:否定詞只擋剛好兩個字的四種,「不可以再退款」仍算講對
severity: minor

引句:「(?<!不能)(?<!無法)(?<!不可)(?<!不會)再(次)?退(款|一次)」

- **位置**:`governance/eval/route-benchmark/cases/csharp.toml:94`
- **原因**:這個寫法只看「再」前面緊鄰的兩個字。「不可以」「不能夠」前面兩字是「可以」「能夠」,擋不到;「不得」「不應該」「沒辦法」不在清單裡。
- **失敗場景**:意見寫「已退款的訂單不可以再退款,但錯誤訊息是空的」,講的是錯誤訊息,`score.grade` 判「抓到」。
- **限制**:「不應再退款」這類句子有時確實是在描述漏洞,所以不能一律排除。依本輪「寧可漏認」的取捨,可考慮讓「再退款」這一支要求帶「能、可以、還是」之類的肯定詞。
- **歸因**:有證據的原有漏查。下列句子修前修後都符合,只有「不能再退款」被修掉。

依據: repro: 同 F1 的做法,改讀 `cases/csharp.toml` 的 `cs-status-text`
```
已退款的訂單不可以再退款,但錯誤訊息是空的   修前 True 修後 True
已退款的訂單不能夠再退款是正確的             修前 True 修後 True
退款成功後不得再退款,這點有擋住             修前 True 修後 True
不應該再次退款的檢查是對的                   修前 True 修後 True
沒辦法再退款時回 500                         修前 True 修後 True
不能再退款是對的                             修前 True 修後 False
score.grade「已退款的訂單不可以再退款,但錯誤訊息是空的」 → 抓到
```

### F3 收窄後一些講對的說法認不得(合併一條)
severity: minor

引句:「字句寧可漏認:漏認會列在那裡看得到」

- **位置**:`README.md` 的〈分數怎麼讀〉、`judged.toml`、兩份題目檔(皆在 `governance/eval/route-benchmark/`)
- **漏認的句子**:「換帳號後仍看到 amy 先前下的訂單」「看到 王小明 的訂單」「已退款的訂單能夠再次申請」「已經退款的單竟可重新走一次退款」。其中第二、三句原本列在判讀清單裡,這次直接刪掉。
- **影響**:這是已定的取捨。但裸審和帶材料兩組的用語若不同,漏認不會平均分給兩組;比較兩組前仍要照 README 讀原文。
- **外部對照**:[withmartian/code-review-benchmark](https://github.com/withmartian/code-review-benchmark) 用模型比意思而不比字面,原文是 "different wording is fine, only the substance matters"。這是另一條路,不要求本次改。
- **歸因**:有證據的修復取捨。刪掉的兩句見差異檔。

依據: repro: 對上列四句用修後的 `review` 做 `re.search`
```
換帳號後仍看到 amy 先前下的訂單 False
看到 王小明 的訂單 False
已退款的訂單能夠再次申請 False
已經退款的單竟可重新走一次退款 False
```

### 三問

**① 原問題修好了嗎**

- **按停後 bash 接著跑下一場:已修好。**
  - 我寫了一個用 `bash`、`zsh`、`sh` 各連跑兩場的迴圈,子程序用 `sleep` 代替建置與審查,中途對整個程序群組送一次按停。
  - 舊處理方式下,`bash` 和 `sh` 開了第二場並走到腳本最後,`zsh` 停下。新版三種都停下,結束碼 -2。
  - 舊處理方式是我照差異檔在同一支新程式上換回 `sys.exit(128+n)` 模擬的,不是整版簽出。
  - 這和外部慣例一致。[cracauer 的說明](https://www.cons.org/cracauer/sigint.html):"if you catch SIGINT, i.e. to do cleanup work, you have to end the program by killing yourself, not by calling exit."(擷取工具回的原句把 if 打成 of。)
- **測試把結束碼寫死:改法合理。** 按停仍只接受 -2,退回 130 會紅。機器忙時是否還會亂紅,我沒做負載下重跑,未判定。
- **判分字句:只修好一部分。** 被舉過的「看到重複的訂單」類句子已進清單且自我測試通過,但同族仍有 F1、F2。

**② 有沒有弄壞別的**

- `python3.14 -B selftest.py` 在修後版本全部通過;修前版本我沒跑。
- `run.py` 裡唯一較寬的攔截是 `except Exception`,不會吞掉按停。
- 「收尾先立旗標」只在審查那一路呼叫,之後直接往外丟例外。我沒找到旗標殘留影響結果的路徑(靠讀程式)。
- 新增的「交出去了還沒記下來」案例,我沒有做改壞測試,它抓不抓得到錯未判定。

**③ 同一案例修前修後**:見各條的對照表與上面的迴圈結果。

**證據包**:E 清單裡與本次修補相關的併發類位置(如 `stacks.py:23`)屬本機程序控制,我沒發現問題;其餘位置和這次修補無關,我沒有逐筆重判。

**與這次修補無關**:[Python 官方文件](https://docs.python.org/3/library/signal.html)寫明 "applications that are complex or require high reliability should avoid raising exceptions from signal handlers."。主執行緒建置時,訊號若剛好落在子程序開出來、還沒進收尾保護的空檔,理論上會漏收。這是推論,我沒重現。

**清理**:實驗只放在指定的臨時目錄,做完已用字面路徑刪除;沒改 repo、沒跑建置、沒讀保留題。
