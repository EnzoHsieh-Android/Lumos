---
type: project
status: doing
created: 2026-12-22
updated: 2026-12-22
tags:
  - type/project
  - status/doing
  - scope/loop-engineering
lands_in:
  - Systems/審查發現收成規則
  - Systems/design-loop
  - Systems/pitfalls-code-loop
---
# 審查發現收成檢查規則_計劃

## 白話

lumos 的設計審、代碼審常跑三到五輪、每輪好幾席 AI 審查,很貴。翻帳發現同一類問題在不同功能的審查裡一再被挑出來(沒用既有共用函式另寫一套、JSON 讀進來沒驗形狀就取值、路徑前綴比對沒帶分隔符……)。這份做三件事:

1. **量**:從審查卷證算出發現分幾類、哪些類跨迴圈反覆出現、每個功能時間花在哪(數字在〈量測〉)。
2. **收**:新指令 `lumos finding-rules`,每次跑都從審查帳挑出「反覆出現、可機械檢查」的類別當規則候選,附出處與建議放哪一層;人(或 Jacob)接受或拒絕,拒絕的記理由、下次不再提。
3. **做第一批**:三條 Python 規則(lumos 自己的程式),只報不擋;Kotlin 與 C# 的同類檢查寫進既有 idioms 技能的機檢對照,不另開系統。

比喻:審查員是人工品管,每次都在挑同樣的瑕疵;這份是把「最常挑的瑕疵」做成產線上的量規,讓審查員把力氣留給量規量不到的東西。

## 需求原話

- 主人 2026-12-22(經編排者轉達):「我也想把那些可以轉化成檢查規則的收集成循環利用的規則」。
- 主人 2026-12-22(經編排者轉達):「把這個作為lumos的長期方向，能機械處理的Bug就不要留到AI審查階段」;編排者轉達的落地要求:寫成圖譜決策(引原話、日期、排序:架構／型別 > lint／測試 > 技能規則 > 審查),代碼審與設計審的流程說明指到它,審查發現屬可機械檢查類別時處置要標出來、進收集流程的候選;只提醒不擋的原則不變。
- 派工詞(編排者,2026-12-22):第一批規則「先只報不擋(主人對新規則的慣例)」;「每條規則附『改壞會紅、改好會綠』的測試,並用帳上當初的真實發現當反例驗證它抓得到」;「要同時考慮 lumos 自己(Python)與它管的專案語言(Kotlin、C#),能放進既有 idioms 技能的機檢對照就放進去,不另開平行系統」;「候選要人或 Jacob 確認才變成規則;被拒的記理由,下次不再提」。
- 背景(派工詞附):Lauren Tan 的做法是每次糾正 agent 先想能不能根除,順序 1 架構或資料結構讓錯寫不出來 2 lint 或測試讓 CI 抓 3 技能或規則文字 4 人審;並讓 agent 持續翻提交找壞味道再加成 lint(https://x.com/poteto/status/2089067865098113024 、https://x.com/poteto/status/2093108757299638301 )。

## 為什麼

- 〈量測〉:前 20 類裡有 9 類可寫成機械檢查,這 9 類在 11,484 條席位發現裡合計 1,293 條次(一條可落進多類,所以是條次)、其中 508 條次是 major 以上。每一條都是一席審查員花 token 找出來、編排者再花一輪折掉的。
- 現在的「自寫規則」出口(`.lumos/rules/` 加 `lumos rule-check`、`lumos rule-gap`,[[Systems/pitfalls-lint-adapter]])只收「逃逸帳裡有人標了該哪條規則抓」的漏網問題;審查期間就被抓到的反覆問題沒有路走到規則。
- 帳上已有結構化資料:席報告每條發現有固定段落、審查帳記了折掉／放行／駁回,所以收集可以每次自動重跑,不靠人記得。

PRIOR-ART:Lauren Tan 的四層根除順序(見〈需求原話〉)當分層依據;「沒用既有共用函式」借 ruff 的禁用 API 規則(TID251)、detekt 的 ForbiddenMethodCall、.NET 的 BannedApiAnalyzers(RS0030)的形狀(專案宣告「這個 API 別用、改用那個」) [出處:〈依據來源〉] [因:三者都只能整檔或逐行豁免,做不到「共用函式自己的函式本體裡可以用」,lumos 是單一大檔、共用函式就在同一支檔裡,所以自己做這一點;其餘照抄它們的宣告形狀]
PRIOR-ART:路徑前綴規則借 CodeQL「部分路徑穿越」(java/partial-path-traversal)的判法:字串 startswith 比路徑、比較對象沒補分隔符就報 [出處:〈依據來源〉] [因:官方文件明寫 getCanonicalPath 回的字串不帶結尾斜線、兄弟目錄會過檢查;Python 沒有現成工具報這條]
PRIOR-ART:發現分類用標題關鍵字表,不用模型判讀 [因:收集流程要能每次重跑、結果可重現;模型判讀每次不同也要錢] [代價:69% 的發現歸不進任何類,只看得到有關鍵字的那部分;另開明確標記通道(處置時寫 `機檢:<類別>`)補精度]
- 舊否決比對(2026-12-22 讀 `lumos rejections` 全部):[[Systems/規格閘]] 否決過「放行三次自動長成規則」;本計劃的候選不會自動變規則,一定要 `decide --accept` 由人(或 AI 代簽標待複核)接受,概念不衝突。

RETIRE-IF:連續 8 週候選清單沒有任何一筆被接受(收集出來的東西沒人要),或三條規則各自連續 8 週在代碼審前置步驟零命中又零被接受,就把對應的子指令或規則撤掉。

## 量測(2026-12-22,只讀)

資料:`governance/review-reports/` 底下的席報告(檔名合 `rN-<席>-<模型>.md`,例 `r2-正確性-sonnet.md`;不含 `rN-intake.md`、`rN-snapshot.md` 這類非席報告,也不含舊式一段或三段命名的檔;每條發現一個 `##`、`###` 或 `####` 開頭、後接 `<編號> <標題>` 的段),432 是「至少抽得出一條發現的迴圈」數、審查帳 `docs/.canary-log.jsonl`、GitHub Actions 的 CI 執行紀錄(唯讀查詢)。分類用〈範圍〉第 2 項那張類別表,只看標題;同一條可落進多類。

(a) 發現分類
- 席位發現共 11,484 條(設計審 162 個迴圈 6,641 條、代碼審 270 個迴圈 4,843 條)。嚴重度:blocker 222、major 3,926、minor 7,039、其他 297。
- 用類別表分:可機械檢查 1,478 條(重大 564、輕微 895)、要判斷 2,108 條(重大 825、輕微 1,260)、歸不進任何類 7,898 條(69%)。
- 處置(帳上能接回席位與編號的 1,863 條,只占 16%,帳本是後來才記每條發現屬哪一席):折掉 1,546、附理由放行 315、駁回 2。帳本層全部處置 28,434 條(含沒接回席位的):折 26,806(94%)、放行 1,628(5.7%)、駁回 81(0.3%)。
- 依「在修什麼」分(帳上 `finding_kinds`):被審文件缺陷 13,429、程式缺陷 8,068、流程自己要求的文件 266。
- 對照「真 bug／挑剔／可機械／要判斷」四分:真 bug 以 major 以上且被折掉近似(帳上接得回的 454 條 major 以上幾乎全折、只放行 1 條);挑剔以 minor 放行近似(314 條);可機械與要判斷見上一點。四分彼此有重疊(一條可機械檢查的發現也可以是真 bug),所以分兩個軸報,不硬塞成四格。

(b) 跨迴圈反覆出現的前 20 類(依出現的不同迴圈數)

| 類別 | 迴圈數 | 條數 | 其中重大 | 判 |
|---|---|---|---|---|
| spec-undefined 規格沒定義 | 144 | 592 | 195 | 要判斷 |
| silent-failure 靜默失效 | 143 | 311 | 142 | 要判斷 |
| stale-text 說明沒跟著改 | 132 | 218 | 39 | 要判斷 |
| ledger-binding 帳本與留痕 | 128 | 378 | 165 | 要判斷 |
| test-gap 測試缺口 | 120 | 334 | 137 | 可機械(既有變異測試) |
| dup-impl 另寫一套沒用既有 | 119 | 188 | 83 | 可機械 |
| compat-legacy 相容舊資料 | 101 | 274 | 119 | 要判斷 |
| regex-anchor 正規式錨點 | 91 | 175 | 77 | 要判斷 |
| crash-uncaught 壞輸入崩潰 | 81 | 165 | 75 | 可機械 |
| lock-race 鎖與併發 | 78 | 205 | 106 | 要判斷 |
| shell-quote 引號跳脫 | 76 | 163 | 66 | 可機械 |
| count-mismatch 計數口徑 | 73 | 122 | 54 | 要判斷 |
| perf 效能 | 72 | 155 | 56 | 要判斷 |
| name-collision 撞名 | 61 | 106 | 43 | 可機械 |
| unicode-norm Unicode 正規化 | 60 | 115 | 35 | 可機械 |
| git-range git 範圍 | 49 | 126 | 62 | 要判斷 |
| msg-misleading 訊息誤導 | 49 | 65 | 16 | 要判斷 |
| exit-code 結束碼 | 46 | 72 | 25 | 可機械 |
| path-boundary 路徑邊界 | 45 | 93 | 37 | 可機械 |
| control-char 控制字元 | 39 | 57 | 7 | 可機械 |

- 編排者修補時自己分的根因組(代碼審 520 份修正紀錄的 `category`)印證同樣的分布:boundary 560 組／152 迴圈、perf-memory 159／66、escaping 148／57、test-gap 132／58、path 130／59、output-path 89／51、concurrency 63／30、name-collision 60／33;另有 other 978 組。
- 類別表準度:每類抽 10 條標題人工看,逾時、路徑邊界、型別形狀、壞輸入崩潰、另寫一套、引號、控制字元、原子寫入八類大約 8 到 9 成對得上;準度只抽樣過、沒有逐條驗。

(c) 每個功能的時間
- 審查帳每筆是收貨時才記,第一筆到最後一筆的時間差量不到真實耗時(中位數只有 0.3 小時),不採用。
- 改用每席自報的耗時(帳上 `wallclock_min`,只有部分席位有記):同一輪各席平行跑,取每輪最慢那席再加總。代碼審 239 個迴圈有數字,中位數 16 分鐘、四分之三位數 30 分鐘;設計審 63 個迴圈有數字,中位數 16 分鐘;能對上同名代碼審的設計審 19 個,中位數 11 分鐘。代碼審每個迴圈的 token 中位數約 57 萬(232 個迴圈有數字)。
- CI:代碼審通過紀錄帶分支名,對上 GitHub Actions 的 79 個分支,每個分支 CI 合計中位數 40 分鐘、四分之三位數 67 分鐘;所有功能分支的單次 CI 中位數 30 分鐘(467 次)。
- 三項都對得上的功能只有 3 個,算不出可信的「每個功能三段比例」。編排者自己收貨、修補、記帳的時間帳上沒有,算不出來。
- 輪數:設計審每迴圈中位數 2 輪、代碼審 3 輪。

## 用詞

- **主人**:這個 repo 的擁有者,定方向的人;**Jacob**:主人指定可代為確認、負責合併的人;**編排者**:主導這次工作、派審查席的 AI 會談。
- **迴圈**:一次設計審或代碼審(一個編號,底下分輪);**席**:一輪裡的一位 AI 審查員(席名 `<鏡頭>-<模型>`);**卷證**:`governance/review-reports/<迴圈>/` 底下的席報告與收貨紀錄;**代簽**:主人無人值守時由 AI 代為確認,照實標「AI 代簽(待複核)」。
- **`lands_in`**:計劃筆記開頭欄位,列做完後現況要寫進哪幾篇 Systems 筆記。
- **類別**:〈範圍〉第 2 項類別表裡的一列,有 id(例 `path-boundary`)、中文名、標題關鍵字正規式、可不可以機械檢查、建議層、各語言既有覆蓋。
- **可機械檢查**:能寫成不靠判讀的 lint、測試或結構限制(同樣的程式碼每次判一樣)。
- **建議層**:照主人定的排序,`架構`(資料結構或型別讓錯寫不出來)、`lint`、`測試`、`筆記`(技能或規則文字),最後才是審查。
- **候選**:可機械檢查、出現在至少 3 個不同迴圈、還沒被接受或拒絕的類別。
- **明確標記**:處置紀錄 `rN-intake.md` 裡一行含 `機檢:<類別 id>`,同一行列出發現編號(例 `機檢:path-boundary F2,a1`)。
- **改到的行**:`--diff A..B` 時,`git diff -U0 A..B` 的 `+` 行(新增或改寫後的行)。

## 範圍

1. **長期方向決策**:用 `lumos decision-add 審查發現收成檢查規則_計劃 "<決策一句>" --decided 2026-12-22 --context "<背景>" --why "<為何選這個>"` 在本計劃記一筆決策:能機械處理的 bug 不留到 AI 審查,根除順序 架構／型別 > lint／測試 > 技能規則 > 審查;新規則先只報不擋;`--context` 引主人 2026-12-22 原話與 Lauren Tan 的出處,`--why` 寫〈量測〉的反覆數字。[[Systems/design-loop]] 與 [[Systems/pitfalls-code-loop]] 各加一行 `SEE:[[Projects/審查發現收成檢查規則_計劃]]`;`skills/lumos-design-loop/SKILL.md` 第 6 步〈折入〉與 `skills/lumos-code-loop/SKILL.md` 收貨處置那一步各加一句:發現屬可機械檢查類別時在 `rN-intake.md` 寫明確標記,類別 id 用 `lumos finding-rules stats` 查,並指到本計劃的決策。
2. **類別表與讀帳**(`scripts/lumos`,新函式一組,前綴 `_fr_`):常數 `_FR_CLASSES`(〈量測〉(b) 那 20 類加 subprocess-timeout、atomic-write、crlf-bom、decode-error、type-shape、substring-match、json-text-parity、time-tz、lint-basic,共 29 類;每列 id、中文名、標題正規式、可機械、建議層、各語言既有覆蓋一句)與版本字串 `_FR_TAX_VERSION = "fr-tax-1"`;`_fr_findings(repo)` 讀 `governance/review-reports/*/` 底下檔名合 `r<數字>-<席>-<模型>.md` 的檔(`<模型>` 只含小寫英數與點;排除 `intake`、`snapshot`、`dispatch`、`fold-diff`、`preflight`、`repro` 這類檔),標題行認 `##` 到 `####` 加編號(英文字母 1 到 3 個加數字)加標題,抽每條發現(標題、嚴重度取段內第一行 `severity:`、迴圈、輪、席、編號);用審查帳 `finding_seats`(值是 `{編號: [席名…]}`,編號尾端數字等於報告裡的編號數字)與三個 set 接回處置,接不回的標「沒接上」(帳上 9,481 筆只有 349 筆有 `finding_seats`,大部分接不回);`_fr_tags(repo)` 讀各迴圈 `rN-intake.md` 的明確標記。讀檔一律 `errors="replace"`、單檔上限 2MB、壞的 JSON 行跳過;讀帳走既有逐行讀法 `_canary_ledger_rows`。
3. **`lumos finding-rules stats [--json]`**:印〈量測〉(a)(b) 與 (c) 帳上那一半(席位耗時、token;CI 不查網路、寫明要另查)與整張類別表;明確標記裡不認得的類別 id 列出來。唯讀,rc 0。
4. **`lumos finding-rules candidates [--min-loops N] [--all] [--json]`**:列候選,依迴圈數由多到少;每筆印類別、迴圈數、條數、其中重大、建議層、各語言既有覆蓋、出處最多 5 條(迴圈/輪/席/編號/標題前 60 字,明確標記的排前面);被拒的不列(`--all` 才列,標「已拒:理由」);已接受的另起一段印接到哪條規則。唯讀,rc 0。
5. **`lumos finding-rules decide <類別> (--accept --rule <規則 id> | --reject) --note <理由> --by <誰>`**:追加一筆到 `docs/.finding-rules-log.jsonl`(新增)(走既有 `_jsonl_append_verified`,驗證鍵用這筆新產生的 `token`(`FR-` 加 8 碼隨機十六進位),不用類別——同類別的舊紀錄會讓寫入失敗也驗過),欄位 `ts, token, class, decision, rule, note, by, tax_version`;理由至少 4 字含實字;類別不在表裡 rc 2;同一類別以最後一筆為準(可改判)。`--by` 寫誰確認的,AI 代簽照實寫「AI 代簽(主人無人值守,待複核)」。
6. **`lumos finding-rules check [--diff A..B] [路徑…] [--sarif <輸出檔>] [--json]`**:跑三條 Python 規則(第 7 項),只報不擋——找到幾條都 rc 0,只有用法錯(範圍以 `-` 開頭、檔案讀不了全部失敗)rc 2。判 Python 檔:副檔名 `.py`,或沒有副檔名而第一行是含 `python` 的 shebang(`scripts/lumos` 是這種)。帶 `--diff` 時只報落在改到的行上的命中;不帶 `--diff` 報給定路徑的全部命中。`--sarif` 寫 SARIF 2.1(`ruleId`、檔、行、訊息,`level: note`),給 `lumos rule-check` 用。
7. **三條規則**(AST 判讀,不跑程式):
   - `fr/raw-api-has-helper`(對應 dup-impl、shell-quote):讀 `.lumos/config.json` 的 `finding_rules.helpers`(清單,每項 `{"raw": "shlex.quote", "helper": "_sh_quote", "why": "…"}`);一個呼叫解析成 `raw`(認 `import shlex as _shlex`、`from shlex import quote`、函式內的 import)而且不在名叫 `helper` 的函式本體裡,就報「已有 `helper`,改用它」。設定不是清單或某項缺欄位時那項略過、印一句提醒;沒設定時這條不跑。lumos 自己的 `.lumos/config.json` 設兩項:`shlex.quote`→`_sh_quote`(印給人貼的指令)、`os.replace`→`_write_bytes_atomic`(原子寫入)。
   - `fr/json-shape-unchecked`(對應 crash-uncaught、type-shape):`json.load`/`json.loads`(認別名)的結果 ①直接被取值(`[…]`)、`.get`/`.items`/`.keys`/`.values`、拿去 `for` 走訪或直接 `return`;②指派給一個名字,同一個函式裡那個名字之後被取值、`.get`/`.items`/`.keys`/`.values` 或 `for` 走訪,而同一個函式裡沒有任何 `isinstance(<那個名字>, …)`——就報。用的地方在 `try` 裡、而那個 `try` 有接 `Exception`、`BaseException`、`TypeError`、`AttributeError` 或光禿 `except:` 時不算。
   - `fr/path-prefix-startswith`(對應 path-boundary):`A.startswith(B)` 只有一個引數、`B` 不是字串常數也不是組,而 `A` 或 `B` 像路徑(`str(…)`/`os.fspath(…)` 包著的東西含 `.resolve()`/`.absolute()`/`Path(…)`,或是 `os.path.abspath`/`realpath`/`normpath` 的結果,或名字的最後一段是 `root`、`dir`、`path`、`repo`、`vault`、`home`、`base`、`wt`、`folder`、`src`、`top` 之一)——而 `B` 不是「某值 `+ os.sep`」或「某值 `+ "/"`」——就報,建議改用 `Path.is_relative_to` 或 `os.path.commonpath`,或比較對象補分隔符並另判相等。
8. **註冊成自寫規則**:`.lumos/rules/finding-rules.json`(新增)宣告三條規則,每條同一層要有 `id` 與 `message`(`_rules_ids_from_json` 只認同一層有 `id` 加上 `message` 等鍵之一的物件);`.lumos/rules/samples/`(新增)每條一支樣本,內容取自〈依據來源〉列的真實發現;`.lumos/rules/index.json`(新增)寫成 `{"cmd": "python3.14 scripts/lumos finding-rules check {LINT_FILES} --sarif {LINT_SARIF_OUT}", "rules": {"fr/raw-api-has-helper": "samples/<樣本檔>", …}}`(`rules` 的值是相對 `.lumos/rules/` 的樣本路徑,少了 `rules` 欄 `rule-check` 會判索引格式不對);`lumos rule-check` 要過。樣本檔在 `.lumos/config.json` 的 `node_home.ignore` 加一項(跟既有 ast-grep 樣本同樣處理),不進「每支檔有家」。
9. **接進代碼審**:`skills/lumos-code-loop/SKILL.md` 派審前的機械前置步驟加一行 `lumos finding-rules check --diff <merge-base>..HEAD`,命中貼進前置紀錄給審查席看(只報不擋);`skills/lumos-project-notes/commands/06-代碼審與推送.md` 指令速查補 `finding-rules` 四個子指令。不接新增告警閘、不接推送前掛鉤。
   REVISIT:2027-02-22 看三條規則在代碼審前置步驟的命中與誤報(用 `lumos finding-rules candidates` 與代碼審卷證的前置紀錄算),誤報少於真報就開一份計劃把它們接進新增告警閘(屆時才會擋)。
10. **idioms 機檢對照**:`skills/python-idioms/SKILL.md` 加一條〈專案共用函式與路徑包含〉的機檢對照,寫 `lumos finding-rules check` 三條規則與消費專案怎麼在 `.lumos/config.json` 宣告 `finding_rules.helpers`;`skills/kotlin-idioms/SKILL.md` 與 `skills/csharp-idioms/SKILL.md` 各加一小節〈審查常挑的三類〉:另寫一套→detekt `ForbiddenMethodCall`(要型別資訊)／.NET `BannedApiAnalyzers` 的 RS0030 加 `BannedSymbols.txt`;路徑包含→CodeQL `java/partial-path-traversal`、`java/zipslip`／`cs/zipslip`,寫法改 `Path.startsWith`(Kotlin)、比較對象補分隔符;JSON 形狀→Kotlin 用 kotlinx.serialization 型別化反序列化、C# 用 System.Text.Json 反序列化成型別(架構層:讓沒驗形狀的寫法寫不出來)。不新增 ast-grep 規則。
11. **家**:新開 `Systems/審查發現收成規則`(`lumos new system`,about_code 寫 `scripts/lumos`,負責收集流程、類別表、三條規則、決策帳;不負責自寫規則出口閘本身——那是 [[Systems/pitfalls-lint-adapter]])。`lands_in` 列它、[[Systems/design-loop]]、[[Systems/pitfalls-code-loop]]。 [noclause:開節點與連結是圖譜簿記,提交前的每支檔有家檢查與 lumos lint 會驗]

## 不做

- 不用模型判讀分類(見 PRIOR-ART);不改既有審查帳格式。
- 不把三條規則接進新增告警閘或推送前掛鉤(只報不擋;見第 9 項回頭條件)。
- 不替其餘 5 個可機械檢查的前 20 類寫規則(測試缺口已有變異測試;撞名、Unicode 正規化、結束碼、控制字元四類判法還不夠穩);引號類只做「印給人貼的指令改走共用函式」那一部分(併在 `fr/raw-api-has-helper`),其餘引號問題不做;它們留在候選清單上等人裁。
- 不新增 Kotlin 或 C# 的 ast-grep 規則;不碰消費專案(CompassKiosk、LandmarkMember 唯讀,本計劃不讀)。
- CI 時間不做成指令(要連網);本次一次性查完寫進〈量測〉。

## 實務隱患

- 誤報:`fr/raw-api-has-helper` 對真的要拿去執行的殼命令(不是印給人貼的)也會報 `shlex.quote`;訊息寫明「印給人貼的指令才改用 `_sh_quote`」,只報不擋,讀的人判。
- 誤報:`fr/json-shape-unchecked` 只看同一個函式;前一個函式已經驗過形狀、這裡才讀的情形會報。用名字比對不追資料流,換名字後再取值的會漏。
- 誤報與漏報:`fr/path-prefix-startswith` 靠名字猜「像路徑」,名字不像的路徑比對會漏;`prefix`、`name` 這類字串前綴比對故意不算路徑。
- 效能:`scripts/lumos` 約 11 萬行,AST 解析一次約 1 到 2 秒;`--diff` 只解析改到的 Python 檔,每支只解析一次、三條規則共用同一棵樹。讀卷證:432 個迴圈約 1.1 萬份席報告,每份只讀到 2MB,一次讀完要在 30 秒內(條款 S11 量)。
- 類別表準度:69% 歸不進任何類、抽樣準度 8 到 9 成;候選只當建議,一定要人接受才算規則(`decide`)。
- 明確標記是自由文字:同一行列的發現編號照字面收,寫錯編號只會讓出處多一條或少一條,不影響別的帳。
- 已排除:金流:只讀審查卷證與程式碼,不碰付款。
- 已排除:對外送出:不連網(CI 時間的查詢是這份量測的一次性動作,不進指令)。
- 已排除:不可逆:新增的決策帳只追加,還原提交即可;不改既有帳。
- 守衛面:這份不擋任何東西(只報不擋);改的是審查流程說明,依處置要求多寫一行標記。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 四層根除順序 | Lauren Tan 的做法(主人轉述) | https://x.com/poteto/status/2089067865098113024 、https://x.com/poteto/status/2093108757299638301 |
| 共用函式宣告形狀 | ruff TID251 banned-api:專案宣告禁用 API 與訊息;只能整檔豁免 | https://docs.astral.sh/ruff/rules/banned-api |
| 共用函式(Kotlin) | detekt ForbiddenMethodCall:`methods` 清單,要型別資訊 | https://detekt.dev/docs/1.22.0/rules/style |
| 共用函式(C#) | BannedApiAnalyzers RS0030:`BannedSymbols.txt` 每行一個符號加說明 | https://github.com/dotnet/roslyn-analyzers/blob/main/src/Microsoft.CodeAnalysis.BannedApiAnalyzers/Microsoft.CodeAnalysis.BannedApiAnalyzers.md |
| 路徑前綴規則 | CodeQL 部分路徑穿越:getCanonicalPath 不帶結尾斜線,字串 startsWith 會放過兄弟目錄;Path.startsWith 逐段比 | https://codeql.github.com/codeql-query-help/java/java-partial-path-traversal 、https://codeql.github.com/codeql-query-help/java/java-zipslip 、https://codeql.github.com/codeql-query-help/csharp/cs-zipslip/ |
| 路徑前綴反例 | 實測 2026-12-22:審查卷證 Claude-mod第二批 r2 正確性席 F2「去前綴沒寫邊界,本機實測會把兄弟 worktree 切壞」 | `governance/review-reports/Claude-mod第二批/r2-正確性-sonnet.md` |
| 共用函式反例 | 實測 2026-12-22:兩個不同迴圈各自挑出同一件事(都是 minor):code-update預覽 r1 架構對齊席 F2「shell 引號直接用 shlex,沒走既有 _sh_quote」,引句 `q = _shlex.quote(str(Path(src).resolve()))`;code-舊句兩道轉擋 r3 架構對齊席 A3,引句 `" ".join(shlex.quote(f"{_NOTE_REREAD_VERDICT_DIR}/{n}") for n in sorted(names))` | `governance/review-reports/code-update預覽/r1-架構對齊-sonnet.md` 、`governance/review-reports/code-舊句兩道轉擋/r3-架構對齊3-sonnet.md` |
| JSON 形狀反例 | 實測 2026-12-22:審查卷證 code-lumos事件帳 r1 邊界輸入席 F1(`claude … --json` 回 `null` 時直接崩潰,major),引句 `return _j.loads(r.stdout or "[]")`;同輪正確性席 F1 獨立報了同一個崩潰 | `governance/review-reports/code-lumos事件帳/r1-邊界輸入-sonnet.md` |
| JSON 回傳型別 | typeshed:`json.loads` 回 `Any`,型別檢查器不擋取值 | https://github.com/python/typeshed/blob/main/stdlib/json/__init__.pyi |
| 只報不擋 | 主人對新規則的慣例(派工詞);新增告警閘對檔案命令的 SARIF 不分等級都擋,所以不接進 `.lumos/lint.json` | 實測 2026-12-22:讀 `scripts/lumos` 的 `_lint_sarif_claims`,`skip_levels` 只在整專案命令傳入 |
| 量測數字 | 〈量測〉一節的所有數字 | 實測 2026-12-22:讀 432 個迴圈席報告與 `docs/.canary-log.jsonl`、用 GitHub API 唯讀查 Actions 1,294 筆執行紀錄 |

## 驗收條款

- [S1] 當卷證裡一份席報告有 `## F1 <標題>` 加 `severity: major` 的段落(另一份用 `### F2 <標題>`)、審查帳那一輪有 `finding_seats` 把 `c1` 對到 `[那一席]`,`_fr_findings` 也應抽出 `###` 那條;`_fr_findings` 應回出那條發現、嚴重度 major、處置是帳上記的折掉／放行／駁回 [test:t_finding_rules_read_findings] [scope:2]
- [S2] 當 `rN-intake.md` 有一行 `機檢:path-boundary F2,a1`,`_fr_tags` 應回出那兩個編號屬 path-boundary;類別 id 不在表裡時 `stats` 應列在「不認得的類別」 [test:t_finding_rules_intake_tags] [scope:1,2,3]
- [S3] 當同一類別的發現出現在 3 個不同迴圈、類別可機械檢查,`candidates` 應列它並附出處、建議層、迴圈數;只在 2 個迴圈時、或類別不可機械檢查時應不列;`--min-loops 2` 時 2 個迴圈的也列 [test:t_finding_rules_candidates] [scope:4]
- [S4] 當一個類別被 `decide --reject --note "<理由>"` 記過,`candidates` 應不再列它,`--all` 才列並標已拒與理由;之後再 `decide --accept --rule fr/x` 應改列在已接受段 [test:t_finding_rules_decide] [scope:4,5]
- [S5] 當 `decide` 的類別不在表裡、理由少於 4 個實字、或沒給 `--by`,應 rc 2 且不寫帳 [test:t_finding_rules_decide] [scope:5]
- [S6] 當設定宣告 `shlex.quote`→`_sh_quote`,檔案裡 `import shlex as _shlex` 後在一般函式呼叫 `_shlex.quote(x)`、或 `from shlex import quote` 後呼叫 `quote(x)`,`check` 應報 `fr/raw-api-has-helper`;同一個呼叫寫在 `def _sh_quote` 本體裡應不報;沒有設定時應不報 [test:t_finding_rules_raw_api] [scope:6,7]
- [S7] 當 `x = json.loads(s)` 後同函式 `x.get("k")`、`for p in json.loads(s)`、`return _j.loads(r.stdout or "[]")`(`import json as _j`)、`json.loads(s)["k"]`,`check` 應報 `fr/json-shape-unchecked`;同函式有 `isinstance(x, dict)`、取值寫在接 `Exception` 的 `try` 裡、或結果只拿去比較(`== {...}`)時應不報 [test:t_finding_rules_json_shape] [scope:6,7]
- [S8] 當 `str(p.resolve()).startswith(str(root.resolve()))`、`src.startswith(root)`、`os.path.realpath(a).startswith(base)`,`check` 應報 `fr/path-prefix-startswith`;`d.startswith(root + os.sep)`、`p.startswith(base + "/")`、`k.startswith("LUMOS_")`、`name.startswith(prefix)`、`s.startswith(("a", "b"))` 應不報 [test:t_finding_rules_path_prefix] [scope:6,7]
- [S9] 當 `check --diff A..B` 的範圍裡改了 `scripts/lumos`(沒副檔名、python shebang)的一行加進 `x.startswith(root)`,應只報那一行、不報檔裡原本就有的同類寫法;找到命中時 rc 應是 0;`--diff -x` 應 rc 2 [test:t_finding_rules_check_diff] [scope:6]
- [S10] 當跑 `lumos rule-check`,`.lumos/rules/` 三條規則各自的樣本(內容取自〈依據來源〉三個反例)應被自己那條規則抓到、rc 0;把任一條規則的判讀改壞(例如路徑規則不再看 `os.sep`)時那條樣本的期望應翻紅 [test:t_finding_rules_rule_check_samples] [scope:8]
- [S11] 當卷證有 400 個迴圈、每個 3 份席報告各 20 條發現,`stats` 與 `candidates` 應在 30 秒內跑完;單份席報告超過 2MB 時只讀前 2MB、不丟例外;一份報告不是 UTF-8 時照讀(替換字元) [test:t_finding_rules_large_and_bad_input] [scope:2,3,4]
- [S12] 當 `skills/lumos-design-loop/SKILL.md`、`skills/lumos-code-loop/SKILL.md` 沒提明確標記或沒指到本計劃、code-loop 前置步驟沒有 `finding-rules check`、`06-代碼審與推送.md` 少了四個子指令之一、三份 idioms 技能少了新增的對照小節,文件檢查應各自點名 [test:t_finding_rules_docs_wired] [scope:1,9,10]
- [S13] 當在 lumos 自己的 repo 跑 `lumos finding-rules candidates`,輸出應含 dup-impl 與 path-boundary,且每筆至少一條出處指得到卷證裡存在的席報告檔 [manual:在 repo 根跑一次,抽三筆出處打開對應席報告確認標題對得上,結果寫進驗證紀錄] [scope:4]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S3 | 同一可機械類別出現在 3 個不同迴圈 | 列進候選 | 派工詞「反覆出現、可機械檢查」;門檻 3 是這份定的(1、2 次算不上反覆) |
| S3 | 同一類別只出現在 2 個迴圈 | 不列 | 派工詞「反覆出現」;只出現兩次不算 |
| S4 | 類別被拒過 | 不再列(`--all` 才列) | 派工詞「被拒的記理由,下次不再提」 |
| S5 | `decide` 理由少於 4 個實字 | rc 2、不寫帳 | 沿用 lumos 既有「理由至少 4 字含實字」慣例(`--refuted-set` 同規) |
| S6 | `def _sh_quote` 本體裡呼叫 `shlex.quote` | 不報 | 共用函式自己一定會呼叫原始 API;ruff TID251 的盲點就在這 |
| S7 | `return _j.loads(r.stdout or "[]")` | 報 | 真實發現 code-lumos事件帳 r1 F1(回 `null` 時崩潰) |
| S8 | `d.startswith(root + os.sep)` | 不報 | CodeQL 部分路徑穿越:補了分隔符就不是那個洞 |
| S8 | `src.startswith(root)` | 報 | 真實發現 Claude-mod第二批 r2 F2(兄弟 worktree 被切壞) |
| S9 | `check` 找到命中 | rc 0 | 派工詞「先只報不擋」 |
| S1 | 席報告 `## F1` 段加帳上 `finding_seats` 把 c1 對到那一席 | 回出那條、處置照帳 | 派工詞「從審查帳(席報告與處置紀錄)統計」 |
| S2 | intake 一行 `機檢:path-boundary F2,a1` | F2、a1 屬 path-boundary | 主人 2026-12-22 方向的落地要求「處置時要標出來、進收集流程的候選」 |
| S10 | `lumos rule-check` 跑三條規則各自的樣本 | 每條都抓到自己的樣本、rc 0 | 派工詞「用帳上當初的真實發現當反例驗證它抓得到」 |
| S12 | 兩份迴圈技能少了明確標記那句 | 文件檢查點名 | 主人 2026-12-22 方向的落地要求「代碼審與設計審的流程說明指到它」 |
| S13 | 在 lumos repo 跑 candidates | 含 dup-impl 與 path-boundary | 〈量測〉(b):兩類都是前 20 類裡的可機械類 |
| S11 | 400 迴圈×3 報告×20 條 | 30 秒內 | 這份定的上限:真實卷證 432 迴圈,手動跑一次要等得起 |

## 回退

還原這次的提交即可:新指令與規則是新增的,不改既有帳與閘;`docs/.finding-rules-log.jsonl` 是新檔,還原後留著的話沒有任何程式讀它。技能文件的新增句子一起還原。

## 天花板

- 類別表只看標題關鍵字,看不到 69% 的發現;靠處置時的明確標記慢慢補。
- 三條規則是語法層的猜測(名字、呼叫形狀),不是資料流分析;只報不擋,誤報由讀的人判。
- (c) 的時間只有席位自報的耗時與 CI;編排者的時間沒有帳。

## 審計修正紀錄
