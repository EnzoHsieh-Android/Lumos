severity: minor

## F1 測試沒守住「`<!-- -->` 包住的段落」與「`#` 開頭的整行註解」
severity: minor
blocking: 否
引句:「kept = [ln for ln in _TEST_TOOLS_XML_COMMENT_RE.sub("", text).split("\n") if not ln.lstrip().startswith(("//", "#"))]」
file: `scripts/lumos:75680`(patch 裡 `_test_tools_build_clean`;行號為近似值,未逐行核對)

我在臨時目錄複製 `scripts/`,各改壞一處,再跑 `python3.14 scripts/test_lumos.py -k t_test_tools_project_scan`。

- 把 `("//", "#")` 改成 `("//",)`:結果 `13 passed, 0 failed`,測試照綠。測試只用了 `//` 的 Gradle 註解和單行的 `<!-- ... -->`。
- 把 `re.compile(r"<!--.*?-->", re.S)` 的 `re.S` 拿掉:同樣 `13 passed, 0 failed`。測試只造了單行的 XML 註解。
- 實際影響:`.csproj` 把整段 `ItemGroup` 跨多行註解掉,或 `libs.versions.toml` 用 `#` 註解掉某個相依,只要被改壞,就會被誤認成「專案已經有」。
- 我另跑了 toml `#` 的正常版本(未改壞的程式),它確實不算已經有。
- 計劃〈實務隱患〉寫了「`#` 開頭的行與 `<!-- -->` 包住的段落」。保護這兩條行為的測試只覆蓋了一部分。
- 這兩條不屬於驗收條款 S1 到 S7 的唯一驗證,所以只給 minor。
- 歸因:有證據的原有漏查(這是新增的測試,只能說它沒守住新行為,不是回歸)。修前版本沒有註解處理這個功能,兩版查證不適用。

## F2 建議表格式錯誤的行號跟實際檔案行號對不上
severity: minor
blocking: 否
引句:「return None, f"內文第 {no} 行:塊頭看不懂:{ln[:80]}"」
file: `scripts/lumos:75700`(patch 裡 `_test_tools_blocks`;行號為近似值)

- 重現:把 `scripts/templates/test-tools.md` 複製一份,把 `labelx:` 換掉 `label:`(檔案第 21 行),呼叫 `_test_tools_load(Path("bad.md"))`。
- 實際輸出:`(None, '內文第 6 行:stack 塊不認得的鍵或不是「鍵: 值」:labelx: Kotlin/Android')`。檔案第 21 行,訊息寫第 6 行,差 15 行(授權行與開頭說明註解被剝掉)。
- 訊息雖然寫了「內文」,但維護者照訊息去檔案裡找,會找錯地方。
- 錯誤文字裡有那一行的原文,實際不太會迷路,所以只給 minor。
- 歸因:有證據的修復回歸(部分)。修前讀檔不剝檔頭,行號等於檔案行號。修補改走 `_note_template_fill`,行號就位移了。

## 已驗主張與證據
- 三問的回答:
  1. 原問題(記憶體隨檔案大小成長、逐支開 git 太慢)的修復效果。
     - 10000 支 `.kt` 加 300 支深層建置檔的專案,`lumos test-tools` 不帶參數約 2.9 秒,印出 11 個工具列。
     - 完整說明有印「建置檔沒讀全」的提醒,正確。
     - 修前版本的環境差異:我拿 `d9830836b` 的 `lumos-before` 跑時,因為不在 repo 內讀不到建議表(FileNotFoundError),所以沒有可比的修前數字,屬環境不同,結果未判定。
  2. 正常、錯誤與相鄰路徑仍然成立。
     - 檔名帶空白、單引號與雙引號、中文:印出的照抄指令引號正確。
     - 根目錄 `-x.kt` 的 `--file=` 形式、同一檔給兩次、`locs` 為空清單、行號為 `None`、`(None, 1)`、行號為字串 `"x"`:都不丟例外。
     - `--file` 給目錄或空字串:回 2 並講原因。
     - `--repo` 指到子目錄、沒有任何提交的 repo(`--stack` 時印沒讀全提醒):正常。
     - CRLF 換行、BOM 開頭的建議表:都載入成功。
     - 裸倉庫回「不在 git 專案裡」,這點修前就是如此。
  3. 修前後行為差異。
     - 一次點名超過 200 支 `--file`,現在回 2,錯誤訊息是「讀不到 src0/d/F200.kt …超過 200 支的不讀」。修前沒有這個上限。
     - 訊息有講上限,屬設計內行為,但「讀不到」用在檔案其實存在時有點誤導。
     - 整批超過 8 MiB 總量上限時,錯誤訊息沒提這個上限,只提 512 KiB 和 200 支。這點也只算 minor,我沒獨立列成 finding。
- 沒驗的範圍:
  - 非 UTF-8 檔名:APFS 不允許建立這種檔名,在這台機器上走不到。
  - 並發與多人情境:超出威脅模型,沒驗。
  - 全套測試:沒跑。
  - 圖譜鏡頭(固定席節點未附):我只翻了 diff。
    - `Systems/test-tool-hints` 新增的 WHY 與 `[test:t_test_tools_project_scan]`、`[test:t_test_tools_read_limits]` 綁定,跟程式行為一致。
    - 計劃與驗證筆記的字面(200 支、512 KiB、8 MiB、install 與 have 擇一)跟 diff 一致。
    - 計劃寫「寫在行尾註解的仍會被當成已經有」,程式也如此,兩者一致。
    - 沒有發現破壞既有行為、合約或回傳碼的跡象。

臨時目錄已用指定的字面指令刪除。
