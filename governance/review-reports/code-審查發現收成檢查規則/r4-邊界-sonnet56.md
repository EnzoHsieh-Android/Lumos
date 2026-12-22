severity: major

## F1 `--repo` 指到 git 子資料夾時,`--diff` 靜默漏掉全部改動

severity: major
blocking: 是
引句:「part = _ns_diff(repo_root, rng, "--", *[":(literal)" + x for g in groups[k:k + 200] for x in g], timeout=120)」
file: `scripts/lumos:55739`

- **輸入**:git repo 裡的子資料夾 `sub/`,範圍內新增 `sub/b.py`(內含 `s.startswith(root)`),執行 `check --diff HEAD~1..HEAD --repo <repo>/sub`。monorepo 裡專案根在子資料夾就是這個形狀。
- **走到哪**:`_fr_diff_py_paths` 用 `--name-status` 拿到相對 git 根的 `sub/b.py`。它接著以 `:(literal)sub/b.py` 傳給 `git -C <repo>/sub diff`,而路徑規格是相對目前資料夾解的,結果比對不到任何檔。
- **壞在哪**:差異是空的,輸出「範圍裡沒改到 Python 檔」、rc 0。實際上有一處命中。
- **修前對照**:修前差異不帶路徑,同一案例報出 `sub/b.py:2`。
- **同族輸入**:環境變數 `GIT_LITERAL_PATHSPECS=1` 時,`:(literal)` 被當成檔名字面的一部分。repo 根目錄下同樣得到「沒改到 Python 檔」,修前照報。
- **範圍**:省略 `--repo` 時根目錄是往上找 `.git` 得到的,不受第一種輸入影響。

歸因:有證據的修復回歸。兩版都跑 `python3.14 <版本>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <r>/sub`,修前 214c70c5 命中 1 處,修後 34888c5b 命中 0。

依據: repro: `python3.14 <old|new>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <r>/sub`
```
== old repo=subdir
審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  sub/b.py:2  fr/path-prefix-startswith  …
rc=0
== new repo=subdir
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
rc=0
== new literal env
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
rc=0
```

## F2 分批取差異的累加改壞後只檢查最後一批,260 支測試照綠

severity: major
blocking: 是
引句:「for k in range(0, len(groups), 200):」
file: `scripts/lumos:55738`

- **改壞方式**:把迴圈裡的 `raw += part` 改成 `raw = part`。
- **測試結果**:`test_lumos.py -k finding_rules` 得到 260 passed、0 failed。`t_finding_rules_diff_only_python` 和其他案例的檔數都遠低於 200,走不到第二批。
- **壞在哪**:一個改了 250 支 `.py` 的範圍(例如空樹起點看整個分支),改壞版只檢查 50 支,`skipped` 是空的,看起來像查完了。
- **現況**:目前的程式行為正確(250/250)。缺的是守住「改到的檔全部要查」的測試。

歸因:未判定。分批是這次修補新增的,修前沒有這條路,沒有可對照的同一案例。

依據: repro: 改壞後跑 `python3.14 mut/scripts/test_lumos.py -k finding_rules`,再對 250 支中文加空白檔名的 repo 跑 `check --diff HEAD~1..HEAD --json`
```
260 passed, 0 failed
== new
250 250 []      (命中數 checked skipped)
== mut
50 50 []
```

## F3 只刪行的 Python 改動被說成「範圍裡沒改到 Python 檔」

severity: minor
blocking: 否
引句:「_fr_out("沒有可檢查的 Python 檔" + ("(範圍裡沒改到 Python 檔)" if diff and not skipped else "") + ",三條規則都沒跑。")」
file: `scripts/lumos:55900`

- **輸入**:範圍裡唯一的改動是刪掉 `sub/a.py` 的兩行 `isinstance` 防護。
- **走到哪**:`_fr_diff_targets` 遇到 `if not lines: continue`,`done` 因此是空的,`skipped` 也是空的。
- **壞在哪**:輸出聲稱範圍裡沒改到 Python 檔,這句是假的。貼進審查前置紀錄會讓讀的人以為這批沒動 Python。
- **修前對照**:修前印「三條規則都沒有命中(只看範圍裡改到的行)」。兩版都不報命中,差在新增的這句說明。

歸因:有證據的修復回歸(僅限訊息)。兩版跑同一個 `--diff HEAD~1..HEAD`。

依據: repro: `python3.14 <old|new>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <r>`
```
== old deletion-only
三條規則都沒有命中(只看範圍裡改到的行)。
== new deletion-only
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
```

## F4 計劃筆記仍寫超過語法單元上限時只解析改到的區塊

severity: minor
blocking: 否
引句:「帶 `--diff` 時語法單元超過上限就只解析碰到改到的行的頂層陳述」
file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:124`

- **矛盾**:這次修補整類拿掉了只解析改到區塊的做法,超過上限一律列進「沒檢查」。同一篇筆記的 REVISIT 行也寫「只解析改到區塊的做法代碼審 r3 已否決」。
- **壞在哪**:照第 124 行理解的人,會以為超大檔在 `--diff` 下仍有被檢查。

歸因:有證據的修復回歸(文件沒跟上)。修前程式與這句一致,修後 `_fr_check_source` 已沒有 `changed` 參數。

依據: file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:124`

## 逐條判定

**manifest 與證據**
- manifest 那一題(資源,`open(` 有沒有關檔):誤報。
- 證據 Ecc29e1834fae(`scripts/lumos:54855`):誤報,是 `with open(path, "rb") as f:`,離開區塊就關。

**固定席節點**(依指令摘要判讀,沒有逐篇開全文)
- lumos-cli-read(search 排除 superseded):不影響,這次修補沒碰 search。
- guard-kill(rc 優先序與 `--json` 純淨):不影響,沒改 guard 的程式。
- design-loop(處置閘第五步):不影響,沒改閘的邏輯。
- bound-tests-gate:不影響,沒改合約綁定與擋推邏輯。
- lumos-cli-lifecycle(re-inject 保留使用者內容):不影響,沒改注入。
- 測試假綠形態(翻紅釘要有前置斷言):不直接破壞合約。F2 是同類缺口,第二批那條路沒有被任何測試走到。
- pitfalls-code-loop、loop-convergence-recording:不影響。
- 只列名的其餘節點:本次改動落在 finding-rules 段與 `_escape_log_guard`。後者同時被逃逸帳使用,`docs` 本身是符號連結的 repo 從此會被擋,這是修補宣稱的行為。

**殘留**
- `governance/residual-index.json` 在整個範圍沒有改動。
- `docs/.governance-log.jsonl` 新增的 46 列裡沒有含 `residual` 字樣的列,gate 值也沒有 residual-ask。
- 所以沒有要逐條回答的新殘留問答。

## 三問

**① 原問題的修復效果有何行為證據?** 同一支比對腳本在兩版各跑一次:

| 案例 | 修前 214c70c5 | 修後 34888c5b |
|---|---|---|
| if/else 兩邊都讀 JSON | 命中行 `[6]` | `[4, 6]` |
| 標題式遇 16000 個空白 | 3.99s | 0.00s |
| `> 機檢:…` 引用開頭的標記 | 不算 | 算 |
| `docs` 是符號連結 | rc 0,檔案寫到外面 | rc 2,外面沒有檔 |

- 超過語法單元上限:修後對 320 萬字元單行、CR 換行、超大串列三種輸入都在 1 秒內列進「沒檢查」,峰值不到 100MB。這組沒跑修前版,所以對照未判定。
- 修後的分批讀內容與引號檔名二進位檔,本席沒做兩版對照,未判定。

**② 正常、錯誤與相鄰路徑是否仍成立?**
- 兩版一致的:直線讀取後取值報 `[3]`;有 `isinstance` 不報;`機檢:` 直接開頭與粗體包住的標記照算;句中引述不算;標題 `### **F1**`、`## [F2]` 照認;正常 `docs` 資料夾 rc 0。
- 不成立的:`--diff` 的子資料夾與 literal 環境變數路徑(F1),只刪行的訊息(F3)。
- `HEAD~1..` 與三個點修前收、修後 rc 2。計劃第 124 行寫明要擋,判為刻意的行為改變。

**③ 新發現的同一案例在修前、修後各是什麼結果?**
- F1:修前命中,修後漏掉。
- F2:修前沒有分批路徑,未判定。
- F3:兩版都不報命中,修後多了一句假的說明。
- F4:修前文件與程式一致,修後不一致。

我的實驗目錄 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/邊界-sonnet56` 已刪除,repo 沒有改動。

最高等級是 major(F1、F2)。
