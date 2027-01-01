severity: major

## 第一部分:資安

三類都看過了:

- **①提示注入**:有兩條輕微的(F2、F4)。
- **②讀寫與執行越界**:已看,無。這一段差異只改輸出字串、測試和筆記。
- **③一步繞過的守衛**:`--name` 走得過擋下那一步,但輸出有跳脫,圖譜路徑寫的是新名字(見 F3)。repo 目錄名會原樣印出(F4)。

其他繞法的結果:

| 路徑 | 結果 |
|---|---|
| `--name` | 先經過轉換,寫進指示檔的是乾淨名字 |
| 獨立圖譜 repo 根 | `update` 走取名函式會擋;`init` 用轉換過的 repo 目錄名 |
| `update --source`、只刷紀律區塊(來源 repo 自身)、`--dry-run` | 都在取名檢查之後,讀程式確認 |
| `bootstrap` 印專案路徑 | 有跳脫(讀程式確認,沒有實跑) |
| 兩篇新問題單 | 沒有可以照抄的攻擊字串。它們指向的 r5、r6 收貨紀錄我依指示沒讀,那兩份有沒有放字串未驗 |

### F2 看不見的標籤字元放得過,會寫進 CLAUDE.md 與 AGENTS.md
severity: minor
blocking: 否
引句:「只擋換行與控制字元,組合表情符號與印度文連接字元照收」
file: `scripts/lumos:46647`
依據: repro: 在臨時 repo 建 `docs/ok<12 個 U+E00xx 字元>-knowledge/`,跑 `lumos init --no-pull --no-hooks`
```
rc 0
  CLAUDE.md 紀律區塊已注入(created)
  AGENTS.md 紀律區塊已注入(created)
CLAUDE.md 內標籤字元數: 12
```
歸因:有證據的原有漏查

1. 誰:提供專案的人。
2. 從哪:圖譜資料夾名。
3. 送什麼:人看不到、模型讀得到的 Unicode 標籤字元(類別 Cf,不在擋的三類裡)。
4. 拿到什麼:隱藏文字進了自動載入的指示檔。能控制 repo 的人本來就能直接寫指示檔,所以只算少一層保護。

### F3 問題單說初始化會擋下怪名字,帶 `--name` 時其實照過
severity: minor
blocking: 否
引句:「初始化與更新不受影響:取名字的那一處就擋下、教改名。」
file: `docs/lumos-toolchain-knowledge/Issues/圖譜資料夾名帶換行時體檢歸檔反安裝照樣印.md:36`
依據: repro: 圖譜資料夾名帶換行,跑 `lumos init --no-pull --name p`
```
rc 0
✓ 此 repo 已有 vault: docs/a\u000aMARK_LINE\u000az-knowledge
```
歸因:未判定

1. 名字有跳脫,沒有自成一行,所以沒有資安後果。
2. 同一篇「現在怎麼繞」寫「初始化會擋下帶換行的名字」,照它做的人會以為帶 `--name` 也會擋。

### F4 repo 目錄名帶換行時,初始化照樣原樣印成自成一行
severity: minor
blocking: 否
引句:「初始化與更新已經擋下這種圖譜資料夾名」
file: `scripts/lumos:49606`
依據: repro: repo 根目錄名帶換行,跑 `lumos init --no-pull --no-hooks`
```
rc 0
lumos init — 在 /private/tmp/…/c2/r
MARK_ROOT
q 建圖譜 vault: docs/r-mark-root-q-knowledge/
```
歸因:有證據的原有漏查

1. 誰:提供壓縮檔或目錄的人。
2. 從哪:repo 根目錄名。
3. 送什麼:帶換行的目錄名。
4. 拿到什麼:`init` 的輸出多出自成一行的字,`cd` 提示與寫檔路徑那幾行也一樣。指示檔裡是轉換過的名字,沒有受影響。
5. 這是主線原有行為,問題單只記了圖譜資料夾名與筆記檔名,沒記這一條。

## 第二部分:核對兩份證據

### F1 「已有圖譜」那行的跳脫拿掉,兩支測試全綠;原本守它的案例在改寫時掉了
severity: major
blocking: 是
引句:「for args in (("init", "--no-pull", "--stack", "kotlin"), ("init", "--no-pull", "--force")」
file: `scripts/lumos:49653`
依據: repro: 把該行的 `_risk_paths_show(str(existing.relative_to(root)))` 改回 `existing.relative_to(root)`
```
[現在 631226c15]
  t_vuln_folder_name_cannot_speak  9 passed, 0 failed
  t_vault_slug_round_trip         17 passed, 0 failed
[同一改壞,退到 3b5240099~1]
  ✗ 初始化講已經有圖譜時也一樣
  4 passed, 1 failed
[現在,改壞後跑 lumos init --no-pull --name p]
✓ 此 repo 已有 vault: docs/a
MARK_LINE
z-knowledge
```
歸因:有證據的修復回歸

1. 這一行是本分支為了「名字不自成一行」加的跳脫。
2. 舊案例 `init --stack kotlin` 走得到它。第 4 輪改成取名就擋下之後,新的五組參數全部在到這行之前就回 2。
3. 帶 `--name` 時 `_init_slug` 不看既有資料夾名,照樣走到這行,它是那條路唯一的保護。
4. 作者表格寫舊案例由「擋下並教改名」替代,替代斷言守不到同一件事。第 2 節逐處改壞的清單也漏了這一處。
5. 現在的程式行為是對的,缺的是測試。補法是在 `vault` 現場加一組 `init --no-pull --name p`,斷言名字不自成一行。

### 第 2 節其他處:逐處改壞的結果

我自己列了 11 項(含原樣),每項跑兩支測試:

| 改壞 | 有沒有紅 |
|---|---|
| 不擋 Cc、Zl、Zp、`-knowledge`(四項分開改) | 都有 |
| `init` 訊息不跳脫、`update` 訊息不跳脫 | 都有 |
| `init` 不回 2、`update` 不回 2 | 都有 |
| 舊名條件拿掉 `parent.name == "docs"` | 全綠。這是主線原有條件,跟擋怪名字無關,不列發現 |
| 「已有圖譜」那行不跳脫 | 全綠,即 F1 |

原樣是 9 passed 與 17 passed。

### 第 3 節:測試有沒有被拿掉或放寬

- **函式**:比對 3c87cf6f2 與分支頭的 `def t_*`,沒有任何一支消失。
- **分支對主線**:改到的既有斷言跟作者的表對得上。
- **逐個提交**:除 F1 之外,還有一處表裡沒寫。d2bd0a0bb 拿掉「分開問的每一次也帶離線比對與空的設定檔」,新的分批案例只驗 `--offline-vulnerabilities`,不再驗 `--config`。單次與分批走同一支 `_gl_ask` 的同一條指令字串,我講不出具體會改壞的方式,所以不列發現。
- **`scripts/lumos_tests` 以外**:
  - `merge_pr.py` 的不重跑名單多了 Gradle 那一步,內容逐字比對,計劃有記。
  - `ci.yml` 新增的 Gradle 步驟設 `LUMOS_TEST_TIMEOUT: "0"`,跟旁邊 .NET 那步同樣寫法。
  - 雲端範本 `head.yml` 的 `timeout-minutes` 從 30 放到 45,作者的表沒列。它是範本的工作時限,不是檢查門檻。
  - Kotlin 規則改只提示、只改文件時本機跳過,屬使用者已裁。
- **未驗**:`check.py` 與 `stop-lint-hook.py` 的整段改動沒有逐行審,只當上下文。作者用操作紀錄撈 364 個斷言名稱那個找法,我無法重做。

## 證據包

誤報: E849b47a95498, Ef0676b7270bf 理由:兩處都用 `with open(...)` 讀檔,離開區塊就關;屬資源席範圍,沒有資安面。

秘密掃描那一項寫有 1 支檔太大或讀不到,那支我沒有另外查。

## 現場與清理

自己的臨時目錄 `/tmp/lumos-seat-work/code-android-vuln-gate/資安-sonnet` 已照指定指令刪除。唯讀工作樹沒有改動。

測試紅時留在系統暫存夾的現場(沒有刪),都在 `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下:

- `gctl-run-9luy_ljc`
- `gctl-run-_7z7o_eu`
- `gctl-run-dsjfg7wd`
- `gctl-run-mwaejp4k`
- `gctl-run-qdzs3666`

這是用我的複本路徑比對出來的,可能不完整。其他幾次紅(包括退到舊版那次)的現場我沒能認出來。

最高等級: major
