---
type: project
status: todo
created: 2026-12-11
updated: 2026-12-11
tags:
  - type/project
  - status/todo
  - scope/guards-gates
lands_in:
  - Systems/contract-diff
  - Systems/secret-scan
  - Systems/pitfalls-lint-adapter
  - Systems/bound-tests-gate
  - Systems/hook逾時預算
  - Systems/csharp規則包
  - Systems/reversibility-governance-ledger
related:
  - "[[Projects/CSharp架構與流程補強_調研]]"
  - "[[Projects/秘密掃描與套件弱點接進推送前_計劃]]"
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Systems/room-guard]]"
  - "[[Systems/test-guard]]"
  - "[[Issues/推送前其他閘的範圍在合過主線時會多算]]"
---
# CSharp介面契約差異閘_計劃

> 調研 [[Projects/CSharp架構與流程補強_調研]]〈四個機制〉第 1 個的設計(草稿,還沒審、程式一行都沒寫)。**會改 `scripts/lumos` 與推送前掛鉤 `scripts/hooks/pre-push`,屬守衛面,風險判高,要走完整設計審。** 骨架整套沿用「推送前掃秘密」([[Projects/秘密掃描與套件弱點接進推送前_計劃]],下面叫秘密掃描;已在主線,家是 [[Systems/secret-scan]])。標 ⚠ 的是沒驗過的。

## 摘要

- **做什麼**:新指令 `lumos contract-diff`。專案在 `.lumos/config.json` 宣告幾支已提交的 OpenAPI 文件路徑;推送前掛鉤對每個被推的 ref 叫它一次,它把每支文件的「舊版」與「這次要推的那一版」從 git 物件取出來,交給 oasdiff 比,確定會弄壞呼叫端的改動就擋。
- **舊版是哪一版**:被推那一筆跟遠端主線有分岔點 → 分岔點;已在主線上 → 不比;沒有可比的主線(推的就是主線,或遠端沒有主線)→ 遠端舊值;手動跑 → 使用者給的起點。演算法在範圍 3〈舊版取法〉。
- **結果分十二種**(完整表在〈結果種類〉):會擋的是**有破壞**(印每一筆的規則代號、端點、說明與放行指令)與**沒比到**(工具在,卻證明不了比完:載入失敗、逾時、輸出讀不懂、設定列的文件兩版都找不到);**沒檢查**(oasdiff 沒裝或版本太舊)不擋、印一行、記本機帳;**關掉**(環境變數單次略過)留帳;其餘是乾淨、沒開、只提醒、三種不比(已在主線上、沒有基準、沒有要比的)、用法錯、被訊號中止。WARN 等級只印不擋。專案沒開時推送前一個字都不印。
- **不讓被掃的 repo 改掉工具行為**:oasdiff 會自動讀目前目錄的 `.oasdiff.*` 設定檔(實測 E4),設定檔能改輸出格式、門檻、忽略清單,甚至打開上傳到外部網站的 `open`。閘一律在自己的暫存資料夾跑、帶 `--config <暫存裡的空檔>`、拿掉 `OASDIFF_` 開頭的環境變數、絕不帶 `--open`。
- **不替專案跑建置**:閘只比已提交的文件。程式改了而文件沒重產、沒提交,閘看不出來(限制①,〈照實講的限制〉)。
- **什麼算破壞**:照 oasdiff 預設。使用者 2026-12-11 說「先用你的建議」的兩個建議值剛好跟預設一致(回應新增欄位不算破壞;回應列舉新增值算破壞、可用 `x-extensible-enum` 標成可成長),所以這一版不帶任何改等級的旗標;兩點仍標待使用者複核。
- **確定要做的破壞**:走既有的 `lumos lint-waive <指紋> --note`,指紋前綴 `contract:`,不另開放行檔。

## 白話

服務之間靠一份「我收什麼、回什麼」的說明書(OpenAPI 文件)講好怎麼呼叫。改程式時把說明書上的欄位刪掉、改型別、加必填,呼叫的那一方上線就會壞,而且常常是別的團隊、別的服務先壞。這道閘做的事很笨:把說明書的舊版跟新版擺在一起,請專門的比對工具挑出「舊的呼叫方會被弄壞」的改動,有就先擋下來,問一句「你確定嗎?確定就留個理由」。

它不讀程式,只讀說明書。所以說明書要由建置自動產、而且跟著提交;說明書沒更新,它就什麼都看不到。

## 為什麼

- 調研〈服務契約〉一節的結論:HTTP 契約用「建置時產 OpenAPI、再用 oasdiff 跟主線比」當差異閘;本工具鏈現在沒有任何一道看契約形狀的閘。
- Serbout 與 Pautasso(ICWE 2024,3,075 個 Web API)只能引成「多數 API 歷史中出現破壞性改動、很多沒透過版本號告知」的動機,不能引成對呼叫端影響的量測(調研〈證據等級〉)。
- 上了遠端的破壞性改動可以再改回來,但呼叫端可能已經照新版部署;越晚發現越貴,所以放在推送前。

## 用詞

| 詞 | 意思 |
|---|---|
| 文件 | 專案在設定裡列的一支 OpenAPI 文件(JSON 或 YAML),是 repo 裡已提交的檔 |
| 舊版、新版 | 同一個路徑在「基準那一筆提交」與「被推那一筆提交」各自的內容,一律從 git 物件讀 |
| 有破壞 | oasdiff 在 ERR 等級報出至少一筆、而且沒被放行 |
| 沒比到 | oasdiff 在、卻證明不了這次比完(離開碼不對、逾時、輸出讀不懂、設定讀不懂、文件兩版都找不到、文件有外部參照、lumos 自己出錯而已知閘開著) |
| 沒檢查 | 機器的狀態:oasdiff 沒裝、版本讀不出或太舊、問版本連兩次逾時、還不知道閘開沒開時 lumos 自己出錯 |
| 三版 | 被推那一版、遠端舊值那一版、遠端主線在本機的追蹤版(比照秘密掃描〈設定〉) |

## 實測(2026-12-11,macOS arm64;E1 到 E3 沿用調研〈實跑印證〉,E4 是編排者實跑,E5 是編排者讀 help)

- E1:oasdiff v1.43.0,新增必填請求欄位、請求欄位改型別、回應列舉新增值、刪端點、刪必填回應欄位 → 離開碼 1;刪選填回應欄位、新增選填請求欄位、只改描述 → 離開碼 0;載入失敗 → 102;0.073 秒。**沒構造出 WARN 等級的案例。**
- E2:Microsoft.Extensions.ApiDescription.Server 9.0.16 讓 `dotnet build` 寫出 JSON,改 DTO 刪必填欄位後餵 oasdiff 離開碼 1;Homebrew dotnet@9(9.0.117)缺 dll、建置離開碼 140。
- E3:asyncapi diff 對 payload 破壞全標 unclassified、離開碼 0 → 事件格式不進這道閘。
- E4(編排者實跑 oasdiff 1.43.0,單一二進位):
  - `--format json` 輸出 JSON 陣列,每筆欄位:`id`(規則代號,例 `new-required-request-property`)、`text`(英文說明,含欄位名)、`level`(**數字**,3 是 error;warning 與 info 的數字這次沒測到)、`operation`(例 `POST`)、`operationId`、`path`(例 `/orders`)、`section`、`revisionSource`(檔名、行、欄的位置)、`fingerprint`(工具自己給的短雜湊,例 `00121fc142c4`;由什麼算出、跨版本穩不穩沒查證)。下面用 ERR、WARN、INFO 稱呼三個等級。
  - 沒有改動、或只改描述:輸出 `[]`、離開碼 0。
  - **不帶 `--fail-on` 時,有破壞也回離開碼 0**;帶 `--fail-on ERR` 才回 1。
  - 文件語法壞掉:標準錯誤印 `Error: failed to load revision spec from …`,離開碼 102。
  - **工具會自動讀目前目錄的 `.oasdiff.*` 設定檔**:目前目錄放一支 `.oasdiff.yaml` 寫 `fail-on: ERR`、`format: yaml`,不帶旗標跑,輸出變 YAML、離開碼變 1。help 原文:`--config string   path to config file (overrides .oasdiff.* lookup; can also use the OASDIFF_CONFIG env var)`。`--config <空檔>` 會蓋掉自動查找(同一目錄下離開碼回到 0、輸出回文字格式)。
  - help 有 `--open`:「after printing the breaking changes, encrypt the comparison and upload it to oasdiff.com, then open the side-by-side…」——會把比對內容上傳到外部網站。
  - help 還列了三個指向放行或改等級設定檔的旗標(`--err-ignore`、`--warn-ignore`、`--severity-levels`)、`--flatten-allof`、`--auto-upgrade`、`--filter-extension`;輸入可以是檔案路徑、URL、git ref(例 `main:openapi.yaml`)或 `-`(標準輸入)。
  - `oasdiff --version` 印 `oasdiff version 1.43.0`。
- E5(2026-12-11 編排者再讀 oasdiff 1.43.0 的 `breaking --help`,只讀說明、沒跑比對):
  - **沒有 `--include-checks` 這個旗標**(`breaking`、`changelog`、`diff` 三個子命令的 help 都沒有)。
  - 有 `--allow-external-refs`,說明原文「allow external $refs in specs; disable to prevent SSRF when processing untrusted specs (default true)」——預設會跟著外部參照去讀;這一版照範圍 3 先擋外部參照、不叫工具,不靠這個旗標(待補②的實跑照做)。
  - 有 `--fetch`,說明原文「fetch missing git revisions from the 'origin' remote (writes objects to your local repo)」;只在輸入是 git ref 時有意義,這道閘不用 git ref 輸入。
- **實作前還要補的實跑**(結果寫進一篇 Verification,跟這裡不同就先改計劃):①WARN 與 INFO 的 `level` 數字(用 `changelog` 子命令實跑確認 1、2、3 的對應);②文件有外部參照(相對路徑、網址)時 oasdiff 會不會去讀檔或連網;③造一個 WARN 等級的案例。已由 E4 回答的:欄位名與等級寫法(ERR 部分)、問版本的旗標與輸出、沒有改動時是空陣列、會讀目前目錄的設定檔與 `OASDIFF_CONFIG`(家目錄那一層沒測,一律蓋掉)。

## 範圍

1. **新指令 `lumos contract-diff`**
   - 叫法:推送前模式 `lumos contract-diff --diff <遠端舊值>..<被推的那一筆> --push-remote <遠端名> --pushed-ref <遠端 ref>`(跟秘密掃描、Room 守衛同一組參數);手動模式 `lumos contract-diff --diff <起點>..<終點>`。不收 `--push-state`:oasdiff 實測 0.07 秒,不需要整次推送共用的時間預算。
   - 判定順序(原則照秘密掃描:先知道閘有沒有開、有沒有被略過,才做任何會擋人的事):①參數形狀,錯是用法錯(離開碼 2);②讀設定(範圍 2),算出是關 → 推送前什麼都不印、不記帳、離開碼 0,手動印一行「這個專案沒開介面契約差異閘」;③環境變數 `LUMOS_SKIP_CONTRACT_DIFF=1`(只認 1)→ 關掉,印一行、記 `skipped-env`、離開碼 0;④解出被推那一筆,解不開 → 沒比到;⑤設定讀不懂 → 沒比到;⑥算基準(範圍 3〈舊版取法〉),已在主線上或沒有基準 → 印一行、記本機帳 `passed`、離開碼 0,git 查詢失敗或遠端舊值本機找不到 → 沒比到;⑦逐支文件取舊版與新版(範圍 3),全部不用比(每支不是兩版相同就是新加的)→ 印一行、記本機帳 `passed`、離開碼 0;⑧找工具、問版本 → 沒裝或太舊是沒檢查;⑨逐支叫工具(範圍 4);⑩彙總:任一支有破壞或沒比到 → 擋(`warn` 模式改成提醒),否則乾淨。
   - **每支文件都比完再彙總**:一支文件沒比到或有破壞,其餘文件照樣比完,最後一次彙總印出、記一筆帳;不在第一支就停。這是指令本身固定的行為,不開旗標(`--keep-going` 是 `lumos code-loop check` 的旗標,推送前掛鉤帶它叫 code-loop check,意思是那六道判定都跑完、擋下全列出來;秘密掃描沒有這個旗標,這道閘也不收)。
   - 離開碼:0 乾淨、沒開、關掉、只提醒模式、三種不比(已在主線上、沒有基準、沒有要比的);1 擋;3 沒檢查;2 用法錯;被訊號中止是 128 加訊號編號(照秘密掃描在共用 `_lint_wt_begin` 加的選用參數)。
   - 最外層接例外分三種(照 `cmd_secret_scan`):設了略過 → 照略過記;還不知道閘開沒開 → 沒檢查、不擋;已知開著 → 沒比到、擋。
   - 暫存資料夾:`tempfile.mkdtemp` 建在系統暫存區,底下 `base/`、`rev/`、空的 `cwd/`;正常、例外、Ctrl-C、SIGTERM、SIGHUP 都刪(登記進既有的工作樹登記表);只有 SIGKILL 或斷電會留下。
   - 治理帳:閘名 `contract-diff`(登記進 `_KNOWN_GATES`);哪一種結果記哪一種、進哪一本帳,以〈結果種類〉那張表為準。擋下記 `blocked`,沒比到記 `not-scanned`(沿用秘密掃描的種類名,見要人裁第 7 項),只提醒記 `warned`,略過記 `skipped-env`;沒檢查記 `skipped`,乾淨與三種不比(已在主線上、沒有基準、沒有要比的)都記 `passed`,這兩種進本機帳(`contract-diff` 配 `skipped`、配 `passed` 登記進 `_GOV_LOCAL_PAIRS`;寫入點照秘密掃描寫成字面,既有的 `t_gov_split_pairs_drift` 照字面找)。`extra` 記 `{"breaking": n, "warnings": m, "documents": k, "compared": c}`;`passed` 另帶 `"why"`:`clean`、`on-mainline`、`no-base`、`nothing-to-compare` 之一。

2. **設定** `.lumos/config.json` 的 `contract_diff` 區塊:`{"gate": "block", "specs": ["src/Orders.Api/openapi/Orders.Api.json"]}`。
   - `gate` 的值與讀法跟 `secret_scan.gate` 同形:`block`、`warn`、`off`,三版取最嚴;嚴格 UTF-8 加 JSON 解碼,不靠找字樣。**鍵名精確比對**:只有 `contract_diff` 這個鍵算數;近名的鍵(例 `contract-diff`、`contractDiff`、少一個字或兩字對調)只印一行提醒、那一版照沒開判,跟秘密掃描 `_ss_cfg_parse`、`_ss_cfg_hint` 的做法一樣(提醒用的近名判準把大小寫、底線、連字號拿掉再比,但那只決定要不要提醒,不決定開沒開)。
   - `specs`:`gate` 是 `block` 或 `warn` 時必有,1 到 50 個字串;每個是 repo 相對路徑、用 `/` 分隔、不以 `/` 開頭、不含 `..` 段、副檔名是 `.json`、`.yaml` 或 `.yml`(大小寫不分)。任一條不合 → 那一版讀不懂。
   - **要比的文件 = 被推那一版的 `specs` ∪ 三版裡其他讀得懂的版本的 `specs`**:在分支上把一支文件從清單拿掉,要等那個改動上了遠端主線才算數(跟 `gate` 取最嚴同一個理由)。
   - 讀不懂的判法照 `_ss_settings`:被推那一版讀不懂而其餘讀得懂的都沒開 → 沒比到;基準或主線那一版讀不懂 → 略過那一版、印一行提醒。

3. **基準與取檔**
   - **舊版取法(推送前模式)**。掛鉤交來三樣:遠端名、被推的遠端 ref(`refs/heads/X` 或 `refs/tags/Y`)、`--diff <遠端舊值>..<被推那一筆>`(遠端舊值可能全零、也可能本機找不到;掛鉤不先濾)。只用既有函式的實際行為,不新寫函式:
     1. 叫 `_push_range_start(根, 全零, 被推那一筆, 遠端名, 被推的 ref)`,**舊值刻意給全零**,只問「跟主線的分岔點」。`_rg_fork_point` 推送模式也是這樣問,但它把下面 a、b、c 三種都收成 None、分不出來,所以這裡直接叫 `_push_range_start`、看它的原始回傳值。主線候選由它內部的 `_push_mainlines` 給:`<遠端>/HEAD`、`main@{upstream}`、`master@{upstream}`、`<遠端>/main`、`<遠端>/master` 裡找得到的,**跳過指到 `refs/remotes/<遠端>/<被推的分支>` 的那一條**;推 tag 時被推的不是 `refs/heads/`,一條都不跳過。
     2. 照回傳值分:
        - a. `None`(被推那一筆已在某個主線候選上)→ **不比:已在主線上**,印一行(帶它給的說明)、記本機帳 `passed`、離開碼 0。
        - b. `_PUSH_START_UNKNOWN`(查主線候選、候選指到哪條分支或分岔點時 git 跑不起來或逾時;舊值給全零,這一步不查舊值)→ **沒比到**,印它給的說明。
        - c. `_EMPTY_TREE_SHA`(沒有可比的主線:推的就是主線而候選只剩它自己被跳過的那條、遠端根本沒有主線、或跟主線沒有共同祖先;舊值給全零時 `_push_no_mainline` 回的就是空樹)→ 改用遠端舊值:舊值全零 → **不比:沒有基準**,印一行、記本機帳 `passed`、離開碼 0;用 `_push_rev` 問舊值,查詢失敗 → **沒比到**;找不到 → **沒比到**,訊息叫人先 `git fetch <遠端>`;找得到 → 基準 = 遠端舊值。
        - d. 一個提交編號 → 基準 = 這個分岔點(`_push_pick_base` 在舊值給全零時回歷史最長的那個分岔點)。
     3. 所以不另判「推的是不是主線」:推主線時候選把它自己跳過、走 c 用遠端舊值;推功能分支與推 tag 走 a 或 d。**不用 `_pitfalls_pushed_mainline`**:它把 tag 一律當主線(那支函式的用途是「推送只跑受影響測試」那邊寧可跑全套),跟這裡「推 tag 跟推功能分支同一條路」相反。
   - 手動模式:基準 = `--diff` 的起點;起點或終點解不出提交是用法錯。
   - 刪除遠端 ref 時掛鉤在迴圈開頭就跳過(本機那一筆全零),這道閘不會被叫到。
   - 每支文件用 `_residual_blob_at` 讀兩版(分得出「那一版沒有這支檔」與「git 讀不出」),不讀工作目錄:
     - 兩版物件編號相同 → 不叫工具。
     - 基準沒有、被推那一版有 → 新加的,不比,印一行「新加的文件,這次沒有舊版可比」。
     - 基準有、被推那一版沒有 → 文件被刪,判有破壞(規則代號 `lumos-document-removed`),可放行(要人裁第 1 項)。
     - 兩版都沒有 → 沒比到,點名那條設定(要人裁第 2 項)。
     - git 讀不出 → 沒比到。
     - 任一版超過單檔讀取上限(沿用 `_VAULT_SAFE_FILE_MAX`)→ 沒比到。
   - 寫進 `base/` 與 `rev/` 時檔名一律換成 `openapi` 加原副檔名(不用原路徑,原路徑可能很長或帶奇怪字元)。
   - **外部參照**:這一版只收單檔文件。叫工具前看兩版內容:JSON 文件解開後走訪每個 `$ref`,YAML 文件逐行比 `$ref:` 後面的值;有任何一個不以 `#` 開頭 → 沒比到,訊息講「這一版只支援單檔文件(找到外部參照 …),請產成單檔」,不叫工具(要人裁第 5 項)。理由:只取一支檔進暫存,相對參照必定載入失敗;網址參照可能讓推送時連網(〈實測〉待補②沒做之前當成會;E5 讀到 `--allow-external-refs` 預設是開的)。

4. **叫工具與判讀**
   - 找工具照秘密掃描:PATH 上找 `oasdiff`;解出來在專案裡、或 PATH 有相對項 → 沒檢查。最低版本 1.43.0(只實跑過這一版,要人裁第 11 項);問版本用 `oasdiff --version`,從 `oasdiff version 1.43.0` 這種輸出取版本號,上限 5 秒、逾時再問一次。
   - 定版叫法:`oasdiff breaking <base/openapi.x> <rev/openapi.x> --fail-on ERR --format json --config <暫存>/empty.yaml`,工作目錄是暫存的空資料夾 `cwd/`,`empty.yaml` 是 lumos 建的 0 位元組檔。每支文件上限 20 秒(常數,不開設定鍵)。
   - **隔離工具設定**(實測 E4):①工作目錄不在專案裡,自動查找的 `.oasdiff.*` 找不到專案的;②一律帶 `--config` 指到空檔,蓋掉自動查找(家目錄或其他位置那一層也一起蓋掉);③交給工具的環境拿掉所有 `OASDIFF_` 開頭的變數(含 `OASDIFF_CONFIG`):`_lint_spawn` 的 `env_edit` 是「(要加的 {名: 值}, 要拿掉的名字清單)」,只能逐名拿掉、不認前綴,所以呼叫端每次叫工具前先從 `os.environ` 列出 `OASDIFF_` 開頭的名字,當成要拿掉的清單交給它。三樣都要,少一樣就有一條路讓 repo 或機器設定改掉判定。
   - **絕不帶**:`--open`(上傳比對內容到 oasdiff.com;空設定檔也是為了擋「設定檔裡開 open」)、`--err-ignore`、`--warn-ignore`、`--severity-levels`、`--flatten-allof`、`--auto-upgrade`、`--filter-extension`、`--fetch`(都是 E4、E5 在 1.43.0 的 help 讀到的)。輸入只給暫存資料夾裡的兩個檔案路徑,不用工具的 git ref、URL、標準輸入三種輸入。專案的放行只走 `lint-waive`。
   - 判讀(每支文件):
     - 離開碼 0 或 1 → 讀標準輸出,要是 JSON 陣列;每一筆要有字串的 `id`、`text`、`operation`、`path` 與整數的 `level`,`level` 要是 1、2、3 之一(3 是 ERR,實測;1、2 誰是 WARN 誰是 INFO 實作時以 `changelog` 實跑確認,對不上就判沒比到);不是 → 沒比到。`fingerprint` 欄有就照印,沒有不算錯。
     - **離開碼與內容要對得上**(實測不帶 `--fail-on` 時有破壞也回 0,所以只看離開碼不夠):離開碼 1 而陣列是空的、沒有 level 3、或解析不了 → 沒比到;離開碼 0 而陣列裡有 level 3 → 沒比到。
     - 離開碼 101、102、103 → 沒比到,訊息分別帶「旗標錯」「文件載入失敗」(實測:標準錯誤是 `Error: failed to load revision spec from …`)「找不到檔」與工具最後一行(消毒過、最多 200 字)。其他離開碼、開不起來、被訊號結束 → 沒比到。
     - 逾時 → 收掉工具的程序群組,沒比到。
     - ERR 的每一筆算指紋(範圍 5),放行過的不算;剩下的就是有破壞。WARN 的每一筆印成提醒,不擋、不算指紋。INFO 不印。
   - 印法(三段式):第一行走 `_say_block`(擋)或「提醒:」(只提醒);出路印在清單前面(改回來、放行、這一次略過、整個專案先只提醒);清單每支文件最多列 20 筆,每筆兩行:`[規則代號] 方法 API路徑 — 說明(工具指紋 xxx)`(各欄經 `_out_clean`;工具指紋只供對照,不拿來放行),下一行是 `_lint_waive_cmd` 產生的放行指令。不轉印工具的原始輸出。

5. **放行**
   - 指紋 = `contract:` 加 sha256(規則代號、方法、API 路徑、文件路徑、`text` 說明五欄以 NUL 串起)的前 16 個十六進位字(編排者 2026-12-11 定,見要人裁第 4 項)。不含行號,文件別處改了不變;文件改名、換端點、換規則、換欄位(說明句含欄位名)就變。同一個端點、同一條規則刪了兩個欄位,是兩個指紋,放行一個不會連帶放過另一個。
   - 不直接用工具的 `fingerprint` 欄:由什麼算出、跨版本穩不穩沒查證;照印出來方便對照。
   - 五欄完全相同的幾筆合成一筆,列出筆數。
   - 放行檔沿用 `.lumos/lint-waivers.json`,讀工作目錄那一份(跟其他前綴一致)。`_lint_waivers_split` 多一桶 `contract:`;doctor 分開數;`lint-waive --ack --all` 不標這一桶(比照 `secret:`,既有問句問的是新增告警的放行);`lumos contract-diff` 自己印「AI 放的、還沒人看過」幾筆(參數化秘密掃描的 `_ss_ai_note`)。
   - **放行事件帶 scope**:`cmd_lint_waive` 寫的 `waived` 事件(閘名是新增告警閘)今天只替 `kt-situation:`、`secret:`、`choice:` 三種前綴在 `extra` 記 `scope`;這裡照 `secret:` 那一類的寫法(`cmd_lint_waive` 裡用 `key.startswith(_SS_WAIVE_PREFIX)` 判、`extra` 多帶 `"scope": _SS_GATE_NAME` 那一段)多一類:`contract:` 開頭的記 `"scope": "contract-diff"`。理由:〈RETIRE-IF〉要數這道閘的放行次數,不記就數不出來。

6. **推送前掛鉤那一段**:接在秘密掃描那一段之後,寫法照抄它:先在 lumos 原始碼找 `add_parser("contract-diff"` 字樣,找到才叫;離開碼 1 → 印逃生段(改回來或放行、`LUMOS_SKIP_CONTRACT_DIFF=1 git push`、`contract_diff.gate` 設 `warn` 要上主線才算數)並 `pp_record_block contract-diff`;128 以上 → `pp_stop_if_signaled`;其他非零 → 印一行「介面契約差異閘這次沒檢查」放行;找不到指令而被推那一版的設定有 `"contract_diff"` 字樣 → 提醒一行。CI 不接。

7. **從秘密掃描抽共用(秘密掃描的行為不變)**:見〈重用與抽共用〉;抽完秘密掃描既有測試全綠。

8. **文件與節點**:新開一篇 Systems 節點 contract-diff 管這道閘(about_code:`scripts/lumos`、`scripts/hooks/pre-push`);[[Systems/bound-tests-gate]](管推送前掛鉤裡各道閘的順序)補一行這道閘排在秘密掃描之後;[[Systems/reversibility-governance-ledger]](管治理帳分兩本與 `_GOV_LOCAL_PAIRS`)補本機帳多登記的兩種(`contract-diff` 配 `skipped`、配 `passed`);[[Systems/pitfalls-lint-adapter]](管放行檔與 `lint-waive`)補多一桶 `contract:`、`--ack --all` 不含它、放行事件多一類 scope;[[Systems/secret-scan]] 補哪些函式抽成共用、誰在用;[[Systems/hook逾時預算]] 補這一道的時間;採用說明寫進 `skills/csharp-idioms/checks-catalog.md` 新的一節〈介面契約差異閘〉(家是 [[Systems/csharp規則包]]),`skills/lumos-project-notes/commands/06-代碼審與推送.md` 加一列指令。採用說明的內容:.NET 9 以上用 Microsoft.Extensions.ApiDescription.Server 加 `OpenApiGenerateDocuments`,`OpenApiDocumentsDirectory` 指到 repo 內固定資料夾、產出的 JSON 要提交;啟動碼要能在沒有資料庫與外部設定的環境跑完;Homebrew 的 dotnet@9 會缺 dll 讓建置時產文件失敗(離開碼 140),換官方安裝的執行環境;仍用 Swashbuckle 的舊專案用 `swagger tofile`(v11 起不支援 .NET 8 與 9);回應列舉要能成長就標 `x-extensible-enum`;要求呼叫端容忍未知欄位。

## 重用與抽共用

| 既有函式 | 怎麼用 |
|---|---|
| `_gate_event_or_warn`、`_out_clean`、`_say_block`、`_lint_waive_cmd`、`_lint_waivers_load`、`_lint_waiver_ai_unacked`、`_semver_parse`、`_residual_blob_at`、`_lens_range_ok`、`_lens_full_sha`、`_anchor_repo_root`、`_push_mainlines`、`_push_range_start`、`_push_rev`、`_levenshtein_le1`、`_LINT_NEW_MODE_RANK`、`_VAULT_SAFE_FILE_MAX`、`_PUSH_START_UNKNOWN`、`_EMPTY_TREE_SHA` | 原樣叫(主線已有) |
| `_lint_spawn`(秘密掃描加的錯誤輸出與環境增減參數)、`_lint_wt_begin`(加的中止句子參數)、`_lint_wait`(從 `_choice_sg_run` 抽出) | 原樣叫(主線已有) |
| `_ss_cfg_parse`、`_ss_cfg_hint`、`_ss_cfg_at`、`_ss_settings` | 抽成以區塊名與「區塊內另外要驗的鍵」為參數的共用版;秘密掃描傳 `secret_scan` 與 `budget_sec`,這裡傳 `contract_diff` 與 `specs` |
| `_ss_spawn_wait`、`_ss_tool_rc`、`_ss_read_text`、`_ss_tool_version`、找工具那一段 | 抽成以工具名、問版本的參數、最低版本為參數的共用版 |
| `_SsNotScanned`、`_SsUnchecked` 與 `_ss_not_scanned`、`_ss_unchecked`、`_ss_say_head`、`_ss_say_skip_env`、`cmd_secret_scan` 最外層接例外 | 抽成以閘名、略過變數、訊息字樣為參數的共用版;進本機帳的兩種(`skipped`、`passed`)寫入點各閘照舊寫成字面,不併進共用版 |
| `_lint_waivers_split`、`_lint_waivers_ai_pending`、`_lint_waive_ack`、`_ss_ai_note` | 分桶改成前綴對照表,現有四桶之外多第五桶 `contract:` |
| `cmd_lint_waive` 記 scope 那一段 | 多一類 `contract:`(範圍 5) |
| `_rg_fork_point` | 不用:推送模式下它把「已在主線上」「沒有可比的主線」「git 查詢失敗」三種都回 None,這裡要分開判(範圍 3〈舊版取法〉) |
| `_pitfalls_pushed_mainline` | 不用:它把 tag 一律當主線,跟這裡推 tag 的走法相反(範圍 3) |
| `_ss_scope`、`_ss_count`、指紋、補掃、`--push-state` | 不用:這道閘比的是兩個版本的單一檔,不是一串提交 |

## 每樣接在哪一道

| 入口 | 跑不跑 |
|---|---|
| 推送前:推分支、推 tag | 跑,逐 ref 一次 |
| 推送前:刪除遠端 ref | 不跑 |
| 線上檢查(CI) | 不跑(〈不做〉) |
| 回合結束、提交前 | 不跑 |
| 手動 | 跑;沒開印一行 |

## 結果種類

一次呼叫只會落在下面一種;閘開著、沒被略過的那幾種各記一筆帳。

| 結果 | 什麼時候 | 離開碼 | 擋不擋 | 帳(種類、哪一本) |
|---|---|---|---|---|
| 乾淨 | 比完,沒有沒放行的 ERR(只有 WARN 也算,WARN 照印) | 0 | 不擋 | `passed`(why `clean`),本機帳 |
| 有破壞 | 至少一筆沒放行的 ERR,或文件被刪(`lumos-document-removed`) | 1 | 擋 | `blocked`,版控帳 |
| 沒比到 | 工具在卻證明不了比完(〈沒裝、沒比到時怎麼講〉列的各種) | 1 | 擋 | `not-scanned`,版控帳 |
| 只提醒 | `gate` 是 `warn`,而結果本來是有破壞或沒比到 | 0 | 不擋,以「提醒:」印 | `warned`,版控帳 |
| 沒檢查 | oasdiff 沒裝或太舊,或還不知道閘開沒開時 lumos 自己出錯 | 3 | 不擋 | `skipped`,本機帳 |
| 關掉 | 閘開著而設了 `LUMOS_SKIP_CONTRACT_DIFF=1` | 0 | 不擋 | `skipped-env`,版控帳 |
| 沒開 | 三版都沒開 | 0 | 不擋;推送前一個字都不印 | 不記 |
| 不比:已在主線上 | 舊版取法 a | 0 | 不擋,印一行 | `passed`(why `on-mainline`),本機帳 |
| 不比:沒有基準 | 舊版取法 c 而遠端舊值全零 | 0 | 不擋,印一行 | `passed`(why `no-base`),本機帳 |
| 不比:沒有要比的 | 每支文件不是兩版物件編號相同,就是基準沒有、被推那一版有(新加的) | 0 | 不擋,印一行(有新加的就點名) | `passed`(why `nothing-to-compare`),本機帳 |
| 用法錯 | 參數形狀不對;手動模式起點或終點解不出提交 | 2 | 掛鉤當沒檢查放行 | 不記 |
| 被訊號中止 | 比對中收到 SIGTERM 或 SIGHUP | 128 加訊號編號 | 掛鉤整支停下 | 不記(收尾只收工具與暫存) |

部分文件新加、部分有比的那一次,照有比的那幾支的結果判;新加的那幾支在輸出裡各印一行。

## 沒裝、沒比到時怎麼講

| 情形 | 判成 | 擋不擋 |
|---|---|---|
| oasdiff 沒裝、解出來在專案裡、PATH 有相對項 | 沒檢查,印一行怎麼裝(不自動安裝) | 不擋,記本機帳 |
| 版本讀不出、低於 1.43.0、問版本連兩次逾時 | 沒檢查,印讀到的版本與最低要求 | 不擋,記本機帳 |
| 離開碼 101、102、103、其他、開不起來、被訊號結束、逾時 | 沒比到,印離開碼與意思 | 擋(`warn` 只提醒) |
| 輸出不是陣列、缺欄位、等級不認得、離開碼與內容對不上 | 沒比到 | 同上 |
| 設定讀不懂(被推那一版,其餘都沒開) | 沒比到,指名被推那一版 | 同上 |
| 文件兩版都沒有、git 讀不出、超過讀取上限、有外部參照 | 沒比到,點名那支文件 | 同上 |
| 沒有可比的主線(含推主線)而遠端舊值本機找不到;算分岔點時 git 查詢失敗 | 沒比到,前者叫人先 `git fetch` | 同上 |
| lumos 自己出錯,已知閘開著 | 沒比到,印例外類別名 | 同上 |
| lumos 自己出錯,還不知道閘開沒開 | 沒檢查 | 不擋 |
| 沒有基準、已在主線上、新加的文件、兩版相同 | 不比,印一行 | 不擋;記本機帳 `passed`(why 見〈結果種類〉) |
| 只有 WARN | 乾淨,WARN 照印 | 不擋 |

「沒比到」擋的理由跟秘密掃描相同:工具在卻證明不了比完,放過等於整道無聲失效。「沒檢查」不擋:沒裝是機器的狀態,使用者的規矩是工具由人決定裝不裝。

## 照實講的限制

這道閘說「乾淨」只代表:oasdiff 的預設規則在設定列的文件的兩個已提交版本之間,沒有報出沒放行的 ERR。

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

- ⑥ **這一版只收單檔文件**;有外部參照判沒比到。YAML 的外部參照用逐行比對找,寫成流式寫法的 `$ref` 找不到,會交給工具(⚠ 工具會不會去讀檔或連網看〈實測〉待補②;E5 讀到 `--allow-external-refs` 預設是開的)。
- ⑦ **主線上本來就有的破壞看不到**:比的是分岔點到這一次,分岔點之前已經上主線的改動不在範圍內;用環境變數略過推上主線的破壞,之後的推送也不會再報。
- ⑧ **推非主線分支時,文件在分支上被破壞、又在同一條分支改回來**,這一次推送照最後那一版比,看不到中間那一版(只比兩個端點)。
- ⑨ **線上檢查不跑**:用 `--no-verify` 推、機器沒裝掛鉤,就沒有人補抓。
- ⑩ 實測只在一台 macOS、oasdiff v1.43.0 跑過;只有同一家模型起草與實跑。
- ⑪ **放行指紋含工具的英文說明句**:oasdiff 升版改了說明字樣,同一筆破壞的指紋就變,舊放行失效、要重放一次(方向是多擋,不會少擋)。

REVISIT:2027-03-31 拿 oasdiff 最新版對 S30 那八組文件各跑一次,比 `text` 欄跟 1.43.0 有沒有改字;有改就把「升版時印一行提醒舊放行可能失效」或改用工具的 `fingerprint` 欄攤給使用者裁,沒改就把日期往後推一季並記一筆確認。

## 自建的機制

| 自建的 | 不加它的最小解 | 為什麼不夠 |
|---|---|---|
| 從 git 物件取兩版進暫存 | 直接給 oasdiff `origin/main:openapi.json` 這種 git 寫法(調研說它支援) | 工具自己解 git 寫法時,lumos 分不出「那一版沒有這支檔」與「git 壞了」,新加、刪除、讀不出三種要不同判法;也要讓工具在專案目錄裡跑,會讀到專案的 `.oasdiff.*`(實測 E4 會讀) |
| 離開碼與輸出內容互相核對 | 只看離開碼 | 實測 E4:不帶 `--fail-on` 時有破壞也回 0;設定檔能改格式與門檻;秘密掃描的教訓是工具升版改輸出時只看離開碼會整道無聲變乾淨 |
| 工作目錄在暫存、`--config` 空檔、拿掉 `OASDIFF_` 變數 | 只把工作目錄移到暫存 | 實測 E4:工具除了讀目前目錄,還吃 `OASDIFF_CONFIG`;設定檔能改格式、門檻、忽略清單、打開上傳。空的 `--config` 把自動查找整層蓋掉,環境變數那條另外拿掉 |
| 放行指紋另算、含說明句 | 用工具的 `fingerprint` 欄 | 工具指紋怎麼算、跨版本穩不穩沒查證;只用四欄時同端點同規則的兩個欄位共用一個指紋 |
| `specs` 取聯集(編排者 2026-12-11 同意保留) | 只讀被推那一版 | 同一筆提交把文件改壞又從清單拿掉就放行,跟 `gate` 只讀被推那一版是同一個洞 |
| 外部參照先擋 | 交給工具,載入失敗是 102 | 102 的訊息看不出是外部參照;網址參照可能讓推送時連網 |
| 放行多一桶 `contract:` | 混進新增告警那一桶 | 混了會讓新增告警的放行條數與「AI 放的還沒人看過」數錯 |

## 不做

- **事件格式(AsyncAPI)**:實跑證明 asyncapi diff 擋不住 payload 破壞(調研 E3)。
- **gRPC(buf breaking)**:列後續,離開碼官方頁沒寫,要先實測。
- **消費端契約測試(Pact)**:選配,不進閘。
- **替專案產文件、跑建置**;不檢查文件跟程式一致。
- **線上檢查**:提交已在遠端;CI 機器多半沒裝 oasdiff。
- 不吃專案自己的 oasdiff 設定、`--err-ignore` 檔或改等級的旗標;調研〈四個機制〉原寫「例外走 `--err-ignore` 檔且該檔進圖譜審」,編排者 2026-12-11 改定走 `lint-waive`,不另開放行檔。
- 不自動安裝 oasdiff、不替專案開這道閘、不替工具鏈自己這個 repo 開。
- 不比多檔文件、不比遠端網址上的文件。
- 不做多語系訊息、不防 AI 刻意繞過。

## 實務隱患

- 已排除:金流:只比兩支文字檔的形狀,不碰付款或金額。
- **個資**:不碰。文件是介面說明,不含使用者資料;印出的只有規則代號、方法、API 路徑與工具的說明句。
- **對外送出**:lumos 自己不連網。oasdiff 有兩條會連外的路:①`--open` 會把比對內容加密上傳到 oasdiff.com(help 原文,實測 E4 讀到),閘絕不帶這個旗標,而且一律帶 `--config` 空檔、拿掉 `OASDIFF_` 變數,擋住 repo 或機器的設定檔裡寫 `open: true`(S34);②遇到網址參照可能連網,所以有外部參照的文件先判沒比到、不叫工具(範圍 3),〈實測〉待補②做完再確認。
- **不可逆**:這份自己寫的只有暫存資料夾(跑完刪)、兩本既有治理帳與放行檔。它防的事(破壞性改動上遠端)本身可以再改回來,但呼叫端可能已照新版部署。
- **守衛面**:被掃的 repo 可以放一支 `.oasdiff.*` 改掉工具的格式、門檻與忽略清單(實測 E4),等於第二條不留理由的放行路;範圍 4 的三樣隔離擋住它(S33、S35)。另外動到推送前掛鉤。沒開這道閘的專案判定與輸出不變(S27);每個 ref 多啟動一次 lumos(秘密掃描量過約 1.1 秒),要寫進 [[Systems/hook逾時預算]]。
- **誤擋**:功能分支上刻意改契約、還在開發中的推送也會被擋,每次都要放行或用環境變數;放行之後同一指紋不再報。整個專案嫌吵就把 `gate` 設成 `warn`(要上主線才算數)。
- **假安心**:見〈照實講的限制〉;擋下與乾淨的訊息都不說「契約沒問題」,只說「oasdiff 沒報出沒放行的破壞」。
- **工具升版**:規則代號改名,指紋跟著變、舊放行要重放;輸出欄位改名 → 讀不懂 → 沒比到 → 擋,不會無聲放行。真工具的測試在沒裝 oasdiff 的機器跳過並印出來。
- **新舊版本混用**:掛鉤先找指令註冊字樣,舊 lumos 不叫;只有被推那一版的設定有 `"contract_diff"` 才提醒一行。
- **併發**:每次呼叫自己的暫存資料夾;放行檔與治理帳寫入沿用既有函式。
- **資源釋放**:工具的程序群組與暫存資料夾登記進既有登記表,正常、例外、Ctrl-C、SIGTERM、SIGHUP 都收(S25);SIGKILL 收不到。
- **大文件**:單檔超過既有讀取上限判沒比到;每支文件 20 秒上限,文件數最多 50 支,最壞一個 ref 約 17 分鐘(⚠ 只在全部逾時時;實測一支 0.07 秒)。
- **掛鉤與測試總檔是簽過名的檔**:改了要 `lumos anchor approve`(使用者簽);改掛鉤時測試子集加讀原文的那幾支。
- **放行連帶成本**:放行檔不是簿記檔,推送前才放行會讓已記的代碼審留痕失效。

## 舊否決比對

讀 `lumos rejections` 全部輸出(2026-12-11,823 行),用「oasdiff、OpenAPI、契約、第三方、推送前、起點、分岔、放行檔」比對概念:
- [[Projects/Android逐層診斷_計劃]] 否決過「做成 lumos 子指令」,理由之一是「Lumos 不執行第三方工具」。後端已由使用者另裁可用安全的第三方工具([[Projects/CSharp後端平移總路線_計劃]] 決策 d1),這份照「零依賴、子程序叫外部工具、沒裝講沒檢查」做,不衝突。
- [[Systems/room-guard]] 否決「跟範圍起點比(第二次推送就把自己分支上的版本當成已發布)」、[[Systems/test-guard]] 否決「照推送範圍的起點比(合主線後誤擋)」:這份推非主線時用分岔點,同方向。
- [[Projects/代碼審收尾順序_計劃]] 的 `[不選:]` 有「掛鉤另寫一份起點算法(推送閘接漂移檢查 r2 定下起點只算一處)」:這份不另寫,起點直接叫 `_push_range_start`。[[Projects/新分支首推會擋的閘改用真起點_計劃]] 的 `[不選:]` 否決的是另一件相近的事:「在掛鉤用『不在任何遠端分支上的最早提交』當起點」,理由是合過主線會多算、追蹤分支過期會少算;這份也不這樣做。
- [[Systems/pitfalls-lint-adapter]] 否決「乾淨通過寫進版控帳」:這份乾淨記本機帳,同方向。
- [[Systems/棧別提問表態閘]] 情境段放行那一條的 `[不選:]` 原文是「另起 code-loop situation-waive 指令與盲判標記檔(範圍 4 才有那套帳)」,選了沿用新增告警閘的 `lint-waive` 與放行檔:這份放行也走 `lint-waive`,同方向。
- 沒找到否決「推送前比 OpenAPI」或「用 oasdiff」的紀錄。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 用 oasdiff 比破壞、`--fail-on ERR` 離開碼 1 | oasdiff 官方破壞性文件;調研 E1 實跑 | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/BREAKING-CHANGES.md |
| 101、102、103 判沒比到 | oasdiff 官方錯誤碼文件 | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/ERRORS.md |
| 什麼算破壞照預設 | oasdiff 官方「什麼算破壞」 | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/WHAT-IS-BREAKING.md |
| 列舉可標成可成長 | oasdiff 官方 x-extensible-enum | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/EXTENSIBLE-ENUM.md |
| JSON 輸出、3.1 支援、已知限制 | oasdiff README | https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/README.md |
| oasdiff 授權與版本 v1.43.0 | GitHub 發行 | https://api.github.com/repos/oasdiff/oasdiff/releases/latest |
| 採用說明:建置時產文件、會跑啟動碼 | Microsoft Learn | https://learn.microsoft.com/en-us/aspnet/core/fundamentals/openapi/aspnetcore-openapi?view=aspnetcore-10.0 |
| 採用說明:Swashbuckle `swagger tofile` | Swashbuckle CLI 文件 | https://raw.githubusercontent.com/domaindrivendev/Swashbuckle.AspNetCore/master/docs/configure-and-customize-cli.md |
| 破壞性定義由服務自己明定;內部 API 可放寬 | Microsoft REST API 指引;Google AIP-180 | https://raw.githubusercontent.com/microsoft/api-guidelines/vNext/graph/Guidelines-deprecated.md 與 https://raw.githubusercontent.com/aip-dev/google.aip.dev/master/aip/general/0180.md |
| 事件格式不進閘 | AsyncAPI CLI diff 原始碼;調研 E3 實跑 | https://raw.githubusercontent.com/asyncapi/cli/master/src/apps/cli/commands/diff.ts |
| Pact 只當選配 | Pact 官方「不適合」情境 | https://docs.pact.io/getting_started/what_is_pact_good_for |
| 為什麼要有這道閘(動機,不是影響量測) | Serbout 與 Pautasso,ICWE 2024 | https://design.inf.usi.ch/sites/default/files/biblio/apiace-icwe2024.pdf |
| 一律帶 `--fail-on ERR`、離開碼與內容要對得上 | 不帶 `--fail-on` 時有破壞也回離開碼 0;`level` 是數字、3 是 error | 實測 2026-12-11:編排者用 oasdiff 1.43.0 對同一組文件分別帶與不帶 `--fail-on ERR` 跑,看離開碼與 JSON 輸出 |
| 工作目錄在暫存、`--config` 空檔、拿掉 `OASDIFF_` 變數 | 工具自動讀目前目錄的 `.oasdiff.*`;`--config` 蓋掉自動查找;help 列 `OASDIFF_CONFIG` | 實測 2026-12-11:編排者在目前目錄放 `.oasdiff.yaml`(`fail-on: ERR`、`format: yaml`)不帶旗標跑,輸出變 YAML、離開碼 1;加 `--config <空檔>` 後回到離開碼 0、文字格式 |
| 絕不帶 `--open` | help 原文說它會把比對加密上傳到 oasdiff.com | 實測 2026-12-11:編排者讀 oasdiff 1.43.0 的 `breaking --help` |
| 問版本用 `oasdiff --version` | 輸出 `oasdiff version 1.43.0` | 實測 2026-12-11:編排者在本機跑 `oasdiff --version` |
| 放行指紋含說明句、不用工具指紋 | 說明句含欄位名,能把同端點同規則的兩個欄位分開;工具 `fingerprint` 欄的算法與跨版本穩定性沒查證(編排者 2026-12-11 定,待使用者複核) | 實測 2026-12-11:編排者看 oasdiff 1.43.0 的 JSON 輸出,`text` 欄含欄位名、另有 `fingerprint` 短雜湊欄 |
| 推非主線用分岔點 | 本工具內部:Room 守衛與測試守衛的既有決策 | [[Systems/room-guard]]、[[Systems/test-guard]] |
| 舊版取法直接看 `_push_range_start` 的原始回傳值 | `_rg_fork_point` 把三種情況收成 None;`_push_mainlines` 只跳過 `refs/heads/` 底下被推的那條 | `scripts/lumos` 的 `_push_range_start`、`_push_no_mainline`、`_push_pick_base`、`_push_mainlines`、`_rg_fork_point`(2026-12-11 編排者讀程式) |
| 判定順序、沒比到擋、沒檢查不擋、三版取最嚴、例外分階段 | 本工具內部:秘密掃描的設計審三輪 | [[Projects/秘密掃描與套件弱點接進推送前_計劃]](已在主線;讀了那份計劃的〈範圍〉〈沒裝、沒掃時怎麼講〉〈回退〉與 `cmd_secret_scan`、`_ss_settings` 的程式) |
| 設定鍵名精確比對、近名只提醒 | 秘密掃描的既有做法 | `scripts/lumos` 的 `_ss_cfg_parse`、`_ss_cfg_hint` |
| 放行事件帶 scope | 既有三類前綴的寫法 | `scripts/lumos` 的 `cmd_lint_waive` |
| 放行走 `lint-waive`、分桶 | 本工具內部:新增告警閘與秘密掃描 | [[Systems/pitfalls-lint-adapter]] |
| 兩個破壞性建議值 | 使用者 2026-12-11 說「先用你的建議」(編排者建議值,不是逐點裁定) | [[Projects/CSharp架構與流程補強_調研]]〈待使用者複核〉 |

PRIOR-ART: oasdiff 是現成的 OpenAPI 破壞性比對工具,官方就支援比兩個 git 版本、用 `--fail-on` 讓離開碼表態、輸出 JSON;Microsoft 與 Google 的 API 指引都要求服務自己明定什麼算破壞(調研〈服務契約〉)。這份借工具不自建比對規則;本工具內部借三樣:秘密掃描的整套閘骨架(判定順序、沒比到與沒檢查之分、三版取最嚴、例外分階段、掛鉤寫法)、Room 守衛與測試守衛的「跟主線的分岔點比」、新增告警閘的 `lint-waive` 逐筆放行。

RETIRE-IF: 任一段連續 12 週裡,治理帳閘名 `contract-diff`、種類 `blocked` 的事件合計 N 至少 5,而同期新增告警閘的 `waived` 事件裡 `extra.scope` 是 `contract-diff` 的(範圍 5 新加的記法)至少是 N 的八成 → 擋下的大半被放行,降成只提醒並交人裁;種類 `not-scanned` 連續 4 週每週都多過 `blocked` → 叫法或判讀壞了,回頭修,修不好就撤;上線後連續八週全部接入專案零觸發(沿用調研的 RETIRE-IF)或使用者確認不再以 C#/.NET 後端為主 → 停止擴充、只維持不壞。現值:都是 0(功能還沒做)。

## 驗收條款

假工具用一支可執行腳本放在測試自己的 PATH 前段頂替(沿用秘密掃描測試造假工具的做法),照劇本印 JSON、回離開碼、睡幾秒,並記下收到的參數、環境與工作目錄。S30、S31 用真 oasdiff,機器沒裝就跳過並印出來。

- [S1] [scope:4] 當一支文件的新版刪掉一個必填回應欄位、假工具回離開碼 1 與一筆 ERR 時,`lumos contract-diff` 應 回離開碼 1,訊息 應 含規則代號、方法、API 路徑、說明、`lumos lint-waive contract:` 開頭的放行指令與四條出路,出路 應 印在清單之前。 [test:t_contract_diff_breaking_blocks]
- [S2] [scope:4] 當假工具回離開碼 0、陣列裡只有 WARN 時,應 回離開碼 0,WARN 那一筆 應 以「提醒:」印出,而且 應 不算指紋。 [test:t_contract_diff_warn_only_passes]
- [S3] [scope:4] 當假工具回離開碼 0 與空陣列時,應 回離開碼 0,本機帳 應 有一筆 `passed`,版控帳 應 沒有新增。 [test:t_contract_diff_clean_passes]
- [S4] [scope:4] 當假工具回離開碼 101、102、103 或 5 時,應 判沒比到並回離開碼 1,訊息 應 帶離開碼與它的意思,而且 應 不出現「乾淨」。 [test:t_contract_diff_tool_error_not_compared]
- [S5] [scope:4] 當假工具睡得比上限久時,應 收掉它的程序群組、判沒比到並回離開碼 1,訊息 應 有「逾時」。 [test:t_contract_diff_timeout_not_compared]
- [S6] [scope:4] 當假工具的輸出不是 JSON、不是陣列、缺 `id`、`level` 不是 1 到 3 的整數、離開碼 1 卻是空陣列或沒有 level 3、或離開碼 0 卻有 level 3 時,應 判沒比到並回離開碼 1。 [test:t_contract_diff_unreadable_output_not_compared]
- [S7] [scope:4] 當 PATH 上找不到 oasdiff、版本低於 1.43.0、或版本讀不出時,應 判沒檢查並回離開碼 3,訊息 應 有最低版本與怎麼裝,本機帳 應 有一筆 `skipped`。 [test:t_contract_diff_tool_missing_unchecked]
- [S8] [scope:2] 當三版都沒開時,推送前模式 應 不印任何字、不記帳、回離開碼 0;手動模式 應 印一行沒開。 [test:t_contract_diff_gate_off_silent]
- [S9] [scope:2] 當被推那一版的 `contract_diff` 讀不懂(`specs` 缺、空清單、含 `..`、以 `/` 開頭、副檔名不對、`gate` 值不對、不是合法 UTF-8 JSON)而其餘版本都沒開時,應 判沒比到並回離開碼 1、指名被推那一版;讀不懂的是主線那一版時 應 印一行提醒、照其餘版本判。 [test:t_contract_diff_bad_config_not_silent_off]
- [S10] [scope:2] 當主線那一版是 `block`、被推那一版改成 `off` 時,應 照 `block` 判。 [test:t_contract_diff_gate_strictest_of_three]
- [S11] [scope:2] 當主線那一版的 `specs` 列了甲、乙兩支,被推那一版只列甲時,應 兩支都比。 [test:t_contract_diff_specs_union]
- [S12] [scope:3] 當文件在基準那一版不存在、被推那一版存在時,應 不叫工具、印一行新加、回離開碼 0,本機帳 應 有一筆 `passed`。 [test:t_contract_diff_new_document_not_compared]
- [S13] [scope:3,5] 當文件在基準那一版存在、被推那一版被刪時,應 回離開碼 1,規則代號 應 是 `lumos-document-removed`;用印出的指令放行後 應 回離開碼 0。 [test:t_contract_diff_document_removed_blocks]
- [S14] [scope:3] 當設定列的文件在兩版都不存在時,應 判沒比到、點名那條設定、回離開碼 1。 [test:t_contract_diff_listed_missing_both]
- [S15] [scope:3] 當工作目錄裡有未提交的破壞性改動、被推那一筆提交沒有時,應 判乾淨;反過來 應 判有破壞。 [test:t_contract_diff_reads_git_objects_not_worktree]
- [S16] [scope:3] 當推的是非主線分支或 tag、而主線在分岔點之後另有別人的改動時,基準 應 是分岔點那一版;當推的是主線時,基準 應 是遠端舊值那一版;當被推那一筆已在主線上時,應 不叫工具、印一行已在主線上、回離開碼 0;當沒有可比的主線而遠端舊值全零時,應 印一行沒有基準、回離開碼 0;當沒有可比的主線而遠端舊值本機找不到、或算分岔點的 git 查詢失敗時,應 判沒比到並回離開碼 1。 [test:t_contract_diff_base_selection]
- [S17] [scope:3] 當兩版物件編號相同時,應 不叫工具。 [test:t_contract_diff_same_blob_skips_tool]
- [S18] [scope:3] 當文件有不以 `#` 開頭的 `$ref`(JSON 與 YAML 各一)時,應 判沒比到並回離開碼 1、不叫工具,訊息 應 有「單檔」。 [test:t_contract_diff_external_ref_not_compared]
- [S19] [scope:5] 當一筆破壞用印出的指紋放行過時,應 回離開碼 0;文件別處多一行之後指紋 應 不變;換端點或換規則代號之後指紋 應 不同。 [test:t_contract_diff_waive_fingerprint_stable]
- [S20] [scope:5] 當放行檔有 `contract:` 條目時,`lint-waive --ack --all` 應 不標它們,doctor 應 分開數,新增告警的放行條數 應 不含它們;放行一筆 `contract:` 時,治理帳的 `waived` 事件 應 帶 `scope` 為 `contract-diff`。 [test:t_contract_diff_waiver_bucket]
- [S21] [scope:1] 當閘開著而設了 `LUMOS_SKIP_CONTRACT_DIFF=1` 時,應 不叫工具、回離開碼 0,版控帳 應 有一筆 `skipped-env`。 [test:t_contract_diff_env_skip_recorded]
- [S22] [scope:1] 當 `gate` 是 `warn` 而有一筆破壞時,應 回離開碼 0,訊息 應 以「提醒:」開頭並列出那一筆,帳 應 有一筆 `warned`。 [test:t_contract_diff_warn_mode]
- [S23] [scope:1] 當 lumos 自己丟例外時,`lumos contract-diff` 應 照階段判:讀設定之前丟的判沒檢查、回離開碼 3;已知閘開著之後丟的判沒比到、回離開碼 1;設了略過的照略過、回離開碼 0。 [test:t_contract_diff_internal_error_by_stage]
- [S24] [scope:4] 叫工具時,參數 應 恰好是 `breaking`、兩個暫存檔、`--fail-on ERR --format json --config <暫存裡的空檔>`,工作目錄 應 是暫存的空資料夾,而且 應 沒有任何改判定的旗標;跑完之後暫存資料夾 應 已刪掉。 [test:t_contract_diff_tool_argv_and_cwd]
- [S25] [scope:1] 當比對進行中收到 SIGTERM 或 SIGHUP 時,工具 應 被收掉、暫存資料夾 應 已刪掉,離開碼 應 是 128 加訊號編號。 [test:t_contract_diff_sigterm_cleans_up]
- [S26] [scope:6] 掛鉤收到離開碼 1 時 應 擋並印逃生段、記 `pp_record_block`;收到 3 或 2 時 應 印沒檢查並放行;收到 130 時 應 停下;lumos 沒有這支指令而被推那一版的設定有 `contract_diff` 時 應 印一行提醒。 [test:t_prepush_contract_diff_mapping]
- [S27] [scope:6] 當專案沒開這道閘時,推送前掛鉤的輸出與離開碼 應 跟加這一段之前相同。 [test:t_prepush_contract_diff_off_unchanged]
- [S28] [scope:7] 抽共用之後,共用的設定讀法 應 對 `secret_scan` 與 `contract_diff` 兩個區塊各給出跟抽之前相同的判法,秘密掃描既有測試 應 全綠。 [test:t_gate_shared_cfg_two_blocks]
- [S29] [scope:8] 採用說明 應 有 `lumos contract-diff`、`contract_diff.gate`、`Microsoft.Extensions.ApiDescription.Server`、`OpenApiDocumentsDirectory`、`dotnet@9`、`x-extensible-enum`;06 指令頁 應 有 `contract-diff`。 [test:t_contract_diff_docs_mention]
- [S30] [scope:4] 用真 oasdiff 時,調研 E1 的五種破壞 應 各回離開碼 1,三種非破壞 應 各回離開碼 0。 [test:t_contract_diff_real_oasdiff_cases]
- [S31] [scope:4] 用真 oasdiff 時,回應列舉新增一個值 應 判有破壞;同一個列舉標了 `x-extensible-enum` 時 應 判乾淨;回應新增選填欄位 應 判乾淨。 [test:t_contract_diff_real_extensible_enum]
- [S33] [scope:4] 當 repo 根有 `.oasdiff.yaml`(寫 `format: yaml`、`fail-on: WARN`、`err-ignore` 指到一支放行檔)、或環境有 `OASDIFF_CONFIG` 等 `OASDIFF_` 開頭的變數時,`lumos contract-diff` 的判定 應 跟沒有它們時相同;假工具記下的參數 應 有 `--config` 指到暫存資料夾裡的空檔,環境 應 沒有 `OASDIFF_` 開頭的變數,工作目錄 應 在暫存。 [test:t_contract_diff_ignores_oasdiff_config]
- [S34] [scope:4] 當 repo 的 `.oasdiff.yaml` 或 `OASDIFF_CONFIG` 指的檔寫 `open: true` 時,假工具記下的參數 應 沒有 `--open`、應 有 `--config` 指到暫存的空檔;改用真 oasdiff 時判定 應 跟沒有設定檔時相同。 [test:t_contract_diff_never_uploads]
- [S35] [scope:4] 當用真 oasdiff、repo 根放 `.oasdiff.yaml` 寫 `format: yaml` 與 `fail-on: WARN` 時,刪掉一個必填回應欄位 應 照樣判有破壞、回離開碼 1;只改描述 應 照樣判乾淨。 [test:t_contract_diff_real_repo_config_ignored]
- [S36] [scope:5] 當同一個端點、同一條規則刪了兩個不同的必填欄位時,應 印兩個不同的指紋;放行其中一個之後 應 仍回離開碼 1、只列另一個。 [test:t_contract_diff_fingerprint_per_field]
- [S32] [scope:1] 當照〈回退〉出停用版時,開了閘的專案推送 應 看到停用那一行、不被擋,沒開的 應 什麼都不印。 [manual:出停用版那一次,在開了與沒開的暫存專案各推一次,看輸出與離開碼,結果存進 Verification]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 文件 `api/openapi.json` 新版刪掉 GET /orders/{id} 回應的必填 `amount`;假工具離開碼 1、輸出一筆 ERR | 離開碼 1;訊息含規則代號、`GET`、`/orders/{id}`、`lumos lint-waive contract:`、`LUMOS_SKIP_CONTRACT_DIFF=1 git push`、`contract_diff.gate`;含 `contract_diff.gate` 那一行在含 `/orders/{id}` 那一行之前 | 調研 E1;秘密掃描 S1 的出路排法 |
| S1 | 同上,假工具離開碼 0、空陣列 | 離開碼 0,訊息沒有「擋下」 | 反例:對照調研 E1 |
| S2 | 假工具離開碼 0、一筆 WARN | 離開碼 0;有一行「提醒:」含那一筆;輸出沒有 `contract:` | 編排者方向 4 |
| S2 | 假工具離開碼 1、一筆 WARN 一筆 ERR | 離開碼 1;只為 ERR 那筆印放行指令 | 反例:對照編排者方向 4 |
| S3 | 假工具離開碼 0、`[]` | 離開碼 0;本機帳多一筆 `passed`、版控帳行數不變 | 秘密掃描帳的分流 |
| S4 | 假工具離開碼 102 | 離開碼 1;訊息含「102」與「載入失敗」;沒有「乾淨」 | oasdiff ERRORS.md;調研 E1 |
| S4 | 假工具離開碼 101 / 103 / 5 | 各離開碼 1,訊息各含自己的離開碼 | oasdiff ERRORS.md |
| S5 | 假工具睡 30 秒、上限 20 秒 | 約 20 秒內離開碼 1;訊息含「逾時」;假工具的程序已不在 | 編排者方向 4 |
| S5 | 假工具睡 1 秒、離開碼 0、`[]` | 離開碼 0 | 反例:對照編排者方向 4 |
| S6 | 輸出 `not json`、離開碼 0 | 離開碼 1,沒比到 | 秘密掃描「報告讀不出算沒掃」 |
| S6 | 輸出 `{}`;或一筆缺 `id`;或 `level` 是字串 `"ERR"`;或 `level` 是 7 | 各離開碼 1 | 實測 E4:level 是數字 |
| S6 | 離開碼 1、輸出 `[]` | 離開碼 1,沒比到、訊息含「對不上」 | 實測 E4:不帶 `--fail-on` 時有破壞也回 0,不能只信離開碼 |
| S6 | 離開碼 1、陣列只有 WARN;離開碼 0、陣列有 ERR | 各離開碼 1,訊息含「對不上」 | 本計劃範圍 4 |
| S7 | PATH 沒有 oasdiff | 離開碼 3;訊息含「1.43.0」;本機帳一筆 `skipped` | 編排者方向 4 |
| S7 | 假工具問版本印 `oasdiff version 1.42.0` | 離開碼 3 | 實測 E4:`oasdiff --version` 的輸出形狀 |
| S7 | 假工具問版本印 `oasdiff version 1.43.0`、比對離開碼 0 | 離開碼 0 | 反例:對照編排者方向 4 |
| S8 | 三版都沒有 `contract_diff`,推送前模式 | 離開碼 0;標準錯誤是空的;兩本帳都沒新增 | 秘密掃描 S11 |
| S8 | 同上,手動模式 | 離開碼 0;一行含「沒開」 | 秘密掃描 S11 |
| S9 | 被推那一版 `{"contract_diff": {"gate": "block", "specs": []}}`,其餘沒開 | 離開碼 1;訊息指名被推那一版 | 本計劃範圍 2 |
| S9 | `specs` 含 `../x.json`、`/abs.json`、`a.txt` 各一次 | 各離開碼 1 | 本計劃範圍 2 |
| S9 | 被推那一版讀得懂且 `block`,主線那一版不是合法 JSON | 照被推那一版比;多一行提醒指名主線那一版 | 秘密掃描範圍 1〈設定〉 |
| S10 | 主線 `block`、被推那一版 `off`、有一筆破壞 | 離開碼 1 | 秘密掃描範圍 1〈設定〉 |
| S10 | 三版都 `off` | 離開碼 0、不叫工具 | 反例:對照秘密掃描範圍 1〈設定〉 |
| S11 | 主線 `specs` 甲乙、被推那一版只列甲,乙有破壞 | 離開碼 1,訊息含乙的路徑 | 本計劃範圍 2 |
| S12 | 基準沒有 `api/new.json`、被推那一版有 | 假工具執行 0 次;一行含「新加」;離開碼 0;本機帳一筆 `passed`、`why` 是 `nothing-to-compare` | 編排者方向 8 |
| S13 | 基準有 `api/openapi.json`、被推那一版刪掉 | 離開碼 1;含 `lumos-document-removed` | 要人裁第 1 項建議值 |
| S13 | 同上,先照訊息放行再跑 | 離開碼 0 | 本計劃範圍 5 |
| S14 | `specs` 列 `api/typo.json`,兩版都沒有 | 離開碼 1;訊息含 `api/typo.json` | 要人裁第 2 項建議值 |
| S15 | 被推的提交裡文件沒變、工作目錄裡刪了必填欄位 | 假工具執行 0 次;離開碼 0 | 本計劃範圍 3 |
| S15 | 被推的提交刪了必填欄位、工作目錄已改回 | 假工具收到的新版含刪過的內容;離開碼 1 | 反例:對照本計劃範圍 3 |
| S16 | 分支從主線 M1 切出;主線之後 M2 加了端點;分支只改描述 | 舊版取 M1 那一版;離開碼 0 | Room 守衛否決「跟範圍起點比」 |
| S16 | 推 `main`、遠端舊值 O、本機有 O | 舊版取 O 那一版 | 本計劃範圍 3〈舊版取法〉c;`_push_mainlines` 跳過被推的那條 |
| S16 | 推 tag `v1`,指到從主線 M1 切出的分支上的提交;主線之後 M2 加了端點 | 舊版取 M1 那一版 | 本計劃範圍 3〈舊版取法〉d;`_push_mainlines` 對 tag 不跳過任何候選 |
| S16 | 推功能分支,頂端就是遠端主線上的一筆 | 離開碼 0;一行含「已在主線上」;假工具執行 0 次;本機帳一筆 `passed`、`why` 是 `on-mainline` | 本計劃範圍 3〈舊版取法〉a;`_push_range_start` 回 None |
| S16 | 沒有任何遠端主線、遠端舊值全零 | 離開碼 0;一行含「沒有基準」;假工具執行 0 次;本機帳一筆 `passed`、`why` 是 `no-base` | 本計劃範圍 3〈舊版取法〉c |
| S16 | 推 `main`、遠端舊值是本機沒有的提交編號 | 離開碼 1;訊息含 `git fetch`;假工具執行 0 次 | 本計劃範圍 3〈舊版取法〉c;`_push_rev` 找不到 |
| S16 | `_push_range_start` 被替換成回 `_PUSH_START_UNKNOWN` | 離開碼 1,沒比到;假工具執行 0 次 | 本計劃範圍 3〈舊版取法〉b |
| S17 | 兩版物件編號相同 | 假工具執行 0 次;離開碼 0 | 本計劃範圍 3 |
| S18 | JSON 文件含 `"$ref": "common.json#/components/schemas/X"` | 離開碼 1;含「單檔」;假工具執行 0 次 | 本計劃範圍 3 |
| S18 | YAML 文件含 `$ref: 'https://example.com/a.yaml'` | 同上 | 本計劃範圍 3 |
| S18 | 只含 `"$ref": "#/components/schemas/X"` | 照常叫工具 | 反例:對照本計劃範圍 3 |
| S19 | 放行 S1 那一筆後再跑 | 離開碼 0 | 本計劃範圍 5 |
| S19 | 放行後在文件開頭多加一個不相干的端點,同一筆破壞仍在 | 指紋相同;離開碼 0 | 本計劃範圍 5 |
| S19 | 同一個規則代號換到 `/orders/{id}/items` | 指紋不同;離開碼 1 | 反例:對照本計劃範圍 5 |
| S20 | 放行檔有一條 `contract:`、一條新增告警,都是 AI 放的 | `--ack --all` 後新增告警那條標過、`contract:` 那條沒標;doctor 兩種分開數 | 秘密掃描 `secret:` 桶 |
| S20 | `lint-waive contract:<指紋> --note …` 放行一筆 | 版控帳多一筆 `waived`,`extra.scope` 是 `contract-diff` | 本計劃範圍 5;`cmd_lint_waive` 對 `secret:` 的既有寫法 |
| S21 | `block`、有破壞、設 `LUMOS_SKIP_CONTRACT_DIFF=1` | 離開碼 0;假工具執行 0 次;版控帳一筆 `skipped-env` | 秘密掃描 S17 |
| S21 | 同上,變數設成 `true` | 照常判,離開碼 1 | 本計劃範圍 1:略過變數只認 1 |
| S22 | `warn`、有一筆破壞 | 離開碼 0;第一行以「提醒:」開頭;帳一筆 `warned` | 秘密掃描 S48 |
| S23 | 讀設定的函式被替換成丟例外 | 離開碼 3;含「內部錯誤」 | 秘密掃描範圍 1 末條 |
| S23 | 判讀的函式被替換成丟例外、閘是 `block` | 離開碼 1 | 秘密掃描範圍 1 末條 |
| S24 | 任一次比對 | 假工具記下的參數 = `breaking`、`<暫存>/base/openapi.json`、`<暫存>/rev/openapi.json`、`--fail-on`、`ERR`、`--format`、`json`、`--config`、`<暫存>/empty.yaml`,沒有 `--open`;工作目錄在暫存、不在專案裡;跑完暫存資料夾不存在 | 本計劃範圍 4 |
| S25 | 假工具睡 30 秒,1 秒後送 SIGTERM | 離開碼 143;假工具不在;暫存不存在 | 秘密掃描 S45 |
| S26 | 假 lumos 回 1 / 3 / 2 / 130 | 依序:擋並印逃生段 / 放行印沒檢查 / 放行印沒檢查 / 掛鉤停下 | 秘密掃描掛鉤那一段 |
| S26 | 假 lumos 沒有註冊字樣、被推那一版設定有 `contract_diff` | 一行提醒、放行 | 秘密掃描掛鉤那一段 |
| S27 | 沒開的專案,加這一段前後各推一次 | 兩次的標準錯誤與離開碼相同(除了時間) | 秘密掃描 S11 |
| S28 | 共用設定讀法分別讀 `{"secret_scan": {"gate": "warn", "budget_sec": 30}}` 與 `{"contract_diff": {"gate": "warn", "specs": ["a.json"]}}` | 兩個都判 `warn`;秘密掃描那份的時間上限是 30 | 本計劃範圍 7 |
| S29 | 採用說明與 06 指令頁 | 含列出的六個字樣與 `contract-diff` | 本計劃範圍 8 |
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
| S32 | 停用版 | 開了的:一行「停用」、指令離開碼 3、推送成功;沒開的:輸出沒有「介面契約」 | 秘密掃描 S85 |

## 落地順序

秘密掃描已在主線,要抽的共用函式都在,沒有前置等待。

1. 範圍 7(抽共用;秘密掃描行為不變,單獨一個提交先推)。
2. 範圍 1 到 5(指令本體、`_KNOWN_GATES` 與 `_GOV_LOCAL_PAIRS` 登記、放行分桶與放行事件的 scope);先做〈實測〉還要補的三項實跑,結果不同就先改計劃。
3. 範圍 6(掛鉤)。
4. 範圍 8(文件、新開 Systems 節點,並補 [[Systems/bound-tests-gate]]、[[Systems/reversibility-governance-ledger]]、[[Systems/pitfalls-lint-adapter]]、[[Systems/secret-scan]]、[[Systems/hook逾時預算]] 各自那一段)。

每一步各自過代碼審;實作前照規格閘先有會紅的測試。

## 回退

- **專案層**:`contract_diff.gate` 設成 `off` 或拿掉;三版取最嚴,要等改動上了遠端主線才算數,當下用 `LUMOS_SKIP_CONTRACT_DIFF=1 git push`(留帳)。改設定檔會讓已記的代碼審留痕失效。
- **工具鏈層,分兩段**:①停用版:`lumos contract-diff` 照常走判定順序前三步,開了的專案印一行「介面契約差異閘在這一版工具鏈停用了」、離開碼 3、記本機帳 `skipped`,沒開的照舊不印(S32);②留一個發版週期後,lumos 與掛鉤那一段在同一版一起拿掉,發版說明寫明。
- **壞的是掛鉤那一段**:略過變數救不了(那是 lumos 讀的),當下唯一出路是 `git push --no-verify`(不留痕);直接出一版修好或拿掉掛鉤那一段,不等發版週期;掛鉤要使用者重簽。
- **共用函式抽出(範圍 7)要退**:整個提交反向套用,秘密掃描的測試要全綠;抽共用跟這道閘本體分開提交,退共用之前要先退本體。
- **留在專案裡的東西**:放行檔的 `contract:` 條目舊版比不到任何告警、留著無害,但舊版健檢會把它們算進新增告警的放行條數、舊版 `--ack --all` 會一起標;治理帳閘名 `contract-diff` 的事件留著;設定檔的 `contract_diff` 區塊舊版不讀。
- **文件**:採用說明那一節與 06 指令頁那一列一起還原。
- **殺傷力**:下面每一樣各拿掉一次,對應的測試要翻紅——離開碼與內容核對(S6)、沒比到擋(S4、S5)、讀 git 物件不讀工作目錄(S15)、分岔點基準(S16)、`specs` 聯集(S11)、三版取最嚴(S10)、外部參照先擋(S18)、刪除判破壞(S13)、指紋不含行號(S19)、分桶與 `--ack --all` 跳過(S20)、例外分階段(S23)、工作目錄移到暫存(S24)、中止收尾(S25)、掛鉤對映(S26)。
- 測試總檔與掛鉤是簽過名的檔,實作與還原都要 `lumos anchor approve`(使用者簽)。

## 要人裁

每一項都是起草者自定、待使用者複核,除非另外註明。

**編排者 2026-12-11 定的方向(照做;都是編排者定,待使用者複核)**,預期值表的「編排者方向 N」指這裡的第 N 項:

1. 新指令 `lumos contract-diff`。
2. 預設關;`contract_diff.gate` 之外加 `specs`。
3. 不替專案建置,比兩個 git 版本。
4. 離開碼 1 擋;WARN 只印;102 等與逾時擋;沒裝不擋。
5. 放行走 `lint-waive`。
6. 什麼算破壞照 oasdiff 預設(兩個建議值見第 12 項)。
7. 範圍不含事件格式、gRPC、Pact、產文件。
8. 新加的文件(基準沒有、被推那一版有)不比、印一行、記本機帳 `passed`(編排者定,待使用者複核)。

**還開著的**:

1. **文件被刪**:建議擋(判成一筆 `lumos-document-removed`,可放行)。理由:刪掉整份契約對呼叫端等於刪掉所有端點;真的要退役一個服務,放行一次留理由就好。另一案:只提醒——代價是誤刪設定列的文件時無聲。
2. **設定列的文件兩版都不存在**:建議擋(沒比到)。理由:路徑打錯時整道等於沒開。代價:剛接入、文件還沒提交的專案一開就被擋,要先提交文件再開。
3. **基準**:有分岔點用分岔點、沒有可比的主線(含推主線)用遠端舊值、遠端舊值全零就不比;演算法見第 18 項。另一案:一律用遠端舊值(只比這次推送新增的那一段)——代價是用環境變數略過一次之後,同一筆破壞不會再報。
4. **指紋粒度**(編排者 2026-12-11 定,待使用者複核):規則代號、方法、API 路徑、文件路徑、`text` 說明五欄,不用工具自己的 `fingerprint` 欄(沒查證跨版本穩不穩),但照印。代價:oasdiff 升版改了說明字樣,舊放行要重放(限制⑪)。原本的四欄案會讓同端點同規則的兩個欄位共用一個指紋。
5. **只收單檔文件、外部參照直接判沒比到**:建議如此(.NET 建置時產的是單檔 JSON)。另一案:把文件所在資料夾整個取出來——多一套取檔邏輯,而且網址參照仍可能連網。
6. **YAML 要不要收**:建議收(其他語言的專案常手寫 YAML),外部參照的偵測在 YAML 只是逐行比對(限制⑥)。另一案:這一版只收 JSON。
7. **沒比到的帳種類**:建議沿用 `not-scanned`(同一個意思,統計可以一起看);另一案新開 `not-compared`(字面較準,多一個種類要登記)。
8. **名字**:`lumos contract-diff`、`contract_diff`、`LUMOS_SKIP_CONTRACT_DIFF`、閘名 `contract-diff`、指紋前綴 `contract:` 都是暫定。另一案 `api-contract-diff`(以後接 gRPC 時字面不準)或 `openapi-diff`(撞到 OpenAPITools 的工具名)。
9. **`lint-waive --ack --all` 不含 `contract:`**:建議比照 `secret:`。代價:人要逐筆 `--ack`。
10. **AI 在沒有終端時能放行破壞性改動**:照既有行為(記成 AI 放的、立刻生效,事後印「還沒人看過」)。建議照既有;改動可以再改回來,比秘密外洩可逆。
11. **最低版本 1.43.0**:只實跑過這一版(2026-12-10 發行);WARN 與 INFO 的 `level` 數字也只在實作時確認。另一案放寬到更舊——要逐版確認 `--fail-on` 與離開碼沒變。
12. **兩個破壞性建議值**(回應新增欄位不算、列舉新增值算):跟 oasdiff 預設一致,這一版不另設定;使用者要改成 Azure 那種「回應新增欄位也算破壞」時,要多一個改等級的設定鍵,這份沒做。
13. **線上檢查不跑**:建議不跑。另一案:CI 只印不擋——要 CI 裝 oasdiff。
14. **預設關**:建議關(專案明寫才開),比照秘密掃描。
15. **依賴秘密掃描**:已解,秘密掃描已在主線;要抽的共用函式都在。留著這個編號是為了不讓後面的引用錯位。
16. **`specs` 取三版聯集**(起草者加的,編排者 2026-12-11 同意保留,讓使用者知道):在分支上把一支文件從清單拿掉,要等那個改動上了遠端主線才不比。代價:真的要退役一支文件時,要先把移除清單的改動合進主線,或那一次用環境變數。
17. **工具設定一律隔離、絕不帶 `--open`**(編排者 2026-12-11 依實測定):專案沒辦法用 `.oasdiff.*` 調整這道閘的判定,只能逐筆 `lint-waive`;要改「什麼算破壞」的等級,得另開設定鍵(第 12 項)。
18. **舊版取法**(編排者 2026-12-11 定,待使用者複核;範圍 3〈舊版取法〉):直接叫 `_push_range_start` 並把舊值給全零,照它回的 None、`_PUSH_START_UNKNOWN`、空樹、提交編號四種分成「已在主線上不比」「沒比到」「改用遠端舊值」「用分岔點」;不用 `_rg_fork_point`(三種情況都回 None、分不出來),也不用 `_pitfalls_pushed_mainline`(tag 算主線)。要人看的取捨:①推主線不靠判斷「是不是主線」,而是靠 `_push_mainlines` 跳過被推的那條、落到「沒有可比的主線」;遠端同時有 main 與 master 時,推 main 會拿 master 的分岔點當基準。②沒有可比的主線而遠端舊值本機找不到時,不分推的是不是主線,一律判沒比到(擋,叫人 `git fetch`)。另一案:這種情況判「沒有基準」放行——代價是 force push 之後那一次整道不比。
19. **閘開著時每次都記一筆帳**(編排者 2026-12-11 定,待使用者複核;〈結果種類〉):三種不比(已在主線上、沒有基準、沒有要比的)都記本機帳 `passed`、用 `why` 分開。另一案:只有沒有基準與新加的才記——代價是哪些情況記、哪些不記要另外記規則,統計時分不出「沒跑」與「跑了沒東西」。

## 審計修正紀錄

- 首輪前掃(2026-12-11):15 條命中全折——未定義兩條(`--keep-going`、`--include-checks`)、壞引用兩條、自相矛盾四條(設定近名、`lands_in`、結果種類、不比的記帳)、對程式現況的宣稱七條(秘密掃描已合併、分岔點三種回傳、主線判斷、放行事件的 scope、環境變數只能逐名拿掉、兩處否決引句);舊版取法改寫成正式發現 P1 交設計審第一輪。留痕:`governance/review-reports/csharp介面契約差異閘/r1-intake.md`。
