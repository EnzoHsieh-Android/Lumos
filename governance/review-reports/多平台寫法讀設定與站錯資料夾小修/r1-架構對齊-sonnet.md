severity: minor

**Q1 分層與依賴方向:對齊,沒有跨層直呼。**
- 修正關卡那處(範圍 1)走 `load_platforms`、各平台根各自 `_walk_test_files`,測試路徑換成相對被核對的樹。同一支檔裡已有鄰居這樣做:file: `scripts/lumos:29426` 的 `load_platforms(tree)` 加 `_platform_test_index(tree)`,再逐平台算 `proot.relative_to(tree)`。`_fix_changed_tests` 自己(file: `scripts/lumos:29135`)保留原本的 `try/except Exception` 包法也和鄰居一致。
- 鏡頭備援那處(範圍 1)走 `load_platforms(root, cfg=cfg_json)`。`load_platforms` 本來就有 `cfg=` 參數(file: `scripts/lumos:7422`),並且已有人這樣用(file: `scripts/lumos:32741`),所以「只讀起點版本設定」的做法對得上。
- macrobench 呼叫 `_e2e_wrong_root_blocked` 看起來像下層呼叫上層,其實先例已經有:file: `scripts/lumos:57017`(`_macrobench_config` 呼叫 `_e2e_cfg_err`)和 file: `scripts/lumos:57869`(呼叫 `_e2e_thresholds_err`)。反方向的 `_e2e_worktree_e2e` 也呼叫 `_macrobench_config`(file: `scripts/lumos:59497`)。macrobench 和 e2e 在這支檔裡本來就互相呼叫,不算新增跨層。
- code-loop 用 `_git_toplevel` 取根,同 `_git_toplevel` 說明列出的呼叫端(file: `scripts/lumos:51620`、`scripts/lumos:85880`、`scripts/lumos:86003`)。它回傳「已經是根就回 repo_root 本身(路徑寫法不變)」,所以直接拿回傳值跟 `Path(repo_root)` 比就行,不必另外 resolve。

**Q2 命名與錯誤處理:大致對齊,有兩處小不一致。**
- 回傳碼 2 加「擋下:」前綴對齊。`_say_block` 是 file: `scripts/lumos:27365`,`_e2e_wrong_root_blocked` 的印法是 file: `scripts/lumos:59523`。
- `cmd_code_loop` 開頭自己的擋下(file: `scripts/lumos:106252`、`scripts/lumos:106256`)都是直接 `print(f"擋下:…", file=sys.stderr)`,不是 `_say_block`。這個函式外面的 `_say_block` 少一道 `_out_clean`。新增的 `--repo` 子資料夾擋下要印 `--repo` 來的路徑(外來文字),照 `_say_block` 的說明該過 `_out_clean`。設計沒寫用哪一種,留給實作選,但選 `_say_block` 才有消毒。
- 訊息措辭:範圍 2 要求 macrobench 直接叫 `_e2e_wrong_root_blocked`,「跟實機驗收同一句」。那句寫死「實機驗收的設定、素材(.maestro)與紀錄都以 git 根為準」(file: `scripts/lumos:59527`)。macrobench 的基準與門檻模式(`_macrobench_mode`,file: `scripts/lumos:57872`)跟實機驗收、`.maestro` 無關,所以那句在這裡措辭對不上。macrobench 自己的擋下訊息都只講 macrobench.json 與門檻檔(file: `scripts/lumos:57398`)。
  - 這是命名與訊息層的不一致,結構上對。
  - 建議把「實機驗收…」那一段抽成參數,或 macrobench 路徑改用中性措辭。
  - 判不準它算不算「同一句」的實際要求,⚠ 交編排者。

引句:「直接叫 `_e2e_wrong_root_blocked`,跟實機驗收同一句」
severity: minor
blocking: 否

**Q3 第二種做法:沒有,兩支並用不算第二種。**
- `_git_toplevel` 的說明寫「取 repo 根的唯一一支」,同時明寫不跟 `_lens_repo_root` 共用(file: `scripts/lumos:51969`;`_lens_repo_root` 在 file: `scripts/lumos:87701`)。先例顯示「問題不同就不併」是這個專案接受的做法。
- code-loop 的問題是「這個資料夾是不是 repo 最上層」,沒有設定檔可比。macrobench 的問題是「這裡沒有 macrobench.json、git 根有」,要比同一份檔。`_e2e_wrong_root` 本身就是第二種問法(file: `scripts/lumos:59505`),它自己直接叫 `_nodehome_git(... "--show-toplevel")`,沒走 `_git_toplevel`。設計沒有新寫任何取根或站錯判法,兩邊各借既有的一支,所以沒有引入第二種做法。
- 走訪多平台沿用 `load_platforms`,沒有新平台迴圈。`doctor` 那處(file: `scripts/lumos:44803`)是 `if multiplatform` 分支加 `load_test_profile` 的舊寫法,那正是本計劃要避開的分支,設計選單一規則是對的。

**Q4 落點:大致合理,漏一篇。**
- 代碼審修正關卡與派工鏡頭:`about_code` 都是 `scripts/lumos`,各有負責範圍,對應範圍 1 兩處,合理。
- pitfalls-code-loop:`cmd_code_loop` 的 `--repo` 歸這篇,而且它已經提到 `_git_toplevel`。這篇沒寫負責範圍(`about_code` 是 `scripts/lumos`),但落點本身沒問題。
- macrobenchmark-adapter:負責 `lumos macrobench`,合理。
- 漏列 `Systems/android-e2e-acceptance`。`_e2e_wrong_root` 的規則與「六個子指令」的字樣寫在它裡面(file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:102` 與 `:124`)。這次那支判法多了第七個呼叫端(macrobench),那篇會變成過期描述。建議把它加進 `lands_in`,或至少在它那兩行加一句「macrobench 也借用」的指向。`Systems/test-profile-multiplatform` 是 `load_platforms` 的家,只計劃連結、不在 `lands_in`;它的呼叫端清單(例如 file: `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:154`)若要點名兩處新呼叫端,也屬於同一類漏項。後者我判不準必不必列,⚠ 交編排者。

引句:「實機驗收的六個子指令已經會擋」
severity: minor
blocking: 否

總結:不對齊共 2 條,其中 major 0 條
