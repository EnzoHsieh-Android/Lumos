severity: minor

只找到 minor,沒有會讓實作者照字面做出壞系統的洞。用系統內建 bash 3.2 實跑,純 bash 字串替換的跳脫寫法,python3.14 讀得回來。測過的輸入有雙引號、反斜線、定位字元、中文、非 UTF-8 位元組、半個中文字、10 萬字長標題,語系試了 en_US.UTF-8 與 C。原型只跑了跳脫與 git 行為,沒有把整支新掛鉤寫出來。

## F1
severity: minor
blocking: 否 — 只在帳檔已經缺尾端換行時發生
引句:「**寫帳改純 shell**(`scripts/hooks/post-commit`):不再需要 Python,刪掉它內嵌的找 Python 那段;整行一次寫入」

帳檔最後一行沒有換行時(手動編輯、編輯器去掉、上次只寫了一半),直接往尾端加行會黏成 `{…}{…}`。掛鉤寫入成功,照規則說「記下了」,但 `lumos gov` 把整行當壞行略過,新舊兩筆都不見。這違反 S5「不應說記下了」的本意。實跑:python 讀回這種行得到 `Extra data`。現行 Python 版有同樣行為,file: `scripts/hooks/post-commit:190`。

最小改法:寫入前檢查尾位元組,不是換行就先補一個;預期值表加這一列。

## F2
severity: minor
blocking: 否 — 要有特定 git 設定或環境變數才會發生
引句:「有記號、而且操作紀錄是提交(commit 開頭)就記一筆,帶原因;」

設計沒寫用哪個指令讀操作紀錄。有兩種情況,有記號、也真的跳過了,卻不會記:

- **`log.showSignature=true` 加上簽章提交**:實跑 `git log -g -1 --format=%gs HEAD`,丟掉 stderr 後,第一行是 `No signature`,第二行才是 `commit (initial): signed`。「開頭是 commit」判失敗。現行 `git log -1 --format=%s` 取標題也會混進同一行。
- **環境裡有 `GIT_REFLOG_ACTION`**:實跑 `GIT_REFLOG_ACTION=myscript git commit`,紀錄寫成 `myscript: two`。`rebase -x` 裡的 `git commit --no-verify`、或自設這個變數的腳本,會落在這裡。

最小改法:指定 `git log -g -1 --no-show-signature --format=%gs`(標題那行也加這個旗標)。`GIT_REFLOG_ACTION` 那種列進已知限制。

## F3
severity: minor
blocking: 否 — 純 bash 字串替換的寫法沒事,⚠ 風險看實作者挑哪個工具
引句:「純 shell 寫 JSON:先拿掉控制字元,再處理反斜線與雙引號。」

設計沒寫用什麼拿掉控制字元。最順手的 `tr -d '[:cntrl:]'` 在 macOS 的 UTF-8 語系遇到非 UTF-8 標題,會印 `tr: Illegal byte sequence`,標題從壞位元組起整段截掉(實跑:`bad\xff\xfe tail"x` 只剩 `bad`)。

post-commit 開頭有 `trap 'exit 0' ERR`(file: `scripts/hooks/post-commit:38`)。如果寫成 `s="$(… | tr …)"`,我推論會觸發 trap 靜默離開:沒有記帳,也沒有說「沒有留下紀錄」。這一步沒有單獨實跑。

S7 的特殊字元列沒有非 UTF-8,測不到。

最小改法:寫明用 `${s//[[:cntrl:]]/}`(或所有外部工具加 `LC_ALL=C`);S7 加一列含壞位元組的標題,斷言記得到。

## F4
severity: minor
blocking: 否 — 筆數照樣對,只是檔數欄寫錯
引句:「沒有程式檔時檔數寫 0;合併收尾不逐檔算,不寫檔數與檔名兩欄;第一個提交照實列檔。」

現行列檔指令 `git diff-tree --no-commit-id --name-only -r HEAD` 對第一個提交輸出空字串(實跑得 `[]`),要加 `--root`,file: `scripts/hooks/post-commit:59`。照「判斷排在沒有檔案不記之前」實作而漏掉 `--root`,會記出一筆檔數 0。預期值表的第一個提交只驗「各一筆」和原因,測不到。

另外,`--root` 也會改到沒有記號的舊路徑:第一個提交「有程式、沒筆記」以前不記,之後會記。

最小改法:寫明加 `--root`;S2 的第一個提交案例加驗檔數與檔名。

## F5
severity: minor
blocking: 否 — 要記號寫到一半失敗或路徑被佔住
引句:「擋下時寫記號,寫成功才說會記;寫不進去就說」

「有記號」沒定義。寫入時磁碟滿,可能留下空檔:提交前說「不保證」,提交後仍記一筆,原因是空字串,不在兩個合法值內。

記號路徑是目錄時,`rm -f` 清不掉(實跑回 1)。若用 `-e` 判斷,之後每次提交檢查通過仍被當成有記號。

最小改法:只認「一般檔案,而且內容是兩個原因之一」(`[[ -f ]]` 加字串比對),其他當沒有記號;reason 因此固定是常數。

## F6
severity: minor
blocking: 否 — 時間軸只取日期與字串排序,錯格式不會讓讀帳失敗
引句:「帳的欄位照舊,多一個 `reason`,值是」

`ts` 原本是 Python 的 `isoformat`,形如 `+08:00`,改成 shell 後格式沒有指定。macOS 的 `date` 不支援 `%:z`,實跑得到 `2026-12-28T17:29:28:z`;用 `%z` 得 `+0800`,跟舊帳不一致。S7 只驗讀得回來,抓不到。

最小改法:寫明用 `%z` 再插入冒號,S7 斷言 `ts` 能被 `datetime.fromisoformat` 解析。

## 逐節結果

- **白話、重述、為什麼、用詞、需求原話**:已讀,無發現。
- **範圍、做法**:見上面 F1–F6。以下假設實跑成立(git 2.54):
  - `--git-path` 在連結工作樹回各自的 git 目錄。
  - 沒有暫存任何東西時 `git commit` 仍會跑提交前掛鉤,記號會被清掉,符合「沒再跑過」的定義。
  - 衝突後 `merge --continue` 是 `commit (merge)`,會跑提交前掛鉤。
  - `rebase --continue` 是 `rebase (continue)`,不跑提交前掛鉤。
  - `cherry-pick -e` 與 `revert -e` 是各自的開頭,不跑提交前掛鉤。
  - squash 合併後提交是 `commit:`。
  - `reason` 已在欄位型別表登記為字串。
- **不做、已知限制、依據來源、回退、卷證**:已讀,無發現。
- **預期值表、驗收條款**:缺口併在 F1、F3、F4、F6。
- **實務隱患**:已讀,無發現。

## 風險類

- **同時進來**:單人依序操作,記號按工作樹分開,沒有發現。
- **熱路徑**:多一次 `git rev-parse`。10 萬字標題在 bash 3.2 做替換不到 1 秒。大提交的逐檔判斷是現行行為;十萬檔的提交我沒有實跑。
- **資源釋放**:只有一個小記號檔,刻意不刪,沒有隱患。
- **回滾**:留下的記號檔沒人讀。回滾後又重新升級,提交前掛鉤一開始就清,沒有隱患。
- **新舊混搭**:兩支掛鉤一起更新;舊掛鉤配新帳只是多一個欄位,沒有隱患。

## 附帶圖譜節點

- **reversibility-governance-ledger**:不破壞。「不設版本下限」那條 WHY 由範圍 7 改寫;2026-09-29 那條分類同口徑的 WHY 不受影響,因為分類邏輯沒動。
- **python直譯器選擇**:不破壞,八份改七份已列入範圍 7。
- **hook信任邊界**:不破壞。PATH 清理段保留,post-commit 不再叫 python;找 python 那段的份數要同步改。
- **hook卸載殘留註冊**:不影響,沒有新增或刪除掛鉤註冊。
- **測試假綠形態**:不破壞。S2、S5 的測試要先斷言掛鉤真的擋下、記號真的存在,才不會空過。
- **bound-tests-gate**:不影響,pre-push 只改一句訊息。
- **lumos-cli-lifecycle**:不影響,沒動 CLAUDE.md 重新注入。
- **lumos-cli-read**:不影響,沒動 search。
- **guard-kill**:不影響,沒動殺傷力驗證。
- **pitfalls-code-loop**:不影響,沒動分級與代碼審。
- **cochange-guard**:不影響,清記號排在它前面,不改它的行為。
- **check-y-symbol-existence**:不影響,沒動符號檢查。
- **delguard**:不影響,理由同 cochange-guard。
- **簿記白名單漏canary與bypass帳**:不影響,帳檔路徑沒變,仍在白名單。

實驗目錄 `/tmp/lumos-seat-work/跳過說實話/邊界-sonnet` 已刪。repo 沒有改動任何檔。

最嚴重等級 minor,blocking 0 條。
