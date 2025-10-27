from pathlib import Path
import time
import pytest
import allure
from playwright.sync_api import Page, expect
from tests.base_test import BaseTest
from tests.conftest import get_test_files, project_root

class UploadError(Exception):
    """自定义异常：表示上传或导出流程失败"""
    pass

def recover_to_professional_upload(page: Page) -> None:
    """当专业模式测试失败时，强制恢复页面到可上传状态。"""
    try:
        print(">>> 警告: 测试中出现异常, 正在尝试恢复页面至可上传状态...")
        # Allure: 在恢复操作前也截个图，记录下恢复前的页面状态
        allure.attach(
            page.screenshot(full_page=True),
            name="恢复前的页面截图",
            attachment_type=allure.attachment_type.PNG
        )
        page.goto("https://yy.xbrain.site", timeout=60000)
        # 使用已知最可靠的XPath进行恢复
        page.click('//*[@id="app"]/div/div[1]/div/div[2]/a[4]', timeout=30000, force=True)
        
        # 新增：检查并处理“未完成任务”的弹窗（包含二次确认）
        try:
            # 定位初始警告框中的“删除任务”按钮
            initial_delete_button_selector = "//div[contains(@class, 'el-alert')]//button[contains(., '删除任务')]"
            page.wait_for_selector(initial_delete_button_selector, timeout=5000)
            print("    - 发现未完成的任务, 正在点击 '删除任务'...")
            page.click(initial_delete_button_selector)

            # 等待并点击二次确认弹窗中的“删除”按钮
            print("    - 等待二次确认弹窗...")
            confirm_delete_button_selector = "//div[contains(@class, 'el-message-box')]//button[contains(., '删除')]"
            page.wait_for_selector(confirm_delete_button_selector, timeout=5000)
            print("    - 在弹窗中点击 '删除' 进行确认...")
            page.click(confirm_delete_button_selector)

            # 等待初始警告框消失，确认任务已清理
            page.wait_for_selector("//div[contains(@class, 'el-alert')]", state='hidden', timeout=5000)
            print("    - '未完成任务'弹窗已处理。")
        except Exception:
            # 弹窗不存在是正常情况，静默处理
            print("    - 未发现待处理的旧任务。")
            pass
            
        page.wait_for_selector('//*[@id="app"]/div/main/div/div[1]/div[2]/form/div[1]/div[2]/div/div[1]/div/div/span/em', timeout=30000)
        print(">>> 恢复成功: 页面已重置, 准备测试下一个文件。")
    except Exception as e:
        print(f"!!! 严重错误: 恢复页面时失败! 错误: {e}")
        pass

def perform_professional_translation(page: Page, input_file: Path, generated_files: list) -> None:
    """执行专业翻译的完整流程"""
    print("  [步骤 1/7] 导航至专业模式并上传文件...")
    # 使用您提供的、更精确的XPath来定位“专业模式”导航链接
    # 添加 force=True 以应对可能由工具提示（tooltip）引起的遮挡问题
    page.click('//*[@id="app"]/div/div[1]/div/div[2]/a[4]', timeout=30000, force=True)
    
    with page.expect_file_chooser() as fc_info:
        # 修正了之前XPath中的语法错误（移除了末尾多余的']'）
        page.click('//*[@id="app"]/div/main/div/div[1]/div[2]/form/div[1]/div[2]/div/div[1]/div/div/span/em', timeout=30000)
    fc_info.value.set_files(str(input_file))

    print("  [步骤 2/7] 等待文件解析完成或出现错误 (最长等待5分钟)...")
    success_locator_2 = page.locator("//button[contains(.,'提取文本')]")
    error_locator = page.locator("//div[contains(@class, 'el-message--error')]")
    expect(success_locator_2.or_(error_locator)).to_be_visible(timeout=300000)

    if error_locator.is_visible():
        error_text = error_locator.inner_text()
        raise UploadError(f"文件解析失败, 页面提示: {error_text}")

    print("  [步骤 3/7] 文件解析成功, 点击 '提取文本'...")
    # 修正：使用locator进行点击，它会自动等待元素变为可点击状态
    success_locator_2.click()

    print("  [步骤 4/7] 等待文本提取完成或出现错误 (最长等待10分钟)...")
    success_locator_4 = page.locator("//button[contains(.,'确认原文，开始翻译')]")
    # 延长此步骤的超时时间以应对复杂的PDF文本提取
    expect(success_locator_4.or_(error_locator)).to_be_visible(timeout=600000)

    if error_locator.is_visible():
        error_text = error_locator.inner_text()
        raise UploadError(f"文本提取失败, 页面提示: {error_text}")

    print("  [步骤 5/7] 文本提取成功, 点击 '确认原文，开始翻译'...")
    # 修正：使用locator进行点击
    success_locator_4.click()

    print("  [步骤 6/7] 等待翻译结果生成或出现错误 (最长等待15分钟)...")
    success_locator_6 = page.locator("//button[contains(@class, 'el-button--success') and contains(., '导出文档')]")
    expect(success_locator_6.or_(error_locator)).to_be_visible(timeout=900000)

    if error_locator.is_visible():
        error_text = error_locator.inner_text()
        raise UploadError(f"翻译过程失败, 页面提示: {error_text}")

    print("  [步骤 7/7] 翻译完成! 执行两次导出操作...")
    
    # --- 第一次导出：手动点击 ---
    print("    - 点击主 '导出文档' 按钮打开弹窗...")
    # 修正错误：使用在步骤6中定义的 success_locator_6 来执行点击
    success_locator_6.click()
    
    print("    - 在弹窗中选择 '原文译文对照' 格式...")
    page.click("//*[contains(.,'原文译文对照')]", timeout=10000)
    
    print("    - 在弹窗中点击 '导出文档' 确认下载...")
    with page.expect_download() as download_info_manual:
        # 使用您提供的精确XPath定位弹窗内的导出按钮
        dialog_export_button_xpath = '//*[@id="app"]/div/main/div/div[2]/div/div/footer/div/button[2]'
        page.click(dialog_export_button_xpath, timeout=10000)
    download_manual = download_info_manual.value
    
    timestamp = int(time.time())
    manual_filename = f"专业翻译_{input_file.stem}_{timestamp}.docx"
    downloads_dir = project_root / "downloads" / "professional_mode"
    manual_output_path = downloads_dir / manual_filename
    download_manual.save_as(str(manual_output_path))
    generated_files.append(manual_output_path)
    print(f"    - 手动导出成功: '{manual_filename}'")
    if not manual_output_path.exists() or manual_output_path.stat().st_size == 0:
        raise UploadError(f"手动导出的文件 '{manual_filename}' 为空。")

    # 第二次导出：完成编辑后自动触发
    with page.expect_download() as download_info_auto:
        page.click("//button[contains(.,'完成编辑')]", timeout=30000)
    download_auto = download_info_auto.value
    
    auto_filename = f"专业翻译_自动导出_{input_file.stem}_{timestamp}.docx"
    auto_output_path = downloads_dir / auto_filename
    download_auto.save_as(str(auto_output_path))
    generated_files.append(auto_output_path)
    print(f"    - 自动导出成功: '{auto_filename}'")
    if not auto_output_path.exists() or auto_output_path.stat().st_size == 0:
        raise UploadError(f"自动导出的文件 '{auto_filename}' 为空。")
    
    print(f"  [成功] 所有文件已成功下载至: {downloads_dir}")

class TestProfessionalTranslate(BaseTest):
    """专业翻译功能的测试用例集"""

    @pytest.mark.parametrize("input_file", get_test_files(file_types=['.docx', '.pdf']), ids=lambda x: x.name)
    def test_professional_translate_file(self, page: Page, input_file: Path):
        """对指定文件执行完整的专业翻译测试流程。"""
        print(f"--- 开始 [专业翻译] 测试: {input_file.name} ---")
        self.current_input_file = input_file
        try:
            perform_professional_translation(page, input_file, self.generated_files)
            print(f"--- [专业翻译] 测试通过: {input_file.name} ---\n")
        except Exception as e:
            self.test_has_failed = True
            self.failure_reason = f"专业翻译流程失败 (已尝试恢复页面): {input_file.name} -> {e}"
            allure.attach(
                page.screenshot(full_page=True),
                name=f"失败截图_{input_file.name}",
                attachment_type=allure.attachment_type.PNG
            )
            print(f"\n!!! [专业翻译] 测试失败: 文件 '{input_file.name}' 处理失败 !!!")
            print(f"    错误原因: {e}")
            recover_to_professional_upload(page)
            pytest.fail(self.failure_reason)
