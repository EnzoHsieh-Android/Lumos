# r4 收貨紀錄(code-秘密掃描JSON與證據包修補)

八席全數交回(正確性、邊界、整合、資源、通才、架構對齊、資安、世界,皆 sonnet,皆沒參與 r1–r3)。世界席是第 4 輪起加派的一席,上網查規格與同類工具做法對照。格式全數合格,沒有退件。正確性、資源、世界三席 clean、沒有發現,所以沒有引句。通才 F1 的引句錨不到凍結快照:引的是 `scripts/lumos` 一行沒改到的註解(不在差異內),它跟整合 F1 是同一件事,編排者另外機械重現(見重現表)。refcheck 的 missing 是席位說「沒改到」的 `governance/residual-index.json`,和整合席引的測試檔路徑寫法,不是證據。

八席都只刪自己那一層臨時目錄;收齊後編排者確認審查席目錄已空,刪掉迴圈這一層。

## 發現編號

| id | 席 | severity | 一句 |
|---|---|---|---|
| a1 | 架構對齊 | minor | --json 靜音用模組層全域旗標,六個出口各自判斷 |
| a2 | 架構對齊 | minor | secret-scan --json 用法錯只印 stderr、不印 JSON 失敗物件,跟同檔其他 --json 指令不一致 |
| b1 | 邊界 | minor | t_evidence_gate_reads_fork_point 的範圍起點恰是分岔點,改成直接讀範圍起點它照綠 |
| i1 | 整合 | minor | Systems/證據包 與 Systems/secret-scan 摘要行說 scanned、nothing 就記有檢查,程式另看 unseen(放行也記部分沒檢查) |
| i2 | 整合 | minor | 兩筆沒指紋、同行同規則的命中在證據包併成一筆,詳情仍寫兩筆 |
| g1 | 通才 | minor | 已放行的命中讓秘密來源記成部分沒檢查,詳情寫「沒看到:已放行的命中 N 筆」 |
| s1 | 資安 | minor | 被審差異自帶放行檔,能把自己的真命中降到「已放行」小節、不逐條必答 |
| s2 | 資安 | minor | 命中超過 50 筆時派工詞只列前 50 筆,後面的要開證據包檔才看得到 |

## 重現表

| id | 怎麼重現 | 結果 |
|---|---|---|
| g1、i1 | 載入 `scripts/lumos`,把 `cmd_secret_scan` 換成印 scanned、hits 空、waived_hits 一筆、unseen.waived=1 的假輸出,呼叫 `_evidence_secret_source` | HIT:`state: partial`、`detail: 掃完,0 筆命中;沒看到:已放行的命中 1 筆`(整合席另在臨時 repo 實跑得到同樣結果) |
| i2 | 同法假輸出兩筆相同、fingerprint 為 null 的 hit,再把兩筆餵 `_evidence_pack_build` | HIT:詳情「掃完,2 筆命中」,包裡秘密條目 1 筆 |
| b1 | 編排者在臨時 clone 把 `_evidence_pack_config` 讀可信版本之後加一行 `ref = base`,清 `__pycache__`,各跑 `-k` | HIT:t_evidence_gate_reads_fork_point 3 passed 0 failed;t_evidence_gate_trusted_ref 2 passed 3 failed |
| s1 | 資安席實跑:2 筆真命中加放行檔後重跑 evidence-pack 與 dispatch-lens --evidence | 採信(席位實跑;命中移到已放行小節,來源記部分沒檢查) |
| s2、a1、a2 | 讀程式 | 採信,處置見下 |

refuted-set:none。

## 修補因果(第 4 輪)

r3 修補只動三處:`_evidence_sort_key` 加放行優先層、`_lint_wt_reap` 先收工具群組再刪借用暫存、evidence-pack 說明字。這輪八條都不在這三處:

- 原有:a1(r1 加 --json 時的設計,r3 已放行過同一條)、a2(計劃範圍 6 明定、有 t_secret_scan_json_usage_errors)、i1(r1 加 unseen 時留下的過時摘要)、i2(整合席修前 9234b873 與修後跑同一案例結果相同)、g1(r2 定的 waived 欄,r3 以 c1 放行過同一件事)、s1(放行檔讀工作樹是既有放行機制,r3 以 s1 放行過)、s2(50 筆上限修補前就有)、b1(r1 改 _evidence_pack_config 吃 base 時的測試形狀)。
- 判定為 r3 修補造成的:無。記帳 regression-set 寫 none。

r3 修補本身的效果有行為證據:資安席與整合席各在修前 9234b873、修後 cde8edea3 跑同一輸入,修前真命中被截掉、修後留下;正確性、通才、整合三席把排序優先層與收尾順序各改壞一次,守衛測試都翻紅。

## 依根因分組與處置

- **巳:筆記摘要跟程式對不上**(i1 minor)→ 折,只改文件。Systems/證據包 那行 WHY 改寫成「scanned、nothing 而且 unseen 各欄是 0 才記有檢查」,並寫明已放行那一欄的「沒看到」是指不進逐條必答、條目仍列在已放行小節,放行檔可由被審差異帶入所以刻意不記有檢查;Systems/secret-scan 那行 [因:] 同步。用 `lumos summary-line` 改,兩篇 lint 0 問題。沒動程式,不寫修正紀錄。
- **放行**:
  - a1:同 r1 A2、r3 a1 理由,專案沒有「整條判定不寫帳」的既有參數開關可對;t_secret_scan_json_quiet_restored 與邊界席逐出口改壞實驗守住。
  - a2:計劃範圍 6 明定用法錯照舊印一行、回 2、不印物件,有 t_secret_scan_json_usage_errors;唯一呼叫端證據包把任何例外都記成沒檢查。
  - b1:同一改壞由 t_evidence_gate_trusted_ref 翻紅守住(編排者重現 3 紅),推送閘跑全套兩支都在。
  - i2:兩筆六欄與指紋全同,逐條必答答一筆就涵蓋兩筆,沒有可分辨的內容少答;而且只發生在讀不到內容的檔,unseen.unread 已讓該列記部分沒檢查。
  - g1:跟 r3 c1 同一件事、同一理由:記部分沒檢查是刻意讓審查席注意有放行(s1 正說明放行檔可由被審差異帶入),每筆放行另列小節可查;措辭意思這輪已寫進筆記(巳組)。
  - s1:同 r3 s1 理由,放行檔讀工作樹是既有放行機制的設計,推送前閘讀同一份;被放行的命中仍列規則、檔、行、指紋,來源記部分沒檢查並寫筆數。
  - s2:50 筆上限修補前就有,超出的寫「另有 N 筆,全文在證據包檔」;證據包檔本身保留全部(至 2000 筆上限,沒放行的最後才刪)。

## 先查世界

- PRIOR-ART:巳組——純粹把筆記摘要對齊程式現況,沒有外部做法可對;照 CLAUDE.md「筆記跟程式對不上時以程式碼為準」改筆記。
- 世界席這輪另外對照了四個面(證據包截斷優先順序對 GitHub code scanning 的 SARIF 軟上限、路徑長度上限對 POSIX 與各檔案系統、gitleaks 的 --redact 與放行呈現、Python 3.14 subprocess 的 preexec_fn 與 restore_signals),四面都對得上,報告附來源網址。沒有一組連兩輪出現而且這輪有 major,不需要方向判定。
