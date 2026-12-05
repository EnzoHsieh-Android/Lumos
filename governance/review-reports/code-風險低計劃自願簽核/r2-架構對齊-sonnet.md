severity: major

附記:鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/25e5b1bc….json.warming` 不存在,所以沒有鎖要處理。臨時目錄用的是指定的 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r2/架構對齊-sonnet/`,已刪。沒有留下 `gctl-run-*` 目錄。我沒改 repo 的檔。

## 三問

**1. 分層與依賴方向:對齊。**
- 新函式 `_expected_voluntary_table`、`_expected_sign_table`、`_expected_print_probs` 放在 `_cmd_signoff_expected` 上方。依賴方向是指令層呼叫 `_expected_requirement`、`_expected_clause_sets`、`_expected_table`、`_expected_table_sha`。這跟鄰居 `lumos:14839-14970` 的層次一致,沒有跨層直呼。
- `_expected_sign_hits` 抽在 `_expected_push_one` 上方,推送前與規格閘兩處共用。
- 規格閘那一行 `_spec_gate_voluntary_sign_line` 插在 `_spec_gate_print_door` 之後,位置跟 `_spec_gate_print_rejections` 的前例一致。
- 讀治理帳用 `_gov_vc_gate_events(rr, "signoff")`,跟 `lumos:14843`、`:17089` 同一套,沒有另一套讀帳方式。
- 兩處不齊,見 F3、F4。

**2. 命名與錯誤處理:大致對齊,有一處失手(F1)。**
- 擋下訊息都印 stderr、rc 2,用「擋下:」開頭。
- `[spec-gate]` 開頭的輸出格式跟鄰居相同。
- `_GOV_FIELD_TYPES` 的 `"voluntary": (bool,)` 對照 `lumos:19415` 等既有布林欄位。
- 統計列的 `**({"voluntary": …} if (gate, kind) == …)` 對照 `:19524` 的 `origin` 寫法。
- 名字不齊:新函式用 `_expected_sign_*`、`_expected_voluntary_*`,規格閘那邊既有的是 `_spec_gate_*_part`。這點只是命名,不判。

**3. 第二種做法:有兩處小的(F2、F3)。** 沒有引入另一套跳脫輸出,也沒有另一套讀帳方式。

### F1 `_cmd_signoff_expected` 把參數 `note` 蓋掉,治理帳記錯備註
severity: major
blocking: 是
引句:「voluntary, data, probs, note = _expected_sign_table(env, rel, text)」
file: `scripts/lumos:18437`(寫帳在 `scripts/lumos:18455`,參數在 `scripts/lumos:18426`)

這條超出本席的架構鏡頭,但屬重大發現,依規定不降級,請編排者交正確性席複核 ⚠。

1. 輸入:`lumos signoff <計劃> --expected --note "使用者備註"`,任何必簽或自願簽的計劃。
2. 走到 `_cmd_signoff_expected` 的第一個賦值:函式簽名的 `note` 是使用者的 `--note`,被 `_expected_sign_table` 回傳的第四個值(一般簽核提示附註)蓋掉。
3. 壞在後面 `_gate_event(rr, "signoff", "expected-signed", note.strip()[:200], …)`:寫進帳的備註不是使用者的話。
   - 自願簽時,帳上備註變成「自願簽也簽整張表…用一般簽核:lumos signoff '甲_計劃' --note …」。
   - 必簽時,附註是空字串,備註被清空。
4. 證據:我把修後版的 `scripts/lumos` 與 `scripts/test_lumos.py` 複製到臨時目錄,在 `t_sgfix_signoff_expected_voluntary_low` 裡印出事件 note。跑 `python3.14 scripts/test_lumos.py -k sgfix_signoff_expected_voluntary_low`,8 項全綠,但印出的 note 是 `'自願簽也簽整張表(每條新行為條款至少一列);只是要留業務簽核,用一般簽核:lumos signoff \'甲_計劃\' --note "<確認了什麼>"'`。現有測試不檢查 note 欄,所以綠燈沒抓到。

歸因:有證據的修復回歸。
- 修前版 `81c83abc:scripts/lumos`(第 18419 行簽名、第 18450 行寫帳),函式內沒有重新賦值 `note`,寫帳用的是參數本身。
- 修補差異 `r2-repair-review.patch` 約第 256 行新增 `voluntary, data, probs, note = …`,約第 235-241 行新增 `_expected_print_probs(probs, note)`。
- 修後版的第 18437 行蓋掉參數。

### F2 規格閘那一行手寫了第二份「這份計劃的簽核事件」篩選
severity: minor
blocking: 否
引句:「mine = [e for e in evs if e.get("kind") == "expected-signed" and isinstance(e.get("plan"), str) and nfc(e["plan"]) == nfc(rel)]」
file: `scripts/lumos:16832`

1. `_expected_sign_hits` 的說明(`lumos:17983`)寫「不手寫第二份」。
2. 但 `_spec_gate_voluntary_sign_line` 先用自己手寫的 kind、plan、nfc 篩選,才去呼叫共用函式。
3. 兩份條件之後可能漂移。這個篩選不比 table_sha,用途不同,所以不算跨層,也不是第二套讀帳。
4. 歸因:有證據的原有漏查。兩版都有這個函式,但它是這次功能新增的,沒有修前可比,所以只能判未新增於修補。

### F3 `_expected_voluntary_table` 重做了 `_expected_table` 已有的「沒有預期值表節」檢查
severity: minor
blocking: 否
引句:「if _h2_section_lines(text, _EXPECTED_H2_RE) is None:」
file: `scripts/lumos:14941-14948`(`_expected_table` 自己已回「沒有「## 預期值表」這一節」)

1. 輸入:風險低計劃有新行為條款,但沒寫 `## 預期值表`。
2. `_expected_voluntary_table` 先自己查這一節並印另一句擋下訊息,不走 `_expected_table` 既有的問題清單。
3. 同一種缺陷有兩種措辭,一條走問題清單,一條走單句擋下。這是為了教一般簽核的刻意設計,結構上是第二條檢查路徑。
4. 歸因:有證據的原有漏查,函式整個是新增。

### F4 風險低的規格閘現在每次都讀整本治理帳 ⚠
severity: minor
blocking: 否
引句:「evs, gerr = _gov_vc_gate_events(rr, "signoff")」
file: `scripts/lumos:14851`(`_expected_requirement` 說明寫著「風險低、生效日前的計劃本來就回 None,不為它們讀帳」)

1. 鄰居有明文做法:風險低的計劃不為預期值表去讀帳。
2. 新的 `_spec_gate_voluntary_sign_line` 對所有門判低的計劃都讀 signoff 帳。
3. 這是功能本身要求,不一定要改。我判不準算不算違反既有做法,標 ⚠ 交編排者。

## 修補鏡頭(已驗與未驗)
- 已驗(對應 F1):修後 `t_sgfix_signoff_expected_voluntary_low` 8 項全綠,事件有 `voluntary: True`、指紋正確,但 note 欄壞掉(如上)。
- 未驗:`_spec_gate_voluntary_sign_line` 的三種輸出(對得上、表改過、表格式不過)我只讀了程式,沒有另跑案例。
- 未驗:`gov --stats` 的自願簽另列我只讀了程式,沒有另跑。
- 未跑修前版對照案例,因為修前版沒有自願簽功能,F1 以兩版原始碼對照判定。

不對齊共 4 條,其中 major 1 條(F1,超出架構鏡頭,交正確性席複核)。
