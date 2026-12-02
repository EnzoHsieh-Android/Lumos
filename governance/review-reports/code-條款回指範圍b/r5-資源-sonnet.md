severity: minor

這輪資源面沒有 blocking 的發現,有一條 minor。

量測環境:python3.14,三版 `scripts/lumos` 各自 `git archive` 到臨時目錄,以 importlib 載入後計時。三版是主線舊版 `old`=a6074273a、上一輪 `c83`=c83e9f265、本輪 `new`=a03f0bf18。腳本在 `/tmp/lumos-seat-work/code-條款回指範圍b/資源-sonnet-r5/` 下,收尾已刪,下面列的是指令與數字。

## R1 路一 `_choice_scope_route1` 的 `have` 集合在條款迴圈裡每次重建
severity: minor
blocking: 否
file: `scripts/lumos:82313`(`_choice_scope_route1`)
引句:「have = {it["no"] for it in ctx.scope_items(plan)}   # 只列範圍裡存在的項([scope:999] 指到沒有的項不列;代碼審 r4 E2)」

- **成因**:這行放在 `for c in (r.get("reach_clauses") or [])` 迴圈裡。`ctx.scope_items(plan)` 有快取,但每經過一條條款就重建一次 `have` 集合,成本是 K(經過的條款數)乘以範圍項數。把它搬到迴圈外只要一行。
- **量測**:合成計劃有 999 個範圍項和 20000 條條款,對 `_choice_scope_route1` 計時。範圍項最多 999 項,因為 `_SCOPE_ITEM_RE` 只認 1 到 3 位編號。
  - K=5:c83 0.00ms,new 0.13ms
  - K=100:c83 0.42ms,new 2.94ms
  - K=1000:c83 20.2ms,new 45.2ms
  - K=20000:c83 397ms,new 897ms
  - 1000 個存活各經過 100 條條款:c83 0.41s,new 2.94s
- **實際規模**:範圍項 10 到 30 項、條款 30 到 200 條時是 0.03 到 0.4ms,可忽略。
- **為何只評 minor**:最壞情況也是亞秒級,而且 `choice-points` 的存活數在實驗專案約 75 個。所以不構成失敗場景,只是白付的成本。

## 以下是沒有退步的實測

- **`INV_TAG_RE` 逐字不變**:三版 `.pattern` 字串完全相等,`_INV_TAG_KEYS` 共用沒有改動任何字元。
  - 10.7MB 輸入(2 萬行,每行 5 個標記)的 `sub`:old 0.0379s、c83 0.0378s、new 0.0375s。
  - 453 份真實計劃(5.6MB)整批 `sub`:三版都是 0.0042s。
- **既有的二次方行為**:`\[test:\s*[^\]]+` 遇到「`[test:` 後面接一大串空白又沒有 `]`」會變慢(5000 個空白約 0.07s),三版相同。這是既有行為,不是這輪帶進來的。
- **`clause_bindings`(條款綁定,`_clause_rows_noindex` 底層)**:
  - 無標記計劃(1000 個範圍項、5000 條條款):old 0.145s、c83 0.157s、new 0.158s。
  - 無標記計劃(5000 個範圍項、20000 條條款):old 0.632s、c83 0.647s、new 0.648s。
  - 條款都帶 `[scope:]` 的計劃(5000 個範圍項、20000 條條款):0.638s、0.919s、0.921s。多出的是讀標記本身的成本,c83 就已存在,線性。
  - 453 份真實計劃整批:old 0.634s、c83 0.635s、new 0.634s。
- **`_spec_trace_scope`(範圍欄,反向對照表)**:
  - 999 個範圍項、100000 條條款:c83 12.79s,new 4.86s。
  - 999 個範圍項、20000 條條款:c83 2.17s,new 0.97s。
  - 兩版都跟條款數成線性,new 約快 2.2 到 2.6 倍,r4 R1 的修補有效。
  - 峰值記憶體:20000 條條款(1.14MB 輸入)兩版都是 27.9MB。
  - 453 份計劃整批:c83 0.840s,new 0.833s。
- **範圍項大輸入**:
  - 單一範圍項行有 10 萬個 `[noclause:…]`:c83 0.559s,new 0.499s。
  - 單一範圍項行有 10 萬段反引號加標記:c83 1.06s,new 0.97s。
  - 單行有 10 萬個沒收尾的 `[noclause:`:c83 0.158s,new 0.139s。
  - 單行有 10 萬個 `[scope`:c83 0.078s,new 0.069s。
  - 999 個範圍項、每行 2000 個 `[x]`(共 8MB):c83 0.787s,new 0.659s。
  - 這幾組沒有任何一個變慢。
- **`lumos spec-trace Projects/條款回指範圍_計劃`(整段命令,26 條條款)**:
  - 耗時:old 1.42s、c83 1.41s、new 1.45s。
  - 最大駐留記憶體:old 491MB、c83 492MB、new 495MB,差異在雜訊內。
- **`lumos spec-gate` 整段**:old 這一輪跑了 105s、駐留 1.76GB,時間主要花在跑紅綠測試,量不出範圍檢查那部分。c83、new 沒量完,我中途停掉了,所以沒有三版的 spec-gate 整段對照數字。
- **路二(`_choice_scope_route2`)**:本輪沒改動,`ctx.scope_items` 有快取,每份計劃只解析一次。
- **選擇點 `_choice_plan_view` 建視圖**:20000 條條款的計劃,old 0.702s,c83 與 new 約 1.08s;多出的 0.38s 是 c83 就有的 `scope` 欄與標記剝除,線性,本輪沒再增加。

最嚴重 severity:minor;blocking 共 0 條
