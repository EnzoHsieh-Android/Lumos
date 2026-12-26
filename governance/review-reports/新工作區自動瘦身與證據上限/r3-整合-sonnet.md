severity: major

## F1 別的專案跑 `evidence clone` 時,複本需要的 `post-checkout` 沒有來源
severity: major
blocking: 是,會做出切到舊提交後證據不放回的複本,或指令在別的專案做不出來
引句:「複本自己的掛鉤資料夾放一份 `post-checkout`,並把複本的掛鉤路徑明確指到那裡」

- **問題**:範圍 2 規定這支掛鉤「只在 Lumos 自己的 repo 用,不隨工具安裝到別的專案」。範圍 9 又說「模組隨工具安裝,別的專案開了開關就有上限與複本指令」。範圍 10 改的派工範本是全域技能,別的專案的審查員也會照著跑 `lumos evidence clone`。
- **缺口**:別的專案跑的若是自己那份 `scripts/lumos`,旁邊沒有 `scripts/hooks/post-checkout`。spec 沒寫這份要從哪裡拿,也沒寫拿不到要不要擋。
- **具體例**:在消費專案跑 `lumos evidence clone /tmp/x`,再於複本 `git checkout <舊提交>`。沒有掛鉤放回證據,舊程式在瘦的工作樹上照跑,就是名詞節講的「安靜給錯答案」。S9 只要求複本切到舊提交時證據放回,沒涵蓋這個情境。
- **佐證**:`scripts/lumos:45517` 的 `_VENDORED_TOOLKIT` 與 `_VENDORED_TREE_FILES` 是消費專案拿得到的全部檔案。
- **修法**:擇一。
  - 掛鉤內容放進 `evidence_slim.py`,由 `clone` 寫出,並加一支測試比對它與 `scripts/hooks/post-checkout` 一致。
  - 找不到掛鉤來源就擋下 `clone`,什麼都不建,同時把範圍 9 與範圍 10 改成只限 Lumos 本身。

## F2 `doctor` 補取用的樣式規則會讓之後併進來的新迴圈寫到磁碟,S3 在平常使用下不成立
severity: major
blocking: 是,條款與機制跟現有補取模組矛盾,照寫的測試只會在剛開的工作區通過
引句:「當併主線或變基帶進新迴圈,系統應從頭就不把它們放到磁碟,git 狀態乾淨」

- **問題**:現有補取對「每個迴圈都要某種檔」是寫樣式規則(`scripts/evidence_sparse.py` 的 `_add`:`/{ROOT}/*/{g}`),寫進去就一直留著。樣式對未來的新迴圈同樣有效。
- **觸發點**:`scripts/lumos:118611` 起的 `EVIDENCE_NEEDS` 裡,`doctor` 要 `*intake*.md` 與 `cap-retro.json`,`finding-rules stats` 要 `*.md` 與 `r*-fix.json`。推送前掛鉤每次都跑 `doctor --ci`(`scripts/hooks/pre-push:556`)。所以推過一次的工作區,規則就不再是「固定兩行」。
- **實測**(臨時 repo,git 2.54):
  - 步驟:`sparse-checkout set --no-cone '/*' '!/governance/review-reports/*/'`,再 `add` 上述 `*intake*.md` 與 `*.md` 兩條,然後 `merge main`(帶一個新迴圈)。
  - 結果:`newloop/r1-intake.md` 與 `newloop/r1-seat.md` 出現在磁碟,只有 `other.txt` 沒出現;`git status` 乾淨。
- **影響**:
  - 白話、基本規則、S3、預期值表 S3 列的「兩次新迴圈都不在磁碟」都只在還沒跑過這兩支指令時成立。
  - 目前版本庫裡 intake 加 cap-retro 約 9.6 MB,全部 `.md` 約 97 MB。一次 `finding-rules stats` 之後就接近 240 MB,並隨新迴圈繼續長。這與「用久了、併了主線之後也不會慢慢長回去」衝突。
- **修法**:擇一。
  - 樣式類補取改成展開當下缺的實際檔名,寫逐檔規則。這要改 `_add`,也要處理目錄模式。
  - 改寫 S3 與名詞節,承認這幾種檔會跟進來,另給大小上限,並讓 S3 的測試在跑過 `doctor` 與 `finding-rules stats` 之後再併主線。

## F3 S16 要求雲端也查標籤,範圍 8 說雲端不查標籤
severity: minor
blocking: 否,文字矛盾
引句:「只防不小心:把大檔放到證據資料夾以外,只有工作區總量那一條管得到;雲端不查標籤。」

- **問題**:S16 寫「兩邊都叫到大小上限,擋下時真的擋,標籤也查」,預期值表 S16 列寫「標籤那條路也有」。實作者分不出 `ci.yml` 的 `security_tag` 工作要不要加這一步。
- **修法**:S16 改成「標籤由推送前掛鉤查」。

## F4 範圍 3 沒寫提交前那道要排在哪裡
severity: minor
blocking: 否,只是位置沒寫明,但應補上
引句:「git 不叫掛鉤的路(`git reset`、變基停在舊提交上)與放回來失敗的,由提交前與推送前掛鉤擋」

- **問題**:範圍 7 寫明要排在提交前掛鉤所有提早結束之前,推送前也寫了要在版本握手之前,提交前的舊提交檢查卻沒寫。
- **具體例**:`scripts/hooks/pre-commit:51`、`:57`、`:293`、`:297` 與 Gate 2 都會提早 `exit 0`。放在它們後面,舊提交狀態下只改文件的提交會放行,S19 沒達到。
- **修法**:寫明跟範圍 7 同一位置,S19 的測試用只改文件的提交。

## F5 「12 道」的現行說明不在要改的清單裡
severity: minor
blocking: 否,筆記與手冊過期
引句:「新的閘:閘名表、推送掛鉤的閘清單與」

- **問題**:範圍 9 只列了測試裡寫死的道數,範圍 10 只補手冊的三段。
- **佐證**:`grep -rln "12 道"` 命中 `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md`、`skills/lumos-project-notes/reference.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md`。`bound-tests-gate` 不在 `lands_in`。
- **修法**:把這三處列進範圍 9。

## F6 舊版消費專案的卸載指令配新來源,仍會刪掉專案自己的 `post-checkout`
severity: minor
blocking: 否,要舊的隨附 `lumos` 加上 `--source` 指向新來源才會發生
引句:「卸載現在會照來源資料夾逐檔刪,不改的話會刪到專案自己的 `post-checkout`。」

- **問題**:只改新版不夠。還沒 `lumos update` 的消費專案跑自己的舊 `scripts/lumos deinit`,`_deinit_remove_vendored`(`scripts/lumos:45360` 起)仍用 `rglob` 掃來源的 `scripts/hooks`,新增的 `post-checkout` 會讓它刪掉同名檔。S22 只能驗到新版。
- **修法**:至少在隱患節寫明這個限制。要根治,就不要把這支掛鉤的原始檔放在舊版會掃的位置,例如由安裝步驟在 Lumos 本身生成。

## 逐節與接點核對(無其他 finding)
- **白話、需求、重述、為什麼、裁示、不做、依據來源、回退**:已讀,無 finding。
- **補取模組**(逐檔補、寫新迴圈、整體統計):在固定兩行規則下實測,樣式規則能取回既有迴圈的檔;`check-rules` 能認出不在範圍的迴圈;新迴圈手寫檔 `git add -n` 回 1。問題只有 F2。
- **登記點**:範圍 9 已涵蓋工具清單、指紋常數、3.9 語法檢查、閘名表、中斷清單、介面版本。`t_vendored_file_list_matches_what_install_ships` 會因新掛鉤變紅,範圍 2 的「逐檔比對」已涵蓋。
- **雲端**:`gates` 工作沒有 `if`,新步驟不加條件就會在合併請求與推主線都跑。
- **推送前掛鉤順序**:秘密掃描那一段分支與標籤都會走到,照它寫可行。
- **設計審與代碼審手冊的手寫報告步驟**:手寫到新迴圈時 `git add` 會失敗,由範圍 7 接住並印修法。
- **固定席筆記**:
  - `Systems/審查證據補取`:它寫的「完整工作樹不多開 git」不受影響;它的責任句「不負責把證據從工作樹拿掉」由新節點承接,不衝突。
  - `Systems/loop-convergence-recording`:本設計不改記帳與判收斂的路徑,不影響。
  - `Issues/git-hooks路徑指向樹內`:範圍 6 拒絕樹內掛鉤路徑,不擴大該問題。

## 實務隱患
- **併發**:沿用同一把鎖,本鏡頭未發現新問題。
- **效能**:`check-rules` 與 `ls-files` 沿用現有路徑;樣式規則造成的磁碟成長見 F2。
- **資源**:見 F2。
- **回退**:`sparse-checkout disable` 可行,無 finding。
- **資安**:無新增執行面,掛鉤路徑指向自己放的資料夾。
- **相容**:消費專案見 F1、F6。
- **個資、金流、對外寄送**:無,只動本機工作樹。

臨時 repo 都開在 `/private/tmp/evsl-integ.*`,已刪除;專案根沒有任何改動。

總結:最嚴重等級 major,blocking 共 2 條(F1、F2);F3 到 F6 是文字與小缺口。
