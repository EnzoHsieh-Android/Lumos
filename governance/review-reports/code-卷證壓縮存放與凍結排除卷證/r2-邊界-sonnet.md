severity: minor

第 2 輪(邊界席)審查報告。審的是修補差異 `bb3fa69b8` → `3eb2f654d`,也讀了完整凍結差異。

## 發現

### C1 查下一步對壞掉的 .xz 也說「已壓縮存放,讀側會自己解壓」
severity: minor
blocking: 否

引句:「_sp_xz = _evidence_xz_sibling(_sp_abs) is not None」

這一句讓 `loop next` 把「旁邊有同名 .xz」直接當成「已壓縮存放」。判法只看 `lexists`,不看 .xz 讀不讀得出來。

重現步驟:
1. 造一個迴圈,最後一輪沒記 `spec_path`,所以取到的是 r1 的快照。
2. 刪掉 r1 原檔,旁邊放一個 0 位元組的 `r1-snapshot.patch.xz`,或放一個同名的資料夾。
3. 跑 `lumos loop next code-nx --repo <根>`。

輸出:
- 文字模式印「帳上最後記到的審查材料(第 r1 輪):…(已壓縮存放成同名 .xz,讀側會自己解壓)」。
- `--json` 回 `"exists": true, "compressed": true`。
- 實際上讀側會判讀不到。

修前,同一輸入印的是「★這個檔案現在不在了★」,所以「已壓縮存放」這句謊話是修補新帶進來的。
歸因:有證據的修復回歸。我只跑了修後版(對 `3eb2f654d` 的 `scripts/lumos`)並讀程式,沒有另跑修前版;修前行為是由 `exists: _sp_abs.exists()` 這行推出來的。

### C2 .xz 已經正確、但唯讀時,指令回 rc1「沒壓完」,原檔永遠刪不掉
severity: minor
blocking: 否

引句:「旁邊原本就有的 .xz 沒動、」

重現步驟:
1. 原檔與正確的 `r1-snapshot.patch.xz` 並存,把 .xz 設成 `chmod 444`。
2. 跑 `lumos loop evidence-xz <原檔> --repo <根>`。

輸出:`沒壓完:…落盤或讀回失敗(PermissionError);旁邊原本就有的 .xz 沒動、原檔沒動`,rc1,原檔和 .xz 都還在。

原因是 `scripts/lumos:1632` 的 `_evidence_xz_sync` 用 `os.O_RDWR` 開檔做 fsync。這條路徑修補前後都一樣,是修補沒碰到的舊問題。
歸因:有證據的原有漏查。我只跑了修後版,沒另跑修前版;修前版這段 `_evidence_xz_sync` 沒被改動,是讀程式推的。

## 修補三問

**① 原問題的修復效果有什麼行為證據?**
- 回放 golden:`rows` 含 `None`、含 `5`、`rows` 為 null 時,修前回放 `Traceback`(TypeError)。修後全部印「golden 自身損壞」、rc1。我對修前與修後兩版都實跑過。
- 逐塊壓縮的記憶體:40 MiB 亂數檔,tracemalloc 峰值 135 MiB。多出的部分是 lzma 編碼器自己的約 94 MiB 配置,不是第二份資料。
- 100 MiB 亂數檔實測常駐記憶體峰值約 476 MiB,可是我沒對修前版跑同一個輸入,所以不能說修補確實降低了峰值。
- 大檔會先印「壓縮中」,訊息開頭「沒壓完:」與「擋下:」已分開(rc1 與 rc2)。
- 本機跑 `-k evidence_xz`:165 passed、0 failed。
- 其他 G1 到 G6 的細項我沒逐條獨立驗,只靠上面那一輪測試通過。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**

解壓核心 `_evidence_xz_stream`,以下輸入修前修後的結果相同:
- 0 位元組 xz 檔、檔尾少一位元組、檔尾多一位元組、兩個 xz 串流相接、四位元組補零、舊 `.lzma` 格式、只有檔頭六位元組,一律讀不到。
- 空內容壓成的有效 xz,讀得到 0 位元組。
- CRC32 與無檢查碼的 xz 讀得到。
- 輸出上限用 1000 位元組縮小後實測,剛好等於上限讀得完,加一位元組讀不到。`_evidence_xz_sha256` 同樣。

壓縮指令,在 `lumos loop evidence-xz` 的實跑:
- 0 位元組快照可壓。
- 路徑含空白或中文的可壓。
- 中間夾 `../` 但最後解到同一檔的可壓。
- 路徑大小寫不同的拒壓(rc2)。
- 同一路徑在帳上記兩種指紋的拒壓。
- 帳有壞行的拒壓。
- 判定檔不是 JSON、是 `[]`、或 `rows` 不合格的拒壓。
- 帳上快照路徑指向 FIFO 或資料夾的拒壓(「不是一般檔案」)。
- 原檔所在資料夾唯讀時,rc1 並印「原檔沒動」。
- 一次給多個檔混著該收、該拒、路徑錯誤的,逐檔處理,總離開碼是 2(沒有「已動手但失敗」的 rc1 時)。

`loop next` 的壞 .xz 例外見 C1。

**③ 新發現的同一案例在修前、修後各是什麼結果?**
- C1:修前印「不在了」,修後印「已壓縮存放」(後者較誤導)。
- C2:修前修後相同,都是 rc1。

## 其他鏡頭

- **pitfalls**:`pitfalls-builtin` 共 5 條,全是「檔案 handle 有沒有 with/確定 close」,全判誤報。
  - `scripts/lumos:1632`、`1639` 是 `os.open`,有 `try/finally os.close`。
  - `scripts/lumos:1774`、`1800`、`41760` 是 `with open`。
  - `lint:ruff` 報的複雜度與全形字元等是整個檔案既有的雜訊,不針對這次修補。
- **圖譜固定席**,判都不受影響:
  - 這份差異沒動 `lumos-cli-read` 的 search 排除 superseded 規則。
  - 沒動 `guard-kill` 的離開碼與 JSON 規則。
  - 沒動 `bound-tests-gate` 的綁定測試真跑規則。
  - 沒動 `lumos-cli-lifecycle` 的 re-inject 規則。
  - 沒動 `測驗假綠形態` 對「還原翻紅釘」的要求。
  - `loop-convergence-recording` 的 ★RISK★:新事件 `("design-loop","evidence-xz")` 已歸入不算關門表,治理統計分母也排除它。我另外實跑統計輸出,沒有誤算。
  - `canary-record未落盤事件` 只牽連 `scripts/test_lumos.py`,沒看到壞影響。
- **殘留段**:派工詞寫「算不出來」,我自己沒有翻 `governance/residual-index.json` 與治理帳,所以「問答有沒有換編號或改字重問」「第二個代理是不是另一個代理」這兩問未判定。

## 未驗範圍

- 沒實跑 512 MiB 輸出上限,只用縮小的上限驗了邊界。
- 沒驗檔頭宣告大字典的記憶體上限,只靠既有測試 `t_evidence_xz_rejects_bomb_truncated_trailing` 通過。
- 實測 210 MiB 快照壓縮花 213 秒,「壓縮中」訊息寫的「一兩分鐘」偏樂觀,屬措辭,沒當發現報。
- 回放的 `files` 欄位若是壞形狀(例如值不是物件)會崩潰,這是修補前就有、修補沒碰的範圍外問題,沒當發現報。

最高等級:minor
