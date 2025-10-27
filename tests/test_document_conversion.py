import time
from pathlib import Path
import pytest
import allure
from playwright.sync_api import Page, expect
from tests.base_test import BaseTest
from tests.conftest import get_test_files, project_root

class ConversionError(Exception):
    """自定义异常：表示文档转换流程失败"""
    pass

def perform_conversion(
    page: Page,
    conversion_selector: str,
    input_file: Path,
    output_prefix: str,
    output_extension: str,
    generated_files: list  # 新增参数，用于追踪生成的文件
):
    """
    执行单个文档转换和下载的通用流程。
    """
    print(f"  [步骤 1/6] 导航至文档转换页面...")
    page.hover("#app > div > div.navigation > div > div.nav-links > div.dropdown")
    page.click("#app > div > div.navigation > div > div.nav-links > div.dropdown > ul > li:nth-child(2) > a")
    page.click("#app > div > main > div > section.hero > div.hero-content > div > button")
    
    print(f"  [步骤 2/6] 选择转换类型: {output_prefix}...")
    page.click(conversion_selector)
    
    print(f"  [步骤 3/6] 上传文件: {input_file.name}...")
    page.set_input_files("#converter > div > div.drop-zone > div > p > label", str(input_file))
    
    print("  [步骤 4/6] 点击 '立即转换' 并等待自动下载...")
    # 关键改动：我们不再寻找下载按钮，而是在点击“转换”的同时，直接等待下载事件发生
    with page.expect_download(timeout=900000) as download_info:
        page.click("#converter > div > button") # 点击“立即转换”
    download = download_info.value

    print("  [步骤 5/6] 下载已开始, 等待成功提示并保存文件...")
    # 增加的健壮性检查：等待您提到的“下载成功”弹窗出现，然后再消失
    success_popup_locator = page.get_by_text("下载成功")
    expect(success_popup_locator).to_be_visible(timeout=15000)
    expect(success_popup_locator).to_be_hidden(timeout=10000) # 等待它消失，确保页面干净

    timestamp = int(time.time())
    file_stem = input_file.stem
    new_filename = f"{output_prefix}_{file_stem}_{timestamp}{output_extension}"
    
    downloads_dir = project_root / "downloads" / "document_conversion"
    downloads_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = downloads_dir / new_filename
    download.save_as(str(output_path))
    generated_files.append(output_path) # 将生成的文件路径添加到列表中
    
    print(f"  [成功] 文件已成功下载至: {output_path}")
    if not output_path.exists() or output_path.stat().st_size == 0:
        raise ConversionError(f"下载的文件 '{new_filename}' 为空。")

class TestDocumentConversion(BaseTest):
    """文档转换功能的测试用例集"""

    CONVERSION_CASES = [
        ("PDF→Word", "#converter > div > div.conversion-type > div > div:nth-child(1) > div:nth-child(1)", [".pdf"], "pdf转word", ".docx"),
        ("PDF→Image", "#converter > div > div.conversion-type > div > div:nth-child(2) > div.conversion-option", [".pdf"], "pdf转Image", ".zip"),
        ("PDF→PPT", "#converter > div > div.conversion-type > div > div:nth-child(3) > div:nth-child(1)", [".pdf"], "pdf转ppt", ".pptx"),
        ("PDF→长图", "#converter > div > div.conversion-type > div > div:nth-child(4) > div:nth-child(1)", [".pdf"], "pdf转长图", ".zip"),
        ("PPT→长图", "#converter > div > div.conversion-type > div > div:nth-child(5) > div:nth-child(1)", [".ppt", ".pptx"], "ppt转长图", ".zip"),
        ("Word→PDF", "#converter > div > div.conversion-type > div > div:nth-child(1) > div:nth-child(2)", [".docx"], "word转pdf", ".pdf"),
        ("Excel→PDF", "#converter > div > div.conversion-type > div > div:nth-child(2) > div:nth-child(2)", [".xlsx"], "excel转pdf", ".pdf"),
        ("PDF→HTML", "#converter > div > div.conversion-type > div > div:nth-child(3) > div:nth-child(2)", [".pdf"], "pdf转html", ".zip"),
        ("Word→长图", "#converter > div > div.conversion-type > div > div:nth-child(4) > div:nth-child(2)", [".docx"], "word转长图", ".zip"),
        ("PPT→PDF", "#converter > div > div.conversion-type > div > div:nth-child(5) > div:nth-child(2)", [".ppt", ".pptx"], "ppt转pdf", ".pdf"),
    ]

    @pytest.mark.parametrize("name, selector, file_types, prefix, extension", CONVERSION_CASES)
    def test_document_conversion(self, page: Page, name, selector, file_types, prefix, extension):
        # 获取第一个匹配类型的文件用于测试
        input_file = get_test_files(file_types=file_types)[0]
        
        print(f"--- 开始 [文档转换] 测试: {name} | 文件: {input_file.name} ---")
        self.current_input_file = input_file
        
        try:
            perform_conversion(page, selector, input_file, prefix, extension, self.generated_files)
            print(f"--- [文档转换] 测试通过: {name} ---\n")
        except Exception as e:
            self.test_has_failed = True
            self.failure_reason = f"文档转换流程失败: {name} -> {e}"
            # Allure: 捕获失败时的截图
            allure.attach(
                page.screenshot(full_page=True),
                name=f"失败截图_{name}_{input_file.name}",
                attachment_type=allure.attachment_type.PNG
            )
            print(f"\n!!! [文档转换] 测试失败: {name} | 文件: '{input_file.name}' !!!")
            print(f"    错误原因: {e}")
            pytest.fail(self.failure_reason)
