severity: minor

這份修補在分層上與鄰居一致,沒有第二種做法。只有一處錯誤處理跟鄰居不一致,列為 minor。

## 驗證做法

- 我把修前提交 b7ad4689f 和修後提交 417d56aab 的 `scripts/lumos` 各複製一份,用 python3.14 載入跑。
- 同一組輸入的兩版對照如下。

| 案例 | 修前 | 修後 |
|---|---|---|
| csharp-xunit,多平台位置字串 `platforms['web']`,自設正則被採用 | `attr_hint` 仍列內建 `[Fact]/[Theory]/…`,`comment_strip` 為 c-style | `attr_hint` 是「本專案自設的 platforms['web'].method_regex 比得到的寫法」,`comment_strip` 為 c-style |
| kotlin、node-jest、playwright、python、swift-xctest 同樣設自設正則 | 各自內建提示 | 全部改成同一句,沒丟例外 |
| 自設正則 `(a+)+$`(被擋)與 `(`(編不過) | `attr_hint` 內建、`comment_strip` 為 csharp+strings、`method_re` 還是 `TEST_METHOD_RE` | 同左,三者都維持內建 |

- 這支載入後的實驗沒跑完整的推送閘和 doctor Check T。我只讀了兩處程式:doctor 在 `scripts/lumos:2499`,推送閘在 `scripts/lumos:79395`。
- 「Check T 讀得通、不丟例外」只靠讀碼判斷,沒有實際執行。

## 三問

**1. 分層與依賴方向:對齊。**
- 新增的 `prof["attr_hint"] = …` 放在 `_apply_test_overrides` 的 `method_regex` 採用分支(`scripts/lumos:6561`),緊接上一輪就有的 `comment_strip` 換剝法(`:6558`)。
- 這一層本來就負責「套設定覆蓋到 profile 副本」,鄰居 `exts`、`file_name_match` 也在這裡改 profile 欄位。
- 讀端仍是原本的兩處,doctor Check T(`:2499`)和 `_run_bound_tests`(`:79395`),沒有新增呼叫方向,也沒有跨層直呼。
- `where` 沿用既有的呼叫約定:單平台傳 `"test"`(`:6529`),多平台傳 `platforms['<平台>']`(`:6684`)。

**2. 命名與錯誤處理:大致對齊,有一處不一致(F1)。**
- 沿用既有欄位名 `attr_hint`,沒新鍵。
- 提示句是名詞片語、以「寫法」結尾,與其他 profile 的提示(如 `scripts/lumos:6387`、`:6471`)形態相近。
- 測試的 ⑤ 沿用同一支函式裡 ①–④ 的圈號編號、`_cs3_repo`、`_cs3_classify`、`check(...)` 寫法,與 `t_bound_tests_cs_*` 一致。
- `_cs3_repo` 補的「不擴充 `_fs_discover` 的理由」說明,是明確回應鄰居已有同類輔助函式這件事,方向正確。
- 唯一不一致是 F1:doctor 讀這句提示時會跳脫,推送閘讀時不跳脫。

**3. 第二種做法:沒有。**
- 提示改寫沿用 `_apply_test_overrides` 現成的「採用才改、沒採用印 ⚠ 沿用內建」流程,沒另起機制。
- `attr_hint` 這個覆蓋沒受 `custom_regex_strip` 閘控,對所有平台生效。
- 同一個 if 區塊裡,剝法切換用 profile 鍵閘控(只有 C# 那列有 `custom_regex_strip`),提示改寫則無條件。這兩種寫法並存,但各自的意圖都明確(計劃與修補意圖都要求擴到所有平台)。我判為對齊,不算第二種做法。

## 修補鏡頭的案例結果

- repair:自設正則被採用後,提示改指向 `test.method_regex`、不再列內建清單。兩版證據見上表,修後成立。
- preserve 2:自設正則被擋或編不過時,三者都維持內建。兩版相同。
- preserve 3:其他平台設自設正則時,`attr_hint` 也會改且不丟例外。修後成立。
- preserve 4:多平台設定的 `{where}` 指到該平台的設定位置,即 `platforms['web'].method_regex`。修後成立。
- preserve 1:沒設自設正則時,C# 提示維持內建清單。這是未動到的路徑。我只確認修後 `TEST_PROFILES["csharp-xunit"]` 的內建值沒被改,沒跑 `[STATestMethod]` 完整推送閘。
- 「[Test] 偽證據照擋」這類行為案例不是本席鏡頭,我沒獨立跑。

## 發現

F1. 推送閘直接拼接含設定值的提示,doctor 則先跳脫,兩處處理不一致
severity: minor
blocking: 否 — 兩條讀端都有跳脫的鄰居做法,推送閘這條漏跳脫,屬錯誤處理不一致,結構仍然正確
引句:「prof["attr_hint"] = f"本專案自設的 {where}.method_regex 比得到的寫法"」
佐證:
- `scripts/lumos:6561`:修後提示內嵌 `where`,多平台時含設定檔裡的平台鍵名。
- `scripts/lumos:2499` 的 doctor 路徑把提示放進 `_kill_esc(_attr)` 後才印(`:2503`)。
- `scripts/lumos:79395-79397` 的推送閘路徑則是 `why += f";認得的測試寫法:{_hint}"`,沒跳脫。
- 同一函式的鄰居 `_anchor_migration_hint`(`scripts/lumos:7304` 起)對設定來的檔名也用 `_kill_esc`。

歸因:有證據的修復回歸。
- 修前:`attr_hint` 是靜態字串,不含設定值。實測平台鍵 `"we\x1b[31mb"` 時,修前提示只有 `[Fact]/…`。
- 修後:提示含 `platforms['we\x1b[31mb'].method_regex`,控制字元原樣進入。`_kill_esc` 會把它轉成 `\u001b`。
- 命令是上述兩版 `_apply_test_overrides` 的載入跑;推送閘端沒跑實際輸出,只從 `scripts/lumos:79395-79397` 讀碼判斷未跳脫。

這條偏資安與輸出衛生,不是結構問題。⚠ 請編排者轉交資安席定奪嚴重度,我只標示兩路不一致。

不對齊共 1 條,其中 major 0 條

**未驗範圍**
- 沒實際執行 `_run_bound_tests` 與 doctor Check T 的完整輸出。
- 沒跑計劃 S3 預期值表那列 `[STATestMethod]` 的完整情境。
- 沒讀 `test_lumos.py` 其他測試的斷言細節。
- doctor 那句「不是 本專案自設的 … 比得到的寫法 測試方法」文法偏硬,但屬措辭風格,按規則不列。

臨時目錄已用字面指令清掉。
