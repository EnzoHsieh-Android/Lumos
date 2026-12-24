severity: minor

只看這次修補(9605df01 → 61b4e76d),沒有找到做法或程式上的重大問題,只有一條筆記措辭問題。

## F1 — 新開的 Issue 寫標錯時跑選擇點會印提示,只在沒有任何別的測試可守時才成立

severity: minor
blocking: 否
引句:「標錯的話,跑選擇點時會印」
依據: file: `scripts/lumos:105967`
file: `scripts/lumos:105967`(`_choice_kill_guard` 的 `if not guard["tests"]`;`_choice_guard` 只扣掉 `keeps` 那幾條的測試)
位置:`docs/lumos-toolchain-knowledge/Issues/標錯既有行為的測試沒有可靠的檢查.md`〈現在怎麼繞〉

- **輸入**:風險高的計劃,S1 標了 `[keeps]`(其實是新測試),S2 是沒標的新行為、綁了同平台的測試。
- **走到哪**:`_choice_guard` 只丟掉 S1,`guard["tests"]` 仍有 S2 的測試,所以不會進「沒有可守的測試」那個分支,也不會列「條款全是人工驗」。
- **後果**:照這段「怎麼繞」做的人,可能把沒看到提示當成沒標錯。S1 的行為實際上沒有它自己的測試在守,而規格閘對風險高的計劃已經不再驗這件事。
- **建議**:改成「只有全部條款都沒有可守的測試時才會印,部分標錯不會有任何提示」。
- **驗證方式**:以上是讀程式得出的,沒有建場景實跑。
- **歸因**:有證據的修復回歸(僅文件)。這篇 Issue 是修補新增的檔,`git diff --stat 9605df01d 61b4e76d3` 顯示它新增 54 行。

## 三個問題

**① 原問題的修復有沒有行為證據**

修法是把範圍 2 整段拿掉。
- `git diff 49acc21a3 61b4e76d3 -- scripts/lumos` 在規格閘、`_test_in_tree`、表態閘那幾段沒有任何 hunk,程式已回到主線。
- 被刪的函式名與測試名,在 `scripts`、`skills`、`configs` 和知識圖譜裡搜不到殘留引用。
- 三個症狀案例我沒有在兩版各自重跑,依據是程式與主線相同。症狀回到主線行為是預期的,不算回歸。

**② 正常、錯誤與相鄰呼叫路徑是否仍成立**

在 61b4e76d 的臨時副本跑,全部通過:

| `-k` 子集 | 結果 |
|---|---|
| `spec_gate` | 737 passed, 0 failed |
| `csharp_lab_fixes2` | 43 passed, 0 failed |
| `disposition` | 215 passed, 0 failed |
| `note_shape` | 340 passed, 0 failed |

- `_spec_gate_front` 改回取 `prep[4]`,跟 `_spec_gate_prepare` 回傳的第五個值 `names` 對得上。
- 手冊、`Systems/規格閘`、試跑的 Verification 裡「風險高也擋新測試標 keeps」的句子都已拿掉。

**③ 新發現的案例在修前、修後**

F1:修前沒有這篇 Issue,規格閘會當場擋下標錯的條款;修後不擋(使用者裁定拆出去),而 Issue 給的「會印提示」只涵蓋全部沒測試可守的情況。

## 證據包

誤報: E7947f19bd62f 理由:`_newline_count` 的 `open` 在 `with` 裡,例外與提早回傳都會關檔,且先用 `is_file()` 排除了管線與目錄。

## 固定席節點

這次修補只刪掉範圍 2,並在 `canary-audit` 補了一個「代價」欄。
- **`guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle`**:修補沒有碰它們的合約路徑,判不影響。
- **`design-loop`、`lumos-cli-read`**:處置閘第五步與 search 濾網不在改動段落裡,判不影響。
- **`kotlin規則包`、`loop-convergence-recording`、`pitfalls-code-loop`**:修補沒有改 `check.py`、行數核對或 pitfalls 的程式,判不影響。
- **其餘只列名的節點**:沒有逐篇讀。

## 新增殘留

派工說這段算不出來,我自己查了:`governance/residual-index.json` 在 49acc21a3..61b4e76d3 沒有差異,治理帳新增行裡沒有含 `residual` 的,知識圖譜的差異裡也沒有。所以沒有換編號、改字重問或第二代理要核。

## 清理

臨時目錄 `/tmp/lumos-seat-work/code-小缺口第二批/邊界-sonnet` 已刪。被審的工作目錄沒有改動,也沒有設任何 `LUMOS_SKIP_` 變數。

總結:max severity = minor。
