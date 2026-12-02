severity: minor

三問摘要:新碼的分層與依賴方向沒變。choice_gap_scene 照舊註冊進 SCENES,validate_choice_gap 照舊掛進 validate()。沒有引入第二種做法,也沒有跨層直呼。只有一處繞過共用 helper,是 minor。

## A1 等寬字的程式碼卡直接寫 `<text>`,繞過共用的 text() helper
severity: minor
blocking: 否
file: `/Users/enzo/harness/lumos-readme-scope/assets/readme-diagrams/generate.py:612`(審材 patch 第 287 行)
具體失敗場景:generate.py 其餘所有場景的文字都走 `text(x,y,value,size,color,anchor,weight)`(`generate.py:19-21`)。全檔只有這一行手寫 `<text ... font-family="'SF Mono', Menlo...">`,因為 text() 沒有 font-family 參數。結構上這是第二條產生文字的路。之後有人改 text() 的輸出格式,例如 escape 規則、屬性順序或加 `data-` 標記,這一行不會跟著變。這個一次性的繞法也不會被 `--check` 抓到,因為 validate 只看 data-kind。比較一致的做法是替 text() 加一個選填的 `family=` 參數,再呼叫它。
引句:「b+=f'<text x="422" y="216" font-size="16" fill="{C["ink"]}" font-family="\'SF Mono\', Menlo, Consolas, monospace">{escape("filter { it.date < cutoff }")}</text>'」

## 各重點的對照結論(無其他 finding)

- **重點①產生器(一致)。**
  - 標題常數:`CHOICE_GAP_TITLES` 跟 `ANDROID_TITLES`、`ANDROID_ACCEPTANCE_TITLES` 同一寫法,validate 用 `set(...values())` 認圖(`generate.py:490`、`:535`)。
  - data-kind:`data-kind` 命名前綴 `gap-*`,與 `android-e2e-*`、`defence-layer` 同型。
  - 驗證:validate 對「必須各一個」用同一種 `len(findall)==1` 寫法,有序列用 list 比對,跟 `validate_android_acceptance` 相同。
  - 登記與掛接:SCENES 登記放在 swiss-cheese 與 android-e2e 之間,validate 掛接跟 `validate_android*` 同位置。
  - 引句:「"choice-gap":("CHOICE POINTS / REQUIREMENT GAPS",choice_gap_scene),」
- **重點①產生器說明(一致)。** `assets/readme-diagrams/README.md` 的數字更新正確:十四個場景、28 個檔(14 場景乘兩語)。新增的 Choice gap 場景說明條列放在 Evals 與 Android 之間,句型跟 Android 條目一樣,以「The check asserts…」收尾。
  - 引句:「The check asserts the three rows, their verdicts, and one」
- **重點②README 嵌入(一致)。** 新圖用 `<p align="center"><a href><img alt width="760"></a></p>`,與同檔其他圖(例如 `README.md:259` 的 swiss-cheese)一致。alt 是整句描述式,中英兩版對稱。新段落是普通段落,沒有另起一種標題格式。
  - 引句:「<img src="assets/choice-gap-zh.svg" alt="選擇點補的盲點:需求只寫月結算結算日之前的帳目」
- **重點③筆記(一致)。** 新 WHY 行用 `[出處:][因:][不選:]`,跟同檔 android-acceptance 那幾行一樣。計劃筆記把 REVISIT 換成帶日期的一句已完成說明,該篇既有就有「(2026-11-26 做完:…)」這類寫法,沒有另一種格式。
  - 引句:「WHY:新增 choice-gap 圖,用一個月結當天算不算的例子並排三種檢查」

另有一條不屬於架構對齊、未列為 finding 的內容觀察:README.en.md 的「55 rows in the alternatives table」與 README.md 的「寫法表共 71 列」,英文版沒跟上第五批。這應該由內容席或一致性席判斷,不是架構對齊的範圍。

最嚴重 severity:minor;blocking 共 0 條
