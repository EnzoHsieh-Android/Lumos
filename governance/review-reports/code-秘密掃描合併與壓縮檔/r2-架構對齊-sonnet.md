severity: minor

## F1 同一種「這台機器出事」在重做合併與第二次掃描兩處接的例外種類不一樣
severity: minor
blocking: 否
引句:「except (OSError, guard.BoxWriteFailed) as e:」
依據: file: `scripts/lumos:73382`
歸因:有證據的原有漏查。`git -C <repo> show c43307b1f:scripts/lumos` 裡的 `_ss_redo` 只接 `GitTooOld`、`MissingObjects`、`OutOfTime`,記憶體不夠在修前就落到內部錯誤。這次只補了兩種。

這次新增的 `_ss_box_failed` 是兩處共用的收口。`_SsSecond.run` 接 `(OSError, MemoryError, guard.BoxWriteFailed)`(`scripts/lumos:73442`),`_ss_redo` 只接 `(OSError, guard.BoxWriteFailed)`。重做合併時丟 `MemoryError`,會走到 `_ss_guarded` 裡的 `except Exception`(`scripts/lumos:74262` 一帶),印成「lumos 內部錯誤(MemoryError)」,不會叫人看記憶體。

結果仍是「沒掃」,所以只是訊息分類不一致。另外,開一次性倉庫那一處(`scripts/lumos:74225`)仍自己寫一句,只講磁碟、不講記憶體,這一處是修前就有的寫法。

## F2 淺層邊界檔改走共用函式後,逾時不再記成逾時
severity: minor
blocking: 否
引句:「shallow = _ss_shallow_file(repo_root, max(1.0, deadline - time.monotonic()))」
依據: file: `scripts/lumos:73342`
歸因:有證據的修復回歸(讀碼比對,沒有實跑逾時)。修前 `c43307b1f` 用一次 `_lens_git_dl` 同時問 objects 與 shallow,失敗時帶 `timed_out=_ss_late(deadline)`。修後 shallow 改由另一支問。

緊鄰的上一行問 objects,失敗時照 `_ss_late` 的慣例(`scripts/lumos:72364` 的說明)分「時間用完」與「git 壞掉」。`_ss_shallow_file`(`scripts/lumos:72588`)是給叫工具之前、帶 `_ss_git_each` 上限的查詢用的,它丟的 `_SsNotScanned` 不帶 `timed_out`。

因此這一步若 git 卡到截止時間,會被說成「git 問不出這個版本庫是不是淺層的,算不出要掃哪些提交」,狀態檔也不記逾時。用共用函式本身是對的,缺的是呼叫端補上逾時分類。

## 三問

**1. 分層與依賴方向:對齊。**
- `leak_scan_guard.py` 的匯入只有標準庫:檔頭是 `collections`、`errno`、`io`、`os`,函式內是 `zipfile`、`tarfile`、`hashlib`、`zlib`。沒有匯入主程式,也沒有自己開程序。
- 主程式仍經 `_sibling_module("leak_scan_guard", _SS_GUARD_DIGEST)` 核對指紋才載入(`scripts/lumos:73561`),指紋常數有跟著改。
- 解 xz 仍由主程式的 `_ss_xz` 傳進模組(`scripts/lumos:73009`)。
- 模組丟自己的例外、主程式翻成 `_SsNotScanned`。新的 `BoxWriteFailed` 跟 `MissingObjects`、`Unmatched` 同一個寫法。
- `_ss_ml_add` 拆成 `_ss_ml_plan` 加 `_ss_ml_add`,仍在主程式同一層。

**2. 命名與錯誤處理:大致對齊,有 F1、F2 兩處。**
- `BoxWriteFailed`、`_ss_box_failed`、`_read_links`、`NAME_SHOW`、`_TAR_HEAD`、`_TAR_KEYS` 跟鄰居命名一致。
- `_read_links` 沿用 `_ss_read_blobs` 加 `_ss_more_blobs`,跟 `_ss_guarded` 裡替身檔的讀法相同。
- `unpack` 讓這台機器自己的 `OSError`、`MemoryError` 原樣往外丟,跟主程式「資源不足照常往外丟」的寫法同向(`scripts/lumos:49137`、`:50258`)。

**3. 第二種做法:沒有引入,反而收掉兩個。**
- 取路徑改用 `_git_line`(`scripts/lumos:44879`)、`_under_root`(`:19984`)、`_ss_shallow_file`(`:72588`)。
- 判部分物件改用 `_git_partial_clone`(`:14677`),原本自己掃 `.promisor` 檔的寫法拿掉了。
- 長檔名截短是「頭…16 碼 sha256…尾」。主程式有 `_tg_path_join`(`:75378`)與 `_tg_digest`(`:78772`),模組不能匯入主程式,雜湊長度與寫法相同,只是保留頭尾的版面不同,不列為發現。
- `_TarReader` 與 `t.members = []` 在專案裡沒有鄰居可比,因為只有這一支模組用 `tarfile`,不算第二種做法。

不對齊共 2 條,其中 major 0 條。

**驗了什麼、沒驗什麼:**
- 讀了 `r2-repair.patch` 裡的兩支程式、測試與知識筆記的改動段落。帳本 jsonl 與簽章 json 只看了一部分。
- 對照了上述共用函式,並查了修前版本的 `_SsBox` 與 `_ss_redo`。
- 沒有跑任何測試,兩條發現都是讀碼判定。
- 固定席筆記沒有逐條判:這一席只看寫法一不一致,不判行為與合約。
- 沒有建立任何臨時目錄,所以沒有東西要刪,也沒有改 repo。

模型識別碼 claude-sonnet-5-6:這次修補的分層與依賴方向守住了,沒有引入第二種做法,只有兩處錯誤分類跟鄰居不一致。
