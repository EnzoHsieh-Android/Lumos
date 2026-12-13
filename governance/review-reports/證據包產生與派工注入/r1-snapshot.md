---
type: project
status: todo
created: 2026-12-11
updated: 2026-12-11
tags:
  - type/project
  - status/todo
  - scope/loop-engineering
lands_in:
  - Systems/證據包
  - Systems/派工鏡頭
  - Systems/codex-harness
related:
  - "[[Projects/證據先行代碼審_計劃]]"
  - "[[Projects/派工鏡頭注入_計劃]]"
  - "[[Projects/新增告警閘_計劃]]"
---
# 證據包產生與派工注入_計劃

## 白話

[[Projects/證據先行代碼審_計劃]] 拆出來的第一份(2026-12-11 使用者裁「拆成三份小計劃」):派代碼審查員之前,先把確定性工具的結果收成一份「證據包」檔存進卷證,派工詞貼一行指路,派工掛鉤把證據包放在派工附加內容的最前面。審查員先判讀證據、再找證據沒涵蓋的問題。好比看診前先把檢驗報告放在病歷最上面。

這份只管「產生證據包」與「把它送到審查員眼前」;記帳時怎麼判依據在 [[Projects/記帳依據判讀與誤報紀錄_計劃]],每席 token 統計在 [[Projects/每席token統計_計劃]]。沿用總綱的已裁決定 d2(第一版就接密鑰掃描與只看改動的掃描)與 d7(密鑰命中在派工詞逐條必答、Semgrep 當一般新增告警來源)。

## 為什麼

總綱〈為什麼〉:使用者要 AI 先依工具與客觀證據收集、再推理。總綱設計審三輪(累計 81 條折入)指出這一塊的難處都在跟既有機制接線:新增告警閘哪個模式能跑已提交範圍、派工掛鉤怎麼認新標記、鏡頭快取與截斷怎麼共存、密鑰會不會跟著程式片段外洩。拆出來單獨審,範圍小、審查員能專心查接線。

PRIOR-ART: Google Tricorder 把分析器結果放進審查畫面、Meta Infer 審查時呈現比批次清單有效(總綱〈依據來源〉);本 repo 既有的 `spec-freeze --out` 加 `LUMOS-SPEC:` 標記行做法(產物寫成卷證檔、派工詞貼一行、掛鉤認標記轉旗標)——本計劃照抄這個形狀。最小解層級=新增一支指令寫卷證檔、掛鉤多認一種標記、鏡頭多一個前置段;不設快取與鎖。

RETIRE-IF: 上線滿三個月,證據包有內容的代碼審迴圈裡,審查員報告的 `依據:` 行指到證據編號的發現,最後被折入的少於全部折入的一成(證據包幾乎沒被用上)——就拿掉派工注入、證據包只留給人看。

## 範圍

1. **產生證據包**:新增 `lumos evidence-pack <base>..<head> --out governance/review-reports/<編號>/rN-evidence.json`,由編排者在凍結材料那一步跑(掃描要跑一陣子,放背景跑)。範圍跟那一輪凍結 patch 相同(代碼審是 merge-base..HEAD 的完整範圍,不是修補差異)。範圍檢查照 `dispatch-lens`:base 等於 head 回 2、base 不在主線回 4。檔頭記 base 與 head 的完整提交編號、格式版本;每筆帶來源、規則代號、檔、行(工具有給時另帶欄與提交)與編號,**不附任何程式片段**(審查席自己開檔讀;不附片段就不會把密鑰或大段程式帶進卷證與派工詞)。來源狀態列記每個來源成功或沒檢查(附原因)。檔裡不放產生時間;條目依「來源、檔、行、規則、欄、提交」排序;編號是 `E` 加上這六個欄位(缺的欄寫空字串)以 `\x1f` 串接後 sha256 的前 8 個十六進位字;六欄全同的條目併成一筆。同一組輸入重跑逐位元相同。寫完印一行 `LUMOS-EVIDENCE: <路徑>#<sha256>`。實作時開 `Systems/證據包` 管這支指令(`lumos new system`)。
2. **寫檔規則**:`--out` 只收執行所在 repo 的 `governance/review-reports/` 底下;先寫暫存檔、再用硬連結建目標(目標已存在就失敗、不覆蓋),所以兩個程序同時寫同一個 `--out` 而內容不同時只有一個成功、內容相同時兩個都成功。目標已存在而內容相同算成功(重跑);內容不同就拒絕,訊息印出刪掉舊檔的字面指令或改用下一輪的檔名。證據包超過 1 MB 時只寫得下的前面幾筆,來源狀態多一列「另有 N 筆沒寫進來」。
3. **第一版來源**:①新增告警閘的結果:呼叫範圍版判定 `_lint_new_verdict(repo, "<base>..<head>")`(不是 `--worktree` 模式:那個模式只看工作樹上還沒提交的檔、而且只准跑 ast-grep),外面用 `_lint_wt_begin(handler=False)`/`_lint_wt_end` 包起來借用子程序登記表(`_lint_spawn` 在登記表有值時本來就登記子程序群組;`handler=True` 裝的是單段處理器、直接強殺,不用),SIGTERM 另裝兩段式處理(第一次轉成例外走 finally 收掉登記的群組與暫存、並提示再送一次強制結束,第二次強制結束);範圍版判定開 `.lumos/lintbase-*` 暫存目錄後,在登記表有值時把它寫進登記表的 `work`(比照工作樹模式的登記點),被結束時一起刪掉。結果只取規則代號與位置,來源寫 `lint:<driver 名>`;判定狀態是 clean、blocked 或 warn 才算有檢查;其餘(off、no-config、no-files、not-checked、env-unavailable)來源狀態記「沒檢查」並附狀態。②密鑰掃描:呼叫 `lumos secret-scan --json`(〈範圍〉5)。③風險分級的內建提示與棧別提問表態:`pitfalls --diff <範圍> --json --no-lint`(不帶 `--no-lint` 會再跑一輪專案 lint,跟①重複)。④圖譜鏡頭的合約節點:`impact --diff <範圍> --json` 的 `results[].contract`(外部事實行只在 dispatch-lens 文字輸出裡產生,`impact --json` 拿不到,第一版不收)。③④本來沒有位置,檔與行寫「-」。
4. **派工注入**:派工掛鉤(`scripts/hooks/claude/dispatch-lens-hook.py`,家在 Systems/codex-harness)多認一行 `LUMOS-EVIDENCE: <路徑>#<sha256>`(值取到行尾,最後一個 `#` 之後是 sha256,路徑可含空白),轉成 `lumos dispatch-lens --evidence <路徑>#<sha256>` 傳下去;舊版 lumos 不認 `--evidence` 時(rc2、沒輸出)掛鉤重叫一次,重叫前把 `--evidence` 與它後面那個值一起拿掉(現在的 `_opt_flags` 只拿掉不帶值的旗標,照抄會把值留成多餘參數、再回 rc2),照舊附圖譜段。lumos 讀檔沿用 `spec-freeze --out` 那套工作樹讀檔防護(`_repo_walk_lstat` 逐段 lstat、`_spec_freeze_lstat`、`O_NOFOLLOW` 開檔、讀上限加一位元組判超長;上限 1 MB,同寫檔上限),只收 repo 內的一般檔,比對 sha256,把證據包段組在輸出最前面(`_lens_emit_with_extra` 新增 `prefix` 參數:人讀輸出印在原輸出之前,JSON 輸出放 `evidence_text` 欄位、rc0 時併在 `text` 最前面,不進 `parts`、不重複;掛鉤的 `_extra_text` 多讀 `evidence_text` 並排在最前,lumos 自己逾時或 rc 不是 0 而仍有 JSON 時——跟 `role_text`、`arch_text` 一樣——證據包段照附)。掛鉤外層逾時(拿不到 lumos 任何輸出)時證據包段附不上,跟角色段、目標架構段現在一樣(見〈不做〉)。`cmd_dispatch_lens` 入口只帶 `--evidence` 時也要走附加段那條路。檔不在、讀不到或 sha256 對不上時附一行「證據包沒附上」與原因代碼,派工照常、rc 不變;原因代碼另立 `_LENS_EVIDENCE_FAIL_CODES`(不併進 `_LENS_FAIL_CODES`:那一組是範圍與計劃失敗、會讓 dispatch-lens 非零結束,掛鉤的 `LENS_FAIL_REASONS` 要跟它相等),掛鉤另立對應的原因句表。Codex 編排(SubagentStart 領席)第一版不附證據包(回頭條件見文末)。
5. **證據包段的內容與字數**:證據包段自己的上限是 `_LENS_TEXT_MAX` 的一半,不動圖譜段的上限與鏡頭快取(總長因此可能超過 `_LENS_TEXT_MAX`;角色段與目標架構段現在本來就接在上限之外)。段內順序:來源狀態列(含「資安沒掃到」)最前、再來密鑰命中「逐條必答」小節(最多 50 筆,超過印「另有 N 筆,全文在 rN-evidence.json」)、最後其他證據;放不下時只從最後一部分刪、印「另有 N 筆沒列」。證據包不收工具訊息;會進派工詞的外來字串(規則代號、檔名、driver 名)照鏡頭既有的注入框與控制字元處理。
6. **密鑰掃描接口**(依賴 Systems/secret-scan,寫這版時在本機分支 `csharp-sec-b`):`secret-scan` 加 `--json`,只印規則、檔、行、提交前 8 碼與指紋;`--json` 模式**不寫治理帳**、有命中也回 0(命中是資料不是失敗),比照新增告警閘判定函式「檢查本身不寫帳」。工具沒裝、太舊、逾時時,證據包來源狀態記「沒檢查」並另標「資安沒掃到」。它合進主線之前這一項不實作。
7. **開關**:`.lumos/config.json` 的 `evidence_pack.gate`,值 on/off(比照既有 `note_lint.gate` 等區塊的形狀);off 時掛鉤照樣傳旗標、lumos 不附證據包段也不印任何字樣。

## 驗收條款

- [S1] 當同一個 `<base>..<head>` 在輸入不變下連跑兩次 `lumos evidence-pack`,兩份檔應逐位元相同;兩筆來源、規則、檔、行相同而欄不同時編號應不同,六欄全同的兩筆應併成一筆 [scope:1] [test:t_evidence_pack_stable_ids]
- [S2] 當證據包寫成,檔頭應有 base 與 head 的完整提交編號,每筆只有來源、規則、檔、行、編號(與工具有給的欄、提交),沒有任何程式片段欄位 [scope:1] [test:t_evidence_pack_fields_no_snippet]
- [S3] 當範圍邊界異常,`evidence-pack` 應在 base 等於 head 時回 2、base 不在主線時回 4;範圍內沒有任何證據時照樣寫檔、證據清單為空、來源狀態照列 [scope:1] [test:t_evidence_pack_range_edges]
- [S4] 當 `--out` 指到 `governance/review-reports/` 以外應拒絕;目標已存在而內容相同應成功、內容不同應拒絕並印出刪檔的字面指令;兩個程序同時寫同一個 `--out` 而內容不同,應只有一個成功 [scope:2] [test:t_evidence_pack_out_guard]
- [S5] 當證據包內容超過 1 MB,寫出的檔應不超過 1 MB,來源狀態多一列另有幾筆沒寫進來 [scope:2] [test:t_evidence_pack_size_cap]
- [S6] 當範圍內有已提交的改動,而 `.lumos/lint.json` 宣告的命令會對它報一筆告警,證據包應收到那一筆(規則代號與位置,來源 `lint:<driver 名>`) [scope:3] [test:t_evidence_pack_lint_range_mode]
- [S7] 當新增告警閘判定狀態是 off、no-config、not-checked、no-files 或 env-unavailable,證據包應把那個來源記成「沒檢查」並附狀態,不寫成零筆乾淨 [scope:3] [test:t_evidence_pack_lint_not_checked]
- [S8] 當 `lumos evidence-pack` 跑 `.lumos/lint.json` 宣告的命令期間收到 SIGTERM,那條命令的子程序群組應被收掉、`.lumos/lintbase-*` 暫存目錄應被刪掉 [scope:3] [test:t_evidence_pack_sigterm_reaps]
- [S9] 當收風險分級與棧別表態,證據包產生過程應只跑 `pitfalls` 的正規式層(帶 `--no-lint`),不再執行專案宣告的 lint 命令 [scope:3] [test:t_evidence_pack_pitfalls_no_lint]
- [S10] 當派工詞有 `LUMOS-EVIDENCE:` 行,派工掛鉤應把它轉成 `--evidence` 旗標傳給 `lumos dispatch-lens`;路徑含空白也要完整傳遞 [scope:4] [test:t_lens_hook_passes_evidence_flag]
- [S11] 當 lumos 不認 `--evidence`(舊版),派工掛鉤應拿掉這個旗標與它的值重叫,圖譜段照附 [scope:4] [test:t_lens_hook_evidence_flag_fallback]
- [S12] 當帶 `--evidence` 而檔與 sha256 都對得上,`lumos dispatch-lens` 的輸出裡證據包段應排在圖譜段之前,JSON 輸出有 `evidence_text` 欄位 [scope:4] [test:t_lens_evidence_pack_first]
- [S13] 當 lumos 自己圖譜段逾時或 rc 不是 0 而仍印出 JSON,派工掛鉤應照樣把 `evidence_text` 附進派工詞 [scope:4] [test:t_lens_hook_evidence_on_graph_fail]
- [S14] 當 `--evidence` 指的檔不在、是符號連結、超過大小上限或 sha256 對不上,應附一行「證據包沒附上」與原因代碼、不跑任何掃描、派工照常 [scope:4] [test:t_lens_evidence_pack_missing_note]
- [S15] 當證據包段超過它的上限,應保留來源狀態列與密鑰逐條必答小節,只刪後面的其他證據並註明另有幾筆;圖譜段與它尾端的必答題跟沒有證據包時逐字相同 [scope:5] [test:t_lens_evidence_pack_truncate_order]
- [S16] 當證據包裡的規則代號、檔名或 driver 名帶偽造的注入框線與控制字元,派工詞裡應看不到原樣的框線與控制字元 [scope:5] [test:t_lens_evidence_pack_sanitized]
- [S17] 當專案開了 `secret-scan`,`secret-scan --json` 應只印規則、檔、行、提交前 8 碼與指紋,不寫治理帳,有命中也回 0;證據包整份文字不出現密鑰 [scope:6] [test:t_secret_scan_json_no_ledger]
- [S18] 當宣告了密鑰掃描而 gitleaks 沒裝,證據包與派工詞應印「資安沒掃到:沒裝」,不印乾淨 [scope:6] [test:t_evidence_pack_security_not_scanned]
- [S19] 當 `evidence_pack.gate` 是 off,`lumos dispatch-lens --evidence …` 應不附證據包段、不印任何證據包字樣,圖譜段照舊 [scope:7] [test:t_lens_evidence_pack_gate_off]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 同一範圍、輸入不變連跑兩次;另造兩筆同檔同行同規則、欄不同;再造兩筆六欄全同 | 兩份檔 sha256 相同;欄不同那兩筆編號不同;六欄全同那兩筆只剩一筆 | 範圍 1:同一組輸入重跑逐位元相同 |
| S2 | 一筆有位置的新增告警 | 檔頭有 base、head 40 碼;那筆的鍵只有 source、rule、file、line、id 五個(工具有給時多 column、commit),沒有 snippet、message | 範圍 1:不附程式片段;記帳判 `file:` 要知道範圍 |
| S3 | base 等於 head;base 是別的分支的提交;範圍只改 README | 回 2;回 4;寫檔、清單空、狀態照列 | 範圍 1:範圍檢查照 dispatch-lens |
| S4 | `--out /tmp/x.json`;同內容重跑;改了宣告後重跑同一個檔;兩個程序同時寫不同內容 | 拒絕;成功;拒絕並印 `rm` 字面指令;一成一敗 | 範圍 2:寫檔規則 |
| S5 | 造 20000 筆告警 | 檔 ≤ 1 MB,狀態列寫另有幾筆 | 範圍 2:大小上限 |
| S6 | 測試倉提交一支會被宣告命令報告警的檔,工作樹乾淨 | 證據包有那一筆 | 範圍 3:用範圍版判定,不用工作樹模式 |
| S7 | `lint_new` 設 off;另一次沒有 lint.json;另一次宣告的工具沒裝(env-unavailable) | 三次來源狀態都是「沒檢查」附狀態 | 範圍 3:不把沒跑當乾淨 |
| S8 | lint.json 宣告一條會睡 60 秒的命令,跑起來後送 SIGTERM | 那條命令的程序不在;lintbase 目錄不在 | 範圍 3:借用子程序登記表 |
| S9 | 專案宣告一條會留下標記檔的 lint 命令 | 產生證據包後,那條命令只因①被跑一次 | 範圍 3:pitfalls 帶 --no-lint |
| S10 | 派工詞 `LUMOS-EVIDENCE: /tmp/a b/r1-evidence.json#<sha>` | 傳給 lumos 的 argv 有 `--evidence` 與完整路徑 | 範圍 4:掛鉤認標記轉旗標 |
| S11 | 假的舊版 lumos 遇到 `--evidence` 回 2 空輸出 | 掛鉤重叫的 argv 沒有 `--evidence` 也沒有它的值,派工詞有圖譜段 | 範圍 4:舊版退路 |
| S12 | 帶對得上的 `--evidence` | 證據包段在圖譜段前;JSON 有 evidence_text | 範圍 4:前置段 |
| S13 | lumos 圖譜段逾時(rc 5、有 JSON) | 派工詞仍有證據包段 | 範圍 4:失敗分支照附 |
| S14 | 檔被刪;換成符號連結;2 MB 的檔;sha 改一碼 | 都附「證據包沒附上」與各自的原因代碼;沒跑掃描 | 範圍 4:讀檔防護 |
| S15 | 證據包 5000 筆,其中 80 筆密鑰命中 | 狀態列與 50 筆密鑰小節在;其他證據被刪並註明;圖譜段與無證據包時相同 | 範圍 5:段內順序與上限 |
| S16 | 規則代號與檔名含偽造框線與控制字元 | 框線被拆掉、控制字元轉可見寫法 | 範圍 5:沿用鏡頭消毒 |
| S17 | 測試倉提交一段多行假私鑰,開 secret-scan | `--json` 只有五個欄位、治理帳行數不變、回 0;證據包找不到假私鑰任何一行 | 總綱 d2;範圍 6 |
| S18 | 宣告密鑰掃描、gitleaks 沒裝 | 證據包與派工詞都有「資安沒掃到:沒裝」 | 範圍 6:沒裝不寫乾淨 |
| S19 | `evidence_pack.gate: off`,帶 `--evidence` | 輸出跟不帶 `--evidence` 逐字相同 | 範圍 7:開關 |

## 實務隱患

- 對外送出:證據包會進派工詞(送進模型上下文)與卷證(提交進 git)。處理:不附任何程式片段(S2);密鑰只收 `secret-scan --json` 的五個欄位(S17);新增告警只收規則代號與位置。
- 守衛面:派工掛鉤是每次派子代理都會跑的路徑,改壞會讓圖譜段也附不上。處理:新旗標進舊版退路清單(S11);證據包任何錯誤只附一行說明、派工照常(S14);圖譜段失敗時證據包照附、證據包失敗時圖譜段照附(S13)。
- 資源:外部掃描可能卡住或被結束。處理:範圍版判定借用子程序登記表、兩段式 SIGTERM(S8);新增告警閘自己的預算(預設 300 秒)照用,編排者放背景跑。
- 併發:兩個會談同一輪同一個 `--out`。處理:硬連結建檔,目標已存在就失敗(S4)。
- 已排除:不可逆:只寫卷證檔,不寫任何帳;寫錯刪掉重跑。
- 已排除:金流:不碰付款或點數。
- 自我治理:這份只改審查員看到的材料,不改任何閘的判法。

## 回退

- `evidence_pack.gate` 設 off:掛鉤照樣傳旗標,lumos 端不附證據包段,輸出跟沒帶旗標逐字相同(S19);要整個拿掉就還原掛鉤那支檔。
- `lumos evidence-pack` 只寫卷證檔,不寫帳;不跑它,其他流程照舊。
- `secret-scan --json` 是新增模式,原本的輸出與推送前判法不動。

## 不做

- 不設快取與鎖檔;不在派工掛鉤裡跑掃描。
- 不附程式片段。
- Codex 編排的派工第一版不附證據包。
- 掛鉤外層逾時(拿不到 lumos 任何輸出)時不另讀證據包檔補附;跟角色段、目標架構段現況一樣丟掉。
- 圖譜鏡頭的外部事實行第一版不收(`impact --json` 沒有這一項)。
- 選擇點存活、Room 守衛、測試防竄改、受影響測試第一版不收(沒有帶位置的結構化輸出)。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 證據先行、AI 最後判讀 | 使用者方向 | [[Projects/證據先行代碼審_計劃]] 〈為什麼〉 |
| 產物寫成卷證檔、標記行指路、掛鉤轉旗標 | spec-freeze 的 --out 與 LUMOS-SPEC 標記 | [[Projects/派工鏡頭可指定目標repo_計劃]] |
| 範圍版判定借用子程序登記表 | `_lint_spawn` 在登記表有值時登記子程序群組;choice-kill 分片以 `handler=False` 借登記表 | [[Projects/選擇點變異加速_計劃]] |
| 中斷兩段式 | srvx、webpack-cli 等兩段式訊號處理 | `governance/review-reports/code-情境題引規格出處/cap-retro.json` |
| 舊版 lumos 退路 | 掛鉤遇 rc2 空輸出時拿掉選配旗標重叫(帶值旗標要連值拿掉) | [[Systems/codex-harness]] |
| 分析器結果放進審查 | Google Tricorder | https://cacm.acm.org/magazines/2018/4/226371-lessons-from-building-static-analysis-tools-at-google/pdf |
| 密鑰只收遮罩後欄位 | gitleaks `--redact` | https://github.com/gitleaks/gitleaks |
| 讀證據包防符號連結與超長 | spec-freeze 工作樹讀檔的逐段 lstat 與 O_NOFOLLOW | [[Projects/派工鏡頭可指定目標repo_計劃]] |
| 硬連結建檔不覆蓋 | POSIX link(2) 目標已存在回 EEXIST | https://pubs.opengroup.org/onlinepubs/9799919799/functions/link.html |

REVISIT:[when-symbol:scripts/lumos::cmd_secret_scan][by:2027-03-31] secret-scan 進了主線,開始實作範圍 6,S17 與 S18 綁上測試
REVISIT:2027-06-30 Codex 編排的派工要不要附證據包:看到時 Codex 編排的代碼審迴圈數再判
REVISIT:2027-06-30 選擇點存活、Room 守衛、測試防竄改、受影響測試有了帶位置的結構化輸出就收進證據包;到期還沒有就判要不要從總綱拿掉
