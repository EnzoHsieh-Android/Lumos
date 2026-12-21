severity: major

## 逐節

- 〈需求原話〉〈為什麼〉〈範圍〉1–3、4、7–9、〈不做〉〈回退〉〈依據來源〉:已讀,無 finding。
- 交叉引用:`[[Projects/守檔筆記對照改動_計劃]]`、`[[Projects/筆記格子寫法與過期檢查_計劃]]`、`[[Projects/回頭條件消失式與生來成立_計劃]]` 三篇我沒逐一開檔核對存在,交編排者。
- 引到的函式都在:`_ns_tag_hints_collect`、`_strip_c_comments`、`_rg_bracket_map`、`_PROBE_KEYS`、`_probe_value_err`、`_drift_cond_split`、`_slot_retire_err`、`_DRIFT_FIX_*`、`Tally`、`_Clock`、`_read_own_file`、`frontmatter()`。
- 我造小檔案實跑了 `_strip_c_comments` 與 `_rg_bracket_map`。5.4MB 的 Java、C#、Kotlin 檔切一遍約 0.1~0.3 秒,大檔效能沒問題。
- 我沒有實作 Python 縮排掃描。下面 1~4 是照 spec 字面推演,不是跑出來的結果。

## Findings

**1. Python 多行簽名:本體在簽名右括號就被截斷**
- spec 段落:〈做法〉4,Python 縮排掃描。
- 引句:
「往後收到第一個縮排不大於定義行、而且不在三引號字串裡的非空非註解行為止」
- 問題:輸入 `def f(\n    a,\n):\n    return 1`。black 風格的 `):` 縮排等於 `def` 的縮排,字面上「縮排不大於定義行」成立,本體只收到簽名為止。之後改 `return 1` 指紋不變,綁定靜默失效,整個功能漏掉。
- 條款缺口:S7 只測單行簽名。
- 佐證:file: `scripts/lumos:75111` 的 `_probe_parse` 是逐條件 AND,沿用同一種「字面規則」風格;簽名換行的案例在 spec 全文沒出現。
severity: major
- blocking: 是。字面實作會漏掉整類函式的偵測。

**2. Python 本體吞進下一個函式上方的註解與空行**
- spec 段落:〈做法〉4。
- 引句:
「往後收到第一個縮排不大於定義行、而且不在三引號字串裡的非空非註解行為止」
- 問題:終止點是「非空非註解行」,中間的註解行屬於前一個函式的本體。正規化只拿掉空行、保留註解(「註解改了算變」)。輸入是 `f` 後面接 `# ── 段落標題 ──` 再接 `def g()`。改那行標題,`f` 的指紋就變,但 S7 要求「只改同檔另一支函式不應改變」。
- 佐證:file: `scripts/hooks/claude/memory-sweep.py:290` 是這種頂格段落註解,緊貼在下一個定義上方。
severity: major
- blocking: 是。字面實作會對沒動的函式誤報。

**3. 三引號字串辨識沒有演算法,〈實務隱患〉說的緩解對 Python 不存在**
- spec 段落:〈做法〉4 與〈實務隱患〉「誤判」。
- 引句:
「處理:配不平就判不了,判不了也只列出、不擋。」
- 問題:「配不平就判不了」是〈做法〉4 為 Kotlin、Java、C# 寫的括號平衡檢查。Python 那一支只有縮排掃描,沒有任何機制能算「配不平」。
- 實例:Python 原始碼裡 `'"""'` 這種字串(`if tok in ('"""', '"'):`)。簡單的 `"""` 計數切換會把整段誤判成「在字串裡」,函式本體就一路延伸到檔尾。
- 佐證:file: `scripts/lumos:7960`;`scripts/lumos:7930` 的 `_KT_CODE_STOP` 也含 `"""`。主程式有 17 行是這種奇數個 `"""` 又不是 docstring 邊界。
severity: major
- blocking: 是。要嘛指定用 tokenize,要嘛承認 Python 沒有判不了的出口。

**4. Python 模組層變數:多行字串常數被頂格文字截斷**
- spec 段落:〈做法〉4。
- 引句:
「的指定收到下一個頂格非空行為止」
- 問題:這句沒有「不在三引號字串裡」的豁免,只有 def 那句有。輸入是 `PROMPT = """\n頂格的範本文字\n"""`,本體只剩第一行。模板、SQL、heredoc 常數改了不會被偵測。
- 另外 `名稱 =` 的辨識沒說明是否排除 `==`、元組解包 `a, b =`、類別內的屬性。類別內的 `x = lambda` 找不到,條件永遠成立。
severity: major
- blocking: 是。

**5. Kotlin、Java、C# 沒有大括號本體的型別宣告沒有終止規則**
- spec 段落:〈做法〉4。
- 引句:
「本體:`{` 配到對應的 `}`;`=>` 或 Kotlin 的 `=` 收到這個敘述結束」
- 問題:型別宣告只有 `class|interface|object|enum|record|struct 名稱`,沒有收尾規則。「參數右括號之後接 `{`、`=>`、`=`、`;`」只描述方法。
- 輸入:Kotlin `data class P(val x: Int, val y: Int)`、`class E : Exception()`、C# `record P(int X);`。它們沒有 `{`,字面上會去配後面別的宣告的 `{`,綁定 `P` 的指紋變成別人的本體;或落到「找不到對應」而判不了。
- 另外沒說明主建構子的 `(…)` 與 `: Base(…)` 怎麼略過。
severity: major
- blocking: 是。Kotlin 的 data class 與 C# 的 record 是慣用形。

**6. 一行兩個 `when-changed` 是 AND,漏報會靜默**
- spec 段落:〈範圍〉5、7,〈做法〉6。
- 引句:
「那一行有兩個 `when-changed` 時應不改並請人手動」
- 問題:spec 只處理了 fix。判定走現有的 `_drift_probe_line`,「全部條件成立才算成立」,只要有一個 False 就是 False。
- 輸入:`[when-changed:a.py::f@..][when-changed:a.py::g@..]`。只改 f,整行 False,不點名。作者以為「兩段任一改就點名」,實際要兩段都改。
- 另外沒寫指紋(判不了)加上另一個確定 False 的條件,整行也靜默 False。
- 要嘛〈範圍〉5 明文拒收第二個 `when-changed`,要嘛寫明 ALL 語意。
- 佐證:file: `scripts/lumos:75654`(`_drift_probe_line` 的 `any(x is False ...)`)。
severity: major
- blocking: 是。

**7. `drift fix --kind changed` 的乾淨檢查讓「剛寫下綁定時補指紋」第一次就走不通**
- spec 段落:〈範圍〉8、〈做法〉6。
- 引句:
「用途兩個:剛寫下綁定時補指紋;回頭看過、說明還成立、要繼續盯時重新定錨。」
- 問題:`cmd_drift_fix` 的 `_drift_fix_load` 對非 dry-run 都做乾淨檢查。那篇筆記要在 git 追蹤、且跟 HEAD 沒差(或只剩工具自己留下的改動)。剛寫的那一行是未提交改動或未追蹤檔,fix 會回「有未提交的改動(不是 drift fix 自己留下的)」或「沒被 git 追蹤」。
- 作者又沒辦法自己算指紋,等於先提交一次沒指紋的行(推送時被列成「判不了,只提醒」),再 fix,再提交一次。spec 沒寫這個順序。
- S13 的測試必須先提交再 fix,spec 沒講。
- 佐證:file: `scripts/lumos:77161`(`_drift_fix_clean_err`)與 `scripts/lumos:77192`(`if not o.get("dry_run") and kind != "c4"`)。
severity: major
- blocking: 是。字面流程第一次使用就被擋,合約漏洞。

**8. 〈白話〉開頭說推送一直點名,實作只在轉變時列**
- spec 段落:〈白話〉。
- 引句:
「那段程式的本體一改,推送與掃描就點名這一行,直到有人加上結案標記」
- 問題:推送走 `_drift_probe_judge` 的轉變判定,起點早就成立的行不列。第二次推送碰到同一個函式不會再點名,只有 `drift scan` 會一直列。
severity: minor
- blocking: 否。文件精度問題,行為本身合理。

**9. 不能寫的符號名:Kotlin 反引號名、C# `@` 前綴識別字**
- spec 段落:〈範圍〉5、〈做法〉5。
- 引句:
「呼叫端再用新的小函式從名稱那段最後一個 `@` 切出指紋」
- 問題:`src/a.cs::@class` 沒寫指紋時,最後一個 `@` 在名稱開頭,切成名稱空、指紋 `class`,提交被擋為「寫錯」。連 8 個十六進位字的 `@deadbeef` 也會誤切。
- Kotlin `` `name` `` 在 `_probe_lines` 被 `_strip_inline_markup` 當行內程式碼剝掉,名稱變空。when-gone 有專屬訊息,changed 沒有。
- spec 沒寫這些不支援。
- 另外 Kotlin 反引號名裡若有單邊括號(`` fun `a (b`() ``),剝註解字串後括號個數失衡(實測 `(` 3 個、`)` 2 個),整個檔判不了。
- 佐證:file: `scripts/lumos:75111`(`_probe_parse`);file: `scripts/lumos:375`(`_strip_inline_markup`)。
severity: minor
- blocking: 否。落在判不了或提交時報寫錯,只提醒、不擋推送。

**10. C# `#if/#else` 各開一個 `{` 時,整個檔判不了**
- spec 段落:〈做法〉4 判不了的條件。
- 引句:
「剝註解字串後的文字裡 `()` 與 `{}` 各自左右個數不相等」
- 問題:這句沒有排除預處理分支。實測 `#if X / void F() { / #else / void F() { / #endif` 的 `{` 3 個、`}` 2 個,整個檔所有符號都判不了。Unity 的 C# 常見。
- 判不了只列出、不擋,所以只是降級。
severity: minor
- blocking: 否。

**11. 沒支援的符號種類(C# 屬性、Kotlin `val`、類別內屬性)靜默變成永遠成立**
- spec 段落:〈範圍〉5。
- 引句:
「條件成立 = 那支檔現在的那個符號本體算出的指紋跟寫下的不同,或檔不在、符號不在。」
- 問題:作者綁了 spec 沒支援的符號,提交時沒有任何檢查,第一次掃描就「符號不在 → 成立」,以後每次 `drift scan` 都列、推送時也點名。作者沒辦法分辨是真漂移還是沒支援。
- 同名多載與巢狀類別同名方法全併一個指紋(spec 已寫)。`__init__` 與 `run` 這類名字會很吵,但這是設計選擇。
severity: minor
- blocking: 否。

**12. 非 UTF-8 檔與 CRLF 的指紋行為沒寫**
- spec 段落:〈做法〉4 判不了與正規化。
- 引句:
「判不了的條件:含 NUL,或剝過註解字串的文字裡」
- 問題:判不了只列 NUL。讀檔走 `_drift_decode`(`errors="replace"`),Big5、Latin-1 的位元組全變成同一個 U+FFFD,改動被吃掉。`_drift_gone_text` 對同一件事回「不是 UTF-8」判不了,兩邊不一致。
- Python 的「每行去行尾空白」沒說是否含 `\r`。如果寫成 `rstrip(" \t")`,git 的 blob(LF)與工作目錄(autocrlf 後 CRLF)算出不同指紋,fix 寫入的值推上去就成立。`splitlines()` 還會在 `\f`、U+2028 斷行。
- 佐證:file: `scripts/lumos:75333`(`_drift_decode`)與 `scripts/lumos:75367`(`_drift_gone_text`)。
severity: minor
- blocking: 否。

**13. 指紋大寫十六進位被拒收,條款沒測**
- spec 段落:〈範圍〉5、S6。
- 引句:
「指紋是 8 個小寫十六進位字,可以先不寫」
- 問題:`[when-changed:src/a.kt::f@0123ABCD]` 在提交時被擋成「寫錯」。spec 沒說要不要先轉小寫,S6 也沒有大寫的輸入。錯誤訊息要明講「小寫」。
severity: minor
- blocking: 否。

**14. 判不了的原因怎麼傳出來沒有機制**
- spec 段落:〈做法〉5 判定。
- 引句:
「沒寫指紋 → 判不了(原因寫「還沒寫指紋,跑 drift fix … --kind changed 補」並印出現在的指紋)」
- 問題:這句引句內含「」,與格式規則衝突,僅供對位。`_DriftProbeTree.one` 回 True/False/None,沒有原因欄位。既有的點名走 `_drift_row_unread` 與 `_drift_bad_note`,只認「哪支檔讀不出」。要印「現在的指紋」得改回傳形狀,spec 沒列。
- 佐證:file: `scripts/lumos:75578`(`one`)、`scripts/lumos:75818`(`_drift_row_unread`)。
severity: minor
- blocking: 否。

**15. W5 的例外旗標沒接到印出那端,同行可能出兩條 W5**
- spec 段落:〈做法〉2。
- 引句:
「出錯只記 `tags["w5_error"]`、丟掉 W5 的項目、W4 照留」
- 問題:`_ns_tag_hints_collected(tags, warns, fail)` 只讀 `tags["error"]`,`w5_error` 要另外傳到 `_ns_tag_hints_emit`。一條 PITFALL 同時缺 applies 又有動作字眼,會印兩條 W5,spec 沒說是否合併。
severity: minor
- blocking: 否。

**16. 記憶清掃沒處理沒有開頭欄位、`type` 的寫法、未來修改時間**
- spec 段落:〈做法〉3。
- 引句:
「所以對已經讀成功的檔另外 `os.lstat` 一次取修改時間」
- 問題:
  - `frontmatter()` 沒有開頭欄位時回 None,spec 沒說這種檔略過。
  - 「找一行 `type: feedback`」沒說明是否容忍 `type: "feedback"`、行尾註解或 `node_type:`(未錨定的正規式會誤中)。
  - 修改時間在未來時,「最近 14 天」的判法沒下界,這篇永遠算最近,每次開場都點名。
  - cp、rsync、備份還原會把所有檔的修改時間重設成現在。上限是 5 篇,所以只是吵。
- 佐證:file: `scripts/hooks/claude/memory-sweep.py:294`(`frontmatter`)。
severity: minor
- blocking: 否。

## 固定席節點

- 〈Systems/筆記內容閘〉:不影響,W5 走同一個容器與開關,不進違規清單。條件是第 15 條的 `w5_error` 要接到 `fail`。
- 〈Systems/記憶過期清掃〉:不影響唯讀與預算合約。`lesson_scope` 自建 `_Clock`、不寫檔,而且 `Tally.changed` 要加 `lesson`(spec 已寫)。第 16 條是邊界缺口,不破壞合約。
- 〈Systems/存量漂移守衛〉:設計上「只列出不擋」成立,但第 6、7 條的字面行為會讓合約「點名直到結案」在這兩種輸入下失效。

最嚴重等級 major。blocking 共 6 條(1、2、3、4、5、6、7 中 1~7 共 7 條,其中 8 為 minor,實際 blocking 是 1、2、3、4、5、6、7 共 7 條)。

最後一行:最嚴重等級 major,blocking 共 7 條。
