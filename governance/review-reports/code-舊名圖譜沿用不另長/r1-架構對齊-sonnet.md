severity: minor

我只讀了 diff 與周邊程式。測試沒有重跑,`.lumos` 暫存目錄也沒建。下面 file:line 的行號是 `scripts/lumos` 現行檔裡的位置。

## 1. 分層與依賴方向:對齊
- 新函式 `_vault_rel` / `_slug_of_vault`(`scripts/lumos:37420`、`37428`)放在 `_expected_claude_body` 旁邊,是檔內的純函式。
- 它們只依賴 `Path` 與字串,沒有跨層直呼。
- 呼叫端 `run_doctor`(`3806`)、`_expected_claude_body`、`cmd_update`(`38271`)、`_scaffold_project`、`cmd_init`(`39773`)原本就各自拼路徑,現在改走這一對,依賴方向沒變。
- 和鄰居 `_vault_in`(`39835`)的關係是「各管一頭」。`_vault_in` 是從 repo 往下找出圖譜在哪;新的一對是 slug 和資料夾名互轉。兩者候選規則沒有重複。

**「第二種做法」那題(編排者特別要看的):**
- `_vault_slug_of`(`70135`)的輸入是 git 路徑字串,回的是帶尾碼的資料夾名,用途是推送前判「這個檔在不在圖譜裡」。
- `_slug_of_vault` 的輸入是檔案系統的 `Path`,回的是去尾碼的 slug,用途是拼回紀律區塊和 init 的目標路徑。
- 輸入、輸出、用途都不同。
- 兩者對 `docs/knowledge` 的回傳值確實不同(`"knowledge"` 對 `""`)。但 `_vault_slug_of` 的 docstring 已說明它回的是資料夾名而不是 slug,所以不算同一件事的兩套規則。
- 我另外 grep 了 `-knowledge`,看有沒有地方仍自己拼 `docs/{slug}-knowledge` 或自己去尾碼。
  - `39748`(`_slugify_vault`)是把 repo basename 正規化成 slug,不是從既有資料夾反推,屬於不同工作。
  - `76655`、`80035` 都只做 `endswith("-knowledge")` 的判斷,不拼路徑也不轉換。
  - 結論是沒有第二套拼路徑的做法殘留。
- 小提醒:`10154` 附近那段「`docs/{d}` 候選」自己拼 `docs/{d}`。它直接用目錄名,不經 slug,所以不屬於這一對的範圍。

## 2. 命名與錯誤處理:基本對齊,只有一條偏離
- 命名:底線開頭的私有函式,跟 `_vault_in`、`_slugify_vault` 一致。
- 沒有新增例外或印出方式。`cmd_init` 的印出沿用原有格式,只把 `docs/{slug}-knowledge/` 換成 `_vault_rel(slug)`。
- 偏離點是用空字串 `""` 當「舊名佈局」的特殊值(見 F1)。專案其他地方沒有這種哨兵值的做法,鄰居慣例是回 `None`(例如 `_vault_slug_of`、`_vault_in`)。
- 測試寫法與鄰居一致:
  - `_load_lumos_mod("lumos_legacy_core")` 取模組,直接覆寫 `mod._vendor_toolchain` / `mod._lumos_src`,`os.chdir` 之後在 finally 還原。這跟 `scripts/test_lumos.py:33992`、`34055` 一致。
  - `_upd_dry_fixture`、`_enf_suggestion`、`subprocess` 跑 tool 也是 `t_wire_suggestion_actually_wires_half_project` 一帶的既有做法。
- 筆記:
  - Issue 的 PITFALL 行格式(`[出處:]` `[根因:]` `[test:]`)沒問題。
  - `PRIOR-ART:` 與 `RETIRE-IF:` 兩行(patch 第 51–52 行)寫法和規範一致。
  - Systems/lumos-cli-lifecycle 的 WHY 行(patch 第 130 行)有 `[出處:]` `[因:]` `[test:]`,鍵齊全。

## 3. 第二種做法:沒有 major,有一條 minor
沒有自創鄰居已有的工具函式。唯一的疑點是哨兵值的選法(見 F1),我判為 minor。

## F1 用空字串當「舊名佈局」的哨兵值,跟專案的 None 慣例不一致
severity: minor
blocking: no
引句:「"docs/knowledge" if slug == "" else f"docs/{slug}-knowledge"」
file: `scripts/lumos:37425`
說明:
- 專案裡「沒有 / 不適用」的慣例是回 `None`(`_vault_slug_of`、`_vault_in`)。新的一對把 `""` 當成合法 slug,接手的人看到 `slug == ""` 得先讀 docstring 才懂。
- 結構是對的,沒有第二套轉換規則。docstring 已說明空字串不會和真 slug 撞,因為 `_slugify_vault` 空的時候回 `project`。所以只是命名慣例上的差異,不是結構錯誤。
- `_scaffold_project` 裡 `{slug or kg.name}` 也是這個哨兵值要多補一道的痕跡。

不對齊共 1 條,其中 major 0 條
