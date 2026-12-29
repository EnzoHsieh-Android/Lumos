severity: major

兩條發現都是同一類問題:審查員看不到的程式,記通過時卻算看過。兩條都要投稿者刻意佈置,平常操作不會意外踩到。F1 材料與指令輸出都完全沒提那支檔;F2 會列出檔名,但內容藏起來。

## F1 放在「名字像帳本的資料夾」裡的程式不進材料,判定卻算看過
severity: major
blocking: 是
引句:「main = [f for f in changes if f not in in_box and f not in clash]」
依據:`scripts/review_cover.py` 的 `_print`(整棵樹那一段用 `:(top,exclude,glob)` 扣掉紀錄清單);`scripts/lumos` 的 `_REVIEW_COVER_RECORDS` 與 `is_record`
歸因:有證據的原有漏查(修前 0cf9a4fa 與修後 47b26517 結果相同)

**原因**
- git 的排除路徑寫法遇到同名的資料夾,會把整個資料夾一起扣掉。
- 判定端的 `is_record` 是整串比對,不認為 `docs/.kill-log.jsonl/evil.py` 是紀錄,所以把它當一般檔。
- 兩邊說法不一致。重新產生的材料一字不差,因此判定回「都看過」。

**攻擊路徑**
- 誰:外部投稿者。
- 從哪裡:提交一個名叫 `docs/.ci-log.jsonl/`、`docs/.kill-log.jsonl/`、`docs/.usage-log.jsonl/` 或 `docs/.escape-log.jsonl/` 的資料夾(清單裡六個固定檔名,只要該路徑還不是檔案)。本 repo 目前沒有 `docs/.ci-log.jsonl`。
- 送什麼:裡面放任意程式檔。
- 拿到什麼:材料沒有這支檔,指令也沒有列出它,一輪審完 `code-loop pass` 直接記通過。要讓它被執行,還需要別處引用它或工具掃到它,這一步我沒驗。

**重現**(在複本裡用 `_Cov` 小專案,一支臨時探針)
- 加入 `docs/.kill-log.jsonl/evil.py` 與 `docs/.usage-log.jsonl/run.sh`,內容是 `steal_secrets()`。
- `freeze` 回 0,材料裡沒有這兩支。
- `judge` 回 `('seen', {})`,`pass` 回 0。修前修後輸出相同。
- `docs/.ledger/k/a.jsonl/evil.py` 與 `governance/replay/k/verdict.json/evil.py` 有印出來,所以只有固定檔名那幾個中招。

**相鄰的死路**
- 審完之後才加這支檔:判定回 `unseen` 並點名它。
- 但 `freeze --from <看過的版本>` 回「沒有任何改動要看,不用凍」,照印的指令走不通。
- 改成整份重凍,材料照樣沒有它,回到上面的放行。

**修法方向**:整棵樹那段不要用 glob 排除紀錄。改成只把實際變動到、判定也略過的那幾支檔,逐支放進 literal 排除清單,並補一支「紀錄同名資料夾」的測試。literal 排除同樣有資料夾前綴效果,所以清單裡只能放真的是檔案的路徑。

## F2 本輪新增的「影片」判法,把原本印得出的小程式檔藏起來
severity: minor
blocking: 否
引句:「if not (coded or "text" in kinds or (f in code and "bin" in kinds)):」
依據:`scripts/review_cover.py` 的 `_kind` 與 `_opaque`
歸因:有證據的修復回歸

**條件**
- 新的程式檔至少 940 位元組,解不開 UTF-8,每 188 位元組開頭是 `G`(JS、Python 裡 `G=1` 是合法敘述,其餘位置可塞在註解裡)。
- 再讓 git 當它是二進位(註解裡一個空字元,或用屬性檔標記)。
- 修前只有超過 1 MiB 才可能藏;現在任何大小都藏。

**攻擊路徑**
- 誰:外部投稿者。
- 從哪裡:新增一支 `.js`。
- 送什麼:照上面格式排過的惡意程式。
- 拿到什麼:材料只有 `Binary files differ`,記通過照樣回 0。

**兩版同一案例**(`evil.js`,約 1.5 KB,payload 是 `eval(payload_from_net)`)

| 版本 | 材料看得到 payload | `pass` |
|---|---|---|
| 修前 0cf9a4fa | 看得到 | 回 0 |
| 修後 47b26517 | 看不到 | 回 0 |

修後的凍結與記通過輸出都有列「這些檔席只看得到有變:evil.js」,不是全無痕跡,加上要刻意排版,所以我列 minor。編排者若認定投稿者刻意偽裝也在威脅範圍內,應升級。

**修法方向**:影片例外加上大小下限,例如只有超過 `BLOB_MAX` 才適用。小檔印出來沒有審不完的問題。

## 三問

**① 上一輪三組問題的修復效果**

我拿修後的測試跑舊的 `lumos` 加 `review_cover.py`,再跑修後版本。

| 組 | 測試 | 舊碼 | 新碼 | 判定 |
|---|---|---|---|---|
| G1 大程式檔被藏 | `t_cover_freeze_shows_big_code` | 紅 7 條 | 8 過 | 測試列的案例已修好,但帶出 F2 |
| G2 印出的指令凍不出東西 | `t_cover_recheck_names_files` | 紅 1 條 | 9 過 | 只多帳本的案例已修好 |
| G3 材料與判定說法不一致 | `t_cover_freeze_skips_records` | 紅 2 條 | 10 過 | 捷徑與可執行檔已修好;同一類的不一致還有 F1 |
| 相對的 `--repo .` | `t_cover_record_needs_spec` | `--repo .` 那條紅 | 該條過 | 已修好 |

`t_cover_record_needs_spec` 在我的環境有假紅:暫存路徑含中文,印出的 `--repo` 帶引號,測試用 `.split()` 不脫引號。
- 原樣跑:修後紅 2 條。
- 在複本改用 `shlex.split` 後:修後剩 1 條紅(「再問一次印同一句」,同樣因為比對字串沒帶引號),修前多紅一條 `--repo .`。
- 這支在無中文路徑下是否全綠,我沒驗。

**② 正常、錯誤與相鄰路徑**
- `t_cover_grace_window`(15 過)與 `t_cover_freeze_shows_hidden`(18 過)在修後通過;後者舊碼也是 18 過,屬保留案例。
- 生效日常數改成 2026-12-29,所以今天(12-27)這道擋還沒生效,和計劃寫的「不早於合進主線的隔天」一致。
- `review_cover.py` 與測試檔的 sha256 和錨點紀錄、`_REVIEW_COVER_DIGEST` 相符。
- 未驗:整套測試、撞到的檔那條路、超過 500 支時的逐檔路徑。

**③ 新發現在兩版的結果**:F1 兩版相同;F2 修前看得到、修後看不到。

## 其他類別
- **提示注入**:已看,無。本次印指令的參數仍有加引號。
- **讀寫與執行越界、密鑰**:除 F1、F2 外,已看,無。
- **證據包**:`E7e13cb93ef52`(資源)與五題棧別題不屬資安鏡頭,不報。併發類判範圍外。
- **順帶一句(不屬資安,只讀程式推得,沒實跑)**:`_opaque` 現在只要舊版是文字,新版就算是超大二進位也會用 `--text` 整支印出。計劃寫的是「只看得到有變」,建議資源席或正確性席確認。

我的臨時目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/資安-sonnet` 已刪。原工作目錄只讀不寫,`git status` 和開場時的狀態相比沒有我造成的改動。
