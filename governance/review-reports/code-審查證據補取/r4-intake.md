# r4 收貨紀錄(複看輪)

兩席都交回、逐字稿原樣存檔,引句都錨得到。兩席都引到一個不存在的檔(`governance/residual-index.json`),只是說它不存在。資安席 2 條、正確性席 4 條,全部折入。正確性席用修前版本證實上一輪那條已修好。

## 先查世界

- 復原時會不會執行別人的程式:PRIOR-ART: git 官方寫明內容過濾器由屬性檔與設定決定,取出跑 smudge、加入跑 clean;本專案已有的規矩是找改動只用不經過濾器的指令(同類問題列舉過濾器名字被打穿三次後定的)。採用:復原完全不請 git 比對或取出,自己算內容編號、讀原文補寫。排除「逐個關掉過濾器」:專案已證實列不全。https://git-scm.com/docs/gitattributes 、https://git-scm.com/docs/git-hash-object 、[[Systems/hook信任邊界]]
- 半截檔(連續三輪):PRIOR-ART: SQLite 的回滾記錄是「把記下的內容寫回去」,不依賴別的狀態。這次改成同一種:讀版本庫原文寫完整,做完才刪記錄。https://www.sqlite.org/lockingv3.html 、https://www.sqlite.org/atomiccommit.html
  方向:要換 — 前三輪都在「刪掉半截檔、改 git 索引、之後重補」上補洞(刪錯檔、索引鎖、過濾器);換成只往前補寫,不碰索引,三類問題的來源一起拿掉。同一個功能內的寫法,不改使用者看得到的規則。https://www.sqlite.org/atomiccommit.html 、https://git-scm.com/docs/gitattributes

## 逐條處置

| 編號 | 席與報告編號 | 等級 | 重現 | 歸因 | 處置 |
|---|---|---|---|---|---|
| e1 | 資安-sonnet F1 | major | HIT:掛會留記號的轉換程式,測試裡換成 git 自己看就會執行 | 上一輪修補造成 | 折:不經 git 比對與取出 |
| e2 | 資安-sonnet F2 | minor | HIT:同一段程式 | 原有漏查 | 折:同一個修法蓋到 |
| e3 | 正確性-sonnet F1 | minor | HIT:半截檔唯讀時是一串例外 | 上一輪修補擴大 | 折:接住例外、講明原因 |
| e4 | 正確性-sonnet F2 | minor | HIT:收工寫法檢查說成重跑安裝 | 上一輪修補造成 | 折:認固定標記 |
| e5 | 正確性-sonnet F3 | minor | HIT:領席回空 | 上一輪修補造成 | 折:附說明 |
| e6 | 正確性-sonnet F4 | minor | HIT:讀程式確認 | 上一輪修補造成 | 折:條款與筆記寫明例外 |

e4 席位另外點名部署後驗收的掛鉤,沒改:它被擋時會記下離開碼、不說成別的原因。

機檢:crash-uncaught 正確性-sonnet#F1
機檢:exit-code 正確性-sonnet#F2,正確性-sonnet#F3
