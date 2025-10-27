import pytest
from pathlib import Path
import os

# 输出根目录（支持打包运行）：优先环境变量，其次项目根
output_root_env = os.environ.get("XTEST_OUTPUT_DIR")
if output_root_env:
    project_root = Path(output_root_env)
else:
    project_root = Path(__file__).parent.parent

@pytest.fixture(scope="session", autouse=True)
def setup_session_folders():
    """
    在整个测试会话开始前，运行一次。
    负责创建或清空所有测试可能用到的下载文件夹。
    """
    print(f"\n--- 会话初始化: 准备测试环境 ---")
    
    # 定义所有需要的下载目录
    downloads_base = project_root / "downloads"
    quick_translate_dir = downloads_base / "quick_mode"
    professional_translate_dir = downloads_base / "professional_mode"
    
    # 确保根下载目录存在
    downloads_base.mkdir(exist_ok=True)
    
    # 清理或创建子目录
    for directory in [quick_translate_dir, professional_translate_dir]:
        if directory.exists():
            print(f"--> 正在清空旧文件: {directory}")
            for item in directory.glob('*'):
                try:
                    if item.is_file():
                        item.unlink()
                except OSError:
                    pass # 忽略可能的权限问题
        else:
            directory.mkdir(exist_ok=True)
            print(f"--> 已创建新目录: {directory}")
            
    print("-------------------------------------\n")


def get_test_files(file_types=None):
    """
    从资源目录中获取所有待测文件，并按文件大小从小到大排序。
    可通过 file_types 参数指定需要的文件类型列表，例如 ['.docx', '.pdf']。
    """
    if file_types is None:
        file_types = ['.pdf', '.docx', '.xlsx', '.pptx'] # 默认获取所有支持的类型
    
    base_path = project_root / "resource" / "翻译文件"
    all_files = []
    
    type_map = {
        '.pdf': (base_path / "pdf").glob("*.pdf"),
        '.docx': (base_path / "docx").glob("*.docx"),
        '.xlsx': (base_path / "excel").glob("*.xlsx"),
        '.pptx': (base_path / "ppt").glob("*.pptx"),
    }
    
    for file_type in file_types:
        if file_type in type_map:
            all_files.extend(type_map[file_type])
    
    # 根据文件大小从小到大排序
    all_files.sort(key=lambda p: p.stat().st_size)
    
    print(f"\n--- 准备测试文件 (类型: {', '.join(file_types)}) ---")
    for f in all_files:
        print(f"- 文件: {f.name} (大小: {f.stat().st_size / 1024:.2f} KB)")
    print("------------------------------------------\n")
    
    return list(all_files)
