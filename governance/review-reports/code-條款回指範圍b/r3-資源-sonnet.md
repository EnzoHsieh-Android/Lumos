severity: minor

派工詞提到的鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/f1b35f56….json.warming` 不存在，沒有鎖可處理，我照派工詞審查。

量測做在三份臨時 clone 上（主線舊版 a6074273a、上一輪 a253b25e2、本輪 d74fc0b63），用 `python3.14`，量完已刪。腳本與數字如下。

## 量測結論（先講沒問題的）
1. **用 repo 現有計劃跑，沒變慢。** 指令是 `/usr/bin/time -l python3.14 scripts/lumos spec-gate --no-run Projects/<計劃>` 和 `spec-trace`。時間與記憶體三版幾乎相同，差在雜訊內。

| 計劃與指令 | a6074273a | a253b25e2 | d74fc0b63 |
|---|---|---|---|
| 公開精簡版（93 條）spec-gate | 1.96 至 2.22s、約 464MB | 2.02 至 2.19s、約 463MB | 2.05 至 2.16s、約 466MB |
| 安全主張驗收閘（69 條）spec-gate | 2.39 至 2.40s、約 540MB | 2.45 至 2.48s、約 540MB | 2.45 至 2.50s、約 540MB |
| 公開精簡版 spec-trace | 1.23s、約 414MB | 1.25s、約 415MB | 1.24s、約 415MB |

   在 d74fc0b63 上跑 `條款回指範圍_計劃` 本身：spec-gate 1.02s、spec-trace 1.47s，跟上一輪（1.00s、1.51s）一樣。
2. **沒寫新標記的計劃，成本不變。** 腳本 bench6.py，3 萬條條款、不含 scope 字樣，`clause_bindings` 三版都是 0.94 至 0.96s。`_scope_mark_spans` 一開頭就判斷整行有沒有 "scope" 或 "noclause"，沒有就直接回空。
3. **有 `[scope:N]` 的條款多約 37%，仍是線性。** 3 萬條帶標記條款，`clause_bindings` 從 0.95s 升到 1.30s（上一輪 1.07s）。`_clause_body_of` 三萬次從 0.09s 升到 0.22s。
   - 4 萬條時 `clause_bindings` 為 5.6s（a6074273a）、6.5s（a253b25e2）、8.9s（d74fc0b63）。
   - 記憶體峰值（tracemalloc）33MB、39MB、46MB，線性。
   - 這個倍率來自一行最多呼叫 4 次 `_scope_mark_spans`，每次各算一次 `_inline_hidden`。這是常數倍，不是複雜度問題。
4. **`_scope_cover` 與提醒函式是線性。** bench2.py 把條款數 n 從 2000、4000、8000 倍增到 16000，時間也大約倍增。
   - 條款加範圍項：a253b25e2 為 0.58 / 1.15 / 2.44 / 5.31s，d74fc0b63 為 0.81 / 1.58 / 3.39 / 7.20s。
   - 大量變體與錯位標記：d74fc0b63 為 0.36 / 0.74 / 1.48 / 3.06s。
   - 峰值記憶體：條款加範圍項 35.5MB（n=16000，兩版相同），變體與錯位 26.3MB。
5. **長行處理沒有新的二次方。**
   - 八萬字元的反引號重複、奇數反引號、`[scope:1]` 重複、`[scope:1 ` 不收尾、`scope ` 重複，都在 0.03s 以內。
   - `_scope_shown_fn` 用 bisect，疑似變體判斷不退化。
6. **選擇點確實少建一份讀端現場。**
   - 讀程式比對：a253b25e2 的 `_choice_scope_fill(rr, guard, blobs, …)` 自己再呼叫一次 `_choice_layer_ctx_here`（約 82256 行），另開一份 `_views` 快取。d74fc0b63 改用 `sc["ctx"]`，沒有第二份。
   - 建構本身幾乎不花時間：`_choice_layer_tidx` 約 0.000s，`ctx` 是惰性的。
   - 實際省下的是計劃視圖重算。bench5.py 對全部 389 份計劃各建一次 `_choice_plan_view`，總共約 16.3 至 16.6s，單份最慢 1.26s。上限是省掉整份第二輪；實際省多少看提示路一碰到幾份計劃。
   - 我造不出有存活行的 `choice-points` 現場，所以這條是讀程式加分段計時推出來的。`choice-points --diff a6074273a..a253b25e2` 只得到「改到的行 0」，兩版都是 1.7 至 1.8s。
   - `_choice_scope_fill` 的 `ctx is None or not guard` 提早回空，`_choice_seg_fill` 的 `nsha` 空時沒設 `sc["ctx"]`，這兩處行為一致，沒有回歸。

## R1 帶 `[scope:]` 的定義行再多兩輪二次方掃描
severity: minor
blocking: 否
file: `scripts/lumos:14001`（`_scope_marks_read`，由 `clause_bindings` 在 16227 附近每條定義行呼叫）

具體場景：定義行只要有一個合格 `[scope:1]`，再加上不收尾的 `[audit: ` 或 `[manual: ` 重複，就會多跑兩輪 `[^\]]` 掃描，每輪都是二次方。
- 這兩輪是 `INV_TAG_RE.finditer(line)` 和 `re.finditer(r"\[manual[:：][^\]]*\]", line)`，只有在 `marks` 非空時才跑。
- 重現用 bench7.py，行是 `- [S1] 當 甲 應 回應 [scope:1] ` 後接 `[audit: ` 重複，用 `clause_bindings` 量：

| 行長 | a6074273a（有標記） | d74fc0b63（無標記） | d74fc0b63（有標記） |
|---|---|---|---|
| 20000 | 0.001s | 0.001s | 0.268s |
| 40000 | 0.001s | 0.001s | 1.068s |
| 80000 | 0.002s | 0.002s | 4.247s |

- 長度翻倍、時間約四倍，是二次方。
- 另一個實驗（bench.py）把 `[manual: ` 重複 8 萬字元、帶 `[scope:1]`：a6074273a 為 3.8s，d74fc0b63 為 7.9s，約兩倍。這條 `[manual:` 本來就是二次方，這輪只是多疊一份。
- 不放大的原因：同一行走 `_clause_body_of` 原本就有同樣的二次方。8 萬字元的 `[test:` 或 `[audit:` 在 a6074273a 已是 0.9 至 1.0s（4 萬字元）。所以規格閘整體沒有因此變成新量級，只是 `clause_bindings` 這一步原本讀不到的 `[audit:` 形狀現在也慢了。
- 要成立得有 4 萬字元以上的單行，單人自用工具、輸入由 AI 寫，所以只標 minor。要修的話，`fields` 用已知的看得見標記括號位置去判，或限制單行掃描長度，不要對整行重掃。

引句:「fields = [mm.span() for mm in INV_TAG_RE.finditer(line)] + [mm.span() for mm in re.finditer(r"\[manual[:：][^\]]*\]", line)]」（r3-A.patch 第 313 行）

最嚴重 severity:minor;blocking 共 0 條
