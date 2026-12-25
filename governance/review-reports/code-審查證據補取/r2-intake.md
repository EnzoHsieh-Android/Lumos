# r2 收貨紀錄(複看輪)

兩席都交回、逐字稿原樣存檔;引句都錨得到。資安席引到一個不存在的檔(`governance/residual-index.json`),那句只是說它沒有變動,不影響結論。報 4 條,全部重現得到、全部折入,沒有放行也沒有駁回。

## 先查世界

- 半截檔:PRIOR-ART: SQLite 用同一種形狀——動手前留回滾記錄,程序死掉後下次打開先復原再讀;它也講明記錄被動過手腳就會壞資料。採用同一種形狀,補上兩個漏洞:記錄用「先寫旁邊再換名」寫(Python 核心開發者討論的標準做法),記錄讀不懂就不猜。排除「讀不懂就全部核對」:會把使用者改短的檔當半截檔。https://www.sqlite.org/lockingv3.html 、https://sqlite.org/howtocorrupt.html 、https://bugs.python.org/issue8604
  方向:對 — 留記錄、下次先復原是資料庫的既有做法,破洞在記錄本身的寫法與看記錄的時機。https://www.sqlite.org/lockingv3.html 、https://discuss.python.org/t/11899
- 換行轉換:PRIOR-ART: git 自己的 `cat-file --filters` 給的是跟取出時同一套轉換的內容。採用。https://code.googlesource.com/git/+/HEAD/t/t8010-cat-file-filters.sh
- 掛鉤認擋下訊息:PRIOR-ART: git 官方寫明預設輸出是給人看的、隨時會變,給程式用的另有保證不變的格式;有的命令列錯誤套件直接規定程式只准看代碼、不准看說明文字。採用行首固定標記。排除「換一個離開碼」:掛鉤的多道閘已經把 1 與 2 各賦意義,新增第三種要改每一道。https://git-scm.com/docs/git-status 、https://pkg.go.dev/github.com/JiangHe12/opskit-core/apperrors
  方向:要換 — 上一輪拿中文字判斷是錯的形狀,改成機器標記;這一輪已經換掉,不必攤給人裁(同一個功能內的寫法,沒有新的行為選擇)。

## 逐條處置

「改壞」= 把修正拿掉後,對應測試變紅。

| 編號 | 席與報告編號 | 等級 | 重現 | 歸因 | 處置 |
|---|---|---|---|---|---|
| b1 | 正確性-sonnet F1 | major | HIT:記錄是空檔、半截、數字時,改短的檔被刪掉還原 | 上一輪修補造成 | 折:記錄整份換上去;讀不懂就擋下、一個檔都不動 |
| b2 | 正確性-sonnet F2 | major | HIT:記錄與索引鎖都在時掛鉤輸出是空的 | 上一輪沒修完整 | 折:行首固定標記;沒提到證據的呼叫不去復原 |
| b3 | 正確性-sonnet F3 | minor | HIT:開了換行轉換,半截檔留 200 位元組 | 未判定 | 折:拿轉換後的內容比 |
| b4 | 資安-sonnet F1 | minor | HIT:關掉稀疏取出後半截檔一直在 | 上一輪沒修完整 | 折:看記錄不看稀疏;那幾份寫完整 |

席位建議「記錄壞了就直接刪掉」沒照做:記錄現在是整份換上去的,壞了就不是這支程式寫的,刪掉會讓可能的半截檔永遠沒人知道,所以擋下並講出記錄在哪。

順手補的一條(b2 裡附帶提到):復原失敗的訊息帶 git 原話,使用者才知道要處理哪支鎖檔。

機檢:atomic-write 正確性-sonnet#F1
機檢:substring-match 正確性-sonnet#F2
機檢:crlf-bom 正確性-sonnet#F3
