severity: minor

### F1 不重跑名單這次改成連內容一起認,旁邊準備工作的名單仍只認名字(舊問題,與這次改動無關)
severity: minor
blocking: 否
引句:「more = [s["name"] for s in prep if s is not suite[0] and s["name"] not in PREP_STEPS]」
file: `scripts/merge_pr.py:181`
依據: repro: `cd /tmp/lumos-seat-work/code-csharp-starter-guards/r6-security && python3.14 -B probe.py`
```
prep:同名步驟夾帶檢查 -> 讀得過; 步數 14 基準 14 新檢查有跑: ['code-loop gate (push 後盾;體檢']
```
(清單裡那一條是原本就有的 gate 步驟;塞進去的檢查沒有跑。)

歸因:有證據的原有漏查。`git show 6068b6cd1:scripts/merge_pr.py | grep -n PREP_STEPS` 顯示上一版第 177 行就是只比名字。

1. 誰:使用者本人,或照常操作的 AI。
2. 從哪:改一次 `.github/workflows/ci.yml`。
3. 送什麼:在 `prep` 工作的 `Compile check` 步驟裡加一行跟主線位置有關的檢查,或再放一個同名步驟。
4. 拿到什麼:`read_workflow` 照樣讀得過,合併指令本機不跑這條檢查,仍可能說可以合。

前提是有人把這類檢查放錯工作(規定是放 `gates`),而且合併請求那趟線上仍會跑一次,所以只列次要。

## 名單實跑結果(這次改的部分)

我用改壞的流程檔實跑了 `merge_pr.read_workflow`。`gates` 工作裡沒有找到「改一次就安靜少跑、還說可以合」的路。

| 改法 | 結果 |
|---|---|
| 新步驟照正常縮排(6 格)接在最後 | 讀得過,15 步,新步驟會跑 |
| 接一個沒有名字的 `- run:` 步驟 | 讀得過,15 步,會跑 |
| 縮排打成 4、7、8 格 | 判不出 |
| 縮排打成 9、10 格(掉進 `run` 區塊) | 判不出,內容跟名單不一樣 |
| 忘了打 `- name`,直接加 `run:` | 判不出 |
| `run: \|` 改成 `run: \|-` | 判不出 |

- 名單步驟的 `with`、`env` 改了照樣讀得過。內容只比 `uses` 加 `run`,但這兩個欄位本身不會執行指令。
- 「裝齊外部工具」只比動作路徑,不看 `.github/actions/test-tools/action.yml` 的內容。在那支裡塞檢查,本機不會跑。帶 `only:` 的步驟本來也不跑那支的內容,我不另列一條。

## 其他鏡頭

- **測試造的 PATH 與捷徑:** `_css_no_dotnet` 只在測試暫存根底下建一個指向系統 `git` 的捷徑。`_NpjBox` 的捷徑指向系統工具與 Python。這些只拿來執行,不寫入。我看到的清理用 `rmtree`,只刪捷徑本身。測試環境的 HOME 已換成拋棄式目錄,沒有碰到使用者設定。
- **信箱與密鑰:** 對 `a207e5afe..d33e3d93a` 的新增行用樣式搜信箱、常見金鑰前綴與私鑰標頭,0 筆。這是樣式比對,不是完整掃描。
- **①提示注入:** 已看,無。
- **②讀寫與執行越界:** 已看,無。`dotnet` 仍經 `_lint_wt_resolve_tool` 解析,會拒絕落在 repo 裡的執行檔。
- **③非刻意繞過:** 只有 F1。
- **`_DnRun.dotnet` 拿掉 `nowatch=False`:** 效果是在 `JAVA_OPTS`、`GRADLE_OPTS` 後面多接一段關 Gradle 監看的屬性,沒看到資安影響。
- **併發類檢核題:** 範圍外。

誤報: E44f2e0583bd4, E312632f2e388 理由:第一筆是 `_dn_read` 的 `with open`,第二筆是寫探針檔的 `with open`,離開區塊就關檔。

## 三個問題

1. **宣稱修好的四件:**
   - 第 1 件成立。上面的實跑之外,`t_merge_pr_reads_real_workflow` 40 過、0 失敗。
   - 第 2 件部分驗過。`t_vuln_unknown_is_said` 31 過、0 失敗;另兩處改動只讀了程式。
   - 第 3、4 件只讀程式,沒跑。
2. **弄壞別的行為或夾帶無關改動:** 資安範圍內沒看到。`INDEX.md` 只是縮短字句。
3. **跟旁邊同類做法:** `GATE_STEPS` 比 `PREP_STEPS`、`NOT_RERUN` 嚴,差異見 F1。

## 沒驗的
- 沒跑 `dotnet`,沒跑整套測試。
- 沒跑 `t_dotnet_checks_block_and_unknown`、`t_starter_never_half`、`t_newproj_undone_said_in_code_review`、nowatch 相關測試。
- 沒驗線上 CI 的實際結果。
- 跑完第二支測試後,一分鐘負載到 51,之後沒再跑任何程序測試。

臨時目錄 `/tmp/lumos-seat-work/code-csharp-starter-guards/r6-security`(含複本與 `probe.py`)留給編排者清。

最高等級:minor
