severity: clean

總結:最高等級是 clean。我獨立查下來沒有 finding。

## 歸因界線
- `r2-repair-binding.json` 寫明 f69f89e 到 8145f08 之間只有一個提交。
- 這個提交只加了測試案例 ⑪ 和問題單一句。
- 我用 `git show` 比過兩版 `scripts/lumos` 裡的 `_delguard_confidence`,內容完全相同。
- 所以第 2 輪的修補沒有動產品程式。產品行為的證據要拿基底 88c3577 當修前來比。

## 三問

**① 原問題的修復效果**
- 主張:判「別處還有沒有人用」不再超時。
- 案例:10 個符號(6 個常見、1 個本檔函式名、3 個罕見不存在),打在 8145f08 的 `--shared` clone 上,時限 120 秒。
- 修前(88c3577 的 `scripts/lumos`):`python3.14 -I bench.py lumos_base.py` 超過 120 秒,拋 `TimeoutExpired`。
- 修後(8145f08):同一支 bench 用 `scripts/lumos`,0.81 秒,離開碼 0。判定是常見符號與函式名 low,3 個罕見的 high。
- 可比較。修前和修後是同一份 repo 內容和同一組符號。修前還拋了 `TimeoutExpired`,不是只比快慢。
- 在 f69f89e 的 `scripts/lumos` 上跑同一支 bench,結果同為 0.81 秒,因為那一版的函式已和修後相同。
- 40 個不存在的符號打在同一份 clone 上,用 `-I` 跑 `_delguard_confidence`,0.13 秒。36 個常見符號 3.1 秒。這跟筆記寫的 1 秒內和約 2.5 秒同量級。
- 加碼:`python3.14 scripts/test_lumos.py -k t_delguard_confidence_fits` 在 8145f08 上 11 條全綠,最慢 1.8 秒,離開碼 0。

**② 修補處的正常、錯誤與相鄰呼叫路徑**
- 呼叫端:`cmd_delguard_check` 在呼叫前就把符號切到 40 個(`parsed["tokens"][:DELGUARD_TOKEN_CAP]`),所以逐個問最多 40 個 git 程序。
- 逾時:`TimeoutExpired` 被呼叫端既有的 `except subprocess.TimeoutExpired` 接住,記成超時降級,離開碼仍是 0。
- 時限用盡:`rem` 用 `max(0.1, …)` 下限,傳進來的時限一定大於 0。進到函式後 `left <= 0` 會自己拋 `TimeoutExpired`。
- 空清單:回 `{}`。單一符號:跳過整批問,直接問一次。
- git 失敗:rc>1 拋 `RuntimeError`,呼叫端走內部錯誤降級。這條有測試 ⑥ 守著。
- 共用時限:假時鐘走一遍,時限 0.5 秒時,第一問拿到 0.5,第二問拿到約 0.2(0.5 減 0.3),第三問前 `left` 為負,拋 `TimeoutExpired`,只呼叫 2 次 git。
- 符號來源:符號只會是 `[A-Za-z_][A-Za-z0-9_]{2,}`,所以 git 的 `-w` 詞界和原本 Python 端的 `\b` 加 `re.ASCII` 判法一致。

**③ 新發現的修前修後**
- 沒有新發現,所以沒有需要比對修前修後的案例。

## 測試品質:能不能找到改壞而測試照綠
我在 8145f08 的 clone 裡各改壞一次,再跑測試:

| 改壞方式 | 結果 |
|---|---|
| 拿掉「先整批問」那一步 | `t_delguard` 裡的 `delguard benchmark(confidence+vault 掃)<1s` 紅,量到 3.89 秒(其餘斷言照綠) |
| 拿掉 `-q` | 新測試紅,git 超過 14.99 秒被砍,拋例外 |
| 每問都重給完整時限 | 案例 ⑪ 的斷言設計上會紅(`given[1]` 會是 0.5,不是 0.2);我沒另外實跑這一種 |

- 拿掉整批問的那一步,守衛寫在 `t_delguard` 的 benchmark,不在新測試裡。新測試的說明文字也承認這點,所以不算漏。
- 這道 benchmark 是牆鐘時間,打在真 repo 上。機器很慢時它可能偶發紅,但我沒看到會讓它誤綠的路徑。
- 換掉全域 `subprocess.run` 和 `time.monotonic`:`finally` 一定換回,例外路徑也會換回。
- 換掉期間只呼叫待測函式和 git。`Popen` 內部用的是 import 時綁好的 `_time`,不受影響。測試執行器是每片一個子程序、片內依序跑,不會互相干擾。
- 浮點比較用 1e-6 容差,而 0.5 減 0.3 的誤差約為 1e-13,夠穩。

## 圖譜鏡頭
- 這次沒附固定席節點(鏡頭計算超時),所以沒有節點可逐條對。
- 我只核對了 diff 自己宣稱的內容:
  - `delguard.md` 說上限 40:符合,呼叫端確實先切到 40。
  - 其他宣稱的耗時:同量級,見上。
  - Issue 筆記裡「還沒做」的補查:diff 沒有動掛鉤,沒有衝突。

## 未驗範圍
- 沒有重跑原始事故當天的「4 萬多行改動、50 秒」那組輸入。我只用等價的符號混合,在 clone 上量到修前超過 120 秒。
- 沒跑完整的 `t_delguard`(85 條,約 47 秒)在乾淨狀態下的結果,也沒跑全套。
- 非 ASCII 內容的 `-w` 邊界行為只做了推導,沒有實跑。

臨時目錄已清:`/tmp/lumos-seat-work/code-刪除檢查不再超時放行/正確性-sonnet` 已用字面指令刪除,我留下的 `gctl-run-wr_x4j8t` 現場也已刪。
