---
type: project
status: done
created: 2026-12-11
updated: 2026-12-11
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/contract-diff
  - Systems/secret-scan
  - Systems/pitfalls-lint-adapter
  - Systems/bound-tests-gate
  - Systems/csharp規則包
  - Systems/reversibility-governance-ledger
  - Systems/每輪修補差異派工
related:
  - "[[Projects/CSharp架構與流程補強_調研]]"
  - "[[Projects/秘密掃描與套件弱點接進推送前_計劃]]"
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Systems/room-guard]]"
  - "[[Systems/test-guard]]"
  - "[[Issues/推送前其他閘的範圍在合過主線時會多算]]"
---
# CSharp介面契約差異閘_計劃

> 調研 [[Projects/CSharp架構與流程補強_調研]]〈四個機制〉第 1 個的設計(設計審第 2 輪已折回,程式一行都沒寫)。**會改 `scripts/lumos`、推送前掛鉤 `scripts/hooks/pre-push` 與 CI 設定,屬守衛面,風險判高,要走完整設計審。** 判定順序、記帳、時間預算照「推送前掃秘密」([[Projects/秘密掃描與套件弱點接進推送前_計劃]],下面叫秘密掃描;已在主線,家是 [[Systems/secret-scan]]),**直接叫它既有的幾支函式,不抽共用、秘密掃描的程式一行不動**(〈重用〉)。標 ⚠ 的是沒驗過的。

## 摘要

- **做什麼**:新指令 `lumos contract-diff`。專案在 `.lumos/config.json` 宣告幾支已提交的 OpenAPI 3 文件路徑;推送前掛鉤對每個被推的 ref 叫它一次,它把每支文件的「舊版」與「這次要推的那一版」從 git 物件取出來,交給 oasdiff 比,確定會弄壞呼叫端的改動就擋。
- **舊版是哪一版**:被推那一筆跟遠端主線有分岔點 → 分岔點;已在主線上 → 不比;沒有可比的主線(推的就是主線,或遠端沒有主線)→ 遠端舊值;手動跑 → 使用者給的起點。演算法在範圍 3〈舊版取法〉。
- **比哪幾支文件**:被推那一版與基準那一版設定列的照四格判;遠端舊值與主線候選那幾版列的,只有被推那一版與基準那一版都有這支檔才比。閘開不開、多嚴照秘密掃描三版取最嚴(範圍 2)。
- **結果分十二種**(完整表在〈結果種類〉):會擋的是**有破壞**(印每一筆的規則代號、端點、說明與放行指令)與**沒比到**(證明不了比完:載入失敗、逾時、時間預算用完、輸出讀不懂、不是 OpenAPI 3、用了外部參照、被推那一版列的文件兩版都找不到);**沒檢查**(oasdiff 沒裝或版本太舊)不擋、印一行、記本機帳;**關掉**(環境變數單次略過)留帳;其餘是乾淨、沒開、只提醒、三種不比(已在主線上、沒有基準、沒有要比的)、用法錯、被訊號中止。WARN 等級只印不擋。專案沒開時推送前不印字(只有設定鍵名打錯時印一行提醒,照秘密掃描)。
- **不讓被掃的 repo 改掉工具行為**:oasdiff 會自動讀目前目錄的 `.oasdiff.*` 設定檔(實測 E4),設定檔能改輸出格式、門檻、忽略清單,甚至打開上傳到外部網站的 `open`。閘一律在自己的暫存資料夾跑、帶 `--config <暫存裡的空檔>`、拿掉 `OASDIFF_` 開頭的環境變數、絕不帶 `--open`;另外一律帶 `--allow-external-refs=false`,文件裡的外部參照由工具拒絕(離開碼 123),不讓推送時讀本機別的檔或連網(實測 E6)。
- **不替專案跑建置**:閘只比已提交的文件。程式改了而文件沒重產、沒提交,閘看不出來(限制①,〈照實講的限制〉)。
- **什麼算破壞**:照 oasdiff 預設。使用者 2026-12-11 說「先用你的建議」的兩個建議值剛好跟預設一致(回應新增欄位不算破壞;回應列舉新增值算破壞、可用 `x-extensible-enum` 標成可成長),所以這一版不帶任何改等級的旗標;兩點仍標待使用者複核。
- **確定要做的破壞**:走既有的 `lumos lint-waive <指紋> --note`,指紋前綴 `contract:`,不另開放行檔。

## 白話

服務之間靠一份「我收什麼、回什麼」的說明書(OpenAPI 文件)講好怎麼呼叫。改程式時把說明書上的欄位刪掉、改型別、加必填,呼叫的那一方上線就會壞,而且常常是別的團隊、別的服務先壞。這道閘做的事很笨:把說明書的舊版跟新版擺在一起,請專門的比對工具挑出「舊的呼叫方會被弄壞」的改動,有就先擋下來,問一句「你確定嗎?確定就留個理由」。

它不讀程式,只讀說明書。所以說明書要由建置自動產、而且跟著提交;說明書沒更新,它就什麼都看不到。它也只認 OpenAPI 3 的說明書:舊版的 Swagger 2.0 格式工具比不出破壞,這道閘會直接說「沒比到」,不會假裝乾淨。

## 為什麼

- 調研〈服務契約〉一節的結論:HTTP 契約用「建置時產 OpenAPI、再用 oasdiff 跟主線比」當差異閘;本工具鏈現在沒有任何一道看契約形狀的閘。
- Serbout 與 Pautasso(ICWE 2024,3,075 個 Web API)只能引成「多數 API 歷史中出現破壞性改動、很多沒透過版本號告知」的動機,不能引成對呼叫端影響的量測(調研〈證據等級〉)。
- 上了遠端的破壞性改動可以再改回來,但呼叫端可能已經照新版部署;越晚發現越貴,所以放在推送前。

## 用詞

| 詞 | 意思 |
|---|---|
| 文件 | 專案在設定裡列的一支 OpenAPI 文件(JSON 或 YAML),是 repo 裡已提交的檔 |
| 基準 | 拿來當舊版的那一筆提交,照範圍 3〈舊版取法〉算出:分岔點、或推主線時的遠端舊值、或手動模式的起點 |
| 舊版、新版 | 同一個路徑在基準與被推那一筆提交各自的內容,一律從 git 物件讀 |
| 三版 | 只用在 `gate` 取最嚴:被推那一筆、遠端舊值那一筆(全零或本機找不到時沒有這一版;不是分岔點)、`_push_mainlines` 回的每一個主線候選(推主線時指到被推那條的候選被跳過)。比照秘密掃描 `_ss_settings` 的三個參數 |
| 有破壞 | oasdiff 在 ERR 等級報出至少一筆、而且沒被放行;或文件被刪 |
| 沒比到 | 證明不了這次比完(〈沒裝、沒比到時怎麼講〉列的各種,含 lumos 自己出錯而已知閘開著);取檔第 1、2 步與算基準時判出的不管工具在不在,其餘是工具在卻證明不了 |
| 沒檢查 | 機器的狀態:oasdiff 沒裝、版本讀不出或太舊、問版本連兩次逾時、還不知道閘開沒開時 lumos 自己出錯 |
| 共用預算 | `contract_diff.budget_sec`(預設 60 秒):同一次推送裡,所有要讀內容、叫工具的 ref 合計能用的秒數(照秘密掃描的 `budget_sec`) |

## 實測(2026-12-11,macOS arm64;E1 到 E3 沿用調研〈實跑印證〉,E4、E6、E7 是編排者與折回時實跑,E5 是編排者讀 help)

- E1:oasdiff v1.43.0,新增必填請求欄位、請求欄位改型別、回應列舉新增值、刪端點、刪必填回應欄位 → 離開碼 1;刪選填回應欄位、新增選填請求欄位、只改描述 → 離開碼 0;載入失敗 → 102;0.073 秒。**沒構造出 WARN 等級的案例。**
- E2:Microsoft.Extensions.ApiDescription.Server 9.0.16 讓 `dotnet build` 寫出 JSON,改 DTO 刪必填欄位後餵 oasdiff 離開碼 1;Homebrew dotnet@9(9.0.117)缺 dll、建置離開碼 140。
- E3:asyncapi diff 對 payload 破壞全標 unclassified、離開碼 0 → 事件格式不進這道閘。
- E4(編排者實跑 oasdiff 1.43.0,單一二進位):
  - `--format json` 輸出 JSON 陣列,端點層級的每筆欄位:`id`(規則代號,例 `new-required-request-property`)、`text`(英文說明,含欄位名)、`level`(**數字**,3 是 error)、`operation`(例 `POST`)、`operationId`、`path`(例 `/orders`)、`section`、`baseSource` 與 `revisionSource`(檔名、行、欄的位置;哪一個出現看規則)、`fingerprint`(工具自己給的短雜湊,例 `00121fc142c4`;由什麼算出、跨版本穩不穩沒查證)。元件層級的沒有 `operation`、`path`(E7)。下面用 ERR、WARN、INFO 稱呼三個等級。
  - 沒有改動、或只改描述:輸出 `[]`、離開碼 0。;**不帶 `--fail-on` 時,有破壞也回離開碼 0**;帶 `--fail-on ERR` 才回 1。
  - 文件語法壞掉:標準錯誤印 `Error: failed to load revision spec from …`,離開碼 102。
  - **工具會自動讀目前目錄的 `.oasdiff.*` 設定檔**:目前目錄放一支 `.oasdiff.yaml` 寫 `fail-on: ERR`、`format: yaml`,不帶旗標跑,輸出變 YAML、離開碼變 1。help 原文:`--config string   path to config file (overrides .oasdiff.* lookup; can also use the OASDIFF_CONFIG env var)`。`--config <空檔>` 會蓋掉自動查找(同一目錄下離開碼回到 0、輸出回文字格式)。
  - help 有 `--open`:「after printing the breaking changes, encrypt the comparison and upload it to oasdiff.com, then open the side-by-side…」——會把比對內容上傳到外部網站。;help 還列了三個指向放行或改等級設定檔的旗標(`--err-ignore`、`--warn-ignore`、`--severity-levels`)、`--flatten-allof`、`--auto-upgrade`、`--filter-extension`;輸入可以是檔案路徑、URL、git ref(例 `main:openapi.yaml`)或 `-`(標準輸入)。;`oasdiff --version` 印 `oasdiff version 1.43.0`。
- E5(2026-12-11 編排者再讀 oasdiff 1.43.0 的 `breaking --help`,只讀說明):
  - **沒有 `--include-checks` 這個旗標**(`breaking`、`changelog`、`diff` 三個子命令的 help 都沒有)。;有 `--allow-external-refs`,說明原文「allow external $refs in specs; disable to prevent SSRF when processing untrusted specs (default true)」——預設會跟著外部參照去讀。;有 `--fetch`,說明原文「fetch missing git revisions from the 'origin' remote (writes objects to your local repo)」;只在輸入是 git ref 時有意義,這道閘不用 git ref 輸入。
- E6(2026-12-11 設計審第 1 輪折回時實跑 oasdiff 1.43.0,自造小檔;一律帶 `--fail-on ERR --format json --config <空檔>`,工作目錄是空資料夾):
  - **外部參照**:帶 `--allow-external-refs=false` 時,檔案路徑參照(`$ref: 'ext.yaml#/Order'`)與網址參照(`http://127.0.0.1:<埠>/x.yaml#/Order`)在 YAML 與 JSON 各一次都回**離開碼 123**,標準錯誤是 `Error: failed to load base spec from "…": encountered disallowed external reference: "…"`。網址那一次在本機開一個監聽埠看:**帶旗標時連線數 0**;不帶旗標時連線數 1(工具真的連過去,錯誤訊息印 `Get "http://127.0.0.1:…": … connection reset by peer`;改指到關閉的埠時印 `dial tcp 127.0.0.1:9: connect: connection refused`、離開碼 102)。;帶同一個旗標,內部參照(YAML 寫成 `$ref: '#/components/schemas/Order'` 帶引號、JSON 的 `"$ref": "#/…"`)照常比,刪必填回應欄位回離開碼 1 與一筆 level 3;`example` 底下出現 `{"$ref": "http://…"}` 這種範例資料**不被拒**,照常比(離開碼 1)。
  - **不是 OpenAPI 3 的文件比不出東西**:Swagger 2.0 文件(`"swagger": "2.0"`)把參數與回應欄位型別從 `string` 改成 `integer`,輸出 `[]`、離開碼 0;兩份都是 `{}`,`[]`、離開碼 0;`{"foo":1}` 改成 `{"foo":2,"bar":[1]}`,`[]`、離開碼 0。開頭帶 UTF-8 位元組順序記號的 OpenAPI 3 JSON 照常比(離開碼 1)。
  - **離開碼**:未知旗標 100;輸入檔不存在 102(`open …: no such file or directory`);`--config` 指到不存在的檔 107;外部參照被拒 123。官方 ERRORS.md 另列 101(旗標錯)、103(glob 沒比對到任何文件;這道閘不傳 glob)。;**等級數字**:`changelog` 子命令對「刪選填回應欄位」「端點標 deprecated」「回應欄位加 maxLength」「刪非成功回應」各報一筆 `level` 1,`breaking` 不報它們;`level` 3 的有 `request-parameter-max-length-decreased`、`request-parameter-pattern-added`、`request-property-pattern-added`。level 2 見 E7。
  - **局部複製(partial clone)**:用 git 2.39.2 從本機 `file://` 遠端做 `--filter=blob:none` 的複製,`git ls-tree` 不抓物件;`git cat-file --batch-check`(問大小)與 `--batch`(讀內容)遇到本機沒有的檔案物件,都會自己跑 `git fetch origin … --filter=blob:none --stdin` 去遠端抓(缺的物件數從 2 變 1 再變 0,`GIT_TRACE` 看得到那一行)。
- E7(2026-12-11 設計審第 2 輪折回時實跑 oasdiff 1.43.0,定版叫法,工作目錄是空資料夾):
  - `components.securitySchemes` 裡一個方案的型別從 `apiKey` 改成 `http` → 一筆 `api-security-component-type-changed`、`level` 3、離開碼 1;欄位只有 `id`、`text`、`level`、`section`(值 `components`)、`baseSource`、`revisionSource`、`fingerprint`,**沒有 `operation`、`path`、`operationId`**。
  - oauth2 的 `authorizationUrl`、`tokenUrl` 改網址 → 兩筆 `level` **2**(`api-security-component-oauth-url-changed`、`api-security-component-oauth-token-url-changed`)、離開碼 0,同樣沒有 `operation`、`path`,多一個 `comment` 欄。刪請求欄位 → 一筆 `request-property-removed`、`level` 2、有 `operation` 與 `path`、離開碼 0。**WARN 是 2,`breaking` 會報它。**;YAML 第一行 `# header`、第二行 `---`、其後是正常的 OpenAPI 3 → 照常比(離開碼 1)。;git 2.39.2:`git --literal-pathspecs ls-tree -r -z --full-tree HEAD -- ./api/o.json` 與 `api//o.json` 都回鍵 `api/o.json`(git 會把路徑正規化)。
- **實作前還要補的實跑**:Windows 不在範圍,不測。已由 E4、E6、E7 回答的:欄位名與三個等級的數字、問版本的旗標與輸出、沒有改動時是空陣列、會讀目前目錄的設定檔與 `OASDIFF_CONFIG`(家目錄那一層沒測,一律蓋掉)、外部參照的處理。

## 範圍

1. **新指令 `lumos contract-diff`**
   - 叫法:推送前模式 `lumos contract-diff --diff <遠端舊值>..<被推的那一筆> --push-remote <遠端名> --pushed-ref <遠端 ref> --push-state <檔>`(跟秘密掃描同一組參數;`--push-state` 只給推送前模式用,單獨給是用法錯);手動模式 `lumos contract-diff --diff <起點>..<終點>`。
   - **時間預算(照秘密掃描,兩種上限分開)**:依據是 [[Systems/secret-scan]] 那兩條 WHY——叫工具的時間是整次推送合計(`[不選:每個 ref 各自計時]`),叫工具之前的每一次 git 查詢各帶上限、不吃共用預算。
     - 叫工具之前(讀設定、找主線、算基準、判淺層、列兩版的檔案模式與物件編號、找工具與問版本)不吃共用預算,每一次查詢各帶上限,逐個寫死:問遠端名清單、讀每一版設定(`_residual_blob_at` 傳 `timeout=20`,照 `_ss_cfg_at`)、`_push_mainlines`、`_push_range_start`、`_push_rev` 與淺層判斷(`_lens_git` 預設)都是 20 秒;兩次 `_ls_tree_items` 傳 `timeout=_ss_git_each(budget_sec)`(20 秒與 `budget_sec` 取大的,預設 60 秒);問版本每次 5 秒、逾時再問一次(照 `_ss_tool_version` 的常數 `_SS_VERSION_TIMEOUT`)。所以這次推送沒碰文件的 ref 不論推幾個都不會因為時間用完被擋;問版本卡住也只是這台機器沒檢查,不會吃掉後面 ref 的預算(秘密掃描把問版本算進預算,這裡刻意不算:問版本跟這次推送的內容無關,算進去會變成前幾個 ref 沒檢查、後面的 ref 判時間用完而擋,設計審第 2 輪 U2)。
     - 工具版本合格、走到範圍 3〈取檔〉第 5 步(問大小)時,才開始吃共用預算:可用秒數 = `budget_sec` 減掉狀態檔記的 `used`;這一刻把 `ctx["t_tool"]` 設成現在(`_ss_spent(ctx)` 從它算秒數),並從這一刻起算截止時間。問大小傳 `timeout=截止時間減現在`、讀內容傳 `deadline=截止時間`,每支文件叫工具的上限是 20 秒與剩下秒數取小的。
     - **兩種逾時分開**:只有整次推送的共用預算用完(截止時間已過,`_ss_late(截止時間)` 成立)才記 `timed_out`:這個 ref 還沒比的文件不再跑、判沒比到,訊息印用了幾秒、上限幾秒,出路多一條「調高 `contract_diff.budget_sec`」;同一次推送後面要叫工具的 ref 一看到狀態檔記了逾時或剩下 0 秒,直接判沒比到、不叫工具(照秘密掃描這一種不另記帳)。單一文件撞到 20 秒上限而預算還沒用完 → 只有那一支判沒比到(訊息「逾時」),其餘照比,不記 `timed_out`。`_ss_tool_rc` 對所有逾時都丟帶 `timed_out=True` 的 `_SsNotScanned`,所以寫不寫狀態檔照 `_ss_late` 判,不看例外的那一欄。
     - 狀態檔:掛鉤給 `$_PP_TMP/contract-diff-state.json`,**跟秘密掃描那支 `secret-scan-state.json` 分開**(秘密掃描的 `tips` 欄是「已經掃完的頂端、後面的 ref 排除這些提交」,共用一支檔會讓契約閘的頂端被秘密掃描當成掃過)。讀寫直接叫 `_ss_state_load`、`_ss_state_save(路徑, 上一次讀到的, 這一次用掉的秒數, timed_out=…)`,不傳 `tip`,所以 `tips` 欄照既有函式固定寫空清單,這道閘不看它;用掉的秒數照 `_ss_spent`(從開始吃預算那一刻起算)。狀態檔讀不到或內容壞掉當成沒有(方向是多等,不會少比);寫不進去(例:碟滿)時下一個 ref 讀不到,整次推送的合計上限就失效,每個 ref 各自最多 `budget_sec`(限制㉑)。
     - **最壞時間**(全部用上限算):叫工具之前一個 ref 約 50 次固定 20 秒的 git 查詢(解出被推那一筆與遠端舊值 2 次、問遠端名 1 次、找主線候選兩輪各最多 10 次、讀設定最多 8 版而每版最多 2 次(`_residual_blob_at` 先 `git show`、失敗再 `ls-tree` 分辨)、判已在主線上與算分岔點約 7 次、遠端舊值與淺層 2 次)約 17 分鐘,另加 `_push_pick_base` 每個分岔點最多 2 次(交叉合併的版本庫分岔點個數沒有上界,所以這是典型的病態值、不是上界),加兩次 `_ls_tree_items` 各 `_ss_git_each(budget_sec)`(預設各 60 秒)、問版本最多 10 秒,病態最壞約 19 分鐘一個 ref,ref 數乘上去。**調高 `budget_sec` 會同時放寬那兩次 `_ls_tree_items` 的上限**(設到 86400 就是各一天)。這是秘密掃描已接受的同一類代價(它那條 WHY 的 `[代價:]`)。叫工具那一段整次推送合計不超過 `budget_sec`,外加最後一支叫到一半的收尾。正常情況(實測一支 0.07 秒)遠低於上限。
     - 固定成本:掛鉤找到註冊字樣就對每個 ref 叫一次 lumos,**沒開這道閘的專案也付**這一次啟動(秘密掃描量過約 1.1 秒);推 100 個 tag 約多 110 秒,跟秘密掃描那一次疊加。這一版不加「先看設定再決定叫不叫」的短路。
   - 判定順序(照 `_ss_main` 的實際順序;原則是先知道閘有沒有開、有沒有被略過,才做任何會擋人的事):①參數形狀,錯是用法錯(離開碼 2);②靜默解出被推那一筆與遠端舊值(推送前模式全零或本機找不到當成沒有那一版、這一步不報錯;手動模式起點或終點解不出提交是用法錯);③讀設定(範圍 2,三版取最嚴),算出是關 → 有近名提醒就印那一行、沒有就一個字都不印,不記帳、離開碼 0;手動模式另印一行「這個專案沒開介面契約差異閘」;④環境變數 `LUMOS_SKIP_CONTRACT_DIFF=1`(只認 1)→ 關掉,印一行、記 `skipped-env`、離開碼 0;⑤這次推送把 `gate` 放寬(遠端舊值那一版比被推那一版嚴)→ 照嚴的判、推送前模式記一筆 `relax-deferred`;⑥被推那一筆解不開 → 沒比到;被推那一版的設定讀不懂而其餘都沒開 → 沒比到;⑦算基準(範圍 3〈舊版取法〉),已在主線上或沒有基準 → 印一行、記本機帳 `passed`、離開碼 0,淺層算不出、git 查詢失敗、遠端舊值本機找不到 → 沒比到;⑧算要比的文件(範圍 2),集合是空的 → 直接走「沒有要比的」,不叫 `_ls_tree_items`(它收空清單會列整棵樹);⑨照範圍 3〈取檔〉第 1 到 3 步列兩版的檔案模式與物件編號、判存在四格,沒有一支要叫工具而且沒有被刪的、沒比到的 → 印一行、記本機帳 `passed`、離開碼 0;⑩有要叫工具的才照範圍 3〈取檔〉第 4 步找工具、建暫存、問版本(沒裝或太舊 → 那幾支沒檢查;都不吃共用預算),版本合格才進共用預算:問大小、讀內容、認 OpenAPI 3、逐支叫工具(第 5 步起、範圍 4)——這是唯一的順序,範圍 3 照同一個順序寫;⑪彙總(〈結果種類〉的優先序):任一支有破壞 → 擋;否則任一支沒比到 → 擋;否則工具沒裝 → 沒檢查;否則乾淨(`warn` 模式擋改成提醒)。
   - **每支文件都比完再彙總**:一支文件沒比到或有破壞,其餘文件照樣比完(預算用完那一刻起例外,見上),最後一次彙總印出、記一筆帳;不在第一支就停。這是指令本身固定的行為,不開旗標(`--keep-going` 是 `lumos code-loop check` 的旗標,推送前掛鉤帶它叫 code-loop check,意思是那六道判定都跑完、擋下全列出來;秘密掃描沒有這個旗標,這道閘也不收)。
   - 離開碼:0 乾淨、沒開、關掉、只提醒模式、三種不比(已在主線上、沒有基準、沒有要比的);1 擋;3 沒檢查;2 用法錯;被訊號中止是 128 加訊號編號(照秘密掃描在共用 `_lint_wt_begin` 加的選用參數)。
   - 最外層接例外分三種(照 `cmd_secret_scan`):設了略過 → 照略過記;還不知道閘開沒開 → 沒檢查、不擋;已知開著 → 沒比到、擋。
   - 暫存資料夾與收尾(照 `_ss_scan`;先後照範圍 3〈取檔〉第 4 步):找到工具之後、問版本之前,登記表原本是空的才叫 `_lint_wt_begin(abort_msg="介面契約差異閘:沒比到:被中止(收到訊號,已收掉工具與暫存資料夾)")` 裝 SIGTERM 與 SIGHUP 的處理器(SIGHUP 原本是忽略就不接);接著 `tempfile.mkdtemp(prefix="lumos-contract-diff-")` 建在系統暫存區,底下 `base/`、`rev/`、空的 `cwd/`、0 位元組的 `empty.yaml`;沒裝工具時不叫 `_lint_wt_begin`、不建暫存;**資料夾登記在登記表的 `work` 欄**(`_lint_wt_reap` 對它 `shutil.rmtree`;`temps` 欄是逐檔 `os.unlink`、刪不了資料夾);正常結束、例外與 Ctrl-C(`KeyboardInterrupt` 一路往外丟時由 `finally` 裡的 `_lint_wt_end` 收)、SIGTERM、SIGHUP 都刪,只有 SIGKILL 或斷電會留下(限制㉑)。處理器裝之前(git 查詢那一段)收到 SIGTERM 走預設動作(掛鉤看到 143、整支停下),那時還沒有暫存與工具要收。
   - 治理帳:閘名 `contract-diff`(登記進 `_KNOWN_GATES`);哪一種結果記哪一種、進哪一本帳,以〈結果種類〉那張表為準。擋下記 `blocked`,沒比到記 `not-scanned`(沿用秘密掃描的種類名,見要人裁第 7 項),只提醒記 `warned`,略過記 `skipped-env`,放寬延後記 `relax-deferred`;沒檢查記 `skipped`,乾淨與三種不比都記 `passed`,這兩種進本機帳(`contract-diff` 配 `skipped`、配 `passed` 登記進 `_GOV_LOCAL_PAIRS`;寫入點照秘密掃描寫成字面,既有的 `t_gov_split_pairs_drift` 照字面找)。`extra` 記 `{"breaking": n, "warnings": m, "documents": k, "compared": c, "not_compared": u}`(`not_compared` 是這次沒比到的支數,有破壞而同時有沒比到時靠它看得出來);`passed` 另帶 `"why"`:`clean`、`on-mainline`、`no-base`、`nothing-to-compare` 之一。

2. **設定** `.lumos/config.json` 的 `contract_diff` 區塊:`{"gate": "block", "specs": ["src/Orders.Api/openapi/Orders.Api.json"], "budget_sec": 60}`。
   - `gate` 的值與讀法跟 `secret_scan.gate` 同形:`block`、`warn`、`off`,**三版取最嚴**;嚴格 UTF-8(容許開頭的位元組順序記號)加 JSON 解碼,不靠找字樣。**鍵名精確比對**:只有 `contract_diff` 這個鍵算數;近名的鍵(例 `contract-diff`、`contractDiff`、少一個字或兩字對調)與段裡跟 `gate`、`specs`、`budget_sec` 近名的鍵只印一行提醒、照沒開或照沒寫判,近名判準照 `_ss_cfg_hint` 一字不差(只決定要不要提醒,不決定開沒開):兩邊轉小寫、拿掉底線與連字號後,相同、只差一個字(`_levenshtein_le1`)、相鄰兩字對調(`_ss_swapped`),或開頭比對(較短的一方至少 5 個字);開頭比對頂層只在使用者的鍵比較長時算(`contract_diff_enabled` 出聲、`contract` 不出聲),段裡兩個方向都算(`budget`、`budget_seconds` 都出聲)。
   - **這道閘自己寫一支 `_cd_cfg_parse(位元組)` → (gate 值, specs, budget_sec, 讀不懂的原因, 提醒)**,不碰 `_ss_cfg_parse`(那支寫死 `secret_scan` 區塊、而且先驗 `budget_sec` 再看 `gate`)。驗證順序寫死:①空檔或只有空白 → `off`;②解不開或最外層不是物件 → 讀不懂;③沒有 `contract_diff` 鍵 → `off`(帶近名提醒);④`contract_diff` 不是物件 → 讀不懂;⑤段裡沒有 `gate` → `off`(帶提醒),`specs`、`budget_sec` 都不驗;⑥`gate` 不是三個值之一 → 讀不懂;⑦`gate` 是 `off` → `off`,`specs`、`budget_sec` 都不驗也不收;⑧驗 `budget_sec`;⑨驗 `specs`。跟秘密掃描差在⑤⑦:`gate` 關著的那一版帶壞的 `budget_sec` 在秘密掃描算讀不懂、在這裡不算——那一版沒開,它的其他鍵不影響判定。
   - `budget_sec`:選填,1 到 86400 的整數(布林不算整數,`type(x) is int`);照秘密掃描只讀被推那一版,沒寫用預設 60。
   - `specs`:`gate` 是 `block` 或 `warn` 時必有,1 到 50 個字串;每個是 repo 相對路徑、用 `/` 分隔、不以 `/` 開頭、每一段都不是空的也不是 `.` 或 `..`(擋掉 `./a.json`、`a//b.json`,git 會把它們正規化、查表對不上,實測 E7)、不含控制字元(U+0000 到 U+001F 與 U+007F;NUL 會讓整批 `_ls_tree_items` 回 None、連坐其他文件)、副檔名是 `.json`、`.yaml` 或 `.yml`(大小寫不分)。任一條不合 → 那一版讀不懂。同一路徑列兩次不算錯,合併時去重,`documents`、`compared` 數的是去重後的支數。
   - 三版合併照 `_ss_settings` 的規則另寫一支 `_cd_settings`(被推那一版讀不懂而其餘讀得懂的都沒開 → 沒比到;遠端舊值或主線那一版讀不懂 → 略過那一版、印一行提醒;放寬照 `relax` 記;`budget_sec` 只讀被推那一版),另外多讀一次基準那一版(基準常是分岔點,不在三版裡)。
   - **要比的文件**分兩種來源:
     - **自己的清單** = 被推那一版的 `specs` ∪ 基準那一版的 `specs`(只收讀得懂、而且那一版 `gate` 不是 `off` 的),照範圍 3〈取檔〉存在四格判。基準那一版的設定讀不懂 → 略過它的 `specs`、印一行提醒,不擋(那一版是遠端上已經在的東西,推的人這一推改不到)。含基準那一版的理由:同一筆提交把文件改壞、又把它從清單拿掉,只讀被推那一版就無聲放行。
     - **別版的清單** = 遠端舊值那一版與每一個主線候選那一版裡,讀得懂而且 `gate` 不是 `off` 的那幾版列的(跟自己的清單同一個收法,不看哪一版給了最嚴的 `gate`)、不在自己的清單裡的路徑:**只有被推那一版與基準那一版都有這支檔時才往下比**(模式、編號、大小……照常);只有一版有、或兩版都沒有 → 不比、不印。理由(設計審第 2 輪 C2):主線已開閘、分支在開閘之前切出時,被推那一版與基準那一版都沒有 `contract_diff`,只看自己的清單就是空集合,`gate` 卻從主線取到 `block`——分支把主線管著的文件改壞會判「沒有要比的」放行。
     - 為什麼「別版的清單」要兩版都有才比(推演寫進預期值表 S11、S37、S38):①主線已經把文件 P 和清單裡的 P 一起移除,功能分支之前推過、遠端舊值那一版還列著 P;把主線合進分支再推,基準(分岔點)與被推那一版都沒有 P → 不比不印(設計審第 1 輪 Z1 的誤擋不會回來);②主線後來加了 `api/new.json` 並列進清單,更早切出的分支推的時候,被推那一版與分岔點都沒有這支檔 → 不比不印(第 1 輪 B5);③C2 那一種:文件 A 兩版都有 → 照比。
     - 閘開不開、多嚴(`gate`)照舊三版取最嚴:`gate` 防的是「在分支上把閘關掉就不擋」,要等改動上了遠端主線才算數。

3. **基準與取檔**
   - **舊版取法(推送前模式)**。掛鉤交來三樣:遠端名、被推的遠端 ref(`refs/heads/X` 或 `refs/tags/Y`)、`--diff <遠端舊值>..<被推那一筆>`(遠端舊值可能全零、也可能本機找不到;掛鉤不先濾)。只用既有函式的實際行為,不新寫算法:
     0. 遠端名照 `_ss_main` 的 known 判法:`git remote` 列得出、而且 `--push-remote` 在清單裡才用它,否則當成沒有遠端名(`None`);讀三版設定的 `_push_mainlines` 與下一步的 `_push_range_start` 用同一個值,兩邊的主線候選才一致。不照秘密掃描再叫 `_ss_remote_trust`:那支防的是「把遠端追蹤分支上已有的提交排除掉、不掃」(用 `--remotes=` 樣式比,信錯就少掃);這裡只拿 `_push_mainlines` 的五個確切名字算分岔點,追蹤分支過期只會讓分岔點更早、比得更多。剩下一種:推送網址跟抓取網址指到不同倉庫、被推那一筆剛好在抓取那邊的主線上 → 判已在主線上不比(限制⑦)。
     1. 叫 `_push_range_start(根, 全零, 被推那一筆, 遠端名, 被推的 ref)`,**舊值刻意給全零**,只問「跟主線的分岔點」。`_rg_fork_point` 推送模式也是這樣問,但它把下面 a、b、c 三種都收成 None、分不出來,所以這裡直接叫 `_push_range_start`、看它的原始回傳值。主線候選由它內部的 `_push_mainlines` 給:`<遠端>/HEAD`、`main@{upstream}`、`master@{upstream}`、`<遠端>/main`、`<遠端>/master` 裡找得到的,**跳過指到 `refs/remotes/<遠端>/<被推的分支>` 的那一條**;推 tag 時被推的不是 `refs/heads/`,一條都不跳過。
     2. 照回傳值分:
        - a. `None`(被推那一筆已在某個主線候選上)→ **不比:已在主線上**,印一行(帶它給的說明)、記本機帳 `passed`、離開碼 0。
        - b. `_PUSH_START_UNKNOWN`(查主線候選、候選指到哪條分支或分岔點時 git 跑不起來或逾時;舊值給全零,這一步不查舊值)→ **沒比到**,印它給的說明。
        - c. `_EMPTY_TREE_SHA`(沒有可比的主線:推的就是主線而候選只剩它自己被跳過的那條、遠端根本沒有主線、或跟主線沒有共同祖先;舊值給全零時 `_push_no_mainline` 回的就是空樹)→ 改用遠端舊值:
           - 舊值全零 → 先問淺層:`_lens_git(根, "rev-parse", "--is-shallow-repository")`(Room 守衛 `_rg_precheck` 的同一句問法)回 `true` → **沒比到**,訊息「淺層 clone 算不出跟主線的分岔點;先 `git fetch --unshallow`,或這一次整道略過」;git 跑不起來或回非零 → **沒比到**;回 `false` → **不比:沒有基準**,印一行、記本機帳 `passed`、離開碼 0。
           - 舊值不是全零:用 `_push_rev` 問舊值,查詢失敗 → **沒比到**;找不到 → **沒比到**,訊息叫人先 `git fetch <遠端>`;找得到 → 基準 = 遠端舊值。
        - d. 一個提交編號 → 基準 = 這個分岔點(`_push_pick_base` 在舊值給全零時回歷史最長的那個分岔點)。
     3. 所以不另判「推的是不是主線」:推主線時候選把它自己跳過、走 c 用遠端舊值;推功能分支與推 tag 走 a 或 d。**不用 `_pitfalls_pushed_mainline`**:它把 tag 一律當主線(那支函式的用途是「推送只跑受影響測試」那邊寧可跑全套),跟這裡「推 tag 跟推功能分支同一條路」相反。
     4. **淺層只在 c 路判**:分岔點找得到(d)時,那一筆提交與它的樹在本機,比對成立,不因為版本庫是淺層就不比。Room 守衛遇到淺層一律記 `skipped-env` 放行,這裡不照抄——那會把「算不出」記成放行,方向是把它當乾淨。
   - 手動模式:基準 = `--diff` 的起點;起點或終點解不出提交是用法錯。
   - 刪除遠端 ref 時掛鉤在迴圈開頭就跳過(本機那一筆全零),這道閘不會被叫到。
   - **取檔**(判斷順序寫死,跟範圍 1 判定順序⑧到⑩同一個:模式 → 存在四格 → 編號相同 → 找工具、建暫存、問版本 → 大小上限 → 讀 → 認 OpenAPI 3 → 叫工具;不讀工作目錄):
     1. **模式與物件編號**:要比的集合不是空的才做(空的見判定順序⑧)。兩版各叫一次既有的 `_ls_tree_items(根, 版本, spec=[要比的每一支路徑], timeout=_ss_git_each(budget_sec))`(一次 `git ls-tree -r -z --full-tree`、帶 `--literal-pathspecs`,回 {路徑: (模式, 物件編號)},一般檔、符號連結、子模組都收);它回 None(git 失敗、逾時、解析不了)→ 每一支都沒比到。路徑本身不在清單、卻有以「路徑/」開頭的項目 → 那個路徑是目錄。任一版是符號連結(120000)、子模組(160000)或目錄 → **沒比到**,訊息點名種類(「這支在某一版是符號連結/子模組/目錄,這道閘只比一般檔」)。只收 100644、100755。子模組裡面的路徑(`subm/api.json`)ls-tree 什麼都不回,落到「兩版都沒有」,不會被點名成子模組。別版的清單列的路徑在這一步只看兩版是不是都列得出,有一版列不出就到此為止(範圍 2)。
     2. **存在四格**(只看一般檔;只套在自己的清單上):
        - 兩版都有 → 往下比。
        - 基準有、被推那一版沒有 → **文件被刪**,判有破壞(規則代號 `lumos-document-removed`),可放行(要人裁第 1 項);訊息多一句「如果這是改名搬家:新路徑這次當成新加的、沒有比,搬家同時改了內容這道閘看不到」。
        - 基準沒有、被推那一版有 → 新加的,不比,印一行「新加的文件,這次沒有舊版可比」。
        - 兩版都沒有 → **被推那一版有列它**(不論基準那一版有沒有列)就判沒比到(多半是路徑打錯),點名那條設定(要人裁第 2 項);只有基準那一版列它 → 不比、不印。
     3. **兩版物件編號相同** → 不讀、不比、不叫工具。「這次推送沒碰文件」只花兩次 ls-tree。剩下兩版都是一般檔、編號不同的,就是「要叫工具的文件」。
     4. **找工具、建暫存、問版本**(先後寫死,都不吃共用預算):要叫工具的文件至少一支才做;①`_lint_wt_resolve_tool` 找工具(範圍 4〈找工具〉),不需要暫存,沒裝 → 這幾支都沒檢查、不讀內容,不裝處理器、不建暫存;②找得到才 `_lint_wt_begin` → `mkdtemp`、登記 `work` 欄、建 `base/`、`rev/`、`cwd/`、`empty.yaml`(範圍 1〈暫存資料夾與收尾〉);③問版本,`_ss_spawn_wait` 一定帶 `cwd=暫存/cwd`(不帶時它的工作目錄是 `暫存/src`,這裡沒有那個資料夾,開程序失敗會被當成開不起來、讀不出版本而永遠判沒檢查;S7 釘住),太舊或讀不出 → 這幾支沒檢查,暫存照常收。工具用不到時(只剩被刪、新加、編號相同的)不找工具,所以不會因為沒裝而回 3。
     5. **大小**(從這一步起吃共用預算):要叫工具的文件,兩版物件一起交 `_nodehome_cat_sizes(根, 物件編號, timeout=截止時間減現在)`(一次 `cat-file --batch-check`;這支沒有 `deadline` 參數,預設上限 60 秒,所以一定要傳);任一版超過 `_VAULT_SAFE_FILE_MAX`(2 MiB,既有的「防失控設計值」)→ 沒比到;問不出 → 沒比到。編號相同的文件不走這一步,超過上限也不受影響。
     6. **讀**:沒超過的交 `_nodehome_cat_blobs_capped(根, 物件編號, _VAULT_SAFE_FILE_MAX, max_total_bytes=_SS_READ_TOTAL, deadline=截止時間, sizes=上一步問到的大小)`(照秘密掃描 `_ss_read_blobs` 的傳法,含 64 MiB 的總量上限;交物件編號、不交「提交:路徑」)。物件清單的順序寫死:文件照路徑字典序,每支先基準那一版、再被推那一版(S44 的 32 次靠這個順序)。總量照物件順序累加,加進去會超過 64 MiB 的那幾份回 None → 那幾支沒比到,訊息「這次要讀的文件合計超過 64 MiB」;整批回 None(git 失敗、截止時間過了)→ 都沒比到。峰值記憶體約總量上限的兩倍(git 的輸出加切出來的複本)。
     7. **認 OpenAPI 3**(兩版都要過,不過就沒比到,訊息「不是 OpenAPI 3 文件(這道閘只比 OpenAPI 3;Swagger 2.0 要先改成產 OpenAPI 3)」,不叫工具;實測 E6:非 OpenAPI 3 的文件工具一律回 `[]`、離開碼 0,不先認就會判乾淨):
        - 解碼:嚴格 UTF-8,容許開頭的位元組順序記號(口徑同 `_ss_cfg_parse`);解不開 → 沒比到「不是 UTF-8」。
        - 去掉位元組順序記號與開頭空白後,第一個字是 `{` → 照 JSON 判:`json.loads` 解得開(含 `RecursionError` 在內的錯一律當解不開)、最外層是物件、`openapi` 是字串而且以 `3.` 開頭。
        - 否則照 YAML 判,不引入解析器:行首沒有空白、以不帶引號的 `openapi:` 開頭的行**恰好一行**;冒號後的值去掉前後空白、去掉 ` #` 起的行尾註解、再去掉一對成對的單引號或雙引號,以 `3.` 開頭。另外整份除了「第一個不是空白、也不是 `#` 註解的行」以外,不能有以 `---` 或 `...` 開頭的文件分隔行(檔頭先寫註解再接 `---` 是合法單文件,實測 E7 工具照常比)。
        - 會判不出(都歸沒比到、不歸乾淨):鍵帶引號(`"openapi": 3.0.3` 寫在 YAML 裡)、值寫在下一行、值帶錨點或標籤、多文件 YAML、`%YAML` 指令行再接 `---`、檔尾的 `...`、整份寫成一行但不是合法 JSON 的流式 YAML、非 UTF-8 編碼。會誤認成 OpenAPI 3 的:頂層有一行 `openapi: 3.x`、其餘內容不是 OpenAPI——交工具,工具多半回 102 → 沒比到;萬一工具照樣回 `[]` 就判乾淨(限制⑫)。
   - 寫進 `base/` 與 `rev/` 時檔名一律換成 `openapi` 加原副檔名(不用原路徑,原路徑可能很長或帶奇怪字元);逐支「寫兩個輸入檔 → 叫工具 → 判讀」,下一支寫之前先刪掉上一支的兩個輸入檔,`_ss_spawn_wait` 的名字參數固定一個(`.out`、`.err` 每支覆蓋),暫存裡同時最多一支的份量(限制㉑)。
   - **外部參照**:lumos 自己不掃 `$ref`。定版叫法帶 `--allow-external-refs=false`,文件用了外部參照(相對路徑、網址)時工具回離開碼 123 → 沒比到,訊息「這支文件用了外部參照,這道閘不比(請產成單檔)」(要人裁第 5 項)。實測 E6:檔案與網址兩種在 JSON 與 YAML 都回 123、網址參照沒有發出連線;內部參照照常比;`example` 底下的 `$ref` 字樣不被拒。只取一支檔進暫存,外部參照本來就載入不了;用外部參照拆檔的專案這一版用不了這道閘(限制⑥)。

4. **叫工具與判讀**
   - 找工具:叫既有的 `_lint_wt_resolve_tool("oasdiff", 真的 repo 根)`(秘密掃描與 ast-grep 在用的同一支),**先用真的 repo 根解出絕對路徑**,再把絕對路徑交給開程序那一支;解出來在專案裡、或 PATH 先碰到空項、`.` 或相對項 → 沒檢查。不能把裸名 `oasdiff` 直接交給工作目錄是暫存 `cwd/` 的開程序函式——`_lint_spawn` 裡的檢查以工作目錄當「專案根」,那時 PATH 上落在 repo 裡的絕對項會通過。最低版本 1.43.0(只實跑過這一版,要人裁第 11 項);問版本用 `oasdiff --version`,上限 5 秒、逾時再問一次。`_ss_tool_version` 寫死 `version` 子命令、gitleaks 字樣與秘密掃描的最低版本,不能直接叫;這道閘自己寫一支問版本,在暫存建好之後用 `_ss_spawn_wait` 開程序(帶 `cwd=暫存/cwd`,先後見範圍 3〈取檔〉第 4 步)、`_ss_read_text` 讀前 4096 位元組、跟它同一個讀法(第一個 `\d+(?:\.\d+)+` 交 `_semver_parse`),讀不出、太舊、連兩次逾時丟 `_SsUnchecked`。同一個讀法的兩個邊角照收:只有兩段的 `1.43` 會被判太舊(沒檢查、不擋),`1.43.0-rc1` 的後綴被丟掉、當成 1.43.0 照比。實測 `--version` 不受目前目錄的 `.oasdiff.yaml` 與 `OASDIFF_` 變數影響(設計審第 2 輪邊界席)。
   - 定版叫法:`<絕對路徑>/oasdiff breaking <base/openapi.x> <rev/openapi.x> --fail-on ERR --format json --config <暫存>/empty.yaml --allow-external-refs=false`,工作目錄是暫存的空資料夾 `cwd/`。每支文件上限是 20 秒與共用預算剩下秒數取小的(20 秒是常數,不開設定鍵)。
   - **隔離工具設定**(實測 E4):①工作目錄不在專案裡,自動查找的 `.oasdiff.*` 找不到專案的;②一律帶 `--config` 指到空檔,蓋掉自動查找(家目錄或其他位置那一層也一起蓋掉);③交給工具的環境拿掉所有 `OASDIFF_` 開頭的變數(含 `OASDIFF_CONFIG`):`_lint_spawn` 的 `env_edit` 是「(要加的 {名: 值}, 要拿掉的名字清單)」,只能逐名拿掉、不認前綴,所以呼叫端每次叫工具前先從 `os.environ` 列出 `OASDIFF_` 開頭的名字,當成要拿掉的清單交給它。三樣都要,少一樣就有一條路讓 repo 或機器設定改掉判定。
   - **絕不帶**:`--open`(上傳比對內容到 oasdiff.com;空設定檔也是為了擋「設定檔裡開 open」)、`--err-ignore`、`--warn-ignore`、`--severity-levels`、`--flatten-allof`、`--auto-upgrade`、`--filter-extension`、`--fetch`(都是 E4、E5 在 1.43.0 的 help 讀到的)。輸入只給暫存資料夾裡的兩個檔案路徑,不用工具的 git ref、URL、標準輸入三種輸入。專案的放行只走 `lint-waive`。
   - **資源上限**(照秘密掃描):每支文件叫一次 `_ss_spawn_wait(參數, 暫存, 名字, 上限, (空, OASDIFF_ 開頭的名字), rss=True, cwd=暫存/cwd)`,它走共用的 `_lint_spawn`(新的程序群組、寫檔大小上限 64 MiB 多一點,工具一直吐資料時被 SIGXFSZ 停掉 → 被訊號結束 → 沒比到)與 `_lint_wait`,記憶體輪詢上限 `_SS_RSS_MAX` 2 GB(超過收掉 → 沒比到;設計審第 1 輪資源席實測 3.1 MB 的文件常駐 774 MB,2 MiB 上限內約 0.5 GB);回來的離開碼先交 `_ss_tool_rc`(開不起來、參數太長、記憶體超過、逾時各丟 `_SsNotScanned`),每支文件各自接住、記成那一支沒比到。讀標準輸出最多 `_SS_REPORT_MAX`(64 MiB),讀到上限還沒完 → 沒比到;錯誤輸出用 `_ss_read_text(錯誤輸出檔, _SS_ERR_READ_MAX)` 讀**開頭** 4 MiB、取其中最後一個非空行、最多 200 字——錯誤輸出超過 4 MiB 時取到的不是真正的最後一行,只影響訊息,不影響判定。
   - 判讀(每支文件):
     - 離開碼 0 或 1 → 讀標準輸出,要是 JSON 陣列(`json.loads` 的錯含 `RecursionError` 一律當讀不懂);每一筆要有字串的 `id`、`text` 與 `level`,`level` 用 `type(level) is int` 判(JSON 的 `true` 在 Python 會等於 1,不收),要是 1、2、3 之一(3 是 ERR、2 是 WARN、1 是 INFO,實測 E6、E7);不是 → 沒比到。**`operation`、`path` 是選填**:元件層級的改動(例 `components.securitySchemes`)兩欄都沒有(實測 E7),缺欄或不是字串時指紋與印法的方法、API 路徑兩欄一律用寫死的 `-`,不算讀不懂(說明句裡已有元件名,同一條規則的不同元件指紋照樣分得開)。`fingerprint` 欄有就照印,沒有不算錯。
     - **離開碼與內容要對得上**(實測不帶 `--fail-on` 時有破壞也回 0,所以只看離開碼不夠):離開碼 1 而陣列是空的、沒有 level 3、或解析不了 → 沒比到;離開碼 0 而陣列裡有 level 3 → 沒比到。
     - 離開碼 123 → 沒比到,訊息「用了外部參照」。其他離開碼一律沒比到,訊息帶離開碼、意思與工具最後一行(消毒過、最多 200 字):100「旗標錯(實測:未知旗標)」、101「旗標錯(官方文件)」、102「文件載入失敗」(實測:標準錯誤是 `Error: failed to load base spec from …` 或 `revision spec`)、107「工具的設定檔讀不到」;不在這幾個裡的寫「不認得的離開碼」。開不起來、參數太長、記憶體超過、被訊號結束 → 沒比到。
     - 逾時 → 收掉工具的程序群組,那一支沒比到;是不是整次推送的預算用完照範圍 1〈兩種逾時分開〉判。
     - ERR 的每一筆算指紋(範圍 5),放行過的不算;剩下的就是有破壞。WARN 的每一筆印成提醒,不擋、不算指紋。INFO 不印。
   - 印法(三段式):第一行走 `_say_block`(擋)或「提醒:」(只提醒);出路印在清單前面;清單每支文件、每一筆兩行:`[規則代號] 方法 API路徑 — 說明(工具指紋 xxx)`(各欄經 `_out_clean`;工具指紋只供對照,不拿來放行),下一行是 `_lint_waive_cmd` 產生的放行指令。不轉印工具的原始輸出。
     - **印出上限**:擋下清單整次最多列 20 筆(沿用秘密掃描的 `_SS_LIST_MAX`),超過印「另有 N 筆沒列出;處理完上面這幾筆再推一次(或手動跑 `lumos contract-diff --diff …`)看剩下的」;WARN 提醒整次最多 20 筆,超過印「另有 N 筆提醒沒列出」;沒比到的文件全列(沒有固定上限:每一版的 `specs` 最多 50 支,自己的清單與別版的清單是幾版的聯集;逐支各有預算與 20 秒上限兜著)。
     - **有破壞的出路**:改回來、逐筆放行(清單裡每一筆底下那一行;放行檔要提交,代碼審已記過留痕的會失效,趕時間時用下一條)、這一次整道略過 `LUMOS_SKIP_CONTRACT_DIFF=1 git push`、整個專案先只提醒(`contract_diff.gate` 設 `warn`,要上主線才算數;在途分支自己那一版還寫 `block` 的,要先把主線的設定併進來)。
     - **沒比到的出路**(不印放行指令,沒比到沒有指紋可放行):照原因修(外部參照 → 產成單檔;不是 OpenAPI 3 → 改產 OpenAPI 3 或改 `specs`;路徑打錯 → 改 `specs`;符號連結 → 列實際的檔;淺層 → `git fetch --unshallow`;時間用完 → 調高 `contract_diff.budget_sec`;工具輸出讀不懂 → 照訊息換回 1.43.0 或回報)、這一次整道略過、整個專案先只提醒。
     - 只有沒比到、而原因出在基準那一版(例:基準那一版本身是壞檔,這次推送就是在修它)時,修好被推那一版也還是沒比到,出路只有這一次整道略過(限制⑮)。

5. **放行**
   - 指紋 = `contract:` 加 sha256(規則代號、方法、API 路徑、文件路徑、`text` 說明五欄以 NUL 串起;方法、API 路徑缺欄時是 `-`)的前 16 個十六進位字(編排者 2026-12-11 定,見要人裁第 4 項)。不含行號,文件別處改了不變;文件改名、換端點、換規則、換欄位(說明句含欄位名)就變。同一個端點、同一條規則刪了兩個欄位,是兩個指紋,放行一個不會連帶放過另一個。
   - **文件被刪那一筆的五欄寫死**:規則代號 `lumos-document-removed`、方法 `-`、API 路徑 `-`、文件路徑是被刪的那支、說明 `document removed`。同一支文件放行刪除之後、日後重建再刪,指紋相同、不再報(限制⑬)。
   - 不直接用工具的 `fingerprint` 欄:由什麼算出、跨版本穩不穩沒查證;照印出來方便對照。
   - 五欄完全相同的幾筆合成一筆,列出筆數。
   - 放行檔沿用 `.lumos/lint-waivers.json`,讀工作目錄那一份(跟其他前綴一致);`_lint_waivers_load` 回錯誤(放行檔壞掉)時照 `_ss_scan`:當成沒有任何放行、照常判,擋下時多印一行「放行檔讀不了(原因),這次當成沒有任何放行」,不判沒比到。`lumos contract-diff` 自己印「AI 放的、還沒人看過」幾筆:另寫 `_cd_ai_note`(照 `_ss_ai_note` 的結構,取第五桶、字樣講介面契約;`_ss_ai_note` 寫死 `[3]` 與秘密掃描字樣,不能叫)。
   - **放行檔的每一個讀寫點**(`scripts/lumos` 與 `scripts/test_lumos.py` 裡讀放行檔、用到 `_lint_waivers_split` 回傳值、或寫死 `secret:` 前綴的地方,逐一列出;實作時每一處都要改到):
     - `_lint_waivers_split`:回傳從四份變五份,**既有四份的順序不動**(新增告警、情境段、選擇點、秘密掃描),`contract:` 開頭的是**第五份,加在最後**;`_ss_ai_note` 與 `_lint_waive_show` 用 `[3]` 取秘密掃描那一份,順序不動所以照舊對。
     - `_lint_waive_show`(`--list`):「可以 `--ack --all` 標的 AI 放行」現在是「總數減秘密掃描那份」,要改成再減第五份;另印一行介面契約那一類 AI 放、還沒人看過的條數(逐筆 `--ack`)。
     - `_lint_waive_origin`:放行前問的那一句,三元式多一類「這筆介面契約破壞(推送前不再擋這一筆)」,不然 `contract:` 被問成「這條新增告警」。
     - `_lint_waivers_doctor_bits`:四元解包改五元;「AI 放的還沒人看過」與條數各多一句介面契約放行(提示逐筆 `--ack`)。
     - `_lint_waivers_ai_pending`:四元解包改五元,多一個 `contract=True` 參數只數第五份;預設那一份照舊不含它。
     - `_lint_waive_ack`:`--all` 跳過 `secret:` 與 `contract:` 兩類;`n_left`、`left` 與 `kind` 字樣跟著改成兩類都講得出——介面契約另起一行,秘密掃描那一行字樣不動:`t_lint_waive_ack_all_skips_secret`(秘密掃描 S78)逐字斷言剛好一行含「秘密掃描」與 `--ack`、含「2 筆」、不含 `--ack --all`,逐筆標的問句含「秘密掃描」,這樣它照舊過。
     - `cmd_lint_waive`:放行事件的 `scope`(`contract:` 開頭記 `"scope": "contract-diff"`,照 `secret:` 那一段)、成功那行的 `what`、AI 放的提示分支(`origin == "ai"` 時 `contract:` 要走「逐筆 `--ack`」那一句,不能落到「用 `--ack --all` 看過」)。
     - `scripts/test_lumos.py`:新增告警閘那支四元解包 `lint, sit, choice, _secret = m._lint_waivers_split(wv)` 改五元;秘密掃描 S44 那支斷言 `len(parts) == 4` 改成 5(`parts[3]` 照舊是 `secret:`)。;不改的:`lint-waive` 的指令說明字與 `HELP_WHEN` 那一筆只講新增告警,秘密掃描當初也沒加,這次照舊。
   - **放行事件帶 scope**:理由是 RETIRE-IF 之後的回頭條件要數這道閘的放行次數,不記就數不出來。

6. **推送前掛鉤那一段**:接在秘密掃描那一段之後,寫法照抄它:先在 lumos 原始碼找 `add_parser("contract-diff"` 字樣,找到才叫,帶 `--push-state "$_PP_TMP/contract-diff-state.json"`;叫完先 `pp_stop_if_signaled "$cd_rc" "介面契約差異閘"`;離開碼 1 → 印逃生段(照訊息改回來或逐筆放行、`LUMOS_SKIP_CONTRACT_DIFF=1 git push`、`contract_diff.gate` 設 `warn` 要上主線才算數)並 `pp_record_block contract-diff`;其他非零(含用法錯的 2)→ 印一行「介面契約差異閘這次沒檢查」放行、不記帳(限制⑲④);找不到指令而被推那一版的設定有 `"contract_diff"` 字樣 → 提醒一行,字面照秘密掃描那一句換字:「提醒:這台機器的 lumos 沒有 contract-diff(太舊,或這一版工具鏈把它拿掉了),這次沒比介面契約。」(這行提醒 2026-12-20 起已拆,見 [[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]])掛鉤頂端「中斷就停」清單加一行(〈連帶要改的既有守衛與文件〉第 1 項)。

7. **不抽共用,秘密掃描的程式一行不動**:這道閘直接叫秘密掃描既有的函式(〈重用〉);設定讀法與三版合併這道閘自己寫(範圍 2)。 [noclause:這一項是「不改秘密掃描」,沒有新行為;秘密掃描既有測試照舊守它,這道閘的設定讀法由 S8、S9、S39 守]

8. **文件與節點**:新開一篇 Systems 節點 contract-diff 管這道閘(about_code:`scripts/lumos`、`scripts/hooks/pre-push`;`--responsibility` 寫「負責:推送前比 OpenAPI 文件兩版的判定、`contract_diff` 設定讀法、時間預算、`contract:` 放行前綴與掛鉤那一段;不負責:被它叫的秘密掃描函式(家是 [[Systems/secret-scan]])、掛鉤各道閘的順序與 CI 裝工具([[Systems/bound-tests-gate]])、放行檔通用的分桶([[Systems/pitfalls-lint-adapter]])」),**這道閘的時間(兩種上限、最壞時間、每個 ref 的固定成本)寫在這一篇**;[[Issues/推送前其他閘的範圍在合過主線時會多算]] 照秘密掃描那一節的先例補一段〈介面契約差異閘為什麼另算〉(直接叫 `_push_range_start`、舊值給全零、自己分 c 路);[[Systems/bound-tests-gate]](管推送前掛鉤裡各道閘的順序與 CI 測試要的外部工具安裝)補這道閘排在秘密掃描之後、CI 裝 oasdiff;[[Systems/reversibility-governance-ledger]](管治理帳分兩本與 `_GOV_LOCAL_PAIRS`)補本機帳多登記的兩種;[[Systems/pitfalls-lint-adapter]](管放行檔與 `lint-waive`)補多一桶 `contract:`、`--ack --all` 不含它、放行事件多一類 scope;[[Systems/secret-scan]] 只加一句「[[Systems/contract-diff]] 直接重用這幾支函式」並列名(要人裁第 21 項);採用說明寫進 `skills/csharp-idioms/checks-catalog.md` 新的一節〈介面契約差異閘〉,[[Systems/csharp規則包]] 的負責範圍逐段列名,要補這一節;`skills/lumos-project-notes/commands/06-代碼審與推送.md` 加一列指令,寫進那支檔的家 [[Systems/每輪修補差異派工]]。採用說明的內容:.NET 9 以上用 Microsoft.Extensions.ApiDescription.Server 加 `OpenApiGenerateDocuments`,`OpenApiDocumentsDirectory` 指到 repo 內固定資料夾、產出的 JSON 要提交;啟動碼要能在沒有資料庫與外部設定的環境跑完;Homebrew 的 dotnet@9 會缺 dll 讓建置時產文件失敗(離開碼 140),換官方安裝的執行環境;仍用 Swashbuckle 的舊專案用 `swagger tofile`(v11 起不支援 .NET 8 與 9),**舊版 Swashbuckle 預設產 Swagger 2.0,要先設成產 OpenAPI 3,不然這道閘一律判「不是 OpenAPI 3 文件」**;文件要產成單檔、不用外部參照;回應列舉要能成長就標 `x-extensible-enum`;要求呼叫端容忍未知欄位;這道閘只在推送前、沒裝工具就不檢查,專案有 CI 權限時另外在 PR 上跑 oasdiff 官方 Action(限制⑨)。

9. **CI 裝釘版本的 oasdiff**(真工具的測試在 CI 要跑得到):`.github/workflows/ci.yml` 的 prep 與 shards 兩個工作各加一步「裝釘版本的 oasdiff」,照 gitleaks 那一步的做法:`gh release download` 下載官方發布檔、同一步驟帶 `GH_TOKEN: ${{ github.token }}`、`for i in 1 2 3 4 5; do` 重試、比對寫死的 sha256、解開放進 `$GITHUB_PATH`、印一次版本;prep 那一步多一行 `if: steps.suite.outputs.suite == 'docs'`、排在「純文件推送的文件子集」之前,其餘跟 shards 那一步逐字相同。**sha256 實作時下載後自己算、並跟官方發布頁的 checksums 檔對過才寫進去**,這份計劃不寫數字。連帶的兩支守衛見〈連帶要改的既有守衛與文件〉第 9 項。

## 連帶要改的既有守衛與文件

每一項都是 2026-12-11 折回時打開檔案確認存在才列的;〈回退〉拆掉這道閘時照這張清單反向做。

1. **掛鉤**:`scripts/hooks/pre-push` 那段 `# 中斷就停:<子命令>|<閘名>|<哪一支呼叫>` 清單加 `# 中斷就停:contract-diff|介面契約差異閘|推送前比介面契約 contract-diff`;同一段註解「11 道閘裡的 10 支 lumos 呼叫」改成 12 道、11 支;「擋下改成記下」那段註解的「全套測試之前的 11 道閘」改成 12 道。`t_prepush_interrupt_stops_every_gate` 照清單逐行驗、要求清單筆數等於 `pp_stop_if_signaled` 呼叫行數;它的假 lumos 目前只補了秘密掃描的註冊字樣(常數 `_SS_PPC_REG`)。`add_parser("contract-diff"` 的註冊字樣另開一個測試常數 `_CD_PPC_REG`(放在 `_SS_PPC_REG` 旁邊),**不併進 `_SS_PPC_REG`**——`_ss_ppc_repo` 有 8 個呼叫端(含 `reg=False` 的「太舊」提醒測試)會被連帶改變;由要它的兩支測試自己把它接到假 lumos 尾端:`t_prepush_interrupt_stops_every_gate`(它用 `_ppc_repo()`、自己接 `_SS_PPC_REG` 那一行一起接),與 `gates` 元組加 `("contract-diff", {"FAKE_RCS": "contract-diff:1"})` 的 `t_prepush_next_step_is_the_call_the_gate_ran`(在 `_ss_ppc_repo()` 之後接);不接那一支就不會被叫到。
2. **`_KNOWN_GATES`**:加 `contract-diff`(秘密掃描那一行的下面,附一行註解指到這份計劃)。
3. **`_GOV_LOCAL_PAIRS`**:加 `("contract-diff", "skipped")`、`("contract-diff", "passed")`;寫入點寫成字面,`t_gov_split_pairs_drift` 照字面找。
4. **指令登記**:`add_parser("contract-diff", …)`、主程式的分派、指令說明表 `HELP_WHEN` 加一筆「什麼時候用」。
5. **頂層指令數**:106 → 107。現在寫死 106 的活文件是 `ARCHITECTURE.md` 三處與 `skills/lumos-project-notes/reference.md` 兩處(`t_docs_command_count` 掃全部活文件);`reference.md` 的子命令全覽那一句在 `secret-scan` 旁補 `contract-diff`。
6. **指令總目錄**:`skills/lumos-project-notes/commands/INDEX.md` 現在 4498 字、上限 4500(`t_command_index_complete`)。**只在 06 子檔加列,總目錄那一列不加**;守衛掃全部子檔找「`lumos contract-diff`」,06 子檔有就過。
7. **[[Systems/bound-tests-gate]]**:中斷那條 WHY 的「八道閘」(rc1 擋、其他非零放行、先過 `pp_stop_if_signaled` 的那幾道)改成九道並列進 contract-diff;「擋下改成記下」那條 WHY 的「全套測試之前的 11 道閘」改成 12 道並列名;補排序與 CI 裝 oasdiff 各一句。用 `lumos summary-line` 改,不手改。
8. **csharp-idioms 技能文件**:`skills/csharp-idioms/SKILL.md` 那張「外洩的路 | 誰顧 | 機器還是人」表**不加列**(介面相容不是外洩);只在開頭〈參考檔〉那一句的型錄說明補半句「與〈介面契約差異閘〉的採用說明」。`checks-catalog.md` 新的一節〈介面契約差異閘〉(範圍 8),[[Systems/csharp規則包]] 的 `responsibility` 跟著補這一節的名字(用 `lumos set`)。
9. **CI 的兩支守衛**:`scripts/test_lumos.py` 的 `_CI_TEST_TOOL_STEPS` 從四支加成五支(加「裝釘版本的 oasdiff」),`t_ci_yml_test_tools_in_sync` 就會要求 prep 有同名一步、帶 `if`、排在文件子集之前、跟 shards 逐字相同;`t_ci_yml_release_downloads_authenticated` 的前置「真 ci.yml 有 6 個用 gh release download 的步驟」改成 8 個,說明字裡的「prep、shards 各三支」改成各四支;兩支守衛的說明字與前置訊息裡的「四支」改成五支;`.github/workflows/ci.yml` prep 那段註解「下面四步」改成五步。
10. **放行分桶**:範圍 5〈放行檔的每一個讀寫點〉那張清單,含 `scripts/test_lumos.py` 的兩處。
11. **真工具的測試寫法**:照秘密掃描現行做法——整支都要真 oasdiff 的(S30、S31、S35、S40 的真工具那幾列)在沒裝時 `raise _SrcOnly(_CD_NO_REAL)`(`_CD_NO_REAL` 照 `_SS_NO_REAL` 寫一句「這台機器沒裝 oasdiff(1.43.0 以上),要真工具的這一段沒驗到」),runner 記成跳過;一半假工具一半真工具的(S34)先跑假工具那一半、真工具那一半沒裝時印 `⚠ {_CD_NO_REAL}`。跳過會被全套的跳過數上限 `EXPECTED_SKIP_MAX`(預設 0)判紅,所以 CI 一定要裝(第 9 項);本機沒裝 oasdiff 跑全套也會因跳過數超標而紅,跟秘密掃描對 gitleaks 一樣。
12. **簽過名的檔**:`scripts/hooks/pre-push` 與 `scripts/test_lumos.py` 改了要 `lumos anchor approve`(使用者簽);改掛鉤時測試子集加讀掛鉤原文的那幾支(`-k prepush`、`-k t_lumos_content_diffs`)。
13. **06 指令頁的家**:[[Systems/每輪修補差異派工]] 的 `about_code` 已列 `06-代碼審與推送.md`,加那一列要寫回那一篇。

## 重用

**不抽共用骨架**(設計審第 2 輪換形狀):推送前叫外部工具的閘現在只有秘密掃描與這道兩道,第二次使用就抽,第 2 輪六條發現(H1、I1、H2、E2、U5、C5)全出在抽出來的接縫上——秘密掃描的設定先驗 `budget_sec` 再看 `gate`、這道閘要反過來,例外類別的父子方向、既有測試替換模組全域名字的縫都要另外顧。改成這道閘直接叫秘密掃描既有、已經夠通用的函式,接它們丟的 `_SsNotScanned`、`_SsUnchecked`;只有設定讀法與三版合併各閘一支,因為兩道閘的鍵與驗證順序不同。這不算第二套做法:判定、記帳、時間預算、開程序、狀態檔都是同一批函式,自己寫的只有讀自己那一段設定。第三道同形狀的推送前閘出現時才抽(下一行)。

REVISIT:2027-06-30 在 `scripts/lumos` 搜 `_ss_spawn_wait(` 與 `_ss_state_save(` 的呼叫點,數它們分屬幾道推送前閘;到第三道就把「抽成中性前綴的共用骨架」攤給使用者裁,並把這份計劃〈審計修正紀錄〉r2 那一行列的六條接縫逐條寫進新計劃;還是兩道就把日期往後推兩季。

| 既有函式 | 怎麼用 |
|---|---|
| `_gate_event_or_warn`、`_out_clean`、`_say_block`、`_lint_waive_cmd`、`_lint_waivers_load`、`_lint_waiver_ai_unacked`、`_semver_parse`、`_lens_range_ok`、`_lens_full_sha`、`_lens_git`、`_anchor_repo_root`、`_push_mainlines`、`_push_range_start`、`_push_rev`、`_levenshtein_le1`、`_residual_blob_at`(讀設定檔,`timeout=20`)、`_LINT_NEW_MODE_RANK`、`_VAULT_SAFE_FILE_MAX`、`_PUSH_START_UNKNOWN`、`_EMPTY_TREE_SHA` | 原樣叫 |
| `_lint_spawn`、`_lint_wt_begin`(中止句子參數)、`_lint_wt_end`、`_lint_wait`、`_lint_wt_resolve_tool` | 原樣叫。找工具就是 `_lint_wt_resolve_tool`,不另寫 |
| `_ls_tree_items`、`_nodehome_cat_sizes`、`_nodehome_cat_blobs_capped` | 原樣叫,每次傳什麼上限照範圍 3〈取檔〉逐個寫的 |
| 秘密掃描的 `_SsNotScanned`、`_SsUnchecked`、`_ss_spawn_wait`、`_ss_tool_rc`、`_ss_read_text`、`_ss_state_load`、`_ss_state_save`、`_ss_spent`、`_ss_late`、`_ss_secs`、`_ss_git_each`、`_ss_swapped`、`_ss_say`、`_ss_say_head`、`_SS_RSS_MAX`、`_SS_REPORT_MAX`、`_SS_READ_TOTAL`、`_SS_ERR_READ_MAX`、`_SS_LIST_MAX`、`_SS_VERSION_TIMEOUT` | 原樣叫,接它們丟的那兩個例外類別;這批函式寫死的只有秘密掃描自己的常數,讀過每一支的本體確認不帶 gitleaks 或 `secret_scan` 字樣 |
| `_ss_cfg_parse`、`_ss_cfg_hint`、`_ss_cfg_at`、`_ss_settings`、`_ss_tool_version`、`_ss_not_scanned`、`_ss_unchecked`、`_ss_say_skip_env`、`_ss_say_exits`、`_ss_record`、`_ss_record_unchecked`、`_ss_record_passed`、`_ss_ai_note` | 不叫:都寫死了 `secret_scan`、gitleaks、閘名 `secret-scan` 或秘密掃描的訊息字樣(誤叫 `_ss_record*` 會把帳記到秘密掃描名下)。這道閘照同樣的結構另寫 `_cd_` 開頭的同名一支(設定見範圍 2、問版本見範圍 4、`_cd_ai_note` 見範圍 5);進本機帳的兩種(`skipped`、`passed`)寫入點照舊寫成字面 |
| 放行檔的分桶與讀寫點 | 範圍 5 那張清單 |
| `cmd_lint_waive` 記 scope 那一段 | 多一類 `contract:`(範圍 5) |
| `_rg_fork_point` | 不用:推送模式下它把「已在主線上」「沒有可比的主線」「git 查詢失敗」三種都回 None,這裡要分開判(範圍 3〈舊版取法〉) |
| `_pitfalls_pushed_mainline` | 不用:它把 tag 一律當主線,跟這裡推 tag 的走法相反(範圍 3) |
| `_residual_blob_at` 讀文件 | 不用:它一次讀一支、整檔讀進記憶體、不回物件編號也沒有大小上限;只拿來讀設定檔(限制㉑) |
| `_choice_sg_version`(選擇點掃描自己問版本那一套) | 這一版不收,見〈不做〉 |
| `_ss_scope`、`_ss_count`、秘密掃描的指紋與補掃 | 不用:這道閘比的是兩個版本的單一檔,不是一串提交 |

## 每樣接在哪一道

| 入口 | 跑不跑 |
|---|---|
| 推送前:推分支、推 tag | 跑,逐 ref 一次;叫工具的時間整次推送共用 |
| 推送前:刪除遠端 ref | 不跑 |
| 線上檢查(CI)的閘 | 不跑(〈不做〉);CI 只裝 oasdiff 給測試用(範圍 9) |
| 回合結束、提交前 | 不跑 |
| 手動 | 跑;沒開印一行 |

## 結果種類

一次呼叫只會落在下面一種;閘開著、沒被略過的那幾種各記一筆帳。另外推送前模式在「放寬延後」時多記一筆 `relax-deferred`(版控帳),不影響結果是哪一種。

| 結果 | 什麼時候 | 離開碼 | 擋不擋 | 帳(種類、哪一本) |
|---|---|---|---|---|
| 乾淨 | 比完,沒有沒放行的 ERR(只有 WARN 也算,WARN 照印) | 0 | 不擋 | `passed`(why `clean`),本機帳 |
| 有破壞 | 至少一支有沒放行的 ERR 或文件被刪;**同一次另有幾支沒比到或工具沒裝也算這一種**,沒比到的支數記 `extra.not_compared`、訊息另列那幾支 | 1 | 擋 | `blocked`,版控帳 |
| 沒比到 | 沒有破壞,而至少一支證明不了比完(〈沒裝、沒比到時怎麼講〉列的各種);取檔第 1、2 步與算基準時判出的不管工具在不在,同一次另有工具沒裝也算這一種 | 1 | 擋 | `not-scanned`,版控帳 |
| 只提醒 | `gate` 是 `warn`,而結果本來是有破壞或沒比到 | 0 | 不擋,以「提醒:」印 | `warned`,版控帳 |
| 沒檢查 | 沒有破壞也沒有沒比到的文件,而 oasdiff 沒裝或太舊;或還不知道閘開沒開時 lumos 自己出錯 | 3 | 不擋 | `skipped`,本機帳 |
| 關掉 | 閘開著而設了 `LUMOS_SKIP_CONTRACT_DIFF=1` | 0 | 不擋 | `skipped-env`,版控帳 |
| 沒開 | 三版都沒開 | 0 | 不擋;推送前只在有近名提醒時印那一行,否則不印 | 不記 |
| 不比:已在主線上 | 舊版取法 a | 0 | 不擋,印一行 | `passed`(why `on-mainline`),本機帳 |
| 不比:沒有基準 | 舊版取法 c、遠端舊值全零、而且版本庫不是淺層 | 0 | 不擋,印一行 | `passed`(why `no-base`),本機帳 |
| 不比:沒有要比的 | 每支文件不是兩版物件編號相同、就是新加的、就是兩版都沒有而只有基準那一版列它;沒有被刪的 | 0 | 不擋,印一行(有新加的就點名) | `passed`(why `nothing-to-compare`),本機帳 |
| 用法錯 | 參數形狀不對;手動模式起點或終點解不出提交;`--push-state` 單獨給 | 2 | 掛鉤當沒檢查放行 | 不記 |
| 被訊號中止 | 比對中收到 SIGTERM 或 SIGHUP | 128 加訊號編號 | 掛鉤整支停下 | 不記(收尾只收工具與暫存) |

彙總的優先序寫死:有破壞 > 沒比到 > 沒檢查 > 乾淨(編排者定,待使用者複核)。部分文件新加、部分有比的那一次,照有比的那幾支判;新加的那幾支在輸出裡各印一行。

## 沒裝、沒比到時怎麼講

| 情形 | 判成 | 擋不擋 |
|---|---|---|
| oasdiff 沒裝、解出來在專案裡、PATH 先碰到空項或相對項 | 沒檢查,印一行怎麼裝(不自動安裝) | 不擋,記本機帳 |
| 版本讀不出、低於 1.43.0、問版本連兩次逾時 | 沒檢查,印讀到的版本與最低要求 | 不擋,記本機帳 |
| 離開碼 123(外部參照)、100、101、102、107、其他、開不起來、參數太長、記憶體超過、被訊號結束、逾時 | 沒比到,印離開碼與意思 | 擋(`warn` 只提醒) |
| 共用預算用完(這個 ref 裡用完,或同一次推送前面已經用完) | 沒比到,印用了幾秒、上限幾秒與怎麼調 | 同上 |
| 輸出不是陣列、缺欄位、等級不認得(含 `level` 是布林)、輸出超過讀取上限、離開碼與內容對不上 | 沒比到 | 同上 |
| 不是 OpenAPI 3(含 Swagger 2.0、`{}`、非 OpenAPI 的 JSON、非 UTF-8、YAML 認不出) | 沒比到,點名那支文件與哪一版 | 同上 |
| 某一版是符號連結、子模組或目錄 | 沒比到,點名種類 | 同上 |
| 設定讀不懂(被推那一版,其餘都沒開) | 沒比到,指名被推那一版 | 同上 |
| 被推那一版列的文件兩版都沒有、git 列不出或讀不出、超過讀取上限 | 沒比到,點名那支文件 | 同上 |
| 沒有可比的主線(含推主線)而遠端舊值本機找不到;算分岔點時 git 查詢失敗;淺層而算不出分岔點 | 沒比到,第一種叫人先 `git fetch`、淺層叫人 `git fetch --unshallow` | 同上 |
| lumos 自己出錯,已知閘開著 | 沒比到,印例外類別名 | 同上 |
| lumos 自己出錯,還不知道閘開沒開 | 沒檢查 | 不擋 |
| 沒有基準、已在主線上、新加的文件、兩版相同、只有基準那一版列而兩版都沒有 | 不比,印一行(最後一種不印) | 不擋;記本機帳 `passed`(why 見〈結果種類〉) |
| 只有 WARN | 乾淨,WARN 照印 | 不擋 |

同一次落在兩列以上(例:一支是符號連結、另一支要叫工具而 oasdiff 沒裝)時照〈結果種類〉的優先序判,不看列的先後。「沒比到」擋的理由跟秘密掃描相同:證明不了比完,放過等於整道無聲失效。「沒檢查」不擋:沒裝是機器的狀態,使用者的規矩是工具由人決定裝不裝。

## 照實講的限制

這道閘說「乾淨」只代表:oasdiff 的預設規則在設定列的 OpenAPI 3 文件的兩個已提交版本之間,沒有報出沒放行的 ERR。

- ① **程式改了、文件沒跟著重產或沒提交**,閘看不出來。閘不替專案建置(建置要 .NET SDK、要跑啟動碼,推送前跑太慢、會失敗的原因太多)。

REVISIT:2027-03-31 在第一個開了這道閘的專案翻主線最近 30 筆改到控制器或 DTO 的提交,數有幾筆沒有同時改到設定列的文件;有 1 筆以上就把「改到 C# 端點檔而文件沒變時印一行提醒」攤給使用者裁,沒有就把這一條結掉。

- ② **只看形狀看不到語意**:單位從元改成分、欄位意思改了、行為改了,文件形狀不變,閘不講話。

REVISIT:2027-03-31 問使用者這段期間有沒有呼叫端因為「文件沒變、意思變了」而壞掉;有就把「改動帶語意標記時要求在計劃寫理由」攤給使用者裁,沒有就把這一條結掉。

- ③ **oasdiff 官方列的已知限制**:不檢查以 content 取代 schema 的請求參數、callback、回應標頭物件的屬性;OpenAPI 3.1 的 unevaluatedProperties 與 patternProperties 有差異(調研〈服務契約〉)。

REVISIT:2027-03-31 讀 oasdiff 最新版 README 的 Known Limitations,跟這一條對;有變就改這一條與採用說明,沒變就把日期往後推一季並記一筆確認。

- ④ **.NET 建置時產文件會執行應用程式啟動碼**,啟動時要連資料庫或讀外部設定的專案產不出文件,只能先改啟動碼(例:設計期跳過連線),閘本身管不到。

REVISIT:2027-01-31 第一個接入的 C# 專案照採用說明產一次文件,記下啟動碼要不要改、改了什麼;要改就把做法補進採用說明,不用改就把這一條結掉。

- ⑤ **Homebrew 的 dotnet@9 缺 ASP.NET 共用框架的 dll**,建置時產文件會失敗(離開碼 140)。這是專案端的環境,閘不管;採用說明寫明換官方安裝的執行環境。

REVISIT:2027-01-31 在本機 `brew info dotnet@9` 看版本有沒有比 9.0.117 新,新的話照調研 E2 重跑一次建置時產文件;不再失敗就把這一條與採用說明那一句拿掉。

- ⑥ **用外部參照拆檔的專案這一版用不了這道閘**:有外部參照的文件工具回 123、一律沒比到;只能改成產單檔,或那個專案不開。
- ⑦ **主線上本來就有的破壞看不到**:比的是分岔點到這一次,分岔點之前已經上主線的改動不在範圍內;用環境變數略過推上主線的破壞,之後的推送也不會再報。遠端的推送網址跟抓取網址指到不同倉庫時,主線候選是抓取那邊的,被推那一筆剛好在它上面就判已在主線上、不比(範圍 3〈舊版取法〉第 0 步)。只有主線候選或遠端舊值那一版列的文件(別版的清單),在這條分支被刪或新加都不比、不印(範圍 2)。
- ⑧ **推非主線分支時,文件在分支上被破壞、又在同一條分支改回來**,這一次推送照最後那一版比,看不到中間那一版(只比兩個端點)。
- ⑨ **線上檢查不跑,本機掛鉤不是權威的一道**:業界把介面破壞檢查放在 PR 的 CI(oasdiff 官方 Action、buf breaking),本機掛鉤只是更早的回饋;這個工具鏈照既有做法放推送前,而且使用者對目標公司的 CI 沒有權限。用 `--no-verify` 推、機器沒裝掛鉤或沒裝工具(無聲不檢查,限制⑲),就沒有人補抓。採用說明寫明:專案有 CI 權限時,另外在 PR 上跑 oasdiff 官方 Action。
- ⑩ 實測只在一台 macOS、oasdiff v1.43.0 跑過;只有同一家模型起草與實跑。
- ⑪ **放行指紋含工具的英文說明句**:oasdiff 升版改了說明字樣,同一筆破壞的指紋就變,舊放行失效、要重放一次(方向是多擋,不會少擋)。**工具升版改了輸出格式、欄位或等級數字** → 判讀不懂 → 沒比到 → 每個開了閘的專案每次推送都擋,只剩單次略過與 `warn`;這個方向是多擋。CI 裝的是釘死的 1.43.0、真工具的測試在 CI 會跑(範圍 9),所以釘的版本一改,格式變了會先在 CI 紅;但使用者機器自己升版不會經過 CI。

REVISIT:2027-03-31 拿 oasdiff 最新版對 S30 那八組文件各跑一次,比 `text` 欄與欄位跟 1.43.0 有沒有改;有改就把「升版時印一行提醒舊放行可能失效」或改用工具的 `fingerprint` 欄攤給使用者裁,沒改就把日期往後推一季並記一筆確認。

- ⑫ **只認 OpenAPI 3**:Swagger 2.0、YAML 寫法判不出(鍵帶引號、多文件等,範圍 3〈取檔〉第 7 步)都判沒比到;頂層有一行 `openapi: 3.x` 而其餘不是 OpenAPI 的檔會交給工具,工具回 `[]` 時判乾淨。`specs` 列到一支存在、從沒改過的非 OpenAPI 檔(例 `appsettings.json`)時,兩版編號相同不讀,要等它第一次被改才會判沒比到。
- ⑬ **放行綁指紋、不綁版本**(沿用新增告警閘的既有性質,`cmd_lint_waive` 寫明「放行綁指紋不綁版本」):欄位刪掉 → 放行 → 補回 → 之後再刪,指紋相同、不再報;文件放行刪除後重建再刪,同樣不再報;`gate` 關掉再開,放行檔原封不動照樣有效。

REVISIT:2027-03-31 到第一個開了這道閘的專案數 `.lumos/lint-waivers.json` 裡 `contract:` 開頭的條目數;超過 20 條,就把「放行記下當時基準、文件再改時要重放」攤給使用者裁;沒超過就把日期往後推一季並記一筆確認。
- ⑭ **破壞筆數上千時逐筆放行不可行**:清單一次只列 20 筆(設計審第 1 輪實測 5000 個端點全刪是 5000 筆、1.36 MB 輸出、0.19 秒;2000 筆要約 100 輪放行加重推)。換 base path 或整批改版時的出路只有這一次整道略過,或先把 `gate` 設成 `warn`(要上主線才算數)。
- ⑮ **基準那一版本身比不了時,這條分支每一次推送都被擋,直到合進主線**:基準是壞掉的 YAML(工具回 102),或基準還是 Swagger 2.0、這條分支照採用說明改產 OpenAPI 3(認不過)→ 沒比到;基準是分岔點,所以不只遷移那一次,同一條分支之後每次推送都一樣。出路只有每次整道略過(留帳)或先把 `gate` 設成 `warn`(要上主線才算數)。
- ⑯ **改名搬家**:舊路徑判被刪(擋、可放行)、新路徑判新加的(不比);搬家同時改壞內容這道閘看不到,放行刪除那一筆時訊息有一句提醒。
- ⑰ **「沒有基準」分不出幾種情形**:舊值全零而 `_push_range_start` 回空樹時,遠端真的沒有主線、本機沒抓到遠端主線(`--single-branch`、剛 `git remote add`)、`git merge-base --all` 跑得起來卻回非零(git 出錯)三種,既有函式都回同一個值,這道閘都判「沒有基準」放行、記一筆 `passed`(why `no-base`)、印一行;只有淺層那一種另外判出來、判沒比到。這一版不新寫算法分它們。
- ⑱ **局部複製(partial clone)時會連線**:實測 E6,`git cat-file --batch-check` 與 `--batch` 遇到本機沒有的檔案物件會自己去遠端抓;這道閘問大小、讀內容都走這兩種,所以在局部複製裡比一次會讓 git 連遠端(lumos 與 oasdiff 自己不連)。只有兩版編號不同的文件會走到這一步(要人裁第 22 項)。這兩支是 `subprocess.run` 帶逾時,逾時只殺直接的 git 子程序、不殺它衍生的 `git fetch`,那個抓取可能在背景跑完並寫進 `.git/objects`(只多寫物件,不影響判定)。
- ⑲ **四條無聲放行只在本機看得到或完全不留帳**:①這台機器沒裝 oasdiff(或太舊)→ 沒檢查、記本機帳 `skipped`;②「沒有基準」(限制⑰)→ 記本機帳 `passed`;③消費專案的 lumos 更新了而掛鉤沒更新,掛鉤不叫這道閘、什麼帳都不記;④掛鉤與 lumos 的參數對不上(例:舊 lumos 有這支指令卻不認 `--push-state`)時 lumos 回 2(用法錯),掛鉤印一行沒檢查就放行,兩本帳都不記(2026-12-20 起推送掛鉤一開始先對版本,lumos 太舊就整次擋下,不會走到這個退路,見 [[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]])。本機帳不進版控,CI 也不跑這道閘,別台機器與事後翻版控帳都看不到。秘密掃描同樣四條,doctor 與 `lumos enforcement` 對它也沒有「閘開著而找不到工具」或「掛鉤裡有沒有這一段」的提醒(2026-12-11 讀 `scripts/lumos`,`_lint_wt_resolve_tool` 只有閘本身與 ast-grep 那道在叫),所以沒有可照搬的。

REVISIT:2027-03-31 在使用者推送那個開了這道閘的專案的每台機器各做三件事:`command -v oasdiff`;翻 `docs/.governance-local.jsonl` 數閘名 `contract-diff`、種類 `skipped` 的筆數與 `why` 是 `no-base` 的 `passed` 筆數;`grep -c contract-diff <core.hooksPath 指的資料夾>/pre-push`;`lumos contract-diff --help` 有沒有 `--push-state`。任一台找不到工具、`skipped` 大於 0、掛鉤數到 0 或沒有 `--push-state`,就把「閘開著而這台機器找不到工具時 doctor 印一行」攤給使用者裁(同時套到秘密掃描);都沒有就把日期往後推一季並記一筆確認。

- ⑳ **舊版 lumos 的 `lint-waive --ack --all` 會把 `contract:` 條目當新增告警一起標成看過**(推廣期間就會發生,不只在回退),標過就收不回,「AI 放的、還沒人看過」那一類就少數。

REVISIT:2027-03-31 在第一個開了這道閘的專案跑 `lumos lint-waive --list`,把介面契約那一類「AI 放的、還沒人看過」的條數,跟 `.lumos/lint-waivers.json` 裡 `contract:` 開頭、記成 AI 放的條目逐一對;有被標成看過、卻沒有人逐筆 `--ack` 紀錄的,就把「`contract:` 條目用另一個看過欄位」攤給使用者裁;沒有就把日期往後推一季並記一筆確認。

- ㉑ **資源的三個角落**:狀態檔寫不進去(碟滿)時整次推送的合計上限失效,每個 ref 各自最多 `budget_sec`;設定檔經 `_residual_blob_at` 整檔讀、沒有大小上限,每個 ref 讀最多 8 版(沒開這道閘的專案也讀,秘密掃描同樣),要靠專案自己提交一支巨大的 `.lumos/config.json` 才會出事,不在威脅模型裡(單人、不防刻意繞過),這一版不處理;被 SIGKILL 或斷電、或在 `_lint_wt_begin` 之後到資料夾登記進 `work` 欄之前那一小段收到 SIGTERM(跟 `_ss_scan` 同一個空窗)時,暫存資料夾(系統暫存區、`lumos-contract-diff-` 開頭,每次最多約 135 MB:兩版文件各 2 MiB、工具的標準輸出與錯誤輸出各 64 MiB 多一點;逐支覆蓋,見範圍 3)留著,沒有人清。

REVISIT:2027-03-31 在使用者推送用的機器列系統暫存區裡 `lumos-contract-diff-` 開頭的資料夾;有殘留就把「開始前清掉自己留下的舊資料夾」攤給使用者裁,沒有就把這一句結掉。

## 自建的機制

| 自建的 | 不加它的最小解 | 為什麼不夠 |
|---|---|---|
| 從 git 物件取兩版進暫存 | 直接給 oasdiff `origin/main:openapi.json` 這種 git 寫法(調研說它支援;官方 GitHub Action 也這樣用) | 工具自己解 git 寫法時,lumos 分不出「那一版沒有這支檔」與「git 壞了」,新加、刪除、讀不出三種要不同判法;也要讓工具在專案目錄裡跑,會讀到專案的 `.oasdiff.*`(實測 E4 會讀);`--allow-external-refs=false` 在 git 寫法的輸入上曾經沒生效(GHSA-2jcc-mxv7-p3f9,〈依據來源〉) |
| 離開碼與輸出內容互相核對 | 只看離開碼 | 實測 E4:不帶 `--fail-on` 時有破壞也回 0;設定檔能改格式與門檻;秘密掃描的教訓是工具升版改輸出時只看離開碼會整道無聲變乾淨 |
| 工作目錄在暫存、`--config` 空檔、拿掉 `OASDIFF_` 變數 | 只把工作目錄移到暫存 | 實測 E4:工具除了讀目前目錄,還吃 `OASDIFF_CONFIG`;設定檔能改格式、門檻、忽略清單、打開上傳。空的 `--config` 把自動查找整層蓋掉,環境變數那條另外拿掉 |
| 認 OpenAPI 3(JSON 解頂層、YAML 比行首) | 交給工具,靠離開碼與內容核對 | 實測 E6:Swagger 2.0、`{}`、非 OpenAPI 的 JSON 工具都回 `[]`、離開碼 0,核對抓不到,會判乾淨 |
| 放行指紋另算、含說明句 | 用工具的 `fingerprint` 欄 | 工具指紋怎麼算、跨版本穩不穩沒查證;只用四欄時同端點同規則的兩個欄位共用一個指紋 |
| `specs` 分自己的清單(被推與基準兩版,四格照判)與別版的清單(兩版都有才比) | 只讀被推那一版;或只讀被推與基準兩版 | 前者同一筆提交把文件改壞又從清單拿掉就放行;後者主線開閘而分支在開閘前切出時清單是空的、`gate` 卻是 `block`,改壞主線管著的文件照放行(第 2 輪 C2);三版聯集照四格判則有 Z1、B5 兩個無法放行的誤擋(範圍 2) |
| 設定讀法 `_cd_cfg_parse`、三版合併 `_cd_settings` 自己寫一支 | 抽共用骨架讓兩道閘共用 | 第 2 輪六條發現都出在抽出來的接縫;兩道閘的鍵與驗證順序不同,共用一支要加參數與回呼才放得下兩邊(〈重用〉) |
| `contract_diff.budget_sec` 與 `--push-state`(整次推送共用預算) | 每支文件 20 秒常數、不共用 | 最壞是 ref 數乘文件數乘 20 秒、沒有總上限;秘密掃描已否決「每個 ref 各自計時」 |
| `extra.not_compared` | 有破壞時不記沒比到 | 一支有破壞、一支沒比到時記 `blocked`,不記這一欄就看不出那一次其實還有沒比到的文件 |
| 放行多一桶 `contract:` | 混進新增告警那一桶 | 混了會讓新增告警的放行條數與「AI 放的還沒人看過」數錯,`--ack --all` 也會一起標掉 |

## 不做

- **事件格式(AsyncAPI)**:實跑證明 asyncapi diff 擋不住 payload 破壞(調研 E3)。;**gRPC(buf breaking)**:列後續,離開碼官方頁沒寫,要先實測。;**消費端契約測試(Pact)**:選配,不進閘。
- **替專案產文件、跑建置**;不檢查文件跟程式一致。;**線上檢查的閘**:提交已在遠端;CI 只為了測試裝 oasdiff(範圍 9),不跑這道閘。
- 不吃專案自己的 oasdiff 設定、`--err-ignore` 檔或改等級的旗標;調研〈四個機制〉原寫「例外走 `--err-ignore` 檔且該檔進圖譜審」,編排者 2026-12-11 改定走 `lint-waive`,不另開放行檔。
- 不用 oasdiff 自己的 git 版本輸入(`<rev>:<路徑>`),一律自己把兩版取到暫存再給檔案路徑(〈自建的機制〉第一列)。;lumos 自己不掃 `$ref`,外部參照全交給工具的 `--allow-external-refs=false` 判。
- 不收問版本的另一套 `_choice_sg_version`(選擇點掃描用,讀不到回空字串):它走 `_choice_sg_run`、沒有最低版本與重試,跟這裡要的「讀不出就沒檢查」語意不同;這一版照秘密掃描那一套的讀法另寫一支,收不收那一套等選擇點掃描下次改版再說。
- 不抽推送前閘的共用骨架(〈重用〉);不擴度量文法(RETIRE-IF 寫不進的改人裁)。
- 不自動安裝 oasdiff、不替專案開這道閘、不替工具鏈自己這個 repo 開。;不比多檔文件、不比遠端網址上的文件、不比 Swagger 2.0。;不做多語系訊息、不防 AI 刻意繞過。

## 實務隱患

- 已排除:金流:只比兩支文字檔的形狀,不碰付款或金額。
- **個資**:不碰。文件是介面說明,不含使用者資料;印出的只有規則代號、方法、API 路徑與工具的說明句。
- **對外送出**:lumos 自己不連網。oasdiff 有兩條會連外的路:①`--open` 會把比對內容加密上傳到 oasdiff.com(help 原文,實測 E4 讀到),閘絕不帶這個旗標,而且一律帶 `--config` 空檔、拿掉 `OASDIFF_` 變數,擋住 repo 或機器的設定檔裡寫 `open: true`(S34);②網址參照會讓工具連網(實測 E6 不帶旗標時連過去),閘一律帶 `--allow-external-refs=false`,實測帶了之後連線數 0(S40)。另外局部複製的版本庫裡,git 讀缺的物件會自己連遠端(限制⑱)。
- **不可逆**:這份自己寫的只有暫存資料夾(跑完刪)、兩本既有治理帳、這次推送的狀態檔(在掛鉤的暫存資料夾裡)與放行檔。它防的事(破壞性改動上遠端)本身可以再改回來,但呼叫端可能已照新版部署。
- **守衛面**:被掃的 repo 可以放一支 `.oasdiff.*` 改掉工具的格式、門檻與忽略清單(實測 E4),等於第二條不留理由的放行路;範圍 4 的三樣隔離擋住它(S33、S35)。另外動到推送前掛鉤與 CI;沒開這道閘的專案判定與輸出不變(S27);每個 ref 多啟動一次 lumos,時間寫進 [[Systems/contract-diff]](範圍 1〈時間預算〉)。
- **誤擋**:功能分支上刻意改契約、還在開發中的推送也會被擋,每次都要放行或用環境變數;放行之後同一指紋不再報。整個專案嫌吵就把 `gate` 設成 `warn`(要上主線才算數,在途分支要先併入主線的設定,〈回退〉)。
- **假安心**:見〈照實講的限制〉;擋下與乾淨的訊息都不說「契約沒問題」,只說「oasdiff 沒報出沒放行的破壞」。
- **工具升版**:規則代號改名,指紋跟著變、舊放行要重放;輸出欄位改名 → 讀不懂 → 沒比到 → 擋,不會無聲放行(限制⑪)。真工具的測試在 CI 裝釘版本跑(範圍 9)。
- **新舊版本混用**:掛鉤先找指令註冊字樣,舊 lumos 不叫;只有被推那一版的設定有 `"contract_diff"` 才提醒一行。反方向見限制⑲。(2026-12-20 起推送掛鉤一開始先對版本,lumos 太舊就整次擋下,不會走到這個退路,見 [[Projects/拆掉推送掛鉤配舊版lumos的相容_計劃]])
- **併發**:每次呼叫自己的暫存資料夾;狀態檔只活在這次推送的掛鉤暫存資料夾裡、跟秘密掃描那支分開;放行檔與治理帳寫入沿用既有函式。
- **資源釋放**:工具的程序群組與暫存資料夾登記進既有登記表(資料夾在 `work` 欄),正常、例外、Ctrl-C、SIGTERM、SIGHUP 都收(S25、S50);SIGKILL 收不到。
- **大文件與時間**:有改動而超過 2 MiB 的文件判沒比到,沒改動的不受影響;叫工具的時間整次推送合計 `budget_sec`;叫工具之前的 git 查詢各帶上限,病態最壞見範圍 1〈時間預算〉。
- **掛鉤與測試總檔是簽過名的檔**:改了要 `lumos anchor approve`(使用者簽);改掛鉤時測試子集加讀原文的那幾支。;**放行連帶成本**:放行檔不是簿記檔,推送前才放行會讓已記的代碼審留痕失效。

## 舊否決比對

讀 `lumos rejections` 全部輸出(2026-12-11,823 行),用「oasdiff、OpenAPI、契約、第三方、推送前、起點、分岔、放行檔」比對概念:
- [[Projects/Android逐層診斷_計劃]] 否決過「做成 lumos 子指令」,理由之一是「Lumos 不執行第三方工具」。後端已由使用者另裁可用安全的第三方工具([[Projects/CSharp後端平移總路線_計劃]] 決策 d1),這份照「零依賴、子程序叫外部工具、沒裝講沒檢查」做,不衝突。
- [[Systems/room-guard]] 否決「跟範圍起點比(第二次推送就把自己分支上的版本當成已發布)」、[[Systems/test-guard]] 否決「照推送範圍的起點比(合主線後誤擋)」:這份推非主線時用分岔點,同方向。
- [[Projects/代碼審收尾順序_計劃]] 的 `[不選:]` 有「掛鉤另寫一份起點算法(推送閘接漂移檢查 r2 定下起點只算一處)」:這份不另寫,起點直接叫 `_push_range_start`。[[Projects/新分支首推會擋的閘改用真起點_計劃]] 的 `[不選:]` 否決的是另一件相近的事:「在掛鉤用『不在任何遠端分支上的最早提交』當起點」,理由是合過主線會多算、追蹤分支過期會少算;這份也不這樣做。
- [[Systems/pitfalls-lint-adapter]] 否決「乾淨通過寫進版控帳」:這份乾淨記本機帳,同方向。
- [[Systems/棧別提問表態閘]] 情境段放行那一條的 `[不選:]` 原文是「另起 code-loop situation-waive 指令與盲判標記檔(範圍 4 才有那套帳)」,選了沿用新增告警閘的 `lint-waive` 與放行檔:這份放行也走 `lint-waive`,同方向。
- [[Systems/secret-scan]] 否決「每個 ref 各自計時」:這份照它整次推送共用預算,同方向。沒找到否決「推送前比 OpenAPI」或「用 oasdiff」的紀錄。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 用 oasdiff 比破壞、`--fail-on ERR` 離開碼 1 | oasdiff 官方破壞性文件;調研 E1 實跑 | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/BREAKING-CHANGES.md |
| 離開碼 100 到 107、123 的意思;不認得的一律沒比到 | oasdiff 官方錯誤碼文件;未知旗標 100、輸入檔不存在 102、`--config` 不存在 107、外部參照被拒 123 | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/ERRORS.md;實測 2026-12-11:設計審第 1 輪折回時用 oasdiff 1.43.0 對自造小檔逐一跑(〈實測〉E6) |
| 一律帶 `--allow-external-refs=false`、123 判沒比到 | 帶旗標時檔案與網址參照都回 123、網址參照連線數 0;內部參照照常比 | 實測 2026-12-11:〈實測〉E6,本機監聽埠數連線 |
| 不用工具的 git 版本輸入、自己取兩版到暫存 | 這個旗標在 git 版本寫法(`rev:path`)的輸入上曾經沒生效:公告 GHSA-2jcc-mxv7-p3f9(CVE-2026-53508)影響 v1.13.2 到 v1.18.0,v1.18.1 修掉並新增離開碼 123;這道閘傳的是暫存裡的檔案路徑,最低版本 1.43.0 在修正版之後 | https://osv.dev/vulnerability/GHSA-2jcc-mxv7-p3f9 |
| 先認 OpenAPI 3 才叫工具 | oasdiff 文件以 OpenAPI 3 為對象;Swagger 2.0、`{}`、非 OpenAPI 的 JSON 實測都回 `[]`、離開碼 0 | https://github.com/oasdiff/oasdiff ;實測 2026-12-11〈實測〉E6 |
| 什麼算破壞照預設 | oasdiff 官方「什麼算破壞」 | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/WHAT-IS-BREAKING.md |
| 列舉可標成可成長 | oasdiff 官方 x-extensible-enum | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/EXTENSIBLE-ENUM.md |
| JSON 輸出、3.1 支援、已知限制 | oasdiff README | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/README.md |
| oasdiff 版本 v1.43.0;問版本用 `oasdiff --version` | GitHub 發行;輸出 `oasdiff version 1.43.0` | https://api.github.com/repos/oasdiff/oasdiff/releases/latest;實測 2026-12-11:編排者在本機跑 `oasdiff --version` |
| 業界的基準取法(對照用) | oasdiff 官方 GitHub Action 用目標分支最新一版當基準(`origin/<base_ref>:openapi.yaml` 對 `HEAD:openapi.yaml`);這份用分岔點,是沿用本專案 Room 守衛的既有決定 | https://github.com/oasdiff/oasdiff-action |
| 採用說明:建置時產文件、會跑啟動碼 | Microsoft Learn | https://learn.microsoft.com/en-us/aspnet/core/fundamentals/openapi/aspnetcore-openapi?view=aspnetcore-10.0 |
| 採用說明:Swashbuckle `swagger tofile` | Swashbuckle CLI 文件 | https://raw.githubusercontent.com/domaindrivendev/Swashbuckle.AspNetCore/master/docs/configure-and-customize-cli.md |
| 破壞性定義由服務自己明定;內部 API 可放寬 | Microsoft REST API 指引;Google AIP-180 | https://raw.githubusercontent.com/microsoft/api-guidelines/vNext/graph/Guidelines-deprecated.md 與 https://raw.githubusercontent.com/aip-dev/google.aip.dev/master/aip/general/0180.md |
| 事件格式不進閘 | AsyncAPI CLI diff 原始碼;調研 E3 實跑 | https://raw.githubusercontent.com/asyncapi/cli/master/src/apps/cli/commands/diff.ts |
| Pact 只當選配 | Pact 官方「不適合」情境 | https://docs.pact.io/getting_started/what_is_pact_good_for |
| 為什麼要有這道閘(動機,不是影響量測) | Serbout 與 Pautasso,ICWE 2024 | https://design.inf.usi.ch/sites/default/files/biblio/apiace-icwe2024.pdf |
| 一律帶 `--fail-on ERR`、離開碼與內容要對得上 | 不帶 `--fail-on` 時有破壞也回離開碼 0;`level` 是數字、3 是 error | 實測 2026-12-11:編排者用 oasdiff 1.43.0 對同一組文件分別帶與不帶 `--fail-on ERR` 跑,看離開碼與 JSON 輸出 |
| 工作目錄在暫存、`--config` 空檔、拿掉 `OASDIFF_` 變數;絕不帶 `--open` | 工具自動讀目前目錄的 `.oasdiff.*`;`--config` 蓋掉自動查找;help 列 `OASDIFF_CONFIG`;help 原文說它會把比對加密上傳到 oasdiff.com | 實測 2026-12-11:編排者在目前目錄放 `.oasdiff.yaml`(`fail-on: ERR`、`format: yaml`)不帶旗標跑,輸出變 YAML、離開碼 1;加 `--config <空檔>` 後回到離開碼 0、文字格式;實測 2026-12-11:編排者讀 oasdiff 1.43.0 的 `breaking --help` |
| 放行指紋含說明句、不用工具指紋 | 說明句含欄位名,能把同端點同規則的兩個欄位分開;工具 `fingerprint` 欄的算法與跨版本穩定性沒查證(編排者 2026-12-11 定,待使用者複核) | 實測 2026-12-11:編排者看 oasdiff 1.43.0 的 JSON 輸出,`text` 欄含欄位名、另有 `fingerprint` 短雜湊欄 |
| 推非主線用分岔點 | 本工具內部:Room 守衛與測試守衛的既有決策 | [[Systems/room-guard]]、[[Systems/test-guard]] |
| 舊版取法直接看 `_push_range_start` 的原始回傳值;淺層用 Room 守衛的問法 | `_rg_fork_point` 把三種情況收成 None;`_push_mainlines` 只跳過 `refs/heads/` 底下被推的那條;`_rg_precheck` 用 `rev-parse --is-shallow-repository` | `scripts/lumos` 的 `_push_range_start`、`_push_no_mainline`、`_push_pick_base`、`_push_mainlines`、`_rg_fork_point`、`_rg_precheck`(2026-12-11 讀程式) |
| 整次推送共用時間預算、叫工具之前的 git 查詢各帶上限 | 秘密掃描的既有決定(否決每個 ref 各自計時;當時的依據含 ggshield 推送前掛鉤限的是工作量) | [[Systems/secret-scan]] 的兩條 WHY;`scripts/lumos` 的 `_ss_scan`、`_ss_spent`、`_ss_state_load` |
| 讀檔先問模式與編號、再問大小、再批次讀 | 既有的 ls-tree 解析與帶上限批次讀法 | `scripts/lumos` 的 `_ls_tree_items`、`_nodehome_cat_sizes`、`_nodehome_cat_blobs_capped`、`_ss_read_blobs` |
| 判定順序、沒比到擋、沒檢查不擋、三版取最嚴、例外分階段、沒開時只印近名提醒;設定鍵名精確比對 | 本工具內部:秘密掃描的設計審三輪與現行程式;秘密掃描的既有做法 | [[Projects/秘密掃描與套件弱點接進推送前_計劃]];`scripts/lumos` 的 `cmd_secret_scan`、`_ss_main`、`_ss_settings`;`scripts/lumos` 的 `_ss_cfg_parse`、`_ss_cfg_hint` |
| 放行事件帶 scope | 既有三類前綴的寫法 | `scripts/lumos` 的 `cmd_lint_waive` |
| 放行走 `lint-waive`、分桶 | 本工具內部:新增告警閘與秘密掃描 | [[Systems/pitfalls-lint-adapter]] |
| CI 裝釘版本工具、真工具測試沒裝算跳過 | 秘密掃描上線時 CI 因跳過數不為零而紅過一次,之後加了 gitleaks 安裝步驟 | `.github/workflows/ci.yml` 裝 gitleaks 那兩步的註解;`scripts/test_lumos.py` 的 `_CI_TEST_TOOL_STEPS`、`_SS_NO_REAL` |
| 局部複製會連遠端抓物件 | 既有程式的說明與實測 | `scripts/lumos` 的 `_git_partial_clone`;實測 2026-12-11〈實測〉E6 |
| 兩個破壞性建議值 | 使用者 2026-12-11 說「先用你的建議」(編排者建議值,不是逐點裁定) | [[Projects/CSharp架構與流程補強_調研]]〈待使用者複核〉 |
| 不抽共用骨架、第三道才抽 | Fowler《Refactoring》的三次法則;Sandi Metz〈The Wrong Abstraction〉「重複比錯的抽象便宜得多」;Stack Overflow Blog 同主題文章;本計劃第 2 輪六條發現都在抽出來的接縫 | https://en.wikipedia.org/wiki/Rule_of_three_(computer_programming) ;https://stackoverflow.blog/2026/11/05/don-t-build-the-reusable-component-yet/ |
| 放推送前、本機掛鉤不算權威,有 CI 權限另跑官方 Action | 業界把介面破壞檢查放在 PR 的 CI:oasdiff 官方 Action;buf breaking 文件把 CI 列為跑法之一、範例比主線 | https://github.com/oasdiff/oasdiff-action ;https://buf.build/docs/breaking/ |
| `operation`、`path` 選填,缺欄用 `-`;WARN 是 2 | 官方 BREAKING-CHANGES.md 沒寫 JSON 欄位哪些必有(2026-12-11 讀過);元件層級改動實跑沒有這兩欄 | 實測 2026-12-11:設計審第 2 輪折回時用 oasdiff 1.43.0 改 `securitySchemes` 型別與 oauth2 網址、刪請求欄位,跑定版叫法(〈實測〉E7);https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/BREAKING-CHANGES.md |
| 單檔逾時不記整次推送逾時 | `_ss_tool_rc` 對所有逾時都標 `timed_out`;秘密掃描一個 ref 只叫一次工具、上限就是剩下的預算,這裡每支文件上限 20 秒,兩者不同 | `scripts/lumos` 的 `_ss_tool_rc`、`_ss_main`、`_ss_scan`(2026-12-11 讀程式) |
| RETIRE-IF 只用現行度量文法收的寫法 | 種類只收 `blocked`、`warned`、`skipped-env`、`hinted`、`acked`,週數上限 8(治理帳只讀檔尾) | `scripts/lumos` 的 `_SLOT_METRIC_KINDS`、`_SLOT_METRIC_MAX_WEEKS`、`_slot_retire_err`、`_metric_gate_off` |

PRIOR-ART: oasdiff 是現成的 OpenAPI 破壞性比對工具,官方就支援比兩個 git 版本、用 `--fail-on` 讓離開碼表態、輸出 JSON,官方 GitHub Action 拿目標分支最新一版當基準;Microsoft 與 Google 的 API 指引都要求服務自己明定什麼算破壞(調研〈服務契約〉)。這份借工具不自建比對規則;業界把這類檢查放 PR 的 CI,這份放推送前是照工具鏈既有做法、本機不算權威(限制⑨)。本工具內部借四樣:秘密掃描的判定順序、沒比到與沒檢查之分、三版取最嚴、例外分階段、整次推送共用預算、掛鉤寫法、CI 裝釘版本工具(直接叫它的函式、不抽共用,三次法則)、Room 守衛與測試守衛的「跟主線的分岔點比」、新增告警閘的 `lint-waive` 逐筆放行、既有的 ls-tree 解析與帶上限批次讀法。

RETIRE-IF: 事件只記在接入專案自己的兩本帳(工具鏈 repo 自己不開這道閘,它的帳上永遠是 0),所以三條都由下一行 REVISIT 到接入專案去數;數的是事件筆數,一個 ref 一筆(一次推 10 個 tag 加略過就是 10 筆),成立只是攤給人裁的觸發,不直接撤。①`度量 contract-diff.skipped-env >= 10 近8週`(現行度量文法收的寫法:種類在 `_SLOT_METRIC_KINDS` 裡、週數不超過 `_SLOT_METRIC_MAX_WEEKS` 的 8)→ 單次略過多,擋下多半被當成噪音,降成只提醒並交人裁;②沒比到在 8 週裡有 5 筆以上 → 叫法或判讀壞了,回頭修,修不好就撤;③上線後 8 週沒有 `blocked`、同期本機帳有 `passed`(閘真的在跑卻零觸發),或使用者確認不再以 C#/.NET 後端為主 → 停止擴充、只維持不壞。②③用到 `not-scanned`、`passed`,度量文法不收,寫成 `[retire:人裁] [until:2027-03-31]`,不為它擴文法;原本「放行佔擋下八成」那一條要看 `extra.scope` 又要算比例,同樣人裁、在 REVISIT 那一行數。不加 `_metric_gate_off` 的 `contract-diff` 分支:這份不寫 `[retire:度量 contract-diff.…]` 的 RULE 行(doctor 只判 RULE 行;在工具鏈 repo 判 `== 0` 會永遠成立),沒有讀者。現值:都是 0(功能還沒做)。

REVISIT:2027-03-31 到第一個開了這道閘的專案翻兩本治理帳,照 RETIRE-IF 三條各數一次;另外數新增告警閘 `waived` 事件裡 `extra.scope` 是 `contract-diff` 的筆數(一筆一個指紋),跟同期 `contract-diff` 的 `blocked` 事件 `extra.breaking` 合計(也是一筆一個指紋;同一個指紋重推被擋多次會重複算,方向是低估放行比例)比,放行數至少是後者八成就把「降成只提醒」攤給使用者裁;都不成立就把日期往後推一季並記一筆確認。

## 驗收條款

假工具用一支可執行腳本放在測試自己的 PATH 前段頂替(沿用秘密掃描測試造假工具的做法),照劇本印 JSON、回離開碼、睡幾秒,並記下收到的參數、環境與工作目錄。用真 oasdiff 的條款照〈連帶要改的既有守衛與文件〉第 11 項的寫法:整支要真工具的在沒裝時記成跳過(CI 裝了,跳過數上限是 0)。

- [S1] [scope:4] 當一支文件的新版刪掉一個必填回應欄位、假工具回離開碼 1 與一筆 ERR 時,`lumos contract-diff` 應 回離開碼 1,訊息 應 含規則代號、方法、API 路徑、說明、`lumos lint-waive contract:` 開頭的放行指令與四條出路,出路 應 印在清單之前。 [test:t_contract_diff_breaking_blocks]
- [S2] [scope:4] 當假工具回離開碼 0、陣列裡只有 WARN 時,應 回離開碼 0,WARN 那一筆 應 以「提醒:」印出,而且 應 不算指紋。 [test:t_contract_diff_warn_only_passes]
- [S3] [scope:4] 當假工具回離開碼 0 與空陣列時,應 回離開碼 0,本機帳 應 有一筆 `passed`,版控帳 應 沒有新增。 [test:t_contract_diff_clean_passes]
- [S4] [scope:4] 當假工具回離開碼 100、101、102、107、123 或 5 時,應 判沒比到並回離開碼 1,訊息 應 帶離開碼與它的意思(123 是「外部參照」、5 是「不認得的離開碼」),而且 應 不出現「乾淨」。 [test:t_contract_diff_tool_error_not_compared]
- [S5] [scope:4] 當假工具睡得比上限久時,應 收掉它的程序群組、判沒比到並回離開碼 1,訊息 應 有「逾時」;當只有一支撞到每支 20 秒的上限而共用預算還沒用完時,其餘文件 應 照比,狀態檔的 `timed_out` 應 是 false。 [test:t_contract_diff_timeout_not_compared]
- [S6] [scope:4] 當假工具的輸出不是 JSON、不是陣列、缺 `id`、`level` 不是 1 到 3 的整數(含布林 `true`)、離開碼 1 卻是空陣列或沒有 level 3、或離開碼 0 卻有 level 3 時,應 判沒比到並回離開碼 1;當一筆 level 3 沒有 `operation` 與 `path` 時,應 判有破壞,指紋與印法的方法、API 路徑 應 是 `-`。 [test:t_contract_diff_unreadable_output_not_compared]
- [S7] [scope:4] 當 PATH 上找不到 oasdiff、版本低於 1.43.0、或版本讀不出時,應 判沒檢查並回離開碼 3,訊息 應 有最低版本與怎麼裝,本機帳 應 有一筆 `skipped`;找不到時 應 不建暫存資料夾;版本合格時,問版本那一次的工作目錄 應 是暫存的 `cwd/`,而且 應 照常比到。 [test:t_contract_diff_tool_missing_unchecked]
- [S8] [scope:2] 當三版都沒開而且設定沒有近名的鍵時,推送前模式 應 不印任何字、不記帳、回離開碼 0;手動模式 應 印一行沒開;當設定頂層有近名的鍵(例 `contractDiff`)時,推送前模式 應 只印一行提醒、照沒開判、回離開碼 0。 [test:t_contract_diff_gate_off_silent]
- [S9] [scope:2] 當被推那一版的 `contract_diff` 讀不懂(`specs` 缺、空清單、含 `..`、以 `/` 開頭、副檔名不對、`gate` 值不對、`budget_sec` 是布林或超出範圍、路徑含 `.` 段或空段或控制字元、不是合法 UTF-8 JSON)而其餘版本都沒開時,應 判沒比到並回離開碼 1、指名被推那一版;讀不懂的是主線那一版時 應 印一行提醒、照其餘版本判。 [test:t_contract_diff_bad_config_not_silent_off]
- [S10] [scope:2] 當主線那一版是 `block`、被推那一版改成 `off` 時,應 照 `block` 判。 [test:t_contract_diff_gate_strictest_of_three]
- [S11] [scope:2] 當基準那一版的 `specs` 列了甲、乙兩支,被推那一版只列甲時,應 兩支都比;當只有主線追蹤那一版(讀得懂而且 `gate` 不是 `off`)列了丙、丙在基準與被推那一版都存在時,應 照比丙;丙只在其中一版存在時,應 不比、輸出 應 不出現丙的路徑;要比的集合是空的時,`_ls_tree_items` 應 被呼叫 0 次。 [test:t_contract_diff_specs_union]
- [S12] [scope:3] 當文件在基準那一版不存在、被推那一版存在時,應 不叫工具、印一行新加、回離開碼 0,本機帳 應 有一筆 `passed`。 [test:t_contract_diff_new_document_not_compared]
- [S13] [scope:3,5] 當文件在基準那一版存在、被推那一版被刪時,應 回離開碼 1,規則代號 應 是 `lumos-document-removed`,訊息 應 有改名搬家的提醒;用印出的指令放行後 應 回離開碼 0。 [test:t_contract_diff_document_removed_blocks]
- [S14] [scope:3] 當被推那一版的設定列了一支兩版都不存在的文件時(不論基準那一版有沒有列),應 判沒比到、點名那條設定、回離開碼 1;當只有基準那一版列了它、兩版都不存在時,應 不比、不印它的路徑、回離開碼 0。 [test:t_contract_diff_listed_missing_both]
- [S15] [scope:3] 當工作目錄裡有未提交的破壞性改動、被推那一筆提交沒有時,應 判乾淨;反過來 應 判有破壞。 [test:t_contract_diff_reads_git_objects_not_worktree]
- [S16] [scope:3] 當推的是非主線分支或 tag、而主線在分岔點之後另有別人的改動時,基準 應 是分岔點那一版;當推的是主線時,基準 應 是遠端舊值那一版;當被推那一筆已在主線上時,應 不叫工具、印一行已在主線上、回離開碼 0;當沒有可比的主線而遠端舊值全零、版本庫不是淺層時,應 印一行沒有基準、回離開碼 0;當沒有可比的主線而遠端舊值本機找不到、或算分岔點的 git 查詢失敗時,應 判沒比到並回離開碼 1。 [test:t_contract_diff_base_selection]
- [S17] [scope:3] 當兩版物件編號相同時,應 不讀內容、不叫工具。 [test:t_contract_diff_same_blob_skips_tool]
- [S18] [scope:4] 當文件有不以 `#` 開頭的 `$ref`(JSON 與 YAML 各一)時,lumos 應 照常叫工具,交給工具的參數 應 有 `--allow-external-refs=false`;假工具回離開碼 123 時 應 判沒比到並回離開碼 1,訊息 應 有「外部參照」。 [test:t_contract_diff_external_ref_not_compared]
- [S19] [scope:5] 當一筆破壞用印出的指紋放行過時,應 回離開碼 0;文件別處多一行之後指紋 應 不變;換端點或換規則代號之後指紋 應 不同。 [test:t_contract_diff_waive_fingerprint_stable]
- [S20] [scope:5] 當放行檔有 `contract:` 條目時,`lint-waive --ack --all` 應 不標它們,`--list`、doctor 應 分開數,新增告警的放行條數 應 不含它們,放行前問的那一句 應 不說「新增告警」;放行一筆 `contract:` 時,治理帳的 `waived` 事件 應 帶 `scope` 為 `contract-diff`;`_lint_waivers_split` 應 回五份、前四份跟加之前相同。 [test:t_contract_diff_waiver_bucket]
- [S21] [scope:1] 當閘開著而設了 `LUMOS_SKIP_CONTRACT_DIFF=1` 時,應 不叫工具、回離開碼 0,版控帳 應 有一筆 `skipped-env`。 [test:t_contract_diff_env_skip_recorded]
- [S22] [scope:1] 當 `gate` 是 `warn` 而有一筆破壞時,應 回離開碼 0,訊息 應 以「提醒:」開頭並列出那一筆,帳 應 有一筆 `warned`。 [test:t_contract_diff_warn_mode]
- [S23] [scope:1] 當 lumos 自己丟例外時,`lumos contract-diff` 應 照階段判:讀設定之前丟的判沒檢查、回離開碼 3;已知閘開著之後丟的判沒比到、回離開碼 1;設了略過的照略過、回離開碼 0。 [test:t_contract_diff_internal_error_by_stage]
- [S24] [scope:4] 叫工具時,參數 應 恰好是工具的絕對路徑、`breaking`、兩個暫存檔、`--fail-on ERR --format json --config <暫存裡的空檔> --allow-external-refs=false`,工作目錄 應 是暫存的空資料夾,而且 應 沒有任何改判定的旗標;跑完之後暫存資料夾 應 已刪掉。 [test:t_contract_diff_tool_argv_and_cwd]
- [S25] [scope:1] 當比對進行中收到 SIGTERM 或 SIGHUP 時,工具 應 被收掉、暫存資料夾 應 已刪掉,離開碼 應 是 128 加訊號編號(143、129)。 [test:t_contract_diff_sigterm_cleans_up]
- [S26] [scope:6] 掛鉤收到離開碼 1 時 應 擋並印逃生段、記 `pp_record_block`;收到 3 或 2 時 應 印沒檢查並放行;收到 130 時 應 停下;lumos 沒有這支指令而被推那一版的設定有 `contract_diff` 時 應 印一行提醒;叫它時 應 帶 `--push-state` 指到這次推送暫存資料夾裡、跟秘密掃描不同的一支檔。 [test:t_prepush_contract_diff_mapping]
- [S27] [scope:6] 當專案沒開這道閘(設定沒有 `contract_diff` 段也沒有近名的鍵)時,推送前掛鉤的輸出與離開碼 應 跟加這一段之前相同。 [test:t_prepush_contract_diff_off_unchanged]
- [S29] [scope:8] 採用說明 應 有 `lumos contract-diff`、`contract_diff.gate`、`Microsoft.Extensions.ApiDescription.Server`、`OpenApiDocumentsDirectory`、`dotnet@9`、`x-extensible-enum`、`Swagger 2.0`;06 指令頁 應 有 `contract-diff`。 [test:t_contract_diff_docs_mention]
- [S30] [scope:4] 用真 oasdiff 時,調研 E1 的五種破壞 應 各回離開碼 1,三種非破壞 應 各回離開碼 0。 [test:t_contract_diff_real_oasdiff_cases]
- [S31] [scope:4] 用真 oasdiff 時,回應列舉新增一個值 應 判有破壞;同一個列舉標了 `x-extensible-enum` 時 應 判乾淨;回應新增選填欄位 應 判乾淨。 [test:t_contract_diff_real_extensible_enum]
- [S33] [scope:4] 當 repo 根有 `.oasdiff.yaml`(寫 `format: yaml`、`fail-on: WARN`、`err-ignore` 指到一支放行檔)、或環境有 `OASDIFF_CONFIG` 等 `OASDIFF_` 開頭的變數時,`lumos contract-diff` 的判定 應 跟沒有它們時相同;假工具記下的參數 應 有 `--config` 指到暫存資料夾裡的空檔,環境 應 沒有 `OASDIFF_` 開頭的變數,工作目錄 應 在暫存。 [test:t_contract_diff_ignores_oasdiff_config]
- [S34] [scope:4] 當 repo 的 `.oasdiff.yaml` 或 `OASDIFF_CONFIG` 指的檔寫 `open: true` 時,假工具記下的參數 應 沒有 `--open`、應 有 `--config` 指到暫存的空檔;改用真 oasdiff 時判定 應 跟沒有設定檔時相同。 [test:t_contract_diff_never_uploads]
- [S35] [scope:4] 當用真 oasdiff、repo 根放 `.oasdiff.yaml` 寫 `format: yaml` 與 `fail-on: WARN` 時,刪掉一個必填回應欄位 應 照樣判有破壞、回離開碼 1;只改描述 應 照樣判乾淨。 [test:t_contract_diff_real_repo_config_ignored]
- [S36] [scope:5] 當同一個端點、同一條規則刪了兩個不同的必填欄位時,應 印兩個不同的指紋;放行其中一個之後 應 仍回離開碼 1、只列另一個。 [test:t_contract_diff_fingerprint_per_field]
- [S37] [scope:2] 當主線已經移除文件 P 與清單裡的 P、功能分支遠端舊值那一版的設定還列著 P、把主線合進分支再推時,應 不比 P、輸出 應 不出現 P 的路徑、應 回離開碼 0。 [test:t_contract_diff_specs_not_from_old_value]
- [S38] [scope:2] 當主線在分支切出之後才新增 `api/new.json` 並列進清單、推這條較早切出的分支時,應 不比那支檔、輸出 應 不出現它的路徑、應 回離開碼 0。 [test:t_contract_diff_specs_not_from_mainline]
- [S39] [scope:2] 當某一版的 `gate` 是 `off` 而 `specs` 寫成不合法的值(含 `..`、不是清單)時,那一版 應 不算讀不懂,判定 應 照其餘版本走。 [test:t_contract_diff_off_version_specs_ignored]
- [S40] [scope:4] 用真 oasdiff 時,檔案路徑外部參照與網址外部參照(JSON、YAML 各一)應 各判沒比到、訊息有「外部參照」,網址那一次本機監聽埠 應 收到 0 個連線;帶引號的內部參照 應 照常比出破壞;`example` 底下有 `$ref` 字樣的文件 應 照常比。 [test:t_contract_diff_real_external_ref_refused]
- [S41] [scope:3] 當任一版不是 OpenAPI 3(Swagger 2.0、`{}`、`{"foo":1}`、YAML 沒有頂層 `openapi:` 行、`openapi: 2.0`、鍵帶引號、多文件 YAML、不是 UTF-8)時,應 判沒比到並回離開碼 1,訊息 應 有「不是 OpenAPI 3」,假工具 應 執行 0 次;帶引號的值 `openapi: '3.0.3'`、開頭帶位元組順序記號的 JSON、檔頭註解後接 `---` 的 YAML 應 照常叫工具。 [test:t_contract_diff_not_openapi3_not_compared]
- [S42] [scope:3] 當文件在任一版是符號連結、子模組或目錄時,應 判沒比到並回離開碼 1,訊息 應 點名種類;檔案模式 100755 的一般檔 應 照常比。 [test:t_contract_diff_file_mode_checked]
- [S43] [scope:1] 當狀態檔記的已用秒數已達 `budget_sec`(剩下 0 秒以下)、或狀態檔記了逾時時,還沒比的文件 應 不叫工具、判沒比到、回離開碼 1,訊息 應 有用了幾秒與 `budget_sec`;兩版編號相同、不用叫工具的 ref 應 不因預算用完被擋;兩個 ref 依序跑時,第二個 應 讀到第一個經 `_ss_state_save` 寫下的已用秒數。 [test:t_contract_diff_push_budget_shared]
- [S44] [scope:3] 當一支超過 2 MiB 的文件兩版物件編號相同時,應 不問大小、不讀內容、回離開碼 0;當它有改動而且超過 2 MiB 時,應 判沒比到、不讀內容、回離開碼 1;當要讀的文件合計超過 64 MiB 時,超過的那幾支 應 判沒比到、其餘照比。 [test:t_contract_diff_size_cap_after_same_blob]
- [S45] [scope:3] 當版本庫是淺層、推一條跟主線沒有共同祖先的新分支、遠端舊值全零時,應 判沒比到並回離開碼 1,訊息 應 有「淺層」,本機帳 應 沒有 `passed`;同一情境換成不是淺層的版本庫時 應 判沒有基準、回離開碼 0。 [test:t_contract_diff_shallow_not_no_base]
- [S46] [scope:4] 當 PATH 上先碰到的 oasdiff 落在 repo 裡、或 PATH 有相對項時,應 判沒檢查並回離開碼 3,那支 oasdiff 應 執行 0 次。 [test:t_contract_diff_tool_inside_repo_unchecked]
- [S47] [scope:4] 當一支文件有破壞、另一支沒比到時,應 回離開碼 1、版控帳記一筆 `blocked`、`extra.not_compared` 是 1;當一支文件被刪而 oasdiff 沒裝時,應 回離開碼 1、記 `blocked`;當一支文件是符號連結、另一支要叫工具而 oasdiff 沒裝時,應 回離開碼 1、記 `not-scanned`。 [test:t_contract_diff_mixed_results]
- [S48] [scope:4] 當沒放行的 ERR 有 25 筆時,清單 應 只列 20 筆並印「另有 5 筆」;WARN 有 25 筆時 應 只列 20 筆並印「另有 5 筆提醒」;判沒比到時,訊息 應 不含 `lint-waive`。 [test:t_contract_diff_output_caps]
- [S49] [scope:2] 當遠端舊值那一版是 `block`、被推那一版改成 `warn`、有一筆破壞時,應 照 `block` 判、回離開碼 1,版控帳 應 多一筆 `relax-deferred`。 [test:t_contract_diff_relax_deferred]
- [S50] [scope:1] 當叫工具時被 Ctrl-C 打斷(等待中丟 `KeyboardInterrupt`)、或判讀時丟例外時,工具 應 被收掉、暫存資料夾 應 已刪掉。 [test:t_contract_diff_interrupt_cleans_up]
- [S51] [scope:5] 文件被刪那一筆的指紋 應 等於 `contract:` 加五欄(`lumos-document-removed`、`-`、`-`、文件路徑、`document removed`)以 NUL 串起的 sha256 前 16 字;換一支被刪的文件指紋 應 不同。 [test:t_contract_diff_removed_fingerprint_fields]
- [S52] [scope:9] CI 的 prep 與 shards 應 各有「裝釘版本的 oasdiff」一步,帶 token、五次重試、比對寫死的 sha256;`_CI_TEST_TOOL_STEPS` 應 有五支、真 ci.yml 用 `gh release download` 的步驟 應 是 8 個;掛鉤「中斷就停」清單 應 有 contract-diff 那一行。 [test:t_contract_diff_ci_and_hook_wiring]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 文件 `api/openapi.json` 新版刪掉 GET /orders/{id} 回應的必填 `amount`;假工具離開碼 1、輸出一筆 ERR | 離開碼 1;訊息含規則代號、`GET`、`/orders/{id}`、`lumos lint-waive contract:`、`LUMOS_SKIP_CONTRACT_DIFF=1 git push`、`contract_diff.gate`;含 `contract_diff.gate` 那一行在含 `/orders/{id}` 那一行之前 | 調研 E1;秘密掃描 S1 的出路排法 |
| S1 | 同上,假工具離開碼 0、空陣列 | 離開碼 0,訊息沒有「擋下」 | 反例:對照調研 E1 |
| S2 | 假工具離開碼 0、一筆 WARN | 離開碼 0;有一行「提醒:」含那一筆;輸出沒有 `contract:` | 編排者方向 4 |
| S2 | 假工具離開碼 1、一筆 WARN 一筆 ERR | 離開碼 1;只為 ERR 那筆印放行指令 | 反例:對照編排者方向 4 |
| S3 | 假工具離開碼 0、`[]` | 離開碼 0;本機帳多一筆 `passed`、版控帳行數不變 | 秘密掃描帳的分流 |
| S4 | 假工具離開碼 102 | 離開碼 1;訊息含「102」與「載入失敗」;沒有「乾淨」 | 實測 E6;oasdiff ERRORS.md |
| S4 | 假工具離開碼 123 | 離開碼 1;訊息含「123」與「外部參照」 | 實測 E6 |
| S4 | 假工具離開碼 100 / 101 / 107 / 5 | 各離開碼 1,訊息各含自己的離開碼;5 那一次含「不認得的離開碼」 | 實測 E6;oasdiff ERRORS.md |
| S5 | 假工具睡 30 秒、每支上限 20 秒、預算 60 秒 | 約 20 秒內離開碼 1;訊息含「逾時」;假工具的程序已不在 | 編排者方向 4 |
| S5 | 假工具睡 1 秒、離開碼 0、`[]` | 離開碼 0 | 反例:對照編排者方向 4 |
| S5 | `budget_sec` 60;兩支有改動的文件,假工具第一支睡 30 秒、第二支回 0 與 `[]` | 離開碼 1;假工具執行 2 次;訊息只點名第一支「逾時」;狀態檔 `timed_out` 是 false | 本計劃範圍 1〈兩種逾時分開〉;設計審第 2 輪 U1 |
| S6 | 輸出 `not json`、離開碼 0 | 離開碼 1,沒比到 | 秘密掃描「報告讀不出算沒掃」 |
| S6 | 輸出 `{}`;或一筆缺 `id`;或 `level` 是字串 `"ERR"`;或 `level` 是 7;或 `level` 是 `true` | 各離開碼 1 | 實測 E4:level 是數字;設計審第 1 輪 B10:布林會被當成 1 |
| S6 | 離開碼 1、輸出 `[]` | 離開碼 1,沒比到、訊息含「對不上」 | 實測 E4:不帶 `--fail-on` 時有破壞也回 0,不能只信離開碼 |
| S6 | 離開碼 1、陣列只有 WARN;離開碼 0、陣列有 ERR | 各離開碼 1,訊息含「對不上」 | 本計劃範圍 4 |
| S6 | 離開碼 1、一筆 `api-security-component-type-changed`、level 3,沒有 `operation`、`path` | 離開碼 1;有一行放行指令;印出的指紋 = 五欄(規則代號、`-`、`-`、文件路徑、`text`)的 sha256 前 16 字;沒有「讀不懂」 | 實測 E7 |
| S6 | 離開碼 0、兩筆 level 2,沒有 `operation`、`path` | 離開碼 0;兩行「提醒:」 | 反例:實測 E7 的 oauth 網址改動 |
| S7 | PATH 沒有 oasdiff | 離開碼 3;訊息含「1.43.0」;本機帳一筆 `skipped`;系統暫存區沒有新增 `lumos-contract-diff-` 開頭的資料夾 | 編排者方向 4;本計劃範圍 3〈取檔〉第 4 步 |
| S7 | 假工具問版本印 `oasdiff version 1.42.0` | 離開碼 3 | 實測 E4:`oasdiff --version` 的輸出形狀 |
| S7 | 假工具問版本印 `oasdiff version 1.43.0`、比對離開碼 0 | 離開碼 0;假工具記下問版本那一次的參數是 `--version`、工作目錄是暫存的 `cwd/` | 反例:對照編排者方向 4;設計審第 3 輪 T1:不帶 `cwd` 時 `_ss_spawn_wait` 用不存在的 `暫存/src`、開不起來 |
| S8 | 三版都沒有 `contract_diff` 也沒有近名的鍵,推送前模式 | 離開碼 0;標準錯誤是空的;兩本帳都沒新增 | 秘密掃描 S11 |
| S8 | 同上,手動模式 | 離開碼 0;一行含「沒開」 | 秘密掃描 S11 |
| S8 | 被推那一版頂層寫 `{"contractDiff": {"gate": "block"}}`,推送前模式 | 離開碼 0;標準錯誤恰好一行、含 `contract_diff`;兩本帳都沒新增 | `_ss_main` 沒開時印 `notes`(設計審第 1 輪 K2) |
| S9 | 被推那一版 `{"contract_diff": {"gate": "block", "specs": []}}`,其餘沒開 | 離開碼 1;訊息指名被推那一版 | 本計劃範圍 2 |
| S9 | `specs` 含 `../x.json`、`/abs.json`、`a.txt` 各一次;`budget_sec` 是 `true`、`0` 各一次 | 各離開碼 1 | 本計劃範圍 2;`_ss_cfg_parse` 用 `type(x) is int` |
| S9 | `specs` 含 `./api/o.json`、`api//o.json` 各一次 | 各離開碼 1;訊息指名被推那一版 | 實測 E7:git 會把兩種正規化成 `api/o.json` |
| S9 | `specs` 含 `"api/o\u0000.json"`、`"api/o\n.json"` 各一次 | 各離開碼 1;訊息指名被推那一版 | 設計審第 3 輪 Q3:NUL 會讓整批 `_ls_tree_items` 回 None(底下的 `_lens_git` 把 ValueError 吞成 None)、連坐其他文件 |
| S9 | 被推那一版讀得懂且 `block`,主線那一版不是合法 JSON | 照被推那一版比;多一行提醒指名主線那一版 | 秘密掃描範圍 1〈設定〉 |
| S10 | 主線 `block`、被推那一版 `off`、有一筆破壞 | 離開碼 1 | 秘密掃描範圍 1〈設定〉 |
| S10 | 三版都 `off` | 離開碼 0、不叫工具 | 反例:對照秘密掃描範圍 1〈設定〉 |
| S11 | 基準 `specs` 甲乙、被推那一版只列甲,乙有破壞 | 離開碼 1,訊息含乙的路徑 | 本計劃範圍 2 |
| S11 | 主線 M2 開了 `block`、列文件 A;分支從 M1(沒有設定)切出,被推那一版也沒有設定,分支刪了 A 回應的必填欄位 | 離開碼 1;訊息含 A 的路徑 | 設計審第 2 輪 C2:別版的清單兩版都有就比 |
| S11 | 主線那一版列丙、丙只在被推那一版存在(這條分支新加的) | 離開碼 0;輸出不含丙的路徑;假工具沒收到丙 | 本計劃範圍 2:別版的清單只有一版有就不比不印 |
| S11 | 主線那一版 `warn`、列戊;被推那一版 `block`、列己;戊在基準與被推那一版都在、有一筆破壞 | 離開碼 1;訊息含戊的路徑 | 本計劃範圍 2:別版的清單收 `gate` 不是 `off` 的每一版(設計審第 3 輪 Q2) |
| S11 | 主線 `block`、三版與基準的 `specs` 合起來沒有任何路徑 | 離開碼 0;`why` 是 `nothing-to-compare`;`_ls_tree_items` 被呼叫 0 次 | 設計審第 2 輪 E5:空清單會列整棵樹 |
| S11 | 被推那一版 `block`、列己;主線那一版 `gate` 是 `off`、列庚;庚在基準與被推那一版都存在而且有破壞,己沒改 | 離開碼 0;輸出不出現庚的路徑 | 範圍 2〈別版的清單〉:只收讀得懂而且 `gate` 不是 `off` 的那幾版 |
| S12 | 基準沒有 `api/new.json`、被推那一版有 | 假工具執行 0 次;一行含「新加」;離開碼 0;本機帳一筆 `passed`、`why` 是 `nothing-to-compare` | 編排者方向 8 |
| S13 | 基準有 `api/openapi.json`、被推那一版刪掉 | 離開碼 1;含 `lumos-document-removed`;含「改名搬家」 | 要人裁第 1 項建議值;設計審第 1 輪 B8 |
| S13 | 同上,先照訊息放行再跑 | 離開碼 0 | 本計劃範圍 5 |
| S14 | 被推那一版 `specs` 列 `api/typo.json`,兩版都沒有 | 離開碼 1;訊息含 `api/typo.json` | 要人裁第 2 項建議值 |
| S14 | 被推那一版與基準那一版的 `specs` 都列 `api/typo.json`,兩版都沒有 | 離開碼 1;訊息含 `api/typo.json` | 設計審第 3 輪 P2 |
| S14 | 只有基準那一版 `specs` 列 `api/gone.json`,兩版都沒有,被推那一版列的另一支兩版相同 | 離開碼 0;輸出不含 `api/gone.json` | 本計劃範圍 3〈取檔〉第 2 步 |
| S15 | 被推的提交裡文件沒變、工作目錄裡刪了必填欄位 | 假工具執行 0 次;離開碼 0 | 本計劃範圍 3 |
| S15 | 被推的提交刪了必填欄位、工作目錄已改回 | 假工具收到的新版含刪過的內容;離開碼 1 | 反例:對照本計劃範圍 3 |
| S16 | 分支從主線 M1 切出;主線之後 M2 加了端點;分支只改描述 | 舊版取 M1 那一版;離開碼 0 | Room 守衛否決「跟範圍起點比」 |
| S16 | 推 `main`、遠端舊值 O、本機有 O | 舊版取 O 那一版 | 本計劃範圍 3〈舊版取法〉c;`_push_mainlines` 跳過被推的那條 |
| S16 | 推 tag `v1`,指到從主線 M1 切出的分支上的提交;主線之後 M2 加了端點 | 舊版取 M1 那一版 | 本計劃範圍 3〈舊版取法〉d;`_push_mainlines` 對 tag 不跳過任何候選 |
| S16 | 推功能分支,頂端就是遠端主線上的一筆 | 離開碼 0;一行含「已在主線上」;假工具執行 0 次;本機帳一筆 `passed`、`why` 是 `on-mainline` | 本計劃範圍 3〈舊版取法〉a;`_push_range_start` 回 None |
| S16 | 沒有任何遠端主線、遠端舊值全零、不是淺層 | 離開碼 0;一行含「沒有基準」;假工具執行 0 次;本機帳一筆 `passed`、`why` 是 `no-base` | 本計劃範圍 3〈舊版取法〉c |
| S16 | 推 `main`、遠端舊值是本機沒有的提交編號 | 離開碼 1;訊息含 `git fetch`;假工具執行 0 次 | 本計劃範圍 3〈舊版取法〉c;`_push_rev` 找不到 |
| S16 | `_push_range_start` 被替換成回 `_PUSH_START_UNKNOWN` | 離開碼 1,沒比到;假工具執行 0 次 | 本計劃範圍 3〈舊版取法〉b |
| S17 | 兩版物件編號相同 | 假工具執行 0 次;讀內容的函式被呼叫 0 次;離開碼 0 | 本計劃範圍 3〈取檔〉第 3 步 |
| S18 | JSON 文件含 `"$ref": "common.json#/components/schemas/X"`;假工具回 123 | 假工具執行 1 次、參數含 `--allow-external-refs=false`;離開碼 1;含「外部參照」 | 實測 E6 |
| S18 | YAML 文件含 `$ref: 'https://example.com/a.yaml'`;假工具回 123 | 同上 | 實測 E6 |
| S18 | 只含 `"$ref": "#/components/schemas/X"`;假工具回 0 與 `[]` | 離開碼 0 | 反例:對照實測 E6 |
| S19 | 放行 S1 那一筆後再跑 | 離開碼 0 | 本計劃範圍 5 |
| S19 | 放行後在文件開頭多加一個不相干的端點,同一筆破壞仍在 | 指紋相同;離開碼 0 | 本計劃範圍 5 |
| S19 | 同一個規則代號換到 `/orders/{id}/items` | 指紋不同;離開碼 1 | 反例:對照本計劃範圍 5 |
| S20 | 放行檔有一條 `contract:`、一條新增告警,都是 AI 放的 | `--ack --all` 後新增告警那條標過、`contract:` 那條沒標;`--list` 與 doctor 兩種分開數 | 秘密掃描 `secret:` 桶;本計劃範圍 5 清單 |
| S20 | `lint-waive contract:<指紋> --note …` 放行一筆,沒有終端 | 版控帳多一筆 `waived`,`extra.scope` 是 `contract-diff`;輸出不含「新增告警」 | 本計劃範圍 5;`cmd_lint_waive` 對 `secret:` 的既有寫法 |
| S20 | `_lint_waivers_split` 收 `secret:`、`contract:`、一般鍵各一 | 回五份;`[3]` 只有 `secret:`、`[4]` 只有 `contract:`、`[0]` 只有一般鍵 | 本計劃範圍 5:新桶加在最後 |
| S21 | `block`、有破壞、設 `LUMOS_SKIP_CONTRACT_DIFF=1` | 離開碼 0;假工具執行 0 次;版控帳一筆 `skipped-env` | 秘密掃描 S17 |
| S21 | 同上,變數設成 `true` | 照常判,離開碼 1 | 本計劃範圍 1:略過變數只認 1 |
| S22 | `warn`、有一筆破壞 | 離開碼 0;第一行以「提醒:」開頭;帳一筆 `warned` | 秘密掃描 S48 |
| S23 | 讀設定的函式被替換成丟例外 | 離開碼 3;含「內部錯誤」 | 秘密掃描範圍 1 末條 |
| S23 | 判讀的函式被替換成丟例外、閘是 `block` | 離開碼 1 | 秘密掃描範圍 1 末條 |
| S24 | 任一次比對 | 假工具記下的參數 = 假工具的絕對路徑、`breaking`、`<暫存>/base/openapi.json`、`<暫存>/rev/openapi.json`、`--fail-on`、`ERR`、`--format`、`json`、`--config`、`<暫存>/empty.yaml`、`--allow-external-refs=false`,沒有 `--open`;工作目錄在暫存、不在專案裡;跑完暫存資料夾不存在 | 本計劃範圍 4 |
| S25 | 假工具睡 30 秒,1 秒後送 SIGTERM | 離開碼 143;假工具不在;暫存不存在 | 秘密掃描 S45 |
| S25 | 同上,送 SIGHUP | 離開碼 129;假工具不在;暫存不存在 | 秘密掃描 S45 |
| S26 | 假 lumos 回 1 / 3 / 2 / 130 | 依序:擋並印逃生段 / 放行印沒檢查 / 放行印沒檢查 / 掛鉤停下 | 秘密掃描掛鉤那一段 |
| S26 | 假 lumos 沒有註冊字樣、被推那一版設定有 `contract_diff` | 一行提醒、放行 | 秘密掃描掛鉤那一段 |
| S26 | 假 lumos 記下收到的參數 | 有 `--push-state`,值在掛鉤暫存資料夾裡、檔名不是 `secret-scan-state.json` | 本計劃範圍 1〈時間預算〉 |
| S27 | 沒開的專案,加這一段前後各推一次 | 兩次的標準錯誤與離開碼相同(除了時間) | 秘密掃描 S11 |
| S29 | 採用說明與 06 指令頁 | 含列出的七個字樣與 `contract-diff` | 本計劃範圍 8 |
| S30 | 調研 E1 的八個文件對 | 五個離開碼 1、三個離開碼 0 | 調研 E1 |
| S31 | 回應列舉 `["a","b"]` → `["a","b","c"]`,有無 `x-extensible-enum` 各一 | 沒標的離開碼 1、標了的離開碼 0 | oasdiff EXTENSIBLE-ENUM.md;調研〈待使用者複核〉第 2 點 |
| S33 | repo 根 `.oasdiff.yaml` 寫 `format: yaml`、`fail-on: WARN`、`err-ignore: ignore.txt`;假工具照劇本回一筆 level 3 與離開碼 1 | 離開碼 1;假工具記下的參數含 `--config` 與一個在暫存資料夾裡、大小 0 的檔;工作目錄不在專案裡 | 實測 E4:工具會自動讀目前目錄的設定檔 |
| S33 | 環境設 `OASDIFF_CONFIG=/repo/evil.yaml` 與 `OASDIFF_FORMAT=yaml` | 假工具記下的環境沒有任何 `OASDIFF_` 開頭的變數;判定同上一列 | 實測 E4:help 寫明 `OASDIFF_CONFIG` |
| S33 | 沒有設定檔、沒有環境變數,同一筆破壞 | 離開碼 1,跟前兩列相同 | 反例:對照實測 E4 |
| S34 | repo 根 `.oasdiff.yaml` 寫 `open: true`;假工具 | 假工具記下的參數沒有 `--open`、有 `--config` 空檔 | 實測 E4:help 的 `--open` 會上傳到 oasdiff.com |
| S34 | 同上,真 oasdiff、一筆刪必填欄位 | 離開碼 1、清單一筆,跟沒有設定檔那一次相同 | 編排者 2026-12-11 指示:真工具只驗判定不變 |
| S35 | 真 oasdiff,repo 根 `.oasdiff.yaml` 寫 `format: yaml`、`fail-on: WARN`;刪 POST /orders 回應的必填欄位 | 離開碼 1;清單含 `/orders` | 實測 E4:設定檔會把輸出改成 YAML |
| S35 | 同上設定檔,只改描述 | 離開碼 0 | 反例:實測 E4 只改描述是空陣列 |
| S36 | GET /orders/{id} 回應刪了必填 `amount` 與 `currency`,同一規則代號 | 兩行放行指令、兩個不同指紋 | 編排者 2026-12-11:指紋含說明句 |
| S36 | 放行 `amount` 那一筆後再跑 | 離開碼 1;清單只有 `currency` | 本計劃範圍 5:放行一個不連帶 |
| S37 | 主線 M2 刪了 `api/p.json` 與清單裡那一條;分支 F 之前推過 F1(設定列 `api/p.json`、檔還在);F 合進 M2 後推 F2,遠端舊值是 F1 | 離開碼 0;輸出不含 `api/p.json`;假工具沒收到它 | 設計審第 1 輪 Z1 情境 |
| S38 | 分支從 M1 切出;主線 M2 新增 `api/new.json` 並列進清單;推這條分支(被推那一版與 M1 都沒有它) | 離開碼 0;輸出不含 `api/new.json` | 設計審第 1 輪 B5 情境 |
| S39 | 主線那一版 `{"contract_diff": {"gate": "off", "specs": "../x"}}`,被推那一版 `block`、`specs` 合法、文件兩版相同 | 離開碼 0;沒有「讀不懂」 | 本計劃範圍 2:off 那一版不驗 `specs` |
| S39 | 被推那一版 `{"contract_diff": {"gate": "block", "specs": "../x"}}`,其餘沒開 | 離開碼 1;訊息指名被推那一版 | 反例:對照本計劃範圍 2 |
| S40 | 真 oasdiff;YAML 與 JSON 各一支含 `ext.yaml#/Order` 的檔案參照 | 各離開碼 1;訊息含「外部參照」 | 實測 E6:工具回 123 |
| S40 | 真 oasdiff;網址參照指到測試開的本機監聽埠 | 離開碼 1;監聽埠收到 0 個連線 | 實測 E6:帶旗標連線數 0、不帶 1 |
| S40 | 真 oasdiff;YAML `$ref: '#/components/schemas/Order'`、刪必填欄位 | 離開碼 1;清單有那一筆 | 實測 E6 |
| S40 | 真 oasdiff;`example` 底下 `{"$ref": "http://127.0.0.1:9/y"}`、改欄位型別 | 離開碼 1;清單有那一筆、沒有「外部參照」 | 實測 E6 |
| S41 | 兩版都是 Swagger 2.0(`"swagger": "2.0"`)、參數型別從 `string` 改 `integer` | 離開碼 1;含「不是 OpenAPI 3」;假工具執行 0 次 | 實測 E6:真工具對這組回 `[]`、離開碼 0 |
| S41 | 基準 `{}`、被推那一版是 OpenAPI 3;或兩版 `{"foo":1}` 與 `{"foo":2}` | 各離開碼 1;含「不是 OpenAPI 3」 | 實測 E6;設計審第 1 輪 Z7 |
| S41 | YAML:沒有頂層 `openapi:`;`openapi: 2.0`;`"openapi": 3.0.3`;第二份文件分隔行 `---`;Big5 編碼 | 各離開碼 1;假工具執行 0 次 | 本計劃範圍 3〈取檔〉第 7 步 |
| S41 | YAML `openapi: '3.0.3'`;JSON 開頭帶位元組順序記號、`"openapi": "3.0.3"`;YAML 第一行 `# header`、第二行 `---` | 各叫工具 1 次 | 反例:實測 E6 帶 BOM 的 JSON、E7 檔頭註解加 `---` 工具都照常比 |
| S42 | 基準是一般檔、被推那一版 `api/openapi.json` 換成符號連結(模式 120000) | 離開碼 1;含「符號連結」;假工具執行 0 次 | 設計審第 1 輪 B4 |
| S42 | `specs` 列的路徑在兩版是子模組;或是目錄 | 各離開碼 1;各含「子模組」「目錄」 | 設計審第 1 輪 B4 |
| S42 | 文件模式 100755、內容有破壞 | 離開碼 1;規則代號照工具的 | 反例:對照本計劃範圍 3 |
| S43 | `budget_sec` 10;狀態檔 `{"tips": [], "used": 10.0, "timed_out": false}`;文件有改動 | 離開碼 1;假工具執行 0 次;訊息含 `budget_sec` | 秘密掃描 `_ss_scan` 的共用預算 |
| S43 | 同上狀態檔,文件兩版相同 | 離開碼 0;`why` 是 `nothing-to-compare` | 秘密掃描:沒東西要掃的不吃預算 |
| S43 | `budget_sec` 3;兩支有改動的文件,假工具第一支睡 5 秒 | 離開碼 1;假工具只執行 1 次;狀態檔 `timed_out` 是 true | 本計劃範圍 1〈時間預算〉 |
| S43 | 同一支狀態檔依序跑兩個 ref,`budget_sec` 4;第一個 ref 假工具睡 3 秒後回 0、`[]`;第二個 ref 假工具睡 3 秒 | 第一個離開碼 0、狀態檔 `used` 約 3、`tips` 是 `[]`;第二個約 1 秒內逾時、離開碼 1、`timed_out` 是 true | 設計審第 2 輪 E2:`_ss_state_load` 要 `tips` 是清單 |
| S44 | 3 MiB 的文件、兩版物件編號相同 | 離開碼 0;問大小與讀內容的函式各被呼叫 0 次 | 設計審第 1 輪 R2 |
| S44 | 同一支文件有改動、兩版都 3 MiB | 離開碼 1;含「超過」;讀內容的函式被呼叫 0 次 | 設計審第 1 輪 R2 |
| S44 | 33 支有改動的文件、兩版各 1 MiB(合計 66 MiB) | 離開碼 1;假工具執行 32 次;訊息含「合計超過 64 MiB」 | 本計劃範圍 3〈取檔〉第 6 步(物件清單逐支先基準後被推,設計審第 3 輪 P5);`_ss_read_blobs` 的 `_SS_READ_TOTAL` |
| S45 | `git clone --depth=1` 加開一條跟主線沒有共同祖先的功能分支(`git checkout --orphan`)、遠端舊值全零 | 離開碼 1;含「淺層」;本機帳沒有 `passed` | 設計審第 1 輪 B3 實測 |
| S45 | 同一組提交(沒有共同祖先)、完整複製 | 離開碼 0;含「沒有基準」 | 反例:對照本計劃範圍 3〈舊版取法〉c |
| S46 | PATH 第一項是 repo 裡的 `bin/`、裡面有假 oasdiff | 離開碼 3;那支假 oasdiff 執行 0 次 | 設計審第 1 輪 R5;`_lint_wt_resolve_tool` |
| S46 | PATH 第一項是 `.` | 離開碼 3 | `_lint_wt_resolve_tool` 的相對項判法 |
| S47 | 甲有一筆沒放行的 ERR;乙假工具回 102 | 離開碼 1;版控帳一筆 `blocked`、`extra.not_compared` 1;沒有 `not-scanned` | 編排者定(設計審第 1 輪 Z4) |
| S47 | 甲被刪;乙有改動;PATH 沒有 oasdiff | 離開碼 1;一筆 `blocked`;訊息另講乙沒檢查 | 本計劃〈結果種類〉優先序 |
| S47 | 甲在被推那一版換成符號連結;乙有改動;PATH 沒有 oasdiff | 離開碼 1;一筆 `not-scanned`;訊息含「符號連結」並另講乙沒檢查 | 設計審第 3 輪 P1:沒比到優先於沒檢查 |
| S48 | 一支文件 25 筆沒放行的 ERR | 清單 20 筆;含「另有 5 筆」 | 秘密掃描 `_SS_LIST_MAX` |
| S48 | 25 筆 WARN、沒有 ERR | 離開碼 0;提醒 20 筆;含「另有 5 筆提醒」 | 設計審第 1 輪 R3 |
| S48 | 假工具回 102 | 輸出不含 `lint-waive`;含 `LUMOS_SKIP_CONTRACT_DIFF=1` | 設計審第 1 輪 K7 |
| S49 | 遠端舊值那一版 `block`、被推那一版 `warn`、一筆破壞 | 離開碼 1;版控帳一筆 `relax-deferred` 加一筆 `blocked` | `_ss_main` 第 3 步之後的放寬記帳(設計審第 1 輪 K10) |
| S50 | 等工具時丟 `KeyboardInterrupt` | 例外往外丟;假工具不在;暫存不存在 | 秘密掃描 S106 |
| S50 | 判讀函式被替換成丟例外 | 離開碼 1;暫存不存在 | 本計劃範圍 1〈暫存資料夾與收尾〉 |
| S51 | 刪掉 `api/openapi.json` | 印出的指紋 = `contract:` 加 sha256(`lumos-document-removed`、`-`、`-`、`api/openapi.json`、`document removed` 以 NUL 串起)前 16 字 | 本計劃範圍 5 |
| S51 | 刪掉 `api/other.json` | 指紋跟上一列不同 | 反例:對照本計劃範圍 5 |
| S52 | 真 ci.yml 與掛鉤 | prep、shards 各有「裝釘版本的 oasdiff」;`gh release download` 步驟 8 個;掛鉤清單有 `# 中斷就停:contract-diff\|` | 本計劃範圍 9;〈連帶要改的既有守衛與文件〉 |

## 落地順序

秘密掃描已在主線,要叫的函式都在;不抽共用,秘密掃描不改。唯一的前置:推送用的機器要先裝 oasdiff 1.43.0 以上(由使用者裝,lumos 不自動裝;照 gitleaks 的做法),不然推 main 時本機全套的真工具測試記成跳過、跳過數超過 `EXPECTED_SKIP_MAX` 就紅(〈連帶要改的既有守衛與文件〉第 11 項);功能分支照常推,全套交 PR 的 CI(第 9 項裝了)。

1. 範圍 9 與範圍 1 到 5 同一個提交:CI 裝 oasdiff 與兩支 CI 守衛(〈連帶要改的既有守衛與文件〉第 9 項)要跟第一支真工具測試一起上,不然那一次 CI 的跳過數不為零就紅;指令本體、`_KNOWN_GATES`、`_GOV_LOCAL_PAIRS`、`HELP_WHEN`、頂層指令數、放行分桶與放行事件的 scope 也在這一步。
2. 範圍 6(掛鉤與「中斷就停」清單、它的測試)。
3. 範圍 8(文件、新開 Systems 節點,並補 [[Systems/bound-tests-gate]]、[[Systems/reversibility-governance-ledger]]、[[Systems/pitfalls-lint-adapter]]、[[Systems/secret-scan]]、[[Systems/csharp規則包]]、[[Systems/每輪修補差異派工]] 各自那一段,csharp-idioms 兩支檔)。

每一步各自過代碼審;實作前照規格閘先有會紅的測試。

## 回退

回退的路只有前三條(單次略過、專案關閘、整包還原),都不用改測試;後面另列掛鉤本身壞掉時的出路與拆掉後留下的東西:

- **單次略過**:`LUMOS_SKIP_CONTRACT_DIFF=1 git push`(留帳 `skipped-env`);判定順序④在任何會擋人的步驟之前,設定讀不懂或沒比到也救得了。
- **專案把閘關掉**:`contract_diff.gate` 設成 `off` 或拿掉;三版取最嚴,要等改動上了遠端主線才算數,當下用單次略過。**在途分支**(主線改之前切出、自己那一版還寫 `block`)被推那一版仍是 `block`,要先把主線的設定併進分支才解除,之前每次都用單次略過。改設定檔會讓已記的代碼審留痕失效。放行檔的 `contract:` 條目留著,關閘再開照樣有效(限制⑬)。
- **整包還原**:照〈連帶要改的既有守衛與文件〉十三項逐項反向拆(含每一個要改回的數字:閘數、`_CI_TEST_TOOL_STEPS` 五支改回四支、`gh release download` 8 個改回 6 個、「各四支」改回「各三支」),連同這道閘自己的條款測試、範圍 8 補進各篇筆記的句子、新開的 Systems/contract-diff 與 Issue 補的那一段;lumos 與掛鉤在同一版一起拿掉。測試總檔與掛鉤是簽過名的檔,還原要 `lumos anchor approve`(使用者簽)。這份計劃用 `lumos set` 把狀態改成 `superseded`、`lands_in` 拿掉 Systems/contract-diff,刪掉計劃裡全部 `REVISIT:` 行(功能不在了,doctor 不該再唸),〈審計修正紀錄〉記一行撤掉的理由。機器上兩支分開更新時:舊掛鉤(還有這一段)配已拿掉指令的 lumos,找不到註冊字樣、被推那一版設定還有 `contract_diff` 就每個 ref 印範圍 6 那一句提醒,專案拿掉設定那一段就不印;新掛鉤(已拿掉這一段)配還有指令的舊 lumos,閘靜默不跑(限制⑲③同一類)。
- **壞的是掛鉤那一段**:略過變數救不了(那是 lumos 讀的),當下唯一出路是 `git push --no-verify`(不留痕);直接出一版修好或拿掉掛鉤那一段;掛鉤要使用者重簽。
- **留在專案裡的東西**:放行檔的 `contract:` 條目舊版比不到任何告警、留著無害,但舊版健檢會把它們算進新增告警的放行條數、舊版 `--ack --all` 會一起標;治理帳閘名 `contract-diff` 的事件留著;設定檔的 `contract_diff` 區塊舊版不讀。
- **文件**:採用說明那一節、SKILL.md〈參考檔〉那半句與 06 指令頁那一列一起還原。
- **殺傷力**:下面每一樣各拿掉一次,對應的測試要翻紅——離開碼與內容核對(S6)、沒比到擋(S4、S5)、讀 git 物件不讀工作目錄(S15)、分岔點基準(S16)、`specs` 兩種來源(S11、S37、S38)、三版取最嚴(S10)、帶 `--allow-external-refs=false`(S18、S40)、認 OpenAPI 3(S41)、檔案模式(S42)、編號相同先於大小上限(S44)、淺層不當沒有基準(S45)、共用預算(S43)、找工具先用 repo 根(S46)、問版本帶暫存工作目錄(S7)、彙總優先序(S47)、刪除判破壞(S13)、指紋不含行號(S19)、分桶與 `--ack --all` 跳過(S20)、例外分階段(S23)、工作目錄移到暫存(S24)、中止收尾(S25、S50)、掛鉤對映(S26)。

## 要人裁

每一項都是起草者自定、待使用者複核,除非另外註明。**編排者 2026-12-11 定的方向(照做;都是編排者定,待使用者複核)**,預期值表的「編排者方向 N」指這裡圈起來的第 N 項:①新指令 `lumos contract-diff`。②預設關;`contract_diff.gate` 之外加 `specs`。③不替專案建置,比兩個 git 版本。④離開碼 1 擋;WARN 只印;102 等與逾時擋;沒裝不擋。⑤放行走 `lint-waive`。⑥什麼算破壞照 oasdiff 預設(兩個建議值見第 12 項)。⑦範圍不含事件格式、gRPC、Pact、產文件。⑧新加的文件(基準沒有、被推那一版有)不比、印一行、記本機帳 `passed`(編排者定,待使用者複核)。

**還開著的**:
1. **文件被刪**:建議擋(判成一筆 `lumos-document-removed`,可放行)。理由:刪掉整份契約對呼叫端等於刪掉所有端點;真的要退役一個服務,放行一次留理由就好。另一案:只提醒——代價是誤刪設定列的文件時無聲。
2. **被推那一版列的文件兩版都不存在**:建議擋(沒比到)。理由:路徑打錯時整道等於沒開。代價:剛接入、文件還沒提交的專案一開就被擋,要先提交文件再開。只有基準那一版列的不擋(範圍 3)。
3. **基準**:有分岔點用分岔點、沒有可比的主線(含推主線)用遠端舊值、遠端舊值全零而不是淺層就不比;演算法見第 18 項。另一案:一律用遠端舊值(只比這次推送新增的那一段)——代價是用環境變數略過一次之後,同一筆破壞不會再報。再一案是 oasdiff 官方 Action 的做法:比目標分支最新一版——代價是主線上別人的改動會算到這次推送頭上。
4. **指紋粒度**(編排者 2026-12-11 定,待使用者複核):規則代號、方法、API 路徑、文件路徑、`text` 說明五欄,不用工具自己的 `fingerprint` 欄(沒查證跨版本穩不穩),但照印。代價:oasdiff 升版改了說明字樣,舊放行要重放(限制⑪)。原本的四欄案會讓同端點同規則的兩個欄位共用一個指紋。
5. **只收單檔文件、外部參照交給工具拒絕**(編排者 2026-12-11 依設計審第 1 輪定,待使用者複核):定版叫法帶 `--allow-external-refs=false`,工具回 123 判沒比到;lumos 自己不掃 `$ref`。代價:用外部參照拆檔的專案用不了(限制⑥)。另一案:把文件所在資料夾整個取出來、允許相對檔案參照——多一套取檔邏輯,網址參照照樣要擋。
6. **YAML 要不要收**:建議收(其他語言的專案常手寫 YAML);認 OpenAPI 3 在 YAML 上只是行首比對,判不出的一律沒比到(限制⑫)。另一案:這一版只收 JSON。
7. **沒比到的帳種類**:建議沿用 `not-scanned`(同一個意思,統計可以一起看);另一案新開 `not-compared`(字面較準,多一個種類要登記)。
8. **名字**:`lumos contract-diff`、`contract_diff`、`LUMOS_SKIP_CONTRACT_DIFF`、閘名 `contract-diff`、指紋前綴 `contract:`、自己那幾支函式的前綴 `_cd_` 都是暫定。另一案 `api-contract-diff`(以後接 gRPC 時字面不準)或 `openapi-diff`(撞到 OpenAPITools 的工具名)。
9. **`lint-waive --ack --all` 不含 `contract:`**:建議比照 `secret:`。代價:人要逐筆 `--ack`。
10. **AI 在沒有終端時能放行破壞性改動**:照既有行為(記成 AI 放的、立刻生效,事後印「還沒人看過」)。建議照既有;改動可以再改回來,比秘密外洩可逆。
11. **最低版本 1.43.0**:只實跑過這一版(2026-12-10 發行);三個等級的數字已實跑確認(實測 E7)。另一案放寬到更舊——要逐版確認 `--fail-on`、離開碼與 `--allow-external-refs` 沒變,而且不能低於 1.18.1(外部參照公告的修正版)。
12. **兩個破壞性建議值**(回應新增欄位不算、列舉新增值算):跟 oasdiff 預設一致,這一版不另設定;使用者要改成 Azure 那種「回應新增欄位也算破壞」時,要多一個改等級的設定鍵,這份沒做。
13. **線上檢查不跑**:建議不跑(CI 只為測試裝 oasdiff)。另一案:CI 只印不擋。
14. **預設關**:建議關(專案明寫才開),比照秘密掃描。
15. **依賴秘密掃描**:已解,秘密掃描已在主線、要叫的函式都在(留著編號免得後面的引用錯位)。
16. **`specs` 分兩種來源**(編排者 2026-12-11 依設計審第 1 輪 Z1、B5 與第 2 輪 C2 定,待使用者複核):被推與基準兩版列的照四格判;遠端舊值與主線那幾版列的,兩版都有這支檔才比,只有一版有或都沒有就不比不印。代價:主線把一支文件從清單拿掉之後,還沒合主線的舊分支若改了那支文件照樣會比(基準那一版還列著它);只有主線列的文件在分支上被刪不判破壞(限制⑦)。另一案:只看被推與基準兩版——主線開閘而分支在開閘前切出時無聲放行(C2)。
17. **工具設定一律隔離、絕不帶 `--open`**(編排者 2026-12-11 依實測定):專案沒辦法用 `.oasdiff.*` 調整這道閘的判定,只能逐筆 `lint-waive`;要改「什麼算破壞」的等級,得另開設定鍵(第 12 項)。
18. **舊版取法**(編排者 2026-12-11 定,待使用者複核;範圍 3〈舊版取法〉):直接叫 `_push_range_start` 並把舊值給全零,照它回的 None、`_PUSH_START_UNKNOWN`、空樹、提交編號四種分成「已在主線上不比」「沒比到」「改用遠端舊值」「用分岔點」;不用 `_rg_fork_point`(三種情況都回 None、分不出來),也不用 `_pitfalls_pushed_mainline`(tag 算主線)。要人看的取捨:①推主線不靠判斷「是不是主線」,而是靠 `_push_mainlines` 跳過被推的那條、落到「沒有可比的主線」;遠端同時有 main 與 master 時,推 main 會拿 master 的分岔點當基準。②沒有可比的主線而遠端舊值本機找不到時,不分推的是不是主線,一律判沒比到(擋,叫人 `git fetch`)。另一案:這種情況判「沒有基準」放行——代價是 force push 之後那一次整道不比。③淺層而算不出分岔點判沒比到(編排者 2026-12-11 依設計審第 1 輪 B3 定,待使用者複核);另一案照 Room 守衛記 `skipped-env` 放行——代價是淺層 CI 或淺層複製的首推整道無聲不比。
19. **閘開著時每次都記一筆帳**(編排者 2026-12-11 定,待使用者複核;〈結果種類〉):三種不比都記本機帳 `passed`、用 `why` 分開。另一案:只有沒有基準與新加的才記——代價是哪些情況記、哪些不記要另外記規則,統計時分不出「沒跑」與「跑了沒東西」。
20. **單檔上限 2 MiB 要不要開設定鍵**(編排者 2026-12-11 定:先不開,理由是不加設定鍵,待使用者複核):沿用 `_VAULT_SAFE_FILE_MAX`。設計審第 1 輪資源席實測:每個約 380 位元組的簡單端點,約 5000 個碰到 2 MiB(8000 個是 3.0 MB);真實文件帶描述與範例,一千多個端點就可能超過。超過而有改動的推送一律沒比到,出路只有單次略過或 `warn`。另一案:開 `contract_diff.max_bytes`——多一個設定鍵與它的驗證。
21. **`Systems/secret-scan` 只加一句連結**(編排者 2026-12-11 依第 2 輪換形狀改定,待使用者複核;原本「共用骨架的家、改它的負責範圍」撤掉):不抽共用,秘密掃描那篇的負責範圍不動,只加一句「[[Systems/contract-diff]] 直接重用 `_ss_spawn_wait`、`_ss_tool_rc`、`_ss_state_load`、`_ss_state_save`、`_ss_spent` 等函式」並列名,改那幾支函式的人看得到還有誰在叫。這道閘的時間、設定讀法的 WHY 都寫在 Systems/contract-diff。
22. **局部複製照讀**(起草者定,待使用者複核):局部複製的版本庫裡,問大小與讀內容會讓 git 自己連遠端抓缺的物件(限制⑱);這一版照讀,不判沒比到。另一案:先問既有的 `_git_partial_clone`,是局部複製就判沒比到(回頭條件與規格閘紅燈版讀舊版本前就是這樣不讀)——代價是局部複製的專案每次有改到文件的推送都被擋。
23. **時間預算改成整次推送共用**(編排者 2026-12-11 依設計審第 1 輪定,待使用者複核):`contract_diff.budget_sec` 預設 60 秒、`--push-state` 跟秘密掃描分開一支檔;原本「每支文件 20 秒、不收 `--push-state`」撤掉。
24. **彙總優先序**(編排者 2026-12-11 定,待使用者複核):有破壞 > 沒比到 > 沒檢查 > 乾淨;有破壞而同時有沒比到記 `blocked`、`extra.not_compared` 記支數。
25. **第 2 輪換形狀:不抽共用骨架**(編排者定,待使用者複核):拿掉抽共用與「秘密掃描留舊名」的設計,這道閘直接叫秘密掃描既有的函式、設定讀法自己寫一支,第三道同形狀的閘出現才抽(〈重用〉)。另外同一輪定的:只有共用預算用完才記 `timed_out`;問版本不吃共用預算;RETIRE-IF 寫不進度量文法的改人裁、不擴文法;不加 `_metric_gate_off` 分支。另一案:照第 1 輪抽成 `_pushgate_*`——第 2 輪六條發現都在那個接縫。

## 審計修正紀錄

- 首輪前掃(2026-12-11):15 條命中全折——未定義兩條(`--keep-going`、`--include-checks`)、壞引用兩條、自相矛盾四條(設定近名、`lands_in`、結果種類、不比的記帳)、對程式現況的宣稱七條(秘密掃描已合併、分岔點三種回傳、主線判斷、放行事件的 scope、環境變數只能逐名拿掉、兩處否決引句);舊版取法改寫成正式發現 P1 交設計審第一輪。留痕:`governance/review-reports/csharp介面契約差異閘/r1-intake.md`。
- r1(2026-12-11,6 席):55 條/blocking 10/文件清單改成只看被推與基準兩版、外部參照交工具旗標拒絕、先認 OpenAPI 3 與檔案模式、時間預算改整次推送共用並換掉讀檔法,其餘 45 條補進範圍、限制、連帶守衛與條款,全折。
- r2(2026-12-11,6 席):34 條/blocking 9/換形狀——不抽共用骨架、直接叫秘密掃描既有函式(拿掉 `_pushgate_*` 與舊名包裝,S28 刪掉),文件清單加「別版列的兩版都有才比」,`operation`、`path` 改選填,只有共用預算用完才記逾時,RETIRE-IF 改用度量文法收的寫法與人裁;其餘補進範圍、限制、連帶清單與預期值表,34 條全折。換形狀的理由:第 1 輪 10 條重大折完計劃從 505 行長到 675 行,第 2 輪 9 條重大幾乎都落在第 1 輪新寫的共用骨架、共用狀態檔、文件清單與撤除條件上,同類連兩輪就整類拿掉,不再補機制(三次法則;〈重用〉、要人裁第 25 項)。抽共用的六條接縫(H1、I1、H2、E2、U5、C5)留給日後第三道閘出現時照著寫。
- r2 新加機制的最小解:這一輪沒有新設定鍵、新帳欄、新指令或旗標、新共用函式。設定讀法 `_cd_cfg_parse` 與三版合併 `_cd_settings` 是這道閘自己的函式,取代第 1 輪的共用版,最小解(直接叫 `_ss_cfg_parse`)不夠:它寫死 `secret_scan` 區塊、先驗 `budget_sec` 再看 `gate`。
- r3(2026-12-11,6 席):32 條/blocking 2/問版本的先後與工作目錄寫死(沒裝只找工具、不建暫存;找到才 `_lint_wt_begin` → `mkdtemp` → 問版本帶 `cwd=暫存/cwd`,S7 釘住),〈回退〉刪掉「停用版」階段與它專屬的 S32(照字面做會讓四十多支綁定測試整批紅、停用版自己推不出去;刪掉就夠,單次略過、專案關閘、整包還原三條本來就走得通,不需要不改測試的停用開關),其餘 27 條補字句(含 5 條同處重複),3 條附理由放行;沒有換形狀。
- r3 新加機制:沒有新設定鍵、新帳欄、新指令或旗標、新共用函式;`_cd_ai_note` 是取代不能叫的 `_ss_ai_note` 的同形一支,`_CD_PPC_REG` 只是測試總檔裡的字樣常數。
- 席報告與收貨處置表:`governance/review-reports/csharp介面契約差異閘/`(r1-*-sonnet.md、r2-*-sonnet.md、r3-*-sonnet.md 各六份,r1-intake.md、r2-intake.md、r3-intake.md)。
- r1 新加機制的最小解:①`contract_diff.budget_sec` 與 `--push-state`——最小解是每支文件 20 秒常數,但上限是 ref 數乘文件數乘 20 秒、沒有總上限,秘密掃描已否決每個 ref 各自計時,所以照它共用(新鍵與旗標都照秘密掃描的同形,不另創);②`extra.not_compared`——最小解是有破壞時只記 `blocked`,但同一次另有沒比到的文件就從帳上消失,RETIRE-IF 第②條數 `not-scanned` 時會少算;③認 OpenAPI 3——不是新鍵、新帳欄或新旗標,最小解(交給工具)實測對 Swagger 2.0 回 `[]` 判乾淨。外部參照由 lumos 自掃改成工具旗標、讀檔改用既有函式,這兩組是拿掉自建的東西。
