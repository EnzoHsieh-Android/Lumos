severity: major

我是照三個月後接手的人去讀。技能檔的兩段 JSON 例子和三支指令我都實際跑過。其中一處文件與程式對不上,照做會被擋下(F1);其餘多為措辭或精度問題。

### F1 技能檔說三支指令都能加 `--json`,但 profile 加了會被擋下
severity: major
blocking: 是
引句:「三支都可以加 `--json` 給程式讀。專案沒有假設檔時三支都安靜回 0,只說一句這個專案沒有效能假設檔。」
file: `scripts/lumos:49860`
重現,用技能檔最小例存成 `.lumos/perf-assumptions.json` 後跑:
```
$ lumos perf-assume profile --source assumptions --json --repo .
擋下:perf-assume profile 用不到 --json
rc=2
```
- **程式怎麼做**:`_perf_assume_dispatch` 的 `allowed["profile"]` 只收 `--source`、`--window-seconds`。`profile` 本來就只輸出 JSON,原計劃範圍 14 也寫「`check`、`budget` 收 `--json`(`profile` 本來就只輸出 JSON)」。
- **程式測試**:`t_perf_assume_unused_flag_rejected` 已把 `("profile","--source","assumptions","--json")` 釘成回 2。
- **文件怎麼寫**:技能檔照寫「三支都可以加」,reference.md 的新列在 `[--json]` 的寫法也沒分子指令,04 手冊那列最後一欄的「`--json` 給程式讀」同樣沒分。照這些文件把 `--json` 接進 CI 的 profile 步驟會得到結束碼 2。
- **例子與規則**:兩段 JSON 例子本身都對。`check` 回 0 且安靜;`budget` 兩種資料量都是 1 道、上限 1,不提醒回 0。沒有假設檔時三支都回 0,`check` 與 `budget` 印一行說明,`profile` 說明走錯誤輸出。

### F2 「每一則提醒都以『依假設成立』開頭」只對 budget 成立
severity: minor
blocking: 否
引句:「WHY:三支子指令都只提醒不擋推送,每則提醒開頭帶」
file: `scripts/lumos:49711`
- **技能檔**:「它的每一則提醒都以『依假設成立』開頭」。
- **reference.md 與 04 手冊**:同樣寫「提醒都以『依假設成立』開頭」。
- **實際行為**:過期 90 天(例:`提醒:GET /orders:來源是假設或估算,確認日期距今超過 90 天,該回頭看一次`)、`confirmed-tomorrow`、`unknown-key` 都是「提醒:」開頭。budget 的「只量了一種資料量」「沒量到」是不帶字樣的說明行。
- **計劃怎麼寫**:原計劃〈實務隱患〉明寫「`check` 只驗格式…所以不帶」,所以計劃與程式一致,是技能檔、reference、04 手冊和 Systems 筆記的 WHY 寫得比計劃寬。
- **後果**:拿這個字樣當篩選條件的人會漏掉 `check` 的提醒。

### F3 reference.md 新列漏了 `--window-seconds`,也沒說 profile 一定要 `--source`
severity: minor
blocking: 否
引句:「lumos perf-assume <check/profile/budget> [--repo <root>] [--json] [--source assumptions] [--results <結果檔>]」
- **旗標對照**:`perf-assume check --help` 列出的 `--window-seconds PA_WINDOW` 沒進去。
- **`--source` 必填**:`profile` 不帶 `--source` 會「擋下:perf-assume profile 要給 --source」。
- **表格結構**:新列的直線字元數與相鄰列一致,沒有被撐破。

### F4 筆記的 WHY 掛了測試,但測試沒守那一句
severity: minor
blocking: 否
引句:「帶小數點或指數的數字讀檔時直接讀成十進位精確數,絕對值上限 10 的 15 次方,算的時候丟出的算術例外歸成」
- **效能假設檔 WHY #2**:`t_perf_assume_check_number_and_date_validity` 只釘 `1e999999` 回 2。「算術例外歸成擋下」那一句,perf 測試裡沒有任何案例(grep「算不出來」在 perf 測試無命中)。
- **安全證據閘 WHY**:「不給參數時行為不變」掛的是 `t_perf_assume_format_version_and_broken_json`。那支測試只讀壞 JSON 看 perf-assume 的擋下,全測試檔唯一呼叫 `_secinv_json_loads(..., parse_float=...)` 的在 `scripts/test_lumos.py:147337`,沒有任何一處不帶參數去驗結果仍是 float。
- **上面這個 WHY 的引句**:「嚴格 JSON 讀法多了一個選用的小數讀法參數,」

### F5 指令索引 INDEX.md 沒列新指令
severity: minor
blocking: 否
引句:「**`commands/INDEX.md`**(本 skill 目錄下)是 105 個指令的總目錄」
file: `skills/lumos-project-notes/commands/INDEX.md:36`
- **現況**:reference.md 把總數改成 105,並說 INDEX.md 是總目錄。但 INDEX.md 第 36 行對 04 手冊的清單仍只到 `macrobench / anchor`,沒有 `perf-assume`。
- **後果**:從索引找這支指令會找不到,只能在 04 手冊裡才看到。

### F6 計劃內部有數字與陳述對不上
severity: minor
blocking: 否
引句:「對新指令那一段程式改壞 268 處(手列的判斷與邊界,加上每則格式錯與提醒各拿掉一次、各換一次級別),首輪 179 處有測試翻紅。」
- **改壞次數**:同一條接著寫存活 89 處、刪掉 5 處,最後「266 處每一處都有測試翻紅」。268 減 5 是 263,不是 266,中間加了幾處沒交代。
- **代號清單矛盾**:原計劃範圍 14 寫「`code` 的清單在各階段實作時定,列在 [[Systems/效能假設檔]]」。實際上 Systems/效能假設檔 的筆記寫「代號清單不抄在這裡(以程式為準)」,清單只在計劃的〈審計修正紀錄〉裡。
- **其餘第一階段的出入條目**:五條的其餘部分屬實。
  - 格式錯 11 個、提醒 8 個、說明 6 個,共 25 個代號,程式裡全在。
  - 格式錯回 2。
  - 路由兩則提醒看原文。
- **計劃狀態**:原計劃狀態 `doing`,但開頭仍是「(草稿。…)」,〈現況〉仍寫「讀主線 1de82654f」。
- **拆出去那一篇**:那一篇的〈現況〉寫「第一階段在 2026-12-08 還沒落地」,第一階段落地後會過時。

### 預期值逐列對照
實際跑指令對照第一階段預期值,以下都一致:S1、S2、S3、S5(91 天提醒、90 天不提醒)、S6、S8、S9、S10、S20、S28(明天提醒、`peak_rps` 小於預期、`engine`、小數限制)、S29、S49。

另外 `1e15` 在整數欄位被擋,符合「整數不收指數寫法」。

### 兩篇計劃之間
- **S 編號**:原計劃 S1–S15、S19–S21、S27–S30、S37、S45、S46、S49,加上拆出去那一篇的 S16–S18、S22–S26、S31–S36、S38–S42、S44、S47、S48,沒有重號,只缺 S43。S43 在 diff 裡沒有出現,也沒有任何地方引用它。
- **指向**:互相指向的範圍、條款、`#d1`、〈要人裁〉第 2、9 項都存在。
- **lint**:四篇計劃與筆記 `lumos lint` 都是 0 問題。
- **綁定測試**:掛了不存在測試名的,全是第二、三階段條款(S12–S15、S21、S30 與拆出去那篇),計劃明寫規格閘只提醒。

### 圖譜鏡頭
固定席計算超時,我改讀 `lens.txt` 逐條答。以下都判不影響,理由是這次文件包沒有動這些節點宣稱的行為,只新增指令分支與筆記。

- **lumos-cli-read(search 預設排除 superseded)**:不影響。新增的 `[status:superseded]` 在 Macrobenchmark 計劃的 WHY 行,`[被取代:]` 指到 `#d1`,lint 通過。
- **guard-kill、bound-tests-gate、lumos-cli-lifecycle、測試假綠形態、pitfalls-code-loop、loop-convergence-recording**:不影響。新 WHY 行都不是 ★INVARIANT★ 或 ★RISK★,不會進受波及合約測試。
- **design-loop(處置閘要求計劃有 `[SN]` 且有綁定測試)**:⚠ 第二、三階段條款綁了現在不存在的測試名,交編排者確認。
- **其餘只列名的節點**:沒有理由認定受影響。

臨時目錄已刪。

共 6 條,最高等級 major。
