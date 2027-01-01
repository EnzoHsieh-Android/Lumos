severity: major

三條舊發現在現在的範本上都修好了。新的式子還有一個假綠的洞:步驟時限那行只要帶行尾註解,就不會被算進去。

**三條的複核**(用 `python3.14 -B -c` 等效的內嵌腳本匯入 `ci_text`,照新考題的式子實算):

| 情境 | 結果 | 讀到的值(整個工作,步驟時限) |
|---|---|---|
| kotlin 原樣 | 過 | 75,[20, 15] |
| csharp + kotlin | 過 | 75,[20, 15] |
| 整個工作 80 / 65 | 過 | |
| 整個工作 64 / 60 / 50 | 紅 | |
| 選擇點步驟 30 | 過 | |
| 選擇點步驟 31 / 60 | 紅 | |

- **行尾註解**:整個工作那一行已讀得到。
- **只扣一個步驟**:現在兩個都扣。
- **主線計劃寫 60**:已在那一行後面補上 75 與連結。

## F1 有行尾註解的步驟時限不算數,多加一步有時限的步驟仍會綠

severity: major

blocking: 否

位置: `scripts/lumos_tests/test_check_edges.py` 的 `t_edge_ci_shapes`,`own_limit` 那一行

引句:「own_limit = [int(x) for x in re.findall(r"\n        timeout-minutes: (\d+)\n", text)]」

依據:在 kotlin 範本的「套件漏洞」步驟裡多塞一個時限,照考題式子算:

| 塞進去的寫法 | 結果 | 讀到的步驟時限 |
|---|---|---|
| `timeout-minutes: 40` | 紅(正確) | [40, 20, 15] |
| `timeout-minutes: 40  # x` | **過** | [20, 15] |
| `- timeout-minutes: 40`(寫成步驟的第一個鍵) | **過** | [20, 15] |
| `timeout-minutes: '40'` | **過** | [20, 15] |
| `timeout-minutes: 40 `(行尾多一個空白) | **過** | [20, 15] |

說明:
- **合約被漏掉**:考題說明寫的是「裝得下每個自己有時限的步驟」。實際需要 20+15+40+30=105 分鐘,範本只給 75,考題照樣綠。
- **很容易踩到**:這次出事的原因就是有人在時限那行寫行尾註解。修補只讓整個工作那一行容許註解,步驟那兩處沒有跟著改。`len(own_limit) == 2` 擋不住,因為多出來的那一步根本沒被數到。
- **現有兩步加註解不會假綠**:數量變成 1,考題會紅,逼人來改,這種可以接受。漏的只有第三步以後。
- **紀錄要跟著修正**:`r1-改壞.md` 與簽章備註寫「多加一個有時限的步驟會紅」,只有不帶註解的寫法成立。
- **建議**:先數出所有縮排在步驟層的 `timeout-minutes:` 行(含 `- ` 開頭的寫法),再要求每一行都解析得出整數(允許行尾空白與註解),解析不出就紅。這支考題有簽章,改了要重簽。
- **不擋的理由**:現在的範本值是對的,洞只在以後改範本時才會發作。

## F2 考題只數「有兩步」,不看是哪兩步

severity: minor

blocking: 否

位置: 同上,時限那條 `check`

引句:「job is not None and len(own_limit) == 2 and int(job[1]) - sum(own_limit) >= 30」

依據:把官方檢查那步的 `timeout-minutes: 15` 拿掉,改掛到「套件漏洞」步驟上,結果仍然過,讀到 [15, 20]。

說明:這時官方檢查沒有自己的時限,考題看不出來。要同時做兩個改動才會發生,機率低。另外,計劃寫的是 30+20+15 再加 10 分鐘餘裕,考題只守前三項,整個工作改成 65 也會過。收貨紀錄有寫 65 會過,看來是刻意的。

## F3 接主線那行寫 3 條,只講了兩條

severity: minor

blocking: 否

位置: `docs/lumos-toolchain-knowledge/Projects/Android新專案的套件漏洞擋得住_計劃.md` 的〈審計修正紀錄〉最後一行

引句:「3 條/blocking 1/時限那行留了行尾註解,守時限的考題讀不到而變紅,而且它只扣一個步驟的時限」

依據:第一輪報告的第三條是「主線的選擇點補查計劃仍寫 60 分鐘」,這一行只描述了前兩條,接著寫「全部折入」。

說明:只是紀錄不完整,實際已經修了。

## 兩份計劃補的句子

- **選擇點補查計劃**:「2027-01-01 起是 75 分鐘」跟 `configs/new-project/ci/head.yml` 一致。「做法 5」指向 Android 計劃的 `### 5. Android Lint 四條`,那一節確實寫了 30+20+15+10=75。
- **步驟時限**:範本裡是選擇點 20(`tail.yml`)、官方檢查 15(`kotlin-hints.yml`),跟兩份計劃一致。
- **Android 計劃**:除 F3 外沒看到問題。

## 查過、沒列為發現的

- **只有 C# 的範本**:套這支考題的式子會紅(只有一個步驟時限),但考題只跑 kotlin。C# 由 `test_choice_cloud.py` 的 `t_choice_ci_wired` 守「整個工作 ≥ 步驟 + 30」,現值 75 ≥ 50。
- **整個工作那一行的其他寫法**:`75#c`、行尾只有空白沒有註解、`runs-on` 與時限之間插一行註解,三種都會紅。都是逼人來改,可以接受。

## 讀過的檔

以下路徑都在 `/Users/enzo/orca/workspaces/lumos-toolchain/machine-checks/` 底下:
- `governance/review-reports/code-android-vuln-gate-merge/` 的 `r2-snapshot.patch`(整份)、`r1-intake.md`、`r1-改壞.md`、`r1-架構對齊-sonnet.md`
- `configs/new-project/ci/` 全部七個 yml
- `scripts/new_project.py`(`ci_text` 一帶)
- `scripts/lumos_tests/test_check_edges.py`(`t_edge_ci_shapes`)
- `scripts/lumos_tests/test_choice_cloud.py`(`t_choice_ci_wired`)
- `docs/lumos-toolchain-knowledge/Projects/` 的兩份計劃(相關段落)
- `governance/anchors/scripts/lumos_tests/test_check_edges.py.json`(只看差異)

## 沒涵蓋的

- 沒跑任何測試執行器,上面的結果都是把考題的式子抄出來直接算。
- 沒在 GitHub Actions 上跑過流程檔。F1 的引號與各種寫法,我沒有另外用 YAML 解析器或平台驗證是否被接受。
- 簽章的雜湊值沒有重算,`r7-簽章清單.md` 的改動沒看。
- 沒建立任何臨時檔,也沒改動工作樹。
