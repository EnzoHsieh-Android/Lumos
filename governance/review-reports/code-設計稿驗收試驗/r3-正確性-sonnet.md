severity: minor

第 2 輪那條重大問題(下面那張卡片改窄,清單什麼都不列)已修好。行為上沒找到回歸,但「跟判定程式同一條規則」和三個例外的說法不完全成立,另有考題缺口。

### F1 排序鈕改寬時判定程式會報紅,說明檔卻寫兩支都不看
severity: minor
blocking: 否
引句:「裡面有字、左右又有別的元件的容器(標籤、排序、主按鈕)改寬,兩支都不看。」
依據: repro: 在 `governance/eval/design-check-compare-2026-12/` 用 `python3.14 -B`,拿 v1 當舊實作,把 `listHeader.sort` 的框寬 ±6(子元件不動,跟 selftest 的「變寬」相同),比 `judge.table_check` 多出的位置紅項與 `drift.drift`。顏色、圓角、刪除線的檢查用空函式代掉。
```
6 judge {('listHeader.sortIcon', 'padRight', '離 listHeader.sort 右緣 8.0 應為 14.0')} drift []
-6 judge {('listHeader.sortIcon', 'padRight', '離 listHeader.sort 右緣 8.0 應為 2.0')} drift []
```
file: `governance/eval/design-check-compare-2026-12/README.md:73`

- **失敗場景**:設計稿只改排序鈕的右內距。判定程式拿新表比舊畫面,會對排序圖示報右緣距離不符,改版清單卻是空的。
- **原因**:`drift.py` 的 `anchors` 算了 `right`,但從不把右緣距離的改變列出來;它只拿來當左距豁免的條件。
- **受影響的說法**:`selftest.py` 註解與 `CHANGES.md` 第 13 點的「判定程式也不量」,對排序不成立。圖譜那條 PITFALL 說的「同一條規則才收住」也只對寬度條件成立。
- **標籤與主按鈕**:位置模糊測試裡沒有出現同樣的落差。
- **影響範圍**:本次 v2 答案與分數不受影響,只是宣稱不精確,以及拿去驗別的設計稿會漏,所以列低級。
- **歸因**:有證據的原有漏查;宣稱文字是這次修補新增的。修前、修後用同一支模糊腳本,都有 `('right+'/'right-', 'sort', sortIcon padRight)` 這兩類漏列。

### F2 新的容器寬度條件有一半沒有考題守著
severity: minor
blocking: 否
引句:「if not beside or not has_text(k, N):」
依據: file: `governance/eval/design-check-compare-2026-12/drift.py:37`
file: `governance/eval/design-check-compare-2026-12/drift.py:36`

在副本逐一改壞後跑 `selftest.py`:

| 改壞方式 | 結果 |
|---|---|
| 拿掉「左鄰」(`lf or`) | 紅 |
| 拿掉左距豁免的右緣條件 | 紅 |
| 拿掉「右邊有元件」那半段 | **全過** |
| 拿掉 `or not has_text(k, N)` | **全過** |
| 整個拿掉左距豁免 | **全過** |
| 拿掉豁免裡的 `sample is False` | **全過** |
| 垂直重疊門檻改成恆真 | **全過** |

- **失敗場景**:有人拿掉 `or not has_text(k, N)`,旁邊有別的元件、裡面沒字的容器改寬就不列了(漏列),考題照綠。
- **為什麼沒抓到**:考題只用 v1 的節點,推斷 v1 沒有能區分這些條件的形狀。
- **影響範圍**:五個全過的改壞,v1→v2 清單都逐位元組相同。這支程式只供重算,所以列低級。
- **歸因**:未判定(屬考題覆蓋缺口,不是行為回歸)。修前沒有「右邊有元件」這個子句,也沒有逐節點考題。

### F3 移動到壓住鄰居時,間距改變整條被丟掉(與這次修補無關)
severity: minor
blocking: 否
引句:「跟判定程式同一條規則:裡面有字、旁邊又有別的元件的容器,寬度跟著字走,不算標準」
依據: file: `governance/eval/design-check-compare-2026-12/drift.py:92`
file: `governance/eval/design-check-compare-2026-12/drift.py:92`

- **失敗場景**:`header.title` 左移 6,與返回鈕變成重疊。鄰居因此換人(`qa != qb`),改版清單不列,判定程式會報 `padLeft`。這種「設計稿改成互相重疊」的輸入很少見。
- **歸因**:有證據的原有漏查。修前、修後的模糊測試都有 `movex- title`、`search`、`sort`、`sortIcon` 與 `movey- price`、`summary`、`total` 這幾類。

## 三問

**① 原問題的修復有什麼行為證據?**
- 我用 v1 對 content、loading、empty、error 四個畫面做「判定程式報位置紅,改版清單卻全空」的差分(去掉顏色欄位、Android、字級 1)。
- 修前的漏列類別裡有 `banner`、`listHeader`、`list`、`item1`、`item2`、`summary`、`button`、`retry` 的改寬,修後全部消失。
- 文字右邊元件右移(`icon`、`button` 的 `movex+`)也消失。
- 修後剩 9 類,每一類修前都有,沒有新增。
- 新 `selftest.py` 搭舊 `drift.py` 會紅(rc 1,列出 13 個變寬、6 個右移);搭新版全過。

**② 修補處的正常、錯誤與相鄰路徑仍成立嗎?**
- README〈重算分數〉那幾行,修前、修後都實跑:改版 8 處、漏 0、多列 1,兩版輸出逐位元組相同。
- 修後重算的分數與修前相同。跟 `results/score.json` 相比,只多各平台的 `detail` 欄。
- `seal.py check`:空資料夾判不同(rc 1);只放清單上的一檔判通過(rc 0),訊息如實寫看不出少檔;多一個清單外的檔判不同(rc 1)。

**③ 新發現在修前、修後的結果?**
- F1 與 F3:兩版都漏列。
- F2:是考題缺口,修前沒有對應的考題可比。

## 秘密掃描命中(14 筆,全部誤報)
只用正規式抽出長字串與欄位名比對,沒有讀前兩輪席報告的內容。

誤報: E8f021075630f, E40d22ff1b429, Ef0f68b72fec1, E5b6eec8f9218, Ef66d157cecee, E96ca088d52e1, Ea174a1f1a726, Eaf5782e62d31 理由:命中行的長字串都是同一個 16 位十六進位值 `13b8c054b96e24fa`,即 lint 豁免清單的告警識別碼。

誤報: E83c9e6102e86, E242fb9301625, Eb1d3fe376058, E7cde4788537b, Ed8237ac7f76a, E385fc1884319 理由:是 64 位的 SHA-256 檔案指紋,鍵名是 `android/java/lab/Tokens.kt` 或 `ios/Tokens.swift`,因檔名含 token 被命中。

pitfalls 的資源類與棧別題,我沒有逐筆判讀。這次修補沒有新增開檔或並行路徑。

## 固定席筆記
`guard-kill`、`lumos-cli-lifecycle`、`lumos-cli-read` 的合約管的是 `scripts/lumos` 的行為。這次修補只動實驗資料夾、圖譜筆記與帳本,不影響它們。資安靜態檢查第三批計劃同理。

## 沒驗的範圍
- 沒跑建置、模擬器或整套測試。
- 模糊測試沒涵蓋 scrolled、disabled、submitting 畫面,也沒涵蓋 iOS、放大字級、換寬度與顏色。
- 修補差異裡的上一輪帳本行有席位計數,我看到了,但沒讀任何席報告或收貨紀錄。
- 角色鏡頭的前端、後端題(請求順序、授權、API 相容)在這份離線腳本的修補裡沒有對應路徑。
- 我的臨時目錄已照指定指令刪除,repo 內沒有改任何檔。

最高等級:minor。
