severity: major

## F1 第一個項目名稱是「PK」開頭的好 tar 被當成 zip,整包沒掃
severity: major
blocking: 是
引句:「if head.startswith(b"PK"):」
依據: repro: 用 python 做一支 USTAR/GNU 格式的 tar.gz,唯一成員是 `PKI/token.txt`(內容是執行時組出的假權杖),提交後跑 `lumos secret-scan --diff <base>..HEAD --even-if-off`
```
== pki(整支掃描)
  rc 1 | 擋下 …1 筆來自壓縮檔檢查(沒找到金鑰,是打不開、看不到裡面)…
  - c.tgz 整支檔 [lumos-unscannable-archive] 提交 52b2ac8f 解不開,檔案可能截斷或壞掉(BadZipFile);指紋 secret:…
      lumos lint-waive secret:… --rule lumos-unscannable-archive --file c.tgz …
== 直接呼叫 leak_scan_guard.unpack
BAD b.tar    True 解不開,檔案可能截斷或壞掉(BadZipFile)   ← 第一個成員是 PKGBUILD
BAD g.tar.gz True 解不開,檔案可能截斷或壞掉(BadZipFile)   ← GNU 格式,PKI/
BAD u.tar.gz True 解不開,檔案可能截斷或壞掉(BadZipFile)   ← USTAR 格式,PKI/
```
位置是 `scripts/leak_scan_guard.py` 的 `_Opener.open`。

- **原因**:`is_archive` 認 zip 要完整的四位元組記號(`PK\x03\x04` 或 `PK\x05\x06`),`open` 分派時卻只比兩個位元組 `PK`。tar 的開頭就是第一個成員的檔名,所以 `PKI/…`、`PKGBUILD`、`PKCS11/…` 開頭的 tar 或 tar.gz 會被送進 zipfile。
- **壞處**:完好的壓縮檔被說成「截斷或壞掉」,裡面一個字都沒掃。這種包(尤其 `PKI/`)正是最可能裝金鑰的。
- **後果**:使用者照訊息「重新打包」仍然打不開,只能放行或整道略過;放行後裡面的金鑰就推上去了。
- **不是每種打包都中**:macOS 系統 tar 常在最前面插 `PaxHeader/…` 或 `._…` 項目,剛好避開;GNU tar 與 Python 產的會中。
- **修法方向**:分派用跟 `_MAGIC` 相同的完整記號。

## F2 合併時手寫的符號連結命中算不出指紋,沒有逐筆放行的路
severity: minor
blocking: 否
引句:「_ss_more_blobs(blobs, _ss_read_blobs(repo_root, [], {c: files[c] for c in real}, deadline))」
依據: repro: 兩個分支合併時手動加一個指向假權杖字串的符號連結(`git merge --no-commit`、`os.symlink`、提交),再跑 `lumos secret-scan`;對照組是一般提交加同一個符號連結
```
合併:
  改不了的才放行,但這次沒有一筆算得出指紋,沒有放行指令可照
  - ln 第 1 行 [github-pat] 提交 ca60e301 (算不出指紋:讀不到那幾行(檔太大,或 git 讀不出);不能逐筆放行,…)
一般提交(對照):
  - ln 第 1 行 [github-pat] 提交 f5fba34b 指紋 secret:4339:e300:82dd:d057
      lumos lint-waive secret:4339:e300:82dd:d057 --rule github-pat --file ln …
```
- **原因**:合併替身改到的檔是用空的命中清單去讀的,而 `_ss_read_blobs` 只主動讀一般檔。符號連結的命中要等第二次掃描才出現,這時它的內容沒讀過,`_ss_read_big` 也只挑讀取清單裡的物件。
- **壞處**:誤報時只能改寫歷史或整道略過。訊息講的「檔太大,或 git 讀不出」也跟實際不符。

## 試過、沒發現問題的
- **合併形狀**:手寫新檔、刪除對修改、改權限加內容、`.gitattributes` 設 `merge=ours -diff`、手寫壓縮檔、八爪、SHA-256 倉庫、`--shared` 加 linked worktree、淺複製,假權杖都有擋下。
- **壓縮檔寫法**:zip(一般、串流、zip64、ditto)、macOS tar 的 bsd/ustar/gnu/pax/稀疏檔、gz、xz(含多執行緒)、`git archive` 的 tar/tar.gz/zip、`npm pack` 都打得開。串接的多段 xz 會判打不開,訊息有講「後面接了別的東西」,可放行。
- **中繼資料**:zip 註解、項目註解、gz 檔頭檔名、tar 的 pax 註解裡放假權杖都有被擋。
- **怪檔名**:壓縮檔內含非 UTF-8、換行、引號、反斜線的名稱照報。
- **照計劃已知限制的**:前面接了腳本的 jar 回「乾淨」,但附「含 NUL、看不到」提醒。壓縮檔內 `node_modules/`、`package-lock.json`、`vendor/` 也回「乾淨」並附「工具會照檔名略過」提醒。兩者都有講,不另報。

## 沒做到的
- 上限「剛好、多一、少一」沒有實測,只讀了程式。
- 只抓部分物件的倉庫、全新空遠端首推、同一次推兩個分支、子模組沒有實測。
- 專案的測試一支都沒跑。

## 證據包與固定席
誤報: E6abc85572530, Ee0ae6b47a537, E116ac14d1678, E5b998905b84d, Ebab2f7b2186e, E514dc636a16b, Eff3526d1dd11, Eef2165b690e6, E6b431b73f293, E8170c37f1cfb, E6747f1a545e5, E1ac4793ac8c0, E267c14cc8833 理由:開檔處是 `with`、由 `close`/`_flush` 收掉的批次檔,或只是遞迴打開記憶體裡的內容,沒看到資源漏掉。

誤報: Efd5da2dd1c6e, E876b46d7022a, Ef346573f6e5f, Ec13ee3166176 理由:這是同步的命令列工具,事件迴圈、外呼、熱路徑與併發這幾題在本次改動沒有對應的問題。

Eec3e726527a6(記憶體):巢狀層整份讀進記憶體受 64 MiB 上限約束,沒發現問題。

派工詞沒附固定席筆記(鏡頭計算超時),沒有可逐條判的項目。

實驗目錄 `/tmp/lumos-seat-work/code-秘密掃描合併與壓縮檔/邊界-sonnet` 已刪。

claude-sonnet-5-6:一條要擋的問題(`PK` 開頭的 tar 整包沒掃),一條次要問題(合併裡的符號連結無法逐筆放行)。
