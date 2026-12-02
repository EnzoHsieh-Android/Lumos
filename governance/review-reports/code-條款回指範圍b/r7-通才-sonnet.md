severity: clean

沒有 finding,所以沒有 G 編號的條目。

## 被刪的 `_clause_id_key`
已經沒有任何讀者。
- 在 repo 根對 scripts、docs、skills、`.lumos` 全部 grep,命中只剩 `governance/review-reports/` 底下的歷史卷證,以及 r6 修補後新寫的規格閘 WHY 行(說它被拿掉了)。
- 計劃第 323 行 r5 紀錄還寫著「改用 `_clause_id_key`」。這是帶日期的歷史流水,r6 紀錄在下一條,不算內部矛盾,不報。
- 測試端的三處引用在 r7-repair-review.patch 裡一併刪除,沒有懸空。

## `int(c[1:])` 的各呼叫端
`clause_bindings` 是唯一的條款列來源,每列 id 都寫成 `f"S{cid}"`,`cid` 是 `int(...)`。所以 `S007` 變 `S7`、全形 `S９` 變 `S9`,第 4301 位以上在 `clause_bindings` 就丟 ValueError。我用 `_clause_rows_noindex` 實跑,`S０１２` 得到 `S12`,結果跟這個推論一致。

- **`_scope_cover`(`scripts/lumos:15504`)**:規格閘與推送前傳入的 rows 都來自 `_scope_rows`,它先接 ValueError。測試替身沒有再往 `rows=` 塞非 `S<整數>` 的列(r6 把塞 `"S"+big` 的測試拿掉了)。
- **`_spec_trace_scope`(`scripts/lumos:18074`)**:它的 `except Exception` 把 ValueError 轉成 `scope_err`。我實跑 4301 位條款號,回傳 `({}, None, 'ValueError: …')`,沒有 traceback。4300 位剛好不會丟。
- **`cmd_spec_trace` 本身**:`ids = sorted({int(m) for m in SPEC_CLAUSE_RE.findall(text)})`(`scripts/lumos:17986`)在 `_spec_trace_scope` 之前就會對超長條款號丟 ValueError。基準版 `a6074273a` 第 17508 行是同一句,不是這次修補帶進來的,屬 r6 代裁「不擴」的共用路徑,只註記、不報。
- **`_choice_scope_hint`(`scripts/lumos:82319`)**:`sc` 來自 `_choice_plan_view`,它直接呼叫 `clause_bindings`,id 同樣已規整。
- **`_choice_scope_fill`**:呼叫端的 `try/except Exception` 照舊接住,沒有行為改變。
- **同檔其他 `int(c[1:])`**:`_choice_plan_view` 與兩處選擇點排序(`scripts/lumos:82052`、`82500`、`82505`)本來就是這個寫法,現在整份檔一致。

## RUF001 放行
- 那一筆的 key 是 `85036b66b18dd4a4`。我用 `_lint_new_key` 的公式(規則、檔名、該行片段,以 `\x00` 相接,取 sha256 前 16 碼)對 `scripts/lumos` 第 13952 行重算,結果相同。
- 它對的就是 `_SCOPE_MARK_VARIANT_RE = re.compile(r"[\[［【]…")` 那一行,reason 寫的也是刻意的全形方括號。
- 同一行還有一個全形冒號 `：`(第 72 欄),同樣是刻意的。放行按行片段算,兩處一起蓋住。
- 舊的 `80a0407cb4298c98` 是同一行改字之前的 key,現在是孤兒,不影響任何東西,只是殘留。

## 修補配對案例驗收
我跑了子集,全部通過,沒有重跑變異。
- **G1 repair**:`-k scope_huge_clause_no` 4 過、`-k scope_orphan_clause` 7 過、`-k spec_trace_scope_column` 20 過、`-k scope_hint_live_only` 14 過。
  - 新斷言「條款列已規整(`S007`→`S7`、`S９`→`S9`)」與「spec-trace 條款照數字排 `S7、S9、S10`」都綁在 `clause_bindings` 的規整上。
  - 排序鍵改成字串序時,`S10` 會排到 `S7` 前面,斷言會紅。
- **G1 preserve**:超長條款號時,規格閘印「判不了範圍覆蓋(讀條款丟 ValueError)」、rc 1、沒有 traceback;推送前回傳 `[範圍覆蓋] …讀條款丟 ValueError,判不了範圍覆蓋`。這條斷言仍在 `t_spec_gate_scope_huge_clause_no`,測試通過。
- **doc、放行兩列**:程式沒有行為差異,規格閘 WHY 行與計劃 r6 紀錄跟程式一致。

## 固定席(圖譜鏡頭)逐條答
- **有 INVARIANT 的節點**:`lumos-cli-read`(search 預設排除 superseded)、`guard-kill`(rc 優先序與 `--json` 純度)、`bound-tests-gate`、`lumos-cli-lifecycle`(re-inject)、`測試假綠形態`、`design-loop`(處置閘第五步)。
  - 這次改動只動規格閘範圍排序的鍵與條款號讀取,沒碰這些合約的程式路徑,判不影響。
  - 例外是 `design-loop` 的條款綁測試,它依賴 `clause_bindings` 的輸出。該函式本身這次沒改(只有排序鍵),判不影響。
- **只有 RISK 的 `pitfalls-code-loop`、`loop-convergence-recording`**:改動沒有相交,判不影響。
- **殘留合約**:鏡頭說殘留清單算不出來。我沒有去翻 `docs/.governance-log.jsonl` 對編號、判定與 checker,也沒有判斷。依派工詞「不用自己補算」,這一條我不判。這次 patch 的內容是範圍排序,沒有碰殘留問答的編號與文字。

最嚴重 severity:clean;blocking 共 0 條

臨時目錄 `/tmp/lumos-seat-work/code-條款回指範圍b/通才-sonnet-r7` 已用指定那一行刪除。
