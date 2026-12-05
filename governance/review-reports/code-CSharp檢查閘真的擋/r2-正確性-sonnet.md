severity: major

我讀了 `r2-pkgA-lumos.patch` 全文,另外把 `_kill_run`、`_lint_new_diff_claims`、`_lint_new_cmd_targets` 對回真碼確認過。只有 1 條 finding(c1,major),其餘走過的路徑都成立。`-k t_cs_gate` 我在背景起了一次,結束前沒等到結果,所以測試是否全綠未判定。

## c1 整專案命令的觸發漏掉「把 .cs 改名成別的副檔名」

severity: major
blocking: 是

引句:「(deleted if deleted is not None else []).extend(parts[i + 1:i + 2])」

file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:46956`(`_lint_new_changed_files`)。觸發判斷在 `_lint_new_tools` 的 `unscanned` / `_lint_new_project_targets`。

失敗場景:
- 輸入:`src/Util.cs` 被 `git mv` 成 `src/Util.cs.txt`,`src/B.cs` 還在用 Util。宣告是 `{"cs":[整專案命令]}`。
- 路徑:`git diff --name-status --find-renames` 回 `R100`。`_lint_new_changed_files` 的 R 分支只回 `(新路徑, 舊路徑)`,新路徑副檔名是 `txt`。舊路徑不會進 `deleted`,只有 `D` 才會。
- `_lint_new_project_targets` 用 `.txt` 比對 `cs` 宣告,對不上,`proj_run=[]`。再因為沒有要掃的檔,回 `no-files`、rc0,建置完全沒跑。
- 結果:這次改動讓 `B.cs` 編不過,閘卻判「刻意不查」放行。
- 為什麼算 major:這次修補明說「刪掉一支檔會讓沒改的檔編不過」要觸發建置,而改名成別的副檔名是同一種事。`.cs` 搬到 `.cs.disabled`、`.cs.bak` 都是常見做法。

重現(我用臨時 repo 實跑):
- 呼叫 `_lint_new_changed_files(R, "HEAD~2..HEAD", deleted=d)`,輸出 `pairs [('src/Util.cs.txt','src/Util.cs')] deleted []`。
- `_lint_new_project_targets(...)` 回 `[]`。
- `python3.14 scripts/lumos lint-new --diff HEAD~2..HEAD --repo <repo>` 印「這次沒有檢查,是刻意的:這次改動沒有要掃的程式碼檔或依賴宣告檔(狀態 no-files)」,rc0。
- 宣告用一條假命令:當 `src/Util.cs` 不存在時,在 `src/B.cs` 寫一個 error 級的 SARIF 結果。

歸因:有證據的原有漏查。修前版 `a550acc2`(存成 `lumos_before` 再跑)對同一個 repo 與同一個範圍,同樣是 `no-files`、rc0。這次修補加了「刪除」的觸發,但沒處理改名的舊路徑,所以不是修補造成的回歸。

修法方向:`R`/`C` 的舊路徑也收進 `deleted`(只要舊路徑副檔名跟新路徑不同),或直接把舊路徑副檔名併進觸發判斷。

## 三問回答與已驗主張

下面每條都是「正向主張」,證據欄位對應 claim / input / expected / case_source / before / after / comparison / attribution。

1. 原問題的修復效果有何行為證據?
   - 「沒有位置的 error 不再被丟掉」:我讀碼逐行走過 `_lint_sarif_locless`、`_lint_project_keep`、`_lint_project_cross._comparable`,邏輯成立。
   - 我沒有另跑 before/after 實證,這條只有讀碼證據,實跑的對照案例是作者的 `t_cs_gate_project_locless_errors`,我沒親自驗它翻紅。結論:未判定,理由是缺我自己的修前修後實跑。
2. 修補處的正常、錯誤與相鄰路徑是否仍成立?我讀碼走過,都成立:
   - `_isolated_worktree` 例外路徑:`remove -f -f`、`rmtree`、`prune` 在例外與提早 return 都會釋放;`git` 叫不起來時 `OSError` 被吞。
   - 起點是空樹:不跑 base、`cross` 不比、`old` 為 None 不誤判 uncovered。
   - 一邊失敗:`dead` 旗標讓另一邊不再跑、不再記 budget。
   - 同檔出現在兩個專案的報告:`_lint_new_diff_claims` 用次數比對,兩邊各 2 次不會誤報。
   - 新舊互讀:舊版把 `lint-project.json` 當不認得的檔,`lint.json` 未動。
   - 以上都是讀碼加對照 `_lint_new_diff_claims` 原始碼,不是實跑,證據等級較弱。
3. c1 的同一案例在修前、修後各是什麼結果?兩版都是 `no-files`、rc0,見 c1。

未驗範圍:
- 真實 dotnet 輸出。
- `dotnet-sarif` 在含空白或特殊字元路徑下的行為。
- 測試能否抓到「`file=now` 改成 `file=rel`」,作者自報的等價改壞我沒驗。

## 固定席節點(逐條)

- `guard-kill`:這次沒碰 guard kill 的 rc 優先序與 `--json` 純度,不影響。
- `bound-tests-gate`:這次沒動 `code-loop check` 真跑綁定測試那段,不影響。
- `lumos-cli-lifecycle`:`re-inject` 的 sentinel 邏輯沒動,不影響。
- `design-loop`:處置閘第五步沒動,不影響。
- `lumos-cli-read`:`search` 預設排除 superseded 的行為沒動,不影響。
- `pitfalls-code-loop`、`reversibility-governance-ledger`、`loop-convergence-recording`:改的是併發型樣的正規式與帳的事件種類。新事件 `uncovered`、`suppressed-new` 沒進計數表,未見破壞。
- 殘留合約:lens 檔寫明殘留算不出來,我沒查,也沒看到這次改動換號或改字重問,未判定。

pitfalls manifest(`r2-manifest.json`)我沒逐條判,未驗範圍。

臨時目錄已用字面指令刪除:`rm -rf /tmp/lumos-seat-work/code-CSharp檢查閘真的擋/正確性-sonnet`。
