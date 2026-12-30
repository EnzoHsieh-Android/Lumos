severity: major

上一輪的三條重大問題,a、b 在我能跑的 Python 層面修好了。c 只修了一部分:兩組的快照同一次一起搬路徑時,仍會安靜放行。

### P1 兩組同名的快照一起搬路徑時,忘了產升級檔仍會放行(上一輪症狀 c 沒修乾淨)
severity: major
blocking: 是
引句:「or [(e, x) for e, x in rows if _short(x["name"]) == _short(c["name"]) and x["file"] not in here])」
file: `scripts/ef_guard.py:379`
依據: repro: `python3.14 -I r.py <暫存目錄>`(匯入修前、修後兩版 `ef_guard.py`,直接呼叫 `_judge_snapshots`;暫存目錄已刪)
```
before both-moved+pg-col -> PASS
after both-moved+pg-col -> PASS
after control only-pg-moved -> ['Db/Pg/S.cs']
```

失敗場景:
1. 起點有 `Sql/S.cs`(欄位 id、note)與 `Pg/S.cs`(欄位 id),兩組同名。
2. 同一次推送把兩份快照搬到 `Db/Sql/`、`Db/Pg/`。Pg 那份多了 note 欄,卻沒有升級檔(例如產了又刪掉)。
3. `same_set` 照檔案路徑找不到,退到照短名找。起點兩組的快照檔都不在被推那一版,所以兩組都回傳。
4. `_judge_snapshots` 的 `was` 因此混進 Sql 的資料表定義,Pg 的新定義剛好在裡面,於是 `continue`。
5. 快照已經含 note 欄,「欠的操作」也是空的,整道檢查放行。

只搬 Pg 一組時會正確擋下(上面的對照)。`_judge_snapshots` 取回傳值時丟掉了項目(`_e`);`owed` 有優先取同一個啟動專案項目,這裡沒有。
可行方向:退路也先限同一個項目,對到不只一組就當判不出。

歸因:有證據的原有漏查。修前、修後同一案例都放行,本次修補對這個子情況沒有效果。

### P2 唯一一支升級檔的退回判定只比 `.cs`,同時改子模組指標或 `.csproj` 仍放行
severity: minor
blocking: 否
引句:「code = [p for _s, p, _g in touched if p.lower().endswith(".cs")]」
file: `scripts/ef_guard.py:505`
依據: repro: 同一支 `r.py`,假 host 跑 `Check.needed()`
```
sole-delete + Model -> need dotnet False found [] notes ['ShopDb 有一整組升級檔連同快照拿掉了,那一組沒有再查']
sole-delete + Shop.csproj -> need dotnet False found [] notes ['ShopDb 有一整組升級檔連同快照拿掉了,那一組沒有再查']
sole-delete + ShopDb.cs -> need dotnet False found ['snapshot'] notes []
```

失敗場景:模型類別放在 git 子模組 `Model`。一次推送刪掉唯一的升級檔與快照,同時把子模組指標推到改過模型的版本。比對清單裡只有被刪的那三支 `.cs`,判定成「單純退回」。沒有別的升級檔時 `bool(self.now.all)` 是假,不叫 dotnet,直接放行。`.csproj` 換掉帶模型的套件或參考也一樣。

歸因:有證據的原有漏查。上一輪的小問題只修到 `.cs` 改動;修前沒有 `undone` 這個條件,一律放行(修前這點是讀碼判定,沒另外跑)。

### P3 資料庫物件改名、快照檔跟著改名時,被當成「快照改了卻沒有升級檔」(與這次修補無關)
severity: major
blocking: 否
引句:「was = [x for c in mine for _e, x in base.same_set(c, self.here)] if base else []」
file: `scripts/ef_guard.py:636`
依據: repro: 同一支 `r.py`
```
before context-rename -> ['Migrations/StoreDbModelSnapshot.cs']
after context-rename -> ['Migrations/StoreDbModelSnapshot.cs']
```

失敗場景:`ShopDb` 改名 `StoreDb`,快照檔一起改名,資料表完全沒變,本來就不需要新升級檔。路徑和短名都對不上,所以 `was` 是空的。`_undone` 的 `before` 也是空的,於是擋下,還建議「重產升級檔」。

歸因:與這次修補無關。修前、修後都擋。

## 三問

**① 原問題的修復效果有何行為證據?** 我自己另寫片段跑兩版,只驗 Python 判定層:

| 上一輪症狀 | 修前 | 修後 | 判定 |
|---|---|---|---|
| a 兩組同名、本體繼承自家底子 | `file_of` 回空字串(判不出) | 回 `Pg/2_Drop.Designer.cs` | 修好(Python 端) |
| b 還原一組、另一組後來加過 | 擋 | 只提醒 | 修好 |
| c 只有一組的快照搬路徑、沒升級檔 | 放行 | 擋 | 修好 |
| c 兩組一起搬 | 放行 | 放行 | 沒修好(P1) |
| 小問題:刪唯一一支又改模型 | 放行(讀碼) | 改 `.cs` 會擋 | 部分修好(P2) |

c 在快照不搬的情況,我只看了作者的 `r3-repro.txt`(修前紅)與修後的通過數,沒有自己重跑。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- **保留案例,兩版結果相同:** 單組還原仍只提醒;刪掉的是另一支升級檔、快照卻退回舊樣子,仍擋下。
- **讀碼走過、沒發現新問題:** `_whole` 缺 `every` 時會落到「結果檔不對」;`past` 遇到根提交回 `None`,`alike` 接得住;`explain` 改回傳快照檔後,呼叫端用法一致。
- **「判不出」沒有新的放行出口:** `file_of` 對不出回空字串時,`_account` 仍會擋,`_undone` 看到 `""` 也不放行。

**③ 新發現的案例在修前、修後各是什麼結果?** P1 放行→放行;P2 放行→放行;P3 擋→擋。沒有找到由這次修補造成的回歸。解衝突那段在審查檔裡沒有內容可審。

## 證據包逐筆

**密鑰命中(22 筆,全部誤報)**

- 誤報: E3bbea49b3824, Ee3b783ab7eea, E95efc2dfff41, Eefa86afcc0e8 理由:治理帳本 `fix-check` 事件的 `token` 欄,是 32 字元的紀錄去重代號(`scripts/lumos:25019` 附近把它當去重鍵),不是任何服務的憑證。
- 誤報: Ecd7414da5012, E7d5995b682a7, E1808617bde4c, E85d3ec105452, Ee6501cbef14c, Ed30f8a79b8fe, E4c26a96290b9, Ed70ce58fa7c4, E0825f08f1be2, Ea91bf106c4a8, E8c144b27cb1f 理由:審查卷證裡的差異檔抄到同一批帳本代號。
- 誤報: E7b53b95df081, E8f5cf8dc280b, E473e25e19d6c, Eaec6f563d06d, E60d3c252806a, E7fe7a844e857, Ef0882a3fe7cd 理由:遮密碼功能的測試假資料(`admin:abc123XYZ` 打 `https://x`)及其輸出與差異檔複本。

**其他**
- E04432198332d、Eca51c9b11b94:兩處都是 `with open(...)`,會自動關檔,不是問題。
- 棧別題 py-eventloop、py-parallel:這次改動沒有非同步或並行。
- py-external:沒有新增對外呼叫。
- py-hotpath、py-memory:`_undone` 每個舊提交建一次 `Version`,最多 20 個,分批讀檔。沒發現問題,也沒有量測。
- 角色卡 be-api-compat、be-authz:這是本機與 CI 的檢查工具,沒有對外端點,不適用。
- 固定席圖譜筆記這次沒附,沒有逐條要答的。

## 沒驗到的範圍
- 沒跑 `test_lumos.py`、dotnet 或任何閘。
- C# 讀取器的 `FilesOf`/`Pdb` 只讀過,沒編譯;a 的端到端效果靠作者的真實 EF 考題,我沒重跑。
- P1、P2 的重現用假資料直接呼叫函式,沒有走完整推送流程。
- 暫存目錄已用指定的字面指令刪掉;repo 沒有改動。

總結:最高等級 major
