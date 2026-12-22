severity: major

## F1 大檔配上大量改動行時,只留改到區塊那一步是平方級,指令長時間跑不完

severity: major
blocking: 是
引句:「if kind != "other" or any(ln <= x <= end for x in changed):」
file: `scripts/lumos:55682`(`_fr_chunk`)

- **輸入**:`check --diff`,範圍裡有一支語法單元超過 150 萬的 Python 檔,頂層陳述很多、改動行也很多。我用的是新增一支 1.75MB 的平鋪檔,35 萬行 `f(1)`。
- **走到哪**:`_fr_cap_source` 進 `_fr_chunk`。每個 `other` 區段都線性掃一遍 `changed` 集合,成本是區段數乘改動行數。
- **壞在哪**:行數翻倍,時間變四倍。推到 35 萬行大約要半小時(這是推算)。
  - 這條路本來是為了「超過上限就快速列進沒檢查」,結果在算出要略過之前就卡住了。
  - 代碼審派審前的步驟會停在這裡。
- **修法方向**:`changed` 先排序,每個區段用二分搜尋判斷。
- **歸因:有證據的修復回歸**。同一個臨時 repo、同一個範圍 `HEAD~1..HEAD`:
  - 修前 800b65d5:6.3 秒跑完。
  - 修後 214c70c5:300 秒逾時,沒有結束。
  - `git grep _fr_chunk 800b65d5 -- scripts/lumos` 沒有任何命中。

依據: repro: 直接呼叫 `_fr_chunk`(CPU 時間),以及端到端跑 `check --diff HEAD~1..HEAD`
```
chunk all-changed 5000 0.5
chunk all-changed 10000 2.0
chunk all-changed 20000 7.97
chunk all-changed 40000 30.98
(端到端,gen.py 1750030 bytes)
AFTER: 300s 未結束
BEFORE: 三條規則都沒有命中(只看範圍裡改到的行)。 6.269 total
```

## F2 --diff 把整個範圍所有檔的差異讀進記憶體,大範圍峰值超過 10GB

severity: minor
blocking: 否
引句:「raw = _ns_diff(repo_root, rng, "--", timeout=120)」
file: `scripts/lumos:55799`

- **輸入**:本 repo 跑 `check --diff <空樹>..HEAD`,這是說明裡明寫支援的起點。
- **走到哪**:`git diff` 不限路徑,連卷證快照和帳本一起約 1.98GB。`_notelines_parse_hunks` 解碼、切行一次,`_fr_diff_targets` 又 `decode().split` 一次。
- **壞在哪**:峰值常駐記憶體 10.2GB,總時間 144 秒。三條規則其實只需要 Python 檔,本 repo 的 `*.py` 加 `scripts/lumos` 差異只有約 26MB。
- **另一處同類**:`_fr_check_diff_files` 把所有目標檔一次讀進來,只有單檔上限,沒傳 `max_total_bytes`。
- **影響範圍**:技能文件建議的 `merge-base..HEAD` 在這條分支是 15 秒、1.3GB,正常用法不受影響,所以列低級。
- **歸因:有證據的原有漏查**。
  - 修前版本不收空樹(rc2「認不得範圍」),改用根提交當起點:`check --diff <root>..214c70c5` 同樣是 7.3GB、180 秒。
  - 這輪修補讓空樹也能走到這條路。

依據: repro: `/usr/bin/time -l python3.14 scripts/lumos finding-rules check --diff $(git hash-object -t tree /dev/null)..HEAD`
```
rc 0
      144.41 real        81.78 user        13.65 sys
         10210361344  maximum resident set size
git diff <空樹> HEAD | wc -c → 1979884171
```

## F3 同名 json 指派寫在同一行時仍是平方級,跟函式說明的「線性」不符

severity: minor
blocking: 否
引句:「每個讀取只歸一次 json 指派,同名重複寫幾千次也是線性」
file: `scripts/lumos:55569`(`_fr_rule_json_assigned`)

- **輸入**:`d=json.loads(d);` 在同一行重複 N 次。
- **走到哪**:下一次指派就在同一行,`stop` 等於本行。每次指派都從本行開頭掃完本行全部讀取。
- **壞在哪**:64KB 的一行要約 7 到 10 秒,128KB 要約 39 秒。分行寫已經是線性。
- **同形**:`try_exempt` 每個使用點都用 `any(child is b for b in cur.body)` 掃整個 try 本體(`scripts/lumos:55411`)。一個 try 裡 16000 個使用點約 3 秒,修前修後差不多。
- **修法方向**:用 `(行, 列)` 當停點,不要只用行號。
- **歸因:有證據的原有漏查**(修補只修了分行的情形)。`_fr_check_source` 的 CPU 時間:
  - 同一行 4000 次:修前 7.28 秒,修後 7.06 秒。
  - 分行 4000 次:修前 5.16 秒,修後 0.15 秒。

依據: repro: 對兩版各呼叫 `_fr_check_source`
```
BEFORE sameline 4000 7.28 / multiline 4000 5.16
AFTER  sameline 4000 7.06 / multiline 4000 0.15
AFTER  sameline 8000 39.47
```

## F4 席報告標題比對式遇到長空白行是平方級

severity: minor
blocking: 否
引句:「_FR_HEAD_RE = re.compile(r"#{2,4}\s*(?:\*\*)?\s*\[?」
file: `scripts/lumos:54821`

- **輸入**:合格席報告裡有一行 `## ` 後面接一長串空白,再接非編號文字。
- **走到哪**:`_fr_findings` 對每個標題跑 `match`。中間的 `(?:\*\*)?` 可以是空的,兩個 `\s*` 就會把空白窮舉分割。
- **壞在哪**:16000 個空白要 3.5 秒。讀檔上限是 2MB,照平方推算,一行就能讓 `stats` 和 `candidates` 跑好幾個小時。
- **現況**:本 repo 現有卷證沒踩到,`stats` 約 7 秒跑完。
- **修法方向**:寫成 `\s*(?:\*\*\s*)?`。
- **歸因:有證據的原有漏查**。兩版的 `_FR_HEAD_RE` 原文相同(`grep -n "^_FR_HEAD_RE"`:修前第 54817 行,修後第 54821 行)。

依據: repro: `_FR_HEAD_RE.match("## " + " "*n + "x")`
```
head-re 2000 0.05
head-re 4000 0.225
head-re 8000 0.882
head-re 16000 3.5
```

## 逐條判定

**pitfalls**
- r1 manifest 的資源題(`open(` 有沒有關):誤報。`_fr_read_head` 和 `_canary_ledger_rows` 都用 `with`。
- 證據包 E571e27abc06f(資源):同一類,誤報。
- 併發類(鎖、交易):依派工範圍判範圍外,誤報。
- 證據包裡秘密掃描是 `not_checked`(off)。這代表沒掃,不代表乾淨。

**資源鏡頭的三問**
- **子程序**:新路徑的 git 呼叫都走 `subprocess.run` 加逾時,逾時或中斷時子程序會被收掉,我沒看到孤兒路徑。這是讀碼判斷,沒有實際送 Ctrl-C。
- **時間預算**:差異和批次讀取各給 120 秒。差異失敗回 rc2;批次讀取失敗會逐檔列進「沒檢查」,不會靜默放行。機器很忙時,超大範圍可能撞到這個上限(沒有實際撞到)。
- **整份讀入**:見 F2。200 萬行密集短行的斷詞路徑峰值約 574MB,有正確列進沒檢查。

**固定席節點**
- `pitfalls-code-loop`:簿記白名單多了決策帳。這是「人對候選的回應」,不是程式改動,不影響宣稱的行為。
- `lumos-cli-read`、`guard-kill`、`design-loop`、`bound-tests-gate`、`lumos-cli-lifecycle`:這份差異沒改到它們合約描述的函式(search、guard kill、處置閘、合約測試閘、re-inject),判不影響。
- `測試假綠形態`、`loop-convergence-recording`:本席沒審測試包,也沒看到收斂記帳的行為改動。前者未判定,後者判不影響。
- `_escape_log_guard` 多了 `label` 參數,預設值保留原訊息,路徑改成跳脫後印出。
- 只列名的節點沒有逐篇打開,未判定。

**殘留**
這段範圍沒有改 `governance/residual-index.json`。`docs/.governance-log.jsonl` 新增的行裡,搜 `residual`、`untestable`、「判測不到」是 0 筆。所以沒看到新增殘留,也就沒有換編號重問或第二代理的問題可判。

## 三問

**① 原問題的修復效果有何行為證據?**
- 同名 json 指派分行寫的平方問題:4000 次由 5.16 秒降到 0.15 秒,已修;同一行的情形沒修(F3)。
- 空樹當範圍起點:修前 rc2「認不得範圍」,修後 rc0 並輸出命中。
- 超過語法單元上限的記憶體保護:合成輸入有正確列進沒檢查;同一條路帶出 F1。
- 其餘修補點本席沒有配對案例,未判定。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- 本分支範圍 `359309ad..214c70c5` 在修後跑得完(rc0,15 秒)。我沒有拿修前版本對同一範圍比命中清單,所以命中是否一致未判定。
- 一般大小但超過上限的 `--diff` 路徑不成立,見 F1。
- 測試總檔和其他錯誤路徑沒有跑,未判定。

**③ 新發現在修前、修後各是什麼結果?**
- F1:修前 6.3 秒,修後超過 300 秒。
- F2:修前(根提交起點)7.3GB,修後(空樹起點)10.2GB,起點不同,只能說兩版都有。
- F3:同一行 4000 次,兩版都約 7 秒。
- F4:比對式兩版相同;耗時只在修後量過。

量測時機器負載很高(load average 約 15 到 96),牆鐘時間會偏大;標 CPU 時間的數字受影響較小。我自己那層臨時目錄已經刪掉。

最高等級是 major。
