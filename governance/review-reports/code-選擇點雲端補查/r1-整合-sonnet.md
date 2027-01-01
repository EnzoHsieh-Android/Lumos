severity: minor

### F1 主線舊值不見時,結尾印的下一步是一條跑不動的指令
severity: minor
blocking: 否
file: `scripts/lumos:121788`
引句:「取不到就擋,講清楚這次沒有可比的上一版,並印在本機怎麼查那一段」
依據: `repro: lumos choice-ci --diff 1111111111111111111111111111111111111111..HEAD --push-remote origin --pushed-ref refs/heads/main --repo <宣告 csharp-xunit 的臨時專案>`
```
[choice-ci] ✗ — …主線原本的版本 111111111111… 已經不在(主線被強制推送過)…這一次不會變綠…在本機用 lumos choice-points --diff <自己挑的起點>..HEAD 查
        → 照這句修好;範圍要看得到主線與完整歷史(取出程式那一步設 fetch-depth: 0)
    在本機看同一段:lumos choice-points --diff 1111111111111111111111111111111111111111..HEAD(處置:lumos choice-kill --diff 1111…..HEAD);帳與放行檔要提交再推。
rc=1
$ lumos choice-points --diff 1111111111111111111111111111111111111111..HEAD
choice-points:--diff 1111111111111111111111111111111111111111..HEAD 的兩端要解得到提交
```
- **輸入**:主線被強制推送,舊值取不回。
- **走到哪**:`_choice_push_range` 回 None 後,`cmd_choice_ci` 用 `or args.cci_diff` 退回原始範圍。
- **壞在哪**:第一行說自己挑起點、這次不會變綠。後面兩行卻叫人設 `fetch-depth: 0`(歷史本來就完整),再跑一條帶著不存在提交的指令,最後說提交再推(推了也不會再看那一段)。技能 06 的雲端紅燈那一列又叫人「照它印的 `lumos choice-points --diff …`」做。

### F2 技能說明說略過的行在合併前會再擋,直接推主線時不成立
severity: minor
blocking: 否
file: `skills/csharp-idioms/choice-points.md:72`
引句:「專案的雲端流程接了 `lumos choice-ci` 的話,合併前會再擋一次,要補好才會綠,沒接就要自己記得補」
依據: `rule:Projects/選擇點雲端補查_計劃#S12`
- **同樣寫法**:`skills/swift-idioms/choice-points.md:70`、`skills/lumos-code-loop/choice-points.md:31`(「在合併前照樣紅」)。
- **輸入**:直接推主線的專案。新專案範本的觸發條件只有 `on: push`。
- **壞在哪**:這時提交已經在主線上才跑雲端,只紅一次,下一次推送不再看。計劃與 `_choice_cloud_says` 都有分開講,這三處沒分。照文件做的人會以為沒補就進不了主線。

### F3 README.en 說新專案都會拿到補查步驟,Swift 拿不到
severity: minor
blocking: 否
file: `README.en.md:407`
引句:「(new projects get it, `lumos doctor` prints it for existing ones)」
依據: file: `scripts/new_project.py:15`
- **輸入**:新的 Swift 專案。同一節寫著支援 Kotlin、C#、Swift。
- **走到哪**:`STACKS` 只有 `csharp`、`kotlin`,`lumos init --stack swift` 會被擋。不帶 `--stack` 的 init 不寫流程檔。
- **壞在哪**:沒有流程檔時 `_choice_ci_doctor_lines` 回空清單,健檢也不會印。這個人照 README 以為雲端有查,實際沒有。只有帶 `--stack csharp|kotlin` 的新專案拿得到。

### F4 規格閘筆記說雲端跟本機只有三處不同,計劃寫的是五件
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:237`
引句:「跟推送前走同一支判定(_ChoicePushRun),只有三處不同」
依據: file: `docs/lumos-toolchain-knowledge/Projects/選擇點雲端補查_計劃.md:71`
- **內部不一致**:計劃寫「場合是 ci 時只有五件事不同:範圍、時限、不認略過也不寫帳、下一步的說法、每行開頭的字樣」。
- **漏掉的**:筆記漏了下一步的說法(`_CHOICE_CI_NEXT`)與 `[choice-ci]` 字樣。接手的人照「只有三處」改擋下訊息時,會不知道雲端另有一張表要一起改。

### F5 計劃列的要改文件,有兩份沒改
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/選擇點雲端補查_計劃.md:145`
引句:「跟著改的說明:兩份 README、安裝維運與代碼審兩支子檔」
依據: `repro: git diff 4e8b5e58c5aebf5cf23723b42ffc791f1d61355f..HEAD --stat -- README.md docs/指令參考.md`
```
(沒有任何輸出)
```
- **壞在哪**:同一段還列了「指令參考」。`README.md` 與 `docs/指令參考.md` 都沒動。
- **影響**:我 grep 這兩份,沒找到變成假話的舊句子,所以只是計劃與實際不符。中文 README 的選擇點章仍只講推送前,讀者不會知道雲端會再查。

### 固定席節點逐條
判斷依據是 diff 改到哪些函式與上面對照的段落,沒有跑測試。

- **Issues/code-loop守衛main-direct盲區**:不影響。`ci.yml` 只在代碼審後盾之後多一步,原步驟沒改。
- **Systems/專案檢查總表**:不破壞。「選擇點補查」只在宣告了平台時列入,跟筆記新增的那行一致。
- **Systems/pitfalls-code-loop(RISK)**:沒看到影響。`code-loop check` 那一步與分級沒動。
- **Systems/lumos-cli-lifecycle(INVARIANT re-inject)**:不影響。`vendored.json` 多一格 `source`,不碰 CLAUDE.md 的 sentinel 內外。新專案的設定先寫、後裝工具檔,所以記不下版本時的警告印得出來。
- **Systems/bound-tests-gate(INVARIANT)**:不影響。`code-loop check` 的綁定測試執行沒改。
- **Systems/測試執行器**:只多一支新測試檔、改兩支舊檔。分片行為我沒驗。
- **Systems/guard-kill(兩條 INVARIANT)**:不影響。`scripts/lumos` 的改動段落沒有碰 `guard kill` 的 rc 與 JSON 輸出。
- **Systems/lumos-cli-read(INVARIANT search)**:不影響。`search` 沒改。
- **超出上限只列名的那些節點**(測試假綠形態、design-loop、canary-audit、slim 三篇與各計劃等):依改動段落判斷沒有碰到它們的行為,沒有逐篇打開。
- **新增殘留**:沒有新增。文件包裡沒有新的殘留索引或問答列。

### 對照過、沒發現問題的
- **指令數**:`lumos --help` 實數是 120,跟 `ARCHITECTURE.md`、`reference.md` 一致。
- **範本步驟數**:安裝維運說 `tail.yml` 是六道檢查,數起來相符。
- **本 repo 自己的那一步**:實跑印「不適用」,跟 `ci.yml` 註解一致。
- **臨時目錄**:我那一層已刪。

最高等級:minor
