import os
import time
from pathlib import Path

import allure
import pytest
from playwright.sync_api import Page, BrowserContext
import os


class BaseTest:
    """
    所有测试类的基类，封装了通用的设置、清理和视频处理逻辑。
    """
    BASE_URL = "https://yy.xbrain.site"
    
    @pytest.fixture(autouse=True)
    def setup_method(self, page: Page, context: BrowserContext, request):
        """
        在每个测试方法运行前执行。
        负责登录、初始化状态标志和存储必要的对象。
        """
        self.page = page
        self.context = context
        self.request = request
        self.test_has_failed = False
        self.generated_files = []
        
        page.goto(self.BASE_URL)
        page.click("//a[text()='登录']")
        page.fill("//input[@placeholder='请输入您的邮箱']", "yuruotong1@163.com")
        page.fill("//input[@placeholder='请输入您的密码']", "woaishei1")
        page.click("//button[contains(text(),'登录')]")
        time.sleep(2)
        
        yield
        
        # 移除了 teardown 逻辑，所有清理工作都在 teardown_method 中处理

    def teardown_method(self, method):
        """
        在每次测试后执行，负责所有清理工作，以确保操作的正确顺序。
        顺序：获取视频路径 -> 关闭浏览器 -> 附加报告 -> 重命名/删除文件
        """
        # 1) 在关闭上下文前，先抓取 video 句柄（注意：真正的文件在关闭上下文后才会落盘）
        video_handle = None
        try:
            video_handle = getattr(self.page, "video", None)
        except Exception:
            video_handle = None

        # 2) 关闭浏览器上下文，触发视频文件写入
        try:
            self.context.close()
        except Exception:
            pass

        # 3) 等待文件系统完成写入操作
        time.sleep(2)

        # 4) 失败时，附加视频 / 文件 / 失败原因；成功时，清理视频
        if self.test_has_failed:
            print("--> 测试失败，正在处理报告附件...")

            # 失败原因（若测试用例在 except 中写入）
            failure_reason = getattr(self, "failure_reason", None)
            if failure_reason:
                allure.attach(
                    failure_reason,
                    name="失败原因",
                    attachment_type=allure.attachment_type.TEXT
                )

            # 源文件：名称文本 + 文件本体（若可读）
            if hasattr(self, "current_input_file"):
                try:
                    allure.attach(
                        f"源文件: {self.current_input_file.name}",
                        name="源文件名称",
                        attachment_type=allure.attachment_type.TEXT
                    )
                except Exception:
                    pass
                try:
                    # 直接以文件形式附加，Allure 将提供下载
                    allure.attach.file(
                        str(self.current_input_file),
                        name=f"源文件_{self.current_input_file.name}",
                        extension=self.current_input_file.suffix.lstrip(".") or None
                    )
                except Exception:
                    pass

            # 生成的文件（若存在）
            if getattr(self, "generated_files", None):
                for file_path in self.generated_files:
                    file_path_obj = Path(file_path)
                    if file_path_obj.exists():
                        try:
                            allure.attach.file(
                                str(file_path_obj),
                                name=f"生成的文件_{file_path_obj.name}",
                                extension=file_path_obj.suffix.lstrip(".") or None
                            )
                        except Exception:
                            pass
            else:
                # 若无生成文件，仅输出源文件名称已在上方处理
                pass

            # 视频（在关闭上下文后再解析路径）
            if video_handle is not None:
                try:
                    vp = Path(video_handle.path())
                except Exception:
                    vp = None

                if vp and vp.exists():
                    try:
                        with open(vp, "rb") as f:
                            allure.attach(
                                f.read(),
                                name=f"失败录屏_{vp.name}",
                                attachment_type=allure.attachment_type.WEBM
                            )
                    except Exception:
                        pass

                    # 重命名视频文件，便于回溯
                    try:
                        timestamp = int(time.time())
                        if hasattr(self, 'current_input_file'):
                            new_name = f"{self.current_input_file.stem}_{timestamp}.webm"
                        else:
                            new_name = f"failed_test_{timestamp}.webm"
                        new_path = vp.parent / new_name
                        os.rename(vp, new_path)
                        print(f"--> 录屏已重命名为: {new_path.name}")
                    except Exception as e:
                        print(f"--> 重命名录屏失败: {e}")
        else:
            # 测试通过：保留视频
            if video_handle is not None:
                try:
                    vp = Path(video_handle.path())
                except Exception:
                    vp = None
                if vp and vp.exists():
                    print(f"--> 测试通过，保留录屏: {vp}")

@pytest.fixture(scope="function")
def context(browser, request):
    """
    为每个测试函数创建一个新的浏览器上下文，并启用视频录制。
    注意：此 fixture 不再负责关闭 context，交由 BaseTest.teardown_method 处理。
    """
    output_root_env = os.environ.get("XTEST_OUTPUT_DIR")
    if output_root_env:
        videos_dir = Path(output_root_env) / "videos"
    else:
        project_root = request.config.rootpath
        videos_dir = project_root / "videos"
    videos_dir.mkdir(exist_ok=True)
    
    context = browser.new_context(
        record_video_dir=str(videos_dir),
        record_video_size={"width": 1920, "height": 1080}
    )
    yield context
    # context.close() 已被移除，由 teardown_method 手动管理

@pytest.fixture(scope="function")
def page(context: BrowserContext):
    """为每个测试创建一个新的页面。"""
    page = context.new_page()
    yield page
    page.close()
