---
type: project
status: doing
created: 2026-12-16
updated: 2026-12-16
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/guard-kill
  - Systems/test-profile-multiplatform
  - Systems/棧別提問表態閘
  - Systems/規格閘
related:
  - "[[Projects/Android多模組支援總路線_計劃]]"
  - "[[Projects/多模組依模組選測試指令_計劃]]"
  - "[[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]]"
  - "[[Issues/多模組專案只能設一條測試指令]]"
  - "[[Verification/Android多模組實驗專案實跑基線]]"
  - "[[Verification/多模組依模組選測試指令實驗專案實跑]]"
---
# 選擇點與人裁依模組換指令_計劃

白話:前半([[Projects/多模組依模組選測試指令_計劃]])讓設定可以寫一張「哪個模組資料夾用哪條測試指令」的表,合約測試閘與一般的殺傷力驗證已經會照表換指令。但「推送前對改到的每一行自動挑一個壞法、看測試守不守得住」的選擇點流程,以及「人決定補一條規格、當場驗一次殺傷力」的人裁,還只會用平台那一條指令,所以表內模組的測試在這兩條路上一律量不到基準。這份計劃讓這兩條路也照表換指令,並把同一張問題單裡跟這批動到的函式有關的幾點一起修掉。這是 [[Projects/Android多模組支援總路線_計劃]] 第一批的後半。

## 名詞

前半計劃〈名詞〉裡的平台、模組、模組指令表、模組平台資料、配方、壞法、基準、治理帳、殺傷力帳本照用,下面只列這份新用到的。

- **引擎**:`cmd_guard_kill`。一般殺傷力驗證、選擇點流程、人裁三者都叫它跑配方;後兩者交給它的是當場組的臨時配方(不是筆記登記的)。
- **組**:引擎把配方依「用哪條指令跑」分成的一批;一組建一棵隔離工作樹、用一條指令。前半之後,筆記登記的配方已經依「平台加模組資料夾」分組;臨時配方還只依平台分。
- **模組組、無模組組**:綁的測試落在表內模組的那一組叫模組組(用表裡那條指令);其餘叫無模組組(用平台的 `run_cmd`)。沒寫表的專案只有無模組組。
- **組鍵**:工具內部用來分辨組的值。無模組組的組鍵是平台名字串;模組組的組鍵是「平台名, 模組資料夾」兩格的 tuple。形狀與理由見〈做法〉的〈組鍵〉。
- **測試鍵**:選擇點流程內部記一支守衛測試的「平台名, 測試名」兩格。這份計劃不改它。
- **選擇點流程的四個入口**:`lumos choice-kill`(真的跑壞法)、`lumos choice-points`(只列出挑到的行與壞法)、推送前規格閘的選擇點判定(讀帳決定擋不擋)、`lumos code-loop pass` 的選擇點預判(模擬推送那一道)。只有第一個會跑測試。
- **加速路徑**:選擇點流程為了省時間,在逐支跑之外多做的四件事——合併快篩(把一批壞法合起來跑一次測試,全綠就一次判完)、合批編譯檢查(跑測試前先確認壞法編得過,編不過就換同一行的下一個候選,叫換候選)、逐測試覆蓋(先量每支測試跑到哪些行,只跑碰得到那一行的測試)、感染觀測(壞法存活時多看一次程式狀態有沒有被改變)。四者都要從指令推出 Gradle 的任務形狀,推不出就退回逐支跑。
- **到齊判定**:一行的壞法要等「它的測試分到的每一組」都交回覆蓋資料才往下判;少一組就還沒到齊。
- **斷路器**:合併快篩在某一組連續出錯時,把那一組的快篩關掉、隔一陣子再試探的機制。
- **續跑快取**:量過的單支基準與覆蓋資料存成檔,同一個提交再跑時直接拿來用。
- **人裁的兩條路**:`lumos situation-rule` 對情境段(筆記裡的一段情境題)與對選擇點的一行(`--point`)各一條路,都會叫引擎跑一條臨時配方。
- **空窗期提示**:前半替人裁加的暫時訊息——基準不綠而測試在表內模組時,多講一句「這條路還不會依模組換指令」。這份做完就拿掉。
- **準備物件**:選擇點流程建好、交給引擎的一個物件(`_KillPrep`)。引擎每建好一組的隔離樹、在跑這一組的配方之前叫它一次;它在那棵樹裡做合批編譯檢查與逐測試覆蓋,並回頭叫選擇點端的回呼(交回這一組的覆蓋結果、取這一組現在的配方、換候選)。感染觀測另有一個同形的物件(`_InfectPrep`),只在感染觀測那一次引擎呼叫用。
- **抽查**:開了逐測試覆蓋時,被覆蓋判成「沒有條款綁的測試經過這一行」或「只有經過的那幾支要跑」的行裡,挑幾行(`--cov-audit` 給的數)照跑全部守衛測試,對一下覆蓋判得對不對;結果記一筆 cov-audit 事件,判錯就讓這次其餘靠覆蓋省掉的行改照跑。
- **跑不出結果**:選擇點對一個壞法的三種判定之一(另兩種是殺掉、存活),帳上寫 `no_result`:沒有任何一支測試給出可信的殺掉,也不能確定全部存活(基準全部不綠、壞法編不過、逾時、弱證據、引擎回錯誤列、缺結果)。這種行下次一律重跑。人裁訊息裡的「跑不出結果」指引擎回的那一列判定是錯誤(`error`)。
- **基準不綠**:改壞之前先在原碼上跑那支測試,結果不是綠(引擎的判定值 `abort`)。選擇點把這支測試從這個壞法的判定裡拿掉、其餘照判,帳上記在 `aborted`(只記測試名,不帶平台);全部都被拿掉就判跑不出結果。人裁只有一支測試,基準不綠直接拒絕。

## 為什麼

- 前半上線後,有表的專案在合約測試閘是綠的那支測試,到了選擇點流程會量不到基準;選擇點推送前那一道把「基準不綠」當成擋下的原因,所以改到表內模組的行只能逐行放行([[Projects/多模組依模組選測試指令_計劃]]〈不做〉與〈實務隱患〉)。
- 人裁同理:測試在表內模組時基準不綠,現在只多印一句空窗期提示,實際上驗不了。
- 加速路徑把 Gradle 的模組路徑(`:core:money` 這種)當成資料夾路徑去找測試結果檔與覆蓋資料檔;模組另外指定資料夾時找不到([[Projects/Android多模組支援總路線_計劃]] 根因三的前兩處)。表的鍵就是資料夾,有了表可以直接用。
- 有四行回頭條件綁著這份計劃要新增的測試名(見〈筆記與說明同步清單〉)。

PRIOR-ART:查了五個方向。①cargo-mutants 在多套件工作區預設「每個壞法只跑被改檔所在套件的測試」,要整個工作區的測試得明寫開關(https://mutants.rs/workspaces.html)。②PIT 的 Gradle 外掛是每個子專案各自套用、各自一份設定,測試在別的子專案要明寫額外路徑;跨模組的彙總報告是另一支工作(https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md ;https://pitest.org/aggregating_tests_across_modules)。③Stryker.NET 是從被測專案的資料夾起跑、一個被測專案一次,多個測試專案要在設定明列(https://stryker-mutator.io/docs/stryker-net/configuration/)。④Google 的做法只對這次改到的行產生壞法、限制每行與每次審查的壞法數(https://arxiv.org/pdf/2102.11378);搜尋結果沒有講它怎麼依建置目標挑測試,全文沒有讀,這一點不引用。⑤Gradle 從根目錄廣播 `--tests` 時沒有那支測試的子專案會失敗,論壇的解法是指名子專案的任務(https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835)。借用的形狀:一個模組一份設定、一個模組一次建置與執行、結果再合起來——對應這裡的「一組一棵樹一條指令,判定在選擇點端合」。不借「只跑被改檔所在模組的測試」:這裡要跑的是計劃條款綁的守衛測試,它可以在別的模組(例如 app 模組的測試守著金額模組的程式),照測試所在的模組換指令才跑得到。查過的詞:Practical Mutation Testing at Scale diff-based test selection build targets;pitest multi-module gradle-pitest-plugin subprojects;cargo-mutants workspace test package;Gradle --tests multi-project No tests found;Stryker monorepo multiple projects per test project。

RETIRE-IF:跟前半同一個條件——殺傷力帳本在所有消費專案連續兩季沒有一列帶 `module` 欄、而且已知消費專案的設定檔沒有一個寫 `module_cmds`,模組指令表整個拿掉時,這份加的組鍵與治理帳的模組欄一起拿掉(臨時配方回到只依平台分)。單看這一半:治理帳連續兩季沒有一筆選擇點事件帶 `modules` 欄,就表示沒有專案在表內模組上跑選擇點,這一半可以先撤、前半留著。

## 需求原話

- [Q1] 使用者 2026-12-11
  > 多模組這件事排進項目裡，大型專案應該都是多模組的架構
- [Q2] 使用者 2026-12-15
  > 無人值守，我授權你全權決定，直到這個議題搞定為止

這兩句只定了方向(多模組要支援)與授權(細節由編排的 AI 決定)。這份計劃的條款與預期值表裡的具體做法、欄位名、訊息字樣、數字都是 AI 補的,沒有一項是使用者逐字說的,所以不寫〈出處舉證〉表;要人確認的地方列在〈實務隱患〉與設計審的處置紀錄。

## 範圍

1. 引擎分組打開:`cmd_guard_kill` 對臨時配方(選擇點、人裁、感染觀測那一次)也照 `_kill_module_group` 分組,不再只對筆記登記的配方分;配方自己帶的 `module` 欄一律丟掉、由引擎填。交給各階段的那包現場資料多帶組鍵與模組資料夾,逐列回呼多帶 `module`(有才帶)。[[Systems/guard-kill]]
2. 引擎側的共用狀態改用組鍵:合併快篩、準備物件、合批編譯、覆蓋基準、感染觀測裡所有「以平台名當鍵」的字典與集合照〈狀態逐項去向〉改;測試結果資料夾與覆蓋資料檔的位置,模組組改用表的鍵(資料夾)算;續跑快取檔名模組組多算一格。[[Systems/guard-kill]]
3. 選擇點端:開跑前用跟引擎同一支取根函式、同一支分組函式算好每支守衛測試的組鍵(放進守衛資料),`_ChoiceKillRun` 的到齊判定、換候選、抽查、感染觀測資格都改用它;開跑前的三道檢查(指令有沒有 `{method}`、Android 任務對不對、表有沒有錯)改看「每支測試實際會用的那條指令」;覆蓋與合批編譯的開關、時限改照每組自己的指令與旗標;同名測試跨模組與表有錯各自的判法;舊帳怎麼帶。[[Systems/規格閘]]
4. 治理帳與輸出:選擇點每個壞法那筆與 run 那筆,有模組組時多帶模組欄位;既有欄位對無模組組不變;開跑時有模組組就多印一行分組說明。[[Systems/規格閘]]
5. 人裁:兩條路的事前檢查改看那支測試實際會用的指令;表有錯與同名跨模組在事前就拒絕;拿掉空窗期提示的兩句常數、`_situation_rule_module_gap` 與釘住它們的測試條目。[[Systems/棧別提問表態閘]]
6. 不用改的三處以測試釘住:`lumos choice-points`、推送前規格閘的選擇點判定、`lumos code-loop pass` 的選擇點預判都不讀測試指令,有表與沒表結果相同;平行子程序各自分組、彙總結果與單一程序相同。[[Systems/規格閘]]
7. 問題單([[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]])13 點逐點處置:這批修第 1、6、13 點與第 10 點的選擇點那一側,其餘寫明不修的理由與回頭條件(〈問題單 13 點處置〉)。[[Systems/test-profile-multiplatform]]
8. 筆記與說明:見〈筆記與說明同步清單〉(含四行回頭條件各自怎麼收)。
9. 實跑:在實驗專案的副本上,寫好模組指令表,實跑選擇點與人裁各一次,結果寫成驗證紀錄。

## 做法

### 組鍵(範圍 1)

- 形狀:無模組組的組鍵 = 平台名(字串,跟現在用的鍵是同一個值);模組組的組鍵 = `(平台名, 模組資料夾)`(tuple,模組資料夾是表裡正規化後的鍵)。
- 為什麼不會撞:tuple 跟字串在 Python 裡永遠不相等、雜湊後也不會被當成同一個字典鍵,所以不管平台名與資料夾名裡有什麼字元(冒號、斜線、空白),模組組的鍵都不可能等於任何平台名;兩個不同的模組組,平台名或資料夾至少一格不同,tuple 也不同。用字串接起來(例如「平台名加分隔字加資料夾」)做不到這一點:平台名來自設定檔的鍵,沒有限制字元,任何分隔字都可能出現在平台名裡。
- 為什麼手寫不出來:設定檔、命令列參數、筆記裡的配方、治理帳的列都只產得出字串;tuple 只有 `_kill_gkey` 這一支函式會造,它的輸入是引擎自己分組的結果。
- 沒寫表的專案為什麼一個位元都不變:`_kill_module_group` 對沒有表的平台直接回「沒有模組」、不讀任何檔(前半既有行為);所以每個組鍵都是平台名字串,所有字典的鍵、排序、寫出去的欄位都跟現在相同。
- 四支小函式(新增,放在 `_kill_module_group` 旁邊):
  - `_kill_gkey(plat, module)`:module 是 None 回 `plat`,否則回 `(plat, module)`。
  - `_kill_gkey_split(gkey)`:回 `(平台名, 模組資料夾或 None)`。
  - `_kill_gkey_sort(gkey)`:排序用,字串回 `(平台名, 0, "")`,tuple 回 `(平台名, 1, 模組資料夾)`。字串與 tuple 直接比大小會丟型別錯誤,所以凡是對組鍵排序的地方一律帶這支當 `key=`。
  - `_kill_gkey_label(gkey)`:印給人看用,字串回平台名本身(跟現在印的一樣),tuple 回「平台名(模組 資料夾)」,資料夾過 `_module_cmds_show`(截短消毒)。
- 引擎分組:`cmd_guard_kill` 裡決定「要不要依模組分」的條件(現在是「沒有給臨時配方而且沒有來源標記」)拿掉,一律叫 `_kill_module_group`。分組前先把每條配方的 `module` 鍵丟掉(臨時配方是呼叫端組的字典,不信任它自帶的值);結果列的 `module` 照前半的寫法由引擎依分組結果蓋上。
- 交給各階段的那包現場資料(`cmd_guard_kill` 每組建的那個 SimpleNamespace)多兩格:`gkey`(這一組的組鍵)與 `module`(模組資料夾或 None)。既有的 `plat` 不動,照舊拿來填結果列的平台欄、查平台資料;它的指令、平台資料前半已經換成模組平台資料那一份。
- 逐列回呼(`_KillHooks.flush` 組給 `on_row` 的那個字典):結果列有 `module` 時多帶 `module` 一鍵,沒有就不帶(字典的鍵跟現在相同)。
- 交回呼叫端的結果(`result_out["rows"]`,`cmd_guard_kill` 結尾逐欄組的那一段;人裁與 `kill-add --try` 讀的是它):同樣在結果列有 `module` 時多帶 `module` 一鍵,沒有就不帶。人裁的 `killing_module` 只從這裡取(見〈人裁〉)。
- 同名測試落在多個模組、或表有錯:引擎的處理不變(前半已定:各記錯誤列、不建樹、說明以 `_MODULE_CMDS_TAG` 開頭)。臨時配方現在也會走到這兩個分支。
- 感染觀測另外叫引擎的那一次(`_ChoiceKillRun._infect_guard`)同樣會分組;它要的觀測資料(`_InfectPrep.req`)改以組鍵為鍵(見下表)。
- 既有測試要翻的見〈既有測試要翻的清單〉。

### 狀態逐項去向(範圍 2、3)

原則:當「字典的鍵、集合的元素、比對相不相等」用的平台名改成組鍵;當「結果列的平台欄、查平台資料、寫進治理帳既有欄位」用的平台名不動。印給人看的一律過 `_kill_gkey_label`(無模組組印出來跟現在逐字相同)。下表是對 `_KillMerge`、`_KillPrep`、`_KillCompile`(含它的基底類別)、`_KillCovBase`、`_InfectPrep`、`_ChoiceKillRun`、`_choice_kill_` 開頭、`_choice_infect_` 開頭、`_kill_merge_` 開頭這幾處,搜 `c.plat`、`tk[0]`、`p["plats"]`、`p["cov"]`、`["platforms"].get(`、`plat ==`、`for plat in`、`sorted(` 八種寫法之後逐處歸類的結果(2026-12-16 搜到 107 處,每一處都落在下面某一列)。

| 哪一項 | 現在的鍵 | 去向 | 理由 |
|---|---|---|---|
| `cmd_guard_kill` 的分組字典 | (平台, 模組) | 不用改 | 前半已經是兩格;這次只拿掉「臨時配方不分」的條件 |
| `cmd_guard_kill` 的「查過未提交變更」集合 | (平台, 平台根) | 不用改 | 同一個平台的各組共用同一個平台根,提醒本來就只該印一次 |
| `_KillHooks.stopped`(已有決定性結果、後面不必再跑的壞法) | 配方的 `group`(選擇點填的是「檔:行」) | 不用改 | 鍵不是平台;一個壞法在前一個模組組被殺掉,後面的組就不再跑它,這正是要的 |
| `_KillMerge.plats`(各組快篩的開關與沒開的原因) | 平台名 | 改組鍵 | 兩個模組組的指令不同、樹不同,一組關掉不該關到另一組 |
| `_KillMerge.survived`(各組快篩判全部存活的壞法) | 平台名 | 改組鍵 | 不分開的話,後一組會把前一組的名單蓋掉,`_ChoiceKillRun.finish` 判「每一組都由快篩判完」會判錯 |
| `_KillMerge.streak`、`hang_streak`(斷路器的兩個連續計數)、`cool`(跳開後的冷卻計數) | 平台名 | 改組鍵 | 斷路器一組一個 |
| `_KillMerge.trips`、`reopen`(跳開與恢復次數)、`unclean`、`last_unclean`(沒跑乾淨的原因)、`init_off`(合併基準不帶事件腳本才通過的原因)、`isolated`(移出合併道的測試) | 平台名 | 改組鍵 | 都是「這一組怎麼了」的紀錄;寫進 run 那筆時怎麼拆見〈治理帳〉 |
| `_KillMerge.kinds`、`whys`(這個壞法在這一組的快篩結果與沒跑乾淨的原因) | (平台名, 壞法的 `group`) | 改成 (組鍵, 壞法的 `group`) | 同一行在兩個模組組各有一個快篩結果 |
| `_KillMerge.tripped`(這次執行斷路器有沒有跳過) | 沒有鍵(整次一個布林) | 不用改 | 只餵 run 那筆的 `merge_tripped` |
| `_kill_merge_off`、`_kill_merge_breaker`、`_kill_merge_note_unclean`、`_kill_merge_trip` 四支的 `plat` 參數 | 呼叫端傳 `c.plat`,函式裡拿它當上面那些字典的鍵,也拿它印訊息 | 呼叫端改傳 `c.gkey`;函式裡當鍵的照用、印訊息的改 `_kill_gkey_label` | 同上 |
| `_kill_merge_ready`、`_kill_merge_base`、`_kill_merge_iter`、`_kill_merge_screen` 裡的 `c.plat` | 傳給上面四支、或直接當 `mg.plats`、`mg.cool`、`mg.init_off`、`mg.isolated`、`mg.kinds`、`mg.whys`、`mg.survived` 的鍵,另有印訊息的 | 當鍵的改 `c.gkey`;印訊息的改 `_kill_gkey_label(c.gkey)` | 同上 |
| `_kill_merge_restore`、`_kill_merge_emit` 裡的 `"platform": c.plat` | 結果列的平台欄 | 不用改 | 平台欄照舊是原平台名;`module` 由引擎在迴圈後依分組蓋上 |
| `_choice_merge_init_write` 的訊息 | 印 `c.plat` | 改 `_kill_gkey_label(c.gkey)` | 只是訊息 |
| `_KillPrep` 的「哪些組開覆蓋」(`cov`)、「哪些組開合批編譯」(`compile`)兩個集合,與查它們的 `c.plat in …` | 平台名 | 改組鍵(查的地方改 `c.gkey`) | 模組平台資料的編譯旗標是用模組那條指令重算的(前半),各組可能不同 |
| `_KillPrep` 的覆蓋狀態 `state`、編譯狀態 `cstate`、每組的回呼對照 `hk_of` | 平台名 | 改組鍵(`_KillPrep.run`、`_measure`、`_KillCompile.run`、`batches`、`one_batch`、`_KillCovBase.trip` 裡寫它們的地方都改 `c.gkey`) | 一組一棵樹,狀態跟樹走 |
| `_KillPrep` 交給選擇點的回呼:`on_done`(到齊,選擇點端是 `on_prep`)、`recipes_of`(`_refresh` 裡叫)、`on_swap`(`_KillCompile.invalid` 裡叫) | 第一格或第二格是平台名 | 改傳 `c.gkey` | 選擇點端要知道是哪一組 |
| `_KillPrep.run` 裡的 `_kill_err_all(c.results, c.plist, c.plat, …)` | 結果列的平台欄 | 不用改 | 同 `_kill_merge_restore` |
| `_KillPrep`、`_KillCompile`、`_KillCovBase` 裡以 `_kill_esc(c.plat)` 開頭的警告訊息 | 印平台名 | 改 `_kill_gkey_label(c.gkey)` | 兩個模組組的警告要分得出是哪一組 |
| `_KillPrep._cache_path`(續跑快取檔名,雜湊「平台名、測試名、測試檔內容指紋、版本」;`_measure`、`_KillCovBase.cached`、`store` 三處叫) | 平台名加測試名 | 第一個參數改收組鍵:無模組組的雜湊輸入不變(檔名逐字相同);模組組在輸入尾端多接一格模組資料夾 | 一支測試只會分到一個組,鍵本來就不會撞,而且快取資料夾的指紋含設定檔;多接一格是保險:同一個提交上不改設定、只搬建置檔讓測試換了模組時,不會拿到用另一條指令量的基準 |
| 編譯預算(`_CHOICE_COMPILE_BUDGET_K`) | 沒有鍵(整次一個總額) | 不用改 | 預算管的是整次執行的時間;代價見〈成本〉 |
| `_InfectPrep.req` 與 `run` 裡的 `self.req.get(c.plat, [])` | 平台名 | 改組鍵(`c.gkey`) | 感染觀測那一次引擎呼叫也分組 |
| `_InfectPrep` 的 `put`、`fail` 與 `_apply`、`_batches`、`_call` 裡的 `plat` | 只往回呼的第二格傳(選擇點端的回呼不看這一格)與組指令時取平台資料 | 不用改 | 不當鍵 |
| `_choice_merge_results_dir`(測試結果資料夾)、`_choice_cov_exec_path`(覆蓋資料檔) | 用指令裡 Gradle 模組路徑的各段當資料夾 | 模組組改用「執行目錄加表的鍵」當模組資料夾(前者多一個選填參數 `module=None`,後者讀現場資料的 `module`;模組組不看指令裡的 `-p`);無模組組照舊;「不在工作樹裡就回 None」的圍欄不變 | 修總路線根因三的前兩處:模組另外指定資料夾時,Gradle 路徑不是資料夾 |
| `_choice_task_swap`(把指令裡的任務名換成別的任務) | 字串比對,沒有鍵 | 不用改 | 不碰資料夾 |
| `_choice_cov_key`(覆蓋快取資料夾的指紋) | 提交加設定檔內容等 | 不用改 | 設定檔已經在指紋裡 |
| `_choice_tests_sha`、`_choice_test_blobs`(守衛測試集合的指紋,每項「平台:測試名@內容指紋」) | 平台名加測試名 | 不用改 | 它回答的是「守衛測試有沒有變」,不是「用哪條指令」;指令換了而測試沒變時舊帳怎麼判,由〈選擇點端〉舊帳那一條管 |
| `_ChoiceKillRun` 每一行的 `order`、`tests`、`rows` | 測試鍵(平台, 測試名) | 不用改 | 一支測試只分到一個組(同名跨模組整支被拒),測試鍵已經唯一 |
| `_ChoiceKillRun.rid_map` | (配方身分, 平台名) | 不用改 | 一條配方只綁一支測試,配方身分裡已含測試名與那一行 |
| `_ChoiceKillRun._recipes` 的 `p["plats"].add(t["plat"])` | 平台名 | 改成加這支測試的組鍵(欄位名 `plats` 不改) | 到齊判定與抽查都要「每一組」 |
| `_ChoiceKillRun.recipes_of` 的 `r.get("platform") == plat` | 平台名 | 參數改收組鍵,比「這條配方綁的測試的組鍵」 | 同一個平台的兩個模組組不能互拿配方 |
| `_ChoiceKillRun.on_swap` 的清列(`tk[0] != plat`)與最後回的 `r["platform"] == plat` | 平台名 | 參數改收組鍵;清列與回傳都比「那支測試的組鍵」 | 見〈選擇點端〉換候選 |
| `_ChoiceKillRun.on_prep` 的 `p["cov"][plat]`、到齊判定 `set(p["cov"]) >= p["plats"]`、`tk[0] == plat`、`tk[0] != plat` | 平台名 | 參數改收組鍵;`cov` 的鍵是組鍵;兩處過濾改成比「那支測試的組鍵」 | 同一個平台的兩個模組組不能互看 |
| `_ChoiceKillRun.finish` 的 `sorted(plats)`、`kinds.get((q, loc))`、`whys[(q, loc)]`、`self.merge.survived.get(q, ())` | 逐平台 | 逐組鍵;排序帶 `_kill_gkey_sort`;寫帳時拆成既有欄位與模組欄位(〈治理帳〉) | 混型排序會丟例外 |
| `_ChoiceKillRun.finish` 叫的 `_choice_timeout_gradle(平台設定, 列的平台)` | 平台名 | 見〈選擇點端〉時限 | 模組組要看模組那條指令 |
| `_ChoiceKillRun.audit_done` 的 `passing`(把 `cov` 的鍵當平台名,組出「經過的測試鍵」) | 把 `cov` 的鍵直接當測試鍵的第一格 | 改成用 `_kill_gkey_split` 取平台名再組測試鍵 | `cov` 的鍵變成組鍵之後,直接拿來組會組出不存在的測試鍵,殺掉它的測試永遠不在裡面,抽查會一律判錯 |
| `_ChoiceKillRun._resolve` 的 `for q in p["plats"]` 查 `hk_of` | 平台名 | 字面不用改(兩邊都變成組鍵) | 自動跟著 |
| `_ChoiceKillRun._audit_pick` 的 `plats <= {plat}` | 平台名 | 改比組鍵 | 抽查只挑「只有這一組」的行 |
| `_ChoiceKillRun._cls`、`reach_done` 的 `sorted(p["cov"])`,與 `reach_done` 把 `cov` 的鍵當平台名組測試鍵的 `passing` | 平台名 | 排序帶 `_kill_gkey_sort`;組測試鍵改用 `_kill_gkey_split` 取平台名 | 同 `audit_done` |
| `_choice_infect_tests` 的 `p["cov"].get(tk[0])` | 用測試鍵的平台名查 `cov` | 改成用那支測試的組鍵查(函式多一個選填參數「測試鍵 → 組鍵」,不給時照舊用平台名) | `cov` 的鍵變成組鍵之後,用平台名查不到,會漏掉「只留經過的測試」那一步 |
| `_choice_infect_elig` 的「跨平台組」(`len({q for q, _n in tests}) > 1`) | 觀測測試跨兩個平台就不觀測 | 改成數「觀測測試的組鍵有幾種」(同上的選填參數),原因字樣不改 | 一次觀測只在一棵樹裡跑一條指令 |
| `_ChoiceKillRun._infect_eligible` 的 `plat_ok`、`_infect_req` 的 `plat = tests[0][0]`、`r["platform"] == plat`、`req.setdefault(plat, …)` | 平台名 | `plat_ok` 改收組鍵、看那一組實際的指令;`_infect_req` 改用第一支觀測測試的組鍵挑配方與當 `req` 的鍵 | 同上 |
| `_ChoiceKillRun.cov_fields`、`compile_fields` | 只取各組狀態的值、不輸出以平台為鍵的字典 | 不用改 | 沒有鍵 |
| `_choice_kill_guard` 的 `for plat in sorted(…)`(檢查指令有沒有 `{method}`) | 逐平台 | 有表(或表有錯)的平台跳過,改由 `_choice_gkeys` 逐組查(〈選擇點端〉) | 模組組用的不是平台的指令 |
| `_choice_kill_precheck` 的 `for plat in sorted(…)`(Android 任務檢查) | 逐平台 | 改成逐組(〈選擇點端〉) | 同上 |
| `_choice_kill_cov`、`_choice_kill_compile_plats`(回「開覆蓋」「開合批編譯」的集合,與裡面逐平台的提醒) | 平台名 | 集合元素改組鍵;模組組讀模組平台資料的旗標與指令(〈選擇點端〉);提醒的字樣不變 | 同 `_KillPrep` 那兩個集合 |
| `_choice_kill_body` 裡 `guard["pdata"]["platforms"].get(q) for q in … p["plats"]`(判要不要印 C# 跑法的逾時說明) | 把 `plats` 的元素當平台名查平台資料 | 改成用 `_kill_gkey_split` 取平台名;模組組取模組平台資料(`_platform_module_entry`) | `plats` 的元素變成組鍵之後直接查會查不到 |
| 上列範圍裡跟組無關的排序(23 處):`_KillPrep.run` 依位置排配方、`_KillCompile.probe`、`_InfectPrep._batches`、`_kill_merge_pre`、`_kill_merge_failed_first`、`_choice_test_blobs`、`_choice_only_problems`、`_ChoiceKillRun.__init__` 取節點、`_resolve` 排等著的行、`_audit_pick` 排行、`reach_done` 排測試名、`_choice_kill_carried_lines`、`_choice_kill_precheck` 排已放行的行 | 排的是行、測試名、檔名、節點 | 不用改 | 被排的東西裡沒有組鍵 |
| 平行子程序的切分(`_choice_shard_split`)與彙總 | 依行輪流切,彙總只加計數 | 不用改 | 沒有平台假設;每個子程序自己跑完整流程、自己分組 |

### 選擇點端(範圍 3)

- 組鍵在開跑前算一次、放進守衛資料:新增 `_choice_gkeys(env, guard)`,`_choice_kill_body` 在 `_choice_kill_guard` 回來、確定有守衛測試之後叫它。它做四件事,成功回 None、擋下回結束碼 2:
  - 取設定:用引擎那一支取根函式與不印字的載入(`_kill_cfg_load(_repo_root_from_env(env))`),不用守衛資料裡那一份。原因:守衛資料的平台設定是從 `_vault_repo_root`(往上找 `.git`)那個根載入的,引擎是從 `_repo_root_from_env`(知識庫上面那層 `docs` 的上一層)載入的;標準佈局兩者是同一個資料夾,知識庫放在 repo 子資料夾的佈局兩者不同。組鍵一律照引擎那一份算,兩邊才一定同源。載入失敗:`擋下:設定檔讀不了: <原因>`,結束碼 2(引擎本來也會在同一件事上擋)。
  - 表有錯:守衛測試所屬的平台裡有一個帶 `module_cmds_error` 就擋(訊息見下面〈開跑前的檢查〉)。
  - 逐支算:平台沒有表的,組鍵就是平台名、不讀任何檔;有表的,叫 `_kill_module_group(引擎那份設定, 平台名, {"test": 測試名}, 一份 _ModuleCmdCache)`。結果放進 `guard["gkeys"]`:`{測試鍵: (組鍵, None)}` 或 `{測試鍵: (None, 不跑的原因)}`;引擎那份設定放進 `guard["kpdata"]`。
  - 有表的平台逐組查指令有沒有 `{method}`(見下面)。
- 守衛資料沒有 `gkeys` 鍵時(別的呼叫端、測試的假批次),下面每一處都把組鍵當成平台名,行為跟現在相同。
- `_ChoiceKillRun` 加一支方法 `_gkey(測試鍵)`:回 `guard["gkeys"]` 裡那一項,沒有這個鍵或沒有這一項就回 (平台名, None)。
- 組配方(`_ChoiceKillRun._recipes`):
  - 這支測試有組鍵:把組鍵加進這一行的 `plats`(現在加的是平台名),配方照舊(配方不帶 `module`)。
  - 這支測試被拒(同名跨模組):不組配方,直接在這一行的 `rows` 記一列錯誤(跟現在「檔不在那個平台的 repo」同一種寫法),`detail` 是分組函式給的原因(以 `_MODULE_CMDS_TAG` 開頭);不加進 `plats`。
- 取配方與換候選:`recipes_of(行, 組鍵)` 回「這一行、而且綁的測試的組鍵等於它」的配方;`on_swap(組鍵, 行, …)` 清列時只清「組鍵等於它」的列(現在是只清這個平台的列),其他組的列留著;最後回新配方裡屬於這一組的。換候選之後,前面已經跑完的組留下的列是舊候選的結果,這是多平台時既有的取捨(前面的組不會再跑,清掉就永遠湊不齊),模組組沿用;代價見〈實務隱患〉。
- 核對兩邊分組一致:`on_row` 收到一列時,用列的平台與 `module`(沒有就是 None)造組鍵,跟 `_gkey` 給的比;不一樣就不採計這一列,改記一列錯誤,`detail` 是「模組指令表:這支測試開跑前後分到的模組不一樣(跑的途中專案的檔被動過?),這一列不採計」。兩邊用同一支取根函式、同一支分組函式,正常不會不一樣;這一道只防跑到一半有人搬檔。
- 判定(`_choice_kill_judge`):在既有的「編不過、逾時、弱證據或結果不明」三種原因之前多看一種——還在場的測試裡有一列是錯誤、而且 `detail` 以 `_MODULE_CMDS_TAG` 開頭:判跑不出結果,回的原因是那一列的 `detail`、摘錄給空字串(帳上的 `reason` 因此以 `模組指令表:` 開頭,照既有的長度上限截)。順序上仍排在「有測試強殺掉」之後:別支測試殺掉這個壞法時照樣算殺掉。
- 開跑前的檢查。三道的擋下訊息都經 `_situation_rule_say` 印到標準錯誤,所以實際印出來的每一句前面都有固定的 `擋下:`;下面寫的是 `擋下:` 之後的字:
  - 表有錯(在 `_choice_gkeys`):不跑、不寫帳、結束碼 2。訊息一句:`模組指令表:平台 <平台> 的 module_cmds 有錯——<載入時那句錯誤>;選擇點沒跑,帳沒動(改 .lumos/config.json 的 <鍵>)`,`<鍵>` 是把 `_platform_cmd_key(設定, 平台)` 回的字串結尾的 `run_cmd` 換成 `module_cmds`。不寫「跑完回成功但證不出」(問題單第 11 點在合約測試閘的寫法不準,這裡不重蹈),也不只點名一支測試——受影響的是那個平台全部的測試。
  - 指令沒有 `{method}`:沒有表的平台照舊在 `_choice_kill_guard` 查平台的 `run_cmd`(訊息逐字不變);有表(或表有錯)的平台 `_choice_kill_guard` 跳過,由 `_choice_gkeys` 對「至少有一支守衛測試分到」的每一組查那一組的指令(模組組是表裡那條,無模組組是平台的 `run_cmd`)。不合時訊息:`.lumos/config.json 的 <鍵> 要是含 {method} 的字串(只跑那一支測試);整套一起跑判不出是哪支守住這一行`,`<鍵>` 用 `_platform_cmd_key(設定, 平台名, 模組資料夾)`([[Projects/多模組依模組選測試指令_計劃]]〈設定鍵的印法與空窗期提示〉),句子其餘跟現在逐字相同;結束碼 2。
  - Android 任務檢查(`_situation_rule_android_cmd_problem`,人裁與選擇點共用):多一個選填參數 `module=None`。沒給時逐字不變。給了模組時:
    - 檢查的指令是模組平台資料那一條。
    - 判「`<模組>:test` 形狀的任務是不是 Android 的 test 任務」時,讀的建置檔是「平台根加表的鍵」那個資料夾的(`_gradle_blocked_tasks` 多一個選填參數 `module_dir=None`,給了就用它、不用 Gradle 路徑各段去拼資料夾;不給時行為不變)。沒有模組前綴的 `test` 照舊看平台根。
    - 訊息第一行的「預設平台的 run_cmd」改成「模組 <資料夾> 的測試指令」;「改哪裡」那一行的鍵用 `_platform_cmd_key` 帶模組的寫法。
    - 「模組候選」那一行不印(它是從被改壞的原始碼檔往上找建置檔推的,答的是「原始碼在哪個模組」,不是「測試在哪個模組」;模組組的模組已經確定),改印一行 `  模組:<資料夾>(module_cmds 的鍵就是模組資料夾;指令裡的 Gradle 模組路徑照這個模組實際的填)`。
    - 「正確格式」「有 product flavor 時」「工具不自動改設定」三行不變。
    - `_choice_kill_precheck` 對這次要跑的行的守衛測試分到的每一個不同的組各叫一次(現在是每個平台一次);無模組組的叫法跟現在相同。
- 同名測試跨模組(都在表內而且指令不同,或一半表內一半表外):不擋整次執行。待跑的行加進 `_ChoiceKillRun` 之後,這些行的守衛測試裡只要有被拒的,往標準錯誤印一行(不經 `_situation_rule_say`,前面是 `⚠ `):`⚠ 模組指令表:有 <N> 支守衛測試同名落在多個模組、這次不跑(<前幾個測試名>);沒被別支測試殺掉的壞法會記成跑不出結果——請把其中一支改名`;被它守的行照上面〈判定〉處理。
- 覆蓋與合批編譯的開關(`_choice_kill_cov`、`_choice_kill_compile_plats`):回的集合元素從平台名改成組鍵(取自 `guard["gkeys"]`);模組組讀模組平台資料(`_platform_module_entry(guard["kpdata"], 平台名, 模組資料夾)`)的 `coverage`、`compile_check` 與指令,無模組組照舊讀守衛資料裡的平台資料。
- 時限(`_choice_timeout_gradle(platforms, plat)`):兩個位置參數不動(有既有測試照這個簽名呼叫),多一個選填參數 `entry=None`:給了就直接看這一份平台資料的指令是不是 Gradle。`_ChoiceKillRun.finish` 對逾時那一列,用列的平台與 `module` 找出模組平台資料傳進去;列沒有 `module` 時照舊。
- 加速路徑推形狀:各階段本來就讀現場資料裡的指令,前半已經把模組組的指令換成表裡那條,所以推形狀自動用對的指令。推不出形狀照既有規則退回:任務不是 `test<變體>UnitTest` 的(例如純 Kotlin 模組的 `:core:money:test`),合批編譯不做、逐測試覆蓋接不起來(沒有覆蓋資料檔)、感染觀測不觀測,壞法逐支跑。這批不擴充認得的任務形狀。合併快篩另有既有的門檻:同一組要有至少兩支不同名的守衛測試才啟動,只有一支時那一組記「合併道不足 2 支」、快篩種類記 `none`。
- 感染觀測:`_infect_eligible` 的「這一組的指令行不行」改收組鍵、看那一組實際的指令;`_choice_infect_tests`、`_choice_infect_elig` 各多一個選填參數(測試鍵 → 組鍵;`_ChoiceKillRun` 傳自己的 `_gkey`),不給時照舊;`_infect_req` 以組鍵為 `req` 的鍵。
- 開跑的分組說明:待跑的行加進 `_ChoiceKillRun` 之後,這些行的 `plats` 裡只要有一個模組組,往標準輸出印一行 `依模組分組:<組標籤> <N> 支測試;…`(依 `_kill_gkey_sort` 排,標籤用 `_kill_gkey_label`,N 是這些行的守衛測試裡分到那一組的不同測試鍵數)。全部是無模組組時不印(沒寫表的專案輸出不變)。平行時只由父程序印,子程序沿用既有「不重印警告」的判斷不印。這一行同時回應問題單第 10 點在選擇點這一側的缺口。
- 舊帳(`_choice_kill_pick` 決定哪些行不用重跑):
  - 殺掉:照認(`_choice_disposition` 只看 `killing_test` 還在不在現有守衛測試裡,寫法沒變;舊列沒有 `killing_module` 不影響)。
  - 跑不出結果:既有規則本來就重跑。
  - 存活:既有規則是守衛測試指紋沒變就帶過去不重跑(依覆蓋判的存活另看覆蓋指紋)。多一個例外,兩種存活都適用:帳上那一筆的 `aborted`(基準不綠而拿掉的測試,只存測試名、不帶平台)裡,有任何一個名字屬於「現在分得到模組組的測試」,就不帶、重跑——那支測試當時是用錯指令才量不到,現在量得到了,它可能殺得掉這個壞法。
  - 名字怎麼對回測試:`_choice_kill_body` 從 `guard["gkeys"]` 算一個集合 `mod_names` =「組鍵是模組組的那些測試鍵的測試名」。同一個名字在兩個平台各有一支守衛測試、只有一支在模組組時,這個名字也算在裡面(保守:寧可多跑一次)。名字已經不在守衛測試裡的不用管(守衛測試指紋已經變了,既有規則就會重跑)。
  - 參數怎麼傳:`_choice_kill_body` → `_choice_kill_ledger(…, mod_names=None)` → `_choice_kill_pick(…, mod_names=None)`,兩支都是新增的選填參數、預設 None 表示不檢查(既有呼叫與既有測試的呼叫法不受影響)。`aborted` 裡不是字串的項目略過。沒有表的專案 `mod_names` 是空集合,這個例外永遠不成立。
- `_choice_kill_body` 裡判「要不要印 C# 跑法的逾時說明」那一處,把 `plats` 的元素拆成平台名再查平台資料(見〈狀態逐項去向〉)。
- 只量覆蓋不跑壞法的那條路(`--reach-only`)用同一份守衛資料與同一個 `_ChoiceKillRun`,跟著生效,不另寫。

### 治理帳(範圍 4)

- 原則:既有欄位只描述無模組組,寫法與現在逐字相同;模組組的資料放新欄位,而且「有才寫」——沒有模組組的執行,寫出來的每一筆跟現在逐鍵相同。tuple 不能當 JSON 的鍵,所以模組組一律寫成清單、每項一個物件帶 `platform` 與 `module` 兩格。
- 每個壞法那一筆(判定事件,`_ChoiceKillRun.finish` 組、`_choice_event_extra` 寫):
  - `killing_test` 維持「平台:測試名」。殺掉它的測試在模組組時多帶 `killing_module`(模組資料夾字串)。
  - `merge_kind`(現在是 {平台名: 種類})只放無模組組;這個壞法的測試全在模組組時它是空物件。
  - `merge_why`(現在是 {平台名: 快篩沒跑乾淨的原因},沒有就不帶這一鍵)只放無模組組;無模組組都跑乾淨時照舊不帶。
  - 模組組放 `module_merge_kind`:清單,每項 `{"platform", "module", "kind"}`,那一組快篩沒跑乾淨時多一格 `why`(截到既有原因欄的長度上限),有才帶;依 `_kill_gkey_sort` 排;這個壞法沒有測試在模組組就不寫這一鍵。`_choice_event_extra` 多一個選填參數收它。
  - `modules`:這個壞法的測試分到的模組資料夾,去重排序的清單;一個都沒有就不寫這一鍵。
- run 那一筆(`_choice_kill_report` 組):`merge_unclean`、`merge_off`、`merge_trips`、`merge_reopen`、`merge_init_off`、`merge_isolated` 六個既有欄位(都是 {平台名: …})只放無模組組,組的時候把 `_KillMerge` 對應那幾本裡鍵是 tuple 的濾掉。模組組放一個新欄位 `module_groups`:清單,每項 `{"platform", "module"}` 再加上那一組在六個欄位裡「有值」的那幾個(鍵名同上、值的形狀同那個欄位裡單一平台的值,例如 `merge_off` 是原因字串、`merge_trips` 是次數);依 `_kill_gkey_sort` 排;沒有模組組就不寫這一鍵。`merge_tripped`(整次一個布林)不變。
- 型別表與縮帳:治理帳事件的型別表加 `killing_module`(字串)、`modules`(清單)、`module_merge_kind`(清單)、`module_groups`(清單)四列;一筆太大要縮的時候(`_gate_event_fit`),`module_groups` 列為可縮的清單欄,排在既有的清單欄之後。
- 抽查、可達、無效壞法、感染觀測四種事件:它們的鍵是「檔加行指紋」,抽查那筆的 `killing_test` 照舊是「平台:測試名」,這批不加欄位。
- 讀端:治理帳的統計與報表(`_gov_choice_count_` 開頭這一組)只原樣帶過這些欄位、沒有拿平台名當鍵去算東西;新欄位它們不認得就略過,這批不改讀端。之後報表要不要分模組統計,不在這批。
- 舊帳相容:沒有新欄位的舊列,判法見〈選擇點端〉舊帳那一條。
- 平行子程序:每個子程序各寫各的判定事件(本來就是),新欄位照上面的規則各自帶;父程序彙總只加計數,不合併 `module_groups`(各子程序的 run 那筆各自帶自己跑到的組)。

### 人裁(範圍 5)

- 取「這支測試實際會用的平台資料」:新增 `_situation_rule_test_entry(平台設定, 平台名, 測試名, 快取)`,回三格(平台資料, 模組資料夾或 None, 拒絕的原因或 None)。先看平台的表有沒有錯(有錯直接回原因);再叫 `_kill_module_group`:分到模組就回 `_platform_module_entry` 那一份與模組資料夾;沒有模組回平台資料與 None;同名跨模組回原因。人裁用的平台設定本來就是 `_guard_kill_cfg` 載入的那一份(跟引擎同一支取根函式),所以事前檢查與引擎同源。
- 情境段那條路(`_situation_rule_platform`):現在只看預設平台、不知道是哪支測試。改成把 `--test` 的值傳進來,用上面那支取資料;Android 任務檢查帶 `module=`。
- 選擇點那條路(`_situation_rule_test_platform` 與 `_situation_rule_platform_for`):同樣改用上面那支,平台是 `--test` 的平台。
- 兩條路的拒絕(都在叫引擎之前,經 `_situation_rule_say` 印到標準錯誤、前面有固定的 `擋下:`,結束碼 2,計劃不動、殺傷力不跑;下面是 `擋下:` 之後的字):
  - 表有錯:`模組指令表:平台 <平台> 的 module_cmds 有錯——<載入時那句錯誤>;殺傷力沒跑,計劃沒動`。
  - 同名跨模組:`_kill_module_group` 給的原因(本身以 `模組指令表:` 開頭),後面接 `;殺傷力沒跑,計劃沒動`。
- 殺傷力本身:人裁交給引擎的臨時配方不變(不帶 `module`);引擎因範圍 1 自己分到模組組、用模組指令量基準與跑壞法。
- 模組從哪裡來(只認一個來源):人裁讀的是引擎交回的 `result_out["rows"]`;這批讓那一列在結果列有 `module` 時多帶 `module`(〈組鍵〉)。`_situation_rule_kill` 回的那一列因此帶著引擎實際用的模組;`_situation_rule_point` 寫治理帳的那一筆,`killing_test` 維持「平台:測試名」(`_choice_test_key`),那一列有 `module` 時多帶 `killing_module`,沒有就不帶。事前檢查用 `_situation_rule_test_entry` 算出的模組只拿來選要檢查的指令與印訊息,不寫進帳。
- 拿掉空窗期提示:刪 `_SITUATION_RULE_MODULE_GAP_HINT`、`_SITUATION_RULE_MODULE_GAP_ADVICE` 兩句常數與 `_situation_rule_module_gap`;`_situation_rule_kill` 裡算它、印它的那一段拿掉。
- 下一步建議(`_situation_rule_kill_advice`):簽名改回只收結果列一個參數。多一個分支放在最前面:判定是錯誤、而且說明以 `_MODULE_CMDS_TAG` 開頭時,回新的固定句 `_SITUATION_RULE_MODULE_TABLE_ADVICE`:`照上面那句修模組指令表,或把同名的測試改名;修好、提交後再跑`。這是保底:事前檢查已經擋掉表有錯與同名,只有事前檢查之後、引擎分組之前專案被動過才會走到。其餘分支逐字不變。
- 既有測試要翻的見〈既有測試要翻的清單〉。

### 既有測試要翻的清單(範圍 1、3、5)

2026-12-16 在測試總檔搜過這幾個詞:`module_gap`、`_SITUATION_RULE_MODULE_GAP`、`_situation_rule_module_gap`、`by_module`、`recipes_override is None`、`source is None`、`tk[0] != plat`、`tk[0] == plat`、`sorted(plats)`、`p["plats"]`、`def on_swap(self, plat`、`def recipes_of(self, loc, plat`、`def on_prep(self, plat`、`_cache_path(`、`_choice_timeout_gradle(`、`_choice_kill_pick(`、`_choice_merge_results_dir(`、`_choice_cov_exec_path(`。有命中而且跟這批有關的只有下面四支;其餘的詞在測試總檔沒有命中,或命中的是不相干的同名片段(別的快取路徑函式)。

- `t_guard_kill_module_cmd`:三條要翻——「帶選擇點來源標記、臨時配方綁 moneyOnly → 用平台指令跑、結果列沒有 module」「帶臨時配方、不帶來源標記(人裁的呼叫法)→ 同樣用平台指令跑、帳本列沒有 module」改成用模組指令跑、列帶 `module`;「表有錯時,選擇點借這支函式跑的臨時配方不看表的錯(照舊用平台指令跑)」改成臨時配方同樣各記一列錯誤、不量基準、不開隔離樹。
- `t_platform_cmd_key`:釘空窗期提示的那一組整組刪——取 `_situation_rule_module_gap` 來測的各條、`_situation_rule_kill_advice` 帶 `module_gap=` 的三條、兩句常數字樣的兩條、主程式原文裡 `_situation_rule_module_gap(` 只出現一次的那條、實跑人裁看到提示與「不要為此改 run_cmd」的那幾條。`_platform_cmd_key` 本身的條目留著。
- `t_cs_choice_fix4_wording`:有一條用字串比對釘著主程式原文含 `_situation_rule_kill_advice(r0, module_gap=gap)`;改成比對 `_situation_rule_kill_advice(r0)`。
- `t_choice_kill_timeout_gradle_hint`:照 `_choice_timeout_gradle(平台設定, 平台名)` 兩個位置參數呼叫;這批保留這個簽名、只加選填參數,所以這支不用翻,列在這裡是提醒實作時不要改掉位置參數。
- `_choice_kill_pick`、`_choice_merge_results_dir` 在既有測試裡都是照位置參數直接呼叫的(各有多處);這批對它們只加選填參數,既有呼叫不用改。

### 不用改的三處與平行(範圍 6)

- `lumos choice-points`、推送前規格閘的選擇點判定(`_choice_push_judge_round`)、`lumos code-loop pass` 的選擇點預判(`_codeloop_pass_choice`,它模擬推送那一圈):三處只挑行、讀帳、判擋不擋,不讀測試指令、不跑測試。這批不改它們;用一條測試釘住「同一份帳、有表與沒表的設定,三處的輸出與結束碼相同」。
- 它們讀帳時會讀到帶新欄位的列:三處只取自己認得的欄位,多出來的欄位不影響(同一條測試用一筆帶 `killing_module`、`modules`、`module_merge_kind` 的列釘住)。
- 平行:父程序依行輪流分給子程序,每個子程序是帶 `--only` 的完整 choice-kill,自己載入設定、自己分組。同一行的所有測試都在同一個子程序裡,所以一行的各組不會被拆到兩個子程序。測試釘住:同一批行,單一程序與兩個子程序跑出來的每行判定、`killing_test`、`killing_module` 相同。

### 問題單 13 點處置(範圍 7)

| 點 | 內容(一句) | 處置 | 怎麼做或為什麼不做 |
|---|---|---|---|
| 1 | 模組資料夾能進不能列,測試不進索引,安靜改用平台指令 | 這批修 | 見下面〈索引不完整〉 |
| 2 | 鍵的路徑是繞圈的符號連結,訊息講成沒有建置檔 | 這批不修 | 屬載入時檢查表的函式(`_module_cmds_check` 一組),這批不動;結果是擋下(表有錯),只是原因講得不準,不會放行錯的東西 |
| 3 | 建置檔是連結、目標進不去,訊息不準 | 這批不修 | 同第 2 點 |
| 4 | 鍵含控制字元,訊息印出來看不出是哪個字 | 這批不修 | 同第 2 點;消毒函式是全檔共用的,改它的印法波及面大 |
| 5 | 上層資料夾能進不能列時擋下,探測函式的說明寫得像都放行 | 這批不修 | 行為是設計內的,要改的只有函式說明文字;這批不動那支函式,不為一句說明開它 |
| 6 | 平台根是相對路徑、工作目錄被刪,取絕對路徑丟例外穿出去 | 這批修 | 見下面〈取不到絕對路徑〉;選擇點一次最長跑三十分鐘、中途建樹拆樹,比合約測試閘更容易碰到 |
| 7 | (已處理) | 已處理 | 2026-12-16 實驗專案實跑做完時已改 |
| 8 | 兩處各自判斷空白類字元,沒有互相註明 | 這批不修 | 純整理,沒有行為差異;兩處都不是這批動到的函式 |
| 9 | 「沒有這個檔」的錯誤碼容忍三處各一套 | 這批不修 | 同第 8 點;統一入口要逐處確認各自的預設為什麼不同,值得單獨一份改動 |
| 10 | 看不出測試實際用了哪條指令、屬於哪個模組 | 這批修一半 | 選擇點這一側:治理帳多模組欄位、開跑印分組說明(〈治理帳〉與〈選擇點端〉)。合約測試閘那一側(文字、JSON、治理帳)不修:要動合約測試閘的輸出形狀,不是這批的函式 |
| 11 | 表有錯時合約測試閘的訊息開頭不準、只點名一支、硬擋欄記否 | 這批不修 | 屬合約測試閘外層;這批新寫的兩句表有錯訊息(選擇點、人裁)照實寫「沒跑」、點名平台,不重蹈 |
| 12 | 綁定測試紅時明細把「找不到符合的測試」截掉 | 這批不修 | 屬合約測試閘的截法。選擇點與人裁的摘錄走殺傷力驗證自己的摘錄;它有沒有同樣的問題,S11 實跑時用一支故意寫錯模組指令的測試看一次,結果記進驗證紀錄 |
| 13 | 工作目錄只有治理帳改過也警告有未提交變更 | 這批修 | 見下面〈只有治理帳改過〉;選擇點每跑一行就寫治理帳、接著人裁再叫引擎,比一般殺傷力驗證更常碰到 |

不修的各點(2、3、4、5、8、9、11、12,與 10 的合約測試閘那一側)留在問題單,問題單那一行回頭條件的收法見〈筆記與說明同步清單〉。

- 索引不完整(第 1 點):`_walk_test_files` 多一個選填參數 `on_error=None`,原樣交給 `os.walk` 的 `onerror`(現在沒給,列不出的資料夾被安靜跳過);不給時行為不變。`_platform_name_files` 多一個選填參數把它往下傳。共用查法替有表的平台建索引時(`_module_cmd_items` 裡,經 `_ModuleCmdCache`)傳一個收集器,把列不出來的資料夾記在快取上(`_ModuleCmdCache` 多一本 `gaps`:跟 `index` 同一個鍵 → 列不出的資料夾相對路徑清單)。之後查一支測試時:
  - 那個平台的 `gaps` 是空的:照舊。
  - 不是空的,而且這支測試名不在索引裡:不退回平台指令,回錯誤 `平台 <平台> 底下有資料夾列不出來(<前幾個資料夾>),測試檔的索引不完整,分不出測試 <名字> 在哪個模組;請修好資料夾權限`。呼叫端照既有「共用查法回錯誤」的處理:合約測試閘判證不出、殺傷力驗證記錯誤列、選擇點記跑不出結果、人裁事前拒絕。
  - 不是空的,而這支測試名在索引裡:照索引回(用查得到的那幾份)。殘留:列不出的資料夾裡若還有一份同名測試,同名跨模組的檢查看不到它;接受,理由是那一份本來就沒有人讀得到、Gradle 自己也跑不到它。
  - 只有有表的平台會傳收集器;沒有表的平台不建這份索引,行為不變。
- 取不到絕對路徑(第 6 點):共用查法組索引快取鍵時取平台根的絕對路徑;工作目錄不在了會丟 `OSError`。在 `_module_cmd_items` 取鍵的那一處接住,回錯誤 `平台 <平台> 的平台根取不到絕對路徑(工作目錄不在了?);這支測試這次判不出用哪條指令`。只接 `OSError`;呼叫端的處理同上一條。
- 只有治理帳改過(第 13 點):`cmd_guard_kill` 查未提交變更(對平台根跑 `git status --porcelain`)之後,把「路徑正好是治理帳那一支檔」的行濾掉再判斷要不要印警告;濾完還有別的行就照印(句子不變)。只濾治理帳一支檔(工具既有的常數 `GOV_LOG_REL`;`git status --porcelain` 印的路徑是相對 repo 最上層的,直接比這個值),不濾整個資料夾;改名、帶引號的路徑行不濾(治理帳不會出現這兩種寫法)。

### 成本(範圍 2、3)

- 總時限不變:`lumos choice-kill` 一次的總時限是 `_CHOICE_MAX_SECONDS`(1800 秒),到了就停在配方之間,沒跑到的行算沒跑、下次再跑。這批不為模組加時限。
- 多出來的成本是「一個模組組一棵樹、一次從頭建置」。量測([[Verification/Android多模組實驗專案實跑基線]]):實驗專案在新工作樹第一次跑單支測試是 34.3 到 52.1 秒(每格只量一次);同一份紀錄裡帶 `--build-cache` 的是 16.1 到 26.7 秒。照這個數字推:四個模組組,光是每組第一次建置合計約 137 到 208 秒(34.3×4 與 52.1×4),佔總時限的一成上下。這是五個模組的小專案的數字;幾十個模組的真實專案每組從頭建置要多久沒有量過。
- 編譯預算跨組共用一個總額(總時限的四分之一):組多時後面的組可能分不到預算、退回不做合批編譯檢查(既有的退回)。
- 組的順序依 `_kill_gkey_sort`;時限到的時候排在後面的組還沒跑,那些組的行這次沒有判定。一行的測試跨兩組、只跑了前一組:這一行沒到齊,不寫判定,下次重跑(到齊判定既有的行為)。
- 不開 Gradle 建置快取、不設模組組數上限:見〈不做〉。

### 筆記與說明同步清單(範圍 8)

實作完成、`t_choice_kill_module_cmd` 存在之後,下面每一處都要改到(S10 逐處核對):

- 四行綁 `t_choice_kill_module_cmd` 的回頭條件:
  - [[Systems/test-profile-multiplatform]]:刪掉正文〈哪些路還不依模組換指令〉整個小節;摘要與正文裡講「四條路依模組換指令」的地方補上選擇點流程與人裁兩條;那一行回頭條件加 `[closed:日期 選擇點與人裁已依模組換指令]`。
  - [[Systems/guard-kill]]:改正文〈依模組選指令(模組指令表)〉裡「只有筆記登記的配方會依模組分」那一段(改成臨時配方也分、配方自帶的模組欄不採);摘要那行講「臨時配方不依模組分組」的 WHY 改寫成現況並把綁的測試留著(`t_guard_kill_module_cmd`,它那兩條已翻);摘要那行講「寫檔與還原的兩步各只有一份」的 WHY 裡「多平台換候選只清這個平台組的列」一句改成「換候選只清這一組(平台或平台加模組)的列」;補一段組鍵的形狀與四支小函式;那一行回頭條件加 `[closed:…]`。
  - [[Systems/棧別提問表態閘]]:刪摘要講空窗期提示的那行 WHY 與正文〈模組指令表的空窗期提示(暫時做法)〉一節;補人裁事前檢查改看實際指令的說明;那一行回頭條件加 `[closed:…]`。
  - [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]]:第 1、6、13 點與第 10 點的選擇點那一側標「已處理」並寫日期;那一行回頭條件加 `[closed:日期 第 1、6、13 點與第 10 點一半已修]`;另起一行新的回頭條件管剩下的各點:`REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-06-30] 第 2、3、4、5、8、9、11、12 點與第 10 點的合約測試閘那一側:總路線收尾時逐點決定修或以「不修」結案`。
- 前半計劃([[Projects/多模組依模組選測試指令_計劃]])〈實務隱患〉結尾那行 2027-01-31 的回頭條件:加 `[closed:日期 後半計劃已開,範圍含拿掉空窗期提示]`(這一行在這份計劃建立時就可以收,不用等實作)。
- [[Systems/規格閘]]:講選擇點治理帳欄位的幾行(`merge_kind`、`merge_why`、run 那筆的幾個 `merge_` 欄位)補上四個新欄位與「既有欄位只放無模組組」。
- [[Issues/多模組專案只能設一條測試指令]]〈什麼條件算修好〉:選擇點與人裁那一項標已做到。
- [[Projects/Android多模組支援總路線_計劃]]:第一批後半那一項標完成、連到這份計劃與 S11 的驗證紀錄,那一項裡「有三行回頭條件綁著這個測試名」改成「四行」並補上問題單那一行([[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]]);根因三前兩處(結果資料夾、覆蓋資料檔)註明「表內模組已修、沒寫表的模組另外指定資料夾時仍在」。
- 說明文件:lumos-project-notes skill 的 `reference.md` 講模組指令表的那一段、`README.md` 與 `README.en.md` 的已知問題裡「選擇點與人裁還不依模組換指令」那一條,改成現況。
- 設定範本或 init 骨架裡若有提到空窗期的字樣,一併拿掉(實作時全檔搜「空窗期」與「還不會依模組換指令」兩個詞,搜到的每一處記進實作紀錄)。

## 不做

- 不開 Gradle 建置快取:量到 `--build-cache` 約省一半([[Verification/Android多模組實驗專案實跑基線]],每格只量一次),但建置快取是跨工作樹共用的本機狀態,壞法編出來的產物會不會被下一棵樹拿去用沒有驗過;殺傷力驗證寧可慢、不拿可能被污染的產物判綠。使用者要用可以自己把 `--build-cache` 寫進指令(前半同一個決定)。回頭條件見〈實務隱患〉的 REVISIT。
- 不設模組組數上限:依序跑、不同時開樹,組多只會跑得久、不會多吃資源;總時限已經是上限,到了就停、下次續跑。設一個數字上限沒有依據(沒有量過真實專案)。回頭條件同上一條的 REVISIT。
- 不做 KMP(Kotlin Multiplatform)的加速路徑:總路線已裁([[Projects/Android多模組支援總路線_計劃]]〈待使用者裁決〉d1)。KMP 模組的任務推不出形狀時照既有規則逐支跑,仍會依模組換指令。回頭條件跟著總路線那一項。
- 不用類別名分辨同名測試:測試名索引不記類別,要改索引的形狀(前半同一個決定)。同名跨模組在選擇點記跑不出結果、在人裁事前拒絕,出口是改名。回頭條件沿用前半計劃〈實務隱患〉那一行(問使用者碰過沒有)。
- 不做 C# 與其他語言:模組指令表只收 Gradle 的 profile(前半);C# 的專案結構走另一條總路線([[Projects/CSharp後端平移總路線_計劃]])。回頭條件:那條總路線提出「一個平台多條測試指令」的需求時另開計劃。
- 不擴充加速路徑認得的任務形狀(例如純 Kotlin 模組的 `test` 任務接合批編譯與覆蓋):那是任務形狀的問題,不是選哪條指令的問題;推不出就逐支跑,結果正確只是慢。
- 不改治理帳的讀端報表(分模組統計):新欄位先寫進去,等有人要看再做。
- 不修問題單第 2、3、4、5、8、9、11、12 點與第 10 點的合約測試閘那一側:理由逐點見〈問題單 13 點處置〉。
- 不讓選擇點在表有錯時「跑其他平台、只跳過壞的那個」:開跑前整次擋下(結束碼 2)。理由:表有錯是設定壞了,跟「指令沒有 `{method}`」同一類,現況就是整次擋;半跑半不跑的帳之後很難判讀。

## 驗收條款

- [S1] 當設定寫了沒有錯的模組指令表、改到的行被表內模組的測試守著時,`lumos choice-kill` 應 用那個模組的指令量基準與跑壞法並判殺掉,判定事件的 `killing_test` 應 是「平台:測試名」、`killing_module` 應 是那個模組資料夾、`modules` 應 含它;守衛測試在沒列進表的模組時 應 用平台的 `run_cmd`、事件 不應 有 `killing_module` 與 `modules`;引擎收到的臨時配方自帶 `module` 欄時 應 丟掉、以自己分組的結果為準,交回呼叫端的結果列 應 帶引擎分到的 `module`;感染觀測那一次引擎呼叫 應 同樣依模組分組;任務不是 `test<變體>UnitTest` 的模組組 應 退回逐支跑、不做合批編譯、不觀測 [test:t_choice_kill_module_cmd] [scope:1,2,3,4]
- [S2] 當一行的守衛測試分到兩個模組組時,這一行 應 等兩組都交回覆蓋資料才判定(只到一組時 不應 寫判定);其中一組換候選時 應 只清那一組的列、另一組的列 應 留著;一組的合併快篩斷路器跳開時另一組的快篩 應 照常;一組只有一支守衛測試時那一組的快篩 不應 啟動;抽查判「殺掉它的測試在不在經過的測試裡」時 應 用平台名組測試鍵(不是組鍵);兩組的續跑快取檔名 應 不同、而無模組組的檔名 應 跟改之前相同;模組組找測試結果與覆蓋資料檔時 應 用表的鍵當資料夾;對組鍵排序的地方在字串與 tuple 混在一起時 不應 丟例外 [test:t_choice_kill_module_state] [scope:2,3]
- [S3] 當這次要跑的守衛測試所屬的平台表有錯時,`lumos choice-kill` 應 不跑、不寫帳、回結束碼 2、標準錯誤那一句在固定的 `擋下:` 之後接 `模組指令表:` 並點名平台;當某一組實際會用的指令沒有 `{method}` 或 Android 任務不對時 應 照既有規則擋下、訊息的設定鍵 應 指到那一組的指令(模組組指到表的那一列),Android 任務檢查讀的建置檔 應 是表的鍵那個資料夾的;當守衛測試同名落在多個模組時 不應 擋整次執行,被它守而沒被別支測試殺掉的壞法 應 判跑不出結果、帳上的原因以 `模組指令表:` 開頭,被別支測試殺掉的 應 照樣判殺掉;逐列回呼帶回的模組跟開跑前算的不一樣時那一列 不應 採計;算組鍵用的設定 應 是照引擎那一支取根函式載入的 [test:t_choice_kill_module_cmd] [scope:3]
- [S4] 當執行裡有模組組時,判定事件 應 把模組組的快篩種類與沒跑乾淨的原因寫在 `module_merge_kind`、run 事件 應 把模組組的快篩狀態寫在 `module_groups`,既有的 `merge_kind`、`merge_why` 與 run 那筆六個 `merge_` 字典欄位 應 只含無模組組;開跑 應 印一行分組說明;舊帳的殺掉列沒有模組欄時 應 照認,舊帳的存活列若 `aborted` 裡有名字屬於現在分得到模組組的測試 應 重跑、否則 應 照既有規則帶過去;兩個子程序平行跑與單一程序跑,每行的判定、`killing_test`、`killing_module` 應 相同 [test:t_choice_kill_module_ledger] [scope:3,4,6]
- [S5] 當人裁綁的測試在表內模組時,兩條路的事前檢查 應 看那個模組的指令、殺傷力 應 用那條指令量基準(原碼上是綠)並跑壞法,訊息 不應 再出現空窗期提示,選擇點那條路寫的帳 應 帶引擎交回的模組;平台的表有錯、或那支測試同名落在多個模組時 應 在叫引擎之前拒絕、回結束碼 2、計劃不動,標準錯誤那一句在固定的 `擋下:` 之後接 `模組指令表:`;Android 任務檢查在模組指令不對時訊息 應 點名模組並指到表的那一列、不印「模組候選」那一行;引擎回的錯誤列說明以 `模組指令表:` 開頭時下一步建議 應 是修表或改名那一句;`_situation_rule_kill_advice` 應 只收一個參數,兩句空窗期常數與 `_situation_rule_module_gap` 不應 還在 [test:t_situation_rule_module_cmd] [scope:1,5]
- [S6] 當設定沒有 `module_cmds` 時,`lumos choice-kill`、`lumos situation-rule` 的判定、終端輸出、治理帳每一筆的鍵與值、續跑快取的檔名 應 跟改之前相同 [test:t_choice_kill_no_table_same] [keeps] [scope:1,2,3,4,5]
- [S7] 當同一份帳分別配上有表與沒表的設定時,`lumos choice-points`、推送前規格閘的選擇點判定、`lumos code-loop pass` 的選擇點預判三處的輸出與結束碼 應 相同;帳裡帶新欄位的列 不應 讓這三處出錯或改判 [test:t_choice_kill_module_ledger] [scope:6]
- [S8] 當有表的平台底下有資料夾列不出來、而查的測試名不在索引裡時,共用查法 不應 退回平台指令、應 回一句點名資料夾的錯誤;測試名在索引裡時 應 照索引回;平台根取不到絕對路徑時 應 回錯誤、不應 讓例外穿出去;沒有表的平台 應 不受影響 [test:t_module_cmd_index_gaps] [scope:7]
- [S9] 當工作目錄未提交的變更只有治理帳那一支檔時,殺傷力驗證 不應 印「有未提交變更」的警告;還有別的檔時 應 照印 [test:t_guard_kill_dirty_gov_only] [scope:7]
- [S10] 當實作完成時,〈筆記與說明同步清單〉列的每一處 應 都改到,四行回頭條件 應 各自照清單收掉 [manual:實作後逐處打開核對,結果記進本計劃實作紀錄] [scope:8]
- [S11] 當實驗專案的副本寫好模組指令表時,`lumos choice-kill` 對一行被純 Kotlin 模組的測試守著的改動 應 判殺掉、帳上帶那個模組,`lumos situation-rule` 對同一個模組的一支測試 應 量到基準綠並判殺掉 [manual:在實驗專案的副本實跑兩道指令,輸出重點與問題單第 12 點那一次觀察寫成驗證紀錄並用 plan_refs 連回本計劃] [scope:9]

## 預期值表

這張表每改一次(增列、改預期、改理由欄)都要重新簽核(`lumos signoff <計劃> --expected`):簽核記的是整張表的指紋,表一動舊簽核就對不上,推送前會被擋。

設定例(下面叫「例設定」):平台 `android`(profile 是 `kotlin-junit`),平台根是專案根,`run_cmd` 是 `gradlew :app:testDebugUnitTest --tests '*{method}'`;表有三列:`core/money` → `gradlew :core:money:test --tests '*{method}'`(純 Kotlin 模組,任務是 `test`,接不上合批編譯、覆蓋與感染觀測);`feature/checkout/impl` → `gradlew :feature:checkout:impl:testDebugUnitTest --tests '*{method}'`;`feature/cart` → `gradlew :feature:cart:testDebugUnitTest --tests '*{method}'`。專案樹:`app`、`core/money`、`feature/checkout/impl`、`feature/cart`、`lib/extra` 各有建置檔(`lib/extra` 沒列進表)。測試(每個模組兩支不同名的,合併快篩才會啟動):`appOnly`、`appTwo` 在 app;`moneyOnly`、`moneyTwo` 在 core/money;`checkoutOnly`、`checkoutTwo` 在 feature/checkout/impl;`cartOnly`、`cartTwo` 在 feature/cart;`extraOnly` 在 lib/extra;`zeroIsRejected` 在 core/money 與 feature/checkout/impl 各一份。`gradlew` 是測試用的假腳本:依收到的任務名與測試名決定回綠或紅(只有任務對到那支測試所在的模組才找得到它)、照 Gradle 的位置寫測試結果檔,並把收到的參數記下來供比對。「行 M」是 core/money 正式碼的一行,壞法會讓 `moneyOnly` 紅;「行 C」是 feature/checkout/impl 正式碼的一行,壞法會讓 `checkoutOnly` 紅。組鍵的寫法:無模組組寫 `android`,模組組寫 (`android`, `core/money`)。「標準錯誤那一句」指 `擋下:` 開頭的那一行。

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 例設定;行 M 被 `moneyOnly` 守著;跑 `lumos choice-kill` | 假腳本記到的基準與壞法兩次都是 `:core:money:test`、沒有 `:app:testDebugUnitTest`;判殺掉;判定事件 `killing_test` 是 `android:moneyOnly`、`killing_module` 是 `core/money`、`modules` 是 [`core/money`] | 本計劃〈治理帳〉每個壞法那一筆;〈選擇點端〉組配方 |
| S1 | 例設定;一行被 `extraOnly` 守著(模組沒列進表) | 假腳本記到 `:app:testDebugUnitTest`;判定事件沒有 `killing_module`、沒有 `modules`、沒有 `module_merge_kind` 三鍵 | [[Projects/多模組依模組選測試指令_計劃]]〈共用查法〉:不在表裡的模組用平台指令;本計劃〈治理帳〉:新欄位有才寫 |
| S1 | 例設定;直接叫引擎並要它交回結果,臨時配方綁 `moneyOnly`、自帶 `module` 是 `feature/checkout/impl` | 交回的那一列 `module` 是 `core/money`;假腳本記到 `:core:money:test` | 本計劃〈組鍵〉:配方自帶的模組欄丟掉;交回呼叫端的結果多帶 `module` |
| S1 | 例設定;行 C 被 `checkoutOnly`、`checkoutTwo` 守著,壞法是可觀測的那一類而且兩支都沒抓到(存活),觸發感染觀測 | 感染觀測那一次假腳本記到的任務都以 `:feature:checkout:impl:` 開頭,沒有 `:app:` 開頭的;這一行有一筆感染觀測事件 | 本計劃〈組鍵〉:感染觀測那一次引擎呼叫同樣分組;〈選擇點端〉感染觀測 |
| S1 | 例設定並開覆蓋與合批編譯;行 M 被 `moneyOnly`、`moneyTwo` 守著,壞法存活 | (`android`, `core/money`) 那一組:假腳本沒有收到任何 `compile` 開頭的任務;沒有覆蓋資料檔(問位置回 None);兩支測試各自逐支跑過壞法;感染觀測結果是不觀測(`unobserved`);判定是存活 | 本計劃〈選擇點端〉加速路徑推形狀:任務不是 `test<變體>UnitTest` 的退回逐支跑 |
| S2 | 例設定並開覆蓋;一行被 `checkoutOnly` 與 `cartOnly` 兩支守著;只讓 (`android`, `feature/checkout/impl`) 那一組交回覆蓋資料 | 這一行還沒有判定事件;另一組也交回之後才有 | 本計劃〈狀態逐項去向〉`on_prep` 那一列:到齊判定比組鍵 |
| S2 | 同上兩支測試;(`android`, `feature/cart`) 先跑完留下 `cartOnly` 的列,之後 (`android`, `feature/checkout/impl`) 那一組合批編譯判壞法編不過、換候選 | 換完之後這一行的列裡 `cartOnly` 那一列還在、`checkoutOnly` 的舊列不在;這一行的 `plats` 仍是兩個組鍵 | 本計劃〈選擇點端〉取配方與換候選 |
| S2 | 例設定;兩行,一行被 `checkoutOnly`、`checkoutTwo` 守,一行被 `cartOnly`、`cartTwo` 守;讓 (`android`, `feature/checkout/impl`) 的合併快篩連續沒跑乾淨到斷路器跳開 | (`android`, `feature/cart`) 的快篩開關仍是開;run 事件的 `module_groups` 裡只有 `feature/checkout/impl` 那一項帶 `merge_trips`;run 事件的 `merge_trips` 是空物件 | 本計劃〈狀態逐項去向〉`_KillMerge` 各列;〈治理帳〉run 那一筆 |
| S2 | 例設定;一行只被 `cartOnly` 一支守著 | (`android`, `feature/cart`) 那一組的快篩沒有啟動(假腳本沒有收到一次帶兩個測試名的呼叫);判定事件 `module_merge_kind` 那一項的 `kind` 是 `none`;run 事件 `module_groups` 那一項的 `merge_off` 是 `合併道不足 2 支` | 本計劃〈選擇點端〉加速路徑推形狀:合併快篩既有的門檻 |
| S2 | 例設定並開覆蓋與抽查;行 C 被 `checkoutOnly`、`checkoutTwo` 守,覆蓋判只有 `checkoutOnly` 經過;這一行被抽到、照跑全部,被 `checkoutOnly` 殺掉 | 抽查那筆事件 `wrong` 是否(殺掉它的測試在經過的測試裡);`killing_test` 是 `android:checkoutOnly` | 本計劃〈狀態逐項去向〉`audit_done` 那一列 |
| S2 | 對 `checkoutOnly`(模組組)、`cartOnly`(模組組)與 `appOnly`(無模組組)各算一次續跑快取檔名;再用沒寫表的同一份設定算 `appOnly` | 兩個模組組的檔名不同;`appOnly` 在有表與沒表時檔名逐字相同 | 本計劃〈狀態逐項去向〉續跑快取那一列 |
| S2 | 例設定但把 `feature/checkout/impl` 那條指令的 Gradle 路徑寫成 `:checkout:testDebugUnitTest`(資料夾仍是 `feature/checkout/impl`);問測試結果資料夾與覆蓋資料檔的位置 | 兩個位置都在執行目錄的 `feature/checkout/impl` 底下,不是 `checkout` 底下 | [[Projects/Android多模組支援總路線_計劃]] 根因三;本計劃〈狀態逐項去向〉結果資料夾那一列 |
| S2 | 對清單 [(`android`, `core/money`), `android`, `ios`, (`android`, `app2`)] 帶 `_kill_gkey_sort` 排序 | 回 [`android`, (`android`, `app2`), (`android`, `core/money`), `ios`],沒有例外 | 本計劃〈組鍵〉四支小函式 |
| S3 | 例設定但表多一個鍵 `nope`(沒有建置檔,所以表有錯);行 M 被 `moneyOnly` 守著;跑 `lumos choice-kill` | 結束碼 2;標準錯誤那一句以 `擋下:模組指令表:平台 android 的 module_cmds 有錯——` 開頭、含 `選擇點沒跑,帳沒動` 與 `platforms.android.module_cmds`;治理帳沒有新增任何一筆;假腳本沒被叫過 | 本計劃〈選擇點端〉開跑前的檢查:表有錯 |
| S3 | 例設定但 `core/money` 那條指令拿掉 `{method}`;行 M 被 `moneyOnly` 守著 | 結束碼 2;標準錯誤那一句是 `擋下:.lumos/config.json 的 platforms.android.module_cmds["core/money"] 要是含 {method} 的字串(只跑那一支測試);整套一起跑判不出是哪支守住這一行` | 本計劃〈選擇點端〉開跑前的檢查;[[Projects/多模組依模組選測試指令_計劃]]〈設定鍵的印法與空窗期提示〉 |
| S3 | 例設定但 `feature/cart` 那條指令寫成 `gradlew :cart:test --tests '*{method}'`,而且 `feature/cart` 的建置檔含 Android 外掛字樣(`com.android.library`);專案裡沒有 `cart` 這個資料夾;一行被 `cartOnly` 守著 | 擋下、結束碼 2;標準錯誤第一行以 `擋下:模組 feature/cart 的測試指令跑不了單支 Android 單元測試` 開頭、整段不含 `預設平台的 run_cmd`、不含 `模組候選`;有一行含 `platforms.android.module_cmds["feature/cart"]`;有一行以 `  模組:feature/cart` 開頭 | 本計劃〈選擇點端〉Android 任務檢查:建置檔用表的鍵那個資料夾 |
| S3 | 例設定;一行只被 `zeroIsRejected` 守著 | 不擋整次執行;標準錯誤有一行以 `⚠ 模組指令表:有 1 支守衛測試同名落在多個模組` 開頭;這一行判跑不出結果,判定事件的 `reason` 以 `模組指令表:` 開頭並含 `core/money` 與 `feature/checkout/impl`;假腳本沒有收到 `zeroIsRejected` | 本計劃〈選擇點端〉同名測試跨模組與判定;[[Projects/多模組依模組選測試指令_計劃]]〈一般殺傷力驗證〉:不替它挑一支跑 |
| S3 | 例設定;行 M 被 `zeroIsRejected` 與 `moneyOnly` 兩支守著,壞法讓 `moneyOnly` 紅 | 判殺掉,`killing_test` 是 `android:moneyOnly` | 本計劃〈選擇點端〉判定:排在「有測試強殺掉」之後 |
| S3 | 守衛資料的 `gkeys` 記 `moneyOnly` 的組鍵是 (`android`, `core/money`);餵一列平台 `android`、沒有 `module` 的殺掉列給逐列回呼 | 這一列不採計;記成錯誤列,說明以 `模組指令表:這支測試開跑前後分到的模組不一樣` 開頭 | 本計劃〈選擇點端〉核對兩邊分組一致 |
| S3 | 知識庫放在 repo 的子資料夾 `sub/docs/` 底下、`sub/.lumos/config.json` 是例設定、repo 最上層沒有設定檔;對守衛測試 `moneyOnly` 叫 `_choice_gkeys` | `guard["gkeys"]` 裡 `moneyOnly` 的組鍵是 (`android`, `core/money`)(照 `sub` 那一份設定算的) | 本計劃〈選擇點端〉組鍵在開跑前算一次:取設定用引擎那一支取根函式 |
| S4 | 例設定;一行被 `appOnly`、`appTwo`、`checkoutOnly`、`checkoutTwo` 四支守著,兩組都跑了合併快篩且通過 | 判定事件 `merge_kind` 是 {`android`: `pass`};`module_merge_kind` 是 [{`platform`: `android`, `module`: `feature/checkout/impl`, `kind`: `pass`}];沒有 `merge_why` 鍵 | 本計劃〈治理帳〉每個壞法那一筆 |
| S4 | 同上四支測試,但 (`android`, `feature/checkout/impl`) 那一組的快篩沒跑乾淨(原因字串記作 W) | `module_merge_kind` 那一項 `kind` 是 `unclean`、`why` 是 W;判定事件沒有 `merge_why` 鍵(無模組組跑乾淨了) | 本計劃〈治理帳〉:`merge_why` 只放無模組組,模組組的原因併進 `module_merge_kind` |
| S4 | 例設定;行 C 只被 `checkoutOnly`、`checkoutTwo` 守著 | 判定事件 `merge_kind` 是空物件;run 事件六個 `merge_` 字典欄位都是空物件;標準輸出有一行以 `依模組分組:` 開頭、含 `android(模組 feature/checkout/impl) 2 支測試` | 本計劃〈治理帳〉與〈選擇點端〉開跑的分組說明 |
| S4 | 舊帳有一筆行 M 的殺掉列,`killing_test` 是 `android:moneyOnly`、沒有 `killing_module`;現在用例設定再跑 | 這一行不重跑(照認) | 本計劃〈選擇點端〉舊帳:殺掉照認 |
| S4 | 舊帳有一筆行 M 的存活列,`aborted` 是 [`moneyOnly`](只有測試名);守衛測試指紋沒變;現在用例設定再跑 | 這一行重跑 | 本計劃〈選擇點端〉舊帳:存活的例外 |
| S4 | 舊帳有一筆存活列,`aborted` 是空清單或 [`appOnly`];守衛測試指紋沒變;例設定 | 這一行不重跑(照既有規則帶過去) | 本計劃〈選擇點端〉舊帳:例外不成立時既有規則不變 |
| S4 | 兩個平台 `android`(例設定)與 `android2`(沒有表)各有一支守衛測試叫 `sharedName`,`android` 那一支在 core/money;舊帳存活列的 `aborted` 是 [`sharedName`] | 這一行重跑 | 本計劃〈選擇點端〉舊帳:名字怎麼對回測試(同名跨平台保守重跑) |
| S4 | 例設定;四行(兩行被 `checkoutOnly`、`checkoutTwo` 守,兩行被 `cartOnly`、`cartTwo` 守)分別用單一程序與兩個子程序平行跑 | 兩種跑法每行的判定、`killing_test`、`killing_module` 相同;分組說明那一行在平行時只出現一次 | 本計劃〈不用改的三處與平行〉;〈選擇點端〉開跑的分組說明 |
| S5 | 例設定;人裁(情境段那條路)綁 `moneyOnly`,壞法會讓它紅 | 假腳本記到的基準是 `:core:money:test`、原碼上是綠;判殺掉;輸出不含「還不會依模組換指令」 | 本計劃〈人裁〉情境段那條路;[[Issues/多模組專案只能設一條測試指令]] |
| S5 | 同上,走選擇點那條路(`--point`),`--test` 是 `android:moneyOnly` | 假腳本記到的基準是 `:core:money:test`;判殺掉;那筆帳的 `killing_test` 是 `android:moneyOnly`、`killing_module` 是 `core/money` | 本計劃〈人裁〉模組從哪裡來 |
| S5 | 例設定但表有錯(同 S3 第一列);人裁綁 `moneyOnly` | 結束碼 2;標準錯誤那一句以 `擋下:模組指令表:平台 android 的 module_cmds 有錯——` 開頭、以 `殺傷力沒跑,計劃沒動` 結尾;計劃檔沒被改;假腳本沒被叫過 | 本計劃〈人裁〉兩條路的拒絕 |
| S5 | 例設定;人裁綁 `zeroIsRejected` | 結束碼 2;標準錯誤那一句以 `擋下:模組指令表:` 開頭、含 `core/money` 與 `feature/checkout/impl`、以 `殺傷力沒跑,計劃沒動` 結尾;假腳本沒被叫過 | 本計劃〈人裁〉兩條路的拒絕 |
| S5 | 例設定但 `feature/cart` 的指令與建置檔同 S3 Android 任務那一列;人裁綁 `cartOnly` | 結束碼 2;標準錯誤第一行以 `擋下:模組 feature/cart 的測試指令跑不了單支 Android 單元測試` 開頭;整段不含 `模組候選` | 本計劃〈選擇點端〉Android 任務檢查(人裁共用同一支) |
| S5 | 對 `_situation_rule_kill_advice` 給一列判定是錯誤、說明以 `模組指令表:` 開頭的結果;再給一列判定是基準不綠的 | 前者回 `照上面那句修模組指令表,或把同名的測試改名;修好、提交後再跑`;後者回改之前那句「先讓綁定的那支在原碼上真的跑到而且綠…」;函式只收一個參數 | 本計劃〈人裁〉下一步建議 |
| S5 | 在工具主程式原文裡找 `_SITUATION_RULE_MODULE_GAP_HINT`、`_SITUATION_RULE_MODULE_GAP_ADVICE`、`_situation_rule_module_gap` | 三個名字出現次數都是 0 | 本計劃〈人裁〉拿掉空窗期提示 |
| S7 | 一份含行 M 殺掉列(帶 `killing_module`、`modules`、`module_merge_kind`)的帳;分別配例設定與拿掉表的設定,跑 `lumos choice-points`、推送前的選擇點判定、`lumos code-loop pass` 的選擇點預判 | 三處在兩種設定下的輸出與結束碼兩兩相同;假腳本沒被叫過 | 本計劃〈不用改的三處與平行〉 |
| S8 | 例設定;把 `core/money` 底下放測試的資料夾權限改成能進不能列;查 `moneyOnly` | 共用查法回錯誤、不回指令;錯誤含 `列不出來` 與那個資料夾;合約測試閘對它判證不出(不是用 `:app:testDebugUnitTest` 跑) | [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] 第 1 點;本計劃〈問題單 13 點處置〉索引不完整 |
| S8 | 同上的權限;查 `appOnly`(在索引裡) | 回一項、指令是平台的 `run_cmd` | 本計劃〈問題單 13 點處置〉索引不完整:名字在索引裡照索引回 |
| S8 | 沒寫表的設定;同樣把一個測試資料夾改成能進不能列;查裡面的測試 | 回一項平台的 `run_cmd`(跟改之前相同) | 本計劃〈問題單 13 點處置〉索引不完整:沒有表的平台不建這份索引 |
| S8 | 例設定、平台根寫成相對路徑;把取絕對路徑換成會丟 `FileNotFoundError` 的替身;查 `moneyOnly` | 共用查法回錯誤、含 `取不到絕對路徑`;沒有例外穿出去 | [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] 第 6 點;本計劃〈問題單 13 點處置〉取不到絕對路徑 |
| S9 | 工作目錄只有治理帳那一支檔有未提交的改動;跑一般殺傷力驗證 | 輸出沒有 `有未提交變更` | [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] 第 13 點;本計劃〈問題單 13 點處置〉只有治理帳改過 |
| S9 | 工作目錄除了治理帳,還有一支正式碼有未提交的改動 | 輸出有 `有未提交變更` 那一句(逐字同改之前) | 本計劃〈問題單 13 點處置〉只有治理帳改過:濾完還有別的行就照印 |
| S10 | 實作完成後打開〈筆記與說明同步清單〉列的每一處 | 每一處都已照清單改;四行綁 `t_choice_kill_module_cmd` 的回頭條件各自帶 `[closed:…]`;問題單多一行管剩下各點的回頭條件;全檔搜「空窗期」與「還不會依模組換指令」沒有殘留的現況描述 | 本計劃〈筆記與說明同步清單〉 |
| S11 | 實驗專案的副本(四個模組,表照 [[Verification/多模組依模組選測試指令實驗專案實跑]] 那一份);改 `core/money` 正式碼一行後跑 `lumos choice-kill`;再對 `core/money` 的一支測試跑 `lumos situation-rule` | 選擇點:那一行判殺掉,判定事件 `killing_module` 是 `core/money`,實際執行的任務是 `:core:money:test`;人裁:基準綠、判殺掉、輸出沒有空窗期提示;同名的 `zeroIsRejected` 在選擇點出現一行同名提醒 | [[Verification/多模組依模組選測試指令實驗專案實跑]] 記的四個模組與各自的任務;本計劃〈範圍〉第 9 項 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 臨時配方也依模組分組、一個模組組一棵樹一條指令 | 變異測試工具對多模組都是「一個模組一份設定、一次執行」:cargo-mutants 預設每個壞法只跑一個套件的測試,PIT 的 Gradle 外掛每個子專案各自套用,Stryker.NET 從被測專案起跑;Gradle 從根目錄廣播篩選會讓沒有那支測試的模組失敗 | https://mutants.rs/workspaces.html ;https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md ;https://stryker-mutator.io/docs/stryker-net/configuration/ ;https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835 |
| 照「測試所在的模組」換指令,不照「被改檔所在的模組」 | 守衛測試可以在別的模組;PIT 文件也把「測試在別的模組」列為要明寫設定的情形 | https://pitest.org/aggregating_tests_across_modules ;[[Projects/多模組依模組選測試指令_計劃]] |
| 配方自帶的模組欄不採、由引擎填 | 前半已定「模組平台資料使用者寫不到」;臨時配方是呼叫端組的字典,採用它等於開一個繞過分組的入口 | [[Projects/多模組依模組選測試指令_計劃]] ;[[Systems/guard-kill]] |
| 組鍵:無模組組用平台名字串、模組組用 tuple | 字串接起來的鍵擋不住平台名裡出現分隔字;tuple 與字串永不相等,而且設定、命令列、筆記只產得出字串;無模組組沿用原本的值才能保證沒寫表的專案不變 | [[Systems/guard-kill]] ;[[Systems/test-profile-multiplatform]] |
| 治理帳的模組組資料寫成清單、不寫成以組鍵為鍵的物件 | JSON 的鍵只能是字串;把平台名與資料夾接成字串當鍵會回到「分隔字可能撞」的問題 | https://www.rfc-editor.org/rfc/rfc8259#section-4 |
| 既有治理帳欄位只放無模組組、模組欄位有才寫 | 沒寫表的專案帳要逐鍵相同;讀端只原樣帶過這些欄位 | [[Systems/規格閘]] ;[[Systems/reversibility-governance-ledger]] |
| `killing_test` 維持「平台:測試名」,模組另放 `killing_module` | 舊帳與人裁都用這個寫法比對;改寫法會讓舊的殺掉列全部對不上 | [[Systems/規格閘]] |
| 表有錯:選擇點開跑前整次擋(結束碼 2),人裁事前拒絕 | 跟既有「指令沒有 method」同一級;設定壞了不該留下半套帳 | [[Systems/規格閘]] ;[[Systems/棧別提問表態閘]] |
| 同名測試跨模組:選擇點記跑不出結果(別支殺掉仍算殺掉),人裁事前拒絕 | 前半已定「不替它挑一支跑,挑錯就是拿不相干的測試背書」;選擇點一行有多支守衛測試,只擋那一支才不會讓整次白跑 | [[Projects/多模組依模組選測試指令_計劃]] ;[[Verification/多模組依模組選測試指令實驗專案實跑]] |
| 換候選只清這一組的列 | 既有對平台組的取捨(前面的組不會再跑,清掉就永遠湊不齊)原樣沿用 | [[Systems/規格閘]] |
| 選擇點端開跑前自己算組鍵(用引擎那一支取根函式載入設定),逐列回呼再核對一次 | 到齊判定要在引擎開跑前就知道一行有幾組;守衛資料與引擎的取根函式不同,統一用引擎那一支兩邊才同源;核對只防跑到一半搬檔 | [[Systems/guard-kill]] ;[[Systems/規格閘]] |
| 舊帳的存活列:當時拿掉的測試(帳上只有測試名)現在有同名的測試分得到模組組就重跑 | 守衛測試指紋不含指令;表新增後原本量不到的測試可能殺得掉;帳上不帶平台,同名跨平台時寧可多跑 | [[Systems/規格閘]] |
| 續跑快取檔名模組組多算一格 | 快取資料夾指紋已含設定檔;多一格防「不改設定只搬建置檔」 | [[Systems/guard-kill]] |
| 模組組的測試結果與覆蓋資料檔位置、Android 任務檢查讀的建置檔,都用表的鍵當資料夾 | 實測:結果檔跟資料夾走,不跟 Gradle 路徑走 | [[Verification/Android多模組實驗專案實跑基線]] |
| 不開建置快取、不設組數上限、總時限不變 | 量到每組第一次建置 34.3 到 52.1 秒、帶建置快取 16.1 到 26.7 秒(每格一次);依序跑不疊加資源 | [[Verification/Android多模組實驗專案實跑基線]] |
| 編譯預算跨組共用一個總額 | 預算的定義是總時限的比例,不是每組的比例 | [[Systems/guard-kill]] |
| 索引不完整時名字不在索引裡回錯誤、不退回平台指令 | 問題單第 1 點:安靜改用平台指令是這張單裡唯一會讓結果錯的 | [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] |
| 只有治理帳改過不印未提交警告,只濾那一支檔 | 治理帳是工具自己寫的;濾整個資料夾會蓋掉筆記未提交的真提醒 | [[Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口]] |
| 只對改到的行產生壞法(選擇點流程既有的做法,這批不改) | 大型程式庫的變異測試只在審查時對改動的行做、並限制每行的壞法數 | https://arxiv.org/pdf/2102.11378 |

## 回退

revert 是動到工具主程式與測試總檔的改動,照一般流程走(推送前的閘、高風險代碼審、測試總檔簽名)。退版前後要做的事:

- 行為:有表的專案回到前半做完時的狀態——選擇點與人裁只用平台指令,表內模組的測試量不到基準;合約測試閘與一般殺傷力驗證照舊依模組換指令(那是前半,不受影響)。
- 空窗期提示:revert 會把兩句常數、`_situation_rule_module_gap` 與釘住它們的測試一起帶回來,人裁重新印提示。
- 治理帳:新版寫下的列帶 `killing_module`、`modules`、`module_merge_kind`、`module_groups`;交回呼叫端的結果列多 `module`(只有人裁與 `kill-add --try` 讀,舊版不認得這一鍵、不讀它)。舊版的型別表不認得這四個鍵;實作時用一筆帶這四鍵的假帳跑舊版的讀端(選擇點讀帳、治理帳統計)確認是略過不是出錯,結果記進實作紀錄。舊版讀到模組組留下的殺掉列會照認(`killing_test` 的寫法沒變);讀到存活列會照既有規則帶過去,而那支測試在舊版又量不到了——結果是那一行維持存活、不會被誤判成守住。
- 續跑快取:模組組的檔名舊版算不出來,留著沒人讀,照既有的過期規則清掉。
- 筆記:〈筆記與說明同步清單〉改掉的各處要改回(三篇 Systems 筆記的小節、四行回頭條件把 `[closed:…]` 拿掉並把日期往後改)。由做退版的人照清單逐處做,記進退版那次的提交說明。
- 問題單第 1、6、13 點的修補跟著一起退;若只想退選擇點與人裁、留這三點,要另開提交把它們撿回來(三點各自的測試獨立,可以單獨留)。
- revert 之後本計劃條款綁的 `[test:]` 會懸空,status 改 superseded 或在實作紀錄記一句「已撤回」。

## 實務隱患

- 守衛面:這份計劃改選擇點流程與人裁兩道守衛的執行路徑,也動引擎的分組條件,風險高,走完整設計審與代碼審。最要緊的三件事:沒寫表的專案一個位元都不能變(S6);不能開出「測試沒跑到卻判守住」的入口(同名、表有錯、索引不完整、兩邊分組不一致四處都判跑不出結果或擋下,不判存活也不判殺掉);兩個模組組的狀態不能互蓋(S2)。
- 已排除:金流:不碰任何算錢或記點數的程式;改的是「選擇點與人裁跑哪條測試指令」。
- 已排除:對外送出:不呼叫外部服務、不寄送;指令是使用者自己寫在設定裡、本機執行的,跟 `run_cmd` 同一個信任邊界。
- 不可逆:治理帳是只增不改的檔,這次多寫四個欄位。寫進去的列撤不回,但既有欄位的意思不變;回退節已寫舊版讀到新欄位的處理。
- 換候選之後,前面已經跑完的組留下的是舊候選的列:一行的測試跨兩個模組組、後一組換了候選時,判定會把「前一組對舊壞法的結果」與「後一組對新壞法的結果」合起來看。這是多平台時既有的取捨,但有表之後一行跨組會比以前常見(以前要同語言兩個平台才會發生)。前一組的列若是強的殺掉,那一行照判殺掉(殺掉的是舊候選,帳上記的壞法身分卻是新候選,這一點既有行為就有);前一組的列是存活時,最壞是新候選其實前一組殺得掉、卻因為前一組不會再跑而被記成存活,多一次人看,不會少擋。設計審請確認:前一組已經殺掉的行,後一組的合批編譯還會不會替它換候選(會的話要不要在換候選前先看這一行是不是已有強的殺掉列)。
- 同名測試只要存在,被它守而沒被別支殺掉的壞法一律落到跑不出結果:實驗專案就有一組(`zeroIsRejected` 在兩個表內模組、指令不同)。出口是改名;訊息每次開跑提醒一次。
- 選擇點端與引擎各算一次分組:選擇點端改用引擎那一支取根函式(`_repo_root_from_env`)載入設定來算,兩邊同一個根、同一支分組函式;另有逐列核對保底,核對不過的列判跑不出結果。知識庫放在 repo 子資料夾的佈局(守衛資料的根與引擎的根不同)在這批之前就存在:守衛測試的平台名在引擎那份設定裡找不到時,引擎照既有行為記「平台不在設定裡」的錯誤列,這批不改這個行為。
- 認模組讀工作目錄、跑測試在隔離樹(那個提交):工作目錄有未提交的搬檔時兩邊會不一致,既有的未提交提醒涵蓋(第 13 點的修補只濾治理帳一支檔,不影響這個提醒)。
- 組多時跑不完:總時限不變,排在後面的組可能每次都輪不到(順序固定依組鍵排)。續跑快取會讓前面的組第二次跑得快,所以多跑幾次會往後推進;但沒有量過真實專案要幾次。
- 表有錯時選擇點整次擋下:寫錯一個鍵,所有碰到那個平台的推送都過不了選擇點那一道,直到修好;訊息點名平台與載入時那句錯誤。
- 索引不完整的修補動到前半已經審過的共用查法:有表的平台只要平台根底下任何一個非略過的資料夾列不出來,名字不在索引裡的綁定測試就從「用平台指令跑」變成「證不出」。這是刻意的(原本是安靜跑錯指令),但會讓原本碰巧綠的推送被擋;訊息點名資料夾。
- 人裁治理帳那一筆的形狀、`_choice_kill_judge` 原因欄的長度上限、治理帳型別表的確切寫法,這份計劃只寫了要加什麼;實作時照那幾支函式現有的寫法加,加的位置記進實作紀錄。
- 另一個會談若同時在改選擇點流程的函式,實作前先問一次、對過改動範圍再動手。

REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-06-30] 問使用者:有表的專案跑選擇點有沒有碰過「時限到了、後面的模組組每次都輪不到」或「一次要跑的模組組超過十個」。碰過就量那個專案每組第一次建置的秒數,重新決定要不要開建置快取或設組數上限;沒碰過、或到期時問不到答案,就在這一行後面加 `[closed:日期 沒有回報]` 結案。
REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-06-30] 翻治理帳數「判定事件帶 `modules` 而且清單有兩項以上」的筆數(一行跨兩個模組組);有的話抽幾筆看換候選後混到舊候選列的情形有沒有造成誤判存活,有就開計劃讓換候選時把別組的列一起作廢重跑;一筆都沒有就加 `[closed:日期 沒有跨組的行]` 結案。

## 審計修正紀錄

(設計審開始後逐輪記在這裡。)

## 實作紀錄

(實作時記:同步清單逐處核對的結果、全檔搜「空窗期」的命中處、舊版讀新帳欄位的確認、治理帳新欄位加在哪幾支函式。)
