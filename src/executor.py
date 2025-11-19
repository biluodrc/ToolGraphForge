"""
Bash执行器模块
支持真实执行和模拟执行两种模式
"""

import subprocess
import os
import tempfile
import shutil
from typing import List, Dict, Any, Optional, Tuple
import re
import random


class BashExecutor:
    """Bash命令执行器"""
    
    def __init__(self, mode: str = 'simulate', sandbox_dir: Optional[str] = None):
        """
        Args:
            mode: 'real' 或 'simulate'
            sandbox_dir: 沙箱目录路径（用于真实执行）
        """
        self.mode = mode
        self.sandbox_dir = sandbox_dir or tempfile.mkdtemp(prefix='toolgraph_sandbox_')
        self.execution_history = []
        
        # 创建沙箱目录
        if not os.path.exists(self.sandbox_dir):
            os.makedirs(self.sandbox_dir)
    
    def execute_command(self, command: str, input_data: Optional[str] = None) -> Dict[str, Any]:
        """
        执行单个命令
        
        Returns:
            {
                'command': str,
                'stdout': str,
                'stderr': str,
                'returncode': int,
                'success': bool
            }
        """
        if self.mode == 'real':
            return self._execute_real(command, input_data)
        else:
            return self._execute_simulate(command, input_data)
    
    def _execute_real(self, command: str, input_data: Optional[str] = None) -> Dict[str, Any]:
        """真实执行命令"""
        try:
            # 在沙箱目录中执行
            process = subprocess.Popen(
                command,
                shell=True,
                cwd=self.sandbox_dir,
                stdin=subprocess.PIPE if input_data else None,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=30  # 30秒超时
            )
            
            stdout, stderr = process.communicate(input=input_data)
            returncode = process.returncode
            
            result = {
                'command': command,
                'stdout': stdout.strip() if stdout else '',
                'stderr': stderr.strip() if stderr else '',
                'returncode': returncode,
                'success': returncode == 0
            }
            
            self.execution_history.append(result)
            return result
            
        except subprocess.TimeoutExpired:
            return {
                'command': command,
                'stdout': '',
                'stderr': 'Command timeout',
                'returncode': -1,
                'success': False
            }
        except Exception as e:
            return {
                'command': command,
                'stdout': '',
                'stderr': str(e),
                'returncode': -1,
                'success': False
            }
    
    def _execute_simulate(self, command: str, input_data: Optional[str] = None) -> Dict[str, Any]:
        """模拟执行命令"""
        # 提取工具名
        tool = command.split()[0] if command.split() else command
        
        # 根据工具类型生成模拟输出
        if tool == 'grep':
            return self._simulate_grep(command, input_data)
        elif tool == 'find':
            return self._simulate_find(command, input_data)
        elif tool == 'ls':
            return self._simulate_ls(command, input_data)
        elif tool == 'wc':
            return self._simulate_wc(command, input_data)
        elif tool == 'sed':
            return self._simulate_sed(command, input_data)
        elif tool == 'awk':
            return self._simulate_awk(command, input_data)
        elif tool == 'sort':
            return self._simulate_sort(command, input_data)
        elif tool == 'cat':
            return self._simulate_cat(command, input_data)
        elif tool == 'python':
            return self._simulate_python(command, input_data)
        elif tool == 'pytest':
            return self._simulate_pytest(command, input_data)
        elif tool == 'pip':
            return self._simulate_pip(command, input_data)
        else:
            # 默认模拟输出
            return {
                'command': command,
                'stdout': f'[Simulated output for: {command}]',
                'stderr': '',
                'returncode': 0,
                'success': True
            }
    
    def _simulate_grep(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟grep命令"""
        # 提取模式
        pattern = re.search(r'grep\s+["\']?([^"\']+)["\']?', command)
        pattern_str = pattern.group(1) if pattern else 'pattern'
        
        # 生成模拟匹配行
        matches = [
            f"file1.py:10:  # {pattern_str} found here",
            f"file2.py:25:  def {pattern_str}_handler():",
            f"file3.py:5:   {pattern_str} = True"
        ]
        
        return {
            'command': command,
            'stdout': '\n'.join(matches[:random.randint(1, 3)]),
            'stderr': '',
            'returncode': 0,
            'success': True
        }
    
    def _simulate_find(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟find命令"""
        files = [
            './src/main.py',
            './src/utils.py',
            './tests/test_main.py',
            './README.md'
        ]
        
        return {
            'command': command,
            'stdout': '\n'.join(files[:random.randint(2, 4)]),
            'stderr': '',
            'returncode': 0,
            'success': True
        }
    
    def _simulate_ls(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟ls命令"""
        items = [
            'file1.txt',
            'file2.py',
            'directory1/',
            'directory2/',
            'README.md'
        ]
        
        return {
            'command': command,
            'stdout': '\n'.join(items[:random.randint(3, 5)]),
            'stderr': '',
            'returncode': 0,
            'success': True
        }
    
    def _simulate_wc(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟wc命令"""
        lines = random.randint(10, 100)
        words = random.randint(50, 500)
        chars = random.randint(500, 5000)
        
        return {
            'command': command,
            'stdout': f'{lines} {words} {chars}',
            'stderr': '',
            'returncode': 0,
            'success': True
        }
    
    def _simulate_sed(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟sed命令"""
        return {
            'command': command,
            'stdout': '[Modified content]' if input_data else '[Replaced text]',
            'stderr': '',
            'returncode': 0,
            'success': True
        }
    
    def _simulate_awk(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟awk命令"""
        return {
            'command': command,
            'stdout': 'column1\tcolumn2\tcolumn3\nvalue1\tvalue2\tvalue3',
            'stderr': '',
            'returncode': 0,
            'success': True
        }
    
    def _simulate_sort(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟sort命令"""
        items = ['apple', 'banana', 'cherry', 'date', 'elderberry']
        return {
            'command': command,
            'stdout': '\n'.join(items),
            'stderr': '',
            'returncode': 0,
            'success': True
        }
    
    def _simulate_cat(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟cat命令"""
        content = input_data or "This is a sample file content.\nIt has multiple lines.\n"
        return {
            'command': command,
            'stdout': content,
            'stderr': '',
            'returncode': 0,
            'success': True
        }
    
    def _simulate_python(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟python命令"""
        return {
            'command': command,
            'stdout': 'Script executed successfully\nOutput: [result]',
            'stderr': '',
            'returncode': 0,
            'success': True
        }
    
    def _simulate_pytest(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟pytest命令"""
        passed = random.randint(5, 10)
        failed = random.randint(0, 2)
        
        return {
            'command': command,
            'stdout': f'{passed} passed, {failed} failed' if failed > 0 else f'{passed} passed',
            'stderr': '',
            'returncode': 0 if failed == 0 else 1,
            'success': failed == 0
        }
    
    def _simulate_pip(self, command: str, input_data: Optional[str]) -> Dict[str, Any]:
        """模拟pip命令"""
        return {
            'command': command,
            'stdout': 'Successfully installed package',
            'stderr': '',
            'returncode': 0,
            'success': True
        }
    
    def execute_path(self, path: List[str], initial_input: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        执行一条完整路径
        
        Args:
            path: 工具序列
            initial_input: 初始输入数据
            
        Returns:
            执行结果列表
        """
        results = []
        current_input = initial_input
        
        for tool in path:
            # 构建命令（简化版，实际应该更智能）
            command = tool  # 这里可以扩展为更复杂的命令生成
            
            result = self.execute_command(command, current_input)
            results.append(result)
            
            # 下一条命令的输入是上一条的输出
            if result['success']:
                current_input = result['stdout']
            else:
                break  # 如果失败，停止执行
        
        return results
    
    def execute_action_tree(self, action_tree, initial_input: Optional[str] = None) -> Dict[str, Any]:
        """
        执行Action Tree的所有路径
        
        Returns:
            {
                'paths': {
                    'path1': [results...],
                    'path2': [results...],
                    ...
                },
                'final_results': {...}
            }
        """
        path_results = {}
        
        for i, path in enumerate(action_tree.paths):
            path_key = f'path_{i}'
            results = self.execute_path(path, initial_input)
            path_results[path_key] = results
        
        # 提取最终结果（最后一条路径的最后一个输出）
        final_results = {}
        if path_results:
            last_path_key = list(path_results.keys())[-1]
            last_path_results = path_results[last_path_key]
            if last_path_results:
                final_results = last_path_results[-1]
        
        return {
            'paths': path_results,
            'final_results': final_results
        }
    
    def cleanup(self):
        """清理沙箱目录"""
        if os.path.exists(self.sandbox_dir):
            shutil.rmtree(self.sandbox_dir)

