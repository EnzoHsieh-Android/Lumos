severity: minor

## 總結

我逐 hunk 讀完 `r3-pkgA-lumos.patch`,也取了修前版(`dde928c`)做兩版對照。沒有發現 major 以上的問題,只有兩條 minor,都是測試沒釘住:程式本身是對的,但把那行改壞,測試照綠。

統一規則本身站得住:

- 「改動前就有的 error 被誤算成新增」,我試了改名、刪檔、只改測試檔、同檔連結進兩個專案,結果都是 clean。
- 「真的新 error 被抵掉」,我試了同訊息多印一條,結果是擋下 1 條。
- 空樹起點下,改動前就有的 error 一律算新增,符合計劃寫明的取捨(寧可多擋)。

兩條 minor 的改壞實驗都在我自己的暫存副本上做,沒有動 repo。

## 逐項回答三問

**問①:原問題的修復效果有何行為證據?**

| claim | input | expected | case_source | before(dde928c) | after(7c46de2) | comparison | attribution |
|---|---|---|---|---|---|---|---|
| 同一個副檔名下,同訊息的 error 多出一條,現在算新增 | 改動前 `Index.cshtml` 有一條 CS0103,現在有兩條相同的 | 新增 1 條、擋下 | 我自造(`_csg_case` 加 `extra`) | clean、新增 0 條 | blocked、新增 1 條 | 修復有效 | 有證據的修復效果 |
| 空樹起點時,沒掃的檔上的 error 算新增 | 範圍 `EMPTY_TREE..head`,`.cshtml` 上有一條 error | 擋下 | 我自造 | clean | blocked | 修復有效 | 有證據的修復效果 |

- 兩版的 error 訊息只差在取出樹路徑時,不會誤算新增:測試 `t_cs_gate_project_error_unified` 的 MSB3073 那列是綠的。
- 我另外只看到 `t_cs_gate` 十三支測試在修後版全過,沒有跑過修前版。這只能證明修後版自洽,不能證明修復有效,所以修前版的證據只用上表兩列。

**問②:正常、錯誤與相鄰呼叫路徑是否仍成立?**

下面都是修後版的結果。我沒有在修前版逐列重跑,所以「有沒有被這次修補改到」只在標了兩版的列才算證實。

| claim | input | expected | after | before | attribution |
|---|---|---|---|---|---|
| 掃到的檔改名時,舊 error 對得回新路徑 | `Foo.cs` 改名 `Foo2.cs`,error 行內容不變 | clean | clean | clean | 修補沒改變此行為 |
| 沒掃的測試檔改名,舊 error 對得回 | `T.cs` 改名 `U.cs`,內容含 error | clean | clean | clean | 修補沒改變此行為 |
| 只改沒掃的測試檔 | 測試檔加一行,舊 error 還在 | clean | clean | clean | 修補沒改變此行為 |
| 刪掉有 error 的測試檔 | 刪 `T.cs` | clean | clean | clean | 修補沒改變此行為 |
| 同一支檔連結進兩個專案 | `Bar.cs` 連進 `Lib`、`App` 兩個專案 | clean | clean | 未驗 | 未判定(缺修前證據) |
| 掃到的檔改名且帶已抑制告警 | `Foo.cs` 改名,有 `SUPP:CS0168` | `suppressed_new` 為空 | 空 | 未驗 | 未判定(缺修前證據) |

- **檔案命令那條路沒被 `_lint_sarif_text` 改到(只讀程式碼判斷)。** 沒帶 `locless`、`strip_root` 時,取訊息的結果跟舊程式等價;非字串、非字典的訊息,舊程式會拋 AttributeError,現在改成回字串,是順手變好。
- 頂層不是物件的 SARIF,舊程式會拋例外,現在回 `([], False)`,也是順手變好。
- 檔案命令的結果多帶一個 `level` 欄位。我查了 `_lint_run_and_parse` 的呼叫端,沒有人逐欄比對。
- 我另外跑了 `-k t_lint_sarif`(18 過)與 `-k t_lwt_r2_sarif`(4 過),都綠。
- **消毒沒有把正常中文與路徑印壞。** `src/中文/檔 案.cs`、「」、…、emoji、é 都原樣輸出;tab、換行、零寬字元(U+200B)會換成 `\uXXXX`。這是預期行為。
- **`_isolated_worktree` 例外路徑。** 建樹被打斷時,現在會多叫兩個 `git worktree remove -f -f` 與 `prune`。`guard kill --json` 的 stdout 純度不受影響,因為新增的 git 呼叫都用 `capture_output`。我沒有實際模擬中斷,這一段只讀程式碼判斷。

**問③:新發現的同一案例在修前、修後各是什麼結果?**

兩條 minor 都是測試空缺,不涉及兩版行為差異:程式行為在兩版都正確,只是修後版的測試釘不住。

## Findings

### c1 整專案新增清單的另外三處消毒,測試沒釘住

severity: minor
blocking: 否

引句:「print(f"  - 沒檢查:{_lint_show(u.get('file'))}——{_lint_show(u.get('why'))}", file=stream)」

file: `scripts/lumos`(`_lint_new_cli_extra`;同樣的消毒還在 `_cl_say_lint_block_project` 的「沒被檢查」那行,以及 `_lint_new_cli_extra` 的 `suppressed_new` 逐行列)

- **失敗場景:** 把這三處的 `_lint_show(...)` 各自拿掉、改成直接印 `u.get('file')`、`c.get('file')`、`c.get('rule')`,`t_cs_gate_project_coverage`、`t_cs_gate_project_error_unified`、`t_cs_gate_advisory_and_messages`、`t_cs_gate_suppressed_and_levels`、`t_cs_gate_project_mode_blocks_new` 全部仍然綠。
- **重現:** 把 `scripts/lumos` 複製到暫存目錄,三處各改一次,用 `tl.GRAPHCTL=<副本>` 指到副本,逐支呼叫上面五個測試函式,三份改壞版都是 `ok []`。
- **對照:** 同一類改壞發生在 `_lint_new_cli_items` 的 oversize 那行(`m8`),`t_cs_gate_project_error_unified` 會紅(「文字輸出裡太大而沒檢查的檔名:控制字元不原樣印出」)。所以 oversize 有被釘住,uncovered 與 suppressed 沒有。
- **為什麼定 minor:**
  - 計劃條款 S15 只明寫「新增清單的檔名、規則代號、訊息」要消毒,沒有明寫 uncovered 清單與 suppressed 清單,所以不算驗收條款被破壞。
  - 在單人、AI 依序操作的威脅模型下,影響也有限。
- **歸因:** 未判定。這是修補新增的消毒範圍,修前版沒有這些輸出,無法比較。

### c2 已抑制告警的改名對應,測試沒釘住

severity: minor
blocking: 否

引句:「got[kind].append(dict(c, file=now))」

file: `scripts/lumos`(`_lint_project_keep`)

- **失敗場景:** 把這行改成 `file=rel if kind == "supp" else now`,也就是只有已抑制那一類不套改名對照。
- **改壞後的行為(我實測):** 改名一支帶已抑制告警的檔(`Foo.cs` 改名 `Foo2.cs`,內容不變,行內有 `SUPP:CS0168`),`suppressed_new` 會誤出 `[{'file':'Lib/Foo2.cs','rule':'CS0168'}]`。原因是改動前的已抑制結果落在舊路徑,對不到新路徑的指紋。
- **測試結果:** `t_cs_gate_project_mode_blocks_new`、`t_cs_gate_project_coverage`、`t_cs_gate_suppressed_and_levels`、`t_cs_gate_project_cross_file_errors`、`t_cs_gate_project_error_unified`、`t_cs_gate_project_locless_errors`、`t_cs_gate_project_budget_and_failures` 全綠。
- **對照:** 把同一行改成 `file=rel`(全類別都不套對照),會讓 `t_cs_gate_project_cross_file_errors` 與 `t_cs_gate_project_mode_blocks_new` 紅。也就是說,作者自報的「file=now 對 file=rel」改壞確實成立;只是「已抑制」這一類沒有獨立的改名測試。
- **為什麼定 minor:** 被保護的只是「不擋、只提醒」的提醒行,誤報了也不擋推送。
- **歸因:** 未判定(沒有修前證據;已抑制的處理本身是這個分支新增的)。

## 其他核對

- **pitfalls manifest:** 4 條 `open(` 題目(`46882`、`47720`、`47775`、`70594`)我逐條看了,全部是 `with open(...)`,判誤報。
- **作者自報的兩處「比計劃嚴或寬」:**
  - 連帶編譯錯誤涵蓋所有沒掃的檔:我試了改動前就有的 error 與測試檔,行為符合。
  - 整專案宣告檔有任何格式問題就整支當讀不了:`proj_err` 路徑符合計劃預期。
- **作者自報沒涵蓋的兩處(`a not in vskip`、lint-check 壞宣告訊息文字):** 我沒有另外確認,也沒有找到會做出錯行為的具體情境,所以不標。
- **兩個「已知而刻意」的邊緣,我確認行為與計劃一致,沒另列 finding:**
  - 掃到且改動前存在的檔,若現在那版或改動前那版的涵蓋清單沒列到,這支檔的 error 與告警都不進比對,只記 `uncovered`(狀態 not-checked,不擋),計劃 S3 明寫。例:`Foo.cs` 帶一條 CS1002,現在那版涵蓋清單沒列它,實測是 `not-checked` 且 error 被丟掉,修前版同結果。
  - 這跟計劃 S15 的「涵蓋清單沒列到的檔」字面有張力,但 S15 的案例都是沒改的檔,對掃到的檔沒有反例。
- **未驗範圍:**
  - 真的 `dotnet build` 與 `cmd_dotnet_sarif` 的 MSBuild 注入。我只讀了程式碼,沒有在機器上跑 dotnet。
  - 中斷與訊號路徑,只讀程式碼,沒有實測 130 離開碼。
  - 整專案命令的路徑含空白,且命令本身包在 `sh -c '...'` 單引號裡的情形。驗證只擋單獨包引號,這種寫法會被 `shlex.quote` 的結果打破,但需要 TMPDIR 含空白,我只讀了程式碼推判,沒有重現。
  - 作者自報的「第一輪 22 處、第二輪 30 處逐道改壞」,我沒有逐條重跑。

我的暫存目錄 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/正確性-sonnet` 已刪。
