severity: major

沒有附加段(派工詞尾端沒有固定席節點段)。

## 查證摘要
- 修補(a)到(c)本身沒帶進新錯。三條正規式、`_spec_path_unknown`、`dirs` 參數都照設計運作。
- 測試有一個具體洞:改壞「超過上限那一行」的列名門檻,測試照綠(F1)。
- 另有兩處文字小問題(F2、F3)。

查證方式:在 `git clone` 複本裡實際叫函式、逐處改壞跑 `t_spec_path_top_dirs`、`t_spec_path_shared`、`t_spec_path_skipped_said`。複本已按派工詞的字面指令刪掉。

**修補鏡頭**
- `./`、`././`、`./././` 前綴三條正規式都收成不帶 `./` 的路徑。
- 這些寫法三條都不收:`../app/x.kt`、`.../app/x.kt`、`a/./app/x.kt`、`/./app/x.kt`、`.//app/x.kt`、`x./app/x.kt`、`中文./app/x.kt`、`~/./app/x.kt`。
- `./app/../../outside.kt` 與經符號連結繞到專案外的 `./core/up/outside.kt`,在 `_lens_spec_code_files` 都被 `_lens_spec_file_here` 擋下。
- `_spec_path_unknown` 與正規式沒有出現「兩邊都不收也不列」的合理寫法。只有 `.//zz/a.kt` 這種雙斜線寫法兩邊都不處理,屬極端寫法。
- 12 萬字最壞輸入量過(一長串 `./`、反引號接 `./`、`../` 重複、全是點、`./app/` 重複):每種都在 0.17 秒以內,沒有平方級。
- 不傳 `dirs`(計劃讀不到或不在 git 專案)時,`_dispatch_lens_spec_with_arch` 與 `cmd_dispatch_lens_spec` 都不丟例外。

**逐處改壞**

| 改壞 | 結果 |
|---|---|
| 裸路徑、反引號、接手視圖三條的 `./` 前綴各拿掉 | `top_dirs` 紅(兩條反引號的只有它紅) |
| 拿掉 `(?<!\.)` | `top_dirs` 紅 |
| `./` 改成只去一層(裸路徑與反引號各一處) | 都紅 |
| `while` 改 `if`、`<=` 改 `<`、拿掉 `or k == 1` | `skipped_said` 紅 |
| 尾註數字加一、尾註永遠加 | `skipped_said` 紅 |
| `dirs` 不往下傳、arch 不傳 dirs、外層 `rd.get("root")` 關掉、忽略 `dirs` 參數 | `shared` 紅 |
| NFC 去重拿掉、`names[:MAX]` 取消、`range` 起點少一、空 names 回傳改壞、`names[:k]` 少一 | `skipped_said` 紅 |
| 超過上限那行 `shown` 門檻 `> 20` 改 `> 21` | 三支全綠(F1) |
| 認不得那行 `shown` 門檻 `> 20` 改 `>= 20` 或 `> 21` | 三支全綠(F1) |

**回歸**:修補差異裡被改掉的既有斷言有三條,都是行為真的改了、不是放寬。
- `./a/b.kt` 改成 `./app/b.kt`,因為 `./<認不得>` 現在會列出來。
- `_spec_path_unknown` 的第一句說明跟著改。
- 整行上限的斷言從「≤1501 且以…結尾」改成「整名列或不列、寫明幾支沒列」。

## F1
severity: major
blocking: 是,測試抓不住具體的錯(實際改壞、三支測試照綠)。

檔案:`scripts/lumos` 的 `_spec_path_over_line` 與 `_spec_path_unknown_line`;測試在 `scripts/test_lumos.py` 的 `t_spec_path_skipped_said`。

- 改壞一(`_spec_path_over_line`):`> _LENS_SPEC_MAX_NAMED` 改成 `> _LENS_SPEC_MAX_NAMED + 1`。
- 改壞二(`_spec_path_unknown_line`):同一個門檻改成 `+ 1`,或改成 `>=`。
- 三支測試全部 `passed, 0 failed`。
- 改壞一的行為錯誤:剛好 21 支時印「另有 21 支…」卻只列 20 個名字,也沒有「列前 20 支」那句。
- 改壞二的行為錯誤:剛好 20 支時多印一句「(共 20 支,列前 20 支)」。
- 原因:測試只用 25 支驗「列前 20 支」,從沒驗過 20、21 這個分界。
- 這個分界不是這次修補新寫的,但尾註新增的那段邏輯依賴它,而且計劃的逐道改壞清單宣稱涵蓋這兩行。

引句:「+    shown = f"(列前 {_LENS_SPEC_MAX_NAMED} 支)" if len(over) > _LENS_SPEC_MAX_NAMED else """
引句:「+    shown = f"(共 {len(unknown)} 支,列前 {_LENS_SPEC_MAX_NAMED} 支)" if len(unknown) > _LENS_SPEC_MAX_NAMED else """

## F2
severity: minor
blocking: 否,輸出是讀得懂的,只是數字互相對不上。

檔案:`scripts/lumos` 的 `_spec_path_said`。

- 重現:25 支各含 110 個 ESC 的認不得名字呼叫 `_spec_path_unknown_line`。
- 輸出是「(共 25 支,列前 20 支):‹…›…(這一行放不下,後面 18 支沒列)」,實際只列了 2 個名字。
- 「列前 20 支」與實際列 2 支矛盾。
- 「後面 18 支沒列」是從 20 往後算,總共沒列的是 23 支,讀者算不出 25。
- 原因:`_spec_path_said` 先用 `names[:_LENS_SPEC_MAX_NAMED]` 截到 20,尾註的 N 就只相對於那 20 支。
- 超過上限那一行同樣:25 支寬名字時印出「列前 20 支」、實際列 1 支、「後面 19 支沒列」。
- 計劃與 `Systems/派工鏡頭` 的說法只寫「少列、行尾寫明後面幾支沒列」,沒交代這個基準。

引句:「+    names = names[:_LENS_SPEC_MAX_NAMED]」
引句:「+            return line + (f"…(這一行放不下,後面 {len(names) - k} 支沒列)" if k < len(names) else "")」

## F3
severity: minor
blocking: 否,文件措辭與計數不符。

- 計劃〈實作紀錄〉寫「預期值表多九列」。實際相對上一版:新增 8 列(`./zz`、專案根 `app/a.kt`、開頭清單 `app`/`core`、NFC、六個萬用字元、206 支、提交寫法、符號連結),另有 2 列只是改寫(`./a/b.kt` 改 `./app/b.kt`、ESC 那列)。
- `r2-repair.patch` 裡 `^+| S` 是 10 行、`^-| S` 是 2 行,差 8。
- `_spec_path_said` 的說明寫「一個名字跳脫後最長約 `_SPEC_PATH_NAME_MAX × 6` 字」。實測 120 個非基本平面字元(如 U+E0020)跳脫成 `\U000e0020` 共 10 字,最長約 ×10。結論「第一個名字一定放得下」仍成立:單名 130 個該字元的行長 1215。
- 計劃〈做法〉那句「`cmd_dispatch_lens_spec`、接手視圖的指令入口各算一次 `_spec_path_dirs(root)`」沒提 `cmd_dispatch_lens_spec` 現在多了 `dirs` 參數,外層傳進來時它不再自己算。

引句:「+  - 文件四條:見各篇改動;預期值表多九列。」
引句:「+    ★以整個名字為單位少列★(不從中間切:切在名字裡會把收尾標記或跳脫序列切一半),行尾寫明幾支沒列。第一個名字一定列」(原文有「」,實際引用取下一行:`    (一個名字跳脫後最長約 _SPEC_PATH_NAME_MAX × 6 字,放得下)。"""`)

佐證:file: `scripts/lumos:88176` `_spec_path_unknown_line` 的 `shown` 門檻與 `_spec_path_said` 的名字截斷在複本實測確認。

最嚴重等級 major,blocking 共 1 條(F1)。
