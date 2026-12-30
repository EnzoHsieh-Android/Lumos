severity: minor

## 架構對齊審查報告

整體沒有重大問題:欄位、tags、段落順序、內文的 `REVISIT:` 寫法都跟鄰居 Issue 一致,PITFALL 的必有鍵(出處、根因、repro)齊全,`[不適用:]` 也點名了測試抓到真 bug 的情況。以下四條是小問題。沒有跑任何測試,也沒有改檔。

### F1 「輸出沒講原因」容易讀成 lumos 沒印原因
severity: minor

引句:「其中一份的壞法全記成跑不出結果、少一筆抽查紀錄,輸出沒講原因」
引句:「輸出沒有印出跑不出結果的原因。」

依據: `scripts/lumos` 的 `finish`(約 116307 行起)每個壞法都會印 `跑不出結果:{reason}`。開樹失敗時的 reason 是 `worktree add 失敗: …`(`cmd_guard_kill` 呼叫 `_kill_err_all`)。平行模式的主程序由 `_choice_shard_emit` 把子程序的每一行轉印出來。看不到原因的是測試的失敗訊息:`t_choice_kill_parallel_audit_per_shard` 第一條斷言只附含覆蓋字樣的 stderr 行、`r.stdout[-600:]` 和 `r.stderr[-300:]`。

失敗情境:下一個 session 以為 lumos 本身把原因吞掉,跑去 `cmd_guard_kill` 加列印。

建議:兩處都改成「那支測試的失敗訊息只附輸出尾段,看不到跑不出結果的原因」。

### F2 點名的考題沒有涵蓋整句宣稱,其中一支也沒給函式名
severity: minor

引句:「先前殺掉過的紀錄也不會蓋過它。」
引句:「守這件事的考題:`t_cs_choice_compile_fallback`(記成跑不出結果之後,推送前判定會擋)、test_113 裡 S10」

依據: 程式行為本身是對的:`_choice_disposition` 只看 `evs[-1]`;`_choice_push_judge` 把 `no_result` 歸到跑不出結果並擋下。`t_cs_choice_compile_fallback` 走的是 C# 的壞法編不過,帳上只有一筆紀錄,它證明 `no_result` 會擋,沒有經過開樹失敗,也沒有先殺掉、後跑不出結果的序列。S10 是 `t_choice_kill_parallel_launch_error` 的最後一案,它證明開樹失敗時該份記 `no_result`、另一份照跑完、rc 2,但不碰推送前判定。

失敗情境:有人以為舊的殺掉紀錄不蓋過這件事有考題守著,改 `_choice_disposition` 的取法後只跑這兩支。另外 `-k S10` 比對的是函式名,找不到那一案。

建議:S10 寫成函式名 `t_choice_kill_parallel_launch_error`。不蓋過的那半句註明依據是 `_choice_disposition` 只看最新一筆,這兩支考題沒有涵蓋(或另指一支真的有涵蓋的,我沒有逐支找過)。

### F3 「測試不穩定那張卡」沒有指向,讀者找不到
severity: minor

引句:「REVISIT:2027-01-31 看這兩件修了沒(併進測試不穩定那張卡)」

依據: 在 `docs/lumos-toolchain-knowledge` 搜「測試不穩定」「不穩定…卡」,指這件事的只有這一行本身。CLAUDE.md 要求寫給沒有脈絡的人讀得懂。

失敗情境:到期時沒人知道是哪張卡、在哪裡,可能兩邊各做一次或都沒做。

建議:圖譜裡有對應節點就寫 `[[連結]]`,沒有就刪掉括號。

### F4 沒有連到同一支測試、同樣症狀的既有 Issue
severity: minor

引句:「有一組分片紅在 `t_choice_kill_parallel_audit_per_shard`」

依據: `Issues/選擇點平行抽查測試在CI偶發覆蓋分析失敗.md`(resolved)是同一支測試,症狀同樣是少一筆抽查紀錄。兩者根因不同(那篇是共用覆蓋快取),所以不算重複,但兩篇沒有互相指到。那篇的〈再撞到時看什麼〉只教找 `覆蓋分析失敗——`。

失敗情境:下次紅在這支時只查到舊的那篇,或把已解決的那篇當成復發。

建議:新篇加 `related:` 或在〈症狀〉寫 `[[Issues/選擇點平行抽查測試在CI偶發覆蓋分析失敗]]`,一句講怎麼分辨:覆蓋分析失敗對上跑不出結果。

### 查過且對得上的部分
- **開樹失敗記成跑不出結果:**`_isolated_worktree` 回 `ok=False`,`_kill_err_all` 記 `error`,`_choice_kill_judge` 轉成 `no_result`。
- **推送前擋下:**`_choice_push_judge` 與 `_choice_push_verdict` 會把它列進擋下清單。
- **重跑不會被略過:**`_choice_kill_pick` 只沿用 `survived`,不沿用 `no_result`。
- **推測有沒有寫成事實:**根因已標明是推的、沒有直接看到,沒有這個問題。
- **無法由本席查證:**線上 run 的結果、雲端各 27 次、本機 1688 次小實驗的數字與錯誤訊息。
- **重複:**Issues 裡沒有另一篇記 git 同時開工作樹互撞。
- **帳本檔:**是機器產生的兩行,沒有意見。
