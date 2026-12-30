severity: minor

上一輪兩條重大問題(清單漏列、兩個啟動專案重複列)照讀碼和小片段看,都修掉了。擋不擋的判法沒有因這次修補變寬。只找到兩條清單措辭與呈現上的小問題。

## 發現

### P1 快照其實沒有種子資料,訊息卻斷言「種子資料的值不一樣」
severity: minor
blocking: 否
引句:「可是種子資料的值不一樣,自己用 git diff 看快照檔」
file: `scripts/ef_guard.py:438`
依據: repro: 下列指令(只呼叫 `_tidy` 與 `snapshot_change`,不需 dotnet)
```
python3.14 -B -c 'import sys;sys.path.insert(0,"/Users/enzo/orca/workspaces/lumos-toolchain/ef-upgrade-guard/scripts");import ef_guard as g
a="AddCheckConstraint T.CK Sql=[A] > 0 AND\n[B] > 0";b=a.replace("\n"," ")
c=lambda s:{"shape":[s],"tables":["x"+s],"migrations":[]}
m,w=c(a),c(b);g._tidy([m,w]);print(g.snapshot_change([m],[w],["2"])[0][0])'
```
```
快照記的資料表沒有少、也沒有多;可是種子資料的值不一樣,自己用 git diff 看快照檔
```
- **哪裡錯**:`tables` 比的是原始字串,`shape` 先經過 `_line`(`ef_guard.py:307`),換行與 tab 都併成空格。
- **失敗場景**:快照裡的檢查條件、註解或字串預設值只差換行或 tab,而且完全沒用 `HasData`。這時訊息叫人去找種子資料,那裡什麼都沒有。同一段最後一行「其他每一項都比了」也讓人以為不必看別的。
- ⚠ 另一個可能的觸發是只有欄位順序不同(例如 `HasColumnOrder`):`CreateTable` 的 `Columns` 順序在 `tables` 裡有,逐欄排序後的 `shape` 裡沒有。這一條沒跑 dotnet,未能重現。
- **不影響擋不擋**:兩行照樣要寫。
- **歸因**:有證據的修復回歸。同一組輸入在修前 1eb07530c(`git show 1eb07530c:scripts/ef_guard.py` 匯出後同樣呼叫)印的是「可是下面說沒有列的那些不一樣」,沒有指定原因;修後指定成種子資料。

### P2 長的項目只在 400 字之後不同時,「少了」和「多了」印出兩行一模一樣的字
severity: minor
blocking: 否
引句:「差異清單:最多列 30 項,其餘只講幾項;一項太長就截掉、講明。」
file: `scripts/ef_guard.py:424`
依據: repro: 下列指令
```
python3.14 -B -c 'import sys;sys.path.insert(0,"/Users/enzo/orca/workspaces/lumos-toolchain/ef-upgrade-guard/scripts");import ef_guard as g
p="AddCheckConstraint T.CK Sql=[S] IN ("+",".join("%03d"%i for i in range(120))
c=lambda s:{"shape":[s],"tables":[s],"migrations":[]}
o=g.snapshot_change([c(p+")")],[c(p+",999)")],["2"])[0];print(o[1][8:]==o[3][8:], o[1][-10:])'
```
```
True …(後面太長,沒印)
```
- **失敗場景**:列舉值很多的 `CHECK ... IN (...)`,退回時尾端少一個值。清單顯示 `-` 與 `+` 兩行字面相同,人看不出改了什麼。
- **另一種觸發**:屬性照字母序印,一段很長的 `Comment` 會把排在後面的 `DefaultValue`、`MaxLength` 擠出 400 字。
- **緩解**:有講明「後面太長」,技能頁也叫人用 `git diff`;指紋用的是完整字串,不受影響。
- **歸因**:這次修補引入的呈現限制(截斷是新加的,檢查條件內容也是這次才列)。修前 1eb07530c 的讀取器根本不列 `Sql`,只會說沒列,所以不算行為退步。修前真實讀取器輸出未跑,因為不准跑 dotnet。

## 上一輪問題是否修好(修復效果的行為證據)

| 症狀 | 判定 | 證據 |
|---|---|---|
| a 清單漏列唯一索引、外鍵刪除行為、檢查條件 | 讀碼判定修好,**真實行為未能重現** | `Shape`/`Keyed`/`Rest` 走訪全部屬性與註記,只濾掉 null、非可空 bool 的 false、前半已講的欄位。修前紅的紀錄在 `r8-repro.txt`(Good03/08/09 三條);修後綠我沒跑。 |
| b 兩個啟動專案重複列 | 修好 | 自跑片段:兩個項目、各少一個 `q`。修前印「少了 2 項」,兩行 `q`;修後「少了 1 項」。 |
| 只刪升級檔沒提醒 | 修好 | 拿掉的那幾支有操作時固定加那句。起點讀不出來或沒有任何操作時不加,合理。 |
| 換行多印一行(兩處) | 讀碼判定修好 | `cut` 的編號與子模組路徑都套了 `_line`,兩處各有新考題。 |
| 搬資料夾同時退回沒講分開推 | 修好 | 該組合走到「模型快照改了」那一支,訊息已補「退回升級檔的分開推」。 |

## 修補有沒有弄壞別的行為
- **完整內容沒有變少**:逐行對照新舊 `Detail`。型別名、屬性排除條件、排序、註記、巢狀操作與集合的展開都相同,所以指紋、比兩版、`tables`/`owed` 不受影響。這是讀碼結論,沒用 dotnet 比對實際輸出。
- **擋不擋**:`snapshot_change` 只產生文字和 `snap` 指紋的材料。聯集後指紋不再隨啟動專案項目數重複,指紋仍綁拿掉哪幾支和前後快照內容。沒看到任何路徑從擋變放行。
- **私密內容**:`values=False` 仍濾掉 `Values` 與 `KeyValues`。預設值、註解、檢查條件現在會印出來,屬於已裁決的「只有種子值不列」。
- **死碼與文件**:舊的區域函式已移除,新增的匯入與常數都有使用。技能頁、計劃、程式三處描述一致;搜舊措辭沒找到殘留。
- **配對案例**:repair 組(差異清單、接成一行)我只獨立驗了聯集與訊息文字。preserve 組(指紋綁定、說明只放行自己那件、固定兩行、判不出照擋)**未判定**,因為不准跑測試檔;僅讀碼沒看到相關邏輯被改。
- **測試判準**:聯集改回相加,「少了 1 項」那條會紅。`Rest` 若把可空 bool 的 false 或 `DefaultValue=False` 一起濾掉,Good08 那條應會紅(推論,未跑)。外鍵刪除行為沒有專屬斷言,但走同一個 `Rest`,講不出具體改壞,不另開條。

## 角色鏡頭與固定席
- **be-api-compat**:`efmig:snap:` 指紋的材料內容變了。這道功能還在本分支、尚未上主線,沒有舊放行要相容。
- **be-authz**:沒有端點,不適用。
- **固定席筆記**(`r9-lens.txt`):bound-tests-gate、guard-kill、授權與歸屬、lumos-cli-read 的合約都不受影響。這次修補在 `scripts/lumos` 只換兩個內容指紋常數,SPDX 檔頭與白名單沒動。
- **新增殘留**:`governance/residual-index.json` 與 `docs/.governance-log.jsonl` 在修補範圍和整個範圍都沒有差異,所以沒有要逐條答的。

## 密鑰命中逐條(54 筆,全部誤報)

誤報: E3bbea49b3824, Ecd7414da5012, E85d3ec105452, Ed70ce58fa7c4, E9c850903da85, E0899fadf3b56, E636c8bb0daa8, Efc970b567c66, E849e3976fa73, Ee3b783ab7eea, E7d5995b682a7, Ee6501cbef14c, E0825f08f1be2, Ea456e26771a6, E558f6315872f, E9144e276b7bf, Ea1cbdbdb45c7, E0da5f5b0cfbb, E95efc2dfff41, E1808617bde4c, Ed30f8a79b8fe, Ea91bf106c4a8, E947900c5e652, E95e246a6970b, E0f3fdd85540f, E1932665a39c7, E0175ed00ec2e, Eefa86afcc0e8, E4c26a96290b9, E8c144b27cb1f, E9ee5cf37907c, E93375b89eb09, Eca98c8792fe0, Ecb8690cc79d8, E7aa44c212ef7 理由:都是治理帳 `fix-check` 事件的 `token` 欄,或審查用 patch 裡抄到的同一行。它是事件去重編號,`scripts/lumos:29031` 的說明寫明舊帳是 32 個十六進位字,不能拿來登入任何東西。

誤報: E7b53b95df081, E8f5cf8dc280b, E473e25e19d6c, Eaec6f563d06d, E7fe7a844e857, E919a1e864bee, E3ee3434cd03e, Ec5b0aeebbb43, E9c44caa2d5c3, E3a0f5abdaf2a, E60d3c252806a, Ef0882a3fe7cd, Edd49f4c35f74, E6b4fbbea612b, E03e33c770855, Ed6bbc6826c65, Ee7db079a4b2d, E39ba1a4affca, E307e48e228be 理由:都是遮蔽功能考題的假帳密 `admin:abc123XYZ`,主機是 `x`,來源 `scripts/lumos_tests/test_108_choice_cov.py:1926`,出現在卷證裡的是抄本或引述。

其他證據:`pitfalls` 兩筆資源位置與五題棧別題,跟這次修補改到的行沒有新增的併發、外呼或資源持有。這次只多了字串處理,沒發現問題。

## 未驗範圍
- 沒跑 dotnet、`test_lumos.py` 或任何閘,C# 讀取器的實際輸出全靠讀碼。
- `GetProperty(p.Name)` 在某個 EF 操作型別上是否會因同名屬性丟例外,沒用真實 DLL 驗;丟了會走「判不出」,是擋不是放。
- `shape` 現在含 `ClrType`。泛型型別的全名帶組件版本,同一次推送升目標框架時清單可能多出假差異,未驗。
- 上一輪席報告與 intake 其餘各節照指示沒讀。
- 實驗目錄已用字面路徑刪除,repo 沒有改動。

總結:最高等級 minor
