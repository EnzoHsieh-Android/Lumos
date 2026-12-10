severity: minor

## 結論與方法

我跑了三組測試。`-k arch_template_stack_guard_edges` 是 6 過 0 紅,`-k arch_template_android_doc` 是 2 過,`-k arch_template_csharp_doc` 是 18 過。我也用 `LUMOS_ARCH_DOTNET=s52,s48` 實跑了 dotnet 情境,共 96 過 0 紅,其中含 `s52_g05_abstract_holder`、`s52_generic_base_clean`、`s52_generic_base_violations`。臨時目錄已刪。

## (a) 三條修補有沒有修好

1. **G05 資料檔修補:修好。**
   - `s52_g05_abstract_holder` 實跑,只紅 G05、其餘 25 條過,跟計劃預期值一致。
   - 引句:「+            .Where(t => Anchors.IsA(Anchors.Entity, t))」
   - file: `scripts/templates/csharp-arch-target.md:733`(修補後的資料檔)
2. **共用函式:取節與讀〈開關〉表。**
   - `_arch_doc_section` 與 `_arch_doc_switch_table` 的切法跟原本 Android 內嵌的那段逐行一致。
   - `_csharp_arch_doc_section` 已沒有殘留呼叫端。
3. **原文形狀斷言:修好。**
   - 舊檔跳過那句改成整句比對,加 `!` 會讓子字串對不上,所以抓得到方向改反。
   - N04 與 G05 各補一條斷言,而且 N04 的斷言是依 ddd 而變的對照,不是恆真。

## (b) 修補有沒有帶進新問題

- **G05 誤紅:沒有。**
  - 領域層的基底 `Entity`、`AggregateRoot` 現在也被查。
  - `s52_generic_base_clean` 的泛型基底 `Entity<TId>`、`AggregateRoot<TId>` 全綠(26 過)。
  - 非泛型基底在 `s52_g05_abstract_holder` 裡也沒有多紅別的規則。
  - `AggregateRoots` 仍排除抽象型別(`scripts/templates/csharp-arch-target.md:662`),所以抽象基底之間互相持有不會算進 G05。這是原本就有的取捨,不是這次修補引入的。
- **共用函式有沒有讓 Android 斷言變弱:沒有。**
  - Android 那支仍保留 `len(doc) == 6 and len(helped) == 6` 的前置,並跟 `--help` 比對。
- **新測試 `t_arch_template_stack_guard_edges`:** 五個輸入各打一個邊界,不是恆真。

## (c) 修補以外的嚴重問題

沒有看到 major 以上的。

## 發現

### a21 計劃〈回退〉的撤除清單沒跟著補這次新增的測試與輔助
severity: minor
blocking: 否
引句:「+def t_arch_template_stack_guard_edges():」
引句:「+def _arch_doc_switch_table(text):」
file: `docs/lumos-toolchain-knowledge/Projects/CSharp架構守衛_計劃.md:741`(「工作樹現有 13 支」,另見 `CSharp架構守衛_計劃.md:126`、`:767`)

- **既有做法:** 這份計劃每折入一輪,就把〈回退〉與附錄的測試數量與名字重數一次。第一輪整合的 i5 與 a5 兩條就是這樣記的。
- **這次的落差:** r2-repair.patch 只在計劃加了預期值一列與一行修正紀錄。新增的 `t_arch_template_stack_guard_edges`、`_arch_doc_section`、`_arch_doc_switch_table` 都沒進清單。
- **具體後果:** 整份回退後照清單核對殘留時,這三個名字會被當成「不是本計劃加的」而留下。其中 `_arch_doc_switch_table` 還被 Android 那支既有測試呼叫。照「Android 的既有測試不用改」(`CSharp架構守衛_計劃.md:126`)的前提,回退時 Android 文件測試會跟著壞。

## 圖譜鏡頭固定席

- **各節點的結論:** 這次修補碰到 `scripts/test_lumos.py` 與資料檔,沒有碰 `scripts/lumos`,所以 guard-kill、pitfalls-code-loop、lumos-cli-read、bound-tests-gate、lumos-cli-lifecycle 這幾篇與這次修補都沒有關係,不影響。
- **「測試假綠形態」★INVARIANT★(修翻紅釘要配前置斷言):** 新增的兩條斷言前面已有 `bodies.get` 與 `and n04` 的非空前置,算有守到。
- **arch-alignment-lens:** 只涉及測試檔,沒有改這篇的行為。
- **殘留合約:** 鏡頭文字說「算不出來」,我沒有看到這次修補新增殘留。

## 三問

1. **分層與依賴方向:對齊。**
   - 共用函式放在測試檔文件測試區,兩支呼叫端同層。
   - 產生器 `scripts/lumos` 沒動。
2. **命名與錯誤處理:對齊。**
   - 命名上,`_arch_doc_*` 沒帶 `_tpl_`,但鄰居的文件測試輔助本來就沒有統一前綴,我標成 ⚠ 交編排者,不判不一致。
   - 測試名 `t_arch_template_stack_*` 與既有的 `t_arch_template_stack_scope_mismatch` 同族。
   - 情境名 `s52_g05_abstract_holder` 跟 `s52_generic_base_*` 的寫法一致。
3. **第二種做法:這次修補反而移除了一個。** 取節與讀表原本寫了兩份,現在共用一份,所以沒有新引入的第二種做法。
