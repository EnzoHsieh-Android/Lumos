severity: major

審查範圍是 r2-pack-code.patch,只含 scripts/hooks/pre-push 與 scripts/lumos。測試檔不在這一包,所以測試品質那一點沒審。

### F1 推非主線分支時,若分支合過主線,「合進來那一側」的認定失效
severity: major
blocking: 是
歸因:有證據的原有漏查。這處改動來自原始實作,不在修補差異裡:修前到修後 scripts/hooks 沒動。

file: `scripts/hooks/pre-push:72-73`
file: `scripts/lumos:78626-78640`(`_codeloop_merge_side`、`_merge_side_start`)
file: `scripts/lumos:86853`(`raw_range = diff_range`,掛鉤傳進來的 `_brange` 原樣當範圍)

引句:「[[ "$1" =~ ^0{40}(0{24})?$ ]] || git cat-file -e "$1" 2>/dev/null || return 0」

失敗場景(git-flow 形狀):
- 遠端有 main(m1)與 develop(d1)。
- feature 從 develop 分出,後來合進最新的 main,成為 fm。
- 在 develop 上 `merge --no-ff feature`,得到 T,然後推 develop,遠端舊值 old=d1,本機找得到。
- 改動前,一般增量推送範圍是 `d1..T`。`_merge_side_start` 的起點等於 p1(d1),合進來那一側(feature 的留痕)能被認出來。
- 改動後,`pp_block_range_for` 對舊值找得到的推送也問 push-range。`_push_pick_base` 發現分岔點 m1 不是舊值的祖先,就回 `m1..T`。`_codeloop_merge_side` 要求第一個母等於起點,這裡 p1=d1≠m1,所以回「合併提交的第一個母 … 不是推送範圍起點 …,不認合進來那一側」。
- 結果:原本能靠 feature 的審查留痕放行的推送被擋,要對合併提交重審。

重現(我建好該形狀的 repo,用 `ms.py` 呼叫 `_codeloop_merge_side`,輸入是同一個合併提交 T):
- 用修前掛鉤的範圍 `adca85bc..b5c0333f`:回 `(('adca85bc…','0208386b…'), None)`,認得出。
- 用修後 push-range 印出的範圍 `879b997c..b5c0333f`:回 `(None, '合併提交的第一個母 adca85bc 不是推送範圍起點 879b997c(主線那側不是推送前的現況),不認合進來那一側')`。

⚠ 我只驗到 `_codeloop_merge_side` 的回傳,沒有把整個推送閘跑到被擋。判斷是從 `_brange` 一路傳到 raw_range 的程式路徑讀出來的。
推 main 本身不受影響,因為被推的 main 不算主線候選,起點仍是舊值。
計劃第 106 行寫「合併提交認合進來那一側的路照舊」,這個形狀沒守住。t_prepush_incremental_main_merge_start 只測推 main。

### 三問
1. 原問題的修復效果:r1-repro.txt 與 r1-fix.json 的配對案例我沒跑。盲判樣板讀 carried_from 後備票這一處,我只讀了程式:`_cmd_codeloop_blind_judge` 的樣板路徑與 `_kt_sit_verdict_one` 都經 `_kt_bj_read(fallback=…)`,兩邊口徑一致。這一項標未判定,因為沒跑兩版對照。
2. 修補處的正常、錯誤與相鄰呼叫路徑:`_codeloop_default_range` 改成三元組後,三個呼叫端(77、878、86877 附近)都已同步,沒有漏改。`_codeloop_bookkeeping_code` 拆出 `_files` 版後,布林包裝已沒有呼叫端;只剩一個邊角差異:簿記資料夾裡同時有程式檔和讀不到的無副檔名大檔時,原因句由「動了代碼」變成「讀不到」,擋不擋不變。
3. 新發現 F1 在修前與修後:修補差異沒碰掛鉤,修前修後都是同樣結果,所以是原有漏查,不是修復回歸。

### 已逐形狀驗的主張(推送範圍沒有變鬆)
- force-push 且舊值找得到:舊值是起點,若所有分岔點都是舊值的祖先,起點就是舊值。這跟改動前的 `舊值..頂端` 一致,沒有少看。
- 重定基底到更新的主線:起點改成新主線頂端,涵蓋分支全部提交,只少算主線帶進來的別人改動。
- force-push 且舊值本機找不到:掛鉤在 `git cat-file -e` 處直接 return,走 pp_range_for 從空樹算,維持嚴格。
- 新分支首推、推標籤:行為沒變。
- 只有 develop、沒有 main 和 master:舊值找得到用舊值,全零從空樹算。
- 一次推多個 ref:每個 ref 各自算範圍。
- SHA-256 repo:全零用 `"0"*len(tip)`,空樹用 `_drift_empty_tree`,空樹編號兩種長度都對。
- 頂端已在主線上:回 `頂端..頂端`,範圍為空。這只發生在頂端本來就在主線上,沒有少看這條分支自己的改動。
- 本機預設範圍(`_codeloop_default_range`):分離 HEAD 或版本不是 HEAD 走舊的 `_codeloop_default_base`。
- 作者自報的「非 main、沒主線沒遠端時從空樹算」查證屬實:我在只有 develop、也只有 main 的本機 repo 實跑,兩種都回空樹起點,只會更嚴,不會更鬆。
- carried_from 後備票:段身分是 `sha256(檔, 材料原文, 列, 序號)` 的雜湊,同一個身分的材料必然一模一樣,不會拿別分支不同材料的票放行沒人判過的段。人手寫 carried_from 要求來源分支有表態紀錄。只跟一層,所以 A 帶到 B、再從 B 帶到 C 時 C 讀不到 A 的票,結果是偏嚴。
- 證據行號平移:舊紀錄沒有 material 欄時,證據會清空並加註記,舊紀錄第一次 --carry 要人重填一次。這是計劃明講的取捨,不算缺陷。
- 掛鉤的簽出版本提醒迴圈:讀欄位的方式正確,刪除 ref 與標籤都會跳過。

未驗範圍:測試檔、兩份手冊、筆記;固定席節點的合約行逐條答覆(掛鉤沒附固定席,`r2-impact.txt` 也沒逐條判)。我的臨時目錄已用編排者給的那行字面指令刪除。

總結:整份最高等級 severity: major
