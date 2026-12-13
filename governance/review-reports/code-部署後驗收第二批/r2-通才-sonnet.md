severity: minor

我在副本裡跑了 `-k deploy_observe`,共 209 條斷言,0 條失敗。逐 hunk 讀完整份測試包後,我做了 8 次改壞實測:5 次翻紅,3 次照綠(見發現 1)。

## 發現

1. S6 的失敗分類只驗了每條規則的一個關鍵字,另外三個關鍵字改壞也照綠
severity: minor
blocking: 否
引句:「("②沒登入", {"rc": 1, "err": "Please run 'az login' to setup account."}, ("az login",), ()),」
file: `scripts/test_lumos.py:195079`(對應 r2-tests.patch 第 540 行;行號是約數)
歸因:有證據的原有漏查。這批測試從一開始就沒測這幾個字,不是修補造成的。
1. 計劃〈呼叫 Azure 命令列的共同規則〉列了 `AADSTS`、`Forbidden`、`ResourceGroupNotFound` 三個比對字。〈預期值表〉S6 只用了 `az login`、`ResourceNotFound`、`AuthorizationFailed`、`InsufficientAccessError`。
2. 我在 `_dv_az_why` 裡各刪一個字,跑 `-k deploy_observe_appinsights_unverifiable`:
   - 把 `"az login" in err or "AADSTS" in err` 的 `AADSTS` 拿掉:17 passed, 0 failed。
   - 把 `or "Forbidden" in err` 拿掉:17 passed, 0 failed。
   - 把 `or "ResourceGroupNotFound" in err` 拿掉:17 passed, 0 failed。
3. 失敗場景:azure 以 `AADSTS70043` 這類錯誤拒絕時,使用者看到「Azure 命令列失敗:…」,而不是「人來跑 az login」。結束碼仍是 2,所以只是提示變差。
4. 全檔 grep `AADSTS`、`ResourceGroupNotFound` 在測試裡都沒有出現,別處也沒有補測。
5. 修前版本我沒另外跑。這幾個字在修補前後的測試裡都沒被斷言,從 r2-tests.patch 的內容可確認。
6. 建議在 `cases` 各加一列:`AADSTS70043`、`(Forbidden)`、`ResourceGroupNotFound`。

2. 拿權杖失敗後會不會每項重試,沒有測試守
severity: minor
blocking: 否
引句:「r = _dv_obs_case([_DV_PROM_EP, dict(_DV_PROM_EP, query="sum(up)")], prom=_dv_scalar("5"), setup=managed)」
file: `scripts/test_lumos.py:195800`(對應 r2-tests.patch 第 666 行;行號是約數)
歸因:有證據的原有漏查。
1. S7 D 只測兩個代管項在權杖成功時只拿一次。
2. 我把 `tok["why"] = why` 改成 `tok.clear(); tok["why"] = why`,讓失敗後每一項都重拿權杖。跑 `-k deploy_observe_prometheus_fail`:27 passed, 0 failed。
3. 影響:多個代管項在登入失敗時各重打一次 `az`,每次最久吃單次上限 20 秒。實際會被總時限擋住,所以不是正確性問題。
4. 計劃只寫「一次驗收只拿一次」,沒明說失敗要不要快取。我判為 minor。
5. 我另外跑過:把 `if not tok:` 改成 `if True:` 會讓 S7 D 翻紅,所以成功路徑有守。

## 沒找到問題的項目

- 修補各項都有行為證據:
  - 時間預算:把單次逾時改成不取剩餘時間,S9 I 翻紅(took=20.7)。
  - 時間預算:拿掉觀測項分派前的剩餘時間檢查,S9 G 與 S9 J 翻紅。
  - 檢查清單:不再加入「觀測:…」,S9 A 翻紅。
  - 權杖只拿一次:S7 D 翻紅。
- 資源還原都在 `finally`:
  - `_dv_obs_case` 的 `undo` 與 `lab.close()` 會還原 `_dv_clock`、`_DV_CALL_TIMEOUT`、`_DvRun.az`/`_DvRun.forward`、`_dv_http_get`。
  - S6 的 PATH 還原靠測試自己的 `finally`。
  - S10 K 的 `OpenerDirector.open` 在每圈 `finally` 還原。
  - S10 的環境變數由 `lab.close()` 還原。
  - S6 ⑦ 的暫存目錄在 `finally` 刪掉。
- S1 改成同一個場地換清單:
  - `clear()` 會清收據、呼叫紀錄、`hits`,所以壞案的「收據沒新增、沒有呼叫 kubectl」仍然有意義。
  - 壞案都在驗證階段就以 2 結束,不會留基準檔影響後面的案例。
  - 好案共用的基準檔會被覆寫,不影響 rc==3 的判斷。
- 新的假伺服器路由只收 `/api/v1/query` 開頭,既有佇列路徑 `/api/queues/...` 不受影響。
- 假 az 的呼叫計數、`child` 檔案寫入(CPython 離開時才寫出)、S6 ⑦ 的兩個程序收掉檢查都站得住。
- 效率:最慢一支是 S8,26.7 秒,不到 180 秒上限的七分之一。沒有多餘的 sleep。
- 小瑕疵(不報):S10 K 的「函式庫丟 TimeoutError」與「socket.timeout」在 Python 3.14 是同一個類別,兩列等於重複。
- 慣例:我沒找到能逐字引出、又能指出違反行的 CLAUDE.md 規則。
- 預期值表對照:S1 到 S10、S12 的輸入與預期都有對應斷言。S4 D 與 S5 H 已改成照表輸入,斷言比表更嚴。

## manifest 判定

- 第 1 條(`scripts/lumos:48138`,`open(` 的檔案 handle):誤報。本次新增的程式在這一帶沒有裸 `open(`。讀取走 `urllib.request.build_opener(...).open(req)` 搭配 `with`,背景執行緒的例外也已接住。
- 第 2 條(`scripts/lumos:48156`,`threading.` 共享狀態):誤報。`_dv_http_get` 的執行緒共用 `box` 這個 list。主執行緒只在 `join` 之後、或確認執行緒已結束後才讀它,且執行緒只 `append` 一次,所以沒有競態。併發類題目在這個 repo 判範圍外。

## 圖譜鏡頭

- 派工鉤子的輸出已逐條看過。我用 `git diff 44174e3..b520d6d --stat -- governance/residual-index.json` 核對,沒有輸出,代表這條分支沒改殘留索引。鉤子自己也說「殘留算不出來(時間預算用完)」。依此作答:這次沒有新增殘留,沒有問答換編號或改字重問,也沒有第二個代理的問題。
- `部署後驗收.md`(家):這份 diff 只動 `scripts/test_lumos.py`,沒有破壞它的外部事實。那兩條鉤子行為的 FACT,測試沒碰。
- `bound-tests-gate.md`、`guard-kill.md`、`lumos-cli-lifecycle.md`、`測試假綠形態.md`、`lumos-cli-read.md`、`design-loop.md`:這些 `[test:]` 綁定的測試名一條都沒被改名或刪除,新增的測試是純增加。
  - 「測試假綠形態」要求還原翻紅釘要有前置斷言。這批的 S9 J 有註解說明前置條件,S9 I 有耗時上限。
  - 發現 1 與發現 2 是新增測試的覆蓋缺口,不違反這幾條合約。
- `pitfalls-code-loop.md`(★RISK★):沒有新增程式檔的觸發。
- 其餘「超出上限只列名」的節點,這份 diff 沒碰它們的牽連檔。

## 三問

1. 原問題的修復效果:修補新增的案例有行為證據(見上方「沒找到問題的項目」)。
   - S5 G:離期限不到 1 秒仍說還要等 1 秒,測試用 239.9996 秒驗,把 ceil 改成 floor 就會出現「還要等 0 秒」而翻紅。我沒有實際跑這個改壞,是依程式與斷言推斷。
   - S7 權杖 20 與 8192 字剛好收、19 與 8193 字擋,四個邊界各自成案。
   - S1 的 (70) 到 (95) 上下界已補齊。
2. 修補處的正常、錯誤與相鄰呼叫路徑:S10 K 的錯誤路徑(逾時、被包成 `URLError`、連線被拒)都有案例。佇列管理介面(第一批)的相鄰路徑仍成立,`-k deploy_observe` 全綠。我沒另外跑 `-k mgmt`,因為這包測試沒動那條路徑的斷言。
3. 新發現的同一案例修前與修後:發現 1 與發現 2 在修前與修後的測試裡都沒有對應斷言,結果相同(都照綠)。修前版本我沒另外 checkout 跑,依據是 r2-repair-tests.patch 顯示這幾處沒被改動,歸因為原有漏查。

## 配對案例

- repair:
  - G1 的 (70)–(95):已逐列確認有對應斷言,並實跑過一次全綠。
  - G2 的 S5 G:有證據(見三問第 1 點),但沒有實際跑 floor 改壞。
  - G3 的 S9 H、S9 I:S9 I 的改壞已實測翻紅;S9 H 沒單獨改壞,僅讀程式確認。
  - G4:S13 新斷言 `觀測系統` 對應程式字串,未改壞實測。
  - G5 的 S4 A、S5 H、S3 查詢式、S4 D:斷言已對照預期值表。
  - G6:S1 不再每案重建場地,整體 `-k deploy_observe` 耗時合理。
  - G7:(83)、(84) 的程式碼有 `isascii()` 防護。
  - 自查的 S10 K:四個案例對應程式的兩個分支。
- preserve:
  - G1 的原 67 壞案與 11 好案:共用場地,`clear()` 之後的結果同為全綠。
  - G2/G3 的整數秒、剛好等於期限、S9 G、S9 J:實測有翻紅證據。
  - 佇列管理介面的說法:沒有單獨改壞,標為未判定,理由是這包測試沒碰那條路徑。
  - G8 時間參數行為:未判定,理由是缺修前證據。

總結:最高等級 minor
