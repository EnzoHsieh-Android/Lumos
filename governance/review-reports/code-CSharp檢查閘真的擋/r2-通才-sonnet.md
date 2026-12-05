severity: minor

我主審的是 pkgB 測試包。pkgA 的函式我只讀了與測試相關的幾支。基線在修後版本 dde928c 的臨時副本上跑 `python3.14 scripts/test_lumos.py -k t_cs_gate`,結果 179 passed、0 failed。`t_cs_gate_project_interrupt_cleanup` 單跑也是 14 項全過。沒有改 repo 內任何檔。

## g1 路徑引號沒有測試保護

severity: minor
blocking: 否
引句:「cmd = job["cmd"].replace(_LINT_PROJECT_DIR_TOKEN, shlex.quote(rdir)).replace(_LINT_PROJECT_LUMOS_TOKEN, lumos)」
file: `scripts/lumos:47734`(pkgA 新增的 `_lint_project_run_one`)

- **改壞**:把 `shlex.quote(rdir)` 換成 `rdir`,也就是報告資料夾路徑不加引號。
- **結果**:`t_cs_gate_*` 全套仍是 179 passed、0 failed。這是我在複本上實際跑的,沒有一支測試變紅。
- **原因**:所有測試的暫存路徑和 `sys.executable` 路徑都沒有空白或特殊字元。S1 到 S13 只驗了 `{LINT_SARIF_DIR}` 的宣告形狀,沒有驗命令實際開出去時路徑有被引號保護。
- **代價**:`TMPDIR` 或專案路徑含空白時,命令會被拆成兩個參數,工具把報告寫到錯的地方。結果是「沒有任何報告」,走 env 放行,整專案閘靜默失效。只有 `TMPDIR` 被改成含空白路徑才會觸發,所以我只標 minor。
- **歸因**:未判定。修前版本沒有整專案命令,不適用;這是新功能原本就沒覆蓋的角落。
- **建議補法**:加一個 `TMPDIR` 含空白的案例,斷言假建置工具收到的報告資料夾參數是完整的一個路徑。

## 三問的回答

**1. 原問題的修復效果,有沒有行為證據?**
- 我沒有取修前版本(a550acc)做修前修後對照。
- 下列項目只有「修後測試綠」,不證明修前紅,歸因未判定:
  - 沒位置的 error 收成專案層級一條(`_lint_sarif_locless`)。
  - 被中斷時以 130 離開(S5)。
  - 刪檔觸發整專案命令。
- 以下是我實際在修後版本跑過、確認有效的(沒有修前版本的對照):
  - 兩種訊號各自走完,離開碼 130。
  - 第二個訊號隔超過兩秒時強制結束。
  - 建樹被打斷時不留登記。
  - 取自 `t_cs_gate_project_interrupt_cleanup` 的 14 項。

**2. 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- 測試顯示以下路徑成立:檔案命令照舊走快照且不建工作樹(S2)、檔案命令的報告不套抑制與 note 規則(S6)、空樹起點只跑現在那邊(S2)。
- 假建置工具的報告形狀大致像真的:
  - 2.1 版與 1.0 版分開造。
  - 涵蓋清單帶 BOM。
  - 路徑做百分號編碼。
  - 這幾點符合計劃與驗收紀錄的描述。
- 我沒有逐項對照真 dotnet 的輸出。

**3. 同一案例修前、修後各是什麼結果?**
- 僅 g1 這一案例有證據。修後 179 項全過;帶引號改壞版本一樣 179 項全過。
- 修前版本不含整專案命令,所以沒有修前對照。

## 圖譜固定席節點

我沒有跑 `lumos` 指令查節點,下面是憑 diff 範圍和節點宣稱的行為判斷的。

- **guard-kill**
  - 宣稱的合約是 guard kill 的 rc 優先序與 `--json` 純度。
  - 這份 diff 主要加了測試與 `lint-new` 路徑,看不出它碰到 guard kill 的 rc 邏輯。
  - 我沒有跑 `t_guard_kill_rc_precedence` 與 `t_guard_kill_json_purity`,所以只能說沒有看到違反。
- **lumos-cli-read(search 預設排除 superseded)**
  - 這包測試沒有碰 search。判斷是沒有。
- **bound-tests-gate**
  - 宣稱是 code-loop check 對固定席合約綁的測試逐支真跑。
  - 這包新增的 `t_cs_gate_*` 沒有改它綁定的測試名。判斷是沒有。
- **lumos-cli-lifecycle(re-inject 保留 sentinel 之外內容)**
  - 這包沒有動 re-inject。判斷是沒有。
- **design-loop(處置閘第五步)**
  - 這包測試沒有碰處置閘。判斷是沒有。
- **殘留問答那條**
  - 鏡頭檔寫「這次新增的殘留算不出來(時間預算用完)」。
  - 我沒有去翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,所以那條合約沒有逐條驗。回答「沒有換號重問」沒有憑據,未判定。

## 沒驗的範圍

- 只做了 g1 一個改壞實驗,其餘 22 處判斷我沒有逐一重做,作者自報的逐道改壞我沒有獨立重現。
- pkgA 的非測試部分(`_lint_show` 消毒、鍵形狀驗證等)我只讀了與測試對應的函式。
- 作者已承認沒覆蓋的 `a not in vskip` 我沒有處理。

我已用字面指令刪掉自己的臨時目錄。
