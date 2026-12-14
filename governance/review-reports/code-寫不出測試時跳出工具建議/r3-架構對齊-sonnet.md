severity: minor

## 第一問:分層與依賴方向

對齊。新的剝註解改成呼叫既有的 `_kt_strip_comments` 和 `_ci_strip_comment`,上一輪自寫的 `_TEST_TOOLS_XML_COMMENT_RE` 已刪,所以沒有第二套剝註解的實作。`_TestToolsScan.build_text` 仍經 `_test_tools_blobs` 讀 git 物件,沒有另開 subprocess。依賴方向跟鄰居一樣。

對照:`scripts/lumos:45177`(`_kt_strip_comments`)、`scripts/lumos:74347`(`_ci_strip_comment`)、`scripts/lumos:46539`(`_android_build_texts`)。

有一處小的不對齊,見 F2。

## 第二問:命名與錯誤處理

大致對齊。`_test_tools_*` 前綴、回 `(data, why)` 的慣例、環境變數 `LUMOS_TEST_TOOLS_HINT` 的判法,以及資料檔的塊頭與鍵值寫法,都跟前幾輪一致。這次修補沒有動它們。

有一處不對齊,見 F1:行號說明靠字串前綴判斷。

## 第三問:第二種做法

不對齊的有 F1、F2,都不到 major。

- 剝註解:`.toml` 走 `_ci_strip_comment`,`.gradle` 和 `.kts` 走 Gradle 的 C 式,其餘走 XML。這跟 `_android_build_texts` 的分流是同一套。新寫的 `_test_tools_build_clean` 吃的是「檔名加文字」,而 `_android_build_texts` 吃的是工作樹路徑,會自己讀檔,所以沒辦法整支直接重用。判成合理,不算 major。
- 塊狀資料檔解析:`_test_tools_blocks` 的用途是帶行號的錯誤回報,跟 `_arch_tpl_blocks` 的涵蓋面不同。`_arch_tpl_blocks` 的錯誤訊息不帶行號。這個差異早就存在,不是這次修補引入的,所以不算本輪的不對齊。

### F1 行號說明靠比對錯誤訊息開頭的字串
severity: minor
blocking: 否
引句:「    if data is None and str(why).startswith("內文第 "):   # 行號是剝掉檔頭之後的:講清楚從哪裡起算,照行號找才不會找錯」
file: `scripts/lumos:75770`

- 既有做法:`_arch_tpl_blocks` 這類解析函式在產生錯誤的地方,直接把原因寫進訊息(例如 `scripts/lumos:76037` 附近的「看不懂的塊頭:…」)。
- 這次的差異:`_test_tools_blocks` 和後面的驗證在 `scripts/lumos:75640` 到 `75710` 約十二處寫死「內文第 N 行」。這次在 `_test_tools_load` 又靠 `startswith("內文第 ")` 事後加註解。
- 後果:以後有人改了那個前綴,說明就會無聲消失,而且沒有測試能抓到。`t_test_tools_read_limits` 現在驗的是「帶了說明」,但只測了塊頭看不懂這一條路徑。
- 做法:說明要寫在產生訊息的地方,或用一個共用函式組「內文第 N 行」。
- 歸因:有證據的修復造成。我用 `git show` 看修前版本,沒有這一段包裝,這是修補新增的。命令是 `git -C <repo> show f85aa42620dad92043657b46a422beaf686b4218:scripts/lumos | grep -n "之後起算"`。

### F2 `.toml` 的剝註解分流在專案裡出現第三份
severity: minor
blocking: 否
引句:「        text = "\n".join(_ci_strip_comment(ln) for ln in text.split("\n") if not ln.lstrip().startswith("#"))」
file: `scripts/lumos:46568`
file: `scripts/lumos:74375`

- 既有做法:同一行「整行 `#` 拿掉、行尾走 `_ci_strip_comment`」已經在 `_android_build_texts`(`scripts/lumos:46568`)和 `_ci_workflow_texts`(`scripts/lumos:74375`)各寫過一次。
- 這次的差異:`_test_tools_build_clean` 又複製一份。調用的底層函式是既有的,所以不算第二種做法,只是沒有抽成共用小函式。
- 兩邊的分流預設略有不同:`_android_build_texts` 是只有 `pom.xml` 走 XML,其餘走 C 式;新碼是只有 `.gradle` 和 `.kts` 走 C 式,其餘走 XML。目前建置檔清單只有 Gradle、toml、csproj、props,所以結果相同。以後若加新棧,兩邊會分歧。
- 歸因:有證據的修復造成,是修補才新增的第三份。

## 行為證據

- 實跑:`python3.14 scripts/test_lumos.py -k t_test_tools_project_scan` 是 21 過 0 失敗,`-k t_test_tools_read_limits` 是 18 過 0 失敗。
- 直接呼叫 `_test_tools_build_clean` 的三個案例結果正常:
  - `.toml`:字串裡的 `#` 保留,行尾註解切掉。
  - Groovy:`//` 與 `/* */` 都剝掉,單引號字串保留。
  - XML:`.props` 的 `<!-- -->` 剝掉。
- 沒註解掉的相依(含行尾另有註解的版本目錄行)仍算已經有,有測試對照。

## 三問的結論

1. 原問題(自寫剝法與既有不一致)的修復效果:有行為證據,已改用既有函式,分流行為如上。
2. 修補處的正常、錯誤與相鄰呼叫路徑:正常路徑實跑通過。錯誤路徑的說明,只驗到「塊頭看不懂」一條,其餘走 `startswith` 的路徑沒有逐一驗(未判定)。
3. 同一案例在修前與修後:修前沒有行號起算說明、剝註解用自寫的正規式。修後兩者都改成上述做法。

未驗範圍:合併提交 `d35520cc` 引入的主線內容、全套測試。

不對齊共 2 條,其中 major 0 條
