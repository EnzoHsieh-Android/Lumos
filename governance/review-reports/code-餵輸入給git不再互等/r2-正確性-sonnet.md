severity: minor
# 複看輪報告(正確性-sonnet):b2f913cd 這次修補

**結論:四項修補在行為上都成立,沒有 blocker 或 major。** 有 3 條 minor:守衛放寬了一個寫法、一支新測試沒斷言離開碼、准許名單有一句理由不精確。

severity: minor

修前指 f74dddf,修後指 b2f913cd。實驗都在自己的淺複製裡做,那個資料夾已刪掉,repo 沒改。

## 證據包(r2-evidence.json)

補看後沒有新增發現。兩筆都是棧別提問,沒有指到檔案或行號。

誤報: Efd5da2dd1c6e 理由:這次修補的程式沒有新增 async、await、輪詢或 sleep,事件迴圈那題沒有適用的地方。

誤報: E876b46d7022a 理由:沒有新增 HTTP、WebSocket 或 DB 外呼;新增的是本機 git 子程序呼叫,`suite_split._git` 沒設逾時這點修前修後相同。

證據包的來源狀態裡,`secret-scan` 是 `partial`:0 筆命中,但有 1 支檔太大或讀不到、沒看到。其餘來源是 `checked`。

## 發現

### 1. 守衛放寬:`… or list()` 修前抓得到,修後放行

severity: minor
依據: repro: 分別載入兩版的 `_gfi_bad_spots`,餵 `x = _nodehome_cat_blobs(r, s) or list()`
```
f74dddf69 [('<模組>', 1, '讀不到當成空的')]
b2f913cd7 []
```

位置:`scripts/lumos_tests/test_git_fed_input.py:129`

引句：「isinstance(n.values[-1], (ast.List, ast.Tuple, ast.Dict, ast.Constant))」

- **失敗場景:** 有人寫 `x = _nodehome_cat_blobs(r, s) or list()`,一樣是把讀不到當成空的,守衛不紅。
- **原因:** 新規則要求 `or` 右邊是字面值,`list()`、`set()`、或一個空清單變數都不算。
- **同樣沒抓到的寫法(修前也沒抓):** 帶型別註記的賦值、`:=`、`b if b else []`。
- **現況:** 我掃過目前 `scripts/lumos`,右邊不是字面值的命中有 5 處,全是合理的 `or [None] * N`,現在沒有漏網的實例。
- **歸因:** 有證據的修復回歸(只限守衛覆蓋面)。

### 2. 「讀不到、又沒有別的違規」沒有斷言離開碼

severity: minor
依據: repro: 在淺複製把離開碼的算法改掉,再跑 `python3.14 scripts/test_lumos.py -k t_git_fed_input_unread`
```
11 passed, 0 failed
```

位置:`scripts/lumos_tests/test_git_fed_input.py:196`

引句：「check("形狀檢查讀不到筆記、沒有別的違規:講明哪一路沒查成", "沒查成" in said and "擋下" not in said, (rc, said))」

- **失敗場景:** 這條斷言沒有檢查離開碼,改壞離開碼時測試照綠。
- **建議:** 這條斷言加上離開碼檢查。
- **歸因:** 未判定。這是本次新寫的斷言缺口,舊版測試也沒斷言離開碼。

### 3. 准許名單一句理由不精確(舊行,與這次修補無關)

severity: minor
依據: file: `scripts/lumos:49832`

位置:`scripts/lumos_tests/test_git_fed_input.py` 的 `_GFI_KNOWN`

引句：「("lumos", "_anchor_restore_cmds", "讀不到當成空的"): "只用來挑還原指令印哪一版",」

- 大小讀不到時,`_anchor_restore_cmds` 是一條還原指令都不印,不只是挑錯版本。
- 它只影響提示文字。
- **歸因:** 未判定。這行在修前就一樣。

另有一件與這次修補無關,細節不寫在報告。

## 三問

### ① 原問題修好了嗎
把修後的測試配上修前的 `scripts/lumos` 與 `scripts/suite_split.py` 跑,結果 45 過、4 紅;換回修後是 49 過、0 紅。紅的 4 條:

```
✗ 形狀檢查讀不到筆記、沒有別的違規:講明哪一路沒查成
✗ 帳上記得有一件沒查成
✗ ★已經查到違規、後面那批讀不到:照樣擋,也講明沒查成★
✗ 判定紀錄讀不到:講明是沒查成,不說檔案壞了
```

| 項目 | 判定 | 同一案例的證據 |
|---|---|---|
| repair 1 形狀檢查 | 已修好 | 已查到違規、後面那批讀不到:修前沒擋、修後擋下,並講明沒查成 |
| repair 2 守衛 | 分兩步的寫法認得了;有上面第 1 條的缺口 | `b = …` 之後 `b or []` 會被抓到。修前版本的守衛對這個案例我沒單獨跑 |
| repair 3 判定紀錄訊息 | 已修好 | 修前那條紅、修後綠 |
| repair 4 `suite_split` | 寫法成立 | 跟標準庫直接餵的結果相同;拿掉 `f.seek(0)` 後「小輸入」翻紅 |

准許名單我讀了 7 處的程式。除第 3 條的措辭外,理由都站得住。

### ② 正常、錯誤與相鄰路徑
- **讀得到時:** `-k t_git_fed_input` 全綠,包含各項前置斷言。
- **`note-audit check`:** 這次只多了訊息、改了措辭。`doctor` 走到同一段時會多印一行 stderr。
- **`suite_split._git`:** 沒有輸入時不再建暫存檔,其餘參數照舊。

### ③ 新發現在兩版的結果
- **第 1 條:** 修前的守衛抓得到、修後抓不到,屬修復回歸。
- **第 2、3 條:** 未判定。

## manifest、固定席、角色卡
- **ruff 三條(複雜度、lambda、括號):** 都是風格問題,不是正確性隱患。
- **py 效能檢核:** 這次修補沒有 async、外呼或熱迴圈的變動,不適用。
- **架構對齊:** 不在本席範圍。
- **固定席 `guard-kill`、`lumos-cli-read`、`bound-tests-gate`、`lumos-cli-lifecycle`:** 修補沒碰它們合約所在的程式路徑,不影響。
- **固定席「測試假綠形態」:** 新測試的形狀檢查案例有「★前置★」斷言,符合要求。
- **其餘固定席與只列名的節點:** 修補只動形狀檢查的一條錯誤路徑、一句訊息、`suite_split._git` 和測試,我沒看到受影響的宣稱。只列名的那些我沒有逐篇打開。
- **be-api-compat:** 指令參數沒變。
- **be-authz:** 沒有端點,不適用。

## 未驗範圍
- 沒跑整套測試,也沒在 Linux 上跑。
- 沒驗管線真的吃緊時的行為。

最高嚴重度 minor
