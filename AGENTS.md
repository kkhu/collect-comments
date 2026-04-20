# 网页评论爬虫Agent文档

## 项目概述

请创建一个项目，这个项目是一个智能评论爬虫Agent，用于自动爬取网页中的评论数据，支持多种网站格式，具备反爬虫对抗能力，并能智能解析评论内容。

## 功能特性

- **多网站支持**: 支持爬取各类网站的评论（新闻站点、电商平台、社交媒体等），先爬一下"https://www.youtube.com/watch?v=DmFdxaLgD70"这个地址的数据。
- **智能解析**: 自动识别和提取评论内容、作者、时间等信息
- **反爬虫对策**: 随机User-Agent、请求延迟、代理池支持
- **数据持久化**: 支持导出到JSON、CSV、数据库；优先通过json文件保存，先保存到db目录，以域名为子目录分类存储。
- **异常处理**: 完善的错误重试机制和日志记录 

## 核心模块

### 1. 爬虫核心模块 (spider_core.py)
- 负责HTTP请求和网页下载
- 实现请求头伪装和延迟控制
- 支持JavaScript渲染（Selenium/Playwright）

### 2. 评论解析模块 (comment_parser.py)
- 使用BeautifulSoup/Lxml进行HTML解析
- 动态识别评论容器和字段
- 支持CSS选择器和XPath配置
- 爬取的数据需要包括如下字段：网站、文章或视频等标题、文章或视频等的日期、评论时间、评论内容、评论人名字、有多少人对这条评论进行了点赞、评论ID(自动创建)、父评论ID。如果某些字段的数据获取不到则留空。

### 3. 数据存储模块 (data_storage.py)
- 支持多种存储格式
- 数据去重和清洗
- 数据库连接管理

### 4. 配置管理模块 (config.py)
- 目标网站配置
- 爬虫参数设置
- 数据字段映射

## 使用示例

```python
from agents.spider_agent import CommentSpiderAgent

# 初始化代理
agent = CommentSpiderAgent(
    url="https://example.com/article/123",
    wait_for_selector=".comment-item",
    timeout=30
)

# 爬取评论
comments = agent.scrape_comments(
    max_comments=1000,
    with_replies=True
)

# 保存数据
agent.export_to_csv("comments.csv")
```

## 技术栈

- **Python 3.8+**
- **依赖库**: requests, beautifulsoup4, lxml, selenium/playwright, pandas
- **数据库**: SQLite/MySQL（可选）

## 项目结构

```
collect-comments/
├── agents/
│   ├── __init__.py
│   ├── spider_agent.py          # 主爬虫Agent类
│   ├── spider_core.py           # 爬虫核心模块
│   ├── comment_parser.py        # 评论解析模块
│   └── data_storage.py          # 数据存储模块
├── config/
│   ├── sites_config.yaml        # 网站配置文件
│   └── settings.py              # 全局设置
├── utils/
│   ├── request_utils.py         # 请求工具函数
│   ├── parser_utils.py          # 解析工具函数
│   └── logger.py                # 日志工具
├── tests/
│   └── test_agent.py            # 单元测试
├── requirements.txt             # 依赖管理
├── main.py                      # 入口脚本
└── README.md                    # 项目说明
```

## 配置示例

```yaml
# sites_config.yaml
sites:
  example_news:
    url: "https://example.com"
    comment_selector: ".comment-item"
    fields:
      author: ".comment-author"
      content: ".comment-text"
      time: ".comment-time"
      likes: ".comment-likes"
    pagination:
      type: "scroll"  # scroll 或 page
      next_button: ".next-page"
```

## 开发指南

1. **环境安装**: `pip install -r requirements.txt`
2. **配置网站**: 编辑 `config/sites_config.yaml`
3. **运行爬虫**: `python main.py --url <target_url>`
4. **查看结果**: 输出文件在 `output/` 目录


## 注意事项

⚠️ **法律合规**: 
- 遵守网站robots.txt和服务条款
- 不应用于恶意用途
- 尊重网站带宽，设置合理延迟

## 许可证

MIT License
