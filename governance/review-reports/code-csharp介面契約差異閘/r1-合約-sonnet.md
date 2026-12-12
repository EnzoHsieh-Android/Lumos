severity: clean

我沒找到會讓這道閘做出錯誤行為、或讓文件教錯操作的問題,所以沒有逐條發現可列。下面是我實際查過的範圍。

**真跑與測試**
- 我用真的 oasdiff 1.43.0 在臨時 repo 手動跑 `lumos contract-diff`,結果符合規格。
  - 刪必填回應欄位會擋(離開碼 1),印出的 `lumos lint-waive contract:<指紋> --rule … --file …` 整行照貼就放行成功。
  - 放行之後再跑變乾淨,`--ack --all` 確實不標這一類。
  - 文件被刪會擋,指紋來源是寫死的五欄。
  - 帶 CRLF 的 YAML 照常比。中文路徑、大寫副檔名 `.YAML` 的檔照常比。
  - 環境變數 `OASDIFF_FORMAT`、`OASDIFF_FAIL_ON` 影響不到判定。
  - 推送模式帶全零舊值、`--push-state`,狀態檔的用掉秒數會累加。
  - 遠端名不存在時走「沒有基準」放行,這跟計劃 S45 的設計一致。
- 在 repo 本身跑 `-k contract_diff`,314 項全過。
- 在同一份提交的臨時複本上補跑 `-k` 子集,全綠:`t_ci_yml`、`gov_split`、`lint_waive`、`t_prepush_interrupt`、`t_prepush_next_step`。

**改壞程式看測試會不會紅(鏡頭 4①)**
我在臨時複本逐一改壞程式,綁定的測試都翻紅,共 13 處,例如:
- 拿掉 `--fail-on ERR`。
- 拿掉離開碼 0 卻帶 ERR 的對不上檢查。
- 版本下限檢查失效。
- 讀不懂設定時改判 off。
- 沒比到時不擋。
- 單支逾時的 `min(20, …)` 拿掉。
- 本機帳名單少登記 `passed`。
- 拿掉 100755 一般檔。
- 把 WARN 當 ERR。
- 不清 `OASDIFF_` 環境變數。
- 相同物件編號也叫工具。
- 放寬延後的記帳拿掉。
- 單檔大小上限拿掉。

**技能文件與圖譜筆記(鏡頭 4②③④⑤)**
- 型錄採用步驟 6 的設定寫法、副檔名限制、離開碼語意,跟程式接受的一致。
- 掛鉤逃生段、`LUMOS_SKIP_CONTRACT_DIFF`、`contract_diff.gate` 設 warn、`budget_sec` 的說明,跟程式一致。
- 頂層指令總數:`lumos --help` 實數是 108,ARCHITECTURE.md 與 reference.md 都寫 108。
- 掛鉤「12 道閘、11 支 lumos 呼叫」、bound-tests-gate 的「九道」清單,逐項數過對得上。
- `ci.yml` 裡 oasdiff 的 sha256 與官方 checksums.txt 的 `linux_amd64.tar.gz` 同值。
- `lumos lint` 對 Systems/contract-diff 與計劃筆記都是 0 問題。
- `ruff --select F,E9` 在新增程式區段沒有新告警。

**圖譜鏡頭**
派工附的固定席節點因鏡頭計算超時沒有,我沒有逐節點答。我自己讀了 contract-diff、bound-tests-gate、secret-scan、pitfalls-lint-adapter、reversibility-governance-ledger 這幾篇的改動,它們對程式行為的描述與實作一致。差異裡沒有改到秘密掃描函式本體。`_lint_waivers_split` 改成回五份,舊的取 `[3]` 的呼叫端與測試端都已同步。

**pitfalls 鏡頭**
我自己跑了 pitfalls,判高風險。
- 內建題型 4 筆(「檔案 handle 有沒有 with/確定 close」)全是誤報,四處都已經是 `with open(…)`。
- `lint:ruff` 在新增區段只有 6 條 C901(`_cd_cfg_parse`、`_cd_main`、`_cd_run`、`_cd_compare_in`、`_cd_one`、`_cd_finish`),放行檔已有 6 筆對應放行。
- 這些放行都是 AI 代簽、尚未有人 `--ack`,那是流程上待使用者複核的事,不是程式問題。

**沒做**
- 掛鉤端到端沒有真的 `git push` 實跑。
- 型錄採用步驟 1 到 4 裡 .NET 與 Swashbuckle 的版本說法,我這台機器沒有 dotnet 環境可驗,沒判。

臨時目錄已用字面指令刪除。

最高等級:clean
