severity: clean

我沒找到修補造成的回歸,也沒找到作者沒看到的 bug。修補只有三處:`_evidence_sort_key` 加優先層、`_lint_wt_reap` 改順序、`evidence-pack` 的說明字。我只深查了這三處,r4-pkg-src.patch 的其餘 1600 多行(secret-scan --json 八種狀態、靜音開關、其他工單項)這輪沒逐 hunk 讀,列在未驗範圍。

## 已驗主張(同一案例,修前與修後都跑過)

**C1:同一密鑰來源裡,已放行的命中排在沒放行的後面,所以兩道截斷(筆數上限、位元組二分)先刪放行的。**
- input:2100 筆放行(檔名 `aa/…`)加 3 筆真命中(檔名 `zz/…`),另一組是 30 筆放行加 3 筆真命中、上限只放得下一部分。
- expected:真命中 3 筆全留,被刪的都是放行的。
- case_source:作者的 `t_evidence_pack_cut_waived_first`,我另做了變異。
- 修後(cde8edea3):`python3.14 scripts/test_lumos.py -k t_evidence_pack_cut_waived_first` 通過。
- 變異(把 `_evidence_sort_key` 裡 `1 if it.get("waived") is True else 0` 拿掉,清了 `__pycache__`):3 條斷言翻紅,真命中全被擠掉(`real=0 waived=10 2452 2652`)。所以這支測試抓得到這個壞法,不是結構檢查。
- 修前版本(9234b8737):`git checkout` 後 `-k` 選中 0 個測試(這支測試在修前不存在)。修前行為只有程式 diff 可對照:排序鍵沒有優先層,放行與真命中照檔名混排。修前結果:未判定,因為沒有修前可跑的案例。
- attribution:有證據的修復效果,指的是變異翻紅這一點。

**C2:`_lint_wt_reap` 先收工具程序群組、再刪借用者的暫存資料夾,跟 `_evidence_pack_on_force` 同順序。**
- input:登記表放一個假程序 pid 999999991 與借用資料夾,兩個函式各跑一次,記錄呼叫順序。
- expected:`["kill", "borrowed"]`。
- 修後:`-k t_lint_wt_reap_kill_before_borrowed` 通過。
- 變異(把 `_lint_wt_reap_borrowed(reg)` 搬回 kill 之前):翻紅,順序變 `['borrowed', 'kill']`。
- 修前:同 C1,測試不存在,未判定。
- 相鄰路徑 `t_lint_wt_reap_borrowed_dirs` 和 `t_lens_evidence_waived_section_cap` 在修後版本通過。
- 順序改動後,`_kill_proc_group` 內部已吞掉 `ProcessLookupError`、`OSError` 和 `AttributeError`,所以殺不到不會讓後面的 rmtree 被跳過。

**C3:`evidence-pack` 的 `--help`、`lumos --help` 子命令列與家節點職責句寫明三個來源。**
- 只有文字改動,`t_evidence_pack_help_three_sources` 通過。這條不涉行為。

## 檢查過、確認不是 bug 的疑點
- 同六欄同指紋的兩筆,一放行一沒放行:去重鍵不含 `waived`。新排序讓沒放行的先進,所以保留的是沒放行那筆,偏保守,不會把真命中吞成放行。
- 六欄相同、指紋不同的撞號:編號尾碼 `-2`、`-3` 依排序後的順序給。若某筆從沒放行變成放行,它的編號可能從 base 變成 `-2`。編號只在單一份證據包內對應,沒有跨輪引用,所以沒有具體失敗場景,不交。
- `_evidence_cap_secrets` 的筆數上限用的是已排好的順序,所以放行的在尾端先被刪。`by_row[secret-scan]` 在條目存在時一定有狀態列(`_evidence_pack_rows` 會補),沒有 KeyError 路徑。
- `_evidence_cut_tail` 的二分搜尋:放行排尾端不影響「條目越多位元組越大」,上下界不變。

## manifest 判定
- `scripts/lumos:62052` 的「共享狀態有沒有鎖保護?」是併發類題目,這個 repo 判範圍外,標誤報。

## 圖譜固定席(逐條答)
- `Systems/guard-kill.md`:管 rc 優先序與 guard kill --json 純度。這份修補沒動 guard kill 程式,不影響。
- `Systems/lumos-cli-read.md`:管 search 排除 superseded 的行為。修補沒碰 search 路徑,不影響。
- `Systems/bound-tests-gate.md`:管合約綁定測試的逐支真跑。修補沒動這道閘,不影響。
- `Systems/lumos-cli-lifecycle.md`:管 re-inject 的 sentinel 外內容保留。修補沒碰 re-inject,不影響。
- `Systems/測試假綠形態.md`:要求還原翻紅釘要有前置斷言證明現場成立。作者的兩支守衛測試本身是行為斷言。我實測還原後確實翻紅,符合這條。
- `Systems/design-loop.md`:管設計審處置閘,與這次的代碼修補無關,不影響。
- `Systems/pitfalls-code-loop.md` 與 `Systems/loop-convergence-recording.md`:這份修補沒動審查迴圈記帳邏輯,不影響。
- 超出上限、只列名的節點:沒逐條答,列為未驗。
- 「這次新增的殘留」那題:編排者已查,這條分支沒有新增殘留,答「無」。

## 三問
- 原問題的修復效果:C1 與 C2 有變異翻紅的行為證據,修前案例不可跑,所以修前對照未判定。
- 修補處相鄰路徑是否仍成立:成立,相鄰測試通過,`_kill_proc_group` 的例外已吞掉。
- 新發現同案例修前後結果:沒有新發現。

## 未驗範圍
- r4-pkg-src.patch 的其餘部分:secret-scan --json 八種狀態與靜音開關、二分截斷的上下界在 1 MB 邊界的行為(只看了 cut_tail 本體)、分岔點設定讀不出時的退路、`--out` 落點檢查、sha256 共用函式與 lintproj 殘骸清掃。
- 我沒有重新跑 `t_secret_scan_json_usage_errors`,也沒有做大型與深層巢狀輸入的效能檢查。

我已用 `rm -rf /tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/正確性-sonnet` 刪掉自己的暫存目錄,別席的目錄沒動。

最高嚴重度:clean
