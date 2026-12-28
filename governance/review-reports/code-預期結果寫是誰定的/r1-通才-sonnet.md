severity: major

## F1 兩列只差空白(或兩條條款原句相同)時,`spec-origin` 直接當掉

severity: major
blocking: 是
依據: repro: `cd /Users/enzo/orca/workspaces/lumos-toolchain/who-decided && PYTHONDONTWRITEBYTECODE=1 python3.14 - <<'E'`(內容如下)
```
from importlib.machinery import SourceFileLoader; import importlib.util as u
l=SourceFileLoader("lm","scripts/lumos"); L=u.module_from_spec(u.spec_from_loader("lm",l)); l.exec_module(L)
T="""# x
## 驗收條款
- [S1] 當金額剛好 500,系統應不打折。 [test:t_a]

## 預期值表
| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 金額 500 | 不打折 | AI 定:沒選「打折」,門檻不含本身 |
| S1 | 金額500 | 不打折 | AI 定:沒選「打折」,門檻不含本身 |
"""
src=L._es_view(T,lambda p:(None,"bad","x"))
for r in src["rows"]: print(r["id"], r["lines"], "said" in r)
try: L._es_queue(src,[],[])
except Exception as e: print("ERR",type(e).__name__,e)
E
---輸出(行號依實驗檔而定)---
t-2eeedc91 [12] False
t-2eeedc91 [13] True
ERR KeyError 'said'
```
引句:「四格一模一樣的兩列當成同一筆:編號只有一個,判讀與回答一次套到每一列」

- **原因**:合併列看的是原始四格;題號卻是去掉所有空白後算的,而且只含條款原句,不含條款編號。所以會出現兩列、同一個題號。
- **走到哪**:file: `scripts/lumos:23352` 用題號建字典,只留最後一列;file: `scripts/lumos:23354` 只替留下的那列補 `said`。之後 `_es_queue` 與 `_es_print_lists` 讀另一列的 `r["said"]` 就丟 `KeyError`。
- **結果**:我用真的 CLI 在臨時專案跑過,`spec-origin` 印 traceback(`_so_report` → `_es_fill` → `_es_queue`)。`spec-gate` 印「細節出處: 算不出來(KeyError: 'said');來源欄這次沒讀成」。`--answer`、`--decisions rows` 走同一個 `_so_report`,也會一起壞。
- **最小修法**:對每一列補 `said`(`for r in rows: if r["kind"] in ("ai","ask"): r["said"] = said.get(r["id"])`)。另外把同題號的列併成一筆(`lines` 相加),清單與先問的五題才不會重複。

## F2 用 `--answer v-…` 記的回答沒寫當時問什麼,只說「照建議做」也能當依據

severity: major
blocking: 是
依據: repro: 同 F1 的載入方式,再跑下面這段
```
rep={"restate":None,"src":{"rows":[],"said":{}},"decisions":None,"quotes":[],"ask":[{"id":"v-12345678","values":[{"value":"400"}]}],"rest":[],"degraded":[]}
print("answer_target:",L._so_answer_target(rep,"v-12345678"))
T="""# x
## 需求原話
- [Q1] 主人 2026-12-20 答 v-12345678 照這樣「400」
  > 照建議做
## 驗收條款
- [S1] 當退款,系統應通知客服。
## 預期值表
| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 退款一筆 | 寄信給客服 | Q1「照建議做」 |
"""
src=L._es_view(T,lambda p:(None,"bad","x"))
print([(r["kind"],r["why"]) for r in src["rows"]])
print(L._sd_said_block(src["quotes"]["Q1"],True))
---輸出---
answer_target: ('v-12345678', [['400']], [])
[('human', [])]
[Q1] 主人 2026-12-20
> 照建議做
```
引句:「例外:用 `--answer` 記下的回答(哪一種題號都算),當時問的是什麼就寫在原話底下」

- **原因**:設計讓回答免受「只是同意」檢查,前提是原話底下寫了當時問的那一題。實作只看標頭有沒有 `答 …`(file: `scripts/lumos:23298`)。
- **前提不成立的兩種情況**:
  - `v-` 題走 `--answer` 時,附註行是空的(file: `scripts/lumos:21948` 回 `[]`)。
  - 手寫的 `答 v-00000000 照這樣` 配「照建議做」,我實跑也判成「引句存在」。
- **結果**:一列跟那句話完全無關的預期被標「引句存在」,並從「AI 先定的」清單與先問的五題消失。送沒參與的 AI 看的材料裡,也只有「照建議做」,沒有問題。S17 要求這種要點名。
- **最小修法**:免檢查的條件改成 `q.get("asked") or pick`,沒有附註行的照樣查只是同意。`v-` 題走 `--answer` 時也寫一行當時問的值與位置。

## F3 用 `--asked` 回答一列時,當時的那一列沒被記下來

severity: major
blocking: 是
依據: repro: 臨時專案裡放一列 `| S1 | 金額 500 | 不打折 | AI 定:沒選「打折」,門檻不含本身 |`,設 `LUMOS_EXPECTED_SOURCE_SINCE=2026-12-01`。執行 `spec-origin P_計劃 --asked q.json --quote="B"`(q.json 是 `[{"id":"t-2eeedc91","question":"門檻怎麼算","options":{"A":"含","B":"不含"},"now":"B"}]`),再把那列預期改成「打九折」,重跑 `spec-origin P_計劃`
```
人回過,當時那一列已經改掉或拿掉(1 件;有沒有照做請看一眼):
  t-2eeedc91 當時的列:門檻怎麼算
     人最後回:選了 B「不含」(Q1,照這樣)
```
引句:「return (qid, [[]], [_sd_asked_line(_es_row_text(r))]) if r else」

- **原因**:`_so_answer_target` 備好的那一列文字,在 `--asked` 這條路被丟掉(file: `scripts/lumos:22098` 的 `_more`)。寫回時只寫題目文字(file: `scripts/lumos:22122`)。
- **結果**:那一列改掉或刪掉後,「當時的列」印的是寫計劃的 AI 另外改寫的問題,條款、輸入、原預期、來源全部遺失。人看不出有沒有照做。S7 要求「把當時的列與原文一直印在另一段」,設計也寫「跟現有題號一樣,記下當時問的那一列」。
- **最小修法**:`t-` 題在 `--asked` 寫回時,附註行同時寫列文字與題目,例如 `_sd_asked_line(列文字 + ";問法:" + 題目)`。

## F4 選擇點併題時,對「待問」的列仍教人加 `--as-is`

severity: minor
blocking: 否
依據: file: `scripts/lumos:23127`
引句:「AI 定的列可以加 `--as-is`(照這樣);待問的列不收」

- **原因**:`_es_fill` 把來源欄的列放進 `rep["decisions"]` 的 ask 與 rest,`_sd_points` 會一起併進 `choice-points`。
- **實跑**:用 `_sd_merge_asks` 餵一列待問,印出 `記回答:… --answer t-9903fb04 --quote="<那個人的原話>"(照這樣就加 --as-is)`。
- **結果**:照做加上 `--as-is` 會被 `_so_answer` 擋下「這一列是待問,沒有「這樣」可以照」。`_sd_print_how` 有加這句例外,這一處沒有。
- **最小修法**:`open_[0]["g"]` 是待問列時,拿掉括號那一句。

## 固定席筆記逐組回答

鏡頭檔是 `/private/tmp/who-decided-lens.txt`。

- **lumos-cli-read(search 預設排除 superseded)**:不影響。這一包沒碰 search。
- **guard-kill(回傳碼優先序、`--json` 純度)**:不影響。沒改 guard kill。
- **design-loop(處置閘第五步)**:不影響。條款解析 `_clause_rows_noindex` 只被呼叫,沒被改。
- **pitfalls-code-loop**:不影響。沒改分級或留痕。
- **測試執行器、bound-tests-gate**:不影響。這一包沒改執行器,也沒改綁定測試的跑法。
- **測試假綠形態(還原翻紅要有前置斷言)**:這一包不含測試檔,沒有可判的新釘子。
- **lumos-cli-lifecycle(re-inject 保留 sentinel 外內容)**:不影響。沒碰注入。
- **超出上限只列名的那些**:沒有逐篇讀,不下判斷。
- **殘留問答**:鏡頭檔寫「這次新增的殘留算不出來」,沒有列出任何一筆,所以沒有可逐條回答的項目;我也沒有另外翻 `governance/residual-index.json`。

**沒做的**:沒跑任何既有測試;只驗了上面列的實驗。我自己那層臨時目錄已刪。

總結:最嚴重等級 major,blocking 共 3 條(F1、F2、F3),另有 1 條 minor(F4)。
