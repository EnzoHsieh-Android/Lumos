severity: minor

## Findings

### 1. 單引號內「反斜線緊接佔位符」的 preserve 行為沒有測試守住
severity: minor
blocking: no
file: `scripts/lumos:29997`(`_posix_fill_in_quote_context` 內 `if c == "\\" and state != "'" and i + 1 < n:`)
引句:「if c == "\\" and state != "'" and i + 1 < n:」

失敗場景:把 `state != "'"` 拿掉,`'\{method}'` 搭配名字 `a b` 會輸出 `'\\a b'`。單引號內反斜線本來是字面,所以正確結果是一個反斜線,這樣改會變兩個。
- 單引號內的 `\'` 也會被當成跳脫,吃掉結尾引號,引號狀態判錯。
- 我把改壞版放在 scratch 複本跑 `-k t_run_cmd_method_inside_template_quotes`,結果 `24 passed, 0 failed`,測試照綠。
- 測試 ⑥ 的四個樣板只涵蓋引號外與雙引號內,沒有單引號內。案例表 G2 的 preserve「單引號內反斜線緊接佔位符」也沒有對應測試。
- 這是 minor:沒有 `\{method}` 寫在單引號內的真實樣板。
- 歸因:有證據的原有漏查。這個分支和它的測試缺口都是這次新增,不是修復造成的回歸。

證據:
- claim:單引號內反斜線不特別處理。
- input:`printf '%s\0' '\{method}'`,名字 `a b`。
- expected:一個參數 `\a b`。
- case_source:`/tmp/r3-cases.md` 的 G2 preserve。
- before(2b2d582d3):展開成 `'\a b'`,參數 `\a b`。
- after(35ce92aab):同上,參數 `\a b`。
- 改壞後測試仍綠:見上方 scratch 變異結果。
- comparison:修前與修後相同,preserve 成立;只是沒有測試守它。

## 原本三問的回答

**① 原問題的修復行為證據**

這次修復的是 `\{method}` 與 `"\{method}"` 兩個案例。我用真的 `/bin/sh -c` 實跑,修前版 2b2d582d3 與修後版 35ce92aab 對照。

| 案例 | 修前 | 修後 |
|---|---|---|
| input `printf '%s\0' \{method}`,名字 `a b` | 展開成 `\'a b'`,sh 報 `unexpected EOF`,rc=2 | 展開成 `\\'a b'`,rc=0,參數 `\a b` |
| input `printf '%s\0' "\{method}"`,名字 `"\|` | 展開成 `"\\"\|"`,sh 報 `unexpected EOF`,rc=2 | rc=0,參數 `\"\|` |

- 歸因:有證據的修復,兩個案例修前紅、修後綠。
- 前一輪「含空白名字落到引號外」的修復,我另外用隨機樣板模糊測試確認。
- 模糊測試:隨機組合 `' " \ 空白 a * {method} {python} x`,在 `/bin/sh` 切出的參數與預期比對。
- 名字取 `a b`、`it's`、`q"d`、`\`、`\'`、`$HOME`、`` `id` ``、`x y\`;{python} 路徑取含空白、單引號、雙引號、反斜線、`$` 的值。
- 範圍:排除樣板裡 `\` 直接接佔位符的情形,那是刻意改成字面反斜線。排除後 3581 組合法樣板,0 筆不符。
- 另外照樣實跑的案例:`\\{method}`、`"\\{method}"`、`'\\{method}'`、`\\\{method}`、`\{python} {method}`,結果都符合設計(反斜線字面、值照引號狀態跳脫)。
- 未涵蓋:樣板內有 `$(...)`、`$'...'`、反引號命令替換、註解等巢狀引號語境。掃描器不處理這些,模糊測試與案例也沒涵蓋;沒有現行樣板用到,所以不列 finding。

**② 修補處的正常、錯誤與相鄰呼叫路徑**

- 預設樣板 `{python} -m pytest -k {method}`:修前修後輸出逐字相同(實跑)。
- 名字沒有空白或特殊字元時,輸出不變。
- `method=None` 時 `{method}` 原樣保留。
- `sys.executable == ""` 時退回 `python3`。
- Windows:`_IS_WIN` 分支仍走 `_cmd_arg_quote`,`t_run_cmd_windows_quoting` 通過。
- 合併指令(`_choice_merge_cmd`)與覆蓋、合批編譯指令的分段展開:
  - 這幾條路徑把 `seg`、`head`、`tail` 各自交給 `_run_cmd_expand`,引號狀態每段從頭算。
  - `_choice_merge_shape` 已擋掉含奇數個單引號或雙引號的 `seg`。
  - 我找不到會讓跨段引號狀態判錯的現行樣板。
- 展開結果當字典鍵或比對鍵的地方,也就是 baselines 與 `cmd_of`:
  - `scripts/lumos:30900`、`32420`、`32466`、`32626`、`32753`、`32902`、`32967`、`85638`、`85873` 全部經同一個 `_run_cmd_expand`,沒有另一處獨立展開。
  - baselines 只存在記憶體,沒有帳上舊指令字串當比對鍵。
  - 兩側一致。
- 全 repo 沒有別的地方自己 `.replace("{method}"`。
- 子集測試全綠(`--serial`):
  - `-k t_run_cmd`:33 passed。
  - `-k t_test_run_cmd_uses_running_python`:3 passed。
  - `-k choice_merge`:5 passed。
  - `-k t_run_cmd_method_inside_template_quotes`:24 passed(改壞版的同一個子集結果見上方 finding)。

**③ 新發現在修前、修後的結果**

- 唯一發現是上面的 #1。程式行為修前修後相同,缺口是測試沒守,不是程式變壞。
- 先後代換:先把 `{python}` 展開,再掃 `{method}`。
  - 展開出來的值(含雙反斜線或引號跳脫)在 `shlex.quote` 與雙引號跳脫下引號平衡,不會改變後面掃描的狀態。
  - 模糊測試的組合裡有同時出現兩個佔位符的樣板,0 筆不符。

## 圖譜鏡頭

- 固定席的合約 `guard-kill`、`bound-tests-gate`、`lumos-cli-read`、`lumos-cli-lifecycle`、`測試假綠形態`、`design-loop`,以及 RISK 的 `pitfalls-code-loop`、`loop-convergence-recording`:都不影響。
  - 理由:diff 只改 `_run_cmd_expand` 的引號跳脫。
  - 綁定測試與 rc 優先序、JSON 純度、search、re-inject 等合約沒有交集。
- `bound-tests-gate` 的兩處敘述改動:與程式一致。
  - 一處說 POSIX 照引號狀態跳脫、Windows 用 list2cmdline。
  - 一處說 `ident` 與 `plain` 只加引號,POSIX 上照引號狀態。
- `test-profile-multiplatform` 的新 PITFALL:敘述與程式一致。
  - 各欄位齊全:`出處`、`根因`、`修法`、`test`。
  - `[test:t_run_cmd_method_inside_template_quotes]` 對得到函式。
- Verification 紀錄的敘述(「一條規則涵蓋逐支、合併指令與合約測試閘」「沒空白的名字結果逐字不變」「`--tests '*'{method}` 繞過後重跑」):與程式行為沒有矛盾。
- 殘留:diff 沒有改 `governance/residual-index.json`,也沒有新增 residual-ask 列。

## 零 blocker 與 major 的已驗範圍

已驗的主張都附上面的實跑證據:修復案例、preserve 案例、預設樣板、Windows、合併與展開鍵一致。

未驗:
- `$(...)`、`$'...'`、反引號、註解等語境。
- 跨段分割時,引號狀態橫跨 head 與 tail 的樣板。

總結:本報告最高嚴重度 minor
