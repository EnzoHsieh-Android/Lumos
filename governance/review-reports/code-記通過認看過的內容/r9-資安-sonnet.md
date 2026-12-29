severity: clean

資安席沒有發現。這次修補的兩處都實跑過修前修後,清暫存與補抓不再讓 git 整理使用者的專案。本輪沒有 F 編號的條目。

## 原專案上跑的 git 指令與寫檔

依據:用 PATH 攔截記下 `git` 指令,並比對原專案 `.git` 每個檔前後的內容指紋。

| 指令 | 路徑 | 會不會寫 | 會不會自動整理或清理 | 依據 |
|---|---|---|---|---|
| `rev-parse`(根目錄、`HEAD`、`^{commit}`、淺複本、物件庫位置) | 三條 | 不寫 | 不會 | 實跑,`.git` 無差異 |
| `remote`、`for-each-ref`、`config`、`symbolic-ref` | 三條 | 不寫 | 不會 | 實跑;有遠端時才走的幾道,由部分複製的 `.git` 比對涵蓋 |
| `ls-files`、`show -s`、`version` | loop next、記帳、記通過 | 不寫 | 不會 | 實跑 |
| `hash-object -t tree --stdin`(沒有 `-w`) | loop next、記帳 | 不寫 | 不會 | 實跑 |
| `status --porcelain`(兩次) | freeze、loop next、記通過 | 可能改寫索引裡的檔案時間快取 | 一般專案不會 | 官方文件 `git status` 的 BACKGROUND REFRESH;小 repo 實驗索引指紋有變。內容與暫存狀態不變 |
| `diff-tree`(只有部分複製缺資料夾清單時) | 三條 | 只新增物件包 | 修後不會 | GIT_TRACE |
| `fetch … --no-auto-maintenance`(只有缺檔案內容時) | 三條 | 只新增物件包 | 不會 | GIT_TRACE |

git 以外的寫檔:
- **凍結**:材料與分包寫在 `governance/review-reports/` 底下。
- **記帳與記通過**:寫帳本、治理帳與本機記號。
- **讀卷證**:`.git/lumos-evidence.reading` 記號檔。
- **暫存**:在 TMPDIR 建隔離目錄、用完刪掉,並清掉超過一天的 `lumos-cover-*`。

## 實跑結果(修後 5f467947)

- **工作區資料夾不在、內容已 `add`、游離 HEAD**:freeze、loop next、記通過(擋下)、記帳成功、記帳被拒,`.git` 前後都沒有差異。工作區搬回來後 `status` 仍是 `A  z.py`。
- **暫存區殘骸**:
  - 過期的資料夾刪掉了;資料夾裡指向別人目錄的捷徑沒有被跟過去。
  - 同前綴的捷徑與一般檔原封不動,捷徑指向的別人資料夾還在。
  - 懸空捷徑也沒事。
- **部分複製**(`blob:none`、`tree:0`,另加一組第二個只設了 `partialclonefilter` 的遠端):
  - 全域設定刻意打開 `gc.auto=1`、`worktreePruneExpire=now`、`fetch.prune`、`pruneTags`、`followRemoteHEAD=always`。
  - 結果只多了物件包;沒有移除任何檔,`config` 沒變,trace 裡沒有 maintenance、gc、prune。
- **同一組實驗換回修前 ef1e2bce**:四個複本的工作區登記都被 `worktree prune` 刪掉,兩個 `tree:0` 複本還跑了 `git maintenance run --auto`。

## 三問

**① 上一輪的兩條重大問題修好了嗎?** 兩條都修好了。測試逐支跑;修前是把修後的測試檔放到 ef1e2bce 的程式上跑。

| 測試 | 修前 | 修後 |
|---|---|---|
| `t_cover_freeze_sweep_spares_worktrees` | 3 過 2 敗(登記被刪、`not a git repository`) | 5 過 0 敗 |
| `t_cover_freeze_binary_becomes_submodule` | 3 過 12 敗(全是 `lost 111111111111`) | 15 過 0 敗 |
| `t_cover_freeze_fetches_missing` | 15 過 1 敗(`tree:0` 順手整理原專案) | 16 過 0 敗 |

**② 有沒有弄壞別的行為、有沒有夾帶?**
- 上面列的正常路徑與錯誤路徑仍成立。
- `scripts/` 的改動只有派工詞講的那四項,沒看到夾帶。
- 沒跑整套測試,也沒跑其他 `t_cover_*`,所以不下整體無回歸的結論。

**③ 跟旁邊同類的做法一不一樣?** 沒有新檔。`_review_cover_sweep` 和 `_isolated_worktree_sweep` 的差別是不下 git 指令、多查擁有者、沒有保留標記。隔離目錄本來就沒有保留現場的用法,這個差別合理。

## 三類鏡頭

- **提示注入**:已看,無。這次沒有新的自由文字進到派工詞或指令。
- **讀寫與執行越界**:已看,無。新的刪除只限 TMPDIR 裡自己前綴、自己擁有的資料夾,捷徑不跟過去。新增的 git 參數是固定字串,指令用清單呼叫,不經 shell。
- **非刻意就能走過的守衛**:已看,無。`_opaque` 只影響材料怎麼印,哪些檔沒人看仍由整棵樹比對決定。刻意偽造一個指向某支檔內容編號的子模組指標,可能讓該檔少印,但仍會寫「沒有印全」;這屬範圍外。
- **併發類檢核題**:範圍外,標誤報。

## 密鑰命中(47 筆)

核法是逐筆到它指的提交讀那一行,看欄位名與值的形狀。
- 34 筆是帳本的 `token`,值是 `CANARY-` 開頭的 15 字收據編號。
- 11 筆是治理帳的 `token`,值是 32 位十六進位的隨機事件識別碼。
- 2 筆(E523589e614a2、E3b37acbec13d)是上一輪證據包裡的 `fingerprint` 欄,是命中內容的雜湊摘要。

- 誤報:Eb3185f7acf84、Ebe2390231e6e、Effddc0a3fa39、E4f5cebdc2559、E13f485019fdf、Efab42dc5adfb、Ee85582885eeb、Ed77750c2f7fa、E5ae83692f405、E73b0161d8d1d、E4b5b124895a2、Ed77945070f39、Ebab278c73c3e、E3f8c807f64a4、Ebf5899562cd0、E81f36b1cca58、E3dae829d3d3d、E2bdecc49f1cb、Ef5549a3d605d、Edc9b1a4f337d、E9fb498afdb8f、E7317c9a5900d、E8396dba1fa3a、E91f3672626dd、E607e029cbcb9、E018ad0af84b7、E7a57cb06d2d7、E455fe90ebee8、Eb0b0f698e5ff、Ecdb5ac692270、E0e1e4bb66153、Eb1e4240ed69f、Eea28cc8f5d0e、E508332e43dea、Edc7eb159b664、E212a25f1fad7、E5fed4ef99611、E2844f0ad2105、Ebaa2bc99aa3d、Eb5d9bc1c23fa、E163770b20799、Ed32125b94417、E1b800aaed003、Ed9b5d8e61eef、E7dd53540eed3、E523589e614a2、E3b37acbec13d 理由:都是審查帳的隨機識別碼或指紋摘要,不能拿來登入任何東西。

其他證據:Ea63315325eeb(資源)與五題棧別題不屬資安面,不判。

## 固定席筆記(讀 r9-lens.txt,只對照這次修補)

- `canary-record未落盤事件`:記帳成功時帳確實寫入,被拒時回 2;這次沒改寫帳那段。
- `vendored測試套件在消費端假紅`:牽連的 pre-commit 掛鉤這次沒改。
- `loop-convergence-recording`、`pitfalls-code-loop`:判定與記帳邏輯沒改。
- `design-loop`(合約:處置閘第五步的條款綁定):這次沒碰那段。
- `lumos-cli-read`(合約:search 的排除規則):這次沒碰搜尋。
- `測試執行器`:只在既有測試分檔加案例。
- `測試假綠形態`(合約:翻紅釘要有前置斷言):新測試有前置斷言,例如「原專案登記著那個不在的工作區」「舊的隔離目錄真的清掉了」;修前確實翻紅。
- 只列名的其他節點:沒有逐篇讀,未判定。
- **新增殘留**:沒有。`residual-index.json` 與 `.governance-log.jsonl` 在整個範圍沒有改動,`docs/.ledger` 沒有新增 `residual-ask` 列,所以沒有換編號重問或第二代理要核對。

## 沒驗的範圍

- **記通過的另外兩道檢查**:「新增告警與表態」兩道在我的實驗裡換成直接放行,它們在原專案跑什麼沒有列進表。
- **部分複製裡的 `status`**:若暫存區的改名需要本機沒有的內容,理論上會觸發 git 自己的自動整理。這和使用者自己跑 `git status` 一樣,我沒有重現。
- **另外四處共用清理呼叫端**:照派工詞不在範圍。
- **秘密掃描沒看到的部分**:1 支太大或讀不到的檔、3 筆合併提交。

我的席位目錄與三個 `/tmp/rc9.*` 都已刪掉,原工作目錄的 `git status` 和開始時一樣。
