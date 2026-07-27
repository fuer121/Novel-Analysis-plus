# V1-P0-T4：Dify线上三工作流单章验证

## 当前状态

等待测试书籍ID

用户已将L1与L2新DSL导入公司Dify，线上导出YAML尚未回传

用户指定验证样本通过章节导入工作流获取，该工作流要求数值型 `book_id`，当前项目文件中没有可安全推断的测试书籍ID

## 任务目标

使用章节导入工作流获取指定测试书籍第1章，验证公司内网下章节导入、L1和L2工作流的鉴权、输入契约、串联运行、结构化输出和证据形态

本任务只证明线上最小工作流链路可运行，不评估整本书质量、主体归并质量或代表性查询质量

## 已确认输入

- `Difyflow/Dify-key.md` 在Git忽略的本地文件中保存章节导入、L1和L2三组工作流配置
- 章节导入工作流接受 `book_id`、`start_chapter` 和 `end_chapter`
- L1与L2新DSL已由用户导入公司Dify
- 测试书籍的数值型 `book_id` 尚待用户提供
- 代表性查询问题在查询闭环任务再提供，不阻塞本任务
- 线上导出YAML尚未提供

## 允许范围

- 主Agent在单个进程内读取本地三个工作流配置
- 调用一次章节导入工作流，只请求指定 `book_id` 的第1章
- 将章节导入输出中的第1章正文传入一次L1工作流，再将L1的 `outputs.result` 和同一正文传入一次L2工作流
- 在进程内校验Dify响应状态、`outputs.result` JSON、工作流角色、Schema版本、字段结构和证据原文子串
- 项目文档只记录脱敏状态、耗时、计数、结构结论和剩余风险
- 用户回传线上导出YAML后，对比本地DSL的节点、变量、模型插件、Prompt、连线和结束输出

## 禁止范围

- 不打印、提交、转述或持久化内部URL、API key、章节正文和模型原始输出
- 不将密钥、完整正文或模型原始输出传递给子Agent
- 不批量处理50章，不执行整本书建库
- 不新增业务表、业务API、Worker任务、WorkflowAdapter或网站业务页面
- 不将Dify原始输出直接登记为正式事实
- 不以真实调用替代固定Fixture、自动化测试或线上导出YAML复核

## 验证输入

- `book_id` 使用用户提供的测试书籍数值ID，并贯穿三个工作流
- 章节导入的 `start_chapter` 与 `end_chapter` 均固定为 `1`
- `chapter_index` 固定为 `1`
- `chapter_title` 从验证样本中不做推断，使用空字符串
- L1 `index_prompt` 只要求基础主体和专项路由信号
- L2 `index_group_key` 固定为 `core_fact`
- L2 `known_subjects_json` 固定为 `[]`

## 成功标准

- 章节导入、L1与L2鉴权均被Dify接受
- 三次工作流运行状态均为成功
- 章节导入结果只包含第1章且正文非空
- 两个 `outputs.result` 均为合法JSON字符串
- L1输出角色为 `l1_route`，Schema版本为 `novel-kb-l1-route-v1`
- L1输出保持 `base_fact_extraction_required=true`
- L2输出角色为 `core_fact_extract`，Schema版本为 `novel-kb-l2-core-fact-v1`
- L2输出分类为 `model_claims_unverified`
- 非空称谓、主体和事实均包含一个以上证据
- 所有证据均可作为当前章节正文的逐字子串定位
- 响应正文、章节正文、密钥和内部URL不进入Git、Fixture、项目文档或普通日志
- 用户回传的线上导出YAML完成本地DSL配置漂移复核

## 必须验证

- 章节导入、L1与L2宿主机真实调用
- 章节导入正文进入L1，L1输出和同一正文进入L2的串联调用
- 响应结构、工作流状态与 `outputs.result` 解析
- 两个角色的Schema版本和固定语义
- L1称谓、基础主体和路由信号证据子串
- L2事实证据 `quote` 子串
- 线上导出YAML与本地DSL对比
- 后端全量测试、Ruff与格式检查
- `docker compose config --quiet`
- `git diff --check`
- 敏感信息与禁止范围差异检查

## 暂停条件

- 章节导入、L1或L2鉴权被拒绝
- 用户未提供可确认的测试书籍ID
- DeepSeek插件、模型凭据或工作流节点运行失败
- 线上输入变量与本地DSL不一致
- `outputs.result` 不是合法JSON或角色、Schema版本不一致
- 模型输出包含无证据称谓、主体或事实
- 证据无法定位到当前章节原文
- 需要修改Dify线上配置或扩展业务数据模型
- 无法在不输出敏感值和正文的前提下诊断错误

## 交付物

- 单章 `L1 → L2` 脱敏线上验证证据
- 线上导出YAML配置漂移复核结果
- 项目状态、已验证项和剩余风险更新
- 实现提交、审查结果、质量门证据和Pull Request
