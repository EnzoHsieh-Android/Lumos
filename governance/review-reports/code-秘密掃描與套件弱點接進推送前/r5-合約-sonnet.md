severity: clean

這一輪修補(修前 b873ec7f → 修後 5370dbca)我沒找到會做出錯行為、破壞合約或讓照貼指令跑不通的問題。我用真 gitleaks 8.30.1 和變異實驗都驗過。

先講這次修補在做什麼:它把「補掃整份檔」改成只交碰到的位置附近的窗口,把「只刪不增」也算碰到,把 git 查詢上限改成 20 秒與 `budget_sec` 取大的,也放寬了設定鍵名的近名提醒。

## 已驗的主張與證據

**1. 修復效果有行為證據。** 我在 `-k` 窄子集下跑,工作副本是自己目錄裡的 shared clone,沒在被審 repo 裡跑。

- G2:`t_secret_scan_multiline_delete_only_real` 兩條通過,3.5 秒。我另手動重現:A 提交「鍵、註解、值」三行,B 只刪註解,`lumos secret-scan --diff` 擋下並報 `conf.py 第 1 到 2 行 [generic-api-key]`。
- G1:`t_secret_scan_multiline_pem_edges_real` 等跨行測試通過。
- G4:`t_secret_scan_git_each_follows_budget` 通過。
- 修前行為我沒有另外跑修前版本。歸因看變異結果和計劃預期值表標的「修前」,列為未判定。

**2. 變異實驗(各改壞一處,測試要紅)。** 九處改壞測試全紅,沒有一處照綠。

| 改壞處 | 紅的測試 |
|---|---|
| 刪除點的區間改成 `(0,0)` | `t_secret_scan_touched_window_edges` 三條 |
| `_SS_ML_CTX` 改成 5 | `t_secret_scan_multiline_pem_edges_real` 三條 |
| `_ss_git_each` 回固定值 | `t_secret_scan_git_each_follows_budget` 五條 |
| NUL 提醒拿掉「已有命中不算」 | `t_secret_scan_nul_file_reminder` |
| 查不到物件對時不再「整檔算碰到」 | `t_secret_scan_touched_window_edges` |
| 窗口完全不做 | `t_secret_scan_multiline_window_real` 三條(逾時 62 秒、非空行 60 萬),另有 `t_secret_scan_multiline_real_generic_key` 兩條 |
| 事後判命中改成整檔 | `t_secret_scan_multiline_body_swapped`、`t_secret_scan_multiline_hunk_pins`、`t_secret_scan_multiline_index_linear` |
| 窗口多一行 | `t_secret_scan_touched_window_edges` 三條 |
| 窗口取聯集改成取最後一段 | `t_secret_scan_touched_window_edges` |

**3. 獨立差分檢查。** 我造了 40 個提交、6 支檔、隨機增刪改的 repo,用 `_ss_touched` 的結果對照逐對 `git diff -U0` 手算的「新增區間加刪除點相鄰兩行」。107 對物件零不符。

**4. 大輸入。** 30 個提交,每筆改一支 30 萬行的檔和一支 2000 萬位元組單行的檔,`_ss_touched` 用 19 秒。Python 端 RSS 約 179MB(含我造資料的字串),輸出不隨內容行長度成長。逾時走既有截止時間判沒掃,不是崩潰。

**5. 窗口會不會製造假命中。** 窗口只把窗外的行換成空行。我推算過兩個窗口之間的縫隙理論上可能讓鍵值湊在一起,但事後判命中用的是碰到的位置本身,假命中離碰到的位置至少 64 行,不會重疊,所以不會報出來。

**6. 設定鍵名提醒。**
- `secret`、`secrets`、`secret_scanning`、`Secret-Scan`、`secret_scan_v2`、段裡的 `budget`、`gates`、`budget_sec_max` 都出聲。
- `security`、`securityscan`、`scan`、`gatekeeper`、`secr` 不出聲。
- 這個 repo 的真實頂層鍵(`test_profile`、`ci`、`scope` 等)都不誤報。
- 非物件的 `secret_scan` 走既有「不是物件」錯誤路徑,不崩。

**7. 合約與圖譜一致。**
- 計劃 S127 到 S131 各條款和預期值表的字面,跟程式與測試名對得上。
- `lumos lint` 該計劃 0 問題。
- `Systems/secret-scan.md` 與計劃裡「20 秒與 `budget_sec` 取大的(預設就是 60 秒)」的說法跟 `_ss_git_each` 一致。
- 技能文件 `skills/csharp-idioms/security-scans.md` 說的近名例子(`secretScan`、`secret_scanning`、`budget`)我實測都會出聲。

**8. 擋下訊息照貼可跑。** 我實際貼了擋下訊息的路徑:出路句(1 到 4)與放行指令 `lumos lint-waive secret:<指紋> --rule generic-api-key --file conf.py --note "<為什麼放行>"` 的格式都正確。我沒有真的貼它去放行再重掃,這一步列在未驗範圍。

## 三問回答

- **①原問題的修復效果有何行為證據:** 見第 1、2、3 點。G1、G2、G4、G5、G6 各有真工具或真 git 的測試,且變異會翻紅。
- **②修補處的正常、錯誤與相鄰呼叫路徑是否仍成立:**
  - 正常:`_ss_scope`、`_ss_count`、`_ss_remote_trust`、`_ss_shallow_tips` 呼叫端和測試都已同步改簽名。
  - 錯誤:git 失敗、逾時、讀不出的提交都走判沒掃或「整檔算碰到」的多掃方向。
  - 相鄰:`_lens_git_dl` 換成 `_lens_git(timeout=each)` 後行為等價,因為原本就沒傳截止時間。
- **③新發現的同一案例修前修後各是什麼:** 沒有新發現。

## 未驗範圍與保留

- 在 `-k t_secret_scan_multiline` 窗口全關的變異下,`t_secret_scan_multiline_real_generic_key` 的 `★前置★ S120` 紅過一次,內容是 `[] []`,而那條前置是直接叫工具、與被改處無關。
  - 我之後在未變異程式碼上連跑 6 次全綠,無法重現。
  - 我估了隨機值熵過低的機率約 1e-5,所以推測是偶發,不是修補回歸。這項歸因:未判定。
- 我只驗到 4096 位元 RSA(52 行)的窗口覆蓋。更長的跨行區塊只改一端時會漏,這是計劃〈照實講的限制〉已寫明的收窄。
- 真實全套與 CI 流程、推送前掛鉤端到端我沒跑,指令只跑了 `-k` 子集。
- 我沒有跑修前版本來做同案例對照,所以各條的歸因都是「未判定」。
- 變異實驗失敗時留下的測試現場,我只刪得掉從輸出看得到名字的三個。其餘因為名字沒捕到,沒有用萬用字元去刪,留給編排者處理。

自己的工作目錄 `/tmp/lumos-seat-work/code-秘密掃描與套件弱點接進推送前/合約-sonnet` 已用字面指令刪掉。

severity: clean
