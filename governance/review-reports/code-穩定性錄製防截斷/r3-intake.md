# r3 收貨紀錄(code-穩定性錄製防截斷)

preflight-4: ran

## 派工與收貨

- 2026-12-04 派七席(正確性、資源、邊界與輸入、合約與圖譜一致〔整合〕、通才、架構對齊、資安),都是 sonnet,材料依 r3-dispatch.json(凍結快照 r3-snapshot.patch,1522 行,範圍 430c319e..1a25843f;rebase 到主線 430c319e 之後重凍;修補鏡頭 1ec90456..38b8ae29,r3-repair.patch、r3-repair-binding.json、r3-behavior-cases.json)。
- 七席報告從子代理逐字稿取出存檔;七席全部交回之後才寫進卷證,收齊前沒動工作目錄。各席都沒動 repo 根的 git(reflog 只有編排者自己的提交;`git worktree list` 沒有殘留)。
- 格式退回重寫,編排者沒改報告內容:架構對齊席寫 `severity: none`、結尾多一行總結(改成 clean 並附引句);資源席引句引了快照外沒改到的程式說明(改引 reference.md 那句);重寫後內容與嚴重度不變。
- 收貨三道:quote-check 七份全數錨定;refcheck 七份 missing 0、out_of_range 0;seat-check 只有觀測。
- 席位臨時目錄 /tmp/lumos-seat-work/code-穩定性錄製防截斷/ 這一輪收齊後已空(各席自己刪)。
- 這是第 3 輪(上限),資源席報 major。使用者 2026-12-04 在對話裡裁「修完破例跑第4輪」:修補照折入,修完派第 4 輪全新席只看這次修補。

## 先查世界

- 量測錄製檔永遠不刪(r1):PRIOR-ART: git gc 只刪超過寬限期(預設兩週,gc.pruneExpire)、而且沒有被任何參照指著的物件;docker image prune -a 加 until 篩選只刪超過指定時間、沒有容器使用的映像。兩者都是「年紀 + 沒被引用」兩個條件同時成立才刪。採用:超過 7 天、而且沒有任何收據 manifest 的 artifacts 路徑指著的 cycle.pftrace 才刪;收據 manifest 讀不了就判不出誰被指著,這次一份都不刪(寧可多留)。不採:比照快照一律 7 天刪(收據靠路徑重跑,會刪掉收據要的檔)、只寫說明要人自己刪(r2 用這個理由放行,r3 同條升 major)。來源:https://git-scm.com/docs/git-gc 、https://docs.docker.com/reference/cli/docker/image/prune/
  方向:對 — r2 資源席(minor,放行)與 r3 資源席(major)同一條;r2 的處置是「只寫說明」,問題在處置沒有機械清理,不在清理的方向。上面兩個來源都是同形狀的既有做法。
- 拉檔途中被中斷留半截檔(b1):照專案〈中斷處理照兩段式〉與既有 run() 的做法——例外照樣往上丟,清理放 finally,不吞訊號;不涉外部規格,沒另查。
- 錄製提早結束沒提空間不夠(r2)、逾時說明沒列拉檔(i1):文件與訊息對齊程式,照專案既有寫法修,沒另查。

## 重現表

| id | 來源 | 重現 | 判定 |
|---|---|---|---|
| r1 | 資源 #1(major) | 新測試 t_android_memstab_cycle_trace_prune:超過 7 天、沒有收據的 cycle.pftrace 在修前不刪(1 failed:prune_old_artifacts 不存在,舊函式只刪 heap-*);既有 S15 端到端案例加「舊錄製檔開跑時刪了」修前紅 | HIT,折入:新條款 S9 |
| r2 | 資源 #2 | 讀碼確認 file_cap 分支的原因只提兩種上限;S3 測試加「原因提到空間」修前紅 | HIT,折入:原因補「或裝置儲存空間不夠寫錄製檔(先看 adb shell df /data)」;原生那段不提 |
| b1 | 邊界 #1 | 新案例:假 adb 拉檔時寫出半截檔再丟 KeyboardInterrupt 或 Terminated,修前半截檔留著(2 failed) | HIT,折入:拉檔與判斷包進 try/finally,沒成功就刪半截檔、例外照樣往上丟 |
| i1 | 整合 #1 | grep 收集腳本檔頭、T_LONG 註解、reference.md 三處都沒列拉檔 | HIT,折入:三處補「拉量測錄製檔」與縮短的後果 |
| g1 | 通才 #1 | 讀碼確認 native_skip 用整個第一段的耗時估第二段;席位沒重現、自降 minor | 放行,理由見下 |

## 放行理由

- g1:預估偏保守時的結果是第二段寫 failed「時間不夠」並說原因(不會超過這一步的上限、不會算錯數字);這個預算只有端到端範本有傳,手動跑不受影響;第一段變慢的量級要等 REVISIT:2027-03-31 那次實驗室收集量到再調。不修。

## 折入後驗證

- 先紅後綠:新寫與改寫的測試在折入前的實作(1a25843f)上紅:cycle_trace_prune 整支例外(刪錄製檔的函式不存在)、trace_pull_long_timeout 3 條(兩種中斷都留半截檔,連帶後面的捷徑案例建不起來)、collect_record_alive 1 條(原因沒提空間)、collect_test_data_gate 1 條(舊錄製檔沒刪);折入後綠。
- 變異(照手冊對這次修補新寫的判斷逐行改壞;每處只跑守它的那支測試):
  - 第一次 36 處殺 33、存活 3:收據讀取的例外拿掉 OSError(補「manifest 沒有讀取權限」案例)、「第一次碰到舊錄製檔才讀收據」改成每次讀(只差效能,碰不到的分支,照手冊刪掉那段,改成開頭讀一次)、超過 7 天的比較從大於等於換成大於。
  - 改完程式在最後一版重跑 36 處(拿掉兩處已刪寫法的改壞、換成收據結果改 None 與改空集合兩處):殺 35、存活 1。
  - 存活 1 處判等價:時間戳跟截止時間剛好相等才有差,而截止時間是執行當下用 time.time() 算的,造不出相等的檔。
- 相關子集:-k android_memstab 564 過 0 紅;-k android_native 229 過 0 紅;-k receipt_rerun 6 過 0 紅。
- 筆記:改到的計劃、上層記憶體驗收計劃、收集器節點三篇 lumos lint 0 問題。
