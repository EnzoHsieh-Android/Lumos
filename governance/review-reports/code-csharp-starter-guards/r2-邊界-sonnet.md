severity: major

### F1 照「補齊再跑一次」做完,雲端那兩步沒有寫上,兩道閘只在本機開著
severity: major
blocking: 是
引句:「steps = not cx.no_starter or ("csharp" in cx.stacks and bool(_dn_on(cx)))」
file: `scripts/new_project.py:290`
依據: repro: `lumos init --no-pull --stack csharp`(專案根放空的 Directory.Build.props),併入範本內容後跑 `lumos init --no-pull --new --stack csharp`
```
== 第一次 ==
  · C# 起始檔一支都沒寫,…照 …/configs/new-project/csharp 裡的同名檔併進去、再跑一次 lumos init --new --stack csharp。
  ✓ .github/workflows/ci.yml
STATE vuln None dn None | ci vuln-scan: False dn: False | slnx False
== 照訊息補齊後第二次 ==
  ✓ App.slnx
  · .github/workflows/ci.yml 已經有了,沒動
  ⚠ .github/workflows/ci.yml 是專案自己的,裡面沒有「套件漏洞」「守門測試與必中的壞程式」,雲端不會查;…
STATE vuln {'gate': 'block'} dn {'gate': 'block'} | ci vuln-scan: False dn: False | slnx True
== 修前版 410d2eac9,同樣兩步 ==
STATE vuln {'gate': 'block'} dn {'gate': 'block'} | ci vuln-scan: True dn: True | slnx True
```
歸因:有證據的修復回歸(上面同一組步驟在兩版各跑過一次)。
1. 專案根先有空的、只有註解的或缺內容的 `Directory.Build.props`,或只有 `root = true` 的 `.editorconfig`。這兩種我都跑了。
2. 第一次執行不寫起始檔,卻照樣寫了一支不含那兩步的 `ci.yml`。
3. 照訊息補齊再跑,起始檔寫了、兩道閘設成 block,`ci.yml` 因為已經存在而沒動。
4. 訊息說它「是專案自己的」,實際上是 lumos 上一次寫的。
5. 使用者沒有手貼 YAML 的話,本機沒查到會放行,雲端也不查。
6. 07-安裝維運寫的是「補齊再跑一次」就好,沒提還要手貼雲端步驟。
7. 測試 `lacking` 只看起始檔與設定,沒看第二次之後的 `ci.yml`,所以照樣綠。

### F2 訊息叫人併「同名檔」,但 `.editorconfig` 沒有同名範本;同一次輸出另一行又說可以不用理
severity: minor
blocking: 否
引句:「照 {TEMPLATES / 'csharp'} 裡的同名檔併進去、再跑一次 lumos init --new --stack csharp」
file: `scripts/new_project.py:150`
依據: file: `scripts/new_project.py:249`
歸因:有證據的原有漏查(「同名檔」這個說法修前版的輸出就有;F1 重現時在 410d2eac9 印出過)。
1. 只有 `.editorconfig` 少規則時,訊息叫使用者找範本資料夾裡的同名檔。
2. `configs/new-project/csharp/.editorconfig` 不存在(`ls` 回 No such file),實際的範本叫 `analyzers.editorconfig`。
3. 同一次輸出先印「寫在別的專案檔裡就不用理」,下一行又因為同一個缺口不寫起始檔、不開閘。規則寫在別處的人照第一句不處理,起始檔永遠不會寫。

### F3 只缺一步時,印出來要貼的內容仍含兩步
severity: minor
blocking: 否
引句:「more = _tpl("ci", "csharp-starter.yml") if steps else ""」
file: `scripts/new_project.py:291`
依據: repro: 既有專案只開 `vuln_scan`,`ci.yml` 留漏洞那步、拿掉守門測試那步,跑 `init --new --stack csharp`
```
⚠ …裡面沒有「守門測試與必中的壞程式」,雲端不會查;把這一段貼進步驟裡…
      - name: 套件漏洞
        …vuln-scan…
      - name: 守門測試與必中的壞程式
        …dotnet-checks…
總表:雲端檢查 — 有 ci.yml;現有紀錄裡還沒有雲端結果
```
歸因:未判定(修前版沒跑)。
1. 整段照貼,漏洞那一步會重複,跑兩次。
2. `dotnet_checks` 根本沒開,訊息仍說它缺;總表則只看開著的閘,不認為缺。兩邊說法不一致。

### F4 `bin/*`、`obj/*` 這種有效寫法被說成沒忽略
severity: minor
blocking: 否
引句:「pat = rf"/?(?:\*\*/)?(?:{name}|\[{name[0].upper()}{name[0]}\]{name[1:]})/?"」
file: `scripts/new_project.py:176`
依據: repro: 兩版的判斷式對同一份 `.gitignore` 內容各算一次
```
'bin/*\nobj/*\n'               old缺: []                new缺: ['bin', 'obj']
'**/[Bb]in/*\n**/[Oo]bj/*\n'   old缺: ['bin/', 'obj/']  new缺: ['bin', 'obj']
```
歸因:有證據的修復回歸(僅 `bin/*` 這一種)。
1. 使用者自己的 `.gitignore` 寫 `bin/*`、`obj/*`。
2. init 印「建置產物會被提交進去」,這句不是事實。`[Bb]in/**` 與 `*/bin/` 我實跑 init 時也出現同樣警告。

### 證據包兩筆
誤報: Efe500e101d7f, E002b8c24e55e 理由:76414 一帶的 `_dn_read` 與 76607 一帶 `_dc_probe` 的開檔都在 `with` 裡,離開區塊就關閉。

### 固定席筆記
- **lumos-cli-lifecycle**(re-inject 合約):我這包沒改 CLAUDE.md 注入路徑,不影響。
- **bound-tests-gate、guard-kill、lumos-cli-read、測試假綠形態的合約**:我這包改的是起始檔邏輯、它的測試和技能文件,沒碰合約綁的那幾條路徑,不影響。
- **其餘固定席**:牽連的主程式與掛鉤改動在另一包,我沒判。

### 三問
1. **上一輪的重大問題**:我只驗了第 4、5 條的 init 行為。
   - 第 4 條:缺設定時確實一支起始檔都不寫、閘不開,也講了缺什麼;但恢復路徑壞了(F1)。
   - 第 5 條:既有專案開閘後,沒有雲端檔會寫上兩步,有的話會點名(多印的問題見 F3)。
   - 第 1、2、3、6、7 條沒驗。
2. **有沒有弄壞別的或夾帶**:有,F1 與 F4。`reference.md` 把推送前閘數從 13 改成 15,我沒查證這個數字,也沒查它是否跟本輪修正有關。
3. **新檔**:我這包沒有新增檔案。

### 實跑過、沒看到問題的情形
- 空資料夾跑兩次。
- `csharp,kotlin` 跑兩次。
- 只有自己的 `.globalconfig`(僅 `is_global = true`):起始檔照寫,閘照開。
- 印出的 `gitleaks`、`ast-grep` 安裝指令確實存在,跟 07 文件一致。

### 沒驗的
沒跑任何 `test_lumos.py` 測試,沒跑 `dotnet`(用假的 `dotnet --list-sdks`),沒看另一包 `scripts/lumos` 的行為。實驗用的 `/tmp/lumos-seat-work/code-csharp-starter-guards/邊界-sonnet` 已刪。

最高嚴重度:major
