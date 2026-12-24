severity: major

## F1 — repo 裡只要有任何子模組,本 repo 新寫的測試標 [keeps] 就擋不下來了
severity: major
blocking: 是
引句:「return links is False or _root_touches_gitlink(rr, root, links)」
依據: repro: 臨時 repo 掛一個無關的子模組 `third_party/dep`,先提交計劃、再加 `t_brandnew`,呼叫修前與修後的 `_spec_gate_high_keeps`
```
plain   after  ✗ …測試在計劃建立前的提交樹裡不存在:S1 t_brandnew … , True
withsub after  這幾條沒驗——測試在子模組或別的 repo,或 git 讀不到舊版本的內容…:S1 t_brandnew , False
withsub before ✗ …測試在計劃建立前的提交樹裡不存在:S1 t_brandnew … , True
```
file: `scripts/lumos:16877`(`_high_keeps_elsewhere`)、`scripts/lumos:16852`(`_root_touches_gitlink`)

- **情境**:預設平台根就是整個 repo,這時 `rel == ""`,只要 `links` 非空就回 True。任何一個跟測試無關的 vendor 子模組,都會讓風險高計劃的這條檢查整個不擋。
- **後果**:S3 寫「綁的測試在計劃建立前不存在,系統應擋下」。S4 放行的是「測試在別的 repo、子模組」,這支新測試兩者都不是。
- **要讓編排者知道的另一面**:計劃〈做法〉範圍 2 明寫了這個取捨(「分不出來就不擋」),`t_spec_gate_high_keeps_unverifiable` 也刻意略過這個組合。它會印「沒驗」,不是靜默放行。要接受就得附理由,並讓 S3 跟〈做法〉一致。
- **其實多半分得出來**:名字在主 repo 目前的樹裡找得到(`git grep` 不加遞迴只看主 repo),但計劃前的主 repo 樹沒有,通常就是本 repo 的新測試。例外是測試後來從子模組搬進主 repo。
- **歸因**:有證據的修復回歸(修前擋、修後放)。

## F2 — `git grep` 在錯誤輸出印任何無害警告,「確定沒有」就變成「沒查成」
severity: minor
blocking: 否
引句:「if g.returncode == 1 and g.stderr.strip():   # 檔案內容讀不到時 git grep 照樣回 1,只在錯誤輸出留一行(git 2.54 實測)」
依據: repro: `.gitattributes` 放一行 `*.py !!bad=1`,其餘同 F1 的 plain 案例
```
badattr after  這幾條沒驗——…:S1 t_brandnew , False
badattr before ✗ …不存在:S1 t_brandnew … , True
  grep 1 '!bad is not a valid attribute name: .gitattributes:1\n'
```
file: `scripts/lumos:16833`

- **情境**:檔案內容全部讀得到,只是屬性檔有一行寫壞。所有找不到的測試都被歸成「沒查成」,擋不下來,訊息還說成子模組或讀不到舊版本。開著 `GIT_TRACE` 這類會讓 git 固定寫錯誤輸出的環境,推測同樣如此(這一點未實跑)。
- **歸因**:有證據的修復回歸。

## F3 — repo 裡另有一個沒登記成子模組的巢狀 repo,早就有的測試仍被當成新測試擋下
severity: minor
blocking: 否
引句:「回 f(平台):這個平台的測試有沒有可能不在計劃所在 repo 的提交樹裡。平台根在 repo 外(隔壁 repo)、或跟子模組有關 → True」
依據: repro: `.gitignore` 寫 `lib/`,`lib/` 是自己的 git repo、裡面早有 `t_old`,平台 `lib` 的根指向它
```
(['[spec-gate] 既有行為: ✗ — …測試在計劃建立前的提交樹裡不存在:S1 t_old。keeps 只給早就有的測試;改法:把 [keeps] 拿掉…'], True)
```
file: `scripts/lumos:16864`

- **情境**:平台根在 repo 目錄內、又不是 gitlink,兩個「別處」判斷都不中,訊息叫人拿掉標記。這跟症狀③是同一類(測試不在本 repo 的提交樹),修補只涵蓋隔壁 repo 和子模組。
- **歸因**:有證據的原有漏查(修前走同一條「找不到就擋」的路)。

## F4 — 「有重疊就當總表」在共用參考筆記兩邊都列時會誤擋
severity: minor
blocking: 否
引句:「# 最外層有的當「每席共用」、有的當「各包的總表」:跟這一席有重疊就是總表,只看這一席自己的;沒重疊才併進來」
依據: repro: 整份 2000 行;最外層 `[pkg-rest(1700), common.md(40)]`,這一席 `[pkg-code(300), common.md]`,行數填 2000
```
沒有共用筆記 放行
這一席也列了共用筆記 ['擋下:…', '    r1-pkg-code.patch:300 行', '    common.md:40 行']
```
file: `scripts/lumos:28886`

- **情境**:兩包都給了這一席(一包寫在最外層當共用材料),只因 `common.md` 兩邊都寫了,最外層整個被丟掉而誤擋。補整份快照進派工單仍可記帳,所以出得去。
- **現有資料**:拿歷史帳回放,沒看到這個形狀造成的擋下(只粗看過清單)。
- **歸因**:有證據的原有漏查(照程式讀,修前合併加總同樣不等於整份、也會擋;修前這個案例我沒實跑)。

## 三問
1. **原症狀修好了嗎,有什麼行為證據**
   - **①記帳誤擋(讀不到、相對路徑、說明文字、參考筆記)**:修好。`t_canary_scope_lines*` 48 綠。
   - **歷史帳回放**:超過 1800 行、有迴圈/輪次/席名的 1011 組,修前版擋 236、修後版擋 126;沒有任何一組是修後新增的擋下。修後的擋下清單我粗看過,都是只給單包或修補包,沒看到明顯誤擋。
   - **②最外層總表**:測試案例都過;剩 F4 這個角落。
   - **③別的 repo、子模組、讀不到舊版本**:修好。`t_spec_gate_high_keeps*` 22 綠;巢狀 repo 仍漏(F3)。
   - **④只靠人驗的 [keeps] 在淺複製**:修好,2 綠。
   - **⑤舊字比對的測試**:`t_kotlin_rulepack_check_unchanged` 不設時限時 26 綠。預設 180 秒時限下本機兩次都逾時(實跑約 226 秒);是不是機器負載造成的我沒查,推送前值得留意。
2. **修補處與相鄰路徑**
   - 子模組判斷抽成 `_root_touches_gitlink` 後,跟原 `_NsTrJudge` 的邏輯逐字相同;`t_note_shape_test_refs` 76 綠(`-k t_ns_tr` 選中 0 個)。
   - `_test_name_in_rev` 對既有呼叫端的回傳值不變。
   - 風險低那條路的判定,除了淺複製多了「有綁測試才擋」之外沒動。
   - `_spec_gate_ruled_ids` 在兩條路都是「認到的人裁條款不受存在性檢查」,意思相同。
   - 弄壞的行為是 F1、F2。
3. **同一案例修前修後**:見 F1、F2(修前擋、修後放);F3 是修前就有;F4 修前只靠讀碼判定。

## 固定席筆記
- **guard-kill**(rc 優先序、`--json` 純淨):不影響。修補沒碰 guard kill。
- **design-loop**(處置閘第五步):不影響。沒碰處置閘,只改規格閘的既有行為段與記帳前核對。
- **lumos-cli-read**(search 濾 superseded):不影響,沒碰搜尋。
- **bound-tests-gate**:不影響。沒碰 code-loop check 跑綁定測試的路徑。
- **lumos-cli-lifecycle**(re-inject 保留 sentinel 之外內容):不影響,沒碰注入。
- **kotlin規則包**:修補只改測試的輸出形狀比對,相符。
- **pitfalls-code-loop、loop-convergence-recording**:記帳只多一道擋下,帳格式不變。
- **只列名的節點**:沒有逐篇讀;就修補差異看,沒碰到它們描述的路徑(規格閘與 canary-audit 兩篇有跟著改)。

## 殘留與證據包
- **新增殘留**:沒有。`49acc21a3..5efcdc6b9` 沒改 `governance/residual-index.json`,治理帳新增的 21 行裡 `residual-ask` 為 0,所以沒有問答換編號或改字重問、也沒有第二代理要核對。

誤報: Efbb40658ed3e 理由:`_newline_count` 用 `with open` 讀,先擋掉非一般檔,例外也有接。

## 其他
- 我的臨時目錄,以及跑紅測試留下的兩個 `gctl-run-*` 現場,都已刪除。
- 被審目錄裡 `docs/.kill-log.jsonl` 與 `docs/.governance-log.jsonl` 顯示有改動。kill 帳那一行是對 canary-audit 合約跑的變異紀錄,不是我跑的指令,我沒有動它。

最高嚴重度:major(F1)。
