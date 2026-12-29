severity: major

### F1 逐支退回時,時間在中途用完這條路沒有任何測試守住,把時間檢查移到迴圈外仍然全綠

severity: major

blocking: 是

依據: repro: 在複本把 `_lens_base_texts` 迴圈內的 `left()` 上移到 `for k` 之前,跑 `python3.14 scripts/test_lumos.py -k t_lens_fallback_` 和下述探針
```
改壞版(b5c96d0f,left() 移到 for 前):
  探針輸出 status = attached
    呼叫者(base 版識別字在 base 樹 code 檔的引用):
      helper ← src/u1.py:1(base)
      helper ← src/u3.py:1(base)          ← 6 支呼叫端只列 2 支,沒講超時
  測試:34 passed, 0 failed
原版(b5c96d0f)同一探針:
  status = attached-partial
      呼叫者:另有未查(超時)
```
探針做法:
- 造 `src/util.py`(定義 `helper`)和 `src/u0.py`…`u5.py`(各呼叫一次),提交後改 `helper` 本體再提交。
- 把 `m._nodehome_cat_blobs` 換成回 `None`,強制逐支讀。
- 假時鐘:每次 `git show …:src/u*` 之後前撥 6 秒。
- 呼叫 `_lens_fallback(…, ["src/util.py"], …, deadline=monotonic()+15)`。

引句:「for k, p in enumerate(paths[i:j]):」

- **缺口**:現在的程式是對的,問題在測試。`t_lens_fallback_budget` 的兩個情境都是一整批讀完時間就耗盡,所以批後任何一個位置的檢查都能讓它綠。沒有一題是「退回逐支讀、讀到一半才沒時間」。
- **後果**:這條路上的檢查一旦掉了,`_lens_git_dl` 在沒時間後回 `None`,那些檔會被安靜略過。該格印成查完的樣子,正是這支測試宣稱要擋的「把沒讀到的當成沒有」。
- **建議**:加一題,整批讀取回 `None`,假時鐘在每次 `git show` 後前撥,斷言該格印「另有未查(超時)」。
- **歸因:有證據的原有漏查。** 在 `a658a624d` 把同型的 `if left() < 2: raise TimeoutError` 移到 `for k` 之前,跑 `-k t_lens_fallback_` 得 `28 passed, 0 failed`。`b5c96d0f` 做同樣改壞得 `34 passed, 0 failed`。同一探針在兩版未改壞的程式上都印 `呼叫者:另有未查(超時)`。

blocker 0 條、major 1 條、minor 0 條。

## 三問

**① 原問題的修復效果有什麼行為證據**
- **G1(照大小分批)**:我在 `b5c96d0f` 跑 `-k t_lens_fallback_`,34 過 0 紅,其中包含「一批不超過上限」、「超過上限的單支照讀」、「剛好等於上限併批」。記憶體 2526 MB → 164 MB 只見於作者的 `r1-repro.txt`,我沒有重量。
- **G2(截止時間換算)**:`t_lens_fallback_budget` 綠,我的探針在逐支退回路徑也正確停下並講明。
- **G3(改壞會紅)**:只讀了 `r1-repro.txt` 的改壞清單,沒有重跑那批。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立**
讀碼走查下列輸入,沒發現行為錯誤:
- **空清單**:直接返回,不開 git。
- **大小為 0 或 None**:以 0 併批。
- **整趟問大小失敗**:不整批讀,全部逐支,索引 `specs[i + k]` 對得上 `paths[i:j]`。
- **超過上限的單支**:自成一批。
- **路徑含中文或空白**:批次回應標頭不含路徑,不影響解析。
- **子模組**:回 `None` 略過。
- **換行與解碼**:`\r\r\n` 兩邊都得到兩個換行。
- **`TimeoutError`**:從產生器丟出,兩格外層的 `except TimeoutError` 接得到。
- **停下的時點**:逐支路徑改用 `_lens_git_dl`,單次上限夾在剩餘時間內,不會比改前晚停。
- **相鄰呼叫端**:`_nodehome_cat_sizes` 與 `_nodehome_cat_blobs` 沒改。

**③ 新發現的同一案例修前、修後結果**
F1 在兩版結果相同:程式行為正確,改壞後測試照綠。這不是修補引入的回歸。

**配對案例**:repair 與 preserve 選例大致對得上。要補的是 G2:它的兩組案例都沒涵蓋「逐支退回中途逾時」,即 F1。

## 筆記逐句核對
- `Systems/派工鏡頭` 新增兩條 WHY 與程式一致,包括「抽函式名時讀改到的那幾支仍是逐支」。
- 問題單的根因與修法描述與程式一致。「20 筆全部相同」對得上 `compare-結果.txt`(5 + 8 + 7)。耗時與記憶體數字對得上量測檔。
- 一點提醒,不算發現:問題單「負載 150 時 42.4 → 7.5、43.2 → 10.2 秒」是在 `a658a624d`(照支數分批)上量的,不是現在照大小分批的版本。

## 固定席筆記判定
- **`guard-kill`、`lumos-cli-read`、`lumos-cli-lifecycle`、`bound-tests-gate` 的合約**:不影響。改動只在派工鏡頭備援的讀檔,沒碰 kill、search、re-inject 或推送閘。
- **`測試假綠形態`**:新測試大多有「現場成立」的前置斷言,合約本身沒被破壞。F1 是另一種缺口:那個現場(逐支退回中途逾時)根本沒造出來。
- **`pitfalls-code-loop`、`loop-convergence-recording`、`reversibility-governance-ledger`**:不影響,沒碰分級、收斂記錄或帳本邏輯。
- **只列名的其餘節點**:沒有逐篇打開。依改動範圍(備援讀檔函式與一支新測試分檔)判斷不受影響。

## 檔案
- `/Users/enzo/orca/workspaces/lumos-toolchain/notes-query-speedup/scripts/lumos`(`_lens_base_texts`)
- `/Users/enzo/orca/workspaces/lumos-toolchain/notes-query-speedup/scripts/lumos_tests/test_lens_fallback_batch.py`(`t_lens_fallback_budget`)

實驗目錄 `/tmp/lumos-seat-work/code-派審備援整批讀舊版檔案/正確性-sonnet` 已用指定的字面指令刪除。

總結:修補後的行為我沒找到錯;有 1 條 major 是測試缺口,逐支退回中途逾時沒有測試守住。
