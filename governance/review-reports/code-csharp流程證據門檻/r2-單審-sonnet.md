severity: minor

上一輪的修補基本站得住。我沒找到會做出錯行為的問題,只有一個測試冗餘的小疑慮。

## 修補鏡頭三問

1. **修補本身對嗎?** 對,只有一個例外。我在複本外另寫了一支腳本,把 ⑥ 段三份字典(消費者 22 個、流程 8 個、重試 13 個)的每一行樣本丟進 `_stack_applicability`,看它命中哪些觸發字。
   - 42 個樣本裡,41 個只亮自己對應的那一個觸發字。
   - 例外是 `EventingBasicConsumer` 的樣本 `var c = new EventingBasicConsumer(ch);`,同時亮 `BasicConsume` 和 `EventingBasicConsumer`,因為前者是後者的子字串。
   - 所以拿掉 `EventingBasicConsumer` 這個觸發字後,「每個字各一行樣本都會亮」那一檢不會翻紅。
   - 但同一段的「觸發字跟計劃清單逐字一致」(`set(specs["cs-dedupe"]["when"]) == set(consumer)`)會抓到,保護沒有漏。
   - 我是從 `_stack_applicability` 的輸出推論,沒有真的在複本拿掉觸發字去實跑。
2. **有沒有引入新問題?** 沒有。
   - 樣本裡沒有字串或註解,不會被剝掉。
   - `-k cs_flow_evidence` 跑 43 個通過、0 失敗;`t_cs_flow_evidence_triggers` 耗時 0.0s,沒有變慢。
   - 測試檔的 SHA256 是 `490bcc65…`,跟 `governance/anchor-baseline.json` 新簽的雜湊一致。
   - 計劃第 70 到 72 行的三份觸發字清單,跟測試寫的字典逐字一致。
   - 筆記改成 79 題,跟 `_STACK_QUESTION_SPECS` 實數 79 相符。
   - `_TENS_SEQ = "` 的空格已補回。
3. **上一輪沒人看的角落?** 我讀了完整 diff 和 repair patch,沒找到新的洞。
   - 寫側和讀側共用 `_disp_test_only_err`,並有測試覆蓋(寫側 15s、讀側 53s,都綠)。
   - 舊版 lumos 讀到四個新 id 的相容問題,我沒有另外動手驗。

## 圖譜鏡頭

這次修補只動測試、錨點基線和一句題數,沒有改變上一輪固定席的判斷。

### F1 EventingBasicConsumer 樣本被 BasicConsume 順便亮
severity: minor
blocking: 否
引句:「"EventingBasicConsumer": "var c = new EventingBasicConsumer(ch);", "ConsumerBuilder\\s*<": "var b = new ConsumerBuilder<K, V>(cfg);",」
file: `scripts/test_lumos.py`,⑥ 段 consumer 字典。
失敗場景:有人把 `EventingBasicConsumer` 從 cs-dedupe 的 `when` 拿掉,「每個觸發字各一行樣本都會亮它的題」這檢仍然綠,因為 `BasicConsume` 會亮同一行。
影響:另一檢「觸發字集合逐字一致」會抓到,所以只是這一檢對這個字沒有獨立作用。
重現:把 `EventingBasicConsumer` 從 `when` 拿掉,只看「每個觸發字各一行樣本都會亮它的題」這一檢,它還是綠。這句我沒有實跑。

最高等級:minor
