# r3 收貨紀錄(code-秘密掃描JSON與證據包修補)

七席全數交回(正確性、邊界、整合、資源、通才、架構對齊、資安,皆 sonnet,皆沒參與 r1、r2)。格式全數合格、引句全數錨定,沒有退件。這輪派工詞加重了刪檔範圍(上一輪有一席刪了整個審查席根目錄),七席都只刪自己那一層,邊界席刪完確認資源席目錄仍在。refcheck 的 missing 都是席位說「沒改到」的 `governance/residual-index.json`,不是證據。

## 發現編號

| id | 席 | severity | 一句 |
|---|---|---|---|
| C1 | 正確性 | minor | 有放行命中時證據包把秘密掃描記成部分沒檢查,詳情寫「沒看到:已放行的命中」,措辭不精確 |
| B1 | 邊界 | minor | 已放行小節的 50/51 筆上限沒有測試 |
| B2 | 邊界 | minor | --json 另三條用法錯路徑(--push-remote 配對、--push-state、找不到 repo)沒測 |
| B3 | 邊界 | minor | 同行兩把密鑰的 -2 尾碼依指紋排序,其中一把放行或消失後另一把編號會變 |
| I1 | 整合 | minor | 已放行與沒放行的命中共用 2000 筆上限,放行的占滿時真命中被擠出逐條必答 |
| I2 | 整合 | minor | evidence-pack 的 --help、命令說明表與家節點職責句仍寫只收新增告警閘與 pitfalls |
| R1 | 資源 | minor | 同 I1 |
| G1 | 通才 | major | 同 I1:2100 筆放行加 3 筆真命中,真命中 0 筆留下,違反計劃「密鑰命中永遠最後才刪」 |
| G2 | 通才 | minor | _lint_wt_reap 先刪借用資料夾再殺工具群組,順序與強制結束相反(席位四種訊號都沒重現) |
| A1 | 架構對齊 | minor | 靜音用模組層全域旗標,鄰居用參數 |
| A2 | 架構對齊 | minor | 「二分找最多能留幾筆」檔內已有 _gate_event_fit_drop,證據包另寫一份 |
| A3 | 架構對齊 | minor | 登記表現在有 work、temps、borrowed_dirs 三種暫存格 |
| S1 | 資安 | minor | 放行檔讀工作樹,作者寫入自己秘密的指紋即可把命中移到「不用逐條回答」 |

## 重現表

| id | 怎麼重現 | 結果 |
|---|---|---|
| G1、I1、R1 | 三席各自載入 scripts/lumos 直接餵 `_evidence_pack_build`:通才 2100 放行+3 真命中、資源 2100 放行+5 真命中、整合 2000 放行+1 真命中 | HIT(三席獨立一致):真命中留 0 筆,逐條必答小節消失,只剩「另有 N 筆」;修前 e583c8c6 不產生放行條目 |
| I2 | `evidence-pack --help` 說明段沒有 secret-scan(整合席實跑) | HIT |
| B1、B2 | 讀測試:waived 組只有 1 筆;S17 只測兩種用法錯 | 採信(測試缺口,修補時先寫會紅的案例) |
| G2 | 讀 `_lint_wt_reap`:`_lint_wt_reap_borrowed(reg)` 在殺 procs 之前 | 採信(程式讀取;席位實跑未重現殘留) |
| C1、B3、A1、A2、A3、S1 | 讀程式與席位實跑描述 | 採信,處置見下 |

refuted-set:none。

## 修補因果(第 3 輪)

- 上一輪修補造成:G1、I1、R1(r2 修 S1 把放行條目放進證據包同一來源)、B1(r2 新增放行小節沒補上限測試)、A3(r2 修 A1 新增 borrowed_dirs 格)、G2(r2 新增 _lint_wt_reap_borrowed 放在收尾最前面)。
- 原有:A1、A2(席位以兩版計數證明修前就有)、I2(r1 實作接上來源時漏同步)、B2(r1 新增 --json 時就沒測)。
- 未判定:C1(waived 歸在 unseen 是 r2 修補定的欄位,措辭是否算回歸沒對照)、B3、S1(放行檔讀工作樹是既有放行機制的設計)。記帳 regression-set 只列判定為修補造成的。

## 依根因分組與處置

- **丑:放行命中擠掉真命中**(G1 major;I1、R1、B1 minor)→ 折。證據包截斷時,同一個 secret-scan 來源內先刪已放行的、最後才刪沒放行的(排序鍵把 waived 放前面當優先刪除,或兩組分開計上限,沒放行的組保證不被放行的擠掉);補案例:2100 放行+3 真命中 → 3 筆真命中全留、逐條必答仍在;放行小節 50/51 筆上限與「另有 N 筆」。
- **寅:說明沒跟上**(I2 minor)→ 折。evidence-pack 的 --help、命令說明表、Systems/證據包 的 responsibility 寫明三個來源。
- **卯:收尾順序**(G2 minor)→ 折。`_lint_wt_reap` 先殺工具群組、再刪借用資料夾,跟強制結束同順序;補一個斷言順序的案例。
- **辰:用法錯路徑沒測**(B2 minor)→ 折。補三條用法錯各回 2、不印物件的案例。
- **放行**:
  - A1:同 r1 A2 理由——專案沒有「整條判定不寫帳」的既有參數開關可對,改逐層傳參要動十幾個呼叫點;t_secret_scan_json_quiet_restored 守住還原。
  - A2:兩份目標不同(證據包按來源群組刪並同步改 omitted;_gate_event_fit_drop 是單筆事件欄位截字),抽共用要改治理帳寫入路徑,收益小;修補前就有。
  - A3:三格各有用途(work 擁有者單一工作樹、temps 暫存檔、borrowed_dirs 借用者資料夾),說明寫在 _lint_wt_begin,收尾共用 _lint_wt_reap。
  - C1:計劃範圍 6 明定 waived 是 unseen 的一欄,狀態記部分沒檢查是刻意讓審查席注意有放行;被放行的每一筆另列小節可查。
  - B3:編號只在單份證據包內穩定,跨輪引用以指紋為準(小節與條目都帶指紋);改成跨輪穩定要另立編號規則,不在範圍 6。
  - S1:放行檔讀工作樹是既有放行機制的設計,推送前閘讀同一份;被放行的命中仍列在派工詞、證據包記部分沒檢查並寫筆數,看得到。

## 先查世界

- PRIOR-ART:丑組——GitHub code scanning 對 SARIF 每個 run 的結果有軟上限,超過時「只保留前 5000 筆、依嚴重度優先」,其他軟上限也是「顯示最高優先的資訊」;即截斷時先留重要的、先砍次要的。採用:同一來源內真命中優先於已放行命中,放行的先刪。來源 https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/troubleshoot-sarif-uploads/results-exceed-limit 、 https://docs.github.com/en/enterprise-server@3.17/code-security/reference/code-scanning/sarif-files/troubleshoot-sarif-uploads/results-exceed-limit
- PRIOR-ART:卯組——同專案〈中斷處理照兩段式〉與強制結束收尾既有順序(先收程序群組、再刪殘骸),沿用,不另找外部。
- PRIOR-ART:寅、辰組——文件同步與測試補齊,沒有外部做法可對,照專案既有說明表與 S17 案例形狀補。
