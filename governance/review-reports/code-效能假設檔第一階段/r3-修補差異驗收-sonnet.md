severity: clean

這份差異沒有 blocking 的問題,也沒有任何一條值得報的 finding。以下是各項的查證結果。

## ① 三處程式改動

**`_pa_sum_le_one` 回傳值改成 None**
- 全檔只有兩個呼叫處,都在 `_pa_validate`。
- 第一處是 `good` 判斷裡的 `and _pa_sum_le_one(tops)`。None 跟 False 一樣是假值,所以 None 照樣算不合格,行為跟修前一致。
- 第二處是 `inexact` 的 `is None`,只有真的算不出精確加總才為真。
- 我用 `[0.5, 0.6]`、`[1.5]`、`[1e1000000]`、`[-1e1000000, 0.5]`、空清單、字串清單、`kind` 為 `uniform`/`zzz`、多一個鍵等寫法對跑,「位數太多」那句只在 `[0.5, 1e-999999999]` 這種真的算不出的情形才附。
- 合法的 `[0.5, 0.4999999999999999999999999999]` 和 `uniform` 沒有誤報。
- `kind` 是 `uniform` 或亂寫、同時 `top` 含算不出精確加總的值時,也會附那句。這個說法仍然成立,因為把 `kind` 改對之後還是不合格,所以不算誤附。

**`_pa_open` 的例外順序**
- `FileNotFoundError` 和 `NotADirectoryError` 在前,接著是 `PermissionError`,最後是 `OSError`。
- 目錄權限 000 時走 `PermissionError` 分支,講沒有權限。
- `.lumos` 自己指向自己的連結得到 ELOOP,走 `OSError` 分支,訊息帶 `ELOOP`。
- `.lumos` 是一支檔,以及專案目錄不存在,兩版都是「沒有效能假設檔」回 0,沒有被分錯。

**`_pa_dirty` 回傳型別**
- 加 `bool()` 之後,呼叫端只在 `endpoints` 驗證(`if _pa_dirty(key)`)和 `budget` 的列過濾用它,兩處都只看真假,沒有影響。

## ② 兩版對跑

- 正常最小假設檔的輸出,兩版一樣。
- 端點鍵帶控制碼、或超過 120 字,兩版都擋,輸出一樣。
- 端點鍵帶 `受波及合約的測試沒過`:修前沒擋,修後擋下。這正是作者要補的缺口。
- `budget` 結果檔的路由帶那串字:修前印出被拆開的名字 `受波 及合約的測試沒過`,修後整列略過(略過數從 1 變 2)。
- 偏斜比例合法與不合法各幾種的對跑結果如上。
- 第二串 `tier=high 且` 含空白。端點鍵只有一個空白,結果檔路由是 `\S+`,所以實際上進不了這兩處。它是多餘的檢查,但沒有造成錯誤。

## ③ 新測試 `t_perf_assume_r3_small_edges`

在副本上單跑 `-k perf_assume_r3`,10 項全綠。

我做了一個改壞:把 `inexact` 的防護(`isinstance(tops, list)`、`len>0`、`all(_pa_num)`)拿掉。結果如下:
- `top` 含字串,或 `kind` 亂寫且沒有 `top` 時,`check` 會丟 `TypeError` 崩潰。
- 這個改壞在新測試裡照綠。
- 但既有的 `t_perf_assume_check_shape_and_boundary_edges` 會把它抓出來(`TypeError: conversion from str to Decimal is not supported`)。
- 所以整組 `-k perf_assume` 守得住,只是新測試自己沒守這一條,不構成缺口。

副本整組跑時另有一支 `t_csharp_idioms_perf_assume_section` 紅,原因是我的副本沒帶 `configs/`,與這份差異無關。

## ④ 文件

- 計劃第 19 項、`效能假設檔` 筆記的兩條 WHY,以及範本檔開頭說明,都跟程式行為對得上:兩種權限情形都擋下回 2、訊息措辭一致、`test:` 指到的測試存在。
- 筆記說這個共用出口三支子指令都走它,實際只有一個 `_pa_print_json`,對得上。
- 第 19 項說「第一輪就是這樣」,這是歷史陳述,我沒有核對。

## 已驗與未驗

- **已驗**:兩版對跑;`_pa_sum_le_one` 與 `_pa_dirty` 的全部呼叫處;`_pa_open` 的各種錯誤分支;`budget` 路由;測試改壞實驗;文件與程式對照。
- **未驗**:EIO、ENAMETOOLONG 等少見的 errno 實際分支(靠讀碼判斷);不帶 `-k` 的全套測試。

## 暫存現場

臨時目錄已用字面絕對路徑刪除。紅的整組跑留下的暫存現場是下面這個,我沒刪:
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-7nrxd0af`

我用萬用字元搜尋輸出檔,也撈到其他會談留下的 `gctl-run-*`,不是我的,所以沒列。

共 0 條。
