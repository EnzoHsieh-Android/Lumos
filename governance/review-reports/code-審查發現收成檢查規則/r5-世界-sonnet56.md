severity: minor

以下是「世界-sonnet56」席的結果。最嚴重的幾條都是這次修補帶進來的小缺口,沒有 blocker 或 major。行號以 `1fd7951ef` 為準。

## F1 二進位、符號連結、超大檔被說成「只有刪行、改名或改權限」

severity: minor
blocking: 否
引句:「有改到 Python 檔、只是沒有新增行(只刪行、純改名、只改權限)」

`scripts/lumos:56269`

- 輸入:範圍裡唯一的 Python 檔是新增的二進位 `b.py`(內容含 NUL),或新增的符號連結 `l.py`。超過 32MB 的檔走同一段,但沒有實跑。
- 路徑:`_fr_check_diff` 在剔除讀不了的檔之前就設了 `seen["py"]=True`。`_fr_print_check` 的 `had_py` 分支又排在 `not skipped` 之前。
- 壞在哪:輸出宣稱這支檔沒有新增或改寫的行,實際是新增的檔沒被讀。下一段的「沒檢查」清單和這句互相矛盾。
- 修前的二進位案例是正確的,所以是修補造成的。

歸因:有證據的修復回歸。兩版都跑 `check --diff main~1..main`,二進位案例修前不帶錯誤說明,修後帶了。

依據: repro: `python3.14 <副本> finding-rules check --diff main~1..main --repo <只新增二進位 b.py 的臨時 repo>`
```
[before 34888c5b]
沒有可檢查的 Python 檔,三條規則都沒跑。
這幾支沒檢查(1 支):
  b.py——git 當成二進位檔,沒有逐行差異
[after 1e58a962]
沒有可檢查的 Python 檔(範圍裡的 Python 檔只有刪行、改名或改權限,沒有新增或改寫的行),三條規則都沒跑。
這幾支沒檢查(1 支):
  b.py——git 當成二進位檔,沒有逐行差異
```
來源:https://git-scm.com/docs/git-diff (二進位與一般差異的輸出形式不同)

## F2 沒檢查清單裡有非 UTF-8 檔名時,整份 SARIF 寫不出來,舊檔留在原處

severity: minor
blocking: 否
引句:「notes = [{"level": "warning", "message": {"text": f"沒檢查:{s_[」

`scripts/lumos:56248`

- 輸入:git 樹裡有檔名為 `l\xff.py` 的符號連結,另有一支有命中的 `ok.py`,指令帶 `--sarif out.sarif`,而 `out.sarif` 原本就存在。
- 路徑:檔名以 surrogateescape 解碼後放進 `skipped`。修後它被原樣寫進通知訊息,`.encode("utf-8")` 丟出 `UnicodeEncodeError`。
- 壞在哪:`ok.py` 的命中也沒寫進 SARIF。指令仍回 rc 0,磁碟上留著舊內容,下游會上傳舊結果。
- 觸發條件窄(macOS 磁碟建不出這種檔名,git 樹與 Linux 可以),所以列 minor。
- 同一行的 `urllib.parse.quote(h["file"])` 對「有命中的非 UTF-8 檔名」也會丟例外。這部分沒有實跑。

歸因:有證據的修復回歸。同一個 repo,修前寫出 SARIF,修後寫不出。

依據: repro: `python3.14 <副本> finding-rules check --diff main~1..main --repo <上述 repo> --sarif out.sarif`(`out.sarif` 預先寫入 `STALE`)
```
[before] sarif head: {  "version": "2.1.0",  "$schema": "https://json.schemastore
[after ] 提醒:SARIF 寫不進 …/lumos_after.sarif(UnicodeEncodeError: 'utf-8' codec can't encode character '\udcff' in position 1395: surrogates not allowed)
         rc 0;sarif head: STALE
```
來源:https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning

## F3 「下一次讀取一定蓋掉前一次」沒考慮例外邊與 break

severity: minor
blocking: 否
引句:「下一次讀取跟這次在同一串陳述裡、中間沒有分支:這次的值一定被蓋掉」

`scripts/lumos:55894`

- 輸入一:`try:` 本體裡依序 `d = json.loads(a)`、`d = json.loads(b)`,`except ValueError: pass`,之後 `d['x']`。第二次讀取丟例外時,第一次的值會流到取值處。
- 輸入二:迴圈裡 `d = json.loads(x)`、`if c: break`、`d = json.loads(y)`,迴圈外 `d['k']`。`break` 時第一次的值流到取值處。
- 壞在哪:第一次讀取不再報。整檔檢查仍會在第二次讀取處報一條,但 `--diff` 只改到第一次讀取那行時完全沒命中。
- `_fr_same_block` 的說明只排除了 return 與丟例外,而丟例外在 try 裡正好會讓舊值往下流。

歸因:有證據的修復回歸。

依據: repro: 兩版各跑 `_fr_check_source`,篩出命中行含第 4 行的結果(模擬 `--diff` 只改第 4 行)
```
before try changed={4} -> [(4, [4, 8])]
before break changed={4} -> [(4, [4, 8])]
after try changed={4} -> []
after break changed={4} -> []
```
來源:https://mail.python.org/archives/list/cython-devel@python.org/thread/FA33ZCQZDT5UFXHNY3UTUCRKLZY5C5VA/ (try 本體每個指派都要有一條到處理段的邊)

## F4 ls-tree 一次帶全部路徑,超過命令列上限時符號連結與大小過濾無聲失效

severity: minor
blocking: 否
引句:「items = _ls_tree_items(top, right, spec=[g[-1] for g in groups], timeout=120)」

`scripts/lumos:56110`

- 輸入:範圍裡有 6000 支長路徑的 `.py`(路徑合計約 1.26MB,超過 macOS 的 1MB 上限),另加一支符號連結 `zz_link.py`。
- 路徑:取差異有分批(`_FR_DIFF_BATCH`),`ls-tree` 沒有分批。呼叫失敗回 `None`,每一組都直接放進 `keep`。
- 壞在哪:符號連結被當成檢查過(`checked` 6001、`skipped` 空)。取差異前的 32MB 過濾也一起失效,資源上的原問題回來。
- 同一類的失敗即放行:任一路徑含換行時 `_nodehome_cat_sizes` 整批回 `None`(實測 `newline-name sizes: None`),大小過濾同樣整批失效。
- 一般長度的路徑大約要上萬支才會碰到,所以列 minor。

歸因:有證據的原有漏查。修前修後輸出相同,修補沒有涵蓋這個規模。

依據: repro: `python3.14 <副本> finding-rules check --diff main~1..main --repo <上述 repo> --json`
```
lumos_before 6001 []
lumos_after 6001 []
(對照:只有 d/a.py 與 zz_link.py 時,after 為)
{"hits": [], "skipped": [{"file": "zz_link.py", "why": "符號連結或子模組,沒讀它指到的內容"}], "warnings": [], "checked": 1}
```
來源:https://lore.kernel.org/git/8db810d2-5424-8833-c22f-5d9dfd77e3c5@syntevo.com/T/ (git 長路徑清單撞命令列上限)

## F5 共用函式規則因設定壞掉沒跑,SARIF 看起來是乾淨的

severity: minor
blocking: 否
引句:「"invocations": [{"executionSuccessful": True, "toolExecutionNotifications": notes}],」

`scripts/lumos:56251`

- 輸入:`.lumos/config.json` 內容是 `{broken`,指令帶 `--sarif`。
- 路徑:`_fr_load_helpers` 的提醒只進文字與 `--json` 輸出,`_fr_write_sarif` 沒收到 `warns`。
- 壞在哪:文字輸出說這條規則沒跑,SARIF 是 `results: []`、通知為空。這和 `_fr_write_sarif` 說明裡「分得出沒查與查過、乾淨」不符。
- SARIF 2.1.0 對設定問題另有 `invocation.toolConfigurationNotifications` 欄位。

歸因:有證據的原有漏查。修前的 `_fr_write_sarif` 完全沒有 invocations(見修補差異),這次只補了跳過的檔。修前沒有另外實跑這個案例。

依據: repro: `python3.14 <副本> finding-rules check --diff main~1..main --repo <壞設定 repo> --sarif cfg.sarif`
```
提醒:讀不了 .lumos/config.json(JSONDecodeError),fr/raw-api-has-helper 這次不跑
[{'executionSuccessful': True, 'toolExecutionNotifications': []}] []
```
來源:https://www.oasis-open.org/committees/ballot.php?id=3322

## F6 縮排程式碼區塊、清單內圍欄、HTML 註解裡的範例被當成真標記

severity: minor
blocking: 否
引句:「_FR_TAG_RE = re.compile(r"(?:[\s>|•]|[-*+](?=\s)|\d+[.)](?=\s)|\[[ xX]\])*機檢[:：]\s*(\S+)\s+(.+)")」

`scripts/lumos:55112`

- 輸入:`rN-intake.md` 裡用四格縮排舉例 `    機檢:perf a#F1`,或在 `- ` 清單項目裡開圍欄舉例,或把舊標記包進多行 `<!-- -->`。
- 路徑:前綴 `[\s>|•]*` 吃掉任意多空白。`_visible_lines` 不認清單或引用裡的圍欄,也不認 HTML 註解。
- 壞在哪:範例或已註解掉的標記被算進類別,`candidates` 的迴圈數因此多算。
- 計劃的天花板段只記了引用區塊裡的圍欄,沒記另外三種。

歸因:未判定。修補沒動這兩支,我只在修後版本跑過。

依據: repro: 對各段落跑 `_visible_lines` 後套 `_FR_TAG_RE.match`
```
indented-code ['    機檢:perf a#F1']
quoted-fence ['> 機檢:perf a#F1']
list-fence ['  機檢:perf a#F1']
html-comment ['機檢:perf a#F1']
```
來源:https://spec.commonmark.org/0.31.2/ (4.4 縮排程式碼、4.6 HTML 區塊、5.2 清單項目可含任何區塊)

## F7 路徑規則建議改用 is_relative_to,但沒提要先正規化

severity: minor
blocking: 否
引句:「改用 Path.is_relative_to 或 os.path.commonpath,或補分隔符並另判相等」

`scripts/lumos:55852`

- 輸入:命中處的路徑沒有先 resolve,例如 `p='/srv/data/../secret'`、根是 `/srv/data`。
- 路徑:讀者照提示改成 `PurePosixPath(p).is_relative_to('/srv/data')`。
- 壞在哪:回 `True`,路徑穿越照樣通過。Python 文件寫明這個方法只比字串,不特別處理 `..`。

歸因:未判定。這段訊息不在修補差異內,沒做兩版比對。

依據: repro: `python3.14 -c "from pathlib import PurePosixPath as P; print(P('/srv/data/../secret').is_relative_to('/srv/data'))"`
```
True
```
來源:https://docs.python.org/3/library/pathlib.html#pathlib.PurePath.is_relative_to

## 逐條判定

**manifest**
- `scripts/lumos:55140` 的 `open` 有沒有關閉:`_fr_read_head` 用 `with open(...)`,成立,沒有問題。

**世界對照五項**
1. **Markdown 判讀**:差異見 F6。另外,縮排 1 到 3 格的 `## F1` 標題不被認得,CommonMark 允許這種寫法。`## F1 標題 ##` 的收尾井號會留在標題裡。這兩點對分類的影響我舉不出具體失敗,不另列。底線粗體不算是計劃已記的限制。
2. **git 範圍與路徑**:`A...B` 被刻意拒收,技能文件要求傳 `<merge-base>..HEAD`,和 git 文件的等價式一致。加引號檔名、二進位、符號連結都列進「沒檢查」,缺口見 F1、F4。
   - 只用 CR 換行會讓 AST 行號(實測 9)和 git 行數(7)對不上而漏報。Python 文件確認單獨 CR 是換行。計劃天花板段已記,不另列。
3. **大檔**:semgrep 單檔上限預設 1MB,超過就忽略;本實作超過上限會列名,沒有發現差異。
   - 實測 80 萬字元的單行在上限內直接放行;160 萬字元單行 0.6 秒判定超過,沒看到斷詞變慢。
4. **三條 AST 規則**:
   - `except KeyError` 豁免、`or {}`、海象運算子都是計劃已記的限制。
   - `root if root.endswith('/') else root + '/'` 這種補分隔符寫法會誤報,`from shlex import quote` 後又 `def quote` 也會誤報。兩版結果相同,屬只報不擋的猜測,不另列。
   - 沒有查到 semgrep 或 CodeQL 的同款前綴比對規則頁。ruff 的 TID251 在計劃裡已有對照。
5. **SARIF**:GitHub 文件把 `region.startColumn`、`endLine`、`endColumn` 與 `partialFingerprints` 列為必填。本實作只填 `startLine`,指紋交給 upload-sarif 補,這點已寫在說明裡。我沒有實際上傳驗證,能否被接受未判定。其他缺口見 F2、F5。

## 三問

**① 原問題的修復效果有何行為證據?**
- 符號連結:修前回「沒有命中(檢查了 1 支)」,修後列進「沒檢查」。一般規模下已修復,超大範圍沒有(F4)。
- SARIF 沒檢查清單:修補差異顯示修前沒有 invocations。修後在非 UTF-8 檔名案例反而寫不出檔(F2)。一般檔名的正向行為我沒有兩版對跑,只讀了測試碼,未判定。
- 同一串陳述裡連續兩次 JSON 讀取:修前兩條、修後一條,行為確實改變,但帶出 F3。
- `try_exempt` 記憶化的效能效果、決策帳的資料夾落點檢查、`literal-pathspecs` 與 NFD 路徑、截斷計數:本席沒有跑,未判定。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- `try_exempt` 與 JSON 判讀:對 repo 裡 100 支 Python 檔跑兩版 `_fr_check_source`,修後 196 條命中,兩版沒有任何差異。這只證明這批檔案上的 preserve 成立。
- 相鄰的錯誤路徑不成立的有:二進位檔的說明文字(F1)、含非 UTF-8 檔名的 SARIF(F2)。
- 一般檔名加符號連結的 `--json` 路徑,修後輸出正確。

**③ 新發現的同一案例在修前、修後各是什麼結果?**

| 發現 | 修前 | 修後 |
|---|---|---|
| F1 | 二進位案例說明正確 | 說成只有刪行、改名或改權限 |
| F2 | SARIF 寫出 | 寫不出,舊檔殘留 |
| F3 | 只改第一次讀取時有命中 | 沒有命中 |
| F4 | 6001 支、skipped 空 | 相同 |
| F5 | 沒有 invocations(依差異) | 有 invocations,通知為空 |
| F6、F7 | 未跑 | 見各條 |

我沒有跑 `scripts/test_lumos.py` 的任何子集,不對整體有無回歸下結論。

**清理**:我那一層臨時目錄已用指定的字面指令刪除,確認已不存在。刪除前 `lsof` 看到一支 git 程序(pid 5459)開著我副本裡的 commit-graph。那不是我記下 pid 的程序,所以沒有去停它。

最高等級是 minor。
