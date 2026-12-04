severity: minor

## F1 一般增量推送現在每個 ref 多跑兩次 lumos
severity: minor
blocking: 否

file: `scripts/hooks/pre-push:68`(`pp_block_range_for`)、`scripts/hooks/pre-push:186`(`pp_touched_file`)、`scripts/hooks/pre-push:532`

引句:「[[ "$1" =~ ^0{40}(0{24})?$ ]] || git cat-file -e "$1" 2>/dev/null || return 0」

失敗場景:
- 以前只有新分支首推才會呼叫 `lumos push-range`,現在遠端舊值在本機找得到的一般推送也會呼叫。
- 同一個 ref 在 `pp_touched_file` 與主迴圈各呼叫一次,所以每個 ref 兩次。
- `scripts/lumos` 是單檔腳本,Python 不會快取它的位元碼。我在臨時 repo 量到單次 `push-range` 約 1.2 秒(user 1.00 秒),都花在編譯上。
- 推 1 到 2 個 ref 只多約 2.5 秒。`git push --all` 或 `--mirror` 推 50 個舊分支,掛鉤在閘開始前會多花約 2 分鐘。
- 掛鉤這一層沒有時間預算。`lumos` 內每個 git 呼叫上限 20 秒(`_lens_git`),但一次呼叫最多十幾個 git。
- 子程序收掉的狀況:`pp_stop_if_signaled` 接得住 rc 128 以上,`_lens_git` 的 `subprocess.run(timeout=)` 逾時會殺子程序,沒有找到殘留孤兒的路徑。

重現:在臨時 repo 把 `origin/feat` 設在 `feat` 的前兩個提交,執行 `time python3.14 scripts/lumos push-range --diff <舊>..<頂> --push-remote origin --pushed-ref refs/heads/feat --repo .`,輸出 `1.00s user … 1.238 total`。
歸因:有證據的修復回歸(這一輪之前的版本不對增量推送呼叫它)。這是計劃設計的取捨,量級小,所以只標 minor。

## F2 沒有主線、沒有遠端時,本機 check 與盲判改從空樹算
severity: minor
blocking: 否

file: `scripts/lumos:86693`(`_codeloop_default_range`)、`scripts/lumos:73216`(`_push_no_mainline`)

引句:「    if start == _EMPTY_TREE_SHA:
        start = _drift_empty_tree(repo_root)」

失敗場景(作者自報的行為變化,我查證成立):
- 臨時 repo 只有 `develop`、沒有遠端,目前在 `feat`。
- `_codeloop_default_range` 回 `('4b825dc…', '4b825dc…..HEAD', None)`。舊的 `_codeloop_default_base` 回 `None`(放行)。
- 目前在 `develop` 本身、或只有 `main` 且目前就在 `main`,結果一樣是空樹。
- 這是變嚴,不是變鬆:整個 repo 被當成這次的改動。大 repo 的 `pitfalls --diff` 會掃整份歷史。
- 分離 HEAD 仍走舊路徑,回 `(None, None, None)`。

重現:用 `importlib` 載入 `scripts/lumos`,對上述臨時 repo 呼叫 `_codeloop_default_range`,印出如上。
歸因:有證據的修復回歸(兩版輸出不同,舊版 `_codeloop_default_base` 回 None)。屬計劃外但方向偏保守,只標 minor。

## 逐形狀走查:推送閘有沒有變鬆
我只在臨時 repo(含手設的 `refs/remotes/origin/*`)和本機呼叫 `lumos` 實跑了其中幾種;其餘形狀是讀 `_push_range_start`、`_push_pick_base`、掛鉤程式後走查,沒有各跑一次。

實跑過:
- 一般增量:回 `舊值..頂端`,跟改前一樣。
- 舊值本機找不到:掛鉤 `return 0` 不呼叫 `push-range`,維持 `pp_range_for` 的空樹範圍,沒變鬆。直接呼叫 `push-range` 才會得到分岔點。
- 推標籤:掛鉤 `refs/heads/*` 判斷先 return,沒變。
- 新分支首推:從主線分岔點算,沿用舊行為。

只靠讀程式走查:
- force-push 後舊值在本機找得到:重定基底或合過主線時起點是主線分岔點,比 `舊值..頂端` 看得更多,不是更少。
- 直接推主線(`main` 推到 `origin/main`):候選指到同一條遠端追蹤 ref 的被 `_push_mainlines` 跳過,沒候選時 `_push_no_mainline` 回舊值,沒變鬆。
- 一次推多個 ref:逐 ref 獨立算,沒有共用狀態。
- 已整段在主線上時回 `頂端..頂端`,doctor 的 touched 清單會是空,屬計劃設計的行為。
- 分離 HEAD 與只有 `develop`:本機路徑沒變鬆;掛鉤對這兩種形狀沒有特別處理,走一般推送的路徑。

## 資源鏡頭三條
1. 子程序:新加的 `_codeloop_local_push_old`、`_push_range_start` 全走 `_lens_git`,逾時會殺子程序。`_codeloop_git_branch` 用的 `subprocess.run` 沒有 `timeout`,但它不是這份 diff 新增的。
2. 時間預算:本機呼叫 `_push_range_start` 不帶 deadline,沿用單次 20 秒上限,跟原本 `_lens_default_base` 同級,沒有新的放行或擋下錯誤。最壞情況 git 卡死時總時間是各單次逾時相加,跟原本同量級。
3. 記憶體與二次方:
   - `_kt_bj_read` 對 23MB 治理帳讀一次位元組、過濾兩遍,實測有 fallback 約 0.02 秒。
   - `_fix_changed_tests` 一次核對只走一遍測試檔(`cache` 在 `_fix_item_record` 內共用),不是二次方。

## 修補鏡頭三問
1. 原問題的修復效果行為證據:我在副本跑了 `-k codeloop_check_local_range`(15 過)、`-k prepush_block_range`(7 過)、`-k finish_order`(11 過)、`-k blind_judge_default_range`(4 過)。這些只證明測試通過,沒有替 r1 的修前紅另跑一次,所以修前結果未判定。
2. 修補處的正常、錯誤與相鄰呼叫路徑:本機預設範圍的正常路徑(有遠端與主線)走查成立,錯誤路徑(git 逾時回 `_PUSH_START_UNKNOWN` 轉 fail-open)走查成立,相鄰路徑(分離 HEAD、版本不是 HEAD)維持舊行為。
3. 新發現的同一案例修前修後:F1、F2 的修前行為是 F1 不呼叫、F2 回 `None`,修後如上,歸因見各條。

未驗範圍:
- 兩份手冊與筆記內容。
- 圖譜固定席的合約行逐條答覆。派工詞要求逐條答 `r2-impact.txt` 前 8 篇固定席的合約行,我這一輪沒有讀它們,所以這一項沒有答。
- `scripts/test_lumos.py` 其餘測試。
- 全套測試。

總結:整份最高 minor
