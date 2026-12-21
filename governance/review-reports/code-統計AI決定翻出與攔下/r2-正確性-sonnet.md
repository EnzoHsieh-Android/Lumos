severity: minor

我沒找到 major 以上的問題,只有兩條 minor。補丁修的幾個點行為上都站得住,新增的 9 支測試也沒找到「改壞了還會綠」的具體例子。

## Findings

severity: minor
blocking: no
file: `scripts/lumos:22750`(`_gov_ai_layer1`),成因在 `scripts/lumos:22649`(`_gov_choice_count_killed`)
失敗場景:同一行(file, fp)先存活、被人裁寫回殺掉,後來測試被拿掉又存活,並重新判成第 1 層。`ruled_keys` 只增不減,所以這行被算成「默許:人裁寫回規格」,但它最新一筆判定是存活。
重現:我造了一份只有四筆事件的帳。依序是存活、第 1 層、`via=situation-rule` 的 killed、再存活,再補一筆第 1 層判讀。跑 `gov --since 9999 --stats` 印出「翻出 1 行;默許:人裁寫回規格 1」。
引句:「c["ruled_keys" if r.get("via") == _SITUATION_RULE_SOURCE else "other_killed_keys"].add(key)」
依據: `scripts/lumos:22649`
歸因:有證據的原有漏查。這個分類是第 1 輪就有的新程式,不是補丁引入的。修前版沒有這個分類,補丁沒動這段,所以不是回歸。

severity: minor
blocking: no
file: `scripts/lumos:22722`(`_render_gov_ai_decisions`的整段防護)
失敗場景:`governance/spec-decisions` 資料夾存在但讀不了(例如權限 000)。`d.iterdir()` 丟 PermissionError,被整段防護接住,輸出只剩一行「這段算不出來(PermissionError…)」。同一段裡本來算得出來的選擇點存活那一半(`_gov_ai_layer1`)也一起消失。這是「查得到卻印成算不出來」。
重現:`chmod 000 governance/spec-decisions` 後跑 `gov --since 9999 --stats`,rc=0,只印那一行。
引句:「    except Exception as e:      # 唯讀報表的附帶段:算到一半出意外照實講,不讓整個 gov 失敗」
依據: `scripts/lumos:22722`
歸因:有證據的修復後新增現象。這道防護是補丁加的。修前這種情況是 PermissionError 直接讓 gov 當掉;修後變成誠實但過粗。這不是回歸,只是防護的粒度可以再細:清單那一半和選擇點那一半各包一層。

## 三問

**①原問題修復的行為證據。** 我在同一個專案上,修前版(eb01e878)與修後版(fb635f87)各跑一次 `gov --since 9999 --stats`:

| 案例 | 修前 | 修後 |
|---|---|---|
| 清單缺 plan 欄、plan 是清單、計劃檔含 `\xff` | `UnicodeDecodeError`,rc=1 | rc=0 |
| 同上,修後的輸出 | — | 「讀不懂的清單 2 份」「找不到計劃的清單 1 份(1 題…)」,好的那份照算(1 份計劃、翻出 2 題、錯了要改 1、還沒回答 1) |
| `governance/spec-decisions` 是符號連結 | 印「還沒有計劃收過清單」 | 印「算不出來…路徑不安全,例如是符號連結,沒有讀」 |

- 缺 plan 欄、plan 是清單這兩個案例,修前是不是在同一處當掉,我沒單獨拆開驗。修前輸出被 `UnicodeDecodeError` 擋住,沒走到後面。
- 舊帳放行沒 origin:修後在合成帳上印「人放行不是需求」。我沒另跑修前版對照。
- `python3.14 scripts/test_lumos.py -k gov_ai_decisions`:17 passed、0 failed。
- 整段防護由 `t_gov_ai_decisions_section_guard` 以單元測試驗證。

**②正常、錯誤與相鄰路徑是否仍成立。** 修後版都成立:
- 好清單照算:P 計劃(before 3 題、after 一題 `same_as` 指認舊題、一題新題,答 1 另有說法、2 照這樣)得到翻出 4 題。
- 只有 after 的計劃照算。
- 同一份計劃兩份都壞算 2 份讀不懂。
- before 好、after 壞的計劃,題數只算 before,同時印「讀不懂的清單 1 份(題數算不出來)」。
- 資料夾裡不相干的檔(`unrelated.json`、`foo.txt`)被忽略。
- 整段只讀,沒有任何寫入。
- 空帳照印,帶節點縮限只印一行,不加 `--stats` 不印,這三項由測試 S5、S6 覆蓋。
- 我另外看到兩處沒有構成問題:
  - 同一提交、不同 fp 的兩筆人放行,在 `cmd_gov` 去重後兩筆都留著,選擇點存活的人放行行數是 2。
  - 計劃檔名和清單 plan 欄不一致時,`docs[0]["plan"]` 取的是 after 那份,和 `_sd_view` 的取法一致。

**③新發現的同一案例修前修後。**
- 第一條 minor:修前版根本沒有這個分類(「選擇點存活」是這次新增的段落),修後版才有,所以不是回歸。
- 第二條 minor:同一個權限 000 案例,修前版沒有這一段,不適用修前對照。
- 兩條都未在修前版跑出對照,歸因都只能依上面的程式碼對照判斷。

## 已查範圍與未驗

- **已驗:**
  - 清單端的邊界:只有 before 或只有 after、一好一壞、兩份都壞、同題答兩次、`same_as`。
  - 時間窗:清單那一半不分窗口,選擇點那一半照窗口。
  - 讀檔上限與耗時:沿用既有讀檔函式的上限,沒有做大量清單的效能實測。
  - 分類先後。
  - 舊帳沒 origin 的放行。
  - 9 支新測試的翻紅釘。
- **未驗:**
  - 很多份清單的耗時只看程式沒量。
  - 時間窗邊界(存活在窗口外、判讀在窗口內)沒造帳驗證,只讀程式。
  - 圖譜鏡頭:派工詞的固定席筆記因計算超時沒附上,這一項沒做。

總結:這輪最高等級 minor
