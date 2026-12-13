severity: major

我把判讀步驟代入數字走了一遍,也實際查了程式碼和 `az`。AI 判法的步驟 2 到 6 和 S5 的邊界(65、239、240、241 秒)都對得上。S4 的 0.5 邊界也對得上,因為判法是除法比較,沒有浮點誤差。找到兩條會做出錯行為的,另有三條 minor。

1. 預設排除字串用子字串比對完整網址,會把真實請求整批排除,失敗也跟著被藏掉。
severity: major
   blocking: 是,照字面實作會讓健康的服務被擋、壞掉的路徑被放行,屬判錯行為。
   引句:「網址含其中任何一個的請求不算進筆數」
   - 重現:查詢式用 `url contains "/live"`、`"/health"` 等預設字串。Application Insights 的 `url` 是含 `https://` 與主機名的完整網址,KQL 的 `contains` 又不分大小寫。
   - 我用 `dv2-ai` 唯讀跑了一次 `datatable`,三筆資料是 `https://live-orders.contoso.com/api/orders`(失敗)、`https://api.contoso.com/api/Healthcare/records`(失敗)、`https://api.contoso.com/orders`(成功)。
   - 結果是 `[1, 0]`,兩筆失敗的真實請求都被當成健康檢查排掉了。
   - 後果一:主機名以 live、ready、health、metrics 開頭的服務(例如 `healthcare-api.…`),每筆請求都被排除。過了寬限 total 是 0,24 小時查詢(不排除)又大於 0,結果是結束碼 1,印「觀察期間沒有請求」,這是該放行的被擋。
   - 後果二:`/Healthcare`、`/livestock`、`/ready-made` 這類路徑的失敗被藏掉,壞掉的路徑照樣通過,這是該擋的被放。
   - spec 的欄位表寫「網址含」,沒限定比對路徑,也沒限定要整段相符。

2. 收工鉤子裡有三處說「只有佇列才跑 finish」,spec 只改了一處。
severity: major
   blocking: 是,另兩處維持舊字,會讓只有觀測項的目標被指示不用跑 finish。
   引句:「只改這句字,不改鉤子的判斷」
   - 範圍 2 與 S12 只涵蓋 `finish` 那行的說明。
   - file: `scripts/hooks/claude/deploy-verify-hook.py:1646` 的「(有佇列的目標隔觀察秒數接著跑 finish,不用再帶編號)」,在 `unknown` 類擋下時印出。
   - file: `scripts/hooks/claude/deploy-verify-hook.py:1652` 的「(有佇列的目標隔觀察秒數再跑同樣參數的 finish…)」,在 `all` 類擋下時印出。
   - 這兩處照 spec 字面不會改,仍寫只有佇列才要 finish。
   - 只有觀測項的目標走這兩條路時,agent 讀到的是「不用跑 finish」。它只跑 `start`(結束碼 3,不寫收據),收工會一直被擋,或改走放棄指令。
   - S12 的測試只驗 1664 那一行,抓不到這兩處。

3. `finish` 通過後的收尾訊息會對只有觀測項的目標說「不用跑 finish」。
severity: minor
   blocking: 否,只是訊息措辭,不影響判定。
   引句:「沒過時的退版提示、通過時的訊息、「只驗就緒」的提醒文字都沿用第一批,不改字。」
   - file: `scripts/lumos:48376`,條件是 `if not queues or phase == "start": print("不用跑 finish")`。
   - 沒佇列只有觀測項的目標,`finish` 通過後會印這句,這是 agent 剛跑完 `finish` 時看到的矛盾訊息。
   - spec 的「不改字」跟兩段流程對這個目標的新定義互相打架。

4. `ingest_grace_seconds` 設成 0 時,提示會叫 agent 等 0 秒。
severity: minor
   blocking: 否,0 是使用者自己選的值,只影響提示的有用程度。
   引句:「等大約 <延遲寬限> 秒讓資料進來,再跑一次 finish(不用重跑 start)」
   - 設 0 時提示寫「等大約 0 秒」,agent 打完請求立刻重跑。
   - 資料還沒進來,total 仍是 0,又判沒過,可能一直循環。
   - 提示的等待秒數應該有下限,不能直接拿寬限值。

5. ⚠ 失敗比例把 4xx 也算進失敗,低流量時可能誤擋。
severity: minor
   blocking: 否,門檻可在清單調,屬預設值的設計取捨。
   引句:「失敗加權筆數(預設排除健康檢查路徑)」
   - 查詢式用 `tobool(success) == false` 算失敗。
   - 我沒有實測 SDK 對 4xx 的 `success` 值,依我的理解 404、403、400 這類通常是 false。
   - 流量只有幾筆的服務,被掃描器打到 404,比例就超過預設 0.5,健康的部署會被判沒過。

6. ⚠ 清單驗證沒要求 `min_value` 是有限數字以外的邊界,超大整數可能讓驗證本身崩掉。
severity: minor
   blocking: 否,只在實作用 `math.isfinite` 時才會發生,spec 沒指定寫法。
   引句:「查詢結果不小於它才算過;有限的數字,布林與字串不收」
   - 我驗證了 `math.isfinite(10**400)` 會丟 `OverflowError`。
   - 清單寫 `"min_value": 1` 後面接 400 個 0,JSON 能解析成整數。
   - 驗證器若用 isfinite 判斷,例外沒被接住,Python 預設結束碼 1,等於「沒在工作」。spec 在判讀迴圈裡已把沒預料到的例外改成結束碼 2,驗證器路徑沒有同等處理。
   - S1 沒有這個案例。

已讀,無 finding 的部分:
- **預期值表照〈做法〉推算**:S2、S3、S4、S5、S7 的時刻與結束碼都對得上(65 秒等 175 秒、239 秒等 1 秒、240 秒判沒過、`$window` 取 75s)。S8 ⑲⑳ 在寬限內等 175 秒也對。
- **結果合併**:`_dv_combine` 在 `scripts/lumos:48080` 確實是 1 > 2 > 3 > 0,S9 C、D 的結果與它一致。
- **基準過期上限**:`observe_seconds` 上限 600 加寬限上限 900 是 1500 秒,小於基準過期的 1800 秒,不會出現永遠過期。
- **`az` 實測**:`--start-time` 帶 `+00:00` 能解析。`ResourceGroupNotFound` 的錯誤句和 spec 比對規則吻合。查不到資料時確實回 `[0, 0]`。
- **共用讀取函式與既有測試**:既有測試會改 `_DV_HTTP_TIMEOUT`,而且斷言「回應過大」,和新函式的措辭相容。

固定席節點:附上的「部署後驗收」節點在會談目錄不存在,只在凍結提交裡,我沒能逐條核對它宣稱的合約。spec 只動新增欄位與收工鉤子的一句說明,沒有碰第一批的判斷,所以我判不影響它的既有合約,除了上面第 2 條鉤子字句的落差。

總結:最嚴重等級 major,blocking 共 2 條(第 1、2 條),minor 4 條。
