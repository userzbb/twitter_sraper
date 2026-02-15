#!/usr/bin/env python3
"""
终极推特爬虫脚本 v2.0
整合 Bird CLI、Playwright 和 playwright-stealth 技术

功能：
1. 使用 Bird CLI 搜索包含关键词的推文
2. 为每个推文创建独立文件夹，保存推文数据
3. 下载推文中的所有媒体资源（图片、视频）
4. 使用 Playwright + Stealth 技术截图推文页面
5. 保存截图到根目录的截图文件夹
"""

import asyncio
import json
import os
import sys
import subprocess
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import time

from playwright.async_api import async_playwright
from playwright_stealth import Stealth

# 配置
KEYWORDS = ["男娘", "femboy", "sissy", "伪娘", "mtf", "ladyboy"]
BIRD_PATH = "/home/zizimiku/.local/share/pnpm/bird"
USER_DATA_DIR = "/home/zizimiku/.config/chromium"
EXECUTABLE_PATH = "/usr/sbin/chromium"

# 输出目录
POSTS_ROOT = "twitter_posts"  # 每个推文的独立文件夹
SCREENSHOTS_MOBILE = "screenshots_mobile"  # 手机端截图文件夹
SCREENSHOTS_DESKTOP = "screenshots_desktop"  # 桌面端截图文件夹

# Bird CLI 配置
TWEETS_PER_KEYWORD = 50  # 每个关键词搜索数量
MAX_TWEETS_TO_PROCESS = 50  # 最多处理的推文数量（避免过多）

# 筛选条件配置
FILTER_CONDITIONS = {
    "likes": 300,  # 最小点赞数，设置为0表示不筛选（测试用）
    # "retweetCount": 10,  # 最小转发数
    # "replyCount": 5,     # 最小回复数
    # "quoteCount": 2,     # 最小引用数
}

# Playwright 配置
PLAYWRIGHT_TIMEOUT = 60000  # 毫秒
SCREENSHOT_DELAY = 3  # 截图前等待秒数
SCREENSHOT_WIDTH = 800  # 截图固定宽度（备用）
SCREENSHOT_HEIGHT = 1200  # 截图固定高度（备用）
# 截图模式配置
SCREENSHOT_MODE = "desktop"  # 可选值: "none", "mobile", "desktop", "both"（测试用）
HIGH_RESOLUTION = True  # 是否使用高分辨率模式
HIGH_RES_VIEWPORT = {"width": 2560, "height": 1440}  # 2K分辨率视口
# 截图质量配置
SCREENSHOT_QUALITY_MOBILE = 95  # 移动端截图质量（1-100）
SCREENSHOT_QUALITY_DESKTOP = 95  # 桌面端截图质量（1-100）


def check_bird_installed() -> bool:
    """检查 bird CLI 是否安装"""
    try:
        result = subprocess.run(
            [BIRD_PATH, "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        print(f"✅ Bird CLI 版本: {result.stdout.strip()}")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Bird CLI 未找到或不可用")
        print(f"请确保 bird 已安装，当前路径: {BIRD_PATH}")
        return False


def check_bird_login() -> Tuple[bool, str]:
    """检查 bird CLI 登录状态"""
    try:
        result = subprocess.run(
            [BIRD_PATH, "whoami", "--plain"],
            capture_output=True,
            text=True,
            check=True
        )
        username = result.stdout.strip()
        if username:
            print(f"✅ Bird CLI 登录用户: {username}")
            return True, username
        else:
            print("❌ Bird CLI 未登录")
            return False, ""
    except subprocess.CalledProcessError as e:
        print(f"❌ Bird CLI 登录检查失败: {e}")
        return False, ""


def run_bird_search(query: str, count: int = TWEETS_PER_KEYWORD) -> List[Dict[str, Any]]:
    """使用 bird CLI 搜索推文"""
    cmd = [
        BIRD_PATH,
        "search",
        "--json",
        "--count",
        str(count),
        query
    ]

    try:
        print(f"执行 bird 搜索: {' '.join(cmd)}")
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        tweets = json.loads(result.stdout)
        print(f"找到 {len(tweets)} 条推文")
        return tweets
    except subprocess.CalledProcessError as e:
        print(f"bird 搜索失败: {e}")
        print(f"错误输出: {e.stderr}")
        return []
    except json.JSONDecodeError as e:
        print(f"解析 JSON 失败: {e}")
        return []


def run_bird_home_timeline(count: int = TWEETS_PER_KEYWORD) -> List[Dict[str, Any]]:
    """使用 bird CLI 获取主页时间线推文"""
    cmd = [
        BIRD_PATH,
        "home",
        "--json",
        "--count",
        str(count)
    ]

    try:
        print(f"执行 bird home: {' '.join(cmd)}")
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        tweets = json.loads(result.stdout)
        print(f"找到 {len(tweets)} 条主页推文")
        return tweets
    except subprocess.CalledProcessError as e:
        print(f"bird home 失败: {e}")
        print(f"错误输出: {e.stderr}")
        return []
    except json.JSONDecodeError as e:
        print(f"解析 JSON 失败: {e}")
        return []


def run_bird_read(tweet_id: str) -> Dict[str, Any]:
    """使用 bird CLI 获取完整推文数据"""
    cmd = [
        BIRD_PATH,
        "read",
        "--json-full",
        tweet_id
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        return json.loads(result.stdout)
    except Exception as e:
        print(f"读取推文失败: {e}")
        return {}


def parse_like_count(tweet: Dict[str, Any]) -> int:
    """解析点赞数"""
    try:
        return tweet.get("likeCount", 0)
    except (KeyError, TypeError):
        return 0


def matches_keywords(text: str, keywords: List[str]) -> List[str]:
    """检查文本是否匹配关键词"""
    text_lower = text.lower()
    matched = []
    for kw in keywords:
        if kw.lower() in text_lower:
            matched.append(kw)
    return matched


def download_media(media_item: Dict[str, Any], save_path: str) -> bool:
    """下载单个媒体文件"""
    try:
        # 根据媒体类型选择URL字段
        media_type = media_item.get("type", "").lower()

        # 视频类型优先使用videoUrl，图片类型使用url或previewUrl
        if media_type == "video" or media_type == "animated_gif":
            media_url = media_item.get("videoUrl") or media_item.get("url") or media_item.get("previewUrl") or media_item.get("mediaUrl")
        else:
            media_url = media_item.get("url") or media_item.get("previewUrl") or media_item.get("mediaUrl") or media_item.get("videoUrl")

        if not media_url:
            print(f"媒体项没有可用的URL: {media_item}")
            return False

        print(f"下载媒体 ({media_type}): {media_url}")

        # 添加User-Agent避免被拒绝
        headers = {
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.7632.75 Safari/537.36'
        }

        req = urllib.request.Request(media_url, headers=headers)
        with urllib.request.urlopen(req) as response:
            data = response.read()
            with open(save_path, 'wb') as f:
                f.write(data)

        print(f"保存到: {save_path}")
        return True
    except urllib.error.HTTPError as e:
        print(f"HTTP错误下载媒体: {e.code} {e.reason}")
        return False
    except urllib.error.URLError as e:
        print(f"URL错误下载媒体: {e.reason}")
        return False
    except Exception as e:
        print(f"下载媒体失败: {e}")
        return False


def save_tweet_data(tweet_data: Dict[str, Any], tweet_folder: Path) -> bool:
    """保存推文数据到JSON文件"""
    try:
        tweet_json_path = tweet_folder / "tweet.json"
        with open(tweet_json_path, 'w', encoding='utf-8') as f:
            json.dump(tweet_data, f, ensure_ascii=False, indent=2)
        print(f"推文数据已保存: {tweet_json_path}")
        return True
    except Exception as e:
        print(f"保存推文数据失败: {e}")
        return False


def extract_extension_from_url(url: str) -> Optional[str]:
    """从URL中提取文件扩展名"""
    if not url:
        return None

    # 移除查询参数和片段
    url_path = url.split('?')[0].split('#')[0]

    # 检查路径中的扩展名
    basename = os.path.basename(url_path)

    # 提取扩展名（最后一个点之后的部分）
    if '.' in basename:
        ext = '.' + basename.split('.')[-1].lower()
        # 验证扩展名（支持常见媒体格式）
        valid_extensions = {
            # 图片格式
            '.jpg': '.jpg', '.jpeg': '.jpg', '.png': '.png', '.gif': '.gif',
            '.webp': '.webp', '.bmp': '.bmp', '.tiff': '.tiff', '.tif': '.tiff',
            '.svg': '.svg', '.ico': '.ico',
            # 视频格式
            '.mp4': '.mp4', '.mov': '.mov', '.webm': '.webm', '.avi': '.avi',
            '.mkv': '.mkv', '.flv': '.flv', '.wmv': '.wmv', '.m4v': '.m4v',
            '.3gp': '.3gp',
            # 音频格式
            '.mp3': '.mp3', '.wav': '.wav', '.ogg': '.ogg', '.m4a': '.m4a',
            '.aac': '.aac', '.flac': '.flac',
        }

        if ext in valid_extensions:
            # 返回标准化的扩展名
            return valid_extensions[ext]

    return None


def download_tweet_media(tweet_data: Dict[str, Any], tweet_folder: Path) -> Tuple[int, int]:
    """下载推文的所有媒体文件"""
    media_folder = tweet_folder / "media"
    media_folder.mkdir(exist_ok=True)

    media_list = tweet_data.get("media", [])
    if not media_list:
        print("推文没有媒体文件")
        return 0, 0

    print(f"推文包含 {len(media_list)} 个媒体文件")

    downloaded_count = 0
    total_count = len(media_list)

    for i, media_item in enumerate(media_list):
        try:
            # 确定文件扩展名
            media_type = media_item.get("type", "").lower()

            # 获取可能的URL列表（按优先级）
            possible_urls = []
            if media_type == "video" or media_type == "animated_gif":
                # 视频类型优先使用videoUrl
                possible_urls.append(media_item.get("videoUrl"))
            possible_urls.append(media_item.get("url"))
            possible_urls.append(media_item.get("previewUrl"))
            possible_urls.append(media_item.get("mediaUrl"))

            # 从URL中提取扩展名
            ext = None
            for url in possible_urls:
                if not url:
                    continue

                ext = extract_extension_from_url(url)
                if ext:
                    break

            # 如果无法从URL确定扩展名，根据媒体类型使用默认值
            if not ext:
                if media_type == "photo":
                    ext = ".jpg"
                elif media_type == "video":
                    ext = ".mp4"  # 视频默认使用mp4
                elif media_type == "animated_gif":
                    ext = ".gif"
                else:
                    ext = ".jpg"  # 其他情况默认jpg

            # 调试信息：显示媒体类型和最终扩展名
            debug_urls = [url for url in possible_urls if url]
            print(f"  媒体 {i+1}: 类型={media_type}, 扩展名={ext}, URL数量={len(debug_urls)}")

            # 生成文件名
            filename = f"media_{i+1}{ext}"
            save_path = media_folder / filename

            if download_media(media_item, str(save_path)):
                downloaded_count += 1
                # 在媒体项中保存本地路径
                media_item["local_path"] = str(save_path.relative_to(tweet_folder))
            else:
                print(f"下载媒体 {i+1} 失败")

        except Exception as e:
            print(f"处理媒体 {i+1} 时出错: {e}")

    print(f"成功下载 {downloaded_count}/{total_count} 个媒体文件")
    return downloaded_count, total_count


def check_tweet_filters(tweet_data: Dict[str, Any], filters: Dict[str, int]) -> Tuple[bool, str]:
    """检查推文是否满足筛选条件

    Args:
        tweet_data: 推文数据字典
        filters: 筛选条件字典，格式为 {字段名: 最小阈值}

    Returns:
        Tuple[bool, str]: (是否通过, 失败原因)
    """
    if not filters:
        return True, ""

    for field, min_value in filters.items():
        if min_value <= 0:  # 0或负数表示不筛选
            continue

        actual_value = tweet_data.get(field, 0)
        if actual_value < min_value:
            return False, f"{field}不足{min_value} (当前: {actual_value})"

    return True, ""


def process_tweet_with_bird(tweet_id: str, keywords: List[str]) -> Optional[Dict[str, Any]]:
    """使用 Bird CLI 处理单个推文"""
    print(f"\n处理推文: {tweet_id}")

    # 获取完整推文数据
    tweet_data = run_bird_read(tweet_id)
    if not tweet_data:
        print(f"无法获取推文 {tweet_id} 的完整数据")
        return None

    # 提取文本
    text = tweet_data.get("text", "")
    if not text:
        print(f"推文 {tweet_id} 没有文本内容")
        return None

    # 检查关键词匹配
    matched_keywords = matches_keywords(text, keywords)
    if not matched_keywords:
        print(f"推文 {tweet_id} 不匹配任何关键词")
        return None

    # 提取基本信息
    likes = parse_like_count(tweet_data)
    author = tweet_data.get("author", {})

    # 构建标准化数据结构
    processed_data = {
        "id": tweet_id,
        "text": text,
        "keywords": matched_keywords,
        "likes": likes,
        "url": f"https://twitter.com/i/status/{tweet_id}",
        "author": {
            "username": author.get("username", ""),
            "name": author.get("name", ""),
            "id": author.get("id", "")
        },
        "createdAt": tweet_data.get("createdAt", ""),
        "retweetCount": tweet_data.get("retweetCount", 0),
        "replyCount": tweet_data.get("replyCount", 0),
        "quoteCount": tweet_data.get("quoteCount", 0),
        "media": tweet_data.get("media", []),
        "source": "bird_cli",
        "processed_at": datetime.now().isoformat()
    }

    print(f"✅ 推文匹配关键词: {matched_keywords}")
    print(f"   点赞: {likes}, 作者: @{processed_data['author']['username']}")
    print(f"   内容: {text[:100]}...")

    # 检查筛选条件
    passed, fail_reason = check_tweet_filters(processed_data, FILTER_CONDITIONS)
    if not passed:
        print(f"❌ 不满足筛选条件: {fail_reason}")
        return None

    return processed_data


async def setup_playwright_with_stealth(mode: str = "mobile") -> Tuple[Any, Any, Any]:
    """设置 Playwright 和 Stealth 技术
    mode: "mobile" 或 "desktop"
    """
    print(f"正在启动 Playwright 浏览器（使用 Stealth 技术，{mode}模式）...")

    playwright_instance = await async_playwright().start()

    # 根据模式选择配置
    if mode == "mobile":
        print("使用手机模式...")
        base_viewport = {"width": 390, "height": 844}  # 手机尺寸
        user_agent = "Mozilla/5.0 (Linux; Android 14; SM-S901B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.7632.75 Mobile Safari/537.36"
        platform = "Android"
    else:
        print("使用桌面模式...")
        base_viewport = {"width": 1600, "height": 900}  # 16:9 桌面分辨率
        user_agent = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.7632.75 Safari/537.36"
        platform = "Linux x86_64"

    # 应用高分辨率设置
    if HIGH_RESOLUTION:
        print(f"使用高分辨率模式: {HIGH_RES_VIEWPORT['width']}x{HIGH_RES_VIEWPORT['height']}")
        viewport = HIGH_RES_VIEWPORT
        # 保持User-Agent不变，但使用高分辨率视口
    else:
        viewport = base_viewport

    # 启动持久化上下文
    context_kwargs = {
        "user_data_dir": USER_DATA_DIR,
        "headless": False,
        "executable_path": EXECUTABLE_PATH,
        "viewport": viewport,
        "user_agent": user_agent,
        "args": [
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-blink-features=AutomationControlled",
            "--disable-infobars",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-dev-shm-usage",
            "--disable-extensions",
            "--disable-popup-blocking",
            "--ignore-certificate-errors",
            "--ignore-ssl-errors",
            "--test-type=webdriver",
            "--new-window",
        ],
        "accept_downloads": True,
        "ignore_default_args": ["--enable-automation"],
    }

    # 高分辨率模式：设置设备缩放因子
    if HIGH_RESOLUTION:
        context_kwargs["device_scale_factor"] = 2.0
        print(f"设置设备缩放因子: 2.0")

    context = await playwright_instance.chromium.launch_persistent_context(**context_kwargs)

    # 获取页面
    pages = context.pages
    if pages:
        page = pages[0]
        print("使用现有浏览器页面...")
    else:
        page = await context.new_page()
        print("创建新浏览器页面...")

    # 应用 Stealth 技术
    print("应用 Stealth 技术...")
    stealth = Stealth(
        navigator_platform_override=platform,
        navigator_user_agent_override=user_agent,
        navigator_languages_override=("zh-CN", "zh"),
        navigator_vendor_override="Google Inc.",  # Android 和桌面 Chrome 都是 Google
        chrome_runtime=True,
        sec_ch_ua=True,
    )
    await stealth.apply_stealth_async(page)

    return playwright_instance, context, page


async def screenshot_tweet(page, tweet_data: Dict[str, Any], screenshots_root: Path, mode: str = "mobile") -> Optional[Path]:
    """截图推文页面（仅截取帖子内容）
    mode: "mobile" 或 "desktop"
    """
    tweet_url = tweet_data["url"]
    tweet_id = tweet_data["id"]

    print(f"截图推文: {tweet_url}")

    try:
        # 导航到推文页面
        print(f"导航到推文页面...")
        await page.goto(tweet_url, wait_until="domcontentloaded", timeout=PLAYWRIGHT_TIMEOUT)

        # 等待页面加载
        print(f"等待页面加载 ({SCREENSHOT_DELAY}秒)...")
        await asyncio.sleep(SCREENSHOT_DELAY)

        # 检查是否有验证码或拦截
        try:
            challenge = await page.query_selector('input[name="challenge"]')
            captcha = await page.query_selector('img[alt*="captcha"], img[alt*="验证"]')
            if challenge or captcha:
                print("⚠️  检测到验证码，截图可能不完整")
        except:
            pass

        # 等待并定位推文元素
        print("定位推文元素...")
        try:
            # 尝试多个可能的推文选择器
            selectors = [
                'article[data-testid="tweet"]',
                'div[data-testid="tweet"]',
                'div[role="article"]',
                'article'
            ]

            tweet_element = None
            for selector in selectors:
                tweet_element = await page.query_selector(selector)
                if tweet_element:
                    print(f"使用选择器: {selector}")
                    break

            if not tweet_element:
                print("⚠️  未找到推文元素，尝试截取可见区域")
                viewport_size = page.viewport_size
                if viewport_size:
                    if mode == "mobile":
                        # 手机模式：截取整个可见区域
                        clip = {
                            'x': 0,
                            'y': 0,
                            'width': viewport_size['width'],
                            'height': viewport_size['height']
                        }
                    else:
                        # 桌面模式：截取整个可见区域
                        clip = {
                            'x': 0,
                            'y': 0,
                            'width': viewport_size['width'],
                            'height': viewport_size['height']
                        }
                else:
                    clip = None
            else:
                # 确保推文元素完全可见，以便加载所有内容（包括点赞数）
                try:
                    print("确保推文元素完全可见...")
                    await tweet_element.scroll_into_view_if_needed()
                    # 等待动态内容加载（点赞数等）
                    await asyncio.sleep(1)
                except Exception as scroll_e:
                    print(f"滚动元素时出错: {scroll_e}")

                # 获取推文元素的边界框
                bounding_box = await tweet_element.bounding_box()
                if bounding_box:
                    if mode == "mobile":
                        # 手机模式：截取推文元素的完整内容，加上边距
                        margin = 10
                        clip = {
                            'x': max(0, bounding_box['x'] - margin),
                            'y': max(0, bounding_box['y'] - margin),
                            'width': bounding_box['width'] + (2 * margin),
                            'height': bounding_box['height'] + (2 * margin)
                        }
                        print(f"手机模式：推文元素尺寸: {bounding_box['width']}x{bounding_box['height']}, 截图尺寸: {clip['width']}x{clip['height']}")
                    else:
                        # 桌面模式：截取推文元素完整内容，加上边距
                        margin = 20  # 桌面模式边距稍大
                        max_width = 1000  # 最大宽度限制，避免截图过宽

                        # 计算裁剪区域
                        clip_x = max(0, bounding_box['x'] - margin)
                        clip_y = max(0, bounding_box['y'] - margin)

                        # 计算宽度和高度
                        clip_width = bounding_box['width'] + (2 * margin)
                        clip_height = bounding_box['height'] + (2 * margin)

                        # 限制最大宽度
                        if clip_width > max_width:
                            # 如果推文元素过宽，以元素为中心截取max_width宽度
                            center_x = bounding_box['x'] + (bounding_box['width'] / 2)
                            clip_x = max(0, center_x - (max_width / 2))
                            clip_width = max_width

                        # 确保不超出视口边界
                        viewport_size = page.viewport_size
                        if viewport_size:
                            clip_x = min(clip_x, viewport_size['width'] - clip_width)
                            clip_y = min(clip_y, viewport_size['height'] - clip_height)

                        clip_x = max(0, clip_x)
                        clip_y = max(0, clip_y)

                        clip = {
                            'x': clip_x,
                            'y': clip_y,
                            'width': clip_width,
                            'height': clip_height
                        }
                        print(f"桌面模式：推文元素尺寸: {bounding_box['width']}x{bounding_box['height']}, 截图尺寸: {clip_width}x{clip_height}")
                else:
                    clip = None
        except Exception as e:
            print(f"定位推文元素时出错: {e}")
            clip = None

        # 生成截图文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_filename = f"tweet_{tweet_id}_{timestamp}.png"
        screenshot_path = screenshots_root / screenshot_filename

        # 截图
        print(f"保存截图: {screenshot_path}")

        # 截图选项
        screenshot_options = {
            "path": str(screenshot_path),
            "type": "png",
            "animations": "disabled",  # 禁用动画，确保截图稳定
            "omit_background": False,   # 不隐藏默认背景
        }

        # 添加裁剪区域（如果有）
        if clip:
            screenshot_options["clip"] = clip

        # 添加质量参数（仅对JPEG有效）
        quality = SCREENSHOT_QUALITY_MOBILE if mode == "mobile" else SCREENSHOT_QUALITY_DESKTOP
        if quality and screenshot_options.get("type") == "jpeg":
            screenshot_options["quality"] = quality

        await page.screenshot(**screenshot_options)

        # 在推文数据中添加截图路径
        if mode == "mobile":
            tweet_data["screenshot_path_mobile"] = str(screenshot_path)
        else:
            tweet_data["screenshot_path_desktop"] = str(screenshot_path)
        # 向后兼容：保留原有字段
        tweet_data["screenshot_path"] = str(screenshot_path)

        print(f"✅ 截图成功: {screenshot_filename}")
        return screenshot_path

    except Exception as e:
        print(f"❌ 截图失败: {e}")
        return None


async def main():
    """主函数"""
    print("=" * 60)
    print("终极推特爬虫脚本 v2.0")
    print("=" * 60)
    print(f"关键词: {', '.join(KEYWORDS)}")
    print(f"推文文件夹: {POSTS_ROOT}")
    print(f"截图模式: {SCREENSHOT_MODE}")
    if SCREENSHOT_MODE == "none":
        print("截图: 禁用")
    elif SCREENSHOT_MODE == "mobile":
        print(f"截图文件夹: {SCREENSHOTS_MOBILE} (手机模式)")
    elif SCREENSHOT_MODE == "desktop":
        print(f"截图文件夹: {SCREENSHOTS_DESKTOP} (桌面模式)")
    elif SCREENSHOT_MODE == "both":
        print(f"截图文件夹: {SCREENSHOTS_MOBILE} (手机模式) 和 {SCREENSHOTS_DESKTOP} (桌面模式)")
    print()

    # 检查 Bird CLI
    if not check_bird_installed():
        return 1

    logged_in, username = check_bird_login()
    if not logged_in:
        print("请先配置 bird CLI 登录")
        return 1

    # 创建输出目录
    posts_root = Path(POSTS_ROOT)

    posts_root.mkdir(exist_ok=True)

    # 根据截图模式创建文件夹
    screenshot_roots = {}
    if SCREENSHOT_MODE in ["mobile", "both"]:
        mobile_root = Path(SCREENSHOTS_MOBILE)
        mobile_root.mkdir(exist_ok=True)
        screenshot_roots["mobile"] = mobile_root
        print(f"  - {mobile_root.absolute()} (手机模式)")

    if SCREENSHOT_MODE in ["desktop", "both"]:
        desktop_root = Path(SCREENSHOTS_DESKTOP)
        desktop_root.mkdir(exist_ok=True)
        screenshot_roots["desktop"] = desktop_root
        print(f"  - {desktop_root.absolute()} (桌面模式)")

    # 如果模式为none，不创建截图文件夹
    if SCREENSHOT_MODE == "none":
        print("  - 截图已禁用，不创建截图文件夹")

    print(f"输出目录已创建:")
    print(f"  - {posts_root.absolute()}")
    for mode, root in screenshot_roots.items():
        print(f"  - {root.absolute()} ({'手机模式' if mode == 'mobile' else '桌面模式'})")
    print()

    # 搜索所有关键词的推文
    all_tweet_ids = []
    seen_ids = set()

    # 从主页获取推文
    print("从主页获取推文...")
    tweets = run_bird_home_timeline(TWEETS_PER_KEYWORD * len(KEYWORDS))

    if not tweets:
        print("主页没有推文")
        return 0

    print(f"从主页找到 {len(tweets)} 条推文")

    # 提取推文ID并过滤关键词
    for tweet in tweets:
        tweet_id = tweet.get("id")
        if tweet_id and tweet_id not in seen_ids:
            # 检查文本是否匹配关键词
            text = tweet.get("text", "")
            if text and matches_keywords(text, KEYWORDS):
                seen_ids.add(tweet_id)
                all_tweet_ids.append(tweet_id)

    print(f"\n总共找到 {len(all_tweet_ids)} 条唯一匹配的推文")

    if not all_tweet_ids:
        print("没有找到匹配关键词的推文")
        return 0

    # 限制处理的推文数量
    if len(all_tweet_ids) > MAX_TWEETS_TO_PROCESS:
        print(f"限制处理前 {MAX_TWEETS_TO_PROCESS} 条推文")
        all_tweet_ids = all_tweet_ids[:MAX_TWEETS_TO_PROCESS]

    # 处理每个推文
    processed_tweets = []

    for i, tweet_id in enumerate(all_tweet_ids, 1):
        print(f"\n[{i}/{len(all_tweet_ids)}] ", end="")

        # 使用 Bird CLI 处理推文
        tweet_data = process_tweet_with_bird(tweet_id, KEYWORDS)
        if not tweet_data:
            continue

        # 创建推文文件夹
        tweet_folder = posts_root / tweet_id
        tweet_folder.mkdir(exist_ok=True)

        # 下载媒体文件
        media_downloaded, media_total = download_tweet_media(tweet_data, tweet_folder)
        tweet_data["media_downloaded"] = media_downloaded
        tweet_data["media_total"] = media_total

        # 保存推文数据
        if save_tweet_data(tweet_data, tweet_folder):
            processed_tweets.append(tweet_data)
            print(f"✅ 推文处理完成: {tweet_folder}")
        else:
            print(f"❌ 推文处理失败")

    print(f"\n成功处理 {len(processed_tweets)}/{len(all_tweet_ids)} 条推文")

    if not processed_tweets:
        print("没有成功处理的推文")
        return 0

    # 按点赞数排序
    processed_tweets.sort(key=lambda x: x.get("likes", 0), reverse=True)

    # 打印结果摘要
    print("\n" + "=" * 60)
    print("处理结果摘要:")
    print("=" * 60)

    for i, tweet in enumerate(processed_tweets[:5], 1):
        print(f"\n{i}. 点赞: {tweet['likes']}")
        print(f"   关键词: {', '.join(tweet['keywords'])}")
        print(f"   URL: {tweet['url']}")
        print(f"   作者: @{tweet['author']['username']}")
        print(f"   媒体: {tweet['media_downloaded']}/{tweet['media_total']} 个文件")
        print(f"   内容: {tweet['text'][:80]}...")

    # 使用 Playwright 截图
    print("\n" + "=" * 60)
    print("开始截图推文页面...")
    print("=" * 60)

    # 根据截图模式决定处理哪些模式
    if SCREENSHOT_MODE == "none":
        print("截图已禁用，跳过截图步骤")
        modes_to_process = []
    elif SCREENSHOT_MODE == "mobile":
        modes_to_process = ["mobile"]
    elif SCREENSHOT_MODE == "desktop":
        modes_to_process = ["desktop"]
    elif SCREENSHOT_MODE == "both":
        modes_to_process = ["mobile", "desktop"]
    else:
        print(f"错误: 无效的截图模式: {SCREENSHOT_MODE}")
        modes_to_process = []

    screenshot_count = 0
    failed_screenshots = []

    for mode in modes_to_process:
        print(f"\n--- 开始 {mode} 模式截图 ---")

        # 获取该模式的截图文件夹
        if mode not in screenshot_roots:
            print(f"错误: 未找到模式 {mode} 的截图文件夹，跳过")
            continue

        mode_screenshots_root = screenshot_roots[mode]

        # 设置 Playwright (使用对应模式)
        playwright_instance, context, page = await setup_playwright_with_stealth(mode)

        try:
            # 截图每个处理过的推文
            for i, tweet_data in enumerate(processed_tweets, 1):
                print(f"\n[{i}/{len(processed_tweets)}] {mode}模式截图推文...")

                screenshot_path = await screenshot_tweet(page, tweet_data, mode_screenshots_root, mode)
                if screenshot_path:
                    screenshot_count += 1

                    # 更新推文数据中的截图信息
                    tweet_folder = posts_root / tweet_data["id"]
                    tweet_json_path = tweet_folder / "tweet.json"

                    if tweet_json_path.exists():
                        with open(tweet_json_path, 'r', encoding='utf-8') as f:
                            existing_data = json.load(f)

                        # 设置模式特定的截图路径字段
                        if mode == "mobile":
                            existing_data["screenshot_path_mobile"] = tweet_data.get("screenshot_path_mobile", "")
                        else:
                            existing_data["screenshot_path_desktop"] = tweet_data.get("screenshot_path_desktop", "")
                        # 向后兼容：保留原有字段（使用最后截图的路径）
                        existing_data["screenshot_path"] = tweet_data.get("screenshot_path", "")

                        with open(tweet_json_path, 'w', encoding='utf-8') as f:
                            json.dump(existing_data, f, ensure_ascii=False, indent=2)
                else:
                    failed_screenshots.append(tweet_data["id"])

            print(f"\n{mode}模式截图完成")

        finally:
            await context.close()
            await playwright_instance.stop()
            print(f"已关闭{mode}模式浏览器")

    print(f"\n截图完成: {screenshot_count}/{len(processed_tweets) * len(modes_to_process)} 成功")
    if failed_screenshots:
        print(f"失败的推文ID: {failed_screenshots}")

    # 保存处理摘要
    summary = {
        "processed_at": datetime.now().isoformat(),
        "keywords": KEYWORDS,
        "total_tweets_found": len(all_tweet_ids),
        "tweets_processed": len(processed_tweets),
        "screenshots_taken": screenshot_count,
        "failed_screenshots": failed_screenshots,
        "tweets": [
            {
                "id": t["id"],
                "keywords": t["keywords"],
                "likes": t["likes"],
                "author": t["author"]["username"],
                "media_downloaded": t.get("media_downloaded", 0),
                "media_total": t.get("media_total", 0),
                "screenshot_taken": ("screenshot_path_mobile" in t) or ("screenshot_path_desktop" in t)
            }
            for t in processed_tweets
        ]
    }

    summary_path = posts_root / f"summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\n处理摘要已保存: {summary_path}")

    print("\n" + "=" * 60)
    print("完成!")
    print("=" * 60)
    print(f"推文数据: {posts_root.absolute()}")
    if SCREENSHOT_MODE != "none":
        for mode, root in screenshot_roots.items():
            mode_name = "手机模式" if mode == "mobile" else "桌面模式"
            print(f"截图文件 ({mode_name}): {root.absolute()}")
    else:
        print("截图文件: 未生成 (截图已禁用)")

    return 0


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n程序终止")
        sys.exit(0)
    except Exception as e:
        print(f"致命错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)