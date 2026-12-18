severity: major

我走過了 `_delguard_confidence` 的新舊判定、最壞效能和兩篇筆記,只有一處測試守不住的缺口,見 F1。

## F1 共用時限被改壞,新測試照綠
severity: major
blocking: yes
引句:「left = None if timeout is None else timeout - (time.monotonic() - t0)」
file:line:`scripts/lumos` 的 `_any_alive`,patch 第 169 行。對應測試在 `scripts/test_lumos.py` 的 `t_delguard_confidence_fits_deadline_on_big_files` 的 ⑤(`timeout=0.0001` 那條)。
依據: repro: 在複製的臨時目錄把該行改成 `left = timeout`(每次問都重給完整時限),再跑 `python3.14 scripts/test_lumos.py -k t_delguard_confidence_fits`

```
  ✓ ①12 萬行的檔、30 個符號,在 15 秒時限內判完
  ...
  ✓ ⑤時限用完要丟逾時(呼叫端才會記成超時降級)
  ...
10 passed, 0 failed
```

失敗場景:
- 輸入是時限 15 秒、40 個名稱全部還活著、每次 git 問要 14.9 秒。
- 正確寫法在第二次問時 `left` 已經小於等於 0,會丟 `TimeoutExpired`。
- 改壞後每次都拿滿 15 秒,最壞約 40×15 秒才回到呼叫端。呼叫端 `cmd_delguard_check` 的 `_over()` 檢查要等整段跑完才看得到,提交會卡住好幾分鐘。這正是本次修補要保證的「共用同一個時限」。
- 測試 ⑤ 用 0.0001 秒,第一個 git 子程序就被 `subprocess.run(timeout=)` 殺掉,看不出「扣掉已用時間」這段算式。其他 ①~⑩ 的時限都夠大,也沒有一條在多次問答之間耗盡時限。
- 建議補一條:用假的 `subprocess.run` 或 `time.monotonic`,讓第一次問耗掉大部分時限,斷言第二次傳進去的 `timeout` 小於原值,或直接丟 `TimeoutExpired`。

## 查了但沒問題的項目
- **新舊判定等價**:`tok_re` 在 `scripts/lumos:79250` 只產生 `[A-Za-z_][A-Za-z0-9_]{2,}` 的 ASCII 識別字,所以 git 的 `-w` 詞界和舊的 python `\b`+`re.ASCII` 在這個範圍等價。
  - 開頭是 `-` 的名稱不會出現。
  - 空白和非 ASCII 名稱也不會出現。
  - 每個名稱都用 `-e <名稱>` 的形式傳入,不會被當成旗標。
  - 新寫法不再用 `path:lineno:content` 做 `split(":")`,檔名含冒號時比舊寫法更穩。
- **rc 對應**:`-q` 時 rc0=還活著、rc1=沒人用,rc 大於 1 丟 `RuntimeError`。`TimeoutExpired` 和 `RuntimeError` 都落進呼叫端 `scripts/lumos:79492` 附近既有的 except 降級放行。逾時時 `subprocess.run` 會自己殺掉並收掉子程序,沒有洩漏。
- **只有一個名稱**:`len(tokens) > 1` 為假時直接逐個問,結果正確。
- **最壞效能實測**:造 160 萬行、40 個名稱全部只出現在最後一支大檔的最末行。整批問一次 1.36 秒,逐個問 40 次共 3.2 秒,離 15 秒還遠。
- **其他改壞確實會紅**:拿掉 `-w`(④)、改成讀工作目錄(⑨)、拿掉排除路徑(③)這三種改壞,對應測試會紅。
- **「先整批問一次」拿掉**:結果不變,只會變慢。`scripts/test_lumos.py:37522` 附近有 40 個不存在名稱的 1 秒基準測試,測試的 docstring 也這樣說明。
- **筆記一致性**:`Issues/提交時查刪掉的東西會超時放行` 和 `Systems/delguard` 對新行為的描述(整批先問、再逐個問、共用時限、不選的方案、代價上限 40)都和程式一致。
  - 小瑕疵(minor,不另列):Issue 正文最後的「什麼條件算修好」還是舊說法。
  - 小瑕疵(minor,不另列):`delguard.md` 的 TEST 行寫「85 條」是舊數字。
  - 兩者都不會讓人做錯操作。

臨時目錄已清除。

總結:最高等級是 major
