# code-部署後驗收第二批 r4 收貨紀錄

第三輪跑滿上限、處置閘過但有 major,使用者選「再開一輪(建議)」(cap-decision extra-round),跑滿回顧已記(cap-retro.json)。
八席(正確性、邊界、整合、資源、通才、資安、架構對齊,另加第 4 輪起的世界鏡頭席,都是 sonnet)同時派出,全部交回後一次存檔。
派工形式同第三輪:短派工詞指向編排者 scratchpad 的 r4prompt-<席>.txt。世界鏡頭席允許上網查規格與業界做法,每條附來源網址。
八份報告都已是正規化格式,引句全數錨定;refcheck 只有殘留索引檔不存在(席位核對殘留題時提到,這條分支本來沒有它,不影響)。
邊界、世界兩席 major;其餘六席 minor。七席獨立點到同一條(f1),所以不派辯方。

## 發現與去向

| id | 席 | 原等級 | 一句 | 去向 |
|---|---|---|---|---|
| f1 | 邊界 #1、世界 #1、資安 #1、整合 #1、資源 #1、正確性 #1、通才 #1 | major | 基準時刻是轉不成浮點數的超大整數時,有限檢查本身丟溢位,finish 帶例外追蹤結束 | 折:讀進基準那一刻整份形狀一次驗(新函式 `_dv_base_ok`),同族一起收:時刻(布林、大整數、無限)、待處理清單、佇列計數、版本表任一欄不對都當沒有基準;S2 D 補十個案例;計劃 S2 條款與預期值表 D 寫明 |
| f2 | 世界 #2 | minor | 處理一般例外那段自己又丟例外時,兄弟的接住子句接不到,主執行緒乾等到上限 | 折:讀取本體搬進 fetch(),work() 最外層全接(照 concurrent.futures 工作執行緒);補 S10 N、S10 O |
| f3 | 架構對齊 #1 | minor | 結束程序類例外只交回類別名,跟一般例外的「類別名:訊息」格式不一 | 折:外層一律交回「類別名:訊息」(訊息轉不出來就只交類別名);S10 M 改斷言 SystemExit:bye-7 |
| f4 | 整合 #2 | minor | 計劃與守檔筆記說「執行緒預設會把結束程序類例外靜悄悄吞掉」,實際只有 SystemExit 被靜默、其他會印到錯誤輸出 | 折:兩處改寫成精確說法,測試註解同改 |

修補因果:
- f1:修前(2d8ecdf)同一輸入在下一行 `now - base["ts"]` 就丟溢位(邊界、整合、正確性、通才、資源五席在修前版本實跑過),是原有漏查;上一輪修補只補了 inf、nan,沒把同族掃完。不算上一輪修補造成。
- f2:上一輪之前處理例外那段出錯同樣會讓佇列空著、乾等到上限,是原有漏查。
- f3、f4:上一輪修補新寫的分支與句子,算上一輪修補造成。

架構對齊席的觀察「訊息格式不一」與資源席指出派工詞一句寫錯(S10 L 換的是讀取函式、不是執行緒方法)都以程式為準;後者是編排者派工詞的錯,不是程式問題。

同族掃描(依跑滿回顧 avoid 第一條):把 finish 讀基準之後每一處取用基準欄位的地方都列出來——時刻(觀察秒數判斷、經過時間、觀測項查詢起點、收據起點)、待處理清單(併成排序集合)、佇列計數(相減)、版本表(逐項比對);
除了時刻,另三欄在改壞時也會讓 finish 崩(清單是數字丟型別錯、清單混數字排序丟型別錯、佇列項不是表丟屬性錯、版本表是清單丟屬性錯),這三欄是第一批就有的讀法,一併收進同一道檢查。

## 重現表

| id | 怎麼試 | 結果 |
|---|---|---|
| f1 | S2 D 加「時刻是 400 位正整數」等十案,修前跑 -k t_deploy_observe_two_phase | HIT:EXCEPTION: int too large to convert to float,測試紅 |
| f2 | S10 N(函式庫丟一個轉文字時自己出錯的例外、上限 3 秒)修前 | HIT:3.0 秒後回「逾時(超過 3 秒還沒送完)」,測試紅 |
| f3 | S10 M 改成丟 SystemExit("bye-7")、斷言說明是 SystemExit:bye-7,修前 | HIT:說明只有 SystemExit,測試紅 |
| f4 | 讀計劃第 150 行、守檔筆記第 96 行對 Python threading.excepthook 文件 | HIT:excepthook 只對 SystemExit 靜默,其他例外印到錯誤輸出 |

修後:-k t_deploy_observe_two_phase 16 過 0 紅;-k t_deploy_observe_http_total_deadline 20 過 0 紅(含 S10 O);-k mgmt 9 過 0 紅;-k t_deploy_ 737 過 0 紅(補 S10 O 之前跑);規格閘 12 條全綠。

## 先查世界

- f1 壞基準:PRIOR-ART:Python json 文件寫明整數字面值讀成任意大的 int(只受位數轉換上限),math.isfinite 先轉浮點,超出範圍丟溢位;
  業界「在邊界一次解析、不要分散驗證」(parse, don't validate)主張資料進系統那一刻就驗完整份形狀,後面才拿得到保證過的值。
  採用:讀進基準那一刻一次驗整份,數字的判法沿用同檔清單檢查既有寫法(排除布林、整數設絕對值上限、浮點要有限)。
  來源 https://docs.python.org/3/library/json.html 、https://docs.python.org/3/library/math.html#math.isfinite 、https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/
  方向:對 — 上一輪只補被點名的時刻欄位、這輪又在同一欄位被不同輸入打穿,改成在讀進來的邊界一次驗整份形狀;上面兩份官方文件與 parse-don't-validate 都支持在邊界驗、不在使用處逐點補。
- f2、f3 背景執行緒接例外:PRIOR-ART:標準函式庫 concurrent.futures 的工作執行緒用最外層 except BaseException 包住整個工作再把例外交給結果物件;
  try 陳述式的規格寫明某個 except 區塊裡丟的新例外不會被同一個 try 的其他 except 接住。採用:讀取本體獨立成函式、外層一層全接。
  來源 https://docs.python.org/3/library/concurrent.futures.html 、https://docs.python.org/3/reference/compound_stmts.html#the-try-statement
- f4 措辭:threading.excepthook 文件寫明 SystemExit 靜默、其他例外印出。來源 https://docs.python.org/3/library/threading.html#threading.excepthook

## 改壞檢查(修補後)

(見 r4-mutation.txt)
