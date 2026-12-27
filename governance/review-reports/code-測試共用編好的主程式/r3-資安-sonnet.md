severity: clean

資安三類都沒有找到可利用的洞,A、B、C 三點都成立,上一輪的三個症狀也確認修好了。實驗用的是固定版本 `ae8b1b94`(修後)與 `f12921f6`(修前)。

## 三類逐類
- **①提示注入:已看,無。** 執行器新印的那句只來自本機例外訊息,或編譯子程序 stderr 的最後一行(`scripts/shared_build.py` 的 `start`)。沒有筆記、分支名或席報告這類外部文字流進去。
- **②讀寫與執行越界:已看,無。**
  - 共用檔與 `usercustomize.py` 只寫在這一輪 `mkdtemp` 出來的暫存根底下。
  - `PYTHONUSERBASE` 只由本輪執行器設;掛鉤與流程檔不設,由 S6 的測試守著。
  - `cloud_run.py` 只改了一行註解;測試新增的是 GitHub 公開文件網址。
  - 我對快照新增行 grep 了金鑰樣式、信箱與 `/Users/`,沒有命中密鑰或信箱。
- **③非刻意繞過守衛:已看,無。** 改過的主程式、壞掉或消失的共用檔、外層繼承的環境變數,都沒有讓守衛被意外走過(見下)。
- **併發類檢核題:** 依範圍判「不審」。

## 三點核對

### A. 成立
指令:`bash ab.sh`。內容是用 `shared_build.py` 替一支小程式編共用檔,再帶著 `PYTHONUSERBASE=<共用夾>` 逐項執行。「shared」代表用共用檔,「direct」代表重新編。

```
基準                              shared G 1
原地改一字(大小 177、mtime 不變)   direct G 2
改名整支換掉                      direct G 3
別夾改過的複本 / 相同的複本        direct G 4 / shared G 1
連結檔指向改過的 / 沒改的          direct G 5 / shared G 1
匯入改過的複本(-B)                import G 6
```

- 相同的複本用共用檔是對的,因為內容一樣。
- 「原地改、大小與時間相同、又已有 `__pycache__`」時匯入會拿到舊的,共用與不共用**結果相同**(都是 `import G 1`)。這是 Python 本來的快取行為,計劃已寫明,跟這次修補無關。

### B. 成立
同一支 `ab.sh`,外加一段改用實際路徑 `lib/python/site-packages/usercustomize.py` 的重跑:

```
code 換假程式 / 截斷 / 只少 code / 整夾不見    都是 direct G 1
usercustomize 清空 / 只少它                   direct G 1
usercustomize 寫壞 / 截半                     "Error in usercustomize…" 然後 direct G 1
同一程序掛載後整夾改名再匯入                  中途消失後匯入 G 1
```

沒有任何一格用到錯的程式。

### C. 成立
- **沒改壞時:** `python3.14 scripts/test_lumos.py -k t_shared_build_real_program` 得 `16 passed, 0 failed`。
- **變異:** 把真主程式檔尾改成只有直接啟動才壞:`sys.exit(99 if sys._getframe().f_back is None else _cli())`。直接跑 rc=99,走共用 rc=0。
- **故意在環境裡塞共用檔:** 用這份變異版編好共用檔,設 `PYTHONUSERBASE` 後跑同一組 `-k`,得 `5 passed, 11 failed`。
  - `reads_from_source`:`(99, '', '')`
  - `writes_from_source`:改狀態那條紅
  - `same_both_ways`:兩邊不同

三支都自己把變數拿掉、從原始檔啟動,所以整套開共用時仍守得住直接啟動那條路。

## ④ 原問題的修復效果
`lumos hook-api` 各跑 5 次取平均(本機):不共用 3.521 秒/次,共用 0.494 秒/次,兩邊輸出相同。整套分片省多少我沒有重量,計劃裡的雲端數字未驗。

## ⑤ 正常、錯誤與相鄰路徑
- `PYTHONDEVMODE=1` 加含「主程式」的暫存路徑,`-k t_shared_build`:`106 passed, 0 failed`。
- `-k t_cloud_run_workflow_shape`:`17 passed, 0 failed`。

## ⑥ 同一案例修前、修後

| 症狀 | 修前 `f12921f6` | 修後 `ae8b1b94` |
|---|---|---|
| 1:結束時多印字(`atexit`) | 回 `True`(說共用),子程序實際是 `direct` | 回 `True`,子程序是 `shared` |
| 2:開發模式加路徑含「主程式」 | `80 passed, 2 failed` | `106 passed, 0 failed` |
| 3:三個出口各改成回 `True`(`-k t_shared_build_runner_wiring`) | 三個變異都沒有新增紅燈 | 三個各自紅在對應那條斷言 |

症狀 3 修前那一版,基準與三個變異都是 `11 passed, 1 failed`。那一條紅是我的臨時路徑含「主程式」造成的(即症狀 2)。修後基準是 `15 passed, 0 failed`,三個變異各 `14 passed, 1 failed`。

## 證據包判讀
- 誤報: E33cf863ebfa7, E4a1184a3eb86, E701763af3ddb, Edad45baf3dbb 理由:`scripts/shared_build.py` 的 42、128、137 行是 `with open`,97 行也在 `with` 區塊裡,139 行的 `copyfile` 自己會關檔。
- **棧別三題(`py-eventloop`、`py-external`、`py-memory`):** 表態的「不適用」我沒找到反例。程式是同步的,不連網路,子程序有 300 秒上限。600 MB 那個數字我沒有量。
- **秘密掃描:** 證據包記「沒檢查」,我只做了上面的人工 grep。

## 固定席筆記
- **測試假綠形態、測試執行器:** 不破壞。改壞的主程式仍跑到改壞版(A、C),`-k` 選中 0 支的判紅邏輯沒被動到。
- **guard-kill、bound-tests-gate:** 不影響。帶 `-k` 不開共用,內容不同也不會用共用檔。
- **lumos-cli-read、lumos-cli-lifecycle、design-loop 與其餘只列名的節點:** 主程式這次只在 `ANCHOR_FILES` 多一行,不改它們宣稱的行為。
- 附上的段落沒有殘留徽章,也沒有角色卡。

## 讀的範圍與清理
- 程式、計劃、兩篇 Systems 筆記讀了全文。
- 帳本與判定檔的長行只看前段;`before.json` 只看情境與現況兩欄。
- 前兩輪席報告與 intake 沒有讀。
- repo 沒有改動。我的臨時目錄 `/tmp/lumos-seat-work/code-測試共用編好的主程式/資安-sonnet` 已刪。
