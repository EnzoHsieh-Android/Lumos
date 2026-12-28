# 三方共用的格式約定(出題席、寫畫面席、寫檢查的人都看這份)

虛構商店「小島選物」的「收藏清單」畫面。內容全部虛構,不用任何真實品牌或公司素材。

## 畫布與情境
- 畫布固定 390x760(點),不含系統狀態列與底部橫條。兩個平台都把整個畫面放進 390x760 的框。
- 九種情境,名稱固定:`content`(一般,清單在最上面)、`scrolled`(清單捲到底)、`dark`(深色,其他同 content)、`font2`(字放大兩倍,其他同 content)、`loading`、`empty`、`error`、`disabled`(沒選任何商品,送出按鈕停用)、`submitting`(按下送出後,按鈕顯示送出中)。
- 設計稿要畫:content、scrolled、loading、empty、error、disabled、submitting 七個 FRAME(淺色)。dark 不另畫節點,用深色變數檔;font2 不另畫,用文字規則寫在註記。

## 設計稿檔案(一版一個資料夾)
- `design.json`:欄位名照 Figma 官方讀檔案介面(GET file nodes):`name, version, lastModified, document{id,name,type:"DOCUMENT",children:[CANVAS{children:[FRAME...]}]}`。FRAME 名稱就是情境名。節點可用欄位:`id, name, type, visible, absoluteBoundingBox{x,y,width,height}, layoutMode, itemSpacing, paddingLeft/Right/Top/Bottom, fills, strokes, strokeWeight, cornerRadius, effects, characters, style{fontFamily,fontSize,fontWeight,lineHeightPx,textDecoration,textAlignHorizontal}, opacity, componentId, interactions, annotations[{label}], children`。
  - 顏色一律綁變數:`{"type":"SOLID","color":{r,g,b,a},"boundVariables":{"color":{"type":"VARIABLE_ALIAS","id":"VariableID:<名稱>"}}}`;漸層 `GRADIENT_LINEAR` 的每個 `gradientStops` 一樣綁變數;圖片 `{"type":"IMAGE","imageRef":"<assets 裡的檔名>"}`;陰影 `{"type":"DROP_SHADOW","color":{..},"offset":{x,y},"radius":n}`。
  - `absoluteBoundingBox` 用畫布絕對座標(各 FRAME 可以放在不同的 x),程式會自己減掉 FRAME 的原點。被捲出可視範圍的節點照樣列出,座標可以超出 FRAME。
  - 同一個元件在不同情境的 `id` 不同、`name` 相同。
- `tokens.light.json`、`tokens.dark.json`:DTCG 格式(Figma 官方匯入說明),顏色 `{"$type":"color","$value":{"colorSpace":"srgb","components":[r,g,b],"alpha":1,"hex":"#RRGGBB"}}`,數字 `{"$type":"number","$value":16}`。兩檔的名稱集合相同。變數分組用巢狀物件,名稱以 `/` 接起來(例 `color/primary`),就是上面 `VariableID:` 後面那段。
- `assets/`:商品圖、插圖、圖示(PNG,3 倍大小,檔名英文)。兩個平台共用。圖示用 PNG,深淺色靠單色圖加染色,或淺深各一張。
- `<情境>.png`:每個 FRAME 一張 2 倍圖,`dark.png` 也要。
- 註記(`annotations[].label`)可用的固定開頭,一個註記一句:
  - `範例資料`:內容會變,不是固定文字。
  - `讀屏:<文字>`:讀屏名稱;會變的部分寫成 `{節點名}`,代表那個節點的文字。
  - `大字級:不可截斷`、`大字級:可截成 N 行`。
  - `最小點擊區:48`。
  - 其他說明一律用 `備註:` 開頭,給人看,程式不讀。
- 列表項目命名 `item0`、`item0.image`、`item0.name`、`item0.price`…,每列同結構,至少 5 列、名稱長短不一,其中至少一列有刪除線原價、一列缺貨。content 時清單要超出可視範圍。
- 節點 `name` 只用小寫英文、數字、`.` 與駝峰;每個要驗收的節點名稱在同一情境唯一;`screen` 是畫布本身。純排版用、不必驗收的節點以 `_` 開頭。

## 畫面程式
- 每個不以 `_` 開頭的節點,Android 設 `testTag`、iOS 設 `accessibilityIdentifier`,值就是節點名;元件的框要等於設計稿的框(不要把外距算進去)。情境裡沒有的節點,畫面也不可以有。
- 固定文字與範例資料照設計稿原文。圖片用 `assets/`。
- 不用任何需要下載的套件;字型用平台系統字型。
