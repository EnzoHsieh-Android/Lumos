# 改動選擇點怎麼做(lumos-code-loop 的附檔)

Kotlin 專案、或明寫 `csharp-xunit`、`swift-xctest` 測試平台的 C#、Swift 專案,改到 `.kt`、`.cs`、`.swift` 正式碼時,`code-loop pass` 之前照這份做完;入口是 `SKILL.md`。

**改動選擇點**(支援 Kotlin、C#、Swift;Kotlin 專案照舊,C# 與 Swift 要在 `.lumos/config.json` 明寫 `csharp-xunit`、`swift-xctest` 測試平台才做,差異見這份最後;宣告了其他程式語言時,選擇點看不懂的檔由 `choice-points` 與推送判定的放行小結印沒看提醒,只提醒不擋,[[Projects/CSharp誠實層_沒檢查要講_計劃]];[[Projects/改動選擇點都要有需求守住_計劃]];照 Google 論文〈Practical Mutation Testing at Scale〉https://arxiv.org/pdf/2102.11378 的差異式變異測試):

推送前規格閘(`spec-gate --push-check`)另起一圈,改到的 `.kt`、`.cs`、`.swift` 正式碼每行用 ast-grep 語法樹挑一個壞法(論文 4.1),**沒有有效處置的行會擋**——缺紀錄、過期、不唯一、跑不出結果、回報上限抽中的存活(上限是有增行的檔數 × 7,論文 2.3)。

所以**在 `code-loop pass` 之前**做:①`lumos choice-points` 看哪些行有壞法 

②`lumos choice-kill` 批次跑碰到的進行中計劃綁的測試、逐筆記治理帳(放背景跑;Gradle 單元測試任務預設先用一次合併呼叫確認「全部存活」,有失敗或不乾淨照逐支跑,`--no-merge` 或 `LUMOS_SKIP_CHOICE_MERGE=1` 關掉;合併判的存活在 choice-points 印「存活(合併快篩判)」,懷疑時逐行 `lumos choice-kill --no-merge --only <檔>:<行>` 重判,已放行的行要先撤放行,[[Projects/選擇點變異加速_計劃]])

③存活先判讀分層(四步,[[Projects/選擇點存活回指條款_計劃]]):`lumos choice-layer --template` 出材料 → 派**全新代理**只看材料判(派工詞只放材料與作答格式,不放結論;拿不準歸第 1 層)→ `lumos choice-layer <結果.json> --list <編號>` 記下(逐筆收,只退不合的那幾筆)→ 看 `lumos choice-points` 的〈要人處理的〉照層處置([[Projects/選擇點減輕人工負擔_計劃]]):第 1 層規格沒寫、是 AI 自己選的,要問人(一次先問前 5 題,其餘標「還沒有人確認」,不是已處理,答完再問下一批;問了沒人回答,一般專案受影響的部分就停下來等,無人值守也一樣,改 Lumos 本身除外,規則在 `lumos-project-notes` 的 `SKILL.md`〈2. 動手前〉新需求第 5 點)、

第 2 層照判讀引的那一句(計劃正文或旁證)補條款與邊界測試(依據裡有提交說明的可信度低,先問人)、

第 3 層在那條條款補測試(一條條款處置一次;條款標了既有行為([keeps])的,新測試不能綁上去、另開一條不標的條款綁;條款只標人工驗的:補自動測試,寫不出來人確認後整條放行 `lumos lint-waive choice-clause:Projects/<計劃名>#S<n> --note "不適用:<理由>"`,底下每個存活各記一筆)、

第 4 層建議等價要人確認後放行([[Projects/選擇點判讀誤報修補_計劃]]);

判錯 `--withdraw` 撤回、`--redo` 重判;處置完一批後重跑 --template 複核待複核的。

④之後存活要人處置:需求缺口(判讀第 1 層規格沒寫、第 2 層正文寫了條款沒收)→ 在對話裡講給使用者、同意後 `lumos situation-rule --point <檔>:<行> --plan … --clause … --test … [--parent S<n>|none] --consent "<原話>"`(**會改計劃**,所以排在代碼審通過之前;新條款寫成經過那一行的條款底下的子條款,父條款唯一時由工具自動帶——Kotlin 照覆蓋回指、C# 與 Swift 照計劃範圍——多條、沒有候選來源、或覆蓋回指是補測試之前量的都會擋下並列出候選(照跟條款文字的相似度排),請人帶 `--parent S<n>`,要寫成頂層條款明講 `--parent none`;判讀是第 3、4 層或還沒判讀時不寫條款,人另外裁定是需求缺口才帶 `--gap`,細節見 `lumos situation-rule --help` 的〈需求缺口〉);

測試太弱 → 補測試後重跑 choice-kill;

換了一樣、不是需求、壞法不適用 → `lumos lint-waive choice:<檔>:<行> --note "<等價|不是需求|不適用>:<理由>"`。

⑤**lint-waive 與 choice-kill 都在 `code-loop pass` 之前做,治理帳與放行檔也在通過之前提交**(推送閘只讀被推送版本的帳);通過後只提交治理帳(放行檔不在帳本檔清單,通過後提交它會讓留痕失效)。

**另外一份:AI 想的換法**([[Projects/選擇點加AI想的換法_計劃]];Kotlin 與 C#,只提示、不擋推送,上面那份照跑照擋)。機械表想不到的換法(例:小於藏在一長串條件裡、`flatMapLatest` 對 `flatMapConcat`)由沒參與的 AI 想:

- `lumos choice-ai <計劃> --template` 出材料 → 派**全新代理**只看材料答 → `lumos choice-ai <計劃> <答案.json> --list <編號> --part <n>` 收;它點名沒答到的地方,照它印的補問,最多兩次;還沒有就一直列著「沒查到」。
- `lumos choice-ai <計劃> --run`(放背景):換上去跑綁的測試,列出沒被發現的:Kotlin 影響大的先,C# 照檔案與行(前面的不代表比較重要)。每條處置完用 `--done` 記一筆;`--stats` 看提示幾條、處置幾條、真漏洞幾條。跑完印的狀態檔(`governance/choice-ai/` 底下)跟功能一起提交,沒提交的話換一份工作樹就等於沒查過。
- C# 也預設就跑,一樣放背景;不想跑 C# 就在 `.lumos/config.json` 的 `choice_ai` 底下寫 `"csharp": "off"`(照樣收換法)。關掉時回報講「C# 沒跑」,不要說成查過。
- 沒查到的地方不是沒事,回報時照念。不想用就把 `.lumos/config.json` 的 `choice_ai.gate` 設成 `off`。

要裝 ast-grep(`brew install ast-grep`)。★推送那一道查不成就擋★([[Projects/選擇點沒查成就不放行_計劃]]):沒裝工具、型錄缺檔、範圍算不出、平台宣告被拿掉、綁的測試找不到,都不算通過,照訊息修好。只有工具自己判定「這支檔查不了」的才能逐檔放行:`lumos lint-waive choice-file:<檔> --note "<為什麼查不了、怎麼確認過>"`(綁這一版內容,查得了的檔不收)。真的要先推:`LUMOS_SKIP_CHOICE=1` 只略過這一次,會留帳、不算查過;本機推送前可能讀到較舊的專案設定,要接雲端才擋得完整([[Issues/本機推送前可能讀到較舊的專案設定]])。雲端流程接了 `lumos choice-ci` 的話,推分支時略過的行在雲端照樣紅,補好處置才會綠;直接推主線只會紅那一次,下次推送就不再看([[Projects/選擇點雲端補查_計劃]]);AI 不自己決定用它,先問人。`code-loop pass` 記通過前的預判是同一支判定,一樣會擋。

範圍沒碰到任何進行中計劃會擋「無規格」(補 lands_in 或連結);碰到的全是來源欄生效日之後新建、一條驗收條款都沒有的計劃也擋(照訊息貼那一行補條款;撤除的、照抄範本沒改的不算條款;調研與總路線本來就不寫程式,不用補,把真的在做這段的計劃連到被改檔的家);碰到的計劃沒有可守的測試(條款全是人工驗)只提醒,`choice-kill` 照樣逐行列出那些選擇點、離開碼 1。

沒被測試驗到的行(不唯一、沒有可用壞法、條款全是人工驗、壞法編不過)在 `choice-points`、`choice-kill` 與推送閘都列成〈待看〉,要人看過,不是已處理。

生效日前(`_CHOICE_SINCE`)整圈不跑。

**C# 的差異**([[Projects/CSharp選擇點回指_計劃]]):不做合批編譯(壞法編不過時,整批跑完再自動改試同一行下一種,補跑最多用總時限的四分之一;沒有下一種或時間用完,才記跑不出結果、要人處置)、不做合併快篩與逐測試覆蓋;同一處壞法第一支測試建置過之後,後面幾支由工具加 `--no-build` 沿用那次建置,懷疑時設 `LUMOS_SKIP_CHOICE_CS_REUSE=1` 關掉重跑([[Projects/CSharp改壞檢查同一壞法只建置一次_計劃]]);

同樣要裝 ast-grep;生效日是自己的一天;`run_cmd` 有開跑前檢查、綁定的測試名建議寫 `類別.方法`。寫法與出口見 `../csharp-idioms/choice-points.md`。

**Swift 的差異**([[Projects/iOS改動選擇點_計劃]]):一次只跑一份(同一台模擬器裝不下兩份同名 App);不做合批編譯、合併快篩與逐測試覆蓋,壞法編不過要人處置;生效日是自己的一天;測試指令用 `xcodebuild-test`。寫法與出口見 `../swift-idioms/choice-points.md`。
