severity: major
**資源席審查結果:1 條 major、2 條 minor。** 實測用的是暫存 repo 和小段 Python,沒有跑 dotnet、測試總檔或任何閘。暫存目錄已用指定的字面指令刪掉,被審的 repo 沒有改動。

## R1:暫存工作樹「建立中」和「收掉中」被終止,整份簽出會留下來

severity: major
blocking: 是
引句:「_LINT_WT_REG["borrowed_dirs"].add(wt.scratch)」
file: `scripts/lumos:74633`
依據: repro: 暫存 repo 加 `_EfgHost.worktree`,送 SIGTERM。「add」組用 `post-checkout` 掛鉤睡 4 秒停在建樹中;「cleanup」組把 `worktree remove` 前面墊 4 秒。

```
add2 rc 143
 leftover: ['/lumos-efguard-6s1r2gdo/wt/a.cs']
 worktrees: 2
cleanup rc 143
 leftover: ['/lumos-efguard-4ykovqom/wt/a.cs']
 worktrees: 2
```

1. **建立中:** 暫存資料夾要等 `git worktree add` 整個做完,才登記進 `borrowed_dirs`(74633)。大 repo 的簽出、LFS 或 `post-checkout` 掛鉤可能要跑很久。這時收到 SIGTERM 或 SIGHUP,處理器看不到這個資料夾,接著 `os._exit`,`finally` 不會執行。
2. **收掉中:** 74637 先 `discard` 取消登記,之後外層 `_isolated_worktree` 的 `finally` 才做 `git worktree remove --force` 和 `rmtree`。跑完的樹裡有整套 bin/obj,刪除要花時間。這段收到訊號,一樣沒人刪。
3. **後果:** 系統暫存區留下整份簽出(收掉中那種還含建置產物),使用者的 repo 也多一筆工作樹登記。清殘骸只收超過一天的(`_ISOLATED_WT_STALE_SEC = 86400`),而且要等下次真的又開工作樹才跑。建立中被殺的登記可能帶「初始化中」的鎖,既有註解寫明單一個 `--force` 和 prune 收不掉。這一點本次未另外實測。
4. **違反的條款:** S21 寫「被中斷或終端關掉…刪掉暫存」。
5. **測試沒抓到:** `t_efg_no_leftovers` 只在「建置中」送訊號,這兩個空窗沒有案例。
6. **修法方向:** 資料夾一建好就登記(在 `_isolated_worktree` 內、`worktree add` 之前),收完才取消登記。

## R2:找「改到哪些升級檔」這一步是二次方,而且不受時間上限管

severity: minor
blocking: 否
引句:「if not check.needed():」
file: `scripts/ef_guard.py:91`
依據: repro: 直接載入 `ef_guard.changed_migrations`,餵一支含 N 個類別的 `.cs`。

```
1000 classes 350 KB 1.25 s
2000 classes 702 KB 5.04 s
4000 classes 1405 KB 26.86 s
```

1. `needed()` 走到 `changed_migrations`,它一次讀進**所有**改到的 `.cs`,不只升級檔。起點算不出來(空樹)時,就是整個 repo 的 `.cs`。
2. 每支檔的每個類別,都做一次 `_NAMESPACE.findall(code[:m.start()])`,等於複製前綴再從頭掃一遍。類別數加倍,時間約變成 4 到 5 倍。
3. 分支改到一支 4000 個類別的產生碼(API 用戶端、DTO)時,每次推送多卡約 27 秒;8000 個推估要兩分鐘左右(未實測)。
4. 這段發生在 `host.started` 設定之前(74807),`budget_sec` 管不到,也沒有任何提示。
5. **修法方向:** 每支檔只掃一次命名空間位置,再用二分查;或只讀 `tip.all` 裡已知的升級檔路徑和名稱對得上的檔。

## R3:升級檔全部一次讀進記憶體,沒有總量上限

severity: minor
blocking: 否
引句:「got = _nodehome_cat_blobs_capped(self.root, [self._tree(rev)[p][1] for p in paths], _EFG_CODE_MAX)」
file: `scripts/ef_guard.py:83`
依據: file: `scripts/lumos:67453`(既有函式有 `max_total_bytes`,這裡沒給)

1. `Version` 把 grep 到的升級檔與快照整批讀進來,被推版和起點版各一次。每支 `.Designer.cs` 都帶一份完整模型,總量大約是「升級檔數 × 模型大小」。
2. 例如 500 支 × 300 KB,約 150 MB。同一時刻記憶體裡有 `cat-file` 的整包輸出、切出來的位元組、解碼後的字串,粗估峰值 450 到 600 MB。這是逐行推算,**未能重現**。
3. 只有單檔 20 MB 的上限。`git cat-file` 超過 60 秒時,會以「git 讀不出那一版的檔案內容」擋下,調高 `budget_sec` 沒有用。
4. **修法方向:** 分批讀,讀完一批抽出 `Source` 就丟掉。

## pitfalls manifest(2 條)

兩條都是誤報。

誤報: E19ab8421e987, E5fdddf0fa901 理由:`ef_guard.py:255` 與 `_EfgHost._tail` 的 `open` 都在 `with` 裡,離開區塊就關檔,讀取量也各有上限(50 MB、1 MB)。

## 固定席筆記

派工詞寫明這次沒附(鏡頭計算超時),所以沒有逐條判。

## 查過、沒列為發現

- **建置中被 SIGTERM 或 SIGHUP:** 程序群組和暫存都有登記,有測試。
- **Ctrl-C:** 走 `_lint_wait` 的例外收尾和各層 `finally`。這是讀碼結論,沒有實測,現有測試也沒送 SIGINT。
- **關掉寫檔大小上限:** 畫面輸出每 0.2 秒量一次,超過 50 MB 就收掉。其他寫出的檔受 300 秒上限限制,並隨暫存工作樹一起刪,我沒找到具體的塞爆磁碟情境。
- **多個 ref 的時間累計:** 用完會擋下,沒看到放行的路。

總結:最高等級 major
