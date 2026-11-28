severity: major

## G1 major:降到 standard 後,推送閘實際不要求任何審查,計劃的「一席審查」和「由代碼審的測試品質席抓」都不會發生
severity: major
blocking: 是(照字面實作會讓「命中風險型樣或新告警、但只改測試」的推送完全沒有強制審查、合約測試紅了也不擋)
引句:「WHY:改動裡的程式檔全是測試檔時,命中風險型樣或新告警只到 standard」

1. 計劃的理由是「standard 有一席審查加一席架構對齊,由選擇點變異重跑與代碼審的測試品質席抓」,「不選」裡還嫌 light「連一席找問題的都沒有」。但推送閘只對 high 強制要審查,standard 和 light 在閘上沒有差別。
   - `scripts/lumos:83511`:`if tier != "high" or mech_only:` 直接 `blocked: False`,理由寫成「tier=standard(非 high)」,不讀代碼審留痕。
   - 手冊說 standard 派一位審查員,那是人工慣例,閘不查。所以降級後,測試寫錯放過產品錯誤時,沒有任何機制會攔。
2. 降到 standard 還會一併拿掉另外三件高風險才有的強制:
   - `scripts/hooks/pre-push:641`:`_tier_high -eq 0` 時才帶 `--bound-tests-advisory`。只改測試的推送,綁定測試紅了從「擋」變成「只提醒」。而改測試檔正是最可能弄壞綁定測試的改動。
   - `scripts/lumos:83447`、`scripts/lumos:83451`:advisory 只在 tier 不是 high 時生效。
   - `scripts/lumos:82973`:`stack_questions.gate` 設 `high-only` 時,Kotlin 情境題表態不再核對。
   - `scripts/lumos:25085`:資安席只在 high 要求。
3. 計劃的〈做法〉4、S4、〈實務隱患〉與〈回退〉都沒提到這四項,代價欄只寫「測試輔助檔只有一席看」。
   - 具體例:只改 `app/src/test/x/ATest.kt`,並讓某條綁定測試變紅。現況判 high,硬擋;照計劃判 standard,pre-push 只印提醒就放行。
4. 建議:
   - 把「standard 在閘上等同 light,不強制審查」寫進 WHY 和代價欄。
   - 明講綁定測試降為 advisory 是有意接受,或改成「只改測試」時綁定測試仍硬跑。
   - 另寫一條 S4 反例:只改測試加綁定測試紅,預期不會被放過。

## G2 major:「只改測試」只看程式檔集合,不看風險命中落在哪支檔;命中在非程式副檔名的正式檔也被降級
severity: major
blocking: 是(該審的少審,照字面會漏)
引句:「`_nodehome_code_kind` 認得是程式的檔非空、而且每一支都是測試檔(分級用)。」

1. `_nodehome_code_kind` 認得的副檔名清單是 `scripts/lumos:50090`:`.cs .vue .js .ts .py .kt .kts .java .swift .go .rs .c .sh .ps1` 等。沒在清單的 `.xml`、`.yml`、`.gradle`、`.dart`、`.rb`、`.scala`、`.groovy`、`.properties`、`.toml` 的 kind 是 None,在「程式檔」集合裡看不見。
2. 風險 claims 的掃描範圍比這個清單寬。`_stack_changed_ok`(`scripts/lumos:66965`)只排除 `.md .json .html` 等資料副檔名和測試檔,其他副檔名都掃。
   - `scripts/lumos:67575` 起的型樣,`SELECT…FROM` 和 `INSERT INTO` 帶 `in_strings=True`,MyBatis 的 `mapper.xml` 之類的檔會命中。
   - lint claims 更是由專案設定的任何檔案命中。
3. 具體例:
   - 輸入:範圍內有 `app/src/test/x/FooTest.kt` 與 `src/main/resources/mapper/UserMapper.xml`(新增 `INSERT INTO`)。
   - 預期:風險落在正式檔,維持 high。
   - 照計劃會得到:程式檔集合只有 FooTest.kt,全是測試檔,判 standard,理由還寫「改動的程式檔全是測試檔」。
4. 〈用詞〉「只改測試的改動」只比對檔案集合,和 claims 的來源檔沒有關係。
   - 建議改成「每一條 claim 的檔都是測試檔,且改動裡沒有任何非測試、非簿記、非純文件的檔」。
   - 或把 `_nodehome_code_kind` 為 None 的非文件、非資料副檔名也當非測試。
   - S4 加一條「claims 落在 `.xml`/`.yml`,另有測試檔」→ high。

## G3 major:分級沿用 Kotlin 為主的測試判法套到所有技術棧,排除 `src/main` 擋不住其他語言與其他 source set
severity: major
blocking: 是(正式程式被當測試,少審)
引句:「沿用選擇點那邊改到的行的測試判法(不帶版面就認得 `src/test`、`androidTest`、`testDebug`、`testFixtures`、`sharedTest`、`testing` 模組)」

1. `_choice_is_test`(`scripts/lumos:78837`)的規則有三種:
   - source set 名以 `Test` 結尾或以 `test` 開頭。
   - 路徑段是 `testing` 或 `test-utils`。
   - `_nodehome_is_test` 的 `/test/` 段。
   它原本只用在 `.kt` 檔,漏判最多少挑一些選擇點。計劃把它搬進 `_pitfall_tier`,`_pitfall_tier` 對所有語言生效。
2. 我實跑 `_choice_is_test(p, ({}, {}))`,以下全回 True:
   - `src/testimonials/Carousel.tsx`(前端的「見證」功能資料夾;`window.open(` 會命中風險型樣,現況 high)
   - `server/testing/util.go`
   - `app/src/commonMain/kotlin/x/test/Foo.kt`
   - `app/src/debug/java/x/test/Foo.kt`
   - `app/src/prod/java/x/testing/Foo.kt`
3. 計劃只為 `src/main` 做排除,並在〈實務隱患〉聲稱這「擋住正式程式裡叫 test 的套件」。KMP 的 `commonMain`/`androidMain`、flavor/buildType source set、以及沒有 `src/main` 版面的 JS/Go/Python 專案都擋不到。S4 只測了 `src/main/java/x/test/Foo.kt` 這一種,守不住這句宣稱。
4. 建議:
   - 分級用的測試判法改成較窄的一組:路徑段 `test`/`tests`/`__tests__`、檔名樣式、`src/test*` 且「同一個 source set 前綴不是 main 類」。
   - 或加「同模組有 `src/main` 才認 `testFixtures`/`testing`」之類的對照。
   - S4 加 `src/testimonials/*.tsx` 和 `commonMain/.../test/` 兩條反例。

## G4 major:`skip_dirs` 讀哪一版的設定,計劃自相矛盾,新分支首推與回退都做不到
severity: major
blocking: 是(被審分支能自己排除自己的選擇點,或設定在分支上永遠不生效)
引句:「被審分支不能改自己的設定來排除自己的選擇點;沒有起點時讀工作目錄)」

1. 計劃說照 `_trusted_decl_ref` 的做法。實際 `_lens_trusted_ref`(`scripts/lumos:66186`)讀的是「範圍起點與主線的 merge-base」,不是範圍起點本身。
   - 起點是空樹(新分支首推)時回 `(None, "no-base")`。
   - 沒主線、沒共同祖先、git 失敗時也回 None。
   計劃寫「沒有起點時讀工作目錄」,正好把「被審分支能自己改設定」這個口在最需要擋的情境(新分支首推,從空樹掃)打開。
   - 具體例:新分支同一個提交加入 `choice.skip_dirs: [{"dir":"app/src/main","why":"……十個字以上……"}]`。起點是空樹,讀工作目錄,整個正式碼的選擇點都被略過,推送前那道通過。
   - 對照 `no-base` 的先例(`scripts/lumos:66186` 的說明):「當成沒宣告、不出聲」。fail-safe 方向應該是「全挑」,不是讀工作目錄。
2. 反方向:設定寫在分支上、還沒進主線,讀 merge-base 就是看不到。
   - S6「設 `choice.skip_dirs` 後重跑批 4b」和〈回退〉「刪掉設定就回到全挑」都沒說設定得先進主線才生效。
   - 實驗專案若在長命分支上做,S6 會得到「略過 0 行」卻不知道原因。
   - 回退同理:設定已在主線,分支上刪掉不生效。RETIRE-IF 的「排除了會進正式版的程式一次」之後要立刻止血,做不到。
3. 起點不同也會讓三處算出不同結果。`choice-kill --diff A..HEAD` 自訂起點時,merge-base 與推送前那道可能不同,略過集合不同。choice-kill 沒記帳的行,推送前卻要求處置。計劃「三處都經過它」,但沒說三處用同一個基準。
4. 建議:
   - 沒有可信版本就當沒設,並印一行原因。
   - 〈做法〉1 寫明設定要在主線(merge-base)才生效,choice-points 統計行印「讀自哪一版」。
   - choice-kill、choice-points、推送前三處用同一支函式算基準。

## G5 major:`skip_dirs` 的驗證漏掉「空字串、`.`、`./`、尾斜線、非字串」,一個壞設定就能整批略過
severity: major
blocking: 是(一個筆誤讓所有選擇點被靜默略過,推送前那道也不擋)
引句:「設定壞了(不是清單、少 why、why 不到 10 個實字、dir 是絕對路徑或含 `..`)→ 整個鍵當沒設、印一行原因(不擋,照舊全挑)。」

1. 列出的壞設定只有五種。以「以 `/` 為界的前綴」比對時:
   - `{"dir": "", "why": "除錯版資料夾不進正式版"}`:空前綴比任何路徑都吻合,所有改動行都被略過。它不是絕對路徑、不含 `..`,過得了驗證。
   - `dir` 帶尾斜線(`app/src/debug/`):依字面比會變成 `app/src/debug//` 而全不吻合,debug 資料夾沒被略過,得到的是相反的錯。
   - `./app/src/debug`、`app//src/debug`、反斜線、非字串的 `dir`、非字串的 `why`:計劃沒定義。
2. 「why 不到 10 個實字」也沒定義怎麼算「實字」。`"aaaaaaaaaa"` 和 `"。。。。。。。。。。"` 都算 10 個字元。
3. 〈實務隱患〉只靠 choice-points 統計行「看得到略過幾行」。推送前那道不會對略過比例發出任何提醒。
4. 建議:
   - 驗證前先正規化(去尾斜線、NFC)。
   - 空、`.`、含 `./`、含空段、非字串一律當壞設定。
   - 加一條 S1 反例:`dir: ""`。
   - 推送前那道多印一行略過行數。

## G6 major:「等價先反證」的程序照字面做不出來:`choice-kill` 要工作目錄乾淨,而且只跑「守的測試」
severity: major
blocking: 是(程序卡住,或每個反證代理要留下提交)
引句:「先派一個代理只看那一行與守它的測試、試著寫一支會殺掉它的測試(用 `choice-kill --only` 驗)」

1. `choice-kill` 一開頭檢查工作目錄除簿記檔外乾淨(`scripts/lumos:80103`「工作目錄有未提交改動……先提交再跑」),而且是照 HEAD 在隔離工作樹跑。反證代理剛寫出的測試是未提交的,要驗就得先提交。
   - 驗不出(殺不掉)時,那個提交要退掉。計劃沒寫:誰提交、怎麼退、失敗的試探測試不得留在分支上。
2. 驗證只跑「碰到的進行中計劃綁的測試」(`_choice_guard`)。新寫的測試要先綁進計劃的某條條款,`--only` 才會跑它。〈做法〉3 沒提綁定,代理可能寫了測試卻根本沒被跑到,造成假的「殺不掉」,把真正可補測試的存活放行成等價。
3. 31 個判等價的各派一個代理,各自要提交再跑,同一個工作目錄會互相踩。這和「提速」的目標衝突,計劃也沒說是一支代理處理全部還是逐個。
4. 〈驗收條款〉S5 只用 `[manual:讀手冊確認有這一步]`,沒有任何東西核對「放行理由真的附了反證未果」。至少理由欄位格式沒有檢查。
5. 建議:程序要寫明「先在獨立 worktree 提交候選測試並綁條款,驗完把候選測試留作補測試(殺掉)或整個丟棄(殺不掉)」,批次用 `--only` 多行一次驗。

## G7 major:「殺得掉就改判第 3 層」把規格沒寫的行為錯判成「條款有寫、測試沒驗」
severity: major
blocking: 是(會依錯的層補出沒有規格依據的測試,或跳過第 1 層該問業務的環節)
引句:「殺掉 → 改判第 3 層、測試照補;殺不掉 → 照等價放行」

1. 〈驗收條款〉的四層定義(`scripts/lumos:81521` 的 `_CHOICE_LAYER_ANSWER`)中,第 3 層要求「某條條款的字面就排除了改壞後的行為」,basis 必須引那條條款原文。
   - 第 4 層是「在規格範圍內相同」。測試能殺掉它,只證明行為在實作上有差,不代表規格有排除。
   - 判讀員已判它規格沒要求。被殺掉之後,正確的歸屬是第 1 層(規格沒寫,要問業務)或第 2 層(正文寫了、條款沒收),不是第 3 層。
2. 具體例:改壞前後只差預設逾時 30 秒 vs 31 秒,規格沒說多久。反證代理寫了一支斷言 30 的測試,殺掉了。照計劃改判第 3 層補測試,但第 3 層要引一條不存在的條款,判讀檔的格式檢查會因為 basis 對不上而過不了。
   - 這等於逼代理偽造條款依據,或把測試釘死在規格沒要求的行為上。
3. 建議:殺掉 → 重判為第 1/2/3 層之一,依規格有無寫而定,不得固定第 3 層。把這一條連到〈選擇點存活回指條款〉的層判法。

## G8 minor:`--only` 多行的邊界沒寫清楚
severity: minor
blocking: 否(只是落地時會歧義,不會做錯已寫明的行為)
引句:「`choice-kill --only` 改成可重複給(`action="append"`),解析成一組 (檔, 行)」

1. 沒寫「沒給 `--only`」與「給了空集合」的區別。現有程式碼全部用 `only is None`/`only is not None` 判斷(例:`scripts/lumos:82104`、`scripts/lumos:80057`、`scripts/lumos:80070`)。解析出空集合時,`_choice_reach_only_clash` 會變成永遠互斥,`_choice_kill_pick` 會濾掉全部行。
2. 多行裡有一行不是選擇點行、或所在檔算不出來時,現行單行語意是 rc 2 整個不跑(`scripts/lumos:80123`、`scripts/lumos:80125`)。計劃沒說多行是整批不跑,還是跑能跑的、印出不能跑的。
3. `--max-mutants` 預設 30(`scripts/lumos:79711`),補測試批次(例 66 筆)會被截。S3 沒有「超過上限」那一條,應該說截掉的行要印出來。重複給同一行也沒寫。
4. 〈做法〉2 寫「`--only` 跟 `--no-merge`、`--no-cov`、`--max-mutants` 現在可以同給」,其實現行程式碼只有 `--reach-only` 會互斥(`scripts/lumos:82104`),早就可以同給,屬於措辭不精確。

## G9 minor:略過行數沒定義;三件機制只有一條撤除條件
severity: minor
blocking: 否
引句:「`_choice_changed` 多回傳略過的行數,`_choice_changed_cached` 與推送前那道解構它的地方一起改」

1. 「略過的行數」可以是 diff 增行數,也可以是 `_kt_sit_hits` 過濾 import/空白後的行。後者要先讀被略過檔的內容,而〈做法〉1 把略過放在讀檔之前,取得的只能是前者。S1 期望「略過 1 行」,沒有指定計法,測試會跟著實作漂。
2. RETIRE-IF 只涵蓋「只改測試走 standard」和 `skip_dirs` 兩件。`--only` 多行與反證步驟沒有撤除條件;反證的成效數字(殺掉幾個、花多久)也沒有回頭看的觸發點,日後無法判斷該不該留。
3. 第一條撤除條件靠 loop escape 記錄,而 standard 本來就沒有審查記錄(見 G1),「歸因是測試寫錯」很難被觀察到。

已讀,無 finding:〈實測〉數字、〈不做〉清單、〈依據來源〉表。Meta ACH 的「反證」是否與引用論文原文相符,這份我沒查。

最嚴重:major
blocking 條數:7
