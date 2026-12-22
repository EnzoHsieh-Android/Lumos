severity: clean

資源鏡頭沒有找到要擋的問題,所以沒有編號 finding。以下是量測與核對結果。以下「分支」指被審版本 6647b7c770d2a2d7ce8e3566a5d5ef9e0ddff566,「主線」指 969ff7a35b2847436380dc3933b824e5b57f84db。

## 本案特定鏡頭

### 每次推送有沒有多花時間
有。花在多啟動兩次 lumos:開頭的 `hook-api` 握手,和不擋時的 `push-summary`。

量法:建兩個臨時小專案,一個放主線的掛鉤加 lumos,一個放分支的。推一行 main,不含全套測試。兩邊輪流交替各跑 4 次,機器負載約 6 到 30。

| | 主線 | 分支 |
|---|---|---|
| CPU 中位數 | 33.6 秒 | 37.2 秒 |
| 牆鐘中位數 | 34.8 秒 | 38.6 秒 |

- 逐對 CPU 差是 +1.8、+4.1、+2.2、+3.8 秒。
- 單次啟動量 5 次:`hook-api` 與 `push-summary` 的牆鐘中位數各約 1.23、1.27 秒,尖峰記憶體約 509MB。`python-path` 這支既有呼叫也一樣,所以這是 lumos 單檔啟動的固有成本。
- 高負載時(負載約 115)先量過一輪:CPU 中位數 42.4 對 44.5 秒,牆鐘被負載蓋掉,不採用。
- 這個幅度約 10%,跟編排者量到的 10% 到 15% 同量級。我不知道那兩支測試是哪兩支,所以「它們變慢就是這個原因」是推論,沒有直接量。
- 計劃已寫明「每次推送多啟動兩次 python」並接受(`docs/lumos-toolchain-knowledge/Projects/拆掉推送掛鉤配舊版lumos的相容_計劃.md:203`,寫約 1.2 秒,跟我量到的一致),所以不列 finding。
- 沒有任何時間預算包住握手或彙總,慢機器上不會因此誤擋或誤放。

### 握手失敗時
拿分支掛鉤配主線的舊 lumos 實跑:
- 回傳碼 1,印「版本對不上,離開碼 2」。
- 只叫了 `python-path` 和 `hook-api` 兩支,沒開任何閘的子程序。
- 沒有建出 `docs/.governance-log.jsonl`。
- `TMPDIR` 底下沒有殘留。

### 被訊號殺掉與暫存清理
- `-k t_prepush_interrupt_stops_every_gate`:47 passed。它含 `hook-api`、`push-summary` 被殺掉就停下的格子,也含全套各片的收掉。
- `-k t_prepush_summary_failure_one_line`:3 passed。③ 驗到「沒擋下、`push-summary` 被殺掉 → 130 停下、不跑全套」,有驗到真的停下。
- 暫存目錄:正常結束(8 次)、握手擋下、閘擋下 exit 1(兩筆擋下的實跑)之後,`TMPDIR` 都是空的。

### 大輸入
餵 180,000 行擋下檔(20,000 個 ref 乘九道閘)給 `push-summary`:1.43 秒,尖峰 598MB(空輸入約 509MB)。
- `w not in cur[1]` 查的清單只裝少數幾種固定的原因字串,沒有二次方問題。
- 整份讀進記憶體在這個量級沒有問題。

## 圖譜鏡頭(固定席)
- **code-loop守衛main-direct盲區**:不影響。逐 ref 的範圍推導迴圈沒改判法。
- **bound-tests-gate(合約)**:不影響。分支推送照叫 `code-loop check`,`--bound-tests-advisory` 的條件沒變;`--keep-going` 改成一律帶,因為舊版 lumos 已由握手擋掉。
- **pitfalls-code-loop**:不影響。`--pushed-ref` 改成一律帶,理由同上。
- **lumos-cli-read、guard-kill(合約)**:不影響。`scripts/lumos` 的改動區塊沒有碰 search 與 guard kill。
- **測試假綠形態(合約)**:相符。這次新增的 ⑥⑦ 是前置斷言,我把檢查器改壞後 ⑥ 翻紅。
- **reversibility-governance-ledger**:`prepush-summary` 事件多一個 `skipped` 欄,只是附加欄位。
- **loop-convergence-recording**:不影響,沒碰相關程式。
- **只列名的節點**:依鏡頭檔不逐條讀。
- **新增殘留**:沒有。`git diff 969ff7a35..6647b7c77` 中 `governance/residual-index.json` 沒有改動,治理帳 diff 裡 `residual-ask` 是 0 列。所以沒有問答被換編號重問,也沒有第二個代理要核對。

## 配對案例

**repair**
- 旗標檢查器:修後 7 passed,修前 2451f4548 是 5 passed。
- 在修後版本上讓檢查器不再報缺旗標(`gone = []`),⑥ 翻紅(6 passed, 1 failed),所以「旗標不見要報」有行為證據。
- ⑥⑦ 在修前版本不存在,「修前跑紅」未判定。
- 回退節與舊計劃的文字修補:不在本席那一包,未判定。

**preserve**
- 修後 ①–⑤、⑦ 全綠。
- 合進主線:測試總檔沒有同名函式;修後版本 452dc5765 的測試函式在合併版一支不少。
- 對主線少掉 5 支(舊版 lumos 相容那幾支),是本分支刻意刪的。
- `-k t_prepush_hook_api_mismatch_blocks`:14 passed。

## 其他
- `-k t_prepush_interrupt_stops_every_gate` 在負載約 8 到 15 下跑了 81 秒,離 180 秒上限只剩約 2 倍。這支用假 lumos,沒量主線同一支的耗時,所以不歸因給本分支。
- 本席自己的臨時目錄已用指定的那行指令刪掉。

總結:整份最高嚴重度為 clean
