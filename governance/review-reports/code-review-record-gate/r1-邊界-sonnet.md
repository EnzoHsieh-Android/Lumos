severity: major

以下在 `/tmp` 的臨時 repo 實跑過,臨時目錄已刪;repo 內沒改任何檔。共 3 條:1 條 major、2 條 minor。

### 1. 檢查命令前面改過 `PATH`,工具明明在卻被當成「沒裝」,嚴格模式照樣放行

severity: major
blocking: 是
依據: rule:Projects/合併前查審查留痕_計劃#S5
引句:「words = [w for w in words if not re.match(r"[A-Za-z_][A-Za-z0-9_]*=", w)]」
file: `scripts/lumos:54234`

- **輸入**:`.lumos/lint.json` 的命令是 `PATH=$PWD/tools:$PATH mytool {LINT_FILES} > {LINT_SARIF_OUT}`。`tools/mytool` 在版控裡、可執行,但當掉(離開碼 3,沒有報告)。實務上同形的寫法是 `PATH=./node_modules/.bin:$PATH eslint …`。
- **走法**:`_lint_new_cli_missing` 把 `PATH=…` 整個詞丟掉,再用執行器原本的 `PATH` 跑 `command -v mytool`。找不到,於是記成 `absent="mytool"`。`_lint_new_unjudged` 把帶 `absent` 的紀錄排除,嚴格模式就過了。
- **結果**:工具在、卻沒跑成,`code-loop check --strict` 回 0。這違反 S5「判不清就擋」,只有工具確定沒裝才可以不擋;函式自己的註解也寫「不能確定是沒裝 → None」。
- **對照**:同一支工具改寫成 `export PATH=…; mytool …`,就會回 1。
- **測試缺口**:`t_codeloop_strict_lint_undecided` 只試了 `A_B=1` 這種跟 `PATH` 無關的前綴,抓不到這個洞。
- **修法方向**:命令前綴裡有 `PATH=` 時回 `None`(判不準),或用那個 `PATH` 去查。

依據: repro: 臨時 repo 照上面宣告 `lint.json` 與 `tools/mytool`(`exit 3`),分支加一支 `add.py`,跑 `python3.14 scripts/lumos code-loop check --strict --diff main..<頭> --at-sha <頭> --branch main`(環境帶 `LUMOS_SKIP_BOUND_TESTS=1`)
```
path-prefix rc 0 ✅ code-loop check: OK——可以推(… tier=standard)
  提醒:新增告警閘:沒能完整檢查(跑了 0 條檢查命令、…自動放行並記帳(1 條命令跑不出可解析的結果(工具沒裝/逾時/拉不到規則)))
export-path rc 1
擋下:判不清:新增告警檢查有 1 條命令沒跑完:export PATH=$PWD/tools:$PATH; mytool {LINT_FILES} > {LINT_SARIF_OUT}——…
```

### 2. 紀錄之後有三個母以上的合併時,git 的警告字串會混進「你改了哪些檔」

severity: minor
blocking: 否
依據: repro: `git log --format= -z --no-renames --remerge-diff --name-only <紀錄>..<頭> --not <主線>`,範圍裡含一個三母合併,且該合併提交手動改過 `a.py`
```
0 b'diff: warning: Skipping remerge-diff for octopus merges.\ns1.py\x00s2.py\x00' b''
```
引句:「names = {os.fsdecode(x) for x in r.stdout.split(b"\0") if x.strip()}」
file: `scripts/lumos:104184`

- git 把警告印在標準輸出,離開碼仍是 0。
- 紅燈訊息「審過後程式又改」點名的第一個「檔名」會是 `diff: warning: …\ns1.py`。
- 三母合併裡手動改的 `a.py` 則完全沒列。
- 只影響訊息怎麼講,擋不擋不受影響,所以列 minor。

### 3. 流程檔用反斜線換行寫指令時,健檢會誤說沒接審查留痕

severity: minor
blocking: 否
依據: file: `scripts/lumos:87794`
引句:「if re.search(r"code-loop check\b[^\n]*--diff", body):」

- 輸入:`run: |` 底下寫 `code-loop check --strict \`,下一行才是 `--diff a..b`。
- 這個比對不跨行,所以健檢照樣印「專案 CI 沒呼叫」並附上要貼的步驟。實跑結果是「唸」。
- 健檢只提醒、不擋。

### 其他邊界試過、沒發現問題
- `ci-range`:主線名帶斜線、非 `main`、分支名含中文都正常。SHA 大寫會擋,方向安全。起點 40 個 0 原樣交給下游。
- 改動檔清單:中文與帶換行的檔名、手動改過的合併提交,`-z` 解析正確。
- 三支宣告檔寫成空檔、`null`、陣列、純字串時,`lint.json` 與 `lint-deps.json` 都講得出壞在哪。`config.json` 是合法 JSON 但不是物件時不會報,計劃只要求語法壞掉的情況。
- 題庫檔不在時照舊放行並記帳,符合 S5 的例外。

### 工具命中判定
- 誤報: E7a5880c5d95d 理由:`replay.py` 第 70 行用 `with` 開檔,離開區塊一定關閉。
- 誤報: Efd5da2dd1c6e 理由:改動的都是一次跑完就結束的同步指令列程式,沒有事件迴圈;同意表態記錄的 `na`。
- 清單裡的鎖、交易類題目:照派工詞判範圍外、誤報。

### 固定席筆記逐條

| 節點 | 判定 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 不影響。直推主線那趟仍用事件給的起點查,只是多經過 `ci-range` 核對。 |
| `bound-tests-gate`(合約) | 不影響合約。判定裡跑合約測試的那一步沒改;線上原本就設 `LUMOS_SKIP_BOUND_TESTS`,合併請求那趟沿用。 |
| `測試假綠形態`(合約) | `test_pr_gate.py` 的場景建構有前置斷言(例如兩個母的核對)。其他改到的舊測試檔我沒逐支審。 |
| `design-loop`(合約) | 不影響,處置閘沒改。 |
| `lumos-cli-read`(合約) | 不影響,搜尋過濾沒改。 |
| `lumos-cli-lifecycle`(合約) | 不影響。健檢只多印幾行,沒碰 `CLAUDE.md` 的注入。 |
| `guard-kill`(兩條合約) | 不影響,離開碼與 JSON 輸出沒改。 |
| `pitfalls-code-loop` | 分級的呼叫方式沒改;嚴格模式下只是不記「放行」帳,改成擋下。 |
| 只列名的其餘節點 | 沒有逐篇讀,不下判定。 |

附的資料裡沒有「帶殘留」徽章,也沒有「這次新增的殘留」段,所以沒有殘留題要答。

最高嚴重度:major。實際型號:claude-sonnet-5-6(Sonnet 5.6)。
