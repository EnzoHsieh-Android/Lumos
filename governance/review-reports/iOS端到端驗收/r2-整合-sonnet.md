severity: major

### w1
severity: major
blocking: 是,照〈第一次接入〉的順序做會卡在錄基準圖,之後整套跑又被開跑前檢查擋下。
引句:「要比對截圖的話,裝截圖工具包」
1. 第 2 步裝完工具包就要「錄基準圖」。`install.sh` 只複製腳本和 `visual-env.sh`,不產生任何畫面 flow;它印的下一步是人先複製範本、改好 `.maestro/<畫面>.yaml`。
2. `visual-record.sh` 找不到那支 yaml 就回 2。就算有 yaml,flow 開頭是 `launchApp`,而到這一步清單上還沒有任何建置或安裝動作(`build` 要到第 4 步才寫)。全新的模擬器上沒有這個 App,錄不出基準圖。
3. 六步裡沒有寫操作流程這一步。設定的 `flows` 必填,而且檢查要求每支檔存在,所以第 4 步寫完設定會被說檔案不存在。
4. 第 6 步直接整套跑。開跑前檢查不接受沒提交的改動或沒追蹤的新檔,而第 2 到 5 步產生的 `.maestro/`、`.gitignore`、`.lumos/macrobench.json` 沒有任何一步叫人先提交。
5. 要補的是:寫 flow、先建置並裝上模擬器、錄基準圖、提交素材與設定,再整套跑。
file: `scripts/lumos:63445`
file: `scripts/lumos:64063`
file: `../maestro-visual-toolkit/lib/visual-record.sh:18`
file: `../maestro-visual-toolkit/install.sh:41`

### w2
severity: major
blocking: 是,S25 寫明 lumos 自己的檔不因「沒涵蓋」擋,照〈做法〉的兩張既有清單實作達不到。
引句:「lumos 裝進專案的檔(既有的發放清單)」
1. lumos 在消費專案會寫下面這些檔,它們不在簿記清單也不在發放清單,第一段不是點開頭,也不是 `.md`:
   - `governance/.gitignore`(init 與 update 補的)
   - `docs/.gitignore`(同上)
   - `governance/spec-decisions/*.json`(規格決定清單,程式註解寫進版控、跟功能一起提交)
   - `governance/rel-cascade/*.jsonl`(連鎖判定帳本,可追蹤)
   - `governance/residual-index.json`
2. 情況甲:接入時照第 5 步把根層項目分類,當時專案還沒有 `governance/`。之後高風險計劃產出 `governance/spec-decisions/`,那次推送被 iOS 這一條擋下,叫人把工具自己的資料夾寫進設定。
3. 情況乙:接入者認為 lumos 的檔會自動跳過(〈推送前〉就是這樣寫),沒把 `governance`、`docs` 列進 `non_app_dirs`。下一次 `lumos update` 補忽略檔,推送就被擋。
4. S25 的預期值列只測 `docs/.ledger/` 和 `scripts/lumos`,這兩個本來就在清單上。測試會綠,條款在上述路徑上不成立。
5. Android 那一條只認 Gradle 模組與建置檔,所以這些路徑以前從沒出過事。
6. 修法要二選一:把這幾個路徑明列進跳過清單並加進預期值表;或把條款改窄,並在第一次接入寫明 `governance`、`docs` 一定要列。
file: `scripts/lumos:53264`
file: `scripts/lumos:46324`
file: `scripts/lumos:46336`
file: `scripts/lumos:22080`
file: `scripts/lumos:43403`
file: `scripts/lumos:39497`

### w3
severity: minor
blocking: 否,只影響 iOS 專案看到的字,不影響擋或放。
引句:「推送掛鉤最後那段逃生路、開場掛鉤、體檢段標題、擋下種類的名稱、指令說明與指令索引。」
1. 體檢只列了段標題。同一段的提醒內文另有一句寫死的 `Android 端到端驗收有 AI 放行還沒人看過(提醒,不擋):`。它不在〈範圍〉第 1 點,也不在〈推送前〉最後一條列舉的幾處,iOS 專案跑 `lumos doctor` 照樣看到 Android。
2. 站錯資料夾的擋下訊息,預設字樣是 `實機驗收的設定、素材(.maestro)與紀錄`。`judge`、`waive`、`history` 都走它,清單沒列到。iOS 專案從子資料夾跑這三個指令會看到「實機」,跟 S26 衝突。
file: `scripts/lumos:5643`
file: `scripts/lumos:64214`

### w4
severity: minor
blocking: 否,只在少見的寫法或舊分支上多擋一次,有環境變數或合主線可解。
引句:「這個提交的 `platform` 跟分岔點不同就擋」
1. 「沒有就當 `android`」只寫在判定那一節。推送前這一條沒寫。既有 Android 專案補上 `platform: android`,照字面比是「沒有」對 `android`,會被說換了平台。
2. 分岔點沒有 `e2e` 段、這個提交有 iOS 段(主線已先接入,舊分支自己也加了同一份)時,分岔點的平台算什麼沒寫。
3. 下一句「主線已經換了平台就叫人先合主線」沒有附條件,只改文件的舊分支也會被擋。既有判定刻意不要求這種分支。這要在條款或預期值表寫明是故意的。
file: `scripts/lumos:65063`

### w5
severity: minor
blocking: 否,漏改一處說明,不影響判定。
引句:「裡三處叫人跑 Android 腳本的地方補上 iOS 那支」
1. 實際有四處:`SKILL.md` 第 96 行、`reference.md` 第 1247 行與第 1314 行、`commands/04-自檢與健康.md` 第 26 行。
2. 照「三處」做完收工,會剩一處只教人跑 Android 腳本。
file: `skills/lumos-project-notes/SKILL.md:96`
file: `skills/lumos-project-notes/reference.md:1247`
file: `skills/lumos-project-notes/reference.md:1314`
file: `skills/lumos-project-notes/commands/04-自檢與健康.md:26`

### w6
severity: minor
blocking: 否,只是擋下訊息要講什麼沒定清楚。
引句:「出現 `package`、`apk`、`adb_serial` 時應說 iOS 改用哪個鍵」
1. `adb_serial` 在 iOS 沒有對應的鍵。指定哪一台靠環境變數 `LUMOS_E2E_SIMULATOR`(UDID),`simulator` 收的是名字,不收序號。實作的人照條款寫,會叫人把 UDID 填進 `simulator`,然後挑不到機器。
2. 預期值表在這句只有 `apk` 一列,`package`、`adb_serial` 兩個分支沒寫預期。

### 逐節核對
- 白話、名詞、需求原話:已讀,無 finding。
- 實測:已讀,無 finding。模擬器上的數字我沒有重跑。
- PRIOR-ART、RETIRE-IF:已讀,無 finding。引用的幾篇筆記檔案都在,自動開關撤案屬實。
- 範圍:見 w3。
- 做法/設定:見 w6。
- 做法/執行腳本:S12 列的函式名在 Android 腳本裡都存在;工具包的 iOS 版認 `MAESTRO_UDID`,`DEVELOPER_DIR` 固定值屬實。無其他 finding。
- 做法/判定與紀錄:舊版 lumos 讀到 iOS 設定會因缺 `package`/`apk` 被說不合格,屬實。無 finding。
- 做法/推送前:見 w2、w4。
- 做法/筆記落點:見 w5。
- 第一次接入:見 w1。
- 不做、舊否決比對:已讀,無 finding。
- 驗收條款與預期值表:S25 見 w2,S3 見 w6,S23 見 w4。S1 到 S15、S17 到 S26 用假的 `xcrun`、`maestro` 在 Linux 上做得出來;S16 標了人工。我沒有跑任何測試。
- 依據來源、回退、審計修正紀錄:已讀,無 finding。外部網址我沒有打開查。
- 既有測試:`test_016_android_e2e.py` 第 1459 行斷言逃生路的舊字樣,計劃已說要改。第 1446 行與第 1034 行斷言的是 Android 專案的擋下字樣,應保持不變。

### 附帶節點
- `android-e2e-acceptance`:Android 行為靠 S4 守,不破壞。「略過官方保證的測試資料夾」在 iOS 不套用,跟該節點的原則一致。
- `codex-harness`:開場掛鉤那行字樣會改,計劃已列要同步,不破壞。
- `lumos-cli-lifecycle`(合約:重新注入只蓋標記區塊內):本設計不動注入,不影響。
- `design-loop`(處置閘合約):不動處置閘,不影響。
- `lumos-cli-read`(search 預設排除的合約):不動搜尋,不影響。
- `pitfalls-code-loop`:發放清單多一支腳本,分級邏輯不動,不影響。
- `cross-family-audit`:不動審查派工,不影響。
- `探針以工作樹為來源會改到本體`:不動探針,不影響。
- `reversibility-governance-ledger`:沿用既有的放行與記帳事件,不影響帳的格式。
- `check-j-regen-guard`:不動摘要檢查,不影響。
- `取git路徑去尾寫法剩餘不一致`:新增的刪檔與套件邊界查詢沿用 `-z` 讀法就不加重該問題,設計層面不影響。
- `2026-08-22_指令索引與情境探針`:指令索引只改字樣、不增指令,不影響。

### 實務隱患(逐類)
- 併發:模擬器鎖加三份雜湊,工具包另有自己的鎖。無 finding。
- 效能:推送前只看檔名與樹;App 套件夾雜湊三次,量級可接受。無 finding。
- 安全:`build` 與 Android 同一信任層級;名字與識別碼不進 shell。無 finding。
- 相容:舊 lumos 對 iOS 設定會擋,已寫明;明寫 `platform: android` 的情形見 w4。
- 回滾:還原後拿掉 `e2e` 段加一次環境變數可解。無 finding。
- 資料:只寫被忽略的產物與查證紀錄,安裝覆蓋同識別碼 App 已寫明。無 finding。
- 外部呼叫:無,腳本與判定都不連網(專案自己的 `build` 指令除外)。
- 守衛面:誤擋見 w2;漏擋的幾種計劃已自己列出。

最高等級 major;blocking 2 條(w1、w2),其餘 4 條不擋。
