severity: major

這份設計的做法大致照既有寫法。有一處跨層直呼(新的站錯資料夾檢查塞進分派函式),判 major。其餘兩處是 minor 和 ⚠。

**問 1. 分層與依賴方向:有不對齊**
- 掃描這一塊對齊。呼叫端留在原位,簽名與回傳不變,沒有讓掃描去讀平台設定。三個呼叫端是 file: `scripts/lumos:44710`、file: `scripts/lumos:50895`、file: `scripts/lumos:95528`(另一處模組層在 file: `scripts/lumos:95533`)。
- 站錯資料夾的檢查不對齊。鄰居的做法是每個指令函式自己驗前提,例如 file: `scripts/lumos:59044` 的 `_e2e_select_cmd`、file: `scripts/lumos:60561` 的 `_e2e_coverage_cmd`、file: `scripts/lumos:60623` 的 `_e2e_check_cmd`。這些函式都是自己 `Path(root).resolve()`,自己 `_say_block` 後回 2。
- 分派函式的角色也被寫死。file: `scripts/lumos:109077` 的說明寫明 `_android_e2e_dispatch` 只做拆逗號和傳參數,「沒有共用的例外接法」。設計把判定邏輯塞進它的開頭,見 finding 1。

**問 2. 命名與錯誤處理:對齊**
- `_e2e_wrong_root` 沿用 `_e2e_` 前綴。
- git 失敗時回 None、當成判不出、不擋。這跟 file: `scripts/lumos:61114` 的 `_nodehome_git` 慣例一致。
- 訊息走 `_say_block`(file: `scripts/lumos:27181`),離開碼 2。這跟 file: `scripts/lumos:59044`、file: `scripts/lumos:60561` 同形。
- `_android_build_texts` 照舊回字串清單,沒有新的失敗回傳形狀。

**問 3. 第二種做法:有兩處**
- 認建置根的判法沒有另立一套。設定檔名沿用 file: `scripts/lumos:49306` 的 `_GRADLE_SETTINGS_NAMES`,而且判斷一般檔。但是,設計把這個定義說成「這份沿用」,實際只做了其中兩種。file: `scripts/lumos:95604` 的 `_gradle_build_roots` 和筆記 file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:46` 認三種建置根:git 根、設定檔所在資料夾、`buildSrc`。掃描的歸零規則沒有 `buildSrc`,見 finding 2。
- 問 git 根的方式:設計手寫 `_nodehome_git(root, "rev-parse", "--show-toplevel")`。既有的 file: `scripts/lumos:87194` 的 `_lens_repo_root(repo)` 是同一件事,底層同樣是 `_lens_git`,成功回 `Path`,失敗回 None。
  - 另一方面,e2e 這一帶的 git 呼叫全走 `_nodehome_git`。
  - 全專案問根的寫法本來就分岔:file: `scripts/lumos:51508` 的 `_git_toplevel` 說明裡就寫了「不共用 `_lens_repo_root`」。
  - 這是鄰居本身不一致,見 ⚠ 條。
- 走資料夾的部分沒有新做法:沿用 `_os.walk(followlinks=False)`、`_stack_scan_skip`(file: `scripts/lumos:44450`)、不進隱藏資料夾這幾條。

**問 4. 落點:大致合理**
- `Systems/lint-declaration-health`:管 `scripts/lumos`,99 行、9 行 KEY。file: `docs/lumos-toolchain-knowledge/Systems/lint-declaration-health.md:32` 已經收 A1、A2、A3 的提醒,所以掃描的新層數與版本目錄規則放這裡合理。
  - 全 Systems 目錄沒有任何一篇提到 `_android_build_texts`,所以沒有更專屬的家。
  - 這篇沒寫負責範圍,新規則進去之後歸屬更模糊,只供編排者留意。
- `Systems/android-e2e-acceptance`:有 `responsibility`,範圍涵蓋 `macrobench.json` 的 e2e 段與 `android-e2e` 各指令,放子資料夾寫法和站錯資料夾的擋合適。
- `Systems/gradle模組認法`:file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:51` 確有「兩者怎麼對,留給總路線第四批後半那份計劃決定」那一句,改它合適。這篇的 responsibility 寫「不負責拿建置根去擋什麼」,掃描規則留在 lint-declaration-health 是對的。

**不對齊的 finding**

1. 站錯資料夾的判定寫進 `_android_e2e_dispatch` 開頭,跨層直呼:鄰居都是各指令函式自己驗前提,分派函式只拆參數、傳參數。file: `scripts/lumos:60646`、file: `scripts/lumos:109077`、file: `scripts/lumos:59044`
severity: major
   blocking: 是
   引句:「`_android_e2e_dispatch` 一開頭問它;回了資料夾就用 `_say_block` 印」

2. 計劃的名詞段說建置根「這份沿用」既有定義,但掃描歸零只認設定檔所在的資料夾,漏了既有定義的第三種 `buildSrc`(file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:46`、file: `scripts/lumos:95604`)。工具裡等於有兩份「建置根」,一份從提交樹推、一份在檔案系統上推,而且內容不同。
severity: minor
   blocking: 否
   引句:「一個資料夾直接放著設定檔(檔名在 `_GRADLE_SETTINGS_NAMES`,而且是一般檔)時,它「離最近的建置根」歸零」

⚠ 交編排者:`_e2e_wrong_root` 手寫問 git 根。既有的 `_lens_repo_root`(file: `scripts/lumos:87194`)已經是同功能,但 e2e 一帶全走 `_nodehome_git`,專案裡問根的寫法也本來就分岔(file: `scripts/lumos:51508`)。鄰居本身不一致,不硬判。
引句:「git 呼叫走既有的 `_nodehome_git`(失敗回 None,當成判不出、不擋)」

不對齊共 2 條,其中 major 1 條

我沒有建立臨時目錄,所以沒有東西要刪。
