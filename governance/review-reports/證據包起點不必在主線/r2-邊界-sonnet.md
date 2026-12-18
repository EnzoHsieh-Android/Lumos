severity: major

## b1 〈範圍〉3 的核對只比終點與起點祖先,證據包起點不在派工範圍上時仍會被附上
severity: major
blocking: 是 設計自己宣稱「貼錯輪照樣擋」,但實跑出來有一類輸入不會被擋,實作者照條文寫就會附上範圍外的證據。
- spec 段落:〈範圍〉3、S7
引句:「終點相同,而且起點相同、或派工範圍的起點是證據包起點的祖先」
- 設計沒有要求證據包起點本身在派工範圍上,也就是 `git merge-base --is-ancestor <證據包起點> <終點>` 要回 0。〈範圍〉1 只要求證據包起點跟主線找得到分岔點,所以證據包起點可以在另一條分支上。
- 實跑:建 repo,主線有 A。side 分支有 B、C。另一條分支 s2 從 A 開出,有 Z(新增檔 z)。
  - 範圍 Z..C:Z 跟主線的分岔點是 A,〈範圍〉1 會放行,並寫出證據包。
  - 派工範圍 A..C:`merge-base --is-ancestor A Z` 回 0,終點同為 C,〈範圍〉3 的核對通過,證據包被附上。
  - 但 `merge-base --is-ancestor Z C` 回 1。Z 不在 C 的歷史上。
  - `git diff --stat Z..C` 是 f、z 兩個檔(z 是反向刪除),`git diff --stat A..C` 只有 f 一個檔。
- 證據包裡有 z 這個範圍外檔案的告警、密鑰命中與「逐條必答」項目,卻被附進 A..C 的派工詞。
- 這也違反設計自己寫的「比派工範圍窄」。這份證據包涵蓋的內容不是派工範圍的子集。
- 「反向的證據包範圍」〈範圍〉1 已明說不處理,它也會以同樣方式通過。例如證據包 C..B、派工範圍 A..B,終點同為 B,A 是 C 的祖先。
- 修法是另加一條:證據包起點也要是終點的祖先,即 `is-ancestor <證據包起點> <證據包終點>` 回 0。這樣證據包才真的落在「派工範圍起點到終點」之內。S7 要補一組這樣的輸入。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87899`(現行 `_lens_evidence_read` 只比兩端相等,沒有任何祖先關係可借用)

## b2 S9 的輸入照字面造出來只能是反向範圍,「從分支提交建範圍」造不出符合條款的起點
severity: minor
blocking: 否 預期值仍能實現,但實作者與測試作者得自己猜怎麼建範圍。
- spec 段落:〈預期值表〉S9
引句:「在複製裡從抓得到的分支提交建範圍,起點的歷史接不到 main」
- 實跑:`git clone --depth 1 --no-single-branch -b main`。複製裡只有 main 頂端 M 與 `origin/side` 頂端 D2,各自是一個孤立的提交。
  - 要讓 `merge-base <起點> main` 回 1,起點只能是 `origin/side` 頂端。這時終點必須是複製裡另一個存在的提交,只剩 main 頂端,所以範圍是 side..main,是反向範圍。
  - 如果改成 main..side,起點 M 就是主線頂端,走「起點在主線上」的老路徑,拿不到 S9 要的「淺層」訊息。
  - 單分支淺層複製(預設 `--depth 1 -b main`)連分支提交都抓不到,提交存在檢查會先擋,回 `git_failed`。
- 實測 `merge-base D2 M` 回 1,`rev-parse --is-shallow-repository` 回 true,所以淺層訊息分支本身是可達的。
- 預期值表應寫明:用 `--no-single-branch` 複製,範圍是 `<side 頂端>..<main 頂端>`,並承認它是反向範圍。或者改用 `fetch --depth` 把分支抓到但不含分岔點的情形。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:90012`

## b3 淺層複製裡算得出分岔點時會照常放行,設計沒講
severity: minor
blocking: 否 行為合理,但條文只講淺層算不出的情形,實作者可能多寫一道「淺層就擋」。
- spec 段落:〈範圍〉1 淺層複製那一條
- 實跑:`--depth 3 fetch` 後 `git rev-parse --is-shallow-repository` 回 true,`merge-base side main` 回 0 並印出 M。
- 設計只說 merge-base 回 1 時才檢查是否淺層。實作應維持「回 0 就放行,不管是不是淺層」。條款可補一句,並補一個對照案例,免得被實作者過度套用。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:79676`

## 已查過、無發現
- 孤兒分支提交對 main:`merge-base` 回 1,`is-ancestor` 回 1。非淺層時走「沒有共同祖先」,符合 S2 與 S3 第二組。
- 相同提交 `is-ancestor A A` 回 0,反向回 1,無關分支回 1,不存在的物件回 128。「回 1 或 git 失敗都記 `range_mismatch`」涵蓋這幾種。
- 空樹當起點:`_git_commit_exists` 用 `sha^{commit}`,空樹不是提交,在更前面就擋掉,與設計說法一致。
- 合併提交當起點:分岔點是被併入的 main 頂端 M,與「起點比本機主線新時,分岔點就是主線頂端」一致。
- 起點等於終點的先後順序:現行程式是主線檢查先於 `empty_range`,與設計沿用的順序相符。
