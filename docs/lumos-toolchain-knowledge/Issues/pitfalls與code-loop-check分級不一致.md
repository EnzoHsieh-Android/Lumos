---
type: issue
status: open
created: 2026-12-05
updated: 2026-12-05
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/open
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:同一段改動 lumos pitfalls --diff 判 tier=high,lumos code-loop check 卻印 tier=standard,根因沒查出來 [出處:2026-12-05 在 finish-order 分支對 7d32c12b1..HEAD 實測;用合併前的主線版工具跑也是 standard,是既有落差、不是代碼審收尾順序那批造成] [根因:沒查出來;程式上能確認的差異只有 check 內部叫 pitfalls 帶 --no-lint --json,未驗證是不是這個造成] [repro:在 finish-order 分支(已不一定存在)對 7d32c12b1..HEAD 各跑 lumos pitfalls --diff 7d32c12b1..HEAD 與 lumos code-loop check --diff 7d32c12b1..HEAD,比 tier;原現場我沒重建]
---
# pitfalls與code-loop-check分級不一致

## 症狀

2026-12-05 在 finish-order 分支對 `7d32c12b1..HEAD` 實測:`lumos pitfalls --diff` 判 high,`lumos code-loop check` 印 tier=standard。用合併前的主線版工具跑,check 也是 standard,所以這個落差在代碼審收尾順序那批改動之前就有。

為什麼在意:check 的擋不擋、要不要留痕(tier=high 且無留痕就擋)全看它自己算的 tier。若 check 比人手跑的 pitfalls 判得鬆,同一批改動手跑看到 high、推送閘卻當 standard 放行,代碼審這道可能被靜默略過。方向(誰比較鬆)我沒有證據判斷。

## 根因

**沒查出來。** 只確認了程式上的事實,下列每一項是否為原因都沒驗證:
- `_codeloop_pitfalls_tier` 是 check 判定的第 3 步,以子程序跑 `pitfalls --diff <範圍> --no-lint --json`,取 JSON 的 `tier`,缺欄位時預設 `"standard"`。手跑的 `lumos pitfalls --diff` 預設不帶 `--no-lint`(`cmd_pitfalls` 的 `no_lint` 預設 False),所以兩者的輸入可能不同:有沒有跑 lint 層、新增告警是否計入。
- 另外兩處可能造成差異但我沒查:check 實際用的範圍(帶 `--diff` 時 `_lens_range_ok` 與全零起點換起點的路徑)是否與手跑相同;測試檔是否計入風險分級。
- `pitfalls` 回非零或沒有 JSON 時走 fail-open、tier 是 unknown,不是 standard;所以 standard 是 pitfalls 真的回了 standard 或沒帶 tier 欄位。
以上都是線索,不是結論。

## 現在怎麼繞

要看一批改動真實風險時,同時跑手動的 `lumos pitfalls --diff <範圍>` 與 `lumos code-loop check --diff <範圍>`,取較高者決定要不要走代碼審;不要只信 check 印的 tier。

## 什麼條件算修好

先查清兩者分級輸入差在哪:對同一範圍各跑 `lumos pitfalls --diff <範圍> --json` 與帶 `--no-lint` 的版本,比 tier 與命中的規則清單;例如逐項看新增告警放行是否改變分級、測試檔是否計入。查出來之後再決定改哪邊(讓 check 與手跑同源、或把差異寫明並讓手冊提醒)。修好的標準:同一範圍兩條路徑的 tier 一致,並補一個以上述形狀造現場、會在不一致時翻紅的案例;查不出就把這篇的〈根因〉改寫成「查過哪些、排除了什麼」。
