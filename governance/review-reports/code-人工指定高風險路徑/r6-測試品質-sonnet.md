severity: major

## t1 補讀有一版「讀不懂」又碰上另一類 git 失敗時,往嚴倒的那一步沒有測試守
severity: major
blocking: 是 該升 high 的改動靠一行沒人測的呼叫才升級,拿掉那一行測試全綠,實際會判成 standard(放行該過最高級審查的改動)
引句:「讀可信版本的宣告檔時 git 失敗 → 改看終點那一版(有清單 → high、不逐條比)」
- 這是修補造成的:`_risk_paths_partial` 是這一輪新增 `err` 參數、搬出來的函式。它開頭那行 `_risk_paths_unreadable_up(res, names, lost)` 負責把「補讀的某一版讀不懂」(`_bad_src`)升成 `_up=unreadable`。
- 改壞:把那行改成 `if not res.get("_bad_src"): _risk_paths_unreadable_up(res, names, lost)`,也就是補讀版讀不懂時不再在這裡升級。
- 我另寫了一支臨時測試造這個狀態,在我自己的臨時複製裡跑:
  - 本機 main 落後在沒有宣告檔的提交。
  - `refs/remotes/origin/main` 那版的宣告檔是 `{壞`。
  - 分支改付款那支檔。
  - 另一類補讀(`_risk_paths_pushed_boundary`)被換成回 `([], "decl-git-failed")`。
- 原版程式回 high,理由是「讀不懂的是主線頂端 … 那一版,當成改到」。改壞後回 `standard`,`risk_paths` 是 `{'state': 'missing', 'why': 'git-failed', 'ref': 'HEAD', …}`,跟沒有宣告檔的專案沒兩樣。原因是 partial 沒升就退到「只看終點那一版」,終點那版沒有宣告檔。
- 作者新增或改過的測試對這個改壞全沒紅。我對它跑了六支:
  - `python3.14 scripts/test_lumos.py -k t_risk_paths_fork_kept_when_extra_fails`:9 passed, 0 failed
  - `-k t_risk_paths_extra_category_fail_keeps_others`:6 passed, 0 failed
  - `-k t_risk_paths_union_mainline_tips`:42 passed, 0 failed
  - `-k t_risk_paths_union_range_start`:27 passed, 0 failed
  - `-k t_risk_paths_union_always_tip_unreadable`:5 passed, 0 failed
  - `-k t_risk_paths_extra_unreadable_over_missing`:5 passed, 0 failed
- 為什麼這個缺口是真的:
  - 讀不懂補讀版(S57、S61、S50)的測試,補讀都是全成功,走的是 `err` 為空的正常路徑。
  - 補讀失敗的測試(S67、S53、S72)讀不懂的都是主要那一版,或補讀版是好的。
  - 沒有一支把「補讀版讀不懂」和「另一類補讀失敗」同時造出來。
  - 完整移除那行時 S67 的「分岔點那版讀不懂、補讀失敗」會紅,所以只蓋到主要那一版這一半。
- 建議補一支:主線頂端讀不懂,加上遠端已有的提交那一類回失敗(或遠端分支頂端超過上限),斷言 high、理由含「讀不懂的是主線頂端」。「算不出分岔點」那一路(`lost` 為真、靠 `_bad_src` 升級)也要各補一組。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81873`(`_risk_paths_partial`)、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81866`(`_risk_paths_unreadable_up`);測試缺口在 `/Users/enzo/harness/lumos-risk-paths/governance/review-reports/code-人工指定高風險路徑/r6-pack-tests.patch:2054`(`t_risk_paths_fork_kept_when_extra_fails`)與 `:1809`(`t_risk_paths_extra_unreadable_over_missing`)之間

## t2 這 46 支測試單程序跑要 8 分 40 秒,最慢一支 35.8 秒
severity: minor
blocking: 否 目前都過,只是離單支 180 秒上限的餘裕在慢機器上會縮
引句:「def t_risk_paths_union_mainline_tips():」
- 我在臨時複製裡跑 `python3.14 scripts/test_lumos.py -k t_risk_paths_`(會多跑到我自己加的探針,它們名字不同、沒被選中),結果是 480 passed, 0 failed,`8:40.98 total`,系統時間 374 秒。
- 最慢 5 支:`union_mainline_tips` 35.8 秒、`union_range_start` 27.9 秒、`declared_hit_goes_high` 27.2 秒、`file_shapes` 26.3 秒、`hit_check_budget` 24.7 秒。
- 原因是多支測試用 `_rkp_run`(一趟差異收集一百多次 git)。
- 建議:能改用 `_rkp_quick` 的盡量改。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/governance/review-reports/code-人工指定高風險路徑/r6-pack-tests.patch:1288`

## 已查過、無發現
- **作者說的新判斷與測試對得上**:我另外改壞下列各處,都有對應測試翻紅,用 `-k` 跑單一測試名確認。
  - `_risk_paths_partial` 整行拿掉 `_risk_paths_unreadable_up` → S67 兩條紅(只蓋到主要那一版,見 t1)。
  - `_risk_paths_partial` 回傳條件拿掉 `or res.get("_up")` → `fork_kept_when_extra_fails` 兩條、`union_always_orphan_second_push` 一條紅。
  - `_risk_paths_extra_refs` 的超過上限優先改成 `errs[0]` → S72 紅。
  - `_risk_paths_listed` 拿掉照物件編號去重 → S71 兩條紅。
  - `_risk_path_norm` 的 `**/` 補法拿掉 → S74 四條紅。
  - `_risk_paths_partial` 的趨嚴比對改成只比補讀版(`extra_pats`) → S67 四條紅。
- **宣告檔種類**:主線頂端的宣告檔是子模組時,我造了一個臨時案例,`cat-file --batch-check` 照樣列出物件編號、被讀成「不是一般檔案」,判 high,沒有被篩掉。符號連結與資料夾走同一條路。
- **清單檔名對照**:計劃裡 46 個 `[test:t_risk_paths_…]` 在 patch 裡都有定義,反過來也沒有多出來的。預期值表 S1–S74 的每一列輸入都有被造出來。
- **輔助函式**:`_rkp_index_put` 的成敗在關鍵前置有檢查。`_rkp_run` 不吞例外,例外會直接穿出。沒看到 `subprocess.run` 失敗被當成通過的地方。
- **平台差異**:macOS 和 Linux 的 Unicode 正規化(NFD/NFC)用 `update-index --index-info` 從標準輸入給路徑來繞;`chmod(0)` 那組在 root 下略過;`mkfifo`、符號連結在兩邊都能用。
- **暫存目錄**:`tempfile.mkdtemp` 造的 `gctl-rp-shallow-*`、`gctl-rp-outside-*` 沒人刪,跟既有的 `_role_git_repo` 一樣,沿用慣例所以不列為發現。
- **圖譜固定席節點**:這次沒附,無逐條回答。

我的臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r6-測試品質` 已刪(`lsof +D` 確認沒有程序開著),沒動 `/Users/enzo/harness/lumos-risk-paths` 裡任何檔。
