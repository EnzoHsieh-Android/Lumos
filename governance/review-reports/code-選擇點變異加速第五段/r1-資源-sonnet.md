severity: minor

## R1 治理帳單筆的 `merge_isolated` 名單沒有位元組上限,名字長時一筆就超過 4096 位元組,而且縮減救不回來
severity: minor
blocking: 否 這是帳長得快的政策值被超過,不影響判殺或判存活;帳寫入端本來就沒有硬上限,「再超過照寫」是既有約定。
引句:「mg.isolated[c.plat] = {"lane": lane0, "n": len(out), "names": out[:20]}」

1. 輸入:合併基準有失敗,移出 20 支以上,測試名偏長,例如 Kotlin 反引號的中文句子名。
2. 走到:`_kill_merge_base` 在出口把前 20 支寫進 `mg.isolated`,`_choice_kill_report` 原樣放進 run 那筆的 `merge_isolated`,再由 `_choice_gate_event` 用 `list_key="tests"` 呼叫 `_gate_event_fit` 縮減。
3. 壞在哪:`_gate_event_fit` 只會從尾端丟 `tests` 清單,不碰 `merge_isolated`。
   - 我用 20 支約 100 位元組的名字、兩個平台算過:單是 `merge_isolated` 就有 5148 位元組(已用 `python3.14` 量過)。
   - `tests` 會被丟成 0 筆並標 `tests_truncated`,整行仍超過 4096 位元組後照寫。
   - 結果是 run 那筆失去 `tests` 清單,卻沒有達成「整行不超過 4096 位元組」。
   - 計劃〈做法〉3 說「名單長了會先擠掉 tests」,這個副作用被接受了,但沒有任何測試用長名字量過這條。
4. 測試現況:新測試的名字都是 `bCase` 這種短名,抓不到。要重現,可以用 20 個 100 位元組以上的名字跑 `_choice_kill_report`,檢查整行位元組數。
5. 建議:名字各截到固定長度,或把名單上限改成位元組預算。名單只是給人查線索,這樣改不會影響判定。
6. 佐證:`_gate_event_fit` 見 `scripts/lumos:1884`;`tests` 縮減見 `scripts/lumos:80019`。

## 已讀,無 finding
- 時間預算:
  - 最多多跑 2 次移出重跑,連同不帶腳本重試最多 4 次合併基準。
  - 每次的上限都是 `min(cap, max(mg.remaining(), 1.0))`,不會超過剩下的總時限。
  - 每次重跑前都有 `c.hk.between()`,時限到或收到訊號就丟 `_KillHalt`,不再重跑。
  - 重跑只在結果是「fail」(跑完且有紅)時發生。逾時的不會連續吃掉 `cap`,所以最壞多花約兩次合併基準的實際時間,不會讓後面的壞法沒時間。
- 子程序與 Gradle 呼叫次數:
  - 每個壞法的快篩次數沒變。
  - 補跑的逐支測試用的是量基準時已存進 `c.baselines` 的結果,不重量基準。
  - 補跑列走既有逐支流程,次數是移出名單長度的加法。
- 暫存與結果檔:
  - 每次重跑前都有 `_choice_merge_clear(sh["rdir"])`。
  - 新增的測試用 `mkdtemp` 加 `_ck_cleanup(*roots, tmp)` 收尾,沒有留暫存。
- 記憶體與運算量:
  - `rest`、`stray` 的比對是「紅案例數 × 合併道支數」。合併道最多數百支,紅案例有案例數上限把關,量不大。
  - `mg.isolated` 只存前 20 支名字,不隨合併道變大。
- 停止訊號:
  - 重跑用 `_kill_run(..., merge=mg)`,收到訊號時由既有的 `_kill_signal_marked` 收掉程序群組。
  - 被收掉後 `mg.interrupted` 會丟 `_KillHalt`,不會留下跑到一半的子程序。
  - `mg.isolated` 只在確定合併後才寫入,中斷時不會留下半筆。
- `_kill_merge_emit` 用「單支綠卻不在合併道」認補跑,不讀只留前 20 支的 `mg.isolated`。名單超過 20 支時不會漏補跑,這個偏離與計劃等價,而且更安全。

最嚴重:minor
blocking 條數:0
