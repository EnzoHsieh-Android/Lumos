---
type: project
status: doing
created: 2026-12-17
updated: 2026-12-17
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/派工鏡頭
  - Systems/lumos-cli-read
  - Systems/筆記內容審
  - Systems/test-profile-multiplatform
  - Systems/gradle模組認法
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Issues/設計審鏡頭與接手視圖只認固定開頭的路徑]]"
  - "[[Projects/原始碼集專案宣告_計劃]]"
---
# 路徑開頭與測試對應跟著模組走_計劃

白話:工具裡有三處把「路徑長什麼樣」寫死了,單模組專案剛好對得上,多模組專案就漏。第一處:設計審派工時附的「計劃提到的程式檔」與接手視圖,只認六種開頭的路徑,其他模組底下的檔整支被丟掉、不出聲。第二處:回頭重讀筆記時替判定者補測試檔,要求測試檔跟被改的檔在同一個資料夾,Gradle 專案的測試與正式碼一定在不同資料夾,所以永遠補不到。第三處:產生測試骨架時,專案裡有好幾個測試資料夾就照字母序拿第一個,常常寫進別的模組。這份計劃把三處改成跟著專案實際的資料夾與模組走。這是 [[Projects/Android多模組支援總路線_計劃]] 的第三批。

## 名詞

- **設計審派工鏡頭**:派設計審查員時,工具自動在派工詞後面附上「計劃提到的程式檔牽連到哪些筆記」(指令 `lumos dispatch-lens --spec`)。抽路徑的是 `_lens_spec_code_cands`、確認檔存在的是 `_lens_spec_code_files`。
- **接手視圖**:`lumos handoff <計劃>`,列出計劃點名的檔現在的 git 狀態。抽路徑的是 `_handoff_files`。
- **固定六種開頭**:`scripts`、`governance`、`skills`、`src`、`app`、`lib`(常數 `_LENS_SPEC_CODE_DIRS` 與 `_HANDOFF_TICK_PREFIXES`)。
- **頂層資料夾**:專案根目錄底下第一層的資料夾。
- **回頭重讀**:改了程式之後,把管那支檔的守檔筆記拿給另一個代理對照改動重讀一次(`lumos note-audit reread-prepare` 產材料)。材料裡的改動只含那篇筆記列管的檔;`_note_reread_given` 另外把「沒有任何筆記列管的測試檔」補進去,叫補測試檔。
- **守檔筆記、列管、家**:每支程式檔要有一篇管它的筆記(守檔筆記,也叫那支檔的家);筆記開頭的 `about_code` 欄位列出它管哪些檔,這份計劃說某支檔被「列管」就是指它在某篇筆記的 `about_code` 裡。
- **合約**:筆記裡標成「改了就壞」的一行規則(★INVARIANT★ 行),可以綁一支測試守它。
- **對照指紋新舊版**:回頭重讀記「這篇對照過了沒」用的指紋(對照指紋)有新舊兩版;算得出新版時給判定者的改動只含筆記列管的檔、不補測試檔,算不出才退回舊版、走 `_note_reread_given`。另有一個材料指紋,內含給判定者的改動全文。
- **原始碼集**:Gradle 模組裡 `src/` 底下的一層資料夾(`main`、`test`、`debug`…)。認名字的共用函式是 `_srcset_hit`,主說明在 [[Systems/gradle模組認法]]。
- **測試骨架**:`lumos guard scaffold` 替一條合約產生一支空的測試檔。沒給 `--out` 時由 `_detect_test_dir` 猜要放哪個資料夾。
- **遞迴找模式**:測試平台設定的一種找法(`dir_mode` 是 `rglob`),在整個專案裡找指定名字的資料夾;設定裡的名字依序試,第一個找得到東西的名字就用、不再往下試。Kotlin 與 Java 找 `test`(行為類先找 `androidTest`),另外要求路徑有一段叫 `src`(設定鍵 `rglob_under`);Python、Node、Maestro、Playwright 也用這個模式,但沒有 `src` 這個要求。
- **會談目錄**:執行指令時所在的那個工作目錄(工作樹)。
- **提交寫法**:鏡頭收計劃的兩種寫法之一,`<完整提交編號>:<計劃路徑>`,計劃內容從那個提交讀;另一種是直接給工作目錄裡的路徑。`_lens_spec_commit_cands` 是提交寫法下列出「要問那個提交裡有沒有」的候選清單的函式。
- **名字出口**:鏡頭把計劃作者寫得到的名字印出來之前一律經過的消毒函式(`_lens_spec_names_line`)。
- **算到一半**:鏡頭有時間預算,用完時輸出會講明沒算完(程式裡的 `scan_truncated`)。
- **專案宣告**:上一批做的 `source_sets` 設定,專案明寫某個資料夾是測試或正式碼([[Projects/原始碼集專案宣告_計劃]]);`_nodehome_mark_note_content` 是每支檔有家那條呼叫鏈上會收這份宣告的函式之一。
- **多模組實驗專案**:第零批建的、真的編得過的多模組 Android 專案,實跑用它的副本([[Projects/Android多模組版型語料與基線_計劃]])。

## 為什麼

- 三模組實驗專案 2026-12-11 實測:計劃提到 5 支檔,鏡頭與接手視圖都只認得 app 底下 2 支,另外 3 支沒有任何訊息([[Issues/設計審鏡頭與接手視圖只認固定開頭的路徑]])。審查員與接手的人會以為範圍只有 app。
- 補測試檔那條規則的函式說明自己寫了「其他佈局補不到」;Gradle 版型(含單模組)全部落在「其他」。
- 測試骨架在多模組專案固定寫進字母序第一個模組的測試資料夾,只印一行警告就寫了。
- 誰會用到:多模組的 Android、Kotlin、Java 專案。單模組專案與非 Gradle 專案的行為見〈不變的幾處〉。

PRIOR-ART: 最小解在工具裡既有的兩支判斷。①抽路徑:改檔前推筆記認家用的 `_node_code_ref_tokens_all` 已經拿「專案根目錄實際有的資料夾」當開頭,這份照同一個形狀。②模組與原始碼集:`_srcset_hit`(前兩批做的)已經能把路徑切成「模組、原始碼集、後面的路徑」。業界(2026-12-17 查):Nx 判一支檔屬於哪個專案是看檔路徑落在哪個專案根底下,不靠固定資料夾名(https://nx.dev/concepts/affected );IntelliJ 產生測試類別時放進被測類別所在模組的測試原始碼根、套件照被測類別(https://www.jetbrains.com/help/idea/create-tests.html );測試類別放在跟被測類別相同的套件、不同的原始碼集是 Gradle 與 Android 的慣例(https://developer.android.com/studio/test/advanced-test-setup ;https://commonsware.com/Jetpack/pages/chap-testing-003 )。沒查到官方文件明文規定「測試一定同套件」,所以補測試檔只當補充材料、對不上就不補。

RETIRE-IF: 連續六個月沒有任何消費專案的計劃提到固定六種開頭以外的程式路徑(看 `dispatch-lens --spec` 輸出的 JSON 裡 `code_files` 有沒有六種以外的開頭),就把頂層資料夾那一半撤回固定清單;補測試檔的新規則在回頭重讀全面只用新版指紋(`_note_reread_given` 沒有呼叫端)時一起刪。

## 需求原話

- [Q1] 使用者 2026-12-11
  > 多模組這件事排進項目裡，大型專案應該都是多模組的架構
- [Q2] 使用者 2026-12-15
  > 無人值守，我授權你全權決定，直到這個議題搞定為止

這兩句只定了方向與授權。三處各自怎麼改、哪些不做,是 AI 照總路線第三批那一段、對應 Issue 的〈什麼條件算修好〉與上面查到的做法定的,沒有一項是使用者逐字說的,所以不寫〈出處舉證〉表。

## 現況

- 鏡頭:兩條模組層的正規式(`_LENS_SPEC_CODE_RE` 抓正文裡的裸路徑、`_LENS_SPEC_CODE_BT_RE` 抓反引號裡的),開頭都只有固定六種。`_lens_spec_code_files` 收滿 5 支(`_LENS_SPEC_MAX_FILES`)就停,第 6 支以後不出聲。目標架構段(`_dispatch_lens_spec_arch_text`)的裸路徑也用同一條正規式;它的反引號路徑另走 `_arch_target_spec_bt_paths`,不限開頭。
- 接手視圖:裸路徑重用鏡頭那條正規式,反引號另有一條 `_HANDOFF_TICK_RE`(反引號裡可以有空白與中文),開頭是另一份內容相同的常數;測試 `t_handoff_view` 有一條單向的守衛:接手視圖每個開頭,鏡頭的正規式都要認得。沒有 5 支上限。
- 補測試檔:`_note_reread_given` 只有兩條路補得到——測試檔跟某支列管的檔在同一個資料夾;或測試檔在專案根的 `tests/<X>/…` 而列管的檔在 `src/<專案>/<X>/…`。只在退回舊版指紋時才走到。
- 測試骨架:`_detect_test_dir` 在遞迴找模式下把找到的資料夾排序,多於一個時印一行警告、取第一個;它不知道合約所在筆記列管哪些檔。後綴模式(C#、Swift:看頂層資料夾名字的結尾)是另一個分支。

## 範圍

1. 抽路徑的開頭改成「固定六種加上專案根實際有的頂層資料夾」,鏡頭(含目標架構段的裸路徑)與接手視圖共用同一支產生開頭與正規式的函式。[[Systems/派工鏡頭]]、[[Systems/lumos-cli-read]]
2. 略過的要講:鏡頭對「存在但超過 5 支上限」的檔列出名字;鏡頭與接手視圖對「反引號裡寫法像程式路徑、但開頭不是專案頂層資料夾」的路徑列出名字。
3. 回頭重讀補測試檔多一條對應:同一個模組、同一個套件路徑、不同原始碼集。[[Systems/筆記內容審]]
4. 測試骨架找目錄:遞迴找模式下找到不只一個時,用合約所在筆記列管的檔所在的模組挑;挑不出唯一一個就擋下、要求 `--out`。[[Systems/test-profile-multiplatform]]
5. 上一批代碼審放行時留下的兩件:宣告沿呼叫鏈傳遞的守衛名單補上 `_nodehome_mark_note_content`;守那條鏈的測試 `t_srcset_decl_wiring` 綁進條款。[[Systems/gradle模組認法]]
6. 筆記與說明文件同步:見〈同步清單〉。
7. 實跑:在多模組實驗專案的副本上,新舊兩版工具各跑鏡頭、接手視圖與測試骨架,結果寫成驗證紀錄。

## 做法

### 共用的開頭與正規式(範圍 1)

- 新增 `_spec_path_dirs(root)`:回一個排序過、去重的開頭清單。內容是固定六種,加上 `root` 底下第一層的資料夾裡符合下面條件的:名字不以 `.` 開頭、不在工具既有的略過資料夾名單(`CODE_SKIP_DIRS`:`build`、`node_modules` 這類)、名字不含空白字元、反引號與 NUL。列資料夾失敗(權限、不是資料夾)時只回固定六種。實際資料夾超過 200 個時照名字排序取前 200 個(固定六種一定在)。
- 新增 `_spec_path_res(dirs)`:吃上面的清單,回三條正規式——正文裸路徑、反引號裡不含空白的路徑(鏡頭用)、反引號裡可含空白的路徑(接手視圖用)。每個開頭先過 `re.escape`;三條的形狀跟現在三條一字不差,只換開頭那一段。同一份清單的結果記起來不重編。
- 現有的三個模組層正規式常數改成由這一支對固定六種算出來(名字照舊,不帶專案根的呼叫點與既有測試照舊能用);`_HANDOFF_TICK_PREFIXES` 整個刪掉(接手視圖改用 `_LENS_SPEC_CODE_DIRS`),它上面那段講漂移守衛的註解改寫成「兩處共用 `_spec_path_res`」;`t_handoff_view` 裡那條單向守衛改成比「兩處用的是同一支函式的結果」。
- 新認的開頭只收程式檔:候選的開頭在固定六種裡的照舊什麼副檔名都收;開頭是新認的頂層資料夾時,副檔名要在每支檔有家用的程式副檔名清單裡(`_nodehome_code_kind` 回 `ext`)才收。理由:這個 repo 的 `docs` 底下有帳本與說明檔,計劃常提到;全收的話它們會占掉鏡頭 5 支的名額。
- `_lens_spec_code_cands`、`_lens_spec_commit_cands`、`_handoff_files`、`_dispatch_lens_spec_arch_text` 各加一個選填參數收開頭清單,預設是固定六種;`cmd_dispatch_lens_spec`、接手視圖的指令入口各算一次 `_spec_path_dirs(root)` 往下傳。目標架構段不是 `cmd_dispatch_lens_spec` 呼叫的,是外層的 `_dispatch_lens_spec_with_arch` 另外呼叫 `_dispatch_lens_spec_arch_text`;外層用同一個專案根自己算一次傳給它。
- 頂層資料夾一律看會談目錄(檔存不存在本來就照會談目錄判)。計劃用提交寫法、而那個提交裡有會談目錄沒有的頂層資料夾時,那些路徑照舊認不得(見〈實務隱患〉)。

### 略過的要講(範圍 2)

- 超過上限:`_lens_spec_code_files` 收滿 5 支之後繼續看後面的候選,把會談目錄裡存在的記進第四個回傳值(清單,最多記 200 個,另回總數不另開:清單長度就是記到的數量,滿 200 時輸出寫「至少 200 支」)。鏡頭輸出多一行「另有 N 支超過 5 支上限、沒算牽連:名字…」,名字過既有的名字出口(`_lens_spec_names_line`)、最多列 20 個(借用 `_LENS_SPEC_MAX_NAMED` 這個常數;它原本管「只在提交裡的節點與落點每類最多列幾篇」,這裡拿來管檔名,常數的註解補一句),超過時那一行寫明總數;JSON 多一欄 `over_cap_files`。時間預算用完就停,照既有的「算到一半」旗標講。
- 開頭認不得:新增 `_spec_path_unknown(text, dirs)`。來源是既有的 `_arch_target_spec_bt_paths`(反引號裡、形狀是「有斜線、結尾是點加英數字」的路徑);留下副檔名在程式副檔名清單裡、第一段不在 `dirs` 裡、不是絕對路徑、不含 `..` 段、不含 `://`、不是 `.md` 的;NFC 去重、照出現順序、最多記 200 個。鏡頭輸出多一行「寫法像程式路徑、但開頭不是專案頂層資料夾,沒算:名字…」(最多列 20 個),JSON 多一欄 `unknown_prefix_files`;接手視圖在檔案清單後面多同一行。正文裡沒包反引號的裸路徑不掃(一般句子裡的斜線太多,會誤報)。
- 兩行都沒有東西時不印。

### 補測試檔(範圍 3)

- `_note_reread_given` 現有兩條路不動,加第三條。對每支列管而且這次改到的檔,用 `_srcset_hit` 切;切得出原始碼集的(任何種類)記下三樣:`src` 之前的路徑(模組)、原始碼集名、語言資料夾之後到檔名之前的路徑(套件路徑)。語言資料夾就是原始碼集名的下一段,不檢查它叫什麼(`java` 與 `kotlin` 互相對得上)。原始碼集名後面不到兩段(沒有語言資料夾)的不記。
- 一支候選測試檔(條件照舊:這次改到、兩邊都沒被任何筆記列管、是程式檔、`_nodehome_is_test` 判是測試)符合下面全部就補:路徑的前面幾段正好是某筆記下的「模組加 `src`」;下一段(它的原始碼集名)跟那一筆的原始碼集名不同;再跳過一段之後到檔名之前的路徑,跟那一筆的套件路徑完全相同。
- 候選測試檔那一邊不要求原始碼集名被名字規則認得:它是不是測試已經由 `_nodehome_is_test` 判過(含專案宣告),這裡只比位置。
- 項目檔裡那句說明「另加同套件目錄裡沒有家的測試檔」不改字。

### 測試骨架找目錄(範圍 4)

- `_detect_test_dir` 加選填參數 `near`(一串絕對路徑)。`cmd_guard_scaffold` 把合約所在筆記的 `about_code` 逐項接在 repo 根(`_vault_repo_root(env)`,`about_code` 的路徑本來就相對它)後面傳進去;`about_code` 裡的萬用樣式與資料夾項照字面接,落不落在某個 `src` 底下只做路徑前綴比對、不看檔存不存在。找到的測試資料夾是平台根底下的絕對路徑(平台根可能是 repo 根的子資料夾),兩邊都先解成實體路徑再比。
- 只在遞迴找模式、測試平台設定要求路徑有一段叫 `src`(`rglob_under` 是 `src`,也就是 Kotlin 與 Java)、而且找到不只一個資料夾時用到 `near`:
  - 從找到的資料夾裡留下「上一層正好叫 `src`」而且 `near` 裡有檔落在那個 `src` 底下的。
  - 留下正好一個 → 回它,印一行「合約筆記列管的檔在這個模組,測試骨架放 <資料夾>」。
  - 留下零個或不只一個 → 印找到的全部資料夾與原因(筆記列管的檔不在任何一個候選的模組裡;或分散在好幾個模組),回 None;`cmd_guard_scaffold` 既有的「猜不到就擋下、要求 `--out`」接手,回 2。
- 找到正好一個、後綴模式、給了 `--out`、沒有 `src` 要求的遞迴找模式(Python、Node、Maestro、Playwright):都跟現在一樣(多候選照舊印警告取第一個)。

### 上一批留下的兩件(範圍 5)

- 測試總檔的 `_SRCD_CARRIERS` 加上 `_nodehome_mark_note_content`;加了之後守衛若點名新的漏傳處,在同一次補上參數。
- 本計劃條款 S6 綁 `t_srcset_decl_wiring`。

### 不變的幾處

- 專案根沒有固定六種以外的頂層資料夾時,鏡頭與接手視圖抽到的候選跟改之前相同。
- 開頭在固定六種裡的候選,收不收跟改之前相同(不加副檔名條件)。
- 鏡頭 5 支上限、接手視圖沒有上限、兩處的去重與穿越檢查都不動。
- 補測試檔的前兩條路不動;算得出新版指紋時照舊不補。
- 測試骨架:只找到一個資料夾、後綴模式、有 `--out`、測試平台設定沒有 `src` 要求(Python、Node、Maestro、Playwright)時不動。

### 效能

- 每次指令多列一次專案根的第一層資料夾。正規式的開頭從 6 個變成最多 206 個選項,形狀不變(沒有新的巢狀量詞)。設計時先量過(2026-12-17,數字在〈依據來源〉最後一列):206 個選項時 12 萬字的一般正文三條合計 12 毫秒,最壞的輸入(12 萬個連續反引號)170 毫秒。實作後用真的函式再量一次,寫進實作紀錄。
- 超過上限之後繼續確認檔存不存在:每個候選一次 `is_file`,受既有時間預算管,最多記 200 個就停。

### 同步清單(範圍 6)

- [[Systems/派工鏡頭]]:開頭怎麼來、新認的開頭只收程式檔、兩行略過訊息、提交寫法的限制。
- [[Systems/lumos-cli-read]]:接手視圖改用共用的開頭、多一行略過訊息。
- [[Systems/筆記內容審]]:新增一段講補測試檔的三條對應與它只在舊版指紋生效(那篇現在沒有講補測試檔的句子;原始說明在 [[Projects/守檔筆記對照改動_計劃]],那份是已完成的計劃、不回頭改)。
- [[Systems/test-profile-multiplatform]]:測試骨架怎麼挑資料夾、挑不出就擋。
- [[Systems/gradle模組認法]]:`_srcset_hit` 多了一個呼叫端(`_note_reread_given`);那篇現在寫 `_srcset_hit`「不直接給閘用」,這句要改寫——補測試檔只拿它切路徑的位置,不拿它判是不是測試。
- [[Issues/設計審鏡頭與接手視圖只認固定開頭的路徑]]:逐條對〈什麼條件算修好〉、改狀態。
- [[Projects/Android多模組支援總路線_計劃]]:第三批的狀態。
- `docs/指令參考.md`、`docs/command-reference.md`:`handoff`、`guard scaffold` 各一行指令清單,補上這次的行為(這兩份沒有 `dispatch-lens` 的條目,不新增)。
- skill `lumos-project-notes` 的 `reference.md` 裡 `guard scaffold` 的用法行:新增一句多模組時怎麼挑資料夾、挑不出要給 `--out`(現在沒有講多候選的文字)。
- 程式註解:`_detect_test_dir`、`_note_reread_given`、`_handoff_files` 的函式說明,以及原本 `_HANDOFF_TICK_PREFIXES` 上面那段講漂移守衛的註解(常數刪掉,註解改寫)。

## 不做

- 不讀 Gradle 的 `settings.gradle` 拿模組清單當開頭:頂層資料夾已經涵蓋(模組一定在某個頂層資料夾底下),而且非 Gradle 專案也用得到。
- 正文裡沒包反引號、開頭又認不得的裸路徑不報:沒有開頭可錨,一般句子的斜線會大量誤報。
- 不放寬鏡頭 5 支上限:那是派工詞的預算;這份只讓被截掉的看得見。
- 算得出新版指紋時不補測試檔:新版的材料範圍跟指紋綁在一起,補了要改指紋的算法,是另一個決定。
- 補測試檔不比子套件、不比檔名(`Foo` 對 `FooTest`):同套件已經是慣例裡最常見的一種,再放寬會把不相干的測試帶進材料。
- 測試骨架只找到一個資料夾時不檢查它是不是被測檔的模組:有些專案把測試集中放一個模組,分不出「放錯」與「本來就集中」。
- 後綴模式(C#、Swift)與沒有 `src` 要求的遞迴找模式(Python、Node 等)的多候選取第一個不改:不在多模組 Android 這個議題裡;它們的測試資料夾不在 `src` 底下,「上一層叫 `src`」這個判斷用不上;Swift 的既有測試依賴這個順序。
- `_detect_test_dir` 用絕對路徑的每一段判「在 `src` 底下」的寫法不改(專案放在某個叫 `src` 的上層資料夾裡時等於沒過濾):跟模組無關,另記 Issue。

## 驗收條款

- [S1] 當專案根有固定六種以外的頂層資料夾、計劃正文提到那些資料夾底下的程式檔時,`_spec_path_dirs` 與 `_lens_spec_code_cands` 應 照預期值表 S1 逐列回答(新認的開頭只收程式副檔名、隱藏資料夾與略過名單裡的資料夾不認、固定六種照舊);沒有傳開頭清單時 `_lens_spec_code_cands` 應 跟改之前答案相同 [test:t_spec_path_top_dirs] [scope:1]
- [S2] 當同一份三模組假專案與同一段正文交給鏡頭與接手視圖時,`_lens_spec_code_files` 與 `_handoff_files` 應 都列得出三個模組的檔;兩處用的開頭清單 應 來自同一支 `_spec_path_dirs`,把它換成只回固定六種時兩處 應 同時只剩 `app` 底下的檔 [test:t_spec_path_shared] [scope:1]
- [S3] 當計劃提到 7 支存在的程式檔時,`dispatch-lens --spec` 的文字輸出 應 有一行講另有 2 支超過上限並列出名字,JSON 的 `over_cap_files` 應 正好是那 2 支;當正文有反引號路徑開頭不是頂層資料夾時,鏡頭與 `handoff` 的輸出 應 各有一行列出它(預期值表 S3);兩種情況都沒有時 不應 多印這兩行 [test:t_spec_path_skipped_said] [scope:2]
- [S4] 當回頭重讀退回舊版指紋、改動裡有沒被列管的測試檔時,`_note_reread_given` 補不補 應 跟預期值表 S4 逐列相同(同模組同套件不同原始碼集才補;模組不同、套件不同、同一個原始碼集、沒有語言資料夾的不補;原本兩條路照舊) [test:t_reread_orphan_srcset] [scope:3]
- [S5] 當專案有不只一個測試資料夾、合約筆記列管的檔只落在其中一個模組時,`lumos guard scaffold` 不帶 `--out` 應 把骨架寫進那個模組的測試資料夾;列管的檔分散在兩個模組、或不在任何候選的模組時 應 回 2、不寫檔、印出全部候選;只有一個測試資料夾、後綴模式、沒有 `src` 要求的測試平台設定 應 跟改之前相同(預期值表 S5) [test:t_guard_scaffold_module_dir] [scope:4]
- [S6] 當原始碼集宣告沿每支檔有家的呼叫鏈傳遞時,手上有宣告的函式呼叫守衛名單上的函式(名單含 `_nodehome_mark_note_content`)應 都把宣告傳下去,五個情境的答案 應 照宣告 [test:t_srcset_decl_wiring] [scope:5]
- [S7] 當實作完成時,〈同步清單〉列的每一處 應 都改到 [manual:實作後逐處打開核對,結果記進本計劃實作紀錄] [scope:6]
- [S8] 當多模組實驗專案的副本裡有一份計劃提到三個模組的檔時,新版工具的鏡頭與接手視圖 應 列出全部、測試骨架 應 寫進合約筆記列管的檔所在的模組;同樣的輸入用改之前的工具跑,鏡頭與接手視圖 應 只列 `app` 底下的、測試骨架 應 寫進字母序第一個模組 [manual:照預期值表 S8 的步驟在實驗專案副本實跑新舊兩版,輸出重點寫成驗證紀錄並用 plan_refs 連回本計劃] [scope:7]

## 預期值表

這張表每改一次都要重新簽核(`lumos signoff <計劃> --expected`)。假專案的根底下有資料夾 `app`、`core`、`feature`、`notes`、`build`、`.github`、`my dir`,與一支檔 `README.md`。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `_spec_path_dirs(根)` | 含固定六種與 `core`、`feature`、`notes`;不含 `build`、`.github`、`my dir`、`README.md` | 〈共用的開頭與正規式〉第一點 |
| S1 | `_spec_path_dirs` 交給一條不存在的路徑、交給一支檔 | 只回固定六種,不丟例外 | 同上:列資料夾失敗只回固定六種 |
| S1 | 正文「改 feature/login/src/main/java/com/x/Login.kt 與 `core/money/src/main/kotlin/Money.kt`」加開頭清單 | 候選含這兩支 | Issue〈什麼條件算修好〉第一條 |
| S1 | 正文「見 notes/memo.txt、notes/tool.py、`notes/ledger.jsonl`」加開頭清單 | 候選只有 `notes/tool.py` | 〈共用的開頭與正規式〉:新認的開頭只收程式檔 |
| S1 | 正文「lib/data.json、app/x.txt」加開頭清單 | 兩支都是候選 | 〈不變的幾處〉第二點 |
| S1 | 正文「build/gen/A.kt、.github/x.py」加開頭清單 | 沒有候選 | 〈共用的開頭與正規式〉第一點 |
| S1 | 上面每一段正文、不傳開頭清單 | 只有開頭在固定六種裡的候選(`lib/data.json`、`app/x.txt`),其餘沒有 | 〈不變的幾處〉第一點 |
| S1 | 頂層資料夾名字含正規式符號(`c++`、`a.b`)、正文提到 `c++/x.kt`、`aXb/x.kt` | `c++/x.kt` 是候選;`aXb/x.kt` 不是(點不當萬用字元) | 〈共用的開頭與正規式〉:每個開頭先過 `re.escape` |
| S2 | 三模組假專案:`app/src/main/java/A.kt`、`core/money/src/main/kotlin/Money.kt`、`feature/login/src/main/java/Login.kt` 都存在;正文用反引號提到這三支 | 鏡頭的程式檔與接手視圖的檔案清單都是這三支 | Issue〈什麼條件算修好〉第四條 |
| S2 | 同上,把 `_spec_path_dirs` 換成只回固定六種 | 兩處都只剩 `app/src/main/java/A.kt` | Issue〈什麼條件算修好〉第一條「仍共用同一份判斷」 |
| S3 | 計劃正文依序提到 7 支存在的檔 `app/f1.kt`…`app/f7.kt` | `code_files` 是前 5 支;`over_cap_files` 是 `app/f6.kt`、`app/f7.kt`;文字輸出有一行含「超過 5 支上限」與這兩個名字 | Issue〈什麼條件算修好〉第二條 |
| S3 | 正文有 `` `login/Login.kt` ``、`` `https://x.test/a/b.js` ``、`` `../x/y.py` ``、`` `/abs/y.py` ``、`` `misc/notes.txt` `` | `unknown_prefix_files` 只有 `login/Login.kt`;鏡頭與接手視圖的文字輸出各有一行含這個名字 | 〈略過的要講〉第二點 |
| S3 | 計劃只提到 2 支存在的檔、沒有認不得的路徑 | 文字輸出沒有「超過 5 支上限」與「開頭不是專案頂層資料夾」;JSON 兩欄是空清單 | 〈略過的要講〉第三點 |
| S4 | 列管而且改到 `app/src/main/java/com/x/Foo.kt`;改到沒列管的 `app/src/test/java/com/x/FooTest.kt` | 補 | 〈補測試檔〉第二點 |
| S4 | 同上,測試檔換成 `app/src/test/kotlin/com/x/FooTest.kt`(語言資料夾不同) | 補 | 〈補測試檔〉第一點:語言資料夾不比名字 |
| S4 | 同上,測試檔換成 `app/src/androidTest/java/com/x/FooTest.kt` | 補 | 〈補測試檔〉第二點:原始碼集不同即可 |
| S4 | 同上,測試檔換成 `core/src/test/java/com/x/FooTest.kt`(模組不同) | 不補 | 〈補測試檔〉第二點 |
| S4 | 同上,測試檔換成 `app/src/test/java/com/y/FooTest.kt`(套件不同)、`app/src/test/java/com/x/sub/FooTest.kt`(子套件) | 都不補 | 〈不做〉:不比子套件 |
| S4 | 列管的是 `feature/login/src/main/java/com/x/Foo.kt`;測試檔 `feature/login/src/test/java/com/x/FooTest.kt` | 補(巢狀模組) | 〈補測試檔〉第一點:`src` 之前的路徑整段比 |
| S4 | 列管的是 `src/main/java/com/x/Foo.kt`(模組就是專案根);測試檔 `src/test/java/com/x/FooTest.kt` | 補 | 總路線根因五:單模組也中 |
| S4 | 列管的是 `app/src/main/Foo.kt`(沒有語言資料夾);測試檔 `app/src/test/FooTest.kt` | 不補 | 〈補測試檔〉第一點:不到兩段的不記 |
| S4 | 列管的是 `pkg/a.py`;測試檔 `pkg/test_a.py`(同一個資料夾) | 補(原本第一條路) | 〈不變的幾處〉第四點 |
| S5 | 測試資料夾有 `app/src/test`、`core/src/test`;合約筆記 `about_code` 是 `core/src/main/java/M.kt`;`guard scaffold` 不帶 `--out` | 回 0;骨架寫在 `core/src/test` 底下;`app/src/test` 底下沒有新檔 | 〈測試骨架找目錄〉第二點 |
| S5 | 同上,`about_code` 是 `app/src/main/java/A.kt` 與 `core/src/main/java/M.kt` | 回 2;兩個資料夾底下都沒有新檔;標準錯誤列出兩個候選 | 〈測試骨架找目錄〉第二點 |
| S5 | 同上,`about_code` 是 `lib/tool.py`(不在任何候選的模組裡) | 回 2;沒有新檔;標準錯誤列出兩個候選 | 〈測試骨架找目錄〉第二點:留下零個也擋 |
| S5 | 同上,`about_code` 是兩個模組,但帶 `--out core/src/test` | 回 0;寫在 `core/src/test` | 〈測試骨架找目錄〉第三點 |
| S5 | 只有 `app/src/test` 一個;`about_code` 是 `core/src/main/java/M.kt` | 回 0;寫在 `app/src/test`(跟改之前相同) | 〈不變的幾處〉第五點 |
| S5 | 另有一個資料夾 `app/src/main/java/com/test`(套件名叫 test)與 `core/src/test`;`about_code` 是 `core/src/main/java/M.kt` | 回 0;寫在 `core/src/test` | 〈測試骨架找目錄〉第二點:上一層正好叫 `src` 才算 |
| S5 | Python 測試平台設定(遞迴找、沒有 `src` 要求);有 `tests` 與 `pkg/tests` 兩個資料夾;`about_code` 是 `pkg/a.py` | 回 0;寫在排序第一個的那個資料夾、標準錯誤有「偵測到多個測試目錄」(跟改之前相同) | 〈不變的幾處〉第五點 |
| S5 | repo 根底下的 `android` 是平台根;測試資料夾有 `android/app/src/test`、`android/core/src/test`;`about_code` 是 `android/core/src/main/java/M.kt` | 回 0;寫在 `android/core/src/test` | 〈測試骨架找目錄〉第一點:`about_code` 相對 repo 根、兩邊解成實體路徑再比 |
| S6 | 測試總檔的守衛名單 | 含 `_nodehome_mark_note_content`;守衛沒有點名任何漏傳處 | 上一批代碼審第二輪放行的兩條 |
| S7 | 實作完成後逐項打開〈同步清單〉列的十處 | 每一處都有對應這份計劃的改動,或在實作紀錄寫明為什麼不用改 | 〈同步清單〉 |
| S8 | 實驗專案副本:寫一份計劃,反引號提到 app 與另外兩個模組各一支存在的檔;新舊兩版各跑 `dispatch-lens --spec <計劃> --json` 與 `handoff <計劃>` | 新版兩處都列三支;舊版兩處都只列 app 那一支 | Issue〈症狀〉 |
| S8 | 實驗專案副本:一篇筆記的 `about_code` 指到非字母序第一個模組的檔、有一條合約;新舊兩版各跑 `guard scaffold` 不帶 `--out` | 新版寫進那個模組的測試資料夾;舊版寫進字母序第一個測試資料夾 | 總路線根因五 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 開頭用專案根實際有的頂層資料夾 | 工具既有做法:改檔前推筆記認家拿專案根的資料夾當開頭;Nx 判檔屬於哪個專案看路徑落在哪個專案根底下 | `scripts/lumos` 的 `_node_code_ref_tokens_all`;https://nx.dev/concepts/affected |
| 鏡頭與接手視圖共用一支產生開頭與正規式的函式 | 兩份內容相同的常數靠守衛測試對齊,Issue 要求「仍共用同一份判斷」 | [[Issues/設計審鏡頭與接手視圖只認固定開頭的路徑]] |
| 新認的開頭只收程式副檔名 | 這個 repo 的計劃常提到 `docs` 底下的帳本與說明檔;鏡頭只有 5 支名額 | `scripts/lumos` 的 `_nodehome_code_kind`、`_LENS_SPEC_MAX_FILES` |
| 被截掉與認不得的要列名字 | Issue〈什麼條件算修好〉第二條;工具既有的「只在提交裡的」「算到一半」也都列出來 | [[Issues/設計審鏡頭與接手視圖只認固定開頭的路徑]];`scripts/lumos` 的 `_lens_spec_notes` |
| 認不得的只掃反引號裡、形狀像檔案的路徑 | 目標架構段已經用同一支抽法,而且為了不回溯重寫過 | `scripts/lumos` 的 `_arch_target_spec_bt_paths` |
| 測試檔對應:同模組、同套件、不同原始碼集 | 測試類別放在被測類別的套件是慣例(同套件才能碰套件內可見的成員);IntelliJ 產生測試時套件照被測類別 | https://commonsware.com/Jetpack/pages/chap-testing-003 ;https://www.jetbrains.com/help/idea/create-tests.html ;https://developer.android.com/studio/test/advanced-test-setup |
| 用 `_srcset_hit` 切模組與原始碼集 | 前兩批定的共用分類,六道檢查已經在用 | [[Systems/gradle模組認法]] |
| 測試骨架放被測檔所在模組的測試資料夾 | IntelliJ 把產生的測試類別放進模組的測試原始碼根 | https://www.jetbrains.com/help/idea/create-tests.html |
| 挑不出唯一一個就擋、不取第一個 | 既有行為:完全猜不到時本來就擋下要求 `--out`;寫進別的模組的測試編不過或測不到 | `scripts/lumos` 的 `cmd_guard_scaffold` |
| 頂層資料夾上限 200 個 | 正規式選項數直接乘進抽候選的時間;200 個時最壞輸入仍在 0.2 秒內,1000 個要 0.8 秒 | 實測 2026-12-17:用三條正規式的現有形狀、開頭換成 6、206、1006 個選項,各跑 12 萬字的一般正文、六萬個連續的 `a/`、12 萬個連續反引號——一般正文 3、12、48 毫秒,反引號串 5、170、810 毫秒,斜線串都是 2 毫秒 |

## 回退

- 怎麼退:整個提交 revert。這份不改任何帳的格式、不寫新檔;鏡頭 JSON 多的兩欄退版後消失,沒有讀它們的程式。
- 升版與退版的副作用:多模組專案在升版後第一次跑 `guard scaffold` 不帶 `--out` 可能從「寫進第一個」變成「擋下」;退版後變回去。沒有要救的資料。
- 什麼時候退:單模組或非 Gradle 專案的鏡頭、接手視圖列出的檔變少;或 `guard scaffold` 在只有一個測試資料夾的專案被擋。

## 實務隱患

- 頂層資料夾名字是普通英文字時會多抓:專案根有資料夾叫 `a`、`in` 這類,正文裡的 `a/b.py` 形狀文字會被當候選。後面還有「檔要存在」一道,不存在的不會列;代價只是多幾次 `is_file`。
- 提交寫法的計劃:頂層資料夾看會談目錄,那個提交裡才有的新頂層資料夾認不得,「只在提交裡的」清單也不會有它。寫進 [[Systems/派工鏡頭]]。
- 新認的開頭不收沒有副檔名的檔(`Makefile`、沒副檔名的腳本)、非程式副檔名(`.json`、`.xml`、`.toml`),以及不在每支檔有家那份清單裡的程式副檔名(現在沒有 `.dart`、`.gradle`、`.rb`、`.scala`;多套件的 Flutter 專案 `packages/x/…` 底下的 `.dart` 檔因此不列):多模組專案計劃提到 `feature/x/src/main/AndroidManifest.xml` 這類檔時鏡頭不列。認不得那一行也只列程式副檔名,所以這類檔完全不出聲。
  REVISIT:2027-03-31 看消費專案的計劃有沒有提到固定六種開頭以外的非程式檔而審查員因此漏看;有就把新認開頭的副檔名條件改成專案可設
- 補測試檔只在舊版指紋生效:大多數重讀走新版,這條改了之後實際補到的次數可能很少。
- 測試骨架從「警告後照寫」變成「擋下」:多模組專案裡,合約筆記沒列管任何檔、或列管的檔不在有測試資料夾的模組時,現在要自己給 `--out`。方向是少寫錯,代價是多打一個參數。
- 頂層資料夾超過 200 個的專案,排序在後面的認不得、也不出聲。這種版型沒見過。
- 資料狀態五問:新舊互讀——不改帳與檔案格式,鏡頭 JSON 只多欄位;寫一半——鏡頭與接手視圖只讀,測試骨架照舊一次寫一支檔;衍生資料——回頭重讀的項目檔內容在舊版指紋下可能多出測試檔的改動:對照指紋不變(只看列管的檔與筆記),材料指紋會跟著變(它含改動全文),所以升版前產好、還沒判定的項目檔要重產;時間——無;不可逆——無。
- 併發:只讀檔案系統與 git;效能見〈效能〉;資源:不開長駐程序、不留暫存檔。
- 已排除:金流:只改路徑判斷,不碰付款與金額。
- 已排除:對外送出:不寄信、不呼叫外部服務。
- 已排除:不可逆:不刪資料、不改帳的格式;測試骨架寫檔的行為只有位置改變。

## 審計修正紀錄

(還沒有審查)

## 實作紀錄

(還沒有實作)
