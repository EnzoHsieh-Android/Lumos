severity: minor

整體判斷:逐 hunk 走過 `_gradle_layout_fs`、init 骨架(單平台、多平台、子資料夾、多個 Gradle 專案)、S23 四種漏寫和重構提交,找不到會做出錯行為的 major 以上問題。以下 3 條 minor 都有重現。

### F1 剛 init 完的「偵測不到技術棧」空白骨架,健檢 S23 會誤報「宣告不成立」
severity: minor
blocking: 否
依據: rule:Projects/初始化列出模組與多模組設定寫法_計劃#S5
引句:「    return (plats is None or (isinstance(plats, dict) and not plats)) and cfg.get("test_profile") is None」
- 輸入:專案只有 `README.md`,`lumos init` 產出空白骨架(`blank` 分支,`"test_profile": ""`、`"symbol_profile": ""`)。
- 路徑:`_platform_decl_cfg` 因 `"" not in TEST_PROFILES` 回 None。`_platform_decl_unset` 只認 `test_profile` 是 None,`""` 不算。於是 `_doctor_android_setup_load` 走到「宣告不成立」那一行。
- 實跑 `_doctor_android_setup_lines`,回的是 `['設定檔的測試平台宣告不成立(最外層不是物件,或 profile 名字不認得),這段沒查']`。
- 壞處:規格〈預期值表〉S5 與函式說明都說「沒宣告測試平台的設定不是寫錯、段不適用」。非 Android 專案(Go、Rust 等)init 後留著空白欄位,每次 `lumos doctor` 都多印一則軟提醒。「profile 名字不認得」這句話對空字串也不準。
- 不計入問題數,所以只是雜訊。
- 測試缺口:`t_doctor_android_setup` 只測了 `{}` 與只有 `symbol_profile` 的設定,沒測空白骨架。

### F2 `_platform_decl_unset` 的「`platforms` 是空物件」與「`test_profile` 是 null」兩個分支沒有測試守著
severity: minor
blocking: 否
依據: rule:Projects/初始化列出模組與多模組設定寫法_計劃#S5
引句:「    return (plats is None or (isinstance(plats, dict) and not plats)) and cfg.get("test_profile") is None」
- 改壞:把這行改成 `return plats is None and cfg.get("test_profile") is None`。我複製到暫存目錄改,再跑 `-k t_doctor_android_setup`。
- 結果:測試跑到 S5 `b` 那幾列才因我另一處改動而紅,在這之前的「不適用」各列全綠,沒有一列因這處改壞而紅。
- 直接呼叫確認:原版 `{"platforms": {}}` 和 `{"test_profile": null}` 都回 None(不適用)。改壞後 `{"platforms": {}}` 會變成「宣告不成立」。
- 測試只涵蓋 `{}` 與 `{"symbol_profile":"x"}`,這兩種設定都沒寫 `platforms`,走的是 `plats is None` 那半。
- 被保護的行為是「沒宣告就不叫寫錯」,覆蓋面不足,講得出的改壞只有這一條。

### F3 `_doctor_android_gradlew_line` 的註解與實際行為不符:單平台載入的平台根不是解析過的絕對路徑
severity: minor
blocking: 否
依據: file: `scripts/lumos` 的 `_doctor_android_gradlew_line`(patch 第 66 行)
引句:「    try:   # 載入結果裡的平台根是解析過的絕對路徑:相對路徑對解析過的 repo 根算;指到 repo 外就照絕對路徑講、候選不接前綴」
- 輸入:repo 路徑含符號連結(例如 macOS 的 `/tmp/...`),單平台設定 `{"test_profile":"kotlin-junit","test":{"run_cmd":"./gradlew test"}}`,根沒有 gradlew、`android/settings.gradle` 存在。
- 實跑:輸出「平台根 /tmp/…/seat-xxx 底下沒有 gradlew」,印的是未解析的絕對路徑,不是 `.`。
- 原因:單平台的 `pentry["root"]` 沒被 resolve。而 `Path(repo_root).resolve()` 會解析,兩邊對不上就丟 `ValueError`,落到 `rel = None`。
- 我把 `except ValueError` 改成別的例外再跑 `t_doctor_android_setup`,測試在 `S5 b 單平台` 那列就丟 `ValueError`,所以這個接法有被測到。
- 影響只是訊息顯示成絕對路徑,候選前綴恰好不受影響(單平台前綴本來就是空的)。註解的前提不成立,應改寫。

### 其餘已逐項檢查、判定無問題(摘要)
- **`_gradle_layout_fs` 邊界**:
  - 深度 6/7、剛好 200 或 201 個模組、buildSrc、點開頭資料夾、符號連結都沒錯。
  - `tops` 與 `_gradle_nearest_root` 的 `parent + "/x"` 技巧對多層巢狀成立。
  - 我另外量過走訪成本:9000 個資料夾 0.37 秒。3000 個建置根的 `tops` 是 O(roots²),2.2 秒;這種規模不實際,不標。
- **init 骨架**:
  - 單平台、多平台、子資料夾、多個 Gradle 專案產出的 JSON 都合法,`load_platforms` 載入不讀底線開頭的鍵(S4 覆蓋)。
  - 資料夾名尾端有空白(`android `)能寫能讀。
  - 已有設定檔直接 return,冪等。
  - 壞位元組(代理字元)的名字會被 `_kill_esc` 與 `_e2e_relpath_err` 擋下,不會讓寫檔失敗。
- **S23 四種漏寫**:行的順序與條件跟預期值表 S5 各列一致,包括 b 成立時不判 c、表有錯時不判 c、`run_cmd` 不是字串時只剩 a 的表那半。S23 排在 S22 之後、S8 之前,例外有接。
- **重構提交**:拿 `HEAD~1` 對 `HEAD` 逐段比對,七支拆出的函式行為與拆前一致。`print("\n".join(...))` 與逐行 `print` 輸出相同;`_init_module_skeleton` 沒掃過時回 `(0, "", "")`,對應原本的 `if groot:`。
- **圖譜鏡頭**:派工沒附固定席節點(鏡頭計算超時)。這份 diff 不碰載入規則(`load_platforms`)與模組指令表的檢查,只共用 `_module_cmds_key_issue` 與 `_e2e_relpath_err`,沒改它們的行為,判不影響。
- **角色鏡頭**:沒附卡,略過。
- 已照派工詞刪掉臨時目錄。

總結:全份最高 minor
