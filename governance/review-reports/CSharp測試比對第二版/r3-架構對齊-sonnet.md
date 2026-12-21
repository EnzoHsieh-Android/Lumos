severity: minor

Executive summary:
- 修法方向對得上既有做法:規則引擎不再複製一份,改成「兩支函式照語言表取函式」,這跟 `_CHOICE_LANGS` 的做法一致。
- 四條不對齊都是命名、語言判定與錯誤處理的細節,結構沒有跨層直呼,也沒有新的第二種做法。
- 第 3 條是鄰居本身就不一致(C# 切方法已有兩套),標 ⚠ 交編排者。

## 1. 分層與依賴方向

- **位置:**
  - 新函式 `_tg_cs_*` 放在 `_tg_*` 這一帶,規則引擎 `_tg_fn_cands`、`_tg_fn_findings`、`_tg_expected_cands` 共用。
  - 呼叫方向是引擎→表→C# 函式,沒有反向,也沒有跨到 `_so_cs_*`(見第 3 問)。
  - 這跟 Kotlin 版一致。
  - 對照:`scripts/lumos:70324`、`scripts/lumos:70355`、`scripts/lumos:70381`。
- **表的形狀:**
  - `_CHOICE_LANGS`(`scripts/lumos:99182`)是「一語言一列的資料表」。`_TG_LANG_OPS` 是「一語言一列的函式表」,兩者形狀不同。
  - 專案裡已有函式表的先例:`_SECEV_COVERAGE_READERS`(`scripts/lumos:10532`)、`_SECAPR_PLAIN`(`scripts/lumos:13039`)。所以函式表本身不算引入新做法。
  - 把 `_CHOICE_LANGS` 當先例只在「一語言一列」這層成立,這點不列為不對齊。
- **規則函式仍是兩份:** 引擎共用了,但 C# 那列約有 12 支規則函式各寫一份(catch_no_fail、dangling、self_compare、mock_echo、not_run、conditional 等)。
  - Kotlin 規則是對文字做正則,換語言本來就得重寫判讀,所以我判這是必要的重複,只列為提醒。
  - 第二輪席說的「Kotlin 規則引擎複製版」,現在只剩規則本體是平行的,引擎已共用。

## 2. 命名與錯誤處理

- **`_tg_cs_*` 命名:** 跟 `_so_cs_*`、`_choice_*` 的「前綴加語言」同形,一致。
- **語言鍵:** 見第 1 條,與 `_CHOICE_LANGS` 不一致。
- **錯誤處理:** 見第 4 條,與 `_unseen_files` 不一致。
- **逾時:** 計劃寫「逾時調大共用」,沿用 `_tg_fn_cands` 現有做法,一致。

## 3. 第二種做法

- **語言表與 `_CHOICE_LANGS`:** 見第 1 問,可接受。
- **`_tg_cs_call_parts` 與 `_tg_call_parts`:**
  - Kotlin 版回 3 元組,在 `scripts/lumos:20141` 等 9 處以上被共用,連細節出處檢查都在用。
  - C# 版回 5 元組(多了主詞與泛型原文)。
  - 兩者簽名不同,卻在表裡對應同一格。見第 2 條。
- **`_tg_cs_functions` 與 `_so_cs_functions`:**
  - 計劃寫的「不借 `_so_cs_*`」理由(丟引數、約束名被抹掉、屬性鏈有條數上限、資料列多時整支方法消失)是實測出來的,站得住。
  - 「改它會把細節出處檢查拉進這次的審查面」是排程理由,不是技術理由,只能說站得住一半。
  - 結果是 C# 切方法有三套:`TEST_METHOD_RE`、`_so_cs_functions`、`_tg_cs_functions`。
  - 計劃已有帶日期的 `REVISIT:2027-06-30`,符合專案「承認風險要附回頭看的條件」的規則。
  - 鄰居本來就已經有兩套,所以標 ⚠。

## 4. 落點

- **合理:**
  - `Systems/test-guard` 的 `about_code` 是 `scripts/lumos`,放 WHY、REVISIT 結案與 `_TG_SRC_EXTS` 的說法最對。
  - `Systems/test-quality-cli` 管測試品質標準文件,只補「抓不到清單逐句標語言」一行,範圍剛好。
  - `Systems/pitfalls-lint-adapter` 只改一條已綁測試 `t_lint_new_says_cs_tests_not_compared` 的 PITFALL 字樣,合理。
  - 不需要另開新節點,`Systems/test-quality-multilang` 管的是 Semgrep 來源自比,不相干。
- **小提醒(不列為不對齊):** `_tg_cs_compared` 算的是「沒比過」清單的口徑,誠實層的 WHY 如果寫進 test-guard,要確認不會跟 `Projects/CSharp誠實層_沒檢查要講_計劃` 重複。

## 不對齊清單

### 1. 語言鍵與副檔名判定沒走語言表的既有出口
severity: minor
blocking: 否
引句:「再對副檔名 `.cs`(轉小寫比)回新的種類 `cs`」
- 計劃用 `lang="kt"` 與 `_TG_LANG_OPS["cs"]`,`_CHOICE_LANGS` 的鍵是 `"kotlin"`、`"csharp"`,同一個 repo 裡兩套語言代號並存。
- `_tg_kind` 自己寫死 `.cs`,沒走 `_choice_lang_exts` 或 `_choice_lang_of`。
- `scripts/lumos:82022` 的註解已把「副檔名由語言表衍生,只有那一份」立為慣例;`_TG_SRC_EXTS`(`scripts/lumos:68905`)雖然也寫死,但那是舊碼。
- file: `scripts/lumos:99182`、`scripts/lumos:99246`、`scripts/lumos:99256`、`scripts/lumos:82022`

### 2. 表裡對應同一格的函式,簽名與回傳不同
severity: minor
blocking: 否
引句:「回 `(主詞, 呼叫名, 泛型原文, [全部引數], [(鏈上名稱, 泛型原文, [引數])…])`,一個引數都不丟」
- 表把 `_tg_call_parts`(回 3 元組)與 `_tg_cs_call_parts`(回 5 元組)當同一格。
- 規則函式「只照表呼叫」,但共用引擎若真的取這一格,會因為形狀不同而壞。
- 建議二選一:
  - 這格只給 C# 內部函式用,就別登記進表。
  - 或寫明表內函式的簽名契約。
- file: `scripts/lumos:69207`、`scripts/lumos:20141`

### 3. ⚠ C# 切方法與讀斷言成為第三套
severity: minor
blocking: 否
引句:「改它會把細節出處檢查拉進這次的審查面,所以比對照 Kotlin 的形狀自己寫」
- 理由中的技術缺陷成立(實測資料),但「不想擴大審查面」是排程理由。
- 現況 C# 已有兩套(`TEST_METHOD_RE` 與 `_so_cs_functions`),鄰居自己就不一致。
- 回頭條件 REVISIT 2027-06-30 已寫明。
- 判斷交編排者:要不要在這次先把 `_so_cs_*` 的丟引數缺陷開成 Issue。
- file: `scripts/lumos:19914`、`scripts/lumos:20051`

### 4. `_tg_cs_compared` 的失敗回傳慣例與 `_unseen_files` 不同
severity: minor
blocking: 否
引句:「截止時間過了、git 失敗、任何例外都回 `None`(全部照列,寧可多講),不往外丟」
- 鄰居 `_unseen_files` 失敗時回 `{"files": [], "error": "逾時"|"例外 <類名>"}`,原因會往上傳給輸出。
- `None` 在 `_unseen_files` 裡已有「測試平台宣告不成立」的意思。
- 新函式把失敗收成 `None`,且 `compared=None` 同時代表「沒傳」與「失敗」,原因被吞掉。
- 鄰居用 `memo["prep"]` 共用已算好的改動清單,`_tg_cs_compared` 卻重新照 `_tg_changes` 與 `_tg_read` 再算一次,多一道 git 呼叫。
- file: `scripts/lumos:106235`、`scripts/lumos:106154`

不對齊共 4 條,其中 major 0 條
