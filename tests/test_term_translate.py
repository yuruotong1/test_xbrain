from pathlib import Path
import time
import pytest
import allure
from playwright.sync_api import Page, expect
from tests.base_test import BaseTest
from tests.conftest import get_test_files, project_root

class TermWorkflowError(Exception):
    """自定义异常：表示完整的术语表工作流（生成或翻译）失败"""
    pass

def perform_term_workflow(page: Page, input_file: Path, generated_files: list):
    """执行完整的术语表工作流：生成术语表，然后使用该术语表翻译文档。"""
    # --- 第 1 部分：生成并下载术语表 ---
    print("  [步骤 1/10] 导航至术语表页面...")
    page.hover("#app > div > div.navigation > div > div.nav-links > div.dropdown")
    page.click("#app > div > div.navigation > div > div.nav-links > div.dropdown > ul > li:nth-child(1) > a")
    
    print(f"  [步骤 2/10] 上传文件以生成术语表: {input_file.name}...")
    page.set_input_files("#app > div > main > div > div.tab-content > div.row > div:nth-child(1) > input[type=file]", str(input_file))

    print("  [步骤 3/10] 点击 '生成术语表'...")
    page.click("#app > div > main > div > div.tab-content > div.row > div:nth-child(1) > button")

    download_glossary_button_selector = "#app > div > main > div > div.tab-content > div.row > div:nth-child(2) > button"
    print("  [步骤 4/10] 等待术语表生成 (下载按钮变为可用)...")
    expect(page.locator(download_glossary_button_selector)).to_be_enabled(timeout=600000)

    print("  [步骤 5/10] 下载生成的术语表...")
    with page.expect_download() as download_info:
        page.click(download_glossary_button_selector)
    download = download_info.value

    timestamp = int(time.time())
    file_stem = input_file.stem
    glossary_filename = f"术语表_{file_stem}_{timestamp}.xlsx"
    downloads_dir = project_root / "downloads" / "term_mode"
    downloads_dir.mkdir(parents=True, exist_ok=True)
    glossary_output_path = downloads_dir / glossary_filename
    download.save_as(str(glossary_output_path))
    generated_files.append(glossary_output_path)
    
    print(f"  [成功] 术语表已下载至: {glossary_output_path}")
    if not glossary_output_path.exists() or glossary_output_path.stat().st_size == 0:
        raise TermWorkflowError(f"下载的术语表文件 '{glossary_filename}' 为空。")

    # --- 第 2 部分：使用术语表翻译文档 ---
    print("  [步骤 6/10] 切换到 '翻译文档' 功能区...")
    # 注意：这里我们点击文本为“翻译文档”的按钮，而不是依赖于不稳定的 active class
    page.locator('#app > div > main > div > div.tabs').locator('button', has_text='翻译文档').click()

    print(f"  [步骤 7/10] 上传原始文件和术语表...")
    # 上传原始文档
    page.set_input_files("#app > div > main > div > div.tab-content > div.row > div:nth-child(1) > input[type=file]:nth-child(2)", str(input_file))
    # 上传术语表
    page.set_input_files("#app > div > main > div > div.tab-content > div.row > div:nth-child(1) > input[type=file]:nth-child(6)", str(glossary_output_path))
    
    print("  [步骤 8/10] 点击 '翻译文档'...")
    page.click("#app > div > main > div > div.tab-content > div.row > div:nth-child(1) > button")

    download_translation_button_selector = "#app > div > main > div > div.tab-content > div.row > div:nth-child(2) > button"
    print("  [步骤 9/10] 等待文档翻译完成 (下载按钮变为可用)...")
    expect(page.locator(download_translation_button_selector)).to_be_enabled(timeout=900000)

    print("  [步骤 10/10] 下载翻译后的文档...")
    with page.expect_download() as download_info_translated:
        page.click(download_translation_button_selector)
    download_translated = download_info_translated.value

    translated_filename = f"带术语表翻译文档_{file_stem}_{int(time.time())}.docx"
    translated_output_path = downloads_dir / translated_filename
    download_translated.save_as(str(translated_output_path))
    generated_files.append(translated_output_path)

    print(f"  [成功] 带术语表的翻译文档已下载至: {translated_output_path}")
    if not translated_output_path.exists() or translated_output_path.stat().st_size == 0:
        raise TermWorkflowError(f"下载的带术语表的翻译文件 '{translated_filename}' 为空。")

class TestTermTranslate(BaseTest):
    """术语表功能的测试用例集"""

    @pytest.mark.parametrize("input_file", get_test_files(file_types=['.docx']), ids=lambda x: x.name)
    def test_term_workflow(self, page: Page, input_file: Path):
        """对指定的Word文档执行完整的术语表工作流测试。"""
        print(f"--- 开始 [术语表工作流] 测试: {input_file.name} ---")
        self.current_input_file = input_file
        try:
            perform_term_workflow(page, input_file, self.generated_files)
            print(f"--- [术语表工作流] 测试通过: {input_file.name} ---\n")
        except Exception as e:
            self.test_has_failed = True
            self.failure_reason = f"术语表工作流失败: {input_file.name} -> {e}"
            allure.attach(
                page.screenshot(full_page=True),
                name=f"失败截图_{input_file.name}",
                attachment_type=allure.attachment_type.PNG
            )
            print(f"\n!!! [术语表工作流] 测试失败: 文件 '{input_file.name}' 处理失败 !!!")
            print(f"    错误原因: {e}")
            # 如果需要恢复逻辑，可以在这里添加
            pytest.fail(self.failure_reason)
