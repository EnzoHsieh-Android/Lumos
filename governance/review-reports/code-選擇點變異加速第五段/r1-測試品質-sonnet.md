severity: minor

## T1 `names` 上限 20 支的邊界沒有測試守著
severity: minor
blocking: 否,行為目前正確,只是計劃〈做法〉3 寫的上限 20 沒有測試守,屬於 minor。
引句:「mg.isolated[c.plat] = {"lane": lane0, "n": len(out), "names": out[:20]}」
1. 變異:把 `out[:20]` 改成 `out[:19]`,跑 `-k choice_kill_merge_isolate`,43 支全綠。
2. 原因:測試最多只有 2 支被移出,名單切片的上限從來沒走到。`out[:1]` 有被抓到(S3 兩次移出那案紅),但 19、20、21 之間差一的錯抓不到。
3. 影響:計劃寫上限 20 是為了不讓治理帳那筆擠掉 `tests` 清單。上限被改大,治理帳可能變肥,現有測試不會紅。
4. 補法:造 21 支以上被移出的情境,斷言 `names` 恰 20 支、`n` 是 21。

## T2 警示「前 10 支加『等 N 支』」的截斷沒有測試守著
severity: minor
blocking: 否,只影響標準錯誤的顯示,不影響判定或記帳。
引句:「shown = "、".join(_kill_esc(x) for x in out[:10]) + (f" 等 {len(out)} 支" if len(out) > 10 else "")」
1. 變異:把 `out[:10]` 改成 `out[:3]`,全綠。
2. 原因:S1、S3 的警示最多列 2 支,超過 10 支的分支從沒走到。
3. 補法:移出 11 支以上時,斷言警示出現「等 11 支」且只列前 10 支名字。

## T3 移出重跑帶不帶事件腳本,只被「腳本被拒」那案守住,「腳本被接受」那案沒有
severity: minor
blocking: 否。作者在〈做法〉1 偏離了「重跑沿用第一次最後用的腳本」,現有測試抓不到這個偏離,但目前行為正確。
引句:「mcmd, el, kind, why, bad, stray = _kill_merge_base_run(mg, c, sh, lane, nf, min(cap, max(mg.remaining(), 1.0)), init)」
1. 變異:把移出迴圈那次 `_kill_merge_base_run(..., init)` 的最後一個參數改成 `None`,43 支全綠。
2. 原因:唯一帶腳本的移出案是「第一次帶腳本沒結果檔、改不帶」,這時 `init` 本來就是 None,改成 None 結果相同。第一次帶腳本且被接受、之後移出重跑的案沒有。假 Gradle 對有沒有腳本也不分辨結果。
3. 影響:移出重跑若丟掉腳本,事件輸出就沒了。逾時被收掉時,就看不出誰紅、誰開始了沒結束。
4. 補法:測「腳本被接受、b 紅、移出後通過」,斷言重跑的指令帶 `init`。可用 `_ckm_iso_base` 檢查 calls 裡的指令字串。

## T4 `_GOV_FIELD_TYPES` 型別表漏掉 `merge_isolated` 不會紅
severity: minor
blocking: 否。型別表只決定讀者遇到型別錯時是否跳過那一行。
引句:「**dict.fromkeys(("merge_why", "merge_trips", "merge_reopen", "merge_init_off", "merge_isolated"), (dict,)),」
1. 變異:從元組拿掉 `"merge_isolated"`,43 支全綠。
2. 原因:測試只驗正常形狀(dict)與缺欄,沒有 `merge_isolated` 是錯型別(例如字串)的帳行,所以型別表有沒有登記都一樣。
3. 補法:在 gov 讀帳那段加一行 `merge_isolated` 是字串的舊帳,斷言它被跳過或讀成空字典。

## T5 沒有翻紅、但判定為等價變異的幾條,列出備查
severity: minor
blocking: 否。
引句:「while kind == "fail" and bad and not stray and rounds < _CHOICE_MERGE_ISOLATE_ROUNDS:」
1. M14:把 `kind == "fail"` 改成 `kind != "pass"` 全綠。逾時、rc 1、編不過、沒跑乾淨時 `bad` 一定是空,所以這個改法行為相同。`bad` 空的守衛已經擋住,不算漏。
2. M21:拿掉 `c.merge_solo` 的開頭清空全綠。`_kill_merge_iter` 只在 `how == "pass"` 才用它,而 pass 之前一定重新賦值,所以也是等價。
3. M17 是我寫成了空變異(替換前後相同),不計。

## 已讀,無 finding 的部分
- **移出迴圈本體(`_kill_merge_base`)**:已用變異驗過,下列改壞都有測試翻紅。
  - 去掉 `not stray`(M1):紅 2。
  - 輪數上限 `<=`(M2):紅 1;改成 1 輪(M2b):紅 6。
  - 剩餘門檻 `<1`(M3):紅 2,連 baseline 子集也紅 2;`<3`(M3b):紅 10。
  - 迴圈內拿掉 `hk.between`(M4):紅 1。
  - 移出重跑上限不用剩餘時限重算(M7):紅 1。
  - 回傳 `lane+out`(M6):紅 9。
  - `rest` 沒排除 `bad`(M24):紅 23。
  - `out` 不累加(M16):紅 2。
  - 腳本拒收的記帳(`init_off`)只在無移出時記(M5):紅 1。
  - 移出重跑沒有重設 `init`(M23):紅 4。
- **補跑與結算**:
  - `_kill_merge_emit` 不補跑(M8)紅 9。
  - 一律進 `mg.survived`(M9)紅 4。
  - `_kill_merge_iter` 不 yield 補跑列(M10)紅 8。
  - `stray` 恆空(M11)與只比 `==`(M22)都紅。
  - 這幾條都能抓到「補跑殺掉卻記成 merged」「移出的沒跑卻記成存活」。
- **記帳欄位**:`lane`、`n`、`names[:1]`、report 不帶 `merge_isolated`、gov 讀缺欄不補(M12a、M12b、M12c、M18、M19)都紅。
- **預期值與情境**:預期值是字面值,跟〈預期值表〉S1–S4 逐列對得上;`__mfail_by__` 造的情境(狀態、測試名逗號串)沒有拿實作算 expected,也有前置斷言(合併基準依序、呼叫數)確認情境成立。
- **S5(`t_choice_kill_no_merge_unchanged`)**:這次改的是 `beh` 加一個 `__mfail_by__` 鍵。我沒有對 `--no-merge` 開關本身做變異,所以不能宣稱它能抓到「`--no-merge` 仍移出」。我也沒有針對這一條做 `S6 baseline` 之外的變異。
- **`t_choice_kill_merge_baseline` 改成 `[one, "bravoCase,charlieCase"]`**:M3、M3b、M24 都讓它紅,新增的合併基準次數有實際守住;註解也交代了為什麼多一次。
- **表態記錄(py-* 全 na)**:這批沒有 async 或並行;我的實驗也沒碰到相關路徑,未反駁。

實驗複本已用字面絕對路徑刪除,`/tmp/lumos-seat-work/code-選擇點變異加速第五段/` 下已無我的目錄。

最嚴重:minor
blocking 條數:0
