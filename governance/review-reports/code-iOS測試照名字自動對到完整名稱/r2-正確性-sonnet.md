severity: major

### F1 兩支測試各帶一個含單邊括號的正規式字面值時,前面的測試(連中間的一般測試)會從清單消失

severity: major
blocking: 是

引句:「限長外的原始字串、裡面有單獨引號的正規式字面這類寫法,以前認得的不能變成認不得。」

依據: repro: 在複本上用 `discover_test_methods` 掃一支檔,比對分支起點 `ea74fa07e` 與修後 `51462007b`

```
AppTests/T.swift:
import Testing
@Test(arguments: [/\(/]) func openParen(x: R) {}
@Test func middle() {}
@Test(arguments: [/\)/]) func closeParen(x: R) {}

discover 514: ['closeParen']
discover ea74: ['middle', 'openParen']
(只抽樣式:309ce51cb 也是 ['closeParen'])
```

- **原因**:巢狀括號那一支把 `/\(/` 裡的 `(` 當成真的左括號。它一路往後吃,吃到後面 `/\)/` 的 `)` 才配平,所以配對「成功」,退路根本不會啟動。
- **後果**:中間完全沒用正規式的 `middle` 也認不出來。合約綁它時會被判成不是真的測試,推送被擋。這個方向是誤擋,不是假綠。
- **與宣稱不符**:程式註解、問題單和這次的目的都說「以前認得的不能變成認不得」。計劃〈不做〉只說帶正規式字面值的那一支不認,沒說鄰居會一起消失。
- **修法方向**:巢狀括號那一支吃到的內容裡不准再出現 `@Test`(或 `func`),碰到就放棄、走退路。
- 歸因:有證據的原有漏查(修前 309 與修後 514 結果相同,分支起點認得;這次的退路沒蓋到它)

### F2 拿掉 `_profile_copy` 的 re.S,相關測試照樣全綠

severity: minor
blocking: 否

引句:「prof["method_re"] = _lazy_re(prof["method_re"], re.S)」

依據: repro: 把 `re.S` 拿掉後跑 `-k t_swift_test_re_forms`、`-k t_swift_profile_discovery`、`-k t_swift_walk`

```
67 passed, 0 failed / 8 passed, 0 failed / 44 passed, 0 failed
輸入 '@Test("""\npay (x) \\\nmore\n""") func a() {}'
有 re.S: ['a']    無 re.S: []
```

- **缺口**:多行字串用行尾反斜線接行、裡面又有括號時,要靠 `re.S` 才認得。沒有測試守著這個旗標。
- **影響**:這種寫法少見。
- 歸因:未判定(修前是直接帶 `re.S` 編,這次搬到取副本時;修前有沒有測試守著,我沒有驗)

### F3 〈不做〉說「含括號的正規式字面值」不認,實際上只有一部分不認

severity: minor
blocking: 否

引句:「引數裡有含括號的正規式字面值、泛型參數裡有函式型別」

依據: repro: `@Test(arguments: [/\(/]) func regexOpen(x: R) {}` 在修前認不得 `[]`,修後認得 `['regexOpen']`

- **不精確處**:退路加上後,只有左括號的 `/\(/` 已經認得;只有右括號的 `/\)/` 仍不認。這句沒跟著改。
- **漏寫**:它也沒提 F1 那種「連鄰居一起不見」的情況。
- 歸因:有證據的原有漏查(文字沒跟上修補後的行為)

### F4 手冊給的轉接指令少了兩個必填參數,照抄會直接失敗

severity: minor
blocking: 否

引句:「只跑綁的那幾支用 `lumos xcodebuild-test --test {method}`,它自己把方法名對到 Xcode 要的完整名稱」

依據: repro: `python3.14 scripts/lumos xcodebuild-test --test testPay`

```
擋下:少了必須要給的 --scheme, --destination。
擋下:xcodebuild-test 沒跑成:參數給錯(...)
rc=2
```

- **失敗情境**:使用者把這一段抄進 `run_cmd`,每次都回 2。
- **另一處不一致**:這裡寫 `lumos`,同一份手冊的設定範例與計劃要求用 `{LUMOS}`,因為全機安裝的那一份可能是舊版。
- **為何列小**:同一份手冊前面有完整範例,而且結果是明確報錯,不會假綠。
- 歸因:有證據的修復回歸(這段文字是本次修補新增的)

## 三問

**① 原問題修好了嗎?** 在我試的案例上修好了。指令是同一支小腳本分別載入 `309ce51cb` 與 `51462007b`:

| 案例 | 修前 | 修後 |
|---|---|---|
| 多行原始字串 `rawMulti` | 認不得 | 認得 |
| 1100 字原始字串 `rawLong` | 認不得 | 認得 |
| `2026-12-24 10:12:33: error: net down` | 當成編譯錯誤 | 不當 |
| `/a/T.swift:3:1: error: x` | 當成編譯錯誤 | 當成編譯錯誤 |

舊版 Python 用 `/usr/bin/python3`(3.9.6)實跑:

| 3.9 上 | 修前 | 修後 |
|---|---|---|
| 載入主程式 | 成功 | 成功 |
| 取 swift 設定 | 成功 | `error multiple repeat at position 27` |

取 swift 設定失敗是修後的行為改變。我沒找到用舊版直譯器走到這一步的呼叫端(`push_queue.py` 只用信任檢查,掛鉤不 import 主程式),所以沒列成發現。

**② 修補處的正常、錯誤與相鄰路徑仍成立嗎?** 我查到的部分成立,F1 除外。
- **測試子集**:`-k t_xcodebuild_test_` 108 過 0 敗,`-k t_run_cmd_lumos_token` 11 過,`-k module_level_regex` 4 過。`t_swift_` 299 過 1 敗,`t_note_shape` 325 過 1 敗;兩個失敗都是我的複本缺檔(`.lumos/config.json`、`.github/workflows/ci.yml`)造成的。
- **設定表**:直接讀 `TEST_PROFILES` 原件的地方只讀副檔名與資料夾,沒有拿到未編字串的路徑。
- **`name_filter="swift"`**:其他讀這個欄位的地方都只比對是不是字串標題型或正規式型,行為與原預設值相同。
- **效能**:我造的未關括號、引號、原始字串輸入(最大約 38 萬字)都隨長度線性成長,最慢 0.68 秒。測試裡最慢的案例 0.69 秒,門檻 2 秒。
- **改壞測試**:拿掉退路、退路上限縮小、原始字串順序對調、拿掉 `name_filter`、拿掉時間排除、兩處取副本改回、別的測試格式也看 `swift test`、支數改印選到數,都會紅。
- **例外**:`_ns_tr_profile` 改回原寫法照綠,但它在唯一呼叫端拿到的是已展開的設定,走不到那一支,沒列。
- **未驗**:沒在 Linux 或沒裝 Xcode 的機器上跑,CI 上會不會紅或略過未判定。

**③ 新發現的案例修前修後各是什麼?**

| 案例 | 分支起點 | 修前 | 修後 |
|---|---|---|---|
| F1 三支測試 | 認得 `openParen`、`middle` | 只認 `closeParen` | 只認 `closeParen` |
| F2 接行字串 | 未測 | 未測 | 有 `re.S` 認得、沒有就認不得 |
| F3 `/\(/` 單支 | 認得 | 認不得 | 認得 |
| F4 缺參數 | 子命令不存在 | 未測 | rc=2 |

固定席筆記這次沒附上(鏡頭計算超時),也沒有附角色卡,兩項略過。實驗目錄 `/tmp/lumos-seat-work/code-iOS測試照名字自動對到完整名稱/正確性-sonnet` 已刪除,repo 沒有改動任何檔。
