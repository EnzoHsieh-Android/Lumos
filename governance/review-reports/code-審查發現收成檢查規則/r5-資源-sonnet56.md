severity: major

## F1 同一串陳述裡大量 json 讀取,耗時變成二次方(這次修補加進來的)
severity: major
blocking: 是
引句:「elif k < len(lst) and _fr_same_block(sx, p, sx.parent.get(lst[k][3])):」
file: `scripts/lumos:55893`
- 輸入:同一作用域、同一串陳述裡有很多行 `x = json.loads(s)`,中間沒有取值。
- 走到哪:每一次讀取都走進這個 `elif`,`_fr_same_block` 用 `any(x is a ...)` 與 `any(x is b ...)` 從頭掃整串陳述。
- 壞在哪:N 次讀取就是 N×N 次比對。32000 行時,修前 1.41 秒,修後 35.53 秒;把 `_fr_same_block` 換成直接回 True,同一輸入是 1.45 秒,所以時間都花在這支。
- 上限擋不住:語法單元上限內約可放十幾萬行。照二次方推估會超過 10 分鐘(這一格是推估,沒有實跑)。派審前的 check 看起來像卡死。
- 函式說明寫的「總共線性/同名重複寫幾千次也是線性」不再成立。
- 實際程式很少這樣寫,遇到機器生成碼才會發作,要不要擋由編排者衡量。
- 修法方向:每個陳述清單只建一次「節點 → 所屬欄位」的索引。
- 歸因:有證據的修復回歸。同一支腳本分別載入 34888c5b 與 1e58a962 的 `scripts/lumos`,結果如下。

依據: repro: `python3.14 -c 'import importlib.util as u,importlib.machinery as M,time;l=M.SourceFileLoader("m","<副本>/scripts/lumos");m=u.module_from_spec(u.spec_from_loader("m",l));l.exec_module(m)
for n in (2000,8000,32000): t=time.time();m._fr_check_source("import json\n"+"x = json.loads(s)\n"*n,"a.py",[]);print(n,round(time.time()-t,2))'`
```
before 2000 0.04 / 8000 0.23 / 32000 1.41
after  2000 0.12 / 8000 1.47 / 32000 35.53
stub same_block: real 47.8(另一次跑) / stub 1.45
```

## F2 沒檢查到任何檔時,把原因說成「只有刪行、改名或改權限」,實際不是
severity: minor
blocking: 否
引句:「why = "(範圍裡的 Python 檔只有刪行、改名或改權限,沒有新增或改寫的行)"」
file: `scripts/lumos:56270`
- `had_py` 只代表「有候選檔」,沒有副檔名的檔也算候選,而且這個分支排在 `skipped` 判斷之前。
- 只改 `LICENSE`(或沒有副檔名的 shell 掛鉤)並新增行:印出「Python 檔只有刪行…」,但範圍裡根本沒有 Python 檔。
- `a.py` 新增一行語法錯的程式:印出「沒有新增或改寫的行」,下面又列「a.py——語法錯誤(第 2 行)」,兩句互相矛盾。
- 新增超過 32MB 的 `.py` 也印同一句。
- 這段輸出會貼進派審前的紀錄,讀的人會以為這次沒有新寫的 Python。
- 歸因:有證據的修復回歸。同一 repo、同一範圍分別跑兩版。

依據: repro: `lumos finding-rules check --repo <臨時 repo> --diff c0..c1`(只改 LICENSE);`--diff c1..c2`(a.py 追加 `def (:`)
```
before c0..c1: 沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
after  c0..c1: 沒有可檢查的 Python 檔(範圍裡的 Python 檔只有刪行、改名或改權限,沒有新增或改寫的行),三條規則都沒跑。
before c1..c2: 沒有可檢查的 Python 檔,三條規則都沒跑。 / a.py——語法錯誤(第 2 行)
after  c1..c2: …(只有刪行、改名或改權限,沒有新增或改寫的行)… / a.py——語法錯誤(第 2 行)
```

## F3 取差異前的符號連結與大檔過濾,會在不吭聲的情況下整個失效
severity: minor
blocking: 否
引句:「items = _ls_tree_items(top, right, spec=[g[-1] for g in groups], timeout=120)」
file: `scripts/lumos:56110`
- **路徑太多**:所有路徑一次放進命令列,取差異那邊有按 200 組分批,這裡沒有。16000 支、路徑合計約 1MB 時超過 ARG_MAX,`items` 是 None,每一支都被當成「右端沒有」照留。
- **NFD 檔名**:這次呼叫沒帶 `core.precomposeunicode=false`,macOS 把參數轉成 NFC,樹裡的 NFD 路徑比不到。NFD 的 `.py` 符號連結沒被跳過,它指到的字串被當原始碼解析,回報「語法錯誤」。
- 兩種情況下,符號連結判斷和取差異前的大小上限都沒作用,也沒有任何提醒。之後讀內容那步仍會擋大檔,但整份差異已經進了記憶體。
- 同一個函式裡,只要有一支路徑含換行,`_nodehome_cat_sizes` 就整批回 None,大小上限對全部檔案失效(這一項只讀碼判定,沒實跑)。
- 歸因:未判定。過濾函式是修補新增的,修前沒有這層:修前 16000 支案例的 `zz_link.py` 同樣報語法錯,修前 NFD 案例則整支漏抓。

依據: repro: 直接呼叫 `_fr_drop_unreadable`,分別給 100 與 16000 個名字外加一支符號連結;另建 NFD 名的符號連結
```
names 100   spec bytes 6311    symlink skipped: ['zz_link.py'] kept 100
names 16000 spec bytes 1008011 symlink skipped: []            kept 16001
NFD: _fr_drop_unreadable -> [('é.py',)] []   之後: é.py——語法錯誤(第 1 行)
```

## F4 刪掉的大檔仍整份讀進記憶體
severity: minor
blocking: 否
引句:「以及超過單檔上限的(不然整份差異先讀進記憶體才套上限;代碼審 r4 世界席、資源席)。刪掉的檔(右端沒有)照留,沒有新增行會自己略過。」
file: `scripts/lumos:56108`
- 範圍裡刪掉一支約 105MB 的 `.py`:整份內容以 `-` 行取回,再解碼、切行、解析,峰值約 1.9GB。結果只是「沒有可檢查的檔」。
- 單檔上限只看右端大小。左端很大、右端很小的改寫也一樣(這一項只讀碼判定)。
- 純刪除的檔沒有新增行,可以在取差異前剔掉;改名配對那組要保留。
- 歸因:有證據的原有漏查。兩版峰值相同。

依據: repro: `/usr/bin/time -l python3.14 <副本>/scripts/lumos finding-rules check --repo <repo> --diff c1..c2`(c2 刪掉 7,000,000 行的 huge.py)
```
before: 7.15 real  1893253120 maximum resident set size
after : 7.62 real  1896775680 maximum resident set size
```

## 逐條判定

**manifest / 證據包**
- E88dac5bbf65c(`scripts/lumos:55140` 的 `open(`):誤報。它在 `with` 裡,讀取有位元組上限。
- 併發類題目:照派工說明,範圍外。
- secret-scan 在證據包裡是 off,本席沒有補掃。

**資源鏡頭**
- **子程序**:新增的 git 呼叫都走 `subprocess.run` 並帶逾時,逾時、例外、Ctrl-C 時會殺掉直接子程序。沒看到殘留孤兒的路徑(讀碼判定,沒做中斷實驗)。
- **時間預算**:每次 git 呼叫各 120 秒,沒有整體上限。這條指令只報不擋,不會擋下正常操作。
- **stats**:本 repo 410 個迴圈實跑 4.5 秒,峰值約 512MB(含載入腳本本身),沒有問題。
- **空樹到 HEAD 的 check**:14.4 秒,峰值約 1.5GB;`scripts/test_lumos.py` 超過語法單元上限,有照實列出。
- **範圍裡沒有 Python 改動**:`_fr_drop_unreadable` 收到空清單會列出整棵樹。28633 筆只花 0.05 秒,不列為發現。

**固定席節點(分組)**
- `lumos-cli-read`、`guard-kill`、`design-loop`、`bound-tests-gate`、`lumos-cli-lifecycle`:修補只動 finding-rules 的函式,沒碰 search、guard kill、處置閘、合約測試閘、re-inject,判不影響。
- `測試假綠形態`:本席沒有對新測試做變異驗證,未判定。
- `pitfalls-code-loop`、`loop-convergence-recording` 等其餘節點:修補沒改它們的行為。整段分支對簿記白名單的新增,只是加入決策帳路徑。
- `_escape_log_guard`:相對 34888c5b,修補移除了「資料夾是連結就擋」,改在 `cmd_finding_rules_decide` 用 resolve 判斷是否落在 repo 內。`label` 預設值讓逃逸帳的呼叫端維持原訊息形式。逃逸帳那一端因此不再擋「docs 是連結」,和修前版本不同。本席沒查它相對主線是否有變,也沒實跑。

**殘留**:`62cc7613..1fd7951e` 的 `governance/residual-index.json` 沒有變動,`docs/.governance-log.jsonl` 的新增行裡搜不到 residual。所以沒有可逐條比對換編號或第二代理的殘留問答。

## 三問

**① 原問題的修復有什麼行為證據?**
- 長取值鏈(`a['k']` 相加 8000 項):修前 5.0 秒,修後 0.09 秒,兩版都是 1 個命中。已修復,限這個案例。
- 同一串陳述裡連寫兩次讀取:修前命中第 3、4 行,修後只命中第 4 行。已修復,限這個案例。
- NFD 檔名:修前說「沒改到 Python 檔」,修後有讀到那支檔。但符號連結過濾沒生效(F3)。
- 子資料夾 `--repo`、`GIT_LITERAL_PATHSPECS`、SARIF 通知、決策帳資料夾判斷:本席沒跑,未判定。

**② 正常、錯誤與相鄰路徑是否仍成立?**
同一批輸入兩版結果相同的:
- try 本體內取值:兩版都是 `[]`。
- `else` 子句內取值:兩版都是 `[3]`。
- try 巢狀 if/for:兩版都是 `[3]`。
- if/else 兩支都讀 json:兩版都是 `[4, 6]`。

不成立的:沒檢查時的說明文字(F2),以及大量同串讀取的耗時(F1)。

**③ 新發現在修前、修後各是什麼結果?**
- F1:1.41 秒 → 35.53 秒。
- F2:正確的說法 → 錯誤的說法。
- F3:修前沒有這層過濾,歸因未判定。
- F4:兩版相同。

以上只涵蓋實際跑過的案例,不保證整體沒有回歸。

實驗只在本席的臨時目錄做,做完已用字面路徑刪掉;沒有改動 repo 裡的檔。

最高等級是 major。
