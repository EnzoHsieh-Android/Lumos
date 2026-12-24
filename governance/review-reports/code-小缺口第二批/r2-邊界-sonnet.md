severity: major

## F1 — git 在錯誤輸出印任何警告時,風險高的新測試標成既有行為不再被擋

severity: major
blocking: 是
引句:「if g.returncode == 1 and g.stderr.strip():   # 檔案內容讀不到時 git grep 照樣回 1」
依據: repro: 臨時 repo 放一行 `.gitattributes` 內容 `!foo text`,計劃標 `[test:t_late] [keeps]`,提交計劃後才加 `t_late`,跑 `lumos spec-gate Projects/甲_計劃 --no-run`

```
$ git grep -q -w -e t_new HEAD -- ; echo rc=$?
warning: Negative patterns are ignored in git attributes
Use '\!' for literal leading exclamation.
rc=1
修前 d3a13d12: rc 1  [spec-gate] 既有行為: ✗ — …測試在計劃建立前的提交樹裡不存在:S1 t_late
修後 5efcdc6b: rc 0  [spec-gate] 既有行為: 這幾條沒驗——測試在子模組或別的 repo,或 git 讀不到舊版本的內容…:S1 t_late
```

file: `scripts/lumos:16833`

- **原因**:修補把「回傳 1,而且錯誤輸出非空」一律當成沒查成。git 查無結果時本來就回 1,任何無關的警告都會落進這條。
- **後果**:只要 repo 有這類設定,這道閘對每一條新測試都只印「沒驗」並放行,違反 S3。印出的原因(子模組、別的 repo、讀不到舊內容)也不是真的。
- **觸發面**:我只實測了上面這一種警告,一般 repo 不常見。
- **建議方向**:只在錯誤輸出有 `error:` 或 `fatal:` 開頭的行時才算沒查成。改之前要實測讀不到檔案內容時 git 印的是哪一種,我沒有印出那行確認。並補一條「有警告的 repo 照樣擋」的案例。
- **歸因**:有證據的修復回歸(上面兩版對照)。

## F2 — 平台根是 repo 內另一個獨立的 git repo(不是子模組)時,早就有的測試仍被擋並叫人拿掉標記

severity: major
blocking: 是
引句:「if not Path(root).resolve().is_relative_to(Path(rr).resolve()):」
依據: repro: 主 repo 的 `.gitignore` 寫 `lib/`,`lib/` 自己 `git init` 並先提交含 `def t_old()` 的測試檔,設定平台 `lib` 的 root 為 `lib`;之後才提交主 repo 的計劃(條款 `[test:lib:t_old] [keeps]`),跑 `lumos spec-gate Projects/甲_計劃 --no-run`

```
修前 d3a13d12: rc 1
修後 5efcdc6b: rc 1
[spec-gate] 既有行為: ✗ — 這幾條標了 [keeps] 但測試在計劃建立前的提交樹裡不存在:S1 t_old。keeps 只給早就有的測試;改法:把 [keeps] 拿掉、在預期值表補一列——…
```

file: `scripts/lumos:16872`

- **原因**:「在別處」只認兩種情況,平台根在 repo 目錄外,或跟子模組有關。巢狀的獨立 clone 路徑在 repo 內,HEAD 樹裡又沒有 gitlink(子模組在提交樹裡的那筆記錄),所以判成「確定不存在」。
- **後果**:S4 寫「測試在別的 repo 時照舊往下走」。照擋下訊息去做,會把正確的標記拿掉,還要補預期值並重簽。
- **歸因**:有證據的原有漏查。兩版同樣擋,症狀 ③ 的修補沒蓋到這個形狀。
- **建議方向**:從平台根往上找到 repo 根之前若遇到 `.git`,當成在別處。

## F3 — 最外層是共用材料、又跟席上重複列一份參考檔時,整份都給了的席被擋

severity: minor
blocking: 否
引句:「mats = list((mine if mine.keys() & shared.keys() else {**mine, **shared}).values())」
依據: repro: 直接呼叫 `_scope_lines_dispatch_block`;整份 2000 行,最外層 `["r1-pkg-rest.patch"(1700),"manifest.json"(5)]`,席上 `["r1-pkg-code.patch"(300),"manifest.json"]`,行數填 2000

```
修前: None(放行)
修後: 擋下:--scope-lines 填 2000 是整份審查材料的行數,但派工單只給 a 這一席下面這幾份…
    r1-pkg-code.patch:300 行
    manifest.json:5 行
```

file: `scripts/lumos:28886`

- **原因**:只要有任一份重疊,整個最外層就被當成總表丟掉,連只在最外層的另一包也不算了。
- **現況**:計劃〈做法〉明寫這個規則,而擋下訊息有「把整份補進派工單」的出路,所以只列 minor。
- **歸因**:有證據的修復回歸。

## 三問

**① 原問題的修復有沒有行為證據。** 我把修後的測試檔放到修前的程式上跑:

| 症狀 | 測試 | 修前結果 |
|---|---|---|
| ① 合法記帳被擋 | `t_canary_scope_lines_dispatch_pass` | 6 紅(16 過) |
| ② 最外層總表漏擋或叫人填錯 | `t_canary_scope_lines_vs_dispatch` | 4 紅(11 過) |
| ③ 隔壁 repo、子模組、舊內容讀不到 | `t_spec_gate_high_keeps_unverifiable` | 4 紅 |
| ④ 只靠人驗的條款在淺複製被擋 | `t_spec_gate_keeps_manual_shallow` | 1 紅 |

- 修後跑 `-k t_spec_gate_high_keeps` 是 22 過 0 紅,`-k t_canary_scope_lines` 是 48 過 0 紅。
- 症狀 ⑤:`-k t_kotlin_rulepack_check_unchanged` 在修後是 26 過 0 紅。預設 180 秒時逾時一次,關掉逾時後通過;這支我沒在修前跑。
- ①、②、④ 在測到的形狀上修好了。③ 只修到隔壁 repo、子模組、讀不到三種,巢狀獨立 repo 仍在(F2)。

**② 修補處的正常、錯誤與相鄰路徑。** 風險低路徑的 `_test_exists_before` 仍只認找得到,判定沒變。`_root_touches_gitlink` 抽出後,原呼叫端的邏輯等價(讀程式判斷)。弄壞的是 F1 與 F3。

**③ 新發現在兩版的結果。** F1:修前擋、修後放行。F2:兩版都擋。F3:修前放行、修後擋。

## 其他判定

**證據包。** 誤報: Efbb40658ed3e 理由:指到的是 `_newline_count` 讀檔處,用 `with open` 開,正常與例外路徑都會關。

**固定席節點。**
- guard-kill:改動沒碰 `guard kill` 的回傳碼或 JSON 輸出,不影響。
- design-loop:處置閘第五步沒改;規格閘風險高路徑的行為受 F1、F2 影響,但不涉及該合約行。
- bound-tests-gate、lumos-cli-read、lumos-cli-lifecycle:修補沒碰固定席測試執行、search 濾網或 re-inject,不影響。
- kotlin規則包:修補只改了測試裡的輸出形狀,自檢行為沒變。
- pitfalls-code-loop、loop-convergence-recording:記帳前的擋下範圍變窄,另有 F3。
- 只列名的其餘節點我沒有逐篇讀。

**殘留問答。** `governance/residual-index.json` 在這段範圍沒有改動。治理帳新增 21 列,其中 `residual-ask` 是 0 列。所以沒有換編號或改字重問的問答,也沒有第二個代理可比。

被審的工作目錄我只讀不寫;其中 `docs/.governance-log.jsonl`、`docs/.kill-log.jsonl` 顯示已修改,我沒有去動它們。自己的臨時目錄已用指定的那行指令刪除。

最高嚴重度:major(F1、F2)。
