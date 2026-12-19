severity: minor

## 六問

1. **讀宣告檔:** 讀某一版走 `_risk_paths_ref_json`。它先預檢種類與大小,再接既有的 `_lumos_config_at_ref(strict=True, rel=…)`,跟 `_arch_legacy_at`(`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79953`)同一種做法。讀工作目錄走新寫的 `_risk_paths_worktree_json`。既有的 `.lumos/*.json` 讀取都是讀某一版(`_arch_targets_at`、`_arch_legacy_at`),只有 `_lint_load_config`(:50544)讀工作目錄,而且沒有任何防護,所以沒有現成的工作目錄讀法可直接套用。它用的零件都是既有的:`_repo_path_unsafe`(:71202)、`_regular_own_fd`(:2019)、`_read_fd_capped`(:2044),也處理了 BOM、嚴格 UTF-8、`RecursionError` 和大小上限。唯一的重複見 a1。
2. **樣式比對與檢查:** 沒有第二套比法。`_risk_path_glob_error` 先過既有的 `_config_glob_error`,太寬判斷抽成 `_glob_too_wide`,`_arch_targets_config` 也改呼叫它,所以兩邊同一份。比對用 `_glob_first_match`(:79243),目標架構在 :80030、:49580 也用它。`_risk_path_norm` 和 `_risk_path_expand` 只做比對前的展開,不是另一種比法。我讀了展開規則:`/*` 結尾多比路徑本身只會多比到,`/*.cs` 這種不展開,`**/*`、`*/*` 仍被太寬擋下。沒找到漏比或誤比的情形。
3. **列改動檔名:** 新程式沒有自己再寫一份。`_diff_changed_names` 就是從殘留分級原本那段抽出來的,並新增 `--ignore-submodules=none`。專案其他地方還有約十處自己跑 `git diff --name-only`(例如 :19103、:27234、:80250、:65997),都是這份 diff 沒改的舊寫法,只回報、不算這份的錯。
4. **git 呼叫包裝:** 用的都是既有的。`_ls_tree_items`(新增 `recursive=False`,由它轉 `_nodehome_git` 再轉 `_lens_git`)、`_lens_git`(已有 `data=` 參數)、`_lens_full_sha`、`_push_mainlines`、`_push_rev`、`_git_is_shallow`(照既有呼叫端傳 timeout)。逾時沿用預設 20 秒,只有 `_diff_changed_names` 用 60 秒,跟被抽出來的原寫法一致。`_git_path_precheck` 沒有重寫既有查詢:`cat-file -s` 與 `cat-file --batch-check` 的既有用法是查大小或存在,沒有「某版某路徑的種類、編號、大小」的現成函式。
5. **失敗分類與輸出:** `state` 沿用 `_lumos_config_at_ref` 與 `_arch_legacy_at` 那四個值。`why` 的 `no-base`、`no-mainline`、`no-common-ancestor`、`git-failed` 直接取自 `_lens_trusted_ref`,另外新增 `shallow`、`too-many`、`error`、`decl-git-failed` 等。這幾個是這個功能才有的,既有的 `_TRUSTED_REF_WHY` 只有兩個鍵,所以另立一份理由句表合理。外來文字跳脫用 `_kill_esc(hidden=True, wide=True)`,在 `_risk_paths_show` 集中一處。`_risk_paths_safe` 的寬接 `except Exception` 有既有慣例可比(角色段、目標架構段的「附加段寬接」,:87482、:88787)。這裡刻意往嚴的那邊倒,理由在 docstring。
6. **接線:** `_pitfall_tier` 新增選填的 `risk=`、`names=`,不帶時行為不變。`_pitfall_diff_collect` 兩個回傳點都放 `risk_paths` 欄,算一次共用,跟殘留分級接進來的方式一致。程式裡只有兩個 `_pitfall_tier` 呼叫點(:82599、:82668),都有帶 `risk=`,S78 的語法樹測試也守著這點。CI 那句 `git show-ref -q --verify refs/heads/main || git branch --track main origin/main || true` 跟同檔 `ci.yml` :41、:426、:449 逐字相同。掛鉤只換了一句固定句。

## a1 工作目錄讀宣告檔另寫了一份「開檔、有界讀、判超限」
severity: minor
blocking: 否 行為沒錯,只是少共用一層既有的小函式,不會做出錯的判斷
引句:「    fd = _regular_own_fd(p, os.O_RDONLY, require_owner=False)」
- 既有做法:`_retro_read_bytes`(`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:29625`)已經把 `_regular_own_fd(require_owner=False)` 加 `_read_fd_capped` 加超限判斷做成一支,回 (位元組, 錯誤)。`_pa_load`(:57560)也是同形的讀檔。
- 這份 diff 的 `_risk_paths_worktree_json` 自己再串一次同一組呼叫。
- 建議:這是第二種寫法,但還沒到重大。`_retro_read_bytes` 的錯誤文字寫死在回顧檔那一族(「超過 256KB」),直接套用會多一個要解耦的步驟。不改也可以。要改的話,把有界讀抽成不帶文字的共用核心,或在這支補一句為什麼不用 `_retro_read_bytes`。

## 已查過、無發現
- **候選篩選的各種輸出:** 我在 git 2.54.0(Apple Git-157)實測 `cat-file --batch-check=%(objectname)`:
  - 路徑不存在回「`<輸入> missing`」。
  - 位置是子模組、物件不在本機,回「`<編號> submodule`」,兩段。
  - 位置是資料夾回單獨一個編號。
  - 輸入是 `<提交>:<路徑>`,所以不會出現 `ambiguous`、`symlink` 這類只在特定選項下才有的行。
  - 這三種判斷都對,沒看到會讓整類補讀被誤判成讀不出的輸出。
  - 候選是帶空白輸入的情形不存在(路徑固定)。
- **子模組照留之後,讀宣告檔那一步真的判讀不懂:** `_git_path_precheck` 用 `ls-tree` 看到模式 160000,走 `kind="other"`,`_risk_paths_ref_json` 回 `unreadable` 加 `_RISK_PATHS_BAD_KIND`。這跟主要那一版遇到子模組時走的是同一條路。理由句用 `_bad_src` 講的是補讀的哪一類那一版,沒有講錯。
- **`/*` 展開:** `_risk_path_expand` 對 `src/Payments/*` 回 `[p, p/**, src/Payments]`。`/**` 結尾不會被誤認成 `/*`(最後兩個字元是 `**`)。`**/*`、`*/*` 仍被 `_glob_too_wide` 擋。展開只會多比到,不會漏;比對沿用 `fnmatch`,規則跟既有的一致。
- **新測試守住各自的判斷:**
  - `t_risk_paths_listed_keeps_submodule_decl` 用真 git 建了子模組那一版,另對 `weird` 與 `missing` 輸出各驗一次;它說的翻紅釘(只認 40 碼)跟程式的條件對得上。
  - `t_risk_paths_every_tier_call_passes_risk` 用語法樹檢查每個 `_pitfall_tier` 呼叫點都帶 `risk=`,至少一個呼叫點才算過。
  - 我沒有自己重跑作者的 7 處改壞實驗。
- **圖譜鏡頭:** 這次沒附固定席節點,不適用。
