# V1-P0-T3：Dify内网预检与L1/L2 DSL交付

## 当前状态

本地交付已完成，等待用户将两个DSL导入公司Dify并提供L1与L2工作流API key及线上导出YAML

公司内网下宿主机和Docker容器均已通过章节导入Dify网络与鉴权预检，未发送小说正文或执行章节抓取

DSL结构测试、后端全量测试、Ruff与格式检查已通过，规格审查发现的结构无效模型输出问题已修复

## 任务目标

在不创建业务数据表和不实现完整建库链路的前提下，验证当前公司内网下章节导入Dify的网络与鉴权前置条件，并交付新的L1路由与L2核心事实可导入DSL

本任务完成后，用户可将两个DSL导入Dify并提供对应API key，为阶段1最小纵向闭环做准备

## 已确认输入

- 当前主机已连入公司内网
- 章节导入Dify URL与API key存放于Git忽略的 `Difyflow/Dify-key.md`
- 用户授权主Agent读取该文件，但密钥和内部地址不得输出、提交、转述或传递给子Agent
- 《剑来》1至50章RTF测试正文位于项目根目录，可以明文读取和备份
- 代表性查询问题在查询闭环任务再提供，不阻塞本任务

## 允许范围

- 主Agent在进程内读取本地Dify配置和RTF测试正文
- 对章节导入Dify做最小内网连通与鉴权预检
- 基于当前导出YAML语法新建 `Difyflow/novel-kb-l1-route-v1.workflow.yml`
- 基于当前导出YAML语法新建 `Difyflow/novel-kb-l2-core-fact-v1.workflow.yml`
- 新增只验证两个新DSL结构、连线、输入输出、版本和敏感信息隔离的固定自动化测试
- 在README或任务文档中说明DSL导入、导出回传和API key交付流程
- `.gitignore` 中增加根目录RTF测试正文隔离

## 禁止范围

- 子Agent不读取 `Difyflow/Dify-key.md`、内部URL、API key或完整真实小说正文
- 不修改、打印、提交或转述本地密钥文件
- 不将真实小说正文写入Git、Fixture、日志、DSL或子Agent上下文
- 不调用L1或L2线上工作流，等待用户导入DSL并提供对应API key
- 不创建业务表、业务API、Worker任务、WorkflowAdapter、Schema准入或证据定位实现
- 不创建书籍中心、建库任务或查询页面
- 不引入新数据库、队列、向量库、图数据库或其他基础设施
- 不访问旧项目运行数据或代码

## DSL角色契约

### `l1_route`

输入至少包含：

- `book_id`
- `chapter_index`
- `chapter_title`
- `chapter_content`
- `index_prompt`

结束节点只输出JSON字符串 `result`

`result` 至少包含版本、章节定位、章节称谓候选、基础主体类型和专项路由信号

L1只决定专项索引路由，不得阻断基础人物、物品、势力、地点和核心事件抽取

### `core_fact_extract`

输入至少包含：

- `book_id`
- `index_group_key`
- `chapter_index`
- `chapter_title`
- `chapter_content`
- `l1_route_json`
- `index_prompt`
- `known_subjects_json`

结束节点只输出JSON字符串 `result`

`result` 至少包含版本、章节定位和事实列表，每条事实必须保留章节称谓、事实类型、结构化内容、关联称谓、置信状态和一个以上章节原文证据

DSL输出仍是模型声明，不是可直接发布的 `fact_claim`

## 测试先行要求

实现前先建立失败测试，至少覆盖：

- 两个目标DSL文件存在且可使用安全YAML解析器解析
- DSL版本、工作流名称和描述不为空
- 开始节点输入与角色契约一致
- 结束节点只输出 `result`
- 每个连线引用的节点都存在，且开始节点可到达结束节点
- L1与L2 Prompt明确禁止无原文证据事实和永久主体归并
- DSL不包含内部URL、API key、真实小说片段或用户本地绝对路径

## 成功标准

- 主机进程可到达章节导入Dify地址
- 鉴权预检可区分成功鉴权、拒绝鉴权和网络不可达
- 两个新DSL可安全解析并通过结构与敏感信息自动检查
- 两个DSL明确工作流角色、版本、输入、输出和错误语义
- 没有密钥、内部地址、真实小说正文或本地绝对路径进入Git
- 当前后端、前端、Compose和固定Fixture回归仍通过
- 当前API、Worker、前端和PostgreSQL继续保持healthy

## 必须验证

- 新DSL结构契约测试
- 新DSL中的敏感信息和真实正文扫描
- 章节导入Dify主机网络与鉴权预检
- 后端全量测试、Ruff和格式检查
- 前端测试、类型检查和生产构建
- `docker compose config --quiet`
- `scripts/verify-dify-fixtures.sh`
- 四服务Compose健康检查
- `git diff --check`
- 禁止范围文件差异检查

## 暂停条件

- 本地密钥文件无法在不输出敏感值的前提下解析
- 鉴权预检需要一个实际书籍ID才能区分鉴权与业务输入错误
- Dify导入要求与当前导出YAML语法冲突
- 需要将示例工作流输出直接升级为正式事实Schema
- 需要修改业务数据模型、API或Worker任务
- 网络或鉴权错误无法在不泄露内部地址和密钥的前提下诊断

## 交付物

- `Difyflow/novel-kb-l1-route-v1.workflow.yml`
- `Difyflow/novel-kb-l2-core-fact-v1.workflow.yml`
- DSL结构与敏感信息自动检查
- 章节导入Dify网络与鉴权预检证据
- DSL导入和API key回传说明
- 实现提交、审查结果、验证证据和剩余风险清单
