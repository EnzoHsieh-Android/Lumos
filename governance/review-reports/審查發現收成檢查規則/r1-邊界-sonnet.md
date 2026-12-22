severity: major

## F1 `finding_seats` 的組編號不是席內發現編號,「尾端數字相等」會把處置接到錯的發現
severity: major
blocking: 是 照字面實作會把處置(折掉／放行)掛到錯的發現上,而且 S1 的測試照樣會綠
引句:「編號尾端數字等於報告裡的編號數字」
file: `docs/.canary-log.jsonl`:`code-發現記出處席位` 這個迴圈 r1 那一列的 `finding_seats` 是 `{'c1': ['正確性-sonnet','邊界-sonnet','通才-sonnet'], 'b1': ['邊界-sonnet'], 'g1': ['通才-sonnet'], …}`。
- 鍵是編排者合併後的「處置組」。字母是領頭席,數字是領頭席自己的 F 編號。`c1` 的值列了三席,其中兩席的發現是被併進來的,它們在自己報告裡的編號不是 1。
- 「邊界-sonnet」的 `F1` 會同時對到 `c1` 與 `b1`,因為兩者尾端數字都是 1。真正被併進 `c1` 的邊界席發現卻不是 F1。
- 「通才-sonnet」的情況相同,`c1` 與 `g1` 撞在一起。
- 我統計了帳上 349 筆 `finding_seats`,字母前綴有 a、b、c、i、g、s、k、C、r、f 等,所以撞號是常態。
- spec 沒寫撞號時取哪一個。S1 只驗 `c1`→一席的單純情形,驗不到這個錯配。

## F2 `機檢:` 標記只有編號、沒有席位,同一輪每一席都有 F2,標記對不到單一發現
severity: major
blocking: 是 標記的目的是把發現歸類並當出處,但字面規則指不出是哪一條
引句:「同一行列出發現編號(例 `機檢:path-boundary F2,a1`)」
file: `governance/review-reports/Claude-mod第二批/r2-intake.md:17`:處置紀錄用的是 `c7 e6 e7 i4 a1 a3` 這種組編號,跟席報告的 `## F2` 不是同一套。
- `rN-intake.md` 是每輪一份、不分席。`F2` 在該輪每一席的報告裡都有一條。
- `a1` 是 F1 所說的組編號,在報告裡不存在標題 `## a1`。
- spec 沒寫標記要怎麼映射回 `_fr_findings` 的條目:
  - 是否併進類別計數?
  - `F2` 是對全部席的 F2 計一次,還是只取某一席?
  - 若不進計數,標記的「補精度」就沒作用。
- 最糟的落地方式是把該輪所有席的 F2 都算成該類,迴圈數與條數都會灌水,候選門檻「至少 3 個不同迴圈」也會被灌過。
- S2 只驗 `_fr_tags` 回出兩個編號,驗不到這一步。

## F3 `--diff` 的行號集合沒定義重新命名、刪檔、特殊檔名與工作樹不一致
severity: major
blocking: 是 照字面實作,命中會落到錯的行或整檔被靜默丟掉
引句:「帶 `--diff` 時只報落在改到的行上的命中;不帶 `--diff` 報給定路徑的全部命中。」
- 「改到的行」取自 `git diff -U0 A..B` 的 `+` 行,命中卻要從磁碟上的檔解析。若 B 不是工作樹(例如 code-loop 派審前的 `<merge-base>..HEAD`,而工作樹有未提交改動,像這次開工時 `git status` 的 `M docs/.canary-log.jsonl`),行號就錯位。spec 沒說要從 B 的 blob(`git show B:path`)讀。
- 預設 `core.quotePath` 為 true(我查過這個 repo 沒設)。檔名含中文、空白或引號時,`+++ b/` 後面的路徑是帶引號與八進位跳脫的字串,不跳脫就開不到檔。spec 沒寫用 `-z` 或 `core.quotePath=false`。
- 刪檔(`+++ /dev/null`)與純改名(沒有 hunk)的處理沒寫。依字面,「檔案讀不了全部失敗才 rc 2」,一份只有刪檔的 diff 可能被判成全部失敗。
- 範圍引用不存在,或是 `A...B`、空範圍時,git 的錯誤該回幾沒寫。spec 只定了「以 `-` 開頭」rc 2。
- 位置引數 `[路徑…]` 裡開頭是 `-` 的檔名沒有 `--` 分隔的說法。
- S9 只驗了「改 `scripts/lumos` 一行」的順境。

## F4 解析不了或太深的 Python 檔沒有定義行為,一個檔會讓整次 `check` 崩潰
severity: major
blocking: 是 spec 把 rc 只留給用法錯誤,例外沒有出口
引句:「只有用法錯(範圍以 `-` 開頭、檔案讀不了全部失敗)rc 2。」
- 實測(python3.14):`x = a+a+…`(600 項以上)`ast.parse` 成功,但 `ast.NodeVisitor().visit(tree)` 丟 `RecursionError`,遞迴上限 1000。
- 含 `\0` 的檔 `ast.parse` 丟 `SyntaxError`。語法錯誤、非 UTF-8 的 `.py` 同理。
- 「三條規則共用同一棵樹」的設計,等於一個壞檔拖垮整批,rc 變成 1 的 traceback。
- spec 沒寫:
  - 語法錯誤的檔要跳過還是報?
  - 一份有 40 個檔的 diff 裡 1 個壞檔,rc 是多少?
- lumos 本身對深巢狀有慣例:`scripts/lumos` 裡有 96 處 `RecursionError`。這份計劃沒有承襲。
- 對照 S9 的「找到命中 rc 應是 0」:壞檔不是命中,也不是用法錯,落在規則的縫裡。

## F5 `os.replace`→`_write_bytes_atomic` 對「搬檔改名」的呼叫是錯的建議
severity: major
blocking: 是 `scripts/lumos` 裡既有的改名呼叫會被誤報,而且指示的替代無法照做
引句:「`os.replace`→`_write_bytes_atomic`(原子寫入)」
file: `scripts/lumos:42900`:`os.replace(src, dst)` 是把一個已存在的檔搬到另一處,不是「寫入位元組」。
file: `scripts/lumos:40305`:`_write_bytes_atomic(path: Path, data: bytes)` 吃的是位元組,不是來源路徑。
- 這個 repo 裡 `os.replace(` 有 6 處(1314、40317、42886、42900、84468、87808)。其中 40317 在 helper 本體裡,spec 已豁免。
- 其餘每一處都會報「已有 `_write_bytes_atomic`,改用它」。對 42900 這類改名,那個建議做不到。
- 規則形狀只允許 `raw` 對一個 `helper`,沒辦法表達「只在寫入、不含搬檔」。
- 〈實務隱患〉只列了 `shlex.quote` 的誤報,沒提這個。

## F6 路徑前綴規則的「補了分隔符」判法有漏洞,f-string 與 `os.path.sep` 會被誤報
severity: minor
blocking: 否 只報不擋,屬誤報
引句:「而 `B` 不是「某值 `+ os.sep`」或「某值 `+ "/"`」——就報」
- 判法只認 `BinOp(+)` 加 `os.sep` 或字串常數 `"/"`。
- 以下常見的正確寫法會被報:
  - `d.startswith(f"{root}/")`:這是 `JoinedStr`,不是 BinOp。
  - `d.startswith(root + os.path.sep)`:`os.path.sep` 不是 `os.sep`。
  - `d.startswith(os.path.join(root, ""))`。
  - `root + "\\"`。
- `.startswith(f"...")` 這類寫法在 `scripts/lumos` 的實際出現我只抽到一處。誤報量有限,但 S8 沒列這類不報的案例。

## F7 設定檔型別寫錯時,spec 只涵蓋「不是清單」與「缺欄位」兩種
severity: major
blocking: 是 設定壞掉會讓檢查崩潰,而不是「略過加提醒」
引句:「設定不是清單或某項缺欄位時那項略過、印一句提醒;沒設定時這條不跑。」
- 沒涵蓋的輸入:
  - `.lumos/config.json` 本身不是物件,或不是合法 JSON。
  - `finding_rules` 是字串或物件(不是含 `helpers` 的物件)。
  - `helpers` 的某項是字串,不是物件。
  - `raw` 或 `helper` 是數字或 null。
  - `raw` 沒有點(例如 `"quote"`)。
  - `raw` 等於 `helper`。
  - 兩項 `raw` 相同、`helper` 不同。
- 字面實作的 `item["raw"].split(".")` 在以上任一種都會丟例外,一份壞設定就讓三條規則(包括 `json-shape`、`path-prefix`)全部掛掉。
- spec 的 S6 只驗了「沒有設定時不報」。

## F8 決策帳 `docs/.finding-rules-log.jsonl` 的讀法與版本變動沒寫
severity: minor
blocking: 否 屬資料壞時的退化行為,對正常使用影響小
引句:「同一類別以最後一筆為準(可改判)。」
- 讀這份帳沒有像讀審查帳那樣被明寫「壞的 JSON 行跳過」。`〈範圍〉2` 的容錯只寫給審查帳。
- 沒定義:
  - 「最後一筆」以檔案順序還是 `ts` 為準?
  - `decision` 不是 `accept`/`reject`,或 `accept` 沒有 `rule`,怎麼辦?
- `tax_version` 寫入了但沒人讀:類別表改版、某類被改名或移除後,舊決定指向不存在的類別,`candidates` 與 `stats` 怎麼呈現沒寫。

## F9 標題正規式會把非發現的標題當成發現,且 2MB 截斷可能切在發現中間
severity: minor
blocking: 否 只影響統計精度
引句:「標題行認 `##` 到 `####` 加編號(英文字母 1 到 3 個加數字)加標題」
- 英文字母 1 到 3 個加數字的寫法也會吃下 `## MD5 雜湊`、`## E2E 測試`、`### UTF8 處理`、`## SHA256 說明` 這類一般章節標題。
- 引句區塊(fence)裡引用的 `## F1 …` 也會算一條。
- 一個報告若超過 2MB,只讀前 2MB。我數過 `governance/review-reports/` 目前有 1 份超過。截在最後一條發現中間時,該條嚴重度可能因為沒讀到 `severity:` 而變成「其他」。這跟 S11 的「只讀前 2MB」一致,但沒寫對這條要怎麼標。

## F10 `fr/json-shape-unchecked` 沒定義模組層與巢狀函式
severity: minor
blocking: 否 屬規則邊界,只報不擋
引句:「同一個函式裡那個名字之後被取值」
- 模組層的 `x = json.load(f)` 後 `x["k"]`:沒有「函式」,規則是跑還是不跑?
- 巢狀函式:外層函式的 `isinstance(x, …)` 守衛,內層函式取值時算不算「同一個函式」?
- 在 `scripts/lumos` 光是 `json.load(s)` 就有 190 處,`return` 開頭的有 7 處。這些邊界一旦實作成「各函式自己看」,誤報量會被這兩個未定義點左右。

## 已讀無 finding
- 〈白話〉〈需求原話〉〈為什麼〉〈用詞〉:已讀,沒發現與程式碼現況矛盾的宣稱。
- 〈量測〉:已讀,數字是一次性查詢,我沒重算。
- 〈依據來源〉與〈回退〉:已讀,無 finding。
- 要列出的程式端引用我都核對了存在:`_canary_ledger_rows`(`scripts/lumos:28530`,壞行與超深巢狀行會跳過,吻合)、`_jsonl_append_verified`、`_rules_ids_from_json`、`_lint_sarif_claims`、`_sh_quote`、`_write_bytes_atomic`。

## 實務隱患逐類
- 資安:無。只讀卷證與程式碼,不連網,規則只做 AST 判讀、不執行被檢查的碼。
- 金流:無。
- 對外送出:無。
- 不可逆:無。決策帳只追加,還原即可。
- 效能:有,見 F4(遞迴深度)與 F9(2MB 截斷),30 秒預算本身我沒實測。
- 併發:`decide` 用 `_jsonl_append_verified`,同時兩個會談寫同一份帳,各自以新 `token` 自驗,我沒找到 spec 層的漏洞。

最嚴重 severity:major;blocking 共 6 條(F1、F2、F3、F4、F5、F7)。
