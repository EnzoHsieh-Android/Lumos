# r5 收貨紀錄

- 這輪是代裁加開的第五輪(人裁紀錄 `cap-decision extra-round`,跑滿回顧重派乾淨代理改成涵蓋 r1–r4)。派八席,一律 Sonnet 5.6:正確性、邊界、整合、資源、通才(八角度)、架構對齊、資安、世界。外家條件席不派(單家族視角下未發現)。
- 審的是固定提交 1fd7951ef80ba903286d30e1b2bfc4c2210b6abe:第四輪修補後(1e58a962)再合進主線 62cc76139552657b556eb35e3f2d53a991bc4196 的結果。修補鏡頭附 r5-repair.patch(34888c5b → 1e58a962,刻意停在合併前)與 r5-repair-binding.json(merge 段寫合併怎麼解)。
- 派法同前四輪:外層用命令列 `claude -p --model claude-sonnet-5-6` 轉交真正的審查席;從逐字稿核對,八席內層每一則回覆的型號都是 claude-sonnet-5-6。通才那份被外層縮排兩格,編排者只去掉縮排,內容一字不改。
- 八份報告都過 `report-normalize`、`quote-check`(全部錨定)、`refcheck`、`seat-check`;38 條發現,major 9 條、minor 29 條,沒有 blocker。refcheck 列的不存在檔 `governance/residual-index.json` 是席位說明「這個檔沒有差異」時提到的,不是證據引用。
- 處置:36 條折入,2 條原報 minor 附理由放行(帶逐條來源),沒有駁回。

## 編號對照(帳上編號 = 席位字母 + 報告編號)

- 正確性-sonnet56:k1=F1(同一串連續讀 JSON 平方時間,major)、k2=F2(明明有新增行卻說只有刪行)、k3=F3(例外或 continue 時前一次沒被蓋掉)、k4=F4(NFD 檔名的符號連結算檢查了)、k5=F5(ls-tree 沒分批、過濾靜默失效)、k6=F6(子資料夾讀不到共用函式清單)
- 邊界-sonnet56:b1=F1(平方時間,major)、b2=F2(例外、break、`+=` 漏報,major)、b3=F3(子資料夾讀不到設定,major)、b4=F4(只有刪行講反話)、b5=F5(過濾失效)、b6=F6(非 UTF-8 檔名 SARIF 寫不出)
- 整合-sonnet56:i1=F1(例外與 continue 漏報,major)、i2=F2(Makefile 講反話)、i3=F3(子資料夾讀不到設定)、i4=F4(過濾失效)、i5=F5(Issue 說走 `_ns_diff`、程式已經不是)、i6=F6(四支新測試沒綁條款)
- 資源-sonnet56:m1=F1(平方時間,major)、m2=F2(講反話)、m3=F3(過濾失效)、m4=F4(刪掉的大檔整份讀進記憶體)
- 通才-sonnet56:g1=F1(平方時間、測試照綠,major)、g2=F2(蓋不掉的寫法漏報)、g3=F3(講反話)、g4=F4(過濾失效)、g5=F5(SARIF 寫不出)
- 架構對齊-sonnet56:s1=F1(落點判斷另寫一份,major)、s2=F2(列樹失敗當成全部正常,major)、s3=F3(取差異沒走 `_ns_diff`)
- 資安-sonnet56:x1=F1(逃逸帳的資料夾捷徑檢查拿掉了)
- 世界-sonnet56:w1=F1(二進位、符號連結、超大檔被說成只有刪行)、w2=F2(SARIF 寫不出)、w3=F3(例外邊與 break)、w4=F4(過濾失效)、w5=F5(設定壞掉在 SARIF 看起來乾淨)、w6=F6(縮排程式碼、清單內圍欄、HTML 註解裡的標記)、w7=F7(建議 is_relative_to 沒提先正規化)

## 重現表(修補前那一版 = 送審版 1fd7951e 的 scripts/lumos,配新測試檔;輸出在 r5-repro.txt,17 條斷言紅)

| 發現 | 結果 | 證據 |
|---|---|---|
| k1 b1 m1 g1 | HIT | t_finding_rules_json_branch_both_loads「連續 32000 行讀 json」修補前 26.6 秒(上限 15 秒)、修補後約 1.5 秒 |
| k3 b2 i1 g2 w3 | HIT | 同一支「前一次讀取蓋不掉時照報」四條(例外被接住、break、continue、`+=`)修補前紅 |
| k2 b4 i2 m2 g3 w1 | HIT | t_finding_rules_diff_drop_unreadable「只改 Makefile」「新增語法錯的檔」修補前紅 |
| k6 b3 i3 | HIT | 同一支「--repo 指到子資料夾用 repo 根的設定」修補前印沒有命中 |
| k4 | HIT | 同一支「NFD 檔名的符號連結」修補前紅 |
| k5 b5 i4 m3 g4 w4 s2 | HIT | 同一支「路徑總長超過命令列上限」修補前符號連結沒列出;「列不出檔案樹」修補前 rc 0 |
| m4 | HIT | 同一支「刪掉的檔不取差異」修補前紅 |
| b6 g5 w2 | HIT | t_finding_rules_sarif_skipped_and_fields 兩條(沒檢查的檔名、有命中的檔名)修補前丟 UnicodeEncodeError |
| w5 | HIT | 同一支「設定壞掉的提醒」修補前紅 |
| s1 | HIT | 讀碼:`_path_resolves_in_root` 的說明寫明這種判斷只有那一份,決策帳另寫了一份 |
| s3 i5 | HIT | 讀碼:`_fr_check_diff` 重組 `_ns_diff` 的旗標;Issue 筆記寫它走 `_ns_diff` |
| i6 | HIT | 計劃的 `test:` 清單沒有那四支測試;SARIF 測試標 S10、計劃 S10 是真實反例 |
| w7 | HIT | 席位附的指令:`/srv/data/../secret` 對 `/srv/data` 回 True |
| x1 | HIT | 席位兩版實跑;主線 62cc7613 的同一支檢查也只看帳檔本身(放行,見下) |
| w6 | HIT | 照席位附的四種寫法成立(放行,見下) |

## 先查世界

- PRIOR-ART:BE 組查一般檢查工具怎麼處理「前一個值有沒有被蓋掉」。pyflakes 不追控制流,條件分支一律當成都會走(https://bugs.launchpad.net/pyflakes/+bug/1408774/comments/3 、https://bugs.qastaging.launchpad.net/pyflakes/+bug/1612066/comments/3);要追就得有控制流圖加例外邊,到達定義的保守近似是「寧可多算幾個定義」(https://users-cs.au.dk/amoeller/spa/4-flow-sensitive-analyses.pdf);不看流程的分析當成陳述可以任意順序執行,較粗但不漏(https://www.cse.iitk.ac.in/~karkare/Courses/cs738/lecturenotes/17PointerAnalysisSlides.pdf)。採用:整段拿掉「一定被蓋掉」的判斷,直接再讀時兩次都報。排除:再補例外邊、`break`、`continue`、`+=` 的個別條件——少一種就漏,而且要整張控制流圖才補得齊。
- 方向:要換 — BE 組(r3 的 AE、r4 的 AV)連三輪出現、這輪有 major;從「判前一次一定被蓋掉就不報」換成「不判、寧可多報」,來源是上面 pyflakes 與到達定義兩處。無人值守下由編排者代裁(見〈代裁〉)。
- PRIOR-ART:BF 組看 git 官方說明 `ls-tree` 不給路徑就列整棵樹(https://git-scm.com/docs/git-ls-tree);專案內 `_e2e_fingerprint` 為了省時間才帶路徑,資源席量過 28633 筆整棵列只花 0.05 秒,所以改成整棵列、自己查。
- 方向:對 — BF 組(r4 的 AW、BA)連兩輪出現、這輪有 major(架構對齊席):先剔再取差異的方向不變(semgrep 的單檔上限 https://semgrep.dev/docs/cli-reference 、SonarQube 的 sonar.filesize.limit https://docs.sonarsource.com/sonarqube-server/9.9/analyzing-source-code/analysis-parameters 都是先看大小再讀),錯在路徑放上命令列與失敗當成正常。
- 方向:對 — BH 組(r4 的 AP)連兩輪出現、這輪有 major:r4 只把取差異搬到 repo 根、設定沒搬;方向依據同 r4 的兩個來源(https://git-scm.com/docs/gitglossary 、https://git-scm.com/docs/git)。
- 方向:對 — BI 組(r4 的 AR)連兩輪出現、這輪的 major 是另寫一份、不是判法錯;判法依據同 r4-intake〈先查世界〉AR 組。
- PRIOR-ART:BJ 組用席位附的來源:SARIF 2.1.0 另有 `toolConfigurationNotifications` 放設定問題(https://www.oasis-open.org/committees/ballot.php?id=3322)。w7 用 Python 文件:`is_relative_to` 只比字面、不處理 `..`(https://docs.python.org/3/library/pathlib.html#pathlib.PurePath.is_relative_to)。
- PRIOR-ART:BG、BK 組是刪猜測與補文件,沒另上網查。

## 根因分組與修法

- **BE 不判「前一次一定被蓋掉」**(k1 b1 m1 g1 major;b2 i1 major;k3 g2 w3):刪掉 `_fr_same_block` 整支。每次讀取自己那段沒有取值就取後面第一個,跟 r3 的寫法一樣。直接再讀一次時兩次都報(r4 的 k3、w7 兩條 minor 誤報因此回來),寫進計劃天花板。
- **BF 剔除改看整棵樹、失敗就擋**(s2 major;k4 k5 b5 i4 m3 g4 w4 m4):`_fr_drop_unreadable` 整棵樹列一次自己查,路徑不上命令列(同時解決命令列上限與 NFD);大小照物件編號問;列不出或問不出回 None、`check` rc 2;右端沒有的檔直接不看,刪掉的大檔不再讀進記憶體。
- **BG 訊息不猜原因**(k2 b4 i2 m2 g3 w1):拿掉「有沒有 Python 候選檔」那個旗標;一支都沒檢查、也沒有沒檢查清單時,只說「範圍裡沒有新增或改寫的 Python 行」;有沒檢查清單時由清單講原因。
- **BH 設定跟著 repo 根**(b3 major;k6 i3):`_fr_load_helpers` 在給的資料夾找不到設定檔時讀 repo 根那份。
- **BI 改用既有共用函式**(s1 major;s3 i5):決策帳改呼叫 `_path_resolves_in_root`(並列進它的呼叫端清單);`_ns_diff` 加選填的 `pre`(寫法同 `_nodehome_cat_sizes`),取差異改回走它,Issue 筆記那句因此重新成立。
- **BJ SARIF**(b6 g5 w2 w5):通知文字走 `_fr_safe`、uri 照原始位元組編碼;設定提醒寫進 `toolConfigurationNotifications`。
- **BK 文件與綁定**(i6 w7):四支測試與新測試綁進對應條款(S8、S11、S12、S17),測試說明的條款號改對;路徑規則的建議補「兩邊先 resolve」。

### 放行(原報 minor,逐條來源指回原報)

- x1 逃逸帳不再擋「資料夾是指到 repo 外的捷徑」:主線本來就這樣,這條分支加過又退回,不比主線差;把 docs 放在 repo 外再連進來是有人會用的擺法,要不要擋是逃逸帳自己的決定,不在這份計劃範圍。
- w6 縮排程式碼、清單內圍欄、HTML 註解裡的標記:跟 r4 的 w2 同一類,要整套 Markdown 區塊解析;卷證裡沒有這種寫法,誤算只多一條候選計數、只報不擋。寫進計劃天花板。

## 歸因(修補因果)

- 修補造成(帶進 --regression-set):k1 b1 m1 g1 k3 b2 i1 g2 w3(r4 的 AV 組新加 `_fr_same_block`)、k2 b4 i2 m2 g3 w1(r4 的 AT 組)、b6 g5 w2(r4 的 AZ 組)、s1(r4 的 AR 組)、s3 i5(r4 的 AP 組)、i6(r4 新增的測試)、x1(r4 退回共用檢查;放行)。席位都有兩版證據或讀差異。
- 原有漏查:k4 k5 b5 i4 g4 w4 s2 k6 b3 i3 m4 w5(席位兩版相同,或修補只修了一半)。
- 席位寫「未判定」由編排者判定的:m3(過濾函式是 r4 新增、修前沒有這層,同 k5,算原有漏查)、w6(r4 前後同一支比對式,算原有漏查)、w7(訊息從第一版就這樣,算原有漏查)。

## 代裁(無人值守,主人 2026-12-22 交代「要人選的照建議裁並記理由;同一審查迴圈超過三輪先上網找業界最佳解」)

- 換方向:BE 組拿掉「前一次被蓋掉就不報」,等於推翻 r4 折入的 k3、w7(兩條都是 minor 誤報)。理由見〈先查世界〉。待複核。
- 放行 2 條原報 minor(x1 w6)。待複核。

## 機檢標記

- 機檢:perf 正確性-sonnet56#F1,邊界-sonnet56#F1,資源-sonnet56#F1,通才-sonnet56#F1
- 機檢:dup-impl 架構對齊-sonnet56#F1,架構對齊-sonnet56#F3
- 機檢:silent-failure 架構對齊-sonnet56#F2,正確性-sonnet56#F5,邊界-sonnet56#F3
