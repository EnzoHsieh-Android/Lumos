---
type: project
status: doing
created: 2026-11-28
updated: 2026-11-28
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/guard-kill
  - Systems/規格閘
  - Systems/pitfalls-code-loop
related:
  - "[[Projects/選擇點存活回指條款_計劃]]"
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
---
# 選擇點存活處置提速_計劃

## 白話

實驗專案批 4b 跑完選擇點變異後,116 個存活從判讀到收斂花了大半天:6 個判讀代理約十分鐘;編排者逐條決定處置;實作代理補 66 筆測試與 19 條條款約 70 分鐘(每筆手動套壞法驗紅);接著為了補的測試再開一個代碼審迴圈,跑滿三輪 22 席;最後還要整批重跑選擇點變異。最花時間的是後兩段:補測試時人手驗紅,以及只改測試卻走了最高分級的審查。

使用者 2026-11-28 裁:「先停下4b,優先把這個問題、選擇點類型優先、加速處置都做好」,經問答確認「加速處置」是存活處置流程提速;同日聽完調研後同意先不設壞法數上限、先做下面幾項(調研時提的「乾節點補記 log」前掃查到已有:型錄乾節點 A-1 早就把根接收者是 `Log`、`Timber`、`logger`、`log` 的呼叫判乾,不再做)。這份改四件事:

1. **專案可以宣告「只在除錯版的資料夾」,那裡的改動不挑選擇點。** 這次 116 個存活有 20 個在除錯版資料夾,全被判「不是需求」放行。預設不排除;專案在設定裡寫明資料夾與理由才生效。
2. **`choice-kill --only` 一次收多行。** 補測試的代理補完一批就用它驗,驗出殺掉直接記帳,不必人手套壞法、也不必最後整批重跑。
3. **判成等價的先反證。** 判讀員判第 4 層(建議等價)的,先派一個代理試著寫測試殺掉它;殺得掉改判第 3 層補測試,殺不掉才照等價放行。只靠提示的語言模型判等價只有五成多準,Meta 加了前處理與反證才到九成五。這一項是流程,寫進手冊與判讀材料的作答說明,不加機制。
4. **命中風險型樣、但改動裡的程式檔全是測試檔時,風險分級最高到 standard。** 命中風險型樣或新告警原本一律 high;只改測試(加上筆記、計劃、放行紀錄這類非程式檔)而命中的改成 standard(一席審查加一席架構對齊)。沒命中的照舊(只改測試沒命中本來就是 light)。碰到任何一支非測試的程式檔就照舊 high。殘留索引那一層(新增殘留、合約改字等)照舊最先判 high。

WHY:改動裡的程式檔全是測試檔時,命中風險型樣或新告警只到 standard [出處:2026-11-28 使用者裁(原話見〈白話〉);實驗專案批 4b 存活處置迴圈跑滿三輪 22 席] [因:只改測試不會讓產品做出錯的行為,最壞是測試守不住,這由選擇點變異重跑與代碼審的測試品質席抓] [不選:維持 high(三輪多席,牆鐘最長);降到 light(連一席找問題的都沒有,測試寫錯沒人看)] [代價:測試檔裡夾帶的產品邏輯(例如測試輔助檔被正式程式引用)只有一席看] [test:t_pitfall_tier_test_only_caps_standard]

WHY:除錯版資料夾的選擇點排除要專案明寫資料夾與理由 [出處:2026-11-28 編排者依睡前授權裁 20 個除錯頁存活「不是需求」;使用者同日同意先做濾無意義行] [因:除錯版程式不進正式版,壞了只影響人手驗收;但哪個資料夾是「只在除錯版」只有專案知道] [不選:工具自己猜(看資料夾名 debug,會誤排正式程式裡叫 debug 的套件);一律不排] [代價:專案寫錯資料夾就漏挑正式程式;設定要附理由、有測試守] [test:t_choice_points_skip_dirs]

## 實測(來源)

- 實驗專案批 4b(2026-11-28):choice-kill 460 個壞法約 5 小時 50 分(殺掉 327、存活 116、跑不出結果 17);判讀 6 份約 10 分鐘;處置:放行 57(等價 31、不是需求 18、掛住 8)、補 66;補測試代理 4216 秒(約 70 分鐘);為補的測試開的代碼審 `code-分帳本批4b存活處置` 跑滿 3 輪(8、7、7 席);116 個存活裡 20 個在 `app/src/debug`。

## 用詞

- **只在除錯版的資料夾**:專案設定 `choice.skip_dirs`(清單,每項 `{"dir": "<repo 相對路徑前綴>", "why": "<理由≥10 字>"}`)列出的資料夾。
- **命中風險型樣或新告警**:`_pitfall_tier` 收到的 `claims`(pitfalls 的型樣命中加新增告警清單)非空。
- **簿記檔**:`_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS` 列的治理帳、審查帳這類檔,分級不算它們。
- **測試檔(分級用)**:`_choice_is_test(f, ({}, {}))` 判是測試、而且路徑裡沒有 `src/main` 這兩段相連。沿用選擇點那邊改到的行的測試判法(不帶版面就認得 `src/test`、`androidTest`、`testDebug`、`testFixtures`、`sharedTest`、`testing` 模組);排除 `src/main` 是因為 `_nodehome_is_test` 會把 `src/main/.../test/Foo.kt`(正式程式裡叫 test 的套件)與頂層 `test/src/main/` 模組也判成測試。不帶版面是因為分級在推送前的熱路徑上、不列整棵樹。
- **只改測試的改動**:這次範圍扣掉簿記檔之後,`_nodehome_code_kind` 認得是程式的檔非空、而且每一支都是測試檔(分級用)。不用 `_is_code_file`:它一開頭就把測試檔排除,測試檔永遠進不了它。
- **第 4 層**:選擇點存活判讀四層裡的「建議等價」(四層定義在 [[Projects/選擇點存活回指條款_計劃]],作答說明在程式常數 `_CHOICE_LAYER_ANSWER`)。
- **守的測試沒變不重跑**:`_choice_kill_pick` 裡存活過、守它的測試雜湊沒變就不再挑的規則;給 `--only` 時不套用。
- **實驗專案批 4b**:Android 分帳實驗專案的第 4b 批功能,這份的實測都來自它。

## 做法

1. **除錯版資料夾排除**:`.lumos/config.json` 新鍵 `choice.skip_dirs`,讀範圍起點那一版的設定(照 `_trusted_decl_ref` 的做法,被審分支不能改自己的設定來排除自己的選擇點;沒有起點時讀工作目錄)。過濾放在 `_choice_changed` 篩改動行那一層(跟 `_choice_is_test` 同層),choice-points、choice-kill、推送前那道三處都經過它;檔案路徑以清單裡任一 `dir` 開頭(以 `/` 為界,`app/src/debug` 不吃 `app/src/debugger`)的行不挑選擇點。`_choice_changed` 多回傳略過的行數,`_choice_changed_cached` 與推送前那道解構它的地方一起改;choice-points 統計行多一欄「略過(只在除錯版的資料夾):N 行」。新參數叫 `skip_dirs`,跟既有的 `skip`(治理帳算出的跳過集合)不是同一個東西。設定壞了(不是清單、少 why、why 不到 10 個實字、dir 是絕對路徑或含 `..`)→ 整個鍵當沒設、印一行原因(不擋,照舊全挑)。
2. **`--only` 收多行**:`choice-kill --only` 改成可重複給(`action="append"`),解析成一組 (檔, 行);下游把「等於那一個」改成「在這一組裡」:`_choice_kill_pick`、`_choice_kill_scan`、`_choice_kill_precheck`(已放行的行照現在印「不會重跑」、其餘照跑)、`_choice_reach_only_clash`。每一行照現在單行的語意(不受守的測試沒變不重跑限制);`--max-mutants`、`--max-seconds` 照現在對 `--only` 的處理。互斥照舊:只有 `--reach-only` 跟 `--only` 互斥;`--only` 跟 `--no-merge`、`--no-cov`、`--max-mutants` 現在可以同給(手冊教 `choice-kill --no-merge --only <檔>:<行>` 重判),多行也一樣可以。
3. **等價先反證**:lumos-project-notes 的 `commands/06-代碼審與推送.md` 選擇點那幾列(分層判讀與推送被擋的處置)加一步:判讀第 4 層、還沒放行的存活,先派一個代理只看那一行與守它的測試、試著寫一支會殺掉它的測試(用 `choice-kill --only` 驗);殺掉 → 改判第 3 層、測試照補;殺不掉 → 照等價放行,理由附「反證未果:<試了什麼>」。程式常數 `_CHOICE_LAYER_ANSWER` 補一句「第 4 層會被反證」。
4. **只改測試的分級**:`_pitfall_tier` 在 `claims` 非空時,如果這次是只改測試的改動,回 `("standard", "命中風險型樣或新告警,但改動的程式檔全是測試檔")`,不帶 spec-gate 的 light 提示尾巴(命中了就不會是 light);殘留那一層照舊最先判 high;有 claims 而沒有程式檔(只改文件卻命中)照舊 high;沒 claims 照現在(沒程式檔 light、其餘 standard)。
5. 手冊:lumos-code-loop 一頁手冊「什麼時候用」那段補一句「命中風險型樣但只改測試的改動最高 standard」。

## 落點

- [[Systems/guard-kill]]:`--only` 收多行。
- [[Systems/規格閘]]:選擇點略過除錯版資料夾的設定;`_CHOICE_LAYER_ANSWER` 補反證一句。
- [[Systems/pitfalls-code-loop]]:只改測試的改動分級上限。
- 同一提交改的既有句子:[[Projects/選擇點存活回指條款_計劃]] 的處置步驟加反證一步的指路。

## 不做

- 不給每次推送的壞法數設上限(使用者 2026-11-28 同意先不做,等這幾項做完看數字再議)。
- 不做「編譯後位元碼相同就判等價」(TCE):每個存活要單獨再編一次(116 個約一小時),研究顯示只抓得到約三成等價,而這次判讀本身只花十分鐘;省的時間不抵成本。
- 不讓語言模型的等價判斷直接放行:沒有反證不放行(研究:只靠提示五成多準)。
- 不把 Compose 版面修飾、畫面文字列為乾節點:這次 4b 正是版面修飾抓到兩個真問題(提示蓋住按鈕、單位被擠掉)。
- 不改存活判讀的四層分類與判讀材料格式(只補一句說明)。
- 不新增乾節點 log 規則:型錄 A-1 已有;`Log.isLoggable` 也被它判乾,要收窄是另一件事。

## 驗收條款

- [S1] 當專案設定 `choice.skip_dirs` 為 `[{"dir": "app/src/debug", "why": "除錯版資料夾不進正式版"}]` 時,choice-points 應 不挑 `app/src/debug/x/A.kt` 的改動行、照常挑 `app/src/debugger/A.kt` 與 `app/src/main/A.kt`,統計行 應 印略過的行數;設定的 why 只有 3 個字、dir 是 `/abs`、dir 含 `..` 時 應 當沒設、印原因、照舊全挑 [test:t_choice_points_skip_dirs]
- [S3] 當 `choice-kill --only a.kt:3 --only b.kt:7` 時,應 只跑這兩行的壞法、各自不受「守的測試沒變不重跑」限制;只給一個 `--only` 時 應 跟現在相同;`--only a.kt:3 --only b.kt:7 --no-merge` 應 照跑不報錯;`--only` 與 `--reach-only` 同給時 應 照現在報互斥;兩行裡有一行已放行時 應 只印那一行不重跑、另一行照跑 [test:t_choice_kill_only_multi]
- [S4] 當命中風險型樣、範圍裡的程式檔只有 `app/src/test/x/ATest.kt`、`app/src/testDebug/x/BTest.kt` 與筆記時,pitfalls 應 判 standard、理由寫「改動的程式檔全是測試檔」;同一範圍再多一支 `app/src/main/x/A.kt` 時 應 判 high;程式檔只有 `app/src/main/java/x/test/Foo.kt` 時 應 判 high;只改測試但有殘留命中時 應 判 high;命中風險型樣而沒有任何程式檔時 應 照現在判 high;沒命中而只改測試時 應 照現在判 light [test:t_pitfall_tier_test_only_caps_standard]
- [S5] 選擇點處置說明 應 寫明第 4 層先反證、反證用 `choice-kill --only` 驗、殺不掉才放行並附反證紀錄 [manual:讀 lumos-project-notes 的 choice 處置那篇與 choice-layer 材料的作答說明,確認有這一步]
- [S6] 當在實驗專案重跑批 4b 的存活處置(設 `choice.skip_dirs` 為除錯版資料夾)時,應 記下略過的行數、存活數、補測試的牆鐘時間與代碼審分級,跟〈實測〉對照 [manual:實驗專案 4b 恢復後重跑 choice-kill 與存活處置,寫進驗證紀錄]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | skip_dirs 有 app/src/debug;改動行在 app/src/debug/x/A.kt、app/src/debugger/A.kt、app/src/main/A.kt;另案 why 3 字;另案 dir /abs;另案 dir 含 .. | debug 那行不挑、另兩行照挑、統計印略過 1 行;三個壞設定案:當沒設、印原因、全挑 | 本計劃第二條 WHY;實測 2026-11-28:批 4b 116 個存活 20 個在 app/src/debug |
| S3 | --only a.kt:3 --only b.kt:7;另案一個 --only;另案兩個 --only 加 --no-merge;另案 --only 加 --reach-only;另案其中一行已放行 | 只跑兩行、各自不受沒變不重跑限制;一個時同現在;加 --no-merge 照跑;加 --reach-only 報互斥;已放行那行印不重跑、另一行照跑 | 本計劃〈做法〉3 |
| S4 | 命中風險型樣,程式檔只有 test/ATest.kt、testDebug/BTest.kt 加筆記;另案多 main/A.kt;另案只有 main/java/x/test/Foo.kt;另案有殘留命中;另案命中而沒有程式檔;另案沒命中只改測試 | standard「改動的程式檔全是測試檔」;high;high;high;high;light | 本計劃第一條 WHY;Meta RADAR 只有整份改動都在安全類別才放行 |
| S5 | 讀處置說明與判讀材料說明 | 有反證一步 | 本計劃〈做法〉4;Meta ACH 等價判斷加反證 |
| S6 | 實驗專案 4b 恢復後重跑 | 記下略過行數、存活數、牆鐘、分級 | 本計劃〈實測〉 |

## 回退

- 除錯版資料夾排除:刪掉專案設定的 `choice.skip_dirs` 就回到全挑。
- `--only` 多行:單行用法不變,多行不用就不影響。
- 只改測試的分級:還原 `_pitfall_tier` 那幾行;已用 standard 審過的改動不追溯。

## 實務隱患

- 測試檔判錯讓正式程式少審:分級用的測試判法排除了 `src/main`,擋住正式程式裡叫 test 的套件與頂層 `test/` 模組;剩下的誤判形狀是放在測試資料夾、卻被正式模組引用的檔(例:`testFixtures` 被正式模組以 `implementation(testFixtures(...))` 引用、名字叫 `testing` 的模組其實被正式程式依賴)——這些只改它們而命中時只有一席看,代價欄已寫;反方向(`src/main` 下的 `ABTest.kt` 判不是測試)照舊 high,沒有少審。
- `choice.skip_dirs` 寫錯成正式程式的資料夾:那些行不挑選擇點、推送前那道也不擋;設定要附理由、在 choice-points 統計行看得到略過幾行。
- 守衛面:分級規則與選擇點略過都是推送前那道的輸入;改錯會讓該審的少審、該挑的沒挑。已用條款 S1、S4 的反例守。
- 已排除:金流:只改本機的分級與選擇點判讀,不碰付款
- 已排除:對外送出:不連網、不寄送
- 已排除:不可逆:設定與規則都能刪掉回復,治理帳不改舊列

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 等價先反證 | Meta ACH:LLM 判等價 precision 0.79/recall 0.47,加前處理與規則到 0.95/0.96;只靠提示判等價 F1 五成多 | https://arxiv.org/html/2501.12862v1 、https://arxiv.org/html/2408.01760v1 |
| 機器驗紅再交人 | Meta ACH 交給人的測試先保證能建置、穩定通過、殺得掉壞法,接受率 73% | https://arxiv.org/html/2501.12862v1 |
| 只改測試走輕量審 | Meta RADAR 只有整份改動都在安全類別才自動審;Target 只改測試與註解一位核可 | https://arxiv.org/html/2605.30208 、https://tech.target.com/blog/review-scrutiny |
| 不做 TCE | TCE 只抓約三成等價 | https://discovery-pp.ucl.ac.uk/id/eprint/1499169/1/Jia_Trivial_Compiler_mutation-testing-papadakis-icse15.pdf |
| 除錯版資料夾不挑 | 實驗專案 4b 存活 20 個在除錯版資料夾全判不是需求 | 實測 2026-11-28:實驗專案批 4b 選擇點存活判讀,第 1、6 份共 20 個除錯頁存活判不是需求 |

PRIOR-ART:Google 乾節點規則(log 已由型錄 A-1 做了)與 Meta ACH(機器驗紅、等價反證)、Meta RADAR 與 Target(只改測試走輕量審)都是既有做法;工具裡分級的測試判法沿用選擇點那邊的 `_choice_is_test`,`--only` 沿用既有參數改成可重複。
RETIRE-IF:只改測試走 standard 的改動,推送後被記到逃逸(loop escape)且歸因是測試寫錯放過產品錯誤,累計兩筆;或 `choice.skip_dirs` 被查到排除了會進正式版的程式一次。

## 審計修正紀錄
