severity: major

**F1 S17 的「列進 refuted-set 可過」撞上既有逐條放行核對,走不通**
severity: major
blocking: 是——照 spec 實作,沒依據的 major 走 refuted-set 這條路在最常見的輪形下會被處置閘第九步擋掉,實作者要自己發明例外。
- spec 段落:〈範圍〉3 與 S17、預期值表 S17 第二列。
- 問題:
  1. 輸入:一輪有 major 席,載體帶 `finding_sources` 且 `accepted_set` 非空(例如 d1 自動放行的 minor);某條原報 major 沒依據,編排者重現不到,照 S17 把它列進 `--refuted-set`。
  2. 既有核對 `_minor_release_check` 要求每條原報 major 都被「折入的 id」指到。`_mr_refs` 只收 `findings_set` 裡的 id,refuted id 依寫側規則不能同時在 `findings_set`(scripts/lumos:21149),所以指到它的來源會被報「不在發現清單」。
  3. `_mr_major_errs` 對該條報「沒有任何 id 指到它」,第九步判 fail。
  4. 預期值表卻寫「處置閘照既有 refuted-set 判,可過」。spec 同時說「沿用代碼審minor解綁既有的核對,不改」,兩句不能同時成立。
- 查證:file: `scripts/lumos:41560` 與 `scripts/lumos:41584`(`_mr_refs`、`_mr_major_errs`)。
引句:「處置閘照既有 refuted-set 判,可過」

**F2 S21、S11 與 S23、S24 及回退節互相矛盾:處置閘判資安去向的資料不在帳上,開關 off 或 warn 時沒有定義**
severity: major
blocking: 是——回放要不要讀報告與 rN-evidence.json、warn 或 off 時資安去向算不算,實作者只能猜,猜錯會讓整輪永遠判不過或永遠不判。
- spec 段落:S21、S11、S23、S24、〈回退〉第一條。
- 問題:
  1. S23 規定生效後的迴圈,處置閘與回放「讀帳上記的依據狀態,不受當下開關值影響」。
  2. S21 的判法是「證據包裡每筆資安證據,同輪所有席報告既沒被報成發現、也沒被判誤報」。這需要 rN-evidence.json 的證據清單,以及 `複核:` 行(S11)。spec 只說誤報、依據狀態寫進帳,沒說證據清單與複核結果也進帳。判定得在判的當下重讀報告與證據檔,這就是「讀設定與外部檔、不讀帳」。
  3. S8 只規定記帳時 rN-evidence.json 不存在或 sha 對不上要擋(回 2)。處置閘與回放遇到它被刪或被改時沒有定義。凍結閉包只有 `report`、`snapshot` 兩個鍵(scripts/lumos:1421),evidence 得新加鍵。
  4. 開關 warn 或 off 的生效後迴圈:S24 與〈回退〉說「記帳不再判、處置閘結果跟 off 相同」。S23 與 S21 卻說生效後的迴圈處置閘要判。證據包有一筆密鑰命中、`誤報:` 沒有被記進帳時,S21 判不過還是不判,spec 沒答。
  5. 判定輪常是只派一席的 delta 輪(`_disposal_security_step` 的 docstring 自己寫了),S21 要求的「同輪所有席」與證據清單取自哪一輪的 rN-evidence.json 沒說。
- 查證:file: `scripts/lumos:41381`(`_disposal_security_step` 說明判定輪常是 delta 輪)、file: `scripts/lumos:1419`(閉包只收 report 與 snapshot)。
引句:「生效後的迴圈,處置閘與回放應讀帳上記的依據狀態,不受當下開關值影響」

**F3 S7 的「自動放行、不用逐條寫理由」與記帳寫側的處置全覆蓋與放行理由規則衝突**
severity: major
blocking: 是——spec 沒說自動放行的 id 在帳上落在 `accepted_set`、折入還是閘門讀取時的虛擬狀態,三種做法的回放行為不同。
- spec 段落:〈範圍〉3、S7、預期值表 S7。
- 問題:
  1. 寫側規定 `折入 ∪ 放行` 必須剛好等於 `findings_set`(scripts/lumos:21104),放行的每個 id 都要附非空理由,不多不少(scripts/lumos:21111)。
  2. 一條沒依據的原報 minor 若在 `findings_set` 裡,就必須被編排者列進 folded 或 accepted,而 accepted 要自己寫理由。spec 說「自動附理由、不用逐條寫」,卻沒說寫側這兩道檢查要不要放寬,也沒說是記帳時由 lumos 代寫進 `accepted_set`/`accept_reasons`,還是處置閘讀取時才把它當放行。
  3. 若是處置閘讀取時才算,理由字串與判法隨程式走,回放跟當下判法綁定,違反 S23 的「讀帳」。若是記帳時代寫進帳,則「只認 minor」的核對(`_mr_accept_errs` 要求每個放行 id 指回一條原報 minor 且一條原報只撐一個放行)與 `_mr_applicable`(「accepted 非空」才適用)都會被連帶觸發。spec 沒走過這條路。
- 查證:file: `scripts/lumos:21104`、file: `scripts/lumos:21111`、file: `scripts/lumos:41604`。
引句:「處置閘應把它當已放行並自動附理由」

**F4 `_REPLAY_ENGINE_REV` 是全域單一常數,spec 稱「舊輪不回溯」卻讓所有舊 golden 一律過期,回退時也沒處理改版**
severity: minor
blocking: 否——這是既有「制度過期」機制的已知取捨,只是 spec 沒交代 bump 的時間點與回退。
- spec 段落:〈範圍〉7、〈實務隱患〉自我治理、〈回退〉。
- 問題:
  1. `_engine_stale = g.get("engine_rev") != _REPLAY_ENGINE_REV`(scripts/lumos:1493)。bump 之後,所有迴圈(含生效日前、判法完全沒變的)的 golden 都變成「重算跳過」,只剩完整性檢查,要逐個 `--freeze --note` 重凍。這跟「舊迴圈不回溯」的說法不符,而且 bump 之後到重凍之前,舊輪的判法漂移偵測是失效的。
  2. spec 沒說是在上線(warn,判法沒變)時 bump,還是在改 block 時 bump。前者讓三個迴圈的 warn 期間所有 golden 平白過期,後者讓 warn 期間凍的 golden 在 block 後沒有版本區隔。
  3. 〈回退〉只講把開關切 off,沒講 REV 要不要退回。退回字串會讓 bump 期間凍的 golden 又變成「過期」。
- 查證:file: `scripts/lumos:1493`、file: `scripts/lumos:1522`、file: `scripts/lumos:20066`。
引句:「依據判讀、誤報紀錄與資安證據去向只套首筆帳在 `_REVIEW_BASIS_SINCE` 之後的代碼審迴圈,舊迴圈不回溯(比照 `_FINDING_SEAT_SINCE`)」

**F5 `_REVIEW_BASIS_SINCE` 同時當 token 前後比與 RETIRE-IF 的上線日,但 warn 期間不寫帳,證據包又由另一個開關獨立上線**
severity: minor
blocking: 否——只影響第二版決策用的量測口徑,不影響閘的正確性。
- spec 段落:〈範圍〉5、S13、RETIRE-IF、〈範圍〉7 的 warn 設計。
- 問題:
  1. 影響 token 的是 `evidence_pack.gate`(派工附不附證據包),`_REVIEW_BASIS_SINCE` 是依據判讀生效日,是兩個不同的開關與日期。
  2. 〈範圍〉7 規定 warn 三個迴圈內「帳上不寫判讀結果」。RETIRE-IF 的指標是「最後折入的發現當中源自證據包某一筆的比例」,需要帳上有依據狀態或來源,而 warn 與 off 期間帳上沒有這些欄位。
  3. 結果:前後各三個月的切點與「上線滿三個月」沒有對應的帳上資料來源,量不出 d3 要的比較。
- 查證:無需審材外佐證,以上全出自 spec 本身。
引句:「上線日是程式常數 `_REVIEW_BASIS_SINCE`(依據判讀生效日,〈範圍〉7),前後各取三個月比中位數與折入數」

已讀無 finding 的節:白話、為什麼、〈範圍〉1、2、4、6(鎖檔、快取 TTL、HOOK_BUDGET 60 秒乘 0.7 內層約 42 秒,以及 `_home_cache_read`/`_home_cache_write`、`report-normalize --items`、`.lumos/lint-project.json` 都查到存在)、〈實務隱患〉對外送出與資源、〈不做〉、〈舊否決比對〉、〈依據來源〉。

圖譜固定席判斷:
- `Systems/canary-audit` 的 ★INVARIANT★「second 紀錄純 telemetry、不影響 gate」與「record 成功等於落盤可讀回」:本設計未動 second 紀錄。新增的誤報紀錄與依據狀態寫進同一本帳,仍走既有 readback,不影響這兩條。
- `Systems/design-loop` 與 `Systems/bound-tests-gate` 的 INVARIANT:不影響。處置閘第五步只管設計審的條款綁定,本設計加的步驟只套代碼審。
- `Issues/hook卸載殘留註冊`、`Systems/hook逾時預算`、`Systems/lumos-cli-lifecycle`:spec 不改 `scripts/merge-claude-settings.py`,只引用 `HOOK_BUDGET`,不影響。

總結:最嚴重等級 major,blocking 共 3 條(F1、F2、F3)。
