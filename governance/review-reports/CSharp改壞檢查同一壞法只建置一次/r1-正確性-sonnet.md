severity: major

## c1 設定記號時沒看寫檔那次的修改時間,沿用的那一次可能用到沒重編的舊輸出
severity: major
blocking: 是 沒錯開的那一次建置可能沒重編,後一支測試卻在 `mt_ok` 為真時沿用它,把該殺掉的判成存活,而且弱證據標記還會消失
- spec 段落:〈範圍〉1(記號只有四件)與〈範圍〉2 第二件(只在沿用那一次看 `mt_ok`)
引句:「要用寫檔之後算出來的那個值,不是寫檔之前看 `mstate["unsure"]`:這次寫檔自己沒錯開時,那個集合裡還沒有這支檔。」
- 輸入:M2/a 寫入壞版後,`_kill_after_write` 回 False,代表檔案系統時間精度太粗,`dotnet test` 可能認為輸出已是最新、沒有重編。M2/a 的輸出有結果檔、至少跑了一筆測試、沒有編譯錯誤行、沒有逾時,所以〈範圍〉1 的四件都成立,記號照樣設成(路徑、M2 壞版全文)。
- 照字面實作會怎樣:
  - 還原那一步通常成功,檔案被寫回原版,不會把這支檔加進 `unsure`。`_kill_after_write` 失敗時也不加。
  - M2/b 寫檔前會再等新的一秒,這次寫檔很可能錯開。`mt_ok` 為真,記號相同,所以插上 `--no-build`。
  - M2/b 沿用的是 M2/a 沒有重編的輸出,也就是原版或更早的內容,跑出的是「壞版沒進去」的結果。
  - 這個結果以強證據的存活列進帳。M2/a 那列雖然標了 `_mtime_unsure`,M2/b 這列卻沒有。
- 這正是設計要防的「沿用到不是這一份壞版的建置結果」。設計只防住沿用那一次的 `mt_ok`,設定那一次沒防。
- 修法方向:記號的設定條件加第五件「那一次寫檔後的 `mt_ok` 為真(含還原後的 `rv`)」。
- S9 只測「所有寫檔都沒錯開」,不測「只有設定那次沒錯開、沿用那次錯開」,所以這個錯誤實作也會綠。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35107`(`mt_ok = _kill_after_write(target, mstate)` 只在為真時才從 `unsure` 移除,為假時不加)、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35110`、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34304`

## c2 S3 兩組(逾時、編譯錯誤行)觀察不到「記號有沒有清」,記號永遠不清也過得了
severity: major
blocking: 是 S3 的預期值對這兩組推不出能區分對錯實作的觀察點,這條條款擋不住它要擋的錯誤實作
- spec 段落:〈驗收條款〉S3 與〈預期值表〉S3
引句:「逾時與編譯錯誤行兩組:M2/b 不跑(同一處壞法已停),再下一處壞法 M3 的第一次不帶 `--no-build`」
- 原因:`_CHOICE_STOP_ON` 含 `compile_error` 與 `timed_out_weak`,M2/b 不跑,同一份壞版沒有第二次呼叫。M3 的壞版全文與 M2 不同,就算記號沒清,比對(路徑、全文)也不相等,M3 一樣不帶旗標。
- 結果:「該清沒清」的實作(例如逾時或編譯錯誤時不清記號)在這兩組全綠。S3 條款字面寫的是「下一次同一份壞版不應帶」,預期值卻沒有造出同一份壞版的第二次呼叫。只有「不寫結果檔」與「零筆」兩組真的測到清除。
- 修法方向:讓 M3 與 M2 是同一份壞版全文(同檔同 old/new、不同 invariant 或不同組),或在單元層直接斷言記號被清。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:97520`

## c3 預期值表沒測到判定正確性的組合:設定與沿用之間的「還原」與「寫檔」若讓記號失真,沒有一列抓得到
severity: minor
blocking: 否 這是測試覆蓋不足,不是設計字面本身會做錯
- spec 段落:〈預期值表〉S2、S9
引句:「存下來的那一份含 M2 的壞版字樣時測試 b 紅。兩種都寫結果檔」
- S2 的假 dotnet 只在「不帶旗標時存下當下原始檔」,沒有一組讓假 dotnet 在 M2/a 那次不重編(存下舊版),所以 c1 的失誤路徑不會被任何一列踩到。建議加一組:假 dotnet 在 M2/a 的 `mt_ok` 為假時「不更新存下的版本」,預期 M2/b 不帶旗標,或帶旗標時判定仍須與關掉沿用一致。S6 在這組輸入下就會紅,但目前 S6 的輸入是 S2 的,不含這種路徑。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35104`(寫檔前等新的一秒)到 `:35110`

## 已查過、無發現
- `_kill_mutated` 的 `also` 只對同一份 `src` 字串連續替換,最後只寫 `target` 一支檔,所以(路徑、全文)的記號夠用。`also` 只在臨時配方(`recipes_override`)才生效,不會改到第二支檔。
- 迴圈各出口:
  - `drifted`、`error` 的 `continue` 都發生在寫檔之前,記號與樹都沒變。
  - 還原失敗是 `break` 離開本組,`_ChoiceCsRun` 每組各建一份,記號不外溢。
  - `_KillHalt` 一路丟到 `except`,整個迴圈結束。
  - 以上只要「沿用失敗或不合格的那次一律清記號」確實寫進 `run` 入口,就沒有走漏舊記號的路。
- `{method}` 展開後專案集合不同的情況很罕見(要把方法名放進專案路徑),設計已把它列為實務隱患並提供出口。
- 插旗標的位置:插在 `test` 之後,對 `dotnet test -- args`、`dotnet test 專案`、`dotnet  test`、`DOTNET_x=1 dotnet test`、`bash -c "dotnet test"` 語意都不變。MTP 模式的 `--no-build` 行為,我不確定,建議實作時用實機驗一次。
- 重跑的逾時、`m_cut`、判定、`_ran_solo` 計數、`timeout_s`:迴圈裡這些變數都在 `cr.run` 之後才讀。只要新入口回傳的是重跑那一次的值,字面做法就是對的。實作時要避免把沿用那一次的 `m_timeout` 留在 `timeout_s` 裡(`:35145`)。
