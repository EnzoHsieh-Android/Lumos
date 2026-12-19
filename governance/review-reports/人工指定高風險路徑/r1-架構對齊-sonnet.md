severity: major

先講結論:這份設計大部分接得很穩,宣告讀取、共用樣式檢查、提醒輸出、跳脫都重用了既有零件。有兩處接法跟專案現行做法不同,審查員得在兩套之間猜:錨點清單與驗證的新判法,以及繞過 `_trusted_decl_ref` 直接呼叫 `_lens_trusted_ref`。另有四處 minor,落點那條 lands_in 也不夠。

## 問 1 分層與依賴方向:部分不對齊

對齊的部分:
- 讀某一版的宣告檔走 `_lumos_config_at_ref` 帶 `rel`,跟舊檔清單同一套。file: `scripts/lumos:79732` 的 `_arch_legacy_at` 就是這樣讀的。
- 樣式檢查重用 `_config_glob_error` 與 `_path_special_chars`,並把「要有斜線、第一段不含萬用字元」那行從 `_arch_targets_config` 抽成共用函式。file: `scripts/lumos:79613`、`scripts/lumos:79619`。這是正確的重用方向。
- 列整棵樹用 `_residual_tree_paths`,印出前過 `_kill_esc`(全檔 360 處呼叫),提醒寫成「提醒:」到標準錯誤。這幾項都對齊。
- 掃增行沿用同一道過濾,位置在 `_pitfall_diff_collect` 的增行迴圈。file: `scripts/lumos:81815` 附近。

不對齊的部分見 a1 到 a4。

## 問 2 命名與錯誤處理:大致對齊,有一處命名漂移

- 檔名放 `.lumos/` 底下、讀成 JSON 物件、形狀嚴格、讀不懂整份不用,都跟 `arch-legacy.json` 一致。file: `scripts/lumos:79729`、`scripts/lumos:79732`。
- 讀不懂時升 high 是 fail-closed,跟 `_arch_legacy_at` 與目標架構的「讀不懂就整份不用」不同。但 `_residual_tier_hits` 在「索引讀不出」時本來就升 high,所以這個做法在分級函式裡有先例。這裡不判不一致,見文末 ⚠。
- 狀態值命名漂移見 a5。

## 問 3 第二種做法:有一處,見 a1

- 宣告放獨立一支檔,不算第二種做法。專案兩種都有:`arch_targets`、`review_roles` 是設定檔的鍵,`arch-legacy.json` 與 `lint-project.json` 是獨立檔。file: `scripts/lumos:79729`、`scripts/lumos:54678`。
- 理由成不成立:既有說明寫的獨立檔理由是「舊版讀到多一欄會整份不用」,見 `docs/lumos-toolchain-knowledge/Systems/arch-alignment-lens.md:66`。這份寫的理由是簽名雜湊要整檔算,兩個理由不同但結論同向,可以成立。
- 真正的第二種做法是把專案自己寫的宣告檔放進錨點清單,見 a1。
- 提醒用的並行字表另立常數,見 a4。

## 問 4 落點:不夠,見 a6

## 不對齊條目

### a1 錨點清單變成「工具鏈檔加專案宣告檔」兩種來源,驗證多一種判法
引句:「在宣告檔存在時多回這一支(工具鏈與消費專案都算;不存在時不回,核可時也不提醒缺檔)」
引句:「宣告檔存在而基準線沒登記它(含整份基準線都還沒有)時,`lumos anchor verify` 算對不上、回 1」
- file: `scripts/lumos:45715` 的 `ANCHOR_FILES` 全是工具鏈裝進去的 hook 與測試檔。
- file: `scripts/lumos:45745` 的 `_anchor_files_for` 在消費專案只留跟 `_VENDORED_ALL` 的交集(`scripts/lumos:43459`),明文是「消費專案不該被提醒不存在的檔」。新設計讓消費專案多一個不在 `_VENDORED_ALL` 的動態項目,這個語意被打破。
- file: `scripts/lumos:48226` 的 `cmd_anchor_verify` 只逐條比基準線內登記過的檔。「有檔但基準線沒登記」的判法,目前只有 `scripts/hooks` 資料夾那一段名單檢查有。
- file: `scripts/lumos:48226` 也是「沒有基準線檔就回 0」。圖譜 `docs/lumos-toolchain-knowledge/Systems/anchor-integrity.md` 的 KEY 寫明 pre-push 維持 rc0 加警示(漸進採用)。新設計對有宣告檔的專案改成回 1,這條既有 KEY 要同步改寫。
- 接手的人要分辨「驗證器清單」與「專案宣告」兩種性質的項目。「不存在時不回」又跟「缺檔提醒」邏輯並存,verify 內有兩條不同的未登記判法。
- 使用者 2026-12-11 裁「改清單要人簽」,所以簽名本身不是問題。問題在接法:可以把宣告檔併進既有的名單檢查(`_extra_msgs`)那條路,不另開判法。

severity: major
blocking: 是 引入第二種清單來源與第二種未登記判法,而且直接翻掉 anchor-integrity 既有 KEY(漸進採用)的行為。

### a2 繞過 `_trusted_decl_ref` 直接呼叫 `_lens_trusted_ref`,另寫一套 no-base 與讀不出的處置
引句:「用 `_lens_trusted_ref` 取版本與原因碼」
引句:「no-base(整個 repo 第一次推,沒有更早的版本)讀範圍終點那一版」
- file: `scripts/lumos:79676` 的 docstring 寫明「怎麼處置統一在 `_trusted_decl_ref`」。
- 現有所有呼叫端都走 `_trusted_decl_ref`:`scripts/lumos:49619`、`scripts/lumos:80022`、`scripts/lumos:81862`、`scripts/lumos:88044`、`scripts/lumos:89615`、`scripts/lumos:95945`、`scripts/lumos:96075`。除了 `_trusted_decl_ref` 本身(`scripts/lumos:79704`),沒有第二處直呼 `_lens_trusted_ref`。
- 那一層吃 `why_text` 常數表,不同呼叫端各帶一份(如 `_TRUSTED_REF_WHY_ROLE`、`_TRUSTED_REF_WHY_SRCSET`)。no-base 時既有處置是「當成沒宣告、不出聲」,見 `scripts/lumos:79676` 的 docstring。
- 新設計對 no-base 改讀範圍終點,對 no-common-ancestor 與 git-failed 改看終點有沒有宣告檔,終點是工作目錄時還讀工作目錄。這是第三種信任版本策略,而且在呼叫端內自己拆原因碼。
- 後續要改 `_lens_trusted_ref` 的原因碼時,要同時照顧兩個處置層。
- 較一致的接法:替 `_trusted_decl_ref` 加參數(例如 no-base 的讀法)並新增一份 `why_text` 常數,保持單一入口。

severity: major
blocking: 是 跨層直呼底層函式並另立一套處置,違反該函式 docstring 自己寫的分層。

### a3 改到哪些檔又寫第四份清單
引句:「自己用 `git diff --name-only -z --no-renames <範圍>` 算」
- file: `scripts/lumos:79846` 的 `_arch_target_changed_files` docstring 寫「專案裡已有三套改動檔清單」,明文拒絕再另寫一套。
- `_residual_tier_hits`(`scripts/lumos:81491` 起)內聯一份 `git diff --name-only -z --no-renames`,語意跟新設計要的(新增、修改、刪除、改名兩路徑都算)幾乎相同。
- 新設計理由是不經過只收程式檔的那層,這個理由成立,但抽成共用輔助函式再讓殘留與新機制共用,比再寫一份更貼近專案做法。

severity: minor
blocking: 否 結構與功能對,只是重複既有的列檔邏輯。

### a4 並行字表另立常數,付款詞表沿用,兩邊耦合不一致
引句:「付款:增行命中 `PITFALL_CLASSES` 的 payment 類任一條(不另列一份詞表)」
引句:「新常數兩組,依副檔名選。」
- file: `scripts/lumos:48647` 的 `PITFALL_CLASSES` 同時是規格閘的門與 `lumos pitfalls <計劃> --check` 的詞表。註解寫明改它要升 `_DOOR_RULE_VERSION`,兩條路一起變。
- 新設計讓這張表第三次被拿來掃程式碼增行。表裡有 `stripe`、`billing`、`refund` 這種原本用在計劃文字的詞。設計沒提版本號義務,也沒提這張表與差異掃描的關係。
- 並行字表是新常數,依副檔名選。我在 `scripts/lumos` 找 `Interlocked`、`SemaphoreSlim`、`compareAndSet`、`ReentrantLock` 都找不到既有表,所以不算重複造輪子。
- 但兩種提醒的詞表一個沿用共用表、一個另立,收納方式不對稱。至少該寫清楚為什麼付款不另立。

severity: minor
blocking: 否 結構可接受,屬措辭與維護義務不一致。

### a5 JSON 狀態值命名跟既有三態四態不一致
引句:「none 沒宣告、ok、unreadable、untrusted 算不出可信版本」
- file: `scripts/lumos:79732` 的 `_arch_legacy_at` 與 `scripts/lumos:79690` 附近的 `_lumos_config_at_ref` 狀態是 ok、missing、unreadable、git-failed。
- 新設計的 `none` 對應 `missing`,`untrusted` 合併了 no-common-ancestor 與 git-failed。同一組概念出現兩套詞,而且 `untrusted` 會讓下游分不出算不出分岔點與 git 本身失敗。
- 欄位名 `paths` 則跟舊檔清單的 `files` 不同,但那是不同形狀的清單,這點不列。

severity: minor
blocking: 否 命名不一致但不影響結構。

### a6 lands_in 只列一篇,漏了兩個家
引句:「簽名那一道多驗一支檔,既有測試檔與掛鉤的驗法不變」
- 設計同時改分級、錨點清單與驗證、共用樣式函式三塊。
- `Systems/pitfalls-code-loop` 管分級,可以保留。
- `Systems/anchor-integrity` 管 `ANCHOR_FILES`、`anchor verify` 與 `anchor approve`,現況 93 行,已有「pre-push 維持 rc0」那條 KEY 要改,必須列入。
- `Systems/arch-alignment-lens` 是 `_arch_targets_config`、舊檔清單與讀宣告的家,S23 的共用函式抽出落在這裡,要列入。
- `Systems/pitfalls-code-loop` 現況 416 行,而且「沒寫負責範圍」,不適合再往裡塞簽名與目標架構的內容。是否另開 `Systems/risk-paths` 專管宣告檔,可由編排者裁。但至少兩個既有家要補上,否則提交前會被「每支檔有家」的規則擋。

severity: minor
blocking: 否 落點需補列,不影響設計結構。

## ⚠ 交編排者

- 讀不懂時升 high(fail-closed),跟目標架構、舊檔清單的「整份不用」(fail-open)方向相反。分級函式內的殘留分支有先例,宣告讀取層沒有先例。這是刻意的守衛設計,我不硬判,交編排者確認是否採用。
- 讀範圍終點與工作目錄的未提交檔當依據:`_arch_targets_at` 範圍終點是工作目錄時是「不分目標基準」(見 `scripts/lumos:81862` 附近),新設計則讀工作目錄,兩邊對「未提交內容可不可信」的立場不同。既有做法本身沒有單一立場,所以交編排者。

不對齊共 6 條,其中重大 2 條。
