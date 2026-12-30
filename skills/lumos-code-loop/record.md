# 記帳與問閘(lumos-code-loop 的一章)

折完、要記帳之前讀(第 6、7 步);處置閘過了、但之後又改過東西時,讀最後一節〈末輪修補複看〉。入口與其他章的目錄在 `SKILL.md`。

6. **記帳**:第 2 輪起載體席完成修補因果核對才帶 `--regression-set <id串|none>`(這輪哪些發現是上一輪修補造成的;判過且無回歸才寫 none)。仍有未判定因果時省略此欄，在 intake 留 finding ID、原因與證據，照共用範本 §3.1，不把未知填成 none；建議也帶 `--finding-kind`(文件、流程類的折入就不用寫修正紀錄;給了就要每條都標,少標會被擋並印出補齊後的寫法)。多席同輪時,處置清單(--findings-set/--folded-set/--accepted-set)只掛**一席**(彙整全輪 findings:全輪的 id 放進三個 set,但那一席自己的 `--findings` 仍填它報告的存活條數、不能多於它的報告),其餘席只記 --severity/--findings/--report——處置閘看到同輪兩筆帶處置清單就擋,帳本不能撤銷,只能換編號重記。`--folded-set`/`--accepted-set` 沒有就寫 none(等於空集合;none 不能跟其他 id 寫在一起)。拆包審(`freeze --split` 切的包)時 `--scope-lines` 與 `--snapshot` 填該席那一包、不是整份(填整份會被標 scope_oversize,撤不掉);`--reviewed` 則全輪一律填整份凍結快照的 sha256,填各席那一包會讓同輪指紋分裂、處置閘 G3 擋,帳一樣撤不掉。`--regression-set` 只收 code- 開頭的編號。**載體必帶 `--finding-seat <id>=<席名>`**(生效日見程式常數 `_FINDING_SEAT_SINCE`,起新開的代碼審迴圈;生效前開的照舊可不帶;沒帶 `--loop` 的載體不能帶):每條發現(含 `--refuted-set` 那幾條)各標是哪一席報的,同一條多席報就給多次;席名照那一席記帳時的 `--auditor` 抄,所以載體最後記——那一席還沒入帳、或席名抄錯,rc2 不寫帳並列出同輪現有的席名;給了就要涵蓋全集。派工與記帳的席名一律不帶輪次(寫 `正確性-sonnet`,不寫 `正確性r2-sonnet`),逐席沒用率才不會拆成好幾列;數字看 `lumos gov --stats` 的「逐席沒用率」段([[Projects/代碼審發現記出處席位_計劃]])。
   **依據判讀**(只留紀錄與提示,不改任何閘;[[Projects/記帳依據判讀與誤報紀錄_計劃]]):這輪產了證據包就每筆記帳都帶 `--evidence <路徑>#<sha256>`(值照 `evidence-pack` 印的 `LUMOS-EVIDENCE:` 那行冒號後面),工具逐條看席報告的發現有沒有寫 `依據:` 行並印處理提示:沒依據的 minor 照提示附理由放行或折、沒依據的 major 以上先機械重現、判不了的照原因處理;載體記帳時另印密鑰命中還沒有去向的編號。提示不擋記帳,放不放行仍照處置閘的規則。
   `lumos canary record none --loop <編號> --round rN --auditor <席> --severity … --findings … --findings-set/--folded-set/--accepted-set/--accept-reason … --refuted-set <id=理由,…|none> [--intake <rN-intake.md>] --finding-seat <id>=<席名> (每條各一個) --report … --snapshot … --spec <這一輪凍結的整份材料> --reviewed <它的 sha256> --scope-lines … --tokens <該席 tokens> --wallclock-min <該席分鐘>`。每個發現都有去向,blocker 只能折。載體席必帶 `--refuted-set`(編排者機械重現不到、沒折也沒放行的;none=0 條;非 none 帶 --intake,id 要在 intake 重現表同一列整字出現並有 HIT/MISS 字樣;id 不得同時在 findings-set)——缺了 rc2,而且被擋會留 blocked 事件在治理帳。`--finding-kind` 一個 id 一個旗標。
7. **問閘**:單席與多席一律 `lumos loop status <編號> --disposal --spec <凍結 patch> --repo <根>`(多席照步驟 6 的彙總記帳);code 迴圈輪內有 major 席時,原報 major 一律折;原報 minor 要放行,載體得帶 `--finding-source` 逐條指回席報告原條(做法見 `reference.md`〈major 輪放行原報 minor〉),沒帶就照舊整輪 accepted 必空;輪內有 blocker 席一律 accepted 必空;散文設計審不受此限([[Projects/代碼審minor解綁_計劃]])。架構對齊席與棧別檢核題對同一段給相反意見時,兩邊的發現都留、不挑邊:minor 可 accepted(同輪有 major 席時照上一句帶逐條來源),理由寫「張力已在表態 `<題目id>` 記錄(tension),人裁」——這不算壓掉;major 照舊只能折。`--gate --panel` 只供 2026-08-25 前已定錨 panel 帳的舊迴圈回放(新迴圈問了會被拒並指路);沒過回第 1 步。code 迴圈問閘尾不印「審查有沒有用」那行(數字照樣進 `lumos gov --stats`)。diff 命中宣告「UI 驗收」層的棧 → 用 Playwright MCP / claude-in-chrome 真開頁面跑驗收條款並截圖存證;起不了環境要明記原因,不得靜默跳過。

## 末輪修補複看
最後一席看過之後,程式、測試或手冊又變了,就要再開一輪看那些改動,不管最後一輪找到的是重大問題還是只剩小問題([[Projects/記通過認看過的內容_計劃]]、[[Projects/末輪修補複看_計劃]];三個分級都一樣)。前一輪有重大問題的叫複看,其餘叫補看,做法相同:
1. 先提交,再 `lumos loop next <編號> --spec <最後一輪已經記帳的材料> --repo <根>`(不是剛凍的那份,不然閘會判材料對不上)。它會印沒人看過的檔、凍結指令與派哪幾席。
2. 照它印的 `lumos code-loop freeze … --from …` 凍上次看過之後的改動。
3. 只派名冊列的席:standard 是單一審查員,high 是鏡頭1加資安,light 照舊那一席;複看輪與補看輪不派架構對齊(「每個分級都派架構對齊」的例外),看過之後才加的新檔請那一席順便對照鄰居做法。派工詞點名沒人看過的檔,另加範本 §3.1 末尾的補看輪專用段。
4. 記帳、凍結判定、問閘跟普通一輪相同,每席帶 `--tokens`:代價看 `lumos gov --stats` 的補看那一段。
- **省一輪的辦法**:補看只找到小問題時,附理由接受、不改程式就結束;改了就要再看一次。
- 上限後的第一輪不用人裁;再下一輪就要(`lumos loop cap-decision`),沒有人裁 `canary record` 不收新的一輪。輕量最多兩筆,再變就換新編號(原編號加 `-std`)開完整迴圈。
- **人裁接受風險只認當時那一版**:要接受的改動先提交再記人裁;之後只提交帳本或接主線不影響,又改程式就要重新人裁。
- 只接了新主線、自己沒再改:重記一次通過就好,不用補看。接的時候撞到、手動解過的檔要補看。
- 只動帳本、卷證、圖譜筆記不用補看;技能檔、專案指示檔要。還沒加進版控的新檔也算改動,先提交或拿掉。
- 記通過要在有審查帳的那個工作目錄做:換一份複本就沒有帳,三個分級都會擋。
