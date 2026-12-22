severity: minor

## F1 `_fr_diff_py_paths` 另寫了一份 name-status -z 解析

severity: minor
blocking: 否

引句:「toks = raw.decode("utf-8", errors="surrogateescape").split("\0")」

file: `scripts/lumos:55755`

- **位置**:`check --diff` 走到 `_fr_check_diff`,再進 `_fr_diff_py_paths`。它自己切 `\0`,並自己判 R、C 要吃兩個路徑。
- **專案既有做法**:共用的 `_nodehome_name_status(raw, norm=False)`(`scripts/lumos:63426`)解析同一種輸出,而且保留 git 原樣路徑。
- **鄰居怎麼做**:存量漂移那段(約 `scripts/lumos:77016`)的說明寫明,改用共用解析,因為「原本手刻第二份」曾被架構對齊席指出。
- **實際行為**:我在含改名(中文且有空白的檔名)、刪除、無副檔名腳本的臨時 repo 上,用共用解析重組出同樣的分組,結果相同。我沒有找到行為差異。
- **維護風險**:git 狀態字母的判讀多一處要跟著改。
- **建議**:用 `paths, src, _ = _nodehome_name_status(raw, norm=False)` 重組 `(舊, 新)`。取差異那行的 `_ns_git` 與 `_NS_RENAME_ARGS` 已經是共用的,不用動。
- **等級說明**:派工的錨把「第二種做法」列為重大。我講不出具體的行為失敗,所以照「附不出重現就降一級」列為 minor,請編排者裁。
- **歸因**:有證據的修復回歸。這是本輪修補新加的結構問題,不是行為回歸。`git show <提交>:scripts/lumos | grep -c _fr_diff_py_paths` 在 214c70c5 得 0,在 34888c5b6 得 3。

依據: repro: `python3.14 <臨時目錄>/eq.py <34888c5b6 的副本> <臨時 repo>`(腳本比對 `_fr_diff_py_paths` 與用 `_nodehome_name_status` 重組的結果)
```
hand   [('d.py',), ('old.py', '中 文.py'), ('tool',)]
shared [('d.py',), ('old.py', '中 文.py'), ('tool',)]
equal True
```

## 逐條判定

**⚠ 交編排者(鄰居本身不一致,不計入不對齊)**
- `_fr_load_helpers` 自己讀 `.lumos/config.json`。專案有 `_config_block`(`scripts/lumos:94692`),但 `_fix_check_config`(`scripts/lumos:29071`)也是自己讀,而且 `_config_block` 分不出「沒有檔」和「讀不了」。
- `_fr_read_head` 跟 `_ss_read_text`(`scripts/lumos:68915`)幾乎一樣,差別是失敗時回 None 或空字串。後者屬秘密掃描那一族,專案各處本來就各自做有界讀檔。

**證據包**
- `Ecc29e1834fae`(資源,第 54855 行):誤報。該行的 `open` 在 `with` 裡。

**新增殘留**
- 鏡頭沒算出來,我自己查了 `359309ad3..34888c5b6`:`governance/residual-index.json` 沒有改動,治理帳新增行裡沒有 `residual-ask`。
- 所以沒有要逐條回答的問答,換編號重問與第二代理的問題不適用。

**固定席合約**
- search 排除規則、guard kill、處置閘第五步、重注入:這份差異的程式部分沒有碰到這些路徑。這是讀差異判的,沒有跑它們的測試。
- 合約測試閘:沒有改到。
- 測試假綠形態:新測試放到修前版本上會紅,見三問第 ① 問。
- 外部差異程式守衛:`t_lumos_content_diffs` 子集 87 過 0 敗。新加的 git diff 呼叫有帶 `--no-ext-diff` 與 `--no-textconv`。

最高等級是 minor。

## 三問

### 架構對齊三問

1. **分層與依賴方向:一致。**
   - `_fr_range_ends`(`scripts/lumos` 約 55766)現在走 `_lens_range_ok`(88342)、`_range_start_sha`(88923)、`_lens_full_sha`(88912),跟 `_choice_range`(約 100328)和 `cmd_test_guard`(約 72132)同一套。
   - 差異讀取走 `_ns_git`、`_ns_diff`,內容走 `_nodehome_cat_sizes`、`_nodehome_cat_blobs_capped`。
   - 寫帳走 `_escape_log_guard`(24381)與 `_jsonl_append_verified`。
   - 沒有看到跨層直呼。
2. **命名與錯誤處理:一致。**
   - `_fr_`、`cmd_` 前綴,rc 0/2,stderr 的「擋下:」字樣都照舊。
   - 一個小差別:`_fr` 收單一起點並補成 `..HEAD`,`_choice_range` 只收 `A..B`。這個簡寫修前就有,說明字串也寫明了,不列。
3. **第二種做法:有一處**,即 F1。`tokenize` 串流計數在專案裡是新做法,但我沒找到既有的同功能函式。

### 修補鏡頭三問

兩版是修前 214c70c5 與修後 34888c5b6。

**① 原問題的修復效果**
- 把修後的測試檔放到修前版本跑 `-k finding_rules`:228 過、31 敗,其中含 2 支逾時。修後版本 260 過、0 敗。
- 紅掉的案例包括:
  - 空樹縮寫起點
  - 兩條分支都讀 json
  - 決策帳資料夾是捷徑
  - 沒檢查任何檔卻印「沒有命中」
  - 粗體、引用、勾選框等標記寫法
  - 標題比對逾時
  - 語法單元計數提早停
  - 差異只取 Python 檔與分批讀取
- 另用命令列對照空樹 8 碼縮寫:修前 rc 2「認不得」,修後 rc 0 且檢查了 2 支。

**② 正常、錯誤與相鄰路徑**
- **正常路徑**:`HEAD~1..HEAD` 在兩版都是 rc 0、沒有命中。修後另外印出「檢查了 1 支」。
- **既有案例**:修前通過 228 條,修後 260 條全過。我沒有逐條比對兩邊的案例名單。
- **行為改變**:`HEAD~1...HEAD` 修前 rc 0,修後 rc 2 擋下。這跟 `_lens_range_ok` 的鄰居一致,屬收緊。
- **未判定**:`_escape_log_guard` 改了之後,逃逸帳其他呼叫端的測試我沒有跑。

**③ 新發現在修前、修後的結果**
- F1:修前沒有這個函式,修後有,歸因見上。

不對齊共 1 條,其中 major 0 條。
