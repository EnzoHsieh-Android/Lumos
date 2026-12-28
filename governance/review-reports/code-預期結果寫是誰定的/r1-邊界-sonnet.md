severity: major

## F1 兩列 AI 定或待問只差空格時，`spec-origin` 直接當掉
severity: major
blocking: 是
依據: file: `scripts/lumos:23352`

引句:「now = {r["id"]: r for r in rows if r["kind"] in ("ai", "ask")}」

**輸入**：新計劃的預期值表有兩列，只有輸入欄的空格不同。

```
| S1 | 第一頁 | 列出 50 筆 | AI 定:沒選「分頁」,因為這樣比較快 |
| S1 | 第 一頁 | 列出 50 筆 | AI 定:沒選「分頁」,因為這樣比較快 |
```

**走到哪裡**
- `_es_view` 用原樣四格 `tuple(c)` 判斷是不是同一列，所以這兩列不合併。
- 編號 `id` 和 `rid` 卻是用去掉空白後的文字算的，所以兩列同一個編號。
- `now` 是以編號當鍵的字典，只留下後一列，前一列拿不到 `said` 這個欄位。
- `_es_queue`（`scripts/lumos:23475`）讀 `r["said"]` 時丟出 `KeyError`。`_es_print_lists` 也讀同一個欄位。

**結果**
- `spec-origin` 噴出 traceback，回傳碼 1。平常報告、`--answer`、`--decisions rows`、`--reply` 都要先經過 `_so_report`，所以都走不下去。
- `spec-gate` 只印「細節出處: 算不出來(KeyError: 'said');來源欄這次沒讀成」，整段點名與記帳都沒了。

**同一個根因的第二個症狀**：兩列是引原話的列時不會當掉，但 `--decisions rows` 的材料會出現兩個相同的 `r-` 編號。看的 AI 照「每一列都要有一筆」交兩筆，整份會被拒收。直接呼叫 `_er_check` 得到 `(None, 'r-de0145c0 交了 2 次')`。兩條條款的原句完全相同、四格內容也相同時，一樣會撞編號。

**重現**（在 repo 根目錄跑，唯讀）：

```
PYTHONDONTWRITEBYTECODE=1 python3.14 - <<'EOF'
import importlib.util, importlib.machinery
ld=importlib.machinery.SourceFileLoader("lm","scripts/lumos"); m=importlib.util.module_from_spec(importlib.util.spec_from_loader("lm",ld)); ld.exec_module(m)
r="| S1 | {} | 列出 50 筆 | AI 定:沒選「分頁」,因為這樣比較快 |\n"
t="# P\n\n## 驗收條款\n\n- [S1] 當甲時,系統應乙。 [manual:看]\n\n## 預期值表\n\n| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n"+r.format("第一頁")+r.format("第 一頁")
v=m._es_view(t,lambda p:(None,"unread","x"))
print([(x["lines"],x["id"],"said" in x) for x in v["rows"]])
m._es_queue(v,[],[])
EOF
```

```
[([11], 't-f57abe21', False), ([12], 't-f57abe21', True)]
  File "scripts/lumos", line 23475, in _es_queue
KeyError: 'said'
```

**最小修法**：合併列的鍵改用算編號的同一份 `base`（去空白後的值），這樣撞編號的列一定併成一筆。補一支「兩列只差空格」的測試。

## F2 用頓號或逗號接兩筆原話，被說成引句不在原文裡
severity: minor
blocking: 否
依據: file: `scripts/lumos:20740`

引句:「items = _so_basis_parse(cell)」

**輸入**：Q1 原文是「每頁 50 筆」，Q2 原文是「超過要分頁顯示」，來源格寫 `Q1「每頁 50 筆」、Q2「分頁顯示」`。

**結果**：判成寫法不對，原因是「引句不在 Q1 的原文裡」。實際上兩句引句都在。原因是只有分號算分隔，整段 `每頁 50 筆」、Q2「分頁顯示` 被當成 Q1 的一句引句。

用 `，`、`,`、空格、`+`、`和`、`及` 接，結果都一樣。這些都是很自然的中文寫法，照錯誤訊息去翻 Q1 會找不到問題在哪。

相關的一小項：格尾多一個 `。`、`.` 或 `;`（例如 `Q1「每頁 50 筆」。`）會得到泛用的「看不懂」，沒講是尾端標點的問題。

**最小修法**：引句裡出現 `」` 加任意分隔字再接 `Q<n>「` 時，原因改講「兩筆之間要用分號」。格尾標點另講一句，或直接容許。

## F3 計劃的改法表寫上限 4000 字，實際單格超過 2000 字就不讀
severity: minor
blocking: 否
依據: file: `scripts/lumos:16966`

引句:「| 超過 4000 字 | 拆成兩列 |」

**輸入**：待問列的輸入格放 2001 個字，整行遠低於 4000。

**結果**：這一列進了沒讀進去的清單，原因是「太長了 → 拆成兩列」。程式的判斷是整行超過 4000，或任一格超過 `_EXPECTED_MAX_CELL = 2000`。照計劃的表會以為 3000 字的格子沒問題。行為本身有點名，只是文件沒寫到單格上限。

**最小修法**：改法表改成「一行超過 4000 字，或一格超過 2000 字」。

## 試過而沒有發現問題的輸入

**讀表**（直接呼叫 `_es_view`）

| 輸入 | 結果 |
|---|---|
| 正常、CRLF、BOM、行尾空白、跳脫直線 | 正常讀入 |
| 全形直線列、空行後的列、註解裡、圍欄裡、行首沒直線、清單項開頭、三級標題之後 | 都有點名 |
| 編號寫成 `Ｓ2`、`[S2]`，或在別節寫 `**S2**` | 都有點名 |
| 分隔列只有兩個減號 | 有點名 |
| 節名寫成「預期值表(草稿)」或三級標題 | 有點名 |
| 別節的三格或五格列、節裡只有一條直線的散文行 | 不點名；前者是設計明講的範圍 |

**來源格**
- 引句裡含引號、反引號或跳脫直線，都能正確比對。
- 半形與全形分號、全形冒號與逗號、AI 定後面加句號，都能正確讀。
- `AI定:…,因為快`（理由不足 4 字）會被點名。
- 只引同意的話（「全部照建議」）會被點名。
- `Q3「好」` 因整格不到 4 個實字，走沒讀進去那一路，有點名。

**同意字表**（`_so_only_consent`）
- 「好」「全部照建議。」「可以啊」判為同意；「不可以」「好 100」「可以嗎」「照建議開卡」「全部照建議。把條款寫完」判為不是。
- 60 字判為同意，61 字不是。
- 「照舊」「都可以」「好,照建議做,謝謝」判為不是同意，會照標「引句存在」，再交給逐列看。這是設計已接受的限制。

**收件**（`_er_check`、`_er_reply_bad`）
- `other` 600 字收、601 字拒；3 字拒、4 字收。
- 空物件、`rows` 為 null、id 是物件、verdict 是陣列、壞掉的代理字元、多餘的鍵，都整份拒收並講原因。
- 回應缺 Q 編號、用『』、引句片段不足 4 字、引號外理由不足，都拒收。

**留給實作**：`1、`、`・`、`（1）`、沒縮排的接續行都會列為「沒被看」，不會安靜消失。

**效能**：1000 列加 500 筆原話約 0.13 秒。

## 固定席筆記（`/private/tmp/who-decided-lens.txt`）

我這一包只改 `scripts/lumos`。以下沒有逐支跑合約綁定的測試，判斷是照 diff 範圍讀出來的。

- **`lumos-cli-read`**（search 排除 superseded）：不影響。這一包沒動 search。
- **`guard-kill`**（回傳碼順序與 `--json` 純度）：不影響。沒動 guard kill。
- **`design-loop`**（處置閘第五步）：不影響。改的是出處欄的文字與狀態，沒動處置閘的判定。
- **`pitfalls-code-loop`**（風險筆記，沒列合約行）：沒看到相關改動。
- **`測試執行器`、`測試假綠形態`**：牽涉測試檔，不在我這一包，沒審。
- **`bound-tests-gate`**：不影響。沒動 `code-loop check`。
- **`lumos-cli-lifecycle`**（re-inject 保留 sentinel 外內容）：不影響。沒動注入。
- **只列名的節點**：超出上限，沒讀。
- **殘留問答**：鏡頭說殘留清單算不出來。我查了這個範圍裡 `docs/.governance-log.jsonl` 與 `governance/residual-index.json` 的差異，`residual-ask` 出現 0 次。所以沒看到換編號或改字重問的殘留，也就沒有第二代理要比對。

## 清理

我的臨時目錄 `/tmp/lumos-seat-work/code-預期結果寫是誰定的/邊界-sonnet` 已刪。

另有一個我跑單支測試失敗後、執行器留下的現場沒有刪，因為派工詞只准我刪自己那一層：`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-cq3p33hm`，請編排者處理。那次失敗就是 F1 的 `KeyError: 'said'`。

總結：最嚴重等級 major，blocking 共 1 條（F1），另有 2 條 minor。
