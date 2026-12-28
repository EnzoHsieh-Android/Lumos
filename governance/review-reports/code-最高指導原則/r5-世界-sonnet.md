severity: major

## F1 同一小節裡,表格外的管線行也算「有列」,沒標「(人寫)」的第二張表照樣通過
severity: major
blocking: yes
依據: repro: 把測試檔裡 `_gp_` 開頭的比對函式抽出來,用 `python3.14 -I` 直接餵字串(沒跑測試)。A 是在表後空一行再寫一列;B 是同一個 `###` 底下另開一張表頭沒標「(人寫)」的表。兩者的第一張表都只有「甲」。
```
A blank-line row      {'假閘', '甲'}
B second table no mark {'假閘', '甲', '關卡'}
```
file: `scripts/lumos_tests/test_guiding_principle.py:59`
引句:「if "候選" in part.split("\n", 1)[0] or not rows or not all(c.endswith("(人寫)") for c in rows[0][1:]):」
`_gp_rows` 把小節內所有 `|` 開頭的行併成一張表,只查第一個表頭;GFM 則是遇空行就斷表(https://github.github.com/gfm/ :「The table is broken at the first empty line, or beginning of another block-level structure」)。結果有兩種:新關卡寫在斷掉的表外(畫面上是一串直線文字),測試照綠;第二張沒標「(人寫)」的表也被算數,讀者會照表前的說明把它的欄當成非人寫,這正是 S2 宣稱要紅的情形。建議按「連續的 `|` 行」切表,每張表各查表頭與分隔列,並補這兩個壞例;這種寫法出現的機率不高,嚴重度是照「宣稱要擋卻擋不住」定的。

## F2 清單符號同一行開的圍欄認不得,它的收尾行反被當成開頭,後面整段被吃掉
severity: minor
blocking: no
依據: repro: 輸入 `- ```sh`、`  x`、`  ```​`、空行、`KEEP-VISIBLE`,餵給 `_gp_live`。
```
C list-item fence: '- ```sh\n  x\n'
```
file: `scripts/lumos_tests/test_guiding_principle.py:27`
引句:「return re.sub(r"<!--.*?-->|^ {0,3}<!--.*\Z|^ {0,3}(`{3,}(?![^\n]*`)|~{3,}).*?(?:^ {0,3}\1(?:`*|~*)[ \t]*$|\Z)", "", text, flags=re.M | re.S)」
這是合法的 CommonMark(圍欄放在清單項裡,https://spec.commonmark.org/0.31.2/ ),但比對式只認行首最多三格的記號,於是把收尾行當成開頭,一路吃到檔尾。原則篇或總索引在指路、對照表之前若這樣寫,S2、S3 會誤紅,訊息還說「沒列到」或「找不到」,讓人去改沒錯的地方;建議開頭那一支允許前置的清單記號。

## F3 抄本中間插 `<br>`、`&nbsp;` 或字串裡的 `\n`,就比不出來
severity: minor
blocking: no
依據: repro: 在原話第 12 個字後插入下列三種,比 `_gp_flat` 後是否仍含原話。
```
br False
json\n False
nbsp False
```
file: `scripts/lumos_tests/test_guiding_principle.py:20`
引句:「return re.sub(r"[\W_]+", "", text)」
`[\W_]+` 只拿掉符號,`br`、`nbsp`、`n` 這些字母會留在句子中間。這不是改寫字句,但表格格子用 `<br>` 換行、或設定檔與程式用 `\n` 斷行抄一份時,S1 照綠。建議比對前先去掉 HTML 標籤、實體與反斜線跳脫,或在說明裡把這類列為認不出。

## 三題查證結果

**1. 機器核對與人寫怎麼標**
- cog(https://cog.readthedocs.io/en/latest/running.html ):「check that the files would not change if run again」,另可用 checksum 擋手改產生區塊。
- eslint-doc-generator(https://github.com/marcalexiei/eslint-doc-generator ):只在搜尋摘要看到它用起訖註解標出產生區塊,本次沒打開該頁,不當證據。
- OSCAL 1.1.3(https://raw.githubusercontent.com/usnistgov/OSCAL/v1.1.3/src/metaschema/oscal_implementation-common_metaschema.xml ):implementation-status 的說明是「Indicates the degree to which the a given control is implemented.」,值有 implemented、partial、planned 等。它記的是做到什麼程度,沒有回答「有沒有人核對過」。
- 對照結果:表頭標「(人寫)」,加上節首「沒有機器核對」的說明,方向合理。讀整節時沒看到會誤導的格子或標題;破口在 F1,標記的強制只套到第一個表頭。

**2. CommonMark 對照**
- 同一份規格:「The closing code fence may be preceded by up to three spaces of indentation」;「If the info string comes after a backtick fence, it may not contain any backtick characters.」;HTML 區塊「line begins with the string `<!--`」到含 `-->` 的那一行。
- 行首三格、波浪號、反引號圍欄後不可再有反引號、未收尾到檔尾,都相符。
- 不符的是清單項裡的圍欄(F2)。
- 另有兩處偏差,我判斷在這幾支檔裡不太會出現,不列發現:
  - 行內程式碼裡的 `<!--` 會配到後面某個真的 `-->`,中間內容被刪。
  - 規格裡 `<!-->` 本身是完整註解,比對式把它當開頭。

**3. 只留文字與數字比整句**
- jscpd(https://unpkg.com/jscpd@4.2.0/README.md )本次沒打開,不引用。
- 誤報:原話夠長且特定,我沒找到合理的誤報輸入。
- 漏抓:見 F3。

## 可借用
- cog 的 `--check` 做法:日後若另開卡由程式產生對照表,用起訖標記圈住產生區,重產有差就紅。
- 節首寫「機器只核對兩件事」,但測試其實還查表頭有沒有標「(人寫)」,可以補上這一句。
- 單獨搜到一列時看不到表頭的「(人寫)」。節首說明已有交代,若要更穩,可在各小節標題下重複一行。

## 未查到的
- 沒查到針對「手寫欄與機器核對欄怎麼標,讀者才不誤信」的研究或規範。
- 沒打開 jscpd 與 eslint-doc-generator 的頁面。
- 依指示沒跑任何測試;上面的重現只是抽函式餵字串。自己那一層暫存目錄已刪。

一行總結:最高等級 major(F1,一條);另有兩條 minor。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/guiding-principle/scripts/lumos_tests/test_guiding_principle.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/guiding-principle/docs/lumos-toolchain-knowledge/Systems/最高指導原則.md`
