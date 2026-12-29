# r1 收貨紀錄(10 席,35 條;報 major 的 6 席、共 11 條)

代號:cor=正確性、logic=邏輯、edge=邊界、res=資源、gen=通才、int=整合、tst=測試、exam=考題、arch=架構對齊、sec=資安。

## 收貨
- 十席逐字稿的 model 欄都是 claude-sonnet-5-6;repo 沒被動過(reflog 與 status 核對)。報告從逐字稿抽出來存,沒有改字。
- 引句全數錨定;`refcheck` 唯一不存在的是 `governance/residual-index.json`,席位正是在講這個 repo 沒有它。
- `seat-check` 都提醒「沒提到自己那包」:報告照格式引的是 repo 路徑,沒寫包名;引句落在別包的 9 句都對得回整份快照。
- 派工偏離:派工鏡頭要一分多鐘、又因為「新增殘留」那段算不完不寫快取,十席各算一次會撞逾時。改成先算一次存檔、請每席讀同一份並逐條答,派工詞沒放 `LUMOS-IMPACT` 與 `LUMOS-ROLE-CARDS`。
- 沒派外家席:以下是單家族視角。

## 重現
修之前先寫考題,在被審的那一版(74c413326)上跑:24 條斷言紅,每一條發現對到哪一條紅寫在下表。測試缺口那幾條改用改壞重現(把那道檢查拿掉,原本的考題照綠,由席位實跑;新考題拿掉後會紅)。

| 組 | 發現 | 重現 | 怎麼處置 |
|---|---|---|---|
| 甲 沒算完的檔被當成查過 | cor-F1 gen-F1 | HIT(掃描中途才發現表壞 → 放行、寫「挑不出壞法」) | 折:只有真的算完的檔才能說挑不出壞法,其他的一律對不出去向而擋;表壞、型錄不在另講清楚 |
| 乙 一支怪檔停掉整批 | edge-F1 cor-F2 edge-F2 | HIT(子模組、非 UTF-8 檔名、語言變少時重讀,三種都整批沒查成) | 折:取差異不收子模組;檔名先點名;要掃的語言變少時從讀過的那份濾 |
| 丙 讀取沒有上限 | res-F1 sec-F2 res-F2 | HIT(外面的資料夾整棵讀;時限每個語言重新起算) | 折:指到外面的資料夾不跟(跟原本一樣)、只記下來;平台根在外面時看時限;合計時限共用;帳上寫幾處讀的是磁碟 |
| 丁 帳那一行太長 | logic-F1 arch-F4 | HIT(寫出 4141 位元組) | 折:兩條路合成一支,量的跟寫的帶同一個編號與原因 |
| 戊 訊息跟發生的事對不上 | gen-F2 gen-F3 logic-F2 logic-F3 edge-F3 arch-F1 arch-F6 sec-F1 | HIT(各有一條紅;logic-F3 是說明用詞,讀程式確認) | 折 |
| 己 說明過期 | int-F1 int-F2 int-F3 int-F4 | HIT(兩份 README、主程式註解、放行指令說明各有一條紅;int-F4 讀筆記確認沒有落點) | 折 |
| 庚 另寫一套 | arch-F2 arch-F3 arch-F5 | HIT(巢狀過深的設定丟例外;另兩條讀程式確認) | 折:改用既有那一支 |
| 辛 考題守不住 | tst-F1 tst-F2 tst-F3 tst-F4 exam-F1 exam-F2 exam-F3 exam-F4 exam-F5 exam-F6 | HIT(改壞照綠,席位實跑或讀碼;新考題逐條補) | 折 |

編排者補考題時另外發現一條(不是席位報的):掛鉤「連問都問不成」的備用判斷,在分支第一次推時從空樹算起,把整個 repo 的舊檔都當成這次改到的,只改文件也推不出去。一起修,考題在同一支。

沒有剔除,沒有附理由放行。

機檢:silent-failure 正確性-sonnet#F1,通才-sonnet#F1
機檢:type-shape 邊界-sonnet#F1
機檢:decode-error 邊界-sonnet#F2
機檢:subprocess-timeout 資源-sonnet#F1,資源-sonnet#F2
機檢:path-boundary 資安-sonnet#F2
機檢:control-char 資安-sonnet#F1
機檢:dup-impl 架構對齊-sonnet#F2,架構對齊-sonnet#F3,架構對齊-sonnet#F5
機檢:test-gap 測試-sonnet#F1,測試-sonnet#F2,測試-sonnet#F3,測試-sonnet#F4,考題-sonnet#F1,考題-sonnet#F2,考題-sonnet#F3,考題-sonnet#F4,考題-sonnet#F5,考題-sonnet#F6

## 先查世界
- 甲 PRIOR-ART:查「掃過」與「沒掃到」怎麼分開報。Semgrep 的輸出有一份「真的掃過的檔」清單(https://semgrep.dev/docs/semgrep-appsec-platform/json-and-sarif),xgrep 另外分開列「沒掃完」與「逾時」(https://mondoo.com/docs/xgrep/code-scanning/output-formats)。採用:正面列出真的算完的檔,不靠「沒出現在壞清單裡」推論。
- 乙 PRIOR-ART:跟甲同一種做法(逐檔有結果,一支壞掉不連累別支);子模組用 git 自己的 `--ignore-submodules`(https://git-scm.com/docs/git-diff),不自己認。
- 丙 PRIOR-ART:查掃描工具碰到指到外面的連結怎麼辦。有分析器比真實路徑、在版本庫外就略過(https://docs.rs/crate/repotoire/0.5.3/source/src/cli/analyze/files.rs);Jenkins 限制連結層數仍然吃光記憶體(https://issues.jenkins-ci.org/browse/JENKINS-56065)。採用不跟進去,不採限制層數或大小。沒查到 Semgrep、ripgrep 官方文件寫的預設值。
- 丁、庚 PRIOR-ART:repo 自己已有的那一支就是現成做法,沒有再查外面。
- 戊、己 PRIOR-ART:文字修正,沒有外面的做法可借,沒查。
- 辛 PRIOR-ART:環境變數怎麼查才不漏寫法。ESLint 的 no-process-env 是整份環境一律不准碰、只放行列出的名字,取別名與解構都會報(https://raw.githubusercontent.com/eslint-community/eslint-plugin-n/HEAD/docs/rules/no-process-env.md)。採用:把原本「列舉壞寫法」換成「只認得幾種好寫法,其他都紅」。
