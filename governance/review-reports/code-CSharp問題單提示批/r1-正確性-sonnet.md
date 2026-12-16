severity: minor

整份 diff 我找不到會讓行為出錯的輸入,只有一條測試覆蓋的缺口。我在 `/Users/enzo/harness/lumos-fix-c-hints` 帶 `-k` 跑了 `choice_kill_hint`(51 過)、`bound_tests_no`(11 過)、`impact_file_lists`(5 過),全綠。

## Findings

1. 「沒確認的家」那段的兩道早退沒有測試守著
severity: minor
blocking: 否
引句:「    if not mine or len(mine) >= _impact_about_max():」
file: `scripts/lumos:80376`(`_impact_unconfirmed_homes`);測試 `scripts/test_lumos.py:76310` 起的 `t_impact_file_lists_unconfirmed_home`
失敗場景:新測試只造了 2 個家,沒碰大檔(家數 >= 8)那條路,也沒設 `LUMOS_IMPACT_HOME=0`。
- 把 `len(mine) >= _impact_about_max()` 拿掉,或拿掉頭一行對 `LUMOS_IMPACT_HOME` 的判斷,測試照綠。
- 拿掉後,`impact --file scripts/lumos` 這類有幾十個家的大檔,人讀輸出會印出一長串「不推」的家,還附「在那篇寫一次路徑」的建議。
- 推筆記認家 d1 與註解都明講大檔的家沒有鑑別力,這是刻意的行為。
- 嚴重度只到 minor,因為壞掉的只是人讀輸出的雜訊,不影響推送名單與 JSON。

## 逐項判斷

- **no-contract 判定與所有消費者:無誤。**
  - 判定條件是 `kind == "direct"` 或 `home`。
  - 直接節點只要有合約就一定是 pinned,所以「有引用的節點沒合約才進 no-contract、有合約的仍走原本的 no-bound」成立。
  - 我 grep 了所有讀這個狀態的地方。
    - 修正關卡第 5 項 `scripts/lumos:26306`:diff 已把 no-contract 加進白名單。
    - `code-loop check` 的擋下判斷 `scripts/lumos:99105`、`99128`:只擋 `red`、`unfilterable`,黑名單式,no-contract 不會被當成「有牽連」或失敗。
    - `_cl_say_bound`:對 no-contract 不印也不擋。
    - `cmd_bound_tests` 印「提醒」:靠 `_BOUND_ZERO_REASONS` 查表,已補 no-contract。
    - pre-push 腳本沒有用白名單判這個狀態。
    - `_bound_tests_log` 與治理帳沒有 kind 白名單。
  - 所以不會有「該跑合約測試的推送被放行」:no-contract 的前提就是沒有任何帶合約的節點,原本的 no-pins 也是不擋。
  - 沒有「不該擋的被擋」:新狀態在所有判斷處都和 no-pins 同樣不擋。
- **選擇點提示:無誤。**
  - `_choice_cmp_op` 是前綴加後綴切法,運算子不會被運算元裡的 `==` 字串干擾。
  - Kotlin 型錄的 ROR 列只有 C-1 到 C-8,C# 只有 CS-1 到 CS-6,拿掉列號限制後不會多出別種形狀,樣板還有 `$A op $B` 的正則擋著。
  - 建議輸入的數值規則沒改:負數、小數、十六進位本來就不收。
  - 觀測為 infected 或 unreached 時仍先換句,相等類換句不會蓋掉它們。
  - 判讀材料的指紋不含提示文字(提示只作為事實行附在材料裡),所以提示改句不會讓既有判讀失效。
- **impact 人讀輸出:無誤。**
  - 我造了 8 種寫法跑兩條路徑:`./` 開頭、行號、程式碼區塊、`[[ ]]`、大小寫不同、純裸檔名、反引號裸檔名、結尾斜線。
  - 沒有出現「同一篇既被列為直接關聯、又被點名為不推的家」這種自相矛盾。
  - JSON 與人讀輸出不是同一份計算,但這是刻意的,JSON 沒動。
  - 效能:只多讀家數少於 8 篇的筆記,`_impact_home_map` 與 `_impact_repo_files` 都有快取;只走人讀輸出,hook 走的 `--json` 不經過。
- **兩支被改期望的既有測試:原本要守的東西沒放掉。**
  - 假 repo 的壞法本來就是 C-7(`===` 換 `!==`),屬相等類,所以期望改成相等那句是對的。
  - 門檻那句仍由 `t_choice_kill_hint_equality_and_csharp` 用真的 C# 與 Kotlin 型錄各壞法逐條釘住,包括「`>` 壞成 `false` 仍印門檻句」的對照。
  - `t_choice_infect_hint_lines` 的 `ror` 前綴放寬成相等句,仍釘住提示與觀測行的順序。
- **pitfalls manifest:**
  - 清單全是 ruff 的既有告警。
  - 落在新增行範圍內的只有 `scripts/lumos:80385`(RUF002,en dash),它是 `_impact_mark_home` 既有的 docstring,不是新增行。
  - 測試檔裡的 `scripts/test_lumos.py:73524`(F401)與 `173938`(RUF059)也都是既有行。
  - 沒有新增行造成的告警,也沒有併發類題目。

## 圖譜固定席

- **`Systems/bound-tests-gate`**(★INVARIANT★):不影響。no-contract 屬於「無固定席或沒綁 → 不擋但寫帳」那一類,推送閘的阻擋條件仍只認 `red`、`unfilterable`。新增的 PITFALL 行有綁測試 `t_bound_tests_no_contract_vs_no_pins`。
- **`Systems/lumos-cli-read`**(search 排除 superseded):不影響,這份 diff 沒碰 search。
- **`Systems/guard-kill`**(rc 優先序、`--json` 純度):不影響,沒動 guard kill。
- **`Systems/測試假綠形態`**(翻紅釘要配前置斷言):新測試符合。no-contract 與 no-pins 那組,第一格先斷言有印出對應那句才斷言沒有另一句,輸出為空不會假綠;兩格都用真的 `bound-tests` 指令與 `_bound_tests_for_diff` 的 payload 路徑跑過。
- **`Systems/design-loop`、`Systems/lumos-cli-lifecycle`**:不影響,沒碰處置閘與 re-inject。
- **`Systems/pitfalls-code-loop`**(★RISK★)、**`Issues/code-loop守衛main-direct盲區`**:不影響。
- **其他只列名的節點**:改到的是選擇點提示文字、impact 人讀輸出、bound-tests 的零覆蓋說明,不碰它們宣稱的行為。

總結:整份最高等級 minor
