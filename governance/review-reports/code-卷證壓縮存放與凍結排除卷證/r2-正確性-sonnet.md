severity: clean

# 第 2 輪審查報告(正確性鏡頭,sonnet 席)

沒有找到會出錯的輸入。每個我挑的具體輸入,都走完了修補差異的執行路徑,結果都對。

## 已驗證的主張

**1. 原檔逐塊讀取的壓縮路徑(`_evidence_xz_one`)**
- 空檔:`f.read` 第一塊就是空,`enc.flush()` 產出合法的空內容 xz,指紋等於空內容指紋,路徑沒有問題。
- 原檔與 .xz 同時存在:`enc` 不建立、`pieces` 為空,只算原檔指紋,接著走 `_xz_matches()`,不重寫 .xz。
- 兩個失敗出口:讀原檔丟 OSError 和壓縮丟其他例外,都印「沒壓完:…沒動任何檔」並回 1。此時 `os.unlink` 與 `_write_bytes_atomic` 都還沒碰,原檔、.xz、暫存檔三處都維持原樣。
- 指紋不符(rc2)發生在寫入之前,什麼檔都不新增。
- 落盤失敗或讀回失敗:`if not has_xz:` 才刪 .xz,既有的 .xz 保留,訊息分兩種寫。這是第 1 輪合約 C3 的修補,我逐行走過,是對的。
- 刪原檔之前,所有路徑都已經過「磁碟讀回後指紋等於帳上」這一關(`_xz_matches()`)。
- `has_raw` 改成 `_evidence_xz_sibling(p) is not None`:在「兩者都不在」已於前面提早 return 的前提下,與 `not has_raw and has_xz` 等價。
- 刪原檔失敗後重跑:會走到「原檔與 .xz 都在」的分支,只刪原檔。與訊息教的救法一致。

**2. 共用解壓核心(`_evidence_xz_stream`)**
- 整份版與指紋版共用同一支判法。串流後多接四個零位元組、多接垃圾、第二個串流、截斷、讀到一半丟 OSError,都回 False,指紋版回 None。
- 輸出剛好等於上限時照常讀完,多一個位元組就回讀不到,與計劃 S14 一致。
- `_snapshot_read` 改用 `_evidence_xz_sibling`:原檔存在(含斷鏈、資料夾)就只讀原檔。兩者都不在時,`read_bytes` 丟 FileNotFoundError,回 `("unreadable", False, None)`。帳上路徑含 NUL 時 `lexists` 回 False,`read_bytes` 丟 ValueError 被接住。與計劃 S1、S4 一致。

**3. `_golden_rows_parse` 三處共用**
- rows 本身不是清單回 None;元素不是字串、解不出來(含 RecursionError)、解出來不是物件的列放 None。
- 回放重算、壓縮指令判定輪、完整性檢查三處對這些形狀各自走對:前兩處判損壞或拒壓,完整性檢查略過 None 列。
- `g.get("rows") or []` 與 `or []` 兩層都有墊底,不會因 None 而丟例外。
- 舊程式碰到非字串元素會 TypeError,新版改成判 golden 損壞。我認為這是行為改善,不是回歸。

**4. 其他修補點**
- `_replay_blob_is_xz` 只讀 6 位元組就 kill,`with` 結束時關 stdout 並回收。git 叫不起來(OSError)或 blob 編號格式不對時回 False,只影響訊息措辭。
- `loop next`:`reviewed_spec.exists` 現在是「原檔在或旁邊 .xz 在」。整段包在 `try/except Exception` 內,出錯只會落到 `_sp_degraded`。
- `LOOP_NOT_CLOSE_EVENTS` 補登 `("design-loop","evidence-xz")`。`_loop_close_stamps` 只認 `LOOP_CLOSE_EVENTS`,不會把壓縮事件誤算成關門。
- gov-stats 的 `dl` 只排除 `kind=="evidence-xz"`,其他事件(含重凍)算法不變。
- `_evidence_xz_compressed_hint` 只在 `OSError` 與 `ValueError` 時當成「不是壓縮」。資安席那段 `except OSError` 取得的 `junread` 元素是字串,不會有其他例外型態。
- 資安席一步與引句檢查在判定輪快照被壓時只多講一句提示、不去讀 .xz,與計劃「判定輪不壓、歸檔判定不保證可回放」一致。

**5. 實跑**
- `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k evidence_xz`:165 通過、0 失敗。其中包含壓縮後處置閘與回放的比對(`t_evidence_xz_disposal_same_verdict_as_raw`、`t_evidence_xz_loop_replay_*`),證明壓完讀得回來。
- 我讀了新增測試的實作。`existing_xz_kept_on_failure`、`sha256_same_rules_as_reader`、`golden_rows_parse_shared` 都用行為斷言(檔在不在、位元組沒變、rc、訊息開頭),不是結構檢查,且各自寫了翻紅釘。我沒有在副本上實際改壞程式來驗證這些測試會翻紅。

**6. pitfalls 清單**
- 內建題目 5 條,全是「檔案 handle 有沒有 with/確定 close?」,判定為誤報:
  - `scripts/lumos` 1632、1639 是 `_evidence_xz_sync` 的 `os.open`,都在 `try/finally: os.close` 裡。
  - 1774、1800 是 `_evidence_xz_one` 的 `with open`。
  - 41760 是 `_snapshot_read` 的 `with open(xz,"rb")`。
- 另有大量 `lint:ruff` 既有告警,如複雜度、`datetime.now`、歧義變數名。命中位置不在本次邏輯路徑,不算新增問題。

## 修補三問

1. **原問題的修復效果有何行為證據?** 第 1 輪各組都有對應新測試且全數通過:記憶體不同時留三份、壓縮片段釋放、大檔印壓縮中、既有 .xz 在失敗時不刪、rc1 訊息開頭「沒壓完:」、事件歸類與 gov-stats、`loop next` 不誤報「不在了」、判定檔 rows 解析共用。上面的實跑(165 條)是證據。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 成立。多檔混合時 rc 優先序(1 優於 2)、原檔與 .xz 同在、只剩 .xz 已壓過、斷鏈或資料夾原檔不改讀 .xz、報告與收貨紀錄不後援,都沿原條款。
3. **新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現,不適用。

## 圖譜鏡頭(固定席)

- `Systems/loop-convergence-recording`(★RISK★):這次補登 `LOOP_NOT_CLOSE_EVENTS` 正是它宣稱的新事件要歸類,守衛 `t_loop_close_kinds_classified` 與新增的原始碼字面值守衛都在跑。不影響合約。
- `Systems/guard-kill`、`Systems/lumos-cli-read`(search 預設排除 superseded)、`Systems/bound-tests-gate`、`Systems/lumos-cli-lifecycle`(re-inject)、`Systems/測試假綠形態`:差異沒有碰到它們的程式路徑,三份合約行為不受影響。
- `Systems/測試假綠形態`:新增的壓縮測試多數帶翻紅釘與前置斷言(例如 `n[0] == 2` 證明走到讀回那一步),符合該 INVARIANT 的方向。
- `Systems/pitfalls-code-loop`:該處的凍結指令描述已改成 `_EVIDENCE_FREEZE_DIFF_CMD` 單一來源。
- 「這次新增的殘留」段寫著算不出來(時間預算用完)。我沒有查 `governance/residual-index.json` 或治理帳,所以無法逐條回答「問答有沒有換編號或改字重問」「第二個代理是不是另一個代理」。這部分標 ⚠ 交編排者。

## 未驗範圍

- 沒有在臨時副本上對每道新增檢查各改壞一次、驗測試是否翻紅。
- 沒有實測 200 MiB 以上的大檔記憶體峰值。
- 沒有檢查殘留段。
- 沒有實跑「寫到一半被 kill」的情況。我只讀了 `_write_bytes_atomic` 對 BaseException 會刪暫存檔的路徑。被 SIGKILL 時可能留下 `*.tmp-wlf`,計劃 S16 讓 .gitignore 忽略它。

最高等級:clean
