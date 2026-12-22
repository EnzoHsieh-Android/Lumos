severity: major

## F1 修補後,第二次 `json.loads` 一出現,前一次讀取的取值就不報了
severity: major
blocking: 是
引句:「stop = apos[k][0] if k < len(apos) else None              # 同名的下一次 json 指派那一行為止(那行右邊讀的還是這個值)」

file: `scripts/lumos:55569`

- 輸入:`try:` 裡寫 `d = json.loads(s)`,`except` 裡寫 `d = json.loads(t)`,最後 `return d["k"]`。`if` 分支裡重新讀一次也一樣。
- 走到哪:`_fr_rule_json_assigned` 把停點設在下一次 json 指派那一行,第一次讀取之後的取值因此落在停點之外。
- 壞在哪:主要路徑(try 裡那次)不再報。`--diff` 模式下,只改到這一行時輸出「沒有命中」。
- 對照合約:計劃〈範圍〉第 9 項與 S8 寫「之後被取值、沒有 isinstance 就報」。函式自己的 docstring 也寫「兩條分支都可能流到後面的取值……只能寧可多報」。S18 要的是重複指派時只指到自己那段,沒有處理分支。
- 歸因:有證據的修復回歸。同一案例在修前 800b65d5 報 `a.py:5`,修後 214c70c5 回「三條規則都沒有命中」。

依據: repro: 在臨時 repo 先提交 try 裡是 `d = s` 的版本,再提交改成 `d = json.loads(s)` 的版本,兩版各跑 `lumos finding-rules check --diff HEAD~1..HEAD`
```
== before
  a.py:5  fr/json-shape-unchecked  JSON 讀進來沒驗形狀就取值或走訪…
== after
三條規則都沒有命中(只看範圍裡改到的行)。
```

## F2 「句中的標記不算」這條測試擋不住改壞
severity: major
blocking: 是
引句:「照這個寫法 機檢:perf 邊界-sonnet#F3 寫進去就好」

file: `scripts/test_lumos.py:228133`

- 改壞:把 `_fr_tags` 的 `_FR_TAG_RE.match(ln)` 改成 `.search(ln)`,也就是拿掉「要在行首」。`-k finding_rules_tag_at_line_start` 仍是 4 passed, 0 failed。
- 原因:範例句尾多了「 寫進去就好」,出處過不了 `_FR_TAG_REF_RE` 的結尾錨點。句中有沒有被抓到,`perf` 都不會進類別。
- 後果:寫成「照這個寫法寫 機檢:perf 邊界-sonnet#F3」(後面沒字)時,改壞版會把它算進 perf,現行版不會。
- 測試 docstring 寫「改回句中也算 → 第三條紅」,實測不成立。守的是 S2 與這次修補宣稱要擋的錯。
- 修法方向:範例句讓出處停在行尾,或同時斷言 `bad_tags` 是空的。
- 歸因:未判定。這是修補新增的測試,修前沒有對照;同一句在修前程式上也是綠的。

依據: repro: 改壞後跑 `python3.14 scripts/test_lumos.py -k finding_rules_tag_at_line_start`,另用行尾標記的收貨紀錄跑 `finding-rules stats --json`
```
linestart tag_at_line_start 4 passed, 0 failed
== after
[] []
== mut
['perf'] []
```

## F3 凍結版本的防竄改基準線跟測試總檔對不上
severity: minor
blocking: 否
引句:「"scripts/test_lumos.py": "b6897937cf1713b7d156497713e80dba7090a396ea7281855d1faa5d524bee5c",」

file: `governance/anchor-baseline.json:4`

- `fe78d4d3` 在 08:10 簽核之後又改了 `scripts/test_lumos.py`,沒有重簽。
- 在 214c70c5 跑 `lumos anchor verify` 會失敗,推送會被擋。
- 定為 minor 是因為閘會大聲擋下,而且折 F2 本來就要改測試、重簽。若照「會讓推送擋下就算重大」嚴格套,可上調。
- 歸因:有證據的修復回歸。修前 800b65d5 通過(16 個檔一致),修後失敗。

依據: repro: `python3.14 scripts/lumos anchor verify`
```
✗ anchor verify 失敗…
  scripts/test_lumos.py(期望 b6897937cf1713b7… 實際 677f0b5da16ae445…)
```

## F4 「只報不擋、不接閘、不註冊」這條 RULE 綁的測試只驗得到一部分
severity: minor
blocking: 否
引句:「RULE:三條 fr/ 規則只報不擋,不接新增告警閘、不註冊進 .lumos/rules/」

file: `docs/lumos-toolchain-knowledge/Systems/審查發現收成規則.md:16`

- 綁定的 `t_finding_rules_range_changed_lines` 驗的是改到的行、沒檢查清單與結束碼。
- 有人把 `fr/` 規則接進 `.lumos/lint.json` 或 `.lumos/rules/`,這支測試不會紅;它沒有讀這兩處的斷言。
- 歸因:有證據的原有漏查。`git show 800b65d5:…審查發現收成規則.md` 同一行已經這樣綁,只是測試舊名是 `t_finding_rules_check_diff`。

依據: file: `scripts/test_lumos.py:227748`

## F5 S17 寫 `--min-loops 2`,測試斷言的是 1
severity: minor
blocking: 否
引句:「`candidates --min-loops 2` 與 `--all` 應有作用」

file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:194`

- `t_finding_rules_cli_wiring` 只造一個迴圈,跑的是 `--min-loops 1`。用 2 驗不出有沒有接上。
- 條款字面與綁定測試不一致。
- 歸因:未判定。S17 是修補新增的條款,修前版本沒有。

依據: file: `scripts/test_lumos.py:227884`

## F6 一支都沒檢查時仍印「沒有命中」
severity: minor
blocking: 否
引句:「命中貼進前置紀錄、派工詞附上給審查席看;找到幾條都 rc 0、不擋派工」

file: `scripts/lumos:55912`

- 只改 `.kt` 檔時跑 `check --diff`,印「三條規則都沒有命中(只看範圍裡改到的行)」,也沒有任何「沒檢查」清單。
- 給的路徑全是語法錯或非 Python 檔時,同樣先印「沒有命中」。
- 代碼審技能要所有專案派審前跑這一步,Kotlin 或 C# 專案的前置紀錄會讀成「查過、乾淨」。
- `cmd_finding_rules_check` 的 docstring 寫沒檢查任何檔就不印這句,跟行為不符。
- 歸因:有證據的原有漏查。800b65d5 與 214c70c5 在上述兩種輸入的輸出相同。

依據: repro: 只改 `A.kt` 的臨時 repo 跑 `lumos finding-rules check --diff HEAD~1..HEAD`
```
三條規則都沒有命中(只看範圍裡改到的行)。
rc=0
```

## 逐條判定

**manifest 與證據包**
- manifest「資源」`open(` 這一題(證據包 E571e27abc06f,`scripts/lumos:54851`):誤報。`_fr_read_head` 用 `with open` 讀取。
- 併發類(鎖、交易):manifest 沒有列出題目,依本 repo 範圍判外。
- 證據包來源:`secret-scan` 是 off,也就是沒掃過,不能當成乾淨。

**固定席**
- `lumos-cli-read`、`guard-kill`、`lumos-cli-lifecycle`:不影響。改動是新增的子指令與文件,沒碰 search 濾網、guard kill 結束碼或 re-inject。
- `design-loop`、`loop-convergence-recording`:處置閘邏輯沒改,只在流程文件加標記說明。
- `bound-tests-gate`:閘沒改。四支測試改名後,計劃與 Systems 筆記引用的測試名都找得到定義。
- `pitfalls-code-loop`:分級與推送閘沒改;代碼審前置步驟多一步只報不擋的檢查(見 F6)。
- `測試假綠形態`:不改它宣稱的行為,但 F2 正是現場沒走到被測分支的一例。
- 其餘只列名的節點:沒逐篇讀,不下結論。

**新增殘留**
- 快照沒有改 `governance/residual-index.json`,治理帳新增列裡也搜不到 `residual-ask`。
- 憑這兩點,沒有換編號或改字重問的問答,也沒有第二代理可比對。鏡頭那邊是算不出來,這個結論只靠我的 grep。

**其他核對**
- 指令數 112、類別 29 類、計劃引用的測試名、python-idioms R19 的壞例與好例,跟實際行為對得上。

## 三問

**① 原問題的修復有沒有行為證據**
我把修後的測試總檔配修前的 `scripts/lumos` 跑,結果 205 passed、19 failed;修後同一組 232 passed、0 failed。下列各項修前紅、修後綠:
- 二進位檔列進沒檢查、BOM 照解析、沒抽到只算段外
- 批次讀取
- 長英文詞的詞界
- 決策帳是符號連結就擋、`--all` 列出已拒
- 空樹當起點
- 同名重複指派的耗時(修前超過 180 秒)
- 行首反引號標記
- 類別表換行、stderr 消毒
- 語法單元上限(修前沒有這個常數,只能證明是新增)

我另做了改壞實驗,二進位、`-` 開頭、裝飾器、連結、stderr、空樹、BOM、常數保留、子句併回、上限、平方停點這些改壞都會翻紅。例外是 F2 的行首要求。

**② 正常、錯誤與相鄰路徑**
- 仍成立且有兩版同案例:R19 範例檔兩版都報同樣 3 處;語法錯與非 Python 檔兩版輸出相同;同一行兩次讀取兩版都報 2 處;條件式 `+= os.sep` 兩版都不報。
- 不成立:分支或 try/except 重讀 JSON(F1)。
- 其他改到的呼叫路徑我沒做兩版對照,未判定。

**③ 新發現在修前、修後的結果**
- F1:修前報,修後不報。
- F2:修補新增的測試,未判定。
- F3:修前通過,修後失敗。
- F4、F6:修前就有。
- F5:修補新增的條款,未判定。

我不對整體下「無回歸」的保證。

**環境備註**
- 我的實驗目錄已刪,repo 的 `git status` 跟開工時一樣。
- 第一批改壞實驗沒設 `TMPDIR`,紅燈現場留在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/`。那不在我獲准刪的那一層,請編排者處理。
- 目錄名是 `gctl-run-` 加以下尾碼:`brq3tmyq`、`w_etsaut`、`b4dp_mav`、`e9njmu4d`、`8c48vqpe`、`u2h1elxn`、`pfy8bagz`、`my76i6qv`、`l_vq_nqs`、`e1_lc1ff`、`dlnrjfbf`、`3qw6abc2`、`6nwdpzut`。

最高等級是 major。
