severity: major

我只讀了凍結快照,對照程式碼用臨時 repo 實跑 `push-range`。臨時 repo 在 `/tmp/lumos-seat-work/design-代碼審收尾順序/邊界-sonnet/r`。交叉引用:計劃 related 與 lands_in 引的 9 篇筆記全部存在;計劃引的既有符號都找得到(`_BOOKKEEPING_FILES`、`_BOOKKEEPING_DIRS`、`_codeloop_bookkeeping_code`、`_fix_item_record`、`_FIX_CHECK_CATEGORIES`、`_lens_default_remote`、`_drift_empty_tree`、`note-audit-reread.md`、`t_prepush_interrupt_stops_every_gate`)。`_FINISH_ORDER`、`_finish_order_hint`、`_kt_sit_shift_evidence` 與各 `t_…` 測試是這份計劃要新增的,目前不存在,這是合理的。

## Findings

### F1 舊值本機找不到(force-push 後沒 fetch)改走 push-range,範圍縮成只查最後一個提交
引句:「先前已推的提交在那次推送時已經判過,這次再判一次只會多擋、不會少擋自己的改動。」
severity: major
blocking: 是——照字面實作會讓這個形狀從「空樹全掃」變成「只掃最後一個提交」,實作者會做出少擋的壞系統。
- spec 位置:範圍 1、做法 1、〈實務隱患・守衛面〉(「只會多擋、不會少擋」)、〈舊否決比對〉。
- 例:本機沒有遠端舊值 `1111…`,且沒有任何主線候選(遠端沒 main/master、或剛好推的就是 main)。
  - 今天的掛鉤用 `pp_range_for`,結果是 `空樹..頂端`,全掃。
  - 照 spec 拿掉「全零才問」之後,`_push_range_start` 的舊值找不到分支會走 `_push_no_mainline`,退到頂端的第一個父提交。
  - 實跑結果(我的情境 C):`起點——…遠端舊值在本機找不到:從頂端的第一個父提交 2475d77d9454 算,只查最後一個提交`,範圍是 `f3..f4`,f1、f2 全部免審。
  - 有主線候選時(情境 B)會從分岔點算,比空樹窄但仍涵蓋分支自己的提交,可以接受。
- 應該怎樣:
  - 掛鉤的條件改成「全零,或舊值本機找得到」才問 push-range;舊值找不到維持 `pp_range_for`(空樹)。
  - 或者在 `_push_range_start` 對舊值找不到而又沒有主線時回空樹。
  - 不管選哪個,〈實務隱患〉那句要改寫,〈舊否決比對〉要補列。
- 佐證:
  - file: `docs/lumos-toolchain-knowledge/Projects/新分支首推會擋的閘改用真起點_計劃.md:34`。舊計劃〈不做〉明寫「遠端舊值本機找不到(force-push 後沒 fetch)、推標籤——照舊從空樹算(寧可多擋)」。
  - 同一份舊計劃 summary 的〔不選〕與 r2 紀錄也寫了:「遠端舊值找不到也走它(設計審 r2 兩席實跑:找不到主線時退到只查最後一個提交,比今天的空樹鬆)」。
  - 這條新計劃的〈舊否決比對〉四條都沒列它,屬於推翻舊否決卻沒承認。
  - file: `scripts/hooks/pre-push:50-52`。hook 註解寫明這個形狀是「保守掃全部,放行會讓推新分支變成穩定繞法」。
  - file: `scripts/lumos:73025-73036`(`_push_no_mainline`)是縮窄發生的地方。

### F2 本機 check 取「上游」當舊值,上游是主線本身時範圍是主線新提交的反向差
引句:「`HEAD` 是分支時,取 `<分支>@{upstream}` 的提交當舊值(沒有上游給全零)」
severity: major
blocking: 是——常見形狀下本機 check 與 pass 會把主線的改動算成分支刪掉的,實作者會做出會誤擋的壞行為。
- spec 位置:範圍 1、做法 2(「取 `<分支>@{upstream}` 的提交當舊值」)、〈實務隱患・本機 check 會變嚴〉。
- 例:`git switch -c f origin/main`(或 `worktree add -b f <路徑> origin/main`)會讓 f 的上游自動設成 `origin/main`。之後主線前進到 m1、f 還在 m0 上。
  - 照 spec 算:舊值是 `origin/main` 的 m1,分岔點是 m0,m0 是舊值的祖先,於是回舊值 m1。範圍是 `m1..HEAD`。
  - 實跑(g2 分支,上游 `origin/main`):`起點——一般增量推送:從遠端舊值 751ac52…`,起點正是 `origin/main`。
  - 而工具用兩點樹差:`git diff --name-status main..g2` 的結果是 `A g2f` 與 `D m1`,主線的新檔被當成分支刪的。
  - 目前的 `_codeloop_default_base` 走 merge-base m0,不會有這個問題。
- 應該怎樣:上游只在它是 HEAD 的祖先、或上游分支名等於目前分支名時才當舊值;否則當作沒有上游(全零)。要補「上游是主線」這個形狀的測試。
- 佐證:file: `scripts/lumos:73013-73015`、`scripts/lumos:73286-73300`(`_push_pick_base` 在每個分岔點都是舊值祖先時回舊值,不檢查舊值是否為頂端的祖先)。

### F3 `carried_from` 從樣板到寫帳的路徑沒有定義(P4 成立)
引句:「表態紀錄加 `carried_from`(只有 `--carry --branch` 跟寫入分支不同時寫);`_kt_bj_read` 多收一個後備分支參數」
severity: major
blocking: 是——做法 6 沒有資料來源,實作者必須自己發明介面。
- spec 位置:範圍 4、做法 6、S14。
- 問題:
  - `--dispositions-template --carry --branch f` 只印 JSON 到 stdout。
  - `code-loop dispositions <檔>` 是另一個行程,它只看得到檔案,沒有旗標說這份樣板來自哪個分支。spec 說「只有 `--carry --branch` 跟寫入分支不同時才寫」,但寫帳端比對不了。
- 往樣板裡塞欄位行不通:`_dispositions_validate` 把頂層每個 key 都當題目 id 驗,多一個 `carried_from` 會被判形狀不對。
- 還有三處規則是空的:
  - 作者重寫一份沒帶 `--carry` 的表態,欄位會掉,盲判跟著掉。
  - 後備是按「段」還是按(段,列)判缺票,spec 寫「某段」,但程式的 `cells` 是按列(`_kt_bj_check` 的 `cells.get(seg).get(rid)`)。
  - 後備能不能連仲裁票一起沿用,以及能不能一路鏈到更遠的分支,都沒寫。
- 應該怎樣:選一種並寫進做法,例如 `code-loop dispositions --carried-from <分支>` 旗標,或樣板內每題多一個 `carried_from` 欄位並同步放寬驗證;順便把上述三點寫明。
- 佐證:file: `scripts/lumos:87089-87120`(`_cmd_codeloop_dispositions`)、`scripts/lumos:87202-87215`(`_dispositions_validate` 逐頂層 key 驗證,見其呼叫端)、`scripts/lumos:79209-79230`(`_kt_bj_check`)。

### F4 情境證據平移用「窗口起點差」,但段身分不含命中窗(P5 成立)
引句:「段身分是段內容雜湊,段內相對位移精確」
severity: major
blocking: 是——會把 evidence 平移到錯的行還能過檢查,實作者會做出靜默錯誤。
- spec 位置:範圍 3、做法 5、S7、〈白話〉規則 3、WHY 第三行(「段身分是段內容雜湊,…段內相對位移精確」)。
- 問題:
  - 段身分的輸入是 `(rel, raw 材料文字, rows, 出現序號)`,其中 `raw` 是宣告材料範圍。
  - 而 `where` 的 start/end 是 `首個命中行 − CTX .. 末個命中行 + CTX`。命中行來自「這個範圍內的新增行」(hunks),會隨範圍變。
  - 例:功能分支範圍內新增行命中第 5、40 行,合回主線的範圍只新增第 40 行。材料文字一字不差,段身分相同,但窗口起點差 35 行,實際位移是 0。照 spec 平移,evidence a.kt:55 會被移到 a.kt:90 之類的錯行。
  - 反過來平移後落點可能超出新窗,範圍 3 沒寫「落點不在新段就清空」,check 會擋,但訊息不是 spec 說的「要重填」。
- 應該怎樣:
  - 平移基準改用材料起點(`sg["material"][0]`)。舊答案只有 `where` 讀不到舊材料起點,所以必須把舊材料起點(或相對材料的行偏移)也存進紀錄。
  - 或者:平移後落點不在新段範圍內就清空並加 note;另外用新檔該行的文字比對舊行文字,不符就清空。
- 佐證:file: `scripts/lumos:43637-43665`(`_kt_sit_file_segments`:`seg_id` 的雜湊輸入,以及 `start, end = first−CTX, last+CTX`)。

### F5 盲判預設範圍與 check 的預設範圍在「推主線」形狀會分家(P3 部分成立)
引句:「樣板是從別的分支 `--carry` 來的就在紀錄記 `carried_from: <分支>`」
severity: minor
blocking: 否——只影響在主線上不帶 `--diff` 跑盲判的人,沿用範圍 4 前提的路徑不受影響。
- spec 位置:範圍 1、做法 2、S3 的在主線三種形狀。
- 判定:
  - 在功能分支上,`_codeloop_disp_range` 會把非主線分支的表態範圍改成 `merge-base(主線, 版本)..版本`,不受 check 的 `diff_range` 影響,所以功能分支上 P3 不成立。
  - 在 main 上,`_codeloop_disp_range` 原樣用 `diff_range`。這時 check 會走空樹或 `舊值..HEAD`,而 `_kt_bj_segments` 不帶 `--diff` 時仍走 `_codeloop_default_range`(含本機 main,等於 HEAD)得到 None。手動跑盲判就會是「算不出改動範圍」。
- 應該怎樣:做法 2 與手冊要寫明在 main 上跑盲判一律帶 `--diff`;或讓 `_kt_bj_segments` 的預設範圍走同一份算法。
- 佐證:file: `scripts/lumos:79296-79312`(`_codeloop_disp_range`)、`scripts/lumos:79538-79547`(`_kt_bj_segments`)。

### F6 S16 預設了結論,範圍 10 沒承認既有計劃已在處理同一件事
引句:「重現不出來就在這篇寫明條件、該條款改記成既有行為守住。」
severity: minor
blocking: 否——處理流程本身合理,只是條款措辭與先前資料沒對齊。
- spec 位置:範圍 10、做法 12、S16、預期值表 S16。
- 問題:
  - S16 寫死「應不要求重新對照」並綁了測試名 `t_reread_merged_main_no_reask`,但範圍 10 又說重現不出來就「改記成既有行為守住」。兩者矛盾。
  - 驗收條款不該先把可能不成立的結論寫成條款。
  - 另外 `Projects/回頭重讀指紋不因主線前進失效_計劃` 已經有一套 v2 指紋,宣稱主線怎麼改都不影響,spec 沒提這份計劃。
- 應該怎樣:S16 改成條件式,例如「重現成立時才有該條款,重現不成立時改記既有行為」;並引用上述既有計劃。

### F7 其他小項
引句:「在主線上、遠端還沒有主線時,本機 check 原本印「merge-base == HEAD」放行」
severity: minor
blocking: 否——文件精度問題,不影響行為。
- 〈實務隱患・本機 check 會變嚴〉只講「在主線上、遠端還沒有主線」。沒有遠端的本機專案在 main 上,過去 mb==HEAD 或無 merge-base 放行,改後會從空樹算。此外「上游是主線」(F2)與「在 main 上且有上游但領先」這兩個形狀都沒列。
- 範圍 1 說「本機主線沒有未推提交時,跟推送算出同一個起點」,但 S3 只測三種形狀。沒有上游的分支(舊值給全零)與上游不是同名遠端分支的形狀沒有測試條款。

## 四項必判(A–D)

### A 推送範圍一律從分岔點算:有洞
- 多擋(實跑確認):
  - 功能分支合過主線後的第一次重推(我的情境 G),範圍從遠端舊值..頂端變成 `m1..頂端`。
  - 分支自己先前已推且已審的高風險提交會再判一次。
  - 使用者要為新的合併頂端重跑 `code-loop pass`(留痕綁 sha,合併改了程式)。
  - 這點 spec 已承認,但它沒講使用者的多做工作是重做 pass 與表態。
  - 合併後的下一次推送回到舊值(情境 H,舊值是 m1 之後的合併頂端,分岔點是舊值祖先),不會重複多擋。
  - 疊分支(情境 E)沒有被影響。
- 少擋:
  - 舊值本機找不到(F1)。這個形狀 spec 沒承認。
  - 其餘合過主線、rebase 後強推等形狀,新範圍是舊範圍加分支自己已推的提交、減主線帶進來的,沒有少擋分支自己的新改動。「只會多擋不會少擋自己的改動」對這些形狀成立。
- 非主線的頂端已在主線上時(情境 J):`tip..tip` 空範圍,整條推送放行,與舊行為相同。

### B 本機 `code-loop check` 在不同形狀變嚴/變窄
- 在 main 上,遠端沒有主線、或沒有任何遠端:原本「merge-base == HEAD」放行(或無 merge-base 放行),改後空樹全掃,使用者會看到擋下與一大串缺口。對推 main 來說合理,對純本機專案是新的擋。
- 在 main 上,遠端有 main、本機領先:改後範圍是 `origin/main..HEAD`,合理。
- 有上游的功能分支,未合主線:範圍縮成 `上游..HEAD`(只看未推提交),比原本整條分支窄。這與推送閘看的一致,但 spec 沒寫(P2 成立,屬變窄);不過 `code-loop pass` 的 mech_only 與 check 看同一段,留痕仍綁 sha,所以不致放過沒審的東西。
- 上游是主線(F2):變成反向差,誤擋。
- 分離 HEAD:照舊,沒有變化。

### C 合回主線時沿用盲判:沿用條件夠不夠嚴有洞,但沒有讓「沒被盲判過」的材料放行的路
- 條件:段身分 = `(檔, 材料文字, 列, 序號)` 的雜湊,材料一字不差才相同,所以不會把沒被盲判過的內容放行。
- 缺口全在定義層:`carried_from` 的資料路徑(F3)、粒度(段或列)、仲裁票是否沿用、鏈式沿用。
- 作者可以自己改答案去配合後備分支的第一盲判票,但盲判是獨立判斷材料,不受作者答案影響,不是漏洞。

### D 範圍 10 的處理方式:合理但條款預設結論(F6)
- 先重現、再決定要不要改指紋的流程是合理的。
- 我推的可能根因,未實跑,標 ⚠:
  - `_note_reread_fp_base` 用 `_lens_default_base(include_local=False)`,只看遠端追蹤 ref。使用者合進來的若是本機 main 或尚未 fetch 的主線,分岔點仍停在舊的追蹤 ref,`bp..tip` 的 diff 就帶進主線對同一檔的改動。
  - v2 指紋是「about_code 檔在 bp..tip 的改動指紋」,所以主線改的 `h` 會讓 `a.py` 的 diff 內容與 hunk 切分不同,指紋變了,回頭重讀就要求重新對照。
  - 既有計劃的〈已知會變的情形〉也寫了「遠端追蹤 ref 比分支裡含的主線舊時,分岔點落在舊的追蹤 ref,指紋跟著變」。
  - file: `scripts/lumos:59842-59880`(`_note_reread_fp_base`),file: `docs/lumos-toolchain-knowledge/Projects/回頭重讀指紋不因主線前進失效_計劃.md:53`。
  - 若是這個原因,修法比改指紋更簡單:把 `include_local` 或追蹤 ref 的陳舊檢查接起來,並在重現測試裡造「本機 main 領先追蹤 ref 後 merge」的形狀。

## P1–P5 判定
- P1:成立,即 F1。嚴重度 major,與「只會多擋不會少擋」矛盾,並推翻舊〈不做〉而未列入〈舊否決比對〉。
- P2:成立,屬變窄但設計上有意,spec 沒寫。我另查到更糟的 F2(上游是主線)。
- P3:部分成立,即 F5。功能分支上有 `_codeloop_disp_range` 兜底不成立,main 上成立。minor。
- P4:成立,即 F3。major。
- P5:成立,即 F4。major。

## 各節
- 〈白話〉、〈為什麼〉、〈用詞〉、〈不做〉、〈回退〉、〈依據來源〉:已讀,除上述外無 finding。
- 範圍 2、5–9、做法 3、4、7–11、13、14:已讀,無 finding。我只核對了引用的符號與檔案存在,沒有逐條實跑。
- 實務隱患各類:
  - 守衛面:有洞(F1、F2)。
  - 本機 check 變嚴:有洞(F2、F7)。
  - 時間:無,單次 push-range 實測約 0.8 秒,spec 已量。
  - 盲判沿用:有洞(F3)。
  - 舊版混用:無,舊掛鉤只在全零時問 push-range,新掛鉤對舊 lumos 有 `push-range`,但舊 lumos 若沒有它會退回 `pp_range_for`,維持今天的行為。
  - 金流、對外送出、不可逆:無,只改本機判定,與 spec 所寫一致。

最嚴重 severity: major,blocking 共 4 條(F1、F2、F3、F4)。
