severity: major

### F1 子模組路徑以 .swift 或 .kt 結尾時,整次推送被擋,原因寫成「讀不到檔」
severity: major
blocking: 是
file: `scripts/lumos:110725`
引句:「todo = sorted(set(hunks) - set(whys))」
依據: `repro: python3.14 腳本(臨時 repo,只宣告 swift-xctest;同一提交改 App/Vm.swift 的判斷,並以 update-index --cacheinfo 160000 放入子模組 Vendor/SQLite.swift;碰到的計劃以 monkeypatch 給空集合,呼叫 _ChoicePushRun(r,"main..HEAD").run())`
```
選擇點對帳:改到 2 支——不用查 1、沒查成 1(不用查的理由:子模組的指標 1)
acct: {'Vendor/SQLite.swift': ('不用查', '子模組的指標'),
       'App/Vm.swift': ('沒查成', '判不了要不要求:讀不到 Vendor/SQLite.swift(版本 348feb9ecbf9裡沒有這支檔)')}
bad: [選擇點] 沒查成·環境 … → 照這句修好再推;git 逾時就等機器閒一點再推
```
- **輸入**:叫 `SQLite.swift` 這類名字的子模組指標更新,同一次推送又改了任一支 `.swift` 正式碼。Swift 函式庫常用這種名字當 repo 名。`.kt` 結尾同理。
- **走到哪**:`_choice_push_entries` 正確把它記成「子模組的指標」。`_choice_changed` 不知道這件事:`_kt_sit_hunks` 收到它的 `Subproject commit` 增行,它進了 `todo`,`_kt_sit_read_many` 讀不到內容就丟 `_KtSitUnverifiable`。
- **壞在哪**:整批判定中止。真正改到判斷的 `Vm.swift` 沒被查,被記成「環境·沒查成」。
- **沒有出路**:訊息給的兩個修法都沒用,再推結果一樣。`lint-waive choice-file:` 走同一支 `_choice_changed`,也會回「算不出來」(這一步是讀碼推得,未實跑)。只剩每次用單次略過。
- **範圍**:`_choice_changed` 讀子模組指標這件事原本就在,但以前只提醒放行,這次改成硬擋,且跟「子模組指標=不用查」的對帳結果互相矛盾。

### F2 檔名不是 UTF-8 時,整道檢查崩潰,所有檔一起算沒查成
severity: minor
blocking: 否
file: `scripts/lumos:111304`
引句:「hunks = _kt_sit_hunks(repo_root, rng, _choice_langs_exts(langs), text=True, bad_names_ok=bad_names_ok)」
依據: `repro: 臨時 repo 用 update-index --cacheinfo 加一支檔名含位元組 0xFF 的 .kt(內容有比較式),同批另有其他 .kt,跑 _ChoicePushRun.run()`
```
File "scripts/lumos", line 111308, in _choice_fp
UnicodeEncodeError: 'utf-8' codec can't encode character '\udcff' in position 3: surrogates not allowed
probs: [('env', "這一道自己出錯(UnicodeEncodeError: …)")]   # 12 支檔全標沒查成
```
- **輸入**:檔名帶非 UTF-8 位元組的 `.kt`(macOS 建不出來,別的系統提交進來才會有)。
- **走到哪**:`_choice_push_entries` 只把引號、反斜線、控制字元當壞檔名,這種名字照一般檔走到 `_choice_fp`,`encode("utf-8")` 丟例外,被 `run()` 的總接手接住。
- **壞在哪**:沒有點名那一支,歸成「環境」而不是「單一檔」,逐檔放行用不上。其他檔也沒查。結果仍是擋下,沒有靜默放行。

### F3 守的測試檔超過 4MB 時,擋下理由寫成「被推的版本裡一支都找不到」
severity: minor
blocking: 否
file: `scripts/lumos:113089`
引句:「if n is not None and n > _KT_SIT_READ_MAX and v not in self.big:」
依據: file: `scripts/lumos:118343`(讀碼推得,未實跑)
- **輸入**:計劃綁的測試只在一支超過 4MB 的測試檔裡。
- **走到哪**:`_ChoiceRefTests.read` 把它記進 `big`、不收方法名。`guarded()` 看到 `lost` 且沒有任何守的測試,走「宣告與測試」那條擋下。
- **壞在哪**:主訊息說找不到,修法叫人補測試、改名或改 `root`,三個都不對。上面雖另印一行「測試檔太大沒讀」,擋下原因沒有連到它。

### 其他邊界輸入的實跑結果(沒有發現問題)
- **不用查且理由正確**:空檔、純改名、只改權限、符號連結、只有 BOM 的檔。
- **點名擋下**:超過 4MB、LFS 指標、單獨 CR 換行、副檔名大寫、檔名含引號或換行、不帶 BOM 的 UTF-16(預設屬性下)。
- **照常判**:空白檔名、中文檔名、複製出來的檔、標了 `-diff` 或 `binary` 的檔。
- **沒列成發現**:`.gitattributes` 把 `*.cs` 標成 `diff` 時,不帶 BOM 的 UTF-16 檔會記成「挑不出壞法」,只印 6 行看不懂。這種檔編譯器通常不吃,給不出實際場景。
- **沒實跑**:合併提交、同名測試在兩個平台、root 在 repo 外、整批只有一支超時、deadline 剛好用完、語法錯落在改到的行。

### 固定席筆記與證據包
- **bound-tests-gate、guard-kill、lumos-cli-lifecycle、lumos-cli-read、測試假綠形態的合約**:我這包是選擇點分析層,讀到的改動沒碰合約測試真跑、guard kill 的回傳碼與 `--json`、re-inject、search 的過濾,也沒碰還原翻紅的前置斷言規則,判不影響。
- **code-loop 守衛 main-direct 盲區(事故)**:牽涉掛鉤的推送路徑,掛鉤不在我這包,本席不判。
- **測試執行器**:本包讓測試用環境變數只在執行器裡生效(`_env_test_only`),沒看到改執行器本身的行為。
- **pitfalls-code-loop 與只列名的其餘節點**:本包沒改分級與審查迴圈邏輯,判不影響;只列名的節點沒有逐篇打開。
- **新增殘留**:沒有新增。起點到頂端的 diff 沒動 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`。
- **證據包 Ecb762a4d1c3a(`_confirm_tty_open` 的資源)**:它把 fd 交給呼叫端,本次只換了讀環境變數的方式,開關方式沒變,判不影響。

實驗目錄 `/tmp/lumos-seat-work/code-選擇點沒查成就不放行/邊界-sonnet` 已刪,repo 沒有改動。

最高等級:major,一條(F1)。
