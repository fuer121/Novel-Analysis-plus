# V1-P0-T1：独立工程骨架与网络预检

## 任务目标

建立可测试、可通过Docker运行的最小工程骨架，为后续章节建库提供稳定基础

本任务只覆盖阶段0基础设施，不实现小说知识库业务

## 允许范围

- 根目录工程配置、环境变量示例和Docker Compose
- `backend/` 内的FastAPI、Worker入口、配置和测试
- `frontend/` 内的Next.js最小页面、配置和测试
- `scripts/` 内的开发与网络预检脚本
- 与上述内容直接相关的README或阶段0运行说明
- `.gitignore` 中新增构建与运行产物

## 禁止范围

- 不修改 `AGENTS.md`
- 不修改 `docs/project/PROJECT.md`
- 不修改已确认V1计划
- 不读取或修改 `Difyflow/Dify-key.md`
- 不访问或修改旧TypeScript项目
- 不创建完整知识库业务表
- 不实现章节导入、L1、L2、主体归并、快照和查询业务
- 不安装或升级宿主机Python
- 不调用真实Dify模型工作流

## 必须行为

- Docker使用Python 3.12
- FastAPI提供存活检查和就绪检查
- 诊断结果区分数据库、Worker环境和Dify网络前置条件
- 未配置Dify地址或密钥时返回可理解状态，不泄露配置值
- 网络不可达使用 `waiting_network` 语义，不视为工作流失败
- Worker提供可执行入口并能在无Dify配置时安全启动
- 前端提供最小系统状态页，只展示API、数据库、Worker和Dify状态
- Compose项目默认只绑定 `localhost`
- PostgreSQL不暴露宿主机端口
- 固定fixture测试不得依赖VPN和真实Dify

## 测试先行要求

实现前先创建失败测试，至少覆盖：

- API存活检查
- 未配置Dify时的诊断状态
- Dify网络不可达映射为 `waiting_network`
- 响应中不包含Dify密钥
- Worker无Dify配置时可以完成启动预检

前端至少覆盖系统状态映射和API失败状态

## 成功标准

- `docker compose config` 通过
- Docker中的Python版本为3.12
- 后端测试通过
- 前端测试、类型检查和构建通过
- API、Worker、前端和PostgreSQL可以通过Compose启动
- API健康检查可以从宿主机访问
- PostgreSQL不能从宿主机直接访问
- 无Dify配置时系统明确显示等待网络或等待配置
- 敏感文件和环境变量不进入Git

## 必须验证

- 后端focused tests
- 前端focused tests
- 后端全量测试
- 前端类型检查与构建
- `docker compose config`
- Compose健康检查
- `git diff --check`
- `git status --short`

## 暂停确认条件

- 需要读取或提交真实Dify密钥
- 需要安装宿主机Python或系统级依赖
- 需要改变默认端口或本机部署边界
- 需要新增阶段0之外的业务数据表或API
- Docker无法在当前电脑运行
- 真实网络验证要求执行有费用的模型工作流
