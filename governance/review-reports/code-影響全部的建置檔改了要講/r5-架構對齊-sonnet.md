severity: clean

沒有附加段。

我只讀了修補差異與相關的既有程式,沒有跑測試,也沒建臨時目錄,所以沒有刪檔要做。逐項核對如下。

**(1) 測試寫法與既有寫法一致**
- `patch.object(m, "_e2e_gate_block", lambda …)` 這種寫法在測試總檔很常見。`m` 是 `_load_lumos()` 載進來的模組,既有寫法有 `mock.patch.object(m, "_deinit_unbar_gate", lambda *a, **k: None)`(約 15803 行附近),整份有 26 處同形。
- 函式內部 `from unittest.mock import patch` 這種局部匯入,測試總檔已有 86 處,新加的沒有引入新做法。
- 舊版手動換回 `m._e2e_gate_block = lambda` 再 `finally` 換回的寫法已被取代,沒有殘留。
- `heads` 是閉包外的清單,在 `run` 裡 append。既有測試有同形的 `seen = []`、`calls = []`(約 16308、25835 行)。取提交用的 `_e2e_tgit(root, "rev-parse", "HEAD")` 是這區段既有的 helper。
- 長路徑案例照這區段「十支很長路徑」的造法,走真實判定(`run`)而不是替身,跟同函式其他 `run({...})` 案例一致,不是新機制。

**(2) 「不用 `_secinv_names`」的理由屬實**
`_secinv_names` 在 `scripts/lumos:8416`,每項預設截成 40 字(`width=40`),超過上限時印「等 N 個」。`_e2e_shown` 說明裡的三個說法都對:那支印「等 N 個」、會把每一項截短、「(共 N 個)」是舊字樣。基準提交 88c35770 的 `scripts/lumos:59602` 已經有 `(共 {len(mods)} 個)`,所以舊字樣的說法也屬實。

**(3) 組句、註解、殘留**
- 出口常數 `_E2E_UNLISTABLE_FIX` 移到名單前面後,該句仍是 `f"…兩張清單都寫不進去,{_E2E_UNLISTABLE_FIX}:{_e2e_shown(bad, '支')}"`,跟鄰居一樣用 f-string 接常數。
- 新加的註解結尾帶「(代碼審 r4)」,跟 `scripts/lumos` 裡大量既有註解(例如 193 行)的標注方式相同。
- 修補沒有留下沒人用的程式,也沒有重複片段。`_E2E_UNLISTABLE_FIX` 仍有三處引用:定義、原因句、`scripts/lumos:105798` 的「接下來」。

引句:「with patch.object(m, "_e2e_gate_block", lambda reason, **kw: got.update(reason=reason, **kw)):」
引句:「heads.append(_e2e_tgit(root, "rev-parse", "HEAD").strip())」
引句:「不用 _secinv_names:那支印「等 N 個」而且會把每一項截短」
引句:「出口寫在名單前面:名單很長時整句會被輸出上限截掉尾巴」

file: `scripts/lumos:8416` 是 `_secinv_names`,預設 `width=40`、`limit=10`,超過印 `等 N 個`。
file: `scripts/test_lumos.py:20802` 是 `_e2e_tgit`,既有 helper。

最嚴重等級:clean,blocking 共 0 條。
