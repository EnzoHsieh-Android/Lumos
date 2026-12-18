severity: minor

沒有附加段。

## F1
severity: minor
blocking: 否:`_e2e_shown` 與既有的 `_secinv_names` 做同一件事,但沒有複用也沒說明為什麼不複用,屬同類寫法不一致、沒有造成錯誤行為。

- 位置:`scripts/lumos` 的 `_e2e_shown`(約 59669 行)。
- 它做的事:最多列 N 個,用「、」連起來,超過就註明總數。
- 既有的對照:`_secinv_names(keys, limit, width)`(`scripts/lumos:8416`)做的是同一件事。它的說明寫著「Android 端到端驗收的舊項目清單也用這一支」,也就是同一個 E2E 區段已經在用。證據是 `scripts/lumos:60059` 的 `_secinv_names(legacy, E2E_ACCEPT_SHOW, E2E_PATH_LIST_MAX)`。
- 差異:`_secinv_names` 用 `等 N 個` 的格式,另外還會把每一項截到 `width` 字。`_e2e_shown` 用 `(共 N 支)`,不截字。
- `_e2e_shown` 不截字有個前提:建置檔路徑要先由 `_e2e_gate_out` 清過,這是計劃筆記的說法,我沒有逐一追到呼叫處。
- 全檔另外還有三種手寫的同類寫法,都是「列前幾個、後面註明總數」:`scripts/lumos:67356`、`:64475`、`:106041`。所以「專案只有一種做法」不成立,這裡只是再多一種,新增的格式字樣也沒有跟它們統一。
- 結論:這不算跨層直呼,也沒有造成錯誤行為,所以只列 minor。函式說明該補一句「為何不用 `_secinv_names`」,例如格式要維持 `(共 N 支)`。
- 反向的好處:三段原本抄三遍的重複,確實收成了一處。
- 引句:「more = f"(共 {len(items)} {unit})" if len(items) > E2E_UNCOVERED_SHOW else ""」

## F2
severity: minor
blocking: 否:測試暫時換掉模組函式的手寫法,跟測試總檔通篇慣用的 `patch.object` 不一致。

- 位置:`scripts/test_lumos.py` 的 `t_e2e_gate_say_build_files`,用替身接住 `_e2e_gate_block` 的那一段。
- 寫法:手寫 `m._e2e_gate_block = lambda ...`,再用 `try/finally` 還原。
- 既有的對照:`t_` 測試裡 `with patch.object(m, "_lens_git", no_mb):` 這類寫法有 322 處。`scripts/test_lumos.py:11560` 的註解寫著「patch.object 是本檔通篇的猴子補丁寫法(r1 架構席 minor)」。
- 手寫賦值也有先例:`scripts/test_lumos.py:10280` 的 `m._vault_write_lock = ...` 加 `finally: ... = orig`,另約 436 行是這種賦值,所以不算異類,只是比較不一致。
- 行為上兩種寫法等價,都會還原。
- 引句:「m._e2e_gate_block = lambda reason, **kw: got.update(reason=reason, **kw)」

## F3
severity: minor
blocking: 否:同一句補法在原因句和「接下來」各寫一份的問題,這次只收掉一半,另一半仍是兩份文字各自維護。

- 已收成常數的是出口句 `_E2E_UNLISTABLE_FIX`。原因句 `_e2e_gate_uncovered_block` 與 `_cl_say_e2e_uncovered` 都引用它,沒有舊版出口句的殘留。
- 仍然兩份的:
  - 「把檔加進 e2e.app_dirs(之後每次改都要整套驗)」與「把這支檔逐一寫進 e2e.non_app_dirs(寫資料夾不算)」,在 `_e2e_gate_uncovered_block` 的原因句與 `_cl_say_e2e_uncovered` 各寫一份,措辭略不同。
  - 模組那一段的 app_dirs、non_app_dirs 補法與 `buildSrc` 那句,也是兩處各寫一份。
- 這是上一輪就存在的結構,不是這次修補新增的。這次修補只處理了出口句,沒有一併收攏。
- 沒有發現修補留下沒人用的舊程式:舊出口句「搬到淺一點的位置」已無殘留,`_E2E_UNLISTABLE_FIX` 的 3 處引用都有用到。
- 引句:「print(f"    原因裡點名「兩張清單都寫不進去」的那幾支:{_E2E_UNLISTABLE_FIX}", file=sys.stderr)」

總結:最嚴重等級 minor,blocking 共 0 條。
