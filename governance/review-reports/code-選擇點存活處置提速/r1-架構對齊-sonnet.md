severity: major

審查範圍:`scripts/lumos`、`scripts/test_lumos.py` 與 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 的改動。治理帳、設計審卷證與計劃筆記的 diff 不在這份對齊審的範圍內。

## A1 路徑比對:新增「依段前綴」一套,鄰居全用 glob
severity: major
blocking: 是,判準是引入第二種路徑比對做法。
引句:「    return any(parts[:len(d)] == d and len(parts) > len(d) for d in dirs)」

1. 專案裡「設定檔宣告的路徑」比對只有一種做法。
   - 規則是 `_glob_first_match`(`scripts/lumos:65551`)走 `_cochange_excluded`(`scripts/lumos:65542`),用 fnmatch 並補「去掉開頭 `**/` 再試」。
   - `arch_targets` 用它(`scripts/lumos:66314-66318` 的 `_arch_target_rule_index`)。
   - 排除清單 `_cochange_excluded` 也用它。
   - 新的 `_choice_skip_hit` 自己把路徑切段、比 tuple 前綴,是第二套路徑比對。
2. 同一個 diff 裡,`_choice_skip_dir_ok` 重寫了一遍形狀檢查,沒有呼叫 `_config_glob_error`(`scripts/lumos:66123`)。
   - 它自己的 `"\\" in d or d.startswith("/")` 就是 `_config_glob_error` 已有的兩條。
   - 不收 `./` 開頭的檢查靠「段不能是 `.`」另外達成。
   - 結果是同一個「設定路徑樣式不合法」概念有兩套判法,兩邊以後會漂開。
3. 反方:計劃〈做法〉1 寫明「不用 glob,比 glob 窄」,diff 註解也照這樣寫。這是作者刻意的選擇,不是疏漏。
   - 但「窄」可以用既有做法達成:先過 `_config_glob_error`,再用 `_glob_first_match`(樣式寫成 `<dir>/**`)。
   - 專案裡沒有任何地方用「段 tuple 前綴」比設定路徑。最接近的 `_choice_plat_prefix`(`scripts/lumos:80099`)比的是平台根,不是設定宣告的樣式。
   - 判準仍是第二種做法。如果編排者認可計劃的刻意收窄,可以降 minor。

## A2 讀可信設定:`_choice_skip_dirs_at` 是 `_arch_targets_at` 的逐行複本
severity: minor
blocking: 否,判準是結構(用同一組讀法函式、同一條 ref 規則)對,只是沒抽共用。
引句:「    if raw.returncode != 0 or b"skip_dirs" not in raw.stdout:」

1. 新函式和 `_arch_targets_at`(`scripts/lumos:66219-66233`)的流程幾乎一樣:
   - 先 `_lumos_config_at_ref(strict=True)`。
   - 再依 ok、git-failed、missing 分支。
   - 再 `_lens_git show` 並用 `b"<鍵>" in stdout` 區分「讀不懂」和「沒宣告」。
   - 最後 `_xxx_config(None, unreadable=True)`。
   - 差別只有鍵名、git 失敗常數和 `_trusted_decl_ref` 的參數。
2. 這樣讀同一份設定檔的「鍵名過濾後的讀法」有了第三份(`review_roles` 一份、`arch_targets` 一份、`choice.skip_dirs` 一份)。
   - 好的一面:ref 的選法沒另寫,走的是既有的 `_trusted_decl_ref`,並新增 `_TRUSTED_REF_WHY_SKIP`,照 `_TRUSTED_REF_WHY_ROLE`(`scripts/lumos:66171-66174`)的先例。這部分對齊。
   - 但第二份已經是複本,第三份沒有把它收攏。
3. ⚠ 鄰居本身就不一致:`review_roles` 的版本(`scripts/lumos:41769`)用內嵌的警告字串,`arch_targets` 用模組常數。專案沒有一個唯一的「帶鍵名的讀設定」基準可對。這條交編排者裁,我只標 minor。

## A3 `--only` 驗證的錯誤輸出沒走 `_situation_rule_say`
severity: minor
blocking: 否,判準是錯誤處理與鄰居不一致,結構正確。
引句:「        print(f"擋下:--only 有 {len(probs)} 行跑不了(一個壞法都沒跑;改好再跑):", file=sys.stderr)」

1. 同函式 `_choice_kill_scan` 其他所有擋下路徑,以及它舊的 `--only` 檢查,都走 `_situation_rule_say(msg)`(`scripts/lumos:78014`)。它固定印「擋下:…」到標準錯誤並回 2。
2. 新碼手動印同樣的前綴,再逐行印清單,最後 `return 2`。輸出形狀一樣,但繞過了 helper。以後 `say` 的格式改了,這一處會漏。
3. 這是多行輸出,`say` 只收單一字串,所以有理由不直接用。比較整齊的做法是先 `say` 印標題行,再逐行印問題。

## 已讀,無 finding
- 問題 1 分層與依賴方向:
  - 新函式 `_choice_skip_dirs_at`、`_choice_skip_hit`、`_choice_skip_text` 和 `_choice_only_problems` 都放在 `_choice_*` 這一層(選擇點),和鄰居同位置。
  - 呼叫方向是 `_choice_changed` 呼叫 `_choice_skip_dirs_at`,再呼叫 `_trusted_decl_ref` 和 `_lumos_config_at_ref`。
  - 這和 `_arch_targets_at` 呼叫它們的方向一致。沒有跨層直呼。
- 選擇點測試判法:`_choice_skip_dir_ok` 用 `_choice_is_test`(`scripts/lumos:78841` 附近)判「不能是測試 source set」,沒有另寫第二套。已對齊。
- 實字計數:`why` 用 `_real_chars`(`scripts/lumos:14135`),沒有另造。已對齊。
- 可重複參數:
  - 解析 `--only` 時,每項照舊用 `_choice_loc_parse`(`scripts/lumos:79830`)。
  - argparse 用 `action="append", default=None, metavar="檔:行"`,和 `choice-layer --redo`(`scripts/lumos:85914`)寫法一樣。
  - 收成 `{(檔, 行)}` 集合也和 `--redo` 一致。已對齊。
- 命名:`_choice_` 前綴、`_CHOICE_SKIP_*` 常數大寫,和鄰居一致。
- 警告不回填專案寫的值,只寫第幾項與固定原因,和 `_arch_targets_config` 同一條規則(`scripts/lumos:66129`)。已對齊。
- 警告走標準錯誤的 `提醒:`(`scripts/lumos:6447` 等有先例);推送前那行用 `[spec-gate 推送前] …`(`scripts/lumos:16207` 一帶有先例)。已對齊。
- 機器附加的表態記錄:這些只涉及非同步、並行、外呼與記憶體的 `na` 聲明,和架構對齊無關,我沒有逐條反駁。

不對齊共 3 條,其中 major 1 條

最嚴重:major
blocking 條數:1
