severity: major

**整體結論**
- **守衛不是整套都看得到。** 現有測試裡還有 8 處牆鐘門檻沒改、也沒被擋，守衛卻回報全部合格。
- **有一條合約斷言被改弱了。** 改壞產品後新測試全綠，改前的舊測試會紅。
- **其他抽查的機制沒問題。** 例如部署收工鉤子收到訊號就結束那條，改壞會紅。

## F1 守衛按分檔收集時間模組的別名，跨分檔借用的別名全部漏掉（現有 8 處漏網）

severity: major
blocking: yes
file: `scripts/lumos_tests/test_wall_clock.py:33`
引句:「self.alias |= {a.asname for a in n.names if a.name == "time" and a.asname}」
依據: repro: `python3.14 -B` 載入守衛函式（`t_wall_clock_guard` 之前那段），餵兩段合成原文：第一段 `import time as _ckm_time`，第二段寫 `check('x', _ckm_time.monotonic() - t0 < 1.0)`
```
別名在別的分檔匯入: []
```

- **原因：** `_wall_scan` 照版權行把整套原文切成一段一段。每一段只認自己 `import time as X` 的名字。但各分檔是在同一個命名空間執行的，`_ckm_time`（在 `test_105` 匯入）和 `_time_slow` 被別的分檔直接拿來用。
- **實測漏網：** 我把所有分檔的別名合起來重掃，多抓到 8 處：
  - `t_choice_kill_merge_signal_race`（`secs < 30`）
  - `t_choice_kill_merge_events_order`（`< 1.0`，`test_106_choice_kill.py:771`）
  - `t_choice_cov_interrupt`（`secs < 30`，`test_108_choice_cov.py:1318`）
  - `t_choice_compile_restore`（`secs < 30`）
  - `t_choice_infect_halt`（`secs < 30`）
  - `t_cs_choice_r1fix_strip_linear`（`el < 1.0`，`test_115_cs_choice.py:819`）
  - `t_cs_choice_run_env` 兩處（`took < 30`、`took < 18`，`test_117_cs_choice.py:1544`、`1552`）
- **後果：**
  - 兩處「1 秒內」的量快慢測試仍用牆鐘，機器一忙照樣誤報紅，正是這次宣稱修掉的問題。
  - 我在臨時複本跑 `t_wall_clock_guard` 是 52 過 0 紅，「整套測試沒有不合規矩的牆鐘門檻」這句不成立。
  - 盤點表查不到上面任何一支，237 處的數字也少算了。
- **修法方向：** 別名與直接匯入的名字要像 `returns` 一樣跨段共用，再把漏網的 8 處改掉或加註解。合成案例也要有「跨分檔別名」這一則。

## F2 合約比對閘「第二次推送扣掉第一次用掉的時間」那條斷言抓不到沒扣

severity: major
blocking: yes
file: `scripts/lumos_tests/test_127_contract_diff.py:1671`
引句:「rc2 == 1 and stv.get("timed_out") is True and took < 20」
依據: repro: 在臨時複本把 `scripts/lumos` 的 `_cd_compare_in` 裡 `avail = cfg["budget"] - (state["used"] if state else 0.0)` 改成只有 `state["used"] >= cfg["budget"]` 時才扣，再跑 `python3.14 scripts/test_lumos.py -k t_contract_diff_push_budget_shared`
```
---- 新測試
  ✓ S43 第二個 ref:讀到第一個用掉的秒數、剩下的不到 5 秒用完就逾時(工具睡 60 秒)→ 離開碼 1、timed_out 是 true
9 passed, 0 failed
---- 舊測試
  ✗ S43 第二個 ref:讀到第一個用掉的秒數、約 1 秒內逾時 → 離開碼 1、timed_out 是 true  rc=0 3.8s {'tips': [], 'used': 6.237037124927156, 'timed_out': False} 介面契約差異閘:乾淨——文件 1 支、比了 1 支,沒有破壞相容的改動。
8 passed, 1 failed
```

- **原因：** 總預算改成 10 秒、工具睡 60 秒。沒扣掉第一次的秒數時，第二次拿到滿額 10 秒，照樣逾時、照樣少於 20 秒，三個條件全成立。
- **為什麼重要：** 計劃 `CSharp介面契約差異閘_計劃` 的 S43 明寫「第二個應讀到第一個寫下的已用秒數」，並用 `[test:]` 綁這支測試。其他三條斷言只驗「已經整個用完」和「記過逾時」，沒驗「用掉一部分」。
- **修法方向：** 不看牆鐘，直接比它自己印的「叫工具這一段用了 X 秒」或狀態檔的 `used` 增量，要求小於等於剩餘量加寬限。`t_secret_scan_push_state_shared` 就是比印出的上限。

## F3 守衛還漏掉幾種常見寫法

severity: major
blocking: no
file: `scripts/lumos_tests/test_wall_clock.py:86`
引句:「if isinstance(e, (ast.Tuple, ast.List)):」
依據: repro: 同 F1 的載入方式，各餵一段合成原文
```
字典: []
巢狀函式 append: []
同一行兩個比較: []
```

- **漏掉的寫法：**
  - 秒數存進字典字面值或 `dict(secs=…)` 再比。
  - 巢狀函式把秒數 `append` 到外層清單，或用 `nonlocal` 回寫。執行緒型測試很自然會這樣寫。
  - 同一行兩個比較只留最後一個，`d<0.5 and d<20` 配一個寬鬆的註解就過了。
  - `not d > 5`、海象運算子也漏。
- **後果：** 照這些寫法新增牆鐘門檻，守衛照綠。說明文字列的「認不出的寫法」只有三種，不含這些。
- **修法方向：** 補認字典與外層清單，`found` 改用行號加欄位當鍵；做不到的就寫進「認不出的寫法」。

## F4 多執行緒工具改量 CPU 時間後，離門檻反而更近

severity: minor
blocking: no
file: `scripts/lumos_tests/test_125_secret_scan.py:374`
引句:「wall = _cpu_now() - t0」
依據: repro: 在臨時複本的 `t_secret_scan_multiline_window_real` 多印一行牆鐘值，再用 `-k` 跑它
```
PROBE cpu=26.1 wall=7.4
  ✓ S127 50 秒內跑完
```

- **原因：** 真的 gitleaks 會同時用多顆核心，CPU 時間是各核心相加。
- **後果：** 同樣 50 秒的門檻，餘裕從約 6.8 倍掉到 1.9 倍。機器忙、或被排到較慢的節能核心時更容易誤紅，跟這次改動的目的相反。
- **修法方向：** 這條改回牆鐘加 `wall-ok` 註解，或依量到的 CPU 值放寬門檻。

## F5 兩支輔助函式把等待拉到 20 秒，超過部分假工具睡的時間餘量

severity: minor
blocking: no
file: `scripts/lumos_tests/test_099_lwt_r1.py:13`
引句:「def _r1_tool_dead(pid, wait=20.0):」
依據: file: `scripts/lumos_tests/test_099_lwt_r1.py:404`

- **情境（未能重現，只讀碼推算）：** 訊號那幾案的假工具只睡 30 秒。如果 lint-new 不理訊號，測試會先等 `communicate` 20 秒，再等最多 20 秒，工具自己睡完就死了。「工具群組收掉」這一條會假綠。改前等 3 秒會紅。
- **影響有限：** 同一案的「暫存 SARIF 不留」多半仍會紅。
- **修法方向：** 把假工具的睡眠一起拉長，例如 90 秒。

## 固定席節點逐條

- **測試假綠形態（合約：修 bug 的翻紅釘要配前置斷言）：** 既有前置斷言沒被拿掉。F2 是翻紅能力下降，不是缺前置。
- **授權與歸屬（兩條合約）：** 不影響。沒動授權檔和白名單；新檔 `test_wall_clock.py` 有 SPDX 兩行。
- **lumos-cli-read（search 排除 superseded 的合約）：** 不影響，沒動產品程式。
- **測試執行器：** 新增的 `WHY:` 寫「拿牆鐘時間當門檻的寫法由守衛擋下」。照 F1、F3，這句現在說得過滿。
- **Issues/code-loop守衛main-direct盲區：** 不影響。表態閘那支拆成兩支後，原有斷言都在；計劃裡綁舊名的那條（缺一題就擋、不看 tier）仍在前半支。
- **test-quality-handbook、arch-alignment-lens、推送前一次列出全部擋下原因_計劃：** 不影響，只動測試的量法。
- **其餘超出上限、只列名的節點：** 受影響的是 `contract-diff` 的 S43（見 F2）。其他我沒有逐篇讀。

## 這次新增的殘留

- **沒有。** `governance/residual-index.json` 沒改；這次新增的兩支治理帳檔裡查不到任何 residual 字樣。所以沒有換編號重問或第二代理的問題。

## 其他抽查

- **會紅的：** 部署收工鉤子改成收到 SIGTERM 不結束，「目標沒讀到」那條會紅。
- **改前就抓不到（不算這次的帳）：** 繞閘問人只拿掉 `MAX_GIT_CALLS` 上限，改前改後都不會紅，因為快取讓呼叫數只有 12。
- **守衛可能誤擋：** 輪詢裡寫 `if time.monotonic() - t0 > wait: return False` 會被當成門檻。這次的 `_r1_tool_dead` 就改寫了寫法。我判為設計取捨，不列發現。
- **沒跑的：** 沒跑全套，也沒把 237 處逐一改壞。

## 暫存

- 我自己的席位目錄已用指定的字面指令刪掉。
- **有兩份現場沒刪：** 頭兩次跑測試時還沒把暫存導到席位目錄，紅測試的現場留在系統暫存區。它們不在我獲准刪除的範圍，請編排者處理：
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-j59odvce`
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-nvxjh7_o`
