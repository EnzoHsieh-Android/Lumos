severity: major

1. 比對那份退掉後,共用的 S5 測試會留下比對那半的斷言,沒有任何一份計劃要人清掉
severity: major
blocking: 是 — 不改,實作者退比對那份時會留下一支紅測試(或指向已拆掉函式的斷言),卡住下一次推送。
引句:「`t_bound_tests_cs_attr_names_single_source` 在比對那半還從 `_CS_TEST_ATTR_NAMES` 組正則時留著」
- S5 條款寫明「比對那份落地時在同一支測試補它那邊,連同第 1 步從常數組出的 `git grep -E` 基底名樣式」。落地後這一支測試同時斷言存在性檢查和比對兩個讀者。
- 〈回退〉「保留」一條說:比對那份整段退時這份不帶。
- 比對那份的〈回退〉逐項清單第 5 項只拆 `t_tq_guard_cs_*`,沒有任何一項要把 S5 測試裡比對那半的斷言拿掉。
  - file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md:545-560`(比對那份的〈回退〉第 5 項)
- 結果:只退比對那半之後,留在這份的 S5 測試仍在斷言已拆掉的 Python 正則與 `git grep -E` 預篩。測試會紅,或是綁著不存在的行為。
- 這份的〈回退〉只處理「這份退、比對那半還在」的方向,沒處理反方向。

2. 〈回退〉「只退剝法」留下兩處壞狀態:S6 條款與圖譜文字
severity: minor
blocking: 否 — 照表做完推得出去,但條款與圖譜會和程式對不上,下一個人會被舊文字誤導。
引句:「反例測試 `t_bound_tests_cs_test_method_re_negatives` 刪掉或標過期」
- 這條只處理測試,沒有改〈驗收條款〉S6 的文字。S6 的條款字面仍寫「字串裡(含 `@$"…"`、原始字串)的屬性不算測試方法」。測試刪了,條款就綁在已刪的測試上,違反〈回退〉第 2 步自己說的「不留指向已刪測試的綁定」。
- 退剝法後,字串裡的 `[Test] public void X()` 又會被收成測試。這就是〈實務隱患〉「收到假測試」那一條的壞狀態,但〈實務隱患〉沒有寫成回退後的狀態。
- 〈回退〉「只退剝法」沒提 `Systems/test-profile-multiplatform` 的 `csharp+strings`、`custom_regex_strip` 兩處文字。這兩處圖譜文字退完仍寫著 `csharp+strings`。
- 同一段沒有要求改兩份 `reference.md`,也沒有要求把 `WHY:` 行標 `[status:superseded]`。
- 〈回退〉第 3 步退整份時有寫這些,「只退剝法」漏了。

3. 〈回退〉沒有作廢本篇的 REVISIT,兩個兄弟計劃的〈回退〉都有寫
severity: minor
blocking: 否 — 退回後 doctor 到期會一直唸一條對不上程式的回頭條件,但推送不會被擋。
引句:「REVISIT:2027-06-30 看有沒有 Java 專案回報自設正則從字串取名取不到,有就把 custom_regex_strip 也加到 Java 那列」
- 本篇有三條 REVISIT:這一條、〈落地順序〉的 `when-file` 那條、〈實務隱患〉的 `_cs_strip_spans` 那條。
- 〈回退〉四步與「只退剝法」都沒有要求在這些行加 `[closed:日期 理由]`。兩個兄弟計劃的〈回退〉都有這一項,例如讀結果檔那份第 7 項。
- 一旦 `custom_regex_strip` 被拿掉,2027-06-30 那條就指向不存在的欄位。
- `_cs_strip_spans` 那條寫 `when-status:…=done`。本篇回退時改成 `superseded`,條件永遠不成立,只剩 `by:` 日期會一直唸。
  - file: `scripts/lumos:55139`。`when-status` 的值接受 `done|superseded`,本篇只寫了 `done`。

4. 「release 線只前滾、回退要到下一版才到消費專案」這句沒有出處
severity: minor
blocking: 否 — 這是部署事實,不是程式碼推得出來的。判錯會讓回退時程的判斷和發布說明的寫法錯位,但不影響程式本身。⚠ 交編排者,我查不出真相。
引句:「但 release 線只前滾:回退要到下一版才到消費專案」
- 這句同時出現在〈實務隱患〉和〈回退〉第 4 步,是回退時程的承重前提。
- 我在 repo 的 `docs`、`scripts`、`skills` 搜過「前滾」「release 線」,零筆。
- 專案記憶寫 lumos 靠 symlink 分發,若屬實,main 一還原消費專案就立刻被擋,不是「下一版」。這是記憶,不是依據,只能當線索。
- 按專案規則,部署事實要帶 `[來源:部署]` 與確認日期,這裡兩樣都沒有。

5. RETIRE-IF 與〈回退〉都沒有「出了什麼事就該退」的數據條件
severity: minor
blocking: 否 — 沒有這條,退場只會靠人想到,不會被機械點名。
引句:「判法是機械的:讀那一列的 `method_re` 指向誰。」
- 這個判法量得到,是讀結構。
- 它只回答「機制被別的做法取代了沒」,不回答「機制壞了沒」。
- 失敗場景:NUnit 大專案落地後,`_lens_fallback` 那一格常出「識別度不足」,或存在性檢查把假測試放過。兩者都不會觸發 RETIRE-IF。
- 〈回退〉開頭說「要人裁定撤掉時才用」,但沒給人看哪個數字。

6. 〈回退〉沒有處理總綱的第十一項,也沒記翻案決策
severity: minor
blocking: 否 — 回退後總綱還寫「認 NUnit、MSTest」已裁,但程式已不認,下一個讀者會以為是現況。
引句:「這份新增的那行 `WHY:` 不刪,標 `[status:superseded]` 加 `[被取代:]`」
- 〈回退〉第 3 步只動 `Systems/test-profile-multiplatform` 與兩份 `reference.md`。
- 總綱〈要人裁〉第十一項(`CSharp測試守衛_計劃.md:184`)與第十八項,還有兄弟讀結果檔 S3 預期值表那列「NUnit、MSTest 的存在性檢查靠這份 S1 認得」,都沒有列入改回的清單。
  - 反方向那一條(「已落地的,先把它們引用這份範圍 1 與 S1 的地方改指別處」)只涵蓋兄弟計劃,沒涵蓋總綱。
- 比對那份的〈回退〉第 7 項用 `lumos decision-add` 記翻回。本篇 r1 組六明寫「不寫 `decision-add`」,回退時 `decisions:` 欄位沒有翻案紀錄。

各節與圖譜固定席的結論:
- 〈摘要〉、〈白話〉、〈為什麼〉、〈範圍〉1 與 3、〈落地順序〉、〈不做〉:已讀,無 finding。
- 實務隱患的類別逐項:
  - 金流:排除理由成立,只改正則,不碰收費。
  - 對外送出:排除理由成立,只讀工作樹。
  - 不可逆:已改寫成「可退」,方向對,但時程前提見第 4 條。
  - 守衛面:逐條有寫。
- 圖譜固定席 `Systems/bound-tests-gate`:這份只改存在性正則的輸入面。「偽證據」與「懸空」仍都擋、仍是 rc1 阻擋,不破壞合約。
- 圖譜固定席 `Systems/test-profile-multiplatform`:這份是落點,會改它,回退時要還原,見第 2、6 條。
- 交叉引用:〈回退〉第 1 到 4 步、「反方向」、「只退剝法」、〈要人裁〉十一與十八、S1 到 S6、預期值表各列都找得到目標。主線的 `t_comment_strip_keeps_strings_all_c_style` ③、`_apply_test_overrides`、`_INV_TAG_KEYS` 與 `t_arch_target_rule_show_many_fields_linear` 都存在。
- 臨時目錄:已按指令刪除。

最嚴重 major,blocking 共 1 條(第 1 條)。
