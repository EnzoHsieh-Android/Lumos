# r2 收貨紀錄(2026-12-31,三席複看)

被審版本 eef287709。三席報告從逐字稿原樣存檔;引句都錨在快照上。
編號:正確性 F1–F3 記 p1–p3,邊界 F1–F4 記 q1–q4,資安 F1–F2 記 t1–t2。p1 跟 t1 是同一件,p2 跟 t2 是同一件。

## 重現表

重現方法:先改測試、不動程式,在被審版本上跑(守門測試那幾條用真的 .NET 10),斷言紅的寫在表裡;修補後同一支是綠的。

| 編號 | 原報 | 重現 | 怎麼試的 | 去向 |
|---|---|---|---|---|
| p1 | minor | HIT | 真 .NET:兩個資料夾各放一份同名網站,印出的鑰匙一模一樣(`api:公開:App GET /list`);t_guard_tests_catch「另一個資料夾裡同名的網站」紅 | 折 |
| t1 | minor | HIT | 同 p1。席位說重現得到就該算重大,同意;這一輪本來就有重大、全折,處置不變 | 折 |
| p2 | minor | HIT | 真 .NET:只註冊 `Spare<Order>` 時沒有任何一條講問不到;t_guard_tests_catch「只用帶型別參數的資料庫類別」紅 | 折 |
| t2 | minor | HIT | 同 p2 | 折 |
| p3 | minor | HIT | 起點是空的時,訊息只講參數寫法;t_newproj_ci_has_vuln_and_probe「少了決定起點那一步」 | 折 |
| q1 | major | HIT | t_starter_never_half 三種設定檔的「補齊之後雲端也接上了」都紅 | 折 |
| q2 | minor | HIT | t_starter_never_half「講得出要抄哪一支範本,不同時叫人不用理」三條都紅 | 折 |
| q3 | minor | HIT | 讀碼加 t_newproj_ci_has_vuln_and_probe 的「只少一步」「只開一道」「換了名字」 | 折 |
| q4 | minor | HIT(一部分) | 每種寫法都拿真的 git 對 `src/App/bin/a.dll`:席位舉的 `bin/*`、`[Bb]in/**`、`*/bin/` 其實**蓋不到**(中間有斜線就從專案根算起),說它沒忽略是對的;真的漏認的是 `**/bin/*`、`**/bin/**` 這兩種。另外查到反方向的錯:`/bin/` 也蓋不到,原本卻算有 | 折(照 git 的行為改,不照席位舉的例子) |

## 這一輪哪些是上一輪修補造成的

- q1:上一輪加了「設定少東西就不寫起始檔」,又把雲端兩步綁在「這次有沒有寫」,兩個合起來才出現。
- q4:上一輪把找字串改成比對寫法,`**/bin/*` 原本認得、改完不認得。
- p2、t2:上一輪加了略過帶型別參數的類別。
- 其餘(p1、t1、p3、q2、q3):原本就有,上一輪沒蓋到。

## 依根因分組

| 組 | 根因 | 發現 |
|---|---|---|
| G1 | 寫檔那一刻的狀態決定了之後還會變的東西(閘可以事後開,雲端檔寫了就不蓋) | q1 q3 p3 |
| G2 | 放行的名字分不出是哪一個專案 | p1 t1 |
| G3 | 看不到的被略過、不出聲 | p2 t2 |
| G4 | 自己猜別的工具怎麼解讀 | q4 |
| G5 | 同一件事兩句話打架 | q2 |

## 先查世界

- G1 PRIOR-ART: 套件管理工具對設定檔的做法是「使用者沒改過就換新、改過就留著問」;專案範本工具重跑時比對差異、有衝突才問。兩邊都不直接蓋使用者的檔,跟我們「已經有的檔一字不動」同一個方向。沒採用「沒改過就換新」:會破掉那條既有承諾,而且要多記一份原樣。改成讓檔案的內容不必隨狀態變:兩步一律寫進去,開沒開由指令自己讀設定。https://debian.org/doc/debian-policy/ap-pkg-conffiles.html 、https://copier.readthedocs.io/en/latest/updating/
  方向:對 — 不蓋專案的檔是業界共同做法,錯的是把會變的狀態寫死進檔裡。https://debian.org/doc/debian-policy/ap-pkg-conffiles.html 、https://copier.readthedocs.io/en/latest/updating/
- G2 PRIOR-ART: Kotlin 的靜態檢查工具每個模組各一份基準檔,有人把基準檔集中放時用專案路徑當名字、不用專案名,就是為了不撞。採用路徑。https://detekt.dev/docs/next/introduction/baseline 、https://jadarma.github.io/blog/posts/2025/04/convenient-detekt-conventions
- G3 PRIOR-ART: 查了「掃 DbContext 遇到泛型定義」的做法,沒找到講這件事的官方文件。照自己的原則:問不到就講,不略過。
- G4:沒有另外查,直接拿 git 當答案,測試裡每種寫法都跟 `git check-ignore` 比。
- G5:沒有另外查,是兩句話留一句。

## 機檢標記

機檢:name-collision 正確性-sonnet#F1,資安-sonnet#F1
機檢:substring-match 邊界-sonnet#F4

## 修補時另外查到的(不是席位報的)

- 兩支既有測試(t_newproj_writes_all_for_stack、t_newproj_risk_paths_waits_for_human)在上一版就紅,上一輪沒逐項細看而漏掉。原因:新的 C# 專案現在帶了程式,推送前的條款檢查需要語法搜尋工具,測試的隔離環境沒放。這是 README 寫明要先裝的工具,改成讓測試環境帶真的那支,斷言沒動。
- 專案裡附的工具是舊版時,新的雲端兩步會因為不認得指令而紅:加一句提醒,測試一起補。
