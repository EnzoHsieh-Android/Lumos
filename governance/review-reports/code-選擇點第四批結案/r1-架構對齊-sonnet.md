severity: minor

### 回頭日沒有跟著實際上線日改
severity: minor
blocking: 否
引句:「第四批上線滿兩個月(上線日 2026-12-26,滿兩個月是 2027-02-26」
佐證 file: `docs/lumos-toolchain-knowledge/Projects/選擇點表第三批業務情境寫法_計劃.md:38`、`docs/lumos-toolchain-knowledge/Projects/選擇點表第二批常見誤用寫法_計劃.md:33`、`docs/lumos-toolchain-knowledge/Projects/選擇點表第四批常用語法_計劃.md:49`
說明:第二、三批的 REVISIT 日期就是上線日加兩個月(2027-01-17、2027-01-22)。這行自己寫出滿兩個月是 02-26,日期卻留在原本照「1 月底上線」估的 2027-03-31,doctor 因此會晚一個多月才提醒。「這天跟下面 RET 那條一起看」的「這天」也容易讀成 02-26。提交訊息寫「回頭檢查改從實際上線日算」,但日期沒有動。建議兩條 REVISIT 都改成 2027-02-26;若刻意併在 03-31,就寫明延後的理由,不要再寫成「滿兩個月」那一天。

### 範圍第 6 項指向的回頭條件已被刪掉
severity: minor
blocking: 否
引句:「REVISIT:2027-01-15 Systems/規格閘「三級先後挑」那條 WHY 的第 2 級還沒列 RET」
佐證 file: `docs/lumos-toolchain-knowledge/Projects/選擇點表第四批常用語法_計劃.md:103`
說明:這條事情做完了,刪掉 REVISIT 合理。但同篇第 103 行仍寫「另開只改筆記的分支更新,見〈白話〉後面的回頭條件」,現在指不到任何東西。建議把那句改成「已於 2026-12-26 補上」。

### 計劃改了狀態與內文,updated 日期沒跟著改
severity: minor
blocking: 否
引句:「 updated: 2026-12-25」
佐證 file: `docs/lumos-toolchain-knowledge/Projects/選擇點表第二批常見誤用寫法_計劃.md:5`
說明:第二批的結案提交 `6ffe216eb` 把 `status` 改成 done 時,同時把 `updated` 改成當天。這次結案在 2026-12-26,第四批計劃仍是 12-25。建議用 `lumos set` 更新。

### 上線紀錄另開一節,寫法跟其他驗證筆記不同
severity: minor
blocking: 否
引句:「2026-12-26 合進主線(PR #422),第四批 20 列從這天起在推送前那一道生效」
佐證 file: `docs/lumos-toolchain-knowledge/Verification/2026-12-01_選擇點第五批上線前實測.md:64`、`docs/lumos-toolchain-knowledge/Verification/2026-11-22_選擇點第三批上線前實測.md:48`
說明:第三、五批把上線日寫成〈結論〉底下的一條「上線日(:)YYYY-MM-DD(PR #N 合併進主線……從這天算)」;這次另開〈上線〉節,也沒用「上線日」這個詞。這篇本來就沒有〈結論〉節,所以只是寫法差異。建議至少改用「上線日:2026-12-26(PR #422 合併進主線;……)」的句式,方便搜尋。

## 三問

**1. 內容放的位置跟既有做法一樣嗎?**
大致一樣。
- 上線日寫進該批的 Verification,符合第二批 RETIRE-IF「上線日(寫進第二批的 Verification)」的做法(`選擇點表第二批常見誤用寫法_計劃.md:32`)。
- 挑法等級的說明改在 `Systems/規格閘.md:141` 原來那條 WHY,符合計劃第 103 行的安排。
- 帳本檔放在 `docs/.ledger/governance/`,跟著提交走。
- 唯一差別是 Verification 裡的節名(第四條)。

**2. 結案欄位、回頭條件、日期寫法一樣嗎?改寫後的句子跟程式與其他筆記一致嗎?**
- `status` 與 `status/done` 標籤兩處同步改了,跟第二批一樣。已結案但保留 REVISIT 也跟第二批一樣。
- 日期寫法的差異見第一、三條。
- 規格閘改寫後的句子跟程式一致:`configs/ast-grep/kotlin-android/check.py:1471` 的 `CHOICE_TIERS` 是 API=1,NUL、SBR、RET=2,AOR、ROR、LCR、UOI=3。
- 也跟 `Systems/kotlin規則包.md:114`、`skills/kotlin-idioms/checks-catalog.md:1690` 的說法一致。
- PR #422 跟合併提交 `2cf6d02d3` 對得上。

**3. 有沒有引入專案裡原本沒有的做法?**
沒有。沒有新的欄位、標記或筆記類型。

總共 4 條。

(全程唯讀,沒有建立臨時目錄,所以不需要清理。)
