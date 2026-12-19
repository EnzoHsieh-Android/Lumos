severity: major

## i1 提醒行走標準錯誤,但推送路上沒人轉印
severity: major
blocking: 是,做了照寫的版本,S11、S12、S22 的提醒在真正推送時一行都看不到,「寫錯路徑看得見」和「沒宣告的專案至少看得到一句」兩個目的落空。

spec 〈做法〉6、7:提醒印到標準錯誤,並說推送前掛鉤會轉印。
引句:「印一行以「提醒:」開頭的字到標準錯誤(推送前掛鉤會轉印)並放進 JSON 輸出」
file: `scripts/hooks/pre-push:597` 掛鉤取分級是 `pitfalls --diff ... --no-lint --json ... 2>/dev/null`,標準錯誤直接丟掉。
file: `scripts/hooks/pre-push:609` 和 `scripts/hooks/pre-push:756` 另外兩處人讀版 pitfalls 也是 `2>/dev/null`,而且 609 那一處只在 tier 是 high 時才跑。
file: `scripts/lumos:104670` `code-loop check` 用子程序跑 pitfalls 並 `capture_output=True`,只在失敗時取 stderr 前 120 字。
- 結果:standard 推送(S12、S22)和死樣式(S11)的提醒只有手動跑 `lumos pitfalls` 才看得到。
- 樣式寫成 `src/Payments/`(沒有 `**`)這種常見寫法時,清單等於空轉,推送路上也沒有提醒。
- 要接上就得改掛鉤、補輸出路徑與測試,spec 沒列。
- 現有 `_sq_cfg["warnings"]` 的「提醒:」也有同樣問題,這是既有的坑。

## i2 功能分支與主線推送讀到不同版本的宣告,合併後主線 CI 可能紅
severity: major
blocking: 是,「宣告後來才進主線」是正常時序,沒處理會讓合併後主線在沒有任何事先警告的情況下變紅。⚠ 主線推送時 `code-loop check` 怎麼認合進來那一側的留痕,我沒逐行追完。

spec 〈做法〉2、〈實務隱患〉只講「被審分支自己新增的清單不生效」,沒講反向時序:分支開出來之後,主線才合進宣告檔。
引句:「宣告合進主線前不生效:專案第一次加清單的那個分支自己不受它管。」
file: `scripts/lumos:79676` `_lens_trusted_ref` 取起點與主線的分岔點。分支還沒合主線時,推分支讀到的是沒有宣告的舊版,分級是 standard,代碼審 pass 也是 standard 定錨。
file: `.github/workflows/ci.yml:426` 推 main 後 CI 對 `BEFORE..SHA` 跑 `code-loop check`。BEFORE 是舊主線頂端,它在主線上,宣告就讀它自己那一版,已經有宣告。
- 合併進來的 Payments 改動變 high,而留痕定錨是 standard,CI 紅。
- spec 的回退節、實務隱患沒有這個情境,也沒有測試條款,S4、S5 只涵蓋「分支自己改清單」。

## i3 「推送前與 CI 都擋」對消費專案不成立,而且簽名訊息與簽名範圍沒交代
severity: minor
blocking: 否,不影響分級對不對,但實作者會照著做出一個只在工具鏈自己的 repo 才有後盾的簽名檢查。

引句:「這樣這支檔新增、改內容、刪除,推送前與 CI 都擋下,要 `lumos anchor approve --note` 才過。」
file: `.github/workflows/ci.yml:507` 只有工具鏈自己的 workflow 跑 `anchor verify`。
file: `scripts/install-graph-toolchain.sh:1` 安裝腳本沒有任何與 workflows 或 anchor 相關的內容,`scripts/templates` 也沒有給消費專案的 CI 範本。我沒找到消費專案的 CI 有 anchor verify,`--no-verify` 繞過後沒有後盾。
file: `scripts/hooks/pre-push:424` 擋下時印的是「負責把關的檔案(測試程式、hook 腳本)跟登記過的版本不一樣」,新增宣告檔時這段話是錯的,spec 只改了 `lumos anchor verify` 自己的訊息。
file: `scripts/lumos:48312` 逐條印 `m['expected'][:16]`。「宣告檔存在但基準線沒登記」要是塞進 mismatches,expected 沒有雜湊會直接例外,spec 沒指定這種情形的資料形狀。
file: `scripts/lumos:48325` `cmd_anchor_approve` 一次重算並寫回全部錨點。簽宣告檔等於同時簽全部掛鉤,簽的人看不出掛鉤有沒有被動過。

## i4 說明與筆記同步範圍漏了錨點那一側
severity: minor
blocking: 否,說明會過期但不會做出壞系統。

spec 〈做法〉10 只列 lumos-project-notes 的代碼審與推送指令說明和 `[[Systems/pitfalls-code-loop]]`。
引句:「寫進 lumos-project-notes 的代碼審與推送那一份指令說明與 [[Systems/pitfalls-code-loop]];問題單改成已修並指到這裡。」
file: `docs/lumos-toolchain-knowledge/Systems/anchor-integrity.md:36` d2 記「baseline 守驗證器」「錨點集合固定列舉」,TEST 行記「無 baseline 警示」,加了動態的專案資料檔和「有宣告檔就不能無基準線」之後,這幾句不再成立。
file: `skills/lumos-project-notes/commands/04-自檢與健康.md:27` 把 anchor verify 寫成「測試檔/hook 有沒有被動過」。
file: `skills/lumos-project-notes/commands/08-自動跑的.md:7` 寫 pre-push 的 anchor verify。
- 這份的 `lands_in` 只有 `Systems/pitfalls-code-loop`,安裝與錨點這一側的家沒掛。
- 〈做法〉8 改的 `_anchor_files_for` 和驗證在 `scripts/lumos`,錨點的家是 anchor-integrity。

## i5 「改清單要人簽」只剩一個沒有人工把關的指令
severity: minor
blocking: 否,不影響程式行為。但〈白話〉寫「兩件照裁定」,實際上「人」這一半沒有機制,偏離應該講清楚。

引句:「「讀主線分岔點那一版」「改清單要人簽」兩件照裁定。」
file: `scripts/lumos:48325` `cmd_anchor_approve` 只要求 `--note` 非空,沒有人工確認。我查了 `scripts/hooks/claude/bypass-ask-hook.py`,沒有針對 anchor approve 的規則。
- 裁定原文(`docs/lumos-toolchain-knowledge/Projects/Android流程與搶票功能_調研.md` 的裁定段)是「改到這個鍵的提交要人簽核」,是單一鍵的人簽。
- 這份改成整支檔、整份基準線一次簽,而且 AI 自己跑指令就能過。
- 〈不做〉已寫不防刻意偽造,但「人」沒有執行機制這件事沒寫進偏離說明。

## i6 提醒與 risk_paths 放在共用的收集函式裡,會漏進別的呼叫端
severity: minor
blocking: 否,輸出多出雜訊,不影響分級。

spec 〈做法〉9 只說 JSON 多一欄,沒說加在哪裡。
引句:「`lumos pitfalls --diff --json` 多一欄 `risk_paths`(物件)」
file: `scripts/lumos:81744` `_pitfall_diff_collect` 有兩個回傳 dict(`scripts/lumos:81880` 與 `scripts/lumos:81949`),要兩處都加欄位。
file: `scripts/lumos:81744` 這支函式還被 `scripts/lumos:26353` 和 `scripts/lumos:82543` 以及 `_evidence_pitfalls_source` 這類呼叫端使用,既有的「提醒:」也是在它裡面印到 stderr。
- 提醒若放在收集函式裡,這些呼叫端的輸出會多出提醒行,既有的輸出比對測試可能因此紅。
- 這幾條呼叫路徑 spec 沒列,S16 只比 `pitfalls --diff --json` 一條。

## 其他節
已讀,無發現:〈白話〉〈量測〉、〈現況〉對函式與常數的描述(`_lens_trusted_ref`、`_lumos_config_at_ref`、`_residual_tree_paths`、`_glob_first_match`、`_kill_esc`、`PITFALL_CLASSES` 的 payment 類都存在且行為如所述)、〈不做〉〈驗收條款〉〈預期值表〉。

〈回退〉的 `code-loop skip --note` 路徑走得通,`skills/lumos-project-notes/commands/06-代碼審與推送.md` 有這條指令。其餘三條回退路徑與 i2 的時序問題無關,沒有發現。

圖譜鏡頭節點:
- `Systems/pitfalls-code-loop`:不破壞它宣稱的行為,理由是 spec 改的是它「殘留最先判」那條的提早回傳,而 spec 已明講改成收齊三種理由、且 S10 有測試。
- `Systems/design-loop`、`Systems/bound-tests-gate`、`Systems/guard-kill`、`Systems/lumos-cli-lifecycle`:列的合約(處置閘第五步、合約測試逐支真跑、guard kill 的 rc 與 JSON 純度、re-inject 保留 sentinel 之外內容)都不碰分級輸出與錨點清單,不影響。

最嚴重:重大,blocking 共 2 條。
