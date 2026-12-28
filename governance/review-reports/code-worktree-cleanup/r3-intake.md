# r3 收貨

兩席(正確性、資安)都交回才收;`git status` 沒有席位動過的痕跡。正確性席六句引句全數錨定;資安席零發現、沒有引句。
模型核對:兩席逐字稿的回答都是 claude-sonnet-5-6。沒派外家,結論只代表單一家族視角。

## 重現表

| 編號 | 誰報的 | 一句 | 重現 |
|---|---|---|---|
| F1 | 正確性 | 守衛收窄後,清單交給包一層的函式時,`gc` 後面接 f 字串或變數就漏 | HIT,新考題三種寫法在修前都漏 |
| F2 | 正確性 | 沒看到 git 時的 remove、move 沒有考題 | HIT,拿掉照綠 |
| F3 | 正確性 | 舊 git 那一題沒有前置斷言證明走進退路 | HIT |
| F4 | 正確性 | shell 的 `${GIT:-git}`、`$(command -v git)`、`$GitExe`、陣列抓不到 | HIT |
| F5 | 正確性 | `$GITHUB_…` 後面接 gc 會誤中 | HIT,改成刻意的行為,見修法 |
| F6 | 正確性 | 一般清單仍有被當指令的,筆記說法比實際寬 | HIT |

證據包那一筆(`Ef699fedc6d8b`)兩席都判誤報或範圍外。

## 先查世界

同一類(守衛猜「這是不是 git 指令」)連三輪:第一輪猜太窄會漏、第二輪放寬後誤報、收窄又漏。查了別人怎麼處理:
- PRIOR-ART:Error Prone 的 RestrictedApi 整個禁掉,每個例外在呼叫處明寫、逐處過目,不讓規則判斷用得對不對。https://errorprone.info/bugpattern/RestrictedApi
- PRIOR-ART:bandit 的行內放行要點名規則、寫理由。https://bandit.readthedocs.io/en/latest/config.html

## 修法

- 換形狀,不再猜:F1、F2、F4、F5、F6 同一個根因。看到單獨成字的 gc、maintenance,或 worktree 後面不認得的字,一律擋;shell 的執行檔放任何變數或代換都算;JS 單獨成字也算。跟 git 無關的,在那一行尾端寫 `# wtclean-ok: 理由`;那一行看得到 git 這個字的不准這樣放行。第二輪加的位置判斷與方法名排除整段刪掉。
- F5:`echo "$GITHUB_X" gc` 會被擋,是刻意的,寫理由就過。整個專案掃過 0 處命中,一個例外都不用寫。
- F3:假 git 的紀錄裡要看得到兩次解鎖、四次以上移除。

## 修補自己的驗證

改壞 18 處(收尾 2、假 git 1、守衛 15),全部會紅。整組 `t_wtclean` 112 過、0 敗。產品程式沒動。

機檢:test-gap 正確性-sonnet#F2,正確性-sonnet#F3
