severity: clean

我審了 r3 修補的差異,沒有找到需要交的問題。

**已驗證的主張**

1. **`_test_ref_hit` 的冒號規則走過具體輸入**
   - `csharp:A.M`、`A.M:x`、全形冒號版、`Shop.Tests:PayTests.M5` 在整串比不中後,都在 `":" in name or "：" in name` 這一行回 None。這與 repair.patch 的預期一致。
   - 整串就在集合裡的帶冒號名字(測試加的 `a:b.M5`)仍在第一個 `if name in mset` 回整串,不受影響。
   - `A::M`、`:M`、`M:` 都帶冒號,整串比不中就回 None。以前只有 `A::M` 這類帶點的寫法才可能被取方法段,現在一律保守判找不到。
   - C# 的命名空間、類別、方法名與泛型寫法本來就不含冒號。`I1.M` 這類明確介面實作也沒有冒號,所以合法名字不會被誤判。
2. **Python 與 Kotlin 在 `dotted=True` 那條路與主線版一致**
   - `_dotted_ident` 的正則是 `[A-Za-z_][A-Za-z0-9_]*(\.…)+`,帶冒號的名字本來就不符合。非 C# 平台取不到方法段,規則加不加都一樣。
   - 真正的行為變化只有單平台 C# 帶冒號又帶點的名字,從「找得到」變成「懸空」,兩者都是擋。Issue 與 PITFALL 對這點的描述與程式一致。
3. **十個呼叫端都沒有把合法名字判成懸空**
   - 單平台 `_split_test_ref_ex` 不切冒號。多平台時前綴已被切掉,再進入口的名字不帶冒號。
   - 合法的 C# 綁定不含冒號,所以這十處對它們的判定與 r2 相同。
   - 唯一刻意靠冒號判斷的是 `cfg_gone`(`":" in t and _test_ref_hit(...) is None`)。它現在對 `csharp:PayTests.M5` 回 None,擋法恢復。
4. **新測試有驗到東西**
   - 跑了 `-k test_ref_hit` 與 `-k cfg_gone`,分別是 15 支與 10 支,全過。
   - 把規則拿掉會翻紅:`csharp:PayTests.M5` 與 `Shop.Tests:PayTests.M5` 會取到 `M5` 而判成存在。
   - 只認半形冒號會翻紅,因為 `csharp：PayTests.M5` 這格會取到 `M5`。只認全形冒號時,半形那幾格會翻紅。
   - `t_spec_gate_push_cs_dotted_cfg_gone` 在拿掉規則後,第一格 `csharp:PayTests.M5` 會從擋變成放行或去跑,所以會紅。
   - `csharp:M5` 與 `jvm:fee_jvm` 這兩格沒有點,整串比不中本來就回 None,不是規則造成的。它們屬於 cfg_gone 的既有擋法,不構成漏洞。

**未驗範圍**

- 沒有重審 r1、r2 已處理的 `_run_no_result` 與 `_BtTails`,也沒有重審 `_init_config_skeleton` 與 `_spec_gate_judge_items`。
- 沒有跑這輪的改壞實驗,上面的翻紅判斷是靠讀碼推出來的。
- 沒有核對 `r3-snapshot.patch` 的其餘部分。

**觀察,不構成 finding**

- 入口 docstring 與 Issue 講「十處呼叫端」,而 Issue 的症狀與範圍各節只列九處。這是措辭精度的差別,照文件做不會做錯,所以不交。

**圖譜固定席**

- 這次修補改動 `_test_ref_hit` 與它的測試,屬於 bound-tests-gate、測試執行器、規格閘這幾篇固定席。
- 對 bound-tests-gate 的 INVARIANT(合約測試逐支真跑、懸空即擋):新規則只讓懸空判定更保守,不放過任何以前擋住的名字。
- lumos-cli-lifecycle、guard-kill、lumos-cli-read、測試假綠形態、design-loop 這幾篇的合約跟 `_test_ref_hit` 的冒號規則不相干,不受影響。
- 鏡頭檔裡「殘留」那一段算不出來,而這次改動沒有新增殘留決策或問答,所以不適用。

我沒有刪臨時目錄:這次沒有在 `/tmp/lumos-seat-work` 建任何東西。
