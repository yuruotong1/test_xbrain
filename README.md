# XBrain 自动化测试套件

本项目是针对 [XBrain 翻译平台](https://yy.xbrain.site) 设计的一套全面的自动化测试解决方案，基于 Python、Pytest 和 Playwright 构建。

## ✨ 功能覆盖

本测试套件覆盖了以下核心功能：

- **快速翻译**: 测试单文件上传、翻译和导出的完整流程。
- **专业翻译**: 验证专业模式下的文档处理能力。
- **术语翻译**: 确保术语表在翻译过程中的正确应用。
- **文档格式转换**: 测试平台在不同文档格式（如 Word, PDF, PPT, Excel）之间的转换能力。

## 🛠️ 技术栈

- **语言**: Python 3.8+
- **测试框架**: Pytest
- **浏览器自动化**: Playwright
- **测试报告**: Allure

---

## 🚀 环境准备

在运行测试之前，请确保你的环境中已安装 Python (>=3.8)，并按以下步骤操作：

**1. 克隆代码库**

```bash
git clone git@github.com:yuruotong1/test_xbrain.git
cd test_xbrain
```

**2. 安装项目依赖**

我们建议在虚拟环境中安装，以避免包版本冲突。

```bash
# 创建虚拟环境 (可选，但推荐)
python -m venv venv

# 激活虚拟环境
# Windows
.\venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

**3. 安装 Playwright 浏览器**

此步骤会自动下载并安装测试所需的 Chromium 浏览器内核。

```bash
playwright install chromium
```

---

## ▶️ 运行测试

你可以通过多种方式运行测试：

### 方式一：使用主运行脚本 (推荐)

项目根目录下的 `run_tests.py` 脚本封装了完整的测试流程，包括清理历史数据、执行所有测试并生成报告。这是最简单、最全面的运行方式。

```bash
python run_tests.py
```

脚本会自动执行所有测试，并在结束后尝试生成 Allure 报告。

### 方式二：使用 Pytest 命令 (更灵活)

你可以直接使用 `pytest` 命令来执行测试，这提供了更高的灵活性。

**1. 运行所有测试**

```bash
pytest
```

**2. 仅运行指定功能的测试**

如果你只想测试某个特定功能，可以直接指定对应的测试文件：

- **仅测试“快速翻译”**:
  ```bash
  pytest tests/test_quick_translate.py
  ```

- **仅测试“专业翻译”**:
  ```bash
  pytest tests/test_professional_translate.py
  ```

- **仅测试“术语翻译”**:
  ```bash
  pytest tests/test_term_translate.py
  ```

- **仅测试“文档格式转换”**:
  ```bash
  pytest tests/test_document_conversion.py
  ```

---

## 📊 查看测试报告

本项目集成了 Allure 框架，用于生成美观、详细的测试报告。

**1. 生成报告数据**

运行测试时（无论使用 `run_tests.py` 还是 `pytest`），`--alluredir=allure-results` 参数会自动将测试结果数据保存在 `allure-results` 目录中。

**2. 查看静态报告**

你需要先安装 Allure 命令行工具。请参考 [官方文档](https://docs.qameta.io/allure/#_installing_a_commandline)进行安装。

安装后，执行以下命令来生成并打开一个本地的 HTML 报告服务：

```bash
allure serve allure-results
```

如果你只想生成静态 HTML 文件以便分享，可以使用 `generate` 命令：

```bash
# 这会将报告生成在 allure-report 目录
allure generate allure-results --clean
```

---

## 📂 项目结构

```
.
├── allure-results/       # Allure 报告的原始数据
├── downloads/            # 测试过程中下载的文件存放处
├── resource/             # 存放测试所需的原始文件（待上传的文档等）
├── tests/                # 测试用例目录
│   ├── base_test.py      # 基础测试类，封装通用逻辑（如登录）
│   ├── conftest.py       # Pytest 配置文件，定义全局 Fixture
│   ├── test_*.py         # 各功能的具体测试脚本
├── .gitignore            # Git 忽略配置
├── pytest.ini            # Pytest 配置文件
├── requirements.txt      # Python 依赖库列表
└── run_tests.py          # 主运行脚本
```

