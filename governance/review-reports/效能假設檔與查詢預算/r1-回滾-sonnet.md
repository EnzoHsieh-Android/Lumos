severity: blocker

已讀全份 spec(含驗收條款 S1–S26、預期值表、回退、對不上)。我先列這份設計會寫檔、寫帳、留基線、或在資料庫那頭留東西的入口。

- 工具本身不寫任何檔。`check`、`profile`、`budget`、`calibrate` 都只印出來。
- 輪廓檔、結果檔、`--baseline` 基線、匯出檔都是專案自己產生或用重導向存下來的。
- 假設檔 `.lumos/perf-assumptions.json` 是專案人工寫的。
- 要動到的帳和筆記有三處:`Macrobenchmark退步提醒_計劃` 已標作廢的那一行、新開的 `Systems/效能假設檔` 節點、計劃自己的 `[test:]` 綁定。
- 資料庫那頭有第三階段的 `psql` 連線和三道查詢,另有專案替它建的唯讀角色。

## 第一至第三組:格式改版、回退不完整

**F1**
severity: major
blocking: 是。實作者對「假設檔格式版本不認得」、「來源三態改值」會各做各的,舊檔與新檔互讀的結果不一致。
引句:「全域:格式版本、資料庫引擎與大版本、校正門檻倍數(選填,沒寫就是 3;見範圍 10)。」
引句:「來源三態 `assumed`(假設)、`estimated`(估算,例如照類似系統推)、`measured`(實測);日期是 `YYYY-MM-DD`。」
- 格式版本只是個欄位,spec 沒定義 `check` 遇到「版本比工具新」、「版本比工具舊」、「沒有版本」時要怎麼做。
- 〈要人裁〉第 2 項已經承認來源可能從三態改成四態。
- 第一階段工具若看到未知來源值,依範圍 2 的字面是「來源不合法 → 格式錯 → 非零」。
- 專案若更新到新格式後又把工具退版,舊工具會把整份假設檔判成格式錯。
- 〈回退〉只說「留著不會被任何東西讀」,沒處理「退版後舊指令讀到新格式的檔」。
- 這句只有在整個功能被反轉、指令都不存在時才成立。第二、三階段單獨退回(指令還在)時,第一階段指令會讀到新格式欄位。

**F2**
severity: major
blocking: 是。輪廓檔與結果檔是有版本演進的契約,spec 只替假設檔留了版本欄位。
引句:「`--source local-metrics --file <檔>`」
引句:「`lumos perf-assume calibrate --measured <輪廓檔>`」
- 輪廓檔由 `profile` 的 stdout 重導向存下來,再餵 `calibrate`。結果檔、`--baseline <上一次的結果檔>`、匯出檔也一樣,都是專案手上的檔。
- 這幾種檔都沒有格式版本欄位。
- 第二階段要在結果檔加兩個選填欄位,所以這是必然會發生的改版。
- 退版後,舊版 `budget` 讀到多了欄位的結果檔和基線,要忽略、要報錯、還是要當成沒量到,spec 沒說。
- 輪廓檔也沒有版本。第三階段 `calibrate` 若新增輪廓欄位,存在專案裡的舊輪廓檔就沒辦法分辨,可能被當成「量到了但值為空」。
- 這跟範圍 3「填不出來給空值並在 `gaps` 寫原因;不准拿別的東西頂替」衝突。

**F3**
severity: major
blocking: 是。〈回退〉照字面做會留下失效的筆記綁定,並把已作廢的舊決策維持在作廢狀態。
引句:「專案裡已寫的假設檔留著不會被任何東西讀,不用清。」
引句:「第二、三階段:各自反轉那一個功能提交(轉接、頁數判斷、校正比對、技能節)。」
- 第一階段回退只列了指令、測試、技能節、`Systems/效能假設檔`。以下幾件沒處理,「等於把那個功能提交反轉」不成立:
  - 計劃條款 S1–S26 的 `[test:t_perf_assume_*]` 綁定。測試被刪後,綁定會懸空。
  - 計劃筆記本身的狀態,以及它在 `Systems/csharp規則包` 的落點。
  - 範圍 11 隨技能節落地的文字,回退清單也沒提。
- 第三階段回退沒有還原 `Macrobenchmark退步提醒_計劃`:
  - 該篇已把「只讀結果檔」那條標成 `[status:superseded] [被取代:Projects/效能假設檔與查詢預算_計劃#d1]`。
  - 這份計劃的決策 d1 若撤掉,舊決策仍是作廢狀態,指向一個已不成立的決策。
  - 〈舊否決比對〉第 2 項明講這個翻案,但回退沒有對應的反向動作。
- 退第二階段時,第三階段的功能提交若已合進主線,「反轉那一個功能提交」會和後面提交改到同一批檔而衝突。「前一階段不受影響」沒有講後一階段怎麼辦。

file: `docs/lumos-toolchain-knowledge/Projects/Macrobenchmark退步提醒_計劃.md:87`:該行已是 `[status:superseded] [被取代:Projects/效能假設檔與查詢預算_計劃#d1]`,下一行拆出了「Android 基準這條線照舊只讀專案產生的結果檔」。

**F4**
severity: major
blocking: 是。這個帳的量法目前做不出來,若為了量而去寫帳,退版後帳上有沒人認得的閘名。
引句:「量法:REVISIT 那天在每個接了 Lumos 的 C# 專案看假設檔在不在、`lumos gov --stats` 裡這幾類提醒的次數。」
- spec 沒有任何一處說 `perf-assume` 的提醒會寫進治理帳。範圍 2、4 只寫「印一行」。
- `gov --stats` 只統計 `_KNOWN_GATES` 名單內的閘。照字面實作的 `perf-assume` 不會出現在統計裡。
- 若實作者為了量而加寫帳,要先把新閘名加進 `_KNOWN_GATES`,並過測試 `t_gov_stats_gate_drift`。〈回退〉就必須連帳上已寫的記錄一起處理,spec 沒提。
- 〈之後才能升成擋〉的三條 REVISIT 條件(「連續 4 週每次推送都產生結果檔」等)沒有指出任何機制能產生這些量測。

file: `scripts/lumos:18680`:`_KNOWN_GATES` 是封閉名單。
file: `scripts/lumos:1891`:`_gate_event` 對不在名單上的閘名「沒有寫」。
file: `scripts/test_lumos.py:9679`:`t_gov_stats_gate_drift` 守這張表。

## 第四至第六組:第三階段在資料庫那頭

這三條我都在拋棄式 PostgreSQL 18.6 容器實跑過,輸出在各條下面。

**F5**
severity: blocker
blocking: 是。spec 把「連線資訊只從環境拿」寫成唯讀兩層防線之一,但專案用 libpq 標準做法(連線服務名、`~/.psqlrc`)就能把這兩層關掉。
引句:「工具沒有收連線字串的參數,不讀、不存、不印密碼,也不把任何連線用的環境變數值印出來。」
引句:「連線選項帶唯讀交易、語句逾時 5 秒、等鎖逾時 1 秒;連線逾時 5 秒;整個子程序 15 秒沒回來就放棄。」
- spec 沒說連線選項怎麼送進 `psql`。最自然的做法是設環境變數 `PGOPTIONS`,實驗用的就是這個。
- 兩個繞過路徑都量到了:
  1. **`psql` 沒帶 `-X` 會讀 `~/.psqlrc`。** `PGOPTIONS` 設唯讀,`PSQLRC` 指到一個只有 `set default_transaction_read_only=off;` 的檔,`show default_transaction_read_only` 回 `off`。
  2. **連線服務檔裡的 `options` 蓋過 `PGOPTIONS`。** 服務檔寫 `options=-c default_transaction_read_only=off`,用 `PGSERVICE` 連,同樣回 `off`。
- 〈依據來源〉第 242 列和範圍 12 的規矩都叫專案用連線服務名加密碼檔。這是官方建議路徑。
- 照 spec 字面實作,唯讀、語句逾時、等鎖逾時三個連線選項可以被專案端的設定檔無聲蓋掉,而工具印不出來(它不讀、不印連線資訊)。
- S23 的假 `psql` 測試只檢查「命令列有帶這些選項」,抓不到這件事。
- 範圍 12 沒有要求 `psql -X`、也沒有要求連上後驗證實際生效的設定。

實跑輸出摘錄(`PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=5000 -c lock_timeout=1000'`):
```
PSQLRC=/tmp/psqlrc-test psql -c "show default_transaction_read_only" -Atq   -> off
PGSERVICEFILE=/tmp/svc.conf PGSERVICE=svc psql -Atqc "show default_transaction_read_only"   -> off
```

**F6**
severity: major
blocking: 是。「在資料庫那頭什麼都不留」這句在 spec 裡出現多次,字面不成立,而且工具自己的查詢會污染它下一次讀到的資料。
引句:「直接取數只讀、不在資料庫留下任何東西」
- 我用同一組連線選項,以 `pg_stat_statements.track_utility=on` 跑了「工具的查詢」再「讀統計」。結果是工具自己的查詢會留在 `pg_stat_statements` 裡。實跑輸出:
```
1|select c.relname, c.reltuples, c.relpages from pg_class c where relkind=$1
1|select pg_stat_statements_reset()
1|select queryid, calls, left(query,$1) from pg_stat_statements
```
- 所以下一次 `--live` 會把上一次三道查詢當成業務查詢輸出。它們進輪廓的執行次數,也進校正比對。
- 範圍 9、12 的過濾只涵蓋重設指令與交易控制指令,沒有排除工具自己的查詢,也沒有為它們標記。
- spec 沒要求設 `application_name`。資料庫日誌(`log_connections`、`log_statement`)與逾時被取消的查詢,也會把工具的查詢和主機資訊留在日誌裡。
- 對「資料庫那頭有沒有殘留」要答:有,而且是會回流的。
- 〈實務隱患〉「已排除:不可逆」那行把這件事寫成「已排除」。

**F7**
severity: major
blocking: 是。實作者對「一次 `psql` 呼叫跑幾道查詢、中途失敗怎麼辦」有兩種以上讀法,而「撈不到就說沒有,不是零」靠它成立。
引句:輪廓不輸出任何列,`gaps` 記是哪一種,印一行提醒,結束碼 0。
引句:「發出去的查詢是寫死在工具裡的三道 SELECT」
- 兩個轉接各用其中兩道:累計統計 + 超級使用者檢查,表大小 + 超級使用者檢查。spec 沒說是一個還是多個 `psql` 子程序。
- 「整個子程序 15 秒」暗示一個,但同一條連線跑兩道查詢,若第一道失敗,交易已中止,第二道也會失敗。部分成功時要不要輸出、`gaps` 記什麼,spec 沒定義。
- 「擴充套件沒安裝或沒預載(`pg_stat_statements` 檢視不存在)」不在列舉的失敗類別裡。只列了:環境沒連線資訊、沒裝 `psql`、連不上、逾時、權限不足。這是最常見的失敗,卻沒有對應分類。
- 超級使用者檢查查詢失敗時,「只發那三道查詢、照樣輸出」與「撈不到就不輸出」哪個優先,沒有說。

## 第八組:殘骸

**F8**
severity: major
blocking: 是。〈回退〉把專案端的憑證與角色全部交給專案決定,而同一次回退會刪掉教人怎麼收拾它的技能節。
引句:「直接取數不在資料庫留下任何東西,專案為它建的唯讀角色要不要刪由專案自己決定。」
- 範圍 12 的技能節要求專案建一個 `pg_read_all_stats` 成員角色、配密碼檔與連線服務名。
- 〈回退〉第二、三階段是反轉功能提交,技能節也跟著被刪,專案手上就沒有「怎麼找出、撤銷這個角色與密碼檔條目」的說明。
- spec 沒要求技能節把角色名與服務名寫成固定、可搜尋的名稱,也沒有給「撤銷」的步驟。
- S26 的手動驗收也是在容器裡建角色,同樣沒有收拾步驟。
- 專案端會留下一組有統計讀取權的長期憑證,指向可能是正式庫,而工具已不存在,沒人再用它。

## 已讀無 finding

〈摘要〉、〈白話〉、〈為什麼〉、〈現況〉、〈範圍〉其餘、〈之後才能升成擋〉、〈落地順序〉、〈不做〉、〈要人裁〉、〈依據來源〉、〈實驗證據存哪〉、〈舊否決比對〉、〈對不上〉已讀,除上列外無 finding。

## 起過與移除的容器與映像

- 容器:`lumos-seat-hg-rb`(`postgres:latest` 即 PostgreSQL 18.6,沒有發布埠;只在容器內用 `docker exec` 執行)。已用 `docker rm -f lumos-seat-hg-rb` 移除。
- 第一次嘗試綁 127.0.0.1:55432 失敗(埠已被別人占用),那個容器沒有建起來,我沒有動別人的容器。
- 映像:沒有新拉。用的是本機已有的 `postgres:latest`。
- 暫存目錄 `/tmp/lumos-seat-work/效能假設檔與查詢預算/回滾-sonnet` 已刪。

最嚴重 severity 是 blocker(F5),blocking 共 8 條(F1–F8)。
