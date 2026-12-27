severity: major

## F1 建置指令帶管線時,編不過的提交會記成通過(驗到上一次建出的舊 App)

severity: major
blocking: yes

- **輸入**:`build` 寫成帶管線的指令,例如 `xcodebuild … build | xcbeautify`(或 `| xcpretty`、`| tee`),這在 iOS 很常見。
- **路徑**:`install()` 用 `sh -c` 跑建置,沒有 pipefail,回傳碼是管線最後一段的 0。`app` 路徑上還留著上一次建出的 `.app`,腳本建置前不清、建完也不看它是不是這次產生的。
- **結果**:識別碼相同,三份雜湊彼此一致,流程在舊 App 上通過,寫出這一版「通過」的查證紀錄,推送放行。
- **同一根因的另一種情況**:`build` 改了組態或 `-derivedDataPath`,但 `app` 還指著舊產物。建置回 0,照樣驗舊的。
- **範圍**:Android 腳本的 `apk` 也是同樣寫法,這是照抄來的洞。使用說明與計劃都沒有提到管線或舊產物。
- **修法方向**:建置前移走 `app` 指的套件夾(限被 git 忽略的路徑),或用 `bash -o pipefail -c`,並在說明寫明。

引句:「if st.step("build", ["sh", "-c", e2e["build"]]) != 0:」
file: `scripts/templates/ios-e2e-run.sh:469`

依據: repro: 臨時 git 專案加假的 xcrun、maestro;`build` 設 `sh build.sh 2>&1 | cat`,`build.sh` 遇到原始碼含 `BROKEN` 就 `exit 65`。先跑一次好的版本,再提交壞的版本跑第二次。
```
good rc 0
broken-source rc 0 ['iOS 端到端驗收:通過', '  ✓ UI 流程 .maestro/login.yaml']
error: compile failed | installed: v1
```
另一次把 `build` 改成把產物寫到別的資料夾:
```
second rc 0 iOS 端到端驗收:通過
installed binary: v1 | source: v2 BROKEN
```

## F2 開跑前被中斷時丟出堆疊、回 1,不是約定的 2

severity: minor
blocking: no

- **輸入**:在 `load_config`、`select`、`preflight` 期間(Maestro 版本檢查、`maestro test --help`、simctl)送 TERM 或 Ctrl-C。
- **路徑**:訊號處理器在 `main()` 開頭就裝好,但 `try/except (Terminated, KeyboardInterrupt)` 要到拿鎖之後才有。
- **結果**:TERM 印出 Python 堆疊、回 1。檔頭寫 1 是「寫了紀錄但沒通過」,實際上什麼都沒寫。Ctrl-C 同樣印堆疊。
- **範圍**:子程序有被 `run()` 收掉。Android 腳本同樣如此。

引句:「signal.signal(s, on_term)」
file: `scripts/templates/ios-e2e-run.sh:529`

依據: repro: 假 maestro 設成 `sleep 30`,跑腳本後分別送訊號。
```
signal 15 rc 1 tail: [... 'File "<stdin>", line 65, in on_term', 'Terminated']
signal 2 rc -2 tail: [... 'File "<stdin>", line 70, in on_int', 'KeyboardInterrupt']
```

## F3 截圖工具包呼叫的是 PATH 上的 `maestro`,不是 `MAESTRO=` 指定的那支

severity: minor
blocking: no

- **輸入**:PATH 上沒有 `maestro` 或版本是舊的,使用者照擋下訊息設 `MAESTRO=/某處/maestro`。
- **結果**:版本檢查與操作流程用指定的那支。`visual-check.sh` 直接打 `maestro --device …`,且只收到 `MAESTRO_UDID`、`DEVELOPER_DIR`、`THRESHOLD`,所以截圖用另一支或找不到,結果記成截圖沒過。不會假通過。
- **查證限制**:這條是讀 `~/harness/maestro-visual-toolkit/lib/visual-check.sh` 得出的,未實跑。

引句:「st.step("visual", ["sh", ".maestro/visual-check.sh", v, os.path.join(rd, "visual", v)], name=v, env=env)」
file: `scripts/templates/ios-e2e-run.sh:512`

依據: file: `scripts/templates/ios-e2e-run.sh:342`

## F4 ⚠ 流程檔的 `appId` 跟 `bundle_id` 不同時,會驗到模擬器上的另一個 App

severity: minor
blocking: no

- **輸入**:模擬器上同時裝著 `com.x.app`(舊版)與 `com.x.app.dev`。`bundle_id` 是後者,某支流程寫 `appId: com.x.app`。
- **結果**:腳本只核對建出的 `.app` 識別碼,不看流程檔。流程啟動舊 App 並通過,雜湊比的卻是新 App,紀錄是通過。
- **查證限制**:未用真的 Maestro 重現。Android 腳本同樣不核對。

引句:「got = bundle_id_of(app)」
file: `scripts/templates/ios-e2e-run.sh:476`

依據: file: `scripts/templates/ios-e2e-run.sh:476`

## F5 使用說明寫「情境裡只能列 flows 與 visual」,跟同一句要求的驗收句與單向門矛盾

severity: minor
blocking: no

- **程式實際收的鍵**:`_e2e_case_err` 也收 `accept`、`accept_review`、`one_way`。
- **會出的錯**:同一句前半要人「寫驗收句、宣告單向門」,照後半字面做就不寫這三個鍵。新情境之後在推送時會被「要先寫驗收句」「要宣告單向門」擋下。
- **建議**:改成「要跑的清單只能列 `flows` 與 `visual`」。

引句:「情境裡只能列 `flows` 與 `visual`。」
file: `skills/lumos-android-evidence/ios-e2e.md:28`

依據: file: `scripts/lumos:63723`

## F6 自檢手冊新增的 iOS 那一列只有兩欄,表頭是四欄

severity: minor
blocking: no

表頭是「情境 | 指令 | 結果怎麼讀 | 不用它會怎樣」。iOS 列缺後兩欄,讀者看不到回傳碼怎麼讀,也看不到推送前會擋。Android 那一列四欄齊全。

引句:「| 「iOS 改了畫面或功能,推之前在模擬器上驗過了嗎?」 |」
file: `skills/lumos-project-notes/commands/04-自檢與健康.md:27`

依據: file: `skills/lumos-project-notes/commands/04-自檢與健康.md:5`

## F7 「第一次接入」缺兩個取得步驟

severity: minor
blocking: no

- **執行腳本**:第 7 步直接跑 `sh scripts/templates/ios-e2e-run.sh`,整頁沒說要先 `lumos update` 把它裝進專案。沒更新過的專案會找不到檔。
- **截圖工具包**:第 4 步直接用 `~/harness/maestro-visual-toolkit/`,沒給來源。工具包自己的 README 寫的安裝位置是 `~/maestro-visual-toolkit`,照它裝的機器會撞「找不到檔」。

引句:「~/harness/maestro-visual-toolkit/install.sh --platform ios --device <UDID> --app-id com.example.app」
file: `skills/lumos-android-evidence/ios-e2e.md:87`

依據: file: `skills/lumos-android-evidence/ios-e2e.md:103`

## 固定席與筆記判定

這次派工沒有附固定席節點,以下是 diff 動到的筆記:

- **`Systems/ios-e2e-acceptance`**:「識別碼不同或找不到建出的 App 就不跑流程」成立。但它要擋的「驗到舊 App」在 F1 這條路上沒擋住。挑機順序、截圖帶 `DEVELOPER_DIR` 與程式相符。共用函式相同那條我沒有跑測試確認。
- **`Systems/android-e2e-acceptance`**:本席範圍內,Android 腳本只多一段「`platform: ios` 就擋」,沒寫 `platform` 的專案行為不變。判定邏輯由主程式席審。
- **`Systems/codex-harness` 與開場掛鉤、推送掛鉤**:只改字樣,不影響行為。
- **技能與手冊**:問題見 F5 到 F7。使用說明的 JSON 範例我照它的版面建了臨時專案,`lumos macrobench --check-config` 回 0。

## 表態查核

- **infra-shared**:屬實。產物在各工作樹裡,模擬器鎖照 UDID 共用,第二個會被擋。
- **infra-timeout**:大致屬實。「都經過同一支 `run`」不精確,`judge()` 直接用 `subprocess.run`,但有 600 秒逾時。
- **infra-signal**:只有拿鎖之後屬實。開跑前那段不會轉成收尾,見 F2。
- **infra-pid**:屬實。只對自己起的程序群組送訊號,鎖裡的編號只用來探活。
- **infra-path**(記為 tension):雜湊不跟著連結走、只記指向字串,程式照做。
- **infra-portable**:就腳本本體屬實。沒有在 Linux 實跑。

我沒有跑 repo 的任何測試,也沒有開模擬器或 xcodebuild。重現都用臨時目錄裡的假工具,做完已刪掉自己那一層。

總結:最高嚴重度為 major(F1,一條),其餘六條為 minor。
