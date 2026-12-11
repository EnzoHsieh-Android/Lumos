severity: minor

我讀完整份 diff,並在臨時 clone 實跑了 `evidence-pack`、`_evidence_pack_build` 的大量輸入(4 萬筆、含 3 筆密鑰)和 `_lens_evidence_text`。實跑時 `evidence-pack` 約 10 秒。20000 筆 lint 加 20000 筆 pitfalls 時,檔案 916 KB、耗時約 0.5 秒,lint 先被刪光,再刪 pitfalls。逐行、被刪行為、跨檔追蹤、重用、效率、慣例六個角度我都過了,沒找到會讓行為出錯的洞。只有下面兩條小問題。

我沒實跑 `dispatch-lens --evidence`。圖譜段的計算太慢,120 秒被轉到背景。我沒有讀測試總檔裡的測試(S1、S2、S3、S19 等)。S4–S12 的測試我只從 `test_lumos.py` 讀了一部分。所以 S12 排序和 S14 各失敗代碼的結論,是讀程式碼推的,不是跑出來的。

## Findings

### 範圍格式不合時回報的失敗代碼是 `git_failed`,誤導使用者
severity: minor
blocking: 否
引句:「return fail("git_failed", "範圍要長成 <base>..<head>(恰好一個 ..、兩端都有、不能是 ... 或 - 開頭)")」
file: `scripts/lumos`(`_evidence_pack_range`,patch 約 1134 行)
- 輸入是 `--json` 加上 `a...b` 或 `-x..y`。
- 走到第一個 `fail("git_failed", …)` 時,`pack_fail` 印的是 `git_failed`,但錯的是範圍寫法。
- 計劃列的七個代碼裡沒有「範圍格式」,所以用戶端只能靠 stderr 文字分辨。
- 沒有資料損壞,編排者讀到的代碼會偏離實情。

### 國際化字串、落差:略過不報
- 本席沒有可引的 diff 句,不列為 finding。

### 已放行(waived)的告警不會在證據包留痕
severity: minor
blocking: 否
引句:「kept = [c for c in new if c.get("key") not in waivers]」
file: `scripts/lumos`(`_lint_new_tools`,patch 約 470 行的既有行)
- 證據包收的是 `out["new"]`,已放行的告警在這裡就被扣掉。
- 輸入:某條告警人工放行過,範圍內又有它。
- 結果:來源狀態列寫「有檢查」,審查席看不到這條告警存在過,`out["waived"]` 的筆數也沒帶出來。
- 這跟新增告警閘的語意一致,所以只列為小問題。沒帶筆數,審查席無從知道有被放行的告警。

## pitfalls manifest 判定

- 第 1 條(`scripts/lumos:78947`,資源,`open(` 有沒有 with 或確定 close):誤報。
- 命中的是 `_lens_evidence_load` 裡的 `fd = os.open(...)`,下一行是 `with os.fdopen(fd, "rb") as fh:`。`fdopen` 成功後由 with 關閉,`except OSError` 也涵蓋開檔失敗。
- `os.fdopen` 本身在 `os.open` 之後丟例外的機率極低,且不是這次要擋的類別。

## 圖譜固定席

- 派工詞說這次沒附固定席節點(鏡頭計算超時),所以我只能就 diff 裡實際動到的筆記判斷,不是逐條答固定席。
- `Systems/派工鏡頭`、`Systems/codex-harness`、新的 `Systems/證據包` 三篇:新增段落跟程式行為一致。我逐項對過,包括證據包段排最前、`evidence_fail` 不併進 `_LENS_FAIL_CODES`、失敗分支照附、舊版 lumos 的退路、讀檔防護。這份 diff 沒有破壞它們宣稱的行為或合約。
- `_lens_emit_with_extra` 的其他呼叫者:`prefix` 預設 `None`。`_lens_emit_human` 在沒有前置段時輸出與舊碼逐字相同,沒有被弄壞。
- `_situation_rule_force_exit` 新增的 `on_force` 回呼:`getattr(st, "on_force", None)` 預設空,其他使用者行為不變。
- `_lint_new_tools` 的 `_LINT_WT_REG["work"]` 設定與清除:目前只有證據包借登記表時會碰到,不影響 lint-new 工作樹模式或 choice-kill。
- 開關關閉的行為:`gate=off` 時 `_dispatch_lens_evidence` 回 `("", None)`,走原本的早退路徑,輸出與沒帶 `--evidence` 一致。

臨時目錄已用字面指令刪除。

最高嚴重度:minor
