severity: major

## F1 loop next 的 cap_retro 欄多了第二個產生處,繞過指定的唯一決定函式

severity: major
blocking: 是
引句:「"cap_retro": [f"先記人裁:{_fix_recheck_decision_cmd(loop_id)}"]})」
file: `scripts/lumos:31241`
依據:既有 `_cap_retro_next_lines` 寫明是到上限時「人裁」該印什麼的唯一決定處,loop next --json 的 cap_retro 也用它(`scripts/lumos:30429`)。`_cap_hint_lines` 的註解重申只有一處決定,並記著以前自己組一份曾被代碼審點名(`scripts/lumos:24118`)。同一個函式裡的另一條 cap-reached 路徑照舊呼叫它(`scripts/lumos:31251`)。

- **目前的差別:** 新路徑自己組了一行,沒有其他路徑固定接在前面的「先上網查這條路的方向」那句。這句只出現在另一個欄位 `fix_recheck.lines`。
- **為什麼可能是刻意的:** 既有函式只要帳上有任何一筆人裁就不再叫人記。這裡需要的是「舊人裁沒涵蓋最後一輪,要再記一次」。
- **建議:** 在 `_cap_retro_next_lines` 加一個參數處理這個情況,讓 cap_retro 仍只有一個產生處。
- **範圍:** 擋下訊息裡直接印 `cap-decision` 指令是既有寫法(例如 `cap-accept-risk` 那幾行),不算在這條。

## F2 測試另寫了一支直接寫人裁帳的輔助函式,鄰居已有同功能的

severity: minor
blocking: 否
引句:「def _frc_gov_decision(c, decision, rounds, loop="code-x"):」
file: `scripts/test_lumos.py:118245`
依據:`_cr_decide_at` 已經是直接往治理帳寫一筆 `loop-retro` / `cap-decision` 列的輔助函式,新函式只差輪次清單可以傳入、理由字串不同。給 `_cr_decide_at` 加一個 `rounds` 參數就夠用。這只在測試裡,不影響產品結構。

## 三問

**1. 分層與依賴方向:對齊。**
- 新的決定函式放在跑滿上限提示那一段,往下只呼叫既有的 `_cap_hint_scope`、`_disposal_round_groups`、`_cap_hint_round`、`_loop_ts_key`。
- 呼叫它的是 `canary record` 的擋點、loop next、處置閘和 code-loop pass,都是單檔內的既有入口。
- 「最新一筆人裁」抽成 `_cap_latest_decision_for`,由原本的接受風險判斷和新功能共用(`scripts/lumos:29807`)。
- loop next 和處置閘借用 `_codeloop_freeze_args` 組指令參數,是重用既有函式,沒有另寫一套引號處理。

**2. 命名與錯誤處理:對齊。**
- `_fix_recheck_*` 和 `_codeloop_pass_fix_recheck` 的命名跟鄰居一致。
- 擋下走 `_codeloop_refusal`。原因碼 `fix-recheck-*`、`cap-needs-decision` 是既有的短橫線寫法。
- record 擋點回的「原因碼加訊息行」形狀,跟 `cap-accept-risk`、`cap-retro-missing` 相同。
- 提示類輸出吞例外、判定類判不了就擋,跟 `_cap_hint_print` 和判定檔檢查的做法一致。
- 生效日的 `_fix_recheck_since_key` 是照抄 `_finding_seat_since_key` 的又一份。`_review_basis_since_key` 已寫明沒有共用版(`scripts/lumos:24753`),所以跟現況一致。

**3. 第二種做法:不對齊,見 F1、F2。**
- 測試的 `_frc_on` 裝飾器和 `_psrc_since` 那一族寫法相同。
- 複看輪縮名冊沿用 `_TIER_ROSTER` 的 `required-gated`、`occupies_w` 欄位,沒有另立一張編制表。

不對齊共 2 條,其中 major 1 條。

本次只讀靜態對照,沒有跑測試,也沒有建實驗目錄,所以沒有東西要清。
