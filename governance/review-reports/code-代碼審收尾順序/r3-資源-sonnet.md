severity: minor

審查範圍是資源鏡頭,只看這一包(掛鉤與 `scripts/lumos`),在我自己的 `--shared` 副本上跑過實驗。副本已照指定整行指令刪除。固定席筆記我沒有逐篇讀,見最後的未驗範圍。

### F1 本機 check 在「沒有主線也沒有遠端」時,從放行變成整個 repo 掃描
severity: minor
blocking: 否

file: `scripts/lumos:86708`(`_codeloop_default_range`)
引句:「頂端已在主線上 → 起點當成版本本身(放行);判不了 → 起點 None(fail-open);空樹 → 這個 repo 的空樹(SHA-256 也對)。」

- **輸入:** 只有 `develop`、沒有 main/master、沒有遠端的 repo,在 develop 上跑無參數 `lumos code-loop check`。這正是作者自報的那一條。
- **走到哪:** `_codeloop_local_push_old` 回全零,`_push_range_start` 走 `_push_no_mainline`,回空樹起點。範圍變成 `4b825dc…..HEAD`,整個 repo 都算新改動。
- **修前,同一輸入:** 2.5 秒,印「無 merge-base(fail-open)」放行。
- **修後,同一輸入:** 在約 1900 個提交、`scripts/lumos` 9 萬行的這個 repo 上花 60 秒,而且擋下:「19 題效能檢核適用,表態不完整」。
- **同一路徑還有:** 全新本機 repo 只有 `main`、沒有遠端的情況。目前分支被排除掉,`code-loop pass` 的機械兩道也走同一支函式。
- **為什麼只給 minor:** 掛鉤對新分支首推本來就有同樣的空樹行為,而且這個形狀少見。
- **歸因:** 有證據的修復回歸,但屬於作者自報、計劃沒寫到的行為變化。
- **重現:** 兩版各跑一次上面的指令,結果如上。

### F2 本機預設範圍改成「相對遠端舊值」後,已推上去的分支 check 變成空放行
severity: minor
blocking: 否

file: `scripts/lumos:86893`(`_codeloop_guard_verdict` 裡接 `_dnote` 的那段)
引句:「mb, _dr, _dnote = _codeloop_default_range(repo_root, head_sha, "HEAD")」

- **輸入:** 分支 `feat` 的 HEAD 等於 `origin/feat`,主線在更早的提交。副本裡我用 `update-ref` 模擬遠端追蹤 ref。
- **走到哪:** 無參數 `code-loop check` 輸出「OK——可以推(tier=standard):merge-base == HEAD(無 branch diff)」。
- **修前:** 同一輸入算的是跟主線分岔點到 HEAD 的完整範圍,有實際分級工作。我讓修前版本跑了 180 秒仍沒跑完就停掉,所以沒有拿到修前的輸出。
- **影響:** 對已推過的分支,本機 check 與 pass 的機械兩道只看上次推送之後的增量。這符合計劃的「跟推送算出同一個起點」。如果編排者想保留「終審看整條分支」的用法,這裡就是缺口。
- **歸因:** 有證據的修復造成的行為變化。屬設計取捨,是否算缺陷需要編排者判斷,⚠ 交編排者。

### 資源鏡頭逐條結論(已驗與未驗)

**① 子程序**
- 新加的 git 呼叫都走 `_lens_git`,底層是 `subprocess.run` 加 timeout 20 秒。逾時與 Ctrl-C 時 run 會殺掉子程序,沒有孤兒。
- `push-range` 在掛鉤裡的回傳碼 128 以上仍由 `pp_stop_if_signaled` 接住。
- 殘留風險:`_push_range_start` 本機呼叫沒帶 deadline,逐單次 git 有 20 秒上限,但整體沒有總預算。只有 git 真的卡住時才會累加,沒有具體卡住的輸入,所以不列 finding。

**② 時間預算**
- 一般增量推送現在每個 ref 多跑 2 次 `push-range`:`pp_touched_file` 一次、逐 ref 迴圈一次。
- 單次實測約 1.25 秒(`scripts/lumos` 9 萬行,每次重新編譯)。`git push --all` 推 40 個分支約多 100 秒,掛鉤內沒有逾時。
- 沒有哪條正常操作因此被擋下。這是新增成本,不是錯誤行為,所以沒有列 finding。

**③ 記憶體與二次方工作**
- 治理帳為 23MB、12.7 萬行。盲判樣板路徑讀帳約 5 次(`_kt_bj_read` 兩次、`_codeloop_read_dispositions`,加 fallback 再折一次),兩次全帳掃描實測 0.025 秒、約 98MB,不是問題。
- `_fix_changed_tests` 整個 repo 走一次測試檔偵測,實測 0.36 秒,而且只在「標了已修但沒有改動」時才跑。
- `_codeloop_bookkeeping_code_files` 拿掉了「遇到第一支程式檔就返回」的短路,簿記資料夾下沒副檔名的檔案會全部送去讀首行。
  - 讀取成本類別修前就存在:當全部都是沒副檔名的檔時,修前一樣讀完。
  - `max_total_bytes` 沒設,所以上限是每支 1MB、總量不限。
  - 最壞情況沒有變壞,只是少了短路。沒有具體失敗輸入,不列 finding。

**推送範圍會不會變鬆**(逐形狀走程式,沒有逐形狀跑掛鉤)
- force-push 後舊值本機找不到:掛鉤在 `[[ "$1" =~ ^0{40}… ]] || git cat-file -e "$1" || return 0` 處提早返回,仍是空樹起算,不變鬆。
- force-push 後舊值找得到,最常見的是 amend:基底是舊值祖先,仍回舊值,跟修前相同。
- 重定基底到新主線:基底不是舊值祖先,範圍從新主線分岔點算,是修前舊值到頂端的超集。
- 合過主線再推:範圍是分岔點到頂端,是超集。
- 新分支首推、推標籤、刪除 ref、repo 只有 develop:行為跟修前相同。
- 分離 HEAD 推 `HEAD:refs/heads/x` 不會誤觸簽出提醒。
- 一個會放鬆的形狀:被推的頂端若已是主線候選的祖先(別人先合了),範圍變成 `頂端..頂端`,實質放行。這個形狀修前只在新分支首推時發生,現在一般增量推送也會。內容本來就在主線上,我判為合理,沒有列 finding。
- 在遠端名是網址(不是遠端名稱)的情形下,`_push_mainlines` 的「跳過被推那條」比對不到,但分岔點算出來仍是舊值,不變鬆。

### 修補鏡頭三問(`8ba10650…` 到 `f3465047…`)
1. **原問題修復效果:** 沒有逐案重跑 r2 案例,也沒有取得修前輸出,所以對各案「已修好」的判斷是未判定。
2. **修補處的正常、錯誤與相鄰路徑:** `_codeloop_default_range` 的三個呼叫端都已改成三元組解包,沒有漏改。「分離 HEAD」「版本不是 HEAD」路徑仍走舊 `_codeloop_default_base`。
3. **新發現同案例修前與修後:** F1、F2 的修前與修後如上。這兩條不是在 r2 修補範圍(`8ba10650…` 之後)出現的,而是第一輪就帶進來的行為變化,所以「修補造成」的歸因是未判定。

**未驗範圍:**
- 沒有實際跑掛鉤的多 ref、force-push、標籤形狀,只讀程式推演。
- 沒有逐篇讀 impact 清單裡的固定席筆記。
- 因為只拿到資源鏡頭的任務,沒有對圖譜合約逐條答「不影響」。

總結:整份最高 severity: minor
