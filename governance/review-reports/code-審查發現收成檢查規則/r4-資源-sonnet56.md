severity: minor

## F1 `check --diff` 先把整份差異讀進記憶體,之後才套 32MB 上限

severity: minor
blocking: 否
引句:「part = _ns_diff(repo_root, rng, "--", *[":(literal)" + x for g in groups[k:k + 200] for x in g], timeout=120)」
`scripts/lumos:55739`

- 輸入:範圍裡有一支超過 32MB 的 `.py`,或一支沒副檔名的大資料檔(任何無副檔名檔都算 Python 候選)。
- 路徑:`_fr_check_diff` 把整支檔的差異讀進 `raw`,`_notelines_parse_hunks` 再切成逐行清單,`_fr_diff_targets` 另建一個逐行號的集合。大小檢查要到之後的 `_fr_check_diff_files` 才做。
- 壞處:100MB 的 `.py`(2500 萬短行)跑了 45 秒、常駐最高 2.9GB(peak footprint 6.4GB),最後只印「超過 32MB」。48MB 的無副檔名文字檔常駐最高 2.3GB,而一支小檔的基線約 0.5GB。給路徑那條是先 `stat` 再讀,`--diff` 這條沒有對應的防護。
- 影響有限:要有罕見的大檔才踩得到,輸出本身正確,所以定為 minor。
- 歸因:有證據的原有漏查。同一支 100MB 檔,修前 `214c70c5` 常駐最高 6.46GB,修後 2.9GB;48MB 無副檔名檔兩版都約 2.3GB。這次修補只把非 Python 副檔名排除掉了。
- 修法方向:取差異前先用 `_nodehome_cat_sizes` 濾掉超過上限的路徑。無副檔名檔先只讀首行判是不是 Python。

依據: repro: 在空 repo 提交一支 `'a=1\n'*25_000_000` 的 big.py,再跑 `/usr/bin/time -l python3.14 scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <該 repo>`
```
沒有可檢查的 Python 檔,三條規則都沒跑。
這幾支沒檢查(1 支):
  big.py——超過 32MB
       45.28 real        24.00 user         3.63 sys
          2927247360  maximum resident set size
          6467425296  peak memory footprint
```

## F2 `try_exempt` 每次取值都往上走完整條父節點鏈,深運算式是二次方

severity: minor
blocking: 否
引句:「while cur is not None and cur is not sc:」
`scripts/lumos:55409`

- 輸入:`d=json.loads(s)` 之後,一條很長的 `d['a']+d['a']+…`,或很長的 `elif` 鏈,每一支都取值。
- 路徑:`_fr_json_uses` 對每個讀取呼叫 `try_exempt`,它一路爬到函式節點。深度跟取值次數同階,總工作量是二次方。
- 壞處:128KB 的檔要 23 秒,遠在 32MB 與 150 萬語法單元的上限之內;長度每加倍,時間約乘四。沒有時間預算,也沒有進度輸出。
- 影響有限:手寫程式很少這麼深;4000 個 `elif` 只要約 3 秒。
- 歸因:有證據的原有漏查。16000 項同一案例,修前 22.19 秒,修後 23.11 秒。
- 修法方向:建索引時由上往下一次算好每個節點「是否在豁免的 try 本體內」。

依據: repro: 用 `importlib` 載入 `scripts/lumos`,呼叫 `_fr_check_source("import json\ndef f(s):\n    d=json.loads(s)\n    y=("+"+\n".join(["d['a']"]*N)+")\n","x.py",[])` 計時
```
binop2000 16049 hits 1 [] 0.33
binop4000 32049 hits 1 [] 1.28
binop8000 64049 hits 1 [] 5.16
binop16000 128049 hits 1 [] 23.11
```
cProfile(N=8000):`try_exempt` 8000 次,累計 37.1 秒 / 全部 37.6 秒。

## 逐條判定

**manifest**
- `open(` 有沒有 close(資源類,`_fr_read_head`):誤報。它用 `with open(path, "rb")`。
- 併發類(鎖、交易):依派工範圍,判誤報。

**本案資源鏡頭**
- **子程序孤兒**:這段新增的 git 呼叫都經 `subprocess.run` 或 `_lens_git` 系列,我沒找到自開、不回收的 `Popen`。沒有實測 Ctrl-C。
- **時間預算**:每次 git 呼叫各 20 或 120 秒,沒有整體上限。超時會回「跑不了 git diff」並 rc 2,不會靜默放行。沒有用慢機器實測。
- **`stats` 讀全部卷證**:本 repo 410 個迴圈、11753 條,跑 4.8 秒、常駐約 512MB,跟基線相當。
- **超長單行的斷詞**:1.6–3.6MB 單行在 2.5 秒內完成,沒有看到二次方。

**圖譜固定席**(只做分組判斷,沒有逐支跑它們綁的合約測試)
- `lumos-cli-read`、`lumos-cli-lifecycle`:改動沒有碰 search 濾網與 re-inject 路徑,判不影響。
- `guard-kill`、`bound-tests-gate`、`design-loop`:改動沒有碰 kill 的結束碼與輸出、綁定測試閘、處置閘,判不影響。
- `測試假綠形態`:本席沒有逐支做還原翻紅,未判定。
- `pitfalls-code-loop`、`loop-convergence-recording`:只把決策帳加進簿記白名單,不改判級與記帳邏輯,判不影響。
- `cochange` 排除清單:同樣只多了這一個帳檔。
- 其餘只列名的節點:沒有逐篇讀,未判定。

**新增殘留**
- `governance/residual-index.json` 在 `359309ad..34888c5b6` 沒有改動。`docs/.governance-log.jsonl` 新增 46 行,用 `grep -i residual` 查到 0 行。
- 所以我沒找到換編號、改字重問或換第二代理的殘留。機器那段寫明「算不出來」,這個結論只以上述兩項查證為限。

## 三問

**① 原問題的修復效果**(下列都是同一案例跑修前 `214c70c5` 與修後 `34888c5b`)

| 案例 | 修前 | 修後 |
|---|---|---|
| `docs` 是符號連結時跑 `decide` | 回「記下了」,檔寫到 repo 外 | 擋下 |
| if/else 兩支各 `json.loads`,之後 `d['a']` | 只報 `a.py:6` | 報 `a.py:4` 與 `a.py:6` |
| 範圍含 48MB `big.md` 加一支小 `.py` | 7.8 秒、1.86GB | 1.4 秒、0.51GB(等於基線) |
| 範圍只有大型無副檔名檔 | 印「三條規則都沒有命中」 | 印「沒有可檢查的 Python 檔」 |

大檔記憶體這一項只修到一部分,見 F1。

**② 正常、錯誤與相鄰路徑**
- **改名並追加函式**:兩版都只報 `b.py:9`,這條既有行為保住了。
- **修後測試**:`-k finding_rules` 為 260 passed、0 failed。這只跑了修後版本。
- **未判定**:標記寫法、範圍端點解析、`decide` 正常寫帳,我沒做兩版對照。

**③ 新發現在兩版的結果**
- F1:100MB `.py` 修前 6.46GB,修後 2.9GB,兩版都超出上限的本意。
- F2:修前 22.19 秒,修後 23.11 秒。
- 兩條都是原有漏查,不是這次修補造成的。

我自己那一層臨時目錄已用指定的字面指令刪掉。

最高等級是 minor。
