severity: minor

### F1 相對的樹路徑在快取裡鎖死第一次呼叫時的工作目錄
severity: minor
blocking: 否,現有呼叫端傳的都是絕對的樹路徑,只有程序中途改工作目錄又傳相對路徑才會踩到
引句:「_LINT_SLASHLESS_PREFIX_CACHE[root] = tuple(sorted(」
`scripts/lumos:54340`(`_lint_slashless_prefixes`)以字串為鍵快取。這一份加上它共用的 `_lint_tree_prefixes`(`scripts/lumos:54329`)的實體路徑,第一次呼叫時就定死了。

- 樹的路徑若是相對的(例如 `"proj"`),實體路徑要看當時的工作目錄(cwd)。
- 改 cwd 後同一個字串再呼叫,拿到的還是舊 cwd 的前綴。
- 本改動之前,這支函式對相對位置完全不碰 root。現在每次相對位置都會經過這個快取。

重現:我在複本上讓 `os.chdir` 切到 `a/`,再呼叫 `_lint_rel_to_root("<…/a/proj>去開頭斜線 + /x.py", "proj")`,得到 `x.py`。接著切到 `b/`,對 `b/proj` 做同樣的呼叫。第二次回 `private/tmp/.../b/proj/x.py`,沒有還原。

建議:快取鍵改用 `(root, os.getcwd())`,或樹的路徑不是絕對路徑時不快取(或先 `abspath`)。另外,絕對路徑時 `/private` 那個存在性判斷也只在第一次算。同一個程序內同一個路徑字串被重建成不同形狀的機率極低,可以接受。

### 改壞實驗(複本,每次前刪 `scripts/__pycache__`;跑 `-k t_lint_rel_to_root`、`t_lint_new_slashless`、`t_lint_project_slashless`)
| 改了什麼 | 結果 | 判斷 |
|---|---|---|
| M1 字面寫法不限絕對路徑(拿掉 isabs 檢查) | S2「樹給相對路徑」那格紅 | 抓得到 |
| M2 /private 拿掉後不檢查存在 | S2「不存在不認」紅 | 抓得到 |
| M3 不要求後面有檔名(拿掉 `len(loc) > len(_pre)`) | S2「結尾斜線無檔名」紅 | 抓得到 |
| M4 不查樹裡有沒有真檔 | S2 紅 3 格 | 抓得到 |
| M5 `lexists` 換成 `exists` | S2「斷掉的捷徑」紅 | 抓得到 |
| M6 拿掉 `break` | 全綠 | 等價:同一棵樹的各種前綴不會互為字首,同一條位置不會同時命中兩個 |
| M7 拿掉快取 | S5 紅(碰檔案系統 2000 次) | 抓得到 |
| M8 `str(root)` 改成 `root` | S1 路徑物件紅(AttributeError) | 抓得到 |
| M9 前綴不加結尾斜線 | S2 紅 2 格、S3 紅 5 格 | 抓得到 |
| M10 前綴排序改成短的在前 | 全綠 | 等價:理由同 M6 |
| M11 只收字面寫法、不收實體路徑 | S1 紅、S3 紅 4 格 | 抓得到 |
| M12 `/private` 拿掉的長度改成 `len("/private/")` | 全綠 | 等價:後面還有 `lstrip("/")` 抹平 |
| M13 只對 `uri=True` 還原 | S1 `uri=False` 那格紅 | 抓得到 |
| M14 拿掉 `if x.lstrip("/")` 空字串過濾 | 全綠 | 死守衛:`_lint_tree_prefixes` 已不收空字串,樹是根目錄時前綴集合本來就空 |
| M15 完全拿掉 /private 標準化那一支 | S1 標準化格紅 | 抓得到 |
| M16 不換反斜線(與本改動無關,對照用) | 全綠 | 本改動沒涉及,不列缺口 |

沒有任何一個會造成錯誤行為的改壞逃過測試。

### 驗過成立
- 絕對路徑那條路沒有改:`os.path.isabs(loc)` 分支原樣,新程式只在 `else`(相對位置)裡。
- `uri=False` 的涵蓋清單(`_lint_project_covered`,`scripts/lumos:55633`)與 `uri=True` 的 SARIF(`_lint_sarif_claims`,`scripts/lumos:54413`)都走同一個還原,S1 兩種都驗。
- `_dotnet_build_log_line` 只對 `os.path.isabs(path)` 呼叫(`scripts/lumos:82395`),走不到新分支,C# 那兩支行為不變。我沒有逐一檢查 `_dotnet_sarif_known` 的呼叫,只用 grep 確認 `_lint_rel_to_root` 的呼叫點只有這三處。
- `_lint_tree_prefixes` 沒改。`_lint_sarif_text` 對它的使用沒有行為變化,新函式只讀它的結果。快取鍵同樣是 `str(root)`。
- root 傳路徑物件不會丟例外(`str(root)`,S1 驗過,M8 會紅)。樹是根目錄時前綴集合為空,不還原。
- 位置是真的相對路徑時,樹裡有那支檔(含斷掉的捷徑)就照原樣。
- 測試之間不汙染:S2 與 S5 換掉 `os.path.exists`、`os.stat` 等的地方都包在 `try/finally` 裡,會還原。S5 的 `orig` 是在換之前一次抓齊的。
- `_lng_fake_linter` 預設 `"asis"` 時 `uri = t`,與舊行為相同。我在複本跑 `-k t_lint_new`,286 條斷言過、39 條紅。39 條紅看到的原因與本改動無關:複本缺 `configs/ast-grep` 目錄、沒有 detekt 或 ast-grep、命令不在工作樹模式白名單。我沒有在改動前的版本重跑對照。
- 預期值是寫死的字面值(`a/b.py`、`src/我 的.py`),不是用被測函式算的。`_lsl_std` 與 S4 假工具重寫了 /private 規則,這是造輸入用的,不是算預期。
- 在 Linux 這類暫存目錄不在 /private 的機器上,S3 仍能走到新分支:`link`(捷徑)的檔名經過 `cwd` 不吻合,假工具會寫成只拿掉開頭斜線的形狀。S1 的標準化格在那種機器上改驗一條不適用的說明,已寫進斷言文字。
- 資料狀態五問:
  - 新舊版本互讀:不寫任何檔案,只改位置字串的解讀,放行檔指紋用的是還原後的相對路徑,與舊版寫對的位置一致。
  - 寫到一半:純函式加行程內快取,沒有半寫狀態。
  - 衍生資料:快取是衍生資料,只在同一個程序內有效,不落地。F1 是它唯一的過期情境。
  - 時間:/private 存在性判斷只在第一次算,實務上樹路徑在一次閘執行中不變。
  - 不可逆:沒有。
- 筆記與技能文件:`Systems/pitfalls-lint-adapter.md` 的 KEY、PITFALL 與函式實際行為一致(字面、真實、兩者拿掉 /private 三種寫法;樹裡真有檔就不還原;`[test:t_lint_new_slashless_locations_same_verdict]` 存在)。`linter精選目錄.md` 與 `skills/swift-idioms/SKILL.md` 說「設定檔有相對專案根的路徑時改用整專案宣告」,這是 SwiftLint 行為的陳述,我無法從程式驗證,依計劃筆記照單接受。

總結:最高等級 minor,blocking 共 0 條
