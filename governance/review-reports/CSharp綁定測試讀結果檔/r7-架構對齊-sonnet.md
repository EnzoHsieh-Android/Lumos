severity: minor

我跑了現行程式驗證:對 `_choice_top_level(…, "csharp")` 餵了 `Param(1)`、`A)B(C`、`Foo(1)//x`、`Ns.Fx(O'x)+Inner` 等名字,也讀了 `_choice_trx_read`、`_TrxStream` 和 `_choice_trx_limit_note`。四問都沒有 major。

## 問 1 分層與依賴方向

### 結果檔讀取層借用 `_choice_top_level`,方向可接受,但它是這支函式的第三種用途
severity: minor
blocking: 否。同一個 `_choice_` 家族、同一支檔,沒有跨層直呼,只是用途從「判替換文字要不要加括號」擴到「正規化結果檔名字」,結構還對得上。
引句:「擴充既有的 `_choice_top_level`:加一個預設關閉的參數讓 `<…>` 也算括號、並回報括號成不成對」
- file: `scripts/lumos:29726`:`_choice_trx_read` 在讀檔區,目前只依賴 `_secev_tq`、`_TrxStream` 和 `_CHOICE_MERGE_*` 這類常數。
- file: `scripts/lumos:83540`:`_choice_top_level` 在「改寫」那一區,docstring 寫明只給 `_choice_atomic` 和 `_choice_top_prec` 共用,並且讀 `_CHOICE_LANGS[lang]["edit"]["str_prefix"]`。
- 讀結果檔那層以前不碰「改寫」表,這是新增的一條依賴。
- 函式在模組層、執行時才解析,所以不會循環。方向上讀取層依賴它,而那一區沒有反過來依賴讀取層,可以接受。
- 計劃沒寫呼叫端傳哪個 `lang`。預設值是 `"kotlin"`,漏傳就會用 Kotlin 規則,不套 C# 的 `$@` 與字元字面值處理。建議落地時寫死 `"csharp"`,或從語言表那一列取。
- 兩個既有呼叫端是 `scripts/lumos:83569` 和 `scripts/lumos:83586`。只要新參數預設關閉,它們的行為不會變,S11 條款已要求測這點,對得上。

## 問 2 命名與錯誤處理

### 新 `limits` 鍵的語意跟既有幾個鍵不一致,輸出句子會講錯
severity: minor
blocking: 否。結構同一條路,但文字會說錯,不影響判定,仍是 fail-closed。
引句:「讓 `_choice_trx_limit_note` 講出是名字超過上限,不讓人去查篩選」
- file: `scripts/lumos:29801`:`_choice_trx_limit_note` 固定輸出「結果檔超過上限沒讀(…;這幾份當作沒有)」,單位是「份」。
- 既有的四個鍵(單檔大小、合計大小、巢狀深度、結果筆數)都是整份檔被丟掉、按檔數計(`scripts/lumos:29747`、`29750`、`29759`)。
- 新鍵的語意是「名字原樣保留、列照收」,單位是名字或定義,不是檔。直接套用現成句子,會寫出「沒讀、當作沒有」,跟實際不符。
- file: `scripts/lumos:29689`:`_TrxStream` 只靠丟 `_TrxLimit` 把上限回報給 `_choice_trx_read`,沒有「收下來又記一筆」的通道。計劃沒寫新鍵怎麼從收定義那一步傳到 `limits`。
- 建議計劃補三件事:鍵怎麼傳、單位講「個名字」、`_choice_trx_limit_note` 對這個鍵用不同句子。

### 上限常數照 `_TG_MAX_GENERIC_CHARS` 命名,跟讀結果檔那一區的前綴不同
severity: minor
blocking: 否。只是命名對不上,結構沒問題。
引句:「常數的命名與放法照 `_TG_MAX_GENERIC_CHARS`,只借這一點」
- file: `scripts/lumos:58280`:`_TG_` 前綴屬於測試守衛比對那一區,語意是「泛型最多看 400 字、超過就放棄」。
- 讀結果檔的上限常數是 `_CHOICE_MERGE_FILE_MAX`、`_CHOICE_MERGE_TOTAL_MAX`(`scripts/lumos:30513`)和 `_SECEV_FACTS_MAX`(`scripts/lumos:9072`)。
- 新常數會被 `_choice_trx_read` 用,建議用 `_CHOICE_` 前綴,放在 `scripts/lumos:30513` 附近。
- 另外 4096 對應的是「超過就原樣保留」,跟 `_TG_MAX_GENERIC_CHARS` 的「只看前面這些」不是同一個語意。「只借這一點」要講清楚借的是哪一點。

### 遮蔽步驟會連註解一起遮,留下空白,計劃只說遮字串與字元
severity: minor
blocking: 否。比對失敗會落 `no-match`,仍是 fail-closed,不會誤中。
引句:「字串與字元字面值照 `_choice_strip` 的 C# 規則先遮掉,所以引號裡的括號、引號裡的另一種引號、跳脫的引號都不影響深度」
- file: `scripts/lumos:84608`:`_choice_strip` 同時剝註解,而且保持等長,被遮的位置換成空白。
- 實測 `Foo(1)//x` 經 `_choice_top_level` 之後是 `Foo` 加幾個空白,不等於 `Foo`。同樣的情形會讓名字帶尾端空白、整字相等比不中。
- 實測 `A)B(C` 現行回 `AC`。括號不成對時現行函式不報錯、靜默吐出拼接後的字串,所以「回報成不成對」必須是新增的判斷。
- 同一個實測:`Ns.Fx(O'x)+Inner` 經 `_choice_strip` 後 `'` 仍在,所以「引號沒關」可以靠迴圈結束時 `q` 還有值偵測。計劃沒寫「回報」的具體形式,例如回傳元組、旗標或例外。
- 建議計劃補三件事:輸出要 `strip()`,或明講註解字元不會出現在名字裡;回報的形式要寫明;「開啟 `<>` 參數時才回傳元組」這種多型回傳要列進 S11。

## 問 3 第二種做法

已讀,無 finding。
- 計劃選擇擴充既有 `_choice_top_level`,不另寫一套括號掃描,沒有引入第二種做法。
- PRIOR-ART 改寫後列的 `_rg_balanced`、`_rg_split_args`、`_tg_skip_generic`、`_ns_paren_groups_only`、`_drift_parens_balanced` 都判斷為用途不同,我沒有挑出更貼近的既有函式。

## 問 4 落點

### S11 的「只呼叫一次」斷言對象含糊
severity: minor
blocking: 否。只是測試措辭不夠明確,落點本身合理。
引句:「同一個定義被多筆結果引用時正規化 應 只呼叫一次」
- 每個定義要過兩次,className 一次、name 一次。若測試數的是 `_choice_top_level` 的呼叫次數,一個定義會是 2,不是 1。
- 建議寫成「每個定義的每個欄位只呼叫一次」,或指明數的是正規化函式本身。
- 其餘落點(`_choice_trx_read` 收定義處、`_choice_top_level` 同區、`Systems/guard-kill`、`Projects/CSharp選擇點回指_計劃` 指回)都合理。回退第 8 項補得完整,八道改壞的清單也對得上這次折入。

## 差異外
已讀,無 finding。

## 總結
不對齊共 5 條,其中 major 0 條。最嚴重的是 minor,blocking 0 條。

沒有 ⚠ 需要交編排者。我的臨時目錄 `/tmp/lumos-seat-work/CSharp綁定測試讀結果檔/架構對齊-sonnet` 已刪,沒有改 repo 裡任何檔。
