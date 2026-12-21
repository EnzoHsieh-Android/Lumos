# code-整跑鎖身分校時 r1 收貨紀錄

- 分級:standard(`lumos pitfalls --diff 1f32a3342..928387cbf` 判定);派一位審查員(正確性-sonnet)加架構對齊(架構對齊-sonnet);外家席未派(預設不派)。
- 凍結材料:`r1-snapshot.patch`(716 行,sha256 2810dd32a0480eca1433559f72efee7eb2e62ca826c21f8a998831557798943c),範圍 1f32a3342..928387cbf8af9196361a9a66d480082be9d64551。
- 兩席都交回後才一次寫進卷證;報告從逐字稿原樣存。收貨後 `git status` 看過,席位沒有動到 repo。
- 圖譜鏡頭:正確性席回報這次派工沒附到固定席節點(鏡頭計算超時),也沒有殘留段。

## 發現與去向

| id | 席 | 原報等級 | 內容 | 去向 |
|---|---|---|---|---|
| c1 | 正確性-sonnet | major | `test_recycled_pid_is_detected_by_start_time` 在鎖裡寫 ps 格式的假時刻,Linux 上走「格式不同→兜底讓行」,看不到「接管」而紅 | 折入。編排者在 Linux 容器重現 HIT(席位附的指令照跑,同樣的 AssertionError)。改用 `_other_identity`(格式對、值不對);同一類掃過兩支測試檔所有寫 `start` 的地方,只剩這一處。修後 Linux 容器整支自主迴圈測試檔 195 條、每日治理 47 條全綠 |
| a1 | 架構對齊-sonnet | minor | 假 ps 在 test_lumos.py 抽成輔助函式、在 test_autonomous_loop.py 內嵌 | 折入。自主迴圈測試檔也改成同名輔助函式 `_fake_skewed_ps`,兩處註解互指 |
| a2 | 架構對齊-sonnet | minor | `_lock_identity` 在兩支測試檔各有一份 | 放行。兩支測試檔互不 import、沒有共用處可放;兩支腳本本身就是刻意同源複製。腳本格式改了而測試輔助沒跟上時,「正在跑」那幾條斷言會翻紅(拿掉 Linux 分支已驗過會紅),不是靜默漂移 |

## 先查世界

- PRIOR-ART:Linux 上用「pid + 啟動時刻」認行程時,啟動時刻要用 /proc/<pid>/stat 第 22 欄(starttime,開機後的時脈數)而不是換算成牆上時刻的值;ps 的開機時刻換算會抖動是長年已知問題(Red Hat Bug 222251「ps start time jitter」https://bugzilla.redhat.com/show_bug.cgi?id=222251 ;LKML「btime in /proc/stat wobbles」https://lore.kernel.org/lkml/20030606122653.B29095@aurema.com/T/ ;python-list「psutil.boot_time() ... doesn't ?」https://mail.python.org/pipermail/python-list/2019-November/894090.html 記錄改時鐘後 boot_time 跟著變)。採用:讀原始時脈數加 boot_id。不採:比對時容許差一秒(校時跳幅可能大於一秒,且會把 pid 回收後一秒內起的無關行程當成持鎖者)。

## 重現表

| id | 重現 |
|---|---|
| c1 | HIT:`python3 -B -m unittest scripts.test_autonomous_loop` 在 python:3.14 容器、提交 928387cbf 上 FAIL test_recycled_pid_is_detected_by_start_time;修後 OK |
