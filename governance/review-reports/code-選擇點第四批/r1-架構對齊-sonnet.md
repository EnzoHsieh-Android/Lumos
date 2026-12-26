severity: minor

**第一問:分層與依賴方向——產品碼對齊,測試有一處方向反了**
- `configs/ast-grep/kotlin-android/check.py:1466` 起只擴充既有常數 `CHOICE_CATEGORIES`、`CHOICE_TIERS`、`CHOICE_KILL_HINTS`,沒有新函式,也沒有跨層呼叫。
- `ret.yml` 按類別一檔放在 `rules-choice/`,跟 `aor.yml`、`lcr.yml`、`nul.yml` 一樣。其餘規則追加在同類別的既有檔。
- 新測試另開不帶編號的 `test_choice_batch4.py`,跟 `test_keeps_existing.py` 的做法一致。
- 不對齊:舊的 `test_107`、`test_108` 反過來呼叫新批次檔裡的 helper,見 F2。

**第二問:命名與錯誤處理——對齊**
- 規則 id、`severity: hint`、message 寫法跟 `rules-choice/api.yml` 的 C-19 一帶一致。
- utils 用小寫連字號命名,跟 `sbr.yml` 的 `value-pos`、`override-fn` 一致。
- `_cb4_*`、`t_choice_*_batch4` 跟 `test_108_choice_cov.py` 的第五批同一套命名。
- ast-grep 缺席與撤列時用 `raise _SrcOnly` 跳過,跟第三、五批一致(`test_108_choice_cov.py:468`)。

**第三問:第二種做法——規則本身大致對齊,測試有幾處另寫一套**
- C-72~C-80、C-89~C-91 外包雙重否定;C-87、C-88 照 `api.yml` 的 C-19 正面寫。
- C-81、C-83、C-86 在單層 `not` 裡用 `has` 而不外包,是這批新增的例外。`Systems/kotlin規則包` 的 WHY 已同步寫明,但判準函式沒跟上,見 F1。
- 有沿用既有的 `_cb_points`、`_cb2_row`、`_cb3_positive`、`_cb3_rule_shape`。不一致處見 F1 到 F4。

## F1 第四批形狀測試不用判準函式的結論,改用寫死的列號清單
severity: minor
blocking: 否
引句:「_need, top, other = _cb3_rule_shape(docs[rid])」
file: `scripts/lumos_tests/test_choice_batch4.py:511`
依據: file: `scripts/lumos_tests/test_108_choice_cov.py:262`

第三、五批用 `_cb3_rule_shape` 回傳的 `need` 決定該不該包。第四批把 `need` 丟掉,改寫死 `wrap` 集合。

原因是 C-81、C-83、C-86 有 `has:`,函式會判成要包,而筆記新增的例外說不用包。函式沒跟著改,它的說明文字仍寫照那條 WHY,所以判準現在有筆記、函式、寫死清單三處。

建議把單層 `not` 裡的 `has` 例外併進 `_cb3_rule_shape`,第四批照鄰居用 `need`。

⚠ 交編排者:規則本身符合改過的筆記,所以我沒列成重大。如果認定這是判準分成兩套,應升級。

## F2 舊批次的釘值測試改用濾列方式隔離,且依賴新批次檔的 helper
severity: minor
blocking: 否
引句:「return dict(tables, choice=[r for r in tables["choice"] if r["id"] not in _CB4_IDS])」
file: `scripts/lumos_tests/test_choice_batch4.py:113`
依據: file: `scripts/lumos_tests/test_102_choice_kill.py:33`

有三點跟鄰居不同:
- 取表的子集已有 `_choice_only(tables, cats, ids)`,這裡另寫了一支反向版。
- 第二、三、五批的 S7 是靠各批的行樣式常數(例如 `_CB3_S7_SKIP`)跳過行來隔離,現在又多了「先濾掉表列」這一種。同一份 diff 裡第四批自己的 S7 用的又是「按實際命中跳行」。
- `test_107_choice_points.py:428`、`:844` 和 `test_108_choice_cov.py:631` 依賴 `test_choice_batch4.py`。整批撤掉、刪了這支檔時,舊測試會因找不到名稱而紅,這跟既有「撤列不會讓它紅」的慣例不合。

⚠ 交編排者:舊樣本被後來批次的規則命中是第一次發生,沒有完全對應的前例。

## F3 比對照抄的 utils 時沒用既有的取段 helper
severity: minor
blocking: 否
引句:「kinds = {r: docs[r].split("  value:\n", 1)[1].split("  typed-fn:", 1)[0] for r in docs if "\n  value:\n" in docs[r]}」
file: `scripts/lumos_tests/test_choice_batch4.py:516`
依據: file: `scripts/lumos_tests/test_107_choice_points.py:285`

第二、三批比對照抄的 utils 都用 `_cb2_util_block(text, rid, name)`。第四批改用字串 `split` 自己切。

`value` 這一段可以直接用既有 helper。C-78、C-79 要比整個 utils 區塊,而且含單行寫法的條目,既有 helper 取不到,那一處另寫還說得過去。

## F4 樣本問題的篩法寫成行內式,沒有照鄰居抽成函式並自驗
severity: minor
blocking: 否
引句:「bad = [x for x in kp.choice_sample_problems(sg, tables) if "choice-batch4.kt" in x[1] or x[0] in have or x[0] == "<choice-samples>"]」
file: `scripts/lumos_tests/test_choice_batch4.py:278`
依據: file: `scripts/lumos_tests/test_108_choice_cov.py:452`

第二、三、五批各有一支具名的 `_cbN_sM_filter`,第三、五批還用合成輸入先驗篩法,確認 `<choice-samples>` 不會被濾掉。第四批的篩選邏輯正確,但寫在行內,少了這道自驗。

補充:我只讀了材料與 repo,沒跑測試,沒改任何檔,也沒建立暫存目錄,所以沒有要清的東西。

不對齊共 4 條,其中重大 0 條
