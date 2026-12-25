# r2 收貨紀錄

六席都是 claude-sonnet-5-6,22 條、7 條會擋。編號:正確性 p1–p2、邊界 q1–q6、整合 s1–s4、併發 t1–t4、回滾 u1–u3、架構對齊 v1–v3。
引句六席全數對得回快照。架構對齊席開頭多寫一段話,存檔時把檔級等級那行移到第一行,內容沒改。回滾席引的 `governance/.wrapper-watchdog-lock-state` 是計劃要新增的檔。帳用邊界席當載體。

## 重現

| 發現 | 做法 | 結果 | 結論 |
|---|---|---|---|
| p1 q2 s1 | 捷徑直接指到治理資料夾,`stat` 加與不加 `-L` | 不加:757902606 對 757902607;加:都是 757902606;捷徑指到上層時不加也對 | HIT 採信 |
| p2 q1 s4 t1 u3 | bash 3.2 與 5.3 各跑缺檔、語法錯誤、函式不全 | 3.2 加收尾器、直覺寫法:缺檔與語法錯誤離開碼 0;5.3 是 3;函式不全兩版都放行。先查語法、關 `set -e` 載入、再確認函式:兩版三種都是 3 | HIT 採信 |
| q3 | 讀計劃兩句並在 bash 3.2 跑 `(( 5 <= abc + 60 ))` | 兩句矛盾;算式報未設變數、整支中止 | HIT 採信 |
| t2 q5 | 附加模式寫第二任持有者 | 前兩行仍是 111 1000;`<>` 加截到 0 再寫則是 222 2000 | HIT 採信 |
| q6 | bash 3.2 `printf %q` 印中文路徑,看位元組 | 夾著 `\255` 這類跳脫;單引號寫法原樣印出且貼回正確 | HIT 採信 |
| q4 | 讀自主迴圈第 3 行 | 直接用 `$HOME`,檔頭有 `set -u` | HIT 採信 |
| s2 | 讀 test_043 的現場擺法 | 假程序剛起,啟動時間晚於寫下的開始時間 | HIT 採信 |

s4 說離開碼 2、其他三席說 0:兩個都對,差在有沒有先裝收尾器;計劃規定先裝,所以是 0。
s3、t3、t4、u1、u2、v1、v2、v3 對照快照與程式即可確認,全部折入。沒有重現不到的。t4 是依排程行為推的,沒有實跑。

## 先查世界

PRIOR-ART:鎖檔用什麼當身分(連兩輪都有重大問題)。cryptsetup 的裝置鎖檔名就是主次裝置編號,上鎖後比對同一個檔;LMDB 有人提出把由路徑雜湊來的鎖名改成裝置加檔案編號。第二次被打穿不是形狀錯,是沒寫要跟著捷徑走。
方向:對 — 用檔案系統給的編號而不是路徑文字。https://sources.debian.org/src/cryptsetup/2%3A2.8.3-1/lib/utils_device_locking.c 、https://lists.openldap.org/hyperkitty/list/openldap-bugs@openldap.org/thread/W5Z52APDU5JHVW4QCQGLSPP5GAFOP6Z4/
PRIOR-ART:舊版 bash 載入失敗。查到同類回報:4.0 以前在 `set -e` 下載入失敗會直接結束,建議先關 `set -e`。加上收尾器之後離開碼變 0 這點沒查到資料,是自己量的。https://kiwix.lema.org/stackoverflow.com_en_all_2023-11/questions/59757296/ignore-failure-on-source-command-in-bash-script
PRIOR-ART:持有者資料怎麼寫。沒有另外上網查,由上面的實測決定。

不加新機制的檢查:這輪只多一個對外函式(判持有者還在不在)與一篇看門狗節點。前者不加的話看門狗會另抄一份;後者不加的話改告警門檻的人會讀到鎖的筆記。

機檢:exit-code 邊界-sonnet5.6#F1
機檢:shell-quote 邊界-sonnet5.6#F6
機檢:path-boundary 正確性-sonnet5.6#F1
