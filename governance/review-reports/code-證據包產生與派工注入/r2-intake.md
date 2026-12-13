# code-證據包產生與派工注入 r2 收貨紀錄

- 範圍:17c72e58e178dd2f87d4e020c31103109a0144e8..531d1bb39b218b56c6a298b5173a0bdb4d9ada95(凍結 r2-snapshot.patch,sha256 7348501334b00216b6437853fcb47f52085c04cd1c3ad7677595b38b6090f6c8,2690 行;排除 governance/、四本 docs/.*.jsonl 帳、計劃 B、計劃 C、證據先行代碼審_計劃)。
- 拆包:r2-pkg-src.patch(1227 行,正確性/資源/通才/架構對齊)、r2-pkg-docs.patch(430 行,整合)、r2-pkg-tests.patch(1033 行,邊界)、資安席拿整份。三包檔案清單合起來跟凍結 patch 對過一致。
- 修補鏡頭:r2-repair.patch(51f9d242→f7ae789f,照共用範本 §3.1 產生),r2-repair-binding.json 綁兩端提交、樹碼、祖先關係與上一輪修正關卡結果;r2-behavior-cases.json 列各組 repair/preserve 案例。
- 修正關卡:第一次重跑判紅,t_bound_tests_gate、t_disposal_clause_gate 超過 180 秒;當時機器負載平均 21 以上。兩支各自單獨重跑 16 passed、39 passed,判定負載逾時,不是修補回歸;重跑後 passed(治理帳 token 35809f54…)。殺傷力配方 `lumos guard kill Systems/canary-audit --id 259cf76bb8ae` 結果 killed。
- 派工前機械查:lint-new 17c72e58..531d1bb3 rc0、狀態 clean;pitfalls 清單只留 1 筆 pitfalls-builtin(scripts/lumos 的 `os.open`,資源類),七席都判誤報(`_read_nofollow_capped` 每條路徑都關檔)。
- 圖譜鏡頭:背景暖機在高負載下算不完「新增殘留」段,程式規定那種情況不寫快取,所以掛鉤每次都逾時、固定席附不上。改成手跑 `LUMOS_LENS_WARMING=1 … dispatch-lens --json` 把 text 存成派工材料 r2-lens.txt,派工詞寫明必讀;七席都逐條答了固定席。工具缺口另開工單追。
- 邊界席第一次交回時只寫「等突變測試跑完的通知」就停,沒有報告;續談請它以手上結果交報告,它交回 4 條 minor,M9–M16 變異註明未完成。
- 收貨四道:七份 report-normalize 都已是正規格式;quote-check 架構對齊 #2、#3 與邊界 #1 錨不到(三句都是跨行程式片段),編排者在 531d1bb 的 scripts/lumos 機械重現(見重現表),其餘全錨;refcheck 只有 `governance/residual-index.json` 不存在(席位只是說它沒變動,不是證據);seat-check 只有材料沒提到的觀測。
- 臨時目錄:/tmp/lumos-seat-work/code-證據包產生與派工注入 底下各席子目錄都已被席位自己刪掉,lsof 無程序開著;迴圈目錄留到迴圈收尾一起刪。
- 行為案例更正:r2-behavior-cases.json 的 G12 寫「提交不存在也回 bad_range」與程式不符——程式是格式錯回 bad_range、格式對但提交不存在回 git_failed(整合席、邊界席都指出)。該檔是派工材料、不改,更正記在這裡。

## 先查世界

- PRIOR-ART:條件已成立的待辦(f16、f17)——查 todo_or_die 一族:Ruby todo_or_die、Rust todo-or-die、ESLint unicorn `expiring-todo-comments` 都在條件成立(日期到、套件版本到、議題關閉)時讓建置失敗或報錯,逼人「把事做掉或改寫待辦」,沒有一家把它當成可以默默留著的註解。採用:這次不做範圍 6,所以把綁事件的回頭條件改寫成帶日期、doctor 到期會唸的回頭條件,並把過期的「還沒進主線」說法一起改成現況;不採 `drift ack` 照留(待辦本身沒變,只是條件已過,照留等於留一句假話)。來源 https://awesome.ecosyste.ms/projects/github.com%2Fsearls%2Ftodo_or_die 、https://docs.rs/crate/todo-or-die/latest/source/README.md 、https://raw.githubusercontent.com/sindresorhus/eslint-plugin-unicorn/HEAD/docs/rules/expiring-todo-comments.md
- PRIOR-ART:截斷估算(f20,這輪放行、記進工單)——headson 照「留幾筆」二分搜尋、每次量整份實際位元組;truncate-json 也是直接量輸出位元組,不預估單筆大小,理由正是縮排與跳脫會改變位元組數。排到工單時採這個做法。來源 https://docs.rs/crate/headson/0.6.5 、https://www.github.com/ehmicky/truncate-json
- f18、f19、f25(文件接線與範圍 6 的要求)、f21–f24、f26–f30(放行):照專案既有寫法與威脅模型,查無需外部做法,不另查。

## 歸因(修補因果核對)

- 上一輪修補範圍 51f9d242→f7ae789f(r2-repair.patch)。逐條比對:
  - f16、f17:修補差異沒碰計劃第 142 行與那幾句說法;條件是第二次合主線(17c72e58,秘密掃描)讓 `cmd_secret_scan` 出現才成立,修前版 `grep -c "def cmd_secret_scan" scripts/lumos` 為 0。屬合主線造成的整合缺口,不是修補回歸。
  - f20、f21、f25:席位在修前版 51f9d242 用同一輸入跑出相同結果(有證據的原有漏查)。
  - f18:這次改動只改總數沒補葉節點,修補沒碰 ARCHITECTURE 那行(原有漏查)。
  - f22–f24、f26:第一版就有的寫法,修補沒動(原有)。
  - f27–f30:測試覆蓋缺口,修補新增的測試沒有退步(邊界席逐條實跑五個守衛都翻紅),缺口在修補前就不在測試裡。
  - f19:新 lumos 配舊掛鉤是第一版就有的部署形狀,修補沒改。
- 結論:本輪沒有由上一輪修補造成的發現,`--regression-set none`。

## 重現表

| id | 來源 | 重現 | 結果 |
|---|---|---|---|
| f16 | 整合 #1 | `python3.14 scripts/lumos drift check --diff 17c72e58…..531d1bb3…` 印「擋下:這次推送有 1 處要處理」,點名計劃第 142 行;`cmd_secret_scan` 在 scripts/lumos 第 60971 行 | HIT |
| f17 | 整合 #2 | grep:計劃範圍 6「寫這版時在本機分支」「它合進主線之前這一項不實作」、Systems/證據包「等 secret-scan 進主線才接」、scripts/lumos 證據包段註解同句 | HIT |
| f18 | 整合 #3 | `grep -n evidence-pack ARCHITECTURE.md` 0 筆 | HIT |
| f19 | 整合 #4 | 讀 Systems/證據包〈怎麼用〉與 code-loop skill:沒有「確認派工附加內容有證據包段」的步驟 | HIT |
| f20 | 正確性 #1、資源 #2 | 兩席各自在修前修後兩版用 60000/100000/150000/200000 筆 lint 條目跑 `_evidence_pack_build`,100000 筆以上留 0 筆 | 採信(兩席獨立一致) |
| f21 | 資源 #1 | 席位實測先 SIGTERM 再 SIGINT,兩版各跑兩次各有一次留下 `lumos-lintproj-*` | 採信 |
| f22 | 架構對齊 #1、通才 #2 | 讀 `_evidence_pack_config` 與 `_note_lint_config`、`_nodehome_config`:同四段形狀 | HIT |
| f23 | 架構對齊 #2 | 531d1bb 的 scripts/lumos 第 82233–82234 行 `ml = _mainline_ref(root)` 接 `anc = _lens_git(root, "merge-base", "--is-ancestor", …)`,與 `_dispatch_lens_graph` 開頭同一串檢查(引句錨不到快照,程式碼裡逐字在) | HIT |
| f24 | 架構對齊 #3 | 531d1bb 的 scripts/lumos 第 82168–82169 行 `reg = _LINT_WT_REG` 接 `for proc in list((reg or {}).get("procs", {}).values()):`(引句錨不到快照,程式碼裡逐字在) | HIT |
| f25 | 通才 #1 | 讀 `_evidence_pack_items` 去重鍵六欄不含 fingerprint;席位修前修後同一輸入都只剩 1 筆 | HIT |
| f26 | 資安 #1 | 讀 `_evidence_pack_config`:讀當下工作樹的 `.lumos/config.json`,off 時不印字 | HIT |
| f27 | 邊界 #1 | 531d1bb 的 scripts/lumos 第 82218–82220 行 `finally:` 接 `_lint_wt_end(handler=False)` 接 `return _evidence_pack_write(…)`(引句錨不到快照,程式碼裡逐字在);席位換成 pass 後 `-k t_evidence_pack_sigterm_reaps` 24 passed | 採信 |
| f28 | 邊界 #2 | 讀 `t_evidence_pack_lint_not_checked`、`t_evidence_pack_pitfalls_no_lint`:沒有讓 `_lint_new_verdict` 丟例外的案例 | HIT |
| f29 | 邊界 #3 | 讀 S3 測試:只有 `"abc"` 與 `base...base` 兩種格式錯輸入 | HIT |
| f30 | 邊界 #4 | 讀 S4 測試:沒有目標是資料夾、寫入丟 OSError、相對路徑算不出的案例 | HIT |

## 發現與去向

- f16 major(整合 #1):計劃第 142 行改寫成帶日期的回頭條件「REVISIT:2027-01-31 另開分支實作範圍 6(secret-scan 加 --json)…」,不再綁已成立的事件 → 折入(spec)
- f17 minor(整合 #2):計劃範圍 6、Systems/證據包、scripts/lumos 證據包段註解改成「`--json` 接口排在計劃範圍 6、另開分支做」(不寫會過期的「還沒有」現況句);S17、S18 懸空是範圍 6 還沒做的預期狀態,計劃已寫明 → 折入(spec)
- f18 minor(整合 #3):ARCHITECTURE CLI 圖 LOOP 葉節點補 evidence-pack → 折入(spec)
- f19 minor(整合 #4):Systems/證據包〈怎麼用〉第 2 步補「派完看有沒有證據包段;舊掛鉤會靜默不附,沒看到就重跑 install.sh」 → 折入(spec)
- f25 minor(通才 #1):計劃範圍 6 補「去重鍵到時要加上指紋」,接 secret-scan 的那個分支照做(現在走不到) → 折入(spec)
- f20 minor(正確性 #1、資源 #2):放行,延後到 Issues/證據包截斷多刪與測試缺口。理由:修補前就有;狀態列照實記另有幾筆、不謊報;只在條目超過上限約 12 倍才整組刪光;修法要補測試,排到範圍 6 分支一起改測試總檔與簽名。
- f21 minor(資源 #1):放行,延後到同一工單。理由:修補前就有、隨時機出現;留下的是幾乎空的暫存資料夾,一天後的清殘骸會收;沒有孤兒程序。
- f22 minor(架構對齊 #1、通才 #2):放行。理由:計劃明寫讀法照 `_note_lint_config` 的形狀;三份讀同一支檔、同一個版本(工作樹),不是兩處讀不同版本;收成共用函式要動另外兩個呼叫端,不在這個功能範圍,改在之後碰到第四份時照 `_doctor_cfg_bytes` 註解的約定一起收。
- f23 minor(架構對齊 #2):放行。理由:證據包回的代碼是它自己的失敗代碼表,範圍失敗的細分對證據包沒有不同處置(都是寫不出、要換範圍);共用化要改派工鏡頭的失敗代碼與掛鉤的原因句表,屬另一個功能。
- f24 minor(架構對齊 #3):放行。理由:刻意只做收程序、不刪暫存——第二段強制結束要立刻離開,不能卡在刪檔;暫存交給 `_lint_new_clean_stale`,註解已寫明。
- f26 minor(資安 #1):放行。理由:威脅模型是單人、AI 依序操作,不防被審分支作者刻意改設定;同族的 `lint_new.gate` 一樣由專案設定決定;證據包只是提供給審查席的材料,不判任何閘。
- f27 minor(邊界 #1):放行,延後到 Issues/證據包截斷多刪與測試缺口。理由:測試缺口,不是行為錯;補測試要改測試總檔與簽名,排到範圍 6 分支。
- f28 minor(邊界 #2):放行,延後到同一工單,理由同 f27。
- f29 minor(邊界 #3):放行,延後到同一工單,理由同 f27;行為案例 G12 敘述的錯在本紀錄更正。
- f30 minor(邊界 #4):放行,延後到同一工單,理由同 f27。
