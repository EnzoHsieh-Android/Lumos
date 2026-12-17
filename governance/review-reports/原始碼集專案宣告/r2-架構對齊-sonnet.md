severity: minor

審查範圍:被審材料 r2-snapshot.md,對照 `/Users/enzo/harness/lumos-toolchain-srcset2/scripts/lumos`。我沒有改 repo,也沒有帶任何 `LUMOS_SKIP_*`。

## 問 1:分層與依賴方向

大體對齊,有一處載體做法找不到先例。

- **讀宣告**:對齊。
  - 讀取函式(`_srcset_decl_at` 算範圍起點、`_trusted_decl_ref` 取可信版本、`_lumos_config_at_ref` 嚴格模式讀設定)的串法,跟 `_choice_skip_dirs_at` 一樣。
    - file: `scripts/lumos:95387`(`_choice_skip_dirs_at`)
    - file: `scripts/lumos:79292`(`_trusted_decl_ref`)
    - file: `scripts/lumos:79242`(`_lumos_config_at_ref`)
  - 不用模組層變數、由入口讀一次再當參數往下傳,跟 `_choice_changed`、`_unseen_prep` 的寫法一致。
    - file: `scripts/lumos:95465`(`_choice_changed` 讀 skip_dirs)
    - file: `scripts/lumos:103699`(`_unseen_prep` 讀 skip_dirs)
  - `no_mainline_reads_base=False` 跟 skip_dirs 同一支,也比角色鏡頭與目標架構那邊(預設 True)更安全。
    - file: `scripts/lumos:49281`(角色鏡頭)
    - file: `scripts/lumos:81450`(目標架構)
  - 宣告成測試會放掉判定,所以沒有主線時不讀分支自己那份是對的方向。
- **替判斷加選填參數**:有先例。`_choice_is_test(rel, layout, extra=None)` 已有選填參數。
  - file: `scripts/lumos:95301`
- **版面長第四格**:長度相容的加格方式有先例。
  - file: `scripts/lumos:60582-60583`:`_nodehome_in_stack_test_dir` 用 `layout[2] if len(layout) > 2 else {}` 取第三格。
  - 我確認過版面只有 `_nodehome_in_stack_test_dir` 這一處拆開(`layout[0]`、`layout[1]`、第三格),`_nodehome_layout` 的 8 個呼叫端不會壞。
  - 但版面一直是「只由檔案樹算出」的資料,第四格是第一個從設定來的東西。見 j1。
- **跨層**:沒有。`_nodehome_layout` 已被選擇點與每支檔有家兩邊共用。
- **讀宣告的入口**:對齊。七個入口都是手上本來就有專案根與範圍的函式。

## 問 2:命名與錯誤處理

大致對齊,有幾處小出入。

- **鍵名與欄位**:對齊。
  - 頂層底線複數 `source_sets`,跟 `arch_targets`、`review_roles` 同風格。
    - file: `scripts/lumos:79219`
    - file: `scripts/lumos:49182`
  - 每項是物件、`set(item) == {…}`、`why` 至少 10 個實字,跟 `_choice_skip_dirs_config` 一樣。
    - file: `scripts/lumos:95347-95385`
- **函式名**:`_srcset_decl_config`、`_srcset_decl_at`、`_config_dir_segs` 對得上既有 `_choice_skip_dirs_config`、`_choice_skip_dirs_at`、`_config_glob_error`。
- **常數名**:`_TRUSTED_REF_WHY_SRCSET` 對得上 `_TRUSTED_REF_WHY_ROLE` 與 `_TRUSTED_REF_WHY_SKIP`。
  - file: `scripts/lumos:79262`
  - file: `scripts/lumos:95325`
- **警告不回填專案寫的值**:對齊。
- **讀不到時怎麼辦**:對齊。
  - 空樹、全零、沒設定檔、沒有鍵都不出聲。
  - 讀不懂時原文有該鍵才警告。
  - 工作目錄原文有該鍵才警告:`_choice_skip_dirs_in_worktree`(`scripts/lumos:95378`)。
- **警告管道**:鄰居本身不一致。
  - skip_dirs 印標準錯誤「提醒:」。file: `scripts/lumos:95466`
  - 目標架構併進輸出的 warnings。file: `scripts/lumos:81453`
  - 設計選前者,算有先例,不判。⚠
- **同一句只印一次**:跟既有三組不同,見 j4。
- **`dir` 檢查**:新增只對這個鍵生效的「頭尾空白」規則,見 j6。
- **同名不同義**:新參數 `decl` 與既有 `decl` 撞名,見 j2。

## 問 3:第二種做法

沒有結構性的第二種做法,有三處需要交代。

- **①宣告怎麼送到判斷函式**:沒有多一套機制,但一份宣告有三種載體。
  - 風險掃描走 `decl` 參數。
  - 選擇點與每支檔有家走版面第四格。
  - `cmd_home_check` 先放進 `cfg` 字典。
  - 三者各自有局部先例,見 j1、j5。
- **②`dir` 檢查**:重用既有函式,另加規則,沒另寫一套。
  - 抽 `_config_dir_segs` 不會改變 `_choice_skip_dir_ok` 的行為:原版 NFC 轉換在最後,但後面的 `src`、`main`、`_choice_is_test` 檢查對 NFC 前後結果相同。
  - 這點要靠 S1 最後一列的十二個輸入釘住,設計已有。
  - 計劃寫「從 `_choice_skip_dir_ok` 原封抽出」,實際上抽出的是它的前半段,後半段(至少三段、倒數第二段是 `src`、不是 main 與測試名)仍留在原函式。
    - file: `scripts/lumos:95332-95344`
- **③路徑落在資料夾底下的比對**:用既有的 `_glob_first_match`,樣式 `<dir>/**`,跟 `_choice_skip_hit` 同一種比法,沒有新做法。
  - file: `scripts/lumos:95413`
  - file: `scripts/lumos:78625`
  - 但設計是「逐項各呼叫一次、再自己取最長」,跟 `_choice_skip_hit` 把整個樣式清單一次交給它的用法不同。
- **④多項命中取段數最多**:跟既有宣告的命中規則不一樣,見 j3。

## 問 4:落點

大致合理,有兩處小問題,見 j7。

- **gradle模組認法 當主說明是合理的**:全篇 15.8KB、有 `responsibility`,現在管「src/ 下一層的原始碼集名分類」,宣告是蓋在名字規則上的例外。
- **既有三組宣告的說明各放在別篇**:
  - skip_dirs 在 規格閘 與 pitfalls-code-loop。
  - arch_targets 與 review_roles 在 arch-alignment-lens 與 pitfalls-code-loop。
  - 沒有「設定宣告」專篇,所以沒有單一先例要對齊,這點只能照 ⚠ 處理,不扣分。
  - pitfalls-code-loop(127KB)與 規格閘(199KB)都已很大,只補句子、不放主說明是對的。
- **不讀宣告的那幾道**:
  - test-guard 補一行寫「照舊不當測試」合理。
  - 規格閘 補 `_is_code_file` 例外句合理。
  - android-e2e-acceptance 沒有對應的同步項,見 j7。

## 不對齊的發現

### j1
引句:「`_nodehome_layout(all_paths, decl=())` 回四格,第四格是宣告」
佐證:file: `scripts/lumos:60539`(`_nodehome_layout` 只吃路徑清單)、file: `scripts/lumos:95301`(`_choice_is_test` 的 `extra` 是現成的選填參數載體)、file: `scripts/lumos:95465-95475`(skip_dirs 是獨立參數加獨立比對步驟,不進版面)。
說明:版面至今是檔案樹算出的資料,第四格把設定來的宣告塞進去。同一份宣告在風險掃描走 `decl` 參數,在選擇點與每支檔有家走版面,接手的人要記哪一道走哪一種。鄰居的做法是選擇點的略過資料夾另傳參數、另做一步比對。長度相容的加格方式有先例,但「版面裝設定」沒有先例。
⚠ 這裡不確定算不算第二種做法。要避開得讓判斷函式多一個明寫的 `decl` 參數,牽動八個 `_nodehome_layout` 呼叫端,我交編排者裁。暫判 minor。
severity: minor
blocking: 否

### j2
引句:「版面第四格(`_unseen_files` 把沒被看的檔分成測試與正式碼)」
佐證:file: `scripts/lumos:103673`(`_unseen_prep(rr, rng, deadline, decl)` 的 `decl` 是副檔名集合)、file: `scripts/lumos:103637`(`_unseen_decl`)、file: `scripts/lumos:103717`(`memo["decl"]`)。
說明:設計把「原始碼集宣告」也叫 `decl`,而且 `_scan_test_path`、`_kt_sit_path_ok`、`_stack_platform_excluded` 都加同名參數。同一支程式裡 `decl` 一個指副檔名集合、一個指原始碼集宣告,`_unseen_prep` 自己同時會碰到兩個。建議改名,例如 `srcset_decl`。
severity: minor
blocking: 否

### j3
引句:「多項命中時取段數最多的那一項」
佐證:file: `scripts/lumos:79405`(`_arch_target_split`:`_arch_target_rule_index` 取第一條命中,`review_roles` 同)、file: `scripts/lumos:95413`(skip_dirs 是任一命中)。
說明:既有的兩個「有種類衝突」的宣告都是第一條命中算數,設計改成最長前綴。
- 理由站得住:「整個模組是測試、其中一個資料夾是正式碼」很常見,而且寫反順序會安靜地放掉整個模組的檢查,方向危險。
- 但〈依據來源〉引 ESLint「越具體(後面)的蓋過前面」,ESLint 靠的是順序而不是具體度,這句引用跟設計的立論不吻合。
- 目標架構同樣有「節點對 none」的衝突,卻選第一條命中。
- 同一個設定檔裡兩種命中規則並存,說明文件要明講。
severity: minor
blocking: 否

### j4
引句:「同一次執行裡同一句只印一次,用模組層的集合 `_SRCSET_DECL_WARNED` 記(同 `_MODULE_CMDS_WARNED` 的寫法)」
佐證:file: `scripts/lumos:7059`、file: `scripts/lumos:7062`(`_stderr_is_real`)、file: `scripts/lumos:7219-7225`(`_module_cmds_warn_once` 只在標準錯誤是原本那一個時才記)、file: `scripts/lumos:103637`(`_unseen_decl` 會把標準錯誤收起來)。
說明:兩點小出入。
- 計劃說「同 `_MODULE_CMDS_WARNED` 的寫法」,卻沒提 `_stderr_is_real` 這道防護。標準錯誤被收起來的那次若也記下,之後該看到的人看不到。`_unseen_prep` 這條路徑正是這種情形。
- 既有三組宣告的警告(`_choice_changed`、目標架構)都沒有「講過一次」的集合,這份是新增。每次執行要經過五、六個入口,理由說得通,但建議把 `_stderr_is_real` 條件寫進計劃。
severity: minor
blocking: 否

### j5
引句:「放進既有的 `cfg` 字典的 `source_sets` 鍵」
佐證:file: `scripts/lumos:60408-60420`(`_nodehome_config` 回 `{mode, max_files, ignore, warnings}`,docstring 寫明讀「被檢查的那個版本」)、file: `scripts/lumos:61872-61876`(`cmd_home_check` 的 docstring 寫「設定…都從被檢查的那個版本讀」)。
說明:`cfg` 的內容整本都是被檢查那一版的,現在多一格是可信版本的。讀它的人看不出同一個字典裡兩格的信任來源不同,而且正好跟 docstring 反著來。建議改成獨立變數或在 docstring 與註解寫明。
另外 `_srcset_decl_from`(取可信版本加讀設定)是第三份「state 分辨」程式。`_arch_targets_at` 與 `_choice_skip_dirs_at` 各抄一份了,所以是鄰居本身的做法,⚠ 不判。
severity: minor
blocking: 否

### j6
引句:「這個鍵另外加兩條:任何一段的頭尾有空白算寫壞」
佐證:file: `scripts/lumos:95332-95344`(`_choice_skip_dir_ok` 沒有這條,` app/src/debug` 的開頭空白段會通過)。
說明:`dir` 的共用檢查抽成 `_config_dir_segs`,但頭尾空白與 NFC 重複兩條只加在新鍵。同一個設定檔裡兩個「資料夾」鍵的合法範圍不同。刻意不改 skip_dirs 是為了不動既有行為,可以理解,但要在說明文件寫明。
severity: minor
blocking: 否

### j7
引句:「Systems/android-e2e-acceptance」
佐證:file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md`(frontmatter `responsibility`:「src/ 下一層的原始碼集名分類…只看名字形狀」)。
說明:兩個小處。
- 〈同步清單〉沒有任何一條要改 android-e2e-acceptance(它在〈不做〉與〈依據來源〉出現,是「不讀宣告」),卻列在 `lands_in`。lands_in 應只列真有落點的筆記。要嘛補一行,要嘛拿掉。
- gradle模組認法 的 `responsibility` 寫「只看名字形狀」,現在要加設定宣告蓋過它,同步清單只寫「新增一節」,沒寫要改這句責任範圍。
severity: minor
blocking: 否

不對齊共 7 條,其中 major 0 條
