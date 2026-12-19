severity: major

## 四問

**1. 分層與依賴方向:大致對齊,有一處結構不清。**
- 讀宣告、挑可信版本、抽共用判斷都走既有零件,沒有繞過共用函式。這些零件是:
  - 版本與狀態:`_arch_legacy_at` 的四態寫法,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79732`;`_lumos_config_at_ref` 的四態,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79649`。
  - 可信版本:`_trusted_decl_ref`,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79699`。
  - 抽出來共用的判斷:`_config_glob_error`,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79613`;`_arch_targets_config` 裡「要有斜線、第一段不含萬用字元」那行,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79636`。
- 不另開推送閘,掛在 `_pitfall_tier` 與 `cmd_anchor_*` 上,方向對。
- 不對齊的地方是 `_pitfall_tier` 的「命中檔」和 `risk_paths.hits` 由誰算,見 a4。

**2. 命名與錯誤處理:對齊,有兩處訊息寫法要補。**
- 狀態四值 missing、ok、unreadable、git-failed,原因碼沿用 no-base、no-mainline 等 kebab 寫法,說明文字常數另開一份,都跟 file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79665` 和 `:89597`、`:95864`、`:95979` 的做法一樣。
- `anchor approve` 拒絕時回 2,跟同函式「擋下:…」回 2 一致,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48325`。
- 外來文字用 `_kill_esc(hidden=True, wide=True)`,對齊名字出口。同一個 `pitfalls --diff` 輸出裡,架構對齊行用預設的 `_kill_esc`,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:82013`;claims 行用 `_lint_show`,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:51266`。鄰居本身不一致,⚠ 交編排者,不列發現。
- 「整份讀不懂就升 high」跟 `_residual_tier_hits` 的 `base_bad`、`files_unknown` 同向,對齊,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81491`。
- 錨點驗證的訊息見 a5。

**3. 第二種做法:有一處第二種做法(a1),另有兩處偏離(a2、a3)。**
- 「空樹起點讀終點版」跟 `_lens_trusted_ref` 的「no-base 當沒宣告、不出聲」不同,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79676`。但 `_residual_tier_hits` 同一個分級函式裡本來就讀頂端版,所以有先例,⚠ 交編排者,不硬判。

**4. 落點:大致合理,有一處對不上。**
- 三篇都已存在,`about_code` 都是 `scripts/lumos`,「每支檔有家」這條在這裡分不出高下。
- `pitfalls-code-loop` 約 128 KB、416 行,但分級與目標架構兩鍵的前例都寫在這篇(file: `/Users/enzo/harness/lumos-risk-paths/docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:301`),寫進去合理。
- `anchor-integrity` 是 `scripts/hooks/pre-push` 與錨點的家,寫進去合理。
- `arch-alignment-lens` 的問題見 a6。

## a1 樣式比對另寫一套語意
severity: major
blocking: 是,同一套樣式語法在專案裡出現兩種比法,之後的人要猜哪個設定檔用哪種。
引句:「這一層包在敏感路徑自己的小函式裡,不改共用比法在別處的行為」
- 目標架構與共改排除都走 `_glob_first_match`,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79032`。它的說明明寫「比對語意跟 `_cochange_excluded` 同一支」,中間的 `/**/` 至少要有一層資料夾,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79020`。
- 這份設計在 `.lumos/` 同一族設定檔裡,讓同樣寫法的 `src/**/Payments/**` 在敏感路徑算零層也中,在目標架構要一層。
- 「包在自己的小函式裡」不算沒動共用比法,而是並排多一套。
- 做法 6「比不到檔的樣式」也得走同一個包裝,否則提醒跟升級會各自判。
- 更對齊的放法:
  - 給 `_glob_first_match` 加一個預設關閉的零層參數,只讓敏感路徑傳它;或
  - 兩邊統一一種語意。
- 目標架構那邊的測試要鎖住行為不變。

## a2 工作目錄那份宣告檔另寫一個讀法
severity: minor
blocking: 否,結構對,但跟既有的工作目錄讀法不一樣。
引句:「讀工作目錄那支檔:只收一般檔案(符號連結、資料夾、其他種類算讀不懂)、先看大小再讀、同樣剝 BOM」
- `_lumos_config_at_ref` 只讀版本,不讀工作目錄,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79649`。
- `_arch_targets` 遇到範圍終點是工作目錄,選擇整份不用並出警告,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81864`。
- 同一個分級函式裡,`_residual_index_read_at(rev=None)` 已有「讀版本或讀工作目錄」的一支,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81404`。
- 建議讓宣告檔的讀函式也接受 ref 為 None 走工作目錄,跟它同形,不要另寫第三套。

## a3 提醒印到推送小結的出口沒講接哪個
severity: minor
blocking: 否,放哪裡看得到沒問題,只是怕變成第二個出口。
引句:「的小結照既有提醒行的寫法印同樣幾行;放行與擋下都印」
- 既有的提醒出口是:
  - `_cl_say_unseen` 讀函式屬性 `last_unseen`,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:104551`;
  - 經 `_CodeloopKg.arm_unseen` 的單一收尾掛勾 `on_ok`,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:104600`;
  - 擋下路徑另外在 `:105543` 呼叫一次。
- 設計沒說是重用這個掛勾(它只有一格),還是另加屬性與另一個掛勾。要寫明,最好把風險路徑提醒併進同一個掛勾與同一支小結函式。
- 提醒前綴與縮排(兩格縮排的「提醒:」)也跟 `_cl_say_unseen` 對齊。

## a4 命中檔的算法與提醒的算法是兩處呼叫
severity: minor
blocking: 否,結構可修,但可能把讀版本、讀宣告、列檔名各做兩次。
引句:「第 6、7 點的結果由一支獨立的函式算,只在差異模式的分級裡呼叫一次」
- 做法 4 在 `_pitfall_tier` 裡算命中並出理由句,做法 8 又由獨立函式把 `hits` 放進 `risk_paths`。
- 鄰居是兩段式:`_residual_tier_hits` 回 dict,`_residual_tier_reasons` 轉成句子,`_pitfall_tier` 只呼叫一次,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81250`。
- 建議照這個形狀:一支算 hits 的 dict,一支轉理由句。`risk_paths` 欄直接重用同一份 dict,不要在 collect 裡再算一遍。
- `_pitfall_diff_collect` 有兩個 return 站都呼叫 `_pitfall_tier`,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81877` 和 `:81946`,新欄位兩處都要放。

## a5 錨點「名單對不上」的訊息寫法沒對齊既有名單檢查
severity: minor
blocking: 否,離開碼與結構沿用,只是訊息用字可能跟鄰居不一致。
引句:「宣告檔存在而基準線沒登記它,算名單對不上、回 1,訊息講這支檔還沒簽名與核可指令。」
- 既有名單檢查寫死 `scripts/hooks` 範圍。訊息是「會自動執行的 hook 檔…名單對不上」,建議動作是「加進 `ANCHOR_FILES`(scripts/lumos)」,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48257` 附近的 `_extra_msgs` 與其說明。
- 宣告檔不是 hook,也不該加進 `ANCHOR_FILES`,是動態加進清單,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:45745`。
- 要重用 `_extra_msgs` 與 JSON 的 `roster` 鍵,但文字要另寫,不能沿用 hook 的措辭。設計要寫明,不然會講出叫人去改 `ANCHOR_FILES` 的錯話。
- 「沒有基準線但有宣告檔回 1」是改動既有的「漸進採用」早退,file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48237`,也要在 `--json` 路徑照做,設計只講了人讀路徑。

## a6 落點列表跟寫入清單對不上
severity: minor
blocking: 否,只是計劃自己前後不一致。
引句:「以及 [[Systems/pitfalls-code-loop]] 與 [[Systems/anchor-integrity]]」
- 前面寫 `lands_in` 有 `Systems/arch-alignment-lens`,但做法 11 的寫入清單沒有它。
- 這份真正碰到 arch 的只有 S23:`_arch_targets_config` 的共用判斷抽出,行為不變。
  - 若要在 `arch-alignment-lens` 記一行「共用規則已抽出」,就在做法 11 列上;
  - 否則把它從 `lands_in` 拿掉,免得 doctor 抓不到對應。
- 分級本質上是 `risk-tiered-review` 的哲學(DEP 已有),file: `/Users/enzo/harness/lumos-risk-paths/docs/lumos-toolchain-knowledge/Systems/risk-tiered-review.md`,但那篇家不在 `scripts/lumos` 的分級段。
- `pitfalls-code-loop` 已 128 KB,新增宣告檔整段另開一篇可考慮,但前例寫在同一篇,不列為不對齊。

不對齊共 6 條,其中重大 1 條。
