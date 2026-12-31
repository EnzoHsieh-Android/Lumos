severity: minor

## F1 本次新寫的 reference.md「天花板」句沒帶「Codex 沒驗」
severity: minor
blocking: 否
引句:「改檔時附的要改完那一次才看得到,想在改之前判就先跑 `lumos impact`」
依據: file: `skills/lumos-project-notes/reference.md:324`

- **問題**：為了修 d 而新寫的這句，把「改完才看得到」寫成通則，沒有限定是 Claude Code 實測。這和 b 要修的是同一類說法。
- **影響有限**：同一節往上十行左右（314 行）已寫「Claude Code 實測，Codex 沒驗」。只有單看 324 行的人（例如用搜尋命中）會以為 Codex 也驗過。
- **歸因**：有證據的修復回歸（只是措辭精度）。
  - `git show 4349236a1:skills/lumos-project-notes/reference.md | sed -n 324p` 是「…(Claude 動手前判)…」，沒有看得到時點的宣稱。
  - `d3e25948c` 的同一行是上面那句，沒有限定詞。

## ① a–e 是否修好
- **a 修好**：兩張 stack-gate 圖的 `aria-label` 改成「改檔時」和 "when you edit"，和同檔的 `<desc>`、圖上文字（"① When you edit"、「① 改檔時」）一致。`assets/*.svg` 全部能用 minidom 解析。
- **b 修好**：README 中英、ONBOARDING、ARCHITECTURE、圖譜即合約.md、SKILL.md、reference.md 314 行，以及 csharp、java、kotlin、node、python、react、swift、vue 八支慣例技能都補上了。殘留只有 F1 那一句。
  - 圖譜筆記 `Systems/效能檢核目錄`、`MOC/index`，以及 `scripts/lumos:49901` 的內部註解，也寫「改完那一次才看得到」而沒提 Codex。它們不在 b 點名的範圍內。
- **c 修好**：
  - RETIRE-IF 改成「就不再回頭量(本篇已標完成)」，和 `status: done` 一致。
  - 48% 和 73% 與同篇第 73 行的 84 次裡 40 次、61 次相符。
  - 「222 檔次是把壓縮掉的算進去」和計劃第 105 行的「那一段對話裡沒看過」，以及第 77 行的定義（從最近一次壓縮之後算起）相符。
  - 「認改檔的方法不同」：調研篇寫「命令列差異，沒有才看指令寫法」，計劃篇用混合判法。
  - 括號成對，句子讀得通。
- **d 修好**：「Claude 動手前判」已移除，新句和同節說法不再打架。
- **e 修好**：`impact-hook.py` 只改了兩個標題字串和兩段說明文字，判斷邏輯沒動。
  - 新說明寫「它自己在最前面講過怎麼對照」。`closing=""` 的唯一路徑在 `impact-hook.py:970`，`command-notes-hook.py` 的 `HEAD` 確實寫了「是你改的又有牴觸,現在就修」，說明屬實。

## ② 有沒有弄壞別的、有沒有夾帶
- **切段**：`recount.py` 的 `SEC_STACK` 是 `^\[.+ 效能檢核——`，新舊標題都認得。`test_045` 的樣本字串跟著改了。
- **其他依賴舊字樣的地方**：repo 內（排除 governance 與帳本）搜「順答」沒有命中。
- **測試**（`python3.14 scripts/test_lumos.py -k <關鍵字>`，全過）：

| 關鍵字 | 通過數 |
|---|---|
| `lens_recount` | 111 |
| `idioms` | 1015 |
| `t_impact_hook` | 264 |
| `skill` | 344 |
| `readme` | 9 |

- **夾帶**：快照材料裡的每個 hunk 都對得上 a–e。提交區間另有帳本與第一輪卷證檔；依 `r2-repair-binding.json` 屬歷史卷證。`r1-*` 的內容我沒讀。

## ③ 還有沒有漏改的同類說法
- 我在對外文件、技能、範本、掛鉤和圖裡，沒找到還在宣稱「改之前就看得到推播」的句子。
- `assets/workflow-*.svg` 與指令參考的「動手前先讀」是叫讀者自己去查，不算同類。
- `impact-hook.py:772` 的失敗訊息仍稱「改檔前的筆記推播」。它指的是在改檔前跑的那支掛鉤，沒有宣稱模型何時看到，所以不列為發現。

## 固定席分組判定
| 節點 | 判定與理由 |
|---|---|
| `lumos-cli-read`（合約：search 預設排除 superseded） | 不影響，沒動搜尋邏輯 |
| `測試假綠形態`（合約：翻紅釘要有前置斷言） | 不影響，測試只換樣本標題，斷言沒變 |
| `design-loop`（合約：處置閘第五步） | 不影響，沒動閘的邏輯 |
| `bound-tests-gate`（合約：綁定測試逐支真跑） | 不影響，沒動閘的邏輯 |
| `改檔前推播`、`codex-harness` | 不影響，改字方向和兩篇 FACT 一致（Claude Code 改完才看到、Codex 沒驗） |
| `README圖產生器` | 不影響，產生器沒改，改到的兩張是 stack-gate 圖 |
| `測試執行器` | 不影響，沒動執行器 |

只列名的節點我沒有逐篇讀。本次程式改動只有字串與說明，沒看到會碰到它們行為的路徑。

**角色鏡頭**
- `be-api-compat`：唯一有機器讀取端的字串是效能檢核標題，舊紀錄和新輸出都能被 `recount.py` 解析。
- `be-authz`：沒有端點改動，不適用。

## 讀了什麼、沒查什麼
- **讀了**：`r2-snapshot.patch`（全 593 行）、`r2-repair-binding.json`、`r2-evidence.json`、`recount.py` 的切段段落、`command-notes-hook.py` 相關段落、調研與計劃兩篇筆記的相關行。
- **沒查**：
  - 全套測試和 doctor、lint 沒跑。
  - Codex 實際何時看到推播沒有實測。
  - 48%、73%、222/315 這些數字沒有重算原始對話紀錄，只核對了筆記之間是否一致。
  - 秘密掃描的證據是「部分沒檢查」，我沒有另外補掃。

我沒有改 repo 裡的任何檔，自己那一層臨時目錄已刪掉。
