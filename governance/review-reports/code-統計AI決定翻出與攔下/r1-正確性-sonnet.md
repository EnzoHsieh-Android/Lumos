severity: major

我走完整份 diff,實跑了 6 支新測試(`-k t_gov_ai_decisions`,12 項斷言全綠),另在臨時目錄的複本上做了崩潰重現與一次改壞實驗。複本已照指定的字面指令刪除,repo 內沒有改任何檔。

## Findings

**1. 清單檔缺 `plan` 欄位或型別不對,整個 `gov --stats` 崩掉。**

severity: major
blocking: yes
file: `scripts/lumos:22726`
依據: repro: 在臨時複本內,把一份收過的 `P_計劃.before.json` 刪掉 `plan` 欄位,再跑 `gov --since 9999 --stats`

`_gov_ai_lists` 用 `rel = docs[0]["plan"]` 直接取值,接著做 `rel not in env.notes`。但 `_sd_load` 的合格檢查(`scripts/lumos:21550` 一帶)只驗 `kind`、`list`、`made`、`sha`、`base`、`rows`,沒有驗 `plan`。手改或合併衝突弄壞的清單,只要 `plan` 缺了或不是字串,就能通過 `_sd_load`,然後在這裡炸掉。

這跟計劃 S2「清單讀不懂就講份數、印算不出來」和〈範圍〉3「回傳碼不變」都衝突:讀不懂的清單應該被數成「讀不懂 N 份」,現在卻讓整個指令掛掉。前面的統計段都已印完,最後這段才炸,回傳碼變 1。

引句:「        rel = docs[0]["plan"]」

```
# plan 欄位刪掉
RC 1
  File ".../scripts/lumos", line 22726, in _gov_ai_lists
    rel = docs[0]["plan"]
KeyError: 'plan'
# plan 欄位改成 ["x"]
RC 1
  File ".../scripts/lumos", line 22727, in _gov_ai_lists
    if rel not in env.notes or not (env.vault / rel).is_file():
TypeError: cannot use 'list' as a dict key (unhashable type: 'list')
```

修法方向:在 `_gov_ai_lists` 先判 `isinstance(rel, str)`,不是就當成讀不懂(`bad += 1`)。`gov --stats` 是唯讀報表,可以再給這一段加整段防崩。

**2. 找不到清單資料夾與「資料夾不安全」兩種情況,都印成「沒有清單檔」。**

severity: minor
blocking: no
file: `scripts/lumos:22713`
依據: file: `scripts/lumos:22713`

`governance/spec-decisions` 若是符號連結,`_repo_path_unsafe(...)` 會回 truthy,函式回 `None`。呼叫端把 `None` 一律印成「還沒有計劃收過清單(專案根目錄的 … 沒有清單檔)」。資料夾明明存在、只是因為不安全沒讀,卻被印成「查過了、沒有」,違反「算不出來要講原因」的誠實層。

引句:「    if not d.is_dir() or _repo_path_unsafe(rr, _SD_DIR, dirs=True):」

**3. 舊帳沒有 `origin` 欄的放行讀成 human,這條行為沒有測試保護。**

severity: minor
blocking: no
file: `scripts/lumos:22443`
依據: repro: 把複本內該行的 `or "human"` 改成 `or "ai"`,再跑 `-k t_gov_ai_decisions`,結果 `12 passed, 0 failed`。

```
12 passed, 0 failed
```

`_gad_choice_out` 的所有放行事件都帶了 `origin`,沒有「舊帳缺 origin」的列。改壞之後,舊帳裡人放行的「不是需求」會被算成 AI 放行,測試照綠。這條預設只寫在程式註解裡,不在 S1–S6 驗收條款內,所以降為 minor。

引句:「# 舊帳沒有 origin 讀成 human(同 sit_waive)」

## 其餘鏡頭(查過沒問題,或不適用)

- **清單只有 before 或只有 after**:不會誤判。只有一份讀得懂時,題數只算那一份,讀不懂的份數另外印。
- **同一題答兩次**:以後面為準,由 `_sd_answers` 的字典覆蓋決定,S1 第二段有測。
- **`same_as` 指到另一份清單的題**:`_sd_by_item` 以 `same_as or id` 併成一題,合併正確。
- **`v-` 開頭的回答**:題數只從清單算,清單裡沒有的 `v-` 回答被忽略,沒有誤算。
- **不相干的 `.json`**:被 `re.fullmatch` 擋掉。
- **資源**:清單每份有 8MB 上限,計劃全文每份只讀一次。
- **寫一半的壞 JSON**:`_sd_load` 會接住,算進「讀不懂」,S2 有測。
- **唯讀**:這段沒有任何寫入。
- **選擇點分類順序**:人裁寫回 → 不是需求 → 其他人放行 → AI 放行 → AI 補測試殺掉 → 無處置,順序與計劃一致,6 類各 1 行的情境算得對。
- **`--since` 與每行最新一筆**:窗口外的判讀不入帳,這是計劃決定 6 的設計。測試只用 `--since 9999`,窗口交互沒測,但講不出具體失敗場景,不標。
- **時間**:不適用。
- **計劃〈AI 自己補的決定〉1–9**:程式行為與每一條一致。
- **圖譜鏡頭**:這次沒附固定席筆記,證據包只有 lint、pitfalls、secret-scan 的狀態,沒有逐條必答的節點可判。我沒有發現這份 diff 破壞圖譜節點宣稱的合約。

總結:這輪最高等級 major
