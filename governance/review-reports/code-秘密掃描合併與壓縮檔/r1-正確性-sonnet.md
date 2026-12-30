severity: major

## F1 補掃中途換批時,還沒算好的「碰到的位置」是空的,沒動到的既有秘密被當成新命中擋下
severity: major
blocking: 是
引句:「self.touched = _ss_ml_add(batches, self._touch, self.files, self.blobs)」
依據: repro: 臨時 repo 的起點提交放 `big.txt`:第 1–5 行是執行時組出的假私鑰,第 56 行是 `value = 0`,後面接 190 萬個空行。之後每筆提交只改 `value = N`。分別疊 2 筆與 7 筆,跑 `lumos secret-scan --diff 起點..HEAD`(gate=block)。
```
=== versions 2
rc= 0
秘密掃描:乾淨——這次要掃的 2 筆提交(有內容的 2 筆、工具說掃了 2 筆)
=== versions 7
rc= 1
擋下:秘密掃描——這次要掃的 7 筆提交裡有 1 筆命中還沒放行(有內容的 7 筆、工具說掃了 7 筆)
命中(1 筆):
  - big.txt 第 1 到 5 行 [private-key] 提交 0570d6ad、2192f50e、9f5599c8、cdb45604 指紋 secret:cc99:…
```
- **走到哪裡:** `self.touched` 要等 `_ss_ml_add` 整個回傳才被指定(`scripts/lumos:73421`)。`_ss_ml_add` 迴圈裡的 `batches.file` 累計超過 `BATCH_LINES` 或 `BATCH_BYTES` 時,會當場 `_flush`,再走 `_found` 到 `_ss_ml_hits`。
- **壞在哪:** 這時 `self.touched` 還是 `{}`。`_ss_touched_at` 查不到就回「整支檔都算碰到」,窗口內(改動處前後 256 行)所有沒動過的跨行秘密都報成這次的命中。命中掛到的提交也根本沒改過那幾行。
- **影響:** block 模式下乾淨的推送被擋,而且結果隨內容落在第幾批而變。窗口的行數照整支檔的行數算,所以「大行數的檔 × 多個版本」很容易超過 800 萬行,例如首次推一段長歷史。
- **這次改動帶進來的:** 改前的 `_ss_multiline` 是先算好 `touched`,才寫檔、叫工具。
- **測試:** `t_secret_scan_batches` 抓不到這個。
- **修法方向:** 讓 `touched` 在第一個 `batches.file` 之前就交到 `self.touched`。再補一支「換批之後、沒碰到的跨行秘密不報」的測試。

## F2 暫存寫不進去(磁碟滿)被說成壓縮檔壞掉,還附放行指令
severity: minor
blocking: 否
引句:「except Exception as e:      # 見上面那段;原文可能帶檔案內容,只講種類」
依據: repro: 呼叫 `leak_scan_guard.unpack`,壓縮檔是正常的 gz,`spool.write` 丟 `OSError(ENOSPC)`。
```
Unscannable 解不開,檔案可能截斷或壞掉(OSError)
```
- **走到哪裡:** `_Opener._store` 寫 spool 失敗的 `OSError` 被 `unpack` 的 `except Exception` 接成 `Unscannable`。
- **壞在哪:** `_archives` 把它當 `lumos-unscannable-archive` 命中,印出指紋與放行指令。實際原因是這台機器的磁碟,照 S11 應該判沒掃。xz 那條也一樣:`_evidence_xz_stream` 自己接 `OSError` 回 False,訊息變成「xz 解不開(截斷、壞掉…)」。
- **影響範圍:** `unpack` 失敗時會 truncate spool、釋出空間,後面的批次仍可能寫得成,所以使用者看到的就是「這支檔壞了」。使用者照著放行後,之後同樣的寫入失敗會直接放過那支沒看過的檔。磁碟正常時照樣打開看,所以只列 minor。

## 逐項核過、沒找到問題的地方
用真的 gitleaks 8.30.1 實跑:合併解衝突只取一邊(替身提交只有刪行),以及衝突只落在 `package-lock.json`,兩種的筆數核對都過,沒有誤判沒掃。

以下只讀程式:
- `_ss_key` 的新舊指紋:讀入、`--ack`、登記三條路都先做統一寫法。
- 證據包讀 `unseen` 時用同一份鍵清單,拿掉 `merges` 欄不影響它。
- 子程序都經 `_ss_git_stream` 或 `_ss_spawn_wait` 收掉,看到的暫存檔都在 `_ss_workdir` 底下。
- 重做合併失敗時,第一次掃描已抓到的命中照列。

## 固定席筆記
這次沒附固定席節點(鏡頭計算超時),沒有可逐條判的項目。

## 證據包
- 誤報: E6abc85572530, Ee0ae6b47a537, E116ac14d1678, E5b998905b84d, Ebab2f7b2186e, E514dc636a16b, Eff3526d1dd11, Eef2165b690e6, E8170c37f1cfb, E6747f1a545e5, E1ac4793ac8c0, E267c14cc8833 理由:指到的行是 `with` 開檔,或只是函式定義、遞迴呼叫(139、141、258 行),沒有資源漏關。
- 誤報: E6b431b73f293 理由:`Batches` 跨呼叫持有的檔由 `_flush` 與 `run` 的 `finally` 裡的 `close()` 收掉。
- 誤報: Efd5da2dd1c6e, Ec13ee3166176 理由:沒有 asyncio,也沒有新增並行(併發類在本 repo 範圍外)。
- 誤報: E876b46d7022a 理由:新增的 git 與工具呼叫都帶截止時間。
- 誤報: Ef346573f6e5f, Eec3e726527a6 理由:解壓、分批與讀檔都有上限,沒找到具體的熱路徑或記憶體失敗輸入。
- secret-scan 那列「部分沒檢查(太大或讀不到的檔 1 支)」是照實回報,不是發現。

## 角色鏡頭
- be-api-compat:`--json` 少了 `merges`,repo 內的讀者已跟上。新寫法的放行指紋舊版 lumos 認不得,計劃〈照實講的限制〉已寫明,不另報。
- be-authz:這次沒有端點,不適用。

本席臨時目錄已刪,repo 沒有改動。

claude-sonnet-5-6:一個 major(補掃中途換批會誤報沒動到的跨行秘密,已重現)、一個 minor(磁碟寫入失敗被當成壓縮檔打不開)。
