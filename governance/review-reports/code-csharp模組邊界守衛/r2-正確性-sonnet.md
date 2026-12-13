severity: clean

這輪修補只改了計劃〈範圍〉3 的一句文字，那一句跟測試總檔的實際寫法對得上，沒有 finding。

**已驗的主張與證據**

repair（那一句與測試寫法對得上）：
- `_ARCH_TPL_CS_MODULE_CONVENTION` 確實存在，值是 `M00_每個宣告的業務模組在未扣舊檔時至少有一個型別`。file: `/Users/enzo/harness/lumos-cs-modules/scripts/test_lumos.py:121985`
- 它只被 `t_arch_template_csharp_context_output` 併進 `_ARCH_TPL_CS_CONVENTIONS` 的慣例集合（`conv = _ARCH_TPL_CS_CONVENTIONS[legacy] | {_ARCH_TPL_CS_MODULE_CONVENTION}`）。file: `scripts/test_lumos.py:122115`
- `_ARCH_TPL_CS_CONVENTIONS` 本身沒被改動。不給 `--context` 的 `t_arch_template_csharp_all_combos` 仍用它整組比對（`set(funs) != bound | conv`）。file: `scripts/test_lumos.py:120901`
  - 若 M00 直接補進這張表，沒給模組的 8 組會把 M00 當成「定義了沒人認領」而紅，所以計劃寫的「不能直接補」成立。
- `t_arch_template_csharp_rule_shapes` 的迴圈用 `itertools.product(..., ((), ("Orders", "Payments")))`，每組開關另跑一次宣告兩個模組。file: `scripts/test_lumos.py:121049`
  - S37 寬鬆次數表有 `"M01": 1, "M02": 1`（file: `scripts/test_lumos.py:121126`）。
  - 另有前置檢查確認宣告模組那一半確實產出 M01、M02。
- 計劃寫的規則數 27、24、20、18，等於 `_ARCH_TPL_CS_RULES` 的 25、22、18、16 各加 2，一致。
- 修補前後差別只在計劃文字。binding 說明修補前後之間沒有程式變動，兩支帳本檔的追加是記帳產物，不算修補。

preserve（計劃其他條款與實作仍一致）：我跑了這三組測試，全部通過：
- `-k arch_template_csharp_context`：182 通過、0 失敗。這組涵蓋 S1（判錯）、S2、S3、S8。
- `-k arch_template_csharp_rule_shapes`：845 通過、0 失敗。
- `-k arch_template_csharp_all_combos`：6 通過、0 失敗。

**未驗的範圍**

- 我沒跑 dotnet 實跑的十個夾具情境，也就沒驗 S4–S7 的紅綠與過數是否照〈預期值表〉。
- 我沒逐 hunk 重新審 Python 實作的邊界輸入，例如 `--root` 帶點號、名字互為前綴。這些屬於上輪已涵蓋的範圍，這輪的修補沒碰。
- 我沒讀上輪席報告。

**三問答覆**
1. 原問題的修復效果：計劃那一句與測試實際寫法逐項對得上（常數名、併進集合的位置、不補進既有表的理由、rule_shapes 的跑法、S37 的 M01 與 M02）。證據是上面的 file:line 與三組測試通過。
2. 修補處的正常、錯誤與相鄰呼叫路徑：不給 `--context` 的組合測試仍以原慣例表通過；給 `--context` 的測試併入 M00 後也通過。修補沒動程式，沒有新的呼叫路徑。
3. 新發現：無。

最高等級:clean
