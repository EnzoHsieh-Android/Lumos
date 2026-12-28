severity: major

## F1 雲端步驟改成不會擋,守衛照綠
severity: major
blocking: yes
依據: repro: `python3 -I -`(只用 ast 取出測試檔裡的 `_gp_*` 函式與常數,在記憶體裡改 `ci.yml` 文字;沒有跑測試,也沒有改任何檔)
```
doctor line count 1
|| true changed True same_as_before True
continue-on-error changed True same_as_before True
if false changed True same_as_before True
```
引句:「ran = re.findall(r"python[\d.]* scripts/lumos ([a-z][a-z-]*)", live)」
`ci.yml` 裡的 `doctor --ci` 那步(第 253 行)加上 `|| true`、`continue-on-error: true` 或 `if: false` 後,讀出的結果跟原本一樣,表上仍寫「會」,而這正是測試說要擋的「表上說雲端會再查,其實沒有」。「會/只提醒」是 `_GP_CLOUD` 手寫的,沒有從設定推出來;建議把每個步驟的 `if`、`continue-on-error`、`|| true` 一起解析成指紋比對(最小做法是固定每個檢查步驟的整段文字,改了就紅),GitHub 文件對 `continue-on-error` 的說明是 "Prevents a job from failing when a step fails."(https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)。

## F2 兩列寫「不適用」但實際會擋,守衛分不出
severity: minor
blocking: no
依據: file: `docs/lumos-toolchain-knowledge/Systems/最高指導原則.md:79`
引句:「| 改到的判斷有沒有測試守 | 把程式改壞再跑測試 | 不適用 | 在規格閘裡擋,代碼審記通過之前也先擋一次」
同檔第 50 行定義「不適用」是它本身不擋,但這一列與「雲端檢查」(第 66 行,沒全綠合不進主線)都會擋。把這兩格換成「不可」後 `_gp_wrong_cells` 仍回 `[]`,因為沒登記的關卡只要求「不」開頭;建議兩格改「不可」,或改圖例,並讓「不適用」有明列名單。

## F3 單一正本守衛:加粗、換標點、只抄一半都漏
severity: minor
blocking: no
依據: repro: 同 F1 的方法,呼叫 `_gp_copies`
```
原文 caught True
粗體 caught False
頓號改逗號 caught False
只抄後半 caught False
```
引句:「換行、進引用區塊、進註解、改標點的抄本也算抄本。」
實際只正規化全形逗號,指紋也只取原話中間一小句;抄本把那句加粗、把頓號改成逗號,或只抄「能靠 AI 心證…留下證據」後半,都不會紅。建議 `_gp_flat` 一併去掉 `*`、反引號與全部標點,原話再加第二個指紋;改寫過的近似重複本來就要另一類工具(https://arxiv.org/abs/1711.04705),這點應寫明擋不到。

## F4 略過開關只掃兩支檔,筆記宣稱新增就會紅
severity: minor
blocking: no
依據: file: `scripts/lumos_tests/test_guiding_principle.py:168`
引句:「src = Path(GRAPHCTL).read_text(encoding="utf-8") + (root / "scripts/hooks/pre-push").read_text(encoding="utf-8")」
在 `pre-commit` 或 `scripts/hooks/claude/*.py` 新加一個略過變數不會紅,但表上有「提交前檢查:不可」這種列,原則篇第 117 行寫「新增開關或雲端檢查沒登記也會紅」(未實改重現,依程式讀取範圍判定)。建議掃整個 `scripts/hooks/`,或把那句改成只講這兩支檔。

---

## 三題查證結果

### 題一:清單與真實設定怎麼保持一致
| 網址 | 原文或摘要 | 我們合不合 |
|---|---|---|
| https://github.com/ossf/scorecard/blob/main/CONTRIBUTING.md | "**DO NOT** edit `docs/checks.md` directly",由 `checks.yaml` 產生。該頁沒寫 CI 怎麼驗它沒過期 | 我們是手寫表,另有手寫登記表 |
| https://cos.googlesource.com/third_party/kubernetes/+/refs/heads/release-R129/hack/lib/verify-generated.sh | "This function verifies whether generated files are up-to-date.":重新產生後有差異就失敗 | 沒採用 |
| https://pages.nist.gov/OSCAL/about/stakeholders/assessors | "allowing any drift in control implementation to be detected as it occurs" | 只有部分欄位自動比 |

**何時選哪種**(我的判斷,來源沒有直接比較):欄位能從單一結構化來源導出時用產生的;需要人判斷的敘述(「證據」「誰能放行」)手寫加測試比較合理。

**具體缺的**:一份機器讀的關卡屬性(略過變數、CI 步驟、是否擋)當唯一來源。現在 `_GP_SKIPS`、`_GP_CLOUD` 是第三份手寫資料,只驗名字集合,不驗擋不擋(F1、F2)。這也可能是前三輪一直在這張表出問題的原因。建議形狀:把「單次略過」「雲端再查」兩欄改成由登記表產生(標記區塊加重產比對),其餘欄照舊手寫。

### 題二:只有一份正本
- https://arxiv.org/abs/1711.04705:文件裡常見的是「抄了之後又改過」的近似重複,完全比對抓不到。我們是指紋完全比對,同一個洞(F3)。
- 誤報面:只比一句固定原話、又排除卷證與帳本,誤報風險低,沒看到具體誤報。

### 題三:給 AI 的守則
| 網址 | 原文或摘要 | 我們合不合 |
|---|---|---|
| https://code.claude.com/docs/en/memory | "target under 200 lines per CLAUDE.md file";矛盾的指示 "Claude may pick one arbitrarily" | `CLAUDE.md` 120 行,合;三條規則沒看到明確矛盾 |
| https://code.claude.com/docs/en/best-practices | 不能有例外的規則 "belongs in a hook";加 IMPORTANT "probably won't fix it" | 第 1 條一致;沒堆強調詞,合 |
| https://learn.chatgpt.com/docs/agent-configuration/agents-md | 合併大小上限預設 32 KiB,越靠近工作目錄的檔越優先 | `AGENTS.md` 約 16KB,合(全域檔併算後的大小沒查) |
| https://agents.md/ | 沒定長度上限 | 無衝突 |

三條短規則沒有違反上述建議,放在最前面也沒有問題。

## 可借用
- Kubernetes 的「重產後有差異就紅」,只用在表的兩個機械欄。
- 產生區塊加「勿手改,重產指令是某某」的標記。
- CI 那邊的比對改成解析步驟層級的屬性,不要只抓指令名。

## 未查到、沒做的
- 沒查到直接比較「手寫表加測試」與「整表產生」優劣的官方來源。
- 沒查 Codex 全域指示檔併算後是否接近 32 KiB。
- 依指示沒跑任何測試;F1–F3 只是在記憶體裡呼叫輔助函式。
- 沒建席位臨時目錄,所以沒有要刪的東西;repo 只讀。

總結:最高等級 major(1 條:F1),另有 3 條 minor。
