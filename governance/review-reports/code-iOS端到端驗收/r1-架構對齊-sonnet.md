severity: minor

## 1. 分層與依賴方向:對齊

- 主程式新碼都留在 `_e2e_` / `_cl_say_e2e_` 這一區。平台分流集中在 `_e2e_cfg_err`、`_e2e_gate_uncovered` 和 `_e2e_gate_fps`,由 `_e2e_gate_body` / `_e2e_gate_evaluate` 呼叫。
- git 存取走既有的 `_nodehome_git`、`_ls_tree_items`(`scripts/lumos:63988`)。模組歸屬直接用 `_gradle_module_of`(`scripts/lumos:107717`,說明寫明 Swift 套件也用這支)。
- `ios-e2e-run.sh` 跟 `android-e2e-run.sh` 同一層:只碰裝置、寫 steps.json,判定透過子程序叫 `lumos android-e2e judge`。沒有跨層直呼。
- 掛鉤(`lumos-entry-hook.py`、`pre-push`)只改字串。

## 2. 命名與錯誤處理:大致對齊

- `_e2e_ios_*`、`_e2e_gate_uncovered_ios(_block)` 對得上鄰居的 `_e2e_gate_uncovered_block`。
- 設定錯誤回字串或 None;閘用 `_e2e_gate_block` 加 `gate_code` / `gate_classes`;腳本用 `die` 印「擋下:」。
- 不一致的地方是下面第 2 條。

## 3. 第二種做法:沒有達到 major 的

有兩處同一件事寫了第二份(第 1、3 條),一處另立判準(第 4 條)。執行腳本照抄 Android 的共用函式是既定做法,不列。

### 1. 模組免除判準抄了第二份
severity: minor
blocking: no

`_e2e_ios_exempt` 把「`non_app_dirs` 一項只管到下一個模組為止」那行判式,從 `_e2e_uncovered_modules` 抄成另一份,只差 `m is None` 的處理。說明寫「規則同」,但沒有抽成共用判式,改一邊另一邊不會跟。原函式只回每個模組的第一支檔,iOS 不能整支重用,能共用的是那一行判式。⚠ 這是同一個做法抄兩份,不是另一種做法,所以不判 major。

引句:「return any(d in non and (m is None or _e2e_under(d, m)) for d in _e2e_prefixes(f, E2E_PATH_DEPTH_MAX))」
file: `scripts/lumos:65375`
依據: file: `scripts/lumos:65215`

### 2. 寫不進清單的出口文字沒照既有的單一常數
severity: minor
blocking: no

Android 那邊把這句出口收成 `_E2E_UNLISTABLE_FIX`,註解寫明原因句與「接下來」印同一句。iOS 在 `_e2e_gate_uncovered_ios_block` 和 `_cl_say_e2e_uncovered_ios` 各手寫一份「先改檔名或搬位置再推」,沒有 iOS 版常數。

引句:「parts.insert(0, f"有幾個的檔名或路徑設定不收(或收了也比不到)、兩張清單都寫不進去,先改檔名或搬位置再推:{_e2e_shown(bad, '個')}")」
file: `scripts/lumos:65448`
依據: file: `scripts/lumos:65304`

### 3. 產物資料夾路徑有 helper 卻另行手拼
severity: minor
blocking: no

這次新增了 `_e2e_history_rel(platform)` 決定平台的產物資料夾,但同一支 `_e2e_history_append` 裡的 `evidence` 欄另外手拼 `ios` / `android`。兩者的平台來源也不同:`evidence` 看 steps.json,總表位置看工作目錄設定。`_e2e_judge_cmd` 的錯誤訊息又拼了第三次。

引句:「"evidence": str(Path(".lumos") / "artifacts" / ("ios" if steps.get("platform") == "ios" else "android") / str(rid))}」
file: `scripts/lumos:64867`
依據: file: `scripts/lumos:63474`

### 4. Swift 測試資料夾另立一條判準
severity: minor
blocking: no

主程式已有 Swift 測試資料夾的判法 `_SW_TEST_DIR_RE` / `_sw_choice_test_name`(收 `Tests` 結尾,也收 TestKit、TestSupport 這類)。`_e2e_ios_tests_hint` 另寫 `x.endswith("Tests")`。⚠ 計劃的條款 S5 明寫「名字以 `Tests` 結尾」,而且這裡只是提醒、不擋,所以可能是刻意收窄;但我在計劃裡搜 `_SW_TEST_DIR` 沒有搜到為什麼不用既有判法。

引句:「i = next((i for i, x in enumerate(segs) if x.endswith("Tests")), None)」
file: `scripts/lumos:63680`
依據: file: `scripts/lumos:110134`

## tension 查核(infra-path):四欄都沒查到假的

- **既有寫法:** `scripts/templates/android-e2e-run.sh:383` 是 `sha256_file`,確實只雜湊單一檔。
- **隱患:** 成立。iOS 的 App 是資料夾,裡面可以有符號連結。
- **建議:** 可行,`bundle_sha` 就是這樣做。
- **選擇與實作:** `chosen: suggested` 跟實際一致。走訪不跟連結,連結只把 `readlink` 的字串記進雜湊,指到資料夾的連結也收。佐證測試在 `scripts/lumos_tests/test_ios_e2e.py:383`,裡面有連結指向改變、資料夾連結這兩類斷言。我只讀了測試,沒有跑。

不對齊共 4 條,其中 major 0 條。
