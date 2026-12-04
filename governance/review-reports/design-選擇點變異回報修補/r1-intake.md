# design-選擇點變異回報修補 第 1 輪收貨

preflight-4: ran

## 機械排乾(派工前)

- refcheck:0 缺、0 超出。prose-lint:0。
- pitfalls --check:命中 payment、external-send、prod-irreversible、self-governance;原計劃〈實務隱患〉沒逐類答併發、效能、資源與守衛面(誤擋逃生口)→ 補四行。金流、對外送出、不可逆原本已有「已排除」。

## 前掃(首輪,四項;代理只讀,編排者改真檔;讀 106ca5d89)

- ① 未定義的詞:「沒有 `timeout_s` 的舊列」→ `_choice_kill_judge` 收的列只來自本次執行,沒有舊列;改成「列沒帶 `timeout_s` 時(例如測試餵的假列)」。
- ② 壞引用:「規則包 `check.py`」補全路徑 `configs/ast-grep/kotlin-android/check.py`。
- ③ 範圍矛盾:
  - S3 預期值表 `sleep 30` 的基準也會睡 30 秒(基準與壞法跑同一條命令),上限不會是 2 → 改成「被改的檔含壞法字樣時才 sleep」。
  - S8「C-5 照舊打亂」但 C-5 只有一個候選、驗不出 → 改成「傳不含 C-1 的 first 時 C-1 照舊」。
  - 〈回退〉「帳上欄位只多不改」與帳上 reason 字樣改變矛盾 → 改寫。
  - 〈做法〉4「時間不變」與〈實務隱患〉「存活變多」矛盾 → 改「壞法數不變、耗時可能上升」。
  - 〈做法〉1 兩個模式同給時「<模式>」取誰沒定 → 照現行先後取主模式。
- ④ 語意(修改前 → 後):
  - 「`gradle`(這一組 run_cmd 的第一個詞經 `_is_gradle_head` 判)」→「經既有 `_gradle_task_list` 拆段後至少一段是 Gradle」。理由:`cd app && ./gradlew test` 第一個詞不是 gradle;專案已有拆段函式。
  - 「結果列多兩欄」→ 補「要進三處白名單:`_KillHooks.flush` 的 on_row 列、`result_out["rows"]`、kill-log 列;`_choice_kill_judge` 回傳多一個元素(逾時那一列),唯一呼叫端 `finish` 從它讀」。理由:三處都是白名單、judge 回傳五元組不含列,照原字面實作 finish 拿不到欄位。
  - 「原因字樣改成『壞版測試跑超過時限(N 秒)』」→「帳上 reason 冒號前段固定『壞版測試跑超過時限』,秒數放冒號後『上限 N 秒』」。理由:治理帳統計 `str(reason).split(":")[0]` 當鍵,原寫法每個秒數拆一個鍵。S4 條款與預期值表跟著改。
  - 「`_kill_res_excerpts` 把輸出的結尾當失敗摘錄」→「先挑錯誤行,挑不到才取結尾」。
  - 〈做法〉4 一次性成本漏一條重跑路徑:依覆蓋判的存活,覆蓋指紋 `_choice_cov_sha` 含 `new_sha`,壞法換了也重跑 → 補上;「實際重跑 0 行」結論不變(那範圍的存活全放行過)。
  - `_choice_pick` 與 `functools.partial(_choice_pick, …)` 也要接 `first`;自檢要看解析後的列 → 補。
  - S6 的 N:開覆蓋時 `p["order"]` 已縮成經過那一行的子集 → 補一句。
  - 末行補:釘著「測試掛住」的既有測試一起改。
- 沒有動到核心裁定(一行一個壞法、逾時仍是弱證據、不做固定多試一次邊界互換)。
- 席位可覆核推翻以上任何一條。
