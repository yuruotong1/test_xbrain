import os
import sys
import shutil
import subprocess
import logging
from typing import Optional

import pytest
try:
    import pytest_playwright as _pp
except Exception:  # pragma: no cover
    _pp = None
try:
    import allure_pytest as _ap
except Exception:  # pragma: no cover
    _ap = None


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False)) and hasattr(sys, "_MEIPASS")


def get_code_dir() -> str:
    # 测试代码与资源所在目录
    if is_frozen():
        return sys._MEIPASS  # type: ignore[attr-defined]
    return os.path.dirname(os.path.abspath(__file__))


def get_output_dir() -> str:
    # 产出目录（可写）：冻结态为 exe 所在目录；源码态为项目根
    if is_frozen():
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def remove_dir(path: str) -> None:
    if os.path.isdir(path):
        try:
            shutil.rmtree(path)
        except Exception:
            # 避免锁文件导致的异常中断
            pass


def clear_allure_history(base_dir: str) -> None:
    # 清空 allure 历史/输出目录
    remove_dir(os.path.join(base_dir, "allure-results"))
    remove_dir(os.path.join(base_dir, "allure-report"))


def ensure_playwright_browsers(base_dir: str) -> None:
    # 冷冻（打包）状态下，无法使用 "-m playwright" 直接安装浏览器
    # 建议在打包前将浏览器离线缓存到 ./browsers 并通过环境变量使用
    if is_frozen():
        browsers_dir = os.path.join(base_dir, "browsers")
        if os.path.isdir(browsers_dir):
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = browsers_dir
            print(f"[INFO] 使用随包浏览器目录: {browsers_dir}")
        else:
            print("[WARN] 打包模式下未发现 ./browsers 目录。建议预先离线打包浏览器，或在目标机安装 Playwright 浏览器后再运行。")
        return

    # 源码模式：可直接安装浏览器
    try:
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
    except Exception as e:
        print(f"[WARN] 安装 Playwright 浏览器失败: {e}")


def try_generate_allure_report(base_dir: str) -> None:
    allure_cli: Optional[str] = shutil.which("allure")
    if allure_cli:
        try:
            subprocess.run([allure_cli, "generate", "allure-results", "-o", "allure-report", "--clean"], check=True, cwd=base_dir)
            print("[OK] 已生成静态报告目录: allure-report")
        except Exception as e:
            print(f"[WARN] 生成 Allure 报告失败: {e}")
    else:
        print("[INFO] 未检测到 Allure CLI。已生成 allure-results，安装 Allure 后可生成/查看报告。")
        print("      安装参考: https://docs.qameta.io/allure/")


def main() -> None:
    code_dir = get_code_dir()
    output_dir = get_output_dir()

    # 将输出根告诉测试代码（conftest/base_test 会读取）
    os.environ["XTEST_OUTPUT_DIR"] = output_dir

    # 切到输出目录，产物可持久化
    os.chdir(output_dir)

    # 初始化日志
    logs_path = os.path.join(output_dir, "run.log")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(logs_path, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )

    logging.info("[STEP] 清空 allure 历史数据...")
    clear_allure_history(output_dir)

    logging.info("[STEP] 准备 Playwright 浏览器...")
    ensure_playwright_browsers(output_dir)

    # 通过 -c 指定 pytest.ini，指定 tests 目录，避免冻结态下找不到用例
    config_path = os.path.join(code_dir, "pytest.ini")
    tests_path = os.path.join(code_dir, "tests")

    logging.info("[STEP] 开始执行测试...")
    exit_code = 1
    try:
        # 确保插件加载，避免 addopts 中的 --browser/--headed/--alluredir 无法识别
        os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "0"
        forced_plugins = []
        if _pp is not None:
            forced_plugins.append(_pp)
        if _ap is not None:
            forced_plugins.append(_ap)

        exit_code = pytest.main([
            "-p", "pytest_playwright",
            "-p", "allure_pytest",
            "-c", config_path,
            tests_path,
            "--alluredir=allure-results",
        ], plugins=forced_plugins)
    except Exception as e:
        logging.exception("运行测试时发生异常: %s", e)

    logging.info("[STEP] 尝试生成 Allure 静态报告...")
    try_generate_allure_report(output_dir)

    logging.info("运行结束，退出码: %s", exit_code)

    # 冻结态默认暂停，便于查看错误；设置 NO_PAUSE=1 可跳过
    if is_frozen() and os.environ.get("NO_PAUSE") != "1":
        try:
            input("按回车键退出...\n")
        except Exception:
            pass

    sys.exit(exit_code)


if __name__ == "__main__":
    main()


