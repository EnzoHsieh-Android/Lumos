# r1 收貨紀錄

七席都交回、逐字稿原樣存檔;引句、引用、材料三道檢查都過。原報 22 條,合併重複後 18 條,全部折入,沒有放行也沒有駁回。

## 先查世界

- 半截檔:PRIOR-ART: git 官方技術文件寫明,檔在磁碟上時「不放到磁碟」的記號會在下一次 git 操作開始時清掉,所以索引分不出半截檔。採用:補之前自己留一份正在補哪幾份的記錄,沒清掉就先復原。https://git-scm.com/docs/sparse-checkout
- 找 git 資料夾:PRIOR-ART: 官方寫 `.git` 檔的內容是 `gitdir: <路徑>`;採用自己讀、去尾只去換行,不另開 git(完整工作樹不多開 git 是要求)。https://git-scm.com/docs/gitrepository-layout
- 寫進範圍的名字:PRIOR-ART: `sparse-checkout add` 從標準輸入一行一條規則,名字帶換行就變成另一條。採用擋下;文件沒有給逸出換行的寫法。https://git-scm.com/docs/git-sparse-checkout
- 間接讀取的守衛:PRIOR-ART: ArchUnit 用呼叫關係檢查誰會碰到誰。採用同一個想法、用標準函式庫的語法樹做;沒查到它對遞迴呼叫的說明。排除「從呼叫關係自動推出登記表」:幾支子指令共用一個入口,會多算。https://www.archunit.org/userguide/html/000_Index.html
- check-rules 是哪一版 git 加入的:查了官方指令文件與 2.41 的發行說明(頁面 404),沒查到。
- 其餘幾組是本專案自己的結構,照既有寫法。

## 逐條處置

「改壞」= 把修正拿掉後,對應測試變紅。

| 編號 | 席與報告編號 | 等級 | 重現 | 處置 |
|---|---|---|---|---|
| a1 | 正確性-sonnet F1 | major | HIT:內文排在補取前時 seat-check 兩版不同 | 折:分兩次補 |
| a2 | 正確性-sonnet F2 | major | HIT:不看迴圈派工單時,行數那道硬擋在瘦身版沒擋 | 折:指名迴圈也看它的派工單 |
| a3 | 正確性-sonnet F3、通才-sonnet F3 | major | HIT:加一支經由輔助函式讀的假指令,舊守衛照綠 | 折:回傳路徑的函式算讀取者;另加入口名單 |
| a4 | 邊界-sonnet F1 | major | HIT:只看磁碟時 drift scan 兩版不同 | 折:路徑清單與內容都認得沒取出 |
| a5 | 邊界-sonnet F2 | major | HIT:拿掉那兩行相關測試照綠 | 折:補測試 |
| a6 | 邊界-sonnet F3 | minor | HIT:分解形新迴圈 git add 離開碼 1 | 折:合成形一起加進範圍 |
| a7 | 邊界-sonnet F4 | minor | HIT:拿掉散檔那段測試照綠 | 折:補測試 |
| a8 | 整合-sonnet F1 | major | HIT:掛鉤當成舊版不認旗標,派工詞沒有證據包段 | 折:改印證據包沒附上 |
| a9 | 整合-sonnet F2、通才-sonnet F4 | minor | HIT:產生器不剝那段時精簡版每支都擋 | 折:產生器剝掉 |
| a10 | 整合-sonnet F3 | major | HIT:測試直接讀手冊檔,消費專案沒有那個檔 | 折:沒有原始碼時走略過通道 |
| a11 | 資源-sonnet F4、整合-sonnet F4、通才-sonnet F2 | major | HIT:完整工作樹從入口走會多問一次 git | 折:真的要跑 git 才問環境變數 |
| a12 | 資源-sonnet F1 | major | HIT:限制單檔大小讓 git 真的寫到一半失敗 | 折:正在補的記錄與復原 |
| a13 | 資源-sonnet F2 | minor | HIT:不用證據的指令也列缺了哪些 | 折:提早返回 |
| a14 | 資源-sonnet F3 | minor | HIT:派工單給 /dev/null 時先被讀掉 | 折:不是一般檔就擋下 |
| a15 | 通才-sonnet F1 | major | HIT:舊版 git、目錄模式指名上層時誤擋 | 折:上層涵蓋下層也認 |
| a16 | 架構對齊-sonnet F1 | major | HIT:git 資料夾名以空白結尾時認不出稀疏 | 折:只去換行,納入既有的結構守衛 |
| a17 | 架構對齊-sonnet F2 | minor | HIT:讀程式確認 | 折:改成既有那種載入寫法 |
| a18 | 資安-sonnet F1 | minor | HIT:帶換行的資料夾名寫進規則 | 折:控制字元擋下 |

架構對齊席另有兩個標 ⚠ 交編排者判的(沒編號):比對鍵算法改成跟主程式的 `_canon_caseless` 一樣;擋下訊息直接印,跟同一個入口既有的寫法一致,不改。

修補途中自己另外發現一條:a12 的復原一開始只刪檔。git 寫到一半失敗時會把那份檔的記號拿掉再存索引,只刪檔會變成「被人刪掉的」、以後不再補。改成先放回記號再刪,有測試守。

機檢:test-gap 正確性-sonnet#F3,通才-sonnet#F3,邊界-sonnet#F2,邊界-sonnet#F4
機檢:control-char 資安-sonnet#F1
機檢:unicode-norm 邊界-sonnet#F3
機檢:dup-impl 架構對齊-sonnet#F1,架構對齊-sonnet#F2
