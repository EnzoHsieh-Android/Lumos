severity: minor

沒有附加段(派工詞沒有「lumos 自動附加」的圖譜節點段,也沒有「目標架構」段;機器附加的只有一句鏡頭超時說明,不是固定席)。

### F1
severity: minor
blocking: 否。省略尾註的位置和寫法跟鄰居不一致,但結構對,而且計劃寫了理由。

- 位置:`scripts/lumos` 的 `_spec_path_said`,約第 88157 到 88165 行。
- 問題:同檔最近的鄰居不是這樣寫省略。
  - 落點那一行寫「另有 M 篇落點沒列(只列前 20 篇)」,在 `scripts/lumos:88601`。
  - 只在提交裡的節點那一行寫「另有 N 篇連結的節點只在那個提交裡,沒列名(只列前 20 篇)」,在 `scripts/lumos:88658`。
  - 這兩處都是「總數寫在句首、括號寫常數上限」。
- 修補把兩行改成「總數寫行首、行尾接 …(只列前 k 支)」,k 是實際列出的支數,不是常數。
- 以後讀輸出的人會看到兩種「只列前」:一種寫上限常數,一種寫實際支數。
- 為什麼沒升 major:`_spec_path_said` 已經重用 `_LENS_SPEC_MAX_NAMED` 當門檻,名字也走 `_lens_spec_names_line`,沒有重寫輔助。
- 為什麼沒升 major:這裡要寫實際支數,是因為整行字數上限(`_SPEC_PATH_LINE_MAX`)會讓 k 小於 20。計劃和 `Systems/派工鏡頭.md` 都寫了這個理由,上一輪兩個數字對不起來就是這個原因。
- 佐證:`file: scripts/lumos:88601` 與 `file: scripts/lumos:88658`。

引句:「沒全列時行尾寫「…(只列前 k 支)」,k 是實際列出的支數(總數由呼叫端寫在開頭)」不能用,因為裡面有「」。改用下面這句。
引句:`k = min(len(names), _LENS_SPEC_MAX_NAMED)`

### 四問

1. **分層與依賴方向:對齊。**
   - 修補只動了 `scripts/lumos` 裡同一帶的輔助函式。
   - `_spec_path_said` 呼叫既有的 `_lens_spec_names_line`,方向跟 `scripts/lumos:88227` 一致,沒有跨層直呼。
   - 修補沒有新增依賴方向。
   - 引句:`return head + _lens_spec_names_line(names[:k], _SPEC_PATH_NAME_MAX)`

2. **命名與錯誤處理:大致對齊,有一條 minor(F1)。**
   - `_srcset_near_mods` 的第二個回傳值從計數 `n_in` 改成旗標 `any_in`,跟 `scripts/lumos:50804` 的 `any_detekt` 同一種命名,函式說明也寫了「有沒有任何一項」。
   - `_lens_spec_notes` 拿掉預設值後,唯一的呼叫端(`scripts/lumos:88837`)本來就用具名參數傳 `over`、`over_more`、`unknown`。我 grep `scripts/test_lumos.py` 沒有別的呼叫端,所以拿掉預設值是安全的。
   - `cmd_dispatch_lens_spec` 的 `dirs = _spec_path_dirs(root) if dirs is None else dirs`,寫法跟同檔的 `limit = _SECCELL_LIMIT if limit is None else limit`(`scripts/lumos:9217`)一致。
   - `_srcset_test_dir_cands` 的 `next((d for cm, d in cands if cm == mod), None)`,跟 `scripts/lumos:474`、`:5000` 等既有的 `next(…, None)` 寫法一致。
   - 順序由 `_srcset_test_dir_cands` 保證:外層按名字順序跑,同名字內 `sorted(rglob)`。函式說明已補上「照名字在設定裡的順序、同名字照路徑排」。
   - 引句:`return next((d for cm, d in cands if cm == mod), None)   # 清單已照名字順序排,第一個就是`
   - 引句:`near_mods, any_in = set(), False`

3. **有沒有引入第二種做法:沒有。**
   - 列幾個只在 `_spec_path_said` 一處決定,上限重用 `_LENS_SPEC_MAX_NAMED`。
   - 新的測試案例沿用同檔的 `check(...)`、`_spd_root`、`_gsm_pick`、`tree(...)`,檢查點用 "S3"、"S5" 前綴,跟既有案例同一套。
   - 引句:`列幾個只在 `_spec_path_said` 一處決定`

4. **落點合不合理:對齊。**
   - 行為說明寫進 `Systems/派工鏡頭.md`(派工鏡頭的家)和計劃本身,程式裡只留函式說明。
   - 補的說明沒有用反引號寫別人的檔。
   - `.lumos/lint-waivers.json` 多一筆 C901 放行,理由是簽名行多了 `dirs` 參數使告警指紋變了,跟同檔先前的放行格式一致。
   - 引句:`沒全列時行尾寫「…(只列前 k 支)」,k 是實際列出的支數;列幾個只在 `_spec_path_said` 一處決定。` 裡有「」與反引號,不適合當引句。改引這句:`每個名字最長取 120 個字(名字出口的長度參數`

不對齊共 1 條,其中 major 0 條。

最嚴重等級 minor,blocking 共 0 條。
