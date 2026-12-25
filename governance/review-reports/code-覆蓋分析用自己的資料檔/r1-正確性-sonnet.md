severity: minor

沒有找到擋推送的問題。這次要修的那件事（分析改讀自己暫存資料夾裡的一份）成立；下面四條都是小問題。

## F1 遮憑證漏掉幾種常見寫法
severity: minor
blocking: false
file: `scripts/lumos:34640`
引句:「_KILL_CRED_NAME = r"(?:passw(?:or)?d|passphrase|storepass|keypass|secret|token|credential|authorization|api[_-]?key|private[_-]?key|access[_-]?key)[\w.\-]{0,40}"」

- **漏掉的寫法會原樣印到標準錯誤，在線上就會進 CI 紀錄。**
  - `SIGNING_KEY=`、`STORE_PWD=` 是 Android CI 常見的變數名，名稱清單裡沒有。
  - `Authorization: token X` 只遮掉 `token` 這個字，真正的值留著。
  - `.properties` 對齊用的 `password    =    X`，等號前超過 3 個空白就認不得。
  - 網址密碼裡有 `@` 時，只遮到第一個 `@`。
- **列為小問題的理由：** 筆記已寫明認不得的寫法遮不到，摘錄也有長度上限。
- **效能沒問題：** 約 20 種 256KB 的惡劣輸入，每種都在 0.1 秒以內，沒看到平方時間。

依據: repro: `PYTHONDONTWRITEBYTECODE=1 python3.14 -c 'import runpy;f=runpy.run_path("scripts/lumos")["_kill_mask_creds"];[print(f(s)) for s in ("SIGNING_KEY=abc123XYZ","STORE_PWD=abc123XYZ","Authorization: token abc123XYZ","password    =    abc123XYZ","https://u:p@ss123@host/x")]'`
```
SIGNING_KEY=abc123XYZ
STORE_PWD=abc123XYZ
Authorization: *** abc123XYZ
password    =    abc123XYZ
https://***@ss123@host/x
```

## F2 遮過頭，例外訊息、檔案路徑、行號會被蓋掉
severity: minor
blocking: false
file: `scripts/lumos:34646`
引句:「(re.compile(r"(?i)(" + _KILL_CRED_NAME + r"""["']?\s{0,3}[:=]\s{0,3})(?!(?:bearer|basic) \*\*\*)""" + _KILL_CRED_VALUE), r"\1***"),」

- **類別名或檔名含 `Token`、`Secret`、`Credential`，後面接冒號，冒號後那一段就被換成 `***`。**
- **影響診斷：** 問題單寫「看摘錄裡讀不到的是哪個檔」，但 `TokenException: <路徑>` 這種訊息剛好把路徑蓋掉。
- **同類情況：** `basic configuration failed` 也會變成 `basic *** failed`。

依據: repro: `PYTHONDONTWRITEBYTECODE=1 python3.14 -c 'import runpy;f=runpy.run_path("scripts/lumos")["_kill_mask_creds"];[print(f(s)) for s in ("org.gradle.TokenException: /w/lumos-cov-0.exec","TokenTest > parses_token: FileNotFoundException","e: file:///a/Token.kt:3:5 Unresolved reference")]'`
```
org.gradle.TokenException: ***
TokenTest > parses_token: ***
e: file:///a/Token.kt:*** Unresolved reference
```

## F3 寫共用快取失敗時，手上的覆蓋資料被整份丟掉
severity: minor
blocking: false
file: `scripts/lumos:38415`
引句:「own = self.own(dst, data) if dst is not None and cnt is not None else None」

- **這次只讓「讀」不依賴共用快取，「寫」還是依賴。** 寫快取失敗時存檔函式回 `None`，即使資料還在記憶體、自己的暫存資料夾也寫得進去，那支仍記成「覆蓋資料沒產出」，而且標準錯誤不印任何字。
- **走得到的情況：**
  - 另一次呼叫清舊快取，把整個資料夾刪掉（下面重現的是這種）。
  - 原子寫入先查「目標存在」再複製權限，兩步之間別份把檔刪掉就會丟例外。這個空檔極窄，我只讀碼推得，沒有重現。
- **不是這次新增的行為。** 可行的修法是快取寫失敗時，照樣用記憶體裡的資料寫自己那一份。

依據: repro: `PYTHONDONTWRITEBYTECODE=1 python3.14 -c 'import runpy,types,tempfile;g=runpy.run_path("scripts/lumos");K=g["_KillCovBase"];t=tempfile.TemporaryDirectory();c=K.__new__(K);c.c=types.SimpleNamespace(gkey=("k",None),scratch=t.name);c.prep=types.SimpleNamespace(_cache_path=lambda k,n:t.name+"/gone/a.exec");c.got={};print(c.store("a",b"DATA"))'`
```
None
```

## F4 「整條跑」那條斷言沒確認假現場真的刪到檔
severity: minor
blocking: false
file: `scripts/lumos_tests/test_108_choice_cov.py:967`
引句:「if os.environ.get("CK_DROP_COV"):   # 模擬平行的另一份在這份分析之前刪掉共用續跑快取裡的覆蓋資料檔」

- **假工具用萬用字元找快取檔，找到零個也不會出聲。**
- **實驗結果：**
  - 把分析清單改回指向快取路徑，只有第四條紅，前三條全綠。所以這一步只靠它守。
  - 再把假工具找的資料夾名改錯，四條全綠。
- **建議：** 讓假工具記下刪了幾個檔，測試斷言大於 0。
- **列為小問題的理由：** 要快取位置改動和程式退化兩件事同時發生才會漏。

依據: file: `scripts/lumos_tests/test_108_choice_cov.py:969`

## 各項檢查結果

- **平行交錯：** 以下幾種都走過，分析讀的那一份不受影響。
  - 別份在查快取之前、讀取中、寫資料檔與基準檔之間刪檔。
  - 留下只有基準、沒有資料檔的孤兒：下一次查快取會清掉重量。
  - 同一棵工作樹的多個組共用暫存資料夾：各組依序跑，分析完才輪下一組。
  - 測試名重複：進來前已去重。
  - 剩下的缺口只有 F3 的寫入端。
- **假現場與真平行的差別：** 單元部分只模擬一種交錯，替掉了快取路徑函式，兩份在同一個程序裡依序執行。沒有兩個子程序同時搶。
- **新測試結果：** 在原 repo 上，覆蓋副本那支 4 條全綠；在我的複本上，失敗訊息那支 19 條全綠。把「自己留一份」那支函式改回直接回快取路徑，前者紅 3 條。
- **沒跑的：** 名稱含平行的測試與整套，依派工限制沒跑。
- **簽章：** 兩支測試檔的雜湊跟簽章檔一致。
- **證據包：** 0 筆項目；秘密掃描標的是「沒掃」。
- **角色卡：** 尾端沒有附卡，也沒有「新增殘留」段。

**固定席節點：**

| 節點 | 判定 | 理由 |
|---|---|---|
| guard-kill | 不破壞 | 新訊息全走標準錯誤，`--json` 的標準輸出與回傳碼優先序沒動 |
| bound-tests-gate | 不影響 | 沒改合約測試閘的路徑 |
| lumos-cli-read | 不影響 | 沒碰搜尋 |
| lumos-cli-lifecycle | 不影響 | 沒碰重新注入 |
| 測試假綠形態 | 大致符合 | 單元部分有前置斷言；整條跑那條缺，見 F4 |
| pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger | 不影響 | 帳上 `reach_why` 的值沒變 |

只列名、超出上限的那些節點我沒有逐篇打開。

**清理與偏離派工限制的地方：**

- 我自己那層暫存資料夾已照指定指令刪掉。repo 裡沒改任何檔。
- 改壞實驗除了 `scripts/`，還複製了 `skills/` 和 `configs/ast-grep/` 到我的暫存層，否則「整條跑」那條會因缺檔而紅。
- 有一次直接在原 repo 跑覆蓋副本那支測試，暫存指到我的目錄。
- **還留著一份測試現場，請編排者處理：** 第一次跑紅時它留在系統暫存區。它在我那層之外，所以我沒刪。

`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-mb8xfqv1`

最高等級：minor（四條，都不擋）。
