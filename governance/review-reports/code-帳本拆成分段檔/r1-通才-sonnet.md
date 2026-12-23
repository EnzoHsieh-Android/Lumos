severity: major

**F1**
severity: major
blocking: 是
引句:「lone = [ln for ln, t in enumerate(src.split("\n"), 1) if re.search(r"\.legacy\b", t) and "self.legacy" not in t and "book.legacy" not in t and "b.legacy" not in t」

位置:`scripts/test_lumos.py` 的 `t_lsplit_no_direct_open` 與 `_lsp_name_hits`(約 233762–233812 行)。

S9 是「不准有第二條直接開舊帳的路」的唯一機械守衛,有兩個洞,我各改壞一次,測試都照綠:
- **洞一:用 `book.legacy` 繞過。** 把 `_codeloop_read_from_ledger` 改成 `book = _ledger(...); path = book.legacy`,留痕檢查從此只讀舊帳,分段裡的通過紀錄全看不到。凡是變數叫 `book`、`b` 或 `self` 的 `.legacy` 都被放行,而 `book` 正是這份改動裡最常用的把手名字。
- **洞二:用 `_LEDGER_FILES[...]` 取檔名。** 把 `_lint_new_kind_counts` 改成 `Path(repo_root) / "docs" / _LEDGER_FILES["governance"]`。守衛只認四個檔名字串與 `GOV_LOG_NAME`、`GOV_LOG_REL`,不認這個字典,健檢計數就靜靜少算分段。

之後任何人這樣寫一支新讀者,就是少讀一筆,而且沒有東西會紅。這正是本次最該防的事。`Systems/分段帳` 的 PITFALL「在帳本區以外直接開舊帳檔」綁的就是這支測試,效力比它宣稱的弱。

修法:`.legacy` 與 `_LEDGER_FILES` 的使用也改用語法樹,按「所在函式」列名單。

依據: repro: 在 `git clone --shared` 的複本裡分別套上述兩個改壞,跑 `python3.14 scripts/test_lumos.py -k t_lsplit_no_direct_open`
```
(洞一)  ✓ S9 沒有繞過把手去拿舊帳檔
        ✓ S9 對照:新寫一處直接開檔抓得到、有行號
        5 passed, 0 failed
(洞二)  5 passed, 0 failed
```

**F2**
severity: minor
blocking: 否
引句:「raise self._bad(f"{where} 不是這一版 lumos 認得的分段檔名:"」

帳壞時有三個指令直接噴 Python 堆疊,沒有走「讀不到」或「寫不進去」的講法。在 `docs/.ledger/canary/` 放一個 `bad.jsonl` 就能重現:
- `loop list`:在 `cmd_loop_list` 裡,`path.exists()` 回 True,接著 `read_text` 丟 `_LedgerDamaged`,沒人接。治理分段壞掉時同樣會噴。
- `severity-check`:`cmd_severity_check` 同樣的形狀,回傳碼是 1,不是它約定的 2。
- `loop escape <編號> --stage … --severity … --desc …`(手動記帳):讀審查帳那段沒接例外,計劃範圍 1 要求的「寫不進去」訊息沒有出現。

三個都沒有放行任何東西,所以列 minor。

依據: repro: `python3.14 scripts/lumos loop list`(另兩支同樣前置)
```
== loop list rc=1 tb=1
_LedgerDamaged: docs/.ledger/canary/bad.jsonl 不是這一版 lumos 認得的分段檔名:不是 lumos 寫的就移走它
== severity-check --loop a --round r1 --auditor x rc=1 tb=1
== loop escape zz --stage CI --severity major --desc dddddddddddd rc=1 tb=1
```

**F3**
severity: minor
blocking: 否
引句:「path = _ledger_target_or_none(docs, "governance")」

治理帳壞掉時,`code-loop skip` 仍回 0,並印「刻意跳過審查,已留痕」。實際上治理帳一筆都沒寫:`_codeloop_gov_log` 拿到 None 就靜靜 return,只有本機標記檔寫了。

後果是本機推送放行,線上檢查讀治理帳卻找不到紀錄而擋下。標準錯誤有一句「分段帳有問題」,但最後的成功訊息與它相反。`pass` 有先問帳壞沒壞,`skip` 沒有。這個方向是往擋的錯,所以列 minor。

依據: repro: `mkdir -p docs/.ledger/governance; echo x > docs/.ledger/governance/bad.jsonl; python3.14 scripts/lumos code-loop skip --note n2`
```
⚠ 分段帳有問題:docs/.ledger/governance/bad.jsonl 不是這一版 lumos 認得的分段檔名:…
⏭ code-loop skipped:刻意跳過審查,已留痕(…)——n2
(事後 grep 治理分段裡的 n2:0 筆)
```

**F4**
severity: minor
blocking: 否
引句:「if (rel in _BOOKKEEPING_FILES or rel.startswith(_LEDGER_SEG_REL)) and rel not in dirty:」

記完 `skip` 或 `pass` 後印的提交指令,會把 `docs/.ledger/` 底下任何未提交的檔都列進去,包括讀取端認定是帳壞的雜檔。

照貼就把 `bad.jsonl` 提交進版控,之後每個簽出這個版本的人,會放行的入口全部被擋。`skip` 不先檢查帳,所以走得到這裡。修法是只列檔名符合分段格式的檔,外加 `FORMAT` 與 `.gitattributes`。

依據: repro: 同 F3 的前置,輸出的指令裡含雜檔
```
git add -- docs/.ledger/governance/20261223T093350050212Z-5930722b.jsonl docs/.ledger/governance/bad.jsonl && git commit -m 'chore(lumos): 記錄代碼審跳過' -- …
```

**證據包逐筆判讀**
- 誤報: E0512dcdfffa6, Eb879d621c299, E31547009a962, E60fd1d1222b4, Efeac98c6dede, E1a43da7547e8, Ef1e18ed50222 理由:分別是開完立刻關的獨佔建檔、說明文字、方法定義行,以及用 `with` 管住的開檔。
- 誤報: E33e6a9e98722 理由:`_LedgerBook.open` 開了舊帳後,若 `_seg_bytes` 丟例外,確實沒有明寫關檔。但這是短命的命令列程序,參照一放掉就釋放,講不出失敗情境。
- Efd5da2dd1c6e(py-eventloop):不適用,改動沒有 asyncio。
- E876b46d7022a(py-external):新增的子程序呼叫(`merged()`、`_lens_git`)都有逾時,`merged()` 失敗時印標準錯誤並回空清單,只影響週彙總與離線統計。沒有發現問題。
- secret-scan 是「沒檢查」,不能當成乾淨。

**圖譜鏡頭**
派工尾端沒附固定席節點(鏡頭計算超時),沒有逐條必答的項目。順帶核對了新筆記 `Systems/分段帳`:「留痕檢查回 2 會被掛鉤放行」那條與程式一致(帳壞回 1);「直接開舊帳檔」那條見 F1。

**讀過哪些**
- **細讀:** `scripts/lumos` 的差異(帳本區、各讀寫點、啟用、竄改比對、閘入口)、`governance/` 的腳本、兩支技能手冊的差異、`test_autonomous_loop.py`、設計計劃。
- **只掃過:** `scripts/test_lumos.py`(細看 S9、S10、S11)、其他圖譜筆記、`verdict.json`、四本舊帳的說明行。
- **沒做:** 沒跑整套測試,只跑了 `t_lsplit_no_direct_open`。
- **順序:** 分段排序與跨分支合併的先後,除計劃〈天花板〉已承認的以外,我沒找到單一工作樹內會排錯的路徑。

臨時目錄 `/tmp/lumos-seat-work/code-帳本拆成分段檔/通才-sonnet` 已刪除,原 repo 沒有改動。

模型 ID:`claude-sonnet-5-6`

最高嚴重度:major
