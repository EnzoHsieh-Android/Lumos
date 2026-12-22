severity: major

### F1 RETIRE-IF 與〈回退〉指向不存在的東西,沒人能執行
severity: major
blocking: 是,撤除條件與回退步驟都依賴一份不存在的計劃與一個不存在的範本,出事故時沒有人能照做。
引句:「而且專案支援的最低版本已經是那一版(範本寫的版本下限到了),這段還原就可以拿掉」

問題:
- RETIRE-IF 第一半要看「範本寫的版本下限」。工具鏈裡沒有 SwiftLint 範本:`configs/` 只有 `ast-grep`、`detekt` 兩個資料夾,`scripts/lumos` 裡的 swiftlint 字樣只有 `scripts/lumos:43554` 的一行提示文字和 `scripts/lumos:54941` 的設定檔名清單。圖譜也沒有「版本下限」這個欄位。條件指的東西不存在,doctor 與 REVISIT 都機械判不了,等於沒有撤除條件。
- 〈回退〉要求「還原前先把那些專案的 SwiftLint 宣告拿掉」,並說「那份計劃的〈回退〉要寫回這一句」。那份「iOS 第 1 層第一塊」計劃沒有節點:`docs/lumos-toolchain-knowledge/Projects/` 只有 `iOS與Node後端補棧_計劃.md`,全 repo 只有這份計劃與已作廢的 `Projects/新增告警閘在快照根執行檢查_計劃.md:33`、`:110` 提到「第一塊」。
- 工具鏈也沒辦法知道「哪些專案」。宣告檔 `.lumos/lint-project.json` 在各消費專案自己的 repo 裡,工具鏈沒有登記簿。「寫回這一句」沒有 REVISIT、`[retire:when-file:…]` 或 `lands_in` 綁住,承接方沒人認領,等於散文承諾。

建議:
- RETIRE-IF 改成機器式條件。例如 `when-test:` 綁一支「用真 SwiftLint 版本跑出少斜線寫法」的探針;或寫成「問題單出現一筆還原錯的真實案例」(後半已寫,保留即可)。刪掉指向範本的前半。
- 〈回退〉改成工具鏈這邊做得到的動作。例如還原提交的訊息要求同時在 `Systems/pitfalls-lint-adapter` 留一行警語,或新開一篇接手計劃節點並把這一句寫進去。或者明說「目前沒有消費專案依賴,等 iOS 那塊開計劃時才綁定」,並加 `REVISIT:[when-file:…][by:…]`。

### F2 計劃只同步一篇筆記,另有四處說法會在實作後過時或與計劃矛盾
severity: major
blocking: 是,讀者照這些文件會把 SwiftLint 接成逐檔宣告、並相信「uri 是絕對路徑」,與這份計劃自己的〈不做〉及實測矛盾。
引句:「文件:[[Systems/pitfalls-lint-adapter]] 加一行事故紀錄(症狀、根因、守它的測試),並在講檔名還原的地方補上第三種寫法。」

問題與證據:
- `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:22` 的 `KEY:uri 正規化` 寫「僅 isabs 才 os.path.relpath(repo_root)(相對 uri 直用,避免 ../.. 誤 drop)」。實作後這句變成錯的,因為相對 uri 在開頭對上樹時會被還原。
- 同檔 `:150` 寫「這條補在共用層,所有回報絕對路徑的工具都受益」,只講絕對路徑,沒有第三種寫法。計劃說要補,但沒點名這兩行,可能只補一處。
- `Projects/iOS與Node後端補棧_計劃.md:65` 寫「SwiftLint SARIF 兩個已知小坑(uri 絕對路徑、startColumn 型別)」。這份計劃的實測是少斜線的偽相對路徑,不是絕對路徑,講法衝突。
- `Systems/linter精選目錄.md:270` 與 `skills/swift-idioms/SKILL.md:173` 仍教人把 `swiftlint --reporter sarif --output <檔>` 登進 `.lumos/lint.json`(逐檔宣告)。計劃〈不做〉卻說設定檔含相對專案根路徑的工具「改用整專案宣告」,又把改文件推給不存在的「第一塊」(見 F1)。在那之前,兩份文件會一直教出與計劃相反的接法。
- `lands_in` 只寫 `Systems/pitfalls-lint-adapter` 是夠的。該筆記 `about_code` 是 `scripts/lumos`,`_lint_rel_to_root` 就在 `scripts/lumos:54287`。需要擴的是「同步清單」,不是落點。

建議:
- 範圍 4 改成點名要動的行:adapter 的 KEY 行(`:22`)與 `:150`;`iOS與Node後端補棧_計劃.md:65` 加一句「實測是少斜線寫法,見本計劃」。
- `linter精選目錄` 與 `swift-idioms` 至少各加一句指針:「SwiftLint 的設定檔若用相對路徑,逐檔宣告有已知限制,見〈閘認回少了開頭斜線的檔案位置_計劃〉」。
- 或把這四處列進 REVISIT,綁到 iOS 那一塊真的開計劃時。

### F3 〈不做〉指向一篇不存在的「另一篇問題單」
severity: minor
blocking: 否,只是懸空參照,不影響行為。
引句:「不處理檔名含百分號被多解一次碼(另一篇問題單)。」

問題:`docs/lumos-toolchain-knowledge/Issues/` 底下沒有任何檔提到百分號或多解一次碼(grep 百分號、unquote、多解皆無)。只有 `Projects/CSharp檢查閘真的擋_計劃.md:156` 一句「不處理」,而且講的是 MSBuild 解 `%41`,與這裡 `urllib.parse.unquote` 在 `scripts/lumos:54296` 的多解不是同一件事。已作廢計劃 `Projects/新增告警閘在快照根執行檢查_計劃.md:108` 也是同一句空參照。
建議:開一篇 Issue 並用 `[[Issues/…]]` 連上,或把「另一篇問題單」改成明說「目前沒有問題單」。

### F4 〈實務隱患〉列舉的下游漏了風險掃描、冒煙、自寫規則檢查,「各個入口」也沒對到
severity: minor
blocking: 否,這些路徑的行為變化方向是變正確,且風險分級有 `_push_gate_covers` 擋著,不會誤擋。
引句:「只改檔名還原那一支函式,逐檔檢查、整專案檢查、各個入口一起受益」

問題:`_lint_rel_to_root` 只有四個直接使用處(`scripts/lumos:54385`、`:55605`、`:82367`,以及函式本身)。但 `_lint_sarif_claims` 又被三處走過:
- `_lint_run_and_parse` 的四個呼叫端:`scripts/lumos:53484`(`lint-check --smoke`)、`:53977`(`rule-check`)、`:81999`(`pitfalls --diff` 風險掃描)、`:55919`(新增告警閘)。
- 整專案路徑 `:55660`。
- 另有 `:82426`(dotnet 報告)。

計劃只講了整專案、涵蓋清單、dotnet 報告、建置紀錄。風險掃描在 `:82018` 用 `c["file"] in added` 過濾,以前少斜線的告警在這裡被整批丟掉,實作後會被認回。但 `:82040` 把「推送閘接得住的宣告」排除在分級之外,所以 `{LINT_FILES}` 宣告不會因此拉高 tier,只影響沒帶檔案佔位符的宣告和 manifest 輸出。S3 三個入口也沒有回合結束檢查(工作樹模式)的測試。這句話不算錯,但〈實務隱患〉該把這條路與它的行為變化寫進去。

建議:〈實務隱患〉補一行「風險掃描與 `rule-check`、`--smoke` 也走 `_lint_run_and_parse`:少斜線的告警會被認回、進入 manifest;分級因 `_push_gate_covers` 不受影響」。

### 驗過成立
- 計劃說「建置紀錄逐行解析只在絕對路徑時呼叫這支函式」成立:`scripts/lumos:82367` 有 `if os.path.isabs(path)` 才呼叫,碰不到新分支。
- 計劃說「既有的換成真實路徑再算一次備援只在絕對路徑才啟動」成立:`scripts/lumos:54297` 到 `:54302` 的 `if os.path.isabs(loc)` 把備援包在裡面,相對路徑走 `else: rel = loc`。
- 涵蓋清單 `_lint_project_covered`(`scripts/lumos:55605`)用 `uri=False`、樹是整專案暫存樹,與計劃描述一致。
- 放行指紋不受影響:`_lint_new_key` 的指紋含 `f`(檔名,`scripts/lumos:55073`),而少斜線的檔名帶每次不同的暫存資料夾名,舊放行本來就不可能命中第二次。放行只靠 `key` 比對,沒有另一個以檔名當鍵的存放處。
- 治理帳寫入(`scripts/lumos:53811`、`:103461`、`:104795`)只帶截斷後的備註或指紋,沒有以檔名為鍵的資料需要搬。「沒有帳要補」成立。我沒有找到其他以檔名當鍵、在跨次執行中讀回的基準檔或回放判定檔。
- 計劃說的 `_LINT_TREE_PREFIX_CACHE`(`scripts/lumos:54310`)存在,只算字面與真實兩種、只給 `_lint_sarif_text` 用,計劃說另開一份快取的理由成立。
- 路徑字首剝除(`scripts/lumos:54494` 到 `:54498`)接在 `_lint_sarif_claims` 之後。少斜線的位置還原成 `.lumos/lintbase-xxx/head/a.py` 後,既有剝前綴仍能剝成專案相對路徑,與 S3 的預期一致。
- 計劃說的家:`Systems/pitfalls-lint-adapter` 的 `about_code` 是 `scripts/lumos`,`_lint_rel_to_root` 在這支檔裡,落點正確。`Projects/CSharp檢查閘真的擋_計劃.md:108` 的「符號連結照既有真實路徑退回處理」與這份計劃不矛盾。
- 五支測試名(`t_lint_rel_to_root_slashless_abs`、`t_lint_rel_to_root_keeps_real_relative`、`t_lint_rel_to_root_no_fs_per_result`、`t_lint_new_slashless_locations_same_verdict`、`t_lint_project_slashless_locations_not_new`)都在 `scripts/test_lumos.py:141025` 到 `:141154`。前三支的內容與 S1、S2、S5 條款對得上;後兩支(S3、S4)我只確認函式存在,沒有讀內容。
- 〈依據來源〉列 4 的出處(前一份計劃設計審的 r1 席位報告)我按紀律沒有讀,所以沒有核對。
- 兩個網址依指示未再查。

總結:最高等級 major,blocking 共 2 條
