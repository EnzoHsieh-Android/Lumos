---
type: project
status: doing
created: 2026-12-01
updated: 2026-12-01
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/guard-kill
  - Systems/pitfalls-code-loop
related:
  - "[[Issues/code-loop-pass自失效追尾]]"
  - "[[Projects/選擇點覆蓋快取看內容_計劃]]"
  - "[[Projects/Android寫法語意情境表態與盲判_計劃]]"
---
# 實驗回饋小修第一批_計劃

## 白話

分帳本 Android 實驗(2026-11-22~12-01)記了 81 個工具問題,2026-12-01 逐條對主線查過:真修掉的 6 條,還在的 58 條。這一批挑四個「卡得最久、改動最小」的:

1. **放行清單讓表態與審查留痕過期**:`lumos lint-waive` 把放行寫進 `.lumos/lint-waivers.json`,提交之後 `code-loop check` 判「記錄之後動了代碼(非純簿記增量)」,表態與留痕都要重做;4b 推送前因此重表態加重記通過好幾次。放行清單是人對告警的回應,不是程式;改成留痕有效性判斷把它當簿記。
2. **合併時限估算沒扣掉快取裡的基準**:覆蓋快取全部命中、基準也已取用時,合併前的時限門仍照「全部支數 × 單價 × 1.5」估,判時間不夠、退回逐支跑。改成只算還沒有基準的那幾支。
3. **盲判步驟印出的指令會重印已判過的格**:`code-loop blind-judge --template` 預設把已判過的段也印出來,要帶 `--missing` 才只印還缺的;推送前擋下時印的步驟沒帶。改成步驟裡帶 `--missing`。
4. **選擇點變異存活 0 卻印「有配方 SURVIVED」**:choice-kill 借 `cmd_guard_kill` 跑,那邊只要任一支測試沒接住某個壞法就往標準錯誤印這句;choice-kill 判的是「整個壞法有沒有被任一支測試殺掉」,這句在 choice-kill 裡是誤導。改成來源是 choice-kill 時不印。

## 為什麼

使用者 2026-12-01 原話:「無人值守，把這個實驗專案的經驗，優化落地到工具鏈」。

PRIOR-ART: 第 1 項沿用既有的簿記豁免做法([[Issues/code-loop-pass自失效追尾]]:留痕之後只動工具自己寫的紀錄,不算改了程式);第 2 項沿用 [[Projects/選擇點覆蓋快取看內容_計劃]] 已做的「快取命中的支連基準一起取用」,只把時限門的計數對齊;第 3、4 項是訊息修正,沒有新機制。

RETIRE-IF: 第 1 項:放行清單之後被拿來夾帶程式改動(例如有人把可執行內容塞進放行檔而留痕沒失效)的事故出現一次,就撤回、改回不算簿記。第 2–4 項是錯誤修正,不設撤除條件。

## 舊否決比對

- 代碼審 code-改動選擇點 r1 的發現 k2(卷證 governance/review-reports/code-改動選擇點/r1-intake.md)當時把文件改成「放行要在 `code-loop pass` 之前提交」,是讓文件跟程式一致,沒有寫「放行檔不能算簿記」的理由;這份改程式不翻任何裁定。
- [[Issues/code-loop-pass自失效追尾]] 的簿記豁免只認 `_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS`;這份不改那兩個(它們有八個以上的呼叫端,小改動閘、推送前測試範圍等都在用),只在留痕有效性判斷與留痕後的提交提示加一個檔。

## 用詞

- **留痕有效性判斷**:`_codeloop_record_valid_ex`,表態與代碼審留痕共用,判「記錄的提交之後只動了簿記」。
- **合併時限門**:`_kill_merge_ready` 最後那道「剩下的時限夠不夠量齊基準」。
- **簿記**:工具自己寫的紀錄(治理帳、審查帳等 `_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS` 列的),留痕之後只動它們不算改程式([[Issues/code-loop-pass自失效追尾]])。
- **放行清單**:`.lumos/lint-waivers.json`(`_LINT_NEW_WAIVERS_REL`;程式訊息裡叫「放行檔」,同一個東西)。
- **配方**:`guard kill` 的一條「壞法 × 一支綁定測試」;choice-kill 把一個壞法拆成每支守的測試各一條配方交給 `cmd_guard_kill` 跑,任一條殺掉就算這個壞法殺掉。
- **第一盲判**:情境題表態之後,另派一個沒看過作者答案的代理逐格判;推送前缺它會擋([[Projects/Android寫法語意情境表態與盲判_計劃]])。
- **實驗編號**:〈白話〉與預期值表來源欄的 T79、T71、T52、T81 等是分帳本實驗私人紀錄的問題編號,只當出處標記;每一項的內容已寫在〈白話〉,不看私人紀錄也讀得懂。

## 範圍

1. **放行清單算簿記(只在留痕有效性)**:新增常數 `_RECORD_VALID_EXTRA_FILES = (_LINT_NEW_WAIVERS_REL,)`;`_codeloop_record_valid_ex` 判「其後的檔皆簿記」時,這個常數裡的檔也算;交給 `_codeloop_bookkeeping_code` 檢查內容的那份清單(現在的過濾式是「不在 `_BOOKKEEPING_FILES` 的」)也把這個常數裡的檔排除。排除之後少了那支函式的「可執行模式」檢查,所以放行清單另做一道:它在目標那一版的模式要是一般檔 `100644`(或被刪除 `000000`),是可執行(`100755`)或符號連結(`120000`)就照舊判過期。`code-loop pass` 留痕之後印「這幾個簿記檔還沒提交」的那份清單也把放行清單列進去(不然照提示只提交治理帳,CI 讀不到放行)。`_BOOKKEEPING_FILES` 與其他呼叫端不動。`lint-waive` 印的「選擇點放行要在 lumos code-loop pass 之前提交」那句改成「放行清單提交後不會讓表態與留痕失效」。
2. **合併時限門只算缺基準的支**:`_kill_merge_ready` 的 `need` 改成「max(`uniq` 裡 `_run_cmd_expand(c.run_cmd, m, name_filter=…)` 不在 `c.baselines` 的支數, 1) × `_CHOICE_MERGE_UNIT_SECS` × `_CHOICE_MERGE_BUDGET_K`」——至少留 1 支的份量,因為 `_CHOICE_MERGE_BUDGET_K` 本來就是替合併基準與至少一個壞法留餘裕,降到 0 會在剩 1 秒時照樣放行、合併基準必然逾時。`c.baselines` 裡的基準包含覆蓋快取取用的與這次逐支量過的(`_KillPrep` 在 `_kill_merge_iter` 之前跑完)。量基準那段算的 `c.merge_need`(印「要先量齊 N 支基準」用的另一處)同樣改成只算缺的支數。
3. **盲判步驟帶 --missing**:盲判步驟的字串只在 `_kt_bj_howto` 組(pitfalls 與 `code-loop check`、推送前擋下兩處呼叫它),步驟①改成 `lumos code-loop blind-judge --template --missing`。`--missing` 的份數是照「還缺的列」算的,寫回一份之後再印下一份份數會變;所以步驟改成「先把每一份都印出來(stderr 會說共幾份),全部派完、全部收回才逐份寫回」。skills/lumos-code-loop/SKILL.md 與 skills/lumos-project-notes/commands/06-代碼審與推送.md 的同一步驟同步。`--template` 預設行為不改。
4. **choice-kill 不印配方層的橫幅**:`cmd_guard_kill` 在 `source` 是 `_CHOICE_KILL_GATE` 時不印「✗ 有配方 SURVIVED……」與「✗ 全部弱證據……」兩句(都是配方層的結論;choice-kill 判的是整個壞法,呼叫時也不接回傳碼);回傳碼照舊。
5. **文件**:Systems/guard-kill 補一條 WHY(第 2、4 項);Systems/pitfalls-code-loop 補一條 WHY(第 1 項,附 RETIRE-IF 的撤回條件);skills/lumos-code-loop/SKILL.md 第 1 步「放行檔不在帳本檔清單,通過後提交它會讓留痕失效」那句改成放行清單提交不會讓留痕失效。

## 不做

- 工具副本更新(vendored 檔)與純筆記提交也讓表態過期(實驗 T81 另一半):工具副本的指紋檔本身可以被改,當簿記會開出夾帶程式的口;純筆記也進審查範圍。另案評估。
- `@Config(sdk…)` 被判成跳過測試(T14、T26、T58):Robolectric 在指定版本超出範圍時會不會跳過測試沒查到官方說明,不先動;等查清楚另案。
- 其他還在的 54 條(清單在使用者私人實驗資料夾 tool-issues-status-2026-12-01.md)。

## 實務隱患

- 夾帶:放行清單當簿記後,記錄之後只改放行清單不會讓留痕失效;放行清單是 JSON、工具只讀不執行,被改成可執行或符號連結的照舊判過期(範圍 1),每筆放行都記治理帳、AI 放的會在推送前小結與健檢一直列出;RETIRE-IF 寫了出事就撤。
- 時限門放寬:全部已有基準時 `need` 從「全部支數」降到「1 支」,剩餘時限少於 1 支的份量照舊擋下(總時限已過、剩餘是負數也一樣擋)。
- 併發與交易:已排除:單人單機依序操作,沿用既有。
- 已排除:金流:只改工具的判斷與訊息,不碰付款或金額計算
- 已排除:對外送出:都在本機判,不對外送任何資料
- 已排除:不可逆:治理帳照舊逐筆追加,改回只要還原這次提交
- 守衛面:不排除——第 1 項改了代碼審留痕與表態的有效性判斷,走設計審。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 留痕之後只動工具紀錄不算改程式 | 既有的簿記豁免 | [[Issues/code-loop-pass自失效追尾]] |
| 快取命中的支連基準一起取用 | 覆蓋快取看內容的做法 4 | [[Projects/選擇點覆蓋快取看內容_計劃]] |
| 四項都是實際卡過的問題 | 分帳本實驗 4b 推送與 S6 實測 | 實測 2026-12-01:4b 推送前因放行清單與工具副本重表態加重記通過五次;2026-11-30 S6 覆蓋快取全命中仍退回逐支跑 |
| 改這批 | 使用者方向 | 使用者 2026-12-01:「無人值守，把這個實驗專案的經驗，優化落地到工具鏈」 |

## 驗收條款

- [S1] 當表態或代碼審留痕記在提交 A,之後的提交只改了 `.lumos/lint-waivers.json`(或連同治理帳),留痕有效性判斷 應 判有效;同一個提交若另外改了任一支程式檔,或放行清單被改成可執行模式 應 照舊判過期 [test:t_record_valid_waivers_bookkeeping]
- [S2] 當 `code-loop pass` 記完留痕、工作目錄裡放行清單與治理帳都沒提交,印的提交指令 應 兩個檔都列 [test:t_pass_dirty_lists_waivers]
- [S3] 當合併時限門算時限、這組 3 支守的測試裡 2 支的基準已在 `c.baselines`,需要的秒數 應 只照 1 支算;3 支都在時 應 照 1 支算(不是 0) [test:t_kill_merge_need_counts_uncached]
- [S4] 當推送前因缺第一盲判擋下,印的步驟 應 是帶 `--missing` 的 `blind-judge --template`,而且 應 說先把每一份都印出來再寫回 [test:t_bj_steps_use_missing]
- [S5] 當 choice-kill 經 `cmd_guard_kill` 跑配方、有配方是 survived 或全部是弱證據,標準錯誤 應 沒有「有配方 SURVIVED」「全部弱證據」兩句;直接跑 `guard kill` 時 應 照舊印 [test:t_choice_kill_no_recipe_survived_banner]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 記錄在 A;A..B 只改 `.lumos/lint-waivers.json` 與 `docs/.governance-log.jsonl` | 有效 | 範圍 1;實驗 T81 |
| S1 | 記錄在 A;A..B 改了 `.lumos/lint-waivers.json` 與 `src/x.kt` | 過期 | 範圍 1 只放寬放行清單 |
| S1 | 記錄在 A;A..B 只把 `.lumos/lint-waivers.json` 改成可執行(100755) | 過期 | 範圍 1 模式檢查 |
| S2 | 留痕後 `git status` 有 `docs/.governance-log.jsonl` 與 `.lumos/lint-waivers.json` 未提交 | 提交指令列出兩個檔 | 範圍 1 留痕後提示 |
| S3 | 3 支守的測試、2 支已有基準、剩餘時限是 1 支所需的 2 倍 | 合併照跑 | 範圍 2;實驗 T79 |
| S3 | 3 支守的測試、都沒有基準、剩餘時限是 1 支所需的 2 倍 | 因時限擋下 | 範圍 2 原行為保留 |
| S3 | 3 支都已有基準、剩餘時限是 1 支所需的 2 倍 | 合併照跑 | 範圍 2 全命中 |
| S3 | 3 支都已有基準、剩餘時限 1 秒 | 因時限擋下 | 範圍 2 至少留 1 支 |
| S4 | 缺第一盲判的推送前擋下 | 步驟①含 `--template --missing` | 範圍 3;實驗 T71 |
| S5 | choice-kill 跑一個壞法:先排一支沒接住、再排一支殺掉的配方(殺掉後同組略過,所以沒接住的要排前面) | 標準錯誤沒有「有配方 SURVIVED」 | 範圍 4;實驗 T52 |
| S5 | `lumos guard kill` 一條配方 survived | 照舊印那句、回 1 | 範圍 4 只限 choice-kill |

## 回退

還原這次提交即可;放行清單回到不算簿記後,之前因它而判有效的留痕下一次檢查會照舊判過期、重做表態與留痕,不留壞資料。

## 天花板

1. 只修四項;實驗記的其他問題照樣在。
2. 第 1 項只放寬放行清單一個檔,工具副本與純筆記照舊讓表態過期。
