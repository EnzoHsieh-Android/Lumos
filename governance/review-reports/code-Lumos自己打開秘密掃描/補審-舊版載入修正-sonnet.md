severity: clean

`git diff -- scripts` 這兩支沒有發現問題,作者的說法推不翻。

## 實際查了什麼、跑了什麼

**1. 行為有沒有變**
- pattern 字面跟原本完全相同,原本沒有旗標,`_lazy_re` 呼叫也沒加;`.match(b, e)` 的位置參數照舊。
- `chain_cont_re` 改名為 `chain_cont_pat`:三個語言列(Kotlin、C#、Swift)和唯一的讀取處都改到了。全 repo grep,舊名只剩 `governance/review-reports/` 裡的歷史快照,測試和替身設定沒有用舊名的。
- `test_117_cs_choice.py` 比三列的 `edit` 鍵集合是否一致,三列同步改名,所以不受影響。
- 在行程內用 3.14 比對新舊 `_choice_delete_edits` 的 Swift 路徑,五組輸入(`#if`、區塊註解後接 `#if`、巢狀註解、一般下一句、分號)結果全部相同。
- `_lazy_re` 快取鍵是 `(pattern, flags)`,`str` 和 `bytes` 不相等,不會互相拿到對方的結果;現在也沒有同內容的兩種型別。

**2. 守衛有沒有補上**
- 把新版守衛的兩個輔助函式套到 `HEAD` 的舊程式上:① 抓到第 110711 行,② 抓到 `_SW_CHAIN_CONT_RE`。所以舊錯會紅。
- 掃過現在所有模組層的容器(dict、list、tuple、set),沒有編好的違規正規式。唯一命中的是 `_LAZY_RE_CACHE`,那是我前面的比對呼叫剛編進去的。
- 理論上還有看不到的形狀:容器裡用非字面參數編的、函式預設值或裝飾器裡編的。3.9 實際載得起來,代表現在程式裡沒有會造成後果的這類寫法,所以不列為發現。

**3. 用 3.9 實際載入**
- `/usr/bin/python3 -B -I`(3.9.6)搭配 `SourceFileLoader`:新版載入成功,`HEAD` 版丟 `re.error: multiple repeat at position 45`。
- 在 3.9 裡直接對新 pattern 呼叫 `_lazy_re` 仍會丟同一個錯。這是預期行為,跟其他延後編的佔有式 pattern 一樣。

**4. 跟既有做法是否一致**
- `_…_PAT` 命名、存 pattern 字串、經 `_lazy_re` 使用,都跟 `_C_STRIP_PAT`、`_SO_*_PAT` 一致。

**測試**
- 只跑了一支:`env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_lumos_module_level_regex_loads_on_old_python`,結果 4 passed, 0 failed。
- `t_sw_choice_edits` 沒跑(限一支),用上面的行程內比對代替。

## 審查範圍外,順帶告知(不計入嚴重度)
- `docs/lumos-toolchain-knowledge/Systems/python直譯器選擇.md` 新增的那行 PITFALL 寫「3.12 以上的機器綠不代表沒事」。佔有式量詞是 3.11 起就有,界線應該寫 3.11 以上。
- 審查途中工作目錄多了一支未追蹤的 `docs/lumos-toolchain-knowledge/Issues/線上沒有Python3.9所以舊版載入錯只有本機抓得到.md`。不是我建的,應該是別的會談或作者同時在寫。`scripts/` 的差異行數前後沒變。

我沒有改 repo 任何檔;自己用的暫存目錄已刪除。

模型代號:`claude-sonnet-5-6`
