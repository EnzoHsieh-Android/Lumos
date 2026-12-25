severity: major

### 四種結果從 `_ns_tr_judge` 的回傳分不出來
severity: major
blocking: 是
判準:照字面接既有判定,會把「早就有、後來刪掉或搬走」的測試報成「當時沒有」;另有回傳值在四種結果裡沒有位置。

引句:「它已經會取 C# 的方法段、跳脫引號、認子模組、管時間上限」
引句:「| 這次沒驗成 | 找不到而歷史沒抓全;git 失敗;逾時 | 擋,講原因與指令(補抓歷史、重跑) |」

1. 判定回傳的是 `(yes|no|undecidable|skip, 中文或混合字串)`(file: `scripts/lumos:69479`、`scripts/lumos:69545`)。要分「驗不了」和「這次沒驗成」,只能比對字串:
   - 「驗不了」是 `"outside"`、`"平台根跟子模組有關"`。
   - 「沒驗成」是 `"逾時"`、`"git grep rc=…"`、`"列不出推送版本的子模組清單"`、`"時間用完"`。
2. 鄰居 `_dispositions_check_test` 是照 `_test_in_tree` 的代碼值(`outside`、`notfound`、`error`)分流,不比對句子(file: `scripts/lumos:101817`)。改一個措辭,分類就靜默跑掉。
3. `("skip","平台跳過")`(測試索引是空的或建不起來)不在表裡四種的任何一種。
4. 第①道查的是目前工作目錄,查不到就回 `("no","dangling")`,根本不去舊版本找(file: `scripts/lumos:69532`)。
   - 我在臨時 repo 實跑:`test_old` 在舊版本有、現在刪掉,回 `('no', 'dangling')`。
   - 照表會歸成「當時沒有」。風險高的計劃不擋懸空測試,提醒就會講反,還叫人「真的是新行為就拿掉標記,補預期值表那一列」。
5. 判定器自帶的 `notes` 寫的是「推送版本」「判不了,不擋」(file: `scripts/lumos:69545` 一帶)。規格閘照 `_ns_test_refs_collected` 的寫法把它印出來,會和「風險低沒驗成要擋」互相矛盾。
6. 建議在 spec 寫明下面三點:
   - 讓 `_NsTrJudge` 另外交出代碼值(例如 `outside`、`submodule`、`timeout`、`git-error`、`skip`、`not-in-worktree`),既有三個呼叫端的回傳形狀不變。
   - `skip` 與「第①道就沒過」各歸哪一種。
   - 規格閘自己組訊息,不照印 `notes`。

### 交出平台索引沒講呼叫端的解包要跟著改
severity: minor
blocking: 否
判準:漏改會當場丟例外,測試抓得到,屬文件精度。

引句:「`_spec_gate_prepare` 把它建好的平台索引一併交出來,不另建一份」

1. `cmd_spec_gate` 是把 `prep` 那 7 個值整組解包的(file: `scripts/lumos:19131`)。多交一個值,這一行就要改。
2. `_spec_gate_front` 只把 `prep[4]` 傳給 `_spec_gate_twoway_gate`,再傳給 `_spec_gate_twoway_static`(file: `scripts/lumos:19014`、`scripts/lumos:17802`)。範圍 2 要用索引和 `refs`,這兩支的參數也要改。
3. `_platform_test_index` 回 6 個值,`prepare` 現在丟掉 `pdata` 和 `hay_for`(file: `scripts/lumos:18999`)。要寫明交的是整個 6 值的 tuple,因為 `_NsTrJudge` 要整包。

### 收尾漏掉規格閘筆記裡兩行會過時的敘述
severity: minor
blocking: 否
判準:只影響筆記,不影響程式行為。

引句:「收尾:問題單結案;[[Systems/規格閘]] 講」

1. spec 只點名三處:風險低放行條件、選擇點守的測試、流程那一段。
2. file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:130` 寫「第 3 層要引有綁測試或只標人工驗的條款(不是 keeps…)」。S3 做完就直接相反。
3. file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:40` 的誠實界線寫「keeps 既存性用整個樹的整字搜尋」。範圍 2 做完就不成立。
4. 建議兩行都列進收尾。

### 改共用的 `_plan_first_commit` 沒提另一個呼叫端
severity: minor
blocking: 否
判準:行為只從「查不到」變成查得到,沒找到具體做錯的場景。

引句:「`_plan_first_commit` 的 git log 加 `-m`」

1. 除了規格閘,存量漂移的 c4 列證據也呼叫它(file: `scripts/lumos:83507`)。
2. 加 `-m` 後,c4 對「合併提交裡才加入的計劃」會拿到合併提交。spec 應寫一句這是預期的,並在該處跑一次確認。
3. 我在小 repo 實測:計劃在分支上提交、再合併時,取最後一筆仍是原提交,這個常見情形不受影響。

### 四問逐一答
1. **分層與依賴方向:對齊。**
   - 規格閘直接用 `_ns_tr_judge` 有先例:每支檔有家的 `_nodehome_tag_judge` 就是跨功能呼叫它(file: `scripts/lumos:65662`)。不必先抽共用。
   - 要注意的是回傳契約(第一條),以及解包處(第二條)。
2. **命名與錯誤處理:部分不對齊。**
   - 擋下走 `_spec_gate_twoway_gate` 回 None、離開碼 1,前綴沿用 `[spec-gate] 風險低:`,風險高只印不改離開碼,都和鄰居一致。
   - 靠比對原因字串分流在本專案算壞做法,鄰居用的是代碼值(第一條)。
3. **第二種做法:沒有引入。**
   - 查第一次提交沿用 `_plan_first_commit`。
   - 子模組與取方法段沿用 `_NsTrJudge`。
   - 舊的 `_test_exists_before`、`_test_name_in_rev` 一起刪,反而少一種。
   - 淺複製 spec 沒指名函式,實作應沿用 `_git_is_shallow`(file: `scripts/lumos:14463`)。
4. **落點:`Systems/規格閘` 正確。** 它的負責範圍已含風險低放行條件和選擇點,不必另開一篇。收尾清單要補第三條那兩行。

附註:派工尾端的圖譜節點只有規格閘和那張問題單。規格閘沒有合約行;它記的行為裡,被這份設計改到的就是上面列的幾行。問題單只是背景,不受影響。

臨時目錄 `/tmp/lumos-seat-work/既有行為測試比兩版清單/架構對齊-sonnet` 已刪。

總結:最嚴重的是四種結果無法從既有判定的回傳可靠分出,且「早就有、後來刪掉」會被講成「當時沒有」;blocking 共 1 條。
