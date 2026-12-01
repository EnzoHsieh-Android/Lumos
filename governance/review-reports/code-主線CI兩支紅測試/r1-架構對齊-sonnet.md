severity: major

三個目標範圍:只有第一個(`dict(diff=…)` 改法)是 major。這個改法不是專案處理同一個守衛誤認的既有做法。第二個(PITFALL 行格式)和第三個(測試替身補參數)我查過,沒問題。

## A1 用語法改寫迴避守衛,不是專案處理同一守衛誤認的既有做法
severity: major
blocking: 是
引句:「**(dict(diff=diff) if choice and diff is not None else {})})」
佐證:
- 既有做法是改欄位名,讓字面不再是帶引號的 `"diff"`,守衛維持原樣。
  - ``file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:90` ``:參數字典的鍵改叫 `diff_range`。
  - ``file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:33` ``:截圖差異圖欄位改叫 `diff_image`。
- 這個 patch 欄位名照舊叫 `diff`,只把 `{"diff": diff}` 換成 `dict(diff=diff)`,讓守衛的字面比對看不到。這是繞開守衛字面的第二種做法。
- ``file: `scripts/lumos:44625` ``:鄰近的 `_gate_event_or_warn(... extra={...})` 呼叫全用 `{...}` 字典字面造欄位。
  - `extra=` 的呼叫有二十幾處都是這樣寫,例如 15297、15413、17429、44622、44623。
  - 我沒找到 `scripts/lumos` 裡有其他地方用 `dict(key=…)` 造事件欄位。
  - 同一個 `extra` 字典裡其他鍵是 `{"origin": …}`、`{"scope": …}`,只有 `diff` 這一支換成 `dict(...)` 寫法,同一個運算式裡出現兩種造法。
- 改欄位名這條路本身要看讀端:我沒在 `scripts/lumos` 找到 `.get("diff")` 或 `["diff"]` 這類讀取這個事件欄位的地方,但這不等於沒有讀端(例如治理帳讀取或其他腳本)。作者要證明改名會破壞某個讀端,才有理由走 `dict(...)`;patch 和 PITFALL 都沒寫這個理由。
- 建議:先查讀端,不破壞就照既有做法改欄位名;有讀端不能改,就在筆記裡寫清楚為什麼只能用 `dict(...)`,並讓守衛的判準(`scripts/test_lumos.py` 的 `t_lumos_content_diffs_all_disable_external_drivers`)明白認這個寫法。

## A2 PITFALL 行格式與該筆記既有行一致(沒有發現)
severity: clean
blocking: 否
引句:「PITFALL:事件或參數字典裡寫帶引號的 "diff" 鍵,會被「取差異內容要帶防護旗標」的守衛誤認成 git diff 呼叫點而翻紅」
佐證:
- ``file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:140` ``(新增兩行是 140、141):縮排兩格、`PITFALL:` 前綴,[出處][根因][修法][test] 俱全,與同檔既有 PITFALL 行(如第 129、130 行)形狀相同。
- 與同族的 `棧別提問表態閘.md:90` 比,只有 [test] 和 [修法] 的先後不同,這不是格式問題。
- 兩行都落在第 129–131 行之後的同一個區段,位置合理。

## A3 測試替身補參數沿用既有寫法(沒有發現)
severity: clean
blocking: 否
引句:「m._choice_range = lambda rr, diff, branch, rerun=None: ("b" * 40」
佐證:
- ``file: `scripts/test_lumos.py:153439` ``:這支測試其他替身(`_choice_kill_scan = lambda rr, rng, at, only, skip=None`)已經用「新增參數帶預設值」的寫法,補 `rerun=None` 與它一致。
- 沒有引入新的替身機制。

**我沒做的:**
- 沒跑任何測試,也沒驗證 `dict(...)` 真的讓守衛翻綠。
- 只用 grep 查過讀端,沒追到治理帳等 `scripts/lumos` 以外的讀取點。
