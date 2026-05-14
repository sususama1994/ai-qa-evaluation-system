# 飞书CLI能力介绍与使用指南

## 一、飞书CLI简介

飞书CLI（Lark CLI）是飞书官方提供的命令行工具，允许你通过命令行界面管理和操作飞书的各种功能，无需打开网页或客户端。它就像是一个"飞书遥控器"，让你可以在终端中完成几乎所有的飞书操作。

### 1.1 为什么使用飞书CLI？

- **效率提升**：无需打开浏览器或客户端，直接在终端完成操作
- **自动化友好**：可以集成到脚本和系统中，实现自动化工作流
- **批量操作**：轻松处理大量数据和重复任务
- **开发者友好**：适合程序员和技术人员使用

### 1.2 当前授权状态

- **用户**：苏苏
- **用户ID**：ou_94dc61d5ff569d54a47c10f3fbfed8a9
- **应用ID**：cli_aa89531434f8dcc4
- **授权时间**：2026年5月13日
- **权限范围**：包含文档、多维表格、消息、日历、任务、邮件、视频会议等160+权限

---

## 二、主要能力详细介绍

### 2.1 文档管理 (docs)

这是最常用也是最强大的功能之一，允许你创建、编辑、搜索和管理飞书文档。

#### 核心功能

| 功能 | 说明 |
|------|------|
| 创建文档 | 创建新的飞书文档，支持Markdown格式 |
| 获取文档 | 根据文档ID获取文档内容和元数据 |
| 更新文档 | 向文档中添加或修改内容 |
| 搜索文档 | 在云空间中搜索文档 |
| 导出文档 | 导出为PDF、Word等格式 |
| 管理权限 | 设置文档的访问权限和协作人员 |
| 管理评论 | 添加、回复和管理文档评论 |

#### 常用命令示例

```bash
# 创建文档
lark-cli docs +create --title "评估报告" --markdown "# 标题\n\n内容"

# 搜索文档
lark-cli docs +search --query "兼职答疑"

# 获取文档内容
lark-cli docs +fetch --doc-id X30XdafB8om4KOxnj1ecjuWFnXf

# 导出文档为PDF
lark-cli docs +export --doc-id <文档ID> --type pdf
```

#### 实际应用场景

1. **评估报告自动生成**：将AI评估系统的结果自动写入飞书文档
2. **知识沉淀**：将评估过程中的发现整理成文档分享给团队
3. **模板化输出**：创建标准化的评估报告模板，批量生成报告

---

### 2.2 多维表格 (base)

飞书多维表格是强大的数据管理工具，CLI支持完整的CRUD操作。

#### 核心功能

| 功能 | 说明 |
|------|------|
| 创建多维表格 | 创建新的多维表格应用 |
| 表管理 | 添加、删除、重命名工作表 |
| 字段管理 | 创建和配置各种类型的字段 |
| 记录操作 | 增删改查记录（类似数据库操作） |
| 视图管理 | 创建不同类型的视图（表格、看板、甘特图等） |
| 角色权限 | 设置不同成员的角色和权限 |

#### 常用命令示例

```bash
# 创建记录
lark-cli base +record-create --table-id <表格ID> --data '{
  "姓名": "张三",
  "评分": 8.5,
  "评语": "表现优秀"
}'

# 读取记录
lark-cli base +record-read --table-id <表格ID> --record-id <记录ID>

# 批量读取记录
lark-cli base +record-mget --table-id <表格ID> --record-ids <记录ID列表>

# 更新记录
lark-cli base +record-update --table-id <表格ID> --record-id <记录ID> --data '{"评分": 9.0}'

# 删除记录
lark-cli base +record-delete --table-id <表格ID> --record-id <记录ID>

# 搜索记录
lark-cli base +record-search --table-id <表格ID> --filter '评分 > 8'
```

#### 实际应用场景

1. **评估数据管理**：将所有评估记录存入多维表格，便于分析和可视化
2. **数据看板**：创建看板视图，直观展示评估结果分布
3. **自动化提醒**：结合工作流，设置评分低于阈值时自动提醒

---

### 2.3 即时消息 (im)

即时消息功能让你可以在终端直接发送和接收飞书消息。

#### 核心功能

| 功能 | 说明 |
|------|------|
| 发送消息 | 发送文本、图片、文件等到群聊或私聊 |
| 读取消息 | 获取聊天记录和消息内容 |
| 搜索消息 | 在聊天记录中搜索关键词 |
| 群聊管理 | 创建群聊、添加成员、管理群设置 |
| 消息交互 | 回复、撤回、置顶等操作 |

#### 常用命令示例

```bash
# 发送文本消息给用户
lark-cli im +messages-send --user-id ou_94dc61d5ff569d54a47c10f3fbfed8a9 --text "评估完成！"

# 发送Markdown格式消息
lark-cli im +messages-send --chat-id <群ID> --markdown "**评估报告摘要**\n\n- 总评估数：49条\n- 平均分：6.1分"

# 发送图片
lark-cli im +messages-send --chat-id <群ID> --image ./chart.png

# 发送文件
lark-cli im +messages-send --chat-id <群ID> --file ./report.pdf

# 查看聊天列表
lark-cli im +chat-list

# 搜索群聊
lark-cli im +chat-search --keyword "评估"

# 获取聊天消息
lark-cli im +chat-messages-list --chat-id <群ID> --limit 20

# 搜索消息
lark-cli im +messages-search --keyword "评估报告" --chat-id <群ID>
```

#### 实际应用场景

1. **评估完成通知**：评估完成后自动发送消息通知相关人员
2. **日报/周报推送**：定时发送评估统计报告
3. **异常提醒**：评估发现问题或分数异常时及时通知
4. **团队协作**：在群聊中分享评估结果和讨论问题

---

### 2.4 日历管理 (calendar)

日历功能让你可以管理日程和会议。

#### 核心功能

| 功能 | 说明 |
|------|------|
| 查看日程 | 查看今日、本周的日程安排 |
| 创建日程 | 创建会议或日程事件 |
| 更新日程 | 修改日程时间、内容、参与者 |
| 删除日程 | 删除不需要的日程 |
| 查询忙闲 | 查询成员的忙闲状态 |
| 推荐时间 | 智能推荐适合开会的时间段 |
| 会议室预定 | 查询和预定会议室 |

#### 常用命令示例

```bash
# 查看今日日程
lark-cli calendar +agenda

# 查看本周日程
lark-cli calendar +agenda --days 7

# 创建会议
lark-cli calendar +event-create --title "评估评审会议" --start "2026-05-14 10:00" --end "2026-05-14 11:00"

# 查询忙闲
lark-cli calendar +freebusy --users ou_94dc61d5ff569d54a47c10f3fbfed8a9 --start "2026-05-14 09:00" --end "2026-05-14 18:00"

# 获取日程详情
lark-cli calendar +event-get --event-id <日程ID>

# 更新日程
lark-cli calendar +event-update --event-id <日程ID> --title "新标题"

# 回复日程邀请
lark-cli calendar +rsvp --event-id <日程ID> --action accept
```

#### 实际应用场景

1. **评估会议安排**：安排定期的评估结果评审会议
2. **日程提醒**：设置评估任务截止日期提醒
3. **会议协调**：查询团队成员的忙闲状态，安排最佳会议时间

---

### 2.5 任务管理 (task)

任务功能帮助你和团队管理待办事项和项目进度。

#### 核心功能

| 功能 | 说明 |
|------|------|
| 创建任务 | 创建新的任务和待办 |
| 分配任务 | 将任务分配给团队成员 |
| 查看任务 | 获取个人或团队的任务列表 |
| 更新任务 | 修改任务状态、截止日期等 |
| 子任务 | 创建任务的子任务，支持层层分解 |
| 评论协作 | 在任务中添加评论和讨论 |
| 附件管理 | 上传和管理任务附件 |

#### 常用命令示例

```bash
# 创建任务
lark-cli task +task-create --title "完成评估报告" --due "2026-05-15"

# 获取我的任务列表
lark-cli task +get-my-tasks

# 获取任务详情
lark-cli task +task-get --task-id <任务ID>

# 更新任务状态
lark-cli task +task-update --task-id <任务ID> --completed true

# 分配任务给成员
lark-cli task +task-create --title "审核评估结果" --assignee ou_xxxxxxxx

# 创建子任务
lark-cli task +task-create --title "子任务" --parent-id <父任务ID>

# 添加评论
lark-cli task +comment-create --task-id <任务ID> --content "已完成初步审核"
```

#### 实际应用场景

1. **评估任务分解**：将大型评估项目分解为多个小任务
2. **进度跟踪**：跟踪每个评估任务的状态和完成情况
3. **协作分配**：将评估任务分配给不同的团队成员
4. **责任追溯**：通过任务记录明确责任和进度

---

### 2.6 知识库 (wiki)

知识库功能让你可以构建和维护团队的知识体系。

#### 核心功能

| 功能 | 说明 |
|------|------|
| 空间管理 | 创建和管理知识库空间 |
| 节点操作 | 创建、编辑、移动、复制页面节点 |
| 成员管理 | 设置知识库空间的访问成员和权限 |
| 文档导入 | 从本地导入文档到知识库 |
| 结构维护 | 维护知识库的目录结构 |

#### 常用命令示例

```bash
# 查看知识库空间列表
lark-cli wiki +space-list

# 获取空间详情
lark-cli wiki +space-get --space-id <空间ID>

# 创建页面节点
lark-cli wiki +node-create --space-id <空间ID> --title "评估规范"

# 获取节点详情
lark-cli wiki +node-get --node-token <节点token>

# 移动节点
lark-cli wiki +node-move --node-token <节点token> --parent-token <新父节点token>

# 设置节点成员
lark-cli wiki +member-create --node-token <节点token> --member-id ou_xxxxxxxx --role viewer
```

#### 实际应用场景

1. **评估知识库**：建立评估标准、流程、案例的知识库
2. **团队文档中心**：集中管理团队的所有文档和资料
3. **新人培训资料**：整理培训材料，方便新人学习

---

### 2.7 邮件管理 (mail)

邮件功能让你可以在终端处理邮件业务。

#### 核心功能

| 功能 | 说明 |
|------|------|
| 发送邮件 | 发送带附件的邮件 |
| 读取邮件 | 获取邮件内容和元数据 |
| 草稿管理 | 保存和管理邮件草稿 |
| 文件夹管理 | 管理邮件文件夹和标签 |
| 搜索邮件 | 在邮箱中搜索邮件 |
| 联系人管理 | 管理邮件联系人 |

#### 常用命令示例

```bash
# 发送邮件
lark-cli mail +send --to "colleague@company.com" --subject "评估报告" --body "请查收附件"

# 发送带附件的邮件
lark-cli mail +send --to "team@company.com" --subject "周报" --body "本周评估汇总" --attachments ./report.pdf

# 读取收件箱
lark-cli mail +inbox --limit 10

# 搜索邮件
lark-cli mail +search --query "评估报告" --folder inbox

# 创建草稿
lark-cli mail +draft-create --to "recipient@company.com" --subject "草稿" --body "待发送的内容"

# 管理文件夹
lark-cli mail +folder-list
```

#### 实际应用场景

1. **报告发送**：将评估报告通过邮件发送给相关人员
2. **外部协作**：与外部合作伙伴通过邮件沟通
3. **归档管理**：搜索和归档重要邮件

---

### 2.8 视频会议 (vc)

视频会议功能让你可以查询和管理会议信息。

#### 核心功能

| 功能 | 说明 |
|------|------|
| 会议搜索 | 搜索历史会议记录 |
| 会议详情 | 获取会议的详细信息和参会人员 |
| 会议纪要 | 获取会议AI生成的纪要和待办 |
| 录制回放 | 获取会议录制和回放链接 |

#### 常用命令示例

```bash
# 搜索会议
lark-cli vc +meeting-search --date "2026-05-13"

# 获取会议详情
lark-cli vc +meeting-get --meeting-id <会议ID>

# 获取会议纪要
lark-cli vc +meeting-get --meeting-id <会议ID> --with-summary

# 获取参会人员列表
lark-cli vc +meeting-get --meeting-id <会议ID> --with-participants

# 下载会议录制
lark-cli vc +meeting-get --meeting-id <会议ID> --with-recordings
```

#### 实际应用场景

1. **会议回顾**：回顾评估相关会议的讨论内容
2. **纪要整理**：获取会议AI纪要，整理成文档
3. **参会统计**：统计会议参会人员情况

---

## 三、基于你的情况详细推荐

根据你正在开发的**兼职答疑AI评估系统**，以下是针对你项目的详细推荐。

### 3.1 项目需求分析

你的AI评估系统需要：
1. **数据处理**：读取Excel/CSV格式的评估数据
2. **自动化评估**：对答疑记录进行评分
3. **结果展示**：生成可视化的评估报告
4. **团队协作**：与团队成员分享评估结果
5. **持续跟踪**：定期评估和跟踪答疑质量

### 3.2 能力优先级排序

#### 第一优先级（立即可用）

**1. 文档管理 (docs)**
- **原因**：评估结果需要以文档形式呈现和分享
- **具体应用**：
  - 自动生成评估报告文档
  - 创建评估结果的可视化报告
  - 整理评估标准和案例文档

**使用建议**：
```bash
# 在你的Python脚本中添加：
import subprocess

def save_evaluation_report(report_content, title):
    # 保存为临时文件
    with open('temp_report.md', 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    # 调用CLI创建文档
    result = subprocess.run([
        'lark-cli', 'docs', '+create',
        '--title', title,
        '--markdown', '@./temp_report.md'
    ], capture_output=True, text=True)
    
    return result.stdout
```

**2. 即时消息 (im)**
- **原因**：需要及时通知评估结果和异常情况
- **具体应用**：
  - 评估完成后自动发送通知
  - 异常分数提醒（如评分过低）
  - 定时发送日报/周报

**使用建议**：
```python
def notify_evaluation_complete(summary):
    subprocess.run([
        'lark-cli', 'im', '+messages-send',
        '--user-id', 'ou_94dc61d5ff569d54a47c10f3fbfed8a9',
        '--text', f"评估完成！\n{summary}"
    ])
```

#### 第二优先级（近期规划）

**3. 多维表格 (base)**
- **原因**：需要存储和管理大量评估数据
- **具体应用**：
  - 建立评估数据库
  - 创建评估数据看板
  - 实现数据分析和筛选

**4. 任务管理 (task)**
- **原因**：需要管理评估任务和团队协作
- **具体应用**：
  - 创建评估任务清单
  - 分配和跟踪评估任务
  - 记录任务完成情况

#### 第三优先级（长期扩展）

**5. 日历管理 (calendar)**
- 安排定期评估会议
- 设置评估截止日期提醒

**6. 知识库 (wiki)**
- 建立评估标准和案例库
- 整理团队知识沉淀

---

## 四、详细入门教程

### 4.1 第一步：验证安装和授权

```bash
# 查看当前授权状态
lark-cli auth status

# 预期输出应包含：
# - appId: cli_xxx
# - tokenStatus: valid
# - userName: 你的名字
```

### 4.2 第二步：创建你的第一篇文档

```bash
# 创建一篇简单的文档
lark-cli docs +create \
  --title "我的第一篇文档" \
  --markdown "# 欢迎\n\n这是使用飞书CLI创建的文档！"

# 创建完成后，你会得到文档ID和访问链接
```

### 4.3 第三步：发送第一条消息

```bash
# 发送测试消息给自己
lark-cli im +messages-send \
  --user-id ou_94dc61d5ff569d54a47c10f3fbfed8a9 \
  --text "飞书CLI连接成功！"

# 你应该能在飞书中收到这条消息
```

### 4.4 第四步：集成到Python脚本

```python
import subprocess
import json

class FeishuCLI:
    def __init__(self):
        self.user_id = "ou_94dc61d5ff569d54a47c10f3fbfed8a9"
    
    def send_message(self, text):
        result = subprocess.run([
            'lark-cli', 'im', '+messages-send',
            '--user-id', self.user_id,
            '--text', text
        ], capture_output=True, text=True)
        return json.loads(result.stdout)
    
    def create_doc(self, title, markdown_file):
        result = subprocess.run([
            'lark-cli', 'docs', '+create',
            '--title', title,
            '--markdown', f'@{markdown_file}'
        ], capture_output=True, text=True)
        return json.loads(result.stdout)

# 使用示例
feishu = FeishuCLI()
feishu.send_message("评估系统已启动！")
feishu.create_doc("评估报告", "./report.md")
```

---

## 五、常用命令速查表

### 基础命令

| 操作 | 命令 |
|------|------|
| 查看帮助 | `lark-cli --help` |
| 查看授权状态 | `lark-cli auth status` |
| 查看版本 | `lark-cli version` |

### 文档命令

| 操作 | 命令 |
|------|------|
| 创建文档 | `lark-cli docs +create --title "标题" --markdown "内容"` |
| 获取文档 | `lark-cli docs +fetch --doc-id <ID>` |
| 搜索文档 | `lark-cli docs +search --query "关键词"` |
| 导出文档 | `lark-cli docs +export --doc-id <ID> --type pdf` |

### 消息命令

| 操作 | 命令 |
|------|------|
| 发送消息 | `lark-cli im +messages-send --user-id <ID> --text "内容"` |
| 查看聊天列表 | `lark-cli im +chat-list` |
| 查看消息 | `lark-cli im +chat-messages-list --chat-id <ID>` |

### 日历命令

| 操作 | 命令 |
|------|------|
| 查看日程 | `lark-cli calendar +agenda` |
| 创建会议 | `lark-cli calendar +event-create --title "会议"` |
| 查询忙闲 | `lark-cli calendar +freebusy --users <用户ID>` |

### 任务命令

| 操作 | 命令 |
|------|------|
| 获取我的任务 | `lark-cli task +get-my-tasks` |
| 创建任务 | `lark-cli task +task-create --title "任务"` |
| 更新任务 | `lark-cli task +task-update --task-id <ID> --completed true` |

### 多维表格命令

| 操作 | 命令 |
|------|------|
| 创建记录 | `lark-cli base +record-create --table-id <ID> --data '{}'` |
| 读取记录 | `lark-cli base +record-read --table-id <ID> --record-id <记录ID>` |
| 更新记录 | `lark-cli base +record-update --table-id <ID> --record-id <记录ID> --data '{}'` |

---

## 六、高级技巧

### 6.1 使用管道和过滤器

```bash
# 搜索文档并只显示文档ID
lark-cli docs +search --query "评估" | jq '.data.docs[].doc_id'

# 筛选评分大于8的记录
lark-cli base +record-mget --table-id <ID> --record-ids <列表> | jq '.data.records[] | select(.评分 > 8)'
```

### 6.2 批量操作

```bash
# 批量发送消息给多个用户
for user_id in ou_xxx1 ou_xxx2 ou_xxx3; do
  lark-cli im +messages-send --user-id $user_id --text "评估完成通知"
done
```

### 6.3 定时任务设置（Windows任务计划程序）

创建批处理文件 `send_report.bat`：
```batch
@echo off
cd C:\Your\Project\Directory
python generate_report.py
lark-cli im +messages-send --user-id ou_xxx --text "日报已生成"
```

然后在任务计划程序中设置定时执行。

---

## 七、学习资源

### 7.1 官方文档
- 飞书CLI官方文档：https://open.feishu.cn/document/server-docs/cli/overview
- API文档：https://open.feishu.cn/document/server-docs/docs/overview

### 7.2 命令帮助
- 查看所有模块：`lark-cli --help`
- 查看模块帮助：`lark-cli <模块> --help`
- 查看命令帮助：`lark-cli <模块> +<命令> --help`

### 7.3 获取帮助
- 使用 `--help` 或 `-h` 参数查看命令帮助
- 使用 `--dry-run` 测试命令（不实际执行）

---

## 八、常见问题

### Q1: 授权过期怎么办？
```bash
# 重新进行授权
lark-cli auth login
```

### Q2: 命令执行失败怎么排查？
```bash
# 使用 --dry-run 测试
lark-cli <命令> --dry-run

# 查看详细错误信息
lark-cli <命令> -vvv
```

### Q3: 如何查看所有已授权的权限？
```bash
lark-cli auth status
```

---

## 九、下一步行动建议

### 立即开始（今天）
1. ✅ 尝试创建一篇文档
2. ✅ 发送一条测试消息
3. ✅ 将你的评估结果导出为飞书文档

### 本周计划
1. 📋 将文档管理集成到评估系统中
2. 📋 设置自动消息通知
3. 📋 创建评估报告模板

### 长期规划
1. 📊 建立评估数据多维表格
2. 📅 规划评估会议和日程
3. 📚 构建评估知识库

---

**开始你的飞书CLI之旅吧！🚀**

有任何问题，随时使用 `lark-cli --help` 或 `lark-cli <模块> +<命令> --help` 查看帮助。

*文档创建时间：2026年5月*
*最后更新时间：2026年5月13日*
