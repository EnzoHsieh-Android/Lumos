severity: minor

我讀完整份測試包,並在副本裡跑了 `-k deploy_observe`:170 項全綠,約 3 分鐘。我另做了 6 個合理的改壞變異,都沒有讓測試翻紅,可見下面 5 條斷言偏寬或沒測到。11 支新測試的場地輔助(假 az、假 Prometheus、可控時鐘)沒有讓既有測試的行為變掉。我沒找到 blocker 或 major。

## Findings

1. S4 A 只用數字「21」「40」判輸出,失敗訊息的筆數順序反了也照綠
severity: minor
blocking: 否
引句:「r["rc"] == 1 and "21" in r["out"] and "40" in r["out"]」
file: `scripts/test_lumos.py:419`
- 輸入是 az 回 [40, 21],走到 `_dv_observe_ai` 最後一行,輸出「失敗比例過高:{total} 筆請求裡 {failed} 筆失敗」。
- 變異:把訊息裡 `{total}` 與 `{failed}` 對調,印成「21 筆請求裡 40 筆失敗」。
- 結果:`-k deploy_observe_appinsights_fail` 9 項全過。
- 預期值表要求「印筆數與門檻」,測試沒綁數字所屬的欄位。S4 E 有寫「3 筆」「10 筆」,A 沒有。

2. 預設的 `ingest_grace_seconds`(180)沒有任何 finish 測試驗到
severity: minor
blocking: 否
引句:「def _dv_obs_checklist(observe, queues=False, seconds=60, grace=0, production=False):」
file: `scripts/test_lumos.py:163`
- 輔助函式總是寫入明確的寬限值(預設 0)。
- 唯一用 `grace=None`(不寫該欄)的是 S1,但 S1 只跑到 start。
- 變異:把 `_DV_GRACE = 180` 改成 `0`,`-k deploy_observe_appinsights` 42 項全過。
- 欄位表寫「預設 180」,S5 的「還在寬限內」判定全靠明確傳入 `grace=180`。

3. 預設排除路徑只驗到前兩個
severity: minor
blocking: 否
引句:「'!in ("/health", "/healthz"')) and "contains" not in q, q)」
file: `scripts/test_lumos.py:383`
- 變異:把 `_DV_AI_EXCLUDE` 砍成只剩 `/health`、`/healthz`(拿掉 ready、readyz、live、livez、metrics)。
- 結果:`-k deploy_observe_appinsights_pass` 9 項全過。
- 這是照預期值表的前綴寫的,表本身就只列前兩個。欄位表寫的是七個,所以測試與表一起漏掉其餘五個。

4. 權杖形狀只驗了「含空白」,20 到 8192 字的長度界線沒測
severity: minor
blocking: 否
引句:「"setup": token({"out": "a b\n"})」
file: `scripts/test_lumos.py:655`
- 計劃規定權杖要是 20 到 8192 個合法字元。
- 測試只有 40 字元的合法權杖,和含空白的非法權杖。
- 變異:把 `_DV_TOKEN` 的 `{20,8192}` 改成 `{1,9}`,`-k deploy_observe_prometheus_fail` 25 項全過。這個變異會被 S7 C 的 40 字元權杖抓到,但我沒另外跑 S7 C 驗證。
- 單測「5 個字元的權杖」或「8193 字元」都過不了,但沒測試。這一條沒有跑 `{1,8192}` 的變異,所以下界缺口是讀碼推出來的。

5. 「還要等 N 秒」的無條件進位沒被驗到
severity: minor
blocking: 否
引句:「check("S5 F 差 1 秒到期限 → 結束碼 3、還要等 1 秒"」
file: `scripts/test_lumos.py:464`
- S5 與 S2 的所有等待時間差都是整數秒(175、1、30)。
- 變異:把 `_dv_wait_left` 的 `int(limit - elapsed + 0.999)` 改成 `int(limit - elapsed)`,`-k deploy_observe_appinsights_grace` 7 項全過。
- 預期值表寫「無條件進位」,測試沒有帶小數秒的完成時刻。

6. S1 為每個壞案例各開一個完整場地
severity: minor
blocking: 否
引句:「lab = _DvLab(c)」
file: `scripts/test_lumos.py:313`
- 67 個壞案例加 11 個好案例,各建一次假 repo、假家目錄、假 kubectl、假 az 與 HTTP 伺服器。
- 這支測試跑了 49.7 秒,超時上限 180 秒,餘裕只有 4 倍。
- 同一個 diff 已新增 `set_checklist`(S3 就在用),可以同一個場地換清單。
- 機器忙、分片同時跑時,這支最先逼近 180 秒上限,代價是它一超時整個分片就紅。

7. S4 D 沒照預期值表的輸入
severity: minor
blocking: 否
引句:「r = _dv_obs_case([_DV_AI], az=[{"rows": [0, 0]}, {"rows": [5, 0]}], production=None)」
file: `scripts/test_lumos.py:436`
- 表寫「D:同 C 但 production 沒寫」,C 是寬限 120 秒、14:03:05 finish。
- 測試 D 用預設寬限 0、65 秒。
- 對輸出的「不要往正式環境打測試請求」沒有影響,但它沒驗到「production 有寫 false 與沒寫之間,等待秒數不同」的前提。

## manifest 逐條判定

- claim 1(`scripts/lumos:48138`,`\bopen\s*\(`,檔案 handle):誤報。那一行是 `urllib.request.build_opener(...).open(req, ...)`,而且在 `with ... as resp:` 裡,不是檔案開啟,離開區塊就會關。
- claim 2(`scripts/lumos:48156`,`threading.`,共享狀態有沒有鎖):誤報。這個 repo 判併發類為範圍外;而且 `box` 是區域 list,背景執行緒只 `append`,主執行緒 `join` 之後才讀,被放棄的執行緒事後 `append` 不會被用到。

## 圖譜鏡頭

- 這次沒附固定席節點(鏡頭計算超時),所以沒有逐條節點可答。
- 這份是測試包,只動 `scripts/test_lumos.py`,沒有改 `scripts/lumos` 的行為。
- 它不會破壞既有合約:新增的假伺服器路由只吃 `/api/v1/query` 開頭的路徑,原本的 `/api/queues/...` 管理介面走原路徑。
- `_DvLab.close()` 會還原時鐘,S6 的各個改常數的測試也都用 `undo` 還原,沒有殘留的全域改動。
- 派工詞沒有「這次新增的殘留」段,所以沒有殘留決策與問答列要對。

severity: minor
