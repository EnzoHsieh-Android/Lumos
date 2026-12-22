severity: major

## F1 修補後,`--repo` 指到子資料夾時整批漏檢
severity: major
blocking: 是
引句:「part = _ns_diff(repo_root, rng, "--", *[":(literal)" + x for g in groups[k:k + 200] for x in g], timeout=120)」
file: `scripts/lumos:55739`

- 輸入:git 庫裡的專案在子資料夾 `svc/`(`svc/.lumos/config.json`、`svc/m.py`),下 `finding-rules check --diff HEAD~1..HEAD --repo <庫>/svc`。
- 走到哪:`--name-status` 回的是相對庫根的 `svc/m.py`,但 `:(literal)svc/m.py` 這種 pathspec 是相對 `git -C svc` 的目前目錄解讀,實際在找 `svc/svc/m.py`。
- 壞在哪:第二次 diff 是空的,輸出「沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔)」,rc 0,也不列進「沒檢查」。
- 修前同一指令報出 1 處。cwd 放在 `svc/` 而不給 `--repo` 時會取到庫根,仍然正常;但那樣讀的是庫根的 `.lumos/config.json`,不是 `svc` 的。
- 修法方向:用 `:(top,literal)`。

來源:https://git-scm.com/docs/gitglossary (pathspec 是否相對目前目錄依指令而定,`top` 魔術字固定從工作樹根比)

歸因:有證據的修復回歸。修前 214c70c5 報 `svc/m.py:3`;修後 34888c5b 回「範圍裡沒改到 Python 檔」。

依據: repro: `python3.14 <副本>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <mono>/svc`(c1 把 `svc/m.py` 改成 `return json.loads(s)`)
```
== before --repo svc
審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  svc/m.py:3  fr/json-shape-unchecked  ...
== after --repo svc
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
rc=0
```

## F2 引用區塊裡的圍欄範例會被當成真的 `機檢:` 標記
severity: minor
blocking: 否
引句:「_FR_TAG_RE = re.compile(r"(?:[\s>|•]|[-*+](?=\s)|\d+[.)](?=\s)|\[[ xX]\])*機檢[:：]\s*(\S+)\s+(.+)")」
file: `scripts/lumos:54827`

- 輸入:intake 裡在引用區塊中放圍欄範例:第一行 "> ```",第二行 "> 機檢:x a#F1",第三行 "> ```"。
- 走到哪:`_visible_lines` 不認引用容器裡的圍欄,修後的正則又跳過 `>`。
- 壞在哪:範例被算成明確標記。若席名與編號對得上,那條發現會被多歸一類。CommonMark 規定這是程式碼區塊。
- 相鄰情況:清單項裡的圍欄、四格縮排的程式碼區塊、HTML 註解裡的標記,修前修後都照算。

來源:https://spec.commonmark.org/0.31.2/#fenced-code-blocks

歸因:有證據的修復回歸(僅引用區塊這一例)。同一輸入修前回 `[]`,修後回 `[(2,'x','a#F1')]`。清單、縮排、註解三例是原有漏查。

依據: repro: 對兩版各 import `scripts/lumos`,跑 `_visible_lines` 後接 `_FR_TAG_RE.match`(先拿掉 `**` 與反引號)
```
before quote_fence  []
after  quote_fence  [(2, 'x', 'a#F1')]
```

## F3 SARIF 不帶「沒檢查」的資訊,看起來像乾淨
severity: minor
blocking: 否
引句:「def _fr_write_sarif(path, hits):」
file: `scripts/lumos:55879`

- 輸入:對語法錯誤的檔(或超過上限的檔)跑 `check bad.py --sarif o.sarif`。
- 走到哪:`_fr_write_sarif` 只收 `hits`,`skipped` 與 `checked` 沒傳進去。
- 壞在哪:文字輸出寫「三條規則都沒跑」,SARIF 卻是 `"results": []`,沒有任何 `invocations` 或 `toolExecutionNotifications`。只讀 SARIF 的下游分不出沒查和查過乾淨。
- 同類工具 semgrep 的接線端已有人回報同一個問題。

來源:https://github.com/panopticon-scanner/panopticon/issues/3193 (超過 1MB 的檔在 SARIF 裡沒有痕跡,涵蓋率讀起來像完整;這條只看過搜尋摘要)、https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/os/sarif-v2.1.0-errata01-os-complete.html (目錄有 `toolExecutionNotifications`;該節內文沒抓到)

歸因:有證據的原有漏查。兩版的 SARIF 都是 `results: []`、0 筆通知;修後只改了文字輸出。

依據: repro: `python3.14 <副本>/scripts/lumos finding-rules check bad.py --repo <庫> --sarif o.sarif`(`bad.py` 內容 `def (:`)
```
沒有可檢查的 Python 檔,三條規則都沒跑。
  bad.py——語法錯誤(第 1 行)
grep -c toolExecutionNotifications o.sarif → 0
   "results": []
```

## F4 SARIF 缺 GitHub 文件列為必填的欄位
severity: minor
blocking: 否
引句:「def _fr_write_sarif(path, hits):」
file: `scripts/lumos:55879`

- 輸入:任何 `--sarif` 輸出,上傳到 GitHub code scanning。
- 走到哪:`rules[]` 只有 `id` 與 `shortDescription`,`results[]` 只有 `startLine`,沒有 `partialFingerprints`。
- 壞在哪:GitHub 文件把 `fullDescription.text`、`help.text`、`partialFingerprints`、`region.startColumn/endColumn` 列為必填。指紋缺少時 upload-sarif 動作會嘗試補。
- 我沒有實際上傳,是否會被拒收**未能重現**。
- 另外,給 repo 外的路徑時 `uri` 會是 `/abs/...` 這種沒有 `file:` 的絕對路徑(讀碼推得,沒跑)。

來源:https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning

歸因:未判定(只核對了文件,沒有上傳實驗)。

依據: file: `scripts/lumos:55879`

## F5 `--diff` 把 `.py` 符號連結當成「檢查了 1 支」
severity: minor
blocking: 否
引句:「blobs = _nodehome_cat_blobs_capped(repo_root, sub, _FR_MAX_SRC_BYTES, timeout=120,」
file: `scripts/lumos:55833`

- 輸入:提交只新增 `link.py -> other.py` 這個符號連結。
- 走到哪:右端那一版讀到的 blob 是目標路徑字串 `other.py`,它剛好是合法的 Python 運算式。
- 壞在哪:輸出「三條規則都沒有命中(檢查了 1 支)」,實際沒讀到任何原始碼。沒看檔案模式 120000。

來源:https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning (符號連結檔的結果要用解析後的路徑回報)

歸因:有證據的原有漏查。修前同一輸入印「沒有命中」,修後印「檢查了 1 支」。

依據: repro: `ln -s other.py link.py`、提交,再跑 `finding-rules check --diff <c1>~1..<c1>`
```
== before symlink
三條規則都沒有命中(只看範圍裡改到的行)。
== after symlink
三條規則都沒有命中(檢查了 1 支,只看範圍裡改到的行)。
```

## F6 只用 CR 換行的檔,`--diff` 漏掉路徑模式抓得到的命中
severity: minor
blocking: 否
引句:「for _o, _d, n, adds in f["segs"]」
file: `scripts/lumos:55784`

- 輸入:`cr.py` 內容為 `import json\rdef f(s):\r    return json.loads(s)\r`。
- 走到哪:git 只認 LF,改到的行是 {1};Python 把 CR 也當換行,命中在第 3 行。
- 壞在哪:交集為空,`--diff` 回「沒有命中(檢查了 1 支)」;給路徑則報 `cr.py:3`。
- 這種換行很少見。

來源:https://docs.python.org/3/reference/lexical_analysis.html (CR 是合法的實體行結尾)

歸因:有證據的原有漏查。兩版 `--diff` 都沒有命中;路徑模式只在修後版跑過。

依據: repro: `finding-rules check --diff <c2>~1..<c2>` 對照 `finding-rules check cr.py`
```
== after CR
三條規則都沒有命中(檢查了 1 支,只看範圍裡改到的行)。
== CRpath
  cr.py:3  fr/json-shape-unchecked  ...
```

## F7 直線覆寫後,已經失效的第一次 json 讀取也被報
severity: minor
blocking: 否
引句:「uses = qline[i:j] if j > i else qline[i:i + 1]」
file: `scripts/lumos:55578`

- 輸入:函式內依序 `d = json.loads(a)`、`log(d)`、`d = json.loads(b)`、`return d['x']`。
- 走到哪:第一段沒有取值,退而指到後面第一個取值。
- 壞在哪:第 3 行也被報,但第一個值已被無分支的重新指派蓋掉,到不了第 6 行。`--diff` 只改到第 3 行時會出誤報。
- 兩個分支各讀一次的修復案例本身有效(見〈三問〉)。

來源:https://en.wikipedia.org/wiki/Reaching_definition (中間的重新指派會終止前一個定義)

歸因:有證據的修復回歸(精確度)。修前只報第 5 行,修後報第 3 與第 5 行。

依據: repro: `_fr_check_source(src, "x.py", [])`
```
before straight_overwrite [(5, [5, 6])]
after  straight_overwrite [(3, [3, 6]), (5, [5, 6])]
```

## F8 try 豁免清單跟實際會丟的例外對不上
severity: minor
blocking: 否
引句:「_FR_EXEMPT_EXC = frozenset({"Exception", "BaseException", "TypeError", "AttributeError", "KeyError"})」
file: `scripts/lumos:55290`

- 輸入一:`x = json.loads(s)['a']` 包在 `except KeyError` 裡。`s='[1]'` 時丟的是 `TypeError`,接不住。
- 輸入二:`d.get('a')` 包在 `except TypeError` 裡。`d` 是清單時丟的是 `AttributeError`,接不住。
- 壞在哪:兩例都不報,但規則訊息說的那種當掉照樣發生。
- 這份清單跟計劃筆記寫的一致,所以是規格層的缺口。

來源:https://docs.python.org/3/library/exceptions.html (例外型別;這頁我沒抓取,例外型別是本機實跑確認的)

歸因:有證據的原有漏查。兩版都回 `[]`。

依據: repro: `_fr_check_source` 加 `python3.14 -c` 實跑取值
```
json_keyerror_only [] ;json_typeerror_get []
d["a"] -> TypeError
d.get("a") -> AttributeError
```

## F9 原始 API 只抓直接呼叫,當函式傳出去就漏
severity: minor
blocking: 否
引句:「h = raw_map.get(full)」
file: `scripts/lumos:55523`

- 輸入:`' '.join(map(shlex.quote, a))`,或 `q = shlex.quote` 之後 `q(a)`。
- 走到哪:`_fr_check_source` 只看 `ast.Call` 的 `func`。
- 壞在哪:兩例都不報。計劃說借用的 Ruff TID251 會檢查屬性存取,不限呼叫。
- 反向誤報:`from shlex import quote` 之後又 `def quote` 遮蔽它,呼叫 `quote(a)` 仍被報。

來源:https://docs.astral.sh/ruff/rules/banned-api/ 、https://raw.githubusercontent.com/astral-sh/ruff/main/crates/ruff_linter/src/rules/flake8_tidy_imports/rules/banned_api.rs

歸因:有證據的原有漏查。兩版結果相同。

依據: repro: `_fr_check_source(src, "x.py", [shlex.quote→_sh_quote])`
```
raw_map_ref []
raw_assigned_ref []
def_shadows_import [('raw-api-has-helper', 5)]
```

## F10 `json.loads(s) or {}`、海象運算子、轉一手別名都不報
severity: minor
blocking: 否
引句:「if isinstance(p, (ast.Assign, ast.AnnAssign)) and p.value is call:」
file: `scripts/lumos:55615`

- 輸入一:`d = json.loads(s) or {}` 之後 `d.get('a')`。`or {}` 擋不掉非空清單或字串。
- 輸入二:`if (d := json.loads(s)): return d['a']`。
- 輸入三:`d = json.loads(s); e = d; return e['a']`。
- 走到哪:父節點是 `BoolOp` 或 `NamedExpr`,不進指派判讀;別名不追。
- 壞在哪:三例都不報。

來源:https://docs.python.org/3/library/json.html (`loads` 可回傳清單、字串、`None`;這頁我沒抓取)

歸因:有證據的原有漏查。兩版都回 `[]`。

依據: repro: `_fr_check_source(src, "x.py", [])`
```
json_or_default [] ;json_walrus [] ;json_alias []
```

## F11 幾種 Markdown 寫法的標記默默不算,也不列進對不到清單
severity: minor
blocking: 否
引句:「_FR_TAG_RE = re.compile(r"(?:[\s>|•]|[-*+](?=\s)|\d+[.)](?=\s)|\[[ xX]\])*機檢[:：]\s*(\S+)\s+(.+)")」
file: `scripts/lumos:54827`

- 輸入:`__機檢:x a#F1__`、`*機檢:x a#F1*`、`### 機檢:x a#F1`、`| F1 | 機檢:x a#F1 |`(第二格)。
- 走到哪:只先拿掉 `**` 與反引號,然後從行首比對。
- 壞在哪:四例都回 `[]`,`stats` 的「對不到」也看不到。`__x__` 在 CommonMark 裡跟 `**x**` 同樣是粗體。
- 表格尾端還有別格時(`| 機檢:x a#F1 | 備註 |`),ref 會帶到下一格;這種會列進「寫法要是」,看得見。

來源:https://spec.commonmark.org/0.31.2/#emphasis-and-strong-emphasis (底線強調那節沒抓到內文)、https://github.github.com/gfm/#tables-extension-

歸因:有證據的原有漏查。四例兩版都回 `[]`。

依據: repro: 對兩版跑 `_visible_lines` 加 `_FR_TAG_RE`
```
strike [] / italic [] / underscore_bold [] / heading [] / table_2nd_cell []
```

## F12 計劃筆記仍寫超大檔「只解析改到的頂層陳述」
severity: minor
blocking: 否
引句:「帶 `--diff` 時語法單元超過上限就只解析碰到改到的行的頂層陳述」
file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:124`

- 輸入:下一個 session 照〈做法〉第 8 項理解行為。
- 走到哪:修補已整段拿掉 `_fr_chunk`,改成整支列進「沒檢查」。
- 壞在哪:同一篇的條款 S18、預期值表與 REVISIT 寫的是「已否決」,第 124 行寫的是相反的舊行為。

來源:https://docs.sonarsource.com/ (本條是篇內自相矛盾,外部來源不適用,這個網址沒抓取)

歸因:有證據的修復回歸。修補刪了程式裡的區塊解析,這行沒跟著改。

依據: file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:124`

## F13 說明字串仍寫「兩端可以是提交或樹」
severity: minor
blocking: 否
引句:「兩端可以是提交或樹(空樹當起點也行)」
file: `scripts/lumos:55727`

- 輸入:`--diff "<c1>..<c2>^{tree}"`。
- 走到哪:修後的 `_fr_range_ends` 要求終點是提交。
- 壞在哪:rc 2「終點要是提交」,跟同一支檔的說明字串相反。計劃筆記寫的是新行為。

來源:https://git-scm.com/docs/gitrevisions (`<rev>^{tree}` 語法;這頁我沒抓取)

歸因:有證據的修復回歸(說明與行為脫節)。修前同一指令 rc 0,修後 rc 2。

依據: repro: `finding-rules check --diff "<c1>..<c2>^{tree}" --repo <庫>`
```
== before tree-end
rc=0
== after tree-end
擋下:git 認不得範圍 '28b364e..9eb2de7^{tree}' 的終點 '9eb2de7^{tree}'(要是提交)
rc=2
```

## F14 超過 2MB 的席報告被截斷,沒有任何提示
severity: minor
blocking: 否
引句:「text = _fr_read_head(fp, _FR_MAX_REPORT_BYTES)」
file: `scripts/lumos:54894`

- 輸入:約 2.2MB 的合格席報告,唯一一條 `## F1` 發現放在檔尾。
- 走到哪:只讀前 2MB。
- 壞在哪:`stats` 印「0 個迴圈抽得出發現」,「沒抽到」也是 0,沒講有檔被截斷。
- 同類工具要能列出略過的檔。

來源:https://docs.semgrep.dev/kb/rules/rule-file-perf-principles (semgrep 預設單檔 1MB,略過清單要加 `--verbose` 看;只看過搜尋摘要)

歸因:有證據的原有漏查。兩版都回 0 條。

依據: repro: 造上述報告後跑 `finding-rules stats --repo <庫>`
```
卷證:0 個迴圈抽得出發現(代碼審 0、設計審 0),共 0 條。
```

## 逐條判定
- 派工沒有給我 manifest 或圖譜鏡頭清單,這一節沒有條目可判。
- 世界對照 1(Markdown):F2、F11。
- 世界對照 2(git):F1、F5、F6、F13。改名、`-z` 解析、加引號檔名沒有發現差異(後兩者是讀碼,沒造案例)。
- 世界對照 3(大檔):略過並列出的做法跟同類工具方向一致,缺口是 F3、F14。semgrep 只看到搜尋摘要,SonarQube、ruff、pylint 的超大檔處理沒有查到原文。
- 世界對照 4(AST 規則):F7–F10。路徑規則建議用 `commonpath`、不用 `commonprefix`,跟查到的資料一致。bandit、semgrep 社群規則、CodeQL 有無同類路徑規則,沒有查到。
- 世界對照 5(SARIF):F3、F4。

## 三問
**① 原問題的修復效果有什麼行為證據?** 以下各是同一案例的修前、修後結果:

| 案例 | 修前 214c70c5 | 修後 34888c5b |
|---|---|---|
| if/else 兩分支各 `json.loads`,之後取值 | 只報第 6 行 | 報第 4、6 行 |
| `**機檢:…**`、`> 機檢:…`、`- [ ] 機檢:…` | 三例都回 `[]` | 三例都算到 |
| `--diff 4b825dc..HEAD`(空樹縮寫) | rc 2 認不得 | rc 0,報 1 處 |
| `docs` 是符號連結時 `decide --reject` | 寫到 repo 外,rc 0 | 擋下,rc 2 |

加引號的二進位檔、超大檔改為整支略過、同名重複指派的效能,我沒有做兩版對照,**未判定**。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- `d = json.loads(a); d = json.loads(d['k']); d['x']`:兩版都報第 3、4 行,一致。
- 句中引述「上輪寫過 機檢:…」:兩版都回 `[]`,一致。
- 庫根跑 `--diff`(F1 的同一個庫):兩版都報 1 處,一致;`--repo` 指子資料夾壞掉(F1)。
- 相鄰退步:F1、F2、F7、F13。
- `_escape_log_guard` 的父層檢查會影響逃逸帳的呼叫端,我沒有對 `lumos escape` 做兩版案例,**未判定**。
- 沒有跑測試總檔,不對整體有無回歸下結論。

**③ 新發現在修前、修後的結果?** 各條的「歸因」行已列出。F4 未判定;F6 的路徑模式只在修後版跑過。

我的臨時目錄 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/世界-sonnet56` 已刪除,repo 沒有改動。F8、F10、F12、F13 附的部分來源網址沒有實際抓取,條內已標明。

最高等級是 major(只有 F1,需要擋;其餘 13 條都是 minor)。

Sources:
- [gitglossary](https://git-scm.com/docs/gitglossary)
- [CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/)
- [GFM 表格](https://github.github.com/gfm/#tables-extension-)
- [GitHub SARIF 支援](https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning)
- [SARIF 2.1.0](https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/os/sarif-v2.1.0-errata01-os-complete.html)
- [panopticon issue 3193](https://github.com/panopticon-scanner/panopticon/issues/3193)
- [semgrep 效能原則](https://docs.semgrep.dev/kb/rules/rule-file-perf-principles)
- [ruff banned-api](https://docs.astral.sh/ruff/rules/banned-api/)
- [Python 詞法分析](https://docs.python.org/3/reference/lexical_analysis.html)
- [Reaching definition](https://en.wikipedia.org/wiki/Reaching_definition)
