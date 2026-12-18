severity: clean

沒有附加段。

這一輪的修補(`r4-repair.patch`)我沒找到它自己帶進的錯,也沒找到新測試守不住的洞。上一輪點到的三件事都改對了。

**(1) 修補鏡頭**

- **`_first` 的挑法。**
  - 上上版(`paths3-r2-before`)是 `sorted(..., key=(順位, str(路徑)))[0]`,這版是 `min(..., key=(順位, str(路徑)))`。鍵一樣、路徑字串各不相同,所以兩者挑到的永遠是同一個,跟 `rglob` 的列出順序無關。
  - 別名 `app-x` 回 `app-x/src/test`,別名 `appz` 回 `app/src/test`。這是因為 `-` 的碼位小於 `/`,`z` 的碼位大於 `/`。
  - 回傳的是別名路徑本身,不是解開後的真路徑。這個行為上上版就有,不是這次新增的。
- **`_srcset_test_dir_cands` 拿掉 `sorted`。**
  - 它只有一個呼叫端,在 `_detect_test_dir_srcset`。
  - 那邊用到順序的地方只有 `_first`(已自己比鍵)、`mods`(集合)和 `names_all`(自己 `sorted`)。沒有別的使用者依賴順序。
- **`_spec_path_said` 的 `line(k)`。**
  - 我在複本裡實際叫函式,名字是 `zz{i}/` 接 110 個 ESC 再接 `.kt`,開頭是 `頭:`。
  - 名字數 0 回 2 字(只有開頭)。名字數 1 回 671 字,名字數 2 回 1342 字。名字數 20、21、200 都回 1352 字、列 2 支、尾註「只列前 2 支」。200 個超寬名字的耗時約 0.008 秒。
  - 開頭 1600 字、k 降到 1 時,整行是 2279 字。這是設計:第一個名字一定列,函式說明有寫。
  - 我另外隨機跑了 3000 組(開頭 0 到 1450 字、名字數 2 到 20、長短混合),每組都不超過 1500 字(k 大於 1 時),也都是最大可列數。尾註有無不會讓判斷來回跳,因為迴圈是由大往小找第一個放得下的 k。

**(2) 改壞測試**

在複本裡各改壞一次,再跑對應的單一測試。每一種都至少有一個斷言翻紅,沒有照綠的。

| 改壞法 | 測試 | 結果 |
|---|---|---|
| `min` 改 `max` | `t_guard_scaffold_module_dir` | 7 條紅 |
| 鍵拿掉 `c[0]` | `t_guard_scaffold_module_dir` | 1 條紅 |
| 鍵拿掉 `str(c[2])` | `t_guard_scaffold_module_dir` | 1 條紅 |
| `c[1] == mod` 改 `!=` | `t_guard_scaffold_module_dir` | 25 條紅 |
| 鍵的字串比改成 `Path.parts` | `t_guard_scaffold_module_dir` | 1 條紅 |
| `len(line(k)) >` 改 `>=` | `t_spec_path_skipped_said` | 1 條紅 |
| `k > 1` 改 `k > 0` | `t_spec_path_skipped_said` | 1 條紅 |
| `k -= 1` 改 `k -= 2` | `t_spec_path_skipped_said` | 2 條紅 |
| 尾註條件 `k < len(names)` 改 `<=` | `t_spec_path_skipped_said` | 5 條紅 |
| 迴圈改回只算開頭加名字 | `t_spec_path_skipped_said` | 1 條紅 |
| 尾註條件改成永遠不加 | `t_spec_path_skipped_said` | 9 條紅 |
| 不限 20 個名字(`k` 初值改成 `len(names)`) | `t_spec_path_skipped_said` | 4 條紅 |

這 12 種都沒有超時。未改壞時兩支測試各是 43 條、37 條全過。

**(3) 回歸**

- 兩處斷言從 1530 收緊到 1500,是行為真的變嚴。行尾「只列前 k 支」那句現在也算進上限,所以斷言上限跟著降。改壞「迴圈只算開頭加名字」會讓其中一條翻紅,可見它守得住。
- 另一處從「名字那段」改成整行(`len(names_part) < len(line) <= 1500`),也是收緊,不是放寬。

**(4) 說明文字對得上程式**

- 計劃預期值表新增兩列:
  - 「前兩個名字剛好 1500 字、後面還有第三個」→「只列第一個名字、行尾寫只列前 1 支」,對得上 `t_spec_path_skipped_said` 新加的那個案例。
  - 別名 `app-x`、`appz` 兩種結果,對得上測試實際回的值。
- 〈實作紀錄〉代碼審第三輪那一段,以及 `Systems/派工鏡頭.md` 改成「整行(開頭、名字、行尾那句)」的那句,都跟 `_SPEC_PATH_LINE_MAX` 的註解與 `_spec_path_said` 的行為一致。

**引句(都出自 `r4-snapshot.patch`)**

引句:「min(hit, key=lambda c: (c[0], str(c[2])))[2] if hit else None」
引句:「while k > 1 and len(line(k)) > _SPEC_PATH_LINE_MAX:」
引句:「行尾寫實際支數、不照鄰近兩行「(只列前 20 篇)」寫常數」這句含「」,改引:「這裡整行上限會讓實際列的少於 20,寫常數會跟看到的對不起來。」
引句:「cands.append((k, "/".join(parts[:i - 1]), d))」

**佐證**

- file: `scripts/lumos:30968`:`_srcset_test_dir_cands` 只有這一個呼叫端。
- file: `scripts/lumos:88159`:`_spec_path_said` 的整行長度演算。

我的臨時目錄已刪(`/tmp/lumos-seat-work/code-路徑開頭與測試對應跟著模組走/正確性-sonnet`,以及我放在上一層的幾支暫存檔)。

最嚴重等級:clean,blocking 共 0 條。
