severity: minor

這一包的判定表、事件欄位和各呼叫端大致都對,我沒找到會判錯綠或判錯紅的 bug,只找到 3 條 minor。證據來自我複製出來的 `scripts/` 和一個用假的 `dotnet` 腳本寫 trx 的臨時 repo。沒有真的跑 dotnet。

### 合約測試閘現在也帶 4GB 記憶體上限,文件卻寫「不帶」
severity: minor
blocking: 否,只在記憶體吃很兇的大型方案才可能把本來會綠的跑法變成紅或證不出;使用者自己設 `DOTNET_GCHeapHardLimit` 就會讓出去
引句:「env = {k: (d if v is None else v) for k, v in row["run_env"].items()」
- `_cs_trx_run` 照語言表帶全部 `run_env`。實際有六個變數,多了選擇點壞法專用的 `DOTNET_GCHeapHardLimit=100000000`(十六進位,約 4GB)。
- 計劃本文寫「五個」,〈實作階段補充〉(a) 只說以語言表為準,沒評估對合約測試閘的影響。
- 這個上限原本是為了擋刪陳述類壞法一路吃記憶體,現在連一般合約測試、600 秒的整套跑都受限。
- 只讀碼,沒實測 OOM。⚠ 交編排者判斷要不要在 `_cs_trx_run` 對閘這邊不帶這一個。
- file: `scripts/lumos:84727`(`run_env` 含 `DOTNET_GCHeapHardLimit`)

### `skills/csharp-idioms/SKILL.md` 的一句話已經過期
severity: minor
blocking: 否,只是文件和行為不一致
引句:「只有記憶體上限 `DOTNET_GCHeapHardLimit` 例外:你的環境已經設了就用你的值;合約測試閘與一般的 `guard kill` 不帶」
- 這一句沒被這次改動改到,仍寫「合約測試閘不帶」這些環境變數。
- 這次改動之後合約測試閘一定會帶(上一條已說明)。
- file: `skills/csharp-idioms/SKILL.md:199`

### 節點很多時,帳上那一行超過 4096 位元組,`cs_items` 被丟光
severity: minor
blocking: 否,只影響回頭抽樣的資料,不影響判定;帳照寫、旗標照記
引句:「_gate_event_fit_drop(_rec, "cs_items", _size)」
- 計劃 S5 要求「實際寫進帳的那一行不得超過 4096 位元組」。`_bound_tests_log` 只截 `cs_items`,`nodes` 沒有截。
- 實跑:300 條 `cs_items` 配 3 個短節點,留下 23 條、整行 3923 位元組,符合。
- 實跑:同樣 300 條配 100 個節點,`cs_items` 變 0 條、`cs_items_truncated` 為真,整行仍 7026 位元組。
- `unfilterable` 事件的 `nodes` 是這次所有綁定節點,推送範圍大時可能有幾十個,RETIRE-IF 要抽樣的恰好是這種事件。
- file: `scripts/lumos:1959`(`_gate_event_fit_drop`);`nodes_cap` 的做法在 `_gate_event_fit`,同檔 1940 行附近

### 總結
共 3 條,最高 minor。

**實際跑了什麼**
- **判定表:** 在複本上對 `_bound_cs_judge` 跑了 18 種輸入。包括通過、失敗、被跳過、無命中、零筆、無檔案、碰上限、同名跨類別、巢狀類別、Inconclusive、Pending、中文方法名、配套不在、語言表沒有那一列。落點都跟計劃對得上,沒有落進 `unclassified` 的輸入。
- **`_run_bound_tests` 端到端(假 dotnet):**
  - 正常通過、失敗、被跳過、完全沒寫結果檔、結束碼被吞但結果檔記 Failed、整套跑。
  - 並行 4 路、逾時 1 秒。
  - 拿掉語言表那一列(fail-closed)、讀取配套不在。
  - 全部判定和原因碼都對。
  - 結果夾每次獨立,跑完、逾時都沒有殘留的 `lumos-bttrx-` 夾。
- **`_bound_tests_check`:**
  - 用假的 `_bound_tests_for_diff` 實跑,檢查 `unfilterable`、`red-blocked` 兩種帳上事件欄位(`lang`、`cs_items`、`cs_reasons`)。
  - 檢查 `hints`、`cs_reason_codes`、`non_cs_unproven`、`cmd_bound_tests` 印出和 rc。全部對。
  - 平台根:相對路徑的 repo 外根、repo 內子目錄、舊式單一設定都對。絕對路徑的 repo 外根會寫設定裡的原字串,符合計劃。
- **選擇點改走 `_cs_trx_run`:** 只讀碼比對,`keep_re`、`started` 為 None 不傳、上層目錄退回、逾時不讀、`read_nonzero` 都跟改動前一致。
- **測試子集:** 在複本跑了 `-k bound_tests_cs_`,7 條紅,都是複本沒帶卷證樣本(`governance/review-reports/CSharp測試守衛/evidence/w17`)造成,不是程式問題。
- **改壞實驗:** 排了 14 處、沒有任何一處跑完。機器負載高,一輪要十幾分鐘,中途停掉,所以「測試抓不抓得到」這一項沒驗到。

**圖譜固定席**
- `guard-kill` 的兩條合約(rc 優先序、`--json` 純淨):`_cs_trx_run` 不印東西,`guard kill` 不經 `_run_bound_tests`,讀碼判斷沒違反。
- `bound-tests-gate` 的合約(證不出跑過要擋):C# 沒證據會走 `unfilterable`,實跑確認 rc 1。`no-reader` 也一樣擋。
- 其餘幾篇(`lumos-cli-read`、`測試假綠形態`、`lumos-cli-lifecycle`、`design-loop`)跟這包程式無關。
- 「這次新增的殘留」那條機器算不出來,而且 `governance/residual-index.json` 和 `docs/.governance-log.jsonl` 不在我這一包,我沒判。

**沒驗到**
- 真的 dotnet。
- 測試覆蓋度。
- 並行時兩個 `dotnet test` 在同一個根互踩建置目錄,計劃已承認是實務隱患。

臨時目錄 `/tmp/lumos-seat-work/code-CSharp綁定測試讀結果檔/正確性-sonnet` 已刪。
