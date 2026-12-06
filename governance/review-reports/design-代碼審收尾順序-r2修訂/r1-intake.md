preflight-4: ran

# r1 收貨紀錄(design-代碼審收尾順序-r2修訂)

這個迴圈審的是 Projects/代碼審收尾順序_計劃 的 2026-12-06 修訂(三件:一個遠端都沒有時本機放行、收尾順序回第 ② 步、盲判寫入讀同一份票)。舊迴圈 design-代碼審收尾順序 已在 r1 過處置閘並凍結判定(governance/replay/design-代碼審收尾順序/verdict.json),`loop next` 建議在舊編號開 r2;為了不動已凍結的判定與舊迴圈卷證,另開本編號(使用者派工詞給的例子)。

開案前讀舊否決:`lumos rejections` 703 行,按概念 grep「沒有遠端、空樹、盲判、後備、carried_from、回第、收尾順序」,撞到的都是本計劃自己的 WHY 與 Systems/棧別提問表態閘「同一格只認第一筆」「盲判改按段身分記」——跟三件修訂同向,沒有撞到否決過的方案。Systems/test-guard 的「比對起點先看遠端主線,沒有才退回本機 main」是另一道閘,不衝突。

## 首輪前掃(手冊步驟 2 第四項)

前掃代理(sonnet,唯讀)只掃修訂段落與銜接,固定清單四項:①4 條、②0 條、③4 條、④2 條(另 11 項語意宣稱逐項驗過、符合)。

處置:①②③與存在類直接修真檔;語意類修真檔並留前後對照;動到核心裁定的升級交席位。③1–③3 碰到修訂三的文字,但只是讓範圍 4 修訂句、做法 6、做法 14 跟已寫定的裁定(做法 17、摘要 WHY)一致,裁定本身沒改;仍在派工詞要求席位審盲判合併的前後一致(邊界席、整合席都審到)。

| 編號 | 類別 | 修改前 → 修改後 |
|---|---|---|
| ①1 | 語意類 | 「回哪一步」那句在用詞、範圍 2、做法 16 三種寫法,圈號與阿拉伯數字沒定 → 用詞那句定為 `_FINISH_ORDER_BACK` 全文(圈號);範圍 2 改成「就是〈用詞〉那句」;做法 16 寫明手冊換阿拉伯數字、守衛測試先把 ①–⑧ 正規化成 1–8 再比;S24 條款與預期值表跟著改。佐證 `scripts/lumos:44183-44188`、`skills/lumos-code-loop/SKILL.md:24`。 |
| ①2 | 語意類 | 做法 15 沒講新出口要不要 `kg.disarm_unseen()` → 補「先 disarm,同 merge-base == HEAD 那條」。佐證 `scripts/lumos:88264-88266`。 |
| ①3 | 語意類 | 做法 15 只講 `--template` → 補寫入模式與 `situation-rule`(`_situation_rule_segments`,第二個呼叫端)rc 2 加「要帶 --diff」。佐證 `scripts/lumos:81704-81712`。 |
| ①4 | 語意類 | `t_codeloop_govlog_with_docs` 處置留給實作 → 前掃版寫成「加遠端、不改驗新出口」(席位收貨後再改,見 G2)。 |
| ③1 | 語意類(碰裁定三文字) | 範圍 4 修訂句寫「第一盲判與仲裁各自先取目標分支的」,跟做法 17「目標有第一盲判就整格用目標的」相反 → 範圍 4 改成跟做法 17 同一條。 |
| ③2 | 語意類(碰裁定三文字) | 做法 6 仍寫整段、且把讀後備說成 `_kt_bj_check` → 改正函式名(讀後備的是 `_kt_bj_read`)並標「2026-12-06 修訂:見做法 17」。 |
| ③3 | 語意類 | 做法 14 沒列手冊〈合回主線再推〉的盲判句與 Systems/棧別提問表態閘 的 WHY → 補列。 |
| ③4 | 存在類 | 做法 2、範圍 1 第三條沒標沒有遠端的例外 → 補指向做法 15 的括號。 |
| ④1 | 語意類 | 做法 15 不選③寫「沿用 `_codeloop_pass_choice` 判法」,但它 `git remote` 失敗當沒有遠端、方向相反 → 改成「參考它另問 `git remote`,失敗方向相反」並寫理由。佐證 `scripts/lumos:78014-78019`。 |
| ④2 | 語意類 | 「回頭重讀沒有就直接過」簡化掉第二層 → 寫明直接過的條件(沒有候選;有候選時第一層與第二層都乾淨)。佐證 `scripts/lumos:62197-62199`、`scripts/lumos:62404-62415`。 |

## 席位收貨

四席(通才、邊界、整合、架構對齊,全 sonnet,同門)全數交回後才一次寫進卷證;報告從子代理逐字稿取最後一則原文存檔(完成通知會把角括號轉成跳脫字)。收貨時 `git status` 只有本輪卷證新檔與我自己的修訂,repo 沒被席位動過;席位臨時目錄 /tmp/lumos-seat-work/design-代碼審收尾順序-r2修訂/ 不存在(各席沒建或已自刪)。邊界席與整合席在臨時目錄做過實驗(報告附實跑輸出),repo 的 reflog 沒有新項。

| 檢查 | 通才 | 邊界 | 整合 | 架構對齊 |
|---|---|---|---|---|
| report-normalize | 已正規化 | 已正規化 | 已正規化 | 已正規化 |
| quote-check(對 r1-snapshot.md) | 4/5(#4 MISS) | 5/5 | 7/7 | 5/5 |
| refcheck | ok 10 | ok 0 | ok 12 | ok 20 |
| seat-check | unreported test_lumos.py(只觀測) | unreported 06 手冊 | unreported test_lumos.py | unreported 06 手冊 |

- 通才 F3 的 #4 引句 MISS:那句不是出自快照,是手冊原文(席位把手冊句當引句)。機械重現:`grep -n "過期規則不放寬:第 4 步之後又改了非簿記檔(第 1–3 步那種改動)" skills/lumos-code-loop/SKILL.md` → 第 28 行 HIT。F3 另有快照錨定的引句,主張成立,照佐證通道採信。

## 機械重現(major 與佐證通道)

| id | 主張 | 命令/讀碼 | 結果 | 採信 |
|---|---|---|---|---|
| b1 | 仲裁沒記對象,折帳只按角色併 | 讀 `scripts/lumos:80363-80383`(`_kt_bj_cells_add` 只看 `role in c`) | HIT | 採信 |
| i1 | `([], None)` 跟頂端已在主線那條撞 | 讀 `scripts/lumos:80856-80873`(`tip_on_ml` 回 `[], None`) | HIT | 採信 |
| g1 | 同 i1 | 同上 | HIT | 採信 |
| i2 | pass 走新出口照記通過;govlog 測試挑第一筆 code-loop 帳 | 讀 `scripts/lumos:77976-77983`(不擋就 return True)、`scripts/test_lumos.py:28982-28983` | HIT | 採信 |
| i3 | 棧別提問表態閘 兩條 WHY 與 Verification 一行講整段 | 讀 `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:95-96`、`Verification/代碼審收尾順序首輪自我變異.md:17` | HIT | 採信 |
| b2 | 新出口會被 `mb == head_sha` 先吃掉 | 讀 `scripts/lumos:88263-88267` | HIT | 採信 |
| b3 | 孤兒分支走空樹 | 席位實跑輸出;讀 `_push_no_mainline` `scripts/lumos:74496-74505` | HIT | 採信 |
| a1 | 字串當暗號沒有先例 | `grep -n "_PUSH_START_UNKNOWN" scripts/lumos`(起點欄哨兵先例) | HIT | 採信 |
| a2 | `git remote` 失敗方向兩種 | 讀 `scripts/lumos:78014-78019` | HIT | 採信 |
| i4 | pitfalls-code-loop 三句 | 讀 `Systems/pitfalls-code-loop.md:112,120-121` | HIT | 採信 |

## 分組(同根因)與處置

| 組 | 根因 | 發現 | 處置 |
|---|---|---|---|
| G1 | 沒有遠端的出口沒有自己的訊號,靠原因句字串與跟既有出口同形的回傳區分 | g1 i1 a1 b2 | 折:起點欄放新哨兵 `_CODELOOP_NOT_JUDGED`(照 `_PUSH_START_UNKNOWN` 寫法),check 判斷排在 `mb == head_sha` 前;`_kt_bj_segments` 範圍欄回同一哨兵,三種用法各自 rc |
| G2 | pass 與寫入、situation-rule 在新出口的行為沒定、沒條款;govlog 測試處置錯 | g2 b4 i2 | 折:pass 照記通過、印原因句(回傳鍵 `not_judged`);原因句加「推送時表態與新增告警會整段要」;新條款 S27(寫入、situation-rule)、S28(pass);govlog 測試夾具不改、改挑 kind=passed 並斷言有 fail-open |
| G3 | 仲裁沒有綁它判的那張第一盲判,拿掉 carried_from、還原、目標補第一盲判後會配錯 | b1 i6 g4 | 折:配後備第一盲判的仲裁在帳上記 `first_branch`,折帳只配同來源;配自己的不寫欄、分成另一筆事件;還原後舊程式整筆略過帶新欄的事件,不會配錯;新條款 S29;g4 的「不能蓋過後備第一盲判」寫進天花板 9 |
| G4 | 圖譜寫回清單漏列 | i3 i4 a3 | 折:做法 14 補 pitfalls-code-loop(WHY 與兩條 PITFALL 根因)、棧別提問表態閘 兩條 WHY、Verification 補一行;新增〈合約候選重裁〉一節(舊候選 3、4 改寫,舊迴圈卷證不改) |
| G5 | 手冊節尾換句會連帶丟掉「過期規則不放寬」;lint-waive 句仍寫舊規則 | g3 i5 | 折:手冊節尾只換「回哪一步」那一半;範圍 2 的 lint-waive 句改成照 `_FINISH_ORDER_BACK` |
| G6 | 統一規則只管第 ④ 步之後,第 ② 到 ④ 步之間改碼沒規則 | b5 | 折:常數改成「第 ② 步之後(含第 ③ 步解衝突、第 ⑤ 步折入)」 |
| G7 | 「找得到主線」對孤兒分支不準 | b3 | 折:改寫成「找得到主線分岔點」,孤兒分支屬沒有分岔點可比、走放行;預期值表 S21 加一列 |
| G8 | `git remote` 失敗語意跟既有三處相反 | a2 | 折:新處加註解跟 `_codeloop_pass_choice` 互相指、講明方向相反的理由(不抽共用函式:既有三處失敗都當沒有遠端,本處刻意相反,抽成一支也要各自處理 None,省不了判斷) |
| G9 | 新守衛測試少負向案例 | a4 | 折:做法 16 補三個改壞複本(SKILL 改數字、06 刪句、hint 換舊句)各自點名 |
| G10 | 對使用者原話的範圍解讀沒標明 | i7 | 折:範圍 1 加〈對使用者原話的解讀〉一段、議題進度同步寫明交使用者核;fail-open 帳只在有 docs/ 的 repo 留,寫進做法 15 |

全部 20 條折入,沒有放行、沒有重現不到的。

## 先查世界

- PRIOR-ART:G3 投票要綁在它投的對象上——Gerrit 的票存在投的那個 patch set 上,沿用到新 patch set 另存一筆標 copied,不讓舊票飄到新版本(https://gerrit.googlesource.com/gerrit/+/5381c5f1aeee254ede16bc0cb3e124d9f0d85abe ;https://gerrit.googlesource.com/gerrit/+/master/java/com/google/gerrit/entities/PatchSetApproval.java )。採:仲裁記 `first_branch`。不採「仲裁直接寫到後備分支名下」:帳的 branch 欄是誰在哪判的,寫別人名下會混帳。
- PRIOR-ART:G1 出口訊號——本 repo 起點欄已有 `_PUSH_START_UNKNOWN` 哨兵;Python 哨兵寫法 PEP 661(https://peps.python.org/pep-0661/ )。採哨兵、`is` 比。排除:比對說明字串(說明改字就斷,專案沒有先例)。
- PRIOR-ART:G2、G7 沒有推送目標時同類工具的行為——pre-commit 的 pre-push 範圍靠掛鉤給的 ref,手動才自己帶(https://www.mankier.com/1/pre-commit-run );lefthook `{push_files}` 解不出推送目標直接失敗,繞法是讓人自己 diff(https://github.com/evilmartians/lefthook/issues/374 )。採:不判就講清楚怎麼自己帶範圍、推送那關照舊。
- PRIOR-ART:G6 回哪一步——增量建置從最早可能受影響的步驟重跑、每步自己判有沒有事做(https://www.gnu.org/software/make/manual/make.html#Overview )。採:第 ② 步之後的任何非簿記改動都回第 ②。
- G4、G5、G8–G10 是本 repo 內部一致性與文件精度,查世界無對應外部做法;查了「gerrit copied approvals patch set」「pre-commit pre-push from-ref no upstream」「lefthook push_files no upstream」,外部資料只支持 G1–G3、G6、G7。
- 沒有一組根因在連續兩輪出現(本迴圈第一輪),不查方向。

## 新增機制的最小解檢查

- `first_branch` 帳欄:不加的最小解是「目標有第一盲判就不取後備仲裁」,擋得住後備仲裁配錯,擋不住目標仲裁在拿掉 carried_from 或還原後配到目標自己日後的第一盲判(邊界席實跑 `_kt_bj_fold`);最小解不夠。
- `_CODELOOP_NOT_JUDGED` 哨兵與 `not_judged` 回傳鍵:不加的最小解是比原因句字串(第一版),三個消費端各比一次、跟頂端已在主線那條同形,邊界席指出照字面實作會被 `mb == head_sha` 吃掉;改用既有哨兵寫法,不是新做法。

## 折入後的鏡像核對

折完派一個便宜代理(sonnet,唯讀)只看本輪差異(快照 → 現檔)加本目錄席報告與 intake,核對鏡像段:找到 6 條不一致、4 條措辭——S24 條款範圍描述、S26 仲裁取法沒帶 first_branch、議題〈進度〉殘留舊常數、摘要 WHY 與決策 d1 少了「推送時表態與新增告警會整段要」與同一出口的其他用法、S25 預期值漏 first_branch、回退①清單不完整;白話、做法 2、RETIRE-IF、守衛面措辭。全部照改(決策 d1 用 `lumos decision-amend` 改 content)。`lumos fold-check` 只剩舊有的 reverse-omission 提醒;`lumos lint` 四篇 0 問題。
