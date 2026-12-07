severity: minor

審查範圍:r4-delta 全部 hunk(重點在 `tg-call` 重寫、樣式檔與殘骸清理、RETIRE-IF 的放行率分子、彙總事件)。以下三條判讀都對照過主線程式碼,佐證用 `file:` 標。

1. 放行率分子靠 `origin`/`acked` 判「人確認過」,`lint-waive --ack --all` 一次就能把整批 AI 放行算成人確認
severity: minor
blocking: 否 — 縱深防禦類:放行本身仍要互動終端答 y 才記 human,而且這條只影響日後「撤回 C# 比對」的度量判斷,不影響單次推送的擋與放;不改,實作者也不會做出壞系統。
攻擊路徑:
- 誰:使用者本人,或照 doctor、擋下訊息提示操作的 AI。
- 從哪:`lumos lint-waive --ack --all`。擋下訊息與 doctor 都主動印這個整批指令。
- 送什麼:對還沒逐條看過的 `tq/*` AI 放行,一次整批標看過。
- 拿到什麼:這些放行在 RETIRE-IF 裡被算成「人確認過」。分子被灌高,八成門檻可能提早成立,觸發整段撤回或降級。
- 這類操作是非刻意的照常操作,所以不算範圍外。
引句:「分子只算人確認過的放行:** 分母集合裡、放行檔 `.lumos/lint-waivers.json` 有那個指紋的紀錄,而且那一筆 `origin` 不是 `ai`」
file: `scripts/lumos:46711`(`cdd0f361d`,`/Users/enzo/harness/lumos-csharp-l2b`):`_lint_waiver_ai_unacked` 只看 `origin == "ai"` 且 `acked is not True`。
file: `scripts/lumos:46745`(`cdd0f361d`):`--ack --all` 是整批標看過。
這是推論,不是可利用的洞。要補的話,Verification 把「acked 全在同一時間點」另列一個數,不併入撤除判斷。

2. 缺 `origin` 欄的舊放行紀錄一律當人放的
severity: minor
blocking: 否 — 只有推論,沒有可走通的攻擊路徑:`tq/*` 規則是這份新加的,舊版工具不認得,舊紀錄不會出現在 C# 的分母集合裡。
攻擊路徑(推論):
- 誰:用落後版安裝版 `lumos` 的 AI。
- 從哪:`lumos lint-waive`。
- 送什麼:手給 `tq/` 指紋。
- 拿到什麼:紀錄沒有 `origin`,被當成人放。
- 前提:指紋要先出現在被擋下事件裡,而 C# 事件只有新版會產生,所以走不通。
引句:「缺 `origin` 欄的舊紀錄照主線 `_lint_waiver_ai_unacked` 當人放的」
這跟主線慣例一致,不需動作。

3. C# 殘骸清理改呼叫 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)`,清理範圍不會掃到別人的目錄
severity: minor
blocking: 否 — 已讀,範圍有界。這條寫成 minor 只是記下一個前提,不是洞。
我讀過函式本體:
- 它只掃 `tempfile.gettempdir()` 底下 `前綴*` 的目錄,而且修改時間超過一天、沒有保留標記的才處理。
- 它只在目錄底下有 `wt` 時才呼叫 `git worktree remove`,否則只做 `shutil.rmtree`,不跟捷徑。
- C# 入口自己的暫存目錄沒有 `wt`,所以只會走 rmtree。
- 前綴撞名:主線現有前綴是 `lumos-choice-`、`lumos-ckshard-`、`lumos-wt-`、`lumos-trx-` 等,沒有一個以 `lumos-tg-` 開頭,也不被它包含。
- 掃描暫存檔的檔名用路徑序號(`<序號>/new`、`<序號>/old`),不用外來檔名,所以檔名帶空白、中文、`..` 都進不到暫存路徑。
- 前提是實作時 `_TG_CS_TMP_PREFIX` 的值不要被另一個以同字串開頭的前綴蓋住。這點是落地時要確認,不是設計缺口。
引句:「由下一次 C# 入口呼叫的 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)` 一天後收」
file: `scripts/lumos:29370`(`cdd0f361d`,`/Users/enzo/harness/lumos-csharp-l2b`)。

逐類結論:
- ①提示注入:已看,無。C# 檔名、規則、訊息、`symbols` 都經 `_tg_cand` 的 `_out_clean` 清過,印出時再經 `_lint_show`。事件裡的 `path` 取自 `_tg_cand` 清過的檔名,寫進帳是 JSON 序列化,到期重看用 `git log -- <路徑>`,在 `--` 之後。
  file: `scripts/lumos:58824`、`scripts/lumos:90954`(`cdd0f361d`)。
- ②讀寫與執行越界:已看,無。
  - `git grep -z -l -F -f <樣式檔>` 用固定字串、樣式檔在 `TemporaryDirectory` 內、不放命令列,沒有 shell 插值。
  - `tg-call` 的正則由具名常數寫進靜態 YAML,不含外來字串,也不執行被審 repo 的檔。
- ③非刻意繞過:已看,只有上面第 1、2 條。放行檔讀不了時記 `noted` 且不進分母,推送照擋,沒有繞過;`blocked` 對 `warn`、`block` 的分流也沒留一步走過的縫。

最嚴重等級:minor;blocking 共 0 條。

圖譜節點(`test-guard`、`規格閘`、`pitfalls-lint-adapter`、`pitfalls-code-loop`):這次沒有節點內容附上,也沒有合約行可對。這份設計只在新增告警閘那段加 C# 結果,不改這些節點的現有擋與放行行為,所以判不影響。

臨時目錄 `/tmp/lumos-seat-work/CSharp測試比對/資安-sonnet` 已刪。
