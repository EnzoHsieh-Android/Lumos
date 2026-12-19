severity: clean

本輪零 finding。四處待驗行為都有「修前或修後改壞照樣紅」的證據。改壞測試只在複製品 `/tmp/lumos-seat-work/.../測試與筆記-sonnet/repo`(checkout `f0abd4dd0`)裡做,每次改前清 `__pycache__`、改後還原。複製品與整個臨時目錄已用指定的字面指令刪除。我沒有檢查派工詞最後那個 `.warming` 鎖,它是機器附加的參考資料,我照派工詞審查。

## 修補四處的配對案例

修前版 `69e6abbe7` 我沒有另外跑。依 `r2-repair.patch` 的差異,修前行為分別是:摘錄只有一段、有印過就一律「摘錄同上」;綠或紅那句後面多印一行「另有 N 支沒跑」;選擇點 N 直接用全部 mutant 行數;最後幾行只用 `_ANSI_RE` 剝色碼。「修前紅」因此都不是實跑所得,下面各案例的修前欄寫的是差異推導。修後綠與改壞後紅都是我實跑的。

| # | claim | input | expected | before(差異推導) | after / 改壞 | comparison |
|---|---|---|---|---|---|---|
| 1 | 兩支不同測試的壞基準各印自己的摘錄,只有一字不差的列印「摘錄同上」 | 三條配方:兩列守 TestLimitFive(摘錄相同)、一列守 TestLimitPositive(摘錄不同) | 前者第二列「摘錄同上」,後者印全文,終端「摘錄同上」恰 1 次 | 修前測試只有一段摘錄,「有印過就一律摘錄同上」也會綠 | 修後 12 passed。改壞 A1(`if r["fail_excerpt"] in _shown_ex` 換成 `if _shown_ex`)翻紅 2 條:Positive 那列誤印「摘錄同上」、計數條 | 測試鎖得住逐列比對 |
| 2 | 綠或紅那句已含「另有 N 支沒跑」時只講一次 | `say_bound` 餵 green 與 red,reason 照 `_bound_tests_check` 真實組法接了「;另有 2 支沒跑——…」 | `txt.count(...) == 1` | 修前 `_cl_say_bound_extra` 會再印一行(差異可見),同一句出現兩遍 | 修後 15 passed。改壞 C1(在 `_cl_say_bound_mods` 後補印另有 N 支沒跑)green 與 red 兩條都翻紅 | 有效 |
| 3 | 選擇點放行那句的 N 不含沒抽中的存活行 | 3 行(mutant、not_unique、no_mutant),`_choice_push_judge` 回 unpicked 1 行 | 「要處置的 1 行都有處置」,且沒有「2 行」 | 修前 `_n` 是 2(沒扣 unpicked) | 修後綠。改壞 D1(拿掉 `- len(unpicked)`)翻紅 1 條,D2(改減 `len(by)`)翻紅 2 條 | 有效 |
| 4 | 「跑不出結果」說明最後幾行連游標與清行碼一起剝 | tail 含 `\x1b[2K\x1b[1G` 與 `\x1b[31m` | 不留 `[2K`、`[1G`、`\u001b`,文字還在 | 修前只剝 `m` 結尾的色碼,清行與游標碼留成跳脫字樣 | 修後 30 passed。改壞 A2(換回 `_ANSI_RE`)翻紅,輸出看得到 `\u001b[2K\u001b[1G` | 有效 |

## 三問

**1. 原問題的修復效果有何行為證據?**
四處的證據見上表。每處都有一個修後綠、改壞即紅的配對案例。修前紅欄只是差異推導,沒有實跑修前版。

**2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
以下只是我讀碼、核對測試後的判斷,不是各自實跑:
- `cmd_bound_tests` 手動路徑(`scripts/lumos:93118`、`93135`)印的是另一條「另外/另有 N 支沒跑」,綠時不印 reason,所以沒有重複。
- `unfilterable` 狀態的 reason 也接了 `_nc_note`,沒有被這次修補影響。
- `_cl_say_bound_extra` 已刪,筆記與 `scripts` 裡都查無殘留引用。
- 選擇點的 `unpicked` 都出自 `survivors`(status 為 mutant),扣減口徑自洽。
- `_SS_ANSI_RE` 是既有的、也被 `_kill_fail_why` 使用的同一套正則。

**3. 新發現的同一案例在修前、修後各是什麼結果?**
沒有新發現,所以不適用。

## 本席鏡頭逐項

- **(a) 改壞測試殺傷力**:上面 D1、D2、A1、A2、C1 五個改壞全部翻紅。
- **(b) 改過的舊測試有沒有放掉要守的行為**:
  - 本輪改過的 `t_guard_kill_abort_prints_excerpt` 反而加嚴:原本的「同一段只印一次」仍在,另外加了「不同段不被吞」。
  - `t_push_gates_say_one_line_each` 的部分延後案例,改成用真實 reason 組法,同樣是加嚴。
- **(c) 筆記對得上程式**:
  - 筆記裡提到的 `_cl_say_lint_quiet`、`_bound_log_fit`、`_bound_mc_unproven`、`_cl_say_bound_quiet`、`_cl_say_bound_mods`、`_kill_fail_why`、`_choice_base_red_why`、`_BOUND_QUIET_REASONS` 都存在。
  - 計劃範圍 7 與實作紀錄第 12 條,以及 `bound-tests-gate.md`、`guard-kill.md` 的新句子,都跟 `scripts/lumos` 現行行為一致。
  - 掛鉤轉印樣式含「新增告警閘」(`scripts/hooks/pre-push:36`)。
  - 軟點:`Issues/多模組實跑看到的手冊缺口與推送輸出.md` 第 10 點寫「與部分延後時印一行」,實際是綠或紅那句自己帶了,措辭略舊但不會讓人做錯,不報。
- **(d) 條款綁的測試**:計劃 S1 到 S7 綁的七個測試名都存在,且各測它那條條款。S8 是 manual。

## manifest

落在這次改動行上只有一筆:`scripts/test_lumos.py:195533` RUF059(`ctl` 解包後沒用)。這是機械檢查已查過的類別,不報。

## 未驗範圍

- 修前版沒有實跑。
- 沒跑全套,只跑了 `t_guard_kill_abort_prints_excerpt`、`t_push_gates_say_one_line_each`、`t_run_no_result_gradle` 三個 `-k` 子集,另外在複製品裡跑了上面五個改壞。
- `t_choice_kill_base_red_why_each_group` 與 `t_bound_tests_report_module_cmd`、`t_bound_tests_red_why_excerpt`、`t_bound_tests_module_table_error_says_truth` 只讀了碼,沒有改壞;`_MCN_EXPECT_*` 期望值的更新只核對了與計劃範圍 4 的描述一致。
- `_choice_push_judge` 在 `t_push_gates_say_one_line_each` 裡是替身,真實的「抽中與沒抽中」分流沒有被這支測試走過。

總結:本報告最高嚴重度 clean
