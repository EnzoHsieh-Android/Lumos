severity: minor

查下來沒有擋推送等級的問題。我在假家目錄照捷徑、775 兩種修法各貼一次,下一次都正常(捷徑那次離開碼 0,775 那次離開碼 0)。`.local` 是捷徑時,更新步驟第 3 步的 `find … lsof` 指令抓得到握鎖的程序。計劃的 S1–S8 都對得到程式。下面是 4 條小問題。

### F1 只跑健檢的紀錄過了 36 小時,看門狗與健檢會說它是「最後一次跑完」

severity: minor
blocking: 否

引句:「elif [ -n "$partial" ]; then」

依據: repro: 假家目錄放一份 `mode=partial`、`finished_at` 為 40 小時前、`last_full` 為 2026-12-01 的健康紀錄,跑 `wrapper-watchdog.sh`(通知換成空函式,醒著時間設為空)

```
[2026-12-28 02:02:29] 每日治理 wrapper 超過 36 小時沒跑完(最後一次 2026-12-26T02:02:29Z)——第 3-5 步可能整批沒跑,而它不會自己喊。
rc=0
```

- 逾期分支(`governance/wrapper-watchdog.sh:344`)排在「只跑一部分」分支前面,印的是那次只跑健檢的時間。
- 實際上次完整跑完是 12-01,原因與修法也一起不見了。
- `scripts/lumos:4118` 的健檢同樣先判逾期,印「最後一次跑完 {_fin}」。這一側是讀程式判斷,沒有實跑。
- 什麼時候會發生:只跑健檢之後,接下來幾天都走到不寫健康紀錄的路(舊版鎖、判不出),或排程停了。
- 仍然會喊,所以只是訊息講錯。測試只用當下時間的 partial 紀錄,沒守這一格。

### F2 舊題備份寫到一半中斷後,之後每次重封都被擋,訊息沒說怎麼解

severity: minor
blocking: 否

引句:「舊題備份不成,{spare.name} 的內容對不上;沒有換掉舊題」

依據: repro: 在暫存資料夾放 `csharp.sealed`,再放一份同指紋檔名但內容只有一半的備份,呼叫 `run.keep_old`

```
CaseError 舊題備份不成,csharp-舊題-8fa970c46907.sealed 的內容對不上;沒有換掉舊題
```

- 走法:`keep_old` 用 `"xb"` 開檔,寫到一半磁碟滿,半個備份檔留在原地。
- 下次重跑得到 `FileExistsError`,被略過,接著比對不符,永遠停在這裡。舊題沒事,但要人自己猜出該刪哪個檔。
- 同一段的 `OSError`(資料夾唯讀、磁碟滿)沒有接。`main` 只接 `CaseError` 與 `StackError`,所以印的是 traceback,不是「封存沒做完」。這一點是讀程式判斷。

### F3 「保留題不能放在 repo 裡」在 macOS 上換個大小寫就繞得過

severity: minor
blocking: 否

引句:「if any(folder.resolve().is_relative_to(t) for t in worktrees()):」

依據: repro: 把 repo 路徑裡的 `lumos-toolchain` 改成大寫,依序印「資料夾存在、被判在工作樹裡、其實是同一個資料夾」

```
True False True
```

- `resolve()` 不會把大小寫改回磁碟上的寫法,字串比對就判不在 repo 裡,保留題可以封進 repo。
- 要人打錯大小寫才會遇到,機率低。用 `samefile` 逐層比可以擋住;整跑鎖那邊已經因為同一類問題改用檔案編號。

### F4 保留題量不成時的提示叫人直接用 `--seal` 重封,照做會被新的檢查擋下

severity: minor
blocking: 否

引句:「題目或參考版改過就要先用 --seal 重封」

依據: file: `governance/eval/route-benchmark/run.py:296`

- 會走到這句的情況,封存處一定已經有舊題。
- 照這句只加 `--seal`,會停在「這裡已經有一份舊題」,還要再加 `--replace 新題數`。
- 停下時的訊息有講怎麼做,所以只是多跑一次。

### 固定席筆記與證據逐筆
- **固定席**:design-loop、guard-kill、測試假綠形態的合約行,這份 diff 沒碰到它們守的行為。排程整跑鎖、每日治理看門狗、從零專案考題的內容跟程式一致,只有上面 F1、F4 兩處訊息不精確。其餘只列名的節點沒有逐篇讀。
- **誤報**: E066946fc2d0e, E008902253bf6, Ede33d44ac6e9 理由:第一筆是短命的 python 程序;第二筆用了 `with`;第三筆在 `finally` 裡關檔,`sys.exit(15)` 也會走到。
- **E0f0c12916df8、Efd5da2dd1c6e**:表態記錄的兩個答案我沒找到反例。
- **舊位置與新狀態**:除了計劃類的歷史筆記,我搜到的程式與現行文件沒有還指舊鎖位置的。讀健康紀錄的只有看門狗與健檢,兩邊都認得 `partial`。本機帳名單也加了 `partial`。

### 沒做的事
- 整套測試與單支測試都沒跑。
- 重封的完整流程(含逐題證明)沒跑,只直接呼叫了備份那一支。
- 沒碰 `~/harness/lumos-route-holdout`。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-例行檢查不停跑與重封防呆/整合-sonnet` 已刪。

最高等級:minor
