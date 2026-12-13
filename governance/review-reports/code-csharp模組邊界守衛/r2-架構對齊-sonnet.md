severity: clean

審查範圍:修補差異只有計劃〈範圍〉3 的一句文字,另有兩支帳本(`docs/.canary-log.jsonl`、`docs/.governance-log.jsonl`)追加。binding 的 `attribution_limits` 也這樣寫,帳本不算修補。我沒有跑程式或測試,只讀了程式與計劃原文。

**1. 分層與依賴方向**
- 修補只動計劃文字,沒有碼。實作的位置與呼叫關係跟第 1 輪相同。
- 新增的 `_ARCH_TPL_CS_MODULE_CONVENTION` 與 `_ARCH_TPL_CS_MODULE_FUNS` 放在測試檔 C# 模組區塊,在 `scripts/test_lumos.py:121985-121986`。它們跟既有 `_ARCH_TPL_CS_CONVENTIONS`(`scripts/test_lumos.py:120595`)同屬測試輔助常數層,沒有繞過既有入口。
- `_arch_tpl_call` 與 `_arch_tpl_cs_call` 只在有給 contexts 時才傳參數,沒給時呼叫寫法逐字不變(`scripts/test_lumos.py:119956-119958`)。
- 待驗 repair 成立。
  - 計劃新句說「`t_arch_template_csharp_rule_shapes` 每組開關另跑一次宣告兩個模組」。實際在 `scripts/test_lumos.py:121048` 以 `itertools.product(..., ((), ("Orders","Payments")))` 跑兩種,與句子相符。
  - 句子說「S37 寬鬆次數表補 M01、M02」。實際在 `scripts/test_lumos.py:121126` 附近有 `"M01": 1, "M02": 1`,相符。
  - 句子說「M00 另記在 `_ARCH_TPL_CS_MODULE_CONVENTION`」。定義在 `scripts/test_lumos.py:121985`,相符。
  - 句子說「有 `--context` 的測試併進慣例集合」。併入處在 `scripts/test_lumos.py:122115`,即 `_ARCH_TPL_CS_CONVENTIONS[legacy] | {_ARCH_TPL_CS_MODULE_CONVENTION}`,相符。
  - 括號裡說「既有慣例表被不給 `--context` 的組合測試整組比對」。實際在 `scripts/test_lumos.py:120901`,`t_arch_template_csharp_all_combos` 整組比對該表,相符。`rule_shapes` 本身只檢查 A00 是否存在,沒用慣例表,所以不受影響。

**2. 命名與錯誤處理**
- 修補沒有新增命名、擋下訊息或 rc 2 的處理,這一條沒有新增項。
- 新常數 `_ARCH_TPL_CS_MODULE_CONVENTION` 的命名與註解「判準:防空轉,不對應 RULE 行(同 A00)」跟 A00 慣例同形,見 `scripts/test_lumos.py:121985`。

**3. 第二種做法**
- 沒有。把 M00 放進另一個常數、在有 `--context` 的測試裡再併進慣例集合,是為了不改動既有被整組比對的慣例表。這是同一種「慣例集合比對」做法的延伸,不是第二種機制。

**核對項**
- ① 修復效果的證據:計劃新句與測試總檔現況逐項對得上(見第 1 問)。binding 的 `fix_check` 寫「未執行」,因為這輪沒有程式修補。
- ② 修補處相鄰說法:同節其他行是 `t_arch_template_csharp_context_rejects`、`t_arch_template_csharp_context_output`、`t_arch_template_csharp_context_shapes` 三個新測試名,以及 `contexts` 參數、`"contexts"` 鍵。這幾處在測試檔都存在,說法仍成立。
- ③ 新發現:修前修後都沒有。修前的舊句寫「`_ARCH_TPL_CS_CONVENTIONS` 補 M00」,會讓沒給模組的組合測試也要求 M00。修後的新句已修正這一點。
- 歸因:沒有 finding 需要歸因。

不對齊共 0 條,其中 major 0 條

最高等級:clean
