# 小说知识库 Plus：V1实施计划

## 1. 成功定义

V1在公司电脑本机运行，支持10本以内、单本500至2000章的小说建库和单书全书查询

运营人员可以输入简单关键词或自然语言问题，获得带章节原文证据的结构化事实、时间线、关系变化、冲突和歧义说明

验收优先级：

1. 事实准确且可追溯
2. 主体多称谓归并准确
3. 长任务可恢复
4. 查询和网站流程完整
5. 查询效率满足低频内部使用

## 2. V1边界

### 包含

- 多书籍管理
- Dify章节获取和标准JSON导入
- 章节修订与完整性对账
- 基础实体、称谓、核心事实和专项事实抽取
- 原文证据定位
- 全书主体回溯
- 不可变知识快照
- 单书全书查询
- 建库任务和查询任务管理
- 内网、VPN、断网等待和恢复
- 金标准质量回归

### 不包含

- 跨书查询和跨书实体关联
- 人工主体校正
- 多用户与复杂权限
- 公网部署
- 微服务、Kafka、Redis和Elasticsearch
- 图数据库和独立向量数据库
- 依赖旧TypeScript项目

## 3. 系统架构

```text
Next.js Web
   ↓ localhost:5270
FastAPI API
   ├── 书籍与章节模块
   ├── 建库与任务模块
   ├── 工作流适配模块
   ├── 声明与证据模块
   ├── 主体归并模块
   ├── 快照发布模块
   └── 查询与结果模块
   ↓
PostgreSQL 16
   ↑
Python Worker ── 公司内网或VPN ── Dify
```

运行原则：

- API和Worker使用同一Python领域代码
- API和Worker作为独立进程运行
- PostgreSQL是系统事实源
- Dify是可替换的外部能力
- 前端只访问FastAPI
- 首期使用PostgreSQL任务表，不增加外部队列

## 4. 推荐技术

- Python 3.12
- FastAPI
- Pydantic v2与版本化JSON Schema
- SQLAlchemy 2
- Alembic
- httpx
- PostgreSQL 16
- `pg_trgm`
- Next.js
- React
- TypeScript
- Tailwind CSS
- shadcn/ui
- pytest
- Vitest
- Playwright
- Docker Compose

首期不默认使用 `pgvector`

只有金标准证明结构化字段、别名、中文分词和trigram召回不足后，才引入向量召回

## 5. 数据模型

### 源数据层

- `book`
- `chapter`
- `chapter_revision`

### 执行层

- `build_run`
- `chapter_stage`
- `workflow_attempt`
- `workflow_release`

### 原始声明层

- `raw_artifact`
- `mention`
- `identity_claim`
- `fact_claim`
- `evidence_anchor`

### 主体投影层

- `resolution_snapshot`
- `entity_cluster`
- `cluster_member`
- `alias_binding`
- `identity_edge`

### 发布与查询层

- `knowledge_snapshot`
- `query_task`
- `query_plan`
- `query_result`
- `result_source`

数据约束：

- `chapter_revision` 不可变
- 正文只保存一份，任务仅保存修订引用
- Dify原始输出只进入 `raw_artifact`
- 正式事实至少有一个可验证 `evidence_anchor`
- 所有核心记录包含 `book_id`
- 数据库阻止跨书引用
- 查询任务固定 `knowledge_snapshot_id`

## 6. WorkflowAdapter契约

适配器输入：

- 工作流角色
- 工作流发布版本
- 书籍ID
- 章节修订ID
- 章节元数据
- 章节正文
- 索引规则
- 有界候选主体
- Schema版本

适配器输出：

- Dify执行ID
- 工作流发布摘要
- 原始输出
- 结构解析状态
- 错误类别
- 调用耗时
- Token与费用
- 重试与网络信息

工作流角色首期包括：

- `chapter_fetch`
- `l1_route`
- `core_fact_extract`
- `specialized_fact_extract`
- `identity_resolution`
- `query_parse`
- `query_synthesis`

### 缺失工作流DSL交付

已确认任务缺少所需Dify工作流时，可以基于当前项目导出的工作流YAML创建新的可导入DSL

每个新DSL必须明确：

- 工作流角色和版本标识
- 输入变量、类型和必填语义
- 输出字段、结构和空结果语义
- 网络错误、工作流错误和结构解析错误的区分
- 使用的Prompt、模型和Schema版本

新建DSL必须由当前任务契约明确授权，并保存在 `Difyflow/`

用户负责将DSL导入公司Dify平台并提供对应工作流API key

API key只通过后端环境变量或公司认可的密钥存储配置，不得写入DSL、Git、Fixture、日志或项目文档

DSL导入后必须通过真实导出YAML或真实运行结果核对节点、变量、输出和路由行为，线上配置才可登记为 `workflow_release`

本地DSL、导出YAML和Fixture都不能取代正式事实的Schema校验与原文证据准入

未进入已确认任务范围的工作流不得提前批量生成

## 7. 建库流程

```text
固定建库范围与版本
→ 获取章节并逐章对账
→ 基础实体与称谓抽取
→ L1专项路由
→ 核心与专项事实抽取
→ Schema校验
→ 原文证据定位
→ 全书主体回溯
→ 快照质量检查
→ 原子发布
```

基础人物、物品、势力、地点和核心事件每章始终抽取

L1只决定是否运行专项索引，不能阻断基础事实抽取

任务状态至少区分：

- `pending`
- `running`
- `waiting_network`
- `retryable_failed`
- `terminal_failed`
- `cancelled`
- `completed`

章节结果至少区分：

- `empty`
- `missing`
- `invalid_schema`
- `evidence_unverified`
- `transport_failed`
- `workflow_failed`
- `completed`

## 8. 主体回溯

章节阶段只生成不可变称谓和声明

全书处理完成后生成主体候选、身份关系和归并快照

允许合并：

- 原文明确揭示本名、别名或身份
- 至少两类独立证据支持且无冲突
- 相邻章节上下文连续并有稳定属性佐证

禁止合并：

- 只有代词或通用描述
- 同一时间出现在不同地点
- 稳定属性明显冲突
- 原文明确表示为不同主体
- 只有模型置信度，没有原文证据

无法确认的称谓保持独立并标记歧义

## 9. 知识快照

每次全书归并完成后生成不可变 `knowledge_snapshot`

发布前检查：

- 预期章节完整性
- Schema合法率
- 证据定位率
- 主体归并冲突
- 引用完整性
- 跨书引用

通过检查后，通过书籍 `active_snapshot_id` 原子切换

重建期间继续查询上一个完整快照

不完整快照不能成为默认查询版本

## 10. 查询流程

```text
关键词或自然语言
→ 受约束查询计划
→ 主体与别名定位
→ 结构化事实召回
→ 原文补证
→ 时间线与关系变化整理
→ 带来源的结构化结果
```

结果固定包含：

- 查询对象和范围
- 核心结论
- 按章节排列的事实
- 关联主体
- 原文证据
- 冲突与歧义
- 信息缺口
- 知识快照版本

结论状态：

- `confirmed`
- `supported`
- `ambiguous`
- `insufficient`

模型不能增加召回结果中不存在的事实

## 11. 网络与本机运行

- 网站默认仅监听 `localhost`
- 内网环境直接访问Dify
- 外部网络通过公司VPN访问Dify
- Worker启动时检查内部DNS、网络和Dify鉴权
- 网络不可达时停止领取依赖Dify的新任务
- 网络恢复后自动续跑
- VPN断开不消耗工作流重试次数
- 电脑休眠、关机或Docker停止后，任务通过租约恢复
- 已发布知识快照和历史结果可以离线查看
- 用户明确授权时，主Agent可从Git忽略的本地文件读取Dify地址与密钥，仅在进程内使用
- 本地密钥、真实小说正文和明文备份不进入Git、Fixture、普通日志或子Agent上下文

Docker网络验证顺序：

1. 公司内网环境下容器访问Dify
2. 外部网络连接VPN后容器访问Dify
3. VPN断开和恢复
4. 内部DNS变化
5. Docker失败时macOS原生Worker

当前验证状态：公司内网直连下宿主机与Docker容器已通过章节导入Dify网络和鉴权预检，VPN断开恢复、外部网络VPN路由及内部DNS变化仍待验证

## 12. 产品页面

- 书籍中心
- 书籍工作台
- 建库任务中心
- 查询任务中心
- 查询结果与证据视图
- 系统诊断页

长任务必须支持：

- 查看真实执行范围
- 分阶段进度
- 取消
- 失败重试
- 网络等待
- 恢复
- 版本与成本查看

## 13. 实施阶段

### 阶段0 独立工程与网络验证

- 初始化Git和独立目录结构
- 建立Docker Compose
- 建立Python API与Worker骨架
- 建立Next.js前端骨架
- 建立PostgreSQL迁移
- 建立环境变量和敏感文件隔离
- 验证内网、VPN、Docker与原生Worker
- 建立固定Dify fixture和金标准样本

完成条件：本地工程可启动，数据库可迁移，API与Worker可运行，Dify网络路径已验证或有明确原生Worker降级路径

### 阶段1 最小纵向闭环

- 导入一本书少量章节
- 创建建库Run和章节任务
- 调用Dify
- 保存原始输出
- Schema校验
- 证据定位
- 页面展示事实和原文证据

完成条件：一个真实问题可以从章节导入走到带原文证据的结构化事实

### 阶段2 整本书可靠建库

- 分批处理500至2000章
- 实现租约、心跳、幂等、取消、恢复和有限重试
- 实现章节完整性对账
- 固定工作流、Prompt、模型和Schema版本
- 实现断网等待与恢复

完成条件：全书任务在断网、重启和部分失败后可继续，且不会重复写入或误报完成

### 阶段3 全书主体回溯

- 生成称谓候选
- 生成身份声明
- 执行互斥规则
- 生成主体簇与别名绑定
- 保留未决歧义
- 发布 `resolution_snapshot`

完成条件：金标准中的别名、身份延迟揭示和同名不同主体案例达到验收门槛

### 阶段4 知识发布与查询

- 快照质量检查
- 原子发布
- 查询解析
- 主体定位
- 事实召回
- 原文补证
- 时间线整理
- 查询历史和来源保存

完成条件：默认全书查询可以返回带证据、冲突、歧义和快照版本的结构化结果

### 阶段5 质量与本机交付

- 金标准自动回归
- 页面体验完善
- 网络与恢复测试
- 本机备份与恢复
- Docker运行说明
- 原生Worker降级说明

完成条件：质量、恢复、安全和本机使用验收全部通过

## 14. API范围

- 认证：登录、退出、当前会话
- 书籍：创建、列表、详情、Dify导入、JSON导入、章节与修订
- 建库：创建Run、查看进度、取消、重试、查看快照
- 主体：规范主体、别名、歧义和关联事实
- 查询：创建、列表、详情、结果和证据
- 诊断：API、Worker、数据库、Dify和网络状态

所有长任务异步执行

页面切换、服务重启或网络变化不能丢失任务状态

## 15. 测试与验收

测试范围：

- Schema校验
- 证据定位
- 状态机
- 任务幂等
- 租约恢复
- 主体归并
- 冲突阻断
- 快照发布
- 查询来源
- VPN断开与恢复
- Docker与原生Worker
- 页面主要流程

V1验收指标：

- 正式事实Schema合法率100%
- 正式事实至少一个可定位证据的比例100%
- 无证据查询结论为0
- 事实准确率不低于95%
- 核心事实召回率不低于80%
- 错误主体合并率不高于1%
- 跨书引用为0
- 悬空引用为0
- 任务恢复后重复写入为0

每次修改工作流、Prompt、模型、Schema或归并规则，都必须执行同一金标准回归
