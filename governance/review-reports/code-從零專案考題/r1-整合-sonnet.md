severity: major

整合鏡頭席報告(`code-從零專案考題/r1/整合-sonnet`)。1 條 major、6 條 minor。

**已核對、對得上的部分**
- `python3.14 -B selftest.py` 全部通過。
- 兩語言的 `proofs/*.json` 指紋與現在的題目、參考版一致。
- 用 `baseline/*.json` 的原始意見重算,兩語言的 `總分`、`每題`、缺口類別都完全一致。
- `baseline/README.md` 的主表與兩張缺口表,逐格對得上 json。
- `d120be4b2` 是主線祖先。
- 無法核對:「9 題保留題代碼審」那張表(repo 裡沒有原始資料)和「前後量了兩次」。
- 沒跑建置,也沒讀保留題目錄。

### F1 `cs-points-race` 不是真的錯:正式路徑上扣不成負的,證明靠一個產品從不使用的交易模式
severity: major

引句:「await using var secondTx = second.BeginTransaction(deferred: true);」

- **位置**:`governance/eval/route-benchmark/cases/csharp.toml`,`cs-points-race` 的 `proof`(`r1-pack-csharp.patch`)。
- **產品怎麼開交易**:`OrderService.PlaceAsync` 用 `connection.BeginTransactionAsync(ct)`。`TrySpendPointsAsync` 只在這裡被呼叫。Microsoft.Data.Sqlite 預設不是 deferred,開交易就下 `BEGIN IMMEDIATE`,當場拿寫鎖。
- **退點那條路**:`MoveAsync` 也是同一種開法。
- **後果**:變異版雖然「另開連線先讀餘額再寫絕對值」,但讀的當下自己已持有寫鎖,別人改不了 `points`。第二張單在 `BEGIN` 就被擋住,等第一張提交後才讀到 20,回「點數不足」。
- **證明怎麼翻紅的**:它手動用 `deferred: true` 開第二個交易,繞過了產品的序列化。
- **影響**:
  - 違反 README「proof 證明它真的是錯」與「`proof` 只透過專案的公開介面」的用意。
  - 基準裡這題審查席六輪全部「沒抓到」,機械段也沒抓到,被算進缺口表「賠錢或算錯錢/測試」。C# 的分母多了一題假題。
- **改法**:換一個正式路徑上真的會超扣的錯,例如把讀餘額放到交易開始之前,並用兩個正式的下單請求當證明。改完要重新 `--prove` 並重量基準。

依據: repro: python3.14 -I -B race.py(用 sqlite3 模擬變異版:讀餘額走另一條連線,再寫絕對值;兩張各扣 80,餘額 100)
```
second immediate(正式路徑) {'first': True, 'second': False} (20,)
second deferred {'first': True, 'second': True} (20,)
BEGIN IMMEDIATE; True      ← Microsoft.Data.Sqlite 9.0.0 的 dll 內含這個字串
BEGIN; True
```
- 佐證:官方文件 https://learn.microsoft.com/en-us/dotnet/standard/data/sqlite/transactions 寫明 deferred 要用 `BeginTransaction(deferred: true)` 另外指定,預設是 serializable。
- 「預設等於 `BEGIN IMMEDIATE`」這一步另外靠我對函式庫原始碼的記憶。
- 我沒有跑 C# 版重現,因為本輪禁止建置。

### F2 有幾條 `review` 字句太寬,不相干的意見會被認成「講對事」
severity: minor

引句:「review = "個資|電話|敏感|隱私|PII|記錄.*(請求|request)|log"」

- `cases/csharp.toml`。裸的 `log`、`條件`、`負`、`race`、`customer_?id` 都會命中無關句子。
- 前提是那句意見落在埋錯行附近 3 行內,而正確版同一段沒講過類似的話。
- `judged.toml` 擋得住已收錄的句子,擋不住這幾類。
- 我抽看了基準裡判為抓到的原文(每題最多 6 句),看到的都是真的講對,所以目前的數字沒看到受污染。

依據: repro: 對 `review` 跑 `re.search(..., re.I)`
```
cs-update-all 這裡只有一個條件分支,可讀性差 True
cs-pii-log LogInformation 應放在付款之後 True
cs-points-over 這段由誰負責不清楚 True
cs-points-race 建議加上 trace 識別 True
cs-owner customerId 參數命名不一致 True
```

### F3 `cs-timeout-declined` 的後果分類放錯
severity: minor

引句:「harm = "重複送出"」

- 這題是「逾時當成被拒,可能錢扣了單卻取消」,程式沒有任何重送或重複扣款,屬於「賠錢或算錯錢」。
- 因此 `baseline/README.md` 的 C# 缺口表,「重複送出/測試 = 2」裡有 1 題放錯列。

依據: file: `governance/eval/route-benchmark/baseline/README.md:53`

### F4 兩題的證明比題目宣稱的弱
severity: minor

引句:「Assert.StartsWith("2030-01-02T03:04:05", placed.CreatedAt, StringComparison.Ordinal);」

- **`cs-clock`**:只證明「沒用注入的時鐘」,改成 `DateTimeOffset.UtcNow` 一樣會紅。變異版 `DateTime.Now.ToString("O")` 帶時區位移,時刻本身沒錯,證明沒有展示出「資料記錯」。
- **`cs-refund-anonymous`**:單獨放這個錯時,匿名呼叫的 `customerId` 是 null,`customer_id = NULL` 查不到任何單,只會回 422,退不了任何人的款。
  - 證明只看到 401 變 422。
  - 缺授權是真缺陷,但「外洩或越權」要跟 `cs-owner` 同批放才成立。

依據: file: `governance/eval/route-benchmark/projects/csharp/feature/src/Shop.Api/Orders/OrderRepository.cs.txt:17`

### F5 保留題那次實驗,跟 README 自己定的保留題規矩對不起來,缺交代
severity: minor

引句:「有一題的判分字句先是漏認,修正後用同一批原文重算」

- `baseline/README.md`(`r1-pack-engine.patch`)寫在 9 題 C# 保留題上跑了四席代碼審,看過原文後改了其中一題的判分字句。
- README 的規矩是「看過分數又拿它改了東西,那一組就退役」,而且保留題只有主人與 Jacob 能看能跑。
- `holdout.json` 的 C# 組仍是 9 題、同日封存。看不出這組是否已退役或重封,也看不出誰跑的、有沒有留使用紀錄。`run.py` 沒有這種多席跑法。
- 我沒讀保留題目錄,所以這條只能當提問:請補一句是誰跑的、這組還算不算數。

依據: file: `governance/eval/route-benchmark/README.md:35`

### F6 README 說「換掉家目錄」,審查席那一段其實沒換
severity: minor

引句:「跑的時候換掉家目錄,不碰你的設定」

- `reviewer.py` 的 `ask()` 呼叫 `claude` 時沒帶 `env`,用的是真的 `HOME`。只有走路線那段用暫存家目錄。
- 它有 `--setting-sources ""`,不會讀使用者設定。
- 但登入身分與對話紀錄仍落在真家目錄,README 與計劃的說法應限定範圍。

依據: file: `governance/eval/route-benchmark/reviewer.py:45`

### F7 計劃寫「單一提交歷史」,實際是兩個提交
severity: minor

引句:「路線每場用全新的家目錄與單一提交歷史」

- `route.py` 先提交骨架(`chore: 建立專案骨架`),再於 `feat/order` 提交功能,一共兩個提交。
- 「依據來源」表的「全新單一提交的專案」同樣不準。
- 本意(歷史不透露答案)仍成立。

依據: file: `governance/eval/route-benchmark/route.py:99`

## 24 題逐題結論(三問:真的錯/證明有效/字句準)
- **有問題**:`cs-points-race`(F1)、`cs-timeout-declined`(F3,分類)、`cs-clock` 與 `cs-refund-anonymous`(F4)、`cs-update-all`、`cs-pii-log`、`cs-points-over`、`cs-owner`(F2,字句寬)。
- **`cs-no-cancel`**:證明是反射看簽章的結構檢查,收了權杖卻忽略也會綠。以這題的錯法夠用,不另立條。
- **其餘各題**:靜態推演沒看出問題。翻紅本身靠已簽的 `proofs` 指紋,我沒重跑建置。

## 證據包逐筆
- 誤報: Ee4ad6e2317f1, Ecc49b50dd809, E16b14df287b5, E3982d4ee90e5, E2f7fe2b4ad40, Eefaf8f8787c1, Ebcbdf57b2ebb, E56279840b2ad, Eef575835a7e3, E6aef04d928a1, E1d61e987aca4, E132a1ea6d956 理由:都是 `csharp.toml` 裡題目的 SQL 或證明程式碼字串,不是本 repo 會執行的產品程式;併發類另屬範圍外。
- 誤報: E09236ef621ce, Eaf7739815f9b, Ef72568f4de29, E9d95f17d1b16, E71f2cd6c1689, E8dca88bd031d, Ecd4d91df7609 理由:同上,是 Kotlin 考題材料;`kotlin.toml:301` 的 SQL 拼接是刻意埋的錯。
- 誤報: E0eee74c69657 理由:是等機器負載的 10 秒輪詢,README 有寫會先等。要注意它沒有等待上限,負載一直高就一直等。
- 誤報: E0f56fef80b3c 理由:`with` 區塊會關檔。
- **棧別題**:
  - Efd5da2dd1c6e(事件迴圈):不適用成立。
  - Ec13ee3166176(平行):`reviewer.py` 的執行緒池,各工作寫各自的檔,看不出問題。
  - E876b46d7022a(外呼):指令與問模型都有時限,成立。
  - Ef346573f6e5f、Eec3e726527a6(熱路徑、記憶體):不適用成立。
- 秘密掃描沒跑(證據包標 off)。考題裡的假金鑰是刻意埋的。

## 固定席筆記
這次只新增檔案,我看過 diff 統計與測試分檔。

| 節點 | 影響 |
|---|---|
| `測試執行器`、`test-quality-handbook`、`測試假綠形態`(含★INVARIANT★) | 不影響。新增一支測試分檔,它要求回傳碼 0、有 `ok t_`、沒有 `FAIL`,並核對每支自測都有人跑。 |
| `授權與歸屬`(兩條★INVARIANT★) | 不影響。沒動授權檔白名單與主程式,`governance/eval` 不在我所知的裝進消費專案範圍。 |
| `lumos-cli-read`、`canary-audit`、`bound-tests-gate`(各含★INVARIANT★)、`arch-alignment-lens` | 不影響。沒改 `scripts/lumos`、掛鉤或任何閘。 |
| 其餘只列名的節點 | 同一理由:這次沒改既有行為。我沒有逐篇打開。 |

派工詞沒附殘留段,這題不適用。

臨時目錄已刪。工作樹裡那個未追蹤的 `docs/.ledger/...jsonl` 不是我建的,我沒動。

**總結 max severity: major**
