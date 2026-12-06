preflight-4: ran

# r1 前掃與收貨紀錄

## 開案前

- `lumos rejections`(703 筆)按概念比對:相關的兩筆都不撞——[[Systems/規格閘]]「讀工作目錄的帳與放行檔」被否決,本計劃照讀被推版本;[[Systems/每支檔有家]]「new system 自動把檔名寫進正文」被否決,本計劃範圍 3 只改擋下訊息、不寫正文。
- 機械排乾:refcheck 5 條(4 ok、1 將新增);prose-lint 0;pitfalls --check 有節(命中三類已逐類寫已排除,守衛面不排除)。
- 規格閘判風險高(守衛面、關鍵字 notify/production 是誤命中但守衛面本來就成立),走 standard 完整迴圈。

## 先查世界(寫計劃前,2026-12-06)

- PRIOR-ART:PIT 變異測試的 `avoidCallsTo`:列出的方法所在那一行不產生壞法(https://groups.google.com/g/pitusers/c/TpfMvwYUZb4 )——採「排除呼叫本身」的形狀。
- PRIOR-ART:Google〈Practical Mutation Testing at Scale〉乾節點啟發式與附錄 A.1.12 不可刪節點,論文自認會連帶壓掉相關節點(https://arxiv.org/pdf/2102.11378 )——所以不用乾節點列(會連 lambda 內部判乾)。
- PRIOR-ART:Android 覆寫生命週期不呼叫 super 丟 SuperNotCalledException、`@CallSuper`/MissingSuperCall(https://stkent.github.io/2020/06/21/two-ways-to-avoid-skipping-super.html 、https://errorprone.info/bugpattern/MissingSuperCall )——刪 super 呼叫不是業務選擇。
- PRIOR-ART:CODEOWNERS 預設擁有者加路徑規則讓每支檔都有擁有者(https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners 、https://vercel.com/academy/production-monorepos/code-governance )——建置檔集中一個擁有者,不豁免。
- 排除:detekt/spotless 對 `.kts` 的處理(搜尋結果只有社群討論、沒有官方預設清單)不拿來當依據。
- 前置實驗(ast-grep 0.51.2,會談暫存區):試作 sbr.yml 兩支排除,骨架 `MainActivity` 的 `super.onCreate`、`enableEdgeToEdge()`、`setContent {` 不再命中,非覆寫函式的 `super.onCreate(null)`、`save(1)` 照命中。

## 前掃(2026-12-06,sonnet 一席,固定清單四項)

前掃回報 11 條(未定義 3、壞引用 2、範圍矛盾 2、語意 4)。定義、引用類直接修;以下逐條記語意與矛盾類修改前→後(編排者已開檔核對 p1、p2、p5)。

| # | 修改前 | 修改後 | 證據 |
|---|---|---|---|
| p1 | 根因 1:「→ `guard[\"live\"]` 是空的就記 blocked … → 之後才 `_choice_push_read` 讀帳與放行檔」 | 補上掃描那步已讀好帳、`_choice_guard` 算不出來只提醒、`guard[\"tests\"]` 空就只能人驗放行兩步;`_choice_push_read` 只讀放行檔 | `_choice_push_scan` 的 `cache["ck_ledger"]`;`_choice_push_round` 的 `if why:` 與 `if not guard["tests"]:` |
| p2 | 範圍 1 做法:在 `_choice_guard` 之前提早讀放行檔、`_choice_push_read` 加參數 | 只在 `guard["live"]` 空的那一支讀放行檔;其他路徑不動、不加參數;S3 補「有計劃沒可守測試時放行檔壞掉照舊放行」、預期值表多一列 | 提早讀會讓「計劃算不出來」「沒有可守的測試」兩條現行放行路徑因放行檔壞掉而擋下 |
| p3 | 根因 3:候選家「只看同資料夾的家」 | 「同資料夾其他檔的家,或全文寫出路徑、反引號寫出檔名的節點」;另補現行指令只印 `<節點>` 佔位 | `_nodehome_candidates` 第二個迴圈 |
| p4 | 範圍 3:「max_files 超過上限,所以一定帶 --responsibility」 | 新開節點一律要負責範圍(new-node-resp);候選家路徑加進後超過 max_files 而沒負責範圍時多印 `lumos set … responsibility` | `_nodehome_evaluate` 的 new-node-resp 與 over-limit-resp 兩支 |
| p5 | 決策引用「[[Projects/每支檔有家_計劃]] 決策 d1」 | d2(每支程式檔都要有家);d1 是「新違規當場擋、舊帳提醒」 | 該計劃 decisions |
| p6 | 「不改 `_nodehome_check` 等判定」 | `_nodehome_evaluate` | 程式沒有 `_nodehome_check` |
| p7 | 不做:「Application.onCreate 以外的 Service、BroadcastReceiver 骨架」 | super 排除不看父類別,一律適用;只是不另寫樣本與驗收 | 前掃實驗:覆寫 `onStart` 的 `super.onStart()` 也被排除 |
| p8 | S1「主線上只有一個提交 … 提交放行檔」 | 程式一個提交、放行檔另一個提交;做法補順序 | `lint-waive choice:` 讀 HEAD 版 |
| p9 | REVISIT「選擇點逃逸帳」 | `lumos loop escape --list` 與乾節點候選 | 程式沒有選擇點逃逸帳 |
| p10 | 「快照」未定義;樣本 HIT/MISS 未說明 | 補定義(`_NodehomeSide`)與樣本標記說明 | — |

## r1 收貨(2026-12-06,4 席)

收貨三道:四份 quote-check 全錨定、refcheck 0 缺、seat-check 只有未提及材料的觀測提醒。邊界、整合兩份的嚴重度原本寫在列表項或粗體裡,只把宣告搬成獨立行(值不變)。四席都沒動 git(reflog 收貨前後相同:HEAD@{0} 仍是 46bc14c54 reset: moving to HEAD)。

發現編號:正確性 c1–c3、邊界 b1–b6、整合 g1–g3、架構對齊 a1–a6(照各報告順序)。

### 機械重現

| id | 命令 | 結果 | 判 |
|---|---|---|---|
| b1 c2 | 空白 Activity 範本的 `Theme.kt` 對 `rules-choice/*.yml` 逐支 `ast-grep scan` | C-17、C-3、C-9 在第 8 行,C-17 在第 10 行,C-18 在第 15 行(`MaterialTheme(...)`) | HIT,採信(兩席獨立一致) |
| c1 b2 | 原稿兩支排除寫進 sbr.yml 副本,掃 `fun other() { setContent(text); save(1) }` | 原稿 `setContent(text)` 不命中;折入版(限覆寫 onCreate 本體)命中 | HIT,採信 |
| c1 b3 | 同上掃 `override fun onStart() { fun local() { super.onDestroy(); log2() } }` | 原稿(stopBy: end)不命中;折入版命中 | HIT,採信 |
| b4 | 同上掃 `this.setContent { Foo() }` | 原稿與折入版都命中 | HIT,採信(折成樣本釘住) |
| g1 | 讀議題開頭欄位 summary 與 about_code | PITFALL 的根因寫乾節點規則、about_code 是 ror.yml | HIT,採信 |
| g2 | grep `Systems/棧別提問表態閘.md` 的 REVISIT 行 | 沒有一行講 kt-startup 觸發詞 | HIT,採信 |
| c3 | 讀 `_nodehome_homes`、`_home_map_from_notes` | 家對照表只從 about_code 建,不比對檔案樹 | HIT,採信 |
| a5 | 讀 `arid.yml` A-4 與型錄 A-4 列「SBR 不刪 delay」 | 屬實:專案已用乾節點列處理名稱式不刪 | 觀察採信,判準見下 |

a5 判讀:觀察對(名稱式的不刪原本只在乾節點列),但「C-18 不刪清單是第二種做法」的判準不成立:兩處管的是不同的乾範圍(整個呼叫 vs 只有刪除),現行機制表達不了後者;折入方式是把分工規則寫成型錄明文,不是改用乾節點列(那會把 lambda 內部判乾)。

### 處置

- 折入 16 條:c1 c2 c3 b1 b2 b3 b4 b5 b6 g1 g2 g3 a1 a2 a5 a6。
- 放行 2 條:a3(擋下訊息預填節點名與負責範圍:正規路的重點就是一條照抄能跑的指令,負責範圍那句對 Gradle 建置腳本本來就成立;同名節點時 new 會自己拒建);a4(建置腳本沒有現成的表可推導,手寫常數是單一來源;測試前綴照計劃主題命名在本 repo 已有先例 t_sgfix_)。

## 先查世界(r1 修補前)

- PRIOR-ART:(範圍 2 排除的形狀,a5 c1 b2 b3 b4)StrykerJS 同時有「忽略外掛」(連子節點一起忽略)與「逐個變異運算子停用」(只停用某一種壞法),https://stryker-mutator.io/docs/stryker-js/disable-mutants/ ;Stryker.NET 的 ignore-methods 忽略呼叫內部的變異(整個呼叫範圍),https://stryker-mutator.io/docs/stryker-net/ignore-mutations ——採:兩種乾範圍並存是業界常態,我們的乾節點列對應整個呼叫、C-18 不刪清單對應只停用刪除;排除:Stryker.NET 有已知漏洞是巢狀呼叫排除不乾淨,我們不靠名稱傳遞,改用語法父鏈。
- 方向:對 — 名稱式只停用某一種壞法、不碰子節點,Stryker 兩套工具都有對應做法(上面兩個網址)。
- PRIOR-ART:(範本主題檔,b1 c2)PIT 的 excludedClasses 用來排除建置時產生的程式(generated 套件),https://groups.google.com/g/pitusers/c/TpfMvwYUZb4 與 https://pitest.org/quickstart/maven ——採不排除:`Theme.kt` 是範本產生一次、之後歸專案自己維護的程式,不是每次建置重產的檔,業界排除的是後者。
- PRIOR-ART:(候選家與訊息,c3 b5 b6 a3 a6 a4)沿用 CODEOWNERS 預設擁有者加路徑規則(寫計劃時已查);候選只認還在樹上的檔是本 repo `_nodehome_candidates` 原有的同資料夾規則延伸,沒另查。
- PRIOR-ART:(文件同步,g1 g2 g3)本 repo 鐵則 4(回頭條件要可回頭)與節點裡「不留兩種說法」的慣例,不需外部來源。
