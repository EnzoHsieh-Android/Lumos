severity: clean

這一席沒有發現要列的問題。

**實際跑過的**
- `-k t_lint_run`:25 passed。
- `-k t_loop_close`:24 passed。
- `-k t_cap_decision`:12 passed。
- `-k t_lint_files`:28 passed。
- `-k t_lintcheck`:35 passed。
- `-k t_lint_new_csv`:22 passed。
- `loop list --all --json` 新舊對照:拿起點 `92ef6ecba` 的 `scripts/lumos` 與現在這版讀同一份帳,輸出逐位元組相同(340484 bytes),耗時從 13.4 秒降到 2.1 秒。
- 範圍 5:在我自己的 clone 裡把兩處回頭日期 `2026-12-15` 改成 `2027-03-31`,`-k t_lens_repo_notes_r4` 得到 153 passed、0 failed。改日期不再紅。

**沒做的**
- `t_skip_env_message_matches_ledger` 沒有跑,因為它會在程序裡設 `LUMOS_SKIP_*`。S4 我只讀了程式和測試。
- 沒跑全套。
- diff 裡帳本的 jsonl 長行只看了截短版,程式與測試的 hunk 有看。

**四個呼叫端與分批長度(本案鏡頭)**
- 一般檔名下,四個呼叫端換出來的命令跟改動前相同。
  - 冒煙與風險分級現在多帶 `cmd_dir`,但它們的檔名本來就是相對路徑,所以不受影響。
  - 規則索引與新增告警閘原本就帶 `cmd_dir`。
- 唯一的行為差異是預期中的:先換報告路徑、最後換檔名,檔名裡的佔位符字樣不再被換掉,也不會讓命令被跳過。
- `_lint_csv_batches` 量的仍是換好檔名、尚未換報告路徑的字串。它跟真正執行的命令只差報告路徑那一段,跟改動前一樣。
- 工作樹模式仍走參數清單;多傳的 `files` 在那條路上不使用。

**同族漏網(先說已記帳、沒看寫入結果)**
- 環境變數 `LUMOS_SKIP_*` 這一族,我對過 `scripts/lumos` 裡每一處判斷,十處以外沒有找到還宣稱「已記」的。
- 另有兩類訊息仍然不看結果就說已記,但計劃的〈不做〉已明寫照舊,所以不列為發現:
  - **偵測到 CI 而沒判**:`_cl_say_e2e_notes` 的 `ci` 分支。我在沒有 `docs/` 的臨時 repo 直接呼叫函式重現過,照樣印「已記帳」。
  - **超時或出錯降級**:`cmd_delguard_check` 的幾句「已記一筆在治理帳」。

**其他邊界(讀碼確認)**
- `_ss_record` 在 `--json` 安靜模式回 `None` 時,對應的訊息同樣不會印,所以不會誤報「沒有治理帳」。
- `rep["ledger"]` 只是多一個可序列化的欄位。
- 記完人裁後讀帳失敗那一支,只有在寫帳成功、隨後讀不回來時才會走到,印出的順序符合 S5。

**圖譜固定席逐條**

| 節點 | 會不會破壞 | 理由 |
|---|---|---|
| `pitfalls-code-loop` | 不會 | 佔位符展開仍只有 `_lint_placeholder_words` 一份,風險分級的呼叫行為不變。 |
| `lumos-cli-read` | 不會 | search 排除規則沒動;`loop list` 輸出實測相同。 |
| `guard-kill` | 不會 | 沒改殺傷力的程式;`_lint_run_and_parse` 給 dotnet 子程序的暫存目錄處理照舊。 |
| `bound-tests-gate` | 不會 | 合約測試紅或懸空的擋下判定沒動,只改跳過時的訊息。`_codeloop_marker_skipped` 的回傳值不變。 |
| `reversibility-governance-ledger` | 不會 | 帳的格式與分流沒變,只是改成先寫帳再印。 |
| `lumos-cli-lifecycle` | 不會 | re-inject 沒碰。 |
| `測試假綠形態` | 不會 | 新測試有證明現場成立的斷言或對照組:S1 比對工具實際收到的參數,S3 有前置斷言,S5 有讀得動的對照組。 |
| `loop-convergence-recording` | 不會 | 拿掉的回頭條件已由範圍 4 實作。 |
| 只列名的節點 | 不會 | `派工鏡頭可指定目標repo` 的守衛已用改日期實驗確認;其餘沒看到 diff 觸及它們宣稱的行為(只依名稱與 diff 範圍判,沒逐篇打開)。 |

**新增殘留那一題**
答「沒有」。這個 repo 裡沒有 `governance/residual-index.json`,diff 也沒有改任何殘留索引;這次治理帳新增的行裡沒有 `residual-ask`。因此沒有要追問換編號、改字重問或第二代理的問答列。

我的臨時目錄 `/tmp/lumos-seat-work/code-小缺口第一批/正確性-sonnet` 已刪除,被審的工作目錄沒有改動。
