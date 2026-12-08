severity: minor

## 發現

### a1 採用文件測試另寫了一支取節函式,鄰居的測試是內嵌寫法
severity: minor
blocking: 否
引句:「def _csharp_arch_doc_section(text, title):」
file: `/Users/enzo/harness/lumos-csharp-l4-arch/scripts/test_lumos.py:117236`

- 新測試 `t_arch_template_csharp_doc_matches_switches` 與 `t_arch_template_csharp_doc_adoption_steps` 靠新函式 `_csharp_arch_doc_section` 取二級標題底下的內文。
- 鄰居 `t_arch_template_android_doc_matches_switches` 取同一個〈開關〉節時,是內嵌寫 `text.split("\n## 開關\n", 1)[1].split("\n## ", 1)[0] if "\n## 開關\n" in text else ""`。
- 後面「讀表格、抓旗標與選項」的 8 行迴圈,C# 那支也整段複製了一份。
- 同一份採用文件的同一個〈開關〉節現在有兩種取法。
- 目前沒有錯的行為。維護風險:日後〈開關〉標題或表格寫法改了,要改兩處。
- 我沒找到專案裡通用的「取 md 節」函式可以套。`_section_of` 在 `scripts/test_lumos.py:2790`,是取輸出的標記段,用途不同。
- 結構上沒有別的辦法,所以只列 minor,不是 major。

## 三問

**1. 分層與依賴方向:對齊。**
- 各棧的差異全收在 `_ARCH_TPL_STACKS`(`scripts/lumos:70500` 一帶)。
- `cmd_arch_template`、`_arch_tpl_args_error`、`_arch_tpl_render`、`_arch_tpl_inputs`、`_arch_tpl_print_preview` 都只查 `row[...]`,沒有 `if stack == "csharp"`。
- 我 grep 過,產生器本體沒有直接寫死棧名。
- 呼叫方向:`cmd_arch_template` → `_arch_tpl_inputs` → `_arch_tpl_scopes` / `_arch_tpl_scope_fit` / `_arch_tpl_targets` / `_arch_tpl_legacy`。棧別函式只經表被叫,沒有跨層直呼。
- 資料檔放 `scripts/templates/csharp-arch-target.md`,與 `android-arch-target.md` 同層,也加進 `_VENDORED_TREE_FILES`,註解寫法與鄰居一致。
- 資料檔檔頭的格式說明、佔位字清單、`=== frag` 說明、「改完跑 -k ...」的結尾句,都沿用 Android 那支的寫法。
- 採用文件放 `skills/lumos-project-notes/commands/target-arch-csharp-template.md`,跟另外三份 `target-arch-*-template.md` 同目錄。
- 圖譜筆記:新節點 `Systems/csharp-arch-template`,各棧共用的部分仍寫在 `Systems/android-arch-template`,摘要行前綴、`[出處:]`、`[因:]`、`[不選:]`、`[test:]` 的寫法沿用原有格式。

**2. 命名與錯誤處理:對齊,有一處可看的差異。**
- 離開碼一律走 `fail()` 印「擋下:…」到 stderr,rc 2。新函式都回「原因或 None」,跟 `_arch_tpl_args_error`、`_arch_tpl_scope_error` 同一型。
- Android 的訊息字樣由 `t_arch_template_android_rejects_bad_input` 釘住:一段範圍、`--node ""`、`--node none`。
- 函式名 `_csharp` 字尾已裁定。常數是 `_ARCH_TPL_CSHARP…`,函式是 `_arch_tpl_*`。
- 測試檔自己的輔助用 `_ARCH_TPL_CS_*` 與 `_arch_tpl_cs_*` 縮寫,正式碼用全名 `_ARCH_TPL_CSHARP…`。
  - 這一點在棧別表上方的註解和 `t_arch_template_cli_stack_table` 的名字檢查裡都明寫了。
  - 鄰居本來沒有規矩可對,所以不報,但編排者可以注意同一個 repo 裡有兩種縮寫風格。
- 情境名和規則編號沿用 DDD 範本的 A、T、G、D、N、P 六組。

**3. 第二種做法:只有 a1 一條,其餘沒有。**
- 字串跳脫:`_csharp_str_lit` 與既有的 `_kotlin_str_lit` 並列,各自的字面值規則不同,是同一族,不是重寫。
- 讀資料檔、取 git 追蹤檔、範圍檢查:都重用 `_note_template_fill`、`_lens_git`、`_arch_tpl_scopes`、`_config_glob_error`、`_path_special_chars`。
- `_arch_tpl_stack_mismatch` 不重用 `_RG_SRC_EXTS` / `_TG_SRC_EXTS` 的理由已寫在棧別表註解裡,而且那兩個常數只有 `.kt`、`.java`,沒有 `.cs`,所以也沒有現成的可用。
- 參數解析仍是同一個 `argparse` 子指令,開關旗標改成各棧聯集。
- 測試重用 `_arch_tpl_call`、`_arch_tpl_rule_lines`、`_role_git_repo`、`_load_lumos_inproc`、`_need_src`。
- 測試另寫的是 C# 專屬的臨時 repo、取檔、取函式名等輔助:`_arch_tpl_cs_repo`、`_arch_tpl_cs_funs`、`_arch_tpl_cs_files`。
  - 這些處理的是 C# 專屬形狀,Android 的對應函式不能直接用,所以不算第二種做法。
- `_arch_tpl_cs_dotnet_test` 的環境變數與 `scripts/lumos` 的 `_CHOICE_LANGS["csharp"]["run_env"]`(`scripts/lumos:84998`)是兩份各自寫死的字串。
  - 前者是測試自己直接跑 dotnet,後者是產品碼跑選擇點。
  - 講不出具體失敗場景,不報。
  - 編排者要不要抽成共用常數,我判不準,交編排者。

## 圖譜鏡頭

- 固定席節點:`Issues/vendored測試套件在消費端假紅`、`Systems/guard-kill`、`pitfalls-code-loop`、`lumos-cli-read`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`arch-alignment-lens`,以及超出上限只列名的那些。
  - 我判「不影響」。
  - 本次改動只動 `lumos arch-template` 一族函式、新資料檔,以及 `argparse` 的 `arch-template` 子指令區塊。
  - 沒碰那些節點的合約行所守的程式路徑,也沒改它們綁的測試。
  - 只有 `arch-alignment-lens` 是被說明性地補了一句。
- `_VENDORED_TREE_FILES` 新增一行,跟 `Issues/vendored測試套件在消費端假紅`、`lumos-cli-lifecycle` 的 vendored 相關內容有交集。
  - 寫法與緊鄰的 `android-arch-target.md` 那行完全一樣。
- 殘留索引那段是機器標示「算不出來」。
  - 我沒有去翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,那兩處不在我被派的材料範圍內。
  - 所以「問答有沒有換編號或改字重問」我沒辦法判,請編排者另行確認。

## 已驗與未驗

- 已驗:
  - `r1-pack-C.patch` 全部的 `scripts/lumos` 變更。
  - `r1-pack-T.patch` 的 helper、文件測試、CLI 測試與夾具展開那幾段。
  - `r1-pack-S.patch` 的前 140 行。
  - 資料檔檔頭 70 行。
  - 圖譜筆記的 `Systems/android-arch-template` 部分。
- 未驗:
  - `r1-pack-D.patch` 的計劃本文。
  - 資料檔後 800 多行的規則內容。
  - 沒有實跑 dotnet 或測試。

臨時目錄:我沒有建任何臨時檔。已照派工詞跑過那一整行字面刪除指令。
