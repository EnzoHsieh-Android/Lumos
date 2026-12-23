---
name: lumos-project-notes
description: 專案知識圖譜(docs/{project}-knowledge/)的進場與讀寫——讀懂程式碼現況後,要補「為什麼這樣、邊界在哪、哪些不能改、會波及什麼」這類程式碼看不出的脈絡時用 lumos 查;改完 code 要寫回決策/驗證/合約;收工體檢。觸發:排查、理解既有系統、對外支援、查 DB、改名/刪除東西、開工掌握現況、收工寫回、問「圖譜有沒有記」。指令全集按情境分類在 commands/INDEX.md。
---
# lumos 專案知識圖譜——一頁手冊

圖譜記「為什麼、邊界、不能改的、驗過沒」;code 只記「現在長怎樣」。圖譜跟行為事實(測試、實際執行、生產觀測)對不上時,不自動信圖譜——查清哪邊錯,立一篇事故筆記。主工具 `lumos`(python3 零依賴,自動找 `docs/*-knowledge/`)。**別用 Grep/Read/Edit/Write 直接碰圖譜的 .md 開頭欄位**——會繞過自驗和防護;正文段落用 Edit 可以。

**實作要寫測試、修 bug、重構或接入測試品質工具時**：先讀 `commands/03-寫回圖譜.md`〈實作測試品質〉(共用規範的單一來源),再讀 `commands/test-quality-standard.md`(答案表先行、預期值不准照程式輸出改、各棧怎麼接工具與收證),兩份都要讀；依各棧 runner 提供獨立判準來源與相關故障證據；疑似綁死實作的行為測試再做保持行為的重構檢查。

**新模組要照 DDD 這類目標架構寫、不想被架構對齊席判成跟舊鄰居不一樣時**:抄 `commands/target-arch-ddd-template.md` 的範本開目標架構節點(Android 照 MVVM 加 DDD 寫:照 `commands/target-arch-android-template.md` 問人六個開關、跑 `lumos arch-template android` 產出節點與 Konsist 架構測試;C# 後端照分層加 DDD 寫:照 `commands/target-arch-csharp-template.md` 問人三題、跑 `lumos arch-template csharp` 產出節點與 ArchUnitNET 架構測試專案;前端專案的 API 層、domain、元件分層抄 `commands/target-arch-frontend-template.md`),宣告方式見 `commands/06-代碼審與推送.md` 的 `arch_targets` 那一列。

**指令怎麼找**:`commands/INDEX.md`——先看「grep 衝動對照表」,再按你正在做的事開十個子檔之一。下面只列每個階段最常用的。

## 1. 進場(每個子任務都重來,不是 session 開頭一次)

| 你在想… | 敲 |
|---|---|
| 這件事為什麼這樣 / 圖譜記了嗎 | `lumos search <詞>` → `lumos context <節點>`;0 命中先換同義詞;**中文概念之間加空白**(`作廢 收回 點數`,別黏成一句) |
| 動這段有什麼不能碰 | `lumos contracts <節點>` |
| 要讀全文再下結論 | `lumos show <節點>`(search 只給索引行;拿摘要判「沒記」以前真的錯過——值在筆記第 64 行,靠摘要判成沒有) |
| 篩條件(金流 / 未收案 / 連到 X) | `lumos query --tag 家族/值 [--active] [--linked <節點>]` |
| 開工掌握現況 | `lumos query --tag status/doing`;`lumos recent --days 7` |
| 圖譜空或稀疏(接手 brownfield) | 走節點還原 SOP:`commands/09-節點還原.md`(七步;需要才產節點、有就照慣例用) |

看到筆記有 `core_refs:` 或 `CORE:` → 權威在跨專案核心圖譜,改那邊(`lumos-core-knowledge` skill)。
**查得到才算先行**(Landmark 實測):0 筆看「逐詞覆蓋」標 ★ 的詞換同義詞,換三次再問人,別轉 grep;大節點先 `--brief`;單篇內部新舊打架時摘要有日期的 KEY 行 > 正文,衝突影響決策去 code 裁再回頭修。
**分清你在哪種 session**:本機 Claude Code(含手機/網頁遙控本機)有本機 git 憑證、能 push;網頁版 claude.ai/code 是雲端沙盒,對主分支沒 push 權、只能推 feature branch——「遙控」不等於「遠端版」,曾騙到 AI 一次。
被催「直接改、不用解釋」也一樣:不解釋可以,不查不行——改 code 前至少 `lumos impact --file <檔>` 一行。

## 2. 動手前

- 寫或改測試先讀 `commands/03-寫回圖譜.md`〈實作測試品質〉；先列輸入、預期結果、判準來源與應抓到的錯誤。

- `lumos impact --file <檔>` / `--diff <範圍>`:哪些筆記、驗證、決策會受影響(Edit 前 hook 也會塞一份,但只推你碰到的檔)。
- `lumos pitfalls --diff <範圍>`:風險分級;`tier: high` 要過代碼審(`lumos-code-loop`)。
- 要刪 / 改名東西:`lumos search <舊名> --code` 逐句判哪些筆記還在講它。
- 改了環境 / 流程 / 設定(版本、金鑰、hook、排程):`lumos stale --candidate --match <關鍵字>` 列出寫了「改到這個就該重驗」的驗證紀錄。
- 設計、spec、計劃一律寫成 `Projects/<主題>_計劃` 筆記(`type: project`),不寫到別的路徑;動筆前一行 `PRIOR-ART:`(最小解在哪層 / 世界解過沒 / 借用‧自建‧採用)。
- 計劃另有一節 `## 依據來源`:三欄表「機制 | 依據 | 出處」,一個機制一列。**機制**=換個值或換種做法,程式或流程的行為就不一樣的選擇(判法、門檻與數字、預設值、擋或不擋、插入位置、格式、生效日、刻意不選的做法);一個可以被單獨質疑「為什麼是這樣」的選擇算一列,同一個理由撐住的幾個可以併一列但機制欄都要寫出來。「依據」寫為什麼這樣定,「出處」寫讀者去哪查得到,至少含一種:①網址(`https://` 接含點的主機名);②反引號包住、repo 內存在的檔案(可帶 `:行號`;目錄、`..`、絕對路徑、還沒建的檔都不算);③存在的節點連結 `[[…]]`;④使用者原話「使用者 YYYY-MM-DD:「原話」」(冒號半形、全形或不寫都行,引號「」或 "",引號內至少 4 個字);⑤實測「實測 YYYY-MM-DD:做了什麼、得到什麼」(冒號後至少 4 個字,寫指令、卷證路徑或驗證紀錄節點)。機器只判有沒有可查的出處,支不支持依據、有沒有列全由設計審與代碼審席位判。計劃日期(created 與第一次進 git 取較晚者)在生效日之後的新計劃:規格閘缺節或有一列不合格就擋(不看風險高低、有沒有條款),推送前對這次改到的新計劃再查一次,健檢列出 todo/doing 裡不合格的;舊計劃只提醒。**三處分工**:`PRIOR-ART:` 記動筆前整份設計問過世界的取捨;審查收貨的〈先查世界〉(rN-intake.md 或計劃審計修正紀錄)記每輪查證的過程;〈依據來源〉表是每個機制「現在」憑什麼的唯一現況表——三處可以引同一個網址。審查輪折入新增或改動了機制,就在表裡補或改那一列。來由見 [[Projects/計劃依據來源必填_計劃]]。
- 計劃的 `## 範圍`(或 `## 做法`)用**頂層 `1.` `2.` 編號**寫要做的事(半形數字加半形句點加空白、不縮排;子項縮排歸上層;跨 `###` 子標題連續編號,子標題底下重新從 1 起算會被當重複)。每條條款在**定義行**寫 `[scope:N]` 指它驗的是範圍第幾項(可寫 `[scope:1,3]`;寫在續行、子項不算,規格閘會印 ⚠ 指出位置);不需要條款的範圍項在那一行寫 `[noclause:理由]`(至少 4 個字、要有實字,例:只改文件措辭)。範圍項可帶 `[[Systems/<家>]]`,選擇點存活時就能指回「這行屬於範圍第幾項、目前有哪些條款」。規格閘「範圍覆蓋」一行:新計劃(生效日 2026-12-15 起)範圍有一項沒條款也沒免條款、或 `[scope:N]` 指到不存在的項就擋(推送前對這次改到的計劃再查一次),舊計劃只提醒;`lumos spec-trace` 印每條的範圍回指與每項的條款清單。`[scope:]` 與 `[noclause:]` 不進條款指紋,補標不讓留痕過期;**但範圍項補 `[[Systems/…]]` 會進門的連結訊號與條款區塊指紋、`[noclause:]` 的理由字會被門的關鍵字掃到(例:理由寫「不涉及扣款」命中金流詞),可能讓門判高或風險低留痕過期——補完重跑 `lumos spec-gate <計劃>`**。來由見 [[Projects/條款回指範圍_計劃]]。
- **新需求先找要人決定的事,再動手**(情境出題,2026-10-12 對照實驗驗過,單源 [[Projects/後端工程提問與證據擴充_計劃]]):
  1. 先讀 README 與 repo 既有文件、筆記;裡面寫了答案的不要再問人,直接引用。
  2. 對照風險面(`lumos pitfalls <計劃筆記路徑> --stage <需求|架構|實作|驗證|效能|交付>` 會列出那一階段的;計劃提到前端字樣時多列前端面)找缺口;能自己查、能推得出、有安全預設的自己答並寫出處。
  3. 只把業務規則、成本、風險能接受到哪、做了回不去的決定、產品行為交給人;會擋住後面工作的、做了回不去的有幾題就一次問完,其他排後面,每題附建議答案。
  4. 題目用 `lumos question-add <計劃> "<問題>" --class <類> --stage <階段>` 寫進計劃開頭欄位 `pending_questions`(不寫正文;見 [[Projects/待決問題改存開頭欄位_計劃]]),可加 `--blocking` `--irreversible`;狀態取 待查/自答/待人/延後/已決/已驗,自答附 `--source`、延後附 `--reason`、已決附 `--decision "<節點>#dN"`、已驗再加 `--tests <條款綁的測試名>`;有答案了用 `lumos question-set <計劃> Q<n> status=已決 decision=#dN`。不可逆不得自答、阻塞不得延後(指令會擋);標阻塞的需求或架構題沒結,規格閘不放進實作。
  5. 要人決定的題沒回答前不寫程式。**一般專案沒人回答就停下來等,無人值守時也一樣**:標「還沒有人確認」不等於可以動工,停的是依賴那個答案的部分。改 Lumos 工具鏈本身時不用停:先自己查做法,帶依據決定。判不出是哪一種就當一般專案([[Systems/細節出處檢查]] 決策 d1)。
- **碰到登入、權限、付款、個資、上傳下載、對外呼叫、管理後台的功能，先登記資安護欄**（寫計劃時登記成候選、證據齊了改生效；沒登記的專案推送閘整個不判資安）：寫法、要哪些證據、哪些判斷要使用者用金鑰簽，見 `commands/10-資安護欄.md`。

## 3. 寫回(同一次工作內;pre-commit 擋「改 code 沒動圖譜」)

| 要做 | 敲 |
|---|---|
| 新筆記 | `lumos new <system\|issue\|verification\|project> <名>`;驗證紀錄加 `--plan <計劃> --systems <節點>` 自動雙向連 |
| 改狀態 / 日期 | `lumos set <節點> <欄位> <值>`(日期不加引號) |
| 加 / 刪清單項 | `lumos append <節點> <欄位> "[[x]]"` / `lumos remove …` |
| 摘要加一行 / 改一行 | `lumos summary-add <節點> "<一行>"` / `lumos summary-line <節點> "<舊片段>" "<新片段>"`(兩支寫前都跑提交時的筆記形狀檢查) |
| 記決策 / 翻案 | `lumos decision-add <節點> "<內容>" --decided <日期>` / `lumos decision-supersede` |
| 正文段落 | Edit;寫完 `lumos lint <節點>` |

**四條血換的開頭欄位鐵則**:① 多個連結一行一項,擠成一串會長假筆記 ② `summary: |` 區塊裡的 `[[連結]]` 不算連結,要關聯另放 list 欄位 ③ 值含「冒號+空格」要引號或區塊 ④ 同層不能重複鍵。用指令寫天生避開;手改才會踩。

**合約標記(動筆前掃一眼;不確定就不標,嚴禁看 code 反推)**:
```
KEY:★INVARIANT★ <業務合約,改=破壞性> [test:測試名] [audit:模型/日期] [kill:recipes] [residual:<資料夾>/<節點>#dN]
KEY:★DEBT★ <偶然行為,可改>
KEY:★IRREVERSIBLE★ <做了回不去> [rollback:decisions]     KEY:★CHECKPOINT★ <改了難救>(建議補 [rollback:])
```
- 綁測試 / 留審計走指令:`lumos guard bind <節點> "<KEY 片段>" <測試名>`、`lumos guard audit …`;裸合約 doctor 擋,未審計 pre-push 擋。綁之前對照 [[Systems/測試假綠形態]](最隱蔽的一型:現場根本走不到被測分支;修 bug 的翻紅測試要配一條「現場成立」的前置斷言)。
- `[residual:]` 是審計第 3 問的殘留(測試守不住、交給代碼審),只用 `lumos guard residual` 寫、先過 `guard residual-ask` 第二個代理;三種去向與規則見 reference.md〈[audit:] 獨立合法性審計〉。
- 外部不可逆(信已寄、下游已吃)用 `[guard:decisions]` 寫怎麼防重複。`[test:]` 只證程式對,「規則還符不符合業務」要人確認:`lumos signoff`。風險高計劃的預期值表另用 `lumos signoff <計劃> --expected` 簽(綁整張表的指紋,推送前規格閘會查;跟業務確認不同:它不寫 signed_off,AI 也能簽但照實記成 AI 簽)。
- 從 code 重建的筆記先 `lumos set <節點> regen from-scratch/<日期>`,每條主張標 `[src:]`/`[git:]`/`推測:`/`佚失:`;佚失就寫佚失,嚴禁編。

**摘要區塊**(Systems/Issues 必有):

**分類規則不在這裡**:摘要行怎麼分類(`WHY:` / `RULE:` / `PITFALL:` / `FACT:`)、每類同一行還要有什麼,**唯一來源是紀律範本 `scripts/templates/graph-discipline.md` 的〈寫筆記時〉那一節**,它會被注入每個專案的 CLAUDE.md,動筆時本來就在你眼前,直接看那份。
這裡刻意不放複本,也不要補一份:有第二份就會分岔,讀的人不知道信哪份。守衛查的是「不准有第二份定義」。


`TEST:` `VERIFY:` `DECISION:` `AUTH:` 照舊;Issues 另有 `FLAG:`(只收 TECHNICAL/DECISION/ORIGIN)。
**為什麼要分**:抄進筆記的現況描述會過期,而讀的人分不出哪句是脈絡、哪句是過期的現況——2026-09 受控實驗裡,圖譜刻意寫錯的現況描述會讓較弱的模型照抄,在同一行標「以程式碼為準」才收得回來;反過來,程式碼推不出來的規則,有筆記的那組才守得住。單源 [[Projects/Lumos定位_程式碼為主脈絡為輔_計劃]]。
**寫 RULE 卻寫不出退場條件**,就是還沒想清楚這條該不該立——跟承認風險要附重驗條件同一個道理。

**Issue 要四段齊**(這是「程式碼看不出的脈絡」最常落腳的地方,戊組實驗裡唯一有鑑別力的那題就靠它):① 症狀(看得到什麼) ② **根因**(為什麼會這樣,缺這段的 Issue 之後沒人敢動) ③ 現在怎麼繞 ④ 什麼條件算修好。已結案的 Issue 正文第一段要有結案橫幅並標明「以下是當時的排查紀錄,不是現況」(status 在開頭欄位,`show --body-only` 看不到,讀者會把修好的當現況)。
**每支檔有家**(2026-09-11,提交前與推送前擋新違規,舊帳看 `lumos doctor` 的 S8–S10;單源 [[Projects/每支檔有家_計劃]]):① 每支程式檔要有一篇管它的 Systems 節點(about_code 列了它);新開用 `lumos new system <名> --code <檔> … --responsibility "<負責什麼、不負責什麼>"`,一個模組一篇 ② 節點只准用反引號寫自己家的檔,別人的檔寫成那支檔的家的 `[[連結]]`(寫了別人的檔名,改那支檔時就推出這篇,這就是節點長成一篇包全部的成因) ③ 改了程式要寫說明,寫進改到那支檔的家;要往圖譜寫說明,改到的每支檔都得先有家 ④ 新開的節點一律寫負責範圍,舊篇管超過 3 支檔也要 ⑤ 計劃寫 `lands_in`(現況落在哪幾篇,或新開哪一篇),設計審出口會看。
**標籤**:`type/` `status/`(值域 lint 硬擋)、`priority/` P0–P3、`scope/`(一篇一個主類;值域專案在 `.lumos/config.json` 宣告了 lint 才唸;feature/ area/ 已停用)、`risk/` 金流‧對外送出‧不可逆‧守衛面、`flag/`。

**決策與驗證**:重大決策填四欄(context / alternatives≥2 / why_chosen / trade_offs),缺資訊問人不編。驗證紀錄填 `valid_under`(前提)與 `revalidate_when`(何時重驗),用 `plan_refs` 指回計劃;正文有只是指路、沒驗的功能連結時,開頭欄位寫 `system_refs` 列真的驗了的;漏掛 `lumos sync-verified-by --apply`。計劃結案前 `lumos spec-trace <計劃>` 看哪些條款沒人認領。

**承認風險的鐵則**(Enzo 2026-08-22 裁,2026-09-30 改寫法):筆記或訊息裡寫「沒機械守衛 / 只提醒不擋 / 單次量測 / 這數字是拍的 / 還沒有 X」這類會過期的承認句,**把那一句本身搬成獨立一行回頭條件、原行刪掉那一句**(驗證紀錄的 revalidate_when、週報也是回頭看的地方);寫不出重驗條件的,就是該處理不該承認。**回頭條件要接電**(2026-08-31 回訪案):帶日期的寫 `REVISIT:YYYY-MM-DD 一句要做什麼`(doctor 到期會唸、逾 14 天沒人動升級週報);綁事件的寫條件式 `REVISIT:[when-file:路徑][by:YYYY-MM-DD] 一句要做什麼`(事件發生那次推送會被點名、預設擋下;例外是 `[when-changed:路徑::名稱@指紋]`,綁的程式本體改了只點名不擋;六種鍵怎麼選見 commands/03-寫回圖譜.md)——純散文=52 件盤點實證的死文。原句照留、旁邊另寫一行的形狀,條件成立時被改的只有旁邊那行,句子照樣過期;提交時新寫的「還沒有/尚未…」句沒搬出來,筆記形狀擋會印提醒(不擋)。回頭條件寫在句子中間不會被讀(新寫的提交時擋);不用再回頭就在那一行加 `[closed:日期 理由]`(見 commands/03)。

## 4. 收工

1. `lumos lint <每篇動過的>` → `lumos doctor`(紅的段先修;`--verbose` 看全部提醒)。
2. 計劃轉正或收尾後:跑 `lumos drift scan`,有列出的照它印的 `lumos drift fix` / `lumos drift ack` 處理(細節見 commands/04)。
3. code 有「拿掉 / 反轉」的改動:把那些名字逐個 `lumos search <名> --code`,逐句判筆記還成不成立,不成立當場改或標作廢。動到畫面 → 補可重放的 UI flow 並 `[test:<平台>:<flow>]` 綁回(缺畫面測試工具時先列出要裝什麼、人同意才裝,見 `reference.md`〈`lumos guard`〉的「工具缺席」;沒裝置或沒同意就明寫「未驗+原因」);Android 專案有 `e2e` 段時,flow 登記進 `e2e.features`,開發中 `android-e2e-run.sh --changed` 驗、推之前整套跑(lumos-android-evidence〈端到端驗收〉)。
4. 圖譜實質更新後:派乾淨 agent 只讀圖譜還原脈絡,對不上就補到一致,留痕 `lumos self-audit <節點>`。
5. push 後(專案有宣告 ci 區塊才有):`lumos ci-wait`,紅就當輪修,修不完要在收尾明講。
6. 跨 session 傳訊只傳「指標+觸發」(我動了哪篇、你去讀哪篇),不傳內容本身;規則權威在圖譜不在誰的記憶。

## 再深一層(按需開,別一次全讀)

| 要做 | 開 |
|---|---|
| 某個指令的旗標與用法 | `commands/0N-*.md`(INDEX 指到)或 `lumos <cmd> --help` |
| 合約鏈深規、[audit:] 五問、guard 工作流、防帶風向 | `reference.md`〈★INVARIANT★ → `[audit:]` 獨立合法性審計〉〈★INVARIANT★ → `[test:]` 綁定〉〈`lumos guard`〉 |
| 決策四欄完整版、驗證紀錄完整規格、同步規則 | `reference.md`〈Properties〉〈同步規則〉 |
| 開頭欄位鐵則、標籤家族、摘要區塊、結案橫幅、退場自問、跨 session 傳訊、CI 細則全文 | `reference.md`〈開頭欄位與標籤〉〈摘要區塊〉〈同步規則〉〈跨 session 傳訊與 CI〉 |
| 自足性審計 prompt、交叉審計變體 | `reference.md`〈圖譜更新後：Sonnet agent 自足性審計〉〈變體 B：圖譜×程式碼交叉審計〉 |
| maestro UI flow 派工要求 | `reference.md`〈產 maestro UI flow 的派工要求〉 |
| 資料夾位置 | `docs/{slug}-knowledge/{Projects,Systems,Issues,Verification,MOC}`;某主題 >5 篇建 MOC |
