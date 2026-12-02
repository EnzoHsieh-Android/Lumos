severity: minor

我只看 r2-repair.patch 的修補,並對照 repo 現況的 `generate.py` 和 Systems 節點。跑過的只有 `grep` 和 `sed`,沒有改任何檔。我沒有另開實驗目錄,收尾只跑了你指定的那一行刪除。

## A1 validate_choice_gap 的找文字寫法與同檔其他 validate 不同
severity: minor
blocking: 否
file:`assets/readme-diagrams/generate.py:657` 和 `:660`(新增的兩處比對)。

- 新增的比對用 Clark 記法的命名空間 `el.iter("{http://www.w3.org/2000/svg}text")` 找文字元素。
- 同檔其他 validate 都是用 `ns` 參數走 `s:` 前綴,例如 `root.findall(".//s:text",ns)`(`generate.py:762`)和 `root.find("s:title",ns)`。
- 這個函式自己的 `ns` 參數就在手邊,而且 `:650` 還在用 `root.find("s:title",ns)`。同一個函式裡於是出現兩種寫命名空間的方式。
- 找元素的機制(ElementTree 的 `iter`、`find`)和既有的一樣,也用同一套 `data-kind` 定位,所以沒有引入第二套找元素的機制。依你「引入第二種做法才算 major」的標準,我只列 minor。
- 失敗場景:以後有人改 SVG 的命名空間處理,或把這段複製到別的 validate,這兩處會是唯一寫死 URI 的地方,要另外記得改。
- 建議改成 `el.iter("{*}text")`,或用 `el.findall(".//s:text",ns)` 配 `"".join(...)`。

引句:「said=["".join(t.text or "" for t in el.iter("{http://www.w3.org/2000/svg}text")) for el in rows]」

## A2 Systems 節點的 WHY 行把「代碼審 r1」寫進因欄
severity: minor
blocking: 否
file:`docs/lumos-toolchain-knowledge/Systems/README圖產生器.md:31`(新增那行),該篇的筆記規範見專案 `CLAUDE.md` 的「寫筆記時」一節。

- 這行 WHY 的格式(`[出處:] [因:] [不選:]`)和同篇 choice-gap 那行一致。
- `[出處:]` 填的是審查卷證路徑,同篇其他行填的是使用者原話或日期。
- 因欄寫的是「代碼審 r1 架構對齊席指出…正確性席在複本把擋下徽章改成放行」。專案 `CLAUDE.md` 說過,過程紀錄(第幾輪、哪一席折了什麼)留在 git 與卷證,不寫進筆記。
- 失敗場景:下一個讀筆記的 AI 看到「r1 架構對齊席」沒有脈絡,也無從查證。
- 該留的是脈絡本身:手寫 text 元素會多一條產生文字的路,以及只比對 data 標記時,改徽章文字不改標記會漏抓。

引句:「[因:代碼審 r1 架構對齊席指出手寫 text 元素是第二條產生文字的路;正確性席在複本把擋下徽章改成放行、標記不改,--check 照過]」

## 重點逐項結論(各附審材引句)

- **①a `text()` 的 `family=None` 參數:一致。**
  - 新參數放在最後、預設 `None`、選填,跟既有的 `size`、`color`、`anchor`、`weight` 同樣是關鍵字預設值。
  - 程式碼卡改走 `text()`,收掉了原本手寫 `<text>` 的那條旁路。
  - 引句:「def text(x, y, value, size=24, color="ink", anchor="start", weight=450, family=None):」
  - 引句:「b+=text(422,216,"filter { it.date < cutoff }",16,family="'SF Mono', Menlo, Consolas, monospace")」
- **①b 比對畫面文字的位置與定位方式:一致,只有 A1 的 URI 寫法不同。**
  - 仍然放在 `validate_choice_gap` 內,和 `validate_android` 一樣用 `findall(".//*[@data-kind=…]")` 找到元素,再往下比對。
  - 沒有新增 helper,也沒有改去讀 SVG 字串。
  - 引句:「code=root.find(".//*[@data-kind='gap-code']")」
- **② README 兩版的措辭與條列:一致。**
  - 中文版:`choice-kill`、覆蓋、表列數三條仍是同段原有的條列,只改了條件子句。
  - 日期寫法也跟同段一致:`2026-12-15 起` 沿用該段 `(2026-11-17)` 這種日期標註。
  - 英文版:與中文版逐條對應。
  - 引句:「- **依覆蓋挑測試已上線**：跟存活指回需求同一步上線，平台開了覆蓋時，沒有條款測試經過的行不用跑。」
  - 引句:「- **71 rows in the alternatives table**: the first batch covers comparison, logical and arithmetic operators」
- **③ Systems 新增的 WHY 行:前綴與鍵的格式一致,但有 A2 的過程紀錄問題。**
  - 前綴 `WHY:` 加 `[出處:] [因:] [不選:]`,跟 choice-gap 那行同形。
  - 引句:「WHY:text() 加選填 family 參數(等寬字也走同一支,不手寫 text 元素);choice-gap 的檢查除了 data 標記」

最嚴重 severity:minor;blocking 共 0 條
