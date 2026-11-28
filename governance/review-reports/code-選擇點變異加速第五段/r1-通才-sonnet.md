severity: minor

整份 r1-snapshot.patch 已讀完,包括 scripts/lumos 的全部 hunk、scripts/test_lumos.py 新增與改動的測試,以及計劃與圖譜筆記。我沒有建實驗複本、沒有跑測試,所以沒有要刪的目錄。

## G1 「補跑認人不讀 mg.isolated、會漏補跑」這條偏離沒有任何測試釘住
severity: minor
blocking: 否,目前行為正確,只是日後被改回去時測試抓不到。
引句:「        if method not in in_lane:」
1. 作者把「誰要補跑」改成「單支基準綠、卻不在合併道 lane」。理由寫在 `_kill_merge_emit` 的 docstring 和 guard-kill 的 `[不選:讀 mg.isolated 名單…]`:`mg.isolated` 只留前 20 支,名單長時會漏補跑,把沒跑的記成存活。
2. 新測試 `t_choice_kill_merge_isolate_failing` 和 `t_choice_kill_merge_isolate_solo` 最多只有 4、5 支合併道,移出 1 到 2 支,從沒超過 20 支。
3. 如果有人把這行改成「名字在 `mg.isolated[plat]["names"]` 裡才補跑」,現有測試全綠。只有移出超過 20 支時,第 21 支以後的測試才會沒跑卻記成 survived,而這個情境沒有任何測試覆蓋。
4. 同一個缺口也讓 `_kill_merge_base` 裡 `shown` 的「等 N 支」分支(移出超過 10 支)、`out[:20]` 截斷的分支沒有測試。
5. 建議補一案:移出超過 20 支(例如 25 支合併道、移出 22 支),斷言快篩通過後每支被移出的測試都有逐支補跑,而且 `merge_isolated` 的 names 長度是 20、n 是 22。
6. 重現:在複本把 `method not in in_lane` 改成 `method in mg.isolated.get(plat, {}).get("names", [])` 的反面判斷,跑 `-k choice_kill_merge_isolate`。我預期全綠,但沒實際跑,所以只標 minor。

## G2 `merge_isolated` 記進帳之後,斷路器跳開也不會撤掉
severity: minor
blocking: 否,影響的是記帳含義,不影響殺掉或存活的判定。
引句:「            mg.isolated[c.plat] = {"lane": lane0, "n": len(out), "names": out[:20]}」
1. 計劃〈做法〉3 的說法是「只在移出重跑通過、確定合併時一次寫入」,run 那筆用 `merge_isolated` 算 RETIRE-IF 的比例。
2. `_kill_merge_base` 通過、寫入名單之後,同一平台組仍可能被斷路器(`_kill_merge_trip`)停用合併,之後的壞法全部逐支。
3. 這時 run 那筆會同時有 `merge_isolated`,也有 `merge_tripped=True`(`merge_off` 會濾掉「斷路器」這個原因)。讀的人會以為移出之後合併一直開著。
4. 依 RETIRE-IF 讀帳的人會把這個平台組的 n/lane 算進去,但實際上之後沒有靠移出省到東西。
5. 目前沒有測試覆蓋這個組合。
6. 修法很小:在 `_kill_merge_trip` 順手保留名單但另記「已跳開」,或在文件註明 `merge_isolated` 不代表之後一直在合併。

## 各角度結論(已讀,無其他 finding)
- 逐行、被刪掉的行為:已讀,無 finding。
  - `_kill_merge_base` 的 while 迴圈、`init_no_res` 出口統一記帳、`_choice_merge_fail_lists`、`_kill_merge_emit` 的 `back` 判定、`_kill_merge_iter` 的 `yield from c.merge_solo`,走過移出重跑、帶腳本沒結果檔再不帶腳本、補跑殺掉或存活、停止訊號,結論都正確。
  - 原本只在第一次重試路徑才設的 `mg.init_off` 沒有守衛被拿掉,只是移到出口。
  - 其餘不通過類(逾時、rc 不是 0、編不過、找不到結果檔、對不到名字)行為照舊。
- 跨檔追蹤:已讀,無 finding。
  - `_kill_merge_failed_first` 和 `_choice_merge_screen_cap` 都沿用 `mg.init_off`,與出口統一記帳一致。
  - 判 merged 的地方只有 `scripts/lumos:80862`,它看 `mg.survived`;有補跑列的壞法不進 `mg.survived`,所以記 single。
  - `mg.kinds` 仍記 pass,是設計內的組合,和 `judged=single` 不衝突。
- 三處偏離計劃:等價,沒有漏。
  - 用「單支綠而不在合併道」認補跑,語意等價且更穩(見 G1)。
  - classify 改用出參 stray,三個舊呼叫端都不帶 `stray`,行為不變。
  - S1 的 stdout 純度改用 guard-kill 的 `as_json` 驗,合理,因為 choice-kill 沒有 `--json`。
- 重用、簡化、效率、修的深度:已讀,無 finding。
  - 沒有重造輪子。
  - `_kill_merge_base` 現在同時管兩種重試(不帶腳本、移出),可讀性略降,但 ruff 的 C901 已綠。
  - 多出的合併基準呼叫最多 2 次、每次只一個平台組,可接受。
- 慣例:已讀,無 finding。我看了全域和專案的 CLAUDE.md,沒找到能逐字引出、又能指到違反那一行的條款。
- 表態記錄(py-eventloop 到 py-hotpath):作者宣稱 na,我同意。這批改動全是同步流程,假 Gradle 呼叫是單次子程序,沒有熱路徑。
- 測試品質重點三項:已讀,無 finding。
  - 預期值是字面值,跟〈預期值表〉對得上。
  - S4 的上限案例讓第一次花 45 秒,能分辨「有重算」與「沒重算」。
  - `__mfail_by__` 比既有兩個鍵更貼近真 Gradle(照這次帶的測試名與狀態指定哪幾支紅),沒看到與真 Gradle 不一致的地方。

最嚴重:minor
blocking 條數:0
