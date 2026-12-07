severity: major

整體結構對齊鄰居,但有一處「第二種做法」:型錄表格的讀法。另有一條 minor 和兩個 ⚠。

## 三問

**1. 分層與依賴方向:大致對齊,一處例外(a1)**
- `--alert-pack` 放在 check.py 檔尾,接在 `choice_pack_main` 後面(`configs/ast-grep/kotlin-android/check.py:2303`)。它依序做參數驗證(`_alert_args`)、找 ast-grep、算問題(`alert_pack_problems`)、印報告(`_alert_report`)。這與 `--choice-pack` 的 `choice_pack_main` → `choice_pack_problems` 同形。
- 規則讀取走既有的 `_load_rule_dirs`(從 `load_rules` 抽出共用),訊息格式走既有的 `message_problems`(加了預設等於 Kotlin 現行的參數)。掃描走 `scan_ranges(config_path=…)`,參數讀值走 `_argv_values`,找 ast-grep 走 `sg_arg`。這幾處都沒有另起一套。
- 分派從 `if "--choice-pack" in argv` 改成 `_PACK_MODES` 表(diff 的 `main` 段)。`--catalog-only` 仍是原本的 if 寫法。結構對,只是同一個函式裡兩種分派寫法並存,算不上第二種做法。
- 目錄與檔案位置:規則包放 `configs/ast-grep/csharp/`,樣本放 `samples/bad|good/<規則 id>/`,型錄加在 `skills/csharp-idioms/checks-catalog.md`。這些與 Kotlin 與 C# 選擇點包的擺法一致,沒有跨層直呼。
- 筆記寫在 `Systems/csharp規則包`、`Systems/kotlin規則包`、`Systems/回合結束寫法檢查`、`Systems/linter精選目錄`,與鏡頭列的家一致。
- 已裁定的三處不同(一規則一檔、三級、`--fp-must-hit`)不報。

**2. 命名與錯誤處理:對齊,一處 ⚠(a3),一條 minor(a2)**
- 測試名 `t_csharp_rulepack_*` 對應 `t_kotlin_rulepack_*`。
- 函式名 `alert_*` 是公開、`_alert_*` 是私有,與 `choice_pack_*` 同風格。
- 訊息格式和 `choice_pack_main` 用同一套「`<誰>: <原因>`」輸出,另有 `--json`。
- 錯誤處理的細節見 a2、a3。

**3. 第二種做法:有一處(a1)**
- 其他函式要嘛已共用,要嘛是 Kotlin 自檢與 choice-pack 本來就各自一份的寫法。
- 唯一直接重造既有函式的是 a1。

## 發現

### a1 〈告警型錄〉表格自己手寫一遍讀表,沒走既有的 `section_table`
severity: major
blocking: 是
引句:「+    sec = _section(text or "", section)」
file: `configs/ast-grep/kotlin-android/check.py:254`(`section_table`,「型錄依節名讀一張表」,被 `dt_table` 在 306 行和 `choice_tables` 在 1580 行共用)
- **對照**:`section_table` 負責切節、取表頭(`_table_header`)、逐列切格(`_cells`),並檢查每列欄位數。
- **新碼**:`alert_catalog_problems` 把前三步各自重寫了一遍。它沒有欄位數檢查,短列用 `c[hdr["出處"]] if hdr["出處"] < len(c) else ""` 吞掉。
- **維護風險**:型錄表格有兩套讀法,哪天 `section_table` 補欄位規則,這一套不會跟著變。
- **具體失敗場景**:在〈告警型錄〉的 SGC-2 列末尾多塞一格,表頭是 6 欄、那列變成 7 欄。
  - 用 `section_table` 的鄰居讀法會回報「告警型錄欄位數 7,應為 6」。
  - `--alert-pack` 則通過,rc=0。
- **跟計劃的關係**:計劃只寫明「沒有那一節印沒比對」(S11)是刻意的,沒有提欄位數。
- **重現**(臨時複本,已刪):
  1. 複製型錄,只在 `| SGC-2 |` 那一列末尾加 ` 多餘欄 |`。
  2. 執行 `python3.14 configs/ast-grep/kotlin-android/check.py --alert-pack --rules configs/ast-grep/csharp --id-prefix cs- --code-prefix SGC- --catalog <複本> --catalog-section 告警型錄 --skill skills/csharp-idioms/SKILL.md --fp-must-hit --require-ignores`。
  3. 輸出 `告警規則包自檢通過:4 條規則(接閘 1、覆核 0、停放 3)`,rc=0。
  4. 同一份複本用 `section_table(t,"告警型錄",r"^\|\s*SGC-\d+\s*\|",("代號","出處"),"告警型錄","<catalog>")` 讀,第三個回傳值是 `[('SGC-2', '告警型錄欄位數 7,應為 6')]`。
- **建議**:改呼叫 `section_table`,保留「沒有那一節就回 None 並印沒比對」這層判斷。

### a2 命中檔歸屬的函式另寫一支,沒推廣既有的 `_sample_owner`
severity: minor
blocking: 否
引句:「+def _alert_owner(f, good):」
file: `configs/ast-grep/kotlin-android/check.py:2145`(`_sample_owner(f, kind)`)
- **場景**:兩者做同一件事,都是「命中檔屬於哪條規則的樣本目錄」。
- **差別**:`_sample_owner` 綁死 `HERE`,所以 C# 包的絕對路徑不能直接用。新碼沒有給它加根目錄參數,而是另寫一支回傳 `(路徑, owner)`。
- **風險**:將來樣本目錄結構改了,要改兩處。因為 `_sample_owner` 還能改,算 minor。

## ⚠ 交編排者(鄰居本身不一致,不硬判)

### a3 沒裝 ast-grep 的離開碼
- **新碼**(`alert_pack_main`):印到 stderr,離開碼 2,不印通過。引句:「+    sg_c = sg or shutil.which("ast-grep")   # 不退去找 sg:Linux 上 sg 是切換群組的系統工具」。
- **對照一**(Kotlin 整套 `main`):同樣是 stderr、離開碼 2。
- **對照二**(`choice_pack_main`,`check.py:2303` 起):印「沒檢查到」到 stdout,離開碼 0,「不算問題」。
- **判斷**:新碼與 Kotlin 整套一致、與 choice-pack 不一致。兩個鄰居本身就不同,專案沒有唯一的既有做法,所以不判。

### a4 型錄缺那一節的處理
- `--alert-pack` 沒有〈告警型錄〉節時印「沒比對」並通過。
- 同一支檔裡 `section_table` 把缺節當問題,choice-pack 把缺型錄檔當問題。
- 計劃 S11 明寫要這樣,屬已裁定。我只提醒:`--catalog` 是呼叫端明確指定的,節名打錯也會靜默通過(實跑 `--catalog-section 不存在的節`,印提示後 rc=0)。

## 圖譜鏡頭固定席

- `Systems/kotlin規則包`、`Systems/csharp規則包`(家):D patch 同步了 `about_code`、`responsibility` 與 WHY/RULE/PITFALL 摘要行,格式都齊(WHY 有 `出處` 與 `因`,PITFALL 有 `根因` 與 `test`)。
  - 這與第 2 層加的行寫法一致。
  - 唯一牽連是 a1:csharp規則包寫「查型錄每條代號有一列、出處不空」,沒有提欄位數。
- `Systems/測試假綠形態`(★INVARIANT★):要求還原翻紅釘配前置斷言。T patch 的測試把真規則包與壞例命中放在同一條測試裡(如 `t_csharp_rulepack_samples` 先查分級與 rc0 再改壞),結構符合,不受 diff 影響。
- `Systems/arch-alignment-lens`、`測試執行器`、`test-quality-handbook`:只牽連 `test_lumos.py` 的新增,測試命名與鄰居一致,不影響。
- `Systems/授權與歸屬`(★INVARIANT★):新增檔都在 `configs/`、`skills/` 下的規則與樣本,沒動 `_VENDORED_TOOLKIT` 或 `scripts/lumos`,SPDX 要求不受影響(沒逐檔核對新增檔是否需要 SPDX 行,未驗)。
- `Systems/bound-tests-gate`:靠 test 綁定,新增的 22 支測試方法名都以 `t_` 開頭。我沒跑閘本身,只判不影響。
- 超出上限只列名的各篇(canary-audit、guard-kill、lint-new-gate 一帶等):diff 沒有碰它們的職責,判不影響。
- 殘留索引的問答:鏡頭說殘留算不出來。diff 內沒有改編號或改字重問殘留決策的內容,第二個代理也沒有出現。
- 棧別效能檢核 5 題都答不適用:同意。diff 是同步自檢腳本,沒有 async 或外呼。

## 已驗與未驗

- **已驗**:
  - 逐行對照 `check.py` 的 `section_table`、`_sample_owner`、`scan_ranges`、`choice_pack_main`、`_argv_values`、`sg_arg`。
  - 實跑 a1 與 a4 的重現。
  - 實跑 `--choice-pack` 缺檔的行為。
- **未驗**:
  - T 包測試本身沒有逐條審。
  - 沒做改壞實驗。
  - 圖譜筆記只看了摘要行格式,沒跑 `lumos lint`。
- **臨時目錄**:已用字面指令 `rm -rf /tmp/lumos-seat-work/code-CSharp規則包地基/架構對齊-sonnet` 刪除。
- **repo 唯讀**:沒改 repo 任何檔。
