# r3 收貨紀錄(秘密掃描與套件弱點接進推送前,設計審第三輪)

2026-12-09,六席(正確性、邊界、整合、回滾、威脅、架構對齊,都是同一家模型)。30 條;席位標成 major 而且 blocking 的 10 條、minor 20 條。席報告是同目錄六份 `r3-` 開頭的檔,原樣沒動。這一輪被審的那一版凍結在 `r3-snapshot.md`。折入後的計劃在 `docs/lumos-toolchain-knowledge/Projects/秘密掃描與套件弱點接進推送前_計劃.md`。這是上限的最後一輪。

編號:正=正確性、邊=邊界、整=整合、回=回滾、威=威脅、架=架構對齊;後面是報告裡的順序(1、2…)。架構席另有兩個「交編排者、不計入條數」的項,記成架⚠1、架⚠2,不算發現。

結果:30 條全部機械重現到(HIT 30、MISS 0),全部折入。沒有放行、沒有重現不到的。

## 編排者定的方向

編排者把 30 條分成 8 組(G1 到 G8)並各給一個方向。折入代理照做的 6 組;調整了的 2 組(G4 沒有照三個選項原樣做;G8 裡「二進位先看行數統計就略過」評估後不做),都列在最後一節〈方向回報〉。每一個折入代理自己定的判斷列在計劃〈要人裁〉第 28 到 38 項,標「折入代理定、編排者依使用者『無人值守,你代簽』授權代裁,待使用者複核」。

## 逐條去向(30 列)

「怎麼重現」欄:「段」指 `r3-evidence/` 的第幾段(每段一份指令、一份輸出);「讀碼」指對照主線的程式、掛鉤或筆記原文,沒有東西可跑。席位的「觀察」與「判準」分開驗——觀察重現到、但判準沒有照用的,在欄裡寫明。等級欄的 ★ 是席位標成 blocking 的。類別欄是 finding-kind(這一輪被審的是設計文件,沒有程式,所以沒有 code)。

| 編號 | 席 | 等級 | 根因組 | HIT/MISS 與怎麼重現 | 類別 | 去向 | 折在計劃哪一節 |
|---|---|---|---|---|---|---|---|
| 正1 | 正確性 | major ★ | G1 ★ | HIT。第 1 段:五筆都已推上遠端,同一個 `--diff 第2筆..第5筆`,照〈叫法〉讀是 3 筆、照〈要掃哪些提交〉那句(排除遠端已有的)是 0 筆 | spec | 折 | 範圍 1〈叫法〉〈要掃哪些提交〉;S88 |
| 正2 | 正確性 | minor | G3 ★ | HIT。第 2 段:`_push_mainlines` 對遠端名 `mirror`、對網址都回本機 `main` 的上游;只有 `trunk` 而且本機沒有 `main`、`master` 時回空的 | spec | 折 | 範圍 1〈設定〉主線候選;〈照實講的限制〉;S70 |
| 正3 | 正確性 | minor | G8 | HIT(觀察:15 MB 二進位檔那一筆要 21.4 秒)。判準沒有照用:席位建議先看行數統計、是 `-` 就不交給工具;第 1 段同一項實測,屬性檔標成二進位的文字檔統計也是 `-`,而工具掃得到裡面的權杖 | spec | 折(寫成限制,不加略過) | 〈照實講的限制〉二進位大檔;〈實務隱患〉;〈要人裁〉第 35 項 |
| 正4 | 正確性 | minor | G8 | HIT。讀快照:那條回頭條件用「遠端分支被推進的次數」減「帳上乾淨加擋下的筆數」;帳上還有推 tag、被擋沒推成、手動跑的事件 | process | 折 | 〈摘要〉下面 2027-03-31 那條 REVISIT(改成人工抽查) |
| 邊1 | 邊界 | major ★ | G3 ★ | HIT。第 2 段:UTF-16 三種的設定檔照既有讀法都解不出來,位元組裡也找不到 `"secret_scan"`;照快照的規則落進「壞掉、沒有字樣 → 當沒開、不印」 | spec | 折 | 範圍 1〈設定〉的判法表;S39 |
| 邊2 | 邊界 | minor | G6 ★ | HIT。第 4 段:三支檔(一支檔名帶換行)按「提交:檔名」問,3 個請求回 4 行;只交物件編號 3 個請求回 3 行 | spec | 折 | 範圍 1〈指紋〉;〈要掃哪些提交〉`diff-tree` 帶 `-z`;S73 |
| 邊3 | 邊界 | minor | G8 | HIT。第 4 段:淺層複製再開連結工作樹,工作樹自己的 git 目錄底下沒有 `shallow`;`git rev-parse --git-path shallow` 指到共用的那一份 | spec | 折 | 範圍 1〈要掃哪些提交〉淺層;S75 |
| 邊4 | 邊界 | minor | G8 | HIT。讀掛鉤:暫存資料夾建不出來時掛鉤在更前面就 `exit 1`,走不到「不帶 `--push-state`」那一支 | spec | 折 | 範圍 2(那一句拿掉) |
| 邊5 | 邊界 | minor | G3 ★ | HIT。第 2 段:被推的是目前簽出的那一筆、設定檔沒追蹤時,`_nodehome_reader` 不帶 `from_git=True` 讀到磁碟那一份,帶了才讀不到 | spec | 折 | 範圍 1〈設定〉(一律帶 `from_git=True`);S39 |
| 邊6 | 邊界 | minor | G8 | HIT。讀碼:掛鉤兩處(「10 道閘裡的 9 支」「9 道閘」)與 bound-tests-gate 兩處(10 道、七道),快照只寫「那兩處一起改」 | spec | 折 | 範圍 4(四處逐一列出) |
| 整1 | 整合 | major ★ | G6 ★ | HIT。第 1 段:真工具的時間前綴小時不補零(下午兩點是 `d:ddPM`);照快照「兩位數小時」的樣式剝不掉,錯誤行認不出來 | spec | 折 | 範圍 1〈怎麼判讀〉;條款前言(假工具兩種小時都要有);S4 |
| 整2 | 整合 | major ★ | G6 ★ | HIT。第 1 段:新增 `.pfx`、`.p12` 命中規則 `pkcs12-file`,起始行與結束行都是 0;照快照「讀不出行號算沒掃」「讀不到那幾行不給指紋」,每次都擋而且不能放行 | spec | 折 | 範圍 1〈怎麼判讀〉〈指紋〉;〈照實講的限制〉金鑰庫檔;S91 |
| 整3 | 整合 | major ★ | G1 ★ | HIT。同正1(第 1 段) | spec | 折 | 同正1 |
| 整4 | 整合 | major ★ | G3 ★ | HIT。第 2 段:開閘前切出去的舊分支,被推那一版與基準都沒有鍵、主線是 `block`,照快照「任何一版比被推那一版嚴就印放寬並記帳」每次推送都成立 | spec | 折 | 範圍 1〈設定〉放寬延後的條件;S40 |
| 整5 | 整合 | major ★ | G7 | HIT。讀碼:`_lint_waivers_split` 有三處呼叫端,`_lint_waivers_ai_pending` 給推送前小結數 AI 放行的條數;快照只列了兩處 | spec | 折 | 範圍 3(多回一份、三處一起改);S44、S83 |
| 整6 | 整合 | minor | G8 | HIT。讀碼:`t_gov_split_pairs_drift` 要求名單上每一對都找得到字面寫入點;`t_prepush_next_step_is_the_call_the_gate_ran` 要求重查指令等於閘收到的呼叫(快照的重查指令帶了 `--push-state`) | spec | 折 | 範圍 1〈治理帳〉字面寫入點;範圍 2 重查指令;S93、S94 |
| 整7 | 整合 | minor | G8 | HIT。同正4(同一條回頭條件,另一個方向的偏差) | process | 折 | 同正4 |
| 整8 | 整合 | minor | G8 | HIT。讀碼:C# 技能主檔裡搜不到「工具鏈不跑秘密掃描」,有的是〈秘密掃描:專案自己跑,目前不能登記成證據〉小節與「金鑰、連線字串進了版控」那一列;快照的 S47 對它驗不到東西 | spec | 折 | 範圍 4(三處逐一寫);S47 |
| 回1 | 回滾 | major ★ | G2 ★ | HIT。讀快照:略過的環境變數排在讀設定之後;讀設定那幾步丟例外時最外層判沒掃、擋,訊息印的環境變數出路走不到,沒開的專案也被擋。讀碼:Room 守衛先看環境變數 | spec | 折 | 範圍 1〈判定的順序〉末條;〈沒裝、沒掃時怎麼講〉;S89 |
| 回2 | 回滾 | minor | G8 | HIT。讀碼:簿記檔清單沒有 `.lumos/config.json`,改它會讓代碼審留痕失效;在途分支把主線合進來後第一次推,基準還是 `block` | spec | 折 | 〈回退〉專案層兩個成本 |
| 回3 | 回滾 | minor | G8 | HIT。讀快照:停用版只換 lumos 那一側;掛鉤那一段自己壞掉時,略過變數是 lumos 讀的、救不了 | spec | 折 | 〈回退〉工具鏈層第 3 點;S94 |
| 回4 | 回滾 | minor | G8 | HIT。同正4(沒開與停用版期間沒有對應的帳) | process | 折 | 同正4 |
| 威1 | 威脅 | major ★ | G4 | HIT。第 3 段:`git remote set-url` 之後舊位置留下的追蹤分支原封不動,集合差 0 筆;新位置是空的 | spec | 折 | 範圍 1〈要掃哪些提交〉不信追蹤分支的兩種情形;〈照實講的限制〉;S90;REVISIT 2027-03-31 |
| 威2 | 威脅 | major ★ | G5 | HIT。讀掛鉤:lumos 的路徑取自版本庫根、掛鉤由 `core.hooksPath` 指到版本庫裡,兩者都跟簽出的版本走 | spec | 折(寫成限制加回頭條件,不補機制) | 〈摘要〉;〈照實講的限制〉;REVISIT 2027-03-31;〈要人裁〉第 34 項 |
| 威3 | 威脅 | minor | G6 ★ | HIT。第 4 段:`git replace` 之後工具 0 命中、lumos 的數法也看不到那支檔,筆數一致;帶 `GIT_NO_REPLACE_OBJECTS=1` 兩邊都看得到;真推送目的地有原物件。嫁接檔那一半:git 自己印錯誤行、真推送被遠端拒收,不用另外處理 | spec | 折 | 範圍 1〈怎麼叫工具〉固定環境;S23、S92 |
| 威4 | 威脅 | minor | G8 | HIT。讀快照:擋下訊息說指紋不要貼到公開處,而放行檔與治理帳都進版本控制 | spec | 折 | 範圍 1〈指紋〉代價;〈照實講的限制〉 |
| 威5 | 威脅 | minor | G8 | HIT。讀快照:〈實務隱患〉寫「報告不留」,〈照實講的限制〉寫被強制殺掉時會留 | spec | 折 | 〈實務隱患〉個資條 |
| 架1 | 架構對齊 | minor | G8 | HIT。讀碼:`_choice_sg_run` 的等待迴圈綁著常駐記憶體輪詢與選擇點自己的兩種例外 | spec | 折 | 範圍 1〈怎麼叫工具〉(共用函式放哪、哪些留在原處) |
| 架2 | 架構對齊 | minor | G3 ★ | HIT。第 2 段:`_lint_new_relax` 對同一個被擋的推送連印三次「下一次推送起生效」,基準沒變 | process | 折 | 範圍 1〈設定〉(排序沿用 `_LINT_NEW_MODE_RANK`);新立 Issue;〈要人裁〉第 38 項 |
| 架3 | 架構對齊 | minor | G7 | HIT。讀碼:既有做法是在 `_lint_waivers_split` 多回一份;快照另開一支再切一次 | spec | 折 | 同整5 |

架構席交編排者的兩項(不算發現):架⚠1 訊號處理有兩套——計劃補一句為什麼不用兩段式的那一套、連到它的家 [[Systems/guard-kill]](範圍 1〈怎麼叫工具〉;〈要人裁〉第 37 項)。架⚠2 逾時的語意跟新增告警閘不同——列進〈要人裁〉第 32 項,這份不統一。

## 根因分組

| 組 | 條目 | 一條統一規則 |
|---|---|---|
| G1 ★ 手動模式的範圍 | 正1、整3 | 手動模式掃的就是使用者給的那一段;排除遠端已有、排除淺層邊界、讀狀態檔都只屬於推送前模式 |
| G2 ★ 判定順序與例外 | 回1 | 例外照「當下知不知道閘開著」分:還不知道 → 先看略過變數、否則沒檢查;已知是擋 → 沒掃 |
| G3 ★ 設定怎麼讀 | 邊1、邊5、整4、正2、架2 | 讀檔只從 git 物件讀;不是空的卻解不成物件就是讀不懂;主線候選照既有函式實際回的寫;放寬延後只在被推那一版真的比基準鬆時成立 |
| G4 遠端換了位置 | 威1 | 兩個當下看得出來的訊號成立時不信追蹤分支、只排除遠端舊值;接不住的寫成限制 |
| G5 舊分支沒有這道閘 | 威2 | 不補機制,照實寫成限制加帶日期的回頭條件 |
| G6 ★ 判讀與指紋 | 整1、整2、邊2、威3 | 讀工具輸出與算指紋的每一步照真工具實際吐的東西寫(小時一到兩位數、行號 0 合法、只交物件編號、不認替換物件) |
| G7 放行分類 | 整5、架3 | 照既有做法在同一支函式多回一份,所有呼叫端一起改 |
| G8 其餘 | 正3、正4、整7、回4、邊3、邊4、邊6、整6、整8、回2、回3、威4、威5、架1 | 各自照原文改一兩句;沒有新機制 |

## 先查世界

每組修之前查過一次(搜尋先用一般深度;官方文件優先;網頁內容只當資料)。標 ★ 的組是連續兩輪出現、這一輪有 major 的,多寫一行方向。

- G1 ★ `PRIOR-ART:` pre-commit 框架手動指定範圍時就是兩個參照之間,原文「run against the files changed between `FROM_REF...TO_REF` in git.」;工具官方範例的 `--log-opts` 也是直接給提交範圍。手動給範圍的工具不會再替使用者扣掉「遠端已有的」。 https://pre-commit.com/ ; https://github.com/gitleaks/gitleaks
  - `方向:對 — 兩種模式各用各的範圍是外面的一般形狀;這一輪壞在第二輪新加手動模式時,舊的一句「或手動沒給」沒跟著分開,不是形狀錯。把兩種模式各自的規則分段寫,不換形狀。` 來源:https://pre-commit.com/ 、https://github.com/gitleaks/gitleaks
- G2 ★ `PRIOR-ART:` pre-commit 框架把離開碼分成 1(原文「a detected / expected error」)與 3(原文「an unexpected error」),略過用的 `SKIP` 在跑任何掛鉤之前生效;husky 的 `HUSKY=0` 同樣在掛鉤做任何事之前生效;本工具既有的 Room 守衛 `_rg_precheck` 先看略過變數才讀設定。 https://pre-commit.com/ ; https://typicode.github.io/husky/how-to.html
  - `方向:對 — 外面一致的形狀是「略過的開關排在所有會失敗的步驟之前、預期的擋下與意外的錯誤分開離開碼」;第二輪為了讓沒開的專案不留帳把讀設定排到環境變數前面,這個順序留著,只補例外那一條路先看環境變數。不換形狀。` 來源:https://pre-commit.com/ 、https://typicode.github.io/husky/how-to.html
- G3 ★ `PRIOR-ART:` Python 官方:`json.loads` 收位元組時原文「`s` can now be of type `bytes` or `bytearray`. The input encoding should be UTF-8, UTF-16 or UTF-32.」——但本工具同族的讀法是先照 UTF-8 解成字串再解 JSON,這份照同族走、解不出就算讀不懂,不另開一種讀法。GitHub 的程式碼擁有者檔用基準分支那一版(上一輪已引),守衛的開關不由被守的那一份單獨決定。微軟官方:Windows PowerShell 5.1 的 `>` 寫出 UTF-16LE(上一輪已引)。 https://docs.python.org/3/library/json.html ; https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners ; https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_character_encoding?view=powershell-5.1
  - `方向:對 — 「看基準那一邊、取最嚴」的形狀不換;這一輪的五條都是那個形狀落到既有函式上的細節沒對過程式(讀法會退到磁碟、主線候選實際回什麼、放寬的條件寫得太寬、靠字樣分辨)。改成照程式實際行為寫、判法收成一張表,不再加版本或分支。` 來源:https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners 、https://docs.python.org/3/library/json.html
- G4 `PRIOR-ART:` git 官方的書:遠端追蹤分支原文「Think of them as bookmarks, to remind you where the branches in your remote repositories were the last time you connected to them.」;pre-commit 框架在推送前階段先用掛鉤給的遠端舊值、沒有才退到 `--remotes=<遠端名>`,它不比網址、也不查追蹤分支過期沒有(同一個洞,它沒有處理);`git remote get-url` 原文「Configurations for `insteadOf` and `pushInsteadOf` are expanded here.」「With `--push`, push URLs are queried rather than fetch URLs.」 https://git-scm.com/book/en/v2/Git-Branching-Remote-Branches ; https://raw.githubusercontent.com/pre-commit/pre-commit/main/pre_commit/commands/hook_impl.py ; https://git-scm.com/docs/git-remote
- G5 `PRIOR-ART:` git 官方的書:原文「client-side hooks are not copied when you clone a repository」;要強制執行政策,原文「you'll probably want to do that on the server side」。用戶端掛鉤管不到沒帶著它的版本,是這一層的本質;外面的解法是伺服器端(這份的〈不做〉)。 https://git-scm.com/book/en/v2/Customizing-Git-Git-Hooks
- G6 ★ `PRIOR-ART:` 工具用 zerolog 的終端輸出、沒有另設時間格式,zerolog 的預設是原文 `consoleDefaultTimeFormat = time.Kitchen`,Go 官方原文 `Kitchen = "3:04PM"`(小時不補零);工具內建的 `pkcs12-file` 規則只有路徑樣式;git 官方:批次讀物件原文「will read objects from stdin, one per line」;`GIT_NO_REPLACE_OBJECTS` 原文「Setting and exporting this environment variable tells Git to ignore replacement refs and do not replace Git objects.」 https://raw.githubusercontent.com/gitleaks/gitleaks/v8.30.1/logging/log.go ; https://raw.githubusercontent.com/rs/zerolog/master/console.go ; https://pkg.go.dev/time ; https://raw.githubusercontent.com/gitleaks/gitleaks/v8.30.1/config/gitleaks.toml ; https://git-scm.com/docs/git-cat-file ; https://git-scm.com/docs/git
  - `方向:對 — 「不信離開碼、自己讀輸出再對一次數」的形狀上一輪查過、不換;這一輪四條都是讀法的樣式寫得比真工具窄(小時位數、行號 0、檔名字元、替換物件),對策是每個樣式回到工具與 git 的原始定義去抄,並且各配一條用真工具跑的案例。同一類連兩輪出現,所以另外在〈整體方向〉回答要不要繼續用審規格的方式找這種問題。` 來源:https://pkg.go.dev/time 、https://raw.githubusercontent.com/rs/zerolog/master/console.go 、https://git-scm.com/docs/git
- G7 `PRIOR-ART:` 沒有外面的東西可查——這一組是本工具自己的放行檔分類函式怎麼擴充;依據是主線程式原文(`_lint_waivers_split` 上一次加選擇點那一類時就是多回一份、呼叫端一起改)。
- G8 `PRIOR-ART:` git 官方:`GIT_COMMON_DIR` 原文「non-worktree files that are normally in $GIT_DIR will be taken from this path instead」,`git rev-parse --git-path` 會把這類搬移算進去(淺層檔的位置);git 官方的書同上(掛鉤壞掉時用戶端唯一的整支略過是 `--no-verify`)。其餘各條是本工具自己的掛鉤、測試與筆記原文。 https://git-scm.com/docs/git ; https://git-scm.com/docs/git-rev-parse ; https://git-scm.com/book/en/v2/Customizing-Git-Git-Hooks

## 整體方向

問題:一份規格連審三輪,每輪仍有約十條會讓實作做錯的問題(59→42→30 條,重大約 31→17→10),問題越來越偏邊角、多數靠實跑真工具才發現——接下來該繼續審規格,還是把規格定版、進實作,用對真工具的測試與代碼審接手?

查到的:

- Porter、Siy、Toman、Votta 在朗訊做的程式碼檢視對照實驗:檢視的人數、場數、要不要修完再審,原文「none of the independent variables had a significant effect on effectiveness」;要求修完再審的那幾組,間隔時間大約加倍。多審一場不會多找到東西,只會拖長。 https://www.cs.umd.edu/~aporter/html/structure.html
- Google 的設計文件做法(Malte Ubl):原文「Reviews can add a lot of value, but they are also a dangerous trap of overhead」;設計撞到現實就要改,原文「As plans collide with reality…」;有些問題用原型回答比用文件快,原文「'I tried it out and it works'…」。 https://www.industrialempathy.com/posts/design-docs-at-google/
- Martin Fowler 談用例子當規格:原文「Tests are always going to be incomplete…」——例子與測試補不滿規格,反過來規格的散文也補不滿例子;兩邊要一起用。 https://martinfowler.com/bliki/SpecificationByExample.html

這三輪自己的數字:第三輪 30 條裡 21 條出在第二輪修補新寫的句子上(〈修補因果〉),8 條是修補前就有的;10 條 major 裡 7 條(正1、整1、整2、整3、整4、整5、邊1)只要照條款寫出測試、對真工具或真程式跑一次就會紅,2 條(威1、威2)是設計層的問題——測試寫不出來,要靠人想到那個情境。

`方向:判不準,偏向定版進實作 — 再審一輪規格,照前三輪的走勢還會有十條上下,而且多數是「新寫的句子沒對過真工具」這一種,這種問題用真工具的測試找比用審查找便宜,外面的實驗也說多審一場不會更有效;但威1、威2 這種「整個情境沒想到」的問題測試抓不到,三輪裡每輪都還有一兩條,所以定版之後代碼審要留一席專看「哪些推送形狀會讓這道閘無聲不掃」,條款表裡每條用真工具跑的案例都要真的跑(不可以因為沒裝而全部跳過)。這是給編排者的參考,流程怎麼走不由折入代理決定。`

## 修補因果

問題:這一輪的發現,哪些是第二輪的修補(`r3-repair.patch`)造成的?判法:看被點的那句話或那個機制,在那份差異裡是新加的(`+`)、還是修補前就有(第二輪快照 `r2-snapshot.md` 已有同一句)。

**第二輪修補造成的(21 條)**:

| 條目 | 第二輪修補加了什麼 |
|---|---|
| 正1、整3 | 新加「手動模式」這個詞與它的範圍(修補前沒有分兩種模式);〈要掃哪些提交〉那句舊話「或手動沒給」沒跟著改 |
| 回1 | 新寫的判定順序把讀設定排在略過的環境變數之前;最外層接例外那句是修補前就有的,兩句相撞 |
| 正2、整4、架2 | 新加「主線候選用 `_push_mainlines`」「三版取最嚴」「比被推那一版嚴就記 `relax-deferred`」「要等改動上了遠端主線才算數」 |
| 邊2 | 新加「用 `git cat-file --batch` 一個程序讀」 |
| 邊3 | 新加「淺層的邊界提交當成已在遠端」(讀 `shallow` 檔) |
| 邊4、整6(重查指令那一半) | 新加 `--push-state` 與「建不出來就不帶」 |
| 邊6、整8 | 新加文件同步清單裡「那兩處一起改」與技能主檔「同樣語氣的句子」 |
| 整5、架3 | 新加「另開一支函式再分一次」 |
| 整6(本機帳那一半) | 新加本機帳登記兩種事件 |
| 正4、整7、回4 | 新加那條用兩個筆數相減的回頭條件 |
| 架1 | 新加「等待迴圈抽成一支共用的函式」 |
| 整1 | 新加「先剝時間再認錯誤行」的樣式(寫成兩位數小時) |
| 威3 | 新加「沒釘到的設定由筆數對照與錯誤行接住」 |
| 回3 | 新加停用版(只備了 lumos 那一側) |

**修補前就有、前兩輪沒查到的(8 條)**:邊1(靠字樣分辨壞設定檔,第一輪修補加的)、邊5(「讀提交裡的檔、不讀工作目錄」)、整2(讀不到那幾行不給指紋)、威1(只寫了「遠端追蹤資料過期」)、威2(只寫了「分開複製版本會錯開」)、威4(指紋是含秘密那幾行的雜湊)、威5(報告不留)、正3(只寫了很大的文字檔)。

**判不出、兩邊各一半的(1 條)**:回2——在途分支那個成本是第二輪「三版取最嚴」帶出來的;改設定檔讓代碼審留痕失效那一半修補前後都沒寫。

小結:30 條裡 21 條是第二輪修補帶進來的(第二輪是 42 條裡 32 條)。比例差不多,原因也一樣:修補新寫的句子講的是既有函式或真工具的行為,寫的當下沒有每一句都對過程式或跑過。這一輪的對策:每一條新行為配具體例、能跑的都跑過(`r3-evidence/` 四段);這一輪不加新設定鍵、帳欄、旗標或狀態檔,拿掉四樣第二輪加的東西(靠字樣分辨、另開一支分類函式、掛鉤建不出來的分支、兩個筆數相減)。

## 自定的事(折入代理定、編排者依使用者「無人值守,你代簽」授權代裁,待使用者複核)

完整清單在計劃〈要人裁〉第 28 到 38 項。這裡只列跟編排者方向不同、或編排者沒有指定而折入時定下的:

1. 不信追蹤分支用兩個不存狀態的訊號,外加把網址化成同一種寫法再比(G4;編排者給的是「比網址」加三個選項)。
2. 例外發生在算出設定之前時,沒設略過變數就算沒檢查、不擋(G2;編排者只說「先看環境變數」)。
3. 行號 0 的命中給指紋、用物件編號算(G6)。
4. 嫁接檔不另外處理(G6;實測 git 自己會講、真推送被遠端拒收)。
5. 不做「先看行數統計就略過二進位」(G8;編排者列為可考慮)。
6. 繞過次數的回頭條件改成人工抽查 10 筆(G8)。
7. 舊分支那一條的回頭條件用 `git for-each-ref` 看有沒有這種分支還在推(G5)。
8. 同族那句不成立的提示只立 Issue、不在這份改(G3)。
9. 設定檔是空的算那一版沒開(G3;空檔照既有讀法解不出來,但它不可能是「想開而寫壞」)。
10. 擋下與乾淨的第一行都帶目的地網址(G4 接不住的那一種,讓人自己看得出推去哪)。

## 方向回報

- **G4 沒有照三個選項原樣做**:選項一(從 git 的紀錄查上次的網址)實測查不到——追蹤分支的紀錄只寫「update by push」「fetch」,不帶網址;抓取紀錄檔只留最後一次抓取。改成兩個當下看得出來的訊號(推送網址與抓取網址化成同一種寫法後不同;遠端舊值全零而本機有同名追蹤分支),威脅席的重現形狀接得住;接不住的那一種(改指後第一次推一條沒有追蹤分支的新分支)照選項三寫成限制、加回頭條件、訊息帶網址。選項二(存狀態檔)沒做,列在〈要人裁〉第 29 項。新增了一條「把網址化成同一種寫法」的規則,理由:常見的「抓取用 https、推送用 ssh」兩個網址逐字不同,不化就每次都誤判成換了位置。
- **G3 照做,多出一個代價**:「解不出來一律讀不懂」之後,從沒開過這道閘的專案設定檔壞掉也會被擋(〈要人裁〉第 28 項)。
- **G7 照編排者首選**(多回一份、三處呼叫端一起改)。
- **G8「二進位先看行數統計」評估後不做**:會開一個屬性檔的洞(實測)。
- **G5 照做**(不補機制),兩個候選做法寫在回頭條件裡。
- **G1、G2、G6 照做**。
- **機制數量**:這一輪沒有新增設定鍵、治理帳欄位或種類、旗標、狀態檔。新增的規則四條(不信追蹤分支的兩種情形、行號 0 的指紋、固定環境多一個變數、例外分兩種),各自「不加為什麼不夠」在計劃〈審計修正紀錄〉r3 段末;拿掉四樣第二輪的東西。
