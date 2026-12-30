severity: major

## F1 舊計劃有舊兩節就「不出題」,會把進行中計劃現有的問題清單整份關掉
severity: major
blocking: 是
引句:「不出題;綁的測試不標暫定」
- **輸入**:〈Lumos自己打開秘密掃描_計劃〉。它是 `status: doing` 的舊計劃,有〈出處舉證〉,也有 `governance/spec-decisions/` 的 before、after 兩份清單。
- **現況**:我用唯讀方式呼叫 `_so_report`,它有測試寫死值的題 5+15 題,沒講定的決定 5+58 題。
- **照字面做**:〈舊計劃怎麼印〉那一列寫「不出題」。這 78 題全部消失,`--answer v-…/d-…` 會回「題號不在這次的清單裡」(`_so_answer_refuse`)。之後寫完程式列出的決定、「人說過不要這樣,現在還是這樣」也不再出現,`choice-points` 併題(`_sd_points` 讀同一份 `_so_report`)跟著空掉。
- **矛盾**:〈範圍〉4 與 Q12 只要求「那一節不再讀、條款標沒查」,沒有要求停止出題。測試寫死值與決定清單都不靠〈出處舉證〉。預期值表也沒有任何一列驗「不出題」。
- **最小修法**:拿掉「不出題」,只讓依附舊兩節的狀態改成「沒查」,v-、d-、g- 題照舊出。若本意是只不出「條款層級」的題,就逐類寫明。
- 佐證 file: `scripts/lumos:21800`、`scripts/lumos:22140`

## F2 空計劃從進行中名單拿掉,影響的不只條款
severity: major
blocking: 是
引句:「空計劃本來就沒有條款可給它們,只是名單上少一份」
這個宣稱跟程式不符,`guard["live"]` 的讀端還吃條款以外的東西:
- `_sd_points` 逐份讀 `live` 計劃的決定清單。`--decisions after` 的材料是原話加程式改動,不需要條款(手冊 05 明寫「不附條款」)。所以零條款的新計劃可以有清單和「人說過不要這樣」的題,被拿掉後就從 `choice-points` 安靜消失。
- `_choice_layer_plans` 在沒有 reach 時回傳整個 `live`。判讀材料附的是「條款、預期值表與正文」,第 2 層依據引的正是正文與〈需求原話〉,零條款計劃兩樣都可能有。拿掉後引不到。
- `choice-kill` 與 `choice-layer --template` 在 `live` 空時,會印「沒碰到任何進行中計劃……補 lands_in 或連結」。空計劃其實已經連到了,照做沒用;設計只規定了推送閘那一句訊息。
- 只要另有一份有條款的計劃,推送照過,使用者完全不知道少了什麼。
- **最小修法**:過濾只用在「算不算有規格」那一個判斷(`_choice_push_judge_round` 的 `_choice_push_no_plan` 入口),`live` 本身不動。或者明列每個讀端拿到哪一份名單,手動指令在「全是空計劃」時印同一句補救話。
- 佐證 file: `scripts/lumos:23165`、`scripts/lumos:113808`、`scripts/lumos:112056`、`scripts/lumos:113676`

## F3 「數到十份就交數字」沒有任何東西會去數
severity: major
blocking: 是
引句:「數到十份就交數字;改成擋的門檻先封存」
- 〈舊否決對過了〉靠這一句跟「先只印不擋沒人回頭」的舊否決做區隔。
- 設計裡沒有計數者:計劃全文沒有 `REVISIT` 行;`gov --stats` 不讀新事件(設計沒點名);doctor 不看;S3 只要求寫帳。
- 做法節又說擋不擋看另一批全新題的十份,「不是這本帳上的前十份」。`gate-rules.md` 沒寫誰、何時跑。Q6 的「前十份新計劃先只記誤擋」因此沒有落點。
- RETIRE-IF 的兩個條件(引句真但決定不了的列達兩成、主人連續十份沒看清單)同樣沒人量;「沒看清單」在帳上根本沒有欄位。
- **後果**:三個月後接手的人看到只記不擋,沒有任何提醒叫他回頭,「改成擋」永遠不發生。
- **最小修法**:加一行 `REVISIT:YYYY-MM-DD 跑封存門檻那十份並交數字`;RETIRE-IF 各條件寫明用哪個指令數。帳上事件若沒有讀端,就在 `gov --stats` 印一行累計幾份新計劃。

## F4 手冊、說明、提示詞與訊息只點名了一小部分
severity: minor
blocking: 否
引句:「改〈動工前〉那一段。主程式訊息裡教人填」
以下仍在教舊兩節或舊分類,設計沒點名:
- 給列決定那位 AI 的提示詞 `_SD_BASIS`,還要它引「AI 提案的編號(像 [P1])」。照引之後 `_sd_basis_label` 會標「不是人同意過的提案」。file: `scripts/lumos:22485`
- 手冊 05 在〈動工前〉之外的段落:第 13 行指令表(缺 `--decisions rows`、`--reply`、`--why`)、第 81 行(`--asked` 選項當依據要寫舉證表)、第 98 到 104 行(basis 引提案)。
- `skills/lumos-project-notes/commands/03-寫回圖譜.md:28`、`commands/INDEX.md:21`、`skills/lumos-design-loop/SKILL.md:15`。
- `docs/指令參考.md:69`、`docs/command-reference.md:69`、`README.en.md:313`(四類含 AI 提案人同意),以及 `spec-origin` 的 `--help` 文字(`scripts/lumos:120665`、`scripts/lumos:121761`)。
- 「無規格」的處置只教「補 lands_in 或連結」,沒教空計劃要補條款:`skills/lumos-code-loop/choice-points.md:33`、`skills/lumos-project-notes/commands/06-代碼審與推送.md:33`。
- `.rows.json` 要跟功能一起提交,設計與手冊項目都沒寫。沒提交時,推送端讀被推版本會當成沒人看過。
- **最小修法**:把上列寫進〈範圍〉6,並加「改到 `_SD_BASIS`」。

## F5 「表格格式不合」沒定義,跟 spec-origin 的讀法不同
severity: minor
blocking: 否
引句:「新計劃有〈預期值表〉時,接在」
- 既有的嚴格檢查 `_expected_table` 只要有一條新行為條款沒有列,就整份回 `None`(實測:S1 有列、S2 沒列,回「新行為條款 S2 在預期值表裡沒有任何一列」)。
- ⚠ 若實作沿用它判「格式」,風險低計劃的部分表格(本來就不要求每條都有列)會整段「沒讀」,寫錯的列在規格閘不被點名、帳上也沒有。`spec-origin` 用的是寬鬆的 `_so_table`,兩邊結論不同。
- 照抄骨架不填的調研或總路線計劃,每次 `spec-gate` 都會印格式不合(實測回「表裡至少要有一列資料」)。
- 做法節說「空白格由現有的表格檢查擋」,但風險低計劃不跑那道檢查。
- **最小修法**:寫明「格式不合」只指表頭、分隔列、格數。沒有資料列就不印。空來源格列進「看不懂」。
- 佐證 file: `scripts/lumos:17266`

其他各節:
- 〈白話〉〈需求原話〉〈為什麼〉〈生效日〉〈依據來源〉〈回退〉〈不做〉〈改掉的裁定〉〈停手點〉:以本鏡頭看已讀,無發現。
- 自動附加的節點只列了 `lands_in` 兩篇,沒有合約或事故節點。`Systems/規格閘` 裡「選擇點認人確認過也讀〈出處舉證〉」那行 WHY 要隨實作改掉,屬 `lands_in` 範圍。
- 實驗目錄 `/tmp/lumos-seat-work/預期結果寫是誰定的/整合-sonnet` 已刪。repo 沒有改動。

最嚴重等級 major,blocking 共 3 條(F1、F2、F3)。
