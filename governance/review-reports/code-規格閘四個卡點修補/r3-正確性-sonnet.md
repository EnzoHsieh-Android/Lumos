severity: minor

產品碼這次沒找到會做出錯行為的洞。找到兩個測試覆蓋面的缺口,各用一個改壞版本證明測試抓不到,所以記為 minor。

## C1 ⑤f 用 `shlex.split` 驗引號,看不出 `$` 與反引號會不會被 shell 展開
severity: minor
blocking: 否
file: `scripts/test_lumos.py`(⑤f,diff hunk `@@ -162641,20 +162643,34 @@`);產品碼在 `scripts/lumos:_cmd_new_code_blocked` 最後一行 `_sh_quote`
失敗場景:
1. 把重下指令那行的 `_sh_quote(str(x))` 改成「有特殊字元就包雙引號、只跳脫 `"` 與 `\`」。
2. 輸入是 ⑤f 的值:`owns fee rules, not UI "layout" $HOME \`x\``。印出來的是 `"owns ... $HOME \`x\`"`。
3. `shlex.split` 不展開 `$` 與反引號,所以切開後值原樣、重跑 rc 0,⑤f 照綠。
4. 真的貼進 shell 時,`$HOME` 被展開成 /Users/enzo,反引號會執行指令。我用 `sh -c` 實測,得到 `... "layout" /Users/enzo X`。
5. 計劃與測試名稱都宣稱守 `$` 與反引號,這個測試做不到。
歸因:有證據的原有漏查。這個測試是修補輪新加的,守的是修補後才有的行為,不能算修補引入的回歸。
兩版證據:
- 修後 9a1d01e 原碼跑 `python3.14 scripts/test_lumos.py -k t_sgfix_new_code_missing_teaches_order`,19 passed、0 failed。
- 上述改壞版本跑同一條命令:19 passed、0 failed。
- 我另試過把所有 token 都包雙引號的版本,會連 `lumos` 一起包起來。它讓 ③、⑤、⑤b、⑤c、⑤e、⑤d2、⑤f 全紅,所以「拿掉引號」與「部分欄位引號」類的改壞測得到,抓不到的只有 `$` 與反引號這一類。
- 修前 e7db3e6 沒有 ⑤f,無對照。
引句:「check("⑤f 節點名、路徑、--responsibility 含空白與引號、$、反引號:照 shell 規則切開重下指令重跑 → rc 0、三者原樣",」

## C2 「改好後再建節點」那句的測試只覆蓋「其他理由=目錄」一種
severity: minor
blocking: 否
file: `scripts/test_lumos.py`(⑤d2,diff hunk `@@ -162641,20 +162643,34 @@`);判法在 `scripts/lumos:_cmd_new_code_blocked` 的 `lead = ...`
失敗場景:
1. 把判法 `any(k != "missing" ...)` 改成 `any(k == "dir" ...)`。
2. 輸入 `--code app/F.kt --code SRC/A.PY`(大小寫不符),或混絕對路徑、`../z.py`:重下指令仍帶著會被擋的那支。
3. 前一句卻回到「先建節點」,照貼又被擋,這正是 r2 要修的缺陷。
4. ⑤d2 只用目錄那一種,所以抓不到。
歸因:有證據的原有漏查。
兩版證據:
- 修後原碼:我手跑混 case、混絕對路徑、混 outside 三種,都正確印「上面其他被擋的 --code 改好後再建節點」。
- 改壞版本跑同一條測試命令:19 passed、0 failed。
- 修前 e7db3e6 沒有 `lead`,一律印「先建節點」。所以 ⑤d2 的修復效果成立,只是測試只守到一種理由。
引句:「lead = "上面其他被擋的 --code 改好後再建節點" if any(k != "missing" for _c, _e, k in bad) else "先建節點"」

## 三問
1. 原問題的修復效果:
   - claim:找不到混其他理由時,前一句改講「改好後再建」,重下指令只拿掉找不到的。
   - input:`--code app/F.kt --code src`、混絕對路徑、混 case、混 `../z.py`、一支找不到加兩種寫法的有效檔。
   - expected:有其他理由才印「改好」;只有找不到(含同一支給兩次、帶空白變體)印「先建節點」。
   - case_source:自補的探針,加上 ③c、⑤d2。
   - before/after:修前(e7db3e6)程式上一律印「先建節點」,我沒另外重跑修前;修後實測符合 expected。
   - attribution:判法出自 r3 修補,證據是上述修後實測與修補差異。
2. 修補處的正常、錯誤與相鄰呼叫路徑:
   - 事故節點:不印那句,維持 rc 2。
   - 純目錄:不印先規格那句。
   - 修後 append:系統節點找不到才印先規格那句,事故節點與沒有 type 的節點不印,以 `Systems/S1` 不帶 `.md` 寫法同樣成立。
   - 空白值:用 `  ` 呼叫 append,擋下「about_code 不能是空的」。
   - `cmd_new` 內部呼叫 append 時 `env.notes.get` 為 None,不影響流程。
   - 失敗會留下的指令:節點名以 `-` 開頭會被 argparse 當旗標,在 `new` 前就擋下,重下指令不會是新問題。
3. 新發現案例的前後結果:C1 與 C2 在修後都是測試通過(缺口),修前沒有對應測試,故無修前對照。

固定席判定:
- `Systems/lumos-cli-write` 的 WHY 已補,與程式一致。
- `Systems/測試假綠形態` ★INVARIANT★ 要求還原翻紅釘必須配前置斷言證明現場成立。⑤f 對 `$` 與反引號缺這種證明,對應 C1。
- 其餘固定席(lumos-cli-read、guard-kill、bound-tests-gate、lumos-cli-lifecycle、design-loop 等)與這次改動無牽連,未動讀取、rc 優先序、重注入或審材。
- 角色卡:沒附。

已驗範圍:`-k t_sgfix_new_code_missing_teaches_order` 19 項通過;new 多組合手跑;append 四種節點與值。
未驗範圍:全套測試、非 POSIX shell、單引號與換行的值、併發。

清理:已用編排者給的字面指令刪除我的臨時目錄;結果沒有列出我的那層,上層與別的席目錄仍在。

最嚴重 severity:minor;blocking 共 0 條
