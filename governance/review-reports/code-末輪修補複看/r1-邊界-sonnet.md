severity: minor

## F1 最後一輪缺嚴重度欄時被當成乾淨,記通過放行
severity: minor
blocking: 否
引句:「if not fixed or _SEV_ORDER.get(last[」
佐證 file: `scripts/lumos:24203`
依據: repro: 臨時 repo 造一輪 major、折入 1 條,生效日設 2026-12-01,把那一列的嚴重度欄拿掉並寫回帳,再問決定函式、凍結後跑 `lumos code-loop pass --loop code-x`
```
('not-needed', None, 'r1', 1)
 pass rc 0
```

- **情境:** 最後一輪有修東西,但整輪沒有任何一列帶嚴重度,結論是「不用複看」,記通過放行。
- **不一致處:** 同一支函式對「沒記處置」採保守判法,註解寫「看不出修了沒,不能當成沒修」。缺嚴重度卻當成乾淨。值不在合法清單時(例如手改成大寫的 `Major`)也會被濾掉,走同一條路。
- **觸發範圍:** 只有手改帳或合併弄壞帳才會出現。用指令記一筆不附報告的帳,實跑會被擋;附了報告而不帶嚴重度,程式裡另有一道擋。所以列 minor。

## F2 loop next 的「交給人」分支寫跑滿記號,拿掉後測試照綠
severity: minor
blocking: 否
引句:「_loop_gov_mark(env, loop_id, "cap-reached", f"cap={cap} tier={eff_tier}")」
佐證 file: `scripts/lumos:31239`
依據: repro: 把 scripts 複製到席位臨時目錄,刪掉 needs-decision 分支裡那行寫記號,跑 `python3.14 -B scripts/test_lumos.py -k t_fix_recheck`
```
===== nodecision_next_mark rc 0
130 passed, 0 failed, 1 skipped(來源 repo 專用)
```

- **情境:** S6 只斷言沒有收斂記號,沒斷言有跑滿記號。
- **影響:** 這個記號屬於迴圈結案事件。改壞後,交給人的迴圈在統計裡會像沒結案。計劃條款沒有要求這個記號,所以列 minor。
- **對照:** 另外兩個變異有被抓到。處置閘收斂記號漏掉「交給人」時 S14 會紅;閘那行漏掉「交給人」時 S9 會紅。

## F3 設計審手冊講代碼審到上限的三處,沒補複看例外
severity: minor
blocking: 否
引句:「手冊與程式裡要改的舊說法,每處補上」
佐證 file: `skills/lumos-design-loop/SKILL.md:69`
依據: file: `skills/lumos-design-loop/reference.md:332`

- **情境:** `skills/lumos-design-loop/SKILL.md:69`、`skills/lumos-design-loop/reference.md:332` 與 `:543` 都寫「到頂沒過就停、交給人裁」,並明說適用於每筆帶輪次的一般代碼審。
- **後果:** 照這幾處做的人,在第 3 輪待複看時會先去記人裁,還得寫跑滿回顧,而工具其實允許直接開第 4 輪。這只是多走一趟,不會放過該擋的東西。
- **為何漏掉:** 計劃列的要改處沒有這三處,S13 的測試也沒掃它們。

## 邊界實跑結果(符合計劃,不算發現)

| 情境 | 結果 |
|---|---|
| 帳上只有一列 major | 要複看 |
| 折入清單空(折 0) | 不用 |
| 同一輪 blocker 席加 minor 載體 | 取最高值,要複看 |
| 輪次編號很大 | 正常判 |
| 輪次編號是整數 | 判不了(欄位壞) |
| 輪次編號用保留字首 `__` | 判不了(順序) |
| 剛好生效那一秒,或換時區寫的同一秒 | 要複看 |
| 早一秒 | 不適用 |
| 超過上限而治理帳不存在 | 交給人 |
| 超過上限而治理帳是目錄 | 判不了;記通過與記第 5 輪都是離開碼 2,訊息講得出怎麼修 |

**一個觀察,不列發現:** 「交給人」擋住第 5 輪之後,若先往較舊的第 3 輪補一席(照收),帳的順序就亂了,結論變成判不了,接著第 5 輪也收得進去。處置閘對亂序帳會一直判不過,所以走不到記通過,這也符合計劃表「判不了時記帳照現況」。要留意的是,這時記通過的提示叫人「照時間把列排回來」,但照時間排出來的順序跟現在一樣,照做解不開。

**其他:**
- 原 repo 跑 `-k t_fix_recheck` 是 150 過、0 紅。
- 尾端這次沒附固定席筆記(鏡頭計算超時),依指示沒有自己補算,也就沒有逐條判定。
- 我沒改 repo,跑測試前後 `git status` 相同。臨時目錄 `/tmp/lumos-seat-work/code-末輪修補複看/邊界-sonnet` 已刪。

最高等級:minor。
