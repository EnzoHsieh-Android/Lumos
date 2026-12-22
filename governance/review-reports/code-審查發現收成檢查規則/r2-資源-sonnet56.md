severity: major

## F1 同名 `json.loads` 仍是二次方,432KB 的檔跑 257 秒、吃 5.5GB
severity: major
blocking: 是
引句:「for n in idx["loads"].get(name, ()):」
file: `scripts/lumos:55515`

- 輸入是同一作用域裡重複寫 `d = json.loads(x)` 接 `d.get(1)`,這是很常見的命名方式。
- 每個 `json.loads` 都把同名的全部讀取走一遍。每筆命中還把這些行號存成一份 `lines` 集合,所以時間和記憶體都是二次方。
- 實測修後版:4000 組 14.9 秒、431MB;8000 組(216KB)79.6 秒、1.47GB;16000 組(432KB)257 秒、5.55GB。這遠低於 10MB 上限。
- 測試 `t_finding_rules_check_large_source` 寫明「幾千組要在 20 秒內跑完」,但每組用不同名字 `d{i}`、`p{i}`,所以照綠。8000 組同名就超過 20 秒。
- 觸發要同一作用域有數千組,真實檔案少見。本 repo 的 `scripts/lumos` 實測 13 秒、1.27GB,沒踩到。
- 歸因:有證據的原有漏查。同一支 bench(`_fr_check_source`)在 8000 組時,修前 25a9945b 是 174 秒、1.41GB,修後 800b65d5 是 79.6 秒、1.47GB。有改善,但沒解掉。

依據: repro: `python3.14 bench.py <副本>/scripts/lumos json 8000`(bench 用 SourceFileLoader 載入,呼叫 `_fr_check_source("import json\n" + "d = json.loads(x)\nd.get(1)\n"*N, "t.py", [])`)
```
lumos        json 4000  bytes=108012 sec=14.89  maxrss_MB=431  hits=4000
lumos-before json 4000  bytes=108012 sec=43.36  maxrss_MB=430  hits=4000
lumos        json 8000  bytes=216012 sec=79.58  maxrss_MB=1474 hits=8000
lumos-before json 8000  bytes=216012 sec=174.05 maxrss_MB=1407 hits=8000
lumos        json 16000 bytes=432012 sec=257.53 maxrss_MB=5554 hits=16000
```

## F2 同名重複指派時,`startswith` 那條比修前慢約 60 倍
severity: minor
blocking: 否
引句:「lst = [x for x in lst if (x[0], x[1]) < (name.lineno, name.col_offset)]」
file: `scripts/lumos:55443`

- 輸入是同一作用域反覆寫 `p = 'a'` 接 `s.startswith(p)`。
- 每次查名字都把同名指派清單整份過濾、複製一次,而且 `_fr_literal_name` 不管像不像路徑都會先查。清單本來就按位置排好,這裡卻沒有用二分查找。
- 16000 組(384KB)從修前 0.44 秒變成 26.2 秒。
- 歸因:有證據的修復回歸。修前版找到第一個指派就回傳,修後改成取使用點前最後一次,成本變成二次方。

依據: repro: `python3.14 bench.py <副本>/scripts/lumos prefix N`(`src = "p = 'a'\ns.startswith(p)\n"*N`)
```
N=8000   after 6.53s   before 0.19s
N=16000  after 26.22s  before 0.44s
```

## F3 10MB 上限擋不住記憶體,密集的檔實測吃到 9.2GB
severity: minor
blocking: 否
引句:「_FR_MAX_SRC_BYTES = 10 * 1024 * 1024   # 解析加索引約吃原始碼的 170 倍記憶體」
file: `scripts/lumos:54739`

- 註解和計劃筆記都寫記憶體約是檔案大小的 170 倍,照這個算上限時約 1.7GB。
- 10.4MB、全是 `f(a)` 短行的檔實測 9207MB、29 秒,約 900 倍。
- 10.4MB 的單一大清單 `x=[1,1,…]` 實測 6011MB、14 秒。
- 這兩種都沒有被列進「沒檢查」,記憶體小的機器會被系統殺掉或大量換頁。
- 一般寫法的大檔接近 170 倍:`scripts/lumos` 7.1MB 吃 1.27GB。
- 歸因:未判定。密集輸入我沒有對修前版跑。

依據: repro: `python3.14 bench.py <副本>/scripts/lumos cap_calls 10400000`
```
lumos cap_dense 10400000 bytes=10400005 sec=14.39 maxrss_MB=6011 hits=0 []
lumos cap_calls 10400000 bytes=10400000 sec=29.40 maxrss_MB=9207 hits=0 []
```

## F4 上限從 20MB 降到 10MB 後,本 repo 的測試總檔永遠不檢查
severity: minor
blocking: 否
引句:「if int(sz.stdout.strip()) > _FR_MAX_SRC_BYTES:」
file: `scripts/lumos:55661`

- `scripts/test_lumos.py` 現在是 16,283,634 位元組。
- 修後 `check` 這支檔:印「三條規則都沒有命中」,另列一支沒檢查,rc 0。
- 修前同一支檔:檢查得到,886 處命中,41.7 秒、2.74GB。
- `--diff` 走同一個上限。本 repo 幾乎每次改動都會改到這支檔,派審前那一步對它一直是空的。
- 有列在「沒檢查」,所以不是靜默漏掉。
- 歸因:有證據的修復回歸(覆蓋範圍縮小,看註解是刻意的取捨)。兩版都跑 `finding-rules check scripts/test_lumos.py`,結果如上。

依據: repro: `python3.14 <副本>/scripts/lumos finding-rules check <副本>/scripts/test_lumos.py --repo <副本>`
```
三條規則都沒有命中。
這幾支沒檢查(1 支):
```

## F5 `--diff 空樹..HEAD` 修後被擋,修前可以跑
severity: minor
blocking: 否
引句:「if _lens_full_sha(repo_root, end, timeout=120) is None:」
file: `scripts/lumos:55632`

- 範圍兩端現在都要能解成 `^{commit}`,空樹 `4b825dc6…` 是 tree,所以 rc 2。
- 本 repo 的推送範圍算法在某些情況會給出從空樹起算的範圍(見 `skills/lumos-code-loop/SKILL.md` 的「合回主線再推」段)。把那個範圍餵給 `finding-rules check` 會被擋。
- 技能文件寫的用法是 `<merge-base>..HEAD`,一般流程不受影響。
- 歸因:有證據的修復回歸。同一個小 repo,修前 rc 0 並報出 `a.py:4`,修後 rc 2。

依據: repro: `python3.14 <版本>/scripts/lumos finding-rules check --diff 4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD --repo <小 repo>`
```
before: 審查常挑的寫法,這裡有 1 處 … a.py:4  fr/json-shape-unchecked …   rc=0
after : 擋下:git 認不得範圍 '4b825dc6…..HEAD' 的 '4b825dc6…'              rc=2
```

## 逐條判定

**manifest 與證據包**
- `E23e44a927fc6`(`open(` 有沒有關):誤報。讀檔用 `with`。
- `secret-scan`:證據包標為沒掃,本席沒有補掃。

**本案鏡頭**
- 子程序殘留:沒發現問題。新的 git 呼叫都走 `_lens_git`,底層是帶逾時的 `subprocess.run`,逾時或例外時會收掉子程序。`_diff_range_ends` 的 `merge-base` 同樣如此。這是讀碼判斷,沒有實際送中斷訊號測。
- 時間預算:各次 git 呼叫上限 120 秒,沒有整體預算。這支工具只報不擋,不會擋下或放行任何操作。
- `stats` 讀全部卷證:實測 410 個迴圈 4.6 秒。最高常駐約 511MB,跟只跑 `--help`(約 507MB)差不多,沒有問題。
- `--diff` 會把整份差異讀進記憶體再切行,修前也是整份讀入。本席沒有量超大差異。
- `try` 本體很大時,`try_exempt` 是二次方:32000 句時修後 17.9 秒、修前 22.5 秒。輸入太極端,不另立發現。

**固定席節點**
- `lumos-cli-read`、`guard-kill`、`design-loop`、`bound-tests-gate`、`lumos-cli-lifecycle`:這段 diff 沒改到它們合約描述的 search 過濾、guard kill 結束碼、處置閘、綁定測試閘、re-inject,判不影響。沒有跑它們的綁定測試。
- `測試假綠形態`:`t_finding_rules_check_large_source` 的現場沒走到同名那條路,見 F1。
- `pitfalls-code-loop`、`loop-convergence-recording`:只讀帳與卷證,不寫它們的帳,判不影響。
- 其餘只列名的節點:沒有逐篇打開,不作判定。

**殘留問答**
- 這段範圍的 `docs/.governance-log.jsonl` 新增行裡沒有 `residual-ask`,`governance/residual-index.json` 沒改。所以沒有換編號重問,也沒有第二代理要比對。

## 三問

1. **原問題的修復效果**
   - 二次方掃描:同名 `json.loads` 那條,8000 組從 174 秒降到 79.6 秒,只算部分改善(F1)。
   - 不同名的案例(新測試用的那種):本席沒有跑兩版,未判定。
   - `--diff` 先查大小再讀、SARIF 路徑、輸出消毒等其他修補:不在本席實測範圍,未判定。

2. **修補處的正常、錯誤與相鄰路徑**
   - `--diff` 的空樹起點:正常路徑退步(F5)。
   - `check` 給大檔路徑:16MB 檔從能檢查變成跳過(F4)。
   - `startswith` 同名重複指派:效能退步(F2)。
   - 其他路徑沒有做兩版對照,未判定。

3. **新發現在兩版的結果**
   - F1:兩版都是二次方,屬原有。
   - F2、F4、F5:修前正常,修後變差,都有兩版實測。
   - F3:只跑了修後版,歸因未判定。

本席的實驗目錄 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/資源-sonnet56` 已刪。中途有一個自己開的背景指令跑太久,用工作編號停掉了。

最高等級是 major。
