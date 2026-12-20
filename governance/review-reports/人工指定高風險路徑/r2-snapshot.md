---
type: project
status: doing
created: 2026-11-09
updated: 2026-12-18
tags:
  - type/project
  - status/doing
  - scope/guards-gates
related:
  - "[[Projects/簡報審查抓到的機制缺口_計劃]]"
lands_in:
  - Systems/pitfalls-code-loop
  - Systems/anchor-integrity
  - Systems/arch-alignment-lens
---
# 人工指定高風險路徑_計劃

## 白話

推送前會替這次改動算一個風險分級,最高級(high)才會派資安席與多個審查角度。現在的分級只認幾種 Python 與 SQL 的寫法,改到付款、訂單狀態這類程式時照樣說「沒命中風險型樣」,少派了該派的席([[Issues/付款與並行的程式改動沒被判成高風險]])。

這份計劃讓專案自己列出敏感路徑(例如付款、登入的資料夾):改到清單裡的檔,這次改動就升最高級。清單讀「跟主線分岔那一版」的,被審的分支自己改清單不會當場生效;改清單要簽名,走既有的裁判檔簽名那一道。程式裡出現付款或並行的寫法、但那支檔不在清單裡時,只印提醒請人補清單,不升級。

做法是使用者 2026-12-11 裁的四件(原文在 [[Projects/Android流程與搶票功能_調研]]〈使用者 2026-12-11 的裁定〉):主訊號用宣告路徑、長相只對帳;命中升最高級;宣告讀主線分岔點那一版、改清單要人簽;[[Issues/高風險改動用輕量審查通過也能推送]] 先修(已由 [[Projects/高風險改動要高風險審查留痕_計劃]] 修掉)。

跟裁定字面不同的一處(2026-12-18 AI 代裁,待使用者複核):裁定選項寫的是「設定檔新鍵」,這份改成 `.lumos/` 底下獨立一支宣告檔。理由:簽名那一道是整支檔算雜湊,專案設定檔別的鍵常改,放在同一支檔會讓不相干的改動也要簽名;獨立一支檔就能直接用既有的簽名機制,不用新增推送閘。「讀主線分岔點那一版」「改清單要人簽」兩件照裁定。使用者要維持設定檔新鍵的話,代價是另做一種只對單一鍵算雜湊的簽名。

## 量測(2026-12-18)

問題單的修好條件是先拿考題量兩個數字。語料是四個公開開源庫最近的提交,只算改到正式碼的:dotnet/eShop 97 個、nopSolutions/nopCommerce 266 個、woocommerce/woocommerce-android 288 個、dotnet-architecture/eShopOnContainers 177 個,共 828 個;另外量了 android/nowinandroid 158 個與 spring-projects/spring-petclinic(第一次 87 個、第二次因測試路徑判法收緊算成 77 個)當沒有付款程式的對照。量法:對每個提交的增行(去掉測試路徑、註解行、字串內容)比型樣。

第一次量(候選寬詞表,問「拿來升級會多判多少」):數「現行沒判高、候選會判高」的提交。

| 候選 | 多判高的提交 | 逐筆看過的結果 |
|---|---|---|
| 付款字樣(payment、refund、billing、stripe、checkout、charge、invoice、payout、wallet 與中文幾個詞) | 四個電商庫共 84 個,各庫多 5%、10%、14%、8%;兩個對照庫 0 個 | 真的動到收錢或退款邏輯的約 13 個(一成半);其餘是帳單地址欄位、畫面文字與版面、改名與搬命名空間、事件註冊、資料表欄位 |
| 並行寫法(鎖、原子操作、版本欄位、交易隔離級別) | 共 6 個,各庫不到 1.5% | 5 個是真的並行程式;1 個是整批排版改動裡剛好有一行 |

第二次量(照〈做法〉7 最後定的詞表,問「提醒會多常出現」):數會印補清單提醒的提交,不管現行判不判高。

| 語料 | 改到正式碼的提交 | 會印付款提醒 | 會印並行提醒 | 任一 |
|---|---|---|---|---|
| eShop | 97 | 6(6.2%) | 3(3.1%) | 6(6.2%) |
| nopCommerce | 266 | 25(9.4%) | 1(0.4%) | 26(9.8%) |
| woocommerce-android | 288 | 36(12.5%) | 4(1.4%) | 40(13.9%) |
| eShopOnContainers | 177 | 13(7.3%) | 1(0.6%) | 13(7.3%) |
| nowinandroid | 158 | 0 | 0 | 0 |
| spring-petclinic | 77 | 0 | 0 | 0 |

結論:在程式裡比付款字樣當升級條件,六次有五次是誤判,而且電商專案每十個提交就多一個要過最高級審查;這跟 2026-12-11 的裁定同方向(長相不直接升級)。當提醒用時,電商專案大約 6% 到 14% 的提交會看到一行,沒有付款程式的專案看不到。並行寫法誤判少,但量太小,照同一個裁定只拿來提醒。另一個量不出來的:最危險的並行寫法是「先讀、判斷、再寫」而完全沒用鎖,這種沒有任何長相可比,只有知道那支檔是敏感區才抓得到——這是選宣告路徑的主要理由。

量測限制:語料全是公開開源庫,沒有用任何消費專案;「真的動到」是讀命中行與提交標題判的,單人判讀、沒有第二人複核,而且只對第一次量的寬詞表做過,第二次量的提醒沒有逐筆判真假;宣告路徑的漏判率(該列沒列)沒有任何來源量過,這次也量不到。

REVISIT:2027-03-18 宣告路徑上線後,在有宣告的專案用 git 歷史離線重跑分級,數「改到敏感路徑」升級的提交與「不在清單但有付款或並行寫法」提醒的提交;提醒多、補清單少就檢討提醒的型樣或給專案關掉提醒的寫法,有消費專案的真實樣本後補量漏判。

## 現況(讀程式,主線 88c357707;以程式碼為準)

- 分級函式 `_pitfall_tier` 的升級來源有三種:殘留索引與問答帳(`_residual_tier_hits`,看的是改到索引守的檔、存著殘留決策的筆記、治理帳的問答列)、增行命中 `_PITFALL_DIFF_PATTERNS`(Python 的檔案與 HTTP 呼叫、鎖、SQL 字樣)或 SQL 拼接、專案宣告的 linter 報的新告警裡推送閘接不住的那部分。專案沒有辦法說「這個資料夾是敏感區」。殘留命中時 `_pitfall_tier` 提早回傳。
- 哪一版的宣告可信:`_lens_trusted_ref` 回(版本, 原因碼),版本是起點與主線的分岔點;原因碼有 no-base(起點是空樹)、no-mainline、no-common-ancestor、git-failed。`_trusted_decl_ref` 是包一層給目標架構與角色鏡頭用的,附的說明文字是它們的措辭,空樹起點不出聲。
- 讀某一版的 JSON 檔:`_lumos_config_at_ref` 分四態(讀到、那版沒有、檔在但讀不懂、git 失敗),`rel` 參數可換檔名。它只讀版本,不讀工作目錄。
- 路徑樣式:`_config_glob_error` 擋非字串、空白、./ 或 / 開頭、反斜線;`_path_special_chars` 擋五類字元(控制、格式、行分隔、段分隔、代理),韓文填充字這類看不見但歸在一般字母的不擋;「沒有斜線、第一段有萬用字元算太寬」是直接寫在 `_arch_targets_config` 裡的一行判斷,不是共用函式。比對用 `_glob_first_match`(標準函式庫的 fnmatch:星號會跨斜線;開頭的 `**/` 去掉再試一次;中間的 `/**/` 至少要有一層資料夾才中);`_arch_target_rule_index` 在它外面多一層只收程式檔的過濾。
- 改到哪些檔:殘留分級用 `git diff --name-only -z --no-renames`,刪除與改名的新舊路徑都列得到。分級函式收到的檔清單是從差異的增行與刪行收的,純改名、只改權限、非程式副檔名、測試與簿記檔都不在裡面,不能拿來比清單。
- 簽名:`governance/anchor-baseline.json` 記每支裁判檔的雜湊。`lumos anchor approve --note` 對 `_anchor_files_for` 給的清單重算雜湊寫回,並記一筆治理帳;清單在工具鏈自己是全部測試檔與掛鉤,在消費專案是會裝進去的那幾支掛鉤。`lumos anchor verify` 只逐條比基準線裡登記過的檔(另查掛鉤資料夾有沒有多檔少檔),沒有基準線檔時直接回 0;它比的是工作目錄的檔。
- 付款字樣的既有詞表:`PITFALL_CLASSES` 的 payment 類(金流、payment、stripe、billing、退款、refund、扣款;規格閘的門與 `lumos pitfalls <計劃>` 在用),差異模式沒用它。
- 外來文字印出前的既有做法:`_kill_esc` 把控制字元與雙向覆寫字元換成反斜線加 u 加四位十六進位的寫法;預設只處理上面那五類,名字出口另帶 `hidden=True, wide=True` 連看不見的填充字與寬字元一起處理。
- 分級的輸出誰看得到:推送前掛鉤呼叫 `lumos pitfalls --diff` 三處都把標準錯誤丟掉;high 時掛鉤印一句寫死的「程式碼裡有高風險寫法」再轉印人讀輸出。推送判定 `lumos code-loop check` 的小結自己印幾行以「提醒:」開頭的字(例:改到而沒被看過的檔),那是推送時看得到的出口。
- 獨立一支宣告檔的前例:舊檔清單 `.lumos/arch-legacy.json` 由 `_arch_legacy_at` 讀,嚴格 UTF-8、四態、形狀不對算讀不懂。
- 核可指令寫的治理帳不記是人還是 AI 執行的;放行紀錄與預期值表簽核有(`_waive_origin_tty`)。

## 做法

1. **宣告檔**。專案在 `.lumos/risk-paths.json` 寫 `{"paths": ["<樣式>", …]}`。讀法比照舊檔清單 `.lumos/arch-legacy.json` 的那一支(`_arch_legacy_at`):嚴格 UTF-8、容許開頭 BOM、狀態四種(讀到、那版沒有、讀不懂、git 讀不出)。
   - 樣式先正規化再檢查:轉 NFC;結尾是斜線的資料夾寫法(`src/Payments/`)補成 `src/Payments/**`。
   - 每條樣式要過:`_config_glob_error`、`_path_special_chars`、以及「要有斜線、第一段不含萬用字元」。最後一項從 `_arch_targets_config` 抽成共用函式,兩邊叫同一支;敏感路徑這邊多容許開頭一個 `**/`(檢查的是去掉它之後的部分),所以 `**/Payments/**` 合法、`**/*.cs` 不合法。中間的 `/**/` 最多 4 個。
   - 清單最多 200 條、可以是空的;檔案最多 256 KiB。
   - 整份算讀不懂的情形:頂層不是物件、沒有 `paths` 鍵、有 `paths` 以外的鍵、`paths` 不是清單、任一條不過、超過條數或大小上限、不是 UTF-8、不是 JSON。
2. **讀哪一版**。起點與終點用 `_diff_range_ends` 取(沒有 `..` 的單一版本範圍也取得到起點)。可信版本用既有的 `_trusted_decl_ref`(不另外直呼 `_lens_trusted_ref`),替它補一份敏感路徑用的說明文字常數,寫法比照目標架構與角色鏡頭各自那一份:
   - 有分岔點:讀那一版。
   - 本機沒有主線(no-mainline):讀起點,跟既有宣告的預設一樣。
   - 起點是空樹(no-base,整個 repo 第一次推):沒有更早的版本,讀範圍終點那一版。
   - 沒有共同祖先、git 讀不出:見第 5 點。
   - 讀任何一版之前先用 `_git_commit_exists` 確認那個提交在本機存在;不存在(淺層複製常見)照「git 讀不出」處理,不當成那版沒有宣告檔。
   - 範圍終點是工作目錄(還沒提交)而需要讀終點時,讀工作目錄那支檔:只收一般檔案(符號連結、資料夾、其他種類算讀不懂)、先看大小再讀、同樣剝 BOM。
   - 被審分支新增或拿掉清單裡的路徑,要等合進主線才生效;同一次推送「拿掉清單又改程式」照舊清單判。
3. **改到哪些檔**。殘留分級已經有一段用 `git diff --name-only -z --no-renames` 列改動檔名的程式,抽成共用函式,殘留分級與這裡叫同一支:新增、修改、刪除都算,改名的新舊兩個路徑都算。路徑轉 NFC 後逐條比:先用 `_glob_first_match` 同一套比法(星號會跨斜線、開頭 `**/` 去掉再試),樣式中間有 `/**/` 時再把每個 `/**/` 換成一個斜線各試一次(雙星號可以代表零層資料夾,跟 git 忽略檔與 CODEOWNERS 的講法一致);這一層包在敏感路徑自己的小函式裡,不改共用比法在別處的行為。不排除任何路徑,測試、簿記、文件都照清單比。清單是空的就不跑這一步。大小寫照檔名原樣比。
4. **升級與理由**。有檔命中就升 high,理由句「改到專案宣告的敏感路徑(前三支檔名,超過寫共幾支;讀的是哪一版的清單)」。`_pitfall_tier` 改成先收齊殘留、敏感路徑、風險型樣三種理由再一起回,任一種有就是 high,理由用分號串起來,不再因為殘留命中就提早回傳。檔名與樣式印出前過 `_kill_esc(hidden=True, wide=True)`(既有名字出口用的那一組,連看不見的填充字與寬字元一起處理)。
5. **讀不出時**。下面說的「當成改到」都只在這次範圍至少改了一支「宣告檔自己、簽名基準線檔、自動帳本」以外的檔時才升級——只修宣告檔的那次推送不會被自己卡成 high。
   - 要讀的那一版沒有宣告檔:當成沒宣告,不升、不出聲;專案別的設定檔壞掉不影響。
   - 要讀的那一版有檔但讀不懂:升 high,理由句說敏感路徑宣告檔讀不懂、當成改到,並講是哪一版。
   - 沒有共同祖先、git 讀不出、或要讀的提交本機沒有:改看範圍終點那一版(終點是工作目錄就看工作目錄)有沒有宣告檔,有就升 high,理由句講是哪一種;沒有就不升。這裡比「起點是空樹」嚴(那邊照終點的清單逐條比):空樹是真的沒有更早的版本,這三種是有但找不到,所以只要專案有清單就當成改到。
   - 清單讀到了、不是空的,但列檔名的 git 指令失敗:升 high,理由句說列不出改了哪些檔、當成改到。
6. **寫錯路徑看得見**。清單是從某個版本讀到的時候,用 `_residual_tree_paths` 列那一版的全部路徑,某一條樣式一支都比不到就記成「比不到檔的樣式」。路徑數乘樣式數超過 200 萬就不查,並在輸出標明這次沒查;列不出那一版的路徑、或清單是從工作目錄讀的,也標沒查。
7. **長相只對帳**。掃增行時沿用現在掃風險型樣的同一道過濾(非簿記的程式檔、不是測試基礎設施路徑、不是註解行、字串內容先挖空),另外不算測試路徑與第 3 點命中的檔。兩類各自最多一行提醒,列前三支檔名與共幾支:
   - 付款:增行命中 `PITFALL_CLASSES` 的 payment 類任一條(只讀這張表、不改它,所以規格閘的門不受影響)。
   - 並行:新常數兩組,依副檔名選。不放進 `PITFALL_CLASSES`:那張表是規格閘判門用的,加一類會改到門的判定。`.cs`:DbUpdateConcurrencyException、IsConcurrencyToken、IsRowVersion、ConcurrencyCheck 與 Timestamp 兩個屬性、RowVersion、ExecuteUpdate 與 ExecuteUpdateAsync 呼叫、Interlocked 的成員、SemaphoreSlim、Monitor.Enter 與 Monitor.TryEnter、ReaderWriterLock、IsolationLevel 的成員。`.kt`、`.kts`、`.java`:Version 與 Lock 兩個註記、LockModeType、OptimisticLock、Mutex 建構、withLock 呼叫、synchronized 區塊與 Synchronized 註記、AtomicInteger、AtomicLong、AtomicReference、AtomicBoolean、compareAndSet、ReentrantLock、ReentrantReadWriteLock、Semaphore 建構、交易註記的 isolation 設定。其他副檔名不比並行。
   - 句尾分三種:可信版本有清單的說「是敏感區就補進清單(改清單要簽名)」;可信版本沒有、但這次範圍終點有宣告檔的說「清單合進主線後才生效」;兩邊都沒有的說「專案還沒有敏感路徑清單」並給檔名。
   - 不升級、不記治理帳。
   - 已知會多印的:跨行字串中間的行、行尾註解、區塊註解中間不以星號開頭的行,現有的逐行過濾認不出(那支過濾自己寫明跨行不處理)。提醒不擋也不升級,這份不另做跨行判讀。
8. **提醒從哪裡印**。提醒不印到標準錯誤:推送前掛鉤呼叫分級時把標準錯誤丟掉,印在那裡推送時看不到。改成:
   - 第 6、7 點的結果由一支獨立的函式算,只在差異模式的分級裡呼叫一次,放進結果的 `risk_paths` 欄;其他讀同一份結果的呼叫端不受影響。
   - `lumos pitfalls --diff` 的人讀輸出在 tier 那一行後面印提醒行(標準輸出)。
   - 推送判定(`lumos code-loop check`)的小結照既有提醒行的寫法印同樣幾行;放行與擋下都印。這是推送時看得到的地方。
   - 推送前掛鉤在 high 時印的固定句現在寫死「程式碼裡有高風險寫法」,靠敏感路徑升級時這句不對;改成不講原因的中性句,原因看它下面轉印的 tier 理由。
9. **改清單要簽名**。走裁判檔簽名既有的「名單對不對得上」那一條(現在用來抓掛鉤資料夾多檔少檔),不另立第二種判法:
   - `_anchor_files_for` 在宣告檔存在時多回這一支(工具鏈與消費專案都算;不存在時不回,核可時也不提醒缺檔)。
   - `lumos anchor verify`:宣告檔存在而基準線沒登記它,算名單對不上、回 1,訊息講這支檔還沒簽名與核可指令。登記過之後的內容改動與刪除,由既有的逐檔比對擋。
   - 沒有基準線檔的專案:現在一律回 0(漸進採用,[[Systems/anchor-integrity]] 記的做法)。這份改一處:沒有基準線但有宣告檔時回 1 並請人先核可——寫了敏感路徑清單就等於開始用簽名。沒有宣告檔的專案照舊回 0。那篇筆記同一次改。
   - `lumos anchor approve`:宣告檔讀不懂(第 1 點)時拒絕核可、回 2、不寫基準線,訊息講哪一條不過。改清單一定要核可,所以寫壞的清單在進主線前就被擋下,不用等到合併後才靠分級升 high 發現。
   - 這次核可的變更含宣告檔時,治理帳那一筆多記是誰簽的,沿用放行紀錄既有的判法(`_waive_origin_tty`):有終端先問一句、答 y 記人簽、答別的不核可;沒有終端記 AI 簽。變更不含宣告檔的核可照舊不問。裁定說的是「要人簽」,工具做得到的是「看得出是不是人簽」;AI 代簽不擋,事後查得到。
   - 推送前掛鉤擋下時的說明文字現在只提測試程式與掛鉤腳本,補上敏感路徑宣告檔。
10. **輸出**。`lumos pitfalls --diff --json` 多一欄 `risk_paths`(物件):`state`(沿用讀宣告既有的四個值 missing、ok、unreadable、git-failed)、`why`(可信版本的原因碼,沒有就空字串;多一個值 no-commit 表示提交本機沒有)、`ref`(讀的版本,工作目錄寫 worktree,沒讀寫空字串)、`hits`(命中的檔)、`dead`(比不到檔的樣式)、`dead_checked`(這次有沒有查)、`unlisted`(不在清單但有長相的檔與類別)、`pending`(可信版本沒有而終點有宣告檔)。字串照 JSON 既有的輸出方式,不另外處理。
11. **說明**。宣告檔怎麼寫(含樣式語意:星號會跨斜線、雙星號可以是零層、資料夾寫法、大小寫照原樣)、代價(清單太寬整個專案都是 high)、改清單要簽名,寫進 lumos-project-notes 的代碼審與推送那一份、提到裁判檔簽名的自檢與自動跑兩份指令說明,以及 [[Systems/pitfalls-code-loop]] 與 [[Systems/anchor-integrity]];問題單改成已修並指到這裡。

## 驗收條款

- [S1] 當主線分岔點那版的宣告檔列了付款資料夾、這次改動修改其中一支 C# 檔而沒有命中任何風險型樣,分級應是 high,理由含「敏感路徑」與那支檔名 [test:t_risk_paths_declared_hit_goes_high]
- [S2] 當同樣的宣告方式、改動修改清單內的一支 Kotlin 檔,分級應是 high [test:t_risk_paths_declared_hit_goes_high]
- [S3] 當改動只碰清單外的程式檔,分級應照舊是 standard,理由不含「敏感路徑」 [test:t_risk_paths_outside_stays_standard]
- [S4] 當被審分支同時拿掉清單裡的樣式並修改原本命中的檔,分級應照主線分岔點那版的清單判成 high [test:t_risk_paths_reads_merge_base_version]
- [S5] 當被審分支才新增宣告檔並修改新清單命中的檔,分級不應因敏感路徑升級 [test:t_risk_paths_reads_merge_base_version]
- [S6] 當清單內的檔被刪除,或被改名搬到清單外,分級應是 high [test:t_risk_paths_delete_and_rename_count]
- [S7] 當要讀的那一版沒有宣告檔、同版的專案設定檔是壞的 JSON,分級不應因此升級,輸出不應有敏感路徑字樣 [test:t_risk_paths_absent_is_silent]
- [S8] 當要讀的那一版的宣告檔讀不懂(壞 JSON、形狀不對、有一條樣式不合規則、超過條數上限),分級應是 high,理由說宣告檔讀不懂 [test:t_risk_paths_unreadable_goes_high]
- [S9] 當起點跟主線沒有共同祖先、範圍終點那版有宣告檔,分級應是 high 並講算不出分岔點;終點那版沒有宣告檔時不應升級 [test:t_risk_paths_no_trusted_ref]
- [S10] 當改動同時改到帶殘留合約守的檔與敏感路徑,tier 的理由應兩種都有 [test:t_risk_paths_reason_joins_residual]
- [S11] 當清單裡有一條樣式在那一版比不到任何檔,`lumos pitfalls --diff` 的標準輸出應有一行以「提醒:」開頭、講有樣式比不到檔,JSON 的 risk_paths 欄應列出那一條 [test:t_risk_paths_dead_pattern_reminds]
- [S12] 當改動在清單外的 C# 檔增加含付款字樣的程式行與並行寫法、在清單外的 Kotlin 檔、Kotlin 腳本檔與 Java 檔增加並行寫法,分級應維持 standard,標準輸出應有付款與並行各一行提醒並列出檔名 [test:t_risk_paths_unlisted_shape_reminds]
- [S13] 當宣告檔存在,錨點清單應含它;檔不存在時不應含,核可時也不應提醒它缺檔 [test:t_risk_paths_file_is_anchored]
- [S14] 當宣告檔核可過之後內容被改或被刪,錨點驗證應失敗並列出這支檔;重新核可後應通過 [test:t_risk_paths_change_needs_approve]
- [S15] 當命中清單的檔名、或不在清單但有長相的檔名含雙向覆寫字元或看不見的填充字,理由句與提醒行應把那個字元印成看得見的跳脫寫法 [test:t_risk_paths_reason_escapes_names]
- [S16] 當沒有宣告檔、改動也沒有付款或並行寫法,`lumos pitfalls --diff --json` 既有欄位的值應跟改之前相同,只多一欄 risk_paths [test:t_risk_paths_absent_is_silent]
- [S17] 當付款字樣或並行寫法只出現在清單內的檔、測試路徑、註解行、字串內容,或並行寫法出現在不比並行的副檔名,輸出不應有補清單的提醒 [test:t_risk_paths_unlisted_shape_reminds]
- [S18] 當宣告檔存在、基準線沒登記它(一組基準線有別的檔,一組整份基準線都沒有),錨點驗證應失敗並講這支檔還沒簽名;沒有宣告檔也沒有基準線時,錨點驗證應照舊回 0 [test:t_risk_paths_change_needs_approve]
- [S19] 當範圍起點是空樹、範圍終點那版有宣告檔並改到清單內的檔,分級應照終點那版的清單判成 high [test:t_risk_paths_empty_tree_reads_head]
- [S20] 當清單讀到了而且不是空的、列改動檔名的 git 指令失敗,分級應是 high,理由說列不出改了哪些檔 [test:t_risk_paths_names_unknown_goes_high]
- [S21] 當清單內的路徑是測試檔、文件檔,或檔名用分解形式的 Unicode 寫成而樣式用合成形式,分級應是 high [test:t_risk_paths_matches_any_file_kind]
- [S22] 當專案沒有宣告檔、改動有付款字樣,提醒行應說專案還沒有敏感路徑清單並含宣告檔的檔名 [test:t_risk_paths_unlisted_shape_reminds]
- [S23] 當目標架構宣告的樣式沒有斜線或第一段有萬用字元,抽出共用函式之後應照舊整份不用並印同一句警告 [test:t_risk_paths_shared_glob_rule_keeps_arch_targets] [keeps]
- [S24] 當分級算出補清單或比不到檔的提醒,`lumos code-loop check` 的標準輸出應印出同樣的提醒行,放行與擋下兩種結果都印 [test:t_risk_paths_reminders_reach_push_summary]
- [S25] 當推送前掛鉤遇到 high,它印的固定句不應含「程式碼裡有高風險寫法」,應請人看下面列的理由 [test:t_risk_paths_prepush_high_text_neutral]
- [S26] 當要讀的那個提交在本機不存在(淺層複製)、範圍終點有宣告檔,分級應是 high 並講讀不到那一版;不應當成沒有宣告 [test:t_risk_paths_missing_commit_not_silent]
- [S27] 當要讀的那一版宣告檔讀不懂、這次範圍只改宣告檔與簽名基準線檔,分級不應因敏感路徑升級 [test:t_risk_paths_unreadable_goes_high]
- [S28] 當樣式中間有雙星號、開頭是雙星號加資料夾名、或是結尾帶斜線的資料夾寫法,應照零層也算、任意深度、整個資料夾三種語意命中;開頭雙星號後面直接接萬用字元的樣式應算讀不懂 [test:t_risk_paths_glob_semantics]
- [S29] 當範圍寫成沒有兩個點的單一版本,分級應照那個版本當起點正常判,不應說算不出可信版本 [test:t_risk_paths_single_rev_range]
- [S30] 當本機沒有 main 也沒有 master、起點那版有宣告檔並改到清單內的檔,分級應是 high [test:t_risk_paths_no_mainline_reads_base]
- [S31] 當宣告檔是空物件、paths 是 null、不是 UTF-8、超過大小上限,或工作目錄的宣告檔是符號連結,應算讀不懂;開頭帶 BOM 的合法宣告應讀得到 [test:t_risk_paths_file_shapes]
- [S32] 當路徑數乘樣式數超過上限,不應查比不到的樣式,JSON 應標這次沒查,分級照常 [test:t_risk_paths_dead_check_budget]
- [S33] 當可信版本沒有宣告檔、這次範圍終點有,而清單外的檔有付款字樣,提醒行應說清單合進主線後才生效 [test:t_risk_paths_unlisted_shape_reminds]
- [S34] 當宣告檔讀不懂,`lumos anchor approve` 應拒絕核可、回 2、不改基準線檔,訊息講哪一條不過 [test:t_risk_paths_approve_rejects_unreadable]
- [S35] 當核可的變更含宣告檔而且在沒有終端的環境執行,治理帳那一筆應記成 AI 簽;變更不含宣告檔時那一筆不應多這個欄位 [test:t_risk_paths_approve_records_origin]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 主線版宣告 `src/Payments/**`;分支把 `src/Payments/PaymentService.cs` 的一行 `return total;` 改成 `return total + fee;` | tier high;理由含「敏感路徑」與 `src/Payments/PaymentService.cs` | 使用者 2026-12-11 裁定「宣告路徑+長相只對帳」「升最高級」 |
| S2 | 主線版宣告 `app/src/main/java/shop/payment/**`;分支改 `app/src/main/java/shop/payment/PaymentRepository.kt` 一行算式 | tier high | 使用者 2026-12-11 裁定「宣告路徑+長相只對帳」;派工規矩「Kotlin 與 C# 共用的行為兩邊都要驗」 |
| S3 | 同 S1 的宣告;分支只改 `src/Catalog/CatalogService.cs` 一行算式 | tier standard;理由不含「敏感路徑」 | [[Issues/付款與並行的程式改動沒被判成高風險]] 的修好條件(一般改動不被多判) |
| S4 | 主線版宣告 `src/Payments/**`;分支把宣告改成空清單,同時改 `src/Payments/PaymentService.cs` | tier high | 使用者 2026-12-11 裁定「讀主線分叉點那一版」 |
| S5 | 主線版沒有宣告檔;分支新增宣告 `src/Payments/**` 並改 `src/Payments/PaymentService.cs` | tier standard | 使用者 2026-12-11 裁定「讀主線分叉點那一版」(分支自己加的清單不當場生效) |
| S6 | 主線版宣告 `src/Payments/**`;一組:分支刪掉 `src/Payments/Old.cs`;另一組:分支把 `src/Payments/Old.cs` 改名成 `src/Misc/Old.cs` | 兩組都是 tier high | 本篇〈審查帶過來的問題〉「改到的檔要自己算」 |
| S7 | 主線版沒有 `.lumos/risk-paths.json`,`.lumos/config.json` 內容是 `{壞` ;分支改一支沒有付款與並行寫法的程式檔 | tier standard;標準輸出與標準錯誤都沒有「敏感路徑」字樣 | 本篇〈審查帶過來的問題〉「讀不出時」那一條(沒宣告的專案,別的設定壞掉不該變 high) |
| S8 | 主線版宣告檔七組:內容 `{壞`;`{"paths": "src"}`;`{"paths": ["/abs/**"]}`;`{"paths": ["src"]}`(沒有斜線);`{"paths": ["*/pay/**"]}`(第一段有萬用字元);`{"paths": ["src/a/**"], "x": 1}`(多一個鍵);201 條合法樣式。分支改任一支程式檔 | 七組都是 tier high;理由含「讀不懂」 | 本篇〈做法〉1、5(有宣告而讀不懂時當成改到) |
| S9 | 分支是孤兒歷史(跟主線沒有共同祖先);一組終點版有宣告檔,另一組沒有 | 第一組 tier high、理由含「算不出」;第二組 tier standard | 本篇〈做法〉5 |
| S10 | 主線版殘留索引守 `a.py`、宣告 `src/Payments/**`;分支同時改 `a.py` 與 `src/Payments/PaymentService.cs` | tier high;理由同時含「殘留」與「敏感路徑」 | 本篇〈審查帶過來的問題〉「理由串接」 |
| S11 | 主線版宣告 `src/Payments/**` 與 `src/Paymnets/**`(拼錯,樹裡沒有);分支改清單內一支檔 | 標準輸出有一行以「提醒:」開頭、含「比不到」;JSON risk_paths 的 dead 含 `src/Paymnets/**`、不含 `src/Payments/**`,dead_checked 是 true | 本篇〈審查帶過來的問題〉「寫錯路徑要看得見」;設計審 r1 正確性席與整合席(印在標準錯誤推送時看不到) |
| S12 | 主線版宣告 `src/Payments/**`;分支在 `src/Orders/OrderService.cs` 加兩行 `await _payment.RefundAsync(order);` 與 `Interlocked.Increment(ref left);`、在 `app/src/main/java/shop/stock/Stock.kt` 加一行 `mutex.withLock { left -= 1 }`、在 `build-logic/stock.gradle.kts` 加一行 `val n = AtomicInteger(0)`、在 `app/src/main/java/shop/stock/Seat.java` 加一行 `synchronized (this) { left--; }` | tier standard;標準輸出有一行含「付款」與 `OrderService.cs`,另一行含「並行」與共 4 支 | 使用者 2026-12-11 裁定「長相不直接升級,只在長相出現在沒宣告的地方時提醒補清單」;型樣來自本篇〈量測〉;派工規矩「Kotlin 與 C# 共用的行為兩邊都要驗」 |
| S13 | 專案根有 `.lumos/risk-paths.json`;另一組沒有 | 第一組錨點清單含這支檔;第二組不含,核可輸出沒有缺檔提醒提到它 | 使用者 2026-12-11 裁定「改清單要人簽」 |
| S14 | 宣告檔核可後把 `src/Payments/**` 改成 `src/Pay/**`;另一組核可後刪掉宣告檔 | 兩組錨點驗證都回 1 並列出 `.lumos/risk-paths.json`;各自重新核可後回 0 | 使用者 2026-12-11 裁定「改清單要人簽」 |
| S15 | 主線版宣告 `src/Payments/**`;分支新增三支檔:檔名含雙向覆寫字元(碼位 202E)的一支在 `src/Payments/` 底下、一支在 `src/Orders/` 底下並含付款字樣;檔名含韓文填充字(碼位 3164)的一支在 `src/Payments/` 底下 | 理由句與提醒行含反斜線加 u202e 這六個字、反斜線加 u3164 這六個字,都不含那兩個字元本身 | [[Systems/hook信任邊界]] 外來文字回顯的既有做法;設計審 r1 邊界席(預設的跳脫認不出填充字) |
| S16 | 沒有宣告檔的專案;改一支沒有付款與並行寫法的程式檔 | JSON 的 claims、tier、tier_reason、suite 這些既有欄位跟主線版工具的輸出相同;多一欄 risk_paths、state 是 missing | 本篇〈回退〉的訊號(沒有宣告檔的專案分級結果不變) |
| S17 | 同 S12 的宣告;五組:S12 的付款與並行那幾行改成註解行;同樣的字放進字串內容;同樣幾行加在 `src/Payments/` 底下的檔;同樣幾行加在測試路徑的檔;`web/src/stock.ts` 加一行 `mutex.withLock(() => left--)` | 五組的輸出都沒有補清單的提醒 | 使用者 2026-12-11 裁定「只在長相出現在沒宣告的地方時提醒」;註解與字串不算程式是既有風險型樣的掃法;本篇〈做法〉7(其他副檔名不比並行) |
| S18 | 三組:有基準線(只登記一支別的檔)、專案新增宣告檔;沒有基準線檔、專案新增宣告檔;沒有基準線檔也沒有宣告檔 | 前兩組錨點驗證回 1,輸出含 `.lumos/risk-paths.json` 與 `anchor approve`;第三組回 0 | 使用者 2026-12-11 裁定「改清單要人簽」;第一次建立清單也是改清單 |
| S19 | 範圍起點是空樹;終點版宣告 `src/Payments/**` 並有 `src/Payments/PaymentService.cs` | tier high;理由含「敏感路徑」 | 本篇〈做法〉2(沒有更早的版本可信時讀終點那一版) |
| S20 | 主線版宣告 `src/Payments/**`;測試把列檔名的那一次 git 呼叫換成失敗 | tier high;理由含「列不出」 | 本篇〈做法〉5;殘留分級「列不出改了什麼當成碰到」的既有做法 |
| S21 | 主線版宣告 `src/Payments/**`;三組:分支改 `src/Payments/tests/PayTests.cs`;改 `src/Payments/README.md`;宣告改成 `src/付款é/**`(合成形式)而分支改的檔在資料夾名用分解形式寫的 `src/付款é/A.cs` | 三組都是 tier high | 本篇〈做法〉3(清單寫了什麼就是什麼;路徑轉 NFC 再比) |
| S22 | 沒有宣告檔的專案;分支在 `src/Orders/OrderService.cs` 加一行 `await _payment.RefundAsync(order);` | tier standard;提醒行含「還沒有敏感路徑清單」與 `.lumos/risk-paths.json` | 本篇〈做法〉7;[[Issues/付款與並行的程式改動沒被判成高風險]] 的症狀(沒宣告的專案至少看得到一句) |
| S24 | 同 S12 的專案與改動,另加一條比不到的樣式 `src/Paymnets/**`;一組照常放行,另一組讓合約測試那一道擋下 | 兩組 `lumos code-loop check` 的標準輸出都有含「付款」、含「並行」、含「比不到」的三行提醒 | 設計審 r1 正確性席與整合席(推送前掛鉤把分級的標準錯誤丟掉,提醒要印在推送判定的小結才看得到) |
| S25 | 推送前掛鉤的原文 | 不含「程式碼裡有高風險寫法」;high 的提示句含「理由」二字 | 設計審 r1 正確性席(靠敏感路徑升級時原本的固定句講錯原因) |
| S26 | 本機是深度 1 的淺層複製、沒有 main 與 master,範圍起點是遠端給的舊提交編號(物件不在本機);終點版宣告 `src/Payments/**`,改 `src/Catalog/CatalogService.cs` | tier high;理由含「讀不到」;risk_paths 的 why 是 no-commit | 設計審 r1 邊界席(物件不存在時既有讀法回「那版沒有檔」,會無聲漏審);git 文件:cat-file 對不存在的物件回非零 |
| S27 | 主線版宣告檔內容 `{壞`;一組:分支只把宣告檔改成合法內容並重簽基準線檔;另一組:分支另外再改一支文件檔 | 第一組 tier 不是 high;第二組 tier high、理由含「讀不懂」 | 設計審 r1 邊界席(修宣告檔的那次推送不該被壞宣告卡住) |
| S28 | 主線版宣告四組,各改一支檔:`src/**/Payments/**` 改 `src/Payments/X.cs`;`**/Payments/**` 改 `mod/a/Payments/X.cs`;`src/Payments/` 改 `src/Payments/sub/X.cs`;`**/*.cs` 改任一支檔 | 前三組 tier high、理由含「敏感路徑」;第四組 tier high、理由含「讀不懂」 | git 忽略檔文件:斜線加雙星號加斜線代表零層或多層資料夾、開頭雙星號加斜線代表任何位置(https://git-scm.com/docs/gitignore);設計審 r1 邊界席 |
| S29 | 主線版宣告 `src/Payments/**`;在主線頂端的工作目錄改 `src/Payments/PaymentService.cs`(未提交),範圍寫 `HEAD` | tier high;理由含「敏感路徑」、不含「算不出」 | 設計審 r1 正確性席與邊界席(單一版本範圍要取得到起點) |
| S30 | 主線叫 `trunk`、本機沒有 main 與 master;起點版宣告 `src/Payments/**`,改 `src/Payments/PaymentService.cs` | tier high;理由含「敏感路徑」 | 本篇〈做法〉2(沒有主線時讀起點,跟既有宣告的預設一樣) |
| S31 | 主線版宣告檔六組:`{}`;`{"paths": null}`;含一個不是 UTF-8 的位元組;300 KiB 的合法 JSON;開頭帶 BOM 的 `{"paths": ["src/Payments/**"]}`;另一組在孤兒歷史上、工作目錄的宣告檔是指向別處的符號連結。前四組與最後一組改任一支程式檔,第五組改 `src/Payments/A.cs` | 第一到四組 tier high、理由含「讀不懂」;第五組 tier high、理由含「敏感路徑」;符號連結那組 tier high | 本篇〈做法〉1、2;設計審 r1 邊界席與正確性席(形狀與讀法沒講到的格子) |
| S32 | 主線版宣告 200 條比不到的樣式;測試把上限調成 10,樹裡有 20 支檔 | JSON risk_paths 的 dead 是空的、dead_checked 是 false;tier 跟沒有這 200 條時相同 | 設計審 r1 邊界席(200 條死樣式對 5 萬支路徑實測 6.4 秒) |
| S33 | 主線版沒有宣告檔;分支新增宣告 `src/Payments/**`,並在 `src/Orders/OrderService.cs` 加一行 `await _payment.RefundAsync(order);` | tier standard;提醒行含「合進主線後才生效」、不含「還沒有敏感路徑清單」 | 設計審 r1 正確性席(分支自己加了清單時說「還沒有清單」不對) |
| S34 | 專案的宣告檔內容 `{"paths": ["*/pay/**"]}`;執行核可 | 回 2;基準線檔內容不變;輸出含「第一段」 | 設計審 r1 邊界席(寫壞的清單要在進主線前擋下);GitHub 對寫壞的 CODEOWNERS 只標示不擋(https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners) |
| S35 | 在沒有終端的子程序裡執行核可兩組:宣告檔剛改過;只有一支掛鉤檔改過 | 第一組治理帳新增的那一筆 origin 欄是 ai;第二組那一筆沒有 origin 欄 | 使用者 2026-12-11 裁定「改清單要人簽」;設計審 r1 整合席(簽名看不出是不是人簽) |

## 不做

- 不把程式長相(付款字樣、並行寫法)當升級條件;量測與 2026-12-11 的裁定都指向只提醒。
- 不改既有風險型樣、殘留、新告警三種升級來源各自怎麼判,也不改 high 之後的編制與下游閘。
- 不替工具鏈自己或任何專案寫清單;清單內容是專案的人決定的。
- 不做計劃風險往下傳到分級(2026-12-11 裁定放第二階段)。
- 不支援根目錄單一檔的樣式(樣式要有斜線,跟目標架構宣告同一套規則)。
- 不改共用比法(`_glob_first_match`)在目標架構與共改排除那幾處的行為;雙星號零層只在敏感路徑自己那一層補。
- 不做大小寫不敏感的比對,也不看進子模組裡面的路徑(子模組更新只列得到子模組那個路徑本身);寫錯靠比不到的提醒看見。
- 不替長相提醒做跨行字串與行尾註解的判讀。
- 不防刻意偽造:照工具鏈的威脅模型,防的是照流程走卻漏審,不是蓄意繞過簽名。
- 派工鏡頭不另附敏感路徑段;審查席從 tier 理由看得到。
- 提醒不記治理帳、不做關掉提醒的開關;到期照 REVISIT 用歷史離線重算再決定。

## 實務隱患

- 改到敏感路徑會升 high,合約測試從只提醒變成硬擋、表態與資安席都跟著來;清單寫太寬,整個專案每次推送都是 high。說明文字要講這個代價。
- 宣告合進主線前不生效:專案第一次加清單的那個分支自己不受它管。
- 分支開出去之後主線才加清單:那個分支推送時讀的是分岔點那一版(沒有清單),照 standard 審;合進主線後,主線的檢查讀到新清單會判 high、找不到最高級的審查留痕而紅。這個紅是對的(改到敏感區而沒過最高級審查),補救是把主線合進分支重判後補審,或帶理由的 `lumos code-loop skip --note`。合併前把主線合進分支(專案的合併流程本來就要求)可以提早看到。
- 主線不叫 main 或 master 的專案:本機找不到主線,讀的是範圍起點;分兩次推送(先拿掉清單、再改程式)第二次讀到的是拿掉後的版本。擋這件事的是簽名:拿掉清單要核可、留一筆治理帳。認主線名稱的那支函式是多處共用的,這份不改它。
- 消費專案的 CI 沒有跑裁判檔簽名驗證(只有推送前掛鉤跑);繞過掛鉤推上去的清單改動,CI 不會因為沒簽名而紅。這跟既有掛鉤檔的簽名同一個天花板。
- 核可指令一次重簽全部裁判檔(既有行為):為了清單核可時,其他裁判檔若剛好也改了會一起被簽;核可輸出會列出變了哪幾支。
- 新分支第一次推、遠端還沒有主線時範圍從空樹算,讀的是終點那一版;這時被審分支自己的清單就是依據。
- 簽名驗的是工作目錄的檔、分級讀的是版本裡的檔;工作目錄有沒提交的清單改動時,簽名那一道先擋。
- 併發:分級與驗證都只讀;核可寫基準線檔是既有行為,這份沒有新增寫入。
- 效能:每次分級多一次讀檔與一次列檔名的 git 呼叫;有宣告時再多一次列整棵樹(殘留分級已有同樣的呼叫,上限 60 秒),列不出就不印比不到的提醒。增行掃描多比一組型樣,跟既有風險型樣同一個迴圈。
- 金流:這份不碰任何收錢、退款的程式;計劃裡的 payment 字樣是量測語料與提醒用的詞表。
- 守衛面:這份改的是推送前的風險分級與裁判檔簽名兩個守衛,所以走完整設計審與最高級代碼審;簽名那一道多驗一支檔,既有測試檔與掛鉤的驗法不變。
- 已排除:對外送出:只讀本機 git 與檔案,不呼叫任何外部服務
- 已排除:不可逆:只算分級與印提醒,不寫專案檔也不寫治理帳;核可指令寫的基準線檔與治理帳都是既有行為
- 提醒不擋:付款字樣的提醒在電商專案大約每十個提交出現一次,看多了會被忽略;上面的 REVISIT 到期要數。

## 回退

- 單一專案要停:刪掉 `.lumos/risk-paths.json`(要簽名),合進主線後分級回到沒有這條。
- 工具出錯把不該升的升成 high 時:high 不是擋下,走帶理由的 `lumos code-loop skip --note` 照樣推得出去,留痕可查;再修工具。
- 簽名那一道誤擋時(宣告檔沒動卻說對不上):`lumos anchor approve --note` 重新核可就過,留痕可查;再修工具。
- 永久撤除:另開提交拿掉讀宣告的那一段與錨點清單那一項,宣告檔留在專案裡無害。不對實作提交下 git revert(提交帶著只往後加的審查帳)。
- 要不要回退的訊號:沒有宣告檔的專案分級結果跟改之前不同;或宣告了的專案,清單外的改動被說成改到敏感路徑。

## 審查帶過來的問題

設計輸入,原文在 `governance/review-reports/簡報審查抓到的機制缺口/` 的 r1、r2 席報告;括號裡的 c、b、i、a 編號是 `r1-intake.md`、`r2-intake.md` 收貨時編的流水號(c 正確性、b 邊界、i 整合、a 架構對齊),對照與原文出處在那兩份收貨紀錄的判讀表:

- 不能用提交訊息標記:合併主線、空樹起點、壞編碼訊息、壓提交都會讓標記失效或誤升(r1 c1、c2、b1、b2、b3、i13)。這份不用提交訊息。
- 讀哪一版設定:起點要用主線分叉點那一版,否則分兩次推送就能先拿掉清單再改程式(r2 c2、b2、i1、a1)。見〈做法〉2、8。
- 改到的檔要自己算:分級函式收到的清單已濾掉刪除、改名、權限、二進位與 .md/.json 的刪除,還會重複(r2 c1、b1、i2)。見〈做法〉3。
- 讀不出時:沒宣告這個鍵的專案設定檔壞掉不該變 high;要分 git 讀不出與內容壞掉(r2 b3、c8、a3)。當時宣告是設定檔裡的一個鍵,現在是獨立一支檔,同一件事變成「沒有宣告檔的專案,別的設定壞掉不該變 high」。見〈做法〉5。
- 寫錯路徑要看得見:推送路上只讀 JSON、人讀輸出只在 high 時印(r2 b4、i3、c10、a4)。見〈做法〉6、9。
- 理由串接:殘留命中時提早回傳,會吞掉新理由(r2 b5、c7、i7)。見〈做法〉4。
- 下游影響:合約測試變硬擋、high-only 表態閘、掛鉤提醒文字(r1 b6、i2;r2 i11)。見〈實務隱患〉。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 用路徑清單指定敏感區、改到就加嚴審查 | GitHub CODEOWNERS 用路徑樣式指定誰必須審;語法錯的那一行會被略過,所以寫錯路徑要另外看得見 | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners |
| 宣告讀目標分支那一版,改動自己帶的版本不生效 | GitHub 文件:合併請求用的 CODEOWNERS 是基底分支上的那一份 | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners |
| 宣告讀主線分叉點那一版、讀不出分四態 | 本 repo 既有的 `_lens_trusted_ref` 與 `_lumos_config_at_ref` | `scripts/lumos` |
| 改清單要簽名,掛在裁判檔簽名那一道 | 本 repo 既有的錨點基準線與核可指令;使用者 2026-12-11 裁定「改清單要人簽」 | `scripts/lumos`;[[Projects/Android流程與搶票功能_調研]] |
| 程式長相不直接升級、只提醒 | 本篇〈量測〉:付款字樣多判高的提交約一成半是真的;使用者 2026-12-11 裁定 | 本篇〈量測〉;[[Projects/Android流程與搶票功能_調研]] |
| 樣式中間的雙星號可以是零層資料夾、開頭雙星號加斜線代表任何位置、結尾斜線是資料夾 | git 忽略檔文件對三種雙星號的定義;CODEOWNERS 沿用同一套 | https://git-scm.com/docs/gitignore |
| 寫壞的清單在核可時擋下 | GitHub 對寫壞的 CODEOWNERS 只在檔案頁標示與提供錯誤清單 API、不擋合併,要擋得自己在流程裡驗;codeowners-validator 這類工具就是在 CI 驗語法 | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners ;https://github.com/mszostok/codeowners-validator |
| 提醒印在推送判定的小結、不印標準錯誤 | 本 repo 推送前掛鉤把分級的標準錯誤丟掉(讀程式);提交前框架 pre-commit 預設也把通過的掛鉤輸出藏起來,要看得到得另外指定 | `scripts/hooks/pre-push`;https://pre-commit.com/ |
| 獨立宣告檔的讀法、核可記是誰簽的 | 本 repo 既有的 `_arch_legacy_at` 與 `_waive_origin_tty` | `scripts/lumos` |
| 不能用提交訊息標記、改到的檔要自己算、理由串接 | 這份計劃移出前兩輪設計審的席報告與收貨判讀 | `governance/review-reports/簡報審查抓到的機制缺口/r2-intake.md` |

PRIOR-ART: GitHub CODEOWNERS 用路徑指定敏感區要誰審,而且合併請求讀的是基底分支上的那一份(https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners),寫錯的行會被靜默略過;本 repo 讀宣告與簽名的零件都已經有,最小解是把它們接到分級函式,不新增推送閘。
RETIRE-IF: 有宣告這個檔的專案,一年內清單裡的路徑一次都沒被改到(用 git log --name-only 離線算)→ 檢討清單是否過時或拿掉這個機制;或推送閘改成不再依分級決定審查編制。

## 審計修正紀錄

- 前掃(2026-12-18,一位):23 項,細目與修改前後對照在 `governance/review-reports/人工指定高風險路徑/r1-intake.md`。
- r1(2026-12-18,四席):28 條/blocking 8/四席都判重大,折 25 條、附理由放行 3 條;最大的三件是提醒印在推送時看不到的地方、要讀的提交不在本機時被當成沒有宣告、樣式語意與寫壞的清單沒有合併前的檢查。
- r1 席報告與收貨判讀在 `governance/review-reports/人工指定高風險路徑/`(`r1-intake.md` 的〈r1 收貨〉與〈先查世界〉)。
- r1 新增機制各自為什麼不能不加:核可時驗宣告檔(不加的話寫壞的清單合進主線後整個專案每次推送都是 high,而且沒有任何合併前的檢查);核可記是誰簽的(不加的話裁定的「要人簽」連事後查都查不到);比不到檢查的量上限(不加的話 200 條乘 5 萬支檔實測 6.4 秒、每次推送算好幾次);雙星號零層(不加的話照 CODEOWNERS 習慣寫的樣式會無聲漏掉一層,而且不算整條比不到、提醒也不出聲)。
