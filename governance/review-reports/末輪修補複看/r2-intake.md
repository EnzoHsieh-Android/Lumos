# 第二輪收貨

preflight-4: ran

| id | 席 | 問題 | 編排者怎麼驗 | 結果 |
|---|---|---|---|---|
| v1 | 修補驗收 F1 | 第 4 輪載體沒記就能開第 5 輪 | 讀 _cap_hint_round:沒載體而各席 findings 不全是 0 時回空值,原定義當成不用 | HIT |
| v2 | 修補驗收 F2 | 壞時間、壞治理帳時叫人跑的記人裁指令會拒絕 | 第一輪已直接呼叫 _cap_hint_scope 得 None;讀 cmd_loop_cap_decision 對 None 與壞帳都回 2 | HIT |
| v3 | 修補驗收 F3 | 沒帶 --spec 時仍叫人記人裁 | 讀 emit:提示不看階段一律算 | HIT |
| v4 | 修補驗收 F4 | 生效日常數與變數沒命名 | 重讀計劃,確實沒寫 | HIT |

全部是第一輪改寫帶進來或沒收乾淨的。

## 先查世界

- PRIOR-ART: v1、v3(同族「各處各判」)——OWASP 開發指南把沒有明確放行就拒絕列為預設(https://devguide.owasp.org/02-foundations/03-security-principles ),採用:看不出修了沒就當成要複看。
  方向:對 — 一處決定、多處照做的形狀不變(https://pages.nist.gov/zero-trust-architecture/glossary.html 與上面那篇),漏的是輸入分類不完整,不是形狀錯。
- PRIOR-ART: v2(同族「時間與適用邊界」)——OWASP Fail securely(https://owasp.org/www-community/Fail_securely ),採用:判斷失敗就擋,出口另給修帳與 skip。
  方向:對 — 判不了自成一類、不併進「交給人」(來源同上兩篇)。
