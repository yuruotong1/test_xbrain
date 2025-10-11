import os
import pytest
from playwright.sync_api import Page, expect, sync_playwright, BrowserContext
import time
from pathlib import Path
import glob
import shutil

# 能够上传文件执行翻译，翻译完成后能够导出仅译文和双语对照
# 导出的文件内容不为空
# 导出的文件内容与原文内容一致（经大模型校对）

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Hook to capture test results"""
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_" + rep.when, rep)

# Get all test files from the directory
def get_test_files():
    """Get all files to test from the resource directory"""
    base_path = Path(r"C:\Users\yuruo\Desktop\test_xbrain\resource\翻译文件")
    all_files = []
    all_files.extend((base_path / "pdf").glob("*.pdf"))
    all_files.extend((base_path / "docx").glob("*.docx"))
    all_files.extend((base_path / "excel").glob("*.xlsx"))
    all_files.extend((base_path / "ppt").glob("*.pptx"))
    return list(all_files)

@pytest.fixture(scope="function")
def context(browser):
    """Create a browser context with video recording enabled"""
    videos_dir = Path(r"C:\Users\yuruo\Desktop\test_xbrain\videos")
    videos_dir.mkdir(exist_ok=True)
    
    context = browser.new_context(
        record_video_dir=str(videos_dir),
        record_video_size={"width": 1920, "height": 1080}
    )
    yield context
    context.close()

@pytest.fixture(scope="function")
def page(context):
    """Create a new page from the context"""
    page = context.new_page()
    yield page
    page.close()

class TestLogin:
    """Test cases for login functionality at yy.xbrain.site"""
    
    BASE_URL = "https://yy.xbrain.site"
    
    @pytest.fixture(autouse=True)
    def setup(self, page: Page, context: BrowserContext, request):
        """Setup test with login and store page/context for cleanup"""
        self.page = page
        self.context = context
        self.request = request
        
        page.goto(self.BASE_URL)
        page.click("//a[text()='登录']")
        page.fill("//input[@placeholder='请输入您的邮箱']", "yuruotong1@163.com")
        page.fill("//input[@placeholder='请输入您的密码']", "woaishei1")
        page.click("//button[contains(text(),'登录')]")
        time.sleep(2)
        
        yield
        
        # After test execution, check if we should delete video
        self._cleanup_video()
    
    # 测试上传pdf文件，翻译完成后导出仅译文时，文档内容不为空
    @pytest.mark.parametrize("input_file", get_test_files(), ids=lambda x: x.name)
    def test_translate_file(self, page: Page, input_file: Path):
        """Test translation for each file in the directory"""
        print(f"Testing file: {input_file.name}")
        page.click("//a[contains(text(),'快速翻译')]")
        with page.expect_file_chooser() as fc_info:
            page.click("//div[@class='upload-section']")
        fc_info.value.set_files(str(input_file))
        page.set_default_timeout(300000)
        page.click("//button[@class='submit-btn']")
        page.click("//button[@class='export-btn']")
        page.click("//h4[text()='仅译文']")
        with page.expect_download() as download_info:
            page.click("//button[@class='btn-primary']")
        download = download_info.value
        output_file = input_file.parent / f"translated_{input_file.stem}.docx"
        download.save_as(str(output_file))
        
        # Verify file exists and is not empty
        assert output_file.exists(), f"Output file {output_file.name} does not exist"
        assert output_file.stat().st_size > 0, f"Output file {output_file.name} is empty"        
        time.sleep(2)

    def _cleanup_video(self):
        """Delete video recording if test passed"""
        # Check if test passed
        if hasattr(self, 'request') and hasattr(self, 'page'):
            test_failed = self.request.node.rep_call.failed if hasattr(self.request.node, 'rep_call') else False
            
            # Get video path before closing page
            try:
                video_path = self.page.video.path() if self.page.video else None
            except Exception:
                video_path = None
            
            if not test_failed and video_path:
                print(f"Test passed, will delete video recording: {video_path}")
                # Mark video for deletion after page is closed
                # The page will be closed by the fixture
                self._video_to_delete = video_path
            elif test_failed and video_path:
                print(f"Test failed, keeping video recording: {video_path}")

    def teardown_method(self, method):
        """Clean up translated files and videos after each test"""
        # Delete video if marked for deletion
        if hasattr(self, '_video_to_delete'):
            time.sleep(2)  # Wait for video to be fully written and closed
            try:
                if os.path.exists(self._video_to_delete):
                    os.remove(self._video_to_delete)
                    print(f"Deleted video recording: {self._video_to_delete}")
            except Exception as e:
                print(f"Failed to delete video: {e}")
        
        # Clean up translated files
        base_path = Path(r"C:\Users\yuruo\Desktop\test_xbrain\resource\翻译文件")
        for translated_file in base_path.rglob("translated_*.docx"):
            try:
                translated_file.unlink()
                print(f"Cleaned up: {translated_file.name}")
            except Exception as e:
                print(f"Failed to remove {translated_file.name}: {e}")