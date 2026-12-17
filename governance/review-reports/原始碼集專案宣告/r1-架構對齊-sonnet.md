severity: major

整體判斷：結構骨架（可信版本、驗形狀、整鍵作廢、警告不回填值）有照既有三組做。但有兩處是第二種做法：行程層的專案狀態加上純函式自己去讀 git，以及另寫一套逐段比對。

**問 1 分層與依賴方向：不對齊**

- 既有三組的形狀一致。呼叫端手上有專案根與範圍，先算好可信版本，再把讀到的宣告當參數往下傳。
  - 目標架構：file: `scripts/lumos:81451` 與 `scripts/lumos:81452` 在入口算 `_trusted_decl_ref`，再呼叫 `_arch_targets_at`。file: `scripts/lumos:79615` 與 `scripts/lumos:79618` 是同一做法。
  - 角色鏡頭：file: `scripts/lumos:49281` 到 `scripts/lumos:49283` 在呼叫端就地讀。
  - 略過資料夾：file: `scripts/lumos:95465` 到 `scripts/lumos:95468` 先讀，再把 `skip_dirs` 當參數傳給 `_choice_skip_hit(rel, dirs)`。file: `scripts/lumos:103699` 也一樣。
  - 讀取函式 `_choice_skip_dirs_at`、`_arch_targets_at` 都吃 `(root, rng 或 ref)`，驗形狀的 `*_config` 不碰 git。
- 這份設計把四支新函式的職責搬到行程層。`_srcset_decl_install` 記專案根，`_srcset_declared` 在純路徑判斷裡第一次被問時去跑三次 git。
  - 被呼叫端的「純」函式有 `_srcset_kind`、`_srcset_sure_test`、`_nodehome_is_test`、`_e2e_default_excluded`。
  - 它們現在都只看一條字串。file: `scripts/lumos:94852` 到 `scripts/lumos:94870`、`scripts/lumos:57973` 都是純字串運算。
  - 筆記也寫明這點：file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md` 的〈原始碼集名分類〉寫「這幾支分類函式都只做字串運算,不讀檔、不看設定」。設計會直接推翻這句。
- 先例檢查：純路徑判斷函式去跑 git 沒有先例。
  - 有行程層快取的函式，例如 `_stack_guess` file: `scripts/lumos:44022`、`_testmap_is_test` file: `scripts/lumos:82347`，快取的是靜態常數，不隨專案變。
  - `_PLAN_FIRST_DAYS_CACHE` file: `scripts/lumos:15546` 與 `_LINT_BORN_TREES` file: `scripts/lumos:13825` 是隨專案根變的快取，但 key 帶 repo 根與 HEAD，由有根的函式自己查，不是純判斷函式。
  - `_LINT_WT_REG` file: `scripts/lumos:51361` 與 `_SS_QUIET` file: `scripts/lumos:66767` 是行程層狀態，但由入口函式成對設定與還原，不被純判斷函式在背後讀。
  - 結論：算跨層。純判斷層向上依賴「指令入口記了專案根」這個隱含前提，而且沒有入口記錄時答案靜默變成「沒宣告」。

**問 2 命名與錯誤處理：大致對齊，有兩處差異**

- 對齊的部分：`_srcset_decl_config` 與 `_srcset_decl_at` 對應 `_choice_skip_dirs_config` 與 `_choice_skip_dirs_at`。
  - 警告只寫第幾項與固定原因，不回填值。
  - 讀不懂時只有原文含鍵名才警告：file: `scripts/lumos:95409` 到 `scripts/lumos:95410` 與 `scripts/lumos:79325` 一帶。
  - 新常數 `_TRUSTED_REF_WHY_SRCSET` 命名同 `_TRUSTED_REF_WHY_SKIP` file: `scripts/lumos:95325`。
- 差異一，鍵名位置：既有的 `arch_targets`、`review_roles` 是頂層，`skip_dirs` 放在 `choice` 物件下，`node_home` 有自己的設定函式 file: `scripts/lumos:60408`。頂層 `source_sets` 與 `arch_targets` 同形，可接受。
  - 欄位 `dir`/`why` 同略過資料夾。`kind` 是新增，arch 用 `path`/`node`。
  - 不算分歧，但同一類「資料夾」欄位有 `dir` 與 `path` 兩種，是鄰居本身的不一致，見 j3。
- 差異二，輸出管道：既有略過資料夾由呼叫端統一印到標準錯誤，file: `scripts/lumos:95466` 到 `scripts/lumos:95467` 是 `print(f"提醒:{w}", file=sys.stderr)`。
  - 讀取函式只回 `(值, warnings)`，不自己印。
  - 設計寫「印一行警告/提醒」，但讀取發生在純函式內、沒有呼叫端可交，只能自己印。管道與去重（每次執行印一次）沒寫。
  - 既有「講過一次」寫法是 `_MODULE_CMDS_WARNED` 這類集合，file: `scripts/lumos:7219` 到 `scripts/lumos:7223`，設計沒提。
- 可信版本差異：既有是「範圍起點與主線的分叉點」，傳進 `_trusted_decl_ref(root, base)`。設計用「目前提交」當 base，兩者在這些情況答案不同：
  1. 起點是空樹（新分支首推）：既有直接回 `no-base` 當沒宣告，file: `scripts/lumos:79284` 到 `scripts/lumos:79285`。設計用 HEAD 當起點，不走這條，會讀到分支自己的宣告。
  2. 範圍起點不在主線上（修補輪增量範圍、遠端分支頂端）：既有退到那個起點與主線的分叉點。設計用 HEAD 與主線的分叉點，可能比範圍起點新，讀到範圍內才加進主線的宣告。
  3. `pitfalls --diff A..B` 審的是舊範圍或別的提交時：既有跟著 A，設計跟著 HEAD。
  4. 本機 main 沒設 upstream：兩者都會讀到自己，設計自己也承認。
  5. 指令用 `--repo` 指到別的專案、cwd 在另一專案時：設計要靠「改用那個專案」這條補丁，既有因為 root 是參數不會錯。

**問 3 第二種做法：有，共三處**

- ① 行程層「隨專案狀態而變」的變數：設計自己承認是新形狀。
  - 貼近既有的替代有兩個。其一，既有三組那樣把宣告當參數傳。其二，在已有專案根的入口先算好，再放進已有的資料載體往下帶。
  - 這支程式現成的載體有 `layout` 參數，`_nodehome_is_test(path, layout)` 與 `_choice_is_test(rel, layout, extra)` 都已經帶 `layout`，file: `scripts/lumos:60607`、`scripts/lumos:95301`。
  - 把宣告塞進 `layout` 或平行的第二參數，可以覆蓋 `_nodehome_is_test`、`_choice_is_test`。`_srcset_*` 與 `_scan_test_path` 沒有這個參數，二十幾個呼叫點的成本設計有量過（九處沒有專案根），但沒量過「把根算好的入口」數量。
  - `_choice_skip_dirs_in_worktree` 的呼叫端 file: `scripts/lumos:103699` 展示了「入口算好再傳」是既有套路。
- ② `dir` 合法性：設計寫「先走 `_config_glob_error`，再照 `_choice_skip_dir_ok` 的寫法擋」。
  - 若是「照寫法另寫一份」，就是第二份。`_choice_skip_dir_ok` 的拒絕條件裡有 `segs[-2] != "src"`、`len(segs) < 3`、非 main 等專屬規則，`dir` 至少一段與它不相容，無法直接重用。
  - 所以空段、`.`、`..`、控制字元、萬用字元那一組通用檢查，該抽成共用小函式，而不是抄一份，見 j2。
  - `_path_special_chars` 已存在，file: `scripts/lumos:95337`，設計沒提。
- ③ 逐段比：既有 `_choice_skip_hit` 走 `_glob_first_match(nfc(rel), [dir + "/**"])`，file: `scripts/lumos:95413` 到 `scripts/lumos:95417`。設計另寫「逐段比」，是第二套。
  - 兩者語意相同（`app/src/ab` 不吃 `abTest`）。既有函式已證實可用，而且輸入已拒絕萬用字元，樣式安全。
  - 多項取最長可以先用 `_glob_first_match` 或自己對每項測，再取段數最多，但命中判斷不該另寫。
- ④ 「多項命中取段數最多」：既有 `_arch_target_rule_index` 是「第一條命中算數」，file: `scripts/lumos:79398` 到 `scripts/lumos:79402`。設計換成最具體者贏，是新語意。
  - 設計有理由（寫得最具體的贏），但與唯一有「多項命中」概念的鄰居不同，也沒說為何不沿用第一條。
  - 判定為 minor。順序語意的選擇有合理差異，只需寫進理由。

**問 4 落點：部分不對齊**

- 既有三組的主說明各在一篇已有的 Systems 筆記。
  - `arch_targets` 在 `arch-alignment-lens`、`android-arch-template`。
  - `skip_dirs` 在 `Systems/規格閘.md` 與 `pitfalls-code-loop`，主要設計在 Projects 計劃。
  - `review_roles` 在 `arch-alignment-lens` 與 `pitfalls-code-loop`。
- 設計把主說明放進 `gradle模組認法`，目前約 15.8KB，責任寫的是「認模組與原始碼集名分類」，並明言「不負責拿模組或原始碼集種類去擋什麼」。
  - 新機制是「宣告的讀法、可信版本、行程層狀態」。這與該筆記「只做字串運算、不讀檔不看設定」的前提衝突，需要改寫那一句，而不是補一行。
  - `pitfalls-code-loop` 已 127KB，再塞主說明是反方向。
- 建議：宣告的讀法與可信版本不放進 `gradle模組認法`，另開 Systems 筆記，或掛到已承載「可信版本」的 `arch-alignment-lens`。`gradle模組認法` 只留「名字規則之上有宣告覆蓋」一行與連結，並更新「不讀設定」那一句。

---

**findings**

j1：純路徑判斷函式在背後讀行程層、並自己跑 git（跨層、第二種做法）
引句：「專案根:目前工作目錄所在的 git 專案;指令帶了指到別的專案的 `--repo` 類參數時改用那個專案。」
file: `scripts/lumos:95465` 到 `scripts/lumos:95468`、`scripts/lumos:81451` 到 `scripts/lumos:81452`：既有三組都是入口算好、把宣告當參數傳。
file: `scripts/lumos:94852`、`scripts/lumos:57973`：這些判斷現在是純字串函式。
替代：沿用既有的 `layout` 參數載體，或在已有專案根的入口算好再往下傳。
severity: major
blocking: 是

j2：`dir` 合法性檢查抄寫既有檢查的條件，另成第二份
引句：「合法性先走設定檔共用的 `_config_glob_error`,再照既有的 `_choice_skip_dir_ok` 的寫法擋:空段、`.`、`..`、反斜線、控制字元、萬用字元」
file: `scripts/lumos:95332` 到 `scripts/lumos:95345`：該函式混了通用與略過資料夾專屬條件（`src`、非 main、至少三段），無法直接重用，抄寫會讓兩份各自漂。應抽出通用部分共用。
severity: major
blocking: 是

j3：路徑落在資料夾底下的比對自寫逐段比，沒用 `_glob_first_match`
引句：「比對:檔案路徑落在 `dir` 底下才算(逐段比,`app/src/ab` 不吃 `app/src/abTest/…`)」
file: `scripts/lumos:95413` 到 `scripts/lumos:95417`：`_choice_skip_hit` 已用 `_glob_first_match(nfc(rel), [dir + "/**"])`，語意相同。
severity: major
blocking: 是

j4：可信版本起點改成目前提交，與既有「範圍起點與主線的分叉點」在五種情況答案不同，設計沒逐一交代
引句：「可信版本:`_trusted_decl_ref`,起點給目前提交、`no_mainline_reads_base=False`(找不到主線時不讀)」
file: `scripts/lumos:79284` 到 `scripts/lumos:79285`：空樹起點既有直接當沒宣告。file: `scripts/lumos:95387` 到 `scripts/lumos:95395`：既有 `_diff_range_ends` 取範圍起點。差異情況：新分支首推、修補輪增量範圍、審舊範圍、本機 main 無 upstream、`--repo` 指別處。
severity: major
blocking: 是

⚠ 交編排者：這條是否為「第二種做法」，取決於 j1 是否採納。若改成入口把範圍傳下去，起點自然回到範圍起點，j4 隨之消失。所以我把它與 j1 並列但標 major，請編排者視 j1 的處置一併裁。

j5：提醒的輸出管道與去重未定
引句：「git 失敗或逾時、沒有共同祖先 → 印一行提醒。」
file: `scripts/lumos:95466` 到 `scripts/lumos:95467`：既有讀取函式只回 warnings，由呼叫端印到標準錯誤，前綴「提醒:」。
file: `scripts/lumos:7219` 到 `scripts/lumos:7223`：既有「這次執行只講一次」靠 `_MODULE_CMDS_WARNED` 集合。
設計在純函式裡自己印，沒寫管道與去重。
severity: minor
blocking: 否

j6：多項命中「取段數最多」與既有「第一條命中算數」不同
引句：「多項同時命中時取段數最多的那一項(寫得最具體的贏)」
file: `scripts/lumos:79398` 到 `scripts/lumos:79402`：`arch_targets` 取第一條命中。理由合理，但沒寫為何不沿用，也沒標為與鄰居的有意差異。
severity: minor
blocking: 否

j7：主說明落點與「分類函式不讀設定」的現有說明衝突，且該筆記責任範圍不含讀設定
引句：「[[Systems/gradle模組認法]]:宣告的規則、讀哪一版、生效表;「會認錯清單」各項補上「可用宣告更正」。」
file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md` 的〈原始碼集名分類〉寫「這幾支分類函式都只做字串運算,不讀檔、不看設定」。既有三組的讀法各在 `arch-alignment-lens`、`規格閘`、`pitfalls-code-loop`，不在分類筆記。建議另開一篇或掛到 `arch-alignment-lens`，並改寫那句。
severity: minor
blocking: 否

不對齊共 7 條,其中 major 4 條
