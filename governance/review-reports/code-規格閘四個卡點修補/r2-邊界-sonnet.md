severity: minor

## E1 擋下理由混雜時,印出的「先建節點」重下指令照貼仍會再被擋
severity: minor
blocking: 否
file: `scripts/lumos:36361+(_cmd_new_code_blocked)`

失敗場景:
1. 輸入 `lumos new system E2 --code nope.py --code src/ --code SRC/A.PY --code <絕對路徑>/nope.py`。nope.py 是找不到,其餘是目錄、大小寫不符、絕對路徑。
2. 程式印出全部理由,再印「先建節點:」和一行重下指令。重下指令只拿掉找不到的 `nope.py`,`--code=src/`、`--code=SRC/A.PY`、絕對路徑都照留。
3. 照貼那一行會再得到 rc 2,換成目錄等理由的擋下訊息。
4. 這是函式 docstring 寫明的設計(「其他理由的照留,讓人看得到還要改哪支」)。但「先建節點:」後面接的是一行看起來能直接跑的指令,與只有「找不到」時那一行能直接跑不一致。
5. 風險很低:使用者已看到全部理由,再被擋一次只多繞一步,所以只標 minor。

歸因:未判定。這比較像修補引入的差異,但風險不大。
- 修前 `2431062dd` 跑同一輸入,先遇到目錄就 rc 2,只印目錄那一條,沒有重下指令。
- 修後 `e7db3e69c` 印出上述不可直接執行的重下指令。
- 命令:`python3.14 <版本> --vault kg new system E2 --code nope.py --code ./a/b.py --code a//b.py --code src/../src/a.py --code src/ --code 'src\a.py' --code=-dash.py --code 'src/sp ace.py' --code 中文.py --code SRC/A.PY --code <絕對路徑>/nope.py`。結果如上。
- 未驗:`--code` 拿掉找不到的之後,剩下的 `--code` 若全都有效,重下指令是否一定可跑。同一輪測了 `src/a.py` 配 `nope.py`(rc 0),`sp ace.py`、中文名、`-dash.py` 也都能照貼成功。

引句:「redo = ["lumos", "new", ntype, name] + [f"--code={c}" for c in code if c not in gone]」

## 已驗正向主張

**1. 重下指令改成 `--旗標=值` 後,值的各種寫法都能照貼重跑(修復有效)**
- 輸入:`new system N --code src/a.py --code nope.py --responsibility=<基底十字以上責任句>+<雜字>`。雜字依序為 `a=b`、空白、單引號、雙引號、`$HOME`、反斜線、中文、`-lead`、`--lead`、`;`、反引號、`!`、`*`。
- 預期:印出的重下指令用 `sh -c` 執行,rc 0,責任句原樣寫入。
- 修後結果:除換行外全部 rc 0 且原樣。
- 換行值:新舊版都是 rc 2,是原有的「責任範圍寫入後讀回不一致」,直接下指令也一樣。歸因為原有漏查,與本次修補無關。
- 修補核心:責任句**開頭**是 `-` 或 `--`。
  - 修前:rc 2,`argument --responsibility: expected one argument`。
  - 修後:rc 0。
  - 案例有 D1(`-` 開頭)與 D2(`--` 開頭),D3(開頭空白)新舊都 rc 0。
- 歸因:有證據的修復。
- 例外:責任句為空字串 `--responsibility=` 在兩版都先被 `_nodehome_resp_ok` 擋下(要至少 10 字),走不到重下指令。

**2. 同一支找不到給兩次、非常多支**
- 同一支 `nope.py` 給兩次,新舊都印兩條理由,重下指令一條。純噪音,不構成缺陷。
- 3000 支找不到的 `--code`:新舊都是 rc 2,耗時 1.2 秒,輸出長度相同,沒有效能退化。

**3. `append` 的先規格說明**
- 輸入:`Systems/SysA`、`Systems/SysA.md`、`SysA`、`Systems/中文節點`、帶尾空白的路徑、`' nope.py '`。
  - 結果:全部印「先規格」說明。
- 輸入:`Issues/Iss1` 的 `about_code nope.py`,以及 `src`(目錄)。
  - 結果:不印說明,符合預期。
- 新舊版輸出一致,所以這一段沒有回歸。
- 注意:修前 `2431062dd` 已含 append 這段,本輪修補沒改它的行為。

**4. 範圍 4**
- 靜態讀過:空殼回值提醒夾在第 3 步與第 4 步之間。「最後一行」仍指「換不出…改 plan_risk: high」那行。
- `_gate_event_or_warn` 只在 `greens` 分支內呼叫。
- `_dirty_non_bookkeeping` 已排除治理帳。
- 事件每次擋下都記一筆、不去重,測試 ⑤ 明寫這是設計。
- 未實跑 `t_sgfix_low_not_red_stub_value_hint`,因為派工詞只允許 `-k` 子集,我也沒建規格閘的真實案例。這部分只有靜態證據。

## 三問
1. **原問題的修復效果**:有行為證據。責任句開頭為 `-` 或 `--` 時,重下指令在修前會被 argparse 當成旗標而 rc 2,修後 rc 0(D1、D2)。找不到混目錄、大小寫、絕對路徑時,修後會一次講完各支理由,修前只講最先遇到的那種。
2. **修補處的正常、錯誤與相鄰路徑**:正常路徑(只有找不到、值含 `=`、空白、引號、`$`、反斜線、中文)都 rc 0。錯誤路徑(目錄、圖譜資料夾、大小寫、絕對路徑)仍不印先規格那句。事故節點(`issue`)不接那句。唯一的小落差是 E1。
3. **新發現同一案例在修前、修後的結果**:E1 的修前是只印第一個擋下理由、沒有重下指令;修後是理由全印、重下指令照貼仍 rc 2。

## 固定席判定
- 這輪的修補差異只動 `scripts/lumos` 的 `new --code` 重下指令與測試,未碰下列固定席的合約內容。
- `lumos-cli-read` 的 search 不排除 stale、`guard-kill` 的 rc 優先序與 `--json` stdout、`測試假綠形態`、`bound-tests-gate`、`lumos-cli-lifecycle`、`design-loop` 的處置閘第五步:判不影響,也沒有實跑。
- 這些固定席的 stdout 與 rc 行為沒有被修補碰到,該判斷只靠靜態閱讀得出。
- `pitfalls-code-loop`、`loop-convergence-recording`:牽連檔是 `scripts/lumos`,本輪沒有重派席的跡象,判不影響。
- 範圍 2、3 刻意不實作,未列為缺陷。
- 臨時目錄已用派工詞給的整行字面指令刪除,只刪我自己那一層。

最嚴重 severity:minor;blocking 共 0 條
