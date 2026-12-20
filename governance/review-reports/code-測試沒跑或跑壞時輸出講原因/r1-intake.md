# r1 收貨紀錄(code-測試沒跑或跑壞時輸出講原因)

派工:三席(正確性-sonnet 審程式包、測試與筆記-sonnet 審測試與筆記包、架構對齊-sonnet 審程式包);凍結整份 `r1-snapshot.patch`(2869 行,sha256 bea6ad20e674b81539916f3e243d4a825162c389718e94c0a014369e8e43db0d),拆兩包另存。
派工時鏡頭快取先暖過;測試與筆記席回報圖譜鏡頭那一段算超時、沒附上固定席節點,它自己讀了 bound-tests-gate、guard-kill、規格閘、pitfalls-code-loop 四篇的改動判沒破壞合約;正確性席照派工詞沒補算。
測試與筆記席第一次交的報告最後一行寫成「max severity: major」,report-normalize 轉不了,退回該席只改那一行重交(內容、引句、等級不動),卷證存的是重交那份。

機械三道:三份 quote-check 全錨定;refcheck 全 ok;seat-check 三份各 1 筆 unreported(報告沒寫出材料檔名,只觀測不擋)。

## 發現與重現

| id | 席 | 原報 | 一句 | 重現 | 採信 | 去向 |
|---|---|---|---|---|---|---|
| t1 | 測試與筆記-sonnet | major | guard kill 摘錄去重的測試只有一段摘錄,「印過任何一段就一律摘錄同上」照綠 | 自己在工作目錄把 `in _shown_ex` 改成 `if _shown_ex:` 跑舊版測試照綠(席位重現);補案例後同樣改壞 → 新斷言 2 條紅 HIT | 採信 | 折:測試加第二支測試的不同摘錄 |
| c1 | 正確性-sonnet | minor | 選擇點放行那句「要處置的 N 行都有處置」把回報上限沒抽中的存活行算進去 | 補案例(沒抽中 1 行)在修前紅:印「要處置的 2 行都有處置」HIT | 採信 | 折:N 扣掉沒抽中的行 |
| c2 | 正確性-sonnet | minor | code-loop check 部分延後時「另有 N 支沒跑」印兩遍(reason 已接 _nc_note) | 測試改成照真實 reason 形狀造,修前 green、red 兩條都紅 HIT | 採信 | 折:拿掉多印那一行與 _cl_say_bound_extra |
| a1 | 架構對齊-sonnet | minor | _run_no_result_why 最後 3 行只剝顏色碼,同函式另一段用完整去色碼 | 補案例:清行、游標碼在修前留成 \u001b 字樣,紅 HIT | 採信 | 折:改用 _SS_ANSI_RE |
| a2 | 架構對齊-sonnet | minor | 「另有 N 支沒跑」那句在 _cl_say_bound_extra 複製一份 | 同 c2(同一行) HIT | 採信 | 折:同 c2 一起拿掉 |

架構對齊席另標 ⚠(不是發現):_choice_base_red_why 逐組分段、放不下接「另有 N 組」是專案裡沒有前例的截法。判讀:需求是逐組各留一段原因,鄰居的硬截會讓整組消失,不另立第二種截長度工具(仍呼叫 _kill_fail_why 取每組那段);不列發現。

## 分組(依根因)

- 組 A 測試造的輸入不像真的(t1、c2):兩支測試都用手寫的簡化輸入,剛好碰不到被測的分支(t1 兩列摘錄一字不差、c2 的 reason 沒接真實那段「另有 N 支沒跑」)。同族掃過:本次新增 7 支測試裡手寫 reason 的只有 t_push_gates_say_one_line_each 那幾條(跳過、範圍算不出、整批延後那幾條本來就是工具自己組的那一句,形狀相同);其餘用真跑或 _bound_tests_check 產的結果。
- 組 B 放行說明的數字與原因(c1):沒抽中的存活行不算處置。
- 組 C 去色碼規則不一致(a1)。
- 組 D 同一句寫兩份(a2,與 c2 同一行)。

## 先查世界

(照實寫:這幾組修補很小,程式是先改的,查世界在改完之後補做;查到的沒推翻改法。)

- PRIOR-ART:組 C — 查「strip ANSI escape CSI cursor movement」:chalk 的 ansi-regex 與一個 Go 套件的說明都照 ECMA-48 整個 CSI 形狀比(參數位元組、中間位元組、結尾 @–~),只比 `[0-9;]*m` 會漏游標與清行;R cli 的 ansi_strip 把 SGR 與非 SGR 分開兩個開關。採用:改用專案既有、已照 CSI 形狀寫的 _SS_ANSI_RE,不另寫。來源 https://github.com/chalk/ansi-regex 、 https://pkg.go.dev/github.com/tstapler/stapler-squad/pkg/ansi 、 https://search.r-project.org/CRAN/refmans/cli/html/ansi_strip.html
- PRIOR-ART:組 A — 查 pytest 有沒有把多支測試一樣的錯誤收成一段:官方輸出文件只有 --tb=line/short/no 縮短、單一斷言內「Omitting N identical items」,沒有跨測試去重;所以「摘錄同上」是本專案自己的做法,測試要同時有一樣與不一樣兩種輸入才守得住。來源 https://docs.pytest.org/en/9.0.x/how-to/output.html
- 組 B、組 D:是本工具自己的計數與印字,沒有外部規格可查,不查(理由:回報上限的定義在計劃與論文 2.3 已有,這裡只改說明句的計數口徑)。

## 處置

全部 5 條折入,0 條放行、0 條駁回。改到的檔:scripts/lumos(c1、c2/a2、a1)、scripts/test_lumos.py(t1、c1、c2、a1 的案例)、計劃〈範圍〉7 與〈實作紀錄〉第 12 條、Systems/bound-tests-gate、Systems/guard-kill。
每處修法各自退回再跑:a1、c1 退回後新斷言紅;c2 在修前已紅、修後綠;t1 改壞後新斷言紅。
