severity: minor

## F1 兩張棧別檢核圖的 aria-label 漏改,仍寫「改檔前」/「before you edit」
severity: minor
blocking: 否
引句:「改檔前只推這次踩到的題;推送前每題要有交代」
file: `assets/stack-gate-zh.svg:1`
依據: file: `assets/stack-gate-en.svg:1`

- 兩張圖的 `<desc>` 和 ① 標題都改成「改檔時」/「When you edit」,但根元素的 `aria-label` 沒動。英文版還是「before you edit, only the questions this change touches are surfaced」。
- 根元素是 `role="img"` 又帶 `aria-label`,所以螢幕閱讀器唸的是這一句舊說法,不是改過的 desc。
- 結果是同一支檔內前後矛盾。結案的 Issue 卻寫「給人看的說明與圖」都改了。

## F2 給人看的說明漏了「Codex 沒驗」,寫成兩家都是改完才看到
severity: minor
blocking: 否
引句:「(the AI sees them once that edit is done, and uses them to check it)」
file: `README.en.md:72`
依據: file: `docs/lumos-toolchain-knowledge/Systems/codex-harness.md:54`

- 本次筆記寫明 Codex 何時看到沒有驗過,官方文件也沒寫。
- 但 `README.en.md:72`、`README.md:76`、`ONBOARDING.md:69`、`docs/methodology/圖譜即合約.md:131` 都不加限定地說「AI 改完那一次才看到」。
- 讀者若用 Codex,會把沒驗過的事當成事實。
- 結案的 Issue 寫「都改成……並寫明 Codex 沒驗」,跟這幾處不符。

## F3 調研篇已標 done,撤除條件卻還寫「到時把本篇標成完成」
severity: minor
blocking: 否
引句:「〈重開條件〉到 2027-06-30 一項都沒成立,就把本篇標成完成、不再回頭量。」
file: `docs/lumos-toolchain-knowledge/Projects/動手前附上相關筆記_調研.md:38`
依據: file: `docs/lumos-toolchain-knowledge/Projects/動手前附上相關筆記_調研.md:3`

同一份 diff 把 `status` 改成 `done`,又把 RETIRE-IF 的前半(「主人裁不蓋」)刪掉,留下「到期才標完成」。2027-06-30 回頭看的人會遇到一個早就完成、卻被要求再標完成的條件。應改成「就不再回頭量」。

## F4 重開條件舉 48%,連過去的那份計劃同一件事是 222/315(約 70%),沒說口徑不同
severity: minor
blocking: 否
引句:「Lumos 是 48% 而真的違反的只有幾 %,光看沒看過不夠」
file: `docs/lumos-toolchain-knowledge/Projects/動手前附上相關筆記_調研.md:94`
依據: file: `docs/lumos-toolchain-knowledge/Projects/改檔前先擋一次附規則_計劃.md:105`

- 調研篇的數字是「近 7 天主代理第一次改有規則的檔 84 次,40 次(48%)沒看過,連壓縮掉的算是 61 次(73%)」。
- 計劃寫的是「近 7 天……第一次改有規則的檔 315 檔次裡,222 檔次沒看過」。
- 兩邊的描述幾乎一樣,分母差近四倍。推測是單位或口徑不同,我沒有原始資料可證。
- 重開者拿「超過兩成」做初篩時,不知道該照哪一種算。建議在那句補上口徑(不把壓縮掉的算沒看過)。

## 其他查過、沒有發現問題的部分

**量測腳本(recount.py)**
- 新舊事故標題、新舊收尾句都認得。
- `python3.14 scripts/test_lumos.py -k t_lens_recount_parses_all_sections` 跑出 8 passed, 0 failed。
- 測試⑥有前置斷言。讀碼推論:拿掉舊字樣任一個都會讓該筆變成不完整而翻紅。我沒有實際做變異。

**同步與產生器**
- `AGENTS.md`、`CLAUDE.md`、範本的那一行指紋相同。
- evals 兩張圖跟產生器輸出一致。
- `generate.py --check` 目前是紅的,原因是 `risk-review-zh/en.svg` 跟產生器不符。這兩張圖和那段場景不在本次 diff,判為既有問題。
- `assets/*.svg` 全部能用 XML 解析。改過的圖內文字比原本短或差不多長,沒有新的超框;我沒有實際渲染目視。

**不做的那份計劃**
- 這些算式對得上:11/187、4/187、33.35 美元除以 11 和 4、5,488 秒除以 11 和 4、10% 門檻的打平值。
- 「不做」有寫成主人裁的,門檻有標「AI 提的,待複核」,沒看到把代裁寫成主人裁。

**公開內容**
- 對 `governance/review-reports/改檔前先擋一次附規則`、spec-decisions 的 before.json 和該計劃掃 email 與 `sk-` 金鑰,沒有命中。
- 審查報告裡有本機絕對路徑(含使用者名稱與調研資料夾位置)。這些屬另一包,我只順帶看到。

## 固定席分組判定
- **改檔前推播、指令改檔偵測相關**:不影響行為。掛鉤只改了印出的字,框內外的位置沒變;改字帶來的下游是 recount.py,已處理。
- **codex-harness**:進場提醒改字。Codex 沒驗有寫明(公開說明除外,見 F2)。
- **lumos-cli-read(search 排除 superseded 的合約)**:不影響,沒動搜尋。新計劃標 superseded 後會被預設搜尋排除,但改檔前推播、調研等多篇都有連到它。
- **測試假綠形態**:不影響,新增斷言有配前置斷言。
- **design-loop、bound-tests-gate**:不影響,沒動閘的邏輯。
- **README 圖產生器**:evals 兩張有重產;`--check` 的既有紅燈見上。
- **其餘只列名的節點**:未逐篇開檔。

## manifest 分組判定
本包命中的是 `generate.py` 和 `recount.py` 的 ruff 提示(迴圈變數沒用、缺括號、一行多句、複雜度、全形引號),都是既有寫法,判誤報。

## 角色卡
- **be-api-compat**:舊對話紀錄的舊字樣仍認得,通過。
- **be-authz**:沒有端點,不適用。

## 讀了什麼、沒查什麼
- **讀了**:1of2 patch 全部 1801 行、`recount.py` 的解析段、對應測試、相關筆記的片段,也用 grep 掃了 repo 裡「改檔前/動手前/before edit」類說法。
- **沒查**:2of2 那一包(技能、掛鉤、測試的 diff)、`lumos doctor` 和新筆記的 `lint`、圖的實際渲染、全套測試。
- **暫存**:沒有建立任何暫存目錄,所以沒有東西要刪。
