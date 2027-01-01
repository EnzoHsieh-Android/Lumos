# r1 收貨紀錄(8 席,31 條;報 major 的 3 席、共 9 條)

代號:cor=正確性、edge=邊界、res=資源、gen=通才、int=整合、tst=測試、arch=架構對齊、sec=資安。

## 收貨
- 八席逐字稿的 model 欄都是 claude-sonnet-5-6;席位是唯讀,repo 沒被動過。報告從逐字稿抽出來存,沒有改字。
- 引句全數錨定。`refcheck` 只有測試席兩個「不存在」,是它臨時目錄裡的檔名,不是在引 repo 的檔。
- 沒派外家席:以下是單家族視角。

## 重現
修之前先寫考題,在被審的那一版(697c58f16)的程式上跑,每一條發現對到哪一條紅寫在下表。測試缺口那一組改用改壞重現:席位逐條實跑過「拿掉之後照綠」,新考題拿掉後會紅。

| 組 | 發現 | 重現 | 怎麼處置 |
|---|---|---|---|
| 甲 雲端讀不到主線設定 | cor-F1 gen-F1 arch-F2 | HIT(「預設分支叫 develop、main 也在」那條紅:本機過、雲端擋) | 折:步驟把遠端有的 `main`、`master`、預設分支都補成本機分支;補遠端預設分支那幾行改成跟既有兩處相同的寫法 |
| 乙 怪檔名一律當成沒計劃 | cor-F2 | HIT(舊計劃涵蓋的 `A.CS` 被要求) | 折:那支檔的路徑拿得到,跟別的檔一樣逐支查 |
| 丙 下一步走不通 | edge-F1 int-F1 gen-F2 | HIT(舊值不在時印了帶著 40 個 1 的指令,又叫人設完整歷史;無規格沒講逐行放行) | 折:舊值不在另有一句;範圍算不出來就不印那兩行;無規格補上逐行放行的指令(實跑過沒計劃也收) |
| 丁 時限沒跟著放寬 | res-F1 res-F2 res-F3 | HIT(把那段時限調成 0 → 雲端沒查成;第二個語言只分到 0.5 秒由席位用假時鐘實跑;工作上限 30、步驟上限 20) | 折:列檔與判要不要求併進總時限;每個語言各拿滿一份;新專案範本的工作上限改 60 分鐘;總時限用完一律改講怎麼變小,不叫人重跑 |
| 戊 用不到規則檔的專案先紅 | gen-F3 | HIT(沒有 `source` → 停) | 折:步驟先不帶規則檔問一次,過了就到此為止 |
| 己 沒看觸發事件就說會紅 | sec-F1 | HIT(只在合併請求觸發、直接推主線 → 說「會紅」) | 折:讀流程檔最上層的 `on`;兩種都不會跑時健檢也講 |
| 庚 另寫一套 | arch-F1 arch-F3 | HIT(讀程式確認) | 折:拿掉包住輸出的那個類別,改成照場合給字;貼用的步驟改用 `python3`,跟另外兩份相同 |
| 辛 說明過期 | int-F2 int-F3 int-F4 int-F5 | HIT(讀文件確認) | 折:三份技能分開講推分支與推主線;英文 README 講明哪幾種新專案才有;規格閘筆記改成五件;中文 README 補一句,計劃的清單拿掉「指令參考」(那份只列會執行專案程式的指令,這支不會) |
| 壬 接線斷了測試照綠 | tst-F1 tst-F2 tst-F3 tst-F4 tst-F5 tst-F6 tst-F7 tst-F8 tst-F9 tst-F10 tst-F11 tst-F12 res-F4 | HIT(席位逐條改壞、照綠) | 折:補考題;從命令列真的跑、跑真的安裝流程與真的健檢;S1 改成跑步驟裡那幾行準備 |

沒有剔除,沒有附理由放行。

修完另外改壞 34 道,對應的測試都會失敗(32 道是斷言紅,2 道是測試中途丟例外)。過程中發現「取回舊值」那條新考題自己是假的(本機複製會把所有物件帶過去,取不取都有),改成走傳輸協定的複製之後才真的考到。

機檢:git-range 正確性-sonnet#F1,通才-sonnet#F1
機檢:msg-misleading 邊界-sonnet#F1,整合-sonnet#F1,通才-sonnet#F2,資安-sonnet#F1
機檢:subprocess-timeout 資源-sonnet#F1,資源-sonnet#F2,資源-sonnet#F3
機檢:dup-impl 架構對齊-sonnet#F1,架構對齊-sonnet#F2,架構對齊-sonnet#F3
機檢:stale-text 整合-sonnet#F2,整合-sonnet#F3,整合-sonnet#F4,整合-sonnet#F5
機檢:test-gap 資源-sonnet#F4,測試-sonnet#F1,測試-sonnet#F2,測試-sonnet#F3,測試-sonnet#F4,測試-sonnet#F5,測試-sonnet#F6,測試-sonnet#F7,測試-sonnet#F8,測試-sonnet#F9,測試-sonnet#F10,測試-sonnet#F11,測試-sonnet#F12

## 先查世界
- 甲 PRIOR-ART:查取出程式的動作會留下哪些分支。取完整歷史時只有遠端那一份(`origin/main`),本機的 `main` 不存在,要用的工具得自己補(https://dev.to/martinratinaud/checkout-several-branches-in-github-actions-3nmc );有工具另外寫明「預設分支不叫 main 或 master 時怎麼找」(https://github.com/golyze/golyze/issues/468 )。採用:名字固定的兩個加預設分支,遠端有的都補。
- 丁 PRIOR-ART:官方文件寫工作與步驟的上限是兩件事,工作到了會整個取消(https://docs.github.com/actions/using-workflows/workflow-syntax-for-github-actions );步驟的上限蓋不過已經用掉的工作時間(https://www.runners.io/blog/github-actions-timeout-minutes )。採用:放寬工作的上限,不縮短步驟的。
- 戊 PRIOR-ART:查「這次用不到就別做貴的準備」怎麼寫。常見是流程照常觸發、先用便宜的一步判斷要不要做(https://dev.to/ji_ai/github-actions-paths-filter-required-checks-23-prs-stuck-pending-ifh );只用路徑過濾會讓必過的檢查永遠等不到。採用:同一支判定先問一次。沒採用另裝一個過濾動作。
- 壬 PRIOR-ART:命令列程式怎麼測接線。做法是多數在程序內測、另外留一條真的執行指令的,參數定義與離開碼只有它考得到(https://flakytest.dev/guides/subprocesses-in-tests/ )。採用。
- 乙、丙、己、庚、辛 PRIOR-ART:乙、庚是 repo 自己已有的寫法;丙、己、辛是訊息與文字,沒有外面的做法可借,沒查。

## 修完之後驗了什麼
- 跟改動有關的測試整組:9439 條加補跑 344 條,全綠。第一次跑滿一小時被時間上限停掉(同一台機器有別的工作在跑),剩下 41 支另外補跑完。
- `lumos lint-new` 乾淨;讀流程檔觸發事件那支餵 50 萬行 0.16 秒、20 萬層括號馬上回。
