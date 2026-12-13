severity: clean

本輪逐 hunk 走過,沒有 finding。

## 修補範圍與歸因
修前 `35ce92aab` 到修後 `21120bdf6` 只動四處。
- `scripts/lumos` 的 `_cmd_arg_quote`、`_run_cmd_expand`、`_posix_fill_in_quote_context` 三個說明字串。這幾處我只看到說明字串有改;可執行行逐字相同這點,我只讀了 repair patch 裡 scripts/lumos 的 hunk,沒另外 diff 兩個版本。
- `Systems/test-profile-multiplatform.md` 的 PITFALL 修法欄與新的 WHY 行。
- `scripts/test_lumos.py` 新增一個案例:單引號內 `\{method}`。
- 兩份帳本檔。

沒有 finding,所以沒有要歸因的項目。

## 已驗主張,各附證據

**主張 A(G1):單引號內反斜線緊接佔位符有測試守**
- case_source:r4-cases G1。
- input:`printf '%s\0' '\{method}'`,名字 `a b`。
- expected:一個參數 `\a b`。
- 修後實跑:`python3.14 scripts/test_lumos.py -k t_run_cmd` 結果 34 passed、0 failed。
- 變異實跑:把 `state != "'"` 拿掉後,同一輸入展開成 `'\\a b'`,/bin/sh 切出 `['\\\\a b']`(字面兩個反斜線),與期望 `\a b` 不同,新案例會翻紅。
- 修前:修前版沒有這個案例,所以修前無證據。這個案例是新守衛,不是修已知壞行為。

**主張 B(G2):`_run_cmd_expand` 說明的三條規則對得上程式**
- `_lint_csv_quoted_alone` 存在,在 `scripts/lumos:50138`,查的是 `{LINT_FILES_CSV}` 被一對引號單獨包住,與說明相符。
- 合併指令的 `--init-script` 在 `scripts/lumos:31268`,用 `_cmd_arg_quote`,與說明相符。
- `-PlumosCovManifest`、`-PlumosCovVariant` 在 `scripts/lumos:92399`,也用 `_cmd_arg_quote`,與說明相符。
- 列的呼叫點都存在:guard kill、合約測試閘本體、過濾探針、選擇點逐支與合併指令。
- Windows 那條對得上 `_IS_WIN` 分支。
- 說明沒寫到的一處:`_cmd_arg_quote` 自己的說明沒提 `-PlumosCov`,只是漏列,對行為沒有誤導。

**主張 C(G3):反斜線規則的說明與 PITFALL 修法欄跟程式一致**
- 我用 `/bin/sh` 實跑了 14 種輸入,結果都是預期的單一參數。
- 單引號、雙引號、未引號三種狀態下的 `\{method}`:未引號 `x\{method}` 得 `x\a b`;雙引號 `"\\{method}"` 得 `\a b`;`\\{method}` 得 `\a b`。
- 名字帶 `'`、`\`、`"`、`$`、反引號時,單引號和雙引號內都是單一參數。
- `{python}` 路徑自帶單引號或雙引號/`$` 時,後面再掃 `{method}` 的引號狀態沒被打亂,因為 shlex.quote 與雙引號跳脫的輸出自身是平衡的。
- 同一樣板兩個 `{method}`、`regex_tail` 過濾、空字串名字都得到單一參數。
- `sys.executable` 為空字串時退成 `python3`。

**主張 D(合併指令路徑):分段代換沒有引號狀態錯位**
- `_choice_merge_shape` 以空白切段,且要求前面緊接 `--tests `,並要求段內單雙引號成對。
- 所以 head、seg、tail 各自從狀態 None 起掃不會錯位。
- 單引號樣板的合併案例在 ⑤ 已測,結果綠。

## 三問回答
- ① 原問題的修復效果:修後案例 `'*{method}'` 等在真 `/bin/sh` 切成單一參數,有行為證據(上列實跑)。這輪的修補本身只動說明字串、筆記、一個新增案例。修前同一案例的結果我沒另外跑,所以「修前行為」記為未判定。
- ② 正常、錯誤、相鄰路徑:單引號、雙引號、未引號、星號自引號、`{python}` 與 `{method}` 先後代換、合併指令都成立。已知不認的語境(`$(...)`、`$'...'`、反引號、`#` 註解)筆記已寫明。我實跑 `$'a'{method}` 得 `ax y`,`#` 後得空參數,與筆記的描述一致。
- ③ 新發現:無。

## 其他觀察與未驗範圍
- 既有使用者樣板若寫了「未引號 `\{method}` 加純識別字名字」,舊版展開成 `\abc`,殼層得 `abc`。新版得字面 `\abc`。我判定這是刻意的設計取捨,不當 finding,但沒找到實際有人這樣寫。
- 圖譜固定席:`guard-kill`、`bound-tests-gate`、`lumos-cli-read`、`lumos-cli-lifecycle`、測試假綠形態、`design-loop` 等的 INVARIANT 行,與這份 diff 的行為變更沒有交集。`bound-tests-gate` 的 WHY 與說明行改字,與程式一致。
- 殘留索引:附帶資料寫「算不出來」。我只在 repair patch 看到 `docs/.governance-log.jsonl` 與 `.canary-log` 的帳本追加,沒有看到 `governance/residual-index.json` 的改動。
- 驗證紀錄那篇散文我只掃了 diff 標題,沒逐句核對,未驗。
- 沒驗:Windows 實機、`$'...'` 內含轉義單引號的樣板、`fzf` 做法那句的外部事實。

總結:本報告最高嚴重度 clean
