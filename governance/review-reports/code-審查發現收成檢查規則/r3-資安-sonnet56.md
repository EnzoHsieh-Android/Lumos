severity: minor

## F1 三個點的範圍右端以 - 開頭,仍會先把它交給 git merge-base
severity: minor
blocking: 否
引句:「任一段以 - 開頭的在拆範圍之前就擋(拆 A...B 會先叫 git merge-base,不能讓選項先進去)。」
file: `scripts/lumos:55812`

攻擊路徑:
- 誰:使用者本人或照常操作的 AI。
- 從哪:`lumos finding-rules check --diff`。
- 送什麼:`HEAD...-x`,或 `HEAD...--octopus`、`HEAD...--all`。
- 拿到什麼:「以 - 開頭不交給 git」這道守衛被走過,選項原樣進了 `git merge-base`。

具體失敗:
- `rng.split("..")` 把 `HEAD...-x` 拆成 `HEAD` 和 `.-x`,第二段不是 `-` 開頭,所以放行。
- 接著 `_diff_range_ends` 照 `...` 拆,右端是 `-x`,執行 `git merge-base HEAD -x`。
- 之後 `rev-parse` 驗失敗,結束碼 2,訊息是「認不得範圍」,不是「以 - 開頭」。
- 實際危害:沒有。`merge-base` 的選項都不寫檔,也沒走到 `git diff`。這是縱深防禦層面,加上註解講的和行為不符。
- 測試的四個壞輸入只有 `--output=x.txt...HEAD`(左端),沒有右端那一型,所以照綠。

歸因:有證據的原有漏查。兩版都用包了一層記參數的假 `git` 執行 `lumos finding-rules check --diff 'HEAD...-x'`,修前(800b65d5)與修後(214c70c5)都記到 `GIT merge-base HEAD -x`。這次修補只擋住了兩個點的 `HEAD..-x`。

依據: repro: `PATH="<假 git 目錄>:$PATH" python3.14 <副本>/scripts/lumos finding-rules check --diff 'HEAD...-x' --repo <小 repo>`
```
== after HEAD...-x
擋下:git 認不得範圍 'HEAD...-x' 的 '-x'
rc=2
GIT merge-base HEAD -x
== after HEAD..-x
擋下:git 認不得範圍 'HEAD..-x':有一端以 - 開頭,會被 git 當成選項
rc=2
```

## F2 決策帳只擋「帳檔本身是捷徑」,docs 目錄是捷徑時照樣寫到 repo 外
severity: minor
blocking: 否
引句:「帳檔是捷徑就擋,免得追加到 repo 外(代碼審 r2 資安席)」
file: `scripts/lumos:55273`

攻擊路徑:
- 誰:能提交內容到 repo 的人。
- 從哪:repo 裡把 `docs` 提交成指向外部目錄的符號連結。
- 送什麼:使用者在那個 repo 執行 `finding-rules decide`。
- 拿到什麼:`.finding-rules-log.jsonl` 寫進外部目錄。

具體失敗:
- `_escape_log_guard` 只檢查 `log.is_symlink()`,父目錄是捷徑時不成立。
- 結束碼 0,印「寫入 <repo>/docs/…」,檔案實際落在外部目錄。
- 寫入範圍有限:檔名固定,內容是一行 JSON。既有的逃逸帳是同一支檢查,屬同族既有限制。

歸因:有證據的原有漏查。修前與修後跑同一個目錄捷徑案例,都是結束碼 0,外部目錄出現 `.finding-rules-log.jsonl`。

依據: repro: `ln -s <外部目錄> <repo>/docs && python3.14 <副本>/scripts/lumos finding-rules decide dup-impl --reject --note "測試理由內容" --by me --repo <repo>`
```
== after dir-symlink
✓ 記下了:dup-impl 拒絕(憑證 FR-6ab6d039)
    寫入 .../t-after/repo2/docs/.finding-rules-log.jsonl
rc=0
.finding-rules-log.jsonl      <- ls 的是外部目錄
```

## 逐條判定

資安三類:
- **①提示注入:** 已看,沒有發現。席報告標題、決策帳理由、設定檔 `why`、檔名在文字輸出走 `_fr_out`/`_fr_err`,一次呼叫只印一行。JSON 輸出走 `_json_text_escaped`。SARIF 的訊息帶設定檔文字,只做 JSON 本身的跳脫,沒看到可利用的路徑。
- **②讀寫與執行越界:**
  - 見 F2。
  - `check` 只用 `ast.parse` 和斷詞,不執行被檢查的程式。
  - `--diff` 帶 `--no-ext-diff`、`--no-textconv`,內容用 `cat-file` 批次讀。
  - `--sarif` 用原子換名,不跟隨目標捷徑。
  - 掃整份快照的新增行,AWS、GitHub、`sk-` 型金鑰、私鑰、gmail 信箱的樣式命中 0 行。
- **③非刻意繞過守衛:**
  - 見 F1。
  - `docs/.finding-rules-log.jsonl` 加進簿記白名單,它只是資料帳,沒有讀端會執行它。
  - 二進位檔與引號檔名列進「沒檢查」,不會當成乾淨。

其他:
- **併發類檢核題:** 範圍外,視為誤報。
- **證據包 E571e27abc06f(資源類,`scripts/lumos:54851`):** 屬資源席,不判。
- **R15 邊界驗證:** 除 F1、F2 外沒有發現。
- **R16 秘密不進 log:** 已看,無。
- **R18 反序列化與 shell:** 已看,只用 `json`,外呼都是參數清單,沒有 `shell=True`。
- **殘留問答(圖譜鏡頭必答):** `governance/residual-index.json` 在 359309ad..214c70c5 之間沒有改動,`docs/.governance-log.jsonl` 的差異裡含 `residual` 的行數是 0。這次沒有新增殘留,沒有可比對的問答,換編號重問與第二代理兩題不適用。
- **固定席合約:** 我沒有逐條實測 search、guard kill 等合約,這份差異裡沒看到資安面的牴觸。

## 三問

**① 原問題的修復效果有何行為證據**

| 案例 | 修前 800b65d5 | 修後 214c70c5 | 判定 |
|---|---|---|---|
| 決策帳是指向外部檔的捷徑,執行 `decide` | rc 0,外部檔從 1 行變 2 行 | rc 2,印「決策帳檔是一個符號連結」,外部檔仍 1 行 | 已修復 |
| `--diff HEAD..-x` | 右端先被拿去拆範圍與解析,才回「認不得」 | 解析前就擋,訊息是「以 - 開頭」 | 已修復(兩個點的寫法) |
| `--diff HEAD...-x` | 進 `merge-base` | 進 `merge-base` | 沒修到(F1) |
| 決策理由帶換行與雙向覆寫字元,輸出消毒 | `--all` 沒列出該筆已拒紀錄,看不到理由 | 換行變空白,U+202E 印成 `\u202e` | 消毒效果缺修前對照,未判定 |

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立**
- **`decide` 正常寫入:** 兩版都是 rc 0 並寫入帳檔。
- **共用的 `_escape_log_guard`(逃逸帳那一邊):** `-k escape` 子集在修前、修後都是 224 passed、0 failed。
- **`finding-rules` 整體:** 修後 `-k finding_rules` 是 232 passed、0 failed。這組沒有跑修前版本,不能當成保留行為的兩版證據。
- **其他修補函式(AST 規則、大檔分段、批次讀取):** 不在我的資安鏡頭內,沒有做兩版對照,未判定。

**③ 新發現的同一案例在修前、修後各是什麼結果**
- **F1:** 修前、修後都把 `-x` 交給 `git merge-base`,都是 rc 2。
- **F2:** 修前、修後都是 rc 0,寫進外部目錄。

實驗目錄 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/資安-sonnet56` 已照指定的整行指令刪除,repo 內沒有改任何檔。

最高等級是 minor,兩條都不擋。
