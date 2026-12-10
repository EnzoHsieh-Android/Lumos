# 這批實驗用到、裝了什麼

## 沒有新裝到主機的東西(到目前為止)

| 名稱 | 版本 | 來源 | 授權 | 在哪 | 怎麼移除 |
|---|---|---|---|---|---|
| 容器 `lumos-perf-exp-pg18` | 映像 `postgres:latest`(18.6,本機原本就有,沒有重新拉) | Docker 官方映像 | PostgreSQL License | Docker,只綁 127.0.0.1:55432 | `docker rm -f lumos-perf-exp-pg18`(實驗做完由我移除)。**現況:已移除**(2026-12-08)。移除前被另一個會談用來做假設性索引實驗,容器內的 PostgreSQL 套件被連帶升到 18.7(本批實驗的數字都在那之前量的);要重跑請用原映像重起 |
| NuGet 套件(還原到實驗目錄的 `nuget/`,不進全域快取) | Microsoft.EntityFrameworkCore.Sqlite 9.0.11;OpenTelemetry.Extensions.Hosting 1.12.0;OpenTelemetry.Instrumentation.AspNetCore 1.12.0;OpenTelemetry.Instrumentation.EntityFrameworkCore 1.12.0-beta.2(預覽版);以及它們的相依 | nuget.org | EF Core 是 MIT;OpenTelemetry .NET 是 Apache-2.0 | 實驗目錄 `nuget/` | 刪掉那個目錄。**現況:已刪**(2026-12-08);實驗八另外還原過 Npgsql.EntityFrameworkCore.PostgreSQL 9.0.4(PostgreSQL License)與 Dapper 2.1.66(Apache-2.0),同一個目錄、同樣已刪 |
| 容器 `lumos-perf-exp-pg17` | 映像 `postgres:17`(17.11,本機原本就有,沒有重新拉) | Docker 官方映像 | PostgreSQL License | Docker,只綁 127.0.0.1:55433 | `docker rm -f lumos-perf-exp-pg17`。**現況:已移除**(2026-12-08) |

## 用了但不是新裝的

- PostgreSQL 內建的 `pg_stat_statements` 與 `auto_explain`:官方映像裡原本就有,只在拋棄式容器裡打開。
- Docker 映像沒有新拉、也沒有刪;用到的是本機原有的 `postgres:latest`(18.6)與 `postgres:17`(17.11)。

## 還沒裝、要先確認的

| 名稱 | 版本 | 來源 | 授權 | 為什麼需要 | 會裝在哪 |
|---|---|---|---|---|---|
| MySQL 映像 | `mysql:8.4` | Docker 官方映像 | GPLv2(社群版) | 實驗 10:MySQL 手改統計的效力 | Docker 映像;容器名用 lumos-perf-exp 開頭、只綁 127.0.0.1 |
| HypoPG | 套件庫裡對應 PostgreSQL 18 的版本 | PostgreSQL 官方套件庫(映像內 apt) | PostgreSQL License | 實驗 11:假設性索引準不準 | 只裝進拋棄式容器 |
| dotnet-counters、dotnet-stryker(可不裝) | 釘當下穩定版 | nuget.org | MIT、Apache-2.0 | 實驗 12 的副路、實驗 8 的需求面對照 | 用 --tool-path 裝到實驗目錄 |

## 2026-12-08 設計審第一輪期間(實驗 14 與審查席的重現)

- 沒有裝任何新東西、沒有拉新映像。
- 編排者起過一個拋棄式容器 `lumos-perf-exp14`(本機既有的 PostgreSQL 映像,沒有對外開埠),做完已移除。
- 四個審查席各起過一個拋棄式 PostgreSQL 容器做重現(名字都以 `lumos-seat-` 開頭,用本機既有映像),各席回報已自行移除;收貨時查過沒有殘留。

## 2026-12-08 設計審第二輪期間(實驗 15 與審查席的重現)

- 沒有裝任何新東西。編排者沒有拉新映像;審查席用到的 PostgreSQL 16、17 映像各席回報是本機既有的。
- 編排者起過兩個拋棄式容器 `lumos-perf-exp15`、`lumos-perf-exp15b`(本機既有的 PostgreSQL 映像),做完已移除。
- 五個審查席起過拋棄式 PostgreSQL 容器做重現(名字都以 `lumos-seat-` 開頭),各席回報已自行移除;收貨後查過容器清單是空的。

## 2026-12-08 設計審第三輪期間(實驗 16 與審查席的重現)

- 沒有裝任何新東西、沒有拉新映像。
- 編排者起過兩個拋棄式容器 `lumos-perf-exp16`、`lumos-perf-exp16b`(本機既有的 PostgreSQL 映像,不對外開埠),做完已移除。
- 五個審查席起過拋棄式 PostgreSQL 容器做重現(名字都以 `lumos-seat-` 開頭,用本機既有的 18、17、16 映像),各席回報已自行移除;收貨後查過容器清單是空的。

