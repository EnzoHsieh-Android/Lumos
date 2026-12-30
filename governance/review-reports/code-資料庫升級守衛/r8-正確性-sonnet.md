severity: major

上一輪兩個重大症狀裡,b(退掉手寫塞資料的升級檔過不了)已經解開。a(退到半套版本、寫一行就放行)現在要寫兩行並列出差異,是否放行改由人判斷。這次新寫的差異清單本身有兩處重大問題:有些改動漏列而沒講,多個啟動專案時會重複列。

### P1 差異清單看不到索引唯一性、外鍵刪除行為、檢查條件等改動,訊息卻說只有預設值、註記、種子值沒列
severity: major
blocking: 是

引句:「static string Keyed(MigrationOperation o) => Say(o) + (o.GetType().GetProperty("Columns")?.GetValue(o) is string[] many ? $"({string.Join(",", many)})" : "")」

file: `scripts/templates/ef-guard-reader.cs.txt:178`

依據: repro: `cd scripts && python3.14 -B -c`,呼叫 `snapshot_change`,`was` 的 shape 是 `["CreateIndex T.IX(A)","T.B:int 必填"]`,`mine` 是 `["CreateIndex T.IX(A)"]`,兩邊 `tables` 的索引定義不同

```
['快照少了 1 項:', '      - T.B:int 必填', '只比得出資料表、欄位的型別與可空、鍵與索引、種子資料的筆數;預設值、註記、種子資料的值沒有列', '拿掉的那幾支沒有任何操作']
```

1. `Shape` 對索引、外鍵、檢查條件都走 `Keyed`。`Say` 對它們走 `_ => name`(同檔第 192 行),`Keyed` 只再補欄名與目標表。
2. 所以這些不在清單裡:索引唯一與否、過濾條件、排序方向,外鍵的刪除行為與目標欄,檢查條件的 SQL。欄位的計算式與定序也沒列。
3. 場景:退掉加欄位 B 的升級檔,同一次模型與快照一起把某個唯一索引改成不唯一,忘了產升級檔。模型等於快照,不算欠。清單只列「少了 B」,寫兩行就放行。正式資料庫仍是唯一索引,程式以為不是,寫入會撞。
4. 這不是已接受的取捨。取捨②說「會列出來提醒」,這裡沒列;取捨④只免掉預設值、註記、種子值。
5. 只有這些東西不同時,會印「可是下面說沒有列的那些不一樣」,但下一行的「沒有列」清單不含它們,讀的人會以為只是預設值之類。
6. C# 端沒有實跑(不准跑 dotnet),`Keyed` 省略哪些屬性是讀碼得出的。

歸因:有證據的修復回歸。修前版本的 `_judge_snapshots` 用主線歷史比快照內容,多改一塊就擋下「模型快照改了,卻沒有新的升級檔」(我用假 host 跑修前版確認)。修後同一情境只剩兩行可放行的說明。

### P2 有兩個以上啟動專案項目看到同一份快照時,差異清單重複計數,還會把真正的差異擠出 30 項之外
severity: major
blocking: 是

引句:「now, old = (collections.Counter(x for c in v for x in c["shape"]) for v in (mine, was))」

file: `scripts/ef_guard.py:428`

依據: repro: 呼叫 `snapshot_change`,`mine` 與 `was` 各放兩份相同的段落(兩個啟動專案項目)

```
['快照少了 2 項:', '      - T.B:int 必填', '      - T.B:int 必填', ...            ← 實際只少 1 欄
快照少了 40 項: 15 ['      還有 10 項沒列出']                                   ← 實際少 20 欄,只看得到 15 欄
```

1. `now.sets()` 的形狀是 `{快照檔: {項目: 段落}}`。`_judge_snapshots` 把所有項目的段落整串傳進來,這裡又全部相加。
2. 多個項目是文件教的正常設定:`projects` 列 API 加 Worker,或同一專案用不同 `args`。這時每一欄出現 N 次,項數乘 N。
3. 重複項占掉 30 項上限,真正多出或少掉的欄位可能沒印出來,而人正是靠這份清單判斷。
4. 兩邊項目數不同時更糟,例如這次推送才加第二個項目、起點只建得出一個。整份快照會被列成「多了」,並附上「忘了產升級檔」的提醒。這一點是讀碼推得,未重現。
5. `did` 有按編號去重,`shape` 沒有。考題全部只用一個項目,抓不到。

歸因:有證據的修復回歸。修前版本沒有 `shape` 與清單(`grep -c "snapshot_change\|shape"` 得 0),這段是修補新增的。

### P3 只刪了升級檔、快照沒退時,訊息寫「沒有少、也沒有多」,沒有任何提醒
severity: minor
blocking: 否

引句:「out = ["快照記的資料表沒有少、也沒有多" + ("" if same else ";可是下面說沒有列的那些不一樣,自己用 git diff 看快照檔")]」

file: `scripts/ef_guard.py:435`

依據: repro: 假 host 跑 `_judge_snapshots`,拿掉 002(AddColumn T.D),快照仍含 D

```
== old 只刪升級檔、快照沒退 ['back', 'nokey']   … 模型快照還記著 002 做的改動,那幾支卻拿掉了
== new 只刪升級檔、快照沒退 ['back', 'snap']    快照記的資料表沒有少、也沒有多 … 002 做的:AddColumn T.D
```

1. 「多出來」時有提醒,反方向(拿掉的那幾支加過東西、快照卻沒少)沒有。
2. 這正是最常見的手滑,結果是資料庫少一欄。「沒有少、也沒有多」讀起來像沒事。
3. 說明文件 `skills/csharp-idioms/ef-guard.md` 有寫「加過東西卻沒有少=模型沒有跟著退」,擋下訊息沒寫。
4. 上一輪症狀 a(半套版本)同理:清單只列「少了 E」,005_D 加的 D 沒退,要人自己拿兩段清單對出來。

歸因:有證據的修復回歸(訊息與放行層面)。放行本身是協調者裁定的設計,缺的是提醒。

### P4 「升級檔編號夾換行」只修了退回那幾句,舊升級檔少做一步那句仍會多印一行
severity: minor
blocking: 否

引句:「self.found.append(Finding("", "snapshot", s.path, f"{s.context} 主線上的升級檔 {'、'.join(sorted(cut[s.path]))} 少了原本的操作,也沒有新的升級檔",」

file: `scripts/ef_guard.py:699`

依據: repro: 假 host 跑 `_judge_snapshots`,`cut` 的編號為 `002_A\n擋下:假的一行`

```
'Ctx 主線上的升級檔 002_A\n擋下:假的一行 少了原本的操作,也沒有新的升級檔'
```

`_efg_say_found` 按 `\n` 切開逐行印,所以第二行看起來像這道檢查自己說的話。同一段函式裡 `gone` 已經套了 `_line`,`cut` 漏了。

歸因:有證據的原有漏查。修前第 670 行是同一句,沒有 `_line`。

### P5 退回與搬升級檔資料夾同一次推送,仍沒有放行可寫(與這次修補無關)
severity: minor
blocking: 否

引句:「mine, was = [*now.sets()[s.path].values()], [*pairs.get(s.path, {}).values()]」

file: `scripts/ef_guard.py:697`

依據: file: `scripts/ef_guard.py:697`

`paired` 靠路徑或資料表完全相同配對。搬資料夾又退回時兩者都對不上,`was` 是空的,`gone` 也空,落到「模型快照改了,卻沒有新的升級檔」。分兩次推可以過,但訊息只提到「加減一整組」要分開推。未實跑。

歸因:原有問題(修前同樣從 `pairs` 取 `gone`),與這次修補無關。

### 密鑰命中逐條判定(48 筆全部誤報)
我逐筆開了對應行。

誤報: E3bbea49b3824, Ee3b783ab7eea, E95efc2dfff41, Eefa86afcc0e8, Ecd7414da5012, E7d5995b682a7, E1808617bde4c, E85d3ec105452, Ee6501cbef14c, Ed30f8a79b8fe, E4c26a96290b9, Ed70ce58fa7c4, E0825f08f1be2, Ea91bf106c4a8, E8c144b27cb1f, E9c850903da85, Ea456e26771a6, E947900c5e652, E9ee5cf37907c, E0899fadf3b56, E558f6315872f, E95e246a6970b, E93375b89eb09, E636c8bb0daa8, E9144e276b7bf, E0f3fdd85540f, Eca98c8792fe0, Efc970b567c66, Ea1cbdbdb45c7, E1932665a39c7, Ecb8690cc79d8 理由:都是治理帳紀錄裡的 `"token"` 欄(四個 32 位十六進位值,及它們在修補差異檔裡的複本)。依欄位用途看是紀錄的識別碼,不是任何服務的憑證。

誤報: E7b53b95df081, E8f5cf8dc280b, E473e25e19d6c, Eaec6f563d06d, E60d3c252806a, E7fe7a844e857, Ef0882a3fe7cd, E919a1e864bee, Edd49f4c35f74, E3ee3434cd03e, E6b4fbbea612b, Ec5b0aeebbb43, E03e33c770855, E9c44caa2d5c3, Ed6bbc6826c65 理由:都是遮蔽功能考題的假帳密(`admin:abc123XYZ`、主機 `x`)及其在卷證裡的複本。

誤報: E39ba1a4affca, E307e48e228be 理由:是舊席報告裡引用同一組假帳密的說明句。為了判讀我只看了那一行,沒讀報告其他內容。

### 其他證據與圖譜、角色鏡頭
- **工具證據:** E4bb3ec083b67、E03480da2fb40 兩處開檔都用 `with`,沒有漏關。棧別五題(Efd5da2dd1c6e、E876b46d7022a、Ef346573f6e5f、Eec3e726527a6、Ec13ee3166176)在這次修補裡沒看到新問題。
- **固定席:** 尾端註明鏡頭逾時、沒附節點。我沒讀 `r8-lens.txt` 逐條判,這項未驗。我查過計劃的 S19、S5 段與 `Systems/ef-guard` 的摘要行,P1 牴觸取捨②「會列出來提醒」。
- **be-api-compat:** 讀取器新增必填的 `shape` 欄。讀取器與 `ef_guard.py` 由內容指紋綁在一起,缺欄會判不出,不會放行。舊的 `efmig:back:` 放行不會自動涵蓋新的 `snap` 行。
- **be-authz:** 不適用,沒有端點。

### 暫存工作樹收尾(接主線時自寫的那段)
沒發現問題,只讀碼、未實跑。
- `_lint_wt_reap_borrowed` 改走 `_isolated_worktree_drop`,會解除自己那筆登記並刪上層資料夾,沒有整批清理。
- 開樹的 git 仍有登記給訊號處理器;Ctrl-C 打斷時由 `finally` 收。
- `_isolated_worktree` 拿掉 `import shutil` 後,本體沒有再用到它。

### 三問
1. **原問題修好的行為證據。** 我用假 host 比了修前(2f5398c8)與現版的 `_judge_snapshots`。
   - b(手寫塞資料):修前是 `back` 加一個無放行的「還記著 002」,修後是 `back`、`snap` 兩筆可寫說明,修好。
   - a(半套版本):修後固定要兩行並列出拿掉的每支做了什麼,不再一行放行。漏掉的那一欄不會被點出(見 P3)。
   - 夾換行:只修了一部分(見 P4)。
   - 起點讀不出、搬過家、套件裡的升級檔:只讀了碼與考題,考題沒跑。
2. **正常、錯誤與相鄰路徑。** 指紋前綴分流、兩行各自要合格說明、快照行抄退回行不收、提交編號查核,讀碼都成立。單一項目、單一資料庫時清單計數正確;多項目見 P2。結果缺 `shape` 會判不出。沒看到「判不出」變放行的新路徑,也沒看到種子資料的值被印出。搜過沒有 `main_had`、`only_sql`、`_judge_tables` 的殘留。
3. **新發現在修前、修後的結果。**
   - P1:修前擋下且無放行,修後寫兩行可放行且不列出。
   - P2:修前沒有清單。
   - P3:修前擋下,修後可放行。
   - P4、P5:修前修後相同。

未驗範圍:沒跑 `test_lumos.py`、dotnet、任何閘;C# 讀取器的實際輸出全靠讀碼。實驗目錄 `/tmp/lumos-seat-work/code-資料庫升級守衛/正確性-sonnet` 已刪,repo 沒有改動。

總結:最高等級 major
