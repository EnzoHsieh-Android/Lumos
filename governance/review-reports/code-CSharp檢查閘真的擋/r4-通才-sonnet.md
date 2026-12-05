severity: major

審查範圍是 `r4-pkgB-tests.patch`(測試包),HEAD de7bdb39。

- **repo**:我沒動 `/Users/enzo/harness/lumos-csharp-port`。所有實驗都在臨時目錄做,做完已刪。
- **測試**:新增的兩支測試在原碼上全綠:`t_cs_gate_dotnet_build_errors` 34 條斷言、`t_cs_gate_r3_output_and_counts` 18 條斷言。
- **改壞實驗**:我把 `scripts/` 複製出去,逐個改壞產品碼再跑對應測試,共 9 處。其中 6 處測試變紅(抓得到),3 處照綠(g1、g2、g3 各一處)。
- **真 dotnet 9.0.117 實跑**:我在臨時 repo 對真 dotnet 跑 `dotnet-sarif` 與 `lint-new --diff`,沒找到「建置失敗卻判乾淨」或「兩邊同一錯誤卻被誤擋」的產品缺陷。涵蓋這些情形:
  - 建置前的 Exec 失敗。
  - `Copy` 失敗,訊息內含取出樹的絕對路徑。
  - 多目標框架。
  - NuGet 還原失敗(NU1101)。
  - 檔案紀錄器的 BOM 與 `1:18>` 行首節點編號。

## g1 報告資料夾被重用時,「這次寫出的報告」判法沒有測試釘住
severity: major
blocking: 是
引句:「+    fresh = sorted(name for name, sig in _dotnet_sarif_listing(out_abs).items() if before.get(name) != sig)」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos`(`cmd_dotnet_sarif` 內,pkgA 約 1760 行附近);測試在 `scripts/test_lumos.py` 的 `t_cs_gate_dotnet_build_errors`。

- **宣稱的行為**:作者說「有沒有報告」只算這次寫出的,靠比跑前跑後的修改時間與大小(鏡頭④)。
- **測試缺口**:所有「舊報告」案例都是舊檔名 `Old__net9.0__7.sarif`,而假 dotnet 只寫 `P__net9.0__1.sarif`。沒有一個案例是「同名報告被這次建置覆寫」。
- **改壞**:把判法改成 `if name not in before`,即只看檔名,退化成不看修改時間與大小。結果 `t_cs_gate_dotnet_build_errors` 仍 34 passed, 0 failed。
- **後果**:真 dotnet 在重用的資料夾覆寫同名報告時,正確碼兩次都回 rc0,改壞版兩次都回 rc2(「沒有任何編譯器報告」)。
- **重現**:對同一資料夾連跑兩次 `python3.14 scripts/lumos dotnet-sarif --project App/App.csproj --out-dir <同一資料夾>`,第二次原碼 rc=0,改壞版 rc=2。
- **歸因**:未判定。這是 r4 新增邏輯在測試上的缺口,我沒有測修前版本。

## g2 建置紀錄行的座標「(行,欄,止行,止欄)」寫法沒被釘
severity: minor
blocking: 否
引句:「+    it = m._dotnet_build_log_items(f"{sp_tree}/B/B.csproj(7): error X1: boom\n", str(sp_tree))」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos`(`_DOTNET_BUILD_ORIGIN_RE`)。

- **測試只用兩種座標**:`(行)` 與 `(行,欄)`。
- **改壞**:把 `(?:[,-]\d+)*` 改成 `(?:,\d+)?`,測試仍 34 passed。
- **後果**:四數字座標會落成「檔名帶括號」,位置對不上。這時編譯器報告裡已有的錯誤去不了重,會多合成一條。
- **證據強度**:我沒有用真 dotnet 造出四數字座標,後果只是從正規式推論。
- **歸因**:未判定。

## g3 假建置紀錄行沒有真 dotnet 的多目標框架專案後綴
severity: minor
blocking: 否
引句:「+    cs = "{CWD}/A/C.cs(1,56): error CS0029: Cannot convert 'string' to 'int' [{CWD}/A/A.csproj]\n"」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos`(`_DOTNET_BUILD_PROJ_RE`)。

- **假紀錄與真紀錄的差異**:真 dotnet 在多目標框架時,行尾是 `[.../App.csproj::TargetFramework=net9.0]`;假紀錄的行尾是 `[.../A.csproj]`,沒有 `::TargetFramework=…`。
- **產品碼對真格式是對的**:我實跑 net9.0 與 net8.0 兩個框架,兩條重複的 CS0029 去重成功。
- **測試沒釘住**:把後綴字元類改成 `[^\[\]:]+` 排除冒號,測試仍 34 passed。
- **後果**:這個改壞會讓多目標專案的專案後綴無法剝除。
- **歸因**:未判定。

## 三問與已驗主張

三問都用「同一案例、修前對修後」的格式答。**修前版本 7c46de2e 我沒有取來跑**,所以下面每一項「before」都是「未判定」。

### 一、原問題的修復效果有何行為證據
- **主張**:建置工具自己的錯誤會被合成進報告,不再整條判乾淨。
- **input**:真 dotnet 9 的 NU1101 還原失敗,與 Exec 或 Copy 在編譯前失敗。
- **expected**:`lumos-build-errors.sarif` 有該條,離開碼 2 或 0 依規則。
- **case_source**:我自建的臨時專案;與測試的 `t_cs_gate_dotnet_build_errors` 同形。
- **before**:未判定。
- **after**:NU1101 合成成功,並寫出 `lumos-build-errors.covered`。Exec 和 Copy 失敗兩邊相同時,`lint-new` 狀態為 `not-checked`。
- **attribution**:未判定,沒有修前證據。

### 二、修補處的正常、錯誤與相鄰呼叫路徑是否仍成立
- **正常路徑(只有新增告警才擋)**:成立。base 失敗、head 改 A.cs 的真跑,擋的是 `CS0169`,沒有誤擋建置錯誤。
- **兩邊同一個建置錯誤**:錯誤訊息裡帶取出樹的絕對路徑(`$(MSBuildProjectFullPath)`、`MSB3030` 的檔案路徑),兩邊仍對得起來,沒有誤擋。
- **head 新增的 `MSB3073`**:被正確擋下。
- **測試裡的假紀錄行格式**:與真 dotnet 的紀錄行形狀一致(BOM、`1:18>`、`[proj::TargetFramework=…]` 除外,見 g3)。
- **attribution**:未判定,沒有修前證據。

### 三、新發現的同一案例在修前、修後各是什麼結果
- **g1**:修前未判定。修後正確碼 rc0、改壞版 rc2。
- **g2、g3**:修前未判定。修後是測試沒釘住,產品碼本身(對真資料)是對的。

### 其他已驗與未驗
- **已驗(改壞後測試會紅)**:
  - 風險掃描輸出的消毒。
  - 改動前已抑制的告警換成現在路徑。
  - 紀錄檔的位置解析(`rel=None` 時 14 條紅)。
  - 「離開碼非 0 且沒有 error」只補一條通用錯誤。
- **未驗**:
  - 逾時砍掉時紀錄檔寫到一半。
  - 使用者額外參數覆寫 `-flp9`。
  - 方案篩選檔(`.slnf`)。
  - 多條整專案命令。
- **另外的觀察(沒有實際場景,不計為 finding)**:`_DOTNET_BUILD_LINE_RE` 對含大量連續空白、沒有冒號的單行有二次方耗時(約 6 萬個空白要 8.5 秒)。這種輸入在真實建置紀錄裡不現實。
