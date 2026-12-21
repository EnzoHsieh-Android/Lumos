# code-整跑鎖身分校時 r2 收貨紀錄

- 分級 standard;派全新兩席(正確性-sonnet 帶 §3.1 修補鏡頭、架構對齊-sonnet),沒給上一輪席報告與作者因果結論。
- 凍結材料:`r2-snapshot.patch`(775 行,sha256 30dd66bf4ae20fde3be764298cd08ab71bd319fb31b0d3febc0e648138eaf530),範圍 1f32a3342..5a4b22dadabb280a78aa12227caf85a56d2814cc;修補差異 `r2-repair.patch`,來源 `r2-repair-binding.json`。
- 兩席都交回後才一次寫進卷證;報告從逐字稿原樣存。收貨後 `git status` 與 `git worktree list` 看過,席位沒有動到 repo、借用的工作樹已移除。
- 上一輪那條 major(測試替持鎖者寫 ps 格式假身分)本輪正確性席獨立驗證:修後 Linux 容器整支自主迴圈測試檔 195 條、每日治理 47 條全綠;同類寫入點全搜過,都已改用跟腳本同格式的身分。
- 修正關卡(fix-check)tests-exist 報找不到:三支測試在自主迴圈測試檔(unittest),它的測試索引只收測試總檔的 t_ 函式;這一關只提醒不擋,改由編排者與本輪席位在 Linux 容器手跑整支檔。

## 發現與去向

| id | 席 | 原報等級 | 內容 | 去向 |
|---|---|---|---|---|
| r2c1 | 正確性-sonnet | minor(未能重現) | 讀得到 /proc/self/stat 卻讀不到 /proc/sys/kernel/random/boot_id 的 Linux(只掛一部分 /proc 的沙箱),身分回空、寫 pid 失敗、腳本拿不到鎖 | 放行。boot_id 從 Linux 2.6 起就有,這種組合只出現在少見的特殊沙箱;失敗時取鎖段印「pid 寫不進去,要人來看」並回非零,是大聲失敗、不是靜默雙開或靜默停擺;兩支腳本只在作者的 macOS 與 CI 的 Linux 上跑 |

歸因:r2c1 未判定(席位無法造出遮掉 boot_id 的環境);不是上一輪修補造成(上一輪修補只動測試)。
