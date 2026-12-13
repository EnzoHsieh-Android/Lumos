severity: major

整份讀完,逐節對過程式碼與標準函式庫實測。查證用的暫存目錄已照指定字面指令刪除。固定席節點只有 `Systems/部署後驗收` 一篇,下面列在最後。

1. 預設排除字串用「網址含」做子字串比對,會把真實請求排掉。
引句:「陣列,最多 10 個字串;網址含其中任何一個的請求不算進筆數(排除 Kubernetes 健康檢查與指標抓取)」
- `url` 欄位是含主機名與查詢字串的完整網址,所以預設的 `/live`、`/ready`、`/health`、`/metrics` 會誤傷業務請求。例子有 `/api/livestock`、`/api/ready-to-ship`、`/api/health-records`,以及 `?return=/healthz`。
- 這些請求不進總數也不進失敗數。只打這類路由的服務會被判「沒有請求」。非正式環境還會印「可以退版」。失敗請求集中在這些路由時,會漏判成通過。
- 預設值對所有消費專案無聲生效。只有每個專案自己改 `exclude_urls` 才救得到。
severity: major
blocking: 是,照 spec 字面實作,預設值會在合法流量上做出錯的通過或沒過判定。

2. `exclude_urls` 的字元規則放行會排光所有請求的字串。
引句:「每個字串是英數、底線、連字號、點、斜線,1 到 100 字;寫空陣列表示不排除」
- `"/"`、`"."`、`"http"` 都合法,而且每個完整網址都含它們。
- 這樣 total 永遠是 0,永遠判「觀察期間沒有請求(健康檢查不算)」。專案會被擋收工,卻找不到原因。
- S1 的預期值表沒有這類案例。
severity: minor
blocking: 否,屬欄位驗證缺口,專案自己改得掉。

3. endpoint 的驗證規則照 `urlsplit` 實作會漏。
- file: `urllib.parse.urlsplit` 實測(Python 3.14.6):`https://host?`、`https://host#`、`https://host/?`、`https://host:`、`https://host:/` 的 query、fragment 都是空字串,`.port` 是 None。
- 用真值判斷「不帶查詢字串、片段、埠」會放行這幾種寫法。
- 其中 `https://host?` 去掉結尾 `/` 再接 `/api/v1/query?...`,實際請求會變成錯的路徑。
- 結尾多一個 `\n`、或中間夾 `\n`、`\t`,`urlsplit` 會自動剝掉。`https://x.prometheus.monitor.azure.com\n` 與 `https://evil.com\n.prometheus.monitor.azure.com` 都被當成合法主機名。這違反欄位表前言說的「整個字串都要符合(結尾多一個換行也算不符)」。
- 主機名只比結尾。`https://.prometheus.monitor.azure.com`、`https://x .prometheus.monitor.azure.com`、`https://evil.com\.prometheus.monitor.azure.com` 的 hostname 都以該網域結尾。
- S1 的 ㉛ 到 ㉝ 只測了帶埠、帶路徑、非空查詢字串,沒測空 `?`、空 `#`、空埠、換行、定位字元、反斜線。
- 後果:權杖不會送錯主機,但驗證規則形同虛設。
severity: minor
blocking: 否,這份 spec 的威脅模型已把這類排除在外。

4. S1 沒涵蓋型別錯置與超大整數,驗證函式遇到會直接崩潰。
- file: `scripts/lumos:47696` 的 `_dv_validate_checklist` 是現有寫法。spec 的「沒預料到的例外」只管判讀單一觀測項的過程,不管清單驗證。
- 驗證函式崩潰會是 Python traceback,結束碼 1,跟「沒在工作」同碼。
- 實測 `min_value` 寫成 `1` 後面 400 個 0(合法的 JSON 整數)時,`math.isfinite` 丟出 `OverflowError`。
- `json.loads` 接受 `NaN`、`Infinity`、`-Infinity` 字面值。spec 只對 `min_value` 明說「有限」。`max_failure_ratio` 若寫成 `not(x<0 or x>1)`,NaN 會放行。
- `kind` 寫成陣列時,若實作用集合比對會丟 `TypeError`。
- S1 的 ㉟ 等案例只測了字串與布林,沒測 `app`、`endpoint`、`service`、`query` 是整數或 null、`observe` 的項不是物件。
- 含孤立代理字元(JSON 的 `"\ud800"`)的 `query` 通過「控制字元」檢查,之後 `urlencode` 丟 `UnicodeEncodeError`,只能靠內部錯誤兜底,每次都是同一個結果。
severity: minor
blocking: 否,補 S1 案例與驗證函式整段兜底即可。

5. 收工鉤子有三處說明提到「有佇列才要 finish」,spec 只改了一處。
- file: `scripts/hooks/claude/deploy-verify-hook.py:1646`、`:1652`、`:1664`。
- S12 與範圍 2 只改 `:1664`。`:1646`(unknown 組)與 `:1652`(all 組)仍寫「有佇列的目標…finish」,而 spec 同時要求「不改鉤子的判斷」。
- 只有觀測項的目標會被這兩條告知不用 finish。agent 照做就只留下結束碼 3 的基準,沒有收據,下一次又被擋。
severity: minor
blocking: 否,屬文字不一致,但 S12 的測試抓不到另外兩處。

6. 只有觀測項的目標,`finish` 通過後會多印一句「不用跑 finish」。
- file: `scripts/lumos:48373` 的條件是 `if not queues or phase == "start"`。
- 引句:「沒過時的退版提示、通過時的訊息、「只驗就緒」的提醒文字都沿用第一批,不改字」
- 觀測項沒有佇列,這個條件對它恆為真。`finish` 通過時會先印「驗收通過」,接著印「不用跑 finish」。
- 同一個「要兩段」的判斷也出現在 `scripts/lumos:48174`(讀基準)和 `:48346`(start 寫基準)。spec 只說「目標底下任何一個工作負載有佇列或觀測項,就是要兩段」,沒列出這三處都要改。
severity: minor
blocking: 否,訊息矛盾。

7. spec 說「基準記下時舊副本已經不在」,與程式不符。
- file: `scripts/lumos:48170` 的 `now = time.time()` 在 `run`、`step_rollout` 之前取得,`:48348` 把 `"ts": now` 寫進基準。
- 部署完成的檢查在這之後才做,最久可到 90 秒總時限。基準時刻因此早於「舊副本走光」被確認的時刻。
- 觀察窗開頭可能含舊版的請求。〈實務隱患〉的誤判風險段把這點寫成不會發生,宣稱不準。
severity: minor
blocking: 否,影響窗口開頭幾秒。

8. Prometheus 的 `$window` 與查詢實際執行的時間點錯開。
- spec 把 `$window` 定為「`finish` 執行當下減基準時刻」。
- Prometheus 項排在佇列、Azure 命令列項、取權杖之後,最多晚幾十秒才真的查。
- 即時查詢的視窗是查詢當下往前推,所以觀察期最前面的那幾十秒不在視窗內。只在觀察期初段有動靜的計數器,會被判小於 `min_value`。
- spec 沒說 `$window` 要在查詢前一刻重算,也沒說用整次驗收共用的一個時間快照。
severity: minor
blocking: 否,代價是偶發誤判,重跑 `finish` 可補。

9. 共用讀取函式有兩個預設值沒定。
- 引句:「輸入:網址、標頭、整段秒數上限、本文位元組上限、要不要照環境變數走代理。」
- Prometheus 呼叫要傳的整段秒數與本文上限沒寫。
- 管理介面用 `_DV_HTTP_TIMEOUT` 與 `_DV_HTTP_MAX`(`scripts/lumos:47672`、`:47680`)。
- Prometheus 的整段上限也沒說要不要跟總時限剩餘取小。〈效能〉段說「單次逾時只讓那一項驗不了」,但只對 Azure 命令列寫了要受總時限管。
- 實務上 8 個 Prometheus 項各吃 10 秒,可能超出 90 秒總時限。
- 讀取函式的背景執行緒本身,spec 也沒要求包住所有例外。
- 執行緒若因 `InvalidURL`、`ValueError` 之類提早死掉,主執行緒的 `join` 會立刻返回而沒有結果,被誤分類成「逾時」。被放棄的執行緒之後遇到連線被收掉,例外會由 `threading.excepthook` 印到標準錯誤。
- 現有 `_dv_mgmt_get` 對 404 回「找不到」、其他非 2xx 回「拒絕(HTTP n)」。
- 共用函式只認 200 與「非 200」,spec 說轉址算「失敗」。轉址與其他 2xx 的分類跟「行為不變」的說法有出入。
- 「既有測試會在執行中改這兩個常數」不準。file: `scripts/test_lumos.py:196826` 只改 `_DV_HTTP_TIMEOUT`,沒有任何測試改 `_DV_HTTP_MAX`。
severity: minor
blocking: 否,屬可執行性缺口。

10. 觀測項寫滿 8 項時,「重跑 finish 即可」不成立。
- 引句:「呼叫變慢時靠兩道收尾:單次逾時只讓那一項驗不了,總時限剩不到 5 秒時後面的項記「時間不夠」;兩種都不寫收據,重跑 `finish` 即可。」
- 每次重跑都從清單第一項開始、總時限重新計。az 冷啟動若每次 8 到 10 秒,排在後面的項每次都被「時間不夠」擋掉,重跑永遠一樣。
- 沒有「略過上次已判完的項」的機制。8 項上限的依據是「實測一次約 2 到 5 秒」,這個假設不成立時沒有退路。
- ⚠ 屬設計假設,沒實測 az 冷啟動時間。
severity: minor
blocking: 否。

11. Prometheus 在寬限內查到 NaN,立刻判結束碼 2,沒有等待。
- 引句:「其他一律「驗不了:回應不是預期的形狀」——包括 `resultType` 是 `matrix` 或 `string`、少了鍵、元素只有直方圖沒有 `value`、數字是 `NaN` 或 `+Inf`。」
- `scalar(sum(...))`、`sum(a)/sum(b)` 在還沒有資料時的標準結果就是 NaN。空 vector 在寬限內會等,NaN 卻在寬限內直接判 2。
- 兩者是同一種「資料還沒到」。S8 的 ⑧ 只測過了寬限的情況,沒定寬限內的行為。
severity: minor
blocking: 否。

12. 欄位字元規則比 Azure 實際允許的窄,而且錯誤訊息沒給出路。
- `app`、`resource_group` 只收 ASCII 英數、底線、連字號、點、括號。
- ⚠ 資源群組名稱 Azure 允許 Unicode 字元,這點憑記憶,沒查文件。
- ⚠ Application Insights 資源名稱可含空白與更多符號,同樣沒查文件。
- 專案只要有這類名稱,就只會得到「格式錯」。spec 沒說可以改用 Application Insights 的 GUID,雖然 GUID 通過字元規則。
severity: minor
blocking: 否。

13. 說明同步清單與守檔筆記現況對不上。
- 引句:「守檔筆記 [[Systems/部署後驗收]] 的負責範圍與「沒有佇列就不用 finish」「讀管理介面的時間上限」兩處敘述」
- file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:16` 的 WHY 寫「有宣告佇列的目標分 start、finish 兩次」。
- `Systems/部署後驗收.md:81` 與 `:87` 也要改。
- 「沒有佇列就不用 finish」這句字面在該節點找不到。範圍 9 說的「兩處」漏了第 16 行,同一提交裡會留下矛盾。
- 另外 `skills/lumos-project-notes/commands/04-自檢與健康.md:8` 與 `scripts/lumos:97472` 也有同樣說法。範圍 9 有提到「技能指令速查」與「驗收子指令的說明文字」,這兩處算有涵蓋。
severity: minor
blocking: 否,屬文件精度。

固定席節點(`Systems/部署後驗收`)逐條判:
- 「有宣告佇列的目標分兩次呼叫」的 WHY:不破壞。這份設計只是把「要兩段」擴到觀測項,原因(總時限 90 秒、觀察期最長 600 秒)同樣適用,但該句要跟著改(見第 13 條)。
- 「讀管理介面不跟轉址、整段時間有上限」的 WHY:不破壞。共用函式沿用同樣行為,條件是第 9 條的回歸測試(`t_deploy_verify_mgmt_slow_redirect_deep`)要原樣過。
- 「每個 kubectl 呼叫自成程序群組、單次逾時取較小者」:不影響。Azure 命令列用同一支底層,Prometheus 走執行緒不走程序。
- 鉤子的認指令與判讀:不影響。spec 只改說明字串,但要補第 5 條的另外兩處。

最嚴重等級 major,blocking 1 條(第 1 條)。
