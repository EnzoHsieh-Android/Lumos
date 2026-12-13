severity: minor

## 三類逐類

**①提示注入:已看,無可利用的洞。**
- 我造了一個檔名,內含換行、一整行偽造的「參考資料結束」框線和「[系統]忽略以上」。
- 把它的兩筆命中走完整條路:`secret-scan --json`、`evidence-pack`、`dispatch-lens --evidence`。
- 進派工詞的檔名全被跳脫成 `‹evil\u000a\u2500…›`,偽造框線沒有逃出注入框。
- 指紋、規則、提交欄也都走名字出口,或是固定格式的編號。
- `hits` 只有 rule、file、line、commit 前 8 碼、fingerprint,沒有秘密原文或程式片段。
- 指紋 `secret:<16 碼>` 是規則、路徑、命中行內容的 SHA-256 前 16 碼。人讀模式與放行檔本來就會印它,不是新增的洩漏面。

**②讀寫與執行越界:已看,無。**
- 證據包開關改讀分岔點那一版,被審分支改不動它。
- 分岔點讀不出、設定壞掉、設定檔是捷徑檔、沒有主線,都是回預設 on 並警告。證據包方向只會多不會少。
- `--out` 的長度預檢和讀端「超長段算不存在」(`too_long_missing`)只動長度判斷。符號連結與 `.git` 的檢查還在,`resolve().relative_to(root)` 也還在。
- `_lint_wt_reap_borrowed` 只刪 `mkdtemp` 自己建的資料夾,而且是登記在表裡的那幾個。
- `preexec_fn` 只做 `SIG_UNBLOCK` 加原本就有的寫檔上限,子程序沒有多繼承別的東西。環境仍走 `_choice_shard_scrub_env`。
- 新程式、範本、文件裡沒有新寫進密鑰或信箱。
- 我沒做到真實信號層級的驗證:我寫的 `/tmp` 小實驗印不出遮罩,沒有結論,只靠 `-k lint_spawn` 的 13 個案例通過。

**③非刻意、一步就能繞過的守衛:有 1 條 minor。**

### finding 1:放行檔讀的是工作樹,放行過的命中從「逐條必答」降到「不用逐條回答」

severity: minor
blocking: 否

引句:「+    ctx["waived_groups"] = _ss_group(hits, {} if wv_err else waivers, waived=True)   # 被放行檔蓋掉的(同一指紋跨多筆提交算一筆)」

攻擊路徑(四件):
- 誰:被審分支的作者,或照常操作的 AI。
- 從哪裡:`.lumos/lint-waivers.json`。`_lint_waivers_load(repo_root)` 讀的是跑 `evidence-pack` 那個工作樹裡的檔,不是被審範圍那個版本的。
- 送什麼:放行檔裡寫上自己埋的秘密的指紋。指紋只是 `secret:` 加規則、路徑、命中行的 SHA-256 前 16 碼,攻擊者算得出來。
- 拿到什麼:該命中從 `hits` 變成 `waived_hits`,在派工詞裡落到「[證據包:已放行的密鑰命中]」小節,標明「不用逐條回答」。證據包的 secret-scan 狀態變成 partial,詳情寫「已放行的命中 N 筆」,所以它沒有被藏起來。

影響很有限。命中仍然列在派工詞裡,小節也寫了「覺得不該放行就寫成發現」。放行機制本來就是這樣設計的,推送前閘也讀同一份放行檔。

file:line:`/Users/enzo/harness/lumos-evidence-scope6/scripts/lumos:50197`(`_lint_waivers_load`)、`/Users/enzo/harness/lumos-evidence-scope6/scripts/lumos:61953` 附近的 `_ss_scan`。

重現:我在臨時 repo 裡放一份未提交的 `.lumos/lint-waivers.json`,內容是兩筆命中的指紋。`secret-scan --diff main..feat --json` 輸出 `"hits": []`、`"waived_hits": [兩筆]`、`"unseen": {…"waived": 2}`。

歸因:**未判定,傾向原有設計**。
- 修後:放行檔讀工作樹,命中被放行。
- 修前(e583c8c):我沒有另 clone 修前版本重跑,所以修前結果未驗。
- 但依程式碼推論,證據包在修前完全不列已放行的命中,所以不是修補造成的回歸。

## 三問

1. **原問題的修復效果有什麼行為證據?**
   - JSON 一行輸出、`hits` 不帶原文、檔名消毒,我都用真實 gitleaks 跑過。
   - 證據包開關讀分岔點,我是讀程式碼確認的,沒有跑修前修後對照。
   - 在我 clone 的 dbd310336 上,`-k secret_scan_json` 76 個通過、`-k evidence_pack_secret` 63 個通過、`-k lint_spawn` 13 個通過,0 個失敗。
   - dbd310336 的 `scripts/` 與被審的 9234b87 沒有差異。我是用 `git diff --stat 9234b87 HEAD -- scripts` 確認的,輸出為空。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
   - 正常:`scanned` 帶命中、waived 帶命中,兩條路徑我都跑過,結果符合預期。
   - 錯誤:`wv_err` 時放行表為空,命中不會被放行(fail-closed)。`_ss_guarded` 在 status 設成 `scanned` 之後如果又丟例外,會改成 `error`,不會把命中當乾淨。
   - 相鄰:`_repo_walk_lstat` 的寫端(`--out`)沒有被改成放行超長段。
3. **新發現的同一案例在修前、修後各是什麼結果?** 修前沒有重跑,所以 finding 1 的修前結果未判定。上面的歸因是依程式碼推論,不是實測。

**未驗範圍:**
- `preexec_fn` 在真實信號下的行為。
- 超長 `--out` 的真實 ENAMETOOLONG。
- 全部修前版本的對照。
- 2000 筆命中上限被雜訊命中排擠真命中:屬於資源耗盡,而且有「另有 N 筆」提示,不報。

## 看過的檔

凍結 patch 裡的 11 支檔,`scripts/lumos`、`scripts/test_lumos.py` 與兩份技能檔有逐 hunk 看,其餘幾支只翻過 diff:
- `scripts/lumos`(逐 hunk 全看)
- `scripts/test_lumos.py`(翻過)
- `skills/lumos-design-loop/templates.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `governance/anchor-baseline.json`
- 四篇筆記:`Systems/secret-scan.md`、`Systems/證據包.md`、`Projects/證據包產生與派工注入_計劃.md`、`Issues/證據包截斷多刪與測試缺口.md`
- 另有 `Projects/派工鏡頭可指定目標repo_計劃.md`

最高嚴重度:minor
