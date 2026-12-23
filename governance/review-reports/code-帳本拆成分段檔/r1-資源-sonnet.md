severity: minor

審查結果:沒有找到 blocker 或 major,有 5 條 minor。實測過的檔案代號都有關。大輸入下會變慢,但我量到的幅度不足以讓閘誤擋或誤放。

量測條件:臨時 clone,灌 5,000 個治理分段,量的時候機器負載約 20–28,毫秒數偏高,只能當上限參考。

---

**F1 — 問不到 git 索引時,缺分段的檢查安靜跳過,放行入口會照過**

severity: minor
blocking: 否
引句:「idx = self._index_names() if ask_git else None」
依據: repro: 臨時 repo 啟用分段帳、提交一個分段後刪掉磁碟上的檔,讓 `git ls-files` 回 None(模擬逾時或非零離開),呼叫 `_ledgers_damage`
```
B1 git 正常: git 裡有、磁碟上沒有 1 個分段(例 docs/.ledger/governance/20261223T094929
B2 ls-files 逾時(回 None): None
```
- 位置:`scripts/lumos` 的 `_ledger_index` 與 `_LedgerBook.segments`。
- 路徑:`_lens_git` 逾時(20 秒)或回非零時,`got=None`,而且被記進 `_LEDGER_GIT_MEMO`。`segments()` 看到不是 set 就直接略過缺檔比對,標準錯誤也不講。
- 後果:`_ledgers_damage` 回 None,處置閘、記通過、`code-loop check` 在少讀分段的情況下照常判。
- 觸發要兩件事同時成立(分段真的缺,而且 git 剛好答不出來),所以列 minor。
- 計劃〈範圍〉4 寫「會放行的入口與寫入一律問」,程式沒有處理「問了但沒答案」。

**F2 — 只是組提示訊息就會在磁碟建出空分段**

severity: minor
blocking: 否
引句:「p = _ledger_target_or_none(book.docs, "governance")」
依據: repro: 啟用後的臨時 repo 只呼叫一次 `_gov_ledger_append_at(root)`
```
A: 只組訊息 -> docs/.ledger/governance/20261223T094929771098Z-0cdc08e3.jsonl [('20261223T094929771098Z-0cdc08e3.jsonl', 0)]
```
- `_gov_ledger_append_at` 呼叫 `target()`,而 `target()` 會用獨佔建檔真的開出新檔。
- `_situation_rule_locked_write` 在寫計劃之前就先組好補記訊息(`st.force_msg`),每次都走到這裡。
- 如果接著計劃寫入失敗(`_situation_rule_wrote_problem` 回 rc 2,印「計劃與治理帳都沒寫」),工作目錄仍多一個 0 位元組的未追蹤檔。
- 這次呼叫還在終止訊號的臨界區裡多開了幾次 git。
- 另一個情況:帳壞時它回的是資料夾名,訊息會變成叫人把一行「加到 `docs/.ledger/governance` 尾端」。這一點只讀程式判斷,沒有實跑。

**F3 — `merged()` 讀不到帳時,下游當成零筆;逾時又不照說明回空清單**

severity: minor
blocking: 否
引句:「r = subprocess.run([sys.executable, str(_LUMOS), "ledger", "cat", name, "--repo", str(repo)], capture_output=True, timeout=120, check=False)」
依據: file: `governance/autonomous_loop/run_ledger.py:21`
- 子程序超過 120 秒時丟 `TimeoutExpired`,這裡沒接,跟函式說明的「讀不到就往標準錯誤講、回空清單」不一致。`subprocess.run` 會殺掉直接子程序。
- 帳壞(rc 2)時回 `[]`:
  - `autonomous-loop.sh` 的 `consecutive_fail_days` 拿到空清單會印 `OK`,連兩天管線全失敗的喊人訊息不會發。
  - `replay_weekly` 會當成沒有任何 converged 迴圈,輸出裡的 `errors` 也不記。
- 原因只寫進 `finalize-*.err` 或 `replay-*.err`。這兩處是觀測工具,不是推送閘。
- 本條是讀程式推出的,沒有實跑。

**F4 — 分段多時每次讀寫的成本明顯高於計劃寫的數字**

severity: minor
blocking: 否
引句:「idx = self._index_names(fresh=True)」
依據: repro: 臨時 clone 灌 5,000 個治理分段,直接呼叫 `read_bytes`、`target`、`exists`,各取 3 次平均(未提交 / 已提交兩種狀態)
```
read_bytes: 187 ms / 228 ms
exists:      64 ms /  88 ms
target(write): 231 ms / 267 ms
new read peak MB 61.8(len 30.3);old read peak MB 26.6
```
- 計劃寫「每次寫多兩次 git 呼叫(約 20 毫秒)」、5,000 分段「讀一次約 0.1 秒,同一個程序只讀一次」。
- 實際上記憶體快取只省掉重開分段檔。每次讀仍要重讀 26 MB 舊帳、重掃 5,000 個 `stat`、重建索引集合,再接一份副本,讀取峰值約為改前的 2.3 倍。
- 每次寫會跑兩遍 `_on_disk()`(`target` 一遍、`enabled` 一遍),再開一次 `git ls-files`。
- 整體影響有限:`doctor` 全程 169 秒,帳本讀取合計約 3 秒。

**F5 — 「只取尾端」實際上把所有分段整批讀進記憶體**

severity: minor
blocking: 否
引句:「segs = self._seg_bytes(self.segments())」
依據: file: `docs/lumos-toolchain-knowledge/Projects/帳本拆成分段檔_計劃.md:78`
- 計劃寫「從最後的分段往前讀到夠為止」。`_LedgerBook.tail` 是先把全部分段讀完接好(還留在 `_LEDGER_SEG_MEMO`),才切 `segs[-cap:]`。
- 分段總量超過 24 MB 之後,健檢的帳增速那段,成本和記憶體會隨全部歷史一直長。改動前的 `seek` 寫法就是為了避免這件事。

---

**證據包逐筆判讀**
- `誤報: E0512dcdfffa6 理由:os.open 的代號當場 os.close。`
- `誤報: Eb879d621c299 理由:那一行是說明文字,沒有開檔。`
- `誤報: E31547009a962, E33e6a9e98722 理由:open() 把代號交給呼叫端用 with 收;只有 _seg_bytes 中途丟例外時靠引用計數回收,看不出實際後果。`
- `誤報: E60fd1d1222b4, Efeac98c6dede, E1a43da7547e8, Ef1e18ed50222 理由:都在 with 裡。`
- `py-eventloop`(Efd5da2dd1c6e):不適用,這次改動沒有事件迴圈。
- `py-external`(E876b46d7022a):新增的 git 呼叫走 `_lens_git`,有逾時;`merged()` 的逾時沒接,見 F3。

**圖譜固定席**

派工詞尾端沒有附節點,我在臨時 clone 自己跑了一次 `dispatch-lens`。判斷只依我讀到的 diff,節點全文沒有逐篇打開。
- `lumos-cli-read`(search 排除 superseded):不影響,diff 沒動搜尋。
- `guard-kill`(rc 優先序、`--json` 一行):不影響,只換了寫 kill 帳的目標檔,開不了檔仍只印警告。
- `design-loop`(處置閘第五步):第五步邏輯沒改,前面多了一道帳壞就擋。F1 是那道擋的缺口。
- `lumos-cli-lifecycle`(re-inject 保留標記外內容):不影響,`init` 只多了啟用分段帳與一句提示。
- `測試假綠形態`:這席沒有審測試,不判。
- `autonomous-loop-iteration`、`cross-family-audit`:受 F3 影響(讀不到帳時當成零筆),沒有合約行。
- `pitfalls-code-loop` 與「超出上限只列名」的其餘節點:沒有硬合約在這席重點上,沒有逐篇開。
- 殘留段:`governance/residual-index.json` 沒改,diff 裡的治理帳沒有新增 `residual-ask` 列。所以沒有換編號重問,也沒有第二代理要核。

**另外量到、不算發現**
`dispatch-lens` 對這段範圍跑了 291 秒;把 clone 裡的 `scripts/lumos` 換成改動前版本是 245 秒。兩者都遠超 45 秒預算,所以鏡頭超時不是這次改動造成的。兩次量測負載高、只各跑一次,差的那 46 秒我沒有歸因。

**讀了哪些**
- 細讀:`scripts/lumos` 的分段帳區塊、主要寫入點與讀取點;`governance/autonomous-loop.sh`、`autonomous_loop/` 與 `eval/` 的改動。
- 掃過:`scripts/lumos` patch 後段(有些輸出被截短,沒有逐行看完);計劃筆記只讀了相關段落。
- 沒讀:兩支測試檔、其他圖譜筆記、技能手冊。沒有跑任何測試。

臨時目錄已刪。

最高 severity:minor

模型 ID:claude-sonnet-5-6
