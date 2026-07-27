# V1-P0-T2：数据库迁移基线与固定Fixture

## 任务目标

建立可重复执行的SQLAlchemy 2与Alembic迁移基线，并为三个Dify示例工作流建立不依赖VPN、真实Dify和模型调用的固定输出Fixture

本任务只验证数据库迁移机制和工作流输出测试材料，不设计或实现小说知识库业务数据模型

## 已确认解释

- 迁移基线使用空业务Schema，只由Alembic管理版本状态
- 固定Fixture描述工作流输入和YAML中明确存在的 `outputs.result`，不虚构Dify HTTP API响应包络
- Fixture中的章节与事实内容全部使用人工编写的最小虚构文本，不使用真实小说正文
- 三个工作流YAML仍是能力示例，Fixture不能将其升级为生产契约
- 本任务已有三个Fixture对应的工作流YAML，不新增Dify工作流DSL
- 如果实施时确认缺少所需工作流，应按 `DEC-0008` 另建任务契约，不在本任务内扩展

## 允许范围

- `backend/pyproject.toml` 中新增SQLAlchemy 2与Alembic依赖
- `backend/alembic.ini`、`backend/migrations/` 和最小数据库基础模块
- `backend/tests/fixtures/dify/` 中的固定JSON Fixture
- 与迁移配置、Fixture契约和Fixture内容直接相关的后端测试
- `scripts/` 中隔离数据库迁移往返验证脚本
- 为运行一次性迁移所必需的最小Compose调整
- 与上述内容直接相关的README说明
- `.gitignore` 中新增迁移与测试产物

## 禁止范围

- 不修改 `AGENTS.md`
- 子Agent不修改 `docs/project/PROJECT.md` 和已确认V1计划
- 不读取、修改、打印或提交 `Difyflow/Dify-key.md`
- 不访问或修改旧TypeScript项目
- 不创建 `book`、`chapter`、`chapter_revision`、任务、声明、主体、快照或查询等业务表
- 不创建业务API、管理页面或Worker任务
- 不实现 `WorkflowAdapter`、Dify HTTP客户端、Schema准入、证据定位或主体归并
- 不调用真实Dify、模型、公司内网接口或付费能力
- 不引入 `pgvector`、`pg_trgm`、Redis、Kafka、Elasticsearch、图数据库或独立队列
- 不在API或Worker启动时自动执行数据库迁移
- 不安装或升级宿主机Python和系统级依赖
- 不删除、重建或降级当前开发数据库卷

## 目标文件结构

```text
backend/
├── alembic.ini
├── app/
│   └── db/
│       ├── __init__.py
│       └── base.py
├── migrations/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 20260727_0001_baseline.py
└── tests/
    ├── fixtures/
    │   └── dify/
    │       ├── chapter_fetch_success.json
    │       ├── l1_route_success.json
    │       ├── l2_fact_success.json
    │       └── invalid_result_text.json
    ├── test_dify_fixtures.py
    └── test_migration_contract.py

scripts/
├── verify-dify-fixtures.sh
└── verify-migrations.sh
```

基线迁移的revision固定为 `20260727_0001`，不得使用每次生成都变化的随机revision

## 迁移契约

- 使用SQLAlchemy 2声明式 `Base` 作为后续模型元数据唯一入口
- Alembic从 `DATABASE_URL` 读取连接地址，不在配置文件中保存用户名、密码或本机绝对路径
- 基线迁移的 `upgrade()` 和 `downgrade()` 不创建或删除业务对象
- 执行 `upgrade head` 后允许出现Alembic自身版本表，不允许出现小说知识库业务表
- 迁移验证必须在独立Compose项目 `novel-plus-migration-test` 和独立数据卷中执行
- 验证开始前如果 `novel-plus-migration-test` 已有容器或数据卷，脚本必须停止并提示人工确认，不得接管或删除既有资源
- 验证顺序固定为 `upgrade head → current → downgrade base → upgrade head`
- 验证脚本只清理本次创建且带 `com.docker.compose.project=novel-plus-migration-test` 标签的资源，不得操作默认Compose项目和当前开发数据卷
- API与Worker继续由人工或部署步骤显式迁移，启动命令不得隐式修改数据库

## Fixture契约

每个Fixture至少包含：

```json
{
  "fixture_schema_version": "dify-workflow-output-fixture-v1",
  "workflow_role": "chapter_fetch",
  "source_workflow": "Difyflow/minimal-chapter-fetch.workflow.yml",
  "source_workflow_sha256": "68bcb0ac2f2e469a25caa385c0c83bcba50a7c9c18f80554ee8070c24c76fb8d",
  "inputs": {
    "book_id": 900001,
    "start_chapter": 1,
    "end_chapter": 1
  },
  "outputs": {
    "result": "{\"book_id\":900001,\"start_chapter_index\":1,\"end_chapter_index\":1,\"range_status\":\"ok\",\"chapters\":[]}"
  },
  "expected": {
    "result_parse_status": "parsed"
  }
}
```

约束如下：

- `workflow_role` 只允许 `chapter_fetch`、`l1_route` 和 `core_fact_extract`
- `source_workflow` 只能引用当前项目三个已导出的工作流YAML
- `source_workflow_sha256` 必须与对应YAML当前内容一致，YAML变化时测试必须显式失败
- `inputs` 字段名与类型必须对应YAML中真实存在的开始节点变量
- `outputs` 只固定YAML结束节点中真实存在的 `result` 字符串
- `result_parse_status` 只允许 `parsed` 或 `invalid_json`
- 三个成功Fixture的 `outputs.result` 必须可以二次解析为JSON
- `invalid_result_text.json` 必须保留不可解析的原始字符串，并期望 `invalid_json`
- L2成功Fixture中的每条证据必须是同一Fixture章节正文的原文子串
- Fixture和测试不得包含地址、令牌、密钥、Cookie、真实书籍ID或真实小说正文
- Fixture测试只验证测试材料契约，不把示例工作流字段直接定义为正式事实Schema
- 后端单元测试验证摘要格式和Fixture内部契约，根目录校验脚本负责与真实YAML摘要对账
- 根目录校验脚本只能显式读取三个 `*.workflow.yml` 文件，不得扫描或挂载整个 `Difyflow/` 目录
- 不得为了摘要对账扩大后端Docker构建上下文或把Dify工作流复制到应用镜像

## 测试先行要求

实现前先建立失败测试，至少覆盖：

- SQLAlchemy声明式 `Base` 可以被导入且元数据中没有业务表
- Alembic配置未硬编码数据库凭据
- 四个Fixture符合本任务定义的顶层契约
- 三个成功Fixture的 `outputs.result` 可解析
- 非法JSON Fixture保留原始文本并被标记为 `invalid_json`
- Fixture记录的工作流SHA-256格式合法且来源路径在允许列表中
- L2证据可以在Fixture章节正文中定位

根目录摘要对账脚本必须先证明错误摘要会失败，再实现到三个YAML全部匹配

迁移集成验证必须先证明缺少迁移基线时失败，再实现到完整往返通过

## 成功标准

- Docker中的Python版本仍为3.12
- SQLAlchemy 2和Alembic可以从后端运行环境导入
- 全新PostgreSQL 16测试实例可以执行完整迁移往返
- `upgrade head` 后不存在小说知识库业务表
- 默认Compose项目、端口绑定和当前开发数据库卷不受迁移验证影响
- 四个固定Fixture通过契约测试且不依赖VPN和真实Dify
- 当前API、Worker、前端和PostgreSQL仍可启动并保持healthy
- 后端现有测试与新增测试全部通过
- 敏感文件、数据库凭据和运行产物不进入Git

## 必须验证

- 后端迁移与Fixture focused tests
- 后端全量测试
- `ruff check --no-cache .`
- `ruff format --check .`
- `docker compose config --quiet`
- `scripts/verify-dify-fixtures.sh`
- `scripts/verify-migrations.sh`
- 迁移验证前后默认Compose项目状态与数据卷标识对比
- 当前四服务Compose健康检查
- `git diff --check`
- `git status --short`
- 禁止范围文件差异检查
- 敏感信息扫描

## 暂停确认条件

- 需要真实Dify响应、地址、密钥、VPN或付费模型调用
- 需要决定任何业务表、业务字段、跨表约束或业务ID类型
- 需要将示例工作流字段升级为生产Schema
- 需要删除、降级或重建当前开发数据库卷
- 需要在API或Worker启动时自动执行迁移
- 需要安装宿主机Python或系统级依赖
- 需要改变默认端口、本机部署或项目独立性边界
- 当前网络使必要镜像和Python依赖无法获得，且现有缓存不能完成可重复验证
- 当前Dify YAML无法证明Fixture需要固定的输入或输出形态

## 交付物

- 可运行的SQLAlchemy 2与Alembic空业务Schema基线
- 独立且可安全清理的迁移往返验证脚本
- 只读取三个明确YAML的Fixture摘要对账脚本
- 三个成功工作流Fixture和一个非法JSON Fixture
- Fixture契约自动化测试
- 迁移与Fixture运行说明
- 实现提交、测试证据和剩余风险清单
