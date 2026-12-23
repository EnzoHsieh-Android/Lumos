severity: major

**F1　`ledger cat` 用自己的方法找 docs 資料夾,跟寫入端不是同一套**

severity: major
blocking: 是

引句:「docs = next((d / "docs" for d in (here, *here.parents) if (d == root or root in d.parents)」

依據:
- **既有做法:** 寫帳端用 `find_vault(cwd)`(scripts/lumos:47542,底下是 `_vault_in`,47521)找到知識庫,再取 `env.vault.parent` 當帳本資料夾,例如 `cmd_canary` 的寫入。
- **這次新增:** 修補在 `cmd_ledger` 的 cat 分支(scripts/lumos:2807-2809)另寫一套。它往上找第一個「`docs/` 底下有該本帳檔或 `.ledger`」的資料夾,不看知識庫在哪。
- **後果:** 兩套會指到不同的帳。根目錄有知識庫,子資料夾只有一個散落的 `docs/.canary-log.jsonl` 時,重現如下:
  1. 建臨時 repo,放 `docs/p-knowledge/{Systems,MOC}/`、`docs/.canary-log.jsonl`(內容 `ROOT-real`)、`sub/docs/.canary-log.jsonl`(內容 `SUB-stray`)。
  2. 在 `sub/` 跑 `python3.14 <版本>/scripts/lumos ledger cat canary`。
  3. 修前 60dbe1b59 印 `ROOT-real`(rc 0);修後 cc2060a93 印 `SUB-stray`(rc 0)。
  4. 同一位置的寫入端 `find_vault(Path('.')).parent` 是根目錄的 `docs`。
- **影響範圍:** 只有在子資料夾裡手動跑 cat,或把 `--repo` 指到子資料夾時。`run_ledger.merged` 的現有呼叫端傳的是 repo 根,不受影響。
- **改法:** 改成 `find_vault(here)`,取 `.parent`,找不到或跑出 repo 才退回 `root/"docs"`。scripts/test_lumos.py:234995 附近的子資料夾夾具沒有放知識庫資料夾,要一起補。
- **歸因:** 有證據的修復回歸(上面第 3 步的兩版輸出)。

另有一種情況兩版都一樣,不另立條:子資料夾有知識庫但還沒有帳檔時,兩版的 cat 都印根目錄那本。

**三問**

1. **分層與依賴方向:對齊。**
   - `_ledger_tree` 改成呼叫既有的 `_ls_tree_items`(scripts/lumos:2554 → 62498),少了一份自寫的 ls-tree 解析。
   - 外部腳本仍經 `lumos ledger cat` 子程序讀帳(governance/autonomous_loop/run_ledger.py:18)。
   - `recount.py` 改用 `merged`,跟 `cd_fix.py` 同一條路。
   - 沒看到跨層直呼。

2. **命名與錯誤處理:對齊。**
   - `_cli` 把 `_LedgerDamaged` 併進既有的 `WriteBlocked` 出口(scripts/lumos:117751)。
   - `_format` 改用既有的 `_regular_own_fd` 與 `_read_fd_capped`(2847、2872)。
   - `merged` 讀不到就丟例外。`replay_weekly.py` 接住後記進 `errors`;`autonomous-loop.sh:266-273` 原本就有 `|| echo ''`,會記「算不出來」。
   - 規格閘推送檢查與 `code-loop skip` 的擋下離開碼,跟同函式既有寫法一致。
   - ⚠ 交編排者,不計條:`_book_append_verified`(2515)是帳本區唯一的 `_book_*` 名字,鄰居都是 `_ledger_*`。改名看起來是為了跟 rel-cascade 那本帳的 `_ledger_append`(42686)分開,但我沒有證據確認改名原因。
   - `_codeloop_print_dirty_bookkeeping` 的 docstring 還寫「沿用 `_BOOKKEEPING_FILES / _BOOKKEEPING_DIRS`」,實作已改用 `_ledger_book_file`。這是註解過期,不列。

3. **第二種做法:不對齊 1 條(F1,scripts/lumos:2807 對照 47542)。**
   - `_ledger_book_file` 重用了 `_LEDGER_SEG_RE`。
   - `_ledger_enable` 重用了 `_porcelain_z_paths`。
   - `BrokenPipeError` 的處理在專案裡沒有同型的既有做法。110315 那個是子程序轉印管線,情境不同。

**複看三問**

1. **原問題的修復有什麼行為證據?**
   - 修後跑 `python3.14 scripts/test_lumos.py -k t_lsplit`:236 過、0 失敗。
   - `python3.14 scripts/test_autonomous_loop.py -k test_damaged_ledger`:1 支通過。
   - 整個 `docs/.ledger` 不在磁碟、git 裡還有時:`merged` 修前回 0 行,修後丟 `RuntimeError`;`ledger cat` 兩版都擋下。
   - 我沒有把新測試拿到修前原始碼上跑紅,也沒有逐條驗待驗案例清單。
2. **修補處的正常、錯誤與相鄰路徑是否仍成立?** 上述測試通過。除 F1 的子資料夾讀帳路徑外,我沒看到一致性問題。找 bug 不是本席範圍。
3. **新發現的案例修前修後各是什麼?** F1:修前 `ROOT-real`,修後 `SUB-stray`。

**固定席節點**

| 節點 | 會不會被這份改動破壞 |
|---|---|
| Issues/code-loop守衛main-direct盲區 | 不會。掛鉤只多一個放行時轉印的樣式。 |
| Systems/autonomous-iteration-loop | 不會。`merged` 改丟例外,兩個自動呼叫端都有接。 |
| Systems/bound-tests-gate | 不會。合約測試那條判定沒動,只把帳壞檢查擴到 `skip`。 |
| Systems/lumos-cli-read | 不會。search 的 superseded 濾網沒動。 |
| Systems/guard-kill | 不會。修補沒改 `guard kill` 的離開碼與 JSON 輸出路徑。 |
| Systems/測試假綠形態 | 沒看到破壞。子集全綠,但我沒有逐支核新測試的前置斷言。 |
| Systems/cross-family-audit | 不會。牽連的腳本在這次修補裡沒有改行為。 |
| Systems/pitfalls-code-loop | 不會。簿記豁免仍看 `_BOOKKEEPING_DIRS`,只有印提交清單那段收嚴。 |

超出上限、只列名的節點依派工詞不答。

**其他**
- **新增殘留:** 沒有。`governance/residual-index.json` 在 d5410f43f..cc2060a93 沒有改動;diff 裡沒有任何 `residual-ask` 列,所以沒有合約要逐條答。
- **表態記錄:** 沒有 `status=tension` 的題。
- **python-idioms:** 審查席不能呼叫 Skill,這份慣例沒有讀。
- **臨時目錄:** 我自己那一層已刪。工作樹的 `git status` 跟開工時相同。

不對齊共 1 條,其中 major 1 條。

模型 ID:claude-sonnet-5-6
