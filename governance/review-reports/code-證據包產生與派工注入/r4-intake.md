# code-證據包產生與派工注入 r4 收貨紀錄

- 範圍:a0ea8df37bcb2278d96b0feaf6551bd9c4e256cd..1a5a96aded46042e9d6e826ff2c5b8853e617de2(凍結 r4-snapshot.patch,sha256 e547bd3b7240d76ba490dbbfe37b9655a42af34ddddbde9338ea8ac1a08760f5,3036 行;排除 governance/、四本 docs/.*.jsonl 帳、計劃 B、計劃 C、證據先行代碼審_計劃)。主線派工時沒有前進,分岔點仍是 a0ea8df。
- 第四輪是使用者裁「加開第 4 輪 (Recommended)」;跑滿回顧已記(cap-retro.json)。
- 拆包:r4-pkg-src.patch(1227 行)、r4-pkg-docs.patch(732 行)、r4-pkg-tests.patch(1077 行)、資安席拿整份;三包檔案合起來 13 支,跟凍結 patch 一致。
- 修補鏡頭:r4-repair.patch(1509b6b5→1a5a96ad,四個提交);程式包本輪修補沒有改動,供審的是 r4-repair-tests.patch 與 r4-repair-docs.patch;修正關卡 r3 ✓ 全部通過(317.4s),寫在 r4-repair-binding.json。
- 席位編制:正確性、資源、通才、架構對齊、邊界、整合、資安,另加世界-sonnet(超過三輪每輪加一席上網對照規格與業界;使用者 2026-11-27 指示,本次通告「超過三輪的審查開始上網收最佳解」)。外家席沒派:單家族視角。
- 派工前機械查:lint-new 同範圍 rc0、狀態 clean;pitfalls 只留 1 筆 pitfalls-builtin(scripts/lumos `os.open`),回報的席都判誤報。
- 圖譜鏡頭:同 r3 的工具缺口,手跑 `LUMOS_LENS_WARMING=1 … dispatch-lens --json`,text 欄跟 r3-lens.txt 一字不差(5297 字、固定席 8 篇),派工詞寫明必讀。通才席只逐條答了一部分固定席、其餘標未判定;其他回報固定席的席都逐條答了,不另退回。
- 派工詞第二行照跑滿回顧改進項加了「不准用 pkill、killall 這類按名字殺程序的指令」;這輪沒有席自承按名字殺程序。
- 收貨四道:八份 report-normalize 都已正規化;quote-check 有引句的五席,邊界 #5 一句錨不到(引句裡寫了字面 `\n`,見重現表 f46),其餘全錨;正確性、通才、資安三席乾淨、沒有引句;refcheck 只有 `governance/residual-index.json` 不存在(席位說它沒變動);seat-check 只有「manifest 沒提到」觀測。
- 臨時目錄:/tmp/lumos-seat-work/code-證據包產生與派工注入 底下各席子目錄都已刪、lsof 無程序。架構對齊席自承兩次紅燈各留一個 `gctl-run-*` 現場、其中一個認不出名字沒刪;系統暫存區的 gctl-run-* 由多個會談的測試共用,認不出是哪個就不刪(全域刪檔規則:只刪自己產生的、不用萬用字元)。整合席自承刪了它自己那一席紅燈留下的 6 個 gctl-run-*。
- 資源席交回時通知寫「還有自己的背景工作」,報告已完整;收貨前確認它的臨時目錄已不存在。

## 先查世界

- PRIOR-ART:中斷落在開程序到登記之間(f41)——Python 官方文件:訊號的 Python 處理器不在 C 層處理器裡跑,而是設旗標、由直譯器之後執行;`pthread_sigmask` 可擋訊號到解除為止。CPython bpo-25942(subprocess 對 Ctrl-C 的處理)也記了 Ctrl-C 落在子程序前後會留下沒收的 Popen。採用:沿用本專案已有的「開程序前擋、登記完解除」(原本只擋 SIGTERM),延伸到處理器是 Python 函式的 SIGINT、SIGHUP。來源 https://docs.python.org/3.14/library/signal.html 、https://www.python.org/pipermail/python-checkins/2018-January/153690.html 。不採:只在證據包那層另擋(共用開程序路徑的其他呼叫者一樣有空窗)。
- PRIOR-ART:正則改成只比開頭測試照綠(f43)——正則變異測試(MutRex)的判準:要有一個字串讓原式與變異式判得不同,變異才算被殺;`match` 對 `fullmatch` 只差結尾,所以要餵「開頭合格式、後面還有東西」的值。採用:補「E 加 12 字再接換行與偽造條目」一例。來源 https://cs.unibg.it/gargantini/research/papers/mutrex_mutation17.pdf 。
- PRIOR-ART:測試抓不到改壞(f42、f44、f47、f48,同族 r3 的 f31–f35)——同 r3:Google〈Practical Mutation Testing at Scale〉每行挑一個變異當測試目標。採用:這輪點名的每一處各補案例,補完在隔離複本逐一改壞確認翻紅(六個變異全紅,見重現表下方)。來源 https://arxiv.org/pdf/2102.11378 。
- 方向:對 — 測試缺口這組連 r3、r4 兩輪都有 major;兩輪都是同一個做法(逐處改壞補案例),r3 補的五處這輪各席都驗過會紅,這輪的新缺口是 r3 沒改壞到的另一種寫法(只比開頭、判斷搬位置),不是方向錯。世界上同類工具(PIT、Stryker、Google 差異式變異)也是逐變異補案例,沒有更簡單的既有做法。來源 https://arxiv.org/pdf/2102.11378 、https://pitest.org/quickstart/mutators/ 。
- f54、f55、f56(文件與範本接線):照掛鉤與 lumos 程式實際行為寫明,查無需外部做法。
- f45、f46、f50–f53(放行):理由見下,不另查。

## 修補因果

- f41–f56 都在修補前的程式裡就存在:本輪修補(1509b6b5→1a5a96ad)沒有改 scripts/lumos 與掛鉤,席位逐條附兩版比對;f56 指的是修補新加的那句範本文字沒有測試守,不是既有行為退步。沒有由上一輪修補造成的發現,`--regression-set none`。

## 重現表

| id | 席 | 重現 | 結果 |
|---|---|---|---|
| f41 | 資源 R1 | scratchpad/r4work/race.py:把 `Popen._execute_child` 換成開完立刻對自己送訊號,`_lint_wt_begin(handler=False)` 後 `_lint_spawn("sleep 30")`,收尾後看那支程序狀態 → SIGINT `Ss` 還活著、SIGHUP `Ss` 還活著、SIGTERM 已不在(對照組) | HIT |
| f42 | 邊界 #1 | 隔離複本把 `_dispatch_lens_evidence` 的 off 判斷搬到讀檔之後跑 `-k t_lens_evidence_pack_gate_off` → 13 passed, 0 failed | HIT |
| f43 | 邊界 #2、世界 #1 | 隔離複本把 `_LENS_EVIDENCE_ID_RE.fullmatch(iid)` 改成 `.match(iid)` 跑 `-k t_lens_evidence_pack_sanitized` → 9 passed, 0 failed | HIT |
| f44 | 邊界 #3 | 讀 S1 測試:沒有同檔不同行的排序案例 | HIT |
| f45 | 邊界 #4 | 讀 `_evidence_pack_rows`:兩條 not_checked 分支,現在的兩個來源都帶齊狀態列 | HIT |
| f46 | 邊界 #5 | 直接呼叫 `_lens_evidence_read`,路徑 `governance/review-reports/code-證據包產生與派工注入/<300 個 y>.json#<64 個 0>` → `symlink`;200 個 y → `missing` | HIT |
| f47 | 世界 #2 | 讀 S1 測試:只比兩筆編號不同,沒比編號形狀 | HIT |
| f48 | 世界 #3 | 讀 S3 測試:base 等於 head 的案例 base 在主線,不在主線的案例兩端不同 | HIT |
| f49 | 資源 R2 | 讀 `_evidence_pack_on_force` 與 `_EVIDENCE_PACK_FORCE`:只收程序、訊息只提 lintbase | HIT |
| f50 | 資源 R3 | 讀 `_lint_new_tools` 的 `_LINT_WT_REG["work"] = work`:同 Issue 既有的 finally 一條同族 | 採信 |
| f51 | 架構對齊 F1 | 讀 `_evidence_pack_write` 與 `_spec_freeze_finish` 的 try 區塊 | HIT |
| f52 | 架構對齊 F2 | 讀 `_choice_shard_hold_lint_reg` 與 `_evidence_pack_run` | HIT |
| f53 | 架構對齊 F3 | 同 r3 f38(`_sha256_bytes`) | HIT |
| f54 | 整合 #1 | `grep -c LUMOS-EVIDENCE skills/lumos-design-loop/templates.md` → 0 | HIT |
| f55 | 整合 #2 | 讀掛鉤 `_trusted_lumos`:先找 PATH 上的 lumos;安裝版停在本機 main | HIT |
| f56 | 整合 #3 | 讀 `t_templates_rm_literal_absolute_path`:`_RM_LITERAL_RULE` 不含禁按名字殺程序那句 | HIT |

修後改壞驗證(scratchpad/r4work/r4mut.py,隔離複本換成修後的程式與測試、清 __pycache__):

| 改壞 | 測試 | 結果 |
|---|---|---|
| 編號 fullmatch→match | t_lens_evidence_pack_sanitized | 9 passed, 1 failed |
| off 判斷挪到讀檔後 | t_lens_evidence_pack_gate_off | 13 passed, 4 failed |
| 遮罩只擋 SIGTERM | t_evidence_pack_spawn_window_signals | 4 passed, 2 failed |
| 雜湊少算一欄 | t_evidence_pack_stable_ids | 19 passed, 2 failed |
| 行號照字串排 | t_evidence_pack_stable_ids | 20 passed, 1 failed |
| 範圍判斷對調 | t_evidence_pack_range_edges | 9 passed, 1 failed |
| 拿掉第一份派工詞的禁按名字殺程序 | t_templates_rm_literal_absolute_path(測試內建變異⑦) | 9 passed |

未改壞時:`-k evidence_pack` 216 passed、`-k t_templates_rm_literal` 9 passed、`-k templates` 423 passed。

## 處置

- f41 major(資源 R1):`_lint_spawn_mask` 開程序前除了 SIGTERM,再擋處理器是 Python 函式的 SIGINT、SIGHUP,登記完才解除;新增 t_evidence_pack_spawn_window_signals → 折入(code)
- f42 major(邊界 #1):S19 補 gate off 配 sha256 對不上、檔不在兩種壞標記行,輸出跟不帶 --evidence 逐字相同 → 折入(code)
- f43 major(邊界 #2、世界 #1):S16 補「開頭合格式、後接換行」的編號 → 折入(code)
- f44 minor(邊界 #3):S1 補同檔行號 9、10 照數字排 → 折入(code)
- f45 minor(邊界 #4):放行。理由:兩條分支現在走不到(兩個來源都帶齊狀態列),範圍 6 接上密鑰掃描才走得到,已記進工單,跟範圍 6 一起補案例。
- f46 minor(邊界 #5):放行。理由:行為安全(不讀檔、派工照常),只有原因句誤導;兩支是 spec-freeze 共用的逐段 lstat,改分類要連 spec-freeze 一起改與補案例,已記進工單。
- f47 minor(世界 #2):S1 每組都要求兩筆是不帶尾碼的 E 加 12 字、單獨算那筆編號不變 → 折入(code)
- f48 minor(世界 #3):S3 補兩端同一個不在主線的提交回 base_not_mainline → 折入(code)
- f49 minor(資源 R2):強制結束那行訊息與 docstring、計劃〈實務隱患〉照實講明系統暫存區的 lumos-lint-*.sarif 也留給一天後回收 → 折入(code)
- f50 minor(資源 R3):放行。理由:兩處是收尾的備援(例外本來就會經過內層 finally 收掉),現有測試走不到;同族的 finally 一條已在工單,這條併進去一起補。
- f51 minor(架構對齊 F1):放行。理由:結構一樣、只是又抄一份,抽共用是純改寫;已記進工單,跟 r3 f38 同一批。
- f52 minor(架構對齊 F2):放行。理由:目前只從指令入口進來、不會有外層登記,不致出錯;改用 `_choice_shard_hold_lint_reg` 是純改寫,已記進工單。
- f53 minor(架構對齊 F3):放行。理由:同 r3 f38,工單已列。
- f54 minor(整合 #1):派工範本 §3 在圖譜鏡頭那行後面補 `LUMOS-EVIDENCE:` 一行與說明 → 折入(spec)
- f55 minor(整合 #2):Systems/證據包〈怎麼用〉補「掛鉤叫的是安裝版 lumos,也要確認它認得 --evidence」→ 折入(spec)
- f56 minor(整合 #3):範本刪檔規則測試加檢查每份派工詞第二行都有禁按名字殺程序,與一個拿掉它的變異 → 折入(code)
- 另:整合席「其他小處」計劃範圍 5 寫「全文在 rN-evidence.json」而程式印「全文在證據包檔」,順手照程式改計劃(不列 finding)。
