severity: minor

(席 A,架構對齊。「鎖」`.warming` 檔實際不存在,沒有要處理的鎖。以下為靜態對照加上在複本跑 `-k skip_dirs` 與 `-k choice_skip_setting`,結果 31 與 3 支全綠。複本已刪。)

## A1 `_choice_skip_dirs_at` 照抄 `_arch_targets_at` 的後半段,只換了鍵名
severity: minor
blocking: 否,結構對(同一種讀法複製一份),不是第二種做法。
引句:「    raw = _lens_git(root, "show", f"{ref}:.lumos/config.json", binary=True)」
1. 新碼的 `if state == "ok"` 到 `_choice_skip_dirs_config(None, unreadable=True)`,逐行對應鄰居。
2. 鄰居是 `scripts/lumos:66220-66236` 的 `_arch_targets_at`。兩者差在鍵名字串 `b"skip_dirs"` 與 `b"arch_targets"`、警告常數、解析函式。
3. `_lumos_config_at_ref`(`scripts/lumos:66159`)的說明寫過,「先讀、再 cat-file 分辨」就是為了不在各處內嵌而合併的。
4. 這個「原文有提到鍵才警告」的尾段現在有兩份,以後再加一個設定鍵又會有第三份。
5. 歸因:有證據的原有漏查。這是新增碼,不是修補造成,修前版本沒有這段。

## A2 `_choice_skip_dirs_in_worktree` 用工作目錄原文決定要不要印警告,是新的做法
severity: minor
blocking: 否,只影響要不要多印一句,不影響哪些檔被略過。
引句:「        return b"skip_dirs" in (Path(root) / ".lumos" / "config.json").read_bytes()」
1. 鄰居在「讀不到可信版本」時有兩種做法。
   - 目標架構是無條件附說明:`scripts/lumos:67669` 的 `[_at_note] if _at_note else []`。
   - 角色鏡頭是無條件併進 warnings:`scripts/lumos:41860` 一帶。
2. 「只在原文提到鍵才警告」這個條件,鄰居只用在「可信版本那一份」讀不懂的情況:`scripts/lumos:66233`。
3. 這份 diff 改成看「被審分支的工作目錄」原文。同樣是被審分支可控的輸入,多了一條判法,而且是讀工作目錄,不是可信版本。
4. 這是作者為了「沒用這功能的專案不出聲」刻意做的(代碼審 r1)。目標架構那邊的鄰居沒有同樣的靜音需求,所以我判不準,標 ⚠ 交編排者:要不要統一成鄰居的無條件附說明。
5. 修補差異裡這個函式是新引入的。修前,`_trusted_decl_ref` 沒有 no-mainline 說明這條路。

## A3 `_choice_changed` 裡直接印警告到標準錯誤,鄰居是回傳警告、由命令層印
severity: minor
blocking: 否
引句:「        print(f"提醒:{w}", file=sys.stderr)」
1. 鄰居的做法是讀取函式回 `(值, warnings)`,命令層再印,例如 `_arch_targets_at` 回警告,呼叫端在 `scripts/lumos:67660` 印。
2. `_choice_changed` 原本是純讀取函式(只 raise `_KtSitUnverifiable`)。現在它自己印標準錯誤。
3. `_choice_changed_cached`(`scripts/lumos:79614`)的快取只擋住推送前那一路重複。
4. 其他呼叫路徑,如 `choice-points`、`choice-kill`、`choice-layer`(約 `81520`)、`situation-rule` 各自帶 `cache=None`,每次呼叫都會重複印警告。目前每條路徑只呼叫一次,所以不會重複。
5. 推送前那行 `scripts/lumos:82380` 同理,寫在 `_choice_requirement` 裡直接印標準錯誤。
6. 這一行是 stderr。同一函式族(`scripts/lumos:82606`)的 `[spec-gate 推送前]` 行多半印標準輸出。

## A4 `_skd_orphan` 內部另寫一個 `g` 跑 git,不用同一段新增碼裡的 `_skd_git`
severity: minor
blocking: 否
引句:「+    def g(*a):」
1. 專案測試慣例是每組一個 `_xx_git`(`_nh_git`、`_kr_git`、`_fc_git`、`_cpc_git`、`_ckcc_git` 等),所以新增 `_skd_git` 符合慣例。
2. 但同一份 diff 的 `_skd_orphan` 沒用它,另外內嵌一個 `g`。
3. `t_choice_kill_only_multi` 一帶(約新增檔第 279、283 行)也直接 `subprocess.run(["git", ...])`。
4. 同一份 diff 內就有三種跑 git 的寫法。

已讀,無 finding 的部分:
- 路徑比對:`_choice_skip_hit` 用 `_glob_first_match`(`scripts/lumos:65554`),形狀檢查先走 `_config_glob_error`(`scripts/lumos:66123`)與 `_path_special_chars`(`scripts/lumos:57978`),都是既有函式。
- 測試判法:`_choice_is_test` 是重用,沒有自寫一套。
- 說明表:`_TRUSTED_REF_WHY_SKIP` 沿用 `_TRUSTED_REF_WHY_ROLE`(`scripts/lumos:66175`、`66179`)那種「一個鍵一份常數」的做法。
- `--only` 可重複:`action="append", default=None`,與 `choice-layer --redo`(`scripts/lumos:85934`)一致。
- 解析:`_choice_loc_parse` 重用。
- 擋下訊息:走 `_situation_rule_say`(`scripts/lumos:78015`)。
- `_choice_skip_dirs_config` 的回傳形狀、警告「只寫第幾項、不回填專案值」,與 `_arch_targets_config`(`scripts/lumos:66129`)一致。
- 層與依賴方向:新碼都在選擇點區段,往下呼叫共用的設定讀取層,沒有跨層直呼。唯一例外是 A3 的印出位置。

⚠ 判不準:說明表 `_TRUSTED_REF_WHY_SKIP` 放在 `scripts/lumos:78858`(選擇點區段),另兩份放在 `scripts/lumos:66175` 的共用處。鄰居的說明裡有「各一份常數、放在一起」的意圖,但沒有明文規則,所以我不列為不對齊。

不對齊共 4 條,其中 major 0 條。

## 修訂輪三問

**三問回答**
1. 分層與依賴方向:與鄰居一致,見上方「已讀,無 finding」的層與依賴方向那條;唯一例外是 A3 的印出位置。
2. 命名與錯誤處理:命名與回傳形狀都對齊鄰居(`_choice_skip_dirs_at/_config` 對 `_arch_targets_at/_config`)。差異是 A3(印在讀取函式裡)和 A2(警告條件用工作目錄原文)。
3. 第二種做法:沒有 major 等級的第二套做法。設定讀法是複製鄰居(A1)。路徑比對、說明表、測試判法、可重複參數都重用既有做法。

**修訂輪核對**
1. 「主線不叫 main/master 時才印一句原因,其他呼叫端照舊不出聲」。
   - claim:`_trusted_decl_ref` 其他呼叫端行為沒變。
   - input:靜態讀 `scripts/lumos:66209-66217`,以及 `-k skip_dirs` 與 `-k choice_skip_setting` 兩個子集。
   - expected:預設的 `_TRUSTED_REF_WHY` 沒有 no-mainline 鍵,所以 `.get` 回 None,跟修前的 `(None, None)` 相同。
   - 結果:修後三個條件都成立。
     - 靜態讀:`no_mainline_reads_base=True` 的路徑回 `(base, None)`,與修前相同。
     - `-k skip_dirs`:31 支綠。
     - `-k choice_skip_setting`:3 支綠。
   - 修前版本(`ac3c5dd1f`)沒在複本取得對照,**未判定**修前行為;這條只是修後正向成立的證據。
2. 可信版本保護(增量推送、無主線)與形狀邊界(`de[bug]`、`deb?g`、`src/debug`)。
   - claim:這幾個測試修後綠。
   - 證據:同樣 `-k skip_dirs` 的 31 支綠,包含 `t_choice_points_skip_dirs`(48.9 秒)與 `t_choice_skip_dirs_no_mainline_note`(8.0 秒)。
   - 未做:沒有在修前版本跑、沒有翻紅變異。「修復有效」只能說「修後測試綠」,**不能證明修前會紅**,標未判定。
3. 未驗範圍:沒驗 `-k choice_kill_only` 與增量推送在真實 git 下的行為。這份是架構對齊審查,不判功能對錯,那部分留給正確性席。

最嚴重:minor
blocking 條數:0
