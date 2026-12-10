// 两门课的课表：网站的侧边栏、上一课/下一课、课表页、进度条、左边目录的打勾，
// 还有 ai/README.md、nlp/README.md 两份课表（由 readme.ts 生成），都从这里来。
//
// 一个 Lesson 就是一天（AI 应用开发）或一课（NLP），编号和当时跟 ChatGPT 学的一致。
// file 是课文在 courseware/ 下的路径；没有 file 表示还没写，只出现在课表里。
// extras 是挂在这一天下面的附加材料（加练题）；Stage.extras 是整个阶段共用的（旧讲义、学习记录）。

export interface Lesson {
  n: string           // 编号：'23'（Day 23 / 第 23 课）、'预备1'、'0.1'（讲义章号）
  title: string
  file?: string
  goal?: string       // 课表里的「学会什么」
  project?: string    // 这一天交付哪个作品项目
  note?: string       // 课表里的补充说明
  record?: string     // 当时的学习记录，courseware/ 下的路径
  extras?: Lesson[]
}

export interface Stage {
  id: string
  title: string
  range: string       // 「Day 1-14」「第 24-40 课」
  folder: string      // 这一阶段的课文放在哪个文件夹
  note?: string
  lessons: Lesson[]
  extras?: { title: string; note?: string; items: Lesson[] }
}

export interface Course {
  id: 'ai' | 'nlp'
  title: string
  route: string       // 原路线
  desc: string
  dir: string         // 课程文件夹：ai、nlp
  home: string        // 网站上的课表页
  prefixes: string[]  // 哪些路径下的页面属于这门课
  homework: string    // 作业写在哪
  stages: Stage[]
}

export const REPO = 'https://github.com/syjlpineapple/ai-learning'

export function linkOf(file: string): string {
  return '/' + file.replace(/\.md$/, '')
}

/** 不发布到网站的文件（A 线学习记录）指向 GitHub，其余是站内地址 */
export function urlOf(file: string): string {
  return file.startsWith('records/python/') ? `${REPO}/blob/main/courseware/${file}` : linkOf(file)
}

// ---------------------------------------------------------------------------
// AI 应用开发（原 90 天路线，2026-11-17 调整版）
// ---------------------------------------------------------------------------

const S1 = 'ai/1_Python基础/'
const S2 = 'ai/2_网络请求与配置/'
const REC = 'records/python/'

const lecture = (n: string, title: string, name: string): Lesson =>
  ({ n, title, file: `${S1}讲义/${name}.md` })
const drill = (stage: string, day: number, title: string, name = title): Lesson =>
  ({ n: '练', title, file: `${stage}加练/day${String(day).padStart(2, '0')}_${name}.md` })

const ai: Course = {
  id: 'ai',
  title: 'AI 应用开发',
  route: '90 天路线（11-17 调整版）',
  desc: '从一个猜数字程序开始，一路做到带 RAG、Agent、数据库和部署的 AI 应用。',
  dir: 'ai',
  home: '/ai/',
  prefixes: ['/ai/'],
  homework: 'Day 1–24 写在 `python/DayNN/`，Day 25 起在 `ai_app/` 练习',
  stages: [
    {
      id: '1',
      title: 'Python 基础',
      range: 'Day 1-14',
      folder: '1_Python基础',
      lessons: [
        { n: '1', title: '输入与分支', goal: 'input()、类型转换、if / elif / else', record: REC + 'Day01.md',
          file: S1 + 'day01_输入与分支.md' },
        { n: '2', title: 'while 循环', goal: '一直猜下去：while True、break、isdigit()', record: REC + 'Day01.md',
          file: S1 + 'day02_while循环.md' },
        { n: '3', title: '随机数与模块导入', goal: 'import、random、f-string', record: REC + 'Day02.md',
          file: 'ai/1_Python基础/day03_随机数与模块导入.md' },
        { n: '4', title: '计数器与异常处理', goal: '计数、try / except、校验输入', record: REC + 'Day03.md',
          file: 'ai/1_Python基础/day04_计数器与异常处理.md' },
        { n: '5', title: '函数与职责分离', goal: 'def、返回值、类型注解', record: REC + 'Day04.md',
          file: 'ai/1_Python基础/day05_函数与职责分离.md' },
        { n: '6', title: '列表与数据记录', goal: '列表、切片、可变与引用', record: REC + 'Day05.md',
          file: 'ai/1_Python基础/day06_列表与数据记录.md' },
        { n: '7', title: '统计函数与边界条件', goal: 'len / max / min / sum、空列表、守卫语句', record: REC + 'Day06.md',
          file: 'ai/1_Python基础/day07_统计函数与边界条件.md' },
        { n: '8', title: 'assert 与自动化测试', goal: '不启动游戏也能验证函数', record: REC + 'Day07.md',
          file: 'ai/1_Python基础/day08_assert与自动化测试.md' },
        { n: '9', title: '异常分类与异常链', goal: 'raise、异常层次、from None、测异常', record: REC + 'Day09.md',
          file: 'ai/1_Python基础/day09_异常分类与异常链.md' },
        { n: '10', title: '模块拆分与程序入口', goal: '拆成三个文件、if __name__、python -m', record: REC + 'Day10.md',
          file: 'ai/1_Python基础/day10_模块拆分与程序入口.md' },
        { n: '11', title: '文件读写与 JSON', goal: 'with open、encoding、JSON 读写与校验', record: REC + 'Day11.md',
          file: 'ai/1_Python基础/day11_文件读写与JSON.md',
          extras: [drill(S1, 11, '排行榜存盘'), drill(S1, 11, 'JSON 存档', 'JSON存档')] },
        { n: '12', title: '测试覆盖与异常粒度', goal: '六种场景都测到、临时目录隔离', record: REC + 'Day12.md',
          file: 'ai/1_Python基础/day12_测试覆盖与异常粒度.md',
          extras: [drill(S1, 12, '不信任读进来的数据')] },
        { n: '13', title: '日志与返回值的语义', goal: 'logging、都返回 [] 的歧义', record: REC + 'Day13.md',
          file: 'ai/1_Python基础/day13_日志与返回值的语义.md',
          extras: [drill(S1, 13, '用日志代替 print', '用日志代替print')] },
        { n: '14', title: '错误语义与异常继承', goal: '返回空值还是抛异常、自定义异常', record: REC + 'Day14.md',
          file: 'ai/1_Python基础/day14_错误语义与异常继承.md',
          extras: [drill(S1, 14, '该返回空值还是抛异常', '返回空值还是抛异常')] },
      ],
      extras: {
        title: '讲义（旧版）',
        note: '早先按主题写的讲义，覆盖 Day 1-10。Day 1-14 每天一页写好以后，这里的内容会并进去。',
        items: [
          lecture('0.1', '这门课怎么学', '00_01_怎么学'),
          lecture('0.2', '环境准备', '00_02_环境准备'),
          lecture('1.1', '程序的三种结构', '01_01_程序的三种结构'),
          lecture('1.2', '条件分支与真值测试', '01_02_条件分支与真值测试'),
          lecture('1.3', '循环与四个结束', '01_03_循环与四个结束'),
          lecture('1.4', '模块与字符串格式化', '01_04_模块与字符串格式化'),
          lecture('1.5', '异常处理入门', '01_05_异常处理入门'),
          lecture('1.6', '函数', '01_06_函数'),
          lecture('1.7', '列表', '01_07_列表'),
          lecture('1.8', '字典、元组、集合', '01_08_字典元组集合'),
          lecture('1.9', '内置函数与边界条件', '01_09_内置函数与边界条件'),
          lecture('2.1', 'assert 与自动化测试', '02_01_assert与自动化测试'),
          lecture('2.2', '异常体系与 raise', '02_02_异常体系与raise'),
          lecture('2.3', '从 assert 到 pytest', '02_03_从assert到pytest'),
          lecture('3.1', '模块、包与 import 机制', '03_01_模块包与import机制'),
          lecture('3.2', '类与面向对象', '03_02_类与面向对象'),
          lecture('3.3', '项目分层与职责划分', '03_03_项目分层与职责划分'),
        ],
      },
    },
    {
      id: '2',
      title: '网络请求与配置',
      range: 'Day 15-22',
      folder: '2_网络请求与配置',
      lessons: [
        { n: '15', title: 'HTTP 请求与 requests 异常', goal: 'requests.get、timeout、异常树', record: REC + 'Day15.md',
          file: 'ai/2_网络请求与配置/day15_HTTP请求与requests异常.md',
          extras: [drill(S2, 15, '查询排行榜'), drill(S2, 15, '失败分类')] },
        { n: '16', title: '请求参数与异常分层', goal: 'params、except 的顺序', record: REC + 'Day16.md',
          file: 'ai/2_网络请求与配置/day16_请求参数与异常分层.md',
          extras: [drill(S2, 16, '失败了就重试')] },
        { n: '17', title: 'POST 请求', goal: 'json= 与 data=、logger.exception + raise', record: REC + 'Day17.md',
          file: 'ai/2_网络请求与配置/day17_POST请求.md',
          extras: [drill(S2, 17, '上传成绩')] },
        { n: '18', title: '环境变量与密钥', goal: '.env、load_dotenv、密钥不进代码', record: REC + 'Day18.md',
          file: 'ai/2_网络请求与配置/day18_环境变量与密钥.md',
          extras: [drill(S2, 18, '读配置')] },
        { n: '19', title: '多环境配置', goal: 'APP_ENV、两段式加载、override', record: REC + 'Day19.md',
          file: 'ai/2_网络请求与配置/day19_多环境配置.md',
          extras: [drill(S2, 19, '多环境配置')] },
        { n: '20', title: 'APIClient 与分层', goal: 'Session、配置 / 请求 / 入口三层、finally', record: REC + 'Day20.md',
          file: 'ai/2_网络请求与配置/day20_APIClient与分层.md',
          extras: [drill(S2, 20, 'APIClient'), drill(S2, 20, '程序入口')] },
        { n: '21', title: '单元测试与 Mock', goal: 'MagicMock、side_effect、检查调用', record: REC + 'Day21.md',
          file: 'ai/2_网络请求与配置/day21_单元测试与Mock.md',
          extras: [drill(S2, 21, '用 Mock 测 APIClient', '用Mock测APIClient')] },
        { n: '22', title: 'Fixture 与测试资源', goal: 'yield、作用域、pytest.raises', record: REC + 'Day22.md',
          file: 'ai/2_网络请求与配置/day22_Fixture与测试资源.md',
          extras: [drill(S2, 22, '装饰器'), drill(S2, 22, '给测试搭环境')] },
      ],
    },
    {
      id: '3',
      title: '工程补充',
      range: 'Day 23-25',
      folder: '3_工程补充',
      lessons: [
        { n: '23', title: '参数化测试与 pydantic 入门', goal: '一组数据跑同一个测试；用模型声明数据的样子',
          file: 'ai/3_工程补充/day23_参数化测试与pydantic.md' },
        { n: '24', title: '类型注解进阶与嵌套模型', goal: 'list[str]、str | None、模型里套模型、model_validate',
          file: 'ai/3_工程补充/day24_类型注解进阶与嵌套模型.md' },
        { n: '25', title: '给 AI 应用搭项目骨架', goal: 'uv、依赖分组、锁版本、读配置；后面 65 天都在 ai_app/ 里加东西',
          file: 'ai/3_工程补充/day25_给AI应用搭项目骨架.md' },
      ],
    },
    {
      id: '4',
      title: '大模型 API',
      range: 'Day 26-45',
      folder: '4_大模型API',
      lessons: [
        { n: '26', title: '第一次调用大模型', goal: 'OpenAI 兼容接口、密钥放 .env、messages 的结构', note: '离线演示无需密钥，真实请求选做',
          file: 'ai/4_大模型API/day26_第一次调用大模型.md' },
        { n: '27', title: '请求参数改变了什么', goal: 'temperature、max_tokens、top_p，同一个问题问十遍看差别',
          file: 'ai/4_大模型API/day27_请求参数改变了什么.md' },
        { n: '28', title: '提示词设计（一）', goal: '角色、任务、格式、示例四件事',
          file: 'ai/4_大模型API/day28_提示词设计一.md' },
        { n: '29', title: '提示词设计（二）', goal: '少样本、分步骤、让模型说「不知道」',
          file: 'ai/4_大模型API/day29_提示词设计二.md' },
        { n: '30', title: '多轮对话', goal: '消息历史怎么存、怎么传，模型自己不记得上一句',
          file: 'ai/4_大模型API/day30_多轮对话.md' },
        { n: '31', title: '上下文长度与 token', goal: '数 token、历史太长时截断还是总结',
          file: 'ai/4_大模型API/day31_上下文长度与token.md' },
        { n: '32', title: '成本', goal: '按 token 计费，估算一次对话多少钱，怎么省',
          file: 'ai/4_大模型API/day32_成本.md' },
        { n: '33', title: '流式输出（一）', goal: 'SSE，一段一段地收、一段一段地显示',
          file: 'ai/4_大模型API/day33_流式输出一.md' },
        { n: '34', title: '流式输出（二）', goal: '中途断开、超时、拼出完整结果',
          file: 'ai/4_大模型API/day34_流式输出二.md' },
        { n: '35', title: '结构化输出（一）', goal: '让模型返回 JSON，用 pydantic 校验',
          file: 'ai/4_大模型API/day35_结构化输出一.md' },
        { n: '36', title: '结构化输出（二）', goal: '校验失败时带着错误信息让模型重来',
          file: 'ai/4_大模型API/day36_结构化输出二.md' },
        { n: '37', title: '大模型的错误处理', goal: '限流、超时、服务端错误，接上 Day 15-16',
          file: 'ai/4_大模型API/day37_大模型的错误处理.md' },
        { n: '38', title: '给大模型客户端分层', goal: '配置、客户端、业务三层，接上 Day 20',
          file: 'ai/4_大模型API/day38_给大模型客户端分层.md' },
        { n: '39', title: '模型说的不一定对', goal: '哪些输出要程序再检查一遍',
          file: 'ai/4_大模型API/day39_模型说的不一定对.md' },
        { n: '40', title: '提示词注入', goal: '用测试验证外部资料不能绕过操作权限',
          file: 'ai/4_大模型API/day40_提示词注入.md' },
        { n: '41', title: '敏感信息', goal: '什么不能进提示词，日志里不留密钥和隐私',
          file: 'ai/4_大模型API/day41_敏感信息.md' },
        { n: '42', title: '换一家模型', goal: '同一套代码切换不同厂商：适配层',
          file: 'ai/4_大模型API/day42_换一家模型.md' },
        { n: '43', title: '用测试守住提示词', goal: '固定样例 + 检查输出格式，改提示词不怕改坏',
          file: 'ai/4_大模型API/day43_用测试守住提示词.md' },
        { n: '44', title: '阶段项目：AI 助手（一）', goal: '多轮对话、按指定格式输出', project: 'AI 助手',
          file: 'ai/4_大模型API/day44_阶段项目_AI助手一.md' },
        { n: '45', title: '阶段项目：AI 助手（二）', goal: '收尾、README、演示', project: 'AI 助手',
          file: 'ai/4_大模型API/day45_阶段项目_AI助手二.md' },
      ],
    },
    {
      id: '5',
      title: 'RAG 知识库',
      range: 'Day 46-65',
      folder: '5_RAG知识库',
      lessons: [
        { n: '46', title: 'RAG 是什么', goal: '模型为什么需要外部资料，整体流程', file: 'ai/5_RAG知识库/day46_RAG是什么.md' },
        { n: '47', title: '读文档', goal: 'UTF-8 TXT、Markdown 的读取边界', file: 'ai/5_RAG知识库/day47_读文档.md' },
        { n: '48', title: '文本清洗', goal: '换行、空白和不可见字符', file: 'ai/5_RAG知识库/day48_文本清洗.md' },
        { n: '49', title: '切块（一）', goal: '按长度切，chunk size 和 overlap', file: 'ai/5_RAG知识库/day49_切块一.md' },
        { n: '50', title: '切块（二）', goal: '按段落和标题切，保留来源信息', file: 'ai/5_RAG知识库/day50_切块二.md' },
        { n: '51', title: '调用 embedding', goal: '把文本变成向量（原理在 NLP 第 38 课）', file: 'ai/5_RAG知识库/day51_调用embedding.md' },
        { n: '52', title: '相似度检索', goal: '余弦、Top-K，先用 numpy 手写一遍', file: 'ai/5_RAG知识库/day52_相似度检索.md' },
        { n: '53', title: '向量数据库', goal: 'Chroma 存、查、删', file: 'ai/5_RAG知识库/day53_向量数据库.md' },
        { n: '54', title: '元数据过滤', goal: '按文档、日期筛选', file: 'ai/5_RAG知识库/day54_元数据过滤.md' },
        { n: '55', title: '把资料交给模型', goal: '检索结果怎么拼进提示词', file: 'ai/5_RAG知识库/day55_把资料交给模型.md' },
        { n: '56', title: '引用来源', goal: '回答里标出出自哪一段', file: 'ai/5_RAG知识库/day56_引用来源.md' },
        { n: '57', title: '资料里没有怎么办', goal: '相似度阈值，让它说「资料里没有」', file: 'ai/5_RAG知识库/day57_资料里没有怎么办.md' },
        { n: '58', title: '检索评估', goal: '命中率、召回率，接上 NLP 的 P/R', file: 'ai/5_RAG知识库/day58_检索评估.md' },
        { n: '59', title: '答案评估', goal: '建测试集，人工评分和自动评分', file: 'ai/5_RAG知识库/day59_答案评估.md' },
        { n: '60', title: '混合检索', goal: '关键词 + 向量', file: 'ai/5_RAG知识库/day60_混合检索.md' },
        { n: '61', title: '重排序', goal: '先多找，再挑最相关的', file: 'ai/5_RAG知识库/day61_重排序.md' },
        { n: '62', title: '增量更新', goal: '文档改了，索引怎么跟着改', file: 'ai/5_RAG知识库/day62_增量更新.md' },
        { n: '63', title: '权限与隐私', goal: '每个人只能查到自己能看的文档', file: 'ai/5_RAG知识库/day63_权限与隐私.md' },
        { n: '64', title: '阶段项目：知识库助手（一）', goal: '根据你的文档回答问题', project: '知识库助手', file: 'ai/5_RAG知识库/day64_阶段项目_知识库助手一.md' },
        { n: '65', title: '阶段项目：知识库助手（二）', goal: '评估报告与改进', project: '知识库助手', file: 'ai/5_RAG知识库/day65_阶段项目_知识库助手二.md' },
      ],
    },
    {
      id: '6',
      title: 'Agent 与工具调用',
      range: 'Day 66-78',
      folder: '6_Agent与工具调用',
      lessons: [
        { n: '66', title: '工具调用', goal: '让模型决定调哪个函数',
          file: 'ai/6_Agent与工具调用/day66_工具调用.md' },
        { n: '67', title: '描述工具', goal: '用 pydantic 写工具的参数说明，并校验模型给的参数',
          file: 'ai/6_Agent与工具调用/day67_描述工具.md' },
        { n: '68', title: '完整的一个回合', goal: '执行工具，把结果还给模型',
          file: 'ai/6_Agent与工具调用/day68_完整的一个回合.md' },
        { n: '69', title: '多步骤任务', goal: '循环到模型说完成为止',
          file: 'ai/6_Agent与工具调用/day69_多步骤任务.md' },
        { n: '70', title: '防止失控', goal: '最多几步、超时、出错怎么停',
          file: 'ai/6_Agent与工具调用/day70_防止失控.md' },
        { n: '71', title: '工具权限', goal: '哪些操作要人确认',
          file: 'ai/6_Agent与工具调用/day71_工具权限.md' },
        { n: '72', title: '知识库变成工具', goal: '把 RAG 交给 Agent 用',
          file: 'ai/6_Agent与工具调用/day72_知识库变成工具.md' },
        { n: '73', title: 'LangGraph 入门', goal: '把流程画成图',
          file: 'ai/6_Agent与工具调用/day73_LangGraph入门.md' },
        { n: '74', title: 'LangGraph：状态与分支', goal: '根据中间结果走不同的路',
          file: 'ai/6_Agent与工具调用/day74_LangGraph状态与分支.md' },
        { n: '75', title: 'LangGraph：中断与人工确认', goal: '执行到一半停下，等人确认再继续',
          file: 'ai/6_Agent与工具调用/day75_LangGraph中断与人工确认.md' },
        { n: '76', title: '记录与回放', goal: '每一步做了什么、花了多少',
          file: 'ai/6_Agent与工具调用/day76_记录与回放.md' },
        { n: '77', title: '评估 Agent', goal: '任务完成率、步数、成本',
          file: 'ai/6_Agent与工具调用/day77_评估Agent.md' },
        { n: '78', title: '阶段项目：多步骤助手', goal: '能查资料、能计算、关键操作要确认', project: '多步骤助手',
          file: 'ai/6_Agent与工具调用/day78_阶段项目_多步骤助手.md' },
      ],
    },
    {
      id: '7',
      title: '完整 AI 应用',
      range: 'Day 79-90',
      folder: '7_完整AI应用',
      lessons: [
        { n: '79', title: 'FastAPI 入门', goal: '第一个接口',
          file: 'ai/7_完整AI应用/day79_FastAPI入门.md' },
        { n: '80', title: '请求与响应模型', goal: 'pydantic + FastAPI',
          file: 'ai/7_完整AI应用/day80_请求与响应模型.md' },
        { n: '81', title: '流式接口', goal: '把大模型的流式输出转给前端',
          file: 'ai/7_完整AI应用/day81_流式接口.md' },
        { n: '82', title: '数据库', goal: 'SQLite 存对话记录',
          file: 'ai/7_完整AI应用/day82_数据库.md' },
        { n: '83', title: '会话管理', goal: '会话 ID、读取历史',
          file: 'ai/7_完整AI应用/day83_会话管理.md' },
        { n: '84', title: '认证', goal: 'API Key 与简单登录',
          file: 'ai/7_完整AI应用/day84_认证.md' },
        { n: '85', title: '接口测试', goal: 'TestClient，测试放进功能里一起写',
          file: 'ai/7_完整AI应用/day85_接口测试.md' },
        { n: '86', title: '界面', goal: 'Streamlit 做一个能用的页面',
          file: 'ai/7_完整AI应用/day86_界面.md' },
        { n: '87', title: '日志、监控与成本统计', goal: '每次调用记下耗时、token 和费用',
          file: 'ai/7_完整AI应用/day87_日志监控与成本统计.md' },
        { n: '88', title: '部署', goal: 'Docker 打包运行',
          file: 'ai/7_完整AI应用/day88_部署.md' },
        { n: '89', title: '毕业项目（一）', goal: '选一个真实需求，整合前面的能力', project: '毕业项目',
          file: 'ai/7_完整AI应用/day89_毕业项目一.md' },
        { n: '90', title: '毕业项目（二）', goal: '可运行、可演示、有文档', project: '毕业项目',
          file: 'ai/7_完整AI应用/day90_毕业项目二.md' },
      ],
    },
  ],
}

// ---------------------------------------------------------------------------
// NLP 算法工程师（原 48 周路线，含 11-13 加入的 RAG 专项）
// ---------------------------------------------------------------------------

const NREC = 'records/nlp/'
const record = (title: string, name: string): Lesson => ({ n: '记录', title, file: `${NREC}${name}.md` })

const nlp: Course = {
  id: 'nlp',
  title: 'NLP 算法工程师',
  route: '48 周路线（含 RAG 专项）',
  desc: '从向量和梯度讲起，经过传统机器学习、词向量、PyTorch，到 Transformer 微调和 RAG。',
  dir: 'nlp',
  home: '/nlp/',
  prefixes: ['/nlp/', '/records/nlp/'],
  homework: '仓库根目录的 `nlp/courseNN/`（和原来一样）',
  stages: [
    {
      id: '1',
      title: '数学与文本向量化',
      range: '第 1-23 课',
      folder: '1_数学与文本向量化',
      lessons: [
        { n: '预备1', title: 'NumPy 数组', goal: 'shape、axis、mean',
          file: 'nlp/1_数学与文本向量化/lesson00_1_NumPy数组.md' },
        { n: '预备2', title: '矩阵乘法', goal: 'X @ w 与形状',
          file: 'nlp/1_数学与文本向量化/lesson00_2_矩阵乘法.md' },
        { n: '1', title: '数学公式在描述什么', goal: '公式就是把一件事写成符号',
          file: 'nlp/1_数学与文本向量化/lesson01_数学公式在描述什么.md' },
        { n: '2', title: '变量', goal: '变量和权重的区别',
          file: 'nlp/1_数学与文本向量化/lesson02_变量.md' },
        { n: '3', title: '函数', goal: '模型就是一个把输入变成输出的函数',
          file: 'nlp/1_数学与文本向量化/lesson03_函数.md' },
        { n: '4', title: '参数', goal: '模型要学的就是参数',
          file: 'nlp/1_数学与文本向量化/lesson04_参数.md' },
        { n: '5', title: '损失', goal: '模型怎么知道自己预测得好不好',
          file: 'nlp/1_数学与文本向量化/lesson05_损失.md' },
        { n: '6', title: '模型怎样改进预测', goal: '根据损失调参数',
          file: 'nlp/1_数学与文本向量化/lesson06_模型怎样改进预测.md' },
        { n: '7', title: '梯度', goal: '告诉模型往哪个方向调',
          file: 'nlp/1_数学与文本向量化/lesson07_梯度.md' },
        { n: '8', title: '梯度下降完整走一遍', goal: '更新参数、重新算损失',
          file: 'nlp/1_数学与文本向量化/lesson08_梯度下降完整走一遍.md' },
        { n: '9', title: '学习率', goal: '步子太大为什么反而变差',
          file: 'nlp/1_数学与文本向量化/lesson09_学习率.md' },
        { n: '10', title: '导数是什么', goal: '变化的快慢',
          file: 'nlp/1_数学与文本向量化/lesson10_导数是什么.md' },
        { n: '11', title: '两个求导规则', goal: '常数、ax，再加 x 的 n 次方',
          file: 'nlp/1_数学与文本向量化/lesson11_两个求导规则.md' },
        { n: '12', title: '平方函数求导', goal: '为什么 x² 的导数是 2x',
          file: 'nlp/1_数学与文本向量化/lesson12_平方函数求导.md' },
        { n: '13', title: '链式法则', goal: '变化一层层传递',
          file: 'nlp/1_数学与文本向量化/lesson13_链式法则.md' },
        { n: '14', title: '用 Python 训练一个模型', goal: '手写一次参数更新',
          file: 'nlp/1_数学与文本向量化/lesson14_用Python训练一个模型.md' },
        { n: '15', title: '连续训练 10 次', goal: '训练循环',
          file: 'nlp/1_数学与文本向量化/lesson15_连续训练10次.md' },
        { n: '16', title: 'Token 与词 ID', goal: '计算机怎么理解文字',
          file: 'nlp/1_数学与文本向量化/lesson16_Token与词ID.md' },
        { n: '17', title: '词向量', goal: '用一串数字表示一个词',
          file: 'nlp/1_数学与文本向量化/lesson17_词向量.md' },
        { n: '18', title: '两个词的相似度', goal: '余弦相似度',
          file: 'nlp/1_数学与文本向量化/lesson18_两个词的相似度.md' },
        { n: '19', title: '文本向量表示', goal: '词袋：一句话变成一个向量',
          file: 'nlp/1_数学与文本向量化/lesson19_文本向量表示.md' },
        { n: '20', title: 'TF-IDF 入门', goal: '常见词不重要，少见词重要',
          file: 'nlp/1_数学与文本向量化/lesson20_TF-IDF入门.md' },
        { n: '21', title: '用 Python 计算 TF-IDF', goal: '手算一遍',
          file: 'nlp/1_数学与文本向量化/lesson21_用Python计算TF-IDF.md' },
        { n: '22', title: 'TF-IDF 综合练习', goal: '从看懂代码到自己写出来',
          file: 'nlp/1_数学与文本向量化/lesson22_TF-IDF综合练习.md' },
        { n: '23', title: '用 scikit-learn 生成 TF-IDF', goal: 'TfidfVectorizer，和手算的差别',
          file: 'nlp/1_数学与文本向量化/lesson23_用scikit-learn生成TF-IDF.md' },
      ],
      extras: {
        title: '学习记录',
        note: '当时的学习记录整理，按主题合并，一篇对应几课。第 1-33 课一课一页写好以后，这里只作底稿。',
        items: [
          record('第 1-2 天练习 · NumPy 与向量基础', '01_numpy与向量基础'),
          record('第 1-6 课 · 从公式到损失', '02_从公式到损失'),
          record('第 7 课 · 导数与梯度', '03_导数与梯度'),
          record('第 8-15 课 · 梯度下降', '04_梯度下降'),
          record('第 16-23 课 · 文本向量化', '05_文本向量化'),
        ],
      },
    },
    {
      id: '2',
      title: '传统机器学习与文本分类',
      range: '第 24-36 课',
      folder: '2_传统机器学习',
      lessons: [
        { n: '24', title: 'TF-IDF 关键词提取实战', goal: '读懂一段完整代码',
          file: 'nlp/2_传统机器学习/lesson24_TF-IDF关键词提取实战.md' },
        { n: '25', title: '用 TF-IDF 提取关键词', goal: '逐篇找出最重要的词',
          file: 'nlp/2_传统机器学习/lesson25_用TF-IDF提取关键词.md' },
        { n: '26', title: '机器学习是什么', goal: '特征、标签、模型，训练集和测试集',
          file: 'nlp/2_传统机器学习/lesson26_机器学习是什么.md' },
        { n: '27', title: '监督学习与文本分类', goal: '监督与无监督、中文分词、先划分再提取特征',
          file: 'nlp/2_传统机器学习/lesson27_监督学习与文本分类.md' },
        { n: '28', title: '第一个文本分类模型', goal: '分词 → TF-IDF → 逻辑回归 → 准确率',
          file: 'nlp/2_传统机器学习/lesson28_第一个文本分类模型.md' },
        { n: '29', title: '不要只看准确率', goal: '混淆矩阵、P / R / F1、阈值',
          file: 'nlp/2_传统机器学习/lesson29_不要只看准确率.md' },
        { n: '30', title: '模型优化与过拟合', goal: '训练和测试的差距',
          file: 'nlp/2_传统机器学习/lesson30_模型优化与过拟合.md' },
        { n: '31', title: '正则化', goal: 'L1、L2、C',
          file: 'nlp/2_传统机器学习/lesson31_正则化.md' },
        { n: '32', title: '模型复杂度', goal: '过拟合、欠拟合、偏差与方差',
          file: 'nlp/2_传统机器学习/lesson32_模型复杂度.md' },
        { n: '33', title: '交叉验证', goal: 'K 折、Pipeline、标准差',
          file: 'nlp/2_传统机器学习/lesson33_交叉验证.md' },
        { n: '34', title: '朴素贝叶斯', goal: '先验与后验、朴素假设、拉普拉斯平滑、alpha',
          file: 'nlp/2_传统机器学习/lesson34_朴素贝叶斯.md' },
        { n: '35', title: '逻辑回归与朴素贝叶斯对比', goal: '公平比较、逐条看错误、同一组折成对比较',
          file: 'nlp/2_传统机器学习/lesson35_逻辑回归与朴素贝叶斯对比.md' },
        { n: '36', title: '完整的中文文本分类项目', goal: '训练和预测分开、joblib 保存加载、自定义分词函数的坑',
          project: '中文文本分类器', file: 'nlp/2_传统机器学习/lesson36_完整的中文文本分类项目.md' },
      ],
      extras: {
        title: '学习记录',
        note: '第 24-33 课当时的学习记录整理。',
        items: [
          record('第 24-27 课 · 机器学习流程', '06_机器学习流程'),
          record('第 28-29 课 · 模型评估', '07_模型评估'),
          record('第 30-32 课 · 过拟合与正则化', '08_过拟合与正则化'),
          record('第 33 课 · 交叉验证', '09_交叉验证'),
        ],
      },
    },
    {
      id: '3',
      title: '语义表示与搜索',
      range: '第 37-41 课',
      folder: '3_语义表示与搜索',
      note: '先用第 37 课认识关键词匹配的局限，接着学 Word2Vec，再使用预训练 BGE。第 38 课之后有 7 节 NumPy 补充。',
      lessons: [
        { n: '37', title: '关键词搜索与语义搜索', goal: '换成 11987 条外卖评论、基线、TF-IDF 只认字面',
          file: 'nlp/3_语义表示与搜索/lesson37_关键词搜索与语义搜索.md' },
        { n: '37-1', title: '分布式假设与上下文窗口', goal: '数上下文共现，观察没有共同字的词何时相似',
          file: 'nlp/3_语义表示与搜索/lesson37_1_分布式假设与上下文窗口.md' },
        { n: '37-2', title: 'Word2Vec 的直觉', goal: '区分输入词向量、输出词向量和点积打分',
          file: 'nlp/3_语义表示与搜索/lesson37_2_Word2Vec的直觉.md' },
        { n: '37-3', title: 'CBOW 与 Skip-gram', goal: '在相同窗口下构造两种训练样本，理解负采样的用途',
          file: 'nlp/3_语义表示与搜索/lesson37_3_CBOW与SkipGram.md' },
        { n: '37-4', title: '训练自己的词向量', goal: '用同一合成中文语料训练两种模型，查近邻并诊断局限',
          file: 'nlp/3_语义表示与搜索/lesson37_4_训练自己的词向量.md' },
        { n: '38', title: 'Embedding 原理与实践', goal: '一句话一个向量，bge-small-zh',
          file: 'nlp/3_语义表示与搜索/lesson38_Embedding原理与实践.md' },
        { n: '补1', title: '一维数组与二维数组', goal: 'shape、ndim',
          file: 'nlp/3_语义表示与搜索/lesson38p1_一维数组与二维数组.md' },
        { n: '补2', title: '数组索引与维度变化', goal: 'A[0] 和 A[0:1] 差一维',
          file: 'nlp/3_语义表示与搜索/lesson38p2_数组索引与维度变化.md' },
        { n: '补3', title: 'reshape 改变数组形状', goal: '-1 自动推算，元素总数不变',
          file: 'nlp/3_语义表示与搜索/lesson38p3_reshape改变数组形状.md' },
        { n: '补4', title: '转置 .T', goal: '行向量与列向量',
          file: 'nlp/3_语义表示与搜索/lesson38p4_转置T.md' },
        { n: '补5', title: '*、np.dot 和 @ 的区别', goal: '逐元素乘法、点积、矩阵乘法',
          file: 'nlp/3_语义表示与搜索/lesson38p5_星号npdot和@的区别.md' },
        { n: '补6', title: '矩阵乘法与维度判断', goal: '(5,6) @ (6,) 和 (5,6) @ (6,1)',
          file: 'nlp/3_语义表示与搜索/lesson38p6_矩阵乘法与维度判断.md' },
        { n: '补7', title: '用真实例子理解语义搜索', goal: '归一化以后点积就是余弦',
          file: 'nlp/3_语义表示与搜索/lesson38p7_用真实例子理解语义搜索.md' },
        { n: '39', title: '基于 Embedding 的中文语义搜索', goal: '11987 条评论编码、矩阵乘向量、argsort 取前几名',
          file: 'nlp/3_语义表示与搜索/lesson39_基于Embedding的中文语义搜索.md' },
        { n: '40', title: 'Top-K 与检索质量评估', goal: 'Top-K、相似度阈值、Precision@K、Recall@K',
          file: 'nlp/3_语义表示与搜索/lesson40_Top-K与检索质量评估.md' },
        { n: '41', title: 'FAISS 向量数据库', goal: 'IndexFlatIP、search 返回两个、保存和读取索引',
          project: '中文语义搜索', file: 'nlp/3_语义表示与搜索/lesson41_FAISS向量数据库.md' },
      ],
    },
    {
      id: '4',
      title: '深度学习与 PyTorch',
      range: '第 42-48 课',
      folder: '4_深度学习与PyTorch',
      note: '每一课是一个单元，分几页；一页只讲一个概念，先用小数字讲懂，再写代码验证。全阶段用外卖评论当例子。',
      lessons: [
        { n: '42-1', title: '这个阶段要做什么', goal: '一个神经网络评论分类器的全貌，只看图，不写代码',
          file: 'nlp/4_深度学习与PyTorch/lesson42_1_这个阶段要做什么.md' },
        { n: '42-2', title: 'Jupyter', goal: '装上 Jupyter，学会一格一格跑代码',
          file: 'nlp/4_深度学习与PyTorch/lesson42_2_Jupyter.md' },
        { n: '43-1', title: '从逻辑回归到神经元', goal: '加权求和、偏置、激活函数，一个神经元就是逻辑回归',
          file: 'nlp/4_深度学习与PyTorch/lesson43_1_从逻辑回归到神经元.md' },
        { n: '43-2', title: '一层神经元', goal: '几个神经元排成一层，用矩阵一次算完',
          file: 'nlp/4_深度学习与PyTorch/lesson43_2_一层神经元.md' },
        { n: '43-3', title: '激活函数', goal: '为什么两层之间必须有 ReLU',
          file: 'nlp/4_深度学习与PyTorch/lesson43_3_激活函数.md' },
        { n: '43-4', title: '前向传播', goal: '手算一个两层小网络，从输入算到 Loss',
          file: 'nlp/4_深度学习与PyTorch/lesson43_4_前向传播.md' },
        { n: '43-5', title: '反向传播', goal: '在同一个小网络上，用链式法则手算每个权重的梯度',
          file: 'nlp/4_深度学习与PyTorch/lesson43_5_反向传播.md' },
        { n: '44-1', title: 'Tensor', goal: '和 NumPy 数组对照着学：创建、形状、运算',
          file: 'nlp/4_深度学习与PyTorch/lesson44_1_Tensor.md' },
        { n: '44-2', title: '自动求导', goal: 'requires_grad、backward()、.grad，验证 43-5 的手算',
          file: 'nlp/4_深度学习与PyTorch/lesson44_2_自动求导.md' },
        { n: '44-3', title: '梯度会累加', goal: '计算图、为什么每次要清零',
          file: 'nlp/4_深度学习与PyTorch/lesson44_3_梯度会累加.md' },
        { n: '44-4', title: 'optimizer 与训练循环', goal: 'zero_grad()、step()，把训练的五步写成循环',
          file: 'nlp/4_深度学习与PyTorch/lesson44_4_optimizer与训练循环.md' },
        { n: '45-1', title: 'nn.Linear', goal: '把 43-2 的一层神经元交给 PyTorch',
          file: 'nlp/4_深度学习与PyTorch/lesson45_1_nnLinear.md' },
        { n: '45-2', title: '激活函数层与 nn.Sequential', goal: '把层按顺序串起来',
          file: 'nlp/4_深度学习与PyTorch/lesson45_2_激活函数层与nnSequential.md' },
        { n: '45-3', title: 'nn.Module', goal: '自己写模型：__init__ 准备层，forward 写计算；parameters() 交给优化器',
          file: 'nlp/4_深度学习与PyTorch/lesson45_3_nnModule.md' },
        { n: '45-4', title: 'softmax 与交叉熵', goal: '两个分数变成概率，分类用的 Loss',
          file: 'nlp/4_深度学习与PyTorch/lesson45_4_softmax与交叉熵.md' },
        { n: '45-5', title: '第一个神经网络分类器', goal: 'TF-IDF 特征 + nn.Linear（就是第 37 课的逻辑回归），再加一个隐藏层比效果',
          file: 'nlp/4_深度学习与PyTorch/lesson45_5_第一个神经网络分类器.md' },
        { n: '46-1', title: 'Embedding', goal: 'one-hot 乘矩阵，就等于查表',
          file: 'nlp/4_深度学习与PyTorch/lesson46_1_Embedding.md' },
        { n: '46-2', title: '文本变张量', goal: '按字建词表、截断、padding，做出 input_ids',
          file: 'nlp/4_深度学习与PyTorch/lesson46_2_文本变张量.md' },
        { n: '46-3', title: 'Dataset 与 DataLoader', goal: '一次取一批，打乱顺序',
          file: 'nlp/4_深度学习与PyTorch/lesson46_3_Dataset与DataLoader.md' },
        { n: '46-4', title: '带 mask 的平均池化', goal: '每个字一个向量，变成一句话一个向量，PAD 不算进去',
          file: 'nlp/4_深度学习与PyTorch/lesson46_4_带mask的平均池化.md' },
        { n: '46-5', title: 'Embedding 分类模型', goal: '完整训练，和 TF-IDF 模型比较；看模型学到了什么',
          file: 'nlp/4_深度学习与PyTorch/lesson46_5_Embedding分类模型.md' },
        { n: '47-1', title: '验证集与 Loss 曲线', goal: 'train() / eval()、no_grad()，在 Jupyter 里画 Loss 曲线',
          file: 'nlp/4_深度学习与PyTorch/lesson47_1_验证集与Loss曲线.md' },
        { n: '47-2', title: '防止过拟合', goal: 'dropout、早停、保存验证集上最好的模型',
          file: 'nlp/4_深度学习与PyTorch/lesson47_2_防止过拟合.md' },
        { n: '48-1', title: 'RNN', goal: '按顺序读一句话，手算一步 hidden state',
          file: 'nlp/4_深度学习与PyTorch/lesson48_1_RNN.md' },
        { n: '48-2', title: 'LSTM', goal: '梯度消失、门的直觉、nn.LSTM 的输出形状，和 46-5 比',
          file: 'nlp/4_深度学习与PyTorch/lesson48_2_LSTM.md' },
        { n: '48-3', title: 'TextCNN', goal: '选学',
          file: 'nlp/4_深度学习与PyTorch/lesson48_3_TextCNN.md' },
        { n: '48-4', title: '为什么需要注意力', goal: '阶段小结：RNN 不能并行、记不住远处的字，引出第 49 课',
          file: 'nlp/4_深度学习与PyTorch/lesson48_4_为什么需要注意力.md' },
      ],
    },
    {
      id: '5',
      title: 'Transformer 与预训练模型',
      range: '第 49-60 课',
      folder: '5_Transformer与预训练模型',
      lessons: [
        { n: '49', title: '注意力的直觉', goal: '读一句话时，每个词该看哪里',
          file: 'nlp/5_Transformer与预训练模型/lesson49_注意力的直觉.md' },
        { n: '50', title: 'Self-Attention', goal: 'Q、K、V 拆开讲，用小数字手算一次',
          file: 'nlp/5_Transformer与预训练模型/lesson50_SelfAttention.md' },
        { n: '51-1', title: '多头注意力', goal: '把单头分成多个子空间，再拼接混合',
          file: 'nlp/5_Transformer与预训练模型/lesson51_1_多头注意力.md' },
        { n: '51-2', title: '位置编码', goal: '把位置线索加进 token 向量',
          file: 'nlp/5_Transformer与预训练模型/lesson51_2_位置编码.md' },
        { n: '52-1', title: 'Encoder', goal: 'Self-Attention、残差、LayerNorm、FFN 如何组成编码器',
          file: 'nlp/5_Transformer与预训练模型/lesson52_1_Encoder.md' },
        { n: '52-2', title: 'Decoder 与因果掩码', goal: '不能偷看未来；怎样通过 cross-attention 查询源序列',
          file: 'nlp/5_Transformer与预训练模型/lesson52_2_Decoder与因果掩码.md' },
        { n: '52-3', title: 'Transformer 完整数据流', goal: '把 Encoder、Decoder 与词表输出串起来',
          file: 'nlp/5_Transformer与预训练模型/lesson52_3_Transformer完整数据流.md' },
        { n: '53-1', title: '为什么不能只按字切', goal: '自建中文基线的边界；词表、ID 与 Embedding 必须配套',
          file: 'nlp/5_Transformer与预训练模型/lesson53_1_为什么不能只按字切.md' },
        { n: '53-2', title: 'BPE 与子词切分', goal: '合并规则怎样从训练语料学出，又怎样用于编码',
          file: 'nlp/5_Transformer与预训练模型/lesson53_2_BPE与子词切分.md' },
        { n: '53-3', title: '用 Hugging Face Tokenizer 查看输入输出', goal: '离线检查 BGE 的 WordPiece 切分、ID、补齐与 mask',
          file: 'nlp/5_Transformer与预训练模型/lesson53_3_用HuggingFaceTokenizer查看输入输出.md' },
        { n: '54-1', title: 'BERT 是什么与上下文化表示', goal: '理解 BERT Encoder 如何让 token 表示随上下文变化；离线查看 BGE 输出',
          file: 'nlp/5_Transformer与预训练模型/lesson54_1_BERT是什么与上下文化表示.md' },
        { n: '54-2', title: 'BERT 预训练原理', goal: '区分 MLM、原始 NSP、预训练与微调，并认识它们的边界',
          file: 'nlp/5_Transformer与预训练模型/lesson54_2_BERT预训练原理.md' },
        { n: '54-3', title: '从 BERT 表示到文本分类', goal: '把 CLS 表示接到分类头，理解 logits、标签与微调的关系',
          file: 'nlp/5_Transformer与预训练模型/lesson54_3_从BERT表示到文本分类.md' },
        { n: '55-1', title: 'BERT 与 GPT 的任务边界', goal: '从上下文可见性和输出接口区分 Encoder 与自回归生成',
          file: 'nlp/5_Transformer与预训练模型/lesson55_1_BERT与GPT的任务边界.md' },
        { n: '55-2', title: '逐 token 生成机制', goal: '用固定 logits 验证贪心、temperature 与 top-k，不伪造 GPT 输出',
          file: 'nlp/5_Transformer与预训练模型/lesson55_2_逐token生成机制.md' },
        { n: '55-3', title: '分类、检索、生成的模型选择', goal: '按输出对象、指标和失败代价选择模型接口',
          file: 'nlp/5_Transformer与预训练模型/lesson55_3_分类检索生成的模型选择.md' },
        { n: '56-1', title: '配置、Tokenizer 与权重的契约', goal: '理解配置、词表和权重必须成套加载',
          file: 'nlp/5_Transformer与预训练模型/lesson56_1_配置Tokenizer与权重的契约.md' },
        { n: '56-2', title: '离线从文本到 Encoder 输出', goal: '只用本地 BGE 和 local_files_only 跑通文本到隐状态',
          file: 'nlp/5_Transformer与预训练模型/lesson56_2_离线从文本到Encoder输出.md' },
        { n: '56-3', title: '离线缓存、版本与模型卡', goal: '记录快照、版本、模型卡与可复现加载边界',
          file: 'nlp/5_Transformer与预训练模型/lesson56_3_离线缓存版本与模型卡.md' },
        { n: '57-1', title: '数据审计与标签边界', goal: '只读审计外卖评论数据，明确标签语义和数据风险',
          file: 'nlp/5_Transformer与预训练模型/lesson57_1_数据审计与标签边界.md' },
        { n: '57-2', title: '固定三分切分 Manifest', goal: '固定数据成员，在开始训练前检查 train/validation 的重叠与标签冲突',
          file: 'nlp/5_Transformer与预训练模型/lesson57_2_固定三分切分Manifest.md' },
        { n: '57-3', title: 'Transformer 批处理与动态补齐', goal: '验证动态补齐，并建立冻结 BGE 的分类基线',
          file: 'nlp/5_Transformer与预训练模型/lesson57_3_Transformer批处理与动态补齐.md' },
        { n: '58-1', title: '分类头与可训练参数', goal: '理解 logits、CrossEntropy 和一次端到端优化器更新',
          file: 'nlp/5_Transformer与预训练模型/lesson58_1_分类头与可训练参数.md' },
        { n: '58-2', title: '训练、验证、早停与检查点', goal: '区分 train/eval，并保存可重放推理的最佳 checkpoint',
          file: 'nlp/5_Transformer与预训练模型/lesson58_2_训练验证早停检查点.md' },
        { n: '58-3', title: 'CPU 微调可行性与最终测试', goal: '验证小样本 CPU 微调链路，并保留固定 test 集到方案定稿后',
          file: 'nlp/5_Transformer与预训练模型/lesson58_3_CPU微调可行性与最终测试.md' },
        { n: '59', title: '微调（三）与公平比较', goal: '在固定 manifest 上实际重跑基线，并仅用 validation 定稿 BGE checkpoint',
          file: 'nlp/5_Transformer与预训练模型/lesson59_微调三与公平比较.md' },
        { n: '60', title: '项目三：Transformer 文本分类', goal: '冻结模型、唯一 test、本地 CLI、报告与复现', project: 'Transformer 文本分类',
          file: 'nlp/5_Transformer与预训练模型/lesson60_项目三_Transformer文本分类.md' },
      ],
    },
    {
      id: '6',
      title: '模型评估与 RAG 基础',
      range: '第 61-72 课',
      folder: '6_评估RAG与求职',
      note: '先系统练习模型评估，再完成离线 RAG 基线。第 57 课（二）已安排训练前的快速切分检查，第 61 课继续分析标签与数据边界。',
      lessons: [
        { n: '61', title: '标签噪声与数据泄漏', goal: '审计重复、同文异标与数据访问边界',
          file: 'nlp/6_评估RAG与求职/lesson61_标签噪声与数据泄漏.md' },
        { n: '62', title: 'ROC-AUC 与阈值', goal: '只在 validation 上读曲线并选择候选阈值',
          file: 'nlp/6_评估RAG与求职/lesson62_ROC-AUC与阈值.md' },
        { n: '63', title: '类别不平衡', goal: '用受控 class_weight 对照解释 Macro F1 与 Recall',
          file: 'nlp/6_评估RAG与求职/lesson63_类别不平衡.md' },
        { n: '64', title: '超参数调优', goal: 'train 内网格搜索 + Pipeline，避免特征泄漏',
          file: 'nlp/6_评估RAG与求职/lesson64_超参数调优.md' },
        { n: '65', title: '错误分析与消融实验', goal: '基于 validation 切片归因并设计单变量消融',
          file: 'nlp/6_评估RAG与求职/lesson65_错误分析与消融实验.md' },
        { n: '66', title: 'RAG 回顾', goal: '审计既有 RAG 接口与真实能力边界', note: 'AI 应用开发 Day 46-65',
          file: 'nlp/6_评估RAG与求职/lesson66_RAG回顾.md' },
        { n: '67', title: '文档切块实验', goal: '仅用开发集比较 Chunk Size 与 Overlap',
          file: 'nlp/6_评估RAG与求职/lesson67_文档切块实验.md' },
        { n: '68', title: '混合检索', goal: '理解词法/向量 RRF 融合与权限边界',
          file: 'nlp/6_评估RAG与求职/lesson68_混合检索.md' },
        { n: '69', title: '重排序模型', goal: '区分规则重排和真实 reranker 的成本边界',
          file: 'nlp/6_评估RAG与求职/lesson69_重排序模型.md' },
        { n: '70', title: '近似最近邻', goal: '受控比较 FAISS Flat、IVF 与 HNSW',
          file: 'nlp/6_评估RAG与求职/lesson70_近似最近邻.md' },
        { n: '71', title: '检索证据覆盖与拒答', goal: '只验证证据覆盖、引用与拒答，不评估生成幻觉',
          file: 'nlp/6_评估RAG与求职/lesson71_检索证据覆盖与拒答.md' },
        { n: '72', title: '项目四：企业知识库 RAG', goal: '提交开发集选参与冻结最终集一次评估报告', project: '企业知识库 RAG',
          file: 'nlp/6_评估RAG与求职/lesson72_项目四_企业知识库RAG.md' },
      ],
    },
    {
      id: '7',
      title: 'RAG 进阶实验',
      range: '第 79-82 课',
      folder: '7_RAG进阶实验',
      note: '完成第 72 课后，继续在独立开发集上做 Top-K 对照、真实重排和生成归因，再整理作品。',
      lessons: [
        { n: '79', title: 'Top-K 与上下文预算', goal: '用同一候选顺序比较 K、完整证据覆盖与预算截断',
          file: 'nlp/7_RAG进阶实验/lesson79_TopK与上下文预算.md' },
        { n: '80', title: '真实 Cross-Encoder 重排', goal: '在固定候选集比较排序指标与额外延迟',
          file: 'nlp/7_RAG进阶实验/lesson80_真实CrossEncoder重排.md' },
        { n: '81', title: '真实生成与幻觉归因', goal: '对照实际检索与人工标注证据，逐条核验事实和引用',
          file: 'nlp/7_RAG进阶实验/lesson81_真实生成与幻觉归因.md' },
        { n: '82', title: '项目四进阶：RAG 评估报告', goal: '冻结实验配置，交付可复现的对照与错误分析', project: '企业知识库 RAG',
          file: 'nlp/7_RAG进阶实验/lesson82_项目四进阶_RAG评估报告.md' },
      ],
    },
    {
      id: '8',
      title: '部署、作品与求职',
      range: '第 73-78 课',
      folder: '6_评估RAG与求职',
      note: '保留原课号。第 73–74 课也可在完成文本分类项目后独立练习。作品整理和面试使用完整的项目报告与失败案例。',
      lessons: [
        { n: '73', title: '推理效率', goal: '模型变小、批量推理',
          file: 'nlp/6_评估RAG与求职/lesson73_推理效率.md' },
        { n: '74', title: '用 FastAPI 部署模型', goal: '把训练好的模型做成接口',
          file: 'nlp/6_评估RAG与求职/lesson74_用FastAPI部署模型.md' },
        { n: '75', title: '整理作品', goal: 'README、实验记录、GitHub 主页',
          file: 'nlp/6_评估RAG与求职/lesson75_整理作品.md' },
        { n: '76', title: '论文入门', goal: '读懂一篇经典论文的结构',
          file: 'nlp/6_评估RAG与求职/lesson76_论文入门.md' },
        { n: '77', title: '面试准备（一）', goal: '机器学习基础题',
          file: 'nlp/6_评估RAG与求职/lesson77_面试准备一.md' },
        { n: '78', title: '面试准备（二）', goal: 'NLP 原理与讲项目',
          file: 'nlp/6_评估RAG与求职/lesson78_面试准备二.md' },
      ],
    },
  ],
}

export const courses: Course[] = [ai, nlp]

// ---------------------------------------------------------------------------
// 查询
// ---------------------------------------------------------------------------

/** 「Day 23」「第 34 课」；讲义章号、预备课、「练」「记录」这类原样返回 */
const CN = ['', '一', '二', '三', '四', '五', '六', '七', '八', '九', '十']

export function numberLabel(course: Course, n: string): string {
  const sub = /^(\d+)-(\d+)$/.exec(n)
  if (sub) return `第 ${sub[1]} 课（${CN[Number(sub[2])] ?? sub[2]}）`
  if (n.startsWith('补')) return `NumPy 补充 ${n.slice(1)}`
  if (!/^\d+$/.test(n)) return n
  return course.id === 'ai' ? `Day ${n}` : `第 ${n} 课`
}

export function normalizePath(path: string): string {
  return decodeURI(path).replace(/\.html$/, '').replace(/\/index$/, '/')
}

export function courseOf(path: string): Course | undefined {
  const p = normalizePath(path)
  return courses.find((c) => c.prefixes.some((pre) => p.startsWith(pre)))
}

export interface Found {
  course: Course
  stage: Stage
  lesson: Lesson
  parent?: Lesson      // 加练：挂在哪一天下面
  extra?: string       // 阶段附加材料的名字：「讲义（旧版）」「学习记录」
}

export function findLesson(path: string): Found | undefined {
  const p = normalizePath(path)
  const hit = (l: Lesson) => !!l.file && linkOf(l.file) === p
  for (const course of courses) {
    for (const stage of course.stages) {
      for (const lesson of stage.lessons) {
        if (hit(lesson)) return { course, stage, lesson }
        const ex = lesson.extras?.find(hit)
        if (ex) return { course, stage, lesson: ex, parent: lesson }
      }
      const se = stage.extras?.items.find(hit)
      if (se) return { course, stage, lesson: se, extra: stage.extras!.title }
    }
  }
  return undefined
}

/** 一天能不能学：有课文，或者有加练 */
export function entryLink(l: Lesson): string | undefined {
  if (l.file) return linkOf(l.file)
  const first = l.extras?.find((e) => e.file)
  return first ? linkOf(first.file!) : undefined
}

/** 这一天要标记完成的所有页面（课文 + 加练） */
export function pagesOf(l: Lesson): string[] {
  return [l.file, ...(l.extras ?? []).map((e) => e.file)]
    .filter((f): f is string => !!f).map(linkOf)
}

export function stagePages(s: Stage): string[] {
  return [...s.lessons.flatMap(pagesOf), ...(s.extras?.items ?? []).flatMap(pagesOf)]
}

// ---------------------------------------------------------------------------
// 侧边栏：每门课一套。只列已经有内容的天；还没写的在课表里看
// ---------------------------------------------------------------------------

function label(n: string, title: string): string {
  return `<span class="pe-n">${n}</span><span class="pe-t">${title}</span>`
}

interface Item { text: string; link?: string; collapsed?: boolean; items?: Item[] }

function courseSidebar(course: Course): Item[] {
  const stages: Item[] = []
  for (const s of course.stages) {
    const items: Item[] = []
    for (const l of s.lessons) {
      const extras = (l.extras ?? []).filter((e) => e.file)
      if (!l.file && !extras.length) continue
      items.push({
        text: label(l.n, l.file ? l.title : `${l.title}<span class="pe-wip">待写</span>`),
        link: l.file ? linkOf(l.file) : undefined,
        items: extras.length
          ? extras.map((e) => ({ text: label('练', e.title), link: linkOf(e.file!) }))
          : undefined,
      })
    }
    if (s.extras) {
      items.push({
        text: s.extras.title,
        collapsed: true,
        items: s.extras.items.filter((e) => e.file)
          .map((e) => ({ text: label(e.n, e.title), link: linkOf(e.file!) })),
      })
    }
    if (!items.length) continue
    stages.push({
      text: `阶段 ${s.id} · ${s.title}<span class="pe-range">${s.range}</span>`,
      collapsed: true,          // 只展开当前这一页所在的阶段（VitePress 会自动展开）
      items,
    })
  }
  return [{ text: '课表与进度', link: course.home }, ...stages]
}

export function sidebar(): Record<string, Item[]> {
  const result: Record<string, Item[]> = {}
  for (const course of courses) {
    for (const prefix of course.prefixes) result[prefix] = courseSidebar(course)
  }
  return result
}
