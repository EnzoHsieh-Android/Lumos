severity: minor

所有宣稱的程式行為都已實查。回退節的主幹成立:`--carry` 不帶已退掉的 id,讀側只迭代題目表的適用題而不看帳上多餘的 id,寫側對退掉的 id 回「不是題目表裡的 id」。找到的缺口有 4 條,都是文字與實際行為對不上,沒有任何一條會讓系統卡死或靜默失效。

## 逐節

- 檔頭、白話、摘要、用詞、四題原文、範圍 1:已讀,無 finding。cs 題組目前 6 題,加 4 題為 10,kt 現有 11,都與實際相符。
- 範圍 2、3:已讀,無 finding。讀側 `_one` 的 satisfied 與 tension 兩條路都經過 `_ev`,判斷放在 `_ev` 之前的說法成立。
- 不做、照實講的限制、依據來源、驗收條款、預期值表:已讀,無 finding。
- 實務隱患:有 1 條 finding(下方 F1)。
- 回退:有 3 條 finding(下方 F2、F3、F4)。

## Finding

### F1 〈實務隱患〉「既有在途分支」:答 todo 附 Issue 不會讓代碼審留痕失效,這句不成立

引句:「答 todo 附 Issue 不動程式就不會。」

- 這句話的前提是 todo 需要的 Issue 筆記不算「改程式」。實際上 todo 要附一篇 `Issues/` 筆記,新建的筆記也是一個提交。
- 實測:在臨時 repo 先提交 `a.cs`,再提交 `docs/x-knowledge/Issues/foo.md`,對這兩個提交呼叫 `_codeloop_record_valid` 得到 `(False, '記錄 sha … 之後動了代碼(非純簿記增量):docs/x-knowledge/Issues/foo.md')`。
- 簿記白名單只有治理帳、`governance/code-loop/` 等幾個路徑,不含知識庫的 `Issues/`。file: `scripts/lumos:45969`、file: `scripts/lumos:45990`、file: `scripts/lumos:86732`
- 所以在途分支新增 Issue 筆記後,已通過的留痕一樣失效。只有引用一篇已存在的 Issue 才不會。
- 影響:操作者照這句把 todo 當作不用重審的出口,結果多一輪重審。

severity: minor
blocking: 否,只是對在途分支成本的描述偏樂觀,不影響判定。

### F2 〈回退〉「在途分支」:工具印的提示叫人不帶 `--carry` 重產,與同段指示相反,spec 卻以「不影響判定」帶過

引句:「缺表態時那句「題組換過了」的提示對退回情境措辭不準」

- 該提示的原文結尾是「用 lumos pitfalls --diff <範圍> --dispositions-template 產新樣板重答」,沒有 `--carry`。file: `scripts/lumos:95957`
- 同一段 spec 明寫「不要不帶 `--carry` 重產(會把其他題的答案全部丟掉重答)」。
- 提示觸發的條件是有任何一題「缺表態」,且帳上有退掉的 id。退回情境正好滿足,而且正好在使用者最需要照指示做的時刻出現。
- 實測 `_stack_spec_by_id("zz")` 回 `(None, None)`,所以退掉的 id 確實被算成「別棧舊題」。
- spec 只說措辭不準,沒說指示本身會讓人丟答案,也沒列為回退時要一併改的程式。
- 影響:依提示做會丟掉所有已填答案,全部重答,可救但費工。

severity: minor
blocking: 否,不影響判定,但回退指示與工具印的指示互相矛盾。

### F3 〈回退〉「只拿掉證據限制」:漏列要改回的文件句子與題目原文,拿掉旗標後仍有多處宣稱只收測試

引句:「刪掉四題的旗標,題目照留(退回一般檢核題,`path:line` 也收)。」

- 這一條只列旗標、S3/S4 的測試與條款。
- 但範圍 3 已把下列各處改成「只收 test:」,範圍 2 又把 `q` 原文逐字寫成「附一支測試(test:<名>)」:
  - 效能檢核目錄
  - 棧別提問表態閘的旗標說明
  - `skills/lumos-code-loop` 下的 `SKILL.md` 與 `reference.md`
  - 指令說明 `06-代碼審與推送.md`
  - 題目原文
- 拿掉旗標後這些全都在說工具不再做的事,而整包還原那條有逐項列。
- 缺這一步的實際後果是:使用者讀到的提示與文件說只收測試,實際 `path:line` 卻被收。

severity: minor
blocking: 否,文件與題目文字漂移,不影響工具判定。

### F4 〈回退〉「殺傷力」:讀側只有 satisfied 的案例,拿掉讀側 tension 路徑的判斷時 S4 不會紅

引句:「拿掉寫側判斷 S3 紅、拿掉讀側判斷 S4 紅。」

- 範圍 2 要求讀側 satisfied 與 tension(chosen=suggested)兩條路都判,寫側 S3 也兩條都有案例。
- 但 S4 與預期值表的 S4 兩列都只有 satisfied,沒有 tension 的案例。
- 若實作者只在 satisfied 分支加判斷,或只拿掉 tension 那一處,S4 仍是綠的,殺傷力這句不成立。
- 讀側 tension 分支是獨立的呼叫點。file: `scripts/lumos:95910`
- 這是帳可手改的繞過路徑:手寫帳,tension 選 suggested 附 `path:line`,讀側就放行。

severity: minor
blocking: 否,補一條 S4 的 tension 案例即可。

## 對回退鏡頭其他問題的答覆

- **整包還原後的在途分支**:帳上多出的舊 id 不影響讀側,`--carry` 不會帶退掉的 id,與 spec 所述一致。
- **只拿掉旗標後再重加**:先清點再通知重答的順序合理。讀側取的是帳上最後一筆表態,重答是追加,不需要改帳。
- **版本錯開**:`lumos update` 把工具組 vendored 進專案(推送閘那份),不是只更新本機安裝版。file: `scripts/lumos:39661`。RULE 寫的「先 lumos update,或直接用 python3.14 scripts/lumos」兩條路都走得通,不屬於卡死,也不屬於靜默失效。
- **消費專案在整包還原後的狀態(僅提醒,未列 finding)**:已經 vendored 新版的消費專案要各自再跑一次 `lumos update` 才會還原。回退節沒寫這點,但不影響系統行為。

## 實務隱患鏡頭

- 資安、資料遷移、不可逆操作:無。只改題目表與形狀驗證,不寫檔、不連網、不刪東西,與 spec 所述一致。
- 治理帳只追加:無。讀側取最後一筆、寫側追加,回退不需要改帳。
- 觸發比對的效能:無。新增的觸發字都是字面量或單一 `\s*`,沒有巢狀量詞。

blocking 共 0 條。

最高等級:minor
