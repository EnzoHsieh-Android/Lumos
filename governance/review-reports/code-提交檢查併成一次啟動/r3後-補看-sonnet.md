severity: clean

沒有發現。把 `commit-checks` 登記在 `EVIDENCE_FREE` 是對的。

## 1. 登記在「不需要證據」對不對:對

- **掛鉤的正常叫法不經過證據閘。** `_cli` 看到 `sys.argv[1:2] == ["commit-checks"]` 就進 `_commit_checks_fork`。母程序用 `os._exit` 結束,不呼叫 `main()`,所以不會走到 `_evidence_gate`。
- **母程序不讀也不寫證據。** `_commit_checks_start`、`_one`、`_judge`、`_say` 只碰掛鉤接好的管道、檢查清單和子程序輸出。掛鉤裡那段證據檢查(`_lumos_ev_old`、`_lumos_ev_slim`)是 shell 做的,在呼叫主程式之前,不歸這張表管。
- **這筆登記實際只影響兩件事:**
  - 別種寫法,例如 `lumos --vault X commit-checks`。它會走到 `main()` 的閘。沒登記時,在瘦工作樹會印「沒登記要用哪些審查證據」;登記後印的是正確的「只給提交前掛鉤用」,兩者離開碼都是 2。
  - 守衛 `t_evsp_registry_guard`。`commit-checks` 是解析器裡真的子指令,少登記會被點名「沒登記:commit-checks」。
- **不該放別組:**
  - `EVIDENCE_NEEDS`:它不用證據。
  - `EVIDENCE_PUSH_HOOK`:它不是推送掛鉤叫的,擋不擋由各子程序自己的指令名決定。
  - `EVIDENCE_NEVER_BLOCK`:它不是修安裝用的指令,也不需要豁免。

## 2. 沒取出證據的工作樹提交:行為跟一道一道跑相同

- **每道檢查照常過閘。** 子程序從 `_commit_checks_fork` 返回後,帶著換過的 `sys.argv` 走 `main()`,用自己的指令名進 `_evidence_gate`。離開碼規則因此不變:`home check`、`note-shape` 擋下回 1,`lint` 回 2,兩道只提醒的照舊不擋。
- **沒有鎖或狀態從母程序帶下去。** 母程序從沒呼叫過閘,分出子程序時 `_EVIDENCE_HELD` 和 `_EVIDENCE_TREES` 都是空的。
- **鎖會放掉。** 子程序的鎖在分出之後才拿,走 `_cli` 的 `finally: _evidence_release()`。`os._exit` 只用在母程序,以及子程序還沒進 `main()` 前的失敗路徑,這兩處都沒持鎖。

實驗用暫時的小 repo,稀疏取出後 `git ls-files -t` 顯示 `S governance/review-reports/loopA/r1.md`,每個情境用真的掛鉤 `git commit`,併跑與 `LUMOS_COMMIT_SEQUENTIAL=1` 各跑一次:

| 情境 | 併跑 | 一道一道跑 |
|---|---|---|
| 健康的瘦樹,只改 README | rc=0,無輸出 | 相同 |
| 健康的瘦樹,筆記格式不過 | rc=1,格式檢查訊息 | 相同 |
| 補取模組指紋不合,改 README | rc=1,`擋下:[證據補取] … 配套版本不一致:evidence_sparse.py` | 相同 |
| 補取模組指紋不合,改筆記 | rc=1,同一訊息包在「這篇筆記的格式檢查沒過」裡 | 相同 |

另外把登記拿掉再跑併跑(改筆記那個情境),結果不變,證實併跑路徑不看這筆登記。

沒有實測「真的把證據補取回來」和鎖競爭這兩條,上面關於鎖的結論是讀程式得出的。

## 3. 其他「全部指令」清單:沒有漏

- **登記表對解析器:** 用 `python3.14 -I` 小腳本攔下解析器比對,結果是 `tops 119 leaf 199`、`missing set() extra set() both set()`。
- **說明與文件:** 以下幾處都已列到 `commit-checks`:
  - `scripts/lumos` 的指令用途說明表和解析器的 `help`
  - `skills/lumos-project-notes/reference.md` 的子命令全覽(頂層命令數寫 119,與解析器一致)
  - `commands/08-自動跑的.md`
  - `Systems/提交檢查併跑`
- **精簡版:** `scripts/slim-gen.py` 的 `_FULL_ONLY` 會剝掉 `_cli` 裡那段入口。表裡多出的這個字串不會碰到 `test_027_slim_uninstall.py` 檢查的兩個樣式(`== ["commit-checks"]`、`def _commit_checks_fork`)。我沒有實際產出精簡版。

我沒跑 `scripts/test_lumos.py`,守衛的「登記表跟解析器一致」那一項是用上述腳本等效重做的。

## 狀態

- 我沒有改 repo。`git status` 仍是開工時那三項,其中 `scripts/lumos` 的改動就是這次的一行,還沒提交。
- 暫存目錄 `/tmp/lumos-seat-work/code-提交檢查併成一次啟動/r3後-補看` 已刪。
- 相關檔案:
  - `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/lumos`
  - `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/hooks/pre-commit`
  - `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/scripts/lumos_tests/test_evidence_sparse.py`
