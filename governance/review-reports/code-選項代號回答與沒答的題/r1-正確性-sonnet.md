severity: major

## F1 英文單字被當成選項代號,合法的人話回答會被擋、也不算人說過
severity: major
blocking: 是
引句:「{t for t in toks if t.isalpha()} <= set(_SA_KEYS)」
依據: repro: python3.14 -B -c 'import … ; print(m._so_answer_refuse([1],"v-12345678","cache","使用者")); print([m._sd_only_codes(x) for x in ("cache","add","FF","好")])'
```
「cache」是選項代號,沒有當時的題目與選項,以後沒有人看得懂;改用 --asked <題目.json> --quote="…" 連題目與選項一起登記
[True, True, True, False]
```
`_sd_only_codes` 的判準只有「字母都落在 A 到 H」。所以 cache、add、bad、face、feed、he、a、FF、deadbeef 這些真正的字或十六進位值,全被判成「只有代號」。
- **走到哪一行出錯**:`--answer v-… --quote=cache` 在 `_so_answer_refuse` 被擋。訊息說它是選項代號,但它其實是人的回答。
- **手寫進計劃的同類原話**:`_sa_pick` 會誤報「只有選項代號」,`_so_human_source` 也不把它算成人說過的值。已實跑:`- [Q1] … > cache` 的 bad_quotes 有誤報,`human_source.has("word","cache")` 是 False。加上別的字(「cache 就好」)就變 True。
- **結果**:測試寫死的值 cache 明明有人說過,卻照樣被當成「沒人說過」再問一次。
- **判準應補**:「1A 2B」型要有數字,或單純字母型要等於題數且對得上題目檔。單看字母集合不夠。

## F2 「題號」的數字只在 `_so_human_source` 排除,舉證依據那條路仍算人說過的值
severity: minor
blocking: 否
引句:「_SoText(text, qid is not None and qid[0] == "Q" and not qid.endswith(_SA_PICK))」
依據: repro: 把 `1 A, 2 B` 用 `--asked` 登記後(`_sd_codes` 收空白分隔),條款寫「印 2 次」,舉證寫 `| S1 | 人說的 | Q1「2 B」 |`,再跑 `_so_claims` 與 `_so_human_source`
```
False human
```
- 第一個值是 `_so_human_source(...).has("num","2")`,已排除題號,符合規格。
- 第二個值是舉證那條路 `_so_basis_atoms` → `_SoText(..., spoken=True)`,仍把「2 B」的 2 切成數字,條款 S1 判成「人說的」。
- 只有代號的原話卻被當成人說了 2,與 `_so_human_source` 那一條自相矛盾。
- 沒空白的「1A 2B」切成詞 `2B`,不會中;只有「1 A, 2 B」這種寫法會中。

## F3 「還沒有人確認」那段指向了沒印出來的「記回答」行
severity: minor
blocking: 否
引句:「動工前問過、寫完後沒再列出的 {len(v['unconfirmed'])} 題,{_CHOICE_OPEN}(跟上面的一起問;記回答的寫法一樣):」
依據: repro: 手造 `v={"ask":[],"against":[],"unconfirmed":[g]}` 呼叫 `_sd_print`
```
沒講定的決定(寫完程式後列的,清單 abc):0 個,都是 AI 補的
動工前問過、寫完後沒再列出的 1 題,還沒有人確認(跟上面的一起問;記回答的寫法一樣):
  - d-aaaaaaaa 清單是空的 → 現在:回空
```
- 「記回答」那兩行只在 `v["ask"] or v["against"]` 時才印。
- 寫完後清單沒有新題(這正是計劃要補的情境)時,「跟上面的一起問」指向空,也沒有 `--answer`/`--asked` 的寫法。
- 讀的人不知道怎麼記。規格第 3 點寫「回答它照舊用 --answer 或 --asked」,這時卻沒告訴人。

## F4 補登記時,先前已答過的題被印成「還沒有人回答」
severity: minor
blocking: 否
引句:「key else f"還沒有人回答:{q['question']}"」
依據: file: `scripts/lumos` 的 `_sa_answer` 逐題印出對到什麼的那一段(依讀碼,未另跑)
- 場景:3 題先回「1A 2B」,第 3 題之後才有人答,補登記要帶完整 3 題的題目檔與「3C」。
- 這時第 1、2 題的 `key` 是 None,輸出會寫「第 1 題還沒有人回答」,但計劃裡早有它們的 Q 記錄。
- 這段輸出是要念給人核對的,所以講錯會誤導;只看本次回覆有沒有答,沒查 `rep["quotes"]` 裡是否已答過。

## 固定席逐條判定
派工詞說這次沒附固定席節點(鏡頭計算超時),所以逐條判定不了。我只能依程式判斷,並對照規格〈回退〉:
- **舊程式讀新計劃**:「問的是」行之後的選項行,舊程式會走 `cur, lost = None, False` 略過,不影響。
- **新程式讀舊計劃**:`_so_quote_rows` 在沒有選項行時 `opts` 為 None,走原路,不影響。
- **其餘規格條款**:規格的 S1 到 S7、AI 補的決定 1 到 11,在 diff 裡都有對應實作,沒看到規格要求而程式沒做的。
- **沒跑到的地方**:出材料附「還沒有人回答的題」那一節,我沒量它會不會影響列題結果(規格第 9 點自己也寫沒量過)。

附帶觀察,不構成發現:`_sd_only_codes` 在每筆原話上多跑兩次,5000 筆、每筆 400 字的計劃約多 0.8 秒(`_so_quotes` 由 0.17 秒變 0.94 秒),是線性成長,沒有平方級重算。

總結:四處功能大致對得上規格,真正的缺陷是 F1。代號判準太寬,會誤擋人的回答、也會漏掉人說過的值。F2 到 F4 是一致性與提示文字的小洞。
