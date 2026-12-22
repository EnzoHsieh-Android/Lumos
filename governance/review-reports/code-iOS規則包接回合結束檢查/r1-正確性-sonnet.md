severity: minor

整體看下來沒有擋合併的問題。我實跑了兩組測試:`-k swift` 162 過、0 敗;`-k t_doctor_lint` 54 過、0 敗。我照健檢建議在臨時 repo 一步步做:存範本、提交、加空 catch、跑 `lint-new --worktree`,會擋下。工具鏈放在家目錄外、路徑含空格和中文時,範本印出的命令也過白名單並擋得住。沒有 `.gitignore` 時 `.build/` 裡的空 catch 會被擋,跟技能文件寫的一致。

## F1 `try await` 的敘述裡只要出現 `sleep(`,整個 try 就不算,空 catch 漏報

severity: minor
blocking: 否
依據: repro: `ast-grep scan --config /Users/enzo/harness/lumos-ios-l1/configs/ast-grep/swift/sgconfig.yml --json=compact S.swift`(S.swift 分別放下列三段)
```
'do {\n try await api.send(retry: .sleep(1))\n} catch {}' -> []
'do {\n try await health.save(sleep(from: x))\n} catch {}' -> []
'do {\n try await log("going to sleep (soon)")\n} catch {}' -> []
```
引句:「- regex: '^try\s+(await\s+[^{}]*\bsleep\s*\(|((_Concurrency|Swift)\s*\.\s*)?Task\s*\.\s*checkCancellation\s*\()'」

- **失敗場景**:`send`、`save`、`log` 丟的是一般錯誤,被空 catch 吞掉,回合結束檢查放行。原因是 `[^{}]*` 會越過外層呼叫,比到引數或字串裡的 `sleep(`。
- **跟合約的落差**:這違反 S2 的字面(有錯誤傳得到就要報)。型錄與〈實務隱患〉只寫了「名字叫 sleep 的自訂函式」,沒寫引數、字串這兩種。
- **為什麼只標 minor**:要剛好寫出這種形狀才會發生,而且只漏不冤枉。
- **建議**:只認被呼叫的那條鏈本身是 `sleep`,例如把 `[^{}]*` 收成不准跨 `(` 與引號,同時保住 `Task<Never, Never>.sleep`;再把這三段加進 `t_swift_rulepack_empty_catch_shape`。不改規則的話,就在型錄的已知漏補上。

## F2 註解寫在 `catch` 與 `{` 之間,空 catch 不報

severity: minor
blocking: 否
依據: repro: 同 F1 的指令
```
'do {\n try f()\n} catch /* ignore */ {}' -> []
'do {\n try f()\n} catch // ignore\n{}' -> []
```
引句:「regex: '^catch\s*(\(?\s*(_|(let|var)\s+\w+)\s*\)?)?\s*\{\s*\}$'」

- **失敗場景**:區塊裡連註解都沒有,照 S2 要報,實際放行。訊息教人「在區塊裡寫一行註解」,寫在大括號外面也一樣過關。
- **建議**:低優先。在型錄已知漏加一句就夠,或讓正則容許這裡有註解時仍然報。

## F3 健檢的驗法第③步在 `Tests/` 底下的檔上做,不會擋

severity: minor
blocking: 否
依據: repro: 臨時 repo 裡接好規則包後,同時在 `Tests/AppTests/Helpers.swift` 與未忽略的 `.build/checkouts/Dep/G.swift` 放空 catch,跑 `python3.14 scripts/lumos lint-new --worktree`
```
擋下:這一回合碰過的工作樹改動帶進了新的問題(1 條新增告警)(狀態 blocked)
  - .build/checkouts/Dep/G.swift:2 [sw-empty-catch] …
rc=1
```
`Tests/AppTests/Helpers.swift` 沒有出現。

引句:「③在一支已提交、檔名不像測試檔的 .swift 檔加一個空的 catch(do 裡要有 try),不要提交,跑 lumos lint-new --worktree 看有沒有擋」

- **失敗場景**:SPM 專案的 `Tests/…/Helpers.swift` 檔名不像測試檔,照這句挑它來驗,結果沒擋,使用者會以為沒接好。閘本身(`_PITFALL_DIFF_TEST_PAT`)整個略過 `tests/` 資料夾。旁邊 SwiftLint 那則寫的是「不在測試資料夾」,這則少了這個條件。
- **同一處的文件缺口**:技能文件寫「規則不看資料夾名」,對規則是事實,但沒講閘會略過 `Tests/`。
- **建議**:第③步改成「不在測試資料夾、檔名也不像測試檔」;〈回合結束檢查〉補一句閘不看 `Tests/` 底下。

## 相關筆記判定
- **Systems/回合結束寫法檢查**:沒有破壞。範本的命令過白名單,`--format sarif` 恰好一次;宣告檔要已提交才跑,建議文字有講。
- **Systems/kotlin規則包**:沒有破壞。樣本排除仍只有一份定義,只多了 `.swift`;Kotlin 範本抽成共用函式後,`t_doctor_lint` 子集全過。
- **Systems/csharp規則包**:不受影響。這份 diff 沒動 C# 的規則與自檢開關,Swift 的略過清單由自己的測試守。
- **Systems/lint-declaration-health**:沒有破壞。兩則新舊提醒都不計問題數;工具鏈本體與壞 JSON 不印,有測試守。
- **Systems/lumos-cli-lifecycle**:沒有破壞。init 只印 SwiftLint 那一行,不寫宣告檔,跟筆記新增的那句一致。

臨時目錄已照指定指令刪掉,repo 沒有改動。我看到的唯一未追蹤項目是 `governance/review-reports/code-iOS規則包接回合結束檢查/`,不是我建的。

總結:最高等級 minor,三條都不擋。
