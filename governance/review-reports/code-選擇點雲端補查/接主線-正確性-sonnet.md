severity: minor

### F1 部分複製的專案跑雲端補查時,兩套說法給的補法不一樣,補查那句照做補不齊
severity: minor
blocking: 否
file: `scripts/lumos:124518`
引句:「入口不准 git 自己連遠端。這兩件都碰到補查的最底層,所以併的時候讓保護包在新的餵輸入入口外面,批次讀取照樣重試、讀不到就擋。」
依據: `repro: python3.14 -I <該版 lumos> choice-ci --repo <blob:none 的部分複製> --diff <main>..<feat> --push-remote origin --pushed-ref refs/heads/feat`
```
=== 3ce81d719
[choice-ci] ✗ — 選擇點沒查成:git 讀取失敗(重試過一次):git diff …(離開碼 128)
        → 重跑這個工作;…就是歷史沒取完整:在有完整歷史的地方查,或 git fetch --refetch 補齊
沒查成:[缺物件] 要讀的舊版內容本機沒有(2 次)…
    git -C '…/part3' fetch --refetch --no-filter origin
rc=2
=== 9318bbbe7(同一個案例;git 自己連遠端補抓,照常判定)
[choice-ci] ✗ — 選擇點 1 行沒有有效處置 …
rc=1
=== 另跑(git 2.54.0):部分複製裡缺的物件數
git fetch --refetch 之後:1
git fetch --refetch --no-filter 之後:0
```
- **輸入與路徑**:部分複製的專案,改動前那一版的檔案內容本機沒有。`diff` 讀失敗兩次後,走 `_choice_ci_lost_text` 的「讀取失敗」那支;指令結束時 `_git_missing_judge` 再印一段。
- **壞在哪**:第一段叫人「重跑」或 `git fetch --refetch`。重跑不會變;`--refetch` 會沿用原本的過濾條件,缺的內容仍然缺。下面第二段的指令(多了 `--no-filter`)才補得齊。
- **離開碼**:這時是 2,不是 `cmd_choice_ci` 說明裡「1=擋、2=參數不對」的 1。仍是擋,沒有變成放行。
- **範圍**:雲端流程通常取完整歷史,主要是在部分複製裡手動跑才會碰到。
- **歸因**:合併造成。「入口不准連遠端」來自主線;3c87cf6f2 沒有 `choice-ci`,這個案例跑不了。

### 其他要判的項目(沒有發現問題)
- **餵輸入加保護**:兩支批次讀取與 `_lens_git` 的 `once()` 都包在 `_git_reread` 裡。`_run_fed` 每次呼叫都新開暫存檔重寫,所以重試拿到完整輸入。
- **連遠端**:`_ss_ask_mains` 的 `ls-remote` 有還原使用者的連線設定,也在 `_GIT_LOOSE` 放行名單上。
- **新走得到的函式**:靜態比對 9318bbbe7 與 3ce81d719,多出的多半是名字上走得到(工作樹收尾、缺物件判定)。我沒看到會在補查期間誤擋的正常路徑。
- **逾時**:`diff` 準備索引複本的時間會從該次上限扣掉。補查比的是兩個版本之間,不走複本那條路。重試沿用同一個上限,接主線前就是這樣。
- **考題**:`_ckx_fed`、`_ckg_spawns`、`_GEE_OWN_BOX` 的改法沒看到放寬。`_GFI_KNOWN` 拿掉的那條屬實,`_choice_generated_known` 讀不到時是丟例外,不是當成空的。S10 假現場補的 `gate_mode` 全回 `off`,不影響它原本要驗的斷言。
- **流程檔清單**:`_ci_state` 的 `want` 兩邊的步驟都在。`tail.yml` 是六道檢查,跟說明檔一致。指令數量我沒有另外數。

沒有跑任何考題(照規則)。臨時目錄已刪。
