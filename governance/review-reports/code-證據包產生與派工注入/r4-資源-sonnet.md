severity: major

我審了程式包的資源面,也核對了這輪補的測試。實驗都在臨時目錄的 clone 裡做,跑完已用編排者給的字面指令 `rm -rf /tmp/lumos-seat-work/code-證據包產生與派工注入/資源-sonnet` 刪掉我自己那一層。

## Finding

### R1:SIGINT、SIGHUP 在工具程序剛開出來的空窗到達,會留下沒人收的檢查工具程序
severity: major
blocking: 是
引句:「        _lint_wt_begin(handler=False)   # 借子程序登記表:檢查工具群組與 lintbase 暫存目錄都登記,中斷時 _lint_wt_end 收」

- 位置:`scripts/lumos` 的 `_evidence_pack_run`、`_lint_spawn_mask`(約 48348)、`_lint_spawn`(約 48322–48335)。
- 成因:`_lint_spawn_mask` 開程序前只擋 SIGTERM。SIGHUP 只有在 `hup_prev` 有值時才擋,而 `handler=False` 時它是 None。SIGINT 完全沒擋。
  - 證據包用 `_situation_rule_signals` 把這三個訊號都接成 KeyboardInterrupt。
  - 訊號在 `subprocess.Popen` 的 fork/exec 期間送到,Python 要等 C 呼叫回來才跑處理器。那時程序已建好,但還沒執行 `_lint_wt_register(proc)`。
  - KeyboardInterrupt 從 `Popen.__init__` 裡丟出來,`Popen` 不殺子程序,登記表也沒有它。`_lint_wt_end` 和 `_evidence_pack_on_force` 都只收登記表裡的程序,所以這支工具(新 session)活到自己跑完,而 rc 已經是 130。
- 重現(真訊號,在 `lumos-lint-*.sarif` 暫存檔一出現就送;該檔建在 `Popen` 前不到 1 毫秒):

```
python3 race.py SIGHUP 12  -> orphan trials 2 / 12(trial 8、9:rc130 但工具程序群組還活著,sleep 40 的工具)
python3 race.py SIGINT 12  -> orphan trials 3 / 12
python3 race.py SIGTERM 12 -> orphan trials 0 / 12(對照組:SIGTERM 有擋,所以收得乾淨)
```

- 這是刻意把送訊號的時間對準空窗量出來的比例。一般手按 Ctrl-C 撞到空窗的機率比這低很多,所以我判 major 但不判 blocker。
- 另外用 monkeypatch 在 `Popen._execute_child` 返回後立刻 `os.kill(self, SIGHUP/SIGINT)`,也是確定性重現,兩種訊號都留下程序。
- 歸因:有證據的原有漏查。`git diff 1509b6b5..1a5a96ad -- scripts/lumos scripts/hooks` 是空的,修前修後的程式包一模一樣,所以我沒另外 clone 修前版,結果必然相同。
- 測試沒守住這個空窗:`t_evidence_pack_sigterm_reaps` 的三種單一訊號都是工具已經在跑之後才送。

## 較輕的疑慮

### R2:強制結束(第二個訊號)留下的暫存比訊息宣告的多,連兩個 SIGTERM 就會觸發
severity: minor
blocking: 否
引句:「證據包:強制結束(檢查工具群組已收掉;.lumos/lintbase-* 暫存目錄留給一天後的清殘骸),沒寫證據包」

- 位置:`_evidence_pack_on_force`、`_situation_rule_force_exit`。
- 已量到的現象:`SIGTERM` 加 `SIGTERM`(間隔 20 毫秒)後,`.lumos/lintbase-*` 還在,系統暫存區的 `lumos-lint-*.sarif` 也還在。訊息只提到前者。
- `on_force` 說自己「比照 `_lint_wt_on_term`」,但 `_lint_wt_on_term` 會刪暫存 SARIF 和快照目錄,`on_force` 只殺程序。
- 它沒帶 `debounce`。`_situation_rule_signals` 的 docstring 自己提到,GNU timeout 這類包裝會在幾毫秒內連送兩個同號 SIGTERM。
- 後果有限:`_lint_new_clean_stale` 會在一天後、下一次跑新增告警閘時回收這兩種殘留,程序群組也收乾淨了(pgalive 為 False)。
- 歸因:有證據的原有漏查。程式包前後一致,同樣用 diff 為空佐證。

### R3:兩道清理守衛被拿掉,補強後的測試仍全綠
severity: minor
blocking: 否
引句:「        _lint_wt_begin(handler=False)   # 借子程序登記表:檢查工具群組與 lintbase 暫存目錄都登記,中斷時 _lint_wt_end 收」

- 變異 1:刪掉 `_lint_new_tools` 裡的 `_LINT_WT_REG["work"] = work`。`t_evidence_pack_sigterm_reaps` 結果是 24 passed、0 failed。
- 變異 2:把 `_evidence_pack_run` 裡 `finally: _lint_wt_end(handler=False)` 換成 `pass`。結果也是 24 passed。
- 原因:KeyboardInterrupt 本來就會經過 `_lint_new_tools` 的 `finally` 和 `_lint_run_and_parse` 的 `except BaseException`,所以這兩處只在「`_lint_spawn` 回傳到進 `try` 之間」之類的細縫才有用,現有測試走不到。
- 對照:刪掉 `st.on_force = _evidence_pack_on_force` 會讓 S8 翻紅(23 passed、1 failed),所以這一道被守住了。

## 資源鏡頭的其餘逐條答覆

- **①子程序清單與訊號處理**
  - 檢查工具走 `_lint_spawn`,是 `start_new_session` 開出來的,有登記;第一個訊號由 `_lint_run_and_parse` 的 `except BaseException` 和 `_lint_wt_end` 收,第二個由 `on_force` 收。唯一的洞是 R1。
  - `git`(`_lens_git`、`_lint_new_extract`、`_tg_analyze`、pitfalls 的 `git diff`)都是同程序群組的 `subprocess.run`。第一個訊號時 `run` 會殺它;第二個訊號 `os._exit`,git 是唯讀,自己很快結束。
  - 整個範圍裡沒有別的 Popen 路徑。
  - SIGINT、SIGHUP、SIGTERM 單發的實測都是 rc130、程序群組已消失、`lintbase-*` 已刪、沒寫證據包。
- **②時間預算與掛鉤重叫**
  - 重叫只在第一次「有回來、rc2、stdout 為空」時觸發,這是 argparse 立即拒絕的形狀。逾時的 `r=None` 不會重叫。
  - 我沒找到「長時間後才回 rc2 空輸出」的可達路徑,所以總時間不會逼近掛鉤上限。理論上限是 2 倍 `_run_tmo`,實際約等於一次快速失敗加一次完整執行。
  - 證據包讀取發生在 `_t0` 之後,deadline 有扣掉,圖譜段不會被擠掉。
- **③大輸入**
  - 2 萬筆 lint、2 萬筆 pitfalls、3000 筆密鑰:建檔約 1.0–1.75 秒,輸出 865 KB 與 1.04 MB,都不超過 1048576。2 萬筆 pitfalls 與 3000 筆中文長檔名那一輪最後留下 1407 筆,仍寫得出來。
  - 10 萬與 40 萬筆 lint:2.7 秒與 11.5 秒,峰值約 200 MB 與 577 MB,是線性成長。
  - 撞號用 dict、截斷最多一兩輪。`_evidence_cut_tail` 對每筆單獨序列化的估計值偏小,實際刪掉的位元組數至少等於估計,一次就夠。
  - `_lens_evidence_text` 的「其他證據」迴圈被 12000 字預算截住,最多約幾百筆,不是二次方的實際問題。
  - 工作樹模式的 SARIF 64 MB 上限因為借了登記表而生效,超過時工具記成「跑不出結果」,不會讀進記憶體。

## manifest 判定

- 那條 `open(` 對到 `scripts/lumos:81627` 的 `os.open(path, os.O_RDONLY | ...)`,在 `_read_nofollow_capped`。
- **判誤報。** 三條路徑都有收掉 fd:`fdopen` 丟例外時 `os.close(fd)`、`with fh` 在讀取成功或失敗時關閉、`os.open` 失敗就沒有 fd。
- 附帶:fd 剛開到進 `with` 之間若剛好落下訊號,理論上會漏一個 fd,但這是短命程序,我沒有找到會讓它成為問題的場景,不標。

## 固定席

- **lumos-cli-read(search 排除 superseded 的 INVARIANT):** 不影響,diff 沒碰 search。
- **pitfalls-code-loop(RISK):** 不影響。`cmd_pitfalls(..., no_lint=True)` 的語意沒變,分級類別表沒動。證據包只讀 claims 與棧別題,不改分級。
- **loop-convergence-recording(RISK):** 不影響,diff 沒碰帳本與收斂。
- **design-loop(`.md` 計劃才過處置閘的 INVARIANT):** 不影響。掛鉤只在 `rng` 存在時才讀 `LUMOS-EVIDENCE`,`--spec` 路徑只多印一行「不理」,審材文法與判定沒動。
- **bound-tests-gate(綁定測試逐支真跑的 INVARIANT):** 不影響。這輪只動掛鉤、`scripts/lumos`、測試總檔,沒有改綁定的測試名或判定。
- **guard-kill(rc 優先序、JSON 純度的 INVARIANT):** 不影響。`_situation_rule_force_exit` 只多一個預設為 None 的選用回呼(`getattr`),choice-kill 與 guard kill 不設就行為相同。
- **lumos-cli-lifecycle(re-inject 只覆蓋 sentinel 之間的 INVARIANT):** 不影響。只多一條 HELP_WHEN 說明,不碰 sentinel 的寫入。
- **測試假綠形態(修 bug 的測試要有前置斷言的 INVARIANT):** 新補的測試有前置斷言。唯一的缺口是 R3 的兩個守衛本來就沒有針對性案例。

## 修補三問

**①原問題修復有沒有行為證據。** 本輪沒改程式包,所以對 f31–f35 逐一用變異法驗測試。我把產線碼改壞、測試要翻紅:

| 修補項 | 改壞的位置 | 結果 |
|---|---|---|
| f31 六欄去重 | 從 `_EVIDENCE_ID_FIELDS` 拿掉 line、rule、commit、source 其中之一 | 各自翻紅 |
| f32 `.lumos` 資料夾是捷徑 | 把 `via_link` 簡化成只看 `is_symlink()` | 翻紅(mode 變 off、警告為空) |
| f33 名字出口 | 對狀態、編號、行號各自拿掉過名字出口 | 三種都翻紅 |
| f34 範圍判斷 | `empty_range` 改比原字串;不存在的提交改回 `bad_range` | 各翻紅 |
| f35 大寫 sha256 | 拿掉 `.lower()` | 翻紅 |

- f31 沒單獨驗 column 與 file 兩欄,那兩欄修補前就有測試,所以這兩項我標未判定。
- f34 的 `empty_range` 變異翻出的兩條斷言,有一條是連帶翻的。
- f36、f37 與 G3 是文件和範本改動,我沒有查,標未判定。

**②正常與相鄰路徑是否仍成立。** `python3.14 scripts/test_lumos.py -k evidence` 在修後版本是 1009 passed、0 failed,`t_evidence_pack_sigterm_reaps` 單跑 24 passed。

**③新發現在修前修後的結果。** R1、R2、R3 的程式碼修前修後逐位元相同(diff 為空),所以兩版必然同結果。歸因都是有證據的原有漏查,不是這輪修補造成的。

最高嚴重度:major
