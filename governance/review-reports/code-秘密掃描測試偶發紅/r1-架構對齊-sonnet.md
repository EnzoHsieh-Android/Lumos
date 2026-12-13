severity: minor

新輔助函式的位置、命名和呼叫方式都跟既有的 `_ss_*` 輔助函式一致。我沒有發現它另寫了既有函式該做的事，只有一處同族測試沒處理，另有一處重複寫法。我沒有跑測試，結論來自讀 diff 和 grep。

重用既有函式沒問題。`_ss_real_key` 放在 `_ss_rand` 後面，靠 `_ss_real_dir_hits` 做真工具掃描，檔名前綴 `_ss_` 一致，也沿用「不靜默跳過、前置斷言照實紅」的慣例。我沒查到既有的挑值或重抽輔助函式被漏用。

同族測試我 grep 了 `scripts/test_lumos.py`，`_ss_rand(` 只剩 3 處：
- 輔助函式本身。
- S127 的 3000 行大檔（40 字值，要的是乾淨，不靠命中）。
- S120 與 S128，diff 已改。

S125 和 S126 另有隨機造值，下面第一條說。

S125 的 k8s 測試同族沒處理
severity: minor
blocking: 否
引句:「套用在同族兩支:這支(24 字)與跨行一般金鑰那支(32 字);3000 行大檔那支要的是「乾淨」,不靠命中,不用改。」
issue 筆記只盤點了 `_ss_rand` 的使用處，漏看另一種隨機造值。`t_secret_scan_multiline_real_k8s_secret`（S125）用 `base64(os.urandom(27))` 造值，又依賴真 gitleaks 命中 `kubernetes-secret-yaml`（≥1 筆，且前置斷言 `len(multi) == 1`）。
- 這條路徑沒套 `_ss_real_key`，筆記也沒寫「為何隨機不影響」。這正是筆記自己保留的「原本寫的修好條件」第二點要求的交代。
- 它混有大小寫、數字和 `+/`，漏報機率應遠低於純英數 24 字，所以不構成現行缺陷。
- 建議在筆記補一句判斷理由，或實測漏報率，或讓 `_ss_real_key` 能接受不同造值函式，讓 S125 也套用。
- S126 的 `_ss_pem(20)` 走 private-key 規則，沒有熵過濾，我判為無風險。
- 審材外查證：``scripts/test_lumos.py: `192796:192804` ``（S125）、``scripts/test_lumos.py: `191185` ``（`_ss_pem`）。

`shape` lambda 與下方內容字串各寫一份
severity: minor
blocking: 否
引句:「val = _ss_real_key(24, "conf.py", lambda v: f'api_token =\n"{v}"\n')」
lambda 內的形狀跟下一行 `joined = f'api_token =\n"{val}"\n'` 是同一個樣式，在 S120 和 S128 各重複寫了一次。日後只改其中一份，挑值時的探測形狀就會偏離實際被斷言的形狀，漏報重新出現但不容易發現。
- 建議把形狀定義成一次，例如先定義 `shape = lambda v: ...`，再用 `shape(val)` 產生 `joined` 或 `after`。
- 輔助函式只驗規則名是否命中，不驗行號範圍（S128 斷言 1 到 2 行）。兩邊形狀一致時沒有差別，這是上一點的延伸。
- 這只是重複寫法，不是引入第二種做法。

最高等級:minor
