severity: minor

我逐條實跑了資源與時間這一面。查到兩條 minor,沒有 major。

## 已量到的規模(佐證,不是 finding)

量的是修訂版六在 `/Users/enzo/harness/lumos-csharp-l4-arch` 工作樹的產生器,再加本機 dotnet 9 實跑。

- **舊檔清單不是寫死在測試檔裡。** repo 有 30000 個已追蹤檔、清單 30004 筆(1.8MB)時,`--print test` 仍是 41275 位元組。所以「清單上千筆測試檔多大、編不編得過」不成立,測試檔大小與清單筆數無關。
  - file: `scripts/lumos:70382`(`_arch_tpl_legacy`)只產 JSON,測試靠 `LegacyList.ReadFiles` 在執行時讀。
- **產生器的時間。** 40 萬個已追蹤檔(30 萬支 `.cs`、10 萬支 `.java`):`--print legacy` 4.2 秒,輸出 13.9MB;`--print test` 4.1 秒。
  - 產生器用 `git ls-files`,不掃目錄,所以符號連結、`obj/`、`bin/` 對它沒有影響。
  - `_lens_git` 預設逾時 20 秒,逾時會以 rc 2 擋下,不會當成通過。
  - 預設預覽會把整份清單印出來。這點第一輪資源席 F3 已放行,我不重列。
- **測試端。** 我自建 4 層共 1 萬支 `.cs`、8 層巢狀目錄的專案:
  - new-only,清單列一半(5004 支):18 條規則全過,`dotnet test` 10 秒,最大常駐記憶體 1.07GB。
  - all 模式(不讀清單、不跑 `LegacyList`):17 條全過,9 秒,1.07GB。
  - 兩者只差約 1 秒,所以〈實務隱患〉說的「舊檔清單大小不影響」成立。時間幾乎全花在 ArchUnitNET 載入。
- **範圍內全過。** 建置 28 秒、型別 1 萬個,跟〈實務隱患〉量到的 1.2 萬型別約 4 秒同量級。

## Finding 1

severity: minor
blocking: 否。照 spec 實作不會出壞系統,只是漏報那一條的前提寫錯,而且被漏掉的情境很窄。

- 引句:「那些檔不進舊檔名單也不進新檔名單」
- 位置:〈實務隱患〉漏報,最後一個「專案把原始碼放在點開頭的目錄…」那條(snapshot 第 437 行)。括號裡還寫了「.NET SDK 預設也不編這些目錄」。
- 問題:這句有兩個前提是錯的。
  - **SDK 沒有排除巢狀的 `bin`、`obj`、`node_modules`。**
    - 我用 `dotnet msbuild -getItem:Compile` 實跑:`Sub/bin/B.cs`、`Sub/obj/C.cs`、`node_modules/x/D.cs` 都在 Compile 清單裡。
    - 只有專案根的 `bin/**`、`obj/**` 和點開頭的目錄被排除。
    - file: `/opt/homebrew/Cellar/dotnet@9/9.0.117/libexec/sdk/9.0.117/Sdks/Microsoft.NET.Sdk/targets/Microsoft.NET.DefaultOutputPaths.targets:128`,寫的是 `bin/**;obj/**`,沒有 `**/` 前綴。
  - **已追蹤的這類檔會進舊檔清單。**
    - 我在假專案裡 `git add` 了 `src/Shop.Domain/Sub/bin/B.cs` 和 `src/Shop.Domain/node_modules/x/D.cs`。
    - 產生器的 `--print legacy` 兩支都收了(輸出第 5050、7553 行)。
    - file: `scripts/lumos:70376`,`_arch_tpl_legacy_file_csharp` 對任何 `.cs` 回 True。
- 後果:
  - 洞只有一個。`WalkScopes` 剪枝後,新檔在這些巢狀目錄裡的 partial 另一半,不進 `NewTypes`。清單上同名的舊型別會保住豁免,新的半邊違規不會紅。
  - 這跟〈漏報〉第一條 partial 後門同族,只是入口多了「巢狀 `bin`/`obj`/`node_modules`」。
  - 範圍很窄:專案要在子目錄放這三種名字的資料夾,還要在裡面新增 partial。
- 修法:把括號改成「根目錄的 `bin`/`obj` 與點開頭的目錄 SDK 不編,巢狀的與 `node_modules` 照編」。「不進舊檔名單」改成「已追蹤的照進清單、新增的看不到」。

## Finding 2

severity: minor
blocking: 否。只影響測試殘留,不影響產出。

- 引句:「預設的測試只驗夾具展得開、每個情境的步驟套得上、產生器產得出來」
- 位置:〈實務隱患〉驗證深度,也就是夾具測試 `t_arch_template_csharp_fixture_scenarios`。
- 問題:情境迴圈有一個清理漏洞。
  - `_arch_tpl_cs_fixture_repo(pre)` 先呼叫 `_role_git_repo()`(`tempfile.mkdtemp(prefix="gctl-role-")`)建暫存 repo,再套 `pre` 步驟。
  - `pre` 步驟的斷言一旦丟 `AssertionError`(夾具與情境錨點字樣對不上),例外從函式裡拋出。呼叫端的 `d` 還是 `None`,`finally` 的 `if d is not None: rmtree` 不會刪那個目錄。
  - file: `scripts/test_lumos.py:118359`(`_arch_tpl_cs_fixture_repo`)、`scripts/test_lumos.py:118453`(情境迴圈的 `d = None` 與 `except AssertionError`)。
- 規模:
  - 綠燈時我實測沒有殘留。跑 `-k arch_template_csharp_fixture` 前後,`$TMPDIR` 下的 `gctl-role-*` 都是 0。
  - 紅燈時每個壞情境留 1 份,約 0.5MB(夾具 108 支檔 235KB 加 `.git`)。27 列全壞最多約 13MB。
  - 這正是全域規則〈暫存清理〉那類「測試紅時留下的現場」。
- 修法:`_arch_tpl_cs_fixture_repo` 內部包 `try/except`,失敗時先刪自己建的目錄再往外丟;或讓它把目錄先交給呼叫端。

## 逐項答覆

- **產生器掃範圍目錄(上萬檔、深層巢狀、符號連結、`obj/` `bin/` `node_modules/`):** 產生器沒有掃目錄,只用 `git ls-files`。產出的測試裡 `WalkScopes` 剪枝只走一次,我實跑 1 萬檔 8 層巢狀沒有問題。上限靠 git 20 秒逾時,逾時 rc 2。沒有發現沒上限的路徑。
- **資料檔解析(frag 與開關組合):** 產生器整體(含 git)在 40 萬檔下 4 秒,render 本身不是瓶頸。
- **輸出量與截斷:**
  - 預覽不截斷,已放行(r1 資源 F3)。
  - 失敗訊息逐筆列出,已放行(r1 資源 F4)。
  - 守衛面:產生器逾時與 `git ls-files` 失敗都是 rc 2。測試端靜態初始化丟例外(清單檔不見、`Directory.EnumerateFiles` 無權限)會讓每條測試紅。我沒找到「被截斷或逾時卻當成檢查過」的路徑。這一類無 finding,原因是失敗方向都是紅。
- **暫存檔清理:** 產生器不寫檔。測試側見 Finding 2。dotnet 實跑的 `subprocess.run(timeout=600)` 逾時時只會殺 `dotnet` 本身,`testhost` 之類的孫程序可能殘留。這只在設了 `LUMOS_ARCH_DOTNET` 才會發生,我沒實測,屬推測,所以不列 finding。
- **第二輪改動的同步:** 我核對了 `--root` 上限 194(尾巴 `.Architecture.Tests` 19 字加 `.GeneratedMSBuildEditorConfig.editorconfig` 42 字等於 61,255 減 61 等於 194),算式正確。撤除清單的六個名字、21 個名字,數量對得上。
- **沒查:**
  - 沒跑 25 種違反與 162 次實跑,沿用 H13。
  - 沒量記憶體上限下的 OOM 行為。
  - 沒量 Windows 路徑長度。

總結:最嚴重是 minor,blocking 共 0 條。

我已照派工詞刪除暫存目錄 `/tmp/lumos-seat-work/CSharp架構守衛/資源-sonnet`。
