severity: major

## b1、淺層複製下「沒有共同祖先」的訊息會講錯原因
severity: major
blocking: 是 不改的話,實作者會照 spec 把淺層複製(歷史被截斷)判成「兩條不相干的歷史」,審查席被導去查錯的方向。

- spec 段落:〈範圍〉1 與預期值表 S2。
引句:「第一組訊息含「共同祖先」,第二組訊息含「找不到」」
- 輸入:`git clone --depth 1` 的複製,再用 `git fetch --depth 1 origin side:side` 抓一條分支,範圍起點取 side 上的提交。
- 我跑的結果:`git merge-base side main` 回 rc=1,`git merge-base side origin/main` 也回 rc=1,輸出都是空的。這兩條分支其實有共同祖先,只是歷史被截斷看不到。
- file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:79676` 的 `_lens_trusted_ref` 只依 rc 是 1 還是其他,回 `no-common-ancestor` 或 `git-failed`。它分不出淺層造成的 rc=1。
- 照字面,淺層複製會得到離開碼 4、`base_not_mainline`,訊息寫「沒有共同祖先」。這是錯的。spec 把「找不到分岔點」一律當成孤兒分支那類情況,沒有處理淺層複製,也沒有要求先查 `git rev-parse --is-shallow-repository` 再換說明。
- 比現況:離開碼不變(舊程式也回 4),但舊訊息講「不在主線歷史上」,沒有斷言「共同祖先」。新訊息主動講了一個錯的因果,所以是變得更會誤導。

## b2、終點完全沒檢查,spec 的「各自有共同祖先」說法對不上程式
severity: minor
blocking: 否 不影響安全或放行判定,只是 spec 的文字與行為不符,實作者照做也不會做出壞系統。

- spec 段落:〈實務隱患〉第二條。
引句:「範圍兩端可以是互不相干的兩個分支上的提交,只要各自跟主線有共同祖先」
- 〈範圍〉1 只對起點(base)找分岔點。file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:90012` 的 `_evidence_pack_range` 從頭到尾沒有對終點(head)做任何主線檢查。
- 具體輸入:起點 B 在 side 分支上,終點 Y 在孤兒分支上(我建的 repo 裡 `git merge-base X main` 回 rc=1,孤兒分支與主線沒有共同祖先),範圍 B..Y。
- 照字面,這個範圍回 0,證據包照出。「只要各自跟主線有共同祖先」這個前提實際上沒有任何程式守著,孤兒終點照樣放行。
- 同理,終點比起點舊(反向範圍,例如同一條 side 分支上的 C..B)也會放行,產出的是反向差異。舊程式在起點不在主線時一律擋下,新規則把這類輸入也放進來,證據包檔頭看不出方向相反。spec 沒提。
- 建議:要嘛在 spec 補一句「終點不檢查」並移除「各自有共同祖先」的說法,要嘛補一道檢查。

## b3、本機主線落後於合併後的狀態時,「提醒」的文字會不準
severity: minor
blocking: 否 只影響一行提醒的措辭,證據包本身不變。

- spec 段落:〈範圍〉2。
引句:「起點不在主線上、跟主線的分岔點是哪一版(短編號)」
- 輸入:本機 main 停在 M1;起點是合併提交 mergeS,它比 main 新(main 是 mergeS 的祖先)。
- 我跑的結果:`git merge-base mergeS main`、`git merge-base C main`、`git merge-base B main` 都回 rc=0,輸出都是 M1。也就是起點比主線新時,「分岔點」就是主線頂端,不是分支真正分出去的那一版。
- 對照:main 已含這些提交時(`git merge-base --is-ancestor B main` 回 0),起點算「在主線上」,不會有提醒。
- 另外,file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:86193` 的 `_mainline_ref` 優先取 `main@{upstream}`。如果本機 main 有未推送的提交、起點正是其中一個,`--is-ancestor` 對 upstream 判 false,提醒會說「起點不在主線上」,但它其實在本機 main 上。這一點我只讀程式碼推論,沒有實跑。
- spec 沒說「在不在主線上」這一判斷要沿用現行的 `merge-base --is-ancestor`,也沒說起點比主線頂端新時提醒怎麼寫。實作者要自己猜。
- 另一個順序問題:S3 要求 B..B 回 2。spec 沒寫提醒要等到所有擋下判斷都過了才印,所以先印提醒再回 2 也符合字面。

## b4、只有遠端主線時仍擋下,spec 沒講清楚
severity: minor
blocking: 否 行為與現況相同,沒有退步,只是範圍沒講明。

- spec 段落:〈範圍〉1 與預期值表 S2 第二組。
引句:「把本機的 main 改名成別的、沒有 master,範圍 B..C」
- file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:86193` 的 `_mainline_ref` 只認 `main@{upstream}`、`master@{upstream}`、本地 `main`、`master`。只有 `origin/main`、沒有本機 main 的複製(CI 上常見的 checkout 方式)得到 None。
- 照字面,這種複製仍回 4,訊息「找不到」。S2 把它列為預期。分岔點其實算得出來,也就是 spec 的目標情境(分段開發)在這種環境下還是產不出證據包。
- 這不是退步。但 spec 的標題「證據包起點不必在主線」在這類環境下沒有達成,建議在〈範圍〉明講這是已知的不處理範圍。

## 已查過、無發現的歷史
- 合併提交當起點:`git merge-base mergeS main` 回 rc=0,正常。
- 標籤當端點:`_lens_full_sha` 用 `rev-parse --verify -q --end-of-options <rev>^{commit}`,會把標籤還原成提交,無問題。
- 兩端相同:回 2 的先後順序與 spec 一致。
- 孤兒分支當起點:`git merge-base X main` 回 rc=1,spec 預期回 4,吻合。
- 分離的 HEAD:`_evidence_pack_range` 不讀 HEAD,無影響。
- 主線有 main 也有 master:`_mainline_ref` 依固定順序取 main 優先,spec 沒改這點,無新增風險。
- `_lens_trusted_ref` 的四種原因碼在這個位置:
  - `no-base` 走不到。空樹不是提交,`_git_commit_exists` 在前面就擋下了,spec 的說法正確。
  - `no-mainline`、`no-common-ancestor`、`git-failed` 都可能出現,spec 的處置(回 4)一致。
  - 唯一的坑是 b1 講的:`no-common-ancestor` 在淺層複製下會誤報。

## 圖譜節點
- `Systems/證據包`:spec 只改 `_evidence_pack_range` 的範圍檢查,不碰證據包檔格式。這與節點宣稱的行為不衝突,但節點裡「起點不在主線回 4」那句要同步改,spec 〈範圍〉3 已寫。判不影響。
- `Issues/起點不在主線時證據包產不出來`:spec 要修的就是這張問題單,方向一致。

最嚴重的等級:major,blocking 1 條(b1)。
