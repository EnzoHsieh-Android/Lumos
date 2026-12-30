severity: major

### P1 認少了斜線拿掉「路徑存在」條件後,既有的合約考題在 macOS 上會紅,也和計劃寫的行為相反(角度 2、3)
severity: major
blocking: 是
引句:「return tuple(x.lstrip("/") + "/" for x in _path_spellings(*paths))」
file: `scripts/lumos:61209`
依據: repro: 用 python3.14 載入新舊兩版 `scripts/lumos`。照 `t_lint_rel_to_root_keeps_real_relative` 的做法,把 `os.path.exists` 換成對「拿掉 /private 的樹路徑」回 False,再呼叫 `_lint_rel_to_root`。用的是不存在的子路徑,沒有建檔。
```
/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/r13-probe-nonexist/proj
new: a/b.py | test expects: var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/r13-probe-nonexist/proj/a/b.py
old: var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/r13-probe-nonexist/proj/a/b.py
```
失敗場景:
1. `scripts/lumos_tests/test_087_lint_new.py:418` 的檢查「S2 拿掉 /private 之後的路徑不存在:那種寫法不認,照原樣」要求照原樣回傳。
2. 新程式不再查存在,回的是 `a/b.py`,所以 `got3 == loc3` 不成立。
3. 這格只在 `std3 != real3` 時跑,macOS 一定會跑到。Linux 的暫存路徑不在 /private 底下,整格跳過;`.github/workflows/ci.yml` 全是 ubuntu,所以雲端綠、本機全套紅。
4. 這支考題是 [[Projects/閘認回少了開頭斜線的檔案位置_計劃]] 條款 S2(`[keeps]`)綁定的測試。
5. 同一篇計劃的〈範圍〉第 1 點寫「而且拿掉之後的路徑存在時才有」,〈依據來源〉表也寫「拿掉後仍存在才拿」。這次程式改掉了,計劃、考題、重簽都沒跟著動。
6. 這次改的測試檔裡沒有 `test_087`。推功能分支時只跑「跟改動有關」的子集,這支考題沒有提到新函式名,⚠ 可能挑不到它(我沒跑挑選器)。

修法方向(擇一):
- 恢復「存在才認」,只用在認少了斜線那一支。
- 確定要改行為,就同步改考題、計劃的範圍與依據表,並重簽。

歸因:有證據的修復回歸。d72a46f0 照原樣回傳,44f085dc 回 `a/b.py`。

### P2 沒有 .NET 時改驗的那一條,lumos 自己壞掉也會綠
severity: minor
blocking: 否
引句:「return "沒有合用的 .NET:同一個專案擋下、講明判不出", rc == 1 and "判不出" in out」
file: `scripts/lumos_tests/test_ef_guard.py:247`
依據: file: `scripts/lumos:76920`
失敗場景:
1. `cmd_ef_guard` 的外層接住任何例外,在 block 模式印「判不出:lumos 內部錯誤(X)」並回 1。
2. 假設有人把 `_EfgHost.run` 改壞,開不起 dotnet 時丟 `TypeError`。在沒有合用 .NET 的機器上,7 支真 .NET 考題照樣全綠。
3. 斷言沒有確認擋下的原因是 dotnet。加上「輸出含 dotnet,且不含『內部錯誤』」就擋得住。

歸因:修復新增的斷言。修前在這種機器上是走跳過通道(整套判紅、只跑這幾支回 0),修後變成有斷言但偏寬。

.NET 8 這條路(推論,沒實跑):`ok` 為 False,照推;net9.0 專案建置失敗,印「判不出」,考題為綠。雲端上另外記一筆失敗,但之後仍繼續跑改驗的那一條。

### 其他核對結果
**① 四處合成一支**
- `_kill_mask_paths`:展開出來的寫法集合和舊版相同,行為沒變。
- `_lint_sarif_text`:多了沒解開的寫法,長的先換,順序正確。
- 專案根是 `/` 或空字串:空字串被濾掉,`_lint_slashless_prefixes("/")` 仍回 `()`。
- 建置資料夾遮蔽(原 `_xcb_prefixes`):舊版拿掉任何 `/private/` 開頭,新版只認 var 與 tmp。實際會用到的暫存位置不受影響。「檔在不在建置資料夾裡」走 `_lint_rel_to_root`,沒改到。
- 認少了斜線:唯一的行為改變就是 P1。「樹裡真的有那支檔就不還原」那道仍在。

**② 別處只認一種寫法**:我用 `rg` 搜了路徑取代與前綴比對的寫法,沒找到這批改動漏掉的。`ef_guard` 用路徑尾段對檔(`_spot`),不受兩種寫法影響。這是搜尋結果,不是逐行看完整支主程式。

**④ 夾帶與筆記**
- 沒看到無關改動。
- `test_evidence_sparse.py` 這段範圍內沒改,卻重簽了。⚠ 我沒核對 sha 與檔案是否相符。
- 兩篇 Systems 筆記的新句子和程式對得上。對不上的是沒被改到的那篇計劃(併在 P1)。

**證據包**
- 密鑰命中和 r12 比,新多出 1 筆:E12ff7192279e。
- 誤報: E12ff7192279e 理由:`r12-repair.patch` 第 1137 行是帳本內容在引述前幾輪的假帳密 `curl -u admin:abc123XYZ https://x`,主機是 `x`。
- E3fa7805b0d24 只是上一輪同一筆資源提示的行號移動(76814 → 76813)。
- 角色鏡頭 be-api-compat、be-authz:這批改動沒有端點,不適用。

**原問題的修復效果**(新舊兩版同樣輸入實跑)

| 輸入(樹是 `/private/var/folders/ab/wt`) | d72a46f0 | 44f085dc |
|---|---|---|
| 訊息裡剝路徑 | 留下 `/var/folders/ab/wt/a.cs` | `a.cs and b.cs` |
| 少了斜線的位置(樹不存在) | 照原樣 | `a.cs` |
| 摘錄遮蔽 | `<worktree>/A` | `<worktree>/A` |

- 相鄰路徑:剝訊息與遮蔽成立;認少了斜線那支有 P1。
- 新發現修前修後:P1 修前照原樣(考題綠),修後回 `a/b.py`(考題紅)。P2 修前是跳過,修後是偏寬的斷言。

**沒驗到的**
- 沒跑 `test_lumos.py`,P1 是照考題邏輯用片段重現的,不是跑該考題本身。
- 沒跑 dotnet、xcodebuild、SwiftLint,也沒跑任何 lumos 閘。
- 沒有在沒有 .NET 或只有 .NET 8 的機器上實測。

總結:最高等級 major
