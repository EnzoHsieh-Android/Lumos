# code-每席token統計 r1 收貨紀錄

- 被審版本:76e0250e371f6fc52dd01219623d33a7ef02078f(範圍 bb5071f0bb5f68f62577c7d95089d02a9c0c392b..76e0250e371f6fc52dd01219623d33a7ef02078f)
- 凍結材料:r1-snapshot.patch(752 行,sha256 9bc2b7deea0b415333838f716262e94efb36650356c8467e21853c39ca6e4374),沒拆包
- 席位:正確性-sonnet、架構對齊-sonnet(standard:單審查員加架構對齊;外家沒派)
- 機械檢查:新增告警零筆、pitfalls 零筆、秘密掃描沒跑(證據包 0 筆)
- 派工鏡頭:兩席都回報沒收到「lumos 自動附加」的固定席筆記與證據包段(會談開在主目錄、被審分支在另一個工作樹;鏡頭部分段落因時間上限中止)。正確性席自己對照了守檔筆記的新增行。

## 發現與處置

| id | 席 | 等級 | 一句 | 編排者重現 | 處置 |
|---|---|---|---|---|---|
| a1 | 架構對齊-sonnet | major | 另寫一套 `_int_median`,同一份報表選擇點段已用 `statistics.median`;作者寫的「浮點遇大整數會溢位」在有效值限 10 億內不成立 | HIT:`grep -n "statistics\.median" scripts/lumos` 得選擇點段那一行;`_seat_tokens_valid` 上限 10 的 9 次方,兩數相加遠小於 2 的 53 次方 | 折:刪掉 `_int_median`,改 `str(int(statistics.median(xs)))`;計劃範圍 5、依據來源、圖譜 WHY 的說法同步改 |
| c1 | 正確性-sonnet | minor | 切點與起訖日期用本機時區換算,機器不在台北時區會印成前一天(數字不受影響) | HIT:先寫測試把 TZ 設成 UTC、切點 2026-06-01,修前印「切點 2026-05-31」 | 折:日期一律用固定的台北時區換算,標題標明「日期照台北時間」 |

- 沒有重現不到的發現(refuted 0 條)。

## 先查世界

- PRIOR-ART: 中位數——Python 文件 statistics.median 對偶數筆取中間兩個的平均(整數輸入時回浮點),另有 median_low 回實際資料點;採用 statistics.median 再去掉小數(等於計劃寫的「相加整除 2」,非負整數成立),不採 median_low(會改變計劃的偶數筆預期值)。來源:https://docs.python.org/3/library/statistics.html
- PRIOR-ART: 報表日期的時區——Box 的報表一份只用一種時區、Cortex XSOAR 每份報表可設定時區並預設 UTC、Atlassian 建議寫明每份報表的時區歸誰;採用「固定一個時區並標明」(切點本身定義成台北 00:00,所以固定台北),不採跟著本機時區。來源:https://support.box.com/hc/en-us/articles/16112089301907 、https://docs-cortex.paloaltonetworks.com/r/Cortex-XSOAR/8.7/Cortex-XSOAR-On-prem-Documentation/Configure-the-timezone-in-a-report 、https://community.atlassian.com/forums/App-Central-articles/Timezones-in-Jira-reporting-why-dates-look-off/ba-p/3205133

## 同族掃描

- 另寫一套而已有既有做法:架構席逐項比過分組、去重鍵、時間鍵、設定讀法、消毒、判 git 專案,只有中位數一處。
- 本機時區換日期:這次新增的程式只有 `day()` 一處換日期;既有的 `_seat_noise_window_start` 用本機時區算的是秒數窗口不是印日期,不在這次改動裡。

## 修補後自查

- 改壞兩處各一次:中位數改回 `:g` 印法 → `t_seat_tokens_render` 紅(偶數筆與 10 億兩條);日期換回本機時區 → 同一支紅(修前就是紅的狀態)。
- 大輸入:中位數仍是排序一次,沒有新增掃描。
