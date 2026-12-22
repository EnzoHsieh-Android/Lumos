severity: major

## F1 `check --diff` 會漏掉改到的檔,還印「沒有命中」
severity: major
blocking: 是
引句:「r = _fr_git(repo_root, "-c", "core.quotePath=false", "diff", "-U0", "--no-color", "--no-ext-diff", rng, "--")」
file: `scripts/lumos:55563`
- 這次 diff 呼叫沒有釘 `--src-prefix=a/ --dst-prefix=b/`,也沒帶 `--no-textconv`。專案已有 `_ns_diff` 與 `_NS_DIFF_ARGS` 釘住這些參數,也有 `_notelines_parse_hunks` 照 @@ 計數解析,新碼沒有沿用。
- 使用者設了 `diff.noprefix=true` 時,檔頭沒有 `b/`,`_diff_added_lines` 一行都收不到。輸出是「三條規則都沒有命中」,rc 0。
- 路徑含空白時,git 在 `+++ b/b c.py` 尾端加一個 tab。接著 `git show` 失敗,走到 `if s.returncode != 0 or ...: continue`,這支檔不檢查,也不列進「沒檢查」。
- 修法:改用 `_ns_diff` 與 `_notelines_parse_hunks`;`git show` 失敗要記進 `skipped`。
依據: repro: `lumos finding-rules check --diff HEAD~1..HEAD`(臨時 repo,`a.py` 與 `b c.py` 同樣改成 `return p.startswith(root)`)
```
--default
  a.py:2  fr/path-prefix-startswith  …            ← b c.py 不見了,也沒列在沒檢查
--noprefix  (git config diff.noprefix true)
三條規則都沒有命中(只看範圍裡改到的行)。
rc=0
```

## F2 類別正規式沒加詞界,Traceback 算成併發、CSharp 算成留痕
severity: major
blocking: 是
引句:「("lock-race", "併發競態", r"鎖|併發|競態|race|TOCTOU|同時(跑|寫|執行)|並行寫", False, "架構/型別", "", "concurrency"),」
file: `scripts/lumos:54755`
- 比對帶 `re.I`。`race` 命中「Traceback」,`sha`(第 54746 行)命中「CSharp」「shared」「shape」。
- 實際卷證上,lock-race 的 211 條有 40 條只靠這種子字串命中,ledger-binding 的 393 條有 78 條。約兩成是錯的。
- `stats` 的類別表、「要判斷」與「未分類」計數因此都失真。這兩類不可機械檢查,所以不影響 `candidates`。
- `t_finding_rules_classes` 只用「錯字」當不命中樣本,抓不到。英文詞要加前後不接字母的邊界。
依據: repro: `_fr_classify("讀壞檔整支 Traceback")` 與 `_fr_classify("CSharp 掃描漏掉 shared 設定")`
```
['crash-uncaught', 'lock-race'] ['ledger-binding']
lock-race 211 false 40
ledger-binding 393 false 78
```

## F3 `check` 不給路徑也不給 `--diff` 時,什麼都沒查卻回報乾淨
severity: minor
blocking: 否
引句:「elif not _fr_check_paths(repo_root, paths, helpers, hits, skipped) and paths:」
file: `scripts/lumos:55651`
- `lumos finding-rules check` 或 `--diff ""`(shell 變數是空的)會走路徑分支,`paths` 為空。
- 結果印「三條規則都沒有命中。」、rc 0。這段文字會被貼進代碼審前置紀錄。
- 同時給了 `--diff` 和路徑時,路徑也被靜默忽略。
依據: repro: `lumos finding-rules check --repo <臨時 repo>`;`lumos finding-rules check --diff ""`
```
三條規則都沒有命中。
rc=0
```

## F4 路徑前綴規則只看第一個 `=` 指派,誤報與漏報都有
severity: minor
blocking: 否
引句:「if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name.id for t in n.targets):」
file: `scripts/lumos:55379`
- `pre_dir = str(root); pre_dir += os.sep; x_path.startswith(pre_dir)` 寫法是對的,卻被報。`+=` 沒被看見。
- `pre_dir = str(root) + "/"; pre_dir = str(root); x_path.startswith(pre_dir)` 實際沒有分隔符,卻不報。它取的是第一次指派,不是使用點之前最後一次。
依據: repro: `lumos finding-rules check q.py`(兩個函式各放上面一種寫法)
```
q.py:5  fr/path-prefix-startswith …   ← 第 5 行是正確寫法;第 10 行的錯寫法沒報
```

## F5 席報告超過一半的宣告行沒抽成發現,`stats` 沒有講
severity: minor
blocking: 否
引句:「if j >= len(sev_no) or sev_no[j] >= end:」
file: `scripts/lumos:54849`
- 在現有卷證上,通過首行檢查的報告共有 25888 個段內宣告行,只抽出 11645 條。
- 沒抽到的部分:7225 行前面沒有任何標題;6997 行的上層標題不是 `<字母><數字>` 形式,例如 `## 6. …`、`### R3C1 …`、`## Findings` 底下的條列。
- 計劃有寫舊格式不收。但 `stats` 只印「共 N 條」,讀的人不知道迴圈數與 `--min-loops` 門檻是用不到一半的資料算的。應印出沒抽到的筆數。
依據: repro: 對 `governance/review-reports/` 逐份比對 `_report_severity_lines` 與 `_fr_findings`
```
sev decl 25888 attached 11645 files with >3 lost 1595
Counter({'ok': 11645, 'nohead': 7225, 'head-mismatch': 6997, 'extra-sev-same-head': 21})
```

## F6 SARIF 的 `uri` 沒做百分比編碼
severity: minor
blocking: 否
引句:「"locations": [{"physicalLocation": {"artifactLocation": {"uri": h["file"]},」
file: `scripts/lumos:55618`
- 檔名含空白、`#` 或中文時,寫出的不是合法 URI。嚴格的 SARIF 讀取端會拒收或指錯檔,`#` 之後會被當成片段。
- 專案在另一處 SARIF 輸出已用 `urllib.parse.quote`(`scripts/lumos:84749`)。
依據: repro: `lumos finding-rules check "b c.py" --sarif o.sarif`
```
"uri": "b c.py"
```

## F7 `機檢:` 標記連行內程式碼裡的範例也收
severity: minor
blocking: 否
引句:「tm = _FR_TAG_RE.search(ln)」
file: `scripts/lumos:54878`
- 這裡只略過圍欄,不略過反引號行內程式碼,也不要求標記寫在行首。
- 本 repo 現在跑 `stats` 就有一筆假的「對不到的明確標記」,來源是收貨紀錄裡引述寫法的那一句。以後每份引述寫法的 intake 都會多一筆雜訊。
依據: repro: `lumos finding-rules stats`
```
對不到的明確標記(1 筆,不算進任何類):
  governance/review-reports/審查發現收成檢查規則/r1-intake.md:29  <類別> <席名>#<報告編號>`。——類別不在類別表裡
```

## 逐條判定

**manifest**
- `scripts/lumos:54802` 的 `open(`(E006a64da8557):誤報。它在 `with` 裡,會自動關閉。
- 併發類題目:依派工指示視為範圍外。

**圖譜固定席**
- guard-kill:不影響。kill 的結束碼與 JSON 輸出路徑沒有改。
- lumos-cli-read:不影響。`search` 的濾網沒有改。
- bound-tests-gate:不影響。`code-loop check` 跑合約測試的邏輯沒有改;簿記白名單只多一個決策帳檔。
- lumos-cli-lifecycle:不影響。re-inject 沒有改。
- 測試假綠形態:本次是新功能,沒有「還原翻紅釘」型的 bug 修補。新測試抓不到 F2 那類錯,已記在 F2。
- design-loop:不影響。處置閘沒有改;文件只加了 `機檢:` 寫法。
- pitfalls-code-loop 與 loop-convergence-recording:不影響。風險分級與記帳沒有改,只新增簿記白名單一項。
- 只列名的其餘節點:沒逐篇打開。diff 只新增獨立子指令和白名單、排除清單各一項,我沒看到會碰到它們行為的地方。

**新增殘留**
- 我自己查了範圍內的差異:`governance/residual-index.json` 沒有改動;`docs/.governance-log.jsonl` 新增 21 行,沒有含 `residual` 的行。
- 因此沒有需要回答「換編號重問」或「第二代理」的項目。

**其他**
- 我沒有跑新增的測試子集。
- 臨時目錄已用指定的字面指令刪除,repo 內沒有改檔。

最高等級是 major,來自 F1 與 F2。
