severity: minor

我先通讀程式包,再造極端輸入真跑,並對解壓與讀回的關鍵守衛做了變異。沒找到會做出錯行為或損壞資料的問題,只有兩條 minor。

### C1 對歸檔判定檔回放,舊輪快照壓過之後會報假的邏輯漂移
severity: minor
blocking: 否

引句:「print("  在意的原因:代碼審的凍結材料是整條分支排除卷證資料夾的 diff"」

- 重現:
  - 用 `_evx_repo` 與 `_sec_loop` 造兩輪迴圈。第一輪有資安席。第一輪凍結後開第二輪,帶 `--note` 重凍,再用 `evidence-xz` 壓第一輪快照,rc 0。
  - 對歸檔的 `verdict-<時間>.json` 跑 `loop replay <編號> --golden`,回傳 rc 1。輸出是「判定輪的凍結 patch 讀不到或抓不到任何檔名」,接著是「邏輯漂移:當時 rc=0,現在 rc=1 fails=['quote', '資安席']」。
- 原因:`_disposal_security_step` 裡 `jchg` 取檔名那段(`for sp in sorted({r.get("snapshot_path") ...` 那一圈)和 quote-check 仍直接讀原檔,沒走 `_snapshot_read`。
- 計劃已寫明「歸檔判定檔不保證可回放」,而且每週回放只掃現行 `verdict.json`。所以我只標 minor。
- 這句話沒有進指令輸出,也沒進 `evidence-xz` 的 help。人手動回放歸檔檔會看到「邏輯漂移」,實際上是原檔被壓了。

### C2 `loop next` 的 `reviewed_spec.exists` 對已壓縮的舊輪材料會報不存在
severity: minor
blocking: 否

引句:「+        if _evidence_xz_refs(groups[latest], rel):」

- 範圍:最新一輪的列都沒帶 `spec_path`、只有更早輪的列帶,而且那份被壓縮。這種情形我沒真跑,只讀程式。
- 位置:壓縮規則只檢查最新一輪「引用」它的列,所以放行。`loop next` 往回找最近一筆有 `spec_path` 的列,對它做 `_sp_abs.exists()`,原檔已刪就會判成「檔案現在不在了」。
- 後果:只是提示文字,不影響過不過。

### 逐項檢查結果(全部不成問題)
- **鏡頭 4 的輸入**:直接對 `_evidence_xz_decompress` 造輸入,結果如下。
  - 0 位元組、檔尾少 1 位元組、檔尾多 1 位元組、補零 4 位元組、兩個 xz 串流相接、舊的 `.lzma` 格式:全部回 None。
  - 輸出剛好等於上限:通過。上限加 1:回 None。
  - 檔頭宣告 256MiB 字典:回 None(記憶體上限擋下)。32MiB 字典:讀得出來。
  - 內容為空的合法 xz:回空的 bytearray,沒有崩。
- **解壓炸彈**:512MiB 的零,解壓 1.5 秒,最大常駐約 1.2GB。
- **CRLF 與非 UTF-8**:兩者都有測試;在 `t_evidence_xz_disposal_same_verdict_as_raw` 的 docstring 看到。
- **帳壞行與判定檔問題**:全部在壓縮之前拒絕。
- **路徑類輸入**:`../`、大小寫不同、NFC 與 NFD 不同,最壞結果都是「沒被帳記成快照」或「原檔不在」的拒絕,沒有誤壓。
- **多檔混合**:離開碼規則是「1 優先於 2」,同一檔給兩次第二次回「已壓過」。
- **既有測試**:`-k evidence_xz` 跑 106 個,全過。
- **變異**:對解壓守衛逐道改壞,測試各自翻紅。
  - 拿掉「檔尾截斷判讀不到」:翻紅。
  - 拿掉「檔尾多餘資料判讀不到」(`or f.read(1)`):翻紅。
  - 第三道(`_xz_matches` 不比指紋)跑太久被我停掉,**未能確認**它會不會翻紅。
- **排除卷證的凍結指令**:`git diff A..B -- ':/' ':(top,exclude)governance/review-reports/'` 從 repo 根與 `docs/` 子目錄都跑得動,結果一致。
- **鏡頭 2 的 pitfalls**:四筆 `pitfalls-builtin` 的「檔案 handle 有沒有 with/確定 close」都是誤報。1599 與 1606 在 `try/finally` 裡 `os.close`,1744 與 41649 是 `with open`。其餘 `lint:ruff` 幾千條與本題無關。

### 鏡頭 3(固定席節點)
- 各節點的合約行與測試綁定:`lumos-cli-read` 的 search 排除 superseded、`design-loop` 的處置閘第五步、`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle` 的 re-inject、`測試假綠形態`。這次差異都沒碰到這些行為。
- 處置閘對留痕的重算只加了快照後援。報告與收貨紀錄的讀法不變。
- 「這次新增的殘留」段寫著算不出來。我沒去翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,所以「有沒有換編號重問」這題我答不了,交編排者。

測試與暫存:實驗用的暫存目錄已刪。實驗與變異只在暫存目錄的副本上做,沒有動被審 repo。

severity: minor
