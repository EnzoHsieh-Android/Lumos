severity: minor

整批讀取的輸出、時限與逐支退回,我沒找到會做錯的路徑。下面三條都是小問題:一條是記憶體峰值,兩條是測試守不到。

### F1 一批 200 支沒有位元組上限,大檔多的專案記憶體峰值比改前高很多
severity: minor
blocking: 否
依據: repro: 造 150 支各約 4 MB 的 `.js` 提交成一個版本,分別把 `_LENS_BASE_BATCH` 設 200 與 1,走完 `_lens_base_texts` 後讀 `ru_maxrss`
```
batch 200 files 150 secs 1.6 peakMB 2640
batch 1 files 150 secs 4.1 peakMB 105
```
引句:「blobs = _nodehome_cat_blobs(root, [f"{base_sha}:{p}" for p in part], timeout=left() - 1)」

改前一次只拿一支檔,峰值跟最大那支檔成比例。改後,整批的原始輸出和切出來的每支位元組同時留在記憶體,之後還要逐支解碼。總共 600 MB 的內容,峰值到 2.6 GB。`code_files` 只排除固定幾個資料夾,簽進版本庫的打包 JS(例如 `public/vendor/`)會整批讀進來。

一般專案的程式檔是幾十 KB 以下,一批只有幾 MB,碰不到這個問題,所以列 minor。同檔已有帶總量上限的 `_nodehome_cat_blobs_capped`。

### F2 拿掉分批、一次全讀,測試照綠
severity: minor
blocking: 否
依據: repro: 把 `part = paths[i:i + _LENS_BASE_BATCH]` 改成 `part = paths if i == 0 else []`,跑 `python3.14 scripts/test_lumos.py -k t_lens_fallback_`
```
nobatch 0 ['28 passed, 0 failed']
```
引句:「_LENS_BASE_BATCH = 200   # 備援讀舊版檔案一批幾支:整批的內容同時在記憶體裡,不能一次全讀」

②「分批的接縫不漏不重」只比輸出,分不分批輸出都一樣。測試的 `cat` 包裝只記讀了哪些路徑,沒記每次呼叫收到幾支。在那個包裝裡記下每次的 `len(specs)`,斷言批次設 2 時每次不超過 2,就守得住。(改壞版在小於 200 支時行為等同一次全讀。)

### F3 非 UTF-8 的解碼方式改壞,測試照綠
severity: minor
blocking: 否
依據: repro: 把整批那條的 `decode("utf-8", "replace")` 改成 `"ignore"`,跑同一組測試;再比兩種解碼結果
```
ignore 0 ['28 passed, 0 failed']
replace False
ignore True
```
後兩行是 `"helper" in b"z = help\xffer(1)\n".decode("utf-8", e)` 的結果。

引句:「yield p, blobs[k].decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")」

圖譜的 WHY 行寫「解不開的字換成替代字,輸出跟逐支讀時逐字相同」,並綁 `t_lens_fallback_output_unchanged`。可是 `src/bad.py` 的壞位元組放在註解行,換哪種解碼都不影響結果。改成 `ignore` 後,壞位元組兩側會黏成識別字,多報一個假呼叫者。在 fixture 加一行 `help\xffer(1)`,預期清單就會翻紅。現在的程式本身是對的。

## 固定席筆記判定

| 節點 | 判定 |
|---|---|
| guard-kill | 不影響。diff 沒碰回傳碼優先序,也沒碰 `--json` 輸出 |
| lumos-cli-read | 不影響。search 的濾網沒動 |
| bound-tests-gate | 不影響。`code-loop check` 跑綁定測試的路徑沒動 |
| lumos-cli-lifecycle | 不影響。re-inject 沒動 |
| 測試假綠形態 | 符合。新測試的 `git_count` 有「現場成立」的前置斷言;F2、F3 是覆蓋缺口,不違反該合約 |
| pitfalls-code-loop、reversibility-governance-ledger、loop-convergence-recording | 不影響。改動只在派工鏡頭的備援段 |
| 只列名的其餘節點 | 只看到列名,沒逐篇讀。改動只有 `_lens_fallback` 讀檔這一段 |

## 看過、判為沒問題的

- **解碼與換行**:`\r\r\n` 兩邊都得到 `\n\n`,BOM 兩邊都保留,`git show <rev>:<path>` 本來就不套 textconv。
- **非 UTF-8 語系**:舊路徑照系統語系解碼,新路徑固定用 UTF-8,這種語系下「逐字相同」不嚴格成立。偏差方向是新版比較正確。此點是讀碼判斷,沒有實跑。
- **特殊路徑**:含引號、換行的路徑由 `ls-tree` 轉成引號形式,新舊都讀不到、都略過。含空白與中文的路徑讀得到。子模組回 `None` 或非零,新舊都略過(讀碼判斷,沒有實跑)。
- **逾時**:整批逾時後第一個項目就丟 `TimeoutError`,不會逐支重讀,外層 `except TimeoutError` 接得到。子程序由 `subprocess.run` 收掉。
- **檢查位置**:把時間檢查移到整批讀取之前,`t_lens_fallback_budget` 三條斷言翻紅,守得住。
- **沒東西要找就不讀**:`tokens` 或 `cands` 為空時,那一格的輸出跟改前相同。唯一差別是時間吃緊時,改前印「超時」,改後印 `(0)` 加上跳過原因,結果較準。
- **不當成空檔**:把讀不到的那支改成當空檔,測試照綠。但兩者輸出本來就相同,沒有可觀察的差別,不列。
- **筆記與問題單**:逐句對過程式,沒找到說錯的地方。比對腳本與兩份結果檔已入版控,「20 筆相同」和兩組中位秒數跟結果檔一致。「1,058 次、18.3 秒」那組例子我沒有重量。
- **快取版號**:輸出沒變,`_LENS_SCHEMA` 不用升。

在 `a658a624d` 的複本上跑 `-k t_lens_fallback_`,28 通過、0 失敗。我的臨時目錄 `/tmp/lumos-seat-work/code-派審備援整批讀舊版檔案/正確性-sonnet` 已刪。

**總結**:blocker 0 條、major 0 條;建議順手補 F2、F3 兩個斷言,F1 可接受或改用帶總量上限的讀法。
