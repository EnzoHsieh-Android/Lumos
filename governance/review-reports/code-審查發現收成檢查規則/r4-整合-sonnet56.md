severity: major

## F1 「--diff 不再只解析改到的區塊」這半條,測試擋不住改回去
severity: major
blocking: 是
引句:「翻紅釘:不數語法單元 → 前兩條紅;--diff 時還去挑改到的區塊 → 第二條紅;數完整支才判 → 最後一條紅。」
file: `scripts/test_lumos.py:228251`

- **哪個輸入**:`t_finding_rules_token_cap` 的 `--diff` 案例,填充用的是 200 行 `x{i} = {i}`。
- **走到哪一段**:舊版「只解析改到的區塊」會把頂層常數指派一起留下,挑出來的內容有 824 個語法單元,仍超過上限 60,所以一樣列進「沒檢查」。
- **壞在哪**:把部分解析整套放回去,第二條斷言照樣綠。條款 S18「`--diff` 也列進沒檢查」和這次修補要擋的錯,都沒有測試守著;docstring 寫的「→ 第二條紅」是假的。
- **修法方向**:填充改成不會被保留的頂層陳述,例如一串函式定義。
- **歸因**:有證據的修復回歸(這條斷言和翻紅宣稱是本次修補新增的)。
- **兩版查證**:用 34888c5b6 的測試搭 214c70c5 的 `scripts/lumos`(就是「還去挑區塊」的版本),`--diff` 那條仍然通過。修後版本 `-k finding_rules` 260 條全過。

依據: repro: `python3.14 scripts/test_lumos.py -k finding_rules_token_cap`(34888c5b6 的工作樹,`scripts/lumos` 換成 214c70c5 版),以及直接呼叫該版 `_fr_check_source(..., changed={4})` 比較兩種填充
```
  ✓ S18 超過語法單元上限:給路徑時列進沒檢查並講上限
  ✓ S18 超過上限:--diff 一樣列進沒檢查(不只解析改到的區塊)
  ✗ S18 數語法單元到上限加一就停(不斷完整支)  824
2 passed, 1 failed

測試現用填充(頂層常數指派) hits= [] skipped= ['改到的頂層區塊合計語法單元 824 個,']
改用函式當填充 hits= [4] skipped= []
```

## F2 計劃〈範圍〉第 8 項還在描述已經拿掉的部分解析
severity: minor
blocking: 否
引句:「帶 `--diff` 時語法單元超過上限就只解析碰到改到的行的頂層陳述」
file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:124`

- **實際行為**:超過上限一律列進「沒檢查」。實跑 `check --diff 4b825dc..HEAD`,`scripts/test_lumos.py` 就列在沒檢查。
- **同檔自相矛盾**:S18、預期值表、〈天花板〉、REVISIT 都寫「已否決」,只有第 8 項沒改。接手的人照第 8 項會以為大檔的改動有查到,或把那段「補回來」;配上 F1,補回來測試也不會紅。
- **同一段另一處錯**:「副檔名不是 `.py` 的不讀內容、直接當成不是 Python」跟同段「沒有副檔名而第一行是 python shebang」矛盾。程式 `_fr_py_candidate` 會讀沒副檔名的檔。
- **歸因**:部分解析那句是有證據的修復回歸(214c70c5 的程式有這個行為,那時文件是對的)。副檔名那句是有證據的原有漏查(214c70c5 已有同一句)。

依據: file: `scripts/lumos:55621`

## F3 範圍裡只有刪行時,輸出說「沒改到 Python 檔」
severity: minor
blocking: 否
引句:「_fr_out("沒有可檢查的 Python 檔" + ("(範圍裡沒改到 Python 檔)" if diff and not skipped else "") + ",三條規則都沒跑。")」
file: `scripts/lumos:55900`

- **哪個輸入**:範圍裡只把 `a.py` 的 `isinstance` 兩行刪掉。
- **走到哪一段**:沒有新增行,`_fr_diff_targets` 不收這支檔,`checked` 是 0、`skipped` 是空的。
- **壞在哪**:輸出說範圍裡沒改到 Python 檔,但實際改了。技能文件要求把結果貼進前置紀錄,審查席會讀到錯的事實。同一支檔用路徑模式查,`a.py:3` 會報 `fr/json-shape-unchecked`。純改名也會印同一句。
- **歸因**:括號裡這句是有證據的修復回歸。
- **兩版查證**:同一個臨時 repo,214c70c5 印「三條規則都沒有命中(只看範圍裡改到的行)」,34888c5b6 印下面那句。

依據: repro: `python3.14 scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <臨時repo>`
```
 a.py | 2 --
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
rc=0
```

## F4 候選清單把預設沒接的 `kt-zip-slip` 列成「既有覆蓋」
severity: minor
blocking: 否
引句:「（目前放在 rules-unwired、預設沒接）」
file: `scripts/lumos:54769`

- **哪個輸入**:跑 `lumos finding-rules candidates`,看 path-boundary。
- **壞在哪**:輸出是「既有覆蓋:…Kotlin:kt-zip-slip 與 Path.startsWith 逐段比」,而 `skills/kotlin-idioms/SKILL.md:245` 說這條規則沒接。用 `decide` 裁這個候選的人,會以為 Kotlin 已經有機械檢查。
- **歸因**:有證據的原有漏查(214c70c5 兩處文字相同)。

依據: file: `skills/kotlin-idioms/SKILL.md:245`

## F5 測試總檔的核可基準線停在舊內容
severity: minor
blocking: 否
引句:「"scripts/test_lumos.py": "b6897937cf1713b7d156497713e80dba7090a396ea7281855d1faa5d524bee5c",」
file: `governance/anchor-baseline.json:4`

- **哪個輸入**:在 34888c5b6 跑 `lumos anchor verify`。
- **壞在哪**:失敗。期望 `b6897937…`,實際 `f961a288…`。這版是 wip 提交;推送前要重新核可,否則推送閘會擋。閘本身抓得到,所以列 minor。
- **歸因**:有證據的原有漏查。214c70c5 的測試檔雜湊是 `677f0b5d…`,同樣跟基準線不符。

依據: repro: `python3.14 scripts/lumos anchor verify`
```
✗ anchor verify 失敗——驗證器(測試/檢查腳本)的內容跟上次核可的基準線不一樣:
  scripts/test_lumos.py(期望 b6897937cf1713b7… 實際 f961a2887f4cb85d…)
```

## 逐條判定

**manifest 與證據包**
- `open(` 那筆(manifest 的 54802,證據包 `Ecc29e1834fae` 的 54855):誤報。`_fr_read_head` 用 `with open`。
- 併發、鎖、交易類題目:依編排者界定為範圍外,標誤報。
- secret-scan 是「not_checked」,我沒有另外掃。

**固定席節點**

| 節點 | 判定 |
|---|---|
| lumos-cli-read | 不影響。`search` 的排除邏輯沒有改動。 |
| guard-kill | 不影響。結束碼與 JSON 輸出的路徑沒動。 |
| design-loop | 不影響處置閘;圖譜只多一行 `SEE`。 |
| bound-tests-gate | 不影響。閘的程式沒改。 |
| lumos-cli-lifecycle | 不影響。re-inject 沒改。 |
| pitfalls-code-loop | 只把決策帳加進簿記清單,加一行 `SEE`;分級判法沒改。 |
| loop-convergence-recording | 行為有變:`docs` 本身是捷徑時,手動記逃逸與撤回現在會擋。`-k escape` 224 條全過。 |
| 測試假綠形態 | F1 正是「現場走不到要擋的分支」這一型,它要求的前置斷言沒做到。其他新測試放到修補前的程式上有翻紅。 |
| 其餘超出上限、只列名的節點 | 沒有逐篇打開,未判定。 |

**殘留**:沒有新增。範圍內 `governance/residual-index.json` 沒改,`docs/.governance-log.jsonl` 沒有新的 `residual-ask` 列,所以沒有換編號重問或第二代理的問題要核。

**文件對照,查過且相符的部分**
- 指令與四個子動作、旗標、`--min-loops` 預設 3、29 類、三條規則。
- 驗證紀錄的數字:`scripts/lumos` 72 處(34+35+3),候選 18 類。
- 效能:空樹起算 13.7 秒、約 1.5GB;整支 `scripts/lumos` 約 11.9 秒、1.27GB。
- 兩篇筆記 `lumos lint` 0 問題。

## 三問

**① 原問題修好了嗎**
做法是把修後的測試檔放到 214c70c5 上跑:228 過、31 敗。34888c5b6 上 260 過、0 敗。

| 原問題 | 修前 | 修後 |
|---|---|---|
| 兩分支讀 JSON 只報後一次 | 只報 `[6]` 或 `[5]` | 兩次都報 |
| 空樹縮寫 | rc 2 | 照跑照報 |
| 終點是樹 | rc 0 | rc 2 |
| `docs` 是捷徑 | rc 0,寫到 repo 外 | 擋下 |
| 粗體、引用、勾選框、表格、`•` 開頭的標記 | 不算 | 算 |
| 標題後大量空白 | 超過 180 秒 | 通過 |
| `--diff` 把整個範圍讀進來、不分批 | 紅 | 通過 |

`--output…`、`HEAD...-x` 這幾條在修前本來就是 rc 2,修前的紅只是訊息字樣不同,不算行為修復的證據。「`--diff` 不做部分解析」這條的測試證據不成立(F1)。

**② 正常、錯誤與相鄰路徑**
- 兩版都通過的既有 `finding_rules` 斷言仍然通過。
- `-k escape` 只跑了修後版本(224 過),修前沒跑,保留行為未判定。
- 相鄰輸出路徑有一處變差:F3。

**③ 新發現在兩版的結果**
見各條的歸因行。F1、F2 前半、F3 是修補帶進來的;F2 後半、F4、F5 修前就有。

## 另外要告知編排者

我在主工作目錄跑了 `lumos anchor verify`,它自動往 `docs/.governance-log.jsonl` 追加了一行(`ts` 2026-12-22T10:17:37,`gate: anchor`、`kind: blocked`)。我被要求不改 repo,所以沒有還原,請你決定要不要拿掉。我的臨時目錄已刪除。

最高等級是 major(F1 一條),其餘四條是 minor。
