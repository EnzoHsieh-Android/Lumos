severity: major

三問的答案(下面每項都是同一個案例證據,見 F1):
- ① 原問題的修復效果:這一輪沒有跑實機,「完整錄不被截斷」我只能看程式,未判定。能看到的行為是 `android-stability-record.pbtxt` 加了 `write_into_file`,檔案上限照時間算。這換來的副作用是主機端每跑一次就留下一份 1 到 2.4GB 的檔,見 F1。
- ② 修補處的正常、錯誤與相鄰路徑是否仍成立:`start_record` 開錄逾時時 `break`、非 0 才重開;`stop_record` 的 `finally` 一律 `rm -f` 裝置端檔案;拉檔失敗時刪本機半截檔;`native` 那段傳 `pull_timeout=T_SHORT` 與 `file_cap=False`。逐行讀完都成立。未判定:沒實跑逾時、Ctrl-C 與拉檔失敗。
- ③ 新發現的同一案例在修前、修後:只有 F1。同一個 `re.fullmatch` 判斷,修前版 `1ec904562` 與主線 `430c319ee` 的結果相同。

F1
severity: major
blocking: 是
引句:「反覆收集會把 run 目錄撐到好幾 GB,用完的 run 目錄要自己刪」
file: `scripts/templates/android-stability-collect.sh:149`、`scripts/templates/android-stability-collect.sh:159`
失敗場景:每次跑收集腳本,量測那段都會把 `cycle.pftrace` 拉到 `.lumos/artifacts/android/<run-id>/`。改成 `write_into_file` 後,這個檔從原本最多約 64MB 變成約每分鐘 200MB。預設 `max_record_s`=600 時,檔案上限是 `record_file_cap(600)` = 2.4GB。
`prune_old_snapshots` 只刪檔名符合 `heap-.*\.pftrace` 的檔。`cycle.pftrace` 不符合,所以永遠不清。`stop_record` 的 `finally` 只刪裝置端的檔,本機沒有人刪。每跑一次,CI 機或開發機就多留一份 GB 級的檔,在被 git 忽略的 `.lumos/artifacts/` 裡累積,最後撐爆磁碟。
快照裡的 skills reference 已經把「不自動刪、要使用者自己刪」寫成規則,但這只是承認問題,沒有任何機械清理。這個資源洩漏本身沒有被處理。
這是原有漏查:清理規則早就只管 `heap-*`,是這次修補把 `cycle.pftrace` 放大了一個數量級以上。歸因:有證據的原有漏查(清理規則不是修補造成的,放大效果來自原始修補提交的 `write_into_file`)。
兩版查證:
- 修前(`git show 1ec904562:scripts/templates/android-stability-collect.sh | grep -n fullmatch`)得到 `159: if re.fullmatch(r"heap-.*\.pftrace", f) ...`。
- 修後(`grep -n fullmatch` 對工作樹)得到同一行,沒有 `cycle.pftrace` 的清理分支。
- 最小重現:`python3 -c "import re;print(bool(re.fullmatch(r'heap-.*\.pftrace','cycle.pftrace')))"` 輸出 `False`。
- `grep -n "cycle.pftrace\|prune" scripts/test_lumos.py` 找不到測 `cycle.pftrace` 被清掉的測試。
- 資源與保存相關的測試,只要把 prune 改成不刪也不會有一條紅。

F2
severity: minor
blocking: 否
引句:「量測那段的錄製邊錄邊寫檔(完整錄約每分鐘 200MB),檔案上限照 stability.max_record_s 算」
file: `scripts/templates/android-stability-collect.sh:380`
失敗場景:裝置 `/data` 剩餘空間小於錄製量,例如剩 500MB 而完整錄要 2GB,perfetto 寫檔失敗後會自己退出。`perfetto_alive(pid)` 回 False,`stop_record` 回報「到了時間上限或檔案上限(max_file_size_bytes)」。實際原因是儲存空間不足,使用者會去調高 `max_record_s` 或檔案上限,越調越寫不下。
同時沒有任何開錄前的剩餘空間檢查,邊錄邊寫 GB 級檔案也可能把被測 App 同一個分割區寫滿,影響量測本身。
這條沒有實機重現,是由程式路徑推論,所以只標 minor。歸因:未判定,沒有跑修前後的裝置行為。

時間預算與逾時(本案特定鏡頭 4):
- `STOP_WAIT` 30 秒:perfetto 收到 TERM 後只要把最近 10 秒內的未寫部分 flush 到檔,這段時間夠用。逾時會補 `kill -KILL` 並判不採用,不會卡住。
- 拉檔 `T_LONG`=1800 秒:2.4GB 在無線偵錯下約 5 到 20MB/s,理論上要 2 到 8 分鐘,夠用;壞掉時最久卡 30 分鐘後才回報失敗。
- 這 30 分鐘發生在量測那段,而 `LUMOS_STABILITY_STEP_BUDGET_S` 只管第二段的預估。這是原有行為,沒有具體失敗場景,不標。
- `trace_processor` 載入 2GB 檔的記憶體與時間:未判定,沒有環境實測。
- `start_record` 兩個嘗試之間的 `pkill` 與 `rm -f` 對裝置端檔案的收尾,逐行讀起來都成立。

manifest 4 條逐條判定:
- `scripts/templates/android-stability-collect.sh:347` 的 `open(...)` 檔案 handle:`cfg = open(...).read()` 與 `open(local,"w").write(c)` 沒用 `with`,但 CPython 在引用計數歸零時立即關閉,結果正確且只開 1 到 2 次,屬誤報。
- `scripts/templates/android-stability-cycle.sql:55`、`scripts/templates/android-stability-cycle.sql:57`、`scripts/templates/android-stability-native.sql:94` 的 N+1 疑慮:這些都是單次全域查詢,不在迴圈內,屬誤報。

圖譜鏡頭:派工詞沒有附固定席筆記,不必逐條答。

測試品質:資源類只有「拉檔失敗刪半截檔」與「第二次嘗試」這幾條路徑的斷言。我沒有找到針對 `cycle.pftrace` 清理與 `stop_record` 的 `finally` 刪裝置端檔的案例,這個缺口已併入 F1。

未驗範圍:實機行為(perfetto 空間不足、大檔拉取、`trace_processor` 載入 GB 級檔)、Ctrl-C 與逾時路徑的實跑、`r3-snapshot.patch` 後半部測試(`r3-code.patch` 第 511 行起)。
