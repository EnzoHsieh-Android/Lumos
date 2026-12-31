severity: clean

**第 1 問:分層與依賴方向 → 對齊**
- 掛鉤與主程式只改了字串和說明,呼叫關係沒變,也沒有新的跨層直呼。指示句仍由 `_INJECT_INSTRUCTION`(file: `scripts/hooks/claude/impact-hook.py:442`)提供,`build_ranked_context` 照舊把它接在框外(file: `scripts/hooks/claude/impact-hook.py:606`)。
- `recount.py` 仍只靠固定字樣讀對話紀錄,沒有改成匯入掛鉤的常數。
- 圖的文字從產生器 `evals_scene` 改起(file: `assets/readme-diagrams/generate.py:386`),不是只手改產物。我把 HEAD 的 `assets` 匯到自己的臨時目錄重跑產生器,`evals-overview` 兩張與提交版一致。
- `enforcement-*.svg`、`stack-gate-*.svg` 不在產生器的輸出裡,直接改檔沒有繞過任何來源。
- 範本 `graph-discipline.md`、`CLAUDE.md`、`AGENTS.md` 三份的那句開頭一致。

**第 2 問:命名與錯誤處理 → 對齊**
- 沒有新增函式、例外處理或日誌。
- 新筆記 `Systems/推播利用率量測` 有 `responsibility`、`about_code`,摘要用 `PITFALL:`、`SEE:`,並在 MOC 掛了一行,跟同資料夾寫法一致。
- 放棄的計劃用 `status: superseded` 加頁首引言,跟其他作廢計劃相同(file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試約束式判讀_計劃.md:18`)。專案類筆記的允許值本來就沒有 `rejected`。
- Issue 結案用「已結案(日期)…以下是當時的排查紀錄」,跟既有寫法一致(file: `docs/lumos-toolchain-knowledge/Issues/worktree裡改檔推不出筆記.md:23`)。

**第 3 問:有沒有第二種做法 → 沒有**
- `recount.py` 新舊字樣都認,沿用了同檔既有的做法。必看段標頭本來就認新舊兩種(file: `governance/eval/lens-utilization/recount.py:114`,`HDR_OLD`/`HDR_NEW`)。
- 這次一處用正規式的「或」、一處用 `startswith` 的 tuple,沒有另立具名常數。原因是標頭那組要回報版本,這兩處不用,所以我不算不一致。

**不計入的附帶觀察(給編排者,非本審查範圍)**
- `impact-hook.py` 有兩句說明還是舊說法,這份 diff 沒改到:第 527 行「尾加動手前分析指令」,第 610 行「不說「動手前」」。測試的說明已改成「對照指令」。
- 在我匯出的 HEAD 副本上,`generate.py --check` 因 `risk-review-zh.svg` 失敗,重跑產生器後 `risk-review` 兩張與提交版不同。這份 diff 沒碰那兩張圖,也沒改到它們的場景;我沒有回到基底版本確認是何時開始的。

我只刪了自己那一層臨時目錄,repo 裡的檔案沒有改動。

不對齊共 0 條,其中 major 0 條
