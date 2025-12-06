import os
import ast
import textwrap
import re
from typing import List, Optional
from mcp.server.fastmcp import FastMCP

# 初始化 Server
mcp = FastMCP("PyAstEditor")

# --- 辅助函数 ---


def _clean_code_string(code: str) -> str:
    """
    【AI 容错】清洗 AI 传入的代码字符串。
    AI 经常会习惯性地在代码外层包裹 markdown 标记，这里进行自动剥离。
    """
    if not code:
        return ""
    code = code.strip()
    # 移除开头的 ```python 或 ```
    if code.startswith("```"):
        code = re.sub(r"^```[a-zA-Z]*\n?", "", code)
    # 移除结尾的 ```
    if code.endswith("```"):
        code = re.sub(r"\n?```$", "", code)
    return code.strip()




def _get_indentation(line: str) -> str:
    """获取一行代码的前导缩进字符串"""
    return line[: len(line) - len(line.lstrip())]


def _find_node_by_path(tree: ast.AST, path_parts: List[str]) -> Optional[ast.AST]:
    """通过路径查找节点 (例如 ['MyClass', 'my_method'])"""
    current_node = tree
    for part in path_parts:
        found = False
        for child in ast.iter_child_nodes(current_node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if child.name == part:
                    current_node = child
                    found = True
                    break
        if not found:
            return None
    return current_node


# --- 核心工具 ---


@mcp.tool()
def get_usage_guide() -> str:
    """
    Return a comprehensive manual on how to use these tools effectively.
    返回关于如何有效使用这些工具的综合指南。

    Usage Guide / 使用指南:
    - Call this tool first if you are unsure how to proceed or want to know the best workflow.
    - 如果你不确定如何继续或想了解最佳工作流，请首先调用此工具。
    """
    return """
    # Python Surgeon Tool Usage Guide / Python 手术刀工具使用指南

    You are equipped with a set of "surgical" tools to edit Python code accurately without reading entire files (saving tokens).
    你配备了一套“手术式”工具，可以在不读取整个文件的情况下精准编辑 Python 代码（节省 Token）。

    ## Recommended Workflow / 推荐工作流

    ### Phase 1: Diagnosis (定位与分析)
    1.  **Unknown Location**: If you don't know where the code is, use `search_in_files(directory=".", pattern="keyword")`.
    2.  **Understand Structure**: Once you have the file path, DO NOT read the whole file. Use `get_file_structure(file_path)` to see classes, functions, and line numbers.
    3.  **Examine Details**: To read specific logic, use `get_function_code(file_path, function_name, class_name=...)`.

    ### Phase 2: Surgery (手术与修改)
    * **Modify Function**: Use `replace_function_code` to rewrite a function. The tool handles indentation automatically.
    * **Add Dependency**: Use `add_imports` to add libraries at the top.
    * **Add Method**: Use `insert_into_class` to add a new method to an existing class.
    * **Delete**: Use `remove_node` to delete legacy code.

    ## Tips / 技巧
    * **Class Methods**: When targeting a method inside a class, ALWAYS provide the `class_name` argument.
        * Right: `get_function_code(..., function_name="__init__", class_name="User")`
        * Wrong: `get_function_code(..., function_name="__init__")` (This might find the wrong init)
    * **Indentation**: You do not need to manually calculate indentation for the new code; just write standard python code, and the tool will indent it to match the target file.
    """


@mcp.tool()
def search_in_files(directory: str, pattern: str) -> str:
    """
    Search for Python files containing a specific keyword (pattern) in the specified directory.
    在指定目录下搜索包含特定关键词（pattern）的 Python 文件。

    Usage Guide / 使用指南:
    - Use this tool when you know the function name or keyword but don't know which file defines it.
    - 当你知道函数名或关键词，但不知道它定义在哪个文件时，使用此工具。

    Args:
        directory: The root directory to start searching from. (e.g., ".")
        pattern: The keyword or regex pattern to search for.
    """
    if not os.path.exists(directory):
        return f"Error: Directory '{directory}' not found."

    results = []
    try:
        for root, _, files in os.walk(directory):
            if ".git" in root or "__pycache__" in root:
                continue
            for file in files:
                if file.endswith(".py"):
                    full_path = os.path.join(root, file)
                    try:
                        with open(full_path, "r", encoding="utf-8") as f:
                            for i, line in enumerate(f, 1):
                                if pattern in line:
                                    # 相对路径显示更简洁
                                    rel_path = os.path.relpath(full_path, directory)
                                    results.append(f"{rel_path}:{i}: {line.strip()}")
                                    if (
                                        len(results) >= 20
                                    ):  # 限制返回数量，防止 Token 爆炸
                                        return (
                                            "\n".join(results)
                                            + "\n... (more results truncated)"
                                        )
                    except Exception:
                        continue  # 忽略无法读取的文件

        if not results:
            return f"No matches found for '{pattern}' in '{directory}'."
        return "\n".join(results)
    except Exception as e:
        return f"Error searching files: {str(e)}"


@mcp.tool()
def get_file_structure(file_path: str) -> str:
    """
    Read the outline structure of a Python file (imports, classes, functions), excluding implementations.
    读取 Python 文件的大纲结构（导入、类、函数），不包含具体实现。

    Usage Guide / 使用指南:
    - Use this to understand the code architecture or locate where to insert code without reading the full file.
    - 使用此工具来理解代码架构或定位插入代码的位置，而无需读取整个文件（节省 Token）。

    Args:
        file_path: The absolute or relative path to the Python file.
    """
    if not os.path.exists(file_path):
        return f"Error: File '{file_path}' not found."

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        tree = ast.parse("".join(lines))
        structure = []

        class StructureVisitor(ast.NodeVisitor):
            def __init__(self):
                self.indent_level = 0

            def generic_visit(self, node):
                super().generic_visit(node)

            def visit_Import(self, node):
                names = ", ".join([n.name for n in node.names])
                structure.append(f"import {names}")

            def visit_ImportFrom(self, node):
                names = ", ".join([n.name for n in node.names])
                structure.append(f"from {node.module} import {names}")

            def visit_ClassDef(self, node):
                indent = "    " * self.indent_level
                bases = [ast.unparse(b) for b in node.bases]
                base_str = f"({', '.join(bases)})" if bases else ""
                structure.append(f"\n{indent}class {node.name}{base_str}:")
                self.indent_level += 1
                self.generic_visit(node)
                self.indent_level -= 1

            def visit_FunctionDef(self, node):
                self._visit_func(node, "def")

            def visit_AsyncFunctionDef(self, node):
                self._visit_func(node, "async def")

            def _visit_func(self, node, prefix):
                indent = "    " * self.indent_level
                args = ast.unparse(node.args)
                structure.append(
                    f"{indent}{prefix} {node.name}({args}): ... (Line {node.lineno})"
                )

        StructureVisitor().visit(tree)
        return "\n".join(structure)

    except Exception as e:
        return f"Error parsing file structure: {str(e)}"


@mcp.tool()
def get_function_code(
    file_path: str, function_name: str, class_name: str | None = None
) -> str:
    """
    Precisely read the full source code of a specified function (including decorators and comments).
    精准读取指定函数的完整源代码（包括装饰器和注释）。

    Args:
        file_path: The path to the Python file.
        function_name: The name of the function to read.
        class_name: (Optional) The class name if the function is a method. e.g. "User" for User.save().
                    (可选) 如果函数是类方法，请提供类名。
    """
    if not os.path.exists(file_path):
        return f"Error: File '{file_path}' not found."

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            source = f.read()

        tree = ast.parse(source)
        path = [class_name, function_name] if class_name else [function_name]
        target_node = _find_node_by_path(tree, path)

        if not target_node or not isinstance(
            target_node, (ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            full_name = f"{class_name}.{function_name}" if class_name else function_name
            return f"Error: Function '{full_name}' not found."

        segment = ast.get_source_segment(source, target_node)
        return segment if segment else "Error: Could not extract segment."

    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def replace_function_code(
    file_path: str, function_name: str, new_code: str, class_name: str | None = None
) -> str:
    """
    Replace a specified function in a file with new code.
    将文件中的指定函数替换为新代码。

    Features / 特性:
    1. Auto-Indent / 自动缩进: Automatically adjusts indentation to match the file structure.
    2. Safety / 安全: Validates syntax before writing to disk.

    Args:
        file_path: The path to the Python file.
        function_name: The name of the function to replace.
        new_code: The complete new function code (including 'def ...').
        class_name: (Optional) The class name if modifying a method.
    """
    if not os.path.exists(file_path):
        return f"Error: File '{file_path}' not found."

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            source_lines = f.readlines()

        source = "".join(source_lines)
        tree = ast.parse(source)

        path = [class_name, function_name] if class_name else [function_name]
        target_node = _find_node_by_path(tree, path)
        full_name = f"{class_name}.{function_name}" if class_name else function_name

        if not target_node:
            return f"Error: '{full_name}' not found."

        segment = ast.get_source_segment(source, target_node)
        if not segment:
            return "Error: Could not locate source segment."

        # 清洗代码
        new_code = _clean_code_string(new_code)

        # 智能缩进
        original_start_line_idx = target_node.lineno - 1
        original_indent = _get_indentation(source_lines[original_start_line_idx])

        dedented_new_code = textwrap.dedent(new_code).strip()
        reindented_new_code = textwrap.indent(dedented_new_code, original_indent)

        # 语法检查
        try:
            ast.parse(dedented_new_code)
        except SyntaxError as e:
            return f"Error: New code has syntax errors: {e}"

        # 写入文件
        new_source = source.replace(segment, reindented_new_code.strip(), 1)

        # 完整性复查
        try:
            ast.parse(new_source)
        except SyntaxError as e:
            return f"Error: Resulting file would have invalid syntax: {e}"

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(new_source)

        return f"Successfully replaced '{full_name}'."

    except Exception as e:
        return f"Error processing file: {str(e)}"


@mcp.tool()
def add_imports(file_path: str, new_imports: str) -> str:
    """
    Smartly add new import statements to the top of the file.
    向文件顶部智能添加新的导入语句。

    Behavior / 行为:
    - Finds the last import statement and appends after it.
    - If no imports exist, inserts at the top (respecting shebang/comments).
    - Avoids duplicates.

    Args:
        file_path: The path to the Python file.
        new_imports: The import string (e.g., "import os\nfrom datetime import datetime").
    """
    if not os.path.exists(file_path):
        return f"Error: File '{file_path}' not found."

    try:
        new_imports = _clean_code_string(new_imports)

        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        source = "".join(lines)
        tree = ast.parse(source)

        last_import_idx = -1
        existing_imports = set()

        for i, node in enumerate(tree.body):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                last_import_idx = i
                segment = ast.get_source_segment(source, node)
                if segment:
                    existing_imports.add(segment.strip())

        clean_new_imports = textwrap.dedent(new_imports).strip().split("\n")
        to_add = [
            imp
            for imp in clean_new_imports
            if imp.strip() and imp.strip() not in existing_imports
        ]

        if not to_add:
            return "All imports already exist."

        insertion_string = "\n".join(to_add) + "\n"

        if last_import_idx != -1:
            target_node = tree.body[last_import_idx]
            insert_line = target_node.end_lineno
            lines.insert(insert_line, insertion_string)
        else:
            insert_idx = 0
            if lines and lines[0].startswith("#!"):
                insert_idx += 1
            lines.insert(insert_idx, insertion_string + "\n")

        with open(file_path, "w", encoding="utf-8") as f:
            f.writelines(lines)

        return f"Successfully added {len(to_add)} import statements."

    except Exception as e:
        return f"Error adding imports: {str(e)}"


@mcp.tool()
def insert_into_class(file_path: str, class_name: str, new_code: str) -> str:
    """
    Append new methods or attributes to a specified class.
    向指定的类中追加新的方法或属性。

    Features / 特性:
    - Auto-calculates correct indentation level for the class body.
    - Appends to the end of the class.

    Args:
        file_path: The path to the Python file.
        class_name: The name of the class to modify.
        new_code: The code snippet to insert (e.g., a new method).
    """
    if not os.path.exists(file_path):
        return f"Error: File '{file_path}' not found."

    try:
        new_code = _clean_code_string(new_code)

        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        source = "".join(lines)
        tree = ast.parse(source)

        target_class = None
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == class_name:
                target_class = node
                break

        if not target_class:
            return f"Error: Class '{class_name}' not found."

        if target_class.body:
            last_node = target_class.body[-1]
            insert_line_idx = last_node.end_lineno
            ref_line_idx = last_node.lineno - 1
            class_indent = _get_indentation(lines[ref_line_idx])
        else:
            insert_line_idx = target_class.lineno
            class_indent = _get_indentation(lines[target_class.lineno - 1]) + "    "

        dedented_code = textwrap.dedent(new_code).strip()
        reindented_code = textwrap.indent(dedented_code, class_indent)
        final_insertion = "\n\n" + reindented_code + "\n"

        if insert_line_idx > len(lines):
            lines.append("\n")

        lines.insert(insert_line_idx, final_insertion)

        try:
            ast.parse("".join(lines))
        except SyntaxError as e:
            return f"Error: Insertion resulted in invalid syntax: {e}"

        with open(file_path, "w", encoding="utf-8") as f:
            f.writelines(lines)

        return f"Successfully inserted code into class '{class_name}'."

    except Exception as e:
        return f"Error inserting into class: {str(e)}"


@mcp.tool()
def remove_node(file_path: str, name: str, class_name: str = None) -> str:
    """
    Remove a specified function, class, or method from a file.
    从文件中删除指定的函数、类或方法。

    Warning / 警告:
    - This removes the entire definition including the body.
    - 此操作会删除包括函数体在内的整个定义。

    Args:
        file_path: The path to the Python file.
        name: The name of the function or class to remove.
        class_name: (Optional) The parent class name if removing a method.
    """
    if not os.path.exists(file_path):
        return f"Error: File '{file_path}' not found."

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            source = f.read()

        tree = ast.parse(source)
        path = [class_name, name] if class_name else [name]
        target_node = _find_node_by_path(tree, path)
        full_name = f"{class_name}.{name}" if class_name else name

        if not target_node:
            return f"Error: '{full_name}' not found."

        segment = ast.get_source_segment(source, target_node)
        if not segment:
            return "Error: Could not locate segment."

        # 简单的删除替换
        new_source = source.replace(segment, "", 1)

        try:
            ast.parse(new_source)
        except SyntaxError as e:
            return f"Error: Deletion resulted in invalid syntax: {e}"

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(new_source)

        return f"Successfully removed '{full_name}'."

    except Exception as e:
        return f"Error removing node: {str(e)}"


def main():
    mcp.run()


if __name__ == "__main__":
    main()
