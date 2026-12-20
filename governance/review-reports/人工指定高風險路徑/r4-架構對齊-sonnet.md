severity: minor

## 四問

1. **讀獨立宣告檔:大致對得上,新寫的那段有一部分既有函式做得到。**
   - 既有讀法:`_arch_legacy_at`(`scripts/lumos:79732`)只收「版本」參數,底下走 `_lumos_config_at_ref`(`:79649`,嚴格 UTF-8,四態 ok/missing/unreadable/git-failed)。`_json_at_ref`(`:86781`)只收有 `git show` 內容的物件,不分檔案種類,也不看大小。
   - 設計說符號連結要判讀不懂、大小要預檢。這兩件既有函式確實做不到,所以種類與大小的預檢是真的新寫,理由成立。
   - 既有的 `_residual_blob_at`(`:81262`)已經是「`git show --no-textconv`、失敗再用 `ls-tree` 分辨 missing 與 unreadable」。`_residual_index_read_at`(`:81285`)已經有「版本給 None 就讀工作目錄」的形狀,設計也明說借這個參數形狀。
   - 設計讀版本卻另走 `ls-tree`、`cat-file -s`、`_lumos_config_at_ref` 這條路。成功時是三到四次 git 呼叫,失敗時再加 `cat-file -e`。
   - 狀態字沿用 config 那族的 `unreadable`(內容壞)。`_residual_index_read_at` 的 `unreadable` 卻是 git 讀不出,`bad` 才是內容壞。專案裡本來就有兩套同名不同義的狀態字,設計選 config 族,不算新增,但讀者要知道。

2. **可信版本:加選填參數是最小的加法,但「說明文字常數」那一半多餘。**
   - 現有呼叫端全是 `_trusted_decl_ref`:`:49619`、`:80022`、`:81862`、`:88044`、`:89615`、`:95945`、`:96075`。`_lens_trusted_ref` 只被 `_trusted_decl_ref`(`:79704`)呼叫,沒有任何呼叫端直呼底層。
   - 設計不直呼底層、改在包裝層加選填參數,不會跟既有呼叫端形成兩種做法。
   - 但設計同時要「補一份敏感路徑用的說明文字常數」和「照原因碼分支、自己寫理由句」。兩者並行,常數會沒人用(見 a1)。
   - `no_mainline_reads_base=True` 時,現有程式直接回 `(base, None)`(`:79707`),原因碼在這裡被吞掉。開了新參數後,這一格必須回 `"no-mainline"`,設計沒講到。

3. **分級:餵法跟既有形狀不同,但有成立的理由;抽共用函式的行為應不變。**
   - 現況:`_pitfall_tier`(`:81246`)在裡面自己叫 `_residual_tier_hits`(`:81491`),再用 `_residual_tier_reasons`(`:81162`)轉成理由句。命中就提早回 `(high, ";".join(why) + 「;另命中風險型樣或新告警」)`。它收的 `claims` 與 `files` 本來就是外面算好傳進來的。
   - 設計讓收集函式算一次結果物件、當選填參數傳進分級函式。這是既有「外面算好傳進來」那一種的延伸,不是第二種做法。
   - 殘留命中不進 JSON,所以沒有這個需求。敏感路徑要進 JSON 的 `risk_paths`,在函式內算會得算兩遍,所以設計的理由成立。
   - `_pitfall_tier` 只有兩個呼叫點(`:81877`、`:81946`),都在同一支收集函式裡,設計的「兩個回傳點」涵蓋得到。
   - 殘留那段列檔名的程式(`:81500` 附近:`git diff --name-only -z --no-renames`,逾時或失敗回 None)抽成共用函式,只要保持「失敗回 None」的語意,殘留分級行為不變。
   - 專案裡另有三套改動檔清單(`_review_role_changed_files` `:49565`、`_fix_git_z` 一族、`_nodehome_git` 那幾處)。前兩套不收刪除或改名兩邊,所以另用殘留那套是對的。

4. **改清單本身就升最高級:沿用既有形狀,不接裁判檔簽名的理由成立。**
   - 既有前例:`_residual_tier_hits` 裡的 `touched(_RESIDUAL_INDEX_REL)` 與 `touched(GOV_LOG_REL)`,以及 `names is None` 就當成碰到。設計「改到宣告檔路徑就升 high、列不出檔名就當成改到」是同一種形狀,不是另立一種。
   - 殘留是起點與頂端兩版聯集,設計只讀分岔點那一版。這是設計刻意的差異,已寫理由。
   - 不接簽名:`_anchor_files_for`(`:45745`)在消費專案只留 `_VENDORED_ALL` 交集,專案自己的 `.lumos/risk-paths.json` 本來就進不去清單。接上去要先改名單的語意,理由成立。

## a1 說明文字常數與原因碼分支是兩份來源
severity: minor
blocking: 否 只是多出一個用不到的常數,不影響行為。
引句:「替它補一份敏感路徑用的說明文字常數,寫法比照目標架構與角色鏡頭各自那一份」
- 既有做法:`_TRUSTED_REF_WHY` 與 `_TRUSTED_REF_WHY_ROLE`(`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79660-79673`)。呼叫端不分支,直接把 note 附進輸出。
- 設計不一樣:設計同時說「直接照它回的原因碼分下去」,理由句自己寫(S9 的「算不出分岔點」「淺層」)。note 在這條路上沒人用,等於同一件事有常數與分支兩份措辭。
- 建議:不要新增說明文字常數,新參數開了之後只用原因碼(`why_text` 傳空表即可)。另外設計要寫明 no-mainline 且讀起點時也要回原因碼。

## a2 淺層複製判法沒指名既有函式
severity: minor
blocking: 否 只是實作時可能另寫一套判法。
引句:「本機是淺層複製時,算分岔點的指令回的結果跟沒有共同祖先一樣,理由句改講是淺層複製」
- 既有做法:`_git_is_shallow`(被 `_secev_is_shallow` 包起來用,`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:12305`)。
- 設計沒講用哪一支判淺層。建議在做法裡寫明沿用 `_git_is_shallow`,不另寫 `rev-parse --is-shallow-repository`。

## a3 讀版本的預檢路徑與既有兩支讀檔函式各走各的
severity: minor
blocking: 否 理由已寫、行為正確,只是日後多一種讀法要維護。
引句:「讀版本時先用 `git ls-tree` 拿那個路徑的種類與物件編號、再用 `git cat-file -s` 看大小」
- 既有做法:`_residual_blob_at`(`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81262`)已經「show 失敗再 ls-tree 分辨」。`_residual_index_read_at`(`:81285`)已經有 rev 為空就讀工作目錄。
- 設計把「版本讀」與「工作目錄讀」都新寫,只在最底層借 `_lumos_config_at_ref`。
- 建議:至少把「`ls-tree` 看模式與大小」寫成給 `_residual_blob_at` 那一族共用的小函式,不要在宣告檔讀取函式裡內嵌。這樣 `.lumos/arch-legacy.json` 日後要補同樣的符號連結檢查時,有地方接。
