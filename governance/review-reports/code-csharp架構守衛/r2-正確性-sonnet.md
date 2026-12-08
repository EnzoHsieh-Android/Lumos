severity: minor

我先整份讀了 r2-repair.patch(268 行)和圖譜鏡頭。接著在 `/Users/enzo/harness/lumos-csharp-l4-arch` 用窄關鍵字跑了測試,並用 `LUMOS_ARCH_DOTNET=s52_g05,s52_generic` 實跑了 dotnet。我沒有建立任何臨時目錄,所以沒有東西要刪。

## 找到的問題

### c21 回退清單沒跟上這輪新增的測試與共用函式
severity: minor
blocking: 否
引句:「(工作樹現有 13 支:撤除清單那 10 支加 `t_arch_template_android_output_unchanged`、`t_arch_template_cli_stack_table`、`t_arch_template_csharp_fixture_scenarios`;範圍 5 落地後另有三支文件測試)」
file: `docs/lumos-toolchain-knowledge/Projects/CSharp架構守衛_計劃.md:741`

- **失敗場景**:照〈回退〉清單逐項核對殘留時,清單算出 16 支新測試。我拿 36b7ed6c5 的 `scripts/test_lumos.py` 對現況比,實際新增 17 支。
- **漏列的測試**:這輪新增的 `t_arch_template_stack_guard_edges` 不在清單裡。
- **漏列的函式**:`_arch_doc_section`、`_arch_doc_switch_table` 也不在清單裡。前者取代了原來的 `_csharp_arch_doc_section`。
- **影響**:整份回退以 `git revert` 為主,清單只是核對殘留用。所以照清單核對會漏掉這一支測試和兩個函式,不會做出錯誤操作。

## 三件事的結論

**(a) 三條修補都修好了。**
- **G05**:實跑 `s52_g05_abstract_holder`,只紅 G05、其餘 25 條過。同一批的 `s52_generic_base_clean` 和 `s52_generic_base_violations` 也照過。實跑共 93 條過、0 紅。
- **原文形狀斷言**:`arch_template_csharp_rule_shapes` 426 條過、0 紅。
  - 跳過舊專案檔改成整句比對,所以條件前多一個 `!` 會讓那一句比對不到而紅。
  - N04 的斷言是比 `(ddd == "full")` 和 `(ddd == "lite")`,full 與 lite 互換會各自紅,不是恆真。
- **共用函式**:`arch_template_csharp_doc` 18 條過、`arch_template_android_doc` 2 條過、`arch_template_stack_guard_edges` 6 條過。

**(b) 沒看到修補帶進新問題。**
- **G05 對 SeedWork 誤紅**:不會。`AggregateRoots` 排除抽象類別,所以 `Entity`、`AggregateRoot` 不在 roots 裡。夾具裡這兩個基底也沒有持有聚合根的欄位,基線情境(26 過)沒有紅。
- **Android 斷言變弱**:沒有。`_arch_doc_switch_table` 的取節與讀表邏輯跟原本內嵌的逐行相同,`len(doc) == 6 and len(helped) == 6` 的前置斷言仍在。
- **新斷言恆真**:沒有。`stack_guard_edges` 的五個輸入各自指向不同的回傳值或訊息片段。

**(c) 修補以外沒有看到 major 以上的問題。**

## 圖譜鏡頭
- **產生器相關的固定席節點**:這輪差異沒碰 `scripts/lumos`。兩個圖譜節點(guard-kill、bound-tests-gate 等)的 INVARIANT 與測試綁定因此不受影響。
- **`Systems/arch-alignment-lens`**:這輪動到 `scripts/test_lumos.py` 的共用函式,屬於它管的範圍。我沒有看到衝突,風格一致性歸架構對齊席。
- **殘留索引**:鏡頭檔寫「算不出來」。這輪差異沒有新增或改寫殘留問答,所以我判斷不影響。

## 未驗範圍
- 沒有逐條改壞 `stack_guard_edges` 的五處,這件事 r1 的收貨紀錄已記有做過。
- dotnet 只跑了 S52 的幾個情境,沒跑八種開關組合全產。
