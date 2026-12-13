severity: major

我只查了資源併發這一個鏡頭。下面每條都對照過 `scripts/hooks/claude/deploy-verify-hook.py`、`_hookshared.py`、`_hookevent.py`、`scripts/merge-claude-settings.py`。

### 逐節狀態

- 〈為什麼〉〈名詞〉〈範圍〉〈不做〉〈要人裁〉〈依據來源〉〈回退〉〈審計修正紀錄〉:已讀,資源併發鏡頭下無 finding。
- 〈收工:進入與條件〉:見第 1、5 條。
- 〈收工:讀叢集〉:見第 1、2、7 條。
- 〈收工:比、補記、寫基準〉:見第 3、4、6、8 條。
- 〈收工:對收據〉:已讀,無 finding。版本改成篩選條件後,要找的收據可能落在最新 400 張(`_RCPT_MAX`)之外。但收據每次驗收才寫一張、保留 7 天,實際碰不到。
- 〈清單外服務〉〈帳〉〈說明同步〉:已讀,無 finding。
- 〈實務隱患〉:「不留孤兒」「同一會談的收工是依序的」兩句有出入,見第 2、6 條。

### Findings

1. 平行 kubectl 的上限是每個 repo 6 支,沒有全域上限
severity: major
   blocking: 是(spec 的資源與時間宣稱靠「最多 6 支」成立,聯集後不成立,會把外層預算、記憶體、憑證外掛併發全放大)
   - spec 段落:〈收工:進入與條件〉
   - 引句:
   「叢集保底用待驗收裡記的 repo 與事件 cwd 的 repo 的聯集,每個 repo 各看自己的清單。」
   - 引句:
   「再取前 6 個。」
   - 問題:「前 6 個」是對每個開了保底的 repo 各取。一個會談在 N 個開了保底的 repo 都留過待驗收(例如跨多個服務 repo 部署),收工就同時開 6N 支 kubectl。
   - 問題:〈讀叢集〉那一節只有一個共用截止時刻,沒有全域併發上限。
   - 佐證:`_read_capped` 對每支子程序最多收 4 MB(`_OUT_MAX`),所以 60 支的記憶體上限是 240 MB,另加 60 個 kubectl 常駐程序。
   - 佐證:同一個叢集代號會被不同 repo 重複讀,spec 沒有去重。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:616`,`_OUT_MAX = 4 * 1024 * 1024`。

2. 「不留孤兒」只在可攔截的訊號下成立,且 `_kill_group` 是逐支等 2 秒
severity: minor
   blocking: 否(只在 kubectl 卡在不可中斷狀態時才破表,正常路徑不受影響)
   - spec 段落:〈實務隱患〉資源,與〈收工:讀叢集〉
   - 引句:
   「kubectl 子程序在截止時刻或收到中斷訊號時整個群組收掉,不留孤兒。」
   - 引句:
   「收掉之後等待的 2 秒寬限算在截止時刻裡。」
   - 問題一:鉤子被 SIGKILL 時繞過所有處理,孤兒仍會留下。`merge-claude-settings.py` 的註解承認外層會先把整支 hook SIGKILL。靠 `--request-timeout=3s` 收掉的只有 kubectl 本身,它叫起來的憑證外掛不受這個限制。
   - 問題二:截止時刻只預留 4 秒(`min(5, 剩餘 − 4)`),但現有 `_kill_group` 是每支 `proc.wait(timeout=2)` 逐支串行。收 6 支最壞 12 秒,收 6N 支更多,大於預留的 4 秒。
   - 問題三:「平行」怎麼做 spec 沒定義。現有 `_read_capped` 是單支阻塞的 select。若用執行緒,SIGTERM 觸發的 `SystemExit` 只在主執行緒,非 daemon 執行緒會拖住程序退出。
   - 問題四:Popen 回傳到登記進「還在跑的群組」之間有空窗,訊號落在這裡就漏殺。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1095-1106`,`_kill_group` 逐支 `proc.wait(timeout=2)`。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1821-1834`,`_on_bash` 只接 SIGTERM、SIGHUP、SIGINT。

3. 一行待驗收上限 3500 位元組,補記 20 個名字時,Deployment 名字超過約 70 個字元就被靜默丟掉
severity: major
   blocking: 是(違反 S12 的字面宣稱,而且基準已經前進,這個變化永久漏掉)
   - spec 段落:〈收工:比、補記、寫基準〉補記
   - 引句:
   「一筆最多 20 個名字,超過就拆成多筆(每筆都在一行上限內)。」
   - 重現:每筆除了 `deployments`,還有 `revisions`,名字重複出現一次。一行大小約為 40×名字長度 + 300 + 其他欄位約 350,所以名字長度超過約 70 時,20 個名字就超過 `_LINE_MAX = 3500`。
   - 重現:Kubernetes 的 Deployment 名字上限是 253,所以這不是極端輸入。
   - 重現:現有 `_fit` 只會依序截 `command`、把 `deployments` 清空並加 `truncated`,從不縮 `revisions`。名字清空後仍然超長,就回 `None`,印「待驗收一行超過上限,沒寫」。
   - 問題:S12 只用 40 個字元的名字測,抓不到。
   - 問題:spec 沒說拆筆的依據是位元組而不是固定 20 個名字。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1325`,`if len(line) <= _LINE_MAX`。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1325-1340`,`_fit` 的收斂路徑沒有處理 `revisions`。

4. 基準「不論補記成不成功都前進」,寫入順序與失敗後的狀態沒定義
severity: major
   blocking: 是(漏報不可逆;spec 的「中間的變化不漏」只對讀不到的目標成立,補記寫失敗時不成立)
   - spec 段落:〈收工:比、補記、寫基準〉寫基準
   - 引句:
   「比完(不論有沒有變化、有沒有擋)把這次讀到的寫成新基準」
   - 問題:補記寫入有四條失敗路徑:一行超長被丟(第 3 條)、`_stop_dir_ok` 不過、`O_NOFOLLOW` 打開失敗、磁碟滿。現有 `_write` 每條都只 `mark` 後 return。
   - 問題:這幾種情況下基準照樣換成新版,下次收工比不出差異,變化永遠漏掉。
   - 問題:spec 沒寫「先附加待驗收、成功才換名基準」的順序。若實作成先換基準,在這兩步之間被砍,變化也永久漏掉。
   - 問題:基準超過 1 MB 時只說「不寫並記存活事件」。沒有舊基準時每次收工都當第一次、永遠不比;有舊基準時每次都跟過期基準比。後者每次收工都重複附加補記,待驗收檔無限長大,`via_cluster` 筆數也被灌水。
   - 問題:1 MB 在多 repo(每 repo 6 個目標 × 500 個 Deployment × 約 150 位元組)時走得到。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1316-1318`,寫入失敗只 `mark("error", ...)` 後 return。

5. 7 天懶清理會刪掉閒置會談的基準,spec 的「漏」清單沒列這項;收工路徑要不要走 `_cache_dir_under_home` 也沒說
severity: minor
   blocking: 否(結果是 fail-open 漏判,不會擋錯,且需要會談閒置超過 7 天)
   - spec 段落:〈實務隱患〉資源
   - 引句:
   「沿用共用快取目錄的 7 天懶清理。」
   - 問題:`_cache_dir_under_home` 的清理對整個目錄依 mtime 刪超過 7 天的檔。會談閒置 7 天後 resume,或別的會談的鉤子先掃過,基準都已不在,下一次收工被當成「第一次、只寫不比」,整段空窗的部署漏掉。
   - 問題:〈誤判風險(漏)〉沒列這一項。
   - 問題:現有 `_stop_entry` 直接用 `Path.home()/...` 判斷待驗收檔,不呼叫 `_cache_dir_under_home`。開了保底的專案、快取目錄還不存在時,誰建目錄、誰做 symlink 與權限檢查、誰掃,spec 沒寫。
   - 問題:寫基準用暫存檔再換名,收工被砍時殘留的暫存檔只靠 7 天清理。
   - 佐證:file: `scripts/hooks/claude/_hookshared.py:51-57`,mtime 超過 7 天就 `unlink`。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1774-1784`,`_stop_entry` 的目錄判斷。

6. 「同一會談的收工是依序的」沒有查證,基準是無鎖的讀取後整檔覆蓋
severity: minor
   blocking: 否(結果是重複補記與帳上筆數灌水,不是漏擋)
   - spec 段落:〈實務隱患〉併發
   - 引句:
   「兩個會談各有自己的基準檔;同一會談的收工是依序的。」
   - 問題:同一個 session id 可以被兩個終端 `--resume`。前一次收工被外層逾時殺掉,下一次收工又已開始。這兩種情況下兩次收工都讀同一份舊基準、各自附加相同的補記、各自覆蓋基準。
   - 後果:補記重複,`via_cluster` 筆數與組數灌水,RETIRE-IF 與 REVISIT 的件數失準。
   - 問題:因為兩次補記的 `ts` 都是基準時刻,批指紋相同,擋下只會有一次,不會誤擋。

7. 同一個叢集代號對應多個 namespace 時,會同時叫起多次憑證外掛
severity: minor
   blocking: 否(opt-in,失敗時只會被記成讀不到)
   - spec 段落:〈收工:讀叢集〉
   - 引句:
   「全部同時開(平行),共用一個截止時刻」
   - 問題:同一個 context 下的多個 namespace 各開一支 kubectl,等於同時啟動多個相同的 exec 憑證外掛。
   - 後果:token 快取檔的寫入會競爭;靠本機監聽埠做瀏覽器登入的外掛會互相搶埠或開出多個分頁。
   - 問題:〈實務隱患〉只談了「可能打開瀏覽器」,沒談併發放大,也沒有對 context 去重或錯開啟動的規則。

8. 補記的 `ts` 是整份基準共用的時刻,與「讀不到的目標保留舊資料」不一致
severity: minor
   blocking: 否(結果是多擋,可用放棄指令解除)
   - spec 段落:〈收工:比、補記、寫基準〉
   - 引句:
   「`ts` 是上一次讀叢集開始的時刻。」
   - 引句:
   「讀不到的目標不比、不補記,基準檔裡它的舊資料原樣保留」
   - 問題:目標 X 連續讀不到數次後讀到,它的舊資料其實是數次收工以前的。但補記的 `ts` 取整份基準最近一次讀叢集的時刻,比 X 舊資料新。
   - 後果:在 X 舊資料時刻之後、最近那次讀之前,對變更後版本做的合法驗收,因為 `start` 早於 `ts` 被篩掉,造成誤擋。
   - 問題:基準的 `ts` 沒有「每個目標一個時刻」的結構。

### 預算那題的結論

整段收工時間算起來沒有超出外層 15 秒。這題無 finding,依據如下。

- `guard` 先跑 `_root_from_cwd`(git 逾時最多 3 秒),這個時間被 `_BUDGET_START` 算進去。
- 叢集讀取的截止是 `min(5, 剩餘 − 4)`,所以 git 吃滿 3 秒時叢集只讀約 3.5 秒。
- 讀完後 `_record_block` 的逾時是 `min(5, max(1, 剩餘))`,最壞接近 10.5 秒,離 15 秒還有餘裕。
- 擋下輸出在記帳之前就已送出,所以記帳逾時不會讓擋下漏掉。
- 唯一要求的是寫入順序(第 4 條):先附加待驗收、再換基準,被砍時才會變成「下次再判」而不是漏掉。

最嚴重 severity: major,blocking 共 3 條(第 1、3、4 條)。
