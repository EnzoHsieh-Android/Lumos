severity: major

讀過規格全節、讀取器草稿、`res.json` 與主程式相關函式。以下判斷都來自讀碼;沒有建置 dotnet、沒有跑測試,也沒有建任何臨時目錄。

### F1 這次改到的升級檔,讀取器沒看到時會直接放行
severity: major
blocking: 是
引句:「要說明的操作(只看這次新增或改到的升級檔)」
佐證:
- file: `/private/tmp/efg-lab/draft/ef-guard-reader.cs:68` 只走每個資料庫物件「目前設定的升級檔組件」(`assembly.Migrations`)。
- file: `/private/tmp/efg-lab/draft/ef-guard-reader.cs:70` 只拿類別名比對,沒有任何地方檢查 `wanted` 是否全部找到。
- 規格範圍 9 的判不出清單也沒有這一項。

具體輸入與結果:
- 雙資料庫專案有 `Migrations.SqlServer`、`Migrations.Postgres` 兩個組件,Development 設定用 SqlServer。這次在 Postgres 那支刪欄。讀取器看不到它,離開碼 0。
- 啟動專案沒有參考升級檔專案。該資料庫物件落進 `bare`,只提醒,刪欄與忘了產升級檔都放行。
- 兩個資料庫物件,其中一個的專案沒被選中的啟動專案參考。`contexts` 不是 0,範圍 9 的那條不觸發,它的升級檔從頭到尾沒被看。

怎麼改:
- git 列出的每一支新增或改到的升級檔(含 `.Designer.cs`),都要在結果裡對到某個資料庫物件的某個升級檔。對不到就判不出,並點名檔案。
- 規格要寫明「哪支檔算升級檔」、檔案怎麼對到類別。現在完全沒定義,資料夾名可以由 `-o` 任意指定。
- 草稿已有的 `orphans`(缺 `.Designer.cs`)要寫進範圍 9。

### F2 快照已更新、升級檔卻沒了,判定是「沒有忘了產」
severity: major
blocking: 是
引句:「快照跟現在程式裡的資料表比,還差哪些操作。沒欠就是沒有忘了產」
佐證:file: `/private/tmp/efg-lab/draft/ef-guard-reader.cs:94`,`owed` 只比快照與現在的模型。

具體輸入與結果:
- AI 跑 `migrations add` 之後嫌結果不對,直接刪掉兩支升級檔,沒跑 `migrations remove`。解衝突時漏掉升級檔、保留快照也是同一形狀。
- 快照等於模型,欠 0;這次也沒有新增的升級檔。結果離開碼 0,正式資料庫永遠拿不到那個欄位。
- 只刪快照檔、保留升級檔:草稿回 `snapshot:false`、`owed:[]`,也不在 `bare`。範圍 7 寫「快照刪光的擋」,但「有欠才建起點」的流程走不到這個判斷。

怎麼改:
- 加一條只看 git 的檢查:`*ModelSnapshot.cs` 有實質改動,卻沒有任何新增或改到的升級檔,就擋。
- 快照或升級檔被刪除,也用 git 差異判,不要靠讀取器的 `owed`。
- 不要改成「最後一支升級檔的模型要等於快照」。兩條分支各加升級檔再合併時,這個條件本來就不成立。

### F3 只比「種類、表、欄、型別」,起點有舊欠時新欠的被吃掉
severity: major
blocking: 是
引句:「比兩邊欠哪些操作(只比操作種類、表、欄、型別,不比種子資料的值)」
佐證:
- file: `/private/tmp/efg-lab/draft/ef-guard-reader.cs:135` `Say`。第 146 行的 `_ => name` 讓建表、索引、外鍵、資料操作只剩名字。
- 第 95 行附近再做 `.Distinct()`。

具體輸入與結果:
- 起點已欠 `CreateTable Coupon`(之前單次略過或 warn 模式留下)。這次替 Coupon 再加三個欄位、沒產升級檔。兩邊字串都是 `CreateTable Coupon`,只提醒,放行。
- 種子資料用 `DateTime.Now`,起點永遠欠 `UpdateData Plan`。這次真的改了 Plan 的種子值、沒產升級檔,字串相同,放行。
- 起點欠某索引,這次把同名索引改成唯一,同樣放行。

怎麼改:
- 起點比對用操作全內容(草稿的 `Detail`),資料操作另外排除值,或排除起點就每次在變的值。
- 用計數比對,不用集合。
- 做不到的部分,至少讓建表帶欄位清單,並在〈不做〉寫明種子值的盲區。

### F4 手寫的 `UpdateData` 覆蓋既有資料,完全沒有訊息
severity: major
blocking: 是
引句:「手寫的刪種子資料。改欄的新舊型別有一邊看不出來時也算」
佐證:
- file: `/private/tmp/efg-lab/draft/ef-guard-reader.cs:83` `loses` 只認四種來源:操作自帶標記、官方比對器、`DeleteDataOperation`、改欄變窄。
- 第 84 行之後的篩選只留 `loses`、改名、`Sql`。
- EF 只在比對器自己產生的資料操作上標記,手寫的不會有標記。見 [MigrationsModelDiffer.cs](https://github.com/dotnet/efcore/blob/main/src/EFCore.Relational/Migrations/Internal/MigrationsModelDiffer.cs)。

具體輸入:人手在升級檔寫 `migrationBuilder.UpdateData("Customer","Id",1,"Phone",null)`,模型裡沒有對應的種子資料改動。結果連提醒都沒有。同樣效果寫成 `Sql` 反而會提醒。

怎麼改:檔案裡的 `UpdateData` 一律要說明。最低限度比照手寫 SQL 提醒。

### F5 放行指令只拿到指紋,驗不了舊名新名,也分不出是哪一類
severity: major
blocking: 是
引句:「放行指令擋格式不對的;推送檢查讀被推那一版的放行檔再驗一次」
佐證:file: `scripts/lumos:57058`。`cmd_lint_waive` 只收指紋、理由、規則、檔名;`_lint_waive_prep`(`scripts/lumos:57045`)只驗字數。

錯在哪:
- 範圍 8 要求改名寫「對應:舊名 變成 新名」,兩個名字一字不差;遺失資料寫「搬:」或「不要:」。
- 從 `efmig:<雜湊>` 推不出操作種類與名字。放行指令沒跑 dotnet,擋不了「改名卻寫 不要:」或名字寫錯。
- 實作者會在「放行指令重建專案」「讀某個快取」「只驗開頭」之間自己選。

怎麼改,擇一寫進規格:
- 指紋帶種類與名字,例如 `efmig:ren:<舊>:<新>:<雜湊>`。
- 放行指令只驗開頭,名字只在推送時驗,並同步改 S5 與範圍 8。
- 另外記一下冒號要全形半形都收,或在擋下訊息固定印一種。

### F6 「非 0 一律擋」沒排除「閘沒開、或還不知道開沒開」
severity: minor
blocking: 否
引句:「離開碼非 0 一律擋(128 以上照舊整支停下),跟別道」
佐證:file: `scripts/lumos:73255` 起的 `_ss_guarded` 說明:還不知道閘有沒有開就丟例外,不擋。

具體輸入:`ef_guard` 沒開的專案,模組載入失敗或讀設定時 git 出錯,推送被擋,跟 S8 衝突。

怎麼改:規格寫明,判出閘開著之前的錯誤回 0 並印一句。

### F7 warn 模式下判不出、逾時的行為沒寫
severity: minor
blocking: 否
引句:「判不出就擋,講原因與下一步」
具體輸入:`gate=warn` 且建置失敗。範圍 9 說擋,範圍 2 的 warn 語意是只提醒。範圍 10 又把「設成只提醒」當逾時出路。
怎麼改:寫明 warn 下判不出與逾時都回 0。

### F8 指紋漏掉註記,註記改了說明仍然有效
severity: minor
blocking: 否
引句:「操作內容(含新舊型別)算出;內容變了就要重新說明」
佐證:file: `/private/tmp/efg-lab/draft/ef-guard-reader.cs:158` 只反射公開屬性。EF 的註記要用 `GetAnnotations()` 拿,不是屬性。
具體輸入:放行後手改改欄操作的 `SqlServer:Identity` 註記,指紋不變。
怎麼改:`Detail` 併入排序後的註記,新舊欄都併。

### F9 ⚠ 有子模組的專案會一直判不出
severity: minor
blocking: 否
引句:「在共用的隔離工作樹取出被推的那一版,還原套件」
佐證:file: `scripts/lumos:36039` `_isolated_worktree` 只做 `worktree add --detach`,不初始化子模組。
具體輸入:共用類別庫放在子模組的 C# 專案,建置必敗,每次推送都擋,出路只剩略過或關閘。
怎麼改:支援子模組,或在〈不做〉寫明並讓訊息點名這個原因。

### 各節結論
- **已讀無 finding:** 白話、需求原話、重述、協調者裁示、為什麼、依據來源、回退。
- **放寬長度免說明:** 在列出的條件下沒找到會遺失資料的反例。改名加放寬、表改名加放寬都會因舊模型對不上而照擋,方向偏保守。
- **起點共用:** 跟 `_es_judge`(`scripts/lumos:73870` 一帶)的現況一致。
- **圖譜節點:**
  - `bound-tests-gate`:只新增一道閘,不改代碼審的合約測試判定。
  - `secret-scan`:時間上限預設改成呼叫端傳入,只要原預設 60 秒不變就不影響。
  - `contract-diff`:共用函式與各自的狀態檔,不影響它宣稱的行為。

### 實務隱患
- **併發:** 放行檔寫入沿用既有上鎖,讀取器資料夾用隨機名,沒有新增問題。
- **效能:** 欠操作時要建兩版,合計 300 秒。逾時有三條出路,已講清楚。
- **資源:** dotnet 的建置伺服器與 MSBuild 節點會脫離程序群組,S11 的整組收掉收不到。實作要加 `-nodeReuse:false` 與 `UseSharedCompilation=false`。
- **回滾:** 關閘即可,沒有資料要救。
- **不可逆:** 這道要防的就是資料遺失,F1、F3、F4 是漏放路徑。
- **安全與外呼:** 會執行專案程式碼、下載套件,規格已揭露,單人威脅模型下不另提。

最嚴重等級 major;blocking 5 條(F1–F5),另 4 條 minor。實際模型編號:`claude-sonnet-5-6`。
