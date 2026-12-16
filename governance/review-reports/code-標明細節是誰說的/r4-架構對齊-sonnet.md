severity: minor

架構對齊席,第 4 輪。範圍是 `r3-repair.patch` 裡 `scripts/lumos` 的部分。

## 發現

### F1 預期值表分隔列多了第三套判法,門檻跟既有的不同
severity: minor
blocking: no
引句:「分隔列照 GFM:一個減號就算(預期值表自己的格式檢查要三個,由規格閘管)」
依據: file: `scripts/lumos:18822`
- 既有的 `_EXPECTED_SEP_RE = r":?-{3,}:?"`(`scripts/lumos:15277`)被預期值表與依據來源表兩處格式檢查共用(`scripts/lumos:15594`、`15952`)。
- 修補把 `_so_table` 的分隔列判斷從 `_EXPECTED_SEP_RE` 換成自己的 `_SO_SEP_RE`,門檻從三個減號降成一個。
- 結構上是對的:同一個讀表函式沒有分岔,只是常數多一份。
- 影響:同一張表裡 `|-|-|` 在舉證表算分隔列,在預期值表的格式檢查會被判格式錯。程式註解有講,這是有意的。
- ⚠ 鄰居自己也不一致,`_NOTELINES_TABLE_SEP_RE`(`scripts/lumos:61250`)是第三種寫法。
- 歸因:有證據的修復回歸。修前 `git -C <目錄> show 84c90b850817:scripts/lumos | grep -c _SO_SEP_RE` 得 0,修後 `scripts/lumos:18822` 有。

### F2 改動前檔案的分批讀取,另寫了一套批次迴圈
severity: minor
blocking: no
引句:「改動前的檔逐支給 (路徑, 位元組或 None);一批最多 _SO_OLD_BATCH,看完一批才讀下一批」
依據: file: `scripts/lumos:19785`
- 既有的 `_SecevTree._read_batched`(`scripts/lumos:10758`)也是「先 `_nodehome_cat_sizes` 問大小、再依批次上限湊批、每批呼叫 `_nodehome_cat_blobs_capped`」,同一個流程。
- `_so_old_blobs` 沒共用它,自己寫了一次。
- ⚠ 既有那支綁在 `_SecevTree` 這個類別上,吃的是 oid 不是 `base:path` 規格。要共用得先抽出來,所以不算清楚的重複造輪。
- 沒有「跨層直呼」。兩邊呼叫的底層函式一樣。
- 歸因:有證據的修復回歸,函式是修補新加的。修前 grep `_so_old_blobs` 為 0。

### F3 「名字像測試檔」是第四套判法,跟既有的判法結論相反
severity: minor
blocking: no
引句:「名字像測試檔,但裡面沒有認得的測試標註,沒查」
依據: repro: 在席名目錄用 `importlib` 載入 `scripts/lumos`,對同一批路徑各問 `_choice_is_test` 與 `_SO_NAMED_TEST_RE`
```
app/FooTest.kt False True
app/FooTests.cs True True
app/FooSpec.kt False True
app/FooSpecs.cs False True
app/src/main/FooTest.kt False True
```
- 每列是「路徑、`_choice_is_test` 的結果、`_SO_NAMED_TEST_RE` 的結果」。
- 同一個函式 `_so_scan_new`(`scripts/lumos:19828`)裡先用 `_choice_is_test`(內含 `_nodehome_is_test` 與語言表的 `test_extra`)判 `testish`。
- 修補又在 `scripts/lumos:19821` 加了一條自己的檔名正規式 `_SO_NAMED_TEST_RE`(`19836` 使用),專門處理 `testish` 為 False 的情況。
- 結果是同一支函式裡有兩套互相矛盾的「這是不是測試檔」。上面五個路徑,`_choice_is_test` 有四個說否、正規式全部說是。
- 這支指令只提示不擋,所以影響只是多一筆「沒查」。
- ⚠ Kotlin 的 `test_extra` 是 None(`scripts/lumos:94863`),鄰居在 Kotlin 上本來就只認 `src/<test 集>/` 路徑,不認檔名。要不要認檔名是專案層級的決定,不是這份修補該單獨決定的。
- 歸因:有證據的修復回歸。修前 grep `_SO_NAMED_TEST_RE` 為 0。

### F4 硬時間上限靠 SIGALRM,是 `scripts/lumos` 本體第一個
severity: minor
blocking: no
引句:「靠 SIGALRM:沒有這個訊號的系統、不在主執行緒、或別人已經在用鬧鐘時不設,只剩裡面逐段的檢查。」
依據: file: `scripts/lumos:19994`
- `scripts/lumos` 本體其他地方的時間上限都是「協作式 `deadline` 加 `_git_timeout`」。
- 子程序另用 `threading.Timer` 加 `_kill_proc_group`(`scripts/lumos:64747`)。
- 用 SIGALRM 硬中斷純 Python 計算是新做法。
- 專案裡有先例:測試執行器的 `run_with_timeout`(`scripts/test_lumos.py:51246`)與 `scripts/test_lumos.py:67810` 都是同一個做法。它們也寫明沒有 SIGALRM 的平台就不設限、單進程、零依賴。
- 所以不算「專案原本沒有的做法」,只算本體第一次用。
- 小差異:`run_with_timeout` 結束時還原的是抓到的舊處理器(`scripts/test_lumos.py:51255`、`51261`)。`_so_hard_limit` 固定還原成 `SIG_DFL`。因為前面有 `is SIG_DFL` 的守門,結果一樣,但寫法不同。
- 補充:計劃〈依據來源〉有寫這個機制的依據(Semgrep 與 Python 官方 signal 文件),寫法合乎「新機制要記依據」的家規。
- ⚠ 鄰居裡沒有同功能的本體小工具可共用,所以不是造輪。
- 歸因:有證據的修復回歸。修前 grep `_so_hard_limit` 為 0。

不對齊共 4 條,其中 major 0 條。

## 三問

1. **分層與依賴方向:** 一致。
   - 新碼都在 `scripts/lumos` 的 `_so_` 區塊內,呼叫的是既有的 `_nodehome_cat_sizes`、`_nodehome_cat_blobs_capped`、`_git_timeout`、`_tg_*`。沒有倒灌,也沒有跨層直呼。
   - `_so_gate_line` 改成呼叫既有的 `_plan_sources_is_new(env, rr, rel, since=...)`(`scripts/lumos:15983`)。這是往對齊方向改,收掉了自己重算生效日的那段。

2. **命名與錯誤處理:** 大致一致,有兩點。
   - 常數、函式、例外的命名(`_SO_*`、`_so_*`、`_SoTimeUp`)跟 `_Ss*`、`_Secev*` 的風格相同。
   - 例外階層刻意用 `BaseException`,避免被 `except Exception` 吞掉。這點在 F4 的程式內已有說明。
   - `_so_scan_old` 與 `_so_scan_new` 新加的 `except Exception` 把錯誤轉成 `unchecked` 項目,不另印 stderr。這跟 `_so_gate_line` 原本「任何例外只印一行」同一路數,沒有分岔。

3. **第二種做法:** 沒有真的第二種做法。有三處小重複或分歧,即 F1、F2、F3,F4 是本體第一次用已有先例的做法。
   - F3 是三處裡最明顯的,因為它會讓同一支函式裡兩套判法結論相反。

## 修補鏡頭三問

- ① 原問題是否修好、② 修補處與相鄰路徑是否成立:本席只看架構對齊,沒有重跑功能面的輸入。
  - 唯一實際執行的是 F3 的路徑判斷對照,結果如上。
  - 改用 `_plan_sources_is_new` 這條,我只核對了簽名與呼叫方式,沒有跑兩版的輸出比對,所以未判定。
- ③ 新發現的同一案例在修前與修後各是什麼:F1、F2、F3、F4 的符號在修前都不存在(grep 為 0),所以都是修補新增的對齊問題,不是原有漏查。

## 固定席

- `lumos-cli-read`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`:這份改動沒碰 search 濾網、guard kill rc、re-inject、還原翻紅釘,不受影響。
- `bound-tests-gate`、`design-loop`、`pitfalls-code-loop`、`loop-convergence-recording`:新碼沒改 code-loop check、處置閘與 pitfalls 的程式路徑。
  - 修補在 `scripts/lumos` 與 `scripts/test_lumos.py` 的新增行不改既有函式的判斷。
  - 規格閘只多印一行,回傳碼不變。
  - 我沒有跑這些筆記的綁定測試,所以這是讀 diff 的判斷,不是實跑結果。

最高等級 minor。
