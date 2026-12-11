severity: minor

## 逐機制對照

**1. 通過證明帶審查等級,驗的一方只比紀錄上的欄位**
- 查了:GitHub 受保護分支文件、SLSA 驗證文件。
- 來源:https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches 與 https://slsa.dev/spec/v1.0/verifying-artifacts
- GitHub:開了「要求程式碼擁有者審查」後,涉及有擁有者的程式碼的 PR 必須由該擁有者核可。這支持「要誰核可」跟「要幾個核可」是兩條獨立要求。
- SLSA:驗證方不信建置方自報的等級。範例裡一個自稱 L3 的建置方,驗證方只信它到 L2。這是業界對自報等級的標準警告。
- 這份設計不防偽造,已在〈不做〉與〈實務隱患〉講明,所以不列 finding。
- 結論:一致。

**2. 分支上較早的高等級審查補足後來小改動(合併那一側)**
- 查了:GitHub、Gerrit、GitLab 三份文件,加上 GitHub 2023 年的核可安全更新。
- 來源:上列 GitHub 網址、https://gerrit-review.googlesource.com/Documentation/config-labels.html、https://docs.gitlab.com/user/project/merge_requests/approvals/settings/、https://github.blog/changelog/2023-06-06-security-enhancements-to-required-approvals-on-pull-requests/
- GitHub:「推新提交就作廢舊核可」是選用設定。文件明寫,擔心核可後被塞入未審內容時,作廢舊核可較安全。
- Gerrit:用 `copyCondition`(例如 `changekind:TRIVIAL_REBASE`)決定核可帶不帶到新版。
- GitLab:預設會移除舊核可,以 `git patch-id` 比對差異。
- 業界已知的風險是「核可後再塞入未審內容」。設計把這個風險當作使用者裁定的代價,寫進〈實務隱患〉,並限定「不在主線上」才補足。
- 結論:有出入但已明講,不列 finding。

**3. 生效日切開、不追溯,環境變數推遲當停用開關**
- 查了:Wingify(原 VWO)與 Datadog 的停用開關文章。
- 來源:https://wingify.com/blog/feature-flag-best-practices/(原網址 vwo.com 會 301 轉到這裡)與 https://docs.datadoghq.com/feature_flags/use_cases/kill_switches/
- Wingify 原文:停用開關要涵蓋整個影響範圍;只關一半比沒有更糟;沒測過的開關不能信。
- Datadog:上線前要在 staging 測過停用開關;連線出問題時預設保持功能開著。
- 這份設計三處共用同一支適用判斷(S7 測),推遲時提醒並記帳,壞值退回常數。
- 結論:一致。

**4. 時間讀不動的紀錄拿判定當下的時間比**
- 查了:憑證與簽章驗證缺時間戳或壞時間戳該往哪邊判。
- 來源:https://mailarchive.ietf.org/arch/msg/tls/FgYYgV81a3xWBHXwhNkhvr3e3qA/(IETF TLS 討論串:沒有可信時間時,無法可靠判斷憑證是否過期)、https://cwe.mitre.org/data/definitions/298(CWE-298,過期驗證不當)。搜尋結果的二手整理(Carbon Black 文件)提到,沒有時間戳的簽章在憑證過期後視為無效。
- 主流做法是時間不可信時往擋的方向判。設計用當下時間比,正常情況往擋,環境變數設遠期時一起停,方向一致。
- 設計自己說明了它和兩條先例的差異與理由,理由成立。
- 結論:一致。

**5. 原因句帶補救指令,另一支掛鉤比對固定字串記帳**
- 查了:Google 錯誤訊息寫作指引,以及 git 掛鉤的 stdout/stderr 慣例。
- 來源:https://developers.google.com/tech-writing/error-messages/show-fix 與 https://lore.kernel.org/git/CAJoAoZnpryUpOVHQ8sCkkF19so=OjS+B46UB1MwN=wmLqqn=Pw@mail.gmail.com/
- Google 原文:說完原因要說怎麼修,與設計一致。
- git 慣例是 stdout 給程式解析、stderr 給人看,不 grep 自由文字。靠比對輸出字串溝通是已知的脆弱做法。
- 這份設計沿用既有的 `_PREPUSH_ESCAPE_MARKERS`,新句子保留開頭,並加了 S20 守衛測試。這是既有機制的延伸,不是新引入的風險。
- 結論:有出入(業界偏好結構化訊號),但設計已用守衛測試盯住,不列 finding。

**6. 沒有審查帳就拒絕記通過,只留帶理由跳過**
- 查了:GitHub 繞過機制、SLSA 缺值處理。
- 來源:同機制 1 的兩個網址。
- GitHub:管理員與有「繞過」權限的角色預設可繞過,可另設不准繞過。這頁沒有說繞過會留紀錄(見 finding 1)。
- SLSA:建置方等級查不到時預設 L1,即最低級。
- 「查不到證據就當沒滿足」方向一致。
- 結論:方向一致,引用有一處不準,見 finding 1。

## Findings

**1. 〈依據來源〉有三處引用與原文不符**
- 引句:「受保護分支:沒有指定的核可就不能合,繞過是另一條有紀錄的權限」
- 引句:「GitLab 也有「加提交就移除核可」這個設定(它的預設值我沒查清楚)」
- 引句:「出處驗證規範:查不到對應的可信設定時落到最低等級」
- 第一處:那頁 GitHub 文件說管理員與有繞過權限的角色預設不受限制,沒有說繞過會留紀錄。
- 第二處:GitLab 設定頁明寫預設會移除核可,實查可補上。
- 第三處:SLSA 頁只在「建置方等級查不到」時預設 L1。對 provenance 缺少預期值該怎麼判,頁面沒有講,「落到最低等級」說得比原文寬。
- 這三處都不影響設計本身的方向。設計決策靠的是使用者裁定與本 repo 既有做法,不是這些引用。
severity: minor
- blocking: 否。不改的話,實作者不會做錯決定也不會做出壞系統,只是引用不準,日後查證時會誤導。

## 總結
最嚴重等級是 minor,blocking 共 0 條。六個機制沒有找到「業界已知會出事、而這份設計正在重蹈」的地方。有出入的幾處(核可後再塞入未審內容的風險、靠字串溝通)設計都已在〈實務隱患〉或守衛測試中處理。
