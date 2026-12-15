severity: major

### 1 S10 的「只附出現次數最多的 3 篇」測試分不出來
severity: major
blocking: 是
引句:「**_cpl_note("B乙", "Vm.kt、Vm.kt"), **_cpl_note("C丙", "看 Vm.kt"), **_cpl_note("D丁", "看 Vm.kt")」
依據: file: `scripts/test_lumos.py:208736`(t_choice_layer_mention_notes),被審函式 `scripts/lumos:95885`(`_choice_layer_src_mentions`)

條款 S10 寫「有 4 篇命中時 應 只附出現次數最多的 3 篇」。夾具裡筆記的出現次數是甲 3、乙 2、丙 1、丁 1,而路徑順序剛好也是 A甲、B乙、C丙、D丁。所以「依次數排」和「只依路徑排」選出同一批,測試分不出這兩種寫法。

最小重現:把 `hits = [(-len(rx.findall(t)), p) …]` 改成 `(-1, p)`,等於完全不看次數。我用測試夾具的原文跑原版與改壞版,兩邊都回 `['A甲','B乙','C丙']`。
```
lumos_orig 測試夾具: ['A甲', 'B乙', 'C丙'] | 次數多的路徑排後: ['Z甲', 'B乙', 'A丁']
lumos_mut  測試夾具: ['A甲', 'B乙', 'C丙'] | 次數多的路徑排後: ['A丁', 'B乙', 'C丙']
```
兩份是同一個函式、同一組筆記,只差有沒有改壞。次數多的筆記路徑排後面時,改壞版就丟掉次數最多的甲。這是我在行程內載入函式跑的,沒有跑 `t_choice_layer_mention_notes` 本身。
改法:加一篇次數高、路徑排在後面的筆記進夾具。

### 2 「不唯一只印一次」的斷言因運算子優先序形同虛設,平行跑的印一次也沒人守
severity: minor
blocking: 否
引句:「r.stdout.count("不唯一(前後各 2 行都相同") == 1 and f"lint-waive 'choice:{_CHOICE_MAIN}:{nu[0]}'" in r.stdout.replace('"', "'")」
依據: file: `scripts/test_lumos.py:208501`

這條斷言整段是 `A and B or C`,Python 解讀成 `(A and B) or C`。`shlex.quote` 對這種路徑不加引號,所以 C(未加引號的放行指令)只要有印就成立,A 的「只印一次」不起作用。
```
印兩次時斷言結果 = True
```
這個結果是我用一模一樣的斷言形狀、手造 stdout 重複兩次跑出來的。
- 〈待看〉在單份跑時被印兩次,這條照綠。
- `t_choice_kill_parallel_rc_merge` 的 docstring 說「印一次由 t_choice_watch_items 守」,但它把原本的 `out.count(...)==1` 改成了「不在輸出裡」。平行主程序的 `_ckp_parent` 本來就不印這行,所以新斷言是空的。
- 平行加不唯一同時出現時的列印,沒有任何一支測試跑過;平行那段只用「沒有可用壞法」的行。

我沒有改壞 `scripts/lumos` 實跑,所以降一級。

### 3 S6 條款綁的測試沒有斷言它寫的三件事
severity: minor
blocking: 否
引句:「平行跑時〈待看〉應 只印一次 [test:t_choice_watch_items]」
依據: file: `docs/lumos-toolchain-knowledge/Projects/選擇點減輕人工負擔_計劃.md:129`

S6 的「應」包含三件事:
- 某一類超過 20 行時,推送閘印 20 行加另有幾行。
- 平行跑時〈待看〉只印一次。
- 只有候選全編不過的一行時,推送閘照列、不擋。

這三件事只在 `t_choice_watch_items_edges` 裡斷言,它沒有掛在任何條款的 `[test:]` 上。規格閘留痕的 tests 清單(11 支)也沒有它,只有 `Systems/規格閘.md` 的 WHY 行提到。規格閘與推送閘只會真跑綁定的測試,所以改壞 `_CHOICE_WATCH_PUSH_SHOW` 或拿掉「沒有要處置的行」那條路的印法,綁定測試仍綠。完整 CI 會抓到,這道閘不會。
`t_choice_user_said_long_line` 同樣沒有綁任何條款。

### 4 併題夾具裡的「連續空白收成一個」是空操作
severity: minor
blocking: 否
引句:「same[1]["question"] = q.replace("要顯示", "要顯示 ").replace("要顯示 ", "要顯示")」
依據: file: `scripts/test_lumos.py:208350`

先加空白再替換回去,結果和原句逐字相同,什麼都沒測到。docstring 寫「連續空白收成一個」,計劃用詞也說沿用 `_kt_sit_quote_norm`。把分組鍵改成不正規化的原始問句,整份測試仍綠。

### 5 計劃寫了、沒有任何測試走過的三條路徑
severity: minor
blocking: 否
引句:「只看條款這一級,計劃整份的核可不算」
依據: file: `docs/lumos-toolchain-knowledge/Projects/選擇點減輕人工負擔_計劃.md:78`(用詞「人確認過的紀錄」)、`scripts/lumos:98449`(`_ChoiceClauseOk.ok`)

- 預期值表來源欄裡的使用者原話:新測試只造了條款行帶原話的案例,拿掉 `srcs` 那一支仍綠。
- `lint-waive --ack` 之後 `--list` 仍標「條款找不到人確認過的紀錄」:計劃與 `pitfalls-code-loop.md` 都寫了「標過看過也照標」,新測試沒有任何 `--ack`。
- 推送閘讀被推版本的治理帳來判人裁確認(`_choice_clause_ok_at`):`t_choice_push_grouped` 只測了兩條都找不到的情形,沒有「找得到所以不標 ⚠」的案例。

這三條壞了,只會讓 ⚠ 多標或少標,不影響擋不擋。

### 6 改成「只退那一筆」之後,舊計劃與測試裡「整份拒收」的說法沒清乾淨
severity: minor
blocking: 否
引句:「釘舊行為的測試跟著改(全人工驗拒跑、整份拒收、單份過大整份拒收、推送閘沒有測試守那一行、推送閘第 1 層與第 3 層的示例行、人工驗提示、讀」
依據: file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:134`(另有 `:144`)、`docs/lumos-toolchain-knowledge/Projects/選擇點判讀誤報修補_計劃.md:66,88`、`scripts/test_lumos.py:170308`

範圍 9 說舊計劃的整份拒收條款與測試都已改字。實際只改了 S14 條款與預期值表。
- 回指條款計劃的範圍正文第 134、144 行還寫「不合就整份拒收」「任一份超過就整份拒收」。
- 判讀誤報修補計劃第 66、88 行還寫「帶旁證項整份拒收」。
- `t_choice_layer_record_validate` 的 docstring 還寫「整份拒收」。

它只送單筆清單,所以仍綠,真正的部分收件是新測試 `t_choice_layer_partial_record` 在守。同一份計劃內正文與條款互相矛盾,三個月後的人會讀到兩種說法。
另外,計劃預期值表 S2 寫 #S99,測試實際用 `_CPL_S1 + "9"`(即 #S19)。

### 7 手冊與技能檔的整條放行指令少了 `Projects/` 前綴
severity: minor
blocking: 否
引句:「lumos lint-waive choice-clause:<計劃>#S<n> --note "不適用:<為什麼寫不出自動測試>"」
依據: file: `skills/lumos-project-notes/commands/06-代碼審與推送.md`(「選擇點存活:換了一樣…」那一列)、`scripts/lumos:98338`(`_CHOICE_CLAUSE_SPEC_RE`)、`scripts/lumos:95501`(讀圖譜用 `tenv.notes`)

`<計劃>` 實際要寫 `Projects/某某_計劃`。測試和程式的錯誤訊息範例有帶,兩份手冊沒有。我沒有實跑,從程式推斷:照手冊寫成 `choice-clause:選擇點減輕人工負擔_計劃#S3`,`tenv.notes` 的鍵是 `Projects/…md`,所以會得到「計劃 …md 不在圖譜裡」。`choice-points` 印出來給人貼的指令有帶前綴,不受影響。

### 8 驗證紀錄標 pass,但自己的表格顯示 S12「要問人的題數應比修前少」沒達成
severity: minor
blocking: 否
引句:「**要問人的題數幾乎沒有變少**」
依據: file: `docs/lumos-toolchain-knowledge/Verification/選擇點減輕人工負擔_舊判讀重算_2026-12-15.md:21`、`docs/lumos-toolchain-knowledge/Projects/選擇點減輕人工負擔_計劃.md:135`

S12 與預期值表要求「要問人的題數 應 比修前少」。紀錄表照新填法是 19 題,另加 1 題只有提交說明的,合計 20,修前是 20。拿同一個口徑比,並沒有變少。要人處理的項目數(70 變 43)確實少了。紀錄的結論段沒有說謊,但 `status: pass` 與預期值不符。建議註明 S12 實際只達成「項目數變少、消失 0」。

### 其他鏡頭的結果
- **行號**:`scripts/test_lumos.py` 共 208811 行,208736 等行號都在範圍內,我重查過;`scripts/lumos` 共 104464 行。
- **舊測試放鬆**:
  - `t_choice_kill_rejects`:拿掉的全人工驗拒跑案例,改由 `t_choice_kill_manual_only` 守(rc 1 加沒跑加沒寫帳)。
  - `t_choice_layer_write_preflight`:原本的整份拒收,拆成「唯一一筆超限 rc 2」與「第 2 筆超限只退它、rc 1」,斷言沒有變少。
  - `t_choice_kill_waive_hint_shell_quote`:改成直接測 `_choice_watch_lines`,三種檔名的 shell 引號檢查保留;端到端那段改由 `t_choice_watch_items` 守,但見發現 2。
  - `t_choice_kill_parallel_rc_merge`:被拿掉的「印一次」斷言沒有人接手,見發現 2。
- **假帳形狀**:`_cpl_survive` 用 `_ckp_ev` 造存活事件,欄位與 `_choice_event_extra` 對得上(`catalog` 為空字串、`clauses` 為空串列,第 3 層判讀用不到)。造的人裁 situation-rule 事件帶了 `plan`、`clause_id`、`clause_sha`、`test_name`,足夠 `_ChoiceClauseOk` 判斷。放行檔是用真的 `lint-waive` 寫的,沒有造假。
- **README 中英**:兩份對得上(併題、五題、還沒有人確認、一條條款處置一次、待看多半不擋)。
- **公開性**:整包 patch 沒有真實專案的名稱、套件、資料表或金流細節。

最高等級:major(發現 1)。
