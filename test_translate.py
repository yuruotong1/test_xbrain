import pytest
from playwright.sync_api import Page, expect, sync_playwright
import time
from pathlib import Path
# 能够上传文件执行翻译，翻译完成后能够导出仅译文和双语对照
# 导出的文件内容不为空
# 导出的文件内容与原文内容一致（经大模型校对）
class TestLogin:
    """Test cases for login functionality at yy.xbrain.site"""
    
    BASE_URL = "https://yy.xbrain.site"
    
    @pytest.fixture(autouse=True)
    def setup(self, page: Page):
        page.goto(self.BASE_URL)
        page.click("//a[text()='登录']")
        page.fill("//input[@placeholder='请输入您的邮箱']", "yuruotong1@163.com")
        page.fill("//input[@placeholder='请输入您的密码']", "woaishei1")
        page.click("//button[contains(text(),'登录')]")
        time.sleep(2)
        
    def test_login_success(self, page: Page):
        page.click("//a[contains(text(),'快速翻译')]")
        with page.expect_file_chooser() as fc_info:
            page.click("//div[@class='upload-section']")
        fc_info.value.set_files(r"C:\Users\yuruo\Desktop\test_xbrain\resource\翻译文件\pdf\8页阿拉伯语.pdf")
        page.set_default_timeout(300000)
        page.click("//button[@class='submit-btn']")
        page.click("//button[@class='export-btn']")
        page.click("//h4[text()='仅译文文档']")
        with page.expect_download() as download_info:
            page.click("//button[@class='btn-primary']")
        download = download_info.value
        download.save_as(r"C:\Users\yuruo\Desktop\test_xbrain\resource\翻译文件\pdf\223页阿拉伯语.docx")
        time.sleep(100)

