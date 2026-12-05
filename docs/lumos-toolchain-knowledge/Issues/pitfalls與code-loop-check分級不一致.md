---
type: issue
status: resolved
created: 2026-12-05
updated: 2026-12-06
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/resolved
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:同一段改動 lumos pitfalls --diff 判 tier=high,lumos code-loop check 卻印 tier=standard [出處:2026-12-05 在 finish-order 分支對 7d32c12b1..HEAD 實測;用合併前的主線版工具跑也是 standard,是既有落差、不是代碼審收尾順序那批造成] [根因:手跑會跑檢查工具,座標對齊時把推送閘接得住的宣告(帶檔清單佔位)報的命中算進分級;check 依 d7 帶 --no-lint 算分級,看不到這些命中。範圍算法與測試檔計不計入查過、排除] [test:t_tier_lint_only_matches_codeloop_check]
---
# pitfalls與code-loop-check分級不一致

## 症狀

2026-12-05 在 finish-order 分支對 `7d32c12b1..HEAD` 實測:`lumos pitfalls --diff` 判 high,`lumos code-loop check` 印 tier=standard。用合併前的主線版工具跑,check 也是 standard,所以這個落差在代碼審收尾順序那批改動之前就有。

為什麼在意:check 的擋不擋、要不要留痕(tier=high 且無留痕就擋)全看它自己算的 tier。若 check 比人手跑的 pitfalls 判得鬆,同一批改動手跑看到 high、推送閘卻當 standard 放行,代碼審這道可能被靜默略過。方向(誰比較鬆)我沒有證據判斷。

## 根因

**查出來了:是檢查工具(linter)那一層。** 2026-12-06 在臨時 git repo 重現(只改一行註解,加一個 ruff 會報 RUF003 的 EN DASH,宣告用本 repo 的 `.lumos/lint.json`):
- `lumos pitfalls --diff HEAD~1..HEAD` → high,claims 只有那條 `lint:ruff RUF003`;同範圍帶 `--no-lint` → standard;`lumos code-loop check --diff HEAD~1..HEAD --json` → tier standard(這次因新增告警閘擋下,擋的是告警不是分級)。
- 原因:手跑 pitfalls 會跑專案宣告的檢查工具,座標對齊時(工作目錄乾淨、審的是 HEAD)把工具報在新增行上的命中全算進分級;check 算分級的子程序帶 `--no-lint`,這是 d7 的明文裁定(分級照舊快算,新帶進的告警由新增告警閘另外判),所以看不到這些命中。

另外兩個可能差異**查過、排除**:
- **範圍算法**:check 帶 `--diff` 時,兩端都是本機找得到的版本就原樣交給 pitfalls;只有起點是全零或本機找不到時才換起點,而那種範圍手跑 pitfalls 會直接回 rc2,不會算出別的分級。實測兩個真提交的範圍,帶 `--no-lint` 的手跑與 check 都是 standard。
- **測試檔計不計入**:兩條路傳給分級的檔清單是同一份。實測只改 `tests/test_a.py`:帶 `--no-lint` 與 check 都是 light;不帶 `--no-lint` 是 high,差異一樣來自檢查工具那層(新增告警閘預設不看測試路徑,所以 check 這次也沒擋)。

## 進度

**2026-12-06 修好**:推送閘接得住的宣告(帶 `{LINT_FILES}` 或 `{LINT_FILES_CSV}` 佔位的命令)報的命中,一律不算進分級,對齊與否都一樣;命中照樣列出,JSON 多 `lint_not_in_tier`(沒算進去的條數),人讀輸出在 tier 那行下面講明,並只指向 `lumos lint-new --diff <範圍>`,不替新增告警閘講它判不判(對不齊時講明數字含改到的檔裡原有的告警)。改在 `_pitfall_diff_collect` 決定分級用哪些命中的那段與 `_pitfall_diff_mode` 的人讀輸出。

- **選這個方向的理由**:圖譜裡沒有「新告警要升 high」的決策;反而 d7(有效)明寫推送閘的分級照舊帶 `--no-lint` 快算、新告警交給獨立的新增告警閘,兩件事分開。讓 check 也跑檢查工具會翻掉 d7、推送變慢;讓手跑跟上推送閘的算法,推送閘的行為一字不變,不會多出靜默放行。Systems/pitfalls-code-loop 那條 `KEY:[2026-09-18 Enzo 裁]` 裡「命中風險型樣/新告警 → high」是在描述當時的算法,Enzo 裁的是「單一算法、不載圖譜」與 light 那層,不是新告警要升 high。
- **保留的例外**:沒帶檔清單佔位的宣告,推送閘不跑它,命中照舊算進分級(2026-09-16 代碼審 r1 外家席折入:這裡再放掉就兩邊都漏)。這種宣告下手跑仍可能比 check 高,回頭條件記在 [[Systems/pitfalls-code-loop]]。
- **代價**:只改測試檔、簿記目錄(例如 `governance/review-reports/`)或文件檔帶進的告警,新增告警閘不掃那些檔、分級也不升,兩邊都不擋;新增告警閘設成 warn 或 off 的專案,這種命中手跑也不再升 high(代碼審 r1 正確性席建議改成「閘設 block 才不算」,沒採:那會讓 warn/off 的專案手跑 high、check standard,正是這篇要消掉的不一致)。推送閘原本就是這樣,這次只是手跑跟上。
- **提示為什麼不講閘判不判**:閘擋不擋取決於它的模式(block/warn/off、環境變數、這次推送放寬前的值)與掃描範圍(測試路徑、簿記目錄、文件檔不掃);代碼審 r1 讓提示照模式講,r2 又漏了掃描範圍與放寬前的值。同一件事在兩處各寫一份必定漂移,所以提示只指向 `lumos lint-new`,由閘自己講真話。
- PRIOR-ART:reviewdog 把「報什麼」(`-level`、`-filter-mode=added` 只報這次新增的)和「擋不擋」(`-fail-level` 決定退出碼)分成兩個旋鈕,lint 命中自己就是一道閘,不拿去改別的風險分級;這裡照同一個形狀,新告警歸新增告警閘,分級不再重複計一次。
- 測試:`t_tier_lint_only_matches_codeloop_check`(產品碼、只改測試檔、逗號佔位三種形狀,手跑、帶 `--no-lint`、check 三者分級一樣;提示指向 `lumos lint-new --diff <範圍>` 且不出現「另外判」「只提醒」「沒有人判」這類替閘下的判斷、對不齊時講明含原有告警;沒帶佔位的宣告對齊時照舊升 high)。

## 現在怎麼繞

不用繞了。宣告了沒帶檔清單佔位的檢查工具命令的專案,手跑 pitfalls 判 high 時照手跑的走代碼審。

## 什麼條件算修好

已達成(2026-12-06):同一範圍手跑 `lumos pitfalls --diff <範圍>`、帶 `--no-lint` 與 `lumos code-loop check --diff <範圍>` 的 tier 一致;`t_tier_lint_only_matches_codeloop_check` 用產品碼、只改測試檔、逗號佔位三種形狀造現場,分級改回連推送閘接得住的命中也算、或只認其中一種佔位,都會翻紅。唯一還會不一致的形狀(宣告沒帶檔清單佔位)回頭條件記在 [[Systems/pitfalls-code-loop]] 的 REVISIT。
