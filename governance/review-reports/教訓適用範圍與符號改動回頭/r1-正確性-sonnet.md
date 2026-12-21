severity: major

審的是 spec 凍結版(555ba025)。我對照程式驗過它引的函式與常數。引到的存在,但有幾處語意跟 spec 假設的不一樣。四種語言的符號切法我沒有實跑,下面是照 spec 字面推演的結果。

## 發現

**F1 預算用完或 git 讀不出時,changed 行根本走不到分流**
severity: major
blocking: 是(照字面實作,S11 的預算 0 秒那一列做不出來,而且只含 changed 的推送在預算用完時照擋)
- spec 段:範圍 7、做法 5、S11
- 引句:「預算設成 0 秒時含 changed 的行也只列出,同次推送裡另一篇的 when-file 行照既有規則判不了、照舊擋」
- 問題:分流只改在 `_drift_probe_check` 裡。但 `_drift_check_core` 在呼叫它之前就有三個提早返回,各自只回一條通用字串「超過預算」或「git 算不出…」,而且放進「判不了」那一類:
  - 建圖譜失敗。
  - 進入探針前預算已用完。
  - 算不出範圍事件。
  - 預算 0 秒時,第二個提早返回先成立,`_drift_probe_check` 不會被呼叫。changed 那行不會被列出,只會多一條通用的「超過預算」。
  - block 模式下 rc 仍是 1,預算耗盡或 git 失敗時,一個只有 changed 行的 repo 會被擋。
  - spec 只處理了 `_drift_probe_prepare` 失敗。「整段準備失敗」這句涵蓋不到這三處。
- 佐證:file: `scripts/lumos:74798-74823`(提早返回在探針之前);file: `scripts/lumos:75719-75740`(`_drift_probe_check` 才是 spec 改的地方)。

**F2 「只列出」類的元素是 dict,不是字串,spec 沒講怎麼搬**
severity: major
blocking: 是(照字面把原因字串放進第二個回傳值,推送閘會在 `f["kind"]` 處炸掉)
- spec 段:做法 5
- 引句:「含 changed 那組的每一種輸出——判定迴圈的成立與判不了、候選篩選的超過預算與讀不出——都改放進第二個回傳值(只列出)」
- 問題:
  - `_drift_probe_check` 現在的第二個回傳值固定是 `[]`。`_drift_check_c` 把 `listed` 交給 `_drift_split_acked` 和 `_drift_print_findings`。這兩支都要求 dict,欄位有 `kind`、`path`、`line`、`text`、`why`,且 `_DRIFT_KIND_NAMES[f['kind']]` 要查得到。
  - 要搬走的「判不了」「超過預算」「整段準備失敗」都是字串。準備失敗的字串連路徑和行號都沒有,無法合成 finding。
  - 另一個缺口:spec 要求含 `when-changed` 的行改印補指紋指令,但 `_drift_fix_hint(kind, path, line, names)` 拿不到行文字,認不出那一行有沒有 `when-changed`。
  - 「判不了」搬進 listed 之後,也會失去 `_drift_unknown_hint` 那條路。
- 佐證:file: `scripts/lumos:76472-76480`(`f["kind"]`);file: `scripts/lumos:77916-77921`;file: `scripts/lumos:78055-78075`;file: `scripts/lumos:76961`(函式簽名)。

**F3 Python「收尾行」規則遇到多行簽名會提早結束,本體改了指紋不變**
severity: major
blocking: 是
- spec 段:做法 4 Python
- 引句:「往後收到第一個縮排不大於定義行、而且不在三引號字串裡的非空非註解行為止」
- 輸入:`def f(\n    a,\n):\n    return 1`,把 `return 1` 改成 `return 2`。
- 壞在哪:
  - 簽名收尾的 `):` 縮排等於定義行,是「第一個縮排不大於定義行的非空行」,本體在這裡就結束。指紋只涵蓋 `def f(` 加參數行。
  - black、ruff format 產生的多行簽名都長這樣。
  - S7 只測單行簽名 `def f():`,抓不到。
- 另一個缺口:起點只用「行首 `def 名稱`」找,沒有跳過三引號內的行。存量漂移守衛 WHY(2026-09-29 乙代碼審 r1)已記過「docstring 範例 def 被當成定義」這個坑。spec 只讓結尾認得三引號,起點沒有。
- 佐證:file: `docs/lumos-toolchain-knowledge/Systems/存量漂移守衛.md:63`;file: `scripts/lumos:75560-75575`(`_defines` 為了這個坑才用 ast)。

**F4 Python 與 Kotlin 的本體尾端會吞到鄰居的註解,指紋變得不穩**
severity: major
blocking: 是(S7 第三列、S8 的「只改另一支函式不變」會被打破)
- spec 段:做法 4 Python、Kotlin `=` 本體
- 引句:「整段去掉共同的前導空白、每行去行尾空白、空行拿掉」
- 問題:
  - 結尾規則是「收到下一個非註解行為止」。介於本體末行與下一個宣告之間的註解行,字面上都落在本體裡。Kotlin 的 `=` 本體用剝過註解的文字判斷結尾,下一個函式的 KDoc 同樣被圈進來。
  - Python 例子:`f` 後面接一行頂格 `# --- 區段 ---`,再接 `def g`。
    - 改那行註解,`f` 的指紋變。
    - 把 `f` 整段包進 `if True:` 再縮排一層,頂格註解仍在原處。「共同前導空白」變成 0,`f` 的指紋變,違反 S7 的「整段重新縮排不應改變」。
  - Kotlin 的 `=` 本體還有一種提早結束:`fun h() = foo(\n  a\n).also {…}`。收尾那行 `).also {` 的縮排等於宣告行,`.also` 之後的內容不在本體裡。
- 佐證:file: `docs/lumos-toolchain-knowledge/Projects/教訓適用範圍與符號改動回頭_計劃.md`(spec 沒有任何修剪規則);file: `scripts/lumos:7895`(剝註解時保留長度,所以結尾是在剝過的文字上判,取字卻用原文)。

**F5 Java/C# 方法辨認的前置集合含 `>`,運算子與箭頭會把呼叫認成宣告**
severity: major
blocking: 是(S9 的「只改呼叫它的那一行不應改變指紋」在這些寫法下破功)
- spec 段:做法 4 Java、C# 方法
- 引句:「而且前一個字不是 `new`、`return`、`else`、`throw`、`await`、`case`、`yield`、`in`、`is`、`as`」
- 輸入:
  - C# `int Bar() => Foo();`
  - Java `Runnable r = () -> foo();`
  - `boolean b = a > foo(x);`
- 壞在哪:
  - 呼叫名前面是 `=>`、`->`、`>`,這個 `>` 在前置集合裡(給泛型收尾用)。
  - 右括號後接 `;`,符合「接 `{`、`=>`、`=` 或 `;`」。
  - `Foo` 被認成一個本體是 `;` 的宣告。綁 `Foo` 的指紋會隨 `Bar` 的表達式本體改動而變。
- 次要問題:排除字清單還漏了 `assert`、`do`,`assert foo(x);` 同樣被誤認。
- 佐證:spec S9、S10 的測試只用 `{ foo(1); }` 的語句形式,不會觸發。

**F6 Kotlin 沒有 `;`、沒有本體的宣告會搶到後面宣告的 `{`**
severity: major
blocking: 是
- spec 段:做法 4 Kotlin
- 引句:「本體:`{` 配到對應的 `}`;`=>` 或 Kotlin 的 `=` 收到這個敘述結束」
- 輸入:
  - `data class A(val x: Int)` 後面接 `class B { … }`。
  - 介面或抽象的 `fun foo(): Int` 後面接 `fun bar() { … }`。
- 壞在哪:
  - 沒有 `{`、`=`、`;` 的宣告,spec 沒定義本體。
  - 「宣告後面那個 `{`」會是下一個宣告的大括號,配對表找得到,所以不會落到「判不了」。
  - `A` 的指紋因此含 `B` 的本體,改 `B` 會誤標 `A`。
  - 另一種結果是認不出宣告,符號判成「不在」,條件立刻成立。
  - `;` 收尾只適用 Java 與 C#,Kotlin 沒有。
- 佐證:spec 的 Kotlin 測試(S8)只有 `{}` 與 `=` 兩種有本體的形狀。

**F7 空白壓縮與刪空行會漏掉字串內容的真改動**
severity: minor
blocking: 否(只提醒,影響範圍窄)
- spec 段:做法 4 指紋正規化
- 引句:「Kotlin/Java/C# 每段空白(含換行)壓成一格、去頭尾」
- 問題:
  - 壓縮套在整段原文上,字串字面值內也會被壓。例如把 `"a  b"` 改成 `"a b"`、Java text block 或 Kotlin raw string 的縮排與換行。
  - Python 的「空行拿掉」同樣會吃掉多行字串裡的空行。這些改動的行為都會變,指紋卻不變。
  - 「不判改了但意思沒變」那一句只涵蓋反方向,這個方向沒有被承認。
- 佐證:`_strip_c_comments` 已能給出字串範圍。壓縮時避開字串區段是可行的。

**F8 `drift fix` 的乾淨檢查會擋下 spec 主打的「剛寫下綁定時補指紋」**
severity: minor
blocking: 否(有明確訊息,可以先提交再補)
- spec 段:範圍 8
- 引句:「用途兩個:剛寫下綁定時補指紋;回頭看過、說明還成立、要繼續盯時重新定錨。」
- 問題:
  - `_drift_fix_load` 對所有會寫檔的 kind 先做乾淨檢查。筆記沒被 git 追蹤,或跟 HEAD 有差,就拒絕。
  - 剛寫完、尚未提交的那一行,正是第一個用途的情境,會被拒。
  - spec 的 S13 沒覆蓋這條,也沒說工作流是「先提交、再補指紋、再提交」。
- 佐證:file: `scripts/lumos:77170-77200`。

**F9 W5 自己的例外訊息出不來**
severity: minor
blocking: 否(內部缺口,實作者要自行補,不是行為錯)
- spec 段:做法 2
- 引句:「出錯只記 `tags["w5_error"]`、丟掉 W5 的項目、W4 照留」
- 問題:
  - `_ns_tag_hints_emit(root, items, fail)` 只吃 `fail`,而且 `if not items: return`。
  - `w5_error` 沒有通道到 emit。W4 沒有項目時,「這次沒跑完」那句不會印。
  - `_ns_tag_hints_collected` 在 `tags["error"]` 有值時回 `[]`,W5 的項目跟著消失,spec 沒說兩個錯誤鍵怎麼並存。
  - 另外 hinted 帳的 `lines` 是 `len(items)`,同一行同時有 W4 和 W5 會重複計。
- 佐證:file: `scripts/lumos:64298-64366`。

**F10 W5 兩條判準的定義有洞,加上跟既有規則矛盾**
severity: minor
blocking: 否(只提醒)
- spec 段:範圍 1、範圍 2、做法 2
- 引句:「而且所有 `[applies:]` 的值裡沒有真 bug 字樣」
- 問題:
  - 判準只看字樣有沒有出現,不看語意。`[applies:只在測試抓到真 bug 時;不適用:其他]` 剛好把教訓寫反,卻同時滿足「有不適用」和「有真 bug 字樣」,兩條提醒都不出。
  - 「不適用」只認 `[applies:]` 欄位內,所以被欄位外的字騙不到,這點是對的。
  - 筆記格子寫法的計劃〈範圍(G)〉寫「`[applies:]` 只寫具體路徑或模組」,spec 只引程式碼註解裡的「版本或範圍」。範本表若同時存在兩種說法,spec 沒處理。程式目前沒有機械檢查 G。
- 佐證:file: `docs/lumos-toolchain-knowledge/Projects/筆記格子寫法與過期檢查_計劃.md:87`。

**F11 記憶清掃那半的撤除條件沒有可量的資料來源**
severity: minor
blocking: 否
- spec 段:RETIRE-IF ①
- 引句:「記憶清掃的那一項同樣看 8 週內被點名的篇數有沒有減少,沒減少就撤」
- 問題:
  - 清掃程式唯讀、不寫治理帳,沒有任何機器紀錄可以回頭數「被點名幾篇」。
  - 用 `mtime` 14 天窗的 ② 本來就隨最近寫記憶的量起伏,不隨提醒有沒有人理起伏。
  - 這違反全域規則 4(寫不出機械可查的回頭條件)。

**F12 記憶清掃 ② 的雜訊與時間用完時的靜默截斷**
severity: minor
blocking: 否
- spec 段:範圍 3、做法 3
- 引句:「兩種都只印、不改檔,不需要圖譜也照跑,吃同一個時間預算」
- 問題:
  - ② 只要「14 天內改過、沒寫不適用」就點名。多數 feedback 記憶從不寫「不適用」,所以每次開場(安靜模式)只要有近期記憶就會出聲。
  - `Tally.lesson` 併進 `changed`,所以出聲不是偶發的。
  - `_Clock` 到期只設旗標,現有慣例由呼叫端把 `clock.expired` 轉成「結果不完整」。spec 沒指明。
  - ① 超過 10 篇的部分也沒有「還有 N 篇」。

**F13 撤除條件拒收只守在提交時,推送與掃描照樣收**
severity: minor
blocking: 否
- spec 段:範圍 5、做法 5
- 引句:「撤除條件那條路丟掉第二個回傳值不影響,因為撤除條件不收 changed」
- 問題:
  - 拒收放在 `_slot_retire_err`,只在提交時的筆記格子檢查會走到。
  - `_retire_lines` 的解析走 `_probe_parse`,`_PROBE_KEYS` 加了 changed 後照收。
  - 用跳過提交檢查寫進來的 `[retire:when-changed:…]`,在 `drift scan` 會被列成「撤除條件已經成立」。
  - 在推送時,第二個回傳值被丟掉,changed 行靜默消失。「因為不收」這個前提不成立。

**F14 白話說明跟實際行為不一致**
severity: minor
blocking: 否
- spec 段:白話導言
- 引句:「那段程式的本體一改,推送與掃描就點名這一行,直到有人加上結案標記」
- 問題:
  - 推送只在條件從不成立變成成立的那一次點名。起點已經過期的行,後續推送不再列。
  - `drift fix --kind changed` 把指紋重新定錨,也不需要 `[closed:]` 就讓那一行不再成立。
  - 「直到加 `[closed:]`」只對 `drift scan` 成立。

## 實務隱患(此功能碰到的風險類)

- 守衛與推送判定:見 F1、F2、F13,同一行既有 changed 又有別的鍵時,結果歸 listed 的做法本身是對的,但實作路徑有缺口。
- 效能與記憶體:Python 用行掃描、不用 ast,方向對。F3 與 F4 是正確性問題,不是效能問題。
- 跨編碼與跨平台:
  - `_drift_decode` 用 `utf-8-sig` 加 `replace`,非 UTF-8 的檔,不同的壞位元組會合成 U+FFFD,內容改了指紋也不變。
  - CRLF 與 autocrlf:Python 靠去行尾空白,Kotlin、Java、C# 靠空白壓縮,兩邊都穩。
  - 多載或同名定義的串接順序 spec 沒指定。實作若不固定順序,多載對調位置就會誤報。
- 相容:舊版 lumos 讀到 `when-changed` 會在提交時擋,spec 已寫。
- 資安與不可逆:路徑走 `_probe_bad_path`,磁碟樹排除符號連結,沒看到新的讀檔面。`drift fix` 只寫筆記,走原子寫入,可用 git 退回。
- 金流與對外送出:無,spec 已排除,我同意。

## 固定席節點逐條判

- **筆記內容閘**:該節點沒有合約行(0 條 KEY、0 條合約)。W4 那條 WHY 的要旨是「提醒各自隔離、一邊出錯不拖垮另一邊」,spec 的 W5 在 W4 同一個容器裡另包 try,做法對。要補的是 F9 的 emit 通道。判:不影響既有宣稱的行為,F9 是實作要補的缺口。
- **記憶過期清掃**:該節點的 KEY 是「報告尾那句下一步是工具自己的指示,要放在安全框外」。spec 只印篇名、不加下一步,不違反這條。若實作時在點名行後面加「請補不適用」之類的指示,必須放在框外。全程唯讀的宣稱不受影響,只用 `lstat`、不開檔。判:不影響,但 F12 的雜訊與 `clock.expired` 沒喊「不完整」,有違該檔「時間到了要喊結果不完整」的既有慣例。
- **存量漂移守衛**:
  - 該節點 WHY 寫「check 判不了算要處理,唯一例外是 RULE 撤除條件」(2026-09-28 與 10-02)。spec 新增 when-changed 這第二個例外,spec 沒有要求回頭更新這條 WHY。
  - 該節點 WHY 寫「Python 的 symbol/test 用 ast 認定義,避免 docstring 範例 def 被當成定義」,spec 的行掃描起點偏偏沒擋這個(F3)。
  - 判:會破壞「判不了算要處理」的現有文字敘述。程式面見 F1、F2,F3 對應 ast 那條 WHY。

「已讀,無 finding」的節:頭部、需求原話、為什麼、不做、預期值表(除 S7、S9、S11 以外)、依據來源。交叉引用的三篇計劃、三篇 Systems 節點、`governance/eval/stale-ref/report-2026-09-30.md` 與 spec 引的數字(2/30、665/2,685、20 處中 8 處標到)都核對過,存在且吻合。

最嚴重 severity:major;blocking 共 6 條(F1、F2、F3、F4、F5、F6)。
