severity: minor

我只讀了 diff 和鄰居程式,沒有實跑完整行為。修訂輪的正向證據只有 dir 形狀判定那一道。

## A1 設定讀取尾段是 `_arch_targets_at` 的第三份逐字抄本
severity: minor
blocking: 否(結構對、重用了共用函式,只是尾段重複,沒有出現行為不同的第二套讀法)
引句:「    raw = _lens_git(root, "show", f"{ref}:.lumos/config.json", binary=True)」

1. `_choice_skip_dirs_at`(`scripts/lumos:78918`)重用了 `_trusted_decl_ref`(`scripts/lumos:66209`)和 `_lumos_config_at_ref`(`scripts/lumos:66159`)。
2. 它之後的 ok / git-failed / missing / 再 `git show` 判斷原文是否提到 key 這一段,和 `_arch_targets_at`(`scripts/lumos:66219`)逐行相同,只換了 key 名和警告常數。
3. 鄰居 `_review_roles`(`scripts/lumos:41877`)只用 `unreadable=_state == "unreadable"`,沒有這一段。
4. 專案現在有兩種「讀不懂」判法:review_roles 的簡版,和 arch_targets 加 skip_dirs 的長版,後者已有兩份抄本。
5. 比較合鄰居慣例的做法,是像 `_lumos_config_at_ref` 當年從兩處內嵌收斂出來那樣,抽一支 `(root, ref, key)` 的共用尾段。

## A2 「讀不到可信版本」那句提醒多了一套條件,而且依工作目錄原文決定
severity: minor
blocking: 否(只影響提醒要不要印,不影響判定)
引句:「        return [], [note] if note and _choice_skip_dirs_in_worktree(root) else []」

1. 鄰居的做法有兩種:目標架構是讀不到可信版本就無條件附 note(`scripts/lumos:73328`、`scripts/lumos:67668`),角色鏡頭是 `_review_roles` 的 `if _note: warnings=[*warnings,_note]`。
2. 新碼多了 `_choice_skip_dirs_in_worktree`(`scripts/lumos:78918` 一帶),直接讀工作目錄的 config 原文,找到 `skip_dirs` 才印。這是專案裡原本沒有的另一條控制路徑。
3. 作者的理由(沒用這功能的專案不出聲)成立。但鄰居的 `_arch_targets_at` 對「讀得到但讀不懂」已有「原文提到 key 才警告」的做法,對「讀不到可信版本」的 note 卻沒有類似做法。
4. 這裡有兩種合理做法,專案沒有既有慣例可對,所以標 ⚠ 交編排者:要不要把這條規則下放到共用層。

## A3 `no_mainline_reads_base=False` 和推送前那一道的鄰居用法不同
severity: minor
blocking: 否
引句:「    ref, note = _trusted_decl_ref(root, base, no_mainline_reads_base=False, why_text=_TRUSTED_REF_WHY_SKIP)」

1. 推送前、分級、角色鏡頭用預設 True(沒有主線就讀起點,`scripts/lumos:67668`、`scripts/lumos:41876`);只有派工鏡頭用 False(`scripts/lumos:73326`)。
2. 新碼三處(choice-points、choice-kill、推送前)全用 False。偏嚴是對的,因為被審分支不能自己決定略過什麼,而且作者已在 docstring 寫明「沒有主線時不讀起點」。
3. 只是和推送前那一道的既有用法不一致。⚠ 判不準:鄰居本身兩種都有,所以不硬判,記為已讀。

## A4 推送前的略過訊息放在「判要不要求」函式裡印,警告又印在 `_choice_changed` 裡
severity: minor
blocking: 否
引句:「        print(f"[spec-gate 推送前] 選擇點{_choice_skip_text(skipped)}", file=sys.stderr)」

1. `_choice_requirement`(`scripts/lumos:82366`)原本是回 `(bool, 原因)` 的判定函式,新碼在裡面加了 print。
2. `_choice_changed`(`scripts/lumos:78969`)也直接 `print("提醒:…", file=sys.stderr)`,而同一函式還被 choice-points、choice-kill 共用。
3. 鄰居的慣例是:
   - 算值的函式回警告清單,由呼叫端印,例如 `_sq_cfg["warnings"]` 在 `scripts/lumos:67658` 由呼叫端統一印。
   - `_choice_kill_scan` 在掃描函式內印「提醒:」(`scripts/lumos:80255`),這一點新碼是對得上的。
4. 前綴不一致:推送前那條帶 `[spec-gate 推送前]`,`_choice_changed` 的警告只有「提醒:」。

## A5 命名:`skip` 與 `skipped` 同名族、指不同東西
severity: minor
blocking: 否
引句:「    "skipped": [檔…] 落在 choice.skip_dirs 沒挑的檔(_choice_changed)。」

1. `_choice_compute` 已有參數 `skip`(治理帳跳過集合),`res` 現在又有 `"skipped"`(skip_dirs 略過的檔)。
2. 作者在 `_choice_changed` 的 docstring 寫了「不是同一個東西」,可見名字容易混。
3. 鄰居 `_vendored_skip`、`vend_skip` 是另一種語意的 skip,專案內 skip 一詞本來就多義。建議把 `"skipped"` 改成帶 skip_dirs 字樣的名字。

## 逐問答

**1. 分層與依賴方向:** 一致,沒有跨層直呼。
- 新碼放在 `_choice_*` 層,呼叫 `_trusted_decl_ref`、`_lumos_config_at_ref`、`_config_glob_error`、`_glob_first_match`、`_choice_is_test`、`_real_chars`、`_situation_rule_say`、`_choice_loc_parse`,都是既有共用層。
- 三處入口都走 `_choice_changed`(`scripts/lumos:78956`),所以是同一個判法:
  - choice-points 走 `_choice_compute`(`scripts/lumos:79634`)。
  - choice-kill 走 `_choice_compute` 之後的 `_choice_only_problems`(`scripts/lumos:80227`)。
  - 推送前走 `_choice_requirement`(`scripts/lumos:82376`)。
- 唯一的層次疑慮是 A4(判定函式裡印字)。

**2. 命名與錯誤處理:**
- 常數 `_CHOICE_SKIP_*` 對 `_ARCH_TARGET_*`。
- 設定壞掉「整個鍵不用」,警告只寫第幾項與固定原因、不回填值,沿用 `_arch_targets_config`(`scripts/lumos:66129`)。
- 擋下走 `_situation_rule_say`;`--only` 的 `append` 加 `{_choice_loc_parse(x)}` 集合對得上 `--redo`(`scripts/lumos:81733`、`scripts/lumos:85932`)。
- 不一致只有 A4、A5。

**3. 第二種做法:**
- 路徑比對:沒有。用的是 `_glob_first_match`,樣式 `<dir>/**`,語意和 `_cochange_excluded` 一致。
- 設定讀取:沒有第二套讀法,尾段重複見 A1,工作目錄原文探測見 A2。
- 形狀檢查:`_choice_skip_dir_ok` 先走共用的 `_config_glob_error` 與 `_path_special_chars`,再加本鍵專屬的 src/source set 形狀。這是疊加,不是另一套,對得上 arch_targets 的疊法。
- 實字計數用 `_real_chars`,沒有自創。
- 自創工具函式而鄰居已有同功能:沒找到。

## 修訂輪

**原問題修復效果的行為證據(只驗到形狀判定這一道):**
- claim:KMP 的 commonMain、androidMain 和含萬用字元的 dir 在修後被擋。
- input:`app/src/commonMain`、`app/src/androidMain`、`app/src/de*ug`。
- expected:`_choice_skip_dir_ok` 回 None。
- 修前 `d409a4e82`:三個都回合法的 tuple(被收下)。
- 修後 `ac3c5dd1f`:三個都回 None。
- 命令:在 `git clone --shared` 的複本裡,用 `importlib` 載入 `scripts/lumos`,逐版 checkout 後呼叫 `_choice_skip_dir_ok`。
- `app/src/debug` 與 `app/src/debug/` 兩版都收,`src/debug` 與 `a/src/test` 兩版都擋。這表示正常路徑沒被修壞,但只驗了這一個函式。

**未驗的範圍:**
- 子集測試(`-k choice_points_skip_dirs` 等)我沒成功執行,macOS 沒有 `timeout` 指令,且複本已刪。
- `--only` 乾節點與候選用完 rc 2、沒用 skip_dirs 的專案讀不到可信版本時不出聲、擋下標題走 `_situation_rule_say` 這三項,都只靠讀 diff 對照,沒有兩版執行證據,歸因都是未判定。
- 增量推送、無主線、合併提交下的設定生效問題屬於別席鏡頭,我沒驗。

不對齊共 5 條,其中 major 0 條。

最嚴重:minor
blocking 條數:0
