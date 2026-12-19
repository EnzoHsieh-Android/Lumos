severity: major

## c1 沒有基準線的消費專案一寫宣告檔,就被拖進「掛鉤資料夾多檔」檢查,而且核可修不掉
severity: major
blocking: 是 專案一旦寫了清單,推送前掛鉤的簽名檢查就永遠回 1,核可也解不開,這是互相卡死的順序。
- spec 段落:做法 9(「沒有基準線檔的專案…沒有基準線但有宣告檔時回 1 並請人先核可」)
引句:「沒有基準線但有宣告檔時回 1 並請人先核可——寫了敏感路徑清單就等於開始用簽名。」
- 輸入:消費專案(不是工具鏈 repo),沒有基準線檔,`scripts/hooks/` 底下有專案自己的檔(例如 `my-own.sh`)。程式碼註解明說這種情形存在(`_VENDORED_TREE_FILES` 上方的 2026-09-10 說明)。
- 照字面:使用者寫宣告檔後 `anchor verify` 回 1,他只能照指示跑 `anchor approve`。消費專案的 `_anchor_files_for` 只回「會裝進去的那幾支」,自己的檔不會登記。
- 核可之後的 verify:基準線檔存在了,於是第一次走到「`scripts/hooks` 底下多了 N 支沒登記的檔」這一段,回 1。
- 這個回 1 沒有出路:`approve` 不會把使用者自己的檔登記進去,訊息又叫人改 `scripts/lumos` 裡的 `ANCHOR_FILES`。
- 推送前掛鉤的 `anchor verify` 不可跳過,所以這個專案再也推不出去。
- 設計只講「沒有基準線時回 0 的那一處改成回 1」,沒提這個副作用。
- 我在臨時 repo 實測過:只有 `scripts/hooks/my-own.sh`,`approve` 寫出 0 個錨點的基準線,`verify` 隨即印「多了 1 支沒登記的檔」並回 1。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48276`(`_listed` 與 `_present` 的差集檢查)
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:45745`(消費專案的 `_anchor_files_for` 只取 `_VENDORED_ALL` 交集)
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48236`(沒有基準線就直接回 0,多檔檢查不會跑)

## c2 驗收條款 S26 與「no-commit」分支在實際入口造不出來
severity: major
blocking: 是 條款的輸入造不出來,而且做法 2 為它加的檢查是死碼。
- spec 段落:做法 2、做法 5 第三條、S26 與預期值表 S26
引句:「當範圍起點那個提交在本機不存在、範圍終點有宣告檔,不管本機有沒有主線,分級都應是 high 並講讀不到那一版,原因碼是 no-commit;不應當成沒有宣告。」
- 輸入:範圍寫成 `<本機沒有的提交編號>..HEAD`。
- 照字面:分級只在 `_pitfall_diff_collect` 裡算,它一開頭就跑 `git diff <範圍>`。起點物件不存在時 git 直接失敗,印「擋下:git 算不出…」並回 None,`pitfalls` 回 2,不產生 JSON,也沒有 `tier` 或 `risk_paths.why`。
- 我實測過:`pitfalls --diff 1111…1111..HEAD --no-lint --json` 回 rc=2。
- 三點寫法 `A...B` 和單一版本同樣在 git diff 那一步就失敗。
- 結果:S26 兩組(有主線、沒主線)都得不到「tier high、why 是 no-commit」。`_git_commit_exists` 那一步、第 5 點的「要讀的提交本機沒有」、`why` 的 no-commit 值,從 `pitfalls` 這個入口都走不到。
- 設計的理由(物件不存在時既有讀法回「那版沒有檔」會無聲漏審)在這個入口也不成立,因為 git diff 先失敗,推送前掛鉤因此放行。
- 要不要保留這一分支,要先說清楚是哪一條呼叫路徑能走到它。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81754`(git diff 失敗就回 None)
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81985`(`_pitfall_diff_mode` 對 None 回 2)
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81877`(`_pitfall_tier` 只在 collect 內被呼叫)

## c3 讀宣告檔本身 git 失敗(state=git-failed)時,做法 5 沒給處置
severity: minor
blocking: 否 只在 git 逾時之類的雙重失敗才碰到,但「該升沒升」的方向有洞。
- spec 段落:做法 5、做法 10
引句:「要讀的那一版沒有宣告檔:當成沒宣告,不升、不出聲;專案別的設定檔壞掉不影響。」
- 做法 10 說 `state` 沿用四個值,其中有 git-failed。做法 5 的三條只覆蓋「沒有檔」「讀不懂」,以及「沒有共同祖先、git 讀不出、提交本機沒有」這三個分岔點原因碼。
- 輸入:分岔點算得出來,但 `git show` 或 `cat-file -e` 讀宣告檔逾時,`_lumos_config_at_ref` 回 `git-failed`。
- 照字面:這種狀態要升、要不升、還是改看終點,都沒寫。若改看終點再失敗,更沒寫。實作者很可能把它和 missing 同樣當「沒宣告、不出聲」,於是專案有清單也不升級。
- 設計自己的原則是「有但找不到就當成改到」。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79658`(`there is None` 回 git-failed)

## c4 殘留與風險型樣同時命中時的既有理由句,可能被「三種理由用分號串起來」改掉
severity: minor
blocking: 否 條款 S16 會抓到,但設計沒說怎麼保住原字串。
- spec 段落:做法 4、S16
引句:「`_pitfall_tier` 改成先收齊殘留、敏感路徑、風險型樣三種理由再一起回,任一種有就是 high,理由用分號串起來」
- 現行程式在殘留命中又有 claims 時,理由句是「…殘留理由;另命中風險型樣或新告警」,措辭是「另命中」。
- 照字面「三種一起串」會寫成「…;命中風險型樣或新告警」。沒有宣告檔的專案,`tier_reason` 的位元組就變了。
- S16 要求「既有欄位的值跟改之前相同」,條款與做法在這裡對不上。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81252`

## c5 判定丟例外時只看工作目錄有沒有宣告檔,「刪掉宣告檔又改程式」會同時躲掉
severity: minor
blocking: 否 這是雙重條件才發生,屬刻意偽造的邊界。
- spec 段落:做法 4
引句:「工作目錄有宣告檔就升 high,理由句說敏感路徑判定出錯、當成改到;沒有宣告檔就照沒宣告走」
- 輸入:主線版有清單,分支刪掉工作目錄的宣告檔並改清單內的檔,同時判定函式因某個沒預料到的例外而失敗。
- 照字面:工作目錄沒有宣告檔,所以「照沒宣告走」,分級是 standard。實際上主線版有清單,這次該升 high。
- 另外,「宣告檔存在=一般檔案」的措辭(做法 1)和 S31、S34 要求符號連結也算存在而讀不懂,字面互相衝突,實作時需要先釐清。

## 已查過、無發現
- `_arch_legacy_at`、`_lumos_config_at_ref`、`_json_at_ref`:嚴格 UTF-8、容許 BOM、四態、頂層非物件算讀不懂,和做法 1 描述一致。
- `_lens_trusted_ref` 的原因碼(no-base、no-mainline、no-common-ancestor、git-failed)、`_trusted_decl_ref` 在空樹與沒有主線時只回版本和空說明、`_diff_range_ends` 對單一版本也回起點,都和做法 2 一致。
- `_BOOKKEEPING_FILES` 含 `governance/anchor-baseline.json`,`_BOOKKEEPING_DIRS` 含 `governance/review-reports/`,和做法 5 一致。
- `_residual_tier_hits` 的 `git diff --name-only -z --no-renames`:刪除與改名新舊路徑都列出,失敗回 None,可以抽成共用函式。
- `_glob_first_match` 與 `_cochange_excluded` 的語意(星號跨斜線、開頭 `**/` 去掉再試)和 S28 的前兩組一致,例如 `**/Payments/**` 命中 `mod/a/Payments/X.cs`。
- `_kill_esc(hidden=True, wide=True)` 存在,輸出小寫 `\u202e` 寫法,符合 S15、S38;`risk_paths` 欄的跳脫在 JSON 裡不會被掛鉤的 `"tier": *"high"` grep 誤抓。
- 做法 2 的判斷順序:有分岔點、沒有主線、空樹、沒有共同祖先、淺層、列不出檔名,走一遍後沒有互相矛盾。
- 做法 5 的排除簿記規則,和 S27 三組一致。
- 拆掉提醒之後,做法 6、7、8 的殘留文字沒有再引用已拆掉的東西;條款與預期值表的交叉引用也一致。
- 做法 9 其他情形的簽名順序:第一次建立清單(沒有基準線,不含 c1 那一種)、改清單、刪清單、基準線未提交,都走得通,S14、S18、S34、S35 的預期值都推得出來。
