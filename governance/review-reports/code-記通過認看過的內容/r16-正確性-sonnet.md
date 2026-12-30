severity: minor

這份改動的程式部分沒有找到會做出錯行為的問題。兩條發現都是筆記說法不夠準,都不擋推送。

## F1

severity: minor
blocking: 否

引句:「[觸發:新增 namedtuple 之類的輔助類別並在測試裡呼叫]」

依據:file: `scripts/test_lumos.py:66`(另有下方 repro)

位置是 `docs/lumos-toolchain-knowledge/Issues/挑文件子集讀類別原始碼的小缺口.md:15`。

挑輔助函式的正規式只認「小寫字母開頭」或「底線加小寫開頭」的呼叫名。
照慣例命名的 namedtuple(像 `Point(`)和測試裡的 `_Made(` 根本不會進 `_helper_sources_in`,所以不會觸發筆記說的當掉。

repro: `python3.14 -c 'import re;print(re.findall(r"\b(_?[a-z][a-z0-9_]*)\s*\(","Point(1) _Made() row(2)"))'`
輸出:`['row']`

失敗情境:之後的人照這條觸發條件判斷風險,會以為任何 namedtuple 都會踩到,或照著寫重現卻重現不出來。建議補一句「呼叫名是小寫開頭時」。

## F2

severity: minor
blocking: 否

引句:「主線在上次看過之後又往前走時,增量材料的左邊是臨時合出來的內容,沒有提交編號可以填」

依據:file: `scripts/review_cover.py:191`

位置是 `docs/lumos-toolchain-knowledge/Systems/證據包.md:53`。

`Tree.expected` 只在某個分岔點**還不是**上次看過那版的祖先時,才臨時合出左邊(第 192 行是祖先就 `continue`)。
只有主線往前走、這條分支沒把主線併進來(也沒 rebase)時,分岔點不動,左邊就是上次看過的提交本身,有編號可以填。

失敗情境:讀的人以為主線一動就沒有編號可用。實際照做沒有影響,因為結論是固定從分岔點算。建議改成「分支在上次看過之後又併進主線時」。

## 必答四題

**① `_class_source` 兩種新處理會不會把該找到的類別也跳過?**
- 實際上不會。真正定義類別的那支檔已經被執行過,從類別那一行起切得出來,不會進 `except`。
- 沒有行號的只有當場組出來的類別,本來就沒有原始碼可讀。
- 如果真的丟了 `OSError`,`_helper_sources_in` 會記成空字串,**確實是安靜少挑**。
- 現有類別有測試守著:`t_docs_suite_class_source` 對總檔與分檔裡每個頂層類別,用語法樹逐字比對。我把切塊改成一律丟錯,這支會紅。

**② 造當掉現場那支測試算得對嗎?日後會不會安靜失效?**
- 算得對。目前 `def _suite_text` 在第 458 行、類別在第 1133 行,補完後第 1133 行正好是長字串的結尾引號。
- 檔案變動後不會安靜失效:
  - 只要現場沒造成,「★對照★ 舊寫法真的會當」那條就會紅。例如類別搬到第 459 行以前,補的行數變成負數,等於沒補。
  - `def _suite_text` 或 `class _guard_hang` 這兩個定位點不見,會直接丟例外。
  - 前一段「負數行數」是我讀程式推的,沒實跑。
- 這支守的是「退回標準庫 `getsource`」。單拿掉 `try/except` 它照綠,那一項由 `t_docs_suite_class_source` 守。

**③ 多認 git 版本那一句有沒有放寬?**
- 沒有。比對的仍是完整參數 `git -C <專案> version`,帶 `--json` 時集合裡不含它。
- 別的 git 呼叫照樣會讓測試紅。
- `_enforcement_git_line` 只叫 `_git_version`(跑 `git version`),判定模組從工具自己的目錄載入,不讀專案內容。
- 比對用 `set`,所以同一句問兩次不會被抓到;原本的提交編號查詢也是這樣。

**④ 凍結指令的說明跟實際行為合嗎?**
- 合。它凍的是 HEAD;`--from` 只凍那之後多出來的改動;材料第一行寫著 `from=`、`head=`,供記通過時認版本。

## 實跑紀錄

全部在 `/tmp` 的共享複本跑,只跑 `-k` 子集,做完已刪掉我那一層,原工作目錄 `git status` 乾淨。

| 指令 | 結果 |
|---|---|
| `-k t_docs_suite_class_source` | 6 passed |
| `-k t_docs_suite_list_survives_line_shift` | 4 passed |
| `-k t_newproj_table` | 30 passed |
| `-k help` | 79 passed |

改壞驗證:

| 改壞方式 | 變紅的測試 |
|---|---|
| 拿掉 `try/except` | `t_docs_suite_class_source` |
| 拿掉沒有行號的檢查 | `t_docs_suite_class_source` |
| 退回 `inspect.getsource` | 兩支都紅 |
| 切塊一律丟錯 | `t_docs_suite_class_source` |

證據包與圖譜鏡頭:跟這份材料有關的沒有新問題,其餘前輪已答。