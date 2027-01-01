severity: minor

### F1 雲端補建本機 main 之後,預設分支叫 develop、main 落後的專案,拿掉平台宣告不再被擋
severity: minor
blocking: 否
file: `scripts/lumos:90589`
引句:「for b in main master "$DEFAULT_BRANCH"; do」
依據: `repro: 臨時專案加雲端複本,修前與修後各做步驟裡的分支準備,再跑 choice-ci`
```
專案:main 沒有 .lumos/config.json;develop(預設)宣告 csharp-xunit;feat 把設定改成 {} 並改 src/A.cs
指令(兩版各一):LUMOS_HOME=<不存在> python3.14 scripts/lumos choice-ci --diff 0{40}..HEAD --push-remote origin --pushed-ref refs/heads/feat --repo .
修前 697c58f16(本機分支:develop)      rc=1  沒查成(宣告與測試):C# 的測試平台宣告在這次改動裡被拿掉或換掉了,主線上還有
修後 923a1afcc(本機分支:develop main)  rc=0  選擇點:這次不用處置(C#:沒有宣告 C# 測試平台)
```
歸因:這次修補造成。

- **走到哪裡**:`_mainline_ref` 先認 `main@{upstream}`。步驟現在會建出本機 `main`,所以可信版本從「範圍起點」變成「跟舊 main 的分岔點」。那一版還沒有宣告,「宣告被拿掉」就偵測不到。修後步驟第一次試問即回 0,整步結束。
- **攻擊路徑**:
  - 誰:照常操作的 AI 或使用者本人。
  - 從哪:在功能分支改 `.lumos/config.json`,開合併請求。
  - 送什麼:拿掉平台宣告,同時改到 C# 檔。
  - 拿到什麼:雲端綠燈,這次改的判斷沒有被查。
- **為什麼列 minor**:前提窄,要預設分支不叫 main 或 master,而且另有一條落後、還沒有宣告的 main。本機若有那條 main,讀的也是它,這是計劃寫明的主線讀法(推論,本機情形沒實跑)。
- **同一機制的另一面(沒實跑)**:舊 main 上的 `choice.skip_dirs` 在 develop 已經移除時,雲端會照舊版略過那些資料夾。

### F2 流程檔的 on 寫成跨行的中括號清單時,略過訊息仍說雲端會紅
severity: minor
blocking: 否
file: `scripts/lumos:119012`
引句:「return set(re.findall(r"[a-z_]+", same))」
依據: `repro: 載入修後主程式,把臨時專案的流程檔改成跨行清單後叫 _choice_cloud_says(遠端 ref 為 refs/heads/main)`
```
on: [
  pull_request
]
修後:_ci_on_events 回空集合;訊息=雲端這一次會紅,但下一次推送就不會再看這幾行,現在就補
對照:on: [pull_request](單行)訊息=接了這一道的流程檔只在 pull_request 觸發,這次推送之後雲端不會再查,現在就補
```
歸因:原有漏查。上一輪資安席那一條沒收掉這個寫法;修前一律說會紅。

- **走到哪裡**:`same` 是 `[`,抓不到任何事件名,得到空集合。`_choice_ci_wired` 的 `x or {"?"}` 把空集合當成「讀不出」,於是當作會跑。健檢也因此不出聲。
- **攻擊路徑**:
  - 誰:使用者本人。
  - 從哪:直接推主線時用單次略過。
  - 送什麼:流程檔是上面那種跨行寫法、只有 `pull_request`。
  - 拿到什麼:訊息說雲端會紅,實際上那個流程不會跑,那幾行沒人再查。
- 這種寫法少見,擋不擋的判定不受影響。

### 上一輪與這次修補的查核(資安面)
- **上一輪資安那條(只在合併請求觸發卻說會紅)**:常見寫法已修好。同一個臨時專案、流程檔只有 `pull_request`、遠端 ref 給主線:修前訊息是「雲端這一次會紅…」,修後是「只在 pull_request 觸發,這次推送之後雲端不會再查」。例外見 F2。
- **「先問一次,過了就結束」**:宣告了 C#、有改到 `.cs`、規則檔資料夾不存在時,`choice-ci` 回 1(「型錄或規則包不在」),沒有變成通過。用同一指令跑修前與修後的主程式都是 rc=1。修前的步驟本身沒有「先問」這一行。F1 是這一問會放過的一個情形。
- **整步流程**:我沒有把整段 bash 端到端跑過(含下載與 pip 替身),這部分未判定。F1 只跑了分支準備與 `choice-ci`。
- **shell 插值(讀碼)**:`$b`、`$DEFAULT_BRANCH`、`$BEFORE`、`$SHA`、`$GITHUB_REF`、`$at` 都有引號;事件欄位經 `env` 傳入,沒有直接展開進指令稿。
- **合併請求能不能讓步驟執行對方的檔(讀碼)**:步驟本來就執行取出版本裡的 `scripts/lumos`,這次修補沒有新增這種入口。

### 逐類結論
- ①提示注入:已看,無。流程檔事件名只取 `[a-z_]`,新增的下一步訊息是固定字串與提交編號。
- ②讀寫與執行越界:已看,無。修補沒有新增下載來源、密鑰或信箱;讀流程檔只回事件名。
- ③非刻意繞過:F1、F2。
- 併發類檢核題:範圍外,誤報。
- python-idioms R15、R16、R18:沒有新增的秘密記錄、反序列化或 `shell=True`。

### 固定席與證據包
- **`Issues/code-loop守衛main-direct盲區`、`Systems/pitfalls-code-loop`**:修補沒有改代碼審的判定,不影響。
- **`Systems/lumos-cli-lifecycle`**(re-inject 只覆蓋標記之間的合約):修補沒碰 re-inject,不影響。
- **`Systems/bound-tests-gate`、`Systems/guard-kill`、`Systems/lumos-cli-read`**(綁定測試、kill 的離開碼與 JSON、search 排除規則):修補沒改這些路徑,不影響。
- **`Systems/專案檢查總表`**:修補只動範本的工作上限與步驟內容,總表靠字面找 `scripts/lumos choice-ci`,該字串仍在,判不影響。
- **`Systems/測試執行器` 與超出上限只列名的各篇**:修補沒改它們描述的機制;只列名的沒有逐篇打開。
- **新增殘留**:沒有新增。修補差異裡沒有新的殘留索引或問答列,動到的筆記是雲端補查計劃與規格閘筆記。
- **證據包**:0 筆。其中秘密掃描標為部分完成,有 1 支太大或讀不到的檔沒掃。

臨時目錄已刪。最高等級:minor
