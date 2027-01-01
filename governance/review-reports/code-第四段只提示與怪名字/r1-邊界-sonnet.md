severity: minor

沒有 blocker 或 major。找到 4 條 minor。`_path_show` 與 `_root_name_stop` 在一般名字上沒誤擋,歸檔與反安裝只換了印出來的字。

### F1 收工掛鉤現在會把長路徑悄悄切到 160 字,也會吃掉組合表情裡的連接字元
severity: minor
blocking: 否

引句:「*[f"   • {_safe_path(r)}{'(已刪除)' if r in deleted_rel else ''}" for r in rel],」

file: `scripts/hooks/claude/check-graph-sync.py:1144`
file: `scripts/hooks/claude/_hookshared.py:207`

- **失敗場景**:改了一支相對路徑超過 160 字的檔(Android/Java 深套件做得出來)。收工提醒列出的路徑被切掉尾巴,沒有省略號,副檔名和類別名都不見。改動前這裡是完整原樣。
- **同一支函式的另一個副作用**:`_safe_path` 會刪掉所有不可印字元,`👨‍👩‍👧` 變成 `👨👩👧`,反引號變成單引號,照著複製找不到檔。
- **現有測試**:`t_path_show_hooks` 沒有長名字或組合字的案例,抓不到。

依據: repro: `python3.14 -c`,匯入 `_hookshared._safe_path` 餵 186 字路徑與組合字
```
186
app/src/main/java/com/example/company/product/feature/checkout/presentation/viewmodel/internal/delegates/payment/method/selection/CreditCardPaymentMethodSelecti
ab 👨👩👧 x'y        ← 輸入是 'a\u200cb 👨‍👩‍👧 x`y'
```

### F2 體檢的輸出過濾漏掉短名字:只印檔名的地方,換行後段照樣自成一行
severity: minor
blocking: 否

引句:「印檔名的地方有幾百處,所以在輸出那一層統一換成代碼,不逐處包。」

file: `scripts/lumos:96193`

- **原因**:`_odd_names_shown` 只在名字的英數字(中文也算)超過 3 個時,才單獨替換 stem 與資料夾段。程式註解寫的是「只含一兩個字」,實際排除到 3 個。
- **失敗場景**:`Issues/`、`Systems/`、`Verification/` 各放一篇叫 `x\n過.md` 的筆記。體檢的同名檢查只印 stem,換行原樣印出。
- **同一類**:名字是 `\x1b[2J` 時英數字只有 `2J`,在只印 stem 的地方,終端控制碼會原樣送出。這一例我是讀程式推得的,沒實跑。
- **限制**:要名字很短而且走到只印 stem 的段落,可夾帶的字很少,所以列 minor。

依據: repro: 臨時專案放上述三篇,跑 `lumos doctor`
```
26-      • x
27:過: Issues/x\u000a過.md , Systems/x\u000a過.md , Verification/x\u000a過.md
```

### F3 筆記說掛鉤也走共用寫法,實際兩支各用另一套
severity: minor
blocking: 否

引句:「GRAPH_SAY="${GRAPH_ROOT//[[:cntrl:]]/?}"」

file: `scripts/hooks/pre-commit:111`

- **不一致**:問題單〈怎麼修的〉寫「換行、控制字元、看不見的字換成代碼」,而且「提交前掛鉤、收工檢查:每一處都走共用寫法」。
- **提交前掛鉤實際行為**:只把 `[[:cntrl:]]` 換成 `?`。U+2028、U+202E、零寬字照樣放行;在 `LC_ALL=C` 下連 C1(U+0085)也放行。
- **收工掛鉤實際行為**:用 `_safe_path` 直接刪字,不是換成代碼,見 F1。
- **影響**:中文在 C、en_US.UTF-8、zh_TW.UTF-8 三種語系下都保留,換行與 ESC 都擋住了。落差主要是筆記寫得比實作強。

依據: file: `scripts/hooks/pre-commit:111`

### F4 合併指令問題單新增段落說四種都只影響說明,同一篇卻寫第 4 種會擋下
severity: minor
blocking: 否

引句:「四種都只影響印出來的說明,雲端檢查檔現在也沒碰到,這次不修,照 2 月底那個日期再看。」

file: `docs/lumos-toolchain-knowledge/Issues/合併指令講哪幾步沒在這台跑的幾個缺口.md:46`

- **不一致**:第 4 種是守名單的測試漏認新步驟。同篇〈影響〉寫它漏掉時「合併指令會在本機跑不起來而擋下」,那不是只影響印出來的字。
- **舊文**:〈影響〉第一條原本就有同樣說法,新段落又重複一次。

依據: file: `docs/lumos-toolchain-knowledge/Issues/合併指令講哪幾步沒在這台跑的幾個缺口.md:46`

## 固定席逐條判定

| 節點 | 判定 |
|---|---|
| `lumos-cli-read`(search 排除 superseded 的合約) | 不影響:沒動 search 的濾網,只改 recent 印名字 |
| `lumos-cli-lifecycle`(re-inject 保留區塊外內容) | 不影響:怪名字在寫指示檔之前就回 2 或 None |
| `guard-kill`(rc 優先序、JSON 單行) | 不影響:沒動 guard kill |
| `bound-tests-gate`(綁定測試真跑) | 不影響:沒動該閘 |
| `pitfalls-code-loop` | 行為有改:只提示清單由八條變九條,筆記已同步 |
| `kotlin規則包` | `check.py` 只改註解,清單改動筆記已同步 |
| `graph-sync-coverage` | 判定邏輯沒變,提醒文字的路徑會被截斷(F1) |
| `測試執行器` | 只加筆記,不影響 |
| 其餘只列名的節點 | 沒逐篇讀,本席不下判定 |

## 四個重點怎麼實跑、結果如何

**(a) 極端名字**
- **輸入**:空字串、`.`、`..`、`...`、換行、歸位、ESC、C1、U+2028/2029、代理字元、反斜線、反引號、單雙引號、分解式重音、多種組合表情、5000 字、各種空白、BOM、私用區、U+3164、軟連字號、`-knowledge`。
- **結果**:該跳脫的都跳脫了,正常名字原樣通過。反斜線不跳脫,所以字面的 `\u000a` 和真換行印出來一樣,無害。
- **組合表情上限**:整條路徑超過 8 個連接字元(例如三個四人家庭表情)會整段跳脫,並被擋下。情境太牽強,不列發現。
- **父資料夾怪、專案名正常**:照擋,訊息印完整路徑,看得出是哪一層。
- **子資料夾**:init 取 git 頂層,update 取圖譜往上兩層,判的都是專案路徑,子資料夾名怪不影響。這一項是讀程式判斷的。
- **救法**:改名是可行的。怪名字的資料夾路徑在訊息裡是代碼寫法,不能直接複製貼上改名。
- **測試**:`-k t_path_show` 74 過、0 紅。

**(b) 歸檔與反安裝**
讀程式確認 `env.vault / rel`、`os.replace`、`shutil.rmtree(vault)` 用的都是原始路徑,跳脫後的字只進 `print`。測試也確認歸檔後檔名沒被改、答「n」時圖譜還在。`_deinit_say_ci` 的工作流程檔名另走 `_risk_paths_show`。

**(c) 掛鉤**
- `/bin/bash` 3.2.57 加 `set -u`,在 C、en_US.UTF-8、zh_TW.UTF-8 下跑替換式:沒出錯,中文保留,擋放行為不受影響。差異見 F3。
- `pre-commit` 另一處(日期加引號的訊息)仍印原始 `GRAPH_ROOT`。資料夾名帶控制碼時 git 會把暫存路徑加引號,判斷式對不上,我推斷走不到,不列發現。

**(d) 筆記與實驗紀錄**
- 雲端實跑的 120 支、綠 117、紅 3,以及重送實驗的 2+3+2=7,數字對得上。
- 第九條的「主人裁」有附 Q10 原話與轉達人;代裁都標了「Oreo 代裁,待主人複核」。沒看到 AI 代裁寫成使用者裁。
- 放回原文的舊問題單講的是已修的洞。F2 的殘留沒寫進公開筆記。

臨時目錄只刪了我自己那一層;原 repo 沒有改動。
