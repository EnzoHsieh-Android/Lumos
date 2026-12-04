severity: minor

接手手冊與筆記這一包沒有 blocker 或 major。我對照了 `scripts/lumos`、`scripts/hooks/pre-push` 與 diff,以下幾點成立:

- 兩份手冊〈收尾順序〉的八步短句跟 `_FINISH_ORDER` 逐字一致。
- 五處印「收尾順序」的位置跟程式相符:放行(45907)、`reread-prepare`(61249)、`reread-check` 擋下(61635)、`code-loop pass`(76973)、表態過期(87795)。
- `reread-prepare` 印預設報告路徑、`reread-record` 的 `--report` 改選填,程式都做了。
- 檔頭常數 `test-gap`、`carried_from`、`_kt_sit_shift_evidence` 與各筆記引用的 20 支測試名都存在。
- Issue 結案「修法」節寫的內容,程式裡都找得到。
- 筆記寫法沒有違反專案 CLAUDE.md 的摘要行前綴與必有鍵規則。

圖譜鏡頭:這次鏡頭計算超時,沒有附固定席,我自己對照牽連到的筆記判斷。
- 唯一帶 ★INVARIANT★ 的是 `bound-tests-gate` 那條(合約綁的測試真跑)。本機不帶範圍的 check 範圍變窄,仍只落在「diff 算不出就不擋但寫帳」的既有分支,不破壞該合約。
- `pitfalls-code-loop`、`棧別提問表態閘`、`存量漂移守衛` 等新增的 WHY 都沒有改動既有合約行。
- 沒有「這次新增的殘留」段,不需逐條答。

推送範圍會不會變鬆:這包不含程式碼 diff,我只看了 `pre-push` 的範圍邏輯,沒逐形狀實跑。就我讀到的,改動只讓範圍變窄到「分岔點」或維持遠端舊值,遠端舊值找不到仍走空樹。這部分請程式碼那包的席位實證。

### F1 收尾順序第 5 步「折入後回第 3 步」跳過了第 1、2 步,跟 06 自己的回頭重讀說明矛盾
severity: minor
blocking: 否
file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:67`、`skills/lumos-code-loop/SKILL.md:24`、`skills/lumos-project-notes/commands/06-代碼審與推送.md:114`
引句:「5. 審查迴圈與折入——折入改了非簿記檔、或要再壓提交,回第 3 步」
場景:審查折入改了 `scripts/lumos` 某函式,而這條分支先前已改過管它的守檔筆記。按手冊回第 3 步(壓提交),接著第 4 步重表態、第 6 步 pass、第 7 步提交帳本、第 8 步推送。但同一份 06 第 114 行寫「你自己的改動變了……就要重判」,所以推送時 `reread-check` 會再擋。照判定改一句筆記又讓表態與留痕過期,又重來一輪,正是這個計劃要避免的來回。折入新增的選擇點或新增告警也屬第 1 步。`_finish_order_hint` 印的句子「第 ⑤ 步折入改了非簿記檔、或要再壓提交,回第 ③ 步」同樣少講。
重現:未能重現,只靠讀手冊與程式推得,所以降一級標 minor。⚠ 請編排者判:折入改了碼時是否該回第 1 步。

### F2 〈收尾順序〉第 1 步把「情境段放行」排在表態之前,但情境段放行要到第 4 步才會遇到
severity: minor
blocking: 否
file: `scripts/lumos:45907`(程式自己印「情境段放行多半在第 ④ 步表態時才遇到」)
引句:「改碼、選擇點處置與放行——`lint-waive` 的放行(選擇點、情境段、新增告警)寫進放行檔,放行檔不是簿記檔,要在表態之前提交」
場景:三個月後的人照手冊,在第 4 步表態、盲判時才碰到情境段需要放行。手冊的第 1 步說放行要在表態前提交,看起來像自己做錯了順序。實際程式的說法是「放行並提交之後要重表態,已記的留痕也要重記」,手冊兩份都沒講。
重現:閱讀可驗證,對照 `scripts/lumos:45908` 附近的輸出。

### F3 計劃〈範圍 10 診斷結果〉仍是佔位句,診斷結論只在卷證裡
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/代碼審收尾順序_計劃.md:260`、`governance/review-reports/design-代碼審收尾順序/scope10-diagnosis.md`
引句:「(實作時填:三種形狀各一行,寫重現測試名與會不會重問。)」
場景:驗收條款 S20 是 `[manual:看本篇〈範圍 10 診斷結果〉有三種形狀各一行結果與重現測試名]`,節內容卻還是這句佔位。實際結論(今天的現象最可能是 (b),屬既有設計刻意多擋)只在卷證 `scope10-diagnosis.md`。接手者讀計劃節點會看到空節,查不到為什麼不另開 Issue,而卷證是簿記目錄、日後可能被清。
重現:`grep -n 實作時填` 該計劃檔,第 260 行命中。

### F4 06 手冊的 push-range 說法與實作不符,舊的 push-range 列也沒更新
severity: minor
blocking: 否
file: `scripts/lumos:86686`、`skills/lumos-project-notes/commands/06-代碼審與推送.md:54`
引句:「推送前會擋的範圍、本機不帶範圍的 `code-loop check` 與 `code-loop blind-judge --template` 都問同一支起點(`lumos push-range`)」
場景:本機的 `_codeloop_default_range` 呼叫的是內部 `_push_range_start`,舊值取本機的遠端舊值(`@{push}`),另加本機 main/master 當候選。它不跑 `lumos push-range` 這個指令。照手冊敲 `lumos push-range --diff <舊值>..<頂端>` 想重現本機 check 的範圍,會因舊值與候選不同而得到不同起點。
同一包裡 06 第 54 行的列標題仍是「推新分支時,推送前的閘拿哪一段當這次的改動?」,沒反映「一般增量、合過主線也問 push-range」。
另外,手冊和計劃〈天花板〉第 4、5 點(本機主線領先時、功能分支推過之後,本機 check 比推送窄,要看整條分支得帶 `--diff <分岔點>..HEAD`)沒有寫進任何手冊。
重現:閱讀可驗證。

### F5 新寫的驗證節點有一句指不到東西的「上面列的」
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Verification/代碼審收尾順序首輪自我變異.md:5`
引句:「revalidate_when: 改到上面列的判斷函式或那幾支測試時」
場景:這個節點上方沒有任何函式或測試清單,重驗條件指向不存在的東西。內文最後的測試名都在括號裡(`t_blind_judge_follows_carried_branch` 等),但沒有單獨列成「判斷函式」清單。接手者無法判斷什麼改動該觸發重驗。
重現:閱讀可驗證。

另有一條沒附引句、不算正式 finding,請編排者自查:`scripts/lumos:76972` 的訊息「範圍是跟主線的分岔點到 HEAD」,在這次改動後對已推過的分支不再準確(範圍變成「本機的遠端舊值」到 HEAD)。這行不在我的這一包 diff 裡。

最後一行:max severity = minor
