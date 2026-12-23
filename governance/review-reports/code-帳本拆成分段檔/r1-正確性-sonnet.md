severity: minor

沒有找到 blocker 或 major。找到兩條 minor:一條是推送前規格閘漏問「帳缺了一塊」,一條是 `ledger cat` 接 `head` 會噴錯。

## 發現

### F1　`spec-gate --push-check` 不先問帳壞沒有,分段不在磁碟上時照樣放行
severity: minor
blocking: 否
引句:「帳壞就印擋下訊息、回 True。處置閘、記通過、留痕檢查、規格閘、loop next 共用。」
依據: repro: 臨時 repo 啟用分段帳,提交一個審查分段後跑下面指令(`r` 是臨時 repo,`lumos` 是本分支的 `scripts/lumos`)
```
$ git -C r sparse-checkout set --cone docs/x-knowledge
$ lumos --vault r/docs/x-knowledge spec-gate --push-check HEAD~1..HEAD --repo r
[spec-gate 推送前] 選擇點:這次不用處置(…)
rc=0
$ lumos ledger cat canary --repo r
擋下:帳讀不到:git 裡有、磁碟上沒有 1 個分段(例 docs/.ledger/canary/20261223T093144899063Z-314eedea.jsonl)…
rc=2
```

- **位置:**`scripts/lumos` 的 `_spec_gate_push_check`(約 19745 行)經 `_spec_gate_push_ctx` 走到 `_spec_gate_ledger_index`(約 19381 行),這條路沒有呼叫 `_ledger_gate_blocked`。
- **原因:**部分簽出或 `rm -rf docs/.ledger` 之後,磁碟上沒有 `.ledger`,`segments()` 就不對照 git 索引,只讀舊帳,也不出聲。
- **後果:**只記在分段裡的風險低留痕會被當成沒有。這份計劃的條款測試整個不跑,只可能印一句「找不到規格閘留痕」(進行中的計劃才印)。我另外直接呼叫 `_spec_gate_push_ctx` 確認過,分段裡那一列不在回傳結果中,`err` 是 None。
- **為什麼只算 minor:**推送掛鉤對分支 ref 接著會跑 `code-loop check`,那支有問帳壞,所以經掛鉤的推送仍會被擋。這一點是讀 `scripts/hooks/pre-push` 約 690 到 710 行判的,沒有實跑整個掛鉤。單獨跑 `--push-check` 則不符合計劃 S20「會放行的入口擋下」。
- **測試:**`t_lsplit_missing_on_disk` 沒涵蓋這個入口。
- **修法:**在 `_spec_gate_push_check` 開頭問一次 `_ledger_gate_blocked`,回 1。

### F2　`lumos ledger cat` 接 `head` 這類提早關管線的指令會噴堆疊
severity: minor
blocking: 否
引句:「sys.stdout.buffer.write(raw)」
依據: repro: `/usr/bin/python3 scripts/lumos ledger cat canary --repo . | head -c 200`(在本 worktree 跑)
```
  File ".../scripts/lumos", line 2789, in cmd_ledger
    sys.stdout.buffer.write(raw)
BrokenPipeError: [Errno 32] Broken pipe
```

`ledger cat` 是手冊叫人用來「接 grep」看帳的指令,帳有好幾 MB。接 `head` 或 `grep -m1` 時,結果拿得到,但後面跟一大段堆疊。上面那次是 3.9 跑的,寫出那一行沒有任何 `BrokenPipeError` 的接法,換版本行為相同(3.14 沒有另外實跑)。

## 證據包逐筆
- 誤報: E0512dcdfffa6, Eb879d621c299, E60fd1d1222b4, Efeac98c6dede, E1a43da7547e8, Ef1e18ed50222 理由:這些開檔不是立刻關閉、用 `with` 關閉,就是把控制權交給呼叫端的 `with`。
- 誤報: E31547009a962, E33e6a9e98722 理由:`_LedgerBook.open` 先開舊帳再讀分段,讀分段丟例外時代號要等回收才關;短命的命令列程序裡沒有可觀察的後果。
- 誤報: Efd5da2dd1c6e 理由:改動沒有事件迴圈或非同步程式。
- 誤報: E876b46d7022a 理由:對外只多了本機子程序(git、`ledger cat`),`merged()` 有給 120 秒逾時。

## 角色卡與圖譜鏡頭
- **be-api-compat:**舊版讀新帳靠說明行擋下;沒啟用的專案仍寫舊帳。沒有新發現。
- **be-authz:**沒有端點或資料授權面,不適用。
- **圖譜固定席:**派工尾端沒有附任何節點,沒有逐條可答。

## 查過、沒立案
- **「最後一筆」的先後:**同一工作樹只會續寫檔名最大的分段,暫存過或頂端動過就開新檔。不同工作樹長時間沒提交的分段,併回來後可能出現時間較晚的紀錄排在前面;我找不到會讓同一迴圈或同一分支的閘因此判錯的具體情境。
- **把舊帳當路徑用:**掃過拿 `_LedgerBook` 當路徑屬性用的地方,沒有看到會丟 AttributeError 的。

## 讀了什麼
- **細讀:**`scripts/lumos` 的分段帳核心整段,以及主要的讀寫呼叫端(規格閘推送檢查、合併側、簿記檔、逃逸、審查帳讀法)。
- **只掃或用搜尋抽查:**`scripts/lumos` 其餘 hunk(沒有逐一看完)、`governance/` 外部腳本、手冊與圖譜筆記。`scripts/test_lumos.py` 只看了兩支 `t_lsplit` 和原始碼掃描那支的開頭。
- **沒跑:**任何測試。

臨時目錄 `/tmp/lumos-seat-work/code-帳本拆成分段檔/正確性-sonnet` 已刪。repo 的 `git status` 和開工時一樣。

模型 ID:claude-sonnet-5-6
