severity: minor

### F1 部分複製只要缺一份舊版內容,整批讀就整個失效,退回全部逐支開 git
severity: minor
blocking: 否
依據: repro: 本機 git 2.54。來源 repo 開 `uploadpack.allowFilter`,用 `git clone --no-local --filter=blob:none --no-checkout` 複製一份,環境照主程式入口那組設定
```
printf 'HEAD:a.py\nHEAD:b c.py\nHEAD:c.py\n' | GIT_ALLOW_PROTOCOL= GIT_NO_LAZY_FETCH=0 git -C pc2 cat-file --batch-check
fatal: transport 'file' not allowed
fatal: could not fetch 72943a16fb2c8f38f9dde202b7a70ccc19c52f34 from promisor remote
rc=128

同一指令改 GIT_NO_LAZY_FETCH=1
HEAD:a.py missing
HEAD:b c.py missing
HEAD:c.py missing
rc=0
```
引句:「blobs = _nodehome_cat_blobs(root, specs[i:j], timeout=left()) if asked else None」

- **原因**:主程式入口設了 `GIT_ALLOW_PROTOCOL=""` 和 `GIT_NO_LAZY_FETCH=0`。這時 `--batch-check` 碰到第一份缺的物件不會印 `missing`,而是整個程序以 128 結束。
- **結果**:`asked` 變成 `None`,所有測試檔和程式檔都走逐支 `git show`,還多開一個失敗的程序。
- **失敗場景**:blobless 複製的大專案,只要舊版有一支程式檔本機沒抓到(常見是範圍內改過的檔),這次加速完全沒作用。仍是三四十秒,可能撞 42 秒上限。
- **正確性**:輸出跟改之前一樣,缺物件照樣會被記到,所以只是效能問題。
- **可選改法**(不必動共用函式):兩支共用函式本來就收 `pre=`。可帶 git 全域選項 `--no-lazy-fetch`(2.45 起;舊版不認得會非 0 離開,照樣退回逐支讀)。整批讀回 `None` 的那幾支再各跑一次 `git show`,讓「想補抓」照舊被記下。我只實測了對應的環境變數,沒實測整套改法。
- **不改的話**:至少在 Issue 筆記寫明部分複製沒有加速。

major 0 條,minor 1 條。

## 四問

**1. 各種特殊情形的輸出與解讀:對,沒有發現錯位或誤判。**

| 情形 | git 2.54 實跑結果 | 這份程式怎麼讀 |
|---|---|---|
| 缺的路徑 | `<spec> missing`,rc=0 | `None`,略過。路徑含空白時切出來可能剛好三段,但最後一段是 `missing` 不是數字,不會誤判 |
| 子模組,目標提交不在本機 | `<oid> submodule`,rc=0 | 兩段,`None` |
| 子模組,目標提交在本機 | `<oid> commit 144` | 大小那趟回數字,內容那趟跳過本體回 `None`,不錯位 |
| 路徑含空白 | 正常回 `blob` | 正確,沒用 `%(rest)` 就不會在空白處切 |
| 缺的短名稱 | `1111 missing` | 這裡用的是「完整提交編號:路徑」,不會有歧義 |

- 舊版 git 對子模組印 `missing`,新版印 `submodule`,兩種都落到 `None`。[改動的郵件討論](https://spinics.net/lists/git/msg503154.html)、[官方文件](https://git-scm.com/docs/git-cat-file)。
- 這次另外用檔案模式濾掉了子模組和符號連結。
- 輸入行尾的 CR 會被 git 剝掉。以 CR 結尾的檔名過不了副檔名篩選,我沒當成發現。

**2. 部分複製:禁止連遠端時行為正確,代價是上面的 F1。**
- 允許連遠端時,本機實測三份缺的物件各啟一次 fetch,是一份一份補抓。官方文件也說[按需抓取是一次一個,所以慢](https://git-scm.com/docs/partial-clone)。
- 禁止時第一份就讓整個程序中止。這份程式沒有連遠端,退回逐支讀,不把缺的當成空檔。

**3. 有沒有明顯更好的做法:沒有。**
- [`--batch-command`](https://git-scm.com/docs/git-cat-file)(2.36 起)可以讓一個程序同時問大小和讀內容,但要自己管互動式管線和逾時。[Gitaly 的做法](https://gitlab.com/gitlab-org/gitaly/-/merge_requests/4820)是長駐服務,情境不同。
- 現在是 1 次問大小,加上每 20 MB 一個程序,程序數已經很少。
- `--buffer` 只省輸出的 flush,我沒量,看不出值得改共用函式。
- `--filter` 是用來排除物件,版本又新,這裡用不上。
- `-Z` 只解決路徑含換行,現有的「整批退回逐支讀」已經處理。

**4. 整體方向:對。** 用 `cat-file` 的批次模式,一個程序讀很多物件,是 git 文件寫明的標準用法。先問大小再照大小湊批,能控住記憶體。
- https://git-scm.com/docs/git-cat-file
- https://git-scm.com/docs/partial-clone

**總結**:方向對,git 輸出的解讀正確;唯一缺口是部分複製缺物件時加速失效(minor,不擋)。

引句:「先一次問完大小,再照大小湊批,」

我只讀了 repo,沒有改任何東西;自己的暫存目錄 `/tmp/lumos-seat-work/code-派審備援整批讀舊版檔案/世界-sonnet` 已刪除。
