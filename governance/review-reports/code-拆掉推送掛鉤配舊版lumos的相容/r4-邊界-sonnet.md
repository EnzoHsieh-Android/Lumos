severity: clean

沒有發現要列的缺陷。我用極端輸入走過握手、擋下檔解析、彙總行與逐 ref 記錄,行為都和計劃寫的一致。

**實際跑過的結果**(都在自己的臨時 clone,python3.14)

- **測試子集:**`-k t_prepush_hook_api` 21 過 0 紅,`-k t_push_summary` 30 過 0 紅,`-k t_prepush_summary` 27 過 0 紅。
  - `t_prepush_summary` 第一次跑出 16 過 11 紅,原因是我在它背景執行時改壞了同一份 clone 的 `scripts/lumos` 做變異。還原後重跑全過,那 11 紅不算發現。
- **`push-summary` 直跑:**
  - ref 名含中文和空白、種類帶 `\r`、一句欄是空字串或 `?`:都印出正確句子或通用句。
  - 舊掛鉤的三欄行:照收。
  - 第一欄寫成 `Blocked`:那行被丟掉,由 `--count` 補成「1 筆原因沒寫進暫存檔」。掛鉤只寫小寫,所以不列為發現。
  - `--count 0` 但檔裡有 blocked 行:仍列出那一筆。
- **掛鉤配假 lumos 實跑**(這組沒收到離開碼,只看輸出):
  - 只推刪除而且有擋下:九道逐 ref 閘都標「這次沒檢查(沒有要檢查的推送行)」。
  - 只推刪除而且乾淨:不叫彙總。
  - tag 加中文分支同時擋下、種類行帶 `\r`:3 筆 1 道閘,句子與 ref 正確。
- **握手遇到 BOM,或第一行前有雜訊:**整次擋下,訊息印出實際讀到的那一行。計劃寫明只看標準輸出第一行,失敗方向是擋,所以不列為發現。
- **寫碼時漏掉的邊界:**十位數以上的版本號沒有測試。regex 限 1 到 9 位,超過就擋,方向安全。

**配對案例**

repair(旗標檢查器改用解析結構):
- **修後行為:**`t_prepush_hook_api_flags_pinned` 全過,含 ⑥⑦。在 clone 裡拿掉 lumos 的 `push-summary --refs`,⑤ 翻紅並指名 `push-summary: --refs`。
- **修前同一變異**(2451f454):⑤ 也翻紅。所以抓「旗標被拿掉」的能力修前就有,這次修補保住了它。
- **⑥⑦ 的修前結果:**未判定。修前函式的參數是 `lumos=None`,沒有 `tree`,新案例套不上去。
- **原缺陷的修前紅證據:**未判定。從修補差異看,修前版本只讀用法段,已經排除說明文字,我沒看到行為上的缺陷,看起來是改用單一真值來源的重構。

preserve:
- ⑤ 對真 lumos 不誤報,①到④ 照綠。
- **合進主線:**主線與修後版本的測試函式,在被審版本裡沒有同名重複。相對主線少掉 5 支,都是舊版相容的測試(`cl_reason` 兩支、`feature_branch_old_lumos`、`plain_summary_anchor_note`、`secret_scan_old_lumos`),是刻意刪的。
- 〈回退〉節與舊計劃文句那兩組屬文件包,本席未判定。

**圖譜固定席**

| 節點 | 判定 | 理由 |
|---|---|---|
| Issues/code-loop守衛main-direct盲區 | 不影響 | 仍照 stdin 的推送行逐 ref 判,`--diff` 範圍推導沒改 |
| bound-tests-gate(★INVARIANT★) | 不影響 | `code-loop check` 回 1 仍擋;只是固定帶 `--keep-going`、`--push-old`,舊 lumos 由握手先擋 |
| pitfalls-code-loop | 不影響分級 | 只把 `--pushed-ref` 改成一律帶 |
| lumos-cli-read(★INVARIANT★) | 不影響 | 沒動 search |
| guard-kill(★INVARIANT★) | 不影響 | 沒動 kill 的回傳碼與 `--json` 輸出 |
| 測試假綠形態(★INVARIANT★) | 沒看到破壞 | 我抽查的新測試有前置斷言(③④⑥⑦) |
| reversibility-governance-ledger | 相容 | `prepush-summary` 事件只多一個 `skipped` 欄 |
| loop-convergence-recording | 不影響 | 沒動記帳收斂路徑 |
| 只列名的那批節點 | 不影響 | 我那一包只改推送掛鉤、`hook-api`、`push-summary` 和句子表,沒有逐篇打開讀 |

**殘留必答**

- **有沒有新增殘留:**沒有。`governance/residual-index.json` 在 969ff7a35..6647b7c77 沒有改動;治理帳新增 59 列,其中 `residual-ask` 0 列。
- **問答有沒有換編號或改字重問:**沒有新增的問答,所以沒有。
- **第二個代理是不是另一個代理:**沒有對應的問答列,所以不適用。

臨時目錄 `/tmp/lumos-seat-work/code-拆掉推送掛鉤配舊版lumos的相容/邊界-sonnet` 已刪,別席的資料夾沒碰。

總結:整份最高嚴重度為 clean
