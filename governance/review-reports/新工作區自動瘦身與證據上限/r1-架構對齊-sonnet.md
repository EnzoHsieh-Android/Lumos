severity: major

## F1 加了記號之後,既有的「全部取回」寫法會在下次切分支時被默默蓋掉,專案裡變成兩套還原做法
severity: major
blocking: 是,同一件事有兩種做法,而且舊的那種會失效
引句:「記號是 `slim` 的工作區,切分支與併主線之後重算名單。」
- 既有的全部取回做法是 `git sparse-checkout disable`,寫在三處:
  - 擋下訊息 `scripts/evidence_sparse.py:327`
  - 家筆記 `docs/lumos-toolchain-knowledge/Systems/審查證據補取.md:46`(「就跟沒有這個功能一樣」)
  - 手冊 `skills/lumos-project-notes/commands/06-代碼審與推送.md:13`
- 照設計,`disable` 不會改 `lumos.evidenceTree=slim`。下次切分支,掛鉤看到 `slim` 就重新瘦身,使用者的還原沒有任何提示就沒了。
- 範圍 9 只說手冊「補三段」,沒有說要改這三處舊寫法。
- 建議:三處一律改指向 `lumos evidence full`。或讓重算時把「記號是 `slim` 但稀疏取出已被關掉」視為使用者要完整,不再瘦。
- 同類但較輕:`scripts/lumos:2322`、`scripts/lumos:2326` 叫人手打 `git sparse-checkout add`。

## F2 掛鉤找主程式與判開關的方式,跟現有掛鉤不同
severity: minor
blocking: 否,結構仍是掛鉤呼叫主程式,不一致的是定位與預判方式
引句:「掛鉤執行的是掛鉤旁邊那一份主程式,不是剛切出來的那一份。」
- 三支現有掛鉤一律用 `$REPO_ROOT/scripts/lumos`:`scripts/hooks/pre-push:199`、`scripts/hooks/pre-commit:161`。掛鉤與主程式版本錯開,現有的解法是 `hook-api` 握手。
- 現有掛鉤也不在 shell 裡讀 `.lumos/config.json` 預判,開關由 lumos 判(`scripts/hooks/pre-push:909-914`,「沒開的專案它自己安靜放行」)。設計另加「切出來的提交裡有沒有出現 `review_evidence` 這個字」的 shell 預判。
- 兩者都有理由(不執行分支的程式、不啟動 Python),但都是新做法。
- 結果是同一個工作區裡,post-checkout 跑主目錄那一版,提交前與推送前跑工作區自己那一版。
- ⚠ 照「引入第二種做法 = major」的尺,也可以判 major,交編排者。建議在新的 Systems 節點把它寫成明確例外,附理由。

## F3 開關的鍵形狀與讀法,跟其他推送閘不同
severity: minor
blocking: 否,命名與讀法不一致,結構相同
引句:「開關讀被推的提交與主線兩邊,任一邊開了就算開」
- 其他閘的鍵是 `<區塊>.gate`,值有 block、warn、off,例如 `secret_scan.gate`、`room_guard.gate`(`scripts/hooks/pre-push:899`、`:922`)。這份用布林 `review_evidence.slim`,而且一個叫 slim 的鍵同時管大小上限。沒有只提醒模式。
- 現有的取最嚴讀法是三版:被推提交、遠端舊值、主線(`scripts/lumos:71566-71607`,`_ss_settings`)。這份只讀兩版,漏掉遠端舊值。
- 讀不懂的處理也相反。鄰居對遠端舊值或主線那版讀不懂只印提醒,因為推的人改不到。這份一律擋下,主線設定檔壞掉時每個人的推送都會被擋。
- 建議:沿用三版讀法。大小上限另用 `.gate` 鍵,或寫明為何不用。

## F4 推送閘的離開碼與記帳,沒有對齊鄰居
severity: minor
blocking: 否,錯誤處理與記帳不一致,結構相同
引句:「掛鉤介面版本加一,閘名登記進既有的幾張表」
- 鄰居的接法是:1 擋;128 以上整支停下;其他非零印「這次沒檢查」、放行、記 skipped(`scripts/hooks/pre-push:915-928`)。
- S16 要求「離開碼非 0 時真的擋」。設計沒有說這是刻意偏離,也沒有說工具自己當掉、用法錯(回 2)時怎麼辦。
- 治理帳整份沒提。鄰居每道閘都有自己的 gate 值與擋下、放行紀錄(`scripts/lumos:23428-23434`)。不進版控帳的 passed、skipped 另登記在 `scripts/lumos:2000` 的 `_GOV_LOCAL_PAIRS`。
- 沒有單次略過是明寫的刻意決定,不計為不對齊。
- 建議:範圍 8 寫明離開碼對映、閘的短名、哪些事件記帳與記在哪本帳。

## F5 新檔與新子指令要進的登記表沒有列
severity: minor
blocking: 否,漏寫接線步驟,做法本身一致
引句:「載入與指紋核對走主程式載入補取模組的那一套,抽成共用」
上一個同類模組 `evidence_sparse.py` 與現有掛鉤登記在下列各處,設計只提了指紋核對與推送閘的表:
- `_VENDORED_TOOLKIT`(`scripts/lumos:45517`):不加的話,別的專案裝得到掛鉤、裝不到模組。
- `_VENDORED_TREE_FILES`(`scripts/lumos:45527`):兩支新掛鉤要列。
- `ANCHOR_FILES`(`scripts/lumos:48209`):自動執行的掛鉤與模組都在裡面。
- `.github/workflows/ci.yml:76` 的 ruff 檔案清單。
- `EVIDENCE_NEEDS` 或 `EVIDENCE_FREE`(`scripts/lumos:118637`):`lumos evidence` 的每支子指令要登記。沒登記的在瘦工作區會被擋,連 `full` 也是。`evidence check` 是掛鉤叫的,還要進 `EVIDENCE_PUSH_HOOK`。

## F6 指名取回與新模組的邊界沒寫清楚,可能長出第二套補取
severity: minor
blocking: 否,⚠ 是否重寫要看實作,設計只是沒寫
引句:「把指名的迴圈取回來,給想直接翻檔的人用。」
- 補取模組已有 `Tree.fetch(loops=…)`(`scripts/evidence_sparse.py:246`),處理了上鎖、半截檔、目錄模式、控制字元。範圍 1 列給新模組的工作不含取回,也沒說 `fetch` 子指令走 `Tree.fetch`。
- 補取模組的家規是「不匯入主程式,git 與開鎖檔由主程式傳入」(`scripts/evidence_sparse.py:7`)。大小閘需要 `_push_mainlines`、設定讀取、治理帳,現有推送閘全寫在 `scripts/lumos` 裡(例如 `cmd_secret_scan`,`scripts/lumos:72545`)。「量大小」放進新模組後依賴怎麼注入,設計沒說。
- 建議:寫明 `fetch` 一律走 `Tree.fetch`;閘的判定留在主程式,模組只負責量。

## 四問逐答
1. **分層與依賴方向:大致一致。** 獨立模組由主程式按指紋載入,掛鉤呼叫主程式,跟 `scripts/lumos:118694-118704` 一樣。偏離在掛鉤定位主程式的方式(F2),大小閘放哪一層沒寫清楚(F6)。CI 多跑 pull_request 事件,跟現有只在 push 跑的幾步不同(`.github/workflows/ci.yml:242`、`:298`),設計有寫理由,不列。
2. **命名與錯誤處理:有不一致。** `lumos evidence` 子指令、回 1 或 2 的分法,跟 `scripts/lumos:118644-118648` 一致。設定鍵(F3)、離開碼對映與記帳(F4)、登記表(F5)不一致。
3. **第二種做法:有。** 還原有兩套(F1)。掛鉤定位與預判是新做法(F2)。跟 `lumos loop evidence-xz` 沒有重複,設計只是在訊息裡指向它。
4. **落點:合理。** `Systems/審查證據補取` 的負責範圍明寫「不負責把證據從工作樹拿掉」(`docs/lumos-toolchain-knowledge/Systems/審查證據補取.md:6`),所以另開 `Systems/工作區瘦身與證據上限` 對。既有那篇要同步改第 46 行的退回方式(F1)。

總結:最嚴重等級 major,blocking 共 1 條(F1)。自己那層暫存目錄已照指定指令清掉,repo 沒有改動。

不對齊共 6 條,其中重大 1 條
