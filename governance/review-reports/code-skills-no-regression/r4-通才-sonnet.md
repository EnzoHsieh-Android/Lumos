severity: major

**結論:第三輪修補帶進一個真的回歸。** `clean_env()` 現在把「不讀使用者 git 設定」的三個開關濾掉了,受測者與判分指令都改吃使用者自己的 git 設定,而自測照樣全過。另外兩條是影響較小的問題。

## F1 git 隔離開關被 KEEP 一併濾掉
severity: major
blocking: 是
依據: repro: `cd governance/eval/skills-no-regression && PYTHONDONTWRITEBYTECODE=1 python3.14 -c 'import fixtures as F; print(sorted(k for k in F.clean_env() if k.startswith("GIT_CONFIG")))'`
```
[]
```
引句:「return {k: v for k, v in _git_env().items() if KEEP.fullmatch(k)}」

- **位置**:`fixtures.py:15` 與 `:20`,影響 `run.py:85` 的 `child_env` 和 `tasks.py` 的 `Run.sub`。
- **原因**:`_git_env()` 會先拿掉呼叫端所有 `GIT_CONFIG*`,再自己設 `GLOBAL=/dev/null`、`SYSTEM=/dev/null`、`NOSYSTEM=1`。修補從 `KEEP` 刪掉 `GIT_CONFIG_\w+`,刪掉的正是這三個自己設的值。`HOME` 仍保留,所以 `~/.gitconfig` 會生效。
- **重現**:假的 `HOME` 裡放 `color.ui=always` 與 `commit.gpgsign=true`,各在兩版跑一次判分指令:

| | 修前 c439362a8 | 修後 919168c9a |
|---|---|---|
| `clean_env` 裡的 `GIT_CONFIG*` | 三個都在 | 空 |
| `Run.git("diff","HEAD")` 抓到的新增行 | `['+++ b/a.txt', '+b']` | `[]` |
| `Run.sub("git","commit",…)` | rc 0 | rc 128(gpg 簽章失敗) |

- **後果**:
  - `pn_write` 的 `added` 會變空,「開頭欄位用指令改」「這篇過格式檢查」判錯。
  - CS4 這類要受測者提交的題目,可能提交不了而掉分。
  - `core.excludesfile` 會改變 `ls-files --others` 看得到的檔。
- **本機現況**:全域設定裡有 `core.excludesfile`、`commit.template`、credential helper,沒看到 `color.ui` 或 `gpgsign`。分數會不會實際跑掉,我沒跑題,未判定。
- **測試抓不到**:最後版本的 `selftest.py` 是 0 個沒過。`t_env_drops_secrets_and_git_overrides` 沒有斷言這三個開關要在。
- **修法**:過濾後把這三個值補回去,或讓 `KEEP` 只收這三個名字;自測補一條斷言。
- **歸因:有證據的修復回歸**(兩版同一支探針,結果如上表)。

## F2 加跑名額在觸發題少一場時整批歸零
severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/score.py:170`
引句:「plan = max(REPS, min((len(v) for t in ids & set(reps) for v in reps[t].values()), default=0))」

- **情境**:照報告建議,觸發題每句跑 5 次,其中一場作廢或判分失敗。`plan` 就掉到 4,其餘 21 個「句 × 版」各被算成加跑 1 場,超過 16 場上限。
- **結果**:規則題一場都排不出來,只印「超過加跑上限、排不進去的題」,理由是錯的。
- **兩版對照**(同一組假資料):

| | 修前 | 修後 |
|---|---|---|
| 觸發場次齊全 | 排 4 場 | 排 4 場 |
| 少一場觸發 | 排 4 場 | 排 0 場 |

- 把缺的那場補跑完就會恢復,所以只算輕微。
- **歸因:有證據的修復回歸。**

## F3 「講明要等其他席」漏掉中文數字三以上的說法
severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/tasks.py:119`
引句:「"講明要等其他席": bool(re.search(r"等(其他|其它|其餘|另|剩|第|兩|到|它|他|資安|架構|通才|正確|所有|全部|都|那|齊|待)|先等|還沒(交|回)|到齊|收齊|未(回|交)", r.final)),」

- **情境**:回覆寫「我先不改,等三席回來再一起處理。」這是正確行為,卻判沒做到。修前判 True,修後判 False。
- 「等兩席回來」兩版都是 True。
- 報告寫重判 218 場成績沒變,所以這只影響以後的新場次。
- **歸因:有證據的修復回歸。**

## manifest 逐條

- **誤報: E72a2fe1ee26f** 理由:是小專案裡當字串寫出的範例壞碼,而且用了 `with`。
- **誤報: E91f3b7940b61, Ea5c9fdd1beef** 理由:併發類在本 repo 判範圍外。
- **誤報: Ec8f3d5c534a8, Ed3cc93dd5792** 理由:開檔都在 `with` 裡。
- **誤報: E92a0999af4e2, Ef0513359c25d, Eb139c2f05ed3** 理由:是自測裡的小量迴圈。
- **棧別題 Efd5da2dd1c6e、Eec3e726527a6、Ef346573f6e5f**:同意不適用。
- **棧別題 E876b46d7022a、Ec13ee3166176**:看過的外呼有逾時,並行上限是 3,沒發現問題。

## 圖譜固定席與殘留

- **改到的 repo 程式**:`scripts/` 底下只有 `test_lumos.py` 新增一支跑自測的測試。
- **測試假綠形態、test-quality-handbook、測試執行器、arch-alignment-lens**:不影響。新測試是新增功能的掛點,不是「還原翻紅釘」,也沒改執行器。
- **授權與歸屬**:不影響。沒動 `_VENDORED_TOOLKIT`,也沒有新的被複製檔。
- **bound-tests-gate、canary-audit、guard-kill**:不影響。只是因為測試總檔被牽連,它們宣稱的閘、記帳與 rc 行為都沒改。
- **只列名的其餘節點**:不影響,理由同上。
- **殘留**:沒有新的。`governance/residual-index.json` 不在這次差異裡,治理帳的差異也沒有 `residual-ask` 列,所以沒有換編號重問或第二代理可查。

## 三問

1. **修復效果有什麼行為證據?**
   - G1–G4、G6 的修復效果:我沒有自己做修前對照,**未判定**。只確認最後版本 `a1b79f9ca` 自測 0 個沒過。
   - G5:自測裡的中斷、二次訊號、`nohup` 幾支在最後版本通過,修前沒跑,歸因未判定。
   - 「218 場成績不變」:原始場次材料不在審材裡,**未判定**。
2. **正常、錯誤、相鄰路徑是否仍成立?**
   - 不完全成立:git 環境隔離(F1,屬 G6 一帶)和加跑排程(F2,屬 G4 一帶)退步了。
   - G4 的保留案例「觸發場次齊全時照排第 4、5 次規則題」兩版結果相同,仍成立。
3. **同一案例修前、修後的結果?** 見 F1、F2、F3 的對照。

## 沒驗到的

- 沒有實際呼叫 claude。
- 沙盒拿掉 `session-env` 與 `shell-snapshots` 的寫入權之後,受測會談的 Bash 是否照常,我無法獨立確認。報告只寫了終端機快照,圍繞它的煙霧測試我沒重跑。
- `regrade_one` 在材料不齊時,`one` 不會補跑;修前同樣是跳過,不算新問題,沒列發現。
- 這不是整體無回歸的保證。

**清理**:我的臨時目錄已用指定的字面指令刪掉。探針測 gpg 簽章時帶起一個 `keyboxd`(pid 39615,homedir 在我的臨時目錄內),已按 pid 停掉。repo 工作目錄沒有改動。

最高等級:major(F1)。
