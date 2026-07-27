# 小说知识库 Plus

当前仓库处于 V1 阶段 0，仅提供 API、Worker、PostgreSQL 与系统状态页的独立工程骨架

## 启动

从示例创建本机 `.env`，按公司要求填写本地数据库密码，Dify 配置可以暂时留空

```bash
cp .env.example .env
./scripts/dev.sh
```

启动完成后访问 [http://localhost:5270](http://localhost:5270)

宿主机只监听 `127.0.0.1:5270`，API 通过同源 `/api` 路径访问，PostgreSQL 不暴露宿主机端口

## 状态与预检

系统状态页只展示 API、数据库、Worker 和 Dify 状态

未配置 Dify 时显示等待配置，网络不可达时显示等待网络，两种情况都使用 `waiting_network` 任务语义且不计为工作流失败

执行一次 Worker 网络前置条件检查

```bash
./scripts/network-preflight.sh
```

预检只输出状态，不输出 Dify 地址或密钥

## Dify 工作流交付

在公司 Dify 中分别导入 `Difyflow/novel-kb-l1-route-v1.workflow.yml` 和 `Difyflow/novel-kb-l2-core-fact-v1.workflow.yml`

导入后确认 DeepSeek 模型插件可用并在 Dify 中完成凭据配置，再从线上导出两份工作流 YAML 回传复核节点、变量、输出和路由行为

复核通过后，将对应工作流 API key 仅配置到后端环境变量或公司认可的密钥存储，不要写入 DSL、Git、Fixture、日志或文档

## 测试

后端测试使用 Python 3.12 测试镜像

```bash
docker build --target test -t novel-plus-backend-test backend
docker run --rm -v "$PWD:/workspace:ro" -w /workspace/backend novel-plus-backend-test pytest -p no:cacheprovider
docker run --rm -v "$PWD/backend:/app:ro" novel-plus-backend-test ruff check --no-cache .
docker run --rm -v "$PWD/backend:/app:ro" novel-plus-backend-test ruff format --check --no-cache .
```

验证三个固定 Dify Fixture 与明确列出的工作流 YAML 摘要一致

```bash
./scripts/verify-dify-fixtures.sh
```

在独立 Compose 项目与独立数据卷中执行空业务 Schema 的迁移往返

```bash
./scripts/verify-migrations.sh
```

迁移只由人工或部署步骤显式执行，API 与 Worker 启动时不会自动运行迁移

```bash
docker compose --profile migration run --rm migrate upgrade head
```

前端测试、类型检查和构建

```bash
cd frontend
npm ci
npm test
npm run typecheck
npm run build
```
