severity: minor

沒有找到「前面沒全過、總結卻綠」或「前面全過、總結卻紅」的實際路徑。以下三條都是診斷輸出或測試強度問題。

## F1 推標籤那趟的總結輸出沒被略過
severity: minor
blocking: 否
依據: repro: `cd /Users/enzo/orca/workspaces/lumos-toolchain/cloud-run && python3.14 -B -c '<見下方>'`
```
import importlib.machinery as M, importlib.util as U
l=M.SourceFileLoader("l","scripts/lumos"); m=U.module_from_spec(U.spec_from_loader("l",l)); l.exec_module(m)
real=["security_tag\tgate\tREAL %d"%i for i in range(30)]
summ=["all-green-tag\tjudge\tSUM %d"%i for i in range(34)]
m._ci_gh=lambda *a:(0,"\n".join(real+summ),"")
g=m._ci_fail_log(".",1).splitlines(); print("real",sum("REAL" in x for x in g),"summary",sum("SUM" in x for x in g))

輸出:real 6 summary 34
```
引句:「name: ${{ github.ref_type == 'tag' && 'all-green-tag' || 'all-green' }}」
- 過濾條件是 `startswith("all-green\t")`(`scripts/lumos:92020`),推標籤那趟的工作名是 `all-green-tag`,對不上。
- 場景:推標籤時安全判定紅,總結跟著紅,再對那個提交跑 `ci-wait`。我照它的步驟輸出估算,總結約 34 行(環境變數 `NEEDS` 是多行 JSON),40 行尾段只剩約 6 行真正的錯誤。行數是模擬的,沒有看線上實際輸出。
- 這違反 S7「略過總結工作自己的內容」。只影響看錯誤的方便,不影響判定。

## F2 失敗輸出的過濾放寬成「含 all-green 就丟」,測試照綠
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_ci_all_green.py:163`
引句:「real = [f"shards (1)\t跑測試\tFAIL {i}" for i in range(10)]」
- 在臨時複本把條件改成 `if "all-green" not in ln`,`-k t_ci_fail_log` 仍是 2 passed, 0 failed。
- 這樣改壞後,全套分片裡提到 all-green 的失敗行(例如本功能自己的測試輸出)會被吃掉。
- 測資的真失敗行都不含這個字串,守不到「只按工作名欄略過」。加一行內容含 `all-green` 的 `shards` 失敗行即可。
- 列 minor 是因為只損失診斷輸出的部分行。

## F3 接線測試漏掉改寫執行外殼這類吞紅寫法
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_ci_all_green.py:116`
引句:「自己沒有任何吞掉紅燈的寫法。每一種弄壞的寫法都要被這支抓到」
- 以下三種改壞,`-k t_ci_all_green_wiring` 都是 9 passed:
  - 判定步驟加 `shell: bash -c "true" {0}`,步驟永遠成功。
  - 流程檔頂層加 `defaults: run: shell: bash -c "true" {0}`,效果相同。
  - 總結工作的 checkout 加 `ref: main`,改拿主線的流程檔比清單,合併請求新加但沒接的工作就看不到。
- 三種都要有人刻意這樣寫,不像手滑,所以列 minor。可以斷言總結工作區塊的行集合完全相等,並禁止頂層 `defaults:`。

## 其他改壞的結果
| 改壞 | 結果 |
|---|---|
| 拿掉「沒收到結果」那段 | 紅 |
| 認不得的情況退回用全套期望 | 紅 |
| 切工作時遇到空行就結束 | 紅 |
| 先取尾 40 行再過濾 | 紅 |
| 從簽章清單拿掉新腳本 | `-k t_ci_all_green` 照綠,`-k anchor` 轉紅(沒有另外確認紅的原因) |
| 參數錯時改回 0 | 照綠;執行那一行被接線測試釘住,走不到 |
| `continue-on-error` 的縮排寫死 4 格 | 照綠;對現在的流程檔等價 |

未改動的複本跑 `-k t_ci_` 是 207 passed, 0 failed。

## 逐項檢查
- **邊界**:空清單、非物件、值不是物件、缺 `prep`、缺 `suite`、流程檔沒有工作,結果都是紅。帶引號的鍵、行尾註解、CRLF 沒看到問題(CRLF 只靠讀碼判斷)。
- **例外與 None**:`json.loads` 失敗有接。主程式載入失敗會拋例外,離開碼非 0,仍是紅。
- **資源**:腳本沒有需要收尾的東西。測試建的暫存目錄自己不刪。
- **冪等、時間、不可逆**:腳本只讀不寫,重跑結果相同。時間與不可逆不適用。
- **新舊互讀、寫一半、衍生資料**:不適用。
- **抽出 `_ci_split_jobs`**:跟原本內嵌的邏輯逐行相同,原呼叫端行為沒變。
- **後端卡 be-api-compat**:`_ci_fail_log` 的回傳型別與上限不變。
- **後端卡 be-authz**:沒有新增端點。權限仍是 `contents: read`,`NEEDS` 走環境變數,不拼進指令。
- **表態 py-eventloop na**:同意,腳本是一次跑完的同步程式。

## 平台行為
- 官方文件:`skipped` 與 `neutral` 也算通過必要檢查,工作名要在各流程檔間唯一。repo 只有 `ci.yml` 一支。https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- 官方文件:取消時 `if: always()` 的工作照跑,該頁沒寫整個執行的結論。https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-cancellation
- 未驗證:被新推送取消的舊執行,結論是 `failure` 還是 `cancelled`。若是前者,`ci-wait` 對舊提交會記紅而不是「未定」。
- 未驗證:同一個頭提交另開一個指向非主線分支的合併請求,會產生第二個同名 `all-green`,誰算數我沒查到。這是必要檢查的通性,不列發現。
- fork 或一般合併請求可以改腳本與流程檔,計劃〈實務隱患〉已寫明靠簽章與代碼審。

## 固定席筆記
- **bound-tests-gate(★INVARIANT★)**:不影響。`code-loop check` 與後盾步驟沒動,筆記已補上總結工作。
- **lumos-cli-read、guard-kill、lumos-cli-lifecycle(★INVARIANT★)**:不影響。這次沒碰搜尋、guard kill、re-inject 的路徑。
- **測試假綠形態(★INVARIANT★)**:沒有違反。新測試大多有前置斷言,強度缺口見 F2、F3。
- **pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger(★RISK★)**:不影響。流程檔的留痕閘步驟沒改,記帳邏輯沒改。
- **只列名的其餘節點**:沒有逐篇讀。

repo 沒有改動;自己那一層臨時目錄已刪。最嚴重等級:minor。
