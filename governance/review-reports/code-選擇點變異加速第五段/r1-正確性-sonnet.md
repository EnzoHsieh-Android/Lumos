severity: minor

## C1 `_kill_merge_iter` 與 `_kill_merge_screen` 的說明文字沒跟上「快篩通過後還會補交逐支列」
severity: minor
blocking: 否(程式行為正確,只有說明文字過期,minor 不擋)
引句:「+        elif how == "pass":   # 快篩通過:被合併基準移出的那幾條交逐支流程補跑(第五段計劃做法 3)」

1. 狀態:快篩通過、而且這個壞法的配方裡有被移出的測試。
2. 走到 `_kill_merge_iter` 的 `how == "pass"` 這一段,現在會 `yield from c.merge_solo`。
3. `_kill_merge_iter` 的 docstring 還寫著「快篩通過的整批列已交出不再交」。`_kill_merge_screen` 的 docstring 還寫著 `"pass"(已交出這個壞法在這個平台組的列)`。
4. 兩句在有補跑列時都不成立。下一個讀的人會以為「pass 後這個壞法就沒有後續列」,漏掉「pass 不等於判定完成」。
5. 不影響結算。補跑列沒交完前,`on_row` 的列數不到 `len(order)`,不會被判存活。
6. 佐證:`scripts/lumos:30299`、`scripts/lumos:30237`。
7. 重現:對照上面兩處 docstring 與 `scripts/lumos:30338` 的 `elif`。

## 逐題檢查(資料狀態五問)

**① 新舊互讀:已讀,無 finding。**
- 舊治理帳沒有 `merge_isolated`,讀者用 `d.get("merge_isolated") or {}` 補成空字典。型別表 `_GOV_FIELD_TYPES` 對 dict 型欄位只驗型別,舊帳不受影響。
- 未知欄位被舊讀者忽略,不會整行丟掉。測試有造一筆拿掉這欄的舊帳驗證。
- `_choice_merge_classify` 多了選用的 `stray` 出參,回傳三元組不變。快篩那條呼叫仍只傳 `failed=`,所以舊呼叫端不受影響。
- `_kill_merge_emit` 多了 `lane` 參數,全 repo 只有 `_kill_merge_screen` 一個呼叫端。
- 作者偏離之一(`stray` 取代 `classify` 回傳形狀的改動)和 `failed` 用同一條比對式 `f == m or f.endswith("." + m)`,兩者互補。我找不到只有一邊對得到的紅案例。

**② 寫一半:已讀,無 finding。**
- 移出重跑逾時或被訊號收掉:`classify` 先判逾時,得 `unclean`;訊號走 `mg.interrupted` 丟 `_KillHalt`。兩種都不進移出迴圈,`mg.isolated` 和 `mg.init_off` 都還沒寫。
- 結果檔殘留:每次 `_kill_merge_base_run` 前都呼叫 `_choice_merge_clear`,讀不到上一次的紅案例。
- 結果檔沒寫完:JVM 掛掉時缺少案例,會落在 `miss` 變成 `unclean`,不會被誤當通過。
- `hk.between()` 放在 `out +=` 與 `lane` 重綁之前。丟 `_KillHalt` 時沒有留下半套狀態。
- 快篩通過後、補跑列交完之前遇到停止或時限:已交的 a、c 列在 `on_row` 裡湊不滿 `order`,不會被判存活。`run()` 對時限或中斷收掉的壞法也不記。結果是整個壞法不記帳,不是記成存活。

**③ 衍生資料:已讀,無 finding。**
- `mg.survived` 只在補跑列為空時才加,所以有補跑的壞法一律是 `judged single`。
- `mg.isolated` 只在 `kind == "pass"` 的出口寫一次。
- `mg.init_off` 統一在出口判。三種路徑我都追過:
  - 第一次帶腳本沒結果檔,不帶後直接通過。
  - 不帶後有失敗,移出後通過。
  - 帶腳本的第一次就是有失敗,沿用腳本移出後通過。
  - 三種的 `init` 變數、`init_no_res` 與 `init_off` 彼此一致。
- 補跑認定改成「單支基準綠、卻不在合併道 `lane`」,與 `mg.isolated` 在這條路上等價。唯一會讓「單支綠卻不在 lane」的路是移出,因為 `lane` 本來就等於 `methods` 去重後單支綠的全集。這個認定法還比讀 `mg.isolated` 好,因為那份只留前 20 支。
- `single_runs` 只算 `_ran_solo` 列,補跑那幾支會算進去,a、c 不會。

**④ 時間:已讀,無 finding。**
- 移出重跑上限是 `min(cap, max(mg.remaining(), 1.0))`。`mg.remaining()` 每次都重算,第一次花掉的秒數有扣。
- 沒有 `should_stop` 的呼叫端(非 choice-kill)`between()` 不丟例外,最壞是每次重跑上限 1 秒、逾時後 `unclean`,不會卡住。
- 第一次花的秒數和 `base_secs` 都在 `finally` 累加,移出重跑也算進去。

**⑤ 不可逆:已讀,無 finding。**
- 最後不合併的平台不寫 `merge_isolated`(測試已守)。
- `merge_isolated` 名單最多 20 支,而且 `tests` 先被縮。一般名稱長度下,run 那筆不會超過 4096。名稱接近 200 字上限時 `_gate_event_fit` 仍會照寫,這是既有政策,我給不出具體失敗,不列。

## 新測試是否守得住條款(翻紅重現)

我在複本裡逐一改壞實作,各自跑 `-k choice_kill_merge_isolate`,每一個都紅。基準是原版 43 條全綠。

| 改壞的地方 | 結果 |
|---|---|
| 拿掉 `not stray`(紅案例對不到名字也移出重跑) | 紅 2 條 |
| `mg.survived` 一律加(補跑壞法也記成 merged) | 紅 4 條 |
| 出口統一判 `init_no_res` 拿掉(移出後才通過就漏記 `init_off`) | 紅 1 條 |
| 拿掉移出重跑前的 `c.hk.between()` | 紅(停止訊號那案) |
| 移出重跑上限不帶 `min(cap, ...)` 重算 | 紅(`[50.0, 50.0]`,應 ≤ 5) |
| `_kill_merge_emit` 不分「不在合併道」(補跑列沒交,被移出的測試沒跑卻記成存活) | 紅 9 條 |

- 預期值是字面值(`merge_isolated {lane 4, n 1, names [bravoCase]}`、合併基準呼叫序列、`killed by bravoCase`、single_runs 1),跟〈預期值表〉S1 到 S4 逐列對得上。
- 假 Gradle 的 `__mfail_by__` 以「這次帶的測試名(排序後逗號接)」為鍵,和真正的 `_choice_merge_cmd` 的 `sorted(names)` 一致。結果檔也是照真實 JUnit XML 的形狀寫,所以情境和真 Gradle 一致。
- 小缺口:S1「之後的快篩指令不帶腳本」只由 `merge_init_off` 帳欄位與「只有一條指令帶 init」兩條斷言守住。「依覆蓋選過的子集快篩在移出後仍不帶腳本」沒有獨立案例。這條路的消費端是既有的第四段邏輯,改壞 `init_off` 的設定點時由帳欄位那條接住,所以不另列。

## 作者三處偏離計劃

- **認補跑改用「單支綠但不在合併道」:** 等價,而且更穩,理由見③。
- **`classify` 用出參 `stray`:** 與 `failed` 是同一條比對式的補集,等價,沒有漏。
- **`--json` 純度改用 guard-kill 驗:** 測試用 `cmd_guard_kill(as_json=True, merge=mgj)` 在行程內實跑,stdout 整份 JSON 解析、警示只在 stderr。這條路確實跑到了合併基準與移出,不是空殼。

最嚴重:minor
blocking 條數:0

臨時複本 `/tmp/lumos-seat-work/code-選擇點變異加速第五段/正確性-sonnet` 已用字面絕對路徑刪除。
