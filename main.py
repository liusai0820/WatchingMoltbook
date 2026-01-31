#!/usr/bin/env python3
"""
WatchingMoltbook - Moltbook AI社区监控系统
主程序入口
"""
import os
import sys
import time
import logging
import schedule
from pathlib import Path
from dotenv import load_dotenv
import yaml

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from database import Database
from moltbook_client import MoltbookClient
from analyzer import PostAnalyzer
from notifier import TelegramNotifier
from monitor import MonitorDaemon


def setup_logging(log_level: str = "INFO", log_dir: str = "logs"):
    """
    配置日志系统

    Args:
        log_level: 日志级别
        log_dir: 日志目录
    """
    # 创建日志目录
    Path(log_dir).mkdir(parents=True, exist_ok=True)

    # 配置日志格式
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'

    # 配置根日志记录器
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        datefmt=date_format,
        handlers=[
            # 控制台输出
            logging.StreamHandler(sys.stdout),
            # 文件输出
            logging.FileHandler(
                f"{log_dir}/watchingmoltbook.log",
                encoding='utf-8'
            )
        ]
    )

    # 设置第三方库的日志级别
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('telegram').setLevel(logging.WARNING)


def load_config():
    """
    加载配置

    Returns:
        Dict: 配置字典
    """
    # 加载环境变量
    load_dotenv()

    # 加载YAML配置
    config_path = Path(__file__).parent / 'config.yaml'
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    # 合并环境变量
    config['openrouter'] = {
        'api_key': os.getenv('OPENROUTER_API_KEY'),
        'model': os.getenv('OPENROUTER_MODEL', 'google/gemini-flash-preview')
    }

    config['telegram'] = {
        'bot_token': os.getenv('TELEGRAM_BOT_TOKEN'),
        'chat_id': os.getenv('TELEGRAM_CHAT_ID')
    }

    config['monitor_interval'] = int(os.getenv('MONITOR_INTERVAL_MINUTES', 15))
    config['score_threshold'] = float(os.getenv('SCORE_THRESHOLD', 7.0))
    config['log_level'] = os.getenv('LOG_LEVEL', 'INFO')

    return config


def validate_config(config: dict):
    """
    验证配置

    Args:
        config: 配置字典

    Raises:
        ValueError: 配置缺失或无效
    """
    # 检查必需的API密钥
    if not config['openrouter']['api_key']:
        raise ValueError("缺少 OPENROUTER_API_KEY 环境变量")

    if not config['telegram']['bot_token']:
        raise ValueError("缺少 TELEGRAM_BOT_TOKEN 环境变量")

    if not config['telegram']['chat_id']:
        raise ValueError("缺少 TELEGRAM_CHAT_ID 环境变量")

    logging.info("✅ 配置验证通过")


def init_components(config: dict):
    """
    初始化各组件

    Args:
        config: 配置字典

    Returns:
        MonitorDaemon: 监控守护进程实例
    """
    logging.info("正在初始化组件...")

    # 初始化数据库
    db_path = config['database']['path']
    db = Database(db_path)
    logging.info(f"✅ 数据库已初始化: {db_path}")

    # 初始化Moltbook客户端
    moltbook_client = MoltbookClient(
        base_url=config['moltbook']['api_base_url'],
        timeout=config['moltbook']['request_timeout']
    )
    logging.info("✅ Moltbook客户端已初始化")

    # 初始化AI分析器
    analyzer = PostAnalyzer(
        api_key=config['openrouter']['api_key'],
        model=config['openrouter']['model'],
        backup_models=config['analyzer']['backup_models']
    )
    logging.info(f"✅ AI分析器已初始化 (模型: {config['openrouter']['model']})")

    # 初始化Telegram通知器
    notifier = TelegramNotifier(
        bot_token=config['telegram']['bot_token'],
        chat_id=config['telegram']['chat_id'],
        database=db
    )
    logging.info("✅ Telegram通知器已初始化")

    # 初始化监控守护进程
    monitor = MonitorDaemon(
        db=db,
        moltbook_client=moltbook_client,
        analyzer=analyzer,
        notifier=notifier,
        score_threshold=config['score_threshold'],
        instant_push_threshold=config['analyzer']['push_criteria']['instant_push_threshold']
    )
    logging.info("✅ 监控守护进程已初始化")

    return monitor


def main():
    """主函数"""
    print("""
╔══════════════════════════════════════════════════════════╗
║                                                          ║
║           WatchingMoltbook 监控系统                      ║
║                                                          ║
║   实时监控Moltbook AI社区，智能分析并推送精彩内容        ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
    """)

    try:
        # 加载配置
        logging.info("正在加载配置...")
        config = load_config()

        # 设置日志
        setup_logging(
            log_level=config['log_level'],
            log_dir=config['logging']['log_dir']
        )

        # 验证配置
        validate_config(config)

        # 初始化组件
        monitor = init_components(config)

        # 显示配置信息
        logging.info("=" * 60)
        logging.info("配置信息:")
        logging.info(f"  - 监控间隔: {config['monitor_interval']} 分钟")
        logging.info(f"  - 评分阈值: {config['score_threshold']}")
        logging.info(f"  - LLM模型: {config['openrouter']['model']}")
        logging.info(f"  - Telegram Chat ID: {config['telegram']['chat_id']}")
        logging.info("=" * 60)

        # 立即执行一次监控
        logging.info("⚡ 立即执行首次监控...")
        monitor.run_monitor_cycle()

        # 设置定时任务
        interval = config['monitor_interval']
        schedule.every(interval).minutes.do(monitor.run_monitor_cycle)

        logging.info(f"✅ 定时任务已设置: 每 {interval} 分钟执行一次")
        logging.info("🚀 监控系统已启动，按 Ctrl+C 停止...")

        # 主循环
        while True:
            schedule.run_pending()
            time.sleep(1)

    except KeyboardInterrupt:
        logging.info("\n收到停止信号，正在关闭...")
        if 'monitor' in locals():
            monitor.cleanup()
        logging.info("👋 监控系统已停止")
        sys.exit(0)

    except Exception as e:
        logging.error(f"程序异常退出: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
