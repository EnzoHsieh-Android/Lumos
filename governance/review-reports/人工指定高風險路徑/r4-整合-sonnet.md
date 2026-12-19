severity: major

## i1 CI 在功能分支沒有本機主線,「讀分岔點那一版」在 CI 變成「讀上一次推送的頂端」,本機放行的推送會在 CI 變紅
severity: major
blocking: 是 照字面實作後,本機推送閘與 CI 的後盾閘會對同一次推送給出不同分級,功能分支的第二次推送會被 CI 擋下。
- spec 段落:〈做法〉2 讀哪一版、〈實務隱患〉主線不叫 main 或 master 的專案
引句:「本機沒有主線(no-mainline):讀起點,跟既有宣告的預設一樣。」
- 設計靠 `_trusted_decl_ref` 回的原因碼分支。`_lens_trusted_ref` 找主線時只認本機的 `main@{upstream}`、`master@{upstream}`、`main`、`master`,不認 `origin/main`。
- CI 的 `code-loop gate` 步驟只在 push 事件跑。推功能分支時,checkout 只留下該分支與 `origin/*` 遠端追蹤分支,沒有本機 `main`。
- 補本機 main 的步驟只在 `pull_request` 事件才有。note-shape 那一步雖然會補,但排在 code-loop gate 之後。
- 所以 CI 裡原因碼是 no-mainline,設計規定「讀起點」,起點就是 `BEFORE`,也就是這個分支上一次推送的頂端,不是跟主線的分岔點。
- 情境 A,CI 比本機嚴:第一次推送新增 `.lumos/risk-paths.json`,那次是 high,也有留痕。第二次推送只改清單命中的檔。
  - 本機掛鉤有本機 main,讀分岔點那一版,沒有清單,判 standard,不要求留痕。
  - CI 讀 `BEFORE` 那版,已經有清單,命中就判 high。新提交沒有 high 留痕,所以 `code-loop check` 回 rc1,CI 紅。
  - 這正是設計要避免的「被審分支自己改清單當場生效」,而且只在 CI 發生。
- 情境 B,CI 比本機鬆:分支第一次推送拿掉清單,第二次推送改敏感檔。本機讀分岔點,清單還在,判 high。CI 讀 `BEFORE`,清單已拿掉,判 standard。設計用來防「分兩次推送先拿掉清單再改程式」的做法,在 CI 這一層失效。
- 設計只把 no-mainline 講成「主線不叫 main 或 master」的專案才有的特例。它沒發現預設的 CI 設定下,所有功能分支的非首推推送都落在這條分支。
- 驗收條款 S30 只測本機沒有 main 與 master、而且起點版有宣告的情形,沒有任何一條驗 CI 與本機同判。
- 佐證:
  - `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:86199`(`_mainline_ref` 的候選清單)
  - `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79676`(`_lens_trusted_ref`)
  - `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79699`(`_trusted_decl_ref` 的 no-mainline 讀起點)
  - `/Users/enzo/harness/lumos-risk-paths/.github/workflows/ci.yml:394`(只有 pull_request 才補本機 main)
  - `/Users/enzo/harness/lumos-risk-paths/.github/workflows/ci.yml:412`(code-loop gate 在補 main 的 note-shape 步驟之前)
  - `/Users/enzo/harness/lumos-risk-paths/.github/workflows/ci.yml:426`

## i2 改掛鉤那一句時,既有的讀原文測試釘著相鄰那行,設計沒列進要同步的測試
severity: minor
blocking: 否 只要保留相鄰那行就不會壞,但設計沒寫,實作者替換兩行就會紅。
- spec 段落:〈做法〉8 掛鉤的固定句、〈做法〉12
引句:「改成不講原因的中性句,原因看它下面轉印的 tier 理由。」
- `t_prepush_block_range_callers` 用正規式釘住 `echo "命中的地方列在下面:"` 後面緊接著 `pitfalls --diff "$_brange"` 那一行。
- 如果實作者把掛鉤第 607、608 兩行一起改寫成一句中性句,例如只剩「請看下面列的理由」,這個既有測試會紅。
- 設計只提到簽名,沒提到這個讀原文的測試,也沒說要保留第 608 行。
- 佐證:
  - `/Users/enzo/harness/lumos-risk-paths/scripts/test_lumos.py:33657`
  - `/Users/enzo/harness/lumos-risk-paths/scripts/hooks/pre-push:607`

## i3 〈不做〉說審查席看得到 tier 理由,但派工鏡頭和審查材料都不帶 tier 理由
severity: minor
blocking: 否 不影響擋不擋,只是靠宣告升 high 時審查席不知道為什麼要特別審哪一塊。
- spec 段落:〈不做〉
引句:「派工鏡頭不另附敏感路徑段;審查席從 tier 理由看得到。」
- `tier_reason` 只出現在 `pitfalls --diff` 的 JSON 與人讀輸出,由編排者看到。
- `cmd_dispatch_lens` 沒有任何 tier 或理由輸出,審查席拿到的是凍結 patch 加鏡頭。
- 靠宣告升 high 的改動往往沒有任何風險型樣,審查席看不到「這是敏感區」的訊號。
- 同一個缺口還影響 CI 的 `code-loop gate`。它只印「tier=high 且無留痕」,不印原因,所以 CI 紅時看不出是清單造成的。
- 佐證:`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:87768`(`cmd_dispatch_lens`,區間內搜尋 tier 與 pitfalls 只有 JSON 跳脫那一處)

## i4 lands_in 沒列 bound-tests-gate,但〈做法〉11 要寫進它
severity: minor
blocking: 否 只是計劃與落點不一致,收尾時會被「每支檔有家」或 lands_in 檢查唸。
- spec 段落:開頭 lands_in 與〈做法〉11
引句:「[[Systems/bound-tests-gate]](多一種會升 high 的情形)。」
- 計劃開頭 `lands_in` 只列 `pitfalls-code-loop` 與 `arch-alignment-lens`。
- 〈做法〉11 另要把說明寫進 `bound-tests-gate`。它同時是 `scripts/hooks/pre-push` 的家之一,改掛鉤那句固定句時也得寫進那裡。
- 佐證:`/Users/enzo/harness/lumos-risk-paths/docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md` 的 about_code 列了 `scripts/hooks/pre-push`

## 已查過、無發現
- **分級消費者沒有另算分級的:**
  - `_pitfall_tier` 只有 `_pitfall_diff_collect` 的兩個回傳點在呼叫(`scripts/lumos:81877`、`:81946`)。
  - `code-loop check`、`code-loop pass` 的機械檢查和 `pass` 的 `_codeloop_pass_mech` 都是子程序跑 `pitfalls --diff --no-lint --json` 取 tier。
  - `loop next` 的分級是人傳 `--tier`,不是推導的。
  - `loop capture-counts` 只用 claims。派工鏡頭不讀 tier。
  - 表態那道另跑的 `pitfalls`(分岔點範圍)只拿來取適用題,tier 仍用推送範圍。
- **改清單的留痕檢查成立:**
  - high 時 passed 紀錄要求迴圈定錨分級為 high(`_codeloop_record_tier_ok`)。
  - skipped 紀錄照舊算數,而且要帶 `--note`。
  - `.lumos/risk-paths.json` 不在 `_BOOKKEEPING_FILES`,也不在 `_BOOKKEEPING_DIRS`。
  - `_is_code_file` 不收 json,所以只要升級判斷排在「沒有程式檔判 light」之前就不會被搶先判輕量。條款 S40 綁了「只改清單」這一組。
- **JSON 新欄 `risk_paths`、`hits`、`list_changed`、`hits_total`:** 與既有欄位名沒有撞。掛鉤的 `grep '"tier": *"high"'` 等判斷,檔名裡的引號經 JSON 跳脫後無法偽造。
- **新舊版本交錯:** 新掛鉤配舊主程式,是中性句加舊的 tier 理由,沒有壞。舊掛鉤配新主程式,是印舊固定句,設計已講明。
- **「起點提交本機沒有就走不到」的說法成立:** 差異命令失敗時 `_pitfall_diff_collect` 回 None,`pitfalls` 回 2,`code-loop check` 走 fail-open。
- **掛鉤對 `pitfalls` 的呼叫:** 掛鉤確實三處丟掉標準錯誤(掛鉤第 597、609、756 行)。
- **本分支 CI 沒有 pitfalls 輸出的消費者:** 只讀 `suite`。
