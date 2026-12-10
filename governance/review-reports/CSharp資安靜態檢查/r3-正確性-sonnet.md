severity: minor

這一輪我沒找到 blocker 或 major。我把 r2 補丁套在乾淨複本上實跑,四個重點都查了:

- **規則本體:** SGC-8 與 SGC-10 的新改法沒有多出誤報。SGC-10 對 `.Build()` 鏈尾、`SetPreflightMaxAge`、鏈中夾 `WithOrigins` 的命中都對。`AllowCredentials().DisallowCredentials()` 不中,結果也正確。
- **預期值表:** S2 各列的處數與行號逐條對上實跑。
- **共用自檢向掃描工具問規則清單:** 套上 `範圍7原型_r2_check.py.diff.txt` 後,正常包印出「通過:15 條規則(接閘 1、覆核 0、停放 14)」。`severity: off` 與引號 id 這兩種改壞都被報出。
- **官方文件核對:** CA5404、CA5359、ASP0001 三頁我都重讀了,總表寫的「誰抓」與原文一致。

下面是三條 minor。

## finding 1:共用自檢遇到寫壞的規則檔,講錯原因
severity: minor
blocking: 否(寫壞的規則檔仍會讓自檢報紅,錯的只是原因那一句)
- 位置:範圍 7 改法三的「問不到時不當通過」。
- 問題:規則檔有任何一檔寫壞,`ast-grep scan --inspect entity` 就整體失敗,`loaded_rule_ids` 回 None。自檢報的原因是「掃描逾時、ast-grep 跑不起來,或這一版沒有 --inspect entity」,實際原因全不是這三種。
- 實測三種輸入,輸出都是這一行加上一整串「掃壞例跑不起來」:
  - 把 `rule:` 打成 `rulez:`。
  - 正規式括號不成對。
  - 兩個檔放同一個 id。重複 id 還會多報一行正確的「id 重複」,另有一行「問不到」是錯因。
- 後果:實作者照字面做,維護的人會去查版本和逾時,不會去看自己的規則檔。
- 建議:問不到時把 ast-grep 的 stderr 第一行帶進問題,或在原因清單加上「規則檔寫壞」。
- 引句:「或輸出解析不到,每份設定檔報一行「<pack>: <設定檔> 問不到實際載入的規則清單」
- file: `configs/ast-grep/kotlin-android/check.py`(原型 `loaded_rule_ids` 與 `_alert_loaded_problems`,見 `evidence/r2fold/範圍7原型_r2_check.py.diff.txt`)

## finding 2:SGC-8 的型錄列和規則檔頭都沒列已知誤報,實際有三種
severity: minor
blocking: 否(規則停放,不影響擋與不擋)
- 位置:附錄 B 的 SGC-8 列,和型錄〈告警型錄〉SGC-8 那一列的「已知漏與誤報」欄(規則檔頭同樣只列「已知漏」)。
- 問題:三種誤報我都實跑出來了。
  - 整合測試裡給自簽 Kestrel 憑證的 `HttpClientHandler`,寫 `ServerCertificateCustomValidationCallback = (m,c,ch,e) => true`。
  - `nameof(HttpClientHandler.DangerousAcceptAnyServerCertificateValidator)`。
  - 守衛式比較 `h.ServerCertificateCustomValidationCallback != HttpClientHandler.DangerousAcceptAnyServerCertificateValidator`。
- 這三種都被 `kind: member_access_expression` 或 `assignment_expression` 的 regex 命中。
- 後果:SGC-8 的升級線看誤報一成以下,但誤報類型沒列,日後量樣本外時沒有對照。其他規則的檔頭都有「已知誤報」。
- 建議:SGC-8 檔頭、型錄列與附錄 B 補「測試專案的自簽憑證、`nameof`、`!=` 比較」。
- 引句:「沒裝的專案才用得到,所以仍入包、停放,並在型錄那一列寫明」
- file: `configs/ast-grep/csharp/rules-unwired/cs-auth-cert-validation-disabled.yml`(補丁內,第 1–6 行檔頭只有已知漏)

## finding 3:SGC-12 的訊息對常見的內網 http 端點講錯原因
severity: minor
blocking: 否
- 位置:附錄 B2 的 SGC-12 訊息,和規則檔頭「已知誤報:本機開發網址」。
- 問題:規則會命中任何以 `Endpoint` 結尾的屬性。我實測 `cfg.ServiceEndpoint = "http://minio.internal:9000"` 與 `o.Endpoint = "http://otel-collector:4317"` 都命中,這是容器內部的物件儲存與遙測端點。
- 訊息卻說「權杖與金鑰資訊會被竊聽」,這兩例跟權杖無關,容易誤導。檔頭只把 localhost 列成已知誤報。
- 建議:誤報欄補「內網主機名(容器、服務名)的 http 端點」,訊息把「權杖與金鑰資訊」放寬成「傳輸內容」。
- 引句:「[SGC-12]Authority、MetadataAddress 或端點寫成明文 http 網址,權杖與金鑰資訊會被竊聽;改用 https」
- file: `configs/ast-grep/csharp/rules-unwired/cs-auth-http-endpoint-literal.yml`

## 各節判定
- 範圍 3 端點授權範本(傳統路由):已讀,無 finding。`ISuppressMatchingMetadata` 的濾除、識別字接控制器與動作、SEC02 的碰撞檢查,與 `evidence/r2fold/authtpl/變體結果彙總_r2.txt` 的 21 次實跑一致。
- 範圍 5 手冊四處改動:已讀,無 finding。改動內容與〈五〉、〈六〉現有表格,以及 `資安威脅類別表.md` 的替代欄規則一致。
- 範圍 8、9 測試釘:已讀,無 finding。我實測 `--format sarif --json`、兩個 `--format`、`--format=sarif --format sarif` 都是結束碼 2,和計劃寫的一致。
- 回退:已讀,無 finding。
- 圖譜節點:不影響。計劃只動規則包、型錄、技能文件、共用自檢的 `--alert-pack` 路徑與文件。`design-loop`、`bound-tests-gate`、`slim-install` 等節點的 INVARIANT 都不經過這些路徑。`anchor-baseline.json` 的簽章,計劃已寫明會在對話裡請使用者簽。
- 風險類:
  - 守衛面:接閘級目前只有 SGC-1,新 11 條都停放,多擋漏擋不成立。
  - 效能:正常包自檢耗時只多約 0.03 秒。
  - 併發:本計劃命中,但依威脅模型不在範圍。

最嚴重 severity:minor。共 3 條,blocking 0 條。

臨時目錄 `/tmp/lumos-seat-work/CSharp資安靜態檢查/正確性-sonnet` 已刪除。
