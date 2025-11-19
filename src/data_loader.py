"""
数据集加载模块
支持从多种数据源加载数据，提取工具调用序列
"""

import json
import jsonlines
from typing import List, Dict, Any, Optional
from pathlib import Path
import re
from collections import defaultdict


class DataLoader:
    """数据集加载器，支持多种数据格式"""
    
    def __init__(self, data_dir: str = "data/raw"):
        self.data_dir = Path(data_dir)
        self.traces = []
        self.single_commands = []
        
    def load_rlvr_data(self, file_path: str) -> List[Dict]:
        """
        加载 RLVR-code-data-bash 数据
        格式：instruction + command sequence + trace
        """
        traces = []
        try:
            if file_path.endswith('.jsonl'):
                with jsonlines.open(file_path) as reader:
                    for obj in reader:
                        if 'commands' in obj or 'trace' in obj:
                            traces.append({
                                'instruction': obj.get('instruction', ''),
                                'commands': obj.get('commands', obj.get('trace', [])),
                                'source': 'rlvr'
                            })
            elif file_path.endswith('.json'):
                with open(file_path, 'r') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        for obj in data:
                            traces.append({
                                'instruction': obj.get('instruction', ''),
                                'commands': obj.get('commands', obj.get('trace', [])),
                                'source': 'rlvr'
                            })
                    else:
                        traces.append(data)
        except Exception as e:
            print(f"Warning: Failed to load {file_path}: {e}")
        return traces
    
    def load_qwen_shell_tasks(self, file_path: str) -> List[Dict]:
        """
        加载 qwen3-235b-shell-tasks 数据
        格式：instruction + trace + test
        """
        traces = []
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
                for obj in data:
                    trace = obj.get('trace', [])
                    if isinstance(trace, str):
                        trace = [trace]
                    traces.append({
                        'instruction': obj.get('instruction', ''),
                        'commands': trace,
                        'test': obj.get('test', ''),
                        'source': 'qwen'
                    })
        except Exception as e:
            print(f"Warning: Failed to load {file_path}: {e}")
        return traces
    
    def load_shellm_data(self, file_path: str) -> List[Dict]:
        """
        加载 shellm-V3-simple-unix 数据
        格式：instruction + command trajectory + tests
        """
        traces = []
        try:
            if file_path.endswith('.jsonl'):
                with jsonlines.open(file_path) as reader:
                    for obj in reader:
                        trajectory = obj.get('trajectory', obj.get('commands', []))
                        traces.append({
                            'instruction': obj.get('instruction', obj.get('task', '')),
                            'commands': trajectory if isinstance(trajectory, list) else [trajectory],
                            'source': 'shellm'
                        })
        except Exception as e:
            print(f"Warning: Failed to load {file_path}: {e}")
        return traces
    
    def load_text_to_bash(self, file_path: str) -> List[Dict]:
        """
        加载 text_to_bash 数据（单步命令）
        """
        commands = []
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
                for obj in data:
                    commands.append({
                        'instruction': obj.get('instruction', obj.get('text', '')),
                        'command': obj.get('command', obj.get('bash', '')),
                        'source': 'text_to_bash'
                    })
        except Exception as e:
            print(f"Warning: Failed to load {file_path}: {e}")
        return commands
    
    def load_bashtrain(self, file_path: str) -> List[Dict]:
        """
        加载 bashtrain 数据
        """
        commands = []
        try:
            if file_path.endswith('.jsonl'):
                with jsonlines.open(file_path) as reader:
                    for obj in reader:
                        commands.append({
                            'instruction': obj.get('instruction', obj.get('description', '')),
                            'command': obj.get('command', obj.get('bash', '')),
                            'source': 'bashtrain'
                        })
        except Exception as e:
            print(f"Warning: Failed to load {file_path}: {e}")
        return commands
    
    def load_toolmaxx(self, file_path: str) -> List[Dict]:
        """
        加载 Dans-Toolmaxx-ShellCommands 数据
        """
        traces = []
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
                for obj in data:
                    trajectory = obj.get('trajectory', [])
                    if isinstance(trajectory, str):
                        trajectory = [trajectory]
                    traces.append({
                        'instruction': obj.get('instruction', ''),
                        'commands': trajectory,
                        'source': 'toolmaxx'
                    })
        except Exception as e:
            print(f"Warning: Failed to load {file_path}: {e}")
        return traces
    
    def load_raw_corpus(self, file_path: str, max_lines: int = 100000) -> List[str]:
        """
        加载原始shell语料库（如 stack_edu_shell）
        返回命令列表
        """
        commands = []
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                for i, line in enumerate(f):
                    if i >= max_lines:
                        break
                    line = line.strip()
                    if line and not line.startswith('#'):
                        commands.append(line)
        except Exception as e:
            print(f"Warning: Failed to load {file_path}: {e}")
        return commands
    
    def extract_tools_from_command(self, command: str) -> Optional[str]:
        """
        从命令中提取工具名称
        例如: "grep -R ." -> "grep"
        """
        if not command:
            return None
        
        # 移除管道符和重定向
        command = re.split(r'[|&<>;]', command)[0].strip()
        
        # 提取第一个词（工具名）
        parts = command.split()
        if not parts:
            return None
        
        tool = parts[0]
        
        # 移除路径前缀
        tool = tool.split('/')[-1]
        
        # 移除常见后缀
        tool = tool.split('.')[0]
        
        return tool if tool else None
    
    def extract_tool_sequence(self, commands: List[str]) -> List[str]:
        """
        从命令序列中提取工具序列
        """
        tools = []
        for cmd in commands:
            tool = self.extract_tools_from_command(cmd)
            if tool:
                tools.append(tool)
        return tools
    
    def load_all(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        加载所有配置的数据集
        """
        all_traces = []
        all_single_commands = []
        raw_corpus = []
        
        # 加载多步trace数据
        for dataset_name, paths in config.get('multi_step_traces', {}).items():
            if isinstance(paths, str):
                paths = [paths]
            for path in paths:
                if not Path(path).exists():
                    print(f"Warning: {path} not found, skipping")
                    continue
                    
                if dataset_name == 'rlvr':
                    traces = self.load_rlvr_data(path)
                elif dataset_name == 'qwen':
                    traces = self.load_qwen_shell_tasks(path)
                elif dataset_name == 'shellm':
                    traces = self.load_shellm_data(path)
                elif dataset_name == 'toolmaxx':
                    traces = self.load_toolmaxx(path)
                else:
                    continue
                    
                all_traces.extend(traces)
                print(f"Loaded {len(traces)} traces from {dataset_name}")
        
        # 加载单步命令数据
        for dataset_name, paths in config.get('single_commands', {}).items():
            if isinstance(paths, str):
                paths = [paths]
            for path in paths:
                if not Path(path).exists():
                    print(f"Warning: {path} not found, skipping")
                    continue
                    
                if dataset_name == 'text_to_bash':
                    commands = self.load_text_to_bash(path)
                elif dataset_name == 'bashtrain':
                    commands = self.load_bashtrain(path)
                else:
                    continue
                    
                all_single_commands.extend(commands)
                print(f"Loaded {len(commands)} single commands from {dataset_name}")
        
        # 加载原始语料库
        for dataset_name, paths in config.get('raw_corpus', {}).items():
            if isinstance(paths, str):
                paths = [paths]
            for path in paths:
                if not Path(path).exists():
                    print(f"Warning: {path} not found, skipping")
                    continue
                    
                commands = self.load_raw_corpus(path, max_lines=config.get('raw_corpus_max_lines', 100000))
                raw_corpus.extend(commands)
                print(f"Loaded {len(commands)} raw commands from {dataset_name}")
        
        return {
            'traces': all_traces,
            'single_commands': all_single_commands,
            'raw_corpus': raw_corpus
        }

