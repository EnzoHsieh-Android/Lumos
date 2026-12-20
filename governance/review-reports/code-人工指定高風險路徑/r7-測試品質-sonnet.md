severity: minor

## t1 星號結尾的多比規則沒有被釘住「只限斜線加星號」,把條件放寬成「任何星號結尾」測試仍全綠
severity: minor
blocking: 否 這是少一個反向案例。目前的程式是對的,放寬之後的偏差只會多升,不會少升。
引句:「翻紅釘:只有結尾 /** 才比路徑本身 → 子模組那組回 standard。」
- 這是修補造成的:`_risk_path_expand` 新增的 `/*` 分支,對應的新測試是 `t_risk_paths_star_tail_matches_self`。
- 我在臨時複製的程式裡把 `p.endswith("/*")` 改成 `p.endswith("*")`。`src/Pay*` 這類樣式因此會多比出 `src/Pa` 這條不該有的樣式。
- 跑 `python3.14 scripts/test_lumos.py -k t_risk_paths_star_tail_matches_self`,結果 `3 passed, 0 failed`,沒有翻紅。
- 原因:反例只用 `src/Payments/*.cs`。它的結尾是 `s`,不管條件寫成 `/*` 還是 `*`,都碰不到那個分支。
- 補一組結尾是星號但前面不是斜線的樣式,例如 `src/Pay*`。斷言它展開後不含 `src/Pa`,或不比到名叫 `src/Pa` 的路徑,就能守住。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81526`,函式 `_risk_path_expand`。測試在 `r7-pack-tests.patch` 第 2456 行起。

## 已查過、無發現
本席沒有收到固定席節點(派工訊息寫鏡頭計算超時),所以沒有逐條回答的項目。證據包也沒附上。

在臨時複製(checkout 到 7e41f8b61 的 `--shared` clone)上,一次只改壞一處、每次先清 `scripts/__pycache__`,共改壞 9 處(含上面那一條)。除 t1 外都翻紅。

| 改壞的位置 | 跑的測試 | 結果 |
|---|---|---|
| `_risk_paths_listed`:不認得的格式從「回 decl-git-failed」改成 `continue` | `t_risk_paths_listed_keeps_submodule_decl` | 紅(S77 的 weird 格式那條) |
| `_risk_paths_listed`:`missing` 不再 `continue` | 同上 | 紅(S77 的 missing 那條) |
| `_risk_paths_unreadable_up`:`(not lost or _bad_src)` 改成 `(not lost)` | `t_risk_paths_extra_unreadable_with_category_fail` | 紅(算不出分岔點那一組回 standard) |
| `_risk_paths_extra_refs`:超過上限的優先權拿掉,改回第一個錯誤 | `t_risk_paths_extra_category_fail_keeps_others` | 紅(S72) |
| `_risk_paths_touches_other`:`names is None or` 改成 `names is not None and` | `t_risk_paths_names_unknown_goes_high` | 紅(S20) |
| `_risk_paths_partial`:超過上限時的「當成改到」拿掉 | `t_risk_paths_over_cap_fails_closed` | 紅(S73 兩組回 standard) |
| 起點是空樹或沒有共同祖先時,`list_changed` 恆為 False | `t_risk_paths_list_change` | 紅(S63) |
| `_pitfall_tier` 第二個呼叫點(行 82668)拿掉 `risk=` | `t_risk_paths_every_tier_call_passes_risk` | 紅(S78 指出該行) |

- 作者說這一輪改壞 7 處都翻紅,我的實驗沒有推翻:我挑的「該升 high 而沒升」方向 8 處全紅。唯一沒紅的是上面的 t1,而 t1 是會多升的方向。
- `_risk_paths_listed` 逐種形狀判斷(`missing` 不列、`submodule` 照留、其他回讀不出):形狀跟程式一致。S77 的前置條件是真的造出子模組位置的宣告檔,並確認 `_risk_paths_at` 回 unreadable,再走到「讀不懂的是遠端分支頂端」的理由句,沒有空過。
- `/*` 多比路徑本身:`S76` 用真的子模組換指標驗到 `src/Payments` 命中。展開後多出的是 `p[:-2]`,不會讓太寬檢查漏掉,因為太寬檢查在展開前就用 `_glob_too_wide` 判過。
- 測試輔助:`_rkp_index_put` 回傳布林,所有呼叫處都有 `check("… 前置 …")` 接住。`_rkp_blob` 的失敗會讓後面的比對不成立而紅,不會靜默通過。子程序的錯誤輸出有收進 `_err`。
- 穩定性:`t_risk_paths_listed_keeps_submodule_decl` 單支約 9 秒,不依賴機器速度。Unicode 正規化案例(S21)用 `core.precomposeunicode=false` 並從標準輸入餵路徑,macOS 與 Linux 一致。我沒有發現依賴本機 git 設定或大小寫的地方。
- 我只改壞了修補段與其鄰近的判斷,沒有逐一核對 50 支測試對照預期值表的每一列,也沒有改壞 S1–S50 裡更早的判斷。這些範圍之外的部分,本席沒有新的發現。
