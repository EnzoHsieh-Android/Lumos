severity: clean

我逐 hunk 讀完整份 diff,八個角度都找過,沒有找到講得出具體失敗場景的缺陷。

我另外在 `/Users/enzo/harness/lumos-voluntary-sign` 照規定跑了兩批測試,沒有改任何檔:
- `-k t_sgfix_`:70 支全過。
- `-k t_signoff_expected`:15 支全過。

沒有測試紅,所以沒有留下 `gctl-run-*` 暫存目錄。

## 被刪掉或換掉的行為
- `_cmd_signoff_expected` 原本對「不需要簽的計劃」直接回 2。現在改走 `_expected_sign_table`:必簽的照 `_expected_requirement` 的集合查,不需要必簽的走自願簽。
- 自願簽的守衛沒有放鬆:
  - 沒有新行為條款(含全標 keeps)、沒有 `## 預期值表` 節,照樣回 2。
  - 表沒覆蓋全部新行為條款,由 `_expected_table` 的 `miss` 擋下。
  - 照最嚴的集合查,不扣人裁條款;這個集合包含必簽那份,所以過了自願簽的表,升成必簽時也過格式檢查。
- 推送前的比對原本是行內寫法,現在抽成 `_expected_sign_hits`,多了 `isinstance(e, dict)` 檢查。`hits[-1].get("origin")` 的語意沒變。
- 被改翻的測試子斷言(S6)只翻了「風險低不收簽」這一個。其餘子斷言(帶 `--by`/`--ref`、帳檔唯讀)沒動。測試裡把治理帳還原,後面的「沒有任何簽核事件」斷言照舊成立。

## 呼叫端追蹤
- `_spec_gate_front` 只被 `cmd_spec_gate` 呼叫,沒有 JSON 輸出或機器解析路徑會被多出來的一行弄壞。
- 簽核存的 `plan` 是 vault 相對路徑,規格閘那一行傳的 `rel`、推送前傳的 `prel` 也都是 vault 相對路徑,兩邊鍵一致。
- `_gov_vc_gate_events` 保證回傳 dict,所以那一行裡沒有 `isinstance` 檢查的 `e.get("kind")` 是安全的。
- `gov` 統計列和欄位型別表都登記了 `voluntary`。S20 測試覆蓋:必簽只數必簽、自願簽另列、`voluntary` 不是布林的那一筆不算。

## 效率
每次風險低的 `spec-gate` 都讀一次整本治理帳。這個 repo 的帳檔 23MB、12.7 萬行,我實測掃描約 0.04 秒。講不出具體代價,不列。

## 表態記錄
五題 `na` 的說法都成立:新增程式碼是同步命令列流程,沒有 async、外呼或快取。

## manifest 逐條判定
- `scripts/test_lumos.py:163826`(RUF059 `p2`)、`:163903`(`d2`/`p2`)、`:163944`(`p`):誤報。這些是 `d, kg, p = _hre_repo(...)` 的三元組解包,測試檔其他地方也是同一寫法,拆開沒有任何行為差別。
- `scripts/test_lumos.py:163946`(DTZ005 `datetime.datetime.now()`):誤報。測試造的 `ts` 要跟正式程式 `cmd_signoff` 寫帳用的 `datetime.datetime.now().isoformat(timespec="seconds")` 同格式。

## 圖譜鏡頭固定席答覆
- **lumos-cli-read(search 排除 superseded)**:不影響。這份 diff 沒碰 `search` 或搜尋濾網。
- **design-loop(處置閘第五步)**:不影響。diff 只動 `signoff --expected`、規格閘的一行輸出和 `gov --stats`,沒碰處置閘或審材判斷。
- **pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger**:不破壞合約。diff 只在治理帳加一個 `voluntary` 布林欄位,有進欄位型別表和 `_gov_row`。推送前仍只認 `kind=expected-signed`,沒有新增事件 kind。
- **bound-tests-gate**:不影響。被翻的 S6 條款綁的 `t_signoff_expected_refuse` 實跑全過,新增的四支 `t_sgfix_*` 測試也都有對應的條款綁定。
- **測試假綠形態(還原翻紅釘要有前置斷言)**:新測試符合。S11、S13、S14 都有「★前置★」斷言證明現場成立(門判低、門判高)。S12 沒有前置斷言,但每個子斷言都同時驗 rc 2、沒寫事件和訊息內容,不會因為走不到分支而假綠。
- **guard-kill**:不影響。diff 沒碰 `guard kill` 的判定。
- 超出上限只列名的節點:讀了 diff 後沒看到牽連到它們的改動。

最高嚴重度:clean
