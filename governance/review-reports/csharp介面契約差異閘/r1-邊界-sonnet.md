severity: major

整份已逐節讀完,引用的函式和常數我都開檔案核對過存在。實測用我自己造的小檔跑 oasdiff 1.43.0;臨時目錄已照指定指令刪除。

## B1 oasdiff 讀得進非 OpenAPI 3 的文件,卻回 `[]` 離開碼 0,spec 會判成「乾淨」
severity: major
blocking: 是。照字面實作,Swagger 2.0 文件改壞了也會得到「乾淨」,整道閘對這類專案無聲失效。

- 位置:範圍 4〈判讀〉、〈結果種類〉的「乾淨」列、範圍 8 的採用說明。
- 引句:「離開碼 0 或 1 → 讀標準輸出,要是 JSON 陣列」
- 引句:「仍用 Swashbuckle 的舊專案用 `swagger tofile`(v11 起不支援 .NET 8 與 9)」
- 實測:
  - Swagger 2.0 文件把參數 `type` 從 `string` 改成 `integer`、回應欄位型別也改掉,`oasdiff breaking … --fail-on ERR --format json --config <空檔>` 輸出 `[]`、離開碼 0。
  - 兩份都是 `{}` 的 JSON 物件,同樣 `[]`、離開碼 0。
  - 把 `a.json` 換成 `{}` 時只會報「刪端點」(`api-path-removed-without-deprecation`),所以能抓到的只有 3.x 結構。
- 問題:
  - spec 只核對「離開碼與陣列內容對得上」,沒有任何一步確認兩版是 OpenAPI 3.x(頂層 `openapi` 字串)。
  - 舊版 Swashbuckle 預設產 Swagger 2.0,正是採用說明點名的對象。
  - 〈照實講的限制〉也沒列這一條。

## B2 YAML 的 `$ref` 偵測照字面會把每一個內部參照都判成外部參照
severity: major
blocking: 是。任何 YAML 文件只要有一個 `$ref`,就永遠「沒比到」而被擋,而且擋下的類別不能放行。

- 位置:範圍 3〈外部參照〉、S18。
- 引句:「YAML 文件逐行比 `$ref:` 後面的值」
- 引句:「有任何一個不以 `#` 開頭」
- 實測(PyYAML):
  - `$ref: #/components/schemas/X` 解出 `None`,因為 `#` 起頭被當註解。
  - `$ref: '#/components/schemas/X'` 才是內部參照。
- 問題:
  - 合法 YAML 的內部參照一定帶引號(Swashbuckle 的 `--yaml` 輸出就是單引號)。
  - 逐行取「`$ref:` 後面的值」,拿到的是 `'#/components/...'`,首字元是引號,不是 `#`。
  - spec 沒寫要去引號、去行尾註解、去 `\r`。S18 只測了「外部、有引號」的列,沒有「內部、有引號」那一列,這個誤擋測不出來。

## B3 淺層版本庫會落到「沒有基準 → passed」,沒印提醒也沒走既有的淺層略過
severity: major
blocking: 是。在淺層 clone 裡首推的分支永遠不比,只留一筆本機帳,等於無聲放行。

- 位置:範圍 3〈舊版取法〉c、〈結果種類〉的「不比:沒有基準」。
- 引句:「舊值全零 → **不比:沒有基準**,印一行、記本機帳 `passed`、離開碼 0」
- 實測:
  - 我用 `git clone --depth=1` 加 `git fetch --depth=1 origin main` 造出一份淺層庫,在上面開功能分支,舊值給全零。
  - `_push_range_start` 回 `('4b825dc…', '跟主線(refs/remotes/origin/HEAD、main@{upstream}、refs/remotes/origin/main)沒有共同祖先,新分支首推:從空樹算(截到上線點)')`。
  - spec 把空樹加全零直接當成「沒有基準」放行。
- 佐證:`file: scripts/lumos:59751` Room 守衛用 `rev-parse --is-shallow-repository` 判淺層,印「淺層 clone 算不出範圍」並記 `skipped-env`。`file: scripts/lumos:60127` 與 `file: scripts/lumos:60136` 秘密掃描有整套淺層處理。
- 問題:這道閘的 spec 沒有淺層條款。「真的沒有主線」和「淺層造成的假沒有共同祖先」在字面上分不開,後者該判沒比到或明講「淺層算不出」,不該判 `passed`。

## B4 符號連結的文件:讀到的是連結目標的路徑字串,兩版相同就整支跳過
severity: major
blocking: 是。連結本身沒動、真正的目標檔被改壞時,閘無聲判乾淨。

- 位置:範圍 3 的取檔與「兩版物件編號相同 → 不叫工具」。
- 引句:「每支文件用 `_residual_blob_at` 讀兩版(分得出「那一版沒有這支檔」與「git 讀不出」),不讀工作目錄」
- 實測:
  - 我造了 `api/link.json` 指向 `b.json` 的符號連結,`_residual_blob_at(repo,"HEAD","api/link.json")` 回 `('ok', b'b.json')`,也就是連結目標的文字。
  - 同一支函式對 `api` 這種目錄回 `('ok', b'tree HEAD:api\n\n…')`。
  - 子模組裡的檔是 `missing`,子模組本身是 `unreadable`,這兩種 spec 會走「沒比到」,沒問題。
- 問題:spec 沒檢查 git 的檔案模式(120000 是符號連結、160000 是子模組)。連結沒動時兩版位元組相同,走 S17 的「不叫工具」,目標檔改壞完全看不到。連結改了目標時,是拿兩個路徑字串去比,oasdiff 只會回載入失敗。

## B5 `specs` 取聯集,但文件存在性只查基準與被推兩版,舊分支會被誤擋
severity: major
blocking: 是。主線一旦新增或改名某支文件,所有早於它切出的分支都被擋,而且擋下的類別不能放行。

- 位置:範圍 2「要比的文件 = …∪…」、範圍 3「兩版都沒有 → 沒比到」、S14。
- 引句:「要比的文件 = 被推那一版的 `specs` ∪ 三版裡其他讀得懂的版本的 `specs`」
- 引句:「兩版都沒有 → 沒比到,點名那條設定(要人裁第 2 項)」
- 情境:
  - 主線在某個提交加了 `api/new.json` 並把它列進 `specs`。
  - 更早切出的功能分支被推時,被推那一版沒設定、沒有那支文件。
  - 分岔點更早,也沒有那支文件。
  - 但主線追蹤版的 `specs` 列了它,所以它進了聯集,兩版都沒有,判「沒比到」,離開碼 1。
  - 主線把文件改名也是同樣的結果。
- 問題:
  - 要人裁第 2 項只考慮「路徑打錯」。
  - 「是被推那一版自己列的」和「只有主線版列的」在 spec 裡沒有分開,後者擋的是別人合進主線的改動,推的人改不到。

## B6 「沒比到」整類沒有逐項放行,一些內容性的情形只剩整道略過
severity: minor
blocking: 否。出路(`LUMOS_SKIP_CONTRACT_DIFF=1`)和退路都寫了,屬設計取捨,但有一個情形是修復推送被擋。

- 位置:〈沒裝、沒比到時怎麼講〉、範圍 3、範圍 5(放行只收 ERR 指紋)。
- 實測:基準那一版是壞掉的 YAML 時,oasdiff 回 102,訊息是 `failed to load base spec from …`,spec 一律判「沒比到」並擋下。也就是修復已提交壞檔的推送會被擋。
- 另兩個必擋、不能放行的情形:單檔超過 `_VAULT_SAFE_FILE_MAX`(`file: scripts/lumos:650` 是 2 MiB,註解寫的是「防失控設計值,不是量測容量」),以及 B2 那種誤判外部參照。
- 問題:spec 只提了整道略過和 `gate` 設 `warn`(後者還得先上主線),沒說明這幾類為什麼不給逐項放行。

## B7 筆數上千時每支文件只列 20 筆,逐筆放行不可行
severity: minor
blocking: 否。出路是整道略過,spec 沒把這個代價寫出來。

- 位置:範圍 4〈印法〉:「清單每支文件最多列 20 筆」。
- 實測:5000 個端點全刪,oasdiff 輸出 1,357,190 位元組、5000 筆 ERR,耗時 0.19 秒。
- 問題:換 base path 或整批改版時,放行要一次一個指紋,每重跑一次才露出下一批 20 筆。

## B8 文件改名搬家:刪除擋下放行後,新路徑的內容改動沒人比
severity: minor
blocking: 否。刪除那筆會擋,人會看到;漏掉的是搬家的同時改壞。

- 位置:範圍 3「基準沒有、被推那一版有 → 新加的,不比」與「基準有、被推那一版沒有 → … `lumos-document-removed`」。
- 問題:改名時舊路徑判「被刪」,新路徑判「新加」且不比。放行刪除時,新路徑裡同時發生的破壞不會被比到。

## B9 外部參照掃描對 JSON 的邊界沒寫清楚
severity: minor
blocking: 否。

- 位置:範圍 3〈外部參照〉:「JSON 文件解開後走訪每個 `$ref`」。
- 未定義的情形:
  - lumos 自己解不開 JSON(UTF-8 位元組順序記號、非 UTF-8、巢狀太深),結果歸哪一列沒寫。我實測 oasdiff 能吃帶 BOM 的檔,所以可能出現「oasdiff 讀得懂、lumos 讀不懂」。
  - 屬性名剛好叫 `$ref`、值是物件(例如 `properties` 底下),或 `example` 資料裡出現 `$ref`,判成外部參照或型別錯誤都沒規定。

## B10 放行與判讀的未定義細節
severity: minor
blocking: 否。

- `lumos-document-removed` 沒有方法、API 路徑與 `text`,但指紋五欄與印法都要這些欄位,spec 沒寫空值怎麼填。
- 範圍 5 沒列的程式位置:
  - `file: scripts/lumos:47784` `_lint_waive_origin` 的提示文字,`contract:` 會被標成「這條新增告警」。
  - `file: scripts/lumos:47775` 的 `--list` 計數,只扣掉 `[3]` 那桶。
  - `cmd_lint_waive` 結尾的 `what` 說明字。
- 判讀只寫「整數的 `level`」。JSON 的 `true` 在 Python 是 `1`,`level: true` 會通過「是 1、2、3 之一」。既有的 `file: scripts/lumos:59984` 用 `type(budget) is int` 擋掉布林。
- 重用表把共用設定讀法說成「傳 `contract_diff` 與 `specs`」。但 `file: scripts/lumos:60002` 的 `_ss_settings` 只回最嚴的 `mode` 和被推那一版的 `budget`,沒保留各版的 `specs`。聯集需要各版讀得懂的 `specs`,而且要排除 `gate: off` 那幾版可能寫了不合法的 `specs`,抽共用時要多回一份,S28 沒測這點。

## 已讀、無 finding 的部分
- 摘要、白話、為什麼、用詞:無 finding。
- 實測 E1 到 E5:我重跑了其中的 E4。`--config` 空檔蓋掉自動查找、`OASDIFF_FORMAT` 被明指的旗標蓋過、WARN 是 `level` 2、`--version` 輸出 `oasdiff version 1.43.0` 且不受 `.oasdiff.yaml` 影響,都對得上。
- 〈每樣接在哪一道〉:刪除遠端 ref 的跳過,在 `file: scripts/hooks/pre-push:536` 的迴圈開頭,而且秘密掃描那一段在同一個迴圈(531 到 865 行)裡,宣稱成立。
- 〈結果種類〉:十二種的筆數、結果對應的離開碼與記帳,內部一致。
- 〈重用與抽共用〉、〈舊版取法〉對 `_push_range_start`、`_push_mainlines`、`_push_no_mainline`、`_push_pick_base`、`_rg_fork_point` 的描述,我逐一核對過回傳值:a、b、c、d 四種都對得上,「`_rg_fork_point` 把三種收成 None」也屬實(`file: scripts/lumos:59326`)。
- 〈回退〉、〈落地順序〉、〈舊否決比對〉、〈依據來源〉、〈驗收條款〉、〈預期值表〉:除 B1 到 B5 的測項缺口外無 finding。文件內的「要人裁第 N 項」交叉引用全部對得上。

## 實務隱患逐類
- 對外送出:oasdiff 的兩條外連路徑 spec 已處理。⚠ 我沒能驗證局部複製(partial clone)裡 `git show` 會不會向遠端抓缺的 blob,這和「lumos 自己不連網」的說法可能不一致,交編排者判斷是否要補一句。
- 資源與暫存:`_lint_spawn` 開檔與寫檔上限、`_lint_wt_begin` 登記表的做法都存在。每個 ref 最壞約 17 分鐘的算術正確。
- 守衛面與新舊版本混用:沒找到 spec 漏掉的新破口。
- 假安心:B1 與 B4 是 spec 的限制清單沒涵蓋的假乾淨來源。
- 淺層、符號連結:見 B3 和 B4。
- 固定席 `Systems/bound-tests-gate` 的合約(code-loop check 對 impact 固定席綁的測試逐支真跑):這份設計只在該節點補一行排序說明,不改它的檢查行為。不影響。
- 其他計劃連結的固定席節點(room-guard、test-guard、pitfalls-lint-adapter、hook逾時預算、csharp規則包、reversibility-governance-ledger):我只核對了這份設計對它們的宣稱,沒讀節點全文。

最高等級:major;blocking 共 5 條
