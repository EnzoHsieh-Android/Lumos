severity: major

### C1 補掃區間索引退回逐筆線性掃,S115 的測試照綠
severity: major
blocking: 是
引句:「跟提交模式重複、碰不碰新增行兩種比對都用排好序的區間索引查(代碼審 r2 r3:逐筆線性掃是平方級)」
- 修補把 `_ss_overlaps` 寫成 `bisect` 查索引,宣稱擋住 r2 r3 的平方級。
- 驗收條款 S115 要求「走訪新增區段的次數不超過 20000」。
- `t_secret_scan_multiline_index_linear` 只計數兩個輸入容器(`_SsCountDict.reads`、`_SsCountList.steps`)。`_ss_spans` 用 `sorted()` 複製成普通 list 之後,對索引的走訪都不計數。
- 改壞方式:把 `_ss_overlaps` 裡的 `bisect_right` 兩行換成 `return any(a <= e and m >= s for a, m in zip(spans[0], spans[1]))`。
- 重現:在 `scripts/lumos` 的複本跑 `python3.14 mut.py M14b-linear-scan ... t_secret_scan_multiline_index_linear`,輸出 `('t_secret_scan_multiline_index_linear', 0, [])`,測試全綠。
- 8000 段、8000 次查詢的微基準,bisect 版 0.0018 秒,線性版 2.34 秒。
- 這是效能問題,不會做出錯的結果。依派工詞「修補本身宣稱要擋的那個錯」歸 major。
歸因:有證據的原有漏查(修補新增的守衛本身就量不到索引層)。
兩版查證:修前 9d55dc7 沒有索引也沒有這個測試。修後 28822d5 套用上述改壞仍綠。

### C2 計劃還寫著「跑完已用秒數是 0」,跟新規則矛盾
severity: minor
blocking: 否
引句:「指到遠端已有提交的 tag 25、100 個帶同一支狀態檔逐一跑 44.6、191.0 秒」
- 這段實測紀錄是 r1 版本,結尾寫「跑完已用秒數是 0」。
- 修補後 `_ss_spent(t0)` 對每個 ref 都記秒數。
- 我用同一支狀態檔連跑 3 次「沒有要掃的」,`used` 依序是 0.84、1.65、2.57。
- 照每 ref 約 1.9 秒、預設 `budget_sec` 60 秒算,推 100 個 tag 約第 31 個起會判沒掃。
- 限制節已有「後面的可能被判沒掃」,但實測段沒更新,同一篇內部矛盾。
歸因:有證據的修復回歸(文件沒跟上 r2 r4 的改動)。

### C3 S118 測試分不出 `--inter-hunk-context=0` 有沒有釘
severity: minor
blocking: 否
引句:「應抓到的錯:補掃自己釘一串 git diff 旗標、漏了 --inter-hunk-context=0」
- 把 `*_DIFF_PIN_HUNK_ARGS` 換成只有 `--diff-algorithm=myers`,`t_secret_scan_multiline_hunk_pins` 仍綠。
- 原因是新的 `_notelines_parse_hunks` 照上下文行切段,這個旗標對結果是多餘的。行為沒壞。
- 測試與計劃宣稱要擋的那個錯,實際上是由解析器擋,不是由旗標擋。
歸因:未判定(行為等價,不是缺陷)。

### 修補三問

1. **原問題的修復效果**:修補主體都有行為證據,各自改壞後都會翻紅。
   - `_ss_prefix_peer` 只剩單向:`t_secret_scan_remote_name_with_slash` 紅。
   - 去掉 512 筆上限:`extra_exclusions_capped`、`helpers_edges` 紅。
   - 拿掉 PEM 預篩:`multiline_prefilter_dedupe` 紅。
   - 拿掉同內容去重:`multiline_prefilter_dedupe` 紅。
   - 不列沒看內容的檔:`unread_files_said` 紅。
   - 補掃改回絕對路徑:`multiline_report_paths` 紅。
   - 把 `toolong` 併成 `nospawn`、或 `_ss_git_gone` 一律標逾時:`too_long_not_timeout` 紅。
   - `_ss_spent` 回傳 0:`state_counts_every_ref` 紅。
   - 設定提醒整個關掉:`config_key_hint` 紅。
   - 拿掉 `team` 與 `team/old` 的前綴互斥:真 gitleaks 修前乾淨、修後擋下。
2. **正常、錯誤、相鄰呼叫路徑**:都成立。
   - 真 gitleaks 8.30.1 實跑 `team` 與 `team/old` 互推兩個方向,都擋、都點名對方。
   - 暫存目錄含 `node_modules` 時,補掃仍報出只換中間的私鑰(第 1 輪是乾淨)。
   - 五種怪檔名(空格、中文、前導 `-`、換行、反斜線、超長)都被補掃報出。
   - 擋下訊息的 `lint-waive` 照貼可放行,放行後重掃變乾淨。
   - 換行檔名的 `--file` 欄位被清成 `ab.pem`,但放行靠指紋比對,不受影響。
   - 在 `_ss_cfg_near` 的相似度門檻下,`scripts/lumos` 讀的 149 個設定鍵沒有誤報。
   - 沒有 `fail_info` 以外的呼叫端受 `_ss_cfg_parse` 回傳變 4 元組影響。
3. **新發現的修前與修後**:C1、C3 修前沒有對應的守衛或索引,修後如上。C2 修前文件與程式一致(只記叫了工具的 ref),修後不一致。

### 未驗範圍與環境說明
- pitfalls 的 `pitfalls-builtin` 共 7 條,全是「檔案 handle 有沒有 with」,都已是 `with open(...)`,判誤報。其餘 4309 條是 ruff 全檔雜訊。
- 圖譜鏡頭只對照了改動檔的家筆記和合約,沒有發現破壞。
  - 固定席的合約(bound-tests-gate 等)多半不涉及這次改動。
  - 殘留段派工詞寫算不出來,我沒有去翻殘留索引。
- 沒讀 `_ss_cfg_hint` 在極大設定檔上的耗時。
- `-k secret_scan` 全組在原 repo 跑了約 35 分鐘仍沒結束,我用 TaskStop 停掉。改為分子集在複本跑,結果見下方各項:
  - `multiline`、`unread`、`config_key`、`too_long`、`state_counts`、`tool_memory`、`split_released`、`fingerprint_batch`、`remote_name`、`extra_excl`、`helpers`、`off_by_default`、`t_prepush_secret` 都 0 失敗。
  - `tracking_refs` 第一次紅,是我同時改壞複本造成的污染,乾淨重跑 4 通過 0 失敗。
- 實驗複本和暫存都在 `/tmp/lumos-seat-work/code-秘密掃描與套件弱點接進推送前/合約-sonnet/`。審查 repo 沒有被我改動,只多出編排者原有的未追蹤卷證。測試沒有往工作目錄的帳本寫東西。我還沒執行編排者給的 `rm -rf` 收尾指令。

severity: major
