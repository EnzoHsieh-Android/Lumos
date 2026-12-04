severity: major

# 設計審 r1 整合席報告(sonnet,三個月後接手者視角)

整份讀完,沒寫檔。證據都是我開碼或跑 grep 得到的。計劃裡的函式與指令大多存在:`_push_range_start`、`_push_pick_base`、`_lens_default_remote`、`_drift_empty_tree`、`_merge_side_start`、`_kt_sit_template`、`_kt_bj_read`、`_FIX_CHECK_CATEGORIES`、`reread-prepare`、`reread-record`、七篇議題。

## 判定

**A. 推送範圍改成一律從分岔點算:有洞(多擋是真的,少擋沒承認)。**
- 多擋:合過主線後,已推過的提交會被再判一次。
- 使用者要多做的事計劃沒講。`_codeloop_record_valid_ex` 只認「留痕之後只動簿記檔」,merge 帶進主線程式碼,舊留痕必失效(file: `scripts/lumos:78500-78544`)。分支自己的改動是 high 時,合主線後還是得重跑 `code-loop pass`。計劃只說「多擋、不會少擋」,沒寫這件事(見 F9)。
- 少擋:「遠端舊值本機找不到」的形狀會變窄,見 F1。

**B. 本機 `code-loop check` 不帶範圍時變嚴或變窄:有洞(幾種形狀沒列,有一種範圍算錯)。**
- 在 main 上、遠端沒有 main:變嚴,從空樹整個 repo 算(計劃有講)。
- 在 main 上、有上游:變成只看上游到 HEAD(今天是直接放行),計劃沒講。
- 功能分支、同名上游:變窄,只看未推提交,計劃沒講。
- 功能分支、上游是 `origin/main`:範圍算錯,見 F2。
- 沒設上游、但 `origin/<同名>` 追蹤 ref 存在:被當首推,在 main 上會從空樹整個 repo 算,見 F2。

**C. 合回主線沿用盲判:有洞(條件對材料層夠嚴,但傳遞路徑沒定義、且「材料一字不差」不成立)。** 見 F4、F5。

**D. 回頭重讀的處理方式合理,但 S16 預設了結論:成立。** 見 F7。

**P1:成立。** 見 F1。
**P2:成立,而且比首輪前掃說的更糟。** 見 F2。
**P3:成立(只在 main 這種形狀)。** 見 F3。
**P4:成立。** 見 F4。
**P5:成立,而且更根本。** 見 F5。

## Findings

### F1 遠端舊值本機找不到的形狀被悄悄改成少查
severity: major
blocking: 是 實作者照字面做會讓 force-push 沒 fetch 的推送從「全 repo」縮成「分岔點以後」或「只查最後一個提交」,還會讓既有測試紅。

- spec 段:範圍 1、做法 1、〈實務隱患〉守衛面、〈舊否決比對〉。
- 引句:「先前已推的提交在那次推送時已經判過,這次再判一次只會多擋、不會少擋自己的改動。」
- 問題:
  - 計劃拿掉「遠端舊值全零才問」,所有 `refs/heads/*` 都走 `push-range`。
  - 遠端舊值本機沒有(force-push 沒 fetch)時,今天的 `pp_range_for` 刻意給空樹,理由是「放行會讓推新分支變成穩定繞法」(file: `scripts/hooks/pre-push:45-52`)。
  - 改走 `_push_range_start` 後,舊值找不到會走 `_push_pick_base`(退成分岔點),沒有主線則走 `_push_no_mainline`(`頂端^1`,只查最後一個提交,file: `scripts/lumos:73272-73283`)。
  - 例:分支有 5 個未審提交,遠端舊值本機沒有,又沒有主線候選。今天空樹全掃會擋;照 spec 只掃最後一個提交,不擋。
- 舊決定被推翻卻沒列:舊計劃 `新分支首推會擋的閘改用真起點_計劃` 的〈不做〉第 34 行寫「遠端舊值本機找不到(force-push 後沒 fetch)…照舊從空樹算」。它的設計審 r2 紀錄寫明「遠端舊值找不到也走新起點會變鬆(兩席實跑:找不到主線時只查最後一個提交)」。新計劃〈舊否決比對〉四條都沒列這條。
- 既有測試會紅,spec 也沒列要改:
  - `t_prepush_newbranch_tip_on_main` 的 ⑤ 釘「遠端舊值本機找不到:照舊空樹,擋」(file: `scripts/test_lumos.py:30449`)。
  - 同一支測試檔裡 ⑥ 釘「push-range 失敗:退回空樹…新分支首推的起點沒算出來,照舊從空樹比」。做法 1 要把退回說明改成不分首推與增量。
  - spec 只提到要改 `t_prepush_interrupt_stops_every_gate`。
- 應該怎樣:`pp_block_range_for` 只在「全零」或「舊值在本機存在」時問 `push-range`;舊值找不到維持 `pp_range_for`(空樹)。或者明寫翻案,補決策紀錄,並修 `_push_no_mainline` 的 `^1` 退路。

### F2 本機 check 的「遠端舊值取上游」有三個沒寫的問題
severity: major
blocking: 是 範圍算錯的形狀會讓本機 check 與推送再度分家,而這正是計劃要消滅的。

- spec 段:範圍 1、做法 2、S3、天花板 4。
- 引句:「遠端舊值取目前分支的上游(沒有上游當新分支首推),挑法跟推送同一支 `_push_pick_base`。」
- 問題:
  1. **上游是主線的形狀(常見)。**
     - 用 `git switch -c f origin/main` 或 `git worktree add -b f <路徑> origin/main` 建分支,上游就是 `origin/main`。
     - 此時舊值是 `origin/main` 頂端。`_push_mainlines` 只跳過 `refs/remotes/origin/f`,不跳過 `origin/main`。
     - 分岔點是 `origin/main` 的祖先,所以 `_push_pick_base` 回舊值(file: `scripts/lumos:73286-73295`)。
     - 範圍變成 `origin/main..HEAD`。pitfalls 是兩點 tree diff(file: `scripts/lumos:69279`)。主線在分出後往前走過,主線的新改動會以「反向」出現,tier 可能被算 high。
     - 推送時舊值是遠端同名分支或全零,不會有這問題。
  2. **同名遠端追蹤 ref 存在、沒設上游。**
     - `git push origin f`(沒加 `-u`)很常見。spec 的「沒有上游就給全零」會把它當首推。
     - 在 main 上,`origin/main` 因 target 相同被跳過,結果是空樹整個 repo。推送時掛鉤拿到的是真實遠端舊值,範圍小很多。
     - 應該改取 `refs/remotes/<遠端>/<分支>` 當退路。
  3. **窄化沒承認。** 有同名上游時,本機 check 與 `pass` 只看未推提交。推完分支後再跑 check,範圍是空的,直接印 `merge-base == HEAD` 放行。
     - 連帶:`code-loop pass` 的 mech_only(新增告警、表態)也只看未推提交,跟 SKILL 第 1 步手動凍結的 `<merge-base>..HEAD` 範圍不同。
     - 天花板 4 只談「本機主線領先」,沒談這個。
- 做法 2 還說「上游的遠端名是 `.` 或查不到時照 `_lens_default_remote`」。「pushed_ref 用 `refs/heads/<分支>`」在上游分支名不同時也不對。

### F3 盲判預設範圍不跟著改,main 形狀的 check 與盲判範圍分家(P3)
severity: major
blocking: 是 S3 的「在主線上、遠端沒有主線」形狀,使用者會被 check 要求對全 repo 的段做盲判,卻無法用預設範圍產出材料。

- spec 段:範圍 1、S3、天花板 3。
- 查證:
  - `_kt_bj_segments` 不給 `--diff` 時走 `_codeloop_default_range`(file: `scripts/lumos:79538-79545`),候選含本機 main,main 上等於自己,回 None。
  - `_codeloop_disp_range` 只在「推的不是主線」時才用 `merge-base(主線, 版本)` 蓋掉輸入範圍(file: `scripts/lumos:79296`)。所以功能分支不受影響,main 受影響。
  - 結果:`blind-judge --template` 在 main 上印「算不出改動範圍」並回 rc2(今天已是,spec 沒說要處理)。check 卻改從空樹算並要求盲判。
- 例:main 首推,計劃要使用者 `--carry --branch f`(天花板 3)。f 的範圍之外的骨架期段沒票,擋缺盲判,而預設範圍的 blind-judge 又出不了材料,得知道要加 `--diff`。
- 應該怎樣:`_kt_bj_segments` 的預設範圍與 check 共用同一個新範圍函式,或在擋下訊息直接印要帶的 `--diff <範圍>`。

### F4 `carried_from` 從樣板到寫帳的路徑沒定義(P4)
severity: major
blocking: 是 實作者要自己決定寫在哪、誰寫、怎麼保護,測試 S14 只能手造帳,抓不到真路徑。

- spec 段:範圍 4、做法 6、S14。
- 查證:
  - `--dispositions-template --carry --branch X` 的 `--branch` 是「來源」,`code-loop dispositions` 的 `--branch` 是「寫入」。樣板在寫入前不知道寫入分支,「跟寫入分支不同時才寫」只能在寫帳那一刻比。樣板裡得先記來源。
  - 樣板與寫帳都用頂層 `{題目id: 項}`。`_dispositions_validate` 對頂層每個 key 都要是題目 id,否則報「不是題目表裡的 id」(file: `scripts/lumos:77943`)。所以 `carried_from` 不能放頂層,只能放進 `kt-situation` 那一項。
  - 一般題的 `ent["carried"] = True` 是逐題旗標(file: `scripts/lumos:86332`)。情境題 `_kt_sit_template` 沒有等價欄位。
- 未回答的邊界:
  - 在 main 上再用 `--carry`(來源=main 自己)會讓 `carried_from` 消失,盲判沿用跟著消失。
  - f→main→release 鏈不跟。
  - 後備是逐格還是逐段:main 有 `first` 沒 `arbiter`、f 有 `arbiter` 時會混兩邊的席位。
  - 人手改樣板檔寫 `carried_from` 的處理。
- 應該怎樣:在計劃寫清楚欄位位置(`kt-situation` 項下)、誰寫(寫帳端比對來源與寫入分支)、單位(逐格或逐段)、鏈怎麼處理。

### F5 段身分不是「材料一字不差」的保證,平移公式會算錯(P5,連帶 C 的沿用條件)
severity: major
blocking: 是 平移後的 evidence 可能指到另一行還照樣通過;盲判票也可能是對另一個窗口投的。

- spec 段:範圍 3、做法 5、S7、S8、範圍 4、S14。
- 引句:「[因:段身分是段內容雜湊,身分相同代表段內容一字不差,段內相對位移精確]」
- 查證:
  - 段身分是 `hash(檔, 材料 raw, rows, 序號)`,材料是 `mat[0]..mat[1]`。
  - `where` 用的 `start..end` 是 `first − CTX .. last + CTX`,`first`、`last` 是命中行(file: `scripts/lumos:43646-43662`)。命中行來自這次範圍的 diff hunk。
  - 所以同一段材料在不同範圍(f 的範圍 vs main 的空樹範圍,或 carry 後又加了一個同列命中的更早一行)會有不同的 `start`。「新段首 − 舊段首」不等於材料位移。
  - 例:舊 where 40-60、evidence 55;carry 後同函式內更早多一處同列命中,新 where 33-60。材料沒動,公式卻平移 −7,evidence 變成 48,仍落在新段範圍裡,`block` 不會擋,只剩「證據樣式」軟提醒。
  - 範圍 3 只檢查「舊 evidence 在舊範圍內」,沒有「平移後在新段範圍內」。
  - 老答案只存了 `where`,沒存 `material` 起點(file: `scripts/lumos:86283-86289`)。正確做法是樣板同時帶材料起點,或拿 evidence 在材料內的相對位置重算。
- 盲判材料也含 `range` 與 `hit_lines`(file: `scripts/lumos:79344`),都不在段身分裡。所以 C 的「段身分相同 = 材料一字不差」不成立:盲判者在 f 看到的 `hit_lines` 與 main 的可能不同。
- 還有 `specs`(對應計劃條款)也跟範圍有關。
- 應該怎樣:
  - 平移一律用材料起點差。
  - 平移後要驗落在新段範圍,不在就清空。
  - 沿用盲判票時,要求 `range`、`hit_lines` 也相同,或在計劃寫明接受的差異。

### F6 〈舊句不放寬〉與手冊既有說法的衝突:SKILL 與 06 把表態排在派審之前
severity: major
blocking: 是 手冊會同時出現兩個相反的順序,守衛測試 S4 只驗新節,抓不到舊句。

- spec 段:範圍 2、做法 3、做法 11、用詞〈收尾順序〉。
- 引句:「選擇點處置與放行 → 回頭重讀與改筆記 → 壓提交或 rebase → 表態(含情境題盲判)→ 凍結判定與 `code-loop pass` → 只提交帳本 → 推送。」
- 查證:
  - `skills/lumos-code-loop/SKILL.md:22` 寫「先表態(派審查員之前做;`skip` 也要先表態)」,而且派工鏡頭會把表態附進派工單,審查席反駁的就是這些答案。
  - 新七步裡表態在審查迴圈之後(在回頭重讀與壓提交之後)。實際流程是審查前先表態,審查後或改碼後再重表態一次。
  - 七步完全沒有審查迴圈本身(派席、折入修補)。折入修補會動程式與筆記,等於又一次「之後動了代碼」。
  - 06 手冊有一條「筆記內容審 → 代碼審留痕 → 推」的順序(file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:90`),七步也沒有筆記內容審。
- 計劃說「06 與 SKILL 原本散落的順序句改成指到〈收尾順序〉」,但沒說 SKILL:22 這句要怎麼處理。
- 應該怎樣:收尾順序要標明「審查前的表態」與「收尾的重表態」是兩次,或在清單前加一步「審查迴圈與折入」。逐條列出要改的舊句(至少 SKILL:22、06:90、06:123)。

### F7 範圍 10(回頭重讀):處理方式合理,但 S16 預設結論而且與手冊文件化的行為衝突(D)
severity: major
blocking: 是 實作者若照 S16 字面追求「不重新對照」,可能悄悄砍掉既有設計的保護。

- spec 段:範圍 10、做法 12、S16、預期值表 S16。
- 引句:「reread-check 應 不要求重新對照分支已對照過的守檔筆記」
- 處理方式:先重現、重現得出來才改指紋,是對的。問題是 S16 條款已寫死預期,而計劃的退路「重現不出來改記既有行為」沒有對應的條款句式。
- 手冊(file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:96`)已記載既有行為,「別處」在某些位置本來就要重判:
  1. 主線改到「改動前後三行之內」、或改動「外層那幾行」(所在函式的簽名、所在類別那一行)。
  2. 算不出分岔點(沒有遠端主線、推的就是主線上的提交)、或改動太大時,退回 v1,「主線帶進別人對同一支程式的改動也算」。
- 我推的可能根因(都能在重現測試裡驗):
  - **(a)** 使用者把本機 `main` 合進分支、而 `origin/main` 還沒 fetch。回頭重讀分岔點用 `_lens_default_base(include_local=False)`(file: `scripts/lumos:59867`),只看遠端追蹤 ref,分岔點留在舊點,主線的改動被算成分支自己的改動。這跟範圍 1 的現象同源。
  - **(b)** 主線改的 `h` 在 `g` 旁三行內,或同類別外層行,屬已文件化的重判例外。
  - **(c)** v2 算不出而退回 v1,v1 含 `about_code` 每支檔在頂端的 blob(file: `scripts/lumos:60375-60390`),任何主線改動都讓它變。
  - 「5 篇」也有可能是候選集合的問題:主線帶進來的提交碰過的筆記也被當候選。
- 應該怎樣:S16 寫成「依重現結果二選一」的兩條條款,並定義「別處」(距離與外層行)。測試要涵蓋「只有本機 main 合入、`origin/main` 沒更新」與「已 fetch」兩種形狀。

### F8 收尾順序提示的「你在第幾步」由印的地方寫死,放行檔不一定在第 1 步
severity: minor
blocking: 否 只是提示的步驟號可能不對,不改變擋放行判定。

- spec 段:範圍 2、做法 3、S5。
- `cmd_lint_waive` 有三種鍵:選擇點(`choice:`)、情境段(`kt-situation:<段身分>`)、一般新增告警指紋。
  - 情境段放行在表態階段(第 4 步)才用得到(file: `scripts/lumos:45693`)。新增告警放行常在 pass 的 mech_only 擋下時才用。
  - spec 把「選擇點與情境段放行」寫成同一個步驟號,S5 也只測 `choice:`。
- 對步驟 4 的放行說「你在第 1 步、之後再動 4–6 步要重來」,方向是反的。
- 應該怎樣:`_finish_order_hint` 依放行種類傳步驟,並在 S5 補情境段與一般指紋各一例。

### F9 做法 4 描述的既有函式與現況對不上
severity: minor
blocking: 否 實作者看程式會發現,但計劃的描述會誤導估工。

- spec 段:範圍 2、做法 4、S6。
- 查證:
  - `_codeloop_record_valid_ex` 的呼叫點有 6 處(file: `scripts/lumos:10579`、`24435`、`78399`、`78450`、`78486`、`86935`),計劃寫「五個呼叫端」。
  - `_codeloop_bookkeeping_code` 回 bool,看到第一支程式檔就 `return True`(file: `scripts/lumos:78576-78600`),不會「列出認出的那幾支」,得改成回清單。
  - 範圍 5 的「照專案的測試檔判法」沒有單一函式:`_nodehome_is_test`、`_rg_is_test_path`、`_is_test_infra_file` 口徑各不同。
  - 範圍 2 說「表態過期」也列檔名,做法 4 只改 `_codeloop_record_valid_ex`。要確認表態過期訊息真的走這支(`_codeloop_read_dispositions` 的有效性判定)。
- 另外:合主線的留痕失效成本沒寫進〈實務隱患〉(見判定 A)。

### F10 手冊修法與議題驗收句沒完全對上
severity: minor
blocking: 否 結案時議題驗收句會有一條沒被機械守住。

- spec 段:範圍 9、S17、做法 14。
- 議題 6 的驗收句:「兩份手冊把『會談開在別的 repo 時怎麼辦』拉成獨立一條,放在派工步驟開頭」。S17 只測 SKILL。06 手冊的跨 repo 說明在表格第 47 列,沒有「派工步驟」。
- SKILL 的「派工步驟」是第 2 步下的子條目,「第一條」是 `standard 只派一位審查員…`。要拉到最前面,測試要鎖定的子條目位置得講清楚。
- 議題 4(回頭重讀排在表態之後)把驗收句從「派工詞範本寫明報告存哪裡」改成「`reread-prepare` 印預設報告路徑」才結案。計劃有講,理由(範本升版要重跑實驗)也寫了,是合理的人裁;但判定者派工詞沒改,判定者仍可能只把報告寫在回覆,`reread-record` 預設路徑讀不到。
- 範圍 6 的預設路徑也沒說項目檔放哪個資料夾(在 repo 內還是暫存),放 repo 內會多出未追蹤檔。

### F11 掛鉤範圍 8 與時間成本細節
severity: minor
blocking: 否 只提醒,不改判定。

- spec 段:範圍 8、做法 10、S15、〈實務隱患〉時間。
- 本機頂端與 `HEAD` 比:標籤推送時本地值是 tag 物件、`git push --all` 或多 ref 時非簽出的分支,都會誤報。計劃 REVISIT 只說量誤報,沒說標籤要取 `^{commit}` 或跳過。
- 時間:`pp_block_range_for` 在兩處被呼叫(touched 清單與逐 ref 主迴圈,file: `scripts/hooks/pre-push:199`、`520`),每個分支 ref 就是 2 次 `push-range`。計劃只寫「多一次」。
- 範圍 7:`--dispositions-template --carry` 讀不到表態時印 stderr 提示。
  - 範圍 7 的 S12 也要考慮 `_merge_side_start` 現在是在鉤子帶改寫後範圍時被呼叫。
  - 掛鉤改成一律問 `push-range` 後,推 main 的 `raw_range` 起點也可能不再等於第一個母(例如多遠端、fork)。這點計劃只用 S2 第 3 列(一個遠端)測。

## 已讀、無 finding 的節
- 〈白話〉、〈為什麼〉、〈用詞〉:交叉引用與議題連結(七篇議題、兩篇舊計劃)都存在,內容與議題相符。
- 範圍 5(測試缺口類別):`_FIX_CHECK_CATEGORIES` 與「同類連兩輪(`other` 不算)」的程式現況(file: `scripts/lumos:24099`、`24378`)與計劃一致。
- 〈不做〉:與〈舊否決比對〉相互一致,放行檔與純筆記的舊否決引用屬實。
- 〈回退〉:追加欄位還原後舊程式忽略它,成立(`n_auto` 與驗證只在頂層看題目 id)。這句只涵蓋 `carried_from` 放在項目內的情況。
- 〈依據來源〉、PRIOR-ART、RETIRE-IF:格式完整,沒有查外部網址真偽。

## 圖譜固定席對照
計劃連結的七篇 lands_in 節點中,我只直接核對了 `pitfalls-code-loop` 的 WHY。它的「手動 code-loop check 不帶範圍時,主線候選多加本機 main/master」計劃明說保留,只在簽出的就是 main/master 時把自己拿掉。這點與程式現況相容,但 F2 的上游語意是這個 WHY 沒涵蓋的新增行為。計劃用「推送前其他閘的範圍在合過主線時會多算」那篇結案 code-loop 那一半,但那篇議題本身只寫了 home check 與 note-shape 兩道,沒有 code-loop 那一半。結案寫法要改。

最嚴重 severity:major;blocking 共 7 條(F1–F7)。
