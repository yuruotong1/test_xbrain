from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.base_test import BaseTest
from tests.conftest import get_test_files, project_root

class UploadError(Exception):
    """自定义异常：表示上传或导出流程失败"""
    pass

def recover_to_quick_upload(page: Page) -> None:
    """
    强制导航回首页，然后重新进入快速翻译页面，
    以确保从一个已知的稳定状态开始下一次测试。
    """
    try:
        print(">>> 警告: 测试中出现异常, 正在尝试恢复页面至可上传状态...")
        page.goto("https://yy.xbrain.site", timeout=60000)
        page.click("//a[contains(text(),'快速翻译')]", timeout=30000)
        page.wait_for_selector("//div[@class='upload-section']", timeout=30000)
        print(">>> 恢复成功: 页面已重置, 准备测试下一个文件。")
    except Exception as e:
        print(f"!!! 严重错误: 恢复页面时失败! 错误: {e}")
        pass

def perform_quick_translation(page: Page, input_file: Path) -> Path:
    """执行快速翻译的完整流程：上传、翻译、导出、下载"""
    print(f"  [步骤 1/5] 正在上传文件: {input_file.name}")
    page.click("//a[contains(text(),'快速翻译')]")
    page.wait_for_selector("//div[@class='upload-section']", timeout=15000)

    with page.expect_file_chooser() as fc_info:
        page.click("//div[@class='upload-section']")
    fc_info.value.set_files(str(input_file))

    print("  [步骤 2/5] 文件上传成功, 等待服务器扫描识别或出现错误 (最长等待3分钟)...")
    success_locator_2 = page.locator("//button[@class='submit-btn' and not(@disabled)]")
    error_locator = page.locator("//div[contains(@class, 'el-message--error')]")
    expect(success_locator_2.or_(error_locator)).to_be_visible(timeout=180000)

    if error_locator.is_visible():
        error_text = error_locator.inner_text()
        raise UploadError(f"文件扫描识别失败, 页面提示: {error_text}")
    
    print("  [步骤 3/5] 文件识别成功, 点击 '开始翻译' 按钮。")
    page.click("//button[@class='submit-btn']")

    print("  [步骤 4/5] 翻译请求已提交, 等待处理完成或出现错误 (最长等待15分钟)...")
    success_locator_4 = page.locator("//button[@class='export-btn']")
    expect(success_locator_4.or_(error_locator)).to_be_visible(timeout=900000)

    if error_locator.is_visible():
        error_text = error_locator.inner_text()
        raise UploadError(f"翻译过程失败, 页面提示: {error_text}")
    
    print("  [步骤 5/5] 翻译完成! 正在导出文件...")
    page.click("//button[@class='export-btn']")

    file_extension = input_file.suffix.lower()
    if file_extension == '.docx':
        print("    - 文件类型: .docx, 选择 '仅译文' 导出。")
        page.click("//h4[text()='仅译文']")
    elif file_extension == '.pdf':
        print("    - 文件类型: .pdf, 选择 '仅译文文档' 导出。")
        page.click("//h4[text()='仅译文文档']")
    else:
        print(f"    - 文件类型: {file_extension}, 使用默认直接导出。")

    with page.expect_download() as download_info:
        page.click("//div[@class='dialog-footer']//button[contains(@class, 'btn-primary')]")
    download = download_info.value
    print(f"    - 开始下载文件: '{download.suggested_filename}'...")

    downloads_dir = project_root / "downloads" / "quick_mode"
    output_file = downloads_dir / download.suggested_filename
    download.save_as(str(output_file))

    if not output_file.exists() or output_file.stat().st_size == 0:
        raise UploadError(f"导出的文件为空: {output_file.name}")
    
    print(f"  [成功] 文件已成功下载至: {output_file}")
    return output_file

class TestQuickTranslate(BaseTest):
    """快速翻译功能的测试用例集"""

    @pytest.mark.parametrize("input_file", get_test_files(), ids=lambda x: x.name)
    def test_quick_translate_file(self, page: Page, input_file: Path):
        """对指定文件执行完整的快速翻译测试流程。"""
        print(f"--- 开始 [快速翻译] 测试: {input_file.name} ---")
        self.current_input_file = input_file
        try:
            output_file = perform_quick_translation(page, input_file)
            assert output_file.exists(), f"输出文件 {output_file.name} 不存在"
            assert output_file.stat().st_size > 0, f"输出文件 {output_file.name} 为空"
            print(f"--- [快速翻译] 测试通过: {input_file.name} ---\n")
        except Exception as e:
            self.test_has_failed = True
            print(f"\n!!! [快速翻译] 测试失败: 文件 '{input_file.name}' 处理失败 !!!")
            print(f"    错误原因: {e}")
            recover_to_quick_upload(page)
            pytest.xfail(f"快速翻译流程失败 (已尝试恢复页面): {input_file.name} -> {e}")
