# 终极推特爬虫脚本 v2.0

这是一个功能强大的推特爬虫工具，整合了 Bird CLI 数据收集和 Playwright 截图技术，支持移动端和桌面端双模式截图。

## 功能特点

1. **关键词搜索** - 使用 Bird CLI 搜索包含特定关键词的推文
2. **媒体下载** - 自动下载推文中的所有图片和视频
3. **双模式截图** - 支持移动端和桌面端两种截图模式，可单独或同时使用
4. **智能筛选** - 可根据点赞数、转发数等条件筛选推文
5. **隐身技术** - 使用 playwright-stealth 绕过推特检测机制
6. **结构化存储** - 每个推文独立文件夹，包含完整元数据和媒体文件

## 安装步骤

### 1. 安装 Python 依赖
```bash
uv sync
```

### 2. 安装 Playwright 浏览器
```bash
playwright install chromium
```

### 3. 安装 Bird CLI（外部工具）
```bash
# 使用 npm
npm install -g bird-cli

# 或使用 pnpm
pnpm add -g bird
```

### 4. 配置 Bird CLI 登录
```bash
bird login
```

## 使用方法

### 基本运行
```bash
uv run ultimate_twitter_scraper_v2.py
```

### 输出目录结构
```
twitter_posts/                    # 推文数据根目录
├── <tweet_id_1>/                 # 单个推文文件夹
│   ├── tweet.json               # 推文元数据（文本、作者、统计等）
│   └── media/                   # 下载的媒体文件
│       ├── media_1.jpg
│       └── media_2.mp4
├── <tweet_id_2>/
│   └── ...
└── summary_YYYYMMDD_HHMMSS.json  # 处理摘要

screenshots_mobile/              # 移动端截图（如启用）
├── tweet_<id>_YYYYMMDD_HHMMSS.png
└── ...

screenshots_desktop/             # 桌面端截图（如启用）
├── tweet_<id>_YYYYMMDD_HHMMSS.png
└── ...
```

## 配置参数详解

### 搜索配置
| 参数 | 默认值 | 说明 |
|------|--------|------|
| `KEYWORDS` | `["男娘", "femboy", "sissy", "伪娘", "cd", "mtf", "ladyboy"]` | 搜索关键词列表 |
| `TWEETS_PER_KEYWORD` | `20` | 每个关键词搜索的推文数量 |
| `MAX_TWEETS_TO_PROCESS` | `10` | 最多处理的推文数量（避免过多） |

### 筛选条件配置
| 参数 | 默认值 | 说明 |
|------|--------|------|
| `FILTER_CONDITIONS` | `{"likes": 200}` | 推文筛选条件字典<br>`{"字段名": 最小阈值}`<br>设置为0或负数表示不筛选 |

**支持的字段**：
- `likes` - 点赞数
- `retweetCount` - 转发数
- `replyCount` - 回复数
- `quoteCount` - 引用数

**示例配置**：
```python
# 要求点赞数≥200，转发数≥10
FILTER_CONDITIONS = {
    "likes": 200,
    "retweetCount": 10,
}
```

### 截图模式配置
| 参数 | 默认值 | 说明 |
|------|--------|------|
| `SCREENSHOT_MODE` | `"both"` | 截图模式：<br>`"none"` - 不截图<br>`"mobile"` - 仅移动端<br>`"desktop"` - 仅桌面端<br>`"both"` - 两者都截取 |
| `HIGH_RESOLUTION` | `True` | 是否启用高分辨率模式（2K截图） |
| `HIGH_RES_VIEWPORT` | `{"width": 2560, "height": 1440}` | 高分辨率视口尺寸 |
| `SCREENSHOT_QUALITY_MOBILE` | `95` | 移动端截图质量（1-100，仅对JPEG有效） |
| `SCREENSHOT_QUALITY_DESKTOP` | `95` | 桌面端截图质量（1-100，仅对JPEG有效） |

### Playwright 配置
| 参数 | 默认值 | 说明 |
|------|--------|------|
| `PLAYWRIGHT_TIMEOUT` | `60000` | 页面加载超时时间（毫秒） |
| `SCREENSHOT_DELAY` | `3` | 截图前等待时间（秒） |
| `SCREENSHOT_WIDTH` | `800` | 备用截图宽度（像素） |
| `SCREENSHOT_HEIGHT` | `1200` | 备用截图高度（像素） |

### 路径配置
| 参数 | 默认值 | 说明 |
|------|--------|------|
| `BIRD_PATH` | `/home/zizimiku/.local/share/pnpm/bird` | Bird CLI 可执行文件路径 |
| `USER_DATA_DIR` | `/home/zizimiku/.config/chromium` | 浏览器用户数据目录 |
| `EXECUTABLE_PATH` | `/usr/sbin/chromium` | Chromium 可执行文件路径 |
| `POSTS_ROOT` | `"twitter_posts"` | 推文数据根目录 |
| `SCREENSHOTS_MOBILE` | `"screenshots_mobile"` | 移动端截图目录 |
| `SCREENSHOTS_DESKTOP` | `"screenshots_desktop"` | 桌面端截图目录 |

## 配置方式

### 1. 直接编辑脚本
修改 `ultimate_twitter_scraper_v2.py` 文件中的配置变量：

```python
# 示例：修改关键词和筛选条件
KEYWORDS = ["python", "programming", "coding"]
FILTER_CONDITIONS = {"likes": 100, "retweetCount": 5}

# 示例：仅使用桌面端截图
SCREENSHOT_MODE = "desktop"
```

### 2. 使用配置文件（建议）
创建一个配置文件 `config.py`：

```python
# config.py
KEYWORDS = ["python", "AI", "machine learning"]
FILTER_CONDITIONS = {"likes": 50}
SCREENSHOT_MODE = "both"
```

然后在主脚本中导入：
```python
# ultimate_twitter_scraper_v2.py 顶部添加
try:
    from config import *
except ImportError:
    pass  # 使用默认配置
```

## 常见问题

### Q1: Bird CLI 登录失败
```
❌ Bird CLI 未登录
```
**解决方案**：
1. 确保已安装 Bird CLI：`bird --version`
2. 执行登录：`bird login`
3. 按照提示完成认证

### Q2: 截图失败或空白
```
❌ 截图失败: Page.screenshot: options.quality is unsupported...
```
**原因**：PNG格式不支持quality参数（仅JPEG支持）
**解决方案**：脚本已自动处理，可忽略此警告

### Q3: 推文数量不足
```
没有找到匹配关键词的推文
```
**解决方案**：
1. 检查网络连接
2. 扩展关键词列表
3. 增加 `TWEETS_PER_KEYWORD` 值
4. 降低 `FILTER_CONDITIONS` 中的阈值

### Q4: 浏览器无法启动
```
playwright._impl._errors.Error: Executable doesn't exist...
```
**解决方案**：
1. 确保已安装 Playwright：`playwright install chromium`
2. 检查 `EXECUTABLE_PATH` 配置是否正确

## 高级用法

### 批量处理
创建批处理脚本 `batch_run.sh`：
```bash
#!/bin/bash
# 修改配置并运行
sed -i "s/SCREENSHOT_MODE = \".*\"/SCREENSHOT_MODE = \"mobile\"/" ultimate_twitter_scraper_v2.py
uv run ultimate_twitter_scraper_v2.py

sed -i "s/SCREENSHOT_MODE = \".*\"/SCREENSHOT_MODE = \"desktop\"/" ultimate_twitter_scraper_v2.py
uv run ultimate_twitter_scraper_v2.py
```

### 定时任务
使用 crontab 定时运行：
```bash
# 每天凌晨2点运行
0 2 * * * cd /path/to/twitter_sraper && uv run ultimate_twitter_scraper_v2.py >> logs/cron.log 2>&1
```

## 注意事项

1. **遵守服务条款**：请遵守 Twitter 的使用条款，合理使用本工具
2. **频率限制**：避免过于频繁的请求，以免触发限制
3. **存储空间**：媒体文件和截图可能占用大量磁盘空间
4. **隐私保护**：下载的内容可能包含敏感信息，请妥善处理
5. **配置备份**：修改配置前建议备份原文件

## 更新日志

### v2.0 (2026-02-15)
- 新增双模式截图功能（移动端/桌面端）
- 添加通用筛选条件配置
- 改进错误处理和日志输出
- 优化文件夹结构和数据存储

### v1.0 (初始版本)
- 基础 Bird CLI 集成
- 媒体下载功能
- 单模式截图
- 基本数据处理

---

**作者**：自动化工具
**许可证**：仅供学习和研究使用
**警告**：请遵守相关法律法规和服务条款