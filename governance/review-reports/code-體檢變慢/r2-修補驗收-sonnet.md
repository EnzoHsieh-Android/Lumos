severity: major

我審了修補後版本 cb4be9c37d1 的兩支測試,結論是:作者列的四個必要行為都守住了,但批次補丁那一路的路徑篩選沒人守。原樣複本上兩支測試全綠,分別是 21 條與 20 條。

### F1 批次補丁漏掉路徑篩選,測試照綠
severity: major
blocking: 是
引句:「比對 `ps = [(c[0], c[1]) for c in commits if len(c) == 2]`」不是原文,下面這句才是逐字原文。
引句:「pre_ren_, ppat_ = m._notelines_prefetch(root, full, vr)」
file: `scripts/lumos:55653`(`_notelines_prefetch` 批次補丁那一行,`"-p", *_NS_DIFF_ARGS, "--", vault_rel`)

- **改壞**:把批次補丁呼叫的 `"--", vault_rel` 拿掉。diff:`-    got = _ns_batch_diffs(repo_root, ps, b"\n", "-p", *_NS_DIFF_ARGS, "--", vault_rel) if ps else None`,`+    got = _ns_batch_diffs(repo_root, ps, b"\n", "-p", *_NS_DIFF_ARGS) if ps else None`。
- **結果**:`t_notelines_range_batches_git_calls` 的輸出最後一行是 `20 passed, 0 failed`,測試沒紅。
- **為什麼是缺口**:我在複本測試裡加了一條探針,斷言結果的路徑集合只有筆記路徑。原樣程式通過,改壞後變紅,輸出 `PROBE 只收筆記路徑 ['docs/kg-knowledge/Systems/A.md', 'src/a.py']`。也就是批次問到的非筆記檔(夾在中間的 `src/a.py` 提交)混進了回傳值。
- **原因**:`_ns_batch_diffs` 的單元斷言(⑥、⑨、⑬ 等)自己帶路徑參數呼叫。經過 `_notelines_prefetch` 的整合路徑只有 ①②③ 在驗,它們都是用「包含」比對,多收的路徑看不出來。
- **反例**:這個改動有現成的反例,批次問與逐個問的內容不再相同,而「批次拿到的內容要跟逐個問的一樣」正是這支測試的宣稱。至於混進去的非筆記路徑會不會害推送閘誤判,我沒有往下游驗證。
- **同款(已降級)**:改名清單那一批也拿掉 `"--", vault_rel`,同樣 `20 passed, 0 failed`。不過 `_carry` 只處理已在表裡的鍵,我判這個改壞只多花時間,輸出等價,所以不單獨列為 finding。

### F2 逃逸紀錄自帶風險時要優先於回帳查門,新測試沒守
severity: minor
blocking: 否
引句:「# 另一筆逃逸的迴圈在審查帳裡找不到:要分到風險不明,不能併進風險低或風險高」
file: `scripts/lumos:3661`、`scripts/lumos:3667`

- **改壞**:兩處 `_rec_plan_risk(_e) if (_e.get("plan_risk") or _e.get("door")) else _door_for_loop(...)` 各自改成永遠回帳查門(第 3661 行 `c2`、第 3667 行 `c2b`)。
- **結果**:兩個改壞都是 `21 passed, 0 failed`。
- **原因**:新測試造的逃逸紀錄全都沒寫 `plan_risk`,所以走自帶欄位的分支從頭到尾沒被執行。
- **為什麼降級**:這是改動前就有的分支,不是這次新加的行為。另一支舊測試 `t_doctor_escape_by_door`(第 81817 行附近)可能覆蓋,但派工規則不准我跑它,所以沒驗。

### F3 空清單不問 git 的宣稱沒有斷言
severity: minor
blocking: 否
引句:「check("⑱一組都沒有:不問 git,直接回空表", m._ns_batch_diffs(root, [], b"\n", "-p") == {})」
file: `scripts/lumos:55623`

- **改壞**:拿掉 `if not pairs: return {}` 早退,測試仍是 `20 passed, 0 failed`。
- **原因**:空輸入時 `git diff-tree --stdin` 什麼也不印,所以輸出等價,只是多開一個行程。斷言只比回傳值,沒有數 git 呼叫次數,名稱裡的「不問 git」沒有任何東西在守。
- **補法**:把 `_lens_git` 換成計數器,斷言空清單時一次都沒呼叫。

### 已驗與未驗
作者宣稱的四個行為,新斷言都守得住,而且不是恆真:

| 行為 | 改壞 | 結果 |
|---|---|---|
| ① 帳不存在回空表 | 拿掉 `if not path.exists(): return doors` | 殺掉。整支丟例外 `No such file or directory` |
| ② 迴圈不在帳裡回風險不明 | `"unknown"` 換成 `"low"` | 殺掉。⑧⑪⑫⑬ 紅 |
| ③ 帳有壞位元組不丟例外 | `errors="replace"` 改成 `"strict"` | 殺掉。丟 `'utf-8' codec can't decode` 例外,另外 ⑧⑪ 紅 |
| ④ 名字集合各平台各記各的 | `dcache` 改成共用 | 殺掉。⑯ 紅 |

我另挑的改壞(共約 41 種,含上面四個):

- **殺掉**:
  - 查門:拿掉 `kind == "spec-gate"` 篩選、不認舊欄位 `door`、`doors is None` 改成 `not doors`、迴圈名不先統一字形(讀表端與查表端各改一次)、最後一次改成第一次、`_doors_box` 不快取、`_tw_esc` 那行漏傳 `doors`。
  - 函式定義名字集合:拿掉括號必接、拿掉縮排、拿掉 `^`、旗標 `re.M` 改成 0、`fullmatch` 改成 `match`。
  - 檔案清單與索引:`_n_files` 不跳套件資料夾、`_n_files` 不快取、`_s5_index` 不快取。
  - 批次問 git:`i > last` 改成 `>=`、拿掉重複提交擋、拿掉 `[:-1]`、去掉結尾分隔符、`len(c) == 2` 放寬成 `>= 2`、`for k in (1, 2)` 縮成 `(1,)`、表鍵順序放反、`got.get(c, b"")` 少預設值(兩處)、標準輸入順序放反、拿掉 `-r`、拿掉結尾檢查、輸出為空也當失敗、`cur is None` 改成 continue、`ps` 取錯上一版。
- **存活**:
  - F1:拿掉補丁與改名清單的 `"--", vault_rel`(兩個)。
  - F2:兩處自帶風險分支。
  - F3:拿掉空清單早退。
  - 另有一個存活但等價:拿掉 `len(tok) == 40` 判斷。原因是 `idx` 的鍵本來就都是 40 位元組,查不到就回 `None`,行為相同。
- **第 3 項(新輸入有沒有弄壞原斷言)**:壞位元組那兩行沒有 `kind`,不會進門表。「讀帳次數不隨筆數增加」(⑥)與「照最後一次的門分」(⑧)仍然有效。證據是 `_tw_esc` 改成每筆讀帳時 ⑥ 紅(2 筆 8 次、8 筆 14 次),最後一次改成第一次時 ⑧ 紅。
- **沒驗**:
  - `_s5_index` 建不起來時不記住的分支。
  - `_hay_has_def` 的 `hay` 退回路徑與多執行緒情況。
  - 真實 repo 的整支 `doctor` 輸出。
  - 舊測試(`t_doctor_escape_by_door` 等)。

測試紅時留下的 `gctl-run` 暫存目錄(我沒刪),位置都在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下:

- 純改壞測試產生的:gctl-run- 後接 _6lxilvj、_btyyevc、09g0p8g3、1awghtd8、20ox_aqr、24bso4qv、3z0dwm5y、4vxp95wm、a12450d4、b0td4v7w、gjnwy1gj、iwp3s68o、j_6w2hvw、j5gej5u7、pj21v4sg、s0jdv4a8、vphq34f4、wnpoj5yf、wq268qbq、xnyaody5、xrxvwlc2、y1e_v3i5、y69ajsc1、z41xle05、ziko4k3u。
- 另外有 gctl-run- 後接 35e7zacb、9p_glr79、gqqna9km、h_vp2akn、h016hwd4、pz239gb3、scvfhnot、svtf0dc_、taav4zk7、vcvis27k:這些也出現在我的輸出檔裡,應是同一輪紅留下的。
- 探針那次的是 gctl-run-g2denelf。

我的臨時目錄已用字面絕對路徑刪掉(刪前 `lsof +D` 只看到我自己的 shell)。

共 3 條,最高等級 major。
