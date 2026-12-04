severity: minor

整體判斷:推送閘本身沒有找到變鬆的形狀。有四條 minor,其中兩條是我自己實跑驗證的,另外兩條是讀程式推出來的。

固定席與角色卡:派工詞尾端的固定席段寫「鏡頭計算超時,沒附固定席節點」,沒有節點可逐條答。`LUMOS-ROLE-CARDS: on`,但沒有實際附前端或後端卡,這兩點都略過。

## 推送範圍逐形狀走查(特別注意那一段)

| 形狀 | 結果 |
|---|---|
| 新分支首推 | 同改動前,本來就問 push-range。 |
| 遠端舊值在本機找不到(force-push 後沒 fetch) | 掛鉤在 `pp_block_range_for` 第二行直接 `return 0`,維持 `pp_range_for` 的空樹範圍,沒有變鬆。 |
| 一般增量推送 | `_push_pick_base` 的分岔點都是舊值的祖先,回遠端舊值,與改動前相同。 |
| 合過主線再推 | 分岔點不是舊值祖先,取歷史最長的分岔點,範圍變大、不是變小(算的是兩點之間的樹差異,舊提交也被涵蓋)。 |
| force-push 且舊值找得到 | 分岔點仍是舊值祖先時回舊值,等於改動前的 `舊值..頂端`,沒有新增放鬆。 |
| 推標籤、刪除 ref | `pp_block_range_for` 第一行排除非 `refs/heads/*`;刪除在呼叫端被 `_lsha == _ZERO` 跳過。 |
| 一次推多個 ref | 每個 ref 各自問一次,互不影響。 |
| SHA-256 repo | 全零判斷 `0{40}(0{24})?` 與 `_ZERO_SHA_RE`、本機全零 `"0"*len(tip)` 都涵蓋 64 位。 |
| 分離 HEAD | `_codeloop_default_range` 走舊的 `_codeloop_default_base`。 |
| 只有 develop、沒有 main/master | 見 F3。 |

掛鉤新增的「簽出與被推版本不同」提醒,`bash -n` 通過;`read` 欄位對得上,刪除與標籤都排除了。

## Findings

### F1 本機 check 與 code-loop pass 的機械兩道只看還沒推的增量,比改之前窄
severity: minor
blocking: 否
file: `scripts/lumos:86686`(`_codeloop_default_range`)
引句:「old, remote = _codeloop_local_push_old(repo_root, branch, tip_sha)」

- 場景:feat 已推到 origin/feat(含 c1),之後又做 c2,再 `git reset --soft main` 壓成一個提交。`_push_range_start` 的分岔點(main 上的 base)是舊值的祖先,回遠端舊值,範圍變成 `origin/feat 的 c1..HEAD`。
- 實跑結果:`_codeloop_default_range` 回 `('fcabc5a…', 'fcabc5a…..HEAD', None)`。這個範圍只有 c2 的差異,c1 沒有被看到。
- 若遠端舊值正好等於頂端(全推過),起點等於頂端,check 直接放行。
- 影響:改動之前本機 pass 的 lint-new 與表態兩道看整條分支對主線,現在只看增量。
- 這點與計劃〈實務隱患〉明寫的「功能分支、遠端已有同名分支:變窄,跟推送一致」相符,而且推送閘對同一形狀本來就看增量,所以我判 minor。
- ⚠ 交編排者:本機 pass 還在說「範圍是跟主線的分岔點到 HEAD」(`_codeloop_pass_mech` 的訊息),字面與新行為對不上。

### F2 盲判樣板沒有帶後備分支,與 check 不一致
severity: minor
blocking: 否
file: `scripts/lumos:79862`(`_cmd_codeloop_bj_template` 裡 `cells = _kt_bj_read(repo_root, branch)`)
引句:「cells = _kt_bj_read(repo_root, branch, bj_raw, fallback=_cf if isinstance(_cf, str) else None)」

- 場景:A 分支有盲判票,B 用 `--carry --branch A` 帶表態,B 的情境題項目寫了 `carried_from: A`。
- check 讀盲判時沿用 A 的票,所以那幾段算已判。
- 盲判樣板在 B 上讀的仍是 B 自己的票(無 fallback),會把同一批段列成 missing,叫判定者重判。
- 這只是多花一次判定,不會讓沒判過的東西過關。

### F3 非 main 分支且沒有主線也沒有遠端時,本機 check 從空樹算(作者自報,已證實)
severity: minor
blocking: 否
file: `scripts/lumos:86686`
引句:「if start == _EMPTY_TREE_SHA:」

- 實跑:repo 只有 `develop`、HEAD 在 `feat`,`_codeloop_default_range` 回 `4b825dc6…..HEAD`(空樹)。
- 同一個 repo 在改動前 `_codeloop_default_base` 回 None,走「無 merge-base(fail-open)」放行。
- 結果:這種 repo 的本機 check 每次會把整段歷史當新增來掃,誤擋與耗時風險上升,方向是變嚴。
- 計劃〈本機 check 的變化〉只寫了 main 分支與「功能分支還沒推:同今天(分岔點)」,沒寫沒有任何主線的功能分支。

### F4 恆假的條件子句
severity: minor
blocking: 否
file: `scripts/lumos:86686`
引句:「if not branch or branch == "HEAD" or (tip_ref != "HEAD" and tip_sha != head):」

- 走到這句時,`branch` 只有在 `tip_sha == head` 才會被算出來。
- 所以 `branch` 有值時 `tip_sha != head` 恆假,第三個子句永遠不成立。
- 「版本不是 HEAD」的情形其實已被 `branch` 為 None 涵蓋。
- 這是死碼,也是 docstring 與條件的內部不一致,不影響行為。

## 其他逐項查證(未發現問題)
- **表態與留痕過期的原因句**:`_codeloop_record_valid_ex` 改點名後,`files` 為空、簿記資料夾裡有可執行檔或無副檔名 `#!` 檔,結果都與舊布林版一致。`_codeloop_bookkeeping_code` 的 `unknown` 語意也保留了。
- **證據行號平移**:舊答案沒有 `material` 欄時,carry 會清空 evidence 並加註記,這是計劃明寫的行為。
- **後備盲判票**:只在目標分支該段整段無票時沿用,以段身分(內容雜湊)為鍵,而且只跟一層,不會讓不同材料的票過關。
- **`carried_from` 驗證**:新舊互讀沒有問題。舊程式忽略多出的欄位;人手寫的 `carried_from` 要求那個分支在治理帳有表態紀錄。
- **reread-record 預設報告路徑**:`-report.md` 與項目檔同資料夾,沒有被其他 glob 當成項目檔撿到。
- **test-gap 類別與提示**:`_fix_changed_tests` 在隔離工作樹上走 `_walk_test_files`,結果與 `changed` 比對正確。

我只做了唯讀查詢與自己臨時目錄下的實驗,臨時目錄已用指定的整行字面指令刪掉。

總結:整份最高等級同檔首那一行
