severity: minor

## 三問

**1. 分層與依賴方向:對齊。**
- 規則仍放在 `configs/ast-grep/kotlin-choice/rules-choice/`。`ret.yml` 按類別一檔,跟 `aor.yml`、`nul.yml` 同層。
- 測試的呼叫方向跟鄰居相同:走 `_cb_points`(`scripts/lumos_tests/test_107_choice_points.py:33`)和 `_ktpack()`,沒有跳層直呼。
- `_cb4_without` 搬到 `test_107_choice_points.py:298`,裡面改走既有的 `_choice_only`(`scripts/lumos_tests/test_102_choice_kill.py:33`)。
- `_CB4_IDS` 跟它放在一起,所以舊批次(107、108)不依賴第四批那支測試檔。命名跟 `_CB2_IDS`、`_CB3_IDS`、`_CB5_IDS` 一致。

**2. 命名與錯誤處理:對齊。**
- 規則訊息沿用「描述(換成 …)」寫法,對照 `ror.yml:63`。
- utils 用短橫線命名,`own-lambda` 跟 `last-early`、`value-pos` 同形。
- 測試函式名、`_cb4_ids`、`_cb4_s5_filter` 跟第五批一一對應(`test_108_choice_cov.py:296`、`:459`)。
- 沒裝 ast-grep 時丟 `_SrcOnly`,跟第三、五批相同。
- `own-lambda` 在 C-78、C-79 各放一份,跟既有放法一致:`literal-arg` 在 `api.yml:220`、`:266` 各一份。兩份一字不差由 `t_choice_rule_shape_batch4` 比整段 utils。

**3. 第二種做法:只有 F1 一處小的。**
- 修補後,回傳值種類清單改走 `_cb2_util_block`(`test_107_choice_points.py:285`)。S9 對照組走 `_cb3_positive`(`test_108_choice_cov.py:144`),形狀判定走 `_cb3_rule_shape`(`:221`)。
- 共用判準是在原函式裡放寬,沒有另寫一份。「頂層單層 `not: {has:}` 不算往下找」跟 `Systems/kotlin規則包.md:107` 的文字對得上。
- S9 的兩組掃描比對是照第三、五批各自內寫的慣例,不算新做法。
- ⚠ 交編排者(我不列為發現):第四批 S7 依規則實際命中決定跳過哪些行,第三、五批用字面樣式 `_CB?_S7_SKIP`。這次的 docstring 有交代理由(依計劃 S7,不用字面樣式猜),我判為有意的差異。

附帶:派工詞要求的殘留問答,我查了 `2baa344f8..02991a57a` 的 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,兩檔沒有差異。所以沒有新增殘留條目需要逐條回答。

## F1 第四批 S5 自己寫了一個樣本標記解析器

severity: minor
blocking: 否
引句:「m = _re_mod.search(r"^\s*(.*?)\s*// (HIT|MISS) ([C\-\d ]+)", ln)」
file: `scripts/lumos_tests/test_choice_batch4.py:282`
依據: file: `configs/ast-grep/kotlin-android/check.py:1744`

- **現況**:`check.py` 已有 `_choice_sample_marks`,搭配 `_CHOICE_SAMPLE_MARK`(`check.py:1499`),回傳檔名、行號、HIT/MISS、列號。
- **鄰居寫法**:第三、五批不建解析表,直接在原始行上比「片段在、且 `// {kind} … {rid}` 在」(`test_108_choice_cov.py:479`、`test_107_choice_points.py:689`)。
- **這次**:第四批另寫一條格式不同的正則,先解析成 `marks` 字典再查。標記格式若改,要多記得改這一處。
- **為何不判 major**:鄰居測試本身也沒用那支 helper,各自內寫比對。差別只在比對方式。
- **建議**:用 `_choice_sample_marks` 的行號回頭取程式片段,或照第五批那一行比對。
- **歸因**:原本就有。`r2-repair-b.patch` 對這支檔的改動沒有碰到這段解析,只改了下方的 `_CB4_S5_MARKS` 清單。

不對齊共 1 條,其中重大 0 條
