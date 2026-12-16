severity: clean

我讀完修補差異裡 `scripts/lumos` 的部分,並對照讀了 `cmd_spec_origin`、`_lens_full_sha`、`_nodehome_cat_sizes`、`_nodehome_cat_blobs_capped`、`_so_read_worktree`、`_so_show`。沒有發現可利用的洞,所以沒有發現條目。我沒有實跑指令,結論來自讀程式。

## 逐類檢視

①提示注入:已看,無。
- 修補新增的字串都有控制。新的「寫在 HTML 註解裡,不算數」訊息,編號只來自 `Q[1-9]\d{0,5}` 的正規式。
- 新的「剖析時出錯」「名字像測試檔」訊息,只帶例外類別名與檔名。這些訊息印出時都過 `_so_show`(控制字元與看不見的字印成跳脫)。
- 引用行裡的 `<!-- -->` 照原樣保留,進的是 `_so_quote_rows` 的原話欄位。後面印出與寫回的路徑沒有改,印出仍過 `_so_show`。

②讀寫與執行越界:已看,無。
- `--base` 先過 `_lens_full_sha`。它用 `rev-parse --verify -q --end-of-options` 解析,所以以 `-` 開頭的值不會被當成 git 選項,最後只剩 40 碼 sha 進入後面的 `f"{base}:{p}"`。
- `_so_old_blobs` 的路徑來自 `git diff -z` 的輸出,透過 `cat-file --batch` 的標準輸入餵進去,不經 shell。`_nodehome_cat_sizes` 與 `_nodehome_cat_blobs` 在路徑含換行時整批放棄,不會錯位。
- 新增的分批讀取不新增任何外部行程呼叫形式,也沒有新的寫檔路徑。工作目錄的讀取仍走 `_so_read_worktree`,底層用 `_retro_read_bytes`,不跟著符號連結走。
- 修補沒有碰 `_so_answer`,所以「`--answer` 寫回能不能偽造別的節或條款」這題,修補沒有改變任何東西。
- 差異裡沒有新寫進程式、範本或文件的密鑰或信箱。

③非刻意、一步就能繞過的守衛:已看,無。
- `_so_hard_limit` 用 SIGALRM 當最外層時間上限。它只在以下情況才設鬧鐘:系統有這個訊號、在主執行緒、而且 SIGALRM 還是預設處理。條件不符就直接跑 `f()`,不覆蓋別人已經設的鬧鐘。
- `_SoTimeUp` 繼承 `BaseException`,中途那些「一支檔出錯就跳過」的 `except Exception` 吃不掉它。
- 鬧鐘在 `subprocess.run` 中途觸發時,`subprocess.run` 會終止子行程。我查過 `scripts/lumos` 第 18800 到 20400 行,沒有裸 `except:` 或 `except BaseException` 會吞掉它。
- 鬧鐘剛好在 `f()` 回傳之後、取消計時之前觸發,會丟掉已算好的結果並退回只算計劃值。這是精度問題,不是守衛被繞過。整支指令本來就只提示,不改任何閘的回傳碼。
- `_so_gate_line` 改用 `_plan_sources_is_new`,錯誤仍只印一行,不影響規格閘的回傳碼。

## 三問

1. **原本的問題修好了嗎:** 未判定,這一席只做資安視角的讀程式。資安面上,新增的外部輸入(`--base`、舊檔路徑、計劃文字)都有既有的消毒或選項隔離。
2. **修補處的正常、錯誤與相鄰呼叫路徑:** 逐段讀過。新增的 `except Exception` 只吞程式剖析的錯,並把檔名與原因記進「沒查」。超時退回路徑 `values(False)` 與原路徑共用同一個輸出消毒。
3. **新發現的同一案例在修前與修後各是什麼結果:** 無發現,不適用。

## 固定席

- `lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`design-loop` 的合約:這份改動不影響。修補只動 `_so_` 系列函式與測試,沒有碰 search 的 superseded 濾網、guard kill 的回傳碼、固定席綁定測試的真跑、re-inject 的 sentinel 外內容,也沒有碰處置閘條款。
- `pitfalls-code-loop`、`loop-convergence-recording`:不影響。這份改動沒有動它們管的程式路徑。
- 兩個家節點會被牽連:`bound-tests-gate`、`design-loop` 的牽連檔包含 `scripts/test_lumos.py`,本輪新增的 `t_spec_origin_` 測試落在同一檔。我只看到檔案層級的牽連,沒有發現行為層級的影響。

最高等級:clean。已刪除我自己那一層暫存目錄。
