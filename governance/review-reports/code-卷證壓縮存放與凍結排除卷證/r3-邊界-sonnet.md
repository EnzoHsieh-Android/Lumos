severity: minor

本輪審的是 `cmd_loop_next` 改成真的解開 .xz 比對指紋(`--json` 多 `reviewed_spec.xz` 欄位),以及 `_replay_blob_is_xz` 加期限。極端輸入實跑下來,兩處的主體都成立,只有兩條小問題:一條是旁邊的 .xz 若是具名管道會讓查下一步卡死,另一條是帳上指紋欄的怪值會被講成讀不出來或不符。

## 發現

### C1 旁邊的 .xz 是具名管道(FIFO)時,`loop next` 無限卡住
severity: minor
blocking: 否
引句:「with open(_sp_xzp, "rb") as _xf:」
- 歸因:有證據的修復回歸。
- 重現:原檔不在,旁邊放 `mkfifo <快照>.xz`,跑 `lumos loop next <編號> --json --repo <根>`,15 秒逾時仍未回來。
- 修前(3eb2f654):只用 `os.path.lexists` 判斷,不開檔,所以不會卡。修後(e2d24893):`open(..., "rb")` 在沒有寫入端的 FIFO 上會一直阻塞。
- 範圍:讀不了的檔本來就算「在」,但現在多了開檔,所以這個路徑第一次可能卡死。威脅模型是單人自用,所以標 minor。
- 補救是開檔前先 `os.stat` 確認是一般檔案,不是就當 unreadable。

### C2 帳上指紋欄不是字串或是空字串時,結果與訊息不準
severity: minor
blocking: 否
引句:「_want = {r.get("snapshot_sha256") for r in rounds」
- 歸因:有證據的修復回歸。修前沒有這段邏輯;修後才出現。
- 指紋欄是 list(不可雜湊)時,建 set 會丟 TypeError,被外層 `except Exception` 吞掉,結果成了 `xz: unreadable`、`exists: False`。但那份 .xz 是完好的,文字卻講「旁邊的同名 .xz 讀不出來」,這句是假話。
- 同一路徑只要有另一筆帳列的指紋是 list,同樣會把原本 ok 的案例拖成 unreadable(我用 r4 列實測過)。
- 指紋欄是 int、null、缺欄位,結果是 `unverified`,符合預期。
- 指紋欄是空字串 `""`,結果是 `mismatch`,訊息說「跟帳上快照指紋不符」。空字串等於沒記指紋,語意上應和 null 一樣走 `unverified`。
- 補救是 set 只收「非空字串」,其餘一律當沒記。

## 已驗主張(實跑,3.14,臨時 repo)
- **`loop next`:**
  - 正確 .xz 且指紋相符 → `ok`、`exists: true`、`compressed: true`。
  - 0 位元組、資料夾、斷掉的捷徑、截斷一位元組、兩串流相接、尾端補零、不是 xz(含 `.lzma` 的 ALONE 格式)、權限 000 → 一律 `unreadable`、`exists: false`,文字模式印「現在不在了」。
  - 內容對不上帳上指紋 → `mismatch`。帳上指紋是大寫十六進位也會判 `mismatch`;工具自己寫的是小寫,所以不列為發現。
  - 同一路徑帳上多筆:指紋相同 → `ok`;指紋不同 → `unverified`。
  - 帳上路徑是 NFD 寫法、路徑帶空白與中文 → 正常 `ok`。
  - 指紋欄是 null、int、缺欄位、`snapshot_path` 不是字串 → `unverified`、`exists: true`。
  - 原檔在(或原檔是資料夾)時不去解旁邊的 .xz,連空 .xz 也不影響。
  - 旁邊的 .xz 是指向有效 .xz 的捷徑 → `ok`。
  - 解壓上限:輸出剛好 512MiB → `ok`,一次 `--json` 加一次文字約 6 秒。輸出 600MiB → 在上限處停下、判 `unreadable`,同樣約 6 秒。沒有記憶體暴增。
  - 帳上路徑用 `../` 跑出 repo 時,照樣去解 repo 外的 .xz 並判 `ok`。原檔存在檢查本來就允許這樣,不是新行為。
- **`_replay_blob_is_xz`:**
  - 剛好等於魔術數字的 6 位元組 → True;5 位元組 → False。
  - 空 blob、3 位元組 blob、commit 與 tree 編號、不存在的 40 與 64 位編號、根目錄不存在 → 全部 False,約 0.02 秒回來。
  - 大寫、縮寫、39 位、65 位、結尾帶換行、開頭帶空白、開頭是 `-`、全形數字、`bytes`、`None` → 在進 git 之前就被格式檢查擋下,耗時 0。
  - 期限、先砍再收、讀夠六位元組就回的行為,由既有測試 `t_evidence_xz_blob_is_xz_timeout` 涵蓋。本席沒有重跑那支。

## 三問
1. **原問題修復效果:**
   - 0 位元組 .xz 與同名資料夾被講成「已壓縮存放」:修後都判不在。
   - 內容與帳上指紋不符:修後判 `mismatch`。
   - blob 讀取沒有期限:修後有期限。
2. **相鄰路徑:**
   - 文字模式、`--json`、原檔在、原檔不在、多筆帳列都成立。
   - 修補新增的相鄰路徑有 C1、C2 兩個缺口。
3. **新發現在修前與修後:**
   - C1:修前不開檔、不會卡;修後會卡。
   - C2:修前沒有這段邏輯。
   - 兩條都是這次修補新引入的,所以歸因為修復回歸。

未驗範圍:Windows 的 `select` 對管道的行為、`git` 在 partial clone 下取遠端物件的卡頓,以及本席沒有跑任何 `LUMOS_SKIP_*` 開關。

最高等級:minor
