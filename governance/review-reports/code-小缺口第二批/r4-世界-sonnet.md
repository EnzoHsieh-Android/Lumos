severity: minor

## F1 — 新寫的 Issue 說標錯 `[keeps]` 時會印「條款全是人工驗」,只有部分條款標錯時其實什麼都不印

severity: minor
blocking: 否
引句:「標 `[keeps]` 的測試在計劃提交之前就在 repo 裡。標錯的話,跑選擇點時會印」
依據: `_choice_guard` 只略過標了 `[keeps]` 的那幾條(`if r.get("state") != "bound" or r["id"] in keeps: continue`)。「沒有可守的測試(條款全是人工驗)」這條路只在守的測試清單整個是空的時候才走(`if not guard["tests"]`)。這項是讀程式判斷的,沒有另外實跑。
file: `scripts/lumos:105455`、`scripts/lumos:109574`、`docs/lumos-toolchain-knowledge/Issues/標錯既有行為的測試沒有可靠的檢查.md:45`(同檔第 22 行的「一個壞法都不跑」也同樣說過頭)

失敗情境:計劃有 S1、S2,只有 S1 的新測試被標成 `[keeps]`。選擇點照樣用 S2 的測試跑壞法,S1 的測試被靜默跳過,不會印那一句。照〈現在怎麼繞〉的人看不到訊息,會以為沒有標錯。建議改成「只有全部條款都標了才會印;部分標錯沒有任何提示」。

歸因:有證據的修復回歸(只是筆記文字)。`git show <版本>:<該 Issue 檔> | grep -c '標錯的話\|一個壞法都不跑'`,主線 49acc21a3 與修前 9605df01d 都是 0,修後 61b4e76d3 是 2。

## 三問

**① 修復效果有何行為證據**

這次修補是把範圍 ② 整段拿掉。
- `scripts/lumos` 與 `scripts/test_lumos.py` 對主線 49acc21a3 的差異裡,已經沒有規格閘的任何改動,只剩 ①③④。
- 我在三個版本各建小 repo 跑 `spec-gate --no-run`,看離開碼:

| 情境 | 主線 | 修前 | 修後 |
|---|---|---|---|
| 風險高,新測試標 `[keeps]` | 0 | 1 | 0 |
| 風險高,C# `類別.方法`,早就有 | 0 | 0 | 0 |
| 風險低,C# `類別.方法`,早就有 | 1 | 0 | 1 |

- 修後跟主線一致。風險低的 C# 誤擋回來了,屬於派工詞說的預期行為,Issue〈症狀〉也有寫。
- 修前症狀(C# 同名、名字帶引號、子模組)我沒有逐一重現。依據是那段程式已經整段不在。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立**

成立。`-k` 子集全部通過:

| 子集 | 通過數 |
|---|---|
| `canary_scope_lines` | 49 |
| `drift_ack` | 62 |
| `catalog_unverified` | 16 |
| `spec_gate` | 737 |
| `csharp_lab_fixes2` | 43 |
| `gov_stats` | 134 |

都是 0 失敗。被刪的幾個函式,呼叫端都已換回主線寫法。

**③ 新發現的案例在修前、修後各是什麼結果**

只有 F1。那句話修前不存在,修後存在。

## 世界鏡頭逐題結論

**1. 寫入只能追加的帳之前先擋:已查,沒有問題。**
- 外面沒有權威標準。[搜尋到的做法](https://workos.com/blog/audit-log-write-reliability)一致提醒:最糟的是「默默漏掉」,擋下要留紀錄。
- 這裡擋下會記治理事件,統計也多了一格,這部分有做到。
- 差異(不列發現):判不準時放行不印任何字,事後分不出「核對過沒問題」和「沒核對到」。結果不會錯,計劃也明寫「不擋也不多印」。

**2. 行數怎麼算:已查,沒有問題。**
- [Python issue 12855](https://bugs.python.org/issue12855) 證實 `splitlines()` 會在換頁、U+2028 等字元切行。
- `wc -l` 只數換行字元,所以 CRLF 算一行;結尾沒換行會比編輯器或 git 看到的少一行([git 端的說明](https://www.gnu.org/software/hello/manual/diff/Incomplete-Lines.html))。
- 手冊教 `wc -l`,程式也用同一種數法。用別的數法填只會對不上而放行,方向是少擋。

**3. 寬限到期拆舊段:已查,沒有問題。**
- [Parallel Change](https://www.martinfowler.com/bliki/ParallelChange.html) 只要求拆之前所有使用處都已搬完,沒有給檢查清單。
- 寬限 2026-11-05 已過,沒欄位的舊紀錄本來就失效,這次只改了失效原因的字。
- 寫入端對這三種照留一定寫 `until` 或 `tracked_in`。舊常數在程式裡沒有殘留引用,只剩一支斷言它已不存在的測試。

**4. 違規清到零後改成失敗:已查,沒有問題。**
- [ESLint 文件](https://eslint.org/docs/next/use/command-line-interface)記的副作用是:工具或規則升級會冒出新的失敗。
- 這裡判的是本庫自己的型錄,不隨外部版本漂移。
- 「標(出處不全)」是一條逃生口,有人可能拿它繞過,這是設計上允許的。`catalog_unverified` 子集通過。

**5. 依據來源網址**

計劃表上四列都打開讀過,內容與表上寫的相符:
- Python issue 12855。
- Parallel Change。
- ESLint `--max-warnings`。
- 第一列引的是使用者原話與 Issue,不是網址。

Issue 引的兩個網址:
- [Mozilla bug 1619693](https://bugzilla.mozilla.org/show_bug.cgi?id=1619693):相符,它比兩個時點的測試清單,列出增減的測試。
- [lore 那一篇](https://lore.kernel.org/all/20230721110206.32921-1-alexis.lothore@bootlin.com/T/):**未核實**。抓取回 403,我沒有繞過。搜尋只找到同一作者談「missing tests」比對的相近系列與 [Bootlin 的說明文](https://bootlin.com/blog/continuous-integration-in-yocto-improving-the-regressions-detection/),不能確認就是那一封。

## 新增殘留

派工詞說這份清單算不出來,要自己翻差異:`governance/residual-index.json` 相對主線沒有改動;`docs/.governance-log.jsonl` 新增的 32 行裡沒有任何殘留或判測不到的紀錄。所以沒有要逐條回答的問答。

## 其他

- 我的臨時目錄 `/tmp/lumos-seat-work/code-小缺口第二批/世界-sonnet` 已刪。
- 被審工作目錄沒有寫入。
- 沒有設任何 `LUMOS_SKIP_` 開頭的環境變數。
