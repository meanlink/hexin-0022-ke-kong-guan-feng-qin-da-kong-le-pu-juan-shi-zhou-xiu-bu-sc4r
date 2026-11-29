# 刻孔 · 管风琴打孔乐谱卷时轴修补

把参照片的节拍位置映射到实际卷材，找出落在撕损区的补孔，再由修复主管签发机台能用的坐标清单。

北渡机械乐器修复室有四名技师，接手少量需要恢复播放的旧卷。扫描仪按毫米导出读数，修复师以手头的参照片标出节拍，经常遇到走纸快慢不均、局部扫描锚点顺序颠倒，以及同一纵向位置只有个别轨道破损。过去用电子表格估算位置，再用纸条在卷面逐孔避让。系统接收锚点和现场撕损记录，产出交接给补孔台的 CSV。演示卷材和时轴均为合成数据。

| 模块 | 工作内容 |
|---|---|
| 卷材与测绘 | 录入卷材时长、长度、轨数和孔径。测量锚点可撤回，位置和轨道边界受卷材档案约束。每次测绘改动递增版本。 |
| 时轴拟合 | Worker 拟合候选时轴，把原读数和加权保序后的坐标同时留档。复用同一测绘版本的申请。 |
| 补孔排布 | 在锚点包围的范围内插值，不外推。原拟合与逐个去掉普通锚点后的合格复拟合共同圈出孔位范围；没有合格复拟合、范围可能碰裂口或越纸边、同轨净距不足的孔位一律缓打，确定触及局部撕损的孔位遮蔽。 |
| 机台交接 | 主管确认遮蔽的孔数。签发时测绘已更正的按当前版本重算，范围、拟打坐标或缓打原因变了须重新确认；签发重试不重复交接。补孔台只下载已签发单中确认安全的孔位，交接后卷材封存。 |

## 快速启动

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

| 入口 | 地址 |
|---|---|
| API 网关 | `http://127.0.0.1:18371` |
| FastAPI 直连 | `http://127.0.0.1:19371` |
| PostgreSQL 本机端口 | `127.0.0.1:17871` |
| OpenAPI | `GET /openapi.json` |

```sh
ORIGIN=http://127.0.0.1:18371
TOKEN=$(curl -fsS "$ORIGIN/auth/login" -H 'Content-Type: application/json' \
  -d '{"username":"operator","password":"operator-hexin-demo"}' | python3 -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')
curl -fsS "$ORIGIN/rolls" -H "Authorization: Bearer $TOKEN"
```

| 角色 | 演示密码 | 权限 |
|---|---|---|
| viewer | viewer-hexin-demo | 查卷材、测绘、拟合和补孔单，下载已签发清单 |
| operator | operator-hexin-demo | 另可登记卷材、录入锚点和撕损区、撤回锚点、发起拟合、创建补孔草单 |
| admin | admin-hexin-demo | 另可签发补孔单和查看审计记录 |

## 一天的修复流程

1. 09:00 查收 `OR-1912-17` 卷，技术档案为 520 mm、12 轨、6000 ms。
2. 09:15 核对 `OR-1912-17-anchor.csv` 对应的六个测绘点。第一个销钉锚点在 500 ms、41 mm，末尾仍是扫描点。
3. 09:35 发起拟合。末尾缺少销钉锚点，拟合记录进入 `needs_survey`。
4. 09:50 复测尾段销钉得到 5500 ms、455 mm，补记后重新拟合。原先倒序的 169 mm 和 165 mm 都校正至 167 mm。
5. 10:10 以补孔谱 `cue-17-F2.csv` 的 2600 ms 第 1 轨、3000 ms 第 4 和 9 轨拟定草单。位于 246 mm 的第 4 轨触及裂缝，转为遮蔽。
6. 10:30 若现场新发现尾段裂口，登记 405–415 mm、第 10–12 轨。前一草单签发时按新测绘版本重算；裂口不涉及本单孔位，范围与坐标未变，无需重新确认。
7. 11:20 主管确认遮蔽 1 孔并签发。补孔台下载两行坐标，卷材状态变成 `released`。

## 算法和接口

保序回归在节拍递增约束下最小化 `Σ wᵢ(yᵢ − ŷᵢ)²`。输入是排序后的实际扫描位置，物理销钉权重为 3，普通扫描权重为 1。输出是各锚点的拟合坐标、加权均方根误差以及最大节拍缺口。少于五个锚点、拟合范围两端缺销钉、拟合走纸距离不足 20 mm、最大缺口超过谱长的三分之一或加权误差高于 6 mm 时要求重测。两锚点之间做线性插值。相同测绘版本与依赖版本给出确定结果。

扫描点一偏，补孔就可能打在裂口上。草单因此为每个孔位留档原拟合坐标和孔位范围：范围由逐个去掉普通锚点后的合格复拟合（质量门槛与原拟合相同）与原拟合共同圈出。没有合格复拟合、范围计入孔径余隙后可能碰裂口或越纸边的孔位标记 `deferred` 缓打并记录原因；同轨拟打孔按每次拟合分别查净距（孔径加 0.25 mm 余隙），哪次不够就缓打两孔。确定触及撕损的孔位仍为 `masked` 遮蔽。签发与测绘更正同时提交、更正先成时，按新测绘版本重算草单：范围、拟打坐标或缓打原因有变化的，主管须重新确认；没变化的直接放行。签发重试返回原单不重复交接，清单只含已签发单中 `punch` 状态的坐标。

| 操作 | 请求 |
|---|---|
| 建档或查看卷材 | `POST /rolls` 或 `GET /rolls` |
| 查看及记录测绘 | `GET /rolls/{id}/survey`、`POST /rolls/{id}/anchors`、`POST /rolls/{id}/tears` |
| 撤回锚点 | `DELETE /rolls/{id}/anchors/{anchor_id}` |
| 拟合测绘版本 | `POST /rolls/{id}/calibrations`、`GET /jobs/{job_id}`、`GET /calibrations/{id}` |
| 建草单并核对遮蔽 | `POST /punch-orders`、`GET /punch-orders/{id}` |
| 签发和接单 | `POST /punch-orders/{id}/sign`、`GET /punch-orders/{id}/manifest.csv` |

角色枚举见 `core/access.py`、`core/auth_routes.py`、`migrations/001_core.sql`、`scripts/seed_demo.py` 和各路由授权。锚点来源见 `domain/survey_schema.py`、`domain/isotonic_warp.py` 与 `migrations/020_roll_survey.sql`。卷材、拟合与签发状态各自见 `migrations/010_roll_archive.sql`、`030_time_warp.sql`、`040_punch_handoff.sql` 与 `050_punch_deferral.sql`，以及 `domain/roll_archive.py`、`domain/calibration.py`、`domain/warp_store.py`、`domain/refit.py`、`domain/punch_layout.py` 与 `domain/orders.py`。

## 后端结构

| 服务或路径 | 职责 |
|---|---|
| gateway | Nginx 转发 HTTP API |
| backend | Python、FastAPI、psycopg，提供 API 和事务 |
| worker | 从 PostgreSQL 领取拟合任务，scikit-learn 计算加权保序回归 |
| db | PostgreSQL 16 保存业务、审计与任务记录 |
| redis | 保存 worker 心跳 |
| `backend/migrations/` | 领域约束、关联和版本表 |
| `backend/domain/` | 测绘、拟合、排布和签发 |
| `backend/core/` | JWT、审计、请求上下文和任务领取 |
| `backend/tests/` | 排布范围、缓打与签发重算的单元测试 |
| `backend/scripts/seed_demo.py` | 幂等加载演示卷材及三个账号 |

本地改动可用 `docker compose up -d --build --wait` 重建 API 和 worker。端口、数据库口令和 JWT 配置以 `.env.example` 为准，`SEED_DEMO` 控制启动时加载样本。将本机演示以外的部署口令换为独立值。如需完整删除演示数据，运行 `docker compose down -v --remove-orphans`。代码按 MIT License 提供。
