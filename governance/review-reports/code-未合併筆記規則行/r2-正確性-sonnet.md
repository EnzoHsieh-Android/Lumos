severity: minor

# 第 2 輪正確性審查:code-未合併筆記規則行

結論:兩條 minor,沒有 major 或 blocker。上一輪的四處修補都有行為證據,但其中「出處提示的比對」收得太緊,造成一個回歸。

## F1 出處提示的比對收緊後,最常見的幾種寫法不再提示

severity: minor
blocking: 否

引句:「_PLAN_SRC_SELF_RE = re.compile(r"(?:本篇|見上|見下|同上)(?=\W|$|第|某)")」

佐證 file: `scripts/lumos:15942`

依據: repro: `python3.14 -B e2e.py <修前或修後的 scripts 複本>`(用測試檔的 `_psrc_repo`、`_psrc_text`、`_psrc_gate` 逐一把下列出處寫進計劃,跑規格閘,看輸出有沒有「只指到本篇別處」)

```
== 修前 f0eff2c1
本篇的〈實測盤點〉 hint True
見上面〈驗證〉     hint True
見上一節          hint True
見下表            hint True
見上〈驗證〉       hint True
== 修後 f74a1417
本篇的〈實測盤點〉 hint False
見上面〈驗證〉     hint False
見上一節          hint False
見下表            hint False
見上〈驗證〉       hint True
```

歸因:有證據的修復回歸。兩版命令同上。修前版本是用 `git show f0eff2c1:scripts/lumos` 存到自己的臨時目錄後跑的。

- **原因**:中文字在 `\W` 之下算詞字元,所以關鍵詞後面接「的、面、表、節、一、方、實」都比不到。
- **其他同樣比不到的寫法**:「本篇實測盤點一節」「見上節」「見下方〈驗收〉」「同上一列」「本篇上面的量測」。
- **影響**:擋不擋的判定不變,只是這些作者看不到「該怎麼寫」的那句,而這正是這個改動要解決的事。
- **實際語料**:本 repo 計劃的出處格有 35 格含這幾個關鍵詞,修後少提示 1 格。
- **測試抓不到**:`t_spec_gate_sources_self_reference_hint` 的正例只有後面接 `〈`、`第` 或結尾的寫法。
- **建議**:改成排除已知的誤中詞(如「上限」「上游」「篇幅」),不要列舉能接什麼。或在現有清單補上「的、面、表、節、方、一」,並各補一個正例。

## F2 同一類框線問題,代碼審鏡頭的外部事實行還是整行無聲消失

severity: minor
blocking: 否

引句:「return _kill_esc(ln, extra_chars="─") if "─────" in _frame_rule_view(ln) else ln」

佐證 file: `scripts/lumos:92509`

依據: repro: `python3.14 -B ext.py`(對基準、修前、修後三版呼叫 `_lens_render_body(out, body, None, {"codes": set()})`,再過 `_frame_injected`;body 有一行 `FACT:分隔 ───── 回 429 就停 [來源:外部] [confirmed:2026-10-01]`)

```
lumos_base  [外部事實標頭, 'FACT:分隔 ───── 回 429 就停 …'] | 框後含 429: False
lumos_pre   同上 | 框後含 429: False
lumos_post  同上 | 框後含 429: False
```

歸因:有證據的原有漏查。三版結果相同,不是這次弄壞的。

- **現象**:修補只替合約行做跳脫。同一支 `_lens_render_body` 接著印的外部事實行沒過 `_lens_row_frame_safe`。
- **結果**:審查席只看到「外部事實」標頭,底下是空的,也沒有任何省略提示。
- **影響範圍**:只有代碼審鏡頭;外部事實行不是合約,所以列 minor。
- **建議**:`_lens_ext_fact_rows` 的每一行也過同一支函式。

## 修補效果與相鄰路徑

**測試子集(修後,全綠)**

| 關鍵字 | 通過 | 失敗 |
|---|---|---|
| `dispatch_lens` | 638 | 0 |
| `lens_contract` | 9 | 0 |
| `spec_gate_sources` | 71 | 0 |
| `psrc` | 250 | 0 |

另外試了 `lens_render`,沒有任何測試名符合,等於沒跑。

**改壞實驗**:在複本上逐一改壞四處,對應的測試都轉紅。

| 改壞的地方 | 抓到的測試 |
|---|---|
| 拿掉框線跳脫 | S6 那條框線斷言 |
| 「算到一半」不併入 `tr_only` | S2 的開頭提示與 `scan_truncated` |
| `_lens_spec_only_lines` 固定回報沒有算到一半 | S2 兩條 |
| 比對改回修前寫法 | 出處提示的 4 條反例 |

**其他走過的案例**
- 兩篇內容相同(同一個內容編號):兩篇都正確附上。
- 第一條合約行是 200 個不可見字元:顯示「另有 2 條沒顯示」,後面的短規則也一起不印。這是既有的「放不下就停」做法,而且有講明。
- `_spec_commit_present` 改回傳內容編號:各使用處只看真假值,落點分類的「在提交裡/找不到」判斷不受影響。
- 合約行渲染的兩種呼叫端(設計審、代碼審):`dispatch_lens` 子集全綠,快取版號已升到 7。
- 設計審的工作樹寫法:`cidx` 是 `None`,`only_nodes` 為空,`_lens_spec_only_lines` 直接回空。

## 圖譜鏡頭

LUMOS-EVIDENCE 行:證據包沒附上。角色卡:尾端沒附,略過。

| 節點 | 判定與理由 |
|---|---|
| lumos-cli-read | 不影響。沒有動 search 的濾除邏輯。 |
| pitfalls-code-loop | 不影響。風險分級與留痕邏輯沒改。 |
| guard-kill | 不影響。沒有動回傳碼優先序或 `--json` 輸出。 |
| design-loop | 不影響。沒有動處置閘;改的是派工附加段的內容。 |
| bound-tests-gate | 不影響。合約行的抽取函式 `_contract_key_matches` 沒改,綁定測試照舊抽得到。 |
| lumos-cli-lifecycle | 不影響。沒有碰 re-inject 的標記段。 |
| 測試假綠形態 | 不違反。上面四個改壞實驗都轉紅,新斷言確實走到被測分支。 |
| loop-convergence-recording | 不影響。記帳路徑沒改。 |

只列名的那些節點沒有逐篇打開;這次的程式改動只在鏡頭渲染與規格閘的提示字串。

**新增殘留**:機器段寫算不出來,我自己翻了。`governance/residual-index.json` 在這個範圍沒有差異,治理帳新增列裡沒有任何含 residual 的內容。所以沒有新殘留問答,換編號、改字重問、第二代理是否另一個代理這幾題都沒有對象。

## 收尾

- 被審 repo 沒有改動,跑測試前後的 `git status` 相同。
- 紅燈現場是上面四個改壞實驗刻意造成的,原本在 `/tmp/lumos-seat-work/code-未合併筆記規則行/正確性-sonnet/` 底下的 `m_noframesafe`、`m_notr_only`、`m_nocut`、`m_oldre`(各自的 `t/gctl-run-*`)。它們已隨我照指令刪除整個席位目錄而一併刪掉,結果已記在上表。

最高等級:minor
