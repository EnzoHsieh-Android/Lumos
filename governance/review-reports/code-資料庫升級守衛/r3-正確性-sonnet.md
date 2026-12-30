severity: major

第 3 輪複看結果:上一輪三條重大問題 a、b、c 的原症狀都不再出現。但這次修補帶進兩個新的誤擋(P1、P2),另有一條舊漏放(P3)。

### P1 兩組升級檔同名、又繼承自訂底子時,正確的推送永遠判不出
severity: major
blocking: 是
引句:「return mine.get(max((p for p in mine if said.endswith("/" + p)), key=len, default=""), "")」
file: `scripts/ef_guard.py:122`
依據: repro: 下面的片段(在 repo 根用 `python3.14 -` 餵入)
```
F = 兩個資料夾 Sql、Pg,各有
  2.cs          「using ...Migrations; namespace S; public partial class Add : AppMigration { }」
  2.Designer.cs 「using ...EntityFrameworkCore; namespace S; [Migration("2")] partial class Add { }」
v = ef_guard.Version(只有 grep/read 的假 host, 'x')
print(repr(v.file_of('S.Add','/w/Sql/2.cs')), sorted(v.bodies))
輸出:'' ['Pg/2.Designer.cs', 'Sql/2.Designer.cs']
```
- **輸入**:兩種資料庫各一個專案,升級檔類別全名相同;本體寫 `: AppMigration`,`AppMigration : Migration` 是自家底子。
- **路徑**:本體那支檔沒有 `: Migration`,也沒有 `[Migration]`,所以 `sources()` 不收它。`body_of` 因此回 Designer 檔。
- **讀取器給的位置**:`FileOf` 先看 `Up`,回的是本體 `Sql/2.cs`。它不在 `_named` 裡,而同名有兩個不同值,所以 `file_of` 回空字串。
- **結果**:`_account` 的 `want`(兩支 Designer)對不到 `seen`,丟「EF Core 看不到」。
- **完整 `Check` 重現**(假 host、假讀取器):修前 `found=[]`;修後判不出,點名 `Pg/002_AddPhone.Designer.cs`、`Sql/002_AddPhone.Designer.cs`。
- **影響**:之後每次新增這種同名升級檔都被擋。判不出沒有逐筆放行可用。提示的「補進 projects」也解不了。
- **測試缺口**:新測試的同名案例全部直接寫 `: Migration`,抓不到。
- **未驗**:沒跑真的 dotnet;「`Up` 的除錯資訊指向本體檔」是讀 `FileOf` 推的。

歸因:有證據的修復回歸。同一個臨時腳本分別載入 `git show 9e1ba98c3:scripts/ef_guard.py` 與 HEAD:底子直接寫 `Migration` 時兩版都 `found=[]`,換成 `AppMigration` 後只有修後判不出。

### P2 同短名的資料庫物件被併在一起算編號,正當的還原被擋
severity: major
blocking: 是
引句:「if gone and any(Version(self.host, c).ids(s.context) == self.now.ids(s.context) for c in self.host.past(s.path, self.tip, self.start)):」
file: `scripts/ef_guard.py:620`
依據: repro: `python3.14` 臨時腳本,假 host 加假讀取器跑 `Check.needed()` 與 `run()`
```
歷史:c1 Sql、Pg 各有 001;c2 Pg 加 002_pg;起點 c3 Sql 再加 003_sql。推送:還原 c2。
修前9e1ba98c3 found= [] notes= ['ShopDb 拿掉了原本就有的升級檔 002_pg,快照也跟著改了;…']
修後HEAD found= ['ShopDb 的模型快照改了,卻沒有新的升級檔(多半是升級檔產了又被刪掉,快照沒退回去)'] notes= []
```
- **原因**:`ids(context)` 只認短名,兩組 `ShopDb` 的編號合成一份。
- **走法**:`past()` 依 Pg 快照的歷史只找得到 c1。c1 的合併編號沒有 `003_sql`,而現在有,永遠不相等。
- **影響範圍**:不只兩種資料庫。單一 repo 裡兩個服務的 `AppDbContext` 同名也一樣:B 服務後來加過任何升級檔,A 服務就還原不了。
- **違反**:S19「把主線上的升級檔提交還原,只提醒」。這個 Finding 的 key 是空字串,不能逐筆放行。
- **修法方向**:編號只比「跟這份快照同一組」的升級檔。

歸因:有證據的修復回歸。上面是同一案例在兩版的輸出。

### P3 同短名的另一組已有那個欄位時,忘了產升級檔會安靜放行
severity: major
blocking: 否
引句:「was = [c["tables"] for c in base.good.values() if _short(c["name"]) == s.context] if base else []」
file: `scripts/ef_guard.py:617`
依據: repro: 同一臨時腳本
```
起點:Sql 的資料表定義 v2、Pg 是 v1。推送:Pg 改模型與快照到 v2,沒有升級檔。
修前9e1ba98c3 found= [] notes= []
修後HEAD found= [] notes= []
```
- **走法**:`mine` 這次改成只取 Pg 快照的定義,`was` 仍收起點所有 `ShopDb` 的定義。Pg 的 v2 落在 Sql 的 v2 裡,於是 `continue`。快照與模型一致,所以也沒有欠的操作。
- **觸發條件窄**:兩組的資料表定義要一字不差,例如從同一範本複製、用同一種資料庫的兩個服務。
- **修法方向**:`base.good` 同樣按快照檔挑。

歸因:有證據的原有漏查,兩版輸出相同。這行與這次修補無關,但它是問題 c「改用檔案當身分」沒改到的相鄰處。

## 三問

**① 原問題的修復有沒有行為證據**(臨時腳本,修前 `9e1ba98c3` 對修後 HEAD)

| 案例 | 修前 | 修後 | 判定 |
|---|---|---|---|
| a:刪舊升級檔 001,快照又多一欄 | 只提醒 | 擋「快照改了,卻沒有新的升級檔」 | 已修 |
| b:少編號標記,別檔有註解與三元運算的「冒號加名字」 | `found=[]` | 擋「沒有編號標記」 | 已修 |
| c:同組件名、同類別全名 | 判不出 | `found=[]` | 直接繼承 `Migration` 時已修;自訂底子見 P1 |
| 唯一一支升級檔連快照退回、類別還在 | 擋 | 只提醒 | 已改,符合計劃第 103 行 |

- **其他小問題**:`--project` 改用 `c["file"]`、設定換行的檢查移進 `_facts`(所有 dotnet 呼叫之前)、`AccountKey=` 加進遮蔽規則。這三項和「快照搬家後拿掉另一組」只讀了程式與新測試,沒有另外執行。
- **「唯一一支退回」的出口**:它不再核對模型。這是計劃明寫接受的行為,我不列發現。

**② 修補處與相鄰路徑是否仍成立**
- P1、P2 是不成立的兩處。
- 解衝突部分(讀程式,未跑測試):
  - `cmd_secret_scan` 的參數檢查併進 `_push_gate_args` 後,主線的 `--ci`、`--even-if-off` 檢查都還在,只有多重用法錯時先印哪一句不同。
  - `_ss_settings` 同時保留了 `budget or …` 與 `require`。
  - `_waive_ai_note` 保留了公開紀錄模式不印指紋,筆數的篩選條件等價。
  - 掛鉤、CI、vendored 與錨點清單兩邊的檔都在。

**③ 新發現的同一案例修前修後**:P1、P2 是修前放行、修後擋;P3 兩版都放行。

## 角色卡與圖譜鏡頭
- **be-api-compat**:放行指紋的組成從 `ctx@組件名` 改成 `ctx@資料夾`。這個功能還沒進主線,沒看到舊呼叫端。
- **be-authz**:沒有新增或改動端點,不適用。
- **圖譜**:派工附的固定席筆記因鏡頭計算超時沒有附上,沒有逐條可答的項目。

## 證據包逐條
- **E3bbea49b3824、Ee3b783ab7eea、E95efc2dfff41、Eefa86afcc0e8**(四份帳本):誤報。命中處是 fix-check 紀錄的 `"token": "<32 位十六進位>"` 執行識別碼,不是憑證。
- **Ecd7414da5012、E7d5995b682a7、E1808617bde4c**(`r2-repair.patch`):誤報,是上述帳本行的 diff 複本。
- **E85d3ec105452、Ee6501cbef14c、Ed30f8a79b8fe**(`r2-snapshot.patch`):誤報,同上。
- **E7b53b95df081、E8f5cf8dc280b、E473e25e19d6c**(`r2-repro.txt`):誤報,是遮蔽測試用的假帳密 `admin:abc123XYZ`。
- **E25ef7514b891、E097da29cdd03**:檔案都用 `with` 開關,暫存目錄在 `finally` 清掉,沒有資源問題。
- **pitfalls-stack 五題**:本席未逐題審。

## 未驗範圍
- 沒跑 dotnet、`test_lumos.py`、lumos 閘或 push。
- 讀取器的 PDB 行為沒有實機驗證,包括自訂 `PathMap` 時位置能不能對回。
- `past()` 對合併提交的解析只讀了程式,沒用真的 git 歷史跑。
- 我的臨時目錄已用指定的字面指令刪除。

總結:最高等級 major
