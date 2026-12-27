severity: major

上一輪列的案例修好了。但這次修補帶來一處擋太多的回歸，另外還有兩種「出現過卻沒收進來」的地方。

## F1 別支檔的同值共用常數，讓不相干的測試全被算進來，正常的題登記不了
severity: major
blocking: 是
引句:「if lits or any(o["inputs"].has(*v) for v in vals):」
file: `scripts/lumos:16386`
依據: repro: 見下
```
清單值 3000 來自預期值表 S2 那一列；S3 是退款條款，綁測試 t3，t3 沒用到 3000。
PageTest.kt 只有檔案層級的 const val PAGE = 3000，加一支 t9
修後: rc 2 「那一題有「退款」,可能改不回來」
修前: rc 0
對照（拿掉 PageTest.kt 的常數檔）: 修前、修後都 rc 0
```
歸因:有證據的修復回歸。

原因：`_so_occs` 讓每支測試的 `inputs.parent = both`，`both` 是所有測試檔的共用常數。`has` 會往上層查，所以任何一支檔有同值常數，整個改動裡的每一支測試都算「用到這個值」。它們的檔名、測試名和綁的所有條款都被收進來。

中文值是「包含就算」，更容易中。`0`、`100` 這類常見常數也一樣。擋下訊息只講命中的字，看不出是哪支測試拖進來的，也看不出怎麼修。

修法方向：只看測試自己的輸入（不往 `parent` 查）；共用常數只算給真的引用它的測試。

## F2 決定的位置是檔案路徑、路徑裡剛好有 S1 之類的字，就只查那一條，退款條款被跳過
severity: major
blocking: 是
引句:「ids |= {c for c in known if re.search(rf"(?<![A-Za-z0-9]){re.escape(c)}(?![0-9])", r["at"], re.I)}」
file: `scripts/lumos:16379`
依據: repro: 見下
```
寫完後新列的決定（沒有 same_as），條款有 S1、S2 和退款的 S3
file=app/src/main/java/Upload.kt      修後 rc 2（退款）  修前 rc 0
file=app/src/main/java/S1Client.kt    修後 rc 0          修前 rc 0
file=app/src/main/java/s1/Upload.kt   修後 rc 0          修前 rc 0
```
依據: rule:Projects/交給AI決定的回答_計劃#S2
歸因:有證據的原有漏查。修前也放行；這次新加的「認不出就每一條都算」被路徑字樣繞過。

寫完後那份清單的 `at` 是程式檔路徑。右邊界只擋數字，所以 `S3Client.kt`、`S3Uploader.kt`、`aws/s3/` 都會被當成「講的是 S3」。AWS S3 的專案很容易踩到。結果是改不回來的題被交給 AI。

修法方向：寫完後的列不從 `at` 抽條款編號；動工前的列才抽，且右邊界一併排除英文字母。

## F3 測試輸入裡含那個值的字串沒被收，裡面的「退款」看不到
severity: major
blocking: 是
引句:「寫死的值:值,與用到它的每一支測試的檔名、名字、含它的字串。」
file: `scripts/lumos:21985`
依據: repro: 見下
```
值 3000 在預期值表 S2；沒綁條款的測試 t9: assertEquals(1, f("退款上限 3000 元"))
修後 rc 0   修前 rc 0
值「已受理」；t9: assertEquals(1, f("退款單已受理之後"))
修後 rc 0   修前 rc 0
```
依據: rule:Projects/交給AI決定的回答_計劃#S2
歸因:有證據的原有漏查。

`_so_occs` 建 `inputs` 時把原字串 `l` 丟掉了。收文字時，輸入只貢獻測試的檔名與名字；`lits` 只來自預期值。計劃寫「含它的字串」，這次修的又正是「值只當另一支測試的輸入」和「值夾在一句話裡」兩類，兩者交集仍然漏。

修法方向：把 `t["inputs"]` 裡含該值的原字串一起帶進來。

## F4 條款編號寫成範圍時只認頭尾，中間那條退款條款漏掉
severity: minor
blocking: 否
引句:「決定講的(編號帶括號、一次寫好幾條都認)」
file: `scripts/lumos:16379`
依據: repro: 動工前決定的 clause 寫 `S3~S5`、`S3-S5` 或 `S3 到 S5`（S4 是退款），修前、修後都 rc 0
歸因:有證據的原有漏查。

認到了頭尾，就不會落到「每一條都算」。出材料的提示只要求附一個條款編號，寫成範圍的機率低，所以列 minor。全形 `Ｓ4、S3` 同樣只認到 S3。

## F5 「小寫」這個案例守不住忽略大小寫
severity: minor
blocking: 否
引句:「("看不出是哪一條", {"clause": "整份"}), ("引的那一句有", {"clause": "S1", "quote": "當有人申請退款"})):」
file: `scripts/lumos_tests/test_handed_to_ai.py`
依據: repro: 在臨時副本拿掉 `re.I`，跑 `-k t_handed_item`，結果 `75 passed, 0 failed`
歸因:未判定（新測試，修前沒有對應案例）。

「條款 s1、s3」全是小寫，拿掉 `re.I` 後一條都認不出，落到「每一條都算」，照樣擋下。真正需要 `re.I` 的是混寫的 `S3、s4`（S4 是退款）。現在的程式擋得住，但沒有測試守。把案例改成混寫即可。

## 三問

**① 上一輪的重大問題修好了嗎？** 列出的案例修好了。
- 修後跑 `python3.14 scripts/test_lumos.py -k t_handed_item`：`75 passed, 0 failed`。
- 同一份新測試配修前的 `scripts/lumos`：`60 passed, 15 failed`。紅的包括：
  - `t_handed_item_plain_words`（中英文沒加引號、夾在輸入欄的句子、只當退款測試的輸入、認不出條款）
  - `t_handed_item_decision_places`（方括號、`s1、s3`、看不出哪一條）
  - `t_handed_item_decision_relisted`（兩種都紅）
- 同一類問題還有 F2、F3、F4 三處漏。

**② 有沒有弄壞別的行為？** 有，就是 F1。
- 拿掉值題的測試名或字串收集，`t_handed_item_test_text` 各紅 2 條，這兩道有測試守。
- `_seen`、`_clauses` 移除後，`scripts/lumos` 裡沒有找到其他讀者；`--json` 在測試裡解析正常。
- 尾端固定席節點：這次修補只改「交給AI」的核對與值題的內部欄位。search 預設排除、處置閘、合約測試閘、guard kill、re-inject、還原翻紅各條合約走的路徑都沒被改到，判為不受影響。這是讀差異得出的，沒逐支跑它們綁的測試。

**③ 同一案例修前、修後各是什麼？** 各條 finding 內已列。

**未驗範圍**
- 沒跑整套測試。
- `--json` 的欄位、順序、題號沒做修前修後逐字比對。
- `choice-points` 與推送前提醒沒另外實跑。
- 只拿掉 `o["inputs"].has`、`before` 或「每一條都算」的改壞試驗沒做。
- 併發與其他語系屬範圍外。

臨時目錄已刪，repo 內沒有改任何檔。

最高等級:major
