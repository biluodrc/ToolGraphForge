"""
QA合成模块
根据工具链和执行结果自动生成grounded question和answer
"""

from typing import List, Dict, Any, Optional
import re
import random


class QASynthesizer:
    """QA合成器，用于生成grounded question和answer"""
    
    def __init__(self):
        # 工具描述模板
        self.tool_descriptions = {
            'grep': '查找包含特定模式的行',
            'find': '查找文件',
            'ls': '列出目录内容',
            'wc': '统计行数、单词数、字符数',
            'sed': '替换文本',
            'awk': '处理文本数据',
            'sort': '排序',
            'cat': '显示文件内容',
            'python': '运行Python脚本',
            'pytest': '运行测试',
            'pip': '安装Python包',
            'cd': '切换目录',
            'mkdir': '创建目录',
            'rm': '删除文件',
            'cp': '复制文件',
            'mv': '移动文件'
        }
        
        # 问题模板
        self.question_templates = [
            "请使用{tools}来完成以下任务：{task_description}",
            "使用{tools}执行：{task_description}",
            "请通过{tools}实现：{task_description}",
            "使用{tools}处理：{task_description}"
        ]
    
    def generate_question_from_path(self, path: List[str], 
                                   execution_results: List[Dict[str, Any]]) -> str:
        """
        根据工具路径和执行结果生成问题
        
        Args:
            path: 工具序列
            execution_results: 执行结果列表
            
        Returns:
            生成的问题
        """
        # 分析工具链的功能
        task_description = self._infer_task_from_path(path, execution_results)
        
        # 生成工具描述
        tools_desc = self._describe_tool_chain(path)
        
        # 选择模板
        template = random.choice(self.question_templates)
        
        question = template.format(
            tools=tools_desc,
            task_description=task_description
        )
        
        return question
    
    def _infer_task_from_path(self, path: List[str], 
                              execution_results: List[Dict[str, Any]]) -> str:
        """
        从工具路径推断任务描述
        """
        if not path:
            return "执行某个任务"
        
        # 根据工具组合推断任务
        tools_set = set(path)
        
        # 常见任务模式
        if 'grep' in tools_set and 'wc' in tools_set:
            return "查找并统计匹配的行数"
        elif 'find' in tools_set and 'grep' in tools_set:
            return "查找文件并搜索特定内容"
        elif 'grep' in tools_set and 'sed' in tools_set:
            return "查找并替换文本"
        elif 'python' in tools_set or 'pytest' in tools_set:
            return "运行Python代码或测试"
        elif 'sort' in tools_set and 'uniq' in tools_set:
            return "排序并去重"
        elif 'cat' in tools_set and 'grep' in tools_set:
            return "读取文件并查找内容"
        elif 'awk' in tools_set:
            return "处理和分析文本数据"
        elif 'find' in tools_set:
            return "查找特定文件"
        elif 'grep' in tools_set:
            # 尝试从执行结果中提取模式
            if execution_results:
                first_result = execution_results[0]
                stdout = first_result.get('stdout', '')
                if stdout:
                    return f"查找包含特定模式的内容"
            return "搜索文本内容"
        elif 'ls' in tools_set:
            return "列出目录内容"
        elif 'wc' in tools_set:
            return "统计文件信息"
        else:
            # 通用描述
            return f"使用{'、'.join(path)}完成数据处理任务"
    
    def _describe_tool_chain(self, path: List[str]) -> str:
        """描述工具链"""
        if len(path) == 1:
            return self.tool_descriptions.get(path[0], path[0])
        elif len(path) == 2:
            tool1 = self.tool_descriptions.get(path[0], path[0])
            tool2 = self.tool_descriptions.get(path[1], path[1])
            return f"{tool1}和{tool2}"
        else:
            # 多个工具
            tools_desc = [self.tool_descriptions.get(t, t) for t in path[:3]]
            return '、'.join(tools_desc) + '等工具'
    
    def generate_answer(self, execution_results: List[Dict[str, Any]], 
                       final_result: Optional[Dict[str, Any]] = None) -> str:
        """
        生成最终答案
        
        Args:
            execution_results: 所有执行结果
            final_result: 最终结果（如果提供）
            
        Returns:
            答案文本
        """
        if final_result:
            result = final_result
        elif execution_results:
            result = execution_results[-1]
        else:
            return "任务执行完成"
        
        if not result.get('success', False):
            return f"执行失败：{result.get('stderr', '未知错误')}"
        
        stdout = result.get('stdout', '')
        
        if not stdout:
            return "任务执行完成，无输出"
        
        # 根据输出类型格式化答案
        if 'passed' in stdout.lower() or 'failed' in stdout.lower():
            # 测试结果
            return f"测试执行结果：{stdout}"
        elif stdout.count('\n') > 5:
            # 多行输出，取摘要
            lines = stdout.split('\n')
            if len(lines) > 10:
                return f"找到 {len(lines)} 个匹配项，前几项：\n" + '\n'.join(lines[:5])
            else:
                return stdout
        elif stdout.isdigit() or re.match(r'^\d+\s+\d+\s+\d+', stdout):
            # 数字统计
            return f"统计结果：{stdout}"
        else:
            return stdout
    
    def synthesize_sample(self, action_tree, execution_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        合成完整的agentic样本
        
        Args:
            action_tree: ActionTree实例
            execution_data: 执行数据（来自executor.execute_action_tree）
            
        Returns:
            完整的样本字典
        """
        # 选择主要路径（通常是最后一条或最长的）
        paths = action_tree.paths
        if not paths:
            return None
        
        main_path = paths[-1]  # 使用最后一条路径作为主要路径
        main_path_key = f'path_{len(paths)-1}'
        main_execution_results = execution_data['paths'].get(main_path_key, [])
        
        # 生成问题
        question = self.generate_question_from_path(main_path, main_execution_results)
        
        # 生成答案
        final_result = execution_data.get('final_results', {})
        answer = self.generate_answer(main_execution_results, final_result)
        
        # 构建完整样本
        sample = {
            'question': question,
            'ground_truth': answer,
            'action_tree': action_tree.to_dict(),
            'executions': execution_data,
            'final_answer': answer,
            'tools_used': main_path,
            'num_steps': len(main_path)
        }
        
        return sample
    
    def enhance_question_with_context(self, question: str, 
                                     instruction: Optional[str] = None) -> str:
        """
        使用原始指令增强问题（如果有）
        """
        if instruction:
            # 如果原始指令更详细，可以结合使用
            return f"{instruction}\n\n{question}"
        return question

