severity: clean

我沒找到會讓行為出錯、破壞合約或損壞資料的缺陷。有兩點是範圍與部署限制,不算缺陷,列在最後。

我在臨時 clone 的 1509b6b5 上實跑過:`evidence-pack` 的寫檔、重跑與 SIGTERM 中斷,`dispatch-lens --evidence` 的人讀與 `--json` 輸出,hook 的新舊版退路,以及 `-k lens_evidence` 的測試子集(115 passed)。`-k evidence_pack` 那次被我為了清暫存砍掉,沒跑完,不當證據。

## Findings
無。

我挑過的點,都有具體輸入驗過:
- **讀檔防護重構**:`_read_nofollow_capped`、`_repo_file_lstat_why`、`_review_reports_segs_ok(strict)` 抽出後,spec-freeze 的行為沒變。
  - 剛好 cap 位元組回資料,cap+1 回 `too_large`。
  - 檔不存在回 `FileNotFoundError`,符號連結回 ELOOP,FIFO 回 `missing`。
  - `..`、空段、`.GIT`、`/etc/x` 都被擋。
  - fdopen 失敗時 fd 會關掉,這是比舊版多補的守衛。
- **超大證據包截斷**:輸入 2500 筆長中文檔名密鑰命中加 1 筆 pitfalls,輸出 1,040,820 位元組,低於 1 MB 上限,耗時 0.53 秒。
  - 密鑰先截到 2000 筆,其他來源先刪,密鑰最後才刪。
  - 狀態列的 `omitted` 計數與實際刪除數一致(pitfalls 1、secret-scan 1085)。
- **冪等**:同範圍同 `--out` 重跑,rc 0,印出同一個 sha256。
- **中斷**:`evidence-pack` 跑到一半送 SIGTERM,印兩行提示後 rc 130,不寫證據包,`.lumos/` 沒留 `lintbase-*`。
- **`_lint_new_tools` 寫 `_LINT_WT_REG["work"]`**:這個槽其他呼叫端(秘密掃描 61162、選擇點 87472、工作樹模式 47536)各自只在自己持有登記時才用。這裡沒有互蓋,出口 finally 也會歸 None。
- **`_extra_text` 與 hook 重叫**:
  - 新 hook 配舊的已安裝 lumos 時,舊版回 rc2 空輸出,hook 拿掉 `--evidence=` 重叫,圖譜段與超時說明照附,只是證據包段沒了。
  - `ev_at` 的 index 刪除不影響 `--repo`、`--deadline` 的值,因為證據包參數是同一個元素 `--evidence=<值>`。
  - rc5 或超時路徑下,`evidence_text` 欄位在 JSON 裡(直接叫 lumos 驗過),不會跟 `text` 重複。
- **證據包讀不到**:sha 不對、檔不在時,rc 不變,只附一行固定原因句和 `evidence_fail`。

## manifest(1 條 claims)判定
- `scripts/lumos:81627`,類別「資源」,pattern `open(`:**誤報**。那行是 `_read_nofollow_capped` 裡的 `fd = os.open(...)`。
  - 它在 `try/except BaseException: os.close(fd); raise` 裡包住 `os.fdopen`,之後才進 `with fh`,所有離開路徑都會關 fd。
  - 同一行也出現在證據包自己的 pitfalls 輸出(E382f7af2c1fa),讀得到。

## 圖譜固定席逐條
- `Systems/lumos-cli-read.md`:不影響。這份 diff 沒碰 `search` 的 superseded 濾網。
- `Systems/pitfalls-code-loop.md`(RISK):不影響合約。證據包的 pitfalls 來源用 `cmd_pitfalls(..., no_lint=True)` 唯讀收 JSON,沒改 pitfalls 的輸出形狀與分級規則。
- `Systems/design-loop.md`:不影響。處置閘第五步(設計審審材須為 .md 計劃)不在這份 diff 範圍。`--spec` 加 `--evidence` 只印一行提醒,不附證據包。
- `Systems/bound-tests-gate.md`:不影響。`t_bound_tests_g` 綁的是 code-loop check 對合約綁定測試的逐支真跑,本次沒改那段。
- `Systems/guard-kill.md`:不影響。guard kill 的 rc 優先序與 `--json` 純淨度都沒被碰,證據包不走 guard kill。
- `Systems/lumos-cli-lifecycle.md`:不影響。re-inject 保留 sentinel 之外內容的合約沒被動。
- `Systems/測試假綠形態.md`:不影響合約本身(現場成立前置斷言),本席沒審測試包。
- `Systems/loop-convergence-recording.md`(RISK):不影響。沒動帳本與收斂紀錄。
- 「新增殘留算不出來」那段:我翻了 diff 範圍(程式包),裡面沒有 `governance/residual-index.json` 或 `docs/.governance-log.jsonl` 的改動,所以這份程式包沒有新增殘留問答。這是程式包視角,沒改問答編號、checker 或殘留決策內容的證據是 diff 本身沒碰那兩個檔。

## 修補鏡頭三問
修補差異只有一行程式註解,`git diff 531d1bb..f7dc8fa -- scripts` 的統計是 1 insertion、1 deletion,沒有行為改動。

1. **原問題的修復效果**:
   - **G17**(範圍 6 說明):`docs/lumos-toolchain-knowledge/Systems/證據包.md:42` 與計劃範圍 6 已改成「`--json` 接口排在計劃範圍 6、另開分支」。程式註解同步。計劃範圍 6 也寫明去重鍵到時要加指紋。
   - **G16**(推送前存量漂移檢查):我沒有重跑 `drift check`,記為**未判定**。
2. **正常、錯誤與相鄰路徑**:
   - 因為沒有行為改動,前一節的實跑(修後 1509b6b5)就是路徑仍成立的證據。
   - 修前 531d1bb 的重跑我沒做,因為註解不影響執行。
   - 案例 G18 的 `t_docs_enumeration_drift`、`t_command_index_complete` 我沒單獨跑,**未判定**。
   - `doctor`、`spec-trace` 的 preserve 案例也沒跑,**未判定**。
3. **新發現同一案例前後結果**:無新發現。

## 已驗主張證據(同一案例)
- **claim**:`evidence-pack` 對同範圍重跑冪等。
  - input:`a0ea8df3..1509b6b5 --out governance/review-reports/zz/r1-evidence.json`,連跑兩次。
  - expected:第二次 rc 0 且 sha256 相同。
  - 結果:兩次都印出 `LUMOS-EVIDENCE: ...#fb284b84...`,rc 0。
  - 來源:自擬案例,不是 behavior-cases 裡的。
  - 前後對照:未做修前,因為修補只動註解。
- **claim**:證據包讀不到時派工照常。
  - input:`--evidence=governance/review-reports/zz/r1-evidence.json#00`。
  - expected:輸出 `evidence_fail: sha_mismatch` 與一行固定說明,rc 不變。
  - 結果:輸出 `evidence_text:"[證據包] 證據包沒附上:…sha256 跟標記行寫的不同…"`,`evidence_fail:"sha_mismatch"`。
- **claim**:新 hook 配舊版 lumos 時退路正確。
  - input:hook 吃含 `LUMOS-IMPACT` 與 `LUMOS-EVIDENCE` 的派工詞,安裝版 lumos 不認 `--evidence`。
  - expected:重叫後仍附圖譜段與超時說明。
  - 結果:`[dispatch-lens-hook] lumos 不認選配旗標…重叫一次`,最終附上超時說明;此時證據包段不會出現,這是設計取捨(見下)。

## 範圍外與部署限制(不是缺陷)
- 舊版 lumos 配新 hook 時,證據包段被靜默丟掉。
  - 派工詞作者只看得到派工詞,看不出證據包沒附上。
  - `Systems/證據包〈怎麼用〉` 已寫怎麼確認派工真的附上證據包(G18),屬已知取捨。
- 這台機器上 hook 找到的是已安裝的舊 lumos(`_trusted_lumos()`),證據包要等重裝才會在真派工裡出現。這是部署問題,不是 diff 的問題。

我已照字面指令刪掉自己那一層 `/tmp/lumos-seat-work/code-證據包產生與派工注入/通才-sonnet`。刪的當下還有一個 `git`(PID 26054)開著那個 clone 的檔案,我沒有等它結束;我也沒查它是不是我啟動的。

最高嚴重度:clean
