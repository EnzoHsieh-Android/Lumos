severity: major

## F1 覆蓋資料存不進共用快取時，仍告訴使用者「已量的留在續跑快取，再跑一次會接著量」
severity: major
blocking: true
file: `scripts/lumos:37570`
引句:「存不進去(寫不下、快取資料夾被別份清掉)只是下次要重量,這次照用自己那一份(own);第一次存不進去印一行。」
依據: repro: `python3.14 -B short.py`（快取路徑指到不存在的資料夾；alpha 量完、bravo 時限到沒量，再呼叫 `_short_note`）

```
== 修前 95285ea72 got= [] 快取資料夾存在= False
⚠ kotlin-junit:逐測試覆蓋的基準這次沒量完——這次量了 1 支,但沒有留下可以沿用的覆蓋資料(基準不綠、覆蓋沒產出或覆蓋斷路)、還差 1 支

== 修後 ad00b725a got= ['alpha'] 快取資料夾存在= False
⚠ kotlin-junit:覆蓋資料存不進續跑快取(FileNotFoundError),這次照用、下次要重量
⚠ kotlin-junit:逐測試覆蓋的基準這次沒量完——這次新量 1 支、還差 1 支;已量的留在續跑快取(24 小時內有效),再跑一次會接著量,要少跑幾次就帶大一點的 --max-seconds
```

- **問題**：`_short_note` 用「手上多了幾份覆蓋資料」判斷有沒有東西可以沿用。修補後，手上那一份放在自己的暫存資料夾，快取寫失敗也照算。
- **失敗場景**：快取資料夾唯讀或寫不進去，時限又不夠量完。工具叫使用者再跑一次接著量，實際上每次都從零開始。兩行訊息還互相矛盾。
- **違反的約定**：`_short_note` 的說明寫「只有多量的真的留在續跑快取那一種才說再跑一次會接著量」。`Projects/選擇點寫回實跑問題修補_計劃`〈做法〉的判斷順序也只讓這一種說「接著量」。
- **建議**：另外數「這次真的存進快取幾份」，讓這句訊息看那個數。
- **歸因：有證據的修復回歸。** 同一支腳本跑兩版，修前版用 `git show 95285ea72:scripts/lumos` 取出，結果如上。

## F2 遮憑證漏掉幾種常見寫法
severity: minor
blocking: false
file: `scripts/lumos:34640`
引句:「_KILL_CRED_VALUE = r"""(?:"[^"\n]*"|'[^'\n]*'|\S+)"""」
依據: repro: 直接呼叫 `_kill_mask_creds`

```
"storePassword 'abc123XYZ'" -> "storePassword 'abc123XYZ'"
'storePassword "abc123XYZ"' -> 'storePassword "abc123XYZ"'
'password => abc123XYZ' -> 'password =*** abc123XYZ'
"password='abc def" -> 'password=*** def'
'password="ab\\"cdEFG123"' -> 'password=***cdEFG123"'
'curl -u admin:abc123XYZ https://x' -> 'curl -u admin:abc123XYZ https://x'
'{\\"password\\": \\"abc123XYZ\\"}' -> '{\\"password\\": \\"abc123XYZ\\"}'
'<password>abc123XYZ</password>' -> '<password>abc123XYZ</password>'
```

- **最值得補的兩種**：
  - `build.gradle` 最常見的不帶等號寫法（`storePassword '值'`）完全沒遮。
  - `=>` 的寫法看起來像遮了，值其實原樣留著。
- **為什麼只列小問題**：這些只印在標準錯誤，不進帳。分析指令是在測試跑成功之後才跑，建置腳本錯誤行出現在這裡的機會低，這一點是我讀流程推的，沒實跑。
- **歸因：未判定。** 修前版我沒跑這組輸入。

## F3 遮過頭，編譯與斷言訊息裡的關鍵字被蓋掉
severity: minor
blocking: false
file: `scripts/lumos:34649`
引句:「(re.compile(r"""(?i)(authorization["']?[ \t]{0,20}[:=][ \t]{0,20})[^\n]+"""), r"\1***"),」
依據: repro: 直接呼叫 `_kill_mask_creds`

```
'Unexpected token: }' -> 'Unexpected token: ***'
'expected token: <abc> but was: <def>' -> 'expected token: *** but was: <def>'
'Missing authorization: see https://x/doc for details' -> 'Missing authorization: ***'
'> Task :app:signingKey = null' -> '> Task :app:signingKey = ***'
```

- **影響**：解析錯誤看不出是哪個符號，斷言失敗看不出預期值，整句授權提示只剩開頭。
- **歸因：未判定。** 修前版我沒跑這組輸入。

## 其他審查項目

- **pitfalls 與證據包**：證據包的 `items` 是空的，沒有要逐條判的位置。秘密掃描那一項標「沒掃到」（關閉）。
- **角色卡**：派工尾端沒附前端卡或後端卡，略過。
- **固定席筆記**：
  - `guard-kill` 的兩條硬合約（回傳碼優先序、`--json` 時標準輸出只有一行）：讀差異看不受影響，沒改回傳碼，新訊息都走標準錯誤。
  - `bound-tests-gate`、`lumos-cli-lifecycle`、`lumos-cli-read`：差異沒碰合約測試閘、重新注入與搜尋的程式。
  - `測試假綠形態`：新的整條跑案例有「現場成立」的前置斷言。
  - `pitfalls-code-loop`、`loop-convergence-recording`：沒碰它們管的流程。
  - `測試執行器`：新測試用自己的暫存資料夾並收尾，沒改執行器。
  - 只列名的其他節點沒有逐篇打開。
  - 尾端沒有「這次新增的殘留」段。
- **平行交錯（讀程式走的，沒有實開兩個程序）**：
  - 另一份刪掉或整個清掉共用快取：分析讀自己那一份，不受影響。
  - 寫到一半資料夾被刪：走「存不進去」那條，有接住。
  - 同一棵樹的多個平台組共用暫存資料夾、檔名會重複：量測與分析是依序做的，覆寫不會影響前一組。
- **正則效能**：約 256KB 的惡劣輸入試了十九種，最慢約 0.15 秒，沒看到平方時間。
- **假現場跟真實平行跑的差別**：整條跑那案是在分析指令開始時把覆蓋資料檔刪光。真實情況是另一份在兩次寫檔之間刪、之後還會重寫回來。我判斷對「分析讀哪一份」這個保護夠用。

## 三問

1. **原問題修好了嗎**
   - `t_choice_cov_analyze` 開頭的這組測試在修後版跑出 45 過、0 紅，其中包含「快取被刪掉後分析照樣分得出」。
   - 修前版我沒跑這組測試，也沒做改壞實驗或兩程序重現，所以「修前紅、修後綠」我**未判定**。
2. **正常、錯誤與相鄰路徑還成立嗎**
   - 失敗訊息各出口與「分析成功不印」：同一組測試在修後版通過。
   - 量不完時的提示：**不成立**，見 F1。
   - Robolectric 的 0 不進快取、`choice_cov` 其他案例：有對應測試但我沒跑，**未判定**。
3. **新發現在兩版各是什麼結果**
   - F1：修前正確、修後錯。
   - F2、F3：只跑了修後版。

## 實驗紀錄

- 我先在只複製 `scripts/` 的副本裡跑測試，出現 9 條紅。同一組在原 repo 跑是全綠，判斷是副本缺 repo 其他檔案造成的，不列為發現。
- 原 repo 的 `git status` 跑完沒有多出新項目。
- 我那一層臨時目錄已用指定的字面指令刪掉。
- 副本裡兩次紅的測試各留了一個 `gctl-run-*` 現場在系統暫存區。派工限制我只能刪自己那一層，所以沒動，請編排者清。其中一個是 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-2recrb5_`，另一個的名字我沒記下。

最高等級：major（F1）。
