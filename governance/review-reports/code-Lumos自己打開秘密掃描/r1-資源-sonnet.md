severity: major

## F1 超過上限的檔被整支串流讀過,只為了拿開頭 262 個位元組,大範圍推送因此逾時擋下
severity: major
blocking: 是
依據: repro: 在 HEAD=756344075 的 `clone --shared` 副本裡載入 `scripts/lumos`,依序呼叫 `_ss_count(HEAD --not HEAD~N)`、`_ss_read_blobs(repo, [], files, now+55)`、`_ss_read_big(repo, tmp, [], blobs, now+55)` 並各自計時
```
HEAD~10:  files-not-read=10 of 838;       read_blobs 1.2s; read_big 0.6s  -> ok
HEAD~50:  files-not-read=2677 of 4559;    read_blobs 2.5s; read_big 20.5s -> ok
HEAD~100: files-not-read=5951 of 7833;    read_blobs 4.1s; read_big 55.0s -> 讀大檔時逾時
HEAD~200: files-not-read=13536 of 15418;  read_blobs 1.5s; read_big 55.0s -> 讀大檔時逾時
```
引句:「oids = [o for o in blobs["order"] if blobs["got"].get(o) is None]」

1. 位置是 `scripts/lumos` 的 `_ss_read_big`。
2. 單檔上限是 2MB,整批上限是 64MB。整批滿了之後,後面的小檔也算「沒讀」,全部進這支函式。
3. 沒有命中的檔只需要開頭來認壓縮檔,實際上卻把整份內容從 `git cat-file` 讀完。
4. 這個 repo 的治理帳 26MB、審查帳 11MB、主程式 7.7MB。HEAD~200(1473 筆提交)超過 2MB 的內容合計約 26GB。
5. 改動前沒有這一步,這些檔只列成「太大沒看內容」。改動後,逾時會擋下推送,雲端那一步同樣會紅,只是上限是 300 秒。
6. 量測時機器負載 140 到 170,絕對秒數偏高。一般大小的範圍(HEAD~10)這一步只要 0.6 秒。
7. 這比計劃寫的更嚴重:它是跟金鑰無關的固定成本,會隨範圍內的大檔版本數一直長。
8. 修的方向:沒命中的大檔用別的方式拿開頭,或讓認壓縮檔這一步逾時只算「沒看」,不算沒掃。

## F2 讀大檔那一步失敗時,工具已經抓到的命中整批不見
severity: major
blocking: 是
依據: repro: 小倉庫一筆提交放一把假金鑰(用把關模組自己的探針假值)加一支 3.4MB 的檔;呼叫 `cmd_secret_scan(diff_range='HEAD~1..HEAD')`;第二次注入「時間剛好在 `_ss_read_big` 用完」
```
== normal
擋下:秘密掃描——這次要掃的 1 筆提交裡有 1 筆命中還沒放行
  - k.txt 第 1 行 [github-pat] 提交 85cbe2ea 指紋 secret:7aa0688675656cc8
rc 1
== slow
[注入] 進 _ss_read_big 時工具已抓到 1 筆
擋下:秘密掃描——沒掃:逾時(叫工具這一段用了 2.3 秒、上限 60 秒;讀大檔時逾時)
接下來(擇一):
  1. 這一次整道略過(會記進治理帳):
      LUMOS_SKIP_SECRET_SCAN=1 git push
rc 1
```
引句:「big = _ss_read_big(repo_root, tmp, hits, blobs, deadline)」

1. 這一行在 `try … except _SsNotScanned` 的外面,所以 `unfinished`「已經抓到的照列」的保護蓋不到它。
2. 使用者看到的只有「逾時」,第一個出路是整道略過。照做的話,一把已經被抓到的金鑰就推上公開 repo。
3. 跟 F1 合起來看,大範圍推送正好最容易走到這條路。
4. 同一個 `try` 裡的 `if e.timed_out: raise` 也會在逾時時丟掉命中。warn 模式下這代表命中不顯示、照樣放行。

## F3 問遠端主線時蓋掉使用者的 GIT_SSH,問不到就退回整段歷史掃
severity: minor
blocking: 否
依據: repro: `GIT_SSH=<記錄被叫次數的包裝腳本> python3.14` 呼叫 `_ss_ask_mains(repo, 'far', 20)`,`far` 是 `ssh://` 網址
```
mains [] 0.2s
包裝被叫次數:        0
```
引句:「ssh = os.environ.get("GIT_SSH_COMMAND")」

1. 只看 `GIT_SSH_COMMAND` 和 `core.sshCommand`,兩個都沒有就填 `ssh`。
2. 接著設的 `GIT_SSH_COMMAND` 優先於 `GIT_SSH`,所以靠 `GIT_SSH` 指定金鑰或代理的人,平常推得上去,這裡卻問不到。
3. 本機參照過期時,這會退成整段歷史掃。在這個 repo 上幾乎必然逾時,出路是照訊息先 `git fetch`。
4. ⚠ 用 plink 這類不認得 `-oBatchMode=yes` 的 ssh 程式,照程式看會同樣問不到,我沒實跑。

## 資源鏡頭其他三問的結果
1. **子程序與暫存**:`git ls-remote` 的 ssh 換成睡 40 秒的假程式,10 秒逾時後程序已收掉。中途送 SIGTERM,離開碼 143,ssh 已收掉,暫存資料夾沒有殘留。`_ss_git_stream` 與 gitleaks 走同一套登記收尾,這兩條只讀了程式,沒另外實跑。
2. **端到端時間**:HEAD~10(41 筆提交)新版跑過兩次,一次 46 秒內完成,一次 60 秒逾時(「算指紋時時間用完了」,總牆鐘 68 秒)。舊版同範圍 57 秒。負載太高,我沒辦法據此判定是這次改動造成的,也沒辦法驗證計劃的 5 秒/30 秒門檻。建議在閒置機器上重量 HEAD~10 與 HEAD~50。
3. **翻倍輸入**:大檔有命中時,`_SsPick` 逐行處理,時間與記憶體大致線性。16MB 全換行是 10.1 秒、242MB;32MB 是 17.7 秒、430MB。這是極端輸入,不另列發現。
4. **跨多個分支**:問主線的結果(含問不到)整次推送只問一次,那 10 秒不算進掃描預算。

## 證據包逐筆
- `誤報: E85adb2447aae, E712ff216671d 理由:都是 with 區塊內開檔,離開時自動關閉。`
- `誤報: E59184ba31f29 理由:開檔在 with 內,子程序有登記、有計時器、由 _lint_wait 收掉。`
- `誤報: E131382efe64d, E0022ff702762 理由:寫清單檔用的 with 開檔,沒有資源外洩。`
- `誤報: Eb69420d34376 理由:模組層開關在 try/finally 裡還原,單一程序依序執行,屬範圍外的併發類。`
- `secret-scan` 那筆「太大或讀不到的檔 1 支」沒有對應的編號,本報告不判。

## 固定席節點
派工附的參考資料寫明這次沒附固定席節點,沒有可逐條作答的項目。`.warming` 鎖檔在那個路徑上不存在,我沒有刪任何鎖。

我自己那層暫存 `/tmp/lumos-seat-work/code-Lumos自己打開秘密掃描/資源-sonnet` 已刪除。最高等級是 major(F1、F2)。

claude-sonnet-5-6
