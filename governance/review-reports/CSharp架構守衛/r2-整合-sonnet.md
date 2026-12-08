severity: major

# 設計審 r2:整合席(三個月後接手者視角)

白話:這份設計的產生器本體我實跑過,行為跟文件講的大致對得上。撞牆的地方都在外圍:兩個棧共用同一份舊檔清單、新方案的測試框架版本、驗證用的範本放在會被清掉的暫存區。

**我實際做的事**
- 在臨時 repo 跑了 `arch-template csharp`,四層、八種開關裡的 full/outbox 一組。
- 把節點、`arch_targets` 存進圖譜,`lumos lint` 與 `lumos doctor` 全過。
- 用 `_arch_target_note_rules` 與 `_arch_target_rule_show` 量架構對齊席拿到的規則文字,25 條共約 2.5KB,遠低於 12000 字上限和每條 200 字的截斷。
- 跑了 `-k arch_template`:544 過 0 紅,跟摘要的數字一致。
- 跑了 `lumos home check --staged`,`tests/` 底下的新檔不被擋。

## Finding 1:所有 `[manual:…]` 條款與多數 REVISIT 靠的驗證夾具不在 repo 裡
severity: major
blocking: 是。三個月後沒有任何人能重跑 S9–S11、S22–S25、S40、S41 與 2027 年那幾條「在範本複本驗」的回頭條件,條款等於沒有可重現的證據。
- 位置:附錄 A、〈驗收條款〉的 manual 條款、〈REVISIT〉。
- 25 條規則的內容、編號和所有 manual 條款用的「C# DDD 範本複本」,只存在 session 暫存區 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/ddd-template/`。
- 計劃自己承認它「不是 git repo、沒有版本號」。
- S40、S41 的重現腳本 `scen.py` 在 `…/l4arch-fold/`。我查過,這個目錄現在已經不存在。
- file: `governance/review-reports/CSharp架構守衛/r1-intake.md:31` 的重現表只留了指令,沒留腳本。
- file: `git ls-files` 在 repo 內找不到範本的任何副本,只有 `skills/lumos-project-notes/commands/target-arch-ddd-template.md` 這份九條散文版。
- 撞牆步驟:重開機或清暫存後,照 S25 的 manual 條款「八種組合各拆檔存檔後跑 dotnet test」重跑,第一步就找不到範本。
- 缺的著落:〈範圍〉6 和〈要人裁〉都沒有「把範本與 `scen.py` 放進 repo(例如 `governance/` 底下的夾具)」這一項。
引句:「不是 git repo、沒有版本號」

## Finding 2:產出的測試專案只支援 xunit v2,v3 方案會編不過;原本的 v3 回頭條件已被拿掉
severity: major
blocking: 是。採用文件照字面教人「刪掉重複那幾行」,xunit v3 的方案會得到編不過的專案,而且沒有任何提示或回頭條件。
- 位置:〈摘要〉拿不準的最後一條、範圍 5 的「三步」、〈範圍〉3 的專案檔猜測。
- 產出的專案固定寫 `xunit 2.9.3` 加 `TngTech.ArchUnitNET.xUnit 0.13.5`。
- 該套件的 nuspec(用 nuget API 查到)依賴 `xunit.assert 2.4.1`。
- 另有 `TngTech.ArchUnitNET.xUnitV3`,同版本 0.13.5,依賴 `xunit.v3.assert 1.1.0`。
- 實驗:`xunit.v3` 加 `TngTech.ArchUnitNET.xUnit` 放在同一專案編譯,得到 `error CS0433: The type 'Assert' exists in both 'xunit.assert 2.4.1' and 'xunit.v3.assert 1.1.0'`。
- 產出的 `A00`、`L00` 用 `using Xunit;` 加 `Assert.True`,所以必中。
- 撞牆步驟:消費專案在 `Directory.Build.props` 統一掛 `xunit.v3`。採用文件(範圍 5)教人刪掉專案檔裡重複的套件行,留下 `TngTech.ArchUnitNET.xUnit`,編譯就紅。
- 修訂版五拿掉範圍 7 時一併刪了「xunit v3 那條回頭條件」(檔頭第 35 行),但這個風險屬於範圍 3 的產出,不屬於範圍 7。
- 需要補的做法:文件寫明 v3 要換 `xUnitV3` 套件,或補一條觸發型的回頭條件。
引句:「只測了 ArchUnitNET 0.13.5、xunit 2.9.3、net9.0」

## Finding 3:兩個棧共用同一份 `.lumos/arch-legacy.json`,第二個棧採用時預覽叫人整份覆蓋
severity: major
blocking: 是。文件字面做出來的流程會讓已經在用的 Android 舊檔豁免整份消失。
- 位置:〈範圍〉4 最後一條,以及〈範圍〉1 的預覽存放說明。
- file: `scripts/lumos:70118` 起的 `_arch_tpl_print_preview`。
- 實跑 csharp 加 `--legacy new-only`,預覽的 legacy 段標頭是「存成 .lumos/arch-legacy.json(採用之後不要重產)」。
- 同一個預覽的 targets 段才寫「已經有 arch_targets 就合併成一份」。
- 舊檔清單格式是單一 `{"files":[…]}`,產出只含這個棧自己範圍裡的檔。
- 撞牆步驟:同一個 repo 先用 `arch-template android --legacy new-only` 採用,再用 csharp 的預覽存檔。清單被 C# 檔整份取代,Kotlin 舊檔全部失去豁免,Konsist 與架構對齊席把它們當新檔審。
- 這是新增第二個棧才出現的風險。計劃把舊檔清單格式與 `_arch_legacy_*` 一族列為「都不改」,沒有一處講兩個棧同時採用。
- 〈REVISIT〉那條只寫「重跑 `--print legacy`」,是同一個棧重產,不涵蓋這個情境。
- 最小處理:csharp 預覽的 legacy 段標頭改成「已有清單就合併 `files` 陣列」,或至少多一行警告。
引句:「`.lumos/arch-legacy.json` 的格式與 `_arch_legacy_*` 一族都不改」

## Finding 4:文件同步清單漏了一篇現有筆記
severity: minor
blocking: 否。只是舊句子留著,不影響產生器行為。
- 位置:範圍 5 的「另外三處同步」。
- file: `docs/lumos-toolchain-knowledge/Systems/arch-alignment-lens.md:67` 寫「Android 專案的目標節點…由產生器 `lumos arch-template android` 照六個開關組出」。
- 同一篇的 `:101` 也有類似句子。
- 這是架構對齊席的家,會被三個月後接手的人最先讀到,讀完會以為 C# 沒有產生器。
- 清單只列了 `reference.md`、`06` 同一列、`target-arch-ddd-template.md`。
引句:「另外三處同步(整合席點出的)」

## Finding 5:S28 綁的測試不存在,Android 預設節點名那半沒有任何測試守
severity: minor
blocking: 否。行為已實作,缺的是守衛;但現在改回去沒有東西會紅。
- 位置:S28,[scope:1]。
- file: `scripts/test_lumos.py` 找不到 `t_arch_template_cli_stack_table`(我逐支確認了其他 17 支被引用的測試,只有它和 `t_arch_template_csharp_doc_matches_switches` 不存在)。
- 預期值表自己寫著「還沒有測試守」。
- 計劃把這支測試排在範圍 5 落地時才寫,但它守的是範圍 1 的行為:argparse 的 `--node` 預設改成 `None`、Android 仍是 `Systems/Android目標架構`。
- 這個行為在 S27(C# 那半)有測試,Android 的那半沒有。
引句:「[test:t_arch_template_cli_stack_table]」

## Finding 6:〈不做〉裡兩句對「RULE 綁的測試」互相矛盾,同 repo 另一份計劃已經量到會假紅
severity: minor
blocking: 否。不改也不會做出壞系統,但接手的人會被誤導去跑一個沒必要、也可能假紅的驗證。
- 位置:〈不做〉第一點最後一句,與同段「不讓 bound-tests 的波及計算認 `arch_targets` 範圍。對策:規則只用 RULE 行」。
- 前者要求「在消費專案跑一次綁定測試閘」驗證 RULE 綁的測試;後者說閘根本不看這批 RULE。
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md:39` 記了:`TreatNoTestsAsError` 在多測試專案的方案裡,只要有一個專案對不到篩選就整個回 1,綁的那支明明通過。
- 架構測試專案本來就是第二個測試專案,所以真跑起來就會碰到這個假紅。
- 建議:把兩句合成一句,寫明「RULE 行的 `[test:]` 不經綁定測試閘,已知內建指令在多測試專案方案會假紅,見該計劃」。
引句:「沒驗的:產出的 RULE 行綁的測試,用內建指令實際跑不跑得到」

## 其餘各節
已讀,無 finding:
- 〈摘要〉、〈白話〉、〈為什麼〉。
- 〈範圍〉1、2:`_ARCH_TPL_STACKS` 欄位、`_arch_tpl_args_error`、硬套防呆、四層檢查,實跑都如文件所說。
- 〈依據來源〉、〈舊否決比對〉。
- 〈回退〉:撤除清單 21 個名字,我逐一對過存在。
- 〈審計修正紀錄〉:35 條、放行 5 條,數字對得上。

### 特別看的幾點
- **`arch_targets` 與 `_arch_target_*` 的銜接:** 通過。宣告讀回、doctor 命中檔數、規則文字長度都正常(如上)。
- **安裝與更新:** 通過。`_VENDORED_TREE_FILES` 已登記 C# 資料檔。`_note_template_fill` 先找專案內、退回工具安裝樹。slim 版已凍結(`slim/FROZEN.md`),不涉及。
- **改過的地方有沒有漏同步舊數字(r1 第 ④ 類):** 規則數 25、22、18、16,各組基線過數,`events=none` 的敘述都一致,沒找到漏改。
- **ArchUnitNET 與框架版本:** 只有 Finding 2 一處有證據。net9.0 與 SDK 版本的猜測計劃已標明,我沒有具體撞牆步驟,不列。

## 實務隱患(此功能碰到的風險類)
- **併發:** 無。產生器唯讀,範圍是單人單會談。
- **效能與資源:** 無新增。目錄掃描一次加剪枝,計劃有量到數字。我另量了規則文字注入大小,遠低於上限。
- **回滾路徑:** 文件講的 `git revert` 加核對清單可行。
- **守衛面:**
  - 新舊工具混用:舊的 vendored `lumos` 沒有 csharp 列,argparse 回 rc 2「只收 android」,無害。
  - 既有 Android 專案:輸出逐位元組比對的測試在,544 過。
  - 還沒有 `arch_targets` 的 C# 專案:產生器只印不寫,沒有副作用。
  - 例外:Finding 3 的兩棧共用清單風險。

## 計劃牽連節點逐條判
- `Systems/bound-tests-gate`、`design-loop`、`slim-install-安裝器`、`slim-uninstall-一行卸載`、`lumos-cli-lifecycle`、`lumos-cli-read` 的 ★INVARIANT★:不影響。
- 它們只牽連 `governance/anchor-baseline.json`,這份設計只會因為改 `test_lumos.py` 而需要 `anchor approve`,計劃已寫明。
- 沒有改任何閘的判定,也沒有碰 slim 版或 CLAUDE.md 注入。
- `Systems/android-arch-template`:`responsibility` 更新與 WHY 補充不破壞它的行為。它已有的 WHY「不選每個開關組合各放一份範本」與這份一致。
- `Issues/架構對齊席與棧別檢核題可能相反`:不牴觸,不改審查席。

最嚴重 severity:major,blocking 共 3 條(Finding 1、2、3)。

臨時目錄 `/tmp/lumos-seat-work/CSharp架構守衛/整合-sonnet` 已用字面指令刪除。
