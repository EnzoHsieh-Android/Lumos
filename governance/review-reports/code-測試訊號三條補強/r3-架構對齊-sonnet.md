severity: minor

我只讀了 r3-repair.patch。這份修補只改 `skills/lumos-project-notes/reference.md:528`,把「併發測試怎麼寫才咬得住」一條從長句縮短。記帳簿記沒看。

**1. 分層與依賴方向**

沒有不對齊。修補前後,這一條都只指向 skill 範本(kotlin-idioms 的 T4、csharp-idioms 的 T5),沒有新增指向程式碼或圖譜節點的依賴,也沒有跨層直呼。
- 對照 `skills/lumos-project-notes/commands/test-quality-standard.md:203`:同樣是從 lumos-project-notes 指向 idioms skill 的範本,方向一致。
- `reference.md:529` 的「效能怎麼寫才咬得住」沒有指路。這條縮短後仍保留範本指路,跟鄰條一致。

**2. 命名、用詞與引用寫法**

有一處寫法跟鄰居不一致,見下方 A1。其餘用詞沒有偏離:
- 「歸不了類」、「起跑閘」、「暫停點」、「最終狀態」跟 `skills/csharp-idioms/test-templates.md:885` 的詞一致。
- 長度上,縮短後的條目仍比 `reference.md:527`、`reference.md:529` 長,但比修補前更接近它們,結構沒偏離。

**3. 有沒有第二種做法**

沒有。修補只刪字,指路仍是「範本:… T4〈標題〉、… T5」這一種寫法,沒有新增別種指路或第二份規則定義。

### A1 指路到 idioms 範本時漏掉 `test-templates.md` 檔名
severity: minor
blocking: no
依據: file: `skills/lumos-project-notes/commands/test-quality-standard.md:203`
引句:「範本:kotlin-idioms T4〈測試:並行請求每筆回應都要歸類〉、csharp-idioms T5。」

既有的指路寫法是「<skill 名> 的 `<範本檔名>` <題號>〈標題〉」。
- 鄰居 `test-quality-standard.md:203` 寫成「csharp-idioms 的 `test-templates.md` T4〈兩條覆蓋統計〉」。
- 修補前的同一條(`05b52bfb3` 的 `reference.md:528`)也是「kotlin-idioms `test-templates.md` T4〈…〉、csharp-idioms `test-templates.md` T5」。
- 修補後只剩「kotlin-idioms T4〈…〉、csharp-idioms T5」,檔名和「的」都沒了,跟鄰居和修補前都不同。
- 這個專案的 skill 目錄下也有 `checks-catalog.md`、`SKILL.md` 等檔,不寫檔名就要讀者自己猜 T4 在哪個檔。

結構沒錯,只是寫法漂移。把 `test-templates.md` 補回去就對齊了。

不對齊共 1 條,其中 major 0 條

我沒有跑 `rm -rf /tmp/lumos-seat-work/code-測試訊號三條補強/架構對齊-sonnet`。這次沒有建立過那個目錄,沒有東西要刪。
