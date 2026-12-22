severity: minor

## F1 修補把「帳本資料夾是指到 repo 外的捷徑就擋」從逃逸帳拿掉,只留在決策帳

severity: minor
blocking: 否

引句:「帳所在的資料夾實際落點要在 repo 裡(docs 指到 repo 外的捷徑就擋;指到 repo 內照寫)」

file: `scripts/lumos:24640`(共用檢查 `_escape_log_guard`,現在只看帳檔本身);呼叫端是 `scripts/lumos:28124` 的手動記逃逸和 `scripts/lumos:27921` 的撤回。

- **修前(34888c5b)**:共用檢查同時看帳檔與它所在的資料夾,`docs` 是捷徑時逃逸帳會擋下。
- **修後**:資料夾那一半搬進 `cmd_finding_rules_decide`,改看解開捷徑後的落點;共用檢查沒有補上同樣的判斷。
- **測試**:原本斷言「逃逸帳資料夾是捷徑也擋」的那行被移除,新的斷言只驗「指到 repo 內要放行」,所以指到 repo 外這條路沒有測試守著。
- **攻擊路徑**:
  - 誰:被打開的 repo 的作者。
  - 從哪:使用者或 AI 在那個 repo 跑 `lumos loop escape`。
  - 送什麼:`docs` 是指到 repo 外的捷徑。
  - 拿到什麼:一行 JSON 追加到外面那個資料夾的 `.escape-log.jsonl`,指令回 0、沒有任何提示。
- **限制**:外面那個資料夾要已經有圖譜目錄和含該迴圈編號的審查帳,例如使用者另一個用 lumos 的專案。檔名固定、只能追加,所以列 minor。
- **跟主線比**:主線 62cc7613 本來也只看帳檔本身。這條是分支內加過又拿掉的防護,不是比主線更差。
- **撤回路徑**:走同一支檢查,這次沒有實跑。
- **修法方向**:把「解開後要在 repo 內」的判斷放回共用檢查,兩本帳共用同一條。

歸因:有證據的修復回歸。兩版跑同一個現場與同一條指令,修前回 2,修後回 0 並寫到外面。

依據: repro: 現場是 `repo/docs -> <repo 外>/outside`,`outside` 內放 `kg-knowledge/Systems/` 與 `.canary-log.jsonl`(一列 `loop=code-x`);在 `repo` 裡跑 `python3.14 <兩版副本>/scripts/lumos loop escape code-x --desc "prod incident found" --stage prod --severity major --missing-defect-ref "尚無提交可指"`

```
after  0 ✓ 逃逸入帳:迴圈 code-x 放行的東西在「prod」被抓到 major 級缺陷。
['.canary-log.jsonl', '.escape-log.jsonl', 'kg-knowledge', 'reports']   ← repo 外多出逃逸帳
before 2 擋下:逃逸帳檔或它所在的資料夾是一個符號連結,不往裡寫(帳本必須是普通資料夾裡的普通檔案):
```

## 逐條判定

**逐類**
- **①提示注入**:已看,沒有發現。文字輸出經 `_fr_out` 消毒。檔名含換行的那支被列進「檔名被 git 加了引號」,沒有原樣印出。
- **②讀寫與執行越界**:只有 F1。
  - 決策帳指到 repo 外、帳檔本身是捷徑,兩版都回 2。
  - `--diff` 讀的是 git 物件,修後符號連結列進「沒檢查」。
  - 新增行裡沒搜到密鑰、信箱或下載指令。
- **③一步繞過的守衛**:除 F1 外沒有發現。三條 fr/ 規則只報不擋。

**固定席合約**:沒有看到資安面的違反。合約綁的測試我只跑了 `-k finding_rules`,其餘沒跑。

**併發類檢核題**:照 repo 範圍判誤報。

**證據包 E88dac5bbf65c**(`scripts/lumos:55140`,資源):這是 `_fr_read_head`,用 `with` 開檔且有讀取上限,判誤報。秘密掃描是 `not_checked`,我只用正規式掃過 diff 的新增行,不等於掃描過。

**新增殘留**:鏡頭沒算出清單,我自己查了 `62cc7613..1fd7951e`。`governance/residual-index.json` 與治理帳的差異裡搜 `residual` 是 0 筆,所以沒有可逐條回答的殘留,也看不出換編號或改字重問。

## 三問

**① 原問題的修復效果有何行為證據**

同一現場在兩版各跑一次 `check --diff … --json`,樣本含一支 NFD 檔名的 `é.py`、`sub/y.py` 和指到 `/etc/hosts` 的 `ln.py`。

| 案例(repair) | 修前 | 修後 |
|---|---|---|
| repo 根執行 | 只報 `sub/y.py`,漏掉 `é.py`;`ln.py` 被報成語法錯誤 | 兩支都報,`ln.py` 列為符號連結沒讀 |
| `--repo` 指到子資料夾 | checked 0 | checked 2,兩支都報 |
| 設了 `GIT_LITERAL_PATHSPECS=1` | checked 0 | checked 2,兩支都報 |
| `decide`,`docs` 指到 repo 內 | rc 2 | rc 0,寫入 |

**② 正常、錯誤與相鄰路徑是否仍成立**

| 案例(preserve) | 修前 | 修後 |
|---|---|---|
| `decide`,`docs` 指到 repo 外 | rc 2,外面沒多檔 | rc 2,外面沒多檔 |
| `decide`,帳檔本身是捷徑 | rc 2,目標沒被建立 | rc 2,目標沒被建立 |
| `check --diff` 一般檔 `sub/y.py` | 有報 | 有報 |

- **相鄰路徑**:逃逸帳這條不成立,見 F1。
- **修後測試**:`-k finding_rules` 是 275 passed、0 failed,只在修後版本跑過。
- **未判定**:`try_exempt` 的快取、JSON 同區塊覆蓋判斷、SARIF 通知、截斷計數、「只有刪行」訊息,本席沒有做兩版行為對照。

**③ 新發現的同一案例在修前、修後各是什麼結果**

F1:修前 rc 2、不寫;修後 rc 0,寫到 repo 外。

我的臨時目錄 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/資安-sonnet56` 已刪除,repo 內沒有改任何檔。

最高等級是 minor。
