severity: clean

世界-sonnet(W)r3 世界鏡頭結論:三個面向都跟業界做法一致,沒有「不一致而且會做錯」的發現。

我沒有改 repo 任何檔,也沒建臨時目錄。派工詞點名的鎖檔 `.json.warming` 查過不存在,所以沒有鎖要處理。

## ① 測試品質(變異測試)
- 業界做法:Google 的差異式變異測試只對改到的行產生變異,每行只做一個變異,再看測試會不會紅。出處:https://research.google/pubs/pub46584/ 、https://research.google/pubs/practical-mutation-testing-at-scale-a-view-from-google/
- 這次的做法:先在複本把被守的行改壞,確認新測試會紅。這等於手動做一個針對該行的變異,方向一致。
- 被守的生效日預設值是 `_SCOPE_COVER_SINCE = "2026-12-15"`。測試拿掉環境變數後,斷言預設值是「2026-12-15」而且不印提示(r3-B.patch 第 281–305 行)。把常數改成別的日期,這條會紅。
- 同一份測試檔開頭把 `LUMOS_SCOPE_COVER_SINCE` 預設成 `9999-12-31`(r3-B.patch 第 16 行),讓舊測試停在生效日之前。這是蓄意的環境隔離,不會讓常數的變異被蓋住,因為上面那條會自己清掉環境變數再測。
- 我沒有實際跑變異,這段是對照 patch 讀出來的。

## ② 需求追溯工具對「標記寫歪」的處理
- sphinx-needs 對未知連結或不合格式的連結,都是發警告而不是默默當成有效連結,例如 `needs.link_outgoing`、`needs.link_condition_invalid`。出處:https://sphinx-needs.readthedocs.io/en/latest/changelog.html 、https://sources.debian.org/src/sphinx-needs/5.1.0%2Bdfsg-1/tests/test_broken_docs.py
- 這次的做法:長得像標記但不合格的寫法(大小寫、全形括號、等號、沒收尾)印 ⚠,不算回指。這個行為跟 sphinx-needs 一致。
- 推送前改成「讀不到就擋」,比警告更嚴格。這是設計選擇,工具差異不構成錯誤。
- 這輪把讀、剝、提醒、變體偵測統一走 `_scope_mark_spans`,避免讀端認為是標記、剝除端卻不剝。業界警告類工具也要求解析端單一來源,方向一致。
- Doorstop 沒查到可用資料,這部分沒有結論。Spec Kit analyze 和 Kiro 我沒查。

## ③ 生效日與漸進導入
- SonarQube 的「新程式碼」用日期、天數或版本當基準,只對基準之後的新碼強制。出處:https://docs.sonarsource.com/sonarqube-server/latest/user-guide/about-new-code/
- 這次的做法:2026-12-15 前的計劃只提醒,之後的才擋。上線後留兩週補標,跟這個做法一致。
- 環境變數可覆寫生效日,覆寫生效時 stderr 講一次(`_scope_cover_since`),同值不重講。覆寫會留痕,這點是加分。
- 測試用環境變數把生效日推到 `9999-12-31` 或 `2099-01-01`,跟「以設定覆寫基準日」的測試慣例一致。
- 覆寫值格式不對時,`_scope_cover_since` 會靜默退回預設常數,不提示。這跟既有的 `_plan_sources_since` 寫法相同,是沿用慣例。我給不出會做錯的具體場景,所以不列發現。

最嚴重 severity:clean;blocking 共 0 條

Sources:
- https://research.google/pubs/pub46584/
- https://research.google/pubs/practical-mutation-testing-at-scale-a-view-from-google/
- https://sphinx-needs.readthedocs.io/en/latest/changelog.html
- https://sources.debian.org/src/sphinx-needs/5.1.0%2Bdfsg-1/tests/test_broken_docs.py
- https://docs.sonarsource.com/sonarqube-server/latest/user-guide/about-new-code/
