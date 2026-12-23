severity: minor

兩條發現都是 minor、不擋,看過的範圍內沒有可直接利用的洞。補讀之後沒有新增發現,F2 多補了兩項依據。兩條都是原本就有、上輪沒查到的,其中 F1 因修補多走到一條路。

## F1 竄改提醒裡的還原指令沒清控制字元,修補後掛鉤還會轉印它
severity: minor
blocking: 否
引句:「out.append(f"    git checkout {a[:12]} -- " + (" ".join(_sh_quote(p) for p in back)」
依據:同一個函式裡,說明行的路徑有過 `_out_clean`,指令行只過 `_sh_quote`。引號擋得住 shell 插值,擋不住換行與 ESC。`t_lsplit_tamper_visible` 與 `t_lsplit_damaged_told` 只用正常路徑,測不到這個情況。

攻擊路徑:
- **誰**:能讓提交進到比對起點(遠端主線)的協作者。
- **從哪**:`docs/.ledger/<帳名>/` 底下的巢狀資料夾名。比對清單只驗最後一段檔名合不合格。
- **送什麼**:資料夾名含換行、一句給 AI 的話和 `ESC[8m`,裡面放一個檔名合格的分段,之後某次改動把它刪掉。
- **拿到什麼**:`code-loop check` 與 `ledger check` 的輸出多出任意行和終端控制碼,AI 會讀到。

重現:臨時 repo 兩個提交(先加再刪),跑 `ledger check --diff HEAD~1..HEAD --repo .`,再用各版掛鉤的 `_cl_ok_forward_re` 過濾。
- **修前(60dbe1b59)**:指令行原樣印出換行與 ESC。過濾後指令行被濾掉,但注入行若含「提醒」二字,本來就會穿過。
- **修後(cc2060a93)**:原始輸出同修前。過濾後指令行的第一行現在也會轉印。

這需要先把怪檔名併進主線、再刪掉,屬多步偽造,所以列 minor。修法:清單裡有控制字元的路徑時,指令改印整個 `docs/.ledger`。

歸因:有證據的原有漏查(轉印那一步是修補新增的)。

## F2 ⚠ git 問不出索引、分段資料夾又整個不在磁碟時,入口照樣放行(推論)
severity: minor
blocking: 否
引句:「if book._index_names() is None and os.path.lexists(book.base):」
依據:
- `git ls-files` 沒答出來,而且 `docs/.ledger` 不在磁碟時,`_ledgers_damage` 回 None。舊帳裡的說明行明明顯示啟用過(`_has_mark()` 為 True),這一問沒有用到它,接著的閘只讀到舊帳。
- 計劃筆記寫的是「git 沒答出來(逾時、出錯)時,啟用過的專案在會放行的入口也擋」,這個情況不符。
- 測試 `t_lsplit_hints_point_to_segment` 裡「問不到 git」那一段,只測了資料夾還在的情況。

攻擊路徑填不完整:需要「部分簽出排除了 `docs/.ledger`」加上「只有 `ls-files` 這一步失敗或超過 20 秒」同時發生。我找不到照常操作一步就走到的方式,所以標推論。

重現:臨時 clone 刪掉 `docs/.ledger`,把 `_ledger_index` 換成回 None。
- **修前**:`damage= None canary_mark= True`
- **修後**:`damage= None canary_mark= True`

修法:條件改成「資料夾在,或任一本舊帳有說明行」。

歸因:有證據的原有漏查。

## 逐類結果
- **①提示注入**:除 F1 外,已看,無。
  - `FORMAT` 的內容不再回顯:修前訊息印「格式(9)」,修後印「第 9 版」,非數字內容只說「不是版本號」。
  - `_ledger_new_note` 只列檔名合格的分段。
  - 補讀的筆記與手冊新增內容裡,沒有看到夾帶給 AI 的越權指示。
- **②讀寫與執行越界**:已看,無。
  - `FORMAT` 改用不跟捷徑的開法,只讀 64 位元組。
  - `ledger cat` 往上找子資料夾時限在 repo 根內,舊帳仍做捷徑檢查。
  - 治理腳本呼叫的是自己旁邊的 `scripts/lumos`,不是目標 repo 的。
  - 新測試的 `shell=True` 跑的是工具在臨時 repo 印出的指令,或固定指令;清理只刪 `mkdtemp` 建的目錄。
  - 沒有看到真密鑰或信箱,只有測試用的假帳密 `hunter2@example.invalid`。
- **③非刻意繞過**:除 F2 外沒有找到。

順帶一提(不列發現):
- 手冊與計劃教人把帳倒到固定的 `/tmp/canary.jsonl`、`/tmp/<帳名>.jsonl`。同機兩個會談同時照做會互相蓋掉。回退步驟會拿它蓋回舊帳,照做前宜改用自己的暫存目錄。
- 計劃寫分段「硬連結不讀不寫」,但一般讀取路徑沒檢查硬連結。git 簽不出硬連結,只有刻意手做才會出現。

## 核對三問
**① 原問題的修復效果有何行為證據?**
- 在「格式版本不認得」和「索引有而磁碟少一個分段」兩種壞法下,跑了掛鉤會叫的 13 種指令。`code-loop check`、`spec-gate --push-check`、`anchor verify` 修前修後都回 1。
- 整個 `docs/.ledger` 刪掉時,`ledger cat canary` 修前修後都回 2。這幾項沒有修前修後的離開碼差異,不能當成修復證據。
- 看得到差異的只有 `FORMAT` 回顯,和掛鉤多轉印指令行。
- `code-loop skip` 加擋、`merged()` 改丟例外,我只讀了程式與測試,沒有實跑。
- 我沒有跑任何單元測試。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 上述 13 種指令在兩種壞法下,修前修後離開碼一致。沒有看到原本擋下(1)的變成掛鉤會放行的 2。
- `_cli` 新接 `_LedgerDamaged` 回 2,在這批指令裡沒有改變任何一道的結果。
- `code-loop check --security-only` 在帳壞時兩版都回 0。這個 repo 沒有登記資安護欄,所以沒驗到有登記時的行為。
- 自主迴圈的週彙總遇到讀帳失敗會記「算不出來」,不會當成零筆。

**③ 同一案例修前修後結果?** 見 F1、F2。

## 固定席筆記
| 節點 | 這份改動會不會破壞它 |
|---|---|
| Issues/code-loop守衛main-direct盲區 | 不會。掛鉤只多一段轉印樣式,沒改何時呼叫守衛。 |
| Systems/autonomous-iteration-loop | 不會。讀帳失敗改成明講,不再當零筆。 |
| Systems/bound-tests-gate | 不會。合約測試逐支真跑的路徑沒動,只在前面多了帳壞即擋。 |
| Systems/lumos-cli-read | 不會。search 排除 superseded 的濾網沒動。 |
| Systems/guard-kill | 不會。rc 優先序沒動,帳本警告走標準錯誤,不汙染 `--json` 的單行輸出。 |
| Systems/測試假綠形態 | 讀到的新測試沒有看到破壞它的地方;我沒有做翻紅實驗,前置斷言有沒有效沒驗。 |
| Systems/cross-family-audit | 不會。相關腳本只換了讀帳方式。 |
| Systems/pitfalls-code-loop | 不會。分級邏輯沒動。 |

超出上限只列名的節點不答。新增行裡沒有 `residual-ask` 紀錄,只有手冊文字提到指令名,所以沒有要逐條回答的殘留。

## 覆蓋範圍與限制
實際讀到的:
- **測試檔**:`test_autonomous_loop.py` 與 `test_lumos.py` 的凍結 patch 區段整段讀完(含上下文)。
- **圖譜筆記、`ARCHITECTURE.md`、技能手冊**:新增行都讀了。整段改寫的長行只看了跟原文不同的片段,沒改到的原文沒重讀。
- **治理腳本、`.gitattributes`、`FORMAT`、掛鉤**:新增行讀了。
- **`scripts/lumos`**:帳本區本體讀現行程式;其他區段讀了新增的非註解行;修補差異的主要區塊另外讀過。

沒讀到的:
- `scripts/lumos` 帳本區以外的純註解行,以及被刪除的行,沒有逐行讀。
- 帳本資料檔(`docs/.*-log.jsonl` 與 `docs/.ledger/` 底下的紀錄,patch 第 65–251 行)沒有逐行讀,只掃過密鑰和信箱。
- `verdict.json` 的長行只看到前約 230 字。
- 其他檔沒改到的上下文行,沒有全部讀。

臨時目錄 `/tmp/lumos-seat-work/code-帳本拆成分段檔/資安-sonnet` 已刪,repo 沒有改動。

模型 ID:claude-sonnet-5-6
