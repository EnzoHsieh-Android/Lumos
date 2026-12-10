---
type: system
status: doing
created: 2026-08-22
updated: 2026-12-10
self_audit: sonnet/2026-08-30
aliases:
  - 架構對齊席
  - 架構鏡頭
  - 寫法一致性審查
tags:
  - type/system
  - status/doing
  - scope/agent-dag
summary: |-
  FLOW:pitfalls --diff 列對照檔→loop next 吐「架構對齊」席→派工用 templates §7.6 三問→finding 進處置閘
  KEY:只判「跟專案既有的一不一樣」,不評風格好壞;major 只給「引入第二種做法」或「跨層直呼」
  KEY:對照組=同資料夾同副檔名、檔名最相似的 3 個既有檔(排除測試檔);慣例 skill 依副檔名或棧鍵(kotlin/csharp/vue/react/node-idioms 等;.ts/.js 看 package.json)
  DEP:[[Systems/pitfalls-code-loop]]
  DEP:[[Systems/design-loop]]
  TEST:t_pitfalls_diff_arch_alignment_hints(對照組選法/排除測試檔/慣例 skill/人讀三問);roster 測試含此席
  PITFALL:改 FrameworkNamespaces 前綴清單後 PR CI 紅在 S36 對照組 [出處:2026-12-10 PR #295 CI 第 3–4 片] [根因:t_arch_template_csharp_rule_shapes 的 S36 有一份「不該中」清單,原本放了 MongoDB.Bson,改清單時只跑了新測試沒搜既有測試] [修法:改前綴清單時先搜測試總檔裡同名命名空間的所有斷言一起改] [test:t_arch_template_csharp_rule_shapes]
related:
  - "[[Issues/架構對齊席與棧別檢核題可能相反]]"
  - "[[Projects/兩席相反時端出張力_計劃]]"
  - "[[Systems/棧別提問表態閘]]"
verified_by:
  - "[[Verification/2026-09-09_兩席相反時端出張力實作測試]]"
  - "[[Verification/2026-10-09_目標架構分支夾具派席驗收]]"
about_code:
  - scripts/lumos
  - scripts/test_lumos.py
---
# arch-alignment-lens

# arch-alignment-lens

> 白話:Enzo 2026-08-22 提的需求——自動開發的流程不能產出「跟原本不一樣」或「不入流」的寫法,破壞共同開發的體驗。以前審查席看的是正確性、併發、邊界、合約,沒有一席管「這樣寫跟專案既有的一不一樣」。

## 三個零件
1. **席位**:四個席位表各加一席「架構對齊」(required,不佔人數)。`lumos loop next` 會吐它。
2. **派工**:`skills/lumos-design-loop/templates.md` §7.6——三問(分層與依賴方向 / 命名與錯誤處理 / 有沒有引入第二種做法),每問附對照 file:line;嚴重度錨只給兩種情況 major。判不準(鄰居本身就不一致)標 ⚠ 交編排者,不硬判。
3. **對照組自動化**:`lumos pitfalls --diff` 對每支改動 code 檔列同層最像的 3 個既有檔 + 慣例 skill,人讀與 --json 都有(`arch_alignment`)。審查員拿這三個檔當「專案現在的寫法」。

## 跟棧別檢核題撞到時(2026-09-09 起)

這一席要「跟既有一樣」,棧別檢核題要「用比較好的做法」,兩者可能對同一段程式給相反意見([[Issues/架構對齊席與棧別檢核題可能相反]])。
Enzo 裁:不挑邊、把兩邊端上來。落成三塊(設計與審查在 [[Projects/兩席相反時端出張力_計劃]]):

1. **表態多一種值 `tension`**:作者答檢核題時可以說「我看見兩邊了,這次選沿用既有/改用建議」,附既有寫法在哪(path:line)、隱患、建議。合法的不擋,`code-loop check` 印成 ⚠ 交人裁。
2. **`pitfalls --diff` 端出「可能撞」候選**:改動檔的增行命中某題觸發字、對照的三個既有檔一個都沒有 → 印一行、表態樣板那題帶 `hint`。只端候選、不判——跟上面「不做機械判像不像」一致,看的是觸發字有沒有出現。
3. **派工詞口徑**(templates.md §7.6):遇到 tension 的題,本席查四欄真假(既有真的那樣寫嗎、隱患真的成立嗎、建議可行嗎、chosen 跟 diff 一致嗎),不重裁誰贏;自己發現「跟既有不一樣」而該題答了 satisfied,就把發現寫成張力形狀。

天花板:tension 跟 na 一樣可以敷衍(工具只驗存在與長度);候選只抓「新檔引入鄰居沒有的做法」,反方向「照舊寫法沒採建議」抓不到。

## 刻意不做的
- 不做機械判「像不像」(AST 相似度之類)——「不入流」是語意判斷,交給席位;機械層只負責把對照組端到審查員面前。
- 不把風格偏好算 finding。

## 目標架構基準(2026-10-09 起,[[Projects/架構對齊可宣告目標架構_計劃]])

白話:專案可以宣告「這些目錄照某篇目標架構審」,範圍內的改動檔不再拿同層舊鄰居當標準,改拿那篇筆記的 RULE 行;範圍外照舊比鄰居。為的是在舊系統裡長新模組(例:照 DDD 寫)時,不被判成「跟舊鄰居不一樣」。

為什麼這樣定(程式看不出來的部分):
- 宣告只讀改動起點那一版。被審的分支不能在同一次推送裡加宣告、放寬規則、再寫新寫法來決定自己怎麼被審;分支改的宣告下一次推送才生效。設計審沒有改動範圍,讀 HEAD,因為設計審不放行程式。
- 舊檔清單 `.lumos/arch-legacy.json`(`{"files": [路徑…]}`):列在上面、又被宣告判給目標節點的檔照鄰居審,跟宣告讀同一版。它跟 none 分工:none 是目錄級的長期排除(樣式,第一條命中算數),舊檔清單是採用當下凍結的逐檔名單(整條路徑比對、兩邊先轉 NFC,不當萬用字元,沒有條數上限);被 none 命中的檔不看清單。不擴充 arch_targets 加欄位的理由:宣告形狀只收兩欄,舊版 lumos 讀到多一欄的宣告會整份不用,獨立檔被舊版忽略就好。
- 畢業是「下一次推送才生效」唯一的例外(Enzo 2026-10-30 裁,[[Projects/Android目標架構開關與舊檔畢業_計劃]]):宣告一字不改時,起點版清單有、這次頂端版沒有的改動檔,當場照目標審;規則原文照讀起點版。宣告有任何不同、頂端清單讀不懂、沒有可信起點版都不畢業。頂端多出的行不影響審查(照讀起點版清單),但工作目錄裡的架構測試會跳過它們,所以 code-loop check 會印「舊檔清單比起點多了 N 行」讓人看得到。起點版清單不存在或讀不懂時清單不起作用,一律照目標審:失敗方向是多審,不是漏審。改名不特別處理,新路徑不在清單上就照目標審。
- Android 專案的目標節點、宣告、舊檔清單與 Konsist 架構測試由產生器 `lumos arch-template android` 照六個開關組出(只讀,印到終端);開關資料檔與產生器的設計脈絡在 [[Systems/android-arch-template]]。C# 後端專案是同一支產生器的另一個棧:`lumos arch-template csharp` 照四個開關組出節點、宣告、舊檔清單與 ArchUnitNET 架構測試專案,資料檔的脈絡在 [[Systems/csharp-arch-template]]。兩個棧的舊檔清單記在同一個檔,第二個棧採用時要併進去、不要整份覆蓋。產生器產出的宣告會先交給本篇讀宣告的同一支函式讀一次,讀不進去就拒絕。
- 形狀照抄角色鏡頭的 review_roles:有序清單、第一條命中算數(所以沒有「範圍重疊」這種錯誤,要排除舊碼就在前面放一條 node 為 none)、壞宣告整份不用、警告不回填專案原值。
- 第一段是萬用字元的樣式(**、**/*.php、*.cs)整份不用:比對時開頭的 **/ 會被去掉再試,這些樣式等於整個 repo 或整個語言,是變相的全域開關。
- 規則不另立語法,用既有 RULE 摘要行:那種寫法已經有生命週期欄位與測試綁定檢查;另立一種會繞過這些把關。審查席引規則用原文,不用編號,規則改寫時舊引用不會錯位。
- 推送前風險分級只標「哪些檔用目標基準」、不讀節點:它刻意不載圖譜(載圖譜要好幾秒,它在推送前逐 ref 跑)。規則原文由本來就載圖譜的派工鏡頭附,做法同角色鏡頭的標記行。
- doctor 對壞宣告、節點不存在、沒有有效 RULE 行、命中 0 支檔只提醒不擋:節點改名或刪掉不該擋住整個 repo 的推送。
- 回退後範圍內的新寫法會重新被判「跟鄰居不同」,回退前要先告知有宣告的專案。

派工範本 §7.6 多一行 LUMOS-ARCH-TARGET: on 與一段「有[目標架構]段時」:段裡的檔照規則與範圍內其他新寫法判,段外照鄰居,兩組分開答;依賴方向兩頭都問;範圍內舊檔只判新增或改到的行;違反規則=major 並附「目標規則:」引句。三問本身沒換,沒有目標段時行為跟以前一樣。代碼審手冊([[Systems/每輪修補差異派工]] 管的那幾份)與推送說明表各補一句指路。

代碼審 r1 補上的三條(設計審沒看出來,記成逃逸):
- 宣告與規則一律讀「起點與主線的分叉點」那一版(代碼審 r2 改成這條統一規則):修補輪常用「上一輪終點..這一輪終點」當範圍、推分支時起點是遠端分支頂端,這些起點都是被審分支自己的提交,照讀就吃分支寫的宣告與規則。起點在主線上時分叉點就是起點本身。推送前分級、派工鏡頭、code-loop check、角色鏡頭的 review_roles 共用同一支(r1 第一版只在派工鏡頭擋、而且是「不附」,r2 兩席抓到分級那邊沒擋、角色鏡頭同形狀,改成這條)。例外與失敗(r3 補):本機找不到 main/master 時,派工鏡頭不附任何規則(照讀起點就會附上分支寫的規則),分級與角色鏡頭照舊讀起點(分級只標檔、不貼規則);跟主線沒有共同祖先、或 git 算不出分叉點時,分級、派工鏡頭、推送檢查、角色鏡頭都附一句固定說明,不靜默當成沒宣告。起點是空樹(新分支首推)時那一版本來就沒有宣告,當成沒宣告、不出聲(r4)。
- 特殊字元走派工鏡頭輸出跳脫用的那一份判定(C0/C1、雙向覆寫與零寬、行與段分隔;r7 起再加私用字、未指派字、官方 Default_Ignorable 全表與像空白的字,以程式碼為準):檔名是分支可控的,換行能在派工詞參考資料框外另起一行假指令,U+2028 會讓掛鉤逐行解析切壞 JSON、整段鏡頭附不上(r1 第一版只擋 C0,r2 兩席抓到)。宣告的 path/node 帶這種字元算壞宣告;命中檔照樣算進目標組、不偷偷踢出去,輸出一律跳脫成看得見的 \uXXXX(超出基本平面用 8 碼 \UXXXXXXXX;代碼審 code-派工鏡頭可指定目標repo r6 起:派工鏡頭的目標段兩條路都經名字出口、帶值的內容加框(寫死的段首與尾句在框外,r7)、有總量上限且分配含標題行,見 [[Systems/派工鏡頭]] 的目標架構段)。派工範本 §7.6 引「目標規則」時引 ‹ › 之間的字、不含 ‹ ›,跳脫序列照印出來的字抄(r7 通才席:規則原文的反引號與反斜線改成照原字,抄得回原文;r8 資安席:規則原文裡本來就寫著的 `\uXXXX` 字樣跟工具跳脫的長得一樣,範本講明判讀以節點原文為準)。推送前分級的 JSON 輸出也改成無損跳脫(推送檢查用逐行方式找 JSON,原樣輸出會被切壞而放行)。
- 設定讀不懂時,只有原文提到 arch_targets 才警告:沒宣告的專案設定壞掉,架構對齊段不該多東西;git 本身失敗則一定附說明,不當成沒宣告。推送前分級與派工鏡頭的命中檔都走角色鏡頭那支改動檔清單(改名算新路徑、刪除不算);範圍終點是工作目錄時不分目標基準、明講要提交後再跑。推送前分級解析 diff 檔名時順手去掉 git 在含空白檔名尾端補的 tab。

DDD 範本(2026-10-10,[[Projects/DDD目標架構範本_計劃]]):使用說明附一份可以直接抄的 DDD 目標架構節點(九條 RULE:七條 DDD 骨架、一條深模組、一條測試只經公開方法驗),日期欄位用佔位字,照抄沒換時 lint 會逐條警告。為什麼放範本而不是把深模組寫成全域規則:lumos 刻意不替專案決定架構,測試規範也只要求斷言實際行為、不規定架構;「從哪個邊界測」只對選了 DDD 的專案成立,所以放進它們自己宣告的目標架構裡。範本有三支測試守著:照抄換日期後讀得出九條規則且格式合規、佔位會被警告、使用說明找得到它——規則讀法或摘要格式改了而範本沒跟上,這幾支會紅。目標架構的測試(t_arch_target_* 一族)都寫在 `scripts/test_lumos.py`,所以這篇也管那支檔。

REVISIT:2027-04-09 人裁目標架構宣告要不要撤:看各專案 lumos doctor 有沒有列出宣告,以及卷證裡帶「目標規則:」引句的架構對齊發現有沒有被折入

## 對照檔不拿工具自帶檔(2026-10-15,[[Projects/前端知識與風險詞_計劃]] 做法 7)

- `_arch_alignment_hints` 挑同資料夾鄰居時排除 `skip` 集合(`_vendored_skip` 算的原封不動工具自帶檔,參數名與意思跟 `_stack_changed_ok` 的 skip 相同):消費專案的 `scripts/e2e.sh` 不再拿 init 裝進來的工具腳本(例如改名用的那支)當對照。被專案改過的自帶檔照列;工具鏈本 repo 這個集合是空的。綁的測試 `t_arch_alignment_skips_vendored_siblings`。
- 角色鏡頭:`infra` 鍵(`.sh`,與 `e2e/` 資料夾裡、或檔名帶 `.e2e.` 的 `.py` `.ts` `.js` 這類程式檔)不對應角色,算「判不出」,原本走 py 判後端、走 vue 判前端、走 node 判後端(例:後端 package 底下的 `server/order.e2e.ts`)的這些檔不再附卡;`_review_role_for` 先判副檔名,所以 e2e 路徑底下的 `.tsx` 照舊是前端、附前端卡。

## 慣例 skill 對映認得 React(2026-10-15,[[Projects/前端框架從vue分出_計劃]])

`.ts/.js` 家族改成拿 `_stack_key_for_file` 的棧鍵查 `_ARCH_IDIOM_SKILL`(表裡多 `node`、`react` 兩列),所以 React 專案的檔派 react-idioms、Node 後端派 node-idioms、判不出照舊 vue-idioms;不另立第二張對映表,`t_python_stack_wiring` 裡「表裡每個 skill 都真的存在」那段自動涵蓋 react-idioms。測試 t_react_idiom_skill_mapping。

## 前端分層目標架構範本(2026-10-15,[[Projects/前端框架從vue分出_計劃]] F7)

使用說明多一份 `target-arch-frontend-template.md`(放在 lumos-project-notes 的 commands/ 底下,形狀照 DDD 那份):五條 RULE 行——只有 API 層碰網路、API 層回型別化結果、domain 只放純函式且時間亂數從參數進來、狀態放最近共同父元件、測試照使用者看得到的行為驗;從 order-web 的目標架構一般化,不綁 React。06 的 arch_targets 那一列與技能首頁都指到它。測試 t_arch_target_frontend_template_valid、t_arch_target_frontend_template_linked_from_usage。

## Android 的 MVVM 加 DDD 目標架構範本(2026-10-29,[[Projects/Android的MVVM與DDD目標架構範本_計劃]])

2026-10-29 初版是使用說明裡一份照抄的範本(十二條 RULE 行加一份 Konsist 架構測試骨架);2026-10-30 起內容改由產生器 `lumos arch-template android` 照六個開關組出([[Projects/Android目標架構開關與舊檔畢業_計劃]]),使用說明 `target-arch-android-template.md` 改成訪談題目、開關表與採用步驟,規則與測試的原文在開關資料檔,設計脈絡見 [[Systems/android-arch-template]]。2026-12-08 起產生器按棧別查表、多收 `csharp`([[Projects/CSharp架構守衛_計劃]];C# 的資料檔見 [[Systems/csharp-arch-template]])。預設那組開關(single、all、required、full、deep、any)產出的還是原本那十二條。06 的 arch_targets 那一列與技能首頁都指到使用說明。測試 t_arch_target_android_template_valid、t_arch_target_android_template_konsist_names_match 守預設那組的產出,t_arch_target_android_template_linked_from_usage 守指路;64 種組合另由 t_arch_template_android_all_combos 守。
