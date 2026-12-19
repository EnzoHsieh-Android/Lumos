severity: major

整份讀完。下游追查結果:`risk_paths` 多一欄不會破壞推送前掛鉤、CI、證據包的既有讀法。放行路徑的轉印樣式也收得到「提醒:」行。真正的洞在基準線的第一次建立、分級例外時的失效方向、核可指令的新行為,和銜接處沒列到的讀者。

## i1 第一次建立宣告檔時,基準線檔沒提交也推得出去,之後全隊每次推送都回 1
severity: major
blocking: 是——照字面做完,第一位採用者的標準步驟會讓其他人的每次推送都被擋,實作者會做出這個壞系統。

- 對應 spec:〈做法〉9 與 S18、S14。

引句:「沒有基準線但有宣告檔時回 1 並請人先核可——寫了敏感路徑清單就等於開始用簽名。」

引句:「消費專案的 CI 沒有跑裁判檔簽名驗證(只有推送前掛鉤跑)」

- 情境:消費專案 A 寫好 `.lumos/risk-paths.json`,第一次推時被新規則擋下(回 1),於是跑 `lumos anchor approve`,基準線檔因此新建。A 只 `git add` 宣告檔就提交並推送。
- 問題:推送前掛鉤有一道「簽名檔改過沒提交」的檢查,用的是 `git diff --quiet -- governance/anchor-baseline.json`。這個指令對還沒追蹤的新檔永遠回 0,所以這道檢查看不到新建的基準線檔。我在暫存 repo 實測確認過。
- 照字面會怎樣:A 的推送全綠,主線上有宣告檔卻沒有基準線檔。B 拉下來後,每次推送都因「有宣告檔、無基準線」回 1。B 自己 approve 會長出另一份基準線。消費專案 CI 又不驗,這個缺口沒有第二層擋。
- spec 的缺口:沒寫第一次建立的完整順序(寫宣告檔、核可、兩個檔一起提交),也沒要求補掛鉤的這個洞。
- 佐證:
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/hooks/pre-push:438-441` 只判已追蹤檔的差異。
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48234-48238` 現行無基準線直接回 0。
  - file: `/Users/enzo/harness/lumos-risk-paths/.github/workflows/ci.yml:505-508` 只有工具鏈自己的 CI 跑 verify。
- 另外,〈做法〉9 說要改的那篇筆記是 file: `/Users/enzo/harness/lumos-risk-paths/docs/lumos-toolchain-knowledge/Systems/anchor-integrity.md:22`。它現在寫「pre-push 維持 rc0+警示(漸進採用)」,同次要改成「有宣告檔時回 1」,並補上第一次建立的步驟。

## i2 新函式出任何例外,整個分級會無聲放行,方向跟 spec 的「讀不出就升高」相反
severity: major
blocking: 是——spec 為每種讀不出都定了升 high,卻沒定函式本身崩潰時怎麼辦,而現有呼叫端對崩潰一律放行。

- 對應 spec:〈做法〉5、〈做法〉8。

引句:「清單讀到了、不是空的,但列檔名的 git 指令失敗:升 high」

引句:「第 6、7 點的結果由一支獨立的函式算,只在差異模式的分級裡呼叫一次」

- 情境:新函式要讀版本、讀工作目錄符號連結、轉 NFC、比樣式、列整棵樹。任何一個沒預料到的輸入讓它丟例外,`lumos pitfalls --diff` 就以非零結束或沒有 JSON。
- 照字面會怎樣:
  - 推送前掛鉤 `pf_json=... || true`,`tier` 讀不到,等於非 high。
  - `code-loop check` 對 pitfalls 失敗記 fail-open 並放行。
  - CI 的 `suite` 步驟也是 `|| true`。
  - 結果是宣告了敏感路徑的專案反而整個沒審查,正好是這個機制要擋的事。
- 對照:角色統計那段有 try/except,理由是附加提示出錯不拖垮分級。這次的函式是升級依據,應該在例外時當成改到而升 high,並在輸出講明。spec 沒寫這一條,也沒有對應的 S 條款。
- 佐證:
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/hooks/pre-push:597`
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:104665-104690` `_codeloop_pitfalls_tier` 把 rc 非零與例外當 fail-open。
  - file: `/Users/enzo/harness/lumos-risk-paths/.github/workflows/ci.yml:93`
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81247-81260` 分級函式本身沒有任何包保護。

## i3 指定要用的 `_trusted_decl_ref` 不回原因碼,但輸出欄 `why` 要原因碼
severity: minor
blocking: 否——實作者可自行繞過,不會做出錯誤行為,只是會多繞一圈或寫出脆弱的字串比對。

- 對應 spec:〈做法〉2 與〈做法〉10。

引句:「可信版本用既有的 `_trusted_decl_ref`(不另外直呼 `_lens_trusted_ref`),替它補一份敏感路徑用的說明文字常數」

- 問題:`_trusted_decl_ref` 只回 (版本, 說明文字)。no-common-ancestor 與 git-failed 只能從說明文字分辨。但第 2、5 點的分支(空樹讀終點、其餘兩種讀終點並升 high)和 JSON 的 `why` 都要原因碼。
- 照字面會怎樣:實作者只能拿自己補的常數反查字串。原檔註解正好警告過這種「拿說明句比字串、措辭一改就靜默失效」的做法(代碼審 r4)。
- 佐證:
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79699-79709` `_trusted_decl_ref`。
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79667-79680` 常數與註解。
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79678-79696` `_lens_trusted_ref` 才有原因碼。
- 建議:讓呼叫端取得原因碼,例如拆出回 (版本, 原因碼) 的那一層。

## i4 〈做法〉3 承諾「大小寫照原樣比」,但重用的比法在 Windows 不成立
severity: minor
blocking: 否——只在 Windows 與 Linux 的結果不一致,不影響 mac 與 CI 主路徑。

- 對應 spec:〈做法〉3。

引句:「清單是空的就不跑這一步。大小寫照檔名原樣比。」

- 問題:`_glob_first_match` 底下是 `fnmatch.fnmatch`,不是 `fnmatchcase`。Windows 上它會把兩邊轉小寫、把 `/` 換成 `\`。
- 照字面會怎樣:
  - 工具支援 Windows,README 與 `_IS_WIN` 都有處理。
  - 同一份清單與同一個提交,Windows 本機判 high,Linux 的 CI 判 standard。
  - 〈不做〉明寫不做大小寫不敏感,但實際行為相反。
  - S21 等測試在 mac 跑看不出來。
- 另一個小點:樣式中間的 `[`(例如 Next.js 的 `[id]` 資料夾)會被 fnmatch 當字元集,而不是字面。「第一段不含萬用字元」的檢查擋不到這種。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79020-79037`。
- 建議:敏感路徑自己的小函式用 `fnmatchcase`,並把 `[` 的語意寫進〈做法〉11 的說明。

## i5 核可時問人、記誰簽的:等待時間沒寫,記下的欄位沒有人讀
severity: minor
blocking: 否——是缺說明與驗收,不會讓系統壞掉。

- 對應 spec:〈做法〉9。

引句:「有終端先問一句、答 y 記人簽、答別的不核可;沒有終端記 AI 簽。」

- 問「沒有人的環境會不會卡住或變慢」:
  - 真的沒有控制終端時,`/dev/tty` 開不了,`_confirm_tty` 立刻回 None,記成 AI 簽,不會卡。
  - 有控制終端但沒人回答時(例如在終端機視窗裡由 AI 或腳本代跑),`_waive_origin_tty` 預設等 `LUMOS_TTY_TIMEOUT` 的 30 秒,提示會寫到使用者的終端。
  - 因此每次代簽都多等 30 秒,又被記成 AI 簽。
  - spec 沒指定逾時,簽核用 300 秒的先例也沒說要不要沿用。
- 測試:新測試若不設定測試用的終端接縫,在開發者終端跑會卡 30 秒並把提示寫進開發者視窗。S35 只寫「沒有終端的子程序」,沒說怎麼造出來。
- 使用者慣用的流程是在對話裡說「簽」再由 AI 代跑。這種簽名永遠記成 AI,「要人簽」的紀錄形同虛設。
- 讀這個欄位的人不存在:既有的放行有「AI 放的還沒人看過」提醒與看過標記,這一筆沒有任何指令、doctor 或小結讀 `origin`。
- 沒有圖譜 vault 的專案,核可只印警告、略過治理帳,這個欄位根本不會被寫下。
- 拒絕時的結束碼與訊息(答 n)沒定。
- 佐證:
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:53635-53646` `_waive_origin_tty`。
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:45347-45436` `_confirm_tty` 的逾時與第 ② 階。
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48360-48366` 無 vault 時略過治理帳。
- 既有的呼叫核可的流程:安裝腳本與 `lumos update` 沒有呼叫 approve,這點不影響。

## i6 其他讀基準線與錨點的地方沒跟著改,新舊狀態會自相矛盾
severity: minor
blocking: 否——都是提示與狀態文字,不影響判定,但三個月後會誤導接手的人。

- 對應 spec:〈做法〉9。

引句:「宣告檔存在而基準線沒登記它,算名單對不上、回 1」

- 清單:
  - `lumos doctor` 的錨點項在無基準線時永遠印 inactive、「裁判防竄改未啟用」。宣告檔存在時 verify 已回 1,doctor 卻說未啟用,開場提醒也只點名 inactive 與 degraded。file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48098-48100`。
  - 掛鉤擋下後的訊息與記帳文字寫的是「裁判檔(測試程式、掛鉤)跟登記過的版本不一樣」。「有宣告檔、無基準線」這種「沒有登記過」的情況會講錯。file: `/Users/enzo/harness/lumos-risk-paths/scripts/hooks/pre-push:422-432`、`:164`。
  - 小改動閘的「碰到裁判檔」判定讀基準線的條目。宣告檔進基準線後,碰宣告檔的推送會被當成碰裁判檔。這或許是想要的,但 spec 沒提。file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:18287-18304`。
  - `anchor` 子指令的說明文字與指令總表寫的是「測試 runner / 把關 hooks」。file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:107784`、`:106517`。
- 「名單對得上」那一條既有程式只比 `scripts/hooks` 開頭的條目(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48257-48261`)。宣告檔那一支等於新寫一條,不是「既有那條」。實作者要知道這點。

## i7 〈做法〉11 的文件清單不夠
severity: minor
blocking: 否——是文件漂移風險,不影響行為。

- 對應 spec:〈做法〉11。

引句:「寫進 lumos-project-notes 的代碼審與推送那一份、提到裁判檔簽名的自檢與自動跑兩份指令說明」

- 漏列的地方:
  - 使用者面向說明:file: `/Users/enzo/harness/lumos-risk-paths/docs/command-reference.md:146`、`:186`,file: `/Users/enzo/harness/lumos-risk-paths/docs/指令參考.md:146`、`:186`(「沒有開關」那句列了 anchor),file: `/Users/enzo/harness/lumos-risk-paths/ARCHITECTURE.md:176`、`:183`。
  - `anchor` 的描述:file: `/Users/enzo/harness/lumos-risk-paths/skills/lumos-project-notes/reference.md:83`,file: `/Users/enzo/harness/lumos-risk-paths/docs/methodology/圖譜即合約.md:147`(寫的是五個錨點檔)。
  - 風險分級說明:file: `/Users/enzo/harness/lumos-risk-paths/skills/lumos-code-loop/SKILL.md` 的 tier 觸發描述。
  - 同一份 `commands/06-代碼審與推送.md` 裡 `arch_targets` 那一列講「第一段是萬用字元整份不用」,抽成共用函式後與新宣告的「開頭 `**/`」並存,要有並排說明。
  - `lands_in` 列了 `Systems/arch-alignment-lens`,〈做法〉11 卻沒說要寫什麼。實際要寫的是共用規則函式抽出、`arch_targets` 行為不變。
  - `Systems/bound-tests-gate`:靠宣告升 high 後合約測試從只提醒變硬擋,屬於它的行為。〈實務隱患〉提到了,但沒列入同步清單。

## i8 掛鉤固定句改動:沒有別的程式或測試靠原文,但走法與版本錯開沒寫
severity: minor
blocking: 否——不改的話功能仍正確,只是推出後有一段時間講錯原因。

- 對應 spec:〈做法〉8(第四個小點)與 S25。

引句:「改成不講原因的中性句,原因看它下面轉印的 tier 理由。」

- 查證:
  - 「程式碼裡有高風險寫法」整句只出現在 `/Users/enzo/harness/lumos-risk-paths/scripts/hooks/pre-push:607`。沒有測試或別的程式靠它。
  - 逃逸帳認的字串是 `受波及合約的測試沒過` 與 `tier=high 且`(見 `:683-692`),跟這一句無關,不受影響。
  - 放行路徑只轉印含「提醒」等字的行(`:36`、`:714`)。新提醒行開頭是「提醒:」,過得了。
- 沒寫的事:
  - 掛鉤檔與測試總檔都是簽過名的裁判檔。改這兩支要使用者簽 `lumos anchor approve`,這個步驟沒進計劃的實作順序。
  - 掛鉤與 `lumos` 分開複製,消費專案可能出現「新 lumos + 舊掛鉤」。這時靠宣告升 high 仍會印舊的錯句,直到 `lumos update` 換掉掛鉤。

## i9 提醒出口:小結印得出來,但來源範圍、`--json`、早退與重複計算沒定
severity: minor
blocking: 否——主路徑成立,是邊界沒寫。

- 對應 spec:〈做法〉8、S24。

引句:「推送判定(`lumos code-loop check`)的小結照既有提醒行的寫法印同樣幾行;放行與擋下都印。」

引句:「每次分級多一次讀檔與一次列檔名的 git 呼叫;有宣告時再多一次列整棵樹」

- 放行與擋下兩條路:`_cl_say_tail` 兩條路都印,放行時會過掛鉤的轉印樣式,可行。file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:105543-105547`、`:105917-105926`。
- 沒寫清楚的地方:
  - `check` 會跑兩次 `pitfalls`:推送範圍一次,表態用的 merge-base 範圍再一次。提醒該取哪一次沒說。file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:104820-104836`。
  - 帶 `--json` 時 `verdict` 沒有這幾行。既有的 `arch_target` 會進 JSON,宣告沒說這次要不要。
  - 「可信版本讀不懂」「git 讀不出」時句尾要說什麼,只有三種句尾沒覆蓋。
  - 效能寫的是一次列整棵樹。實際一次推送至少算:掛鉤 JSON、high 時的人讀輸出、`check`、`check` 的第二範圍。有宣告時每次都列一次整棵樹(單次上限 60 秒)。
- CI 看得到嗎:CI 的 `code-loop check` 步驟的標準輸出在日誌裡看得到,但沒有人會去讀,不是問題。

## 對自動附加節點的逐條判斷
- `Systems/anchor-integrity`:會碰到。KEY「pre-push 維持 rc0+警示(漸進採用)」要改,d2「baseline 守驗證器」也要補一句資料檔進基準線的取捨。spec 已聲明同次改,但缺 i1 的第一次建立步驟。
- `Systems/pitfalls-code-loop`:跟「分級單一算法、vault-free、`pitfalls` 回傳碼恆 0」不衝突,前提是補 i2 的例外處理。
- `Systems/bound-tests-gate` 的 ★INVARIANT★:不影響。它守的是「對固定席合約綁的測試逐支真跑」,新增的只是更多推送判成 high。
- `Systems/design-loop` 的 ★INVARIANT★:不影響。那是設計審的處置閘第五步,這份計劃的條款都有綁定測試。
- `Systems/slim-install-安裝器` 的 ★INVARIANT★:不影響。它守 CLAUDE.md 注入的位元組保存,這份只動基準線與分級。
- `Systems/hook信任邊界`:不影響。外來檔名印出前過 `_kill_esc(hidden=True, wide=True)`,是既有做法。
- 其餘幾篇節點只列名、未展開:未發現衝突。

## 總結
最嚴重的等級:major;blocking 共 2 條(i1、i2),其餘 7 條為 minor、blocking 否。
