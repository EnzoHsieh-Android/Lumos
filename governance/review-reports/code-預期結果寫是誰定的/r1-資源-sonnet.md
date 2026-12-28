severity: minor

在資源這一面沒有找到要擋下的問題。沒有新增需要收掉的子程序或執行緒；讀舊程式走的是既有的批次讀取，帶截止時間。以下 4 條都是大輸入下的耗時或膨脹。

## F1 兩個新正則遇到長空白、〈留給實作〉遇到超長清單項,耗時都是二次方

severity: minor
blocking: 否
依據: file: `scripts/lumos:23265`

引句:「if re.match(r"\s*[-*+]?\s*\[?Q\d", ln):」

引句:「s = re.sub(r"^(?:[\s>]|<!--)+|\s*-->\s*$", "", ln).replace("\uff5c", "|")」

引句:「cur["text"] += "\n" + ln.strip()」

- **輸入與路徑**：
  - 〈需求原話〉裡一行是一大串空白接一個字，走 `_es_quotes`。
  - 表外一行含 `|` 和一大串空白，走 `_es_rowish` → `_es_cells`。
  - 兩處都沒有先擋 `_SO_MAX_LINE`。
  - `_es_view` 也在 `_so_hard_limit` 之外，18 秒硬上限管不到。
- **實測**（N、2N、4N）：
  - `_es_quotes`，5k / 10k / 20k 空白：0.17 / 0.68 / 2.80 秒。同樣輸入 `_so_quote_section` 只要 1 毫秒。
  - `_es_cells`：0.05 / 0.18 / 0.73 秒。
  - `_es_left`，一個清單項帶 1萬 / 2萬 / 4萬行續行：0.18–0.37 / 0.89–0.94 / 3.9–4.1 秒。
- **結果**：規格閘和 `spec-origin` 變慢。要幾萬個字元的怪行才有感，正常手寫不會碰到。
- **最小修法**：
  - 兩個正則前先略過超過 `_SO_MAX_LINE` 的行，或把相鄰的 `\s*[-*+]?\s*` 改成有上限，比照既有的 `\s{1,8}`。
  - `_es_left` 先收進 list，最後再 `"\n".join`。

## F2 每一列、每一筆取代都把同一段原話重算一次

severity: minor
blocking: 否
依據: file: `scripts/lumos:23347`

引句:「cited = [_es_cited(qs["ok"].get(q)) for q, _p, _s in got["basis"] if q]」

引句:「both = {v for k, v in _so_atoms(new["text"], spoken=True) if k == "num"}」

- **輸入**：
  - 500 列都引同一筆很長的原話。
  - 100 到 200 筆舊原話都「被」同一筆 12KB 左右的新原話取代。
- **路徑**：每一列都重做 `_so_flat`、`json.dumps` 加雜湊，以及 `_so_only_consent`。`_so_only_consent` 先把整段 `translate().lower()`，之後才看長度是否超過 60。每筆取代也都把新原話重新切詞。
- **實測**：
  - 500 列、一筆原話：234KB 要 4.0 秒，436KB 要 7.4 秒。cProfile 顯示 4.5 秒裡有 2.2 秒在 `translate`。
  - `_es_replaced`：100 筆 1.4–1.7 秒，200 筆 3.0–3.2 秒。
  - 對照組：1000 列、短原話只要 0.12 秒。
- **結果**：只有原話很長又被大量引用時才慢，而且不受硬上限管。
- **最小修法**：
  - `_es_cited` 和「只是同意」的判定按 Q 編號快取。
  - `_so_atoms(new)` 按新那一筆快取。
  - `_so_only_consent` 先看長度再 translate。

## F3 治理帳那一筆的 `bad` 清單沒有裁長度

severity: minor
blocking: 否
依據: file: `scripts/lumos:23563`

引句:「rec = {"counts": dict(sorted(Counter(r["kind"] for r in src["rows"]).items())), "bad":」

- **輸入**：一份計劃有很多列寫法不對，然後跑 `spec-gate`。
- **路徑**：`_es_gate_ledger` 直接呼叫 `_gate_event`，沒有走 `_gate_event_fit`。
- **實測寫出的一行**：
  - 30 列：1623 位元組。
  - 100 列：4356 位元組。
  - 500 列：20356 位元組。
- **結果**：超過 repo 自己讓帳長得慢的 4096 位元組政策值。這是版控帳，每改一次計劃指紋就變，會再追加一筆。
- **最小修法**：改用 `_gate_event_fit(..., list_key="bad")`。指紋照舊用裁之前的 `rec` 算。

## F4 人說過的話超過一份的上限時,逐列看退化成一批一列

severity: minor
blocking: 否
依據: file: `scripts/lumos:23684`

引句:「if (rows or left) and used + len(t) > _SD_PART_MAX:」

- **輸入**：〈需求原話〉合計超過 12 萬字。實測 16 筆、各約 7.8 千字，材料開頭是 125711 字。
- **路徑**：`_er_material` 的 `used` 從 `len(head)` 起算，一開始就超過上限，每批只放得下第一列。
- **實測**（照同一段迴圈算）：`rows per batch 1`，200 列要跑 200 批，每批都重送 12.5 萬字。
- **結果**：不會出錯，但「請沒參與的 AI 逐列看」實際上做不完，也沒有提示原因。要這麼多原話的計劃很少見。
- **最小修法**：原話只附這一批的列引到的那幾筆；或開頭本身超過上限時，改成照列數另算預算，並印一句說明。

## 量過、沒問題的部分

- **列數放大**：250 / 500 / 1000 / 2000 / 4000 列依序是 0.03 / 0.06 / 0.12 / 0.23 / 0.49 秒，線性。
- **全部寫錯**（列數等於原話數）：250 / 500 / 1000 依序是 0.05 / 0.11 / 0.32 秒，略超線性但可接受。
- **治理帳查重**：讀本 repo 26MB 的帳一次約 0.4 秒。這是既有做法，只有 `spec-gate` 會多花這一次。
- **推送前**：這次新增的段落只碰 `_es_is_new` 和稱呼字串，不會走到 `_es_view`。
- **追加寫入**：`_er_append` 只讀回新寫的那一段，不會每筆重讀整本。

## 固定席筆記

派工詞尾端只寫「鏡頭計算超時」，所以改讀 `/private/tmp/who-decided-lens.txt`。以下只從資源鏡頭判斷，各節點的綁定測試我沒有跑。

- **`lumos-cli-read`（search 排除 superseded）**：這一包沒動 search，不影響。
- **`guard-kill`（回傳碼順序與 JSON 純淨）**：沒動 guard kill，不影響。
- **`design-loop`（處置閘第五步）**：這一包在規格閘只多印、多記帳，沒改處置閘，不影響。
- **`bound-tests-gate`（代碼審跑合約測試）**：沒動那條路，不影響。
- **`pitfalls-code-loop`、`測試執行器`**：沒動分級和執行器，不影響。
- **`測試假綠形態`（還原翻紅釘要有前置斷言）**：這是測試寫法的合約，我這一包沒有測試檔，無法判。
- **`lumos-cli-lifecycle`（re-inject 不動區塊外內容）**：沒動 re-inject，不影響。
- **只列名的其他節點**：沒有逐篇讀。
- **殘留問答**：`580051e80..5038c27a2` 對 `governance/residual-index.json` 和 `docs/.governance-log.jsonl` 沒有任何改動。所以沒有新增殘留，也就沒有換編號重問的問題。

實驗只用了自己的臨時目錄，做完已刪。

總結：最嚴重等級 minor，blocking 共 0 條。
