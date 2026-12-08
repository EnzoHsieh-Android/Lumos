# r1 收貨紀錄(code-規格閘實跑兩毛病)

兩席(正確性、架構對齊)都交回,最高 minor、沒有 major。發現五條:c1、a1、a2 折入,a3、a4 放行。裁定是編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核。

## 先查世界

PRIOR-ART:(c1)Python 直譯器對沒被攔下的例外印什麼——官方文件 traceback 模組:有堆疊時先印標頭 `Traceback (most recent call last):`,堆疊之後印例外類別與值;例外訊息「通常是一行」,SyntaxError 是好幾行,3.11 起訊息後面接附註(notes) https://docs.python.org/3/library/traceback.html 。採用:找最後一段從行首開始的標頭,取它後面第一行不縮排的當例外那一行,類別名剛好是 AssertionError 才算真紅。不採「看輸出最後一行」:文件寫明訊息後面還會接附註,多行訊息的續行也排在後面(Python 3.14.6 實跑對過:有訊息、沒訊息、多行訊息、附註、連鎖例外、FORCE_COLOR=1 的色碼)。不採「輸出裡任何地方有 AssertionError 字樣」:連鎖例外的前一段、別種例外的訊息裡都可能出現。pytest 那條路不變,照它的結束碼表(1 才是有測試失敗) https://docs.pytest.org/en/stable/reference/exit-codes.html 。
PRIOR-ART:(a1)沒有外部做法可查:這是本 repo 自己的「一件事一個入口、用結構檢查守住」慣例(同檔既有的結構檢查都是讀原始碼找寫法)。結構檢查從正規式改成解析語法樹,用的是 Python 標準函式庫 ast https://docs.python.org/3/library/ast.html :正規式只認得一種字面寫法,語法樹能認「存進變數再比」。

## 重現表

| id | 來源 | 重現 | 判定 |
|---|---|---|---|
| c1 | 正確性 c1 | 先寫 `t_spec_gate_py_assert_script_is_red`(測試指令是只有 `assert 1 == 2, '…'` 的腳本)在修前跑:規格閘印「S1 弱證據(t_red;跑不出結果:…輸出最後幾行:…AssertionError: 服務費應為一成)」、rc1、沒留痕——真的斷言失敗被降級 | HIT,折入 |
| a1 | 架構對齊 a1 | 結構檢查改成兩種寫法都抓之後在修前跑 `t_test_ref_hit_cs_dotted`:紅,點出 `_judge`(自己拿名字比存起來的集合再切最後一段);原本的正規式對這種寫法是綠的 | HIT,折入 |
| a2 | 架構對齊 a2 | 讀碼確認:`_run_bound_tests` 用 `getattr(tails, "noresult", None)` 取旁路,傳一般的字典不報錯、就是沒有;既有測試的對照格(傳 `tails={}`)就是這個行為 | HIT,折入(只補說明) |
| a3 | 架構對齊 a3 | 讀碼確認 C# 比 Android 多印一行提醒、多兩支小函式;席位自己寫「失敗場景:沒有,結果正確」 | 放行,理由見下 |
| a4 | 架構對齊 a4 | 讀碼確認 `_rrf_init` 與既有 `_init_skel` 功能重疊,差在抓標準輸出與跑完刪暫存;席位自己寫「失敗場景:沒有」 | 放行,理由見下 |

## 發現去向表

| id | 去向 | 做了什麼 |
|---|---|---|
| c1 | 折 | `_run_no_result` 的 Python 那條路:數不出支數、但直譯器印的最後一段 traceback 的例外類別剛好是 AssertionError → 算有結果(真紅)。新函式 `_py_uncaught_exc` 取那個類別名(去色碼、標頭要從行首開始、取標頭後第一行不縮排的)。ImportError、ModuleNotFoundError、SyntaxError、FileNotFoundError、開不了檔、空輸出照舊算沒有結果。剩下的限制(自訂執行器丟別種例外、或自己印失敗訊息再 exit 1 的照舊被當成沒有結果)寫進 Issue 與 Systems/規格閘 的 PITFALL 行,附繞法與一行帶日期的回頭條件 |
| a1 | 折 | `_NsTrJudge._judge` 改成呼叫 `_test_ref_hit`(結果不變:走到那一行時名字已經判成真測試,入口回的就是原本算出來的那個名字);`_test_ref_hit` 的說明與兩行 PITFALL 改成實情(管的只有「名字在不在集合裡」,集合怎麼建、原始碼文字找不找得到不經過它);結構檢查改用語法樹,直接比與先存進變數再比都抓 |
| a2 | 折 | `_run_bound_tests` 的說明標明 noresult 旁路只有傳 `_BtTails()` 才有,傳一般的字典或不傳不報錯、也不讀結束碼非 0 的 C# 結果檔;簽名不改 |
| a3 | 放行 | 不改程式 |
| a4 | 放行 | 不改程式 |

## 放行理由

- a3:C# 多印一行提醒,是因為佔位不填時測試指令必定失敗,而且候選清單要給人看;Android 的佔位只有一種填法,不需要列候選。兩邊形狀不同有實際理由。
- a4:`_rrf_init` 要抓標準輸出並在跑完刪暫存,既有的 `_init_skel` 做不到;合併要動既有測試的鋪設,超出這次修補的範圍。

## 折入後驗證

- 先紅:`t_spec_gate_py_assert_script_is_red`、`t_run_no_result_py_assertion_is_red`、`t_test_ref_hit_cs_dotted`(新的結構檢查)修前都紅,修後綠。
- 十三道改壞各自翻紅,還原後檔案雜湊一致:c1 八道(不看斷言失敗、任何例外都當紅、不去色碼、取第一段而不是最後一段、不跳過縮排的堆疊行、標頭不必從行首開始、類別名後面不必是冒號或行尾、拿最後一行當例外那一行);被動到那一行的既有兩道重跑(Python 那條路拿掉、判不出來的格式當成沒有結果);a1 三道(到推送版本拿整串去找、改回自己比存起來的集合、別處又寫直接比)。
- 子集(都是 0 紅):-k no_result 58 過、broken_cmd 10 過、cs_dotted 24 過、test_ref_hit 9 過、bound_tests_cs 241 過、classify 50 過、spec_gate_py 4 過、note_shape_test_refs 76 過。
- 新增告警閘:在暫存副本把現況提交後跑 `lumos lint-new --diff 1de82654f..HEAD`,沒有新增的告警(狀態 clean)。
- 大輸入:`_run_no_result` 對 34KB、341KB、3.4MB 的輸出各 1.2、11.3、115.9 毫秒,跟長度成正比。
