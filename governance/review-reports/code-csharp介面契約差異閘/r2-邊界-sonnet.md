severity: minor

我審了修補差異和相關邊界輸入。三處修補在這一輪都沒找到會做出錯行為的問題。我另外找到一個沒修好的原有誤判。要翻紅的最小重現都用 `scripts/lumos` 裡 `_cd_is_oas3` 的原始碼直接呼叫。我沒跑端到端的 `lumos contract-diff`,也沒做變異翻紅。

### E1 合法的 YAML 帶 `...` 結束標記、`%YAML` 指示行,或字串含 U+2028 時,會被誤判成不是 OpenAPI 3
severity: minor
blocking: 否
引句:「if any(i != first and (ln.startswith("---") or ln.startswith("...")) for i, ln in enumerate(lines)):」
- **輸入與結果**:`_cd_is_oas3` 先用 `text.splitlines()` 切行,再把第一個實質行以外、以 `---` 或 `...` 開頭的行一律當成多文件。以下輸入都回傳 `_CD_NOT_OAS3`:
  - `b'openapi: 3.0.0\ninfo: {}\n...\n'`,文件尾端帶 YAML 的結束標記 `...`。
  - `b'%YAML 1.2\n---\nopenapi: 3.0.0\n'`,`%YAML` 指示行排在第一個實質行,`---` 就成了第二個實質行。
  - `openapi: 3.0.0` 加上 `description: "a<U+2028>--- b"`,`splitlines` 在 U+2028 切行,後半段變成以 `---` 開頭的行。
- **後果**:被推的 OpenAPI 3 文件是合法的,卻被算成「沒比到」並擋推送。
- **歸因**:有證據的原有漏查。`splitlines` 與這個 `any(...)` 判斷在修前提交 `c9df9460c` 已經一樣,3 個輸入在修前版本也是同樣結果。
- **嚴重性理由**:這三種寫法在實務上都很少見,出路是單次略過。

### 逐項核對結果

**一、原問題的修復效果**
- **Tab 註解**:`re.search(r"[ \t]#", val)` 的行為如下。
  - `openapi: 3.0.0\t# c`、`openapi: "3.0.0"\t#c`、`openapi:\t3.0.0`、`openapi: 3.0.0 \t \t#c` 都判成 OpenAPI 3。
  - `"3.0.0"#x` 維持判成不是 OpenAPI 3。
  - `3.0.0#x` 維持判成是 OpenAPI 3。
  - CRLF、BOM 開頭、單獨的 CR 行尾、`---` 開頭的單文件、`openapi: 3.1.0` 都正常判成是 OpenAPI 3。
  - 空檔、`{}`、Swagger 2.0、`openapi: 30`、`openapi: >` 的折疊值都判成不是 OpenAPI 3。
  - UTF-16 編碼回報「不是 UTF-8 編碼」。
- **升級推送的原因句**:`_cd_oas3_why` 的邏輯等價於修前的 `wb or wt`。兩版都不是時用基準版的句子,只有基準版不是且被推版是時才換新句子。`push` 是 `ctx.update(..., push=push)` 補進去的,測試呼叫端沒給 `push` 時 `ctx.get("push")` 取到 None,走手動 `--diff` 的句子。
- **記憶體上限**:第 1 輪的原問題是記憶體上限沒有測試守著,所以這一輪沒有對應的程式修補。我只確認守它的測試通過。
- **測試結果**:我帶 oasdiff 的 PATH 跑了 4 組,全部通過:
  - `-k contract_diff_yaml_tab`:4 案例通過。
  - `-k contract_diff_upgrade_push`:8 案例通過。
  - `-k contract_diff_tool_memory`:6 案例通過。
  - `-k contract_diff_registered`:5 案例通過。

**二、修補處的正常、錯誤與相鄰呼叫路徑**
- 被推版不是 OpenAPI 3、兩版都不是、手動 `--diff` 起點不是,這幾條路徑的原因句都保留原樣或各有對照案例,測試也有覆蓋。
- 有一處措辭風險。升級推送的原因句說「合進主線之後下一次推送就比得到」。但在合併之前,同一分支後續的每次推送,分岔點基準版都仍是 Swagger,所以每次都要重新略過。這是措辭精度問題,不改變行為,我不另列一條。

**三、同一案例在修前與修後的結果**
- 修前版本用的是 `find(" #")`,所以 Tab 註解在修前會被判成不是 OpenAPI 3,修後判成是。
- E1 的 3 個輸入在修前與修後都是不是 OpenAPI 3,修補沒有改變它們。

### 未驗範圍
- 我沒有用真的 oasdiff 端到端跑以下輸入:剛好 2 MiB 與多一個位元組的文件、符號連結、子模組、外部參照 `$ref`、設定檔鍵的型別錯。這些不在這次的修補差異內。
- 我也沒測放行指紋大小寫與空白,以及 oasdiff 輸出欄位缺漏的情況。
- 我沒做「拿掉 `re.search`、拿掉 `push=push`」的變異翻紅,所以新測試對這兩種改壞是否真的翻紅沒有驗證。
- 對 `_cd_is_oas3` 我只做單函式層級的輸入探測。

最高等級:minor
