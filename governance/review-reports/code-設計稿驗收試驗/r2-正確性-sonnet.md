severity: major

### F1 改版比對的容器寬度仍然大多漏列
severity: major
blocking: 是
引句:「fills = u is None and left is None and abs(P[0] + P[2] - x - w - (x - P[0])) < 0.1」
依據: repro: 在 `governance/eval/design-check-compare-2026-12/` 跑下面的指令(只讀 repo,不寫檔)
```
PYTHONDONTWRITEBYTECODE=1 python3.14 - <<'EOF'
import copy,drift
bg={"token":"bg","light":[1,1,1,1],"dark":[0,0,0,1]}
def box(p,b): return {"figma":"1","type":"FRAME","parent":p,"box":b,"sample":False,"bg":bg}
def txt(p,b): return {"figma":"2","type":"TEXT","parent":p,"box":b,"sample":False,"text":"a"}
N={"screen":{"figma":"0","type":"FRAME","parent":None,"box":[0,0,200,400],"sample":False},
 "c1":box("screen",[16,16,168,80]),"c1.t":txt("c1",[24,24,40,20]),
 "c2":box("screen",[16,108,168,80]),"c2.t":txt("c2",[24,116,40,20])}
for k in ("c1","c2"):
    b=copy.deepcopy(N); b[k]["box"][2]=140
    print(k, sorted((d["node"],d["field"]) for d in drift.drift({"frames":{"content":N}},{"frames":{"content":b}})))
EOF
修後: c1 [('c1', 'width')]   c2 []
修前: c1 []                  c2 []
```
file: `governance/eval/design-check-compare-2026-12/drift.py:36`

- **失敗場景:** 兩張設計一樣的卡片上下排,把下面那張改窄,改版清單什麼都不列,也不出聲。程式註解寫的條件是「左右留一樣寬、撐滿父層的才算」,c2 完全符合。程式卻多要求上方沒有鄰居(`u is None`),而上方鄰居跟寬度無關。
- **真設計稿上的結果:** 我把 v1 content 畫面裡有子節點的 19 個容器逐一改窄 24。修後只有 `header` 和 `item0` 列出 `width`,修前是 0 個。`item1` 到 `item5`、`summary`、`banner`、`listHeader`、`list` 左右留白相等,一樣漏掉。`summary.button` 和各標籤是刻意排除的,不算在這條。
- **考題沒擋住:** 把 `u is None and ` 拿掉,或把 `u is None and left is None and ` 整段拿掉,`selftest.py` 兩次都印「全過」。考題只測了上方沒有鄰居的那張卡片。
- **修法參考:** 只拿掉 `u is None and ` 後,c2 會列出,v1→v2 的改版輸出跟現在逐位元相同(同一個 md5),所以現有分數不受影響。
- **宣稱不符:** CHANGES 第 12 點的「改版比對多看容器寬度」目前只對少數容器成立。
- **歸因:** 有證據的原有漏查,這次修補沒修完。兩版查證就是上面的指令。

### F2 README 說換畫面會被擋,但沒提舊標準圖資料夾不在擋的範圍
severity: minor
blocking: 否
引句:「換了畫面、對照表或裁圖清單,要換新的輸出資料夾;沿用舊的會被擋。」
依據: file: `governance/eval/design-check-compare-2026-12/run_android.sh:9`
file: `governance/eval/design-check-compare-2026-12/README.md:71`

- **失敗場景:** 換了畫面後照這句換新的輸出資料夾,但沿用 `<暫存>/golden`。BASE1 不會重存標準圖,會拿新畫面跟舊圖比,裁圖的紅混進分數,`known.py` 只扣對照表的紅、不扣裁圖的。
- **實測:** 我跑 `seal.py same-input`,標準圖資料夾內容改過後仍回 0。指紋的參數裡沒有 `$4`。
- **判斷:** 改版重錄本來就要沿用舊圖,所以不該硬擋,README 補一句「重跑題目要用空的標準圖資料夾」即可。
- **歸因:** 有證據的原有漏查。修前的 `run_android.sh` 完全沒有輸入檢查;這次只是新增的說明句沒交代。沒有在 Android 上實跑。

### F3 筆記說每一道防呆都有考題,腳本與蒐集程式裡的防呆沒有
severity: minor
blocking: 否
引句:「每一種告警與每一道防呆各有該紅與不能紅的例子」
依據: file: `governance/eval/design-check-compare-2026-12/selftest.py:1`
file: `docs/lumos-toolchain-knowledge/Systems/設計稿驗收試驗.md:51`

- **失敗場景:** 拿掉 `run_ios.sh` 的 `built.sha` 比對、`exit $bad`,或 `CollectTest.kt` 的「只有 BASE 准存標準圖」,`selftest.py` 照樣綠,因為它只載入 Python 模組。讀筆記的人會以為這些有守衛。
- **歸因:** 未判定。這是修補新增的宣稱,我是讀程式判定的,沒有逐一改壞腳本。

## 上一輪四個症狀

1. **標準圖不見時整批沒紅:修好。** 把 `judge.py` 的「新存」或「沒標準圖」放行條件各改寬一次,`selftest.py` 都紅。`CollectTest.kt` 那一側只讀過,沒跑。
2. **改版比對漏列:部分修好。** 圖示顏色、外框粗細、透明度、停用、對齊有考題,拿掉 `align` 考題會紅。容器寬度沒修完,見 F1。
3. **照 README 重跑漏三步:修好。** `crops.py`、`known.py`、`build_ios.sh` 都列了,各指令的參數順序跟程式開頭的用法一致。建置與蒐集沒有實跑。
4. **標準圖沒指紋:修好(以文件與補存指紋的方式)。** 指紋檔有 69 筆,README、CHANGES 和計劃筆記都寫明不是事先封存的。我沒有原圖,驗不了指紋內容。

## 要維持的行為與其他核對

- **分數:** `score.py` 重算後,拿掉 `detail` 欄與 `results/score.json` 相同。
- **改版清單:** v1→v2 修前修後輸出逐位元相同,`missed` 是空的,多列 1 條。
- **其他指令:** `selftest.py` 全過,`seal.py check design/v2` 指紋相同。
- **正確版與看不到的元件:** 「正確版第一次存圖不算錯」「正確版看不到的元件不判」「被文字撐大的容器不列」,考題都有覆蓋且通過。
- **範例資料不列:** 沒有另外做實驗。
- **改壞抽查:** 共 16 處,14 處考題會紅。紅的包括:
  - 放行條件兩處
  - `now_check` 缺畫面
  - `evaluate` 漏掉正確版檢查、清單過期檢查
  - `seal` 的三道
  - 註記看不懂、清單打錯字
  - `known` 不另存基準
  - `drift` 的兩處
  
  沒紅的 2 處就是 F1 那兩個。
- **`seal.py` 接法:** 用假資料夾加符號連結模擬,`build_ios.sh` 與 `run_ios.sh` 算出的指紋相同。同一批輸入可續跑,換點擊參數會擋。相對路徑沒試,README 要求絕對路徑。`xcodebuild` 與 gradle 沒跑。
- **筆記與資料:** 重錄張數 44 與 37、`other.json` 的澆水結果、`verify-3.md` 的 22 與 20 及誤擋題 K11、K16,都對得上。「約 890 行」等於 `judge.py`、`table.py`、`drift.py` 合計 894。CHANGES 第 12 點的「重判完全相同」和「改壞 64 處」沒有證據可重跑,沒驗。
- **角色鏡頭:** 這次修補沒有前端畫面、非同步請求或對外端點,`fe-*` 與 `be-*` 各題沒有可走的輸入。
- **固定席筆記:** `guard-kill`、`lumos-cli-lifecycle`、`lumos-cli-read` 三條合約講的是 `scripts/lumos` 的行為,修補差異沒改它,不受影響。Android 資安靜態檢查那篇是相依關係,這次沒改到它管的程式。
- **表態記錄:** `infra-shared` 與 `py-parallel` 沒看到反例。

## 密鑰命中逐條

- 誤報: E8f021075630f, E40d22ff1b429, Ef0f68b72fec1 理由:是豁免清單的 `"key"` 欄,一個 16 字元的告警識別碼。
- 誤報: E83c9e6102e86, E242fb9301625, Eb1d3fe376058, E7cde4788537b 理由:是 `Tokens.kt`、`Tokens.swift` 這兩支檔的 SHA-256 指紋。
- 誤報: E5b6eec8f9218, Ef66d157cecee 理由:該行的長字串只有同一個告警識別碼。這兩行在上一輪席報告裡,我只用程式比對字串,沒有讀內容。

其餘 `pitfalls` 的「資源」類命中是一次性腳本的開檔,沒有看到會給錯結果的情形。

我沒改 repo 任何檔,臨時目錄 `/tmp/lumos-seat-work/code-設計稿驗收試驗/正確性-sonnet` 已刪。

最高等級:major(F1)
