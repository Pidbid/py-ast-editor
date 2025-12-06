# Python AST Editor - MCP Server

[![MCP](https://img.shields.io/badge/MCP-Server-green.svg)](https://modelcontextprotocol.io)
[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://python.org)

一个基于 MCP (Model Context Protocol) 的 Python AST 编辑服务器，为 AI 助手提供精确的代码编辑能力。

## 🎯 关于

这不是一个传统的人类使用的软件，而是一个**专门为 AI 助手（如 Claude）设计的 MCP 工具服务器**。它允许 AI 通过 MCP 协议执行精确的 Python 代码编辑操作，而无需读取整个文件，大幅节省 Token 消耗。

## 🚀 快速启动

### 使用 uvx（推荐）

```bash
# 直接运行 MCP Server
uvx py-ast-editor
```

### MCP 客户端配置

在 MCP 客户端（如 Claude Desktop）的配置文件中添加：

```json
{
  "mcpServers": {
    "py-ast-editor": {
      "command": "uvx",
      "args": ["py-ast-editor"]
    }
  }
}
```

## 🛠️ 提供给 AI 的工具集

### 核心编辑能力

1. **`search_in_files`** - 在项目目录中搜索代码
2. **`get_file_structure`** - 获取文件结构大纲（不含实现）
3. **`get_function_code`** - 精准读取函数源代码
4. **`replace_function_code`** - 替换函数实现
5. **`add_imports`** - 智能添加导入语句
6. **`insert_into_class`** - 向类添加方法
7. **`remove_node`** - 删除函数/类/方法
8. **`get_usage_guide`** - 获取使用指南

### AI 使用示例

AI 助手可以通过自然语言请求来使用这些工具，例如：

```
"请搜索项目中包含 calculate 的函数"
"查看 src/utils.py 的文件结构"
"将 User 类中的 save 方法替换为新的实现"
```

## 💡 为什么需要这个工具？

### 对于 AI 助手

- **节省 Token**: 无需读取整个文件，只操作需要的部分
- **精确编辑**: 基于 AST 的操作，不会破坏代码结构
- **安全可靠**: 语法验证、智能缩进
- **提高效率**: 批量操作、智能搜索、结构化编辑

### 对于用户

- **更快的响应**: AI 操作更快，Token 消耗更少
- **更准的修改**: 基于 AST，减少语法错误
- **更安全的编辑**: 减少语法错误

## 🔧 技术架构

- **协议**: MCP (Model Context Protocol)
- **核心**: FastMCP 框架
- **解析**: Python AST (Abstract Syntax Tree)
- **Python 版本**: 3.12+

## 📋 项目结构

```
py-ast-editor/
├── src/
│   └── py_ast_editor/
│       ├── __init__.py
│       └── main.py      # MCP Server 实现
├── pyproject.toml       # 项目配置
└── README.md           # 本文档
```

## ⚙️ 开发和调试

### 本地开发

```bash
# 克隆仓库
git clone <repository-url>
cd py-ast-editor

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装依赖
pip install -e .

# 运行 MCP Server
python -m py_ast_editor.main
```

### 测试 MCP 连接

使用 MCP 客户端工具测试服务器是否正常响应。

## 🚨 重要说明

- **这是 AI 工具，不是人类工具** - 通过 MCP 协议与 AI 助手交互
- **语法保证** - 所有操作都经过 Python AST 验证

## 🔗 相关资源

- [Model Context Protocol 官网](https://modelcontextprotocol.io/)
- [Claude MCP 配置指南](https://docs.anthropic.com/claude/docs/mcp)
- [FastMCP 框架](https://github.com/jlowin/fastmcp)

## 📄 许可证

MIT License