# r5 收貨紀錄(複看輪)

兩席都交回、逐字稿原樣存檔,引句都錨得到、引的行都在。正確性席 3 條、資安席 3 條,兩條是兩席各自找到的同一個問題,去重後 4 條,全部折入。兩席都用修前修後兩版重現過。

上一輪的修正關卡:第一次跑時機器負載接近 100,一支既有測試超過 180 秒;負載降到 18 後重跑全過(185 秒)。

## 先查世界

- 判斷路徑有沒有經過捷徑:PRIOR-ART: Python 的問題單寫明 Windows 上路徑字串相等與「同一個檔」是兩回事,真實路徑的結果還會被正規化;標準函式庫另有直接問「是不是捷徑、是不是連接點」的方法。採用:一層一層直接問,不比字串。排除「兩邊都正規化再比」:短檔名、大小寫、對應磁碟機仍可能不相等。https://bugs.python.org/issue32612 、https://bugs.python.org/issue43936 、https://github.com/python/cpython/issues/82174
- 認不出是不是半截檔:PRIOR-ART: git 自己碰到上次留下的鎖檔時,不猜、直接停下,請使用者確認沒有別的程序再手動刪。採用同一種做法:判不出就擋、講出是哪幾份與記錄在哪。排除「逐一支援每種內容轉換」:屬性檔可以掛任意轉換程式,列不全。https://git-scm.com/docs/gitattributes 、https://www.pluralsight.com/resources/blog/guides/understanding-and-using-gits-indexlock-file
- 半截檔(連續四輪):方向:對 — 「只往前補寫、不碰索引」不換;這輪的洞都出在「處理不了的那份跳過、記錄照刪」。換的是收尾規則:每一份都確定完整才刪記錄,其他一律擋下。SQLite 的回滾記錄也是整份做完才讓記錄失效。https://www.sqlite.org/atomiccommit.html 、https://www.sqlite.org/lockingv3.html
- 監看程式:沿用專案既有的不信任目錄參數([[Systems/hook信任邊界]]),不另造。

## 逐條處置

| 編號 | 席與報告編號 | 等級 | 重現 | 歸因 | 處置 |
|---|---|---|---|---|---|
| g1 | 正確性-sonnet F1、資安-sonnet F1 | major | HIT:測試拿 Windows 的路徑語意換掉模組看到的那兩支,修前每份都跳過(沒有在真的 Windows 上跑) | 上一輪修補造成 | 折:一層一層問是不是捷徑;有一份沒確定就擋 |
| g2 | 正確性-sonnet F2 | minor | HIT:完整的 CRLF 檔唯讀時擋下每支指令 | 上一輪修補造成 | 折:內容相同就不寫 |
| g3 | 正確性-sonnet F3、資安-sonnet F2 | minor | HIT:混合換行與記號展開兩種都重現 | 上一輪修補造成 | 折:換行照 git 的轉法;其他轉換判不出就擋 |
| g4 | 資安-sonnet F3 | minor | HIT:監看程式留下記號 | 原有漏查 | 折:叫 git 帶不信任目錄的參數 |

行為改變:記錄還在、而使用者又改過其中一份時,以前放行,現在擋下請人看過再刪記錄。

機檢:path-boundary 正確性-sonnet#F1,資安-sonnet#F1
