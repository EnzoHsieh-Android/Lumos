severity: major

## F1 `--diff` 對檔名含空白的 Python 檔完全沒檢查,還回報沒有命中
severity: major
blocking: 是
引句:「if s.returncode != 0 or not _fr_is_python(rel, s.stdout[:256]):」
file: `scripts/lumos:55573`
- 輸入:範圍裡新增或修改 `my mod.py`,裡面有 `return json.loads(x)`。
- git 在含空白路徑的 `+++ b/...` 行尾會多一個 TAB。共用的 `_diff_added_lines`(`scripts/lumos:51086` 的 `cur_file = line[6:]`)把 TAB 一起當成檔名。
- 接著 `git show <右端>:my mod.py<TAB>` 失敗,回傳碼非 0,走上面引的那行直接 `continue`。這支檔不會記進「沒檢查」清單。
- 結果是 rc 0 並印「三條規則都沒有命中」。同一支檔改用路徑模式跑,會命中 1 處。
- 代碼審前置步驟依賴這個輸出,會把沒檢查當成乾淨。
- 修法方向:去掉行尾 TAB;`git show` 失敗時記進 `skipped`。
- 同一段的旁支(讀碼判斷,未實跑):路徑含引號、TAB 或換行時,git 會印成 `+++ "b/..."`,比不中,新增行會掛到前一支檔名下。

依據: repro: `python3.14 lumos finding-rules check --repo sp --diff HEAD~1..HEAD`,對照同一指令直接給 `sp/my mod.py` 路徑
```
(--diff)
三條規則都沒有命中(只看範圍裡改到的行)。
(給路徑)
審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  my mod.py:3  fr/json-shape-unchecked  JSON 讀進來沒驗形狀就直接回傳(呼叫端會拿去取值):…
(git diff -U0 的檔頭,od -c)
+ + + b / m y  m o d . p y \t \n
```

## F2 `--diff` 把非 Python 的大檔整份讀進記憶體後才丟掉
severity: minor
blocking: 否
引句:「s = _fr_git(repo_root, "show", f"{right}:{rel}")」
file: `scripts/lumos:55569`
- 範圍裡任何有新增行的檔(`.jsonl`、`.json`、`.md`、資料檔)都會被 `git show` 整份抓進記憶體。之後 `_fr_is_python` 才看副檔名,而有副檔名又不是 `.py` 的,本來不讀內容就能判定。
- 20MB 上限也是整份讀完才比。
- 實測:300MB 的 `data.jsonl` 追加一行,最大常駐記憶體約 1.24GB;同機跑小檔的底線約 0.50GB。檔案再大就按比例增加。
- 修法方向:有副檔名且不是 `.py` 的,在 `git show` 之前跳過;大小先用 `git cat-file -s` 查。

依據: repro: `/usr/bin/time -l python3.14 lumos finding-rules check --repo big --diff HEAD~1..HEAD`
```
三條規則都沒有命中(只看範圍裡改到的行)。
        2.04 real         1.71 user         0.33 sys
          1238941696  maximum resident set size
```

## F3 JSON 規則與路徑前綴規則對同一作用域做二次方掃描
severity: minor
blocking: 否
引句:「if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name.id for t in n.targets):」
file: `scripts/lumos:55374`
- `_fr_rule_json_assigned`(`scripts/lumos:55437`)每遇到一個 `x = json.loads(...)`,就把整個作用域的節點掃一遍。
- `_fr_assigned_value` 每遇到一個 `startswith(名字)`,也線性掃一遍,而且同一個呼叫最多掃兩次。
- 輸入加倍,時間約變四倍。一個函式裡有 8000 組 `json.loads` 加取值時(326KB)要 90 秒。
- 正常手寫程式很少到這個量,生成碼或大型腳本會碰到。
- 修法方向:每個作用域只建一次「名字→第一個指派」與「被 isinstance 檢查過的名字」兩張表。

依據: repro: 產生含 N 組 `d = json.loads(x)` 與取值的單一函式,跑 `finding-rules check`
```
json n=1000   38802B    2.43 real
json n=2000   79802B    6.90 real
json n=4000  161802B   22.69 real
json n=8000  325802B   89.93 real
sw   n=4000  146915B    7.38 real
sw   n=8000  294915B   32.23 real
```

## F4 改到測試總檔時,前置步驟要吃約 2.7GB 記憶體,而且這支檔離上限不遠
severity: minor
blocking: 否
引句:「sx = _FrScope(ast.parse(src))」
file: `scripts/lumos:55479`
- `scripts/test_lumos.py` 現在約 16.3MB。本 repo 改功能幾乎都會改到它,所以技能文件新增的 `check --diff` 步驟常常要整支解析。
- 實測單檔跑一次 36.9 秒,最大常駐約 2.73GB。`scripts/lumos`(7.1MB)是 11.4 秒、1.27GB。
- 這台機器同時有多個會談在跑,有過記憶體耗盡當機的紀錄。
- 剖析顯示時間主要花在解析本身(`compile`),其次是替全部節點建父節點與作用域兩張表。
- 上限是 `_FR_MAX_SRC_BYTES` 的 20MB。這支檔再長約 4MB 就會整支被跳過(跳過會列在「沒檢查」)。

依據: repro: `/usr/bin/time -l python3.14 lumos finding-rules check --repo <repo> <repo>/scripts/test_lumos.py`
```
審查常挑的寫法,這裡有 882 處(只報不擋,誤報由讀的人判):
       36.91 real        36.50 user         0.39 sys
          2733162496  maximum resident set size
```

## 逐條判定

**manifest / 證據包**
- E006a64da8557(`scripts/lumos:54802`,open 有沒有關):**誤報**。這行是 `_fr_read_head` 裡的 `with open(path, "rb") as f:`,離開區塊就關檔。
- 併發類題目(鎖、交易):照派工說明屬範圍外,標誤報。
- 秘密掃描在證據包裡是 `not_checked`(off),本席沒有另外掃。

**資源鏡頭三問**
- 子程序:只有 `_fr_git` 的 `subprocess.run`。逾時、例外、Ctrl-C 時 `run` 會殺掉子程序,沒看到會殘留孤兒的路徑。
- 時間預算:每支 git 有 120 秒上限,沒有整體上限;逾時會回「跑不了 git diff」或記進「沒檢查」,不會誤擋。
- 大輸入:`stats` 在本 repo 實測 4.1 秒、`candidates` 2.9 秒,記憶體與底線相同,沒問題。審查帳是逐行讀,席報告與修補紀錄有 2MB 上限。問題只有上面 F2 到 F4。

**圖譜固定席**
- `guard-kill`、`bound-tests-gate`、`lumos-cli-read`、`lumos-cli-lifecycle`、`design-loop`、`測試假綠形態`:**不影響**。diff 在 `scripts/lumos` 只新增子指令,沒改 guard kill、search、re-inject、處置閘或合約測試執行的邏輯。
- `pitfalls-code-loop`:**有關但不破壞**。簿記白名單多一本決策帳,這本帳只有 `finding-rules` 讀,不含程式。
- `loop-convergence-recording`:**不影響**。新指令只讀審查帳,不寫。
- 只列名的其餘節點:**不影響**。理由同上,既有函式沒改行為;`_COCHANGE_DEFAULT_EXCLUDE` 只多一個排除項。

**「這次新增的殘留」**
- 在 `359309ad3..25a9945b6` 範圍內,`governance/residual-index.json` 與治理帳的差異裡沒有任何含 residual 的行。治理帳新增的列是 anchor、anchor-approve、bound-tests、code-loop、design-loop、lint-new、spec-gate。
- 因此沒有換編號或改字重問的問答,也沒有第二代理可比對。

實驗目錄 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/資源-sonnet56` 已照指令刪除;repo 內沒有改動。

最高等級是 major(只有 F1;F2、F3、F4 是 minor)。
