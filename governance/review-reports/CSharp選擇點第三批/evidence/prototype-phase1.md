# C# 選擇點型錄第三批(任務稱「第二批」)原型與開工前硬門報告

日期:2026-12-08。工作樹:`<工作樹上層>/lumos-csharp-choice-b2`(分支 csharp-choice-batch2,沒提交、沒做任何 git 寫入)。
名稱說明:型錄裡已經有「第二批(`CS-48` 起)」,所以這批在型錄與規則檔裡叫「第三批(`CS-76` 起)」。

## 一、結論

- **收 45 列**(`CS-76` 到 `CS-122`,中間空 `CS-92`、`CS-107` 兩個號),型錄從 69 列變 114 列,規則包自檢「選擇點表 114 列,乾節點規則 3 列,問題 0 個」離開碼 0。
- **原型試過、沒收 5 列**:`ThenBy(…)` 整個拿掉(CS-92)、`Take($N)` 加 1(CS-107)、`Contains` 換 `StartsWith`(CS-123)、`++`/`--` 互換(CS-124、CS-125)。原因見第三節各列。
- **照任務不做 8 項**(只列出,見第八節)。
- 硬門(定稿規則包,經工作樹版引擎 `choice-points` 挑、`choice-kill` 套、建置、跑測試):

| 設定 | 挑到 | 反例行 | 誤挑 | 殺掉 | 存活 | 編不過 |
|---|---|---|---|---|---|---|
| 一般(.NET 9、可空啟用、警告不當錯誤) | 113 | 57 | 0 | 105 | 0 | 8 |
| 警告當錯誤加可空 | 113 | 57 | 0 | 101 | 0 | 12 |

  115 個標了正例或邊界例的行裡 113 個挑到這批的列;另外 2 行沒輪到(一行被既有 `CS-7` 先挑、一行在字串內插的洞裡引擎不挑)。
- 第一階段(50 列全開、還沒收窄)跑了 132 個壞法:殺掉 114、存活 2、編不過 16、56 個反例行誤挑 0。存活的 2 個與編不過裡的 8 個,在撤列與收窄後消失(見第四、五節)。
- 耗時:第一階段牆鐘 2792 秒(三組並行,各組合計 6621 秒);第二階段重跑改過的 8 行 249 秒;嚴格變體牆鐘 611 秒(各組合計 1119 秒)。三段牆鐘合計約 61 分鐘。每個壞法:第一階段(每組綁十幾支測試、逐支跑到殺掉)中位數 38 秒、平均 51 秒、最長 163 秒,其中殺掉的中位數 45 秒、編不過的 4 秒;嚴格變體(每組只綁一支彙總測試)中位數 6 秒、平均 9 秒、最長 55 秒。也就是說時間幾乎全花在「一個壞法要跑幾支綁定測試」上,不在挑選或套用。

## 二、總表

一般設定(定稿規則包;第二階段重跑過的 8 行用重跑結果,其餘沿用第一階段同一形狀的結果,逐行明細在 `out/summary-final.tsv`):

```
列	正例	邊界例	挑到	被蓋	反例	誤挑	殺掉	存活	編不過	沒結果	未標記挑到	編不過代碼
CS-76	2	0	2	0	0	0	2	0	0	0	0	
CS-77	2	0	2	0	2	0	2	0	0	0	0	
CS-78	2	3	4	1	3	0	2	0	2	0	0	{'CS0266': 1, 'CS1061': 1}
CS-79	2	0	2	0	1	0	2	0	0	0	0	
CS-80	2	0	2	0	0	0	2	0	0	0	0	
CS-81	7	1	7	1	5	0	7	0	0	0	0	
CS-82	2	2	4	0	6	0	3	0	1	0	0	{'CS0019': 1}
CS-83	2	1	3	0	3	0	3	0	0	0	0	
CS-84	2	1	3	0	2	0	2	0	1	0	0	{'CS1503': 1}
CS-85	2	0	2	0	1	0	2	0	0	0	0	
CS-86	2	0	2	0	1	0	2	0	0	0	0	
CS-87	2	0	2	0	1	0	2	0	0	0	0	
CS-88	2	0	2	0	1	0	2	0	0	0	0	
CS-89	2	0	2	0	1	0	2	0	0	0	0	
CS-90	4	0	4	0	1	0	4	0	0	0	0	
CS-91	2	0	2	0	0	0	2	0	0	0	0	
CS-93	2	0	2	0	4	0	2	0	0	0	0	
CS-94	2	0	2	0	2	0	2	0	0	0	0	
CS-95	2	0	2	0	1	0	2	0	0	0	0	
CS-96	2	0	2	0	1	0	2	0	0	0	0	
CS-97	2	0	2	0	1	0	2	0	0	0	0	
CS-98	3	0	3	0	2	0	3	0	0	0	0	
CS-99	2	0	2	0	0	0	2	0	0	0	0	
CS-100	2	0	2	0	1	0	2	0	0	0	0	
CS-101	2	0	2	0	1	0	2	0	0	0	0	
CS-102	3	0	3	0	1	0	3	0	0	0	0	
CS-103	2	1	3	0	1	0	2	0	1	0	0	{'CS1501': 1}
CS-104	2	0	2	0	0	0	2	0	0	0	0	
CS-105	2	0	2	0	2	0	2	0	0	0	0	
CS-106	2	0	2	0	1	0	2	0	0	0	0	
CS-108	2	0	2	0	1	0	2	0	0	0	0	
CS-109	2	0	2	0	0	0	2	0	0	0	0	
CS-110	2	1	3	0	0	0	2	0	1	0	0	{'CS1929': 1}
CS-111	2	0	2	0	0	0	2	0	0	0	0	
CS-112	2	0	2	0	1	0	2	0	0	0	0	
CS-113	2	0	2	0	0	0	2	0	0	0	0	
CS-114	2	0	2	0	1	0	2	0	0	0	0	
CS-115	2	0	2	0	1	0	2	0	0	0	0	
CS-116	2	0	2	0	0	0	2	0	0	0	0	
CS-117	2	0	2	0	0	0	2	0	0	0	0	
CS-118	2	0	2	0	0	0	2	0	0	0	0	
CS-119	3	1	4	0	3	0	4	0	0	0	0	
CS-120	3	1	4	0	2	0	3	0	1	0	0	{'CS8510': 1}
CS-121	2	1	3	0	1	0	2	0	1	0	0	{'CS8510': 1}
CS-122	3	0	3	0	1	0	3	0	0	0	0	
合計	102	13	113	2	57	0	105	0	8	0	0
```

警告當錯誤加可空(定稿規則包全部重跑,逐行明細在 `out/summary-strict.tsv`):

```
列	正例	邊界例	挑到	被別列蓋	反例	誤挑	殺掉	存活	編不過	沒跑	編不過代碼
CS-76	2	0	2	0	0	0	2	0	0	0	
CS-77	2	0	2	0	2	0	2	0	0	0	
CS-78	2	3	4	1	3	0	2	0	2	0	{'CS0266': 1, 'CS1061': 1}
CS-79	2	0	2	0	1	0	2	0	0	0	
CS-80	2	0	2	0	0	0	2	0	0	0	
CS-81	7	1	7	1	5	0	7	0	0	0	
CS-82	2	2	4	0	6	0	3	0	1	0	{'CS0019': 1}
CS-83	2	1	3	0	3	0	3	0	0	0	
CS-84	2	1	3	0	2	0	2	0	1	0	{'CS1503': 1}
CS-85	2	0	2	0	1	0	2	0	0	0	
CS-86	2	0	2	0	1	0	2	0	0	0	
CS-87	2	0	2	0	1	0	2	0	0	0	
CS-88	2	0	2	0	1	0	2	0	0	0	
CS-89	2	0	2	0	1	0	2	0	0	0	
CS-90	4	0	4	0	1	0	4	0	0	0	
CS-91	2	0	2	0	0	0	2	0	0	0	
CS-93	2	0	2	0	4	0	2	0	0	0	
CS-94	2	0	2	0	2	0	2	0	0	0	
CS-95	2	0	2	0	1	0	2	0	0	0	
CS-96	2	0	2	0	1	0	2	0	0	0	
CS-97	2	0	2	0	1	0	2	0	0	0	
CS-98	3	0	3	0	2	0	3	0	0	0	
CS-99	2	0	2	0	0	0	2	0	0	0	
CS-100	2	0	2	0	1	0	2	0	0	0	
CS-101	2	0	2	0	1	0	2	0	0	0	
CS-102	3	0	3	0	1	0	3	0	0	0	
CS-103	2	1	3	0	1	0	2	0	1	0	{'CS1501': 1}
CS-104	2	0	2	0	0	0	2	0	0	0	
CS-105	2	0	2	0	2	0	2	0	0	0	
CS-106	2	0	2	0	1	0	2	0	0	0	
CS-108	2	0	2	0	1	0	2	0	0	0	
CS-109	2	0	2	0	0	0	2	0	0	0	
CS-110	2	1	3	0	0	0	2	0	1	0	{'CS1929': 1}
CS-111	2	0	2	0	0	0	2	0	0	0	
CS-112	2	0	2	0	1	0	2	0	0	0	
CS-113	2	0	2	0	0	0	2	0	0	0	
CS-114	2	0	2	0	1	0	2	0	0	0	
CS-115	2	0	2	0	1	0	2	0	0	0	
CS-116	2	0	2	0	0	0	2	0	0	0	
CS-117	2	0	2	0	0	0	2	0	0	0	
CS-118	2	0	2	0	0	0	2	0	0	0	
CS-119	3	1	4	0	3	0	0	0	4	0	{'CS8629': 4}
CS-120	3	1	4	0	2	0	3	0	1	0	{'CS8510': 1}
CS-121	2	1	3	0	1	0	2	0	1	0	{'CS8510': 1}
CS-122	3	0	3	0	1	0	3	0	0	0	
合計	102	13	113	2	57	0	101	0	12	0
每個壞法耗時(治理帳相鄰兩筆的時間差,105 筆):中位數 6 秒、平均 9 秒、最短 4、最長 55
  killed: 94 筆,中位數 6 秒,最長 55 秒
  no_result: 11 筆,中位數 4 秒,最長 7 秒
```

第一階段 50 列全開的原始總表在 `out/summary-p1.txt`(含沒收的 5 列)。

## 三、每列一段

行號是探針原始碼的行號(`probe-main/src/B3/*.cs`、`probe-ef/src/Ef/Shop.cs`)。沒收的 5 列用第一階段的數字。

### CS-76 TotalDays(兄弟寫法 Days)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):沒被呼叫的成員名 `TotalDays`(`$R.TotalDays`、`$R?.TotalDays`;指派左邊、被呼叫的不收)
- 錨點:方法名
- 壞法:換成 `Days`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Durations.cs:22 正例「a 直接回傳」→ 殺掉
  - src/B3/Durations.cs:27 正例「b 括號接收者」→ 殺掉
- 收

### CS-77 TotalHours(兄弟寫法 Hours)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):沒被呼叫的成員名 `TotalHours`(`$R.TotalHours`、`$R?.TotalHours`;指派左邊、被呼叫的不收)
- 錨點:方法名
- 壞法:換成 `Hours`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 2 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Durations.cs:15 反例「方法宣告」→ 沒挑這一列
  - src/B3/Durations.cs:33 正例「a 區域變數」→ 殺掉
  - src/B3/Durations.cs:38 正例「b 條件存取」→ 殺掉
  - src/B3/Durations.cs:88 反例「被呼叫的同名方法」→ 沒挑這一列
- 收

### CS-78 TotalMinutes(兄弟寫法 Minutes)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):沒被呼叫的成員名 `TotalMinutes`(`$R.TotalMinutes`、`$R?.TotalMinutes`;指派左邊、被呼叫的不收)
- 錨點:方法名
- 壞法:換成 `Minutes`
- 硬門數字(一般設定):挑到 4 點(另 1 點被別列蓋或不挑),反例 3 個、誤挑 0;殺掉 2、存活 0、編不過 2
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 2
  - src/B3/Durations.cs:14 反例「宣告」→ 沒挑這一列
  - src/B3/Durations.cs:43 正例「a 比較裡」→ 殺掉
  - src/B3/Durations.cs:48 正例「b 轉型加乘法」→ 殺掉
  - src/B3/Durations.cs:73 邊界例「樣式比對帶小數常數」→ 編不過(CS0266)
  - src/B3/Durations.cs:78 邊界例「字串內插洞」→ 挑到 (沒挑)(這一列沒輪到)
  - src/B3/Durations.cs:83 邊界例「自訂型別的同名屬性」→ 編不過(CS1061)
  - src/B3/Durations.cs:93 反例「物件初始化器」→ 沒挑這一列
  - src/B3/Durations.cs:94 反例「指派左邊」→ 沒挑這一列
- 收

### CS-79 TotalSeconds(兄弟寫法 Seconds)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):沒被呼叫的成員名 `TotalSeconds`(`$R.TotalSeconds`、`$R?.TotalSeconds`;指派左邊、被呼叫的不收)
- 錨點:方法名
- 壞法:換成 `Seconds`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Durations.cs:53 正例「a 轉型」→ 殺掉
  - src/B3/Durations.cs:58 正例「b 後面接呼叫」→ 殺掉
  - src/B3/Durations.cs:100 反例「本來就是 Seconds」→ 沒挑這一列
- 收

### CS-80 TotalMilliseconds(兄弟寫法 Milliseconds)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):沒被呼叫的成員名 `TotalMilliseconds`(`$R.TotalMilliseconds`、`$R?.TotalMilliseconds`;指派左邊、被呼叫的不收)
- 錨點:方法名
- 壞法:換成 `Milliseconds`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Durations.cs:63 正例「a 直接回傳」→ 殺掉
  - src/B3/Durations.cs:68 正例「b 比較裡」→ 殺掉
- 收

### CS-81 條件裡沒有 ! 的識別字、成員存取或呼叫加上邏輯否定(論文表 1 UOI 的 b → !b)

- 類別與規則檔:UOI,`rules-choice/uoi.yml`
- 規則(命中):if/while/do-while 條件、`? :` 的條件、`&&`/`\|\|` 運算元位置上的簡單識別字、成員存取或呼叫(本來就帶 `!` 的由 CS-9 收,這裡不中)
- 錨點:運算元起始
- 壞法:換成 `!$X`
- 硬門數字(一般設定):挑到 7 點(另 1 點被別列蓋或不挑),反例 5 個、誤挑 0;殺掉 7、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 7、存活 0、編不過 0
  - src/B3/Conditions.cs:21 正例「a if 識別字」→ 殺掉
  - src/B3/Conditions.cs:27 正例「b if 成員存取」→ 殺掉
  - src/B3/Conditions.cs:33 正例「c if 呼叫」→ 殺掉
  - src/B3/Conditions.cs:39 正例「d 三元條件」→ 殺掉
  - src/B3/Conditions.cs:44 正例「e && 運算元」→ 挑到 CS-7(這一列沒輪到)
  - src/B3/Conditions.cs:50 正例「f while 呼叫」→ 殺掉
  - src/B3/Conditions.cs:59 正例「g out 變數」→ 殺掉
  - src/B3/Conditions.cs:68 邊界例「同一行有兄弟寫法列」→ 殺掉
  - src/B3/Conditions.cs:74 反例「本來就有 !」→ 沒挑這一列
  - src/B3/Conditions.cs:80 反例「比較」→ 沒挑這一列
  - src/B3/Conditions.cs:86 反例「is 樣式」→ 沒挑這一列
  - src/B3/Conditions.cs:92 反例「不是條件」→ 沒挑這一列
  - src/B3/Conditions.cs:98 反例「記錄等級守衛」→ 沒挑這一列
- 收

### CS-82 複合指派 +=(壞法:換成 -=)

- 類別與規則檔:AOR,`rules-choice/aor.yml`
- 規則(命中):`$A += $B`(`for` 更新式、右邊是 lambda、匿名方法、`new …`、名字像事件處理器的不收)
- 錨點:運算子;型別前提:運算元是字串
- 壞法:換成 `$A - $B`
- 硬門數字(一般設定):挑到 4 點(另 0 點被別列蓋或不挑),反例 6 個、誤挑 0;殺掉 3、存活 0、編不過 1
- 硬門數字(警告當錯誤加可空):殺掉 3、存活 0、編不過 1
  - src/B3/Ledger.cs:22 正例「a 屬性」→ 殺掉
  - src/B3/Ledger.cs:27 正例「b 右邊是乘法」→ 殺掉
  - src/B3/Ledger.cs:43 邊界例「字串變數」→ 編不過(CS0019)
  - src/B3/Ledger.cs:48 反例「字串字面值」→ 沒挑這一列
  - src/B3/Ledger.cs:53 反例「內插字串」→ 沒挑這一列
  - src/B3/Ledger.cs:58 反例「事件訂閱」→ 沒挑這一列
  - src/B3/Ledger.cs:68 反例「lambda」→ 沒挑這一列
  - src/B3/Ledger.cs:73 邊界例「委派組合」→ 殺掉
  - src/B3/Ledger.cs:84 反例「for 更新式」→ 沒挑這一列
  - src/B3/Ledger.cs:164 反例「左邊名字像事件、右邊是方法群組」→ 沒挑這一列
- 收

### CS-83 複合指派 -=(壞法:換成 +=)

- 類別與規則檔:AOR,`rules-choice/aor.yml`
- 規則(命中):`$A -= $B`(排除同 CS-82)
- 錨點:運算子;型別前提:運算元是字串
- 壞法:換成 `$A + $B`
- 硬門數字(一般設定):挑到 3 點(另 0 點被別列蓋或不挑),反例 3 個、誤挑 0;殺掉 3、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 3、存活 0、編不過 0
  - src/B3/Ledger.cs:32 正例「a 屬性」→ 殺掉
  - src/B3/Ledger.cs:38 正例「b 沒大括號的迴圈本體」→ 殺掉
  - src/B3/Ledger.cs:63 反例「事件退訂」→ 沒挑這一列
  - src/B3/Ledger.cs:78 邊界例「委派移除」→ 殺掉
  - src/B3/Ledger.cs:85 反例「for 更新式」→ 沒挑這一列
  - src/B3/Ledger.cs:169 反例「左邊名字像事件、右邊是方法群組」→ 沒挑這一列
- 收

### CS-84 Math.Round($A, $B) 沒寫捨入模式(壞法:補 MidpointRounding.AwayFromZero)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):`Math.Round($A, $B)`沒寫捨入模式(第二個引數本身是 `MidpointRounding.…` 的不收)
- 錨點:運算元起始
- 壞法:換成 `Math.Round($A, $B, MidpointRounding.AwayFromZero)`
- 硬門數字(一般設定):挑到 3 點(另 0 點被別列蓋或不挑),反例 2 個、誤挑 0;殺掉 2、存活 0、編不過 1
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 1
  - src/B3/Rounding.cs:7 正例「a double」→ 殺掉
  - src/B3/Rounding.cs:12 正例「b decimal 運算式」→ 殺掉
  - src/B3/Rounding.cs:47 反例「第二個引數是模式」→ 沒挑這一列
  - src/B3/Rounding.cs:52 反例「已經寫模式」→ 沒挑這一列
  - src/B3/Rounding.cs:72 邊界例「第二個引數是模式變數」→ 編不過(CS1503)
- 收

### CS-85 Math.Round($A) 沒寫捨入模式(壞法:補 MidpointRounding.AwayFromZero)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):`Math.Round($A)`沒寫捨入模式(第二個引數本身是 `MidpointRounding.…` 的不收)
- 錨點:運算元起始
- 壞法:換成 `Math.Round($A, MidpointRounding.AwayFromZero)`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Rounding.cs:17 正例「a double」→ 殺掉
  - src/B3/Rounding.cs:22 正例「b decimal」→ 殺掉
  - src/B3/Rounding.cs:57 反例「兩個引數」→ 沒挑這一列
- 收

### CS-86 decimal.Round($A, $B) 沒寫捨入模式(壞法:補 MidpointRounding.AwayFromZero)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):`decimal.Round($A, $B)`(`Decimal.Round` 同)沒寫捨入模式(第二個引數本身是 `MidpointRounding.…` 的不收)
- 錨點:運算元起始
- 壞法:換成 `decimal.Round($A, $B, MidpointRounding.AwayFromZero)`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Rounding.cs:27 正例「a 小寫型別名」→ 殺掉
  - src/B3/Rounding.cs:32 正例「b 大寫型別名」→ 殺掉
  - src/B3/Rounding.cs:62 反例「第二個引數是模式」→ 沒挑這一列
- 收

### CS-87 decimal.Round($A) 沒寫捨入模式(壞法:補 MidpointRounding.AwayFromZero)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):`decimal.Round($A)`(`Decimal.Round` 同)沒寫捨入模式(第二個引數本身是 `MidpointRounding.…` 的不收)
- 錨點:運算元起始
- 壞法:換成 `decimal.Round($A, MidpointRounding.AwayFromZero)`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Rounding.cs:37 正例「a 直接回傳」→ 殺掉
  - src/B3/Rounding.cs:42 正例「b 轉型裡」→ 殺掉
  - src/B3/Rounding.cs:67 反例「三個引數」→ 沒挑這一列
- 收

### CS-88 StringComparer.Ordinal(兄弟寫法 OrdinalIgnoreCase)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):成員存取 `StringComparer.Ordinal` 的成員名
- 錨點:方法名
- 壞法:換成 `OrdinalIgnoreCase`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Texts.cs:9 正例「a 字典建構」→ 殺掉
  - src/B3/Texts.cs:16 正例「b 集合建構」→ 殺掉
  - src/B3/Texts.cs:34 反例「是 StringComparison」→ 沒挑這一列
- 收

### CS-89 StringComparer.OrdinalIgnoreCase(兄弟寫法 Ordinal)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):成員存取 `StringComparer.OrdinalIgnoreCase` 的成員名
- 錨點:方法名
- 壞法:換成 `Ordinal`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Texts.cs:22 正例「a 集合建構」→ 殺掉
  - src/B3/Texts.cs:28 正例「b 排序比較器」→ 殺掉
  - src/B3/Texts.cs:39 反例「是 StringComparison」→ 沒挑這一列
- 收

### CS-90 ThenBy(兄弟寫法 ThenByDescending、OrderBy)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `ThenBy`(`$R.ThenBy(…)`、`$R?.ThenBy(…)`)
- 錨點:方法名
- 壞法:換成 `ThenByDescending`、`OrderBy`
- 硬門數字(一般設定):挑到 4 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 4、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 4、存活 0、編不過 0
  - src/B3/Queries.cs:16 正例「a 鏈中換行」→ 殺掉
  - src/B3/Queries.cs:23 正例「b 變數接收者」→ 殺掉
  - src/B3/Queries.cs:30 正例「c 後面還有鏈」→ 殺掉
  - src/B3/Queries.cs:36 正例「d 字串鍵」→ 殺掉
  - src/B3/Queries.cs:56 反例「只有主排序」→ 沒挑這一列
- 收

### CS-91 ThenByDescending(兄弟寫法 ThenBy)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `ThenByDescending`(`$R.ThenByDescending(…)`、`$R?.ThenByDescending(…)`)
- 錨點:方法名
- 壞法:換成 `ThenBy`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:44 正例「a 鏈中換行」→ 殺掉
  - src/B3/Queries.cs:51 正例「b 變數接收者」→ 殺掉
- 收

### CS-92 ThenBy(壞法:拿掉呼叫,同分的列順序不固定)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):`$A.ThenBy(…)`
- 錨點:整個呼叫
- 壞法:拿掉整個呼叫(留接收者)
- 硬門數字(第一階段,一般設定):挑到 4 點,殺掉 4、存活 0、編不過 0
  - src/B3/Queries.cs:16 正例「a 鏈中換行」→ 挑到 CS-92,殺掉
  - src/B3/Queries.cs:23 正例「b 變數接收者」→ 挑到 CS-92,殺掉
  - src/B3/Queries.cs:30 正例「c 後面還有鏈」→ 挑到 CS-92,殺掉
  - src/B3/Queries.cs:36 正例「d 字串鍵」→ 挑到 CS-92,殺掉
- **不收:跟 CS-90 命中同一個錨點(`ThenBy` 這個名字)。第一階段實跑時它永遠先被挑(4 行全是它、全殺),CS-90 的換方向反而永遠挑不到;而且拿掉 `ThenBy` 要同分資料才殺得掉,跟換方向是同一批測試。兩者只能留一個,留換方向。**

### CS-93 JsonIgnoreCondition.WhenWritingNull(兄弟寫法 WhenWritingDefault)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):成員存取 `JsonIgnoreCondition.WhenWritingNull` 的成員名(寫在屬性 `[JsonIgnore(Condition = …)]` 引數裡的不收)
- 錨點:方法名
- 壞法:換成 `WhenWritingDefault`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 4 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Json.cs:11 反例「屬性引數、參考型別(等價)」→ 沒挑這一列
  - src/B3/Json.cs:17 反例「屬性引數、可空值型別(等價)」→ 沒挑這一列
  - src/B3/Json.cs:20 反例「別的成員」→ 沒挑這一列
  - src/B3/Json.cs:30 正例「b 選項初始化器」→ 殺掉
  - src/B3/Json.cs:43 反例「別的型別的同名成員」→ 沒挑這一列
  - src/B3/Json.cs:54 正例「a 指派右邊」→ 殺掉
- 收

### CS-94 JsonIgnoreCondition.WhenWritingDefault(兄弟寫法 WhenWritingNull)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):成員存取 `JsonIgnoreCondition.WhenWritingDefault` 的成員名(寫在屬性 `[JsonIgnore(Condition = …)]` 引數裡的不收)
- 錨點:方法名
- 壞法:換成 `WhenWritingNull`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 2 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Json.cs:14 反例「屬性引數、值型別(執行期例外)」→ 沒挑這一列
  - src/B3/Json.cs:37 正例「b 指派右邊」→ 殺掉
  - src/B3/Json.cs:48 反例「別的型別的同名成員」→ 沒挑這一列
  - src/B3/Json.cs:60 正例「a 選項初始化器」→ 殺掉
- 收

### CS-95 StringSplitOptions.RemoveEmptyEntries(兄弟寫法 None)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):成員存取 `StringSplitOptions.RemoveEmptyEntries` 的成員名
- 錨點:方法名
- 壞法:換成 `None`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Texts.cs:44 正例「a 單一選項」→ 殺掉
  - src/B3/Texts.cs:49 正例「b 旗標組合」→ 殺掉
  - src/B3/Texts.cs:69 反例「別的成員」→ 沒挑這一列
- 收

### CS-96 StringSplitOptions.None(兄弟寫法 RemoveEmptyEntries)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):成員存取 `StringSplitOptions.None` 的成員名
- 錨點:方法名
- 壞法:換成 `RemoveEmptyEntries`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Texts.cs:54 正例「a 字元分隔」→ 殺掉
  - src/B3/Texts.cs:59 正例「b 帶上限」→ 殺掉
  - src/B3/Texts.cs:64 反例「別的型別的 None」→ 沒挑這一列
- 收

### CS-97 Truncate(兄弟寫法 Floor)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `Truncate`(`$R.Truncate(…)`;`Math.Truncate`、`decimal.Truncate` 都算)
- 錨點:方法名
- 壞法:換成 `Floor`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Rounding.cs:77 正例「a decimal」→ 殺掉
  - src/B3/Rounding.cs:82 正例「b Math」→ 殺掉
  - src/B3/Rounding.cs:87 反例「本來就是 Floor」→ 沒挑這一列
- 收

### CS-98 Last(兄弟寫法 First)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `Last`(`$R.Last(…)`、`$R?.Last(…)`)
- 錨點:方法名
- 壞法:換成 `First`
- 硬門數字(一般設定):挑到 3 點(另 0 點被別列蓋或不挑),反例 2 個、誤挑 0;殺掉 3、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 3、存活 0、編不過 0
  - src/B3/Queries.cs:61 正例「a 不帶條件」→ 殺掉
  - src/B3/Queries.cs:66 正例「b 帶條件」→ 殺掉
  - src/B3/Queries.cs:71 正例「c 字串」→ 殺掉
  - src/B3/Queries.cs:86 反例「本來就是 First」→ 沒挑這一列
  - src/B3/Queries.cs:91 反例「索引寫法」→ 沒挑這一列
- 收

### CS-99 LastOrDefault(兄弟寫法 FirstOrDefault)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `LastOrDefault`(`$R.LastOrDefault(…)`、`$R?.LastOrDefault(…)`)
- 錨點:方法名
- 壞法:換成 `FirstOrDefault`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:76 正例「a 不帶條件」→ 殺掉
  - src/B3/Queries.cs:81 正例「b 帶條件」→ 殺掉
- 收

### CS-100 LastAsync(兄弟寫法 FirstAsync)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `LastAsync`(`$R.LastAsync(…)`、`$R?.LastAsync(…)`)
- 錨點:方法名
- 壞法:換成 `FirstAsync`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/Ef/Shop.cs:26 正例「a 不帶條件」→ 殺掉
  - src/Ef/Shop.cs:32 正例「b 帶條件」→ 殺掉
  - src/Ef/Shop.cs:49 反例「本來就是 FirstAsync」→ 沒挑這一列
- 收

### CS-101 LastOrDefaultAsync(兄弟寫法 FirstOrDefaultAsync)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `LastOrDefaultAsync`(`$R.LastOrDefaultAsync(…)`、`$R?.LastOrDefaultAsync(…)`)
- 錨點:方法名
- 壞法:換成 `FirstOrDefaultAsync`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/Ef/Shop.cs:38 正例「a 不帶條件」→ 殺掉
  - src/Ef/Shop.cs:44 正例「b 帶條件」→ 殺掉
  - src/Ef/Shop.cs:54 反例「本來就是 FirstOrDefaultAsync」→ 沒挑這一列
- 收

### CS-102 UtcDateTime(兄弟寫法 DateTime)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):沒被呼叫的成員名 `UtcDateTime`(`$R.UtcDateTime`、`$R?.UtcDateTime`;指派左邊不收)
- 錨點:方法名
- 壞法:換成 `DateTime`
- 硬門數字(一般設定):挑到 3 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 3、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 3、存活 0、編不過 0
  - src/B3/Durations.cs:105 正例「a 成員鏈」→ 殺掉
  - src/B3/Durations.cs:110 正例「b 條件存取」→ 殺掉
  - src/B3/Durations.cs:115 正例「c 比較裡」→ 殺掉
  - src/B3/Durations.cs:120 反例「本來就是 DateTime」→ 沒挑這一列
- 收

### CS-103 Sum(兄弟寫法 Max)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `Sum`(`$R.Sum(…)`、`$R?.Sum(…)`)
- 錨點:方法名
- 壞法:換成 `Max`
- 硬門數字(一般設定):挑到 3 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 1
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 1
  - src/B3/Queries.cs:96 正例「a 帶選擇器」→ 殺掉
  - src/B3/Queries.cs:101 正例「b 不帶引數」→ 殺掉
  - src/B3/Queries.cs:106 邊界例「自訂型別的同名方法」→ 編不過(CS1501)
  - src/B3/Queries.cs:121 反例「是 Count」→ 沒挑這一列
- 收

### CS-104 Average(兄弟寫法 Min)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `Average`(`$R.Average(…)`、`$R?.Average(…)`)
- 錨點:方法名
- 壞法:換成 `Min`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:111 正例「a 帶選擇器」→ 殺掉
  - src/B3/Queries.cs:116 正例「b 不帶引數」→ 殺掉
- 收

### CS-105 Distinct(壞法:拿掉呼叫,重複的留著)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):`$A.Distinct()`(不帶引數)
- 錨點:整個呼叫
- 壞法:拿掉整個呼叫(留接收者)
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 2 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:126 正例「a 鏈中」→ 殺掉
  - src/B3/Queries.cs:131 正例「b 變數接收者」→ 殺掉
  - src/B3/Queries.cs:137 反例「帶比較器」→ 沒挑這一列
  - src/B3/Queries.cs:142 反例「單獨一句」→ 沒挑這一列
- 收

### CS-106 DefaultIfEmpty(壞法:拿掉呼叫,左連接變內連接)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):`$A.DefaultIfEmpty()`(不帶引數)
- 錨點:整個呼叫
- 壞法:拿掉整個呼叫(留接收者)
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:149 正例「a 查詢語法左連接」→ 殺掉
  - src/B3/Queries.cs:156 正例「b 方法語法」→ 殺掉
  - src/B3/Queries.cs:162 反例「帶預設值」→ 沒挑這一列
- 收

### CS-107 Take 的筆數(壞法:加 1)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):`$R.Take(…)` 唯一的引數,而且是識別字、整數字面值、成員存取、呼叫或索引(範圍 `1..3`、其他運算式不收)
- 錨點:運算元起始
- 壞法:換成 `$X + 1`
- 硬門數字(第一階段,一般設定):挑到 2 點,殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:167 邊界例「同一行有 Take 方法名的列」→ 挑到 CS-26
  - src/B3/Queries.cs:173 正例「a 引數另起一行」→ 挑到 CS-107,殺掉
  - src/B3/Queries.cs:180 正例「b 字面值另起一行」→ 挑到 CS-107,殺掉
  - src/B3/Queries.cs:186 反例「範圍」→ 挑到 CS-26
- **不收:`Take($N)` 那一行一定同時命中既有 CS-26(`Take` 換 `Skip`,錨點在方法名、位置在引數之前),引擎一行只挑一個、永遠先挑 CS-26。探針裡寫在同一行的形狀挑到的是 CS-26,只有把引數硬換到下一行的 2 個形狀才挑得到(都殺掉);eShop 3 個 `Take(` 全是同一行、全被蓋。收了等於死列。**

### CS-108 TrimStart(兄弟寫法 TrimEnd)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `TrimStart`(`$R.TrimStart(…)`、`$R?.TrimStart(…)`)
- 錨點:方法名
- 壞法:換成 `TrimEnd`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Texts.cs:74 正例「a 帶字元」→ 殺掉
  - src/B3/Texts.cs:79 正例「b 不帶引數」→ 殺掉
  - src/B3/Texts.cs:94 反例「是 Trim」→ 沒挑這一列
- 收

### CS-109 TrimEnd(兄弟寫法 TrimStart)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `TrimEnd`(`$R.TrimEnd(…)`、`$R?.TrimEnd(…)`)
- 錨點:方法名
- 壞法:換成 `TrimStart`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Texts.cs:84 正例「a 帶字元」→ 殺掉
  - src/B3/Texts.cs:89 正例「b 條件存取」→ 殺掉
- 收

### CS-110 IndexOf(兄弟寫法 LastIndexOf)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `IndexOf`(`$R.IndexOf(…)`、`$R?.IndexOf(…)`)
- 錨點:方法名
- 壞法:換成 `LastIndexOf`
- 硬門數字(一般設定):挑到 3 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 1
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 1
  - src/B3/Texts.cs:99 正例「a 字串」→ 殺掉
  - src/B3/Texts.cs:104 正例「b List」→ 殺掉
  - src/B3/Texts.cs:109 邊界例「IList 介面」→ 編不過(CS1929)
- 收

### CS-111 LastIndexOf(兄弟寫法 IndexOf)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `LastIndexOf`(`$R.LastIndexOf(…)`、`$R?.LastIndexOf(…)`)
- 錨點:方法名
- 壞法:換成 `IndexOf`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Texts.cs:114 正例「a 字串」→ 殺掉
  - src/B3/Texts.cs:120 正例「b 靜態 Array」→ 殺掉
- 收

### CS-112 PadLeft(兄弟寫法 PadRight)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `PadLeft`(`$R.PadLeft(…)`、`$R?.PadLeft(…)`)
- 錨點:方法名
- 壞法:換成 `PadRight`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Texts.cs:125 正例「a 補零」→ 殺掉
  - src/B3/Texts.cs:130 正例「b 補空白」→ 殺掉
  - src/B3/Texts.cs:145 反例「沒有補字元」→ 沒挑這一列
- 收

### CS-113 PadRight(兄弟寫法 PadLeft)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `PadRight`(`$R.PadRight(…)`、`$R?.PadRight(…)`)
- 錨點:方法名
- 壞法:換成 `PadLeft`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Texts.cs:135 正例「a 補空白」→ 殺掉
  - src/B3/Texts.cs:140 正例「b 補字元」→ 殺掉
- 收

### CS-114 Except(兄弟寫法 Intersect)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `Except`(`$R.Except(…)`、`$R?.Except(…)`)
- 錨點:方法名
- 壞法:換成 `Intersect`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:191 正例「a 清單」→ 殺掉
  - src/B3/Queries.cs:196 正例「b 帶比較器」→ 殺掉
  - src/B3/Queries.cs:202 反例「本來就是 Intersect」→ 沒挑這一列
- 收

### CS-115 TakeWhile(兄弟寫法 SkipWhile)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `TakeWhile`(`$R.TakeWhile(…)`、`$R?.TakeWhile(…)`)
- 錨點:方法名
- 壞法:換成 `SkipWhile`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:207 正例「a lambda」→ 殺掉
  - src/B3/Queries.cs:212 正例「b 方法群組」→ 殺掉
  - src/B3/Queries.cs:248 反例「是 Where」→ 沒挑這一列
- 收

### CS-116 SkipWhile(兄弟寫法 TakeWhile)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `SkipWhile`(`$R.SkipWhile(…)`、`$R?.SkipWhile(…)`)
- 錨點:方法名
- 壞法:換成 `TakeWhile`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:217 正例「a lambda」→ 殺掉
  - src/B3/Queries.cs:222 正例「b 方法群組」→ 殺掉
- 收

### CS-117 MaxBy(兄弟寫法 MinBy)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `MaxBy`(`$R.MaxBy(…)`、`$R?.MaxBy(…)`)
- 錨點:方法名
- 壞法:換成 `MinBy`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:227 正例「a 直接回傳」→ 殺掉
  - src/B3/Queries.cs:232 正例「b 存變數」→ 殺掉
- 收

### CS-118 MinBy(兄弟寫法 MaxBy)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `MinBy`(`$R.MinBy(…)`、`$R?.MinBy(…)`)
- 錨點:方法名
- 壞法:換成 `MaxBy`
- 硬門數字(一般設定):挑到 2 點(另 0 點被別列蓋或不挑),反例 0 個、誤挑 0;殺掉 2、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 0
  - src/B3/Queries.cs:238 正例「a 直接回傳」→ 殺掉
  - src/B3/Queries.cs:243 正例「b 後面接條件存取」→ 殺掉
- 收

### CS-119 GetValueOrDefault()(壞法:換成 .Value)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):`$A.GetValueOrDefault()`(不帶引數;`$A?.…` 與帶預設值、帶鍵的不收)
- 錨點:運算元起始
- 壞法:換成 `$A.Value`
- 硬門數字(一般設定):挑到 4 點(另 0 點被別列蓋或不挑),反例 3 個、誤挑 0;殺掉 4、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 0、存活 0、編不過 4
  - src/B3/Nullables.cs:14 正例「a 參數」→ 殺掉;嚴格變體:編不過(CS8629)
  - src/B3/Nullables.cs:19 正例「b 成員接收者」→ 殺掉;嚴格變體:編不過(CS8629)
  - src/B3/Nullables.cs:24 正例「c bool」→ 殺掉;嚴格變體:編不過(CS8629)
  - src/B3/Nullables.cs:29 邊界例「條件存取鏈裡」→ 殺掉;嚴格變體:編不過(CS8629)
  - src/B3/Nullables.cs:34 反例「帶預設值」→ 沒挑這一列
  - src/B3/Nullables.cs:39 反例「字典帶鍵」→ 沒挑這一列
  - src/B3/Nullables.cs:44 反例「用 ??」→ 沒挑這一列
- 收

### CS-120 EntityState.Modified(兄弟寫法 Unchanged)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):成員存取 `EntityState.Modified` 的成員名
- 錨點:方法名
- 壞法:換成 `Unchanged`
- 硬門數字(一般設定):挑到 4 點(另 0 點被別列蓋或不挑),反例 2 個、誤挑 0;殺掉 3、存活 0、編不過 1
- 硬門數字(警告當錯誤加可空):殺掉 3、存活 0、編不過 1
  - src/Ef/Shop.cs:59 正例「a 指派右邊」→ 殺掉
  - src/Ef/Shop.cs:66 正例「b 完整命名空間」→ 殺掉
  - src/Ef/Shop.cs:72 正例「c 比較裡」→ 殺掉
  - src/Ef/Shop.cs:91 邊界例「switch 分支樣式」→ 編不過(CS8510)
  - src/Ef/Shop.cs:99 反例「別的成員」→ 沒挑這一列
  - src/Ef/Shop.cs:104 反例「別的型別的同名成員」→ 沒挑這一列
- 收

### CS-121 EntityState.Unchanged(兄弟寫法 Modified)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):成員存取 `EntityState.Unchanged` 的成員名
- 錨點:方法名
- 壞法:換成 `Modified`
- 硬門數字(一般設定):挑到 3 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 2、存活 0、編不過 1
- 硬門數字(警告當錯誤加可空):殺掉 2、存活 0、編不過 1
  - src/Ef/Shop.cs:77 正例「a 指派右邊」→ 殺掉
  - src/Ef/Shop.cs:84 正例「b 比較裡」→ 殺掉
  - src/Ef/Shop.cs:92 邊界例「switch 分支樣式」→ 編不過(CS8510)
  - src/Ef/Shop.cs:109 反例「別的型別的同名成員」→ 沒挑這一列
- 收

### CS-122 AddMonths(兄弟寫法 AddDays)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `AddMonths`(`$R.AddMonths(…)`、`$R?.AddMonths(…)`)
- 錨點:方法名
- 壞法:換成 `AddDays`
- 硬門數字(一般設定):挑到 3 點(另 0 點被別列蓋或不挑),反例 1 個、誤挑 0;殺掉 3、存活 0、編不過 0
- 硬門數字(警告當錯誤加可空):殺掉 3、存活 0、編不過 0
  - src/B3/Durations.cs:125 正例「a DateTime」→ 殺掉
  - src/B3/Durations.cs:130 正例「b DateTimeOffset 變數引數」→ 殺掉
  - src/B3/Durations.cs:135 正例「c DateOnly」→ 殺掉
  - src/B3/Durations.cs:140 反例「本來就是 AddDays」→ 沒挑這一列
- 收

### CS-123 Contains(兄弟寫法 StartsWith;只收帶 StringComparison 的)

- 類別與規則檔:API,`rules-choice/api.yml`
- 規則(命中):被呼叫的成員名 `Contains`,而且引數裡帶 `StringComparison.…`(`$R.Contains($X, StringComparison.…)`;看得出接收者是字串的才收,集合的 `Contains` 沒有 `StartsWith`)
- 錨點:方法名
- 壞法:換成 `StartsWith`
- 硬門數字(第一階段,一般設定):挑到 7 點,殺掉 3、存活 0、編不過 4
  - src/B3/Texts.cs:150 正例「a 字串」→ 挑到 CS-123,殺掉
  - src/B3/Texts.cs:155 正例「b 字串帶比較方式」→ 挑到 CS-123,殺掉
  - src/B3/Texts.cs:160 正例「c 字元」→ 挑到 CS-123,殺掉
  - src/B3/Texts.cs:165 邊界例「List」→ 挑到 CS-123,編不過(CS1929)
  - src/B3/Texts.cs:170 邊界例「HashSet」→ 挑到 CS-123,編不過(CS1929)
  - src/B3/Texts.cs:175 邊界例「陣列」→ 挑到 CS-123,編不過(CS1929)
  - src/B3/Texts.cs:180 邊界例「字典的鍵」→ 挑到 CS-123,編不過(CS1929)
  - src/B3/Texts.cs:185 反例「本來就是 StartsWith」→ 挑到 CS-33
- **不收:集合的 `Contains` 沒有 `StartsWith`。第一階段實跑 7 個形狀:3 個字串的殺掉、4 個集合的編不過(CS1929),編不過比例 57%;eShop 27 個命中只有 3 個是字串。收窄到「帶 `StringComparison` 引數」能保證是字串,但那一行一定同時有 CS-41/42 的比較方式,只會互相蓋。**

### CS-124 後置遞增 ++(壞法:換成 --)

- 類別與規則檔:UOI,`rules-choice/uoi.yml`
- 規則(命中):`$A++`(`for` 更新式不收)
- 錨點:運算元起始
- 壞法:換成 `$A--`
- 硬門數字(第一階段,一般設定):挑到 6 點,殺掉 3、存活 0、編不過 3
  - src/B3/Ledger.cs:91 正例「a 接在左大括號後面」→ 挑到 CS-124,殺掉
  - src/B3/Ledger.cs:98 正例「b 接在分號後面」→ 挑到 CS-124,殺掉
  - src/B3/Ledger.cs:105 邊界例「接在右大括號後面」→ 挑到 CS-124,編不過(CS0201)
  - src/B3/Ledger.cs:112 邊界例「接在註解後面」→ 挑到 CS-124,編不過(CS0201)
  - src/B3/Ledger.cs:119 邊界例「沒大括號的 if 本體」→ 挑到 CS-124,編不過(CS0201)
  - src/B3/Ledger.cs:125 正例「c 運算式裡」→ 挑到 CS-124,殺掉
  - src/B3/Ledger.cs:151 反例「for 更新式」→ 挑到 CS-2
  - src/B3/Ledger.cs:158 反例「前置寫法」→ 挑到 (沒挑)
- **不收:引擎套「運算元起始」樣板時,節點前一個字元不是 `( [ { , ;` 這類就自動加括號,`x++;` 接在 `}`、註解或沒大括號的 `if (…)` 後面時會變成 `(x--);`,不是合法陳述(CS0201)。第一階段 `++`、`--` 兩列合計 9 個形狀 4 個編不過。語法樹工具也不接受把 `++` 記號當節點種類來命中。要等引擎能只換運算子記號。**

### CS-125 後置遞減 --(壞法:換成 ++)

- 類別與規則檔:UOI,`rules-choice/uoi.yml`
- 規則(命中):`$A--`(`for` 更新式不收)
- 錨點:運算元起始
- 壞法:換成 `$A++`
- 硬門數字(第一階段,一般設定):挑到 3 點,殺掉 2、存活 0、編不過 1
  - src/B3/Ledger.cs:130 正例「a 接在左大括號後面」→ 挑到 CS-125,殺掉
  - src/B3/Ledger.cs:137 正例「b 接在分號後面」→ 挑到 CS-125,殺掉
  - src/B3/Ledger.cs:144 邊界例「接在註解後面」→ 挑到 CS-125,編不過(CS0201)
  - src/B3/Ledger.cs:152 反例「for 更新式」→ 挑到 CS-1
- **不收:同 CS-124。**


## 四、編不過的形狀清單

定稿規則包、一般設定(8 個):

| 列 | 形狀 | 錯誤碼 | 說明 |
|---|---|---|---|
| CS-78 | `t.TotalMinutes is > 45.5`(樣式比對帶小數常數) | CS0266 | `Minutes` 是整數,小數常數比不了 |
| CS-78 | 自訂型別的 `r.TotalMinutes`(沒有 `Minutes` 成員) | CS1061 | 只看名字、沒有型別資訊 |
| CS-82 | `Log += s`(左邊是字串變數,右邊看不出是字串) | CS0019 | 字串沒有 `-=`;字面看得出是字串的已排除 |
| CS-84 | `Math.Round(x, mode)`(第二個引數是捨入模式的變數) | CS1503 | 補上第三個引數後多載對不上 |
| CS-103 | 自訂型別的 `c.Sum(1, 2)` | CS1501 | 自訂的 `Max` 引數個數不同 |
| CS-110 | `IList<int>.IndexOf` | CS1929 | 介面沒有 `LastIndexOf` |
| CS-120 | switch 運算式分支樣式上的 `EntityState.Modified` | CS8510 | 換完跟另一個分支重複,後面的分支被吃掉 |
| CS-121 | 同上,`EntityState.Unchanged` | CS8510 | 同上 |

警告當錯誤加可空另外多 4 個:

| 列 | 形狀 | 錯誤碼 | 說明 |
|---|---|---|---|
| CS-119 | `x.GetValueOrDefault()` 換 `x.Value`(4 個形狀全部) | CS8629 | 可空值型別可能是 null 的警告變成錯誤;在這種專案這一列等於不存在 |

第一階段另有、撤列後不再出現的 8 個:`CS-123`(集合的 `Contains` 換 `StartsWith`,CS1929)4 個、`CS-124`/`CS-125`(`(x--);`,CS0201)4 個。

引擎對編不過的處理正常:記成「跑不出結果:壞法編不過」並附編譯錯誤行,不算殺掉也不算存活,每個約 4 秒。

## 五、誤挑與存活

- 誤挑:反例行 57 個(第一階段 56 個),被這批的列挑到 0 個。
- 存活(只在第一階段,2 個,都在 `CS-93`):`[JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]` 標在 `string?` 與 `int?` 屬性上,換成 `WhenWritingDefault` 行為一樣(這兩種型別的預設值就是 null),是等價壞法。反方向 `CS-94` 標在 `int` 屬性上換成 `WhenWritingNull` 則是執行期丟 `InvalidOperationException`(手動驗過),雖然殺得掉但殺的理由跟業務無關。處置:`CS-93`、`CS-94` 都收窄成不挑屬性標註的引數,只挑 `JsonSerializerOptions.DefaultIgnoreCondition` 這類設定值;第二階段重跑 4 行全殺。
- 定稿規則包的存活:0。
- 規則沒擋掉、但實跑沒出事的形狀(留意用):`_hooks += audit`(委派變數,名字看不出是事件)仍被 `CS-82` 挑,編得過、測試殺掉;`CS-82` 的 6 個反例行(事件訂閱、`for` 更新式、字面看得出是字串的等)都沒被挑。

## 六、引擎與規則語言的限制(這次撞到的)

1. **一行只挑一個、同一個錨點位置先到先得**:`CS-92`(拿掉 `ThenBy`)跟 `CS-90`(換方向)同錨點,只能留一個;`CS-107`(`Take` 的引數)永遠輸給同一行的 `CS-26`。這不是規則寫得不好,是這種「同一個呼叫上的第二種壞法」在目前引擎下放不進來。
2. **運算子記號表不認複合指派**:`_CHOICE_OP_RE` 只認 `+ - * / %` 與比較、邏輯運算子,沒有 `+=`。`CS-82`、`CS-83` 是借它「在兩個運算元中間找到 `+` 或 `-` 那一個字元就換」的行為做到的(候選欄寫 `$A - $B`,實際效果是 `+=` 變 `-=`),實跑正確,但型錄候選欄讀起來不直覺。
3. **整個節點換樣板會自動加括號**:節點前一個字元不是 `( [ { , ;` 等就包一層括號。對運算式沒問題,對 `x++;` 這種陳述會變成 `(x--);` 編不過。所以 `++`/`--` 收不了。
4. **語法樹工具(ast-grep 0.51.2)不接受把 `++` 這種記號當節點種類**(`kind: '++'` 報錯),只能用樣式加選擇器;關係規則裡的 `field` 要跟 `kind` 寫在同一層,放在 `any` 的子項底下會報錯。
5. **`+=` 會蓋掉同一行的算術列**:`total += a * b` 這種行以前挑的是 `*`,現在先挑 `+=`(同類別、錨點在前)。既有列在這種行上的出場機會會變少。
6. **沒有型別資訊**:自訂型別的同名成員、介面少一個兄弟方法、集合與字串同名方法都分不出來,只能靠排除字面看得出的形狀,剩下的交給「編不過就記跑不出結果」。
7. **字串內插的洞不挑**:`$"{t.TotalMinutes}"` 這種位置規則命中、引擎不挑(既有行為,不是這批造成的)。
8. **命中量**:在 dotnet/eShop(547 支 .cs)上既有 69 列命中 3404 個,這批 45 列加 246 個(約 7%),其中 `CS-81`(條件取反)201 個、`CS-82` 21 個、`CS-103` 8 個,其餘都是個位數。`CS-81` 已經排除 `logger.IsEnabled(…)`(收窄前 229)。

## 七、型錄自檢與測試子集

- 自檢:`python3.14 configs/ast-grep/kotlin-android/check.py --choice-pack --catalog skills/csharp-idioms/checks-catalog.md --rules configs/ast-grep/csharp-choice --choice-prefix CS- --arid-prefix CA- --sample-ext .cs --first …` → 「選擇點表 114 列,乾節點規則 3 列,問題 0 個」離開碼 0。
- 跑過的子集(都用 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k <關鍵字>`):

| 關鍵字 | 結果 | 秒數 |
|---|---|---|
| `cs_choice` | 982 過、14 條斷言紅(分在 6 支測試) | 963 |
| `choice_tables` | 21 過、0 紅 | 11 |
| `csharp_rulepack` | 406 過、0 紅 | 63 |
| `docs_catalog_count` | 3 過 | 2 |
| `cs_skill_points` | 5 過 | 2 |
| `choice_catalog_change` | 5 過 | 12 |
| `csharp_security_catalog` | 19 過 | 3 |
| `csharp_alert_catalog` | 7 過 | 2 |
| `catalog_stop_triggers` | 7 過 | 3 |

- 紅的 14 條全部是「釘死 69 列/第二批是最後一批」的期望,沒有一條是行為壞掉。**沒有改 `scripts/test_lumos.py`**。要改的期望(都在 `scripts/test_lumos.py`,行號是目前工作樹的):

| 測試 | 位置 | 現在釘的 | 要改成 |
|---|---|---|---|
| `t_cs_choice_lang_table` S1 | 約 167981–167982 | 讀表得 69 列 | 114 |
| `t_cs_choice_catalog_isolated` S8 | 約 168941 | 對照組讀得出 69 列 | 114 |
| `t_cs_choice_catalog_selfcheck` S7 | 約 171144–171146 | 把規則檔裡的 `CS-9` 全換成 `CS-98` 造一條「型錄沒有的規則」 | `CS-98` 現在是真的列,而且字面替換會連 `CS-90` 到 `CS-99` 一起改壞;改用不會撞的號(例如只換整個 id 欄、或用 `CS-998`)。同一支的 `CS-99` 那條(約 171139)目前還綠,但 `CS-99` 現在是真的列,綠的理由已經不是原本要驗的「型錄多一列、規則包沒有」,建議一起換成不存在的號 |
| `t_cs_choice_biz_rows_wellformed` S1 | 約 171945–171973 | 檔頭 69、表 69;`CS-48` 起恰好 `_CSB_NEW` 那 22 個(表與規則 id 各一條);規則檔只有 API→api.yml、SBR→sbr.yml;「問」開頭與出處兩條都帶 `len(new) == 22`;全文沒有 `CS-76` | 把「`CS-48` 起」改成「`CS-48` 到 `CS-75`」這個範圍(第二批的釘子只管第二批),列數改 114,拿掉「沒有 `CS-76`」;另為第三批開自己的一支(列號集合、空號 92 與 107、類別對規則檔含 AOR→aor.yml 與 UOI→uoi.yml) |
| `t_cs_choice_biz_no_new_vocab` S5 | 約 172195–172198 | `CS-48` 起 22 列、類別只有 API 與 SBR、錨點不含「運算子」 | 同上改成只管 `CS-48` 到 `CS-75`;第三批多了 AOR、UOI 兩個類別與「運算子」錨點(詞表本身沒動,那三條詞表釘子照綠) |
| `t_cs_choice_biz_samples` S2 | 約 172029、172052、172055 | 掃整包 69 列、命令列輸出「選擇點表 69 列…」 | 114 |
| 定義 | 約 171223 `_CSB_NEW` | 22 個列號 | 不用改值,但用它的地方要限定範圍(見上) |
| 文字 | 約 144778 的說明字串 | 「選擇點表 69 列」(歷史紀錄) | 不用改 |

- 第一批 47 列的列文與規則段 sha256 釘子(S5 後兩條)照綠:這批沒有動既有列與既有規則。
- 要同步的文件(這次沒動):`README.md` 第 345 行附近「第一批 47 列加第二批 22 列(共 69 列)」、`docs/lumos-toolchain-knowledge/Systems/csharp規則包.md`「2026-12-06 實跑:選擇點表 69 列」那一行、`Projects/CSharp型錄與業務選擇點_計劃.md`(新批次要寫計劃、預期值表、撤號行怎麼處理)。圖譜筆記這次一篇都沒寫(原型階段、不提交)。

## 八、照任務不做的項目

| 項目 | 原因 |
|---|---|
| `Forbid ↔ Unauthorized` | 要人裁(403 與 401 的語意是業務決定) |
| 整個 `.Where(…)` 拿掉 | 撞既有否決 |
| Dapper 取一筆家族(`QueryFirst`/`QuerySingle`/…) | 要先能認帶泛型引數的方法名 |
| `OfType ↔ Cast` | 同上 |
| `GetService ↔ GetRequiredService` | 同上 |
| `WhenAll ↔ WhenAny` | 計劃已排 REVISIT |
| `Add ↔ TryAdd` | 計劃已排 REVISIT |
| `Now ↔ UtcNow` | 任務指定不做 |

另外自己判斷沒做的方向:`First → Last`、`FirstOrDefault → LastOrDefault`(第 10 項的反方向)。`First` 一族已經是既有 `CS-19` 到 `CS-22` 的命中點(換成 `Single` 或 `OrDefault` 版),要加候選就得改既有列的列文與規則,會動到第一批的 sha256 釘子,所以這批只收 `Last` 一族往 `First` 一族的方向(`CS-98` 到 `CS-101`)。

## 九、「擴規則認帶泛型引數的方法名」評估

結論:**引擎不用改,只改規則樣板,量很小。**

- 現況:既有列命中的是 `member_access_expression` 底下直接的 `identifier`;`xs.OfType<T>()` 的名字節點是 `generic_name`,裡面才是 `identifier`,所以現在不中。既有樣本 `samples/api.cs` 第 45 行 `xs.First<int>() // MISS CS-19` 還刻意釘住「帶泛型引數的不中」。
- 實證(探針 `sgtest/`):規則多一個分支「`identifier`,在 `generic_name` 裡,`generic_name` 又在 `member_access_expression`(外面是呼叫)或 `member_binding_expression` 裡」,就命中 `xs.OfType<T>()`、`sp.GetRequiredService<T>()`、`sp?.GetService<T>()`、`conn.QueryFirstOrDefaultAsync<T>(…)`。命中的節點仍然是那個識別字本身,所以引擎的「方法名」錨點與替換邏輯原樣可用。
- 要改的地方:
  1. 只有新列的規則(每列多一個 `any` 分支,約 8 行);既有 69 列不動,第一批的雜湊釘子不受影響,`api.cs:45` 那個 MISS 也照舊成立。
  2. 型錄說明段現在寫「帶泛型引數的方法名不收」之類的措辭(`api.yml` 既有註解提到 `generic_name` 的有 27 處,都是在講既有列為什麼不中),要補一句「第 N 批起的某幾列例外」。
  3. 每個新列的樣本要有帶泛型與不帶泛型各一個 HIT。
- 風險:`GetRequiredService<T>() → GetService<T>()` 回傳變成可空,在警告當錯誤加可空的專案預期會編不過(跟這次 `CS-119` 同類,沒實跑);`OfType<T> ↔ Cast<T>` 兩邊簽章相同、應該都編得過;Dapper 家族要先決定要不要為第三方套件開列(型錄目前的第三方只有 EF Core 與 Polly 那幾列)。
- 規模估計:三項合計大約 6 到 10 列,規則約 100 行、樣本約 30 行、測試期望同第七節那幾處再加一輪;不需要動 `scripts/lumos`。

## 十、需要裁的事

1. **`CS-82`、`CS-83` 的寫法**:接受「借運算子錨點、候選欄寫 `$A - $B`」這個原型做法,還是先把 `+=`、`-=` 加進引擎的運算子記號表再收(要動 `scripts/lumos` 的 `_CHOICE_OP_RE` 與它的測試)。
2. **`++`/`--`**:要不要為它擴引擎(只換記號、不包括號);不擴就不收。
3. **`CS-119` 留不留**:一般設定 4 點全殺,但「警告當錯誤加可空」的專案 4 點全編不過(CS8629)。留著的代價是這種專案每個點白花約 4 秒並多一筆「跑不出結果」。
4. **`+=` 蓋掉同一行的算術列**(第六節第 5 點)能不能接受。
5. **`CS-81` 的量**:eShop 上 201 個命中,佔這批新增量的八成;要不要再收窄(例如只收 `if`、不收 `&&`/`||` 的運算元)。
6. **`ThenBy`**:收換方向與換 `OrderBy`(`CS-90`、`CS-91`),不收整個拿掉;`Contains → StartsWith`、`Take + 1` 不收。確認這三個取捨。
7. **空號**:`CS-92`、`CS-107` 兩個號在原型裡留空(尾端的 123 到 125 沒用到)。正式落地時要重編成連號,還是照第二批的做法寫撤號行。
8. **批次名稱**:型錄內這是「第三批」。
9. **`CS-93`、`CS-94` 收窄**:不挑屬性標註上的 `JsonIgnoreCondition`(等價與執行期例外),只挑設定值。確認。

## 十一、改了工作樹哪些檔(都沒提交)

| 檔 | 改了什麼 |
|---|---|
| `configs/ast-grep/csharp-choice/rules-choice/api.yml` | 尾端加 42 條規則(+822 行):`CS-76` 到 `CS-80`、`CS-84` 到 `CS-91`、`CS-93` 到 `CS-106`、`CS-108` 到 `CS-122` |
| `configs/ast-grep/csharp-choice/rules-choice/aor.yml` | 尾端加 `CS-82`、`CS-83`(+51 行) |
| `configs/ast-grep/csharp-choice/rules-choice/uoi.yml` | 尾端加 `CS-81`(+21 行) |
| `configs/ast-grep/csharp-choice/samples/choice-batch3.cs` | 新檔,200 行,114 個 HIT/MISS 標記 |
| `skills/csharp-idioms/checks-catalog.md` | 檔頭列數 69 改 114、表前加第三批說明段、`CS-75` 後加 45 列(+48 行、改 1 行) |

沒動:`scripts/lumos`、`scripts/test_lumos.py`、`README.md`、圖譜筆記、既有 69 列的列文與規則。

## 十二、證據放哪

都在 `/private/tmp/claude-501/s/775841488459/scratchpad/choice-b2/`:

- `gen/`:列定義 `rows.py`(規則、型錄列、樣本的單一來源)、產生器、探針與彙總腳本;`gen/orig/` 是改動前的三支規則檔與型錄。
- `probe-main/`(8 組探針原始碼與 132 支測試)、`probe-ef/`(EF Core 加 SQLite)、`probe-main-p1src/`(第一階段版)。
- `out/`:每組的 `points-*`(挑選)、`ck-*.stdout.txt`(判定)、`ledger-*.jsonl`(治理帳,耗時從這裡算)、`summary-p1.*`、`summary-final.*`、`summary-strict.tsv`、測試子集輸出 `test-*.txt`。
- `eshop-scan/`:eShop 命中掃描結果(`eshop-new-hits.tsv`);上游原始碼的複本已刪。
- 探針的工作 repo(`runs/`)在收尾時已刪,要重現用 `gen/mkprobe.py` 與 `gen/rungroup.sh` 重建。
