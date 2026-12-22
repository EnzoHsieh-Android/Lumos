severity: minor

## 發現

1. **四欄行寫到一半,會被當成舊掛鉤的三欄行,憑空多出一筆「擋下」。**

   `_push_summary_rows` 只靠欄數分辨新舊格式。四欄行如果在第三個 tab 之前被截斷(例如磁碟滿造成部分寫入),剩下的內容剛好是三欄,就被當成舊掛鉤的 `blocked` 行:狀態詞變成閘名,閘名變成 ref。

   IANA 的 TSV 註冊寫明「Each record must have the same number of fields.」。成熟做法是欄數不對就丟掉。這裡同一支檔收兩種欄數,所以截斷的行過得了這道檢查。
   來源:https://www.iana.org/assignments/media-types/text/tab-separated-values

   引句:「三欄:閘名<tab>ref<tab>一句(主目錄落後時的舊掛鉤寫的,當成 blocked 照收,一句是翻好的句子)。其他形狀的行丟掉。」

   重現(在臨時目錄實跑):
   - 指令:`printf 'passed\tdoctor\t-' > b1`,再跑 `python3.14 scripts/lumos push-summary --blocks-file b1 --count 0 --refs 1 --repo <臨時 repo>`。
   - 輸出:「══ 這次推送共有 1 筆擋下(1 道閘)══ / 1. passed:- / … 全套測試這次沒跑(便宜的閘先擋下了)」。
   - 臨時 repo 裡有知識庫資料夾時,治理帳多一筆 `"gate": "prepush-summary", "kind": "blocked", "gates": ["passed"]`。
   - 這時掛鉤的 `_PP_BLOCKED` 是 0,照樣往下跑全套,所以畫面和帳都跟實際相反。

   ⚠ 我是直接餵檔案重現的,沒有造出真的磁碟滿讓掛鉤寫出截斷行。擋不擋不受影響。修法是:三欄行的第一欄如果是 `blocked`、`passed`、`skipped` 之一就丟掉。

severity: minor
   blocking: 否
   file: `scripts/lumos:88028`

2. **回退節的兩步,照字面用 `git revert` 做不到,第一步退完還會留下指向已刪測試的筆記。**

   回退節寫兩步各自「revert 對應提交」。但分支上只有一個提交 `6647b7c77`,掛鉤、lumos、測試總檔和筆記都在裡面。`git revert` 是以提交為單位反轉(「revert the changes that the related patches introduce」),沒辦法分兩步,只能改用 `git checkout <改動前> -- <檔>`。節裡沒給這個指令。
   來源:https://git-scm.com/docs/git-revert

   引句:「照下面兩步 revert 對應提交;退掛鉤與測試總檔的那一步要重新簽名」

   重現:臨時 clone 裡把 `scripts/hooks/` 與 `scripts/test_lumos.py` 換回 `969ff7a35`,lumos 留新版,跑 `python3.14 scripts/lumos doctor --ci`。
   - 回 0,所以不會擋。
   - 它列出 19 條 `[test:]` 指不到真測試。其中 `Systems/bound-tests-gate.md` 第 198–208 行有 12 條指向這次新增、第一步退掉的測試,例如 `t_prepush_hook_api_mismatch_blocks`、`t_push_gates_table_matches_hook`。
   - 那幾行筆記仍把握手和四欄擋下檔寫成現況。回退節沒叫人一起退或改筆記。

severity: minor
   blocking: 否
   file: `docs/lumos-toolchain-knowledge/Projects/拆掉推送掛鉤配舊版lumos的相容_計劃.md:220`

## 對照表

| 題目 | 世界怎麼做(網址) | 這份怎麼做 | 判定 |
|---|---|---|---|
| 1 版本握手 | pre-commit 用 `minimum_pre_commit_version` 要求最低版本(https://pre-commit.com/#pre-commit-configyaml---top-level)。lefthook 用 `min_version`(https://lefthook.dev/configuration/min_version ,頁面沒寫比較規則)。pre-commit 3.6.0 起先查版本再解析其他設定(搜尋摘要,https://pre-commit.com/)。Python 慣例用 2 表示命令列用法錯、1 表示其他錯(https://docs.python.org/3/library/sys.html#sys.exit) | 只認 ≥;握手排在所有閘之前;回 0 或 2 講「版本對不上」,其他非零講「跑不起來」;只讀標準輸出第一行 | 一致。若有東西污染第一行,會報成版本對不上,但訊息附了那一行,不同但無害。LSP 的版本協商和 stdout 污染:查了「Language Server Protocol stdout pollution … version negotiation」,沒找到可引的說明 |
| 2 pre-push 規格 | 每行四欄、以 LF 結尾;刪除時 local ref 是 `(delete)`、物件名全零;非零離開碼中止推送(https://git-scm.com/docs/githooks#_pre_push) | 先整批讀 stdin;刪除行跳過;沒有標準輸入記 skipped | 一致。`_ZERO` 固定 40 個 0,SHA-256 repo 的 64 個 0 對不上。這是改動前就有的寫法,`_PP_NREFS` 沿用它;我沒有在 SHA-256 repo 實跑 |
| 3 bash 陷阱 | 被訊號 N 結束時離開碼是 128+N(https://www.gnu.org/software/bash/manual/html_node/Exit-Status.html)。連續 tab 會併成一個;沒有結尾換行的最後一行 `read` 回假(https://mywiki.wooledge.org/BashFAQ/001) | 握手與彙總都接了中斷停下;掛鉤不再用 tab 讀回擋下檔;stdin 迴圈沒有 `\|\| [[ -n ]]` | 一致。git 一定以 LF 結尾,stdin 那項無害。`$( )` 吃 NUL、bash 3.2 與 5.x 差異:查了「BashFAQ trap EXIT … command substitution strips trailing newlines NUL bash 3.2」,沒拿到可引原文,本次改動也沒有看到會踩到的輸入 |
| 4 tab 紀錄檔 | 欄位不可含 tab,每行欄數要相同(https://www.iana.org/assignments/media-types/text/tab-separated-values) | 寫端把 tab 和換行換成空格;讀端只照換行切;同一支掛鉤循序寫,沒有同時寫 | 帶 tab/換行:一致。寫到一半:不同且有害(發現 1,minor) |
| 5 退版順序 | 相鄰版本要雙向相容,回退路徑要實測(https://kindatechnical.com/reliability-engineering/rollbacks-and-backward-compatible-migrations ,搜尋摘要)。`git revert` 以提交為單位(https://git-scm.com/docs/git-revert)。GitLab 那頁沒談回退順序(https://docs.gitlab.com/development/multi_version_compatibility/) | 分兩步,先退掛鉤與測試、再退 lumos,並記了 `-k` 子集實測 | 順序方向一致。操作寫法與筆記殘留有缺口(發現 2,minor) |
| 6 控制字元 | git 的 ref 名不准含 ASCII 控制字元與 DEL(https://git-scm.com/docs/git-check-ref-format) | 彙總走 `_esc_clean`;握手回顯先去掉控制字元並截到 120 字 | 一致。使用者已裁定外來文字回顯放行,不列發現 |

**沒做完的驗證:** 在「舊掛鉤加舊測試、新 lumos」的組合上,我另外跑了 `-k help`,69 passed、0 failed。`-k hook`、`-k prepush`、`-k gate` 在本席的時限內沒跑出結果,我中止了。所以計劃記的 `-k prepush` 698 passed,我沒有覆核到。本席的臨時目錄已刪除。

## 方向

**對。** 版本不夠就整次停下、講清楚要更新,不降級跑,跟成熟工具設最低版本的形狀相同。掛鉤的標準輸入與離開碼處理符合 git 的規格。
- https://pre-commit.com/#pre-commit-configyaml---top-level
- https://lefthook.dev/configuration/min_version
- https://git-scm.com/docs/githooks#_pre_push

總結:整份最高嚴重度為 minor
