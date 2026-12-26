severity: minor

審查結果:資源這一面(子程序、時間預算、記憶體)沒有找到 major 或 blocker。我只找到一條 minor,是順帶碰到的嚴格模式誤擋,不屬於資源類。

## 發現

**1. 帶 BOM 的 `.lumos/config.json` 在嚴格模式下會讓每個合併請求都紅**

severity: minor
blocking: 否

引句:「(w for w in _lint_new_config(repo_root)["warnings"] if "讀不了" in w), None)」

file: `scripts/lumos:60006`

- **原因**:`_lint_new_config` 從磁碟讀設定用 `encoding="utf-8"`。同一支函式的快照分支卻用 `utf-8-sig`,可以容忍 BOM(檔案開頭的位元組順序記號)。
- **改動前後**:以前這種檔只印「讀不了,用預設值」的提醒,照樣放行。現在 `_lint_decl_broken` 把這句提醒當成「宣告檔壞了」。
- **失敗場景**:消費專案在 Windows 上把 `.lumos/config.json` 存成帶 BOM 的 UTF-8,線上帶 `--strict` 時連只改文件的合併請求也會紅。
- **為什麼只算 minor**:訊息有點名是哪個檔,使用者照著改得掉。
- **修法**:磁碟那一支也改用 `utf-8-sig`。

依據: repro: 在臨時目錄寫一份帶 BOM 的合法 `config.json`,再直接呼叫 `_lint_decl_broken(r)` 與 `_codeloop_lint_new_step(r,'a..b','standard',True)`
```
.lumos/config.json 讀不了(JSONDecodeError),新增告警閘用預設值
{'blocked': True, 'reason': '判不清:.lumos/config.json 讀不了(JSONDecodeError),新增告警閘用預設值', 'tier': 'standard', 'reason_kind': 'not_judged'}
```

## 三個資源問題

1. **子程序有沒有收掉:沒有發現孤兒程序。**
   - 新增的 git 呼叫都走 `_lens_git`,有逾時上限,逾時時 `subprocess.run` 會殺掉子程序。
   - `_lint_new_cli_missing` 只叫殼層內建的 `command -v`,上限 10 秒,不會衍生子程序。
   - ⚠ `git log --remerge-diff` 逾時被強制殺掉時,git 可能來不及清它的暫存物件夾。這只在嚴格模式、超過 20 秒時才會走到,我沒有重現,不列發現。

2. **時間預算會不會誤擋:現有數據看不出會。**
   - 倉庫裡的重放紀錄共 31 筆,查留痕那一步最久 15.1 秒。這是整支指令的時間,表態核對的 20 秒上限只算其中一段。
   - 筆記形狀最久 24.0 秒,漂移最久 21.6 秒,遠低於 `gates` 工作的 20 分鐘上限。
   - 嚴格模式下超時改成擋下,是計劃條款 S5 明定的行為。
   - 上面是本機量的,我沒有量線上機器的速度。

3. **記憶體與平方級工作:沒有問題。**
   - `_codeloop_case_cands` 是每筆事件跑一次 `merge-base`,沒有按提交去重。
   - 我掃本倉庫的帳,最近 2000 個第一母鏈提交裡,任一個 20 提交視窗最多 15 筆事件。單次 `merge-base` 約 30 毫秒,合計不到 0.5 秒。
   - 紅燈分類會把約 20 MB 的治理帳再讀一次。這只發生在已經要擋下時,一次性,不列發現。

## 清單與證據包逐條判定

- **誤報: E7a5880c5d95d 理由:** `replay.py` 寫輸出用 `with Path(OUT).open(...)`,離開區塊一定關檔。
- **誤報: Efd5da2dd1c6e 理由:** 這次改到的是一次跑完就結束的指令列程式,沒有事件迴圈。表態記錄的 `na` 我同意。
- **併發類題目(鎖、交易):** 依派工詞判範圍外。

## 固定席筆記

| 節點 | 判定與理由 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 不破壞。推主線那趟照舊查,合併請求那趟是新增的一次。 |
| `Systems/bound-tests-gate` | 不破壞。合約測試紅仍回 1。嚴格模式在版本或範圍讀不懂時,會在跑合約測試之前就擋下,結果同樣是擋。流程檔照舊用環境變數略過重跑。 |
| `Systems/pitfalls-code-loop` | 不影響分級邏輯。分級工具失敗時,嚴格模式改成擋下且不記放行帳,本機行為不變。 |
| `Systems/測試假綠形態` | 這一席沒有做改壞翻紅實驗,無法獨立確認新測試的殺傷力。派工詞說每條新判斷都改壞過,我沒有覆驗。 |
| `Systems/design-loop` | 不影響,這次沒改處置閘。 |
| `Systems/lumos-cli-read` | 不影響,這次沒改 search。 |
| `Systems/lumos-cli-lifecycle` | 不影響,這次沒改 re-inject 的覆蓋範圍。健檢只多一段提醒。 |
| `Systems/guard-kill` | 不影響,這次沒改 guard kill 的離開碼與 JSON 輸出。 |
| 超出上限只列名的節點 | 沒有逐篇讀。 |

固定席段沒有附「這次新增的殘留」,不需要逐筆回答。

## 沒做的事

- 沒有跑任何測試。
- 沒有逐行讀測試與筆記的差異,讀的是程式、流程檔、重放腳本那一包,加上計劃裡的相關段落。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-review-record-gate/資源-sonnet` 已刪掉,repo 裡沒有改任何檔。

總結:max severity = minor。

實際型號:Sonnet 5.6(`claude-sonnet-5-6`)
